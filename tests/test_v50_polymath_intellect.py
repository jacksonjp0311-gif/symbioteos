"""
Pure-CPU unit test suite for SymbioteOS v50.0 ("The Polymath Discovery Engine"):
  - Organ 73 ChemLab (RDKit valence, Lipinski/QED/PAINS, MMFF94 3D, SymPy stoichiometry, Pint Gibbs, 2D SVG)
  - Organ 74 BioEngine (Biopython 6-frame ORF, SantaLucia Tm, hairpin, CRISPR Cas9/12a, alignment, Michaelis-Menten ODE SVG, HiGHS FBA)
  - Organ 75 QuantumLab (QuTiP Bell/CHSH 2*sqrt(2), unitarity, Lindblad T1/T2 decay, Ising Hamiltonian, Bloch+Histogram SVG)
  - Organ 76 FormalCodePhysics (Z3 SMT unsat-core + proof/counterexample, Hypothesis + AST mutation kill score, Pint dimensional firewall, PySINDy ODE discovery, Numba readiness)
  - Organ 77 CausalStrategy (NetworkX Pearl backdoor + Simpson's Paradox do-calculus + DAG SVG, exact Bayesian updater, Nashpy game equilibria, CVXPY convex optimizer)
  - Organ 78 FalsificationIsomorphism (SHA-256 hash-chained Exclusion Memory + 7 Cross-Domain Polymath Isomorphism Bridges)
  - Organ 72 v4 Scientific Frontier Templates (Quantum VQE, Bio Codon, Chem Lead Graph)
  - Organ 70 Vision-to-Science handoff detection
  - Law 35 natural-language polymath auto-dispatch, codebase line ceilings, and zero AI dashes.

Strictly 0.0 MB GPU VRAM.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.law35_mti_interruption import (
    detect_explicit_named_organ,
    detect_polymath_science_pre_dispatch,
)
from symbioteos.core.ncpu_coprocessor import SandboxedPythonExecCoprocessor
from symbioteos.core.organ70_symbiote_sight import _detect_scientific_handoff
from symbioteos.core.organ72_frontier_templates import (
    FRONTIER_TEMPLATES,
    get_frontier_template,
    list_frontier_templates,
    match_frontier_template,
)
from symbioteos.core.organ73_chemlab import Organ73ChemLab
from symbioteos.core.organ74_bio_engine import Organ74BioEngine
from symbioteos.core.organ75_quantum_lab import Organ75QuantumLab
from symbioteos.core.organ76_formal_code_physics import Organ76FormalCodePhysics
from symbioteos.core.organ77_causal_strategy import Organ77CausalStrategy
from symbioteos.core.organ78_falsification_isomorphism import Organ78FalsificationIsomorphism

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_organ73_chemlab_valid_invalid_stoich_gibbs_and_svg(tmp_path: Path):
    chem = Organ73ChemLab(media_dir=tmp_path)
    assert chem.status_snapshot()["ready"] is True

    # Aspirin exact RDKit audit + 3D MMFF94 + 2D SVG
    asp = chem.analyze_molecule("aspirin", compute_3d=True, render_svg=True)
    assert asp["ok"] is True
    assert asp["formula"] == "C9H8O4"
    assert abs(asp["molecular_weight"] - 180.159) < 0.05
    assert asp["lipinski_pass"] is True
    assert asp["pains_alerts"] == []
    assert asp["conformer_3d_ok"] is True
    assert asp["mmff94_energy_kcal_mol"] is not None
    assert asp["visual"] is not None and (tmp_path / asp["visual"]["filename"]).is_file()
    svg_txt = (tmp_path / asp["visual"]["filename"]).read_text(encoding="utf-8")
    assert "<svg" in svg_txt and "<script" not in svg_txt.lower()

    # Reject physically impossible pentavalent carbon
    bad = chem.analyze_molecule("C(C)(C)(C)(C)C", compute_3d=False, render_svg=False)
    assert bad["ok"] is False
    assert bad["valid_molecule"] is False
    assert chem.invalid_molecules_caught == 1

    # Exact SymPy stoichiometric balancing
    bal = chem.balance_reaction("C6H12O6 + O2 -> CO2 + H2O")
    assert bal["ok"] is True
    assert bal["reactant_coefficients"]["O2"] == 6
    assert bal["product_coefficients"]["CO2"] == 6
    assert bal["product_coefficients"]["H2O"] == 6

    # Exact Pint Gibbs free energy (Haber-Bosch at 298.15 K)
    gib = chem.compute_gibbs(delta_h_kj_mol=-92.2, delta_s_j_mol_k=-198.7, temperature_k=298.15)
    assert gib["ok"] is True
    assert abs(gib["delta_g_kj_mol"] - (-32.9576)) < 0.05
    assert "SPONTANEOUS" in gib["spontaneity"]


def test_organ74_bioengine_seq_crispr_align_ode_and_fba(tmp_path: Path):
    bio = Organ74BioEngine(media_dir=tmp_path)
    assert bio.status_snapshot()["ready"] is True

    dna = "ATGGCTAGCAAAGGTGAAGAACTGTTCACCGGTGTGGTCCCGATCCTGGTCGAGCTGGATGGCTGA"
    res = bio.analyze_sequence(dna)
    assert res["ok"] is True
    assert res["length_nt"] == len(dna)
    assert res["orfs_found"] >= 1
    assert res["longest_orf"]["protein"].startswith("MASKGEELFT")
    assert 60.0 < res["tm_santalucia_c"] < 90.0

    # Reject invalid base
    bad = bio.analyze_sequence("ATGGCTXYZ123")
    assert bad["ok"] is False

    # CRISPR SpCas9 PAM scanner
    cr = bio.crispr_scan(dna, nuclease="cas9")
    assert cr["ok"] is True and cr["total_pam_sites"] >= 1

    # Pairwise alignment
    al = bio.align_sequences("GATTACA", "GCATGCU")
    assert al["ok"] is True and al["score"] > 0

    # Michaelis-Menten ODE + SVG + mass conservation
    ode = bio.simulate_michaelis_menten(s0=10.0, vmax=2.5, km=1.5, t_end=10.0, render_svg=True)
    assert ode["ok"] is True
    assert ode["mass_conservation_max_err"] < 1e-6
    assert ode["visual"] is not None and (tmp_path / ode["visual"]["filename"]).is_file()

    # Exact metabolic Flux Balance Analysis (v0 -> A -> v1 -> B -> v2)
    fba = bio.solve_flux_balance(
        stoich_matrix=[[1, -1, 0], [0, 1, -1]],
        objective=[0, 0, 1],
        bounds=[(0, 10), (0, 7), (0, 20)],
    )
    assert fba["ok"] is True
    assert abs(fba["optimal_growth_flux"] - 7.0) < 1e-5


def test_organ75_quantumlab_bell_chsh_lindblad_ising_and_svg(tmp_path: Path):
    ql = Organ75QuantumLab(media_dir=tmp_path)
    assert ql.status_snapshot()["ready"] is True

    # Ideal 2-qubit Bell state |Phi+>: CHSH = 2*sqrt(2), S_vn = 1.0 bit, unitarity_err ~ 0
    bell = ql.simulate_circuit(preset="bell_phi_plus", render_svg=True)
    assert bell["ok"] is True
    assert bell["physical_density_valid"] is True
    assert bell["unitarity_error"] < 1e-10
    assert abs(bell["entanglement_entropy_bits"] - 1.0) < 1e-4
    assert abs(bell["chsh_s"] - 2.0 * math.sqrt(2.0)) < 1e-4
    assert bell["chsh_bell_violated"] is True
    assert bell["visual"] is not None and (tmp_path / bell["visual"]["filename"]).is_file()

    # Open-system Lindblad T1/T2 decay reduces fidelity cleanly while preserving Tr(rho)=1
    noisy = ql.simulate_circuit(preset="bell_phi_plus", t1=20.0, t2=15.0, noise_time=5.0, render_svg=False)
    assert noisy["ok"] is True
    assert noisy["physical_density_valid"] is True
    assert noisy["lindblad"] is not None
    assert 0.3 < noisy["lindblad"]["final_fidelity"] < 0.99

    # Transverse-Field Ising exact diagonalization
    ising = ql.solve_ising_hamiltonian(n_spins=4, j_coupling=1.0, h_field=1.0)
    assert ising["ok"] is True
    assert ising["hermiticity_error"] < 1e-12
    assert ising["ground_state_energy"] < -4.5
    assert ising["spectral_gap"] > 0.0


def test_organ76_formal_z3_hypothesis_mutation_pint_and_pysindy():
    org = Organ76FormalCodePhysics()
    sn = org.status_snapshot()
    assert sn["ready"] is True and sn["numba_ready"] is True

    # Z3 UNSAT core contradiction detection
    c_res = org.check_logic_z3(
        clauses=[
            {"id": "C1", "expr": "Implies(deploy, audited)"},
            {"id": "C2", "expr": "Implies(audited, zero_secrets)"},
            {"id": "C3", "expr": "deploy"},
            {"id": "C4", "expr": "Not(zero_secrets)"},
        ]
    )
    assert c_res["ok"] is True and c_res["verdict"] == "CONTRADICTION"
    assert set(c_res["unsat_core"]) == {"C1", "C2", "C3", "C4"}

    # Z3 valid theorem proof
    v_res = org.check_logic_z3(
        clauses=[{"id": "P1", "expr": "Implies(A, B)"}, {"id": "P2", "expr": "Implies(B, C)"}],
        claim="Implies(A, C)",
    )
    assert v_res["ok"] is True and v_res["verdict"] == "PROVEN_VALID"

    # Hypothesis + AST Mutation oracle
    good_code = "def clamp_nonneg(xs):\n    return [v if v > 0 else 0 for v in xs]\n"
    m_res = org.verify_code_adversarial(
        code=good_code,
        entry_point="clamp_nonneg",
        property_expr="len(res) == len(x) and all(v >= 0 for v in res) and all(v == a for v, a in zip(res, x) if a > 0)",
        input_type="int_list",
        max_examples=35,
    )
    assert m_res["ok"] is True and m_res["property_passed"] is True
    assert m_res["mutants_tested"] >= 1 and m_res["mutation_kill_score"] >= 0.5

    # Pint dimensional firewall: valid vs mismatch (including natural-language phrasing)
    ok_u = org.check_dimensions_pint("0.5 * 10 kg * (3 m/s)^2", target_unit="joule")
    assert ok_u["ok"] is True and abs(ok_u["value"] - 45.0) < 1e-6
    nl_ok = org.execute("Check Pint dimensional consistency of 0.5 * 10 kg * (3 m/s)^2 to joule")
    assert nl_ok["verifier_status"] == "EXACT_VERIFIED" and "45" in nl_ok["exact_value"]
    bad_u = org.execute("Check Pint dimensional consistency of 100 joule + 50 newton")
    assert bad_u["verifier_status"] == "EXEC_FAIL" and "Cannot convert" in bad_u["summary"]

    # PySINDy exact ODE recovery
    sd = org.discover_ode_sindy(demo="exp")
    assert sd["ok"] is True and sd["r2_score"] > 0.999


def test_organ77_causal_simpson_bayes_nash_and_cvxpy(tmp_path: Path):
    cs = Organ77CausalStrategy(media_dir=tmp_path)
    assert cs.status_snapshot()["ready"] is True

    # Classic Simpson's Paradox do-calculus reversal + DAG SVG
    rcpt = cs.execute("Run Simpson's paradox do-calculus causal analysis")
    assert rcpt["verifier_status"] == "EXACT_VERIFIED"
    cres = rcpt["causal_result"]
    assert cres["valid_backdoor_set"] == ["Severity"]
    assert cres["do_calculus_effect"]["simpson_paradox_reversal"] is True
    assert cres["do_calculus_effect"]["naive_observational_diff"] < 0.0
    assert cres["do_calculus_effect"]["causal_ate_do"] > 0.0
    assert rcpt.get("visual") is not None and (tmp_path / rcpt["visual"]["filename"]).is_file()

    # Exact Bayesian update
    bu = cs.bayesian_update(priors={"disease": 0.01, "healthy": 0.99}, likelihoods={"disease": 0.99, "healthy": 0.05})
    assert bu["ok"] is True
    assert abs(bu["posteriors"]["disease"] - (0.0099 / (0.0099 + 0.0495))) < 1e-4

    # Nashpy Prisoner's Dilemma unique pure equilibrium (Defect, Defect)
    pd = cs.solve_game_nash(payoff_a=[[-1, -3], [0, -2]], payoff_b=[[-1, 0], [-3, -2]])
    assert pd["ok"] is True and pd["equilibria_count"] == 1
    assert pd["equilibria"][0]["player1_strategy"] == [0.0, 1.0]

    # CVXPY exact linear program
    lp = cs.solve_convex_opt(c=[3.0, 5.0], A_ub=[[1.0, 0.0], [0.0, 2.0], [3.0, 2.0]], b_ub=[4.0, 12.0, 18.0])
    assert lp["ok"] is True
    assert abs(lp["optimal_value"] - 36.0) < 1e-3


def test_organ78_exclusion_chain_and_isomorphisms(tmp_path: Path):
    store = tmp_path / "exclusions.jsonl"
    o78 = Organ78FalsificationIsomorphism(store_path=store)
    assert o78.verify_chain() is True
    assert o78.status_snapshot()["exclusions_total"] >= 4

    o78.record_exclusion(
        domain="QUANTUM",
        organ_source="Organ75_QuantumLab",
        hypothesis="Non-unitary matrix preserves probability trace",
        reason="||U^dag U - I|| = 0.50 > 0",
        avoidance_rule="Enforce unitarity before circuit execution.",
    )
    # Reload from disk and verify intact hash chain
    o78_b = Organ78FalsificationIsomorphism(store_path=store)
    assert o78_b.verify_chain() is True
    assert len(o78_b.recall_exclusions("Sidon Erdos overlap")) >= 1
    isos = o78_b.find_isomorphisms("sheaf cohomology bell chsh simpson confounding")
    assert len(isos) >= 1 and isos[0]["id"] == "iso_sheaf_quantum_causal"


def test_organ72_v4_scientific_templates_execute_in_sandbox():
    assert len(FRONTIER_TEMPLATES) >= 9
    assert len(list_frontier_templates()) >= 9
    assert match_frontier_template("evolve a 3-qubit transverse-field ising VQE quantum ansatz")["template_id"] == "quantum_bell_vqe_circuit"
    assert match_frontier_template("synonymous DNA codon optimization restriction-free")["template_id"] == "bio_codon_primer_design"
    assert match_frontier_template("valence-locked drug-like molecular graph lead optimization")["template_id"] == "chem_qed_lead_design"

    org16 = SandboxedPythonExecCoprocessor(timeout_sec=8.0)
    # Verify quantum_bell_vqe_circuit template runs cleanly inside Organ 16 hardened sandbox
    tpl_q = get_frontier_template("quantum_bell_vqe_circuit")
    cand_q = (
        "import numpy as np\n"
        "from scipy.optimize import minimize\n"
        "def solve(J, h):\n"
        "    I = np.eye(2, dtype=np.complex128); X = np.array([[0,1],[1,0]], dtype=np.complex128); Z = np.array([[1,0],[0,-1]], dtype=np.complex128)\n"
        "    k3 = lambda a,b,c: np.kron(np.kron(a,b),c)\n"
        "    ry = lambda th: np.array([[np.cos(th/2),-np.sin(th/2)],[np.sin(th/2),np.cos(th/2)]], dtype=np.complex128)\n"
        "    P0, P1 = np.array([[1,0],[0,0]], dtype=np.complex128), np.array([[0,0],[0,1]], dtype=np.complex128)\n"
        "    ENT = (k3(I,P0,I)+k3(I,P1,X)) @ (k3(P0,I,I)+k3(P1,X,I))\n"
        "    H = -J*(k3(Z,Z,I)+k3(I,Z,Z)) - h*(k3(X,I,I)+k3(I,X,I)+k3(I,I,X))\n"
        "    def obj(t):\n"
        "        psi = (k3(ry(t[6]),ry(t[7]),ry(t[8])) @ ENT @ k3(ry(t[3]),ry(t[4]),ry(t[5])) @ ENT @ k3(ry(t[0]),ry(t[1]),ry(t[2])))[:,0]\n"
        "        return float(np.real(np.vdot(psi, H @ psi)))\n"
        "    res = minimize(obj, np.full(9, 0.6), method='BFGS', options={'maxiter': 40})\n"
        "    return [float(x) for x in res.x]\n"
    )
    run_q = org16.execute_script(cand_q + "\n" + tpl_q["verifier_code"])
    assert run_q["ok"] is True and ("ALPHA_FITNESS=0.9" in run_q["stdout"] or "ALPHA_FITNESS=1.0" in run_q["stdout"])


def test_polymath_routing_vision_handoff_ceilings_and_zero_ai_dashes():
    assert detect_polymath_science_pre_dispatch("Check SMILES CC(=O)OC1=CC=CC=C1C(=O)O drug-likeness")[0] == "Organ73_ChemLab"
    assert detect_polymath_science_pre_dispatch("Simulate a 2-qubit Bell state with Lindblad T1/T2 decoherence")[0] == "Organ75_QuantumLab"
    assert detect_polymath_science_pre_dispatch("Run Simpson's paradox do-calculus backdoor analysis")[0] == "Organ77_CausalStrategy"
    assert detect_polymath_science_pre_dispatch("Invoke Organ72_AlphaEvolve for 3-qubit transverse-field Ising VQE") is None
    assert detect_polymath_science_pre_dispatch("Invoke Organ78_FalsificationIsomorphism linking Sheaf H^1 and Simpson's paradox") is None
    assert detect_explicit_named_organ("Invoke Organ76_FormalCodePhysics to run PySINDy demo")[0] == "Organ76_FormalCodePhysics"
    assert detect_explicit_named_organ("Invoke Organ78_FalsificationIsomorphism linking Sheaf H^1 and Simpson's paradox")[0] == "Organ78_FalsificationIsomorphism"
    bio_both = Organ74BioEngine().execute("Analyze DNA ATGGCTAGCAAAGGTGAAGAACTGTTCACCGGTGTGGTCCCGATCCTGGTCGAGCTGGATGGCTGA for ORF translation, SantaLucia Tm, and CRISPR Cas9 PAM sites")
    assert bio_both["verifier_status"] == "EXACT_VERIFIED" and "SantaLucia Tm=" in bio_both["summary"] and "CRISPR SpCas9 PAM hits=" in bio_both["summary"]

    h_chem = _detect_scientific_handoff("A benzene ring chemical structure with carboxylic acid group")
    assert h_chem["detected"] is True and h_chem["recommended_organ"] == "Organ73_ChemLab"
    h_q = _detect_scientific_handoff("A 2-qubit quantum circuit with Hadamard and CNOT gate")
    assert h_q["detected"] is True and h_q["recommended_organ"] == "Organ75_QuantumLab"

    assert len((REPO_ROOT / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines()) < 1000
    assert len((REPO_ROOT / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines()) < 2450

    new_files = [
        REPO_ROOT / "symbioteos" / "core" / "organ73_chemlab.py",
        REPO_ROOT / "symbioteos" / "core" / "organ74_bio_engine.py",
        REPO_ROOT / "symbioteos" / "core" / "organ75_quantum_lab.py",
        REPO_ROOT / "symbioteos" / "core" / "organ76_formal_code_physics.py",
        REPO_ROOT / "symbioteos" / "core" / "organ77_causal_strategy.py",
        REPO_ROOT / "symbioteos" / "core" / "organ78_falsification_isomorphism.py",
        REPO_ROOT / "symbioteos" / "core" / "organ72_frontier_templates.py",
        REPO_ROOT / "symbioteos" / "core" / "law35_mti_interruption.py",
        REPO_ROOT / "symbioteos" / "core" / "cognitive_bus_64d.py",
        REPO_ROOT / "symbioteos" / "organ_dispatcher.py",
        REPO_ROOT / "symbioteos" / "chat_orchestrator.py",
        REPO_ROOT / "symbioteos" / "http_routes.py",
        REPO_ROOT / "symbioteos" / "server.py",
        REPO_ROOT / "symbioteos" / "portal" / "app.js",
        REPO_ROOT / "tests" / "test_v50_polymath_intellect.py",
    ]
    for p in new_files:
        txt = p.read_text(encoding="utf-8")
        assert "\u2014" not in txt, f"Em dash found in {p}"
        assert "\u2013" not in txt, f"En dash found in {p}"
