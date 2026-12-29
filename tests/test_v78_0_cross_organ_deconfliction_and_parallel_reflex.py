"""
SymbioteOS v78.0 Verification Suite: Cross-Organ Deconfliction & Parallel Nervous System
========================================================================================
Pure-CPU verification (0.0 MB GPU VRAM, strictly zero AI dashes):
  1. Single-Source-of-Truth IUPAC Unification: Organ 97 delegates multi-isotope parsing
     (13C15N, 13C18O, 2H218O) to Organ 73 so Organ 97 and Organ 89 agree on V_RF (1319.97 V).
  2. Hodge-Helmholtz Cross-Organ Conflict Arbitrator: detects synthetic inter-organ
     numerical divergence, computes positive conflict energy, and dispatches a tie-breaker
     returning CONSENSUS_RECONCILED.
  3. Parallel Tri-Substrate Reflex Cascade: executes sibling read-only reflex plans
     concurrently across CPU worker threads (faster than sequential sum).
  4. Direct Multi-Domain Cytokines: Simpson's Paradox integer strata auto-fire Organ 77
     without requiring Organ 96; Bell-CHSH triggers Organ 75.
  5. Organ 46 Cellular Sheaf integrity_LW calibration: benign topic shifts stay calm while
     true negative-margin / wire-hijack alerts still spike into H1_OBSTRUCTION.
"""
from __future__ import annotations

import os
import time
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.organ46_cellular_sheaf import CellularSheafConsensusEngine
from symbioteos.core.organ89_inverse_design import Organ89InverseDesignLab
from symbioteos.core.organ97_forensic_auditor import Organ97ForensicPeerReviewer
from symbioteos.core.organ103_bio_network import Organ103BioAutonomicNetwork

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_v78_organ97_unified_organ73_multi_isotope_matches_organ89() -> None:
    heidelberg = (
        "A leaked preprint claims they confined neutral 13C15N molecules at m/z = 26 using a "
        "16 MHz, 380 V quadrupole Paul trap (r0 = 2.0 mm) inside a 90 K symmetric optical cavity "
        "with R1 = R2 = 0.35 m and L = 0.50 m (citing an 880 nm blackbody peak at 90 K), "
        "achieving 73.50% survival across N = 17 trials."
    )
    o97 = Organ97ForensicPeerReviewer()
    res97 = o97.audit_claims(heidelberg, render_svg=False)
    assert res97["ok"] is True

    # Must detect 13C15N exact mass 28.003464 Da (NOT 60.000436 Da!)
    chem_f = [f for f in res97["findings"] if f["category"] == "CHEMISTRY_ISOTOPE"]
    assert len(chem_f) == 1
    assert "28.003464 Da" in chem_f[0]["computed"]

    # Inverse V_RF fix in Organ 97 must match Organ 89 (~1319.97 V) within 0.5 V!
    vrf_fix = [fx for fx in res97["inverse_fixes"] if "Paul trap V_RF" in fx["target"]]
    assert len(vrf_fix) == 1
    assert "1319.97 V" in vrf_fix[0]["exact_fix"]

    o89 = Organ89InverseDesignLab()
    p89 = Organ103BioAutonomicNetwork._infer_paul_trap_params(heidelberg + " compute RF voltage for q = 0.45")
    res89 = o89.invert_paul_trap(
        charge_e=1,
        mass_amu=p89["mass_amu"],
        rf_freq_mhz=p89["rf_freq_mhz"],
        r0_mm=p89["r0_mm"],
        target_q=p89["target_q"],
    )
    assert abs(res89["required_rf_voltage_v"] - 1319.97) < 0.25


def test_v78_hodge_helmholtz_conflict_arbitrator_resolves_disagreement() -> None:
    bionet = Organ103BioAutonomicNetwork()
    o89 = Organ89InverseDesignLab()

    # Simulate legacy Organ 97 (2828 V) conflicting with Organ 89 (1319.97 V)
    receipts = [
        {
            "organ": "Organ97_ForensicPeerReviewer",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": "V_RF = 2828.0 V",
            "summary": "Paul trap V_RF = 2828.0 V for m=60.0004 Da",
        },
        {
            "organ": "Organ89_InverseDesignLab",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": '{"required_rf_voltage_v": 1319.97}',
            "summary": "Exact required_rf_voltage_v: 1319.97 V for m=28.003464 Da",
        },
    ]

    def _mock_dispatch(dst: str, payload: str) -> dict:
        if dst == "Organ89_InverseDesignLab":
            return o89.execute(payload)
        return {"organ": dst, "verifier_status": "EXACT_VERIFIED", "exact_value": "28.003464 Da", "summary": "exact=28.003464 Da"}

    arb = bionet.arbitrate_receipt_conflicts(
        receipts,
        _mock_dispatch,
        user_message="13C15N in 16 MHz Paul trap r0 = 2.0 mm q = 0.45",
    )
    assert arb["conflict_detected"] is True
    assert arb["verdict"] == "CONSENSUS_RECONCILED"
    assert arb["conflict_energy"] > 0.25
    assert any(r["quantity"] == "rf_voltage_v" and "1319.97" in r["resolved_exact_value"] for r in arb["resolutions"])


def test_v78_parallel_reflex_cascade_and_direct_simpson_chsh_cytokines() -> None:
    bionet = Organ103BioAutonomicNetwork()
    prompt = (
        "Neutral 13C15N Paul trap at 16 MHz r0 = 2.0 mm, compute RF voltage for q = 0.45, "
        "verify 13^11 mod 31 = 19, and audit Bell-CHSH inequality."
    )
    mock_src = {
        "organ": "Organ97_ForensicPeerReviewer",
        "verifier_status": "EXACT_VERIFIED",
        "exact_value": "neutral z=0 Paul trap impossible",
        "summary": "Neutral species z=0 in Paul trap cannot be confined.",
    }

    def _slow_dispatch(dst: str, payload: str) -> dict:
        time.sleep(0.045)
        return {"organ": dst, "verifier_status": "EXACT_VERIFIED", "exact_value": f"{dst}_ok", "summary": f"{dst} ok"}

    t0 = time.perf_counter()
    arcs = bionet.execute_reflex_cascade(
        "Organ97_ForensicPeerReviewer",
        mock_src,
        _slow_dispatch,
        user_message=prompt,
        max_budget_ms=500.0,
    )
    wall_ms = (time.perf_counter() - t0) * 1000.0
    assert len(arcs) >= 3
    assert any(a.get("parallel_batch_size", 1) >= 2 for a in arcs)
    # 3 arcs x 45ms sequentially would be >= 135ms; parallel execution finishes well under 120ms!
    assert wall_ms < 125.0, f"Parallel reflex cascade too slow: {wall_ms:.1f}ms"

    # Direct Simpson's Paradox detection without Organ 96 + exact integer strata extraction
    simp_prompt = (
        "Audit cryo-stabilizer trial where Method X succeeded 42/50 times in quiet runs and "
        "18/100 times in noisy runs (40.0% overall), while Method Y succeeded 78/100 times "
        "in quiet runs and 6/50 times in noisy runs (56.0% overall), concluding Method Y is causally superior."
    )
    cy = bionet.extract_cytokines(
        {"organ": "Organ89_InverseDesignLab", "verifier_status": "EXACT_VERIFIED", "exact_value": "ok", "summary": "ok"},
        user_message=simp_prompt,
    )
    assert "SIMPSON_PARADOX_DETECTED" in cy
    payload = bionet._build_simpson_payload(simp_prompt)
    assert payload["action"] == "causal_dag"
    assert len(payload.get("strata") or []) == 2
    assert payload["strata"][0]["y_t1"] == 42 and payload["strata"][0]["n_t1"] == 50
    assert payload["strata"][1]["y_t0"] == 6 and payload["strata"][1]["n_t0"] == 50


def test_v78_organ46_sheaf_calibration_and_manifest_zero_dashes() -> None:
    sheaf = CellularSheafConsensusEngine()
    # Benign topic jump (lookahead_dir_alert=True, wire_hijack=False, positive margin) -> stays HARMONIC_CONSENSUS!
    r_benign = sheaf.evaluate(
        qwen_open_p=0.88,
        law26_margin=0.10,
        wire_hijack=False,
        wire_conformal_p=0.65,
        mamba_open_p=0.85,
        ssm_shift=0.18,
        mamba_eff_conf=0.82,
        hyp_q_depth=0.65,
        hyp_m_depth=0.70,
        lookahead_open_p=0.84,
        lookahead_pred_margin=0.08,
        lookahead_dir_alert=True,
        js_bits=0.01,
    )
    assert r_benign["verdict"] == "HARMONIC_CONSENSUS"

    # Genuine hijack + negative margin alert still triggers H1_OBSTRUCTION cleanly!
    r_hijack = sheaf.evaluate(
        qwen_open_p=0.90,
        law26_margin=0.12,
        wire_hijack=True,
        wire_conformal_p=0.001,
        mamba_open_p=0.15,
        ssm_shift=0.82,
        mamba_eff_conf=0.88,
        hyp_q_depth=0.60,
        hyp_m_depth=2.40,
        hyp_relation="ORTHOGONAL_BRANCHES",
        hyp_cones_agree=False,
        lookahead_open_p=0.10,
        lookahead_pred_margin=-0.12,
        lookahead_dir_alert=True,
        js_bits=0.001,
    )
    assert r_hijack["verdict"] == "H1_OBSTRUCTION"

    assert ("Organs 1-108" in CORE_STATIC_SYSTEM_PROMPT) or ("Organs 1-109" in CORE_STATIC_SYSTEM_PROMPT) or ("Organs 1-111" in CORE_STATIC_SYSTEM_PROMPT)
    assert "O103" in CORE_STATIC_SYSTEM_PROMPT
    assert "O105" in CORE_STATIC_SYSTEM_PROMPT

    for rel in (
        "symbioteos/core/organ97_forensic_auditor.py",
        "symbioteos/core/organ46_cellular_sheaf.py",
        "symbioteos/core/organ103_bio_network.py",
        "symbioteos/core/cognitive_bus_64d.py",
        "symbioteos/chat_orchestrator.py",
    ):
        txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash found in {rel}"
        assert ("&" + "mdash;") not in txt and ("&" + "ndash;") not in txt, f"HTML dash found in {rel}"
