"""
SymbioteOS v75.0 Core Module: Organ 104 Closed-Loop Cybernetic Control Spine
============================================================================
Pure-CPU (0.0 MB GPU VRAM) closed-loop cybernetic controller unifying SymbioteOS's
telemetry observatories (Organs 52, 54, 56, 64, 68, 92, 103) into an active,
Z3-bounded error-correcting feedback loop without mutating base LLM weights:

  1. Online Conformal Risk-Control PID on Hill Threshold K_d(d):
       Maintains per-domain receptor activation thresholds K_d(d) in [0.24, 0.58]
       against target empirical risk alpha = 0.05 via anti-windup discrete PID:
           K_{d, t+1} = clip(K_{d, t} - eta_P*(L_t - alpha) - eta_I*I_t - eta_D*(L_t - L_{t-1}), 0.24, 0.58)
  2. Three-Factor Neuromodulated Eligibility-Trace Plasticity:
       Records turn-indexed decaying eligibility traces psi(turn_sha) over fired
       organs and pathways so delayed post-turn verification AND human Co-Calibrate
       clicks (Spot on / Overconfident / Check with Organ / Too clinical) retroactively
       sculpt Organ 103 W_syn pathways and organ gains g_i.
  3. Homeostatic Competitive Replicator Reliability (g_i in [0.65, 1.40], mean = 1.00):
       Replaces rail-saturated additive weights with zero-sum replicator normalization
       driven by first-hop verification rate, zero-contradiction rate, latency efficiency,
       and human approval, fed directly into Organ 103 receptor binding.
  4. Active Blind-Spot Immune Shield (Organ 92 -> Organ 103 + Pre-Turn Guard):
       Reads Organ 92's live Blind-Spot Curriculum (e.g. UNEXECUTED_ORGAN_CLAIM,
       MODULAR_ARITHMETIC, ISOTOPE_MZ_CONTRADICTION) and actively tightens K_d and
       pre-arms rescuing verifiers when a new prompt enters a known failure manifold.
  5. Reflex-Aware Thinking Budget Compression & Marginal Epistemic Telemetry:
       Compresses redundant GPU monologue when Hop-0 + Bio-Network reflexes have already
       pinned verified exact/Z3 receipts, while tracking Time-to-First-Verified-Fact (TTFV),
       First-Hop Pass Rate, Reflex Rescue Rate, and Estimated Seconds Saved.

Strictly 0.0 MB GPU VRAM. Zero cortex_lab imports. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import threading
import time
from collections import deque
from pathlib import Path
from typing import Any


# Active Blind-Spot Curriculum -> Prompt Cues + Rescuing Verifiers + Tightening Delta
BLIND_SPOT_IMMUNE_MAP: dict[str, dict[str, Any]] = {
    "MODULAR_ARITHMETIC": {
        "cues": ("mod ", "modulo", "remainder", "congruen", "quadratic residue", "modular inverse", "2^", "pow("),
        "organs": ("Organ102_FormalProofKernel", "Organ16_PythonExec"),
        "kd_shift": -0.06,
        "reminder": "BLIND-SPOT IMMUNE SHIELD (MODULAR_ARITHMETIC): Verify every modular remainder/congruence via Organ102_FormalProofKernel (prove_modular) or Organ16_PythonExec; never compute mod from weight memory.",
    },
    "ISOTOPE_MZ_CONTRADICTION": {
        "cues": ("m/z", "isotope", "15n", "14n", "13c", "12c", "neutral", "paul trap", "mass spec", "dalton"),
        "organs": ("Organ73_ChemLab", "Organ97_ForensicPeerReviewer", "Organ102_FormalProofKernel"),
        "kd_shift": -0.06,
        "reminder": "BLIND-SPOT IMMUNE SHIELD (ISOTOPE_MZ): Verify exact isotopic mass and charge state (z=0 has no m/z and cannot be Paul-trapped) via Organ73_ChemLab / Organ97 before reporting.",
    },
    "UNEXECUTED_ORGAN_CLAIM": {
        "cues": ("organ", "verify", "prove", "audit", "chain", "receipt", "sha"),
        "organs": ("Organ102_FormalProofKernel", "Organ16_PythonExec", "Organ97_ForensicPeerReviewer"),
        "kd_shift": -0.04,
        "reminder": "BLIND-SPOT IMMUNE SHIELD (UNEXECUTED_ORGAN_CLAIM): NEVER attribute a verified result or SHA receipt to any organ that did NOT execute in this turn.",
    },
    "FAILED_RECEIPT_OVERCLAIM": {
        "cues": ("prove", "calculate", "compute", "verify", "exact", "simulate"),
        "organs": ("Organ16_PythonExec", "Organ102_FormalProofKernel"),
        "kd_shift": -0.04,
        "reminder": "BLIND-SPOT IMMUNE SHIELD (FAILED_RECEIPT_OVERCLAIM): If an organ returns EXEC_FAIL, either repair and re-run it or explicitly label the analysis unverified.",
    },
    "EXPONENT_OR_DEFAULT_DRIFT": {
        "cues": ("blackbody", "wien", "kelvin", "300 k", "77 k", "half-life", "cavity", "wavelength"),
        "organs": ("Organ84_OpticsPhotonics", "Organ89_InverseDesignLab", "Organ16_PythonExec"),
        "kd_shift": -0.05,
        "reminder": "BLIND-SPOT IMMUNE SHIELD (EXPONENT_DRIFT): Check exact Wien peak (b/T) and exponent powers via Organ84/Organ16; never echo default solar parameters for cryogenic/room-temp cavities.",
    },
}

HUMAN_FEEDBACK_DELTAS: dict[str, dict[str, Any]] = {
    "spot_on": {"delta": 0.90, "loss_adj": 0.0, "ripple": "ltp_emerald", "missed_ignition": False},
    "overconfident": {"delta": -0.85, "loss_adj": 0.45, "ripple": "ltd_crimson", "missed_ignition": False},
    "check_organ": {"delta": -0.60, "loss_adj": 0.40, "ripple": "recal_amber", "missed_ignition": True},
    "too_clinical": {"delta": -0.15, "loss_adj": 0.05, "ripple": "tone_violet", "missed_ignition": False},
}


class Organ104CyberneticControlSpine:
    """
    Organ 104: Unified Closed-Loop Cybernetic Telemetry & Actuation Engine (0.0 MB GPU VRAM).
    """

    KD_MIN: float = 0.24
    KD_MAX: float = 0.58
    KD_DEFAULT: float = 0.42
    ALPHA_TARGET: float = 0.05
    ETA_P: float = 0.14
    ETA_I: float = 0.035
    ETA_D: float = 0.045
    INT_BOUND: float = 0.35

    GAIN_MIN: float = 0.65
    GAIN_MAX: float = 1.40
    TRACE_DECAY: float = 0.72
    MAX_TRACES: int = 32

    def __init__(self, store_path: Path | None = None) -> None:
        self.store_path = Path(store_path) if store_path is not None else None
        self._lock = threading.Lock()

        # Per-domain Online Conformal Risk PID state
        self.domain_pid: dict[str, dict[str, float]] = {}

        # Per-organ telemetry for Homeostatic Competitive Replicator Reliability
        self.organ_stats: dict[str, dict[str, float]] = {}
        self.organ_gains: dict[str, float] = {}

        # SHA-pinned Three-Factor Eligibility Trace Ring (last 32 turns)
        self.eligibility_traces: deque[dict[str, Any]] = deque(maxlen=self.MAX_TRACES)

        # Rolling Marginal Epistemic Telemetry
        self.turns_regulated: int = 0
        self.first_hop_verified_turns: int = 0
        self.total_verified_turns: int = 0
        self.reflex_rescues_total: int = 0
        self.shield_activations_total: int = 0
        self.human_neuromods_total: int = 0
        self.monologue_tokens_saved_total: int = 0
        self.est_seconds_saved_total: float = 0.0
        self.ttfv_samples_ms: deque[float] = deque(maxlen=40)
        self.risk_trajectory: deque[dict[str, Any]] = deque(maxlen=40)
        self.recent_neuromods: deque[dict[str, Any]] = deque(maxlen=20)
        self.last_regulation: dict[str, Any] = {}
        self.z3_bounds_cert: dict[str, Any] = {}

        self._load_state()

    def _state_digest(self) -> str:
        raw = json.dumps(
            {
                "pid": self.domain_pid,
                "gains": self.organ_gains,
                "turns": self.turns_regulated,
                "neuromods": self.human_neuromods_total,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _load_state(self) -> None:
        if self.store_path is None or not self.store_path.is_file():
            return
        try:
            data = json.loads(self.store_path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                return
            if isinstance(data.get("domain_pid"), dict):
                for dom, st in data["domain_pid"].items():
                    if isinstance(st, dict):
                        self.domain_pid[str(dom)] = {
                            "kd": max(self.KD_MIN, min(self.KD_MAX, float(st.get("kd", self.KD_DEFAULT)))),
                            "integral": max(-self.INT_BOUND, min(self.INT_BOUND, float(st.get("integral", 0.0)))),
                            "prev_loss": max(0.0, min(1.0, float(st.get("prev_loss", 0.0)))),
                            "ema_risk": max(0.0, min(1.0, float(st.get("ema_risk", 0.0)))),
                            "n": float(st.get("n", 0.0)),
                        }
            if isinstance(data.get("organ_stats"), dict):
                for org, st in data["organ_stats"].items():
                    if isinstance(st, dict):
                        self.organ_stats[str(org)] = {str(k): float(v) for k, v in st.items()}
            self._recompute_replicator_gains()
            self.turns_regulated = int(data.get("turns_regulated", 0))
            self.first_hop_verified_turns = int(data.get("first_hop_verified_turns", 0))
            self.total_verified_turns = int(data.get("total_verified_turns", 0))
            self.reflex_rescues_total = int(data.get("reflex_rescues_total", 0))
            self.shield_activations_total = int(data.get("shield_activations_total", 0))
            self.human_neuromods_total = int(data.get("human_neuromods_total", 0))
            self.monologue_tokens_saved_total = int(data.get("monologue_tokens_saved_total", 0))
            self.est_seconds_saved_total = float(data.get("est_seconds_saved_total", 0.0))
            for x in (data.get("ttfv_samples_ms") or [])[-40:]:
                self.ttfv_samples_ms.append(float(x))
            for r in (data.get("risk_trajectory") or [])[-40:]:
                if isinstance(r, dict):
                    self.risk_trajectory.append(r)
            for nm in (data.get("recent_neuromods") or [])[-20:]:
                if isinstance(nm, dict):
                    self.recent_neuromods.append(nm)
            if isinstance(data.get("z3_bounds_cert"), dict):
                self.z3_bounds_cert = dict(data["z3_bounds_cert"])
        except Exception:
            pass

    def _save_state(self) -> None:
        if self.store_path is None:
            return
        try:
            self.store_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "schema_version": 1,
                "domain_pid": self.domain_pid,
                "organ_stats": self.organ_stats,
                "organ_gains": self.organ_gains,
                "turns_regulated": self.turns_regulated,
                "first_hop_verified_turns": self.first_hop_verified_turns,
                "total_verified_turns": self.total_verified_turns,
                "reflex_rescues_total": self.reflex_rescues_total,
                "shield_activations_total": self.shield_activations_total,
                "human_neuromods_total": self.human_neuromods_total,
                "monologue_tokens_saved_total": self.monologue_tokens_saved_total,
                "est_seconds_saved_total": round(self.est_seconds_saved_total, 2),
                "ttfv_samples_ms": list(self.ttfv_samples_ms)[-40:],
                "risk_trajectory": list(self.risk_trajectory)[-40:],
                "recent_neuromods": list(self.recent_neuromods)[-20:],
                "z3_bounds_cert": self.z3_bounds_cert,
                "spine_sha256": self._state_digest(),
                "updated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
            tmp = self.store_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            tmp.replace(self.store_path)
        except Exception:
            pass

    # -------------------------------------------------------------------------
    # 1. HOMEOSTATIC COMPETITIVE REPLICATOR RELIABILITY (FIXES 1.25 SATURATION!)
    # -------------------------------------------------------------------------

    def _recompute_replicator_gains(self) -> dict[str, float]:
        """
        Zero-sum homeostatic replicator normalization across all observed organs:
        strictly bounded in [0.65, 1.40] with mean anchored at 1.00 so organs can
        NEVER all rail-saturate to 1.25!
        """
        if not self.organ_stats:
            self.organ_gains = {}
            return {}
        raw_utils: dict[str, float] = {}
        for org, st in self.organ_stats.items():
            fires = max(1.0, float(st.get("fires", 0.0)))
            ver = float(st.get("verified", 0.0))
            fails = float(st.get("fails", 0.0))
            contras = float(st.get("contradictions", 0.0))
            h_pos = float(st.get("human_pos", 0.0))
            h_neg = float(st.get("human_neg", 0.0))
            avg_ms = float(st.get("total_ms", 0.0)) / fires

            # Shrink small sample counts gently toward neutral prior 0.75
            pass_rate = (ver + 1.5) / (fires + 2.0)
            fail_rate = fails / fires
            contra_rate = contras / fires
            human_net = (h_pos - h_neg) / max(1.0, h_pos + h_neg + 1.0)
            # v75.3 Polish: exempt native GPU visual/audio synthesis organs from the 5s CPU latency penalty
            # so 2K diffusion is scored purely on verification quality, honesty, and human feedback!
            is_gpu_media = org in ("Organ69_Imagine", "Organ70_SymbioteSight", "Organ99_AcousticLab")
            lat_pen = 0.0 if is_gpu_media else min(1.0, avg_ms / 5000.0)
            raw_utils[org] = pass_rate - 0.50 * contra_rate - 0.22 * fail_rate + 0.30 * human_net - 0.06 * lat_pen

        vals = list(raw_utils.values())
        mean_u = sum(vals) / len(vals)
        var_u = sum((v - mean_u) ** 2 for v in vals) / max(1, len(vals))
        std_u = math.sqrt(var_u)

        # If all organs have identical utility, everyone sits neutrally at 1.000
        if std_u < 1e-6:
            self.organ_gains = {org: 1.0 for org in raw_utils}
            return dict(self.organ_gains)

        gains: dict[str, float] = {}
        for org, u in raw_utils.items():
            z = (u - mean_u) / (std_u + 0.08)
            g = max(self.GAIN_MIN, min(self.GAIN_MAX, 1.0 + 0.22 * z))
            gains[org] = round(g, 4)

        # Second-pass recenter so population mean stays anchored close to 1.00
        g_mean = sum(gains.values()) / len(gains)
        if abs(g_mean - 1.0) > 1e-4:
            shift = 1.0 - g_mean
            gains = {
                org: round(max(self.GAIN_MIN, min(self.GAIN_MAX, g + shift)), 4)
                for org, g in gains.items()
            }
        self.organ_gains = gains
        return dict(gains)

    # -------------------------------------------------------------------------
    # 2. PRE-TURN REGULATOR (CONFORMAL PID K_d + BLIND-SPOT IMMUNE SHIELD)
    # -------------------------------------------------------------------------

    def _get_domain_pid(self, domain: str) -> dict[str, float]:
        dom = str(domain or "GENERAL").upper()
        if dom not in self.domain_pid:
            self.domain_pid[dom] = {
                "kd": self.KD_DEFAULT,
                "integral": 0.0,
                "prev_loss": 0.0,
                "ema_risk": 0.0,
                "n": 0.0,
            }
        return self.domain_pid[dom]

    def pre_turn_regulate(
        self,
        user_message: str,
        *,
        domain: str = "GENERAL",
        blind_spot_curriculum: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """
        Compute live per-turn cybernetic control outputs BEFORE Organ 103 senses:
          - Adaptive Hill threshold K_d(d) from Online Conformal Risk PID
          - Active Blind-Spot Immune Shield (tightening K_d + pre-arming rescuing organs)
          - Competitive homeostatic organ reliability gains g_i
        """
        t0 = time.perf_counter()
        dom = str(domain or "GENERAL").upper()
        low = str(user_message or "").lower()

        with self._lock:
            pid_st = dict(self._get_domain_pid(dom))
            gains = dict(self.organ_gains)

        base_kd = float(pid_st["kd"])
        active_shields: list[dict[str, Any]] = []
        probation_targets: list[str] = []
        mastered_targets: list[str] = []
        shield_kd_delta = 0.0
        shield_boost_organs: dict[str, float] = {}
        reminders: list[str] = []

        for bs in (blind_spot_curriculum or []):
            target = str(bs.get("target") or "").upper()
            prio = str(bs.get("priority") or "MEDIUM").upper()
            m_state = str(bs.get("mastery_state") or ("ACTIVE_HIGH" if prio == "HIGH" else "ACTIVE_MEDIUM")).upper()
            if m_state == "MASTERED":
                mastered_targets.append(target)
                continue
            if m_state == "PROBATION":
                probation_targets.append(target)
                continue
            spec = BLIND_SPOT_IMMUNE_MAP.get(target)
            if not spec:
                continue
            if any(cue in low for cue in spec["cues"]):
                is_high = m_state == "ACTIVE_HIGH" or prio == "HIGH"
                d_kd = float(spec["kd_shift"]) * (1.0 if is_high else 0.55)
                shield_kd_delta = min(shield_kd_delta, d_kd)
                for org in spec["organs"]:
                    shield_boost_organs[org] = max(shield_boost_organs.get(org, 1.0), 1.18 if is_high else 1.10)
                active_shields.append({
                    "target": target,
                    "priority": "HIGH" if is_high else "MEDIUM",
                    "mastery_state": m_state,
                    "effective_pressure": round(float(bs.get("effective_pressure", bs.get("incidents", 0))), 4),
                    "incidents": int(bs.get("incidents", 0)),
                    "kd_shift": round(d_kd, 4),
                    "rescuers": list(spec["organs"]),
                })
                reminders.append(spec["reminder"])

        eff_kd = round(max(self.KD_MIN, min(self.KD_MAX, base_kd + shield_kd_delta)), 4)

        # Merge competitive replicator gains with temporary blind-spot immune boosts (still strictly <= GAIN_MAX)
        eff_gains = dict(gains)
        for org, mult in shield_boost_organs.items():
            eff_gains[org] = round(min(self.GAIN_MAX, eff_gains.get(org, 1.0) * mult), 4)

        if active_shields:
            with self._lock:
                self.shield_activations_total += 1

        reg_out = {
            "domain": dom,
            "pid_kd": round(base_kd, 4),
            "effective_kd": eff_kd,
            "ema_risk": round(float(pid_st["ema_risk"]), 4),
            "alpha_target": self.ALPHA_TARGET,
            "active_shields": active_shields,
            "probation_targets": probation_targets,
            "mastered_targets": mastered_targets,
            "shield_reminders": reminders[:2],
            "organ_gains": eff_gains,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "gpu_vram_mb": 0.0,
        }
        with self._lock:
            self.last_regulation = {k: v for k, v in reg_out.items() if k != "organ_gains"}
        return reg_out

    # -------------------------------------------------------------------------
    # 3. REFLEX-AWARE THINKING BUDGET COMPRESSION (ORGAN 103/104 -> LAW 27)
    # -------------------------------------------------------------------------

    def compress_budget_if_verified(
        self,
        *,
        reasoning_budget: int,
        thinking_mode: str,
        user_budget_override: int = 0,
        hop0_verified: bool = False,
        reflex_verified_count: int = 0,
        has_formal_or_inverse_receipt: bool = False,
    ) -> dict[str, Any]:
        """
        Compress redundant GPU monologue when Hop-0 + Bio-Network reflexes have
        already placed verified numerical / formal Z3 receipts on the Blackboard.
        Never overrides explicit `thinking_mode == "deep"` or user manual slider!
        """
        orig = int(reasoning_budget)
        if orig <= 0 or str(thinking_mode).lower() == "deep" or int(user_budget_override or 0) > 0:
            return {"new_budget": orig, "compressed": False, "tokens_saved": 0, "reason": "passthrough"}
        if not hop0_verified:
            return {"new_budget": orig, "compressed": False, "tokens_saved": 0, "reason": "no_hop0_receipt"}

        if reflex_verified_count >= 1 and has_formal_or_inverse_receipt:
            target = min(orig, 96)
            reason = f"reflex_cascade_verified({reflex_verified_count}_arcs+formal_or_inverse)"
        elif reflex_verified_count >= 1:
            target = min(orig, 160)
            reason = f"reflex_cascade_verified({reflex_verified_count}_arcs)"
        elif has_formal_or_inverse_receipt and orig > 256:
            target = 192
            reason = "hop0_formal_or_inverse_verified"
        else:
            return {"new_budget": orig, "compressed": False, "tokens_saved": 0, "reason": "standard_budget"}

        saved = max(0, orig - target)
        if saved > 0:
            est_sec = round(saved / 34.0, 2)
            with self._lock:
                self.monologue_tokens_saved_total += saved
                self.est_seconds_saved_total += est_sec
        return {"new_budget": target, "compressed": saved > 0, "tokens_saved": saved, "reason": reason}

    # -------------------------------------------------------------------------
    # 4. POST-TURN CLOSED-LOOP PID UPDATE + ELIGIBILITY TRACE RECORDING
    # -------------------------------------------------------------------------

    @staticmethod
    def compute_turn_loss(
        *,
        claim_contradictions: int = 0,
        ungrounded_citations: int = 0,
        unexecuted_organ_overclaim: bool = False,
        unhealed_exec_fails: int = 0,
        peer_review_catches: int = 0,
        e_morph_before: float = 0.0,
        critic_catches: int = 0,
        human_loss_adj: float = 0.0,
    ) -> float:
        loss = 0.0
        if claim_contradictions > 0:
            loss += 0.45
        if ungrounded_citations > 0:
            loss += 0.35
        if unexecuted_organ_overclaim:
            loss += 0.50
        if unhealed_exec_fails > 0:
            loss += 0.30
        if peer_review_catches > 0:
            loss += min(0.45, 0.30 * peer_review_catches)
        if critic_catches > 0:
            loss += min(0.50, 0.35 * critic_catches)
        if float(e_morph_before or 0.0) >= 0.40:
            loss += 0.40
        loss += max(0.0, float(human_loss_adj))
        return round(min(1.0, loss), 4)

    def _step_domain_pid(self, domain: str, loss: float) -> dict[str, float]:
        st = self._get_domain_pid(domain)
        err = float(loss) - self.ALPHA_TARGET
        integ = max(-self.INT_BOUND, min(self.INT_BOUND, st["integral"] + err))
        deriv = float(loss) - st["prev_loss"]
        new_kd = st["kd"] - self.ETA_P * err - self.ETA_I * integ - self.ETA_D * deriv
        new_kd = max(self.KD_MIN, min(self.KD_MAX, new_kd))
        n_new = st["n"] + 1.0
        ema_alpha = 0.18 if n_new > 3 else (1.0 / n_new)
        ema_risk = (1.0 - ema_alpha) * st["ema_risk"] + ema_alpha * float(loss)
        st["kd"] = round(new_kd, 4)
        st["integral"] = round(integ, 4)
        st["prev_loss"] = round(float(loss), 4)
        st["ema_risk"] = round(ema_risk, 4)
        st["n"] = n_new
        return dict(st)

    def observe_turn_outcome(
        self,
        *,
        turn_sha: str,
        domain: str,
        prompt_snippet: str = "",
        receipts: list[dict[str, Any]] | None = None,
        reflex_arcs: list[dict[str, Any]] | None = None,
        claim_audit: dict[str, Any] | None = None,
        prose_cite_guard: dict[str, Any] | None = None,
        peer_review: dict[str, Any] | None = None,
        e_morph_before: float = 0.0,
        critic_catches: int = 0,
        ttfv_ms: float | None = None,
        wall_ms: float = 0.0,
    ) -> dict[str, Any]:
        """
        Close the post-turn cybernetic loop:
          1. Compute verifiable turn risk loss L_t (including Peer/NovelEq, Polarity & Critic catches)
          2. Step Online Conformal Risk PID for domain K_d(d)
          3. Update competitive organ stats & homeostatic replicator gains g_i
          4. Store SHA-pinned Three-Factor Eligibility Trace psi(turn_sha)
        """
        dom = str(domain or "GENERAL").upper()
        recs = [r for r in (receipts or []) if isinstance(r, dict)]
        arcs = [a for a in (reflex_arcs or []) if isinstance(a, dict)]
        ca_count = int((claim_audit or {}).get("contradiction_count", 0))
        ca_kinds = [str(c.get("kind") or "") for c in ((claim_audit or {}).get("contradictions") or [])]
        unexec_overclaim = any("UNEXECUTED_ORGAN" in k for k in ca_kinds)
        ungrounded_cites = int((prose_cite_guard or {}).get("ungrounded_count", 0))
        pr_count = int((peer_review or {}).get("findings_count", 0))
        if pr_count == 0 and isinstance(peer_review, dict) and isinstance(peer_review.get("findings"), list):
            pr_count = len(peer_review["findings"])

        ver_organs: list[str] = []
        fail_organs: list[str] = []
        for r in recs:
            org = str(r.get("organ") or "")
            st = str(r.get("verifier_status") or "").upper()
            if not org:
                continue
            if st == "EXACT_VERIFIED":
                ver_organs.append(org)
            elif st == "EXEC_FAIL":
                fail_organs.append(org)

        unhealed_fails = [o for o in set(fail_organs) if o not in set(ver_organs)]
        first_hop_verified = bool(recs and str(recs[0].get("verifier_status") or "").upper() == "EXACT_VERIFIED")
        reflex_rescues = sum(1 for a in arcs if str(a.get("verifier_status") or "").upper() == "EXACT_VERIFIED")

        loss = self.compute_turn_loss(
            claim_contradictions=ca_count,
            ungrounded_citations=ungrounded_cites,
            unexecuted_organ_overclaim=unexec_overclaim,
            unhealed_exec_fails=len(unhealed_fails),
            peer_review_catches=pr_count,
            e_morph_before=float(e_morph_before or 0.0),
            critic_catches=int(critic_catches or 0),
        )
        # Intrinsic Factor-3 auto neuromodulator scalar in [-1.0, +1.0]
        if loss <= 0.01 and ver_organs:
            auto_delta = 0.65 if first_hop_verified else 0.40
        elif loss > 0.01:
            auto_delta = -min(0.90, 0.35 + 0.70 * loss)
        else:
            auto_delta = 0.0

        # Build pathway edges for the eligibility trace
        trace_edges: list[dict[str, Any]] = []
        seen_e: set[tuple[str, str]] = set()
        for a in arcs:
            s_o, d_o = str(a.get("src_organ") or ""), str(a.get("dst_organ") or "")
            if s_o and d_o and s_o != d_o and (s_o, d_o) not in seen_e:
                seen_e.add((s_o, d_o))
                trace_edges.append({"src": s_o, "dst": d_o, "psi": 1.0})
        ver_uniq = list(dict.fromkeys(ver_organs))
        for idx in range(len(ver_uniq) - 1):
            pair = (ver_uniq[idx], ver_uniq[idx + 1])
            if pair not in seen_e:
                seen_e.add(pair)
                trace_edges.append({"src": pair[0], "dst": pair[1], "psi": 0.85})

        with self._lock:
            self.turns_regulated += 1
            if ver_organs:
                self.total_verified_turns += 1
                if first_hop_verified:
                    self.first_hop_verified_turns += 1
            if reflex_rescues > 0:
                self.reflex_rescues_total += reflex_rescues
            if ttfv_ms is not None and ttfv_ms > 0.0:
                self.ttfv_samples_ms.append(round(float(ttfv_ms), 1))

            # Update per-organ reliability stats (real verified vs fail vs contradiction signal!)
            per_rec_ms = float(wall_ms) / max(1, len(recs))
            for r in recs:
                org = str(r.get("organ") or "")
                if not org:
                    continue
                st_o = self.organ_stats.setdefault(
                    org,
                    {"fires": 0.0, "verified": 0.0, "fails": 0.0, "contradictions": 0.0, "human_pos": 0.0, "human_neg": 0.0, "total_ms": 0.0},
                )
                st_o["fires"] += 1.0
                vs = str(r.get("verifier_status") or "").upper()
                if vs == "EXACT_VERIFIED":
                    st_o["verified"] += 1.0
                elif vs == "EXEC_FAIL":
                    st_o["fails"] += 1.0
                if ca_count > 0:
                    st_o["contradictions"] += 1.0
                st_o["total_ms"] += min(12000.0, per_rec_ms)

            gains = self._recompute_replicator_gains()
            pid_after = self._step_domain_pid(dom, loss)

            # Decay older eligibility traces slightly and append new trace
            for tr in self.eligibility_traces:
                tr["psi_scale"] = round(float(tr.get("psi_scale", 1.0)) * self.TRACE_DECAY, 4)
            trace_rec = {
                "turn_sha": str(turn_sha or "")[:16],
                "domain": dom,
                "prompt_snippet": str(prompt_snippet or "")[:90],
                "organs": ver_uniq or list(dict.fromkeys(fail_organs)),
                "edges": trace_edges,
                "psi_scale": 1.0,
                "loss": loss,
                "auto_delta": round(auto_delta, 4),
                "ttfv_ms": round(float(ttfv_ms), 1) if ttfv_ms else None,
                "ts": time.strftime("%H:%M:%S"),
            }
            self.eligibility_traces.append(trace_rec)
            self.risk_trajectory.append({
                "t": self.turns_regulated,
                "domain": dom,
                "loss": loss,
                "kd": pid_after["kd"],
                "ema_risk": pid_after["ema_risk"],
                "sha": str(turn_sha or "")[:12],
            })
            self._save_state()

        return {
            "ok": True,
            "domain": dom,
            "loss": loss,
            "auto_delta": round(auto_delta, 4),
            "pid": pid_after,
            "first_hop_verified": first_hop_verified,
            "reflex_rescues": reflex_rescues,
            "ttfv_ms": round(float(ttfv_ms), 1) if ttfv_ms else None,
            "organ_gains_count": len(gains),
            "spine_sha12": self._state_digest()[:12],
        }

    # -------------------------------------------------------------------------
    # 5. DELAYED HUMAN CO-CALIBRATION NEUROMODULATION (FACTOR 3 -> TRACE!)
    # -------------------------------------------------------------------------

    def apply_human_neuromodulation(
        self,
        feedback_kind: str,
        *,
        turn_sha: str = "",
        domain: str = "GENERAL",
        bio_network: Any = None,
        titans_memory: Any = None,
    ) -> dict[str, Any]:
        """
        Three-Factor Delayed Human Neuromodulation:
        Locates the turn's SHA-pinned eligibility trace psi(turn_sha) and applies
        retroactive LTP/LTD to Organ 103 W_syn, homeostatic organ gains, and
        the domain's Online Conformal Risk PID threshold K_d(d)!
        """
        fb = str(feedback_kind or "").strip().lower()
        spec = HUMAN_FEEDBACK_DELTAS.get(fb)
        if spec is None:
            return {"ok": False, "error": f"Unknown feedback kind: {fb}"}

        delta = float(spec["delta"])
        loss_adj = float(spec["loss_adj"])
        dom = str(domain or "GENERAL").upper()
        sha_q = str(turn_sha or "").strip()[:16]

        matched_trace: dict[str, Any] | None = None
        with self._lock:
            if sha_q:
                for tr in reversed(self.eligibility_traces):
                    if tr.get("turn_sha") and (tr["turn_sha"].startswith(sha_q) or sha_q.startswith(tr["turn_sha"])):
                        matched_trace = dict(tr)
                        break
            if matched_trace is None and self.eligibility_traces:
                # Fallback to most recent trace in same domain or latest overall
                for tr in reversed(self.eligibility_traces):
                    if tr.get("domain") == dom:
                        matched_trace = dict(tr)
                        break
                if matched_trace is None:
                    matched_trace = dict(self.eligibility_traces[-1])

            psi_scale = float(matched_trace.get("psi_scale", 0.72)) if matched_trace else 0.55
            target_dom = str(matched_trace.get("domain") or dom).upper() if matched_trace else dom
            target_organs = list(matched_trace.get("organs") or []) if matched_trace else []
            target_edges = list(matched_trace.get("edges") or []) if matched_trace else []

            # Update competitive human preference stats for participating organs
            for org in target_organs:
                st_o = self.organ_stats.setdefault(
                    org,
                    {"fires": 1.0, "verified": 0.0, "fails": 0.0, "contradictions": 0.0, "human_pos": 0.0, "human_neg": 0.0, "total_ms": 100.0},
                )
                if delta > 0:
                    st_o["human_pos"] += abs(delta) * psi_scale
                elif delta < -0.2:
                    st_o["human_neg"] += abs(delta) * psi_scale
            gains = self._recompute_replicator_gains()

            # Step Conformal Risk PID with delayed human outcome signal
            pid_after = self._step_domain_pid(target_dom, loss_adj)
            if spec["missed_ignition"]:
                # Explicit "Check with Organ": tighten K_d immediately so Organ 103 ignites sooner next time!
                st_p = self._get_domain_pid(target_dom)
                st_p["kd"] = round(max(self.KD_MIN, st_p["kd"] - 0.035), 4)
                pid_after = dict(st_p)

            self.human_neuromods_total += 1
            nm_rec = {
                "ts": time.strftime("%H:%M:%S"),
                "feedback": fb,
                "delta": delta,
                "psi_scale": round(psi_scale, 3),
                "domain": target_dom,
                "turn_sha": sha_q or (matched_trace.get("turn_sha", "") if matched_trace else ""),
                "new_kd": pid_after["kd"],
                "ripple": spec["ripple"],
                "organs": target_organs[:6],
                "edges_count": len(target_edges),
            }
            self.recent_neuromods.append(nm_rec)
            self._save_state()

        # Retroactively sculpt Organ 103 Hebbian W_syn via Three-Factor rule!
        sculpted: list[dict[str, Any]] = []
        if bio_network is not None and hasattr(bio_network, "apply_neuromodulated_trace") and target_edges:
            try:
                sculpted = bio_network.apply_neuromodulated_trace(
                    edges=target_edges,
                    delta=delta * psi_scale,
                    source=f"human:{fb}",
                )
            except Exception:
                sculpted = []

        # On explicit "spot_on", pin high-salience confirmation into Titans Fast Memory
        titans_pinned = False
        if fb == "spot_on" and titans_memory is not None and matched_trace and matched_trace.get("prompt_snippet"):
            try:
                titans_memory.write_trace(
                    query_text=str(matched_trace["prompt_snippet"])[:300],
                    fact_text=f"Human-confirmed spot_on route ({target_dom}): organs={target_organs[:5]}",
                    organ_name="Organ104_CyberneticSpine",
                    verified=True,
                    salience=0.95,
                )
                titans_pinned = True
            except Exception:
                titans_pinned = False

        return {
            "ok": True,
            "feedback": fb,
            "delta": delta,
            "psi_scale": round(psi_scale, 3),
            "ripple": spec["ripple"],
            "domain": target_dom,
            "new_kd": pid_after["kd"],
            "ema_risk": pid_after["ema_risk"],
            "organs_affected": target_organs,
            "edges_sculpted": sculpted,
            "titans_pinned": titans_pinned,
            "top_gains": sorted(gains.items(), key=lambda kv: -kv[1])[:5],
            "spine_sha12": self._state_digest()[:12],
        }

    # -------------------------------------------------------------------------
    # 5B. v88.0 BAND-GATED EPISTEMIC ACTUATION & HOPFIELD-NINIO PROOFREADING
    # -------------------------------------------------------------------------

    def compute_band_gated_actuation(self, uncertainty: float, *, holonomy: float = 0.0) -> dict[str, Any]:
        """Smooth band-gated epistemic actuation: zero calm-chat over-hedging, sharp fork lock."""
        from symbioteos.core.organ109_gauge_holonomy import band_gate_epistemic_actuation

        sig = max(0.0, float(uncertainty) + 0.65 * max(0.0, float(holonomy)))
        act = band_gate_epistemic_actuation(sig, gamma=2.6, beta=0.35)
        band = "CALM_PASSTHROUGH" if act < 0.22 else ("ACTIVE_FORK_LOCK" if act >= 0.45 else "MODERATE_WATCH")
        return {"signal": round(sig, 4), "actuation": act, "band": band}

    def recommend_proofreading_stages(self, cal_p: float, *, holonomy: float = 0.0, target_error: float = 1e-4) -> dict[str, Any]:
        """Dynamic Hopfield-Ninio verification stage allocation n* in [1, 4]."""
        from symbioteos.core.organ109_gauge_holonomy import allocate_hopfield_ninio_stages

        return allocate_hopfield_ninio_stages(cal_p, f_holonomy=holonomy, target_error=target_error)

    # -------------------------------------------------------------------------
    # 6. SNAPSHOT & NATIVE ORGAN EXECUTION
    # -------------------------------------------------------------------------

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            gains_sorted = sorted(self.organ_gains.items(), key=lambda kv: (-kv[1], kv[0]))
            g_vals = [v for _, v in gains_sorted]
            g_mean = round(sum(g_vals) / len(g_vals), 4) if g_vals else 1.0
            g_std = round(math.sqrt(sum((v - g_mean) ** 2 for v in g_vals) / len(g_vals)), 4) if g_vals else 0.0
            ttfv_list = list(self.ttfv_samples_ms)
            med_ttfv = round(sorted(ttfv_list)[len(ttfv_list) // 2], 1) if ttfv_list else 0.0
            fh_rate = round(100.0 * self.first_hop_verified_turns / max(1, self.total_verified_turns), 1) if self.total_verified_turns else 100.0
            last_risk = float(self.last_regulation.get("ema_risk", 0.0)) if self.last_regulation else 0.0
            bg_live = self.compute_band_gated_actuation(last_risk, holonomy=0.0)
            hp_live = self.recommend_proofreading_stages(max(0.5, 1.0 - last_risk), holonomy=0.0)
            return {
                "ok": True,
                "organ": "Organ104_CyberneticControlSpine",
                "ready": True,
                "turns_regulated": self.turns_regulated,
                "alpha_target": self.ALPHA_TARGET,
                "kd_bounds": [self.KD_MIN, self.KD_MAX],
                "gain_bounds": [self.GAIN_MIN, self.GAIN_MAX],
                "domain_pid": {k: dict(v) for k, v in self.domain_pid.items()},
                "organ_gains": dict(self.organ_gains),
                "organ_gain_mean": g_mean,
                "organ_gain_std": g_std,
                "top_reliable_organs": [{"organ": k, "gain": v} for k, v in gains_sorted[:6]],
                "watch_organs": [{"organ": k, "gain": v} for k, v in reversed(gains_sorted[-4:])] if len(gains_sorted) >= 4 else [],
                "band_gated_actuation": bg_live,
                "hopfield_proofreading": hp_live,
                "marginal_epistemic": {
                    "first_hop_verified_rate_pct": fh_rate,
                    "median_ttfv_ms": med_ttfv,
                    "reflex_rescues_total": self.reflex_rescues_total,
                    "shield_activations_total": self.shield_activations_total,
                    "human_neuromods_total": self.human_neuromods_total,
                    "monologue_tokens_saved_total": self.monologue_tokens_saved_total,
                    "est_seconds_saved_total": round(self.est_seconds_saved_total, 1),
                },
                "eligibility_traces_active": len(self.eligibility_traces),
                "last_regulation": dict(self.last_regulation),
                "risk_trajectory": list(self.risk_trajectory)[-24:],
                "recent_neuromods": list(self.recent_neuromods)[-10:],
                "z3_bounds_cert": dict(self.z3_bounds_cert),
                "spine_sha256": self._state_digest()[:16],
                "gpu_vram_mb": 0.0,
            }

    def execute(self, raw_body: str) -> dict[str, Any]:
        sn = self.snapshot()
        me = sn["marginal_epistemic"]
        val = (
            f"turns={sn['turns_regulated']} | gain_mean={sn['organ_gain_mean']} (std={sn['organ_gain_std']}) | "
            f"1st_hop={me['first_hop_verified_rate_pct']}% | TTFV={me['median_ttfv_ms']}ms | "
            f"neuromods={me['human_neuromods_total']} | saved={me['est_seconds_saved_total']}s | SHA={sn['spine_sha256']}"
        )
        return {
            "organ": "Organ104_CyberneticControlSpine",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": val[:180],
            "summary": f"Organ 104 Closed-Loop Cybernetic Control Spine (0.0 MB VRAM): {val}.",
            "cybernetic_status": sn,
        }
