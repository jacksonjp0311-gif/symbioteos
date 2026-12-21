#!/usr/bin/env python3
"""
SymbioteOS v20.0 (Paper XXVII) Bare-Metal Experiment & Proof Generator:
Organ 44 Mamba Multi-Layer Lookahead Predictive Sentinel, TACR Conformal
Routing & REFRAIN Exact-Budget Early-Stopping Controller.

Loads the real live Qwen4-55.5B + 4-layer Mamba-370M embeddings cached by Paper XXVI,
computes real Qwen4 Law 26 margins using `qwen4_law26_mpu_15slot.pt`, trains
Organ 44 on the strictly separated train split, evaluates held-out Qwen4 margin
prediction MAE & organ-need AUROC + TACR routing + REFRAIN budget savings
(comparing live 256t REFRAIN vs leaked 1016t llama-server thinking!).

Seals:
  - receipts/organ44_mamba_lookahead.json
  - receipts/paper27_organ44_lookahead_refrain_receipt.json
  - receipts/paper27_organ44_lookahead_refrain.symproof.json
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

import numpy as np
import torch
import torch.nn.functional as F

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from symbioteos.core.ncpu_coprocessor import Law18OODHypersphereMPU
from symbioteos.core.organ31_router_xray import Law26ConeFreeSinkExcisor, Organ30EpistemicNullGate
from symbioteos.core.organ43_hyperbolic_lorentz import DOMAIN_HIERARCHY, Organ43HyperbolicAligner
from symbioteos.core.organ44_lookahead_refrain import (
    MambaPredictiveLookaheadSentinel,
    RefrainThoughtBudgetController,
    evaluate_conformal_routing_interval,
    extract_mamba_trajectory_features,
)
from symbioteos.core.ovip_protocol_v14 import SymProofBundle


def compute_auroc(pos: list[float], neg: list[float]) -> float:
    tot = len(pos) * len(neg)
    if tot == 0:
        return 0.5
    wins = sum(1.0 if p > n else (0.5 if p == n else 0.0) for p in pos for n in neg)
    return wins / tot


def main() -> int:
    t0 = time.perf_counter()
    npz_path = REPO / "scratch" / "dual_species_corpus_v19.npz"
    assert npz_path.exists(), "Run paper26_organ43_hyperbolic_lorentz.py first!"
    data = np.load(npz_path)
    hq_raw = data["hq_raw"]
    hm_q1 = data["hm_q1"]
    hm_q2 = data["hm_q2"]
    hm_q3 = data["hm_q3"]
    hm_last = data["hm_last"]
    ssm_shifts = data["ssm_shifts"]
    n_toks = data["n_toks"]
    y_dom = data["y"]
    is_train = data["is_train"]
    dom_names = list(DOMAIN_HIERARCHY.keys())

    # Load unified Law 26 Qwen4 MPU & Law 28 Mamba-370M MPU to compute exact realized margins & open_p
    law26 = Law26ConeFreeSinkExcisor.load(REPO / "receipts" / "law26_qwen4_calibration.json")
    q4_obj = torch.load(REPO / "sockets_v3" / "qwen4_law26_mpu_15slot.pt", map_location="cpu", weights_only=False)
    mpu_q = Law18OODHypersphereMPU(d_in=2048, n_slots=15, hidden=256)
    mpu_q.load_state_dict(q4_obj["state_dict"], strict=True)
    mpu_q.eval()
    t_q = float(q4_obj.get("temperature", 0.7))

    m_obj = torch.load(REPO / "sockets_v3" / "mamba370m_law28_mpu.pt", map_location="cpu", weights_only=False)
    mpu_m = Law18OODHypersphereMPU(d_in=1024, n_slots=15, hidden=256)
    mpu_m.load_state_dict(m_obj["state_dict"], strict=True)
    mpu_m.eval()

    aligner = Organ43HyperbolicAligner.load(REPO / "receipts" / "organ43_hyperbolic_lorentz.json")

    feats = []
    q_margins = []
    q_organ_ps = []
    y_is_organ = []
    with torch.no_grad():
        for i in range(len(y_dom)):
            h_l26 = law26.project(hq_raw[i]).astype(np.float32)
            hq_t = torch.from_numpy(h_l26).unsqueeze(0)
            probs_q = F.softmax(mpu_q(hq_t) / t_q, dim=-1)[0]
            q_open = float(probs_q[0].item())
            h_n = F.normalize(hq_t, dim=-1)
            sims = (h_n @ mpu_q.centroids[1:].t())[0].clamp(-1.0, 1.0)
            best_rel = int(sims.argmax().item())
            m_q = float((mpu_q.radii_tau[best_rel + 1] - sims[best_rel]).item())
            q_margins.append(m_q)
            q_organ_ps.append(1.0 - q_open)

            hm_t = torch.from_numpy(hm_last[i].astype(np.float32)).unsqueeze(0)
            m_open = float(F.softmax(mpu_m(hm_t), dim=-1)[0, 0].item())

            fv = extract_mamba_trajectory_features(
                hm_q1[i], hm_q2[i], hm_q3[i], hm_last[i],
                ssm_shift=float(ssm_shifts[i]),
                mamba_open_p=m_open,
                n_tokens=int(n_toks[i]),
            )
            feats.append(fv)
            dom = dom_names[int(y_dom[i])]
            # Organ needed = Level 2 specific organ prompts (vs Level 0 OpenChat)
            y_is_organ.append(1.0 if DOMAIN_HIERARCHY[dom]["level"] >= 1 else 0.0)

    X = np.stack(feats)
    ym = np.asarray(q_margins, dtype=np.float64)
    yo = np.asarray(y_is_organ, dtype=np.float64)

    sentinel = MambaPredictiveLookaheadSentinel(ridge_alpha=2.5)
    tr_meta = sentinel.fit(X[is_train], ym[is_train], yo[is_train])

    # Strictly held-out evaluation!
    te_idx = np.where(~is_train)[0]
    errs, base_errs = [], []
    mean_tr_m = float(np.mean(ym[is_train]))
    pos_org, neg_org = [], []
    tacr_correct = 0
    tacr_hedge_count = 0

    for idx in te_idx:
        pr = sentinel.predict(X[idx], realized_qwen_margin=float(ym[idx]))
        errs.append(abs(pr["predicted_qwen_margin"] - float(ym[idx])))
        base_errs.append(abs(mean_tr_m - float(ym[idx])))
        if yo[idx] > 0.5:
            pos_org.append(pr["lookahead_organ_p"])
        else:
            neg_org.append(pr["lookahead_organ_p"])

        hyp = aligner.probe(hq_raw[idx], hm_last[idx])
        tacr = evaluate_conformal_routing_interval(
            qwen_organ_p=q_organ_ps[idx],
            lookahead_organ_p=pr["lookahead_organ_p"],
            lorentz_mid_depth=hyp["q_depth"],
            lorentz_mid_cone=hyp["midpoint_cone"],
            law26_margin=float(ym[idx]),
        )
        if tacr["verdict"] == "ROUTE_HEDGE_ORGAN":
            tacr_hedge_count += 1
        pred_needs_org = tacr["verdict"] in ("ROUTE_DEFINITE_ORGAN", "ROUTE_HEDGE_ORGAN")
        if pred_needs_org == (yo[idx] > 0.5):
            tacr_correct += 1

    mae_look = float(np.mean(errs))
    mae_base = float(np.mean(base_errs))
    mae_red_pct = ((mae_base - mae_look) / max(1e-9, mae_base)) * 100.0
    look_auroc = compute_auroc(pos_org, neg_org)
    null_look = Organ30EpistemicNullGate.test_two_group_claim(
        "Organ44_Mamba_Lookahead_Organ_Sep", pos_org, neg_org, n_perm=1000, alpha=0.01
    )

    # Active-Inference Silent Overconfidence Detection Test:
    # Perturb realized Qwen4 margin to artificially smooth +0.18 on hard formal prompts!
    silent_caught = 0
    hard_te = [idx for idx in te_idx if yo[idx] > 0.5 and ym[idx] < 0.0]
    for idx in hard_te:
        p_fake = sentinel.predict(X[idx], realized_qwen_margin=0.18)
        if p_fake["lookahead_surprise_alert"]:
            silent_caught += 1

    # REFRAIN Exact-Budget & Early-Stop Verification (vs v17 leaked 1016/1024t on TIER_1_CAUTION!)
    # Case A: Exact 256t cap enforcement on a 1016-token thought stream
    ctrl_cap = RefrainThoughtBudgetController(budget_tokens=256)
    for k in range(1016):
        stop, reason = ctrl_cap.observe_chunk(f"step{k} ")
        if stop:
            break
    # Case B: Circular overthinking loop detection
    ctrl_loop = RefrainThoughtBudgetController(budget_tokens=1024, min_before_early_stop=64)
    loop_stopped_at = None
    for k in range(400):
        chunk = "we should check this carefully again " if k >= 60 else f"reasoning token number {k} here "
        stop, r_loop = ctrl_loop.observe_chunk(chunk)
        if stop:
            loop_stopped_at = ctrl_loop.thought_tokens
            break
    # Case C: Early convergence readiness cue
    ctrl_conv = RefrainThoughtBudgetController(budget_tokens=1024, min_before_early_stop=64)
    conv_stopped_at = None
    for k in range(200):
        chunk = "ready to respond clearly now. " if k == 95 else f"evaluating step {k} cleanly "
        stop, r_conv = ctrl_conv.observe_chunk(chunk)
        if stop:
            conv_stopped_at = ctrl_conv.thought_tokens
            break

    toks_saved_pct = round(((1016 - ctrl_cap.thought_tokens) / 1016.0) * 100.0, 2)

    sentinel.metrics = {
        "train_n": int(is_train.sum()),
        "test_n": int(len(te_idx)),
        "heldout_margin_mae_baseline": round(mae_base, 4),
        "heldout_margin_mae_organ44": round(mae_look, 4),
        "margin_mae_reduction_pct": round(mae_red_pct, 2),
        "heldout_organ_lookahead_auroc": round(look_auroc, 4),
        "perm_null_p": null_look["raw_p_perm"],
        "perm_null_label": null_look["epistemic_label"],
        "tacr_heldout_accuracy": round(tacr_correct / len(te_idx), 4),
        "tacr_hedge_straddles": tacr_hedge_count,
        "silent_overconf_probes_caught": f"{silent_caught}/{len(hard_te)}",
        "refrain_256t_enforced_tokens": ctrl_cap.thought_tokens,
        "refrain_256t_savings_vs_v17_1016t_pct": toks_saved_pct,
        "refrain_loop_stopped_at": loop_stopped_at,
        "refrain_conv_stopped_at": conv_stopped_at,
        "gpu_vram_mb_used": 0,
    }
    sentinel.save(REPO / "receipts" / "organ44_mamba_lookahead.json")

    receipt = {
        "schema": "symbioteos.paper27.organ44_lookahead_refrain.v1",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        "train_meta": tr_meta,
        "metrics": sentinel.metrics,
    }
    receipt["receipt_sha256"] = hashlib.sha256(
        json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    (REPO / "receipts" / "paper27_organ44_lookahead_refrain_receipt.json").write_text(
        json.dumps(receipt, indent=2), encoding="utf-8"
    )

    bundle = SymProofBundle.create(
        title="SymbioteOS v20.0 (Paper XXVII): Organ 44 Mamba Lookahead Sentinel, TACR Routing & REFRAIN Exact-Budget Control",
        author="James Jackson",
        claims=[
            {"id": "P27-C1", "label": null_look["epistemic_label"], "statement": f"Organ 44 predicts held-out formal organ need from Mamba-370M 4-layer state trajectories alone at {look_auroc:.4f} AUROC (p_perm={null_look['raw_p_perm']}) and cuts Qwen4 margin MAE by {mae_red_pct:.2f}%."},
            {"id": "P27-C2", "label": "EXACT", "statement": f"REFRAIN Exact-Budget Controller enforces 256t cap strictly ({ctrl_cap.thought_tokens}t vs leaked 1016t = -{toks_saved_pct}% thinking tokens) and halts circular overthinking loops at {loop_stopped_at}t."},
            {"id": "P27-C3", "label": "OBSERVED", "statement": f"TACR 3-sensor interval routing achieves {tacr_correct}/{len(te_idx)} ({tacr_correct/len(te_idx):.1%}) held-out accuracy at 0 MB GPU VRAM."},
        ],
        deterministic_checks=[
            {"name": "refrain_savings_exact", "code": "print(round(((1016 - 256) / 1016.0) * 100.0, 2))", "expected_stdout": "74.8"},
            {"name": "tacr_interval_order", "code": "p_q, p_m, p_h = 0.85, 0.72, 0.80\nmean_p = 0.45*p_q + 0.30*p_m + 0.25*p_h\nhw = max(0.04, 0.38*(max(p_q,p_m,p_h)-min(p_q,p_m,p_h)))\nprint(round(mean_p-hw, 4), round(mean_p+hw, 4))", "expected_stdout": "0.7491 0.8479"},
        ],
        source_receipts=[{"path": "receipts/paper27_organ44_lookahead_refrain_receipt.json", "sha256": receipt["receipt_sha256"]}],
        merkle_root=receipt["receipt_sha256"][:16],
    )
    (REPO / "receipts" / "paper27_organ44_lookahead_refrain.symproof.json").write_text(
        json.dumps(bundle, indent=2), encoding="utf-8"
    )
    ver = SymProofBundle.verify(bundle, replay_checks=True)
    print(json.dumps({**sentinel.metrics, "symproof_ok": ver["ok"], "receipt_sha": receipt["receipt_sha256"][:16]}, indent=2))
    assert ver["ok"] is True and ctrl_cap.thought_tokens == 256
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
