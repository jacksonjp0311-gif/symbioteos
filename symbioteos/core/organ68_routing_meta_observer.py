"""
SymbioteOS v40.0 Core Module: Organ 68 Routing Meta-Observer & Decision Timeline
=================================================================================
Pure CPU / zero GPU VRAM (< 0.3 ms per turn) meta-organ watching the routing
decisions themselves across all 67 organs and 3 physical silicon substrates:

  1. Explicit Decision Timeline (Fired + Suppressed):
       Records BOTH which organs fired and why (exact trigger, latency, score),
       AND which organs were deliberately suppressed and why (noise floor, no
       formal premise, calm invariant pass, Hop-0 already verified).
  2. Rolling Sheaf E-Pair Trajectory & Proactive Drift Detector:
       Tracks pairwise H^1 energies (GPU_CPU, GPU_NPU, CPU_NPU) across recent
       turns to separate single-turn variance from sustained multi-turn drift.
  3. Adaptive Routing Efficiency & Weight Feedback:
       Computes routing efficiency score and bounded per-organ routing weight
       multipliers ([0.70, 1.30]) from observed utility vs latency cost.
  4. Progressive-Disclosure UI Telemetry Bundle:
       Outputs exact payloads for the Cognitive Flow Topbar Ribbon, Mondrian
       Venn-Abers Calibration Dial (with Law 38 hysteresis band), Memory vs.
       Verified Provenance Badge, and proactive Sheaf Drift Toast.

Zero GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


class Organ68RoutingMetaObserver:
    """Organ 68: Watches routing efficiency, fired/suppressed choices, and E-pair trajectories."""

    def __init__(self, state_path: Path | None = None, max_history: int = 40) -> None:
        self.state_path = Path(state_path) if state_path else None
        self.max_history = int(max_history)
        self.turns_observed: int = 0
        self.e_pair_trajectory: list[dict[str, Any]] = []
        self.routing_weights: dict[str, float] = {}
        self.organ_efficiency: dict[str, dict[str, Any]] = {}
        self.last_timeline: dict[str, Any] = {}
        self.last_drift_alert: dict[str, Any] = {"active": False, "pair": "NONE", "message": ""}
        self._law38_cautious_latched: bool = False
        self._load()

    def _load(self) -> None:
        if not self.state_path or not self.state_path.is_file():
            return
        try:
            raw = json.loads(self.state_path.read_text(encoding="utf-8", errors="replace"))
            self.turns_observed = int(raw.get("turns_observed", 0))
            if isinstance(raw.get("e_pair_trajectory"), list):
                self.e_pair_trajectory = raw["e_pair_trajectory"][-self.max_history:]
            if isinstance(raw.get("routing_weights"), dict):
                self.routing_weights = {str(k): float(v) for k, v in raw["routing_weights"].items()}
            if isinstance(raw.get("organ_efficiency"), dict):
                self.organ_efficiency = raw["organ_efficiency"]
            if isinstance(raw.get("last_timeline"), dict):
                self.last_timeline = raw["last_timeline"]
            # v75.0 Homeostatic anti-saturation check: if legacy weights were rail-pegged at 1.25, re-normalize cleanly
            if self.routing_weights and all(abs(v - 1.25) < 1e-3 for v in self.routing_weights.values()):
                self._recenter_homeostatic_weights()
        except Exception:
            pass

    def _recenter_homeostatic_weights(self) -> None:
        """Zero-sum homeostatic normalization (mean=1.00, range [0.65, 1.35]) preventing flat 1.25 saturation."""
        if not self.organ_efficiency:
            self.routing_weights = {k: 1.0 for k in self.routing_weights}
            return
        rates: dict[str, float] = {}
        for nm, st in self.organ_efficiency.items():
            fires = max(1, int(st.get("fires", 0)))
            useful = int(st.get("useful", 0))
            penalties = int(st.get("penalties", 0))
            rates[nm] = (useful + 1.0) / (fires + 2.0) - 0.35 * (penalties / fires)
        vals = list(rates.values())
        mean_r = sum(vals) / len(vals)
        var_r = sum((v - mean_r) ** 2 for v in vals) / max(1, len(vals))
        std_r = var_r ** 0.5
        if std_r < 1e-6:
            self.routing_weights = {nm: 1.0 for nm in rates}
            return
        w_map: dict[str, float] = {}
        for nm, r in rates.items():
            z = (r - mean_r) / (std_r + 0.08)
            w_map[nm] = round(max(0.65, min(1.35, 1.0 + 0.20 * z)), 3)
        w_mean = sum(w_map.values()) / len(w_map)
        shift = 1.0 - w_mean
        self.routing_weights = {
            nm: round(max(0.65, min(1.35, w + shift)), 3)
            for nm, w in w_map.items()
        }

    def _save(self) -> None:
        if not self.state_path:
            return
        try:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "version": "40.0",
                "turns_observed": self.turns_observed,
                "e_pair_trajectory": self.e_pair_trajectory[-self.max_history:],
                "routing_weights": self.routing_weights,
                "organ_efficiency": self.organ_efficiency,
                "last_timeline": self.last_timeline,
                "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            }
            self.state_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception:
            pass

    def apply_law38_hysteresis(self, actuated_temp: float, *, domain: str = "GENERAL") -> dict[str, Any]:
        """
        v92.0 Adaptive Domain-Aware Law 38 Hysteresis:
          - EXPLORATORY / CREATIVE / CASUAL -> wider calm band [0.40, 0.46]
            (reduces false cautious latches when creative/exploratory tension is productive)
          - FACTUAL / FORMAL / MATH / SCIENCE / CODE -> tighter rigorous band [0.48, 0.52]
          - GENERAL (default) -> classic [0.46, 0.50]
        """
        t_val = float(actuated_temp)
        dom = str(domain or "GENERAL").strip().upper()
        if any(k in dom for k in ("EXPLOR", "CREAT", "CASUAL", "OPEN", "PHILOS")):
            lo, hi, mode = 0.40, 0.46, "EXPLORATORY_WIDE"
        elif any(k in dom for k in ("FACT", "FORMAL", "MATH", "SCI", "CODE", "PHYS", "MED", "CIRCUIT")):
            lo, hi, mode = 0.48, 0.52, "FORMAL_TIGHT"
        else:
            lo, hi, mode = 0.46, 0.50, "GENERAL_STANDARD"
        if not self._law38_cautious_latched and t_val < lo:
            self._law38_cautious_latched = True
        elif self._law38_cautious_latched and t_val >= hi:
            self._law38_cautious_latched = False
        return {
            "actuated_temp": round(t_val, 3),
            "cautious_latched": self._law38_cautious_latched,
            "band": f"[{lo:.2f}, {hi:.2f}]",
            "band_mode": mode,
            "posture": "CAUTIOUS_HYSTERESIS" if self._law38_cautious_latched else "CALM_FLOW",
        }

    def record_turn_decision(
        self,
        *,
        user_message: str,
        raw_p: float,
        cal_p: float,
        sheaf_verdict: str,
        typed_h1: dict[str, Any],
        ai_surprise: float,
        conformal_route: str,
        critic_verdict: str,
        law38_temp: float,
        law39_action: str,
        law39_suppressed_hop0: bool,
        any_organ_fired: bool,
        active_organ: str | None,
        verifier_status: str | None,
        rag_hits: list[dict[str, Any]] | None,
        rag_ambient_floor: float,
        rag_top_cos_raw: float,
        rag_suppressed_reason: str,
        mti_interrupted: bool,
        is_formal: bool,
        preflight: dict[str, Any] | None,
        turn_sha: str,
        agree_js: float | None = None,
        mean_entropy_bits: float | None = None,
        sheaf_energy: float | None = None,
        ssm_shift: float | None = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        self.turns_observed += 1
        pairs = (typed_h1 or {}).get("pairwise_energies") or {}
        e_gc = round(float(pairs.get("GPU_CPU", 0.0)), 4)
        e_gn = round(float(pairs.get("GPU_NPU", 0.0)), 4)
        e_cn = round(float(pairs.get("CPU_NPU", 0.0)), 4)
        h0 = round(float((typed_h1 or {}).get("h0_consensus", 1.0)), 4)
        _dom_h = "FORMAL" if is_formal else str((typed_h1 or {}).get("dominant_domain") or "GENERAL")
        hyst = self.apply_law38_hysteresis(law38_temp, domain=_dom_h)

        fired: list[dict[str, Any]] = []
        suppressed: list[dict[str, Any]] = []
        pf = preflight or {}

        # 1. Record 3-Way Concurrent Pre-Flight
        fired.append({
            "organ": "TriSpecies_PreFlight",
            "why": f"3-way concurrent GPU({pf.get('qwen4_emb_ms', 0)}ms) || CPU({pf.get('mamba_ms', 0)}ms) || NPU({pf.get('npu_ms', 0)}ms), saved {pf.get('overlap_saved_ms', 0)}ms",
            "status": "ACTIVE",
        })

        # 2. Record Primary Organ Dispatch vs Deliberate Suppression
        if any_organ_fired and active_organ:
            fired.append({
                "organ": str(active_organ),
                "why": f"Verified dispatch ({verifier_status or 'EXACT_VERIFIED'})" + (" via Law 35 MTI handoff" if mti_interrupted else ""),
                "status": str(verifier_status or "EXACT_VERIFIED"),
            })
        else:
            suppressed.append({
                "organ": "ExactMath_Logic_Organs",
                "why": "Suppressed (no formal math/code/tool premise detected)" if not is_formal else "Suppressed (no explicit verification tag needed)",
            })

        # 3. Record Organ 65 Ambient Hybrid RAG Decision
        rhits = rag_hits or []
        if rhits:
            top0 = rhits[0]
            fired.append({
                "organ": "Organ65_HybridRAG",
                "why": f"Grounded {len(rhits)} local hit(s): top {top0.get('path', 'doc')}#L{top0.get('line_start', 1)} (cos={top0.get('dense_cos', 0)}) >= {rag_ambient_floor}",
                "status": "GROUNDED",
            })
        else:
            why_rag = rag_suppressed_reason or (
                f"Suppressed (top cos {rag_top_cos_raw:.2f} < {rag_ambient_floor:.2f} ambient noise floor)"
                if rag_top_cos_raw > 0.0
                else "Suppressed (casual/short turn or zero relevant workspace matches)"
            )
            suppressed.append({"organ": "Organ65_HybridRAG", "why": why_rag})

        # 4. Record Organ 66 Closed-Loop Critic Decision
        if critic_verdict != "CERTIFIED":
            fired.append({
                "organ": "Organ66_ClosedLoopCritic",
                "why": f"Intervened ({critic_verdict}): H^1={typed_h1.get('h1_class', 'HARMONIC')}, S={ai_surprise:.2f}, route={conformal_route}",
                "status": str(critic_verdict),
            })
        else:
            suppressed.append({
                "organ": "Organ66_RepairModulation",
                "why": f"Suppressed (draft passed all 6 invariants; H^0={h0:.2f}, S={ai_surprise:.2f})",
            })

        # 5. Record Law 39 Inquiry Posture & Organ 71 7-Cell Relative Sheaf / Split-Sign ICA Concepts
        if law39_suppressed_hop0:
            suppressed.append({
                "organ": "Law39_IntentClarify",
                "why": "Suppressed (Hop-0 verified organ already executed cleanly)",
            })
        elif law39_action != "DIRECT_FLOW":
            fired.append({
                "organ": "Organ60_Law39Inquiry",
                "why": f"Posture {law39_action} active",
                "status": law39_action,
            })

        rel_sheaf = (typed_h1 or {}).get("relative_sheaf") or {}
        dec_ica = ((typed_h1 or {}).get("decorrelated_sheaf_ica") or {}).get("ica_microscope") or {}
        gc_bilin = dec_ica.get("bilinear_gpu_cpu") or {}
        gn_bilin = dec_ica.get("bilinear_gpu_npu") or {}
        top_named_conflicts = [
            p.get("named_pair") or p.get("pair")
            for p in ((gc_bilin.get("top_conflicts") or [])[:2] + (gn_bilin.get("top_conflicts") or [])[:1])
            if isinstance(p, dict)
        ]
        top_named_harmonics = [
            p.get("named_pair") or p.get("pair")
            for p in ((gc_bilin.get("top_harmonics") or [])[:2] + (gn_bilin.get("top_harmonics") or [])[:1])
            if isinstance(p, dict)
        ]
        if rel_sheaf:
            reg_rel = str(rel_sheaf.get("relative_regime", "HARMONIC_GROUNDED"))
            e_rel = float(rel_sheaf.get("e_rel_ratio", 0.0))
            pair_note = (
                f" | Conflicts: {', '.join(top_named_conflicts[:2])}"
                if top_named_conflicts
                else (f" | Harmonics: {', '.join(top_named_harmonics[:2])}" if top_named_harmonics else "")
            )
            fired.append({
                "organ": "Organ71_RelativeSheaf_ICA",
                "why": (
                    f"7-Cell H^1(X, A_GPU)={reg_rel} (E_rel={e_rel:.2f}, "
                    f"E_int={rel_sheaf.get('e_internal_gpu', 0):.3f}, E_cross={rel_sheaf.get('e_cross_boundary', 0):.3f}, "
                    f"dom={rel_sheaf.get('domain', 'GEN')}){pair_note}"
                ),
                "status": "WARN" if rel_sheaf.get("hallucination_risk_flag") else "ACTIVE",
            })

        # 6. Provenance classification (Organ-Verified vs RAG-Grounded vs Training Memory)
        if any_organ_fired and active_organ and str(verifier_status) == "EXACT_VERIFIED":
            provenance = {
                "kind": "ORGAN_VERIFIED",
                "label": f"Verified: {active_organ}",
                "source": str(active_organ),
                "sha": str(turn_sha)[:12],
                "detail": f"Backed by exact CPU/NPU organ receipt ({active_organ}, sha={str(turn_sha)[:12]}).",
            }
        elif rhits:
            top0 = rhits[0]
            provenance = {
                "kind": "RAG_GROUNDED",
                "label": f"Local RAG: {top0.get('path', 'workspace')}",
                "source": f"{top0.get('path', 'workspace')}#L{top0.get('line_start', 1)}",
                "sha": str(top0.get("sha12", turn_sha))[:12],
                "detail": f"Grounded via Organ 65 Hybrid RAG ({len(rhits)} chunk(s), cos={top0.get('dense_cos', 0)}, sha={str(top0.get('sha12', ''))[:12]}).",
            }
        else:
            provenance = {
                "kind": "TRAINING_MEMORY",
                "label": "Training Memory",
                "source": "Qwen4-35B + Mamba-370M",
                "sha": str(turn_sha)[:12],
                "detail": "Generated from local model weights without an explicit deterministic organ receipt.",
            }

        # 7. Update E-Pair Sheaf & 4-Channel Telemetry Trajectory & Check Multi-Turn Drift
        point = {
            "t": self.turns_observed,
            "ts": time.strftime("%H:%M:%S"),
            "gpu_cpu": e_gc,
            "gpu_npu": e_gn,
            "cpu_npu": e_cn,
            "h0": h0,
            "agree": round(float(agree_js if agree_js is not None else h0), 4),
            "entropy_bits": round(float(mean_entropy_bits if mean_entropy_bits is not None else 0.0), 4),
            "sheaf_e": round(float(sheaf_energy if sheaf_energy is not None else max(e_gc, e_gn, e_cn)), 4),
            "ssm_shift": round(float(ssm_shift if ssm_shift is not None else 0.0), 4),
            "raw_p": round(float(raw_p), 4),
            "cal_p": round(float(cal_p), 4),
            "gap": round(float(raw_p) - float(cal_p), 4),
            "verdict": str(sheaf_verdict),
            "sha": str(turn_sha)[:12],
        }
        self.e_pair_trajectory.append(point)
        if len(self.e_pair_trajectory) > self.max_history:
            self.e_pair_trajectory = self.e_pair_trajectory[-self.max_history:]

        drift_alert = self._evaluate_e_pair_drift()
        self.last_drift_alert = drift_alert

        # 8. Update Per-Organ Adaptive Routing Weights (v75.0 homeostatic utility feedback, never rail-pegs at 1.25!)
        for item in fired:
            nm = item["organ"]
            st = self.organ_efficiency.setdefault(nm, {"fires": 0, "useful": 0, "penalties": 0})
            st["fires"] = int(st.get("fires", 0)) + 1
            item_st = str(item.get("status") or "").upper()
            if item_st in ("EXEC_FAIL", "UNSAT", "WARN", "REPAIR_REQUIRED"):
                st["penalties"] = int(st.get("penalties", 0)) + 1
            else:
                st["useful"] = int(st.get("useful", 0)) + 1
        self._recenter_homeostatic_weights()

        eff_score = round(
            min(1.0, (len(fired) + 0.5 * len(suppressed)) / max(1.0, len(fired) + len(suppressed))),
            3,
        )

        # 9. Build Mondrian Calibration Dial & Cognitive Flow Ribbon Bundle
        gap = round(float(raw_p) - float(cal_p), 4)
        cal_dial = {
            "raw_p": round(float(raw_p), 4),
            "cal_p": round(float(cal_p), 4),
            "overconf_gap": gap,
            "overconf_warning": bool(gap >= 0.14),
            "law38": hyst,
            "law39_posture": "DIRECT_FLOW" if law39_suppressed_hop0 else str(law39_action),
        }
        sw = (typed_h1 or {}).get("species_weights") or {"gpu": 0.333, "cpu": 0.333, "npu": 0.333}
        sd_flag = bool((typed_h1 or {}).get("sentinel_dissent", False))
        sd_note = str((typed_h1 or {}).get("sentinel_dissent_note", ""))
        rel_lbl = str(rel_sheaf.get("relative_regime", "HARMONIC_GROUNDED")) if rel_sheaf else "HARMONIC_GROUNDED"
        flow_ribbon = {
            "h0": h0,
            "h1_class": str((typed_h1 or {}).get("h1_class", "HARMONIC")),
            "relative_regime": rel_lbl,
            "e_rel_ratio": float(rel_sheaf.get("e_rel_ratio", 0.0)) if rel_sheaf else 0.0,
            "domain": str((typed_h1 or {}).get("domain", "GENERAL_ANALYTICAL")),
            "dominant_edge": str((typed_h1 or {}).get("dominant_edge", "NONE")),
            "e_pairs": {"GPU_CPU": e_gc, "GPU_NPU": e_gn, "CPU_NPU": e_cn},
            "species_weights": sw,
            "sentinel_dissent": sd_flag,
            "sentinel_dissent_note": sd_note,
            "tooltip": (
                f"Sheaf {typed_h1.get('h1_class', 'HARMONIC')} / {rel_lbl} (H^0={h0:.2f}) | "
                f"GPU-CPU={e_gc:.2f} · GPU-NPU={e_gn:.2f} · CPU-NPU={e_cn:.2f} | "
                f"Weights G={sw.get('gpu', 0.33)}/C={sw.get('cpu', 0.33)}/N={sw.get('npu', 0.33)} ({(typed_h1 or {}).get('domain', 'GEN')}) | "
                f"Route={conformal_route} · Law38={hyst['posture']}"
            ),
        }

        self.last_timeline = {
            "ok": True,
            "organ": "Organ68_RoutingMetaObserver",
            "turn": self.turns_observed,
            "prompt_preview": str(user_message or "")[:72],
            "fired": fired,
            "suppressed": suppressed,
            "provenance": provenance,
            "calibration_dial": cal_dial,
            "flow_ribbon": flow_ribbon,
            "relative_sheaf": rel_sheaf or None,
            "ica_concept_pairs": {
                "top_conflicts": top_named_conflicts,
                "top_harmonics": top_named_harmonics,
            },
            "drift_alert": drift_alert,
            "routing_efficiency": eff_score,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "turn_sha": str(turn_sha)[:12],
        }
        self._save()
        return self.last_timeline

    def _evaluate_e_pair_drift(self) -> dict[str, Any]:
        tr = self.e_pair_trajectory
        if len(tr) < 4:
            return {"active": False, "pair": "NONE", "slope": 0.0, "recent_mean": 0.0, "message": ""}
        recent = tr[-3:]
        prev = tr[-6:-3] if len(tr) >= 6 else tr[:-3]
        best_pair = "NONE"
        best_mean = 0.0
        best_slope = 0.0
        for key, label in (("gpu_cpu", "GPU_CPU"), ("cpu_npu", "CPU_NPU"), ("gpu_npu", "GPU_NPU")):
            r_mean = sum(float(x.get(key, 0.0)) for x in recent) / len(recent)
            p_mean = sum(float(x.get(key, 0.0)) for x in prev) / max(1, len(prev))
            slope = r_mean - p_mean
            if r_mean > best_mean:
                best_mean = r_mean
                best_slope = slope
                best_pair = label
        active = bool((best_mean >= 0.28 and best_slope >= 0.08) or best_mean >= 0.55)
        msg = (
            f"Cognitive Drift Detected ({best_pair}={best_mean:.2f}, slope={best_slope:+.2f}): substrates diverging across recent turns."
            if active
            else ""
        )
        return {
            "active": active,
            "pair": best_pair if active else "NONE",
            "recent_mean": round(best_mean, 4),
            "slope": round(best_slope, 4),
            "message": msg,
        }

    def snapshot(self) -> dict[str, Any]:
        return {
            "ok": True,
            "organ": "Organ68_RoutingMetaObserver",
            "gpu_vram_mb": 0.0,
            "turns_observed": self.turns_observed,
            "routing_weights": dict(self.routing_weights),
            "last_timeline": self.last_timeline,
            "drift_alert": self.last_drift_alert,
            "e_pair_trajectory": self.e_pair_trajectory[-28:],
        }

    def format_audit_summary(self) -> str:
        s = self.snapshot()
        lt = s.get("last_timeline") or {}
        fired_names = ", ".join(x.get("organ", "") for x in (lt.get("fired") or [])) or "none"
        supp_names = ", ".join(x.get("organ", "") for x in (lt.get("suppressed") or [])) or "none"
        prov = (lt.get("provenance") or {}).get("label", "READY")
        dr = s.get("drift_alert") or {}
        return (
            f"Organ 68 Routing Meta-Observer (0.0 MB GPU VRAM): turns_observed={s['turns_observed']}, "
            f"efficiency={lt.get('routing_efficiency', 1.0)}, provenance={prov}, "
            f"last_fired=[{fired_names}], last_suppressed=[{supp_names}], "
            f"e_pair_drift={'ALERT:' + str(dr.get('pair')) if dr.get('active') else 'CALM'}."
        )
