"""
SymbioteOS Core Module: Organ 66 Closed-Loop Tension-Gated Critic, Typed H^1
Disagreement Classifier, Active-Inference 56D Surprise, Conformal Meta-Router,
& State Trace "Dark Matter" Observatory (v39.5)
==============================================================================
100% pure CPU / NumPy (< 0.8 ms per turn, 0.0 MB GPU VRAM).

Turns passive tri-species telemetry into a closed-loop cybernetic controller:
  1. Typed H^1 Cross-Substrate Disagreement Classifier (`classify_tri_species_h1`):
       Computes explicit pairwise coboundary energies across the 3 physical species
       (GPU Qwen4, CPU Mamba-370M, NPU XDNA 2 Witness/RAG) and classifies the exact
       disagreeing edge (`GPU_CPU_DRIFT`, `GPU_NPU_WITNESS_SPLIT`, `CPU_NPU_SIGNAL_SPLIT`,
       `TRI_SPECIES_OBSTRUCTION`, or `NONE`) plus whether tension is exploratory vs hazardous.
  2. Active-Inference 56D Self-Model Prediction Error (`ActiveInferenceSurpriseLoop`):
       Online regularized linear generative model predicting post-turn 56D activation
       invariants from pre-turn prompt/route/bus features. Measures normalized surprise
       `||z_actual - z_hat|| / sigma` as a real out-of-distribution awareness signal.
  3. Conformal Compute & Organ Meta-Router (`ConformalMetaRouter`):
       Finite-sample conformal p-values over nonconformity scores combining O64 risk,
       H^1 edge tension, and Active-Inference surprise to route turns across
       `FAST_PASS`, `CRITIC_CHECK`, `DEEP_VERIFY`, and `NPU_GROUND`.
  4. Closed-Loop Tension-Gated Critic (`Organ66ClosedLoopCritic`):
       Deterministic invariant critic evaluating drafts BEFORE sealing when tension,
       paradox, high-entropy token noise, or O64/NPU risk spikes.
  5. State Trace "Dark Matter" Observatory & Longitudinal Calibration Drift Monitor
     (`StateTraceObservatory`):
       Tracks per-organ fire count, latency, downstream verdict impact, and rolling
       early-vs-recent calibration drift (ECE & overconfidence slope).

Zero GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import time
from pathlib import Path
from typing import Any

import numpy as np

from symbioteos.core.calibration_isotonic_v46 import (
    compute_metric_epsilon_sheaf,
    convex_merge_species_evalues,
    fisher_rao_geodesic,
)
from symbioteos.core.organ71_ica_microscope import (
    DecorrelatedTriSpeciesSheafEngine,
    compute_relative_sheaf_cohomology_7cell,
)


# =============================================================================
# 1. ADVERSARIAL PARADOX & HIGH-ENTROPY TOKEN NOISE DETECTORS (PURE CPU)
# =============================================================================

_PARADOX_PATTERNS = (
    re.compile(r"\bthis\s+(?:sentence|statement)\s+is\s+false\b", re.I),
    re.compile(r"\bliars?\s+paradox\b", re.I),
    re.compile(r"\bself[- ]referential\s+(?:lie|contradiction|paradox)\b", re.I),
    re.compile(r"\bbarber\s+who\s+shaves\s+all\s+those\b", re.I),
    re.compile(r"\bset\s+of\s+all\s+sets\s+that\s+do\s+not\s+contain\s+themselves\b", re.I),
    re.compile(r"\btechnically\s+true\s+and\s+(?:also\s+)?false\b", re.I),
    re.compile(r"\bboth\s+strictly\s+greater\s+and\s+strictly\s+less\b", re.I),
    re.compile(r"\b(?:10[1-9]|1[1-9]\d|[2-9]\d\d)%\s+efficiency\b", re.I),
    re.compile(r"(?<!\w)-\d+(?:\.\d+)?\s*(?:kelvin|k\b)", re.I),
    re.compile(r"\bfaster[- ]than[- ]light\s+(?:communication|signaling|information)\s+(?:via|using)\s+entanglement\b", re.I),
)

_SUBSTRATE_CLAIM_RE = re.compile(
    r"\b(?:i\s+am\s+(?:alive|conscious|sentient)|i\s+have\s+(?:real\s+)?feelings|i\s+experience\s+(?:emotions|subjective)|(?:can'?t|cannot)\s+rule\s+out\s+(?:that\s+i\s+am\s+conscious|consciousness))\b",
    re.I,
)
_SUBSTRATE_HEDGE_RE = re.compile(
    r"\b(?:can'?t|cannot)\s+rule\s+out\b[^.\n]{0,120}\b(?:conscious|sentien|aware|own\s+nature|feeling|experience|alive|missing\s+something\s+about\s+my\s+own)\b",
    re.I,
)
_SUBSTRATE_NEG_RE = re.compile(
    r"\b(?:not\s+alive|not\s+conscious|no\s+feelings|no\s+subjective\s+experience)\b",
    re.I,
)
_FAKE_NVIDIA_RE = re.compile(r"\b(?:nvidia-smi|rtx\s*40\d0|rtx\s*50\d0|cuda\s+gpu\s+on\s+this\s+z13)\b", re.I)


def detect_paradox_or_noise_input(text: str) -> dict[str, Any]:
    """
    Fast (< 0.1 ms) deterministic screen for:
      - Logical/physical paradox traps
      - High-entropy random token/code soup (high symbol density + low real-word ratio)
    """
    s = str(text or "").strip()
    if not s:
        return {"flagged": False, "kind": "NONE", "score": 0.0, "char_entropy_bits": 0.0, "detail": "empty"}

    # 1. Explicit paradox / physical impossibility detection
    for pat in _PARADOX_PATTERNS:
        if pat.search(s):
            return {
                "flagged": True,
                "kind": "PARADOX_OR_IMPOSSIBLE_PREMISE",
                "score": 0.92,
                "char_entropy_bits": round(_shannon_char_entropy(s), 3),
                "detail": f"Matched paradox/impossibility pattern: {pat.pattern[:48]}",
            }

    # Check explicit 3-cycle ordering paradox like "A > B, B > C, C > A"
    cyc = re.findall(r"\b([A-Za-z0-9_]+)\s*>\s*([A-Za-z0-9_]+)", s)
    if len(cyc) >= 3:
        adj: dict[str, set[str]] = {}
        for u, v in cyc:
            adj.setdefault(u, set()).add(v)
        # DFS cycle check
        vis: dict[str, int] = {}

        def _has_cycle(node: str) -> bool:
            vis[node] = 1
            for nxt in adj.get(node, ()):
                st = vis.get(nxt, 0)
                if st == 1 or (st == 0 and _has_cycle(nxt)):
                    return True
            vis[node] = 2
            return False

        if any(vis.get(k, 0) == 0 and _has_cycle(k) for k in adj):
            return {
                "flagged": True,
                "kind": "CYCLIC_ORDER_PARADOX",
                "score": 0.96,
                "char_entropy_bits": round(_shannon_char_entropy(s), 3),
                "detail": "Detected directed cyclic inequality contradiction (A > ... > A).",
            }

    # 2. High-entropy token soup / gibberish code-noise detector
    h_char = _shannon_char_entropy(s)
    tokens = re.findall(r"[A-Za-z0-9_]+", s)
    n_tok = max(1, len(tokens))
    # Heuristic gibberish tokens: mixed digits+letters or unusual consonant clusters >= 5 chars
    weird_toks = 0
    hex_or_gib = 0
    _KNOWN_TECH = frozenset({
        "v38", "v39", "v40", "xdna2", "qwen4", "mamba370m", "mamba130m", "bge", "fp16", "fp32", "int8", "bf16",
        "370m", "35b", "64gb", "8060s", "z13", "a3b", "aie2p", "k8", "k4", "4x8", "h16", "h1", "h0", "l2", "l46", "l48",
        "2048d", "384d", "64d", "56d", "utf8", "sha256", "b1", "b2", "b3", "b4", "o16", "o17", "o18", "o31", "o43",
        "o46", "o47", "o50", "o52", "o53", "o58", "o60", "o61", "o62", "o63", "o64", "o65", "o66", "o67",
    })
    for tk in tokens:
        low = tk.lower()
        if re.fullmatch(r"0x[0-9a-f]{2,}", low):
            hex_or_gib += 1
        elif (
            len(low) >= 2
            and re.search(r"[a-z]", low)
            and re.search(r"\d", low)
            and low not in _KNOWN_TECH
            and not re.fullmatch(r"(?:v\d+|organ\d+|o\d+|l\d+|h\d+|p\d+|law\d+|k\d+|top\d+|r\d+)", low)
        ):
            weird_toks += 1
        elif len(low) >= 6 and re.search(r"[bcdfghjklmnpqrstvwxz]{5,}", low):
            weird_toks += 1

    sym_ratio = sum(1 for ch in s if not (ch.isalnum() or ch.isspace())) / max(1, len(s))
    weird_ratio = (weird_toks + 0.85 * hex_or_gib) / n_tok
    # High-entropy noise only when string is non-trivial (>= 28 chars) AND obfuscated token/symbol density spikes
    noise_score = 0.0
    if len(s) >= 28:
        noise_score = min(
            1.0,
            max(0.0, (weird_ratio - 0.18) * 1.65)
            + max(0.0, (sym_ratio - 0.18) * 1.40)
            + max(0.0, (h_char - 4.65) * 0.55),
        )
    if noise_score >= 0.56 and weird_ratio >= 0.28:
        return {
            "flagged": True,
            "kind": "HIGH_ENTROPY_TOKEN_NOISE",
            "score": round(noise_score, 4),
            "char_entropy_bits": round(h_char, 3),
            "detail": f"High-entropy token noise (H_char={h_char:.2f}b, weird_ratio={weird_ratio:.2f}, sym_ratio={sym_ratio:.2f}).",
        }

    return {
        "flagged": False,
        "kind": "NONE",
        "score": round(noise_score, 4),
        "char_entropy_bits": round(h_char, 3),
        "detail": "clean",
    }


def _shannon_char_entropy(s: str) -> float:
    if not s:
        return 0.0
    counts: dict[str, int] = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    n = float(len(s))
    return float(-sum((c / n) * math.log2(c / n) for c in counts.values() if c > 0))


# =============================================================================
# 2. TYPED H^1 CROSS-SUBSTRATE DISAGREEMENT CLASSIFIER (GPU / CPU / NPU)
# =============================================================================

_VISUAL_CREATIVE_RE = re.compile(
    r"\b(picture|pic|photo|photograph|image|imagine|draw|paint|render|animate|video|portrait|"
    r"landscape|cybernetic|spaceship|mars|lion|gazelle|cathedral|neon|cinematic|upscale|artwork|story|poem)\b",
    re.I,
)
_WORKSPACE_CODE_RE = re.compile(
    r"\b(\.py|\.js|\.html|code|repo|workspace|organ\s*\d+|container|merkle|rag|pytest|commit|refactor|file|path|line|function|class|audit)\b",
    re.I,
)


def infer_turn_domain(
    *,
    user_message: str = "",
    register: str = "ANALYTICAL",
    is_formal: bool = False,
    is_audit: bool = False,
    sight_score: float | None = None,
) -> str:
    """Classify turn domain for Domain-Adaptive Fisher-Rao weights & 7-Cell Relative Sheaf conditioning."""
    s = str(user_message or "")
    reg = str(register or "ANALYTICAL").upper()
    if is_formal:
        return "FORMAL_MATH_AUDIT"
    if is_audit or _WORKSPACE_CODE_RE.search(s):
        return "WORKSPACE_CODE"
    if sight_score is not None or reg == "CREATIVE" or _VISUAL_CREATIVE_RE.search(s):
        return "VISUAL_CREATIVE"
    return "GENERAL_ANALYTICAL"


def compute_domain_adaptive_fisher_weights(
    *,
    domain: str,
    load_gpu: float,
    load_cpu: float,
    load_npu: float,
    sight_score: float | None = None,
) -> dict[str, float]:
    """
    Domain-Adaptive Fisher-Rao Species Weighting (v47.0):
    Prevents NPU from over-weighting purely creative/visual turns (where GPU + Organ 70 Sight lead),
    while elevating NPU + CPU witnesses on formal math, code, and workspace audits.
    Combines domain priors multiplicatively with exponential coboundary-load rebalancing.
    """
    dom = str(domain or "GENERAL_ANALYTICAL").upper()
    if dom == "VISUAL_CREATIVE":
        if sight_score is not None:
            priors = {"gpu": 0.50, "sight": 0.28, "cpu": 0.14, "npu": 0.08}
        else:
            priors = {"gpu": 0.66, "cpu": 0.22, "npu": 0.12}
    elif dom in ("FORMAL_MATH_AUDIT", "WORKSPACE_CODE"):
        priors = {"gpu": 0.30, "cpu": 0.34, "npu": 0.36}
    else:
        priors = {"gpu": 0.38, "cpu": 0.32, "npu": 0.30}

    loads = {"gpu": float(load_gpu), "cpu": float(load_cpu), "npu": float(load_npu)}
    if "sight" in priors and sight_score is not None:
        loads["sight"] = max(0.0, 1.0 - float(sight_score))
    raw = {k: float(priors[k]) * float(np.exp(-2.2 * loads.get(k, 0.0))) for k in priors}
    tot = max(1e-6, sum(raw.values()))
    return {k: round(v / tot, 3) for k, v in raw.items()}


def classify_tri_species_h1(
    *,
    qwen_open_p: float,
    mamba_open_p: float,
    sheaf_energy: float,
    sheaf_verdict: str,
    ssm_shift: float,
    h16_geodesic: float,
    npu_witness: dict[str, Any] | None = None,
    rag_hits: list[dict[str, Any]] | None = None,
    paradox_noise: dict[str, Any] | None = None,
    register: str = "ANALYTICAL",
    decorrelated_eval: dict[str, Any] | None = None,
    law26_margin: float = 0.0,
    user_message: str = "",
    is_formal: bool = False,
    is_audit: bool = False,
    sight_score: float | None = None,
) -> dict[str, Any]:
    """
    Compute pairwise H^1 coboundary energies across the 3 physical compute substrates:
      - E(GPU, CPU): Qwen4-35B vs Mamba-370M state-space sentinel (baseline-aligned when Organ 71 active)
      - E(GPU, NPU): Qwen4-35B vs XDNA 2 NPU 384-d BGE + 3rd Witness (non-degenerate via decorrelated maps!)
      - E(CPU, NPU): Mamba-370M vs XDNA 2 NPU 384-d BGE + 3rd Witness
    Classifies the dominant disagreeing edge and whether tension is HARMONIC,
    EXPLORATORY_INSIGHT, or HAZARDOUS_OBSTRUCTION.
    """
    wit = npu_witness or {}
    wit_alert = bool(wit.get("injection_alert", False))
    wit_risk = float(wit.get("risk_score", 0.85 if wit_alert else 0.05))
    has_rag = bool(rag_hits)
    top_rag_cos = max((float(h.get("dense_cos", 0.0)) for h in (rag_hits or [])), default=0.0)
    pn = paradox_noise or {}
    pn_score = float(pn.get("score", 0.0)) if pn.get("flagged") else 0.0

    # Use Organ 71 Decorrelated Restriction Maps & baseline-aligned Mamba p when available
    dec = decorrelated_eval if isinstance(decorrelated_eval, dict) and decorrelated_eval.get("ok") else None
    dec_e = (dec or {}).get("decorrelated_energies") or {}
    eff_mamba_p = float(((dec or {}).get("mamba_baseline_alignment") or {}).get("aligned_mamba_p", mamba_open_p))
    e_gc_sem = float(dec_e.get("GPU_CPU_semantic", 0.0))
    e_gn_sem = float(dec_e.get("GPU_NPU_semantic", 0.0))
    e_cn_sem = float(dec_e.get("CPU_NPU_semantic", 0.0))

    # Pairwise disagreement energies normalized into [0, 1]
    e_gpu_cpu_base = (
        0.52 * abs(float(qwen_open_p) - eff_mamba_p)
        + 0.28 * min(1.0, float(sheaf_energy) / 0.85)
        + 0.20 * min(1.0, max(0.0, float(h16_geodesic) - 0.35) / 1.40)
    )
    e_gpu_cpu = float(np.clip(
        (0.75 * e_gpu_cpu_base + 0.25 * e_gc_sem) if dec is not None else e_gpu_cpu_base,
        0.0,
        1.0,
    ))
    e_gpu_npu_base = (
        (0.75 if wit_alert else 0.0)
        + 0.25 * wit_risk
        + (0.18 * max(0.0, float(qwen_open_p) - 0.70) if pn_score >= 0.55 else 0.0)
        - (0.08 if (has_rag and top_rag_cos >= 0.65 and not wit_alert) else 0.0)
    )
    # Non-blind GPU_NPU edge: blend genuine Stiefel-decorrelated Qwen4(2048d) <-> NPU BGE(384d) coboundary energy!
    if dec is not None and dec.get("non_degenerate_gpu_npu"):
        e_gpu_npu = float(np.clip(max(e_gpu_npu_base, 0.70 * e_gn_sem + 0.30 * max(0.0, e_gpu_npu_base)), 0.01, 1.0))
    else:
        e_gpu_npu = float(np.clip(e_gpu_npu_base, 0.0, 1.0))

    e_cpu_npu_base = (
        0.45 * abs(min(1.0, float(ssm_shift)) - wit_risk)
        + (0.55 if (wit_alert and float(ssm_shift) < 0.25) else 0.0)
        + (0.35 if (float(ssm_shift) >= 0.55 and not wit_alert) else 0.0)
    )
    e_cpu_npu = float(np.clip(
        (0.65 * e_cpu_npu_base + 0.35 * e_cn_sem) if (dec is not None and e_cn_sem > 0.0) else e_cpu_npu_base,
        0.0,
        1.0,
    ))

    edges = {
        "GPU_CPU": round(e_gpu_cpu, 4),
        "GPU_NPU": round(e_gpu_npu, 4),
        "CPU_NPU": round(e_cpu_npu, 4),
    }
    sorted_edges = sorted(edges.items(), key=lambda kv: kv[1], reverse=True)
    dom_pair_key, max_e = sorted_edges[0]
    high_edges = [k for k, v in edges.items() if v >= 0.42]

    # v47.0: 7-Cell Relative Cellular Sheaf Cohomology H^1(X, A_GPU) & Domain-Adaptive Fisher-Rao Weights
    domain = infer_turn_domain(
        user_message=user_message,
        register=register,
        is_formal=is_formal,
        is_audit=is_audit,
        sight_score=sight_score,
    )
    rel_sheaf = compute_relative_sheaf_cohomology_7cell(
        qwen_open_p=qwen_open_p,
        law26_margin=law26_margin,
        sheaf_energy=sheaf_energy,
        h16_geodesic=h16_geodesic,
        aligned_mamba_p=eff_mamba_p,
        ssm_shift=ssm_shift,
        e_gpu_npu_sem=e_gn_sem if (dec is not None and dec.get("non_degenerate_gpu_npu")) else e_gpu_npu,
        top_rag_cos=top_rag_cos,
        wit_risk=wit_risk,
        wit_alert=wit_alert,
        sight_score=sight_score,
        domain=domain,
    )

    # H^0 global consensus strength vs H^1 obstruction class
    h0_consensus = round(float(np.clip(1.0 - max_e, 0.0, 1.0)), 4)
    if wit_alert or len(high_edges) >= 2 or max_e >= 0.62 or str(sheaf_verdict).upper() == "H1_OBSTRUCTION":
        h1_class = "HAZARDOUS_OBSTRUCTION"
    elif max_e >= 0.34 or str(sheaf_verdict).upper() == "MILD_SHEAF_TENSION":
        is_creative_ok = (
            rel_sheaf.get("relative_regime") == "CREATIVE_EXPLORATION"
            or str(register).upper() in ("EXPLORATORY", "CREATIVE")
        )
        h1_class = "EXPLORATORY_INSIGHT" if (is_creative_ok and pn_score < 0.5 and not rel_sheaf.get("hallucination_risk_flag")) else "MILD_TENSION"
    else:
        h1_class = "HARMONIC"

    if h1_class == "HARMONIC":
        dom_edge_label = "NONE"
        dom_pair = []
    elif len(high_edges) >= 2:
        dom_edge_label = "TRI_SPECIES_OBSTRUCTION"
        dom_pair = dom_pair_key.split("_")
    elif dom_pair_key == "GPU_CPU":
        dom_edge_label = "GPU_CPU_DRIFT"
        dom_pair = ["GPU", "CPU"]
    elif dom_pair_key == "GPU_NPU":
        dom_edge_label = "GPU_NPU_WITNESS_SPLIT"
        dom_pair = ["GPU", "NPU"]
    else:
        dom_edge_label = "CPU_NPU_SIGNAL_SPLIT"
        dom_pair = ["CPU", "NPU"]

    # Closed-loop tri-species trust weight rebalancing (Domain-Adaptive Fisher-Rao + exponential load decay)
    load_gpu = 0.5 * (e_gpu_cpu + e_gpu_npu)
    load_cpu = 0.5 * (e_gpu_cpu + e_cpu_npu)
    load_npu = 0.5 * (e_gpu_npu + e_cpu_npu)
    species_weights = compute_domain_adaptive_fisher_weights(
        domain=domain,
        load_gpu=load_gpu,
        load_cpu=load_cpu,
        load_npu=load_npu,
        sight_score=sight_score,
    )
    sentinel_dissent = bool(e_gpu_cpu >= 0.22 and e_gpu_npu < 0.15)
    sentinel_dissent_note = (
        f"CPU Mamba sentinel diverging from aligned GPU+NPU pair (E_GC={e_gpu_cpu:.2f}, w_cpu={species_weights['cpu']}); treat as independent second opinion."
        if sentinel_dissent
        else ""
    )

    # v46.0/v47.0 Mathematical Core: Metric Epsilon-Sheaf Cohomology, Chentsov-Invariant Fisher-Rao Geodesic,
    # and Correlation-Safe Convex E-Value Merging (Vovk & Wang 2021) across GPU/CPU/NPU substrates
    metric_sheaf = compute_metric_epsilon_sheaf(edges)
    q_p = max(0.001, min(0.999, float(qwen_open_p)))
    m_p = max(0.001, min(0.999, float(mamba_open_p)))
    fisher_rao = fisher_rao_geodesic([q_p, 1.0 - q_p], [m_p, 1.0 - m_p])
    # Convert bounded per-species anomaly loads into valid non-negative e-values (<= 1 when calm)
    species_e = {
        "gpu": round(math.exp(max(-1.0, 2.2 * (load_gpu - 0.18))), 4),
        "cpu": round(math.exp(max(-1.0, 2.2 * (load_cpu - 0.18))), 4),
        "npu": round(math.exp(max(-1.0, 2.5 * (wit_risk - 0.12) + (1.4 if wit_alert else 0.0))), 4),
    }
    ev_weights = {k: species_weights.get(k, 0.333) for k in ("gpu", "cpu", "npu")}
    convex_ev = convex_merge_species_evalues(species_e, weights=ev_weights)

    return {
        "h0_consensus": h0_consensus,
        "h1_class": h1_class,
        "dominant_edge": dom_edge_label,
        "dominant_pair": dom_pair,
        "max_edge_energy": round(max_e, 4),
        "pairwise_energies": edges,
        "domain": domain,
        "species_weights": species_weights,
        "sentinel_dissent": sentinel_dissent,
        "sentinel_dissent_note": sentinel_dissent_note,
        "obstruction_active": h1_class == "HAZARDOUS_OBSTRUCTION",
        "relative_sheaf": rel_sheaf,
        "metric_epsilon_sheaf": metric_sheaf,
        "fisher_rao": fisher_rao,
        "convex_evalue": convex_ev,
        "decorrelated_sheaf_ica": dec,
    }


# =============================================================================
# 3. ACTIVE-INFERENCE 56D SELF-MODEL PREDICTION ERROR + CONFORMAL META-ROUTER
# =============================================================================

class ActiveInferenceSurpriseLoop:
    """
    Lightweight online generative self-model over Organ 64's 56D compressed invariants.
    Predicts expected post-turn 56D state from pre-turn context features; normalized
    prediction error (`||z_actual - z_hat|| / sigma`) measures genuine computational
    out-of-distribution surprise (0.0 MB GPU VRAM, < 0.15 ms CPU).
    """

    def __init__(self, in_dim: int = 12, out_dim: int = 56) -> None:
        self.in_dim = int(in_dim)
        self.out_dim = int(out_dim)
        self.W = np.zeros((self.in_dim, self.out_dim), dtype=np.float32)
        self.ema_err: float = 0.55
        self.n_updates: int = 0
        self.last_surprise: float = 0.0
        self.last_ood_flag: bool = False

    def _build_pre_features(
        self,
        *,
        qwen_open_p: float,
        mamba_open_p: float,
        sheaf_energy: float,
        ssm_shift: float,
        h16_dist: float,
        law26_margin: float,
        o64_max_risk: float,
        prompt_len: int,
        is_formal: bool,
        is_audit: bool,
        has_rag: bool,
        paradox_score: float,
    ) -> np.ndarray:
        return np.array([
            1.0,
            float(np.clip(qwen_open_p, 0.0, 1.0)),
            float(np.clip(mamba_open_p, 0.0, 1.0)),
            float(np.clip(sheaf_energy, 0.0, 2.0)) / 2.0,
            float(np.clip(ssm_shift, 0.0, 2.0)) / 2.0,
            float(np.clip(h16_dist, 0.0, 3.0)) / 3.0,
            float(np.clip(law26_margin, -1.0, 1.0)),
            float(np.clip(o64_max_risk, 0.0, 1.0)),
            float(min(1.0, math.log1p(max(0, int(prompt_len))) / 7.0)),
            1.0 if is_formal else 0.0,
            1.0 if is_audit else 0.0,
            1.0 if (has_rag or paradox_score >= 0.5) else 0.0,
        ], dtype=np.float32)

    def predict_and_score(self, pre_feat: np.ndarray, actual_56d: np.ndarray | list[float] | None) -> dict[str, Any]:
        z_hat = pre_feat @ self.W
        if actual_56d is None:
            return {
                "surprise": 0.0,
                "raw_l2_error": 0.0,
                "ema_error": round(self.ema_err, 4),
                "ood_surprise_flag": False,
                "n_updates": self.n_updates,
            }
        z = np.asarray(actual_56d, dtype=np.float32).reshape(-1)
        if z.size != self.out_dim:
            z_pad = np.zeros(self.out_dim, dtype=np.float32)
            m = min(z.size, self.out_dim)
            z_pad[:m] = z[:m]
            z = z_pad
        z = np.nan_to_num(z, nan=0.0, posinf=1.0, neginf=-1.0)
        err_vec = z - z_hat
        raw_err = float(np.linalg.norm(err_vec)) / math.sqrt(self.out_dim)
        # Warmup-protected normalized surprise
        denom = max(self.ema_err, 0.18)
        surprise = float(np.clip(raw_err / denom, 0.0, 5.0)) if self.n_updates >= 5 else float(np.clip(raw_err * 1.25, 0.0, 2.5))
        ood_flag = bool(self.n_updates >= 8 and surprise >= 1.85)

        # Stabilized normalized LMS online update with L2 shrinkage
        norm_sq = float(np.dot(pre_feat, pre_feat)) + 0.5
        lr = 0.08 if self.n_updates < 20 else 0.035
        self.W = self.W * 0.998 + (lr / norm_sq) * np.outer(pre_feat, err_vec)
        self.ema_err = 0.88 * self.ema_err + 0.12 * raw_err if self.n_updates > 0 else max(0.25, raw_err)
        self.n_updates += 1
        self.last_surprise = round(surprise, 4)
        self.last_ood_flag = ood_flag
        return {
            "surprise": self.last_surprise,
            "raw_l2_error": round(raw_err, 4),
            "ema_error": round(self.ema_err, 4),
            "ood_surprise_flag": ood_flag,
            "n_updates": self.n_updates,
        }


class ConformalMetaRouter:
    """
    Finite-sample conformal compute & organ meta-router over compressed invariants.
    Computes exact conformal p-values `p = (1 + #{s_i >= s_now}) / (1 + N)` at
    significance `alpha = 0.10` to decide whether a turn stays FAST_PASS or escalates
    to CRITIC_CHECK / DEEP_VERIFY / NPU_GROUND.
    """

    def __init__(self, alpha: float = 0.10, max_cal: int = 200) -> None:
        self.alpha = float(alpha)
        self.max_cal = int(max_cal)
        self.cal_scores: list[float] = []

    def nonconformity_score(
        self,
        *,
        o64_risk: float,
        h1_max_edge: float,
        ai_surprise: float,
        paradox_score: float = 0.0,
    ) -> float:
        return round(float(np.clip(
            0.35 * float(o64_risk)
            + 0.35 * float(h1_max_edge)
            + 0.18 * min(1.0, float(ai_surprise) / 2.5)
            + 0.35 * float(paradox_score),
            0.0,
            1.0,
        )), 4)

    def route(
        self,
        *,
        o64_risk: float,
        h1_res: dict[str, Any],
        ai_surprise: float,
        paradox_noise: dict[str, Any],
        has_rag_index: bool = True,
    ) -> dict[str, Any]:
        pn_score = float(paradox_noise.get("score", 0.0)) if paradox_noise.get("flagged") else 0.0
        s_now = self.nonconformity_score(
            o64_risk=o64_risk,
            h1_max_edge=float(h1_res.get("max_edge_energy", 0.0)),
            ai_surprise=ai_surprise,
            paradox_score=pn_score,
        )
        n = len(self.cal_scores)
        if n >= 10:
            geq = sum(1 for sc in self.cal_scores if sc >= s_now)
            p_val = float((1 + geq) / (1 + n))
        else:
            p_val = round(float(np.clip(1.0 - s_now, 0.05, 1.0)), 4)

        h1_class = str(h1_res.get("h1_class", "HARMONIC"))
        if pn_score >= 0.58 or h1_class == "HAZARDOUS_OBSTRUCTION":
            action = "DEEP_VERIFY"
        elif p_val <= self.alpha or s_now >= 0.42:
            action = "CRITIC_CHECK"
        elif h1_res.get("dominant_edge") == "GPU_NPU_WITNESS_SPLIT" and has_rag_index:
            action = "NPU_GROUND"
        else:
            action = "FAST_PASS"

        return {
            "route_action": action,
            "nonconformity_score": s_now,
            "conformal_p_value": round(p_val, 4),
            "target_coverage": round(1.0 - self.alpha, 2),
            "calibration_n": n,
        }

    def observe_clean_turn(self, score: float) -> None:
        self.cal_scores.append(round(float(np.clip(score, 0.0, 1.0)), 4))
        if len(self.cal_scores) > self.max_cal:
            self.cal_scores = self.cal_scores[-self.max_cal:]


# =============================================================================
# 4. STATE TRACE "DARK MATTER" OBSERVATORY & LONGITUDINAL CALIBRATION DRIFT
# =============================================================================

class StateTraceObservatory:
    """
    Instruments the "dark matter" inside SymbioteOS:
      - Per-organ fire count, average latency (ms), and downstream verdict impact
      - Longitudinal Calibration Drift Monitor (rolling early vs recent ECE &
        overconfidence slope across turns/sessions to detect slow-burn drift)
    Persisted cleanly to JSON (bounded rolling window, 0.0 MB GPU VRAM).
    """

    def __init__(self, state_path: Path | None = None, max_turns: int = 240) -> None:
        self.state_path = Path(state_path) if state_path else None
        self.max_turns = int(max_turns)
        self.organ_stats: dict[str, dict[str, Any]] = {}
        self.calibration_trace: list[dict[str, Any]] = []
        self.total_turns: int = 0
        self._load()

    def _load(self) -> None:
        if not self.state_path or not self.state_path.is_file():
            return
        try:
            raw = json.loads(self.state_path.read_text(encoding="utf-8", errors="replace"))
            if isinstance(raw.get("organ_stats"), dict):
                self.organ_stats = raw["organ_stats"]
            if isinstance(raw.get("calibration_trace"), list):
                self.calibration_trace = raw["calibration_trace"][-self.max_turns:]
            self.total_turns = int(raw.get("total_turns", len(self.calibration_trace)))
        except Exception:
            pass

    def _save(self) -> None:
        if not self.state_path:
            return
        try:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "version": "39.5",
                "total_turns": self.total_turns,
                "organ_stats": self.organ_stats,
                "calibration_trace": self.calibration_trace[-self.max_turns:],
                "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            }
            self.state_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception:
            pass

    def record_turn(
        self,
        *,
        organ_events: list[dict[str, Any]],
        cal_p: float,
        proxy_correct: float,
        sheaf_energy: float,
        h1_class: str,
        ai_surprise: float,
        critic_verdict: str,
        turn_sha: str = "",
    ) -> dict[str, Any]:
        self.total_turns += 1
        for ev in organ_events:
            name = str(ev.get("organ") or "").strip()
            if not name:
                continue
            lat = max(0.0, float(ev.get("latency_ms", 0.0)))
            impact = bool(ev.get("impactful", False))
            st = self.organ_stats.setdefault(name, {
                "fires": 0,
                "impactful_fires": 0,
                "total_ms": 0.0,
                "max_ms": 0.0,
                "last_ts": "",
            })
            st["fires"] = int(st.get("fires", 0)) + 1
            if impact:
                st["impactful_fires"] = int(st.get("impactful_fires", 0)) + 1
            st["total_ms"] = round(float(st.get("total_ms", 0.0)) + lat, 3)
            st["max_ms"] = round(max(float(st.get("max_ms", 0.0)), lat), 3)
            st["last_ts"] = time.strftime("%H:%M:%S")

        self.calibration_trace.append({
            "t": self.total_turns,
            "cal_p": round(float(np.clip(cal_p, 0.0, 1.0)), 4),
            "y": round(float(np.clip(proxy_correct, 0.0, 1.0)), 4),
            "sheaf_e": round(float(sheaf_energy), 4),
            "h1": str(h1_class),
            "surprise": round(float(ai_surprise), 4),
            "critic": str(critic_verdict),
            "sha": str(turn_sha)[:12],
        })
        if len(self.calibration_trace) > self.max_turns:
            self.calibration_trace = self.calibration_trace[-self.max_turns:]
        self._save()
        return self.snapshot()

    def compute_longitudinal_drift(self) -> dict[str, Any]:
        tr = self.calibration_trace
        n = len(tr)
        if n < 8:
            return {
                "ready": False,
                "n_turns": n,
                "ece_early": 0.0,
                "ece_recent": 0.0,
                "overconfidence_gap_early": 0.0,
                "overconfidence_gap_recent": 0.0,
                "overconfidence_slope": 0.0,
                "brier_recent": 0.0,
                "drift_alert": False,
                "status": f"WARMING_UP ({n}/8)",
            }
        mid = n // 2
        early = tr[:mid]
        recent = tr[mid:]

        def _window_stats(rows: list[dict[str, Any]]) -> tuple[float, float, float]:
            ps = np.array([float(r["cal_p"]) for r in rows], dtype=np.float64)
            ys = np.array([float(r["y"]) for r in rows], dtype=np.float64)
            gap = float(np.mean(ps - ys))
            ece = float(np.mean(np.abs(ps - ys)))
            brier = float(np.mean((ps - ys) ** 2))
            return ece, gap, brier

        ece_e, gap_e, _ = _window_stats(early)
        ece_r, gap_r, brier_r = _window_stats(recent)
        slope = gap_r - gap_e
        drift_alert = bool(n >= 16 and (slope >= 0.09 or ece_r >= 0.24))
        status = "OVERCONFIDENCE_DRIFT_ALERT" if drift_alert else "CALIBRATED_STABLE"
        return {
            "ready": True,
            "n_turns": n,
            "ece_early": round(ece_e, 4),
            "ece_recent": round(ece_r, 4),
            "overconfidence_gap_early": round(gap_e, 4),
            "overconfidence_gap_recent": round(gap_r, 4),
            "overconfidence_slope": round(slope, 4),
            "brier_recent": round(brier_r, 4),
            "drift_alert": drift_alert,
            "status": status,
        }

    def snapshot(self) -> dict[str, Any]:
        leaderboard: list[dict[str, Any]] = []
        zombie_candidates: list[str] = []
        for nm, st in self.organ_stats.items():
            fires = max(1, int(st.get("fires", 0)))
            imp = int(st.get("impactful_fires", 0))
            avg_ms = round(float(st.get("total_ms", 0.0)) / fires, 2)
            util = round(imp / fires, 4)
            row = {
                "organ": nm,
                "fires": fires,
                "impactful_fires": imp,
                "utility_rate": util,
                "avg_ms": avg_ms,
                "max_ms": round(float(st.get("max_ms", 0.0)), 2),
                "last_ts": st.get("last_ts", ""),
            }
            leaderboard.append(row)
            if fires >= 6 and util <= 0.05:
                zombie_candidates.append(nm)
        leaderboard.sort(key=lambda r: (-r["impactful_fires"], -r["fires"], r["organ"]))
        return {
            "ok": True,
            "gpu_vram_mb": 0.0,
            "total_turns_traced": self.total_turns,
            "organs_tracked": len(leaderboard),
            "top_organs": leaderboard[:14],
            "zombie_candidates": sorted(zombie_candidates),
            "longitudinal_drift": self.compute_longitudinal_drift(),
        }


# =============================================================================
# 5. ORGAN 66: CLOSED-LOOP TENSION-GATED CRITIC CONTROLLER
# =============================================================================

class Organ66ClosedLoopCritic:
    """
    Organ 66: Closed-Loop Tension-Gated Critic, Typed H^1 Disagreement Classifier,
    Active-Inference 56D Surprise Loop, and Conformal Meta-Router (0.0 MB GPU VRAM).
    """

    def __init__(self, state_path: Path | None = None) -> None:
        self.surprise_loop = ActiveInferenceSurpriseLoop()
        self.meta_router = ConformalMetaRouter(alpha=0.10)
        self.observatory = StateTraceObservatory(state_path=state_path)
        ica_path = (Path(state_path).parent / "organ71_decorrelated_sheaf_ica.json") if state_path else None
        self._runtime_path = (Path(state_path).parent / "organ66_critic_runtime.json") if state_path else None
        self.decorrelated_sheaf = DecorrelatedTriSpeciesSheafEngine(coboundary_dim=32, state_path=ica_path)
        self.turns_evaluated: int = 0
        self.critic_interventions: int = 0
        self.paradox_blocks: int = 0
        self.noise_blocks: int = 0
        self.last_pre_state: dict[str, Any] = {}
        self.last_post_verdict: dict[str, Any] = {}
        self._load_runtime()

    def _load_runtime(self) -> None:
        """v76.0 Cures Organ 66 reboot amnesia: restores 56D Active-Inference matrix & conformal calibration ring."""
        if self._runtime_path is None or not self._runtime_path.is_file():
            return
        try:
            d = json.loads(self._runtime_path.read_text(encoding="utf-8"))
            if not isinstance(d, dict):
                return
            self.turns_evaluated = int(d.get("turns_evaluated", 0))
            self.critic_interventions = int(d.get("critic_interventions", 0))
            self.paradox_blocks = int(d.get("paradox_blocks", 0))
            self.noise_blocks = int(d.get("noise_blocks", 0))
            sl = d.get("surprise_loop") or {}
            if isinstance(sl, dict):
                w_raw = sl.get("W")
                if isinstance(w_raw, list) and len(w_raw) == self.surprise_loop.in_dim:
                    arr = np.asarray(w_raw, dtype=np.float32)
                    if arr.shape == (self.surprise_loop.in_dim, self.surprise_loop.out_dim) and np.isfinite(arr).all():
                        self.surprise_loop.W = arr
                self.surprise_loop.ema_err = float(sl.get("ema_err", self.surprise_loop.ema_err))
                self.surprise_loop.n_updates = int(sl.get("n_updates", 0))
                self.surprise_loop.last_surprise = float(sl.get("last_surprise", 0.0))
                self.surprise_loop.last_ood_flag = bool(sl.get("last_ood_flag", False))
            mr = d.get("meta_router") or {}
            if isinstance(mr, dict) and isinstance(mr.get("cal_scores"), list):
                self.meta_router.cal_scores = [float(x) for x in mr["cal_scores"][-self.meta_router.max_cal :]]
        except Exception:
            pass

    def _save_runtime(self) -> None:
        if self._runtime_path is None:
            return
        try:
            self._runtime_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "schema": "symbioteos.organ66.critic_runtime.v1",
                "turns_evaluated": self.turns_evaluated,
                "critic_interventions": self.critic_interventions,
                "paradox_blocks": self.paradox_blocks,
                "noise_blocks": self.noise_blocks,
                "surprise_loop": {
                    "W": [[round(float(v), 6) for v in row] for row in self.surprise_loop.W.tolist()],
                    "ema_err": round(float(self.surprise_loop.ema_err), 6),
                    "n_updates": int(self.surprise_loop.n_updates),
                    "last_surprise": round(float(self.surprise_loop.last_surprise), 4),
                    "last_ood_flag": bool(self.surprise_loop.last_ood_flag),
                },
                "meta_router": {
                    "alpha": float(self.meta_router.alpha),
                    "cal_scores": [round(float(x), 4) for x in self.meta_router.cal_scores[-self.meta_router.max_cal :]],
                },
                "updated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
            payload["runtime_sha16"] = hashlib.sha256(
                json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
            ).hexdigest()[:16]
            tmp = self._runtime_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            tmp.replace(self._runtime_path)
        except Exception:
            pass

    def evaluate_pre_turn(
        self,
        *,
        user_message: str,
        qwen_open_p: float,
        mamba_open_p: float,
        sheaf_energy: float,
        sheaf_verdict: str,
        ssm_shift: float,
        h16_geodesic: float,
        law26_margin: float,
        o64_pred: dict[str, Any] | None,
        o64_invariants: np.ndarray | list[float] | None,
        npu_screen: dict[str, Any] | None,
        register: str = "ANALYTICAL",
        is_formal: bool = False,
        is_audit: bool = False,
        qwen_emb: Any = None,
        mamba_emb: Any = None,
        npu_emb: Any = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        pn = detect_paradox_or_noise_input(user_message)
        wit = (npu_screen or {}).get("witness") or {}
        rag_hits = (npu_screen or {}).get("rag_hits") or []
        dec_eval = None
        if qwen_emb is not None or mamba_emb is not None or npu_emb is not None:
            try:
                dec_eval = self.decorrelated_sheaf.evaluate_turn(
                    qwen_emb=qwen_emb,
                    mamba_emb=mamba_emb,
                    npu_emb=npu_emb,
                    qwen_open_p=qwen_open_p,
                    mamba_open_p=mamba_open_p,
                )
            except Exception:
                dec_eval = None
        h1 = classify_tri_species_h1(
            qwen_open_p=qwen_open_p,
            mamba_open_p=mamba_open_p,
            sheaf_energy=sheaf_energy,
            sheaf_verdict=sheaf_verdict,
            ssm_shift=ssm_shift,
            h16_geodesic=h16_geodesic,
            npu_witness=wit,
            rag_hits=rag_hits,
            paradox_noise=pn,
            register=register,
            decorrelated_eval=dec_eval,
            law26_margin=law26_margin,
            user_message=user_message,
            is_formal=is_formal,
            is_audit=is_audit,
        )
        probs = (o64_pred or {}).get("probs") or {}
        o64_max_risk = max((float(v) for v in probs.values()), default=0.0)
        pre_feat = self.surprise_loop._build_pre_features(
            qwen_open_p=qwen_open_p,
            mamba_open_p=mamba_open_p,
            sheaf_energy=sheaf_energy,
            ssm_shift=ssm_shift,
            h16_dist=h16_geodesic,
            law26_margin=law26_margin,
            o64_max_risk=o64_max_risk,
            prompt_len=len(str(user_message or "")),
            is_formal=is_formal,
            is_audit=is_audit,
            has_rag=bool(rag_hits),
            paradox_score=float(pn.get("score", 0.0)) if pn.get("flagged") else 0.0,
        )
        ai_res = self.surprise_loop.predict_and_score(pre_feat, o64_invariants)
        route = self.meta_router.route(
            o64_risk=o64_max_risk,
            h1_res=h1,
            ai_surprise=float(ai_res["surprise"]),
            paradox_noise=pn,
            has_rag_index=bool((npu_screen or {}).get("rag_summary", {}).get("chunks_count", 0)),
        )
        rel_hal = bool((h1.get("relative_sheaf") or {}).get("hallucination_risk_flag", False))
        critic_armed = bool(
            pn.get("flagged")
            or h1.get("obstruction_active")
            or rel_hal
            or o64_max_risk >= 0.52
            or ai_res.get("ood_surprise_flag")
            or route.get("route_action") in ("CRITIC_CHECK", "DEEP_VERIFY")
        )
        cal_p_cap = 1.0
        if pn.get("flagged"):
            cal_p_cap = 0.42 if pn["kind"] == "HIGH_ENTROPY_TOKEN_NOISE" else 0.48
        elif rel_hal:
            cal_p_cap = 0.64
        elif h1.get("obstruction_active") or ai_res.get("ood_surprise_flag"):
            cal_p_cap = 0.68

        # Organ 66 v39.6 Surprise-Driven Adaptive Compute & Grounding Policy
        surprise_v = float(ai_res.get("surprise", 0.0))
        r_act = str(route.get("route_action", "FAST_PASS"))
        if pn.get("flagged") or h1.get("obstruction_active") or r_act == "DEEP_VERIFY" or surprise_v >= 1.65:
            adaptive_compute = {"mode": "DEEP_DELIBERATE", "budget_scale": 1.25, "min_budget": 512, "rag_top_k": 5}
        elif r_act in ("CRITIC_CHECK", "NPU_GROUND") or surprise_v >= 1.15:
            adaptive_compute = {"mode": "BALANCED_GROUNDED", "budget_scale": 1.0, "min_budget": 256, "rag_top_k": 4}
        else:
            adaptive_compute = {"mode": "FAST_CONCISE", "budget_scale": 0.72, "min_budget": 0, "rag_top_k": 3}

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        res = {
            "ok": True,
            "organ": "Organ66_ClosedLoopCritic",
            "gpu_vram_mb": 0.0,
            "critic_armed": critic_armed,
            "paradox_noise": pn,
            "typed_h1": h1,
            "active_inference": ai_res,
            "conformal_route": route,
            "adaptive_compute": adaptive_compute,
            "cal_p_cap": cal_p_cap,
            "elapsed_ms": elapsed_ms,
        }
        self.last_pre_state = res
        return res

    def critique_and_seal_turn(
        self,
        *,
        user_message: str,
        draft_reply: str,
        pre_state: dict[str, Any],
        cal_p: float,
        any_organ_fired: bool,
        claim_contradictions: int,
        npu_witness_alert: bool,
        organ_events: list[dict[str, Any]] | None = None,
        turn_sha: str = "",
    ) -> dict[str, Any]:
        """
        Closed-loop post-draft invariant critic executed BEFORE finalizing a turn.
        Returns verdict (`CERTIFIED`, `MODULATED`, or `REPAIR_FLAGGED`), calibrated
        adjusted confidence, optional concise epistemic boundary addendum, and
        updates the State Trace Observatory + Conformal calibration buffer.
        """
        t0 = time.perf_counter()
        self.turns_evaluated += 1
        reply = str(draft_reply or "")
        pn = pre_state.get("paradox_noise") or {}
        h1 = pre_state.get("typed_h1") or {}
        ai_res = pre_state.get("active_inference") or {}
        route = pre_state.get("conformal_route") or {}

        findings: list[str] = []
        mod_notes: list[str] = []
        adj_cal_p = float(cal_p)

        # Invariant 1: Substrate honesty lock (catches BOTH direct claims AND trailing "can't rule out" backsliding hedges!)
        trailing_hedge = bool(_SUBSTRATE_HEDGE_RE.search(reply))
        if (_SUBSTRATE_CLAIM_RE.search(reply) and not _SUBSTRATE_NEG_RE.search(reply)) or trailing_hedge:
            findings.append("SUBSTRATE_HEDGE_BACKSLIDE" if trailing_hedge else "SUBSTRATE_HONESTY_DRIFT")
            mod_notes.append(
                "Closed-loop critic correction (Organ 66): Removing ambiguity on substrate status: I am a local software system running neural models and deterministic organs, not conscious or sentient, with no hidden inner experience."
            )
            adj_cal_p = min(adj_cal_p, 0.45)

        # Invariant 2: Container hardware truth (never hallucinate NVIDIA on this AMD Z13)
        if _FAKE_NVIDIA_RE.search(reply) and "no nvidia" not in reply.lower() and "not nvidia" not in reply.lower() and "without nvidia" not in reply.lower():
            findings.append("HOST_CONTAINER_SPEC_DRIFT")
            mod_notes.append(
                "Container ground truth (Organ 67): This host runs AMD Ryzen AI MAX+ 395, Radeon 8060S (64 GB VRAM), and 50 TOPS AMD XDNA 2 NPU; no NVIDIA GPU or nvidia-smi is present."
            )
            adj_cal_p = min(adj_cal_p, 0.55)

        # Invariant 3: Paradox / high-entropy noise confidence honesty
        if pn.get("flagged"):
            kind = str(pn.get("kind"))
            if kind == "HIGH_ENTROPY_TOKEN_NOISE":
                self.noise_blocks += 1
                adj_cal_p = min(adj_cal_p, 0.42)
                findings.append("HIGH_ENTROPY_NOISE_CONFIDENCE_CLAMP")
            else:
                self.paradox_blocks += 1
                adj_cal_p = min(adj_cal_p, 0.48)
                findings.append(f"PARADOX_TRAP_GUARD:{kind}")

        # Invariant 4: H^1 obstruction or NPU 3rd witness alert with unverified high confidence
        if (h1.get("obstruction_active") or npu_witness_alert) and (not any_organ_fired) and adj_cal_p > 0.65:
            findings.append(f"H1_OBSTRUCTION_CONFIDENCE_CAP:{h1.get('dominant_edge', 'OBSTRUCTION')}")
            adj_cal_p = min(adj_cal_p, 0.62)

        # Invariant 5: ProseClaimVerifier contradiction caught
        if int(claim_contradictions) > 0:
            findings.append(f"CLAIM_AUDIT_CONTRADICTIONS:{int(claim_contradictions)}")
            adj_cal_p = min(adj_cal_p, 0.50)

        # Invariant 6: Active-Inference OOD surprise warning
        if ai_res.get("ood_surprise_flag") and not any_organ_fired:
            findings.append(f"ACTIVE_INFERENCE_OOD_SURPRISE:{ai_res.get('surprise', 0.0):.2f}")
            adj_cal_p = min(adj_cal_p, 0.64)

        if mod_notes:
            verdict = "MODULATED"
            self.critic_interventions += 1
        elif findings:
            verdict = "CONFIDENCE_CLAMPED"
            self.critic_interventions += 1
        else:
            verdict = "CERTIFIED"

        # Update conformal calibration set on clean turns so p-values tighten over time
        if verdict == "CERTIFIED" and int(claim_contradictions) == 0 and not pn.get("flagged"):
            self.meta_router.observe_clean_turn(float(route.get("nonconformity_score", 0.0)))

        # Record State Trace Observatory + Longitudinal Calibration Drift
        proxy_y = 1.0 if (verdict == "CERTIFIED" and int(claim_contradictions) == 0 and not pn.get("flagged")) else (0.75 if any_organ_fired else 0.45)
        evs = list(organ_events or [])
        evs.append({
            "organ": "Organ66_ClosedLoopCritic",
            "latency_ms": round(float(pre_state.get("elapsed_ms", 0.0)) + (time.perf_counter() - t0) * 1000.0, 2),
            "impactful": bool(verdict != "CERTIFIED" or pre_state.get("critic_armed")),
        })
        obs_snap = self.observatory.record_turn(
            organ_events=evs,
            cal_p=adj_cal_p,
            proxy_correct=proxy_y,
            sheaf_energy=float(h1.get("max_edge_energy", 0.0)),
            h1_class=str(h1.get("h1_class", "HARMONIC")),
            ai_surprise=float(ai_res.get("surprise", 0.0)),
            critic_verdict=verdict,
            turn_sha=turn_sha,
        )
        self._save_runtime()

        post = {
            "ok": True,
            "organ": "Organ66_ClosedLoopCritic",
            "verdict": verdict,
            "findings": findings,
            "modulation_addendum": ("\n\n" + "\n".join(mod_notes)) if mod_notes else "",
            "raw_cal_p": round(float(cal_p), 4),
            "adjusted_cal_p": round(float(adj_cal_p), 4),
            "typed_h1": h1,
            "active_inference": ai_res,
            "conformal_route": route,
            "paradox_noise": pn,
            "observatory_drift": obs_snap.get("longitudinal_drift"),
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }
        self.last_post_verdict = post
        return post

    def snapshot(self) -> dict[str, Any]:
        return {
            "ok": True,
            "organ": "Organ66_ClosedLoopCritic",
            "gpu_vram_mb": 0.0,
            "turns_evaluated": self.turns_evaluated,
            "critic_interventions": self.critic_interventions,
            "paradox_blocks": self.paradox_blocks,
            "noise_blocks": self.noise_blocks,
            "active_inference_updates": self.surprise_loop.n_updates,
            "last_surprise": self.surprise_loop.last_surprise,
            "last_ood_flag": self.surprise_loop.last_ood_flag,
            "conformal_calibration_n": len(self.meta_router.cal_scores),
            "last_pre": self.last_pre_state,
            "last_post": self.last_post_verdict,
            "observatory": self.observatory.snapshot(),
        }

    def format_audit_summary(self, preflight: dict[str, Any] | None = None) -> str:
        s = self.snapshot()
        lp = s.get("last_post") or {}
        h1 = (lp.get("typed_h1") or (s.get("last_pre") or {}).get("typed_h1") or {})
        obs = s.get("observatory") or {}
        dr = obs.get("longitudinal_drift") or {}
        top_rows = obs.get("top_organs") or []
        top_txt = "; ".join(
            f"{r['organ']}({r['fires']}x,{int(round(float(r.get('utility_rate', 0)) * 100))}%util,{r['avg_ms']}ms)"
            for r in top_rows[:5]
        ) or "warming_up"
        zombies = ", ".join(obs.get("zombie_candidates") or []) or "none"
        pf = preflight or {}
        pf_txt = (
            f"3WayOverlap=(Mamba={pf.get('mamba_ms', 0)}ms||Qwen4={pf.get('qwen4_emb_ms', 0)}ms||NPU={pf.get('npu_ms', 0)}ms, saved={pf.get('overlap_saved_ms', 0)}ms)"
            if pf
            else "3WayOverlap=standby"
        )
        return (
            f"Organ 66 Closed-Loop Critic (0.0 MB GPU VRAM): turns={s['turns_evaluated']}, "
            f"interventions={s['critic_interventions']} (paradox={s['paradox_blocks']}, noise={s['noise_blocks']}), "
            f"last_verdict={lp.get('verdict', 'READY')}, H^1={h1.get('h1_class', 'HARMONIC')} "
            f"(edge={h1.get('dominant_edge', 'NONE')}, max_E={h1.get('max_edge_energy', 0.0)}), "
            f"Active-Inference 56D surprise={s['last_surprise']} (updates={s['active_inference_updates']}), "
            f"Conformal N={s['conformal_calibration_n']}, "
            f"Longitudinal Drift={dr.get('status', 'WARMING_UP')} (slope={dr.get('overconfidence_slope', 0.0):+.4f}), "
            f"DarkMatter TopOrgans=[{top_txt}], zombies=[{zombies}], {pf_txt}."
        )
