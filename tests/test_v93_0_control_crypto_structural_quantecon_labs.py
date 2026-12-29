"""SymbioteOS v93.0 Pure-CPU Tests: Organs 112-115 (Control/Robotics/Aero,
Cryptography/PQC/BFT, Structural/Mechanical/Thermal, Quantitative Economics/Risk/VCG),
50/50 SHA-256 Zero-Trust Manifests, 44/44 Read-Only Reflex Parity & Connectome Cohesion.

Strictly 0.0 MB GPU VRAM. Zero cortex_lab imports. Strictly zero AI dashes.
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

import pytest

from symbioteos import SYMBIOTE_VERSION_SHORT, __version__
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.organ103_bio_network import (
    DEFAULT_SYNERGY_PRIORS,
    ORGAN_RECEPTOR_PROFILES,
    READONLY_REFLEX_ORGANS,
)
from symbioteos.core.organ108_info_game_topology_lab import Organ108InfoGameTopologyLab
from symbioteos.core.organ112_control_robotics_aero_lab import Organ112ControlRoboticsAeroLab
from symbioteos.core.organ113_crypto_pqc_systems_lab import Organ113CryptoPQCSystemsLab
from symbioteos.core.organ114_structural_mech_thermal_lab import Organ114StructuralMechThermalLab
from symbioteos.core.organ115_quant_econ_risk_mechanism_lab import Organ115QuantEconRiskMechanismLab
from symbioteos.core.organ_registry import OrganRegistry
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS

REPO = Path(__file__).resolve().parent.parent


def test_v93_organ112_control_robotics_aero_lab_exact():
    o112 = Organ112ControlRoboticsAeroLab()

    # 1. LTI / CARE Riccati LQR stabilizes unstable inverted pendulum (max Re(eig) < 0)
    lqr = o112.execute({"action": "lti_lqr_riccati"})
    assert lqr["ok"] is True and lqr["verifier_status"] == "EXACT_VERIFIED"
    r_lqr = lqr["result"]
    assert r_lqr["controllable"] is True
    assert r_lqr["open_loop_stable"] is False
    assert r_lqr["closed_loop_hurwitz_stable"] is True
    assert r_lqr["closed_loop_max_real_eig"] < 0.0
    assert r_lqr["care_residual_fro"] < 1e-8
    assert r_lqr["pid_phase_margin_deg"] > 0.0

    # 2. Discrete Kalman filter (Joseph stabilized PSD covariance + DARE)
    kf = o112.execute({"action": "kalman_filter", "dt": 0.1, "q_var": 0.05, "r_var": 0.5})
    assert kf["ok"] is True
    r_kf = kf["result"]
    assert r_kf["cov_psd_verified"] is True
    assert r_kf["final_cov_trace"] > 0.0
    assert r_kf["steady_state_dare_trace"] > 0.0

    # 3. N-DOF Denavit-Hartenberg FK + 2-link analytical IK round-trip < 1e-12
    kin = o112.execute({"action": "kinematics_dh", "l1": 1.0, "l2": 0.8, "target_x": 1.2, "target_y": 0.7})
    assert kin["ok"] is True
    r_kin = kin["result"]
    assert r_kin["se3_valid"] is True
    assert r_kin["planar_2link_ik"]["reachable"] is True
    assert r_kin["planar_2link_ik"]["roundtrip_pos_err_m"] < 1e-12
    assert r_kin["planar_2link_ik"]["manipulability_yoshikawa"] > 0.0

    # 4. Fluids & supersonic compressible aerodynamics (Mach ~ 2 normal shock)
    aero = o112.execute({"action": "fluids_aero", "velocity_m_s": 680.0, "temp_k": 288.15})
    assert aero["ok"] is True
    r_a = aero["result"]
    assert r_a["flow_regime"] == "TURBULENT"
    assert r_a["mach_number"] == pytest.approx(1.9983, rel=1e-2)
    assert r_a["normal_shock"]["supersonic"] is True
    assert r_a["normal_shock"]["downstream_mach_m2"] < 1.0
    assert r_a["normal_shock"]["static_pressure_ratio_p2_p1"] > 4.0

    # 5. Orbital mechanics: Tsiolkovsky & LEO-to-GEO Hohmann transfer
    orb = o112.execute({"action": "orbital_rocket", "isp_s": 348.0, "m0_kg": 500000.0, "mf_kg": 45000.0})
    assert orb["ok"] is True
    r_o = orb["result"]
    assert r_o["tsiolkovsky_delta_v_m_s"] == pytest.approx(8215.2, rel=1e-2)
    assert r_o["hohmann_total_dv_m_s"] == pytest.approx(3935.0, rel=2e-2)
    assert r_o["hohmann_transfer_time_hr"] == pytest.approx(5.25, rel=2e-2)


def test_v93_organ113_crypto_pqc_systems_lab_exact():
    o113 = Organ113CryptoPQCSystemsLab()

    # 1. Exact prime-field ECC (secp256k1 & NIST P-256) ECDH commutativity & ECDSA verify
    for curve in ("secp256k1", "p256"):
        ecc = o113.execute({"action": "ecc_finite_field", "curve": curve})
        assert ecc["ok"] is True and ecc["verifier_status"] == "EXACT_VERIFIED"
        r_e = ecc["result"]
        assert r_e["non_singular_verified"] is True
        assert r_e["ecdh_commutativity_verified"] is True
        assert r_e["ecdsa_sign_verify_passed"] is True

    # 2. FIPS 203 ML-KEM-512/768/1024 Module-LWE NTT & monotonic Core-SVP bits
    bits = []
    for variant, lvl in (("ml-kem-512", 1), ("ml-kem-768", 3), ("ml-kem-1024", 5)):
        kem = o113.execute({"action": "ml_kem_lattice", "variant": variant})
        assert kem["ok"] is True
        r_k = kem["result"]
        assert r_k["modulus_q"] == 3329
        assert r_k["ntt_friendly_q_mod_n"] is True
        assert r_k["nist_category"] == lvl
        bits.append(r_k["core_svp_quantum_bits"])
    assert bits[0] < bits[1] < bits[2]

    # 3. Grover / BHT / Shor quantum complexity bounds
    qc = o113.execute({"action": "quantum_complexity", "symmetric_key_bits": 256, "hash_bits": 256, "rsa_bits": 2048})
    assert qc["ok"] is True
    assert qc["result"]["grover_effective_pq_bits"] == pytest.approx(128.0, abs=1e-6)
    assert qc["result"]["hash_bht_quantum_collision_bits"] == pytest.approx(256.0 / 3.0, abs=0.1)
    assert qc["result"]["shor_logical_qubits_est"] > 4000
    assert qc["result"]["shor_physical_qubits_est"] > qc["result"]["shor_logical_qubits_est"]

    # 4. PBFT (3f+1) quorum intersection safety vs insufficient N < 3f+1 failure & Raft (2f+1)
    pbft_ok = o113.execute({"action": "consensus_bft", "protocol": "pbft", "n_nodes": 10, "faulty_f": 3})
    assert pbft_ok["ok"] is True
    assert pbft_ok["result"]["safety_verified"] is True
    assert pbft_ok["result"]["guaranteed_honest_in_bft_overlap"] >= 1

    pbft_bad = o113.execute({"action": "consensus_bft", "protocol": "pbft", "n_nodes": 9, "faulty_f": 3})
    assert pbft_bad["ok"] is True
    assert pbft_bad["result"]["safety_verified"] is False

    raft_ok = o113.execute({"action": "consensus_bft", "protocol": "raft", "n_nodes": 5, "faulty_f": 2})
    assert raft_ok["ok"] is True
    assert raft_ok["result"]["safety_verified"] is True


def test_v93_organ114_structural_mech_thermal_lab_exact():
    o114 = Organ114StructuralMechThermalLab()

    # 1. Euler-Bernoulli simply supported beam: P=10kN, L=2m, b=0.05m, h=0.10m, E=200 GPa -> d_max = 2.0 mm, sigma = 60 MPa
    bm = o114.execute({
        "action": "beam_buckling",
        "case": "simply_supported_center",
        "length_m": 2.0,
        "load_n": 10000.0,
        "width_m": 0.05,
        "height_m": 0.10,
        "youngs_e_gpa": 200.0,
        "yield_mpa": 250.0,
    })
    assert bm["ok"] is True and bm["verifier_status"] == "EXACT_VERIFIED"
    r_b = bm["result"]
    assert r_b["max_deflection_mm"] == pytest.approx(2.0, rel=1e-4)
    assert r_b["max_bending_stress_mpa"] == pytest.approx(60.0, rel=1e-4)
    assert r_b["yield_safety_factor"] == pytest.approx(250.0 / 60.0, rel=1e-3)
    assert r_b["governing_critical_load_kn"] > 0.0

    # 2. 3D Cauchy stress tensor, Mohr's Circle, Tresca & von Mises safety factors
    vm = o114.execute({"action": "mohr_von_mises", "sx_mpa": 120.0, "sy_mpa": -40.0, "sz_mpa": 0.0, "txy_mpa": 50.0, "yield_mpa": 250.0})
    assert vm["ok"] is True
    r_v = vm["result"]
    s1, s2, s3 = r_v["principal_stresses_mpa"]
    assert s1 >= s2 >= s3
    assert s1 == pytest.approx(134.3398, rel=1e-3)
    assert s3 == pytest.approx(-54.3398, rel=1e-3)
    assert r_v["sf_von_mises"] > 1.0 and r_v["safe_under_von_mises"] is True

    # 3. Counterflow heat exchanger Effectiveness-NTU & LMTD with Second-Law entropy check
    hx = o114.execute({"action": "heat_exchanger", "mode": "counterflow"})
    assert hx["ok"] is True
    assert 0.0 < hx["result"]["effectiveness_epsilon"] < 1.0
    assert hx["result"]["heat_transfer_kw"] > 0.0
    assert hx["result"]["entropy_gen_w_k"] >= 0.0
    assert hx["result"]["second_law_valid"] is True

    # 4. Thermodynamic cycles: Carnot ceiling & Second-Law violation catch
    th = o114.execute({"action": "thermo_cycles", "t_hot_k": 1400.0, "t_cold_k": 300.0, "claimed_eta": 0.85})
    assert th["ok"] is True
    r_t = th["result"]
    assert r_t["carnot_max_efficiency"] == pytest.approx(1.0 - 300.0 / 1400.0, rel=1e-4)
    assert r_t["brayton_ideal_efficiency"] < r_t["carnot_max_efficiency"]
    assert r_t["otto_ideal_efficiency"] < r_t["carnot_max_efficiency"]
    assert r_t["second_law_violated"] is True


def test_v93_organ115_quant_econ_risk_mechanism_lab_exact():
    o115 = Organ115QuantEconRiskMechanismLab()

    # 1. Black-Scholes-Merton exact Call/Put + Put-Call Parity + Newton IV recovery
    bsm = o115.execute({
        "action": "black_scholes_greeks",
        "spot_s": 100.0,
        "strike_k": 100.0,
        "time_t_yr": 1.0,
        "rate_r": 0.05,
        "sigma": 0.20,
        "market_call_price": 10.45058357,
    })
    assert bsm["ok"] is True and bsm["educational_modeling_only"] is True
    r_bs = bsm["result"]
    assert r_bs["call_price"] == pytest.approx(10.4506, abs=1e-3)
    assert r_bs["put_price"] == pytest.approx(5.5735, abs=1e-3)
    assert r_bs["parity_verified"] is True
    assert r_bs["implied_vol_solved"] == pytest.approx(0.20, abs=1e-3)

    # 2. Kelly optimal log-growth & over-betting ruin boundary
    kel = o115.execute({"action": "kelly_growth", "win_prob_p": 0.55, "net_odds_b": 1.2})
    assert kel["ok"] is True
    r_kl = kel["result"]
    assert r_kl["binary_kelly_f_star"] == pytest.approx(0.175, abs=1e-5)
    assert r_kl["expected_log_growth_full"] > r_kl["expected_log_growth_half"] > 0.0
    assert r_kl["overbet_destroys_growth"] is True

    # 3. VCG k-slot auction Clarke pivot payments & exhaustive DSIC truthfulness audit
    vcg = o115.execute({"action": "vcg_mechanism", "bids": {"Alice": 10.0, "Bob": 7.0, "Carol": 4.0, "Dave": 2.0}, "slot_weights": [1.0, 0.6]})
    assert vcg["ok"] is True
    assert vcg["result"]["dsic_truthfulness_verified"] is True
    assert vcg["result"]["individual_rationality_verified"] is True
    assert vcg["result"]["total_revenue"] > 0.0

    # 4. Markowitz tangency portfolio & coherent CVaR sub-additivity
    mk = o115.execute({"action": "markowitz_cvar"})
    assert mk["ok"] is True
    assert mk["result"]["tangency_sharpe_ratio"] > 0.0
    assert mk["result"]["cvar_expected_shortfall"] >= mk["result"]["var_loss"]
    assert mk["result"]["cvar_subadditivity_verified"] is True


def test_v93_registry_50_manifests_topology_prompt_and_hygiene():
    assert int(__version__.split(".")[0]) >= 93
    assert float(SYMBIOTE_VERSION_SHORT) >= 93.0

    # Prompt diet ceiling <= 800 est tokens + Organs 1-115+ parity
    assert len(CORE_STATIC_SYSTEM_PROMPT) / 4.0 <= 800.0
    assert any(f"Organs 1-{n}" in CORE_STATIC_SYSTEM_PROMPT for n in (115, 116, 117))
    assert any(k in CORE_STATIC_SYSTEM_PROMPT for k in ("O110-O115", "O110-O116", "O110-O117"))

    # Zero-Trust OrganRegistry: >=50 manifests, 0 cycles, exact READONLY parity
    reg = OrganRegistry()
    snap = reg.boot()
    assert snap["ok"] is True
    assert snap["total_manifests"] >= 50
    assert snap["cycles_detected"] == []
    assert reg.readonly_reflex_organs() == READONLY_REFLEX_ORGANS
    assert len(READONLY_REFLEX_ORGANS) >= 44
    for nm in (
        "Organ112_ControlRoboticsAeroLab",
        "Organ113_CryptoPQCSystemsLab",
        "Organ114_StructuralMechThermalLab",
        "Organ115_QuantEconRiskMechanismLab",
    ):
        assert nm in reg.manifests

    # Organ 108 Simplicial Connectome stays cohesive (beta_0 == 1, 0 orphans) across all 50 organs
    o108 = Organ108InfoGameTopologyLab()
    names = [p["organ"] for p in ORGAN_RECEPTOR_PROFILES]
    syn = {}
    for a, b, w in DEFAULT_SYNERGY_PRIORS:
        syn.setdefault(a, {})[b] = w
    topo = o108.audit_organ_ecosystem_topology(receptors=names, synergy=syn)
    assert topo["ok"] is True
    assert topo["betti_0"] == 1
    assert topo["isolated_orphans"] == []
    assert topo["cohesive"] is True

    # Science vault expanded to 15 authoritative packs
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 15

    # Hard file budgets preserved
    server_lines = (REPO / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines()
    portal_html = (REPO / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8")
    assert len(server_lines) < 800
    assert len(portal_html.splitlines()) < 1000
    assert "<code>xray-diff</code>" in portal_html

    # Zero AI dashes & zero cortex_lab imports across all new v93 modules
    for fp in (
        REPO / "symbioteos" / "core" / "organ112_control_robotics_aero_lab.py",
        REPO / "symbioteos" / "core" / "organ113_crypto_pqc_systems_lab.py",
        REPO / "symbioteos" / "core" / "organ114_structural_mech_thermal_lab.py",
        REPO / "symbioteos" / "core" / "organ115_quant_econ_risk_mechanism_lab.py",
        REPO / "symbioteos" / "core" / "organ103_bio_network.py",
        REPO / "symbioteos" / "core" / "organ_registry.py",
        REPO / "symbioteos" / "core" / "cognitive_bus_64d.py",
        REPO / "symbioteos" / "core" / "science_vault_seed.py",
    ):
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash in {fp.name}"
        assert "import cortex_lab" not in txt and "from cortex_lab" not in txt


def test_v93_1_mti_zero_zombie_freeze_and_preloaded_scipy_fix():
    from symbioteos.core.law35_mti_interruption import build_mti_extraction_messages

    msgs = build_mti_extraction_messages(
        "Solve LQR Riccati stability and Kalman DARE.",
        "I will solve CARE with scipy.linalg.solve_continuous_are.",
        {"token_idx": 313, "peak_h_bits": 2.28},
    )
    sys_txt = msgs[0]["content"]
    assert "numpy (np), scipy, sympy" in sys_txt
    assert "NEVER import sympy, numpy" not in sys_txt

    orch = (REPO / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8")
    routes = (REPO / "symbioteos" / "http_routes.py").read_text(encoding="utf-8")
    appjs = (REPO / "symbioteos" / "portal" / "app.js").read_text(encoding="utf-8")
    assert 'yield ("mti_progress"' in orch
    assert "mti_stream.close()" in orch
    assert "hop_stream.close()" in orch
    assert "handoff_stream.close()" in orch
    assert "stream_gen.close()" in routes
    assert "ev === 'mti_progress'" in appjs

