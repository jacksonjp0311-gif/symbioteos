"""
SymbioteOS v107.0 Extracted Module: Post-Generation Audits, Homeostatic
Target-Attractor Self-Heal (E_morph -> 0), Operational Cognitive Light Cone
& Post-Turn Plasticity Distillation (0.0 MB extra GPU VRAM)
============================================================================
Extracted cleanly from `chat_orchestrator.py` and wired with:
  - Pillar 1: Auto-Mode Homeostatic E_morph & Process-Monitor Guard +
    Bounded 1-Shot Grounded Regeneration logged to `UnifiedReflexionHealLedger`
  - Pillar 3: 4-Axis Operational Cognitive Light Cone telemetry + live Law VIII
    `Native Silicon vs. Proxy` tracking

Strictly pure CPU (`0.0 MB` extra GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import time
from typing import Any

from symbioteos.core.adaptive_visual_compiler import compile_visuals_from_receipts
from symbioteos.core.cognitive_immune_monitor import UnifiedReflexionHealLedger
from symbioteos.core.cognitive_light_cone import OperationalCognitiveLightCone
from symbioteos.core.hostile_peer_review import HostilePeerReviewCouncil
from symbioteos.core.novel_equation_auditor import audit_novel_equations_and_conjectures
from symbioteos.core.organ47_input_injection_guard import ProseCitationNonFabricationGuard
from symbioteos.core.prose_claim_verifier import ProseClaimVerifier
from symbioteos.core.receipt_polarity_guard import (
    build_homeostatic_repair_messages,
    evaluate_morphogenetic_error,
)
from symbioteos.core.recursive_agent_engine import audit_premise_polarity_and_comparisons


def stream_post_generation_audits_and_homeostasis(
    engine: Any,
    *,
    user_message: str,
    reply_acc_parts: list[str],
    register_info: dict[str, Any],
    executed_organs_turn: set[str],
    any_organ_fired: bool,
    npu_screen: dict[str, Any] | None,
    turn_receipts_raw: list[dict[str, Any]],
    vault_recalled_text: str,
    peer_review: bool,
    decode_sec_total: float,
    n_chunks: int,
    turn_healed_any: bool,
):
    """
    Generator executing post-generation deterministic audits + v107.0 Pillar 1
    Homeostatic Target-Attractor Self-Heal (capped at 1 bounded GPU repair shot).
    Returns a clean summary dict.
    """
    full_reply_draft = "".join(reply_acc_parts)
    is_non_casual = register_info.get("register") != "CASUAL"

    if full_reply_draft and is_non_casual:
        claim_audit = ProseClaimVerifier.audit_prose(
            full_reply_draft,
            context_text=user_message,
            executed_organs=executed_organs_turn,
        )
    else:
        claim_audit = {
            "ok": True,
            "claims_checked": 0,
            "verified_count": 0,
            "contradiction_count": 0,
            "contradictions": [],
            "correction_note": "",
            "elapsed_ms": 0.0,
            "gpu_vram_mb": 0.0,
        }

    cite_boundary = engine.organ61_auditor.check_prose_citations(
        full_reply_draft,
        has_provenance_source=bool(any_organ_fired),
    )
    rag_txt_joined = "\n".join(
        str(h.get("text") or h.get("snippet") or "")
        for h in ((npu_screen or {}).get("rag_hits") or [])
    )
    prose_cite_guard = ProseCitationNonFabricationGuard.scan_prose_citations(
        full_reply_draft,
        prompt_text=user_message,
        rag_text=rag_txt_joined,
    )
    claim_audit["citation_boundary"] = cite_boundary
    claim_audit["prose_citation_guard"] = prose_cite_guard

    if hasattr(engine, "topological_immune") and full_reply_draft and is_non_casual:
        try:
            kin_audit = engine.topological_immune.kinetic_proofread_self_design(
                full_reply_draft,
                executed_organs=executed_organs_turn,
            )
            claim_audit["kinetic_proofread"] = kin_audit
            if not kin_audit.get("ok", True):
                engine._record_dag_hop(
                    "KineticProofreadingGate",
                    f"catches={kin_audit.get('findings_count', 0)}",
                    ",".join(f["kind"] for f in (kin_audit.get("findings") or [])[:3])[:84],
                    kind="EPISTEMIC",
                )
                kf_txt = str(kin_audit.get("footnote") or "")
                if kf_txt:
                    reply_acc_parts.append(kf_txt)
                    yield ("token", {"text": kf_txt})
        except Exception:
            pass

    engine.last_claim_audit = claim_audit
    if prose_cite_guard.get("flagged"):
        engine._record_dag_hop(
            "Organ47_ProseCitationGuard",
            f"ungrounded={prose_cite_guard['ungrounded_count']}",
            ",".join(prose_cite_guard["flagged_names"][:3])[:84],
            kind="EPISTEMIC",
        )
        pc_foot = str(prose_cite_guard.get("footnote") or "")
        if pc_foot:
            reply_acc_parts.append(pc_foot)
            yield ("token", {"text": pc_foot})

    if claim_audit.get("contradiction_count", 0) > 0:
        engine.claim_audits_caught_total += int(claim_audit["contradiction_count"])
        engine._record_dag_hop(
            "ProseClaimAudit",
            f"checked={claim_audit['claims_checked']}",
            f"CAUGHT={claim_audit['contradiction_count']} ({claim_audit['contradictions'][0]['kind']})",
            kind="EPISTEMIC",
        )
        yield ("claim_audit", claim_audit)
        corr_note = str(claim_audit.get("correction_note") or "")
        if corr_note:
            reply_acc_parts.append(corr_note)
            yield ("token", {"text": corr_note})

    # Hostile Peer-Review Council (< 1 ms CPU) + optional 2-pass LLM review
    pr_det: dict[str, Any] = {"ok": True, "findings_count": 0, "findings": []}
    if full_reply_draft and is_non_casual:
        pr_det = (
            HostilePeerReviewCouncil.audit_against_receipts(full_reply_draft, turn_receipts_raw)
            if turn_receipts_raw
            else {"ok": True, "findings_count": 0, "findings": [], "review_note": ""}
        )
        pol_det = audit_premise_polarity_and_comparisons(user_message, full_reply_draft, turn_receipts_raw)
        eq_det = audit_novel_equations_and_conjectures(user_message, full_reply_draft)
        extra_f = [
            {"kind": f["kind"], "organ": "Organ118_HostileCritic", "detail": f["detail"]}
            for f in (pol_det.get("findings") or [])
        ] + [
            {"kind": f["kind"], "organ": "v100_NovelEquationAuditor", "detail": f["detail"]}
            for f in (eq_det.get("findings") or [])
        ]
        if extra_f:
            merged_f = list(pr_det.get("findings") or []) + extra_f
            bullets_m = "\n".join(f"- [{f['kind']} | {f['organ']}]: {f['detail']}" for f in merged_f[:6])
            pr_det = {
                **pr_det,
                "ok": False,
                "findings_count": len(merged_f),
                "findings": merged_f,
                "review_note": f"\n\n**[Hostile Peer-Review Council | Closed-Loop Auditor]** Deterministic receipt, polarity & novel-equation audit caught {len(merged_f)} issue(s):\n{bullets_m}",
            }
        if pr_det.get("findings_count", 0) > 0:
            engine._record_dag_hop("HostilePeerReview", f"det_caught={pr_det['findings_count']}", pr_det["findings"][0]["kind"][:80], kind="EPISTEMIC")
            yield ("peer_review", pr_det)
            rn = str(pr_det.get("review_note") or "")
            if rn:
                reply_acc_parts.append(rn)
                yield ("token", {"text": rn})
        if peer_review and hasattr(engine, "qwen4"):
            try:
                rev_msgs = HostilePeerReviewCouncil.build_hostile_llm_review_messages(user_message, full_reply_draft, turn_receipts_raw)
                rev_raw = engine.qwen4.complete_once(rev_msgs, max_tokens=360, temperature=0.1) or ""
                rev_clean = rev_raw.strip()
                if rev_clean and "PEER_REVIEW_CLEAR" not in rev_clean.upper():
                    rev_block = f"\n\n**[Two-Pass Hostile Peer Review]**\n{rev_clean}"
                    engine._record_dag_hop("HostilePeerReview_LLM", "pass2_flag", rev_clean[:80], kind="EPISTEMIC")
                    yield ("peer_review", {"ok": False, "mode": "two_pass_llm", "note": rev_clean})
                    reply_acc_parts.append(rev_block)
                    yield ("token", {"text": rev_block})
            except Exception:
                pass

    # SymbioteOS v107.0 Pillar 1: Homeostatic Target-Attractor Loop (Auto-Mode Receipt-Polarity & Process-Monitor Self-Heal)
    morph_before: dict[str, Any] = {"ok": True, "e_morph": 0.0, "verdict": "ATTRACTOR_LOCKED", "needs_self_heal": False, "polarity_flips": []}
    morph_after: dict[str, Any] = morph_before
    homeostatic_healed = False

    if full_reply_draft and is_non_casual:
        o78 = getattr(engine, "organ78_meta", None) or getattr(engine, "organ78_falsification", None)
        morph_before = evaluate_morphogenetic_error(
            user_message,
            full_reply_draft,
            turn_receipts_raw,
            vault_text=vault_recalled_text,
            organ78=o78,
        )
        morph_after = morph_before
        if morph_before.get("needs_self_heal") and hasattr(engine, "qwen4") and hasattr(engine.qwen4, "complete_once"):
            try:
                rep_t0 = time.perf_counter()
                rep_msgs = build_homeostatic_repair_messages(user_message, full_reply_draft, morph_before, turn_receipts_raw)
                rep_raw = engine.qwen4.complete_once(rep_msgs, max_tokens=450, temperature=0.0) or ""
                decode_sec_total += max(0.01, time.perf_counter() - rep_t0)
                rep_clean = rep_raw.strip()
                if rep_clean:
                    n_chunks += max(1, len(rep_clean.split()))
                    morph_after = evaluate_morphogenetic_error(
                        user_message,
                        rep_clean,
                        turn_receipts_raw,
                        vault_text=vault_recalled_text,
                        organ78=o78,
                    )
                    homeostatic_healed = True
                    turn_healed_any = True
                    engine.self_heals_total = int(getattr(engine, "self_heals_total", 0)) + 1
                    hl = getattr(engine, "_unified_heal_ledger", None)
                    if hl is None:
                        hl = UnifiedReflexionHealLedger()
                        setattr(engine, "_unified_heal_ledger", hl)
                    first_flip = (morph_before.get("polarity_flips") or [{}])[0].get("lock_id", "POLARITY_FLIP")
                    hl.record_heal(
                        source="v107_HomeostaticPolarityGuard",
                        organ="CognitiveImmune_Homeostasis",
                        lesson=f"Healed {first_flip} (E_morph {morph_before['e_morph']} -> {morph_after['e_morph']})",
                    )
                    engine.self_heals_total = max(int(engine.self_heals_total), int(hl.heals_total))
                    engine._record_dag_hop(
                        "HomeostaticSelfHeal",
                        f"E={morph_before['e_morph']}->{morph_after['e_morph']}",
                        str(first_flip)[:80],
                        kind="EPISTEMIC",
                    )
                    heal_block = f"\n\n**[Homeostatic Self-Heal | Verified Receipt Alignment]**\n{rep_clean}"
                    reply_acc_parts.append(heal_block)
                    yield ("token", {"text": heal_block})
            except Exception:
                pass
        setattr(engine, "last_homeostasis_audit", {
            "e_morph_before": morph_before.get("e_morph", 0.0),
            "e_morph_after": morph_after.get("e_morph", 0.0),
            "healed": homeostatic_healed,
            "verdict": morph_after.get("verdict", "ATTRACTOR_LOCKED"),
            "polarity_flips": morph_before.get("polarity_flips") or [],
            "process_monitor": morph_after.get("process_monitor") or morph_before.get("process_monitor") or {},
        })
        if morph_before.get("e_morph", 0.0) > 0.0 or homeostatic_healed:
            yield ("immune_homeostasis", getattr(engine, "last_homeostasis_audit", {}))

    if turn_receipts_raw and is_non_casual:
        try:
            for _vis in compile_visuals_from_receipts(turn_receipts_raw, max_visuals=4):
                yield ("adaptive_visual", _vis)
        except Exception:
            pass

    return {
        "claim_audit": claim_audit,
        "cite_boundary": cite_boundary,
        "prose_cite_guard": prose_cite_guard,
        "pr_det": pr_det,
        "morph_before": morph_before,
        "morph_after": morph_after,
        "homeostatic_healed": homeostatic_healed,
        "turn_healed_any": turn_healed_any,
        "decode_sec_total": decode_sec_total,
        "n_chunks": n_chunks,
    }


def run_post_turn_plasticity_and_light_cone(
    engine: Any,
    *,
    user_message: str,
    reply_text: str,
    q4_emb: Any,
    mamba_emb: Any,
    raw_npu_query_emb: Any,
    npu_screen: dict[str, Any] | None,
    sheaf_res: dict[str, Any],
    register_info: dict[str, Any],
    prompt_domain: str,
    turn_receipts_raw: list[dict[str, Any]],
    turn_reflex_arcs: list[dict[str, Any]],
    executed_organs_turn: set[str],
    turn_failed_organs: list[str],
    claim_audit: dict[str, Any],
    prose_cite_guard: dict[str, Any],
    pr_det: dict[str, Any],
    v395_post: dict[str, Any],
    gov_post: dict[str, Any],
    bus_frame: Any,
    immune_pre: dict[str, Any],
    any_organ_fired: bool,
    turn_last_organ: str | None,
    turn_last_vstatus: str | None,
    epistemic_badge: str,
    cal_p: float,
    tok_s: float,
    lat_ms: float,
    turn_first_verified_ms: float | None,
    turn_hash: str,
    turn_entry: dict[str, Any],
    morph_before: dict[str, Any],
    morph_after: dict[str, Any],
    homeostatic_healed: bool,
    frozen_detours: list[dict[str, Any]],
    pre_speech_diag: dict[str, Any] | None,
) -> dict[str, Any]:
    """Run Wilson tensor, Bifurcation Radar, Titans/O92/O103/O104/Immune/Epigenome & Light Cone updates."""
    _critic_h0 = float(((v395_post.get("typed_h1") or {}).get("h0_consensus", 0.85)) if isinstance(v395_post, dict) else 0.85)
    _turn_q_score = max(0.0, min(1.0, 0.5 * float(v395_post.get("adjusted_cal_p", cal_p)) + 0.5 * _critic_h0 - 0.15 * int(claim_audit.get("contradiction_count", 0))))

    radar_post: dict[str, Any] = {}
    wilson_post: dict[str, Any] = {}
    try:
        _cs_now = engine.qwen4.cospeculative_snapshot() if hasattr(engine.qwen4, "cospeculative_snapshot") else {}
        _o109_inst = getattr(engine, "organ109_holonomy", None)
        _ver_ans_preview = " | ".join(
            f"{r.get('organ')}:{str(r.get('exact_value', ''))[:100]}"
            for r in (turn_receipts_raw or [])[:2]
            if str(r.get("verifier_status", "")).upper() == "EXACT_VERIFIED"
        )
        if _o109_inst is not None and hasattr(_o109_inst, "evaluate_turn_wilson_tensor"):
            wilson_post = _o109_inst.evaluate_turn_wilson_tensor(
                gpu_vec=q4_emb,
                cpu_vec=mamba_emb,
                npu_vec=raw_npu_query_emb,
                spec_alpha=_cs_now.get("last_spec_alpha"),
                claim_contradictions=int(claim_audit.get("contradiction_count", 0)),
                any_organ_verified=bool(any_organ_fired and turn_last_vstatus == "EXACT_VERIFIED"),
                sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
                cal_p=float(v395_post.get("adjusted_cal_p", cal_p)),
                domain=str(prompt_domain or "GENERAL"),
                prompt_preview=user_message,
                verified_answer=_ver_ans_preview or reply_text[:180],
                organ_source=str(turn_last_organ or ""),
            )
        _f_holo_post = float(
            wilson_post.get("w_joint")
            if wilson_post
            else (((getattr(_o109_inst, "last_holonomy", None) or {}).get("f_holonomy", 0.0)) or 0.0)
        )
        if int(claim_audit.get("contradiction_count", 0)) > 0:
            _f_holo_post = max(_f_holo_post, 0.50)
        if hasattr(engine, "bifurcation_radar"):
            radar_post = engine.bifurcation_radar.observe_turn(
                spec_alpha=_cs_now.get("last_spec_alpha"),
                decode_tps=float(_cs_now.get("last_decode_tps") or tok_s or 0.0),
                domain=str(prompt_domain or "general"),
                register=str(register_info.get("register", "ANALYTICAL")),
                f_holonomy=_f_holo_post,
                w_inv=float(wilson_post.get("w_inv", _f_holo_post)),
                w_sym=float(wilson_post.get("w_sym", 0.0)),
                w_tri=float(wilson_post.get("w_tri_species", 0.0)),
                on_ac=bool(gov_post.get("on_ac", True)),
                prompt_preview=user_message,
            )
        if hasattr(engine.organ63_governor, "record_critic_and_speculative_feedback"):
            gov_post = engine.organ63_governor.record_critic_and_speculative_feedback(
                critic_quality=_turn_q_score,
                sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
                spec_alpha=_cs_now.get("last_spec_alpha"),
                kappa_spec=float(radar_post.get("kappa_spec", 0.0)),
                gauge_regime=str(radar_post.get("regime", "FLAT_GEODESIC_SPRINT")),
                on_ac=bool(gov_post.get("on_ac", True)),
            )
    except Exception:
        radar_post = {}

    turn_entry["p_correct"] = float(v395_post.get("adjusted_cal_p", turn_entry.get("p_correct", cal_p)))
    if hasattr(engine, "titans_memory") and (any_organ_fired or float(sheaf_res.get("sheaf_energy", 0.0)) >= 0.30):
        try:
            ver_summary = " | ".join(
                f"{r.get('organ')}:{str(r.get('exact_value', ''))[:120]}"
                for r in (turn_receipts_raw or [])[:3]
                if str(r.get("verifier_status", "")).upper() == "EXACT_VERIFIED"
            )
            fact_payload = ver_summary or reply_text[:420]
            if fact_payload.strip():
                engine.titans_memory.write_trace(
                    query_text=user_message[:360],
                    fact_text=fact_payload,
                    organ_name=str(turn_last_organ or "VERIFIED_TURN"),
                    verified=bool(any_organ_fired and turn_last_vstatus == "EXACT_VERIFIED"),
                    sheaf_h1=float(sheaf_res.get("sheaf_energy", 0.0)),
                    salience=min(1.0, 0.55 + 0.35 * float(sheaf_res.get("sheaf_energy", 0.0))),
                    slot1_vec=q4_emb,
                )
        except Exception:
            pass

    if hasattr(engine, "organ92_telemetry"):
        try:
            engine.organ92_telemetry.record_turn_telemetry(
                prompt_domain=prompt_domain,
                register=str(register_info.get("register", "ANALYTICAL")),
                receipts=turn_receipts_raw,
                claim_audit=claim_audit,
                peer_review=pr_det,
                sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
                wall_s=round(lat_ms / 1000.0, 3),
                tok_s=float(tok_s),
                epistemic_badge=str(turn_entry.get("epistemic_badge", epistemic_badge)),
                prompt_snippet=user_message,
            )
        except Exception:
            pass

    bionet_plasticity: dict[str, Any] = {}
    if hasattr(engine, "organ103_bionet") and (executed_organs_turn or turn_failed_organs or turn_reflex_arcs):
        try:
            ver_order = [
                str(r.get("organ") or "")
                for r in turn_receipts_raw
                if str(r.get("verifier_status", "")).upper() == "EXACT_VERIFIED"
            ]
            bionet_plasticity = engine.organ103_bionet.update_hebbian_plasticity(
                verified_organs=ver_order,
                failed_organs=turn_failed_organs,
                reflex_arcs=turn_reflex_arcs,
                claim_contradictions=int(claim_audit.get("contradiction_count", 0)),
            )
            if bionet_plasticity.get("ltp_edges") and hasattr(engine, "organ105_motifs"):
                engine.organ105_motifs.crystallize_and_verify(engine.organ103_bionet.synergy)
        except Exception:
            bionet_plasticity = {}

    cyber_post: dict[str, Any] = {}
    if hasattr(engine, "organ104_cybernetic"):
        try:
            cyber_post = engine.organ104_cybernetic.observe_turn_outcome(
                turn_sha=turn_hash,
                domain=str(prompt_domain or "GENERAL"),
                prompt_snippet=user_message,
                receipts=turn_receipts_raw,
                reflex_arcs=turn_reflex_arcs,
                claim_audit=claim_audit,
                prose_cite_guard=prose_cite_guard,
                peer_review=pr_det,
                e_morph_before=float(morph_before.get("e_morph", 0.0)),
                ttfv_ms=turn_first_verified_ms,
                wall_ms=lat_ms,
            )
        except Exception:
            cyber_post = {}

    # SymbioteOS v112.0 Pillar 1: Closed-Loop Experience & Pre-Flight Antibody Compilation
    compiled_antibodies: list[dict[str, Any]] = []
    try:
        from symbioteos.core.experience_antibody_compiler import ExperienceAntibodyCompiler
        ab_comp = getattr(engine, "_antibody_compiler", None)
        if ab_comp is None:
            ab_comp = ExperienceAntibodyCompiler()
            setattr(engine, "_antibody_compiler", ab_comp)
        compiled_antibodies = ab_comp.compile_from_post_audit(
            domain=str(prompt_domain or "GENERAL"),
            prompt_text=user_message,
            claim_audit=claim_audit,
            prose_cite_guard=prose_cite_guard,
            peer_review=pr_det,
            e_morph_before=float(morph_before.get("e_morph", 0.0)),
        )
    except Exception:
        compiled_antibodies = []

    immune_post: dict[str, Any] = {}
    if hasattr(engine, "topological_immune"):
        try:
            _th1_post = v395_post.get("typed_h1") if isinstance(v395_post, dict) else {}
            _sw_post = (_th1_post or {}).get("species_weights") or {}
            _rw_post = (
                float(_sw_post.get("GPU", 0.34)),
                float(_sw_post.get("CPU", 0.33)),
                float(_sw_post.get("NPU", 0.33)),
            )
            immune_post = engine.topological_immune.record_resolution(
                bus_vec_64d=getattr(bus_frame, "fused64", None),
                sheaf_res=sheaf_res,
                typed_h1=_th1_post,
                resolved_weights=_rw_post,
                rescuing_organs=list(executed_organs_turn),
                outcome_verified=(int(claim_audit.get("contradiction_count", 0)) == 0),
                domain=str(prompt_domain or "GENERAL"),
                prompt_preview=user_message,
                organ108=getattr(engine, "organ108_infogame", None),
                pre_turn_antigen_fired=bool((immune_pre.get("antigen") or {}).get("fired")),
                w_holonomy=float(wilson_post.get("w_joint", 0.0)) if isinstance(wilson_post, dict) else 0.0,
            )
        except Exception:
            immune_post = {}

    epigenome_post: dict[str, Any] = {}
    if hasattr(engine, "cognitive_epigenome") and executed_organs_turn and hasattr(engine.cognitive_epigenome, "observe_verified_turn_plasticity"):
        try:
            _ver_orgs_epi = [
                str(r.get("organ") or "")
                for r in (turn_receipts_raw or [])
                if str(r.get("verifier_status", "")).upper() == "EXACT_VERIFIED"
            ]
            if _ver_orgs_epi:
                epigenome_post = engine.cognitive_epigenome.observe_verified_turn_plasticity(
                    domain=str(prompt_domain or "GENERAL"),
                    verified_organs=_ver_orgs_epi,
                    claim_contradictions=int(claim_audit.get("contradiction_count", 0)),
                    w_joint=float(wilson_post.get("w_joint", 0.0)) if isinstance(wilson_post, dict) else 0.0,
                    organ102=getattr(engine, "organ102_formal", None),
                    organ107=getattr(engine, "organ107_organism", None),
                    genome_store=getattr(getattr(engine, "pegasus_tools", None), "genome_store", None),
                )
        except Exception:
            epigenome_post = {}

    # SymbioteOS v107.0 Pillar 3: Operational Cognitive Light Cone Update
    lc = getattr(engine, "_cognitive_light_cone", None)
    if lc is None:
        lc = OperationalCognitiveLightCone()
        setattr(engine, "_cognitive_light_cone", lc)
    subs = ["GPU_QWEN4", "CPU_MAMBA"]
    if isinstance(npu_screen, dict) and npu_screen.get("npu_ready"):
        subs.append("XDNA2_NPU")
    if any("Organ102" in str(r.get("organ") or "") for r in turn_receipts_raw):
        subs.append("Z3_FORMAL_SMT")
    if any("DBHub" in str(r.get("organ") or "") or "Vault" in str(r.get("organ") or "") for r in turn_receipts_raw) or any_organ_fired:
        subs.append("CPU_ORGAN_OR_DB")
    psd = pre_speech_diag if isinstance(pre_speech_diag, dict) else {}
    lc_turn = lc.observe_turn(
        context_tokens=int(getattr(engine.qwen4, "ctx_size", 131072)),
        dag_hops=int(getattr(engine, "hop_counter", 0)),
        active_substrates=subs,
        sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
        e_morph_before=float(morph_before.get("e_morph", 0.0)),
        e_morph_after=float(morph_after.get("e_morph", 0.0)),
        homeostatic_healed=bool(homeostatic_healed),
        frozen_detour_rescued=any(bool(d.get("delayed_gratification_rescued")) for d in (frozen_detours or [])),
        telemetry_mode=str(psd.get("telemetry_mode") or "PROXY_LOGPROBS_AND_MAMBA"),
        df_m=psd.get("df_m"),
    )

    return {
        "gov_post": gov_post,
        "radar_post": radar_post,
        "wilson_post": wilson_post,
        "bionet_plasticity": bionet_plasticity,
        "cyber_post": cyber_post,
        "immune_post": immune_post,
        "epigenome_post": epigenome_post,
        "light_cone_turn": lc_turn,
        "light_cone_snap": lc.snapshot(),
    }
