"""
SymbioteOS v108.0 Offline UI Vendor Provisioner (KaTeX + Mermaid, 0.0 MB VRAM)
==============================================================================
Installs official MIT-licensed KaTeX (LaTeX math typesetting + woff2 fonts) and
Mermaid (diagram renderer) cleanly into `%LOCALAPPDATA%/SymbioteOS/vendor/`
(outside Git) with a SHA-256 `vendor_manifest.json` so SymbioteOS renders
publication-grade formulas and diagrams 100% offline with zero external CDN
requests at runtime.

Usage:
  python scripts/install_offline_ui_vendors.py
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("HIP_VISIBLE_DEVICES", "-1")
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "-1")
os.environ.setdefault("ROCR_VISIBLE_DEVICES", "-1")


def default_vendor_dir() -> Path:
    env_override = os.environ.get("SYMBIOTE_VENDOR_DIR", "").strip()
    if env_override:
        base = Path(env_override)
    else:
        base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")) / "SymbioteOS" / "vendor"
    base.mkdir(parents=True, exist_ok=True)
    return base


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _find_npm() -> str:
    for cand in (
        shutil.which("npm.cmd"),
        r"C:\Program Files\nodejs\npm.cmd",
        shutil.which("npm"),
    ):
        if cand and Path(cand).is_file():
            return str(cand)
    raise RuntimeError("npm executable not found on PATH.")


def install_vendors(vendor_dir: Path | None = None) -> dict:
    vdir = Path(vendor_dir) if vendor_dir is not None else default_vendor_dir()
    vdir.mkdir(parents=True, exist_ok=True)
    katex_out = vdir / "katex"
    fonts_out = katex_out / "fonts"
    mermaid_out = vdir / "mermaid"
    katex_out.mkdir(parents=True, exist_ok=True)
    fonts_out.mkdir(parents=True, exist_ok=True)
    mermaid_out.mkdir(parents=True, exist_ok=True)

    npm_bin = _find_npm()
    creationflags = 0x08000000 if os.name == "nt" else 0

    with tempfile.TemporaryDirectory(prefix="symbiote_vendor_") as td:
        td_path = Path(td)
        cmd = [npm_bin, "install", "--no-audit", "--no-fund", "--silent", "katex@0.16.21", "mermaid@11.4.1"]
        proc = subprocess.run(
            cmd,
            cwd=str(td_path),
            capture_output=True,
            text=True,
            timeout=180,
            creationflags=creationflags,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"npm install failed (rc={proc.returncode}): {proc.stderr[:400]}")

        nm = td_path / "node_modules"
        k_dist = nm / "katex" / "dist"
        for fn in ("katex.min.js", "katex.min.css"):
            src = k_dist / fn
            if not src.is_file():
                raise RuntimeError(f"Missing KaTeX dist file: {src}")
            shutil.copy2(src, katex_out / fn)

        f_src = k_dist / "fonts"
        woff2_count = 0
        if f_src.is_dir():
            for fp in sorted(f_src.glob("*.woff2")):
                shutil.copy2(fp, fonts_out / fp.name)
                woff2_count += 1

        m_dist = nm / "mermaid" / "dist" / "mermaid.min.js"
        if not m_dist.is_file():
            raise RuntimeError(f"Missing Mermaid dist file: {m_dist}")
        shutil.copy2(m_dist, mermaid_out / "mermaid.min.js")

    manifest_files = {}
    for p in sorted(vdir.rglob("*")):
        if p.is_file() and p.name != "vendor_manifest.json":
            rel = p.relative_to(vdir).as_posix()
            manifest_files[rel] = {
                "bytes": p.stat().st_size,
                "sha256": _sha256_file(p),
            }

    manifest = {
        "schema": "symbioteos.offline_vendor_manifest.v1",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "katex_version": "0.16.21",
        "mermaid_version": "11.4.1",
        "woff2_fonts": woff2_count,
        "files_count": len(manifest_files),
        "files": manifest_files,
    }
    (vdir / "vendor_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    res = install_vendors()
    print(json.dumps({
        "ok": True,
        "katex_version": res["katex_version"],
        "mermaid_version": res["mermaid_version"],
        "woff2_fonts": res["woff2_fonts"],
        "files_count": res["files_count"],
        "katex_js_bytes": res["files"].get("katex/katex.min.js", {}).get("bytes", 0),
        "mermaid_js_bytes": res["files"].get("mermaid/mermaid.min.js", {}).get("bytes", 0),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
