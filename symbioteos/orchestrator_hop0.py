"""
SymbioteOS v107.0 Extracted Module: Hop-0 Pre-Dispatch, Frozen-Organ Bypass,
Organ 105 Crystallized-Motif Promotion & Scoped Bio-Network Reflex Cascade
============================================================================
Extracted cleanly from `chat_orchestrator.py` to keep the main turn loop
modular while adding Pillar 2 Levin-style frozen-organ peer bypass and
delayed-gratification detours (`0.0 MB` extra GPU VRAM).

Strictly pure CPU (`0.0 MB` extra GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import time
from typing import Any

from symbioteos.core.law35_mti_interruption import (
    detect_explicit_named_organ,
    plan_polymath_hop0_council,
    promote_crystallized_motif_organs,
)
from symbioteos.core.morphogenetic_router import execute_with_frozen_organ_bypass

_EXPLICIT_NATIVE_PREFIXES = (
    "Organ72", "Organ73", "Organ74", "Organ75", "Organ76", "Organ77", "Organ78",
    "Organ79", "Organ80", "Organ81", "Organ82", "Organ83", "Organ84", "Organ85",
    "Organ86", "Organ87", "Organ88", "Organ89", "Organ90", "Organ91", "Organ93",
    "Organ94", "Organ106", "Organ107", "Organ108", "Organ109", "Organ110",
    "Organ111", "Organ112", "Organ113", "Organ114", "Organ115", "Organ116",
    "Organ117", "Organ118", "Organ119", "Organ120", "Organ121", "Organ122",
)

_ALWAYS_EMIT_ORGANS = frozenset({
    "Organ73_ChemLab", "Organ74_BioEngine", "Organ75_QuantumLab",
    "Organ76_FormalCodePhysics", "Organ77_CausalStrategy",
    "Organ78_FalsificationIsomorphism", "Organ79_MathAnalysis",
    "Organ80_StatsLab", "Organ81_SacredGeometry", "Organ82_PhysicsLab",
    "Organ83_SignalsControl", "Organ84_OpticsPhotonics",
    "Organ85_Astrophysics", "Organ86_MaterialsLab", "Organ87_VectorStudio",
    "Organ88_NeuroLab", "Organ89_InverseDesignLab",
    "Organ97_ForensicPeerReviewer", "Organ102_FormalProofKernel",
})


def run_hop0_predispatch_and_council(
    engine: Any,
    user_message: str,
    *,
    prev_assistant_text: str = "",
    image_b64: str | None = None,
    image_name: str = "",
) -> tuple[dict[str, Any] | None, list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Execute Hop-0 deterministic pre-dispatch + dependency-ordered parallel
    council with Organ 105 motif promotion and bounded Frozen-Organ Peer Bypass.
    Returns `(organ_res, hop0_council_extra, frozen_detours)`.
    """
    organ_res: dict[str, Any] | None = None
    hop0_council_extra: list[dict[str, Any]] = []
    frozen_detours: list[dict[str, Any]] = []

    if image_b64 and hasattr(engine, "organ70_sight") and engine.organ70_sight is not None:
        s70 = engine.organ70_sight.see_image(
            image_b64=image_b64,
            question=(
                f"User asks: {user_message[:240]}\n"
                "Describe strictly what is literally visible in the image pixels so the reasoning brain can answer accurately."
            ),
        )
        if s70.get("ok"):
            lbl70 = image_name or "attached_image.png"
            val70 = f"{lbl70} | sha={s70['image_sha16']} | {s70['elapsed_ms']}ms"
            engine._record_dag_hop("Organ70_SymbioteSight", lbl70[:56], val70[:84], kind="ORGAN")
            organ_res = {
                "organ": "Organ70_SymbioteSight",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": val70,
                "summary": (
                    f"Organ 70 Symbiote Sight directly inspected `{lbl70}` "
                    f"({s70['elapsed_ms']}ms, SHA `{s70['image_sha16']}`): {s70['observed_scene']}"
                ),
                "organ70_sight": s70,
            }

    if organ_res is None:
        organ_res = (
            engine._try_organ30_pre_dispatch(user_message, prev_assistant_text=prev_assistant_text)
            or engine._try_organ19_graph(user_message)
            or engine._try_organ20_se3(user_message)
            or engine._try_organ17_csp(user_message)
            or engine._try_organ16_python(user_message)
        )

    if organ_res is None:
        exp_hit = detect_explicit_named_organ(user_message)
        if exp_hit is not None and exp_hit[0].startswith(_EXPLICIT_NATIVE_PREFIXES):
            organ_res = execute_with_frozen_organ_bypass(
                exp_hit[0],
                exp_hit[1],
                dispatch_fn=engine._dispatch_native_organ_call,
                max_detours=2,
            )
            det = organ_res.get("morphogenetic_detour") or {}
            if det.get("detour_used"):
                frozen_detours.append(det)

    primary_org_name = str((organ_res or {}).get("organ") or "")
    council_plan = plan_polymath_hop0_council(user_message, max_organs=6)
    if council_plan and hasattr(engine, "organ105_motifs"):
        _ro = (
            engine.organ_registry.readonly_reflex_organs()
            if hasattr(engine, "organ_registry") and hasattr(engine.organ_registry, "readonly_reflex_organs")
            else None
        )
        council_plan = promote_crystallized_motif_organs(
            council_plan,
            user_message,
            engine.organ105_motifs,
            allowed_readonly=_ro,
            max_organs=6,
        )
    if council_plan:
        for c_item in council_plan:
            c_org = str(c_item["organ"])
            if primary_org_name and c_org == primary_org_name:
                continue
            c_body = str(c_item["payload"])
            c_rcpt = execute_with_frozen_organ_bypass(
                c_org,
                c_body,
                dispatch_fn=engine._dispatch_native_organ_call,
                max_detours=2,
            )
            if isinstance(c_rcpt, dict):
                if str(c_rcpt.get("verifier_status", "")).upper() == "ERROR":
                    c_rcpt["verifier_status"] = "EXEC_FAIL"
                c_rcpt.setdefault("organ", c_org)
                c_rcpt.setdefault("exact_value", str(c_rcpt.get("error") or ""))
                c_rcpt.setdefault("summary", str(c_rcpt.get("error") or c_rcpt.get("exact_value") or f"{c_org} receipt"))
                c_rcpt["council_tier"] = int(c_item.get("tier", 0))
                det = c_rcpt.get("morphogenetic_detour") or {}
                if det.get("detour_used"):
                    frozen_detours.append(det)
            if organ_res is None:
                organ_res = c_rcpt
                primary_org_name = c_org
            elif isinstance(c_rcpt, dict):
                hop0_council_extra.append(c_rcpt)

    # v111.0 Auto-Mode Hop-0 OrganDBHub Open Science Knowledge Fabric (< 5 ms SQLite FTS5, 0.0 MB VRAM):
    # Grounding OEIS, UniProt/ClinVar, SuperCon/JARVIS, IUPHAR bioelectricity, connectomes, IEEE grids & AME2020 isotopes!
    _low_db = str(user_message or "").lower()
    _db_triggers = (
        "oeis", "uniprot", "clinvar", "ybco", "supercon", "mathlib", "chembl", "p00533",
        "iuphar", "ion channel", "herg", "kcnh2", "kcnj2", "kir2.1", "glra1", "ivermectin",
        "gja1", "cx43", "gap junction", "v_mem", "bioelectric",
        "connectome", "elegans", "flywire", "modeldb", "allen brain", "allen cell", "ring attractor",
        "biomodels", "reactome", "rfam", "string ppi", "planmine", "repressilator",
        "ieee 14", "ieee 30", "ieee 57", "ieee 118", "matpower", "dysts", "netzschleuder", "coolprop",
        "ame2020", "refractiveindex", "refractive index", "15n4", "linbo3",
    )
    if any(k in _low_db for k in _db_triggers):
        try:
            import re as _re
            from symbioteos.core.organ_db_hub import OrganDBHub
            hub = getattr(engine, "_organ_db_hub", None)
            if hub is None:
                hub = OrganDBHub()
                setattr(engine, "_organ_db_hub", hub)
            db_facts: list[str] = []
            m_seq = _re.search(r"\[(\s*\d+(?:\s*,\s*\d+){2,12}\s*)\]", user_message)
            if m_seq:
                seq_terms = [int(x.strip()) for x in m_seq.group(1).split(",") if x.strip().isdigit()]
                q_oeis = hub.query(m_seq.group(1), domain="oeis", terms=seq_terms, limit=2)
                for row in ((q_oeis.get("results") or {}).get("oeis") or [])[:2]:
                    db_facts.append(f"OEIS {row.get('a_id') or row.get('a_number')}: {row.get('name')} | terms={row.get('terms')} | formula={row.get('formula', '')}")
            if "ybco" in _low_db or "supercon" in _low_db:
                q_mat = hub.query("YBCO" if "ybco" in _low_db else user_message[:80], domain="materials", limit=2)
                for row in ((q_mat.get("results") or {}).get("materials") or [])[:2]:
                    db_facts.append(f"Material {row.get('material_id') or row.get('name')}: Tc={row.get('tc_k')}K, Hc2={row.get('hc2_tesla')}T, notes={str(row.get('scaling_notes') or row.get('notes') or '')[:140]}")
            m_acc = _re.search(r"\b([OPQ][0-9][A-Z0-9]{3}[0-9]|[A-NR-Z][0-9](?:[A-Z][A-Z0-9]{2}[0-9]){1,2})\b", user_message)
            if m_acc:
                cj = hub.cross_join_entity(accession=m_acc.group(1))
                bc = (cj.get("joins") or {}).get("bio_to_chem") or {}
                if bc:
                    pa = (bc.get("protein_anchors") or [{}])[0]
                    r_det = ", ".join(
                        f"{d.get('accession')}({d.get('gene_symbol')})" if d.get("gene_symbol") else str(d.get("accession") or "")
                        for d in (bc.get("cross_target_repurposing_details") or [])
                    )
                    ligs = ", ".join(f"{l.get('name')}({l.get('ligand_id')})" for l in (bc.get("linked_ligands") or [])[:4])
                    ba_str = ", ".join(
                        f"{b.get('ligand_name')} {b.get('assay_type')}={b.get('affinity_nm')}nM (p={b.get('p_affinity')})"
                        for b in (bc.get("experimental_bioactivity") or [])[:3]
                    )
                    db_facts.append(f"BioChem CrossJoin {pa.get('accession', m_acc.group(1))} {pa.get('gene_symbol', '')}: ligands=[{ligs}] | bioactivity=[{ba_str}] | cross_target_repurposing=[{r_det}]")
            if any(k in _low_db for k in ("iuphar", "ion channel", "herg", "kcnh2", "kcnj2", "kir2.1", "glra1", "ivermectin", "gja1", "cx43", "gap junction", "v_mem", "bioelectric")):
                _be_toks = _re.findall(r"\b(?:GLRA1|GJA1|KCNH2|KCNJ2|SCN5A|ATP1A1|CACNA1C|HCN1|Ivermectin|Cx43|hERG|Kir2\.1)\b", user_message, _re.I)
                _be_q = " ".join(dict.fromkeys(_be_toks)) if _be_toks else user_message[:140]
                cj_be = hub.cross_join_entity(bioelectric=_be_q)
                bm = (cj_be.get("joins") or {}).get("bioelectric_morphogenesis") or {}
                ghk = bm.get("ghk_v_mem_simulation") or {}
                chs = [f"{c.get('gene_symbol')}({c.get('ion_selectivity')})" for c in (bm.get("channels") or [])[:3]]
                _herg_armed = bool(bm.get("cardiac_herg_safety_reference", {}).get("qt_prolongation_gate_active"))
                _herg_lbl = "ARMED_HIGH_AFFINITY_BLOCKERS_INDEXED(NOT_CLEARED_FOR_CLINICAL_SAFETY;LOCAL_DB_SCREEN_ONLY)" if _herg_armed else "NO_BLOCKER_INDEXED(REQUIRES_PATCH_CLAMP;LOCAL_DB_SCREEN_ONLY)"
                if ghk:
                    db_facts.append(
                        f"BioelectricJoin channels=[{', '.join(chs)}] | GHK({ghk.get('perturbation')}): "
                        f"V_base={ghk.get('v_mem_baseline_mv')}mV -> V_mod={ghk.get('v_mem_modulated_mv')}mV "
                        f"(dV={ghk.get('delta_v_mem_mv')}mV {ghk.get('direction')}) | hERG_QT_WARNING_GATE={_herg_lbl}"
                    )
            if any(k in _low_db for k in ("connectome", "elegans", "flywire", "modeldb", "allen brain", "allen cell", "ring attractor")):
                _m_conn_id = _re.search(r"\b(CONN_[A-Z0-9_]+|MODELDB_\d+|ALLEN_CELL_\d+|SILICON_[A-Z0-9_]+)\b", user_message)
                if _m_conn_id:
                    _nc_q = _m_conn_id.group(1)
                elif "elegans" in _low_db or "openworm" in _low_db:
                    _nc_q = "CONN_CELEGANS_FULL_OPENWORM"
                elif "flywire" in _low_db or "ring attractor" in _low_db:
                    _nc_q = "CONN_FLYWIRE_CX_RING"
                else:
                    _nc_q = user_message[:140]
                cj_nc = hub.cross_join_entity(neuro_connectome=_nc_q)
                cs = (cj_nc.get("joins") or {}).get("connectome_spectral_isomorphism") or {}
                nrecs = cs.get("neuro_records") or []
                if nrecs:
                    r0 = nrecs[0]
                    st = r0.get("spectral_topology") or {}
                    sref = cs.get("silicon_isomorphism_reference") or {}
                    sst = sref.get("spectral_topology") or {}
                    db_facts.append(
                        f"ConnectomeSpectral {r0.get('record_id')} ({r0.get('species')}, V={r0.get('n_nodes')}, E={r0.get('n_edges')}): "
                        f"lambda2={st.get('fiedler_lambda_2_norm', 0)} beta1={st.get('betti_1_independent_cycles', 0)} gap_edges={st.get('gap_junction_edges', 0)} "
                        f"| SiliconRef(LawVIII lambda2={sst.get('fiedler_lambda_2_norm', 0)} beta1={sst.get('betti_1_independent_cycles', 0)})"
                    )
            if any(k in _low_db for k in ("ieee 14", "ieee 30", "ieee 57", "ieee 118", "matpower", "dysts", "netzschleuder", "coolprop")):
                _cy_toks = _re.findall(r"\b(?:IEEE[\s_-]*(?:14|30|57|118|300)|MATPOWER_[A-Z0-9_]+|Lorenz|Rossler|FitzHugh|nitrogen|LN2|oxygen|methane|CO2|sCO2|helium|water)\b", user_message, _re.I)
                _cy_q = " ".join(dict.fromkeys(_cy_toks)) if _cy_toks else user_message[:140]
                cj_cy = hub.cross_join_entity(cybernetics=_cy_q)
                cg = (cj_cy.get("joins") or {}).get("cybernetics_grid_ode") or {}
                crecs = cg.get("cybernetics_records") or []
                if crecs:
                    c0 = crecs[0]
                    ta = c0.get("topology_audit") or {}
                    eos = cg.get("coolprop_real_fluid_eos") or {}
                    db_facts.append(
                        f"CyberneticsBench {c0.get('bench_id')}: {c0.get('equations_or_topology', '')[:160]} "
                        f"| bridges={ta.get('n_minus_1_radial_bridges', [])} beta1={ta.get('betti_1_independent_cycles', c0.get('invariants', {}).get('beta_1_cycles', 0))}"
                        + (f" | CoolProp({eos.get('fluid')} Tc={eos.get('t_crit_k')}K Pc={eos.get('p_crit_mpa')}MPa Tboil={eos.get('t_boil_1atm_k')}K)" if eos else "")
                    )
            if any(k in _low_db for k in ("ame2020", "refractiveindex", "refractive index", "15n4", "15n", "linbo3")):
                _m_iso = _re.search(r"\b(15N|14N|13C|12C|16O|18O|235U|238U|SiO2|LiNbO3|BK7|Diamond)\b", user_message, _re.I)
                _iso_q = _m_iso.group(1) if _m_iso else user_message[:100]
                cj_io = hub.cross_join_entity(isotope_optic=_iso_q)
                pio = (cj_io.get("joins") or {}).get("isotope_optics_forensic", {}).get("physics_isotopes_optics") or []
                if pio:
                    p0 = pio[0]
                    db_facts.append(f"PhysicsRef {p0.get('entry_id')} ({p0.get('symbol_or_formula')}): primary={p0.get('val_primary')} | {str(p0.get('notes') or '')[:140]}")
            if any(k in _low_db for k in ("biomodels", "reactome", "rfam", "string ppi", "planmine", "repressilator")):
                pws = hub.query_pathways(user_message[:100], limit=2)
                for pw in pws[:2]:
                    db_facts.append(f"Pathway {pw.get('pathway_id')} ({pw.get('category')}): {pw.get('name')} | {str(pw.get('kinetics_summary') or '')[:140]}")
            if db_facts:
                db_rcpt = {
                    "organ": "OrganDBHub_LocalScienceIndex",
                    "verifier_status": "EXACT_VERIFIED",
                    "exact_value": " ; ".join(db_facts)[:1600],
                    "summary": "OrganDBHub local SQLite verified records [LOCAL_DB_SCREEN]: " + " | ".join(db_facts)[:1800],
                    "council_tier": 0,
                }
                if organ_res is None:
                    organ_res = db_rcpt
                else:
                    hop0_council_extra.append(db_rcpt)
        except Exception:
            pass

    return organ_res, hop0_council_extra, frozen_detours


def stream_hop0_receipts_and_reflexes(
    engine: Any,
    *,
    organ_res: dict[str, Any] | None,
    hop0_council_extra: list[dict[str, Any]],
    user_message: str,
    bio_ignition: dict[str, Any],
    epistemic_badge: str,
    turn_entry: dict[str, Any],
    turn_reflex_arcs: list[dict[str, Any]],
):
    """
    Generator yielding Hop-0 pre-cortex scout, streaming Imagine batch,
    parallel council receipts, scoped Organ 103 reflex cascades, and
    Hodge-Helmholtz conflict arbitration.
    Returns `(organ_res, epistemic_badge, hop0_reflex_receipts)`.
    """
    if organ_res is None and hasattr(engine, "organ103_bionet") and bio_ignition.get("quorum_state") == "GLOBAL_IGNITION":
        scout_plan = engine.organ103_bionet.plan_pre_cortex_scout(user_message, bio_ignition)
        if scout_plan is not None:
            t_sc = time.perf_counter()
            scout_res = engine._dispatch_native_organ_call(scout_plan["organ"], scout_plan["payload"])
            sc_ms = round((time.perf_counter() - t_sc) * 1000.0, 2)
            if isinstance(scout_res, dict) and scout_res.get("verifier_status") == "EXACT_VERIFIED":
                organ_res = scout_res
                epistemic_badge = "VERIFIED"
                turn_entry["organ"] = scout_res["organ"]
                turn_entry["organ_fired"] = True
                turn_entry["epistemic_badge"] = "VERIFIED"
                sc_arc = {
                    "src_organ": "Organ103_BioNetwork",
                    "dst_organ": scout_res["organ"],
                    "cytokine": scout_plan["cytokine"],
                    "rationale": scout_plan["rationale"],
                    "depth": 1,
                    "verifier_status": scout_res["verifier_status"],
                    "exact_value": str(scout_res.get("exact_value") or "")[:180],
                    "elapsed_ms": sc_ms,
                    "sha12": hashlib.sha256(f"scout:{scout_res['organ']}:{scout_res.get('exact_value', '')}".encode("utf-8")).hexdigest()[:12],
                }
                turn_reflex_arcs.append(sc_arc)
                if hasattr(engine, "turn_blackboard"):
                    engine.turn_blackboard.record_reflex_arc(sc_arc)
                yield ("bionet_reflex", sc_arc)

    if organ_res is not None and organ_res.get("verifier_status") == "STREAMING":
        for _ev_k, _ev_p in engine.imagine_studio.stream_chat_organ(
            organ_res["streaming_req"],
            session_id=str(getattr(engine, "_active_session_id", "default")),
        ):
            if _ev_k == "__final__":
                organ_res = _ev_p
                epistemic_badge = "VERIFIED" if organ_res.get("verifier_status") == "EXACT_VERIFIED" else epistemic_badge
            else:
                yield (_ev_k, _ev_p)

    hop0_reflex_receipts: list[dict[str, Any]] = []
    if organ_res is not None and (
        organ_res.get("verifier_status") == "EXACT_VERIFIED"
        or organ_res.get("organ") in _ALWAYS_EMIT_ORGANS
    ):
        hop0_cytokines = (
            engine.organ103_bionet.extract_cytokines(organ_res, user_message=user_message)
            if hasattr(engine, "organ103_bionet")
            else []
        )
        if hasattr(engine, "turn_blackboard"):
            engine.turn_blackboard.ingest_organ_result(organ_res, hop=0, cytokines=hop0_cytokines)
        yield ("organ_result", {
            "hop": 0,
            "organ": organ_res.get("organ", "UnknownOrgan"),
            "epistemic_badge": epistemic_badge,
            "verifier_status": organ_res.get("verifier_status", "EXEC_FAIL"),
            "exact_value": str(organ_res.get("exact_value", "") or ""),
            "summary": str(organ_res.get("summary") or organ_res.get("error") or ""),
            "visual": organ_res.get("visual"),
            "imagine_asset": organ_res.get("imagine_asset"),
            "morphogenetic_detour": organ_res.get("morphogenetic_detour"),
            "calibration_stats": engine.get_calibration_stats(),
            "dag_hops": engine.hop_counter,
            "dag_root": engine.dag.summary()["root_hash"],
            "dag_valid": engine.dag.verify_merkle_chain(),
            "dag_log": engine.dag_log[-30:],
            "sleep_harvest_count": len(engine.sleep_harvest),
            "sleep_harvest": engine.sleep_harvest[-20:],
        })

        council_seen_organs: set[str] = {str(organ_res.get("organ") or "")}
        for _ex_c_pre in hop0_council_extra:
            _pre_org = str(_ex_c_pre.get("organ") or "")
            if _pre_org:
                council_seen_organs.add(_pre_org)
        council_reflex_keys: set[str] = set()

        for _ex_c in hop0_council_extra:
            _ex_org = str(_ex_c.get("organ") or "UnknownOrgan")
            council_seen_organs.add(_ex_org)
            _ex_cy = (
                engine.organ103_bionet.extract_cytokines(_ex_c, user_message=user_message)
                if hasattr(engine, "organ103_bionet")
                else []
            )
            if hasattr(engine, "turn_blackboard"):
                engine.turn_blackboard.ingest_organ_result(_ex_c, hop=0, cytokines=_ex_cy)
            if hasattr(engine, "organ52_self_model"):
                engine.organ52_self_model.record_organ_invocation(_ex_org, verified=(_ex_c.get("verifier_status") == "EXACT_VERIFIED"))
            yield ("organ_result", {
                "hop": 0,
                "organ": _ex_org,
                "epistemic_badge": "VERIFIED" if _ex_c.get("verifier_status") == "EXACT_VERIFIED" else "VERIFY",
                "verifier_status": _ex_c.get("verifier_status", "EXEC_FAIL"),
                "exact_value": str(_ex_c.get("exact_value", "") or ""),
                "summary": str(_ex_c.get("summary") or _ex_c.get("error") or ""),
                "council_member": True,
                "council_tier": int(_ex_c.get("council_tier", 0)),
                "visual": _ex_c.get("visual"),
                "morphogenetic_detour": _ex_c.get("morphogenetic_detour"),
                "dag_hops": engine.hop_counter,
                "dag_root": engine.dag.summary()["root_hash"],
                "dag_valid": engine.dag.verify_merkle_chain(),
                "dag_log": engine.dag_log[-30:],
            })
            if hasattr(engine, "organ103_bionet") and _ex_cy:
                _arcs_ex = engine.organ103_bionet.execute_reflex_cascade(
                    _ex_org,
                    _ex_c,
                    engine._dispatch_native_organ_call,
                    user_message=user_message,
                    already_executed=set(council_seen_organs) | council_reflex_keys,
                )
                for _arc_e in _arcs_ex:
                    _ch_e = _arc_e.get("receipt") or {}
                    _ap_e = {k: v for k, v in _arc_e.items() if k != "receipt"}
                    _dst_e = str(_ap_e.get("dst_organ") or _ch_e.get("organ") or "")
                    _tag_e = str(_ap_e.get("action_tag") or "")
                    if _dst_e:
                        council_reflex_keys.add(f"{_dst_e}::{_tag_e}" if _tag_e else _dst_e)
                    turn_reflex_arcs.append(_ap_e)
                    if hasattr(engine, "turn_blackboard"):
                        engine.turn_blackboard.record_reflex_arc(_ap_e)
                        engine.turn_blackboard.ingest_organ_result(
                            _ch_e,
                            hop=0,
                            cytokines=engine.organ103_bionet.extract_cytokines(_ch_e, user_message=user_message),
                        )
                    yield ("bionet_reflex", _ap_e)
                    if _ch_e.get("verifier_status") == "EXACT_VERIFIED":
                        _ch_e["reflex_src"] = _ap_e.get("src_organ", _ex_org)
                        _ch_e["reflex_cytokine"] = _ap_e.get("cytokine", "REFLEX")
                        hop0_reflex_receipts.append(_ch_e)
                        yield ("organ_result", {
                            "hop": 0,
                            "organ": _ch_e.get("organ", "UnknownOrgan"),
                            "epistemic_badge": "VERIFIED",
                            "verifier_status": _ch_e.get("verifier_status", "EXACT_VERIFIED"),
                            "exact_value": str(_ch_e.get("exact_value", "") or ""),
                            "summary": str(_ch_e.get("summary") or _ch_e.get("error") or ""),
                            "autonomic_reflex": True,
                            "reflex_src": _ap_e["src_organ"],
                            "reflex_cytokine": _ap_e["cytokine"],
                            "visual": _ch_e.get("visual"),
                            "dag_hops": engine.hop_counter,
                            "dag_root": engine.dag.summary()["root_hash"],
                            "dag_valid": engine.dag.verify_merkle_chain(),
                            "dag_log": engine.dag_log[-30:],
                        })

        if hasattr(engine, "organ103_bionet") and hop0_cytokines:
            _arcs0 = engine.organ103_bionet.execute_reflex_cascade(
                str(organ_res.get("organ") or ""),
                organ_res,
                engine._dispatch_native_organ_call,
                user_message=user_message,
                already_executed=set(council_seen_organs) | council_reflex_keys,
            )
            for _arc in _arcs0:
                _child = _arc.get("receipt") or {}
                _arc_pub = {k: v for k, v in _arc.items() if k != "receipt"}
                _dst_0 = str(_arc_pub.get("dst_organ") or _child.get("organ") or "")
                _tag_0 = str(_arc_pub.get("action_tag") or "")
                if _dst_0:
                    council_reflex_keys.add(f"{_dst_0}::{_tag_0}" if _tag_0 else _dst_0)
                turn_reflex_arcs.append(_arc_pub)
                if hasattr(engine, "turn_blackboard"):
                    engine.turn_blackboard.record_reflex_arc(_arc_pub)
                    engine.turn_blackboard.ingest_organ_result(
                        _child,
                        hop=0,
                        cytokines=engine.organ103_bionet.extract_cytokines(_child, user_message=user_message),
                    )
                yield ("bionet_reflex", _arc_pub)
                if _child.get("verifier_status") == "EXACT_VERIFIED":
                    _child["reflex_src"] = _arc_pub.get("src_organ", str(organ_res.get("organ") or "BioNet"))
                    _child["reflex_cytokine"] = _arc_pub.get("cytokine", "REFLEX")
                    hop0_reflex_receipts.append(_child)
                    yield ("organ_result", {
                        "hop": 0,
                        "organ": _child.get("organ", "UnknownOrgan"),
                        "epistemic_badge": "VERIFIED",
                        "verifier_status": _child.get("verifier_status", "EXEC_FAIL"),
                        "exact_value": str(_child.get("exact_value", "") or ""),
                        "summary": str(_child.get("summary") or _child.get("error") or ""),
                        "autonomic_reflex": True,
                        "reflex_src": _arc_pub["src_organ"],
                        "reflex_cytokine": _arc_pub["cytokine"],
                        "visual": _child.get("visual"),
                        "dag_hops": engine.hop_counter,
                        "dag_root": engine.dag.summary()["root_hash"],
                        "dag_valid": engine.dag.verify_merkle_chain(),
                        "dag_log": engine.dag_log[-30:],
                    })

            if hop0_reflex_receipts and hasattr(engine.organ103_bionet, "arbitrate_receipt_conflicts"):
                _hodge0 = engine.organ103_bionet.arbitrate_receipt_conflicts(
                    [organ_res] + hop0_reflex_receipts,
                    engine._dispatch_native_organ_call,
                    user_message=user_message,
                )
                for _res_h in (_hodge0.get("resolutions") or []):
                    _tie_r = _res_h.get("receipt") or {}
                    if _tie_r.get("verifier_status") == "EXACT_VERIFIED":
                        hop0_reflex_receipts.append(_tie_r)
                        if hasattr(engine, "turn_blackboard"):
                            engine.turn_blackboard.ingest_organ_result(_tie_r, hop=0, cytokines=["HODGE_CONFLICT_RECONCILED"])

    return organ_res, epistemic_badge, hop0_reflex_receipts
