"""SymbioteOS v85.0 Tests: Active Topological Immune Memory, Real Cognitive Epigenome & Kinetic Proofreading (0 MB GPU VRAM)."""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.cognitive_epigenome import CognitiveEpigenome, PROTECTED_GERMLINE_ORGANS
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ107_organism_systems_lab import Organ107LivingOrganismLab
from symbioteos.core.organ108_info_game_topology_lab import Organ108InfoGameTopologyLab
from symbioteos.core.organ_registry import OrganRegistry
from symbioteos.core.pegasus_agent_tools import PegasusAdaptiveGenomeStore
from symbioteos.core.topological_immune_memory import REAL_SUBSTRATE_DIMS, TopologicalImmuneMemory

REPO = Path(__file__).resolve().parent.parent


def test_topological_immune_antigen_precompensation_and_repertoire_diversity(tmp_path: Path):
    store = tmp_path / "topological_antibodies.json"
    imm = TopologicalImmuneMemory(store)
    o108 = Organ108InfoGameTopologyLab()

    rng = np.random.default_rng(85)
    v1 = rng.standard_normal(64).astype(np.float32)
    v1 /= np.linalg.norm(v1)

    # 1. Fire an antigen on elevated GPU-CPU / margin_QL residual
    pre1 = imm.pre_turn_sense_and_compensate(
        bus_vec_64d=v1,
        sheaf_res={"sheaf_energy": 0.85, "dominant_edge": "margin_QL", "edge_residuals": {"margin_QL": 0.58, "routing_QM": 0.49}},
        typed_h1={"pairwise_energies": {"GPU_CPU": 0.55, "GPU_NPU": 0.14, "CPU_NPU": 0.08}},
        prompt_preview="Verify cryogenic Paul trap cavity stability",
    )
    assert pre1["antigen"]["fired"] is True
    assert pre1["antigen"]["antigen_load"] > 0.5
    assert pre1["precompensation"]["active"] is False

    # 2. Record verified resolution (storing SHA-256 64D antibody)
    rec1 = imm.record_resolution(
        bus_vec_64d=v1,
        sheaf_res={"sheaf_energy": 0.85, "dominant_edge": "margin_QL", "edge_residuals": {"margin_QL": 0.58}},
        typed_h1={"pairwise_energies": {"GPU_CPU": 0.55, "GPU_NPU": 0.14, "CPU_NPU": 0.08}},
        resolved_weights=(0.24, 0.34, 0.42),
        rescuing_organs=["Organ102_FormalProofKernel", "Organ89_InverseDesignLab"],
        outcome_verified=True,
        domain="PHYSICS",
        prompt_preview="Verify cryogenic Paul trap cavity stability",
        organ108=o108,
    )
    assert rec1["stored"] is True
    assert len(rec1["antibody_sha16"]) == 16
    assert store.is_file()

    # 3. Nearby query triggers kernel parallel-transport pre-compensation BEFORE generation!
    v_near = v1 + 0.08 * rng.standard_normal(64).astype(np.float32)
    v_near /= np.linalg.norm(v_near)
    pre2 = imm.pre_turn_sense_and_compensate(
        bus_vec_64d=v_near,
        sheaf_res={"sheaf_energy": 0.15, "edge_residuals": {"margin_QL": 0.12}},
        base_weights=(0.34, 0.33, 0.33),
        prompt_preview="Another cryogenic quadrupole trap audit",
    )
    assert pre2["precompensation"]["active"] is True
    assert pre2["precompensation"]["matched_antibodies"] >= 1
    assert "Organ102_FormalProofKernel" in pre2["prearmed_organs"]
    # NPU weight shifted upward toward 0.42 while clamped strictly within [-0.12, +0.12]
    dw = pre2["precompensation"]["weight_delta"]
    assert all(-0.12 <= float(x) <= 0.12 for x in dw)
    assert dw[2] > 0.0

    # 4. Store 4 orthogonal antibodies to check real Vietoris-Rips Betti diversity
    for k in range(4):
        vk = np.zeros(64, dtype=np.float32)
        vk[k * 8:(k + 1) * 8] = 1.0
        imm.record_resolution(
            bus_vec_64d=vk,
            sheaf_res={"sheaf_energy": 0.72, "dominant_edge": "routing_QM", "edge_residuals": {"routing_QM": 0.51}},
            resolved_weights=(0.30, 0.35, 0.35),
            rescuing_organs=["Organ16_PythonExec"],
            outcome_verified=True,
            organ108=o108,
        )
    div = imm.compute_repertoire_diversity(organ108=o108)
    assert div["antibody_count"] == 5
    assert div["beta_0"] >= 4
    assert div["repertoire_diversity"] > 0.5

    # Reload from disk preserves state cleanly
    imm2 = TopologicalImmuneMemory(store)
    assert len(imm2.antibodies) == 5
    assert imm2.snapshot()["substrate_dims"] == REAL_SUBSTRATE_DIMS


def test_self_design_kinetic_proofreading_catches_real_hallucinations():
    imm = TopologicalImmuneMemory()
    bad_prose = (
        "Let d_G = 8192 (Qwen4 hidden), d_C = 768 (Mamba-370M), d_N = 2048 (NPU embedding).\n"
        "The Full Genomic Sequence (180nt):\n"
        "AAG GUC AAC CCA GUC AAC UUG GUC AAC GUC AAA CUU GAU CUU AAA CUU GAU CUU AAA\n"
        "CGU GCA GCA CGU GCA CCA UUG GCA GCA UAU CUU GAU CUU UAU CUU GAU CUU UAU\n"
        "UAC CAA GCA UAC CAA CGU UAC CAA GCA AAA GAU CUU UAU AAA GAU CUU UAU AAA\n"
        "GAA UAC GCA GAA UAC GCA GAA UAC GCA UAU GAU CUU AAA UAU GAU CUU AAA UAU\n"
        "AGC CCG UCC GGG AGC CCG UCC GGG AGC CUU AAA GAU CUU CUU AAA GAU CUU CUU\n"
        "UGG UGG UGG CAA UGG UGG UGG CAA UGG GAU CUU AAA CUU GAU CUU AAA CUU GAU\n"
        "When folded through Organ 106's ViennaRNA engine, it predicts PK1."
    )
    audit = imm.kinetic_proofread_self_design(bad_prose, executed_organs=[])
    assert audit["ok"] is False
    kinds = {f["kind"] for f in audit["findings"]}
    assert "SUBSTRATE_DIM_DRIFT" in kinds
    assert "SEQUENCE_LENGTH_MISMATCH" in kinds
    assert "ENGINE_MISATTRIBUTION" in kinds
    assert "[Kinetic Proofreading Audit]" in audit["footnote"]

    clean_prose = "Qwen4 Slot-1 is 2048-d, Mamba-370M L46 is 1024-d, and XDNA 2 NPU BGE is 384-d."
    ok_audit = imm.kinetic_proofread_self_design(clean_prose, executed_organs=["Organ106_GenomicsRNALab"])
    assert ok_audit["ok"] is True
    assert ok_audit["findings_count"] == 0


def test_cognitive_epigenome_germline_locks_eigen_z3_evolution_and_plasmid(tmp_path: Path):
    reg = OrganRegistry()
    reg.boot()
    epi = CognitiveEpigenome(tmp_path / "epigenome.json")
    o102 = Organ102FormalProofKernel()
    o107 = Organ107LivingOrganismLab()
    gstore = PegasusAdaptiveGenomeStore(tmp_path / "genome_releases.json")
    gstore.ensure_baseline({"epigenome_clusters": dict(epi.cluster_expression)})

    # 1. Protected germline organs CANNOT be methylated below 0.85
    for prot in PROTECTED_GERMLINE_ORGANS:
        res_m = epi.modulate(organ=prot, expression=0.10)
        assert res_m["ok"] is True
        assert res_m["expression"] == 0.85
        assert res_m["germline_protected"] is True

    # 2. Preset modulation updates cluster marks & Organ 103 effective gains
    pres = epi.modulate(preset="genomics_bio_research")
    assert pres["ok"] is True
    gains = epi.compute_effective_organ_gains(registry=reg, base_gains={"Organ106_GenomicsRNALab": 1.0}, prearm_boosts={"Organ106_GenomicsRNALab": 0.15})
    assert gains["Organ106_GenomicsRNALab"] > 1.50
    assert gains["Organ102_FormalProofKernel"] >= 0.85

    # 3. Eigen + Z3 bounded somatic hypermutation commits cleanly to PegasusAdaptiveGenomeStore
    prop = epi.propose_bounded_somatic_mutation(
        target_cluster="math",
        delta=0.10,
        organ102=o102,
        organ107=o107,
        genome_store=gstore,
        apply=True,
    )
    assert prop["ok"] is True
    assert prop["committed"] is True
    assert prop["eigen_gate"]["eigen_safe"] is True
    assert prop["z3_gate"]["ok"] is True
    assert prop["z3_gate"]["verdict"] == "PROVEN_UNSAT"
    assert prop["evolution_epoch"] == 1

    # 4. Horizontal Gene Transfer plasmid export allowed for read_only, blocked for stateful GPU organs
    pl_ok = epi.export_plasmid("Organ106_GenomicsRNALab", registry=reg)
    assert pl_ok["ok"] is True
    assert pl_ok["plasmid"]["schema"] == "symbioteos.plasmid.v1"
    assert len(pl_ok["plasmid"]["plasmid_sha256"]) == 64

    pl_blocked = epi.export_plasmid("Organ69_Imagine", registry=reg)
    assert pl_blocked["ok"] is False

    # 5. Zero AI dashes in new v85.0 modules
    for fp in (
        REPO / "symbioteos" / "core" / "topological_immune_memory.py",
        REPO / "symbioteos" / "core" / "cognitive_epigenome.py",
    ):
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt
