"""
SymbioteOS v99.0 (Paper XLIX) Deterministic Pure-CPU Verification Suite:
Shared-Hippocampus PHPKT001 Binary Codec, Algebraic Gauge Folding,
3 New Z3 SMT Proofs, Hybrid 1M-Token Horizon, PhaseQwen4 Runtime Profile,
Hippocampus Drawer UI & 3D Crystalline Core (0.0 MB Extra GPU VRAM).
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
from symbioteos.core.artifact_trace_service import (
    ArtifactService,
    TraceRecorder,
    build_a2a_agent_card,
    sanitize_public_text,
)
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.law35_mti_interruption import plan_polymath_hop0_council
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ103_bio_network import Organ103BioAutonomicNetwork
from symbioteos.core.organ117_phase_gauge_lattice_lab import Organ117PhaseGaugeLatticeLab
from symbioteos.core.phase_packet_bridge import (
    PACKET_MAGIC,
    compute_kv_invariance_audit,
    inspect_phase_packet,
    pack_numpy_phase_packet,
)
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS
from symbioteos.qwen4_client import build_llama_server_cmd

REPO = Path(__file__).resolve().parent.parent


def test_v99_phpkt001_codec_tamper_and_crystal_artifacts(tmp_path: Path):
    rng = np.random.Generator(np.random.PCG64(99001))
    pkt = tmp_path / "swarm_test.phasepkt"
    k_u8 = rng.integers(0, 256, size=(2, 32, 64), dtype=np.uint8)
    v_u8 = rng.integers(0, 256, size=(2, 32, 32), dtype=np.uint8)
    mu_k = rng.standard_normal((2, 256)).astype(np.float16)

    packed = pack_numpy_phase_packet(
        pkt,
        tensors={"L0.B0.k_packed": k_u8, "L0.B0.v_packed": v_u8, "L0.mu_k": mu_k},
        num_layers=10,
        seq_len=4096,
        bf16_equiv_bytes=10 * 2 * 4096 * 2 * 256 * 2,
        metadata={"kv_invariant": True},
    )
    assert packed["ok"] is True and packed["magic"] == PACKET_MAGIC.decode("ascii")

    insp = inspect_phase_packet(pkt, verify_sha256=True, load_tensors=True)
    assert insp["ok"] is True and insp["sha256_verified"] is True and insp["bounds_verified"] is True
    assert np.array_equal(insp["tensors"]["L0.B0.k_packed"], k_u8)
    assert np.array_equal(insp["tensors"]["L0.B0.v_packed"], v_u8)

    # Flip 1 bit in binary payload -> SHA-256 tamper guard must catch it!
    bad_pkt = tmp_path / "swarm_tampered.phasepkt"
    raw = bytearray(pkt.read_bytes())
    raw[-3] ^= 0x01
    bad_pkt.write_bytes(bytes(raw))
    insp_bad = inspect_phase_packet(bad_pkt, verify_sha256=True)
    assert insp_bad["ok"] is False and insp_bad["tamper_detected"] is True

    # ArtifactService kind="phasepkt" + Public Trace <HIPPOCAMPUS_CRYSTAL> sanitization
    svc = ArtifactService(root_dir=tmp_path / "arts")
    tr = TraceRecorder(root_dir=tmp_path / "arts")
    fake_crystal = "C:\\" + "Users" + "\\tester_local\\crystals\\qwen4_42k.phasepkt"
    art = svc.save_artifact(session_id="s99", kind="phasepkt", title="42K Crystal", content={"path": fake_crystal, "sha16": insp["payload_sha16"]})
    assert art["kind"] == "phasepkt"
    rec = tr.start_trace(goal=f"Handoff crystal {fake_crystal}", session_id="s99")
    tr.record_span(rec["trace_id"], parent_span_id=None, depth=0, agent_role="PlannerAgent", workflow_kind="PLAN_REACT", title="Seal Crystal", status="VERIFIED", artifact_refs=[art["artifact_id"]])
    tr.finish_trace(rec["trace_id"], status="COMPLETED")
    pub = tr.export_public_trace(rec["trace_id"], artifact_service=svc)
    pub_raw = json.dumps(pub)
    assert "tester_local" not in pub_raw and "<HIPPOCAMPUS_CRYSTAL>" in pub_raw
    assert sanitize_public_text(fake_crystal) == "<HIPPOCAMPUS_CRYSTAL>"

    card = build_a2a_agent_card(version=__version__)
    assert card["capabilities"]["sharedHippocampusPhasePkt"] is True
    assert card["capabilities"]["phasePktMagic"] == "PHPKT001"
    assert card["capabilities"]["maxOptInPhaseAttnContextTokens"] == 1048576


def test_v99_organ117_v2_gauge_folding_1m_horizon_and_3_z3_proofs():
    o117 = Organ117PhaseGaugeLatticeLab()
    o102 = Organ102FormalProofKernel()
    o103 = Organ103BioAutonomicNetwork()

    # 1. Exact Sigmoid-Gate diagonal commutation vs dense non-commutation + Cauchy-Schwarz QK/QSA water-filling
    r_gf = o117.execute({"action": "algebraic_gauge_fold_audit", "head_dim": 256, "rotary_dim": 64, "idx_dim": 128})
    assert r_gf["ok"] is True and r_gf["verifier_status"] == "EXACT_VERIFIED"
    gd = r_gf["result"]
    assert gd["sigmoid_diag_commutes"] is True and gd["sigmoid_diag_max_abs_err"] < 1e-10
    assert gd["dense_mix_violates_sigmoid_gate"] is True and gd["dense_mix_counterexample_err"] > 1e-2
    assert gd["qk_waterfill_exact"] is True and gd["qsa_idx_waterfill_exact"] is True
    assert gd["key_equalization_gain_x"] > 1.5 and gd["qsa_equalization_gain_x"] > 1.5

    # 2. Hybrid 30-DeltaNet + 10-Partial-RoPE + QSA 1M-token horizon
    r_1m = o117.execute({"action": "deltanet_hybrid_horizon_audit", "context_tokens": 1048576, "vram_budget_gb": 3.0})
    d1m = r_1m["result"]
    assert r_1m["ok"] is True and 25.0 <= d1m["fp16_total_gb"] <= 25.1
    assert d1m["profiles"]["phase_q2/e8 + folded_q2_idx (PhaseQwen4)"]["total_gb"] <= 2.90
    assert d1m["profiles"]["phase_e8/e8 + folded_q2_idx (1-bit apex)"]["total_gb"] <= 2.20
    assert 120.0 <= d1m["swarm_42k_crystal_mb"] <= 170.0

    # 3. Three new Organ 102 Z3 SMT formal proofs
    for preset in (
        "sigmoid_gate_diagonal_commutation",
        "cauchy_schwarz_waterfill_invariance",
        "kv_invariant_swarm_zero_drift",
    ):
        rp = o102.execute({"action": "prove_physics_domain", "preset": preset})
        assert rp["ok"] is True and rp["verdict"] == "PROVEN_UNSAT"

    # 4. KV-Invariant (0.0 drift) vs KV-Mutating shear negative control + Bio-Net Z3 reflex cascade
    r_inv = o117.execute({"action": "phasepkt_swarm_audit", "simulate_shear": False})
    assert r_inv["result"]["kv_invariant"] is True and r_inv["result"]["v_write_max_diff"] == 0.0
    r_shr = o117.execute({"action": "phasepkt_swarm_audit", "simulate_shear": True})
    assert r_shr["result"]["kv_invariant"] is False and r_shr["result"]["verdict"] == "KV_MUTATING_SHEAR"
    arcs = o103.execute_reflex_cascade(
        "Organ117_PhaseGaugeLatticeLab",
        r_shr,
        lambda org, pay: o102.execute(json.loads(pay)) if org == "Organ102_FormalProofKernel" else {"ok": False},
        user_message="Audit KV-mutating LoRA coordinate shear on PHPKT001 swarm handoff.",
    )
    assert any(a.get("cytokine") == "KV_INVARIANCE_VIOLATION" and (a.get("receipt") or {}).get("verdict") == "PROVEN_UNSAT" for a in arcs)

    # 5. Natural routing triggers Organ 117 on PhaseQwen4 / DeltaNet / PHPKT001 prompts
    council = [x["organ"] for x in plan_polymath_hop0_council("Verify PhaseQwen4 sigmoid-gate water-filling and PHPKT001 KV-invariant swarm handoff.", max_organs=6)]
    assert "Organ117_PhaseGaugeLatticeLab" in council


def test_v99_phaseqwen4_profile_ui_budgets_and_hygiene(tmp_path: Path):
    assert int(__version__.split(".")[0]) >= 99

    # 1. Default stock profile stays zero-regression f16 / 32768
    cmd_def, meta_def = build_llama_server_cmd(env={})
    assert meta_def["model_profile"] == "stock" and meta_def["kv_type"] == "f16" and meta_def["ctx_size"] == 32768

    # 2. Opt-in PhaseQwen4 1M-token profile + optional specialist LoRA hook
    fake_lora = tmp_path / "cortical_specialist.gguf"
    fake_lora.write_bytes(b"GGUF")
    cmd_pq, meta_pq = build_llama_server_cmd(
        env={
            "SYMBIOTE_MODEL_PROFILE": "phase_qwen4",
            "SYMBIOTE_CTX_SIZE": "1048576",
            "SYMBIOTE_LORA_PATH": str(fake_lora),
        }
    )
    assert meta_pq["model_profile"] == "phase_qwen4"
    assert meta_pq["kv_k"] == "phase_q2" and meta_pq["kv_v"] == "phase_e8"
    assert meta_pq["phaseattn_kv_active"] is True
    assert meta_pq["ctx_size"] == 1048576 and meta_pq["max_ctx_supported"] == 1048576
    assert meta_pq["lora_active"] is True and "--lora" in cmd_pq

    # 3. UI/3D Organism Hippocampus markers, Science Vault >= 19 packs, budgets & zero AI dashes
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 19
    assert len(CORE_STATIC_SYSTEM_PROMPT) / 4.0 <= 800.0
    assert len((REPO / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines()) < 800
    assert len((REPO / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines()) < 1000
    assert (REPO / "receipts" / "paper49_v99_shared_hippocampus_pilot_receipt.json").is_file()

    rec_js = (REPO / "symbioteos" / "portal" / "recursion_agents.js").read_text(encoding="utf-8")
    org3d_js = (REPO / "symbioteos" / "portal" / "organism3d.js").read_text(encoding="utf-8")
    assert "Hippocampus (.phasepkt)" in rec_js and "/api/agents/hippocampus/snapshot" in rec_js
    assert "bio:crystal_seal" in org3d_js and "bioState.crystalViz" in org3d_js

    for fp in (
        REPO / "symbioteos" / "core" / "phase_packet_bridge.py",
        REPO / "symbioteos" / "core" / "organ117_phase_gauge_lattice_lab.py",
        REPO / "symbioteos" / "recursive_agent_routes.py",
        REPO / "symbioteos" / "portal" / "recursion_agents.js",
        REPO / "docs" / "PAPER_XLIX_V99_SHARED_HIPPOCAMPUS_COGNITIVE_OS.md",
        REPO / "docs" / "paper-xlix-v99-shared-hippocampus-cognitive-os.html",
        REPO / "README.md",
    ):
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt and (chr(38) + "mdash;") not in txt and (chr(38) + "ndash;") not in txt, f"AI dash in {fp}"
