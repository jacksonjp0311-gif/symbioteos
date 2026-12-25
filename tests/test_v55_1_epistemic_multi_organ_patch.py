"""
SymbioteOS v55.1 Live-Audit Patch Unit Tests:
  1. Organ 87 Vector Studio rejects empty placeholder schematics (EXEC_FAIL) and accepts stage aliases
  2. Organ 86 Materials Lab routes phononic/BCS/stress aliases cleanly and rejects unknown actions (no silent graphene fallback)
  3. Organ 51 Cymatics v2 schema exposed in DynamicOrganSchemaRouter + multi-organ force note
  4. Organ 69 scientific hardware prompt hygiene strips conflicting diagram/label triggers
  5. ProseClaimVerifier Check #9 does not false-flag honest refutations of neutral EM trapping
  6. ProseClaimVerifier Check #10 catches unexecuted-organ verification claims (closing the Verification Halo Effect)
  7. Law 35 explicit named organ detection recognizes 'with Organ82_PhysicsLab' & passes typed schemas to MTI
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.cognitive_bus_64d import DynamicOrganSchemaRouter
from symbioteos.core.law35_mti_interruption import (
    build_mti_extraction_messages,
    detect_explicit_named_organ,
)
from symbioteos.core.organ69_imagine_studio import Organ69ImagineStudio
from symbioteos.core.organ86_materials_lab import Organ86MaterialsLab
from symbioteos.core.organ87_vector_studio import Organ87VectorStudio
from symbioteos.core.prose_claim_verifier import ProseClaimVerifier


def test_organ87_rejects_empty_placeholder_and_accepts_aliases(tmp_path: Path):
    vec = Organ87VectorStudio(media_dir=tmp_path)
    # Missing stages[] must return EXEC_FAIL instead of rendering dummy placeholder boxes!
    bad = vec.execute(json.dumps({"action": "schematic", "title": "Empty Test Device"}))
    assert bad["verifier_status"] == "EXEC_FAIL"
    assert "stages[]" in bad["summary"]

    # Alias key `components` with plain strings and dicts must render real SVG cards
    good = vec.execute(json.dumps({
        "action": "schematic",
        "title": "Evanescent Qubit Transducer",
        "components": [
            {"title": "Nb Superconducting Cavity", "details": "6 GHz, 20 mK"},
            "10 nm Vacuum Evanescent Gap",
            {"label": "GaAs Double Quantum Well", "specs": ["V0=250 meV", "L=10 nm"]},
        ],
    }))
    assert good["verifier_status"] == "EXACT_VERIFIED"
    svg = good["visual"]["svg"]
    assert "Nb Superconducting" in svg and "Cavity" in svg
    assert "10 nm Vacuum Evanescent" in svg
    assert "GaAs Double Quantum" in svg
    assert "Specify stages[]" not in svg


def test_organ86_routes_phononic_aliases_and_rejects_unknown_actions(tmp_path: Path):
    mat = Organ86MaterialsLab(media_dir=tmp_path)
    r_ph = mat.execute(json.dumps({"action": "phononic_crystal_bandgap", "tc_k": 9.25, "m1_amu": 12.0, "m2_amu": 28.0}))
    assert r_ph["verifier_status"] == "EXACT_VERIFIED"
    assert r_ph["materials_result"]["action"] == "mechanics_bcs"
    assert r_ph["materials_result"]["phononic_gap_width_thz"] > 0

    # Truly unknown action must return EXEC_FAIL instead of silently returning graphene!
    r_unk = mat.execute(json.dumps({"action": "quantum_gravity_warp_core"}))
    assert r_unk["verifier_status"] == "EXEC_FAIL"
    assert "mechanics_bcs" in r_unk["summary"]


def test_organ51_v2_schema_and_multi_organ_force_note():
    diet = DynamicOrganSchemaRouter.select_schemas(
        "Run Organ81_SacredGeometry Penrose tiling, Organ86_MaterialsLab mechanics_bcs, Organ84_OpticsPhotonics, and Organ51_Cymatics square plate.",
        prompt_domain="SCIENCE",
    )
    assert "Organ51_Cymatics" in diet["forced_tools"]
    assert "Organ81_SacredGeometry" in diet["forced_tools"]
    assert "Organ86_MaterialsLab" in diet["forced_tools"]
    assert "Organ84_OpticsPhotonics" in diet["forced_tools"]
    assert "square_chladni" in diet["schema_block"]
    assert "spherical_harmonic" in diet["schema_block"]
    assert "ZERO draft prose before the tag" in diet["schema_block"]


def test_organ69_strips_diagram_and_label_triggers():
    raw = "A technical diagram of the pyrolytic chamber, ionization zone, quadrupole, and reflectron TOF detector with labeled components"
    out = Organ69ImagineStudio._apply_scientific_prompt_hygiene(raw, mode="image")
    low = out.lower()
    assert "technical diagram" not in low
    assert "labeled components" not in low
    assert "photorealistic 3d studio hardware cutaway" in low
    assert "no embedded text" in low


def test_prose_verifier_check9_refutation_and_check10_unexecuted_organ_lock():
    # Honest refutation of neutral EM trapping must NOT false-flag Check #9!
    honest_refutation = (
        "FATAL FLAW 1: Neutral 15N4 molecules cannot be mass-selected in a quadrupole mass filter "
        "or confined in a Paul trap. With z = 0 the electric field exerts zero force, so neutral molecules "
        "require prior ionization before EM trapping."
    )
    a_ok = ProseClaimVerifier.audit_prose(honest_refutation, executed_organs={"Organ73_ChemLab", "Organ82_PhysicsLab"})
    assert a_ok["ok"] is True

    # Naive proposal claiming neutral N4 is trapped MUST still trigger Check #9
    bad_proposal = (
        "Step 3: Filter neutral N4 molecules inside a quadrupole mass filter and confine them in a Paul trap."
    )
    a_bad = ProseClaimVerifier.audit_prose(bad_proposal)
    assert any(c["kind"] == "EM_TRAP_NEUTRAL_VIOLATION" for c in a_bad["contradictions"])

    # Check #10: Claiming Organ 75 / Organ 84 verified equations when only Organ 78 executed MUST be caught!
    halo_prose = (
        "Three Verified Core Equations\n"
        "1. Quantum Tunneling Transmission (Organ 75, QuantumLab)\n"
        "T(E) = 1e-46.\n"
        "2. Evanescent Optical Decay (Organ 84, OpticsPhotonics)\n"
        "Verified by Organ 86 that BCS gap is 1.43 meV.\n"
        "3. The Isomorphism (Organ 78, sealed this turn)\n"
    )
    a_halo = ProseClaimVerifier.audit_prose(halo_prose, executed_organs={"Organ78_FalsificationIsomorphism"})
    unexec = [c for c in a_halo["contradictions"] if c["kind"] == "UNEXECUTED_ORGAN_CLAIM"]
    flagged_text = " ".join(c["detail"] for c in unexec)
    assert "Organ 75" in flagged_text
    assert "Organ 84" in flagged_text
    assert "Organ 86" in flagged_text
    assert "Organ 78" not in flagged_text

    # Explicitly disclaiming an unexecuted organ must NOT trigger Check #10
    honest_skip = "I did not invoke Organ 51 because it was not run, and Organ 86 returned a schema mismatch."
    a_skip = ProseClaimVerifier.audit_prose(honest_skip, executed_organs={"Organ81_SacredGeometry"})
    assert not any(c["kind"] == "UNEXECUTED_ORGAN_CLAIM" for c in a_skip["contradictions"])


def test_law35_named_organ_with_preposition_and_mti_schema_injection():
    hit = detect_explicit_named_organ(
        "Check this high-efficiency laser-trap proposal with Organ82_PhysicsLab and Organ84_OpticsPhotonics before I build it."
    )
    assert hit is not None
    assert hit[0] == "Organ82_PhysicsLab"

    msgs = build_mti_extraction_messages(
        "Check Paul trap with Organ82_PhysicsLab",
        "computing mathieu q...",
        {"token_idx": 120, "peak_h_bits": 2.1},
        forced_schema_block='- `<organ_call name="Organ82_PhysicsLab">{"action":"em_ion_optics"}</organ_call>`',
    )
    assert "Organ82_PhysicsLab" in msgs[0]["content"]
    assert "PREFER invoking the matching typed organ" in msgs[0]["content"]
