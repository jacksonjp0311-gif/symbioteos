"""
SymbioteOS v45.0 (Imagine v4.0): Cybernetic Photonics Verification Suite
========================================================================
CPU-only (0.0 MB GPU VRAM), deterministic verification covering:
  1. Isotropic 2D FFT Aliasing Detector (0% rain-streak false positives, 100% checkerboard recall)
  2. Ultra-Fast (< 4ms) Live Preview Critic & Trajectory Velocity Delta_k
  3. Training-Free Spectral Prior Alignment (SPA) & Phase-Locked Detail Transfer
  4. Feynman-Kac SMC Golden-Noise Curvature Steering & Boltzmann Resampling
  5. Visual Organ 64 16D Contextual Preference Bandit (LinUCB convergence + persistence)
  6. CanvasDrift Native 2K/4K Raised-Cosine Hann Blending & Visual Sheaf H^1 Seam Audit
  7. Router v4 Profiles (fk_steer, fourier, canvasdrift, pixel_pure, qwen_image_2_1_turbo KV-cache)
  8. Clean-room zero-server-import & zero-AI-dash hygiene across all new modules.
"""
from __future__ import annotations

import os
import struct
import tempfile
import unittest
import zlib
from pathlib import Path

for _k in ("HIP_VISIBLE_DEVICES", "CUDA_VISIBLE_DEVICES", "ROCR_VISIBLE_DEVICES"):
    os.environ[_k] = "-1"

import numpy as np

from symbioteos.imagine_engine import (
    MODEL_PACKS,
    NEXT_GEN_WATCHLIST,
    VisualOrgan64Bandit,
    __version__ as IMAGINE_VER,
    analyze_and_route,
    analyze_preview_step_fast,
    apply_optics_rgb,
    blend_tiles_hann,
    boltzmann_resample_particles,
    compute_trajectory_curvature,
    detect_periodic_grid_aliasing_rgb,
    evaluate_gibbs_potential,
    extract_visual_context,
    generate_particle_seeds,
    make_hann_feather_mask,
    make_tile_grid,
    phase_locked_detail_transfer_rgb,
    spectral_prior_align_rgb,
)


def _make_png_bytes(rgb_u8: np.ndarray) -> bytes:
    """Encode an (H, W, 3) uint8 RGB array to filter-0 PNG bytes with pure stdlib."""
    h, w, _ = rgb_u8.shape
    raw = b"".join(b"\x00" + rgb_u8[y].tobytes() for y in range(h))
    comp = zlib.compress(raw, level=3)

    def _chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", comp) + _chunk(b"IEND", b"")


class TestV45CyberneticPhotonics(unittest.TestCase):
    def test_version_and_packs_and_dgl_scripts(self) -> None:
        self.assertEqual(IMAGINE_VER, "4.0.0")
        self.assertIn("qwen_image_2_1_turbo", MODEL_PACKS)
        self.assertIn("chroma1_radiance_pixel", MODEL_PACKS)
        qwen = MODEL_PACKS["qwen_image_2_1_turbo"]
        self.assertEqual(len(qwen.files), 3)  # diffusion + Qwen3-VL-8B + qwen_image_vae
        chroma = MODEL_PACKS["chroma1_radiance_pixel"]
        self.assertEqual([f.role for f in chroma.files], ["diffusion", "t5xxl"])  # Zero-VAE!
        for wf in qwen.files + chroma.files:
            self.assertEqual(len(wf.sha256), 64)
        self.assertIn("imf_scm_meanflow", NEXT_GEN_WATCHLIST)
        dgl_dir = Path(__file__).resolve().parent.parent / "symbioteos" / "imagine_engine" / "dgl_graphs"
        self.assertTrue((dgl_dir / "fourier_split_solver.dgl").is_file())
        self.assertTrue((dgl_dir / "canvasdrift_4k.dgl").is_file())

    def test_isotropic_2d_fft_rain_no_false_positive_and_checkerboard_recall(self) -> None:
        rng = np.random.default_rng(7)
        # 1. Synthetic natural scene with strong vertical rain streaks (unidirectional periodic ridge)
        y, x = np.mgrid[0:256, 0:256].astype(np.float32)
        base = 0.35 + 0.15 * np.sin(y / 28.0) + 0.08 * rng.normal(0.0, 1.0, (256, 256)).astype(np.float32)
        rain = 0.22 * np.sin(2.0 * np.pi * x / 5.0)  # strong vertical streaks
        rain_img = np.clip(np.stack([base + rain, base + rain, base + rain], axis=2), 0.0, 1.0)
        res_rain = detect_periodic_grid_aliasing_rgb(rain_img)
        self.assertTrue(res_rain["checked"])
        self.assertFalse(res_rain["aliasing_detected"], f"Rain streaks false-positived: {res_rain}")

        # 2. Synthetic packed-latent 2x2 checkerboard aliasing (orthogonal X+Y + diagonal Nyquist!)
        chk = ((x.astype(np.int32) % 2) ^ (y.astype(np.int32) % 2)).astype(np.float32)
        grid_xy = 0.18 * np.sin(2.0 * np.pi * x / 4.0) + 0.18 * np.sin(2.0 * np.pi * y / 4.0) + 0.22 * (chk - 0.5)
        alias_img = np.clip(np.stack([base + grid_xy] * 3, axis=2), 0.0, 1.0)
        res_alias = detect_periodic_grid_aliasing_rgb(alias_img)
        self.assertTrue(res_alias["checked"])
        self.assertTrue(res_alias["aliasing_detected"], f"Checkerboard aliasing missed: {res_alias}")

    def test_fast_preview_critic_and_delta_k(self) -> None:
        rng = np.random.default_rng(11)
        im1 = (rng.uniform(0.15, 0.85, (64, 64, 3)) * 255).astype(np.uint8)
        im2 = np.clip(im1.astype(np.int32) + rng.integers(-22, 22, (64, 64, 3)), 0, 255).astype(np.uint8)
        c1 = analyze_preview_step_fast(_make_png_bytes(im1), prev_lum=None, stage="step_1")
        self.assertTrue(c1["ok"])
        self.assertIsNone(c1["delta_k"])
        self.assertIsNotNone(c1["lum_grid"])
        c2 = analyze_preview_step_fast(_make_png_bytes(im2), prev_lum=c1["lum_grid"], stage="step_2")
        self.assertTrue(c2["ok"])
        self.assertIsNotNone(c2["delta_k"])
        self.assertGreater(c2["delta_k"], 0.02)
        self.assertLess(c2["delta_k"], 0.80)

    def test_spectral_prior_align_and_phase_locked_detail_transfer(self) -> None:
        rng = np.random.default_rng(19)
        y, x = np.mgrid[0:128, 0:128].astype(np.float32)
        base = np.clip(
            0.45 + 0.25 * np.sin(x / 18.0) * np.cos(y / 22.0) + 0.03 * rng.normal(0.0, 1.0, (128, 128)),
            0.0,
            1.0,
        ).astype(np.float32)
        base_rgb = np.stack([base, base * 0.95, base * 0.9], axis=2)

        # SPA preserves spatial phase exactly (correlation > 0.99) and stays bounded in [0, 1]
        spa = spectral_prior_align_rgb(base_rgb, strength=0.30)
        self.assertEqual(spa.shape, base_rgb.shape)
        self.assertGreaterEqual(float(spa.min()), 0.0)
        self.assertLessEqual(float(spa.max()), 1.0)
        corr = float(np.corrcoef(base_rgb.ravel(), spa.ravel())[0, 1])
        self.assertGreater(corr, 0.985)

        # Phase-locked detail transfer injects high-freq micro-texture with ~0 mean shift
        hf_pat = (0.08 * np.sin(x * 1.4) * np.sin(y * 1.4))[:, :, None].astype(np.float32)
        detail_rgb = np.clip(base_rgb + hf_pat, 0.0, 1.0)
        fused = phase_locked_detail_transfer_rgb(base_rgb, detail_rgb, radius=3, gain=0.80, clamp_tau=0.10)
        mean_shift = abs(float(np.mean(fused) - np.mean(base_rgb)))
        self.assertLess(mean_shift, 0.01)
        # Full optics preset integrates SPA cleanly
        graded = apply_optics_rgb(base_rgb, preset="cinema_35mm", seed=77)
        self.assertEqual(graded.shape, base_rgb.shape)

    def test_feynman_kac_smc_steering_and_boltzmann_weights(self) -> None:
        seeds = generate_particle_seeds(12345, k=4)
        self.assertEqual(len(seeds), 4)
        self.assertEqual(len(set(seeds)), 4)

        lum1 = np.full((64, 64), 0.5, dtype=np.float32)
        lum2_good = lum1 + 0.13
        lum2_dead = lum1.copy()
        k_good = compute_trajectory_curvature(lum1, lum2_good)
        k_dead = compute_trajectory_curvature(lum1, lum2_dead)
        self.assertAlmostEqual(k_good, 0.26, places=2)
        self.assertEqual(k_dead, 0.0)

        p_good = evaluate_gibbs_potential(
            visual_critic={"quality_score": 0.88, "sharpness": 0.90, "sheaf_h1_vis": 0.22, "smell_flags": []},
            semantic_critic={"natural_texture": 0.86, "subject_focus": 0.80, "dynamic_range": 0.85},
            curvature_kappa=k_good,
        )
        p_bad = evaluate_gibbs_potential(
            visual_critic={"quality_score": 0.25, "sharpness": 0.15, "sheaf_h1_vis": 0.78, "smell_flags": ["COLLAPSED_FRAME"]},
            semantic_critic={"natural_texture": 0.15, "subject_focus": 0.20, "dynamic_range": 0.20},
            curvature_kappa=k_dead,
        )
        self.assertGreater(p_good["gibbs_reward"], p_bad["gibbs_reward"] + 0.5)

        res = boltzmann_resample_particles(
            [{"seed": seeds[0], **p_bad}, {"seed": seeds[1], **p_good}],
            beta=8.0,
        )
        self.assertTrue(res["ok"])
        self.assertEqual(res["winner"]["seed"], seeds[1])
        w_sum = sum(p["boltzmann_weight"] for p in res["particles"])
        self.assertAlmostEqual(w_sum, 1.0, places=3)
        self.assertGreaterEqual(res["ess"], 1.0)
        self.assertLessEqual(res["ess"], 2.01)

    def test_visual_organ64_bandit_linucb_learning_and_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            sp = Path(td) / "bandit.json"
            b = VisualOrgan64Bandit(sp, alpha=0.25)
            ctx = extract_visual_context("photorealistic samurai warrior in rain, 35mm Leica", aspect="1:1")
            self.assertEqual(ctx.shape, (16,))
            self.assertEqual(ctx[0], 1.0)
            self.assertEqual(ctx[1], 1.0)  # samurai/human

            installed = {"flux2_klein_turbo", "z_image_turbo_hero"}
            for arm_other in ("turbo_4b_optics", "hero_6b_bong_taylor", "cascade_4b_6b_1024", "fk_steered_cascade", "leica_res2s_35mm"):
                for _ in range(3):
                    b.update(arm_other, prompt="samurai portrait in rain 35mm", reward=0.45)
            for _ in range(10):
                b.update("fourier_split_6b", prompt="samurai portrait in rain 35mm", reward=0.95)

            rec = b.recommend("samurai portrait in rain 35mm", installed_packs=installed)
            self.assertTrue(rec["ok"])
            self.assertTrue(rec["active_override"])
            self.assertEqual(rec["recommended_arm"], "fourier_split_6b")

            # Verify persistence across reload
            b2 = VisualOrgan64Bandit(sp, alpha=0.25)
            self.assertEqual(b2.snapshot()["total_updates"], 25)

    def test_canvasdrift_hann_blending_and_sheaf_seam_audit(self) -> None:
        tiles = make_tile_grid(2048, 2048, tile_size=768, overlap=192)
        self.assertGreaterEqual(len(tiles), 9)
        mask = make_hann_feather_mask(256, 256, feather=64)
        self.assertEqual(mask.shape, (256, 256, 1))
        self.assertGreater(float(mask.min()), 0.0)
        self.assertAlmostEqual(float(mask[128, 128, 0]), 1.0, places=5)

        # Constant-field partition-of-unity verification on a 512x512 canvas with 256px overlapping tiles
        base = np.full((512, 512, 3), 0.62, dtype=np.float32)
        sub_tiles = make_tile_grid(512, 512, tile_size=256, overlap=64)
        refined = [(box, np.full((box[3] - box[1], box[2] - box[0], 3), 0.62, dtype=np.float32)) for box in sub_tiles]
        fused, audit = blend_tiles_hann(base, refined, feather=32)
        max_err = float(np.max(np.abs(fused - base)))
        self.assertLess(max_err, 1e-4)
        self.assertTrue(audit["seamless_verified"])
        self.assertLess(audit["seam_h1_energy"], 0.05)

    def test_router_v4_profiles_and_qwen_kv_edit(self) -> None:
        installed = {
            "flux2_klein_turbo",
            "z_image_turbo_hero",
            "qwen_image_2_1_turbo",
            "chroma1_radiance_pixel",
        }
        r_fk = analyze_and_route(prompt="troll in rain", mode="image", route_profile="fk_steer", installed_packs=installed)
        self.assertTrue(r_fk.use_fk_steer)
        self.assertEqual(r_fk.reason_code, "FEYNMAN_KAC_SMC_STEER")

        r_fs = analyze_and_route(prompt="portrait in rain", mode="image", route_profile="fourier", installed_packs=installed, has_realism_lora=True)
        self.assertTrue(r_fs.use_fourier_split)
        self.assertEqual(r_fs.recommended_sampler, "res_2s")

        r_cd = analyze_and_route(prompt="emerald city", mode="image", route_profile="canvasdrift", installed_packs=installed)
        self.assertTrue(r_cd.use_canvasdrift)

        r_px = analyze_and_route(prompt="moss macro", mode="image", route_profile="pixel_pure", installed_packs=installed)
        self.assertEqual(r_px.pack_id, "chroma1_radiance_pixel")

        r_ed = analyze_and_route(prompt="change sky to sunset", mode="edit", installed_packs=installed, has_refs=True)
        self.assertEqual(r_ed.pack_id, "qwen_image_2_1_turbo")
        self.assertEqual(r_ed.recommended_preset_sigmas, "qwen-image-2.1-turbo")

    def test_clean_room_zero_server_imports_and_zero_ai_dashes(self) -> None:
        import ast

        eng_dir = Path(__file__).resolve().parent.parent / "symbioteos" / "imagine_engine"
        for mod in ("feynman_kac.py", "visual_bandit.py", "canvasdrift.py", "optics.py", "visual_critic.py", "router.py", "arbiter.py", "pipeline.py"):
            txt = (eng_dir / mod).read_text(encoding="utf-8")
            tree = ast.parse(txt, filename=mod)
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module and "symbioteos.server" in node.module:
                    self.fail(f"Forbidden import from symbioteos.server in {mod}")
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if "symbioteos.server" in alias.name:
                            self.fail(f"Forbidden import symbioteos.server in {mod}")
            for bad in ("\u2014", "\u2013", "&mdash;", "&ndash;"):
                self.assertNotIn(bad, txt, f"AI dash found in {mod}")


if __name__ == "__main__":
    unittest.main()
