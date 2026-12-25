"""Unit tests for SymbioteOS v66.0: Alienware Photonic Apex, Closed-Loop Visual Learning & 2-20 Photo Streaming Batch (0.0 MB VRAM)."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np

import symbioteos
from symbioteos.core.cognitive_bus_64d import BUILTIN_TOOL_SCHEMAS, CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.organ69_imagine_studio import Organ69ImagineStudio
from symbioteos.core.organ98_divergent_synthesis import Organ98DivergentSynthesis
from symbioteos.core.prose_claim_verifier import ProseClaimVerifier
from symbioteos.imagine_engine.optics import (
    apply_optics_rgb,
    phase_locked_detail_transfer_rgb,
    spectral_prior_align_rgb,
)
from symbioteos.imagine_engine.router import analyze_and_route
from symbioteos.imagine_engine.visual_bandit import (
    VisualHyperLearner,
    classify_visual_domain,
    compute_pareto_visual_reward,
)


def test_v66_track0_negation_guard_and_phantom_gallery_blocker() -> None:
    # Negated Organ 70 mention must NOT trigger false claim-level provenance lock
    neg_prose = "Note that the fifth shot was never actually verified by Organ 70 and Organ 89 did not execute."
    res_neg = ProseClaimVerifier.audit_prose(neg_prose, executed_organs={"Organ69_Imagine"})
    prov_slips = [s for s in res_neg["contradictions"] if s["kind"] == "UNEXECUTED_ORGAN_CLAIM"]
    assert len(prov_slips) == 0, f"False positive on negated organ mention: {prov_slips}"

    # Affirmative unexecuted organ claim MUST still be caught
    pos_prose = "From the verified Organ 89 receipt (sha=deadbeef1234): V_RF = 9942.71 V."
    res_pos = ProseClaimVerifier.audit_prose(pos_prose, executed_organs={"Organ73_ChemLab"})
    assert any(s["kind"] == "UNEXECUTED_ORGAN_CLAIM" for s in res_pos["contradictions"])

    # Phantom fifth image gallery when Organ69 did NOT execute MUST be caught
    phantom = "Here's your fifth and final image, completing the set. All five rendered locally and verified!"
    res_ph = ProseClaimVerifier.audit_prose(phantom, executed_organs=set())
    assert any(s["kind"] == "PHANTOM_IMAGE_RECEIPT" for s in res_ph["contradictions"])


def test_v66_organ98_source_alias_and_divergent_series_choreography() -> None:
    o98 = Organ98DivergentSynthesis()
    # Test "source" JSON alias (fixes live transcript bug where caller passed {"source": ...})
    rcpt = o98.execute(json.dumps({"action": "translate_prompt", "source": "(5,5) armchair SWCNT holding tetrahedral N4"}))
    assert rcpt["verifier_status"] == "EXACT_VERIFIED"
    tr = rcpt["creative_result"]["translated_prompt"].lower()
    assert "armchair" not in tr
    assert "carbon" in tr or "graphene" in tr

    # Test 10-shot orthogonal choreography
    series = o98.choreograph_series(theme_or_prompt="bioluminescent alienware optics", count=10, seed=42)
    assert series["count"] == 10
    assert len(series["items"]) == 10
    prompts = [it["prompt"] for it in series["items"]]
    assert len(set(prompts)) == 10
    media = {it["medium_id"] for it in series["items"]}
    assert len(media) >= 4
    for p in prompts:
        assert "armchair" not in p.lower()


def test_v66_spa_v2_and_phase_locked_detail_boost_micro_sharpness() -> None:
    # Build a smooth, slightly soft 96x96 RGB test image with fine structure
    yy, xx = np.mgrid[0:96, 0:96].astype(np.float32)
    base = 0.5 + 0.25 * np.sin(xx * 0.18) * np.cos(yy * 0.18) + 0.04 * np.sin(xx * 1.1 + yy * 0.9)
    rgb = np.clip(np.stack([base, base * 0.96, base * 1.03], axis=-1), 0.0, 1.0)

    spa_out = spectral_prior_align_rgb(rgb, strength=0.38, micro_clarity=0.20)
    assert spa_out.shape == rgb.shape
    assert np.isfinite(spa_out).all()
    assert abs(float(np.mean(spa_out)) - float(np.mean(rgb))) < 0.03

    # High-frequency energy (Sobel-like finite differences) should increase after SPA-v2 + detail transfer
    def _hf_energy(img: np.ndarray) -> float:
        lum = 0.2126 * img[:, :, 0] + 0.7152 * img[:, :, 1] + 0.0722 * img[:, :, 2]
        gx = np.diff(lum, axis=1)
        gy = np.diff(lum, axis=0)
        return float(np.mean(gx * gx) + np.mean(gy * gy))

    det_out = phase_locked_detail_transfer_rgb(spa_out, spa_out, radius=2, gain=0.35)
    assert _hf_energy(det_out) > _hf_energy(rgb)

    opt_img = apply_optics_rgb(rgb, preset="cinema_35mm", spa_override=0.38, detail_gain=0.30)
    assert opt_img.shape == rgb.shape
    assert np.isfinite(opt_img).all()
    assert _hf_energy(opt_img) > _hf_energy(rgb)


def test_v66_closed_loop_bandit_router_and_scm_mask_apex() -> None:
    packs = {"flux2_klein_turbo", "z_image_turbo_hero"}

    # 1. Explicit apex_2k profile -> FLUX.2-4B + 2x Neural Apex
    r_apex = analyze_and_route(
        prompt="obsidian cybernetic observatory under emerald aurora, zero embedded text",
        mode="image",
        route_profile="apex_2k",
        installed_packs=packs,
        has_neural_upscaler=True,
    )
    assert r_apex.pack_id == "flux2_klein_turbo"
    assert r_apex.has_typography_cues is False
    assert r_apex.recommended_neural_2x_apex is True

    # 2. Explicit apex_hero_2k profile -> Z-Image-6B + res_multistep + cache-dit + SCM-Mask
    r_hero = analyze_and_route(
        prompt="close-up studio portrait of an astronaut holding a glass prism",
        mode="image",
        route_profile="apex_hero_2k",
        installed_packs=packs,
        has_neural_upscaler=True,
    )
    assert r_hero.pack_id == "z_image_turbo_hero"
    assert r_hero.recommended_sampler == "res_multistep"
    assert r_hero.recommended_cache_mode == "cache-dit"
    assert r_hero.recommended_scm_mask == "1,1,0,1,0,1,0,1"
    assert r_hero.recommended_neural_2x_apex is True

    # 3. Closed-loop Bandit override honored for non-human sci-fi prompt
    r_bandit = analyze_and_route(
        prompt="futuristic crystal prism cathedral on Europa",
        mode="image",
        route_profile="auto",
        installed_packs=packs,
        has_neural_upscaler=True,
        bandit_override_profile="apex_hero_2k",
    )
    assert r_bandit.bandit_driven is True
    assert r_bandit.pack_id == "z_image_turbo_hero"

    # 4. Anatomy Safety Lock: Bandit MUST NOT downgrade human portrait to 4B-only turbo!
    r_safe = analyze_and_route(
        prompt="photorealistic portrait of a cybernetic woman smiling in rain",
        mode="image",
        route_profile="auto",
        installed_packs=packs,
        has_neural_upscaler=True,
        bandit_override_profile="turbo",
    )
    assert r_safe.bandit_driven is False
    assert r_safe.pack_id == "z_image_turbo_hero"


def test_v66_visual_hyper_learner_and_pareto_reward(tmp_path: Path) -> None:
    r_good = compute_pareto_visual_reward(sharpness=0.90, quality=0.93, realism=0.91, sight_match=0.95, total_s=11.0, anatomy_ok=True)
    r_bad_anat = compute_pareto_visual_reward(sharpness=0.90, quality=0.93, realism=0.91, sight_match=0.95, total_s=11.0, anatomy_ok=False)
    assert r_good > 0.85
    assert r_bad_anat < r_good * 0.55

    assert classify_visual_domain("cybernetic obsidian spacecraft") == "scifi_alienware"
    assert classify_visual_domain("portrait of a scientist") == "portrait"
    assert classify_visual_domain("supernova nebula in deep space") == "cosmic"

    st_path = tmp_path / "hyper_learner.json"
    hl = VisualHyperLearner(st_path)
    pick = hl.select("futuristic glowing quantum microchip macro", style="macro_product")
    assert pick["domain"] == "macro_tech"
    assert pick["upscaler"].endswith(".safetensors")
    obs = hl.observe(
        domain=pick["domain"],
        preset_id=pick["id"],
        reward=0.92,
        optics_preset="cinema_35mm",
        sharpness=0.89,
        sight_score=0.95,
    )
    assert obs["ok"] is True
    assert st_path.is_file()

    hl2 = VisualHyperLearner(st_path)
    assert hl2.snapshot()["total_updates"] == 1
    assert hl2.snapshot()["style_memory_count"] == 1
    assert any("cinema_35mm" in c for c in hl2.top_style_cues(domain="macro_tech"))


def test_v66_continuous_multi_photo_parser_and_style_recall() -> None:
    d5 = Organ69ImagineStudio.detect_natural_imagine_request(
        "create me five phots be creative make whatever comes to your mind use any organs you need to"
    )
    assert d5 is not None and d5["mode"] == "batch" and d5["count"] == 5

    d10 = Organ69ImagineStudio.detect_natural_imagine_request("make me 10 futuristic alienware photos")
    assert d10 is not None and d10["mode"] == "batch" and d10["count"] == 10
    assert "alienware" in d10["prompt"].lower()

    d12 = Organ69ImagineStudio.detect_natural_imagine_request("generate a dozen surreal cosmic pictures")
    assert d12 is not None and d12["mode"] == "batch" and d12["count"] == 12

    d3 = Organ69ImagineStudio.detect_natural_imagine_request("create me three more photos of obsidian temples")
    assert d3 is not None and d3["mode"] == "batch" and d3["count"] == 3

    # Bare "finish" after a visual series resumes instead of stalling
    dfin = Organ69ImagineStudio.detect_natural_imagine_request(
        "finish",
        has_session_image=True,
        prev_assistant_text="Four verified images are locked in. 5. Bioluminescent cavern observatory glowing under emerald ice.",
    )
    assert dfin is not None and dfin["mode"] == "image"

    # Must NEVER hijack formal charts/diagrams
    assert Organ69ImagineStudio.detect_natural_imagine_request("make me 3 bar charts of latency") is None

    # Cross-Session Style Memory Recall
    fake_self = SimpleNamespace(
        imagine=SimpleNamespace(
            gallery=[
                {
                    "id": "img_mt_skel",
                    "kind": "image",
                    "raw_prompt": "massive dinosaur skeleton resting atop a snowy mountain peak under aurora",
                    "optics": {"preset": "cinema_35mm"},
                }
            ]
        )
    )
    anchor = Organ69ImagineStudio.find_style_memory_anchor(fake_self, "build a cathedral in the style of my mountain skeleton photo")
    assert anchor is not None and anchor["id"] == "img_mt_skel"


def test_v66_manifests_arbiter_safety_and_alienware_hud_invariants() -> None:
    major = int(str(symbioteos.__version__).split(".")[0])
    assert major >= 66
    approx_tokens = len(CORE_STATIC_SYSTEM_PROMPT.split()) * 1.35
    assert approx_tokens <= 800, f"CORE_STATIC_SYSTEM_PROMPT bloated: {approx_tokens:.1f}"
    assert "SymbioteOS v6" in CORE_STATIC_SYSTEM_PROMPT

    o69_schema = next(e for e in BUILTIN_TOOL_SCHEMAS if e.name == "Organ69_Imagine")
    assert "phots" in o69_schema.keywords
    assert '"mode":"batch"' in o69_schema.schema_line

    arb_txt = Path("symbioteos/imagine_engine/arbiter.py").read_text(encoding="utf-8")
    assert "diffusion=sage" in arb_txt
    assert "--conv-direct" in arb_txt
    assert "Path(raw_up).stem" in arb_txt
    assert "1280" in arb_txt

    idx_lines = Path("symbioteos/portal/index.html").read_text(encoding="utf-8").splitlines()
    assert len(idx_lines) < 1000, f"index.html line count exceeded 1000: {len(idx_lines)}"

    srv_lines = Path("symbioteos/server.py").read_text(encoding="utf-8").splitlines()
    assert len(srv_lines) < 800, f"server.py line count exceeded 800: {len(srv_lines)}"

    im_js = Path("symbioteos/portal/imagine.js").read_text(encoding="utf-8")
    assert "_drawPhotonicOscilloscope" in im_js
    assert "im-batch-sheet" in im_js
    assert "/api/imagine/chat_batch_control" in im_js
    assert "apex_2k" in im_js and "apex_hero_2k" in im_js
    assert "onclick=" not in im_js.lower()

    pipe_txt = Path("symbioteos/imagine_engine/pipeline.py").read_text(encoding="utf-8")
    assert "self.host = self.arbiter.host" in pipe_txt
    assert "batch_fast_apex" in pipe_txt
