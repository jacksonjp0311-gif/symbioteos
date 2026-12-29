#!/usr/bin/env python3
"""
Opt-In External Foldseek + Curated Local Atlas Provisioner (0.0 MB GPU VRAM).

Read-only status check by default. Downloads the external GPL-3.0 Foldseek Linux
binary (inside WSL2 or Docker) and selected public structural databases into
`%LOCALAPPDATA%\\SymbioteOS\\foldseek_db` (strictly outside the MIT Git repo)
ONLY when explicitly invoked with `--install`.

Usage:
    python scripts/setup_foldseek_local.py
    python scripts/setup_foldseek_local.py --install --dbs pdb swissprot prostt5
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from symbioteos.core.organ116_structural_proteomics_fold_lab import (
    _to_wsl_path,
    default_foldseek_db_dir,
    probe_foldseek_runtime,
)

DB_MAP: dict[str, tuple[str, str]] = {
    "pdb": ("PDB", "pdb/pdb"),
    "swissprot": ("Alphafold/Swiss-Prot", "swissprot/swissprot"),
    "proteome": ("Alphafold/Proteome", "proteome/proteome"),
    "prostt5": ("ProstT5", "prostt5"),
}


def _detect_wsl_distro() -> str | None:
    if os.name != "nt" or not shutil.which("wsl.exe"):
        return None
    r = subprocess.run(["wsl.exe", "-l", "-q"], capture_output=True)
    raw = r.stdout.decode("utf-16-le", errors="ignore").replace("\x00", "")
    for line in raw.splitlines():
        name = line.strip()
        if not name or name.lower().startswith("docker-desktop"):
            continue
        return name
    return None


def _docker_daemon_ready() -> bool:
    if not shutil.which("docker"):
        return False
    r = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], capture_output=True, text=True)
    return r.returncode == 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Check or provision optional external Foldseek + local DBs for Organ 116.")
    ap.add_argument("--install", action="store_true", help="Actually download external Foldseek runner and selected DBs.")
    ap.add_argument("--dbs", nargs="+", default=["pdb", "swissprot", "prostt5"], choices=sorted(DB_MAP.keys()))
    ap.add_argument("--db-dir", default="", help="Override local DB directory (default: app-data foldseek_db).")
    ap.add_argument("--mode", default="auto", choices=["auto", "native", "wsl", "docker"])
    ap.add_argument("--wsl-distro", default="", help="Explicit WSL2 distro name (e.g. Ubuntu).")
    args = ap.parse_args()

    db_dir = Path(args.db_dir) if args.db_dir else default_foldseek_db_dir()
    st = probe_foldseek_runtime(db_dir=db_dir)
    print(json.dumps(st, indent=2))

    if not args.install:
        print("\nRead-only status check complete. Re-run with `--install --dbs pdb swissprot prostt5` to provision.")
        return 0

    db_dir.mkdir(parents=True, exist_ok=True)
    mode = args.mode
    if mode == "auto":
        if shutil.which("foldseek"):
            mode = "native"
        elif _detect_wsl_distro() or args.wsl_distro:
            mode = "wsl"
        elif _docker_daemon_ready():
            mode = "docker"
        else:
            print(
                "No native `foldseek`, runnable WSL2 Linux distro, or active Docker daemon found.\n"
                "On Windows, install Ubuntu in WSL2 (`wsl --install -d Ubuntu`) or start Docker Desktop, then re-run.",
                file=sys.stderr,
            )
            return 2

    runner_meta: dict[str, str] = {}
    if mode == "native":
        fs_bin = str(shutil.which("foldseek") or "")
        runner_meta = {"runner_mode": "NATIVE_BIN", "runner_path": fs_bin}
        for key in args.dbs:
            fs_name, rel_out = DB_MAP[key]
            out_p = db_dir / rel_out
            out_p.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = db_dir / "_tmp" / key
            tmp_p.mkdir(parents=True, exist_ok=True)
            print(f"[native] Downloading {fs_name} -> {out_p} ...")
            subprocess.check_call([fs_bin, "databases", fs_name, str(out_p), str(tmp_p), "--threads", "4"])
    elif mode == "wsl":
        distro = args.wsl_distro or _detect_wsl_distro() or "Ubuntu"
        wsl_db = _to_wsl_path(db_dir)
        linux_bin = f"{wsl_db}/bin/foldseek/bin/foldseek"
        # Download official Foldseek AVX2 Linux binary cleanly into db_dir/bin
        setup_cmd = (
            f"set -e; mkdir -p '{wsl_db}/bin' '{wsl_db}/_tmp'; "
            f"if [ ! -x '{linux_bin}' ]; then "
            f"curl -L -sS https://mmseqs.com/foldseek/foldseek-linux-avx2.tar.gz -o '{wsl_db}/bin/fs.tar.gz'; "
            f"tar -xzf '{wsl_db}/bin/fs.tar.gz' -C '{wsl_db}/bin'; rm -f '{wsl_db}/bin/fs.tar.gz'; "
            f"fi; '{linux_bin}' version"
        )
        print(f"[wsl:{distro}] Ensuring Foldseek AVX2 binary at {linux_bin} ...")
        subprocess.check_call(["wsl.exe", "-d", distro, "--", "bash", "-lc", setup_cmd])
        runner_meta = {"runner_mode": "WSL2", "runner_path": distro, "linux_bin": linux_bin}
        (db_dir / "foldseek_runner.json").write_text(json.dumps(runner_meta, indent=2) + "\n", encoding="utf-8")
        for key in args.dbs:
            fs_name, rel_out = DB_MAP[key]
            out_p = db_dir / rel_out
            out_p.parent.mkdir(parents=True, exist_ok=True)
            wsl_out = _to_wsl_path(out_p)
            wsl_tmp = f"{wsl_db}/_tmp/{key}"
            dl_cmd = f"set -e; mkdir -p '{wsl_tmp}'; '{linux_bin}' databases '{fs_name}' '{wsl_out}' '{wsl_tmp}' --threads 4"
            print(f"[wsl:{distro}] Downloading {fs_name} -> {out_p} ...")
            subprocess.check_call(["wsl.exe", "-d", distro, "--", "bash", "-lc", dl_cmd])
    elif mode == "docker":
        img = "ghcr.io/steineggerlab/foldseek:master"
        print(f"[docker] Pulling {img} ...")
        subprocess.check_call(["docker", "pull", img])
        runner_meta = {"runner_mode": "DOCKER", "runner_path": img}
        (db_dir / "foldseek_runner.json").write_text(json.dumps(runner_meta, indent=2) + "\n", encoding="utf-8")
        for key in args.dbs:
            fs_name, rel_out = DB_MAP[key]
            out_p = db_dir / rel_out
            out_p.parent.mkdir(parents=True, exist_ok=True)
            print(f"[docker] Downloading {fs_name} -> {out_p} ...")
            subprocess.check_call([
                "docker", "run", "--rm",
                "-v", f"{str(db_dir.resolve())}:/db",
                img, "databases", fs_name, f"/db/{rel_out}", f"/db/_tmp/{key}", "--threads", "4",
            ])

    (db_dir / "foldseek_runner.json").write_text(json.dumps(runner_meta, indent=2) + "\n", encoding="utf-8")
    tmp_dir = db_dir / "_tmp"
    if tmp_dir.is_dir():
        shutil.rmtree(tmp_dir, ignore_errors=True)
    final_st = probe_foldseek_runtime(db_dir=db_dir)
    print("\n=== FINAL ORGAN 116 FOLDSEEK STATUS ===")
    print(json.dumps(final_st, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
