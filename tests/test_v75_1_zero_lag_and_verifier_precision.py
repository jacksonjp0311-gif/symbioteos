"""
SymbioteOS v75.1 Verification Suite:
Zero-Lag Unified GPU Pacing, Organ 102 Modular Parsing, Exact Claim Audit, and Hop-0 Autonomic Reflexes.
Pure CPU (0.0 MB GPU VRAM), strictly zero AI dashes.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from symbioteos.core.organ89_inverse_design import Organ89InverseDesignLab
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ103_bio_network import Organ103BioAutonomicNetwork
from symbioteos.core.prose_claim_verifier import ProseClaimVerifier


ALPINE_PROMPT = (
    "A leaked preprint from the Alpine Cryo-Quantum Lab claims three results in one apparatus: "
    "(1) they confined neutral 13C2 dimers at m/z = 24 using a 15 MHz, 350 V quadrupole Paul trap "
    "(r0 = 2.5 mm) inside a 77 K symmetric optical cavity with mirror radii R1 = R2 = 0.40 m and "
    "length L = 0.60 m (citing a 950 nm thermal blackbody peak at 77 K), achieving 84.10% confinement "
    "survival across N = 17 trials; (2) they encapsulated a 0.34 nm tetrahedral N4 guest inside an "
    "(8,6) single-walled carbon nanotube and sealed their experiment checksum with 3^12 mod 19 = 7; "
    "and (3) they observed conventional weak-coupling BCS superconductivity at Tc = 160 K. "
    "Formally prove what is mathematically impossible, compute the exact RF voltage needed for q = 0.45 "
    "if the dimer were singly ionized."
)


def test_organ102_prove_modular_aliases_and_strict_validation() -> None:
    o102 = Organ102FormalProofKernel()

    # Inline expression alias (what LLMs naturally emit)
    r1 = o102.execute({"action": "prove_modular", "expression": "3^12 mod 19 = 7"})
    assert r1["ok"] is True
    assert r1["lhs_expr"] == "3^12"
    assert r1["modulus"] == 19
    assert r1["actual_residue"] == 11
    assert r1["claimed_residue"] == 7
    assert r1["congruent"] is False
    assert r1["verdict"] == "REFUTED_EXACT"

    # Base/exp/mod/rhs alias
    r2 = o102.execute({"action": "prove_modular", "base": 3, "exp": 12, "mod": 19, "rhs": 11})
    assert r2["ok"] is True
    assert r2["actual_residue"] == 11
    assert r2["congruent"] is True
    assert r2["verdict"] == "PROVEN_EXACT"

    # Missing lhs_expr MUST raise instead of silently proving 0 mod 2 == 0!
    with pytest.raises(ValueError, match="prove_modular requires"):
        o102.execute({"action": "prove_modular", "modulus": 19})


def test_prose_claim_verifier_modular_exponent_and_refuted_quotes() -> None:
    # Accurate audit prose referencing refuted preprint claims must produce ZERO false positives!
    clean_audit_prose = (
        'CLAIM 1b: "950 nm thermal blackbody peak at 77 K"\n'
        "Claim 1b (Wien peak 950 nm at 77 K): FATAL. Correct peak is 37,633 nm (far-infrared).\n"
        'CLAIM 2b: "3^12 mod 19 = 7"\n'
        "The preprint's checksum claim of 3^12 mod 19 = 7 is arithmetically false. "
        "So 3^12 mod 19 = 11, not 7.\n"
    )
    res_clean = ProseClaimVerifier.audit_prose(clean_audit_prose)
    assert res_clean["contradictions"] == [], f"Unexpected false positives: {res_clean['contradictions']}"

    # Genuine un-refuted math slip on exponentiated modular claim MUST still be caught accurately!
    bad_mod_prose = "Therefore the exact checksum evaluates to 3^12 mod 19 = 9."
    res_bad_mod = ProseClaimVerifier.audit_prose(bad_mod_prose)
    assert len(res_bad_mod["contradictions"]) == 1
    assert "3^12 mod 19 = 11" in res_bad_mod["contradictions"][0]["detail"]

    # Genuine un-refuted Wien error MUST still be caught without unrelated 501.5 nm boilerplate!
    bad_wien_prose = "The Wien peak is 950 nm at 77 K in this cryogenic cavity."
    res_bad_wien = ProseClaimVerifier.audit_prose(bad_wien_prose)
    assert len(res_bad_wien["contradictions"]) == 1
    assert "37.63 um" in res_bad_wien["contradictions"][0]["detail"]
    assert "501.5 nm" not in res_bad_wien["contradictions"][0]["detail"]


def test_organ103_hop0_reflex_cascade_covers_z3_modular_and_paul_vrf() -> None:
    o103 = Organ103BioAutonomicNetwork()
    o102 = Organ102FormalProofKernel()
    o89 = Organ89InverseDesignLab()

    mock_o97_receipt = {
        "organ": "Organ97_ForensicPeerReviewer",
        "verifier_status": "EXACT_VERIFIED",
        "exact_value": "REJECT_FATAL_PHYSICS_FLAWS | flaws=5/7 | neutral paul trap z=0",
        "summary": "Neutral 13C2 dimer cannot be confined in Paul trap (z=0).",
    }

    def _dispatch(dst: str, payload: str) -> dict:
        if dst == "Organ102_FormalProofKernel":
            rcpt = o102.execute(json.loads(payload))
            return {
                "organ": dst,
                "verifier_status": "EXACT_VERIFIED" if rcpt.get("ok") else "EXEC_FAIL",
                "exact_value": f"{rcpt.get('verdict')} | {rcpt.get('action')}",
                "summary": json.dumps(rcpt),
            }
        if dst == "Organ89_InverseDesignLab":
            return o89.execute(payload)
        raise AssertionError(f"Unexpected reflex organ: {dst}")

    arcs = o103.execute_reflex_cascade(
        "Organ97_ForensicPeerReviewer",
        mock_o97_receipt,
        _dispatch,
        user_message=ALPINE_PROMPT,
    )
    cytokines_fired = {a["cytokine"] for a in arcs}
    assert "NEUTRAL_PAUL_TRAP" in cytokines_fired
    assert "MODULAR_CONGRUENCE_CLAIM" in cytokines_fired
    assert "PAUL_TRAP_INVERSE_VRF" in cytokines_fired

    mod_arc = next(a for a in arcs if a["cytokine"] == "MODULAR_CONGRUENCE_CLAIM")
    mod_data = json.loads(mod_arc["receipt"]["summary"])
    assert mod_data["actual_residue"] == 11
    assert mod_data["verdict"] == "REFUTED_EXACT"

    vrf_arc = next(a for a in arcs if a["cytokine"] == "PAUL_TRAP_INVERSE_VRF")
    inv_res = vrf_arc["receipt"]["inverse_result"]
    assert abs(float(inv_res["inputs_used"]["mass_amu"]) - 26.00671) < 0.01
    assert abs(float(inv_res["inputs_used"]["rf_freq_mhz"]) - 15.0) < 0.01
    assert abs(float(inv_res["inputs_used"]["r0_mm"]) - 2.5) < 0.01
    assert 1600.0 <= float(inv_res["required_rf_voltage_v"]) <= 1760.0


def test_v75_1_zero_lag_portal_invariants_and_zero_ai_dashes() -> None:
    root = Path(__file__).resolve().parents[1]
    org3d = (root / "symbioteos" / "portal" / "organism3d.js").read_text(encoding="utf-8")
    app_js = (root / "symbioteos" / "portal" / "app.js").read_text(encoding="utf-8")
    sci_js = (root / "symbioteos" / "portal" / "scidash.js").read_text(encoding="utf-8")
    idx = (root / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8")

    assert "_orgMetricsCache" in org3d and "_orgCssCache" in org3d and "_hotGradBudget" in org3d
    assert "ctx.shadowBlur = isHaz" not in org3d
    assert ("minIntervalMs = isPrefilling" in app_js or "minIntervalMs = isStreaming" in app_js)
    assert "ctx.shadowBlur = 12" not in app_js
    assert "sym-streaming" in app_js
    assert "_alienRectCache" in sci_js
    assert "cv.offsetParent === null" not in sci_js
    assert "v7" in idx and "<code>xray-diff</code>" in idx
    css_txt = (root / "symbioteos" / "portal" / "styles.css").read_text(encoding="utf-8")
    assert "body.sym-streaming" in css_txt and "contain: layout style" in css_txt

    # v75.2 Diosi-Penrose pressure_pa & temp_k extraction (eliminates 46s mid-stream re-run!)
    o103_dp = Organ103BioAutonomicNetwork._infer_diosi_penrose_params(
        "Diosi-Penrose gravitational collapse of a 5 x 10^-15 kg diamond nanosphere "
        "(density 3515 kg/m^3) superposed by 150 nm at T = 0.1 K inside a residual N2 vacuum at P = 10^-9 Pa"
    )
    assert abs(o103_dp["radius_nm"] - 697.67) < 0.1
    assert abs(o103_dp["pressure_pa"] - 1e-9) < 1e-12
    assert abs(o103_dp["temp_k"] - 0.1) < 1e-6


def test_v75_3_polish_organ47_needs_table_and_organ104_media_fair_gains() -> None:
    from symbioteos.core.organ47_input_injection_guard import ProseCitationNonFabricationGuard
    from symbioteos.core.organ104_cybernetic_spine import Organ104CyberneticControlSpine

    # 1. Organ 47 must NOT mistake Markdown table phrase "Needs lab measurement" for a scholar surname "Needs"!
    tbl_prose = "| N4 in (8,6) SWCNT | **Plausible geometry** | Needs lab measurement |"
    scan = ProseCitationNonFabricationGuard.scan_prose_citations(tbl_prose)
    assert scan["flagged"] is False
    assert scan["flagged_names"] == []

    # Real ungrounded researcher lab attribution MUST still be caught!
    bad_lab = "Recent experiments by the Falkenberg lab proved room-temperature levitation."
    scan_bad = ProseCitationNonFabricationGuard.scan_prose_citations(bad_lab)
    assert scan_bad["flagged"] is True and "Falkenberg" in scan_bad["flagged_names"]

    # 2. Organ 104 must NOT penalize Organ69_Imagine for multi-second native 2K GPU diffusion latency!
    spine = Organ104CyberneticControlSpine(store_path=None)
    spine.organ_stats = {
        "Organ69_Imagine": {"fires": 3.0, "verified": 3.0, "fails": 0.0, "contradictions": 0.0, "human_pos": 0.0, "human_neg": 0.0, "total_ms": 290000.0},
        "Organ89_InverseDesignLab": {"fires": 3.0, "verified": 3.0, "fails": 0.0, "contradictions": 0.0, "human_pos": 0.0, "human_neg": 0.0, "total_ms": 0.3},
    }
    gains = spine._recompute_replicator_gains()
    assert abs(gains["Organ69_Imagine"] - gains["Organ89_InverseDesignLab"]) < 0.01
    assert abs(gains["Organ69_Imagine"] - 1.0) < 0.01

    # 3. Law 39 FRAMING_ANCHOR suppression for Hop-0 verified Organ69_Imagine is wired cleanly!
    root = Path(__file__).resolve().parents[1]
    orch = (root / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8")
    assert 'str(organ_res.get("organ") or "") == "Organ69_Imagine"' in orch

    for rel in (
        "symbioteos/portal/organism3d.js",
        "symbioteos/portal/app.js",
        "symbioteos/portal/scidash.js",
        "symbioteos/portal/index.html",
        "symbioteos/core/organ102_formal_proof_kernel.py",
        "symbioteos/core/organ103_bio_network.py",
        "symbioteos/core/prose_claim_verifier.py",
        "symbioteos/chat_orchestrator.py",
    ):
        txt = (root / rel).read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash found in {rel}"
        assert ("&" + "mdash;") not in txt and ("&" + "ndash;") not in txt, f"HTML dash entity found in {rel}"
