"""
SymbioteOS v111.0 Core Module: Open Science Tier-1 Curated Seed Baselines
=========================================================================
Offline, zero-VRAM (`0.0 MB` GPU VRAM), strictly outside-Git-bloat seed records
for the 6 expanded OrganDBHub scientific domains (Tier A + Tier B architecture):
  1. `bioelectric_ion_channels`      : IUPHAR/BPS & Levin bioelectric/gap-junction channels
  2. `bioactivity_interactions`      : Experimental pKi/pIC50/nM drug-target pharmacology
  3. `systems_biology_pathways`      : BioModels SBML, Reactome, STRING PPI, Rfam RNA, PlanMine
  4. `neuro_connectome_atlas`        : ModelDB, Allen Cell Types, C. elegans/FlyWire, Silicon L41/L47
  5. `cybernetics_dynamical_benchmarks`: Dysts ODEs, IEEE 14/30/57/118-Bus Grids, Netzschleuder, NASA
  6. `physics_isotopes_optics`       : NIST AME2020 nuclides, RefractiveIndex.INFO n/k, NIST JANAF

These curated Tier-1 baselines guarantee immediate zero-network operation and CI test
determinism while Tier-2 ingestion (`scripts/fetch_open_science_packs.py` + `db_ingestors.py`)
scales each table to hundreds of thousands / millions of open-license empirical records.

Strictly pure CPU (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

from typing import Any


SEED_BIOELECTRIC_ION_CHANNELS: tuple[dict[str, Any], ...] = (
    {
        "channel_id": "IUPHAR_KCNH2_HERG",
        "gene_symbol": "KCNH2",
        "uniprot_acc": "Q12809",
        "family": "Voltage-gated potassium channel (Kv11.1 / hERG)",
        "ion_selectivity": "K+",
        "v_half_mv": -15.0,
        "conductance_ps": 12.0,
        "tissue_morpho_role": "Cardiac action-potential repolarization I_Kr; critical QT-prolongation off-target toxicity gate in drug repurposing",
        "ligands": [
            {"ligand": "Dofetilide", "action": "Blocker", "pIC50": 8.15, "ic50_nm": 7.0},
            {"ligand": "Terfenadine", "action": "Blocker", "pIC50": 7.25, "ic50_nm": 56.0},
        ],
        "notes": "Any candidate bioelectric/kinase drug with hERG IC50 < 1000 nM triggers cardiac arrhythmia safety gate.",
    },
    {
        "channel_id": "IUPHAR_KCNJ2_KIR21",
        "gene_symbol": "KCNJ2",
        "uniprot_acc": "P63252",
        "family": "Inwardly rectifying potassium channel (Kir2.1)",
        "ion_selectivity": "K+",
        "v_half_mv": -80.0,
        "conductance_ps": 27.0,
        "tissue_morpho_role": "Clamps somatic cells to hyperpolarized resting V_mem (-70 to -85 mV); regulates craniofacial & limb morphogenetic patterning",
        "ligands": [
            {"ligand": "ML133", "action": "Blocker", "pIC50": 5.74, "ic50_nm": 1800.0},
            {"ligand": "Barium (Ba2+)", "action": "Blocker", "pIC50": 5.30, "ic50_nm": 5000.0},
        ],
        "notes": "Increasing P_K via Kir2.1 hyperpolarizes V_mem; blocking Kir2.1 depolarizes somatic tissues.",
    },
    {
        "channel_id": "IUPHAR_GLRA1_CL",
        "gene_symbol": "GLRA1",
        "uniprot_acc": "P23415",
        "family": "Glycine-gated chloride channel (GlyR alpha-1)",
        "ion_selectivity": "Cl-",
        "v_half_mv": -45.0,
        "conductance_ps": 86.0,
        "tissue_morpho_role": "Classic Levin bioelectric actuator: in high-[Cl-]i embryonic cells, opening GlyR with Ivermectin drives Cl- efflux and targeted V_mem depolarization",
        "ligands": [
            {"ligand": "Ivermectin", "action": "Opener/Agonist", "pEC50": 7.30, "ic50_nm": 50.0},
            {"ligand": "Strychnine", "action": "Antagonist", "pKi": 8.40, "ic50_nm": 4.0},
        ],
        "notes": "Used in Xenopus/planarian bioelectric morphogenesis studies to induce ectopic patterning shifts via controlled Cl- permeability.",
    },
    {
        "channel_id": "IUPHAR_GJA1_CX43",
        "gene_symbol": "GJA1",
        "uniprot_acc": "P17302",
        "family": "Connexin-43 electrical gap junction hemichannel",
        "ion_selectivity": "Non-selective ions & small metabolites (<1 kDa)",
        "v_half_mv": 0.0,
        "conductance_ps": 90.0,
        "tissue_morpho_role": "Couples neighboring cells into a multicellular bioelectric syncytium (cognitive light cone boundary); blocking Cx43 isolates tissue voltage compartments",
        "ligands": [
            {"ligand": "Carbenoxolone", "action": "Blocker", "pIC50": 4.70, "ic50_nm": 20000.0},
            {"ligand": "Octanol", "action": "Blocker", "pIC50": 3.52, "ic50_nm": 300000.0},
        ],
        "notes": "Transient gap-junction blockade in planaria alters long-range anatomical polarity memory without editing genomic DNA.",
    },
    {
        "channel_id": "IUPHAR_SCN5A_NAV15",
        "gene_symbol": "SCN5A",
        "uniprot_acc": "Q14524",
        "family": "Voltage-gated sodium channel (Nav1.5)",
        "ion_selectivity": "Na+",
        "v_half_mv": -42.0,
        "conductance_ps": 22.0,
        "tissue_morpho_role": "Fast inward Na+ depolarization current driving cardiac action-potential upstroke and amphibian tail regeneration Na+ influx",
        "ligands": [
            {"ligand": "Lidocaine", "action": "Blocker", "pIC50": 4.52, "ic50_nm": 30000.0},
            {"ligand": "Tetrodotoxin (TTX)", "action": "Blocker", "pIC50": 5.80, "ic50_nm": 1580.0},
        ],
        "notes": "Opening Na+ channels shifts GHK V_mem strongly positive toward E_Na (~+66 mV).",
    },
    {
        "channel_id": "IUPHAR_ATP1A1_NAK",
        "gene_symbol": "ATP1A1",
        "uniprot_acc": "P05023",
        "family": "Electrogenic Na+/K+-ATPase ion pump (3 Na+ out / 2 K+ in)",
        "ion_selectivity": "Na+/K+ ATPase",
        "v_half_mv": -70.0,
        "conductance_ps": 0.0,
        "tissue_morpho_role": "Primary bioenergetic battery establishing intracellular K+/Na+ gradients and contributing -5 to -15 mV electrogenic hyperpolarization",
        "ligands": [
            {"ligand": "Ouabain", "action": "Inhibitor", "pIC50": 7.74, "ic50_nm": 18.0},
            {"ligand": "Digoxin", "action": "Inhibitor", "pIC50": 7.22, "ic50_nm": 60.0},
        ],
        "notes": "Inhibiting Na+/K+-ATPase collapses transmembrane ion gradients and depolarizes resting V_mem.",
    },
    {
        "channel_id": "IUPHAR_CACNA1C_CAV12",
        "gene_symbol": "CACNA1C",
        "uniprot_acc": "Q13936",
        "family": "L-type voltage-gated calcium channel (Cav1.2)",
        "ion_selectivity": "Ca2+",
        "v_half_mv": -10.0,
        "conductance_ps": 25.0,
        "tissue_morpho_role": "Transduces bioelectric V_mem depolarization into intracellular Ca2+ second-messenger transcriptional cascades (morphogenesis & synaptic plasticity)",
        "ligands": [
            {"ligand": "Verapamil", "action": "Blocker", "pIC50": 6.80, "ic50_nm": 158.0},
            {"ligand": "Nifedipine", "action": "Blocker", "pIC50": 8.10, "ic50_nm": 8.0},
        ],
        "notes": "Timothy syndrome gain-of-function mutations in CACNA1C alter both cardiac QT and neurodevelopmental morphology.",
    },
    {
        "channel_id": "IUPHAR_HCN1_PACE",
        "gene_symbol": "HCN1",
        "uniprot_acc": "O60741",
        "family": "Hyperpolarization-activated cyclic nucleotide-gated channel (HCN1 / I_h)",
        "ion_selectivity": "Na+/K+ mixed",
        "v_half_mv": -72.0,
        "conductance_ps": 1.5,
        "tissue_morpho_role": "Rhythmic dendritic sag resonance and developmental left-right / brain-size bioelectric feedback loop",
        "ligands": [
            {"ligand": "Ivabradine", "action": "Blocker", "pIC50": 5.65, "ic50_nm": 2200.0},
            {"ligand": "ZD7288", "action": "Blocker", "pIC50": 5.50, "ic50_nm": 3160.0},
        ],
        "notes": "HCN2/HCN1 ectopic expression rescues neural morphogenesis defects under teratogen-induced depolarization.",
    },
)


SEED_BIOACTIVITY_INTERACTIONS: tuple[dict[str, Any], ...] = (
    {"interaction_id": "BA_ERLOTINIB_EGFR", "ligand_id": "CHEMBL553", "ligand_name": "Erlotinib", "smiles": "COCCOc1cc2ncnc(Nc3cccc(C#C)c3)c2cc1OCCOC", "target_acc": "P00533", "target_gene": "EGFR", "assay_type": "IC50", "affinity_nm": 2.0, "p_affinity": 8.70, "action_mode": "Inhibitor", "species": "Homo sapiens", "source_db": "ChEMBL/IUPHAR"},
    {"interaction_id": "BA_GEFITINIB_EGFR", "ligand_id": "CHEMBL939", "ligand_name": "Gefitinib", "smiles": "COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1OCCCN1CCOCC1", "target_acc": "P00533", "target_gene": "EGFR", "assay_type": "IC50", "affinity_nm": 33.0, "p_affinity": 7.48, "action_mode": "Inhibitor", "species": "Homo sapiens", "source_db": "ChEMBL/IUPHAR"},
    {"interaction_id": "BA_IMATINIB_ABL1", "ligand_id": "CHEMBL941", "ligand_name": "Imatinib", "smiles": "Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Nc1nccc(-c2cccnc2)n1", "target_acc": "P00519", "target_gene": "ABL1", "assay_type": "IC50", "affinity_nm": 25.0, "p_affinity": 7.60, "action_mode": "Inhibitor", "species": "Homo sapiens", "source_db": "ChEMBL/IUPHAR"},
    {"interaction_id": "BA_ROSCOVITINE_CDK2", "ligand_id": "CHEMBL14762", "ligand_name": "Roscovitine (Seliciclib)", "smiles": "CCc1nc(NCc2ccccc2)c2ncn(C(C)C)c2n1", "target_acc": "P24941", "target_gene": "CDK2", "assay_type": "IC50", "affinity_nm": 700.0, "p_affinity": 6.15, "action_mode": "Inhibitor", "species": "Homo sapiens", "source_db": "ChEMBL/BindingDB"},
    {"interaction_id": "BA_ACETAZOLAMIDE_CA2", "ligand_id": "CHEMBL20", "ligand_name": "Acetazolamide", "smiles": "CC(=O)Nc1nnc(S(N)(=O)=O)s1", "target_acc": "P00918", "target_gene": "CA2", "assay_type": "Ki", "affinity_nm": 12.0, "p_affinity": 7.92, "action_mode": "Inhibitor", "species": "Homo sapiens", "source_db": "BindingDB"},
    {"interaction_id": "BA_IVERMECTIN_GLRA1", "ligand_id": "IUPHAR_2370", "ligand_name": "Ivermectin", "smiles": "", "target_acc": "P23415", "target_gene": "GLRA1", "assay_type": "EC50", "affinity_nm": 50.0, "p_affinity": 7.30, "action_mode": "Opener", "species": "Homo sapiens", "source_db": "IUPHAR_BPS"},
    {"interaction_id": "BA_OUABAIN_ATP1A1", "ligand_id": "CHEMBL291326", "ligand_name": "Ouabain", "smiles": "", "target_acc": "P05023", "target_gene": "ATP1A1", "assay_type": "IC50", "affinity_nm": 18.0, "p_affinity": 7.74, "action_mode": "Inhibitor", "species": "Homo sapiens", "source_db": "IUPHAR_BPS"},
    {"interaction_id": "BA_DOFETILIDE_KCNH2", "ligand_id": "CHEMBL473", "ligand_name": "Dofetilide", "smiles": "CN(CCOc1ccc(NS(C)(=O)=O)cc1)CCc1ccc(NS(C)(=O)=O)cc1", "target_acc": "Q12809", "target_gene": "KCNH2", "assay_type": "IC50", "affinity_nm": 7.0, "p_affinity": 8.15, "action_mode": "Blocker", "species": "Homo sapiens", "source_db": "IUPHAR_BPS"},
    {"interaction_id": "BA_ML133_KCNJ2", "ligand_id": "CHEMBL1256397", "ligand_name": "ML133", "smiles": "COc1ccc(CNc2cccc3ccccc23)cc1", "target_acc": "P63252", "target_gene": "KCNJ2", "assay_type": "IC50", "affinity_nm": 1800.0, "p_affinity": 5.74, "action_mode": "Blocker", "species": "Homo sapiens", "source_db": "IUPHAR_BPS"},
    {"interaction_id": "BA_CARBENOXOLONE_GJA1", "ligand_id": "CHEMBL452076", "ligand_name": "Carbenoxolone", "smiles": "", "target_acc": "P17302", "target_gene": "GJA1", "assay_type": "IC50", "affinity_nm": 20000.0, "p_affinity": 4.70, "action_mode": "Blocker", "species": "Homo sapiens", "source_db": "IUPHAR_BPS"},
    {"interaction_id": "BA_NIFEDIPINE_CACNA1C", "ligand_id": "CHEMBL193", "ligand_name": "Nifedipine", "smiles": "COC(=O)C1=C(C)NC(C)=C(C(=O)OC)C1c1ccccc1[N+](=O)[O-]", "target_acc": "Q13936", "target_gene": "CACNA1C", "assay_type": "IC50", "affinity_nm": 8.0, "p_affinity": 8.10, "action_mode": "Blocker", "species": "Homo sapiens", "source_db": "IUPHAR_BPS"},
    {"interaction_id": "BA_IVABRADINE_HCN1", "ligand_id": "CHEMBL469492", "ligand_name": "Ivabradine", "smiles": "COc1cc2c(cc1OC)CCN(C)CC(CN1CCc3cc(OC)c(OC)cc3CC1=O)C2", "target_acc": "O60741", "target_gene": "HCN1", "assay_type": "IC50", "affinity_nm": 2200.0, "p_affinity": 5.65, "action_mode": "Blocker", "species": "Homo sapiens", "source_db": "IUPHAR_BPS"},
)


SEED_SYSTEMS_BIOLOGY_PATHWAYS: tuple[dict[str, Any], ...] = (
    {
        "pathway_id": "BIOMD0000000012",
        "name": "Elowitz-Leibler Synthetic Repressilator (3-Gene Ring Oscillator)",
        "category": "biomodels_sbml",
        "organism": "Escherichia coli",
        "entities": ["LacI", "TetR", "cI", "mRNA_LacI", "mRNA_TetR", "mRNA_cI"],
        "kinetics_summary": "3-gene cyclic mutual repression with Hill n=2, alpha=216, beta=0.2; sustains limit-cycle oscillations with period ~150 min",
        "ode_or_rna_spec": "dm_i/dt = -m_i + alpha/(1 + p_j^n) + alpha_0; dp_i/dt = -beta*(p_i - m_i)",
    },
    {
        "pathway_id": "BIOMD0000000010",
        "name": "Kholodenko MAPK Ultrasensitive Phosphorylation Cascade with Negative Feedback",
        "category": "biomodels_sbml",
        "organism": "Homo sapiens",
        "entities": ["EGFR", "RAS", "RAF", "MEK", "ERK", "MAPK_PP"],
        "kinetics_summary": "3-tier dual-phosphorylation cascade generating steep Hill-like switch (n_eff ~ 5) and sustained oscillations via ERK->RAF negative feedback",
        "ode_or_rna_spec": "Michaelis-Menten dual phosphorylation with feedback K_I = 9 nM",
    },
    {
        "pathway_id": "BIOMD0000000021",
        "name": "Leloup-Goldbeter Circadian Rhythm Oscillator (PER/TIM)",
        "category": "biomodels_sbml",
        "organism": "Drosophila melanogaster",
        "entities": ["PER", "TIM", "CLOCK", "BMAL1", "PER_TIM_nuclear"],
        "kinetics_summary": "10-variable transcription-translation negative feedback loop locking ~24.0 hr circadian phase",
        "ode_or_rna_spec": "Hill repression n=4 with multisite phosphorylation delay",
    },
    {
        "pathway_id": "R-HSA-177929",
        "name": "Reactome: Signaling by EGFR (ERBB1 Kinase Cascade)",
        "category": "reactome_pathway",
        "organism": "Homo sapiens",
        "entities": ["P00533", "EGFR", "GRB2", "SOS1", "KRAS", "PIK3CA", "AKT1", "STAT3"],
        "kinetics_summary": "Ligand-induced dimerization activates EGFR autophosphorylation -> RAS/MAPK & PI3K/AKT proliferative signaling",
        "ode_or_rna_spec": "Directed kinase phosphorylation cascade; druggable at EGFR ATP hinge (Met793/Thr790)",
    },
    {
        "pathway_id": "R-HSA-195721",
        "name": "Reactome: Signaling by WNT (Morphogenetic Polarity Axis)",
        "category": "reactome_pathway",
        "organism": "Homo sapiens",
        "entities": ["WNT3A", "FZD1", "DVL1", "GSK3B", "CTNNB1", "AXIN1", "APC", "GJA1"],
        "kinetics_summary": "Canonical Wnt/beta-catenin stabilization couples directly to bioelectric V_mem gradients in regeneration and anterior-posterior axis specification",
        "ode_or_rna_spec": "Destruction-complex inhibition -> nuclear CTNNB1 morphogen gradient",
    },
    {
        "pathway_id": "RF00059",
        "name": "Rfam: TPP Riboswitch (THI Element Thiamine Pyrophosphate Sensor)",
        "category": "rfam_rna",
        "organism": "Conserved (Bacteria/Archaea/Eukarya)",
        "entities": ["TPP_aptamer", "P1_stem", "P2_P3_pyrimidine", "P4_P5_pyrophosphate", "Mg2+"],
        "kinetics_summary": "Direct metabolite-binding RNA conformational switch modulating transcription termination or translation initiation",
        "ode_or_rna_spec": "Consensus dot-bracket 5-stem junction (~105 nt); benchmark for Organ 106 Zuker + Persistent Sheaf Laplacian rigidity",
    },
    {
        "pathway_id": "PLANMINE_BIOELEC_AP_AXIS",
        "name": "PlanMine: Planarian Anterior-Posterior Bioelectric Regeneration Circuit",
        "category": "planmine_morpho",
        "organism": "Schmidtea mediterranea",
        "entities": ["Wnt1", "beta-catenin-1", "Notum", "H+-K+-ATPase", "Innexin_GapJunction", "V_mem_anterior_depolarized"],
        "kinetics_summary": "Depolarized anterior blastema V_mem + gap-junctional coupling instructs Notum head specification vs Wnt1 tail polarity",
        "ode_or_rna_spec": "Reaction-diffusion + electrodiffusive V_mem coupling across gap-junctional syncytium",
    },
)


SEED_NEURO_CONNECTOME_ATLAS: tuple[dict[str, Any], ...] = (
    {
        "record_id": "MODELDB_HH_SQUID",
        "name": "Hodgkin-Huxley (1952) Squid Giant Axon Canonical Action Potential",
        "category": "modeldb_neuron",
        "species": "Loligo pealeii",
        "n_nodes": 1,
        "n_edges": 3,
        "biophysics": {
            "g_Na_mS_cm2": 120.0, "g_K_mS_cm2": 36.0, "g_L_mS_cm2": 0.3,
            "E_Na_mV": 50.0, "E_K_mV": -77.0, "E_L_mV": -54.387, "C_m_uF_cm2": 1.0,
            "V_rest_mV": -65.0, "rheobase_uA_cm2": 6.2,
        },
        "graph_edges": [],
        "notes": "Canonical 4D (V, m, h, n) biophysical reference directly matching Organ 88 Hodgkin-Huxley solver.",
    },
    {
        "record_id": "ALLEN_HUMAN_L23_PYR",
        "name": "Allen Cell Types: Human Cortical Layer 2/3 Excitatory Pyramidal Neuron",
        "category": "allen_ephys",
        "species": "Homo sapiens",
        "n_nodes": 1,
        "n_edges": 4,
        "biophysics": {
            "V_rest_mV": -71.4, "R_input_MOhm": 118.0, "tau_m_ms": 17.6,
            "sag_ratio": 0.14, "f_I_slope_Hz_pA": 0.12, "upstroke_downstroke_ratio": 3.4,
            "cell_class": "Excitatory_Pyr",
        },
        "graph_edges": [],
        "notes": "Real human neocortical patch-clamp ephys statistics from Allen Brain Atlas Cell Types Database.",
    },
    {
        "record_id": "ALLEN_HUMAN_PV_FS",
        "name": "Allen Cell Types: Human Cortical Parvalbumin (PV) Fast-Spiking Interneuron",
        "category": "allen_ephys",
        "species": "Homo sapiens",
        "n_nodes": 1,
        "n_edges": 4,
        "biophysics": {
            "V_rest_mV": -69.8, "R_input_MOhm": 142.0, "tau_m_ms": 8.9,
            "sag_ratio": 0.08, "f_I_slope_Hz_pA": 0.58, "upstroke_downstroke_ratio": 1.55,
            "cell_class": "Inhibitory_GABA_PV",
        },
        "graph_edges": [],
        "notes": "Fast GABAergic inhibitory gate providing lateral inhibition & gamma synchrony.",
    },
    {
        "record_id": "CONN_CELEGANS_LOCOMOTOR_CORE",
        "name": "C. elegans Cook/Varshney Command-Interneuron & Gap-Junction Core Motif",
        "category": "connectome_graph",
        "species": "Caenorhabditis elegans",
        "n_nodes": 12,
        "n_edges": 22,
        "biophysics": {
            "total_organism_neurons": 302, "chemical_synapses_motif": 15,
            "gap_junctions_motif": 7, "e_i_ratio": 0.72, "small_world_sigma": 2.45,
        },
        "graph_edges": [
            ["ASHL", "AVAL", 4, "chem"], ["ASHL", "AVBL", 2, "chem"], ["ASHL", "AVDL", 3, "chem"],
            ["AVAL", "AVAR", 6, "gap"], ["AVBL", "AVBR", 5, "gap"], ["AVDL", "AVAL", 8, "chem"],
            ["AVEL", "AVAL", 6, "chem"], ["AVAL", "DA1", 7, "chem"], ["AVAL", "VA1", 6, "chem"],
            ["AVBL", "DB1", 5, "gap"], ["AVBL", "VB1", 5, "gap"], ["AVAR", "DA1", 5, "gap"],
            ["AVAL", "PVCL", 3, "chem"], ["PVCL", "AVBL", 9, "chem"], ["PVCL", "AVDL", 4, "chem"],
            ["AVBR", "DB1", 6, "gap"], ["DA1", "VD1", 4, "chem"], ["VD1", "VA1", 5, "chem_inh"],
            ["DB1", "DD1", 4, "chem"], ["DD1", "VB1", 5, "chem_inh"], ["AVDL", "AVDR", 4, "gap"],
            ["AVDR", "AVAR", 6, "chem"],
        ],
        "notes": "Real C. elegans forward/backward command circuit combining directed chemical synapses and undirected electrical gap junctions for Organ 88 Laplacian and Organ 108 Hodge H^1.",
    },
    {
        "record_id": "CONN_FLYWIRE_CX_RING",
        "name": "Drosophila FlyWire Central Complex EPG-PEN Compass Ring Attractor Motif",
        "category": "connectome_graph",
        "species": "Drosophila melanogaster",
        "n_nodes": 8,
        "n_edges": 16,
        "biophysics": {
            "total_flywire_neurons": 139255, "total_flywire_synapses": 54500000,
            "ring_sectors": 8, "topology": "S1_ring_attractor_beta1_1", "e_i_ratio": 0.65,
        },
        "graph_edges": [
            ["EPG0", "EPG1", 5, "chem"], ["EPG1", "EPG2", 5, "chem"], ["EPG2", "EPG3", 5, "chem"],
            ["EPG3", "EPG4", 5, "chem"], ["EPG4", "EPG5", 5, "chem"], ["EPG5", "EPG6", 5, "chem"],
            ["EPG6", "EPG7", 5, "chem"], ["EPG7", "EPG0", 5, "chem"],
            ["EPG0", "D7", 4, "chem"], ["EPG2", "D7", 4, "chem"], ["EPG4", "D7", 4, "chem"], ["EPG6", "D7", 4, "chem"],
            ["D7", "EPG1", 4, "chem_inh"], ["D7", "EPG3", 4, "chem_inh"], ["D7", "EPG5", 4, "chem_inh"], ["D7", "EPG7", 4, "chem_inh"],
        ],
        "notes": "Biological heading-direction ring attractor with global Delta7 inhibitory loop; direct topological benchmark for Organ 108 Hodge H^1.",
    },
    {
        "record_id": "SILICON_GEMMA4_31B_LAW8_CIRCUIT",
        "name": "PhaseAttn Law VIII Bare-Metal Silicon E-I Retrieval Circuit (Gemma 4 31B)",
        "category": "silicon_circuit",
        "species": "Silicon Transformer (Gemma 4 31B Global Layers)",
        "n_nodes": 6,
        "n_edges": 8,
        "biophysics": {
            "auroc_pre_speech": 1.0000, "L41_excitatory_auroc": 1.00,
            "L47_inhibitory_auroc": 0.07, "L53_L59_lock_auroc": 1.00,
            "receipt_ref": "PhaseAttn_Receipt_13_14_15",
        },
        "graph_edges": [
            ["L05_Gateway", "L29_Context", 1, "exc"], ["L29_Context", "L41_Recall", 3, "exc"],
            ["L41_Recall", "L47_GABA_Filter", 3, "inh"], ["L41_Recall", "L53_Lock", 4, "exc"],
            ["L47_GABA_Filter", "L53_Lock", 2, "inh"], ["L53_Lock", "L59_Output", 5, "exc"],
            ["L05_Gateway", "L59_Output", 1, "exc"], ["L29_Context", "L47_GABA_Filter", 2, "exc"],
        ],
        "notes": "Empirical silicon excitatory-inhibitory recall circuit measured on Z13 Radeon 8060S (Law VIII); enables direct isomorphism audits against biological cortical E-I motifs.",
    },
)


SEED_CYBERNETICS_BENCHMARKS: tuple[dict[str, Any], ...] = (
    {
        "bench_id": "DYSTS_LORENZ63",
        "name": "Lorenz-63 Atmospheric Convection Chaotic Attractor",
        "category": "dysts_ode",
        "dim_or_nodes": 3,
        "edges_or_params": 3,
        "invariants": {"sigma": 10.0, "rho": 28.0, "beta": 2.6667, "lambda_max": 0.9056, "kaplan_yorke_dim": 2.062, "divergence": -13.6667},
        "equations_or_topology": "dx/dt = sigma*(y - x); dy/dt = x*(rho - z) - y; dz/dt = x*y - beta*z",
        "notes": "Canonical dissipative strange attractor benchmark for Organ 83 Lyapunov and Organ 94 PySINDy recovery.",
    },
    {
        "bench_id": "DYSTS_ROSSLER",
        "name": "Rossler Continuous Folding Chaotic Oscillator",
        "category": "dysts_ode",
        "dim_or_nodes": 3,
        "edges_or_params": 3,
        "invariants": {"a": 0.2, "b": 0.2, "c": 5.7, "lambda_max": 0.0714, "kaplan_yorke_dim": 2.013},
        "equations_or_topology": "dx/dt = -y - z; dy/dt = x + a*y; dz/dt = b + z*(x - c)",
        "notes": "Single-scroll nonlinear oscillator with exact period-doubling cascade.",
    },
    {
        "bench_id": "DYSTS_FITZHUGH_NAGUMO",
        "name": "FitzHugh-Nagumo Excitable Neural / Bioelectric Relaxation Oscillator",
        "category": "dysts_ode",
        "dim_or_nodes": 2,
        "edges_or_params": 4,
        "invariants": {"a": 0.7, "b": 0.8, "tau": 12.5, "I_ext": 0.5, "hopf_bifurcation": True},
        "equations_or_topology": "dv/dt = v - v^3/3 - w + I_ext; tau*dw/dt = v + a - b*w",
        "notes": "Bridges Organ 88 neurodynamics, Organ 107 bioelectric waves, and Organ 83 limit-cycle control.",
    },
    {
        "bench_id": "IEEE_14_BUS_MATPOWER",
        "name": "MATPOWER Standard IEEE 14-Bus Transmission Test System",
        "category": "ieee_power_grid",
        "dim_or_nodes": 14,
        "edges_or_params": 20,
        "invariants": {
            "n_buses": 14, "n_branches": 20, "n_generators": 5, "total_load_mw": 259.0,
            "beta_1_cycles": 7, "base_mva": 100.0,
            "edges": [
                [1, 2, 0.05917, 160], [1, 5, 0.22304, 100], [2, 3, 0.19797, 100], [2, 4, 0.17632, 100],
                [2, 5, 0.17388, 100], [3, 4, 0.17103, 100], [4, 5, 0.04211, 120], [4, 7, 0.20912, 80],
                [4, 9, 0.55618, 60], [5, 6, 0.25202, 90], [6, 11, 0.19890, 50], [6, 12, 0.25581, 50],
                [6, 13, 0.13027, 60], [7, 8, 0.17615, 50], [7, 9, 0.11001, 80], [9, 10, 0.08450, 60],
                [9, 14, 0.27038, 50], [10, 11, 0.19207, 50], [12, 13, 0.19988, 40], [13, 14, 0.34802, 50],
            ],
        },
        "equations_or_topology": "DC/AC power-flow transmission topology (14 buses, 20 branches, 7 independent Kirchhoff mesh cycles); branch (7,8) is a single radial N-1 bridge",
        "notes": "Real IEEE 14-bus transmission benchmark for Organ 122 N-1 contingency and Organ 108 Hodge circulation loops.",
    },
    {
        "bench_id": "IEEE_30_BUS_MATPOWER",
        "name": "MATPOWER Standard IEEE 30-Bus Transmission Test System",
        "category": "ieee_power_grid",
        "dim_or_nodes": 30,
        "edges_or_params": 41,
        "invariants": {"n_buses": 30, "n_branches": 41, "n_generators": 6, "total_load_mw": 283.4, "beta_1_cycles": 12, "base_mva": 100.0},
        "equations_or_topology": "30-bus Midwest US 132/33 kV transmission benchmark with 41 branches and 12 independent cycles",
        "notes": "Mid-size N-1 contingency and optimal power flow benchmark for Organ 122.",
    },
    {
        "bench_id": "IEEE_118_BUS_MATPOWER",
        "name": "MATPOWER Standard IEEE 118-Bus Transmission Test System",
        "category": "ieee_power_grid",
        "dim_or_nodes": 118,
        "edges_or_params": 186,
        "invariants": {"n_buses": 118, "n_branches": 186, "n_generators": 54, "total_load_mw": 4242.0, "beta_1_cycles": 69, "base_mva": 100.0},
        "equations_or_topology": "118-bus large-scale American Electric Power transmission benchmark (186 branches, 69 mesh loops)",
        "notes": "High-dimensional cascade and Braess-paradox benchmark for Organ 122 + Organ 108.",
    },
    {
        "bench_id": "NASA_CMAPSS_FD001",
        "name": "NASA Prognostics C-MAPSS Turbofan Engine Degradation Benchmark (FD001)",
        "category": "control_fault",
        "dim_or_nodes": 21,
        "edges_or_params": 100,
        "invariants": {"n_sensors": 21, "n_engines_train": 100, "n_engines_test": 100, "fault_mode": "HPC_degradation", "operating_conditions": 1},
        "equations_or_topology": "21 multi-sensor run-to-failure trajectories for conformal remaining-useful-life (RUL) and Organ 104 cybernetic risk control",
        "notes": "NASA Public Domain prognostics benchmark for fault isolation and conformal PID risk calibration.",
    },
)


SEED_PHYSICS_ISOTOPES_OPTICS: tuple[dict[str, Any], ...] = (
    {"entry_id": "ISO_1H", "name": "Hydrogen-1 (Protium) AME2020", "category": "isotope_ame2020", "symbol_or_formula": "1H", "val_primary": 1.007825031898, "val_secondary": 99.9855, "data": {"Z": 1, "A": 1, "mass_u": 1.007825031898, "abundance_pct": 99.9855}, "notes": "Exact AME2020 neutral atomic mass in Da (u)."},
    {"entry_id": "ISO_12C", "name": "Carbon-12 AME2020 Exact Mass Standard", "category": "isotope_ame2020", "symbol_or_formula": "12C", "val_primary": 12.000000000, "val_secondary": 98.93, "data": {"Z": 6, "A": 12, "mass_u": 12.0, "abundance_pct": 98.93}, "notes": "Exact definition of the unified atomic mass unit (12.0 Da)."},
    {"entry_id": "ISO_13C", "name": "Carbon-13 AME2020", "category": "isotope_ame2020", "symbol_or_formula": "13C", "val_primary": 13.003354835336, "val_secondary": 1.07, "data": {"Z": 6, "A": 13, "mass_u": 13.003354835336, "abundance_pct": 1.07}, "notes": "NMR-active stable carbon isotope (spin 1/2)."},
    {"entry_id": "ISO_14N", "name": "Nitrogen-14 AME2020", "category": "isotope_ame2020", "symbol_or_formula": "14N", "val_primary": 14.003074004251, "val_secondary": 99.636, "data": {"Z": 7, "A": 14, "mass_u": 14.003074004251, "abundance_pct": 99.636}, "notes": "Dominant stable nitrogen nuclide."},
    {"entry_id": "ISO_15N", "name": "Nitrogen-15 AME2020", "category": "isotope_ame2020", "symbol_or_formula": "15N", "val_primary": 15.000108898266, "val_secondary": 0.364, "data": {"Z": 7, "A": 15, "mass_u": 15.000108898266, "abundance_pct": 0.364, "15N4_neutral_u": 60.000435593}, "notes": "Forensic benchmark: neutral 15N4 has mass 60.000436 u and z=0 (no m/z, cannot be Paul-trapped without ionization)."},
    {"entry_id": "ISO_16O", "name": "Oxygen-16 AME2020", "category": "isotope_ame2020", "symbol_or_formula": "16O", "val_primary": 15.994914619257, "val_secondary": 99.757, "data": {"Z": 8, "A": 16, "mass_u": 15.994914619257, "abundance_pct": 99.757}, "notes": "Doubly magic stable oxygen nuclide."},
    {"entry_id": "OPT_SIO2_FUSED", "name": "Fused Silica (SiO2) Malitson Optical Dispersion", "category": "optical_nk", "symbol_or_formula": "SiO2", "val_primary": 1.45846, "val_secondary": 0.0, "data": {"n_589nm": 1.45846, "n_1064nm": 1.44963, "n_1550nm": 1.44402, "abbe_vd": 67.82, "transmission_um": [0.18, 2.5]}, "notes": "RefractiveIndex.INFO standard low-loss cavity/fiber glass."},
    {"entry_id": "OPT_SI_CRYSTAL", "name": "Crystalline Silicon (Si) Infrared Optical Constants", "category": "optical_nk", "symbol_or_formula": "Si", "val_primary": 3.4777, "val_secondary": 0.0, "data": {"n_1550nm": 3.4777, "n_1064nm": 3.5537, "bandgap_ev": 1.12, "transmission_um": [1.2, 8.0]}, "notes": "High-index silicon photonics waveguide core at 1550 nm telecom band."},
    {"entry_id": "OPT_DIAMOND", "name": "Diamond (C) Optical Dispersion", "category": "optical_nk", "symbol_or_formula": "C_diamond", "val_primary": 2.4173, "val_secondary": 0.0, "data": {"n_589nm": 2.4173, "n_1064nm": 2.3915, "thermal_cond_w_mk": 2200.0, "transmission_um": [0.23, 2.5]}, "notes": "Ultra-wideband high-thermal-conductivity optical crystal and Raman laser medium."},
    {"entry_id": "OPT_LINBO3", "name": "Lithium Niobate (LiNbO3) Electro-Optic Nonlinear Crystal", "category": "optical_nk", "symbol_or_formula": "LiNbO3", "val_primary": 2.286, "val_secondary": 2.203, "data": {"n_o_633nm": 2.286, "n_e_633nm": 2.203, "r33_pm_v": 30.8}, "notes": "Birefringent Pockels electro-optic modulator and second-harmonic generation crystal."},
)
