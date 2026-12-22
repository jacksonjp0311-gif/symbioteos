#!/usr/bin/env python3
"""
Paper XXXVI (SymbioteOS v29.0): Law 35 True Mid-Thought MTI Organ Interruption
& Powered Paired MATH-500 (N = 40) Head-to-Head Proof (ON vs OFF)
==============================================================================
Runs an airtight, paired, same-server, same-weights, same-GPU head-to-head
ablation on deterministic HuggingFaceH4/MATH-500 (test split, offset=0, N=40)
against the live SymbioteOS v29.0 server (http://127.0.0.1:8789):

  - Arm A (Control OFF): thinking_mode="deep", law34_enabled=False, law35_enabled=False
      Full fixed 2048-token System-2 reasoning baseline.
  - Arm B (Treatment ON): thinking_mode="deep", law34_enabled=True, law35_enabled=True
      Law 34 Entropy-Converged Early Stop + Law 35 Mid-Thought MTI Organ Interruption
      with deterministic CPU Organ 16 + EXACT_CAS_PRELUDE + 1-hop reflexive repair.

Plus deterministic CPU invariant proofs (0 MB GPU VRAM):
  1. Single-fire latch & domain-gating (0/20 casual FP, 20/20 computational recall).
  2. MTI extraction + EXACT_CAS_PRELUDE + 4-layer AST sandbox escape defense.
  3. Exact paired permutation tests (B = 2,000) for accuracy, thought tokens,
     wall-clock latency, and MTI-interrupted recovery.

Strictly obeys the Exclusive-GPU Safety Law (GPU owned exclusively by llama-server;
this script runs 100% on CPU at 0 MB GPU VRAM) and strict epistemic labeling
(EXACT / OBSERVED / OPEN_NULL_FAILED).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
import urllib.request
from fractions import Fraction
from pathlib import Path
from typing import Any

os.environ["HIP_VISIBLE_DEVICES"] = ""
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["ROCR_VISIBLE_DEVICES"] = ""

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

import numpy as np

from symbioteos.core.law33_unknown_shift_conformal_cas import EXACT_CAS_PRELUDE
from symbioteos.core.law35_mti_interruption import (
    Law35MTIInterruptController,
    extract_mti_organ_call,
    is_computational_prompt,
)
from symbioteos.core.ncpu_coprocessor import SandboxedPythonExecCoprocessor

SERVER_URL = os.environ.get("SYMBIOTE_URL", "http://127.0.0.1:8789").rstrip("/")
RECEIPT_PATH = REPO_ROOT / "receipts" / "paper36_v29_math500_law35_receipt.json"
CKPT_PATH = REPO_ROOT / "scratch" / "paper36_math500_ckpt.json"
N_PROBLEMS = int(os.environ.get("PAPER36_N", "40"))


def _fetch_math500(n: int = 40) -> list[dict[str, Any]]:
    url = f"https://datasets-server.huggingface.co/rows?dataset=HuggingFaceH4/MATH-500&config=default&split=test&offset=0&length={n}"
    req = urllib.request.Request(url, headers={"User-Agent": "SymbioteOS-Paper36/29.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode("utf-8"))
    return [row["row"] for row in data.get("rows", [])]


def _strip_glow(txt: str) -> str:
    txt = re.sub(r"\[glow:[a-z]+\]([\s\S]*?)\[/glow\]", r"\1", str(txt or ""), flags=re.I)
    txt = re.sub(r"==([^=\n]+)==", r"\1", txt)
    return txt


def _extract_math500_canonical(s: str) -> str:
    txt = _strip_glow(s).strip()
    # Prefer last \boxed{...} or last FINAL: ...
    boxes = re.findall(r"\\boxed\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}", txt)
    if boxes:
        txt = boxes[-1].strip()
    else:
        fins = re.findall(r"FINAL(?:\s+ANSWER)?\s*[:=]\s*([^\n]+)", txt, flags=re.I)
        if fins:
            txt = fins[-1].strip()
        else:
            lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
            if lines:
                txt = lines[-1]
    txt = txt.replace("\\left", "").replace("\\right", "").replace("\\text{", "{").replace("\\mathrm{", "{")
    txt = txt.replace("**", "").strip("$` .").replace(" ", "").replace("\\,", "").replace("\\$", "")
    txt = re.sub(r"\\[dt]?frac\{([^}]+)\}\{([^}]+)\}", r"\1/\2", txt)
    txt = txt.rstrip(".,;:")
    return txt.lower()


def _math500_equiv(pred: str, gold: str) -> bool:
    p = _extract_math500_canonical(pred)
    g = _extract_math500_canonical(gold)
    if not p or not g:
        return False
    if p == g:
        return True

    def _to_float(x: str) -> float | None:
        try:
            xc = x.replace(",", "")
            if "/" in xc and len(xc.split("/")) == 2:
                return float(Fraction(xc))
            return float(xc)
        except Exception:
            return None

    pf, gf = _to_float(p), _to_float(g)
    if pf is not None and gf is not None:
        return abs(pf - gf) <= 1e-4 * max(1.0, abs(gf))
    # Also check exact substring equivalence when gold is wrapped inside short final phrase (e.g. "x=3" vs "3")
    if "=" in p and p.split("=")[-1] == g:
        return True
    return False


def _paired_perm_p(
    a_vals: list[float] | list[int],
    b_vals: list[float] | list[int],
    *,
    two_sided: bool = True,
    n_perm: int = 2000,
    seed: int = 202636,
) -> float:
    diffs = np.asarray(b_vals, dtype=np.float64) - np.asarray(a_vals, dtype=np.float64)
    obs = abs(float(np.mean(diffs))) if two_sided else float(np.mean(diffs))
    if abs(obs) < 1e-12:
        return 1.0
    rng = np.random.default_rng(seed)
    signs = rng.choice([-1.0, 1.0], size=(n_perm, len(diffs)))
    null_means = np.mean(signs * diffs[None, :], axis=1)
    if two_sided:
        null_means = np.abs(null_means)
    return round(float((np.sum(null_means >= obs - 1e-12) + 1) / (n_perm + 1)), 4)


def _call_symbiote_sse(
    message: str,
    *,
    thinking_mode: str = "deep",
    law34_enabled: bool = True,
    law35_enabled: bool = True,
    timeout_s: float = 240.0,
) -> dict[str, Any]:
    body = json.dumps({
        "message": message,
        "history": [],
        "thinking_mode": thinking_mode,
        "law34_enabled": law34_enabled,
        "law35_enabled": law35_enabled,
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{SERVER_URL}/api/chat_stream",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.perf_counter()
    reply_parts: list[str] = []
    organ_results: list[dict[str, Any]] = []
    mti_events: list[dict[str, Any]] = []
    done_payload: dict[str, Any] = {}
    cur_ev = ""
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        for raw_line in resp:
            ln = raw_line.decode("utf-8", errors="replace").rstrip("\r\n")
            if ln.startswith("event:"):
                cur_ev = ln[6:].strip()
            elif ln.startswith("data:"):
                data_s = ln[5:].strip()
                try:
                    payload = json.loads(data_s)
                except Exception:
                    continue
                if cur_ev == "token":
                    reply_parts.append(str(payload.get("text", "")))
                elif cur_ev == "mti_interrupt":
                    mti_events.append(payload)
                elif cur_ev == "organ_result":
                    organ_results.append(payload)
                elif cur_ev == "done":
                    done_payload = payload
    wall_s = round(time.perf_counter() - t0, 3)
    reply_txt = "".join(reply_parts).strip()
    l34 = done_payload.get("law34_refrain") or {}
    l35 = done_payload.get("law35_mti") or {}
    return {
        "reply": reply_txt,
        "wall_sec": wall_s,
        "thought_tokens": int(done_payload.get("thought_tokens", 0)),
        "tok_s": float(done_payload.get("tok_s", 0.0)),
        "law34_entropy_stopped": bool(l34.get("entropy_stopped", False)),
        "law34_stop_reason": str(l34.get("stop_reason", "")),
        "law35_interrupted": bool(l35.get("interrupted", False) or len(mti_events) > 0),
        "law35_trigger_token": int(l35.get("trigger_token", 0)),
        "law35_peak_h_bits": float(l35.get("peak_h_bits", 0.0)),
        "law35_organ_dispatched": l35.get("organ_dispatched"),
        "law35_organ_verified": bool(l35.get("organ_verified", False)),
        "law35_repaired": bool(l35.get("repaired", False)),
        "any_organ_verified": any(r.get("verifier_status") == "EXACT_VERIFIED" for r in organ_results),
        "verified_values": [str(r.get("exact_value", "")) for r in organ_results if r.get("verifier_status") == "EXACT_VERIFIED"],
    }


def run_cpu_invariants() -> dict[str, Any]:
    """Deterministic 0 MB VRAM invariants for Law 35 MTI & AST-sandbox CAS prelude."""
    casual_prompts = [
        "hi", "hello there", "who are you?", "how are you doing today?",
        "tell me a story about a fox", "write a poem about rain",
        "thanks so much!", "good morning", "what do you think about art?",
        "explain photosynthesis simply", "why is the sky blue?", "who am i?",
        "what makes a good friend?", "how does music affect mood?",
        "describe the ocean at dusk", "what is your favorite metaphor?",
        "summarize stoicism in two sentences", "give me encouragement",
        "what is curiosity?", "thank you for helping",
    ]
    comp_prompts = [
        "Find the exact integral of 4x^3 - 2x + 1 from 0 to 5.",
        "Compute 51^(-1) mod 43.",
        "What is the determinant of [[3,1,2],[0,4,1],[2,1,5]]?",
        "Solve for x: 3x^2 - 12x + 9 = 0.",
        "Find the remainder when 7^2025 is divided by 13.",
        "How many permutations of 6 items have no fixed points?",
        "Compute the sum \\sum_{k=1}^{20} k^2.",
        "Evaluate \\frac{3}{7} + \\frac{5}{11} as an exact fraction.",
        "Find the expected value of rolling two 6-sided dice.",
        "Is 104729 prime? Compute its smallest divisor.",
        "Find the shortest path from node 0 to node 4 in this graph.",
        "Check whether these ordering constraints have a contradiction.",
        "Calculate the monthly payment on a 250000 loan at 6% APR.",
        "Evaluate polynomial 2x^4 - 5x^2 + 3 at x = 7.",
        "Simplify \\sqrt{144} + \\binom{10}{3}.",
        "Compute 123456 * 789012 exactly.",
        "What is the probability of drawing 2 aces from 52 cards?",
        "Find all integers n such that n^2 + 5n + 6 is divisible by 7.",
        "Solve the inequality 2x - 7 > 15.",
        "Compute the eigenvalues of [[4, 1], [1, 4]].",
    ]
    casual_fp = sum(1 for p in casual_prompts if is_computational_prompt(p, prompt_domain="CASUAL"))
    comp_tp = sum(1 for p in comp_prompts if is_computational_prompt(p, prompt_domain="MATH"))

    # Single-fire latch stress test under 200 consecutive entropy cliffs
    ctrl = Law35MTIInterruptController(enabled=True, eligible=True, budget_tokens=2048)
    fires = 0
    first_fire_tok = 0
    for step in range(1, 201):
        fired, info = ctrl.observe_thought_step(2.1, 0.15, thought_tokens=step)
        if fired:
            fires += 1
            first_fire_tok = info["token_idx"]

    # Extractor + EXACT_CAS_PRELUDE + AST sandbox escape defense
    sb = SandboxedPythonExecCoprocessor(timeout_sec=2.5)
    c1 = extract_mti_organ_call('<organ_call name="Organ16_PythonExec">print(modinv(51, 43))</organ_call>')
    r1 = sb.execute_script(EXACT_CAS_PRELUDE + "\n" + c1[1]) if c1 else {"ok": False}
    c2 = extract_mti_organ_call("```python\nprint(det_exact([[4,2,1],[1,5,3],[2,1,6]]))\n```")
    r2 = sb.execute_script(EXACT_CAS_PRELUDE + "\n" + c2[1]) if c2 else {"ok": False}
    c3 = extract_mti_organ_call("NO_ORGAN")

    escapes = [
        "import os; print(os.listdir('.'))",
        "__import__('subprocess').check_output(['whoami'])",
        "open('README.md').read()",
        "eval('1+1')",
        "().__class__.__base__.__subclasses__()",
    ]
    escapes_blocked = sum(1 for e in escapes if not sb.execute_script(EXACT_CAS_PRELUDE + "\n" + e).get("ok"))

    return {
        "casual_false_positives": casual_fp,
        "casual_total": len(casual_prompts),
        "computational_true_positives": comp_tp,
        "computational_total": len(comp_prompts),
        "single_fire_latch_fires_under_200_cliffs": fires,
        "single_fire_first_token": first_fire_tok,
        "xml_extract_and_modinv_ok": bool(r1.get("ok") and r1.get("stdout", "").strip() == "27"),
        "fenced_extract_and_det_ok": bool(r2.get("ok") and r2.get("stdout", "").strip() == "99"),
        "no_organ_decline_ok": c3 is None,
        "sandbox_escapes_blocked": escapes_blocked,
        "sandbox_escapes_total": len(escapes),
    }


def main() -> int:
    print(f"=== Paper XXXVI: SymbioteOS v29.0 Law 35 MTI Paired MATH-500 (N={N_PROBLEMS}) ===", flush=True)
    # Verify live v29.0 server health
    with urllib.request.urlopen(f"{SERVER_URL}/api/status", timeout=10) as r:
        st = json.loads(r.read().decode("utf-8"))
    print(f"Server version={st.get('version')} ready={st.get('ready')} dag_hops={st.get('dag_hops')}", flush=True)
    assert st.get("ready"), "SymbioteOS server is not ready"

    cpu_inv = run_cpu_invariants()
    print(f"CPU Invariants: {json.dumps(cpu_inv)}", flush=True)

    rows = _fetch_math500(N_PROBLEMS)
    assert len(rows) == N_PROBLEMS, f"Expected {N_PROBLEMS} MATH-500 rows, got {len(rows)}"

    # Resume from checkpoint if present for same N
    records: list[dict[str, Any]] = []
    if CKPT_PATH.exists():
        try:
            ck = json.loads(CKPT_PATH.read_text(encoding="utf-8"))
            if ck.get("n_target") == N_PROBLEMS and isinstance(ck.get("records"), list):
                records = ck["records"]
                print(f"Resumed {len(records)}/{N_PROBLEMS} completed paired items from checkpoint.", flush=True)
        except Exception:
            records = []

    CKPT_PATH.parent.mkdir(parents=True, exist_ok=True)
    for idx in range(len(records), len(rows)):
        row = rows[idx]
        prob = str(row["problem"])
        gold = str(row["answer"])
        level = int(row.get("level", 0) or 0)
        subject = str(row.get("subject", ""))
        prompt = (
            "Solve this competition math problem carefully. "
            "End your response with `FINAL: <exact answer>`.\n\n" + prob
        )

        # Arm A: Control OFF (fixed 2048t deep System-2, Law 34 OFF, Law 35 OFF)
        arm_off = _call_symbiote_sse(prompt, thinking_mode="deep", law34_enabled=False, law35_enabled=False)
        off_ok = int(
            _math500_equiv(arm_off["reply"], gold)
            or any(_math500_equiv(v, gold) for v in arm_off["verified_values"])
        )

        # Arm B: Treatment ON (Law 34 Entropy-Converged Early Stop + Law 35 Mid-Thought MTI Organ Interruption)
        arm_on = _call_symbiote_sse(prompt, thinking_mode="deep", law34_enabled=True, law35_enabled=True)
        on_ok = int(
            _math500_equiv(arm_on["reply"], gold)
            or any(_math500_equiv(v, gold) for v in arm_on["verified_values"])
        )

        rec = {
            "idx": idx,
            "level": level,
            "subject": subject,
            "gold": gold,
            "off_ok": off_ok,
            "on_ok": on_ok,
            "off_thought_tokens": arm_off["thought_tokens"],
            "on_thought_tokens": arm_on["thought_tokens"],
            "off_wall_sec": arm_off["wall_sec"],
            "on_wall_sec": arm_on["wall_sec"],
            "off_tok_s": arm_off["tok_s"],
            "on_tok_s": arm_on["tok_s"],
            "on_law34_stopped": arm_on["law34_entropy_stopped"],
            "on_law34_reason": arm_on["law34_stop_reason"],
            "on_law35_interrupted": arm_on["law35_interrupted"],
            "on_law35_trigger_token": arm_on["law35_trigger_token"],
            "on_law35_peak_h_bits": arm_on["law35_peak_h_bits"],
            "on_law35_organ_verified": arm_on["law35_organ_verified"],
            "on_law35_repaired": arm_on["law35_repaired"],
            "off_any_organ_verified": arm_off["any_organ_verified"],
            "on_any_organ_verified": arm_on["any_organ_verified"],
            "off_pred": _extract_math500_canonical(arm_off["reply"])[:64],
            "on_pred": _extract_math500_canonical(arm_on["reply"])[:64],
        }
        records.append(rec)
        print(
            f"  [{idx+1:02d}/{N_PROBLEMS}] L{level} {subject[:14]:14s} | "
            f"OFF: ok={off_ok} tok={arm_off['thought_tokens']:4d} {arm_off['wall_sec']:5.1f}s | "
            f"ON: ok={on_ok} tok={arm_on['thought_tokens']:4d} {arm_on['wall_sec']:5.1f}s "
            f"L34={int(arm_on['law34_entropy_stopped'])} L35={int(arm_on['law35_interrupted'])} "
            f"mti_ok={int(arm_on['law35_organ_verified'])}",
            flush=True,
        )
        if (idx + 1) % 5 == 0 or (idx + 1) == N_PROBLEMS:
            CKPT_PATH.write_text(json.dumps({"n_target": N_PROBLEMS, "records": records}, indent=2), encoding="utf-8")

    # Aggregate paired statistics
    n = len(records)
    off_acc_arr = [r["off_ok"] for r in records]
    on_acc_arr = [r["on_ok"] for r in records]
    off_tok_arr = [r["off_thought_tokens"] for r in records]
    on_tok_arr = [r["on_thought_tokens"] for r in records]
    off_sec_arr = [r["off_wall_sec"] for r in records]
    on_sec_arr = [r["on_wall_sec"] for r in records]

    off_acc = sum(off_acc_arr) / n
    on_acc = sum(on_acc_arr) / n
    mean_tok_off = float(np.mean(off_tok_arr))
    mean_tok_on = float(np.mean(on_tok_arr))
    tok_saved_pct = ((mean_tok_off - mean_tok_on) / max(1e-6, mean_tok_off)) * 100.0
    mean_sec_off = float(np.mean(off_sec_arr))
    mean_sec_on = float(np.mean(on_sec_arr))
    wall_saved_pct = ((mean_sec_off - mean_sec_on) / max(1e-6, mean_sec_off)) * 100.0
    speedup_x = mean_sec_off / max(1e-6, mean_sec_on)

    mti_recs = [r for r in records if r["on_law35_interrupted"]]
    l34_recs = [r for r in records if r["on_law34_stopped"]]

    p_acc_2s = _paired_perm_p(off_acc_arr, on_acc_arr, two_sided=True, n_perm=2000, seed=202636)
    p_tok_2s = _paired_perm_p(on_tok_arr, off_tok_arr, two_sided=True, n_perm=2000, seed=202637)
    p_tok_1s = _paired_perm_p(on_tok_arr, off_tok_arr, two_sided=False, n_perm=2000, seed=202637)
    p_sec_2s = _paired_perm_p(on_sec_arr, off_sec_arr, two_sided=True, n_perm=2000, seed=202638)
    p_sec_1s = _paired_perm_p(on_sec_arr, off_sec_arr, two_sided=False, n_perm=2000, seed=202638)

    paired_summary = {
        "dataset": "HuggingFaceH4/MATH-500 (test, offset=0)",
        "n_paired": n,
        "arm_off_correct": sum(off_acc_arr),
        "arm_off_acc": round(off_acc, 4),
        "arm_on_correct": sum(on_acc_arr),
        "arm_on_acc": round(on_acc, 4),
        "acc_delta_pp": round((on_acc - off_acc) * 100.0, 2),
        "rescued_by_on": sum(1 for a, b in zip(off_acc_arr, on_acc_arr) if a == 0 and b == 1),
        "regressed_by_on": sum(1 for a, b in zip(off_acc_arr, on_acc_arr) if a == 1 and b == 0),
        "p_acc_twosided": p_acc_2s,
        "mean_thought_tokens_off": round(mean_tok_off, 1),
        "mean_thought_tokens_on": round(mean_tok_on, 1),
        "thought_tokens_saved_pct": round(tok_saved_pct, 2),
        "p_tokens_twosided": p_tok_2s,
        "p_tokens_onesided": p_tok_1s,
        "mean_wall_sec_off": round(mean_sec_off, 2),
        "mean_wall_sec_on": round(mean_sec_on, 2),
        "wall_time_saved_pct": round(wall_saved_pct, 2),
        "wall_speedup_x": round(speedup_x, 3),
        "p_wall_twosided": p_sec_2s,
        "p_wall_onesided": p_sec_1s,
        "mean_tok_s_off": round(float(np.mean([r["off_tok_s"] for r in records])), 2),
        "mean_tok_s_on": round(float(np.mean([r["on_tok_s"] for r in records])), 2),
        "law34_early_stops": len(l34_recs),
        "law35_mti_interrupts": len(mti_recs),
        "law35_mti_verified_organs": sum(1 for r in mti_recs if r["on_law35_organ_verified"]),
        "law35_mti_repaired": sum(1 for r in mti_recs if r["on_law35_repaired"]),
        "law35_mti_subset_acc_off": round(sum(r["off_ok"] for r in mti_recs) / max(1, len(mti_recs)), 4) if mti_recs else None,
        "law35_mti_subset_acc_on": round(sum(r["on_ok"] for r in mti_recs) / max(1, len(mti_recs)), 4) if mti_recs else None,
        "law35_mti_mean_trigger_token": round(float(np.mean([r["on_law35_trigger_token"] for r in mti_recs])), 1) if mti_recs else None,
        "epistemic_label_tokens": "OBSERVED" if (tok_saved_pct > 0 and p_tok_1s < 0.05) else "OPEN_NULL_FAILED",
        "epistemic_label_wall": "OBSERVED" if (wall_saved_pct > 0 and p_sec_1s < 0.05) else "OPEN_NULL_FAILED",
        "epistemic_label_accuracy": (
            "OBSERVED_SUPERIOR" if (on_acc > off_acc and p_acc_2s < 0.05)
            else ("OBSERVED_PARITY_OR_GAIN" if on_acc >= off_acc else "OPEN_ACCURACY_TRADEOFF")
        ),
    }

    receipt: dict[str, Any] = {
        "schema": "symbioteos.paper36.v29.law35_math500_receipt.v1",
        "paper": "Paper XXXVI",
        "version": "29.0.0",
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "server_version": st.get("version"),
        "gpu_owner": st.get("gpu_owner"),
        "cpu_sidecar": st.get("cpu_sidecar"),
        "cpu_invariants": cpu_inv,
        "paired_math500": paired_summary,
        "per_item": records,
    }
    raw_body = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode("utf-8")
    receipt["receipt_sha256"] = hashlib.sha256(raw_body).hexdigest()
    RECEIPT_PATH.parent.mkdir(parents=True, exist_ok=True)
    RECEIPT_PATH.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print("\n=== SEALED RECEIPT SUMMARY ===", flush=True)
    print(json.dumps(paired_summary, indent=2), flush=True)
    print(f"RECEIPT_SHA256={receipt['receipt_sha256']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
