"""
SymbioteOS v55.0 Phase 5 Unit Tests: Cognitive Synthesis, 18-Bridge Isomorphism Atlas,
ProseClaimVerifier v2 (catching CKT-1 / Td-N4 prose slips), and NPU Science Vault Seeding.
"""
from __future__ import annotations

import os

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.organ78_falsification_isomorphism import (
    ISOMORPHISM_ATLAS,
    Organ78FalsificationIsomorphism,
    recommend_polymath_chain,
)
from symbioteos.core.prose_claim_verifier import ProseClaimVerifier
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS, seed_science_vault_into_rag


def test_organ78_18_bridge_atlas_and_chain_planner():
    assert len(ISOMORPHISM_ATLAS) == 18
    org78 = Organ78FalsificationIsomorphism()

    # Cymatics <-> Quantum Orbitals <-> Connectome Harmonics bridge
    hits_wave = org78.find_isomorphisms("chladni spherical harmonic connectome orbital", top_k=3)
    assert any(h["id"] == "iso_helmholtz_cymatics_orbitals_connectome" for h in hits_wave)

    # Genetics GRN <-> Neural Wilson-Cowan <-> Control Hopf bridge
    hits_bio = org78.find_isomorphisms("repressilator wilson-cowan hopf bifurcation", top_k=3)
    assert any(h["id"] == "iso_grn_toggle_wilson_cowan_hopf" for h in hits_bio)

    # Autonomous chain planner for Td-N4 / CKT-1 apparatus design
    ch = recommend_polymath_chain("stabilize Td-N4 and build a cryogenic quadrupole trap apparatus")
    assert ch["chain_name"] == "Molecular_Apparatus_ClosedLoop_Audit"
    assert "Organ73_ChemLab" in ch["organs"]
    assert "Organ76_FormalCodePhysics" in ch["organs"]
    assert "Organ87_VectorStudio" in ch["organs"]


def test_prose_claim_verifier_v2_catches_td_n4_and_ckt1_slips():
    v = ProseClaimVerifier()
    bad_prose = (
        "Td-N4 releases ~250 kJ/mol decomposing into N2. Later it releases ~1570 kJ/mol. "
        "Load the chamber with isotopically pure 15N2 ice and tune the quadrupole mass filter to m/z = 56 "
        "to filter neutral N4 molecules inside the Paul trap."
    )
    res = v.audit_prose(bad_prose)
    assert res["ok"] is False
    kinds = {c["kind"] for c in res["contradictions"]}
    assert "ENERGY_SELF_CONTRADICTION" in kinds
    assert "ISOTOPE_MZ_CONTRADICTION" in kinds
    assert "EM_TRAP_NEUTRAL_VIOLATION" in kinds

    # Clean corrected prose passes with zero contradictions (including prose quoting 56 to fix it to 60!)
    good_prose = (
        "Td-N4 releases ~780 kJ/mol at CCSD(T) level decomposing into 2 N2. "
        "Your filter was set to m/z 56, but 15N4+ has exact m/z 59.9999 (retune quadrupole to m/z 60.000)."
    )
    res_ok = v.audit_prose(good_prose)
    assert res_ok["ok"] is True and res_ok["contradiction_count"] == 0


def test_science_vault_seed_zero_vram():
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 5
    for d in SCIENCE_VAULT_DOCUMENTS:
        assert "\u2014" not in d["text"] and "\u2013" not in d["text"]

    class _DummyRag:
        def __init__(self):
            self.chunks = []
        def ingest_document(self, rel_path, text):
            self.chunks.append({"path": rel_path, "text": text})

    dummy = _DummyRag()
    r1 = seed_science_vault_into_rag(dummy)
    assert r1["ok"] is True and r1["ingested"] == len(SCIENCE_VAULT_DOCUMENTS)
    # Idempotent second call ingests 0 duplicates
    r2 = seed_science_vault_into_rag(dummy)
    assert r2["ingested"] == 0
