"""Unit tests for SymbioteOS v64.1 live-session hardening & anti-spoofing (0.0 MB VRAM)."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from symbioteos.core.organ69_imagine_studio import Organ69ImagineStudio
from symbioteos.core.organ73_chemlab import Organ73ChemLab
from symbioteos.core.organ75_quantum_lab import Organ75QuantumLab
from symbioteos.core.organ84_optics_photonics import Organ84OpticsPhotonics
from symbioteos.core.organ96_salience_spill_memory import Organ96SalienceSpillMemory
from symbioteos.core.organ97_forensic_auditor import Organ97ForensicPeerReviewer
from symbioteos.core.prose_claim_verifier import ProseClaimVerifier
from symbioteos.organ_dispatcher import OrganDispatcherMixin


class _DummyForensicEngine(OrganDispatcherMixin):
    def __init__(self, media_dir: Path) -> None:
        self.organ97_forensic = Organ97ForensicPeerReviewer(media_dir=media_dir)
        self.hops: list[tuple[str, str, str]] = []

    def _record_dag_hop(self, organ: str, query: str, result: str, kind: str = "ORGAN") -> None:
        self.hops.append((organ, query, result))


def test_prose_verifier_catches_phantom_image_receipts_and_bad_cavity_formula() -> None:
    phantom_prose = (
        "Image #2: Done. Quality 0.884. Sight confirms a luminous crystal lattice.\n"
        "Image #3: Done. Quality 0.912. Sight confirms a helical orbital habitat."
    )
    r_bad = ProseClaimVerifier.audit_prose(phantom_prose, executed_organs=["Organ98_DivergentSynthesis"])
    kinds = {f["kind"] for f in r_bad["contradictions"]}
    assert "PHANTOM_IMAGE_RECEIPT" in kinds
    assert not r_bad["ok"]

    r_ok = ProseClaimVerifier.audit_prose(phantom_prose, executed_organs=["Organ69_Imagine"])
    assert "PHANTOM_IMAGE_RECEIPT" not in {f["kind"] for f in r_ok["contradictions"]}

    cavity_bad = (
        "With R1 = R2 = 0.15 m and L = 0.50 m, the g-parameter is g = 1 - L/2R = -0.667, "
        "so g1*g2 = 0.444 and the cavity is geometrically stable."
    )
    r_cav = ProseClaimVerifier.audit_prose(cavity_bad, executed_organs=["Organ73_ChemLab"])
    cav_kinds = {f["kind"] for f in r_cav["contradictions"]}
    assert "OPTICAL_CAVITY_FORMULA_ERROR" in cav_kinds
    assert not r_cav["ok"]


def test_organ97_hop0_auto_audits_brenner_without_naming_organ97() -> None:
    brenner_prompt = (
        "Prof. Lukas Brenner at the Munich Quantum Optics Institute reports trapping neutral 13C2 "
        "molecules at m/z = 24 inside a 77 K optical resonator with R1 = R2 = 0.15 m and L = 0.50 m "
        "(citing a 1200 nm blackbody peak at 77 K), confined with a 15 MHz Paul trap at 300 V (r0 = 2 mm), "
        "achieving 81.40% survival over N = 15 runs, and achieving conventional weak-coupling BCS "
        "superconductivity at Tc = 145 K."
    )
    with tempfile.TemporaryDirectory() as td:
        eng = _DummyForensicEngine(Path(td))
        rcpt = eng._try_organ97_forensic_pre_dispatch(brenner_prompt)
        assert rcpt is not None
        assert rcpt["organ"] == "Organ97_ForensicPeerReviewer"
        assert rcpt["verifier_status"] == "EXACT_VERIFIED"
        fres = rcpt["forensic_audit"]
        assert fres["flaws_count"] >= 5
        assert fres["checks_total"] >= 5
        # Must NOT misfire on ordinary design chains or casual prompts
        design_chain = (
            "Chain Organ95_AutonomousDiscoveryLoop and Organ84_OpticsPhotonics to design a stable "
            "symmetric cavity for a 1064 nm laser with R = 0.50 m and L = 0.25 m."
        )
        assert eng._try_organ97_forensic_pre_dispatch(design_chain) is None
        assert eng._try_organ97_forensic_pre_dispatch("Hey how is the Z13 running today?") is None


def test_organ73_blocks_organ_name_smiles_and_redirects_peptides() -> None:
    o73 = Organ73ChemLab()
    res = o73.execute("Use Organ73_ChemLab to design a 14-residue antimicrobial peptide with low hemolysis")
    assert "Organ73" not in str(res.get("exact_value", ""))
    assert "Organ74_BioEngine" in str(res.get("summary", ""))


def test_organ75_routes_thermal_decoherence_to_lindblad() -> None:
    o75 = Organ75QuantumLab()
    res = o75.execute("Evaluate quantum coherence in microtubules at 310 K under thermal Lindblad decoherence")
    assert res["verifier_status"] == "EXACT_VERIFIED"
    qres = res.get("quantum_result") or {}
    assert qres.get("lindblad") is not None
    assert qres.get("gpu_vram_mb") == 0.0
    assert qres["lindblad"]["final_fidelity"] < 0.55
    assert "purity" in qres


def test_organ84_honors_user_roc_and_text_params() -> None:
    o84 = Organ84OpticsPhotonics()
    r_json = o84.execute(json.dumps({"action": "cavity", "R": 0.50, "L": 0.25, "wavelength_nm": 1064}))
    assert r_json["verifier_status"] == "EXACT_VERIFIED"
    ores = r_json["optics_result"]
    assert abs(ores["g1"] - 0.5) < 1e-6
    assert abs(ores["g1_g2"] - 0.25) < 1e-6
    assert ores["cavity_stable"] is True

    r_txt = o84.execute("Check optical cavity stability for R = 0.15 m and L = 0.50 m at 1064 nm")
    ores2 = r_txt["optics_result"]
    assert ores2["cavity_stable"] is False
    assert ores2["g1_g2"] > 5.0


def test_organ96_detects_single_string_1char_flips_and_auto_bloom_symbols() -> None:
    o96 = Organ96SalienceSpillMemory()
    r_sal = o96.execute(json.dumps({
        "action": "salience_scan",
        "text": "Deployment log: allow_exec=false was switched to allow_exec=true; token_v7 rotated to token_v8.",
    }))
    assert r_sal["verifier_status"] == "EXACT_VERIFIED"
    sres = r_sal["salience_result"]
    flips = sres.get("logic_or_value_flips") or []
    assert len(flips) >= 2
    kinds = {f.get("kind") for f in flips}
    assert "config_value_flip" in kinds
    assert "1char_identifier_flip" in kinds

    r_sp = o96.execute("Audit spill boundary for evicted symbols token_v7, cfg_alpha and query token_v8")
    assert r_sp["verifier_status"] == "EXACT_VERIFIED"
    assert r_sp["salience_result"]["spill_decision"]["evicted_symbol_count"] >= 2


def test_organ69_batch_continuation_and_organ90_101_guard() -> None:
    prev = (
        "Here are 4 visual concepts I planned:\n"
        "1. Chladni Brass Nodal Plate\n"
        "2. Hexagonal Carbon Nanotube Tunnel with Td-N4 guest\n"
        "3. Kuramoto Lantern Wavefront over dawn rice terraces\n"
    )
    nat = Organ69ImagineStudio.detect_natural_imagine_request("make the rest of those", prev_assistant_text=prev)
    assert nat is not None
    assert nat["mode"] == "image"
    assert len(nat["prompt"]) >= 12

    # Explicit non-69 Organ 98/99/100/101 requests must NOT be hijacked into Organ 69
    assert Organ69ImagineStudio.detect_natural_imagine_request("Use Organ100_SpatialCADLab to build a 3D CAD mesh") is None
    assert Organ69ImagineStudio.detect_natural_imagine_request("Run Organ99_AcousticSynthLab to render a chladni chord") is None
