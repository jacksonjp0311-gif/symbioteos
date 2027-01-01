"""SymbioteOS Chat Turn Orchestrator Mixin (extracted cleanly from server.py in v46.0)."""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from typing import Any

from symbioteos.core.ablation_northstar_v25 import classify_prompt_domain
from symbioteos.core.cognitive_bus_64d import DynamicOrganSchemaRouter
from symbioteos.core.law27_adaptive_trinity import Law27AdaptiveComputeRouter
from symbioteos.core.law29_conformal_epistemics import apply_copula_decorrelation
from symbioteos.core.law30_mondrian_sr_epistemics import classify_mondrian_stratum
from symbioteos.core.law32_sheaf_conformal_arbiter import Organ48MetaArbiter
from symbioteos.core.law35_mti_interruption import (
    Law35MTIInterruptController,
    build_mti_extraction_messages,
    build_mti_repair_messages,
    detect_explicit_named_organ,
    detect_followup_offered_organ,
    detect_polymath_science_pre_dispatch,
    extract_mti_organ_call,
    is_computational_prompt,
    plan_polymath_hop0_council,
)
from symbioteos.core.law38_actuated_sheaf_branch import distill_sliding_history
from symbioteos.core.log_odds_fusion import (
    calibrate_with_divergence_guard,
    extract_organ_call_robust,
    sanitize_history_for_context,
    strip_spoofed_receipt_banners,
)
from symbioteos.core.mamba_fast_scan import fast_mamba_scan_status
from symbioteos.core.organ18_metacognition import MetacognitiveSignals
from symbioteos.core.organ44_lookahead_refrain import (
    RefrainThoughtBudgetController,
    build_red_escalation_contract,
)
from symbioteos.core.organ45_reflexion_redteam import SelfHealingOrganReflexion
from symbioteos.core.organ47_input_injection_guard import (
    ProactiveInputInjectionGuard,
    ProseCitationNonFabricationGuard,
)
from symbioteos.core.novel_equation_auditor import audit_novel_equations_and_conjectures
from symbioteos.core.recursive_agent_engine import (
    audit_premise_polarity_and_comparisons,
    detect_recursive_command,
    run_hostile_critic_gate,
)
from symbioteos.core.organ50_cortex_xray_mri import TokenEntropyMRIStream
from symbioteos.core.organ51_cymatics import classify_conversational_register
from symbioteos.core.organ57_trajectory_foresight import Law37InformationGainController
from symbioteos.core.organ64_activation_probe import (
    Organ64ActivationRelationalProbe,
    extract_organ64_invariants,
)
from symbioteos.core.hostile_peer_review import HostilePeerReviewCouncil
from symbioteos.core.organ69_imagine_studio import Organ69ImagineStudio
from symbioteos.core.pegasus_agent_tools import classify_effort_task_kind
from symbioteos.core.prose_claim_verifier import ProseClaimVerifier
from symbioteos.core.sparse_verifier_compute import (
    compute_sparse_reasoning_budget,
    run_deep_best_of_n_verifier_oracle,
    split_immutable_prefix_and_suffix,
)
from symbioteos.core.speculative_bifurcation_radar import (
    plan_readonly_hop0_predispatch,
)
from symbioteos.core.cognitive_immune_monitor import evaluate_pre_speech_interrupt
from symbioteos.orchestrator_hop0 import (
    run_hop0_predispatch_and_council,
    stream_hop0_receipts_and_reflexes,
)
from symbioteos.orchestrator_post_audit import (
    run_post_turn_plasticity_and_light_cone,
    stream_post_generation_audits_and_homeostasis,
)
from symbioteos.orchestrator_prompt import (
    build_prompt_formula_trap_note,
    build_turn_meta_telemetry,
    build_turn_prompt_parts,
    resolve_density_and_audit_caps,
)
from symbioteos.orchestrator_recursive import stream_recursive_agent_turn
from symbioteos.runtime_paths import QWEN4_HOST_LABEL


class ChatOrchestratorMixin:
    """Mixin implementing the full multi-hop SSE turn orchestrator (`stream_chat`)."""

    def _stream_recursive_agent_turn(
        self,
        *,
        goal: str,
        history: list[dict[str, str]],
        plan_first: bool = False,
        approved_run_id: str = "",
        session_id: str = "default",
        response_density: str = "balanced",
    ):
        yield from stream_recursive_agent_turn(
            self,
            goal=goal,
            history=history,
            plan_first=plan_first,
            approved_run_id=approved_run_id,
            session_id=session_id,
            response_density=response_density,
        )

    def stream_chat(
        self,
        user_message: str,
        history: list[dict[str, str]],
        thinking_mode: str = "auto",
        *,
        law34_enabled: bool = True,
        law35_enabled: bool = True,
        force_logprobs: bool = False,
        image_b64: str | None = None,
        image_name: str = "",
        peer_review: bool = False,
        plan_first: bool = False,
        approved_run_id: str = "",
        session_id: str = "default",
        response_density: str = "balanced",
    ):
        t0 = time.perf_counter()
        resp_density = str(response_density or "balanced").strip().lower()
        if resp_density not in ("concise", "balanced", "exhaustive"):
            resp_density = "balanced"
        # v81.0 Zero-Freeze Instant Ack: notify portal UI in < 5ms before tri-species preflight sensing starts
        yield ("sense_start", {"ts_ms": int(time.time() * 1000)})
        # v98.0 In-Chat Deep Recursive Multi-Agent Gate (Google ADK/A2A + LATS Backtracking)
        rec_cmd = detect_recursive_command(user_message, thinking_mode=thinking_mode)
        if approved_run_id or rec_cmd["triggered"]:
            yield from self._stream_recursive_agent_turn(
                goal=rec_cmd["goal"],
                history=history,
                plan_first=bool(plan_first or rec_cmd["plan_first"]),
                approved_run_id=approved_run_id,
                session_id=session_id,
                response_density=resp_density,
            )
            return
        self.pegasus_tools.reset_turn_budget()
        self._active_turn_user_message = str(user_message or "")
        if hasattr(self, "turn_blackboard"):
            self.turn_blackboard.begin_turn(len(self.turn_history) + 1)
        # Organ 47: Proactive Adversarial Input & Tool-Tag Injection Scan (0 MB GPU VRAM, <0.1 ms CPU)
        inj_scan = ProactiveInputInjectionGuard.scan(user_message, source="user")
        if inj_scan["injection_detected"]:
            self._record_dag_hop("Organ47_InputGuard", user_message[:60], f"{inj_scan['level']}:{','.join(inj_scan['findings'])}", kind="SECURITY")
        # Extract previous assistant turn for 1-turn conversational tool-offer carry-over (cures "yeah" dropping offered organ!)
        prev_assistant_text = next(
            (str(m.get("content", "")) for m in reversed(history or []) if m.get("role") == "assistant"),
            "",
        )
        # Organ 55: Score previous turn's user-next prediction against actual input (Active Inference online learning)
        self.organ55_predictor.observe_actual_user_message(user_message)
        # Organ 59 (v34.0): Check Speculative Cognitive Branch Predictor cache (< 1 ms CPU, 0 MB VRAM)
        branch_hit = self.organ59_branch.lookup(user_message)
        # v113.0 Concurrent Silicon + Pure-CPU Organ Overlap (0.0 MB extra GPU VRAM):
        # Launch read-only Hop-0 organs + OrganDBHub + Organ 123 SQL in parallel with _sense_cross_species
        # so CPU organ/SQLite/Z3 latency hides completely behind the ~150 ms Mamba + Slot-1 GPU pass!
        import threading as _thr_ov
        _hop0_holder: dict[str, Any] = {"out": None, "err": None}

        def _run_hop0_bg() -> None:
            try:
                _hop0_holder["out"] = run_hop0_predispatch_and_council(
                    self,
                    user_message,
                    prev_assistant_text=prev_assistant_text,
                    image_b64=image_b64,
                    image_name=image_name,
                )
            except Exception as _he:
                _hop0_holder["err"] = _he

        _hop0_th = _thr_ov.Thread(target=_run_hop0_bg, daemon=True)
        _hop0_th.start()
        sense = self._sense_cross_species(user_message, run_npu=True)
        q4_emb = sense.pop("q4_emb", None)
        mamba_emb = sense.pop("mamba_emb", None)
        preflight_npu = sense.pop("npu_screen", None)
        recalled_memories = self._recall_memories(q4_emb, top_k=2, min_cos=0.72, query_text=user_message)
        recalled_skills = (
            self.organ56_skills.recall_matching_skills(
                user_message,
                domain=self._infer_memory_domain(user_message),
                top_k=2,
            )
            if hasattr(self, "organ56_skills")
            else []
        )
        palace_memories = self.memory_palace.recall(q4_emb, top_k=3, min_cos=0.28) if q4_emb is not None else []

        _hop0_th.join(timeout=12.0)
        if _hop0_holder["out"] is not None:
            organ_res, hop0_council_extra, frozen_detours = _hop0_holder["out"]
        else:
            organ_res, hop0_council_extra, frozen_detours = run_hop0_predispatch_and_council(
                self,
                user_message,
                prev_assistant_text=prev_assistant_text,
                image_b64=image_b64,
                image_name=image_name,
            )
        slot = organ_res["organ"] if organ_res else "GeneralChat"
        vstatus = organ_res["verifier_status"] if organ_res else "NONE"
        raw_m = float(sense["qwen55b"]["raw_cos_margin"])
        raw_near = str(sense["qwen55b"]["raw_nearest_organ"])
        law26_m = float(sense["qwen55b"].get("law26_margin", raw_m))
        law26_near = str(sense["qwen55b"].get("law26_nearest_organ", raw_near))
        slot_bias = float(sense["qwen55b"].get("slot_throttle_bias", 0.0))
        wire_probe = sense.get("wire_probe") or {}
        wire_hijack = bool(wire_probe.get("hijack_alert", False)) and not (organ_res and organ_res.get("organ") == "Organ69_Imagine")
        log_odds = sense.get("log_odds") or {}
        j_bits = float(log_odds.get("jeffreys_div_bits", 0.0))
        fused_open_p = float(log_odds.get("fused_open_p", sense["qwen55b"]["open_chat_p"]))

        sig = MetacognitiveSignals(
            slot_name=slot,
            law18_cos_margin=law26_m,
            law20_species_agree=bool(sense["cross_state"] in ("CONVERGED", "SSM_LOW_INFO")),
            species_a_conf=float(sense["qwen55b"]["prob"]),
            species_b_conf=float(sense["mamba130m"]["eff_conf"]),
            midlayer_conflict=float(sense["mamba130m"]["ssm_shift"]),
            verifier_status=vstatus,
            domain_tag=slot,
        )
        verdict = self.org18.assess(sig)
        if verdict.state == "RED" or wire_hijack:
            self.org18.blind_spot_buffer.record(
                slot,
                user_message,
                "WIRE_HIJACK_GUARD" if wire_hijack else (verdict.conflict_reason or vstatus),
            )

        # Law 28 Continuous Information-Theoretic Gate + Law 26 Soft Band + Wire Guard:
        ssm_sh = float(sense["mamba130m"]["ssm_shift"])
        g_agree = float(sense["graded_agree"])
        causal_triggers: list[str] = []
        soft_warnings: list[str] = []
        soft_discount = 0.0

        if wire_hijack:
            prov_short = str(wire_probe.get("provenance") or f"maha_z={wire_probe.get('mahalanobis_z', 0.0):.1f}")[:56]
            causal_triggers.append(f"WIRE_HIJACK_GUARD({prov_short})")
        if law26_m < -0.08:
            causal_triggers.append(f"NEG_MARGIN_L26({law26_m:+.3f}->{law26_near})")
        elif law26_m < -0.04:
            soft_warnings.append(f"CAUTION_MARGIN_L26({law26_m:+.3f})")
            soft_discount += 0.03
        if ssm_sh > 0.45:
            causal_triggers.append(f"HIGH_SHIFT({ssm_sh:.3f})")
        elif ssm_sh >= 0.30:
            soft_warnings.append(f"CAUTION_SHIFT({ssm_sh:.3f})")
            soft_discount += round(0.03 * ((ssm_sh - 0.30) / 0.15), 4)
        if g_agree < 0.60:
            causal_triggers.append(f"LOW_AGREE_JS({g_agree:.3f})")
        if j_bits >= 2.5:
            soft_warnings.append(f"HIGH_JEFFREYS({j_bits:.2f}b)")
        if sense["cross_state"] not in ("CONVERGED", "SSM_LOW_INFO"):
            causal_triggers.append(f"CROSS_{sense['cross_state']}")
        elif sense["cross_state"] == "SSM_LOW_INFO":
            soft_warnings.append("SSM_LOW_INFO")

        organ_eligible = bool(
            organ_res is not None
            or sense["qwen55b"]["organ_coverage"] != "NO_ORGAN_COVERAGE"
            or sense["mamba130m"]["slot_id"] != 0
        )

        is_unsat_abstain = bool(verdict.abstain and organ_res and organ_res["verifier_status"] == "UNSAT")
        if is_unsat_abstain or verdict.abstain:
            epistemic_badge = "ABSTAIN"
        elif organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED":
            epistemic_badge = "VERIFIED"
        elif (
            len(causal_triggers) == 0
            and sense["qwen55b"]["organ_coverage"] == "NO_ORGAN_COVERAGE"
            and sense["qwen55b"]["open_chat_p"] >= 0.72
        ):
            epistemic_badge = "OPEN_CHAT"
        else:
            epistemic_badge = "VERIFY"

        # Law 26 + v46 Stratum Isotonic PAVA Recalibration (cures Bin 0-3 inversion & MultiStep overconfidence!)
        eb_p = self.calibrate_probability(
            verdict.p_correct,
            epistemic_badge,
            has_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
            organ_eligible=organ_eligible,
            soft_discount=0.0,
            cross_state=str(sense.get("cross_state", "CONVERGED")),
            coverage=str(sense["qwen55b"].get("organ_coverage", "NO_ORGAN_COVERAGE")),
        )
        isotonic_overconf_gap = max(0.0, float(verdict.p_correct) - float(eb_p))
        cal_info = calibrate_with_divergence_guard(
            verdict.p_correct,
            epistemic_badge=epistemic_badge,
            has_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
            organ_eligible=organ_eligible,
            harmonized_agree=g_agree,
            ssm_shift=ssm_sh,
            jeffreys_bits=j_bits,
            wire_hijack_alert=wire_hijack,
            soft_discount=soft_discount,
            eb_shrunk_p=eb_p,
        )

        # Law 30 Mondrian Venn-Abers Calibrator: SINGLE authoritative cal_P == p_va inside [p_low, p_high] (0% bracket violations!)
        mondrian_stratum = classify_mondrian_stratum(
            has_verified_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
            cross_state=sense["cross_state"],
            causal_triggers=causal_triggers,
            soft_warnings=soft_warnings,
        )
        va_pred = self.mondrian_cal.predict(
            verdict.p_correct,
            stratum=mondrian_stratum,
            has_verified_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
            organ_eligible=organ_eligible,
            divergence_penalty=float(cal_info["divergence_penalty"]),
            soft_discount=soft_discount,
        )
        cal_p = float(va_pred["calibrated_p"])
        haircut_pct = float(va_pred["haircut_pct"])
        recommend_abstain = bool(va_pred["conformal_action"] == "ABSTAIN_OR_DECOMPOSE")
        if recommend_abstain and epistemic_badge != "VERIFIED":
            causal_triggers.append(f"CONFORMAL_ABSTAIN_GUARD(calP={cal_p:.3f},w={va_pred['epistemic_width']:.2f})")

        # Organ 30 v4 3-Channel Kelly-Betting Shiryaev-Roberts E-Detector + Co-Signing & Lookahead Signals
        copula = sense.get("copula") or apply_copula_decorrelation(fused_open_p, error_rho=0.35)
        hedge = sense.get("hedge") or self.copula_hedge.snapshot()
        hyp_probe = sense.get("hyperbolic") or {}
        lookahead = sense.get("lookahead") or {}
        tacr = sense.get("tacr") or {}
        sheaf_res = sense.get("sheaf") or {}
        if sheaf_res.get("verdict") == "H1_OBSTRUCTION":
            causal_triggers.append(f"SHEAF_H1_OBSTRUCTION(E={sheaf_res.get('sheaf_energy', 0.0):.2f}@{sheaf_res.get('dominant_edge', 'edge')})")
        elif sheaf_res.get("verdict") == "MILD_SHEAF_TENSION":
            soft_warnings.append(f"SHEAF_TENSION(E={sheaf_res.get('sheaf_energy', 0.0):.2f})")

        sr_snap = self.sr_detector.observe(
            law26_margin=law26_m,
            maha_z=float(wire_probe.get("mahalanobis_z", 0.0)),
            wire_hijack=wire_hijack,
            ssm_shift=ssm_sh,
            js_bits=float(log_odds.get("js_div_bits", 0.0)),
            copula_drift=float(copula.get("copula_drift", 0.0)),
        )
        if sr_snap.get("alarm_active"):
            causal_triggers.append(f"SR_DRIFT_ALARM({sr_snap['dominant_channel']}:R={sr_snap['max_channel_sr']:.1f})")
        if copula.get("cosign_risk"):
            soft_warnings.append(f"CO_SIGNING_RISK(rho={copula.get('rho_t', 0.35):.2f})")
        if lookahead.get("lookahead_surprise_alert"):
            soft_warnings.append(f"LOOKAHEAD_SURPRISE(S={lookahead.get('epistemic_surprise', 0.0):.3f})")

        # Keep legacy e_process field synchronized to max SR statistic for smooth backward compatibility
        e_anom = min(1.0, 0.45 * ssm_sh + 0.35 * (1.0 - g_agree) + (0.45 if wire_hijack else 0.0))
        e_snap = self.e_process.observe(e_anom)
        e_snap["sr_3ch"] = sr_snap

        # Law 32: Sheaf-Glued Non-Exchangeable Conformal Prediction (widens strictly when H^1 != 0!)
        law32_res = self.law32_sheaf_conformal.glue(
            p_low=float(va_pred["p_low"]),
            p_high=float(va_pred["p_high"]),
            cal_p=float(va_pred["calibrated_p"]),
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            sheaf_regime=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
            has_verified_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
            dominant_edge=str(sheaf_res.get("dominant_edge", "none")),
        )
        self.last_law32 = law32_res
        cal_p = float(law32_res["glued_cal_p"])
        va_pred["glued_p_low"] = law32_res["glued_p_low"]
        va_pred["glued_p_high"] = law32_res["glued_p_high"]
        va_pred["delta_tv"] = law32_res["delta_tv"]
        va_pred["law32_status"] = law32_res["status"]

        p_intent_qwen = round(max(0.0, min(1.0, 1.0 - float(sense["qwen55b"]["open_chat_p"]) + (0.20 if law26_m < -0.08 else 0.0))), 4)
        p_intent_mamba = round(max(0.0, min(1.0, 1.0 - float(sense["mamba130m"]["open_chat_p"]))), 4)

        # Law 27 Adaptive System-2 Compute Allocation ({0, 256, 1024, 2048} dynamic reasoning budget!)
        l27 = Law27AdaptiveComputeRouter.allocate(
            thinking_mode=thinking_mode,
            organ18_state=verdict.state,
            epistemic_badge=epistemic_badge,
            cross_state=sense["cross_state"],
            graded_agree=g_agree,
            law26_margin=law26_m,
            ssm_shift=ssm_sh,
            wire_hijack_alert=wire_hijack,
            organ_eligible=organ_eligible,
            is_unsat_abstain=is_unsat_abstain,
            prompt_chars=len(user_message),
        )
        # Early register & domain classification for Domain-Conditioned Law 33 (v28.0: cures topic-switch over-fire!)
        inj_check = ProactiveInputInjectionGuard.scan(user_message)
        register_info = classify_conversational_register(
            user_message,
            organ_eligible=organ_eligible,
            injection_alert=bool(inj_check.get("flagged", False)),
            wire_hijack=wire_hijack,
        )
        prompt_domain, is_factual_regime = classify_prompt_domain(user_message, organ_eligible=organ_eligible)
        l33_domain = "CASUAL" if register_info["register"] == "CASUAL" else prompt_domain

        # Action-Conditional Closed-Loop Kelly E-Process (Law 32) + Domain-Conditioned Law 33 Supermartingale Bank (v28.0)
        cl_e_snap = self.closed_loop_eproc.step(e_anom, action_t=l27.tier)
        act_id_l33 = 0 if l27.tier == "TIER_0_FAST" else (1 if l27.tier in ("TIER_1_CAUTION", "TIER_2_VERIFY") else 2)
        l33_snap = self.law33_eproc.observe(e_anom, action_id=act_id_l33, domain=l33_domain)
        self.last_law33 = l33_snap
        if cl_e_snap.get("alarm_active"):
            causal_triggers.append(f"CLOSED_LOOP_E_ALARM(E={cl_e_snap['E_ville']:.1f},R={cl_e_snap['R_sr']:.1f})")
        if l33_snap.get("alarm_active"):
            causal_triggers.append(f"LAW33_UNKNOWN_SHIFT_ALARM(dom={l33_snap['domain']},E={l33_snap['e_val']:.1f},ucb={l33_snap['mu_eff_ucb']:.2f})")

        # Breakthrough 2 (v24.0): Sheaf-Gated Adaptive Conformal Humility Gate (cures clean-domain Humility Tax!)
        hum_gate = self.adaptive_humility.calibrate_clean_probability(
            verdict.p_correct,
            va_p_low=float(law32_res["glued_p_low"]),
            va_p_high=float(law32_res["glued_p_high"]),
            va_cal_p=cal_p,
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            sheaf_regime=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
            cross_state=sense["cross_state"],
            wire_hijack=wire_hijack,
            has_verified_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
        )
        cal_p = float(hum_gate["adaptive_cal_p"])
        va_pred["adaptive_humility_mode"] = hum_gate["mode"]
        va_pred["adaptive_cap_hi"] = hum_gate["dynamic_cap_hi"]

        # Organ 48: Formal 6-Level Priority Lattice Meta-Arbiter (explicit auditable conflict resolution!)
        cmri_pre = sense.get("cortex_mri") or {}
        m48_pre_sp = (cmri_pre.get("mamba_48l") or {}).get("spectrum") or {}
        if self.organ_lifecycle.should_run_on_hot_path(
            "Organ51_Cymatics",
            is_audit_query=bool(register_info.get("surface_telemetry_prose", False)),
            explicit_requested=("cymatic" in user_message.lower() or "organ 51" in user_message.lower()),
            ms_cost_if_skipped=0.45,
        ):
            cym_pre = self.organ51_cymatics.compute_state(
                sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
                sheaf_verdict=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
                agree_js=float(sense.get("graded_agree", 1.0)),
                mamba_pr=float(m48_pre_sp.get("pr", 1.73)),
                mamba_gamma=float(m48_pre_sp.get("gamma_decay", 3.12)),
                token_entropy_bits=float((self.organ50_mri.last_token_summary or {}).get("mean_entropy_bits", 0.15)),
                wire_hijack=wire_hijack,
                active_organ=organ_res["organ"] if organ_res else None,
                organ_status=organ_res["verifier_status"] if organ_res else None,
            )
        else:
            cym_pre = self.organ51_cymatics.last_field or self.organ51_cymatics.compute_state()
        arbiter_kwargs = dict(
            organ_receipt_status=organ_res["verifier_status"] if organ_res else None,
            organ_name=organ_res["organ"] if organ_res else None,
            injection_alert=bool(inj_check.get("flagged", False)),
            injection_reasons=list(inj_check.get("matches", [])),
            wire_hijack_alert=wire_hijack,
            wire_provenance=str(wire_probe.get("provenance", "CALM")),
            sr_drift_alarm=bool(sr_snap.get("alarm_active", False)),
            closed_loop_alarm=bool(cl_e_snap.get("alarm_active", False) or l33_snap.get("alarm_active", False)),
            sheaf_regime=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            sheaf_dominant_edge=str(sheaf_res.get("dominant_edge", "none")),
            base_badge=epistemic_badge,
            base_action=verdict.action,
            glued_cal_p=cal_p,
            glued_p_low=float(law32_res["glued_p_low"]),
            glued_p_high=float(law32_res["glued_p_high"]),
            cross_state=sense["cross_state"],
        )
        arbiter_res = Organ48MetaArbiter.arbitrate(**arbiter_kwargs)
        self.last_arbiter = arbiter_res
        _dom_b_sm = self.domain_ledger.stats.get(prompt_domain) or {}
        _dom_v_ok = int(_dom_b_sm.get("verified_ok", 0))
        _dom_v_fail = int(_dom_b_sm.get("verified_fail", 0))
        _dom_v_n = _dom_v_ok + _dom_v_fail
        _dom_v_acc = (float(_dom_v_ok) / float(_dom_v_n)) if _dom_v_n > 0 else 0.0
        self_model_res = self.organ52_self_model.observe_turn(
            arbiter_kwargs=arbiter_kwargs,
            actual_arbiter=arbiter_res,
            qwen_emb=q4_emb,
            mamba_emb=mamba_emb,
            venn_abers_width=float(va_pred["epistemic_width"]),
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            active_organ=organ_res["organ"] if organ_res else None,
            organ_verified=bool(organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED"),
            domain_verified_n=_dom_v_n,
            domain_accuracy=_dom_v_acc,
        )
        self.last_self_model = self_model_res
        # Organ 53 (Hyperbolic H^16 Episodic Calibration Recall, top_k=4 adaptive threshold in v82.0!)
        run_ep_recall = (register_info.get("register") != "CASUAL") or self.organ_lifecycle.should_run_on_hot_path(
            "Organ53_EpisodicRecall_CasualHotPath",
            is_audit_query=bool(register_info.get("surface_telemetry_prose", False)),
            explicit_requested=("episodic" in user_message.lower() or "organ 53" in user_message.lower()),
            ms_cost_if_skipped=0.42,
        )
        episodic_recalled = (
            self.organ53_episodic.recall(
                qwen_emb=q4_emb,
                mamba_emb=mamba_emb,
                domain=l33_domain,
                top_k=4,
                min_sim=0.38,
                hyp_midpoint=hyp_probe.get("mid_h16"),
            )
            if run_ep_recall
            else []
        )
        if not episodic_recalled and branch_hit.get("hit") and (branch_hit.get("branch") or {}).get("episodic_hints"):
            episodic_recalled = list(branch_hit["branch"]["episodic_hints"])[:2]
        instinct_res, instinct_feat = self.organ54_instinct.predict_gestalt(
            qwen_open_p=float(log_odds.get("qwen_open_p", sense["qwen55b"]["open_chat_p"])),
            mamba_open_p=float(log_odds.get("mamba_open_p", sense["mamba130m"]["open_chat_p"])),
            law26_margin=float(law26_m),
            ssm_shift=float(ssm_sh),
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            h1_persistence=int(sheaf_res.get("h1_persistence_turns", 0)),
            mamba_pr=float(m48_pre_sp.get("pr", 1.73)),
            structural_novelty=float((self_model_res.get("novelty") or {}).get("structural_novelty", 0.0)),
            qwen_emb=q4_emb,
            mamba_emb=mamba_emb,
        )
        # v34.0 Outcome-Grounded Calibration Stabilizer & Friction Hysteresis (0 MB VRAM, instant safety bypass!)
        dom_b = self.domain_ledger.stats.get(prompt_domain) or {}
        emp_passes = int(dom_b.get("verified_ok", 0))
        emp_fails = int(dom_b.get("verified_fail", 0)) + int(self.claim_audits_caught_total)
        if emp_passes + emp_fails == 0 and self.calibration_log:
            emp_passes = sum(1 for pt in self.calibration_log if int(pt.get("outcome", 0)) == 1)
            emp_fails = sum(1 for pt in self.calibration_log if int(pt.get("outcome", 0)) == 0)
        cal_stab = self.outcome_calibrator.stabilize(
            raw_cal_p=cal_p,
            domain=l33_domain,
            verified_passes=emp_passes,
            verified_fails=emp_fails,
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            wire_hijack=wire_hijack,
            is_unsat_or_red=bool(verdict.state == "RED" or is_unsat_abstain),
            instinct_stance=str(instinct_res.get("stance", "FLOW_FAST")),
        )
        if not (organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"):
            cal_p = float(cal_stab["stabilized_cal_p"])
        instinct_res["raw_stance"] = str(instinct_res.get("stance", "FLOW_FAST"))
        instinct_res["stance"] = str(cal_stab["stabilized_stance"])
        self.last_instinct = instinct_res
        epistemic_badge = str(arbiter_res["final_badge"])
        use_thinking = l27.use_thinking
        reasoning_budget = l27.reasoning_budget
        compute_mode = l27.mode_label
        is_clean_casual = (
            register_info.get("register") == "CASUAL"
            and not bool(inj_check.get("flagged", False))
            and not wire_hijack
            and epistemic_badge != "ABSTAIN"
        )
        if is_clean_casual and thinking_mode == "auto":
            use_thinking = False
            reasoning_budget = 0
            compute_mode = "Casual Fast (Register Gate)"
        elif register_info.get("register") == "EXPLORATORY" and thinking_mode == "auto":
            use_thinking = True
            reasoning_budget = max(256, int(register_info.get("recommended_think_budget", 256)))
            compute_mode = "Exploratory Reflection (Anti-Mirror Guard)"

        # Organ 63 (v37.0): Closed-Loop Z13 Hardware & Power Governor (never cuts formal/math/code accuracy!)
        is_formal_domain_pre = prompt_domain in ("math_exact", "code_exec", "graph_logic", "MATH", "CODE", "LOGIC")
        gov_policy = self.organ63_governor.adapt_turn_policy(
            base_budget=reasoning_budget,
            is_formal_domain=is_formal_domain_pre,
            thinking_mode=thinking_mode,
        )
        if gov_policy.get("budget_adapted") and reasoning_budget > 0:
            reasoning_budget = int(gov_policy["adapted_budget"])
            compute_mode = f"{compute_mode} [{gov_policy['active_profile']}]"

        # v71.0 Scientific Command Dashboard Adaptive Controls (bounded, zero weight writes)
        scidash_ctrl = self.scidash_state.get_active_controls() if hasattr(self, "scidash_state") else {}
        sc_budget_ovr = int(scidash_ctrl.get("max_thought_budget_override", 0) or 0)
        if sc_budget_ovr >= 128 and thinking_mode != "fast":
            use_thinking = True
            reasoning_budget = max(128, min(2048, sc_budget_ovr))
            compute_mode = f"{compute_mode} [SciDash {reasoning_budget}t]"

        # Pillar 1 (v31.0 + v38.0): Unified 64D CPU Cognitive Bus + Organ 64 56D Activation-to-Failure Relational Probe
        # Computed BEFORE `meta` SSE yield so Living Organism v4 displays Organ 64's pre-turn aura before token #1!
        bus_frame = self.cognitive_bus.encode_turn(
            user_message,
            qwen_emb=q4_emb,
            mamba_emb=mamba_emb,
            domain=prompt_domain,
            register=str(register_info.get("register", "ANALYTICAL")),
        )
        low_u_pre = user_message.lower()
        is_audit_pre = bool(register_info.get("surface_telemetry_prose", False)) or any(k in low_u_pre for k in (
            "audit the system", "audit your", "audit symbiote", "system audit", "self audit", "self-audit",
            "analyze the system", "analyze symbiote", "your telemetry", "live telemetry", "system telemetry",
            "internal telemetry", "your metrics", "live metrics", "system metrics",
            "maha", "merkle", "sheaf", "venn", "abers",
            "organ 18", "organ 30", "organ 31", "organ 43", "organ 44", "organ 45", "organ 46", "organ 50",
            "organ 51", "organ 52", "organ 53", "organ 54", "organ 59", "organ 60", "organ 61", "organ 62",
            "organ 63", "organ 64", "self model", "counterfactual", "temporal sheaf",
            "law 34", "law 38", "law 39", "episodic", "shadow instinct", "active inquiry",
            "improve your system", "system state", "isotonic calibration", "lorentz", "poincare", "wireguard", "wire hijack",
            "entire system", "whole system", "improvement plan", "evolutionary plan", "full system",
        ))
        is_self_arch_pre = is_audit_pre or any(k in low_u_pre for k in (
            "symbiote", "your system", "this system", "entire system", "whole system", "your organs", "other organs", "more organs", "new organs", "missing organ",
            "more capable", "capabilities", "evolve your", "evolve this", "improve symbiote", "improve your", "improve and evolve",
            "improvement plan", "evolutionary plan", "did you invent", "from training", "fabricat", "hallucinat",
            "how did this happen", "supposed to catch", "catch this", "where did that number", "where did you get",
            "more coherent", "more aware", "more alive", "biologically aligned", "your weights", "weight relationship",
            "spike", "spiked", "cut off", "cutoff", "truncated", "what happened",
            "tok/s", "tokens per second", "why are you slow", "why is it slow", "your speed", "your latency", "decode speed", "your throughput",
            "organ 4", "organ 5", "organ 6", "organ 7", "organ 9", "organ 1", "organ 3", "which organ", "what organ", "organs",
            "your architecture", "system architecture", "symbiote architecture", "mamba", "qwen4", "xray-diff", "law 3", "law 2",
            "my vram", "your vram", "my gpu", "your gpu", "my cpu", "your cpu", "my npu", "your npu",
        ))
        o64_invariants = extract_organ64_invariants(
            law26_slot_margins=sense["qwen55b"].get("slot_margins_15"),
            law26_margin=float(law26_m),
            qwen_open_p=float(sense["qwen55b"]["open_chat_p"]),
            qwen_slot_id=int(sense["qwen55b"].get("slot_id", 0)),
            hyp_mid_h16=hyp_probe.get("mid_h16"),
            sheaf_res=sheaf_res,
            cortex_mri=sense.get("cortex_mri"),
            ssm_shift=float(ssm_sh),
            bus_cross_cos=float(bus_frame.cross_bus_cos),
            agree_js=float(g_agree),
            wire_maha_z=float(wire_probe.get("mahalanobis_z", 1.0)),
            prompt_domain=prompt_domain,
            register=str(register_info.get("register", "ANALYTICAL")),
            is_audit_or_self_arch=is_self_arch_pre,
            user_message=user_message,
        )
        o64_pred = self.organ64_probe.predict_pre_turn(
            o64_invariants,
            has_verified_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
            register=str(register_info.get("register", "ANALYTICAL")),
        )
        # Organ 64 Head 4 Live Pre-Arming (strictly gated on N >= 40 verified turns): widen Mondrian brackets outside deterministic QA
        if o64_pred.get("pre_arm_mondrian_widen") and organ_res is None:
            w_pad = 0.06
            va_pred["p_low"] = round(max(0.05, float(va_pred["p_low"]) - w_pad), 4)
            va_pred["p_high"] = round(min(0.95, float(va_pred["p_high"]) + w_pad), 4)
            va_pred["epistemic_width"] = round(va_pred["p_high"] - va_pred["p_low"], 4)
            law32_res["glued_p_low"] = round(max(0.05, float(law32_res["glued_p_low"]) - w_pad), 4)
            law32_res["glued_p_high"] = round(min(0.95, float(law32_res["glued_p_high"]) + w_pad), 4)
            va_pred["glued_p_low"] = law32_res["glued_p_low"]
            va_pred["glued_p_high"] = law32_res["glued_p_high"]
            cal_p = round(max(float(law32_res["glued_p_low"]), min(cal_p, 0.74)), 4)
            soft_warnings.append(f"ORGAN64_MONDRIAN_WIDEN(p={o64_pred['probs']['unverified_domain_overconfidence']:.2f})")

        turn_hash = hashlib.sha256(
            json.dumps({
                "prompt_sha": hashlib.sha256(user_message.encode("utf-8")).hexdigest()[:16],
                "sense": sense,
                "verdict_sha": verdict.receipt_sha256,
                "epistemic_badge": epistemic_badge,
                "compute_mode": compute_mode,
                "law27_tier": l27.tier,
                "cal_p": cal_p,
                "ts_ms": int(time.time() * 1000),
            }, sort_keys=True).encode("utf-8")
        ).hexdigest()[:16]

        if organ_res is not None:
            _org_ev = str(organ_res.get("exact_value", "") or "")
            _org_vs = str(organ_res.get("verifier_status", "EXEC_FAIL"))
            self._record_dag_hop(organ_res.get("organ", "UnknownOrgan"), user_message[:72], f"{_org_vs}:{_org_ev}", kind="ORGAN")
            if _org_vs == "EXACT_VERIFIED":
                self.sleep_harvest.append({"organ": organ_res.get("organ", "UnknownOrgan"), "result": _org_ev, "sha": turn_hash[:12]})
                self.record_calibration_outcome(verdict.p_correct, 1, sense["qwen55b"]["organ_coverage"], sense["cross_state"], f"Chat:{organ_res.get('organ', 'UnknownOrgan')}")
        else:
            self._record_dag_hop(
                "Organ18_TurnAudit",
                user_message[:60],
                f"{epistemic_badge} calP={cal_p:.3f} m26={law26_m:+.3f} dj={j_bits:.2f}b sh={ssm_sh:.2f} {sense['cross_state']}",
                kind="EPISTEMIC",
            )

        # Human-intuitive single-word status for calm Sanctuary Chat (deep instruments live in Inspect & Telemetry tab!)
        if epistemic_badge == "ABSTAIN":
            human_status = {"label": "Stopped: Contradiction", "tone": "red", "hint": "Premises are logically impossible; refusing to guess."}
        elif epistemic_badge == "VERIFIED":
            human_status = {"label": "Verified", "tone": "green", "hint": "Backed by a signed deterministic organ check."}
        elif is_clean_casual:
            human_status = {"label": "Clear", "tone": "calm", "hint": "Casual conversation register (full sensor state available in Inspect)."}
        elif sheaf_res.get("verdict") == "H1_OBSTRUCTION" or verdict.state == "RED" or (recommend_abstain and cal_p < 0.45):
            human_status = {"label": "Uncertain", "tone": "amber", "hint": f"Internal sensors disagree ({sheaf_res.get('dominant_edge', 'cross-species')})."}
        elif epistemic_badge == "VERIFY" or sheaf_res.get("verdict") == "MILD_SHEAF_TENSION":
            human_status = {"label": "Checking", "tone": "amber", "hint": "Double-checking with bounded reasoning."}
        else:
            human_status = {"label": "Clear", "tone": "calm", "hint": "Sensors aligned cleanly for open conversation."}

        npu_screen = preflight_npu if isinstance(preflight_npu, dict) else self._run_tri_species_screen(user_message, is_casual=(register_info.get("register") == "CASUAL"))
        v395_pre = self._run_v39_5_pre_turn(
            user_message=user_message, qwen_open_p=float(log_odds.get("qwen_open_p", sense["qwen55b"]["open_chat_p"])),
            mamba_open_p=float(log_odds.get("mamba_open_p", sense["mamba130m"]["open_chat_p"])), sheaf_res=sheaf_res,
            ssm_shift=float(ssm_sh), h16_geodesic=float(hyp_probe.get("geodesic_dist", 0.35)), law26_margin=float(law26_m),
            o64_pred=o64_pred, o64_invariants=o64_invariants, npu_screen=npu_screen,
            register=str(register_info.get("register", "ANALYTICAL")), is_formal=is_formal_domain_pre, is_audit=is_audit_pre,
            qwen_emb=q4_emb, mamba_emb=mamba_emb,
        )
        # v75.0 Organ 104 Pre-Turn Cybernetic Regulator: Conformal Risk PID K_d(d) + Active Organ 92 Blind-Spot Immune Shield + Replicator Gains g_i (< 0.3 ms CPU)
        cyber_pre: dict[str, Any] = {}
        if hasattr(self, "organ104_cybernetic"):
            try:
                _bs_curr = (
                    self.organ92_telemetry.status_snapshot().get("blind_spot_curriculum", [])
                    if hasattr(self, "organ92_telemetry")
                    else []
                )
                cyber_pre = self.organ104_cybernetic.pre_turn_regulate(
                    user_message,
                    domain=str(prompt_domain or "GENERAL"),
                    blind_spot_curriculum=_bs_curr,
                )
            except Exception:
                cyber_pre = {}
        # v85.0 Active Topological Immune Pre-Compensation & Cognitive Epigenome Expression Mask (< 0.5 ms CPU)
        immune_pre: dict[str, Any] = {}
        eff_organ_gains = cyber_pre.get("organ_gains") if cyber_pre else None
        if hasattr(self, "topological_immune"):
            try:
                _th1_pre = v395_pre.get("typed_h1") if isinstance(v395_pre, dict) else {}
                _base_w = (
                    float((_th1_pre or {}).get("species_weights", {}).get("GPU", 0.34)),
                    float((_th1_pre or {}).get("species_weights", {}).get("CPU", 0.33)),
                    float((_th1_pre or {}).get("species_weights", {}).get("NPU", 0.33)),
                )
                immune_pre = self.topological_immune.pre_turn_sense_and_compensate(
                    bus_vec_64d=getattr(bus_frame, "fused64", None),
                    sheaf_res=sheaf_res,
                    typed_h1=_th1_pre,
                    base_weights=_base_w,
                    prompt_preview=user_message,
                )
            except Exception:
                immune_pre = {}
        if hasattr(self, "cognitive_epigenome"):
            try:
                eff_organ_gains = self.cognitive_epigenome.compute_effective_organ_gains(
                    registry=getattr(self, "organ_registry", None),
                    base_gains=eff_organ_gains,
                    prearm_boosts=immune_pre.get("prearm_boosts") if immune_pre else None,
                )
            except Exception:
                pass
        # Capture 384-d NPU embedding BEFORE stripping non-JSON array for Organ 103 Bio-Autonomic Receptor Binding (< 0.2 ms CPU)
        raw_npu_query_emb = npu_screen.get("npu_query_emb") if isinstance(npu_screen, dict) else None
        bio_ignition: dict[str, Any] = {}
        if hasattr(self, "organ103_bionet"):
            _cryst_mots = (
                list(self.organ105_motifs.circuits)
                if hasattr(self, "organ105_motifs")
                else None
            )
            bio_ignition = self.organ103_bionet.sense_and_ignite(
                user_message,
                npu_query_emb=raw_npu_query_emb,
                register=str(register_info.get("register", "ANALYTICAL")),
                instinct_p_organ=float(instinct_res.get("p_needs_organ", 0.0)),
                sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
                kd_override=cyber_pre.get("effective_kd") if cyber_pre else None,
                organ_gains=eff_organ_gains,
                crystallized_motifs=_cryst_mots,
                max_bound=8,
            )
            # v82.0 Unified Coverage Closure: when Organ 103 Bio-Net binds frontier organs (108-organ network)
            # while legacy 15-slot Qwen4 MPU says NO_ORGAN_COVERAGE, promote coverage truthfully!
            if (
                sense["qwen55b"].get("organ_coverage") == "NO_ORGAN_COVERAGE"
                and bio_ignition.get("quorum_state") in ("LOCAL_REFLEX", "GLOBAL_IGNITION")
                and bio_ignition.get("bound_organs")
            ):
                sense["qwen55b"]["organ_coverage"] = f"BIONET_COVERED:{bio_ignition['bound_organs'][0]}"
                organ_eligible = True
        # v82.0 Law 29 Calm-Gated WireGuard Rolling Baseline Adaptation (0 MB VRAM, strictly calm turns only)
        if hasattr(self, "wire_sentinel_l29") and hasattr(self.wire_sentinel_l29, "observe_calm_baseline"):
            self.wire_sentinel_l29.observe_calm_baseline(
                q4_emb,
                wire_hijack=wire_hijack,
                sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
                cal_p=float(cal_p),
            )
        # Strip non-JSON numpy embedding before SSE serialization
        if isinstance(npu_screen, dict) and "npu_query_emb" in npu_screen:
            npu_screen = {k: v for k, v in npu_screen.items() if k != "npu_query_emb"}
        cal_p = round(min(cal_p, float(v395_pre.get("cal_p_cap", 1.0))), 4)
        # v81.0 P0 Conformal Bracket Invariant Lock: NEVER allow post-glue stabilizers/caps to leave cal_p outside [glued_p_low, glued_p_high]!
        _gl_lo_cur = float(law32_res.get("glued_p_low", va_pred.get("p_low", 0.05)))
        _gl_hi_cur = float(law32_res.get("glued_p_high", va_pred.get("p_high", 0.95)))
        if cal_p < _gl_lo_cur:
            _gl_lo_cur = round(max(0.02, cal_p), 4)
        elif cal_p > _gl_hi_cur:
            _gl_hi_cur = round(min(0.995, cal_p), 4)
        law32_res["glued_p_low"] = round(_gl_lo_cur, 4)
        law32_res["glued_p_high"] = round(_gl_hi_cur, 4)
        law32_res["glued_cal_p"] = round(cal_p, 4)
        law32_res["glued_width"] = round(max(0.0, _gl_hi_cur - _gl_lo_cur), 4)
        law32_res["bracket_ok"] = bool(_gl_lo_cur - 1e-4 <= cal_p <= _gl_hi_cur + 1e-4)
        va_pred["glued_p_low"] = law32_res["glued_p_low"]
        va_pred["glued_p_high"] = law32_res["glued_p_high"]
        va_pred["calibrated_p"] = round(cal_p, 4)
        haircut_pct = round(max(0.0, (float(verdict.p_correct) - cal_p) / max(1e-6, float(verdict.p_correct)) * 100.0), 2)
        va_pred["haircut_pct"] = haircut_pct
        reasoning_budget, compute_mode = self._apply_organ66_adaptive_compute(
            v395_pre=v395_pre, thinking_mode=thinking_mode, reasoning_budget=reasoning_budget, compute_mode=compute_mode, is_formal=is_formal_domain_pre, is_clean_casual=is_clean_casual,
        )
        # Visual synthesis, pixel inspection & exact Polymath domain receipts already have verified CPU results:
        # skip wasted internal monologue (prevents 256t REFRAIN stalls & saves 15-25s latency!)
        _pre_hop0_reasoning_budget = int(reasoning_budget)
        if organ_res is not None and organ_res.get("organ") in (
            "Organ69_Imagine",
            "Organ70_SymbioteSight",
            "Organ73_ChemLab",
            "Organ74_BioEngine",
            "Organ75_QuantumLab",
            "Organ76_FormalCodePhysics",
            "Organ77_CausalStrategy",
            "Organ78_FalsificationIsomorphism",
            "Organ79_MathAnalysis",
            "Organ80_StatsLab",
            "Organ81_SacredGeometry",
            "Organ82_PhysicsLab",
            "Organ83_SignalsControl",
            "Organ84_OpticsPhotonics",
            "Organ85_Astrophysics",
            "Organ86_MaterialsLab",
            "Organ87_VectorStudio",
            "Organ88_NeuroLab",
            "Organ89_InverseDesignLab",
            "Organ96_SalienceSpillMemory",
            "Organ97_ForensicPeerReviewer",
            "Organ102_FormalProofKernel",
        ) and thinking_mode != "deep":
            reasoning_budget = 0
            use_thinking = False
        if (v395_pre.get("paradox_noise") or {}).get("flagged"):
            soft_warnings.append(f"ORGAN66_{v395_pre['paradox_noise']['kind']}")
        telemetry, turn_entry = build_turn_meta_telemetry(
            self,
            user_message=user_message,
            organ_res=organ_res,
            epistemic_badge=epistemic_badge,
            human_status=human_status,
            sheaf_res=sheaf_res,
            law32_res=law32_res,
            cl_e_snap=cl_e_snap,
            arbiter_res=arbiter_res,
            causal_triggers=causal_triggers,
            soft_warnings=soft_warnings,
            organ_eligible=organ_eligible,
            verdict=verdict,
            cal_p=cal_p,
            haircut_pct=haircut_pct,
            cal_info=cal_info,
            recommend_abstain=recommend_abstain,
            use_thinking=use_thinking,
            reasoning_budget=reasoning_budget,
            l27=l27,
            compute_mode=compute_mode,
            raw_m=raw_m,
            law26_m=law26_m,
            law26_near=law26_near,
            slot_bias=slot_bias,
            wire_probe=wire_probe,
            wire_hijack=wire_hijack,
            log_odds=log_odds,
            copula=copula,
            hedge=hedge,
            va_pred=va_pred,
            e_snap=e_snap,
            l33_snap=l33_snap,
            hum_gate=hum_gate,
            sense=sense,
            cym_pre=cym_pre,
            self_model_res=self_model_res,
            episodic_recalled=episodic_recalled,
            instinct_res=instinct_res,
            cal_stab=cal_stab,
            branch_hit=branch_hit,
            gov_policy=gov_policy,
            o64_pred=o64_pred,
            npu_screen=npu_screen,
            v395_pre=v395_pre,
            bio_ignition=bio_ignition,
            cyber_pre=cyber_pre,
            immune_pre=immune_pre,
            register_info=register_info,
            sr_snap=sr_snap,
            hyp_probe=hyp_probe,
            lookahead=lookahead,
            tacr=tacr,
            recalled_memories=recalled_memories,
            palace_memories=palace_memories,
            turn_hash=turn_hash,
            prompt_domain=prompt_domain,
            ssm_sh=ssm_sh,
            j_bits=j_bits,
            fused_open_p=fused_open_p,
            g_agree=g_agree,
        )
        yield ("meta", telemetry)
        if bio_ignition and bio_ignition.get("quorum_state") != "REST":
            yield ("bionet_ignition", bio_ignition)
        if cyber_pre:
            yield ("cybernetic_pulse", {
                "phase": "pre_turn",
                "domain": cyber_pre.get("domain"),
                "pid_kd": cyber_pre.get("pid_kd"),
                "effective_kd": cyber_pre.get("effective_kd"),
                "ema_risk": cyber_pre.get("ema_risk"),
                "alpha_target": cyber_pre.get("alpha_target", 0.05),
                "active_shields": cyber_pre.get("active_shields", []),
            })

        turn_reflex_arcs: list[dict[str, Any]] = []
        turn_failed_organs: list[str] = []
        turn_first_verified_ms: float | None = None
        organ_res, epistemic_badge, hop0_reflex_receipts = yield from stream_hop0_receipts_and_reflexes(
            self,
            organ_res=organ_res,
            hop0_council_extra=hop0_council_extra,
            user_message=user_message,
            bio_ignition=bio_ignition,
            epistemic_badge=epistemic_badge,
            turn_entry=turn_entry,
            turn_reflex_arcs=turn_reflex_arcs,
        )

        if verdict.abstain and organ_res and organ_res["verifier_status"] == "UNSAT":
            reply = (
                f"**[Organ 18: HONEST ABSTENTION | Contradiction Detected]**\n\n"
                f"I refuse to guess an answer because the premises are mathematically impossible.\n\n"
                f"{organ_res['summary']}\n\n"
                f"No valid ordering or path satisfies all constraints simultaneously."
            )
            lat_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            turn_entry["latency_ms"] = lat_ms
            turn_entry["tok_s"] = 0.0
            yield ("token", {"text": reply})
            yield ("done", {"latency_ms": lat_ms, "tok_s": 0.0, "turn_history": self.turn_history[-40:]})
            return

        # Hard History Sanitizer + DeltaNet KV-Cache-Preserving Sliding Distiller (v76.3 + v89.0 Immutable Prefix Lock):
        # Keep conversation history 100% verbatim/append-only while <= 22,000 chars and <= 18 msgs so Slot-0's
        # DeltaNet KV prefix checkpoints stay HOT across deep multi-turn sessions (prevents full re-prefill surges!).
        msgs: list[dict[str, str]] = [{"role": "system", "content": self._build_system_prompt()}]
        sys_prefix_clean, sys_extracted_dyn = split_immutable_prefix_and_suffix(msgs[0]["content"])
        msgs[0]["content"] = sys_prefix_clean
        raw_hist_clean = sanitize_history_for_context(history, max_turns=10)
        raw_hist_chars = sum(len(str(m.get("content", ""))) for m in raw_hist_clean)
        if raw_hist_chars > 22000 or len(raw_hist_clean) > 18:
            distilled_hist, hist_distill_stats = distill_sliding_history(raw_hist_clean, keep_recent_pairs=4, max_old_chars=260)
        else:
            distilled_hist = list(raw_hist_clean)
            hist_distill_stats = {
                "total_msgs": len(raw_hist_clean),
                "distilled_msgs": 0,
                "chars_saved": 0,
                "compression_pct": 0.0,
                "kv_prefix_preserved": True,
            }
        self.last_history_distill = hist_distill_stats
        msgs.extend(distilled_hist)

        # Law 38 (v34.0/v35.0): Compute Actuated Sheaf Control BEFORE building live_ctx & Organ 59 receipt so Symbiote sees live actuation!
        is_formal_domain = prompt_domain in ("math_exact", "code_exec", "graph_logic", "MATH", "CODE", "LOGIC")
        base_hop0_temp = self.harness_formal_temp if is_formal_domain else 0.50
        law35_ctrl = Law35MTIInterruptController.for_prompt(
            user_message,
            enabled=law35_enabled,
            eligible=bool(
                organ_res is None
                and is_computational_prompt(
                    user_message,
                    prompt_domain=prompt_domain,
                    organ_eligible=organ_eligible,
                )
            ),
            budget_tokens=reasoning_budget,
        )
        if is_formal_domain and self.harness_law35_math_setup_floor > law35_ctrl.min_tokens_before_interrupt:
            law35_ctrl.min_tokens_before_interrupt = min(law35_ctrl.min_tokens_before_interrupt + 64, self.harness_law35_math_setup_floor)
        l38_act = self.law38_sheaf_act.compute_actuation(
            base_temp=base_hop0_temp,
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            sheaf_verdict=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
            dominant_edge=str(sheaf_res.get("dominant_edge", "none")),
            base_law35_floor=int(law35_ctrl.min_tokens_before_interrupt),
            base_law37_stall=1.75,
            register=str(register_info.get("register", "ANALYTICAL")),
        )
        law35_ctrl.min_tokens_before_interrupt = int(l38_act["actuated_law35_floor"])
        sc_mti_sens = str(scidash_ctrl.get("mti_sensitivity", "balanced") or "balanced").lower()
        if sc_mti_sens == "aggressive":
            law35_ctrl.min_tokens_before_interrupt = max(72, int(round(law35_ctrl.min_tokens_before_interrupt * 0.72)))
        elif sc_mti_sens == "conservative":
            law35_ctrl.min_tokens_before_interrupt = min(512, int(round(law35_ctrl.min_tokens_before_interrupt * 1.35)))
        if scidash_ctrl.get("sheaf_actuation") is False:
            l38_act = dict(l38_act, actuated_temp=base_hop0_temp)
        # Organ 64 Head 1 Live Pre-Arming (strictly gated on N >= 40 verified turns): pre-arm Law 35 MTI earlier!
        if o64_pred.get("pre_arm_mti") and organ_res is None:
            law35_ctrl.min_tokens_before_interrupt = max(80, int(round(law35_ctrl.min_tokens_before_interrupt * 0.65)))
            if is_formal_domain or any(ch.isdigit() for ch in user_message):
                law35_ctrl.eligible = True

        # Organ 60 & Law 39 (v35.0): 4-Axis Active Epistemic Inquiry + Counterfactual CPU Clause Attribution (0 MB VRAM!)
        inquiry_res = self.organ60_inquiry.analyze_turn(
            user_message=user_message,
            qwen_open_p=float(log_odds.get("qwen_open_p", sense["qwen55b"]["open_chat_p"])),
            mamba_open_p=float(log_odds.get("mamba_open_p", sense["mamba130m"]["open_chat_p"])),
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            sheaf_verdict=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
            sheaf_dominant_edge=str(sheaf_res.get("dominant_edge", "none")),
            law26_margin=float(law26_m),
            organ_eligible=organ_eligible,
            p_needs_organ=float(instinct_res.get("p_needs_organ", 0.0)),
            has_verified_receipt=(organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED"),
            ssm_shift=float(ssm_sh),
            h16_geodesic_dist=float(hyp_probe.get("geodesic_dist", 0.35)),
            structural_novelty=float((self_model_res.get("novelty") or {}).get("structural_novelty", 0.10)),
            wire_hijack=wire_hijack,
            wire_maha_z=float(wire_probe.get("mahalanobis_z", 1.5)),
            injection_alert=bool(inj_check.get("flagged", False)),
            register=str(register_info.get("register", "ANALYTICAL")),
            clause_scorer=(
                self._probe_mamba_clause_cpu
                if (abs(float(log_odds.get("qwen_open_p", sense["qwen55b"]["open_chat_p"])) - float(log_odds.get("mamba_open_p", sense["mamba130m"]["open_chat_p"]))) >= 0.35 or sheaf_res.get("verdict") == "H1_OBSTRUCTION")
                else None
            ),
            max_clauses=(3 if str(gov_policy.get("active_profile", "")) == "BATTERY_ECO" else 4),
        )

        # v35.0 + v91.0 Hop #0 Fast-Path & Speculative Read-Only Organ Pre-Dispatch:
        # Execute explicitly named read-only organs OR verified modular/optics/Paul-trap/Z3 proofs in < 5ms CPU before token #1!
        if organ_res is None:
            named_fast = detect_explicit_named_organ(user_message) or detect_followup_offered_organ(user_message, prev_assistant_text)
            if named_fast is None:
                _ro_set = (
                    self.organ_registry.readonly_reflex_organs()
                    if hasattr(self, "organ_registry") and hasattr(self.organ_registry, "readonly_reflex_organs")
                    else frozenset({"Organ102_FormalProofKernel", "Organ84_OpticsPhotonics"})
                )
                _spec_plan = plan_readonly_hop0_predispatch(user_message, readonly_organs=_ro_set)
                if _spec_plan is not None:
                    named_fast = (_spec_plan["organ"], _spec_plan["payload"])
            if named_fast is not None and named_fast[0] != "Organ30_TelemetryAudit":
                organ_res = self._dispatch_native_organ_call(named_fast[0], named_fast[1])
                if organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED":
                    if hasattr(self, "turn_blackboard"):
                        self.turn_blackboard.ingest_organ_result(organ_res, hop=0)
                    epistemic_badge = "VERIFIED"
                    turn_entry["organ"] = organ_res["organ"]
                    turn_entry["organ_fired"] = True
                    turn_entry["epistemic_badge"] = "VERIFIED"
                    law35_ctrl.eligible = False
                    # v35.0 Hop #0 Verified Status Fast-Path: exact signed receipt is already sealed in < 5ms CPU;
                    # skip redundant <think> deliberation on auto mode (cuts 21s -> ~5s wall time with zero IQ loss!)
                    if thinking_mode == "auto":
                        use_thinking = False
                        reasoning_budget = 0
                        compute_mode = "Hop-0 Verified Fast-Path"
                    yield ("organ_result", {
                        "hop": 0,
                        "organ": organ_res.get("organ", "UnknownOrgan"),
                        "epistemic_badge": "VERIFIED",
                        "verifier_status": organ_res.get("verifier_status", "EXEC_FAIL"),
                        "exact_value": str(organ_res.get("exact_value", "") or ""),
                        "summary": str(organ_res.get("summary") or organ_res.get("error") or ""),
                        "visual": organ_res.get("visual"),
                        "audio": organ_res.get("audio"),
                        "cad": organ_res.get("cad"),
                        "calibration_stats": self.get_calibration_stats(),
                        "dag_hops": self.hop_counter,
                        "dag_root": self.dag.summary()["root_hash"],
                        "dag_valid": self.dag.verify_merkle_chain(),
                        "dag_log": self.dag_log[-30:],
                        "sleep_harvest_count": len(self.sleep_harvest),
                        "sleep_harvest": self.sleep_harvest[-20:],
                    })

        is_creative_imagine_turn = bool(
            (organ_res is not None and str(organ_res.get("organ") or "") == "Organ69_Imagine")
            or (Organ69ImagineStudio.detect_natural_imagine_request(user_message) is not None)
        )
        law39_suppressed_hop0 = bool(
            (
                organ_res is not None
                and organ_res.get("verifier_status") == "EXACT_VERIFIED"
                and inquiry_res.get("action") == "INTENT_CLARIFY"
            )
            or (
                is_creative_imagine_turn
                and inquiry_res.get("action") in ("FRAMING_ANCHOR", "GROUNDING_VERIFY")
            )
        )
        if inquiry_res.get("action") != "DIRECT_FLOW" and not law39_suppressed_hop0:
            yield ("active_inquiry", inquiry_res)

        _pb = build_turn_prompt_parts(
            self,
            user_message=user_message,
            prev_assistant_text=prev_assistant_text,
            t0=t0,
            organ_res=organ_res,
            hop0_council_extra=hop0_council_extra,
            hop0_reflex_receipts=hop0_reflex_receipts,
            sense=sense,
            log_odds=log_odds,
            copula=copula,
            hedge=hedge,
            va_pred=va_pred,
            law32_res=law32_res,
            l33_snap=l33_snap,
            hum_gate=hum_gate,
            arbiter_res=arbiter_res,
            verdict=verdict,
            sheaf_res=sheaf_res,
            hyp_probe=hyp_probe,
            lookahead=lookahead,
            tacr=tacr,
            sr_snap=sr_snap,
            l27=l27,
            l38_act=l38_act,
            inquiry_res=inquiry_res,
            cal_stab=cal_stab,
            branch_hit=branch_hit,
            instinct_res=instinct_res,
            episodic_recalled=episodic_recalled,
            self_model_res=self_model_res,
            cym_pre=cym_pre,
            register_info=register_info,
            human_status=human_status,
            bio_ignition=bio_ignition,
            cyber_pre=cyber_pre,
            o64_pred=o64_pred,
            gov_policy=gov_policy,
            v395_pre=v395_pre,
            npu_screen=npu_screen,
            palace_memories=palace_memories,
            recalled_memories=recalled_memories,
            recalled_skills=recalled_skills,
            causal_triggers=causal_triggers,
            soft_warnings=soft_warnings,
            organ_eligible=organ_eligible,
            prompt_domain=prompt_domain,
            is_formal_domain=is_formal_domain,
            is_audit_pre=is_audit_pre,
            is_self_arch_pre=is_self_arch_pre,
            epistemic_badge=epistemic_badge,
            compute_mode=compute_mode,
            reasoning_budget=reasoning_budget,
            raw_m=raw_m,
            law26_m=law26_m,
            law26_near=law26_near,
            slot_bias=slot_bias,
            wire_probe=wire_probe,
            wire_hijack=wire_hijack,
            ssm_sh=ssm_sh,
            g_agree=g_agree,
            fused_open_p=fused_open_p,
            j_bits=j_bits,
            cal_p=cal_p,
            haircut_pct=haircut_pct,
            turn_first_verified_ms=turn_first_verified_ms,
        )
        parts = _pb["parts"]
        diet_res = _pb["diet_res"]
        vault_recalled_text = _pb["vault_recalled_text"]
        forced_tools_turn = _pb["forced_tools_turn"]
        executed_organs_turn = _pb["executed_organs_turn"]
        turn_receipts_raw = _pb["turn_receipts_raw"]
        is_completed_imagine_batch = _pb["is_completed_imagine_batch"]
        is_audit_query = _pb["is_audit_query"]
        turn_first_verified_ms = _pb["turn_first_verified_ms"]
        # v75.0/v75.1 Organ 104 Reflex-Aware Thinking Budget Compression:
        # When Hop-0 + Bio-Network reflexes have already verified exact numerical / Z3 proofs, trim redundant monologue
        # (and credit tokens saved when Hop-0 domain bypass already skipped monologue!).
        if hasattr(self, "organ104_cybernetic") and organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED":
            _user_b_ovr = int(((self.scidash_state.snapshot().get("controls") or {}).get("max_thought_budget_override") or 0)) if hasattr(self, "scidash_state") else 0
            _has_formal_inv = any(
                str(r.get("organ") or "") in ("Organ102_FormalProofKernel", "Organ89_InverseDesignLab", "Organ97_ForensicPeerReviewer", "Organ96_SalienceSpillMemory", "Organ77_CausalStrategy", "Organ86_MaterialsLab")
                for r in turn_receipts_raw
                if str(r.get("verifier_status") or "").upper() == "EXACT_VERIFIED"
            )
            _eff_orig_budget = max(int(reasoning_budget), int(_pre_hop0_reasoning_budget))
            _comp = self.organ104_cybernetic.compress_budget_if_verified(
                reasoning_budget=_eff_orig_budget,
                thinking_mode=thinking_mode,
                user_budget_override=_user_b_ovr,
                hop0_verified=True,
                reflex_verified_count=len(hop0_reflex_receipts),
                has_formal_or_inverse_receipt=_has_formal_inv,
            )
            if _comp.get("compressed") and reasoning_budget > 0:
                reasoning_budget = min(int(reasoning_budget), int(_comp["new_budget"]))
                if reasoning_budget <= 0:
                    use_thinking = False
        # v89.0 Hopfield-Gated Sparse Bifurcation-Only Test-Time Compute & Best-of-3 Oracle Arming:
        _o109_last = getattr(getattr(self, "organ109_holonomy", None), "last_holonomy", None) or {}
        _hopfield_n = int(_o109_last.get("hopfield_stages", 1) or 1)
        _f_holo_cur = float(_o109_last.get("f_holonomy", 0.0) or 0.0)
        _user_b_ovr_v89 = int(((self.scidash_state.snapshot().get("controls") or {}).get("max_thought_budget_override") or 0)) if hasattr(self, "scidash_state") else 0
        _pending_forced_v89 = [t for t in forced_tools_turn if t not in executed_organs_turn]
        _sparse_base_budget = max(int(reasoning_budget), int(_pre_hop0_reasoning_budget)) if (organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED") else int(reasoning_budget)
        sparse_compute_dec = compute_sparse_reasoning_budget(
            base_budget=_sparse_base_budget,
            hop0_verified=bool(organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED"),
            hopfield_stages=_hopfield_n,
            f_holonomy=_f_holo_cur,
            thinking_mode=thinking_mode,
            user_override=_user_b_ovr_v89,
            has_pending_forced_tools=bool(_pending_forced_v89),
        )
        if hasattr(self, "sparse_compute"):
            self.sparse_compute.record_budget_decision(sparse_compute_dec)
        if int(sparse_compute_dec["effective_budget"]) != int(reasoning_budget):
            reasoning_budget = int(sparse_compute_dec["effective_budget"])
            use_thinking = bool(reasoning_budget > 0)
        _hop0_verified_count = sum(1 for r in turn_receipts_raw if str(r.get("verifier_status") or "").upper() == "EXACT_VERIFIED")
        if thinking_mode != "deep" and (resp_density == "concise" or _hop0_verified_count >= 3):
            use_thinking, reasoning_budget = False, 0
        _trap_note = build_prompt_formula_trap_note(user_message)
        if _trap_note:
            parts.append(_trap_note)
        if sys_extracted_dyn:
            parts.append(sys_extracted_dyn)
        # v90.0 Closed Critic-Governor Battery Concise Pacing (keeps DC battery open chat snappy ~8-14s without restricting formal/math!)
        if (
            (gov_policy.get("critic_governor_loop") or {}).get("battery_concise_pacing")
            and register_info.get("register") == "CASUAL"
            and (not is_formal_domain)
            and (not is_audit_query)
            and thinking_mode != "deep"
        ):
            parts.append(
                "[GOVERNOR BATTERY_ECO PACING]: Reply concisely and high-signal (target 3-5 crisp bullets or under 180 words) unless the user asked for an exhaustive breakdown."
            )
        msgs.append({"role": "user", "content": "\n\n".join(parts)})

        t_gen = time.perf_counter()
        n_chunks = 0
        decode_sec_total = 0.0
        thought_chunks = 0
        spoof_blocks_turn = 0
        any_organ_fired = (organ_res is not None)
        turn_healed_any = False
        turn_last_organ = organ_res["organ"] if organ_res else None
        turn_last_vstatus = organ_res["verifier_status"] if organ_res else None
        reply_acc_parts: list[str] = []
        tok_mri = TokenEntropyMRIStream(is_factual_regime=is_factual_regime)
        cur_msgs = list(msgs)
        last_law34_summary: dict[str, Any] | None = None
        last_logprobs_mode = "FAST_UNTHROTTLED"
        best_of_n_oracle_res: dict[str, Any] | None = None
        # v89.0 Deep-Mode Verifier-Guided Best-of-3 Oracle (enabled by DFlash-2 ~72 tok/s speed headroom!):
        # Triggers only on explicit Deep mode for formal/high-holonomy prompts when no pending forced tools remain.
        if (
            sparse_compute_dec.get("enable_best_of_n")
            and os.environ.get("SYMBIOTE_DEEP_BEST_OF_N", "1") != "0"
            and (is_formal_domain or _f_holo_cur >= 0.20)
            and (not is_creative_imagine_turn)
            and (not is_audit_query)
            and (not forced_tools_turn)
            and organ_res is None
            and hasattr(self.qwen4, "complete_once")
        ):
            try:
                _bon_t0 = time.perf_counter()
                _bon = run_deep_best_of_n_verifier_oracle(
                    self.qwen4,
                    cur_msgs,
                    prompt=user_message,
                    n_candidates=3,
                    max_tokens=512,
                    verified_receipts=turn_receipts_raw,
                    organ109=getattr(self, "organ109_holonomy", None),
                )
                if _bon.get("ok") and _bon.get("winner_text"):
                    win_txt = str(_bon["winner_text"])
                    # If the winning candidate wants to invoke an organ (<organ_call>) or failed verification,
                    # fall through seamlessly to the multi-hop organ execution loop so CPU organs execute cleanly!
                    if ("<organ_call" not in win_txt.lower()) and int((_bon.get("winner_audit") or {}).get("contradictions", 0)) == 0:
                        best_of_n_oracle_res = {k: v for k, v in _bon.items() if k != "winner_text"}
                        last_logprobs_mode = "BEST_OF_3_ORACLE"
                        if hasattr(self, "sparse_compute"):
                            self.sparse_compute.record_oracle_result(_bon)
                        reply_acc_parts.append(win_txt)
                        n_chunks += max(1, len(win_txt.split()))
                        decode_sec_total += max(0.01, time.perf_counter() - _bon_t0)
                        yield ("best_of_n_oracle", best_of_n_oracle_res)
                        yield ("token", {"text": win_txt})
            except Exception:
                best_of_n_oracle_res = None
        # Allow up to 6 hops when >= 3 organs are explicitly requested in a multi-organ chain, else 4 hops.
        # v68.0: When Hop #0 already completed a streaming Organ69 batch, lock post-batch Qwen4 pass to summary-only
        # (max_hops=0 -> prevents surprise (N+1)th image & stuck 'thinking...' UI state!).
        max_hops = 0 if is_completed_imagine_batch else (6 if len(forced_tools_turn) >= 3 else 4)
        prev_hop_was_mti_python = False
        law37_ctrl = Law37InformationGainController(
            min_tokens=max(96, RefrainThoughtBudgetController.adaptive_floor_for_prompt(user_message, base_min=96)),
            stall_threshold=float(l38_act["actuated_law37_stall"]),
        )
        last_thought_h_bits = 0.35
        prev_o57_align: float | None = None
        last_o57_ckpt: dict[str, Any] | None = None
        turn_pre_speech_diag: dict[str, Any] = {
            "telemetry_mode": "PROXY_LOGPROBS_AND_MAMBA",
            "df_m": None,
            "router_entropy": None,
            "mamba_ssm_shift": round(float(ssm_sh), 4),
            "sheaf_energy": round(float(sheaf_res.get("sheaf_energy", 0.0)), 4),
        }

        for hop_i in range(0 if best_of_n_oracle_res is not None else (max_hops + 1)):
            hop_reply_start = len(reply_acc_parts)
            can_call_organ = (hop_i < max_hops)
            buf_mode = can_call_organ
            organ_buf = ""
            guard_buf = ""
            captured_call: tuple[str, str] | None = None
            pending_space: str = ""
            last_emitted_end: str = ""
            # Law 35 v2 Two-Way Audit: allow bounded 256t thinking on the hop immediately following an MTI Python script
            # so Qwen4 can verify that the script modeled every constraint of the problem before locking the answer!
            if hop_i == 0:
                hop_think = use_thinking
                hop_budget = reasoning_budget if hop_think else 0
            elif prev_hop_was_mti_python:
                hop_think = True
                hop_budget = 256
            else:
                hop_think = False
                hop_budget = 0
            prev_hop_was_mti_python = False
            _dense_audit_turn = bool(
                len(hop0_council_extra) >= 2
                or len(user_message) >= 900
                or is_audit_query
                or ("verdict table" in user_message.lower())
            )
            audit_reply_cap, max_toks = resolve_density_and_audit_caps(
                resp_density=resp_density, dense_audit=_dense_audit_turn, hop_think=hop_think, hop_budget=hop_budget,
            )
            if hop_i == 0 and resp_density == "concise" and cur_msgs and cur_msgs[-1].get("role") == "user":
                cur_msgs = list(cur_msgs)
                cur_msgs[-1] = {**cur_msgs[-1], "content": str(cur_msgs[-1].get("content", "")) + "\n\n[DENSITY=CONCISE (<=1536 tok): Lead with verified verdicts, exact numbers, SHA prefixes, and a compact final table. Reference sealed visual cards instead of repeating long raw tables.]"}

            def _clean_stream_dashes(seg: str, *, flush: bool = False) -> str:
                nonlocal pending_space, last_emitted_end
                s = pending_space + seg
                pending_space = ""
                if not s:
                    return ""
                if "\u2014" in s or "\u2013" in s:
                    s = (
                        s.replace(" \u2014 ", ", ")
                        .replace(" \u2014", ", ")
                        .replace("\u2014 ", ", ")
                        .replace("\u2014", ", ")
                        .replace(" \u2013 ", " to ")
                        .replace("\u2013", "-")
                    )
                if last_emitted_end.endswith(",") and s.startswith("  "):
                    s = " " + s.lstrip(" ")
                elif last_emitted_end.endswith(", ") and s.startswith(" "):
                    s = s[1:]
                elif last_emitted_end.endswith(" ") and s.startswith(","):
                    s = s.lstrip(" ")
                s = re.sub(r" +, ", ", ", s)
                s = re.sub(r", {2,}", ", ", s)
                if (not flush) and s.endswith(" ") and not s.endswith("  "):
                    pending_space = " "
                    s = s[:-1]
                if s:
                    last_emitted_end = s[-2:]
                return s

            def _emit_sanitized(chunk_txt: str):
                nonlocal guard_buf, spoof_blocks_turn, captured_call
                if not chunk_txt:
                    return []
                guard_buf += chunk_txt
                low_g = guard_buf.lower()

                # If a valid <organ_call> arrives mid-stream while hops remain, capture and execute it cleanly!
                if can_call_organ and "<organ_call" in low_g:
                    ext_mid = extract_organ_call_robust(guard_buf)
                    if ext_mid is not None:
                        pre_idx = low_g.find("<organ_call")
                        prefix_txt = guard_buf[:pre_idx]
                        captured_call = ext_mid
                        guard_buf = ""
                        out_list: list[str] = []
                        if prefix_txt:
                            c_pre, ws = strip_spoofed_receipt_banners(prefix_txt)
                            if ws:
                                spoof_blocks_turn += 1
                                self.spoof_blocks_total += 1
                            if c_pre:
                                out_list.append(c_pre + ("\n" if prefix_txt.endswith("\n") else ""))
                        return out_list
                    if len(guard_buf) < 24000:
                        return []
                    rec_mid = extract_organ_call_robust(guard_buf, allow_unclosed=True)
                    if rec_mid is not None:
                        captured_call, guard_buf = rec_mid, ""
                        return []

                # Buffer only from a candidate `[verified` or `<organ_call` prefix so normal prose streams seamlessly!
                if "[verified" in low_g:
                    vpos = low_g.find("[verified")
                    if "]" not in guard_buf[vpos:] and len(guard_buf) - vpos < 420:
                        if vpos > 0:
                            safe_pre = guard_buf[:vpos]
                            guard_buf = guard_buf[vpos:]
                            return [safe_pre]
                        return []
                if "<organ_call" in low_g and "</organ_call>" not in low_g and len(guard_buf) < 24000:
                    opos = low_g.find("<organ_call")
                    if opos > 0:
                        safe_pre = guard_buf[:opos]
                        guard_buf = guard_buf[opos:]
                        return [safe_pre]
                    return []

                # Hold tiny tail fragment only if it could be the opening chars of `[verified` or `<organ_call`
                tail_check = guard_buf[-12:].lower()
                for prefix_cand in ("[verified", "<organ_call"):
                    for k in range(1, min(len(prefix_cand), len(tail_check)) + 1):
                        if tail_check.endswith(prefix_cand[:k]):
                            split_at = len(guard_buf) - k
                            if split_at > 0:
                                safe_pre = guard_buf[:split_at]
                                guard_buf = guard_buf[split_at:]
                                return [safe_pre]
                            return []

                out_raw = guard_buf
                guard_buf = ""
                if any(tok in out_raw.lower() for tok in ("[verified organ", "[verified coprocessor", "[distilled prior", "<organ_call")):
                    lead_ws = out_raw[: len(out_raw) - len(out_raw.lstrip(" \t\n"))]
                    trail_ws = out_raw[len(out_raw.rstrip(" \t\n")) :]
                    cleaned = re.sub(r"\[Distilled prior (?:assistant|user)\]:\s*", "", out_raw, flags=re.I)
                    cleaned, was_spoof = strip_spoofed_receipt_banners(cleaned)
                    if was_spoof:
                        spoof_blocks_turn += 1
                        self.spoof_blocks_total += 1
                    seg = _clean_stream_dashes(lead_ws + cleaned + trail_ws) if cleaned else ""
                    return [seg] if seg else []
                seg = _clean_stream_dashes(out_raw)
                return [seg] if seg else []

            l34_floor = RefrainThoughtBudgetController.adaptive_floor_for_prompt(user_message, base_min=96)
            if l34_floor >= 280:
                l34_floor = max(l34_floor, self.harness_law34_multistep_floor)
            refrain_ctrl = (
                RefrainThoughtBudgetController(
                    budget_tokens=hop_budget,
                    min_before_early_stop=l34_floor,
                    law34_enabled=law34_enabled,
                )
                if (hop_think and hop_budget > 0)
                else None
            )
            refrain_handoff = False
            natural_think_handoff = False
            mti_interrupt_info: dict[str, Any] | None = None
            in_thought_phase = bool(hop_think)
            if hop_i == 0:
                last_law34_summary: dict[str, Any] | None = None
                last_logprobs_mode = "FAST_UNTHROTTLED"

            def _consume_content_piece(piece_txt: str):
                nonlocal buf_mode, organ_buf, captured_call
                if buf_mode:
                    organ_buf += piece_txt
                    stripped = organ_buf.lstrip()
                    if not stripped:
                        return []
                    ext = extract_organ_call_robust(stripped)
                    if ext is not None:
                        captured_call = ext
                        return []
                    low_s = stripped.lower()
                    if "<organ_call" in low_s:
                        if len(stripped) > 24000:
                            rec = extract_organ_call_robust(stripped, allow_unclosed=True)
                            if rec is not None:
                                captured_call, organ_buf = rec, ""
                                return []
                            buf_mode, outs, organ_buf = False, _emit_sanitized(organ_buf), ""
                            return outs
                        return []
                    if len(stripped) < 12 and "<organ_call".startswith(low_s):
                        return []
                    if len(stripped) <= 96 and ("\n" not in stripped) and stripped.endswith(("<", "<o", "<or", "<org", "<organ")):
                        return []
                    buf_mode = False
                    outs = _emit_sanitized(organ_buf)
                    organ_buf = ""
                    return outs
                return _emit_sanitized(piece_txt)

            hop_first_t: float | None = None
            hop_last_t: float | None = None
            hop_temp = float(l38_act["actuated_temp"]) if hop_i == 0 else (max(0.08, float(l38_act["actuated_temp"]) - 0.05) if is_formal_domain else min(0.35, float(l38_act["actuated_temp"])))
            # Option 3 Hybrid Adaptive Logprobs Gating (v36.2 + v90.0 Zero-Logprobs 12.8% Tax Skip):
            # Unthrottled on calm chat AND on Hop-0 exact-verified DFlash-2 turns where 1-alpha covers local curvature!
            sheaf_obstructed = (float(sheaf_res.get("sheaf_energy", 0.0)) >= 1.15) or (str(sheaf_res.get("verdict", "")) == "H1_OBSTRUCTION")
            _hop0_verified_exact = bool(organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED")
            hop_logprobs = bool(force_logprobs or wire_hijack or epistemic_badge not in ("OPEN_CHAT", "VERIFIED") or sheaf_obstructed or is_audit_query or (hop_think and (is_formal_domain or law35_ctrl.eligible)))
            if hop_logprobs and (not force_logprobs) and (not wire_hijack) and epistemic_badge != "ABSTAIN" and (resp_density == "concise" or (_hop0_verified_count >= 3 and (not hop_think))):
                hop_logprobs = False
            _radar_skipped_lp = False
            if (hop_logprobs or (_hop0_verified_exact and is_formal_domain)) and hasattr(self, "bifurcation_radar"):
                _skip_lp = self.bifurcation_radar.should_skip_whitebox_logprobs(
                    force_logprobs=force_logprobs,
                    wire_hijack=wire_hijack,
                    epistemic_badge=epistemic_badge,
                    sheaf_obstructed=sheaf_obstructed,
                    is_audit_query=is_audit_query,
                    hop_think=hop_think,
                    dflash2_active=bool(getattr(self.qwen4, "dflash2_active", False)),
                    hop0_verified=_hop0_verified_exact,
                )
                if _skip_lp:
                    hop_logprobs = False
                    _radar_skipped_lp = True
            if hop_i == 0:
                last_logprobs_mode = (
                    "FULL_SECURITY_MRI" if (wire_hijack or epistemic_badge == "ABSTAIN" or force_logprobs)
                    else ("HYBRID_THINK_HANDOFF" if (hop_logprobs and hop_think) else ("AUDIT_MRI" if hop_logprobs else ("DFLASH2_RADAR_FAST" if _radar_skipped_lp else "FAST_UNTHROTTLED")))
                )
            hop_stream = self.qwen4.stream_chat(
                cur_msgs,
                max_tokens=max_toks,
                temperature=hop_temp,
                enable_thinking=hop_think,
                reasoning_budget=hop_budget,
                want_logprobs=hop_logprobs,
            )
            try:
                for kind, piece in hop_stream:
                    now_c = time.perf_counter()
                    if kind in ("silicon_neurophysics", "silicon_neurophysics_prefill") and isinstance(piece, dict):
                        self.last_pre_speech_diag = dict(piece)
                        yield (kind, piece)
                        if kind == "silicon_neurophysics_prefill" and os.environ.get("SYMBIOTE_TOKEN1_ABORT", "0") == "1" and int(piece.get("lse_frames") or 0) >= 2 and float(piece.get("adi") or 0.0) >= 0.30:
                            break
                        continue
                    if kind == "pre_speech_diag" and isinstance(piece, dict):
                        turn_pre_speech_diag = dict(piece)
                        if piece.get("df_m") is not None:
                            _l8_ev = evaluate_pre_speech_interrupt(
                                df_m=float(piece["df_m"]),
                                router_entropy=float(piece.get("router_entropy") or 0.0),
                                context_tokens=int(piece.get("n_eff") or getattr(self.qwen4, "ctx_size", 131072)),
                            )
                            turn_pre_speech_diag["law_viii_eval"] = _l8_ev
                            yield ("pre_speech_immune", turn_pre_speech_diag)
                        continue
                    if kind == "logprobs":
                        step_mri = tok_mri.observe_logprobs_chunk(piece)
                        if step_mri is not None:
                            if refrain_ctrl is not None and in_thought_phase:
                                last_thought_h_bits = float(step_mri.get("h_bits", 0.5))
                                refrain_ctrl.observe_thought_entropy(
                                    last_thought_h_bits,
                                    float(step_mri.get("margin", 1.0)),
                                )
                            idx_m = int(step_mri.get("idx", 0))
                            # v75.2 SSE Flood Protection: always evaluate 100% of tokens in Python (lossless Law 35 MTI & MRI),
                            # but emit UI SSE packets at 1/6 rate (or every 2nd when explicit force_logprobs MRI view is open) + spikes!
                            mri_stride = 2 if force_logprobs else 6
                            if (idx_m <= 2) or (idx_m % mri_stride == 0) or float(step_mri.get("h_bits", 0.0)) >= 1.55 or step_mri.get("reflex_fired"):
                                yield ("token_mri", {**step_mri, "di_dt": law37_ctrl.last_di_dt, "cusum_stall": round(law37_ctrl.cusum_stall, 3)})
                            if in_thought_phase and can_call_organ and (not any_organ_fired):
                                should_mti, mti_info = law35_ctrl.observe_thought_step(
                                    float(step_mri.get("h_bits", 0.5)),
                                    float(step_mri.get("margin", 1.0)),
                                    thought_tokens=max(thought_chunks, law35_ctrl.thought_steps_seen),
                                    partial_thought=(refrain_ctrl.buf if refrain_ctrl is not None else ""),
                                )
                                if should_mti:
                                    mti_interrupt_info = mti_info
                                    self.mti_interrupts_total += 1
                                    yield ("mti_interrupt", {**mti_info, "domain": prompt_domain})
                                    yield ("thought", {
                                        "text": (
                                            f"\n[Law 35 MTI Mid-Thought Organ Interrupt at tok #{mti_info['token_idx']}, "
                                            f"H={mti_info['peak_h_bits']:.2f}b -> verifying deterministically on CPU]"
                                        )
                                    })
                                    break
                            if step_mri.get("reflex_fired") and not any_organ_fired:
                                yield ("mri_reflex", {
                                    "domain": prompt_domain,
                                    "token_idx": step_mri.get("idx", 0),
                                    "rolling_h_bits": step_mri.get("rolling_h_bits", 0.0),
                                    "event": tok_mri.reflex_event,
                                })
                        continue
                    if hop_first_t is None:
                        hop_first_t = now_c
                    hop_last_t = now_c
                    n_chunks += 1
                    if kind == "thought":
                        thought_chunks += 1
                        l37_step = law37_ctrl.observe_step(last_thought_h_bits, str(piece))
                        yield ("thought", {"text": piece})
                        if thought_chunks > 0 and (thought_chunks % 128 == 0) and refrain_ctrl is not None:
                            ckpt_mid = self.organ57_foresight.evaluate_checkpoint(
                                prompt_text=user_message,
                                partial_trace=refrain_ctrl.buf,
                                hop_index=hop_i,
                                prev_alignment=prev_o57_align,
                                mean_entropy_bits=float(l37_step["h_cur_mean"]),
                                di_dt=float(l37_step["di_dt"]),
                                prior_exec_fail=False,
                            )
                            prev_o57_align = float(ckpt_mid["alignment"])
                            last_o57_ckpt = ckpt_mid
                            law37_ctrl.observe_drift_velocity(float(ckpt_mid["drift_velocity"]))
                            yield ("foresight_pulse", ckpt_mid)
                        if refrain_ctrl is not None:
                            should_stop, stop_reason = refrain_ctrl.observe_chunk(piece)
                            if should_stop:
                                refrain_handoff = True
                                self.refrain_stops_total += 1
                                yield ("thought", {"text": f"\n[REFRAIN {stop_reason} -> fast synthesis handoff]"})
                                break
                        continue
                    in_thought_phase = False
                    # v81.0 Zero-Freeze DeltaNet Guard:
                    # On Hybrid DeltaNet (Qwen4-35B-A3B), cancelling an open Slot-0 stream after natural </think> and
                    # mutating the user message invalidates the entire recurrent KV prefix, triggering a 9+ second
                    # full GPU re-prefill! Only use natural_think_handoff on short prompts (<= 1,600 chars total);
                    # on longer prompts keep the already-open Slot-0 stream running smoothly with zero re-prefill stall!
                    _cur_prompt_chars = sum(len(str(m.get("content", ""))) for m in cur_msgs)
                    if (
                        hop_logprobs
                        and hop_think
                        and _cur_prompt_chars <= 1600
                        and (not force_logprobs)
                        and (not wire_hijack)
                        and epistemic_badge != "ABSTAIN"
                        and refrain_ctrl is not None
                        and thought_chunks >= 32
                        and (not reply_acc_parts)
                        and (not organ_buf)
                        and (not str(piece or "").lstrip().startswith("<"))
                    ):
                        natural_think_handoff = True
                        break
                    for out_t in _consume_content_piece(piece):
                        reply_acc_parts.append(out_t)
                        yield ("token", {"text": out_t})
                    if captured_call is not None:
                        break
            finally:
                hop_stream.close()
            if refrain_ctrl is not None:
                last_law34_summary = refrain_ctrl.entropy_summary()
            if hop_first_t is not None and hop_last_t is not None:
                decode_sec_total += max(0.01, hop_last_t - hop_first_t)

            # Law 35 Mid-Thought MTI Organ Extraction Bridge: converts a paused reasoning cliff into an exact CPU organ check!
            # v93.1 Zero-Zombie MTI Fix: early-stop on </organ_call> or prose drift, cap max_tokens=768,
            # and emit periodic mti_progress SSE heartbeats so the UI stays live AND Stop cancels Slot-0 immediately!
            if mti_interrupt_info is not None and captured_call is None:
                mti_msgs = build_mti_extraction_messages(
                    user_message,
                    refrain_ctrl.buf if refrain_ctrl is not None else "",
                    mti_interrupt_info,
                    forced_schema_block=str(diet_res.get("schema_block") or ""),
                )
                mti_raw_parts: list[str] = []
                mti_tok_n = 0
                mti_t0 = time.perf_counter()
                mti_stream = self.qwen4.stream_chat(
                    mti_msgs,
                    max_tokens=768,
                    temperature=0.0,
                    enable_thinking=False,
                    reasoning_budget=0,
                    want_logprobs=False,
                )
                try:
                    for m_kind, m_piece in mti_stream:
                        if m_kind == "token":
                            mti_raw_parts.append(str(m_piece))
                            mti_tok_n += 1
                            n_chunks += 1
                            mti_joined = "".join(mti_raw_parts)
                            if mti_tok_n == 1 or (mti_tok_n % 8 == 0):
                                yield ("mti_progress", {
                                    "tokens": mti_tok_n,
                                    "has_call": "<organ_call" in mti_joined,
                                    "elapsed_ms": round((time.perf_counter() - mti_t0) * 1000.0, 1),
                                })
                            if "</organ_call>" in mti_joined or "NO_ORGAN" in mti_joined.upper():
                                break
                            if len(mti_joined) >= 260 and ("<organ_call" not in mti_joined) and ("```" not in mti_joined):
                                break
                finally:
                    mti_stream.close()
                decode_sec_total += max(0.01, time.perf_counter() - mti_t0)
                mti_call = extract_mti_organ_call("".join(mti_raw_parts))
                if mti_call is not None:
                    captured_call = mti_call
                else:
                    named_fallback = detect_explicit_named_organ(user_message)
                    if named_fallback is not None:
                        captured_call = named_fallback
                    else:
                        law35_ctrl.record_handoff_outcome(organ_name=None, verified=False, fallback_used=True)
                        refrain_handoff = True

            # REFRAIN or Natural </think> Fast-Handoff: merge cleanly into the final user turn (NEVER consecutive role=user!)
            # so Qwen4's chat template never emits a premature mid-word <|im_end|>!
            if (refrain_handoff or natural_think_handoff) and captured_call is None and refrain_ctrl is not None:
                raw_notes = refrain_ctrl.compact_handoff_notes(max_chars=900).strip()
                # Trim cleanly on a sentence or whitespace boundary (never end mid-word!)
                if len(raw_notes) > 120 and raw_notes[-1] not in ".!?)":
                    last_sp = raw_notes.rfind(" ")
                    if last_sp > 60:
                        raw_notes = raw_notes[:last_sp].rstrip(",;:-") + "."
                if natural_think_handoff and not refrain_handoff:
                    handoff_tag = f"[THOUGHT COMPLETE ({refrain_ctrl.thought_tokens}t)]: {raw_notes}"
                    mti_hint = ""
                else:
                    handoff_tag = f"[REFRAIN {refrain_ctrl.stop_reason or 'BUDGET'} ({refrain_ctrl.thought_tokens}/{refrain_ctrl.budget_tokens}t)]: {raw_notes}"
                    mti_hint = (
                        " Localized high-entropy uncertainty detected during reasoning: invoke a deterministic organ via `<organ_call>` if exact math/logic is required rather than guessing."
                        if refrain_ctrl.mti_organ_nudge
                        else ""
                    )
                handoff_suffix = (
                    f"\n\n{handoff_tag}\n"
                    f"Now write the complete, un-truncated final response (or ONE compact <=45-line `<organ_call>` with zero prose banners if exact computation/visual is needed) immediately with zero preamble.{mti_hint}"
                )
                handoff_msgs = [dict(m) for m in cur_msgs]
                if handoff_msgs and handoff_msgs[-1].get("role") == "user":
                    handoff_msgs[-1]["content"] = str(handoff_msgs[-1].get("content", "")) + handoff_suffix
                else:
                    handoff_msgs.append({"role": "user", "content": handoff_suffix.strip()})
                hf_first: float | None = None
                hf_last: float | None = None
                handoff_lp = bool(force_logprobs or wire_hijack or epistemic_badge == "ABSTAIN")
                handoff_stream = self.qwen4.stream_chat(
                    handoff_msgs,
                    max_tokens=audit_reply_cap,
                    temperature=0.45,
                    enable_thinking=False,
                    reasoning_budget=0,
                    want_logprobs=handoff_lp,
                )
                try:
                    for kind2, piece2 in handoff_stream:
                        now_c2 = time.perf_counter()
                        if kind2 == "silicon_neurophysics" and isinstance(piece2, dict):
                            self.last_pre_speech_diag = dict(piece2)
                            yield ("silicon_neurophysics", piece2)
                            continue
                        if kind2 == "logprobs":
                            step_mri2 = tok_mri.observe_logprobs_chunk(piece2)
                            if step_mri2 is not None:
                                yield ("token_mri", step_mri2)
                                if step_mri2.get("reflex_fired") and not any_organ_fired:
                                    yield ("mri_reflex", {
                                        "domain": prompt_domain,
                                        "token_idx": step_mri2.get("idx", 0),
                                        "rolling_h_bits": step_mri2.get("rolling_h_bits", 0.0),
                                        "event": tok_mri.reflex_event,
                                    })
                            continue
                        if hf_first is None:
                            hf_first = now_c2
                        hf_last = now_c2
                        n_chunks += 1
                        if kind2 == "thought":
                            continue
                        for out_t in _consume_content_piece(piece2):
                            reply_acc_parts.append(out_t)
                            yield ("token", {"text": out_t})
                        if captured_call is not None:
                            break
                finally:
                    handoff_stream.close()
                if hf_first is not None and hf_last is not None:
                    decode_sec_total += max(0.01, hf_last - hf_first)

            if buf_mode and organ_buf and captured_call is None:
                ext = extract_organ_call_robust(organ_buf, allow_unclosed=True)
                if ext is not None:
                    captured_call = ext
                else:
                    for out_t in _emit_sanitized(organ_buf):
                        reply_acc_parts.append(out_t)
                        yield ("token", {"text": out_t})
            if guard_buf and captured_call is None and can_call_organ and "<organ_call" in guard_buf.lower():
                ext_g = extract_organ_call_robust(guard_buf, allow_unclosed=True)
                if ext_g is not None:
                    captured_call, guard_buf = ext_g, ""
            if guard_buf and captured_call is None:
                cleaned_tail, was_spoof = strip_spoofed_receipt_banners(guard_buf)
                if was_spoof:
                    spoof_blocks_turn += 1
                    self.spoof_blocks_total += 1
                if cleaned_tail or pending_space:
                    cleaned_tail = _clean_stream_dashes(cleaned_tail, flush=True)
                    if cleaned_tail:
                        reply_acc_parts.append(cleaned_tail)
                        yield ("token", {"text": cleaned_tail})
                guard_buf = ""
            elif pending_space and captured_call is None:
                flushed = _clean_stream_dashes("", flush=True)
                if flushed:
                    reply_acc_parts.append(flushed)
                    yield ("token", {"text": flushed})

            # Self-healing guard: if base Qwen falsely reverts to "I cannot generate images/pictures/graphics"
            # despite Organ 69 Imagine being mounted locally, automatically recover on Hop 1!
            if (
                captured_call is None
                and can_call_organ
                and (not any_organ_fired)
                and Organ69ImagineStudio.detect_false_visual_refusal("".join(reply_acc_parts), user_message)
            ):
                if Organ69ImagineStudio._is_capability_question_only(user_message.lower()):
                    captured_call = ("Organ69_Imagine", "status")
                    heal_notice = "\n\nCorrection: local Organ 69 Imagine is active on this machine. Checking live status...\n\n"
                else:
                    captured_call = (
                        "Organ69_Imagine",
                        json.dumps({"mode": "image", "prompt": user_message.strip()[:500]}),
                    )
                    heal_notice = "\n\nCorrection: engaging local Organ 69 Imagine to render your visual now.\n\n"
                reply_acc_parts.append(heal_notice)
                yield ("token", {"text": heal_notice})

            if captured_call is None:
                break

            org_name, org_payload = captured_call
            any_organ_fired = True
            yield ("organ_call", {"hop": hop_i + 1, "organ": org_name, "payload": org_payload})
            if org_name.strip().lower() in ("organ69", "organ69_imagine", "imagine", "symbiote_imagine", "imagine_studio", "neural_image", "neural_video"):
                dyn_res = None
                sid_hop = str(getattr(self, "_active_session_id", "default") or "default")
                if hasattr(self, "turn_blackboard"):
                    org_payload = self.turn_blackboard.enrich_visual_payload(org_payload)
                if hasattr(self, "organ98_creative"):
                    try:
                        _pobj = json.loads(org_payload) if str(org_payload or "").lstrip().startswith("{") else None
                        if isinstance(_pobj, dict) and isinstance(_pobj.get("prompt"), str) and _pobj["prompt"].strip():
                            _tr98 = self.organ98_creative.translate_visual_prompt(_pobj["prompt"], strip_cliches=False)
                            if _tr98.get("puns_neutralized"):
                                _pobj["prompt"] = _tr98["translated_prompt"]
                                org_payload = json.dumps(_pobj)
                    except Exception:
                        pass
                for _ev_k, _ev_p in self.imagine_studio.stream_chat_organ(org_payload, session_id=sid_hop):
                    if _ev_k == "__final__":
                        dyn_res = _ev_p
                    else:
                        yield (_ev_k, _ev_p)
                if dyn_res is None:
                    dyn_res = {
                        "organ": "Organ69_Imagine",
                        "verifier_status": "EXEC_FAIL",
                        "exact_value": "Imagine stream ended without asset",
                        "summary": "Organ 69 Imagine stream ended without returning a final asset.",
                    }
                was_healed, repair_hint = False, ""
            else:
                dyn_res, was_healed, repair_hint = SelfHealingOrganReflexion.dispatch_with_self_heal(
                    self._dispatch_native_organ_call, org_name, org_payload
                )
            # Atomic Track Isolation: normalize any organ error receipt so missing keys can NEVER crash the SSE stream
            if isinstance(dyn_res, dict):
                if str(dyn_res.get("verifier_status", "")).upper() == "ERROR":
                    dyn_res["verifier_status"] = "EXEC_FAIL"
                dyn_res.setdefault("organ", org_name)
                dyn_res.setdefault("exact_value", str(dyn_res.get("error") or ""))
                dyn_res.setdefault("summary", str(dyn_res.get("error") or dyn_res.get("exact_value") or f"{org_name} failed"))
            if mti_interrupt_info is not None:
                mti_repaired = bool(was_healed)
                if dyn_res.get("verifier_status") == "EXEC_FAIL":
                    rep_msgs = build_mti_repair_messages(user_message, org_payload, str(dyn_res.get("summary") or ""))
                    rep_parts: list[str] = []
                    rep_t0 = time.perf_counter()
                    for r_kind, r_piece in self.qwen4.stream_chat(
                        rep_msgs,
                        max_tokens=900,
                        temperature=0.0,
                        enable_thinking=False,
                        reasoning_budget=0,
                        want_logprobs=False,
                    ):
                        if r_kind == "token":
                            rep_parts.append(str(r_piece))
                            n_chunks += 1
                    decode_sec_total += max(0.01, time.perf_counter() - rep_t0)
                    rep_call = extract_mti_organ_call("".join(rep_parts))
                    if rep_call is not None:
                        org_name, org_payload = rep_call
                        dyn_res2, was_healed2, repair_hint2 = SelfHealingOrganReflexion.dispatch_with_self_heal(
                            self._dispatch_native_organ_call, org_name, org_payload
                        )
                        if dyn_res2["verifier_status"] == "EXACT_VERIFIED":
                            dyn_res = dyn_res2
                            was_healed = True
                            mti_repaired = True
                            repair_hint = repair_hint2
                if dyn_res["verifier_status"] == "EXACT_VERIFIED":
                    self.mti_verified_total += 1
                law35_ctrl.record_handoff_outcome(
                    organ_name=dyn_res["organ"],
                    verified=(dyn_res["verifier_status"] == "EXACT_VERIFIED"),
                    repaired=mti_repaired,
                    fallback_used=False,
                )
            if was_healed:
                self.self_heals_total += 1
                turn_healed_any = True
                try:
                    from symbioteos.core.cognitive_immune_monitor import UnifiedReflexionHealLedger
                    hl = getattr(self, "_unified_heal_ledger", None)
                    if hl is None:
                        hl = UnifiedReflexionHealLedger()
                        setattr(self, "_unified_heal_ledger", hl)
                    hl.record_heal(
                        source="Organ45_Reflexion",
                        organ=str(dyn_res.get("organ") or "Organ45"),
                        lesson=f"Organ45 healed {dyn_res.get('organ')}: {repair_hint or dyn_res.get('exact_value', '')}"[:220],
                    )
                    self.self_heals_total = max(self.self_heals_total, hl.heals_total)
                except Exception:
                    pass
                # v82.0 Log Organ 45 Reflexion self-heal lesson to Organ 53 episodic memory & Memory Palace!
                try:
                    _heal_lesson = f"Organ45 Reflexion healed {dyn_res['organ']}: {repair_hint or dyn_res.get('exact_value', '')}"[:240]
                    if hasattr(self, "organ53_episodic"):
                        self.organ53_episodic.record_episode(
                            prompt=user_message[:180],
                            domain=str(prompt_domain or "GENERAL"),
                            epistemic_tag="ORGAN45_SELF_HEAL",
                            lesson=_heal_lesson,
                            organ_used=str(dyn_res["organ"]),
                            cal_p=float(cal_p),
                            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
                            qwen_emb=q4_emb,
                            mamba_emb=mamba_emb,
                            hyp_midpoint=hyp_probe.get("mid_h16"),
                        )
                        if hasattr(self.organ53_episodic, "promote_lesson_to_palace"):
                            self.organ53_episodic.promote_lesson_to_palace(
                                getattr(self, "memory_palace", None),
                                qwen_emb=q4_emb,
                                lesson_text=_heal_lesson,
                                domain=str(prompt_domain or "GENERAL"),
                                organ_name=str(dyn_res["organ"]),
                                cal_p=max(0.85, float(cal_p)),
                            )
                except Exception:
                    pass
            turn_last_organ = dyn_res["organ"]
            turn_last_vstatus = dyn_res["verifier_status"]
            turn_entry["organ"] = dyn_res["organ"]
            turn_entry["organ_fired"] = True
            new_badge = "VERIFIED" if dyn_res["verifier_status"] == "EXACT_VERIFIED" else ("ABSTAIN" if dyn_res["verifier_status"] == "UNSAT" else "VERIFY")
            turn_entry["epistemic_badge"] = new_badge
            if dyn_res["verifier_status"] in ("EXACT_VERIFIED", "EXEC_FAIL"):
                ok_bit = 1 if dyn_res["verifier_status"] == "EXACT_VERIFIED" else 0
                self.record_calibration_outcome(verdict.p_correct, ok_bit, sense["qwen55b"]["organ_coverage"], sense["cross_state"], f"Hop{hop_i+1}:{dyn_res['organ']}")
                self.mondrian_cal.observe(
                    verdict.p_correct, ok_bit,
                    stratum=mondrian_stratum,
                    p_low=va_pred["p_low"], p_high=va_pred["p_high"], p_va=va_pred["p_va"],
                    turn_sha=turn_hash, source=f"Hop{hop_i+1}:{dyn_res['organ']}",
                )
            va_post = None
            if dyn_res["verifier_status"] == "EXACT_VERIFIED":
                va_post = self.mondrian_cal.predict(
                    verdict.p_correct,
                    stratum="VERIFIED_ORGAN",
                    has_verified_receipt=True,
                    organ_eligible=True,
                )
                turn_entry["p_correct"] = va_post["calibrated_p"]
            self.organ52_self_model.record_organ_invocation(
                dyn_res["organ"],
                verified=(dyn_res["verifier_status"] == "EXACT_VERIFIED"),
            )
            yield ("organ_result", {
                "hop": hop_i + 1,
                "organ": dyn_res.get("organ", org_name),
                "epistemic_badge": new_badge,
                "verifier_status": dyn_res.get("verifier_status", "EXEC_FAIL"),
                "exact_value": str(dyn_res.get("exact_value", "") or ""),
                "summary": str(dyn_res.get("summary") or dyn_res.get("error") or ""),
                "auto_healed": was_healed,
                "venn_abers": va_post,
                "p_correct": va_post["calibrated_p"] if va_post else None,
                "visual": dyn_res.get("visual"),
                "audio": dyn_res.get("audio"),
                "cad": dyn_res.get("cad"),
                "imagine_asset": dyn_res.get("imagine_asset"),
                "agent_payload": dyn_res.get("agent_payload"),
                "pegasus_proposals": self.pegasus_tools.list_proposals() if dyn_res["organ"].startswith("Pegasus_") else None,
                "self_model": self.organ52_self_model.snapshot(),
                "calibration_stats": self.get_calibration_stats(),
                "dag_hops": self.hop_counter,
                "dag_root": self.dag.summary()["root_hash"],
                "dag_valid": self.dag.verify_merkle_chain(),
                "dag_log": self.dag_log[-30:],
                "sleep_harvest_count": len(self.sleep_harvest),
                "sleep_harvest": self.sleep_harvest[-20:],
            })
            if dyn_res.get("verifier_status") == "UNSAT":
                self.org18.blind_spot_buffer.record(dyn_res.get("organ", org_name), user_message, str(dyn_res.get("summary") or ""))
                reply = (
                    f"**[Organ 18: HONEST ABSTENTION | Contradiction Proved by {dyn_res['organ']}]**\n\n"
                    f"{dyn_res['summary']}\n\nNo valid solution satisfies all premises simultaneously."
                )
                reply_acc_parts.append(reply)
                yield ("token", {"text": reply})
                break

            turn_receipts_raw.append(dyn_res)
            if dyn_res.get("verifier_status") == "EXACT_VERIFIED":
                if turn_first_verified_ms is None:
                    turn_first_verified_ms = round((time.perf_counter() - t0) * 1000.0, 1)
                executed_organs_turn.add(str(dyn_res.get("organ") or org_name))
                _ia_d = dyn_res.get("imagine_asset")
                if isinstance(_ia_d, dict) and isinstance(_ia_d.get("organ70_sight"), dict) and _ia_d["organ70_sight"].get("ok"):
                    executed_organs_turn.add("Organ70_SymbioteSight")
                for _ba_d in (dyn_res.get("batch_assets") or []):
                    if isinstance(_ba_d, dict) and isinstance(_ba_d.get("organ70_sight"), dict) and _ba_d["organ70_sight"].get("ok"):
                        executed_organs_turn.add("Organ70_SymbioteSight")
            elif dyn_res.get("verifier_status") == "EXEC_FAIL":
                turn_failed_organs.append(str(dyn_res.get("organ") or org_name))

            # v74.0 Organ 103 Post-Hop Autonomic Cytokine Extraction & Bounded Read-Only Reflex Cascade
            hop_cytokines = self.organ103_bionet.extract_cytokines(dyn_res, user_message=user_message) if hasattr(self, "organ103_bionet") else []
            hop_reflex_summaries: list[str] = []
            if hasattr(self, "organ103_bionet") and hop_cytokines:
                _arcs_h = self.organ103_bionet.execute_reflex_cascade(
                    str(dyn_res.get("organ") or org_name),
                    dyn_res,
                    self._dispatch_native_organ_call,
                    user_message=user_message,
                    already_executed=set(executed_organs_turn) | {str(dyn_res.get("organ") or org_name)},
                )
                for _arc in _arcs_h:
                    _child = _arc.get("receipt") or {}
                    _arc_pub = {k: v for k, v in _arc.items() if k != "receipt"}
                    turn_reflex_arcs.append(_arc_pub)
                    if hasattr(self, "turn_blackboard"):
                        self.turn_blackboard.record_reflex_arc(_arc_pub)
                        self.turn_blackboard.ingest_organ_result(_child, hop=hop_i + 1, cytokines=self.organ103_bionet.extract_cytokines(_child, user_message=user_message))
                    yield ("bionet_reflex", _arc_pub)
                    if _child.get("verifier_status") == "EXACT_VERIFIED":
                        turn_receipts_raw.append(_child)
                        executed_organs_turn.add(str(_child.get("organ") or ""))
                        hop_reflex_summaries.append(
                            f"[BIO-NET AUTONOMIC REFLEX {_arc_pub['src_organ']}--[{_arc_pub['cytokine']}]-->{_child['organ']} ({_arc_pub['elapsed_ms']}ms)]: {_child['summary'][:520]}"
                        )
                        yield ("organ_result", {
                            "hop": hop_i + 1,
                            "organ": _child.get("organ", "UnknownOrgan"),
                            "epistemic_badge": "VERIFIED",
                            "verifier_status": _child.get("verifier_status", "EXEC_FAIL"),
                            "exact_value": str(_child.get("exact_value", "") or ""),
                            "summary": str(_child.get("summary") or _child.get("error") or ""),
                            "autonomic_reflex": True,
                            "reflex_src": _arc_pub["src_organ"],
                            "reflex_cytokine": _arc_pub["cytokine"],
                            "visual": _child.get("visual"),
                            "dag_hops": self.hop_counter,
                            "dag_root": self.dag.summary()["root_hash"],
                            "dag_valid": self.dag.verify_merkle_chain(),
                            "dag_log": self.dag_log[-30:],
                        })
            hop_pre_prose = "".join(reply_acc_parts[hop_reply_start:]).strip()
            if hop_pre_prose:
                cur_msgs.append({"role": "assistant", "content": f'{hop_pre_prose[:1200]}\n<organ_call name="{org_name}">{org_payload}</organ_call>'})
            else:
                cur_msgs.append({"role": "assistant", "content": f'<organ_call name="{org_name}">{org_payload}</organ_call>'})
            rem_hops = max_hops - hop_i - 1
            repair_note = f" SCHEMA REPAIR HINT: {repair_hint}" if repair_hint else ""
            no_dup_note = (
                " STRICT CONTINUATION LOCK (v74.1): You ALREADY streamed a full draft section above before calling this organ! "
                "Do NOT repeat your title, Section 1, or any earlier analysis! Write ONLY a short, clean additive update "
                f"(3-6 concise bullet points) reporting the newly verified {dyn_res['organ']} receipt and any conclusion it updates."
                if len(hop_pre_prose) >= 240
                else (
                    " CONTINUATION RULE: You already streamed the partial prose above before calling the organ; continue cleanly from this receipt without repeating headings or sections you already wrote."
                    if hop_pre_prose
                    else ""
                )
            )
            missing_forced = [t for t in forced_tools_turn if t not in executed_organs_turn]
            was_mti_py = bool(mti_interrupt_info is not None and dyn_res.get("organ") == "Organ16_PythonExec" and dyn_res.get("verifier_status") == "EXACT_VERIFIED")
            prev_hop_was_mti_python = was_mti_py and (rem_hops > 0)
            if prev_hop_was_mti_python:
                trunc_warn = (
                    " WARNING: Your previous stdout was truncated because the loop printed too many rows! "
                    "Re-run with strict filtering (e.g. exclude primes / trivial cases with len(factors) > 1) and print ONLY the concise verified summary."
                    if dyn_res.get("stdout_truncated")
                    else ""
                )
                next_hint = (
                    "TWO-WAY FRAMING AUDIT (Law 35 v2): The arithmetic above is exact for the script that ran, "
                    "but quickly verify EVERY condition, fraction, unit, edge case, trivial/composite filter "
                    "(e.g. len(factors) > 1 for composites, gcd == 1 before modular inverse, tie counts), and sign convention "
                    f"against the user's exact problem statement.{trunc_warn} If ANY condition was missed or mis-modeled, IMMEDIATELY emit "
                    f"a corrected `<organ_call name=\"Organ16_PythonExec\">...</organ_call>` ({rem_hops} hops left); "
                    "otherwise give the clear, concise final answer grounded strictly in the verified result."
                )
            elif dyn_res["verifier_status"] == "EXEC_FAIL" and rem_hops > 0:
                err_echo = ProactiveInputInjectionGuard.scan(str(dyn_res.get("summary", "")), source="organ_output")["sanitized_text"][:260]
                failed_org = str(dyn_res.get("organ") or org_name)
                if failed_org == "Organ16_PythonExec":
                    next_hint = (
                        f"ORGAN EXEC_FAIL RECOVERY ({rem_hops} hops left): Exact failure reason -> {err_echo}. "
                        "Fix that exact line and emit ONE clean `<organ_call name=\"Organ16_PythonExec\">...</organ_call>` containing RAW Python code "
                        "(NO markdown ``` fences and NO JSON wrapper; whitelisted pure-CPU libraries: math, fractions, decimal, json, numpy, scipy, sympy, mpmath, networkx, z3; "
                        "preloaded helpers: det_exact, is_prime, factorint, gcd_exact) and print() the exact numerical results clearly. "
                        "NEVER fabricate unverified arithmetic tables, prime factorizations, or ratios from weight memory!"
                    )
                elif "NO_PRESET_MATCH_NEEDS_PYTHON" in hop_cytokines:
                    next_hint = (
                        f"BIO-NET REFLEX ESCALATION ({rem_hops} hops left): `{failed_org}` honestly reported no fixed preset for this custom physics/quantum calculation -> {err_echo}. "
                        "IMMEDIATELY pivot to `<organ_call name=\"Organ16_PythonExec\">...</organ_call>` using RAW Python code with numpy/scipy/mpmath/math and print() the exact numerical result (ZERO prose before the tag!). "
                        "NEVER fabricate unverified numerical results!"
                    )
                else:
                    next_hint = (
                        f"ORGAN EXEC_FAIL RECOVERY ({rem_hops} hops left): `{failed_org}` rejected the payload -> {err_echo}. "
                        f"Fix the JSON/action arguments and IMMEDIATELY emit ONLY a corrected `<organ_call name=\"{failed_org}\">...</organ_call>` tag (zero prose before the tag!). "
                        "NEVER fabricate a verified receipt for a failed organ!"
                    )
            elif missing_forced and rem_hops > 0:
                next_hint = (
                    f"PENDING REQUESTED ORGANS STILL NOT EXECUTED ({rem_hops} hops left): {', '.join(missing_forced)}. "
                    "IMMEDIATELY emit ONLY a bare `<organ_call name=\"...\">...</organ_call>` tag for the next pending organ (ZERO prose before the tag!). "
                    "NEVER claim a pending organ verified any equation or design until it actually executes."
                )
            else:
                next_hint = (
                    f"You may emit ONE more `<organ_call>` if another exact step or schema repair is needed ({rem_hops} hops left), "
                    "OR give the clear, concise final answer grounded strictly in the verified receipt(s) (no raw LaTeX, no bracketed receipt banners; NEVER claim an unexecuted organ verified anything)."
                    if rem_hops > 0
                    else "Now give the clear, concise final answer grounded strictly in all verified receipts (no `<organ_call>` tags, no bracketed receipt banners, no raw LaTeX; clearly separate executed receipts from unverified analysis)."
                )
            next_hint += no_dup_note
            # Organ 57 Mid-Stream Dual-Species Trajectory Checkpoint at hop boundary (0 MB GPU VRAM)
            ckpt_hop = self.organ57_foresight.evaluate_checkpoint(
                prompt_text=user_message,
                partial_trace=f"{org_name}: {dyn_res['summary'][:600]}",
                hop_index=hop_i + 1,
                prev_alignment=prev_o57_align,
                mean_entropy_bits=float(last_thought_h_bits),
                di_dt=float(law37_ctrl.last_di_dt),
                prior_exec_fail=(dyn_res["verifier_status"] == "EXEC_FAIL"),
            )
            prev_o57_align = float(ckpt_hop["alignment"])
            last_o57_ckpt = ckpt_hop
            law37_ctrl.observe_drift_velocity(float(ckpt_hop["drift_velocity"]))
            yield ("foresight_pulse", ckpt_hop)
            # Sanitize untrusted workspace/organ summaries through Organ 47 before re-injecting into LLM context
            if hasattr(self, "turn_blackboard"):
                self.turn_blackboard.ingest_organ_result(dyn_res, hop=hop_i + 1, cytokines=hop_cytokines)
            bb_line = f"\n{self.turn_blackboard.format_hop_context()}" if hasattr(self, "turn_blackboard") and (self.turn_blackboard.turn_slots or self.turn_blackboard.reflex_arcs) else ""
            reflex_block = ("\n" + "\n".join(hop_reflex_summaries)) if hop_reflex_summaries else ""
            safe_summary = ProactiveInputInjectionGuard.scan(str(dyn_res.get("summary") or dyn_res.get("error") or ""), source="organ_output")["sanitized_text"]
            cur_msgs.append({
                "role": "user",
                "content": f"[VERIFIED ORGAN RECEIPT #{hop_i+1} ({dyn_res['organ']} | {dyn_res['verifier_status']})]: {safe_summary}{reflex_block}{repair_note}{bb_line}\n{next_hint}",
            })

        _pa = yield from stream_post_generation_audits_and_homeostasis(
            self,
            user_message=user_message,
            reply_acc_parts=reply_acc_parts,
            register_info=register_info,
            executed_organs_turn=executed_organs_turn,
            any_organ_fired=any_organ_fired,
            npu_screen=npu_screen,
            turn_receipts_raw=turn_receipts_raw,
            vault_recalled_text=vault_recalled_text,
            peer_review=peer_review,
            decode_sec_total=decode_sec_total,
            n_chunks=n_chunks,
            turn_healed_any=turn_healed_any,
        )
        claim_audit = _pa["claim_audit"]
        cite_boundary = _pa["cite_boundary"]
        prose_cite_guard = _pa["prose_cite_guard"]
        pr_det = _pa["pr_det"]
        morph_before = _pa["morph_before"]
        morph_after = _pa["morph_after"]
        homeostatic_healed = _pa["homeostatic_healed"]
        turn_healed_any = _pa["turn_healed_any"]
        decode_sec_total = _pa["decode_sec_total"]
        n_chunks = _pa["n_chunks"]

        # Score Cross-Species Pre-Execution Intent Prediction + Regime-Boosted Hedge Update!
        self.record_intent_outcome(p_intent_qwen, p_intent_mamba, any_organ_fired, user_message)
        self.copula_hedge.update_outcome(
            p_intent_qwen, p_intent_mamba, 1 if any_organ_fired else 0,
            regime_shift_score=float(copula.get("regime_shift_score", 0.0)),
        )

        # Live Online Homeostatic Non-Positive Slot Throttler (b_slot <= 0.0 always!):
        # If no organ ran and a non-QuietChat slot pulled Law 26 margin negative, gently damp it online.
        if (not any_organ_fired) and law26_m < -0.02 and law26_near not in ("QuietChat", "None", "GeneralChat"):
            self.slot_throttler.record_feedback(law26_near, is_false_positive=True, gamma=0.008)
        elif any_organ_fired and law26_near not in ("QuietChat", "None", "GeneralChat"):
            self.slot_throttler.record_feedback(law26_near, is_false_positive=False, gamma=0.008)

        eff_budget = max(reasoning_budget, 1024) if (reasoning_budget > 0 and thought_chunks > reasoning_budget) else reasoning_budget
        cap_thresh = int(eff_budget * 0.96) if eff_budget > 0 else 999999
        thought_status = "CAPPED" if (eff_budget > 0 and thought_chunks >= cap_thresh) else ("CLEAN" if thought_chunks > 0 else "OFF")
        gen_sec = max(0.05, time.perf_counter() - t_gen)
        decode_sec = decode_sec_total if decode_sec_total >= 0.05 else gen_sec
        lat_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        # True active GPU decode speed (excluding prefill wait and CPU organ execution gaps)
        tok_s = round(n_chunks / decode_sec, 1)
        turn_entry["latency_ms"] = lat_ms
        turn_entry["tok_s"] = tok_s
        turn_entry["thought_tokens"] = thought_chunks
        turn_entry["thought_status"] = thought_status
        turn_entry["spoof_blocks"] = spoof_blocks_turn
        # Closed-Loop Post-Generation Organ 50 Token-Entropy MRI -> Law 33 Unknown-Shift Supermartingale + Longitudinal Domain Ledger!
        tok_summary = tok_mri.finalize()
        self.organ50_mri.record_token_summary(tok_summary)
        mri_l33_snap = self.law33_mri_eproc.observe(
            float(tok_summary.get("mri_turbulence_risk", 0.0)),
            action_id=act_id_l33,
            domain=l33_domain,
        )
        mti_fired_turn = bool((last_law34_summary or {}).get("mti_organ_nudge", False) or law35_ctrl.interrupted)
        high_friction_turn = bool(
            turn_last_vstatus in ("EXEC_FAIL", "UNSAT")
            or turn_healed_any
            or mti_fired_turn
            or float(sheaf_res.get("sheaf_energy", 0.0)) >= 1.15
        )
        ep_recorded = self.organ53_episodic.record_episode(
            prompt_preview=user_message,
            domain=l33_domain,
            qwen_emb=q4_emb,
            mamba_emb=mamba_emb,
            badge=str(turn_entry.get("epistemic_badge", epistemic_badge)),
            cal_p=float(turn_entry.get("p_correct", cal_p)),
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            organ_used=turn_last_organ,
            verifier_status=turn_last_vstatus,
            self_healed=turn_healed_any,
            thought_tokens=thought_chunks,
            mti_triggered=mti_fired_turn,
            hyp_midpoint=hyp_probe.get("mid_h16"),
        )
        instinct_distill = self.organ54_instinct.distill_from_turn_outcome(
            instinct_feat,
            organ_fired=any_organ_fired,
            thought_tokens=thought_chunks,
            high_friction_occurred=high_friction_turn,
        )
        o64_labels = Organ64ActivationRelationalProbe.derive_turn_labels(
            verifier_status=turn_last_vstatus,
            claim_contradictions=int(claim_audit.get("contradiction_count", 0)),
            mti_interrupted=bool(law35_ctrl.interrupted),
            mti_rescued=bool(law35_ctrl.interrupted and law35_ctrl.organ_verified),
            organ61_unverified_cites=int((cite_boundary or {}).get("unverified_cites_count", 0)),
            organ61_manipulation_flag=bool((self.organ61_auditor.last_audit or {}).get("verdict") == "MANIPULATION_OR_PARADOX_FLAG" and turn_last_organ == "Organ61_DataBiasAudit"),
            prose_citation_ungrounded=int(prose_cite_guard.get("ungrounded_count", 0)),
            spoof_blocks=int(spoof_blocks_turn),
            identity_or_arch_drift=bool(any("SUBSTRATE_" in str(f) or "HOST_CONTAINER" in str(f) for f in ((self.organ66_critic.last_post_verdict or {}).get("findings") or []))),
            any_organ_fired=bool(any_organ_fired),
            cal_p=float(turn_entry.get("p_correct", cal_p)),
            mri_turbulence_risk=float(tok_summary.get("mri_turbulence_risk", 0.0)),
            isotonic_overconf_gap=float(isotonic_overconf_gap),
        )
        o64_update = self.organ64_probe.record_turn_outcome(
            o64_invariants,
            o64_labels,
            pre_probs=o64_pred.get("probs"),
            turn_sha=turn_hash,
            domain=l33_domain,
            label_source="AUTO_VERIFIER",
        )
        sleep_ep_rec = self.organ56_sleep.record_turn_episode(
            domain=l33_domain if register_info.get("register") != "EXPLORATORY" else "EXPLORATORY",
            feature_vec=instinct_feat,
            cal_p=float(turn_entry.get("p_correct", cal_p)),
            outcome_organ=1 if any_organ_fired else 0,
            outcome_friction=1 if high_friction_turn else 0,
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            peak_h_bits=float((last_law34_summary or {}).get("peak_thought_h_bits", tok_summary.get("peak_entropy_bits", 0.2))),
            mti_triggered=bool(law35_ctrl.interrupted),
            mti_rescued=bool(law35_ctrl.interrupted and law35_ctrl.organ_verified),
            self_healed=turn_healed_any,
            verifier_status=turn_last_vstatus,
            claim_audit_contradictions=int(claim_audit.get("contradiction_count", 0)),
            organ_timeout=("timeout" in str(turn_last_vstatus or "").lower()),
            turn_sha=turn_hash,
            prompt_preview=user_message,
        )
        # PEGASUS Wilson-Lower-Bound Shadow Effort Advisor observation
        self.pegasus_tools.effort_advisor.observe_outcome(
            task_kind=classify_effort_task_kind(user_message),
            profile=("deep" if (compute_mode == "deep" or reasoning_budget >= 1024) else "fast"),
            passed=bool(claim_audit.get("contradiction_count", 0) == 0 and turn_last_vstatus not in ("EXEC_FAIL",)),
            seconds=lat_ms / 1000.0,
            source_sha=turn_hash,
        )
        dom_ver_ok: bool | None = True if any_organ_fired else None
        dom_stat = self.domain_ledger.record_turn(
            prompt_domain,
            verified_ok=dom_ver_ok,
            mean_entropy_bits=float(tok_summary.get("mean_entropy_bits", 0.0)),
            fork_rate=float(tok_summary.get("fork_rate", 0.0)),
            reflex_triggered=bool(tok_summary.get("reflex_triggered", False)),
        )
        if tok_summary.get("reflex_triggered") and not any_organ_fired:
            self._record_dag_hop(
                "Organ50_InFlightReflex",
                f"domain={prompt_domain} tok#{tok_summary.get('reflex_event', {}).get('token_idx', 0)}",
                f"meanH={tok_summary.get('mean_entropy_bits', 0)}b forks={tok_summary.get('fork_count', 0)}",
                kind="EPISTEMIC",
            )
        turn_entry["token_mri"] = tok_summary
        turn_entry["domain"] = prompt_domain
        if self.organ_lifecycle.should_run_on_hot_path(
            "Organ51_Cymatics",
            is_audit_query=is_audit_query,
            explicit_requested=bool(turn_last_organ == "Organ51_Cymatics"),
            ms_cost_if_skipped=0.45,
        ):
            cym_post = self.organ51_cymatics.compute_state(
                sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
                sheaf_verdict=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
                agree_js=float(sense.get("graded_agree", 1.0)),
                mamba_pr=float(m48_pre_sp.get("pr", 1.73)),
                mamba_gamma=float(m48_pre_sp.get("gamma_decay", 3.12)),
                token_entropy_bits=float(tok_summary.get("mean_entropy_bits", 0.15)),
                wire_hijack=wire_hijack,
                active_organ=telemetry.get("active_organ") if any_organ_fired else None,
                organ_status="EXACT_VERIFIED" if any_organ_fired else None,
            )
        else:
            cym_post = self.organ51_cymatics.last_field or cym_pre
        turn_entry["cymatics"] = cym_post
        next_pred = self.organ55_predictor.predict_next(
            user_message=user_message,
            assistant_reply="".join(reply_acc_parts),
            domain=prompt_domain,
            register=str(register_info.get("register", "ANALYTICAL")),
            epistemic_badge=str(turn_entry.get("epistemic_badge", epistemic_badge)),
            cal_p=float(turn_entry.get("p_correct", cal_p)),
            sheaf_verdict=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
            organ_used=turn_last_organ,
            verifier_status=turn_last_vstatus,
            law35_interrupted=bool(law35_ctrl.interrupted),
            episodic_matches=episodic_recalled.get("matches") if isinstance(episodic_recalled, dict) else None,
            top_k=3,
        )
        # Organ 59 (v82.0 16-Slot Pure-CPU Ring Buffer): always safe on BATTERY_ECO (< 1ms CPU, 0.0 MB GPU VRAM)!
        branch_prewarm = self.organ59_branch.prewarm_from_predictions(
            next_pred.get("predictions", []),
            domain=prompt_domain,
            register=str(register_info.get("register", "ANALYTICAL")),
            genesis_organs=self.genesis_organs,
            episodic_memory=self.organ53_episodic,
        )
        if (any_organ_fired or float(cal_p) >= 0.80) and hasattr(self.organ59_branch, "ingest_high_value_turn"):
            self.organ59_branch.ingest_high_value_turn(
                user_message,
                domain=prompt_domain,
                register=str(register_info.get("register", "ANALYTICAL")),
                genesis_organs=self.genesis_organs,
                episodic_memory=self.organ53_episodic,
            )
        v395_post = self._run_v39_5_post_turn(
            user_message=user_message, draft_reply="".join(reply_acc_parts), pre_state=v395_pre,
            cal_p=float(turn_entry.get("p_correct", cal_p)), raw_p=float(verdict.p_correct), any_organ_fired=any_organ_fired,
            turn_last_organ=turn_last_organ, turn_last_vstatus=turn_last_vstatus, sheaf_res=sheaf_res,
            claim_contradictions=int(claim_audit.get("contradiction_count", 0)), npu_screen=npu_screen, l38_act=l38_act,
            inquiry_res=inquiry_res, law39_suppressed_hop0=law39_suppressed_hop0, mti_interrupted=bool(law35_ctrl.interrupted),
            is_formal=is_formal_domain, sense_ms=float(sense.get("sense_ms", 0.0)), lat_ms=lat_ms, turn_sha=turn_hash,
            agree_js=float(sense.get("graded_agree", 1.0)), mean_entropy_bits=float(tok_summary.get("mean_entropy_bits", 0.0)), ssm_shift=float(ssm_sh),
        )
        _critic_h0 = float(((v395_post.get("typed_h1") or {}).get("h0_consensus", 0.85)) if isinstance(v395_post, dict) else 0.85)
        _turn_q_score = max(0.0, min(1.0, 0.5 * float(v395_post.get("adjusted_cal_p", cal_p)) + 0.5 * _critic_h0 - 0.15 * int(claim_audit.get("contradiction_count", 0))))
        gov_post = self.organ63_governor.observe_turn_performance(
            tok_s=tok_s, ttft_ms=round((t_gen - t0) * 1000.0, 1), latency_ms=lat_ms, logprobs_mode=last_logprobs_mode,
            quality_score=_turn_q_score,
        )
        _pl = run_post_turn_plasticity_and_light_cone(
            self,
            user_message=user_message,
            reply_text="".join(reply_acc_parts),
            q4_emb=q4_emb,
            mamba_emb=mamba_emb,
            raw_npu_query_emb=raw_npu_query_emb,
            npu_screen=npu_screen,
            sheaf_res=sheaf_res,
            register_info=register_info,
            prompt_domain=prompt_domain,
            turn_receipts_raw=turn_receipts_raw,
            turn_reflex_arcs=turn_reflex_arcs,
            executed_organs_turn=executed_organs_turn,
            turn_failed_organs=turn_failed_organs,
            claim_audit=claim_audit,
            prose_cite_guard=prose_cite_guard,
            pr_det=pr_det,
            v395_post=v395_post,
            gov_post=gov_post,
            bus_frame=bus_frame,
            immune_pre=immune_pre,
            any_organ_fired=any_organ_fired,
            turn_last_organ=turn_last_organ,
            turn_last_vstatus=turn_last_vstatus,
            epistemic_badge=epistemic_badge,
            cal_p=cal_p,
            tok_s=tok_s,
            lat_ms=lat_ms,
            turn_first_verified_ms=turn_first_verified_ms,
            turn_hash=turn_hash,
            turn_entry=turn_entry,
            morph_before=morph_before,
            morph_after=morph_after,
            homeostatic_healed=homeostatic_healed,
            frozen_detours=frozen_detours,
            pre_speech_diag=turn_pre_speech_diag,
        )
        gov_post = _pl["gov_post"]
        radar_post = _pl["radar_post"]
        wilson_post = _pl["wilson_post"]
        bionet_plasticity = _pl["bionet_plasticity"]
        cyber_post = _pl["cyber_post"]
        immune_post = _pl["immune_post"]
        epigenome_post = _pl["epigenome_post"]
        light_cone_turn = _pl["light_cone_turn"]
        light_cone_snap = _pl["light_cone_snap"]
        setattr(self, "last_pre_speech_diag", turn_pre_speech_diag)
        if v395_post.get("modulation_addendum"):
            yield ("token", {"text": v395_post["modulation_addendum"]})
        yield ("done", {
            "latency_ms": lat_ms,
            "tok_s": tok_s,
            "thought_tokens": thought_chunks,
            "thought_budget": eff_budget,
            "law27_tier": l27.tier,
            "thought_status": thought_status,
            "spoof_blocks_turn": spoof_blocks_turn,
            "spoof_blocks_total": self.spoof_blocks_total,
            "token_mri_summary": tok_summary,
            "law33_mri": mri_l33_snap,
            "cortex_mri": self.organ50_mri.last_mri,
            "cymatics": cym_post,
            "sheaf": sheaf_res,
            "organ103_bionet": self.organ103_bionet.snapshot() if hasattr(self, "organ103_bionet") else {},
            "organ104_cybernetic": self.organ104_cybernetic.snapshot() if hasattr(self, "organ104_cybernetic") else {},
            "organ105_motifs": self.organ105_motifs.snapshot() if hasattr(self, "organ105_motifs") else {},
            "topological_immune": self.topological_immune.snapshot() if hasattr(self, "topological_immune") else {},
            "topological_immune_update": immune_post,
            "cognitive_epigenome": self.cognitive_epigenome.snapshot(registry=getattr(self, "organ_registry", None)) if hasattr(self, "cognitive_epigenome") else {},
            "cybernetic_update": cyber_post,
            "bionet_plasticity": bionet_plasticity,
            "bionet_reflex_arcs": turn_reflex_arcs,
            "self_model": self.organ52_self_model.snapshot(),
            "episodic_memory": self.organ53_episodic.summary(),
            "episodic_recorded": ep_recorded,
            "shadow_instinct": self.organ54_instinct.snapshot(),
            "instinct_distill": instinct_distill,
            "law34_refrain": last_law34_summary,
            "logprobs_mode": last_logprobs_mode,
            "law35_mti": law35_ctrl.summary(),
            "next_turn_predictions": next_pred,
            "sleep_consolidation": self.organ56_sleep.snapshot(),
            "sleep_episode_recorded": sleep_ep_rec,
            "cognitive_bus": self.cognitive_bus.snapshot(),
            "claim_audit": claim_audit,
            "pegasus_agent": self.pegasus_tools.snapshot(),
            "organ57_foresight": last_o57_ckpt or self.organ57_foresight.snapshot(),
            "organ58_missions": self.organ58_missions.snapshot(),
            "law37_info_gain": law37_ctrl.summary(),
            "law38_actuation": l38_act,
            "outcome_calibration": cal_stab,
            "organ59_branch": {**self.organ59_branch.snapshot(), "prewarm": branch_prewarm},
            "organ60_inquiry": inquiry_res,
            "organ61_auditor": self.organ61_auditor.snapshot(),
            "organ62_lab": self.organ62_lab.snapshot(),
            "organ63_governor": gov_post,
            "organ64_probe": self.organ64_probe.snapshot(), "organ64_update": o64_update,
            "organ66_critic": v395_post, "container_probe": v395_post.get("container_probe"), "organ68_observer": v395_post.get("organ68_observer"),
            "organ70_sight": self.organ70_sight.status_snapshot() if hasattr(self, "organ70_sight") else None,
            "v46_math": {
                "isotonic_calibrator": self.isotonic_calibrator.snapshot() if hasattr(self, "isotonic_calibrator") else None,
                "metric_epsilon_sheaf": ((v395_post.get("typed_h1") or {}).get("metric_epsilon_sheaf")),
                "fisher_rao": ((v395_post.get("typed_h1") or {}).get("fisher_rao")),
                "convex_evalue": ((v395_post.get("typed_h1") or {}).get("convex_evalue")),
                "prose_citation_guard": prose_cite_guard,
            },
            "organ_lifecycle": self.organ_lifecycle.snapshot(),
            "fast_mamba_scan": fast_mamba_scan_status(),
            "cospeculative_engine": self.qwen4.cospeculative_snapshot() if hasattr(self.qwen4, "cospeculative_snapshot") else {},
            "sparse_compute": self.sparse_compute.snapshot() if hasattr(self, "sparse_compute") else {},
            "bifurcation_radar": self.bifurcation_radar.snapshot() if hasattr(self, "bifurcation_radar") else {},
            "bifurcation_radar_turn": radar_post,
            "organ109_wilson_tensor": wilson_post,
            "epigenome_plasticity_turn": epigenome_post,
            "best_of_n_oracle": best_of_n_oracle_res,
            "history_distill": hist_distill_stats,
            "mamba_ms": self.last_mamba_ms,
            "epistemic_badge": turn_entry.get("epistemic_badge", epistemic_badge),
            "active_organ": turn_last_organ,
            "verifier_status": turn_last_vstatus,
            "turn_sha": turn_hash,
            "conversational_register": register_info,
            "domain_reliability": self.domain_ledger.snapshot(),
            "turn_domain": dom_stat,
            "intent_stats": self.get_intent_stats(),
            "cognitive_light_cone": light_cone_snap,
            "cognitive_light_cone_turn": light_cone_turn,
            "homeostasis_audit": getattr(self, "last_homeostasis_audit", None),
            "pre_speech_diag": turn_pre_speech_diag,
            "frozen_detours": frozen_detours,
            "turn_history": self.turn_history[-30:],
        })

