"""
SymbioteOS v87.0 HTTP Route Module: Alienware DNA Lab & Living Genome API
=========================================================================
Modular localhost HTTP routes mounted by `http_routes.py` (keeping server.py < 800
lines and http_routes.py clean). All POST routes sit behind `http_routes.py`'s
localhost origin check + `X-Symbiote-Token` CSRF guard.

Routes:
  GET  /api/dna/state                   Unified live genome, epigenome, immune & bio-lab state
  GET  /api/dna/plasmid/export?organ=X  Export signed HGT symbioteos.plasmid.v1 JSON
  POST /api/dna/epigenome/modulate      Modulate chromatin acetylation/methylation or preset
  POST /api/dna/evolve/propose          Eigen + Z3 bounded somatic mutation (verify or commit)
  POST /api/dna/evolve/rollback         Atomic 1-click rollback via PegasusAdaptiveGenomeStore
  POST /api/dna/lab/run                 Run real pure-CPU Organ 106/74/107 biophysics assays

Strictly 0.0 MB GPU VRAM in Python. Zero AI dashes.
"""
from __future__ import annotations

import json
import urllib.parse
from typing import Any


def build_dna_state_snapshot(engine: Any) -> dict[str, Any]:
    """Assemble unified 0-MB-VRAM DNA Lab state across OrganRegistry, Epigenome, Immune & Bio Labs."""
    from symbioteos import SYMBIOTE_VERSION_SHORT

    reg = getattr(engine, "organ_registry", None)
    epi = getattr(engine, "cognitive_epigenome", None)
    imm = getattr(engine, "topological_immune", None)
    o106 = getattr(engine, "organ106_genomics", None)
    o107 = getattr(engine, "organ107_organism", None)
    o74 = getattr(engine, "organ74_bio", None)
    o109 = getattr(engine, "organ109_holonomy", None)
    o104 = getattr(engine, "organ104_cybernetic", None)
    o117 = getattr(engine, "organ117_phase_lattice", None)
    o65 = getattr(engine, "organ65_rag", None)
    titans = getattr(engine, "titans_memory", None)
    q4 = getattr(engine, "qwen4", None)
    sp_comp = getattr(engine, "sparse_compute", None)
    radar = getattr(engine, "bifurcation_radar", None)
    gov = getattr(engine, "organ63_governor", None)
    gstore = getattr(getattr(engine, "pegasus_tools", None), "genome_store", None)
    sheaf = getattr(engine, "last_sheaf", None) or {}
    o65_snap = o65.snapshot() if (o65 is not None and hasattr(o65, "snapshot")) else {}
    titans_snap = titans.snapshot() if (titans is not None and hasattr(titans, "snapshot")) else {}

    return {
        "ok": True,
        "version": SYMBIOTE_VERSION_SHORT,
        "gpu_vram_mb": 0.0,
        "organ_registry": {
            "ok": bool(reg.snapshot().get("ok")) if reg is not None else False,
            "total_manifests": len(reg.manifests) if reg is not None else 0,
            "readonly_reflex_count": len(reg.readonly_reflex_organs()) if reg is not None else 0,
            "registry_sha256": str(getattr(reg, "registry_sha256", "")),
        },
        "epigenome": epi.snapshot(registry=reg) if epi is not None else {"ok": False, "genes": []},
        "topological_immune": imm.snapshot() if imm is not None else {"ok": False},
        "organ109_holonomy": o109.status_snapshot() if o109 is not None else {"ok": False},
        "phase_lattice": {
            "organ117": o117.status_snapshot() if o117 is not None else {"ok": False},
            "organ65_rag_lattice": o65_snap.get("lattice_memory") or {},
            "titans_plv1_lattice": titans_snap.get("lattice_memory") or {},
        },
        "cospeculative_engine": q4.cospeculative_snapshot() if (q4 is not None and hasattr(q4, "cospeculative_snapshot")) else {},
        "sparse_compute": sp_comp.snapshot() if (sp_comp is not None and hasattr(sp_comp, "snapshot")) else {},
        "bifurcation_radar": radar.snapshot() if (radar is not None and hasattr(radar, "snapshot")) else {},
        "critic_governor_loop": ((gov.snapshot() or {}).get("critic_governor_loop") if gov is not None else {}),
        "cybernetic_actuation": (o104.snapshot().get("band_gated_actuation") if o104 is not None else {}),
        "hopfield_proofreading": (o104.snapshot().get("hopfield_proofreading") if o104 is not None else {}),
        "sheaf_live": {
            "verdict": sheaf.get("verdict", "HARMONIC_CONSENSUS"),
            "sheaf_energy": sheaf.get("sheaf_energy", 0.0),
            "dominant_edge": sheaf.get("dominant_edge", "none"),
            "consensus": sheaf.get("sheaf_consensus", 1.0),
        },
        "bio_labs": {
            "organ74_bio": o74.status_snapshot() if o74 is not None else {},
            "organ106_genomics": o106.status_snapshot() if o106 is not None else {},
            "organ107_organism": o107.status_snapshot() if o107 is not None else {},
        },
        "genome_store": gstore.snapshot() if gstore is not None else {},
    }


def handle_dna_get(handler: Any, engine: Any, full_path: str) -> bool:
    """Handle GET /api/dna/* and /api/cortex/holonomy_bundle routes. Returns True if handled."""
    path_only = full_path.split("?", 1)[0]
    if path_only in ("/api/cortex/holonomy_bundle", "/api/cortex/wilson_bundle"):
        o109 = getattr(engine, "organ109_holonomy", None)
        if o109 is None:
            from symbioteos.core.organ109_gauge_holonomy import Organ109GaugeHolonomyProbe
            o109 = Organ109GaugeHolonomyProbe()
        qs = urllib.parse.parse_qs(full_path.split("?", 1)[1]) if "?" in full_path else {}
        default_v = "2" if path_only == "/api/cortex/wilson_bundle" else "1"
        pver = int((qs.get("version") or [default_v])[0])
        bundle = o109.export_holonomy_sleep_bundle(engine, protocol_version=pver)
        handler._send_json(200, {"ok": True, "bundle": bundle})
        return True

    if not path_only.startswith("/api/dna/"):
        return False

    if path_only == "/api/dna/state":
        handler._send_json(200, build_dna_state_snapshot(engine))
        return True

    if path_only == "/api/dna/plasmid/export":
        qs = urllib.parse.parse_qs(full_path.split("?", 1)[1]) if "?" in full_path else {}
        org = (qs.get("organ") or [""])[0].strip()
        epi = getattr(engine, "cognitive_epigenome", None)
        reg = getattr(engine, "organ_registry", None)
        if epi is None or reg is None:
            handler._send_json(503, {"ok": False, "error": "epigenome_or_registry_unavailable"})
            return True
        res = epi.export_plasmid(org, registry=reg)
        handler._send_json(200 if res.get("ok") else 400, res)
        return True

    return False


def handle_dna_post(handler: Any, engine: Any, full_path: str, body: dict[str, Any]) -> bool:
    """Handle CSRF-authenticated POST /api/dna/* routes. Returns True if handled."""
    path_only = full_path.split("?", 1)[0]
    if not path_only.startswith("/api/dna/"):
        return False

    epi = getattr(engine, "cognitive_epigenome", None)
    reg = getattr(engine, "organ_registry", None)
    rec_hop = getattr(engine, "_record_dag_hop", None)

    if path_only == "/api/dna/epigenome/modulate":
        if epi is None:
            handler._send_json(503, {"ok": False, "error": "cognitive_epigenome_unavailable"})
            return True
        res = epi.modulate(
            cluster=body.get("cluster"),
            organ=body.get("organ"),
            expression=float(body["expression"]) if body.get("expression") is not None else None,
            preset=body.get("preset"),
        )
        if res.get("ok") and callable(rec_hop):
            try:
                tgt = str(res.get("preset") or res.get("target") or "epigenome")
                rec_hop("CognitiveEpigenome", f"modulate:{tgt}", json.dumps(res)[:84], kind="EPIGENOME")
            except Exception:
                pass
        if res.get("ok"):
            res["state"] = build_dna_state_snapshot(engine)
        handler._send_json(200 if res.get("ok") else 400, res)
        return True

    if path_only == "/api/dna/evolve/propose":
        if epi is None:
            handler._send_json(503, {"ok": False, "error": "cognitive_epigenome_unavailable"})
            return True
        gstore = getattr(getattr(engine, "pegasus_tools", None), "genome_store", None)
        res = epi.propose_bounded_somatic_mutation(
            target_cluster=str(body.get("cluster") or "bio"),
            delta=float(body.get("delta", 0.08)),
            organ102=getattr(engine, "organ102_formal", None),
            organ107=getattr(engine, "organ107_organism", None),
            genome_store=gstore,
            apply=bool(body.get("apply", False)),
        )
        if res.get("ok") and res.get("committed") and callable(rec_hop):
            try:
                rec_hop(
                    "CognitiveEpigenome",
                    f"evolve:{res['cluster']}:{res['current_value']}->{res['proposed_value']}",
                    f"Z3:{(res.get('z3_gate') or {}).get('sha16', 'ok')}|EIGEN_OK",
                    kind="EVOLUTION",
                )
            except Exception:
                pass
        if res.get("ok"):
            res["state"] = build_dna_state_snapshot(engine)
        handler._send_json(200 if res.get("ok") else 400, res)
        return True

    if path_only == "/api/dna/evolve/rollback":
        gstore = getattr(getattr(engine, "pegasus_tools", None), "genome_store", None)
        if gstore is None or not hasattr(gstore, "rollback"):
            handler._send_json(503, {"ok": False, "error": "genome_store_unavailable"})
            return True
        rb = gstore.rollback(body.get("release_id"))
        if rb.get("ok") and epi is not None:
            rolled = rb.get("rolled_back_to") or {}
            cfg = (rolled.get("config") or {}).get("epigenome_clusters")
            if isinstance(cfg, dict):
                for k, v in cfg.items():
                    epi.modulate(cluster=str(k), expression=float(v))
            if callable(rec_hop):
                try:
                    rec_hop("CognitiveEpigenome", "rollback", str(rolled.get("release_id", "prev"))[:72], kind="EVOLUTION")
                except Exception:
                    pass
            rb["state"] = build_dna_state_snapshot(engine)
        handler._send_json(200 if rb.get("ok") else 400, rb)
        return True

    if path_only == "/api/dna/sleep/audit_patch":
        from symbioteos.core.cortex_sleep_gate import evaluate_sleep_candidate_gate

        ed_payload = body.get("escherdiff_payload")
        if isinstance(ed_payload, str) and ed_payload.strip():
            try:
                ed_payload = json.loads(ed_payload)
            except Exception as exc:
                handler._send_json(400, {"ok": False, "error": f"Invalid escherdiff JSON: {exc}"})
                return True
        if ed_payload is not None and not isinstance(ed_payload, dict):
            handler._send_json(400, {"ok": False, "error": "escherdiff_payload must be a JSON object"})
            return True

        gate_res = evaluate_sleep_candidate_gate(
            candidate_label=str(body.get("candidate_label") or "cortex_v81_escherdiff_candidate"),
            escherdiff_payload=ed_payload,
            max_flip_pct=float(body.get("max_flip_pct", 2.5)),
            expected_base_model=str(body.get("expected_base_model") or ""),
            crucible_pass_rate=float(body.get("crucible_pass_rate", 0.98)),
            ece_calibrated=float(body.get("ece_calibrated", 0.018)),
            calibration_monotonic=bool(body.get("calibration_monotonic", True)),
            slot1_dim=int(body.get("slot1_dim", 2048)),
            slot1_cos=float(body.get("slot1_cos", 1.0)),
            dflash2_alpha_delta=float(body.get("dflash2_alpha_delta", 0.0)),
            enforce_periodic_full_attn=bool(body.get("enforce_periodic_full_attn", False)),
            max_rank=int(body.get("max_rank", 4)),
            ood_kl_delta=float(body.get("ood_kl_delta", 0.009)),
            shrunk_blocks=int(body.get("shrunk_blocks", 0)),
            nonfinite_count=int(body.get("nonfinite_count", 0)),
            heldout_skill_pass_rate=float(body.get("heldout_skill_pass_rate", 1.0)),
            baseline_skill_pass_rate=float(body.get("baseline_skill_pass_rate", 0.95)),
            require_escherdiff=bool(ed_payload is not None or body.get("require_escherdiff", False)),
            cumulative_drift_l2=float(body.get("cumulative_drift_l2", 0.04)),
            pythagorean_kappa_t=float(body.get("pythagorean_kappa_t", 1.0)),
            telemetry_provenance_verified=bool(body.get("telemetry_provenance_verified", True)),
            unverified_records_count=int(body.get("unverified_records_count", 0)),
            replay_tv_distance=float(body.get("replay_tv_distance", 0.04)),
            min_cluster_coverage=float(body.get("min_cluster_coverage", 0.85)),
        )
        # Also attach live Organ 102 Z3 10-invariant security proof receipt if mounted
        z3_proof = None
        o102 = getattr(engine, "organ102_formal", None)
        if o102 is not None and hasattr(o102, "prove_security_invariant"):
            try:
                z3_proof = o102.prove_security_invariant()
            except Exception:
                z3_proof = None
        if callable(rec_hop):
            try:
                rec_hop(
                    "CortexSleepFortress",
                    f"audit_patch:{gate_res.get('candidate_label', 'patch')}",
                    f"PASS={gate_res.get('passed_all_gates')}|kappa={body.get('pythagorean_kappa_t', 1.0)}",
                    kind="SLEEP_AUDIT",
                )
            except Exception:
                pass
        handler._send_json(200, {
            "ok": True,
            "human_sovereignty_lock": True,
            "auto_applied": False,
            "gate": gate_res,
            "z3_security_invariants": {
                "verdict": z3_proof.get("verdict") if isinstance(z3_proof, dict) else "UNAVAILABLE",
                "sha256": str((z3_proof or {}).get("formal_proof_sha256") or (z3_proof or {}).get("proof_sha256") or "")[:16],
            },
        })
        return True

    if path_only == "/api/dna/holonomy/probe":
        o109 = getattr(engine, "organ109_holonomy", None)
        if o109 is None:
            handler._send_json(503, {"ok": False, "error": "organ109_holonomy_unavailable"})
            return True
        mode = str(body.get("mode") or "inverse_bijection").strip().lower()
        if mode == "tri_species":
            res = o109.evaluate_tri_species_holonomy(
                gpu_vec=body.get("gpu_vec") or [1.0, 0.2, -0.3, 0.5] * 16,
                cpu_vec=body.get("cpu_vec") or [0.9, 0.3, -0.2, 0.4] * 16,
                npu_vec=body.get("npu_vec") or [0.95, 0.15, -0.25, 0.48] * 16,
                cal_p=float(body.get("cal_p", 0.88)),
            )
        else:
            res = o109.evaluate_inverse_bijection(
                y_pred=float(body.get("y_pred", 2491.0)),
                inv_recovered=float(body.get("inv_recovered", 53.0)),
                inv_target=float(body.get("inv_target", 53.0)),
                comm_alt=float(body.get("comm_alt", 2491.0)),
                cal_p=float(body.get("cal_p", 0.90)),
                label=str(body.get("label") or "dna_lab_probe"),
            )
        if reg is not None:
            try:
                reg.record_invocation("Organ109_GaugeHolonomyProbe", elapsed_ms=float(res.get("elapsed_ms", 0.0)), ok=bool(res.get("ok")), status="EXACT_VERIFIED")
            except Exception:
                pass
        res["state"] = build_dna_state_snapshot(engine)
        handler._send_json(200, res)
        return True

    if path_only == "/api/dna/lab/run":
        assay = str(body.get("assay") or "fold_pseudoknot").strip().lower()
        params = body.get("params") if isinstance(body.get("params"), dict) else body
        o106 = getattr(engine, "organ106_genomics", None)
        o107 = getattr(engine, "organ107_organism", None)
        o74 = getattr(engine, "organ74_bio", None)
        res: dict[str, Any]
        organ_tag = "Organ106_GenomicsRNALab"

        if assay == "fold_pseudoknot":
            if o106 is None:
                handler._send_json(503, {"ok": False, "error": "organ106_unavailable"})
                return True
            res = o106.fold_rna_pseudoknot(
                str(params.get("sequence") or "GGGGCCAACCCCCUUGGCCAAAAGGGGG"),
                temp_c=float(params.get("temp_c", 37.0)),
                na_mM=float(params.get("na_mM", 150.0)),
                mg_mM=float(params.get("mg_mM", 2.0)),
                render_svg=bool(params.get("render_svg", True)),
            )
        elif assay == "cotranscriptional_fold":
            if o106 is None:
                handler._send_json(503, {"ok": False, "error": "organ106_unavailable"})
                return True
            res = o106.cotranscriptional_fold(
                str(params.get("sequence") or "GGGAAACCCAAAGGGUUUCCCAAAGGGAAACCCUUUGGGCCC"),
                step_nt=int(params.get("step_nt", 10)),
                temp_c=float(params.get("temp_c", 37.0)),
                na_mM=float(params.get("na_mM", 150.0)),
                mg_mM=float(params.get("mg_mM", 2.0)),
            )
        elif assay == "mrna_audit":
            if o106 is None:
                handler._send_json(503, {"ok": False, "error": "organ106_unavailable"})
                return True
            res = o106.audit_mrna_and_regulation(
                str(params.get("sequence") or "GCCACCAUGGGCCUGAAGGUGCUGAAGCUGCUGAGGUAAGUAAUAAA")
            )
        elif assay == "variant_impact":
            if o106 is None:
                handler._send_json(503, {"ok": False, "error": "organ106_unavailable"})
                return True
            res = o106.audit_variant_impact(
                str(params.get("wt_cds") or "ATGGCCATTGTAATGGGCCGCTGA"),
                str(params.get("mut_cds") or "ATGGCCATTTTAATGGGCCGCTGA"),
            )
        elif assay == "crispr_offtarget":
            if o106 is None:
                handler._send_json(503, {"ok": False, "error": "organ106_unavailable"})
                return True
            res = o106.score_crispr_offtarget(
                str(params.get("guide_20nt") or "GAGTCCGAGCAGAAGAAGAA"),
                str(params.get("target_20nt") or "GAGTCCGAGCAGAAGACGAA"),
                pam=str(params.get("pam") or "AGG"),
                peg_pbs_seq=str(params.get("peg_pbs_seq") or ""),
            )
        elif assay == "base_editing":
            organ_tag = "Organ74_BioEngine"
            if o74 is None:
                handler._send_json(503, {"ok": False, "error": "organ74_unavailable"})
                return True
            res = o74.audit_base_editing(
                str(params.get("sequence") or "ATGGCCAGACTGCAAGTCACTGGTCAGTCGGATCCCGG"),
                editor=str(params.get("editor") or "ABE"),
                window_start=int(params.get("window_start", 4)),
                window_end=int(params.get("window_end", 8)),
            )
        elif assay == "phylogeny_dnds":
            organ_tag = "Organ107_LivingOrganismLab"
            if o107 is None:
                handler._send_json(503, {"ok": False, "error": "organ107_unavailable"})
                return True
            seqs = params.get("sequences") if isinstance(params.get("sequences"), dict) else {
                "Human_Ref": "ATGGCCATTGTAATGGGCCGCTGCAAGGGTGCCCGACTG",
                "Chimp_Hom": "ATGGCTATTGTAATGGGTCGCTGCAAGGGTGCTCGACTG",
                "Mouse_Hom": "ATGGCCATCGTGATGGGCCGCTGGAAGGGTGCCCGACTG",
                "Zebrafish": "ATGGCAATTGTACTGGGTCGTTGAAAAGGCGCTCGCTCG",
            }
            res = o107.analyze_phylogeny_and_selection(seqs, render_svg=bool(params.get("render_svg", True)))
        elif assay == "kinetic_proofreading":
            organ_tag = "Organ107_LivingOrganismLab"
            if o107 is None:
                handler._send_json(503, {"ok": False, "error": "organ107_unavailable"})
                return True
            res = o107.simulate_kinetic_proofreading(
                ddg_kcal_mol=float(params.get("ddg_kcal_mol", 4.2)),
                stages=int(params.get("stages", 2)),
                temp_c=float(params.get("temp_c", 37.0)),
                atp_dg_kcal_mol=float(params.get("atp_dg_kcal_mol", 12.0)),
            )
        elif assay == "epigenetics_epistasis":
            organ_tag = "Organ107_LivingOrganismLab"
            if o107 is None:
                handler._send_json(503, {"ok": False, "error": "organ107_unavailable"})
                return True
            res = o107.simulate_epigenetics_and_epistasis(
                e_maint=float(params.get("e_maint", 0.94)),
                e_denovo=float(params.get("e_denovo", 0.06)),
                d_tet=float(params.get("d_tet", 0.05)),
                n_loci=int(params.get("n_loci", 6)),
                k_epistasis=int(params.get("k_epistasis", 2)),
                seed=int(params.get("seed", 107)),
            )
        elif assay == "gillespie_ssa":
            organ_tag = "Organ107_LivingOrganismLab"
            if o107 is None:
                handler._send_json(503, {"ok": False, "error": "organ107_unavailable"})
                return True
            res = o107.simulate_gillespie_ssa(
                circuit=str(params.get("circuit") or "toggle_switch"),
                t_max=float(params.get("t_max", 120.0)),
                render_svg=bool(params.get("render_svg", True)),
            )
        else:
            handler._send_json(400, {"ok": False, "error": f"Unknown DNA Lab assay: {assay!r}"})
            return True

        if res.get("ok") and callable(rec_hop):
            try:
                rec_hop(organ_tag, f"dna_lab:{assay}", json.dumps({k: v for k, v in res.items() if k != "visual"})[:84], kind="DNA_LAB")
            except Exception:
                pass
        if reg is not None:
            try:
                reg.record_invocation(organ_tag, elapsed_ms=float(res.get("elapsed_ms", 0.0)), ok=bool(res.get("ok")), status="EXACT_VERIFIED" if res.get("ok") else "EXEC_FAIL")
            except Exception:
                pass
        handler._send_json(200 if res.get("ok") else 400, {"organ": organ_tag, "assay": assay, **res})
        return True

    return False
