"""
SymbioteOS v102.0 Pure-CPU Verification Suite (0.0 MB Extra GPU VRAM):
Paper LII: Phase Memory Physics, Engine v8.0/v9.0 Bridge & Zero-Lag Sanctuary
- Organ 117 v3 3-regime C^1 Gumbel-REM Free-Energy Partition Bias, Needle-Poisoning
  Trap audit, 3-tier fractal chemical potential staircase, and Finite-Reliability
  Power-Law Context Horizon Law + Gemma 4 1.60x Algebraic K=V Fusion
- 2 new Organ 102 Z3 PROVEN_UNSAT theorems & Organ 103 automatic reflex arcs
- Engine v8.0 / v9.0 PHASEATTN_ARCH_LSE_BIAS, PHASEATTN_TIER_MODE, opt-in
  phase_gemma4_26b_a4b profile, and pre-GPU Project Brain cross-family guard
- Zero-Lag Sanctuary UI + Server invariants (O(N) frozen-block streaming, idle
  canvas sleep, typing blur-yield, tab-scoped sync, 1.5s /api/status TTL cache,
  quiet ConnectionAbortedError handling)
- 57/57 manifests, 51/51 RO parity, betti_0 == 1, 22 Vault packs, budgets, zero AI dashes.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

import numpy as np

from symbioteos import __version__
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.law35_mti_interruption import plan_polymath_hop0_council
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ103_bio_network import (
    READONLY_REFLEX_ORGANS,
    Organ103BioAutonomicNetwork,
)
from symbioteos.core.organ108_info_game_topology_lab import Organ108InfoGameTopologyLab
from symbioteos.core.organ117_phase_gauge_lattice_lab import Organ117PhaseGaugeLatticeLab
from symbioteos.core.organ_registry import OrganRegistry
from symbioteos.core.phase_packet_bridge import pack_phase_packet_v5_bytes
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS
from symbioteos.qwen4_client import Qwen4ExclusiveGPURuntime, build_llama_server_cmd

REPO = Path(__file__).resolve().parent.parent


def test_v102_version_and_budgets():
    assert int(__version__.split(".")[0]) >= 102
    assert len(CORE_STATIC_SYSTEM_PROMPT) / 4.0 <= 800.0
    assert len((REPO / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines()) < 800
    assert len((REPO / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines()) < 1000
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 22


def test_organ117_rem_spin_glass_and_context_horizon_law():
    o117 = Organ117PhaseGaugeLatticeLab()
    r_rem = o117.execute({"action": "rem_spin_glass_equilibrium", "alpha": 0.6801, "n_eff": 15695, "sigma0": 4.0})
    assert r_rem["ok"] is True
    d = r_rem["result"]
    assert d["c1_continuity_jump_nats"] < 1e-4
    assert d["naive_2regime_jump_nats"] > 0.20
    assert -4.5 <= d["delta_b_optimal_nats"] <= -3.0
    assert d["annealed_overshoot_nats"] > 0.0
    assert d["needle_poisoning_audit"]["needle_poisoned"] is True
    assert d["needle_poisoning_audit"]["poison_error_nats"] < -1.0
    st = d["fractal_3tier_staircase"]
    assert st["tier2_phase_e8_256k"]["delta_b_nats"] < st["tier1_phase_q2_32k"]["delta_b_nats"] < 0.0

    r_hz = o117.execute({"action": "context_horizon_law", "snr": 6.5, "z_delta": 1.645})
    assert r_hz["ok"] is True
    dh = r_hz["result"]
    assert dh["strictly_monotone_in_alpha"] is True
    assert dh["gemma4_256k_kv_fusion"]["algebraic_keqv_lossless_cut_x"] == 1.6
    assert dh["gemma4_256k_kv_fusion"]["e8_2kb_lut_32k_speedup_x"] == 2.1

    # Natural language multi-action dispatch + Hop-0 council routing
    prompt = "Audit Derrida REM spin-glass chemical potential lse_bias and Gemma 4 context horizon for 3-tier fractal memory."
    hits = plan_polymath_hop0_council(prompt, max_organs=6)
    assert any(h["organ"] == "Organ117_PhaseGaugeLatticeLab" for h in hits)
    r_nl = o117.execute(prompt)
    assert r_nl["ok"] is True
    assert "REM_Gumbel_C1(" in r_nl["exact_value"]
    assert "HorizonLaw(" in r_nl["exact_value"]


def test_organ102_two_new_rem_z3_proofs_and_organ103_reflexes():
    o102 = Organ102FormalProofKernel()
    for preset in ("rem_glass_liquid_c1_excess", "finite_reliability_horizon_monotonicity"):
        z = o102.execute({"action": "prove_physics_domain", "preset": preset})
        assert z["ok"] is True
        assert z["proven"] is True
        assert z["verdict"] == "PROVEN_UNSAT"
        assert len(z.get("formal_proof_sha256", "")) == 64

    o117 = Organ117PhaseGaugeLatticeLab()
    bio = Organ103BioAutonomicNetwork()
    r_rem = o117.execute({"action": "rem_spin_glass_equilibrium"})
    r_hz = o117.execute({"action": "context_horizon_law"})
    cy_rem = bio.extract_cytokines(r_rem, "REM spin glass")
    cy_hz = bio.extract_cytokines(r_hz, "context horizon")
    assert "REM_SPIN_GLASS_EQUILIBRIUM_CHECK" in cy_rem
    assert "CONTEXT_HORIZON_MONOTONICITY_CHECK" in cy_hz
    arcs_rem = bio.plan_reflex_arcs("Organ117_PhaseGaugeLatticeLab", r_rem, cy_rem, user_message="REM spin glass")
    arcs_hz = bio.plan_reflex_arcs("Organ117_PhaseGaugeLatticeLab", r_hz, cy_hz, user_message="context horizon")
    assert any("rem_glass_liquid_c1_excess" in str(a.get("payload", "")) for a in arcs_rem)
    assert any("finite_reliability_horizon_monotonicity" in str(a.get("payload", "")) for a in arcs_hz)


def test_engine_v8_v9_lse_bias_gemma4_profile_and_project_brain_family_guard(tmp_path):
    _, meta_flag = build_llama_server_cmd(env={"SYMBIOTE_MODEL_PROFILE": "phase_qwen4"})
    assert meta_flag["model_family"] == "qwen4"
    assert meta_flag["engine_v6_env"].get("PHASEATTN_ARCH_LSE_BIAS") is None

    _, meta_ext = build_llama_server_cmd(env={"SYMBIOTE_MODEL_PROFILE": "phase_qwen4_extreme"})
    assert meta_ext["engine_v6_env"].get("PHASEATTN_ARCH_LSE_BIAS") == "-0.5"

    _, meta_g4 = build_llama_server_cmd(env={
        "SYMBIOTE_MODEL_PROFILE": "phase_gemma4_26b_a4b",
        "SYMBIOTE_KV_K": "phase_e8",
        "SYMBIOTE_KV_V": "phase_e8",
        "SYMBIOTE_TIER_MODE": "3tier",
    })
    assert meta_g4["model_family"] == "gemma4"
    assert meta_g4["max_ctx_supported"] == 262144
    assert meta_g4["engine_v6_env"].get("PHASEATTN_ARCH_LSE_BIAS") == "-3.75"
    assert meta_g4["engine_v6_env"].get("PHASEATTN_TIER_MODE") == "3tier"

    _, meta_v9_auto = build_llama_server_cmd(env={
        "SYMBIOTE_MODEL_PROFILE": "phase_qwen4_extreme",
        "SYMBIOTE_ARCH_LSE_BIAS": "auto",
    })
    assert meta_v9_auto["engine_v6_env"].get("PHASEATTN_ARCH_LSE_BIAS") == "auto"

    # Cross-family guard rejects Gemma 4 crystal on Qwen4 runtime before GPU touch
    old_cdir = os.environ.get("SYMBIOTE_CRYSTAL_DIR")
    os.environ["SYMBIOTE_CRYSTAL_DIR"] = str(tmp_path)
    try:
        pkt = tmp_path / "gemma4_project.phasepkt"
        pack_phase_packet_v5_bytes(
            np.zeros(1024, dtype=np.float32).tobytes(),
            pkt,
            meta={"project_name": "Gemma4_Research", "model_family": "gemma4", "n_tokens": 512},
            dn_mode="q8_0",
        )
        rt = Qwen4ExclusiveGPURuntime()
        rt.model_profile = "phase_qwen4"
        rt.model_gguf_name = "PhaseQwen4-35B-A3B-Q4_K_M.gguf"
        res = rt.restore_hippocampus_crystal("gemma4_project.phasepkt")
        assert res["ok"] is False
        assert res.get("model_family_mismatch") is True
    finally:
        if old_cdir is None:
            os.environ.pop("SYMBIOTE_CRYSTAL_DIR", None)
        else:
            os.environ["SYMBIOTE_CRYSTAL_DIR"] = old_cdir


def test_zero_lag_sanctuary_invariants_registry_and_pilot_receipt():
    app_js = (REPO / "symbioteos" / "portal" / "app.js").read_text(encoding="utf-8")
    sci_js = (REPO / "symbioteos" / "portal" / "scidash.js").read_text(encoding="utf-8")
    rec_js = (REPO / "symbioteos" / "portal" / "recursion_agents.js").read_text(encoding="utf-8")
    css = (REPO / "symbioteos" / "portal" / "styles.css").read_text(encoding="utf-8")
    routes_py = (REPO / "symbioteos" / "http_routes.py").read_text(encoding="utf-8")

    assert "function splitCompletedMarkdownBlocks(" in app_js
    assert "function reconcileStreamingBodyIncremental(" in app_js
    assert "let _windowFocused = true;" in app_js
    assert "sym-typing" in app_js
    assert "body.sym-typing *" in css
    assert "if (_alienEnergy > 0.155 || isOff)" not in sci_js
    assert "inpProjectBrainName" in rec_js and "Mount Brain" in rec_js
    assert "_status_json_cache" in routes_py
    assert "ConnectionAbortedError" in routes_py

    reg = OrganRegistry()
    snap = reg.boot()
    assert snap["ok"] is True and snap["total_manifests"] == 57 and snap["readonly_reflex_count"] == 51
    assert set(reg.readonly_reflex_organs()) == set(READONLY_REFLEX_ORGANS)
    bio = Organ103BioAutonomicNetwork()
    topo = Organ108InfoGameTopologyLab().audit_organ_ecosystem_topology(receptors=bio.organ_names, synergy=bio.synergy)
    assert topo["ok"] is True and topo["betti_0"] == 1 and topo["isolated_orphans"] == []

    rec_p = REPO / "receipts" / "paper52_v102_phase_memory_physics_and_zero_lag_receipt.json"
    assert rec_p.exists()
    rec = json.loads(rec_p.read_text(encoding="utf-8"))
    assert rec["summary"]["cases_passed"] == 12 and rec["summary"]["cases_total"] == 12 and rec["summary"]["overall_pass"] is True


def test_v102_zero_ai_dashes():
    targets = [
        REPO / "symbioteos" / "core" / "organ117_phase_gauge_lattice_lab.py",
        REPO / "symbioteos" / "core" / "organ102_formal_proof_kernel.py",
        REPO / "symbioteos" / "qwen4_client.py",
        REPO / "symbioteos" / "http_routes.py",
        REPO / "symbioteos" / "portal" / "app.js",
        REPO / "symbioteos" / "portal" / "scidash.js",
        REPO / "symbioteos" / "portal" / "recursion_agents.js",
        REPO / "symbioteos" / "portal" / "styles.css",
        REPO / "docs" / "PAPER_LII_V102_PHASE_MEMORY_PHYSICS_AND_ZERO_LAG.md",
        REPO / "docs" / "paper-lii-v102-phase-memory-physics-and-zero-lag.html",
        REPO / "experiments" / "paper52_v102_phase_memory_physics_pilot.py",
    ]
    for p in targets:
        txt = p.read_text(encoding="utf-8")
        assert chr(0x2014) not in txt, f"Em dash found in {p}"
        assert chr(0x2013) not in txt, f"En dash found in {p}"
        assert ("&" + "mdash;") not in txt, f"HTML em dash entity found in {p}"
        assert ("&" + "ndash;") not in txt, f"HTML en dash entity found in {p}"
