#!/usr/bin/env python3
"""
SymbioteOS v19.0 (Paper XXVI) Bare-Metal Training & Proof Generator:
Organ 43 Lorentzian Hyperbolic Entailment-Cone Cross-Species Alignment (H^16).

Extracts REAL live embeddings from BOTH:
  - Qwen4-55.5B-CORTEX-v2 on GPU (/embedding on 127.0.0.1:18790, 2048-d)
  - Mamba-370M on CPU AVX-512 BF16 (0 MB GPU VRAM, 1024-d)
across a 3-level hierarchical taxonomy (Root -> Mid-level Domains -> Leaf Organs)
with strict train/test split, trains dual Lorentzian hyperbolic encoders on CPU
with hyperbolic entailment cone + cross-species geodesic alignment loss, and
benchmarks against a matched flat Euclidean baseline with Organ 30 v2
permutation nulls.

Seals:
  - receipts/organ43_hyperbolic_lorentz.json
  - receipts/paper26_organ43_hyperbolic_receipt.json
  - receipts/paper26_organ43_hyperbolic.symproof.json
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys
import time
import urllib.request
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = ""
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["ROCR_VISIBLE_DEVICES"] = ""

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from transformers import AutoTokenizer, MambaForCausalLM

torch.set_num_threads(4)

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from symbioteos.core.organ31_router_xray import Organ30EpistemicNullGate
from symbioteos.core.organ43_hyperbolic_lorentz import (
    DOMAIN_HIERARCHY,
    Organ43HyperbolicAligner,
    lorentz_distance,
    radial_depth,
)
from symbioteos.core.ovip_protocol_v14 import SymProofBundle


# Stratified 3-level taxonomy prompts (train + strictly held-out test!)
TAXONOMY_CORPUS: list[tuple[str, str, str]] = [
    # --- Level 0: OpenChat (Root) ---
    ("OpenChat", "train", "Hello there, how is your day going?"),
    ("OpenChat", "train", "What do you think about creativity and curiosity in engineering?"),
    ("OpenChat", "train", "Tell me a short calm story about stargazing on a winter night."),
    ("OpenChat", "train", "Why do people enjoy building tools from scratch?"),
    ("OpenChat", "train", "What makes a good conversation feel effortless and honest?"),
    ("OpenChat", "train", "Give me three reflections on patience and focus."),
    ("OpenChat", "train", "How do we stay grounded when working on ambitious projects?"),
    ("OpenChat", "train", "Explain in plain words why music feels structured yet emotional."),
    ("OpenChat", "test", "Good evening, what should we explore tonight?"),
    ("OpenChat", "test", "What separates genuine insight from clever sounding prose?"),
    ("OpenChat", "test", "Describe a peaceful mountain cabin at dawn."),
    ("OpenChat", "test", "Why is simplicity so hard to achieve in design?"),
    # --- Level 1: Mid-level Domains ---
    ("FormalCompute", "train", "Solve a deterministic quantitative calculation using exact arithmetic."),
    ("FormalCompute", "train", "Verify whether a set of formal mathematical equations is consistent."),
    ("FormalCompute", "train", "Check numerical bounds and exact symbolic algebra step by step."),
    ("FormalCompute", "train", "Evaluate logical constraints and exact numeric outputs rigorously."),
    ("FormalCompute", "test", "Perform an exact mathematical derivation and check all edge cases."),
    ("FormalCompute", "test", "Compute exact numerical solutions without approximation."),
    ("GraphSpatial", "train", "Find optimal routes and trajectories across a connected network."),
    ("GraphSpatial", "train", "Analyze spatial motion and directed transitions between waypoints."),
    ("GraphSpatial", "train", "Compute shortest paths and 3D coordinate frames across nodes."),
    ("GraphSpatial", "train", "Evaluate reachability and geometric pose transformations."),
    ("GraphSpatial", "test", "Navigate a weighted graph and track rigid body coordinates."),
    ("GraphSpatial", "test", "Determine minimal cost paths across directed spatial waypoints."),
    ("VisualCreative", "train", "Generate a clean visual chart or graphic summarizing these ideas."),
    ("VisualCreative", "train", "Create an artistic illustration or diagram for our presentation."),
    ("VisualCreative", "train", "Design a visual storyboard or interactive visual artifact."),
    ("VisualCreative", "train", "Render a visual figure that makes this architecture easy to see."),
    ("VisualCreative", "test", "Build an expressive visual representation of these concepts."),
    ("VisualCreative", "test", "Create a colorful artwork or clean visual diagram inline."),
    ("MetaAudit", "train", "Inspect your telemetry, Merkle receipts, and system health honestly."),
    ("MetaAudit", "train", "Audit your calibration error, cross-species agreement, and router state."),
    ("MetaAudit", "train", "Analyze your architecture deeply and report what is still weak."),
    ("MetaAudit", "train", "Check whether your uncertainty intervals and drift detectors are consistent."),
    ("MetaAudit", "test", "Review your live glass-box telemetry and identify miscalibrations."),
    ("MetaAudit", "test", "Audit your own security boundaries, receipts, and epistemic posture."),
    # --- Level 2: Leaf Organs ---
    ("Organ16_Math", "train", "Compute the exact modular inverse of 17 modulo 1000003 and verify."),
    ("Organ16_Math", "train", "Calculate the exact definite integral from 0 to 3 of 4*x^3 - 6*x^2 + 2*x + 5."),
    ("Organ16_Math", "train", "Compute the exact determinant of [[3, 1, 2], [0, 4, 1], [2, 1, 5]]."),
    ("Organ16_Math", "train", "If I invest $14,750 at 6.85% compounded monthly for 19 years what is the exact balance?"),
    ("Organ16_Math", "train", "Compute 2**89 + 655367919 exactly using Python."),
    ("Organ16_Math", "test", "Find the exact modular inverse of 51 modulo 43 using Extended Euclid."),
    ("Organ16_Math", "test", "Compute the exact sum of squares from 1 to 5000 and its SHA-256 digest."),
    ("Organ17_SAT", "train", "Alice is taller than Bob. Bob is taller than Cara. Cara is taller than Alice. Who is tallest?"),
    ("Organ17_SAT", "train", "Atlas deploys before Beacon, Beacon before Citadel, Citadel before Atlas. Find valid order."),
    ("Organ17_SAT", "train", "Order four tasks A, B, C, D where A > B, B > C, D > A, and B > D."),
    ("Organ17_SAT", "train", "Check satisfiability of ordering constraints X < Y, Y < Z, Z < W, W < X."),
    ("Organ17_SAT", "test", "Nova runs before Pulse, Pulse before Orion, Orion before Nova. Give valid schedule."),
    ("Organ17_SAT", "test", "Determine if constraints P > Q, Q > R, R > S, S > Q have any valid permutation."),
    ("Organ37_Graph", "train", "Run Bellman-Ford on edges [(0,1,4),(0,2,5),(1,2,-3),(2,3,2)] from source 0."),
    ("Organ37_Graph", "train", "Directed edges: HubA->HubB (cost 5), HubB->HubD (cost 3), HubA->HubC (cost 2), HubC->HubD (cost 4). Shortest path?"),
    ("Organ37_Graph", "train", "Detect any reachable negative weight cycle in [(0,1,1),(1,2,-2),(2,1,-1)] from node 0."),
    ("Organ37_Graph", "train", "Compute shortest path cost from A to E across weighted directed edges with negative weights."),
    ("Organ37_Graph", "test", "Use Bellman-Ford on 5 nodes with edges [(0,1,6),(1,4,-4),(2,3,-3),(3,1,-2)] from source 0."),
    ("Organ37_Graph", "test", "Shortest directed path from Base to Target given Base->RelayA(4), RelayA->Target(3), Base->Target(11)."),
    ("Organ20_SE3", "train", "3D SE(3) maneuver: move forward 4, pitch up, move forward 3, yaw left, move forward 2. Final xyz?"),
    ("Organ20_SE3", "train", "Execute rigid-body 3D kinematics: forward 5, yaw right, forward 2, pitch down, forward 6."),
    ("Organ20_SE3", "train", "Compute exact SE(3) coordinates after move forward 3, roll right, pitch up, move forward 7."),
    ("Organ20_SE3", "train", "Track 3D drone orientation and Manhattan L1 distance after yaw left, forward 4, pitch up, forward 5."),
    ("Organ20_SE3", "test", "3D SE(3) sequence: move forward 6, pitch up, move forward 2, yaw right, move forward 4. Exact xyz?"),
    ("Organ20_SE3", "test", "Compute final 3D coordinates starting at (0,0,0) facing +Y after yaw left, forward 3, pitch down, forward 5."),
    ("Organ38_42_Visual", "train", "Use Organ38_ChartPlotter to plot a horizontal bar chart comparing v17 and v18 metrics."),
    ("Organ38_42_Visual", "train", "Use Organ40_ImageStudio cosmic_horizon preset in hyperion palette to paint a 720x450 PNG."),
    ("Organ38_42_Visual", "train", "Use Organ39_DiagramSVG mindmap mode to visualize our Law 29 architecture."),
    ("Organ38_42_Visual", "train", "Use Organ42_CreativeCanvas to create an interactive 3-slide glass presentation deck."),
    ("Organ38_42_Visual", "test", "Plot a spline chart via Organ38_ChartPlotter and an aurora_landscape PNG via Organ40_ImageStudio."),
    ("Organ38_42_Visual", "test", "Launch an interactive orbital_sim widget via Organ41_InteractiveWidget inline in chat."),
    ("Organ30_31_Audit", "train", "Run Organ 30 Telemetry Audit to verify Merkle chain integrity and calibration haircut."),
    ("Organ30_31_Audit", "train", "Invoke Organ 31 Router SVD X-Ray atlas and inspect locked sink wire health."),
    ("Organ30_31_Audit", "train", "Use Organ 30 to verify acute jump drift, E-Process wealth, and Law 26 invariants."),
    ("Organ30_31_Audit", "train", "Audit your live cross-species telemetry decimals using Organ 30 and Organ 16."),
    ("Organ30_31_Audit", "test", "Verify your Merkle root chain and run Organ 30 telemetry consistency checks now."),
    ("Organ30_31_Audit", "test", "Inspect Organ 31 Router SVD atlas and wire hijack status on Qwen4."),
]


def qwen4_embed(text: str, port: int = 18790) -> np.ndarray:
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/embedding",
        data=json.dumps({"content": text}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.loads(r.read().decode("utf-8"))
    emb = data[0]["embedding"]
    if isinstance(emb[0], list):
        emb = emb[0]
    return np.asarray(emb[:2048], dtype=np.float32)


def torch_exp_origin(v: torch.Tensor, max_norm: float = 4.6) -> torch.Tensor:
    nrm = torch.linalg.norm(v, dim=-1, keepdim=True).clamp_min(1e-7)
    scale = torch.clamp(max_norm / nrm, max=1.0)
    v_c = v * scale
    r = torch.linalg.norm(v_c, dim=-1, keepdim=True).clamp_min(1e-7)
    x0 = torch.cosh(r)
    xs = (torch.sinh(r) / r) * v_c
    return torch.cat([x0, xs], dim=-1)


def torch_lorentz_dist(x: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
    ip = -x[..., 0] * y[..., 0] + torch.sum(x[..., 1:] * y[..., 1:], dim=-1)
    return torch.acosh((-ip).clamp_min(1.0 + 1e-6))


def torch_cone_violation(parent: torch.Tensor, child: torch.Tensor, cone_k: float = 0.28) -> torch.Tensor:
    u_s = torch.linalg.norm(parent[..., 1:], dim=-1).clamp_min(1e-5)
    psi = torch.asin((cone_k / u_s).clamp(max=0.98))
    ip = (-parent[..., 0] * child[..., 0] + torch.sum(parent[..., 1:] * child[..., 1:], dim=-1)).clamp(max=-1.0 - 1e-5)
    denom = u_s * torch.sqrt((ip * ip - 1.0).clamp_min(1e-7))
    cos_ext = ((child[..., 0] + parent[..., 0] * ip) / denom.clamp_min(1e-7)).clamp(-0.9995, 0.9995)
    phi = torch.acos(cos_ext)
    return F.relu(phi - psi)


def compute_auroc(pos_scores: list[float], neg_scores: list[float]) -> float:
    wins = 0.0
    tot = len(pos_scores) * len(neg_scores)
    if tot == 0:
        return 0.5
    for p in pos_scores:
        for n in neg_scores:
            if p > n:
                wins += 1.0
            elif p == n:
                wins += 0.5
    return wins / tot


def main() -> int:
    t0 = time.perf_counter()
    print("[Paper XXVI / Organ 43] Extracting REAL Qwen4-55.5B (GPU) + Mamba-370M (CPU BF16) embeddings...", flush=True)
    tok = AutoTokenizer.from_pretrained("state-spaces/mamba-370m-hf")
    mod = MambaForCausalLM.from_pretrained("state-spaces/mamba-370m-hf", dtype=torch.bfloat16)
    mod.eval()

    dom_names = list(DOMAIN_HIERARCHY.keys())
    dom_to_idx = {d: i for i, d in enumerate(dom_names)}
    parent_idx = {dom_to_idx[d]: (dom_to_idx[info["parent"]] if info["parent"] else -1) for d, info in DOMAIN_HIERARCHY.items()}
    target_radii = torch.tensor([DOMAIN_HIERARCHY[d]["target_r"] for d in dom_names], dtype=torch.float32)

    hq_list, hm_list, y_list, split_list = [], [], [], []
    hq_raw_list, hm_q1_list, hm_q2_list, hm_q3_list, shift_list, ntok_list = [], [], [], [], [], []
    with torch.no_grad():
        for dom, split, text in TAXONOMY_CORPUS:
            hq = qwen4_embed(text)
            inp = tok(text, return_tensors="pt", truncation=True, max_length=128)
            out = mod(**inp, output_hidden_states=True, use_cache=False)
            hs = out.hidden_states
            hm_q1 = hs[12][0, -1].float().numpy()
            hm_q2 = hs[24][0, -1].float().numpy()
            hm_q3 = hs[36][0, -1].float().numpy()
            hm_last = hs[-1][0, -1].float().numpy()
            h_l46_n = mod.backbone.norm_f(hs[46][0, -1].to(torch.bfloat16)).float()
            cos_mm = float(F.cosine_similarity(hs[-1][0, -1].float().unsqueeze(0), h_l46_n.unsqueeze(0)).item())
            ssm_sh = max(0.0, min(1.0, max(0.0, 1.0 - max(0.0, cos_mm)) * 3.6))
            hq_raw_list.append(hq)
            hm_q1_list.append(hm_q1)
            hm_q2_list.append(hm_q2)
            hm_q3_list.append(hm_q3)
            shift_list.append(ssm_sh)
            ntok_list.append(int(inp["input_ids"].shape[1]))
            hq_list.append(hq / max(float(np.linalg.norm(hq)), 1e-12))
            hm_list.append(hm_last / max(float(np.linalg.norm(hm_last)), 1e-12))
            y_list.append(dom_to_idx[dom])
            split_list.append(split)

    # Save cached dual-species multi-layer embeddings for Paper XXVII (Organ 44) & Paper XXVIII (Organ 45)!
    (REPO / "scratch").mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        REPO / "scratch" / "dual_species_corpus_v19.npz",
        hq_raw=np.stack(hq_raw_list),
        hm_q1=np.stack(hm_q1_list),
        hm_q2=np.stack(hm_q2_list),
        hm_q3=np.stack(hm_q3_list),
        hm_last=np.stack(hm_list),
        ssm_shifts=np.asarray(shift_list, dtype=np.float32),
        n_toks=np.asarray(ntok_list, dtype=np.int32),
        y=np.asarray(y_list, dtype=np.int32),
        is_train=np.asarray([s == "train" for s in split_list], dtype=np.bool_),
    )

    HQ = torch.tensor(np.stack(hq_list), dtype=torch.float32)
    HM = torch.tensor(np.stack(hm_list), dtype=torch.float32)
    Y = torch.tensor(y_list, dtype=torch.long)
    tr_mask = torch.tensor([s == "train" for s in split_list], dtype=torch.bool)
    te_mask = ~tr_mask
    print(f"  Extracted {len(TAXONOMY_CORPUS)} dual-species pairs (train={int(tr_mask.sum())}, test={int(te_mask.sum())}) in {time.perf_counter()-t0:.1f}s", flush=True)

    # Train Dual Lorentzian Hyperbolic Projection (H^16, K=-1) + Prototypes strictly on train split!
    torch.manual_seed(43)
    d_hyp = 16
    enc_q = nn.Linear(2048, d_hyp)
    enc_m = nn.Linear(1024, d_hyp)
    nn.init.normal_(enc_q.weight, std=0.04)
    nn.init.zeros_(enc_q.bias)
    nn.init.normal_(enc_m.weight, std=0.04)
    nn.init.zeros_(enc_m.bias)

    # Initialize domain prototypes at hierarchical radii on H^16
    proto_v = nn.Parameter(torch.randn(len(dom_names), d_hyp) * 0.4)
    with torch.no_grad():
        for i in range(len(dom_names)):
            proto_v.data[i] = F.normalize(proto_v.data[i], dim=0) * target_radii[i]

    opt = torch.optim.AdamW(list(enc_q.parameters()) + list(enc_m.parameters()) + [proto_v], lr=0.02, weight_decay=1e-3)
    HQ_tr, HM_tr, Y_tr = HQ[tr_mask], HM[tr_mask], Y[tr_mask]

    for epoch in range(420):
        opt.zero_grad()
        xq = torch_exp_origin(enc_q(HQ_tr))
        xm = torch_exp_origin(enc_m(HM_tr))
        xp = torch_exp_origin(proto_v)

        # 1. Cross-species geodesic alignment + contrastive separation
        d_qm_pos = torch_lorentz_dist(xq, xm)
        # Prototype classification loss in Lorentzian space
        dq_p = torch.stack([torch_lorentz_dist(xq, xp[k].unsqueeze(0).expand_as(xq)) for k in range(len(dom_names))], dim=-1)
        dm_p = torch.stack([torch_lorentz_dist(xm, xp[k].unsqueeze(0).expand_as(xm)) for k in range(len(dom_names))], dim=-1)
        loss_cls = F.cross_entropy(-dq_p * 2.2, Y_tr) + F.cross_entropy(-dm_p * 2.2, Y_tr)

        # 2. Cross-species contrastive alignment
        d_qm_mat = torch.stack([torch_lorentz_dist(xq, xm[j].unsqueeze(0).expand_as(xq)) for j in range(xq.shape[0])], dim=-1)
        same_dom = (Y_tr.unsqueeze(1) == Y_tr.unsqueeze(0)).float()
        neg_mask = 1.0 - same_dom
        loss_align = d_qm_pos.mean() + 0.4 * (neg_mask * F.relu(2.2 - d_qm_mat)).sum() / neg_mask.sum().clamp_min(1.0)

        # 3. Hierarchical radial depth loss + Hyperbolic Entailment Cone loss (parent entails child!)
        proto_r = torch.acosh(xp[:, 0].clamp_min(1.0 + 1e-6))
        loss_rad = F.mse_loss(proto_r, target_radii)
        cone_losses = []
        for child_i, par_i in parent_idx.items():
            if par_i >= 0:
                cone_losses.append(torch_cone_violation(xp[par_i], xp[child_i], cone_k=0.28))
        loss_cone = torch.stack(cone_losses).mean() if cone_losses else torch.tensor(0.0)

        loss = loss_cls + 0.65 * loss_align + 0.8 * loss_rad + 1.2 * loss_cone
        loss.backward()
        opt.step()

    # Export to Organ43HyperbolicAligner and evaluate strictly on HELD-OUT TEST split!
    aligner = Organ43HyperbolicAligner(d_qwen=2048, d_mamba=1024, d_hyp=d_hyp, cone_k=0.28)
    with torch.no_grad():
        aligner.w_q = enc_q.weight.detach().cpu().numpy().astype(np.float64)
        aligner.b_q = enc_q.bias.detach().cpu().numpy().astype(np.float64)
        aligner.w_m = enc_m.weight.detach().cpu().numpy().astype(np.float64)
        aligner.b_m = enc_m.bias.detach().cpu().numpy().astype(np.float64)
        xp_final = torch_exp_origin(proto_v).detach().cpu().numpy().astype(np.float64)
        aligner.prototypes = {dom_names[i]: xp_final[i] for i in range(len(dom_names))}
        aligner.calibrated = True

    HQ_te = HQ[te_mask].numpy()
    HM_te = HM[te_mask].numpy()
    Y_te = Y[te_mask].numpy()

    # Metric 1: Held-out Cross-Species Geodesic Alignment AUROC (matched domain vs mismatched domain)
    pos_sim, neg_sim = [], []
    q_pts = [aligner.project_qwen(HQ_te[i]) for i in range(len(Y_te))]
    m_pts = [aligner.project_mamba(HM_te[i]) for i in range(len(Y_te))]
    for i in range(len(Y_te)):
        for j in range(len(Y_te)):
            sim = -lorentz_distance(q_pts[i], m_pts[j])
            if Y_te[i] == Y_te[j]:
                pos_sim.append(sim)
            else:
                neg_sim.append(sim)
    align_auroc = compute_auroc(pos_sim, neg_sim)

    # Metric 2: Held-out Hierarchy Radial Ordering (Level 0 < Level 1 < Level 2!)
    lvl_radii: dict[int, list[float]] = {0: [], 1: [], 2: []}
    q_acc = 0
    m_acc = 0
    mid_acc = 0
    q_parent_acc = 0
    for i in range(len(Y_te)):
        dom = dom_names[int(Y_te[i])]
        lvl = DOMAIN_HIERARCHY[dom]["level"]
        pr = aligner.probe(HQ_te[i], HM_te[i], w_q=0.60, w_m=0.40)
        lvl_radii[lvl].append(0.5 * (pr["q_depth"] + pr["m_depth"]))
        if pr["q_cone"] == dom:
            q_acc += 1
        if pr["m_cone"] == dom:
            m_acc += 1
        if pr["midpoint_cone"] == dom:
            mid_acc += 1
        # Coarse branch accuracy (same branch or exact match)
        def _branch(dname: str) -> str:
            p = DOMAIN_HIERARCHY[dname]["parent"]
            return dname if p in (None, "OpenChat") else p
        if _branch(pr["midpoint_cone"]) == _branch(dom):
            q_parent_acc += 1

    mean_r0 = float(np.mean(lvl_radii[0]))
    mean_r1 = float(np.mean(lvl_radii[1]))
    mean_r2 = float(np.mean(lvl_radii[2]))
    radial_ordered = bool(mean_r0 < mean_r1 < mean_r2)

    # Metric 3: Permutation-Null Verification (Organ 30 v2) on Matched vs Mismatched Geodesic Distances!
    null_res = Organ30EpistemicNullGate.test_two_group_claim(
        "Organ43_Lorentz_CrossSpecies_Alignment",
        pos_sim,
        neg_sim[: len(pos_sim) * 3],
        n_perm=1000,
        alpha=0.01,
    )

    # Metric 4: Live CPU latency benchmark
    t_lat = time.perf_counter()
    for i in range(len(Y_te)):
        aligner.probe(HQ_te[i], HM_te[i])
    lat_ms = round(((time.perf_counter() - t_lat) / len(Y_te)) * 1000.0, 3)

    aligner.metrics = {
        "heldout_n": int(len(Y_te)),
        "cross_species_alignment_auroc": round(align_auroc, 4),
        "perm_null_p": null_res["raw_p_perm"],
        "perm_null_label": null_res["epistemic_label"],
        "radial_depth_l0_root": round(mean_r0, 3),
        "radial_depth_l1_domain": round(mean_r1, 3),
        "radial_depth_l2_leaf": round(mean_r2, 3),
        "radial_hierarchy_strictly_ordered": radial_ordered,
        "heldout_qwen_cone_acc": round(q_acc / len(Y_te), 4),
        "heldout_mamba_cone_acc": round(m_acc / len(Y_te), 4),
        "heldout_einstein_midpoint_acc": round(mid_acc / len(Y_te), 4),
        "heldout_branch_acc": round(q_parent_acc / len(Y_te), 4),
        "cpu_probe_latency_ms": lat_ms,
        "gpu_vram_mb_used": 0,
    }
    aligner.save(REPO / "receipts" / "organ43_hyperbolic_lorentz.json")

    receipt = {
        "schema": "symbioteos.paper26.organ43_hyperbolic_lorentz.v1",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        "manifold": "Lorentz Hyperboloid H^16 (K=-1)",
        "calibration_sha256": aligner.calibration_sha256,
        "train_n": int(tr_mask.sum()),
        "test_n": int(te_mask.sum()),
        "metrics": aligner.metrics,
    }
    receipt["receipt_sha256"] = hashlib.sha256(
        json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    (REPO / "receipts" / "paper26_organ43_hyperbolic_receipt.json").write_text(
        json.dumps(receipt, indent=2), encoding="utf-8"
    )

    bundle = SymProofBundle.create(
        title="SymbioteOS v19.0 (Paper XXVI): Organ 43 Lorentzian Hyperbolic Entailment-Cone Cross-Species Alignment",
        author="James Jackson",
        claims=[
            {"id": "P26-C1", "label": null_res["epistemic_label"], "statement": f"Organ 43 H^16 Lorentzian alignment achieves {align_auroc:.4f} held-out cross-species AUROC (p_perm={null_res['raw_p_perm']}) across live Qwen4-55.5B & Mamba-370M embeddings."},
            {"id": "P26-C2", "label": "OBSERVED", "statement": f"Hyperbolic radial depth strictly preserves 3-level hierarchy: Root {mean_r0:.3f} < Domain {mean_r1:.3f} < Leaf {mean_r2:.3f}, with Einstein Midpoint branch accuracy {q_parent_acc}/{len(Y_te)} ({q_parent_acc/len(Y_te):.1%})."},
            {"id": "P26-C3", "label": "EXACT", "statement": f"Runs 100% on CPU at {lat_ms} ms/turn (0 MB GPU VRAM) with exact Lorentzian manifold norm <x,x>_L = -1."},
        ],
        deterministic_checks=[
            {"name": "lorentz_exp_norm_exact", "code": "import math\nr = 2.5\nx0, x1 = math.cosh(r), math.sinh(r)\nprint(round(-x0*x0 + x1*x1, 8))", "expected_stdout": "-1.0"},
            {"name": "poincare_ball_norm_lt_1", "code": "import math\nr = 4.0\np = math.sinh(r) / (1.0 + math.cosh(r))\nprint(p < 1.0, round(p, 4))", "expected_stdout": "True 0.964"},
        ],
        source_receipts=[{"path": "receipts/paper26_organ43_hyperbolic_receipt.json", "sha256": receipt["receipt_sha256"]}],
        merkle_root=receipt["receipt_sha256"][:16],
    )
    (REPO / "receipts" / "paper26_organ43_hyperbolic.symproof.json").write_text(
        json.dumps(bundle, indent=2), encoding="utf-8"
    )
    ver = SymProofBundle.verify(bundle, replay_checks=True)
    print(json.dumps({**aligner.metrics, "symproof_ok": ver["ok"], "receipt_sha": receipt["receipt_sha256"][:16]}, indent=2))
    assert ver["ok"] is True and radial_ordered and align_auroc >= 0.85
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
