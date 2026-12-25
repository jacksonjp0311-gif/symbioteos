"""
SymbioteOS v59.0 Unit Tests: Dynamic Vision Fusion (Organ 87 v2 phase maps, nanostructures,
Pareto scorecards, 60fps SMIL physics animations, hybrid Organ69+87 plates), Organ 69 dynamic
composition director, and Organ 70 v4 pure-CPU quantitative visual telemetry critic.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

import numpy as np
from PIL import Image

from symbioteos.core.organ69_imagine_studio import Organ69ImagineStudio
from symbioteos.core.organ70_symbiote_sight import Organ70SymbioteSight
from symbioteos.core.organ87_vector_studio import Organ87VectorStudio


def test_organ87_v2_phase_map_nanostructure_matrix_anim_hybrid(tmp_path: Path):
    vec = Organ87VectorStudio(media_dir=tmp_path)

    # 1. 2D Feasibility Phase Map
    r_pm = vec.execute(json.dumps({
        "action": "phase_map",
        "title": "CSL Collapse vs Pressure Feasibility",
        "x_label": "Radius (nm)",
        "y_label": "log10(P [Pa])",
        "x_vals": [20, 50, 100, 200],
        "y_vals": [-14, -12, -10],
        "grid_feasible": [[0.9, 0.8, 0.7, 0.4], [0.6, 0.5, 0.3, 0.1], [0.2, 0.1, 0.0, 0.0]],
        "optimal_xy": [50, -13],
    }))
    assert r_pm["verifier_status"] == "EXACT_VERIFIED"
    assert "OPTIMAL" in r_pm["visual"]["svg"]

    # 2. Nanostructure Cross-Section
    for preset in ("quantum_dot", "cnt_cage", "mems_casimir", "transmon_chip"):
        rn = vec.execute(json.dumps({"action": "nanostructure", "preset": preset, "annotations": ["Exact CPU vector"]}))
        assert rn["verifier_status"] == "EXACT_VERIFIED"
        assert rn["visual"]["svg"].startswith("<svg ")

    # 3. Comparison Matrix Scorecard
    rm = vec.execute(json.dumps({
        "action": "comparison_matrix",
        "title": "Ion Trap Candidate Scorecard",
        "candidates": [{"name": "Run A (500V)", "q": 3.26, "status": "UNSTABLE"}, {"name": "Run B (61V)", "q": 0.40, "status": "STABLE"}],
        "metrics": ["q", "status"],
    }))
    assert rm["verifier_status"] == "EXACT_VERIFIED"
    assert "Run B (61V)" in rm["visual"]["svg"]

    # 4. 60fps SMIL Physics Animation
    for ap in ("paul_trap_orbit", "wavepacket_tunneling", "hodgkin_huxley_pulse"):
        ra = vec.execute(json.dumps({"action": "physics_anim", "preset": ap}))
        assert ra["verifier_status"] == "EXACT_VERIFIED"
        assert "<animate " in ra["visual"]["svg"]

    # 5. Hybrid Photorealistic + Vector Plate
    rh = vec.execute(json.dumps({
        "action": "hybrid_plate",
        "title": "CKT-2 Hybrid Blueprint",
        "image_url": "/api/media/imagine/sample.png",
        "callouts": [{"label": "VUV Ionizer", "spec": "10.5 eV -> 15N4+"}, {"label": "Paul Trap", "spec": "61.4 V, q=0.40"}],
        "metrics": {"m/z": "60.000", "T_trap": "0.37 K"},
    }))
    assert rh["verifier_status"] == "EXACT_VERIFIED"
    assert "<image href=" in rh["visual"]["svg"] and "61.4 V, q=0.40" in rh["visual"]["svg"]

    # Unknown action rejected
    assert vec.execute(json.dumps({"action": "bogus_vector"}))["verifier_status"] == "EXEC_FAIL"


def test_organ69_dynamic_composition_and_organ70_visual_telemetry(tmp_path: Path):
    # Dynamic composition enriches short creative prompts while preserving text-free hardware hygiene
    dyn = Organ69ImagineStudio._compose_dynamic_prompt("a bioluminescent deep-sea observatory", mode="image")
    assert "multi-plane depth" in dyn.lower() and "volumetric" in dyn.lower()

    sci = Organ69ImagineStudio._compose_dynamic_prompt("technical diagram of a carbon nanotube quantum dot array with labeled components", mode="image")
    assert "no embedded text" in sci.lower()
    assert "technical diagram" not in sci.lower()

    # Organ 70 v4 pure-CPU quantitative visual telemetry
    arr = np.zeros((128, 128, 3), dtype=np.uint8)
    yy, xx = np.mgrid[0:128, 0:128]
    arr[..., 0] = (xx * 2) % 256
    arr[..., 1] = (yy * 2) % 256
    arr[..., 2] = ((xx + yy)) % 256
    img_p = tmp_path / "test_grad.png"
    Image.fromarray(arr).save(img_p)

    vt = Organ70SymbioteSight.compute_visual_telemetry(img_p)
    assert vt["ok"] is True
    assert vt["gpu_vram_mb"] == 0.0
    assert vt["shannon_entropy_bits"] > 4.0
    assert 0.0 <= vt["dynamic_visual_score"] <= 1.0
    assert 0.0 <= vt["baked_text_artifact_risk"] <= 1.0
