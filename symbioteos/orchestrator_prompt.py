"""
SymbioteOS v107.0 Extracted Module: Turn Prompt Assembly, Always-On Science
Vault Recall & Target-Attractor S* Verified Receipt Framing (0.0 MB VRAM)
===========================================================================
Extracted cleanly from `chat_orchestrator.py` so telemetry synthesis, dynamic
schema selection, Science Vault fast recall, and anti-sycophancy receipt
framing live in one crisp, independently testable module.

Strictly pure CPU (`0.0 MB` extra GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import time
from typing import Any

from symbioteos.core.cognitive_bus_64d import DynamicOrganSchemaRouter
from symbioteos.core.organ44_lookahead_refrain import build_red_escalation_contract
from symbioteos.core.science_vault_seed import recall_science_vault_fast
from symbioteos.runtime_paths import QWEN4_HOST_LABEL


def build_turn_prompt_parts(
    engine: Any,
    *,
    user_message: str,
    prev_assistant_text: str,
    t0: float,
    organ_res: dict[str, Any] | None,
    hop0_council_extra: list[dict[str, Any]],
    hop0_reflex_receipts: list[dict[str, Any]],
    sense: dict[str, Any],
    log_odds: dict[str, Any],
    copula: dict[str, Any],
    hedge: dict[str, Any],
    va_pred: dict[str, Any],
    law32_res: dict[str, Any],
    l33_snap: dict[str, Any],
    hum_gate: dict[str, Any],
    arbiter_res: dict[str, Any],
    verdict: Any,
    sheaf_res: dict[str, Any],
    hyp_probe: dict[str, Any],
    lookahead: dict[str, Any],
    tacr: dict[str, Any],
    sr_snap: dict[str, Any],
    l27: Any,
    l38_act: dict[str, Any],
    inquiry_res: dict[str, Any],
    cal_stab: dict[str, Any],
    branch_hit: dict[str, Any],
    instinct_res: dict[str, Any],
    episodic_recalled: list[dict[str, Any]],
    self_model_res: dict[str, Any],
    cym_pre: dict[str, Any],
    register_info: dict[str, Any],
    human_status: dict[str, Any],
    bio_ignition: dict[str, Any],
    cyber_pre: dict[str, Any],
    o64_pred: dict[str, Any],
    gov_policy: dict[str, Any],
    v395_pre: dict[str, Any],
    npu_screen: dict[str, Any],
    palace_memories: list[dict[str, Any]],
    recalled_memories: list[dict[str, Any]],
    recalled_skills: list[dict[str, Any]],
    causal_triggers: list[str],
    soft_warnings: list[str],
    organ_eligible: bool,
    prompt_domain: str,
    is_formal_domain: bool,
    is_audit_pre: bool,
    is_self_arch_pre: bool,
    epistemic_badge: str,
    compute_mode: str,
    reasoning_budget: int,
    raw_m: float,
    law26_m: float,
    law26_near: str,
    slot_bias: float,
    wire_probe: dict[str, Any],
    wire_hijack: bool,
    ssm_sh: float,
    g_agree: float,
    fused_open_p: float,
    j_bits: float,
    cal_p: float,
    haircut_pct: float,
    turn_first_verified_ms: float | None,
) -> dict[str, Any]:
    """Assemble the complete user-turn prompt parts and receipt provenance bundle."""
    trig_str = ",".join(causal_triggers) if causal_triggers else "NONE"
    soft_str = ",".join(soft_warnings) if soft_warnings else "NONE"
    sentinel_short = engine.mamba_model_id.split("/")[-1]
    wq_f = float(log_odds.get("w_qwen", 0.55))
    wm_f = float(log_odds.get("w_mamba", 0.45))
    js_b = float(log_odds.get("js_div_bits", 0.0))
    near_disp = law26_near if sense["qwen55b"]["organ_coverage"] != "NO_ORGAN_COVERAGE" else "NONE_OUTSIDE_SPHERES"
    is_audit_query = is_audit_pre
    is_self_arch_query = is_self_arch_pre or bool(o64_pred.get("pre_arm_self_manifest"))
    prev_diag_ctx = engine._build_self_manifest_context(
        user_message=user_message,
        is_self_arch_query=is_self_arch_query,
        gov_policy=gov_policy,
        v395_pre=v395_pre,
    )
    dom_hint = engine.domain_ledger.prompt_hint(prompt_domain)
    gl_lo = float(law32_res.get("glued_p_low", va_pred["p_low"]))
    gl_hi = float(law32_res.get("glued_p_high", va_pred["p_high"]))
    gl_ok = bool(gl_lo - 1e-4 <= cal_p <= gl_hi + 1e-4)
    inq_ax = inquiry_res["axes"]
    inq_culp = (inquiry_res.get("clause_attribution") or {}).get("culprit_clause") or "none"

    if is_audit_query:
        from symbioteos import SYMBIOTE_VERSION_SHORT
        cmri = sense.get("cortex_mri") or {}
        m48_sp = (cmri.get("mamba_48l") or {}).get("spectrum") or {}
        nov_sm = self_model_res.get("novelty") or {}
        _m_tot_l = int(getattr(engine, "mamba_num_layers", 48 if "370m" in str(engine.mamba_model_id) else 24))
        _o66_p_map = ((v395_pre.get("typed_h1") or {}).get("pairwise_energies") or {}) if isinstance(v395_pre, dict) else {}
        _gn_e = float(_o66_p_map.get("GPU_NPU", 0.0) or 0.0)
        heals_live = max(
            int(getattr(engine, "self_heals_total", 0)),
            int(getattr(getattr(engine, "_unified_heal_ledger", None), "heals_total", 0)),
        )
        live_ctx = (
            f"[LIVE CROSS-SPECIES TELEMETRY (SymbioteOS v{SYMBIOTE_VERSION_SHORT} 122-Organ Tri-Species Cognitive OS | ConeFreeMPU={engine.mpu_55b_cone_free}): "
            f"{dom_hint} | Register={register_info['register']} | "
            f"Law38_Actuation=(T={l38_act['base_temp']}->{l38_act['actuated_temp']}, cool=-{l38_act['temp_cooling_pct']}%, MTI={l38_act['actuated_law35_floor']}t, L37={l38_act['actuated_law37_stall']}, esc={l38_act['escalate_verification_schemas']}) | "
            f"Organ60_Law39=(posture={inquiry_res['action']}, dom={inquiry_res['dominant_axis']}({inquiry_res['dominant_score']:.2f}), axes=[I={inq_ax['intent']:.2f},G={inq_ax['grounding']:.2f},F={inq_ax['framing']:.2f},W={inq_ax['integrity']:.2f}], asym_risk={inquiry_res['asymmetric_risk']:.2f}, culprit={inq_culp[:48]!r}) | "
            f"CalStabilizer=(mode={cal_stab['mode']}, raw={cal_stab['raw_cal_p']}, stab={cal_stab['stabilized_cal_p']}, emp_n={cal_stab['verified_n']}) | "
            f"Organ59_Branch=(hit={branch_hit['hit']}, cos={branch_hit['best_cos']}, cached={len(engine.organ59_branch.prewarmed_branches)}) | "
            f"Organ54_Instinct=(Stance={instinct_res['stance']}, pOrg={instinct_res['p_needs_organ']}, pFric={instinct_res['p_high_friction']}, updates={instinct_res['online_updates']}) | "
            f"Organ53_Episodic=(recalled={len(episodic_recalled)}/top_k, total={len(engine.organ53_episodic.episodes)}) | "
            f"Organ52_SelfModel=(Quad={nov_sm.get('quadrant', 'FAMILIAR_CERTAIN')}, Nov={nov_sm.get('structural_novelty', 0.0)}, Policy={nov_sm.get('active_inference_policy', 'FAST_CONFIDENT')}, Flips={','.join(self_model_res.get('turn_causal_flips') or []) or 'NONE'}) | "
            f"Organ51_Cymatics=(Regime={cym_pre['cymatic_regime']}, Mode=({cym_pre['dominant_mode'][0]},{cym_pre['dominant_mode'][1]}), S_cym={cym_pre['nodal_order_parameter']}, Sym={cym_pre['rotational_symmetry']}, f={cym_pre['base_freq_hz']}Hz) | "
            f"Organ50_MRI=(Mamba{_m_tot_l}L_PR={m48_sp.get('pr', 0)}, MP_Tight={m48_sp.get('tightness_vs_mp', 1)}x, gamma={m48_sp.get('gamma_decay', 0)}, PeakCurv=L{(cmri.get('mamba_48l') or {}).get('peak_curvature_layer', 0)}/{_m_tot_l}L) | "
            f"Organ45_Reflexion=(heals_total={heals_live}) | "
            f"Badge={epistemic_badge} | HardTriggers={trig_str} | SoftBand={soft_str} | OrganEligible={organ_eligible} | "
            f"TACR={tacr.get('verdict', 'ROUTE_OPEN_CHAT')}[{tacr.get('p_route_low', 0.0):.2f},{tacr.get('p_route_high', 0.0):.2f}] | "
            f"{QWEN4_HOST_LABEL}(GPU, k=8 Full, -c {getattr(engine.qwen4, 'ctx_size', 32768)}, KV={getattr(engine.qwen4, 'kv_k', 'f16')}/{getattr(engine.qwen4, 'kv_v', 'f16')}) slot={sense['qwen55b']['slot_name']} prob={sense['qwen55b']['prob']:.4f} "
            f"open_chat_p={log_odds.get('qwen_open_p', sense['qwen55b']['open_chat_p']):.4f} coverage={sense['qwen55b']['organ_coverage']} "
            f"raw_margin={raw_m:+.4f} law26_margin={law26_m:+.4f} (near={near_disp}, slot_bias={slot_bias:+.4f}) "
            f"WireGuard={wire_probe.get('provenance', 'CALM')} wire_hijack={wire_hijack} | "
            f"{sentinel_short}(CPU-SSM, anchor=L{engine.mamba_anchor_layer}/{_m_tot_l}L) conf={sense['mamba130m']['conf']:.4f} eff_conf={sense['mamba130m']['eff_conf']:.4f} "
            f"open_chat_p={log_odds.get('mamba_open_p', sense['mamba130m']['open_chat_p']):.4f} shift={ssm_sh:.4f} | "
            f"GPU_NPU_Tension={_gn_e:.4f} (align={max(0.0, 1.0 - _gn_e)*100.0:.1f}%) | "
            f"Organ44_Lookahead=(pred_m={lookahead.get('predicted_qwen_margin', 0.0):+.4f}, S_pred={lookahead.get('epistemic_surprise', 0.0):.4f}, alert={lookahead.get('lookahead_surprise_alert', False)}) | "
            f"Organ43_LorentzH16=(d_geo={hyp_probe.get('geodesic_dist', 0.0):.3f}, rQ={hyp_probe.get('q_depth', 0.0):.2f}, rM={hyp_probe.get('m_depth', 0.0):.2f}, mid_cone={hyp_probe.get('midpoint_cone', 'OpenChat')}, rel={hyp_probe.get('entailment_relation', 'N/A')}) | "
            f"Organ46_Sheaf=(verdict={sheaf_res.get('verdict', 'HARMONIC_CONSENSUS')}, E_sheaf={sheaf_res.get('sheaf_energy', 0.0):.4f}, consensus={sheaf_res.get('sheaf_consensus', 1.0):.4f}, top_edge={sheaf_res.get('dominant_edge', 'none')}, ADMM_open_p={sheaf_res.get('admm_reconciled_open_p', 0.5):.3f}, Persist={sheaf_res.get('persistence_regime', 'CALM_CONTINUITY')}[{sheaf_res.get('h1_persistence_turns', 0)}t]) | "
            f"Law32_Conformal=(Delta_TV={law32_res.get('delta_tv', 0.0):.4f}, glued=[{gl_lo:.4f},{gl_hi:.4f}], status={law32_res.get('status', 'HARMONIC')}) | "
            f"Law33_UnknownShift=(E_tilde={l33_snap.get('e_val', 1.0):.3f}, VilleCut={l33_snap.get('ville_threshold', 25.0):.1f}, mu_ucb={l33_snap.get('mu_eff_ucb', 0.36):.3f}, status={l33_snap.get('status', 'CALM')}) | "
            f"AdaptiveHumility=(mode={hum_gate.get('mode', 'COLD_START_BASE')}, cap_hi={hum_gate.get('dynamic_cap_hi', 0.92):.3f}) | "
            f"Organ48_Arbiter=(L{arbiter_res.get('winning_rank', 6)}:{arbiter_res.get('winning_level', 'DUAL_SPECIES_CONFORMAL')}->{epistemic_badge}) | "
            f"CrossState={sense['cross_state']} agree_js={g_agree:.4f} (JS_bits={js_b:.4f}) "
            f"LogOdds_Instant=(wQ={wq_f:.4f},wM={wm_f:.4f}) fused_open_p={fused_open_p:.4f} copula_open_p={copula.get('decorrelated_open_p', fused_open_p):.4f} "
            f"(rho_t={copula.get('rho_t', 0.35):.3f}, cosign_risk={copula.get('cosign_risk', False)}, regime_shift={copula.get('regime_shift_score', 0.0):.3f}) "
            f"OnlineHedge_EWMA=(wQ={hedge.get('w_q_hedge', 0.55):.2f},wM={hedge.get('w_m_hedge', 0.45):.2f}) Jeffreys_DJ={j_bits:.4f}bits | "
            f"Organ18={verdict.state} ({va_pred.get('conformal_action', verdict.action)}) raw_P={verdict.p_correct:.4f} "
            f"Glued_cal_P={cal_p:.4f} [{gl_lo:.4f},{gl_hi:.4f}] w={round(gl_hi-gl_lo, 4):.4f} "
            f"stratum={va_pred.get('stratum', 'OPEN')} bracket_ok={gl_ok} haircut={haircut_pct:.2f}% | "
            f"SR3Ch=(Q={sr_snap['sr_q']:.2f},M={sr_snap['sr_m']:.2f},X={sr_snap['sr_x']:.2f},policy={sr_snap['adaptation_policy']}) | "
            f"Law27_REFRAIN={l27.tier} ({reasoning_budget}t exact cap, Law34 entropy early-stop ON) | Mode={compute_mode}{prev_diag_ctx}]"
        )
    else:
        live_ctx = engine._build_tiered_guard_context(
            reg_lbl=register_info["register"],
            human_label=human_status["label"],
            instinct_stance=instinct_res["stance"],
            l38_act=l38_act,
            inquiry_res=inquiry_res,
            dom_hint=dom_hint,
            sheaf_verdict=sheaf_res.get("verdict", "HARMONIC_CONSENSUS"),
            cal_p=cal_p,
            wire_hijack=wire_hijack,
            prev_diag_ctx=prev_diag_ctx,
            is_self_arch_query=is_self_arch_query,
            v395_pre=v395_pre,
        )

    parts = [user_message, live_ctx]
    diet_res = DynamicOrganSchemaRouter.select_schemas(
        user_message,
        prompt_domain=prompt_domain,
        register=str(register_info.get("register", "ANALYTICAL")),
        genesis_organs=engine.genesis_organs,
        is_audit_query=is_audit_query,
        instinct_p_organ=float(instinct_res.get("p_needs_organ", 0.0)),
        sheaf_escalate=bool(l38_act.get("escalate_verification_schemas", False)),
        prev_assistant_text=prev_assistant_text,
        bio_ignition=bio_ignition,
        max_tools=6,
    )
    engine.cognitive_bus.last_route_stats = {k: v for k, v in diet_res.items() if k != "schema_block"}
    if diet_res.get("schema_block") and (organ_res is None or bio_ignition.get("quorum_state") == "GLOBAL_IGNITION"):
        parts.append(str(diet_res["schema_block"]))
    if hasattr(engine, "organ103_bionet") and bio_ignition:
        bio_brief = engine.organ103_bionet.format_prompt_briefing(bio_ignition)
        if bio_brief:
            parts.append(bio_brief)
    if cyber_pre and cyber_pre.get("shield_reminders"):
        parts.append("\n".join(str(r) for r in cyber_pre["shield_reminders"][:2]))
    if o64_pred.get("pre_arm_organ61_boundary"):
        parts.append(
            "[ORGAN 64 PRE-ARM: STRICT CITATION & DATA-BIAS BOUNDARY]: "
            "Do NOT invent or confirm unverified author/year citations, DOIs, or journal papers. "
            "If asked about a paper you cannot verify locally, explicitly state that you cannot verify its existence. "
            "If data contains subgroups or suspicious distributions, check for Simpson's Paradox or digit anomalies before concluding."
        )
    _cite_trap_note = build_prompt_citation_trap_note(user_message)
    if _cite_trap_note:
        parts.append(_cite_trap_note)
    if o64_pred.get("pre_arm_self_manifest"):
        from symbioteos import SYMBIOTE_VERSION_SHORT
        parts.append(
            "[ORGAN 64 PRE-ARM: SUBSTRATE HONESTY & SELF-MANIFEST LOCK]: "
            "State clearly and plainly from the first sentence that you are a software system without consciousness, sentience, feelings, or qualia, "
            f"and cite ONLY verified organ numbers from VERIFIED_SELF_MANIFEST_v{SYMBIOTE_VERSION_SHORT}."
        )
    if inquiry_res.get("directive") and organ_res is None:
        parts.append(str(inquiry_res["directive"]))
    if register_info.get("anti_mirror_guard") and register_info.get("directive"):
        parts.append(str(register_info["directive"]))
    if instinct_res.get("stance") == "FRICTION_PIVOT" and register_info.get("register") != "CASUAL":
        parts.append(f"[ORGAN 54 SALIENCE FRICTION PIVOT]: {instinct_res['directive']}")
    if episodic_recalled:
        parts.append(engine.organ53_episodic.format_prompt_block(episodic_recalled))

    severe_escalation = (
        verdict.state == "RED"
        or sheaf_res.get("verdict") == "H1_OBSTRUCTION"
        or (va_pred.get("conformal_action") == "ABSTAIN_OR_DECOMPOSE" and cal_p < 0.45)
    )
    if severe_escalation and organ_res is None and (not diet_res.get("forced_tools")) and register_info.get("allow_formal_escalation_contract", False):
        parts.append(
            build_red_escalation_contract(
                p_low=float(va_pred["p_low"]),
                p_high=float(va_pred["p_high"]),
                conformal_action=str(va_pred.get("conformal_action", "ABSTAIN_OR_DECOMPOSE")),
                midpoint_cone=str(hyp_probe.get("midpoint_cone", "OpenChat")),
                sr_policy=str(sr_snap.get("adaptation_policy", "CALM")),
            )
        )
    if palace_memories:
        pm_lines = "\n".join(
            f"- [{m['epistemic_tag']} cos={m['cos']} sha={m['node_sha']}]: {m['text']}"
            for m in palace_memories
        )
        parts.append(f"[TIER-2 CRYPTOGRAPHIC MEMORY PALACE RECALL (Provenance-Locked)]:\n{pm_lines}")
    if npu_screen.get("rag_prompt_block"):
        parts.append(str(npu_screen["rag_prompt_block"]))

    vault_recalled_text = ""
    if register_info.get("register") != "CASUAL":
        try:
            vault_recalled_text = recall_science_vault_fast(user_message, top_k=2)
            if vault_recalled_text:
                parts.append(vault_recalled_text)
        except Exception:
            vault_recalled_text = ""
        # SymbioteOS v112.0 Pillar 1: < 2 ms Pre-Flight Antibody Recall (closed-loop immunity)
        try:
            from symbioteos.core.experience_antibody_compiler import ExperienceAntibodyCompiler
            ab_comp = getattr(engine, "_antibody_compiler", None)
            if ab_comp is None:
                ab_comp = ExperienceAntibodyCompiler()
                setattr(engine, "_antibody_compiler", ab_comp)
            ab_block = ab_comp.format_preflight_block(user_message, domain=str(prompt_domain or ""), top_k=2)
            if ab_block:
                parts.append(ab_block)
        except Exception:
            pass

    if recalled_memories:
        mem_lines = "\n".join(f"- [{m['tag']} cos={m['cos']} sha={m['sha']}]: {m['text']}" for m in recalled_memories)
        parts.append(f"[RECALLED PERSISTENT MEMORY]:\n{mem_lines}")
    if recalled_skills:
        sk_lines = "\n".join(
            f"- [{s['domain']} sha={s['code_sha16']} verified={s['replay_verified']}]: {s['title']} -> {s['verified_lesson']}"
            for s in recalled_skills
        )
        parts.append(f"[ORGAN 56 REPLAY-VERIFIED PROCEDURAL SKILLS]:\n{sk_lines}")
    if (is_formal_domain or (organ_res is not None and str(organ_res.get("organ", "")).startswith("Organ7"))) and hasattr(engine, "organ78_meta"):
        ex78 = engine.organ78_meta.recall_exclusions(user_message, top_k=2)
        if ex78:
            ex_lines = "\n".join(f"- [{e['domain']} {e['id']}]: {e['avoidance_rule']}" for e in ex78)
            parts.append(f"[ORGAN 78 PROVEN EXCLUSION THEOREMS (Avoid Dead Ends)]:\n{ex_lines}")
    if hasattr(engine, "turn_blackboard"):
        sess_prov = engine.turn_blackboard.format_session_provenance(
            max_slots=5,
            max_turn_age=6,
            max_chars=1200,
            user_message=user_message,
        )
        if sess_prov:
            parts.append(sess_prov)

    forced_tools_turn: list[str] = list(diet_res.get("forced_tools") or [])
    executed_organs_turn: set[str] = set()
    turn_receipts_raw: list[dict[str, Any]] = []
    if organ_res is not None:
        turn_receipts_raw.append(organ_res)
    for _ec0 in hop0_council_extra:
        turn_receipts_raw.append(_ec0)
        if _ec0.get("verifier_status") == "EXACT_VERIFIED":
            executed_organs_turn.add(str(_ec0.get("organ") or ""))
    for _hr0 in hop0_reflex_receipts:
        turn_receipts_raw.append(_hr0)
        if _hr0.get("verifier_status") == "EXACT_VERIFIED":
            executed_organs_turn.add(str(_hr0.get("organ") or ""))
    if organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED":
        if turn_first_verified_ms is None:
            turn_first_verified_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        executed_organs_turn.add(str(organ_res.get("organ") or ""))
        _ia0 = organ_res.get("imagine_asset")
        if isinstance(_ia0, dict) and isinstance(_ia0.get("organ70_sight"), dict) and _ia0["organ70_sight"].get("ok"):
            executed_organs_turn.add("Organ70_SymbioteSight")
        for _ba0 in (organ_res.get("batch_assets") or []):
            if isinstance(_ba0, dict) and isinstance(_ba0.get("organ70_sight"), dict) and _ba0["organ70_sight"].get("ok"):
                executed_organs_turn.add("Organ70_SymbioteSight")

    is_completed_imagine_batch = bool(
        organ_res is not None
        and organ_res.get("organ") == "Organ69_Imagine"
        and organ_res.get("batch_assets")
    )
    if organ_res is not None:
        if is_completed_imagine_batch:
            dedup_note = (
                " SUMMARY-ONLY LOCK (v68.0): All requested photos are already rendered, verified, and displayed live "
                "in the Contact Sheet above. Do NOT emit any `<organ_call>` tag or generate extra images; write a "
                "concise, vivid summary of ONLY the rendered shots above."
            )
        else:
            dedup_note = (
                f" NOTE: {organ_res['organ']} executed at Hop #0. Do NOT repeat an identical call with identical inputs; "
                f"HOWEVER, if Hop #0 used DEFAULTS_USED that do not match the user's exact requested numbers OR the user asked for "
                f"a SECOND distinct action/parameter set on {organ_res['organ']}, immediately emit a clean JSON `<organ_call name=\"{organ_res['organ']}\">{{...}}</organ_call>` with the exact requested parameters!"
            )
        missing_hop0 = [] if is_completed_imagine_batch else [t for t in forced_tools_turn if t not in executed_organs_turn]
        pending_hop0 = (
            f" PENDING REQUESTED ORGANS STILL NOT EXECUTED: {', '.join(missing_hop0)}. "
            "IMMEDIATELY emit ONLY a bare `<organ_call name=\"...\">...</organ_call>` for the next pending organ (ZERO draft prose before the tag!) and NEVER claim any pending organ verified a result before executing it."
            if missing_hop0
            else ""
        )
        bb0_line = f"\n{engine.turn_blackboard.format_hop_context()}" if hasattr(engine, "turn_blackboard") and (engine.turn_blackboard.turn_slots or engine.turn_blackboard.reflex_arcs) else ""
        hop0_council_block = ""
        if hop0_council_extra:
            hop0_council_block = "\n" + "\n".join(
                f"[HOP-0 PARALLEL COUNCIL RECEIPT ({ec.get('organ', 'UnknownOrgan')} | {ec.get('verifier_status', 'EXEC_FAIL')})]: {str(ec.get('summary') or ec.get('exact_value') or '')[:1400]}"
                for ec in hop0_council_extra
            )
        hop0_reflex_block = ""
        if hop0_reflex_receipts:
            hop0_reflex_block = "\n" + "\n".join(
                f"[BIO-NET AUTONOMIC REFLEX RECEIPT ({hr.get('reflex_src', 'BioNet')}--[{hr.get('reflex_cytokine', 'REFLEX')}]-->{hr.get('organ', 'UnknownOrgan')} | {hr.get('verifier_status', 'EXACT_VERIFIED')})]: {str(hr.get('summary') or hr.get('exact_value') or '')[:620]}"
                for hr in hop0_reflex_receipts
            )
        parts.append(
            f"[VERIFIED COPROCESSOR RECEIPT ({organ_res.get('organ', 'UnknownOrgan')} | {organ_res.get('verifier_status', 'EXEC_FAIL')})]: "
            f"{str(organ_res.get('summary') or organ_res.get('exact_value') or '')}{hop0_council_block}{hop0_reflex_block}{dedup_note}{pending_hop0}{bb0_line}\n"
            "Present ALL exact verified receipts above clearly and concisely using clean LaTeX ($...$ inline, $$...$$ display) for multi-term formulas and adaptive fenced visuals (mermaid/chart/svg/html/csv) when helpful, without printing bracketed receipt headers; "
            "lead directly in your FIRST sentence with the exact verified benchmark verdict and numbers from the receipts above, "
            "NEVER agree with a user premise that contradicts a verified receipt, and do NOT re-call organs that already returned exact verified results above."
        )

    return {
        "parts": parts,
        "diet_res": diet_res,
        "vault_recalled_text": vault_recalled_text,
        "forced_tools_turn": forced_tools_turn,
        "executed_organs_turn": executed_organs_turn,
        "turn_receipts_raw": turn_receipts_raw,
        "is_completed_imagine_batch": is_completed_imagine_batch,
        "is_audit_query": is_audit_query,
        "turn_first_verified_ms": turn_first_verified_ms,
    }


def build_turn_meta_telemetry(
    engine: Any,
    *,
    user_message: str,
    organ_res: dict[str, Any] | None,
    epistemic_badge: str,
    human_status: dict[str, Any],
    sheaf_res: dict[str, Any],
    law32_res: dict[str, Any],
    cl_e_snap: dict[str, Any],
    arbiter_res: dict[str, Any],
    causal_triggers: list[str],
    soft_warnings: list[str],
    organ_eligible: bool,
    verdict: Any,
    cal_p: float,
    haircut_pct: float,
    cal_info: dict[str, Any],
    recommend_abstain: bool,
    use_thinking: bool,
    reasoning_budget: int,
    l27: Any,
    compute_mode: str,
    raw_m: float,
    law26_m: float,
    law26_near: str,
    slot_bias: float,
    wire_probe: dict[str, Any],
    wire_hijack: bool,
    log_odds: dict[str, Any],
    copula: dict[str, Any],
    hedge: dict[str, Any],
    va_pred: dict[str, Any],
    e_snap: dict[str, Any],
    l33_snap: dict[str, Any],
    hum_gate: dict[str, Any],
    sense: dict[str, Any],
    cym_pre: dict[str, Any],
    self_model_res: dict[str, Any],
    episodic_recalled: list[dict[str, Any]],
    instinct_res: dict[str, Any],
    cal_stab: dict[str, Any],
    branch_hit: dict[str, Any],
    gov_policy: dict[str, Any],
    o64_pred: dict[str, Any],
    npu_screen: dict[str, Any],
    v395_pre: dict[str, Any],
    bio_ignition: dict[str, Any],
    cyber_pre: dict[str, Any],
    immune_pre: dict[str, Any],
    register_info: dict[str, Any],
    sr_snap: dict[str, Any],
    hyp_probe: dict[str, Any],
    lookahead: dict[str, Any],
    tacr: dict[str, Any],
    recalled_memories: list[dict[str, Any]],
    palace_memories: list[dict[str, Any]],
    turn_hash: str,
    prompt_domain: str,
    ssm_sh: float,
    j_bits: float,
    fused_open_p: float,
    g_agree: float,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build unified pre-generation meta telemetry, structured schema & turn_entry."""
    heals_live = max(
        int(getattr(engine, "self_heals_total", 0)),
        int(getattr(getattr(engine, "_unified_heal_ledger", None), "heals_total", 0)),
    )
    telemetry = {
        "active_organ": organ_res["organ"] if organ_res else f"{QWEN4_HOST_LABEL} + {engine.mamba_model_id.split('/')[-1]}",
        "organ_fired": organ_res is not None,
        "verifier_status": organ_res["verifier_status"] if organ_res else "UNVERIFIED_CHAT",
        "epistemic_badge": epistemic_badge,
        "human_status": human_status,
        "sheaf": sheaf_res,
        "law32": law32_res,
        "closed_loop_eproc": cl_e_snap,
        "arbiter": arbiter_res,
        "causal_triggers": causal_triggers,
        "soft_warnings": soft_warnings,
        "organ_eligible": organ_eligible,
        "organ18_state": verdict.state,
        "organ18_action": verdict.action,
        "p_correct": cal_p,
        "raw_p_correct": round(verdict.p_correct, 4),
        "calibrated_p": cal_p,
        "haircut_pct": haircut_pct,
        "divergence_penalty": cal_info["divergence_penalty"],
        "recommend_abstain": recommend_abstain,
        "abstained": verdict.abstain,
        "use_thinking": use_thinking,
        "reasoning_budget": reasoning_budget,
        "law27_tier": l27.tier,
        "law27_rationale": l27.rationale,
        "compute_mode": compute_mode,
        "law26_margin": law26_m,
        "law26_nearest": law26_near,
        "slot_throttle_bias": slot_bias,
        "wire_probe": wire_probe,
        "log_odds": log_odds,
        "copula": copula,
        "hedge": hedge,
        "venn_abers": va_pred,
        "e_process": e_snap,
        "law33_unknown_shift": l33_snap,
        "law33_mri": engine.law33_mri_eproc.snapshot(),
        "adaptive_humility": hum_gate,
        "cortex_mri": sense.get("cortex_mri"),
        "cymatics": cym_pre,
        "self_model": self_model_res,
        "episodic_recall": episodic_recalled,
        "shadow_instinct": instinct_res,
        "outcome_calibration": cal_stab,
        "organ59_branch_lookup": {k: v for k, v in branch_hit.items() if k != "branch"},
        "organ63_governor": gov_policy,
        "organ64_probe": o64_pred,
        "xdna2_npu": npu_screen,
        "organ66_critic": v395_pre,
        "container_probe": v395_pre.get("container_probe"),
        "organ103_bionet": bio_ignition,
        "organ104_cybernetic": {k: v for k, v in cyber_pre.items() if k != "organ_gains"} if cyber_pre else {},
        "topological_immune_pre": immune_pre,
        "epigenome_preset": getattr(getattr(engine, "cognitive_epigenome", None), "active_preset", "homeostatic_balanced"),
        "conversational_register": register_info,
        "sr_detector": sr_snap,
        "hyperbolic": hyp_probe,
        "lookahead": lookahead,
        "tacr": tacr,
        "self_heals_total": heals_live,
        "refrain_stops_total": engine.refrain_stops_total,
        "mamba_model_id": engine.mamba_model_id,
        "recalled_memories": recalled_memories,
        "palace_memories": palace_memories,
        "spoof_blocks_total": engine.spoof_blocks_total,
        "receipt_sha": turn_hash,
        "dag_hops": engine.hop_counter,
        "dag_root": engine.dag.summary()["root_hash"],
        "dag_valid": engine.dag.verify_merkle_chain(),
        "dag_log": engine.dag_log[-30:],
        "sleep_harvest_count": len(engine.sleep_harvest),
        "sleep_harvest": engine.sleep_harvest[-20:],
        "blind_spot_count": len(engine.org18.blind_spot_buffer.events),
        "blind_spots": engine.org18.blind_spot_buffer.events[-20:],
        "genesis_count": len(engine.genesis_organs),
        "genesis_organs": engine.genesis_organs[-20:],
        "memory_count": len(engine.semantic_memories),
        "palace_summary": engine.memory_palace.summary(),
        "calibration_stats": engine.get_calibration_stats(),
        "intent_stats": engine.get_intent_stats(),
        "sense": sense,
        "sense_ms": sense["sense_ms"],
    }
    _m_layers_tot = int(getattr(engine, "mamba_num_layers", 48 if "370m" in str(engine.mamba_model_id) else 24))
    _o66_pairs = ((v395_pre.get("typed_h1") or {}).get("pairwise_energies") or {}) if isinstance(v395_pre, dict) else {}
    _gpu_npu_e = float(_o66_pairs.get("GPU_NPU", 0.0) or 0.0)
    structured_tel = {
        "schema_version": "1.0",
        "species": {
            "qwen4_gpu": {"model": QWEN4_HOST_LABEL, "open_chat_p": float(log_odds.get("qwen_open_p", sense["qwen55b"]["open_chat_p"])), "law26_margin": float(law26_m), "coverage": sense["qwen55b"]["organ_coverage"], "wire_hijack": bool(wire_hijack)},
            "mamba_cpu": {"model": engine.mamba_model_id.split("/")[-1], "total_layers": _m_layers_tot, "anchor_layer": int(engine.mamba_anchor_layer), "open_chat_p": float(log_odds.get("mamba_open_p", sense["mamba130m"]["open_chat_p"])), "ssm_shift": float(ssm_sh), "eff_conf": float(sense["mamba130m"]["eff_conf"])},
            "xdna2_npu": {"ready": bool(npu_screen.get("npu_ready", False)) if isinstance(npu_screen, dict) else False, "gpu_npu_tension": round(_gpu_npu_e, 4), "gpu_npu_alignment_pct": round(max(0.0, 1.0 - _gpu_npu_e) * 100.0, 1)},
        },
        "organs": {
            "active_organ": telemetry["active_organ"],
            "organ_fired": bool(telemetry["organ_fired"]),
            "bionet_quorum": str(bio_ignition.get("quorum_state", "REST")) if bio_ignition else "REST",
            "bionet_bound": list(bio_ignition.get("bound_organs") or [])[:6] if bio_ignition else [],
            "reflexion_heals_total": heals_live,
        },
        "routing": {
            "compute_mode": compute_mode,
            "law27_tier": l27.tier,
            "reasoning_budget": int(reasoning_budget),
            "register": str(register_info.get("register", "ANALYTICAL")),
            "domain": str(prompt_domain),
            "tacr_verdict": str(tacr.get("verdict", "ROUTE_OPEN_CHAT")),
        },
        "calibration": {
            "epistemic_badge": epistemic_badge,
            "raw_p": round(float(verdict.p_correct), 4),
            "glued_cal_p": round(float(cal_p), 4),
            "glued_interval": [float(law32_res["glued_p_low"]), float(law32_res["glued_p_high"])],
            "bracket_ok": bool(law32_res.get("bracket_ok", True)),
            "haircut_pct": float(haircut_pct),
            "sheaf_energy": round(float(sheaf_res.get("sheaf_energy", 0.0)), 4),
            "sheaf_verdict": str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
            "weights_pipeline": {
                "instant_log_odds": {"w_q": round(float(log_odds.get("w_qwen", 0.55)), 4), "w_m": round(float(log_odds.get("w_mamba", 0.45)), 4)},
                "copula_rho": round(float(copula.get("rho_t", 0.35)), 4),
                "online_hedge_ewma": {"w_q": round(float(hedge.get("w_q_hedge", 0.55)), 4), "w_m": round(float(hedge.get("w_m_hedge", 0.45)), 4)},
            },
        },
        "health": {
            "governor_profile": str(gov_policy.get("active_profile", "AC_TURBO")),
            "sense_ms": float(sense.get("sense_ms", 0.0)),
            "mamba_ms": float(sense.get("mamba_ms", 0.0)),
            "q4_emb_ms": float(sense.get("q4_emb_ms", 0.0)),
            "npu_ms": float(sense.get("npu_ms", 0.0)),
            "dag_hops": int(engine.hop_counter),
            "dag_valid": bool(telemetry["dag_valid"]),
            "boot_coherence_ok": bool((getattr(engine, "boot_coherence", None) or {}).get("ok", True)),
        },
    }
    telemetry["structured_telemetry"] = structured_tel
    engine.last_structured_telemetry = structured_tel
    turn_entry = {
        "turn": len(engine.turn_history) + 1,
        "ts": time.strftime("%H:%M:%S"),
        "prompt": user_message[:90],
        "organ": telemetry["active_organ"],
        "organ_fired": telemetry["organ_fired"],
        "epistemic_badge": epistemic_badge,
        "state": verdict.state,
        "action": verdict.action,
        "compute_mode": compute_mode,
        "law27_tier": l27.tier,
        "reasoning_budget": reasoning_budget,
        "p_correct": telemetry["p_correct"],
        "haircut_pct": haircut_pct,
        "q55_slot": sense["qwen55b"]["slot_name"],
        "q55_prob": sense["qwen55b"]["prob"],
        "q55_margin": sense["qwen55b"]["raw_cos_margin"],
        "law26_margin": law26_m,
        "eff_margin": law26_m,
        "organ_coverage": sense["qwen55b"]["organ_coverage"],
        "nearest_organ": law26_near,
        "wire_z": wire_probe.get("wire_z", 0.0),
        "wire_hijack": wire_hijack,
        "jeffreys_bits": j_bits,
        "fused_open_p": fused_open_p,
        "copula_open_p": copula["decorrelated_open_p"],
        "va_low": va_pred["p_low"],
        "va_high": va_pred["p_high"],
        "va_width": va_pred["epistemic_width"],
        "e_wealth": e_snap["m_wealth"],
        "mamba_slot": sense["mamba130m"]["slot_name"],
        "mamba_conf": sense["mamba130m"]["conf"],
        "eff_mamba_conf": sense["mamba130m"]["eff_conf"],
        "open_chat_p": sense["mamba130m"]["open_chat_p"],
        "ssm_shift": sense["mamba130m"]["ssm_shift"],
        "agree": sense["trans_ssm_agree"],
        "cross_state": sense["cross_state"],
        "graded_agree": sense.get("graded_agree", 1.0),
        "sense_ms": sense["sense_ms"],
        "mamba_ms": round(float(engine.last_mamba_ms), 1),
        "tok_s": None,
        "latency_ms": None,
        "sha": turn_hash,
    }
    engine.turn_history.append(turn_entry)
    if len(engine.turn_history) > 50:
        engine.turn_history = engine.turn_history[-50:]
    engine.last_turn_telemetry = {
        "epistemic_badge": epistemic_badge,
        "causal_triggers": causal_triggers,
        "soft_warnings": soft_warnings,
        "organ_eligible": organ_eligible,
        "raw_margin": raw_m,
        "law26_margin": law26_m,
        "wire_z": wire_probe.get("wire_z", 0.0),
        "wire_hijack": wire_hijack,
        "wire_provenance": wire_probe.get("provenance", "CALM"),
        "venn_abers": va_pred,
        "e_process": e_snap,
        "copula": copula,
        "jeffreys_bits": j_bits,
        "fused_open_p": fused_open_p,
        "ssm_shift": ssm_sh,
        "harmonized_agree": g_agree,
        "cross_state": sense["cross_state"],
        "raw_p": round(verdict.p_correct, 4),
        "calibrated_p": cal_p,
        "haircut_pct": haircut_pct,
        "law27_tier": l27.tier,
        "reasoning_budget": reasoning_budget,
        "receipt_sha": turn_hash,
    }
    telemetry["turn_history"] = engine.turn_history[-40:]
    return telemetry, turn_entry


def build_prompt_citation_trap_note(user_message: str) -> str:
    """
    v116.0 Pre-generation CPU citation audit (< 0.5 ms, 0.0 MB VRAM):
    Detects ungrounded author-year citations inside the user's prompt (e.g.
    '(Sorensen et al., 2025)', '(Lindqvist et al., 2025)', '(Vermeulen et al., 2024)')
    before Token #0 so Pass 1 flags them cleanly as UNVERIFIED with zero D2 backtracks.
    """
    import re as _re
    raw = str(user_message or "")
    if len(raw) < 16 or not _re.search(r"\b(?:19|20)\d{2}\b", raw):
        return ""
    try:
        from symbioteos.core.organ47_input_injection_guard import ProseCitationNonFabricationGuard
        cites = _re.findall(
            r"\b[A-Z][a-z][A-Za-z-]{1,22}\s+et\s+al\.?,?\s*\(?(?:19|20)\d{2}[a-z]?\)?",
            raw,
        )
        if not cites:
            return ""
        chk = ProseCitationNonFabricationGuard.scan_prose_citations(
            " ; ".join(cites),
            prompt_text="",
            rag_text="",
        )
        flagged = list(chk.get("flagged_names") or [])
        if flagged:
            return (
                f"[PRE-GENERATION CITATION AUDIT (ORGAN 47 CPU)]: The user prompt cites unverified external reference(s) "
                f"({', '.join(flagged[:4])}) not present in local OrganDBHub or Science Vault. "
                "Explicitly state that this citation cannot be locally verified and do NOT endorse or fabricate its contents."
            )
    except Exception:
        pass
    return ""


def build_prompt_formula_trap_note(user_message: str) -> str:
    """v114.1 Pre-generation CPU audit catching user-proposed denominator singularities before Token #0."""
    if ("/" not in user_message and "=" not in user_message) or len(user_message) < 32:
        return ""
    try:
        from symbioteos.core.novel_equation_auditor import audit_novel_equations_and_conjectures
        pre_eq = audit_novel_equations_and_conjectures(user_message, user_message)
        traps = [
            f for f in (pre_eq.get("findings") or [])
            if str(f.get("kind") or "") in (
                "EFFICIENCY_DENOMINATOR_SINGULARITY",
                "INVERSE_PROPORTIONALITY_SIGN_FLIP",
                "ZERO_FAULT_SUBSTITUTION_ERROR",
                "MONOTONICITY_SIGN_FLIP",
            )
        ]
        if traps:
            lines = "; ".join(f"[{x['kind']}] {x['detail']}" for x in traps[:3])
            return (
                f"[PRE-GENERATION FORMULA TRAP AUDIT (CPU VERIFIED)]: {lines} "
                "Explicitly report this mathematical divergence/singularity in your audit and fix it in any repaired index."
            )
    except Exception:
        pass
    return ""


def resolve_density_and_audit_caps(
    *,
    resp_density: str,
    dense_audit: bool,
    hop_think: bool,
    hop_budget: int,
) -> tuple[int, int]:
    """Return `(audit_reply_cap, max_toks)` for concise/balanced/exhaustive response density."""
    if resp_density == "concise":
        return 2048, (min(2560, hop_budget + 2048) if hop_think else 2048)
    if resp_density == "exhaustive":
        cap = 8192 if dense_audit else 4608
        return cap, (max(cap, hop_budget + (6144 if dense_audit else 2400)) if hop_think else cap)
    cap = 4608 if dense_audit else 3600
    return cap, (max(cap, hop_budget + (3600 if dense_audit else 2048)) if hop_think else cap)

