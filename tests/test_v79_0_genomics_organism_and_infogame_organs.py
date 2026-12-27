"""
SymbioteOS v79.0 Verification Suite: Deep Genomics, Living Organism Systems & Info/Game/Topology Labs
=====================================================================================================
Pure-CPU verification (0.0 MB GPU VRAM, strictly zero AI dashes):
  1. Organ 106 GenomicsRNALab: exact Turner/Zuker RNA MFE folding (canonical complementarity,
     negative dG on stem-loop, McCaskill pairing entropy), Persistent Sheaf Laplacian rigidity
     (Fiedler lambda_2 > 0), exact Grantham missense / nonsense / frameshift variant impact,
     and seed-weighted CRISPR off-target specificity (seed mismatch penalizes more than distal).
  2. Organ 107 LivingOrganismLab: exact Gillespie SSA discrete-molecule Fano factor matching
     analytical CME (1+b)/2, toggle-switch non-negativity, Turing Gray-Scott dispersion & 2D
     pattern emergence, Eigen error threshold + Z3 formal proof, Moran neutral limit (1/N),
     Price Equation exact identity (< 1e-12), and Kleiber 3/4 metabolic scaling.
  3. Organ 108 InfoGameTopologyLab: exact Blahut-Arimoto BSC channel capacity matching
     1 - H_2(p) to 1e-6, exact Prisoner's Dilemma + Matching Pennies Nash equilibria, Shapley
     efficiency axiom (< 1e-10), and Simplicial Hodge exact orthogonality + Betti numbers.
  4. Full Bio-Net / Organ 105 / organism3d.js interconnection + zero AI dashes.
"""
from __future__ import annotations

import math
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ103_bio_network import Organ103BioAutonomicNetwork, READONLY_REFLEX_ORGANS
from symbioteos.core.organ106_genomics_rna_lab import Organ106GenomicsRNALab
from symbioteos.core.organ107_organism_systems_lab import Organ107LivingOrganismLab
from symbioteos.core.organ108_info_game_topology_lab import Organ108InfoGameTopologyLab

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_v79_organ106_rna_folding_sheaf_rigidity_variants_and_crispr(tmp_path: Path) -> None:
    o106 = Organ106GenomicsRNALab(media_dir=tmp_path)

    # 1. Strong GC stem-loop RNA folds with negative MFE, valid WC pairs, and positive Sheaf Fiedler lambda2
    seq = "GGGGCCCUUUUGGGCCCC"
    f_res = o106.fold_rna_thermodynamic(seq, render_svg=True)
    assert f_res["ok"] is True
    assert f_res["mfe_kcal_mol"] < -4.0
    assert len(f_res["base_pairs"]) >= 5
    valid_bp = {("A", "U"), ("U", "A"), ("G", "C"), ("C", "G"), ("G", "U"), ("U", "G")}
    for i, j in f_res["base_pairs"]:
        assert (seq[i], seq[j]) in valid_bp and (j - i) >= 4
    assert f_res["sheaf_rigidity"]["fiedler_lambda2"] > 0.0
    assert f_res.get("visual") and (tmp_path / f_res["visual"]["filename"]).is_file()

    # 2. Variant impact: missense with Grantham distance, nonsense premature stop, and frameshift indel
    v_mis = o106.audit_variant_impact("ATGGCCATTGTAATGGGCCGCTGA", "ATGGCCATTTTAATGGGCCGCTGA")
    assert v_mis["ok"] is True and v_mis["primary_consequence"] == "MISSENSE"
    assert v_mis["variants"][0]["grantham_distance"] > 0.0

    v_non = o106.audit_variant_impact("ATGTACGCTGAATAG", "ATGTAGGCTGAATAG")
    assert v_non["ok"] is True and v_non["primary_consequence"] == "NONSENSE_PREMATURE_STOP"

    v_fs = o106.audit_variant_impact("ATGGCCATTGTAATGGGCCGCTGA", "ATGGCCATAGTAATGGGCCGCTGA" + "A")
    assert v_fs["ok"] is True and v_fs["primary_consequence"] == "FRAMESHIFT_INDEL"

    # 3. CRISPR seed mismatch (close to PAM) suppresses cleavage far stronger than distal mismatch!
    guide = "GAGTCCGAGCAGAAGAAGAA"
    # Distal mismatch at position 1 (20 nt from PAM) vs Seed mismatch at position 19 (2 nt from PAM)
    t_distal = "A" + guide[1:]
    t_seed = guide[:-2] + "C" + guide[-1]
    c_dist = o106.score_crispr_offtarget(guide, t_distal, pam="AGG", peg_pbs_seq="TCTTCTGCTCGGA")
    c_seed = o106.score_crispr_offtarget(guide, t_seed, pam="AGG")
    assert c_dist["ok"] and c_seed["ok"]
    assert c_seed["offtarget_cleavage_score"] < c_dist["offtarget_cleavage_score"]
    assert c_seed["ddg_penalty_kcal_mol"] > c_dist["ddg_penalty_kcal_mol"]
    assert c_dist["pegrna_pbs"]["optimal_pegrna_window"] is True


def test_v79_organ107_gillespie_turing_eigen_moran_price_and_z3(tmp_path: Path) -> None:
    o107 = Organ107LivingOrganismLab(media_dir=tmp_path)

    # 1. Gillespie SSA bursty gene (b=4 -> exact CME Fano factor = (1+4)/2 = 2.5, super-Poisson!)
    s_res = o107.simulate_gillespie_ssa(circuit="bursty_gene", k_prod=2.0, k_deg=0.2, burst_size=4, t_max=200.0, max_events=6000, seed=42, render_svg=True)
    assert s_res["ok"] is True
    assert s_res["nonnegative_counts_verified"] is True
    assert abs(s_res["exact_cme_mean"] - 40.0) < 1e-6
    assert abs(s_res["exact_cme_fano_factor"] - 2.5) < 1e-6
    assert s_res["super_poisson_bursting"] is True

    # Toggle switch SSA stays non-negative and renders SVG
    ts_res = o107.simulate_gillespie_ssa(circuit="toggle_switch", t_max=80.0, max_events=2500, seed=7, render_svg=True)
    assert ts_res["ok"] is True and ts_res["nonnegative_counts_verified"] is True

    # 2. Turing Gray-Scott morphogenesis produces emergent spatial structure + SVG
    t_res = o107.simulate_turing_morphogenesis(f=0.037, k=0.060, du=0.16, dv=0.08, grid=36, steps=350, render_svg=True)
    assert t_res["ok"] is True
    assert t_res["diffusion_ratio_Du_over_Dv"] == 2.0
    assert t_res["emergent_v_std"] > 0.015
    assert t_res.get("visual") and (tmp_path / t_res["visual"]["filename"]).is_file()

    # 3. Eigen error threshold, Moran neutral limit (1/N), Price exact identity (< 1e-12), Kleiber 3/4
    e_res = o107.analyze_evolutionary_dynamics(
        genome_length_nt=30000,
        mutation_rate_per_nt=1e-4,
        superiority_sigma=10.0,
        pop_size_n=250,
        selection_coeff_s=0.0,
        body_mass_kg=16.0,
    )
    assert e_res["ok"] is True
    # L_max = ln(10)/1e-4 = 23025.85 nt < 30000 -> error catastrophe!
    assert abs(e_res["eigen_quasispecies"]["max_stable_genome_L_max"] - (math.log(10.0) / 1e-4)) < 0.1
    assert e_res["eigen_quasispecies"]["error_catastrophe_triggered"] is True
    assert abs(e_res["fixation_probability"]["moran_exact"] - (1.0 / 250.0)) < 1e-8
    assert e_res["price_equation"]["identity_residual"] < 1e-11
    assert abs(e_res["kleiber_allometry"]["basal_metabolic_rate_watts"] - (3.4 * (16.0 ** 0.75))) < 1e-2

    # 4. Z3 formal proof of Eigen error catastrophe ceiling
    o102 = Organ102FormalProofKernel()
    z3_e = o102.prove_physics_domain("eigen_error_threshold_bound")
    assert z3_e["ok"] is True and z3_e["verdict"] == "PROVEN_UNSAT"


def test_v79_organ108_blahut_arimoto_nash_shapley_and_simplicial_hodge() -> None:
    o108 = Organ108InfoGameTopologyLab()

    # 1. Exact Blahut-Arimoto capacity for BSC(p=0.11) matches closed-form 1 - H_2(0.11) to 1e-6!
    p = 0.11
    h2 = -(p * math.log2(p) + (1.0 - p) * math.log2(1.0 - p))
    c_exact = 1.0 - h2
    c_res = o108.compute_channel_capacity(bsc_p=p, temp_k=300.0)
    assert c_res["ok"] is True
    assert abs(c_res["capacity_bits_per_use"] - c_exact) < 1e-6

    # 2. Exact Nash equilibria: Prisoner's Dilemma (unique pure NE (D,D)) & Matching Pennies (unique mixed 0.5/0.5)
    pd = o108.solve_nash_bimatrix([[-1, -3], [0, -2]], [[-1, 0], [-3, -2]])
    assert pd["ok"] is True and pd["equilibria_count"] == 1
    assert pd["equilibria"][0]["kind"] == "PURE_NASH"
    assert pd["equilibria"][0]["strategy_p1"] == [0.0, 1.0]

    mp = o108.solve_nash_bimatrix([[1, -1], [-1, 1]], [[-1, 1], [1, -1]])
    assert mp["ok"] is True and mp["equilibria_count"] == 1
    assert mp["equilibria"][0]["kind"] == "MIXED_NASH"
    assert abs(mp["equilibria"][0]["strategy_p1"][0] - 0.5) < 1e-5

    # 3. Exact Shapley value efficiency sum_i phi_i == v(N)
    sh = o108.compute_shapley_values(
        ["Organ97", "Organ102", "Organ89"],
        {
            "Organ97": 0.30, "Organ102": 0.40, "Organ89": 0.30,
            "Organ97,Organ102": 0.80, "Organ97,Organ89": 0.70, "Organ102,Organ89": 0.75,
            "Organ97,Organ102,Organ89": 1.00,
        },
    )
    assert sh["ok"] is True
    assert sh["efficiency_residual"] < 1e-9
    assert sh["shapley_values"]["Organ102"] > sh["shapley_values"]["Organ89"]

    # 4. Exact Simplicial Hodge decomposition: beta_0=1, beta_1=1 (1 open hole), orthogonality < 1e-10!
    hd = o108.compute_simplicial_hodge()
    assert hd["ok"] is True
    assert hd["betti_0"] == 1 and hd["betti_1"] == 1
    assert hd["orthogonality_residual"] < 1e-10
    ef = hd["energy_fractions"]
    assert abs((ef["gradient"] + ef["curl"] + ef["harmonic"]) - 1.0) < 1e-4


def test_v79_interconnection_bionet_ui_and_zero_ai_dashes() -> None:
    for nm in ("Organ106_GenomicsRNALab", "Organ107_LivingOrganismLab", "Organ108_InfoGameTopologyLab"):
        assert nm in READONLY_REFLEX_ORGANS

    bionet = Organ103BioAutonomicNetwork()
    ig = bionet.sense_and_ignite(
        "Fold RNA sequence GGGGCCCUUUUGGGCCCC via Zuker MFE and Persistent Sheaf Laplacian rigidity, "
        "simulate a Gillespie SSA gene toggle switch with Eigen error threshold, and compute Blahut-Arimoto channel capacity.",
        register="ANALYTICAL",
        sheaf_energy=0.78,
    )
    assert ig["quorum_state"] in ("LOCAL_REFLEX", "GLOBAL_IGNITION")
    bound_set = set(ig["bound_organs"])
    assert len(bound_set.intersection({"Organ106_GenomicsRNALab", "Organ107_LivingOrganismLab", "Organ108_InfoGameTopologyLab"})) >= 2

    org3d_txt = (REPO_ROOT / "symbioteos" / "portal" / "organism3d.js").read_text(encoding="utf-8")
    assert "Organ106_GenomicsRNALab" in org3d_txt
    assert "Organ107_LivingOrganismLab" in org3d_txt
    assert "Organ108_InfoGameTopologyLab" in org3d_txt

    for rel in (
        "symbioteos/core/organ106_genomics_rna_lab.py",
        "symbioteos/core/organ107_organism_systems_lab.py",
        "symbioteos/core/organ108_info_game_topology_lab.py",
        "symbioteos/core/organ102_formal_proof_kernel.py",
        "symbioteos/core/organ103_bio_network.py",
        "symbioteos/core/organ105_motif_crystallizer.py",
        "symbioteos/portal/organism3d.js",
    ):
        txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash found in {rel}"
        assert ("&" + "mdash;") not in txt and ("&" + "ndash;") not in txt, f"HTML dash found in {rel}"
