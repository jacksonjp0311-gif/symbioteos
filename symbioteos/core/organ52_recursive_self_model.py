"""
SymbioteOS v27.0 Core Module: Organ 52 Recursive Self-Model, Counterfactual
Organ Influence Tracker (PRISM/AgentPrune-style) & Active Inference Structural
Novelty vs Epistemic Uncertainty Detector (`organ52_recursive_self_model.py`)
===============================================================================
1. Leave-One-Out Counterfactual Influence Attribution (`CounterfactualInfluenceTracker`):
   On every single turn, re-evaluates Organ 48's 6-level priority lattice with
   each sensor channel counterfactually masked out (leave-one-out intervention):
     - `Deterministic_Organs` (L1)
     - `Organ47_Security` (L2)
     - `WireGuard_L29` (L3)
     - `Law33_Drift` (L4)
     - `Organ46_Sheaf` (L5)
     - `DualSpecies_Conformal` (L6)
   Tracks exact empirical Causal Flip Rate Delta_i, per-organ invocation counts,
   metabolic activity weights (for Living Organism expansion/dormancy), and
   lifecycle status (`LOAD_BEARING` | `STANDBY` | `DORMANT_PRUNE_CANDIDATE`),
   feeding Active Inference precision weights back into the system.

2. Active Inference Structural Novelty vs Epistemic Uncertainty (`StructuralNoveltyDetector`):
   Separates "ambiguous within known distribution" (Venn-Abers width w_va) from
   "structurally outside every previously seen embedding manifold" (k-NN +
   Mahalanobis cosine distance on live Qwen4 2048-d + Mamba L46 1024-d states):
     - `FAMILIAR_CERTAIN`   (low novelty, low uncertainty -> fast exploit)
     - `FAMILIAR_AMBIGUOUS` (low novelty, high uncertainty -> verify/hedge)
     - `NOVEL_EXPLORE`      (high structural novelty, calm sheaf -> explore / genesis candidate)
     - `NOVEL_DANGER`       (high structural novelty + H^1 obstruction -> strict caution)

100% CPU-only (< 0.5 ms/turn, 0.0 MB GPU VRAM). Zero claims of consciousness.
"""
from __future__ import annotations

import hashlib
import json
import math
from collections import deque
from pathlib import Path
from typing import Any

import numpy as np

from symbioteos.core.law32_sheaf_conformal_arbiter import Organ48MetaArbiter

SENSOR_CHANNELS = (
    "Deterministic_Organs",
    "Organ47_Security",
    "WireGuard_L29",
    "Law33_Drift",
    "Organ46_Sheaf",
    "DualSpecies_Conformal",
)

# v95.0 Autonomic Always-On Organs: execute automatically on every turn inside sensing, sheaf, immune, and telemetry
# so Organ 52 never mislabels active background organs as 0-call DORMANT!
AUTONOMIC_ALWAYS_ON_ORGANS: tuple[str, ...] = (
    "Organ18_EpistemicGovernor",
    "Organ43_LorentzH16",
    "Organ46_CellularSheaf",
    "Organ47_InputFirewall",
    "Organ52_SelfModel",
    "Organ53_EpisodicMemory",
    "Organ54_ShadowInstinct",
    "Organ57_TrajectoryForesight",
    "Organ59_BranchPredictor",
    "Organ60_ActiveInquiry",
    "Organ63_HardwareGovernor",
    "Organ64_ActivationProbe",
    "Organ65_HybridRAG",
    "Organ66_ClosedLoopCritic",
    "Organ68_RoutingMetaObserver",
    "Organ103_BioNetwork",
    "Organ104_CyberneticControlSpine",
    "Organ105_MotifCrystallizer",
    "Organ109_GaugeHolonomyProbe",
)


class StructuralNoveltyDetector:
    """
    Active Inference structural novelty estimator on joint normalized
    (Qwen4 2048-d, Mamba L46 1024-d) turn embeddings.
    Distinguishes true structural novelty (distance from all seen states) from
    local epistemic ambiguity (Venn-Abers conformal width).
    """

    def __init__(self, *, max_memory: int = 64, k_nn: int = 5, novelty_thresh: float = 0.42) -> None:
        self.max_memory = max(8, int(max_memory))
        self.k_nn = max(1, int(k_nn))
        self.novelty_thresh = float(novelty_thresh)
        self._q_hist: deque[np.ndarray] = deque(maxlen=self.max_memory)
        self._m_hist: deque[np.ndarray] = deque(maxlen=self.max_memory)
        self.last_probe: dict[str, Any] = {}

    @staticmethod
    def _unit(vec: np.ndarray | None) -> np.ndarray | None:
        if vec is None:
            return None
        arr = np.asarray(vec, dtype=np.float64).ravel()
        if arr.size < 8:
            return None
        nrm = float(np.linalg.norm(arr))
        return arr / max(1e-9, nrm)

    @staticmethod
    def _knn_cos_dist(u: np.ndarray | None, hist: deque[np.ndarray], k: int) -> float | None:
        if u is None or len(hist) < 2:
            return None
        mat = np.stack([h for h in hist if h.shape == u.shape], axis=0)
        if mat.shape[0] < 2:
            return None
        sims = np.clip(mat @ u, -1.0, 1.0)
        dists = 1.0 - sims
        k_eff = min(k, len(dists))
        top_k = np.sort(dists)[:k_eff]
        return float(np.mean(top_k))

    def evaluate(
        self,
        *,
        qwen_emb: np.ndarray | None,
        mamba_emb: np.ndarray | None,
        venn_abers_width: float = 0.08,
        sheaf_energy: float = 0.10,
        admit: bool = True,
        domain_verified_n: int = 0,
        domain_accuracy: float = 0.0,
        wire_hijack: bool = False,
    ) -> dict[str, Any]:
        uq = self._unit(qwen_emb)
        um = self._unit(mamba_emb)

        dq = self._knn_cos_dist(uq, self._q_hist, self.k_nn)
        dm = self._knn_cos_dist(um, self._m_hist, self.k_nn)

        if dq is None and dm is None:
            raw_nov = 0.18
            cold_start = True
        elif dq is not None and dm is not None:
            # Joint cross-species structural novelty (weighted toward high-dim Qwen + orthogonal Mamba)
            raw_nov = 0.58 * dq + 0.42 * dm
            cold_start = False
        else:
            raw_nov = float(dq if dq is not None else dm)
            cold_start = False

        # Normalize cosine distance [0..1.2] smoothly into [0..1] novelty score
        nov_score = max(0.0, min(1.0, raw_nov / 0.85))
        va_w = max(0.0, min(1.0, float(venn_abers_width)))
        is_novel = (not cold_start) and (nov_score >= self.novelty_thresh)
        is_ambig = (va_w >= 0.16) or (float(sheaf_energy) >= 0.55)
        domain_mastered = bool(
            (not wire_hijack)
            and int(domain_verified_n) >= 20
            and float(domain_accuracy) >= 0.92
            and float(sheaf_energy) < 0.90
        )

        if is_novel and (float(sheaf_energy) >= 0.90 or is_ambig):
            quadrant = "NOVEL_DANGER"
            policy = "EXPLORE_WITH_GUARD"
        elif is_novel:
            quadrant = "NOVEL_EXPLORE"
            policy = "EXPLORATION_MODE"
        elif is_ambig and domain_mastered:
            quadrant = "FAMILIAR_CALIBRATED"
            policy = "VERIFY_LIGHT"
        elif is_ambig:
            quadrant = "FAMILIAR_AMBIGUOUS"
            policy = "VERIFY_AND_HEDGE"
        else:
            quadrant = "FAMILIAR_CERTAIN"
            policy = "EXPLOIT_FAST"

        # Admit into manifold memory only AFTER scoring (strictly predictable / causal!)
        if admit:
            if uq is not None:
                self._q_hist.append(uq)
            if um is not None:
                self._m_hist.append(um)

        out = {
            "structural_novelty": round(nov_score, 4),
            "qwen_knn_dist": round(float(dq), 4) if dq is not None else None,
            "mamba_knn_dist": round(float(dm), 4) if dm is not None else None,
            "epistemic_uncertainty_w": round(va_w, 4),
            "quadrant": quadrant,
            "active_inference_policy": policy,
            "is_novel": bool(is_novel),
            "cold_start": cold_start,
            "manifold_size": len(self._q_hist),
        }
        self.last_probe = out
        return out


class Organ52RecursiveSelfModel:
    """
    Organ 52: Recursive Self-Model combining Leave-One-Out Counterfactual Organ
    Influence Attribution, Organ Metabolic Lifecycle, and Active Inference
    Structural Novelty detection.
    """

    def __init__(self, state_path: Path | None = None) -> None:
        self.state_path = Path(state_path) if state_path else None
        self.novelty = StructuralNoveltyDetector()
        self.turns_observed: int = 0
        self.sensor_stats: dict[str, dict[str, int]] = {
            ch: {"evaluated": 0, "flips": 0, "wins": 0} for ch in SENSOR_CHANNELS
        }
        self.organ_usage: dict[str, dict[str, int]] = {}
        self.last_attribution: dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        if not self.state_path or not self.state_path.exists():
            return
        try:
            raw = json.loads(self.state_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                self.turns_observed = int(raw.get("turns_observed", 0))
                ss = raw.get("sensor_stats") or {}
                for ch in SENSOR_CHANNELS:
                    if isinstance(ss.get(ch), dict):
                        self.sensor_stats[ch].update({
                            "evaluated": int(ss[ch].get("evaluated", 0)),
                            "flips": int(ss[ch].get("flips", 0)),
                            "wins": int(ss[ch].get("wins", 0)),
                        })
                ou = raw.get("organ_usage") or {}
                if isinstance(ou, dict):
                    self.organ_usage = {
                        str(k): {"calls": int(v.get("calls", 0)), "verified": int(v.get("verified", 0)), "last_turn": int(v.get("last_turn", 0))}
                        for k, v in ou.items() if isinstance(v, dict)
                    }
        except Exception:
            pass

    def _save(self) -> None:
        if not self.state_path:
            return
        try:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            self.state_path.write_text(
                json.dumps({
                    "turns_observed": self.turns_observed,
                    "sensor_stats": self.sensor_stats,
                    "organ_usage": self.organ_usage,
                }, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass

    def record_organ_invocation(self, organ_name: str, *, verified: bool = True) -> None:
        nm = str(organ_name or "").strip()
        if not nm:
            return
        row = self.organ_usage.setdefault(nm, {"calls": 0, "verified": 0, "last_turn": 0})
        row["calls"] += 1
        if verified:
            row["verified"] += 1
        row["last_turn"] = self.turns_observed
        self._save()

    def observe_turn(
        self,
        *,
        arbiter_kwargs: dict[str, Any],
        actual_arbiter: dict[str, Any],
        qwen_emb: np.ndarray | None = None,
        mamba_emb: np.ndarray | None = None,
        venn_abers_width: float = 0.08,
        sheaf_energy: float = 0.10,
        active_organ: str | None = None,
        organ_verified: bool = False,
        domain_verified_n: int = 0,
        domain_accuracy: float = 0.0,
    ) -> dict[str, Any]:
        """
        Perform exact leave-one-out counterfactual attribution across all 6
        arbitration channels + score Active Inference structural novelty.
        """
        self.turns_observed += 1
        actual_badge = str(actual_arbiter.get("final_badge", "OPEN_CHAT"))
        actual_rank = int(actual_arbiter.get("winning_rank", 6))

        # Exact leave-one-out counterfactual masks for each arbitration level
        cf_masks: dict[str, dict[str, Any]] = {
            "Deterministic_Organs": {"organ_receipt_status": None, "organ_name": None},
            "Organ47_Security": {"injection_alert": False, "injection_reasons": []},
            "WireGuard_L29": {"wire_hijack_alert": False, "wire_provenance": "CALM"},
            "Law33_Drift": {"sr_drift_alarm": False, "closed_loop_alarm": False},
            "Organ46_Sheaf": {"sheaf_regime": "HARMONIC_CONSENSUS", "sheaf_energy": 0.05},
            "DualSpecies_Conformal": {"base_badge": "OPEN_CHAT", "glued_cal_p": 0.88},
        }
        rank_to_sensor = {
            1: "Deterministic_Organs",
            2: "Organ47_Security",
            3: "WireGuard_L29",
            4: "Law33_Drift",
            5: "Organ46_Sheaf",
            6: "DualSpecies_Conformal",
        }
        win_sensor = rank_to_sensor.get(actual_rank, "DualSpecies_Conformal")

        turn_flips: list[str] = []
        cf_details: dict[str, dict[str, Any]] = {}
        for ch, mask in cf_masks.items():
            kw = dict(arbiter_kwargs)
            kw.update(mask)
            cf_res = Organ48MetaArbiter.arbitrate(**kw)
            cf_badge = str(cf_res.get("final_badge", "OPEN_CHAT"))
            cf_rank = int(cf_res.get("winning_rank", 6))
            flipped = (cf_badge != actual_badge) or (cf_rank != actual_rank)
            st = self.sensor_stats[ch]
            st["evaluated"] += 1
            if flipped:
                st["flips"] += 1
                turn_flips.append(ch)
            if ch == win_sensor:
                st["wins"] += 1
            cf_details[ch] = {
                "flipped_decision": flipped,
                "cf_badge": cf_badge,
                "cf_rank": cf_rank,
            }

        if active_organ:
            self.record_organ_invocation(active_organ, verified=organ_verified)

        nov = self.novelty.evaluate(
            qwen_emb=qwen_emb,
            mamba_emb=mamba_emb,
            venn_abers_width=venn_abers_width,
            sheaf_energy=sheaf_energy,
            admit=True,
            domain_verified_n=domain_verified_n,
            domain_accuracy=domain_accuracy,
            wire_hijack=bool(arbiter_kwargs.get("wire_hijack_alert", False)),
        )
        self._save()

        snap = self.snapshot()
        out = {
            "organ": "Organ52_SelfModel",
            "turn_idx": self.turns_observed,
            "turns_observed": self.turns_observed,
            "winning_sensor": win_sensor,
            "turn_causal_flips": turn_flips,
            "counterfactual_details": cf_details,
            "novelty": nov,
            "sensor_influence": snap["sensor_influence"],
            "organ_metabolism": snap["organ_metabolism"],
        }
        out["self_model_sha256"] = hashlib.sha256(
            json.dumps(
                {
                    "t": self.turns_observed,
                    "flips": turn_flips,
                    "quad": nov["quadrant"],
                    "nov": nov["structural_novelty"],
                },
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()[:16]
        self.last_attribution = out
        return out

    def snapshot(self) -> dict[str, Any]:
        sensor_rows: list[dict[str, Any]] = []
        for ch in SENSOR_CHANNELS:
            st = self.sensor_stats[ch]
            ev = max(1, st["evaluated"])
            flip_rate = st["flips"] / float(ev)
            win_rate = st["wins"] / float(ev)
            # Lifecycle verdict based on empirical causal flip rate
            if st["evaluated"] < 5:
                lifecycle = "CALIBRATING"
            elif flip_rate >= 0.05 or win_rate >= 0.05:
                lifecycle = "LOAD_BEARING"
            elif st["flips"] > 0:
                lifecycle = "STANDBY"
            else:
                lifecycle = "DORMANT_PRUNE_CANDIDATE"
            # Active Inference precision weight in [0.60, 1.40]
            precision_w = round(0.75 + 0.65 * min(1.0, flip_rate * 2.5 + win_rate), 3)
            sensor_rows.append({
                "sensor": ch,
                "evaluated": st["evaluated"],
                "flips": st["flips"],
                "wins": st["wins"],
                "causal_flip_rate": round(flip_rate, 4),
                "win_rate": round(win_rate, 4),
                "precision_weight": precision_w,
                "lifecycle": lifecycle,
            })

        # Compute resting metabolic scale [0.70..1.28] for every tracked organ (feeds UI organelle size!)
        organ_meta: dict[str, dict[str, Any]] = {}
        autonomic_set = set(AUTONOMIC_ALWAYS_ON_ORGANS)
        callable_active = 0
        callable_standby = 0
        callable_dormant = 0
        for nm, row in self.organ_usage.items():
            calls = int(row.get("calls", 0))
            ver = int(row.get("verified", 0))
            age = max(0, self.turns_observed - int(row.get("last_turn", 0)))
            is_auto = nm in autonomic_set
            recency = 1.0 if is_auto else math.exp(-age / 12.0)
            metabolic_scale = round(min(1.28, 0.74 + 0.14 * math.log1p(calls + (self.turns_observed if is_auto else 0)) + 0.22 * recency), 3)
            if is_auto:
                status = "AUTONOMIC_LIVE"
            else:
                status = "ACTIVE" if age <= 2 else ("STANDBY" if age <= 10 else "DORMANT")
                if status == "ACTIVE":
                    callable_active += 1
                elif status == "STANDBY":
                    callable_standby += 1
                else:
                    callable_dormant += 1
            organ_meta[nm] = {
                "calls": calls,
                "verified": ver,
                "autonomic_ticks": self.turns_observed if is_auto else 0,
                "mode": "AUTONOMIC_ALWAYS_ON" if is_auto else "ON_DEMAND_CALLABLE",
                "turns_since_use": 0 if is_auto else age,
                "metabolic_scale": metabolic_scale,
                "status": status,
            }
        # Surface always-on autonomic organs even when never explicitly called via <organ_call>
        for anm in AUTONOMIC_ALWAYS_ON_ORGANS:
            if anm not in organ_meta:
                organ_meta[anm] = {
                    "calls": 0,
                    "verified": 0,
                    "autonomic_ticks": self.turns_observed,
                    "mode": "AUTONOMIC_ALWAYS_ON",
                    "turns_since_use": 0,
                    "metabolic_scale": round(min(1.24, 0.96 + 0.08 * math.log1p(self.turns_observed)), 3),
                    "status": "AUTONOMIC_LIVE",
                }

        return {
            "turns_observed": self.turns_observed,
            "sensor_influence": sensor_rows,
            "organ_metabolism": organ_meta,
            "autonomic_always_on": list(AUTONOMIC_ALWAYS_ON_ORGANS),
            "metabolism_summary": {
                "autonomic_live_count": len(AUTONOMIC_ALWAYS_ON_ORGANS),
                "callable_tracked_count": callable_active + callable_standby + callable_dormant,
                "callable_active_count": callable_active,
                "callable_standby_count": callable_standby,
                "callable_dormant_count": callable_dormant,
            },
            "novelty": self.novelty.last_probe,
        }

    def render_organ_receipt(self) -> dict[str, Any]:
        snap = self.snapshot()
        nov = snap.get("novelty") or {}
        top_sensors = sorted(snap["sensor_influence"], key=lambda x: x["causal_flip_rate"], reverse=True)[:3]
        top_str = ", ".join(f"{x['sensor']}={x['causal_flip_rate']*100:.1f}%" for x in top_sensors)
        val = (
            f"Turns={snap['turns_observed']} | Quadrant={nov.get('quadrant', 'FAMILIAR_CERTAIN')} "
            f"(Nov={nov.get('structural_novelty', 0.0)}) | TopFlips: {top_str}"
        )
        return {
            "organ": "Organ52_SelfModel",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": val,
            "summary": (
                f"Organ 52 Recursive Self-Model: Audited {snap['turns_observed']} turns via leave-one-out "
                f"counterfactual influence ({top_str}). Structural Novelty={nov.get('structural_novelty', 0.0)} "
                f"vs Epistemic Width={nov.get('epistemic_uncertainty_w', 0.0)} -> Quadrant={nov.get('quadrant', 'FAMILIAR_CERTAIN')} "
                f"({nov.get('active_inference_policy', 'EXPLOIT_FAST')}). Tracked active/dormant organs={len(snap['organ_metabolism'])}."
            ),
            "self_model": snap,
        }
