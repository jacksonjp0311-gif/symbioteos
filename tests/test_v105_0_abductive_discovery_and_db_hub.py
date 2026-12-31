"""
SymbioteOS v105.0 Pure-CPU Verification Suite (0.0 MB Extra GPU VRAM):
  - Pillar A: Growing Local Scientific Database Hub (`OrganDBHub` + Tier-2 `db_ingestors`)
  - Pillar B: Cohomological Hodge H^1 + IPR Router (Fixes H1 unit mix & H2 hollow-cycle false alarm)
  - Pillar C: Residual-Driven Abduction + 3-Gate Anti-Epicycle (`MDL`, `hypothesis` OOD, `X1..Xn` Ledger)
  - Pillar D: Organ 117 Correlated P_miss(K, rho), Cross-Frontier s*_cross, GL_diag Jitter & Z3 Theorems
  - Pillar E: Zero-Bloat APIs (`/api/agents/dbhub/*`, `/api/agents/abduction/*`), Organ 118 wiring & Vault #24
"""
from __future__ import annotations

import gzip
import json
import os
from pathlib import Path
from typing import Any

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos import __version__
from symbioteos.core.abduction_falsification_engine import (
    AbductionFalsificationEngine,
    EPISTEMIC_SURVIVED,
    build_residual_profile,
)
from symbioteos.core.artifact_trace_service import ArtifactService
from symbioteos.core.db_ingestors import ingest_local_dataset
from symbioteos.core.knowledge_compiler import VerifiedKnowledgeCompiler
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ103_bio_network import Organ103BioAutonomicNetwork
from symbioteos.core.organ108_info_game_topology_lab import Organ108InfoGameTopologyLab
from symbioteos.core.organ117_phase_gauge_lattice_lab import (
    Organ117PhaseGaugeLatticeLab,
    solve_correlated_reliability_duality,
    solve_cross_frontier_gain_selector,
    solve_gl_diag_jitter_audit,
)
from symbioteos.core.organ78_falsification_isomorphism import Organ78FalsificationIsomorphism
from symbioteos.core.organ_db_hub import OrganDBHub
from symbioteos.core.recursive_agent_engine import Organ118RecursiveAgentOrchestrator
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS
from symbioteos.recursive_agent_routes import handle_agents_get, handle_agents_post


def _build_triangulated_annulus() -> tuple[int, list[list[int]], list[list[int]], list[float], list[float]]:
    """Build 12-vertex, 24-edge, 12-triangle annulus ribbon (Betti_1 = 1, B1@B2 = 0)."""
    edges: list[list[int]] = []
    tris: list[list[int]] = []
    flow_global: list[float] = []
    for i in range(6):
        ni = (i + 1) % 6
        edges.append([i, ni]); flow_global.append(1.0)
        edges.append([6 + i, 6 + ni]); flow_global.append(1.0)
        edges.append([i, 6 + i]); flow_global.append(0.0)
        edges.append([i, 6 + ni]); flow_global.append(1.0)
        tris.append([i, ni, 6 + ni])
        tris.append([i, 6 + ni, 6 + i])
    flow_local = [0.0] * len(edges)
    flow_local[0] = 3.0
    return 12, edges, tris, flow_local, flow_global


def test_v105_0_version_and_vault_pack24() -> None:
    assert int(__version__.split(".")[0]) >= 105
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 24
    assert any("24_v105_abductive_discovery" in d["path"] for d in SCIENCE_VAULT_DOCUMENTS)


def test_v105_0_organ_db_hub_tier1_and_cross_join(tmp_path: Path) -> None:
    hub = OrganDBHub(db_dir=tmp_path / "dbs", quota_gb=5.0)
    snap = hub.status_snapshot()
    assert snap["ok"] is True
    assert snap["gpu_vram_mb"] == 0.0
    assert snap["tier1_table_counts"]["oeis_sequences"] >= 20
    assert snap["tier1_table_counts"]["bio_uniprot_clinvar"] >= 8
    assert snap["tier1_table_counts"]["chem_ligands_rdkit"] >= 12
    assert snap["tier1_table_counts"]["materials_thermo_nist"] >= 10
    assert snap["tier1_table_counts"]["mathlib_theorems"] >= 10

    # Exact OEIS prefix match (Catalan A000108 & E8 theta A004009)
    cat = hub.query_oeis("", terms=[1, 1, 2, 5, 14, 42])
    assert any(r["a_id"] == "A000108" for r in cat)
    e8 = hub.query_oeis("", terms=[1, 240, 2160, 6720])
    assert any(r["a_id"] == "A004009" for r in e8)

    # Bio-Chem cross-join on EGFR (P00533 -> Erlotinib/Gefitinib/Roscovitine + cross-target P24941)
    cj_bio = hub.cross_join_entity(accession="P00533")
    assert cj_bio["ok"] is True
    b2c = cj_bio["joins"]["bio_to_chem"]
    assert len(b2c["protein_anchors"]) >= 1
    assert len(b2c["linked_ligands"]) >= 2
    assert "P24941" in b2c["cross_target_repurposing_accessions"]

    # Chem-Bio RDKit Morgan Tanimoto similarity join (Erlotinib SMILES)
    cj_chem = hub.cross_join_entity(smiles="COCCOc1cc2ncnc(Nc3cccc(C#C)c3)c2cc1OCCOC")
    neighbors = cj_chem["joins"]["chem_to_bio"]["tanimoto_neighbors"]
    assert neighbors[0]["ligand_id"] == "CHEMBL553"
    assert neighbors[0]["tanimoto"] == 1.0

    # Materials SuperCon outlier join (YBCO > 40K BCS limit)
    cj_mat = hub.cross_join_entity(material="YBCO")
    assert len(cj_mat["joins"]["materials_thermo"]["empirical_outliers"]) >= 1


def test_v105_0_tier2_growing_db_ingestors_and_quota(tmp_path: Path) -> None:
    hub = OrganDBHub(db_dir=tmp_path / "dbs", quota_gb=5.0)

    # 1. OEIS stripped.gz + names.gz dry-run + real ingest
    stripped = tmp_path / "stripped.gz"
    names = tmp_path / "names.gz"
    with gzip.open(stripped, "wt", encoding="utf-8") as fh:
        fh.write("# OEIS test\nA999001 ,1,3,7,15,31,63,127,\nA999002 ,2,6,12,20,30,42,\n")
    with gzip.open(names, "wt", encoding="utf-8") as fh:
        fh.write("A999001 Mersenne test numbers 2^n - 1\nA999002 Oblong test numbers n*(n+1)\n")

    dry = ingest_local_dataset(hub, source_path=stripped, pack_type="oeis", names_path=names, dry_run=True)
    assert dry["ok"] is True and dry["dry_run"] is True and len(dry["sample_rows"]) == 2
    live = ingest_local_dataset(hub, source_path=stripped, pack_type="oeis", names_path=names, dry_run=False)
    assert live["ok"] is True and live["rows_ingested"] == 2
    hits = hub.query_oeis("", terms=[1, 3, 7, 15, 31])
    assert any(h["a_id"] == "A999001" and "Mersenne" in h["name"] for h in hits)

    # 2. Custom JSONL pack ingestion
    cpath = tmp_path / "custom_notes.jsonl"
    cpath.write_text(
        json.dumps({"id": "rec_1", "domain": "photonics", "title": "Cryo Silicon Ring Q", "body": "Measured Q=1.2e6 at 4K"}) + "\n",
        encoding="utf-8",
    )
    cres = ingest_local_dataset(hub, source_path=cpath, pack_type="custom", pack_id="lab_photonics", dry_run=False)
    assert cres["ok"] is True and cres["rows_ingested"] == 1
    qres = hub.query("Silicon Ring", domain="custom")
    assert len(qres["results"]["custom"]) == 1

    # 3. Chem SMILES file ingestion
    smi_path = tmp_path / "custom_ligands.smi"
    smi_path.write_text("CCO Ethanol_Test\n", encoding="utf-8")
    sres = ingest_local_dataset(hub, source_path=smi_path, pack_type="chem", pack_id="mini_smi", dry_run=False)
    assert sres["ok"] is True and sres["rows_ingested"] == 1


def test_v105_0_cohomological_hodge_h1_ipr_router_fixes_cracks_h1_h2() -> None:
    o108 = Organ108InfoGameTopologyLab()

    # Fix H1: Reject raw mixed units fail-closed
    bad_unit = o108.compute_cohomological_abduction_diagnosis(
        n_vertices=4,
        edges=[[0, 1], [1, 2], [2, 3], [3, 0]],
        triangles=[],
        edge_flow=[1.0, 2.0, 3.0, 4.0],
        edge_unit="kcal_mol_plus_tm_score",
    )
    assert bad_unit["ok"] is False
    assert bad_unit["route"] == "UNIT_INCOMMENSURABLE"

    # Fix H2a: Hollow 6-cycle + single-edge local bug (+3.0) MUST NOT fire global H^1 paradigm alarm!
    hollow = o108.compute_cohomological_abduction_diagnosis(
        n_vertices=6,
        edges=[[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 0]],
        triangles=[],
        edge_flow=[3.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        edge_unit="log_odds_nats",
    )
    assert hollow["ok"] is True
    assert hollow["triangulated"] is False
    assert hollow["ipr"] == 1.0
    assert hollow["route"] == "LOCAL_EDGE_ANOMALY_HOLLOW"

    # Fix H2b: Triangulated annulus ribbon cleanly separates local curl bug vs true global H^1 holonomy!
    nv, edges, tris, f_local, f_global = _build_triangulated_annulus()
    diag_local = o108.compute_cohomological_abduction_diagnosis(
        n_vertices=nv, edges=edges, triangles=tris, edge_flow=f_local, edge_unit="log_odds_nats"
    )
    assert diag_local["ok"] is True
    assert diag_local["triangulated"] is True
    assert diag_local["chain_exactness_err"] < 1e-12
    assert diag_local["curl_to_harm_ratio"] > 2.0
    assert diag_local["route"] == "LOCAL_CURL_BUG"

    diag_global = o108.compute_cohomological_abduction_diagnosis(
        n_vertices=nv, edges=edges, triangles=tris, edge_flow=f_global, edge_unit="log_odds_nats"
    )
    assert diag_global["ok"] is True
    assert diag_global["triangulated"] is True
    assert diag_global["norm_curl"] < 1e-9
    assert diag_global["norm_harm"] > 1.5
    assert diag_global["ipr"] < 0.20
    assert diag_global["route"] == "GLOBAL_H1_PARADIGM_OBSTRUCTION"


def test_v105_0_abduction_3gate_anti_epicycle_and_x_ledger_compiler_lock(tmp_path: Path) -> None:
    o78 = Organ78FalsificationIsomorphism(store_path=tmp_path / "x_ledger.jsonl")
    abd = AbductionFalsificationEngine(
        organ78=o78,
        store_path=tmp_path / "abduction_state.json",
    )
    prof = build_residual_profile(
        domain="PHASE_MEMORY",
        residuals=[
            {"regime_id": "c_0.0", "expected": 2.0, "observed": 2.0},
            {"regime_id": "c_0.6", "expected": 0.81, "observed": 1.63},
            {"regime_id": "c_0.8", "expected": 0.42, "observed": 2.06},
            {"regime_id": "c_0.9", "expected": 0.21, "observed": 2.10},
        ],
    )
    assert prof["distinct_regimes"] == 4

    # Gate 1: Epicycle with 4 free params for 4 regimes is KILLED and recorded as X_n
    r_epi = abd.evaluate_abduction_candidate(
        domain="PHASE_MEMORY",
        hypothesis="4-parameter Ptolemaic polynomial fit for carrier leakage",
        formula="a + b*c + d*c^2 + e*c^3",
        free_params=4,
        residual_profile=prof,
    )
    assert r_epi["ok"] is False
    assert r_epi["status"] == "KILLED_GATE_1_EPICYCLE"
    assert r_epi["x_ledger_entry"]["x_id"].startswith("X")
    assert o78.verify_chain() is True

    # Gate 0: Re-proposing exact dead end is pruned in < 5 ms via X-Ledger
    r_dup = abd.evaluate_abduction_candidate(
        domain="PHASE_MEMORY",
        hypothesis="4-parameter Ptolemaic polynomial fit for carrier leakage",
        formula="a + b*c + d*c^2 + e*c^3",
        free_params=1,
        residual_profile=prof,
    )
    assert r_dup["ok"] is False
    assert r_dup["status"] == "PRUNED_BY_X_LEDGER"

    # Gate 2: Flawed low-param law killed by `hypothesis` shrinking OOD counterexample
    r_bad = abd.evaluate_abduction_candidate(
        domain="PHASE_MEMORY",
        hypothesis="Linear carrier correction eta * (1 + c)",
        formula="eta * (1 + c)",
        free_params=1,
        residual_profile=prof,
        fuzz_ranges={"eta": (0.2, 0.8), "c": (0.5, 0.85)},
        oracle_fn=lambda p: p["eta"] / (1.0 - p["c"]),
    )
    assert r_bad["ok"] is False
    assert r_bad["status"] == "KILLED_GATE_2_OOD_FALSIFIED"
    assert r_bad["fuzz_result"]["counterexample"] is not None

    # Valid parsimonious law `eta / (1 - c)` survives Gates 1-3 -> OOD_SURVIVED_HYPOTHESIS
    r_good = abd.evaluate_abduction_candidate(
        domain="PHASE_MEMORY",
        hypothesis="Exact carrier leakage denominator eta / (1 - c)",
        formula="eta / (1 - c)",
        free_params=1,
        residual_profile=prof,
        ood_cases=[
            {"name": "c_0.5", "inputs": {"eta": 0.4704, "c": 0.5}, "expected": 0.9408},
            {"name": "c_0.75", "inputs": {"eta": 0.4704, "c": 0.75}, "expected": 1.8816},
        ],
        fuzz_ranges={"eta": (0.1, 0.9), "c": (0.0, 0.85)},
        oracle_fn=lambda p: p["eta"] / (1.0 - p["c"]),
    )
    assert r_good["ok"] is True
    assert r_good["epistemic_tag"] == EPISTEMIC_SURVIVED

    # VerifiedKnowledgeCompiler refuses to compile a walkthrough whose goal is in Organ 78 X-Ledger
    kc = VerifiedKnowledgeCompiler(vault_path=tmp_path / "vault.json")
    blocked_walk = {
        "artifact_id": "art_walk_blocked",
        "title": "Blocked Walk",
        "sha16": "abcdef1234567890",
        "content": {
            "critic_ok": True,
            "verified_receipts": 1,
            "goal": "4-parameter Ptolemaic polynomial fit for carrier leakage",
            "final_preview": "Verified something",
        },
    }
    kres = kc.compile_from_walkthrough(walkthrough_artifact=blocked_walk, organ78=o78)
    assert kres["ok"] is False
    assert kres["verdict"] == "REJECTED_X_LEDGER_FALSIFIED"


def test_v105_0_organ117_theorems_and_z3_reflexes() -> None:
    # 1. Correlated reliability wall on phase_q2 (rho=0.50 -> ~14.3M x worse than P^4)
    c_res = solve_correlated_reliability_duality(p_miss_1=4.90e-4, k_heads=4, rho=0.50, preset_label="phase_q2")
    assert c_res["degradation_vs_naive_x"] > 10_000_000.0
    assert c_res["rho_sweep"]["rho_0.90"]["degradation_vs_naive_x"] > 1_000_000_000.0

    # 2. Cross-frontier s*_cross crossover (3-regime C^1 REM exact analytical Delta_F)
    cf_hi = solve_cross_frontier_gain_selector(alpha=0.6803, sigma0=3.5, s_star=24.0, n_eff=16384)
    cf_lo = solve_cross_frontier_gain_selector(alpha=0.6803, sigma0=3.5, s_star=10.0, n_eff=16384)
    assert 15.0 < cf_hi["s_star_cross_nats"] < 17.5
    assert cf_hi["recommended_regime"] == "mean_matched_plus_delta_b"
    assert cf_lo["recommended_regime"] == "variance_matched_cooling"

    # 3. GL_diag jitter robustness
    gl_res = solve_gl_diag_jitter_audit(rho_0=3.0, jitter_sigma=0.20, carrier_c=0.60)
    assert gl_res["verdict"] == "STATIC_GL_DIAG_ROCK_SOLID"
    assert gl_res["carrier_centering_noise_cut_x"] == 2.5

    # 4. Z3 formal proof presets in Organ 102
    o102 = Organ102FormalProofKernel()
    p1 = o102.prove_physics_domain("cross_frontier_gain_crossover_law")
    p2 = o102.prove_physics_domain("correlated_voting_floor_bound")
    assert p1["verdict"] == "PROVEN_UNSAT"
    assert p2["verdict"] == "PROVEN_UNSAT"

    # 5. Organ 117 -> Organ 103 automatic cytokine -> Z3 reflex planning
    o117 = Organ117PhaseGaugeLatticeLab()
    o103 = Organ103BioAutonomicNetwork()
    r117 = o117.execute({"action": "correlated_reliability_duality", "p_miss_1": 4.90e-4, "k_heads": 4, "rho": 0.50})
    cys = o103.extract_cytokines(r117)
    assert "CORRELATED_RELIABILITY_FLOOR" in cys
    arcs = o103.plan_reflex_arcs("Organ117_PhaseGaugeLatticeLab", r117, cys)
    assert any(a["cytokine"] == "CORRELATED_RELIABILITY_FLOOR" and a.get("dst_organ") == "Organ102_FormalProofKernel" for a in arcs)


def test_v105_0_organ118_enrichment_and_routes(tmp_path: Path) -> None:
    hub = OrganDBHub(db_dir=tmp_path / "dbs", quota_gb=5.0)
    o78 = Organ78FalsificationIsomorphism(store_path=tmp_path / "x.jsonl")
    abd = AbductionFalsificationEngine(organ78=o78, store_path=tmp_path / "abd.json")
    orch = Organ118RecursiveAgentOrchestrator(
        artifact_service=ArtifactService(root_dir=tmp_path / "arts"),
        db_hub=hub,
        abduction_engine=abd,
    )

    events: list[tuple[str, dict[str, Any]]] = []
    res = orch.run_recursive_workflow(
        goal="Inspect OEIS sequence [1, 1, 2, 5, 14, 42] and protein P00698 catalytic pocket",
        session_id="test_v105",
        emit_cb=lambda e, p: events.append((e, p)),
        synthesize_fn=lambda g, r, _extra, _d: f"Synthesized with {len(r)} local DB receipts.",
    )
    assert res["ok"] is True
    assert any(e == "agent_db_enrichment" for e, _ in events)
    assert any(r.get("organ") == "OrganDBHub_LocalScienceIndex" for r in res["receipts"])

    # Route handler smoke tests (GET + POST + path-jail 403)
    class _DummyHandler:
        headers: dict[str, str] = {"Host": "127.0.0.1:8789"}

        def __init__(self) -> None:
            self.code = 0
            self.payload: dict[str, Any] = {}

        def _send_json(self, code: int, obj: dict[str, Any]) -> None:
            self.code = code
            self.payload = obj

    class _DummyEngine:
        organ118_recursive_agents = orch
        _organ_db_hub = hub
        _abduction_engine = abd
        organ78_falsification = o78

    h = _DummyHandler()
    eng = _DummyEngine()
    assert handle_agents_get(h, eng, "/api/agents/dbhub/status") is True and h.code == 200 and h.payload["ok"] is True
    assert handle_agents_get(h, eng, "/api/agents/abduction/status") is True and h.code == 200 and h.payload["ok"] is True
    assert handle_agents_post(h, eng, "/api/agents/dbhub/query", {"query": "YBCO", "domain": "materials"}) is True
    assert h.code == 200 and len(h.payload["results"]["materials"]) >= 1
    assert handle_agents_post(h, eng, "/api/agents/dbhub/register", {"source_path": "\\\\evil\\share\\x.csv"}) is True
    assert h.code == 400
    assert handle_agents_post(h, eng, "/api/agents/abduction/diagnose", {
        "n_vertices": 6,
        "edges": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 0]],
        "triangles": [],
        "edge_flow": [3.0, 0, 0, 0, 0, 0],
        "edge_unit": "log_odds_nats",
    }) is True
    assert h.code == 200 and h.payload["route"] == "LOCAL_EDGE_ANOMALY_HOLLOW"


def test_v105_0_hop0_council_triggers_organ117_and_organ108_on_v105_prompts() -> None:
    from symbioteos.core.law35_mti_interruption import plan_polymath_hop0_council

    p_o117 = plan_polymath_hop0_council(
        "Verify Phase Memory Physics correlated reliability wall for K=4 on phase_q2 at rho=0.50, check s*_cross gain crossover at sigma0=3.5, and audit GL_diag jitter."
    )
    assert "Organ117_PhaseGaugeLatticeLab" in [o["organ"] for o in p_o117]

    p_o108 = plan_polymath_hop0_council(
        "Run cohomological simplicial hodge decomposition with inverse participation ratio hollow cycle guard."
    )
    assert "Organ108_InfoGameTopologyLab" in [o["organ"] for o in p_o108]


def test_v105_0_novel_equation_auditor_no_false_positives_on_scinot_commas_or_bullets() -> None:
    from symbioteos.core.novel_equation_auditor import audit_novel_equations_and_conjectures

    clean_prose = (
        "P_miss_corr / P_miss_indep = 8.221e-07 / 5.765e-14 = 1.426 x 10^7\n"
        "Ratio = 8.221e-07 / 5.765e-14 = 14,260,341\n"
        "- 1 = 1\n"
        "- 240 = 2^4 \u00d7 3 \u00d7 5\n"
        "- 2160 = 2^4 \u00d7 3^3 \u00d7 5\n"
        "- 6720 = 2^6 \u00d7 3 \u00d7 5 \u00d7 7\n"
    )
    res_ok = audit_novel_equations_and_conjectures("audit", clean_prose)
    assert res_ok["ok"] is True, f"Unexpected false positives: {res_ok['findings']}"

    # Genuine arithmetic slip MUST still be caught!
    bad_prose = "Ratio = 8.221e-07 / 5.765e-14 = 500\n"
    res_bad = audit_novel_equations_and_conjectures("audit", bad_prose)
    assert res_bad["ok"] is False and res_bad["findings_count"] >= 1
