"""
SymbioteOS v55.0 Core Module: Authoritative Zero-VRAM Scientific Reference Vault
==================================================================================
Provides compact, verified scientific reference packs (CODATA 2022 constants,
IUPAC nuclide masses, standard bond enthalpies, HEDM CCSD(T) bounds, ion-trap
conservation laws, Chladni/Bessel zeros, Platonic/Archimedean invariants,
biophysical Hodgkin-Huxley/GHK constants, and quantitative genetics laws) for
ingestion into Organ 65 Hybrid RAG (`science_vault` partition, 0.0 MB GPU VRAM).

Strictly 0.0 MB VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

from typing import Any


SCIENCE_VAULT_DOCUMENTS: tuple[dict[str, str], ...] = (
    {
        "id": "codata_2022_constants",
        "path": "science_vault/codata_2022_constants.md",
        "text": (
            "CODATA 2022 Exact Physical Constants: speed of light c = 299792458 m/s (exact), "
            "Planck constant h = 6.62607015e-34 J*s (exact), hbar = 1.054571817e-34 J*s, "
            "elementary charge e = 1.602176634e-19 C (exact), Boltzmann constant k_B = 1.380649e-23 J/K (exact), "
            "Avogadro constant N_A = 6.02214076e23 mol^-1 (exact), molar gas constant R = 8.314462618 J/(mol*K), "
            "Faraday constant F = 96485.33212 C/mol, atomic mass unit 1 u = 1.66053906660e-27 kg, "
            "electron mass m_e = 0.000548579909 u, Bohr radius a_0 = 0.529177210903 A, Rydberg energy 13.605693123 eV."
        ),
    },
    {
        "id": "iupac_isotopes_and_ion_traps",
        "path": "science_vault/iupac_isotopes_and_ion_traps.md",
        "text": (
            "IUPAC Monoisotopic Masses & Ion Optics Laws: 14N = 14.003074 Da, 15N = 15.000109 Da, 12C = 12.000000 Da, "
            "13C = 13.003355 Da, 1H = 1.007825 Da, 2H = 2.014102 Da, 16O = 15.994915 Da, 4He = 4.002603 Da. "
            "Therefore 14N4+ has nominal m/z = 56 (exact 56.0117 Da), whereas 15N4+ has nominal m/z = 60 (exact 59.9999 Da). "
            "EM Trap Conservation Law: quadrupole mass filters, Paul RF ion traps, Penning traps, and electrostatic octupoles "
            "require nonzero electric charge (q != 0); neutral molecules and neutral He droplets feel zero Lorentz force F = q(E + v x B). "
            "Paul trap Mathieu stability requires 0 < q_M < 0.908 at a = 0."
        ),
    },
    {
        "id": "chem_bond_enthalpies_and_hedm",
        "path": "science_vault/chem_bond_enthalpies_and_hedm.md",
        "text": (
            "Mean Bond Dissociation Enthalpies (kJ/mol): N-N = 160, N=N = 418, N#N = 945, C-C = 347, C=C = 614, C#C = 839, "
            "C-H = 413, N-H = 391, O-H = 463, O=O = 498, P-P = 201, P-N = 290. "
            "HEDM Benchmark Td-N4 -> 2 N2: naive bond additivity gives 6*160 - 2*945 = -930 kJ/mol; high-level ab initio CCSD(T) "
            "predicts ~750-800 kJ/mol (~180-190 kcal/mol) exothermic release. Classical force fields (MMFF94/UFF) are unparameterized "
            "for strained poly-nitrogen cages; never cite MMFF94=0.33 kcal/mol as low strain. Cacace et al. (Science 2002) detected "
            "gaseous metastable N4 via NRMS (>1 us lifetime, likely open-chain isomer); Eremets et al. (2004) synthesized cg-N at ~115 GPa."
        ),
    },
    {
        "id": "geometry_cymatics_quantum_bridge",
        "path": "science_vault/geometry_cymatics_quantum_bridge.md",
        "text": (
            "Symmetry, Cymatics & Quantum Mechanics Bridge: Golden ratio phi = (1+sqrt(5))/2 = 1.61803398875, golden angle = 137.507764 deg. "
            "Platonic solids Euler V - E + F = 2: Tetrahedron (4,6,4, T_d order 24, dihedral 70.5288 deg), Cube (8,12,6, O_h order 48), "
            "Octahedron (6,12,8, O_h), Dodecahedron (20,30,12, I_h order 120, dihedral 116.5651 deg), Icosahedron (12,30,20, I_h). "
            "Kirchhoff-Love square Chladni plate eigenfrequency f_{m,n} = (pi/2)*sqrt(D/(rho*h))*((m/L)^2 + (n/L)^2). "
            "3D spherical harmonics Y_l^m(theta, phi) with eigenvalue l(l+1) govern BOTH spherical cymatic standing waves and quantum atomic orbitals."
        ),
    },
    {
        "id": "neuro_and_genetics_reference",
        "path": "science_vault/neuro_and_genetics_reference.md",
        "text": (
            "Biophysical Neuroscience & Quantitative Genetics Reference: Mammalian resting membrane potential via Goldman-Hodgkin-Katz (GHK) "
            "is ~ -70 mV (E_K ~ -89 mV, E_Na ~ +67 mV). Hodgkin-Huxley (1952) squid axon conductances: g_Na = 120, g_K = 36, g_L = 0.3 mS/cm^2. "
            "Hopfield associative memory theoretical capacity is ~0.138*N patterns. Connectome graph Laplacian eigenmodes represent structural brain harmonics. "
            "Hardy-Weinberg equilibrium: p^2 + 2pq + q^2 = 1 (df = 1 chi-square). Wright F_ST = Var(p)/(p_bar*(1-p_bar)). "
            "Breeder equation R = h^2 * S. Molecular evolution dN/dS < 0.8 purifying selection, ~1 neutral, >1.2 positive selection."
        ),
    },
)


def seed_science_vault_into_rag(rag_engine: Any) -> dict[str, Any]:
    """Idempotently ingest authoritative reference packs into Organ 65 Hybrid RAG (0.0 MB VRAM)."""
    if rag_engine is None:
        return {"ok": False, "ingested": 0}
    existing_paths = {str(ch.get("path") or "") for ch in getattr(rag_engine, "chunks", [])}
    added = 0
    for doc in SCIENCE_VAULT_DOCUMENTS:
        if doc["path"] in existing_paths:
            continue
        if hasattr(rag_engine, "ingest_document"):
            try:
                rag_engine.ingest_document(doc["path"], doc["text"])
                added += 1
            except Exception:
                pass
        elif hasattr(rag_engine, "ingest_text"):
            try:
                rag_engine.ingest_text(doc["text"], source_name=doc["path"])
                added += 1
            except Exception:
                pass
    return {"ok": True, "ingested": added, "total_vault_docs": len(SCIENCE_VAULT_DOCUMENTS)}
