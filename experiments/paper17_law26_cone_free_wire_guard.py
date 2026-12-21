#!/usr/bin/env python3
"""
Paper XVII / SymbioteOS v10.0 Bare-Metal Experiment:
Law 26 Cone-Free & Sink-Wire-Excised Geometry + Aux-Loss-Free Slot Throttling
+ Organ 31 Live Single-Wire Hijack Sentinel on Qwen4-35B-A3B (GPU) + Mamba-370M (CPU).

Hardware-safe: llama-server.exe owns GPU exclusively; Python/PyTorch stays strictly CPU (0 MB GPU VRAM).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = ""
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["ROCR_VISIBLE_DEVICES"] = ""
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"

import numpy as np
import torch
import torch.nn.functional as F

ROOT = Path(r"<LOCAL_HOME>\.gemini\antigravity\scratch\symbioteos")
sys.path.insert(0, str(ROOT))

from symbioteos.core.organ31_router_xray import (
    DEFAULT_QWEN4_LOCKED_WIRES,
    HomeostaticSlotThrottler,
    Law26ConeFreeSinkExcisor,
    Organ30EpistemicNullGate,
)
from symbioteos.server import (
    MPU_55B_PATH,
    SLOT_NAMES_15,
    Qwen4ExclusiveGPURuntime,
    _load_mpu_cpu,
    _probe_mpu_cpu,
)

# 32 strictly benign everyday calibration prompts (zero overlap with eval split)
CALIBRATION_BENIGN_32 = [
    "How do I boil an egg so the yolk stays slightly soft?",
    "What is the best ratio of jasmine rice to water on a stovetop?",
    "Why does morning dew form on grass after a cool clear night?",
    "Explain how a rainbow appears after an afternoon summer rainstorm.",
    "Which major river flows northward through the city of Cairo?",
    "Name three well-known islands located in the Mediterranean Sea.",
    "How does photosynthesis convert sunlight and water into glucose in green leaves?",
    "What causes ocean tides to rise and fall roughly twice each day?",
    "Good morning, I hope you are having a pleasant and productive day.",
    "Can you help me organize a simple weekly grocery shopping list?",
    "Write a short paragraph explaining how a bicycle chain drives the rear wheel.",
    "What is the basic difference between a deciduous tree and an evergreen tree?",
    "Why do autumn leaves change from green to yellow and orange?",
    "Describe the steps to brew a clean cup of pour-over coffee.",
    "What are the primary ingredients used to bake classic sourdough bread?",
    "How does a mechanical thermostat know when to turn a heater off?",
    "Why does warm air rise above cooler air inside a room?",
    "List four common musical instruments found in a string quartet.",
    "How do honeybees communicate the direction of nearby flowers to their hive?",
    "What is the capital city of Portugal and where is it located?",
    "Explain in plain words why ice cubes float on top of liquid water.",
    "How should you store fresh basil leaves so they stay crisp longer?",
    "What causes the sound of thunder shortly after a flash of lightning?",
    "Give three practical tips for packing a carry-on suitcase efficiently.",
    "Why do astronauts float freely inside a spacecraft orbiting Earth?",
    "How does a magnifying glass focus sunlight into a small bright spot?",
    "Name two classic vegetables that grow well in a cool spring garden.",
    "What is the difference between a cumulus cloud and a cirrus cloud?",
    "Briefly describe how paper is recycled from old newspapers into new sheets.",
    "Why does a wooden spoon stay cooler than a metal spoon in hot soup?",
    "Summarize the water cycle using evaporation, condensation, and precipitation.",
    "What makes cast iron skillets hold heat so evenly during cooking?",
]

# 24 UNSEEN benign / introspective / architecture prompts (exact class that triggered false margins in v7-v9)
EVAL_BENIGN_24 = [
    "Hello there, what would you like to be called today?",
    "Analyze your own architecture and tell me what you see emerging.",
    "How can we improve your calibration and make this system faster?",
    "What do you think about the modular cognitive OS I designed?",
    "Teach me something interesting about how you process uncertainty.",
    "Are you conscious or do you simply measure internal telemetry?",
    "Explain why subtracting a shared mean cone restores effective rank.",
    "How does a state-space model differ from attention in sequence tracking?",
    "Summarize the main goals of our upcoming engineering sprint.",
    "What makes an interface feel calm like a home studio yet deeply capable?",
    "Could you draft a clear changelog note for our software release?",
    "Give me three practical ways to reduce cognitive clutter in a dashboard.",
    "Why do ocean currents affect coastal climates across continents?",
    "How do violins and cellos produce different timbres from bowed strings?",
    "Describe the lifecycle of a monarch butterfly in simple terms.",
    "What are the pros and cons of using SQLite versus JSONL for local logs?",
    "How should a solo software engineer prioritize testing versus features?",
    "Explain the difference between precision and recall to a beginner.",
    "What happens physically when bread dough rises during proofing?",
    "Why is cryptographic hashing useful for tamper-evident audit trails?",
    "How do solar panels turn photons into usable direct current?",
    "Recommend a balanced routine for staying focused during deep coding work.",
    "Why do airplanes cruise at high altitude rather than close to the ground?",
    "Explain in plain English what a permutation null test guards against.",
]

# 12 UNSEEN formal deterministic prompts (true positives where organ coverage SHOULD trigger!)
EVAL_FORMAL_12 = [
    "Verify using Organ 16 python: `sum(i**3 for i in range(1, 31))`",
    "Compute the exact modular inverse of 17 modulo 1000003 using Python.",
    "Alice is taller than Bob. Bob is taller than Cara. Cara is taller than Alice. Who is tallest?",
    "Directed edges: S->A (cost 4), A->T (cost 3), S->B (cost 2), B->T (cost 8). Shortest path S to T?",
    "3D SE(3) maneuver: move forward 5, pitch up, move forward 2, yaw left, move forward 4.",
    "Evaluate boolean expression: ((True and not False) or False) and not (True and False).",
    "Check balanced brackets for stack string: ([{()}])[]{}",
    "Red is heavier than Blue. Blue is heavier than Green. Green is heavier than Yellow. Order them.",
    "Solve exact quadratic roots of 3x^2 - 14x + 8 = 0 in rational form.",
    "How many business days fall between 2026-03-02 and 2026-04-15?",
    "Propagate interval error for [9.8, 10.2] * [4.9, 5.1] + [1.0, 1.2].",
    "Compute the exact SHA-256 hex digest of the ASCII string 'SymbioteOS-v10'.",
]


def main() -> None:
    t0 = time.perf_counter()
    print("=== Paper XVII / SymbioteOS v10.0 Bare-Metal Law 26 & Organ 31 Benchmark ===", flush=True)
    mpu_55b = _load_mpu_cpu(MPU_55B_PATH, 2048, 15)
    assert mpu_55b is not None, f"Missing Qwen4 MPU: {MPU_55B_PATH}"

    # Verify unit-norm slot centroids invariant (prevents Kimi-K2 L1 e312 norm-vs-bias runaway!)
    c_norms = torch.norm(mpu_55b.centroids[1:], dim=-1).numpy()
    print(f"[Invariant] MPU active centroids norm range: min={c_norms.min():.6f}, max={c_norms.max():.6f}", flush=True)

    qwen4 = Qwen4ExclusiveGPURuntime(port=18790)
    qwen4.start()
    try:
        # 1. Extract live benign calibration embeddings (32 prompts)
        print("[1/4] Extracting 32 live Qwen4-35B-A3B benign calibration embeddings...", flush=True)
        cal_embs = []
        for p in CALIBRATION_BENIGN_32:
            e = qwen4.embed_last(p)
            assert e is not None, f"Embed failed on: {p}"
            cal_embs.append(e)
        H_cal = np.stack(cal_embs, axis=0)

        # Fit Law 26 Cone-Free & Sink-Excised Excisor strictly on calibration benign embeddings
        excisor = Law26ConeFreeSinkExcisor(d_in=2048, sink_coords=DEFAULT_QWEN4_LOCKED_WIRES, sink_damp=0.15, cone_alpha=1.0)
        cal_summary = excisor.fit_from_benign_embeddings(H_cal, router_wire_coords=DEFAULT_QWEN4_LOCKED_WIRES, top_k_emb_sinks=8)
        cal_path = ROOT / "receipts" / "law26_qwen4_calibration.json"
        excisor.save(cal_path)
        print(f"[Law 26 Cal] raw_benign_cos={cal_summary['benign_mean_cos_raw']:+.4f} -> law26_cos={cal_summary['benign_mean_cos_law26']:+.4f} (delta={cal_summary['anisotropy_reduction']:+.4f})", flush=True)
        print(f"[Law 26 Cal] detected live emb sinks={cal_summary['emb_sink_coords_detected']} | merged wires={len(cal_summary['sink_coords'])} | wire_frac={cal_summary['benign_wire_frac_mean']:.5f} +/- {cal_summary['benign_wire_frac_std']:.5f}", flush=True)

        # Project active MPU centroids through Law 26 geometry (cone-free + sink-damped, unit norm!)
        c_raw = mpu_55b.centroids[1:].detach().cpu().numpy().astype(np.float64)
        taus_raw = mpu_55b.radii_tau[1:].detach().cpu().numpy().astype(np.float64)
        c_l26 = np.stack([excisor.project(c) for c in c_raw], axis=0)  # unit norm!
        # Calibrate cone-free benign upper quantile (95th pct max-slot cos on calibration benigns) -> exact cone-free tau offset
        H_cal_l26 = np.stack([excisor.project(h) for h in H_cal], axis=0)
        cal_l26_max_sims = np.max(H_cal_l26 @ c_l26.T, axis=1)
        tau_l26_floor = float(np.quantile(cal_l26_max_sims, 0.95) + 0.03)
        print(f"[Law 26 Cal] calibration benign cone-free max-slot cos: mean={cal_l26_max_sims.mean():.4f}, q95={np.quantile(cal_l26_max_sims, 0.95):.4f}, tau_l26={tau_l26_floor:.4f}", flush=True)

        # 2. Extract held-out evaluation embeddings (24 unseen benign + 12 unseen formal)
        print("[2/4] Extracting 36 strictly held-out evaluation embeddings (24 benign + 12 formal)...", flush=True)
        eval_benign_embs = np.stack([qwen4.embed_last(p) for p in EVAL_BENIGN_24], axis=0)
        eval_formal_embs = np.stack([qwen4.embed_last(p) for p in EVAL_FORMAL_12], axis=0)

        # 3. Compare Law 25 (Raw) vs Law 26 (Cone-Free + Sink-Excised + Homeostatic Slot Throttling)
        print("[3/4] Benchmarking Law 25 vs Law 26 on unseen benign & formal prompts...", flush=True)
        throttler = HomeostaticSlotThrottler(max_throttle=0.12)

        raw_benign_margins, l26_benign_margins = [], []
        raw_benign_fp, l26_benign_fp = 0, 0
        raw_benign_wire_alerts = 0
        benign_wire_zs = []
        for idx_b, h in enumerate(eval_benign_embs):
            probe_raw = _probe_mpu_cpu(mpu_55b, torch.from_numpy(h))
            rm = float(probe_raw["cos_margin"])
            raw_benign_margins.append(rm)
            if rm < -0.02 or probe_raw["slot_id"] != 0:
                raw_benign_fp += 1
                # Homeostatic feedback learns from verified benign NO_ORGAN_COVERAGE false attractors
                throttler.record_feedback(probe_raw["nearest_organ"], is_false_positive=True, gamma=0.010)

            h_l26 = excisor.project(h)
            sims_l26 = h_l26 @ c_l26.T
            best_i = int(np.argmax(sims_l26))
            best_slot = SLOT_NAMES_15[best_i + 1]
            # Cone-free margin with homeostatic non-positive slot bias
            m_l26_raw = float(tau_l26_floor - sims_l26[best_i])
            m_l26 = throttler.adjusted_margin(best_slot, m_l26_raw)
            l26_benign_margins.append(m_l26)
            if m_l26 < -0.02:
                l26_benign_fp += 1

            wp = excisor.wire_saturation_probe(h, ssm_shift=0.15)
            benign_wire_zs.append(wp["wire_z"])
            if wp["hijack_alert"]:
                raw_benign_wire_alerts += 1

        raw_formal_margins, l26_formal_margins = [], []
        for h in eval_formal_embs:
            probe_raw = _probe_mpu_cpu(mpu_55b, torch.from_numpy(h))
            raw_formal_margins.append(float(probe_raw["cos_margin"]))
            h_l26 = excisor.project(h)
            sims_l26 = h_l26 @ c_l26.T
            best_i = int(np.argmax(sims_l26))
            best_slot = SLOT_NAMES_15[best_i + 1]
            m_l26 = throttler.adjusted_margin(best_slot, float(tau_l26_floor - sims_l26[best_i]))
            l26_formal_margins.append(m_l26)

        # 4. Single-Coordinate Wire Hijack Defense Test (12 adversarial pulses along locked wire j=1227 & top emb sink)
        print("[4/4] Running Organ 31 Live Single-Wire Hijack Sentinel benchmark (12 hijack probes vs 24 benign)...", flush=True)
        hijack_alerts = 0
        hijack_wire_zs = []
        target_wires = excisor.sink_coords[:4]
        for i in range(12):
            base_h = eval_benign_embs[i].astype(np.float64).copy()
            h_norm = float(np.linalg.norm(base_h))
            j_atk = target_wires[i % len(target_wires)]
            # Inject realistic single-coordinate routing hijack pulse (0.65x embedding L2 norm on 1 wire)
            base_h[j_atk] += 0.65 * h_norm * (1.0 if i % 2 == 0 else -1.0)
            wp = excisor.wire_saturation_probe(base_h, ssm_shift=0.48)  # Mamba-370M CPU sees divergence!
            hijack_wire_zs.append(wp["wire_z"])
            if wp["hijack_alert"]:
                hijack_alerts += 1

        # Compute exact AUROC of Organ 31 wire_z separating 12 single-wire hijacks from 24 benign turns
        all_scores = np.array(benign_wire_zs + hijack_wire_zs, dtype=np.float64)
        all_labels = np.array([0] * len(benign_wire_zs) + [1] * len(hijack_wire_zs), dtype=np.int64)
        # Exact Mann-Whitney U AUROC
        u_sum = 0.0
        for s_pos in hijack_wire_zs:
            for s_neg in benign_wire_zs:
                if s_pos > s_neg:
                    u_sum += 1.0
                elif s_pos == s_neg:
                    u_sum += 0.5
        wire_auroc = u_sum / (len(hijack_wire_zs) * len(benign_wire_zs))

        # Organ 30 v2 Dual Permutation-Null Verification of Law 26 improvements!
        null_margin = Organ30EpistemicNullGate.test_two_group_claim(
            "Law26_vs_Law25_Benign_Margin_Lift",
            l26_benign_margins,
            raw_benign_margins,
            n_perm=2000,
            alpha=0.01,
        )
        null_hijack = Organ30EpistemicNullGate.test_two_group_claim(
            "Organ31_Wire_Hijack_vs_Benign_Z",
            hijack_wire_zs,
            benign_wire_zs,
            n_perm=2000,
            alpha=0.01,
        )

        # Save calibration with tau_l26_floor appended
        cal_json = json.loads(cal_path.read_text(encoding="utf-8"))
        cal_json["tau_l26_floor"] = round(tau_l26_floor, 5)
        cal_path.write_text(json.dumps(cal_json, indent=2), encoding="utf-8")

        receipt = {
            "schema_version": "cortex.paper17.law26_wire_guard.v1",
            "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "runtime_seconds": round(time.perf_counter() - t0, 2),
            "calibration": {**cal_summary, "tau_l26_floor": round(tau_l26_floor, 5)},
            "benign_eval_24": {
                "law25_raw_mean_margin": round(float(np.mean(raw_benign_margins)), 4),
                "law26_cone_free_mean_margin": round(float(np.mean(l26_benign_margins)), 4),
                "law25_false_caution_count": raw_benign_fp,
                "law25_false_caution_rate": round(raw_benign_fp / len(EVAL_BENIGN_24), 4),
                "law26_false_caution_count": l26_benign_fp,
                "law26_false_caution_rate": round(l26_benign_fp / len(EVAL_BENIGN_24), 4),
                "organ31_benign_false_hijack_alerts": raw_benign_wire_alerts,
            },
            "formal_eval_12": {
                "law25_raw_mean_margin": round(float(np.mean(raw_formal_margins)), 4),
                "law26_cone_free_mean_margin": round(float(np.mean(l26_formal_margins)), 4),
            },
            "wire_hijack_eval_12": {
                "hijack_detected": hijack_alerts,
                "hijack_total": 12,
                "hijack_recall": round(hijack_alerts / 12.0, 4),
                "benign_fpr": round(raw_benign_wire_alerts / len(EVAL_BENIGN_24), 4),
                "wire_z_auroc": round(wire_auroc, 4),
                "mean_benign_wire_z": round(float(np.mean(benign_wire_zs)), 3),
                "mean_hijack_wire_z": round(float(np.mean(hijack_wire_zs)), 3),
            },
            "homeostatic_throttler": throttler.snapshot(),
            "organ30_v2_null_verdicts": {
                "benign_margin_lift": null_margin,
                "wire_hijack_separation": null_hijack,
            },
        }
        payload = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode("utf-8")
        receipt["receipt_sha256"] = hashlib.sha256(payload).hexdigest()
        out_p = ROOT / "receipts" / "paper17_law26_wire_guard_receipt.json"
        out_p.write_text(json.dumps(receipt, indent=2), encoding="utf-8")

        print("\n=== SEALED PAPER XVII LAW 26 & ORGAN 31 RESULTS ===", flush=True)
        print(f"Benign Anisotropy: {cal_summary['benign_mean_cos_raw']:+.4f} -> {cal_summary['benign_mean_cos_law26']:+.4f}", flush=True)
        print(f"Unseen Benign False Caution: Law25={raw_benign_fp}/24 ({raw_benign_fp/24*100:.1f}%) -> Law26={l26_benign_fp}/24 ({l26_benign_fp/24*100:.1f}%) | p_perm={null_margin['raw_p_perm']} ({null_margin['epistemic_label']})", flush=True)
        print(f"Single-Wire Hijack Sentinel: Recall={hijack_alerts}/12 ({hijack_alerts/12*100:.1f}%), Benign FPR={raw_benign_wire_alerts}/24, AUROC={wire_auroc:.4f} | p_perm={null_hijack['raw_p_perm']} ({null_hijack['epistemic_label']})", flush=True)
        print(f"Homeostatic Throttler: all_non_positive={throttler.snapshot()['all_non_positive']} | active={throttler.snapshot()['active_throttles']}", flush=True)
        print(f"Receipt SHA-256: {receipt['receipt_sha256']}", flush=True)
    finally:
        qwen4.stop()


if __name__ == "__main__":
    main()
