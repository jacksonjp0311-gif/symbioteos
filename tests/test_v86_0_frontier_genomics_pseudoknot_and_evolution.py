"""SymbioteOS v86.0 Tests: Frontier RNA Pseudoknots, Ionic Salt, Co-Transcriptional, mRNA/Splice, CRISPR Base-Editing, Phylogenetics & Hopfield-Ninio Proofreading (0 MB VRAM)."""
from __future__ import annotations

import math
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.frontier_genetics_biophysics import compute_ionic_salt_correction
from symbioteos.core.organ106_genomics_rna_lab import Organ106GenomicsRNALab
from symbioteos.core.organ107_organism_systems_lab import Organ107LivingOrganismLab
from symbioteos.core.organ74_bio_engine import Organ74BioEngine

REPO = Path(__file__).resolve().parent.parent


def test_organ106_v2_pseudoknot_ionic_salt_cotranscriptional_and_mrna_audit(tmp_path: Path):
    o106 = Organ106GenomicsRNALab(media_dir=tmp_path)

    # 1. Classic H-type pseudoknot motif: Stem1 (GCGCGC...GCGCGC) with loop pairing downstream (AAAACCCCC...GGGGG)
    pk_seq = "GGGGGGAAAGGGGGGAAACCCCCCAAACCCCCC"
    # Craft an unambiguous H-type crossing sequence: Stem1 = pos 0..5 pairs 13..18, Loop1 = pos 7..11 (CCCCC) pairs 22..26 (GGGGG)
    h_type_seq = "GCGCGCACCCCCUGCGCGCAAGGGGGG"
    res_pk = o106.fold_rna_pseudoknot(h_type_seq, temp_c=37.0, na_mM=150.0, mg_mM=2.0, render_svg=True)
    assert res_pk["ok"] is True
    assert res_pk["gpu_vram_mb"] == 0.0
    assert res_pk["salt_correction"]["mg_mM"] == 2.0
    assert res_pk["salt_correction"]["na_mM"] == 150.0
    assert res_pk["visual"] is not None and (tmp_path / res_pk["visual"]["filename"]).is_file()
    assert res_pk["sheaf_rigidity"]["fiedler_lambda2"] > 0.0
    # Verify ionic salt shift: higher Mg2+ stabilizes free energy vs low salt
    low_salt = compute_ionic_salt_correction(n_pairs=10, gc_fraction=0.6, na_mM=20.0, mg_mM=0.0)
    hi_mg = compute_ionic_salt_correction(n_pairs=10, gc_fraction=0.6, na_mM=150.0, mg_mM=10.0)
    assert hi_mg["dg_salt_kcal_mol"] < low_salt["dg_salt_kcal_mol"]
    assert hi_mg["tm_shift_c"] > low_salt["tm_shift_c"]

    # Check crossing pseudoknot detection on explicit H-type hairpin + downstream complementary tail
    pk_clean = o106.fold_rna_pseudoknot("GGGGCCAACCCCCUUGGCCAAAAGGGGG", temp_c=37.0, na_mM=150.0, mg_mM=5.0, render_svg=False)
    assert pk_clean["ok"] is True
    assert pk_clean["pseudoknot_detected"] is True
    assert "[" in pk_clean["dot_bracket_pseudoknot"] and "]" in pk_clean["dot_bracket_pseudoknot"]
    assert pk_clean["crossing_arc_intersections"] > 0

    # 2. Co-transcriptional 5'->3' folding path
    cotx = o106.cotranscriptional_fold(
        "GGGAAACCCAAAGGGUUUCCCAAAGGGAAACCCUUUGGGCCC",
        step_nt=10,
        temp_c=37.0,
        na_mM=150.0,
        mg_mM=2.0,
    )
    assert cotx["ok"] is True
    assert cotx["steps_simulated"] >= 3
    assert cotx["frames"][-1]["length_nt"] == 42

    # 3. mRNA CAI, uridine TLR7/8 risk, 5' dG, and splice/Kozak motif scanner
    mrna = o106.audit_mrna_and_regulation("GCCACCAUGGGCCUGAAGGUGCUGAAGCUGCUGAGGUAAGUAAUAAA")
    assert mrna["ok"] is True
    assert 0.5 < mrna["human_cai"] <= 1.0
    assert len(mrna["regulatory_motifs"]["kozak_sites"]) >= 1
    assert len(mrna["regulatory_motifs"]["poly_a_signals"]) >= 1
    assert mrna["sequence_info_content_bits"] >= 0.0


def test_organ74_v2_crispr_base_editing_bystander_audit():
    o74 = Organ74BioEngine()
    dna = "ATGGCCAGACTGCAAGTCACTGGTCAGTCGGATCCCGG"
    abe = o74.audit_base_editing(dna, editor="ABE")
    assert abe["ok"] is True
    assert abe["editor"] == "ABE"
    assert abe["conversion"] == "A->G"
    assert abe["total_editable_sites"] >= 1
    top = abe["top_candidates"][0]
    assert all(4 <= p <= 8 for p in top["editable_positions_in_window"])
    assert top["pam"].endswith("GG")

    cbe = o74.audit_base_editing(dna, editor="CBE")
    assert cbe["ok"] is True
    assert cbe["conversion"] == "C->T"
    assert cbe["total_editable_sites"] >= 1


def test_organ107_v2_phylogeny_dnds_kinetic_proofreading_and_epigenetics(tmp_path: Path):
    o107 = Organ107LivingOrganismLab(media_dir=tmp_path)

    # 1. Phylogeny (K2P + Neighbor-Joining Newick + SVG Cladogram) + Nei-Gojobori dN/dS
    seqs = {
        "Human_Ref": "ATGGCCATTGTAATGGGCCGCTGCAAGGGTGCCCGACTG",
        "Chimp_Hom": "ATGGCTATTGTAATGGGTCGCTGCAAGGGTGCTCGACTG",  # mostly synonymous 3rd-base transitions => purifying selection!
        "Mouse_Hom": "ATGGCCATCGTGATGGGCCGCTGGAAGGGTGCCCGACTG",
        "Zebrafish": "ATGGCAATTGTACTGGGTCGTTGAAAAGGCGCTCGCTCG",
    }
    ph = o107.analyze_phylogeny_and_selection(seqs, render_svg=True)
    assert ph["ok"] is True
    assert ph["newick"].endswith(";")
    assert "Human_Ref" in ph["newick"] and "Zebrafish" in ph["newick"]
    dn = ph["nei_gojobori_primary_pair"]
    assert dn["dS"] > 0.0
    assert dn["dN_over_dS"] < 0.75
    assert dn["selection_regime"] == "PURIFYING_SELECTION"
    assert ph["visual"] is not None and (tmp_path / ph["visual"]["filename"]).is_file()

    # 2. Hopfield-Ninio Kinetic Proofreading exact physics
    kp = o107.simulate_kinetic_proofreading(ddg_kcal_mol=4.2, stages=2, temp_c=37.0, atp_dg_kcal_mol=12.0)
    assert kp["ok"] is True
    assert math.isclose(kp["f_proofread"], kp["f_equilibrium"] ** 3, rel_tol=1e-9)
    assert kp["error_reduction_factor"] > 1e5
    assert kp["thermodynamically_feasible_per_atp"] is True

    # 3. DNMT1/TET CpG Methylation Markov Chain & Kauffman NK Epistasis
    ep = o107.simulate_epigenetics_and_epistasis(e_maint=0.95, e_denovo=0.05, d_tet=0.04, n_loci=6, k_epistasis=2, seed=107)
    assert ep["ok"] is True
    pi = ep["cpg_methylation_markov"]["stationary_U_H_M"]
    assert math.isclose(sum(pi), 1.0, abs_tol=1e-3)
    assert ep["cpg_methylation_markov"]["epigenetic_memory_half_life_divisions"] > 1.0
    assert ep["nk_epistasis_landscape"]["total_genotypes"] == 64
    assert ep["nk_epistasis_landscape"]["local_optima_count"] >= 1

    # 4. Zero AI dashes in frontier_genetics_biophysics.py
    txt = (REPO / "symbioteos" / "core" / "frontier_genetics_biophysics.py").read_text(encoding="utf-8")
    assert "\u2014" not in txt and "\u2013" not in txt
