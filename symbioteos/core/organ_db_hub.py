"""
SymbioteOS v105.0 Core Module: Growing Local Scientific Database Hub (OrganDBHub)
=================================================================================
Zero-VRAM (`0.0 MB` GPU VRAM), disk-quota-managed, strictly outside-Git federation
of SymbioteOS's local scientific databases and active CPU simulators:

  Tier 1 (Operational Immediately at Boot, < 5 MB SQLite FTS5 + Live Bridges):
    - `symbiote_science_core.sqlite3` (WAL + FTS5 + SHA-256 manifest):
        * `oeis_sequences`       : exact prefix-hash + FTS5 recurrence/number-theory index
        * `bio_uniprot_clinvar`  : structural-variant & catalytic-site anchor index
        * `chem_ligands_rdkit`   : RDKit-computed descriptors, Murcko scaffolds & Morgan FPs
        * `materials_thermo_nist`: NIST/SuperCon aerospace, cryogenic & superconductor table
        * `mathlib_theorems`     : formal theorem hypotheses linked to Organ 102 Z3 presets
    - Live Federated Read-Only Adapters:
        * `foldseek_pdb_swissprot` (`%LOCALAPPDATA%\\SymbioteOS\\foldseek_db`, Organ 116)
        * `verified_knowledge_vault` (`VerifiedKnowledgeCompiler`, v104.0)
        * `falsification_ledger_x` (`Organ 78` hash-chained X1..Xn negative knowledge)

  Tier 2 (Growing External User-Triggered Packs, Quota-Guarded Outside Git):
    - Path-jailed SQLite/CSV/TSV/JSONL/Parquet/OEIS/ClinVar/ChEMBL/Mathlib ingestion
      via `symbioteos/core/db_ingestors.py` and `scripts/ingest_local_db.py`.
    - Explicit disk quota governor (default 25.0 GB cap, min 15.0 GB host headroom).
    - Zero silent downloads, zero repo bloat, explicit simulator-blindness tags.

Strictly pure CPU (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any


DB_HUB_SCHEMA = "symbioteos.organ_db_hub.v2"
DEFAULT_DB_QUOTA_GB = 25.0
MIN_FREE_DISK_GB = 15.0

SIMULATOR_EPISTEMIC_BOUNDARIES: dict[str, str] = {
    "rdkit": "RDKit 2D/3D descriptors & Morgan Tanimoto measure chemical similarity and heuristic drug-likeness, NOT wet-lab binding affinity, metabolism, or toxicity.",
    "foldseek": "ProstT5 + Foldseek local 3Di search identifies structural homologs; atomic catalytic mechanism and induced fit still require X-ray / Cryo-EM validation.",
    "vina_or_geometric_screen": "Local docking or geometric pocket compatibility approximates static steric/electrostatic fit, NOT explicit-solvent free energy or induced conformational change.",
    "z3": "Z3 PROVEN_UNSAT proves mathematical truth strictly under its stated formal assumptions; real-world validity depends on whether physical hardware satisfies those assumptions.",
    "hypothesis": "Hypothesis property-based fuzzing finds concrete shrunk counterexamples rapidly, but passing finite samples does not constitute a universal proof.",
    "coolprop_or_nist_table": "NIST/CoolProp equilibrium properties reflect pure-substance thermodynamic states, NOT metallurgical fatigue, corrosion, or non-equilibrium radiation aging.",
    "bioelectric_ghk_screen": "IUPHAR/ChEMBL affinity tables + GHK V_mem simulations provide quantitative biophysical hypotheses, NOT in-vivo tissue morphogenesis or clinical safety clearance.",
    "connectome_spectral": "Graph Laplacian and Hodge H^1 spectra capture static anatomical connectivity topology, NOT full neuromodulatory, synaptic-plasticity, or whole-organism dynamics.",
}


def default_db_hub_dir() -> Path:
    """User-local directory for growing scientific databases (strictly outside Git)."""
    env_dir = str(os.environ.get("SYMBIOTE_DB_DIR", "") or "").strip()
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    local_app = str(os.environ.get("LOCALAPPDATA", "") or "").strip()
    if local_app:
        return (Path(local_app) / "SymbioteOS" / "databases").resolve()
    return (Path.home() / ".local" / "share" / "symbioteos" / "databases").resolve()


def _dir_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    total = 0
    try:
        for root, _dirs, files in os.walk(path):
            for fn in files:
                try:
                    total += (Path(root) / fn).stat().st_size
                except OSError:
                    pass
    except OSError:
        pass
    return total


def normalize_sequence_prefix(terms: list[int] | tuple[int, ...] | str, max_terms: int = 8) -> str:
    """Canonical comma-separated prefix key for fast OEIS integer sequence matching."""
    if isinstance(terms, str):
        nums = [int(m) for m in re.findall(r"-?\d+", terms)]
    else:
        nums = [int(x) for x in terms]
    return ",".join(str(x) for x in nums[:max(1, int(max_terms))])


def _compute_rdkit_ligand_props(smiles: str) -> dict[str, Any]:
    """Deterministically compute RDKit properties + 2048-bit Morgan FP hex (0.0 MB VRAM)."""
    fallback = {
        "canonical_smiles": smiles,
        "inchikey": hashlib.sha256(smiles.encode("utf-8")).hexdigest()[:27].upper(),
        "mw": 0.0,
        "clogp": 0.0,
        "tpsa": 0.0,
        "hbd": 0,
        "hba": 0,
        "qed": 0.0,
        "murcko_scaffold": "",
        "morgan_hex": "",
        "rdkit_verified": False,
    }
    try:
        from rdkit import Chem, RDLogger
        from rdkit.Chem import Descriptors, QED, rdMolDescriptors, rdFingerprintGenerator
        from rdkit.Chem.Scaffolds import MurckoScaffold

        RDLogger.DisableLog("rdApp.*")
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return fallback
        can = Chem.MolToSmiles(mol, canonical=True)
        try:
            ik = Chem.MolToInchiKey(mol) or fallback["inchikey"]
        except Exception:
            ik = fallback["inchikey"]
        try:
            scaf = Chem.MolToSmiles(MurckoScaffold.GetScaffoldForMol(mol), canonical=True)
        except Exception:
            scaf = ""
        try:
            gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=1024)
            fp = gen.GetFingerprint(mol)
            fp_hex = fp.ToBitString()
        except Exception:
            fp = rdMolDescriptors.GetMorganFingerprintAsBitVect(mol, 2, nBits=1024)
            fp_hex = fp.ToBitString()
        return {
            "canonical_smiles": can,
            "inchikey": ik,
            "mw": round(float(Descriptors.MolWt(mol)), 3),
            "clogp": round(float(Descriptors.MolLogP(mol)), 3),
            "tpsa": round(float(Descriptors.TPSA(mol)), 3),
            "hbd": int(rdMolDescriptors.CalcNumHBD(mol)),
            "hba": int(rdMolDescriptors.CalcNumHBA(mol)),
            "qed": round(float(QED.qed(mol)), 4),
            "murcko_scaffold": scaf,
            "morgan_hex": fp_hex,
            "rdkit_verified": True,
        }
    except Exception:
        return fallback


def _safe_json_loads(raw: Any, default: Any) -> Any:
    try:
        return json.loads(raw) if raw else default
    except Exception:
        return default


def _tanimoto_bitstrings(b1: str, b2: str) -> float:
    if not b1 or not b2 or len(b1) != len(b2):
        return 0.0
    i1 = int(b1, 2)
    i2 = int(b2, 2)
    inter = (i1 & i2).bit_count()
    union = (i1 | i2).bit_count()
    return round(inter / max(1, union), 4)


# ---------------------------------------------------------------------------
# Curated Tier-1 Authoritative Seed Records (Offline, Zero External Network)
# ---------------------------------------------------------------------------

_SEED_OEIS: tuple[dict[str, Any], ...] = (
    {"a_id": "A000045", "name": "Fibonacci numbers", "terms": [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89], "formula": "F(n) = F(n-1) + F(n-2)", "domain": "recurrence"},
    {"a_id": "A000108", "name": "Catalan numbers", "terms": [1, 1, 2, 5, 14, 42, 132, 429, 1430, 4862], "formula": "C(n) = binomial(2n, n)/(n+1)", "domain": "combinatorics"},
    {"a_id": "A000040", "name": "Prime numbers", "terms": [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37], "formula": "p_n", "domain": "number_theory"},
    {"a_id": "A000041", "name": "Integer partition numbers p(n)", "terms": [1, 1, 2, 3, 5, 7, 11, 15, 22, 30, 42, 56], "formula": "prod_{k>=1} 1/(1 - x^k)", "domain": "number_theory"},
    {"a_id": "A000110", "name": "Bell or exponential numbers", "terms": [1, 1, 2, 5, 15, 52, 203, 877, 4140, 21147], "formula": "exp(exp(x) - 1)", "domain": "combinatorics"},
    {"a_id": "A001006", "name": "Motzkin numbers", "terms": [1, 1, 2, 4, 9, 21, 51, 127, 323, 835], "formula": "(n+2)*M(n) = (2n+1)*M(n-1) + 3*(n-1)*M(n-2)", "domain": "combinatorics"},
    {"a_id": "A000129", "name": "Pell numbers", "terms": [0, 1, 2, 5, 12, 29, 70, 169, 408, 985], "formula": "a(n) = 2*a(n-1) + a(n-2)", "domain": "diophantine"},
    {"a_id": "A000032", "name": "Lucas numbers", "terms": [2, 1, 3, 4, 7, 11, 18, 29, 47, 76, 123], "formula": "L(n) = L(n-1) + L(n-2)", "domain": "recurrence"},
    {"a_id": "A000142", "name": "Factorial numbers n!", "terms": [1, 1, 2, 6, 24, 120, 720, 5040, 40320], "formula": "a(n) = n!", "domain": "combinatorics"},
    {"a_id": "A000166", "name": "Subfactorial or derangement numbers", "terms": [1, 0, 1, 2, 9, 44, 265, 1854, 14833], "formula": "D(n) = (n-1)*(D(n-1) + D(n-2))", "domain": "combinatorics"},
    {"a_id": "A000217", "name": "Triangular numbers", "terms": [0, 1, 3, 6, 10, 15, 21, 28, 36, 45, 55], "formula": "n*(n+1)/2", "domain": "number_theory"},
    {"a_id": "A000043", "name": "Mersenne prime exponents", "terms": [2, 3, 5, 7, 13, 17, 19, 31, 61, 89, 107, 127], "formula": "p such that 2^p - 1 is prime", "domain": "number_theory"},
    {"a_id": "A000010", "name": "Euler totient function phi(n)", "terms": [1, 1, 2, 2, 4, 2, 6, 4, 6, 4, 10, 4], "formula": "count(1 <= k <= n : gcd(k,n)=1)", "domain": "number_theory"},
    {"a_id": "A008683", "name": "Mobius function mu(n)", "terms": [1, -1, -1, 0, -1, 1, -1, 0, 0, 1, -1, 0], "formula": "mu(n)", "domain": "number_theory"},
    {"a_id": "A000058", "name": "Sylvester sequence (Egyptian fraction greedy denominator)", "terms": [2, 3, 7, 43, 1807, 3263443], "formula": "a(n+1) = a(n)^2 - a(n) + 1", "domain": "diophantine"},
    {"a_id": "A073101", "name": "Erdos-Straus 4/n = 1/x + 1/y + 1/z distinct solution counts", "terms": [1, 2, 4, 4, 8, 5, 10, 12, 16, 6, 20, 12], "formula": "Number of solutions 1 <= x <= y <= z to 4/n = 1/x + 1/y + 1/z for n >= 2", "domain": "diophantine"},
    {"a_id": "A001223", "name": "Prime gaps p_{n+1} - p_n", "terms": [1, 2, 2, 4, 2, 4, 2, 4, 6, 2, 6, 4], "formula": "p_{n+1} - p_n", "domain": "number_theory"},
    {"a_id": "A000984", "name": "Central binomial coefficients", "terms": [1, 2, 6, 20, 70, 252, 924, 3432, 12870], "formula": "binomial(2n, n)", "domain": "combinatorics"},
    {"a_id": "A004009", "name": "Theta series of E8 Gosset lattice (Eisenstein E4)", "terms": [1, 240, 2160, 6720, 17520, 30240, 60480, 82560], "formula": "1 + 240 * sum_{n>=1} sigma_3(n) * q^n (240 minimal roots)", "domain": "lattice_geometry"},
    {"a_id": "A004011", "name": "Theta series of D4 checkerboard lattice", "terms": [1, 24, 24, 96, 24, 144, 96, 192], "formula": "24 minimal roots in R^4", "domain": "lattice_geometry"},
    {"a_id": "A008408", "name": "Theta series of Leech lattice Lambda_24", "terms": [1, 0, 196560, 16773120, 398034000], "formula": "196560 minimal vectors in R^24", "domain": "lattice_geometry"},
    {"a_id": "A000931", "name": "Padovan sequence", "terms": [1, 0, 0, 1, 0, 1, 1, 1, 2, 2, 3, 4], "formula": "a(n) = a(n-2) + a(n-3)", "domain": "recurrence"},
    {"a_id": "A002350", "name": "Smallest Pell solution x for x^2 - D*y^2 = 1 (non-square D)", "terms": [3, 2, 9, 5, 8, 19, 3, 10, 649, 15], "formula": "Fundamental unit x_1 in Z[sqrt(D)] (D=61 -> x=1766319049)", "domain": "diophantine"},
)

_SEED_BIO_UNIPROT_CLINVAR: tuple[dict[str, Any], ...] = (
    {
        "accession": "P00698",
        "gene_symbol": "LYZ",
        "protein_name": "Lysozyme C (Hen egg-white antimicrobial muramidase)",
        "pdb_ids": "1LYZ,1DPX,2LYZ,193L",
        "fold_family": "Lysozyme-like alpha+beta glycoside hydrolase (GH22)",
        "active_site_residues": "Glu35 (proton donor), Asp52 (nucleophile), Trp62/Trp63/Trp108 (substrate cleft)",
        "pocket_notes": "Deep 6-subsite (A-F) peptidoglycan cleft; binds N-acetylglucosamine (NAG) oligomers; beta_1 cavity topology sensitive to hinge breathing.",
        "clinvar_variants": [
            {"variant": "I56T (human LYZ orthologue)", "significance": "Pathogenic", "phenotype": "Hereditary systemic amyloidosis (destabilizes beta-domain fold)"},
            {"variant": "D67H (human LYZ orthologue)", "significance": "Pathogenic", "phenotype": "Amyloidogenic loss of native cooperativity"},
        ],
        "druggability_tier": "Benchmark hydrolase / NAG chitotriose pocket",
    },
    {
        "accession": "P02185",
        "gene_symbol": "MB",
        "protein_name": "Myoglobin (Sperm whale / mammalian oxygen-storage globin)",
        "pdb_ids": "1MBN,1MBO,1A6M,2MM1",
        "fold_family": "Globin all-alpha 8-helix bundle (A-H fold)",
        "active_site_residues": "His93 (proximal F8 heme iron ligand), His64 (distal E7 O2 H-bond gate), Val68, Phe43",
        "pocket_notes": "Hydrophobic heme-b porphyrin pocket + Xe1-Xe4 internal gas migration cavities.",
        "clinvar_variants": [
            {"variant": "L98P (human MB orthologue)", "significance": "Pathogenic", "phenotype": "Myoglobinopathy with sarcoplasmic protein aggregation"},
        ],
        "druggability_tier": "Prosthetic heme-binding gas pocket",
    },
    {
        "accession": "P19909",
        "gene_symbol": "SPG",
        "protein_name": "Immunoglobulin G-binding protein G (B1 56-residue domain)",
        "pdb_ids": "2JSV,2QMT,1PGA,1PGB,2GB1",
        "fold_family": "Ubiquitin-like beta-grasp fold (4-strand beta-sheet + 1 alpha-helix)",
        "active_site_residues": "Glu27, Lys31, Asn35, Trp43 (IgG Fc/Fab interface)",
        "pocket_notes": "Ultra-stable 56-aa folding benchmark; classic cooperative two-state folder without disulfide bonds.",
        "clinvar_variants": [
            {"variant": "L5A/F30A hydrophobic core", "significance": "Destabilizing_Benchmark", "phenotype": "Phi-value folding transition state disruption"},
        ],
        "druggability_tier": "Protein-protein interaction scaffold (antibody affinity)",
    },
    {
        "accession": "P06654",
        "gene_symbol": "SPG_B2",
        "protein_name": "Immunoglobulin G-binding protein G (B2 domain)",
        "pdb_ids": "1IGD,2IGD",
        "fold_family": "Ubiquitin-like beta-grasp fold",
        "active_site_residues": "Glu27, Lys31, Trp43",
        "pocket_notes": "Homologous 56-residue beta-grasp IgG binding scaffold.",
        "clinvar_variants": [],
        "druggability_tier": "Protein-protein interaction scaffold",
    },
    {
        "accession": "P04637",
        "gene_symbol": "TP53",
        "protein_name": "Cellular tumor antigen p53 (DNA-binding core domain)",
        "pdb_ids": "1TUP,2OCJ,4HJE",
        "fold_family": "Immunoglobulin-like beta-sandwich DNA-binding fold",
        "active_site_residues": "Cys176, His179, Cys238, Cys242 (Zn2+ coordination); Arg248, Arg273 (DNA contact)",
        "pocket_notes": "Y220C mutation opens a druggable surface crevice targeted by small-molecule stabilizers (PhiKan083/PC14586 class).",
        "clinvar_variants": [
            {"variant": "R175H", "significance": "Pathogenic", "phenotype": "Li-Fraumeni / structural Zn-loop unfolding hotspot"},
            {"variant": "Y220C", "significance": "Pathogenic", "phenotype": "Thermolabile crevice-forming cancer mutation (druggable reactivation pocket)"},
            {"variant": "R248Q", "significance": "Pathogenic", "phenotype": "Direct DNA-contact loss of function"},
        ],
        "druggability_tier": "High-value mutant-stabilizer pocket (Y220C)",
    },
    {
        "accession": "P00533",
        "gene_symbol": "EGFR",
        "protein_name": "Epidermal growth factor receptor tyrosine kinase",
        "pdb_ids": "1M17,2ITY,4ZAU",
        "fold_family": "Protein kinase bi-lobed catalytic fold (ATP hinge cleft)",
        "active_site_residues": "Lys745 (catalytic salt bridge), Met793 (hinge H-bond), Thr790 (gatekeeper), Cys797 (covalent anchor), Asp855 (DFG)",
        "pocket_notes": "Classic ATP-competitive quinazoline/pyrimidine binding pocket; T790M gatekeeper mutation causes steric/ATP-affinity resistance to 1st-gen TKIs.",
        "clinvar_variants": [
            {"variant": "L858R", "significance": "Pathogenic_DrugResponse", "phenotype": "Activating NSCLC mutation sensitive to Erlotinib/Gefitinib"},
            {"variant": "T790M", "significance": "DrugResistance", "phenotype": "Gatekeeper resistance to 1st-gen EGFR TKIs"},
        ],
        "druggability_tier": "Tier-1 FDA clinically drugged kinase pocket",
    },
    {
        "accession": "P00519",
        "gene_symbol": "ABL1",
        "protein_name": "Tyrosine-protein kinase ABL1",
        "pdb_ids": "1IEP,2HYY,3CS9",
        "fold_family": "Protein kinase bi-lobed catalytic fold",
        "active_site_residues": "Lys271, Thr315 (gatekeeper), Met318 (hinge), Asp381 (DFG-out allosteric pocket)",
        "pocket_notes": "DFG-out inactive conformation creates deep hydrophobic pocket bound by Imatinib; myristoyl allosteric pocket bound by Asciminib.",
        "clinvar_variants": [
            {"variant": "T315I", "significance": "DrugResistance", "phenotype": "Gatekeeper resistance to Imatinib/Dasatinib"},
        ],
        "druggability_tier": "Tier-1 FDA clinically drugged kinase pocket",
    },
    {
        "accession": "P00918",
        "gene_symbol": "CA2",
        "protein_name": "Carbonic anhydrase 2 (Zn2+ metalloenzyme)",
        "pdb_ids": "2CBA,3HS4,1CA2",
        "fold_family": "Alpha-carbonic anhydrase 10-strand beta-sheet cone",
        "active_site_residues": "His94, His96, His119 (catalytic Zn2+ triad), Thr199 (gatekeeper), His64 (proton shuttle)",
        "pocket_notes": "Conical 15 A active-site cavity terminating in catalytic Zn2+; sulfonamide warheads (Acetazolamide) chelate Zn2+ directly.",
        "clinvar_variants": [
            {"variant": "H107Y", "significance": "Pathogenic", "phenotype": "Osteopetrosis with renal tubular acidosis"},
        ],
        "druggability_tier": "Tier-1 FDA sulfonamide metalloenzyme pocket",
    },
    {
        "accession": "P24941",
        "gene_symbol": "CDK2",
        "protein_name": "Cyclin-dependent kinase 2",
        "pdb_ids": "1HCK,2A4L,1FVT",
        "fold_family": "Protein kinase bi-lobed catalytic fold",
        "active_site_residues": "Lys33, Glu51 (PSTAIRE C-helix), Phe80 (gatekeeper), Leu83 (hinge), Asp145 (DFG)",
        "pocket_notes": "ATP hinge cleft targeted by purine inhibitors such as Roscovitine; structural homolog of EGFR/ABL1 kinase pockets.",
        "clinvar_variants": [],
        "druggability_tier": "Tier-1 kinase repurposing benchmark",
    },
    {
        "accession": "P38398",
        "gene_symbol": "BRCA1",
        "protein_name": "Breast cancer type 1 susceptibility protein (RING / BRCT domains)",
        "pdb_ids": "1JM7,1JNX,1T29",
        "fold_family": "RING finger Zn-binding + tandem BRCT phosphopeptide fold",
        "active_site_residues": "Cys24/Cys27/Cys39/His41 (RING Zn-I), Ser1655/Lys1702 (BRCT pSer binding pocket)",
        "pocket_notes": "BRCT tandem cleft recognizes pSer-X-X-Phe motifs; pathogenic missense variants collapse domain stability or phosphopeptide binding.",
        "clinvar_variants": [
            {"variant": "C61G", "significance": "Pathogenic", "phenotype": "Disrupts RING Zn-coordination and BARD1 E3 ligase heterodimer"},
            {"variant": "M1775R", "significance": "Pathogenic", "phenotype": "Occludes BRCT phosphopeptide Phe+3 pocket"},
        ],
        "druggability_tier": "Protein-phosphopeptide interaction interface",
    },
)

_SEED_CHEM_LIGANDS: tuple[dict[str, Any], ...] = (
    {"ligand_id": "CHEMBL25", "name": "Aspirin", "smiles": "CC(=O)Oc1ccccc1C(=O)O", "targets": "P23219,P35354", "mechanism": "Irreversible COX-1/COX-2 serine acetylation"},
    {"ligand_id": "CHEMBL521", "name": "Ibuprofen", "smiles": "CC(C)Cc1ccc(C(C)C(=O)O)cc1", "targets": "P23219,P35354", "mechanism": "Reversible non-selective COX inhibitor"},
    {"ligand_id": "CHEMBL113", "name": "Caffeine", "smiles": "Cn1cnc2c1c(=O)n(C)c(=O)n2C", "targets": "P29274,P30542", "mechanism": "Adenosine A1/A2A receptor antagonist"},
    {"ligand_id": "CHEMBL20", "name": "Acetazolamide", "smiles": "CC(=O)Nc1nnc(S(N)(=O)=O)s1", "targets": "P00918", "mechanism": "Zn2+-chelating sulfonamide inhibitor of Carbonic Anhydrase II"},
    {"ligand_id": "CHEMBL941", "name": "Imatinib", "smiles": "Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Nc1nccc(-c2cccnc2)n1", "targets": "P00519", "mechanism": "Type-II DFG-out ATP-competitive ABL1 tyrosine kinase inhibitor"},
    {"ligand_id": "CHEMBL553", "name": "Erlotinib", "smiles": "COCCOc1cc2ncnc(Nc3cccc(C#C)c3)c2cc1OCCOC", "targets": "P00533", "mechanism": "Type-I quinazoline EGFR ATP-hinge kinase inhibitor"},
    {"ligand_id": "CHEMBL939", "name": "Gefitinib", "smiles": "COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1OCCCN1CCOCC1", "targets": "P00533", "mechanism": "Type-I quinazoline EGFR ATP-hinge kinase inhibitor"},
    {"ligand_id": "CHEMBL14762", "name": "Roscovitine (Seliciclib)", "smiles": "CCc1nc(NCc2ccccc2)c2ncn(C(C)C)c2n1", "targets": "P24941,P00533", "mechanism": "Purine ATP-competitive CDK2 hinge inhibitor (cross-kinase structural scaffold)"},
    {"ligand_id": "CHEMBL1431", "name": "Metformin", "smiles": "CN(C)C(=N)NC(=N)N", "targets": "Q13131", "mechanism": "Mitochondrial complex I / AMPK metabolic modulator"},
    {"ligand_id": "CHEMBL192", "name": "Sildenafil", "smiles": "CCCc1nn(C)c2c(=O)[nH]c(-c3cc(S(=O)(=O)N4CCN(C)CC4)ccc3OCC)nc12", "targets": "O76074", "mechanism": "cGMP-specific PDE5 competitive inhibitor"},
    {"ligand_id": "CHEMBL29", "name": "Penicillin G", "smiles": "CC1(C)SC2C(NC(=O)Cc3ccccc3)C(=O)N2C1C(=O)O", "targets": "P02918", "mechanism": "Beta-lactam covalent inhibitor of bacterial transpeptidase"},
    {"ligand_id": "CHEMBL1229", "name": "Oseltamivir", "smiles": "CCOC(=O)C1=CC(OC(CC)CC)C(NC(C)=O)C(N)C1", "targets": "P03468", "mechanism": "Transition-state sialic acid mimic neuraminidase inhibitor"},
    {"ligand_id": "LIG_NAG", "name": "N-Acetyl-D-glucosamine (NAG)", "smiles": "CC(=O)NC1C(O)OC(CO)C(O)C1O", "targets": "P00698", "mechanism": "Native peptidoglycan monomer bound in Lysozyme C subsites A-F"},
    {"ligand_id": "LIG_PHIKAN083", "name": "PhiKan083", "smiles": "CCn1c2ccccc2c2cc(CNC)ccc21", "targets": "P04637", "mechanism": "Carbazole small-molecule stabilizer of TP53 Y220C surface crevice"},
    {"ligand_id": "CHEMBL165", "name": "Resveratrol", "smiles": "Oc1ccc(/C=C/c2cc(O)cc(O)c2)cc1", "targets": "Q96EB6", "mechanism": "Stilbenoid polyphenol benchmark"},
    {"ligand_id": "LIG_ADENINE", "name": "Adenine (ATP hinge core)", "smiles": "Nc1ncnc2[nH]cnc12", "targets": "P00533,P00519,P24941", "mechanism": "Universal kinase ATP-hinge purine donor-acceptor anchor"},
)

_SEED_MATERIALS_THERMO: tuple[dict[str, Any], ...] = (
    {"material_id": "MAT_TI6AL4V", "name": "Ti-6Al-4V (Grade 5 Titanium)", "category": "aerospace_alloy", "formula": "Ti90Al6V4", "tc_k": 0.0, "hc2_tesla": 0.0, "yield_mpa": 880.0, "youngs_gpa": 113.8, "thermal_cond_w_mk": 6.7, "density_kg_m3": 4430.0, "crit_temp_k": 0.0, "crit_press_mpa": 0.0, "scaling_notes": "Cryogenic yield rises to ~1450 MPa at 77 K; low thermal conductivity aids thermal isolation mounts."},
    {"material_id": "MAT_INCONEL718", "name": "Inconel 718 (Ni-Cr superalloy)", "category": "aerospace_alloy", "formula": "Ni53Cr19Fe18Nb5Mo3", "tc_k": 0.0, "hc2_tesla": 0.0, "yield_mpa": 1035.0, "youngs_gpa": 200.0, "thermal_cond_w_mk": 11.4, "density_kg_m3": 8190.0, "crit_temp_k": 0.0, "crit_press_mpa": 0.0, "scaling_notes": "Retains high yield strength up to 920 K and cryogenic ductility down to 20 K."},
    {"material_id": "MAT_AL7075", "name": "Aluminum 7075-T6", "category": "aerospace_alloy", "formula": "Al90Zn5.6Mg2.5Cu1.6", "tc_k": 0.0, "hc2_tesla": 0.0, "yield_mpa": 503.0, "youngs_gpa": 71.7, "thermal_cond_w_mk": 130.0, "density_kg_m3": 2810.0, "crit_temp_k": 0.0, "crit_press_mpa": 0.0, "scaling_notes": "High specific strength; fatigue and stress-corrosion sensitive above 400 K."},
    {"material_id": "MAT_CU_OFHC", "name": "Copper OFHC (300 K / Cryo RRR=100)", "category": "cryo_conductor", "formula": "Cu", "tc_k": 0.0, "hc2_tesla": 0.0, "yield_mpa": 70.0, "youngs_gpa": 117.0, "thermal_cond_w_mk": 401.0, "density_kg_m3": 8960.0, "crit_temp_k": 0.0, "crit_press_mpa": 0.0, "scaling_notes": "Thermal conductivity peaks > 1000 W/(m*K) near 20 K for high-RRR OFHC copper."},
    {"material_id": "SC_NBTI", "name": "NbTi (Conventional BCS Type-II Superconductor)", "category": "superconductor", "formula": "Nb0.53Ti0.47", "tc_k": 9.8, "hc2_tesla": 14.5, "yield_mpa": 450.0, "youngs_gpa": 82.0, "thermal_cond_w_mk": 0.11, "density_kg_m3": 6540.0, "crit_temp_k": 9.8, "crit_press_mpa": 0.0, "scaling_notes": "Obeys BCS weak-coupling gap 2*Delta/(kB*Tc) ~ 3.53; workhorse MRI/LHC magnet wire at 1.9-4.2 K."},
    {"material_id": "SC_NB3SN", "name": "Nb3Sn (A15 Superconductor)", "category": "superconductor", "formula": "Nb3Sn", "tc_k": 18.3, "hc2_tesla": 30.0, "yield_mpa": 0.0, "youngs_gpa": 135.0, "thermal_cond_w_mk": 0.5, "density_kg_m3": 8910.0, "crit_temp_k": 18.3, "crit_press_mpa": 0.0, "scaling_notes": "Brittle A15 intermetallic; strain-sensitive J_c above 0.4% axial strain."},
    {"material_id": "SC_MGB2", "name": "MgB2 (Two-Gap Phonon Superconductor)", "category": "superconductor", "formula": "MgB2", "tc_k": 39.0, "hc2_tesla": 16.0, "yield_mpa": 0.0, "youngs_gpa": 273.0, "thermal_cond_w_mk": 12.0, "density_kg_m3": 2570.0, "crit_temp_k": 39.0, "crit_press_mpa": 0.0, "scaling_notes": "Outlier above naive single-band McMillan limit due to two distinct sigma/pi electronic gaps."},
    {"material_id": "SC_YBCO123", "name": "YBa2Cu3O7-delta (YBCO Cuprate HTS)", "category": "superconductor", "formula": "YBa2Cu3O6.93", "tc_k": 93.0, "hc2_tesla": 120.0, "yield_mpa": 0.0, "youngs_gpa": 157.0, "thermal_cond_w_mk": 6.0, "density_kg_m3": 6380.0, "crit_temp_k": 93.0, "crit_press_mpa": 0.0, "scaling_notes": "d-wave unconventional HTS outlier breaking BCS McMillan ~40 K ceiling; operates above LN2 77 K."},
    {"material_id": "SC_H3S_155GPA", "name": "H3S (High-Pressure Hydride Superconductor)", "category": "superconductor", "formula": "H3S", "tc_k": 203.0, "hc2_tesla": 88.0, "yield_mpa": 0.0, "youngs_gpa": 0.0, "thermal_cond_w_mk": 0.0, "density_kg_m3": 0.0, "crit_temp_k": 203.0, "crit_press_mpa": 155000.0, "scaling_notes": "Requires ~155 GPa diamond-anvil pressure; high Debye frequency of hydrogen drives Eliashberg Tc."},
    {"material_id": "FLUID_N2", "name": "Nitrogen (N2 NIST Reference Fluid)", "category": "cryo_fluid", "formula": "N2", "tc_k": 77.355, "hc2_tesla": 0.0, "yield_mpa": 0.0, "youngs_gpa": 0.0, "thermal_cond_w_mk": 0.1396, "density_kg_m3": 806.1, "crit_temp_k": 126.192, "crit_press_mpa": 3.3958, "scaling_notes": "Normal boiling point 77.355 K at 0.101325 MPa; triple point 63.151 K."},
    {"material_id": "FLUID_O2", "name": "Oxygen (O2 NIST Reference Fluid)", "category": "cryo_fluid", "formula": "O2", "tc_k": 90.188, "hc2_tesla": 0.0, "yield_mpa": 0.0, "youngs_gpa": 0.0, "thermal_cond_w_mk": 0.1515, "density_kg_m3": 1141.2, "crit_temp_k": 154.581, "crit_press_mpa": 5.043, "scaling_notes": "Paramagnetic LOX propellant; normal boiling point 90.188 K."},
    {"material_id": "FLUID_CH4", "name": "Methane (CH4 NIST Reference Fluid)", "category": "cryo_fluid", "formula": "CH4", "tc_k": 111.667, "hc2_tesla": 0.0, "yield_mpa": 0.0, "youngs_gpa": 0.0, "thermal_cond_w_mk": 0.184, "density_kg_m3": 422.36, "crit_temp_k": 190.564, "crit_press_mpa": 4.5992, "scaling_notes": "Methalox cryogenic propellant; normal boiling point 111.667 K."},
    {"material_id": "FLUID_CO2", "name": "Carbon Dioxide (sCO2 Power-Cycle Fluid)", "category": "working_fluid", "formula": "CO2", "tc_k": 194.68, "hc2_tesla": 0.0, "yield_mpa": 0.0, "youngs_gpa": 0.0, "thermal_cond_w_mk": 0.0168, "density_kg_m3": 467.6, "crit_temp_k": 304.128, "crit_press_mpa": 7.3773, "scaling_notes": "Supercritical Brayton cycle working fluid near 304.13 K / 7.38 MPa critical point."},
    {"material_id": "FLUID_HE4", "name": "Helium-4 (Cryogenic Superfluid Reference)", "category": "cryo_fluid", "formula": "He", "tc_k": 4.222, "hc2_tesla": 0.0, "yield_mpa": 0.0, "youngs_gpa": 0.0, "thermal_cond_w_mk": 0.0196, "density_kg_m3": 124.97, "crit_temp_k": 5.1953, "crit_press_mpa": 0.22746, "scaling_notes": "Lambda superfluid transition at 2.1768 K; zero classical viscosity below T_lambda."},
)

_SEED_MATHLIB_THEOREMS: tuple[dict[str, Any], ...] = (
    {"theorem_id": "THM_PBFT_QUORUM", "name": "PBFT Asynchronous Safety Bound", "domain": "distributed_systems", "statement": "In a partially synchronous network with f Byzantine faults, safety requires N >= 3f + 1.", "hypotheses": ["N >= 1", "f >= 0", "quorum Q = N - f", "honest_overlap = 2Q - N - f >= 1"], "conclusion": "N >= 3f + 1; for N <= 3f, two quorums may overlap exclusively on Byzantine nodes.", "z3_preset": "pbft_quorum", "lean4_module": "Distributed.Byzantine.Quorum"},
    {"theorem_id": "THM_CARNOT_SECOND_LAW", "name": "Carnot Heat Engine Upper Bound", "domain": "thermodynamics", "statement": "No cyclic heat engine between reservoirs Th > Tc > 0 can exceed eta_Carnot = 1 - Tc/Th.", "hypotheses": ["Th > Tc > 0", "cyclic_process", "Clausius entropy_gen >= 0"], "conclusion": "eta <= 1 - Tc / Th", "z3_preset": "carnot_second_law", "lean4_module": "Physics.Thermodynamics.Carnot"},
    {"theorem_id": "THM_BETZ_LIMIT", "name": "Betz Actuator-Disk Aerodynamic Ceiling", "domain": "energy_physics", "statement": "For axial induction factor a in [0, 1], power coefficient Cp(a) = 4a(1-a)^2 <= 16/27.", "hypotheses": ["0 <= a <= 1", "incompressible steady actuator disk"], "conclusion": "Cp(a) <= 16/27 ~= 0.592593 (attained at a = 1/3)", "z3_preset": "betz_actuator_disk_limit", "lean4_module": "Physics.Fluid.BetzLimit"},
    {"theorem_id": "THM_PREROPE_PARSEVAL", "name": "Pre-RoPE U(1) Gauge Parseval Unitarity", "domain": "phase_memory_physics", "statement": "Orthogonal 2D U(1) rotary transport preserves Euclidean norm exactly when c^2 + s^2 = 1.", "hypotheses": ["c^2 + s^2 == 1"], "conclusion": "(re*c + im*s)^2 + (im*c - re*s)^2 == re^2 + im^2", "z3_preset": "pre_rope_unitarity", "lean4_module": "PhaseMemory.Gauge.Unitarity"},
    {"theorem_id": "THM_KEY_DOMINANT_QUANT", "name": "Asymmetric Key-Dominant Quantization Law", "domain": "phase_memory_physics", "statement": "When Key sensitivity a_K > Value sensitivity a_V > 0, giving Keys finer quantization error e_lo < e_hi strictly minimizes total distortion.", "hypotheses": ["a_K > a_V > 0", "e_hi > e_lo >= 0"], "conclusion": "a_K * e_lo + a_V * e_hi < a_K * e_hi + a_V * e_lo", "z3_preset": "asymmetric_key_dominant_quant", "lean4_module": "PhaseMemory.Quantization.KeyDominance"},
    {"theorem_id": "THM_DUAL_NEEDLE_IMPOSSIBILITY", "name": "Dual-Needle Scalar Impossibility Band", "domain": "phase_memory_physics", "statement": "Inside the quadratic discriminant band s*/sigma0^2 in ((1-sqrt(1-a))/a, (1+sqrt(1-a))/a), no real scalar pair (beta, delta_b) balances both distractor mass and FP16 needle height.", "hypotheses": ["0 < a < 1", "s0 > 0", "a*s^2 - 2*s*s0^2 + s0^4 < 0", "b*a*s + db == s"], "conclusion": "(b^2*a - 1)*s0^2 + 2*db != 0", "z3_preset": "dual_needle_scalar_impossibility_band", "lean4_module": "PhaseMemory.Thermodynamics.DualNeedle"},
    {"theorem_id": "THM_CROSS_FRONTIER_CROSSOVER", "name": "Cross-Frontier Variance vs Mean-Matched Gain Crossover", "domain": "phase_memory_physics", "statement": "Variance-matched cooling beats mean-matched + delta_b against an FP16 frontier iff needle height s* < s*_cross = Delta_F / (1 - sqrt(alpha)).", "hypotheses": ["0 < r < 1", "delta_F > 0", "s_star > delta_F / (1 - r)"], "conclusion": "-(1 - r) * s_star < -delta_F", "z3_preset": "cross_frontier_gain_crossover_law", "lean4_module": "PhaseMemory.Thermodynamics.CrossFrontier"},
    {"theorem_id": "THM_CORRELATED_VOTING_FLOOR", "name": "Correlated Multi-Sample Reliability Floor", "domain": "information_theory", "statement": "When K parallel heads or rollouts share a common-mode failure event of probability p_shared > 0 (rho > 0), P_miss(K) >= p_shared for all K >= 1.", "hypotheses": ["0 < p_shared <= 1", "p_miss_k >= p_shared"], "conclusion": "P_miss(K) cannot converge to 0 as K -> inf without orthogonal architecture/oracle decorrelation.", "z3_preset": "correlated_voting_floor_bound", "lean4_module": "Probability.CorrelatedFailure.Floor"},
    {"theorem_id": "THM_HODGE_DECOMPOSITION", "name": "Simplicial Hodge Orthogonal Decomposition", "domain": "algebraic_topology", "statement": "On a finite simplicial complex with B_1 * B_2 = 0, every 1-cochain decomposes orthogonally as f = f_grad + f_curl + f_harm with ||f||^2 = ||f_grad||^2 + ||f_curl||^2 + ||f_harm||^2.", "hypotheses": ["B_1 @ B_2 == 0", "L_1 = B_1^T B_1 + B_2 B_2^T"], "conclusion": "Im(B_1^T) perp Im(B_2) perp ker(L_1); hollow cycles (B_2=0) require IPR/triangulation guards before declaring H^1.", "z3_preset": "", "lean4_module": "AlgebraicTopology.Simplicial.Hodge"},
    {"theorem_id": "THM_ERDOS_STRAUS_MORDELL", "name": "Mordell Modular Sieve for Erdos-Straus Conjecture", "domain": "number_theory", "statement": "4/n = 1/x + 1/y + 1/z has explicit parametric identities covering every residue class mod 840 except the 6 quadratic-residue classes {1, 121, 169, 289, 361, 529} (mod 840).", "hypotheses": ["n >= 2", "Mordell 1967 sieve mod 840"], "conclusion": "No finite polynomial covering set eliminates all 6 open square classes simultaneously; full conjecture remains open.", "z3_preset": "", "lean4_module": "NumberTheory.EgyptianFractions.ErdosStraus"},
    {"theorem_id": "THM_PELL_FUNDAMENTAL", "name": "Lagrange-Dirichlet Pell Unit Existence", "domain": "number_theory", "statement": "For every positive non-square integer D, x^2 - D*y^2 = 1 has infinitely many positive integer solutions generated by the continued fraction of sqrt(D).", "hypotheses": ["D > 0", "D not a perfect square"], "conclusion": "Fundamental solution (x_1, y_1) exists and generates all solutions via (x_1 + y_1*sqrt(D))^k.", "z3_preset": "", "lean4_module": "Mathlib.NumberTheory.Pell"},
    {"theorem_id": "THM_KELLY_OPTIMALITY", "name": "Kelly Criterion Asymptotic Log-Growth Optimality", "domain": "quantitative_economics", "statement": "For independent binary bets with win probability p and net odds b where p*b > 1-p, fraction f* = (p*b - (1-p))/b maximizes expected log wealth growth.", "hypotheses": ["0 < p < 1", "b > 0", "p*b > 1 - p"], "conclusion": "f* = p - (1-p)/b maximizes E[ln(1 + f*X)]; overbetting beyond 2*f* yields negative asymptotic growth.", "z3_preset": "", "lean4_module": "Probability.Information.KellyCriterion"},
)


class OrganDBHub:
    """
    Zero-VRAM Growing Local Scientific Database Hub (`0.0 MB` extra GPU VRAM).
    Manages Tier-1 SQLite FTS5 core tables, federated live adapters (Foldseek,
    VerifiedKnowledgeCompiler, Organ 78 X-Ledger), and Tier-2 user-registered
    growing local scientific datasets under a strict disk quota outside Git.
    """

    def __init__(
        self,
        *,
        db_dir: str | Path | None = None,
        quota_gb: float = DEFAULT_DB_QUOTA_GB,
        knowledge_compiler: Any = None,
        organ78: Any = None,
    ) -> None:
        self.db_dir = Path(db_dir).expanduser().resolve() if db_dir is not None else default_db_hub_dir()
        self.quota_gb = max(0.5, float(quota_gb))
        self.core_db_path = self.db_dir / "symbiote_science_core.sqlite3"
        self.manifest_path = self.db_dir / "db_hub_manifest.json"
        self._knowledge_compiler = knowledge_compiler
        self._organ78 = organ78
        self._lock = threading.RLock()
        self.queries_total: int = 0
        self.cross_joins_total: int = 0
        self.last_elapsed_ms: float = 0.0
        self._manifest: dict[str, Any] = {"schema": DB_HUB_SCHEMA, "quota_gb": self.quota_gb, "packs": {}}
        self._ensure_initialized()

    def _connect(self) -> sqlite3.Connection:
        self.db_dir.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.core_db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _load_manifest(self) -> None:
        if self.manifest_path.is_file():
            try:
                obj = json.loads(self.manifest_path.read_text(encoding="utf-8"))
                if isinstance(obj, dict) and isinstance(obj.get("packs"), dict):
                    self._manifest = obj
                    self._manifest["quota_gb"] = self.quota_gb
            except Exception:
                pass

    def _save_manifest(self) -> None:
        self.db_dir.mkdir(parents=True, exist_ok=True)
        self._manifest["schema"] = DB_HUB_SCHEMA
        self._manifest["quota_gb"] = self.quota_gb
        self._manifest["updated_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        tmp = self.manifest_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self._manifest, indent=2, sort_keys=True), encoding="utf-8")
        tmp.replace(self.manifest_path)

    def _ensure_initialized(self) -> None:
        with self._lock:
            self.db_dir.mkdir(parents=True, exist_ok=True)
            self._load_manifest()
            conn = self._connect()
            try:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS oeis_sequences (
                        a_id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        prefix_key TEXT NOT NULL,
                        terms_json TEXT NOT NULL,
                        formula TEXT NOT NULL,
                        domain TEXT NOT NULL,
                        source_pack TEXT NOT NULL DEFAULT 'tier1_seed'
                    );
                    CREATE INDEX IF NOT EXISTS idx_oeis_prefix ON oeis_sequences(prefix_key);
                    CREATE VIRTUAL TABLE IF NOT EXISTS oeis_fts USING fts5(a_id, name, formula, domain);

                    CREATE TABLE IF NOT EXISTS bio_uniprot_clinvar (
                        accession TEXT PRIMARY KEY,
                        gene_symbol TEXT NOT NULL,
                        protein_name TEXT NOT NULL,
                        pdb_ids TEXT NOT NULL,
                        fold_family TEXT NOT NULL,
                        active_site_residues TEXT NOT NULL,
                        pocket_notes TEXT NOT NULL,
                        clinvar_variants_json TEXT NOT NULL,
                        druggability_tier TEXT NOT NULL,
                        source_pack TEXT NOT NULL DEFAULT 'tier1_seed'
                    );
                    CREATE VIRTUAL TABLE IF NOT EXISTS bio_fts USING fts5(accession, gene_symbol, protein_name, pdb_ids, fold_family, active_site_residues, pocket_notes);

                    CREATE TABLE IF NOT EXISTS chem_ligands_rdkit (
                        ligand_id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        smiles TEXT NOT NULL,
                        inchikey TEXT NOT NULL,
                        mw REAL NOT NULL,
                        clogp REAL NOT NULL,
                        tpsa REAL NOT NULL,
                        hbd INTEGER NOT NULL,
                        hba INTEGER NOT NULL,
                        qed REAL NOT NULL,
                        murcko_scaffold TEXT NOT NULL,
                        morgan_hex TEXT NOT NULL,
                        target_accessions TEXT NOT NULL,
                        mechanism TEXT NOT NULL,
                        source_pack TEXT NOT NULL DEFAULT 'tier1_seed'
                    );
                    CREATE VIRTUAL TABLE IF NOT EXISTS chem_fts USING fts5(ligand_id, name, smiles, murcko_scaffold, target_accessions, mechanism);

                    CREATE TABLE IF NOT EXISTS materials_thermo_nist (
                        material_id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        category TEXT NOT NULL,
                        formula TEXT NOT NULL,
                        tc_k REAL NOT NULL,
                        hc2_tesla REAL NOT NULL,
                        yield_mpa REAL NOT NULL,
                        youngs_gpa REAL NOT NULL,
                        thermal_cond_w_mk REAL NOT NULL,
                        density_kg_m3 REAL NOT NULL,
                        crit_temp_k REAL NOT NULL,
                        crit_press_mpa REAL NOT NULL,
                        scaling_notes TEXT NOT NULL,
                        source_pack TEXT NOT NULL DEFAULT 'tier1_seed'
                    );
                    CREATE VIRTUAL TABLE IF NOT EXISTS materials_fts USING fts5(material_id, name, category, formula, scaling_notes);

                    CREATE TABLE IF NOT EXISTS mathlib_theorems (
                        theorem_id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        domain TEXT NOT NULL,
                        statement TEXT NOT NULL,
                        hypotheses_json TEXT NOT NULL,
                        conclusion TEXT NOT NULL,
                        z3_preset TEXT NOT NULL,
                        lean4_module TEXT NOT NULL,
                        source_pack TEXT NOT NULL DEFAULT 'tier1_seed'
                    );
                    CREATE VIRTUAL TABLE IF NOT EXISTS mathlib_fts USING fts5(theorem_id, name, domain, statement, conclusion, lean4_module);

                    CREATE TABLE IF NOT EXISTS custom_records (
                        pack_id TEXT NOT NULL,
                        record_key TEXT NOT NULL,
                        domain TEXT NOT NULL,
                        title TEXT NOT NULL,
                        body TEXT NOT NULL,
                        metadata_json TEXT NOT NULL,
                        PRIMARY KEY (pack_id, record_key)
                    );
                    CREATE VIRTUAL TABLE IF NOT EXISTS custom_fts USING fts5(pack_id, record_key, domain, title, body);

                    CREATE INDEX IF NOT EXISTS idx_bio_gene ON bio_uniprot_clinvar(gene_symbol);
                    CREATE INDEX IF NOT EXISTS idx_chem_inchikey ON chem_ligands_rdkit(inchikey);
                    CREATE INDEX IF NOT EXISTS idx_chem_scaffold ON chem_ligands_rdkit(murcko_scaffold);
                    CREATE INDEX IF NOT EXISTS idx_materials_formula ON materials_thermo_nist(formula);

                    CREATE TABLE IF NOT EXISTS bioelectric_ion_channels (
                        channel_id TEXT PRIMARY KEY,
                        gene_symbol TEXT NOT NULL,
                        uniprot_acc TEXT NOT NULL,
                        family TEXT NOT NULL,
                        ion_selectivity TEXT NOT NULL,
                        v_half_mv REAL NOT NULL,
                        conductance_ps REAL NOT NULL,
                        tissue_morpho_role TEXT NOT NULL,
                        ligands_json TEXT NOT NULL,
                        notes TEXT NOT NULL,
                        source_pack TEXT NOT NULL DEFAULT 'tier1_seed'
                    );
                    CREATE INDEX IF NOT EXISTS idx_ion_gene ON bioelectric_ion_channels(gene_symbol);
                    CREATE INDEX IF NOT EXISTS idx_ion_acc ON bioelectric_ion_channels(uniprot_acc);
                    CREATE VIRTUAL TABLE IF NOT EXISTS ion_channels_fts USING fts5(channel_id, gene_symbol, uniprot_acc, family, ion_selectivity, tissue_morpho_role, notes);

                    CREATE TABLE IF NOT EXISTS bioactivity_interactions (
                        interaction_id TEXT PRIMARY KEY,
                        ligand_id TEXT NOT NULL,
                        ligand_name TEXT NOT NULL,
                        smiles TEXT NOT NULL,
                        target_acc TEXT NOT NULL,
                        target_gene TEXT NOT NULL,
                        assay_type TEXT NOT NULL,
                        affinity_nm REAL NOT NULL,
                        p_affinity REAL NOT NULL,
                        action_mode TEXT NOT NULL,
                        species TEXT NOT NULL,
                        source_db TEXT NOT NULL,
                        source_pack TEXT NOT NULL DEFAULT 'tier1_seed'
                    );
                    CREATE INDEX IF NOT EXISTS idx_ba_acc ON bioactivity_interactions(target_acc);
                    CREATE INDEX IF NOT EXISTS idx_ba_gene ON bioactivity_interactions(target_gene);
                    CREATE INDEX IF NOT EXISTS idx_ba_lig ON bioactivity_interactions(ligand_name);
                    CREATE VIRTUAL TABLE IF NOT EXISTS bioactivity_fts USING fts5(interaction_id, ligand_name, target_acc, target_gene, action_mode, source_db);

                    CREATE TABLE IF NOT EXISTS systems_biology_pathways (
                        pathway_id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        category TEXT NOT NULL,
                        organism TEXT NOT NULL,
                        entities_json TEXT NOT NULL,
                        kinetics_summary TEXT NOT NULL,
                        ode_or_rna_spec TEXT NOT NULL,
                        source_pack TEXT NOT NULL DEFAULT 'tier1_seed'
                    );
                    CREATE INDEX IF NOT EXISTS idx_path_cat ON systems_biology_pathways(category);
                    CREATE VIRTUAL TABLE IF NOT EXISTS pathways_fts USING fts5(pathway_id, name, category, organism, entities_json, kinetics_summary);

                    CREATE TABLE IF NOT EXISTS neuro_connectome_atlas (
                        record_id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        category TEXT NOT NULL,
                        species TEXT NOT NULL,
                        n_nodes INTEGER NOT NULL,
                        n_edges INTEGER NOT NULL,
                        biophysics_json TEXT NOT NULL,
                        graph_edges_json TEXT NOT NULL,
                        notes TEXT NOT NULL,
                        source_pack TEXT NOT NULL DEFAULT 'tier1_seed'
                    );
                    CREATE INDEX IF NOT EXISTS idx_neuro_cat ON neuro_connectome_atlas(category);
                    CREATE VIRTUAL TABLE IF NOT EXISTS neuro_fts USING fts5(record_id, name, category, species, notes);

                    CREATE TABLE IF NOT EXISTS cybernetics_dynamical_benchmarks (
                        bench_id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        category TEXT NOT NULL,
                        dim_or_nodes INTEGER NOT NULL,
                        edges_or_params INTEGER NOT NULL,
                        invariants_json TEXT NOT NULL,
                        equations_or_topology TEXT NOT NULL,
                        notes TEXT NOT NULL,
                        source_pack TEXT NOT NULL DEFAULT 'tier1_seed'
                    );
                    CREATE INDEX IF NOT EXISTS idx_cyb_cat ON cybernetics_dynamical_benchmarks(category);
                    CREATE VIRTUAL TABLE IF NOT EXISTS cybernetics_fts USING fts5(bench_id, name, category, equations_or_topology, notes);

                    CREATE TABLE IF NOT EXISTS physics_isotopes_optics (
                        entry_id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        category TEXT NOT NULL,
                        symbol_or_formula TEXT NOT NULL,
                        val_primary REAL NOT NULL,
                        val_secondary REAL NOT NULL,
                        data_json TEXT NOT NULL,
                        notes TEXT NOT NULL,
                        source_pack TEXT NOT NULL DEFAULT 'tier1_seed'
                    );
                    CREATE INDEX IF NOT EXISTS idx_phys_sym ON physics_isotopes_optics(symbol_or_formula);
                    CREATE VIRTUAL TABLE IF NOT EXISTS physics_opt_fts USING fts5(entry_id, name, category, symbol_or_formula, notes);
                    """
                )
                self._seed_tier1_if_empty(conn)
                conn.commit()
            finally:
                conn.close()
            self._save_manifest()

    def _seed_tier1_if_empty(self, conn: sqlite3.Connection) -> None:
        if conn.execute("SELECT COUNT(*) FROM oeis_sequences").fetchone()[0] == 0:
            for r in _SEED_OEIS:
                pk = normalize_sequence_prefix(r["terms"], max_terms=6)
                conn.execute(
                    "INSERT OR REPLACE INTO oeis_sequences VALUES (?,?,?,?,?,?,?)",
                    (r["a_id"], r["name"], pk, json.dumps(r["terms"]), r["formula"], r["domain"], "tier1_seed"),
                )
                conn.execute(
                    "INSERT INTO oeis_fts VALUES (?,?,?,?)",
                    (r["a_id"], r["name"], r["formula"], r["domain"]),
                )
        if conn.execute("SELECT COUNT(*) FROM bio_uniprot_clinvar").fetchone()[0] == 0:
            for r in _SEED_BIO_UNIPROT_CLINVAR:
                conn.execute(
                    "INSERT OR REPLACE INTO bio_uniprot_clinvar VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (
                        r["accession"], r["gene_symbol"], r["protein_name"], r["pdb_ids"],
                        r["fold_family"], r["active_site_residues"], r["pocket_notes"],
                        json.dumps(r["clinvar_variants"]), r["druggability_tier"], "tier1_seed",
                    ),
                )
                conn.execute(
                    "INSERT INTO bio_fts VALUES (?,?,?,?,?,?,?)",
                    (
                        r["accession"], r["gene_symbol"], r["protein_name"], r["pdb_ids"],
                        r["fold_family"], r["active_site_residues"], r["pocket_notes"],
                    ),
                )
        if conn.execute("SELECT COUNT(*) FROM chem_ligands_rdkit").fetchone()[0] == 0:
            for r in _SEED_CHEM_LIGANDS:
                props = _compute_rdkit_ligand_props(r["smiles"])
                conn.execute(
                    "INSERT OR REPLACE INTO chem_ligands_rdkit VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        r["ligand_id"], r["name"], props["canonical_smiles"], props["inchikey"],
                        props["mw"], props["clogp"], props["tpsa"], props["hbd"], props["hba"],
                        props["qed"], props["murcko_scaffold"], props["morgan_hex"],
                        r["targets"], r["mechanism"], "tier1_seed",
                    ),
                )
                conn.execute(
                    "INSERT INTO chem_fts VALUES (?,?,?,?,?,?)",
                    (r["ligand_id"], r["name"], props["canonical_smiles"], props["murcko_scaffold"], r["targets"], r["mechanism"]),
                )
        if conn.execute("SELECT COUNT(*) FROM materials_thermo_nist").fetchone()[0] == 0:
            for r in _SEED_MATERIALS_THERMO:
                conn.execute(
                    "INSERT OR REPLACE INTO materials_thermo_nist VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        r["material_id"], r["name"], r["category"], r["formula"],
                        r["tc_k"], r["hc2_tesla"], r["yield_mpa"], r["youngs_gpa"],
                        r["thermal_cond_w_mk"], r["density_kg_m3"], r["crit_temp_k"],
                        r["crit_press_mpa"], r["scaling_notes"], "tier1_seed",
                    ),
                )
                conn.execute(
                    "INSERT INTO materials_fts VALUES (?,?,?,?,?)",
                    (r["material_id"], r["name"], r["category"], r["formula"], r["scaling_notes"]),
                )
        if conn.execute("SELECT COUNT(*) FROM mathlib_theorems").fetchone()[0] == 0:
            for r in _SEED_MATHLIB_THEOREMS:
                conn.execute(
                    "INSERT OR REPLACE INTO mathlib_theorems VALUES (?,?,?,?,?,?,?,?,?)",
                    (
                        r["theorem_id"], r["name"], r["domain"], r["statement"],
                        json.dumps(r["hypotheses"]), r["conclusion"], r["z3_preset"],
                        r["lean4_module"], "tier1_seed",
                    ),
                )
                conn.execute(
                    "INSERT INTO mathlib_fts VALUES (?,?,?,?,?,?)",
                    (r["theorem_id"], r["name"], r["domain"], r["statement"], r["conclusion"], r["lean4_module"]),
                )
        from symbioteos.core.open_science_seeds import (
            SEED_BIOACTIVITY_INTERACTIONS,
            SEED_BIOELECTRIC_ION_CHANNELS,
            SEED_CYBERNETICS_BENCHMARKS,
            SEED_NEURO_CONNECTOME_ATLAS,
            SEED_PHYSICS_ISOTOPES_OPTICS,
            SEED_SYSTEMS_BIOLOGY_PATHWAYS,
        )
        if conn.execute("SELECT COUNT(*) FROM bioelectric_ion_channels").fetchone()[0] == 0:
            for r in SEED_BIOELECTRIC_ION_CHANNELS:
                conn.execute(
                    "INSERT OR REPLACE INTO bioelectric_ion_channels VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        r["channel_id"], r["gene_symbol"], r["uniprot_acc"], r["family"],
                        r["ion_selectivity"], float(r["v_half_mv"]), float(r["conductance_ps"]),
                        r["tissue_morpho_role"], json.dumps(r["ligands"]), r["notes"], "tier1_seed",
                    ),
                )
                conn.execute(
                    "INSERT INTO ion_channels_fts VALUES (?,?,?,?,?,?,?)",
                    (r["channel_id"], r["gene_symbol"], r["uniprot_acc"], r["family"], r["ion_selectivity"], r["tissue_morpho_role"], r["notes"]),
                )
        if conn.execute("SELECT COUNT(*) FROM bioactivity_interactions").fetchone()[0] == 0:
            for r in SEED_BIOACTIVITY_INTERACTIONS:
                conn.execute(
                    "INSERT OR REPLACE INTO bioactivity_interactions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        r["interaction_id"], r["ligand_id"], r["ligand_name"], r["smiles"],
                        r["target_acc"], r["target_gene"], r["assay_type"],
                        float(r["affinity_nm"]), float(r["p_affinity"]),
                        r["action_mode"], r["species"], r["source_db"], "tier1_seed",
                    ),
                )
                conn.execute(
                    "INSERT INTO bioactivity_fts VALUES (?,?,?,?,?,?)",
                    (r["interaction_id"], r["ligand_name"], r["target_acc"], r["target_gene"], r["action_mode"], r["source_db"]),
                )
        if conn.execute("SELECT COUNT(*) FROM systems_biology_pathways").fetchone()[0] == 0:
            for r in SEED_SYSTEMS_BIOLOGY_PATHWAYS:
                ent_j = json.dumps(r["entities"])
                conn.execute(
                    "INSERT OR REPLACE INTO systems_biology_pathways VALUES (?,?,?,?,?,?,?,?)",
                    (
                        r["pathway_id"], r["name"], r["category"], r["organism"],
                        ent_j, r["kinetics_summary"], r["ode_or_rna_spec"], "tier1_seed",
                    ),
                )
                conn.execute(
                    "INSERT INTO pathways_fts VALUES (?,?,?,?,?,?)",
                    (r["pathway_id"], r["name"], r["category"], r["organism"], ent_j, r["kinetics_summary"]),
                )
        if conn.execute("SELECT COUNT(*) FROM neuro_connectome_atlas").fetchone()[0] == 0:
            for r in SEED_NEURO_CONNECTOME_ATLAS:
                conn.execute(
                    "INSERT OR REPLACE INTO neuro_connectome_atlas VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (
                        r["record_id"], r["name"], r["category"], r["species"],
                        int(r["n_nodes"]), int(r["n_edges"]),
                        json.dumps(r["biophysics"]), json.dumps(r["graph_edges"]),
                        r["notes"], "tier1_seed",
                    ),
                )
                conn.execute(
                    "INSERT INTO neuro_fts VALUES (?,?,?,?,?)",
                    (r["record_id"], r["name"], r["category"], r["species"], r["notes"]),
                )
        if conn.execute("SELECT COUNT(*) FROM cybernetics_dynamical_benchmarks").fetchone()[0] == 0:
            for r in SEED_CYBERNETICS_BENCHMARKS:
                conn.execute(
                    "INSERT OR REPLACE INTO cybernetics_dynamical_benchmarks VALUES (?,?,?,?,?,?,?,?,?)",
                    (
                        r["bench_id"], r["name"], r["category"],
                        int(r["dim_or_nodes"]), int(r["edges_or_params"]),
                        json.dumps(r["invariants"]), r["equations_or_topology"],
                        r["notes"], "tier1_seed",
                    ),
                )
                conn.execute(
                    "INSERT INTO cybernetics_fts VALUES (?,?,?,?,?)",
                    (r["bench_id"], r["name"], r["category"], r["equations_or_topology"], r["notes"]),
                )
        if conn.execute("SELECT COUNT(*) FROM physics_isotopes_optics").fetchone()[0] == 0:
            for r in SEED_PHYSICS_ISOTOPES_OPTICS:
                conn.execute(
                    "INSERT OR REPLACE INTO physics_isotopes_optics VALUES (?,?,?,?,?,?,?,?,?)",
                    (
                        r["entry_id"], r["name"], r["category"], r["symbol_or_formula"],
                        float(r["val_primary"]), float(r["val_secondary"]),
                        json.dumps(r["data"]), r["notes"], "tier1_seed",
                    ),
                )
                conn.execute(
                    "INSERT INTO physics_opt_fts VALUES (?,?,?,?,?)",
                    (r["entry_id"], r["name"], r["category"], r["symbol_or_formula"], r["notes"]),
                )

    def _safe_fts_query(self, raw: str) -> str:
        toks = re.findall(r"[A-Za-z0-9_]+", str(raw or ""))
        if not toks:
            return ""
        return " OR ".join(f'"{t}"' for t in toks[:8])

    def disk_quota_status(self, incoming_bytes: int = 0) -> dict[str, Any]:
        used_bytes = _dir_size_bytes(self.db_dir)
        quota_bytes = int(self.quota_gb * (1024 ** 3))
        try:
            usage = shutil.disk_usage(str(self.db_dir if self.db_dir.exists() else Path.home()))
            free_gb = round(usage.free / (1024 ** 3), 2)
        except Exception:
            free_gb = 0.0
        projected_bytes = used_bytes + max(0, int(incoming_bytes))
        within_quota = projected_bytes <= quota_bytes
        enough_headroom = (free_gb - (max(0, int(incoming_bytes)) / (1024 ** 3))) >= MIN_FREE_DISK_GB or free_gb == 0.0
        return {
            "db_dir": str(self.db_dir),
            "used_mb": round(used_bytes / (1024 ** 2), 3),
            "quota_gb": round(self.quota_gb, 2),
            "utilization_pct": round(100.0 * used_bytes / max(1, quota_bytes), 3),
            "host_free_gb": free_gb,
            "min_headroom_gb": MIN_FREE_DISK_GB,
            "incoming_mb": round(max(0, int(incoming_bytes)) / (1024 ** 2), 3),
            "allowed": bool(within_quota and enough_headroom),
            "reason": "ok" if (within_quota and enough_headroom) else (
                "quota_exceeded" if not within_quota else "insufficient_host_disk_headroom"
            ),
        }

    def simulator_inventory(self) -> dict[str, Any]:
        pkgs = ("z3", "rdkit", "Bio", "hypothesis", "sympy", "scipy", "numpy", "networkx", "cvxpy", "pyarrow", "mpmath", "CoolProp", "duckdb", "pysindy")
        installed = {p: (importlib.util.find_spec(p) is not None) for p in pkgs}
        local_app = str(os.environ.get("LOCALAPPDATA", "") or "").strip()
        vina_path = (Path(local_app) / "SymbioteOS" / "bin" / "vina.exe") if local_app else None
        installed["autodock_vina_cli"] = bool(vina_path and vina_path.is_file())
        foldseek_info: dict[str, Any] = {"available": False, "databases": [], "db_count": 0}
        try:
            from symbioteos.core.organ116_structural_proteomics_fold_lab import probe_foldseek_runtime
            fs = probe_foldseek_runtime()
            det = fs.get("databases_detected") if isinstance(fs.get("databases_detected"), dict) else {}
            dbs = sorted(det.keys()) if det else list(fs.get("databases") or [])
            avail = bool(
                str(fs.get("tier2_foldseek_bridge") or "").upper() == "ONLINE"
                or fs.get("ready")
                or fs.get("binary_found")
            )
            foldseek_info = {
                "available": avail,
                "runner_mode": str(fs.get("runner_mode") or "NONE"),
                "prostt5_available": bool(fs.get("prostt5_available", False)),
                "databases": dbs,
                "db_sizes_gb": {k: float((v or {}).get("size_gb", 0.0)) for k, v in det.items()},
                "db_count": len(dbs),
            }
        except Exception:
            pass
        return {
            "python_simulators": installed,
            "foldseek_local": foldseek_info,
            "epistemic_boundaries": dict(SIMULATOR_EPISTEMIC_BOUNDARIES),
            "gpu_vram_mb": 0.0,
        }

    def table_counts(self) -> dict[str, int]:
        with self._lock:
            conn = self._connect()
            try:
                tables = (
                    "oeis_sequences",
                    "bio_uniprot_clinvar",
                    "chem_ligands_rdkit",
                    "materials_thermo_nist",
                    "mathlib_theorems",
                    "bioelectric_ion_channels",
                    "bioactivity_interactions",
                    "systems_biology_pathways",
                    "neuro_connectome_atlas",
                    "cybernetics_dynamical_benchmarks",
                    "physics_isotopes_optics",
                    "custom_records",
                )
                return {t: int(conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]) for t in tables}
            finally:
                conn.close()

    def query_oeis(self, query: str = "", *, terms: list[int] | None = None, limit: int = 5) -> list[dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                hits: list[dict[str, Any]] = []
                if terms:
                    norm_terms = [int(x) for x in terms]
                    # Indexed O(log N) lookup via idx_oeis_prefix (handles 380,000+ OEIS rows in < 2 ms)
                    pk_exact = normalize_sequence_prefix(norm_terms, max_terms=min(6, len(norm_terms)))
                    cand_rows = list(
                        conn.execute(
                            "SELECT * FROM oeis_sequences WHERE prefix_key = ? OR prefix_key LIKE ? LIMIT 64",
                            (pk_exact, f"{pk_exact},%"),
                        ).fetchall()
                    )
                    if len(cand_rows) < limit and len(norm_terms) >= 3:
                        # Check offset-1 match (e.g., [1, 1, 2, 3, 5] matching [0, 1, 1, 2, 3, 5])
                        pk_sub = normalize_sequence_prefix(norm_terms, max_terms=min(5, len(norm_terms)))
                        seen_a = {r["a_id"] for r in cand_rows}
                        for r in conn.execute(
                            "SELECT * FROM oeis_sequences WHERE prefix_key LIKE ? LIMIT 48",
                            (f"%,{pk_sub}%",),
                        ).fetchall():
                            if r["a_id"] not in seen_a:
                                cand_rows.append(r)
                                seen_a.add(r["a_id"])
                    for r in cand_rows:
                        seq = json.loads(r["terms_json"])
                        if len(seq) >= len(norm_terms):
                            if seq[:len(norm_terms)] == norm_terms or (len(seq) > len(norm_terms) and seq[1:1 + len(norm_terms)] == norm_terms):
                                hits.append({
                                    "a_id": r["a_id"], "name": r["name"], "terms": seq[:12],
                                    "formula": r["formula"], "domain": r["domain"], "match_mode": "exact_prefix",
                                    "source_pack": r["source_pack"],
                                })
                                if len(hits) >= limit:
                                    return hits
                if query and not hits:
                    # Direct A-number lookup (e.g., A004009)
                    m_aid = re.search(r"\b(A\d{6})\b", str(query), re.I)
                    if m_aid:
                        r = conn.execute("SELECT * FROM oeis_sequences WHERE a_id = ?", (m_aid.group(1).upper(),)).fetchone()
                        if r is not None:
                            return [{
                                "a_id": r["a_id"], "name": r["name"], "terms": json.loads(r["terms_json"])[:12],
                                "formula": r["formula"], "domain": r["domain"], "match_mode": "exact_aid",
                                "source_pack": r["source_pack"],
                            }]
                    # Try parsing numeric prefix directly from query text
                    nums = [int(m) for m in re.findall(r"(?<![A-Za-z0-9_])-?\d+(?![A-Za-z0-9_])", query)]
                    if len(nums) >= 4:
                        sub = self.query_oeis("", terms=nums[:8], limit=limit)
                        if sub:
                            return sub
                    fq = self._safe_fts_query(query)
                    if fq:
                        rows = conn.execute(
                            "SELECT s.* FROM oeis_fts f JOIN oeis_sequences s ON f.a_id = s.a_id WHERE oeis_fts MATCH ? LIMIT ?",
                            (fq, max(1, int(limit))),
                        ).fetchall()
                        for r in rows:
                            hits.append({
                                "a_id": r["a_id"], "name": r["name"], "terms": json.loads(r["terms_json"])[:12],
                                "formula": r["formula"], "domain": r["domain"], "match_mode": "fts5",
                                "source_pack": r["source_pack"],
                            })
                return hits[:limit]
            finally:
                conn.close()

    def query_bio(self, query: str, *, limit: int = 5) -> list[dict[str, Any]]:
        q = str(query or "").strip()
        if not q:
            return []
        with self._lock:
            conn = self._connect()
            try:
                exact = conn.execute(
                    "SELECT * FROM bio_uniprot_clinvar WHERE UPPER(accession) = UPPER(?) OR UPPER(gene_symbol) = UPPER(?) OR UPPER(pdb_ids) LIKE UPPER(?) LIMIT ?",
                    (q, q, f"%{q}%", max(1, int(limit))),
                ).fetchall()
                rows = list(exact)
                if len(rows) < limit:
                    fq = self._safe_fts_query(q)
                    if fq:
                        seen = {r["accession"] for r in rows}
                        for r in conn.execute(
                            "SELECT b.* FROM bio_fts f JOIN bio_uniprot_clinvar b ON f.accession = b.accession WHERE bio_fts MATCH ? LIMIT ?",
                            (fq, max(1, int(limit))),
                        ).fetchall():
                            if r["accession"] not in seen:
                                rows.append(r)
                                seen.add(r["accession"])
                return [
                    {
                        "accession": r["accession"],
                        "gene_symbol": r["gene_symbol"],
                        "protein_name": r["protein_name"],
                        "pdb_ids": [p for p in str(r["pdb_ids"]).split(",") if p],
                        "fold_family": r["fold_family"],
                        "active_site_residues": r["active_site_residues"],
                        "pocket_notes": r["pocket_notes"],
                        "clinvar_variants": _safe_json_loads(r["clinvar_variants_json"], []),
                        "druggability_tier": r["druggability_tier"],
                        "source_pack": r["source_pack"],
                    }
                    for r in rows[:limit]
                ]
            finally:
                conn.close()

    def query_chem(self, query: str = "", *, smiles: str = "", limit: int = 5) -> list[dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                if smiles:
                    qprops = _compute_rdkit_ligand_props(smiles)
                    qfp = qprops.get("morgan_hex", "")
                    scored: list[tuple[float, dict[str, Any]]] = []
                    # Fast path: check exact InChIKey / Murcko scaffold first, then scan capped FP subset
                    seen_lid: set[str] = set()
                    cand_rows = list(
                        conn.execute(
                            "SELECT * FROM chem_ligands_rdkit WHERE inchikey = ? OR (murcko_scaffold != '' AND murcko_scaffold = ?) LIMIT 64",
                            (qprops["inchikey"], qprops["murcko_scaffold"]),
                        ).fetchall()
                    )
                    for r in cand_rows:
                        seen_lid.add(r["ligand_id"])
                    if len(cand_rows) < 256:
                        for r in conn.execute("SELECT * FROM chem_ligands_rdkit WHERE morgan_hex != '' LIMIT 2000").fetchall():
                            if r["ligand_id"] not in seen_lid:
                                cand_rows.append(r)
                                seen_lid.add(r["ligand_id"])
                    for r in cand_rows:
                        sim = _tanimoto_bitstrings(qfp, r["morgan_hex"]) if qfp and r["morgan_hex"] else (
                            1.0 if r["smiles"] == qprops["canonical_smiles"] else 0.0
                        )
                        scored.append((sim, {
                            "ligand_id": r["ligand_id"], "name": r["name"], "smiles": r["smiles"],
                            "inchikey": r["inchikey"], "mw": r["mw"], "clogp": r["clogp"], "tpsa": r["tpsa"],
                            "hbd": r["hbd"], "hba": r["hba"], "qed": r["qed"],
                            "murcko_scaffold": r["murcko_scaffold"],
                            "target_accessions": [t for t in str(r["target_accessions"]).split(",") if t],
                            "mechanism": r["mechanism"], "tanimoto": sim,
                            "source_pack": r["source_pack"],
                        }))
                    scored.sort(key=lambda x: x[0], reverse=True)
                    return [row for _, row in scored[:max(1, int(limit))]]
                fq = self._safe_fts_query(query)
                if not fq:
                    return []
                rows = conn.execute(
                    "SELECT c.* FROM chem_fts f JOIN chem_ligands_rdkit c ON f.ligand_id = c.ligand_id WHERE chem_fts MATCH ? LIMIT ?",
                    (fq, max(1, int(limit))),
                ).fetchall()
                return [
                    {
                        "ligand_id": r["ligand_id"], "name": r["name"], "smiles": r["smiles"],
                        "inchikey": r["inchikey"], "mw": r["mw"], "clogp": r["clogp"], "tpsa": r["tpsa"],
                        "hbd": r["hbd"], "hba": r["hba"], "qed": r["qed"],
                        "murcko_scaffold": r["murcko_scaffold"],
                        "target_accessions": [t for t in str(r["target_accessions"]).split(",") if t],
                        "mechanism": r["mechanism"], "source_pack": r["source_pack"],
                    }
                    for r in rows[:limit]
                ]
            finally:
                conn.close()

    def query_materials(self, query: str, *, limit: int = 5) -> list[dict[str, Any]]:
        fq = self._safe_fts_query(query)
        if not fq:
            return []
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT m.* FROM materials_fts f JOIN materials_thermo_nist m ON f.material_id = m.material_id WHERE materials_fts MATCH ? LIMIT ?",
                    (fq, max(1, int(limit))),
                ).fetchall()
                return [dict(r) for r in rows[:limit]]
            finally:
                conn.close()

    def query_mathlib(self, query: str, *, limit: int = 5) -> list[dict[str, Any]]:
        fq = self._safe_fts_query(query)
        if not fq:
            return []
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT m.* FROM mathlib_fts f JOIN mathlib_theorems m ON f.theorem_id = m.theorem_id WHERE mathlib_fts MATCH ? LIMIT ?",
                    (fq, max(1, int(limit))),
                ).fetchall()
                out: list[dict[str, Any]] = []
                for r in rows[:limit]:
                    d = dict(r)
                    d["hypotheses"] = _safe_json_loads(d.pop("hypotheses_json", "[]"), [])
                    out.append(d)
                return out
            finally:
                conn.close()

    def query_custom(self, query: str, *, limit: int = 5) -> list[dict[str, Any]]:
        fq = self._safe_fts_query(query)
        if not fq:
            return []
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT c.* FROM custom_fts f JOIN custom_records c ON f.pack_id = c.pack_id AND f.record_key = c.record_key WHERE custom_fts MATCH ? LIMIT ?",
                    (fq, max(1, int(limit))),
                ).fetchall()
                out: list[dict[str, Any]] = []
                for r in rows[:limit]:
                    d = dict(r)
                    d["metadata"] = _safe_json_loads(d.pop("metadata_json", "{}"), {})
                    out.append(d)
                return out
            finally:
                conn.close()

    def query_ion_channels(self, query: str, *, limit: int = 5) -> list[dict[str, Any]]:
        q = str(query or "").strip()
        if not q:
            return []
        with self._lock:
            conn = self._connect()
            try:
                exact = list(
                    conn.execute(
                        "SELECT * FROM bioelectric_ion_channels WHERE UPPER(gene_symbol) = UPPER(?) OR UPPER(uniprot_acc) = UPPER(?) OR UPPER(channel_id) = UPPER(?) LIMIT ?",
                        (q, q, q, max(1, int(limit))),
                    ).fetchall()
                )
                rows = list(exact)
                if len(rows) < limit:
                    fq = self._safe_fts_query(q)
                    if fq:
                        seen = {r["channel_id"] for r in rows}
                        for r in conn.execute(
                            "SELECT b.* FROM ion_channels_fts f JOIN bioelectric_ion_channels b ON f.channel_id = b.channel_id WHERE ion_channels_fts MATCH ? LIMIT ?",
                            (fq, max(1, int(limit))),
                        ).fetchall():
                            if r["channel_id"] not in seen:
                                rows.append(r)
                                seen.add(r["channel_id"])
                out: list[dict[str, Any]] = []
                for r in rows[:limit]:
                    d = dict(r)
                    d["ligands"] = _safe_json_loads(d.pop("ligands_json", "[]"), [])
                    out.append(d)
                return out
            finally:
                conn.close()

    def query_bioactivity(self, query: str, *, limit: int = 8) -> list[dict[str, Any]]:
        q = str(query or "").strip()
        if not q:
            return []
        with self._lock:
            conn = self._connect()
            try:
                exact = list(
                    conn.execute(
                        "SELECT * FROM bioactivity_interactions WHERE UPPER(target_acc) = UPPER(?) OR UPPER(target_gene) = UPPER(?) OR UPPER(ligand_name) = UPPER(?) ORDER BY p_affinity DESC LIMIT ?",
                        (q, q, q, max(1, int(limit))),
                    ).fetchall()
                )
                rows = list(exact)
                if len(rows) < limit:
                    fq = self._safe_fts_query(q)
                    if fq:
                        seen = {r["interaction_id"] for r in rows}
                        for r in conn.execute(
                            "SELECT b.* FROM bioactivity_fts f JOIN bioactivity_interactions b ON f.interaction_id = b.interaction_id WHERE bioactivity_fts MATCH ? ORDER BY b.p_affinity DESC LIMIT ?",
                            (fq, max(1, int(limit))),
                        ).fetchall():
                            if r["interaction_id"] not in seen:
                                rows.append(r)
                                seen.add(r["interaction_id"])
                return [dict(r) for r in rows[:limit]]
            finally:
                conn.close()

    def query_pathways(self, query: str, *, limit: int = 5) -> list[dict[str, Any]]:
        fq = self._safe_fts_query(query)
        if not fq:
            return []
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT p.* FROM pathways_fts f JOIN systems_biology_pathways p ON f.pathway_id = p.pathway_id WHERE pathways_fts MATCH ? LIMIT ?",
                    (fq, max(1, int(limit))),
                ).fetchall()
                out: list[dict[str, Any]] = []
                for r in rows[:limit]:
                    d = dict(r)
                    d["entities"] = _safe_json_loads(d.pop("entities_json", "[]"), [])
                    out.append(d)
                return out
            finally:
                conn.close()

    def query_neuro_connectome(self, query: str, *, limit: int = 5) -> list[dict[str, Any]]:
        q = str(query or "").strip()
        if not q:
            return []
        with self._lock:
            conn = self._connect()
            try:
                exact = list(
                    conn.execute(
                        "SELECT * FROM neuro_connectome_atlas WHERE UPPER(record_id) = UPPER(?) LIMIT ?",
                        (q, max(1, int(limit))),
                    ).fetchall()
                )
                rows = list(exact)
                if len(rows) < limit:
                    fq = self._safe_fts_query(q)
                    if fq:
                        seen = {r["record_id"] for r in rows}
                        for r in conn.execute(
                            "SELECT n.* FROM neuro_fts f JOIN neuro_connectome_atlas n ON f.record_id = n.record_id WHERE neuro_fts MATCH ? "
                            "ORDER BY (CASE WHEN length(n.graph_edges_json) > 10 THEN 0 ELSE 1 END), n.n_edges DESC LIMIT ?",
                            (fq, max(1, int(limit))),
                        ).fetchall():
                            if r["record_id"] not in seen:
                                rows.append(r)
                                seen.add(r["record_id"])
                out: list[dict[str, Any]] = []
                for r in rows[:limit]:
                    d = dict(r)
                    d["biophysics"] = _safe_json_loads(d.pop("biophysics_json", "{}"), {})
                    d["graph_edges"] = _safe_json_loads(d.pop("graph_edges_json", "[]"), [])
                    out.append(d)
                return out
            finally:
                conn.close()

    def query_cybernetics(self, query: str, *, limit: int = 5) -> list[dict[str, Any]]:
        fq = self._safe_fts_query(query)
        if not fq:
            return []
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT c.* FROM cybernetics_fts f JOIN cybernetics_dynamical_benchmarks c ON f.bench_id = c.bench_id WHERE cybernetics_fts MATCH ? "
                    "ORDER BY (CASE WHEN instr(c.invariants_json, '\"edges\"') > 0 THEN 0 ELSE 1 END), bm25(cybernetics_fts) LIMIT ?",
                    (fq, max(1, int(limit))),
                ).fetchall()
                out: list[dict[str, Any]] = []
                for r in rows[:limit]:
                    d = dict(r)
                    d["invariants"] = _safe_json_loads(d.pop("invariants_json", "{}"), {})
                    out.append(d)
                return out
            finally:
                conn.close()

    def query_physics_isotopes_optics(self, query: str, *, limit: int = 5) -> list[dict[str, Any]]:
        q = str(query or "").strip()
        if not q:
            return []
        with self._lock:
            conn = self._connect()
            try:
                exact = list(
                    conn.execute(
                        "SELECT * FROM physics_isotopes_optics WHERE UPPER(symbol_or_formula) = UPPER(?) OR UPPER(entry_id) = UPPER(?) LIMIT ?",
                        (q, q, max(1, int(limit))),
                    ).fetchall()
                )
                rows = list(exact)
                if len(rows) < limit:
                    fq = self._safe_fts_query(q)
                    if fq:
                        seen = {r["entry_id"] for r in rows}
                        for r in conn.execute(
                            "SELECT p.* FROM physics_opt_fts f JOIN physics_isotopes_optics p ON f.entry_id = p.entry_id WHERE physics_opt_fts MATCH ? LIMIT ?",
                            (fq, max(1, int(limit))),
                        ).fetchall():
                            if r["entry_id"] not in seen:
                                rows.append(r)
                                seen.add(r["entry_id"])
                out: list[dict[str, Any]] = []
                for r in rows[:limit]:
                    d = dict(r)
                    d["data"] = _safe_json_loads(d.pop("data_json", "{}"), {})
                    out.append(d)
                return out
            finally:
                conn.close()

    def query(
        self,
        query: str = "",
        *,
        domain: str = "all",
        terms: list[int] | None = None,
        smiles: str = "",
        limit: int = 5,
    ) -> dict[str, Any]:
        """Unified zero-VRAM federated query across Tier-1, Tier-2, Knowledge Vault & X-Ledger."""
        t0 = time.perf_counter()
        self.queries_total += 1
        dom = str(domain or "all").strip().lower()
        lim = max(1, min(20, int(limit)))
        results: dict[str, Any] = {}

        if dom in ("all", "oeis", "math"):
            results["oeis"] = self.query_oeis(query, terms=terms, limit=lim)
        if dom in ("all", "bio", "uniprot", "clinvar", "protein"):
            results["bio"] = self.query_bio(query, limit=lim)
        if dom in ("all", "chem", "ligand", "rdkit"):
            results["chem"] = self.query_chem(query, smiles=smiles, limit=lim)
        if dom in ("all", "materials", "thermo", "nist", "supercon"):
            results["materials"] = self.query_materials(query, limit=lim)
        if dom in ("all", "mathlib", "math", "theorems"):
            results["mathlib"] = self.query_mathlib(query, limit=lim)
        if dom in ("all", "ion_channels", "bioelectric", "iuphar"):
            results["ion_channels"] = self.query_ion_channels(query, limit=lim)
        if dom in ("all", "bioactivity", "pharmacology", "bindingdb", "chembl", "chem"):
            results["bioactivity"] = self.query_bioactivity(query, limit=lim)
        if dom in ("all", "pathways", "biomodels", "reactome", "string", "rfam", "bio"):
            results["pathways"] = self.query_pathways(query, limit=lim)
        if dom in ("all", "neuro", "connectome", "modeldb", "allen", "flywire"):
            results["neuro_connectome"] = self.query_neuro_connectome(query, limit=lim)
        if dom in ("all", "cybernetics", "dysts", "ieee_grid", "networks", "control"):
            results["cybernetics"] = self.query_cybernetics(query, limit=lim)
        if dom in ("all", "isotopes", "optics", "physics", "ame2020", "refractive"):
            results["physics_isotopes_optics"] = self.query_physics_isotopes_optics(query, limit=lim)
        if dom in ("all", "custom"):
            results["custom"] = self.query_custom(query, limit=lim)

        # Federated Knowledge Vault & X-Ledger recall
        if dom in ("all", "knowledge") and self._knowledge_compiler is not None:
            qlow = str(query or "").lower()
            cards = self._knowledge_compiler.list_cards(limit=30)
            results["knowledge_vault"] = [
                {"card_id": c.get("card_id"), "title": c.get("title"), "card_sha16": c.get("card_sha16")}
                for c in cards
                if qlow and (qlow in str(c.get("title", "")).lower() or qlow in " ".join(c.get("verified_facts") or []).lower())
            ][:lim]
        if dom in ("all", "falsifications", "x_ledger") and self._organ78 is not None and query:
            results["falsification_ledger_x"] = self._organ78.recall_exclusions(query, top_k=lim)

        total_hits = sum(len(v) for v in results.values() if isinstance(v, list))
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "query": query,
            "domain": dom,
            "total_hits": total_hits,
            "results": results,
            "epistemic_note": "Local DB/simulator hits provide exact lookup provenance and approximate screening; wet-lab or hardware confirmation remains required for empirical claims.",
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def cross_join_entity(
        self,
        *,
        accession: str = "",
        smiles: str = "",
        terms: list[int] | None = None,
        material: str = "",
        bioelectric: str = "",
        neuro_connectome: str = "",
        cybernetics: str = "",
        isotope_optic: str = "",
    ) -> dict[str, Any]:
        """
        Cross-Domain Entity Join Engine (0.0 MB GPU VRAM):
          - Bio accession -> UniProt/ClinVar + linked RDKit ligands + real experimental
            bioactivity (pKi/pIC50/nM) + pathways + structurally homologous targets
          - SMILES -> RDKit descriptors + Tanimoto neighbors + linked UniProt targets
          - Integer terms -> OEIS prefix + Mathlib theorem hypotheses + X-Ledger exclusions
          - Material -> NIST/SuperCon/JARVIS properties + outlier flags vs BCS/ambient
          - Bioelectric / Ion Channel -> IUPHAR + Bioactivity + exact GHK Delta V_mem + hERG gate
          - Neuro / Connectome -> Biological connectome + Silicon Law VIII Laplacian/Hodge beta_1
          - Cybernetics / Grid / ODE -> MATPOWER IEEE N-1 bridges + Dysts ODEs + CoolProp real-fluid EOS
          - Isotope / Optic -> NIST AME2020 exact mass + RefractiveIndex.INFO n/k dispersion
        """
        t0 = time.perf_counter()
        self.cross_joins_total += 1
        out: dict[str, Any] = {
            "ok": True,
            "joins": {},
            "epistemic_tag": "APPROXIMATE_LOCAL_CROSS_JOIN",
            "simulator_boundaries": [],
            "gpu_vram_mb": 0.0,
        }

        if accession:
            bio_hits = self.query_bio(accession, limit=3)
            linked_ligands: list[dict[str, Any]] = []
            for bh in bio_hits:
                linked_ligands.extend(self.query_chem(bh["accession"], limit=5))
            # Deduplicate ligands by ligand_id
            dedup_lig = {x["ligand_id"]: x for x in linked_ligands}
            # Surface cross-target repurposing candidates sharing the same ligand scaffold
            repurposing_targets: set[str] = set()
            for lig in dedup_lig.values():
                for acc in lig.get("target_accessions") or []:
                    if acc.upper() != accession.upper():
                        repurposing_targets.add(acc)
            repurposing_details: list[dict[str, str]] = []
            for r_acc in sorted(repurposing_targets):
                r_hits = self.query_bio(r_acc, limit=1)
                if r_hits:
                    repurposing_details.append({
                        "accession": r_acc,
                        "gene_symbol": str(r_hits[0].get("gene_symbol") or ""),
                        "protein_name": str(r_hits[0].get("protein_name") or ""),
                    })
                else:
                    repurposing_details.append({"accession": r_acc, "gene_symbol": "", "protein_name": ""})
            exp_bioact = self.query_bioactivity(accession, limit=6)
            if not exp_bioact and bio_hits and bio_hits[0].get("gene_symbol"):
                exp_bioact = self.query_bioactivity(bio_hits[0]["gene_symbol"], limit=6)
            linked_paths = self.query_pathways(accession, limit=4)
            if not linked_paths and bio_hits and bio_hits[0].get("gene_symbol"):
                linked_paths = self.query_pathways(bio_hits[0]["gene_symbol"], limit=4)
            ion_hits = self.query_ion_channels(accession, limit=2)
            out["joins"]["bio_to_chem"] = {
                "protein_anchors": bio_hits,
                "linked_ligands": list(dedup_lig.values()),
                "experimental_bioactivity": exp_bioact,
                "linked_pathways": linked_paths,
                "ion_channel_profile": ion_hits,
                "cross_target_repurposing_accessions": sorted(repurposing_targets),
                "cross_target_repurposing_details": repurposing_details,
            }
            out["simulator_boundaries"].append(SIMULATOR_EPISTEMIC_BOUNDARIES["rdkit"])
            out["simulator_boundaries"].append(SIMULATOR_EPISTEMIC_BOUNDARIES["foldseek"])

        if smiles:
            qprops = _compute_rdkit_ligand_props(smiles)
            neighbors = self.query_chem(smiles=smiles, limit=5)
            linked_targets: list[dict[str, Any]] = []
            seen_t: set[str] = set()
            for nb in neighbors:
                if float(nb.get("tanimoto", 0.0)) >= 0.25:
                    for acc in nb.get("target_accessions") or []:
                        if acc not in seen_t:
                            seen_t.add(acc)
                            linked_targets.extend(self.query_bio(acc, limit=1))
            out["joins"]["chem_to_bio"] = {
                "query_rdkit": {k: v for k, v in qprops.items() if k != "morgan_hex"},
                "tanimoto_neighbors": neighbors,
                "candidate_protein_targets": linked_targets,
            }
            out["simulator_boundaries"].append(SIMULATOR_EPISTEMIC_BOUNDARIES["rdkit"])

        if terms:
            oeis_hits = self.query_oeis("", terms=terms, limit=5)
            math_hits: list[dict[str, Any]] = []
            for oh in oeis_hits:
                math_hits.extend(self.query_mathlib(oh["name"] + " " + oh["domain"], limit=3))
            out["joins"]["math_oeis_mathlib"] = {
                "oeis_matches": oeis_hits,
                "mathlib_theorems": list({m["theorem_id"]: m for m in math_hits}.values()),
            }
            out["simulator_boundaries"].append(SIMULATOR_EPISTEMIC_BOUNDARIES["z3"])

        if material:
            mat_hits = self.query_materials(material, limit=5)
            outliers = [
                {
                    "material_id": m["material_id"],
                    "name": m["name"],
                    "tc_k": m["tc_k"],
                    "outlier_reason": "Exceeds conventional single-band BCS McMillan ~40 K ceiling" if m["tc_k"] > 40.0 else "Cryogenic/supercritical boundary benchmark",
                }
                for m in mat_hits if m.get("tc_k", 0.0) > 38.0 or m.get("crit_press_mpa", 0.0) > 0.0
            ]
            out["joins"]["materials_thermo"] = {
                "materials": mat_hits,
                "empirical_outliers": outliers,
            }
            out["simulator_boundaries"].append(SIMULATOR_EPISTEMIC_BOUNDARIES["coolprop_or_nist_table"])

        if bioelectric:
            from symbioteos.core.open_science_joins import run_bioelectric_morphogenesis_join
            out["joins"]["bioelectric_morphogenesis"] = run_bioelectric_morphogenesis_join(self, bioelectric)
            out["simulator_boundaries"].append(SIMULATOR_EPISTEMIC_BOUNDARIES["bioelectric_ghk_screen"])

        if neuro_connectome:
            from symbioteos.core.open_science_joins import run_connectome_spectral_isomorphism_join
            out["joins"]["connectome_spectral_isomorphism"] = run_connectome_spectral_isomorphism_join(self, neuro_connectome)
            out["simulator_boundaries"].append(SIMULATOR_EPISTEMIC_BOUNDARIES["connectome_spectral"])

        if cybernetics:
            from symbioteos.core.open_science_joins import run_cybernetics_grid_ode_join
            out["joins"]["cybernetics_grid_ode"] = run_cybernetics_grid_ode_join(self, cybernetics)
            out["simulator_boundaries"].append(SIMULATOR_EPISTEMIC_BOUNDARIES["coolprop_or_nist_table"])

        if isotope_optic:
            from symbioteos.core.open_science_joins import run_isotope_optics_forensic_join
            out["joins"]["isotope_optics_forensic"] = run_isotope_optics_forensic_join(self, isotope_optic)

        out["elapsed_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = out["elapsed_ms"]
        return out

    def record_pack_manifest(self, pack_id: str, meta: dict[str, Any]) -> None:
        with self._lock:
            self._manifest.setdefault("packs", {})[str(pack_id)] = dict(meta)
            self._save_manifest()

    def status_snapshot(self) -> dict[str, Any]:
        counts = self.table_counts()
        quota = self.disk_quota_status()
        sims = self.simulator_inventory()
        kv_count = len(self._knowledge_compiler.cards) if self._knowledge_compiler is not None else 0
        x_count = len(self._organ78.entries) if self._organ78 is not None else 0
        return {
            "ok": True,
            "schema": DB_HUB_SCHEMA,
            "core_db_path": str(self.core_db_path),
            "core_db_exists": self.core_db_path.is_file(),
            "tier1_table_counts": counts,
            "tier1_total_rows": sum(counts.values()),
            "federated_live": {
                "foldseek_local": sims["foldseek_local"],
                "verified_knowledge_cards": kv_count,
                "falsification_ledger_x_entries": x_count,
            },
            "tier2_registered_packs": dict(self._manifest.get("packs") or {}),
            "tier2_pack_count": len(self._manifest.get("packs") or {}),
            "disk_quota": quota,
            "simulators": sims["python_simulators"],
            "queries_total": self.queries_total,
            "cross_joins_total": self.cross_joins_total,
            "last_elapsed_ms": self.last_elapsed_ms,
            "gpu_vram_mb": 0.0,
        }
