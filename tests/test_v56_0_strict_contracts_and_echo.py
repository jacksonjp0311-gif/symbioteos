"""
SymbioteOS v56.0 Unit Tests: Strict Typed Physics Contracts, Parameter-Echo Firewall,
Check #11 Exponent/Wien Drift Guard, and Organ 47 Lab/Group Citation Guard.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.organ47_input_injection_guard import ProseCitationNonFabricationGuard
from symbioteos.core.organ51_cymatics import Organ51CymaticsEngine
from symbioteos.core.organ75_quantum_lab import Organ75QuantumLab
from symbioteos.core.organ79_math_analysis import Organ79MathAnalysis
from symbioteos.core.organ80_stats_lab import Organ80StatsLab
from symbioteos.core.organ81_sacred_geometry import Organ81SacredGeometry
from symbioteos.core.organ82_physics_lab import Organ82PhysicsLab
from symbioteos.core.organ83_signals_control import Organ83SignalsControl
from symbioteos.core.organ84_optics_photonics import Organ84OpticsPhotonics
from symbioteos.core.organ85_astrophysics import Organ85Astrophysics
from symbioteos.core.organ86_materials_lab import Organ86MaterialsLab
from symbioteos.core.organ88_neuro_lab import Organ88NeuroLab
from symbioteos.core.prose_claim_verifier import ProseClaimVerifier


def test_zero_silent_fallbacks_across_scientific_organs(tmp_path: Path):
    # Organ 75 must reject migdal_eliashberg instead of silently running Bell CHSH
    r75 = Organ75QuantumLab(media_dir=tmp_path).execute(json.dumps({"action": "migdal_eliashberg"}))
    assert r75["verifier_status"] == "EXEC_FAIL"
    assert "Valid actions" in r75["summary"]

    # Organ 82 must reject unknown action instead of silently returning Pendulum
    r82 = Organ82PhysicsLab().execute(json.dumps({"action": "string_theory_landscape"}))
    assert r82["verifier_status"] == "EXEC_FAIL"

    # Organ 84 must route abcd_cavity_stability cleanly to cavity AND reject bogus actions
    o84 = Organ84OpticsPhotonics()
    r84_ok = o84.execute(json.dumps({"action": "abcd_cavity_stability", "R1": 0.2, "R2": 0.2, "L": 1.0}))
    assert r84_ok["verifier_status"] == "EXACT_VERIFIED"
    assert r84_ok["optics_result"]["action"] == "cavity"
    assert r84_ok["optics_result"]["cavity_stable"] is False
    r84_bad = o84.execute(json.dumps({"action": "warp_lens"}))
    assert r84_bad["verifier_status"] == "EXEC_FAIL"

    # Organ 51, 79, 80, 81, 83, 85, 86, 88 reject bogus actions
    assert Organ51CymaticsEngine().execute_cymatics_lab(json.dumps({"action": "bogus_wave"}), out_dir=tmp_path)["verifier_status"] == "EXEC_FAIL"
    assert Organ79MathAnalysis(media_dir=tmp_path).execute(json.dumps({"action": "bogus_math"}))["verifier_status"] == "EXEC_FAIL"
    assert Organ80StatsLab(media_dir=tmp_path).execute(json.dumps({"action": "bogus_stat"}))["verifier_status"] == "EXEC_FAIL"
    assert Organ81SacredGeometry(media_dir=tmp_path).execute(json.dumps({"action": "bogus_geo"}))["verifier_status"] == "EXEC_FAIL"
    assert Organ83SignalsControl(media_dir=tmp_path).execute(json.dumps({"action": "bogus_sig"}))["verifier_status"] == "EXEC_FAIL"
    assert Organ85Astrophysics().execute(json.dumps({"action": "bogus_astro"}))["verifier_status"] == "EXEC_FAIL"
    assert Organ86MaterialsLab(media_dir=tmp_path).execute(json.dumps({"action": "bogus_mat"}))["verifier_status"] == "EXEC_FAIL"
    assert Organ88NeuroLab(media_dir=tmp_path).execute(json.dumps({"action": "bogus_neuro"}))["verifier_status"] == "EXEC_FAIL"


def test_parameter_echo_and_model_assumptions():
    # Organ 84 must explicitly warn when solar blackbody_temp_k=5778.0 K default is applied
    r84 = Organ84OpticsPhotonics().execute(json.dumps({"action": "laser_diffraction", "wavelength_nm": 1064}))
    assert r84["verifier_status"] == "EXACT_VERIFIED"
    assert "blackbody_temp_k=5778.0_K_SUN_DEFAULT" in r84["optics_result"]["defaults_used"]
    assert "DEFAULTS_USED" in r84["summary"]

    # Organ 86 must echo 1D diatomic model assumption explicitly
    r86 = Organ86MaterialsLab().execute(json.dumps({"action": "mechanics_bcs", "tc_k": 300.0}))
    assert r86["verifier_status"] == "EXACT_VERIFIED"
    assert abs(r86["materials_result"]["bcs_2delta_gap_mev"] - 91.206) < 0.1
    assert "1D diatomic" in r86["materials_result"]["model_assumptions"]


def test_check11_exponent_and_wien_drift_plus_lab_citation_guard():
    bad_exp = "The classical half-life at 300 K is 10^(2.12 x 10^13) seconds."
    a1 = ProseClaimVerifier.audit_prose(bad_exp)
    assert any(c["kind"] == "EXPONENT_OR_DEFAULT_DRIFT" for c in a1["contradictions"])

    bad_wien = "The residual Wien peak at 501 nm corresponds to 300 K thermal radiation."
    a2 = ProseClaimVerifier.audit_prose(bad_wien)
    assert any(c["kind"] == "EXPONENT_OR_DEFAULT_DRIFT" for c in a2["contradictions"])

    good_wien = "The Wien peak at 9.66 um corresponds to 300 K thermal radiation."
    a3 = ProseClaimVerifier.audit_prose(good_wien)
    assert not any(c["kind"] == "EXPONENT_OR_DEFAULT_DRIFT" for c in a3["contradictions"])

    # Organ 47 catches ungrounded lab/group attributions while allowing Point group / Control group
    c_bad = ProseCitationNonFabricationGuard.scan_prose_citations(
        "Several groups (notably the Sellick and Fung labs) proved this theorem."
    )
    assert c_bad["flagged"] is True
    assert "Sellick" in c_bad["flagged_names"] or "Fung" in c_bad["flagged_names"]

    c_ok = ProseCitationNonFabricationGuard.scan_prose_citations(
        "The Point group is D4 and the Control group showed zero drift."
    )
    assert c_ok["flagged"] is False
