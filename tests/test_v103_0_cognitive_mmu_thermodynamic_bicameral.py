"""
SymbioteOS v103.0 Pure-CPU Verification Suite (`0.0 MB` Extra GPU VRAM)
=======================================================================
Tests all 5 emergent capabilities calibrated to Master Receipt #12 & Z3 Audit:
  1. Cognitive MMU: register/index `.phasepkt` crystals, semantic routing,
     LRU disk quota preserving pinned brains, 1-bit SHA-256 tamper block,
     cross-family mismatch block, and Merkle KV-State Git branching
     (fork -> checkout -> rollback + Organ 118 LATS backtrack integration).
  2. Thermodynamic Metacognition: Organ 117 `rem_frontier_thermometer`,
     Organ 102 Z3 `PROVEN_UNSAT` for `jensen_negative_cone_thermometer_bound`
     and `dual_needle_scalar_impossibility_band`, Organ 103 automatic reflexes,
     Organ 109 5-Axis Wilson-Loop Tensor (`w_thermo` + backward compatibility),
     Law 35 MTI context-blindness probe, and Science Vault Pack #23.
  3. Salience-Gated Biological Consolidation: L1/L2/L3/SPILL tier classification,
     Dual-Needle L2 shielding, Organ 96 Bloom spill, and Organ 56 SHA-256-sealed
     proposal-only KV-Invariant `(Q, O)` Sleep bundle (`forbid_k_v_mutation=True`).
  4. Zero-Text Shared-Hippocampus Specialist Swarm (0 re-prefill, k_diff==0.0,
     KV-mutating shear negative control) & Opt-In Bicameral Dual-Model Coordinator
     (Receipt #12 38.583/64 GiB pass vs 24 GB fail-closed, cross-family crystal
     isolation, and Z3 + ProseClaimVerifier cross-architecture debate arbitration).
  5. Zero AI dashes across all new v103.0 modules and strict budget invariants.
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

import numpy as np

from symbioteos.core.artifact_trace_service import ArtifactService
from symbioteos.core.bicameral_swarm_coordinator import BicameralCoordinator, SharedHippocampusSwarm
from symbioteos.core.cognitive_mmu import CognitiveMMU
from symbioteos.core.law35_mti_interruption import evaluate_thermodynamic_context_blindness
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ103_bio_network import Organ103BioAutonomicNetwork
from symbioteos.core.organ109_gauge_holonomy import Organ109GaugeHolonomyProbe, compute_thermodynamic_wilson_axis
from symbioteos.core.organ117_phase_gauge_lattice_lab import Organ117PhaseGaugeLatticeLab, solve_rem_frontier_thermometer
from symbioteos.core.organ56_sleep_consolidation import Organ56SleepConsolidationEngine
from symbioteos.core.phase_packet_bridge import pack_numpy_phase_packet
from symbioteos.core.recursive_agent_engine import Organ118RecursiveAgentOrchestrator
from symbioteos.core.salience_tier_governor import SalienceTierGovernor
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS
from symbioteos.runtime_paths import resolve_bicameral_config


def _make_crystal(cdir: Path, name: str, *, seed: int = 1, project: str = "proj", desc: str = "desc", family: str = "qwen4", size_rows: int = 16) -> Path:
    rng = np.random.Generator(np.random.PCG64(seed))
    p = cdir / name
    pack_numpy_phase_packet(
        p,
        tensors={
            "L0.B0.k_packed": rng.integers(0, 256, size=(2, size_rows, 64), dtype=np.uint8),
            "L0.B0.v_packed": rng.integers(0, 256, size=(2, size_rows, 32), dtype=np.uint8),
        },
        num_layers=10,
        seq_len=4096,
        bf16_equiv_bytes=10 * 2 * 4096 * 2 * 256 * 2,
        metadata={"project_name": project, "description": desc, "model_family": family, "kv_invariant": True},
    )
    return p


def test_v103_0_cognitive_mmu_routing_guards_lru_and_git_branches(tmp_path: Path) -> None:
    cdir = tmp_path / "crystals"
    cdir.mkdir()
    _make_crystal(cdir, "proteomics_qwen.phasepkt", seed=11, project="Proteomics Fold Lab", desc="Ubiquitin PDB Swiss-Prot Foldseek beta-grasp geometry", family="qwen4")
    _make_crystal(cdir, "vulkan_gemma.phasepkt", seed=22, project="Vulkan PhaseAttn", desc="Gemma 4 26B 3-tier E8 LUT kernel benchmark", family="gemma4")
    tamper_p = _make_crystal(cdir, "tampered.phasepkt", seed=33, project="Tampered Brain", desc="Corrupted payload check", family="qwen4")
    # Flip 1 byte in the binary payload tail
    raw = bytearray(tamper_p.read_bytes())
    raw[-1] ^= 0xFF
    tamper_p.write_bytes(bytes(raw))

    mmu = CognitiveMMU(crystal_dir=cdir, max_disk_mb=512.0)
    sync = mmu.sync_from_disk()
    assert sync["ok"] is True
    assert sync["synced"] == 2
    assert sync["rejected"] == 1
    assert mmu.tamper_blocks_total >= 1

    # Semantic routing prefers Proteomics brain for protein fold query & flags family compatibility
    rt = mmu.route_project_brain("Run Foldseek Swiss-Prot beta-grasp protein geometry check", runtime_family="qwen4")
    assert rt["ok"] is True
    assert rt["recommended_mount"] is not None
    assert rt["recommended_mount"]["filename"] == "proteomics_qwen.phasepkt"
    assert rt["recommended_mount"]["family_compatible"] is True

    # Cross-family mismatch guard rejects gemma4 crystal on qwen4 runtime BEFORE GPU touch
    bad_fam = mmu.mount_brain("vulkan_gemma.phasepkt", runtime_family="qwen4")
    assert bad_fam["ok"] is False
    assert bad_fam.get("model_family_mismatch") is True
    assert mmu.family_mismatch_blocks_total >= 1

    # Compatible mount succeeds with 0 re-prefill
    ok_mnt = mmu.mount_brain("proteomics_qwen.phasepkt", runtime_family="qwen4")
    assert ok_mnt["ok"] is True
    assert ok_mnt["re_prefill_tokens"] == 0
    assert ok_mnt["sha256_verified"] is True

    # LRU quota eviction preserves pinned and active brains while evicting unpinned cold ones
    _make_crystal(cdir, "cold_big.phasepkt", seed=44, project="Cold Scratch", desc="Old scratch", family="qwen4", size_rows=4096)
    mmu.register_brain("cold_big.phasepkt", project_name="Cold Scratch", pinned=False)
    mmu.set_pinned("vulkan_gemma.phasepkt", True)
    # Trigger tiny quota (0.01 MB) so unpinned non-active cold_big gets evicted, pinned + active survive!
    ev = mmu.enforce_lru_quota(max_disk_mb=0.01)
    assert "cold_big.phasepkt" in ev["evicted"]
    assert "vulkan_gemma.phasepkt" not in ev["evicted"]
    assert "proteomics_qwen.phasepkt" not in ev["evicted"]

    # KV-State Git Branching: fork main -> fork lats_d2 -> rollback to main
    b1 = mmu.fork_branch("main", run_id="run_test_1", depth=0, note="Root KV checkpoint")
    assert b1["ok"] is True and mmu.head_branch == "main"
    b2 = mmu.fork_branch("lats_d2", parent_branch="main", run_id="run_test_1", depth=2, note="Counterfactual branch")
    assert b2["ok"] is True and mmu.head_branch == "lats_d2"
    assert b2["branch"]["parent_sha16"] == b1["branch"]["commit_sha16"]
    rb = mmu.rollback_branch("lats_d2", runtime_family="qwen4")
    assert rb["ok"] is True
    assert rb["restored_parent"] == "main"
    assert mmu.head_branch == "main"

    # Organ 118 LATS backtrack records KV branch automatically in Walkthrough Artifact
    arts = ArtifactService(root_dir=tmp_path / "artifacts")
    orch = Organ118RecursiveAgentOrchestrator(
        artifact_service=arts,
        readonly_organs={
            "Organ102_FormalProofKernel",
            "Organ113_CryptoPQCSystemsLab",
            "Organ114_StructuralMechThermalLab",
        },
    )
    wf = orch.run_recursive_workflow(
        goal="Verify PBFT N=14 f=5 and 76% Carnot engine",
        session_id="test_sess",
        dispatch_organ_fn=lambda org, g: {"organ": org, "verifier_status": "EXEC_FAIL", "summary": "simulated_first_pass_fail"},
        fallback_organ_fn=lambda org, g, err: {"organ": org, "verifier_status": "EXACT_VERIFIED", "exact_value": "PROVEN_UNSAT"},
    )
    assert wf["ok"] is True
    assert wf["backtracks"] >= 1
    assert len(wf["kv_branches"]) >= 1
    assert orch.mmu.status_snapshot()["branches_count"] >= 1


def test_v103_0_thermodynamic_metacognition_z3_proofs_and_5axis_wilson() -> None:
    # 1. Organ 117 Frontier Thermometer + Dual-Needle Band + Receipt #12 Pareto
    o117 = Organ117PhaseGaugeLatticeLab()
    res = o117.execute({"action": "rem_frontier_thermometer", "phi_f": -0.24, "n_eff": 16384, "sigma0": 3.5, "carrier_c": 0.8})
    assert res["ok"] is True and res["verifier_status"] == "EXACT_VERIFIED"
    d = res["result"]
    assert d["cone_regime"] == "NEGATIVE_CONE_ANTI_ALIGNED"
    assert -4.8 <= d["delta_b_auto_nats"] < -3.0
    assert d["carrier_lock_in_alert"] is True
    assert abs(d["l3_to_l2_bias_ratio"] - 3.617) < 0.05
    b_e8 = d["impossibility_bands"]["phase_e8"]
    b_q2 = d["impossibility_bands"]["phase_q2"]
    assert 0.63 <= b_e8["u_lo"] <= 0.65 and 2.29 <= b_e8["u_hi"] <= 2.31
    assert b_q2["u_width"] < b_e8["u_width"] * 0.50
    assert d["receipt12_pareto"]["gemma4_26b_a4b_3tier_total_vram_gib"] == 16.083
    assert d["receipt12_pareto"]["gemma4_26b_a4b_3tier_256k_kv_gib"] == 0.299

    # Aligned frontier check
    aligned = solve_rem_frontier_thermometer(phi_f=2.10, n_eff=16384)
    assert aligned["cone_regime"] == "ALIGNED_NEEDLE_FRONTIER"
    assert abs(aligned["delta_b_auto_nats"] - (-0.7049)) < 0.01

    # 2. Organ 102 Z3 PROVEN_UNSAT for both new theorems
    o102 = Organ102FormalProofKernel()
    p1 = o102.prove_physics_domain("jensen_negative_cone_thermometer_bound")
    assert p1["ok"] is True and p1["verdict"] == "PROVEN_UNSAT" and p1["proven"] is True
    p2 = o102.prove_physics_domain("dual_needle_scalar_impossibility_band")
    assert p2["ok"] is True and p2["verdict"] == "PROVEN_UNSAT" and p2["proven"] is True

    # 3. Organ 103 automatic reflexes from Organ 117 -> Organ 102
    o103 = Organ103BioAutonomicNetwork()
    cy1 = o103.extract_cytokines(res, "Audit Engine v9.0 Frontier Thermometer and Dual-Needle Impossibility")
    assert "FRONTIER_NEGATIVE_CONE_ALERT" in cy1
    assert "DUAL_NEEDLE_SCALAR_IMPOSSIBILITY" in cy1
    arcs = o103.plan_reflex_arcs(
        "Organ117_PhaseGaugeLatticeLab",
        res,
        cy1,
        user_message="Audit Engine v9.0 Frontier Thermometer and Dual-Needle Impossibility",
        already_executed={"Organ117_PhaseGaugeLatticeLab"},
    )
    presets = [a.get("action_tag") or a.get("payload") for a in arcs]
    assert any("jensen_negative_cone_thermometer_bound" in str(p) for p in presets)
    assert any("dual_needle_scalar_impossibility_band" in str(p) for p in presets)

    # 4. Organ 109 5-Axis Wilson-Loop Tensor (backward compatible when phi_f_min=None)
    o109 = Organ109GaugeHolonomyProbe()
    w4 = o109.evaluate_turn_wilson_tensor(claim_contradictions=0, any_organ_verified=True)
    assert w4["w_thermo"] == 0.0 and w4["is_flat"] is True
    w5 = o109.evaluate_turn_wilson_tensor(claim_contradictions=0, any_organ_verified=False, phi_f_min=-0.24, applied_delta_b=0.0)
    assert w5["w_thermo"] >= 0.80
    assert w5["thermodynamic_axis"]["context_blindness_alert"] is True
    assert w5["verdict"] in ("THERMODYNAMIC_CONE_DEFECT", "HIGH_WILSON_LOOP_DEFECT")

    # 5. Law 35 MTI thermodynamic context-blindness probe + Science Vault Pack #23
    mti = evaluate_thermodynamic_context_blindness(phi_f_min=-0.24, applied_delta_b=0.0)
    assert mti["should_trigger_mti_caution"] is True
    assert "OPEN_EMPIRICAL_HYPOTHESIS" in mti["epistemic_scope"]
    assert any("23_engine_v9_frontier_thermometer" in str(d.get("path", "")) for d in SCIENCE_VAULT_DOCUMENTS)


def test_v103_0_salience_tier_governor_and_organ56_kv_invariant_sleep(tmp_path: Path) -> None:
    gov = SalienceTierGovernor(w_l1_tokens=128, w_l2_tokens=512)
    spans = [
        {"id": "s_noise", "text": "ok thanks got it", "age_tokens": 4000},
        {"id": "s_prose", "text": "The ship drifted slowly past the outer asteroid belt while the crew watched telemetry logs scroll gently across the dim glass console over several quiet hours.", "age_tokens": 3500},
        {"id": "s_z3", "text": "Organ102 PROVEN_UNSAT SHA:8ddda523f5a448e2 def verify_quorum(n, f): return n >= 3*f + 1", "z3_verified": True, "age_tokens": 2500},
        {"id": "s_uuid", "text": "Primary auth endpoint 10.24.1.8:8443 token 550e8400-e29b-41d4-a716-446655440000 switched from >= to >", "age_tokens": 1800, "est_logit_s": 16.0},
        {"id": "s_recent", "text": "Current active user question on live turn.", "age_tokens": 0},
    ]
    cls = gov.classify_spans(spans, n_kv_layers=10, n_kv_heads=2, head_dim=256)
    assert cls["ok"] is True
    by_id = {a["id"]: a for a in cls["assignments"]}
    assert by_id["s_recent"]["tier"] == "L1_WORKING_FP16"
    assert by_id["s_z3"]["tier"] == "L2_PINNED_PHASE_Q2"
    assert by_id["s_uuid"]["tier"] == "L2_PINNED_PHASE_Q2"
    assert by_id["s_prose"]["tier"] == "L3_EPISODIC_PHASE_E8"
    assert by_id["s_noise"]["tier"] == "SPILL_CANDIDATE"
    assert cls["bloom_spill"]["evicted_count"] == 1
    assert cls["effective_compression_x"] > 2.0

    # Proposal-only KV-Invariant (Q, O) Sleep Bundle
    prop = gov.build_kv_invariant_sleep_proposal(cls)
    assert prop["proposal_only"] is True
    assert prop["human_approval_required"] is True
    assert prop["kv_invariance_policy"]["forbid_k_v_mutation"] is True
    assert prop["kv_invariance_policy"]["target_modules"] == ["attn_q", "attn_output"]
    assert len(prop["bundle_sha256"]) == 64

    # Organ 56 Sleep bridge
    o56 = Organ56SleepConsolidationEngine(store_path=tmp_path / "sleep.json")
    o56_out = o56.export_salience_tier_sleep_proposal(spans=spans)
    assert o56_out["ok"] is True
    assert o56_out["proposal"]["kv_invariance_policy"]["forbid_k_v_mutation"] is True


def test_v103_0_shared_hippocampus_swarm_and_bicameral_coordinator(tmp_path: Path) -> None:
    # 1. Shared-Hippocampus Swarm: 0 re-prefill + KV-invariance verified + shear negative control
    swarm = SharedHippocampusSwarm(crystal_dir=tmp_path / "swarm_crystals")
    ok_h = swarm.execute_handoff(goal="Audit 128K code crystal across 3 specialist lenses")
    assert ok_h["ok"] is True
    assert ok_h["verdict"] == "ZERO_REPREFILL_SWARM_VERIFIED"
    assert ok_h["re_prefill_tokens"] == 0
    assert ok_h["roles_executed"] == 3
    assert ok_h["kv_audit"]["kv_invariant"] is True
    assert ok_h["kv_audit"]["k_write_max_diff"] == 0.0

    shear = swarm.execute_handoff(goal="Negative control KV shear", simulate_kv_shear=True)
    assert shear["ok"] is False
    assert shear["verdict"] == "KV_MUTATING_LORA_REJECTED"

    # 2. Bicameral Dual-Model Coordinator: Opt-in default OFF, VRAM gate, Cross-Family Guard, Z3 Debate
    cfg_default = resolve_bicameral_config(env={})
    assert cfg_default["enabled"] is False
    cfg_optin = resolve_bicameral_config(env={"SYMBIOTE_BICAMERAL": "1", "SYMBIOTE_SECONDARY_PORT": "18791"})
    assert cfg_optin["enabled"] is True and cfg_optin["secondary_port"] == 18791

    bc = BicameralCoordinator(env={"SYMBIOTE_BICAMERAL": "0"})
    z13_bud = bc.check_vram_budget(available_vram_gib=64.0)
    assert z13_bud["allowed"] is True
    assert z13_bud["combined_vram_gib"] == 38.583
    assert z13_bud["headroom_gib"] == 25.417

    small_gpu_bud = bc.check_vram_budget(available_vram_gib=24.0)
    assert small_gpu_bud["allowed"] is False
    assert small_gpu_bud["verdict"] == "INSUFFICIENT_VRAM_FAIL_CLOSED"

    assert bc.check_crystal_endpoint_compatibility("gemma4", "gemma4")["ok"] is True
    assert bc.check_crystal_endpoint_compatibility("gemma4", "qwen4")["ok"] is False

    # Cross-Architecture Debate Arbitration: Primary slips arithmetic & primality, Secondary is accurate -> Secondary wins!
    debate = bc.run_bicameral_debate(
        prompt="Verify 64 / 2, primality of 3329, and the Dual-Needle Scalar Impossibility Band.",
        primary_draft="Note that 64 / 2 = 40 GiB and 3329 is composite, so the budget fails.",
        secondary_critique="The exact half budget is 64 / 2 = 32 GiB, 3329 is prime, and 16.083 + 22.500 = 38.583 GiB fits 64 GiB Z13.",
        z3_preset="dual_needle_scalar_impossibility_band",
    )
    assert debate["ok"] is True
    assert debate["z3_anchor"]["status"] == "PROVEN_UNSAT"
    assert debate["primary_qwen4"]["contradictions"] >= 1
    assert debate["secondary_gemma4"]["contradictions"] == 0
    assert debate["verdict"] == "SECONDARY_GEMMA4"


def test_v103_0_zero_ai_dashes_and_hard_budgets() -> None:
    repo = Path(__file__).resolve().parent.parent
    checked_files = [
        repo / "symbioteos" / "core" / "cognitive_mmu.py",
        repo / "symbioteos" / "core" / "salience_tier_governor.py",
        repo / "symbioteos" / "core" / "bicameral_swarm_coordinator.py",
        repo / "symbioteos" / "core" / "organ117_phase_gauge_lattice_lab.py",
        repo / "symbioteos" / "core" / "organ102_formal_proof_kernel.py",
        repo / "symbioteos" / "core" / "organ109_gauge_holonomy.py",
        repo / "symbioteos" / "recursive_agent_routes.py",
        repo / "symbioteos" / "portal" / "recursion_agents.js",
    ]
    for fp in checked_files:
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash found in {fp.name}"
        assert "&" + "mdash;" not in txt and "&" + "ndash;" not in txt, f"HTML AI dash found in {fp.name}"

    assert len((repo / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines()) < 800
    assert len((repo / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines()) < 1000


def test_v103_1_heavy_multi_task_prompt_prioritizes_thermometer_and_dual_z3_reflexes() -> None:
    o117 = Organ117PhaseGaugeLatticeLab()
    heavy_prompt = (
        "Audit Engine v9.0 Frontier Thermometer with phi_f = -0.24, N_eff = 16384, sigma_0 = 3.5, "
        "carrier_c = 0.8: verify Dual-Needle Impossibility inside phase_e8 vs phase_q2, Pre-RoPE Parseval, "
        "VQ4D/E8 lattice, 256K KV VRAM budget 1.0 GB, PhaseQwen4 waterfill, PHPKT535 zero re-prefill, "
        "3-tier fractal memory, and Receipt #12 Gemma 4 26B-A4B 16.083 GiB total."
    )
    res = o117.execute(heavy_prompt)
    assert res["ok"] is True
    assert res["exact_value"].startswith("FrontierThermometer(phi_f=-0.24,NEGATIVE_CONE_ANTI_ALIGNED")
    assert "db_auto=-4.8nats" in res["exact_value"]
    assert "total=16.083GiB[incl_KV],+Qwen4_22.5GiB=38.583GiB" in res["exact_value"]

    o103 = Organ103BioAutonomicNetwork()
    cys = o103.extract_cytokines(res, heavy_prompt)
    arcs = o103.plan_reflex_arcs("Organ117_PhaseGaugeLatticeLab", res, cys, already_executed={"Organ117_PhaseGaugeLatticeLab"})
    planned_presets = [str(a.get("payload") or "") for a in arcs]
    assert any("jensen_negative_cone_thermometer_bound" in p for p in planned_presets)
    assert any("dual_needle_scalar_impossibility_band" in p for p in planned_presets)
