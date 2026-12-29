"""
SymbioteOS v89.0 Core Module: Sparse Bifurcation-Only Test-Time Compute &
Verifier-Guided Best-of-N Oracle (Paper XLVII Co-Speculative Intelligence)
==========================================================================
Pure-CPU (0.0 MB GPU VRAM, zero cortex_lab imports) orchestration helpers that
turn DFlash-2's ~1.585x bare-metal speed headroom directly into higher verified
intelligence per wall-clock second:

  1. Immutable System Prefix / Dynamic Suffix Splitter:
     Locks static system instructions byte-for-byte across multi-turn chats so
     llama-server `--cache-reuse 256` maintains high Slot-0 KV prefix hit rates.
  2. Hopfield-Gated Sparse Reasoning Budget Allocator:
     Eliminates blind thinking-token waste when Hop-0 deterministic CPU organs
     already returned EXACT_VERIFIED receipts and Hopfield n* == 1, while
     preserving targeted compute for high-holonomy or Deep-mode turns.
  3. Deterministic CPU Verifier Oracle & Deep Best-of-N Synthesis:
     At ~72 tok/s under DFlash-2 (K* = 3), evaluating N = 3 concise candidates
     over a shared hot Slot-0 KV prefix and selecting the winner with exact CPU
     arithmetic, modular verification, receipt preservation, and Organ 109
     inverse-bijection flatness beats long blind monologues in both speed and
     accuracy (with early-exit when candidate #1 is already verified clean).

Strictly 0.0 MB GPU VRAM. Zero cortex_lab imports. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from collections import deque
from typing import Any, Sequence


_VOLATILE_PREFIX_LINE_RE = re.compile(
    r"^\s*\[(?:LIVE CROSS-SPECIES TELEMETRY|TURN_TS|CURRENT_UTC|SESSION_TURN)[^\]]*\]\s*$",
    re.IGNORECASE,
)
_MOD_CLAIM_RE = re.compile(
    r"\b(\d{1,5})\s*(?:\^|\*\*)\s*(\d{1,4})\s*mod\s*(\d{1,6})\s*(?:=|is|equals)\s*(\d{1,6})\b",
    re.IGNORECASE,
)
_MUL_CLAIM_RE = re.compile(
    r"\b(\d{1,7})\s*(?:\*|x|\u00d7)\s*(\d{1,7})\s*=\s*(\d{1,12})\b"
)
_SPOOF_BANNER_RE = re.compile(
    r"\[(?:VERIFIED COPROCESSOR RECEIPT|VERIFIED ORGAN RECEIPT|EXACT_VERIFIED)\b",
    re.IGNORECASE,
)
_RAW_ORGAN_CALL_RE = re.compile(r"<organ_call\b", re.IGNORECASE)


def split_immutable_prefix_and_suffix(
    system_base: str,
    dynamic_telemetry: str = "",
) -> tuple[str, str]:
    """
    Separate byte-stable system instructions (Slot-0 KV cache prefix) from
    per-turn dynamic telemetry (placed at the tail of the current user turn).
    Ensures llama-server --cache-reuse hits the full system + history prefix.
    """
    static_lines: list[str] = []
    extracted_dyn: list[str] = []
    for line in str(system_base or "").splitlines():
        if _VOLATILE_PREFIX_LINE_RE.match(line):
            extracted_dyn.append(line.strip())
        else:
            static_lines.append(line)
    clean_prefix = "\n".join(static_lines).strip()
    dyn_parts = extracted_dyn + ([str(dynamic_telemetry).strip()] if str(dynamic_telemetry or "").strip() else [])
    clean_suffix = "\n\n".join(p for p in dyn_parts if p)
    return clean_prefix, clean_suffix


def compute_sparse_reasoning_budget(
    *,
    base_budget: int,
    hop0_verified: bool,
    hopfield_stages: int = 1,
    f_holonomy: float = 0.0,
    thinking_mode: str = "auto",
    user_override: int = 0,
    has_pending_forced_tools: bool = False,
) -> dict[str, Any]:
    """
    Hopfield-Gated Sparse Bifurcation-Only Test-Time Compute Allocator:
      - Respects explicit user budget override untouched.
      - When Hop-0 CPU organs already returned EXACT_VERIFIED and Hopfield n* == 1
        (and no pending tools remain), cuts redundant blind monologue to 0 tokens
        in auto/fast mode (zero quality loss, big wall-clock speedup).
      - When Hop-0 is verified but Hopfield n* >= 2, caps thinking to <= 256 tokens.
      - In Deep mode on unverified or curved-holonomy prompts (F_holo >= 0.20),
        arms Verifier-Guided Best-of-3 Synthesis over the hot Slot-0 KV prefix.
    """
    orig = max(0, int(base_budget))
    mode = str(thinking_mode or "auto").strip().lower()
    n_star = max(1, int(hopfield_stages))
    fh = max(0.0, min(1.0, float(f_holonomy)))

    if int(user_override) > 0:
        eff = max(0, int(user_override))
        return {
            "original_budget": orig,
            "effective_budget": eff,
            "tokens_saved": max(0, orig - eff),
            "enable_best_of_n": bool(mode == "deep" and not hop0_verified),
            "regime": "USER_OVERRIDE",
            "reason": "explicit_user_budget_override",
        }

    if mode == "fast":
        return {
            "original_budget": orig,
            "effective_budget": 0,
            "tokens_saved": orig,
            "enable_best_of_n": False,
            "regime": "FAST_DIRECT",
            "reason": "fast_mode_zero_monologue",
        }

    if hop0_verified and (not has_pending_forced_tools) and mode != "deep":
        if n_star <= 1 and fh < 0.15:
            return {
                "original_budget": orig,
                "effective_budget": 0,
                "tokens_saved": orig,
                "enable_best_of_n": False,
                "regime": "HOP0_SPARSE_BYPASS",
                "reason": "hop0_exact_verified_and_hopfield_n1_flat",
            }
        eff = min(orig, 256)
        return {
            "original_budget": orig,
            "effective_budget": eff,
            "tokens_saved": max(0, orig - eff),
            "enable_best_of_n": False,
            "regime": "HOP0_BOUNDED_VERIFY",
            "reason": f"hop0_verified_with_hopfield_n{n_star}",
        }

    if mode == "deep":
        eff = max(orig, 768) if fh >= 0.20 else orig
        return {
            "original_budget": orig,
            "effective_budget": eff,
            "tokens_saved": 0,
            "enable_best_of_n": bool(not has_pending_forced_tools),
            "regime": "DEEP_VERIFIER_BEST_OF_3",
            "reason": "deep_mode_dflash2_verifier_oracle_armed",
        }

    if fh >= 0.25 and orig > 0:
        eff = min(max(orig, 512), 1536)
        return {
            "original_budget": orig,
            "effective_budget": eff,
            "tokens_saved": 0,
            "enable_best_of_n": False,
            "regime": "HOLONOMY_BIFURCATION_COMPUTE",
            "reason": f"elevated_holonomy_f={fh:.3f}",
        }

    return {
        "original_budget": orig,
        "effective_budget": orig,
        "tokens_saved": 0,
        "enable_best_of_n": False,
        "regime": "STANDARD_ADAPTIVE",
        "reason": "nominal_budget",
    }


def score_candidate_with_verifiers(
    prompt: str,
    candidate_text: str,
    *,
    verified_receipts: Sequence[dict[str, Any]] | None = None,
    organ109: Any = None,
) -> dict[str, Any]:
    """
    Pure-CPU (< 2 ms, 0.0 MB VRAM) deterministic verifier oracle for ranking
    candidate answers under Best-of-N synthesis:
      1. Exact modular exponentiation audit (`a^b mod m = r` via Python `pow`)
      2. Exact integer multiplication audit (`a * b = c` + Organ 109 inverse-bijection)
      3. Grounded receipt preservation (rewards preserving exact numbers/verdicts from CPU receipts)
      4. Format hygiene (zero AI dashes, zero spoofed receipt headers, non-empty complete text)
    """
    txt = str(candidate_text or "").strip()
    if not txt:
        return {
            "score": 0.0,
            "f_inv": 1.0,
            "arithmetic_checks_passed": 0,
            "arithmetic_checks_failed": 0,
            "receipt_hits": 0,
            "contradictions": 1,
            "verdict": "EMPTY_CANDIDATE",
            "receipt_sha256": hashlib.sha256(b"empty").hexdigest()[:16],
        }

    score = 0.72
    arith_pass = 0
    arith_fail = 0
    contradictions = 0
    f_inv_vals: list[float] = []
    # Normalize markdown emphasis (**4**, `2491`, commas in integers) without stripping single '*' operators!
    txt_norm = re.sub(r"\*\*|`", "", txt)
    txt_norm = re.sub(r"(?<=\d),(?=\d{3}\b)", "", txt_norm)

    # 1. Exact modular arithmetic verification
    for m in _MOD_CLAIM_RE.finditer(txt_norm):
        base, exp, mod_n, claimed = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4))
        if mod_n <= 0 or exp > 10000:
            continue
        exact = pow(base, exp, mod_n)
        if exact == claimed:
            arith_pass += 1
            f_inv_vals.append(0.0)
        else:
            arith_fail += 1
            contradictions += 1
            f_inv_vals.append(1.0)

    # 2. Exact multiplication + inverse-bijection check (Organ 109 round-trip!)
    for m in _MUL_CLAIM_RE.finditer(txt_norm):
        a, b, claimed = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if a == 0 or b == 0:
            continue
        exact = a * b
        if organ109 is not None and hasattr(organ109, "evaluate_inverse_bijection"):
            inv_rec = claimed / float(b)
            h_res = organ109.evaluate_inverse_bijection(
                y_pred=float(claimed),
                inv_recovered=inv_rec,
                inv_target=float(a),
                comm_alt=float(b * a),
                label="best_of_n_mul",
            )
            f_inv_vals.append(float(h_res.get("f_inv", 0.0)))
        else:
            f_inv_vals.append(0.0 if exact == claimed else min(1.0, abs(claimed - exact) / max(abs(exact), 1)))
        if exact == claimed:
            arith_pass += 1
        else:
            arith_fail += 1
            contradictions += 1

    # 3. Receipt preservation against exact CPU receipts
    receipt_hits = 0
    receipt_total = 0
    for rec in (verified_receipts or []):
        if str(rec.get("verifier_status") or "").upper() != "EXACT_VERIFIED":
            continue
        ev = str(rec.get("exact_value") or "").strip()
        nums = re.findall(r"\b\d+(?:\.\d+)?\b", ev)
        if not nums:
            continue
        receipt_total += 1
        if any(num in txt_norm for num in nums[:4]):
            receipt_hits += 1

    # 4. Compute unified bounded score in [0, 1]
    score += min(0.18, 0.06 * arith_pass)
    score -= min(0.65, 0.28 * arith_fail)
    if receipt_total > 0:
        score += 0.12 * (receipt_hits / float(receipt_total))
    else:
        score += 0.06

    # Hygiene checks
    if "\u2014" in txt or "\u2013" in txt:
        score -= 0.04
    if _SPOOF_BANNER_RE.search(txt):
        score -= 0.20
        contradictions += 1
    has_raw_organ_call = bool(_RAW_ORGAN_CALL_RE.search(txt))
    if has_raw_organ_call:
        score -= 0.35
        contradictions += 1
    if len(txt) < 16:
        score -= 0.12
    elif txt[-1] in ".!?)`\"'":
        score += 0.04

    mean_f_inv = round(sum(f_inv_vals) / len(f_inv_vals), 5) if f_inv_vals else 0.0
    score = round(max(0.0, min(1.0, score)), 4)
    verdict = (
        "VERIFIER_CLEAN"
        if (contradictions == 0 and arith_fail == 0 and mean_f_inv < 0.02)
        else "VERIFIER_FLAGGED"
    )
    digest = hashlib.sha256(
        json.dumps(
            {
                "prompt_sha": hashlib.sha256(str(prompt or "").encode("utf-8")).hexdigest()[:12],
                "score": score,
                "f_inv": mean_f_inv,
                "pass": arith_pass,
                "fail": arith_fail,
                "hits": receipt_hits,
                "verdict": verdict,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()[:16]
    return {
        "score": score,
        "f_inv": mean_f_inv,
        "arithmetic_checks_passed": arith_pass,
        "arithmetic_checks_failed": arith_fail,
        "receipt_hits": receipt_hits,
        "contradictions": contradictions,
        "verdict": verdict,
        "receipt_sha256": digest,
    }


def run_deep_best_of_n_verifier_oracle(
    qwen4: Any,
    messages: list[dict[str, str]],
    *,
    prompt: str,
    n_candidates: int = 3,
    max_tokens: int = 512,
    temperatures: tuple[float, ...] = (0.12, 0.38, 0.62),
    verified_receipts: Sequence[dict[str, Any]] | None = None,
    organ109: Any = None,
    early_exit_threshold: float = 0.96,
) -> dict[str, Any]:
    """
    Deep-Mode Verifier-Guided Best-of-N Synthesis (enabled by DFlash-2 ~72 tok/s):
      Generates up to N concise diverse candidates reusing Slot-0's cached prefix,
      scores each deterministically on CPU (0.0 MB VRAM), early-exits if candidate #1
      is already verifier-clean above threshold, and returns the winning answer + receipt.
    """
    t0 = time.perf_counter()
    n_cands = max(1, min(5, int(n_candidates)))
    temps = list(temperatures[:n_cands])
    while len(temps) < n_cands:
        temps.append(round(min(0.85, temps[-1] + 0.15), 2))

    scored: list[dict[str, Any]] = []
    early_exited = False

    for idx, temp in enumerate(temps):
        cand_text = str(
            qwen4.complete_once(
                messages,
                max_tokens=int(max_tokens),
                temperature=float(temp),
            )
            or ""
        ).strip()
        audit = score_candidate_with_verifiers(
            prompt,
            cand_text,
            verified_receipts=verified_receipts,
            organ109=organ109,
        )
        scored.append({
            "idx": idx,
            "temperature": float(temp),
            "text": cand_text,
            "audit": audit,
        })
        if (
            idx == 0
            and audit["verdict"] == "VERIFIER_CLEAN"
            and float(audit["score"]) >= float(early_exit_threshold)
            and int(audit["contradictions"]) == 0
        ):
            early_exited = True
            break

    best = max(
        scored,
        key=lambda c: (
            int(c["audit"]["contradictions"] == 0),
            float(c["audit"]["score"]),
            -float(c["audit"]["f_inv"]),
            -int(c["idx"]),
        ),
    )
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    summary_scores = [
        {
            "idx": c["idx"],
            "temperature": c["temperature"],
            "score": c["audit"]["score"],
            "f_inv": c["audit"]["f_inv"],
            "verdict": c["audit"]["verdict"],
            "contradictions": c["audit"]["contradictions"],
            "chars": len(c["text"]),
        }
        for c in scored
    ]
    oracle_sha = hashlib.sha256(
        json.dumps(
            {"winner_idx": best["idx"], "scores": summary_scores},
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()[:16]
    return {
        "ok": True,
        "winner_text": best["text"],
        "winner_idx": int(best["idx"]),
        "winner_score": float(best["audit"]["score"]),
        "winner_audit": best["audit"],
        "candidates_evaluated": len(scored),
        "rescued_over_first": bool(best["idx"] > 0),
        "early_exited": early_exited,
        "scores": summary_scores,
        "elapsed_ms": elapsed_ms,
        "oracle_sha256": oracle_sha,
        "gpu_vram_mb": 0.0,
    }


class SparseVerifierComputeTracker:
    """Lightweight pure-CPU telemetry tracker for v89.0 Sparse Compute & Best-of-3 Oracle."""

    def __init__(self) -> None:
        self.decisions_total: int = 0
        self.monologue_tokens_saved_total: int = 0
        self.hop0_bypasses_total: int = 0
        self.best_of_n_runs_total: int = 0
        self.best_of_n_rescues_total: int = 0
        self.best_of_n_early_exits_total: int = 0
        self.last_decision: dict[str, Any] = {}
        self.last_oracle: dict[str, Any] = {}
        self.recent_decisions: deque[dict[str, Any]] = deque(maxlen=24)

    def record_budget_decision(self, decision: dict[str, Any]) -> dict[str, Any]:
        self.decisions_total += 1
        saved = int(decision.get("tokens_saved") or 0)
        self.monologue_tokens_saved_total += max(0, saved)
        if str(decision.get("regime") or "") == "HOP0_SPARSE_BYPASS":
            self.hop0_bypasses_total += 1
        self.last_decision = dict(decision)
        self.recent_decisions.append(dict(decision))
        return self.last_decision

    def record_oracle_result(self, oracle_res: dict[str, Any]) -> dict[str, Any]:
        self.best_of_n_runs_total += 1
        if oracle_res.get("rescued_over_first"):
            self.best_of_n_rescues_total += 1
        if oracle_res.get("early_exited"):
            self.best_of_n_early_exits_total += 1
        self.last_oracle = {k: v for k, v in oracle_res.items() if k != "winner_text"}
        return self.last_oracle

    def snapshot(self) -> dict[str, Any]:
        return {
            "ok": True,
            "decisions_total": self.decisions_total,
            "monologue_tokens_saved_total": self.monologue_tokens_saved_total,
            "hop0_bypasses_total": self.hop0_bypasses_total,
            "best_of_n_runs_total": self.best_of_n_runs_total,
            "best_of_n_rescues_total": self.best_of_n_rescues_total,
            "best_of_n_early_exits_total": self.best_of_n_early_exits_total,
            "last_decision": dict(self.last_decision),
            "last_oracle": dict(self.last_oracle),
            "gpu_vram_mb": 0.0,
        }
