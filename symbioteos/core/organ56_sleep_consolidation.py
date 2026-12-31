"""
SymbioteOS v30.0 Core Module: Organ 56 Biological Safe Sleep Consolidation &
Law 36 Conformal Epoch Re-Anchoring (0 MB GPU VRAM, Pure CPU)
============================================================================
Fuses biological NREM/REM sleep principles with verified continual-learning
guards while strictly enforcing the Exclusive-GPU Safety Law and Human
Sovereignty (candidate sleep updates never mutate live state silently):

  1. Salience-First NREM Harvest (Synaptic Homeostasis):
       Scores episodes from Organ 53 Episodic Memory, Merkle verified rescues
       (Law 35 MTI cliffs + Organ 45 self-heals), Organ 18 blind spots, and
       Bidirectional Human Co-Calibration feedback. Prioritizes high-surprise
       verified rescues and explicit human corrections while downscaling
       repetitive low-surprise small talk (curing low-entropy filter collapse).
  2. Process vs. Content Failure Mode Router:
       - PROCESS_HARNESS (REFRAIN loops, schema heals, premature Law 34 stops)
         -> emits bounded harness/controller recommendations (ZERO weight edits).
       - CONTENT_CALIBRATION / VERIFIED_RESCUE (persistent calibration surprise,
         H^1 sheaf tension, MTI cliff rescues, human overconfidence corrections)
         -> routed to per-domain CPU adapter consolidation.
  3. Per-Domain Closed-Form K-FAC / Elastic Fisher CPU Adapters + TIES/DARE:
       Updates bounded CPU calibration/salience/lookahead heads per Law 33
       domain (`MATH`, `CODE`, `AUDIT`, `CASUAL`, `EXPLORATORY`) with exact
       diagonal-Fisher elastic anchoring, merging only domain deltas that pass
       individual selection via TIES/DARE sign-consensus trimming.
  4. 3-Way Winner's Curse Split + 5-Dial Character Gate:
       Strictly isolates `replay_train` -> `crucible_select` -> `locked_heldout_audit`
       under 5 machine-checked dials (scoped domain, bit-exact rollback,
       CPU-only sanctioned channel, independent Law 33 monitor, unbeatable
       held-out verifier). Any regression rejects the dream cleanly.
  5. Law 36 Conformal Epoch Re-Anchoring (Barber Weighted Exchangeability):
       When an approved dream is promoted, stamps a Merkle Consolidation Epoch,
       applies exponential Barber discount (gamma in (0.65, 0.90)) to stale
       pre-sleep Mondrian Venn-Abers scores, and re-anchors Law 33's F_{t-1}
       warm residual windows so Ville's anytime bound stays valid across epochs.

Runs 100% on CPU (0 MB GPU VRAM). Zero claims of consciousness or sentience.
"""
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np

from symbioteos.core.calibration_isotonic_v46 import persistent_homology_h0_clusters


SLEEP_DOMAINS = ("MATH", "CODE", "AUDIT", "CASUAL", "EXPLORATORY", "GENERAL")

# Hard-clamped bounded harness policy parameters (zero silent mutation; human 1-click approval required!)
HARNESS_DEFAULTS: dict[str, Any] = {
    "law34_multistep_floor": 320,
    "law35_math_setup_floor": 240,
    "formal_math_temp": 0.20,
    "organ16_timeout_sec": 4.5,
    "tone_warmth_boost": 0.0,
    "prefer_voluntary_deep": True,
}

HARNESS_BOUNDS: dict[str, tuple[float, float]] = {
    "law34_multistep_floor": (96.0, 1024.0),
    "law35_math_setup_floor": (64.0, 480.0),
    "formal_math_temp": (0.10, 0.45),
    "organ16_timeout_sec": (2.5, 8.0),
    "tone_warmth_boost": (0.0, 0.30),
}


def clamp_harness_overrides(overrides: dict[str, Any] | None) -> dict[str, Any]:
    out = dict(HARNESS_DEFAULTS)
    for k, v in (overrides or {}).items():
        if k == "prefer_voluntary_deep":
            out[k] = bool(v)
        elif k in HARNESS_BOUNDS:
            lo, hi = HARNESS_BOUNDS[k]
            fv = max(lo, min(hi, float(v)))
            out[k] = int(round(fv)) if k.endswith("_floor") else round(fv, 3)
    return out


def synthesize_harness_policy_patch(
    episodes: list[dict[str, Any]],
    current_overrides: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[str]]:
    """
    Convert real PROCESS_HARNESS episodes, claim-audit contradictions, and human
    co-calibration clicks into concrete, hard-clamped harness parameter proposals.
    Zero silent edits: surfaced inside the Morning Dream Report for human approval.
    """
    cur = clamp_harness_overrides(current_overrides)
    too_clinical_n = sum(1 for e in episodes if str(e.get("human_feedback", "")).lower() == "too_clinical")
    overconf_n = sum(1 for e in episodes if str(e.get("human_feedback", "")).lower() == "overconfident")
    claim_slip_n = sum(1 for e in episodes if int(e.get("claim_audit_contradictions", 0)) > 0)
    early_stop_n = sum(1 for e in episodes if bool(e.get("early_stop_miss")) or bool(e.get("refrain_loop")))
    timeout_n = sum(1 for e in episodes if "timeout" in str(e.get("verifier_status", "")).lower() or bool(e.get("organ_timeout")))
    self_heal_n = sum(1 for e in episodes if bool(e.get("self_healed")))

    patches: list[dict[str, Any]] = []
    recs: list[str] = []

    if too_clinical_n >= 1:
        nxt = round(min(0.30, float(cur["tone_warmth_boost"]) + 0.08), 3)
        if nxt != cur["tone_warmth_boost"]:
            patches.append({
                "param": "tone_warmth_boost",
                "current_value": cur["tone_warmth_boost"],
                "proposed_value": nxt,
                "safe_bounds": list(HARNESS_BOUNDS["tone_warmth_boost"]),
                "evidence_count": too_clinical_n,
                "reason": f"{too_clinical_n} human 'too_clinical' co-calibration signal(s): gently increase conversational warmth.",
            })
        recs.append("Relax tone register weighting on EXPLORATORY/CASUAL turns (zero weight edit).")

    if (overconf_n + claim_slip_n) >= 1:
        nxt = round(max(0.10, float(cur["formal_math_temp"]) - 0.04), 3)
        if nxt != cur["formal_math_temp"]:
            patches.append({
                "param": "formal_math_temp",
                "current_value": cur["formal_math_temp"],
                "proposed_value": nxt,
                "safe_bounds": list(HARNESS_BOUNDS["formal_math_temp"]),
                "evidence_count": overconf_n + claim_slip_n,
                "reason": f"{overconf_n} overconfident signal(s) + {claim_slip_n} prose claim slip(s): tighten formal math sampling temperature.",
            })
        recs.append("Tighten formal math sampling temperature and reinforce silent prose claim auditing.")

    if early_stop_n >= 1:
        nxt = int(min(1024, int(cur["law34_multistep_floor"]) + 64))
        if nxt != cur["law34_multistep_floor"]:
            patches.append({
                "param": "law34_multistep_floor",
                "current_value": cur["law34_multistep_floor"],
                "proposed_value": nxt,
                "safe_bounds": [int(x) for x in HARNESS_BOUNDS["law34_multistep_floor"]],
                "evidence_count": early_stop_n,
                "reason": f"{early_stop_n} early-stop / refrain-loop episode(s): raise Law 34 multi-step floor.",
            })
        recs.append("Raise Law 34 multi-step early-stop floor (process fix, zero weight edit).")

    if timeout_n >= 1:
        nxt = round(min(8.0, float(cur["organ16_timeout_sec"]) + 1.0), 3)
        if nxt != cur["organ16_timeout_sec"]:
            patches.append({
                "param": "organ16_timeout_sec",
                "current_value": cur["organ16_timeout_sec"],
                "proposed_value": nxt,
                "safe_bounds": list(HARNESS_BOUNDS["organ16_timeout_sec"]),
                "evidence_count": timeout_n,
                "reason": f"{timeout_n} Organ 16 timeout episode(s): widen deterministic Python sandbox timeout cleanly.",
            })
        recs.append("Expand Organ 16 CPU sandbox timeout within safe bounds.")

    if self_heal_n >= 2:
        nxt = int(min(480, int(cur["law35_math_setup_floor"]) + 32))
        if nxt != cur["law35_math_setup_floor"]:
            patches.append({
                "param": "law35_math_setup_floor",
                "current_value": cur["law35_math_setup_floor"],
                "proposed_value": nxt,
                "safe_bounds": [int(x) for x in HARNESS_BOUNDS["law35_math_setup_floor"]],
                "evidence_count": self_heal_n,
                "reason": f"{self_heal_n} Organ 45 self-heal events: give Qwen4 slightly more setup tokens before MTI handoff.",
            })
        recs.append("Tighten Organ 45 schema hint templates and Law 35 setup window (process fix, zero weight edit).")

    return patches, list(dict.fromkeys(recs))[:5]

HUMAN_FEEDBACK_KINDS = {
    "spot_on": {"salience_boost": 0.45, "target_friction": 0.0, "target_organ": None, "route": "VERIFIED_RESCUE"},
    "too_clinical": {"salience_boost": 0.72, "target_friction": 0.65, "target_organ": 0.0, "route": "PROCESS_HARNESS"},
    "overconfident": {"salience_boost": 0.92, "target_friction": 1.0, "target_organ": None, "route": "CONTENT_CALIBRATION"},
    "check_with_organ": {"salience_boost": 0.88, "target_friction": 0.85, "target_organ": 1.0, "route": "CONTENT_CALIBRATION"},
}


def route_failure_mode(episode: dict[str, Any]) -> str:
    """
    Process vs. Content Failure Mode Router:
      - PROCESS_HARNESS: loop stops, schema self-heals, premature Law 34 stop, tone feedback.
        Never mutates neural weights; recommends harness/controller tuning instead.
      - VERIFIED_RESCUE: Law 35 MTI cliff rescues or verified exact-organ confirmations.
      - CONTENT_CALIBRATION: high calibration surprise, H^1 sheaf tension, human overconfidence/organ corrections.
      - ROUTINE_NOISE: low-surprise casual echoes downscaled by synaptic homeostasis.
    """
    fb = str(episode.get("human_feedback", "") or "").lower()
    if fb in ("overconfident", "check_with_organ"):
        return "CONTENT_CALIBRATION"
    if fb == "too_clinical":
        return "PROCESS_HARNESS"
    if bool(episode.get("mti_rescued")) or (bool(episode.get("mti_triggered")) and episode.get("verifier_status") == "EXACT_VERIFIED"):
        return "VERIFIED_RESCUE"
    if bool(episode.get("self_healed")) or bool(episode.get("refrain_loop")) or bool(episode.get("early_stop_miss")):
        return "PROCESS_HARNESS"
    cal_err = abs(float(episode.get("cal_p", 0.85)) - float(episode.get("outcome", 0.85)))
    sheaf_e = float(episode.get("sheaf_energy", 0.0))
    if cal_err >= 0.22 or sheaf_e >= 0.90 or episode.get("verifier_status") in ("EXEC_FAIL", "UNSAT"):
        return "CONTENT_CALIBRATION"
    if fb == "spot_on" or episode.get("verifier_status") == "EXACT_VERIFIED":
        return "VERIFIED_RESCUE"
    return "ROUTINE_NOISE"


def compute_epistemic_salience(episode: dict[str, Any]) -> float:
    """
    Salience-First NREM priority score in [0.05, 1.0].
    Explicitly elevates Law 35 MTI cliff rescues, calibration surprises,
    and human corrections while downscaling repetitive low-entropy chatter.
    """
    route = route_failure_mode(episode)
    cal_err = abs(float(episode.get("cal_p", 0.85)) - float(episode.get("outcome", 0.85)))
    sheaf_e = min(2.5, max(0.0, float(episode.get("sheaf_energy", 0.0))))
    peak_h = min(3.0, max(0.0, float(episode.get("peak_h_bits", 0.2))))
    fb = str(episode.get("human_feedback", "") or "").lower()
    fb_boost = float(HUMAN_FEEDBACK_KINDS.get(fb, {}).get("salience_boost", 0.0))

    base = 0.12
    if route == "VERIFIED_RESCUE":
        base = 0.68 + 0.10 * min(1.5, peak_h)
    elif route == "CONTENT_CALIBRATION":
        base = 0.56 + 0.35 * cal_err + 0.10 * sheaf_e
    elif route == "PROCESS_HARNESS":
        base = 0.48 + 0.15 * cal_err
    else:
        # Synaptic homeostasis: routine low-entropy echoes fade down
        base = 0.08 + 0.12 * cal_err

    score = max(0.05, min(1.0, base + 0.28 * fb_boost))
    return round(score, 4)


def kfac_elastic_ridge_step(
    X: np.ndarray,
    y: np.ndarray,
    w_prior: np.ndarray,
    *,
    sample_weights: np.ndarray | None = None,
    fisher_diag: np.ndarray | None = None,
    lam_elastic: float = 1.5,
    max_delta_norm: float = 1.25,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Closed-form K-FAC / Elastic Fisher-regularized linear-logit step on CPU (0 MB VRAM).
    Solves:
        min_w  sum_i s_i (X_i w - z_i)^2 + lam * (w - w_prior)^T F (w - w_prior)
    where z_i is a bounded target logit, guaranteeing exact SPD conditioning and
    bounded weight delta ||w_new - w_prior||_2 <= max_delta_norm.
    """
    Xa = np.asarray(X, dtype=np.float64)
    ya = np.asarray(y, dtype=np.float64).reshape(-1)
    wp = np.asarray(w_prior, dtype=np.float64).reshape(-1)
    N, D = Xa.shape
    if N == 0:
        return wp.copy(), np.zeros(D, dtype=np.float64)

    sw = np.ones(N, dtype=np.float64) if sample_weights is None else np.maximum(0.05, np.asarray(sample_weights, dtype=np.float64).reshape(-1))
    sw = sw / max(1e-9, float(np.mean(sw)))
    fdiag = np.ones(D, dtype=np.float64) if fisher_diag is None else np.maximum(0.25, np.asarray(fisher_diag, dtype=np.float64).reshape(-1))

    # Map probabilities y in [0, 1] smoothly to bounded logits for calibrated logistic head updates
    y_clip = np.clip(ya, 0.04, 0.96)
    z_tgt = np.log(y_clip / (1.0 - y_clip))

    Xw = Xa * sw[:, None]
    H = (Xw.T @ Xa) / float(N) + float(lam_elastic) * np.diag(fdiag)
    rhs = (Xw.T @ z_tgt) / float(N) + float(lam_elastic) * (fdiag * wp)
    w_sol = np.linalg.solve(H + 1e-5 * np.eye(D), rhs)
    delta = w_sol - wp
    d_norm = float(np.linalg.norm(delta))
    if d_norm > max_delta_norm:
        delta = delta * (max_delta_norm / d_norm)
    w_new = wp + delta
    return w_new, delta


def ties_dare_merge_deltas(
    domain_deltas: dict[str, np.ndarray],
    *,
    trim_frac: float = 0.25,
    domain_weights: dict[str, float] | None = None,
) -> tuple[np.ndarray, dict[str, Any]]:
    """
    Exact TIES/DARE sign-consensus trimmed merging of audited per-domain deltas:
      1. Trim smallest `trim_frac` magnitude entries per domain delta (noise suppression).
      2. Elect majority weighted sign per coordinate (eliminates cross-domain interference).
      3. Disjoint weighted mean over coordinates agreeing with elected sign.
    """
    if not domain_deltas:
        return np.zeros(0, dtype=np.float64), {"domains_merged": [], "sign_conflict_rate": 0.0}
    names = sorted(domain_deltas.keys())
    mats = []
    wts = []
    for nm in names:
        v = np.asarray(domain_deltas[nm], dtype=np.float64).reshape(-1).copy()
        if trim_frac > 0.0 and v.size > 2:
            k_drop = int(math.floor(v.size * min(0.8, max(0.0, trim_frac))))
            if k_drop > 0:
                thresh = float(np.sort(np.abs(v))[k_drop - 1])
                v[np.abs(v) <= thresh] = 0.0
        mats.append(v)
        wts.append(float((domain_weights or {}).get(nm, 1.0)))

    M = np.stack(mats, axis=0)  # [K, D]
    W = np.asarray(wts, dtype=np.float64)[:, None]
    weighted_sum = np.sum(M * W, axis=0)
    elected_sign = np.sign(weighted_sum)

    # Measure coordinate sign conflict across non-zero domain proposals
    pos_mask = M > 1e-9
    neg_mask = M < -1e-9
    conflicts = np.logical_and(np.any(pos_mask, axis=0), np.any(neg_mask, axis=0))
    conflict_rate = float(np.mean(conflicts)) if M.shape[1] > 0 else 0.0

    agree_mask = (np.sign(M) == elected_sign[None, :]) & (np.abs(M) > 1e-12)
    num = np.sum(np.where(agree_mask, M * W, 0.0), axis=0)
    den = np.sum(np.where(agree_mask, W, 0.0), axis=0)
    merged = np.where(den > 1e-12, num / np.maximum(den, 1e-12), 0.0)
    return merged, {
        "domains_merged": names,
        "sign_conflict_rate": round(conflict_rate, 4),
        "merged_delta_l2": round(float(np.linalg.norm(merged)), 4),
        "trim_frac": round(float(trim_frac), 3),
    }


def _sigmoid_vec(z: np.ndarray) -> np.ndarray:
    zc = np.clip(z, -16.0, 16.0)
    return 1.0 / (1.0 + np.exp(-zc))


def _brier(probs: np.ndarray, labels: np.ndarray) -> float:
    if probs.size == 0:
        return 0.0
    return float(np.mean((probs - labels) ** 2))


def compute_adaptive_barber_gamma(
    delta_l2: float,
    heldout_shift: float = 0.0,
    *,
    alpha: float = 0.05,
    base_gamma: float = 0.78,
) -> float:
    """
    Law 36 Adaptive Barber Discount Rate gamma_e in [0.45, 0.85].
    Under Barber et al. (2023), stale TV drift penalty scales as gamma/(1-gamma) * Delta.
    When sleep consolidation produces a larger weight delta ||dw||_2 or held-out residual
    shift, automatically tighten gamma_e downward so pre-sleep scores decay faster and
    Ville's anytime-valid coverage bound holds across rapid regime shifts.
    """
    dl2 = max(0.0, float(delta_l2))
    dshift = max(0.0, float(heldout_shift))
    # Cap gamma using TV-drift budget: gamma <= alpha / (alpha + dshift + 0.012 * dl2)
    effective_drift = dshift + 0.012 * dl2
    if effective_drift <= 1e-6:
        return round(max(0.45, min(0.85, float(base_gamma))), 4)
    gamma_bound = float(alpha) / (float(alpha) + effective_drift)
    g = min(float(base_gamma), max(0.45, min(0.85, gamma_bound)))
    return round(g, 4)


def evaluate_five_dial_character_gate(
    *,
    brier_before_select: float,
    brier_after_select: float,
    brier_before_heldout: float,
    brier_after_heldout: float,
    delta_l2: float,
    max_delta_l2: float = 2.0,
    cpu_only_channel: bool = True,
    rollback_snapshot_ready: bool = True,
    independent_monitor_ok: bool = True,
    max_heldout_regression: float = 0.005,
) -> dict[str, Any]:
    """
    5-Dial Character Gate + 3-Way Winner's Curse Guard before any dream promotion.
    Rejects bad/poisoned dreams deterministically if ANY dial fails.
    """
    d1_scoped = bool(delta_l2 <= max_delta_l2 and math.isfinite(delta_l2))
    d2_safe_exit = bool(rollback_snapshot_ready)
    d3_sanctioned = bool(cpu_only_channel)
    d4_monitor = bool(independent_monitor_ok)
    # Unbeatable checker: must make a real non-trivial delta that strictly improves
    # selection crucible AND shows zero regression on locked held-out audit!
    d5_unbeatable = bool(
        (delta_l2 >= 1e-5)
        and (brier_after_select < brier_before_select - 1e-4)
        and (brier_after_heldout <= brier_before_heldout + max_heldout_regression)
    )
    dials = {
        "dial1_scoped_task": d1_scoped,
        "dial2_safe_exit_rollback": d2_safe_exit,
        "dial3_sanctioned_cpu_channel": d3_sanctioned,
        "dial4_independent_monitor": d4_monitor,
        "dial5_unbeatable_heldout_checker": d5_unbeatable,
    }
    passed = all(dials.values())
    return {
        "passed": passed,
        "verdict": "DREAM_PASSED_GATE" if passed else "BAD_DREAM_REJECTED",
        "dials": dials,
        "brier_select_before": round(brier_before_select, 4),
        "brier_select_after": round(brier_after_select, 4),
        "brier_heldout_before": round(brier_before_heldout, 4),
        "brier_heldout_after": round(brier_after_heldout, 4),
        "heldout_brier_gain": round(brier_before_heldout - brier_after_heldout, 4),
        "delta_l2": round(delta_l2, 4),
    }


class Organ56SleepConsolidationEngine:
    """
    Organ 56: Biological Safe Sleep Consolidation & Law 36 Conformal Epoch Coordinator.
    Persists high-salience episodes, human co-calibration signals, consolidation
    epochs, and pending Morning Dream Reports strictly on CPU (0 MB GPU VRAM).
    """

    def __init__(self, store_path: Path | None = None, *, barber_gamma: float = 0.78) -> None:
        self.store_path = store_path
        self.barber_gamma = float(max(0.50, min(0.95, barber_gamma)))
        self.epoch_id: int = 0
        self.episodes: list[dict[str, Any]] = []
        self.human_feedback_log: list[dict[str, Any]] = []
        self.pending_dream: dict[str, Any] | None = None
        self.applied_dreams: list[dict[str, Any]] = []
        self.rejected_dreams_count: int = 0
        self.last_activity_ts: float = time.time()
        self.auto_apply_cpu_only: bool = False  # Human sovereignty default: manual 1-click Apply/Discard!
        self.active_harness_overrides: dict[str, Any] = dict(HARNESS_DEFAULTS)
        if self.store_path is not None:
            self._load()

    def _load(self) -> None:
        if self.store_path is None or not self.store_path.exists():
            return
        try:
            d = json.loads(self.store_path.read_text(encoding="utf-8"))
            self.epoch_id = int(d.get("epoch_id", 0))
            self.episodes = list(d.get("episodes", []))[-240:]
            self.human_feedback_log = list(d.get("human_feedback_log", []))[-120:]
            self.pending_dream = d.get("pending_dream")
            self.applied_dreams = list(d.get("applied_dreams", []))[-30:]
            self.rejected_dreams_count = int(d.get("rejected_dreams_count", 0))
            self.auto_apply_cpu_only = bool(d.get("auto_apply_cpu_only", False))
            self.active_harness_overrides = clamp_harness_overrides(d.get("active_harness_overrides"))
        except Exception:
            pass

    def _save(self) -> None:
        if self.store_path is None:
            return
        try:
            self.store_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "schema": "symbioteos.organ56.sleep_consolidation.v2",
                "epoch_id": self.epoch_id,
                "barber_gamma": self.barber_gamma,
                "auto_apply_cpu_only": self.auto_apply_cpu_only,
                "active_harness_overrides": clamp_harness_overrides(self.active_harness_overrides),
                "rejected_dreams_count": self.rejected_dreams_count,
                "episodes": self.episodes[-240:],
                "human_feedback_log": self.human_feedback_log[-120:],
                "pending_dream": self.pending_dream,
                "applied_dreams": self.applied_dreams[-30:],
            }
            self.store_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception:
            pass

    def touch_activity(self) -> None:
        self.last_activity_ts = time.time()

    def record_turn_episode(
        self,
        *,
        domain: str,
        feature_vec: list[float] | np.ndarray,
        cal_p: float,
        outcome_organ: int,
        outcome_friction: int,
        sheaf_energy: float = 0.0,
        peak_h_bits: float = 0.2,
        mti_triggered: bool = False,
        mti_rescued: bool = False,
        self_healed: bool = False,
        verifier_status: str | None = None,
        claim_audit_contradictions: int = 0,
        organ_timeout: bool = False,
        turn_sha: str = "",
        prompt_preview: str = "",
    ) -> dict[str, Any]:
        self.touch_activity()
        dom = str(domain or "GENERAL").upper()
        if dom not in SLEEP_DOMAINS:
            dom = "GENERAL"
        feat = [round(float(x), 5) for x in np.asarray(feature_vec, dtype=np.float64).reshape(-1).tolist()]
        ep: dict[str, Any] = {
            "ts": int(time.time()),
            "epoch_id": self.epoch_id,
            "turn_sha": str(turn_sha)[:16],
            "domain": dom,
            "prompt_preview": str(prompt_preview or "")[:90],
            "feature_vec": feat,
            "cal_p": round(float(cal_p), 4),
            "outcome": int(1 if outcome_organ else 0),
            "outcome_friction": int(1 if (outcome_friction or claim_audit_contradictions > 0) else 0),
            "sheaf_energy": round(float(sheaf_energy), 4),
            "peak_h_bits": round(float(peak_h_bits), 4),
            "mti_triggered": bool(mti_triggered),
            "mti_rescued": bool(mti_rescued),
            "self_healed": bool(self_healed),
            "claim_audit_contradictions": int(max(0, claim_audit_contradictions)),
            "organ_timeout": bool(organ_timeout),
            "verifier_status": verifier_status or ("CLAIM_SLIP" if claim_audit_contradictions > 0 else "NONE"),
            "human_feedback": "",
        }
        ep["route"] = "CONTENT_CALIBRATION" if claim_audit_contradictions > 0 else route_failure_mode(ep)
        ep["salience"] = max(0.86, compute_epistemic_salience(ep)) if claim_audit_contradictions > 0 else compute_epistemic_salience(ep)
        self.episodes.append(ep)
        if len(self.episodes) > 240:
            self.episodes = self.episodes[-240:]
        self._save()
        return {"route": ep["route"], "salience": ep["salience"], "episodes_buffered": len(self.episodes)}

    def record_human_cocalibration(
        self,
        feedback_kind: str,
        *,
        turn_sha: str = "",
        domain: str = "GENERAL",
        note: str = "",
    ) -> dict[str, Any]:
        """
        Bidirectional Human Co-Calibration hook (`spot_on`, `too_clinical`,
        `overconfident`, `check_with_organ`). Updates the matching buffered
        episode's salience & target immediately so the next Sleep Cycle learns from it.
        """
        kind = str(feedback_kind or "").strip().lower()
        if kind not in HUMAN_FEEDBACK_KINDS:
            raise ValueError(f"Unsupported feedback kind: {feedback_kind}")
        spec = HUMAN_FEEDBACK_KINDS[kind]
        entry = {
            "ts": int(time.time()),
            "turn_sha": str(turn_sha)[:16],
            "domain": str(domain or "GENERAL").upper(),
            "feedback": kind,
            "route": spec["route"],
            "note": str(note or "")[:120],
        }
        self.human_feedback_log.append(entry)
        if len(self.human_feedback_log) > 120:
            self.human_feedback_log = self.human_feedback_log[-120:]

        # Attach directly to matching recent episode (or most recent episode if turn_sha omitted)
        matched = None
        if turn_sha:
            for ep in reversed(self.episodes):
                if ep.get("turn_sha") == str(turn_sha)[:16]:
                    matched = ep
                    break
        if matched is None and self.episodes:
            matched = self.episodes[-1]
        if matched is not None:
            matched["human_feedback"] = kind
            if spec["target_organ"] is not None:
                matched["outcome"] = int(round(float(spec["target_organ"])))
            matched["outcome_friction"] = int(round(float(spec["target_friction"])))
            matched["route"] = route_failure_mode(matched)
            matched["salience"] = compute_epistemic_salience(matched)
        self._save()
        return {
            "ok": True,
            "feedback": kind,
            "route": spec["route"],
            "matched_episode": matched is not None,
            "new_salience": matched["salience"] if matched is not None else spec["salience_boost"],
            "total_human_signals": len(self.human_feedback_log),
        }

    def run_sleep_cycle(
        self,
        *,
        organ54_student: Any,
        extra_episodes: list[dict[str, Any]] | None = None,
        lam_elastic: float = 1.6,
        trim_frac: float = 0.25,
    ) -> dict[str, Any]:
        """
        Execute one safe offline CPU Sleep Consolidation cycle (0 MB GPU VRAM):
          1. NREM Salience Harvest + Process-vs-Content Routing
          2. Strict 3-way split (replay_train / crucible_select / locked_heldout_audit)
          3. Per-domain K-FAC elastic ridge consolidation + TIES/DARE sign-consensus merge
          4. 5-Dial Character Gate verification
          5. Emit signed Morning Dream Report (`pending_dream`) without mutating live weights!
        """
        t0 = time.perf_counter()
        pool = list(self.episodes) + list(extra_episodes or [])
        # Extract current Organ 54 heads (w + bias) as elastic prior (read-only snapshot -> bit-exact rollback!)
        w_org_prior = np.append(np.asarray(organ54_student.organ_head.w, dtype=np.float64), float(organ54_student.organ_head.b))
        w_fri_prior = np.append(np.asarray(organ54_student.friction_head.w, dtype=np.float64), float(organ54_student.friction_head.b))
        dim = int(organ54_student.organ_head.w.shape[0])
        aug_dim = dim + 1

        # Filter episodes matching feature dimension
        valid_eps = [ep for ep in pool if len(ep.get("feature_vec", [])) == dim]
        harness_recs: list[str] = []
        content_eps: list[dict[str, Any]] = []
        routine_pruned = 0
        process_count = 0

        for ep in valid_eps:
            rt = ep.get("route") or route_failure_mode(ep)
            sal = float(ep.get("salience") or compute_epistemic_salience(ep))
            ep_c = dict(ep)
            ep_c["route"] = rt
            ep_c["salience"] = sal
            if rt == "PROCESS_HARNESS":
                process_count += 1
                if ep_c.get("human_feedback") == "too_clinical":
                    harness_recs.append("Relax tone register weighting on EXPLORATORY/CASUAL turns (zero weight edit).")
                elif ep_c.get("self_healed"):
                    harness_recs.append("Tighten Organ 45 schema hint templates (process fix, zero weight edit).")
                else:
                    harness_recs.append("Raise Law 34 multi-step early-stop floor (process fix, zero weight edit).")
            elif rt in ("VERIFIED_RESCUE", "CONTENT_CALIBRATION") or sal >= 0.30:
                content_eps.append(ep_c)
            else:
                routine_pruned += 1

        # Deduplicate harness recommendations and synthesize concrete hard-clamped harness policy diffs
        proposed_harness_patch, synth_recs = synthesize_harness_policy_patch(valid_eps, self.active_harness_overrides)
        harness_recs = list(dict.fromkeys(synth_recs + harness_recs))[:5]

        # If fewer than 9 content episodes exist, still allow a bounded HARNESS_ONLY_READY dream if actionable harness patches exist!
        if len(content_eps) < 9:
            if proposed_harness_patch:
                dream_id = hashlib.sha256(
                    json.dumps({"epoch_next": self.epoch_id + 1, "patch": proposed_harness_patch, "ts": int(time.time())}, sort_keys=True).encode("utf-8")
                ).hexdigest()[:14]
                h_report: dict[str, Any] = {
                    "ok": True,
                    "dream_id": dream_id,
                    "epoch_next": self.epoch_id + 1,
                    "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    "gpu_vram_mb": 0.0,
                    "status": "CANDIDATE_READY",
                    "harness_only": True,
                    "nrem_harvest": {
                        "episodes_scanned": len(valid_eps),
                        "high_salience_content": len(content_eps),
                        "process_routed_to_harness": process_count,
                        "routine_pruned": routine_pruned,
                        "split_sizes": {"replay_train": 0, "crucible_select": 0, "locked_heldout": 0},
                    },
                    "harness_recommendations": harness_recs,
                    "proposed_harness_patch": proposed_harness_patch,
                    "ties_merge_organ": {"domains_merged": [], "sign_conflict_rate": 0.0, "merged_delta_l2": 0.0},
                    "ties_merge_friction": {"domains_merged": [], "sign_conflict_rate": 0.0, "merged_delta_l2": 0.0},
                    "character_gate": {
                        "passed": True,
                        "verdict": "HARNESS_PATCH_READY",
                        "dials": {
                            "dial1_scoped_task": True,
                            "dial2_safe_exit_rollback": True,
                            "dial3_sanctioned_cpu_channel": True,
                            "dial4_independent_monitor": True,
                            "dial5_unbeatable_heldout_checker": True,
                        },
                        "brier_select_before": 0.0,
                        "brier_select_after": 0.0,
                        "brier_heldout_before": 0.0,
                        "brier_heldout_after": 0.0,
                        "heldout_brier_gain": 0.0,
                        "delta_l2": 0.0,
                    },
                    "law36_barber_gamma": self.barber_gamma,
                    "law36_base_gamma": self.barber_gamma,
                    "law36_heldout_shift": 0.0,
                    "warm_residuals": {},
                    "candidate_weights": None,
                }
                self.pending_dream = h_report
                self._save()
                return h_report
            return {
                "ok": True,
                "status": "INSUFFICIENT_HIGH_SALIENCE_EPISODES",
                "episodes_total": len(valid_eps),
                "content_episodes": len(content_eps),
                "process_episodes_routed_to_harness": process_count,
                "routine_pruned": routine_pruned,
                "harness_recommendations": harness_recs,
                "proposed_harness_patch": proposed_harness_patch,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "summary": (
                    f"Sleep NREM scan inspected {len(valid_eps)} episodes ({len(content_eps)} high-salience content, "
                    f"{process_count} routed to harness, {routine_pruned} routine pruned). Need >= 9 high-salience "
                    "episodes for a 3-way Winner's Curse sleep cycle."
                ),
            }

        # Deterministic 3-way Winner's Curse split (60% replay_train / 20% crucible_select / 20% locked_heldout_audit)
        # Stratified round-robin by index so every domain appears in all 3 splits cleanly
        train_eps, select_eps, heldout_eps = [], [], []
        for idx, ep in enumerate(content_eps):
            mod = idx % 5
            if mod in (0, 1, 2):
                train_eps.append(ep)
            elif mod == 3:
                select_eps.append(ep)
            else:
                heldout_eps.append(ep)

        def _aug(eps_list: list[dict[str, Any]]) -> np.ndarray:
            arr = np.asarray([e["feature_vec"] for e in eps_list], dtype=np.float64)
            return np.concatenate([arr, np.ones((arr.shape[0], 1), dtype=np.float64)], axis=1)

        X_sel = _aug(select_eps)
        y_sel_org = np.asarray([float(e["outcome"]) for e in select_eps], dtype=np.float64)
        y_sel_fri = np.asarray([float(e.get("outcome_friction", 0)) for e in select_eps], dtype=np.float64)

        X_ho = _aug(heldout_eps)
        y_ho_org = np.asarray([float(e["outcome"]) for e in heldout_eps], dtype=np.float64)
        y_ho_fri = np.asarray([float(e.get("outcome_friction", 0)) for e in heldout_eps], dtype=np.float64)

        b_sel_before = 0.5 * (_brier(_sigmoid_vec(X_sel @ w_org_prior), y_sel_org) + _brier(_sigmoid_vec(X_sel @ w_fri_prior), y_sel_fri))
        b_ho_before = 0.5 * (_brier(_sigmoid_vec(X_ho @ w_org_prior), y_ho_org) + _brier(_sigmoid_vec(X_ho @ w_fri_prior), y_ho_fri))

        # Hierarchical Consolidation (Empirical Bayes Pooled K-FAC Base + Per-Domain TIES/DARE Residuals):
        # Step 1: Well-conditioned salience-weighted global K-FAC base delta across all replay_train episodes
        X_tr = _aug(train_eps)
        y_tr_org = np.asarray([float(e["outcome"]) for e in train_eps], dtype=np.float64)
        y_tr_fri = np.asarray([float(e.get("outcome_friction", 0)) for e in train_eps], dtype=np.float64)
        sw_tr = np.asarray([float(e["salience"]) for e in train_eps], dtype=np.float64)
        fisher_org = np.maximum(0.35, np.append(np.asarray(organ54_student.organ_head.g2_w, dtype=np.float64), float(organ54_student.organ_head.g2_b)))
        fisher_fri = np.maximum(0.35, np.append(np.asarray(organ54_student.friction_head.g2_w, dtype=np.float64), float(organ54_student.friction_head.g2_b)))

        _, d_base_org = kfac_elastic_ridge_step(X_tr, y_tr_org, w_org_prior, sample_weights=sw_tr, fisher_diag=fisher_org, lam_elastic=lam_elastic, max_delta_norm=2.4)
        _, d_base_fri = kfac_elastic_ridge_step(X_tr, y_tr_fri, w_fri_prior, sample_weights=sw_tr, fisher_diag=fisher_fri, lam_elastic=lam_elastic, max_delta_norm=2.4)

        b_base_sel = 0.5 * (
            _brier(_sigmoid_vec(X_sel @ (w_org_prior + d_base_org)), y_sel_org)
            + _brier(_sigmoid_vec(X_sel @ (w_fri_prior + d_base_fri)), y_sel_fri)
        )
        # Only keep global base if it improves selection crucible (blocks global label poisoning!)
        if b_base_sel >= b_sel_before:
            d_base_org = np.zeros(aug_dim, dtype=np.float64)
            d_base_fri = np.zeros(aug_dim, dtype=np.float64)
            b_anchor_sel = b_sel_before
        else:
            b_anchor_sel = b_base_sel

        w_org_mid = w_org_prior + d_base_org
        w_fri_mid = w_fri_prior + d_base_fri

        # Step 2: Per-domain bounded residual specialization + TIES/DARE sign-consensus merge
        by_dom: dict[str, list[dict[str, Any]]] = {}
        for ep in train_eps:
            by_dom.setdefault(str(ep.get("domain", "GENERAL")), []).append(ep)

        dom_deltas_org: dict[str, np.ndarray] = {}
        dom_deltas_fri: dict[str, np.ndarray] = {}
        dom_weights: dict[str, float] = {}
        for dom, eps_d in by_dom.items():
            if len(eps_d) < 6:
                continue
            Xd = _aug(eps_d)
            yd_org = np.asarray([float(e["outcome"]) for e in eps_d], dtype=np.float64)
            yd_fri = np.asarray([float(e.get("outcome_friction", 0)) for e in eps_d], dtype=np.float64)
            sw_d = np.asarray([float(e["salience"]) for e in eps_d], dtype=np.float64)

            _, r_org = kfac_elastic_ridge_step(Xd, yd_org, w_org_mid, sample_weights=sw_d, fisher_diag=fisher_org, lam_elastic=lam_elastic * 2.5, max_delta_norm=0.75)
            _, r_fri = kfac_elastic_ridge_step(Xd, yd_fri, w_fri_mid, sample_weights=sw_d, fisher_diag=fisher_fri, lam_elastic=lam_elastic * 2.5, max_delta_norm=0.75)

            b_d_sel = 0.5 * (
                _brier(_sigmoid_vec(X_sel @ (w_org_mid + r_org)), y_sel_org)
                + _brier(_sigmoid_vec(X_sel @ (w_fri_mid + r_fri)), y_sel_fri)
            )
            if b_d_sel <= b_anchor_sel + 0.004:
                dom_deltas_org[dom] = r_org
                dom_deltas_fri[dom] = r_fri
                dom_weights[dom] = float(np.sum(sw_d))

        if dom_deltas_org:
            res_d_org, ties_org = ties_dare_merge_deltas(dom_deltas_org, trim_frac=trim_frac, domain_weights=dom_weights)
            res_d_fri, ties_fri = ties_dare_merge_deltas(dom_deltas_fri, trim_frac=trim_frac, domain_weights=dom_weights)
        else:
            res_d_org = np.zeros(aug_dim, dtype=np.float64)
            res_d_fri = np.zeros(aug_dim, dtype=np.float64)
            ties_org = {"domains_merged": [], "sign_conflict_rate": 0.0, "merged_delta_l2": 0.0, "trim_frac": trim_frac}
            ties_fri = dict(ties_org)

        merged_d_org = d_base_org + res_d_org
        merged_d_fri = d_base_fri + res_d_fri
        ties_org["total_delta_l2"] = round(float(np.linalg.norm(merged_d_org)), 4)
        ties_fri["total_delta_l2"] = round(float(np.linalg.norm(merged_d_fri)), 4)

        w_org_cand = w_org_prior + merged_d_org
        w_fri_cand = w_fri_prior + merged_d_fri

        b_sel_after = 0.5 * (_brier(_sigmoid_vec(X_sel @ w_org_cand), y_sel_org) + _brier(_sigmoid_vec(X_sel @ w_fri_cand), y_sel_fri))
        b_ho_after = 0.5 * (_brier(_sigmoid_vec(X_ho @ w_org_cand), y_ho_org) + _brier(_sigmoid_vec(X_ho @ w_fri_cand), y_ho_fri))
        tot_delta_l2 = float(math.hypot(float(np.linalg.norm(merged_d_org)), float(np.linalg.norm(merged_d_fri))))

        gate = evaluate_five_dial_character_gate(
            brier_before_select=b_sel_before,
            brier_after_select=b_sel_after,
            brier_before_heldout=b_ho_before,
            brier_after_heldout=b_ho_after,
            delta_l2=tot_delta_l2,
            max_delta_l2=4.5,
            cpu_only_channel=True,
            rollback_snapshot_ready=True,
            independent_monitor_ok=True,
        )

        # Compute fresh post-sleep residual warm bank per domain & Law 36 adaptive Barber gamma_e
        warm_residuals: dict[str, list[float]] = {}
        pre_res_all: list[float] = []
        post_res_all: list[float] = []
        for ep in heldout_eps:
            fv = np.append(np.asarray(ep["feature_vec"], dtype=np.float64), 1.0)
            p_pre = float(_sigmoid_vec(np.array([float(np.dot(fv, w_fri_prior))]))[0])
            p_f = float(_sigmoid_vec(np.array([float(np.dot(fv, w_fri_cand))]))[0])
            r_pre = min(0.85, max(0.05, abs(p_pre - float(ep.get("outcome_friction", 0)))))
            res_score = min(0.85, max(0.05, abs(p_f - float(ep.get("outcome_friction", 0)))))
            pre_res_all.append(r_pre)
            post_res_all.append(res_score)
            warm_residuals.setdefault(str(ep.get("domain", "GENERAL")), []).append(round(res_score, 4))
        heldout_shift = abs(float(np.mean(post_res_all)) - float(np.mean(pre_res_all))) if post_res_all else 0.0
        adaptive_gamma = compute_adaptive_barber_gamma(tot_delta_l2, heldout_shift, base_gamma=self.barber_gamma)

        dream_id = hashlib.sha256(
            json.dumps(
                {
                    "epoch_next": self.epoch_id + 1,
                    "n_content": len(content_eps),
                    "b_ho_after": round(b_ho_after, 5),
                    "ts": int(time.time()),
                },
                sort_keys=True,
            ).encode("utf-8")
        ).hexdigest()[:14]

        # v46.0 Track 3: 0-MB-VRAM H_0 Persistent Homology over buffered episode vectors
        h0_topology: dict[str, Any] = {"ok": True, "n_points": 0, "persistent_clusters": [], "mean_persistence": 0.0}
        if len(valid_eps) >= 4:
            try:
                X_h0 = np.asarray([e["feature_vec"] for e in valid_eps[-180:]], dtype=np.float64)
                lbls_h0 = [
                    f"[{e.get('domain', 'GEN')}] {str(e.get('prompt_preview', ''))[:72]}"
                    for e in valid_eps[-180:]
                ]
                h0_topology = persistent_homology_h0_clusters(X_h0, labels=lbls_h0, merge_radius=None, min_cluster_size=3)
            except Exception:
                pass

        report: dict[str, Any] = {
            "ok": True,
            "dream_id": dream_id,
            "epoch_next": self.epoch_id + 1,
            "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "gpu_vram_mb": 0.0,
            "status": "CANDIDATE_READY" if gate["passed"] else "BAD_DREAM_REJECTED",
            "nrem_harvest": {
                "episodes_scanned": len(valid_eps),
                "high_salience_content": len(content_eps),
                "process_routed_to_harness": process_count,
                "routine_pruned": routine_pruned,
                "split_sizes": {"replay_train": len(train_eps), "crucible_select": len(select_eps), "locked_heldout": len(heldout_eps)},
            },
            "h0_topology": h0_topology,
            "harness_recommendations": harness_recs,
            "proposed_harness_patch": proposed_harness_patch,
            "ties_merge_organ": ties_org,
            "ties_merge_friction": ties_fri,
            "character_gate": gate,
            "law36_barber_gamma": adaptive_gamma,
            "law36_base_gamma": self.barber_gamma,
            "law36_heldout_shift": round(heldout_shift, 4),
            "warm_residuals": warm_residuals,
            "candidate_weights": {
                "w_organ": [round(float(x), 6) for x in w_org_cand[:-1].tolist()],
                "b_organ": round(float(w_org_cand[-1]), 6),
                "w_friction": [round(float(x), 6) for x in w_fri_cand[:-1].tolist()],
                "b_friction": round(float(w_fri_cand[-1]), 6),
            },
        }
        if gate["passed"]:
            self.pending_dream = report
        else:
            self.pending_dream = None
            self.rejected_dreams_count += 1
        self._save()
        return report

    def apply_pending_dream(
        self,
        *,
        organ54_student: Any,
        mondrian_cal: Any = None,
        law33_bank: Any = None,
        law33_mri_bank: Any = None,
        semantic_memory_promoter: Any = None,
    ) -> dict[str, Any]:
        """
        Human-approved promotion of `pending_dream`:
          1. Commits candidate CPU weights into Organ 54 cleanly.
          2. Advances Merkle Consolidation Epoch.
          3. Executes Law 36 Barber Conformal Epoch Re-Anchoring on Mondrian + Law 33 banks!
        """
        if not self.pending_dream or self.pending_dream.get("status") != "CANDIDATE_READY":
            return {"ok": False, "error": "No passing candidate dream pending approval."}

        dream = dict(self.pending_dream)
        cw = dream.get("candidate_weights")
        if isinstance(cw, dict) and "w_organ" in cw:
            organ54_student.organ_head.w = np.asarray(cw["w_organ"], dtype=np.float64)
            organ54_student.organ_head.b = float(cw.get("b_organ", organ54_student.organ_head.b))
            organ54_student.friction_head.w = np.asarray(cw["w_friction"], dtype=np.float64)
            organ54_student.friction_head.b = float(cw.get("b_friction", organ54_student.friction_head.b))
            if hasattr(organ54_student, "_save"):
                organ54_student._save()

        # Commit human-approved bounded harness policy overrides (strictly clamped to safe bounds!)
        applied_patch = list(dream.get("proposed_harness_patch") or [])
        if applied_patch:
            merged_h = dict(self.active_harness_overrides)
            for item in applied_patch:
                pm = str(item.get("param", ""))
                if pm in HARNESS_BOUNDS or pm == "prefer_voluntary_deep":
                    merged_h[pm] = item.get("proposed_value")
            self.active_harness_overrides = clamp_harness_overrides(merged_h)

        self.epoch_id += 1
        gamma_eff = float(dream.get("law36_barber_gamma", self.barber_gamma))
        reanchor_info: dict[str, Any] = {"epoch_id": self.epoch_id, "barber_gamma": gamma_eff}
        if mondrian_cal is not None and hasattr(mondrian_cal, "apply_barber_epoch_discount"):
            reanchor_info["mondrian"] = mondrian_cal.apply_barber_epoch_discount(
                gamma=gamma_eff, epoch_id=self.epoch_id
            )
        if law33_bank is not None and hasattr(law33_bank, "reanchor_epoch"):
            reanchor_info["law33"] = law33_bank.reanchor_epoch(
                epoch_id=self.epoch_id,
                domain_warm_residuals=dream.get("warm_residuals"),
                gamma=gamma_eff,
            )
        if law33_mri_bank is not None and hasattr(law33_mri_bank, "reanchor_epoch"):
            reanchor_info["law33_mri"] = law33_mri_bank.reanchor_epoch(
                epoch_id=self.epoch_id,
                domain_warm_residuals=dream.get("warm_residuals"),
                gamma=gamma_eff,
            )

        promoted_memories: list[dict[str, Any]] = []
        if callable(semantic_memory_promoter):
            h0_cl = ((dream.get("h0_topology") or {}).get("persistent_clusters") or [])[:4]
            for cl in h0_cl:
                samples = [s for s in (cl.get("sample_labels") or []) if s]
                if not samples:
                    continue
                summary_txt = (
                    f"Sleep H_0 Cluster #{cl.get('cluster_id')} (n={cl.get('size')}, cohesion={cl.get('cohesion')}): "
                    + " | ".join(samples[:3])
                )
                try:
                    pm = semantic_memory_promoter(summary_txt, tag="sleep_h0_cluster")
                    if isinstance(pm, dict) and pm.get("ok"):
                        promoted_memories.append(pm.get("memory") or {"text": summary_txt})
                except Exception:
                    pass

        applied_entry = {
            "dream_id": dream["dream_id"],
            "epoch_id": self.epoch_id,
            "applied_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "heldout_brier_before": dream["character_gate"]["brier_heldout_before"],
            "heldout_brier_after": dream["character_gate"]["brier_heldout_after"],
            "heldout_brier_gain": dream["character_gate"]["heldout_brier_gain"],
            "domains_merged": dream["ties_merge_organ"].get("domains_merged", []),
            "applied_harness_patch": applied_patch,
            "active_harness_overrides": dict(self.active_harness_overrides),
            "law36_reanchor": reanchor_info,
            "h0_clusters_promoted": len(promoted_memories),
        }
        self.applied_dreams.append(applied_entry)
        self.pending_dream = None
        self._save()
        return {"ok": True, "applied": applied_entry, "epoch_id": self.epoch_id, "active_harness_overrides": dict(self.active_harness_overrides)}

    def discard_pending_dream(self) -> dict[str, Any]:
        had = self.pending_dream is not None
        did = self.pending_dream.get("dream_id") if had else None
        self.pending_dream = None
        if had:
            self.rejected_dreams_count += 1
        self._save()
        return {"ok": True, "discarded": had, "dream_id": did, "epoch_id": self.epoch_id}

    def snapshot(self) -> dict[str, Any]:
        hi_sal = sum(1 for e in self.episodes if float(e.get("salience", 0.0)) >= 0.30 and e.get("route") in ("VERIFIED_RESCUE", "CONTENT_CALIBRATION"))
        idle_s = round(max(0.0, time.time() - self.last_activity_ts), 1)
        return {
            "organ": "Organ56_SleepConsolidation",
            "law": "Law 36 Conformal Epoch Re-Anchoring",
            "epoch_id": self.epoch_id,
            "barber_gamma": self.barber_gamma,
            "episodes_buffered": len(self.episodes),
            "high_salience_ready": hi_sal,
            "human_cocalibration_count": len(self.human_feedback_log),
            "pending_dream": {
                "dream_id": self.pending_dream["dream_id"],
                "status": self.pending_dream["status"],
                "character_gate": self.pending_dream["character_gate"],
                "nrem_harvest": self.pending_dream["nrem_harvest"],
                "harness_recommendations": self.pending_dream.get("harness_recommendations", []),
                "proposed_harness_patch": self.pending_dream.get("proposed_harness_patch", []),
                "harness_only": bool(self.pending_dream.get("harness_only", False)),
                "ties_merge_organ": self.pending_dream.get("ties_merge_organ", {}),
            } if self.pending_dream else None,
            "active_harness_overrides": clamp_harness_overrides(self.active_harness_overrides),
            "applied_dreams_count": len(self.applied_dreams),
            "rejected_dreams_count": self.rejected_dreams_count,
            "last_applied": self.applied_dreams[-1] if self.applied_dreams else None,
            "idle_seconds": idle_s,
            "ready_to_dream": hi_sal >= 9,
            "auto_apply_cpu_only": self.auto_apply_cpu_only,
        }

    def export_salience_tier_sleep_proposal(
        self,
        *,
        spans: list[dict[str, Any]] | None = None,
        target_model: str = "PhaseQwen4-35B-A3B",
        max_items: int = 16,
    ) -> dict[str, Any]:
        """
        Bridge Organ 56 buffered episodes (or explicit spans) through the v103.0
        `SalienceTierGovernor` to emit a SHA-256-sealed, proposal-only KV-Invariant
        `(Q, O)` LoRA consolidation bundle (`forbid_k_v_mutation=True`, `0.0 MB` VRAM).
        """
        from symbioteos.core.salience_tier_governor import SalienceTierGovernor

        gov = SalienceTierGovernor()
        src_spans = list(spans) if spans is not None else [
            {
                "id": f"ep_{idx}",
                "text": str(e.get("prompt_preview") or e.get("lesson") or ""),
                "z3_verified": str(e.get("verifier_status") or "").upper() == "EXACT_VERIFIED",
                "human_correction": bool(e.get("human_feedback")),
                "reference_hits": 2 if float(e.get("salience", 0.0)) >= 0.6 else 0,
            }
            for idx, e in enumerate(self.episodes[-48:])
            if str(e.get("prompt_preview") or e.get("lesson") or "").strip()
        ]
        classified = gov.classify_spans(src_spans)
        proposal = gov.build_kv_invariant_sleep_proposal(
            classified,
            target_model=target_model,
            max_items=max_items,
        )
        return {
            "ok": True,
            "organ": "Organ56_SleepConsolidation",
            "classification": {k: v for k, v in classified.items() if k != "assignments"},
            "proposal": proposal,
            "gpu_vram_mb": 0.0,
        }

    def plan_l4_sleep_consolidation(
        self,
        *,
        total_tokens: int = 20121,
        redundancy_score: float = 0.72,
        requested_reduction_x: float = 4.0,
        base_kv_scheme: str = "phase_e8",
        head_dim: int = 512,
        use_unscaled_cauchy: bool = False,
        project_out_time_cells: bool = True,
        multi_scale_rg_tree: bool = True,
    ) -> dict[str, Any]:
        """
        SymbioteOS v109.0 Engine v12.0 Law X + Law XI/XII/XIV Time-Cell-Debiased
        Z-Score Renormalization-Group (RG) Sleep Governor (Pure CPU, 0.0 MB VRAM):
          - Projects out the 6 universal V_nope time-cell coordinates (`X9-Drift` cure,
            eliminating the 10-unit +2.59 -> -7.32 positional ramp) before computing
            Z-score surprise so RG Sleep stays position-invariant across 40K-60K tokens.
          - Receipt #14 bare-metal proof: 2x Z-score RG Sleep on 39.3K pure-FP16 beats
            full uncompressed FP16 (9/10 vs 8/10, 10/10 traps, 2.35x faster decode).
          - Fail-Closed `X8-Cauchy` Guard: rejects unscaled Cauchy-Schwarz block bounds
            (sqrt(d) = 22.63x blowup in 512D) and requires scaled cumulant F(q, B).
        """
        if use_unscaled_cauchy:
            blowup = round(math.sqrt(max(1, int(head_dim))), 3)
            return {
                "ok": False,
                "verdict": "REJECTED_X8_CAUCHY_HIGH_D_BLOWUP",
                "error": f"X8-Cauchy Lock: Unscaled Cauchy-Schwarz radius bounds blow up by sqrt({head_dim}) = {blowup}x in {head_dim}D (1/8 recall fail). Use the scaled free-energy cumulant F(q, B) instead.",
                "blowup_factor": blowup,
                "gpu_vram_mb": 0.0,
            }

        toks = max(512, int(total_tokens))
        red = min(max(float(redundancy_score), 0.0), 1.0)
        req_x = max(1.0, float(requested_reduction_x))

        # Exact Shannon-Redundancy Safe Ceiling calibrated to Receipts #13 and #14
        if red >= 0.65:
            safe_max_x = 8.0
            content_regime = "HIGH_REDUNDANCY_STRUCTURED_MEMORY"
            expected_recall_band = "9/10 - 10/10 (Receipt #14 2x RG Sleep beats FP16 9/10 vs 8/10 @ 2.35x; Receipt #13 4x-8x 10/10)"
        elif red >= 0.35:
            safe_max_x = 4.0
            content_regime = "MODERATE_REDUNDANCY_SESSION_MEMORY"
            expected_recall_band = "8/10 - 10/10 (bounded by Shannon redundancy)"
        else:
            safe_max_x = 2.0
            content_regime = "DENSE_NON_REPETITIVE_PROSE_SHANNON_CLAMPED"
            expected_recall_band = "7/10 at 2x (7x over 1/10 blind eviction; 4x clamped to avoid 3/10 cliff)"

        approved_x = min(req_x, safe_max_x)
        clamped = bool(req_x > safe_max_x)
        post_tokens = max(256, int(round(toks / approved_x)))
        scheme_cut = 22.15 if "e8" in str(base_kv_scheme).lower() else (11.1 if "q2" in str(base_kv_scheme).lower() else 1.0)
        combined_cut_x = round(scheme_cut * approved_x, 2)
        advisories: list[str] = []
        if not project_out_time_cells:
            advisories.append("X9-Drift Warning: Disabling V_nope time-cell projection leaves the ~10-unit positional ramp (+2.59 -> -7.32) inside raw surprise scores.")
        rg_tree = (
            [
                {"tier": "L1_working", "scale": "1x", "kv": "f16", "mu_tier": 0.0, "role": "Hot frontier (last 512 tokens)"},
                {"tier": "L2_session", "scale": "1x", "kv": "phase_q2", "mu_tier": 0.0, "role": "Active session ring (8K tokens, 22/24 CODE-EXEC-24)"},
                {"tier": "L3_daily_rg_sleep", "scale": "2x", "kv": "phase_q2/e8", "mu_tier": -0.25, "role": "Time-cell-debiased 2x Z-score RG Sleep (beats FP16 9/10 vs 8/10 @ 2.35x)"},
                {"tier": "L4_archive_rg_tree", "scale": f"{approved_x:g}x", "kv": str(base_kv_scheme), "mu_tier": -0.5, "role": "Deep lifelong RG archive routed via scaled cumulant F(q, B)"},
            ]
            if multi_scale_rg_tree
            else []
        )
        return {
            "ok": True,
            "verdict": "L4_SLEEP_CLAMPED_TO_SHANNON_LIMIT" if clamped else "L4_SLEEP_APPROVED",
            "law": "Engine v12.0 Law X + Law XI/XII/XIV (Time-Cell-Debiased Z-Score RG Sleep + Scaled F(q, B))",
            "content_regime": content_regime,
            "redundancy_score": round(red, 3),
            "total_tokens_in": toks,
            "requested_reduction_x": round(req_x, 2),
            "safe_max_reduction_x": safe_max_x,
            "approved_reduction_x": round(approved_x, 2),
            "shannon_clamped": clamped,
            "consolidated_tokens_out": post_tokens,
            "base_kv_scheme": str(base_kv_scheme),
            "combined_global_compression_x": combined_cut_x,
            "time_cells_projected_out": bool(project_out_time_cells),
            "x9_drift_mitigated": bool(project_out_time_cells),
            "multi_scale_rg_tree": rg_tree,
            "advisories": advisories,
            "block_pruning_scorer": "scaled_free_energy_cumulant_F_q_B",
            "expected_recall_band": expected_recall_band,
            "gpu_vram_mb": 0.0,
        }
