"""
SymbioteOS v96.0 Pure-CPU Verification Suite (0.0 MB GPU VRAM):
  - Procrustes-Aligned Tri-Species Gauge Connection in Organ 109 (6x flatter geodesics)
  - Live Per-Turn 4-Axis Cognitive Wilson-Loop Tensor (1-alpha, W_inv, W_sym, W_tri)
  - Active Topological Immune Memory 64D Antibody Crystallization + Pre-Compensation
    (verifying TurnState64D.fused64 / unified_64d alias fix!)
  - Bounded Homeostatic Cognitive Epigenome Evolution ([0.85, 1.15] clamped)
  - Open SHA-256 `symbioteos.wilson_loop_sleep_bundle.v2` Protocol Export (zero cortex_lab imports)
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

import numpy as np

from symbioteos.core.cognitive_bus_64d import UnifiedCognitiveBus64D
from symbioteos.core.cognitive_epigenome import CognitiveEpigenome
from symbioteos.core.organ109_gauge_holonomy import (
    HOLONOMY_BUNDLE_SCHEMA,
    WILSON_LOOP_BUNDLE_SCHEMA_V2,
    Organ109GaugeHolonomyProbe,
    compute_holonomy_bundle_sha256,
)
from symbioteos.core.speculative_bifurcation_radar import SpeculativeBifurcationRadar
from symbioteos.core.topological_immune_memory import TopologicalImmuneMemory


def test_turn_state_64d_unified_alias_and_immune_antibody_crystallization(tmp_path: Path) -> None:
    bus = UnifiedCognitiveBus64D()
    rng = np.random.default_rng(9601)
    q4 = rng.standard_normal(2048).astype(np.float32)
    mb = rng.standard_normal(1024).astype(np.float32)
    frame = bus.encode_turn("Compute exact 7^63 mod 101", qwen_emb=q4, mamba_emb=mb, domain="MATH")
    assert frame.unified_64d is frame.fused64
    assert float(np.linalg.norm(frame.unified_64d)) > 0.9

    imm = TopologicalImmuneMemory(store_path=tmp_path / "immune.json")
    pre = imm.pre_turn_sense_and_compensate(
        bus_vec_64d=frame.fused64,
        sheaf_res={"sheaf_energy": 0.62, "edge_residuals": {"routing_QM": 0.52}},
        base_weights=(0.34, 0.33, 0.33),
        prompt_preview="Compute exact 7^63 mod 101",
    )
    assert pre["antigen"]["fired"] is True
    assert imm.antigens_fired_total == 1

    post = imm.record_resolution(
        bus_vec_64d=frame.fused64,
        sheaf_res={"sheaf_energy": 0.62, "edge_residuals": {"routing_QM": 0.52}},
        resolved_weights=(0.30, 0.35, 0.35),
        rescuing_organs=["Organ16_PythonExec", "Organ102_FormalProofKernel"],
        outcome_verified=True,
        domain="MATH",
        prompt_preview="Compute exact 7^63 mod 101",
        pre_turn_antigen_fired=True,
        w_holonomy=0.45,
    )
    assert post["stored"] is True
    assert len(imm.antibodies) == 1
    assert post["antibody_sha16"]

    # Next matching turn must trigger Kernel Parallel-Transport Pre-Compensation
    pre2 = imm.pre_turn_sense_and_compensate(
        bus_vec_64d=frame.fused64,
        sheaf_res={"sheaf_energy": 0.50, "edge_residuals": {"routing_QM": 0.44}},
        base_weights=(0.34, 0.33, 0.33),
    )
    assert pre2["precompensation"]["active"] is True
    assert pre2["precompensation"]["matched_antibodies"] == 1
    assert "Organ16_PythonExec" in pre2["prearmed_organs"]
    assert imm.precompensations_total == 1


def test_organ109_procrustes_gauge_alignment_and_wilson_tensor() -> None:
    o109 = Organ109GaugeHolonomyProbe()
    rng = np.random.default_rng(9602)
    # Create shared latent manifold mapped through 3 distinct orthogonal substrate embeddings
    M_g = rng.standard_normal((16, 2048)).astype(np.float32)
    M_c = rng.standard_normal((16, 1024)).astype(np.float32)
    M_n = rng.standard_normal((16, 384)).astype(np.float32)

    unaligned_vals = []
    aligned_vals = []
    for i in range(10):
        z = rng.standard_normal(16).astype(np.float32)
        res = o109.evaluate_turn_wilson_tensor(
            gpu_vec=z @ M_g,
            cpu_vec=z @ M_c,
            npu_vec=z @ M_n,
            spec_alpha=0.80,
            claim_contradictions=0,
            any_organ_verified=True,
            sheaf_energy=0.12,
            domain="MATH",
            prompt_preview=f"Geodesic test {i}",
            verified_answer="42",
            organ_source="Organ16_PythonExec",
        )
        if i < 3:
            unaligned_vals.append(res["w_tri_unaligned"])
        else:
            aligned_vals.append(res["w_tri_species"])

    assert o109.procrustes_aligned is True
    assert o109.calls_total >= 10
    assert float(np.mean(aligned_vals)) < float(np.mean(unaligned_vals)) * 0.60
    assert o109.last_holonomy["verdict"] == "ORTHOGONAL_LOOP_CLOSED"

    # High-Wilson contradiction turn must flag defect & queue for sleep bundle v2
    bad = o109.evaluate_turn_wilson_tensor(
        gpu_vec=rng.standard_normal(2048).astype(np.float32),
        cpu_vec=rng.standard_normal(1024).astype(np.float32),
        npu_vec=rng.standard_normal(384).astype(np.float32),
        spec_alpha=0.90,
        claim_contradictions=2,
        any_organ_verified=False,
        sheaf_energy=0.72,
        w_sym_override=1.0,
        domain="CRYPTO",
        prompt_preview="Flat confident PBFT trap",
    )
    assert bad["verdict"] == "HIGH_WILSON_LOOP_DEFECT"
    assert bad["w_joint"] >= 0.70
    assert len(o109.wilson_defect_queue) >= 1


def test_radar_four_axis_tensor_and_epigenome_bounded_plasticity(tmp_path: Path) -> None:
    radar = SpeculativeBifurcationRadar()
    st = radar.observe_turn(
        spec_alpha=0.88,
        decode_tps=48.5,
        domain="crypto",
        f_holonomy=0.72,
        w_inv=1.0,
        w_sym=0.85,
        w_tri=0.14,
        on_ac=True,
        prompt_preview="11-node PBFT trap",
    )
    assert st["regime"] == "FLAT_CONFIDENT_TRAP"
    assert st["wilson_tensor"]["w_inv"] == 1.0
    assert st["wilson_tensor"]["w_sym"] == 0.85
    assert st["wilson_tensor"]["w_tri"] == 0.14
    assert abs(st["wilson_tensor"]["one_minus_alpha"] - 0.12) < 1e-4

    epi = CognitiveEpigenome(store_path=tmp_path / "epi.json")
    assert epi.evolution_epoch == 0
    ev = epi.observe_verified_turn_plasticity(
        domain="CRYPTO",
        verified_organs=["Organ113_CryptoPQCSystemsLab", "Organ102_FormalProofKernel"],
        claim_contradictions=0,
        w_joint=0.35,
    )
    assert ev["ok"] is True
    assert ev["evolved"] is True
    assert ev["cluster"] == "formal"
    assert 0.85 <= epi.cluster_expression["formal"] <= 1.15
    assert epi.evolution_epoch == 1


def test_wilson_loop_sleep_bundle_v2_and_v1_compat() -> None:
    o109 = Organ109GaugeHolonomyProbe()
    o109.evaluate_turn_wilson_tensor(
        spec_alpha=0.82,
        claim_contradictions=1,
        any_organ_verified=True,
        sheaf_energy=0.42,
        w_sym_override=0.90,
        domain="PHYSICS",
        prompt_preview="Cavity waist w0 trap",
        verified_answer="242.20 um",
        organ_source="Organ84_OpticsPhotonics",
    )

    class _MinEngine:
        pass

    eng = _MinEngine()
    b1 = o109.export_holonomy_sleep_bundle(eng)
    assert b1["schema"] == HOLONOMY_BUNDLE_SCHEMA
    assert b1["bundle_sha256"] == compute_holonomy_bundle_sha256(b1)
    assert b1["recommended_sleep_recipe"]["l39_slot1_damping"] == 0.25

    b2 = o109.export_wilson_loop_sleep_bundle_v2(eng)
    assert b2["schema"] == WILSON_LOOP_BUNDLE_SCHEMA_V2
    assert b2["proposal_only"] is True
    assert b2["human_approval_required"] is True
    assert len(b2["wilson_loop_defects"]) >= 1
    assert b2["bundle_sha256"] == compute_holonomy_bundle_sha256(b2)


def test_v96_1_regression_fixes_claim_audit_organ114_blackboard_and_prompt_budget() -> None:
    from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
    from symbioteos.core.organ114_structural_mech_thermal_lab import Organ114StructuralMechThermalLab
    from symbioteos.core.prose_claim_verifier import ProseClaimVerifier
    from symbioteos.core.turn_blackboard import TypedTurnBlackboard

    # 1. CORE_STATIC_SYSTEM_PROMPT stays strictly <= 800 estimated tokens
    est_tokens = len(CORE_STATIC_SYSTEM_PROMPT) / 4.0
    assert est_tokens <= 800.0, f"Prompt budget exceeded: {est_tokens}"
    assert "active GPU drafter" in CORE_STATIC_SYSTEM_PROMPT
    assert "local ProstT5/Foldseek" in CORE_STATIC_SYSTEM_PROMPT

    # 2. Chained subtraction `2(9) - 13 - 4 = 1` must NOT trigger false positive `13 - 4 = 1`
    aud = ProseClaimVerifier()
    clean_res = aud.audit_prose(
        "Minimum node count required: N = 13 (with f = 4, quorum Q = 9, worst-case honest overlap = 2(9) - 13 - 4 = 1)."
    )
    assert clean_res["contradiction_count"] == 0
    bad_res = aud.audit_prose("Direct check: 13 - 4 = 1.")
    assert bad_res["contradiction_count"] == 1

    # 3. Organ 114: 'Quantum' must NOT trigger NTU heat exchanger, and 'thermally efficient' MUST trigger Carnot + Z3 cytokine
    o114 = Organ114StructuralMechThermalLab()
    r114 = o114.execute(
        "Post-Quantum Telemetry audit plus radiator vendor claiming a 72% thermally efficient cyclic power engine "
        "operating between Th = 850 K and Tc = 275 K (Second Law of Thermodynamics), and plane stress "
        "(sx = 165 MPa, sy = -75 MPa, txy = 55 MPa, yield strength 280 MPa)."
    )
    assert r114["verifier_status"] == "EXACT_VERIFIED"
    assert "HX eps=" not in r114["exact_value"]
    assert "VM=233.0236 MPa" in r114["exact_value"]
    assert "SECOND_LAW_VIOLATED=True" in r114["exact_value"]
    assert r114["reflex_cytokine"] == "CARNOT_SECOND_LAW_VIOLATION"

    # 4. TurnBlackboard carries Organ 116 Foldseek protein titles onto follow-up 'smarter than base Qwen4' turns
    bb = TypedTurnBlackboard()
    bb.begin_turn(1)
    bb.ingest_organ_result(
        {
            "organ": "Organ116_StructuralProteomicsFoldLab",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": "Foldseek ONLINE_VERIFIED | db=swissprot | hits=590 | top=[AF-P19909-F1-model_v6['Immunoglobulin G-binding protein G'](id=96.4%,len=56,E=2.66e-06,bits=280.0)]",
            "result": {
                "action": "batch",
                "results": [
                    {
                        "action": "foldseek_search",
                        "database": "swissprot",
                        "hits": [
                            {
                                "target": "AF-P19909-F1-model_v6",
                                "title": "Immunoglobulin G-binding protein G",
                                "seq_identity": 0.964,
                                "evalue": 2.66e-6,
                            }
                        ],
                    }
                ],
            },
        },
        hop=0,
        turn_id=1,
    )
    bb.begin_turn(2)
    prov = bb.format_session_provenance(user_message="do you think you are smarter than the base QWEN4 model?")
    assert "Immunoglobulin G-binding protein G" in prov
    assert "Organ116_StructuralProteomicsFoldLab" in prov


def test_v96_polish_dual_z3_reflex_o116_control_o113_rank_and_o76_guard():
    """Verify all 4 v96.0 polish fixes: simultaneous Z3 reflexes, O116 control label, O113 rank, O76 prose guard."""
    from symbioteos.core.law35_mti_interruption import plan_polymath_hop0_council
    from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
    from symbioteos.core.organ103_bio_network import Organ103BioAutonomicNetwork
    from symbioteos.core.organ113_crypto_pqc_systems_lab import Organ113CryptoPQCSystemsLab
    from symbioteos.core.organ114_structural_mech_thermal_lab import Organ114StructuralMechThermalLab
    from symbioteos.core.organ116_structural_proteomics_fold_lab import Organ116StructuralProteomicsFoldLab
    from symbioteos.core.organ76_formal_code_physics import Organ76FormalCodePhysics

    # 1. Simultaneous Z3 reflexes across Hop-0 council (O114 Carnot + O113 PBFT both trigger Organ 102 via scoped keys)
    o103 = Organ103BioAutonomicNetwork()
    o102 = Organ102FormalProofKernel()
    o113 = Organ113CryptoPQCSystemsLab()
    o114 = Organ114StructuralMechThermalLab()

    r113 = o113.execute("Verify ML-KEM-1024 q = 3329 primality and a 15-node PBFT validator ring tolerating f = 5 Byzantine faults.")
    r114 = o114.execute("Audit a 76% thermally efficient cyclic power engine between Th = 1100 K and Tc = 300 K (Second Law of Thermodynamics).")
    assert r113["reflex_cytokine"] == "BFT_QUORUM_VIOLATION"
    assert r114["reflex_cytokine"] == "CARNOT_SECOND_LAW_VIOLATION"
    # Bonus: ML-KEM-1024 explicitly reports NIST-L5 and module rank k=4, n=256
    assert "ML-KEM-1024 NIST-L5 (k=4, n=256, dim=1024)" in r113["exact_value"]

    council_seen = {"Organ113_CryptoPQCSystemsLab", "Organ114_StructuralMechThermalLab"}
    reflex_keys: set[str] = set()
    dispatched: list[tuple[str, str]] = []

    def _dispatch(org_name: str, payload: str) -> dict:
        dispatched.append((org_name, payload))
        if org_name == "Organ102_FormalProofKernel":
            fres = o102.execute(json.loads(payload))
            return {
                "organ": org_name,
                "verifier_status": "EXACT_VERIFIED" if fres.get("ok") else "EXEC_FAIL",
                "exact_value": f"{fres.get('verdict')} | {fres.get('action')} | SHA:{str(fres.get('formal_proof_sha256') or '')[:16]}",
                "summary": str(fres),
            }
        return {"organ": org_name, "verifier_status": "EXEC_FAIL", "exact_value": "UNEXPECTED"}

    # Fire O114 Carnot reflex first (the exact order that used to block O113 PBFT!)
    arcs_114 = o103.execute_reflex_cascade(
        "Organ114_StructuralMechThermalLab",
        r114,
        _dispatch,
        already_executed=set(council_seen) | reflex_keys,
    )
    assert len(arcs_114) == 1
    assert arcs_114[0]["cytokine"] == "CARNOT_SECOND_LAW_VIOLATION"
    assert arcs_114[0]["action_tag"] == "carnot_second_law"
    assert arcs_114[0]["verifier_status"] == "EXACT_VERIFIED"
    reflex_keys.add(f"{arcs_114[0]['dst_organ']}::{arcs_114[0]['action_tag']}")

    # Now fire O113 PBFT reflex with scoped reflex_keys -> MUST ALSO fire Organ 102!
    arcs_113 = o103.execute_reflex_cascade(
        "Organ113_CryptoPQCSystemsLab",
        r113,
        _dispatch,
        already_executed=set(council_seen) | reflex_keys,
    )
    assert len(arcs_113) == 1
    assert arcs_113[0]["cytokine"] == "BFT_QUORUM_VIOLATION"
    assert arcs_113[0]["action_tag"] == "pbft_bft_quorum"
    assert arcs_113[0]["verifier_status"] == "EXACT_VERIFIED"
    reflex_keys.add(f"{arcs_113[0]['dst_organ']}::{arcs_113[0]['action_tag']}")

    # Re-firing duplicate CARNOT_SECOND_LAW_VIOLATION MUST be deduplicated cleanly
    arcs_dup = o103.execute_reflex_cascade(
        "Organ114_StructuralMechThermalLab",
        r114,
        _dispatch,
        already_executed=set(council_seen) | reflex_keys,
    )
    assert arcs_dup == []
    assert len(dispatched) == 2

    # 2. Organ 116 tags synthetic calibration backbones explicitly when no query PDB coordinates were supplied
    o116 = Organ116StructuralProteomicsFoldLab()
    g_ctrl = o116.execute({"action": "geometry_audit"})
    h_ctrl = o116.execute({"action": "holonomy_hinges"})
    p_ctrl = o116.execute({"action": "pocket_topology"})
    assert "SYNTHETIC_CONTROL_NO_QUERY_PDB" in g_ctrl["exact_value"]
    assert "[SYNTHETIC_CONTROL_NO_QUERY_PDB]" in h_ctrl["exact_value"]
    assert "[SYNTHETIC_CONTROL_NO_QUERY_PDB]" in p_ctrl["exact_value"]

    # 3. Organ 76 prose-colon guard + Hop-0 pre-dispatch precision on narrative research prompts
    open_problem = (
        "Here is an unsolved scientific problem connecting:\n"
        "1. Minimum irreversible dissipation at 300 K,\n"
        "2. Eigen error threshold L_max = ln(sigma)/mu and quasispecies proofreading,\n"
        "Propose one explicit conjecture defining every variable, units, and dimensional consistency."
    )
    council_open = [c["organ"] for c in plan_polymath_hop0_council(open_problem)]
    assert "Organ76_FormalCodePhysics" not in council_open
    assert "Organ107_LivingOrganismLab" in council_open

    # Concrete unit check still pre-dispatches Organ 76 cleanly
    council_unit = [c["organ"] for c in plan_polymath_hop0_council("Check dimensional consistency of 100 joule + 50 newton")]
    assert "Organ76_FormalCodePhysics" in council_unit

    # Even if called directly on raw prose with colons, Organ 76 skips cleanly instead of false DIM_VIOLATION
    o76 = Organ76FormalCodePhysics()
    r76_prose = o76.execute(open_problem)
    assert r76_prose["verifier_status"] == "NO_EXPRESSION_SKIPPED"
    assert "DIM_VIOLATION" not in r76_prose["exact_value"]
    r76_bad = o76.execute("Check Pint dimensional consistency of 100 joule + 50 newton")
    assert r76_bad["verifier_status"] == "EXEC_FAIL" and "DIM_VIOLATION" in r76_bad["exact_value"]


