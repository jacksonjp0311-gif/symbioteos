"""
SymbioteOS v101.0 Pure-CPU Verification Suite (0.0 MB Extra GPU VRAM):
Paper LI: The Self-Refuting Frontier Intelligence Engine
- Organs 119-122 (NumberTheory/Erdos-Straus/Pell, Systems/TensorView/Litmus,
  CausalStats/McNemar/FDR/Leakage, EnergyGrid/Betz/LCOS/Climate)
- 3 new Organ 102 Z3 PROVEN_UNSAT theorems & Organ 103 reflex wiring
- NovelEquationAuditor v2 (redundant k_B/k_B cancellation, zero-fault/PBFT domain
  inversion, deterministic congruence divisibility counterexample hunter, 0% FPR)
- Organ 118 natural_frontier_deep_1organ auto-escalation & D2 LATS self-repair
- Organ 16 actionable wildcard-import error hint
- Live PHPKT535 v5 crystal pack, SHA-256 verify, and tamper rejection
- 57/57 SHA-256 manifests, 51/51 READONLY_REFLEX_ORGANS parity, Organ 108 betti_0 == 1,
  21 Science Vault packs, line/token budgets, and zero AI dashes.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

import numpy as np

from symbioteos import __version__
from symbioteos.core.artifact_trace_service import ArtifactService, TraceRecorder
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.law35_mti_interruption import plan_polymath_hop0_council
from symbioteos.core.ncpu_coprocessor import SandboxedPythonExecCoprocessor
from symbioteos.core.novel_equation_auditor import audit_novel_equations_and_conjectures
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ103_bio_network import (
    ORGAN_RECEPTOR_PROFILES,
    READONLY_REFLEX_ORGANS,
    Organ103BioAutonomicNetwork,
)
from symbioteos.core.organ108_info_game_topology_lab import Organ108InfoGameTopologyLab
from symbioteos.core.organ119_number_theory_diophantine_lab import Organ119NumberTheoryDiophantineLab
from symbioteos.core.organ120_systems_kernel_concurrency_lab import Organ120SystemsKernelConcurrencyLab
from symbioteos.core.organ121_causal_experiment_stats_engine import Organ121CausalExperimentStatsEngine
from symbioteos.core.organ122_energy_grid_climate_physics_lab import Organ122EnergyGridClimatePhysicsLab
from symbioteos.core.organ_registry import OrganRegistry
from symbioteos.core.phase_packet_bridge import inspect_phase_packet, pack_phase_packet_v5_bytes
from symbioteos.core.recursive_agent_engine import (
    Organ118RecursiveAgentOrchestrator,
    detect_recursive_command,
)
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS

REPO = Path(__file__).resolve().parent.parent


def test_v101_version_and_budgets():
    assert int(__version__.split(".")[0]) >= 101
    assert len(CORE_STATIC_SYSTEM_PROMPT) / 4.0 <= 800.0
    assert len((REPO / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines()) < 800
    assert len((REPO / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines()) < 1000


def test_organ119_erdos_straus_pell_collatz_and_counterexample():
    o119 = Organ119NumberTheoryDiophantineLab()
    es = o119.execute({"action": "erdos_straus_sieve_and_primes", "n_primes": 15})
    assert es["ok"] is True
    r = es["result"]
    assert r["mod24_covered_count"] == 23
    assert r["mod24_uncovered"] == [1]
    assert r["mod840_covered_count"] == 834
    assert r["mod840_uncovered"] == [1, 121, 169, 289, 361, 529]
    assert r["mordell_6_squares_match"] is True
    assert r["all_primes_solved_exact"] is True
    assert len(r["prime_table"]) == 15
    assert r["prime_table"][0]["p"] == 2521

    ce = o119.execute({"action": "counterexample_hunter"})
    assert ce["ok"] is True and ce["result"]["verdict"] == "REFUTED_WITH_COUNTEREXAMPLE"

    pell = o119.execute({"action": "quadratic_reciprocity_and_pell", "D": 61})
    assert pell["ok"] is True and pell["result"]["pell_verified"] is True
    assert pell["result"]["pell_x"] == 1766319049
    assert pell["result"]["pell_y"] == 226153980

    col = o119.execute({"action": "collatz_parity_audit", "n": 27})
    assert col["ok"] is True and col["result"]["total_stopping_time"] == 111
    assert col["result"]["peak_value"] == 9232


def test_organ120_tensor_view_deadlock_litmus_and_ieee754():
    o120 = Organ120SystemsKernelConcurrencyLab()
    ovf = o120.execute({
        "action": "tensor_view_bounds_audit",
        "src_nbytes": 16384,
        "view_shape": [512, 16],
        "elem_bytes": 2,
        "view_offset_bytes": 2048,
    })
    assert ovf["ok"] is True
    assert ovf["result"]["safe"] is False
    assert ovf["result"]["overflow_bytes"] == 2048
    assert ovf["reflex_cytokine"] == "TENSOR_VIEW_OVERFLOW"

    safe = o120.execute({
        "action": "tensor_view_bounds_audit",
        "src_nbytes": 16384,
        "view_shape": [512, 16],
        "elem_bytes": 2,
        "view_offset_bytes": 0,
    })
    assert safe["result"]["safe"] is True and safe["result"]["overflow_bytes"] == 0

    dl = o120.execute({"action": "lock_deadlock_check"})
    assert dl["ok"] is True and dl["result"]["deadlock_free"] is False

    lm = o120.execute({"action": "weak_memory_litmus_audit", "litmus": "SB"})
    assert lm["ok"] is True and lm["result"]["SC"] == "FORBIDDEN"

    fp = o120.execute({"action": "floating_point_precision_audit", "magnitude": 1024.0})
    assert fp["ok"] is True and fp["result"]["kahan_improvement_x"] >= 1000.0


def test_organ121_mcnemar_fdr_power_and_leakage():
    o121 = Organ121CausalExperimentStatsEngine()
    mc = o121.execute({"action": "paired_hypothesis_audit", "b_win_new": 18, "c_win_base": 0})
    assert mc["ok"] is True
    assert abs(mc["result"]["mcnemar_exact_two_sided_p"] - 2.0 * (0.5 ** 18)) < 1e-9

    fdr = o121.execute({"action": "multiple_testing_fdr", "p_values": [0.001, 0.01, 0.04, 0.20, 0.80]})
    assert fdr["ok"] is True and fdr["result"]["bh_rejected_count"] == 2

    pwr = o121.execute({"action": "power_sample_size", "effect_d": 0.5, "power": 0.80})
    assert pwr["ok"] is True and pwr["result"]["n_per_group_two_sample"] == 63

    bad_lk = o121.execute({
        "action": "leakage_contamination_audit",
        "train_lines": ["one two three four five six seven eight"],
        "test_lines": ["one two three four five six seven eight nine"],
        "ngram_n": 5,
    })
    assert bad_lk["result"]["verdict"] == "CONTAMINATION_DETECTED"

    clean_lk = o121.execute({"action": "leakage_contamination_audit"})
    assert clean_lk["result"]["verdict"] == "ZERO_LEAKAGE_CLEAN"


def test_organ122_power_flow_betz_storage_and_climate():
    o122 = Organ122EnergyGridClimatePhysicsLab()
    pf = o122.execute({"action": "power_flow_grid_audit"})
    assert pf["ok"] is True and pf["result"]["n1_secure"] is False

    bz = o122.execute({"action": "betz_renewable_limit", "claimed_cp": 0.65})
    assert bz["ok"] is True and bz["result"]["betz_violated"] is True
    assert bz["reflex_cytokine"] == "BETZ_LIMIT_VIOLATION"

    st = o122.execute({"action": "storage_dispatch_lcoe"})
    assert st["ok"] is True and 100.0 < st["result"]["lcos_mwh_usd"] < 200.0

    cl = o122.execute({"action": "radiative_climate_balance", "co2_ppm": 560.0})
    assert cl["ok"] is True and 3.6 < cl["result"]["radiative_forcing_wm2"] < 3.8


def test_organ102_three_new_z3_proven_unsat_theorems():
    o102 = Organ102FormalProofKernel()
    for preset in ("erdos_straus_mod4_identity", "tensor_view_bounds_safety", "betz_actuator_disk_limit"):
        res = o102.execute({"action": "prove_inequality", "preset": preset})
        assert res["ok"] is True
        assert res["proven"] is True
        assert res["verdict"] == "PROVEN_UNSAT"
        assert len(res.get("formal_proof_sha256", "")) == 64


def test_novel_equation_auditor_v2_self_refutation_and_zero_fpr():
    r1 = audit_novel_equations_and_conjectures(
        "Thermal coupling",
        "Define E_ref = k_B * T_ref. Let Lambda = (k_B * T_c * H) / (eta * E_ref).",
    )
    assert any(f["kind"] == "REDUNDANT_CONSTANT_CANCELLATION" for f in r1["findings"])

    r2 = audit_novel_equations_and_conjectures(
        "PBFT instability law",
        "Let S = (eps * P) / (f_byz * N). As f_byz -> 0, S diverges as unstable. Under PBFT set f_byz = 0.5.",
    )
    assert sum(1 for f in r2["findings"] if f["kind"] == "LIMIT_POLARITY_INVERSION") >= 2

    r3 = audit_novel_equations_and_conjectures(
        "Erdos-Straus lemma",
        "For odd n = 2k+1, (2n+3) | n(n+1) holds for k = 0, 1, 3 (mod 5).",
    )
    assert any(f["kind"] == "CONGRUENCE_DIVISIBILITY_COUNTEREXAMPLE" for f in r3["findings"])

    # Clean negative controls -> 0.0% FPR
    clean_pairs = [
        ("Thermal check", "Define E_ref = k_B * T_ref. Note k_B cancels out in (k_B * T_c) / E_ref = T_c / T_ref."),
        ("PBFT margin", "PBFT requires f_byz < 1/3; f_byz = 0.5 violates PBFT safety and is impossible."),
        ("Erdos-Straus mod 4", "For n = 4k + 2, 4/n = 1/(k+1) + 2/((2k+1)(k+1))."),
    ]
    for pr, dr in clean_pairs:
        assert audit_novel_equations_and_conjectures(pr, dr)["findings_count"] == 0


def test_natural_frontier_auto_escalation_and_d2_lats_repair(tmp_path):
    es_prompt = (
        "Attack the unsolved Erdos-Straus conjecture 4/n = 1/x + 1/y + 1/z: "
        "prove the exact modular sieve mod 24 and mod 840, enumerate exact Type-I and Type-II "
        "solutions for the first 15 primes p = 1 (mod 840), and state the exact open formal barrier."
    )
    plan_hits = plan_polymath_hop0_council(es_prompt, max_organs=6)
    assert any(h["organ"] == "Organ119_NumberTheoryDiophantineLab" for h in plan_hits)

    esc = detect_recursive_command(es_prompt, thinking_mode="auto")
    assert esc["triggered"] is True
    assert esc["auto_escalated"] is True
    assert esc["trigger_reason"] == "natural_frontier_deep_1organ"

    o119 = Organ119NumberTheoryDiophantineLab()
    orch = Organ118RecursiveAgentOrchestrator(
        artifact_service=ArtifactService(tmp_path / "artifacts"),
        trace_recorder=TraceRecorder(tmp_path / "traces"),
        readonly_organs=READONLY_REFLEX_ORGANS,
    )
    calls = {"n": 0}

    def _synth(goal, receipts, feedback, attempt):
        calls["n"] += 1
        if calls["n"] == 1:
            return "For odd n = 2k+1, (2n+3) | n(n+1) holds for k = 0, 1, 3 (mod 5)."
        return (
            "Organ 119 verified 23/24 mod-24 and 834/840 mod-840 covering sieve, leaving Mordell's 6 classes "
            "{1, 121, 169, 289, 361, 529}. The false divisibility claim (2n+3) | n(n+1) is refuted at k=0."
        )

    out = orch.run_recursive_workflow(
        goal=es_prompt,
        session_id="test_v101_d2",
        dispatch_organ_fn=lambda nm, q: o119.execute({"action": "erdos_straus_sieve_and_primes", "n_primes": 5}),
        synthesize_fn=_synth,
        plan_first=False,
    )
    assert out["ok"] is True
    assert out["backtracks"] >= 1
    assert out["max_depth_reached"] >= 2
    assert out["critic"]["ok"] is True


def test_organ16_wildcard_import_actionable_hint():
    o16 = SandboxedPythonExecCoprocessor()
    ok, reason = o16.audit_ast_safety("from sympy import *\nprint(isprime(2521))")
    assert ok is False
    low = str(reason or "").lower()
    assert "wildcard" in low or "explicit" in low


def test_phpkt535_live_crystal_and_tamper_rejection(tmp_path):
    p_file = tmp_path / "slot0_test.phasepkt"
    rng = np.random.default_rng(101)
    raw = rng.standard_normal(8192).astype(np.float32).tobytes()
    saved = pack_phase_packet_v5_bytes(raw, p_file, meta={"slot": 0, "label": "test"}, dn_mode="q8_0")
    assert saved["ok"] is True
    ok_chk = inspect_phase_packet(p_file, verify_sha256=True)
    assert ok_chk["ok"] is True and ok_chk["magic"] == "PHPKT535" and ok_chk["sha256_verified"] is True

    corrupted = bytearray(p_file.read_bytes())
    corrupted[-11] ^= 0xAA
    bad_p = tmp_path / "slot0_bad.phasepkt"
    bad_p.write_bytes(bytes(corrupted))
    bad_chk = inspect_phase_packet(bad_p, verify_sha256=True)
    assert bad_chk["sha256_verified"] is False


def test_registry57_parity51_topology_betti1_vault21_and_pilot_receipt():
    reg = OrganRegistry()
    snap = reg.boot()
    assert snap["ok"] is True
    assert snap["total_manifests"] == 57
    assert snap["readonly_reflex_count"] == 51
    assert snap["cycles_detected"] == []
    assert set(reg.readonly_reflex_organs()) == set(READONLY_REFLEX_ORGANS)
    assert len(ORGAN_RECEPTOR_PROFILES) == 57
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 21

    bio = Organ103BioAutonomicNetwork()
    topo = Organ108InfoGameTopologyLab().audit_organ_ecosystem_topology(
        receptors=bio.organ_names,
        synergy=bio.synergy,
    )
    assert topo["ok"] is True
    assert topo["betti_0"] == 1
    assert topo["fiedler_lambda2"] > 0.0
    assert topo["isolated_orphans"] == []

    receipt_p = REPO / "receipts" / "paper51_v101_frontier_organs_and_counterexample_pilot_receipt.json"
    assert receipt_p.exists()
    rec = json.loads(receipt_p.read_text(encoding="utf-8"))
    assert rec["summary"]["cases_passed"] == 14
    assert rec["summary"]["cases_total"] == 14
    assert rec["summary"]["false_positive_rate_pct"] == 0.0
    assert rec["summary"]["overall_pass"] is True


def test_v101_zero_ai_dashes():
    targets = [
        REPO / "symbioteos" / "core" / "organ119_number_theory_diophantine_lab.py",
        REPO / "symbioteos" / "core" / "organ120_systems_kernel_concurrency_lab.py",
        REPO / "symbioteos" / "core" / "organ121_causal_experiment_stats_engine.py",
        REPO / "symbioteos" / "core" / "organ122_energy_grid_climate_physics_lab.py",
        REPO / "symbioteos" / "core" / "novel_equation_auditor.py",
        REPO / "docs" / "PAPER_LI_V101_SELF_REFUTING_FRONTIER_ENGINE.md",
        REPO / "docs" / "paper-li-v101-self-refuting-frontier-engine.html",
        REPO / "experiments" / "paper51_v101_frontier_organs_pilot.py",
    ]
    for p in targets:
        txt = p.read_text(encoding="utf-8")
        assert chr(0x2014) not in txt, f"Em dash found in {p}"
        assert chr(0x2013) not in txt, f"En dash found in {p}"
        assert ("&" + "mdash;") not in txt, f"HTML em dash entity found in {p}"
        assert ("&" + "ndash;") not in txt, f"HTML en dash entity found in {p}"


def test_v101_1_nl_multi_domain_parsing_and_ascii_x_division_guard():
    from symbioteos.core.recursive_agent_engine import run_hostile_critic_gate

    # 1. ASCII 'x' chained multiplication before fraction must NOT trigger false DIVISION_CONSISTENCY
    draft = (
        "BH thresholds at alpha = 0.05 (m = 5):\n"
        "- Rank 1: 0.05 x 1/5 = 0.01 (0.001 < 0.01: YES)\n"
        "- Rank 2: 0.05 x 2/5 = 0.02 (0.01 < 0.02: YES)\n"
        "- Rank 3: 0.05 x 3/5 = 0.03 (0.04 > 0.03: NO)\n"
    )
    audit = run_hostile_critic_gate(prompt_text="Check BH FDR", draft_text=draft, receipts=[])
    assert audit["ok"] is True
    assert audit["findings_count"] == 0

    # 2. Organ 119 NL parser must extract Pell D=61 from x^2 - 61*y^2 = 1 even with Cohen's d = 0.5 in prompt
    multi_prompt = (
        "Verify Erdos-Straus mod 840 and solve Pell's equation x^2 - 61*y^2 = 1 exactly. "
        "Also test 5 hypotheses with p-values [0.001, 0.01, 0.04, 0.20, 0.80] (BH FDR at alpha = 0.05) "
        "and compute sample size for Cohen's d = 0.5 at 80% power."
    )
    o119 = Organ119NumberTheoryDiophantineLab()
    r119 = o119.execute(multi_prompt)
    assert r119["ok"] is True
    assert "Pell(D=61) x=1766319049 y=226153980 verified=True" in r119["exact_value"]
    assert "mean(f(p)/ln(p)^3)=" in r119["exact_value"]

    # 3. Organ 121 NL parser must extract exact prompt p-values [0.001, 0.01, 0.04, 0.20, 0.80]
    o121 = Organ121CausalExperimentStatsEngine()
    r121 = o121.execute(multi_prompt)
    assert r121["ok"] is True
    assert "q=[0.005, 0.025, 0.066667, 0.25, 0.8]" in r121["exact_value"]
