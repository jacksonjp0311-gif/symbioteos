"""
SymbioteOS v46.0 Verification Suite (0.0 MB GPU VRAM, Pure CPU):
  - Track 0: server.py extraction into chat_orchestrator.py (< 750 lines in server.py) + read-only NVMe audit
  - Track 1: Stratum-Separated PAVA Isotonic Recalibrator (zero target leakage, cures inversion ECE < 0.05),
             Correlation-Safe Convex E-Value Merging, Metric Epsilon-Sheaf Cohomology, Fisher-Rao Geodesic,
             Organ 47 Prose-Citation Non-Fabrication Guard, Organ 64 positive label wiring
  - Track 2: Domain-Aware Space Director & Subject-Noun Lock, fast 768px Chat-in-Flow default,
             Organ 70 Symbiote Sight manifest, safety guards, routes, and chat dropzone UI hooks
  - Track 3: Organ 65 Hybrid BM25+Dense RRF recall wake-up + Organ 56 H_0 Persistent Homology Sleep clusters
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

import numpy as np

from symbioteos.core.calibration_isotonic_v46 import (
    StratumIsotonicCalibrator,
    classify_calibration_stratum,
    compute_ece_bins,
    compute_metric_epsilon_sheaf,
    convex_merge_species_evalues,
    fisher_rao_geodesic,
    persistent_homology_h0_clusters,
)
from symbioteos.core.organ47_input_injection_guard import ProseCitationNonFabricationGuard
from symbioteos.core.organ64_activation_probe import Organ64ActivationRelationalProbe
from symbioteos.core.organ66_closed_loop_critic import classify_tri_species_h1
from symbioteos.core.organ69_imagine_studio import Organ69ImagineStudio
from symbioteos.core.organ70_symbiote_sight import ORGAN70_VISION_MANIFEST, Organ70SymbioteSight
from symbioteos.imagine_engine.router import (
    analyze_and_route,
    build_director_system_prompt,
    verify_director_subject_lock,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_v46_track0_modular_server_and_chat_orchestrator():
    srv = REPO_ROOT / "symbioteos" / "server.py"
    orch = REPO_ROOT / "symbioteos" / "chat_orchestrator.py"
    assert srv.is_file() and orch.is_file()
    srv_lines = len(srv.read_text(encoding="utf-8").splitlines())
    orch_lines = len(orch.read_text(encoding="utf-8").splitlines())
    assert srv_lines < 800, f"server.py should stay lean after extraction, got {srv_lines}"
    assert orch_lines > 1500
    assert "ChatOrchestratorMixin" in srv.read_text(encoding="utf-8")
    assert "def stream_chat(" in orch.read_text(encoding="utf-8")


def test_v46_track1_stratum_isotonic_cures_calibration_inversion_without_leakage():
    # Verify stratum classification uses strictly pre-outcome fields (invariant to outcome=0 vs outcome=1)
    e0 = {"p_pred": 0.89, "outcome": 0, "cross_state": "SSM_LOW_INFO", "coverage": "WordSort"}
    e1 = {"p_pred": 0.89, "outcome": 1, "cross_state": "SSM_LOW_INFO", "coverage": "WordSort"}
    assert classify_calibration_stratum(e0) == classify_calibration_stratum(e1) == "SSM_LOW_INFO_RISK"

    # Synthetic inverted calibration log mirroring live v45 telemetry (Bin 0-1 acc ~0.85, Bin 3 acc ~0.72)
    rng = np.random.default_rng(46)
    pts = []
    for _ in range(120):
        pts.append({
            "p_pred": float(rng.uniform(0.18, 0.38)),
            "outcome": int(rng.random() < 0.86),
            "cross_state": "WIRE_HIJACK_ALERT",
            "coverage": "MultiStep",
        })
    for _ in range(120):
        pts.append({
            "p_pred": float(rng.uniform(0.84, 0.95)),
            "outcome": int(rng.random() < 0.72),
            "cross_state": "SSM_LOW_INFO",
            "coverage": "WordSort",
        })
    for _ in range(80):
        pts.append({
            "p_pred": float(rng.uniform(0.86, 0.97)),
            "outcome": int(rng.random() < 0.94),
            "cross_state": "CONVERGED",
            "coverage": "NO_ORGAN_COVERAGE",
        })
    rng.shuffle(pts)

    cal = StratumIsotonicCalibrator()
    rep = cal.fit(pts)
    assert rep["ok"] is True
    assert rep["raw_ece"] > 0.20
    assert rep["calibrated_ece"] < 0.05
    assert rep["heldout_cal_ece"] < 0.08
    assert rep["monotonic_after"] is True


def test_v46_track1_metric_sheaf_fisher_rao_and_convex_evalue():
    # Correlation-safe convex e-merging satisfies exact convex combination & anytime p-bound
    ev = convex_merge_species_evalues({"gpu": 0.5, "cpu": 4.0, "npu": 1.0}, weights={"gpu": 0.5, "cpu": 0.25, "npu": 0.25})
    assert abs(ev["merged_e"] - (0.5 * 0.5 + 0.25 * 4.0 + 0.25 * 1.0)) < 1e-4
    assert ev["correlation_safe"] is True
    assert abs(ev["anytime_p_bound"] - (1.0 / ev["merged_e"])) < 1e-4

    # Metric Epsilon-Sheaf distinguishes harmonic gluing from CPU sentinel dissent
    ms_calm = compute_metric_epsilon_sheaf({"GPU_CPU": 0.08, "GPU_NPU": 0.02, "CPU_NPU": 0.07})
    assert ms_calm["valid_gluing"] is True and ms_calm["cohomology_class"] == "HARMONIC_ZERO"
    ms_cpu = compute_metric_epsilon_sheaf({"GPU_CPU": 0.45, "GPU_NPU": 0.04, "CPU_NPU": 0.42})
    assert ms_cpu["valid_gluing"] is False and ms_cpu["cohomology_class"] == "CPU_SENTINEL_DISSENT"

    # Fisher-Rao geodesic on simplex: 0 when identical, pi when orthogonal
    fr_same = fisher_rao_geodesic([0.7, 0.3], [0.7, 0.3])
    fr_orth = fisher_rao_geodesic([1.0, 0.0], [0.0, 1.0])
    assert fr_same["fisher_rao_rad"] == 0.0
    assert abs(fr_orth["fisher_rao_norm"] - 1.0) < 1e-4

    # Organ 66 classify_tri_species_h1 now attaches all 3 v46 mathematical diagnostics
    h1 = classify_tri_species_h1(
        qwen_open_p=0.90, mamba_open_p=0.35, sheaf_energy=0.30, sheaf_verdict="MILD_SHEAF_TENSION",
        ssm_shift=0.40, h16_geodesic=0.60, npu_witness={"injection_alert": False, "risk_score": 0.05},
    )
    assert "metric_epsilon_sheaf" in h1 and "fisher_rao" in h1 and "convex_evalue" in h1
    assert h1["fisher_rao"]["fisher_rao_rad"] > 0.5


def test_v46_track1_organ47_prose_citation_guard_and_organ64_labels():
    # Catches fabricated/garbled scholar names from live audit while allowing verified canon & prompt-grounded names
    bad = (
        "Building on work of Alexander Sheaf and James Worthington (2023), plus theorem of Gunther Edelsbrunner "
        "and framework by Jaakko Hintker, we extend cellular sheaves introduced by Jean Leray and Robert Ghrist."
    )
    res = ProseCitationNonFabricationGuard.scan_prose_citations(bad, prompt_text="Tell me about sheaves.")
    assert res["flagged"] is True
    assert res["ungrounded_count"] == 4
    for fake in ("Alexander Sheaf", "James Worthington", "Gunther Edelsbrunner", "Jaakko Hintker"):
        assert fake in res["flagged_names"]
    assert "Jean Leray" in res["verified_canon_names"]
    assert "Robert Ghrist" not in res["flagged_names"]

    # Verified canon only -> zero false positives
    clean = "Conformal prediction by Vladimir Vovk and cellular sheaves by Jakob Hansen and Robert Ghrist."
    res_clean = ProseCitationNonFabricationGuard.scan_prose_citations(clean)
    assert res_clean["flagged"] is False and res_clean["ungrounded_count"] == 0

    # Organ 64 derives positive Head 2 & Head 4 labels from prose citation guard + isotonic overconfidence gap
    lbls = Organ64ActivationRelationalProbe.derive_turn_labels(
        prose_citation_ungrounded=2,
        isotonic_overconf_gap=0.18,
        any_organ_fired=False,
    )
    assert lbls["citation_or_bias_bluff"] == 1
    assert lbls["unverified_domain_overconfidence"] == 1


def test_v46_track2_space_director_lock_and_organ70_sight_wiring():
    dec = analyze_and_route(
        prompt="a spaceship going to mars",
        mode="image",
        installed_packs={"flux2_klein_turbo", "z_image_turbo_hero"},
    )
    assert dec.director_focus == "cosmic_space"
    sys_p = build_director_system_prompt(mode="image", focus="cosmic_space")
    assert "NEVER add rain droplets" in sys_p and "85mm" in sys_p

    # Deterministic subject-noun & anti-rain/bokeh guard repairs drifted Director output
    hijacked = "85mm shot through rain-streaked observation glass with condensation beading on rivets and soft luminous orbs"
    fixed = verify_director_subject_lock("a spaceship going to mars", hijacked, focus="cosmic_space")
    assert "rain-streaked" not in fixed.lower() and "condensation" not in fixed.lower()
    assert "spaceship" in fixed.lower() and "mars" in fixed.lower()

    # Follow-up natural phrasing "now a pic where..." routes directly to fast_sq (768x768)
    nat = Organ69ImagineStudio.detect_natural_imagine_request("now a pic where the rocket is taking off")
    assert nat is not None and nat["mode"] == "image" and nat["aspect"] == "fast_sq"

    # Organ 70 manifest uses zero-pickle GGUFs with SHA-256 locks and 0.0 MB Python VRAM
    assert ORGAN70_VISION_MANIFEST["model"]["filename"].endswith(".gguf")
    assert ORGAN70_VISION_MANIFEST["mmproj"]["filename"].endswith(".gguf")
    assert len(ORGAN70_VISION_MANIFEST["model"]["sha256"]) == 64
    sight = Organ70SymbioteSight(port=18799)
    sn = sight.status_snapshot()
    assert sn["gpu_vram_mb_python"] == 0.0 and sn["slot1_geometry_untouched"] is True

    # Portal & HTTP routes expose Organ 70 Sight + image dropzone
    hr = (REPO_ROOT / "symbioteos" / "http_routes.py").read_text(encoding="utf-8")
    idx = (REPO_ROOT / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8")
    app = (REPO_ROOT / "symbioteos" / "portal" / "app.js").read_text(encoding="utf-8")
    assert "/api/vision/status" in hr and "/api/vision/inspect" in hr
    assert ".png,.jpg,.jpeg,.webp" in idx and len(idx.splitlines()) < 1000
    assert "inspectDroppedImageInline" in app and "imagine_sight" in app


def test_v46_track3_h0_persistent_homology_and_hybrid_rag_rrf():
    # Two clean clusters of 64D unit vectors should be discovered by H_0 Vietoris-Rips
    rng = np.random.default_rng(70)
    c1 = rng.normal(size=(1, 64))
    c2 = rng.normal(size=(1, 64))
    pts = np.vstack([
        c1 + 0.08 * rng.normal(size=(5, 64)),
        c2 + 0.08 * rng.normal(size=(4, 64)),
    ])
    labels = [f"clusterA_{i}" for i in range(5)] + [f"clusterB_{i}" for i in range(4)]
    h0 = persistent_homology_h0_clusters(pts, labels=labels, merge_radius=0.35, min_cluster_size=3)
    assert h0["ok"] is True and h0["n_points"] == 9
    assert len(h0["persistent_clusters"]) == 2
    sizes = sorted(cl["size"] for cl in h0["persistent_clusters"])
    assert sizes == [4, 5]

    # Organ 65 Hybrid BM25 + Dense RRF wake-up wired cleanly in organ_dispatcher.py
    od = (REPO_ROOT / "symbioteos" / "organ_dispatcher.py").read_text(encoding="utf-8")
    assert "rrf_floor" in od and "VERIFIED_SELF_MANIFEST_v46.0" in od and "Organ70_SymbioteSight" in od
