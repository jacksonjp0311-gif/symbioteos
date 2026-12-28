"""SymbioteOS v82.0 CPU Verification Suite: Self-Topological Metacognition & Online Calibration Closure."""
from __future__ import annotations

import os
import numpy as np

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

import pytest

from symbioteos.core.law29_conformal_epistemics import ShrinkageMahalanobisWireSentinel
from symbioteos.core.law38_actuated_sheaf_branch import Organ59CognitiveBranchPredictor
from symbioteos.core.organ44_lookahead_refrain import MambaPredictiveLookaheadSentinel
from symbioteos.core.organ52_recursive_self_model import StructuralNoveltyDetector
from symbioteos.core.organ53_episodic_calibration import Organ53EpisodicCalibrationMemory
from symbioteos.core.organ103_bio_network import Organ103BioAutonomicNetwork
from symbioteos.core.organ108_info_game_topology_lab import Organ108InfoGameTopologyLab
from symbioteos.core.xdna2_npu_sidecar import OrthogonalNpuSafetyWitness


def test_v82_organ108_self_topology_audit_and_synthetic_orphan_detection() -> None:
    o103 = Organ103BioAutonomicNetwork()
    o108 = Organ108InfoGameTopologyLab()

    res = o108.audit_organ_ecosystem_topology(receptors=o103.organ_names, synergy=o103.synergy)
    assert res["ok"] is True
    assert res["n_organs"] >= 36
    assert res["n_edges"] >= 50
    assert res["betti_0"] == 1
    assert res["isolated_orphans"] == []
    assert res["fiedler_lambda2"] > 0.05
    assert res["cohesive"] is True
    assert res["orthogonality_residual"] < 1e-8

    # Injecting a disconnected synthetic orphan organ MUST be caught immediately by Organ 108!
    res_orph = o108.audit_organ_ecosystem_topology(
        receptors=o103.organ_names,
        synergy=o103.synergy,
        extra_organs=["Organ999_SyntheticOrphan"],
    )
    assert "Organ999_SyntheticOrphan" in res_orph["isolated_orphans"]
    assert res_orph["betti_0"] == res["betti_0"] + 1


def test_v82_organ44_online_ewma_margin_recalibration_and_alert_freeze() -> None:
    rng = np.random.default_rng(8201)
    X = rng.normal(size=(40, 11))
    ym = np.full(40, 0.18, dtype=np.float64) + 0.01 * rng.normal(size=40)
    yo = np.zeros(40, dtype=np.float64)
    yo[:10] = 1.0

    sent = MambaPredictiveLookaheadSentinel()
    sent.fit(X, ym, yo)

    # Realized live Qwen4 margin shifted downward to +0.06: calm online bias should converge cleanly
    x_probe = np.zeros(11, dtype=np.float64)
    p0 = sent.predict(x_probe, realized_qwen_margin=0.06)
    for _ in range(12):
        p_last = sent.predict(x_probe, realized_qwen_margin=0.06)
    assert abs(p_last["predicted_qwen_margin"] - 0.06) < abs(p0["predicted_qwen_margin"] - 0.06)
    assert -0.18 <= sent.online_margin_bias <= 0.18

    # Alerting anomaly must NOT corrupt the calibrated bias
    b_before = sent.online_margin_bias
    p_anom = sent.predict(x_probe, realized_qwen_margin=-0.25)
    assert p_anom["lookahead_surprise_alert"] is True
    assert sent.online_margin_bias == pytest.approx(b_before, abs=1e-12)


def test_v82_organ52_domain_mastery_override_preserves_hijack_safety() -> None:
    det = StructuralNoveltyDetector()
    rng = np.random.default_rng(8202)
    q = rng.normal(size=64)
    m = rng.normal(size=64)
    # Seed 4 familiar turns first so novelty is low
    for _ in range(4):
        det.evaluate(qwen_emb=q, mamba_emb=m, venn_abers_width=0.05, sheaf_energy=0.10)

    # Without domain mastery -> FAMILIAR_AMBIGUOUS
    r_base = det.evaluate(
        qwen_emb=q, mamba_emb=m, venn_abers_width=0.20, sheaf_energy=0.62,
        domain_verified_n=2, domain_accuracy=0.50, wire_hijack=False,
    )
    assert r_base["quadrant"] == "FAMILIAR_AMBIGUOUS"

    # With proven mastery (218/218 verified, calm wire) -> FAMILIAR_CALIBRATED / VERIFY_LIGHT
    r_mast = det.evaluate(
        qwen_emb=q, mamba_emb=m, venn_abers_width=0.20, sheaf_energy=0.62,
        domain_verified_n=218, domain_accuracy=1.0, wire_hijack=False,
    )
    assert r_mast["quadrant"] == "FAMILIAR_CALIBRATED"
    assert r_mast["active_inference_policy"] == "VERIFY_LIGHT"

    # With active wire hijack -> NEVER overrides safety!
    r_hij = det.evaluate(
        qwen_emb=q, mamba_emb=m, venn_abers_width=0.20, sheaf_energy=0.62,
        domain_verified_n=218, domain_accuracy=1.0, wire_hijack=True,
    )
    assert r_hij["quadrant"] == "FAMILIAR_AMBIGUOUS"


def test_v82_organ59_16_slot_ring_buffer_and_high_value_turn_hits() -> None:
    bp = Organ59CognitiveBranchPredictor()
    assert bp.max_branches == 16
    assert bp.hit_cos_threshold == pytest.approx(0.58)
    topics = [
        "Fold RNA hairpin GGGAAAUCCCGGAUUCCC with Zuker MFE and Sheaf Laplacian",
        "Solve symmetric Fabry-Perot optical cavity g1 g2 stability and waist",
        "Compute exact Paul trap Mathieu RF voltage for singly ionized 13C15N",
        "Audit Bayesian Simpson paradox confounding across quiet and noisy trials",
        "Prove Eigen quasispecies error threshold formally via Z3 SMT kernel",
        "Compute Blahut-Arimoto channel capacity and Landauer dissipation bound",
        "Simulate Gillespie SSA stochastic gene toggle switch Fano factor",
        "Solve 2D Gray-Scott Turing morphogenesis reaction diffusion dispersion",
        "Compute exact Shapley values and Nash equilibrium Price of Anarchy",
        "Verify watertight SWCNT chiral (6,5) carbon nanotube STL Euler chi",
        "Calculate Bosch-Hale D-T fusion Lawson triple product and plasma beta",
        "Simulate Diosi-Penrose gravitational collapse vs cryogenic He gas UHV",
        "Audit GRIM granularity survival statistics and modular arithmetic hash",
        "Compute Hodgkin-Huxley spiking neuron ion channel action potential",
        "Verify Extended-Huckel molecular orbital energy and Lipinski QED",
        "Solve Bell CHSH Tsirelson quantum entanglement bound 2 sqrt 2",
        "Analyze orbital Kepler transfer delta-v and Schwarzschild radius",
        "Design 4K sparse spectral-deficit Laplacian bandpass optical fusion",
    ]
    for txt in topics:
        bp.ingest_high_value_turn(txt)
    assert len(bp.prewarmed_branches) <= 16
    assert len(bp.prewarmed_branches) >= 12
    hit = bp.lookup("Design 4K sparse spectral-deficit Laplacian bandpass optical fusion")
    assert hit["hit"] is True
    assert hit["best_cos"] >= 0.58


def test_v82_law29_calm_baseline_adaptation_and_hijack_freeze() -> None:
    rng = np.random.default_rng(8203)
    H = rng.normal(size=(24, 64))
    ws = ShrinkageMahalanobisWireSentinel()
    ws.fit(H)
    m0 = ws.maha_mean
    sample = rng.normal(size=64)
    # Calm turn adapts gently
    adapted = ws.observe_calm_baseline(sample, wire_hijack=False, sheaf_energy=0.20, cal_p=0.85)
    assert isinstance(adapted, bool)
    # Hijack or high sheaf MUST refuse to adapt
    m_mid = ws.maha_mean
    assert ws.observe_calm_baseline(sample, wire_hijack=True, sheaf_energy=0.10, cal_p=0.90) is False
    assert ws.observe_calm_baseline(sample, wire_hijack=False, sheaf_energy=0.75, cal_p=0.90) is False
    assert ws.maha_mean == pytest.approx(m_mid, abs=1e-12)
    assert 0.75 * m0 <= ws.maha_mean <= 1.25 * m0


def test_v82_organ53_palace_promotion_and_npu_claim_salience() -> None:
    class _FakePalace:
        def __init__(self):
            self.items = []

        def store_semantic(self, **kw):
            self.items.append(kw)

    ep = Organ53EpisodicCalibrationMemory()
    pal = _FakePalace()
    emb = np.ones(64, dtype=np.float32)
    assert ep.promote_lesson_to_palace(pal, qwen_emb=emb, lesson_text="Organ45 healed Organ102 inequality syntax cleanly", cal_p=0.88) is True
    assert len(pal.items) == 1
    assert ep.promote_lesson_to_palace(pal, qwen_emb=emb, lesson_text="Low confidence unverified note", cal_p=0.50) is False

    class _FakeNpu:
        dpu_active = False
        dpu_provider = "CPU_FALLBACK"
        bge_provider = "CPU_FALLBACK"

        def embed_texts(self, texts):
            out = []
            for t in texts:
                v = np.zeros(16, dtype=np.float32)
                for i, ch in enumerate(t.encode("utf-8")):
                    v[i % 16] += float(ch)
                v /= max(float(np.linalg.norm(v)), 1e-6)
                out.append(v)
            return np.stack(out, axis=0), 0.1

        def embed_one(self, text):
            arr, ms = self.embed_texts([text])
            return arr[0], ms

    wit = OrthogonalNpuSafetyWitness(_FakeNpu())
    sc = wit.screen_input("Our preprint proved 510 nm blackbody emission at 300 K and 84.10% survival.", run_dpu_pulse=False)
    assert "claim_salience" in sc
    assert "needs_grounding" in sc
    assert sc["claim_salience"] > 0.0
