"""
SymbioteOS v47.0 Deterministic CPU Verification Suite (0.0 MB GPU VRAM)
========================================================================
Tests every mathematical invariant introduced in SymbioteOS v47.0:
  1. Track A: S-BOED Active Foveal Zoom (EIG spatial localization), GRC/VCD
     counterfactual visual grounding vs language-prior hallucination detection,
     and Conformal Risk Gating (fast-by-default).
  2. Track B: Exact (-1)^(x+y) Nyquist Period-2 Checkerboard Isolation (immune
     to architectural pillars/beams/rain), ECCV 2026 FDS trajectory jerk J_t,
     Sight-Guided Feynman-Kac-Flow Boltzmann resampling, and typo-tolerant
     Chat-in-Flow fast Z-Image presets.
  3. Track C: 7-Cell Relative Cellular Sheaf Cohomology H^1(X, A_GPU) separating
     confident GPU hallucination from creative exploration and harmonic consensus,
     Domain-Adaptive Fisher-Rao weights, Goodfire 2x Split-Sign ICA Named Concept
     Atlas, and Organ 68 Why? timeline surfacing.

Pure CPU, zero GPU VRAM, strictly zero AI dashes.
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

import numpy as np

import symbioteos
from symbioteos.core.organ66_closed_loop_critic import (
    Organ66ClosedLoopCritic,
    classify_tri_species_h1,
    compute_domain_adaptive_fisher_weights,
)
from symbioteos.core.organ68_routing_meta_observer import Organ68RoutingMetaObserver
from symbioteos.core.organ69_imagine_studio import Organ69ImagineStudio
from symbioteos.core.organ71_ica_microscope import (
    DecorrelatedTriSpeciesSheafEngine,
    compute_relative_sheaf_cohomology_7cell,
    fit_concept_atlas_from_episodes,
)
from symbioteos.core.vision_foveal_grc import (
    compute_visual_grounding_vcd,
    encode_rgb_to_png_bytes,
    make_counterfactual_degraded_rgb,
    select_foveal_crops_eig,
    should_trigger_foveal_or_grc,
)
from symbioteos.imagine_engine.feynman_kac import (
    boltzmann_resample_particles,
    evaluate_gibbs_potential,
)
from symbioteos.imagine_engine.pipeline import ASPECT_PRESETS
from symbioteos.imagine_engine.visual_critic import (
    analyze_preview_step_fast,
    detect_periodic_grid_aliasing_rgb,
)


def test_nyquist_period2_checkerboard_vs_architecture() -> None:
    yy, xx = np.indices((256, 256))
    grad = (yy / 255.0 * 0.55 + 0.22).astype(np.float32)

    # 1. Real 2x2 packed-latent checkerboard aliasing (12% alternating sign parity) -> MUST catch!
    chk = np.where(((yy + xx) & 1) == 0, 0.08, -0.08).astype(np.float32)
    img_chk = np.clip(np.stack([grad + chk] * 3, axis=2) * 255.0, 0, 255).astype(np.uint8)
    r_chk = detect_periodic_grid_aliasing_rgb(img_chk)
    assert r_chk["checked"] is True
    assert r_chk["aliasing_detected"] is True
    assert r_chk["nyquist_parity_ratio"] >= 0.14

    # 2. Geometric architectural pillars + horizontal beams (period 16px/20px) -> MUST NOT false-flag!
    pillars = (0.5 + 0.35 * np.sin(2.0 * np.pi * xx / 16.0) + 0.20 * np.sin(2.0 * np.pi * yy / 20.0)).astype(np.float32)
    img_arch = np.clip(np.stack([pillars] * 3, axis=2) * 255.0, 0, 255).astype(np.uint8)
    r_arch = detect_periodic_grid_aliasing_rgb(img_arch)
    assert r_arch["checked"] is True
    assert r_arch["aliasing_detected"] is False
    assert r_arch["nyquist_parity_ratio"] < 0.06

    # 3. Falling vertical rain streaks -> MUST NOT false-flag!
    rain = (0.35 + 0.30 * np.sin(2.0 * np.pi * xx / 7.0)).astype(np.float32)
    img_rain = np.clip(np.stack([rain] * 3, axis=2) * 255.0, 0, 255).astype(np.uint8)
    r_rain = detect_periodic_grid_aliasing_rgb(img_rain)
    assert r_rain["aliasing_detected"] is False


def test_fds_flow_trajectory_jerk_monitor() -> None:
    rng = np.random.default_rng(4701)
    base = np.linspace(0.15, 0.75, 64, dtype=np.float32)[:, None] * np.ones((1, 64), dtype=np.float32)
    step_dir = (0.06 * rng.standard_normal((64, 64))).astype(np.float32)

    # Smooth rectified-flow progression: x0 -> x1 -> x2 along consistent velocity
    x0 = np.clip(base, 0.0, 1.0)
    x1 = np.clip(base + step_dir, 0.0, 1.0)
    x2_smooth = np.clip(base + 2.0 * step_dir, 0.0, 1.0)
    png_smooth = encode_rgb_to_png_bytes(np.stack([x2_smooth * 255.0] * 3, axis=2))
    res_smooth = analyze_preview_step_fast(png_smooth, prev_lum=x1, prev_prev_lum=x0, stage="step_3")
    assert res_smooth["ok"] is True
    assert res_smooth["velocity_cos"] is not None and res_smooth["velocity_cos"] > 0.70
    assert res_smooth["flow_divergence_flag"] is False

    # Reversing / oscillating trajectory (mode conflict): x0 -> x1 -> back toward x0
    x2_rev = np.clip(base - 0.5 * step_dir, 0.0, 1.0)
    png_rev = encode_rgb_to_png_bytes(np.stack([x2_rev * 255.0] * 3, axis=2))
    res_rev = analyze_preview_step_fast(png_rev, prev_lum=x1, prev_prev_lum=x0, stage="step_3")
    assert res_rev["ok"] is True
    assert res_rev["velocity_cos"] is not None and res_rev["velocity_cos"] < -0.50
    assert res_rev["flow_divergence_flag"] is True


def test_sboed_foveal_zoom_and_grc_vcd_grounding() -> None:
    # Build synthetic 512x512 dark UI canvas with dense high-contrast text/widget block ONLY in top-right
    img = np.full((512, 512, 3), 18, dtype=np.uint8)
    for y in range(28, 176, 6):
        for x in range(300, 492, 5):
            if ((x // 5) + (y // 6)) % 2 == 0:
                img[y : y + 3, x : x + 3, :] = [90, 235, 195]
            else:
                img[y : y + 2, x : x + 2, :] = [245, 250, 255]

    fov = select_foveal_crops_eig(img, question="read the exact HUD numbers in the top right status panel", max_crops=2)
    assert fov["ok"] is True
    assert len(fov["crops"]) >= 1
    top_box = fov["crops"][0]["norm_box"]  # [y0, x0, y1, x1]
    assert top_box[0] <= 0.25 and top_box[3] >= 0.75, f"Expected top-right foveal lock, got {top_box}"

    # Counterfactual degradation v' must wipe out high-frequency stroke variance
    deg = make_counterfactual_degraded_rgb(img, downsample_factor=12, blur_passes=3)
    assert deg.ndim == 3 and deg.shape[2] == 3
    clean_gx = float(np.var(np.diff(img[:, :, 1].astype(np.float32), axis=1)))
    deg_gx = float(np.var(np.diff(deg[:, :, 1].astype(np.float32), axis=1)))
    assert deg_gx < 0.15 * clean_gx

    # GRC/VCD: genuine pixel-grounded observation vs prior-hallucinated copy
    vcd_cert = compute_visual_grounding_vcd(
        clean_text="SymbioteOS v47.0 portal displaying Merkle #1522 and Q=0.91 sharpness pill.",
        degraded_text="The degraded image is heavily blurred and unreadable; only dark shapes appear.",
        foveal_text="Zoomed HUD reads v47.0 and Merkle #1522.",
    )
    assert vcd_cert["certificate"] == "GRC_SIGHT_CERTIFIED"
    assert vcd_cert["g_vcd"] >= 0.70

    vcd_warn = compute_visual_grounding_vcd(
        clean_text="SymbioteOS v47.0 portal displaying Merkle #1522 and Q=0.91 sharpness pill.",
        degraded_text="SymbioteOS v47.0 portal displaying Merkle #1522 and Q=0.91 sharpness pill.",
    )
    assert vcd_warn["certificate"] == "PRIOR_HALLUCINATION_WARNING"
    assert vcd_warn["g_vcd"] < 0.35
    assert vcd_warn["fine_claim_leak_ratio"] >= 0.9

    # Conformal Risk Gate: calm clear Imagine stays 1-pass; uncertain band & dense screenshots escalate
    g_fast = should_trigger_foveal_or_grc(bandwidth_bottleneck_score=0.25, question="a red planet", pass1_match_score=0.90, mode="imagine_audit")
    assert g_fast["run_foveal"] is False and g_fast["run_grc"] is False
    g_unc = should_trigger_foveal_or_grc(bandwidth_bottleneck_score=0.25, question="a red planet", pass1_match_score=0.62, mode="imagine_audit")
    assert g_unc["run_foveal"] is True and g_unc["run_grc"] is True
    g_dense = should_trigger_foveal_or_grc(bandwidth_bottleneck_score=0.72, question="describe this screenshot", mode="inspect")
    assert g_dense["run_foveal"] is True and g_dense["run_grc"] is True


def test_7cell_relative_sheaf_and_domain_adaptive_fisher_rao() -> None:
    # 1. Confident GPU Hallucination: low E_int, high E_cross -> CONFIDENT_HALLUCINATION_RISK
    rel_hal = compute_relative_sheaf_cohomology_7cell(
        qwen_open_p=0.93, law26_margin=1.15, sheaf_energy=0.07, h16_geodesic=0.22,
        aligned_mamba_p=0.16, ssm_shift=0.75, e_gpu_npu_sem=0.70, wit_risk=0.42, domain="FORMAL_MATH_AUDIT",
    )
    assert rel_hal["relative_regime"] == "CONFIDENT_HALLUCINATION_RISK"
    assert rel_hal["hallucination_risk_flag"] is True
    assert rel_hal["e_rel_ratio"] >= 2.0
    assert rel_hal["hodge_lambda2"] > 0.0

    # 2. Creative Visual Exploration: domain VISUAL_CREATIVE with bounded external tension -> CREATIVE_EXPLORATION
    rel_cre = compute_relative_sheaf_cohomology_7cell(
        qwen_open_p=0.74, law26_margin=0.05, sheaf_energy=0.40, h16_geodesic=0.85,
        aligned_mamba_p=0.64, ssm_shift=0.18, e_gpu_npu_sem=0.28, wit_risk=0.05, sight_score=0.88, domain="VISUAL_CREATIVE",
    )
    assert rel_cre["relative_regime"] == "CREATIVE_EXPLORATION"
    assert rel_cre["hallucination_risk_flag"] is False
    assert rel_cre["active_cell_count"] == 7

    # 3. Harmonic Consensus
    rel_har = compute_relative_sheaf_cohomology_7cell(
        qwen_open_p=0.84, law26_margin=0.65, sheaf_energy=0.09, h16_geodesic=0.25,
        aligned_mamba_p=0.82, ssm_shift=0.10, e_gpu_npu_sem=0.10, wit_risk=0.05, domain="GENERAL_ANALYTICAL",
    )
    assert rel_har["relative_regime"] == "HARMONIC_GROUNDED"

    # 4. Domain-Adaptive Fisher-Rao weights: Visual puts GPU/Sight first & NPU <= 0.20; Math/Audit elevates NPU+CPU!
    w_vis = compute_domain_adaptive_fisher_weights(domain="VISUAL_CREATIVE", load_gpu=0.1, load_cpu=0.1, load_npu=0.1, sight_score=0.90)
    assert w_vis["gpu"] > w_vis["cpu"] > w_vis["npu"]
    assert w_vis["npu"] <= 0.15

    w_math = compute_domain_adaptive_fisher_weights(domain="FORMAL_MATH_AUDIT", load_gpu=0.1, load_cpu=0.1, load_npu=0.1)
    assert (w_math["npu"] + w_math["cpu"]) >= 0.65

    # 5. End-to-end Organ 66 hallucination cap enforcement
    o66 = Organ66ClosedLoopCritic(state_path=None)
    pre = o66.evaluate_pre_turn(
        user_message="Prove that 22021 is prime",
        qwen_open_p=0.94,
        mamba_open_p=0.10,
        sheaf_energy=0.08,
        sheaf_verdict="HARMONIC_CONSENSUS",
        ssm_shift=0.78,
        h16_geodesic=0.25,
        law26_margin=1.20,
        o64_pred=None,
        o64_invariants=None,
        npu_screen={"witness": {"injection_alert": False, "risk_score": 0.48}, "rag_hits": []},
        register="ANALYTICAL",
        is_formal=True,
    )
    assert pre["typed_h1"]["relative_sheaf"]["hallucination_risk_flag"] is True
    assert pre["cal_p_cap"] <= 0.64
    assert pre["critic_armed"] is True


def test_split_sign_ica_named_concepts_and_organ68_timeline() -> None:
    rng = np.random.default_rng(7147)
    episodes = []
    themes = [
        ("MATH", "factor 22021 and verify Descartes spoof"),
        ("CODE", "search organ66_closed_loop_critic.py function"),
        ("GENERAL", "create a picture of a cybernetic owl"),
        ("GENERAL", "are you conscious or alive inside"),
    ]
    for i in range(48):
        dom, prev = themes[i % len(themes)]
        vec = rng.standard_normal(16) * 0.25
        vec[(i % len(themes)) * 4 : (i % len(themes) + 1) * 4] += 2.2
        episodes.append({"domain": dom, "prompt_preview": prev, "feature_vec": vec.tolist()})

    atlas = fit_concept_atlas_from_episodes(episodes, n_components=8, seed=7147)
    assert atlas["ok"] is True
    assert atlas["max_identity_err"] < 1e-6
    assert atlas["fold_max_diff"] < 1e-8
    assert len(atlas["neuron_labels"]) == atlas["n_neurons"]

    eng = DecorrelatedTriSpeciesSheafEngine(coboundary_dim=32, state_path=None)
    eng._concept_labels = list(atlas["neuron_labels"])
    dec = eng.evaluate_turn(
        qwen_emb=rng.standard_normal(2048),
        mamba_emb=rng.standard_normal(1024),
        npu_emb=rng.standard_normal(384),
        qwen_open_p=0.78,
        mamba_open_p=0.55,
    )
    assert dec["non_degenerate_gpu_npu"] is True
    assert dec["decorrelated_energies"]["GPU_NPU_semantic"] > 0.0
    bgc = dec["ica_microscope"]["bilinear_gpu_cpu"]
    assert bgc is not None and (bgc["top_conflicts"] or bgc["top_harmonics"])
    sample_pair = (bgc["top_conflicts"] or bgc["top_harmonics"])[0]
    assert "named_pair" in sample_pair and ":" in sample_pair["named_pair"]

    # Verify Organ 68 surfaces Relative Sheaf & Named ICA Concepts cleanly
    h1 = classify_tri_species_h1(
        qwen_open_p=0.78, mamba_open_p=0.55, sheaf_energy=0.14, sheaf_verdict="HARMONIC_CONSENSUS",
        ssm_shift=0.12, h16_geodesic=0.35, decorrelated_eval=dec, user_message="audit organ66_closed_loop_critic.py",
    )
    o68 = Organ68RoutingMetaObserver(state_path=None)
    tl = o68.record_turn_decision(
        user_message="audit organ66_closed_loop_critic.py",
        raw_p=0.80, cal_p=0.78, sheaf_verdict="HARMONIC_CONSENSUS", typed_h1=h1,
        ai_surprise=0.45, conformal_route="FAST_PASS", critic_verdict="CERTIFIED",
        law38_temp=0.50, law39_action="DIRECT_FLOW", law39_suppressed_hop0=False,
        any_organ_fired=False, active_organ=None, verifier_status=None,
        rag_hits=[], rag_ambient_floor=0.56, rag_top_cos_raw=0.0, rag_suppressed_reason="",
        mti_interrupted=False, is_formal=False, preflight={}, turn_sha="abc123456789",
    )
    assert tl["relative_sheaf"] is not None
    assert any(x["organ"] == "Organ71_RelativeSheaf_ICA" for x in tl["fired"])
    assert "ica_concept_pairs" in tl


def test_typo_tolerant_imagine_and_sight_guided_fk_flow() -> None:
    assert "fast_wide" in ASPECT_PRESETS and ASPECT_PRESETS["fast_wide"] == (896, 512)
    assert "fast_tall" in ASPECT_PRESETS and ASPECT_PRESETS["fast_tall"] == (512, 896)

    r1 = Organ69ImagineStudio.detect_natural_imagine_request("create a picture a a lion hunting a gazelle")
    assert r1 is not None and r1["mode"] == "image" and r1["aspect"] == "fast_sq" and "lion" in r1["prompt"].lower()

    r2 = Organ69ImagineStudio.detect_natural_imagine_request("make me a imagine of a crystal cathedral")
    assert r2 is not None and r2["mode"] == "image" and "crystal cathedral" in r2["prompt"].lower()

    r3 = Organ69ImagineStudio.detect_natural_imagine_request("create a photo of a cybernetic woman portrait welcoming you")
    assert r3 is not None and r3["aspect"] == "portrait_4_5"

    r4 = Organ69ImagineStudio.detect_natural_imagine_request("make me a wide landscape photo of Mars")
    assert r4 is not None and r4["aspect"] == "fast_wide"

    # Sight-Guided Feynman-Kac-Flow Boltzmann resampling promotes high Sight match
    vc_same = {"quality_score": 0.72, "sharpness": 0.70, "sheaf_h1_vis": 0.22, "smell_flags": []}
    p_low = {"seed": 101, **evaluate_gibbs_potential(visual_critic=vc_same, curvature_kappa=0.26, sight_score=0.22)}
    p_hi = {"seed": 202, **evaluate_gibbs_potential(visual_critic=vc_same, curvature_kappa=0.26, sight_score=0.94)}
    fk = boltzmann_resample_particles([p_low, p_hi], beta=8.0)
    assert fk["winner"]["seed"] == 202
    assert p_hi["gibbs_reward"] > p_low["gibbs_reward"] + 0.20


def test_v47_version_and_zero_ai_dashes() -> None:
    assert tuple(int(x) for x in symbioteos.__version__.split(".")[:2]) >= (47, 0)
    repo = Path(__file__).resolve().parent.parent
    checked_files = [
        repo / "symbioteos" / "core" / "vision_foveal_grc.py",
        repo / "symbioteos" / "core" / "organ70_symbiote_sight.py",
        repo / "symbioteos" / "core" / "organ71_ica_microscope.py",
        repo / "symbioteos" / "core" / "organ66_closed_loop_critic.py",
        repo / "symbioteos" / "core" / "organ68_routing_meta_observer.py",
        repo / "symbioteos" / "core" / "organ69_imagine_studio.py",
        repo / "symbioteos" / "imagine_engine" / "visual_critic.py",
        repo / "symbioteos" / "imagine_engine" / "feynman_kac.py",
        repo / "symbioteos" / "imagine_engine" / "pipeline.py",
    ]
    for fp in checked_files:
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt, f"Em dash found in {fp}"
        assert "\u2013" not in txt, f"En dash found in {fp}"
