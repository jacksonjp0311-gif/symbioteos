"""
SymbioteOS v61.0 Unit Tests: Organ 95 Autonomous Evolutionary Falsification Loop
(with Organ 78 Exclusion Memory sealing + Phase Map SVG) and Hostile Peer-Review Council.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.hostile_peer_review import HostilePeerReviewCouncil
from symbioteos.core.organ78_falsification_isomorphism import Organ78FalsificationIsomorphism
from symbioteos.core.organ95_autonomous_discovery import Organ95AutonomousDiscoveryLoop


def test_organ95_all_four_autonomous_falsification_sweeps(tmp_path: Path):
    o78 = Organ78FalsificationIsomorphism(store_path=tmp_path / "exclusions.json")
    o95 = Organ95AutonomousDiscoveryLoop(media_dir=tmp_path, organ78_meta=o78)

    for dom in ("paul_trap_design", "csl_decoherence_window", "cnt_polynitrogen_confinement", "mems_casimir_safe_actuator"):
        rcpt = o95.execute(json.dumps({"domain": dom}))
        assert rcpt["verifier_status"] == "EXACT_VERIFIED"
        res = rcpt["discovery_loop_result"]
        assert res["candidates_tested"] >= 50
        assert res["survivors_count"] > 0
        assert res["falsified_count"] > 0
        assert res["exclusion_sealed_id"] is not None
        assert rcpt["visual"]["svg"].startswith("<svg ")

    assert o95.exclusions_sealed_total == 4
    assert o95.execute(json.dumps({"domain": "bogus_domain"}))["verifier_status"] == "EXEC_FAIL"


def test_hostile_peer_review_catches_default_bleed_and_1d_overclaim():
    bad_prose = (
        "Organ 84 confirmed a Wien peak at 501 nm corresponds to 300 K and 3.05 degrees through a 100 nm slit. "
        "Organ 86 verified a square-lattice phononic crystal gap of 7.38 THz."
    )
    receipts = [
        {
            "organ": "Organ84_OpticsPhotonics",
            "verifier_status": "EXACT_VERIFIED",
            "summary": "DEFAULTS_USED=['slit_width_um=20.0_um', 'blackbody_temp_k=5778.0_K_SUN_DEFAULT']",
        },
        {
            "organ": "Organ86_MaterialsLab",
            "verifier_status": "EXACT_VERIFIED",
            "summary": "model_assumptions: 1D diatomic chain phononic bandgap (7.38-11.27 THz)",
        },
    ]
    rev = HostilePeerReviewCouncil.audit_against_receipts(bad_prose, receipts)
    assert rev["ok"] is False
    kinds = {f["kind"] for f in rev["findings"]}
    assert "DEFAULT_TEMP_BLEED" in kinds
    assert "DEFAULT_SLIT_BLEED" in kinds
    assert "MODEL_DIMENSIONALITY_OVERCLAIM" in kinds

    # Clean prose passes cleanly
    clean_rev = HostilePeerReviewCouncil.audit_against_receipts(
        "Organ 84 default 5778 K solar Wien peak is 501.5 nm; for 300 K the Wien peak is 9.66 um. Organ 86 computed a 1D diatomic chain.",
        receipts,
    )
    assert clean_rev["ok"] is True
