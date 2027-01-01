"""
SymbioteOS v117.0 Paper LXVII Pilot & Receipt Sealer: Adversarial 2-Round
Scientific Discovery Lab, Stage-0 Schema Peek, Proposer vs. Hostile
Experimentalist Separation & Alienware Discovery Cockpit (`0.0 MB` VRAM)
=========================================================================
Pure-CPU deterministic verification & SHA-256 receipt sealer across all 6
checks of SymbioteOS v117.0 (124 Organs, 36 Science Vault Packs).

Strictly pure CPU (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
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
from symbioteos.core.autonomous_discovery_loop import (
    AutonomousDiscoveryLoop,
    _detect_round_confounds,
    audit_kill_test_script,
    format_discovery_markdown,
)
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.heldout_generalization_crucible import run_heldout_crucible_cpu_exec
from symbioteos.core.organ_db_hub import OrganDBHub
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS, recall_science_vault_fast
from symbioteos.core.symbiote_iq_crucible import run_symbiote_iq_cpu_sim


def run_pilot() -> dict[str, Any]:
    t0 = time.perf_counter()

    # Check 1: Stage-0 Empirical Data-Shape Peek + Confound Detection
    with tempfile.TemporaryDirectory() as td:
        db_dir = Path(td) / "db"
        OrganDBHub(db_dir=db_dir)
        dl = AutonomousDiscoveryLoop(db_dir=db_dir, notebook_path=Path(td) / "nb.jsonl")
        peek = dl._stage0_schema_peek("Mine non-cuprate, non-iron superconductor outliers in materials_thermo_nist")
        conf = _detect_round_confounds(
            "Mine non-cuprate superconductors",
            [{"ok": True, "rows": [{"formula": "Y1Ba2Cu3O7", "tc_k": 93.0, "density_kg_m3": 0.0}] * 5}],
            [],
        )
    c1_pass = bool(
        "materials_thermo_nist" in peek["tables_peeked"]
        and any("formula NOT LIKE '%Cu%'" in h for h in peek["filter_hygiene_hints"])
        and any("CONFOUND_CUPRATE_LEAKAGE" in c for c in conf)
        and any("CONFOUND_ZERO_METADATA_COL" in c for c in conf)
    )

    # Check 2: Static Anti-Collusion AST Audit (blocks hardcoded passes & row overwrites; accepts genuine empirical scripts)
    ast_bad1 = audit_kill_test_script("import json\nprint(json.dumps({'verdict': 'SURVIVED'}))", require_injected_rows=True)
    ast_bad2 = audit_kill_test_script("import json\nALL_ROWS = []\nassert True\nprint(json.dumps({'verdict': 'SURVIVED' if ALL_ROWS else 'FALSIFIED'}))", require_injected_rows=True)
    ast_good = audit_kill_test_script(
        "import json\nvals = [float(r['tc_k']) for r in ALL_ROWS if 'tc_k' in r]\nassert len(vals) >= 1\nprint(json.dumps({'verdict': 'SURVIVED' if max(vals) > 40 else 'FALSIFIED'}))",
        require_injected_rows=True,
    )
    c2_pass = bool((not ast_bad1["ok"]) and (not ast_bad2["ok"]) and ast_bad2["overwrites_injected_rows"] and ast_good["ok"])

    # Check 3: Residual-Driven 2-Round Adversarial Loop (separated Proposer vs Hostile + injected ROWS + SHA-256 chain)
    with tempfile.TemporaryDirectory() as td:
        db_dir = Path(td) / "db"
        OrganDBHub(db_dir=db_dir)
        dl2 = AutonomousDiscoveryLoop(db_dir=db_dir, notebook_path=Path(td) / "nb2.jsonl")
        disc = dl2.run_discovery_mission("Mine non-cuprate, non-iron superconductor outliers across materials_thermo_nist", max_rounds=2, record_notebook=True)
        chain_ok = dl2.notebook.verify_chain()["ok"]
        md_txt = format_discovery_markdown(disc)
    c3_pass = bool(
        disc["ok"]
        and disc["round_count"] == 2
        and disc["proposer_falsifier_separated"] is True
        and disc["injected_rows_verified"] is True
        and disc["survived_count"] >= 2
        and disc["falsified_count"] >= 1
        and chain_ok
        and "\u2014" not in md_txt and "\u2013" not in md_txt
    )

    # Check 4: Alienware Discovery Lab Cockpit UI (DOM-safe, node --check, zero innerHTML, zero AI dashes)
    js_p = REPO_ROOT / "symbioteos" / "portal" / "discovery_lab.js"
    css_p = REPO_ROOT / "symbioteos" / "portal" / "discovery_lab.css"
    idx_txt = (REPO_ROOT / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8")
    js_txt = js_p.read_text(encoding="utf-8")
    css_txt = css_p.read_text(encoding="utf-8")
    node_cp = subprocess.run(["node", "--check", str(js_p)], capture_output=True, text=True, check=False)
    c4_pass = bool(
        js_p.is_file() and css_p.is_file()
        and node_cp.returncode == 0
        and "innerHTML" not in js_txt
        and "\u2014" not in js_txt and "\u2013" not in js_txt
        and "\u2014" not in css_txt and "\u2013" not in css_txt
        and "discoveryLabPanel" in idx_txt
        and "/static/discovery_lab.js" in idx_txt
    )

    # Check 5: HeldOutCrucible-15 + SymbioteIQ-20 + SymbioteIQ-24 Zero-Regression
    ho = run_heldout_crucible_cpu_exec(record=True)
    iq20 = run_symbiote_iq_cpu_sim(record=True, include_v113_frontier=False)
    iq24 = run_symbiote_iq_cpu_sim(record=False, include_v113_frontier=True)
    c5_pass = bool(ho["ok"] and ho["passed"] == 15 and iq20["ok"] and iq20["passed"] == 20 and iq24["ok"] and iq24["passed"] == 24)

    # Check 6: Hard Budgets, Version Alignment (117.0.0) & Science Vault Pack #36
    server_lines = len((REPO_ROOT / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines())
    index_lines = len(idx_txt.splitlines())
    orch_lines = len((REPO_ROOT / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8").splitlines())
    prompt_toks = round(len(str(CORE_STATIC_SYSTEM_PROMPT).split()) * 1.32, 1)
    rec_v36 = recall_science_vault_fast("two-round discovery schema peek hostile experimentalist anti-collusion rows_by_label", top_k=2)
    c6_pass = bool(
        __version__ == "117.0.0"
        and server_lines < 800
        and index_lines < 1000
        and orch_lines <= 2550
        and prompt_toks <= 800.0
        and len(SCIENCE_VAULT_DOCUMENTS) == 36
        and "36_v117_adversarial_two_round_discovery_lab" in rec_v36
    )

    checks = {
        "check1_stage0_schema_peek_and_confound_detector": c1_pass,
        "check2_anti_collusion_ast_kill_test_audit": c2_pass,
        "check3_two_round_adversarial_discovery_and_notebook": c3_pass,
        "check4_alienware_discovery_lab_cockpit_ui": c4_pass,
        "check5_heldout15_and_symbiote_iq20_iq24_zero_regression": c5_pass,
        "check6_v117_version_pack36_and_hard_budgets": c6_pass,
    }
    passed_n = sum(1 for v in checks.values() if v)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)

    receipt: dict[str, Any] = {
        "schema": "symbioteos.paper67_v117_adversarial_discovery_receipt.v1",
        "paper": "Paper LXVII (SymbioteOS v117.0)",
        "version": __version__,
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "ok": passed_n == len(checks),
        "passed": passed_n,
        "total": len(checks),
        "checks": checks,
        "metrics": {
            "stage0_peek_ms": peek["elapsed_ms"],
            "discovery_rounds": disc["round_count"],
            "discovery_sql_ok": disc["sql_queries_ok"],
            "discovery_survived": disc["survived_count"],
            "discovery_falsified": disc["falsified_count"],
            "discovery_proof_sha16": disc["proof_sha16"],
            "proposer_falsifier_separated": disc["proposer_falsifier_separated"],
            "injected_rows_verified": disc["injected_rows_verified"],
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

    out_path = REPO_ROOT / "receipts" / "paper67_v117_adversarial_discovery_receipt.json"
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
