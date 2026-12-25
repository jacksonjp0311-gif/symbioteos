"""
SymbioteOS v57.0 Unit Tests: Organ 89 Inverse Scientific Design & Fermi Scaling Lab.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.organ89_inverse_design import Organ89InverseDesignLab


def test_organ89_invert_paul_trap_and_cavity(tmp_path: Path):
    o89 = Organ89InverseDesignLab(media_dir=tmp_path)
    r_trap = o89.execute(json.dumps({
        "action": "invert_trap", "charge_e": 1, "mass_amu": 60.0,
        "rf_freq_mhz": 1.0, "r0_mm": 5.0, "target_q": 0.40,
    }))
    assert r_trap["verifier_status"] == "EXACT_VERIFIED"
    inv = r_trap["inverse_result"]
    assert abs(inv["required_rf_voltage_v"] - 61.3747) < 0.05
    assert inv["forward_stable"] is True
    assert abs(inv["verified_forward_q"] - 0.40) < 1e-4
    assert r_trap["visual"]["svg"].startswith("<svg ")

    # Neutral species must be rejected
    r_neut = o89.execute(json.dumps({"action": "invert_trap", "charge_e": 0}))
    assert r_neut["verifier_status"] == "EXEC_FAIL"

    # Optical cavity backward inversion for R1=R2=0.2 m, target g1*g2=0.25 => L = 0.1 m or 0.3 m
    r_cav = o89.execute(json.dumps({"action": "invert_cavity", "r1_m": 0.2, "r2_m": 0.2, "target_g1g2": 0.25}))
    assert r_cav["verifier_status"] == "EXACT_VERIFIED"
    lens = [x["length_m"] for x in r_cav["inverse_result"]["exact_stable_lengths"]]
    assert any(abs(x - 0.1) < 1e-4 for x in lens)
    assert any(abs(x - 0.3) < 1e-4 for x in lens)


def test_organ89_decoherence_window_fermi_and_pareto(tmp_path: Path):
    o89 = Organ89InverseDesignLab(media_dir=tmp_path)
    r_dec = o89.execute(json.dumps({
        "action": "decoherence_window", "radius_nm": 50.0, "sep_nm": 100.0,
        "pressure_pa": 1e-10, "temp_k": 0.1,
    }))
    assert r_dec["verifier_status"] == "EXACT_VERIFIED"
    d = r_dec["inverse_result"]
    assert abs(d["wien_peak_mm"] - 28.9777) < 0.05
    assert 0.1 < d["tau_gas_s"] < 0.5
    assert d["csl_observable_at_current_P"] is False
    assert d["required_max_pressure_pa_for_csl"] < 1e-10
    assert d["required_max_pressure_pa_for_penrose"] < 1e-15
    assert r_dec["visual"]["svg"].startswith("<svg ")

    r_f = o89.execute(json.dumps({
        "action": "fermi_scaling", "temp_k": 300.0, "precision_eps": 0.05,
        "target_half_life_s": 3.15576e7,
    }))
    assert r_f["verifier_status"] == "EXACT_VERIFIED"
    f = r_f["inverse_result"]
    assert abs(f["wien_peak_um"] - 9.6592) < 0.05
    assert f["tur_min_dissipation_kBT_per_cycle"] == 800.0
    assert 110.0 < f["eyring_required_barrier_kj_mol_for_target_halflife"] < 125.0

    r_p = o89.execute(json.dumps({
        "action": "pareto_sweep",
        "candidates": [
            {"id": "A", "snr": 10, "cost": 5},
            {"id": "B", "snr": 8, "cost": 6},
            {"id": "C", "snr": 15, "cost": 9},
        ],
        "maximize": ["snr"],
        "minimize": ["cost"],
    }))
    assert r_p["verifier_status"] == "EXACT_VERIFIED"
    ids = {c["id"] for c in r_p["inverse_result"]["pareto_frontier"]}
    assert ids == {"A", "C"}
    assert o89.execute(json.dumps({"action": "bogus_inverse"}))["verifier_status"] == "EXEC_FAIL"
