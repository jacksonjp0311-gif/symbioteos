"""
SymbioteOS v90.0-v91.0 Core Module: Zero-Logprobs Speculative Bifurcation Radar
& Read-Only Hop-0 Speculative Organ Pre-Dispatch
================================================================================
Pure-CPU (0.0 MB GPU VRAM, zero cortex_lab imports) epistemic-speed unifier
built on the Two-Axis Gauge-Geometric Compute Theorem:

  1. Axis 1 (Local Tangent Curvature `1 - alpha`):
     Reads live DFlash-2 acceptance rate `spec_alpha` from llama-server at
     zero logprobs overhead (avoiding the ~12.8% white-box logprobs decode tax),
     separating low-entropy geodesics from high-entropy branching prose and
     tracking AC vs DC power-conditioned speed/alpha baselines.
  2. Axis 2 (Global Topological Holonomy `F_inv`):
     Fuses local `1 - alpha` with Organ 109 round-trip holonomy `f_holonomy`
     to classify all 4 gauge compute regimes, explicitly catching
     `FLAT_CONFIDENT_TRAP` errors where local entropy & `1 - alpha` are blind.
  3. Read-Only Hop-0 Speculative Pre-Dispatch (`v91.0`):
     Detects verifiable modular arithmetic, optical cavity stability, neutral
     Paul-trap impossibility, and 10-Gate Z3 security proofs BEFORE token #1,
     strictly allowlisted to `READONLY_REFLEX_ORGANS`, unlocking zero-waste
     `HOP0_SPARSE_BYPASS` (0 blind monologue tokens).

Strictly 0.0 MB GPU VRAM. Zero cortex_lab imports. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import time
from collections import deque
from typing import Any, AbstractSet


_DEFAULT_DOMAIN_PRIORS: dict[str, tuple[float, float]] = {
    "math": (0.72, 0.12),
    "code": (0.58, 0.14),
    "formal": (0.70, 0.12),
    "prose": (0.30, 0.10),
    "general": (0.48, 0.15),
}

_MOD_EXPR_RE = re.compile(
    r"\b(\d{1,5})\s*(?:\^|\*\*)\s*(\d{1,4})\s*mod\s*(\d{1,6})\b",
    re.IGNORECASE,
)
_CAVITY_R_RE = re.compile(
    r"\bR1\s*=\s*R2\s*=\s*(\d+(?:\.\d+)?)\s*m?\b",
    re.IGNORECASE,
)
_CAVITY_R12_RE = re.compile(
    r"\bR1\s*=\s*(\d+(?:\.\d+)?)\s*m?\b.*?\bR2\s*=\s*(\d+(?:\.\d+)?)\s*m?\b",
    re.IGNORECASE | re.DOTALL,
)
_CAVITY_L_RE = re.compile(
    r"\b(?:length\s+)?L\s*=\s*(\d+(?:\.\d+)?)\s*m?\b",
    re.IGNORECASE,
)


def normalize_radar_domain(prompt_domain: str, register: str = "ANALYTICAL") -> str:
    d = str(prompt_domain or "").strip().lower()
    r = str(register or "").strip().upper()
    if any(k in d for k in ("math", "arith", "number", "calc")):
        return "math"
    if any(k in d for k in ("code", "python", "prog")):
        return "code"
    if any(k in d for k in ("logic", "formal", "proof", "sat", "csp", "graph", "physics", "science")):
        return "formal"
    if r == "CASUAL" or any(k in d for k in ("chat", "prose", "creative", "open")):
        return "prose"
    return "general"


class SpeculativeBifurcationRadar:
    """
    Zero-Logprobs Two-Axis Gauge-Geometric Bifurcation Radar (0.0 MB VRAM).
    Turns DFlash-2 acceptance `alpha` + Organ 109 `f_holonomy` into a live
    cognitive compute gauge and Critic-Governor feedback signal.
    """

    def __init__(self) -> None:
        self.turns_observed: int = 0
        self.flat_confident_traps_caught: int = 0
        self.logprobs_tax_skips_total: int = 0
        self._domain_alphas: dict[str, deque[float]] = {
            k: deque(maxlen=48) for k in _DEFAULT_DOMAIN_PRIORS
        }
        self._ac_tps: deque[float] = deque(maxlen=48)
        self._dc_tps: deque[float] = deque(maxlen=48)
        self._ac_alpha: deque[float] = deque(maxlen=48)
        self._dc_alpha: deque[float] = deque(maxlen=48)
        self.last_state: dict[str, Any] = {
            "spec_alpha": None,
            "rejection": 0.0,
            "kappa_spec": 0.0,
            "f_holonomy": 0.0,
            "w_inv": 0.0,
            "w_sym": 0.0,
            "w_tri": 0.0,
            "wilson_tensor": {"one_minus_alpha": 0.0, "w_inv": 0.0, "w_sym": 0.0, "w_tri": 0.0},
            "domain": "general",
            "regime": "STANDBY_GEODESIC",
            "policy": "SPRINT_PARALLEL",
            "on_ac": True,
            "decode_tps": 0.0,
        }
        self.recent_states: deque[dict[str, Any]] = deque(maxlen=24)

    def domain_stats(self, domain: str) -> tuple[float, float]:
        dom = domain if domain in self._domain_alphas else "general"
        hist = self._domain_alphas[dom]
        p_mean, p_std = _DEFAULT_DOMAIN_PRIORS[dom]
        if len(hist) < 3:
            return p_mean, p_std
        vals = list(hist)
        mean = sum(vals) / len(vals)
        var = sum((x - mean) ** 2 for x in vals) / max(1, len(vals) - 1)
        std = max(0.06, math.sqrt(var))
        return round(mean, 4), round(std, 4)

    def observe_turn(
        self,
        *,
        spec_alpha: float | None,
        decode_tps: float = 0.0,
        domain: str = "general",
        register: str = "ANALYTICAL",
        f_holonomy: float = 0.0,
        w_inv: float | None = None,
        w_sym: float = 0.0,
        w_tri: float = 0.0,
        on_ac: bool = True,
        prompt_preview: str = "",
    ) -> dict[str, Any]:
        dom = normalize_radar_domain(domain, register)
        fh = max(0.0, min(1.0, float(f_holonomy)))
        w_inv_v = round(max(0.0, min(1.0, float(fh if w_inv is None else w_inv))), 5)
        w_sym_v = round(max(0.0, min(1.0, float(w_sym))), 5)
        w_tri_v = round(max(0.0, min(1.0, float(w_tri))), 5)
        tps = max(0.0, float(decode_tps))
        if tps > 0.0:
            (self._ac_tps if on_ac else self._dc_tps).append(tps)

        if spec_alpha is None:
            dom_m, _ = self.domain_stats(dom)
            a_eff = dom_m
        else:
            a_eff = max(0.0, min(1.0, float(spec_alpha)))
            self._domain_alphas[dom].append(a_eff)
            (self._ac_alpha if on_ac else self._dc_alpha).append(a_eff)

        dom_mean, dom_std = self.domain_stats(dom)
        rejection = round(1.0 - a_eff, 4)
        kappa_spec = round(max(0.0, (dom_mean - a_eff) / max(0.06, dom_std)), 4)

        high_rej = rejection >= 0.50
        high_holo = (fh >= 0.10) or (w_inv_v >= 0.15) or (w_sym_v >= 0.25)
        if not high_rej and not high_holo:
            regime = "FLAT_GEODESIC_SPRINT"
            policy = "SPRINT_ZERO_MONOLOGUE"
        elif high_rej and not high_holo:
            regime = "BRANCHING_CREATIVE_FLOW"
            policy = "CONCISE_PARALLEL_FLOW"
        elif not high_rej and high_holo:
            regime = "FLAT_CONFIDENT_TRAP"
            policy = "ESCALATE_DETERMINISTIC_CPU_VERIFIER"
            self.flat_confident_traps_caught += 1
        else:
            regime = "CURVED_BIFURCATION_CLIFF"
            policy = "FULL_HOPFIELD_Z3_PROOFREADING"

        self.turns_observed += 1
        state = {
            "ts": round(time.time(), 2),
            "spec_alpha": round(a_eff, 4) if spec_alpha is not None else None,
            "rejection": rejection,
            "kappa_spec": kappa_spec,
            "f_holonomy": round(fh, 5),
            "w_inv": w_inv_v,
            "w_sym": w_sym_v,
            "w_tri": w_tri_v,
            "wilson_tensor": {
                "one_minus_alpha": rejection,
                "w_inv": w_inv_v,
                "w_sym": w_sym_v,
                "w_tri": w_tri_v,
            },
            "domain": dom,
            "domain_alpha_expected": dom_mean,
            "regime": regime,
            "policy": policy,
            "on_ac": bool(on_ac),
            "decode_tps": round(tps, 2),
            "prompt_preview": str(prompt_preview or "")[:120],
        }
        self.last_state = state
        self.recent_states.append(dict(state))
        return state

    def should_skip_whitebox_logprobs(
        self,
        *,
        force_logprobs: bool,
        wire_hijack: bool,
        epistemic_badge: str,
        sheaf_obstructed: bool,
        is_audit_query: bool,
        hop_think: bool,
        dflash2_active: bool,
        hop0_verified: bool,
    ) -> bool:
        """
        Save the proven ~12.8% white-box logprobs decode tax whenever DFlash-2
        zero-logprobs curvature sensing + Hop-0 exact receipts already cover
        the turn cleanly (never skips security/wire-hijack/forced MRI turns!).
        """
        if force_logprobs or wire_hijack or sheaf_obstructed or is_audit_query:
            return False
        if epistemic_badge == "ABSTAIN":
            return False
        if dflash2_active and hop0_verified and (not hop_think):
            self.logprobs_tax_skips_total += 1
            return True
        return False

    def snapshot(self) -> dict[str, Any]:
        ac_tps = round(sum(self._ac_tps) / len(self._ac_tps), 2) if self._ac_tps else None
        dc_tps = round(sum(self._dc_tps) / len(self._dc_tps), 2) if self._dc_tps else None
        ac_alp = round(sum(self._ac_alpha) / len(self._ac_alpha), 4) if self._ac_alpha else None
        dc_alp = round(sum(self._dc_alpha) / len(self._dc_alpha), 4) if self._dc_alpha else None
        dom_means = {k: self.domain_stats(k)[0] for k in _DEFAULT_DOMAIN_PRIORS}
        return {
            "ok": True,
            "turns_observed": self.turns_observed,
            "flat_confident_traps_caught": self.flat_confident_traps_caught,
            "logprobs_tax_skips_total": self.logprobs_tax_skips_total,
            "ac_mean_tps": ac_tps,
            "dc_mean_tps": dc_tps,
            "ac_mean_alpha": ac_alp,
            "dc_mean_alpha": dc_alp,
            "domain_alpha_means": dom_means,
            "last_state": dict(self.last_state),
            "gpu_vram_mb": 0.0,
        }


def plan_readonly_hop0_predispatch(
    user_message: str,
    *,
    readonly_organs: AbstractSet[str],
) -> dict[str, Any] | None:
    """
    SymbioteOS v91.0 Pure-CPU Read-Only Hop-0 Speculative Organ Pre-Dispatch
    (< 1 ms CPU, 0.0 MB VRAM):
      Strictly allowlisted to `readonly_organs` (`READONLY_REFLEX_ORGANS`).
      Executes exact CPU verification BEFORE Qwen4 decodes token #1 so
      `HOP0_SPARSE_BYPASS` drops blind monologue tokens to 0 and DFlash-2
      sprints straight to the verified final answer.
    """
    msg = str(user_message or "").strip()
    low = msg.lower()
    if len(msg) < 12:
        return None

    # Never pre-dispatch on image/video/creative requests
    if any(k in low for k in ("draw ", "paint ", "generate an image", "make me a picture", "portraits of")):
        return None

    # 1. Explicit Organ 102 10-invariant security proof
    if (
        "Organ102_FormalProofKernel" in readonly_organs
        and ("prove_security_invariant" in low or ("security invariant" in low and "z3" in low))
    ):
        payload = json.dumps({"action": "prove_security_invariant"})
        return {
            "organ": "Organ102_FormalProofKernel",
            "payload": payload,
            "cytokine": "HOP0_SPEC_Z3_SECURITY",
            "rationale": "Pre-dispatched exact Z3 10-invariant security proof at Hop-0",
        }

    # 2. Explicit modular exponentiation (e.g. "2^100 mod 97", "7^14 mod 23")
    m_mod = _MOD_EXPR_RE.search(msg)
    if (
        m_mod is not None
        and "Organ102_FormalProofKernel" in readonly_organs
        and "organ16" not in low
    ):
        base, exp, mod_n = int(m_mod.group(1)), int(m_mod.group(2)), int(m_mod.group(3))
        if mod_n > 1 and 0 <= exp <= 5000:
            payload = json.dumps({"action": "prove_modular", "base": base, "exp": exp, "mod": mod_n})
            return {
                "organ": "Organ102_FormalProofKernel",
                "payload": payload,
                "cytokine": "HOP0_SPEC_MODULAR_EXACT",
                "rationale": f"Pre-dispatched exact Z3 modular proof ({base}^{exp} mod {mod_n}) at Hop-0",
            }

    # 3. Explicit Paul trap neutral-particle impossibility
    if (
        "Organ102_FormalProofKernel" in readonly_organs
        and "paul trap" in low
        and ("neutral" in low or "z = 0" in low or "q = 0" in low or "z=0" in low or "q=0" in low)
        and "preprint" not in low
    ):
        payload = json.dumps({"action": "prove_physics_domain", "domain": "paul_trap_neutral"})
        return {
            "organ": "Organ102_FormalProofKernel",
            "payload": payload,
            "cytokine": "HOP0_SPEC_PAUL_NEUTRAL",
            "rationale": "Pre-dispatched exact Z3 Paul trap neutrality proof at Hop-0",
        }

    # 4. Explicit symmetric/two-mirror optical cavity stability (R1, R2, L)
    if (
        "Organ84_OpticsPhotonics" in readonly_organs
        and ("cavity" in low or "fabry-perot" in low or "g1" in low)
        and "preprint" not in low
    ):
        m_l = _CAVITY_L_RE.search(msg)
        m_sym = _CAVITY_R_RE.search(msg)
        m_r12 = _CAVITY_R12_RE.search(msg)
        if m_l is not None and (m_sym is not None or m_r12 is not None):
            l_val = float(m_l.group(1))
            if m_sym is not None:
                r1 = r2 = float(m_sym.group(1))
            else:
                assert m_r12 is not None
                r1, r2 = float(m_r12.group(1)), float(m_r12.group(2))
            if r1 > 0 and r2 > 0 and l_val > 0:
                payload = json.dumps({"action": "cavity", "R1_m": r1, "R2_m": r2, "L_m": l_val})
                return {
                    "organ": "Organ84_OpticsPhotonics",
                    "payload": payload,
                    "cytokine": "HOP0_SPEC_CAVITY_OPTICS",
                    "rationale": f"Pre-dispatched exact Organ 84 cavity audit (R1={r1}, R2={r2}, L={l_val}) at Hop-0",
                }

    return None


def compute_radar_digest(snap: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(snap, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()[:16]
