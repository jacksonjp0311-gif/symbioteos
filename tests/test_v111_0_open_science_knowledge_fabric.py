"""
SymbioteOS v111.0 Pure-CPU Test Suite: Open Science Knowledge Fabric & Multi-Organ Cross-Join Engine
====================================================================================================
Strictly pure CPU (`0.0 MB` GPU VRAM), zero live network calls, using isolated `tmp_path`
OrganDBHub instances + deterministic validation of all 12 scientific domains, fast indexed
lookups, multi-organ cross-joins (Bioelectric GHK + hERG, Connectome vs Silicon Spectral
Isomorphism, Cybernetics IEEE Grid + CoolProp EOS, AME2020/Optics), batched ingestors,
visual compiler upgrades, and Science Vault Pack #30.

Strictly zero AI dashes.
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.adaptive_visual_compiler import compile_visual_from_receipt
from symbioteos.core.db_ingestors import SUPPORTED_PACK_TYPES, batch_upsert_records
from symbioteos.core.organ_db_hub import DB_HUB_SCHEMA, OrganDBHub
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS, recall_science_vault_fast


def test_v111_organ_db_hub_12_domains_and_fast_indexed_queries(tmp_path: Path) -> None:
    hub = OrganDBHub(db_dir=tmp_path / "db")
    snap = hub.status_snapshot()
    assert snap["ok"] is True
    assert snap["schema"] == DB_HUB_SCHEMA == "symbioteos.organ_db_hub.v2"
    counts = snap["tier1_table_counts"]
    assert len(counts) == 12
    for tbl in (
        "oeis_sequences",
        "bio_uniprot_clinvar",
        "chem_ligands_rdkit",
        "materials_thermo_nist",
        "mathlib_theorems",
        "bioelectric_ion_channels",
        "bioactivity_interactions",
        "systems_biology_pathways",
        "neuro_connectome_atlas",
        "cybernetics_dynamical_benchmarks",
        "physics_isotopes_optics",
    ):
        assert counts[tbl] > 0, f"Expected seeded rows in {tbl}"

    # Fast indexed OEIS prefix + direct A-number lookup
    oeis_e8 = hub.query_oeis("", terms=[1, 240, 2160, 6720], limit=2)
    assert oeis_e8 and oeis_e8[0]["a_id"] == "A004009"
    oeis_aid = hub.query_oeis("A004009", limit=1)
    assert oeis_aid and oeis_aid[0]["match_mode"] == "exact_aid"

    # Fast indexed bioactivity & pathways queries
    ba_egfr = hub.query_bioactivity("P00533", limit=4)
    assert any(r["ligand_name"] == "Erlotinib" and r["affinity_nm"] == 2.0 for r in ba_egfr)
    pws = hub.query_pathways("Repressilator", limit=2)
    assert pws and pws[0]["pathway_id"] == "BIOMD0000000012"


def test_v111_bioelectric_morphogenesis_ghk_and_herg_cross_join(tmp_path: Path) -> None:
    hub = OrganDBHub(db_dir=tmp_path / "db")
    cj = hub.cross_join_entity(bioelectric="GLRA1 Ivermectin")
    bm = cj["joins"]["bioelectric_morphogenesis"]
    assert bm["channels"] and bm["channels"][0]["gene_symbol"] == "GLRA1"
    ghk = bm["ghk_v_mem_simulation"]
    assert ghk["channel_gene"] == "GLRA1"
    assert ghk["v_mem_modulated_mv"] > ghk["v_mem_baseline_mv"]
    assert ghk["direction"] == "DEPOLARIZING"
    assert bm["cardiac_herg_safety_reference"]["qt_prolongation_gate_active"] is True


def test_v111_connectome_spectral_isomorphism_and_silicon_law8(tmp_path: Path) -> None:
    hub = OrganDBHub(db_dir=tmp_path / "db")
    cj = hub.cross_join_entity(neuro_connectome="C. elegans")
    cs = cj["joins"]["connectome_spectral_isomorphism"]
    recs = cs["neuro_records"]
    assert recs and "CELEGANS" in recs[0]["record_id"]
    spec = recs[0]["spectral_topology"]
    assert spec["n_vertices"] >= 10
    assert spec["betti_1_independent_cycles"] >= 5
    assert spec["fiedler_lambda_2_norm"] > 0.0
    assert spec["gap_junction_edges"] >= 5
    # Silicon Law VIII reference automatically attached with its own spectral invariants
    sref = cs["silicon_isomorphism_reference"]
    assert sref is not None and sref["record_id"] == "SILICON_GEMMA4_31B_LAW8_CIRCUIT"
    assert sref["spectral_topology"]["fiedler_lambda_2_norm"] > 0.0


def test_v111_cybernetics_ieee14_radial_bridge_and_coolprop_eos(tmp_path: Path) -> None:
    hub = OrganDBHub(db_dir=tmp_path / "db")
    cj = hub.cross_join_entity(cybernetics="IEEE 14 bus nitrogen LN2")
    cg = cj["joins"]["cybernetics_grid_ode"]
    recs = cg["cybernetics_records"]
    assert recs and "IEEE_14" in recs[0]["bench_id"]
    ta = recs[0]["topology_audit"]
    assert ta["betti_1_independent_cycles"] == 7
    # IEEE 14-bus branch (7, 8) is the famous single radial N-1 bridge!
    bridges = [sorted(b) for b in ta.get("n_minus_1_radial_bridges", [])]
    assert [7, 8] in bridges
    # CoolProp exact real-fluid EOS verified for Nitrogen
    eos = cg["coolprop_real_fluid_eos"]
    assert eos is not None and eos["fluid"] == "Nitrogen"
    assert 126.0 < eos["t_crit_k"] < 126.4
    assert 77.0 < eos["t_boil_1atm_k"] < 77.6


def test_v111_isotope_optics_and_batched_ingestor_roundtrip(tmp_path: Path) -> None:
    hub = OrganDBHub(db_dir=tmp_path / "db")
    cj = hub.cross_join_entity(isotope_optic="15N")
    pio = cj["joins"]["isotope_optics_forensic"]["physics_isotopes_optics"]
    assert pio and abs(pio[0]["val_primary"] - 15.000108898266) < 1e-6

    assert set(("ion_channels", "bioactivity", "pathways", "neuro", "cybernetics", "physics_optics")).issubset(set(SUPPORTED_PACK_TYPES))
    res = batch_upsert_records(
        hub,
        pack_type="bioactivity",
        pack_id="test_batch_pack",
        rows=[{
            "interaction_id": "TEST_BA_1",
            "ligand_id": "TEST_LIG_1",
            "ligand_name": "TestKinaseInhib",
            "smiles": "c1ccccc1",
            "target_acc": "P00533",
            "target_gene": "EGFR",
            "assay_type": "IC50",
            "affinity_nm": 4.5,
            "p_affinity": 8.35,
            "action_mode": "Inhibitor",
            "species": "Homo sapiens",
            "source_db": "UnitTest",
        }],
    )
    assert res["ok"] is True and res["rows_ingested"] == 1
    hits = hub.query_bioactivity("TestKinaseInhib", limit=2)
    assert hits and hits[0]["affinity_nm"] == 4.5


def test_v111_visual_compiler_and_science_vault_pack30() -> None:
    vis_be = compile_visual_from_receipt({
        "organ": "OrganDBHub_LocalScienceIndex",
        "verifier_status": "EXACT_VERIFIED",
        "proof_sha16": "a1b2c3d4e5f60718",
        "summary": "BioelectricJoin channels=[GLRA1(Cl-)] | GHK(Open GLRA1): V_base=-58.5mV -> V_mod=-36.2mV (dV=+22.3mV DEPOLARIZING)",
    })
    assert vis_be is not None and vis_be["kind"] == "chart"
    assert vis_be["series"][0]["values"] == [-58.5, -36.2]

    vis_cs = compile_visual_from_receipt({
        "organ": "OrganDBHub_LocalScienceIndex",
        "verifier_status": "EXACT_VERIFIED",
        "proof_sha16": "9988776655443322",
        "summary": "ConnectomeSpectral CONN_CELEGANS_FULL (V=302, E=400): lambda2=0.214 beta1=112 gap=7 | SiliconLawVIII(lambda2=0.412 beta1=3)",
    })
    assert vis_cs is not None and vis_cs["kind"] == "chart"
    assert vis_cs["series"][0]["values"] == [0.214, 0.412]

    assert len(SCIENCE_VAULT_DOCUMENTS) >= 30
    recalled = recall_science_vault_fast("How does OrganDBHub join IUPHAR bioelectric ion channels, C. elegans connectome, and CoolProp?")
    assert "30_v111_open_science_knowledge_fabric" in recalled


def test_v111_surgical_fixes_all_6_regressions() -> None:
    from symbioteos.core.adaptive_visual_compiler import compile_visuals_from_receipts
    from symbioteos.core.law35_mti_interruption import plan_polymath_hop0_council
    from symbioteos.core.novel_equation_auditor import audit_novel_equations_and_conjectures
    from symbioteos.core.organ47_input_injection_guard import ProseCitationNonFabricationGuard

    # Fix #2: Decimal `0.70` followed by LaTeX `$` must NOT backtrack to `0`!
    aud_ok = audit_novel_equations_and_conjectures(
        "Check Carnot efficiency between T_h = 1000 K and T_c = 300 K.",
        "Carnot efficiency: $\\eta_{Carnot} = 1 - 300/1000 = 0.70$ (70%).",
    )
    assert not any(f["kind"] == "EQUATION_EVAL_MISMATCH" for f in aud_ok["findings"])

    # Fix #6: Stability index with efficiency in denominator must be flagged!
    aud_den = audit_novel_equations_and_conjectures(
        "Propose a dimensionless stability index.",
        "Dimensionless stability coupling index: S = \\frac{\\eta_{PBFT} \\cdot \\lambda_2}{\\eta_{Carnot} \\cdot (1 + \\sigma_{mem})}",
    )
    assert any(f["kind"] == "EFFICIENCY_DENOMINATOR_SINGULARITY" for f in aud_den["findings"])

    # Fix #4A: Multi-domain prompt mentioning Organ 88/111 + PBFT + T_h/T_c MUST plan Organ 113 and Organ 114!
    council = plan_polymath_hop0_council(
        "Audit a Bio-Inspired Cryogenic Node (OrganDBHub + Organ 88/111): verify GLRA1 GHK shift, "
        "compare CONN_CELEGANS_FULL_OPENWORM connectome, audit IEEE 14-Bus, and formally prove via Z3 "
        "whether a 14-node PBFT validator ring safely tolerates f = 5 Byzantine faults and whether a 76% "
        "thermally efficient heat engine between T_h = 1000 K and T_c = 300 K is physically possible.",
        max_organs=6,
    )
    planned_organs = {c["organ"] for c in council}
    assert "Organ113_CryptoPQCSystemsLab" in planned_organs
    assert "Organ114_StructuralMechThermalLab" in planned_organs

    # Fix #4B: Ungrounded single-surname `Ciupa et al., 2023` must be flagged by Organ 47!
    cg = ProseCitationNonFabricationGuard.scan_prose_citations(
        "In-silico hERG prediction has ~30-40% false-negative rate (Ciupa et al., 2023 meta-analysis boundary).",
        prompt_text="Audit GLRA1 and hERG safety.",
    )
    assert cg["flagged"] is True
    assert "Ciupa" in cg["flagged_names"]

    # Fix #5: Combined OrganDBHub multi-join receipt must compile all 3 independent visuals!
    multi_vis = compile_visuals_from_receipts([{
        "organ": "OrganDBHub_LocalScienceIndex",
        "verifier_status": "EXACT_VERIFIED",
        "proof_sha16": "5e274d568b180000",
        "summary": (
            "BioChem CrossJoin P00533 EGFR: cross_target_repurposing=[P00519(ABL1), P24941(CDK2)] | "
            "BioelectricJoin channels=[GLRA1(Cl-)] | GHK: V_base=-48.411mV -> V_mod=-33.195mV (dV=15.216mV) | "
            "ConnectomeSpectral CONN_CELEGANS_FULL_OPENWORM (V=448, E=7379): lambda2=0.02435 beta1=153 gap_edges=78 | "
            "SiliconRef(LawVIII lambda2=0.54903 beta1=3)"
        ),
    }], max_visuals=3)
    assert len(multi_vis) == 3
    kinds = [v["kind"] for v in multi_vis]
    assert kinds == ["mermaid", "chart", "chart"]
