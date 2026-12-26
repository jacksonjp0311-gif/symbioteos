"""Unit tests for SymbioteOS v67.0: Photonic Unchained, Style-Memory Immunity, Sight Overflow Guard & Creative Diversity (0.0 MB VRAM)."""
from __future__ import annotations

import json
from pathlib import Path

import symbioteos
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.organ69_imagine_studio import Organ69ImagineStudio
from symbioteos.core.organ70_symbiote_sight import Organ70SymbioteSight
from symbioteos.core.organ98_divergent_synthesis import (
    DIVERSE_WORLD_SCENES,
    REALISM_CAMERA_SYSTEMS,
    Organ98DivergentSynthesis,
)
from symbioteos.imagine_engine.router import analyze_and_route
from symbioteos.imagine_engine.visual_bandit import VisualHyperLearner


def test_v67_style_memory_purges_legacy_crystal_sphere_virus(tmp_path: Path) -> None:
    # Seed a poisoned v66.0 visual_hyper_learner.json containing raw subject prompts
    p = tmp_path / "visual_hyper_learner.json"
    p.write_text(
        json.dumps(
            {
                "version": "visual_hyper_learner_v1",
                "total_updates": 12,
                "domains": {},
                "style_memory": [
                    {
                        "domain": "macro_tech",
                        "cue": "creative of crystal spheres, 85mm intimate close-up macro",
                        "reward": 0.913,
                        "sharpness": 0.867,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    hl = VisualHyperLearner(p)
    # Legacy subject-poisoned entry MUST be purged immediately on load!
    assert hl.snapshot()["style_memory_count"] == 0
    assert hl.top_style_cues() == []

    # Recording a new high-reward render stores ONLY pure optical metadata (never raw subject nouns!)
    hl.observe(
        domain="landscape",
        preset_id="l_vista_sharp",
        reward=0.92,
        prompt_cue="giant glowing crystal spheres floating over a neon desert",
        optics_preset="documentary",
        sharpness=0.89,
        sight_score=0.90,
    )
    saved_txt = p.read_text(encoding="utf-8").lower()
    assert "crystal" not in saved_txt
    assert "spheres" not in saved_txt
    assert hl.preferred_optics_for_domain("landscape") == "documentary"


def test_v67_open_ended_and_photoreal_batch_intent_parser() -> None:
    # Exact prompt 1 from James's live session: MUST parse as open-ended (theme == "")
    d_open = Organ69ImagineStudio.detect_natural_imagine_request(
        "make me five pictures, you create whatever you want to"
    )
    assert d_open is not None
    assert d_open["mode"] == "batch"
    assert d_open["count"] == 5
    assert d_open["prompt"] == "", f"Expected empty open-ended theme, got: {d_open['prompt']!r}"

    # Exact prompt 2 from James's live session: MUST extract clean theme + photoreal style_intent
    d_real = Organ69ImagineStudio.detect_natural_imagine_request(
        "create me ten photos of quantum reality. make them as real as possible"
    )
    assert d_real is not None
    assert d_real["mode"] == "batch"
    assert d_real["count"] == 10
    assert d_real["style_intent"] == "photoreal"
    assert d_real["prompt"].lower() == "quantum reality"
    assert "them as real" not in d_real["prompt"].lower()


def test_v67_organ98_realism_track_qwen4_director_and_zero_crystal_leak() -> None:
    o98 = Organ98DivergentSynthesis()

    # 1. Photoreal fallback MUST use REALISM_CAMERA_SYSTEMS (ZERO woodblock/cyanotype/oil painting!)
    plan_real = o98.choreograph_series(
        theme_or_prompt="quantum reality",
        count=10,
        seed=17,
        style_intent="photoreal",
        llm_complete=None,
    )
    assert plan_real["count"] == 10
    assert plan_real["style_intent"] == "photoreal"
    real_ids = {c["id"] for c in REALISM_CAMERA_SYSTEMS}
    for it in plan_real["items"]:
        low = it["prompt"].lower()
        assert it["medium_id"] in real_ids
        assert "ukiyo" not in low and "woodblock" not in low and "cyanotype" not in low and "oil painting" not in low
        assert "crystal spheres" not in low
        assert "human-scale" not in low

    # 2. Open-ended fallback draws diverse real worlds with ZERO crystal spheres!
    plan_open = o98.choreograph_series(
        theme_or_prompt="you whatever you want to",
        count=5,
        seed=29,
        llm_complete=None,
    )
    assert plan_open["open_ended"] is True
    assert plan_open["count"] == 5
    titles = [it["title"] for it in plan_open["items"]]
    assert len(set(titles)) == 5
    assert len(DIVERSE_WORLD_SCENES) >= 16
    for it in plan_open["items"]:
        assert "crystal spheres" not in it["prompt"].lower()

    # 3. Mock live Qwen4 Series Director JSON + Subject Diversity Guard
    def _mock_qwen4(_sys: str, _usr: str, max_tokens: int = 800) -> str:
        return json.dumps(
            [
                {"title": "Cryo Dilution Chandelier", "aspect": "16:9", "prompt": "Hasselblad 100MP photograph of a gold-plated superconducting dilution refrigerator hanging open in a frosty physics lab with stainless vacuum flanges and subtle frost."},
                {"title": "Cryo Dilution Chandelier Duplicate", "aspect": "16:9", "prompt": "Hasselblad 100MP photograph of a gold-plated superconducting dilution refrigerator hanging open in a frosty physics lab with stainless vacuum flanges."},
                {"title": "Trapped Barium Ion Pinpoint", "aspect": "1:1", "prompt": "Nikon Z9 105mm macro photograph peering through an anti-reflective quartz viewport at four machined titanium Paul-trap needles holding one pinpoint blue glowing atom."},
                {"title": "Woodblock Rejected Shot", "aspect": "1:1", "prompt": "Japanese ukiyo-e woodblock print of quantum waves on textured washi paper."},
                {"title": "Laser Entanglement Optical Table", "aspect": "4:3", "prompt": "ARRI Alexa 65mm photograph of a matte steel optical breadboard covered in micrometer mirror mounts guiding emerald laser beams through BBO prisms."},
            ]
        )

    plan_llm = o98.choreograph_series(
        theme_or_prompt="quantum reality",
        count=3,
        style_intent="photoreal",
        llm_complete=_mock_qwen4,
    )
    assert plan_llm["count"] == 3
    llm_titles = [it["title"] for it in plan_llm["items"]]
    assert "Cryo Dilution Chandelier" in llm_titles
    assert "Cryo Dilution Chandelier Duplicate" not in llm_titles
    assert "Woodblock Rejected Shot" not in llm_titles
    assert "Trapped Barium Ion Pinpoint" in llm_titles
    assert "Laser Entanglement Optical Table" in llm_titles

    # 4. Unbounded Qwen4 creativity: verbatim raw_request passed through & creative words NOT censored!
    seen_user_msg: list[str] = []

    def _mock_free_qwen4(_sys: str, usr: str, max_tokens: int = 800) -> str:
        seen_user_msg.append(usr)
        return json.dumps(
            [
                {"title": "Bioluminescent Asteroid Library", "aspect": "16:9", "prompt": "A spiral stone library carved inside a hollowed asteroid, glowing amber bookshelves winding toward an ethereal cracked dome, bioluminescent spores drifting in cosmic air."},
                {"title": "Clockwork Desert Orrery", "aspect": "1:1", "prompt": "Enormous weathered brass gears half-buried in red desert dunes beneath a pale moon as a lone traveler walks toward an ornate bronze orrery monument."},
            ]
        )

    plan_free = o98.choreograph_series(
        theme_or_prompt="",
        raw_request="make me two wild pictures, create whatever you want",
        count=2,
        style_intent="auto",
        llm_complete=_mock_free_qwen4,
    )
    assert plan_free["count"] == 2
    assert "make me two wild pictures" in seen_user_msg[0]
    p0 = plan_free["items"][0]["prompt"].lower()
    assert "glowing" in p0 and "bioluminescent" in p0 and "ethereal" in p0


def test_v67_organ70_sight_overflow_guard_and_router_human_scale_fix() -> None:
    # Garbled VLM token collapse ('mie???????????????') MUST be detected
    assert Organ70SymbioteSight._is_garbled_vlm_output("mie" + "?" * 80) is True
    assert Organ70SymbioteSight._is_garbled_vlm_output("?" * 40) is True
    assert Organ70SymbioteSight._is_garbled_vlm_output("") is True
    assert Organ70SymbioteSight._is_garbled_vlm_output("A gold superconducting dilution refrigerator inside a cryogenic lab.") is False

    # Sight server launch must have -c 8192 and max_side=768 resize guard
    o70_src = Path("symbioteos/core/organ70_symbiote_sight.py").read_text(encoding="utf-8")
    assert '"-c", "8192"' in o70_src
    assert '"cache_prompt": False' in o70_src
    assert "max_side: int = 768" in o70_src

    # "human-scale" architecture prompt must NOT misfire human-portrait 6B anatomy lock!
    r = analyze_and_route(
        prompt="50mm architectural interior emphasizing natural human-scale geometry and concrete light",
        mode="image",
        installed_packs={"flux2_klein_turbo", "z_image_turbo_hero"},
        has_neural_upscaler=True,
    )
    assert r.has_human_cues is False
    assert r.pack_id == "flux2_klein_turbo"


def test_v67_manifests_and_stop_cleanup_invariants() -> None:
    major = int(str(symbioteos.__version__).split(".")[0])
    assert major >= 67
    approx_tokens = len(CORE_STATIC_SYSTEM_PROMPT.split()) * 1.35
    assert approx_tokens <= 800, f"CORE_STATIC_SYSTEM_PROMPT bloated: {approx_tokens:.1f}"
    assert "SymbioteOS v6" in CORE_STATIC_SYSTEM_PROMPT

    idx_lines = Path("symbioteos/portal/index.html").read_text(encoding="utf-8").splitlines()
    assert len(idx_lines) < 1000
    srv_lines = Path("symbioteos/server.py").read_text(encoding="utf-8").splitlines()
    assert len(srv_lines) < 800

    im_js = Path("symbioteos/portal/imagine.js").read_text(encoding="utf-8")
    assert ".im-batch-slot:not(.done)" in im_js
    assert "onclick=" not in im_js.lower()

    app_js = Path("symbioteos/portal/app.js").read_text(encoding="utf-8")
    assert "/api/imagine/chat_batch_control" in app_js
