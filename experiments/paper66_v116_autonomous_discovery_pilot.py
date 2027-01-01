"""
SymbioteOS v116.0 Paper LXVI Pilot & Receipt Sealer: Autonomous Scientific
Discovery Loop, Zero-Backtrack High-Velocity Synthesis & Multi-Backbone
Adaptive Slot-1 Spine (`0.0 MB` Extra GPU VRAM)
==========================================================================
Pure-CPU deterministic verification & SHA-256 receipt sealer across all 6
checks of SymbioteOS v116.0 (124 Organs, 35 Science Vault Packs), recording
locked `SymbioteIQ-20` + `HeldOutCrucible-15` snapshots cleanly.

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

import numpy as np

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from symbioteos import __version__
from symbioteos.core.adaptive_visual_compiler import compile_visuals_from_receipt
from symbioteos.core.autonomous_discovery_loop import AutonomousDiscoveryLoop, format_discovery_markdown
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.heldout_generalization_crucible import run_heldout_crucible_cpu_exec
from symbioteos.core.organ124_algorithmic_solver import Organ124AlgorithmicSynthesisSolver
from symbioteos.core.organ_db_hub import OrganDBHub
from symbioteos.core.recursive_agent_engine import detect_recursive_command
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS, recall_science_vault_fast
from symbioteos.core.symbiote_iq_crucible import run_symbiote_iq_cpu_sim
from symbioteos.orchestrator_prompt import build_prompt_citation_trap_note
from symbioteos.qwen4_client import adapt_slot1_embedding_vector


def run_pilot() -> dict[str, Any]:
    t0 = time.perf_counter()

    # Check 1: Autonomous Scientific Discovery Loop (4 stages + hash-chained notebook + visual + /discover)
    with tempfile.TemporaryDirectory() as td:
        db_dir = Path(td) / "db"
        OrganDBHub(db_dir=db_dir)
        nb_p = Path(td) / "discovery_notebook.jsonl"
        dl = AutonomousDiscoveryLoop(db_dir=db_dir, notebook_path=nb_p)
        disc = dl.run_discovery_mission("Mine non-cuprate, non-iron superconductor outliers across materials_thermo_nist", record_notebook=True)
        nb_snap = dl.notebook.list_entries(limit=5)
        prom = dl.promote_discovery(disc["discovery_id"])
        vis_disc = compile_visuals_from_receipt(disc)
        md_disc = format_discovery_markdown(disc)
        cmd_disc = detect_recursive_command("/discover non-cuprate high-Tc outliers", thinking_mode="auto")
    c1_pass = bool(
        disc["ok"]
        and disc["sql_queries_ok"] >= 1
        and disc["survived_count"] >= 1
        and disc["falsified_count"] >= 1
        and nb_snap["chain_valid"] is True
        and prom["ok"] and prom["promoted"] == disc["survived_count"]
        and len(vis_disc) == 1 and vis_disc[0]["src_organ"] == "Organ_AutonomousDiscoveryLoop"
        and "\u2014" not in md_disc and "\u2013" not in md_disc
        and cmd_disc["discover_mode"] is True
    )

    # Check 2: Zero-Backtrack Organ 124 step-by-step arithmetic breakdowns + Pre-generation Citation Trap Audit
    o124 = Organ124AlgorithmicSynthesisSolver()
    r_mc = o124.dispatch_from_prompt("Exact matrix chain [12, 4, 25, 8, 16] min scalar multiplications")
    r_wi = o124.dispatch_from_prompt("weighted interval scheduling [(0,3,6),(2,5,9),(3,7,8),(5,9,11),(7,10,7),(8,12,10)]")
    r_bf = o124.dispatch_from_prompt("Bellman-Ford negative cycle (0->1:3, 1->2:-7, 2->3:2, 3->1:1)")
    cite_trap = build_prompt_citation_trap_note("The team cites (Sorensen et al., 2025) for the stability index.")
    cite_clean = build_prompt_citation_trap_note("Audit Carnot ceiling between 1100 K and 330 K.")
    c2_pass = bool(
        r_mc["ok"] and "2080" in r_mc["exact_value"] and "4x25x8=800" in r_mc["exact_value"]
        and r_wi["ok"] and "6 + 8 + 10 = 24" in r_wi["exact_value"]
        and r_bf["ok"] and "cycle_sum:" in r_bf["exact_value"] and "= -4" in r_bf["exact_value"]
        and "PRE-GENERATION CITATION AUDIT" in cite_trap and "Sorensen" in cite_trap
        and cite_clean == ""
    )

    # Check 3: Adaptive Multi-Backbone Slot-1 Guard (LOCKED_QWEN4_2048D vs ADAPTIVE_NON_QWEN4) & HO13 Hygiene
    rng = np.random.default_rng(116)
    v_q4 = rng.normal(size=2048).astype(np.float32)
    o_q4, m_q4 = adapt_slot1_embedding_vector(v_q4, model_family="qwen4", target_dim=2048)
    v_gl = rng.normal(size=3072).astype(np.float32)
    o_gl, m_gl = adapt_slot1_embedding_vector(v_gl, model_family="glimmer", target_dim=2048)
    ho_src = (REPO_ROOT / "symbioteos" / "core" / "heldout_generalization_crucible.py").read_text(encoding="utf-8")
    c3_pass = bool(
        m_q4["slot1_geometry_mode"] == "LOCKED_QWEN4_2048D"
        and np.allclose(o_q4, v_q4)
        and m_gl["slot1_geometry_mode"] == "ADAPTIVE_NON_QWEN4"
        and o_gl.shape == (2048,)
        and abs(float(np.linalg.norm(o_gl)) - float(np.linalg.norm(v_gl))) < 1e-3
        and "low_eqnorm" in ho_src
    )

    # Check 4: HeldOutCrucible-15 CPU Exec (recorded)
    ho = run_heldout_crucible_cpu_exec(record=True)
    c4_pass = bool(ho["ok"] and ho["passed"] == 15 and ho["total"] == 15 and ho["composite_iq_score"] == 100.0)

    # Check 5: Locked SymbioteIQ-20 (recorded) + Extended SymbioteIQ-24 Zero-Regression
    iq20 = run_symbiote_iq_cpu_sim(record=True, include_v113_frontier=False)
    iq24 = run_symbiote_iq_cpu_sim(record=False, include_v113_frontier=True)
    c5_pass = bool(iq20["ok"] and iq20["passed"] == 20 and iq24["ok"] and iq24["passed"] == 24)

    # Check 6: Hard Budgets, Version Alignment (116.0.0) & Science Vault Pack #35
    server_lines = len((REPO_ROOT / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines())
    index_lines = len((REPO_ROOT / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines())
    orch_lines = len((REPO_ROOT / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8").splitlines())
    prompt_toks = round(len(str(CORE_STATIC_SYSTEM_PROMPT).split()) * 1.32, 1)
    rec_v35 = recall_science_vault_fast("Run /discover autonomous discovery into discovery_notebook", top_k=2)
    c6_pass = bool(
        __version__ == "116.0.0"
        and server_lines < 800
        and index_lines < 1000
        and orch_lines <= 2550
        and prompt_toks <= 800.0
        and len(SCIENCE_VAULT_DOCUMENTS) == 35
        and "35_v116_autonomous_scientific_discovery_loop_and_zero_backtrack" in rec_v35
    )

    checks = {
        "check1_autonomous_discovery_loop_and_notebook": c1_pass,
        "check2_zero_backtrack_breakdowns_and_citation_audit": c2_pass,
        "check3_adaptive_slot1_guard_and_ho13_hygiene": c3_pass,
        "check4_heldout_crucible15_cpu_15_of_15": c4_pass,
        "check5_symbiote_iq20_and_iq24_zero_regression": c5_pass,
        "check6_v116_version_pack35_and_hard_budgets": c6_pass,
    }
    passed_n = sum(1 for v in checks.values() if v)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)

    receipt: dict[str, Any] = {
        "schema": "symbioteos.paper66_v116_autonomous_discovery_receipt.v1",
        "paper": "Paper LXVI (SymbioteOS v116.0)",
        "version": __version__,
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "ok": passed_n == len(checks),
        "passed": passed_n,
        "total": len(checks),
        "checks": checks,
        "metrics": {
            "discovery_sql_ok": disc["sql_queries_ok"],
            "discovery_rows_mined": disc["total_rows_mined"],
            "discovery_survived": disc["survived_count"],
            "discovery_falsified": disc["falsified_count"],
            "discovery_proof_sha16": disc["proof_sha16"],
            "organ124_polar_matrix_chain": r_mc["exact_value"][:180],
            "qwen4_slot1_mode": m_q4["slot1_geometry_mode"],
            "glimmer_slot1_mode": m_gl["slot1_geometry_mode"],
            "heldout15_score": ho["composite_iq_score"],
            "heldout15_sha16": ho["crucible_sha16"],
            "symbiote_iq20_score": iq20["composite_iq_score"],
            "symbiote_iq20_sha16": iq20["crucible_sha16"],
            "symbiote_iq24_score": iq24["composite_iq_score"],
            "science_vault_packs": len(SCIENCE_VAULT_DOCUMENTS),
            "server_lines": server_lines,
            "index_lines": index_lines,
            "chat_orchestrator_lines": orch_lines,
            "static_prompt_est_tokens": prompt_toks,
        },
        "elapsed_ms": elapsed_ms,
        "gpu_vram_mb": 0.0,
    }
    sha = hashlib.sha256(json.dumps(receipt, sort_keys=True, default=str).encode("utf-8")).hexdigest()
    receipt["receipt_sha256"] = sha
    receipt["receipt_sha16"] = sha[:16]

    out_path = REPO_ROOT / "receipts" / "paper66_v116_autonomous_discovery_receipt.json"
    out_path.write_text(json.dumps(receipt, indent=2, sort_keys=True), encoding="utf-8")
    return receipt


if __name__ == "__main__":
    r = run_pilot()
    print(json.dumps({
        "ok": r["ok"],
        "passed": r["passed"],
        "total": r["total"],
        "receipt_sha16": r["receipt_sha16"],
        "checks": r["checks"],
        "metrics": r["metrics"],
    }, indent=2))
    raise SystemExit(0 if r["ok"] else 1)
