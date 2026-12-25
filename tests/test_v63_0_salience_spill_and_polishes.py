"""
SymbioteOS v63.0 Regression & Unit Tests:
Organ 96 Intrinsic Salience & Fail-Closed Spill Memory + Live Session Polishes
(Organ 69 reflective prompt guard, Organ 81 direct tesseract action, Organ 87 svg alias,
Organ 88 underscore normalization, Organ 93 SVG filename echo, and 63.0.0 manifest alignment).

Strictly 0.0 MB GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from symbioteos import __version__
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.organ69_imagine_studio import Organ69ImagineStudio
from symbioteos.core.organ81_sacred_geometry import Organ81SacredGeometry
from symbioteos.core.organ87_vector_studio import Organ87VectorStudio
from symbioteos.core.organ88_neuro_lab import Organ88NeuroLab
from symbioteos.core.organ93_field_pde import Organ93FieldPDE
from symbioteos.core.organ96_salience_spill_memory import Organ96SalienceSpillMemory


def test_organ96_probability_salience_catches_bimodal_fork_and_violation(tmp_path: Path) -> None:
    o96 = Organ96SalienceSpillMemory(media_dir=tmp_path)
    # Token 0: confident boilerplate; Token 1: sharp bimodal fork (0.48 vs 0.48 -> >= vs >);
    # Token 2: violated expectation (model 99% sure of token 0, actual token 3!)
    probs = [
        [0.98, 0.01, 0.005, 0.005],
        [0.48, 0.48, 0.02, 0.02],
        [0.99, 0.004, 0.003, 0.003],
    ]
    targets = [0, 1, 3]
    r = o96.execute(json.dumps({"action": "salience_scan", "probs": probs, "target_ids": targets}))
    assert r["verifier_status"] == "EXACT_VERIFIED"
    sr = r["salience_result"]
    assert 1 in sr["flagged_fork_positions"]
    assert 2 in sr["flagged_violation_positions"]
    assert sr["gpu_vram_mb"] == 0.0


def test_organ96_text_flip_noise_gate_and_fail_closed_bloom_spill(tmp_path: Path) -> None:
    o96 = Organ96SalienceSpillMemory(media_dir=tmp_path)
    base_code = "def check(x):\n    return x >= 80 and True\n"
    mod_code = "def check(x):\n    return x > 80 and False\n"
    r_flip = o96.execute(json.dumps({"action": "salience_scan", "text": base_code, "compare_text": mod_code}))
    assert r_flip["verifier_status"] == "EXACT_VERIFIED"
    flips = r_flip["salience_result"]["logic_or_value_flips"]
    assert any(f["before"] == ">=" and f["after"] == ">" for f in flips)
    assert any(f["before"] == "True" and f["after"] == "False" for f in flips)

    # Random high-entropy bytes should trigger REGIME_3_NOISE_SHED
    rand_txt = "".join(chr(33 + (b % 94)) for b in os.urandom(512))
    r_noise = o96.execute(json.dumps({"action": "salience_scan", "text": rand_txt}))
    assert r_noise["salience_result"]["regime"] == "REGIME_3_NOISE_SHED"

    # Fail-closed 128 B BLAKE2b Bloom spill boundary: evicted symbol MUST escalate, clean symbol must NOT
    r_spill_hit = o96.execute(json.dumps({
        "action": "spill_boundary",
        "budget_bytes": 28515492,
        "entropy_bpb": 1.5,
        "evicted_symbols": ["verify_access", "API_SIGNING_KEY"],
        "query_symbols": ["verify_access"],
    }))
    assert r_spill_hit["verifier_status"] == "EXACT_VERIFIED"
    sd = r_spill_hit["salience_result"]["spill_decision"]
    assert sd["status"] == "CAPACITY_EXCEEDED"
    assert sd["should_escalate_to_ol"] is True
    assert "verify_access" in sd["matched_evicted_symbols"]

    r_audit = o96.execute(json.dumps({
        "action": "memory_audit",
        "context_tokens": 131072,
        "budget_bytes": 28515492,
        "kv_bytes_per_token": 10240,
    }))
    assert r_audit["verifier_status"] == "EXACT_VERIFIED"
    assert r_audit["salience_result"]["compression_ratio_x"] > 45.0
    assert r_audit.get("visual") is not None


def test_v63_live_session_polishes_and_manifest_budget(tmp_path: Path) -> None:
    # 1. Organ 69 reflective/meta prompt guard defers to Qwen4 Hop 1
    assert Organ69ImagineStudio._is_anaphoric_visual_prompt("a unique emergent thought you had") is True
    assert Organ69ImagineStudio._is_anaphoric_visual_prompt("something you would like to design") is True
    assert Organ69ImagineStudio._is_anaphoric_visual_prompt("a glowing supernova in deep space") is False

    # 2. Organ 81 direct action "tesseract" works first-shot
    o81 = Organ81SacredGeometry(media_dir=tmp_path)
    r81 = o81.execute(json.dumps({"action": "tesseract"}))
    assert r81["verifier_status"] == "EXACT_VERIFIED"
    assert r81["geometry_result"]["V"] == 16
    assert r81["geometry_result"]["C"] == 8

    # 3. Organ 87 accepts "svg" alias cleanly
    o87 = Organ87VectorStudio(media_dir=tmp_path)
    r87 = o87.execute(json.dumps({
        "action": "svg",
        "title": "CVD Graphene",
        "stages": [{"name": "Source", "kind": "source", "params": ["CH4"]}, {"name": "STM", "kind": "detector", "params": ["1A"]}],
    }))
    assert r87["verifier_status"] == "EXACT_VERIFIED"

    # 4. Organ 88 normalizes missing underscores ("hodgkinhuxley")
    o88 = Organ88NeuroLab(media_dir=tmp_path)
    r88 = o88.execute(json.dumps({"action": "hodgkinhuxley", "render_svg": False}))
    assert r88["verifier_status"] == "EXACT_VERIFIED"

    # 5. Organ 93 echoes rendered_svg filename cleanly
    o93 = Organ93FieldPDE(media_dir=tmp_path)
    r93 = o93.execute(json.dumps({"action": "schrodinger_2d", "grid_n": 18}))
    assert r93["verifier_status"] == "EXACT_VERIFIED"
    assert "rendered_svg=vec87_phasemap_" in r93["summary"]

    # 6. Manifest version & static prompt budget lock
    assert int(__version__.split(".")[0]) >= 63
    assert len(CORE_STATIC_SYSTEM_PROMPT) / 4.0 <= 800.0
