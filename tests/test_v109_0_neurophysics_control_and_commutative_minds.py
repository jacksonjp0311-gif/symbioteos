"""
SymbioteOS v109.0 (Paper LIX) Verification Suite:
Neurophysics Control (Laws XI-XV, Receipts #14-#15, X9-X15), Pre-Speech
Specific-Heat C_V Thermometer, S_0 Commutative Multi-Mind MMU + Live mu_k
Quarantine, 2 New Z3 Formal Proof Presets, SymPy Inverse-Proportionality
Sign Auditor, and Conceptual Science Vault Recall.

Strictly pure CPU (`0.0 MB` extra GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos import SYMBIOTE_VERSION_SHORT, __version__
from symbioteos.core.adaptive_visual_compiler import compile_visual_from_receipt
from symbioteos.core.cognitive_immune_monitor import (
    ENGINE_V12_FALSIFICATIONS_X9_X15,
    RECEIPT14_15_NEUROPHYSICS_REFERENCE,
    audit_reasoning_process,
    evaluate_specific_heat_phase,
)
from symbioteos.core.cognitive_mmu import CognitiveMMU
from symbioteos.core.law35_mti_interruption import plan_polymath_hop0_council
from symbioteos.core.novel_equation_auditor import audit_novel_equations_and_conjectures
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ117_phase_gauge_lattice_lab import Organ117PhaseGaugeLatticeLab
from symbioteos.core.organ56_sleep_consolidation import Organ56SleepConsolidationEngine
from symbioteos.core.organ78_falsification_isomorphism import Organ78FalsificationIsomorphism
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS, recall_science_vault_fast
from symbioteos.recursive_agent_routes import handle_agents_post


def test_v109_specific_heat_cv_4phase_thermometer():
    melt = evaluate_specific_heat_phase(cv_l23=5.001)
    assert melt["phase"] == "PHASE_TYPE1_MELT"
    assert melt["recommended_action"] == "TRIGGER_ZERO_TOKEN_TIME_ONLY_DEBIAS"
    assert melt["trigger_time_only_debias"] is True
    assert melt["time_only_gain"] == 0.90

    clean = evaluate_specific_heat_phase(cv_l23=6.805)
    assert clean["phase"] == "PHASE_CLEAN_GROUNDED"
    assert clean["trigger_time_only_debias"] is False

    edge = evaluate_specific_heat_phase(cv_l23=7.135, spatial_bimodality=0.62)
    assert edge["phase"] == "PHASE_TYPE2_CONFAB_WATCH"
    assert edge["recommended_action"] == "NEIGHBOR_BAND_VERIFY"

    trap = evaluate_specific_heat_phase(cv_l23=8.672)
    assert trap["phase"] == "PHASE_UNANSWERABLE_TRAP"
    assert trap["recommended_action"] == "ABSTAIN_TRAP_LOCKED"
    assert trap["trigger_time_only_debias"] is False

    q4 = evaluate_specific_heat_phase(cv_l23=5.5, model_family="qwen4_deltanet")
    assert "Qwen4" in q4["architecture_scope"]


def test_v109_x9_x15_falsifications_seeded_and_process_monitor_guards(tmp_path: Path):
    assert len(ENGINE_V12_FALSIFICATIONS_X9_X15) == 7
    assert RECEIPT14_15_NEUROPHYSICS_REFERENCE["receipt15_sha16"] == "cf635c90900e2fad"
    o78 = Organ78FalsificationIsomorphism(store_path=tmp_path / "o78.json")
    added = o78.seed_all_silicon_falsifications()
    assert added >= 15

    proc = audit_reasoning_process(
        prompt_text="How do we cure confabulation and primacy bias?",
        answer_text="Apply Fisher whitening on Q_nope and strip a single BOS token (k=1) which eliminates primacy completely, then use time-cell surgery which rewrites chronology directly.",
        organ78=o78,
    )
    kinds = {a["kind"] for a in proc["unstated_assumptions"]}
    assert "X15_RIEMANNIAN_BLIND_WHITENING_FALSIFIED" in kinds
    assert "X13_SINGLE_TOKEN_BOS_INSUFFICIENT" in kinds
    assert "X14_CAUSAL_SPLIT_IGNORED" in kinds


def test_v109_s0_commutative_mmu_and_reversible_quarantine(tmp_path: Path):
    mmu = CognitiveMMU(crystal_dir=tmp_path)
    m_a = {"name": "MindA", "filename": "a.phasepkt", "model_family": "gemma4", "tokens": 12800, "mu_k": 0.0}
    m_b = {"name": "MindB", "filename": "b.phasepkt", "model_family": "gemma4", "tokens": 12600, "mu_k": 0.0}

    ab = mmu.mount_multi_cartridge(cartridges=[m_a, m_b], kv_scheme="phase_q2", anchor_tokens=32)
    ba = mmu.mount_multi_cartridge(cartridges=[m_b, m_a], kv_scheme="phase_q2", anchor_tokens=32)
    assert ab["ok"] is True and ba["ok"] is True
    assert ab["commutative_s0_active"] is True
    assert ab["commutative_set_sha16"] == ba["commutative_set_sha16"]
    assert ab["expected_order_delta_nats"] == 0.0083

    # X13 warning on k=1
    k1 = mmu.mount_multi_cartridge(cartridges=[m_a, m_b], kv_scheme="phase_q2", anchor_tokens=1)
    assert any("X13-SingleTokenBOS" in a for a in k1["advisories"])

    # Reversible quarantine mute -> restore
    q_res = mmu.quarantine_mind("MindB", reason="wireguard_antigen")
    assert q_res["ok"] is True and q_res["muted"] is True and q_res["quarantined"] is True
    r_res = mmu.set_mind_chemical_potential("MindB", 0.0, reason="cleared")
    assert r_res["ok"] is True and r_res["muted"] is False and r_res["quarantined"] is False


def test_v109_organ56_time_cell_rg_sleep_and_organ117_102_z3_and_visuals():
    o56 = Organ56SleepConsolidationEngine()
    slp = o56.plan_l4_sleep_consolidation(total_tokens=39258, redundancy_score=0.72, requested_reduction_x=2.0, project_out_time_cells=True)
    assert slp["ok"] is True
    assert slp["time_cells_projected_out"] is True
    assert slp["x9_drift_mitigated"] is True
    assert len(slp["multi_scale_rg_tree"]) == 4

    o117 = Organ117PhaseGaugeLatticeLab()
    res = o117.execute("Audit Law XV specific heat c_v=5.001, Law XIII S_0 k=32 commutative mind algebra, and Receipt #15")
    assert res["ok"] is True and res["verifier_status"] == "EXACT_VERIFIED"
    assert "PHASE_TYPE1_MELT" in res["exact_value"]
    assert res["reflex_cytokine"] == "SPECIFIC_HEAT_GATE_CHECK"

    # Proof-carrying C_V Thermometer visual auto-compilation
    vis = compile_visual_from_receipt(res)
    assert vis is not None
    assert vis["proof_carrying"] is True
    assert "Specific-Heat" in vis["title"]

    # 2 new Organ 102 Z3 formal proof presets
    o102 = Organ102FormalProofKernel()
    z1 = o102.prove_physics_domain("commutative_log_semiring_monoid")
    z2 = o102.prove_physics_domain("specific_heat_trap_isolation")
    assert z1["verdict"] == "PROVEN_UNSAT"
    assert z2["verdict"] == "PROVEN_UNSAT"

    # Hop-0 Organ 117 neurophysics triggers
    c = plan_polymath_hop0_council("Audit specific heat c_v and Receipt #15 commutative mind S_0 anchor")
    assert any(item["organ"] == "Organ117_PhaseGaugeLatticeLab" for item in c)


def test_v109_sympy_inverse_proportionality_auditor_and_vault_pack28():
    # Catches the exact live emergence bug: K* \propto 1 / H_red + Below S_c conflation!
    bad = (
        "The coherence order parameter obeys $\\Phi \\sim (1 - K / S_c)^\\beta$. "
        "Below $S_c$, $\\Phi > 0$ and global structure persists. "
        "Near the coherence collapse threshold, critical constraint density obeys $K^* \\propto \\frac{1}{H_{\\text{red}}} + \\epsilon$."
    )
    aud = audit_novel_equations_and_conjectures("Derive a falsifiable threshold principle", bad)
    kinds = {f["kind"] for f in aud["findings"]}
    assert "INVERSE_PROPORTIONALITY_SIGN_FLIP" in kinds
    assert "THRESHOLD_VARIABLE_CONFLATION" in kinds

    assert len(SCIENCE_VAULT_DOCUMENTS) >= 28
    rec_neuro = recall_science_vault_fast("What does Receipt 15 say about specific heat c_v and time-cell neurons?", top_k=2)
    assert "28_v109_physics_of_intelligence_laws_xi_xv" in rec_neuro
    rec_concept = recall_science_vault_fast("How do quantized states, adversarial consensus, and abrupt phase transition collapse thresholds connect?", top_k=2)
    assert len(rec_concept) > 100


def test_v109_routes_cv_thermometer_and_belief_dial(tmp_path: Path):
    assert int(__version__.split(".")[0]) >= 109
    assert float(SYMBIOTE_VERSION_SHORT) >= 109.0

    class _H:
        def __init__(self):
            self.code = 0
            self.payload = None
        def _send_json(self, code, payload):
            self.code = code
            self.payload = payload

    class _E:
        def __init__(self):
            self.organ118_recursive_agents = type("O", (), {"mmu": CognitiveMMU(crystal_dir=tmp_path)})()

    eng = _E()
    h1 = _H()
    assert handle_agents_post(h1, eng, "/api/agents/immune/cv_thermometer", {"cv_l23": 5.001}) is True
    assert h1.code == 200 and h1.payload["phase"] == "PHASE_TYPE1_MELT"

    h2 = _H()
    assert handle_agents_post(h2, eng, "/api/agents/mmu/belief_dial", {"mind_name": "MindA", "quarantine": True}) is True
    assert h2.code == 200 and h2.payload["muted"] is True and h2.payload["quarantined"] is True
