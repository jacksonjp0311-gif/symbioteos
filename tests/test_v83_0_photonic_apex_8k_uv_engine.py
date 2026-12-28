"""SymbioteOS v83.0 CPU Verification Suite: Photonic Apex 8K Cartoon+Texture (u+v) Mathematical Engine."""
from __future__ import annotations

import os
import numpy as np

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

import pytest

from symbioteos.core.organ69_imagine_studio import Organ69ImagineStudio
from symbioteos.imagine_engine.canvasdrift import (
    blend_2octave_bandpass_streaming,
    compute_dyadic_quadtree_8k_tiles,
)
from symbioteos.imagine_engine.optics import (
    _osher_rudin_strip_core,
    phase_locked_osher_rudin_8k_extrapolate_streaming,
)


def test_v83_osher_rudin_odd_symmetric_edge_steepening_zero_halo_and_zero_bokeh_noise() -> None:
    # Build a synthetic smooth rising step edge I(x) = 0.2 + 0.6 * sigmoid((x - 64)/2.5)
    h, w = 128, 128
    xs = np.arange(w, dtype=np.float32)
    step_1d = 0.20 + 0.60 / (1.0 + np.exp(-(xs - 64.0) / 2.5))
    img = np.repeat(step_1d[None, :, None], h, axis=0)
    img = np.repeat(img, 3, axis=2)

    out, meta = _osher_rudin_strip_core(img, alpha=0.35, gamma=20.0)
    row_in = img[64, :, 0]
    row_out = out[64, :, 0]
    diff = row_out - row_in

    # Odd-symmetry phase lock proof:
    # 1. Left of edge (low side, x in 59..62) MUST darken (diff <= 0)
    assert float(np.mean(diff[59:63])) < -1e-4
    # 2. Right of edge (high side, x in 66..69) MUST brighten (diff >= 0)
    assert float(np.mean(diff[66:70])) > 1e-4
    # 3. Edge slope at center (x=64) strictly increases (sharper sub-pixel edge!)
    slope_in = float(row_in[66] - row_in[62])
    slope_out = float(row_out[66] - row_out[62])
    assert slope_out > slope_in
    # 4. Local Total-Variation anti-ringing proof: zero halo overshoot above max or below min!
    assert float(np.max(row_out)) <= float(np.max(row_in)) + 1e-6
    assert float(np.min(row_out)) >= float(np.min(row_in)) - 1e-6

    # 5. Pure smooth bokeh / sky gradient MUST receive exact 0.0000 noise gain!
    bokeh = np.linspace(0.30, 0.36, w, dtype=np.float32)[None, :, None]
    bokeh = np.broadcast_to(bokeh, (h, w, 3)).copy()
    bokeh_out, _ = _osher_rudin_strip_core(bokeh, alpha=0.35, gamma=20.0)
    assert float(np.max(np.abs(bokeh_out - bokeh))) == 0.0


def test_v83_streaming_strip_equivalence_matches_full_frame() -> None:
    rng = np.random.default_rng(8301)
    h, w = 256, 192
    img = np.zeros((h, w, 3), dtype=np.float32) + 0.25
    # Add diagonal sharp structure + smooth region
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    diag = 0.50 / (1.0 + np.exp(-((xx - 0.7 * yy + 20.0) / 2.2)))
    img += diag[:, :, None]
    img = np.clip(img + 0.003 * rng.normal(size=img.shape).astype(np.float32), 0.0, 1.0)

    full_out, _ = _osher_rudin_strip_core(img, alpha=0.24, gamma=18.0)
    strip_out, s_meta = phase_locked_osher_rudin_8k_extrapolate_streaming(
        img, alpha=0.24, gamma=18.0, strip_h=64, strip_overlap=48
    )
    assert s_meta["strips"] == 4
    assert s_meta["gpu_vram_mb"] == 0.0
    # Strip seam boundary equivalence < 1e-5 vs full-frame!
    assert float(np.max(np.abs(strip_out - full_out))) < 1e-5


def test_v83_dyadic_quadtree_8k_pruning_saves_86_to_90_pct_compute() -> None:
    # Synthetic 8K-aspect scaled canvas (7680x4320 -> exact 60 tiles at tile_size=1024, overlap=256!)
    # Use a compact 1920x1080 canvas with tile_size=256, overlap=64 -> EXACT 10x6 = 60 tiles at 1/16 RAM!
    h8, w8 = 1080, 1920
    canvas = np.full((h8, w8, 3), 0.18, dtype=np.float32)
    # Place high-frequency focal subject inside one parent 4K box (center-right)
    rng = np.random.default_rng(8302)
    canvas[360:720, 700:1220, :] = np.clip(0.5 + 0.25 * rng.normal(size=(360, 520, 3)), 0.0, 1.0)

    parent_4k_boxes = [(350, 180, 610, 360)]
    qt = compute_dyadic_quadtree_8k_tiles(
        canvas,
        parent_4k_boxes=parent_4k_boxes,
        parent_4k_size=(960, 540),
        tile_size=256,
        overlap=64,
        max_micro_tiles=6,
    )
    assert qt["tiles_total"] == 60
    assert qt["tiles_refined"] <= 6
    assert qt["compute_saved_pct"] >= 90.0
    assert qt["gpu_vram_mb"] == 0.0


def test_v83_2octave_streaming_bandpass_blocks_exposure_drift_under_stress() -> None:
    rng = np.random.default_rng(8303)
    h, w = 512, 768
    base = np.full((h, w, 3), 0.42, dtype=np.float32)
    # Simulate an exposure-drifted refined tile (+0.14 global brightness shift + real crisp micro-texture!)
    box = (128, 128, 384, 384)
    x0, y0, x1, y1 = box
    micro_tex = 0.04 * np.sin(np.arange(x1 - x0, dtype=np.float32)[None, :, None] * 1.3)
    drifted_tile = np.clip(base[y0:y1, x0:x1, :] + 0.14 + micro_tex, 0.0, 1.0)

    fused, meta = blend_2octave_bandpass_streaming(
        base,
        [(box, drifted_tile)],
        lowpass_radius=6,
        feather=48,
        strip_h=256,
    )
    # Global exposure drift of +0.14 MUST be stripped mathematically (< 0.002 drift!)
    assert meta["low_freq_drift"] < 0.002
    assert meta["seamless_verified"] is True
    assert meta["strips"] == 2
    # And the fine micro-texture IS injected inside the tile center!
    assert float(np.std(fused[y0 + 80 : y1 - 80, x0 + 80 : x1 - 80, 0])) > 0.01


def test_v83_organ69_detects_natural_8k_intent() -> None:
    req = Organ69ImagineStudio.detect_natural_imagine_request(
        "Render a native 8K ultra-detailed macro photograph of a translucent bioluminescent glass octopus"
    )
    assert req is not None
    assert req["apex_8k"] is True
    assert req["apex_4k"] is True
