"""
SymbioteOS v113.0 Paper LXIII Pilot & Receipt Sealer: Neurophysics Velocity
Engine, Law XX Anomic Decoupling Firewall, 4-Cell Sheaf & PhaseGlimmer-30B
==========================================================================
Pure-CPU (`0.0 MB` extra GPU VRAM) deterministic verification & SHA-256
receipt sealer across all 5 pillars of SymbioteOS v113.0 (123 Organs,
32 Science Vault Packs), appending the locked `v113.0` SymbioteIQ snapshot
to `%LOCALAPPDATA%\\SymbioteOS\\intelligence_trajectory.jsonl`.

Strictly pure CPU (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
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
from symbioteos.core.anomic_decoupling_firewall import (
    compute_four_cell_sheaf,
    evaluate_anomic_decoupling,
    plan_live_neurophysics_actuation,
)
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.law35_mti_interruption import plan_polymath_hop0_council
from symbioteos.core.organ117_phase_gauge_lattice_lab import Organ117PhaseGaugeLatticeLab
from symbioteos.core.runtime_kv_profile import KV_PROFILES
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS
from symbioteos.core.symbiote_iq_crucible import run_symbiote_iq_cpu_sim
from symbioteos.orchestrator_recursive import apply_surgical_d2_patch
from symbioteos.qwen4_client import build_llama_server_cmd


def run_pilot() -> dict[str, Any]:
    t0 = time.perf_counter()

    # 1. Pillar 1: GPU & Pipeline Velocity Engine
    cmd, meta = build_llama_server_cmd(env={"SYMBIOTE_MODEL_PROFILE": "phase_qwen4"})
    _, meta_gl = build_llama_server_cmd(env={"SYMBIOTE_MODEL_PROFILE": "phase_glimmer_30b"})
    patched, n_patch = apply_surgical_d2_patch(
        "Section 1: S = 1 / eta_Carnot.\nSection 2: PBFT min_N = 19.",
        "<<<FIND>>>\nSection 1: S = 1 / eta_Carnot.\n<<<REPLACE>>>\nSection 1: S = eta_Carnot * mu_PBFT.\n<<<END>>>",
    )
    pc_txt = (REPO_ROOT / "symbioteos" / "persistence_calibration.py").read_text(encoding="utf-8")
    co_txt = (REPO_ROOT / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8")
    c1_pass = bool(
        meta["ubatch_size"] == 1024
        and meta["cache_reuse"] == 0
        and meta_gl["ubatch_size"] == 1024
        and "--ctx-checkpoints" in cmd and cmd[cmd.index("--ctx-checkpoints") + 1] == "4"
        and n_patch == 1 and "eta_Carnot * mu_PBFT" in patched
        and "node_rec.node_hash" in pc_txt
        and "_run_hop0_bg" in co_txt
    )

    # 2. Pillar 2: Law XX Anomic Decoupling Firewall, 4-Cell Sheaf & Organ 104 Actuator
    an = evaluate_anomic_decoupling(early_presence=0.88, deep_payload=0.18, df_m=0.35, telemetry_mode="CPU_SIMULATION")
    sh4 = compute_four_cell_sheaf(early_presence=0.88, deep_payload=0.18, mamba_conf=0.80, npu_db_grounding=0.85)
    act = plan_live_neurophysics_actuation(anomia_eval=an, sheaf_4cell=sh4, cv_l23=5.1, antigen_cartridge="poison_mind_b")
    c2_pass = bool(
        an["anomia_alert"] is True
        and an["recommended_action"] == "INTERCEPT_TOKEN0_ORGAN_DB_RESCUE"
        and sh4["verdict"] == "ANOMIC_INTERNAL_SPLIT"
        and act["live_ctrl_env"]["PHASEATTN_QUARANTINE_MIND"] == "poison_mind_b"
        and act["live_ctrl_env"]["PHASEATTN_TEMP_PULSE_BETA"] > 1.0
    )

    # 3. Pillar 3: Organ 117 Law XIX ISO-MLA Parseval, X20 Super-Bus L35 & Muse-Glimmer-30B
    o117 = Organ117PhaseGaugeLatticeLab()
    r_mla = o117.execute({"action": "posthoc_mla_and_anomia_audit"})
    d_mla = r_mla.get("result") or {}
    r_gl = o117.execute({"action": "kv_vram_horizon_planner", "model_preset": "muse-glimmer-30b", "context_tokens": 1048576, "vram_budget_gb": 2.0})
    c3_pass = bool(
        r_mla.get("ok") and d_mla.get("parseval_exact") is True
        and "L35" in (d_mla.get("exempt_superbus_layers") or [])
        and r_gl.get("ok") and r_gl["result"]["fp16_kv_gb"] > 12.0
        and "fast_hybrid_64k" in KV_PROFILES and "phase_glimmer_30b" in KV_PROFILES
    )

    # 4. Pillar 4: Routing Gaps Closed (DeltaNet -> Organ 117 + X7 Z3, Mermaid Unescape)
    council = plan_polymath_hop0_council(
        "Store 256K tokens in tight VRAM on a 26B model and linearly average two frozen Qwen4 DeltaNet snapshots.",
        max_organs=6,
    )
    r_dn = o117.execute("Linearly average two frozen Qwen4 DeltaNet snapshots.")
    ac_js = (REPO_ROOT / "symbioteos" / "portal" / "adaptive_canvas.js").read_text(encoding="utf-8")
    c4_pass = bool(
        any(x["organ"] == "Organ117_PhaseGaugeLatticeLab" for x in council)
        and r_dn.get("reflex_cytokine") == "X7_SSM_NON_COMMUTATIVITY"
        and "_unescapeMermaidEntities" in ac_js
    )

    # 5. Pillar 5A: Locked SymbioteIQ-20 (recorded) + Extended SymbioteIQ-24 Frontier
    iq20 = run_symbiote_iq_cpu_sim(record=True, include_v113_frontier=False)
    iq24 = run_symbiote_iq_cpu_sim(record=False, include_v113_frontier=True)
    c5_pass = bool(
        iq20["ok"] and iq20["passed"] == 20 and iq20["total"] == 20
        and iq24["ok"] and iq24["passed"] == 24 and iq24["total"] == 24
    )

    # 6. Pillar 5B: Hard Budgets & Science Vault Pack #32
    server_lines = len((REPO_ROOT / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines())
    index_lines = len((REPO_ROOT / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines())
    prompt_toks = round(len(str(CORE_STATIC_SYSTEM_PROMPT).split()) * 1.32, 1)
    c6_pass = bool(
        __version__ == "113.0.0"
        and server_lines < 800
        and index_lines < 1000
        and prompt_toks <= 800.0
        and len(SCIENCE_VAULT_DOCUMENTS) >= 32
    )

    checks = {
        "pillar1_velocity_merkle_o1_and_surgical_d2": {
            "pass": c1_pass,
            "ubatch_size": meta["ubatch_size"],
            "ctx_checkpoints": 4,
            "spec_n_max": meta["spec_n_max"],
            "surgical_d2_applied": n_patch,
        },
        "pillar2_law20_anomic_firewall_and_4cell_sheaf": {
            "pass": c2_pass,
            "anomia_regime": an["regime"],
            "anomic_decoupling_index": an["anomic_decoupling_index"],
            "four_cell_verdict": sh4["verdict"],
            "actuator_directives": act["directives_count"],
            "firewall_sha16": an["proof_sha16"],
        },
        "pillar3_organ117_iso_mla_superbus_and_glimmer": {
            "pass": c3_pass,
            "raw_powerlaw_skew_x": d_mla.get("raw_powerlaw_block_skew_x"),
            "post_hadamard_skew_x": d_mla.get("post_hadamard_block_skew_x"),
            "parseval_l2_max_err": d_mla.get("parseval_l2_max_err"),
            "exempt_superbus_layers": d_mla.get("exempt_superbus_layers"),
            "glimmer_1m_fp16_gb": r_gl["result"]["fp16_kv_gb"],
            "kv_profiles": sorted(KV_PROFILES.keys()),
        },
        "pillar4_routing_gaps_and_mermaid_unescape": {
            "pass": c4_pass,
            "o117_deltanet_routed": any(x["organ"] == "Organ117_PhaseGaugeLatticeLab" for x in council),
            "x7_cytokine": r_dn.get("reflex_cytokine"),
            "mermaid_unescape_wired": "_unescapeMermaidEntities" in ac_js,
        },
        "pillar5_symbiote_iq20_locked_and_iq24_frontier": {
            "pass": c5_pass,
            "iq20_passed": f"{iq20['passed']}/{iq20['total']}",
            "iq20_sha16": iq20["crucible_sha16"],
            "iq24_passed": f"{iq24['passed']}/{iq24['total']}",
            "iq24_sha16": iq24["crucible_sha16"],
        },
        "pillar5_hard_budgets_and_vault32": {
            "pass": c6_pass,
            "version": __version__,
            "server_py_lines": server_lines,
            "index_html_lines": index_lines,
            "est_prompt_tokens": prompt_toks,
            "vault_packs": len(SCIENCE_VAULT_DOCUMENTS),
        },
    }
    passed = sum(1 for v in checks.values() if v["pass"])
    body: dict[str, Any] = {
        "schema": "symbioteos.paper63.v113.receipt.v1",
        "paper": "Paper LXIII",
        "version": __version__,
        "title": "Neurophysics Velocity Engine, Law XX Pre-Speech Anomic Decoupling Firewall, 4-Cell Internal+External Sheaf, Surgical D2 Repair & PhaseGlimmer-30B Readiness",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "passed": passed,
        "total": len(checks),
        "all_pass": passed == len(checks),
        "gpu_vram_mb": 0.0,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        "checks": checks,
    }
    sha = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    body["receipt_sha256"] = sha
    body["receipt_sha16"] = sha[:16]

    out_path = REPO_ROOT / "receipts" / "paper63_v113_neurophysics_velocity_receipt.json"
    out_path.write_text(json.dumps(body, indent=2), encoding="utf-8")
    return body


if __name__ == "__main__":
    res = run_pilot()
    print(json.dumps(res, indent=2))
    raise SystemExit(0 if res["all_pass"] else 1)
