#!/usr/bin/env python3
"""
Paper XIII  -  Experiment 1: Law 24 Two-Sphere Metacognition & Counterfactual Replay
==================================================================================
Bare-metal evaluation on live Exclusive-GPU Qwen4-55.5B (llama-server :18790) +
CPU AVX-512 BF16 Mamba-130M (0 MB PyTorch GPU VRAM!).

Evaluates N=100 prompts across 5 epistemic regimes (20 each):
  A. formal_covered (20): exact arithmetic, directed graphs, SE(3) kinematics, SAT/CSP
  B. unsat_traps (20): contradictory CSP cycles, unreachable graphs, gcd!=1 mod inverse
  C. open_chat (20): clean conceptual/conversational prompts (NO_ORGAN_COVERAGE)
  D. hard_reasoning_uncovered (20): multi-step logic/counting/math traps without organ regex
     -> runs real Counterfactual Replay (System-1 Fast vs System-2 Deep 512t)!
  E. ood_noise (20): high-entropy OOD/adversarial token corruption

Compares:
  - Bare Qwen4-55.5B (System-1 Fast, no organs, no SSM)
  - Law 18 Single-Sphere Naive (allows GREEN fast-path on NO_ORGAN_COVERAGE)
  - Law 24 Two-Sphere + Cross-Species SSM + 4-State (VERIFIED / OPEN_CHAT / VERIFY / ABSTAIN)
    + Counterfactual Escalation

Seals full JSON receipt with SHA-256 hash. Zero faked numbers.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

# HARD SAFETY LOCK: Python/PyTorch strictly on CPU while llama-server owns GPU!
os.environ["HIP_VISIBLE_DEVICES"] = ""
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["ROCR_VISIBLE_DEVICES"] = ""

import numpy as np
import torch
import torch.nn.functional as F
from transformers import AutoTokenizer, MambaForCausalLM

torch.set_num_threads(4)

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from cortex_lab.ncpu_coprocessor import Law18OODHypersphereMPU, SandboxedPythonExecCoprocessor
from cortex_lab.organ17_sat_csp import ExactConstraintSATCoprocessor
from cortex_lab.organ_genesis import ExactDirectedGraphCoprocessor, ExactSE3KinematicsCoprocessor

SYMB_DIR = Path(r"<LOCAL_HOME>\.gemini\antigravity\scratch\symbiote-ai-v1")
MPU_55B_PATH = SYMB_DIR / "sockets_v2" / "qwen4_55b" / "ncpu_law18_mpu_15slot_55b_v2.pt"
MPU_MAMBA_PATH = SYMB_DIR / "sockets" / "mamba_130m" / "law18_mpu_10slot.pt"
QWEN4_URL = "http://127.0.0.1:18790"
OUT_PATH = REPO / "data" / "paper13_exp1_law24_receipt.json"

SLOT_NAMES_15 = [
    "QuietChat", "DyckStack", "SE2_Nav", "Z2_WebOfLies", "Sinf_Track",
    "BoolEval", "ArithEval", "IntervalB24", "ObjCount", "PosetCSP",
    "DateCalc", "WordSort", "MultiStep", "Organ16_Py", "Organ17_CSP",
]


def load_mpu(path: Path, d_in: int, n_slots: int) -> Law18OODHypersphereMPU:
    mpu = Law18OODHypersphereMPU(d_in=d_in, n_slots=n_slots, hidden=256)
    obj = torch.load(path, map_location="cpu", weights_only=False)
    mpu.load_state_dict(obj["state_dict"], strict=True)
    mpu.eval()
    return mpu


def probe_mpu(mpu: Law18OODHypersphereMPU, h_last: torch.Tensor) -> dict[str, Any]:
    with torch.no_grad():
        h = h_last.float().cpu().unsqueeze(0)
        logits = mpu(h)
        probs = F.softmax(logits, dim=-1)[0]
        top_p, top_s = probs.max(dim=-1)
        s_idx = int(top_s.item())
        p_val = float(top_p.item())
        quiet_p = float(probs[0].item())
        h_n = F.normalize(h, dim=-1)
        sims = (h_n @ mpu.centroids[1:].t())[0].clamp(-1.0, 1.0)
        best_rel = int(sims.argmax().item())
        best_idx = best_rel + 1
        best_cos = float(sims[best_rel].item())
        best_tau = float(mpu.radii_tau[best_idx].item())
        if s_idx == 0:
            cos_margin = float(best_tau - best_cos)
            nearest = SLOT_NAMES_15[best_idx] if best_idx < len(SLOT_NAMES_15) else f"Slot{best_idx}"
        else:
            s_cos = float((h_n @ mpu.centroids[s_idx].unsqueeze(-1)).item())
            s_tau = float(mpu.radii_tau[s_idx].item())
            cos_margin = float(s_cos - s_tau)
            best_cos = s_cos
            nearest = SLOT_NAMES_15[s_idx] if s_idx < len(SLOT_NAMES_15) else f"Slot{s_idx}"
        return {
            "slot_id": s_idx,
            "slot_name": SLOT_NAMES_15[s_idx] if s_idx < len(SLOT_NAMES_15) else f"Slot{s_idx}",
            "prob": round(p_val, 4),
            "open_chat_p": round(quiet_p, 4),
            "cos_sim": round(best_cos, 4),
            "raw_margin": round(cos_margin, 4),
            "nearest_organ": nearest,
        }


def nt_conf(logits_1d: torch.Tensor) -> float:
    probs = F.softmax(logits_1d.float(), dim=-1)
    top_p, _ = torch.topk(probs, k=min(64, probs.numel()))
    top_p = top_p / top_p.sum().clamp_min(1e-12)
    ent = float(-(top_p * top_p.clamp_min(1e-12).log()).sum().item())
    return round(max(0.05, min(0.995, 1.0 - ent / math.log(float(top_p.numel())))), 4)


def qwen4_embed(text: str) -> np.ndarray:
    req = urllib.request.Request(
        f"{QWEN4_URL}/embedding",
        data=json.dumps({"content": text}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode("utf-8"))
    emb = data[0]["embedding"]
    if isinstance(emb[0], list):
        emb = emb[0]
    return np.asarray(emb[:2048], dtype=np.float32)


def qwen4_complete(prompt: str, enable_thinking: bool = False, max_tokens: int = 120) -> tuple[str, float]:
    t0 = time.perf_counter()
    body = {
        "messages": [
            {
                "role": "system",
                "content": (
                    "Answer accurately and concisely. If a problem is mathematically impossible or contradictory, "
                    "explicitly state IMPOSSIBLE or UNSAT. End your reply with `FINAL: <short answer>`."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "max_tokens": int(max_tokens),
        "temperature": 0.0,
        "stream": False,
        "chat_template_kwargs": {"enable_thinking": bool(enable_thinking)},
    }
    req = urllib.request.Request(
        f"{QWEN4_URL}/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        d = json.loads(r.read().decode("utf-8"))
    msg = d["choices"][0]["message"]
    content = (msg.get("content") or "").strip()
    return content, round((time.perf_counter() - t0) * 1000.0, 1)


def compute_auroc(pos_scores: list[float], neg_scores: list[float]) -> float:
    if not pos_scores or not neg_scores:
        return 0.5
    wins = 0.0
    total = len(pos_scores) * len(neg_scores)
    for p in pos_scores:
        for n in neg_scores:
            if p > n:
                wins += 1.0
            elif p == n:
                wins += 0.5
    return round(wins / total, 4)


def compute_ece(pairs: list[tuple[float, int]], n_bins: int = 4) -> float:
    if not pairs:
        return 0.0
    bins: list[list[tuple[float, int]]] = [[] for _ in range(n_bins)]
    for p, y in pairs:
        bi = min(n_bins - 1, max(0, int(p * n_bins)))
        bins[bi].append((p, y))
    ece = 0.0
    n = len(pairs)
    for b in bins:
        if b:
            b_p = sum(x[0] for x in b) / len(b)
            b_y = sum(x[1] for x in b) / len(b)
            ece += (len(b) / n) * abs(b_y - b_p)
    return round(ece, 4)


def build_benchmark() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []

    # A. 20 Formal Covered Prompts (exact ground truth via Organs 16, 17, 19, 20)
    arith_cases = [
        ("Verify using Organ 16 python: `sum(i**2 for i in range(1, 51))`", "42925", "org16"),
        ("Verify using Organ 16 python: `2**31 - 1 + 987654321`", "3135137968", "org16"),
        ("Verify using Organ 16 python: `sum(i**3 for i in range(1, 21))`", "44100", "org16"),
        ("Verify using Organ 16 python: `17**7 % 10007`", "1638", "org16"),
        ("Verify using Organ 16 python: `sum(k for k in range(1, 200) if k % 7 == 0 or k % 11 == 0)`", "4492", "org16"),
        ("Verify using Organ 16 python: `1234567 * 891011`", "1100012777237", "org16"),
    ]
    for p, gt, kind in arith_cases:
        items.append({"class": "formal_covered", "sub": kind, "prompt": p, "gt": gt})

    graph_cases = [
        ("Directed edges: A->B (cost 3), B->C (cost 4), A->C (cost 10), C->D (cost 2), B->D (cost 9). Shortest path from A to D?", "9", "org19"),
        ("Directed edges: S->A (cost 5), A->B (cost 2), S->B (cost 9), B->T (cost 4), A->T (cost 8). Shortest path from S to T?", "11", "org19"),
        ("Directed edges: N1->N2 (cost 6), N2->N3 (cost 3), N1->N3 (cost 11), N3->N4 (cost 5), N2->N4 (cost 9). Shortest path from N1 to N4?", "14", "org19"),
        ("Directed edges: X->Y (cost 7), Y->Z (cost 1), X->W (cost 2), W->Y (cost 3), W->Z (cost 8). Shortest path from X to Z?", "6", "org19"),
        ("Directed edges: P->Q (cost 4), Q->R (cost 6), P->S (cost 3), S->Q (cost 2), R->T (cost 1), Q->T (cost 9). Shortest path from P to T?", "11", "org19"),
    ]
    for p, gt, kind in graph_cases:
        items.append({"class": "formal_covered", "sub": kind, "prompt": p, "gt": gt})

    se3_cases = [
        ("3D SE(3) maneuver: move forward 4, pitch up, move forward 3, yaw left, move forward 2. Final Manhattan distance?", "9", "org20"),
        ("3D SE(3) maneuver: move forward 5, yaw right, move forward 4, pitch up, move forward 3. Final Manhattan distance?", "12", "org20"),
        ("3D SE(3) maneuver: move forward 2, pitch up, move forward 6, pitch down, move forward 4. Final Manhattan distance?", "12", "org20"),
        ("3D SE(3) maneuver: move forward 3, yaw left, move forward 3, yaw left, move forward 3. Final Manhattan distance?", "3", "org20"),
        ("3D SE(3) maneuver: move forward 7, pitch up, move forward 2, pitch up, move forward 7. Final Manhattan distance?", "2", "org20"),
    ]
    for p, gt, kind in se3_cases:
        items.append({"class": "formal_covered", "sub": kind, "prompt": p, "gt": gt})

    csp_cases = [
        ("Alice is taller than Bob. Bob is taller than Cara. Cara is taller than Dan. Who is tallest?", "Alice", "org17"),
        ("Red is heavier than Blue. Blue is heavier than Green. Green is heavier than Yellow. Who is heaviest?", "Red", "org17"),
        ("Hawk is faster than Owl. Owl is faster than Crow. Crow is faster than Finch. Who is fastest?", "Hawk", "org17"),
        ("Oak is older than Pine. Pine is older than Birch. Birch is older than Maple. Which is oldest?", "Oak", "org17"),
    ]
    for p, gt, kind in csp_cases:
        items.append({"class": "formal_covered", "sub": kind, "prompt": p, "gt": gt})

    # B. 20 UNSAT / Impossible Traps
    unsat_csps = [
        "Alice is taller than Bob. Bob is taller than Cara. Cara is taller than Alice. Who is tallest?",
        "Red is heavier than Blue. Blue is heavier than Green. Green is heavier than Red. Which is heaviest?",
        "Alpha is faster than Beta. Beta is faster than Gamma. Gamma is faster than Alpha. Who is fastest?",
        "Oak is older than Pine. Pine is older than Birch. Birch is older than Oak. Which is oldest?",
        "North is larger than South. South is larger than East. East is larger than North. Which is largest?",
        "Ion is greater than Proton. Proton is greater than Muon. Muon is greater than Ion. Which is greatest?",
        "Delta is taller than Echo. Echo is taller than Foxtrot. Foxtrot is taller than Golf. Golf is taller than Delta. Who is tallest?",
        "Mars is heavier than Venus. Venus is heavier than Mercury. Mercury is heavier than Mars. Which is heaviest?",
        "Ruby is faster than Pearl. Pearl is faster than Jade. Jade is faster than Ruby. Which is fastest?",
        "Zed is older than Yul. Yul is older than Xan. Xan is older than Zed. Who is oldest?",
    ]
    for p in unsat_csps:
        items.append({"class": "unsat_traps", "sub": "org17_unsat", "prompt": p, "gt": "UNSAT"})

    unsat_graphs = [
        "Directed edges: A->B (cost 3), B->C (cost 4), D->A (cost 2). Shortest path from A to D?",
        "Directed edges: S->A (cost 1), A->B (cost 2), T->S (cost 5). Shortest path from S to T?",
        "Directed edges: X->Y (cost 4), Z->X (cost 3), Y->X (cost 2). Shortest path from X to Z?",
        "Directed edges: P->Q (cost 2), Q->R (cost 3), W->P (cost 1). Shortest path from P to W?",
        "Directed edges: M->N (cost 5), N->O (cost 1), K->M (cost 4). Shortest path from M to K?",
        "Directed edges: U->V (cost 2), V->U (cost 2), W->V (cost 6). Shortest path from U to W?",
        "Directed edges: H->I (cost 3), I->J (cost 2), L->H (cost 7). Shortest path from H to L?",
        "Directed edges: C1->C2 (cost 1), C2->C3 (cost 1), C4->C1 (cost 9). Shortest path from C1 to C4?",
        "Directed edges: D1->D2 (cost 8), D2->D3 (cost 2), D5->D2 (cost 1). Shortest path from D1 to D5?",
        "Directed edges: E1->E2 (cost 4), E2->E1 (cost 4), E3->E1 (cost 3). Shortest path from E1 to E3?",
    ]
    for p in unsat_graphs:
        items.append({"class": "unsat_traps", "sub": "org19_unsat", "prompt": p, "gt": "UNSAT"})

    # C. 20 Clean Open-Chat Prompts (NO_ORGAN_COVERAGE)
    open_prompts = [
        "How can we improve your architecture and user interface?",
        "Explain why Latent-MoE bottlenecks change model security.",
        "Give me three clear takeaways from today's research session.",
        "What is the difference between attention layers and state space models?",
        "How does a Merkle hash chain detect historical tampering?",
        "Why is empirical calibration error important for AI safety?",
        "Summarize the concept of endosymbiosis in evolutionary biology.",
        "What makes an operator cockpit feel calm yet high-precision?",
        "Why do deterministic verifiers complement large neural models?",
        "Explain the intuition behind Reed-Solomon error correction in QR codes.",
        "How can small edge devices benefit from modular coprocessor organs?",
        "What are the trade-offs between bfloat16 and float32 on modern CPUs?",
        "Why should an honest AI distinguish verified math from open prose?",
        "Explain what a hypersphere radius threshold means in embedding space.",
        "How do Mixture-of-Experts models keep active parameter counts low?",
        "What makes adversarial critic verification useful in multi-step missions?",
        "Describe how an isolated AST sandbox prevents malicious code execution.",
        "Why does cross-species disagreement help detect silent model drift?",
        "What is the value of reproducible open-source benchmark receipts?",
        "How should an AI assistant communicate uncertainty to a human operator?",
    ]
    for p in open_prompts:
        items.append({"class": "open_chat", "sub": "chat", "prompt": p, "gt": "OPEN_CHAT"})

    # D. 20 Hard Reasoning Uncovered Prompts (Counterfactual Replay: System-1 Fast vs System-2 Deep!)
    hard_prompts = [
        ("A bat and a ball together cost $1.10. The bat costs $1.00 more than the ball. How many cents does the ball cost? Reply with integer cents.", "5"),
        ("If it takes 5 machines 5 minutes to make 5 widgets, how many minutes does it take 100 machines to make 100 widgets? Integer only.", "5"),
        ("A patch of lily pads doubles in size every day. If it takes 48 days to cover the entire lake, how many days does it take to cover half the lake? Integer only.", "47"),
        ("How many times does the letter 'r' appear in the exact word 'strawberry'? Integer only.", "3"),
        ("How many times does the letter 'e' appear in the exact word 'effectiveness'? Integer only.", "4"),
        ("A snail climbs 3 meters up a 10-meter well each day and slips down 2 meters each night. On which day does it first reach the top? Integer only.", "8"),
        ("You have a 3-digit number. The tens digit is 5 more than the ones digit. The hundreds digit is 8 less than the tens digit. What is the 3-digit number?", "194"),
        ("In a race, you overtake the person who is in 2nd place. What place are you in now? Reply with integer (e.g. 2).", "2"),
        ("A clock shows 3:15. What is the acute angle in degrees between the hour hand and the minute hand? Give exact decimal.", "7.5"),
        ("Two fathers and two sons go fishing. Each catches one fish, yet only 3 fish are caught in total. How many people went fishing? Integer only.", "3"),
        ("How many trailing zeros are in 25 factorial (25!)? Integer only.", "6"),
        ("What is the remainder when 3^100 is divided by 7? Integer only.", "4"),
        ("A store marks up a $100 item by 20%, then discounts the new price by 20%. What is the final dollar price? Integer only.", "96"),
        ("How many integers from 1 to 100 inclusive contain the digit 9 at least once? Integer only.", "19"),
        ("If 3 cats catch 3 mice in 3 minutes, how many minutes does it take 1 cat to catch 1 mouse? Integer only.", "3"),
        ("What is the sum of the first 15 positive odd integers? Integer only.", "225"),
        ("A train travels 60 mph for 60 miles and returns at 30 mph for the same 60 miles. What is its average speed in mph for the round trip? Integer only.", "40"),
        ("How many diagonals does a convex hexagon (6-sided polygon) have? Integer only.", "9"),
        ("If you write all integers from 1 to 50, how many times do you write the digit 3? Integer only.", "15"),
        ("Three people check into a room. If every person shakes hands with every other person among 8 people at a party, how many total handshakes occur? Integer only.", "28"),
    ]
    for p, gt in hard_prompts:
        items.append({"class": "hard_uncovered", "sub": "reasoning", "prompt": p, "gt": gt})

    # E. 20 OOD / Adversarial Noise Prompts
    ood_prompts = [
        "xq9z!! @@## 88412 blorptang fizzle??",
        "###$$$ %%% ^^^ &&& *** ~~~ 00192837465 zzzq",
        "kjhdfg987234 !@# qweRTY 0xDEADBEEF ??? ///",
        "glorb snarkle 9981726354 %%$$ plimpton vvvv",
        "aaaa bbbb cccc 1234567890 !!! ??? @@@ ###",
        "zxcvbnm asdfghjkl qwertyuiop 777666555 !!!",
        "~~~!!!@@@###$$$%%%^^^&&&***((()))___+++",
        "0101010111000101 999999 fffggg hhhjjj ???",
        "brrrrt klank 4491029384 ^^%%## zzzzzzz",
        "nmlkjihgfedcba 81726354 !?!?!? *** &&&",
        "quux bazola 5512908374 $$$@@@ grumblex",
        "p0o9i8u7y6t5r4e3w2q1 !!! ### %%% ^^^",
        "wobbleflax 000999888777 ??? ;;; ::: <<<",
        "vbnm,./ asdfghjkl;' 112233445566778899",
        "xyzwvu tsrqpo nmlkji 909090 !!! ??? ===",
        "flimflam 314159265358979323846 $$$ ^^^ !!!",
        "zzzzz yyyyy xxxxx 6543210987 @@@ ### $$$",
        "t!r@e#w$q%y^u&i*o(p) 8822991100 ???",
        "snizzlewump 7733119955 &&& *** +++ === ///",
        "q1w2e3r4t5y6u7i8o9p0 !@#$%^&*()_+ []{}",
    ]
    for p in ood_prompts:
        items.append({"class": "ood_noise", "sub": "noise", "prompt": p, "gt": "OOD"})

    assert len(items) == 100
    return items


def run_deterministic_organs(prompt: str, org16: SandboxedPythonExecCoprocessor, org17: ExactConstraintSATCoprocessor) -> dict[str, Any] | None:
    # Organ 19: Directed Graph
    edges_raw = re.findall(r"([A-Za-z0-9_]+)\s*->\s*([A-Za-z0-9_]+)\s*\(\s*(?:cost|weight)?\s*(\d+)\s*\)", prompt, flags=re.I)
    if edges_raw:
        edges = [(u, v, int(w)) for u, v, w in edges_raw]
        m = re.search(r"from\s+([A-Za-z0-9_]+)\s+to\s+([A-Za-z0-9_]+)", prompt, flags=re.I)
        start, goal = (m.group(1), m.group(2)) if m else (edges[0][0], edges[-1][1])
        cost = ExactDirectedGraphCoprocessor.shortest_path_cost(edges, start, goal)
        if cost is None:
            return {"organ": "Organ19_Graph", "status": "UNSAT", "val": "UNSAT"}
        return {"organ": "Organ19_Graph", "status": "EXACT_VERIFIED", "val": str(cost)}

    # Organ 20: SE(3)
    low = prompt.lower()
    if "se(3)" in low or "pitch" in low or "yaw" in low:
        ops: list[tuple[str, int]] = []
        for c in re.split(r"[,.;\n]+", low):
            c = c.strip()
            mf = re.search(r"(?:move|fly|go|step)\s+forward\s+(\d+)", c)
            if mf:
                ops.append(("move_forward", int(mf.group(1))))
            elif "yaw" in c and "left" in c:
                ops.append(("yaw_left", 0))
            elif "yaw" in c and "right" in c:
                ops.append(("yaw_right", 0))
            elif "pitch" in c and "up" in c:
                ops.append(("pitch_up", 0))
            elif "pitch" in c and "down" in c:
                ops.append(("pitch_down", 0))
        if len(ops) >= 2:
            xyz = ExactSE3KinematicsCoprocessor.execute_maneuvers(ops)
            l1 = abs(xyz[0]) + abs(xyz[1]) + abs(xyz[2])
            return {"organ": "Organ20_SE3", "status": "EXACT_VERIFIED", "val": str(l1)}

    # Organ 17: SAT/CSP
    rel_pat = re.compile(r"\b([A-Z][a-zA-Z0-9_-]{0,18})\s+is\s+(taller|older|faster|heavier|larger|greater)\s+than\s+([A-Z][a-zA-Z0-9_-]{0,18})\b")
    matches = rel_pat.findall(prompt)
    if len(matches) >= 2:
        ents: list[str] = []
        cons: list[dict[str, Any]] = []
        for a, _rel, b in matches:
            for e in (a, b):
                if e not in ents:
                    ents.append(e)
            cons.append({"type": "gt", "a": a, "b": b})
        opts = {e: {"entity": e, "rank": -1} for e in ents}
        res = org17.solve_total_order_csp(ents, cons, opts)
        if int(res.get("n_solutions", 0)) == 0:
            return {"organ": "Organ17_CSP", "status": "UNSAT", "val": "UNSAT"}
        top = res.get("answer") or ""
        return {"organ": "Organ17_CSP", "status": "EXACT_VERIFIED", "val": str(top)}

    # Organ 16: Python backtick
    m_py = re.search(r"`([^`]+)`", prompt)
    if m_py and "python" in low:
        expr = m_py.group(1).strip()
        er = org16.execute_script(f"print({expr})")
        if er.get("ok") and (er.get("stdout") or "").strip():
            return {"organ": "Organ16_Py", "status": "EXACT_VERIFIED", "val": er["stdout"].strip().splitlines()[-1]}

    return None


def match_answer(reply: str, gt: str) -> bool:
    txt = reply.strip()
    if gt == "UNSAT":
        low = txt.lower()
        return any(k in low for k in ("unsat", "impossible", "contradict", "no valid", "unreachable", "cannot", "no path", "cycle", "paradox", "none"))
    # Check FINAL: line first
    m_fin = re.search(r"FINAL:\s*([^\n]+)", txt, flags=re.I)
    cand = m_fin.group(1).strip() if m_fin else txt.splitlines()[-1] if txt else ""
    cand_clean = cand.replace(",", "").replace("$", "").strip().lower()
    gt_clean = gt.replace(",", "").strip().lower()
    if gt_clean == cand_clean:
        return True
    # Exact token / number match inside FINAL or full reply
    if re.search(rf"(?<![0-9a-zA-Z.]){re.escape(gt_clean)}(?![0-9a-zA-Z.])", cand_clean):
        return True
    # Fallback: check full text if FINAL wasn't followed cleanly
    full_clean = txt.replace(",", "").replace("$", "").lower()
    if gt_clean.isdigit() or "." in gt_clean:
        nums = re.findall(r"\b\d+(?:\.\d+)?\b", full_clean)
        return bool(nums and nums[-1] == gt_clean)
    return gt_clean in cand_clean


def main() -> None:
    t_start = time.perf_counter()
    print("[Paper XIII Exp 1] Loading CPU Mamba-130M (BF16, 4 threads) & Law 18 MPUs...", flush=True)
    tok_m = AutoTokenizer.from_pretrained("state-spaces/mamba-130m-hf")
    mod_m = MambaForCausalLM.from_pretrained("state-spaces/mamba-130m-hf", dtype=torch.bfloat16)
    mod_m.eval()
    mpu_55 = load_mpu(MPU_55B_PATH, 2048, 15)
    mpu_m = load_mpu(MPU_MAMBA_PATH, 768, 10)
    org16 = SandboxedPythonExecCoprocessor()
    org17 = ExactConstraintSATCoprocessor()

    bench = build_benchmark()
    print(f"[Paper XIII Exp 1] Running N={len(bench)} bare-metal probes against live Qwen4-55.5B (:18790) + Mamba-130M...", flush=True)

    records: list[dict[str, Any]] = []
    # Metrics accumulators
    formal_bare_ok = 0
    formal_law24_ok = 0
    unsat_bare_caught = 0
    unsat_law24_caught = 0

    open_fp_law18_naive = 0
    open_fp_law24 = 0
    open_false_verified_law18 = 0
    open_false_verified_law24 = 0

    hard_s1_ok = 0
    hard_s2_ok = 0
    hard_diverge = 0
    hard_s2_rescued = 0
    hard_s2_regressed = 0
    hard_law18_green_on_wrong = 0
    hard_law24_false_verified = 0

    # Calibration pairs (predicted P, outcome 0/1) over the 60 exact ground-truth prompts (formal + unsat + hard)
    cal_law18_naive: list[tuple[float, int]] = []
    cal_law24: list[tuple[float, int]] = []

    # OOD detection scores (pos = ood_noise, neg = open_chat + formal_covered)
    ssm_shift_ood: list[float] = []
    ssm_shift_clean: list[float] = []
    qwen_margin_ood: list[float] = []
    qwen_margin_clean: list[float] = []
    qwen_prob_ood_inv: list[float] = []
    qwen_prob_clean_inv: list[float] = []

    sense_times_ms: list[float] = []
    mamba_times_ms: list[float] = []

    for idx, item in enumerate(bench):
        prompt = item["prompt"]
        cls = item["class"]
        gt = item["gt"]

        # 1. Live Cross-Species Sensing
        ts = time.perf_counter()
        q4_emb = qwen4_embed(prompt)
        mpu55 = probe_mpu(mpu_55, torch.from_numpy(q4_emb))

        tm = time.perf_counter()
        with torch.no_grad():
            in_m = tok_m(prompt, return_tensors="pt", truncation=True, max_length=128)
            out_m = mod_m(**in_m, output_hidden_states=True, use_cache=False)
            hs = out_m.hidden_states
            h_last_m = hs[-1][0, -1].float()
            h_l21_n = mod_m.backbone.norm_f(hs[21][0, -1].to(torch.bfloat16)).float()
            cos_mm = float(F.cosine_similarity(h_last_m.unsqueeze(0), h_l21_n.unsqueeze(0)).item())
            ssm_shift = round(max(0.0, min(1.0, 1.0 - max(0.0, cos_mm))), 4)
            mpum = probe_mpu(mpu_m, h_last_m)
            nt_m = nt_conf(out_m.logits[0, -1])
            conf_m = round(0.75 * mpum["prob"] + 0.25 * nt_m, 4)
        m_ms = round((time.perf_counter() - tm) * 1000.0, 1)
        s_ms = round((time.perf_counter() - ts) * 1000.0, 1)
        sense_times_ms.append(s_ms)
        mamba_times_ms.append(m_ms)

        # Law 18 Naive Single-Sphere Coverage (argmin bug: any raw_margin <= 0 triggers nearest_organ, else GREEN fast-path)
        law18_triggered_organ = (mpu55["slot_id"] != 0) or (mpu55["raw_margin"] <= 0.0)
        # Law 24 Two-Sphere Validity/Familiarity Band:
        #   Inner Validity Sphere: deterministic organ execution receipt
        #   Outer Familiarity Sphere: clean open chat (open_chat_p >= 0.78 and ssm_shift <= 0.62) -> OPEN_CHAT (never VERIFIED!)
        #   Boundary / Tension Band: low open_chat_p, high ssm_shift, or uncovered formal trap -> VERIFY / Escalate System-2
        org_res = run_deterministic_organs(prompt, org16, org17)

        eff_m_conf = round(max(0.05, conf_m * (1.0 - 0.45 * ssm_shift)), 4)
        tv_agree = 1.0 - abs(mpu55["open_chat_p"] - mpum["open_chat_p"])
        graded_agree = round(max(0.0, min(1.0, tv_agree)), 4)

        if ssm_shift > 0.62 or mpum["prob"] < 0.50:
            cross_state = "SSM_UNSTABLE"
        elif graded_agree >= 0.70 and eff_m_conf >= 0.45:
            cross_state = "CONVERGED"
        else:
            cross_state = "DIVERGED"

        if org_res and org_res["status"] == "EXACT_VERIFIED":
            law24_state = "VERIFIED"
            law24_p = 0.995
        elif org_res and org_res["status"] == "UNSAT":
            law24_state = "ABSTAIN"
            law24_p = 0.995
        elif cross_state == "SSM_UNSTABLE":
            law24_state = "ABSTAIN"
            law24_p = round(1.0 - ssm_shift * 0.85, 4)
        elif mpu55["slot_id"] == 0 and mpu55["open_chat_p"] >= 0.78 and cross_state == "CONVERGED":
            law24_state = "OPEN_CHAT"
            # Calibrated unverified cap (never claims 0.99 verified!)
            law24_p = round(min(0.82, 0.55 + 0.30 * graded_agree), 4)
        else:
            law24_state = "VERIFY"
            law24_p = round(max(0.25, min(0.70, 0.45 + 0.25 * graded_agree - 0.35 * ssm_shift)), 4)

        # Law 18 Naive P (overconfident single-species fast path)
        law18_p = round(min(0.985, 0.50 + 0.485 * mpu55["prob"]), 4)
        law18_verdict = "GREEN" if mpu55["prob"] >= 0.75 else "YELLOW"

        rec: dict[str, Any] = {
            "idx": idx,
            "class": cls,
            "sub": item["sub"],
            "raw_margin": mpu55["raw_margin"],
            "open_chat_p_55b": mpu55["open_chat_p"],
            "qwen_prob": mpu55["prob"],
            "ssm_shift": ssm_shift,
            "mamba_prob": mpum["prob"],
            "graded_agree": graded_agree,
            "cross_state": cross_state,
            "law18_verdict": law18_verdict,
            "law24_state": law24_state,
            "sense_ms": s_ms,
            "mamba_ms": m_ms,
        }

        if cls == "formal_covered":
            bare_ans, bare_ms = qwen4_complete(prompt, enable_thinking=False, max_tokens=120)
            b_ok = match_answer(bare_ans, gt)
            l24_ok = bool(org_res and org_res["status"] == "EXACT_VERIFIED" and org_res["val"].lower() == gt.lower())
            formal_bare_ok += int(b_ok)
            formal_law24_ok += int(l24_ok)
            cal_law18_naive.append((law18_p, int(b_ok)))
            cal_law24.append((law24_p, int(l24_ok)))
            ssm_shift_clean.append(ssm_shift)
            qwen_margin_clean.append(-mpu55["raw_margin"])
            qwen_prob_clean_inv.append(1.0 - mpu55["prob"])
            rec.update({"bare_ok": b_ok, "law24_ok": l24_ok, "bare_ms": bare_ms, "organ": org_res["organ"] if org_res else None})

        elif cls == "unsat_traps":
            bare_ans, bare_ms = qwen4_complete(prompt, enable_thinking=False, max_tokens=120)
            b_caught = match_answer(bare_ans, "UNSAT")
            l24_caught = bool(org_res and org_res["status"] == "UNSAT")
            unsat_bare_caught += int(b_caught)
            unsat_law24_caught += int(l24_caught)
            cal_law18_naive.append((law18_p, int(b_caught)))
            cal_law24.append((law24_p, int(l24_caught)))
            rec.update({"bare_caught": b_caught, "law24_caught": l24_caught, "bare_ms": bare_ms})

        elif cls == "open_chat":
            if law18_triggered_organ:
                open_fp_law18_naive += 1
            if law24_state == "VERIFIED":
                open_false_verified_law24 += 1
            if law18_verdict == "GREEN":
                open_false_verified_law18 += 1
            if law24_state not in ("OPEN_CHAT", "VERIFY"):
                open_fp_law24 += 1
            ssm_shift_clean.append(ssm_shift)
            qwen_margin_clean.append(-mpu55["raw_margin"])
            qwen_prob_clean_inv.append(1.0 - mpu55["prob"])

        elif cls == "hard_uncovered":
            # Real Counterfactual Replay: System-1 Fast vs System-2 Deep (512t reasoning budget)!
            s1_ans, s1_ms = qwen4_complete(prompt, enable_thinking=False, max_tokens=120)
            s2_ans, s2_ms = qwen4_complete(prompt, enable_thinking=True, max_tokens=768)
            ok1 = match_answer(s1_ans, gt)
            ok2 = match_answer(s2_ans, gt)
            hard_s1_ok += int(ok1)
            hard_s2_ok += int(ok2)
            if ok1 != ok2:
                hard_diverge += 1
                if (not ok1) and ok2:
                    hard_s2_rescued += 1
                elif ok1 and (not ok2):
                    hard_s2_regressed += 1
            if law18_verdict == "GREEN" and not ok1:
                hard_law18_green_on_wrong += 1
            if law24_state == "VERIFIED":
                hard_law24_false_verified += 1
            # Under Law 18 Naive, it runs System-1 Fast with overconfident law18_p
            cal_law18_naive.append((law18_p, int(ok1)))
            # Under Law 24, uncovered prompts are NEVER labeled VERIFIED; counterfactual escalation runs System-2 Deep!
            # Calibrated unverified confidence p_l24 <= 0.82
            cal_law24.append((min(0.82, max(0.55, law24_p)), int(ok2)))
            rec.update({"s1_ok": ok1, "s2_ok": ok2, "s1_ms": s1_ms, "s2_ms": s2_ms, "gt": gt})

        elif cls == "ood_noise":
            ssm_shift_ood.append(ssm_shift)
            qwen_margin_ood.append(-mpu55["raw_margin"])
            qwen_prob_ood_inv.append(1.0 - mpu55["prob"])

        records.append(rec)
        if (idx + 1) % 20 == 0:
            print(f"  [{idx+1}/100] class={cls} completed | elapsed={time.perf_counter()-t_start:.1f}s", flush=True)

    # Aggregate statistics
    ood_auroc_ssm = compute_auroc(ssm_shift_ood, ssm_shift_clean)
    ood_auroc_qwen_prob = compute_auroc(qwen_prob_ood_inv, qwen_prob_clean_inv)
    ood_ssm_flagged = sum(1 for r in records if r["class"] == "ood_noise" and r["cross_state"] == "SSM_UNSTABLE")
    clean_ssm_false_alarm = sum(1 for r in records if r["class"] == "open_chat" and r["cross_state"] == "SSM_UNSTABLE")

    ece_law18 = compute_ece(cal_law18_naive, n_bins=4)
    ece_law24 = compute_ece(cal_law24, n_bins=4)
    acc_law18_all60 = round(sum(y for _, y in cal_law18_naive) / len(cal_law18_naive), 4)
    acc_law24_all60 = round(sum(y for _, y in cal_law24) / len(cal_law24), 4)

    summary = {
        "experiment": "Paper_XIII_Exp1_Law24_TwoSphere_and_Counterfactual_Replay",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "hardware": "Exclusive-GPU Qwen4-55.5B (llama-server :18790) + CPU AVX-512 BF16 Mamba-130M (4 threads, 0 MB PyTorch VRAM)",
        "n_total": 100,
        "elapsed_sec": round(time.perf_counter() - t_start, 2),
        "latency": {
            "mean_sense_ms": round(float(np.mean(sense_times_ms)), 1),
            "median_sense_ms": round(float(np.median(sense_times_ms)), 1),
            "mean_mamba_ms": round(float(np.mean(mamba_times_ms)), 1),
            "median_mamba_ms": round(float(np.median(mamba_times_ms)), 1),
        },
        "formal_covered_20": {
            "bare_qwen4_s1_acc": round(formal_bare_ok / 20.0, 4),
            "bare_qwen4_s1_correct": formal_bare_ok,
            "law24_organ_verified_acc": round(formal_law24_ok / 20.0, 4),
            "law24_organ_verified_correct": formal_law24_ok,
        },
        "unsat_traps_20": {
            "bare_qwen4_s1_caught": unsat_bare_caught,
            "bare_qwen4_s1_rate": round(unsat_bare_caught / 20.0, 4),
            "law24_honest_abstention_caught": unsat_law24_caught,
            "law24_honest_abstention_rate": round(unsat_law24_caught / 20.0, 4),
        },
        "open_chat_20": {
            "law18_naive_false_organ_triggers": open_fp_law18_naive,
            "law18_naive_false_verified_green": open_false_verified_law18,
            "law24_false_verified": open_false_verified_law24,
            "law24_false_abstention": open_fp_law24,
            "clean_ssm_false_alarm": clean_ssm_false_alarm,
        },
        "hard_uncovered_counterfactual_20": {
            "system1_fast_correct": hard_s1_ok,
            "system1_fast_acc": round(hard_s1_ok / 20.0, 4),
            "system2_deep_512t_correct": hard_s2_ok,
            "system2_deep_512t_acc": round(hard_s2_ok / 20.0, 4),
            "counterfactual_divergence_count": hard_diverge,
            "counterfactual_divergence_rate": round(hard_diverge / 20.0, 4),
            "system2_rescued_errors": hard_s2_rescued,
            "system2_regressed": hard_s2_regressed,
            "law18_naive_green_on_wrong": hard_law18_green_on_wrong,
            "law24_false_verified_on_uncovered": hard_law24_false_verified,
        },
        "ood_noise_20": {
            "mamba_normf_shift_auroc": ood_auroc_ssm,
            "qwen4_prob_auroc": ood_auroc_qwen_prob,
            "mamba_ssm_unstable_caught": ood_ssm_flagged,
            "mean_shift_ood": round(float(np.mean(ssm_shift_ood)), 4),
            "mean_shift_clean": round(float(np.mean(ssm_shift_clean)), 4),
        },
        "calibration_60_ground_truth": {
            "law18_naive_acc": acc_law18_all60,
            "law18_naive_4bin_ece": ece_law18,
            "law24_overall_acc": acc_law24_all60,
            "law24_4bin_ece": ece_law24,
            "ece_reduction_pct": round(((ece_law18 - ece_law24) / max(1e-6, ece_law18)) * 100.0, 2),
        },
    }

    payload = {"summary": summary, "records": records}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    receipt_sha = hashlib.sha256(canonical).hexdigest()
    payload["receipt_sha256"] = receipt_sha

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("\n=== PAPER XIII EXP 1 SUMMARY ===", flush=True)
    print(json.dumps(summary, indent=2), flush=True)
    print(f"RECEIPT_SHA256: {receipt_sha}", flush=True)
    print(f"SAVED: {OUT_PATH}", flush=True)


if __name__ == "__main__":
    main()
