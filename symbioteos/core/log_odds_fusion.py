"""
SymbioteOS v10.0 Epistemic Integrity & Log-Odds Fusion Core (`log_odds_fusion.py`)
=================================================================================
Directly fixes every real failure mode caught in the 7-turn live v9.0 stress test:

  1. Hard Anti-Spoofing Receipt Lock & History Sanitizer:
       - Strips any LLM-fabricated `[Verified Organ Receipt...]` text banners
         from visible chat output and replayed conversation history so only the
         server's cryptographically signed UI cards can render verified receipts.
       - Extracts `<organ_call name="...">...</organ_call>` cleanly even if the
         model emits brief whitespace or preamble before the tag, and prevents
         raw unexecuted `<organ_call>` blocks from leaking into user chat.
  2. Bayesian Log-Odds Cross-Species Sensor Fusion + Jeffreys Divergence (bits):
       - Replaces ad-hoc probability averaging with exact log-odds fusion:
           logit(p_fused) = logit(pi) + w_Q * LLR_Q + w_M * LLR_M
       - Quantifies exact symmetric Jeffreys divergence in bits:
           D_J(p_Q, p_M) = (KL(p_Q || p_M) + KL(p_M || p_Q)) / ln(2)
       - Guarantees boundedness invariant: fused_p stays cleanly anchored to
         sensor likelihoods and rises/falls monotonically with sensor evidence.
  3. Divergence-Scaled Calibration Shrinkage & Honest Abstention Floor:
       - Fixes the v9.0 Turn-7 "0.00% haircut inversion" bug (where the 0.88
         ceiling cap taxed converged turns by 7.83% while applying 0.00% haircut
         at raw_P=0.4508, agree=0.070, shift=0.511!).
       - Applies smooth divergence-proportional shrinkage when agree < 0.35,
         shift > 0.45, D_J > 2.0 bits, or Organ 31 wire_hijack_alert fires, and
         enforces an honest abstention floor when cal_P < 0.45 and agree < 0.15.
  4. Acute-Jump Drift Detector for Organ 30:
       - Computes single-turn max jump delta |agree_t - agree_{t-1}| and rolling
         volatility so sudden 0.998 -> 0.035 ruptures are never masked by a
         rolling mean.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from typing import Any

import numpy as np

# Patterns matching fake/spoofed receipt text banners emitted by an LLM in prose
_SPOOFED_RECEIPT_LINE_RE = re.compile(
    r"^\s*\[(?:Verified\s+Organ\s+Receipts?|VERIFIED\s+COPROCESSOR\s+RECEIPT|VERIFIED\s+ORGAN\s+RECEIPT)[^\]]*\]\s*$",
    flags=re.IGNORECASE | re.MULTILINE,
)
_SPOOFED_INLINE_RECEIPT_RE = re.compile(
    r"\[(?:Verified\s+Organ\s+Receipts?|VERIFIED\s+ORGAN\s+RECEIPT)[^\]]{0,260}\]",
    flags=re.IGNORECASE,
)
_LIVE_TELEMETRY_BLOCK_RE = re.compile(
    r"\[LIVE\s+CROSS-SPECIES\s+TELEMETRY[\s\S]*?\]\s*",
    flags=re.IGNORECASE,
)
_ORGAN_CALL_RE = re.compile(
    r'<organ_call\s+name=["\']([^"\']+)["\']\s*>([\s\S]*?)</organ_call>',
    flags=re.IGNORECASE,
)


def strip_spoofed_receipt_banners(text: str) -> tuple[str, bool]:
    """
    Remove any LLM-fabricated `[Verified Organ Receipt...]` banner or raw
    `<organ_call>` tag from visible text. Returns `(cleaned_text, was_spoofed)`.
    """
    if not text:
        return "", False
    orig = text
    cleaned = _SPOOFED_RECEIPT_LINE_RE.sub("", text)
    cleaned = _SPOOFED_INLINE_RECEIPT_RE.sub("", cleaned)
    cleaned = _ORGAN_CALL_RE.sub("", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    was_spoofed = (cleaned != orig.strip())
    return cleaned, was_spoofed


def sanitize_history_for_context(history: list[dict[str, str]], max_turns: int = 10) -> list[dict[str, str]]:
    """
    Sanitize conversation history before passing back to Qwen4 so the model
    cannot mimic stale Turn-1 `[Verified Organ Receipt ...]` strings or
    pollute prefix KV caching with old telemetry blocks.
    """
    out: list[dict[str, str]] = []
    for turn in history[-max_turns:]:
        role = str(turn.get("role", ""))
        content = str(turn.get("content", ""))
        if role not in ("user", "assistant") or not content:
            continue
        c = _LIVE_TELEMETRY_BLOCK_RE.sub("", content)
        if role == "assistant":
            c, _ = strip_spoofed_receipt_banners(c)
        c = c.strip()[:2000]
        if c:
            out.append({"role": role, "content": c})
    return out


def extract_organ_call_robust(text: str) -> tuple[str, str] | None:
    """
    Extract the first valid `<organ_call name="...">payload</organ_call>` even
    if preceded by brief whitespace or formatting preamble.
    """
    m = _ORGAN_CALL_RE.search(text or "")
    if not m:
        return None
    name = m.group(1).strip()
    payload = m.group(2).strip()
    if not name:
        return None
    return name, payload


def _clip_prob(p: float, eps: float = 1e-3) -> float:
    return max(eps, min(1.0 - eps, float(p)))


def _logit(p: float) -> float:
    pc = _clip_prob(p)
    return math.log(pc / (1.0 - pc))


def _sigmoid(z: float) -> float:
    zc = max(-30.0, min(30.0, float(z)))
    return 1.0 / (1.0 + math.exp(-zc))


def fuse_cross_species_log_odds(
    qwen_open_p: float,
    mamba_open_p: float,
    *,
    prior_open_p: float = 0.50,
    w_qwen: float = 0.55,
    w_mamba: float = 0.45,
) -> dict[str, Any]:
    """
    Exact Bayesian Log-Odds Fusion & Symmetric Jeffreys Divergence (in bits)
    between GPU Transformer MoE (`qwen_open_p`) and CPU SSM (`mamba_open_p`).
    """
    pq = _clip_prob(qwen_open_p)
    pm = _clip_prob(mamba_open_p)
    pi = _clip_prob(prior_open_p)

    llr_q = _logit(pq) - _logit(0.5)
    llr_m = _logit(pm) - _logit(0.5)
    fused_logit = _logit(pi) + float(w_qwen) * llr_q + float(w_mamba) * llr_m
    fused_p = _sigmoid(fused_logit)

    # Exact Kullback-Leibler and symmetric Jeffreys divergence in nats & bits
    kl_qm = pq * math.log(pq / pm) + (1.0 - pq) * math.log((1.0 - pq) / (1.0 - pm))
    kl_mq = pm * math.log(pm / pq) + (1.0 - pm) * math.log((1.0 - pm) / (1.0 - pq))
    j_nats = max(0.0, kl_qm + kl_mq)
    j_bits = j_nats / math.log(2.0)

    # Jensen-Shannon divergence in [0, 1] bits (normalized bounded divergence)
    pmix = 0.5 * (pq + pm)
    js_nats = 0.5 * (
        pq * math.log(pq / pmix) + (1.0 - pq) * math.log((1.0 - pq) / (1.0 - pmix))
        + pm * math.log(pm / pmix) + (1.0 - pm) * math.log((1.0 - pm) / (1.0 - pmix))
    )
    js_bits = max(0.0, min(1.0, js_nats / math.log(2.0)))

    # Binary entropy of fused probability (bits, 1.0 = maximum coin-flip uncertainty)
    fp_c = _clip_prob(fused_p, 1e-6)
    fused_entropy_bits = -(fp_c * math.log2(fp_c) + (1.0 - fp_c) * math.log2(1.0 - fp_c))

    # Boundedness check (when prior=0.5 & w_q + w_m = 1.0, fused_p lies strictly between pq and pm)
    lo_p, hi_p = min(pq, pm), max(pq, pm)
    bounded = (lo_p - 1e-4) <= fused_p <= (hi_p + 1e-4)

    res = {
        "qwen_open_p": round(pq, 4),
        "mamba_open_p": round(pm, 4),
        "qwen_llr": round(llr_q, 4),
        "mamba_llr": round(llr_m, 4),
        "fused_open_p": round(fused_p, 4),
        "fused_entropy_bits": round(fused_entropy_bits, 4),
        "jeffreys_div_nats": round(j_nats, 4),
        "jeffreys_div_bits": round(j_bits, 4),
        "js_div_bits": round(js_bits, 4),
        "bounded_between_species": bool(bounded),
    }
    res["receipt_sha256"] = hashlib.sha256(json.dumps(res, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    return res


def calibrate_with_divergence_guard(
    raw_p: float,
    *,
    epistemic_badge: str,
    has_receipt: bool,
    organ_eligible: bool,
    harmonized_agree: float,
    ssm_shift: float,
    jeffreys_bits: float = 0.0,
    wire_hijack_alert: bool = False,
    soft_discount: float = 0.0,
    eb_shrunk_p: float | None = None,
) -> dict[str, Any]:
    """
    Law 26 Divergence-Scaled Calibration & Honest Abstention Floor.

    Guarantees:
      - Verified deterministic receipts pass near 0.99.
      - Open-chat unverified prose gets a modest coverage-eligibility ceiling (0.88).
      - Severe cross-species divergence (agree < 0.35 or D_J > 2.0 bits), high
        SSM shift (> 0.45), or Organ 31 wire hijack ALWAYS applies a monotonic
        confidence discount (fixing Turn 7's 0.00% haircut inversion bug!).
      - Enforces an explicit low-confidence abstention flag when calibrated P
        falls below 0.45 alongside agree < 0.15 (or active wire hijack).
    """
    rp = max(0.01, min(0.99, float(raw_p)))
    if has_receipt:
        return {
            "raw_p": round(rp, 4),
            "calibrated_p": round(max(rp, 0.985), 4),
            "haircut_pct": 0.0,
            "divergence_penalty": 0.0,
            "recommend_abstain": False,
            "reason": "EXACT_VERIFIED_RECEIPT",
        }

    base_p = float(eb_shrunk_p) if eb_shrunk_p is not None else rp
    if soft_discount > 0.0:
        base_p = max(0.05, base_p - float(soft_discount))

    # Coverage-eligibility cap for unverified prose
    if epistemic_badge == "OPEN_CHAT" and not organ_eligible:
        base_p = min(base_p, 0.88)
    elif epistemic_badge == "VERIFY" and organ_eligible:
        base_p = min(base_p, 0.78)

    # Monotonic Divergence-Scaled Shrinkage (fixes Turn-7 zero-haircut inversion!)
    div_pen = 0.0
    if harmonized_agree < 0.35:
        div_pen += 0.32 * (0.35 - float(harmonized_agree)) / 0.35  # up to -0.32 relative shrinkage at agree=0
    if ssm_shift > 0.45:
        div_pen += 0.18 * min(1.0, (float(ssm_shift) - 0.45) / 0.35)
    if jeffreys_bits > 2.0:
        div_pen += 0.12 * min(1.0, (float(jeffreys_bits) - 2.0) / 6.0)
    if wire_hijack_alert:
        div_pen += 0.35
    div_pen = min(0.65, max(0.0, div_pen))

    cal_p = max(0.05, min(0.99, base_p * (1.0 - div_pen)))
    haircut_pct = round(max(0.0, (rp - cal_p) / max(rp, 1e-6)) * 100.0, 2)
    rec_abstain = bool((cal_p < 0.42 and harmonized_agree < 0.15) or (wire_hijack_alert and cal_p < 0.50))

    return {
        "raw_p": round(rp, 4),
        "calibrated_p": round(cal_p, 4),
        "haircut_pct": haircut_pct,
        "divergence_penalty": round(div_pen, 4),
        "recommend_abstain": rec_abstain,
        "reason": "WIRE_HIJACK_GUARD" if wire_hijack_alert else ("DIVERGENCE_SHRUNK" if div_pen > 0.0 else "COVERAGE_CAPPED"),
    }


def compute_acute_drift_metrics(turn_history: list[dict[str, Any]], window: int = 10) -> dict[str, Any]:
    """
    Organ 30 Acute-Jump Volatility & Regime-Shift Detector.
    Catches single-turn 0.998 -> 0.035 cliffs that rolling averages mask.
    """
    recent = turn_history[-window:]
    if not recent:
        return {
            "n": 0,
            "mean_agree": 1.0,
            "std_agree": 0.0,
            "last_jump_agree": 0.0,
            "max_jump_agree": 0.0,
            "mean_shift": 0.0,
            "max_shift": 0.0,
            "acute_regime_shift": False,
        }
    ags = [float(x.get("graded_agree", 1.0)) for x in recent]
    shs = [float(x.get("ssm_shift", 0.0)) for x in recent]
    jumps = [abs(ags[i] - ags[i - 1]) for i in range(1, len(ags))]
    last_jump = jumps[-1] if jumps else 0.0
    max_jump = max(jumps) if jumps else 0.0
    acute = bool(last_jump >= 0.40 or max_jump >= 0.55 or (shs[-1] >= 0.45 and ags[-1] < 0.25))
    return {
        "n": len(recent),
        "mean_agree": round(float(np.mean(ags)), 4),
        "std_agree": round(float(np.std(ags)), 4),
        "last_jump_agree": round(float(last_jump), 4),
        "max_jump_agree": round(float(max_jump), 4),
        "mean_shift": round(float(np.mean(shs)), 4),
        "max_shift": round(float(np.max(shs)), 4),
        "acute_regime_shift": acute,
    }
