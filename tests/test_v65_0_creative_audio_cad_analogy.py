"""Unit tests for SymbioteOS v65.0: 101 Organs (Organ 98, 99, 100, 101) & Architecture Invariants (0.0 MB VRAM)."""
from __future__ import annotations

import json
import tempfile
import wave
from pathlib import Path

import symbioteos
from symbioteos.core.cognitive_bus_64d import BUILTIN_TOOL_SCHEMAS, CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.organ98_divergent_synthesis import CLICHE_PENALTY_TERMS, Organ98DivergentSynthesis
from symbioteos.core.organ99_acoustic_synth import Organ99AcousticSynthLab
from symbioteos.core.organ100_spatial_cad import Organ100SpatialCADLab
from symbioteos.core.organ101_analogical_isomorphism import Organ101AnalogicalIsomorphism


def test_organ98_anti_cliche_and_jargon_pun_neutralizer() -> None:
    o98 = Organ98DivergentSynthesis()
    tr = o98.translate_visual_prompt("A glowing (5,5) armchair SWCNT floating inside a Paul trap cathedral")
    assert tr["ok"] is True
    assert tr["gpu_vram_mb"] == 0.0
    low = tr["translated_prompt"].lower()
    assert "armchair" not in low
    assert "cathedral" not in low
    assert "hexagonal" in low or "graphene" in low
    assert "hyperbolic" in low
    assert len(tr["puns_neutralized"]) >= 2

    plan = o98.generate_batch_plan(count=8, theme="quantum resonance")
    assert plan["ok"] is True
    assert plan["count"] == 8
    assert plan["unique_media_used"] == 8
    assert plan["diversity_score"] == 1.0
    assert plan["cliche_hits_remaining"] == 0
    for item in plan["items"]:
        for c in CLICHE_PENALTY_TERMS:
            assert c not in item["prompt"].lower()


def test_organ99_acoustic_synth_writes_valid_wav_and_svg() -> None:
    with tempfile.TemporaryDirectory() as td:
        o99 = Organ99AcousticSynthLab(media_dir=Path(td))
        for act in (
            "chladni_chord",
            "kuramoto_sonify",
            "lattice_aliasing_listen",
            "gravitational_chirp",
            "lorenz_synth",
        ):
            r = o99.synthesize(action=act, duration_s=1.0, render_svg=True)
            assert r["ok"] is True, f"{act} failed: {r}"
            assert r["gpu_vram_mb"] == 0.0
            assert r["audio"] is not None
            wav_p = Path(td) / r["audio"]["filename"]
            assert wav_p.is_file()
            with wave.open(str(wav_p), "rb") as wf:
                assert wf.getnchannels() == 1
                assert wf.getsampwidth() == 2
                assert wf.getframerate() == 44100
                assert wf.getnframes() == 44100
            assert r["visual"] is not None
            assert (Path(td) / r["visual"]["filename"]).is_file()
            if act == "kuramoto_sonify":
                assert r["physics"]["R_final"] > r["physics"]["R_initial"]


def test_organ100_spatial_cad_exports_watertight_stl_obj_svg() -> None:
    with tempfile.TemporaryDirectory() as td:
        o100 = Organ100SpatialCADLab(media_dir=Path(td))
        for shape in ("tetrahedron", "cube", "octahedron", "icosahedron"):
            r = o100.build_mesh(preset="platonic_solid", shape=shape, render_svg=True)
            assert r["ok"] is True
            assert r["gpu_vram_mb"] == 0.0
            c = r["cad"]
            assert c["watertight_manifold"] is True
            assert c["euler_characteristic"] == 2
            assert c["volume_mm3"] > 0.0
            stl_p = Path(td) / c["stl_filename"]
            obj_p = Path(td) / c["obj_filename"]
            assert stl_p.is_file() and stl_p.read_text(encoding="utf-8").startswith("solid ")
            assert obj_p.is_file() and "v " in obj_p.read_text(encoding="utf-8")
            assert r["visual"] is not None and (Path(td) / r["visual"]["filename"]).is_file()

        for preset in ("chladni_3d_plate", "swcnt_cage", "optical_cavity", "tesseract_proj"):
            r = o100.build_mesh(preset=preset, render_svg=True)
            assert r["ok"] is True
            assert r["cad"]["watertight_manifold"] is True
            assert r["cad"]["faces_count"] > 20
            if preset == "chladni_3d_plate":
                assert r["cad"]["euler_characteristic"] == 2


def test_organ101_analogical_isomorphism_maps_and_bounds() -> None:
    o101 = Organ101AnalogicalIsomorphism()
    r = o101.map_analogy(query="4-bit polar quantization aliasing compared to Penrose quasicrystals")
    assert r["ok"] is True
    assert r["gpu_vram_mb"] == 0.0
    assert r["signature_id"] == "periodic_aliasing"
    assert len(r["correspondence_table"]) == 4
    assert len(r["falsifiable_hypotheses"]) == 3
    assert len(r["breakdown_boundaries"]) >= 1

    rcpt = o101.execute(json.dumps({"action": "list_signatures"}))
    assert rcpt["verifier_status"] == "EXACT_VERIFIED"
    assert len(rcpt["analogy_result"]["signatures"]) == 8


def test_v65_manifest_prompt_budget_and_portal_invariants() -> None:
    major = int(str(symbioteos.__version__).split(".")[0])
    assert major >= 65
    approx_tokens = len(CORE_STATIC_SYSTEM_PROMPT.split()) * 1.35
    assert approx_tokens <= 800, f"CORE_STATIC_SYSTEM_PROMPT bloated: {approx_tokens:.1f}"
    assert "SymbioteOS v6" in CORE_STATIC_SYSTEM_PROMPT
    names = {e.name for e in BUILTIN_TOOL_SCHEMAS}
    for req in (
        "Organ98_DivergentSynthesis",
        "Organ99_AcousticSynthLab",
        "Organ100_SpatialCADLab",
        "Organ101_AnalogicalIsomorphism",
    ):
        assert req in names
    idx_lines = Path("symbioteos/portal/index.html").read_text(encoding="utf-8").splitlines()
    assert len(idx_lines) < 1000, f"index.html line count exceeded 1000: {len(idx_lines)}"
