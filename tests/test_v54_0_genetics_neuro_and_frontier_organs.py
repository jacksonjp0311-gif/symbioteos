"""
SymbioteOS v54.0 Phase 4 Unit & Analytical Benchmark Tests:
  - Organ 74 v2 Deep Genetics, Genomics & Evolution (HWE, F_ST, Mendelian/Epistasis, GRN ODEs, JC69/K2P/dN/dS)
  - Organ 88 Deep Computational Neuroscience (GHK/Nernst/Rall, 4D Hodgkin-Huxley + TTX block, STDP/Hopfield, Wilson-Cowan/Kuramoto/Connectome)
  - Organ 82 Physics Lab (Euler-Lagrange, EM/Paul-trap Mathieu, compressible supersonic nozzle, Relativity)
  - Organ 83 Signals/Control/Chaos (FFT, Bode/controllability, Lorenz positive Lyapunov)
  - Organ 84 Optics/Photonics (ABCD cavity, pulsed laser ablation fluence/Wien)
  - Organ 85 Astrophysics (Hohmann LEO->GEO, flat-LambdaCDM FLRW cosmology)
  - Organ 86 Materials Science (Graphene Dirac cone tight-binding, von Mises, BCS gap, phononic bandgap)
"""
from __future__ import annotations

import math
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.organ74_bio_engine import Organ74BioEngine
from symbioteos.core.organ82_physics_lab import Organ82PhysicsLab
from symbioteos.core.organ83_signals_control import Organ83SignalsControl
from symbioteos.core.organ84_optics_photonics import Organ84OpticsPhotonics
from symbioteos.core.organ85_astrophysics import Organ85Astrophysics
from symbioteos.core.organ86_materials_lab import Organ86MaterialsLab
from symbioteos.core.organ88_neuro_lab import Organ88NeuroLab


def test_organ74_v2_deep_genetics_grn_and_evolution(tmp_path: Path):
    bio = Organ74BioEngine(media_dir=tmp_path)

    # 1. Exact Hardy-Weinberg equilibrium (360 AA, 480 Aa, 160 aa -> p=0.6, q=0.4, chi2=0.0)
    r_hwe = bio.analyze_population_genetics(counts_AA=360, counts_Aa=480, counts_aa=160, selection_s=0.5, subpop_p=[0.2, 0.8], heritability_h2=0.6, selection_diff_S=10.0)
    assert r_hwe["ok"] is True
    assert abs(r_hwe["allele_freq_p"] - 0.6) < 1e-6
    assert r_hwe["hwe_chi2"] < 1e-6 and r_hwe["in_hwe_alpha05"] is True
    assert r_hwe["selection_next_gen"]["delta_p"] > 0.0
    assert abs(r_hwe["wright_F_ST"] - 0.36) < 1e-4
    assert r_hwe["breeders_response_R"] == 6.0

    # 2. Classic 9:3:4 recessive epistasis in dihybrid AaBb x AaBb cross
    r_ep = bio.solve_mendelian_epistasis(parent1="AaBb", parent2="AaBb", epistasis="recessive_epistasis")
    assert r_ep["punnett_cells"] == 16
    assert sorted(r_ep["phenotype_counts"].values()) == [3, 4, 9]

    # 3. Repressilator GRN oscillations + Toggle switch bistability
    r_rep = bio.simulate_gene_regulatory_network(model="repressilator", alpha=15.0, hill_n=3.0, duration=45.0, render_svg=True)
    assert r_rep["sustained_oscillator"] is True and r_rep["visual"] is not None
    r_tog = bio.simulate_gene_regulatory_network(model="toggle_switch", alpha=10.0, hill_n=3.0, duration=30.0, render_svg=False)
    assert r_tog["bistable_lock"] is True

    # 4. Molecular evolution: purely synonymous mutations -> dN/dS == 0.0 (purifying selection)
    r_ev = bio.analyze_molecular_evolution(seq_a="ATGGCTAAAGGTCCCGAA", seq_b="ATGGCCAAGGGACCTGAG")
    assert r_ev["ok"] is True
    assert r_ev["synonymous_codon_diffs"] >= 4 and r_ev["nonsynonymous_codon_diffs"] == 0
    assert r_ev["dN_dS_ratio"] == 0.0
    assert "purifying" in r_ev["selection_regime"]


def test_organ88_deep_computational_neuroscience(tmp_path: Path):
    neuro = Organ88NeuroLab(media_dir=tmp_path)

    # 1. GHK resting potential (~ -70 mV for mammalian neuron) & Rall cable constants
    r_ghk = neuro.compute_membrane_ghk()
    assert r_ghk["ok"] is True
    assert -80.0 < r_ghk["ghk_resting_potential_mv"] < -60.0
    assert r_ghk["nernst_mv"]["E_Na"] > 50.0 and r_ghk["nernst_mv"]["E_K"] < -80.0
    assert abs(r_ghk["rall_cable"]["tau_m_ms"] - 10.0) < 1e-4

    # 2. Full 4D Hodgkin-Huxley fires spikes at I=10 uA/cm^2; TTX Na+ channel block (g_Na=0) silences spikes!
    r_hh = neuro.simulate_hodgkin_huxley(i_ext_ua_cm2=10.0, duration_ms=60.0, g_na_scale=1.0, render_svg=True)
    assert r_hh["spike_count"] >= 3 and r_hh["peak_mv"] > 20.0 and r_hh["visual"] is not None
    r_ttx = neuro.simulate_hodgkin_huxley(i_ext_ua_cm2=10.0, duration_ms=60.0, g_na_scale=0.0, render_svg=False)
    assert r_ttx["spike_count"] == 0

    # 3. STDP LTP/LTD polarity + Hopfield exact attractor recovery with Lyapunov energy decrease
    r_ltp = neuro.simulate_stdp_and_hopfield(delta_t_ms=+10.0, n_neurons=36, n_patterns=3, noise_flip_frac=0.2)
    assert r_ltp["stdp"]["delta_w"] > 0.0
    assert r_ltp["hopfield"]["exact_pattern_recovered"] is True
    assert r_ltp["hopfield"]["lyapunov_monotone_decrease"] is True
    r_ltd = neuro.simulate_stdp_and_hopfield(delta_t_ms=-10.0)
    assert r_ltd["stdp"]["delta_w"] < 0.0

    # 4. Wilson-Cowan E-I oscillation + Kuramoto synchrony + Connectome Laplacian harmonics
    r_osc = neuro.simulate_oscillations_and_connectome(k_coupling=3.0, n_oscillators=24, n_nodes=20, render_svg=True)
    assert r_osc["wilson_cowan"]["oscillating"] is True
    assert r_osc["kuramoto"]["synchronized"] is True
    assert r_osc["connectome_harmonics"]["fiedler_lambda2"] > 0.0
    assert r_osc["visual"] is not None


def test_organs_82_to_86_physics_signals_optics_astro_materials(tmp_path: Path):
    # Organ 82 Physics
    p82 = Organ82PhysicsLab()
    r_el = p82.solve_euler_lagrange(preset="harmonic")
    assert "k*q(t)" in r_el["euler_lagrange_eq_zero"] and "Derivative(q(t), (t, 2))" in r_el["euler_lagrange_eq_zero"]
    r_em_hi = p82.solve_em_ion_optics(charge_e=1, mass_amu=60.0, b_field_t=1.0, rf_voltage_v=500.0, rf_freq_mhz=1.0, r0_mm=5.0)
    assert r_em_hi["cyclotron_freq_hz"] > 200000.0 and r_em_hi["paul_trap_stable_a0"] is False  # q > 0.908 ejected!
    r_em_ok = p82.solve_em_ion_optics(charge_e=1, mass_amu=60.0, b_field_t=1.0, rf_voltage_v=80.0, rf_freq_mhz=1.0, r0_mm=5.0)
    assert r_em_ok["paul_trap_stable_a0"] is True and 0.4 < r_em_ok["paul_trap_mathieu_q"] < 0.7
    r_rel = p82.solve_relativity(beta=0.6, mass_solar=1.0, r_over_rs=4.0)
    assert abs(r_rel["lorentz_gamma"] - 1.25) < 1e-6
    assert abs(r_rel["schwarzschild_radius_km"] - 2.953) < 0.01

    # Organ 83 Signals/Control/Chaos
    s83 = Organ83SignalsControl(media_dir=tmp_path)
    t_arr = [i / 1000.0 for i in range(512)]
    sig = [math.sin(2.0 * math.pi * 50.0 * t) + 0.4 * math.sin(2.0 * math.pi * 120.0 * t) for t in t_arr]
    r_fft = s83.analyze_fft_spectrum(signal=sig, sample_rate_hz=1000.0, render_svg=True)
    assert abs(r_fft["top_peaks"][0]["freq_hz"] - 50.0) < 3.0
    r_ctrl = s83.analyze_control_system(num=[1.0], den=[1.0, 3.0, 2.0], A=[[0, 1], [-2, -3]], B=[[0], [1]])
    assert r_ctrl["bibo_stable"] is True and r_ctrl["state_space_controllable"] is True
    r_ch = s83.simulate_chaos_lorenz(rho=28.0, duration=20.0, render_svg=True)
    assert r_ch["chaotic_regime"] is True and r_ch["maximal_lyapunov_exponent"] > 0.2

    # Organ 84 Optics & Laser
    o84 = Organ84OpticsPhotonics()
    r_cav = o84.solve_abcd_cavity(r1_m=1.0, r2_m=1.0, length_m=0.5, wavelength_nm=532.0)
    assert r_cav["cavity_stable"] is True and r_cav["g1_g2"] == 0.25
    r_las = o84.solve_laser_and_diffraction(wavelength_nm=355.0, pulse_energy_mj=5.0, pulse_duration_ns=10.0, spot_diameter_um=200.0, blackbody_temp_k=5778.0)
    assert abs(r_las["photon_energy_ev"] - 3.4925) < 0.01
    assert abs(r_las["wien_blackbody_peak_nm"] - 501.5) < 1.0

    # Organ 85 Astrophysics
    a85 = Organ85Astrophysics()
    r_orb = a85.solve_orbital_transfer(r1_km=6778.0, r2_km=42164.0)  # LEO -> GEO ~ 3.85 km/s, ~5.25 hr
    assert 3.7 < r_orb["dv_total_km_s"] < 4.1 and 5.0 < r_orb["transfer_time_hours"] < 5.6
    r_cos = a85.solve_cosmology_flrw(z=1.0, H0=67.4, Omega_m=0.315, Omega_L=0.685)
    assert 6500.0 < r_cos["luminosity_distance_Mpc"] < 7100.0 and 7.5 < r_cos["lookback_time_Gyr"] < 8.3

    # Organ 86 Materials Science
    m86 = Organ86MaterialsLab(media_dir=tmp_path)
    r_gr = m86.solve_tight_binding_bands(lattice="graphene", hopping_t_ev=2.7, render_svg=True)
    assert r_gr["dirac_cones"] is True and r_gr["dirac_min_gap_ev"] < 0.05 and 8e5 < r_gr["fermi_velocity_m_s"] < 1.1e6
    r_mech = m86.solve_mechanics_and_bcs(sigma_xx_mpa=180.0, sigma_yy_mpa=60.0, tau_xy_mpa=40.0, yield_strength_mpa=250.0, tc_k=9.25)
    assert r_mech["yield_safe"] is True and 2.7 < r_mech["bcs_2delta_gap_mev"] < 3.0 and r_mech["phononic_gap_width_thz"] > 0.0
