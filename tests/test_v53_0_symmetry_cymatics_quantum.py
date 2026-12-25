"""
SymbioteOS v53.0 Phase 3 Unit & Analytical Benchmark Tests:
  - Organ 81 Sacred Geometry, Symmetry & Polyhedral Architecture Lab
  - Organ 51 v2 Full Cymatics, Acoustics & Spherical Harmonics Lab (+ .wav)
  - Organ 75 v2 Deep Quantum Mechanics (1D Schrodinger, double-well tunneling, barrier T(E), hydrogenic orbitals)
"""
from __future__ import annotations

import math
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.organ51_cymatics import Organ51CymaticsEngine
from symbioteos.core.organ75_quantum_lab import Organ75QuantumLab
from symbioteos.core.organ81_sacred_geometry import PHI, Organ81SacredGeometry


def test_organ81_sacred_geometry_polyhedra_constructions_and_penrose(tmp_path: Path):
    geo = Organ81SacredGeometry(media_dir=tmp_path)

    # 1. Exact golden ratio & phyllotaxis
    r_phi = geo.analyze_phi_phyllotaxis(n_points=144, n_fib=22, render_svg=True)
    assert r_phi["ok"] is True
    assert abs(r_phi["phi"] - PHI) < 1e-12
    assert abs(r_phi["phi_squared_minus_phi"] - 1.0) < 1e-12
    assert abs(r_phi["golden_angle_deg"] - 137.50776405) < 1e-4
    assert r_phi["visual"] is not None and "<svg" in r_phi["visual"]["svg"]

    # 2. All 5 Platonic solids + Cuboctahedron + 4D Tesseract Euler invariants
    for nm, v_exp, e_exp, f_exp in (
        ("tetrahedron", 4, 6, 4),
        ("cube", 8, 12, 6),
        ("octahedron", 6, 12, 8),
        ("icosahedron", 12, 30, 20),
        ("dodecahedron", 20, 30, 12),
        ("cuboctahedron", 12, 24, 14),
    ):
        rp = geo.analyze_polyhedron(name=nm, render_svg=(nm == "dodecahedron"))
        assert rp["ok"] is True
        assert (rp["V"], rp["E"], rp["F"]) == (v_exp, e_exp, f_exp)
        assert rp["V"] - rp["E"] + rp["F"] == 2
    rt4 = geo.analyze_polyhedron(name="tesseract", render_svg=True)
    assert rt4["V"] - rt4["E"] + rt4["F"] - rt4["C"] == 0
    assert rt4["symmetry_order"] == 384

    # 3. Classical geometric constructions (zero AI dashes, exact invariants)
    for pat in ("vesica_piscis", "flower_of_life", "metatrons_cube", "sri_yantra"):
        rc = geo.build_construction(pattern=pat, render_svg=True)
        assert rc["ok"] is True
        svg = rc["visual"]["svg"]
        assert svg.startswith("<svg ") and "\u2014" not in svg and "\u2013" not in svg

    # 4. Penrose aperiodic tiling proves N_thick / N_thin -> phi
    rpen = geo.generate_penrose_tiling(generations=4, render_svg=True)
    assert rpen["ok"] is True
    assert rpen["phi_error"] < 0.02
    assert "<polygon" in rpen["visual"]["svg"]


def test_organ51_v2_cymatics_square_plate_spherical_harmonics_and_acoustics(tmp_path: Path):
    cym = Organ51CymaticsEngine()

    # 1. Existing telemetry mode stays 100% intact
    st_rcpt = cym.execute_cymatics_lab("resonance", out_dir=tmp_path)
    assert st_rcpt["verifier_status"] == "EXACT_VERIFIED"

    # 2. Square steel Chladni plate (3,5) exact Kirchhoff-Love Hz eigenfrequency
    sq = cym.solve_square_chladni(m=3, n=5, sign=1, plate_size_m=0.25, thickness_m=0.001, material="steel", out_dir=tmp_path)
    assert sq["ok"] is True
    assert 100.0 < sq["eigenfrequency_hz"] < 5000.0
    assert sq["visual"] is not None and (tmp_path / sq["visual"]["filename"]).is_file()

    # 3. 3D Spherical Harmonic Y_3^2 bridging Cymatics -> Quantum f-orbital
    ylm = cym.solve_spherical_harmonic_cymatics(l_deg=3, m_ord=2, out_dir=tmp_path)
    assert ylm["ok"] is True
    assert ylm["laplacian_eigenvalue"] == 12
    assert ylm["total_angular_nodes"] == 3
    assert "f-orbital" in ylm["quantum_orbital_isomorphism"]

    # 4. Acoustics tuning + syntonic comma (81/80 = 21.5063 cents) + .wav synthesis
    ac = cym.analyze_acoustics_and_tuning(base_hz=432.0, second_hz=436.0, synth_wav=True, out_dir=tmp_path)
    assert ac["ok"] is True
    assert ac["beat_frequency_hz"] == 4.0
    assert abs(ac["syntonic_comma_cents"] - 21.5063) < 0.01
    assert ac["wav_url"] is not None and (tmp_path / Path(ac["wav_url"]).name).is_file()


def test_organ75_v2_schrodinger_tunneling_and_hydrogenic_orbitals(tmp_path: Path):
    q = Organ75QuantumLab(media_dir=tmp_path)

    # 1. 1D Harmonic oscillator exact ground state E0 = 0.5, E1 = 1.5, E2 = 2.5
    rh = q.solve_schrodinger_1d(potential="harmonic", n_grid=300, n_states=3, render_svg=False)
    assert rh["ok"] is True
    assert abs(rh["eigenvalues"][0] - 0.5) < 1e-3
    assert abs(rh["eigenvalues"][1] - 1.5) < 2e-3

    # 2. Double-well exact quantum tunneling splitting dE > 0
    rdw = q.solve_schrodinger_1d(potential="double_well", n_grid=300, n_states=4, barrier_height=4.0, render_svg=True)
    assert rdw["ok"] is True
    assert rdw["tunneling_splitting_dE"] > 0.0
    assert rdw["visual"] is not None and "<polyline" in rdw["visual"]["svg"]

    # 3. Exact rectangular barrier transmission T(E) + unitarity T + R == 1
    rtun = q.solve_quantum_tunneling(barrier_ev=2.0, width_angstrom=1.0, particle_energy_ev=1.0, render_svg=True)
    assert rtun["ok"] is True
    assert 0.0 < rtun["transmission_exact"] < 1.0
    assert abs(rtun["transmission_exact"] + rtun["reflection_exact"] - 1.0) < 1e-6

    # 4. Exact hydrogen 3d orbital: E = -13.6057 / 9 = -1.51174 eV, 0 radial nodes, 2 angular nodes
    rorb = q.solve_hydrogenic_orbital(n=3, l_deg=2, m_ord=0, z_nuc=1)
    assert rorb["orbital_label"] == "3d"
    assert abs(rorb["energy_ev"] - (-13.605693 / 9.0)) < 1e-4
    assert rorb["radial_nodes"] == 0 and rorb["angular_nodes"] == 2
