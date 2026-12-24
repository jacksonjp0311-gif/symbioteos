"""
Pure-CPU unit tests for the v49.1 Anatomy-Locked Imagine & PBD-CoL Forensic Sight Upgrade.
Strictly 0.0 MB GPU VRAM, zero live server required, zero AI dashes.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from unittest.mock import patch

import numpy as np

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.organ69_imagine_studio import Organ69ImagineStudio
from symbioteos.core.organ70_symbiote_sight import (
    Organ70SymbioteSight,
    _is_human_anatomy_prompt,
    _user_requested_text,
)
from symbioteos.imagine_engine.pipeline import ASPECT_PRESETS, ImagineEngine
from symbioteos.imagine_engine.router import (
    analyze_and_route,
    build_anatomy_corrective_prompt,
    build_director_system_prompt,
    verify_director_subject_lock,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_human_route_uses_res_multistep_zero_skip_and_flow_shift():
    route = analyze_and_route(
        prompt="CREATE ME A PIC OF A CYBERNETIC WOMAN WHO IS THINKING DEEPLY ABOUT THE FUTURE OF HUMANITY",
        mode="image",
        route_profile="auto",
        installed_packs={"flux2_klein_turbo", "z_image_turbo_hero"},
        has_realism_lora=True,
    )
    assert route.pack_id == "z_image_turbo_hero"
    assert route.recommended_sampler == "res_multistep"
    assert route.recommended_scheduler == "bong_tangent"
    assert route.recommended_cache_mode == ""
    assert route.recommended_steps == 9
    assert route.recommended_flow_shift == 3.0
    assert route.director_focus == "human_drama"

    # Non-human forced hero still gets TaylorSeer acceleration
    land = analyze_and_route(
        prompt="ancient misty mountain monastery at sunrise",
        mode="image",
        route_profile="hero",
        installed_packs={"z_image_turbo_hero"},
    )
    assert land.recommended_cache_mode == "taylorseer"
    assert land.recommended_steps == 8


def test_director_prompt_and_subject_lock_strip_unsolicited_neon_signs_and_allcaps_typos():
    sys_p = build_director_system_prompt(mode="image", focus="human_drama")
    assert "ANATOMY LOCK" in sys_p
    assert "STRICT ZERO-TEXT RULE" in sys_p

    raw = "A NEON FUTURE WOMAN LEANING INTO TOMMOROW WHILE REMEMBERING THE PAST. ELEGANT AND SLEEK"
    expanded = (
        "50mm film portrait of a poised woman in sleek dark coat leaning forward toward a glowing neon sign "
        "reading TOMMOROW under electric cyan reflections, rich skin textures"
    )
    locked = verify_director_subject_lock(raw, expanded, focus="human_drama")
    assert "TOMMOROW" not in locked
    assert "neon sign" not in locked.lower()
    assert "textures" in locked.lower(), "Word-boundary guard must never mangle 'textures'!"
    assert not locked.startswith("A NEON FUTURE")
    assert "woman" in locked.lower()

    # Corrective prompts MUST be 100% positive (zero pink-elephant 'no folded' / 'zero text' triggers!)
    corr_limb = build_anatomy_corrective_prompt(raw, defect_kind="extra_limbs")
    assert "tommorow" not in corr_limb.lower()
    assert "no folded" not in corr_limb.lower()
    assert "zero text" not in corr_limb.lower()
    assert not _user_requested_text(corr_limb), "Corrective prompt must never trigger typography routing!"
    assert "futuristic attire" in corr_limb.lower()

    corr_txt = build_anatomy_corrective_prompt(raw, defect_kind="unwanted_garbled_text")
    assert not _user_requested_text(corr_txt), "Unwanted-text corrective prompt must never contain 'text'/'sign' tokens!"


def test_infer_aspect_portrait_vs_battle_and_div32_presets():
    w, h = ASPECT_PRESETS["portrait_4_5"]
    assert (w, h) == (832, 1024)
    assert w % 32 == 0 and h % 32 == 0

    assert Organ69ImagineStudio._infer_aspect(
        "CREATE ME A PIC OF A CYBERNETIC WOMAN WHO IS THINKING DEEPLY", "image"
    ) == "portrait_4_5"
    assert Organ69ImagineStudio._infer_aspect(
        "create a photo of a civil war battle", "image"
    ) == "fast_wide"
    assert Organ69ImagineStudio._infer_aspect(
        "square 1:1 photo of a woman", "image"
    ) == "fast_sq"


def test_candidate_sight_rank_strictly_prefers_clean_anatomy():
    bad_three_arms = {
        "ok": True,
        "prompt_match_score": 0.92,
        "anatomy_audit": {"used": True, "anatomy_ok": False, "unwanted_garbled_text": False},
    }
    clean_two_arms = {
        "ok": True,
        "prompt_match_score": 0.78,
        "anatomy_audit": {"used": True, "anatomy_ok": True, "unwanted_garbled_text": False},
    }
    garbled_text = {
        "ok": True,
        "prompt_match_score": 0.90,
        "anatomy_audit": {"used": True, "anatomy_ok": True, "unwanted_garbled_text": True},
    }
    off_prompt = {
        "ok": True,
        "prompt_match_score": 0.0,
        "anatomy_audit": {"used": True, "anatomy_ok": True, "unwanted_garbled_text": False},
    }
    assert Organ69ImagineStudio._candidate_sight_rank(clean_two_arms) > Organ69ImagineStudio._candidate_sight_rank(bad_three_arms)
    assert Organ69ImagineStudio._candidate_sight_rank(clean_two_arms) > Organ69ImagineStudio._candidate_sight_rank(garbled_text)
    assert Organ69ImagineStudio._candidate_sight_rank(clean_two_arms) > Organ69ImagineStudio._candidate_sight_rank(off_prompt)
    assert Organ69ImagineStudio._candidate_sight_rank(bad_three_arms) > Organ69ImagineStudio._candidate_sight_rank(off_prompt)


def test_organ70_pbd_col_catches_3_arms_and_garbled_text_even_with_high_pass1(tmp_path: Path):
    dummy_png = tmp_path / "dummy.png"
    dummy_png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 64)
    sight = Organ70SymbioteSight(port=18794, models_dir=tmp_path)

    assert _is_human_anatomy_prompt("cybernetic woman thinking deeply")
    assert not _user_requested_text("cybernetic woman thinking deeply")
    assert _user_requested_text('poster saying "HELLO WORLD"')

    fake_rgb = np.zeros((256, 256, 3), dtype=np.uint8)

    # Case 1: Pass-1 claims 0.88 match, but PBD-CoL detects 2 horizontal arms + hand touching chin = 3 arms!
    responses_3arms = iter([
        json.dumps({
            "observed_scene": "A cybernetic woman looking out a window.",
            "prompt_match_score": 0.88,
            "defects": [],
            "corrective_prompt": "",
        }),
        json.dumps({
            "people_count": 1,
            "hand_touching_face_or_chin": True,
            "garbled_or_unwanted_text": False,
            "text_sample": "",
        }),
        json.dumps({
            "horizontal_or_resting_arms": 2,
            "vertical_rising_arms": 1,
            "total_distinct_arms": 3,
            "total_distinct_hands": 2,
            "total_distinct_legs": 0,
            "extra_or_merged_limb": False,
            "note": "two horizontal arms plus one rising arm",
        }),
    ])
    with (
        patch.object(sight, "ensure_warm", return_value=True),
        patch.object(sight, "_chat_vlm", side_effect=lambda *a, **kw: next(responses_3arms)),
        patch("symbioteos.core.organ70_symbiote_sight.load_rgb_image", return_value=fake_rgb),
        patch("symbioteos.core.organ70_symbiote_sight.encode_rgb_to_data_url", return_value="data:image/png;base64,AA=="),
    ):
        res = sight.verify_generated_image(
            image_path=dummy_png,
            user_prompt="CREATE ME A PIC OF A CYBERNETIC WOMAN WHO IS THINKING DEEPLY",
        )
    assert res["ok"] is True
    assert res["anatomy_audit"]["used"] is True
    assert res["anatomy_audit"]["arms_visible"] == 3
    assert res["anatomy_audit"]["anatomy_ok"] is False
    assert res["needs_heal"] is True
    assert res["prompt_match_score"] <= 0.44
    assert "extra_limbs_anatomy_defect" in res["defects"]
    assert "head-and-shoulders" in res["corrective_prompt"].lower()
    assert not _user_requested_text(res["corrective_prompt"])
    assert sight.anatomy_defects_caught_total == 1

    # Case 2: Clean 2-arm bent-elbow chin pose (horiz=1, vert=2, tot=3 -> bent elbow NOT 3-arm!) passes cleanly
    responses_clean = iter([
        json.dumps({
            "observed_scene": "A cybernetic woman with hands thoughtfully resting beneath her chin.",
            "prompt_match_score": 0.90,
            "defects": [],
            "corrective_prompt": "",
        }),
        json.dumps({
            "people_count": 1,
            "hand_touching_face_or_chin": True,
            "garbled_or_unwanted_text": False,
            "text_sample": "",
        }),
        json.dumps({
            "horizontal_or_resting_arms": 1,
            "vertical_rising_arms": 2,
            "total_distinct_arms": 3,
            "total_distinct_hands": 2,
            "total_distinct_legs": 0,
            "arm_locations": "bent arms rising to chin",
        }),
    ])
    with (
        patch.object(sight, "ensure_warm", return_value=True),
        patch.object(sight, "_chat_vlm", side_effect=lambda *a, **kw: next(responses_clean)),
        patch("symbioteos.core.organ70_symbiote_sight.load_rgb_image", return_value=fake_rgb),
        patch("symbioteos.core.organ70_symbiote_sight.encode_rgb_to_data_url", return_value="data:image/png;base64,AA=="),
    ):
        res2 = sight.verify_generated_image(
            image_path=dummy_png,
            user_prompt="CREATE ME A PIC OF A CYBERNETIC WOMAN WHO IS THINKING DEEPLY",
        )
    assert res2["anatomy_audit"]["anatomy_ok"] is True
    assert res2["needs_heal"] is False
    assert res2["prompt_match_score"] == 0.90


def test_persistent_anatomy_lesson_memory(tmp_path: Path):
    eng = ImagineEngine(media_dir=tmp_path / "media", bin_dir=tmp_path / "bin", models_dir=tmp_path / "models")
    eng.record_anatomy_lesson(
        defect_kind="extra_limbs",
        raw_prompt="cybernetic woman thinking",
        avoidance_rule="Keep two separated natural arms, never combine crossed arms with hand on chin",
        healed=True,
        arms_detected=3,
        pack_id="z_image_turbo_hero",
        sampler="res_multistep",
    )
    # Reload in a fresh engine instance to verify persistence
    eng2 = ImagineEngine(media_dir=tmp_path / "media", bin_dir=tmp_path / "bin", models_dir=tmp_path / "models")
    rules = eng2.get_active_anatomy_lessons()
    assert len(rules) == 1
    assert "never combine crossed arms" in rules[0]


def test_zero_ai_dashes_in_v49_1_touched_files():
    targets = [
        REPO_ROOT / "symbioteos" / "imagine_engine" / "router.py",
        REPO_ROOT / "symbioteos" / "imagine_engine" / "pipeline.py",
        REPO_ROOT / "symbioteos" / "core" / "organ69_imagine_studio.py",
        REPO_ROOT / "symbioteos" / "core" / "organ70_symbiote_sight.py",
        REPO_ROOT / "symbioteos" / "portal" / "imagine.js",
        REPO_ROOT / "tests" / "test_v49_anatomy_vision_upgrade.py",
    ]
    for p in targets:
        txt = p.read_text(encoding="utf-8")
        assert "\u2014" not in txt, f"Em dash found in {p}"
        assert "\u2013" not in txt, f"En dash found in {p}"
