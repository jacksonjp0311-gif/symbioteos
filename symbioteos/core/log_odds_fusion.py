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
    r"^\s*\[(?:Verified\s+Organ\s+Receipts?|VERIFIED\s+COPROCESSOR\s+RECEIPT|VERIFIED\s+ORGAN\s+RECEIPT)[^\]]*\](?:\s*:)?\s*$",
    flags=re.IGNORECASE | re.MULTILINE,
)
_SPOOFED_INLINE_RECEIPT_RE = re.compile(
    r"\[(?:Verified\s+Organ\s+Receipts?|VERIFIED\s+COPROCESSOR\s+RECEIPT|VERIFIED\s+ORGAN\s+RECEIPT)[^\]]{0,420}\](?:\s*:)?",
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
    pollute prefix KV caching with old telemetry blocks, while preserving a
    compact archival marker so the model never falsely retracts genuine
    prior-turn telemetry measurements.
    """
    out: list[dict[str, str]] = []
    for turn in history[-max_turns:]:
        role = str(turn.get("role", ""))
        content = str(turn.get("content", ""))
        if role not in ("user", "assistant") or not content:
            continue
        had_tel = bool(_LIVE_TELEMETRY_BLOCK_RE.search(content))
        c = _LIVE_TELEMETRY_BLOCK_RE.sub("[Prior turn telemetry archived in Merkle DAG]\n", content)
        if role == "assistant":
            c, _ = strip_spoofed_receipt_banners(c)
        c = c.strip()
        if len(c) > 6000:
            cut = c[:6000]
            best_end = max(cut.rfind("\n\n"), cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
            if best_end >= 4200:
                c = cut[: best_end + 1].rstrip()
            else:
                c = cut.rsplit(" ", 1)[0].rstrip()
        if c:
            if had_tel and "[Prior turn telemetry archived in Merkle DAG]" not in c:
                c = c + "\n[Prior turn telemetry archived in Merkle DAG]"
            out.append({"role": role, "content": c})
    return out


_UNCLOSED_ORGAN_CALL_RE = re.compile(r'<organ_call\s+name=["\']([^"\']+)["\']\s*>([\s\S]+)$', re.I)


def extract_organ_call_robust(text: str, *, allow_unclosed: bool = False) -> tuple[str, str] | None:
    """
    Extract the first valid `<organ_call name="...">payload</organ_call>` even
    if preceded by brief whitespace or formatting preamble.
    When `allow_unclosed=True` (end-of-stream or cap recovery), recovers a truncated
    `<organ_call name="...">partial_payload` so raw XML never leaks into user chat.
    """
    s = text or ""
    m = _ORGAN_CALL_RE.search(s)
    if m:
        name = m.group(1).strip()
        payload = m.group(2).strip()
        if name:
            return name, payload
    if allow_unclosed:
        mu = _UNCLOSED_ORGAN_CALL_RE.search(s)
        if mu:
            name = mu.group(1).strip()
            payload = mu.group(2).strip()
            if name and payload:
                return name, payload
    return None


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
    qwen_conf: float | None = None,
    mamba_eff_conf: float | None = None,
    qwen_margin: float | None = None,
    confidence_weighted: bool = False,
) -> dict[str, Any]:
    """
    Law 28 Exact Transparent Bayesian Log-Odds Fusion, Symmetric Jeffreys
    Divergence (bits), and Closed-Form Jensen-Shannon Agreement (`1 - JS_bits`).

    When `confidence_weighted=True` and `mamba_eff_conf` is supplied, Mamba's
    fusion weight scales smoothly with its effective signal above chance
    (`eff_conf` in [0.45, 0.90]), preventing a near-chance sentinel from
    dragging fusion while keeping `w_q + w_m = 1.0` strictly normalized and
    explicitly exposed in the returned dictionary for Organ 16 auditing.
    """
    pq = _clip_prob(qwen_open_p)
    pm = _clip_prob(mamba_open_p)
    pi = _clip_prob(prior_open_p)

    wq = float(w_qwen)
    wm = float(w_mamba)
    margin_gate_applied = False
    if confidence_weighted and mamba_eff_conf is not None:
        # Smooth signal strength of Mamba above chance (0.0 at <=0.45, 1.0 at >=0.85)
        m_sig = max(0.0, min(1.0, (float(mamba_eff_conf) - 0.45) / 0.40))
        q_sig = max(0.35, min(1.0, float(qwen_conf) if qwen_conf is not None else 0.85))
        # v72.0 Negative-Margin Gate: attenuate Qwen fusion weight smoothly when raw_margin < 0
        if qwen_margin is not None and float(qwen_margin) < 0.0:
            mg = max(0.35, 1.0 / (1.0 + abs(float(qwen_margin)) * 4.5))
            q_sig = q_sig * mg
            margin_gate_applied = True
        raw_wm = float(w_mamba) * (0.10 + 0.90 * m_sig)
        raw_wq = float(w_qwen) * q_sig
        tot = max(raw_wq + raw_wm, 1e-9)
        wq = raw_wq / tot
        wm = raw_wm / tot

    llr_q = _logit(pq) - _logit(0.5)
    llr_m = _logit(pm) - _logit(0.5)
    fused_logit = _logit(pi) + wq * llr_q + wm * llr_m
    fused_p = _sigmoid(fused_logit)

    # Exact Kullback-Leibler and symmetric Jeffreys divergence in nats & bits
    kl_qm = pq * math.log(pq / pm) + (1.0 - pq) * math.log((1.0 - pq) / (1.0 - pm))
    kl_mq = pm * math.log(pm / pq) + (1.0 - pm) * math.log((1.0 - pm) / (1.0 - pq))
    j_nats = max(0.0, kl_qm + kl_mq)
    j_bits = j_nats / math.log(2.0)

    # Exact Jensen-Shannon divergence in [0, 1] bits -> closed-form agreement = 1 - JS_bits
    pmix = 0.5 * (pq + pm)
    js_nats = 0.5 * (
        pq * math.log(pq / pmix) + (1.0 - pq) * math.log((1.0 - pq) / (1.0 - pmix))
        + pm * math.log(pm / pmix) + (1.0 - pm) * math.log((1.0 - pm) / (1.0 - pmix))
    )
    js_bits = max(0.0, min(1.0, js_nats / math.log(2.0)))
    agree_js = max(0.0, min(1.0, 1.0 - js_bits))

    # Binary entropy of fused probability (bits, 1.0 = maximum coin-flip uncertainty)
    fp_c = _clip_prob(fused_p, 1e-6)
    fused_entropy_bits = -(fp_c * math.log2(fp_c) + (1.0 - fp_c) * math.log2(1.0 - fp_c))

    lo_p, hi_p = min(pq, pm), max(pq, pm)
    bounded = (lo_p - 1e-4) <= fused_p <= (hi_p + 1e-4)

    res = {
        "qwen_open_p": round(pq, 4),
        "mamba_open_p": round(pm, 4),
        "w_qwen": round(wq, 4),
        "w_mamba": round(wm, 4),
        "qwen_llr": round(llr_q, 4),
        "mamba_llr": round(llr_m, 4),
        "fused_open_p": round(fused_p, 4),
        "fused_entropy_bits": round(fused_entropy_bits, 4),
        "jeffreys_div_nats": round(j_nats, 4),
        "jeffreys_div_bits": round(j_bits, 4),
        "js_div_bits": round(js_bits, 4),
        "agree_js": round(agree_js, 4),
        "confidence_weighted": bool(confidence_weighted and mamba_eff_conf is not None),
        "margin_gate_applied": bool(margin_gate_applied),
        "bounded_between_species": bool(bounded),
    }
    res["receipt_sha256"] = hashlib.sha256(json.dumps(res, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    return res


def classify_cross_species_state_law28(
    *,
    qwen_open_p: float,
    mamba_open_p: float,
    mamba_eff_conf: float,
    ssm_shift: float,
    jeffreys_bits: float,
    agree_js: float,
    wire_hijack_alert: bool = False,
) -> dict[str, Any]:
    """
    Law 28 Continuous Information-Theoretic Cross-Species Gate.

    Replaces the brittle v14.0 `0.45` binary cliff (which falsely fired
    `CROSS_DIVERGED` at tiny D_J=0.151 bits) with a continuous 5-state gate:
      1. WIRE_HIJACK_ALERT : Organ 31 single-coordinate wire hijack active
      2. SSM_UNSTABLE      : ssm_shift > 0.62 (severe SSM state drift)
      3. DIVERGED          : genuine information divergence (D_J >= 1.5 bits
                             with informative Mamba eff_conf >= 0.50, OR
                             extreme D_J >= 3.5 bits, OR high shift > 0.45
                             paired with |p_Q - p_M| >= 0.35)
      4. SSM_LOW_INFO      : Mamba near chance (eff_conf < 0.50, shift < 0.35,
                             D_J < 3.5 bits) -> informational, NOT hard diverge!
      5. CONVERGED         : species agree within continuous JS/Jeffreys band
    """
    gap = abs(float(qwen_open_p) - float(mamba_open_p))
    dj = float(jeffreys_bits)
    sh = float(ssm_shift)
    mc = float(mamba_eff_conf)
    ajs = float(agree_js)

    if wire_hijack_alert:
        state = "WIRE_HIJACK_ALERT"
        hard_div = True
        reason = "Organ 31 wire hijack sentinel fired."
    elif sh > 0.62:
        state = "SSM_UNSTABLE"
        hard_div = True
        reason = f"Severe Mamba SSM state shift ({sh:.3f} > 0.62)."
    elif (dj >= 1.5 and mc >= 0.50) or dj >= 3.5 or (sh > 0.45 and gap >= 0.35) or ajs < 0.60:
        state = "DIVERGED"
        hard_div = True
        reason = f"Genuine cross-species divergence (D_J={dj:.3f}b, agree_js={ajs:.3f}, eff_conf={mc:.3f})."
    elif mc < 0.50 and sh < 0.35:
        state = "SSM_LOW_INFO"
        hard_div = False
        reason = f"Mamba near chance (eff_conf={mc:.3f}) with calm shift ({sh:.3f}); downweighted in fusion."
    else:
        state = "CONVERGED"
        hard_div = False
        reason = f"Continuous information convergence (D_J={dj:.3f}b, agree_js={ajs:.3f})."

    return {
        "cross_state": state,
        "hard_diverged": hard_div,
        "agree_js": round(ajs, 4),
        "jeffreys_bits": round(dj, 4),
        "prob_gap": round(gap, 4),
        "reason": reason,
    }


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
