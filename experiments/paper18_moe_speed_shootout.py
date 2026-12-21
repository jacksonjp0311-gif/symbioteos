#!/usr/bin/env python3
"""
SymbioteOS v10.0 / Paper XVIII Bare-Metal Speed & Quality Shootout
==================================================================
Tests 5 exact configurations head-to-head on local Qwen4-35B-A3B-CORTEX-v2
(Q4_K_M, Exclusive GPU, 100% deterministic greedy temperature=0.0):

  A_v9_baseline      : Current v9.0 (-c 16384 -np 2, k=8)
  B_clean_np1_k8     : Single-slot unified KV (-c 8192 -np 1 --kv-unified, k=8)
  C_spec_ngram_k8    : B + lossless --spec-type ngram-map-k4v (k=8)
  D_svd_prune_k6_spec: C + --override-kv qwen4exp.expert_used_count=int:6 (-25% MoE reads)
  E_svd_prune_k4_spec: C + --override-kv qwen4exp.expert_used_count=int:4 (-50% MoE reads)

Measures:
  - True C++ decode speed (timings.predicted_per_second)
  - Prompt prefill speed (timings.prompt_per_second)
  - End-to-end wall-clock latency & tok/s (including warm KV prefix reuse on Turn 2!)
  - Speculative draft acceptance rate (draft_n_accepted / draft_n)
  - Exact lossless equivalence check (C vs B) + factual/code quality accuracy across k=8/6/4!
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

os.environ["HIP_VISIBLE_DEVICES"] = ""
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["ROCR_VISIBLE_DEVICES"] = ""

ROOT = Path(r"<LOCAL_HOME>\.gemini\antigravity\scratch\symbioteos")
SRV_EXE = r"<LOCAL_HOME>\PEGASUS\runtime\llama-qwen4-b12977\llama-server.exe"
GGUF = r"<LOCAL_HOME>\.gemini\antigravity\scratch\qwen4-cortex-v2\hf_release\gguf\Qwen4-35B-A3B-CORTEX-v2-Q4_K_M-00001-of-00003.gguf"
PORT = 18792

SYS_PROMPT = (
    "You are Symbiote, a concise, mathematically precise local cognitive OS. "
    "Answer directly, clearly, and accurately with zero filler."
)

PROMPTS = [
    {
        "id": "open_prose",
        "kind": "prose",
        "user": "Explain in 4 concise sentences why cast iron skillets hold heat more evenly than thin aluminum pans, mentioning thermal mass and conductivity.",
        "check": lambda txt: ("mass" in txt.lower() or "capacity" in txt.lower()) and "conduct" in txt.lower() and len(txt) > 120,
    },
    {
        "id": "code_refactor",
        "kind": "code_spec_friendly",
        "user": (
            "Rewrite this Python function to add type hints, input validation, and an iterative version without recursion, keeping exact behavior:\n"
            "```python\n"
            "def extended_gcd(a, b):\n"
            "    if a == 0:\n"
            "        return b, 0, 1\n"
            "    g, x1, y1 = extended_gcd(b % a, a)\n"
            "    return g, y1 - (b // a) * x1, x1\n"
            "```"
        ),
        "check": lambda txt: "def extended_gcd" in txt and "while" in txt and "int" in txt,
    },
    {
        "id": "telemetry_reasoning",
        "kind": "structured_telemetry",
        "user": (
            "Given live telemetry: Qwen4 open_chat_p=0.942, Mamba open_chat_p=0.311, shift=0.511, raw_margin=+0.0009, "
            "and a Merkle root 9df9f28cefad across 40 hops. Summarize in 4 numbered points why CROSS_DIVERGED fired and what action the policy should take."
        ),
        "check": lambda txt: ("0.511" in txt or "shift" in txt.lower()) and ("0.311" in txt or "mamba" in txt.lower()) and "9df9f28cefad" in txt,
    },
    {
        "id": "exact_logic",
        "kind": "logic_quality",
        "user": (
            "Four boxes A, B, C, D have distinct weights. A is heavier than B. C is heavier than A. D is lighter than B. "
            "List the exact order from heaviest to lightest and state which box is second lightest."
        ),
        "check": lambda txt: ("c" in txt.lower() and "b" in txt.lower()) and ("c > a > b > d" in txt.lower().replace(" ", "") or "c, a, b, d" in txt.lower() or ("second lightest" in txt.lower() and "b" in txt.lower())),
    },
]

CONFIGS = [
    {
        "id": "A_v9_baseline",
        "desc": "Current v9.0 (-c 16384 -np 2, k=8, no spec)",
        "k_experts": 8,
        "extra_args": ["-c", "16384", "-np", "2", "--cache-reuse", "256"],
    },
    {
        "id": "B_clean_np1_k8",
        "desc": "Clean single-slot unified KV (-c 8192 -np 1 --kv-unified, k=8)",
        "k_experts": 8,
        "extra_args": ["-c", "8192", "-np", "1", "--kv-unified", "--cache-reuse", "256"],
    },
    {
        "id": "C_spec_ngram_k8",
        "desc": "Lossless n-gram speculative (--spec-type ngram-map-k4v, k=8)",
        "k_experts": 8,
        "extra_args": [
            "-c", "8192", "-np", "1", "--kv-unified", "--cache-reuse", "256",
            "--spec-type", "ngram-map-k4v", "--spec-draft-n-max", "16",
        ],
    },
    {
        "id": "D_svd_prune_k6_spec",
        "desc": "Paper XVII SVD Top-K Prune (k=6, -25% MoE reads) + lossless ngram spec",
        "k_experts": 6,
        "extra_args": [
            "-c", "8192", "-np", "1", "--kv-unified", "--cache-reuse", "256",
            "--spec-type", "ngram-map-k4v", "--spec-draft-n-max", "16",
            "--override-kv", "qwen4exp.expert_used_count=int:6",
        ],
    },
    {
        "id": "E_svd_prune_k4_spec",
        "desc": "Paper XVII SVD Top-K Prune (k=4, -50% MoE reads) + lossless ngram spec",
        "k_experts": 4,
        "extra_args": [
            "-c", "8192", "-np", "1", "--kv-unified", "--cache-reuse", "256",
            "--spec-type", "ngram-map-k4v", "--spec-draft-n-max", "16",
            "--override-kv", "qwen4exp.expert_used_count=int:4",
        ],
    },
]


def kill_llama() -> None:
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", "Get-Process -Name 'llama-server' -ErrorAction SilentlyContinue | Stop-Process -Force"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    time.sleep(1.0)


def wait_healthy(port: int, proc: subprocess.Popen[Any], log_p: Path) -> float:
    t0 = time.perf_counter()
    for _ in range(90):
        if proc.poll() is not None:
            tail = log_p.read_text(encoding="utf-8", errors="replace")[-1200:]
            raise RuntimeError(f"llama-server exited early rc={proc.returncode}:\n{tail}")
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2) as r:
                if json.loads(r.read().decode("utf-8")).get("status") == "ok":
                    return round(time.perf_counter() - t0, 2)
        except Exception:
            pass
        time.sleep(0.5)
    raise RuntimeError("Timed out waiting for llama-server /health")


def run_prompt(port: int, user_text: str, max_tokens: int = 240) -> dict[str, Any]:
    body = {
        "messages": [
            {"role": "system", "content": SYS_PROMPT},
            {"role": "user", "content": user_text},
        ],
        "max_tokens": max_tokens,
        "temperature": 0.0,
        "seed": 42,
        "stream": False,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=180) as r:
        data = json.loads(r.read().decode("utf-8"))
    wall_s = time.perf_counter() - t0
    txt = (data["choices"][0]["message"].get("content") or "").strip()
    tim = data.get("timings", {})
    pred_n = int(tim.get("predicted_n", 0))
    pred_tps = float(tim.get("predicted_per_second", 0.0))
    prompt_tps = float(tim.get("prompt_per_second", 0.0))
    draft_n = int(tim.get("draft_n", 0))
    draft_acc = int(tim.get("draft_n_accepted", 0))
    return {
        "text": txt,
        "text_sha": hashlib.sha256(txt.encode("utf-8")).hexdigest()[:12],
        "wall_s": round(wall_s, 3),
        "wall_tok_s": round(pred_n / max(wall_s, 1e-4), 2),
        "decode_tok_s": round(pred_tps, 2),
        "prompt_tok_s": round(prompt_tps, 2),
        "predicted_n": pred_n,
        "prompt_n": int(tim.get("prompt_n", 0)),
        "cache_n": int(tim.get("cache_n", 0)),
        "draft_n": draft_n,
        "draft_n_accepted": draft_acc,
        "draft_acc_rate": round(draft_acc / max(draft_n, 1), 4) if draft_n > 0 else 0.0,
    }


def main() -> None:
    kill_llama()
    t_all = time.perf_counter()
    results = []
    baseline_outputs: dict[str, str] = {}

    print("=== Paper XVIII / SymbioteOS Bare-Metal Speed & Quality Shootout (Qwen4-35B-A3B-CORTEX-v2) ===", flush=True)
    for cfg in CONFIGS:
        kill_llama()
        log_p = Path(tempfile.gettempdir()) / f"symbiote_bench_{cfg['id']}.log"
        cmd = [
            SRV_EXE,
            "-m", GGUF,
            "--port", str(PORT),
            "--host", "127.0.0.1",
            "-ngl", "99",
            "-ctk", "q8_0",
            "-ctv", "q8_0",
            "-b", "2048",
            "-ub", "512",
            "--flash-attn", "on",
            "--embeddings",
            "--pooling", "last",
            "--embd-normalize", "-1",
            "--reasoning-format", "deepseek",
            "--reasoning-budget", "768",
            *cfg["extra_args"],
        ]
        print(f"\n[RUN] {cfg['id']}: {cfg['desc']}", flush=True)
        with open(log_p, "w", encoding="utf-8") as lf:
            proc = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT)
            try:
                boot_s = wait_healthy(PORT, proc, log_p)
                # Warmup tiny call so GPU shader/KV buffers are warm
                _ = run_prompt(PORT, "Say OK.", max_tokens=8)

                per_prompt = []
                passes = 0
                exact_matches_b = 0
                for pr in PROMPTS:
                    out = run_prompt(PORT, pr["user"], max_tokens=220)
                    ok_q = bool(pr["check"](out["text"]))
                    if ok_q:
                        passes += 1
                    if cfg["id"] == "B_clean_np1_k8":
                        baseline_outputs[pr["id"]] = out["text"]
                    exact_b = (baseline_outputs.get(pr["id"]) == out["text"]) if pr["id"] in baseline_outputs else None
                    if exact_b is True:
                        exact_matches_b += 1
                    per_prompt.append({
                        "id": pr["id"],
                        "kind": pr["kind"],
                        "quality_pass": ok_q,
                        "exact_match_B": exact_b,
                        "decode_tok_s": out["decode_tok_s"],
                        "wall_tok_s": out["wall_tok_s"],
                        "wall_s": out["wall_s"],
                        "predicted_n": out["predicted_n"],
                        "cache_n": out["cache_n"],
                        "draft_n": out["draft_n"],
                        "draft_n_accepted": out["draft_n_accepted"],
                        "draft_acc_rate": out["draft_acc_rate"],
                        "text_sha": out["text_sha"],
                        "preview": out["text"][:160],
                    })
                    print(
                        f"  {pr['id']:20s} | decode={out['decode_tok_s']:6.2f} tok/s | wall={out['wall_tok_s']:6.2f} tok/s ({out['wall_s']:5.2f}s) "
                        f"| n={out['predicted_n']:3d} cache={out['cache_n']:3d} | draft={out['draft_n_accepted']:3d}/{out['draft_n']:<3d} | qual={'PASS' if ok_q else 'FAIL'}",
                        flush=True,
                    )

                mean_dec = round(sum(x["decode_tok_s"] for x in per_prompt) / len(per_prompt), 2)
                mean_wall = round(sum(x["wall_tok_s"] for x in per_prompt) / len(per_prompt), 2)
                tot_wall_s = round(sum(x["wall_s"] for x in per_prompt), 2)
                peak_dec = round(max(x["decode_tok_s"] for x in per_prompt), 2)
                row = {
                    "id": cfg["id"],
                    "desc": cfg["desc"],
                    "k_experts": cfg["k_experts"],
                    "boot_s": boot_s,
                    "mean_decode_tok_s": mean_dec,
                    "peak_decode_tok_s": peak_dec,
                    "mean_wall_tok_s": mean_wall,
                    "total_wall_s": tot_wall_s,
                    "quality_passed": passes,
                    "quality_total": len(PROMPTS),
                    "exact_matches_vs_B": exact_matches_b if cfg["id"] != "A_v9_baseline" else None,
                    "prompts": per_prompt,
                }
                results.append(row)
                print(
                    f"  ==> SUMMARY {cfg['id']}: mean_decode={mean_dec:.2f} tok/s (peak {peak_dec:.2f}) | mean_wall={mean_wall:.2f} tok/s | tot={tot_wall_s:.2f}s | quality={passes}/{len(PROMPTS)}",
                    flush=True,
                )
            except Exception as e:
                print(f"  [ERROR] {cfg['id']} failed: {e}", flush=True)
                results.append({"id": cfg["id"], "desc": cfg["desc"], "error": str(e)})
            finally:
                try:
                    proc.terminate()
                    proc.wait(timeout=6)
                except Exception:
                    try:
                        proc.kill()
                    except Exception:
                        pass
                kill_llama()

    # Compute exact speedups vs A_v9_baseline
    base_dec = next((r["mean_decode_tok_s"] for r in results if r["id"] == "A_v9_baseline" and "mean_decode_tok_s" in r), 1.0)
    for r in results:
        if "mean_decode_tok_s" in r:
            r["speedup_vs_v9_baseline"] = round(r["mean_decode_tok_s"] / max(base_dec, 1e-6), 3)

    receipt = {
        "schema_version": "cortex.paper18.moe_speed_shootout.v1",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "model": "Qwen4-35B-A3B-CORTEX-v2-Q4_K_M",
        "runtime_seconds": round(time.perf_counter() - t_all, 2),
        "results": results,
    }
    payload = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode("utf-8")
    receipt["receipt_sha256"] = hashlib.sha256(payload).hexdigest()
    out_p = ROOT / "receipts" / "paper18_moe_speed_shootout_receipt.json"
    out_p.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(f"\n=== SEALED SPEED SHOOTOUT RECEIPT: {out_p} (SHA-256: {receipt['receipt_sha256']}) ===", flush=True)


if __name__ == "__main__":
    main()
