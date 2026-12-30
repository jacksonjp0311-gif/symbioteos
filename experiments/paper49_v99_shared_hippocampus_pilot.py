"""
Paper XLIX (SymbioteOS v99.0) Preregistered 10-Case Pure-CPU Pilot:
Shared-Hippocampus PHPKT001 Swarm Memory & Exact Algebraic Gauge Folding
========================================================================
Strictly 0.0 MB GPU VRAM (HIP/CUDA/ROCR_VISIBLE_DEVICES="-1").
Zero synthetic shortcuts: runs real PHPKT001 binary packing/tamper detection,
real Organ 117 v2 numerical linear-algebra audits, real Organ 102 Z3 SMT
proofs, real Organ 103 Bio-Net reflex cascades, and real ArtifactService
public-trace sanitization. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import numpy as np

from symbioteos.core.artifact_trace_service import (
    ArtifactService,
    TraceRecorder,
    build_a2a_agent_card,
)
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ103_bio_network import Organ103BioAutonomicNetwork
from symbioteos.core.organ117_phase_gauge_lattice_lab import Organ117PhaseGaugeLatticeLab
from symbioteos.core.phase_packet_bridge import (
    inspect_phase_packet,
    pack_numpy_phase_packet,
)

OUT_RECEIPT = REPO / "receipts" / "paper49_v99_shared_hippocampus_pilot_receipt.json"


def main() -> int:
    t0 = time.perf_counter()
    o117 = Organ117PhaseGaugeLatticeLab()
    o102 = Organ102FormalProofKernel()
    o103 = Organ103BioAutonomicNetwork()
    cases: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        rng = np.random.Generator(np.random.PCG64(99049))

        # Case 1: PHPKT001 zero-pickle binary pack + bit-exact round-trip
        pkt_path = tmp_dir / "qwen4_shared_hippocampus.phasepkt"
        k_packed = rng.integers(0, 256, size=(2, 64, 64), dtype=np.uint8)
        v_packed = rng.integers(0, 256, size=(2, 64, 32), dtype=np.uint8)
        k_rms = rng.uniform(0.5, 2.0, size=(2, 64)).astype(np.float16)
        v_rms = rng.uniform(0.5, 2.0, size=(2, 64)).astype(np.float16)
        mu_k = rng.standard_normal((2, 256)).astype(np.float16)
        bf16_equiv = 10 * 2 * 4096 * 2 * 256 * 2
        pack_info = pack_numpy_phase_packet(
            pkt_path,
            tensors={
                "L0.B0.k_packed": k_packed,
                "L0.B0.v_packed": v_packed,
                "L0.B0.k_rms": k_rms,
                "L0.B0.v_rms": v_rms,
                "L0.mu_k": mu_k,
            },
            num_layers=10,
            seq_len=4096,
            bf16_equiv_bytes=bf16_equiv,
            metadata={"kv_invariant": True, "agent_a": "PlannerAgent"},
        )
        insp = inspect_phase_packet(pkt_path, verify_sha256=True, load_tensors=True)
        rt_exact = bool(
            insp["ok"]
            and insp["sha256_verified"]
            and insp["bounds_verified"]
            and np.array_equal(insp["tensors"]["L0.B0.k_packed"], k_packed)
            and np.array_equal(insp["tensors"]["L0.B0.v_packed"], v_packed)
            and np.array_equal(insp["tensors"]["L0.mu_k"], mu_k)
        )
        cases.append({
            "id": "C1_PHPKT001_BitExact_RoundTrip",
            "group": "phpkt001_codec",
            "passed": rt_exact,
            "file_bytes": pack_info["file_bytes"],
            "payload_sha16": insp["payload_sha16"],
            "wire_compression_ratio": insp["wire_compression_ratio"],
        })

        # Case 2: 1-bit payload tamper detection
        tampered = tmp_dir / "tampered.phasepkt"
        raw_b = bytearray(pkt_path.read_bytes())
        raw_b[-5] ^= 0x01
        tampered.write_bytes(bytes(raw_b))
        insp_bad = inspect_phase_packet(tampered, verify_sha256=True)
        cases.append({
            "id": "C2_PHPKT001_OneBit_Tamper_Caught",
            "group": "phpkt001_codec",
            "passed": bool(insp_bad["ok"] is False and insp_bad["tamper_detected"] is True),
            "error": insp_bad.get("error", ""),
        })

        # Case 3 & 4: Sigmoid-Gate diagonal commutation vs dense counterexample + Cauchy-Schwarz QK/QSA water-filling
        r_gf = o117.execute({"action": "algebraic_gauge_fold_audit", "head_dim": 256, "rotary_dim": 64, "idx_dim": 128})
        gd = r_gf["result"]
        cases.append({
            "id": "C3_SigmoidGate_Diagonal_vs_Dense",
            "group": "algebraic_gauge_folding",
            "passed": bool(
                r_gf["ok"]
                and gd["sigmoid_diag_commutes"] is True
                and gd["sigmoid_diag_max_abs_err"] < 1e-10
                and gd["dense_mix_violates_sigmoid_gate"] is True
            ),
            "sigmoid_diag_err": gd["sigmoid_diag_max_abs_err"],
            "dense_mix_err": gd["dense_mix_counterexample_err"],
        })
        cases.append({
            "id": "C4_CauchySchwarz_QK_QSA_WaterFill",
            "group": "algebraic_gauge_folding",
            "passed": bool(
                gd["qk_waterfill_exact"] is True
                and gd["qsa_idx_waterfill_exact"] is True
                and gd["key_equalization_gain_x"] > 1.5
                and gd["qsa_equalization_gain_x"] > 1.5
                and gd["zero_fp16_drift_verified"] is True
            ),
            "qk_err": gd["qk_waterfill_max_abs_err"],
            "qsa_err": gd["qsa_idx_waterfill_max_abs_err"],
            "key_equalization_gain_x": gd["key_equalization_gain_x"],
            "qsa_equalization_gain_x": gd["qsa_equalization_gain_x"],
        })

        # Case 5: Hybrid 30-DeltaNet + 10-Partial-RoPE + QSA 1M-Token Horizon Audit
        r_1m = o117.execute({"action": "deltanet_hybrid_horizon_audit", "context_tokens": 1048576, "vram_budget_gb": 3.0})
        d1m = r_1m["result"]
        p_fold = d1m["profiles"]["phase_q2/e8 + folded_q2_idx (PhaseQwen4)"]
        p_apex = d1m["profiles"]["phase_e8/e8 + folded_q2_idx (1-bit apex)"]
        cases.append({
            "id": "C5_Hybrid1M_DeltaNet_PartialRoPE_Horizon",
            "group": "hybrid_1m_horizon",
            "passed": bool(
                r_1m["ok"]
                and d1m["fp16_total_gb"] > 25.0
                and p_fold["total_gb"] <= 3.0
                and p_apex["total_gb"] <= 2.3
                and d1m["swarm_42k_crystal_mb"] <= 175.0
            ),
            "fp16_total_gb": d1m["fp16_total_gb"],
            "phaseqwen4_q2_e8_gb": p_fold["total_gb"],
            "apex_e8_gb": p_apex["total_gb"],
            "swarm_42k_crystal_mb": d1m["swarm_42k_crystal_mb"],
            "swarm_42k_wire_cut_x": d1m["swarm_42k_wire_cut_x"],
        })

        # Cases 6, 7, 8: Three new Organ 102 Z3 SMT Formal Proofs
        for cid, preset in (
            ("C6_Z3_SigmoidGate_Diagonal_Commutation", "sigmoid_gate_diagonal_commutation"),
            ("C7_Z3_CauchySchwarz_WaterFill_Invariance", "cauchy_schwarz_waterfill_invariance"),
            ("C8_Z3_KV_Invariant_Swarm_ZeroDrift", "kv_invariant_swarm_zero_drift"),
        ):
            rp = o102.execute({"action": "prove_physics_domain", "preset": preset})
            cases.append({
                "id": cid,
                "group": "z3_formal_proofs",
                "passed": bool(rp.get("ok") and rp.get("verdict") == "PROVEN_UNSAT"),
                "verdict": rp.get("verdict", ""),
                "proof_sha16": str(rp.get("formal_proof_sha256") or "")[:16],
            })

        # Case 9: KV-Invariant (0.0 drift) vs KV-Mutating shear negative control + Bio-Net Z3 reflex cascade
        r_inv = o117.execute({"action": "phasepkt_swarm_audit", "simulate_shear": False})
        r_shr = o117.execute({"action": "phasepkt_swarm_audit", "simulate_shear": True})
        arcs = o103.execute_reflex_cascade(
            "Organ117_PhaseGaugeLatticeLab",
            r_shr,
            lambda org, pay: o102.execute(json.loads(pay)) if org == "Organ102_FormalProofKernel" else {"ok": False},
            user_message="Verify KV-mutating LoRA coordinate shear on PHPKT001 swarm handoff.",
        )
        reflex_z3_ok = any(
            a.get("cytokine") == "KV_INVARIANCE_VIOLATION"
            and (a.get("receipt") or {}).get("verdict") == "PROVEN_UNSAT"
            for a in arcs
        )
        cases.append({
            "id": "C9_Swarm_KVInvariant_vs_Shear_Reflex",
            "group": "swarm_invariance_reflex",
            "passed": bool(
                r_inv["result"]["kv_invariant"] is True
                and r_inv["result"]["k_write_max_diff"] == 0.0
                and r_inv["result"]["v_write_max_diff"] == 0.0
                and r_shr["result"]["kv_invariant"] is False
                and r_shr["result"]["verdict"] == "KV_MUTATING_SHEAR"
                and reflex_z3_ok
            ),
            "inv_max_diff": r_inv["result"]["v_write_max_diff"],
            "shear_v_cos": r_shr["result"]["v_cosine"],
            "bionet_z3_reflex_fired": reflex_z3_ok,
        })

        # Case 10: ADK kind="phasepkt" Artifact + Public Trace <HIPPOCAMPUS_CRYSTAL> sanitization + A2A card
        art_svc = ArtifactService(root_dir=tmp_dir / "arts")
        tr_rec = TraceRecorder(root_dir=tmp_dir / "arts")
        fake_crys = "C:\\" + "Users" + "\\bob_private\\crystals\\qwen4_42k.phasepkt"
        art = art_svc.save_artifact(
            session_id="pilot_v99",
            kind="phasepkt",
            title="Qwen4 42K Hippocampus Crystal",
            content={
                "path": fake_crys,
                "payload_sha16": insp["payload_sha16"],
                "seq_len": 4096,
                "kv_invariant": True,
            },
        )
        tr = tr_rec.start_trace(goal=f"Inspect crystal {fake_crys} with KV-invariant swarm.", session_id="pilot_v99")
        tr_rec.record_span(
            tr["trace_id"],
            parent_span_id=None,
            depth=0,
            agent_role="PlannerAgent",
            workflow_kind="PLAN_REACT",
            title="Seal PHPKT001 Crystal",
            status="VERIFIED",
            artifact_refs=[art["artifact_id"]],
        )
        tr_rec.finish_trace(tr["trace_id"], status="COMPLETED")
        pub = tr_rec.export_public_trace(tr["trace_id"], artifact_service=art_svc)
        pub_raw = json.dumps(pub)
        card = build_a2a_agent_card(version="99.0.0")
        cases.append({
            "id": "C10_ADK_Crystal_Artifact_Sanitization_A2A",
            "group": "adk_a2a_governance",
            "passed": bool(
                art["kind"] == "phasepkt"
                and pub is not None
                and "bob_private" not in pub_raw
                and "<HIPPOCAMPUS_CRYSTAL>" in pub_raw
                and card["capabilities"]["sharedHippocampusPhasePkt"] is True
                and card["capabilities"]["maxOptInPhaseAttnContextTokens"] == 1048576
            ),
            "artifact_id": art["artifact_id"],
            "public_trace_sha16": (pub or {}).get("public_trace_sha16", ""),
        })

    passed_n = sum(1 for c in cases if c["passed"])
    total_n = len(cases)
    receipt: dict[str, Any] = {
        "schema": "symbioteos.paper49.v99_shared_hippocampus_pilot_receipt.v1",
        "title": "Paper XLIX Preregistered 10-Case Shared-Hippocampus PHPKT001 & Algebraic Gauge Folding CPU Pilot",
        "ts": round(time.time(), 3),
        "gpu_vram_mb": 0.0,
        "summary": {
            "cases_total": total_n,
            "cases_passed": passed_n,
            "pass_rate_pct": round(100.0 * passed_n / max(1, total_n), 2),
            "overall_pass": bool(passed_n == total_n),
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        },
        "cases": cases,
    }
    sha = hashlib.sha256(json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    receipt["receipt_sha256"] = sha
    receipt["receipt_sha16"] = sha[:16]
    OUT_RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    OUT_RECEIPT.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(json.dumps({
        "overall_pass": receipt["summary"]["overall_pass"],
        "passed": f"{passed_n}/{total_n}",
        "elapsed_ms": receipt["summary"]["elapsed_ms"],
        "sha16": receipt["receipt_sha16"],
        "failed_ids": [c["id"] for c in cases if not c["passed"]],
    }, indent=2))
    return 0 if receipt["summary"]["overall_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
