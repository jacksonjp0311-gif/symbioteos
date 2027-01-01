"""
SymbioteOS v113.0 Pure-CPU Test Suite: Neurophysics Velocity Engine,
Law XX Anomic Decoupling Firewall, 4-Cell Internal+External Sheaf,
Surgical D2 Repair, Organ 117 Law XIX/XX & PhaseGlimmer-30B Readiness
=====================================================================
Strictly pure CPU (`0.0 MB` extra GPU VRAM), zero live network calls.
Strictly zero AI dashes.
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos import __version__
from symbioteos.core.anomic_decoupling_firewall import (
    RECEIPT17_ENGINE_V14_REFERENCE,
    compute_four_cell_sheaf,
    evaluate_anomic_decoupling,
    plan_live_neurophysics_actuation,
)
from symbioteos.core.law35_mti_interruption import plan_polymath_hop0_council
from symbioteos.core.organ117_phase_gauge_lattice_lab import Organ117PhaseGaugeLatticeLab
from symbioteos.core.runtime_kv_profile import KV_PROFILES, save_kv_profile_preference
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS, recall_science_vault_fast
from symbioteos.core.symbiote_iq_crucible import run_symbiote_iq_cpu_sim
from symbioteos.orchestrator_recursive import apply_surgical_d2_patch
from symbioteos.qwen4_client import build_llama_server_cmd


def test_v113_pillar1_velocity_flags_merkle_o1_and_surgical_d2_patch() -> None:
    cmd, meta = build_llama_server_cmd(env={"SYMBIOTE_MODEL_PROFILE": "phase_qwen4"})
    assert meta["ubatch_size"] == 1024
    assert "-ub" in cmd and cmd[cmd.index("-ub") + 1] == "1024"
    assert "--ctx-checkpoints" in cmd and cmd[cmd.index("--ctx-checkpoints") + 1] == "4"
    assert meta["cache_reuse"] == 0
    assert meta["spec_n_max"] in (0, 3)

    _, meta_gl = build_llama_server_cmd(env={"SYMBIOTE_MODEL_PROFILE": "phase_glimmer_30b"})
    assert meta_gl["ubatch_size"] == 1024
    assert meta_gl["spec_n_max"] in (0, 4, 8)

    # Surgical D2 section patch splices cleanly without full rewrite
    draft = "## Section 1\nOld flawed line: S = 1 / (eta_Carnot).\n## Section 2\nVerified PBFT N >= 19."
    patch = "<<<FIND>>>\nOld flawed line: S = 1 / (eta_Carnot).\n<<<REPLACE>>>\nFixed line: S = eta_Carnot * mu_PBFT.\n<<<END>>>"
    patched, cnt = apply_surgical_d2_patch(draft, patch)
    assert cnt == 1
    assert "Fixed line: S = eta_Carnot * mu_PBFT." in patched
    assert "Verified PBFT N >= 19." in patched

    # Verify O(N) Merkle replay fix + concurrent Hop-0 overlap are in place
    repo = Path(__file__).resolve().parent.parent
    pc_py = (repo / "symbioteos" / "persistence_calibration.py").read_text(encoding="utf-8")
    co_py = (repo / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8")
    assert "node_rec.node_hash" in pc_py
    assert "_run_hop0_bg" in co_py


def test_v113_pillar2_law20_anomic_firewall_4cell_sheaf_and_actuator() -> None:
    # Case A: Tip-of-the-Tongue Anomia (High Early Presence, Collapsed Deep Payload)
    an_alert = evaluate_anomic_decoupling(early_presence=0.88, deep_payload=0.18, df_m=0.32, telemetry_mode="CPU_SIMULATION")
    assert an_alert["anomia_alert"] is True
    assert an_alert["regime"] == "ANOMIC_DECOUPLING_ALERT"
    assert an_alert["recommended_action"] == "INTERCEPT_TOKEN0_ORGAN_DB_RESCUE"
    assert "Organ123_SQLScienceAnalyst" in an_alert["rescue_organs"]

    # Case B: Clean Abstention (Low Presence + Low Payload) preserves honest NOT_FOUND
    an_abs = evaluate_anomic_decoupling(early_presence=0.15, deep_payload=0.12, telemetry_mode="CPU_SIMULATION")
    assert an_abs["anomia_alert"] is False
    assert an_abs["regime"] == "CLEAN_ABSTENTION"

    # Case C: 4-Cell Sheaf distinguishes internal anomia vs empirical map-territory conflict vs harmonic
    sh_an = compute_four_cell_sheaf(early_presence=0.88, deep_payload=0.18, mamba_conf=0.82, npu_db_grounding=0.86)
    assert sh_an["verdict"] == "ANOMIC_INTERNAL_SPLIT"
    sh_emp = compute_four_cell_sheaf(early_presence=0.90, deep_payload=0.88, mamba_conf=0.85, npu_db_grounding=0.15)
    assert sh_emp["verdict"] == "EMPIRICAL_GROUNDING_CONFLICT"
    sh_ok = compute_four_cell_sheaf(early_presence=0.88, deep_payload=0.86, mamba_conf=0.84, npu_db_grounding=0.87)
    assert sh_ok["verdict"] == "HARMONIC_4CELL"

    # Case D: Organ 104 Actuator produces bounded live control + cartridge quarantine
    act = plan_live_neurophysics_actuation(
        anomia_eval=an_alert,
        sheaf_4cell=sh_an,
        cv_l23=5.1,
        antigen_cartridge="poison_shift_b",
    )
    assert act["live_ctrl_env"]["PHASEATTN_QUARANTINE_MIND"] == "poison_shift_b"
    assert act["live_ctrl_env"]["PHASEATTN_TEMP_PULSE_BETA"] > 1.0
    assert "L35" in act["superbus_exemption_enforced"]
    assert RECEIPT17_ENGINE_V14_REFERENCE["law_xx_tip_of_tongue_anomia"]["x20_superbus_layer"] == "L35"


def test_v113_pillar3_organ117_iso_mla_superbus_glimmer_and_routing_gaps(tmp_path: Path) -> None:
    o117 = Organ117PhaseGaugeLatticeLab()
    res = o117.execute({"action": "posthoc_mla_and_anomia_audit"})
    assert res["ok"] is True and res["verifier_status"] == "EXACT_VERIFIED"
    d = res["result"]
    assert d["parseval_exact"] is True
    assert d["post_hadamard_block_skew_x"] < d["raw_powerlaw_block_skew_x"]
    assert "L35" in d["exempt_superbus_layers"]

    # Muse-Glimmer-30B KV horizon spec
    r_gl = o117.execute({"action": "kv_vram_horizon_planner", "model_preset": "muse-glimmer-30b", "context_tokens": 1048576, "vram_budget_gb": 2.0})
    assert r_gl["ok"] is True and r_gl["result"]["fp16_kv_gb"] > 12.0

    # Pillar 4 routing fix: DeltaNet + 256K prompt now routes Organ 117 cleanly AND emits X7 Z3 cytokine!
    council = plan_polymath_hop0_council(
        "Want 256K tokens in a tight VRAM envelope on a 26B model, plus linearly averaging two frozen Qwen4 DeltaNet snapshots.",
        max_organs=6,
    )
    assert any(x["organ"] == "Organ117_PhaseGaugeLatticeLab" for x in council)
    r_dn = o117.execute("Linearly average two frozen Qwen4 DeltaNet recurrent snapshots with 256K tokens.")
    assert r_dn["ok"] is True and r_dn["reflex_cytokine"] == "X7_SSM_NON_COMMUTATIVITY"

    # KV profile switcher supports fast_hybrid_64k & phase_glimmer_30b
    assert "fast_hybrid_64k" in KV_PROFILES and "phase_glimmer_30b" in KV_PROFILES
    sv = save_kv_profile_preference("fast_hybrid_64k", tmp_path / "kv.json")
    assert sv["ok"] is True and sv["selected_profile"] == "fast_hybrid_64k"

    # Mermaid entity unescaping fix in adaptive_canvas.js
    repo = Path(__file__).resolve().parent.parent
    ac_js = (repo / "symbioteos" / "portal" / "adaptive_canvas.js").read_text(encoding="utf-8")
    assert "_unescapeMermaidEntities" in ac_js


def test_v113_pillar5_vault32_version_and_symbiote_iq24(tmp_path: Path) -> None:
    assert int(__version__.split(".")[0]) >= 113
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 32
    rec = recall_science_vault_fast("How does Law XX anomic decoupling, ISO-MLA U_r H_512, Super-Bus L35, and Muse-Glimmer work?")
    assert "32_v113_neurophysics_velocity_and_anomic_firewall" in rec

    # Locked 20-case baseline still passes 20/20 AND extended v113 frontier passes 24/24!
    iq20 = run_symbiote_iq_cpu_sim(db_dir=tmp_path / "db", record=False, include_v113_frontier=False)
    assert iq20["ok"] is True and iq20["passed"] == 20 and iq20["total"] == 20
    iq24 = run_symbiote_iq_cpu_sim(db_dir=tmp_path / "db", trajectory_path=tmp_path / "traj.jsonl", record=True, include_v113_frontier=True)
    assert iq24["ok"] is True and iq24["passed"] == 24 and iq24["total"] == 24 and iq24["composite_iq_score"] == 100.0
