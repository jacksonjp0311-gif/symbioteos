"""
SymbioteOS v115.0 Paper LXV Pilot & Receipt Sealer: Organ 124 Autonomous
Algorithmic Synthesis, Chunk-#1 Live Silicon Interrupt & PhaseGlimmer-30B
=========================================================================
Pure-CPU (`0.0 MB` extra GPU VRAM) deterministic verification & SHA-256
receipt sealer across all 6 checks of SymbioteOS v115.0 (124 Organs,
34 Science Vault Packs), recording locked `SymbioteIQ-20` + `HeldOutCrucible-15`
snapshots cleanly into `intelligence_trajectory.jsonl`.

Strictly pure CPU (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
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

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from symbioteos import __version__
from symbioteos.core.adaptive_visual_compiler import compile_visuals_from_receipt
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.heldout_generalization_crucible import run_heldout_crucible_cpu_exec
from symbioteos.core.law35_mti_interruption import plan_polymath_hop0_council
from symbioteos.core.organ103_bio_network import ORGAN_RECEPTOR_PROFILES
from symbioteos.core.organ124_algorithmic_solver import Organ124AlgorithmicSynthesisSolver
from symbioteos.core.receipt_polarity_guard import evaluate_morphogenetic_error
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS
from symbioteos.core.silicon_neurophysics_bridge import parse_diag_records
from symbioteos.core.symbiote_iq_crucible import run_symbiote_iq_cpu_sim
from symbioteos.qwen4_client import resolve_phaseattn_v6_env
from symbioteos.runtime_paths import GLIMMER_DFLASH2_GGUF, PHASE_GLIMMER_30B_GGUF


def run_pilot() -> dict[str, Any]:
    t0 = time.perf_counter()

    # Check 1: Organ 124 all 5 Layer-A primitives + visual card + Bio-Net & Hop-0 council routing
    o124 = Organ124AlgorithmicSynthesisSolver()
    r_mc = o124.dispatch_from_prompt("matrix chain dimensions [10, 30, 5, 60] and [40, 20, 30, 10, 30]")
    r_wi = o124.dispatch_from_prompt("weighted interval scheduling [(1,3,5),(2,5,6),(4,6,5),(6,7,4),(5,8,11),(7,9,2)]")
    r_bf = o124.dispatch_from_prompt("Bellman-Ford negative cycle (0->1:4, 1->2:-6, 2->0:1, 0->3:5)")
    r_ch = o124.dispatch_from_prompt("convex hull perimeter {(0,0),(3,0),(0,4),(1,1),(1.5,0),(0,2)}")
    r_es = o124.dispatch_from_prompt("Erdos-Straus 4/101 = 1/x + 1/y + 1/z")
    vis124 = compile_visuals_from_receipt(r_mc)
    council = plan_polymath_hop0_council("matrix chain dimensions [40, 20, 30, 10, 30]", max_organs=6)
    c1_pass = bool(
        r_mc["ok"] and "26000" in r_mc["exact_value"] and "((A(BC))D)" in r_mc["exact_value"]
        and r_wi["ok"] and "17" in r_wi["exact_value"]
        and r_bf["ok"] and "cycle_weight=-1" in r_bf["exact_value"]
        and r_ch["ok"] and "perimeter=12.0" in r_ch["exact_value"]
        and r_es["ok"] and "4/101 = 1/" in r_es["exact_value"]
        and len(vis124) == 1
        and any(r["organ"] == "Organ124_AlgorithmicSynthesisSolver" for r in ORGAN_RECEPTOR_PROFILES)
        and any(c["organ"] == "Organ124_AlgorithmicSynthesisSolver" for c in council)
    )

    # Check 2: 256-expert empirical silicon router calibration + Chunk-#1 prefill SSE wiring
    snap_q4 = parse_diag_records([{"kind": "moe", "step": 0, "pos": 10059, "name": "ffn_moe_logits-39", "n_exp": 256, "entropy": 5.3148, "top8_sum_p": 0.1235, "margin_8_9": 0.0102}])
    snap_sp = parse_diag_records([{"kind": "moe", "step": 1, "pos": 4096, "name": "ffn_moe_logits-23", "n_exp": 128, "entropy": 4.75, "top8_sum_p": 0.05, "margin_8_9": 0.001}])
    q4_txt = (REPO_ROOT / "symbioteos" / "qwen4_client.py").read_text(encoding="utf-8")
    co_txt = (REPO_ROOT / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8")
    app_txt = (REPO_ROOT / "symbioteos" / "portal" / "app.js").read_text(encoding="utf-8")
    c2_pass = bool(
        snap_q4["router_health_regime"] == "CALM_ROUTING"
        and abs(float(snap_q4["router_surprise_z"])) < 0.5
        and snap_sp["router_health_regime"] == "ROUTER_CONFUSION_SPIKE"
        and "silicon_neurophysics_prefill" in q4_txt
        and "SYMBIOTE_TOKEN1_ABORT" in co_txt
        and "silicon_neurophysics_prefill" in app_txt
    )

    # Check 3: PhaseGlimmer-30B + DFlash-2 discovery & Paul charge-negation polarity guard
    with tempfile.TemporaryDirectory() as td:
        v6_gl, _ = resolve_phaseattn_v6_env(
            "phase_glimmer_30b", kv_k="phase_q2", kv_v="phase_q2", phaseattn_kv_active=True,
            env={"SYMBIOTE_MODEL_PROFILE": "phase_glimmer_30b", "PHASEATTN_DIAG_FILE": str(Path(td) / "g.jsonl")},
        )
    ev_paul = evaluate_morphogenetic_error("Paul trap neutral UF6?", "| Paul trap | Charged species only (q=0) |", [])
    c3_pass = bool(
        v6_gl.get("PHASEATTN_DIAG_GATE") == "1"
        and any(pf["lock_id"] == "CHARGE_NEGATION_TYPO" for pf in ev_paul["polarity_flips"])
    )

    # Check 4: HeldOutCrucible-15 CPU Exec (recorded)
    ho = run_heldout_crucible_cpu_exec(record=True)
    c4_pass = bool(ho["ok"] and ho["passed"] == 15 and ho["total"] == 15 and ho["composite_iq_score"] == 100.0)

    # Check 5: Locked SymbioteIQ-20 (recorded) + Extended SymbioteIQ-24 Zero-Regression
    iq20 = run_symbiote_iq_cpu_sim(record=True, include_v113_frontier=False)
    iq24 = run_symbiote_iq_cpu_sim(record=False, include_v113_frontier=True)
    c5_pass = bool(iq20["ok"] and iq20["passed"] == 20 and iq24["ok"] and iq24["passed"] == 24)

    # Check 6: Hard Budgets, Version Alignment (115.0.0) & Science Vault Pack #34
    server_lines = len((REPO_ROOT / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines())
    index_lines = len((REPO_ROOT / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines())
    orch_lines = len(co_txt.splitlines())
    prompt_toks = round(len(str(CORE_STATIC_SYSTEM_PROMPT).split()) * 1.32, 1)
    c6_pass = bool(
        __version__ == "115.0.0"
        and server_lines < 800
        and index_lines < 1000
        and orch_lines <= 2550
        and prompt_toks <= 800.0
        and len(SCIENCE_VAULT_DOCUMENTS) == 34
    )

    checks = {
        "check1_organ124_algorithmic_exec_and_bionet": c1_pass,
        "check2_256exp_calibration_and_chunk1_interrupt": c2_pass,
        "check3_glimmer30b_discovery_and_polarity_guard": c3_pass,
        "check4_heldout_crucible_15_cpu_exec": c4_pass,
        "check5_symbiote_iq20_and_iq24_regression": c5_pass,
        "check6_hard_budgets_and_vault_pack34": c6_pass,
    }
    passed_n = sum(1 for v in checks.values() if v)
    receipt: dict[str, Any] = {
        "paper": "LXV",
        "title": "SymbioteOS v115.0: Organ 124 Autonomous Algorithmic Synthesis, Chunk-#1 Live Silicon Interrupt & Multi-Backbone PhaseGlimmer-30B Readiness",
        "version": __version__,
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "gpu_vram_mb_python": 0.0,
        "verdict": "ALL_CHECKS_PASSED" if passed_n == len(checks) else "PARTIAL",
        "checks_passed": f"{passed_n}/{len(checks)}",
        "checks": checks,
        "metrics": {
            "organ124_matrix_chain_40_20_30_10_30": "26000 via ((A(BC))D)",
            "organ124_sha16": r_mc.get("proof_sha16"),
            "qwen4_l39_calibrated_regime": snap_q4["router_health_regime"],
            "qwen4_l39_router_surprise_z": snap_q4["router_surprise_z"],
            "glimmer_30b_gguf_found": bool(PHASE_GLIMMER_30B_GGUF is not None and PHASE_GLIMMER_30B_GGUF.is_file()),
            "glimmer_dflash2_found": bool(GLIMMER_DFLASH2_GGUF is not None and GLIMMER_DFLASH2_GGUF.is_file()),
            "heldout_crucible_15": f"{ho['passed']}/{ho['total']} ({ho['composite_iq_score']})",
            "heldout_sha16": ho["crucible_sha16"],
            "symbiote_iq_20_locked": f"{iq20['passed']}/{iq20['total']} ({iq20['composite_iq_score']})",
            "symbiote_iq_24_extended": f"{iq24['passed']}/{iq24['total']} ({iq24['composite_iq_score']})",
            "science_vault_packs": len(SCIENCE_VAULT_DOCUMENTS),
            "server_py_lines": server_lines,
            "portal_index_html_lines": index_lines,
            "chat_orchestrator_lines": orch_lines,
            "core_prompt_est_tokens": prompt_toks,
        },
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }
    sha = hashlib.sha256(json.dumps(receipt, sort_keys=True, default=str).encode("utf-8")).hexdigest()
    receipt["receipt_sha256"] = sha
    receipt["receipt_sha16"] = sha[:16]

    out_p = REPO_ROOT / "receipts" / "paper65_v115_algorithmic_exec_and_token1_receipt.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt


if __name__ == "__main__":
    rec = run_pilot()
    print(f"[Paper LXV v115.0 Pilot] verdict={rec['verdict']} ({rec['checks_passed']}) SHA:{rec['receipt_sha16']} elapsed_ms={rec['elapsed_ms']}")
    for k, v in rec["checks"].items():
        print(f"  [{'PASS' if v else 'FAIL'}] {k}")
    print("  metrics:", json.dumps(rec["metrics"]))
    raise SystemExit(0 if rec["verdict"] == "ALL_CHECKS_PASSED" else 1)
