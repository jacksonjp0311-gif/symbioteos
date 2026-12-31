"""
SymbioteOS v103.0 Core Module: Salience-Gated L1/L2/L3 Fractal Consolidation
Governor & KV-Invariant (Q, O) Sleep Proposal Exporter
=============================================================================
Bridges Engine v9.0 3-Tier Fractal Memory (`L1 FP16 -> L2 phase_q2 -> L3
phase_e8`), `Organ 96` Intrinsic Salience & Whole-Symbol Bloom Spill, the
Z3-proven Dual-Needle Scalar Impossibility Band, and `Organ 56` Biological
Safe Sleep Consolidation (strictly proposal-only, zero weight writes).

Tier Allocation Physics (calibrated to Master Receipt #12 & Z3 Audit):
  - L1_WORKING_FP16      (16.000 bpe, alpha=1.0000, db=0.0):
      Most recent active frontier window (<= w_l1 tokens, default 512).
  - L2_PINNED_PHASE_Q2   ( 2.250 bpe, alpha=0.8850, eta=0.1299):
      High-salience session anchors: Z3 receipts, verified facts, UUIDs/SHAs,
      code definitions, operator flips, and moderate-margin spans at risk of
      the L3 E8 Dual-Needle Winner-Flip cliff (3.62x gentler bias than L3).
  - L3_EPISODIC_PHASE_E8 ( 1.125 bpe, alpha=0.6803, eta=0.4699):
      Deep episodic archive (narrative context, prose history, bulk logs).
  - SPILL_CANDIDATE      (0.000 bpe, WholeSymbolBloomSpill 128 B):
      Low-salience repetitive noise gated fail-closed through Organ 96 Bloom.

Strictly pure CPU (`0.0 MB` extra GPU VRAM). Zero silent mutation. Zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import time
from typing import Any, Sequence

from symbioteos.core.organ96_salience_spill_memory import (
    WholeSymbolBloomSpill,
    _effective_bpb,
)


SALIENCE_SLEEP_BUNDLE_SCHEMA = "symbioteos.salience_sleep_bundle.v1"

TIER_PHYSICS: dict[str, dict[str, float]] = {
    "L1_WORKING_FP16": {"bpe": 16.0, "alpha": 1.0, "eta": 0.0},
    "L2_PINNED_PHASE_Q2": {"bpe": 2.25, "alpha": 0.8850, "eta": 0.12994},
    "L3_EPISODIC_PHASE_E8": {"bpe": 1.125, "alpha": 0.6803, "eta": 0.46994},
    "SPILL_CANDIDATE": {"bpe": 0.0, "alpha": 0.0, "eta": 0.0},
}

_NEEDLE_PATTERNS = re.compile(
    r"(?:"
    r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b|"
    r"\b(?:sha256|sha16|sha)[:=]\s*[0-9a-f]{8,64}\b|"
    r"\b\d{1,3}(?:\.\d{1,3}){3}(?::\d{2,5})?\b|"
    r"\b(?:def|class|struct|fn|func|const|export)\s+[A-Za-z_][A-Za-z0-9_]*\b|"
    r"\b(?:PROVEN_UNSAT|EXACT_VERIFIED|PHPKT535|PHPKT001)\b"
    r")",
    re.IGNORECASE,
)

_POLARITY_FLIP_RE = re.compile(
    r"(?:>=|<=|!=|==|\b(?:ALLOW|DENY|REFUTED|VIOLATED|UNSAT|FALSE|TRUE)\b)",
    re.IGNORECASE,
)

_BOILERPLATE_RE = re.compile(
    r"^(?:ok|okay|thanks|thank you|got it|sounds good|hello|hi|hey|ping|heartbeat|status ok|noop|ack)[\s.!?,]*$",
    re.IGNORECASE,
)


def _est_tokens(text: str) -> int:
    s = str(text or "").strip()
    if not s:
        return 0
    return max(1, int(math.ceil(len(s) / 4.0)))


def _canonical_sha256(obj: dict[str, Any]) -> str:
    body = {k: v for k, v in obj.items() if k not in ("bundle_sha256", "bundle_sha16")}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    ).hexdigest()


class SalienceTierGovernor:
    """
    Deterministic pure-CPU 3-Tier Fractal Memory Retention Governor (`0.0 MB` VRAM).
    Scores spans via Organ 96 entropy/needle signals, Z3/verified anchors, and
    Dual-Needle Impossibility margin risk, then packs a proposal-only KV-Invariant
    `(Q, O)` LoRA Sleep Consolidation bundle for Organ 56.
    """

    def __init__(
        self,
        *,
        w_l1_tokens: int = 512,
        w_l2_tokens: int = 8192,
        sigma0_ref: float = 3.5,
        noise_tau_bpb: float = 5.5,
    ) -> None:
        self.w_l1_tokens = max(64, int(w_l1_tokens))
        self.w_l2_tokens = max(256, int(w_l2_tokens))
        self.sigma0_ref = max(0.5, float(sigma0_ref))
        self.noise_tau_bpb = float(noise_tau_bpb)
        self.classifications_total: int = 0
        self.last_bundle_sha16: str = ""

    def score_span(self, span: dict[str, Any], *, index: int = 0, total_spans: int = 1) -> dict[str, Any]:
        """Compute deterministic salience, dual-needle risk, and intrinsic byte entropy for one span."""
        text = str(span.get("text") or span.get("content") or "").strip()
        span_id = str(span.get("id") or f"span_{index}")
        tokens = int(span.get("tokens") or _est_tokens(text))
        raw_bytes = text.encode("utf-8")
        eff_bpb, zlib_bpb, h0_bpb = _effective_bpb(raw_bytes) if raw_bytes else (0.0, 0.0, 0.0)

        needles = _NEEDLE_PATTERNS.findall(text)
        flips = _POLARITY_FLIP_RE.findall(text)
        is_boilerplate = bool(_BOILERPLATE_RE.match(text)) or (len(text) < 24 and not needles and not flips)
        is_high_noise_wall = bool(eff_bpb >= self.noise_tau_bpb and len(raw_bytes) >= 96 and not needles)

        z3_verified = bool(span.get("z3_verified") or span.get("exact_verified") or "PROVEN_UNSAT" in text or "EXACT_VERIFIED" in text)
        human_corr = bool(span.get("human_correction"))
        ref_hits = max(0, int(span.get("reference_hits", 0)))
        age_tokens = max(0, int(span.get("age_tokens", max(0, (total_spans - 1 - index) * max(32, tokens)))))
        pinned_req = bool(span.get("pinned", False))

        # Dual-Needle Impossibility Band Risk (E8 forbidden band @ sigma0_ref):
        # Active code/IDs/variables sit in moderate-margin semantic territory (u in (0.639, 2.301))
        # where L3 E8 delta_b causes 58%-72.5% winner-flips against the FP16 frontier!
        e8_a = TIER_PHYSICS["L3_EPISODIC_PHASE_E8"]["alpha"]
        e8_lo = ((1.0 - math.sqrt(1.0 - e8_a)) / e8_a) * (self.sigma0_ref ** 2)
        e8_hi = ((1.0 + math.sqrt(1.0 - e8_a)) / e8_a) * (self.sigma0_ref ** 2)
        est_margin_s = span.get("est_logit_s")
        in_e8_impossibility = False
        if est_margin_s is not None:
            sv = float(est_margin_s)
            in_e8_impossibility = bool(e8_lo < sv < e8_hi)
        elif needles or flips or ref_hits >= 2:
            in_e8_impossibility = True

        # Salience score in [0.0, 1.0]
        score = 0.22
        if z3_verified:
            score += 0.36
        if human_corr:
            score += 0.34
        if pinned_req:
            score += 0.30
        if needles:
            score += min(0.28, 0.14 * len(needles))
        if flips:
            score += min(0.16, 0.08 * len(flips))
        if ref_hits > 0:
            score += min(0.20, 0.05 * math.log1p(ref_hits) * 2.0)
        if in_e8_impossibility:
            score += 0.12
        if is_boilerplate:
            score = min(score, 0.08)
        if is_high_noise_wall:
            score = min(score, 0.12)
        score = round(min(1.0, max(0.0, score)), 4)

        return {
            "id": span_id,
            "tokens": tokens,
            "age_tokens": age_tokens,
            "salience_score": score,
            "effective_bpb": round(eff_bpb, 3),
            "h0_bpb": round(h0_bpb, 3),
            "needle_hits": len(needles),
            "polarity_flips": len(flips),
            "z3_verified": z3_verified,
            "human_correction": human_corr,
            "reference_hits": ref_hits,
            "dual_needle_l2_shield_needed": in_e8_impossibility,
            "is_boilerplate": is_boilerplate,
            "is_high_noise_wall": is_high_noise_wall,
            "pinned": pinned_req,
            "preview": text[:160],
        }

    def classify_spans(
        self,
        spans: Sequence[dict[str, Any]],
        *,
        n_kv_layers: int = 10,
        n_kv_heads: int = 2,
        head_dim: int = 256,
        keqv_fused: bool = False,
    ) -> dict[str, Any]:
        """
        Deterministically partition conversation/document spans across
        `L1_WORKING_FP16`, `L2_PINNED_PHASE_Q2`, `L3_EPISODIC_PHASE_E8`, and
        `SPILL_CANDIDATE` (Organ 96 WholeSymbolBloomSpill).
        """
        t0 = time.perf_counter()
        self.classifications_total += 1
        n_sp = len(spans)
        scored = [self.score_span(dict(sp), index=i, total_spans=n_sp) for i, sp in enumerate(spans)]

        # 1. Assign most recent spans up to w_l1_tokens to L1_WORKING_FP16
        l1_used = 0
        l2_used = 0
        bloom = WholeSymbolBloomSpill(bloom_bytes=128, num_hashes=4)
        assignments: list[dict[str, Any]] = [None] * n_sp  # type: ignore[list-item]

        # Walk newest -> oldest for L1 active frontier
        remaining_indices: list[int] = []
        for idx in range(n_sp - 1, -1, -1):
            sc = scored[idx]
            tok = int(sc["tokens"])
            if (sc["age_tokens"] <= self.w_l1_tokens) and (l1_used + tok <= self.w_l1_tokens) and (not sc["is_high_noise_wall"]):
                l1_used += tok
                assignments[idx] = {**sc, "tier": "L1_WORKING_FP16", "tier_reason": "active_fp16_frontier"}
            else:
                remaining_indices.append(idx)

        # 2. Sort older spans by salience descending to fill L2_PINNED_PHASE_Q2 budget cleanly
        remaining_indices.sort(
            key=lambda i: (
                bool(scored[i]["pinned"]),
                bool(scored[i]["z3_verified"] or scored[i]["human_correction"]),
                bool(scored[i]["dual_needle_l2_shield_needed"]),
                float(scored[i]["salience_score"]),
                -int(scored[i]["age_tokens"]),
            ),
            reverse=True,
        )

        for idx in remaining_indices:
            sc = scored[idx]
            tok = int(sc["tokens"])
            if sc["is_boilerplate"] or (sc["is_high_noise_wall"] and sc["salience_score"] < 0.15):
                bloom.add_evicted(f"{sc['id']}:{sc['preview'][:48]}")
                assignments[idx] = {**sc, "tier": "SPILL_CANDIDATE", "tier_reason": "organ96_bloom_noise_spill"}
            elif (
                (sc["pinned"] or sc["z3_verified"] or sc["human_correction"] or sc["dual_needle_l2_shield_needed"] or sc["salience_score"] >= 0.45)
                and (l2_used + tok <= self.w_l2_tokens)
            ):
                l2_used += tok
                reason = "z3_or_human_anchor" if (sc["z3_verified"] or sc["human_correction"]) else "dual_needle_l2_q2_shield"
                assignments[idx] = {**sc, "tier": "L2_PINNED_PHASE_Q2", "tier_reason": reason}
            else:
                assignments[idx] = {**sc, "tier": "L3_EPISODIC_PHASE_E8", "tier_reason": "deep_episodic_e8_archive"}

        # Compute exact byte footprints vs FP16
        # Per-token KV elements across full-attention layers: (1 if K=V fused else 2) * n_kv_layers * n_kv_heads * head_dim
        kv_mult = 1 if keqv_fused else 2
        elems_per_tok = kv_mult * int(n_kv_layers) * int(n_kv_heads) * int(head_dim)
        tier_tokens: dict[str, int] = {k: 0 for k in TIER_PHYSICS}
        tier_counts: dict[str, int] = {k: 0 for k in TIER_PHYSICS}
        tier_bytes: dict[str, float] = {k: 0.0 for k in TIER_PHYSICS}

        for item in assignments:
            t = str(item["tier"])
            tok = int(item["tokens"])
            tier_tokens[t] += tok
            tier_counts[t] += 1
            tier_bytes[t] += (tok * elems_per_tok * TIER_PHYSICS[t]["bpe"]) / 8.0

        total_tokens = sum(tier_tokens.values())
        fp16_bytes = (total_tokens * elems_per_tok * 16.0) / 8.0
        fractal_bytes = sum(tier_bytes.values())
        cut_x = round(fp16_bytes / max(1.0, fractal_bytes), 3) if total_tokens > 0 else 1.0
        l3_to_l2_bias_ratio = round(
            TIER_PHYSICS["L3_EPISODIC_PHASE_E8"]["eta"] / TIER_PHYSICS["L2_PINNED_PHASE_Q2"]["eta"],
            3,
        )

        # Bloom fill fraction
        bits_set = sum(bin(b).count("1") for b in bloom._bits)
        bloom_sat = round(bits_set / float(bloom.num_bits), 4)

        return {
            "ok": True,
            "spans_total": n_sp,
            "tokens_total": total_tokens,
            "w_l1_tokens": self.w_l1_tokens,
            "w_l2_tokens": self.w_l2_tokens,
            "tier_counts": tier_counts,
            "tier_tokens": tier_tokens,
            "tier_kb": {k: round(v / 1024.0, 2) for k, v in tier_bytes.items()},
            "fp16_kb": round(fp16_bytes / 1024.0, 2),
            "fractal_kb": round(fractal_bytes / 1024.0, 2),
            "effective_compression_x": cut_x,
            "l3_to_l2_bias_ratio": l3_to_l2_bias_ratio,
            "bloom_spill": {
                "evicted_count": bloom.evicted_count,
                "saturation": bloom_sat,
                "bloom_bytes": bloom.bloom_bytes,
                "verdict": "CAPACITY_EXCEEDED" if bloom_sat >= bloom.saturation_threshold else "WITHIN_CAPACITY",
            },
            "assignments": assignments,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "gpu_vram_mb": 0.0,
        }

    def build_kv_invariant_sleep_proposal(
        self,
        classification: dict[str, Any],
        *,
        target_model: str = "PhaseQwen4-35B-A3B",
        max_items: int = 16,
    ) -> dict[str, Any]:
        """
        Build a SHA-256-sealed, strictly proposal-only `Organ 56` Sleep Consolidation
        bundle targeting ONLY KV-Invariant `(Q, O)` cortical projections (`forbid_k_v_mutation=True`)
        so offline consolidation never breaks `.phasepkt` shared-hippocampus coordinate invariance.
        """
        assigns = list(classification.get("assignments") or [])
        candidates = [
            a for a in assigns
            if a.get("tier") in ("L1_WORKING_FP16", "L2_PINNED_PHASE_Q2")
            and (a.get("z3_verified") or a.get("human_correction") or float(a.get("salience_score", 0.0)) >= 0.55)
        ]
        candidates.sort(key=lambda a: (bool(a.get("z3_verified")), bool(a.get("human_correction")), float(a.get("salience_score", 0.0))), reverse=True)
        selected = candidates[: max(1, int(max_items))]

        bundle: dict[str, Any] = {
            "schema": SALIENCE_SLEEP_BUNDLE_SCHEMA,
            "proposal_only": True,
            "human_approval_required": True,
            "target_model": str(target_model),
            "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "kv_invariance_policy": {
                "forbid_k_v_mutation": True,
                "target_modules": ["attn_q", "attn_output"],
                "forbid_modules": ["attn_k", "attn_v", "ssm_deltanet", "moe_experts"],
                "expected_kv_drift": 0.0,
                "max_rank": 4,
                "min_slot1_cos": 0.999,
            },
            "tier_summary": {
                "tier_counts": dict(classification.get("tier_counts") or {}),
                "tier_tokens": dict(classification.get("tier_tokens") or {}),
                "effective_compression_x": float(classification.get("effective_compression_x", 1.0)),
                "l3_to_l2_bias_ratio": float(classification.get("l3_to_l2_bias_ratio", 3.618)),
            },
            "consolidation_items": [
                {
                    "id": str(c.get("id")),
                    "tier": str(c.get("tier")),
                    "salience_score": float(c.get("salience_score", 0.0)),
                    "z3_verified": bool(c.get("z3_verified", False)),
                    "human_correction": bool(c.get("human_correction", False)),
                    "dual_needle_shielded": bool(c.get("dual_needle_l2_shield_needed", False)),
                    "preview": str(c.get("preview") or "")[:160],
                }
                for c in selected
            ],
            "items_count": len(selected),
            "gpu_vram_mb": 0.0,
        }
        sha = _canonical_sha256(bundle)
        bundle["bundle_sha256"] = sha
        bundle["bundle_sha16"] = sha[:16]
        self.last_bundle_sha16 = sha[:16]
        return bundle

    def status_snapshot(self) -> dict[str, Any]:
        return {
            "ok": True,
            "module": "SalienceTierGovernor",
            "w_l1_tokens": self.w_l1_tokens,
            "w_l2_tokens": self.w_l2_tokens,
            "sigma0_ref": self.sigma0_ref,
            "classifications_total": self.classifications_total,
            "last_bundle_sha16": self.last_bundle_sha16,
            "tier_physics": TIER_PHYSICS,
            "gpu_vram_mb": 0.0,
        }
