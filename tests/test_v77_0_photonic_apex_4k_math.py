"""
SymbioteOS v77.0 Verification Suite: Photonic Apex 4K Mathematical Engine
=========================================================================
Pure-CPU verification (0.0 MB GPU VRAM, strictly zero AI dashes):
  1. Information-Theoretic Sparse 4K Salience & Spectral-Deficit Scorer:
     skips flat bokeh/sky tiles (saving >= 50% GPU compute) and strictly ranks
     textured focal tiles ahead of smooth background tiles.
  2. Burt-Adelson Laplacian-Pyramid Bandpass Zero-Seam Fusion:
     preserves low-frequency illumination/color identically even when refined
     tiles carry synthetic exposure drift (+0.18 brightness offset!), while
     injecting crisp high-frequency micro-texture with H^1_seam < 0.05.
  3. Anisotropic Structure-Tensor SPA-v3:
     zero noise amplification on flat bokeh/smooth patches, positive directional
     edge clarity boost on real physical high-contrast edges.
  4. Natural 4K intent detection & pipeline wiring (`apex_4k`, `spectrum`, `res_2s`).
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.organ69_imagine_studio import Organ69ImagineStudio
from symbioteos.imagine_engine.canvasdrift import (
    blend_tiles_laplacian_bandpass,
    compute_tile_salience_scores,
    make_tile_grid,
)
from symbioteos.imagine_engine.optics import anisotropic_structure_tensor_spa_v3, apply_optics_rgb

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_v77_sparse_4k_salience_skips_smooth_bokeh_and_selects_focal_tiles() -> None:
    # Construct a synthetic 1024x1024 scene: mostly smooth sky/bokeh with a sharp textured
    # subject strictly inside the center-right quadrant (512..896, 256..768)
    h, w = 1024, 1024
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # Smooth gradient bokeh background
    img = np.stack([
        0.18 + 0.12 * (xx / w),
        0.22 + 0.10 * (yy / h),
        0.30 + 0.08 * (1.0 - xx / w),
    ], axis=2).astype(np.float32)

    # High-frequency textured focal subject in right-middle region
    subj_mask = (xx >= 540) & (xx <= 920) & (yy >= 300) & (yy <= 740)
    tex = 0.25 * np.sin(xx * 0.45) * np.cos(yy * 0.37) + 0.18 * np.sin((xx + yy) * 0.85)
    for c in range(3):
        img[:, :, c] = np.where(subj_mask, np.clip(0.50 + tex, 0.0, 1.0), img[:, :, c])

    tiles = make_tile_grid(w, h, tile_size=384, overlap=64)
    assert len(tiles) >= 9

    res = compute_tile_salience_scores(img, tiles, max_focal_tiles=3, min_salience_ratio=0.35)
    assert res["tiles_total"] == len(tiles)
    assert 1 <= res["tiles_refined"] <= 3
    assert res["tiles_skipped_bokeh"] >= len(tiles) - 3
    assert res["compute_saved_pct"] >= 60.0

    # Every selected tile MUST intersect the focal subject region (zero pure-bokeh corner tiles!)
    for idx in res["selected_indices"]:
        x0, y0, x1, y1 = tiles[idx]
        inter_x = max(0, min(x1, 920) - max(x0, 540))
        inter_y = max(0, min(y1, 740) - max(y0, 300))
        assert inter_x > 0 and inter_y > 0, f"Selected tile {tiles[idx]} missed focal subject!"


def test_v77_laplacian_bandpass_fusion_zero_exposure_drift_and_seamless() -> None:
    h, w = 512, 512
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    base = np.stack([
        0.40 + 0.12 * np.sin(xx * 0.02),
        0.42 + 0.10 * np.cos(yy * 0.02),
        0.45 + 0.08 * np.sin((xx + yy) * 0.015),
    ], axis=2).astype(np.float32)

    # Simulate a sparse center focal tile (128..384, 128..384) that adds genuine fine micro-texture
    # PLUS a severe +0.18 global brightness/color exposure drift that raw RGB blending would leak!
    box = (128, 128, 384, 384)
    x0, y0, x1, y1 = box
    tx, ty = np.meshgrid(np.arange(x1 - x0, dtype=np.float32), np.arange(y1 - y0, dtype=np.float32))
    micro_tex = (0.06 * np.sin(tx * 1.1) * np.cos(ty * 0.9))[:, :, None]
    drifted_tile = np.clip(base[y0:y1, x0:x1, :] + 0.18 + micro_tex, 0.0, 1.0)

    fused, audit = blend_tiles_laplacian_bandpass(base, [(box, drifted_tile)], feather=48, lowpass_radius=12)

    # 1. Low-frequency drift MUST remain tiny (< 0.015 despite +0.18 tile exposure shift!)
    assert audit["fusion_mode"] == "laplacian_bandpass_v77"
    assert audit["low_freq_drift"] < 0.015, f"Low-freq drift leaked: {audit['low_freq_drift']}"
    assert audit["seamless_verified"] is True

    # 2. Mean luminance across the refined interior stays locked to base (not +0.18 brighter!)
    mean_shift = abs(float(np.mean(fused[176:336, 176:336])) - float(np.mean(base[176:336, 176:336])))
    assert mean_shift < 0.02

    # 3. High-frequency detail WAS genuinely transferred into the focal tile interior!
    base_hf = float(np.std(np.diff(base[192:320, 192:320, 0], axis=1)))
    fused_hf = float(np.std(np.diff(fused[192:320, 192:320, 0], axis=1)))
    assert fused_hf > base_hf * 2.5


def test_v77_anisotropic_structure_tensor_spa_v3_gates_flat_vs_edge() -> None:
    h, w = 256, 256
    # Left half: flat smooth bokeh with tiny faint sensor ripple; Right half: crisp physical edge step
    img = np.full((h, w, 3), 0.35, dtype=np.float32)
    rng = np.random.default_rng(7701)
    img[:, :120, :] += rng.normal(0.0, 0.002, size=(h, 120, 3)).astype(np.float32)
    img[:, 160:, :] = 0.72
    # Smooth 2px transition across edge at x=160
    img[:, 159, :] = 0.48
    img[:, 160, :] = 0.60
    img = np.clip(img, 0.0, 1.0)

    out = anisotropic_structure_tensor_spa_v3(img, strength=0.28, edge_tau=0.025)
    # 1. Flat bokeh patch (x in 16..104) stays almost untouched (zero noise amplification!)
    flat_diff = float(np.mean(np.abs(out[16:-16, 16:104, :] - img[16:-16, 16:104, :])))
    assert flat_diff < 0.001, f"SPA-v3 amplified noise in flat bokeh: {flat_diff}"

    # 2. Real high-contrast edge gradient at x=159..161 increases cleanly
    edge_before = float(np.mean(np.abs(img[16:-16, 161, 0] - img[16:-16, 158, 0])))
    edge_after = float(np.mean(np.abs(out[16:-16, 161, 0] - out[16:-16, 158, 0])))
    assert edge_after > edge_before

    # 3. Full apply_optics_rgb pipeline executes cleanly with SPA-v3 active
    graded = apply_optics_rgb(img, preset="cinema_35mm", seed=42, spa_override=0.14)
    assert graded.shape == img.shape and float(np.min(graded)) >= 0.0 and float(np.max(graded)) <= 1.0


def test_v77_4k_natural_intent_and_zero_ai_dashes() -> None:
    r4k = Organ69ImagineStudio.detect_natural_imagine_request("Create a 4K photograph of an ancient moss-covered stone observatory under emerald aurora")
    assert r4k is not None and r4k.get("apex_4k") is True

    r4k_batch = Organ69ImagineStudio.detect_natural_imagine_request("Create three 4K photographs of deep-sea bioluminescent canyons")
    assert r4k_batch is not None and r4k_batch.get("count") == 3 and r4k_batch.get("apex_4k") is True

    for rel in (
        "symbioteos/imagine_engine/canvasdrift.py",
        "symbioteos/imagine_engine/optics.py",
        "symbioteos/imagine_engine/pipeline.py",
        "symbioteos/core/organ69_imagine_studio.py",
    ):
        txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash found in {rel}"
        assert ("&" + "mdash;") not in txt and ("&" + "ndash;") not in txt, f"HTML dash found in {rel}"
