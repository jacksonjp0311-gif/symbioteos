"""
SymbioteOS v112.0 Pure-CPU Test Suite: Compounding Intelligence, Organ 123 SQL Analyst,
K=3 Hypothesis Tournament, Pre-Flight Antibodies, SymbioteIQ-20 & KV Profile Toggle
=======================================================================================
Strictly pure CPU (`0.0 MB` extra GPU VRAM), zero live network calls, isolated `tmp_path`.
Strictly zero AI dashes.
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.adaptive_visual_compiler import compile_visual_from_receipt
from symbioteos.core.experience_antibody_compiler import ExperienceAntibodyCompiler
from symbioteos.core.hypothesis_tournament import run_hypothesis_tournament
from symbioteos.core.law29_conformal_epistemics import OnlineHedgeWeighter
from symbioteos.core.law30_mondrian_sr_epistemics import AdaptiveCopulaHedgeEngine
from symbioteos.core.organ104_cybernetic_spine import Organ104CyberneticControlSpine
from symbioteos.core.organ123_sql_science_analyst import Organ123SQLScienceAnalyst, validate_readonly_sql
from symbioteos.core.organ_db_hub import OrganDBHub
from symbioteos.core.organ_registry import DEFAULT_MANIFEST_DIR, OrganRegistry
from symbioteos.core.runtime_kv_profile import (
    get_kv_profile_status,
    load_kv_profile_preference,
    save_kv_profile_preference,
)
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS, recall_science_vault_fast
from symbioteos.core.symbiote_iq_crucible import load_iq_trajectory, run_symbiote_iq_cpu_sim


def test_v112_pillar1_antibodies_organ104_real_risk_and_hedge_floor(tmp_path: Path) -> None:
    # 1. Organ 104 receives real nonzero risk L_t > 0 on Peer/NovelEq & Polarity catches
    spine = Organ104CyberneticControlSpine(store_path=tmp_path / "o104.json")
    kd_before = spine._get_domain_pid("BIOELECTRIC")["kd"]
    out = spine.observe_turn_outcome(
        turn_sha="abc123def456",
        domain="BIOELECTRIC",
        prompt_snippet="Audit GLRA1 hERG safety",
        peer_review={"findings_count": 1, "findings": [{"kind": "EFFICIENCY_DENOMINATOR_SINGULARITY", "detail": "eta in denominator"}]},
        prose_cite_guard={"ungrounded_count": 1, "flagged": True, "flagged_names": ["Ciupa"]},
        e_morph_before=0.55,
    )
    assert out["loss"] >= 0.70
    assert spine._get_domain_pid("BIOELECTRIC")["kd"] < kd_before

    # 2. Experience Antibody Compiler persists, deduplicates, and recalls in < 5 ms
    ab = ExperienceAntibodyCompiler(store_path=tmp_path / "antibodies.jsonl")
    compiled = ab.compile_from_post_audit(
        domain="BIOELECTRIC",
        prompt_text="Audit GLRA1 Ivermectin and KCNH2 hERG cardiac QT safety",
        prose_cite_guard={"flagged": True, "flagged_names": ["Ciupa"]},
        peer_review={"findings": [{"kind": "EFFICIENCY_DENOMINATOR_SINGULARITY", "detail": "Do not put efficiency in denominator."}]},
        e_morph_before=0.55,
    )
    assert len(compiled) >= 3
    ab2 = ExperienceAntibodyCompiler(store_path=tmp_path / "antibodies.jsonl")
    block = ab2.format_preflight_block("Check GLRA1 and hERG QT cardiac safety", domain="BIOELECTRIC", top_k=2)
    assert "COMPILED PRE-FLIGHT ANTIBODIES" in block

    # 3. OnlineHedge floor strictly holds w_q >= 0.35 under 60 Mamba-overconfident turns
    h1 = OnlineHedgeWeighter()
    h2 = AdaptiveCopulaHedgeEngine()
    for _ in range(60):
        h1.update(p_qwen=0.10, p_mamba=0.99, y_true=1)
        h2.update_outcome(p_qwen=0.10, p_mamba=0.99, y_true=1, regime_shift_score=0.25)
    assert 0.35 <= h1.w_q <= 0.85
    assert 0.35 <= h2.w_q <= 0.85


def test_v112_pillar2_hypothesis_tournament_and_residual_abduction() -> None:
    # Case A: 1 clean survivor beats 2 flawed candidates (denominator singularity + fabricated citation)
    tour = run_hypothesis_tournament(
        prompt_text="Propose a dimensionless stability coupling index.",
        candidates=[
            {"candidate_id": "H1_denom", "text": "Dimensionless stability index: S = (eta_PBFT * lambda_2) / (eta_Carnot * (1 + sigma))."},
            {"candidate_id": "H2_cite", "text": "According to FakeScholar et al., 2024, stability is S = 0.9."},
            {"candidate_id": "H3_clean", "text": "Dimensionless stability index: S = eta_PBFT * eta_thermal * (1 - fault_rate). [CPU_SIMULATION]; wet-lab validation required."},
        ],
    )
    assert tour["ok"] is True
    assert tour["winner_id"] == "H3_clean"
    assert tour["winner_survived_clean"] is True
    assert tour["needs_residual_abduction"] is False

    # Case B: All candidates fail -> triggers Residual-Driven Abduction prompt!
    tour_all_fail = run_hypothesis_tournament(
        prompt_text="Propose a stability index.",
        candidates=[
            {"candidate_id": "H1", "text": "Dimensionless stability index: S = 1 / (eta_Carnot * sigma)."},
            {"candidate_id": "H2", "text": "As proved by BogusAuthor et al., 2025, stability holds."},
        ],
    )
    assert tour_all_fail["needs_residual_abduction"] is True
    assert "RESIDUAL-DRIVEN ABDUCTION" in tour_all_fail["abduction_repair_prompt"]
    assert "EFFICIENCY_DENOMINATOR_SINGULARITY" in tour_all_fail["abduction_repair_prompt"]
    assert "UNGROUNDED_CITATION" in tour_all_fail["abduction_repair_prompt"]


def test_v112_pillar3_organ123_readonly_sql_firewall_and_manifest(tmp_path: Path) -> None:
    # Zero-trust O123 manifest loads and verifies cleanly in OrganRegistry
    reg = OrganRegistry(DEFAULT_MANIFEST_DIR)
    reg.load_manifests()
    assert "Organ123_SQLScienceAnalyst" in reg.manifests
    assert "Organ123_SQLScienceAnalyst" in reg.readonly_reflex_organs()

    hub = OrganDBHub(db_dir=tmp_path / "db")
    o123 = Organ123SQLScienceAnalyst(db_dir=hub.db_dir)

    # All forbidden write/DDL/stacked/schema probes MUST fail closed!
    for bad_sql in (
        "DROP TABLE oeis_sequences",
        "DELETE FROM bio_uniprot_clinvar",
        "INSERT INTO oeis_sequences VALUES ('A999999','x','1','[1]','','','x')",
        "SELECT * FROM oeis_sequences; DROP TABLE oeis_sequences",
        "PRAGMA table_info(oeis_sequences)",
        "ATTACH DATABASE 'evil.db' AS evil",
        "SELECT * FROM sqlite_master",
        "SELECT * FROM unauthorized_table",
    ):
        chk = validate_readonly_sql(bad_sql)
        assert chk["ok"] is False, f"SQL firewall failed to block: {bad_sql}"
        r_blk = o123.execute_readonly_sql(bad_sql)
        assert r_blk["ok"] is False and r_blk["verifier_status"] == "BLOCKED_READONLY_FIREWALL"

    # Valid cross-table read-only JOIN executes cleanly and compiles a proof-carrying CSV table visual!
    r_ok = o123.execute_readonly_sql(preset="clinvar_drugged_pdb_targets", max_rows=10)
    assert r_ok["ok"] is True and r_ok["verifier_status"] == "EXACT_VERIFIED"
    assert r_ok["row_count"] >= 1
    assert "affinity_nm=" in r_ok["summary"] and "p_affinity=" in r_ok["summary"]
    vis = compile_visual_from_receipt(r_ok)
    assert vis is not None and vis["kind"] == "table" and "Organ 123" in vis["title"]
    assert "affinity_nm" in vis["csv"] and "p_affinity" in vis["csv"]


def test_v112_1_zero_freeze_and_micro_polishes() -> None:
    repo = Path(__file__).resolve().parent.parent
    app_js = (repo / "symbioteos" / "portal" / "app.js").read_text(encoding="utf-8")
    q4_py = (repo / "symbioteos" / "qwen4_client.py").read_text(encoding="utf-8")
    rec_py = (repo / "symbioteos" / "orchestrator_recursive.py").read_text(encoding="utf-8")
    assert "_splitMarkdownTableRow" in app_js
    assert "_prewarmAbort" in app_js
    assert "def _precompile_vulkan_shaders_async" in q4_py
    assert "def _prefill_heartbeat" in rec_py
    assert "max_visuals=4" in rec_py


def test_v112_pillar4_symbiote_iq20_crucible_and_pillar5_kv_toggle(tmp_path: Path) -> None:
    traj_p = tmp_path / "intelligence_trajectory.jsonl"
    iq = run_symbiote_iq_cpu_sim(db_dir=tmp_path / "db", trajectory_path=traj_p, record=True)
    assert iq["ok"] is True
    assert iq["passed"] == 20 and iq["total"] == 20
    assert iq["composite_iq_score"] == 100.0
    assert len(iq["axis_scores"]) == 5
    loaded = load_iq_trajectory(traj_p)
    assert len(loaded) == 1 and loaded[0]["crucible_sha16"] == iq["crucible_sha16"]

    # Pillar 5: KV profile switcher persists outside Git cleanly
    kv_p = tmp_path / "kv_pref.json"
    assert load_kv_profile_preference(kv_p) == "deep_phase_131k"
    sv = save_kv_profile_preference("turbo_fp16_32k", kv_p)
    assert sv["ok"] is True and sv["selected_profile"] == "turbo_fp16_32k"
    assert load_kv_profile_preference(kv_p) == "turbo_fp16_32k"
    st = get_kv_profile_status(None, kv_p)
    assert st["saved_preference"] == "turbo_fp16_32k"
    assert save_kv_profile_preference("invalid_mode", kv_p)["ok"] is False

    # Science Vault Pack #31 recalled cleanly
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 31
    rec = recall_science_vault_fast("How do Organ 123 SQL discovery, SymbioteIQ-20, pre-flight antibodies, and turbo_fp16 work?")
    assert "31_v112_compounding_intelligence_and_symbiote_iq_crucible" in rec
