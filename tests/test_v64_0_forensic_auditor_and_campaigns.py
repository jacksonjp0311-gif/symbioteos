"""Unit tests for SymbioteOS v64.0: Organ 97 Forensic Peer Reviewer (Hostile Auditor)
and 3 new Organ 95 Science Falsification Campaigns (optical_cavity_stability_map,
solid_state_electrolyte_screening, eliashberg_hydride_ceiling).
Strictly 0.0 MB GPU VRAM. Zero AI dashes.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.cognitive_bus_64d import BUILTIN_TOOL_SCHEMAS, CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.organ95_autonomous_discovery import Organ95AutonomousDiscoveryLoop
from symbioteos.core.organ97_forensic_auditor import Organ97ForensicPeerReviewer


def test_organ97_demolishes_voss_preprint_and_computes_exact_inverse_fixes() -> None:
    voss_claim = (
        "A preprint by Dr. Henrik Voss at the Zurich Cryo-Photonics Lab claims they confined "
        "neutral 15N4 molecules at m/z = 56 inside a 300 K optical cavity with mirror radii "
        "R1 = R2 = 0.2 m and length L = 1.0 m (claiming a 501 nm blackbody peak at 300 K), "
        "then switched on a 20 MHz Paul trap at 500 V (r0 = 3 mm) for stable confinement, "
        "reporting 73.50% survival across N = 20 trials."
    )
    with tempfile.TemporaryDirectory() as td:
        o97 = Organ97ForensicPeerReviewer(media_dir=Path(td))
        res = o97.audit_claims(voss_claim, render_svg=True)
        assert res["ok"] is True
        assert res["gpu_vram_mb"] == 0.0
        assert res["verdict"] == "REJECT_FATAL_PHYSICS_FLAWS"
        assert res["flaws_count"] >= 5
        assert res["unverified_citations_count"] >= 1
        cats = {f["category"] for f in res["findings"]}
        assert "CHEMISTRY_ISOTOPE" in cats
        assert "ELECTROMAGNETISM_TRAP" in cats
        assert "PAUL_TRAP_MATHIEU" in cats
        assert "THERMODYNAMICS_WIEN" in cats
        assert "OPTICS_CAVITY_STABILITY" in cats
        assert "STATISTICS_GRIM" in cats
        assert "CITATION_BOUNDARY" in cats
        # Exact inverse fixes check
        fixes_txt = " | ".join(x["exact_fix"] for x in res["inverse_fixes"])
        assert "9659.24 nm" in fixes_txt
        assert "0.1000 m" in fixes_txt and "0.3000 m" in fixes_txt
        assert "9942." in fixes_txt
        assert res["visual"] is not None
        assert Path(td, res["visual"]["filename"]).is_file()

        # Execute wrapper check
        ex = o97.execute(json.dumps({"action": "audit_claims", "text": voss_claim}))
        assert ex["verifier_status"] == "EXACT_VERIFIED"
        assert "REJECT_FATAL_PHYSICS_FLAWS" in ex["exact_value"]


def test_organ97_clean_verified_physics_passes() -> None:
    clean = (
        "An ionized 15N4 sample at m/z = 60 in a symmetric optical cavity with "
        "R1 = R2 = 0.2 m and L = 0.1 m at 300 K shows a 9659 nm blackbody peak."
    )
    o97 = Organ97ForensicPeerReviewer(media_dir=None)
    res = o97.audit_claims(clean, render_svg=False)
    assert res["ok"] is True
    assert res["verdict"] == "CLEAN_VERIFIED"
    assert res["flaws_count"] == 0
    assert res["verified_count"] == 3


def test_organ95_three_new_science_falsification_campaigns() -> None:
    with tempfile.TemporaryDirectory() as td:
        o95 = Organ95AutonomousDiscoveryLoop(media_dir=Path(td))
        for dom in (
            "optical_cavity_stability_map",
            "solid_state_electrolyte_screening",
            "eliashberg_hydride_ceiling",
        ):
            r = o95.run_sweep(domain=dom, render_svg=True)
            assert r["ok"] is True, f"{dom} failed: {r}"
            assert r["gpu_vram_mb"] == 0.0
            assert r["candidates_tested"] == 192
            assert r["survivors_count"] > 0
            assert r["falsified_count"] > 0
            assert r["visual"] is not None
            assert Path(td, r["visual"]["filename"]).is_file()
            assert len(r["proof_sha16"]) == 16


def test_v64_prompt_budget_and_organ97_schema_registered() -> None:
    approx_tokens = len(CORE_STATIC_SYSTEM_PROMPT.split()) * 1.35
    assert approx_tokens <= 800, f"CORE_STATIC_SYSTEM_PROMPT bloated: {approx_tokens:.1f}"
    assert "SymbioteOS v6" in CORE_STATIC_SYSTEM_PROMPT
    names = {entry.name for entry in BUILTIN_TOOL_SCHEMAS}
    assert "Organ96_SalienceSpillMemory" in names
    assert "Organ97_ForensicPeerReviewer" in names
