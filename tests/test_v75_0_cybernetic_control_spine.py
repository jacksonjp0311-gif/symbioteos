"""
SymbioteOS v75.0 Verification Suite: Organ 104 Closed-Loop Cybernetic Control Spine
===================================================================================
Verifies all 5 closed cybernetic loops on pure CPU (0.0 MB GPU VRAM):
  1. Online Conformal Risk-Control PID on Hill threshold K_d(d) in [0.24, 0.58]
     with Z3 SMT formal bounds proof (`cybernetic_pid_bounds` -> PROVEN_UNSAT).
  2. Homeostatic Competitive Replicator Reliability (mean anchored at 1.00,
     range [0.65, 1.40]; Organ 68 anti-1.25 rail-saturation fix).
  3. Three-Factor Neuromodulated Eligibility-Trace Plasticity: delayed human
     co-calibration (`spot_on`, `overconfident`, `check_organ`) retroactively
     sculpts Organ 103 W_syn pathways, organ gains, and K_d(d).
  4. Active Blind-Spot Immune Shield (`Organ92 -> Organ104 -> Organ103`):
     pre-arms rescuing verifiers and lowers K_d when entering known blind spots.
  5. Reflex-Aware Thinking Budget Compression & Marginal Epistemic Telemetry
     (TTFV, 1st-hop pass rate, reflex rescues, seconds saved) + UI wiring & zero AI dashes.
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.organ68_routing_meta_observer import Organ68RoutingMetaObserver
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ103_bio_network import Organ103BioAutonomicNetwork
from symbioteos.core.organ104_cybernetic_spine import Organ104CyberneticControlSpine

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_z3_formal_proof_of_organ104_pid_stability_bounds() -> None:
    o102 = Organ102FormalProofKernel()
    res = o102.prove_physics_domain("cybernetic_pid_bounds")
    assert res["ok"] is True
    assert res["verdict"] == "PROVEN_UNSAT"
    assert len(str(res.get("formal_proof_sha256", ""))) == 64

    res2 = o102.execute({"action": "prove_cybernetic_pid_bounds"})
    assert res2["ok"] is True and res2["verdict"] == "PROVEN_UNSAT"


def test_conformal_pid_risk_control_and_blind_spot_immune_shield(tmp_path: Path) -> None:
    spine = Organ104CyberneticControlSpine(store_path=tmp_path / "organ104.json")

    # 1. Start at default Kd = 0.42; high-loss turns tighten Kd downward toward 0.24
    kd0 = spine.pre_turn_regulate("Compute 2^10 mod 17", domain="MATH_EXACT")["pid_kd"]
    assert abs(kd0 - 0.42) < 1e-6

    for i in range(4):
        spine.observe_turn_outcome(
            turn_sha=f"fail_sha_{i:04d}",
            domain="MATH_EXACT",
            prompt_snippet="Compute 2^10 mod 17",
            receipts=[{"organ": "Organ16_PythonExec", "verifier_status": "EXEC_FAIL"}],
            claim_audit={"contradiction_count": 1, "contradictions": [{"kind": "MODULAR_ARITHMETIC"}]},
            wall_ms=900.0,
        )
    kd_after_fails = spine.pre_turn_regulate("Compute 2^10 mod 17", domain="MATH_EXACT")["pid_kd"]
    assert 0.24 <= kd_after_fails < kd0

    # 2. Clean zero-loss turns gradually relax Kd back upward (never violating [0.24, 0.58])
    for i in range(6):
        spine.observe_turn_outcome(
            turn_sha=f"ok_sha_{i:04d}",
            domain="MATH_EXACT",
            prompt_snippet="Exact clean math",
            receipts=[{"organ": "Organ102_FormalProofKernel", "verifier_status": "EXACT_VERIFIED"}],
            claim_audit={"contradiction_count": 0, "contradictions": []},
            ttfv_ms=42.0,
            wall_ms=1200.0,
        )
    kd_relaxed = spine.pre_turn_regulate("Exact clean math", domain="MATH_EXACT")["pid_kd"]
    assert kd_after_fails < kd_relaxed <= 0.58

    # 3. Active Blind-Spot Immune Shield lowers effective_kd and boosts rescuing organs
    bs_curr = [
        {"target": "MODULAR_ARITHMETIC", "incidents": 5, "priority": "HIGH"},
        {"target": "ISOTOPE_MZ_CONTRADICTION", "incidents": 2, "priority": "MEDIUM"},
    ]
    reg_shield = spine.pre_turn_regulate(
        "Compute the quadratic residue and modular remainder of 2^10 mod 17",
        domain="MATH_EXACT",
        blind_spot_curriculum=bs_curr,
    )
    assert len(reg_shield["active_shields"]) >= 1
    assert reg_shield["effective_kd"] < reg_shield["pid_kd"]
    assert reg_shield["effective_kd"] >= 0.24
    assert len(reg_shield["shield_reminders"]) >= 1


def test_homeostatic_replicator_gains_and_organ68_anti_saturation(tmp_path: Path) -> None:
    spine = Organ104CyberneticControlSpine(store_path=tmp_path / "organ104_rep.json")

    # Give Organ102 spotless verified turns and Organ87 repeated failures/contradictions
    for i in range(5):
        spine.observe_turn_outcome(
            turn_sha=f"good_{i}",
            domain="SCIENCE",
            receipts=[{"organ": "Organ102_FormalProofKernel", "verifier_status": "EXACT_VERIFIED"}],
            claim_audit={"contradiction_count": 0},
            ttfv_ms=35.0,
            wall_ms=300.0,
        )
        spine.observe_turn_outcome(
            turn_sha=f"bad_{i}",
            domain="SCIENCE",
            receipts=[{"organ": "Organ87_VectorStudio", "verifier_status": "EXEC_FAIL"}],
            claim_audit={"contradiction_count": 1},
            wall_ms=4000.0,
        )
    sn = spine.snapshot()
    assert 0.96 <= sn["organ_gain_mean"] <= 1.04
    assert sn["organ_gain_std"] > 0.05
    assert sn["organ_gains"]["Organ102_FormalProofKernel"] > sn["organ_gains"]["Organ87_VectorStudio"]
    assert all(0.65 <= g <= 1.40 for g in sn["organ_gains"].values())

    # Organ 68 anti-saturation: legacy flat 1.25 weights MUST re-normalize away from flat 1.25!
    p68 = tmp_path / "organ68_legacy.json"
    p68.write_text(
        '{"turns_observed": 50, "routing_weights": {"A": 1.25, "B": 1.25}, '
        '"organ_efficiency": {"A": {"fires": 20, "useful": 20, "penalties": 0}, '
        '"B": {"fires": 20, "useful": 8, "penalties": 12}}}',
        encoding="utf-8",
    )
    o68 = Organ68RoutingMetaObserver(state_path=p68)
    assert o68.routing_weights["A"] > o68.routing_weights["B"]
    assert not all(abs(v - 1.25) < 1e-3 for v in o68.routing_weights.values())


def test_three_factor_delayed_human_neuromodulation_and_budget_compression(tmp_path: Path) -> None:
    spine = Organ104CyberneticControlSpine(store_path=tmp_path / "organ104_3f.json")
    bionet = Organ103BioAutonomicNetwork(store_path=tmp_path / "organ103_3f.json")

    turn_sha = "abcdef0123456789"
    spine.observe_turn_outcome(
        turn_sha=turn_sha,
        domain="SCIENCE",
        prompt_snippet="Audit neutral 15N4 in Paul trap",
        receipts=[
            {"organ": "Organ97_ForensicPeerReviewer", "verifier_status": "EXACT_VERIFIED"},
            {"organ": "Organ102_FormalProofKernel", "verifier_status": "EXACT_VERIFIED"},
        ],
        reflex_arcs=[
            {
                "src_organ": "Organ97_ForensicPeerReviewer",
                "dst_organ": "Organ102_FormalProofKernel",
                "cytokine": "NEUTRAL_PAUL_TRAP",
                "verifier_status": "EXACT_VERIFIED",
            }
        ],
        claim_audit={"contradiction_count": 0},
        ttfv_ms=44.0,
        wall_ms=1800.0,
    )

    w_before = bionet.synergy["Organ97_ForensicPeerReviewer"]["Organ102_FormalProofKernel"]
    nm_pos = spine.apply_human_neuromodulation(
        "spot_on",
        turn_sha=turn_sha,
        domain="SCIENCE",
        bio_network=bionet,
    )
    assert nm_pos["ok"] is True and nm_pos["ripple"] == "ltp_emerald"
    w_after_pos = bionet.synergy["Organ97_ForensicPeerReviewer"]["Organ102_FormalProofKernel"]
    assert w_after_pos > w_before
    assert len(nm_pos["edges_sculpted"]) == 1

    # Delayed "check_organ" tightens Kd immediately and trims weight gently
    kd_before_chk = nm_pos["new_kd"]
    nm_chk = spine.apply_human_neuromodulation(
        "check_organ",
        turn_sha=turn_sha,
        domain="SCIENCE",
        bio_network=bionet,
    )
    assert nm_chk["ok"] is True and nm_chk["ripple"] == "recal_amber"
    assert nm_chk["new_kd"] < kd_before_chk
    w_after_chk = bionet.synergy["Organ97_ForensicPeerReviewer"]["Organ102_FormalProofKernel"]
    assert w_after_chk < w_after_pos

    # Reflex-aware thinking budget compression trims auto budget while preserving explicit deep mode
    c_auto = spine.compress_budget_if_verified(
        reasoning_budget=512,
        thinking_mode="auto",
        hop0_verified=True,
        reflex_verified_count=2,
        has_formal_or_inverse_receipt=True,
    )
    assert c_auto["compressed"] is True and c_auto["new_budget"] <= 96 and c_auto["tokens_saved"] >= 400

    c_deep = spine.compress_budget_if_verified(
        reasoning_budget=1024,
        thinking_mode="deep",
        hop0_verified=True,
        reflex_verified_count=2,
        has_formal_or_inverse_receipt=True,
    )
    assert c_deep["compressed"] is False and c_deep["new_budget"] == 1024


def test_v75_ui_cybernetic_wiring_and_zero_ai_dashes() -> None:
    files = [
        REPO_ROOT / "symbioteos" / "core" / "organ104_cybernetic_spine.py",
        REPO_ROOT / "symbioteos" / "portal" / "organism3d.js",
        REPO_ROOT / "symbioteos" / "portal" / "app.js",
        REPO_ROOT / "symbioteos" / "portal" / "scidash.js",
        REPO_ROOT / "symbioteos" / "portal" / "index.html",
    ]
    idx_txt = files[-1].read_text(encoding="utf-8")
    assert len(idx_txt.splitlines()) < 1000
    assert "v75.0" in idx_txt and "<code>xray-diff</code>" in idx_txt

    assert "triggerCyberneticNeuromod" in files[1].read_text(encoding="utf-8")
    assert "Organ104_CyberneticControlSpine" in files[1].read_text(encoding="utf-8")
    assert "ev === 'cybernetic_pulse'" in files[2].read_text(encoding="utf-8")
    assert "renderCyberneticCard" in files[3].read_text(encoding="utf-8")

    for p in files:
        txt = p.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash found in {p}"
        assert ("&" + "mdash;") not in txt and ("&" + "ndash;") not in txt, f"HTML dash entity found in {p}"
