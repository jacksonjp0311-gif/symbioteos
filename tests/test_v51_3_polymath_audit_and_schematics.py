"""
SymbioteOS v51.3 Phase 1 Unit & Regression Tests:
  - Organ 69 anaphoric pronoun guard & scientific hardware text-free hygiene
  - Organ 87 Vector Schematic & Scientific Plot Studio (zero garbled diffusion text)
  - Organ 73 ChemLab v2 exotic strained-cage MMFF94 guard, exact IUPAC isotope m/z, bond enthalpy & WKB kinetics
  - Organ 76 Apparatus Physics Conservation-Law Auditor (catching CKT-1 neutral-in-ion-trap & 15N4 m/z=56 vs 60)
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.organ69_imagine_studio import Organ69ImagineStudio
from symbioteos.core.organ73_chemlab import Organ73ChemLab
from symbioteos.core.organ76_formal_code_physics import Organ76FormalCodePhysics
from symbioteos.core.organ87_vector_studio import Organ87VectorStudio


def test_organ69_anaphoric_guard_blocks_blind_hop0_and_keeps_standalone_prompts():
    # Contextual back-references must defer to Qwen4 Hop 1 (not fire blind Hop-0 machinist hands!)
    assert Organ69ImagineStudio.detect_natural_imagine_request("create a picture of this process and equipment") is None
    assert Organ69ImagineStudio.detect_natural_imagine_request("make a picture of that apparatus we just designed") is None
    assert Organ69ImagineStudio.detect_natural_imagine_request("draw a schematic blueprint of the CKT-1 trap") is None
    # Standalone concrete visual prompts still fast-path cleanly
    hit = Organ69ImagineStudio.detect_natural_imagine_request("create a picture of a glowing crimson nebula over snow mountains")
    assert hit is not None
    assert hit["mode"] == "image"
    assert "nebula" in hit["prompt"].lower()


def test_organ69_scientific_hardware_text_hygiene():
    raw_lab = "3D laboratory cutaway of a cryogenic laser ablation vacuum chamber with nitrogen ice pellet"
    hygienic = Organ69ImagineStudio._apply_scientific_prompt_hygiene(raw_lab, mode="image")
    assert "no embedded text" in hygienic.lower()
    assert "no labels" in hygienic.lower()
    # Explicit poster/typography requests must NOT be stripped
    poster = "a retro neon movie poster titled CRYOGENIC LASER TRAP"
    assert Organ69ImagineStudio._apply_scientific_prompt_hygiene(poster, mode="image") == poster


def test_organ87_vector_studio_schematic_and_plot(tmp_path: Path):
    vec = Organ87VectorStudio(media_dir=tmp_path)
    payload = json.dumps({
        "action": "schematic",
        "title": "CKT-1 Fixed Cryogenic Ion Trap Blueprint",
        "subtitle": "15N4+ m/z=60.000 | Ionized Mass Selection -> 0.37 K Superfluid He",
        "stages": [
            {"name": "15N2 Cryo Ice Ablation", "kind": "source", "params": ["355 nm Nd:YAG", "8 K Cu substrate"]},
            {"name": "Gentle Electron Ionizer", "kind": "ionizer", "params": ["Forms 15N4+ (z=+1)"]},
            {"name": "Quadrupole Mass Filter", "kind": "filter", "params": ["Tuned m/z = 60.000", "Rejects 15N2+ (30)"]},
            {"name": "Charged He Nanodroplet", "kind": "trap", "params": ["0.37 K superfluid", "Paul trap q!=0"]},
            {"name": "VUV Reflectron TOF", "kind": "detector", "params": ["Verifies intact m/z=60"]},
        ],
        "flows": ["plume", "15N4+", "m/z=60", "0.37 K"],
        "notes": ["Exact vector SVG typography: zero diffusion text distortion."],
    })
    rcpt = vec.execute(payload)
    assert rcpt["verifier_status"] == "EXACT_VERIFIED"
    svg = rcpt["visual"]["svg"]
    assert svg.startswith("<svg ") and "m/z = 60.000" in svg and "15N4+" in svg
    assert "\u2014" not in svg and "\u2013" not in svg
    assert (tmp_path / rcpt["visual"]["filename"]).is_file()

    plot_rcpt = vec.execute(json.dumps({
        "action": "plot",
        "title": "Arrhenius Half-Life vs Temperature",
        "x_label": "T (K)",
        "y_label": "log10(t_1/2 s)",
        "series": [{"label": "Ea=150 kJ/mol", "x": [10, 77, 150, 300], "y": [768.0, 88.0, 39.0, 13.0]}],
    }))
    assert plot_rcpt["verifier_status"] == "EXACT_VERIFIED"
    assert "<polyline" in plot_rcpt["visual"]["svg"]


def test_organ73_exotic_cage_guard_isotope_mz_and_thermo_kinetics(tmp_path: Path):
    chem = Organ73ChemLab(media_dir=tmp_path)
    # 1. Exotic lowercase Td-N4 cage must trigger out-of-domain MMFF94 & aromatic cage warnings
    n4 = chem.analyze_molecule("n12n3n1n23", compute_3d=True, render_svg=False)
    assert n4["ok"] is True
    assert n4["mmff94_reliable"] is False
    w_all = " ".join(n4["force_field_warnings"])
    assert "FORCE_FIELD_OUT_OF_DOMAIN" in w_all
    assert "EXOTIC_POLYNITROGEN_HEDM" in w_all
    assert "AROMATIC_CAGE_SMILES_WARNING" in w_all

    # Normal drug molecule stays reliable
    asp = chem.analyze_molecule("aspirin", compute_3d=True, render_svg=False)
    assert asp["ok"] is True and asp["mmff94_reliable"] is True and asp["force_field_warnings"] == []

    # 2. Exact IUPAC isotope m/z (15N4+ = 60 vs 14N4+ = 56 vs neutral 15N4)
    iso15 = chem.compute_isotope_mz("15N4+")
    assert iso15["ok"] is True
    assert iso15["nominal_mz"] == 60.0
    assert abs(iso15["mz"] - 59.99989) < 0.001
    assert iso15["can_mass_filter_in_quadrupole"] is True

    iso14 = chem.compute_isotope_mz("14N4+")
    assert iso14["nominal_mz"] == 56.0

    iso_neut = chem.compute_isotope_mz("15N4")
    assert iso_neut["charge"] == 0 and iso_neut["mz"] is None
    assert iso_neut["can_mass_filter_in_quadrupole"] is False
    assert any("NEUTRAL_SPECIES_NO_MZ" in w for w in iso_neut["warnings"])

    # 3. Bond enthalpy & Eyring/WKB kinetics for Td-N4 -> 2 N2
    tk = chem.compute_thermo_kinetics(
        bonds_broken={"N-N": 6},
        bonds_formed={"N#N": 2},
        ea_kj_mol=150.0,
        temperatures_k=[0.37, 10.0, 298.15],
        barrier_width_angstrom=0.8,
        reduced_mass_amu=14.0,
    )
    assert tk["ok"] is True
    assert tk["delta_h_bond_additivity_kj_mol"] == -930.0
    assert len(tk["classical_eyring_grid"]) == 3
    assert tk["wkb_tunneling"]["wkb_action_s"] > 0


def test_organ76_apparatus_physics_auditor_catches_ckt1_bugs_and_passes_fixed_design():
    phys = Organ76FormalCodePhysics()
    # Broken CKT-1 from original chat: neutral 15N4 in quadrupole/Paul trap + wrong m/z=56!
    broken = phys.audit_apparatus_physics({
        "species": "15N4",
        "charge": 0,
        "filter_mz": 56,
        "temperature_k": 0.37,
        "barrier_kj_mol": 150.0,
        "stages": [
            "Pulsed Laser Ablation of 15N2 Ice at 8 K",
            "Supersonic Neon Beam Skimmer",
            "Quadrupole Mass Filter tuned to m/z = 56",
            "Paul Trap with Superfluid He-4 Nanodroplets at 0.37 K",
        ],
    })
    assert broken["apparatus_valid"] is False
    laws = {v["law"] for v in broken["violations"]}
    assert "EM_TRAP_REQUIRES_CHARGE" in laws
    assert "ISOTOPE_MZ_MISMATCH" in laws
    assert broken["exact_checks"]["expected_nominal_mz"] == 60.0

    # Fixed CKT-1: upstream ionizer + 15N4+ at m/z=60
    fixed = phys.audit_apparatus_physics({
        "species": "15N4+",
        "charge": 1,
        "filter_mz": 60,
        "temperature_k": 0.37,
        "barrier_kj_mol": 150.0,
        "stages": [
            "Pulsed Laser Ablation of 15N2 Ice at 8 K",
            "Gentle Electron Impact Ionizer forming 15N4+",
            "Quadrupole Mass Filter tuned to m/z = 60",
            "Paul Trap capturing charged He-4 droplets at 0.37 K",
        ],
    })
    assert fixed["apparatus_valid"] is True
    assert fixed["violations"] == []
    assert any("CRYOGENIC_TUNNELING_REGIME" in w for w in fixed["warnings"])
