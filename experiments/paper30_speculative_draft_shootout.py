#!/usr/bin/env python3
"""
Paper XXX Track B: Bare-Metal Same-Tokenizer Speculative Draft Decoding Shootout
on Qwen4-35B-A3B-CORTEX-v2 (AMD Radeon 8060S, Exclusive-GPU Mode).

Tests whether pairing Qwen4-35B-A3B (248,077-vocab Qwen3.5/4 BPE, Gated-DeltaNet
hybrid MoE, 3B active at full k=8) with the exact same-tokenizer tiny draft model
Qwen3.5-0.8B-Q4_K_M breaks past the ~38.5 tok/s bandwidth roofline while preserving
mathematically identical greedy output!
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
RECEIPT_PATH = REPO_ROOT / "receipts" / "paper30_speculative_draft_receipt.json"

PROMPTS = [
    (
        "code_dijkstra",
        "Write a clean, well-documented Python function `dijkstra(adj, src)` that computes shortest paths "
        "from `src` using `heapq` and returns `(dist, parent)`. Include a brief complexity explanation.",
    ),
    (
        "math_proof",
        "Explain step by step why the Extended Euclidean Algorithm finds integers x, y such that a*x + m*y = gcd(a, m), "
        "and show how to compute 51^-1 mod 43 cleanly.",
    ),
    (
        "systems_prose",
        "Explain in clear technical prose how dual-species consensus between a sparse MoE transformer and a "
        "state-space model detects epistemic drift without increasing GPU VRAM usage.",
    ),
    (
        "structured_json",
        "Emit a valid JSON object listing 5 deterministic verification organs (name, input_type, output_type, "
        "failure_mode_prevented) for a modular cognitive operating system.",
    ),
]


def _find_llama_server() -> str:
    env_p = os.environ.get("LLAMA_SERVER_EXE")
    if env_p and Path(env_p).is_file():
        return env_p
    cands = [
        Path.home() / "PEGASUS" / "runtime" / "llama-qwen4-b12977" / "llama-server.exe",
        Path.home() / "runtime" / "llama-server" / "llama-server.exe",
    ]
    for c in cands:
        if c.is_file():
            return str(c)
    raise FileNotFoundError("llama-server.exe not found; set LLAMA_SERVER_EXE")


def _find_target_gguf() -> str:
    env_p = os.environ.get("SYMBIOTE_GGUF_PATH")
    if env_p and Path(env_p).is_file():
        return env_p
    cand = (
        Path.home()
        / ".gemini" / "antigravity" / "scratch" / "qwen4-cortex-v2"
        / "hf_release" / "gguf" / "Qwen4-35B-A3B-CORTEX-v2-Q4_K_M-00001-of-00003.gguf"
    )
    if cand.is_file():
        return str(cand)
    raise FileNotFoundError("Target Qwen4 GGUF not found; set SYMBIOTE_GGUF_PATH")


def _find_draft_gguf() -> str:
    from huggingface_hub import hf_hub_download
    return hf_hub_download(repo_id="unsloth/Qwen3.5-0.8B-GGUF", filename="Qwen3.5-0.8B-Q4_K_M.gguf")


def _wait_health(port: int, timeout: float = 45.0) -> bool:
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2) as r:
                d = json.loads(r.read().decode("utf-8"))
                if d.get("status") == "ok":
                    return True
        except Exception:
            time.sleep(0.4)
    return False


def _run_config(
    name: str,
    llama_exe: str,
    target_gguf: str,
    extra_flags: list[str],
    port: int = 18795,
) -> dict[str, Any]:
    cmd = [
        llama_exe,
        "-m", target_gguf,
        "--host", "127.0.0.1",
        "--port", str(port),
        "-ngl", "99",
        "-c", "8192",
        "-np", "1",
        "--kv-unified",
        "-ctk", "q8_0",
        "-ctv", "q8_0",
        "--flash-attn", "on",
        "--reasoning-budget", "0",
        *extra_flags,
    ]
    log_path = Path(tempfile.gettempdir()) / f"symbiote_spec_{name}.log"
    log_f = open(log_path, "w", encoding="utf-8")
    proc = subprocess.Popen(cmd, stdout=log_f, stderr=subprocess.STDOUT)
    try:
        t_boot0 = time.perf_counter()
        if not _wait_health(port, timeout=45.0):
            log_f.flush()
            tail = log_path.read_text(encoding="utf-8", errors="ignore")[-500:]
            return {"name": name, "ok": False, "error": f"Server failed to boot: {tail}"}
        boot_sec = round(time.perf_counter() - t_boot0, 2)

        # Warmup 1 short call
        warm_body = json.dumps({
            "messages": [{"role": "user", "content": "Say OK."}],
            "max_tokens": 8,
            "temperature": 0.0,
        }).encode("utf-8")
        req_w = urllib.request.Request(
            f"http://127.0.0.1:{port}/v1/chat/completions",
            data=warm_body,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req_w, timeout=60) as r:
            _ = r.read()

        runs = []
        for pid, prompt in PROMPTS:
            body = json.dumps({
                "messages": [
                    {"role": "system", "content": "Be concise, exact, and technical."},
                    {"role": "user", "content": prompt},
                ],
                "max_tokens": 200,
                "temperature": 0.0,
                "seed": 42,
            }).encode("utf-8")
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/v1/chat/completions",
                data=body,
                headers={"Content-Type": "application/json"},
            )
            t0 = time.perf_counter()
            with urllib.request.urlopen(req, timeout=120) as r:
                d = json.loads(r.read().decode("utf-8"))
            wall_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            msg = d["choices"][0]["message"]
            txt = (msg.get("content") or "").strip()
            tim = d.get("timings") or {}
            pred_n = int(tim.get("predicted_n") or 0)
            pred_ms = float(tim.get("predicted_ms") or 1.0)
            tok_s = float(tim.get("predicted_per_second") or (pred_n / max(0.001, pred_ms / 1000.0)))
            draft_n = int(tim.get("draft_n") or 0)
            draft_acc = int(tim.get("draft_n_accepted") or 0)
            runs.append({
                "prompt_id": pid,
                "predicted_n": pred_n,
                "predicted_tok_s": round(tok_s, 2),
                "prompt_tok_s": round(float(tim.get("prompt_per_second") or 0.0), 1),
                "wall_ms": wall_ms,
                "draft_n": draft_n,
                "draft_n_accepted": draft_acc,
                "draft_accept_rate": round(draft_acc / draft_n, 4) if draft_n > 0 else None,
                "output_sha256": hashlib.sha256(txt.encode("utf-8")).hexdigest()[:16],
                "output_prefix": txt[:90],
            })

        # Also inspect log for any speculative diagnostics (e.g. Gated-DeltaNet recurrent state warnings!)
        log_f.flush()
        log_txt = log_path.read_text(encoding="utf-8", errors="ignore")
        home_str = str(Path.home())
        spec_notes = [
            ln.strip()[:140].replace(home_str, "<HOME>")
            for ln in log_txt.splitlines()
            if any(k in ln.lower() for k in ("specul", "draft", "recurrent", "checkpoint", "accept", "compatible"))
        ][-10:]

        mean_tok_s = round(sum(x["predicted_tok_s"] for x in runs) / len(runs), 2)
        tot_dn = sum(x["draft_n"] for x in runs)
        tot_da = sum(x["draft_n_accepted"] for x in runs)
        return {
            "name": name,
            "ok": True,
            "boot_sec": boot_sec,
            "mean_decode_tok_s": mean_tok_s,
            "mean_wall_ms": round(sum(x["wall_ms"] for x in runs) / len(runs), 1),
            "total_draft_n": tot_dn,
            "total_draft_accepted": tot_da,
            "overall_draft_accept_rate": round(tot_da / tot_dn, 4) if tot_dn > 0 else None,
            "runs": runs,
            "spec_log_notes": spec_notes,
        }
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=8)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        log_f.close()


def main() -> None:
    llama_exe = _find_llama_server()
    target_gguf = _find_target_gguf()
    draft_gguf = _find_draft_gguf()

    configs = [
        ("A_baseline_k8", []),
        ("B_draft_08b_n4", ["--spec-type", "draft-simple", "--spec-draft-model", draft_gguf, "-ngld", "99", "--spec-draft-n-max", "4", "--spec-draft-n-min", "1"]),
        ("C_draft_08b_n8", ["--spec-type", "draft-simple", "--spec-draft-model", draft_gguf, "-ngld", "99", "--spec-draft-n-max", "8", "--spec-draft-n-min", "1"]),
        ("D_draft_08b_n12", ["--spec-type", "draft-simple", "--spec-draft-model", draft_gguf, "-ngld", "99", "--spec-draft-n-max", "12", "--spec-draft-n-min", "1"]),
        ("E_turbo_k4", ["--override-kv", "qwen35moe.expert_used_count=int:4"]),
    ]

    results: dict[str, Any] = {}
    for cname, flags in configs:
        print(f"\n--- Running {cname} ---", flush=True)
        res = _run_config(cname, llama_exe, target_gguf, flags)
        results[cname] = res
        print(
            f"  ok={res.get('ok')} mean_tok_s={res.get('mean_decode_tok_s')} "
            f"wall_ms={res.get('mean_wall_ms')} draft_acc={res.get('overall_draft_accept_rate')} "
            f"err={res.get('error')}",
            flush=True,
        )
        time.sleep(1.0)

    base = results["A_baseline_k8"]
    base_tps = float(base.get("mean_decode_tok_s") or 1.0)
    base_shas = {r["prompt_id"]: r["output_sha256"] for r in base.get("runs", [])}

    summary = {}
    for cname, res in results.items():
        if not res.get("ok"):
            summary[cname] = {"ok": False, "error": res.get("error")}
            continue
        tps = float(res["mean_decode_tok_s"])
        parity = sum(1 for r in res["runs"] if r["output_sha256"] == base_shas.get(r["prompt_id"]))
        summary[cname] = {
            "ok": True,
            "mean_decode_tok_s": tps,
            "speedup_vs_k8": round(tps / base_tps, 3),
            "delta_pct": round((tps - base_tps) / base_tps * 100.0, 2),
            "greedy_exact_parity": f"{parity}/{len(PROMPTS)}",
            "draft_accept_rate": res.get("overall_draft_accept_rate"),
            "mean_wall_ms": res.get("mean_wall_ms"),
        }

    receipt = {
        "schema": "symbioteos.paper30.speculative_draft_shootout.v1",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "target_model": "Qwen4-35B-A3B-CORTEX-v2-Q4_K_M",
        "draft_model": "unsloth/Qwen3.5-0.8B-GGUF (Qwen3.5-0.8B-Q4_K_M.gguf)",
        "tokenizer_exact_match": True,
        "vocab_size": 248077,
        "n_prompts": len(PROMPTS),
        "max_tokens": 200,
        "temperature": 0.0,
        "summary": summary,
        "results": results,
    }
    canon = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode("utf-8")
    receipt["receipt_sha256"] = hashlib.sha256(canon).hexdigest()
    RECEIPT_PATH.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print("\n=== SUMMARY ===")
    print(json.dumps(summary, indent=2))
    print(f"Saved receipt -> {RECEIPT_PATH.name} (SHA:{receipt['receipt_sha256']})")


if __name__ == "__main__":
    main()
