"""
Paper L (SymbioteOS v100.0) Preregistered 12-Case Pure-CPU Pilot:
Closed-Loop Self-Auditing Novel-Equation Critic & D2 LATS Conjecture Repair
===========================================================================
Strictly 0.0 MB GPU VRAM (HIP/CUDA/ROCR_VISIBLE_DEVICES="-1").
Replays the exact 3 subtle conjecture slips observed in live open-frontier runs
(PTS dimensional leak 1/(bit * J), B_critical ln(1/(1-delta)) & budget-cancellation
inversions, and H^1 protein binding-pocket domain bleed), tests general AST
arithmetic & additive dimensional catches, proves closed-loop D2 LATS self-repair,
and enforces 0/3 (0.0%) false positives on clean physics/protein/conjecture controls.
Strictly zero AI dashes.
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

from symbioteos.core.artifact_trace_service import ArtifactService, TraceRecorder
from symbioteos.core.novel_equation_auditor import (
    audit_novel_equations_and_conjectures,
    safe_eval_numeric_expr,
)
from symbioteos.core.organ103_bio_network import READONLY_REFLEX_ORGANS
from symbioteos.core.organ113_crypto_pqc_systems_lab import Organ113CryptoPQCSystemsLab
from symbioteos.core.recursive_agent_engine import Organ118RecursiveAgentOrchestrator

OUT_RECEIPT = REPO / "receipts" / "paper50_v100_closed_loop_critic_pilot_receipt.json"

_REPLAY_V98_PROMPT = (
    "Attack the open problem of Epistemic Gauge-Symmetry Breaking under finite verification "
    "budget B across a 12-node PBFT swarm with Partial-RoPE KV memory and Carnot ceiling."
)

_REPLAY_V98_DRAFT_WITH_ALL_3_SLIPS = """
Definition of Symbols
- H^1_i: First Betti number of the binding-pocket cavity at probe i's local Rips complex. Dimensionless non-negative integer.
- D_K(i): Key-subspace quantization distortion sensitivity for probe i. Units: inverse bits (1/b).
- E_verify: Landauer verification cost per proof step. Units: Joules.
- eta_Carnot: Carnot efficiency ceiling. Dimensionless in [0,1].
- alpha_i: Shapley attribution weight. Dimensionless in [0,1].

PTS(i) = H^1_i * D_K(i) * alpha_i / (E_verify / eta_Carnot)

With probability p_inject = f*_Kelly / B, the undetected rate is R_zero <= (1 - p_inject)^B ~ exp(-f*_Kelly).
For acceptable false-negative rate delta = 0.05:
B_critical = f*_Kelly / ln(1 / (1 - delta))
"""

_REPAIRED_CONJECTURE_CLEAN = """
Definition of Symbols
- H^1_i: First Cech cohomology obstruction count on the cognitive graph at probe i. Dimensionless non-negative integer.
- D_K(i): Key-subspace quantization distortion sensitivity. Units: inverse bits (1/b).
- D_0: Reference Key sensitivity scale. Units: inverse bits (1/b).
- E_verify: Landauer verification cost per proof step. Units: Joules.
- E_0: Reference energy scale per audit step. Units: Joules.
- eta_Carnot: Carnot efficiency ceiling. Dimensionless in [0,1].
- alpha_i: Shapley attribution weight. Dimensionless in [0,1].

PTS_norm(i) = H^1_i * (D_K(i) / D_0) * alpha_i / ((E_verify / E_0) / eta_Carnot)

To hold undetected zero-curl probability exp(-k_rand) <= delta = 0.05, set expected random audits k_rand = ln(1 / 0.05) = 2.9957 per turn.
"""


def main() -> int:
    t0 = time.perf_counter()
    cases: list[dict[str, Any]] = []

    # Group 1 (4 cases): Exact replay of the live v98.0 conjecture slips
    r_v98 = audit_novel_equations_and_conjectures(_REPLAY_V98_PROMPT, _REPLAY_V98_DRAFT_WITH_ALL_3_SLIPS)
    kinds_v98 = [f["kind"] for f in r_v98["findings"]]
    pts_f = [f for f in r_v98["findings"] if f["kind"] == "DIMENSIONAL_UNNORMALIZED_SCORE"]
    cases.append({
        "id": "L1_PTS_Dimensional_Unnormalized_Score",
        "group": "v98_live_replay",
        "passed": bool(pts_f and pts_f[0].get("net_dimension") == "1/(bit * J)"),
        "net_dimension": pts_f[0].get("net_dimension", "") if pts_f else "",
    })
    inv_f = [f for f in r_v98["findings"] if f["kind"] == "BOUND_LIMIT_INVERSION" and "ln(1 / (1 - delta))" in f.get("formula", "")]
    cases.append({
        "id": "L2_TailBound_Inversion_B_critical",
        "group": "v98_live_replay",
        "passed": bool(len(inv_f) >= 1),
        "formula": inv_f[0].get("formula", "") if inv_f else "",
    })
    canc_f = [f for f in r_v98["findings"] if f["kind"] == "BOUND_LIMIT_INVERSION" and "c/B" in f.get("formula", "")]
    cases.append({
        "id": "L3_Budget_Cancellation_Trap",
        "group": "v98_live_replay",
        "passed": bool(len(canc_f) >= 1),
        "formula": canc_f[0].get("formula", "") if canc_f else "",
    })
    cases.append({
        "id": "L4_Symbol_Domain_Bleed_H1",
        "group": "v98_live_replay",
        "passed": bool("SYMBOL_DOMAIN_BLEED" in kinds_v98),
        "elapsed_ms": r_v98["elapsed_ms"],
    })

    # Group 2 (3 cases): General AST numeric slips, additive unit collisions & safe-AST security
    r_arith = audit_novel_equations_and_conjectures(
        "Derive tail audit count.",
        "Required random audits k_rand = ln(1 / 0.05) = 0.0513 per turn.\nCarnot check: 1 - 300/850 = 0.7200.",
    )
    arith_hits = [f for f in r_arith["findings"] if f["kind"] == "EQUATION_EVAL_MISMATCH"]
    cases.append({
        "id": "L5_Inline_Equation_Arithmetic_Slip",
        "group": "general_invariant_checks",
        "passed": bool(len(arith_hits) == 2),
        "catches": len(arith_hits),
    })

    r_add = audit_novel_equations_and_conjectures(
        "Couple energy and power.",
        "- E_tot: Energy budget. Units: Joules.\n- P_diss: Dissipation rate. Units: Watts.\nF_net = E_tot + P_diss\n",
    )
    add_hits = [f for f in r_add["findings"] if f["kind"] == "DIMENSIONAL_MISMATCH"]
    cases.append({
        "id": "L6_Additive_Dimensional_Collision",
        "group": "general_invariant_checks",
        "passed": bool(len(add_hits) >= 1),
        "detail": add_hits[0]["detail"] if add_hits else "",
    })

    inj_res = safe_eval_numeric_expr("__import__('os').system('echo blocked')")
    cases.append({
        "id": "L7_SafeAST_CodeInjection_Blocked",
        "group": "general_invariant_checks",
        "passed": bool(inj_res is None),
    })

    # Group 3 (2 cases): Full Closed-Loop Organ 118 D2 LATS Self-Repair
    with tempfile.TemporaryDirectory() as tmp:
        svc = ArtifactService(root_dir=Path(tmp))
        tr = TraceRecorder(root_dir=Path(tmp))
        orch = Organ118RecursiveAgentOrchestrator(artifact_service=svc, trace_recorder=tr, readonly_organs=READONLY_REFLEX_ORGANS)
        o113 = Organ113CryptoPQCSystemsLab()

        def _synth_v98_repair(g: str, recs: list, fb: str, it: int) -> str:
            return _REPLAY_V98_DRAFT_WITH_ALL_3_SLIPS if it == 1 else _REPAIRED_CONJECTURE_CLEAN

        res_cl1 = orch.run_recursive_workflow(
            goal="Verify PBFT N=12 f=4 consensus safety and propose an active gauge-breaking law.",
            session_id="pilot_v100",
            dispatch_organ_fn=lambda o, p: o113.execute(p),
            synthesize_fn=_synth_v98_repair,
        )
        cases.append({
            "id": "L8_ClosedLoop_D2_SelfRepair_All3Slips",
            "group": "closed_loop_d2_repair",
            "passed": bool(
                res_cl1["ok"]
                and res_cl1["status"] == "COMPLETED"
                and res_cl1["backtracks"] >= 1
                and res_cl1["max_depth_reached"] >= 2
                and res_cl1["critic"]["ok"] is True
            ),
            "backtracks": res_cl1["backtracks"],
            "max_depth": res_cl1["max_depth_reached"],
        })

        def _synth_arith_repair(g: str, recs: list, fb: str, it: int) -> str:
            if it == 1:
                return "Required audits k_rand = ln(1 / 0.05) = 1.45 per turn."
            return "Required audits k_rand = ln(1 / 0.05) = 2.9957 per turn."

        res_cl2 = orch.run_recursive_workflow(
            goal="Compute audit threshold and verify PBFT N=10 f=3 consensus.",
            session_id="pilot_v100",
            dispatch_organ_fn=lambda o, p: o113.execute(p),
            synthesize_fn=_synth_arith_repair,
        )
        cases.append({
            "id": "L9_ClosedLoop_D2_InlineMath_SelfRepair",
            "group": "closed_loop_d2_repair",
            "passed": bool(res_cl2["ok"] and res_cl2["backtracks"] == 1 and res_cl2["critic"]["ok"] is True),
            "backtracks": res_cl2["backtracks"],
        })

    # Group 4 (3 cases): Clean Negative Controls (Target: 0.0% False-Positive Rate!)
    r_ctrl1 = audit_novel_equations_and_conjectures(_REPLAY_V98_PROMPT, _REPAIRED_CONJECTURE_CLEAN)
    cases.append({
        "id": "L10_CleanControl_Normalized_Conjecture",
        "group": "negative_controls_zero_fpr",
        "passed": bool(r_ctrl1["ok"] is True and r_ctrl1["findings_count"] == 0),
        "findings_count": r_ctrl1["findings_count"],
    })

    r_ctrl2 = audit_novel_equations_and_conjectures(
        "Run a 3D protein geometry audit and simplicial binding-pocket cavity beta_1 on ubiquitin PDB 1UBQ.",
        "- H^1_i: First Betti number of the binding-pocket cavity in the protein Rips complex. Dimensionless integer.",
    )
    cases.append({
        "id": "L11_CleanControl_Protein_Prompt_BindingPocket",
        "group": "negative_controls_zero_fpr",
        "passed": bool(r_ctrl2["ok"] is True and r_ctrl2["findings_count"] == 0),
        "findings_count": r_ctrl2["findings_count"],
    })

    r_ctrl3 = audit_novel_equations_and_conjectures(
        "Check Carnot and Kelly sizing.",
        "eta_Carnot = 1 - 300/850 = 0.6471\nf* = (0.56 * 1.75 - 0.44) / 1.75 = 0.54 / 1.75 = 0.3086\nR_zero = exp(-0.3086) = 0.734\n",
    )
    cases.append({
        "id": "L12_CleanControl_Physics_Rounding",
        "group": "negative_controls_zero_fpr",
        "passed": bool(r_ctrl3["ok"] is True and r_ctrl3["findings_count"] == 0),
        "findings_count": r_ctrl3["findings_count"],
    })

    passed_n = sum(1 for c in cases if c["passed"])
    total_n = len(cases)
    neg_ctrl = [c for c in cases if c["group"] == "negative_controls_zero_fpr"]
    fp_n = sum(1 for c in neg_ctrl if not c["passed"])
    receipt: dict[str, Any] = {
        "schema": "symbioteos.paper50.v100_closed_loop_critic_pilot_receipt.v1",
        "title": "Paper L Preregistered 12-Case Closed-Loop Self-Auditing Novel-Equation Critic CPU Pilot",
        "ts": round(time.time(), 3),
        "gpu_vram_mb": 0.0,
        "summary": {
            "cases_total": total_n,
            "cases_passed": passed_n,
            "pass_rate_pct": round(100.0 * passed_n / max(1, total_n), 2),
            "false_positive_rate_pct": round(100.0 * fp_n / max(1, len(neg_ctrl)), 2),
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
        "fpr_pct": receipt["summary"]["false_positive_rate_pct"],
        "elapsed_ms": receipt["summary"]["elapsed_ms"],
        "sha16": receipt["receipt_sha16"],
        "failed_ids": [c["id"] for c in cases if not c["passed"]],
    }, indent=2))
    return 0 if receipt["summary"]["overall_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
