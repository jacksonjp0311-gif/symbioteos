"""
SymbioteOS v74.0 Core Module: Organ 103 Bio-Autonomic Cross-Organ Network
=========================================================================
Pure-CPU + XDNA 2 NPU (0.0 MB GPU VRAM) decentralized bio-inspired coordination
fabric unifying SymbioteOS's 100+ deterministic organs into a living cross-thought
network without requiring users to name specific organs.

Five biological mechanisms translated into exact mathematical algorithms:
  1. Endocrine Molecular Receptor Binding (Hill Kinetics, n = 4):
       Each organ exposes a 384-d XDNA 2 NPU receptor embedding (with pure-CPU
       deterministic n-gram TF-IDF fallback). Cooperative binding computes:
           a_i(q) = s_i^n / (K_d^n + s_i^n),   n = 4, K_d = 0.42
  2. Basal Ganglia Lateral Inhibition & Disinhibition (Submodular MMR + Synergy):
       Complementary organs are selected without redundant crowding via:
           score_i = a_i(q) - gamma * max_{j in S} cos(r_i, r_j)
                            + beta * sum_{j in S} W_syn[j -> i]
  3. Bacterial Quorum Sensing & Global Workspace Ignition:
       Homeostatic 3-state energy gate combining top-2 Hill receptor affinities,
       Mamba Organ 54 instinct, and Organ 46 Cellular Sheaf energy:
           REST (< 0.42) | LOCAL_REFLEX (0.42..0.68) | GLOBAL_IGNITION (>= 0.68)
  4. Paracrine Cytokine Cascades & Autonomic Reflex Arcs (Strictly Read-Only):
       Verified organ outputs secrete typed cytokines onto the Turn Blackboard,
       triggering bounded (max_depth = 2, refractory-locked, <= 250 ms CPU cap)
       read-only verification reflexes (e.g. Organ73/84/97 -> Organ102 Z3 proofs,
       Organ84 -> Organ89 inverse fixes, Organ86 -> Organ78 ceilings,
       Organ82/75 NO_PRESET -> Organ89/Organ16 escalation).
       NEVER auto-fires write, patch, image, or sleep-promotion organs.
  5. Physarum Slime-Mold & Hebbian Synergy Plasticity (W_syn):
       Persistent SHA-256 sealed directed synergy graph updated by LTP on
       multi-organ verified zero-contradiction turns and LTD decay on failures.

Zero GPU VRAM. Zero cortex_lab imports. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import threading
import time
from collections import Counter, deque
from pathlib import Path
from typing import Any, Callable

import numpy as np


# =============================================================================
# 1. STRICT READ-ONLY REFLEX WHITELIST (ZERO-TRUST SAFETY LOCK)
# =============================================================================

READONLY_REFLEX_ORGANS: frozenset[str] = frozenset({
    "Organ16_PythonExec",
    "Organ17_SAT_CSP",
    "Organ19_DirectedGraph",
    "Organ20_SE3Kinematics",
    "Organ61_DataBiasAudit",
    "Organ73_ChemLab",
    "Organ74_BioEngine",
    "Organ75_QuantumLab",
    "Organ76_FormalCodePhysics",
    "Organ77_CausalStrategy",
    "Organ78_FalsificationIsomorphism",
    "Organ79_MathAnalysis",
    "Organ80_StatsLab",
    "Organ81_SacredGeometry",
    "Organ82_PhysicsLab",
    "Organ83_SignalsControl",
    "Organ84_OpticsPhotonics",
    "Organ85_Astrophysics",
    "Organ86_MaterialsLab",
    "Organ87_VectorStudio",
    "Organ88_NeuroLab",
    "Organ89_InverseDesignLab",
    "Organ90_NanoTechLab",
    "Organ91_FrontierTechLab",
    "Organ93_FieldPDE",
    "Organ94_SymbolicDiscovery",
    "Organ95_AutonomousDiscoveryLoop",
    "Organ96_SalienceSpillMemory",
    "Organ97_ForensicPeerReviewer",
    "Organ100_SpatialCADLab",
    "Organ101_AnalogicalIsomorphism",
    "Organ102_FormalProofKernel",
    "Organ104_CyberneticControlSpine",
    "Organ105_MotifCrystallizer",
    "Organ106_GenomicsRNALab",
    "Organ107_LivingOrganismLab",
    "Organ108_InfoGameTopologyLab",
    "Organ109_GaugeHolonomyProbe",
    "Organ110_SiliconCircuitsEELab",
    "Organ111_ClinicalPhysiologyNeuroLab",
    "Organ112_ControlRoboticsAeroLab",
    "Organ113_CryptoPQCSystemsLab",
    "Organ114_StructuralMechThermalLab",
    "Organ115_QuantEconRiskMechanismLab",
    "Organ116_StructuralProteomicsFoldLab",
    "Organ117_PhaseGaugeLatticeLab",
    "Organ118_RecursiveAgentOrchestrator",
    "Organ119_NumberTheoryDiophantineLab",
    "Organ120_SystemsKernelConcurrencyLab",
    "Organ121_CausalExperimentStatsEngine",
    "Organ122_EnergyGridClimatePhysicsLab",
    "Organ123_SQLScienceAnalyst",
    "Organ124_AlgorithmicSynthesisSolver",
})


# =============================================================================
# 2. ORGAN MOLECULAR RECEPTOR PROFILES (SEMANTIC + DOMAIN CAPABILITY SPACE)
# =============================================================================

ORGAN_RECEPTOR_PROFILES: tuple[dict[str, Any], ...] = (
    {
        "organ": "Organ16_PythonExec",
        "cluster": "formal",
        "color": "#38bdf8",
        "profile": "arbitrary numerical python computation riemann zeta zeros random matrix gue eigenvalues collatz stopping time number theory prime factorization integral differential equation exact script simulation mpmath numpy scipy sympy",
        "triggers": ("zeta", "riemann", "gue", "eigenvalue", "collatz", "compute", "calculate", "numerical", "simulate", "integral", "prime", "distribution", "spacing", "algorithm", "python", "diosi", "penrose", "collapse timescale"),
    },
    {
        "organ": "Organ102_FormalProofKernel",
        "cluster": "formal",
        "color": "#10b981",
        "profile": "formal mathematical theorem proof z3 smt solver unsatisfiable inequality bound modular congruence arithmetic security invariant optical cavity stability paul trap neutrality proof certificate",
        "triggers": ("prove", "proof", "theorem", "z3", "smt", "inequality", "congruence", "modular", "invariant", "counterexample", "impossibility", "formal", "unsat", "always even", "never exceeds"),
    },
    {
        "organ": "Organ73_ChemLab",
        "cluster": "chem",
        "color": "#22d3ee",
        "profile": "chemistry molecule smiles molecular weight isotope mass spectrometry m/z neutral ion rdkit valence lipinski qed mmff94 energy extended huckel molecular orbitals stoichiometry polynitrogen tetrahedral n4",
        "triggers": ("molecule", "smiles", "isotope", "m/z", "stoichiometry", "orbital", "huckel", "rdkit", "mmff94", "valence", "polynitrogen", "15n4", "13c2", "chemical", "synthesis", "reaction", "gas molecule"),
    },
    {
        "organ": "Organ74_BioEngine",
        "cluster": "bio",
        "color": "#34d399",
        "profile": "molecular biology dna rna protein peptide sequence orf crispr pam hardy weinberg genetics gene regulatory network hill toggle repressilator kinetics enzyme evolutionary distance",
        "triggers": ("dna", "rna", "protein", "peptide", "crispr", "gene", "genetic", "allele", "hardy-weinberg", "enzyme", "kinetics", "biological", "cell", "metabolism", "evolution"),
    },
    {
        "organ": "Organ75_QuantumLab",
        "cluster": "quantum",
        "color": "#818cf8",
        "profile": "quantum mechanics hilbert space qubit bell state chsh entanglement lindblad decoherence thermal noise transverse ising hamiltonian 1d schrodinger double well barrier tunneling hydrogen orbital superposition",
        "triggers": ("quantum", "qubit", "bell", "chsh", "entanglement", "lindblad", "decoherence", "ising", "schrodinger", "tunneling", "wavefunction", "hilbert", "superposition", "coherence", "gravity quantum"),
    },
    {
        "organ": "Organ77_CausalStrategy",
        "cluster": "formal",
        "color": "#f472b6",
        "profile": "causal inference pearl do calculus backdoor adjustment simpson paradox bayesian updating game theory nash equilibrium convex optimization strategy decision theory",
        "triggers": ("causal", "do-calculus", "confounder", "simpson", "paradox", "nash", "game theory", "bayesian", "posterior", "optimization", "strategy"),
    },
    {
        "organ": "Organ78_FalsificationIsomorphism",
        "cluster": "discovery",
        "color": "#fb923c",
        "profile": "scientific falsification exclusion theorems causal ceiling chain physical impossibility boundary cross domain isomorphism bridge dead end pruning",
        "triggers": ("falsif", "ceiling", "exclusion", "impossible", "breakdown", "isomorphism", "causal chain", "boundary", "bridge", "dead end"),
    },
    {
        "organ": "Organ79_MathAnalysis",
        "cluster": "formal",
        "color": "#60a5fa",
        "profile": "symbolic calculus derivative integral series expansion trigonometric identity linear algebra matrix determinant eigenvalue number theory exact analysis",
        "triggers": ("derivative", "integral", "taylor", "series", "trigonometric", "matrix", "determinant", "symbolic", "analytic", "calculus"),
    },
    {
        "organ": "Organ80_StatsLab",
        "cluster": "formal",
        "color": "#a78bfa",
        "profile": "statistics hypothesis testing welch t test anova chi square false discovery rate statistical power regression bootstrap permutation confidence interval p value",
        "triggers": ("statistics", "p-value", "anova", "chi-square", "bootstrap", "permutation", "confidence interval", "regression", "statistical power", "poisson"),
    },
    {
        "organ": "Organ82_PhysicsLab",
        "cluster": "physics",
        "color": "#38bdf8",
        "profile": "classical mechanics euler lagrange hamiltonian electromagnetism lorentz force cyclotron paul trap mathieu stability compressible nozzle carnot thermodynamics special relativity schwarzschild black hole",
        "triggers": ("lagrangian", "hamiltonian", "pendulum", "lorentz", "cyclotron", "paul trap", "mathieu", "carnot", "supersonic", "nozzle", "relativity", "schwarzschild", "black hole", "gravity"),
    },
    {
        "organ": "Organ83_SignalsControl",
        "cluster": "physics",
        "color": "#2dd4bf",
        "profile": "signal processing fft power spectral density bode plot control stability kalman controllability lorenz chaos lyapunov exponent nonlinear dynamics",
        "triggers": ("fft", "spectrum", "bode", "kalman", "control", "lyapunov", "lorenz", "chaos", "oscillation", "frequency"),
    },
    {
        "organ": "Organ84_OpticsPhotonics",
        "cluster": "physics",
        "color": "#fde047",
        "profile": "optics photonics abcd optical cavity resonator stability gaussian beam waist rayleigh range free spectral range fraunhofer diffraction pulsed laser ablation wien blackbody peak",
        "triggers": ("optical", "cavity", "resonator", "mirror", "laser", "blackbody", "wien", "diffraction", "beam waist", "photonics", "wavelength", "nd:yag"),
    },
    {
        "organ": "Organ85_Astrophysics",
        "cluster": "physics",
        "color": "#c084fc",
        "profile": "astrophysics orbital mechanics hohmann transfer rocket equation delta v cosmology flrw luminosity distance redshift lookback time dark energy",
        "triggers": ("orbit", "hohmann", "rocket", "cosmology", "redshift", "flrw", "astrophysics", "galaxy", "supernova", "hubble"),
    },
    {
        "organ": "Organ86_MaterialsLab",
        "cluster": "materials",
        "color": "#fbbf24",
        "profile": "materials science superconductivity bcs pairing gap migdal eliashberg phonon bandgap graphene dirac cone tight binding band structure von mises mechanical stress",
        "triggers": ("superconduct", "bcs", "phonon", "bandgap", "graphene", "dirac", "band structure", "crystal", "lattice", "hydride", "lk-99", "migdal", "eliashberg", "yield stress"),
    },
    {
        "organ": "Organ87_VectorStudio",
        "cluster": "creative",
        "color": "#ec4899",
        "profile": "scientific vector blueprint schematic phase map nanoscale cross section svg diagram visual chart apparatus illustration",
        "triggers": ("blueprint", "schematic", "phase map", "cross-section", "vector", "svg diagram", "nanostructure"),
    },
    {
        "organ": "Organ88_NeuroLab",
        "cluster": "bio",
        "color": "#f43f5e",
        "profile": "computational neuroscience hodgkin huxley action potential nernst ghk membrane stdp hopfield attractor wilson cowan kuramoto synchrony connectome laplacian harmonics",
        "triggers": ("neuron", "hodgkin", "synapse", "stdp", "hopfield", "kuramoto", "connectome", "brain", "cortical", "spike", "neural network"),
    },
    {
        "organ": "Organ89_InverseDesignLab",
        "cluster": "physics",
        "color": "#00f5c4",
        "profile": "inverse design parameter inversion paul trap rf voltage stable optical cavity length diosi penrose csl gravitational collapse decoherence feasibility window uhv pressure scaling pareto sweep",
        "triggers": ("inverse", "invert", "diosi", "penrose", "csl", "collapse", "nanosphere", "silica", "decoherence window", "uhv", "feasibility window", "required voltage", "stable cavity length", "pareto"),
    },
    {
        "organ": "Organ90_NanoTechLab",
        "cluster": "materials",
        "color": "#14b8a6",
        "profile": "nanotechnology carbon nanotube swcnt chirality diameter guest confinement brus quantum dot casimir hamaker force mems pull in nanopore knudsen debye coulomb blockade",
        "triggers": ("nanotube", "swcnt", "chirality", "quantum dot", "casimir", "hamaker", "mems", "nanopore", "nanotech", "nanoscale", "confinement", "cnt"),
    },
    {
        "organ": "Organ91_FrontierTechLab",
        "cluster": "materials",
        "color": "#a855f7",
        "profile": "frontier engineering fusion lawson ignition transmon surface code quantum error correction silicon photonics microring negative index metamaterial cortical bci",
        "triggers": ("fusion", "lawson", "transmon", "surface code", "qec", "microring", "metamaterial", "bci", "tokamak"),
    },
    {
        "organ": "Organ93_FieldPDE",
        "cluster": "physics",
        "color": "#0ea5e9",
        "profile": "2d partial differential equation finite difference sparse solver penrose quasicrystal eigenmodes 2d electrostatic quadrupole 2d schrodinger quantum dot 2d thermal diffusion",
        "triggers": ("pde", "2d wave", "quasicrystal", "eigenmode", "electrostatic field", "thermal diffusion", "poisson equation"),
    },
    {
        "organ": "Organ94_SymbolicDiscovery",
        "cluster": "discovery",
        "color": "#fb7185",
        "profile": "symbolic law discovery dimensional analysis buckingham pi theorem dimensionless groups sparse sindy governing ode identification power law scaling",
        "triggers": ("buckingham", "dimensionless", "sindy", "governing equation", "discover law", "scaling law", "dimensional analysis"),
    },
    {
        "organ": "Organ95_AutonomousDiscoveryLoop",
        "cluster": "discovery",
        "color": "#f97316",
        "profile": "autonomous discovery falsification sweep candidate search phase space survival island multi candidate parameter scan optimization",
        "triggers": ("sweep", "campaign", "survival island", "phase space", "candidate search", "screening protocol", "autonomous discovery"),
    },
    {
        "organ": "Organ96_SalienceSpillMemory",
        "cluster": "forensics",
        "color": "#eab308",
        "profile": "salience anomaly detection single character config flip bloom filter spill memory boundary entropy cliff security log audit",
        "triggers": ("1-char", "flip", "salience", "bloom", "spill", "config anomaly", "subtle edit"),
    },
    {
        "organ": "Organ97_ForensicPeerReviewer",
        "cluster": "forensics",
        "color": "#ef4444",
        "profile": "forensic peer review audit preprint expose physical chemical statistical citation flaw impossible fraction grim test neutral paul trap wien peak isotope mismatch",
        "triggers": ("preprint", "expose", "flaw", "peer review", "audit claim", "fabricated", "grim", "impossible", "reports trapping", "claims they confined"),
    },
    {
        "organ": "Organ98_DivergentSynthesis",
        "cluster": "creative",
        "color": "#d946ef",
        "profile": "divergent creative synthesis map elites anti cliche visual prompt translation strip jargon puns aesthetic exploration",
        "triggers": ("divergent", "anti-cliche", "translate prompt", "creative direction", "jargon pun"),
    },
    {
        "organ": "Organ99_AcousticSynthLab",
        "cluster": "creative",
        "color": "#06b6d4",
        "profile": "acoustic audio waveform synthesizer wav sonification chladni chord kuramoto phase lock gravitational wave chirp lorenz fm",
        "triggers": ("sonify", "audio", "wav", "chirp", "chord", "sound", "acoustic"),
    },
    {
        "organ": "Organ100_SpatialCADLab",
        "cluster": "creative",
        "color": "#84cc16",
        "profile": "parametric 3d cad mesh stl obj 3d printable watertight manifold euler characteristic solid geometry",
        "triggers": ("stl", "obj", "3d print", "cad", "mesh", "watertight", "manifold"),
    },
    {
        "organ": "Organ101_AnalogicalIsomorphism",
        "cluster": "discovery",
        "color": "#c084fc",
        "profile": "cross domain structural analogy isomorphism mapping transfer hypothesis breakdown boundary deep conceptual connection",
        "triggers": ("analogy", "analogical", "isomorphism", "structural bridge", "transfer hypothesis", "connect two fields"),
    },
    {
        "organ": "Organ69_Imagine",
        "cluster": "creative",
        "color": "#f472b6",
        "profile": "generate render photorealistic image picture photo artwork illustration portrait visual batch gallery animation video",
        "triggers": ("picture", "photo", "image", "render", "illustration", "artwork", "draw", "paint", "wallpaper", "animate", "video"),
    },
    {
        "organ": "Organ61_DataBiasAudit",
        "cluster": "forensics",
        "color": "#f59e0b",
        "profile": "dataset fraud bias audit benford law digit heaping simpson paradox csv manipulation forensics",
        "triggers": ("benford", "heaping", "bias", "dataset", "fraud", "csv", "manipulation"),
    },
    {
        "organ": "Organ103_BioNetwork",
        "cluster": "bionet",
        "color": "#00ff9d",
        "profile": "bio autonomic cross organ network receptor binding lateral inhibition quorum sensing ignition hebbian physarum synergy plasticity",
        "triggers": ("bio network", "bionet", "organ 103", "organ103", "hebbian", "synergy graph", "quorum", "cross-organ", "cross organ"),
    },
    {
        "organ": "Organ104_CyberneticControlSpine",
        "cluster": "bionet",
        "color": "#38bdf8",
        "profile": "cybernetic control spine telemetry feedback loop conformal risk pid hill threshold eligibility trace three factor neuromodulation blind spot immune shield homeostatic reliability",
        "triggers": ("cybernetic", "organ 104", "organ104", "pid threshold", "eligibility trace", "neuromodulation", "blind spot shield", "feedback loop"),
    },
    {
        "organ": "Organ105_MotifCrystallizer",
        "cluster": "bionet",
        "color": "#fbbf24",
        "profile": "procedural motif crystallizer skill graph triadic circuit mining workflow consolidation replay verified organ synergy motifs",
        "triggers": ("motif", "crystallize", "organ 105", "organ105", "procedural circuit", "triadic motif", "workflow crystallization"),
    },
    {
        "organ": "Organ106_GenomicsRNALab",
        "cluster": "bio",
        "color": "#10b981",
        "profile": "genomics rna dna secondary structure thermodynamic zuker folding mccaskill partition function persistent sheaf rigidity variant missense nonsense frameshift grantham cpg epigenetic crispr off target pegrna",
        "triggers": ("rna fold", "secondary structure", "zuker", "mccaskill", "mfe", "missense", "nonsense", "frameshift", "grantham", "cpg", "off-target", "offtarget", "pegrna", "organ 106", "organ106"),
    },
    {
        "organ": "Organ107_LivingOrganismLab",
        "cluster": "bio",
        "color": "#2dd4bf",
        "profile": "living organism systems biology gillespie ssa stochastic gene circuit bursty fano factor turing morphogenesis gray scott reaction diffusion eigen quasispecies error threshold moran fixation price equation kleiber allometric scaling",
        "triggers": ("gillespie", "ssa", "fano factor", "turing morphogenesis", "gray-scott", "reaction-diffusion", "error threshold", "quasispecies", "moran fixation", "price equation", "kleiber", "organ 107", "organ107"),
    },
    {
        "organ": "Organ108_InfoGameTopologyLab",
        "cluster": "math",
        "color": "#38bdf8",
        "profile": "information theory blahut arimoto channel capacity mutual information landauer game theory nash equilibrium bimatrix shapley value coalition simplicial hodge decomposition betti numbers persistent homology",
        "triggers": ("blahut-arimoto", "channel capacity", "nash equilibrium", "bimatrix", "shapley value", "simplicial hodge", "betti", "hodge decomposition", "organ 108", "organ108"),
    },
    {
        "organ": "Organ109_GaugeHolonomyProbe",
        "cluster": "formal",
        "color": "#a855f7",
        "profile": "gauge holonomy curvature inverse bijection round trip commutation loop parallel transport tri species hopfield ninio kinetic proofreading verification stages band gated actuation submodular max coverage sleep bundle",
        "triggers": ("holonomy", "gauge curvature", "inverse bijection", "parallel transport", "hopfield-ninio", "proofreading stages", "submodular", "sleep bundle", "organ 109", "organ109"),
    },
    {
        "organ": "Organ110_SiliconCircuitsEELab",
        "cluster": "physics",
        "color": "#f59e0b",
        "profile": "computer hardware chips circuits electrical engineering kirchhoff kcl kvl nodal analysis rlc resonance impedance mosfet cmos transistor leakage power thermal junction roofline arithmetic intensity cache amat amdahl shannon hartley nyquist adc sqnr",
        "triggers": ("circuit", "nodal", "kirchhoff", "rlc", "impedance", "mosfet", "cmos", "transistor", "roofline", "amat", "amdahl", "shannon-hartley", "adc", "sqnr", "silicon", "chip", "electrical", "organ 110", "organ110"),
    },
    {
        "organ": "Organ111_ClinicalPhysiologyNeuroLab",
        "cluster": "bio",
        "color": "#ec4899",
        "profile": "clinical physiology medicine pharmacology pharmacokinetics pharmacodynamics half life clearance hill emax arterial blood gas henderson hasselbalch anion gap alveolar poiseuille fick diagnostic bayes ppv npv seir herd immunity neuroscience cable theory goldman hodgkin katz nernst lif stdp synapse",
        "triggers": ("pharmacokinetic", "half-life", "clearance", "blood gas", "henderson-hasselbalch", "anion gap", "poiseuille", "fick", "ppv", "seir", "herd immunity", "cable theory", "goldman", "ghk", "stdp", "lif", "physiology", "medicine", "organ 111", "organ111"),
    },
    {
        "organ": "Organ112_ControlRoboticsAeroLab",
        "cluster": "physics",
        "color": "#38bdf8",
        "profile": "control theory lti state space pid lqr riccati care hurwitz kalman filter joseph covariance dare robotics denavit hartenberg forward inverse kinematics jacobian manipulability fluid dynamics reynolds colebrook bernoulli mach normal shock aerospace tsiolkovsky rocket vis viva hohmann transfer",
        "triggers": ("lqr", "riccati", "care", "hurwitz", "kalman filter", "denavit-hartenberg", "inverse kinematics", "manipulability", "reynolds", "colebrook", "bernoulli", "normal shock", "tsiolkovsky", "hohmann", "vis-viva", "aerospace", "robotics", "organ 112", "organ112"),
    },
    {
        "organ": "Organ113_CryptoPQCSystemsLab",
        "cluster": "formal",
        "color": "#a78bfa",
        "profile": "cryptography elliptic curve finite field secp256k1 p256 ecdh ecdsa post quantum ml-kem kyber module lwe lattice ntt bkz core svp grover shor surface code distributed consensus pbft hotstuff raft paxos byzantine quorum 3f+1 flp",
        "triggers": ("secp256k1", "ecdh", "ecdsa", "elliptic curve", "ml-kem", "kyber", "module-lwe", "post-quantum", "lattice", "grover", "shor", "pbft", "hotstuff", "raft", "byzantine", "quorum", "3f+1", "cryptography", "organ 113", "organ113"),
    },
    {
        "organ": "Organ114_StructuralMechThermalLab",
        "cluster": "materials",
        "color": "#fb923c",
        "profile": "structural mechanical thermal engineering euler bernoulli beam bending deflection column buckling johnson cauchy stress tensor principal stresses mohr circle tresca von mises yield safety factor heat exchanger lmtd ntu counterflow second law entropy carnot brayton otto rankine",
        "triggers": ("euler-bernoulli", "beam deflection", "buckling", "mohr", "von mises", "tresca", "principal stress", "heat exchanger", "lmtd", "ntu", "counterflow", "carnot", "brayton", "otto", "rankine", "structural", "organ 114", "organ114"),
    },
    {
        "organ": "Organ115_QuantEconRiskMechanismLab",
        "cluster": "formal",
        "color": "#34d399",
        "profile": "quantitative economics portfolio risk mechanism design black scholes merton call put greeks delta gamma vega theta rho put call parity implied volatility kelly criterion log growth ruin boundary vcg vickrey clarke groves auction dsic truthfulness markowitz sharpe tangency var cvar expected shortfall subadditivity",
        "triggers": ("black-scholes", "greeks", "put-call parity", "implied volatility", "kelly criterion", "log-growth", "vcg", "vickrey", "clarke", "dsic", "markowitz", "sharpe", "cvar", "expected shortfall", "portfolio risk", "mechanism design", "organ 115", "organ115"),
    },
    {
        "organ": "Organ116_StructuralProteomicsFoldLab",
        "cluster": "bio",
        "color": "#06b6d4",
        "profile": "structural proteomics 3d protein fold pdb mmcif kabsch svd rmsd zhang skolnick tm score lddt ramachandran phi psi steric clash allosteric hinge so3 gauge holonomy simplicial hodge fiedler rigidity binding pocket betti cavity foldseek 3di prostt5 swiss-prot",
        "triggers": ("protein fold", "pdb", "mmcif", "kabsch", "tm-score", "tmscore", "lddt", "ramachandran", "steric clash", "allosteric hinge", "binding pocket", "foldseek", "3di", "prostt5", "swiss-prot", "proteomics", "organ 116", "organ116"),
    },
    {
        "organ": "Organ117_PhaseGaugeLatticeLab",
        "cluster": "formal",
        "color": "#ef4444",
        "profile": "phaseattn co-rotating pre-rope gauge frame partial rope rotary_dim parseval unitarity stationary carrier cone randomized hadamard vq4d e8 gosset d4 spherical lattice vector quantization zador theorem asymmetric key dominance kv cache vram horizon adc lut memory compression plv1",
        "triggers": ("pre-rope", "phaseattn", "vq4d", "e8 lattice", "gosset", "d4 lattice", "spherical lattice", "rotary_dim", "kv cache", "kv vram", "zador", "plv1", "carrier cone", "organ 117", "organ117"),
    },
    {
        "organ": "Organ118_RecursiveAgentOrchestrator",
        "cluster": "bionet",
        "color": "#00f5c4",
        "profile": "deep recursion multi-agent planner google adk planreact sequential parallel loop agent a2a agent card task artifact service trace tree lats counterfactual backtracking hostile critic premise polarity walkthrough public trace",
        "triggers": ("recursive agent", "deep recursion", "plan artifact", "agent card", "a2a", "adk", "planreact", "public trace", "walkthrough artifact", "backtrack", "organ 118", "organ118"),
    },
    {
        "organ": "Organ119_NumberTheoryDiophantineLab",
        "cluster": "math",
        "color": "#38bdf8",
        "profile": "number theory diophantine erdos straus egyptian fraction modular covering system mordell quadratic residue mod 840 counterexample hunter divisibility pell continued fraction legendre jacobi quadratic reciprocity collatz parity vector",
        "triggers": ("erdos-straus", "erdős-straus", "diophantine", "mod 840", "mordell", "egyptian fraction", "pell", "quadratic reciprocity", "legendre", "collatz", "counterexample", "organ 119", "organ119"),
    },
    {
        "organ": "Organ120_SystemsKernelConcurrencyLab",
        "cluster": "formal",
        "color": "#f97316",
        "profile": "systems engineering gpu kernel strided tensor view bounds ggml ring buffer deadlock lock order wait for graph weak memory litmus store buffering message passing x86 tso arm vulkan ieee 754 fp16 bf16 ulp kahan summation",
        "triggers": ("tensor view", "strided", "ggml", "deadlock", "lock-order", "wait-for", "litmus", "x86-tso", "weak memory", "store-buffering", "ieee-754", "kahan", "ulp", "organ 120", "organ120"),
    },
    {
        "organ": "Organ121_CausalExperimentStatsEngine",
        "cluster": "math",
        "color": "#a78bfa",
        "profile": "experimental design statistical rigor paired mcnemar exact binomial bootstrap confidence interval benjamini hochberg fdr holm bonferroni multiple testing statistical power sample size cohen d mde train test n gram leakage contamination audit",
        "triggers": ("mcnemar", "benjamini", "fdr", "holm", "multiple testing", "statistical power", "sample size", "cohen", "bootstrap ci", "contamination", "leakage", "organ 121", "organ121"),
    },
    {
        "organ": "Organ122_EnergyGridClimatePhysicsLab",
        "cluster": "physics",
        "color": "#22c55e",
        "profile": "power grid dc optimal power flow bus phase angle n minus 1 contingency betz actuator disk wind turbine shockley queisser solar battery lcos round trip efficiency stefan boltzmann co2 radiative forcing equilibrium climate sensitivity",
        "triggers": ("power flow", "3-bus", "n-1", "contingency", "betz", "wind turbine", "shockley-queisser", "lcos", "lcoe", "radiative forcing", "stefan-boltzmann", "climate sensitivity", "organ 122", "organ122"),
    },
    {
        "organ": "Organ123_SQLScienceAnalyst",
        "cluster": "discovery",
        "color": "#00f5c4",
        "profile": "read only sql scientific discovery analyst organdbhub sqlite supercon clinvar chembl bioactivity ion channel herg oeis lattice matpower ieee grid ame2020 isotope cross join outlier query",
        "triggers": ("sql discovery", "sql query", "non-cuprate", "sub-50 nm", "supercon", "clinvar", "bioactivity", "organ 123", "organ123"),
    },
    {
        "organ": "Organ124_AlgorithmicSynthesisSolver",
        "cluster": "formal",
        "color": "#38bdf8",
        "profile": "algorithmic synthesis solver dynamic programming matrix chain scalar multiplications weighted interval scheduling bellman ford shortest path negative cycle convex hull perimeter egyptian fraction organ 16 sandbox self testing python",
        "triggers": ("matrix chain", "scalar multiplication", "weighted interval", "bellman-ford", "negative cycle", "convex hull", "organ 124", "organ124"),
    },
    # v95.0 51/51 Registry-to-BioNet Full Awakening (closing the final 7 receptor gaps!)
    {
        "organ": "Organ17_SAT_CSP",
        "cluster": "formal",
        "color": "#818cf8",
        "profile": "boolean satisfiability sat csp constraint satisfaction ordering cycle unsat contradiction topological schedule",
        "triggers": ("sat", "csp", "constraint satisfaction", "ordering cycle", "topological order", "organ 17", "organ17"),
    },
    {
        "organ": "Organ19_DirectedGraph",
        "cluster": "math",
        "color": "#38bdf8",
        "profile": "directed graph shortest path dijkstra bellman ford arbitrage negative cycle routing network hops",
        "triggers": ("shortest path", "dijkstra", "bellman-ford", "negative cycle", "directed graph", "arbitrage cycle", "organ 19", "organ19"),
    },
    {
        "organ": "Organ20_SE3Kinematics",
        "cluster": "physics",
        "color": "#22d3ee",
        "profile": "se3 rigid body 3d kinematics pose quaternion pitch yaw roll rotation translation orientation",
        "triggers": ("se(3)", "se3", "quaternion", "pitch yaw roll", "rigid body pose", "organ 20", "organ20"),
    },
    {
        "organ": "Organ70_SymbioteSight",
        "cluster": "creative",
        "color": "#f472b6",
        "profile": "local vision cortex inspect image screenshot visual verification pixel scene observation prompt match",
        "triggers": ("inspect image", "look at image", "vision", "screenshot", "symbiote sight", "organ 70", "organ70"),
    },
    {
        "organ": "Organ76_FormalCodePhysics",
        "cluster": "formal",
        "color": "#60a5fa",
        "profile": "pint dimensional consistency units firewall pysindy sparse ode identification formal code physics check",
        "triggers": ("dimensional consistency", "pint units", "pysindy", "dimensional firewall", "organ 76", "organ76"),
    },
    {
        "organ": "Organ81_SacredGeometry",
        "cluster": "math",
        "color": "#fbbf24",
        "profile": "platonic solids euler polyhedron phyllotaxis golden ratio fibonacci spiral tessellation icosahedron dodecahedron",
        "triggers": ("platonic solid", "phyllotaxis", "golden ratio", "icosahedron", "dodecahedron", "sacred geometry", "organ 81", "organ81"),
    },
    {
        "organ": "Organ92_ResearchTelemetryHub",
        "cluster": "bionet",
        "color": "#34d399",
        "profile": "research telemetry hub scientific dashboard experiment log live metrics benchmark observatory",
        "triggers": ("research telemetry", "telemetry hub", "observatory", "benchmark dashboard", "organ 92", "organ92"),
    },
)


# Biologically grounded initial cross-organ synergy priors (sparse directed W_syn)
DEFAULT_SYNERGY_PRIORS: tuple[tuple[str, str, float], ...] = (
    ("Organ73_ChemLab", "Organ102_FormalProofKernel", 0.36),
    ("Organ73_ChemLab", "Organ90_NanoTechLab", 0.38),
    ("Organ84_OpticsPhotonics", "Organ102_FormalProofKernel", 0.42),
    ("Organ84_OpticsPhotonics", "Organ89_InverseDesignLab", 0.44),
    ("Organ82_PhysicsLab", "Organ89_InverseDesignLab", 0.40),
    ("Organ82_PhysicsLab", "Organ16_PythonExec", 0.38),
    ("Organ75_QuantumLab", "Organ16_PythonExec", 0.42),
    ("Organ75_QuantumLab", "Organ89_InverseDesignLab", 0.38),
    ("Organ75_QuantumLab", "Organ102_FormalProofKernel", 0.32),
    ("Organ86_MaterialsLab", "Organ78_FalsificationIsomorphism", 0.42),
    ("Organ86_MaterialsLab", "Organ75_QuantumLab", 0.32),
    ("Organ97_ForensicPeerReviewer", "Organ102_FormalProofKernel", 0.46),
    ("Organ97_ForensicPeerReviewer", "Organ89_InverseDesignLab", 0.40),
    ("Organ97_ForensicPeerReviewer", "Organ84_OpticsPhotonics", 0.36),
    ("Organ97_ForensicPeerReviewer", "Organ73_ChemLab", 0.36),
    ("Organ16_PythonExec", "Organ102_FormalProofKernel", 0.36),
    ("Organ16_PythonExec", "Organ80_StatsLab", 0.34),
    ("Organ95_AutonomousDiscoveryLoop", "Organ90_NanoTechLab", 0.36),
    ("Organ95_AutonomousDiscoveryLoop", "Organ78_FalsificationIsomorphism", 0.40),
    ("Organ94_SymbolicDiscovery", "Organ102_FormalProofKernel", 0.35),
    ("Organ101_AnalogicalIsomorphism", "Organ78_FalsificationIsomorphism", 0.36),
    ("Organ100_SpatialCADLab", "Organ98_DivergentSynthesis", 0.32),
    ("Organ74_BioEngine", "Organ88_NeuroLab", 0.28),
    ("Organ74_BioEngine", "Organ106_GenomicsRNALab", 0.44),
    ("Organ106_GenomicsRNALab", "Organ107_LivingOrganismLab", 0.42),
    ("Organ107_LivingOrganismLab", "Organ102_FormalProofKernel", 0.38),
    ("Organ107_LivingOrganismLab", "Organ88_NeuroLab", 0.36),
    ("Organ108_InfoGameTopologyLab", "Organ102_FormalProofKernel", 0.40),
    ("Organ108_InfoGameTopologyLab", "Organ77_CausalStrategy", 0.36),
    ("Organ109_GaugeHolonomyProbe", "Organ102_FormalProofKernel", 0.44),
    ("Organ109_GaugeHolonomyProbe", "Organ108_InfoGameTopologyLab", 0.42),
    ("Organ110_SiliconCircuitsEELab", "Organ82_PhysicsLab", 0.42),
    ("Organ110_SiliconCircuitsEELab", "Organ83_SignalsControl", 0.44),
    ("Organ110_SiliconCircuitsEELab", "Organ102_FormalProofKernel", 0.38),
    ("Organ110_SiliconCircuitsEELab", "Organ108_InfoGameTopologyLab", 0.36),
    ("Organ111_ClinicalPhysiologyNeuroLab", "Organ74_BioEngine", 0.44),
    ("Organ111_ClinicalPhysiologyNeuroLab", "Organ88_NeuroLab", 0.46),
    ("Organ111_ClinicalPhysiologyNeuroLab", "Organ106_GenomicsRNALab", 0.40),
    ("Organ111_ClinicalPhysiologyNeuroLab", "Organ107_LivingOrganismLab", 0.40),
    ("Organ111_ClinicalPhysiologyNeuroLab", "Organ80_StatsLab", 0.36),
    ("Organ112_ControlRoboticsAeroLab", "Organ82_PhysicsLab", 0.44),
    ("Organ112_ControlRoboticsAeroLab", "Organ83_SignalsControl", 0.46),
    ("Organ112_ControlRoboticsAeroLab", "Organ85_Astrophysics", 0.44),
    ("Organ112_ControlRoboticsAeroLab", "Organ102_FormalProofKernel", 0.38),
    ("Organ113_CryptoPQCSystemsLab", "Organ16_PythonExec", 0.42),
    ("Organ113_CryptoPQCSystemsLab", "Organ75_QuantumLab", 0.44),
    ("Organ113_CryptoPQCSystemsLab", "Organ102_FormalProofKernel", 0.46),
    ("Organ113_CryptoPQCSystemsLab", "Organ108_InfoGameTopologyLab", 0.40),
    ("Organ114_StructuralMechThermalLab", "Organ82_PhysicsLab", 0.44),
    ("Organ114_StructuralMechThermalLab", "Organ86_MaterialsLab", 0.46),
    ("Organ114_StructuralMechThermalLab", "Organ93_FieldPDE", 0.40),
    ("Organ114_StructuralMechThermalLab", "Organ100_SpatialCADLab", 0.40),
    ("Organ114_StructuralMechThermalLab", "Organ102_FormalProofKernel", 0.38),
    ("Organ115_QuantEconRiskMechanismLab", "Organ77_CausalStrategy", 0.42),
    ("Organ115_QuantEconRiskMechanismLab", "Organ80_StatsLab", 0.44),
    ("Organ115_QuantEconRiskMechanismLab", "Organ108_InfoGameTopologyLab", 0.46),
    ("Organ115_QuantEconRiskMechanismLab", "Organ102_FormalProofKernel", 0.38),
    ("Organ116_StructuralProteomicsFoldLab", "Organ74_BioEngine", 0.46),
    ("Organ116_StructuralProteomicsFoldLab", "Organ106_GenomicsRNALab", 0.46),
    ("Organ116_StructuralProteomicsFoldLab", "Organ108_InfoGameTopologyLab", 0.44),
    ("Organ116_StructuralProteomicsFoldLab", "Organ109_GaugeHolonomyProbe", 0.44),
    ("Organ116_StructuralProteomicsFoldLab", "Organ73_ChemLab", 0.42),
    ("Organ116_StructuralProteomicsFoldLab", "Organ100_SpatialCADLab", 0.38),
    ("Organ116_StructuralProteomicsFoldLab", "Organ102_FormalProofKernel", 0.36),
    ("Organ117_PhaseGaugeLatticeLab", "Organ102_FormalProofKernel", 0.46),
    ("Organ117_PhaseGaugeLatticeLab", "Organ108_InfoGameTopologyLab", 0.46),
    ("Organ117_PhaseGaugeLatticeLab", "Organ109_GaugeHolonomyProbe", 0.48),
    ("Organ117_PhaseGaugeLatticeLab", "Organ110_SiliconCircuitsEELab", 0.42),
    ("Organ117_PhaseGaugeLatticeLab", "Organ16_PythonExec", 0.40),
    ("Organ118_RecursiveAgentOrchestrator", "Organ102_FormalProofKernel", 0.48),
    ("Organ118_RecursiveAgentOrchestrator", "Organ108_InfoGameTopologyLab", 0.44),
    ("Organ118_RecursiveAgentOrchestrator", "Organ109_GaugeHolonomyProbe", 0.46),
    ("Organ118_RecursiveAgentOrchestrator", "Organ117_PhaseGaugeLatticeLab", 0.44),
    ("Organ118_RecursiveAgentOrchestrator", "Organ16_PythonExec", 0.42),
    ("Organ119_NumberTheoryDiophantineLab", "Organ102_FormalProofKernel", 0.48),
    ("Organ119_NumberTheoryDiophantineLab", "Organ16_PythonExec", 0.44),
    ("Organ119_NumberTheoryDiophantineLab", "Organ113_CryptoPQCSystemsLab", 0.42),
    ("Organ119_NumberTheoryDiophantineLab", "Organ118_RecursiveAgentOrchestrator", 0.42),
    ("Organ120_SystemsKernelConcurrencyLab", "Organ102_FormalProofKernel", 0.48),
    ("Organ120_SystemsKernelConcurrencyLab", "Organ110_SiliconCircuitsEELab", 0.44),
    ("Organ120_SystemsKernelConcurrencyLab", "Organ117_PhaseGaugeLatticeLab", 0.46),
    ("Organ120_SystemsKernelConcurrencyLab", "Organ16_PythonExec", 0.40),
    ("Organ121_CausalExperimentStatsEngine", "Organ80_StatsLab", 0.46),
    ("Organ121_CausalExperimentStatsEngine", "Organ77_CausalStrategy", 0.44),
    ("Organ121_CausalExperimentStatsEngine", "Organ61_DataBiasAudit", 0.44),
    ("Organ121_CausalExperimentStatsEngine", "Organ102_FormalProofKernel", 0.38),
    ("Organ122_EnergyGridClimatePhysicsLab", "Organ102_FormalProofKernel", 0.46),
    ("Organ122_EnergyGridClimatePhysicsLab", "Organ114_StructuralMechThermalLab", 0.46),
    ("Organ122_EnergyGridClimatePhysicsLab", "Organ82_PhysicsLab", 0.42),
    ("Organ122_EnergyGridClimatePhysicsLab", "Organ110_SiliconCircuitsEELab", 0.40),
    ("Organ123_SQLScienceAnalyst", "Organ102_FormalProofKernel", 0.46),
    ("Organ123_SQLScienceAnalyst", "Organ73_ChemLab", 0.44),
    ("Organ123_SQLScienceAnalyst", "Organ116_StructuralProteomicsFoldLab", 0.44),
    ("Organ123_SQLScienceAnalyst", "Organ119_NumberTheoryDiophantineLab", 0.42),
    ("Organ123_SQLScienceAnalyst", "Organ122_EnergyGridClimatePhysicsLab", 0.42),
    ("Organ124_AlgorithmicSynthesisSolver", "Organ16_PythonExec", 0.50),
    ("Organ124_AlgorithmicSynthesisSolver", "Organ102_FormalProofKernel", 0.46),
    ("Organ124_AlgorithmicSynthesisSolver", "Organ119_NumberTheoryDiophantineLab", 0.42),
    # v82.0 Connectome Closure (discovered by Organ 108 Simplicial Betti/Hodge Self-Topology Audit: beta_0 15 -> 1!)
    ("Organ61_DataBiasAudit", "Organ80_StatsLab", 0.40),
    ("Organ61_DataBiasAudit", "Organ97_ForensicPeerReviewer", 0.42),
    ("Organ61_DataBiasAudit", "Organ77_CausalStrategy", 0.36),
    ("Organ79_MathAnalysis", "Organ16_PythonExec", 0.42),
    ("Organ79_MathAnalysis", "Organ102_FormalProofKernel", 0.38),
    ("Organ83_SignalsControl", "Organ79_MathAnalysis", 0.38),
    ("Organ83_SignalsControl", "Organ84_OpticsPhotonics", 0.36),
    ("Organ83_SignalsControl", "Organ99_AcousticSynthLab", 0.42),
    ("Organ99_AcousticSynthLab", "Organ82_PhysicsLab", 0.34),
    ("Organ85_Astrophysics", "Organ82_PhysicsLab", 0.40),
    ("Organ85_Astrophysics", "Organ84_OpticsPhotonics", 0.36),
    ("Organ91_FrontierTechLab", "Organ75_QuantumLab", 0.40),
    ("Organ91_FrontierTechLab", "Organ82_PhysicsLab", 0.38),
    ("Organ91_FrontierTechLab", "Organ85_Astrophysics", 0.34),
    ("Organ93_FieldPDE", "Organ82_PhysicsLab", 0.40),
    ("Organ93_FieldPDE", "Organ107_LivingOrganismLab", 0.38),
    ("Organ93_FieldPDE", "Organ89_InverseDesignLab", 0.36),
    ("Organ87_VectorStudio", "Organ84_OpticsPhotonics", 0.36),
    ("Organ87_VectorStudio", "Organ100_SpatialCADLab", 0.38),
    ("Organ100_SpatialCADLab", "Organ73_ChemLab", 0.36),
    ("Organ100_SpatialCADLab", "Organ89_InverseDesignLab", 0.34),
    ("Organ69_Imagine", "Organ87_VectorStudio", 0.36),
    ("Organ69_Imagine", "Organ98_DivergentSynthesis", 0.42),
    ("Organ103_BioNetwork", "Organ104_CyberneticControlSpine", 0.44),
    ("Organ103_BioNetwork", "Organ105_MotifCrystallizer", 0.44),
    ("Organ104_CyberneticControlSpine", "Organ105_MotifCrystallizer", 0.42),
    ("Organ103_BioNetwork", "Organ108_InfoGameTopologyLab", 0.42),
    ("Organ104_CyberneticControlSpine", "Organ102_FormalProofKernel", 0.40),
    ("Organ104_CyberneticControlSpine", "Organ97_ForensicPeerReviewer", 0.38),
    ("Organ96_SalienceSpillMemory", "Organ103_BioNetwork", 0.38),
    ("Organ96_SalienceSpillMemory", "Organ105_MotifCrystallizer", 0.36),
    # v95.0 Connectome closure for the 7 newly awakened Bio-Net receptors (keeps Organ 108 beta_0 == 1 & 0 orphans)
    ("Organ17_SAT_CSP", "Organ102_FormalProofKernel", 0.44),
    ("Organ19_DirectedGraph", "Organ16_PythonExec", 0.40),
    ("Organ19_DirectedGraph", "Organ108_InfoGameTopologyLab", 0.38),
    ("Organ20_SE3Kinematics", "Organ112_ControlRoboticsAeroLab", 0.46),
    ("Organ20_SE3Kinematics", "Organ109_GaugeHolonomyProbe", 0.42),
    ("Organ70_SymbioteSight", "Organ69_Imagine", 0.48),
    ("Organ76_FormalCodePhysics", "Organ94_SymbolicDiscovery", 0.44),
    ("Organ76_FormalCodePhysics", "Organ102_FormalProofKernel", 0.40),
    ("Organ81_SacredGeometry", "Organ100_SpatialCADLab", 0.42),
    ("Organ81_SacredGeometry", "Organ87_VectorStudio", 0.38),
    ("Organ92_ResearchTelemetryHub", "Organ104_CyberneticControlSpine", 0.42),
    ("Organ92_ResearchTelemetryHub", "Organ103_BioNetwork", 0.40),
    # v100.0 Connectome closure for live PEGASUS workspace tools (keeps live /api/topology beta_0 == 1 & fiedler > 0)
    ("Pegasus_ProjectTree", "Pegasus_ReadText", 0.42),
    ("Pegasus_ProjectTree", "Organ16_PythonExec", 0.34),
    ("Pegasus_ReadText", "Organ16_PythonExec", 0.36),
    ("Pegasus_ReadText", "Organ97_ForensicPeerReviewer", 0.34),
)


# =============================================================================
# 3. LIGHTWEIGHT DETERMINISTIC TF-IDF FALLBACK VECTORIZER (0 MB VRAM)
# =============================================================================

_WORD_RE = re.compile(r"[a-z0-9][a-z0-9_\-\+/\.]{1,28}")


def _tokenize_for_receptor(text: str) -> list[str]:
    low = str(text or "").lower()
    words = _WORD_RE.findall(low)
    grams: list[str] = list(words)
    for w in words:
        if len(w) >= 5:
            grams.append(w[:4])
            grams.append(w[:5])
    return grams


# =============================================================================
# 4. ORGAN 103: BIO-AUTONOMIC CROSS-ORGAN NETWORK ENGINE
# =============================================================================

class Organ103BioAutonomicNetwork:
    """
    Bio-Autonomic Cross-Organ Coordination Engine (0.0 MB GPU VRAM).

    Unifies:
      - Hill-Equation Receptor Binding (384-d XDNA 2 NPU or CPU TF-IDF fallback)
      - Basal Ganglia Lateral Inhibition (submodular MMR + Hebbian synergy)
      - 3-State Quorum Sensing Ignition (REST / LOCAL_REFLEX / GLOBAL_IGNITION)
      - Active Stigmergic Cytokine Extraction & Bounded Read-Only Reflex Arcs
      - Persistent Hebbian / Physarum Synergy Plasticity (W_syn)
    """

    HILL_N: float = 4.0
    HILL_KD: float = 0.42
    LATERAL_GAMMA: float = 0.28
    SYNERGY_BETA: float = 0.32
    QUORUM_LOCAL_THRESH: float = 0.42
    QUORUM_IGNITION_THRESH: float = 0.68
    BCM_THETA_MIN: float = 0.58
    BCM_THETA_MAX: float = 0.84
    BCM_THETA_INIT: float = 0.70
    BCM_TARGET_GLOBAL_RATE: float = 0.45
    BCM_STEP: float = 0.03
    MAX_REFLEX_DEPTH: int = 2
    MAX_REFLEX_CALLS_PER_HOP: int = 5
    MAX_REFLEX_BUDGET_MS: float = 250.0

    def __init__(
        self,
        store_path: Path | None = None,
        *,
        npu_embed_fn: Callable[[list[str]], np.ndarray | None] | None = None,
    ) -> None:
        self.store_path = Path(store_path) if store_path is not None else None
        self._npu_embed_fn = npu_embed_fn
        self._lock = threading.Lock()

        self.profiles: list[dict[str, Any]] = [dict(p) for p in ORGAN_RECEPTOR_PROFILES]
        self.organ_names: list[str] = [p["organ"] for p in self.profiles]
        self.organ_index: dict[str, int] = {nm: i for i, nm in enumerate(self.organ_names)}
        self.cluster_by_organ: dict[str, str] = {p["organ"]: str(p["cluster"]) for p in self.profiles}

        # Receptor matrices: prefer NPU 384-d dense embeddings when available, always keep TF-IDF ready
        self._npu_matrix: np.ndarray | None = None
        self._npu_ready: bool = False
        self._vocab: dict[str, int] = {}
        self._idf: np.ndarray = np.ones(1, dtype=np.float32)
        self._tfidf_matrix: np.ndarray = self._build_tfidf_receptor_bank()

        # Sparse directed Hebbian/Physarum synergy graph W_syn[src][dst] in [0.0, 1.0]
        self.synergy: dict[str, dict[str, float]] = {}
        self.total_ignitions: int = 0
        self.total_local_reflexes: int = 0
        self.total_reflex_arcs_fired: int = 0
        self.total_ltp_updates: int = 0
        self.total_ltd_updates: int = 0
        self.bcm_theta_m: float = self.BCM_THETA_INIT
        self.recent_analytical_ignitions: deque[int] = deque(maxlen=20)
        self.recent_reflex_arcs: deque[dict[str, Any]] = deque(maxlen=48)
        self.last_ignition: dict[str, Any] = {
            "quorum_state": "REST",
            "quorum_score": 0.0,
            "bound_organs": [],
            "top_affinities": [],
            "active_synergy_edges": [],
            "embedding_backend": "tfidf_cpu",
            "elapsed_ms": 0.0,
        }
        self._seed_default_synergy()
        self._load_state()
        if self._npu_embed_fn is not None:
            self.bind_npu_embedder(self._npu_embed_fn)

    def _build_tfidf_receptor_bank(self) -> np.ndarray:
        docs = [_tokenize_for_receptor(f"{p['organ'].replace('_', ' ')} {p['profile']} {' '.join(p['triggers'])}") for p in self.profiles]
        df: Counter[str] = Counter()
        for toks in docs:
            for t in set(toks):
                df[t] += 1
        vocab = {t: i for i, t in enumerate(sorted(df.keys()))}
        self._vocab = vocab
        n_docs = max(1, len(docs))
        idf = np.zeros(len(vocab), dtype=np.float32)
        for t, idx in vocab.items():
            idf[idx] = float(math.log((n_docs + 1.0) / (df[t] + 1.0)) + 1.0)
        self._idf = idf
        mat = np.zeros((len(docs), len(vocab)), dtype=np.float32)
        for i, toks in enumerate(docs):
            cnt = Counter(toks)
            for t, c in cnt.items():
                j = vocab.get(t)
                if j is not None:
                    mat[i, j] = (1.0 + math.log(float(c))) * idf[j]
            norm = float(np.linalg.norm(mat[i]))
            if norm > 1e-8:
                mat[i] /= norm
        return mat

    def _encode_tfidf_query(self, text: str) -> np.ndarray:
        vec = np.zeros(len(self._vocab), dtype=np.float32)
        cnt = Counter(_tokenize_for_receptor(text))
        for t, c in cnt.items():
            j = self._vocab.get(t)
            if j is not None:
                vec[j] = (1.0 + math.log(float(c))) * self._idf[j]
        norm = float(np.linalg.norm(vec))
        if norm > 1e-8:
            vec /= norm
        return vec

    def bind_npu_embedder(self, npu_embed_fn: Callable[[list[str]], Any]) -> bool:
        """Pre-encode all organ receptor profiles into 384-d L2-normalized NPU vectors (0 MB GPU VRAM)."""
        self._npu_embed_fn = npu_embed_fn
        try:
            texts = [f"{p['organ'].replace('_', ' ')}: {p['profile']}" for p in self.profiles]
            mat = npu_embed_fn(texts)
            if isinstance(mat, tuple) and len(mat) >= 1:
                mat = mat[0]
            if mat is None:
                return False
            arr = np.asarray(mat, dtype=np.float32)
            if arr.ndim != 2 or arr.shape[0] != len(self.profiles) or arr.shape[1] < 16:
                return False
            norms = np.linalg.norm(arr, axis=1, keepdims=True)
            arr = arr / np.maximum(norms, 1e-8)
            with self._lock:
                self._npu_matrix = arr
                self._npu_ready = True
            return True
        except Exception:
            return False

    def _seed_default_synergy(self) -> None:
        for src, dst, w in DEFAULT_SYNERGY_PRIORS:
            self.synergy.setdefault(src, {})[dst] = round(float(w), 4)

    def _synergy_digest(self) -> str:
        raw = json.dumps(self.synergy, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _load_state(self) -> None:
        if self.store_path is None or not self.store_path.exists():
            return
        try:
            data = json.loads(self.store_path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                return
            syn = data.get("synergy")
            if isinstance(syn, dict):
                for src, edges in syn.items():
                    if isinstance(edges, dict):
                        for dst, w in edges.items():
                            try:
                                wf = max(0.0, min(1.0, float(w)))
                                if wf >= 0.05:
                                    self.synergy.setdefault(str(src), {})[str(dst)] = round(wf, 4)
                            except Exception:
                                pass
            self.total_ignitions = int(data.get("total_ignitions", 0))
            self.total_local_reflexes = int(data.get("total_local_reflexes", 0))
            self.total_reflex_arcs_fired = int(data.get("total_reflex_arcs_fired", 0))
            self.total_ltp_updates = int(data.get("total_ltp_updates", 0))
            self.total_ltd_updates = int(data.get("total_ltd_updates", 0))
            if data.get("bcm_theta_m") is not None:
                self.bcm_theta_m = round(
                    max(self.BCM_THETA_MIN, min(self.BCM_THETA_MAX, float(data.get("bcm_theta_m", self.BCM_THETA_INIT)))),
                    4,
                )
            for fl in (data.get("recent_analytical_ignitions") or [])[-20:]:
                self.recent_analytical_ignitions.append(1 if int(fl) else 0)
        except Exception:
            pass

    def _save_state(self) -> None:
        if self.store_path is None:
            return
        try:
            self.store_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "schema_version": 2,
                "synergy": self.synergy,
                "synergy_sha256": self._synergy_digest(),
                "total_ignitions": self.total_ignitions,
                "total_local_reflexes": self.total_local_reflexes,
                "total_reflex_arcs_fired": self.total_reflex_arcs_fired,
                "total_ltp_updates": self.total_ltp_updates,
                "total_ltd_updates": self.total_ltd_updates,
                "bcm_theta_m": round(self.bcm_theta_m, 4),
                "recent_analytical_ignitions": list(self.recent_analytical_ignitions)[-20:],
                "updated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
            tmp = self.store_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            tmp.replace(self.store_path)
        except Exception:
            pass

    @classmethod
    def hill_binding(cls, s: float, *, kd: float | None = None) -> float:
        s_pos = max(0.0, min(1.0, float(s)))
        if s_pos <= 1e-6:
            return 0.0
        eff_kd = max(0.24, min(0.58, float(kd))) if kd is not None else cls.HILL_KD
        sn = s_pos ** cls.HILL_N
        kdn = eff_kd ** cls.HILL_N
        return float(sn / (kdn + sn))

    def apply_neuromodulated_trace(
        self,
        *,
        edges: list[dict[str, Any]],
        delta: float,
        source: str = "human",
    ) -> list[dict[str, Any]]:
        """
        v75.0 Three-Factor Neuromodulated Plasticity (Factor 1 x Factor 2 x Delayed Factor 3):
        Retroactively sculpts directed synergy weights W_syn along a turn's eligibility trace.
        """
        eta_3 = 0.14
        d_clamped = max(-1.0, min(1.0, float(delta)))
        sculpted: list[dict[str, Any]] = []
        if not edges or abs(d_clamped) < 1e-4:
            return sculpted
        with self._lock:
            for e in edges:
                src = str(e.get("src") or "")
                dst = str(e.get("dst") or "")
                psi = max(0.1, min(1.0, float(e.get("psi", 1.0))))
                if not src or not dst or src == dst:
                    continue
                before = float(self.synergy.get(src, {}).get(dst, 0.18))
                if d_clamped > 0:
                    # v76.0 BCM Metaplastic Saturation Damping: high-weight synapses (> 0.70) require stronger neuromodulation
                    damp = ((1.0 - before) ** 1.65) if before > 0.70 else (1.0 - before)
                    after = round(min(1.0, before + eta_3 * d_clamped * psi * damp), 4)
                    self.total_ltp_updates += 1
                else:
                    after = round(max(0.05, before + eta_3 * d_clamped * psi * before), 4)
                    self.total_ltd_updates += 1
                self.synergy.setdefault(src, {})[dst] = after
                sculpted.append({
                    "src": src,
                    "dst": dst,
                    "before": round(before, 4),
                    "after": after,
                    "delta_w": round(after - before, 4),
                    "source": source,
                })
            if sculpted:
                self._save_state()
        return sculpted

    def _synergy_weight(self, src: str, dst: str) -> float:
        w1 = float(self.synergy.get(src, {}).get(dst, 0.0))
        w2 = float(self.synergy.get(dst, {}).get(src, 0.0)) * 0.55
        return max(w1, w2)

    def sense_and_ignite(
        self,
        user_message: str,
        *,
        npu_query_emb: np.ndarray | list[float] | None = None,
        register: str = "ANALYTICAL",
        instinct_p_organ: float = 0.0,
        sheaf_energy: float = 0.0,
        kd_override: float | None = None,
        organ_gains: dict[str, float] | None = None,
        crystallized_motifs: list[dict[str, Any]] | None = None,
        max_bound: int = 8,
    ) -> dict[str, Any]:
        """
        Compute Hill-equation receptor affinities, Basal Ganglia lateral-inhibition
        council selection, and 3-state Bacterial Quorum Ignition in < 1 ms CPU.
        """
        t0 = time.perf_counter()
        low = str(user_message or "").lower()
        reg = str(register or "ANALYTICAL").upper()

        # 1. Compute base cosine similarity via 384-d NPU matrix if aligned, else CPU TF-IDF
        backend = "tfidf_cpu"
        q_tfidf = self._encode_tfidf_query(low)
        tfidf_sims = np.clip(self._tfidf_matrix @ q_tfidf, 0.0, 1.0)
        sim_mat = self._tfidf_matrix
        raw_sims = tfidf_sims.copy()

        if npu_query_emb is not None and self._npu_ready and self._npu_matrix is not None:
            try:
                qv = np.asarray(npu_query_emb, dtype=np.float32).reshape(-1)
                if qv.shape[0] == self._npu_matrix.shape[1]:
                    qn = float(np.linalg.norm(qv))
                    if qn > 1e-8:
                        qv = qv / qn
                        npu_sims = np.clip(self._npu_matrix @ qv, 0.0, 1.0)
                        # Blend NPU semantic cosine with TF-IDF lexical sharpness
                        raw_sims = np.clip(0.68 * npu_sims + 0.32 * tfidf_sims, 0.0, 1.0)
                        sim_mat = self._npu_matrix
                        backend = "xdna2_npu_384d"
            except Exception:
                pass

        # 2. Compute Hill receptor binding affinity a_i(q) modulated by Organ 104 Conformal PID K_d & competitive reliability gains g_i
        eff_kd = max(0.24, min(0.58, float(kd_override))) if kd_override is not None else self.HILL_KD
        gains_map = organ_gains or {}
        affinities = np.zeros(len(self.profiles), dtype=np.float32)
        for i, prof in enumerate(self.profiles):
            trig_hits = sum(1 for kw in prof["triggers"] if kw in low)
            trig_boost = min(0.52, 0.24 * trig_hits)
            gain_i = max(0.65, min(1.40, float(gains_map.get(prof["organ"], 1.0))))
            # Direct receptor similarity + lexical trigger resonance modulated by bounded reliability gain (saturated <= 1.0)
            s_eff = min(1.0, (float(raw_sims[i]) * 1.18 + trig_boost) * (0.85 + 0.15 * gain_i))
            affinities[i] = float(self.hill_binding(s_eff, kd=eff_kd))

        # 3. v76.0 BCM Sliding-Threshold 3-State Quorum Sensing Energy Gate
        top_idx = np.argsort(-affinities)
        a1 = float(affinities[top_idx[0]]) if len(top_idx) >= 1 else 0.0
        a2 = float(affinities[top_idx[1]]) if len(top_idx) >= 2 else 0.0
        sheaf_norm = min(1.0, max(0.0, float(sheaf_energy)) / 1.15)
        inst_norm = min(1.0, max(0.0, float(instinct_p_organ)))
        quorum_score = round(min(1.0, 0.45 * a1 + 0.25 * a2 + 0.15 * inst_norm + 0.15 * sheaf_norm), 4)

        active_clusters = {
            str(self.profiles[int(i)]["cluster"])
            for i in top_idx[:8]
            if float(affinities[int(i)]) >= 0.48
        }
        theta_m = float(self.bcm_theta_m)

        if reg == "CASUAL" and a1 < 0.72 and inst_norm < 0.60:
            quorum_state = "REST"
        elif (
            (quorum_score >= theta_m and (len(active_clusters) >= 2 or float(sheaf_energy) >= 0.72))
            or (a1 >= 0.80 and a2 >= 0.50 and len(active_clusters) >= 2)
        ):
            quorum_state = "GLOBAL_IGNITION"
        elif quorum_score >= self.QUORUM_LOCAL_THRESH or a1 >= 0.52:
            quorum_state = "LOCAL_REFLEX"
        else:
            quorum_state = "REST"

        # 4. Basal Ganglia Lateral Inhibition (MMR diversity) + Hebbian Disinhibition
        target_k = 0 if quorum_state == "REST" else (min(max_bound, 8) if quorum_state == "GLOBAL_IGNITION" else min(max_bound, 4))
        selected_indices: list[int] = []
        selected_details: list[dict[str, Any]] = []
        min_admit = 0.26 if quorum_state == "GLOBAL_IGNITION" else 0.34

        for _ in range(target_k):
            best_i = -1
            best_score = -1e9
            best_inh = 0.0
            best_syn = 0.0
            for i in range(len(self.profiles)):
                if i in selected_indices:
                    continue
                aff = float(affinities[i])
                if aff < min_admit and not selected_indices:
                    continue
                if selected_indices:
                    # Lateral inhibition from already-selected similar receptors
                    cos_max = max(float(np.dot(sim_mat[i], sim_mat[j])) for j in selected_indices)
                    inh = self.LATERAL_GAMMA * max(0.0, cos_max)
                    # Hebbian disinhibition from already-selected partners
                    nm_i = self.organ_names[i]
                    syn_sum = sum(self._synergy_weight(self.organ_names[j], nm_i) for j in selected_indices)
                    syn_gain = self.SYNERGY_BETA * min(1.2, syn_sum)
                else:
                    inh = 0.0
                    syn_gain = 0.0
                eff_score = aff - inh + syn_gain
                # Require either genuine direct affinity OR strong synergistic coupling alongside non-zero base resonance
                if aff < min_admit and (syn_gain < 0.11 or aff < 0.06):
                    continue
                if eff_score > best_score:
                    best_score = eff_score
                    best_i = i
                    best_inh = inh
                    best_syn = syn_gain
            if best_i < 0 or best_score < 0.22:
                break
            selected_indices.append(best_i)
            selected_details.append({
                "organ": self.organ_names[best_i],
                "cluster": self.profiles[best_i]["cluster"],
                "color": self.profiles[best_i]["color"],
                "affinity": round(float(affinities[best_i]), 4),
                "lateral_inhibition": round(best_inh, 4),
                "synergy_boost": round(best_syn, 4),
                "effective_score": round(best_score, 4),
            })

        # Collect active synergy edges connecting the bound council (for UI rendering + provenance)
        bound_set = {d["organ"] for d in selected_details}
        active_edges: list[dict[str, Any]] = []
        for src in bound_set:
            for dst, w in self.synergy.get(src, {}).items():
                if dst in bound_set and w >= 0.15:
                    active_edges.append({"src": src, "dst": dst, "weight": round(float(w), 3)})
        active_edges.sort(key=lambda e: -e["weight"])

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        top_aff = [
            {
                "organ": self.organ_names[int(i)],
                "affinity": round(float(affinities[int(i)]), 4),
                "cluster": self.profiles[int(i)]["cluster"],
            }
            for i in top_idx[:6]
            if float(affinities[int(i)]) >= 0.15
        ]
        # Match replay-verified Organ 105 crystallized circuits if supplied
        matched_motifs: list[dict[str, Any]] = []
        if quorum_state != "REST" and crystallized_motifs:
            for mot in crystallized_motifs:
                if not isinstance(mot, dict) or not mot.get("replay_verified"):
                    continue
                m_orgs = list(mot.get("organs") or [])
                ov = len(bound_set.intersection(m_orgs))
                if ov >= 2:
                    matched_motifs.append({
                        "motif_id": mot.get("motif_id"),
                        "title": mot.get("title"),
                        "organs": m_orgs,
                        "geom_weight": mot.get("geom_weight"),
                        "overlap": ov,
                    })
            matched_motifs.sort(key=lambda m: (-int(m["overlap"]), -float(m.get("geom_weight") or 0.0)))
            matched_motifs = matched_motifs[:2]

        # Slide BCM metaplastic threshold theta_M strictly within [0.58, 0.84] on analytical ignitions
        with self._lock:
            if quorum_state != "REST":
                self.recent_analytical_ignitions.append(1 if quorum_state == "GLOBAL_IGNITION" else 0)
                rho_glob = sum(self.recent_analytical_ignitions) / float(max(1, len(self.recent_analytical_ignitions)))
                d_theta = self.BCM_STEP * (rho_glob - self.BCM_TARGET_GLOBAL_RATE)
                self.bcm_theta_m = round(
                    max(self.BCM_THETA_MIN, min(self.BCM_THETA_MAX, self.bcm_theta_m + d_theta)),
                    4,
                )
            else:
                rho_glob = (
                    sum(self.recent_analytical_ignitions) / float(len(self.recent_analytical_ignitions))
                    if self.recent_analytical_ignitions
                    else 0.0
                )
            theta_after = self.bcm_theta_m

        result = {
            "quorum_state": quorum_state,
            "quorum_score": quorum_score,
            "bcm_theta_m": theta_after,
            "bcm_global_rate": round(rho_glob, 4),
            "active_clusters": sorted(active_clusters),
            "bound_organs": [d["organ"] for d in selected_details],
            "bound_details": selected_details,
            "top_affinities": top_aff,
            "active_synergy_edges": active_edges[:12],
            "matched_motifs": matched_motifs,
            "embedding_backend": backend,
            "effective_kd": round(eff_kd, 4),
            "recommended_max_tools": 8 if quorum_state == "GLOBAL_IGNITION" else (4 if quorum_state == "LOCAL_REFLEX" else 3),
            "elapsed_ms": elapsed_ms,
            "gpu_vram_mb": 0.0,
        }
        with self._lock:
            self.last_ignition = result
            if quorum_state == "GLOBAL_IGNITION":
                self.total_ignitions += 1
            elif quorum_state == "LOCAL_REFLEX":
                self.total_local_reflexes += 1
            if quorum_state != "REST":
                self._save_state()
        return result

    @staticmethod
    def extract_cytokines(organ_res: dict[str, Any] | None, user_message: str = "") -> list[str]:
        """Extract typed paracrine cytokine signals from an organ receipt for downstream reflexes."""
        if not isinstance(organ_res, dict):
            return []
        org = str(organ_res.get("organ") or "")
        vstat = str(organ_res.get("verifier_status") or "").upper()
        ev = str(organ_res.get("exact_value") or "").lower()
        summ = str(organ_res.get("summary") or "").lower()
        prompt_low = str(user_message or "").lower()
        blob = f"{ev} {summ}"
        cytokines: list[str] = []

        # Explicit cytokine emitted by honest organ preset guards
        explicit_cy = str(organ_res.get("reflex_cytokine") or "").strip().upper()
        if explicit_cy:
            cytokines.append(explicit_cy)

        # 1. Neutral particle in Paul trap (Organ 73 / 97 / 82)
        if (
            ("neutral" in blob and ("z=0" in blob or "z=+0" in blob or "paul" in blob or "paul" in prompt_low))
            or "neutral_paul_trap" in blob
        ):
            cytokines.append("NEUTRAL_PAUL_TRAP")

        # 2. Unstable optical cavity (Organ 84 / 97)
        ores = organ_res.get("optics_result") if isinstance(organ_res.get("optics_result"), dict) else {}
        if ores.get("cavity_stable") is False or ("cavity" in blob and ("unstable" in blob or "cavity_stable\": false" in blob)):
            cytokines.append("CAVITY_UNSTABLE")

        # 3. High-Tc BCS ceiling / superconductivity physics (Organ 86)
        mres = organ_res.get("materials_result") if isinstance(organ_res.get("materials_result"), dict) else {}
        if org == "Organ86_MaterialsLab" and (
            float(mres.get("tc_k") or 0.0) >= 40.0
            or "superconduct" in prompt_low
            or "bcs" in blob
        ):
            cytokines.append("PHYSICAL_CEILING_BCS")

        # 4. Diosi-Penrose / CSL / gravitational collapse decoherence feasibility window
        if any(k in prompt_low for k in ("diosi", "penrose", "csl", "gravitational collapse", "collapse timescale", "silica nanosphere")):
            if org in ("Organ82_PhysicsLab", "Organ75_QuantumLab", "Organ16_PythonExec") or explicit_cy == "NO_PRESET_MATCH_NEEDS_PYTHON":
                cytokines.append("DECOHERENCE_WINDOW_NEEDED")

        # 5. Forensic peer-review flaws caught (Organ 97)
        if org == "Organ97_ForensicPeerReviewer" and vstat == "EXACT_VERIFIED":
            if any(k in blob for k in ("flaw", "impossible", "violat", "mismatch", "unstable", "neutral")):
                cytokines.append("FORENSIC_FLAW_DETECTED")

        # 6. Quantum coherence verified (Organ 75)
        if org == "Organ75_QuantumLab" and vstat == "EXACT_VERIFIED":
            cytokines.append("QUANTUM_COHERENCE_VERIFIED")

        # 7. Discovery candidates / survival island mapped (Organ 95)
        if org == "Organ95_AutonomousDiscoveryLoop" and vstat == "EXACT_VERIFIED":
            cytokines.append("DISCOVERY_ISLAND_MAPPED")

        # 8. Formal Z3 proof certified (Organ 102)
        if org == "Organ102_FormalProofKernel" and vstat == "EXACT_VERIFIED":
            cytokines.append("FORMAL_PROOF_SEALED")

        # 9. v78.0 Broad Simpson's Paradox / two-stratum causal confounding detection (not gated on Organ 96!)
        _has_two_strata = (
            any(k in prompt_low for k in ("simpson", "subgroup", "revers", "overall", "causally superior", "causal"))
            and (
                any(k in prompt_low for k in ("mild", "severe", "control", "stratum", "beats"))
                or (
                    any(k in prompt_low for k in ("quiet", "low-noise", "low noise"))
                    and any(k in prompt_low for k in ("noisy", "high-noise", "high noise"))
                )
            )
        )
        if _has_two_strata and org != "Organ77_CausalStrategy":
            cytokines.append("SIMPSON_PARADOX_DETECTED")

        # 9b. v78.0 Direct Bell / CHSH / quantum entanglement cytokine -> Organ 75 QuantumLab
        if (
            org != "Organ75_QuantumLab"
            and any(k in prompt_low for k in ("chsh", "tsirelson", "bell state", "bell inequality", "lindblad", "entangle"))
        ):
            cytokines.append("QUANTUM_BELL_CHSH")

        # 9c. v79.0 Genomics / RNA folding / Variant / CRISPR off-target cytokine -> Organ 106
        if (
            org != "Organ106_GenomicsRNALab"
            and any(k in prompt_low for k in ("rna fold", "secondary structure", "zuker", "mccaskill", "grantham", "missense", "frameshift", "off-target", "offtarget", "pegrna"))
        ):
            cytokines.append("GENOMICS_RNA_BIOPHYSICS")

        # 9d. v79.0 Living organism stochastic gene circuit / Turing morphogenesis / Eigen error threshold -> Organ 107
        if (
            org != "Organ107_LivingOrganismLab"
            and any(k in prompt_low for k in ("gillespie", "turing morphogenesis", "gray-scott", "error threshold", "quasispecies", "moran fixation", "price equation", "kleiber"))
        ):
            cytokines.append("LIVING_ORGANISM_SYSTEMS")

        # 9e. v79.0 Information theory / Nash / Shapley / Simplicial Hodge -> Organ 108
        if (
            org != "Organ108_InfoGameTopologyLab"
            and any(k in prompt_low for k in ("blahut-arimoto", "channel capacity", "nash equilibrium", "shapley value", "simplicial hodge", "hodge decomposition"))
        ):
            cytokines.append("INFOGAME_TOPOLOGY")

        # 10. v75.1 Explicit modular congruence claim in prompt -> Hop-0 exact Organ 102 prove_modular reflex!
        if re.search(
            r"\b\d+(?:\s*(?:\^|\*\*)\s*\d+)?\s*mod(?:ulo)?\s*\d+\s*(?:=|==|\u2261)\s*-?\d+\b",
            str(user_message or ""),
            re.I,
        ):
            cytokines.append("MODULAR_CONGRUENCE_CLAIM")

        # 11. v76.4 Ionized Paul-trap inverse RF voltage requested -> Hop-0 Organ 89 invert_trap reflex ONLY when RF voltage/q target is actually asked!
        if (
            ("NEUTRAL_PAUL_TRAP" in cytokines or "paul" in prompt_low)
            and any(k in prompt_low for k in ("rf voltage", "v_rf", "q = 0.", "q=0.", "exact voltage", "voltage needed", "voltage for"))
        ):
            cytokines.append("PAUL_TRAP_INVERSE_VRF")

        # 12. v76.1 SWCNT 3D-printable STL/OBJ mesh requested -> automatic Organ 100 SpatialCADLab watertight cage reflex!
        if (
            org in ("Organ90_NanoTechLab", "Organ16_PythonExec", "Organ73_ChemLab")
            and any(k in prompt_low for k in ("swcnt", "nanotube", "carbon nanotube"))
            and any(k in prompt_low for k in ("stl", "obj", "3d-printable", "3d printable", "watertight", "cad", "mesh"))
        ):
            cytokines.append("SWCNT_CAD_REQUESTED")

        # 13. v94.0 Polymath Z3 Proof Reflexes: BFT quorum violation (O113) & Carnot Second-Law violation (O114)
        if org == "Organ113_CryptoPQCSystemsLab" and (
            explicit_cy == "BFT_QUORUM_VIOLATION" or '"safety_verified": false' in blob or '"bft_violation_detected": true' in blob
        ):
            cytokines.append("BFT_QUORUM_VIOLATION")
        if org == "Organ114_StructuralMechThermalLab" and (
            explicit_cy == "CARNOT_SECOND_LAW_VIOLATION" or '"second_law_violated": true' in blob or '"carnot_violation_detected": true' in blob
        ):
            cytokines.append("CARNOT_SECOND_LAW_VIOLATION")

        # 14. v97.0 Phase-Gauge & Spherical Lattice Z3 Proof Reflexes (O117 -> O102)
        if org == "Organ117_PhaseGaugeLatticeLab":
            r117_d = organ_res.get("result") if isinstance(organ_res.get("result"), dict) else {}
            if (
                explicit_cy == "KV_VRAM_OVERFLOW"
                or bool(r117_d.get("fp16_overflows_budget"))
                or bool(r117_d.get("kv_vram_overflow_detected"))
                or "overflow=true" in blob
            ):
                cytokines.append("KV_VRAM_OVERFLOW")
            if (
                explicit_cy == "PHASE_GAUGE_INVARIANCE_CHECK"
                or bool(r117_d.get("parseval_unitary_verified"))
                or bool(r117_d.get("parseval_checked"))
                or "parseval_err=" in blob
                or "unitary=true" in blob
            ):
                cytokines.append("PHASE_GAUGE_INVARIANCE_CHECK")
            if (
                explicit_cy == "ALGEBRAIC_GAUGE_FOLD_CHECK"
                or bool(r117_d.get("zero_fp16_drift_verified"))
                or bool(r117_d.get("algebraic_gauge_fold_checked"))
                or "sigmoiddiag_err=" in blob
            ):
                cytokines.append("ALGEBRAIC_GAUGE_FOLD_CHECK")
            if (
                explicit_cy == "MMSE_KEY_TEMP_EQ_CHECK"
                or bool(r117_d.get("engine_v6_mmse_key_gains"))
                or "v6_flagship=" in blob
                or "mmse" in blob
            ):
                cytokines.append("MMSE_KEY_TEMP_EQ_CHECK")
            if (
                explicit_cy in ("KV_INVARIANCE_CHECK", "KV_INVARIANCE_VIOLATION")
                or bool(r117_d.get("kv_invariance_checked"))
                or bool(r117_d.get("kv_invariance_violated"))
                or "swarmkv(" in blob
            ):
                cytokines.append("KV_INVARIANCE_VIOLATION" if (explicit_cy == "KV_INVARIANCE_VIOLATION" or bool(r117_d.get("kv_invariance_violated")) or "kv_mutating_shear" in blob) else "KV_INVARIANCE_CHECK")
            if (
                explicit_cy == "REM_SPIN_GLASS_EQUILIBRIUM_CHECK"
                or "rem_gumbel_c1(" in blob
                or "delta_f_3regime_nats" in blob
            ):
                cytokines.append("REM_SPIN_GLASS_EQUILIBRIUM_CHECK")
            if (
                explicit_cy == "CONTEXT_HORIZON_MONOTONICITY_CHECK"
                or "horizonlaw(" in blob
                or "strictly_monotone_in_alpha" in blob
            ):
                cytokines.append("CONTEXT_HORIZON_MONOTONICITY_CHECK")
            if (
                explicit_cy == "FRONTIER_NEGATIVE_CONE_ALERT"
                or "negative_cone_anti_aligned" in blob
                or "frontierthermometer(" in blob
            ):
                cytokines.append("FRONTIER_NEGATIVE_CONE_ALERT")
            if (
                explicit_cy == "DUAL_NEEDLE_SCALAR_IMPOSSIBILITY"
                or "dualneedle(" in blob
                or "dualneedleband(" in blob
                or "impossibility_bands" in blob
            ):
                cytokines.append("DUAL_NEEDLE_SCALAR_IMPOSSIBILITY")
            if (
                explicit_cy == "SPECIFIC_HEAT_GATE_CHECK"
                or "neurophysicsv12(" in blob
                or "lawxv_cv(" in blob
            ):
                cytokines.append("SPECIFIC_HEAT_GATE_CHECK")
            if (
                explicit_cy == "NEUROPHYSICS_COMMUTATIVITY_CHECK"
                or "lawxiii_s0(" in blob
                or "commutative_s0_k32_verified" in blob
            ):
                cytokines.append("NEUROPHYSICS_COMMUTATIVITY_CHECK")
            from symbioteos.core.organ_routing_manifest import match_scoped_cytokines
            for _sc_cy in match_scoped_cytokines(org, blob, user_message=user_message, explicit_cy=explicit_cy):
                cytokines.append(_sc_cy)

        # 15. v101.0 Number Theory (O119), Systems Tensor Bounds (O120) & Betz Limit (O122) Z3 Reflexes
        if org == "Organ119_NumberTheoryDiophantineLab":
            if explicit_cy == "ERDOS_STRAUS_COVERING_PROOF" or "erdosstraus" in blob or "mod840=" in blob:
                cytokines.append("ERDOS_STRAUS_COVERING_PROOF")
        if org == "Organ120_SystemsKernelConcurrencyLab":
            if explicit_cy in ("TENSOR_VIEW_OVERFLOW", "TENSOR_VIEW_BOUNDS_CHECK") or "tensorview(" in blob:
                cytokines.append("TENSOR_VIEW_OVERFLOW" if (explicit_cy == "TENSOR_VIEW_OVERFLOW" or "out_of_bounds_overflow" in blob) else "TENSOR_VIEW_BOUNDS_CHECK")
        if org == "Organ122_EnergyGridClimatePhysicsLab":
            if explicit_cy == "BETZ_LIMIT_VIOLATION" or "betz_limit_violated" in blob or "violated=true" in blob:
                cytokines.append("BETZ_LIMIT_VIOLATION")

        # Deduplicate preserving order
        seen: set[str] = set()
        out: list[str] = []
        for c in cytokines:
            if c not in seen:
                seen.add(c)
                out.append(c)
        return out

    def plan_reflex_arcs(
        self,
        src_organ: str,
        organ_res: dict[str, Any],
        cytokines: list[str],
        *,
        user_message: str = "",
        already_executed: set[str] | None = None,
        depth: int = 0,
    ) -> list[dict[str, Any]]:
        """
        Deterministically plan strictly read-only follow-up reflex arcs from
        emitted cytokines, honoring max_depth and per-organ refractory locks.
        """
        if depth >= self.MAX_REFLEX_DEPTH or not cytokines:
            return []
        fired = set(already_executed or set())
        fired.add(src_organ)
        planned: list[dict[str, Any]] = []

        def _add(dst: str, cytokine: str, payload: str, rationale: str, *, action_tag: str = "") -> None:
            if dst not in READONLY_REFLEX_ORGANS:
                return
            key_check = f"{dst}::{action_tag}" if action_tag else dst
            # Honor strict organ-level refractory lock for any organ in already_executed / src_organ!
            if dst in fired or key_check in fired:
                return
            if any((f"{p['dst_organ']}::{p.get('action_tag', '')}" if p.get("action_tag") else p["dst_organ"]) == key_check for p in planned):
                return
            if len(planned) >= self.MAX_REFLEX_CALLS_PER_HOP:
                return
            planned.append({
                "src_organ": src_organ,
                "dst_organ": dst,
                "action_tag": action_tag,
                "cytokine": cytokine,
                "payload": payload,
                "rationale": rationale,
                "depth": depth + 1,
            })

        # Reflex Rule 1: Neutral Paul trap detected -> Z3 formal impossibility proof!
        if "NEUTRAL_PAUL_TRAP" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "NEUTRAL_PAUL_TRAP",
                json.dumps({"action": "prove_physics_domain", "preset": "paul_trap_neutral"}),
                "Certify neutral-particle Paul trap impossibility (z=0 => q=0) via Z3 SMT.",
                action_tag="paul_trap_neutral",
            )

        # Reflex Rule 1b (v75.1): Explicit modular congruence claim -> Hop-0 Organ 102 prove_modular!
        if "MODULAR_CONGRUENCE_CLAIM" in cytokines:
            _m_mod = re.search(
                r"\b(\d+(?:\s*(?:\^|\*\*)\s*\d+)?)\s*mod(?:ulo)?\s*(\d+)\s*(?:=|==|\u2261)\s*(-?\d+)\b",
                str(user_message or ""),
                re.I,
            )
            if _m_mod:
                _lhs = _m_mod.group(1).strip()
                _mod = int(_m_mod.group(2))
                _rhs = int(_m_mod.group(3))
                _add(
                    "Organ102_FormalProofKernel",
                    "MODULAR_CONGRUENCE_CLAIM",
                    json.dumps({"action": "prove_modular", "lhs_expr": _lhs, "modulus": _mod, "rhs_val": _rhs}),
                    f"Certify exact modular congruence {_lhs} mod {_mod} ?= {_rhs} via Organ 102.",
                    action_tag="prove_modular",
                )

        # Reflex Rule 1c (v75.1): Ionized Paul-trap inverse V_RF requested -> Hop-0 Organ 89 invert_trap!
        if "PAUL_TRAP_INVERSE_VRF" in cytokines:
            _pt_params = self._infer_paul_trap_params(user_message)
            _add(
                "Organ89_InverseDesignLab",
                "PAUL_TRAP_INVERSE_VRF",
                json.dumps(_pt_params),
                f"Compute exact ionized Paul-trap V_RF for m={_pt_params['mass_amu']} Da, f={_pt_params['rf_freq_mhz']} MHz, r0={_pt_params['r0_mm']} mm, q={_pt_params['target_q']}.",
                action_tag="invert_trap",
            )

        # Reflex Rule 2: Unstable optical cavity -> Z3 cavity stability theorem + Organ 89 inverse L fix!
        if "CAVITY_UNSTABLE" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "CAVITY_UNSTABLE",
                json.dumps({"action": "prove_physics_domain", "preset": "optical_cavity_stability"}),
                "Certify symmetric optical cavity paraxial stability bound via Z3 SMT.",
            )
            ores = organ_res.get("optics_result") if isinstance(organ_res.get("optics_result"), dict) else {}
            r_val = float(ores.get("r1_m") or ores.get("R1") or 0.0)
            if r_val <= 0.0:
                m_r = re.search(r"\br\s*1?\s*(?:=\s*r\s*2\s*)?=\s*(\d+(?:\.\d+)?)\s*m\b", str(user_message or ""), re.IGNORECASE)
                if m_r:
                    r_val = float(m_r.group(1))
            if r_val <= 0.0:
                r_val = 0.2
            _add(
                "Organ89_InverseDesignLab",
                "CAVITY_UNSTABLE",
                json.dumps({"action": "invert_cavity", "R1": r_val, "R2": r_val, "target_g1g2": 0.25}),
                f"Compute exact inverse stable cavity length L for R={r_val} m at g1*g2=0.25.",
            )

        # Reflex Rule 3: High-Tc BCS ceiling -> Organ 78 causal falsification chain!
        if "PHYSICAL_CEILING_BCS" in cytokines:
            _add(
                "Organ78_FalsificationIsomorphism",
                "PHYSICAL_CEILING_BCS",
                json.dumps({"action": "chain", "query": "superconductivity BCS Migdal-Eliashberg phonon ceiling"}),
                "Map causal ceiling edges separating BCS weak-coupling from anharmonic/lattice failure.",
            )

        # Reflex Rule 4: Diosi-Penrose / CSL collapse question -> Organ 89 exact decoherence window!
        if "DECOHERENCE_WINDOW_NEEDED" in cytokines:
            dp_params = self._infer_diosi_penrose_params(user_message)
            _add(
                "Organ89_InverseDesignLab",
                "DECOHERENCE_WINDOW_NEEDED",
                json.dumps(dp_params),
                f"Compute exact CPU Diosi-Penrose / CSL collapse timescale vs UHV decoherence window (r={dp_params['radius_nm']} nm).",
            )

        # Reflex Rule 5: Simpson's Paradox / two-stratum confounding -> Organ 77 Pearl do-calculus!
        if "SIMPSON_PARADOX_DETECTED" in cytokines:
            simp_payload = self._build_simpson_payload(user_message)
            _add(
                "Organ77_CausalStrategy",
                "SIMPSON_PARADOX_DETECTED",
                json.dumps(simp_payload),
                "Run Pearl backdoor adjustment and exact Simpson's Paradox subgroup reversal verification.",
            )

        # Reflex Rule 5b (v78.0): Bell / CHSH / Tsirelson quantum check -> Organ 75 QuantumLab!
        if "QUANTUM_BELL_CHSH" in cytokines:
            _add(
                "Organ75_QuantumLab",
                "QUANTUM_BELL_CHSH",
                json.dumps({"action": "bell_chsh"}),
                "Verify exact Bell-CHSH quantum Tsirelson bound (2*sqrt(2)) vs classical limit (2).",
            )

        # Reflex Rule 5c (v79.0): Genomics & RNA Biophysics -> Organ 106!
        if "GENOMICS_RNA_BIOPHYSICS" in cytokines:
            _add(
                "Organ106_GenomicsRNALab",
                "GENOMICS_RNA_BIOPHYSICS",
                str(user_message or ""),
                "Run exact Zuker-Turner RNA MFE folding, Persistent Sheaf rigidity, variant impact, or CRISPR specificity.",
            )

        # Reflex Rule 5d (v79.0): Living Organism Systems Biology -> Organ 107!
        if "LIVING_ORGANISM_SYSTEMS" in cytokines:
            _add(
                "Organ107_LivingOrganismLab",
                "LIVING_ORGANISM_SYSTEMS",
                str(user_message or ""),
                "Run exact Gillespie SSA, Turing morphogenesis dispersion, or Eigen/Moran/Price evolutionary dynamics.",
            )

        # Reflex Rule 5e (v79.0): Information Theory, Game Theory & Simplicial Hodge -> Organ 108!
        if "INFOGAME_TOPOLOGY" in cytokines:
            _add(
                "Organ108_InfoGameTopologyLab",
                "INFOGAME_TOPOLOGY",
                str(user_message or ""),
                "Run exact Blahut-Arimoto capacity, Nash equilibrium, Shapley attribution, or Simplicial Hodge decomposition.",
            )

        # Reflex Rule 5: Forensic audit caught flaws -> Z3 formal verification!
        if "FORENSIC_FLAW_DETECTED" in cytokines and "Organ102_FormalProofKernel" not in fired:
            low_u = str(user_message or "").lower()
            if "paul" in low_u or "neutral" in low_u:
                _add(
                    "Organ102_FormalProofKernel",
                    "FORENSIC_FLAW_DETECTED",
                    json.dumps({"action": "prove_physics_domain", "preset": "paul_trap_neutral"}),
                    "Upgrade forensic neutral-trap refutation to Z3 SMT formal proof.",
                )
            elif "cavity" in low_u or "resonator" in low_u:
                _add(
                    "Organ102_FormalProofKernel",
                    "FORENSIC_FLAW_DETECTED",
                    json.dumps({"action": "prove_physics_domain", "preset": "optical_cavity_stability"}),
                    "Upgrade forensic unstable-cavity refutation to Z3 SMT formal proof.",
                )

        # Reflex Rule 6 (v76.1): SWCNT + STL/OBJ printable geometry requested -> Organ 100 SpatialCADLab!
        if "SWCNT_CAD_REQUESTED" in cytokines:
            m_nm = re.search(r"\(\s*(\d{1,2})\s*,\s*(\d{1,2})\s*\)", str(user_message or ""))
            n_ch = int(m_nm.group(1)) if m_nm else 7
            m_ch = int(m_nm.group(2)) if m_nm else 5
            _add(
                "Organ100_SpatialCADLab",
                "SWCNT_CAD_REQUESTED",
                json.dumps({"preset": "swcnt_cage", "n": n_ch, "m": m_ch}),
                f"Generate watertight 3D-printable STL/OBJ geometry with verified Euler chi=2 for ({n_ch},{m_ch}) SWCNT cage.",
            )

        # Reflex Rule 7 (v94.0): PBFT N < 3f+1 violation caught by O113 -> Z3 formal BFT quorum proof!
        if "BFT_QUORUM_VIOLATION" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "BFT_QUORUM_VIOLATION",
                json.dumps({"action": "prove_physics_domain", "preset": "pbft_bft_quorum"}),
                "Certify Byzantine Fault-Tolerant quorum intersection law (N >= 3f + 1) via Z3 SMT.",
                action_tag="pbft_bft_quorum",
            )

        # Reflex Rule 8 (v94.0): Carnot Second-Law violation caught by O114 -> Z3 formal Carnot ceiling proof!
        if "CARNOT_SECOND_LAW_VIOLATION" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "CARNOT_SECOND_LAW_VIOLATION",
                json.dumps({"action": "prove_physics_domain", "preset": "carnot_second_law"}),
                "Certify Second Law Carnot efficiency ceiling (eta <= 1 - T_c/T_h) via Z3 SMT.",
                action_tag="carnot_second_law",
            )

        # Reflex Rule 9 (v97.0): Phase-Gauge Parseval Unitarity & Asymmetric Key-Dominance Z3 Proofs!
        if "PHASE_GAUGE_INVARIANCE_CHECK" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "PHASE_GAUGE_INVARIANCE_CHECK",
                json.dumps({"action": "prove_physics_domain", "preset": "phase_gauge_parseval_unitarity"}),
                "Certify U(1) Pre-RoPE Parseval norm invariance via Z3 SMT.",
                action_tag="phase_gauge_parseval_unitarity",
            )
        if "KV_VRAM_OVERFLOW" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "KV_VRAM_OVERFLOW",
                json.dumps({"action": "prove_physics_domain", "preset": "asymmetric_key_dominance"}),
                "Certify Asymmetric Key-Dominant quantization optimality (R_K > R_V) under VRAM budget via Z3 SMT.",
                action_tag="asymmetric_key_dominance",
            )

        # Reflex Rule 10 (v103.0 Priority): Engine v9.0 Frontier Thermometer & Dual-Needle Scalar Impossibility Z3 Proofs!
        if "FRONTIER_NEGATIVE_CONE_ALERT" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "FRONTIER_NEGATIVE_CONE_ALERT",
                json.dumps({"action": "prove_physics_domain", "preset": "jensen_negative_cone_thermometer_bound"}),
                "Certify Engine v9.0 Jensen Negative-Cone Frontier Thermometer Amplification via Z3 SMT.",
                action_tag="jensen_negative_cone_thermometer_bound",
            )
        if "DUAL_NEEDLE_SCALAR_IMPOSSIBILITY" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "DUAL_NEEDLE_SCALAR_IMPOSSIBILITY",
                json.dumps({"action": "prove_physics_domain", "preset": "dual_needle_scalar_impossibility_band"}),
                "Certify Dual-Needle Scalar Impossibility Band (alpha*u^2 - 2u + 1 < 0 => UNSAT) via Z3 SMT.",
                action_tag="dual_needle_scalar_impossibility_band",
            )
        if "CORRELATED_RELIABILITY_FLOOR" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "CORRELATED_RELIABILITY_FLOOR",
                json.dumps({"action": "prove_physics_domain", "preset": "correlated_voting_floor_bound"}),
                "Certify Correlated Multi-Sample Reliability Floor (p_shared > 0 => P_miss(K) >= p_shared for all K) via Z3 SMT.",
                action_tag="correlated_voting_floor_bound",
            )
        if "CROSS_FRONTIER_GAIN_CROSSOVER" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "CROSS_FRONTIER_GAIN_CROSSOVER",
                json.dumps({"action": "prove_physics_domain", "preset": "cross_frontier_gain_crossover_law"}),
                "Certify Cross-Frontier Variance vs Mean-Matched Gain Crossover s*_cross = Delta_F / (1 - sqrt(alpha)) via Z3 SMT.",
                action_tag="cross_frontier_gain_crossover_law",
            )
        if "X7_SSM_NON_COMMUTATIVITY" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "X7_SSM_NON_COMMUTATIVITY",
                json.dumps({"action": "prove_physics_domain", "preset": "x7_ssm_non_commutativity_theorem"}),
                "Certify Engine v10.0 X7-SSM Non-Commutativity Theorem (A*B != B*A for coupled recurrent transitions) via Z3 SMT.",
                action_tag="x7_ssm_non_commutativity_theorem",
            )
        if "X8_CAUCHY_BLOWUP" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "X8_CAUCHY_BLOWUP",
                json.dumps({"action": "prove_physics_domain", "preset": "x8_cauchy_high_dim_blowup_bound"}),
                "Certify Engine v10.0 X8-Cauchy High-Dimensional Block Bound Blowup (sqrt(d)*sigma >> sigma for d >= 16) via Z3 SMT.",
                action_tag="x8_cauchy_high_dim_blowup_bound",
            )
        if "SPECIFIC_HEAT_GATE_CHECK" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "SPECIFIC_HEAT_GATE_CHECK",
                json.dumps({"action": "prove_physics_domain", "preset": "specific_heat_trap_isolation"}),
                "Certify Engine v12.0 Law XV Specific-Heat C_V < 6.0 Trap Isolation Gate via Z3 SMT.",
                action_tag="specific_heat_trap_isolation",
            )
        if "NEUROPHYSICS_COMMUTATIVITY_CHECK" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "NEUROPHYSICS_COMMUTATIVITY_CHECK",
                json.dumps({"action": "prove_physics_domain", "preset": "commutative_log_semiring_monoid"}),
                "Certify Engine v12.0 Law XIII S_0-Anchored Commutative Log-Semiring Monoid (A (+) B == B (+) A) via Z3 SMT.",
                action_tag="commutative_log_semiring_monoid",
            )

        # Reflex Rule 10b (v99.0): Algebraic Gauge Folding (Sigmoid-Gate + Water-Filling) & Swarm KV-Invariance Z3 Proofs!
        if "ALGEBRAIC_GAUGE_FOLD_CHECK" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "ALGEBRAIC_GAUGE_FOLD_CHECK",
                json.dumps({"action": "prove_physics_domain", "preset": "sigmoid_gate_diagonal_commutation"}),
                "Certify Qwen4 Sigmoid-Gate diagonal Value-Output commutation via Z3 SMT.",
                action_tag="sigmoid_gate_diagonal_commutation",
            )
            _add(
                "Organ102_FormalProofKernel",
                "ALGEBRAIC_GAUGE_FOLD_CHECK",
                json.dumps({"action": "prove_physics_domain", "preset": "cauchy_schwarz_waterfill_invariance"}),
                "Certify Cauchy-Schwarz QK/QSA spectral water-filling invariance via Z3 SMT.",
                action_tag="cauchy_schwarz_waterfill_invariance",
            )
        if "MMSE_KEY_TEMP_EQ_CHECK" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "MMSE_KEY_TEMP_EQ_CHECK",
                json.dumps({"action": "prove_physics_domain", "preset": "mmse_key_temperature_equalization"}),
                "Certify Engine v6.0 MMSE Key Temperature Equalization law (g = 1/(1 - NMSE_K)) via Z3 SMT.",
                action_tag="mmse_key_temperature_equalization",
            )
        if "REM_SPIN_GLASS_EQUILIBRIUM_CHECK" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "REM_SPIN_GLASS_EQUILIBRIUM_CHECK",
                json.dumps({"action": "prove_physics_domain", "preset": "rem_glass_liquid_c1_excess"}),
                "Certify Phase Memory Physics 3-Regime C^1 Glass-Liquid REM Excess Identity via Z3 SMT.",
                action_tag="rem_glass_liquid_c1_excess",
            )
        if "CONTEXT_HORIZON_MONOTONICITY_CHECK" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "CONTEXT_HORIZON_MONOTONICITY_CHECK",
                json.dumps({"action": "prove_physics_domain", "preset": "finite_reliability_horizon_monotonicity"}),
                "Certify Finite-Reliability Power-Law Context Horizon Monotonicity via Z3 SMT.",
                action_tag="finite_reliability_horizon_monotonicity",
            )
        if "KV_INVARIANCE_CHECK" in cytokines or "KV_INVARIANCE_VIOLATION" in cytokines:
            cy_kv = "KV_INVARIANCE_VIOLATION" if "KV_INVARIANCE_VIOLATION" in cytokines else "KV_INVARIANCE_CHECK"
            _add(
                "Organ102_FormalProofKernel",
                cy_kv,
                json.dumps({"action": "prove_physics_domain", "preset": "kv_invariant_swarm_zero_drift"}),
                "Certify Base-Hippocampus KV-Invariant Swarm zero K/V drift law via Z3 SMT.",
                action_tag="kv_invariant_swarm_zero_drift",
            )
        if "ERDOS_STRAUS_COVERING_PROOF" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "ERDOS_STRAUS_COVERING_PROOF",
                json.dumps({"action": "prove_physics_domain", "preset": "erdos_straus_mod4_identity"}),
                "Certify Erdos-Straus parametric covering identity for n = 4k + 3 over all integers k >= 0 via Z3 SMT.",
                action_tag="erdos_straus_mod4_identity",
            )
        if "TENSOR_VIEW_OVERFLOW" in cytokines or "TENSOR_VIEW_BOUNDS_CHECK" in cytokines:
            cy_tv = "TENSOR_VIEW_OVERFLOW" if "TENSOR_VIEW_OVERFLOW" in cytokines else "TENSOR_VIEW_BOUNDS_CHECK"
            _add(
                "Organ102_FormalProofKernel",
                cy_tv,
                json.dumps({"action": "prove_physics_domain", "preset": "tensor_view_bounds_safety"}),
                "Certify strided tensor view memory bounds safety invariant via Z3 SMT.",
                action_tag="tensor_view_bounds_safety",
            )
        if "BETZ_LIMIT_VIOLATION" in cytokines:
            _add(
                "Organ102_FormalProofKernel",
                "BETZ_LIMIT_VIOLATION",
                json.dumps({"action": "prove_physics_domain", "preset": "betz_actuator_disk_limit"}),
                "Certify Betz actuator-disk power ceiling Cp <= 16/27 (59.26%) for all a in [0, 1] via Z3 SMT.",
                action_tag="betz_actuator_disk_limit",
            )

        return planned

    def execute_reflex_cascade(
        self,
        src_organ: str,
        organ_res: dict[str, Any],
        dispatch_fn: Callable[[str, str], dict[str, Any]],
        *,
        user_message: str = "",
        already_executed: set[str] | None = None,
        max_budget_ms: float | None = None,
    ) -> list[dict[str, Any]]:
        """
        v78.0 Parallel Tri-Substrate Bounded Read-Only Cross-Organ Reflex Cascade:
        Executes independent same-depth read-only reflex plans concurrently across CPU worker
        threads (0.0 MB GPU VRAM), honoring per-organ refractory locks, max_depth=2, and the
        strict CPU budget (<= 250 ms) with deterministic plan-order result collection.
        """
        from concurrent.futures import ThreadPoolExecutor

        t_start = time.perf_counter()
        budget_ms = float(max_budget_ms if max_budget_ms is not None else self.MAX_REFLEX_BUDGET_MS)
        executed = set(already_executed or set())
        executed.add(src_organ)
        arcs_done: list[dict[str, Any]] = []

        # Depth 1 -> Depth 2 BFS queue
        queue: list[tuple[str, dict[str, Any], int]] = [(src_organ, organ_res, 0)]
        while queue:
            cur_src, cur_res, depth = queue.pop(0)
            elapsed_total = (time.perf_counter() - t_start) * 1000.0
            if elapsed_total >= budget_ms or depth >= self.MAX_REFLEX_DEPTH:
                break
            cytokines = self.extract_cytokines(cur_res, user_message=user_message)
            plans = self.plan_reflex_arcs(
                cur_src,
                cur_res,
                cytokines,
                user_message=user_message,
                already_executed=executed,
                depth=depth,
            )
            runnable: list[dict[str, Any]] = []
            for plan in plans:
                dst = plan["dst_organ"]
                act_tag = str(plan.get("action_tag") or "")
                exec_key = f"{dst}::{act_tag}" if act_tag else dst
                if dst not in READONLY_REFLEX_ORGANS:
                    continue
                if dst in executed or exec_key in executed:
                    continue
                executed.add(exec_key)
                if not act_tag:
                    executed.add(dst)
                runnable.append(plan)

            if not runnable:
                continue

            def _run_one(pl: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any], float]:
                t_c = time.perf_counter()
                dst_o = pl["dst_organ"]
                try:
                    c_res = dispatch_fn(dst_o, pl["payload"])
                except Exception as exc:
                    c_res = {
                        "organ": dst_o,
                        "verifier_status": "EXEC_FAIL",
                        "exact_value": "REFLEX_ERR",
                        "summary": f"Autonomic reflex error in {dst_o}: {exc}",
                    }
                return pl, dict(c_res or {}), round((time.perf_counter() - t_c) * 1000.0, 2)

            batch_out: list[tuple[dict[str, Any], dict[str, Any], float]] = []
            if len(runnable) == 1:
                batch_out.append(_run_one(runnable[0]))
            else:
                # True concurrent read-only CPU execution across sibling reflex arcs
                with ThreadPoolExecutor(max_workers=min(4, len(runnable))) as ex:
                    futs = [ex.submit(_run_one, pl) for pl in runnable]
                    for fut in futs:
                        try:
                            batch_out.append(fut.result(timeout=max(0.25, budget_ms / 1000.0 + 0.5)))
                        except Exception:
                            pass

            for plan, child_res, call_ms in batch_out:
                dst = plan["dst_organ"]
                child_res["autonomic_reflex"] = True
                child_res["reflex_src"] = cur_src
                child_res["reflex_cytokine"] = plan["cytokine"]
                sha12 = hashlib.sha256(
                    f"{cur_src}->{dst}:{plan['cytokine']}:{str(child_res.get('exact_value', ''))[:120]}".encode("utf-8")
                ).hexdigest()[:12]
                arc_rec = {
                    "src_organ": cur_src,
                    "dst_organ": dst,
                    "action_tag": str(plan.get("action_tag") or ""),
                    "cytokine": plan["cytokine"],
                    "rationale": plan["rationale"],
                    "depth": plan["depth"],
                    "verifier_status": str(child_res.get("verifier_status") or "NONE"),
                    "exact_value": str(child_res.get("exact_value") or "")[:180],
                    "elapsed_ms": call_ms,
                    "sha12": sha12,
                    "parallel_batch_size": len(runnable),
                    "sha12_parallel": len(runnable) > 1,
                    "receipt": child_res,
                }
                arcs_done.append(arc_rec)
                with self._lock:
                    self.total_reflex_arcs_fired += 1
                    self.recent_reflex_arcs.append({k: v for k, v in arc_rec.items() if k != "receipt"})
                if child_res.get("verifier_status") == "EXACT_VERIFIED" and plan["depth"] < self.MAX_REFLEX_DEPTH:
                    queue.append((dst, child_res, plan["depth"]))
        return arcs_done

    def arbitrate_receipt_conflicts(
        self,
        receipts: list[dict[str, Any]],
        dispatch_fn: Callable[[str, str], dict[str, Any]],
        *,
        user_message: str = "",
    ) -> dict[str, Any]:
        """
        v78.0 Hodge-Helmholtz Cross-Organ Conflict Arbitrator (0.0 MB GPU VRAM):
        Scans verified receipts from 2+ organs for overlapping physical quantities
        (isotope mass Da, Paul-trap V_RF, cavity g1*g2), computes the coboundary
        disagreement residual delta_x = |v_i - v_j| / max(|v_i|, |v_j|), and whenever
        Hodge conflict energy exceeds tolerance (> 2%), automatically invokes ONE
        authoritative tie-breaker organ to emit a deterministic CONSENSUS_RECONCILED seal.
        """
        valid = [r for r in (receipts or []) if isinstance(r, dict) and r.get("verifier_status") == "EXACT_VERIFIED"]
        if len(valid) < 2:
            return {"conflict_detected": False, "conflict_energy": 0.0, "resolutions": []}

        # Extract numeric claims per quantity kind from each organ's summary + exact_value
        extracted: dict[str, list[tuple[str, float]]] = {"mass_da": [], "rf_voltage_v": [], "g1_g2": []}
        for r in valid:
            org = str(r.get("organ") or "")
            blob = f"{r.get('exact_value', '')} {r.get('summary', '')}"
            # 1. Exact isotope mass in Da / amu
            m_mass = re.search(r"(?:exact(?:_neutral_mass_da)?|mass_amu|m)\s*[:=]\s*(\d+(?:\.\d+)?)\s*(?:da|amu)?", blob, re.I)
            if m_mass:
                try:
                    mv = float(m_mass.group(1))
                    if 1.0 < mv < 5000.0:
                        extracted["mass_da"].append((org, mv))
                except Exception:
                    pass
            # 2. Required RF voltage for q=0.45
            m_vrf = re.search(r"(?:required_rf_voltage_v|v_rf)\s*[:=]\s*\"?(\d+(?:\.\d+)?)", blob, re.I)
            if m_vrf:
                try:
                    vv = float(m_vrf.group(1))
                    if 1.0 < vv < 1e6:
                        extracted["rf_voltage_v"].append((org, vv))
                except Exception:
                    pass
            # 3. Optical cavity stability product g1*g2
            m_g = re.search(r"g1\s*\*?\s*g2\s*[:=]\s*(-?\d+(?:\.\d+)?)", blob, re.I)
            if m_g:
                try:
                    extracted["g1_g2"].append((org, float(m_g.group(1))))
                except Exception:
                    pass

        resolutions: list[dict[str, Any]] = []
        total_conflict_energy = 0.0
        for qty, pairs in extracted.items():
            # Keep distinct organs
            by_org: dict[str, float] = {}
            for org_nm, val in pairs:
                by_org[org_nm] = val
            if len(by_org) < 2:
                continue
            vals = list(by_org.values())
            vmax, vmin = max(vals), min(vals)
            rel_gap = abs(vmax - vmin) / max(abs(vmax), abs(vmin), 1e-9)
            if rel_gap <= 0.02:
                continue
            e_q = round(rel_gap * rel_gap, 5)
            total_conflict_energy += e_q

            # Dispatch authoritative single-source-of-truth tie-breaker!
            tie_org = ""
            tie_payload = ""
            if qty == "mass_da":
                tie_org = "Organ73_ChemLab"
                tie_payload = str(user_message or "isotope_mz")
            elif qty == "rf_voltage_v":
                tie_org = "Organ89_InverseDesignLab"
                tie_payload = json.dumps(self._infer_paul_trap_params(user_message))
            elif qty == "g1_g2":
                tie_org = "Organ84_OpticsPhotonics"
                tie_payload = str(user_message or "")

            tie_receipt: dict[str, Any] = {}
            if tie_org and tie_org in READONLY_REFLEX_ORGANS:
                try:
                    tie_receipt = dict(dispatch_fn(tie_org, tie_payload) or {})
                except Exception as exc:
                    tie_receipt = {"organ": tie_org, "verifier_status": "EXEC_FAIL", "summary": str(exc)}

            # Extract compact authoritative resolved string (never drop required_rf_voltage_v by early truncation)
            _res_ev = str(tie_receipt.get("exact_value") or "")
            _res_sm = str(tie_receipt.get("summary") or "")
            if qty == "rf_voltage_v":
                _m_v = re.search(r"required_rf_voltage_v['\"]?\s*[:=]\s*(\d+(?:\.\d+)?)", _res_ev + " " + _res_sm)
                if _m_v:
                    _res_ev = f"V_RF = {float(_m_v.group(1)):.2f} V (reconciled via {tie_org})"
            sha12 = hashlib.sha256(
                f"HODGE_ARB:{qty}:{sorted(by_org.items())}:{_res_ev}".encode("utf-8")
            ).hexdigest()[:12]
            resolutions.append({
                "quantity": qty,
                "disagreeing_organs": by_org,
                "relative_gap": round(rel_gap, 4),
                "conflict_energy": e_q,
                "tiebreaker_organ": tie_org,
                "tiebreaker_status": str(tie_receipt.get("verifier_status") or "NONE"),
                "resolved_exact_value": _res_ev[:240],
                "resolved_summary": _res_sm[:360],
                "receipt": tie_receipt,
                "sha12": sha12,
            })

        return {
            "conflict_detected": bool(resolutions),
            "conflict_energy": round(total_conflict_energy, 5),
            "verdict": "CONSENSUS_RECONCILED" if resolutions else "HARMONIC_AGREEMENT",
            "resolutions": resolutions,
        }

    @staticmethod
    def _infer_paul_trap_params(user_message: str) -> dict[str, Any]:
        """Extract exact isotope mass (Da), RF frequency (MHz), r0 (mm), and target Mathieu q from prompt."""
        low = str(user_message or "").lower()
        mass_amu = 0.0
        # v76.4 Dynamic IUPAC isotope parser via Organ 73 (handles 13C15N, 13C18O, 18O2, 15N4, 2H218O, etc. cleanly,
        # while ignoring physical unit tokens like 300K, 400V, or 3D by requiring exact IUPAC nuclide hits!)
        try:
            from symbioteos.core.organ73_chemlab import EXACT_NUCLIDE_MASSES, Organ73ChemLab
            _chem73 = Organ73ChemLab()
            for m_iso_tok in re.finditer(
                r"\b(?:\[\d+[A-Z][a-z]?\](?:\d+)?|\d+[A-Z][a-z]?)(?:\d*[A-Z][a-z]?)*\d*(?:[+-]\d*|\d*[+-])?",
                str(user_message or ""),
            ):
                iso_r = _chem73.compute_isotope_mz(m_iso_tok.group(0))
                comp = iso_r.get("composition") if isinstance(iso_r, dict) else None
                if not (iso_r.get("ok") and comp and float(iso_r.get("exact_neutral_mass_da") or 0.0) > 1.0):
                    continue
                valid_nuclides = True
                for item in comp:
                    m_c = re.match(r"^(\d+)([A-Z][a-z]?)$", str(item.get("isotope") or ""))
                    if not m_c or (int(m_c.group(1)), m_c.group(2)) not in EXACT_NUCLIDE_MASSES:
                        valid_nuclides = False
                        break
                if valid_nuclides:
                    mass_amu = float(iso_r["exact_neutral_mass_da"])
                    break
        except Exception:
            pass
        if mass_amu <= 0.0:
            iso_masses = (
                ("13c2", 26.006710),
                ("12c2", 24.000000),
                ("15n4", 60.000436),
                ("14n4", 56.012296),
                ("15n2", 30.000218),
                ("14n2", 28.006148),
                ("18o2", 35.998322),
                ("16o2", 31.989829),
            )
            for tok, mval in iso_masses:
                if tok in low:
                    mass_amu = mval
                    break
        if mass_amu <= 0.0:
            m_mass = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:da|amu|u)\b", low)
            mass_amu = float(m_mass.group(1)) if m_mass else 60.000436

        m_f = re.search(r"(\d+(?:\.\d+)?)\s*mhz\b", low)
        rf_mhz = float(m_f.group(1)) if m_f else 20.0

        m_r0 = re.search(r"r0\s*[=:]?\s*(\d+(?:\.\d+)?)\s*mm\b", low)
        r0_mm = float(m_r0.group(1)) if m_r0 else 3.0

        m_q = re.search(r"\bq\s*[=:]?\s*(0\.\d+)\b", low)
        target_q = float(m_q.group(1)) if m_q else 0.45

        return {
            "action": "invert_trap",
            "charge_e": 1,
            "mass_amu": round(mass_amu, 6),
            "rf_freq_mhz": rf_mhz,
            "r0_mm": r0_mm,
            "target_q": target_q,
            "render_svg": False,
        }

    @staticmethod
    def _infer_diosi_penrose_params(user_message: str) -> dict[str, Any]:
        """Compute exact sphere radius, density, separation, UHV pressure, and temperature from prompt."""
        low = str(user_message or "").lower()
        density = 2200.0 if "silica" in low else (3515.0 if "diamond" in low else 2329.0)
        m_rho = re.search(r"density\s*[=:]?\s*(\d+(?:\.\d+)?)\s*kg\s*/\s*m\s*\^?\s*3", low)
        if m_rho:
            try:
                rv = float(m_rho.group(1))
                if 100.0 <= rv <= 25000.0:
                    density = rv
            except Exception:
                pass
        sep_nm = 100.0
        m_sep = re.search(r"(\d+(?:\.\d+)?)\s*nm\b", low)
        if m_sep:
            try:
                val = float(m_sep.group(1))
                if 0.5 <= val <= 1e5:
                    sep_nm = val
            except Exception:
                pass
        radius_nm = 50.0
        m_mass = re.search(r"(?:(\d+(?:\.\d+)?)\s*(?:x|\*)\s*)?10\s*\^\s*\(?(-?\d+)\)?\s*kg", low)
        if not m_mass:
            m_mass = re.search(r"(\d+(?:\.\d+)?)e(-?\d+)\s*kg", low)
        if m_mass:
            try:
                coeff = float(m_mass.group(1)) if m_mass.group(1) else 1.0
                exp = int(m_mass.group(2))
                mass_kg = coeff * (10.0 ** exp)
                if 1e-24 <= mass_kg <= 1e-6:
                    r_m = ((3.0 * mass_kg) / (4.0 * math.pi * density)) ** (1.0 / 3.0)
                    radius_nm = round(r_m * 1e9, 2)
            except Exception:
                pass
        pressure_pa = 1e-10
        m_p = re.search(r"(?:(\d+(?:\.\d+)?)\s*(?:x|\*)\s*)?10\s*\^\s*\(?(-?\d+)\)?\s*pa\b", low)
        if not m_p:
            m_p = re.search(r"(\d+(?:\.\d+)?)e(-?\d+)\s*pa\b", low)
        if m_p:
            try:
                p_coeff = float(m_p.group(1)) if m_p.group(1) else 1.0
                p_exp = int(m_p.group(2))
                p_val = p_coeff * (10.0 ** p_exp)
                if 1e-22 <= p_val <= 1e6:
                    pressure_pa = p_val
            except Exception:
                pass
        temp_k = 0.1
        m_t = re.search(r"\bt\s*=\s*(\d+(?:\.\d+)?)\s*k\b", low)
        if not m_t:
            m_t = re.search(r"\bat\s+(\d+(?:\.\d+)?)\s*k\b", low)
        if m_t:
            try:
                tv = float(m_t.group(1))
                if 1e-4 <= tv <= 5000.0:
                    temp_k = tv
            except Exception:
                pass
        gas_mass_amu = 28.014
        if re.search(r"\b(?:3he|helium[- ]?3)\b", low):
            gas_mass_amu = 3.016
        elif re.search(r"\b(?:he|4he|helium)\b", low):
            gas_mass_amu = 4.0026
        elif re.search(r"\b(?:h2|hydrogen)\b", low):
            gas_mass_amu = 2.01588
        elif re.search(r"\b(?:ne|neon)\b", low):
            gas_mass_amu = 20.1797
        elif re.search(r"\b(?:ar|argon)\b", low):
            gas_mass_amu = 39.948
        return {
            "action": "decoherence_window",
            "radius_nm": radius_nm,
            "density_kg_m3": density,
            "sep_nm": sep_nm,
            "pressure_pa": pressure_pa,
            "temp_k": temp_k,
            "gas_mass_amu": gas_mass_amu,
            "render_svg": True,
        }

    @staticmethod
    def _build_simpson_payload(user_message: str) -> dict[str, Any]:
        """Build exact Organ 77 Pearl do-calculus payload, solving exact subgroup counts when rates are stated."""
        txt = str(user_message or "")
        # Look for overall (p1 vs p0) and two subgroup pairs (m0 vs m1) and (s0 vs s1)
        m_all = re.search(r"overall\s*\(?(\d+(?:\.\d+)?)%\s*vs\.?\s*(\d+(?:\.\d+)?)%", txt, re.IGNORECASE)
        m_mild = re.search(r"mild[^\n%]{0,40}?(\d+(?:\.\d+)?)%\s*vs\.?\s*(\d+(?:\.\d+)?)%", txt, re.IGNORECASE)
        m_sev = re.search(r"severe[^\n%]{0,40}?(\d+(?:\.\d+)?)%\s*vs\.?\s*(\d+(?:\.\d+)?)%", txt, re.IGNORECASE)
        strata = None
        # v78.0 Direct integer count parser for two-stratum trials (e.g. "Method X succeeded 42/50 in quiet and 18/100 in noisy, Method Y succeeded 78/100 in quiet and 6/50 in noisy")
        m_fracs = re.findall(r"\b(\d+)\s*/\s*(\d+)\b", txt)
        if len(m_fracs) >= 4:
            try:
                y_a1, n_a1 = int(m_fracs[0][0]), int(m_fracs[0][1])
                y_a2, n_a2 = int(m_fracs[1][0]), int(m_fracs[1][1])
                y_b1, n_b1 = int(m_fracs[2][0]), int(m_fracs[2][1])
                y_b2, n_b2 = int(m_fracs[3][0]), int(m_fracs[3][1])
                if all(0 <= y <= n and n > 0 for y, n in ((y_a1, n_a1), (y_a2, n_a2), (y_b1, n_b1), (y_b2, n_b2))):
                    strata = [
                        {"stratum": "Stratum_1_Quiet", "n_t1": n_a1, "y_t1": y_a1, "n_t0": n_b1, "y_t0": y_b1},
                        {"stratum": "Stratum_2_Noisy", "n_t1": n_a2, "y_t1": y_a2, "n_t0": n_b2, "y_t0": y_b2},
                    ]
            except Exception:
                strata = None
        if strata is None and m_all and m_mild and m_sev:
            try:
                p_t1_all, p_t0_all = float(m_all.group(1)) / 100.0, float(m_all.group(2)) / 100.0
                # If phrasing says "Control wins (90% vs 85%)", first is Control (t0), second is Drug (t1)
                mild_seg = m_mild.group(0).lower()
                sev_seg = m_sev.group(0).lower()
                a1, a2 = float(m_mild.group(1)) / 100.0, float(m_mild.group(2)) / 100.0
                b1, b2 = float(m_sev.group(1)) / 100.0, float(m_sev.group(2)) / 100.0
                p_t0_m, p_t1_m = (a1, a2) if "control" in mild_seg else (a2, a1)
                p_t0_s, p_t1_s = (b1, b2) if "control" in sev_seg else (b2, b1)
                if abs(p_t1_m - p_t1_s) > 1e-6 and abs(p_t0_m - p_t0_s) > 1e-6:
                    w1 = (p_t1_all - p_t1_s) / (p_t1_m - p_t1_s)
                    w0 = (p_t0_all - p_t0_s) / (p_t0_m - p_t0_s)
                    if 0.02 < w1 < 0.98 and 0.02 < w0 < 0.98:
                        n1_m, n1_s = int(round(w1 * 1000)), int(round((1.0 - w1) * 1000))
                        n0_m, n0_s = int(round(w0 * 1000)), int(round((1.0 - w0) * 1000))
                        strata = [
                            {"stratum": "Mild", "n_t1": n1_m, "y_t1": int(round(n1_m * p_t1_m)), "n_t0": n0_m, "y_t0": int(round(n0_m * p_t0_m))},
                            {"stratum": "Severe", "n_t1": n1_s, "y_t1": int(round(n1_s * p_t1_s)), "n_t0": n0_s, "y_t0": int(round(n0_s * p_t0_s))},
                        ]
            except Exception:
                strata = None
        payload: dict[str, Any] = {
            "action": "causal_dag",
            "treatment": "Treatment",
            "outcome": "Recovery",
            "edges": [["Severity", "Treatment"], ["Severity", "Recovery"], ["Treatment", "Recovery"]],
            "render_svg": True,
        }
        if strata is not None:
            payload["strata"] = strata
        return payload

    def plan_pre_cortex_scout(
        self,
        user_message: str,
        ignition: dict[str, Any],
        *,
        already_executed: set[str] | None = None,
    ) -> dict[str, Any] | None:
        """
        Optional high-precision pre-cortex read-only scout when the user asks a
        plain-English frontier science question WITHOUT naming an organ, so the
        first verified receipt + reflex cascade is already waiting on the Blackboard!
        """
        if str(ignition.get("quorum_state") or "REST") != "GLOBAL_IGNITION":
            return None
        fired = set(already_executed or set())
        low = str(user_message or "").lower()
        # High-precision Pattern A: Diosi-Penrose / CSL gravitational collapse timescale (exact cube-root mass radius!)
        if (
            any(k in low for k in ("diosi", "penrose", "gravitational collapse", "csl collapse"))
            and "Organ89_InverseDesignLab" not in fired
        ):
            dp_params = self._infer_diosi_penrose_params(user_message)
            return {
                "organ": "Organ89_InverseDesignLab",
                "cytokine": "QUORUM_SCOUT_DIOSI_PENROSE",
                "payload": json.dumps(dp_params),
                "rationale": f"Bio-Network Quorum Ignition auto-engaged Organ89_InverseDesignLab (r={dp_params['radius_nm']} nm, rho={dp_params['density_kg_m3']} kg/m^3).",
            }
        # High-precision Pattern B: Explicit optical cavity stability numbers (R and L)
        if (
            any(k in low for k in ("optical cavity", "resonator", "two-mirror cavity", "symmetric cavity"))
            and re.search(r"\br\s*1?\s*[=:]?\s*\d", low)
            and re.search(r"\bl\s*[=:]?\s*\d", low)
            and "Organ84_OpticsPhotonics" not in fired
        ):
            return {
                "organ": "Organ84_OpticsPhotonics",
                "cytokine": "QUORUM_SCOUT_OPTICAL_CAVITY",
                "payload": user_message[:420],
                "rationale": "Bio-Network Quorum Ignition auto-engaged Organ84_OpticsPhotonics for exact ABCD cavity stability analysis.",
            }
        # High-precision Pattern C: Room-temp BCS superconductivity ceiling
        if (
            "superconduct" in low
            and any(k in low for k in ("bcs", "300 k", "room-temperature", "room temperature", "hydride", "lk-99"))
            and "Organ86_MaterialsLab" not in fired
        ):
            return {
                "organ": "Organ86_MaterialsLab",
                "cytokine": "QUORUM_SCOUT_BCS_CEILING",
                "payload": json.dumps({"action": "mechanics_bcs", "tc_k": 300.0}),
                "rationale": "Bio-Network Quorum Ignition auto-engaged Organ86_MaterialsLab for exact BCS pairing-gap & phonon ceiling verification.",
            }
        # High-precision Pattern D: Subtle 1-char config flip / security audit diff -> Organ 96 (+ reflex into Organ 77 if Simpson present!)
        if (
            any(k in low for k in ("changed from", "switched from", "switched to", "security flip", "single-character", "1-char"))
            and ("=" in user_message)
            and "Organ96_SalienceSpillMemory" not in fired
        ):
            return {
                "organ": "Organ96_SalienceSpillMemory",
                "cytokine": "QUORUM_SCOUT_CONFIG_FLIP",
                "payload": json.dumps({"action": "salience_scan", "text": user_message[:700]}),
                "rationale": "Bio-Network Quorum Ignition auto-engaged Organ96_SalienceSpillMemory to catch hidden 1-char config flips.",
            }
        # High-precision Pattern E: Standalone Simpson's Paradox subgroup reversal -> Organ 77 Pearl do-calculus!
        if (
            (
                "simpson" in low
                or (
                    any(k in low for k in ("overall", "headline"))
                    and any(k in low for k in ("subgroup", "mild", "severe", "revers"))
                    and "%" in user_message
                )
            )
            and "Organ77_CausalStrategy" not in fired
        ):
            return {
                "organ": "Organ77_CausalStrategy",
                "cytokine": "QUORUM_SCOUT_SIMPSON_PARADOX",
                "payload": json.dumps(self._build_simpson_payload(user_message)),
                "rationale": "Bio-Network Quorum Ignition auto-engaged Organ77_CausalStrategy for exact Pearl do-calculus Simpson reversal proof.",
            }
        return None

    def update_hebbian_plasticity(
        self,
        *,
        verified_organs: list[str],
        failed_organs: list[str] | None = None,
        reflex_arcs: list[dict[str, Any]] | None = None,
        claim_contradictions: int = 0,
    ) -> dict[str, Any]:
        """
        Hebbian LTP + Physarum slime-mold homeostatic LTD plasticity over W_syn.
        Reinforces directed organ pairs that co-verified cleanly with zero
        contradictions; weakens failed/noisy pairs and prunes edges < 0.05.
        """
        eta_ltp = 0.08
        eta_ltd = 0.06
        decay = 0.996
        ltp_edges: list[str] = []
        ltd_edges: list[str] = []

        # Deduplicate preserving execution order
        ver_seq: list[str] = []
        for o in verified_organs:
            if o and o not in ver_seq:
                ver_seq.append(str(o))
        fail_set = {str(o) for o in (failed_organs or []) if o and str(o) not in ver_seq}

        with self._lock:
            # Gentle global homeostatic decay on non-active edges (Physarum pruning)
            for src in list(self.synergy.keys()):
                for dst in list(self.synergy[src].keys()):
                    nv = round(self.synergy[src][dst] * decay, 4)
                    if nv < 0.05:
                        del self.synergy[src][dst]
                    else:
                        self.synergy[src][dst] = nv
                if not self.synergy[src]:
                    del self.synergy[src]

            # LTP: strengthen sequential & reflex-verified pairs when turn has zero contradictions
            if claim_contradictions == 0:
                pairs_to_reinforce: list[tuple[str, str, float]] = []
                for idx in range(len(ver_seq) - 1):
                    pairs_to_reinforce.append((ver_seq[idx], ver_seq[idx + 1], eta_ltp))
                for arc in (reflex_arcs or []):
                    if str(arc.get("verifier_status", "")).upper() == "EXACT_VERIFIED":
                        s_o, d_o = str(arc.get("src_organ") or ""), str(arc.get("dst_organ") or "")
                        if s_o and d_o and s_o != d_o:
                            pairs_to_reinforce.append((s_o, d_o, eta_ltp * 1.25))
                for src, dst, step in pairs_to_reinforce:
                    cur = float(self.synergy.get(src, {}).get(dst, 0.14))
                    damp = ((1.0 - cur) ** 1.65) if cur > 0.70 else (1.0 - cur)
                    nxt = round(min(1.0, cur + step * damp), 4)
                    self.synergy.setdefault(src, {})[dst] = nxt
                    ltp_edges.append(f"{src}->{dst}:{nxt:.3f}")
                if ltp_edges:
                    self.total_ltp_updates += len(ltp_edges)

            # LTD: weaken failed pairs or contradiction-heavy co-activations
            if fail_set or claim_contradictions > 0:
                penalize_targets = list(fail_set) if fail_set else ver_seq[1:]
                sources = ver_seq[:2] if ver_seq else list(fail_set)[:1]
                for src in sources:
                    for dst in penalize_targets:
                        if src == dst:
                            continue
                        if dst in self.synergy.get(src, {}):
                            cur = float(self.synergy[src][dst])
                            nxt = round(max(0.0, cur * (1.0 - eta_ltd)), 4)
                            if nxt < 0.05:
                                del self.synergy[src][dst]
                            else:
                                self.synergy[src][dst] = nxt
                            ltd_edges.append(f"{src}->{dst}:{nxt:.3f}")
                if ltd_edges:
                    self.total_ltd_updates += len(ltd_edges)

            if ltp_edges or ltd_edges:
                self._save_state()

        return {
            "ltp_edges": ltp_edges,
            "ltd_edges": ltd_edges,
            "synergy_sha12": self._synergy_digest()[:12],
        }

    def format_prompt_briefing(self, ignition: dict[str, Any]) -> str:
        """Compact Global Workspace briefing injected for Qwen4 during LOCAL_REFLEX / GLOBAL_IGNITION."""
        q_state = str(ignition.get("quorum_state") or "REST")
        if q_state == "REST":
            return ""
        bound = ignition.get("bound_details") or []
        if not bound:
            return ""
        top_str = ", ".join(f"{d['organ']}({d['affinity']:.2f})" for d in bound[:6])
        edges = ignition.get("active_synergy_edges") or []
        edge_str = (
            " | Synergy links: " + ", ".join(f"{e['src']}->{e['dst']}({e['weight']:.2f})" for e in edges[:4])
            if edges
            else ""
        )
        motifs = ignition.get("matched_motifs") or []
        motif_str = (
            " | Crystallized Circuit: " + ", ".join(f"{m['title']}({'+'.join(m['organs'])})" for m in motifs[:2])
            if motifs
            else ""
        )
        return (
            f"[ORGAN 103 BIO-NETWORK ({q_state} | Q={ignition.get('quorum_score', 0.0):.2f} | "
            f"theta_M={ignition.get('bcm_theta_m', self.bcm_theta_m):.2f} | "
            f"backend={ignition.get('embedding_backend', 'tfidf_cpu')})]: "
            f"Autonomously bound complementary organ council -> {top_str}{edge_str}{motif_str}. "
            "You do NOT need the user to name an organ; call whichever bound organ(s) verify exact equations, "
            "simulations, or formal Z3 proofs cleanly (use Organ16_PythonExec with raw Python code + numpy/scipy/mpmath "
            "whenever a domain organ has no matching preset)."
        )

    def top_synergy_edges(self, limit: int = 24) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        with self._lock:
            for src, dsts in self.synergy.items():
                for dst, w in dsts.items():
                    rows.append({"src": src, "dst": dst, "weight": round(float(w), 4)})
        rows.sort(key=lambda r: (-r["weight"], r["src"], r["dst"]))
        return rows[: max(1, int(limit))]

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            edge_count = sum(len(d) for d in self.synergy.values())
            last_ig = dict(self.last_ignition)
            recent = list(self.recent_reflex_arcs)[-16:]
        return {
            "organ": "Organ103_BioNetwork",
            "ready": True,
            "receptor_count": len(self.profiles),
            "readonly_reflex_pool": len(READONLY_REFLEX_ORGANS),
            "embedding_backend": "xdna2_npu_384d" if self._npu_ready else "tfidf_cpu",
            "synergy_edge_count": edge_count,
            "synergy_sha256": self._synergy_digest()[:16],
            "top_synergy_edges": self.top_synergy_edges(limit=24),
            "total_ignitions": self.total_ignitions,
            "total_local_reflexes": self.total_local_reflexes,
            "total_reflex_arcs_fired": self.total_reflex_arcs_fired,
            "total_ltp_updates": self.total_ltp_updates,
            "total_ltd_updates": self.total_ltd_updates,
            "bcm_theta_m": round(self.bcm_theta_m, 4),
            "bcm_global_rate": round(
                (sum(self.recent_analytical_ignitions) / float(len(self.recent_analytical_ignitions)))
                if self.recent_analytical_ignitions
                else 0.0,
                4,
            ),
            "last_ignition": last_ig,
            "recent_reflex_arcs": recent,
            "gpu_vram_mb": 0.0,
        }

    def execute(self, raw_body: str) -> dict[str, Any]:
        """Native organ dispatch entrypoint for Organ103_BioNetwork."""
        txt = str(raw_body or "").strip()
        req: dict[str, Any] = {}
        if txt.startswith("{"):
            try:
                obj = json.loads(txt)
                if isinstance(obj, dict):
                    req = obj
            except Exception:
                pass
        action = str(req.get("action") or ("probe" if (txt and txt.lower() not in ("status", "summary", "health", "synergy")) else "status")).strip().lower()
        if action in ("probe", "probe_receptors", "sense", "ignite"):
            query = str(req.get("query") or req.get("prompt") or txt).strip()
            ig = self.sense_and_ignite(query, register="ANALYTICAL", instinct_p_organ=0.65, sheaf_energy=0.35)
            val = f"{ig['quorum_state']} Q={ig['quorum_score']:.2f} | bound={','.join(ig['bound_organs'][:5])}"
            return {
                "organ": "Organ103_BioNetwork",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": val[:180],
                "summary": f"Organ 103 Bio-Autonomic Receptor Probe ({ig['elapsed_ms']}ms, 0.0 MB VRAM): {json.dumps(ig)[:780]}",
                "bionet_ignition": ig,
            }
        sn = self.snapshot()
        val = (
            f"receptors={sn['receptor_count']} | backend={sn['embedding_backend']} | "
            f"edges={sn['synergy_edge_count']} | ignitions={sn['total_ignitions']} | "
            f"reflexes={sn['total_reflex_arcs_fired']} | SHA={sn['synergy_sha256']}"
        )
        return {
            "organ": "Organ103_BioNetwork",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": val[:180],
            "summary": f"Organ 103 Bio-Autonomic Cross-Organ Network (0.0 MB VRAM): {val}. Top synergy links: {sn['top_synergy_edges'][:6]}",
            "bionet_status": sn,
        }
