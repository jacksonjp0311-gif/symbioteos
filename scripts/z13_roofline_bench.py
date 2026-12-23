"""
SymbioteOS v37.0 Hardware Tool: z13-bench Strix Halo Roofline Auto-Tuner
========================================================================
Repeatable, Exclusive-GPU-safe silicon benchmark profiler wrapping local
`llama-bench.exe` and live `/v1/chat/completions` logprobs micro-benchmarks.

Features:
  1. Exclusive-GPU Safety Guard: refuses to run `llama-bench.exe` while a live
     `llama-server.exe` holds AMD Radeon 8060S VRAM unless `--stop-live` is set.
  2. Hardware Context Seal: captures exact AC/DC power state, battery %, active
     Windows power plan, RAM, and binary version via `Organ63HardwareGovernor`.
  3. Sweeps `-ub` (512 / 1024 / 2048), `-ctk/-ctv` (f16 / q8_0 / q4_0), `mmap`
     vs `--no-mmap`, and `k=8` vs `k=4` (in `--mode full`), reporting exact
     prefill (`pp tok/s`) and decode (`tg tok/s`).
  4. `--logprobs-only`: non-disruptive micro-benchmark against live `llama-server`
     measuring `top_logprobs = 0` vs `2` vs `5` (`tok/s`, `ms/tok`, overhead).
  5. Writes SHA-256-sealed JSON receipt (`receipts/z13_roofline_receipt.json`).

Strictly zero AI dashes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from symbioteos.core.organ63_hardware_governor import Organ63HardwareGovernor
from symbioteos.local_security import silent_subprocess_kwargs


def _find_llama_bench() -> Path | None:
    home = Path.home()
    # Prefer Qwen4-capable runtime first (matching server.py discovery!)
    cands = sorted(home.glob("*/runtime/llama-qwen4*/llama-bench.exe"), reverse=True)
    cands += sorted(home.glob("*/runtime/llama*/llama-bench.exe"), reverse=True)
    for p in cands:
        if p.is_file():
            return p
    return None


def _find_qwen4_gguf() -> Path | None:
    home = Path.home()
    env_p = os.environ.get("SYMBIOTE_QWEN4_GGUF", "").strip()
    if env_p and Path(env_p).is_file():
        return Path(env_p)
    direct = home / "PEGASUS" / "models" / "Qwen4-35B-A3B-Q4_K_M" / "Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf"
    if direct.is_file():
        return direct
    for p in sorted((home / "PEGASUS" / "models").rglob("Qwen4*00001*.gguf")) if (home / "PEGASUS" / "models").exists() else []:
        if p.is_file():
            return p
    return None


def _llama_server_running() -> bool:
    try:
        import psutil  # type: ignore
        for p in psutil.process_iter(["name"]):
            if str(p.info.get("name") or "").lower().startswith("llama-server"):
                return True
        return False
    except Exception:
        if os.name == "nt":
            out = subprocess.check_output(
                ["tasklist", "/FI", "IMAGENAME eq llama-server.exe"],
                text=True,
                timeout=4,
                **silent_subprocess_kwargs(),
            )
            return "llama-server.exe" in out.lower()
        return False


def run_logprobs_microbench(llama_port: int = 18790, max_tokens: int = 96) -> dict[str, Any]:
    """Measure live decode speed for top_logprobs = 0 vs 2 vs 5 directly on llama-server."""
    base = f"http://127.0.0.1:{int(llama_port)}"
    prompt = "Explain why prime numbers cannot be evenly divided by smaller primes in four concise sentences."
    results: list[dict[str, Any]] = []
    for k_lp in (0, 2, 5):
        body: dict[str, Any] = {
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": int(max_tokens),
            "temperature": 0.0,
            "stream": True,
            "id_slot": 0,
            "cache_prompt": False,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        if k_lp > 0:
            body["logprobs"] = True
            body["top_logprobs"] = int(k_lp)
        req = urllib.request.Request(
            f"{base}/v1/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        t_req = time.perf_counter()
        t_first: float | None = None
        n_tok = 0
        lp_seen = 0
        with urllib.request.urlopen(req, timeout=120) as resp:
            for raw in resp:
                ln = raw.decode("utf-8", errors="replace").strip()
                if not ln.startswith("data:"):
                    continue
                ds = ln[5:].strip()
                if ds == "[DONE]":
                    break
                try:
                    ch = json.loads(ds)["choices"][0]
                except Exception:
                    continue
                delta = ch.get("delta") or {}
                txt = delta.get("content") or delta.get("reasoning_content") or ""
                if txt:
                    if t_first is None:
                        t_first = time.perf_counter()
                    n_tok += 1
                if ch.get("logprobs"):
                    lp_seen += 1
        t_end = time.perf_counter()
        ttft_ms = round(((t_first or t_end) - t_req) * 1000.0, 1)
        dec_s = max(0.01, t_end - (t_first or t_req))
        tok_s = round(max(0, n_tok - 1) / dec_s, 2) if n_tok > 1 else 0.0
        ms_per_tok = round(1000.0 / tok_s, 2) if tok_s > 0 else 0.0
        results.append({
            "top_logprobs": k_lp,
            "tokens": n_tok,
            "logprob_frames": lp_seen,
            "ttft_ms": ttft_ms,
            "decode_tok_s": tok_s,
            "ms_per_tok": ms_per_tok,
        })
    base_ms = results[0]["ms_per_tok"] if results else 0.0
    for r in results:
        r["delta_ms_per_tok_vs_off"] = round(r["ms_per_tok"] - base_ms, 2)
    return {"ok": True, "llama_port": llama_port, "runs": results}


def run_llama_bench_sweep(
    bench_exe: Path,
    model_path: Path,
    *,
    mode: str = "quick",
    pp_tokens: int = 128,
    tg_tokens: int = 48,
    reps: int = 1,
) -> list[dict[str, Any]]:
    """Run controlled llama-bench.exe roofline sweep across KV depths (-d 0,4096[,8192]) and parse JSON."""
    if mode == "full":
        depths = "0,4096,8192"
        configs = [
            {"id": "prod_ub2048_q8_mmap", "ub": 2048, "ctk": "q8_0", "ctv": "q8_0", "load_mode": "mmap"},
            {"id": "ub512_q8_mmap", "ub": 512, "ctk": "q8_0", "ctv": "q8_0", "load_mode": "mmap"},
            {"id": "ub1024_q8_mmap", "ub": 1024, "ctk": "q8_0", "ctv": "q8_0", "load_mode": "mmap"},
            {"id": "ub2048_f16_mmap", "ub": 2048, "ctk": "f16", "ctv": "f16", "load_mode": "mmap"},
            {"id": "ub2048_q4_mmap", "ub": 2048, "ctk": "q4_0", "ctv": "q4_0", "load_mode": "mmap"},
            {"id": "ub2048_q8_nommap", "ub": 2048, "ctk": "q8_0", "ctv": "q8_0", "load_mode": "none"},
        ]
    else:
        depths = "0,4096"
        configs = [
            {"id": "prod_ub2048_q8_mmap", "ub": 2048, "ctk": "q8_0", "ctv": "q8_0", "load_mode": "mmap"},
            {"id": "ub512_q8_mmap", "ub": 512, "ctk": "q8_0", "ctv": "q8_0", "load_mode": "mmap"},
            {"id": "ub2048_f16_mmap", "ub": 2048, "ctk": "f16", "ctv": "f16", "load_mode": "mmap"},
            {"id": "ub2048_q8_nommap", "ub": 2048, "ctk": "q8_0", "ctv": "q8_0", "load_mode": "none"},
        ]

    rows: list[dict[str, Any]] = []
    for cfg in configs:
        cmd = [
            str(bench_exe),
            "-m", str(model_path),
            "-ngl", "99",
            "-fa", "on",
            "-b", "2048",
            "-ub", str(cfg["ub"]),
            "-ctk", str(cfg["ctk"]),
            "-ctv", str(cfg["ctv"]),
            "-lm", str(cfg["load_mode"]),
            "-d", depths,
            "-p", str(pp_tokens),
            "-n", str(tg_tokens),
            "-r", str(reps),
            "-o", "json",
        ]
        t0 = time.perf_counter()
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=240,
            check=False,
            **silent_subprocess_kwargs(),
        )
        wall_s = round(time.perf_counter() - t0, 2)
        by_depth: dict[str, dict[str, float]] = {}
        ok = False
        err = ""
        if proc.returncode == 0 and proc.stdout.strip():
            try:
                parsed = json.loads(proc.stdout)
                for item in parsed:
                    dk = f"d{int(item.get('n_depth', 0))}"
                    slot = by_depth.setdefault(dk, {"pp_tok_s": 0.0, "tg_tok_s": 0.0})
                    if int(item.get("n_prompt", 0)) > 0:
                        slot["pp_tok_s"] = round(float(item.get("avg_ts", 0.0)), 2)
                    if int(item.get("n_gen", 0)) > 0:
                        slot["tg_tok_s"] = round(float(item.get("avg_ts", 0.0)), 2)
                ok = True
            except Exception as exc:
                err = f"JSON parse error: {exc}"
        else:
            err = (proc.stderr or proc.stdout or f"rc={proc.returncode}").strip()[-320:]
        d0 = by_depth.get("d0", {"pp_tok_s": 0.0, "tg_tok_s": 0.0})
        d4k = by_depth.get("d4096", {"pp_tok_s": 0.0, "tg_tok_s": 0.0})
        weighted = (
            round(0.30 * float(d0["tg_tok_s"]) + 0.70 * float(d4k["tg_tok_s"]), 2)
            if float(d4k["tg_tok_s"]) > 0.0
            else round(float(d0["tg_tok_s"]), 2)
        )
        rows.append({
            **cfg,
            "depths": depths,
            "ok": ok,
            "pp_tok_s": d0["pp_tok_s"],
            "tg_tok_s": d0["tg_tok_s"],
            "d4096_pp_tok_s": d4k["pp_tok_s"],
            "d4096_tg_tok_s": d4k["tg_tok_s"],
            "weighted_tg_score": weighted,
            "by_depth": by_depth,
            "wall_s": wall_s,
            "error": err,
        })
    return rows


def build_signed_receipt(payload: dict[str, Any], out_path: Path) -> dict[str, Any]:
    body = {k: v for k, v in payload.items() if k != "receipt_sha256"}
    sha = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    sealed = {**body, "receipt_sha256": sha}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(sealed, indent=2), encoding="utf-8")
    return sealed


def run_cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SymbioteOS v37.0 z13-bench Strix Halo Roofline Auto-Tuner")
    parser.add_argument("--mode", choices=("quick", "full"), default="quick")
    parser.add_argument("--port", type=int, default=8789)
    parser.add_argument("--llama-port", type=int, default=18790)
    parser.add_argument("--stop-live", action="store_true")
    parser.add_argument("--logprobs-only", action="store_true")
    parser.add_argument("--output", default=str(REPO_ROOT / "receipts" / "z13_roofline_receipt.json"))
    args = parser.parse_args(argv)

    gov = Organ63HardwareGovernor()
    hw_snap = gov.sample(force_plan=True)
    out_path = Path(args.output).resolve()

    if args.logprobs_only:
        lp_res = run_logprobs_microbench(llama_port=int(args.llama_port))
        receipt = build_signed_receipt(
            {
                "schema": "symbioteos.z13_roofline.v1",
                "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "mode": "logprobs_microbench",
                "hardware_snapshot": hw_snap,
                "logprobs_microbench": lp_res,
            },
            out_path,
        )
        print(json.dumps(receipt, indent=2))
        return 0

    bench_exe = _find_llama_bench()
    model_path = _find_qwen4_gguf()
    if bench_exe is None or model_path is None:
        print(json.dumps({"ok": False, "error": f"Missing binary or GGUF (bench={bench_exe}, model={model_path})"}, indent=2))
        return 1

    if _llama_server_running():
        if not args.stop_live:
            print(json.dumps({
                "ok": False,
                "error": "Exclusive-GPU Safety Lock: llama-server.exe is currently running. Re-run with --stop-live or --logprobs-only.",
            }, indent=2))
            return 2
        from symbioteos.desktop_launcher import stop_desktop_server
        stop_desktop_server(port=int(args.port))
        for _ in range(30):
            if not _llama_server_running():
                break
            time.sleep(0.5)

    rows = run_llama_bench_sweep(bench_exe, model_path, mode=str(args.mode))
    valid = [r for r in rows if r.get("ok") and r.get("tg_tok_s", 0) > 0]
    best = (
        max(
            valid,
            key=lambda r: (
                float(r.get("weighted_tg_score") or 0.0),
                float(r.get("d4096_tg_tok_s") or 0.0),
                -float(r.get("wall_s") or 9999.0),
            ),
        )
        if valid
        else None
    )
    best_d4096 = (
        max(valid, key=lambda r: (float(r.get("d4096_tg_tok_s") or 0.0), -float(r.get("wall_s") or 9999.0)))
        if valid
        else None
    )
    best_d0 = max(valid, key=lambda r: float(r.get("tg_tok_s") or 0.0)) if valid else None
    low_soc_warn = None
    if hw_snap.get("on_ac") and hw_snap.get("battery_pct") is not None and int(hw_snap["battery_pct"]) < 30:
        low_soc_warn = (
            f"AC fast-charge warning: battery is at {hw_snap['battery_pct']}% (<30%). "
            "ROG Z13 power controller may split input wattage between charging and APU boost; "
            "re-run once SOC >= 30% for an unthrottled 200W AC ceiling receipt."
        )
    receipt = build_signed_receipt(
        {
            "schema": "symbioteos.z13_roofline.v2",
            "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "mode": str(args.mode),
            "bench_exe": str(bench_exe.name),
            "model_name": str(model_path.name),
            "hardware_snapshot": hw_snap,
            "low_soc_charge_warning": low_soc_warn,
            "ranking_formula": "0.30 * d0_tg_tok_s + 0.70 * d4096_tg_tok_s (tiebreak: d4096_tg, lowest wall_s)",
            "sweep": rows,
            "best_decode_config": best,
            "best_d4096_config": best_d4096,
            "best_d0_config": best_d0,
        },
        out_path,
    )
    print(json.dumps(receipt, indent=2))
    return 0 if bool(valid) else 1


if __name__ == "__main__":
    raise SystemExit(run_cli())
