"""
SymbioteOS v106.0 Pure-CPU Verification Suite (0.0 MB Extra GPU VRAM):
  - Engine v10.0 Laws VIII, IX, X + Receipt #13 Integration
  - Cognitive Immune Process Monitor (assumptions, vector uncertainty, counterfactuals)
  - Law VIII Pre-Speech Interrupts + Honest X6-Active / X6-Confab Boundaries
  - Law IX Multi-Cartridge CognitiveMMU + Fail-Closed X7-SSM Lock & X7-E8 Advisory
  - Law X Shannon-Aware L4 Sleep Governor + Fail-Closed X8-Cauchy Guard
  - Always-On Science Vault Recall (Turn #4 CODE-EXEC-24 Amnesia Fix)
  - WireGuard Canary Self-Test, Persistent Unified Reflexion Heals, Organ 105 Fast-Path & Z3 Proofs
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos import __version__
from symbioteos.core.artifact_trace_service import ArtifactService
from symbioteos.core.cognitive_immune_monitor import (
    UnifiedReflexionHealLedger,
    audit_reasoning_process,
    evaluate_pre_speech_interrupt,
    generate_blind_spot_curriculum,
    run_wireguard_canary_self_test,
)
from symbioteos.core.cognitive_mmu import CognitiveMMU
from symbioteos.core.law35_mti_interruption import (
    plan_polymath_hop0_council,
    promote_crystallized_motif_organs,
)
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ103_bio_network import Organ103BioAutonomicNetwork
from symbioteos.core.organ117_phase_gauge_lattice_lab import Organ117PhaseGaugeLatticeLab
from symbioteos.core.organ56_sleep_consolidation import Organ56SleepConsolidationEngine
from symbioteos.core.organ78_falsification_isomorphism import Organ78FalsificationIsomorphism
from symbioteos.core.recursive_agent_engine import Organ118RecursiveAgentOrchestrator
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS, recall_science_vault_fast
from symbioteos.recursive_agent_routes import handle_agents_get, handle_agents_post


def test_v106_0_version_and_always_on_vault_pack25_fixes_turn4_amnesia() -> None:
    assert int(__version__.split(".")[0]) >= 106
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 25
    assert any("25_engine_v10_laws_viii_ix_x" in d["path"] for d in SCIENCE_VAULT_DOCUMENTS)

    # Exact Turn #4 plain-English question MUST recall Receipt #12 CODE-EXEC-24 & Receipt #13!
    q4 = "splitting 256K KV memory into L1 full precision, L2 2-bit ring, and L3 1.125-bit is slick. does L3 recall degrade on code?"
    recalled = recall_science_vault_fast(q4, top_k=2)
    assert "CODE-EXEC-24" in recalled
    assert "22/24" in recalled

    # And Law 35 Hop-0 council MUST trigger Organ 117 on Turn #4!
    council = plan_polymath_hop0_council(q4)
    assert "Organ117_PhaseGaugeLatticeLab" in [c["organ"] for c in council]


def test_v106_0_law_viii_pre_speech_and_cognitive_immune_process_monitor(tmp_path: Path) -> None:
    # Law VIII 39.3K context-rot witness (df_m=+0.398, H_router=4.211)
    rot = evaluate_pre_speech_interrupt(df_m=0.398, router_entropy=4.211, context_tokens=39258)
    assert rot["interrupt_triggered"] is True
    assert rot["verdict"] == "PRE_SPEECH_INTERRUPT_CONTEXT_ROT_RISK"
    assert "x6_confab" in rot["x6_epistemic_boundaries"]

    ok_lock = evaluate_pre_speech_interrupt(df_m=2.80, router_entropy=1.90, context_tokens=16384)
    assert ok_lock["interrupt_triggered"] is False
    assert ok_lock["verdict"] == "PRE_SPEECH_MEMORY_LOCKED"

    # Process monitor catches synthetic guessing overriding silicon receipts
    o78 = Organ78FalsificationIsomorphism(store_path=tmp_path / "x.jsonl")
    seeded = o78.seed_engine_v10_falsifications()
    assert seeded == 8
    assert o78.verify_chain() is True

    syn_audit = audit_reasoning_process(
        prompt_text="does L3 1.125-bit KV recall degrade on code?",
        answer_text="The simulation I ran was synthetic, so yes L3 degrades severely on code.",
        receipts=[],
        organ78=o78,
    )
    assert syn_audit["process_healthy"] is False
    assert syn_audit["process_verdict"] == "SYNTHETIC_EXTRAPOLATION_OVERRIDING_VAULT"
    assert any(a["kind"] == "SYNTHETIC_OVERRIDES_SILICON_RECEIPT" for a in syn_audit["unstated_assumptions"])

    # Grounded answer with Z3 receipt passes healthy
    good_audit = audit_reasoning_process(
        prompt_text="Verify PBFT N=15 f=5",
        answer_text="Formally disproven via Z3 PROVEN_UNSAT; minimum safe N=16.",
        receipts=[{"organ": "Organ102_FormalProofKernel", "verifier_status": "EXACT_VERIFIED", "exact_value": "PROVEN_UNSAT"}],
        organ78=o78,
    )
    assert good_audit["process_healthy"] is True
    assert good_audit["uncertainty_shape"]["formal_z3_share"] == 1.0


def test_v106_0_law_ix_multi_cartridge_mmu_and_x7_ssm_lock(tmp_path: Path) -> None:
    mmu = CognitiveMMU(crystal_dir=tmp_path / "crystals")

    # Gemma 4 phase_q2 with U(1) SWA rotation succeeds cleanly
    ok_m = mmu.mount_multi_cartridge(
        cartridges=[
            {"name": "MindA_Arch", "model_family": "gemma4", "tokens": 17477},
            {"name": "MindB_SecLog", "model_family": "gemma4", "tokens": 14946},
        ],
        kv_scheme="phase_q2",
        apply_swa_u1_rotation=True,
    )
    assert ok_m["ok"] is True
    assert ok_m["total_tokens"] == 32423
    assert ok_m["archive_reprefill_tokens"] == 0
    assert ok_m["mount_table"][1]["pos_offset_start"] == 17477

    # Missing SWA U(1) phase rotation fails closed
    no_rot = mmu.mount_multi_cartridge(
        cartridges=[{"name": "A", "model_family": "gemma4", "tokens": 1000}, {"name": "B", "model_family": "gemma4", "tokens": 1000}],
        apply_swa_u1_rotation=False,
    )
    assert no_rot["ok"] is False and no_rot["verdict"] == "REJECTED_MISSING_SWA_U1_PHASE_ROTATION"

    # Fail-closed X7-SSM Lock blocks Qwen4 DeltaNet linear merging!
    ssm_blk = mmu.mount_multi_cartridge(
        cartridges=[{"name": "Q4_A", "model_family": "qwen4_deltanet", "tokens": 10000}, {"name": "Q4_B", "model_family": "qwen4_deltanet", "tokens": 10000}],
        kv_scheme="phase_q2",
    )
    assert ssm_blk["ok"] is False and ssm_blk["verdict"] == "REJECTED_X7_SSM_NON_COMMUTATIVE"

    # X7-E8 precision advisory fires on phase_e8
    e8_adv = mmu.mount_multi_cartridge(
        cartridges=[{"name": "A", "model_family": "gemma4", "tokens": 8000}, {"name": "B", "model_family": "gemma4", "tokens": 8000}],
        kv_scheme="phase_e8",
    )
    assert e8_adv["ok"] is True and any("X7-E8" in a for a in e8_adv["advisories"])


def test_v106_0_law_x_l4_sleep_shannon_governor_and_x8_cauchy_lock() -> None:
    o56 = Organ56SleepConsolidationEngine()

    # High-redundancy telemetry approves 8x L4 Sleep (~177x on E8)
    s_hi = o56.plan_l4_sleep_consolidation(total_tokens=20121, redundancy_score=0.78, requested_reduction_x=8.0, base_kv_scheme="phase_e8")
    assert s_hi["ok"] is True and s_hi["approved_reduction_x"] == 8.0 and s_hi["shannon_clamped"] is False

    # Dense non-repetitive Wikipedia auto-clamps 4x -> 2x to obey Shannon limit!
    s_wiki = o56.plan_l4_sleep_consolidation(total_tokens=14522, redundancy_score=0.20, requested_reduction_x=4.0, base_kv_scheme="phase_e8")
    assert s_wiki["ok"] is True and s_wiki["approved_reduction_x"] == 2.0 and s_wiki["shannon_clamped"] is True

    # Fail-closed X8-Cauchy Guard rejects unscaled Cauchy-Schwarz in 512-d!
    s_bad = o56.plan_l4_sleep_consolidation(head_dim=512, use_unscaled_cauchy=True)
    assert s_bad["ok"] is False and s_bad["verdict"] == "REJECTED_X8_CAUCHY_HIGH_D_BLOWUP"
    assert s_bad["blowup_factor"] > 22.0


def test_v106_0_wireguard_canary_persistent_heals_motifs_z3_and_routes(tmp_path: Path) -> None:
    # 1. WireGuard canary proves Organ 47 is armed (4/4 threat classes caught, 0 FP)
    wg = run_wireguard_canary_self_test()
    assert wg["ok"] is True and wg["status"] == "ARMED_VERIFIED"
    assert wg["canaries_caught"] == wg["canaries_total"] and wg["canaries_caught"] >= 4 and wg["benign_false_positives"] == 0

    # 2. Persistent UnifiedReflexionHealLedger survives reload (closes Organ 45 heals_total=0!)
    hp = tmp_path / "heals.json"
    hl1 = UnifiedReflexionHealLedger(store_path=hp)
    hl1.record_heal(source="Organ118_SHA_SelfHeal", organ="Organ118", lesson="Fixed 2-char SHA typo in 0.4ms")
    hl2 = UnifiedReflexionHealLedger(store_path=hp)
    assert hl2.heals_total == 1

    # 3. Crystallized motif fast-path promotion
    class _StubMotifs:
        def match_motifs(self, bound: list[str], top_k: int = 2) -> list[dict[str, Any]]:
            return [{"motif_id": "m_01", "organs": ["Organ117_PhaseGaugeLatticeLab", "Organ114_StructuralMechThermalLab"]}]

    base_c = [{"organ": "Organ117_PhaseGaugeLatticeLab", "payload": "test", "tier": 0, "kind": "pure_cpu"}]
    promoted = promote_crystallized_motif_organs(base_c, "test", _StubMotifs(), max_organs=6)
    assert "Organ114_StructuralMechThermalLab" in [c["organ"] for c in promoted]

    # 4. Z3 X7-SSM & X8-Cauchy formal proofs + Organ 117 -> Organ 103 reflexes
    o102 = Organ102FormalProofKernel()
    p_x7 = o102.prove_physics_domain("x7_ssm_non_commutativity_theorem")
    p_x8 = o102.prove_physics_domain("x8_cauchy_high_dim_blowup_bound")
    assert p_x7["verdict"] == "PROVEN_UNSAT"
    assert p_x8["verdict"] == "PROVEN_UNSAT"

    o117 = Organ117PhaseGaugeLatticeLab()
    o103 = Organ103BioAutonomicNetwork()
    r117 = o117.execute({"action": "engine_v10_intelligence_audit"})
    assert "22/24" in r117["exact_value"]
    cys = o103.extract_cytokines(r117)
    assert "X7_SSM_NON_COMMUTATIVITY" in cys and "X8_CAUCHY_BLOWUP" in cys

    # 5. Blind-spot curriculum + HTTP routes smoke check
    curr = generate_blind_spot_curriculum()
    assert curr["ok"] is True and curr["curriculum_count"] >= 3

    orch = Organ118RecursiveAgentOrchestrator(artifact_service=ArtifactService(root_dir=tmp_path / "arts"))

    class _H:
        headers: dict[str, str] = {"Host": "127.0.0.1:8789"}
        def __init__(self) -> None:
            self.code = 0; self.payload: dict[str, Any] = {}
        def _send_json(self, c: int, o: dict[str, Any]) -> None:
            self.code = c; self.payload = o

    class _E:
        organ118_recursive_agents = orch
        organ78_meta = Organ78FalsificationIsomorphism(store_path=tmp_path / "x78.jsonl")
        _unified_heal_ledger = hl2

    h, e = _H(), _E()
    assert handle_agents_get(h, e, "/api/agents/immune/status") is True and h.code == 200 and h.payload["immune"]["wireguard_canary"]["ok"] is True
    assert handle_agents_post(h, e, "/api/agents/immune/audit", {"mode": "pre_speech", "df_m": 0.398, "router_entropy": 4.211}) is True and h.code == 200
    assert handle_agents_post(h, e, "/api/agents/mmu/multi_mount", {"cartridges": [{"name": "A", "model_family": "qwen4_deltanet", "tokens": 5000}, {"name": "B", "model_family": "qwen4_deltanet", "tokens": 5000}]}) is True and h.code == 422
    assert handle_agents_post(h, e, "/api/agents/sleep/l4_plan", {"total_tokens": 14522, "redundancy_score": 0.20, "requested_reduction_x": 4.0}) is True and h.code == 200 and h.payload["shannon_clamped"] is True
