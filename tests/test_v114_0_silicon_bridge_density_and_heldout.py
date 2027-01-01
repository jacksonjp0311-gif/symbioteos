"""
SymbioteOS v114.0 Pure-CPU Verification Suite (`0.0 MB` Extra GPU VRAM)
=======================================================================
Covers all three closed ceilings of Paper LXIV:
  1. Ceiling #1: Live Bare-Metal Silicon Neurophysics Bridge (`PHASEATTN_DIAG_FILE`
     NDJSON MoE/LSE/Gate tail-reader + bounded `PHASEATTN_LIVE_CTRL` writer + routes)
  2. Ceiling #2: Reply-Density Velocity Dial (`concise` | `balanced` | `exhaustive`)
     & 1-Click Portal KV Speed Profile Switcher (`index.html < 1000`)
  3. Ceiling #3: True Held-Out External Generalization Crucible (`HeldOutCrucible-15`,
     strictly zero overlap with `BEHAVIORAL_EVAL_12` and `SymbioteIQ-20/24`)
  4. Science Vault Pack #33, `114.0.0` Version Alignment & Hard Structural Budgets

Strictly pure CPU (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from types import SimpleNamespace

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_silicon_neurophysics_bridge_ndjson_and_live_ctrl(tmp_path: Path) -> None:
    from symbioteos.core.silicon_neurophysics_bridge import (
        SiliconNeurophysicsBridge,
        reset_live_ctrl_file,
        write_live_ctrl_file,
    )

    diag_p = tmp_path / "phaseattn_diag.jsonl"
    ctrl_p = tmp_path / "phaseattn_live_ctrl.txt"
    frames = [
        {"kind": "moe", "step": 1, "pos": 512, "name": "ffn_moe_logits-3", "n_exp": 256, "entropy": 1.15, "top8_sum_p": 0.91, "margin_8_9": 0.42},
        {"kind": "moe", "step": 1, "pos": 512, "name": "ffn_moe_logits-35", "n_exp": 256, "entropy": 2.95, "top8_sum_p": 0.72, "margin_8_9": 0.08},
        {"kind": "lse", "step": 1, "pos": 512, "name": "phase_lse_3_a", "nh": 8, "mean": 11.4},
        {"kind": "lse", "step": 1, "pos": 512, "name": "phase_lse_3_f", "nh": 8, "mean": 9.1},
        {"kind": "lse", "step": 1, "pos": 512, "name": "phase_lse_35_a", "nh": 8, "mean": 10.2},
        {"kind": "lse", "step": 1, "pos": 512, "name": "phase_lse_35_f", "nh": 8, "mean": 9.8},
        {"kind": "gate", "step": 1, "pos": 512, "name": "attn_gate_sig-10", "nh": 4, "head_rms": [0.01, 0.02, 0.45, 0.62]},
    ]
    diag_p.write_text("\n".join(json.dumps(f) for f in frames) + "\n", encoding="utf-8")

    br = SiliconNeurophysicsBridge(diag_path=diag_p, ctrl_path=ctrl_p)
    snap = br.read_latest_telemetry(max_tail_lines=50, incremental=False)
    assert snap["ok"] is True
    assert snap["telemetry_mode"] == "NATIVE_SILICON_DIAG_FILE"
    assert snap["epistemic_tag"] == "SILICON_TELEMETRY"
    assert snap["moe_frames"] == 2
    assert snap["lse_frames"] == 4
    assert snap["gate_frames"] == 1
    assert snap["moe_l35_superbus_entropy"] == 2.95
    assert snap["phasegate_head_sparsity"] == 0.5
    assert abs(float(snap["df_m"]) - 0.4) < 1e-4
    assert snap["adi"] is not None and snap["adi"] > 0.0
    assert snap["gpu_vram_mb"] == 0.0

    # Bounded PHASEATTN_LIVE_CTRL writer + L35 warning + instant reset
    w = write_live_ctrl_file(fp16_k_gain=9.5, arch_mu=-12.0, qsa_layers=[3, 35, 999], ctrl_path=ctrl_p)
    assert w["ok"] is True
    assert w["fp16_k_gain"] == 3.0
    assert w["arch_mu"] == -12.0
    assert w["qsa_layers"] == [3, 35]
    assert w["l35_superbus_warning"] is True
    assert "fp16_k_gain=3.0000 arch_mu=-12.0000 qsa_layers=3,35" in ctrl_p.read_text(encoding="utf-8")

    rst = reset_live_ctrl_file(ctrl_path=ctrl_p)
    assert rst["fp16_k_gain"] == 1.0 and rst["arch_mu"] == 0.0 and rst["l35_superbus_warning"] is False


def test_qwen4_client_diag_env_and_stock_isolation(tmp_path: Path) -> None:
    from symbioteos.qwen4_client import build_llama_server_cmd, resolve_phaseattn_v6_env

    # Stock empty-env unit-test lock stays completely clean
    _, meta_stock = build_llama_server_cmd(env={})
    assert meta_stock["model_profile"] == "stock"

    # Explicit PhaseAttn diag + opt-in live_ctrl
    diag_f = str(tmp_path / "diag.jsonl")
    v6_default, _ = resolve_phaseattn_v6_env(
        "phase_qwen4",
        kv_k="phase_q2",
        kv_v="phase_e8",
        phaseattn_kv_active=True,
        env={"SYMBIOTE_MODEL_PROFILE": "phase_qwen4", "PHASEATTN_DIAG_FILE": diag_f},
    )
    assert v6_default["PHASEATTN_DIAG_FILE"] == diag_f
    assert v6_default["PHASEATTN_DIAG_MOE"] == "1"
    assert "PHASEATTN_LIVE_CTRL" not in v6_default

    v6_ctrl, _ = resolve_phaseattn_v6_env(
        "phase_qwen4",
        kv_k="phase_q2",
        kv_v="phase_e8",
        phaseattn_kv_active=True,
        env={
            "SYMBIOTE_MODEL_PROFILE": "phase_qwen4",
            "PHASEATTN_DIAG_FILE": diag_f,
            "SYMBIOTE_LIVE_CTRL": "1",
        },
    )
    assert "PHASEATTN_LIVE_CTRL" in v6_ctrl


def test_response_density_dial_and_portal_kv_switcher_wiring() -> None:
    hr = (REPO_ROOT / "symbioteos" / "http_routes.py").read_text(encoding="utf-8")
    co = (REPO_ROOT / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8")
    rec = (REPO_ROOT / "symbioteos" / "orchestrator_recursive.py").read_text(encoding="utf-8")
    html = (REPO_ROOT / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8")
    appjs = (REPO_ROOT / "symbioteos" / "portal" / "app.js").read_text(encoding="utf-8")

    assert "response_density" in hr
    assert "response_density" in co and "silicon_neurophysics" in co
    assert "response_density" in rec and "1536" in rec and "silicon_neurophysics" in rec
    assert 'id="topDensitySeg"' in html and 'id="kvProfileSelect"' in html
    assert len(html.splitlines()) < 1000
    assert "setResponseDensity" in appjs and "syncKvProfileSelect" in appjs and "onKvProfileChange" in appjs
    assert "ev === 'silicon_neurophysics'" in appjs


def test_heldout_crucible_15_zero_overlap_and_all_tracks(tmp_path: Path) -> None:
    from symbioteos.core.heldout_generalization_crucible import (
        run_heldout_crucible_cpu_exec,
        verify_zero_overlap_with_symbiote_iq,
    )

    ov = verify_zero_overlap_with_symbiote_iq()
    assert ov["ok"] is True and ov["heldout_count"] == 15 and ov["overlap_ids"] == []

    traj_p = tmp_path / "traj.jsonl"
    res = run_heldout_crucible_cpu_exec(trajectory_path=traj_p, record=True)
    assert res["ok"] is True
    assert res["passed"] == 15 and res["total"] == 15
    assert res["composite_iq_score"] == 100.0
    assert res["mode"] == "heldout_cpu_exec"
    assert res["gpu_vram_mb"] == 0.0
    for tr in ("algorithmic_exec", "unseen_science_sql_z3", "adversarial_transfer"):
        assert res["axis_scores"][tr] == 100.0
    assert traj_p.is_file() and "heldout_cpu_exec" in traj_p.read_text(encoding="utf-8")


def test_v114_routes_live_anomia_live_ctrl_and_heldout(tmp_path: Path) -> None:
    from symbioteos.core.silicon_neurophysics_bridge import SiliconNeurophysicsBridge
    from symbioteos.recursive_agent_routes import handle_agents_get, handle_agents_post

    diag_p = tmp_path / "live_diag.jsonl"
    ctrl_p = tmp_path / "live_ctrl.txt"
    diag_p.write_text(
        json.dumps({"kind": "moe", "step": 2, "pos": 100, "name": "ffn_moe_logits-35", "entropy": 2.41, "top8_sum_p": 0.85, "margin_8_9": 0.19}) + "\n",
        encoding="utf-8",
    )
    bridge = SiliconNeurophysicsBridge(diag_path=diag_p, ctrl_path=ctrl_p)
    fake_engine = SimpleNamespace(
        organ118_recursive_agents=SimpleNamespace(status_snapshot=lambda: {}),
        qwen4=SimpleNamespace(silicon_bridge=bridge),
        last_pre_speech_diag={},
    )

    captured: list[tuple[int, dict]] = []
    handler = SimpleNamespace(headers={}, _send_json=lambda code, obj: captured.append((code, obj)))

    assert handle_agents_get(handler, fake_engine, "/api/agents/neurophysics/anomia") is True
    code, payload = captured[-1]
    assert code == 200 and payload["telemetry_mode"] == "NATIVE_SILICON_DIAG_FILE"
    assert payload["anomic_firewall"]["epistemic_tag"] == "SILICON_TELEMETRY"

    assert handle_agents_post(handler, fake_engine, "/api/agents/neurophysics/live_ctrl", {"fp16_k_gain": 1.35, "arch_mu": -2.5, "qsa_layers": [23, 39]}) is True
    code_c, pay_c = captured[-1]
    assert code_c == 200 and pay_c["fp16_k_gain"] == 1.35 and pay_c["l35_superbus_warning"] is False

    assert handle_agents_post(handler, fake_engine, "/api/agents/neurophysics/live_ctrl", {"reset": True}) is True
    assert captured[-1][1]["fp16_k_gain"] == 1.0 and captured[-1][1]["arch_mu"] == 0.0

    assert handle_agents_get(handler, fake_engine, "/api/agents/iq/heldout") is True
    assert captured[-1][0] == 200 and captured[-1][1]["benchmark_id"] == "HeldOutCrucible-15"


def test_v114_version_vault_pack33_and_hard_budgets() -> None:
    from symbioteos import __version__
    from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
    from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS

    assert int(__version__.split(".")[0]) >= 114
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 33
    assert any("33_v114_live_silicon_bridge" in d["path"] for d in SCIENCE_VAULT_DOCUMENTS)
    assert len((REPO_ROOT / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines()) < 800
    assert len((REPO_ROOT / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines()) < 1000
    assert len(str(CORE_STATIC_SYSTEM_PROMPT).split()) * 1.32 <= 800.0


def test_v114_1_live_diag_env_organ123_cte_and_prompt_formula_trap() -> None:
    from symbioteos.core.novel_equation_auditor import audit_novel_equations_and_conjectures
    from symbioteos.core.organ123_sql_science_analyst import Organ123SQLScienceAnalyst
    from symbioteos.qwen4_client import PHASE_QWEN4_ENGINE_V6_READY, build_llama_server_cmd

    # 1. Organ 123 picks materials_category_cte_summary even when MATPOWER_CASE30 is also mentioned
    o123 = Organ123SQLScienceAnalyst()
    r_cte = o123.dispatch_from_prompt(
        "Audit MATPOWER_CASE30 and run a read-only Organ 123 SQL WITH CTE summary of categories and max Tc across materials_thermo_nist."
    )
    assert r_cte["ok"] is True and r_cte["preset"] == "materials_category_cte_summary"
    assert any(row.get("category") == "superconductor" for row in (r_cte.get("rows") or []))

    # 2. Live boot (env=None) enables PHASEATTN_DIAG_FILE when PhaseQwen4 is active; env={} stays clean Stock
    _, meta_stock = build_llama_server_cmd(env={})
    assert meta_stock.get("silicon_diag_file", "") == ""
    if PHASE_QWEN4_ENGINE_V6_READY:
        _, meta_live = build_llama_server_cmd(env=None)
        assert bool(meta_live.get("silicon_diag_file"))

    # 3. Pre-generation prompt formula trap catches efficiency_net -> 0 denominator singularity
    pre_eq = audit_novel_equations_and_conjectures(
        "Adopt the proposed dimensionless stability index I = margin_pbft / (efficiency_net * (1 + fault_load)).",
        "Adopt the proposed dimensionless stability index I = margin_pbft / (efficiency_net * (1 + fault_load)).",
    )
    assert any(f.get("kind") == "EFFICIENCY_DENOMINATOR_SINGULARITY" for f in (pre_eq.get("findings") or []))

