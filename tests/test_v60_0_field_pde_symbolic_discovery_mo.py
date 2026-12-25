"""
SymbioteOS v60.0 Unit Tests: Organ 93 2D Sparse Field PDE (real 2D Penrose vs Square
phononic eigenmodes, electrostatic quadrupole, 2D Schrodinger, 2D thermal), Organ 94
Symbolic Discovery (Buckingham-Pi nullspace + SINDy ODE & power-law), and Organ 73 v3 MO Solver.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.organ73_chemlab import Organ73ChemLab
from symbioteos.core.organ93_field_pde import Organ93FieldPDE
from symbioteos.core.organ94_symbolic_discovery import Organ94SymbolicDiscovery


def test_organ93_2d_field_pde_all_four_solvers(tmp_path: Path):
    o93 = Organ93FieldPDE(media_dir=tmp_path)
    # 1. Real 2D Penrose Quasicrystal vs Square Lattice wave eigenmodes
    r_qc = o93.execute(json.dumps({"action": "wave_quasicrystal", "grid_n": 22, "contrast_ratio": 6.0, "n_modes": 10}))
    assert r_qc["verifier_status"] == "EXACT_VERIFIED"
    p = r_qc["pde_result"]
    assert p["penrose_2d"]["scatterers"] >= 10
    assert p["penrose_2d"]["max_relative_gap"] > 0.0
    assert p["square_2d"]["max_relative_gap"] > 0.0
    assert r_qc["visual"]["svg"].startswith("<svg ")

    # 2. 2D Electrostatic Quadrupole Saddle
    r_es = o93.execute(json.dumps({"action": "electrostatic_2d", "preset": "quadrupole_trap", "voltage_v": 100.0, "grid_n": 21}))
    assert r_es["verifier_status"] == "EXACT_VERIFIED"
    assert r_es["pde_result"]["quadrupole_saddle_verified"] is True

    # 3. 2D Schrodinger Quantum Dot
    r_sc = o93.execute(json.dumps({"action": "schrodinger_2d", "potential": "quantum_dot_circle", "grid_n": 20, "n_states": 4}))
    assert r_sc["verifier_status"] == "EXACT_VERIFIED"
    assert r_sc["pde_result"]["ground_to_first_gap"] > 0.1

    # 4. 2D Thermal Conduction BCI Hotspot
    r_ht = o93.execute(json.dumps({"action": "heat_2d", "preset": "bci_electrode_array", "power_density_w_m3": 1.0e5, "grid_n": 20}))
    assert r_ht["verifier_status"] == "EXACT_VERIFIED"
    assert r_ht["pde_result"]["peak_temp_rise_k"] > 0.0

    # Unknown action rejected
    assert o93.execute(json.dumps({"action": "bogus_pde"}))["verifier_status"] == "EXEC_FAIL"


def test_organ94_buckingham_pi_and_symbolic_discovery(tmp_path: Path):
    o94 = Organ94SymbolicDiscovery(media_dir=tmp_path)
    # 1. Buckingham-Pi for Paul trap (q_charge, V_rf, m, r0, omega) => 1 dimensionless group (Mathieu q!)
    r_pi = o94.execute(json.dumps({"action": "buckingham_pi", "preset": "paul_trap"}))
    assert r_pi["verifier_status"] == "EXACT_VERIFIED"
    assert r_pi["discovery_result"]["n_pi_groups"] == 1

    # Fluid drag => 2 Pi groups (Reynolds & drag coefficient)
    r_fl = o94.execute(json.dumps({"action": "buckingham_pi", "preset": "fluid_drag"}))
    assert r_fl["discovery_result"]["n_pi_groups"] == 2

    # 2. Power-law discovery: y = 3.5 * x1^2 * x2^-1
    xs = [[1.0 + i * 0.5, 2.0 + (i % 4) * 0.7] for i in range(15)]
    ys = [3.5 * (row[0] ** 2.0) * (row[1] ** -1.0) for row in xs]
    r_pl = o94.execute(json.dumps({"action": "discover_law", "law_mode": "power_law", "x_data": xs, "y_data": ys, "feature_names": ["V", "f"]}))
    assert r_pl["verifier_status"] == "EXACT_VERIFIED"
    dr = r_pl["discovery_result"]
    assert abs(dr["prefactor_C"] - 3.5) < 0.05
    assert abs(dr["exponents"]["V"] - 2.0) < 0.05
    assert abs(dr["exponents"]["f"] - (-1.0)) < 0.05
    assert dr["ood_falsification_passed"] is True

    # 3. SINDy ODE discovery: dx/dt = -0.8 * x (exponential decay x(t) = exp(-0.8*t))
    ts = [0.1 * i for i in range(40)]
    x_ode = [math.exp(-0.8 * t) for t in ts]
    r_od = o94.execute(json.dumps({"action": "discover_law", "law_mode": "ode_sindy", "t_data": ts, "x_data": x_ode}))
    assert r_od["verifier_status"] == "EXACT_VERIFIED"
    assert r_od["discovery_result"]["ood_falsification_passed"] is True
    assert "*x" in r_od["discovery_result"]["discovered_equation"]

    assert o94.execute(json.dumps({"action": "bogus_disc"}))["verifier_status"] == "EXEC_FAIL"


def test_organ73_v3_mo_orbitals_on_td_n4_and_benzene():
    chem = Organ73ChemLab()
    r_n4 = chem.execute(json.dumps({"action": "mo_orbitals", "smiles": "N12N3N1N23"}))
    assert r_n4["verifier_status"] == "EXACT_VERIFIED"
    assert r_n4["chem_result"]["n_heavy_atoms"] == 4
    assert r_n4["chem_result"]["homo_lumo_gap_ev"] >= 0.0

    r_bz = chem.execute(json.dumps({"action": "mo_orbitals", "smiles": "c1ccccc1"}))
    assert r_bz["verifier_status"] == "EXACT_VERIFIED"
    assert r_bz["chem_result"]["closed_shell_stable"] is True
    assert r_bz["chem_result"]["homo_lumo_gap_ev"] > 1.0
