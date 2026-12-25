"""
SymbioteOS v58.0 Unit Tests: Organ 90 NanoTechLab, Organ 91 FrontierTechLab,
8-Pack NPU Science Vault, and 26-Bridge Isomorphism Atlas.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.organ78_falsification_isomorphism import ISOMORPHISM_ATLAS, Organ78FalsificationIsomorphism
from symbioteos.core.organ90_nanotech_lab import Organ90NanoTechLab
from symbioteos.core.organ91_frontier_tech import Organ91FrontierTechLab
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS


def test_organ90_nanotech_all_four_actions(tmp_path: Path):
    o90 = Organ90NanoTechLab(media_dir=tmp_path)
    # 1. CdSe Quantum Dot Brus shift
    r_qd = o90.execute(json.dumps({"action": "quantum_dot", "material": "cdse", "radius_nm": 2.5}))
    assert r_qd["verifier_status"] == "EXACT_VERIFIED"
    qd = r_qd["nano_result"]
    assert qd["confined_bandgap_ev"] > qd["bulk_bandgap_ev"]
    assert 400.0 < qd["emission_wavelength_nm"] < 700.0
    assert r_qd["visual"]["svg"].startswith("<svg ")

    # 2. Carbon Nanotube chirality: (10, 10) armchair metallic vs (10, 0) zigzag semiconducting
    r_cnt_m = o90.execute(json.dumps({"action": "cnt_chirality", "n": 10, "m": 10, "guest_diam_nm": 0.32}))
    assert r_cnt_m["verifier_status"] == "EXACT_VERIFIED"
    assert r_cnt_m["nano_result"]["electronic_type"] == "metallic"
    assert abs(r_cnt_m["nano_result"]["diameter_nm"] - 1.356) < 0.02
    assert r_cnt_m["nano_result"]["guest_fit"]["fits_cleanly"] is True

    r_cnt_s = o90.execute(json.dumps({"action": "cnt_chirality", "n": 10, "m": 0}))
    assert r_cnt_s["nano_result"]["electronic_type"] == "semiconducting"
    assert r_cnt_s["nano_result"]["bandgap_ev"] > 0.8

    # 3. Casimir + MEMS pull-in
    r_cas = o90.execute(json.dumps({"action": "casimir_vdw", "gap_nm": 100.0, "area_um2": 100.0, "spring_k_n_m": 1.0, "applied_voltage_v": 0.5}))
    assert r_cas["verifier_status"] == "EXACT_VERIFIED"
    assert abs(r_cas["nano_result"]["casimir_pressure_pa"] - 13.0) < 0.2
    assert r_cas["nano_result"]["mems_pull_in_voltage_v"] > 0.5

    # 4. Nanopore + Coulomb blockade
    r_np = o90.execute(json.dumps({"action": "nanopore_transport", "pore_diam_nm": 2.0, "island_capacitance_af": 0.5, "temp_k": 4.0}))
    assert r_np["verifier_status"] == "EXACT_VERIFIED"
    assert r_np["nano_result"]["knudsen_regime"] == "free_molecular"
    assert r_np["nano_result"]["coulomb_blockade_observable"] is True

    # Unknown action rejected cleanly
    assert o90.execute(json.dumps({"action": "bogus_nano"}))["verifier_status"] == "EXEC_FAIL"


def test_organ91_frontier_tech_all_four_actions():
    o91 = Organ91FrontierTechLab()
    # 1. D-T Fusion Lawson ignition
    r_fus = o91.execute(json.dumps({"action": "fusion_lawson", "temp_kev": 15.0, "density_m3": 1.5e20, "tau_e_s": 3.0, "b_field_t": 5.3}))
    assert r_fus["verifier_status"] == "EXACT_VERIFIED"
    assert r_fus["frontier_result"]["alpha_exceeds_brem"] is True
    assert r_fus["frontier_result"]["dt_reactivity_m3_s"] > 1e-22

    # 2. Quantum hardware transmon + surface code QEC
    r_qec = o91.execute(json.dumps({"action": "quantum_hardware", "ej_ghz": 15.0, "ec_ghz": 0.25, "temp_mk": 15.0, "physical_error_p": 0.001, "code_distance": 11}))
    assert r_qec["verifier_status"] == "EXACT_VERIFIED"
    qh = r_qec["frontier_result"]
    assert qh["charge_noise_suppressed"] is True
    assert qh["below_qec_threshold"] is True
    assert qh["physical_qubits_per_logical"] == 242
    assert qh["logical_error_per_cycle"] < 1e-6

    # 3. Silicon photonics micro-ring
    r_ph = o91.execute(json.dumps({"action": "silicon_photonics", "wavelength_nm": 1550.0, "ring_radius_um": 10.0, "q_factor": 50000}))
    assert r_ph["verifier_status"] == "EXACT_VERIFIED"
    assert r_ph["frontier_result"]["fsr_nm"] > 5.0
    assert r_ph["frontier_result"]["purcell_factor"] > 100.0

    # 4. Metamaterials negative-index + BCI link budget
    r_mb = o91.execute(json.dumps({"action": "metamaterials_bci", "plasma_freq_ghz": 12.0, "srr_res_ghz": 8.0, "probe_freq_ghz": 9.0, "n_channels": 1024, "power_mw": 15.0}))
    assert r_mb["verifier_status"] == "EXACT_VERIFIED"
    mb = r_mb["frontier_result"]
    assert mb["negative_index_at_probe"] is True
    assert mb["effective_index_n"] < 0.0
    assert mb["bci_thermal_safe_under_2c"] is True
    assert mb["bci_total_capacity_mbps"] > 50.0

    assert o91.execute(json.dumps({"action": "bogus_frontier"}))["verifier_status"] == "EXEC_FAIL"


def test_vault_and_26_isomorphism_bridges():
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 8
    assert len(ISOMORPHISM_ATLAS) >= 26
    o78 = Organ78FalsificationIsomorphism()
    rcpt = o78.execute(json.dumps({"action": "isomorphism", "query": "quantum dot casimir mems nanotube"}))
    assert rcpt["verifier_status"] == "EXACT_VERIFIED"
