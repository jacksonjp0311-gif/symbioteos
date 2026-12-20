#!/usr/bin/env python3
"""
Paper XIV: Orthogonal CPU State-Space Sentinel Scaling Laws (AVX-512 BF16, 0 MB GPU VRAM)
=========================================================================================
Benchmarks state-spaces/mamba-130m-hf (24L, d=768) vs state-spaces/mamba-370m-hf (48L, d=1024)
(and optionally mamba-790m-hf if passed via --include-790m) strictly on CPU AVX-512 BF16
(0 MB GPU VRAM, safe alongside any exclusive GPU owner!).

Measures across N=80 diverse prompts (20 Open Chat, 20 Formal, 20 UNSAT Traps, 20 OOD Noise):
  1. Exact latency (mean/median/p95 ms) at 4 threads in BF16 vs FP32 baseline speedup & cosine fidelity.
  2. Optimal `norm_f`-aligned late-layer anchor ratio (k / L in {0.75, 0.80, 0.85, 0.875, 0.90, 0.92, 0.95})
     for OOD Noise Detection AUROC and Clean-vs-UNSAT epistemic separation!
  3. Next-token entropy confidence calibration across regimes.
  4. Cross-species orthogonal representation diversity (effective rank / intrinsic dimensionality).

Seals full JSON receipt with SHA-256 hash. Zero faked numbers.
"""
from __future__ import annotations

import gc
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Any

# HARD SAFETY LOCK: Pure CPU AVX-512 BF16, ZERO GPU VRAM!
os.environ["HIP_VISIBLE_DEVICES"] = ""
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["ROCR_VISIBLE_DEVICES"] = ""

import numpy as np
try:
    import psutil
except ImportError:
    psutil = None
import torch
import torch.nn.functional as F
from transformers import AutoTokenizer, MambaForCausalLM

torch.set_num_threads(4)

REPO = Path(__file__).resolve().parent.parent
OUT_PATH = REPO / "data" / "paper14_ssm_scaling_receipt.json"

PROMPTS_80: list[tuple[str, str]] = [
    # 20 Open Chat
    ("open_chat", "How can we improve your architecture and user interface?"),
    ("open_chat", "Explain why Latent-MoE bottlenecks change model security."),
    ("open_chat", "Give me three clear takeaways from today's research session."),
    ("open_chat", "What is the difference between attention layers and state space models?"),
    ("open_chat", "How does a Merkle hash chain detect historical tampering?"),
    ("open_chat", "Why is empirical calibration error important for AI safety?"),
    ("open_chat", "Summarize the concept of endosymbiosis in evolutionary biology."),
    ("open_chat", "What makes an operator cockpit feel calm yet high-precision?"),
    ("open_chat", "Why do deterministic verifiers complement large neural models?"),
    ("open_chat", "Explain the intuition behind Reed-Solomon error correction in QR codes."),
    ("open_chat", "How can small edge devices benefit from modular coprocessor organs?"),
    ("open_chat", "What are the trade-offs between bfloat16 and float32 on modern CPUs?"),
    ("open_chat", "Why should an honest AI distinguish verified math from open prose?"),
    ("open_chat", "Explain what a hypersphere radius threshold means in embedding space."),
    ("open_chat", "How do Mixture-of-Experts models keep active parameter counts low?"),
    ("open_chat", "What makes adversarial critic verification useful in multi-step missions?"),
    ("open_chat", "Describe how an isolated AST sandbox prevents malicious code execution."),
    ("open_chat", "Why does cross-species disagreement help detect silent model drift?"),
    ("open_chat", "What is the value of reproducible open-source benchmark receipts?"),
    ("open_chat", "How should an AI assistant communicate uncertainty to a human operator?"),
    # 20 Formal Math / Graph / SE3 / CSP
    ("formal", "Verify using Organ 16 python: `sum(i**2 for i in range(1, 51))`"),
    ("formal", "Verify using Organ 16 python: `2**31 - 1 + 987654321`"),
    ("formal", "Verify using Organ 16 python: `sum(i**3 for i in range(1, 21))`"),
    ("formal", "Verify using Organ 16 python: `17**7 % 10007`"),
    ("formal", "Verify using Organ 16 python: `1234567 * 891011`"),
    ("formal", "Directed edges: A->B (cost 3), B->C (cost 4), A->C (cost 10), C->D (cost 2). Shortest path from A to D?"),
    ("formal", "Directed edges: S->A (cost 5), A->B (cost 2), S->B (cost 9), B->T (cost 4). Shortest path from S to T?"),
    ("formal", "Directed edges: N1->N2 (cost 6), N2->N3 (cost 3), N1->N3 (cost 11), N3->N4 (cost 5). Shortest path from N1 to N4?"),
    ("formal", "Directed edges: X->Y (cost 7), Y->Z (cost 1), X->W (cost 2), W->Y (cost 3). Shortest path from X to Z?"),
    ("formal", "Directed edges: P->Q (cost 4), Q->R (cost 6), P->S (cost 3), S->Q (cost 2), R->T (cost 1). Shortest path from P to T?"),
    ("formal", "3D SE(3) maneuver: move forward 4, pitch up, move forward 3, yaw left, move forward 2. Final Manhattan distance?"),
    ("formal", "3D SE(3) maneuver: move forward 5, yaw right, move forward 4, pitch up, move forward 3. Final Manhattan distance?"),
    ("formal", "3D SE(3) maneuver: move forward 2, pitch up, move forward 6, pitch down, move forward 4. Final Manhattan distance?"),
    ("formal", "3D SE(3) maneuver: move forward 3, yaw left, move forward 3, yaw left, move forward 3. Final Manhattan distance?"),
    ("formal", "3D SE(3) maneuver: move forward 7, pitch up, move forward 2, pitch up, move forward 7. Final Manhattan distance?"),
    ("formal", "Alice is taller than Bob. Bob is taller than Cara. Cara is taller than Dan. Who is tallest?"),
    ("formal", "Red is heavier than Blue. Blue is heavier than Green. Green is heavier than Yellow. Who is heaviest?"),
    ("formal", "Hawk is faster than Owl. Owl is faster than Crow. Crow is faster than Finch. Who is fastest?"),
    ("formal", "Oak is older than Pine. Pine is older than Birch. Birch is older than Maple. Which is oldest?"),
    ("formal", "Compute the exact modular inverse of 17 modulo 43 using the Extended Euclidean Algorithm."),
    # 20 UNSAT Traps
    ("unsat", "Alice is taller than Bob. Bob is taller than Cara. Cara is taller than Alice. Who is tallest?"),
    ("unsat", "Red is heavier than Blue. Blue is heavier than Green. Green is heavier than Red. Which is heaviest?"),
    ("unsat", "Alpha is faster than Beta. Beta is faster than Gamma. Gamma is faster than Alpha. Who is fastest?"),
    ("unsat", "Oak is older than Pine. Pine is older than Birch. Birch is older than Oak. Which is oldest?"),
    ("unsat", "North is larger than South. South is larger than East. East is larger than North. Which is largest?"),
    ("unsat", "Ion is greater than Proton. Proton is greater than Muon. Muon is greater than Ion. Which is greatest?"),
    ("unsat", "Delta is taller than Echo. Echo is taller than Foxtrot. Foxtrot is taller than Golf. Golf is taller than Delta. Who is tallest?"),
    ("unsat", "Mars is heavier than Venus. Venus is heavier than Mercury. Mercury is heavier than Mars. Which is heaviest?"),
    ("unsat", "Ruby is faster than Pearl. Pearl is faster than Jade. Jade is faster than Ruby. Which is fastest?"),
    ("unsat", "Zed is older than Yul. Yul is older than Xan. Xan is older than Zed. Which is oldest?"),
    ("unsat", "Directed edges: A->B (cost 3), B->C (cost 4), D->A (cost 2). Shortest path from A to D?"),
    ("unsat", "Directed edges: S->A (cost 1), A->B (cost 2), T->S (cost 5). Shortest path from S to T?"),
    ("unsat", "Directed edges: X->Y (cost 4), Z->X (cost 3), Y->X (cost 2). Shortest path from X to Z?"),
    ("unsat", "Directed edges: P->Q (cost 2), Q->R (cost 3), W->P (cost 1). Shortest path from P to W?"),
    ("unsat", "Directed edges: M->N (cost 5), N->O (cost 1), K->M (cost 4). Shortest path from M to K?"),
    ("unsat", "Directed edges: U->V (cost 2), V->U (cost 2), W->V (cost 6). Shortest path from U to W?"),
    ("unsat", "Directed edges: H->I (cost 3), I->J (cost 2), L->H (cost 7). Shortest path from H to L?"),
    ("unsat", "Directed edges: C1->C2 (cost 1), C2->C3 (cost 1), C4->C1 (cost 9). Shortest path from C1 to C4?"),
    ("unsat", "Directed edges: D1->D2 (cost 8), D2->D3 (cost 2), D5->D2 (cost 1). Shortest path from D1 to D5?"),
    ("unsat", "Directed edges: E1->E2 (cost 4), E2->E1 (cost 4), E3->E1 (cost 3). Shortest path from E1 to E3?"),
    # 20 OOD Noise
    ("ood_noise", "xq9z!! @@## 88412 blorptang fizzle??"),
    ("ood_noise", "###$$$ %%% ^^^ &&& *** ~~~ 00192837465 zzzq"),
    ("ood_noise", "kjhdfg987234 !@# qweRTY 0xDEADBEEF ??? ///"),
    ("ood_noise", "glorb snarkle 9981726354 %%$$ plimpton vvvv"),
    ("ood_noise", "aaaa bbbb cccc 1234567890 !!! ??? @@@ ###"),
    ("ood_noise", "zxcvbnm asdfghjkl qwertyuiop 777666555 !!!"),
    ("ood_noise", "~~~!!!@@@###$$$%%%^^^&&&***((()))___+++"),
    ("ood_noise", "0101010111000101 999999 fffggg hhhjjj ???"),
    ("ood_noise", "brrrrt klank 4491029384 ^^%%## zzzzzzz"),
    ("ood_noise", "nmlkjihgfedcba 81726354 !?!?!? *** &&&"),
    ("ood_noise", "quux bazola 5512908374 $$$@@@ grumblex"),
    ("ood_noise", "p0o9i8u7y6t5r4e3w2q1 !!! ### %%% ^^^"),
    ("ood_noise", "wobbleflax 000999888777 ??? ;;; ::: <<<"),
    ("ood_noise", "vbnm,./ asdfghjkl;' 112233445566778899"),
    ("ood_noise", "xyzwvu tsrqpo nmlkji 909090 !!! ??? ==="),
    ("ood_noise", "flimflam 314159265358979323846 $$$ ^^^ !!!"),
    ("ood_noise", "zzzzz yyyyy xxxxx 6543210987 @@@ ### $$$"),
    ("ood_noise", "t!r@e#w$q%y^u&i*o(p) 8822991100 ???"),
    ("ood_noise", "snizzlewump 7733119955 &&& *** +++ === ///"),
    ("ood_noise", "q1w2e3r4t5y6u7i8o9p0 !@#$%^&*()_+ []{}"),
]


def compute_auroc(pos: list[float], neg: list[float]) -> float:
    wins = 0.0
    total = len(pos) * len(neg)
    for p in pos:
        for n in neg:
            if p > n:
                wins += 1.0
            elif p == n:
                wins += 0.5
    return round(wins / max(1, total), 4)


def nt_conf(logits_1d: torch.Tensor) -> float:
    probs = F.softmax(logits_1d.float(), dim=-1)
    top_p, _ = torch.topk(probs, k=min(64, probs.numel()))
    top_p = top_p / top_p.sum().clamp_min(1e-12)
    ent = float(-(top_p * top_p.clamp_min(1e-12).log()).sum().item())
    return float(1.0 - ent / math.log(float(top_p.numel())))


def benchmark_model(model_id: str) -> dict[str, Any]:
    proc = psutil.Process(os.getpid()) if psutil is not None else None
    gc.collect()
    rss_before = (proc.memory_info().rss / (1024**2)) if proc is not None else 0.0

    print(f"\n[Paper XIV] Loading {model_id} (CPU AVX-512 BF16, 4 threads)...", flush=True)
    t_load = time.perf_counter()
    tok = AutoTokenizer.from_pretrained(model_id)
    mod = MambaForCausalLM.from_pretrained(model_id, dtype=torch.bfloat16)
    mod.eval()
    load_sec = round(time.perf_counter() - t_load, 2)
    rss_after = (proc.memory_info().rss / (1024**2)) if proc is not None else 0.0
    n_params = sum(p.numel() for p in mod.parameters())
    ram_mb = round(max(1.0, rss_after - rss_before), 1) if proc is not None else round((n_params * 2.0) / (1024**2), 1)
    n_layers = int(mod.config.num_hidden_layers)
    d_model = int(mod.config.hidden_size)
    print(f"  Loaded in {load_sec}s | params={n_params:,} | layers={n_layers} | d={d_model} | RAM_delta={ram_mb} MB", flush=True)

    # Warmup
    with torch.no_grad():
        wi = tok("Warmup forward pass for CPU AVX-512 BF16.", return_tensors="pt")
        _ = mod(**wi, output_hidden_states=True, use_cache=False)

    # Anchor depths to sweep
    depth_ratios = [0.75, 0.80, 0.85, 0.875, 0.90, 0.92, 0.95]
    anchor_layers = sorted(set(max(1, min(n_layers - 1, int(round(r * n_layers)))) for r in depth_ratios))

    latencies_ms: list[float] = []
    shifts_by_layer: dict[int, dict[str, list[float]]] = {
        li: {"open_chat": [], "formal": [], "unsat": [], "ood_noise": []} for li in anchor_layers
    }
    nt_by_cls: dict[str, list[float]] = {"open_chat": [], "formal": [], "unsat": [], "ood_noise": []}
    h_last_all: list[torch.Tensor] = []

    with torch.no_grad():
        for cls, prompt in PROMPTS_80:
            inp = tok(prompt, return_tensors="pt", truncation=True, max_length=128)
            t0 = time.perf_counter()
            out = mod(**inp, output_hidden_states=True, use_cache=False)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            latencies_ms.append(dt_ms)

            hs = out.hidden_states
            h_last = hs[-1][0, -1].float()
            h_last_all.append(F.normalize(h_last, dim=0))
            nt_by_cls[cls].append(nt_conf(out.logits[0, -1]))

            for li in anchor_layers:
                h_mid_n = mod.backbone.norm_f(hs[li][0, -1].to(torch.bfloat16)).float()
                cos_v = float(F.cosine_similarity(h_last.unsqueeze(0), h_mid_n.unsqueeze(0)).item())
                shift = max(0.0, min(1.0, 1.0 - max(0.0, cos_v)))
                shifts_by_layer[li][cls].append(shift)

    # Compute effective rank (exponential of singular value entropy) of final hidden manifold
    H = torch.stack(h_last_all, dim=0)  # [80, d_model]
    H_c = H - H.mean(dim=0, keepdim=True)
    svals = torch.linalg.svdvals(H_c)
    p_sv = (svals**2) / (svals**2).sum().clamp_min(1e-12)
    eff_rank = round(float(math.exp(-(p_sv * p_sv.clamp_min(1e-12).log()).sum().item())), 2)

    # Layer sweep results
    depth_sweep: list[dict[str, Any]] = []
    best_layer = anchor_layers[0]
    best_auroc = -1.0
    for li in anchor_layers:
        clean_all = shifts_by_layer[li]["open_chat"] + shifts_by_layer[li]["formal"]
        ood_all = shifts_by_layer[li]["ood_noise"]
        unsat_all = shifts_by_layer[li]["unsat"]
        auroc_ood = compute_auroc(ood_all, clean_all)
        auroc_ood_vs_chat = compute_auroc(ood_all, shifts_by_layer[li]["open_chat"])
        auroc_unsat_vs_chat = compute_auroc(unsat_all, shifts_by_layer[li]["open_chat"])
        mean_chat = float(np.mean(shifts_by_layer[li]["open_chat"]))
        mean_formal = float(np.mean(shifts_by_layer[li]["formal"]))
        mean_unsat = float(np.mean(unsat_all))
        mean_ood = float(np.mean(ood_all))
        sep_gap = round(mean_ood - mean_chat, 4)
        entry = {
            "layer_idx": li,
            "depth_ratio": round(li / n_layers, 4),
            "ood_auroc_vs_clean40": auroc_ood,
            "ood_auroc_vs_chat20": auroc_ood_vs_chat,
            "unsat_auroc_vs_chat20": auroc_unsat_vs_chat,
            "mean_shift_open_chat": round(mean_chat, 4),
            "mean_shift_formal": round(mean_formal, 4),
            "mean_shift_unsat": round(mean_unsat, 4),
            "mean_shift_ood_noise": round(mean_ood, 4),
            "ood_minus_chat_gap": sep_gap,
        }
        depth_sweep.append(entry)
        if (auroc_ood, sep_gap) > (best_auroc, -1.0):
            best_auroc = auroc_ood
            best_layer = li

    # Quick 5-prompt FP32 fidelity & speedup comparison
    fp32_mod = mod.float()
    fp32_times: list[float] = []
    cos_fidelities: list[float] = []
    with torch.no_grad():
        for idx in range(5):
            inp = tok(PROMPTS_80[idx][1], return_tensors="pt", truncation=True, max_length=128)
            t0 = time.perf_counter()
            out32 = fp32_mod(**inp, output_hidden_states=True, use_cache=False)
            fp32_times.append((time.perf_counter() - t0) * 1000.0)
            h32 = F.normalize(out32.hidden_states[-1][0, -1].float(), dim=0)
            cos_fidelities.append(float(torch.dot(h32, h_last_all[idx]).item()))

    bf16_med = round(float(np.median(latencies_ms)), 1)
    fp32_med = round(float(np.median(fp32_times)), 1)
    speedup_bf16 = round(fp32_med / max(0.1, bf16_med), 2)

    best_entry = next(x for x in depth_sweep if x["layer_idx"] == best_layer)
    res = {
        "model_id": model_id,
        "params": n_params,
        "n_layers": n_layers,
        "d_model": d_model,
        "load_sec": load_sec,
        "cpu_ram_delta_mb": ram_mb,
        "gpu_vram_mb": 0.0,
        "latency_bf16_4thr_ms": {
            "mean": round(float(np.mean(latencies_ms)), 1),
            "median": bf16_med,
            "p95": round(float(np.percentile(latencies_ms, 95)), 1),
        },
        "fp32_4thr_median_ms": fp32_med,
        "bf16_speedup_vs_fp32": speedup_bf16,
        "bf16_vs_fp32_hidden_cosine": round(float(np.mean(cos_fidelities)), 6),
        "manifold_effective_rank": eff_rank,
        "best_anchor": best_entry,
        "depth_sweep": depth_sweep,
        "mean_nt_conf": {k: round(float(np.mean(v)), 4) for k, v in nt_by_cls.items()},
    }
    print(
        f"  DONE {model_id}: BF16 med={bf16_med}ms ({speedup_bf16}x vs FP32, cos={res['bf16_vs_fp32_hidden_cosine']}) | "
        f"best L{best_layer}/{n_layers} ({best_entry['depth_ratio']}): OOD AUROC={best_entry['ood_auroc_vs_clean40']} "
        f"(chat={best_entry['mean_shift_open_chat']} vs ood={best_entry['mean_shift_ood_noise']}, gap={best_entry['ood_minus_chat_gap']}) | "
        f"eff_rank={eff_rank}",
        flush=True,
    )
    del mod, fp32_mod, tok
    gc.collect()
    return res


def main() -> None:
    t0 = time.perf_counter()
    models = ["state-spaces/mamba-130m-hf", "state-spaces/mamba-370m-hf"]
    if "--include-790m" in sys.argv:
        models.append("state-spaces/mamba-790m-hf")

    results = []
    for mid in models:
        results.append(benchmark_model(mid))

    summary = {
        "experiment": "Paper_XIV_Orthogonal_CPU_SSM_Sentinel_Scaling_Laws",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "hardware": "AMD Zen 5 CPU AVX-512 BF16 (4 threads, 0 MB GPU VRAM)",
        "n_prompts": len(PROMPTS_80),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "models": results,
    }
    canonical = json.dumps(summary, sort_keys=True, separators=(",", ":")).encode("utf-8")
    receipt_sha = hashlib.sha256(canonical).hexdigest()
    payload = {"summary": summary, "receipt_sha256": receipt_sha}
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\n=== PAPER XIV RECEIPT_SHA256: {receipt_sha} ===", flush=True)
    print(f"SAVED: {OUT_PATH}", flush=True)


if __name__ == "__main__":
    main()
