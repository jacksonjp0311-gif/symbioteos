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
