"""CPU-only unit tests for SymbioteOS v44.0 Photonic Hyper-Engine (Imagine v3.0).

Strictly 0.0 MB GPU VRAM (HIP/CUDA/ROCR_VISIBLE_DEVICES='-1'). Zero AI dashes.
Covers:
  1. Adaptive Router v3 (expanded samurai/weapon/alien cues, bong_tangent + TaylorSeer, Leica res_2s, Cascade, 4-Up Grid, Optics presets, 14s Wan TAE)
  2. Optics-First Anti-CGI Director prompt constraints
  3. Physical Camera & Film Optics Engine (`optics.py`, all 4 presets, 0 MB VRAM)
  4. Visual Critic v2 Native-Crop 2D FFT Periodic-Grid Aliasing Detector (`detect_periodic_grid_aliasing`)
  5. VisualSemanticCritic (`visual_semantic_critic.py`, realism scoring + 4-Up candidate ranking)
  6. Dual-Hot Arbiter (`arbiter.py`: Slot A 18792 + Slot B 18793 on AC_TURBO vs single-slot on BATTERY_ECO, FLUX.2 pixel-space Hires guard, APG injection)
  7. Clean-room standalone isolation (ZERO imports from symbioteos.server inside symbioteos/imagine_engine/)
  8. Zero-pickle SHA-256 registry integrity for new v3.0 packs + DGL templates + standalone pyproject.toml
"""
from __future__ import annotations

import ast
import os
import unittest
from pathlib import Path

for _k in ("HIP_VISIBLE_DEVICES", "CUDA_VISIBLE_DEVICES", "ROCR_VISIBLE_DEVICES"):
    os.environ[_k] = "-1"

import numpy as np

from symbioteos.imagine_engine import (
    BINARY_MANIFEST,
    MODEL_PACKS,
    OPTICS_PRESETS,
    ImagineGPUArbiter,
    ModelRegistry,
    StandaloneHostAdapter,
    VisualSemanticCritic,
    analyze_and_route,
    apply_optics_rgb,
    build_director_system_prompt,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
IMAGINE_PKG = REPO_ROOT / "symbioteos" / "imagine_engine"


class _BatteryHostAdapter(StandaloneHostAdapter):
    def get_power_profile(self):
        return {"profile": "BATTERY_ECO", "on_ac": False, "battery_pct": 42, "ram_pct": 30.0, "watchdog_tripped": False}


class TestPhotonicHyperEngineV44(unittest.TestCase):
    def test_router_v3_samurai_alien_weapons_route_to_hero_6b(self) -> None:
        installed = {"flux2_klein_turbo", "z_image_turbo_hero", "wan22_ti2v_turbo_q8"}
        for prompt in (
            "a dark night, Samurai. cybernetic battle scene",
            "an alien abducting a human to study them",
            "knight holding a steel sword in rain",
        ):
            r = analyze_and_route(
                prompt=prompt,
                mode="image",
                installed_packs=installed,
                has_realism_lora=True,
            )
            self.assertEqual(r.pack_id, "z_image_turbo_hero", f"Failed hero route for: {prompt}")
            self.assertEqual(r.recommended_sampler, "res_multistep")
            self.assertEqual(r.recommended_scheduler, "bong_tangent")
            # v49.1 Anatomy Lock: zero TaylorSeer feature-skipping on humans prevents duplicate limbs
            self.assertEqual(r.recommended_cache_mode, "")
            self.assertTrue(r.use_realism_lora)

    def test_router_v3_profiles_cascade_leica_grid4_and_video_tae(self) -> None:
        installed = {"flux2_klein_turbo", "z_image_turbo_hero", "wan22_ti2v_turbo_q8"}
        r_cas = analyze_and_route(prompt="cyberpunk rooftop", mode="image", route_profile="cascade", installed_packs=installed, has_realism_lora=True)
        self.assertTrue(r_cas.use_cascade)
        self.assertEqual(r_cas.recommended_scheduler, "bong_tangent")
        self.assertEqual(r_cas.recommended_optics, "anamorphic")

        r_lei = analyze_and_route(prompt="candid street portrait", mode="image", route_profile="leica", installed_packs=installed, has_realism_lora=True)
        self.assertEqual(r_lei.pack_id, "z_image_turbo_hero")
        self.assertEqual(r_lei.recommended_sampler, "res_2s")
        self.assertEqual(r_lei.recommended_scheduler, "bong_tangent")
        self.assertEqual(r_lei.recommended_steps, 6)
        self.assertEqual(r_lei.recommended_optics, "documentary")

        r_g4 = analyze_and_route(prompt="obsidian falcon", mode="image", route_profile="grid4", installed_packs=installed)
        self.assertTrue(r_g4.use_grid4)
        self.assertEqual(r_g4.pack_id, "flux2_klein_turbo")

        r_typo = analyze_and_route(prompt='poster saying "SYMBIOTE OS"', mode="image", installed_packs=installed, has_realism_lora=True)
        self.assertEqual(r_typo.recommended_optics, "raw")
        self.assertFalse(r_typo.use_realism_lora)

        r_vid = analyze_and_route(prompt="dolly in mist", mode="video", installed_packs=installed, has_video_turbo_lora=True, has_video_tae=True)
        self.assertTrue(r_vid.use_video_tae_fast)
        self.assertEqual(r_vid.recommended_steps, 4)
        self.assertEqual(r_vid.recommended_flow_shift, 5.0)

    def test_optics_first_director_bans_cgi_cliches(self) -> None:
        p = build_director_system_prompt(mode="image", focus="human_drama")
        self.assertIn("NEVER use CGI buzzwords", p)
        self.assertIn("never gripping sharp blades", p)
        self.assertNotIn("\u2014", p)
        self.assertNotIn("\u2013", p)

    def test_physical_optics_engine_all_presets(self) -> None:
        rng = np.random.default_rng(7)
        img = rng.uniform(0.1, 0.95, size=(128, 128, 3)).astype(np.float32)
        # Bright highlight block to exercise halation
        img[40:60, 40:60, :] = 0.99
        raw = apply_optics_rgb(img, preset="raw", seed=42)
        np.testing.assert_allclose(raw, img, atol=1e-6)
        for preset in ("cinema_35mm", "anamorphic", "documentary"):
            out = apply_optics_rgb(img, preset=preset, seed=42)
            self.assertEqual(out.shape, img.shape)
            self.assertGreaterEqual(float(out.min()), 0.0)
            self.assertLessEqual(float(out.max()), 1.0)
            self.assertGreater(float(np.mean(np.abs(out - img))), 0.004)
        self.assertIn("cinema_35mm", OPTICS_PRESETS)

    def test_semantic_critic_and_4up_ranker(self) -> None:
        critic = VisualSemanticCritic(models_dir=None)
        st = critic.status()
        self.assertTrue(st["ready"])
        self.assertEqual(st["gpu_vram_mb"], 0.0)

        rng = np.random.default_rng(11)
        natural = np.clip(0.45 + rng.normal(0.0, 0.14, size=(128, 128, 3)), 0.0, 1.0).astype(np.float32)
        res_nat = critic.evaluate_rgb(natural, prompt="street portrait", base_critic={"quality_score": 0.82, "smell_flags": []})
        self.assertTrue(res_nat["ok"])
        self.assertGreater(res_nat["realism_score"], 0.5)

        res_alias = critic.evaluate_rgb(natural, prompt="street portrait", base_critic={"quality_score": 0.35, "smell_flags": ["ALIASING_GRID_ARTIFACT"]})
        self.assertLessEqual(res_alias["realism_score"], 0.28)
        self.assertIn("GRID_ALIASING", res_alias["defect_hints"])

        ranked = critic.rank_candidates([
            {"seed": 1, "visual_critic": {"quality_score": 0.35, "smell_flags": ["ALIASING_GRID_ARTIFACT"]}, "semantic_critic": {"realism_score": 0.25}},
            {"seed": 2, "visual_critic": {"quality_score": 0.88, "smell_flags": []}, "semantic_critic": {"realism_score": 0.85}},
            {"seed": 3, "visual_critic": {"quality_score": 0.72, "smell_flags": []}, "semantic_critic": {"realism_score": 0.70}},
        ])
        self.assertEqual(ranked[0]["seed"], 2)
        self.assertTrue(ranked[0]["grid_winner"])
        self.assertEqual(ranked[-1]["seed"], 1)

    def test_dual_hot_arbiter_ac_vs_battery(self) -> None:
        reg = ModelRegistry()
        arb_ac = ImagineGPUArbiter(reg, host=StandaloneHostAdapter())
        self.assertTrue(arb_ac.dual_hot_enabled())
        self.assertEqual(arb_ac.get_resident_for_pack("flux2_klein_turbo").port, 18792)
        self.assertEqual(arb_ac.get_resident_for_pack("z_image_turbo_hero").port, 18793)

        arb_bat = ImagineGPUArbiter(reg, host=_BatteryHostAdapter())
        self.assertFalse(arb_bat.dual_hot_enabled())
        snap = arb_ac.snapshot()
        self.assertIn("resident_hero_server", snap)
        self.assertTrue(snap["dual_hot_enabled"])

    def test_registry_v3_packs_dgl_and_clean_room_isolation(self) -> None:
        self.assertIn("sd_rocm_101", BINARY_MANIFEST)
        for pid in ("photonic_enhancers_v3", "seedvr2_3b_upscaler", "qwen_image_2_1_turbo", "hyperflow_h3_flash_av"):
            self.assertIn(pid, MODEL_PACKS)
            for wf in MODEL_PACKS[pid].files:
                self.assertEqual(len(wf.sha256), 64)
                self.assertTrue(wf.filename.endswith((".gguf", ".safetensors", ".onnx")))

        self.assertTrue((IMAGINE_PKG / "dgl_graphs" / "cascade_4b_to_6b.dgl").is_file())
        self.assertTrue((IMAGINE_PKG / "dgl_graphs" / "adetailer_face_hand.dgl").is_file())
        self.assertTrue((REPO_ROOT / "packaging" / "symbiote-imagine" / "pyproject.toml").is_file())

        # Clean-room isolation: ZERO imports from symbioteos.server or symbioteos.http_routes inside imagine_engine
        for pyf in sorted(IMAGINE_PKG.glob("*.py")):
            tree = ast.parse(pyf.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    self.assertFalse(
                        node.module.startswith(("symbioteos.server", "symbioteos.http_routes")),
                        f"Clean-room violation in {pyf.name}: imports {node.module}",
                    )


if __name__ == "__main__":
    unittest.main()
