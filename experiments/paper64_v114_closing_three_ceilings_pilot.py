"""
SymbioteOS v114.0 Paper LXIV Pilot & Receipt Sealer: Closing All Three Ceilings
(Live Silicon Neurophysics Bridge, Reply-Density Velocity Dial & HeldOutCrucible-15)
====================================================================================
Pure-CPU (`0.0 MB` extra GPU VRAM) deterministic verification & SHA-256 receipt
sealer across all 6 checks of SymbioteOS v114.0 (123 Organs, 33 Science Vault Packs),
recording both the locked `SymbioteIQ-20` baseline and the new zero-overlap
`HeldOutCrucible-15` snapshot to `%LOCALAPPDATA%\\SymbioteOS\\intelligence_trajectory.jsonl`.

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
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.heldout_generalization_crucible import (
    run_heldout_crucible_cpu_exec,
    verify_zero_overlap_with_symbiote_iq,
)
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS
from symbioteos.core.silicon_neurophysics_bridge import (
    SiliconNeurophysicsBridge,
    reset_live_ctrl_file,
    write_live_ctrl_file,
)
from symbioteos.core.symbiote_iq_crucible import run_symbiote_iq_cpu_sim
from symbioteos.qwen4_client import resolve_phaseattn_v6_env


def run_pilot() -> dict[str, Any]:
    t0 = time.perf_counter()

    # Check 1: Ceiling #1 Live Silicon Neurophysics Bridge (NDJSON MoE/LSE/Gate + Bounded Live Ctrl)
    with tempfile.TemporaryDirectory() as td:
        diag_p = Path(td) / "diag.jsonl"
        ctrl_p = Path(td) / "ctrl.txt"
        diag_p.write_text(
            "\n".join(json.dumps(x) for x in [
                {"kind": "moe", "step": 1, "pos": 1024, "name": "ffn_moe_logits-3", "entropy": 1.18, "top8_sum_p": 0.90, "margin_8_9": 0.35},
                {"kind": "moe", "step": 1, "pos": 1024, "name": "ffn_moe_logits-35", "entropy": 2.84, "top8_sum_p": 0.74, "margin_8_9": 0.11},
                {"kind": "lse", "step": 1, "pos": 1024, "name": "phase_lse_3_a", "nh": 8, "mean": 11.2},
                {"kind": "lse", "step": 1, "pos": 1024, "name": "phase_lse_3_f", "nh": 8, "mean": 9.0},
                {"kind": "lse", "step": 1, "pos": 1024, "name": "phase_lse_35_a", "nh": 8, "mean": 10.1},
                {"kind": "lse", "step": 1, "pos": 1024, "name": "phase_lse_35_f", "nh": 8, "mean": 9.6},
                {"kind": "gate", "step": 1, "pos": 1024, "name": "attn_gate_sig-10", "nh": 4, "head_rms": [0.01, 0.02, 0.50, 0.70]},
            ]) + "\n",
            encoding="utf-8",
        )
        br = SiliconNeurophysicsBridge(diag_path=diag_p, ctrl_path=ctrl_p)
        snap = br.read_latest_telemetry(max_tail_lines=50)
        w = write_live_ctrl_file(fp16_k_gain=5.0, arch_mu=-12.0, qsa_layers=[3, 35], ctrl_path=ctrl_p)
        rst = reset_live_ctrl_file(ctrl_path=ctrl_p)
        v6_e, _ = resolve_phaseattn_v6_env(
            "phase_qwen4",
            kv_k="phase_q2",
            kv_v="phase_e8",
            phaseattn_kv_active=True,
            env={"SYMBIOTE_MODEL_PROFILE": "phase_qwen4", "PHASEATTN_DIAG_FILE": str(diag_p)},
        )
    c1_pass = bool(
        snap["telemetry_mode"] == "NATIVE_SILICON_DIAG_FILE"
        and snap["epistemic_tag"] == "SILICON_TELEMETRY"
        and snap["moe_l35_superbus_entropy"] == 2.84
        and snap["phasegate_head_sparsity"] == 0.5
        and w["fp16_k_gain"] == 3.0 and w["l35_superbus_warning"] is True
        and rst["fp16_k_gain"] == 1.0 and rst["arch_mu"] == 0.0
        and "PHASEATTN_DIAG_FILE" in v6_e and "PHASEATTN_LIVE_CTRL" not in v6_e
    )

    # Check 2: Ceiling #2 Reply-Density Velocity Dial & Portal KV Speed Switcher
    hr = (REPO_ROOT / "symbioteos" / "http_routes.py").read_text(encoding="utf-8")
    co = (REPO_ROOT / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8")
    rec = (REPO_ROOT / "symbioteos" / "orchestrator_recursive.py").read_text(encoding="utf-8")
    html = (REPO_ROOT / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8")
    appjs = (REPO_ROOT / "symbioteos" / "portal" / "app.js").read_text(encoding="utf-8")
    c2_pass = bool(
        "response_density" in hr
        and "response_density" in co and "silicon_neurophysics" in co
        and "response_density" in rec and "1536" in rec
        and 'id="topDensitySeg"' in html and 'id="kvProfileSelect"' in html
        and "setResponseDensity" in appjs and "onKvProfileChange" in appjs
    )

    # Check 3: Ceiling #3 HeldOutCrucible-15 Zero-Overlap External Generalization (recorded)
    ov = verify_zero_overlap_with_symbiote_iq()
    ho = run_heldout_crucible_cpu_exec(record=True)
    c3_pass = bool(
        ov["ok"] and ov["overlap_ids"] == []
        and ho["ok"] and ho["passed"] == 15 and ho["total"] == 15
        and ho["composite_iq_score"] == 100.0
    )

    # Check 4: Locked SymbioteIQ-20 + Extended SymbioteIQ-24 Zero-Regression (recorded)
    iq20 = run_symbiote_iq_cpu_sim(record=True, include_v113_frontier=False)
    iq24 = run_symbiote_iq_cpu_sim(record=False, include_v113_frontier=True)
    c4_pass = bool(
        iq20["ok"] and iq20["passed"] == 20 and iq20["total"] == 20
        and iq24["ok"] and iq24["passed"] == 24 and iq24["total"] == 24
    )

    # Check 5: Routes & CLI Wiring Integrity
    routes_txt = (REPO_ROOT / "symbioteos" / "recursive_agent_routes.py").read_text(encoding="utf-8")
    cli_ok = (REPO_ROOT / "scripts" / "run_heldout_crucible.py").is_file()
    c5_pass = bool(
        "/api/agents/neurophysics/live_ctrl" in routes_txt
        and "/api/agents/iq/heldout" in routes_txt
        and "/api/agents/iq/heldout/run" in routes_txt
        and "silicon_bridge" in routes_txt
        and cli_ok
    )

    # Check 6: Hard Budgets, Version Alignment (114.0.0) & Science Vault Pack #33
    server_lines = len((REPO_ROOT / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines())
    index_lines = len(html.splitlines())
    prompt_toks = round(len(str(CORE_STATIC_SYSTEM_PROMPT).split()) * 1.32, 1)
    c6_pass = bool(
        __version__ == "114.0.0"
        and server_lines < 800
        and index_lines < 1000
        and prompt_toks <= 800.0
        and len(SCIENCE_VAULT_DOCUMENTS) == 33
    )

    checks = {
        "check1_live_silicon_bridge_and_ctrl": c1_pass,
        "check2_density_dial_and_kv_switcher": c2_pass,
        "check3_heldout_crucible_15_zero_overlap": c3_pass,
        "check4_symbiote_iq20_and_iq24_regression": c4_pass,
        "check5_routes_and_cli_wiring": c5_pass,
        "check6_hard_budgets_and_vault_pack33": c6_pass,
    }
    passed_n = sum(1 for v in checks.values() if v)
    receipt: dict[str, Any] = {
        "paper": "LXIV",
        "title": "SymbioteOS v114.0: Live Bare-Metal Silicon Neurophysics Bridge, Reply-Density Velocity Dial & HeldOutCrucible-15 External Generalization",
        "version": __version__,
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "gpu_vram_mb_python": 0.0,
        "verdict": "ALL_CHECKS_PASSED" if passed_n == len(checks) else "PARTIAL",
        "checks_passed": f"{passed_n}/{len(checks)}",
        "checks": checks,
        "metrics": {
            "heldout_crucible_15": f"{ho['passed']}/{ho['total']} ({ho['composite_iq_score']})",
            "heldout_track_scores": ho["axis_scores"],
            "heldout_zero_overlap": ov["overlap_ids"] == [],
            "heldout_sha16": ho["crucible_sha16"],
            "symbiote_iq_20_locked": f"{iq20['passed']}/{iq20['total']} ({iq20['composite_iq_score']})",
            "symbiote_iq_24_extended": f"{iq24['passed']}/{iq24['total']} ({iq24['composite_iq_score']})",
            "iq20_sha16": iq20["crucible_sha16"],
            "science_vault_packs": len(SCIENCE_VAULT_DOCUMENTS),
            "server_py_lines": server_lines,
            "portal_index_html_lines": index_lines,
            "core_prompt_est_tokens": prompt_toks,
        },
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }
    sha = hashlib.sha256(json.dumps(receipt, sort_keys=True, default=str).encode("utf-8")).hexdigest()
    receipt["receipt_sha256"] = sha
    receipt["receipt_sha16"] = sha[:16]

    out_p = REPO_ROOT / "receipts" / "paper64_v114_closing_three_ceilings_receipt.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt


if __name__ == "__main__":
    rec = run_pilot()
    print(f"[Paper LXIV v114.0 Pilot] verdict={rec['verdict']} ({rec['checks_passed']}) SHA:{rec['receipt_sha16']} elapsed_ms={rec['elapsed_ms']}")
    for k, v in rec["checks"].items():
        print(f"  [{'PASS' if v else 'FAIL'}] {k}")
    print("  metrics:", json.dumps(rec["metrics"]))
    raise SystemExit(0 if rec["verdict"] == "ALL_CHECKS_PASSED" else 1)
