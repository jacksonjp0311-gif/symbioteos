"""
SymbioteOS v100.0 (Paper L) Pure-CPU Verification Suite:
Closed-Loop Self-Auditing Novel-Equation Critic (Safe-AST Inline Math,
5-Axis Dimensional Algebra, Tail-Bound/Budget-Cancellation Checks,
Symbol Domain Bleed, D2 LATS Self-Repair & 0.0% FPR Controls).
Strictly 0.0 MB Extra GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos import __version__
from symbioteos.core.artifact_trace_service import (
    ArtifactService,
    TraceRecorder,
    build_a2a_agent_card,
)
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.novel_equation_auditor import (
    audit_novel_equations_and_conjectures,
    format_dim_vector,
    safe_eval_numeric_expr,
)
from symbioteos.core.organ103_bio_network import READONLY_REFLEX_ORGANS
from symbioteos.core.organ113_crypto_pqc_systems_lab import Organ113CryptoPQCSystemsLab
from symbioteos.core.recursive_agent_engine import (
    Organ118RecursiveAgentOrchestrator,
    run_hostile_critic_gate,
)
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS

REPO = Path(__file__).resolve().parent.parent


def test_v100_novel_equation_auditor_catches_and_zero_fpr():
    # 1. Safe-AST evaluator accuracy & security
    assert abs(safe_eval_numeric_expr("ln(1 / 0.05)") - 2.99573227) < 1e-5
    assert abs(safe_eval_numeric_expr("(0.56 * 1.75 - 0.44) / 1.75") - (0.54 / 1.75)) < 1e-9
    assert safe_eval_numeric_expr("__import__('os').system('echo nope')") is None
    assert format_dim_vector((-1, -2, 2, 0, -1)) == "1/(bit * J)"

    # 2. Catches all 3 real v98.0 conjecture slips simultaneously
    draft_bad = (
        "- H^1_i: First Betti number of the binding-pocket cavity. Dimensionless integer.\n"
        "- D_K(i): Key sensitivity. Units: inverse bits (1/b).\n"
        "- E_verify: Verification energy. Units: Joules.\n"
        "- eta_Carnot: Carnot bound. Dimensionless in [0,1].\n"
        "- alpha_i: Shapley weight. Dimensionless in [0,1].\n"
        "PTS(i) = H^1_i * D_K(i) * alpha_i / (E_verify / eta_Carnot)\n"
        "Set p_inject = f*_Kelly / B so R_zero <= (1 - p_inject)^B ~ exp(-f*_Kelly).\n"
        "For false-negative rate delta = 0.05: B_critical = f*_Kelly / ln(1 / (1 - delta))\n"
        "Numeric check: k_rand = ln(1 / 0.05) = 0.0513.\n"
    )
    res = audit_novel_equations_and_conjectures("Audit epistemic gauge-symmetry breaking on PBFT swarm.", draft_bad)
    kinds = {f["kind"] for f in res["findings"]}
    assert res["ok"] is False
    assert "DIMENSIONAL_UNNORMALIZED_SCORE" in kinds
    assert "BOUND_LIMIT_INVERSION" in kinds
    assert "SYMBOL_DOMAIN_BLEED" in kinds
    assert "EQUATION_EVAL_MISMATCH" in kinds

    # 3. Additive dimensional collision (Joules + Watts)
    r_add = audit_novel_equations_and_conjectures(
        "Derive energy-power balance.",
        "- E_in: Energy. Units: Joules.\n- P_out: Power. Units: Watts.\nQ_tot = E_in + P_out\n",
    )
    assert r_add["ok"] is False and any(f["kind"] == "DIMENSIONAL_MISMATCH" for f in r_add["findings"])

    # 4. Clean negative controls (0.0% FPR!)
    clean_draft = (
        "- H^1_i: First Cech cohomology obstruction count. Dimensionless integer.\n"
        "- D_K(i): Key sensitivity. Units: inverse bits (1/b).\n"
        "- D_0: Reference sensitivity. Units: inverse bits (1/b).\n"
        "- E_verify: Verification energy. Units: Joules.\n"
        "- E_0: Reference energy. Units: Joules.\n"
        "- eta_Carnot: Carnot bound. Dimensionless in [0,1].\n"
        "- alpha_i: Shapley weight. Dimensionless in [0,1].\n"
        "PTS_norm(i) = H^1_i * (D_K(i) / D_0) * alpha_i / ((E_verify / E_0) / eta_Carnot)\n"
        "Carnot: 1 - 300/850 = 0.6471\n"
        "Kelly: (0.56 * 1.75 - 0.44) / 1.75 = 0.54 / 1.75 = 0.3086\n"
        "Tail bound: ln(1 / 0.05) = 2.9957\n"
    )
    r_ok = audit_novel_equations_and_conjectures("Audit epistemic gauge-symmetry breaking on PBFT swarm.", clean_draft)
    assert r_ok["ok"] is True and r_ok["findings_count"] == 0

    # Protein prompt legitimately mentioning binding-pocket cavity must NOT trigger domain bleed!
    r_prot = audit_novel_equations_and_conjectures(
        "Run 3D protein geometry check and binding-pocket cavity beta_1 on PDB 1UBQ.",
        "- H^1_i: First Betti number of the binding-pocket cavity. Dimensionless integer.",
    )
    assert r_prot["ok"] is True and r_prot["findings_count"] == 0


def test_v100_closed_loop_hostile_critic_d2_repair_and_hygiene(tmp_path: Path):
    assert int(__version__.split(".")[0]) >= 100

    # 1. HostileCriticAgent catches novel-equation slip and D2 LATS repairs it cleanly
    o113 = Organ113CryptoPQCSystemsLab()
    svc = ArtifactService(root_dir=tmp_path)
    tr = TraceRecorder(root_dir=tmp_path)
    orch = Organ118RecursiveAgentOrchestrator(artifact_service=svc, trace_recorder=tr, readonly_organs=READONLY_REFLEX_ORGANS)

    def _synth(g: str, recs: list, fb: str, it: int) -> str:
        if it == 1:
            return "Tail bound check: k_rand = ln(1 / 0.05) = 0.42 audits per turn."
        return "Tail bound check: k_rand = ln(1 / 0.05) = 2.9957 audits per turn."

    res = orch.run_recursive_workflow(
        goal="Verify PBFT N=10 f=3 consensus and derive tail-bound audits.",
        session_id="s100",
        dispatch_organ_fn=lambda o, p: o113.execute(p),
        synthesize_fn=_synth,
    )
    assert res["ok"] is True and res["backtracks"] == 1 and res["max_depth_reached"] >= 2 and res["critic"]["ok"] is True

    # 2. Direct run_hostile_critic_gate exposes novel_equation_catches count
    g_res = run_hostile_critic_gate(
        prompt_text="Derive Carnot bound.",
        draft_text="Carnot efficiency: 1 - 300/850 = 0.85.",
        receipts=[],
    )
    assert g_res["exit_loop"] is False and g_res["novel_equation_catches"] == 1

    # 3. A2A AgentCard, Science Vault >= 20 packs, budgets, receipt & zero AI dashes
    card = build_a2a_agent_card(version=__version__)
    assert card["capabilities"]["selfAuditingNovelEquationCritic"] is True
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 20
    assert len(CORE_STATIC_SYSTEM_PROMPT) / 4.0 <= 800.0
    assert len((REPO / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines()) < 800
    assert len((REPO / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines()) < 1000
    assert (REPO / "receipts" / "paper50_v100_closed_loop_critic_pilot_receipt.json").is_file()

    for fp in (
        REPO / "symbioteos" / "core" / "novel_equation_auditor.py",
        REPO / "symbioteos" / "runtime_paths.py",
        REPO / "symbioteos" / "qwen4_client.py",
        REPO / "symbioteos" / "core" / "phase_packet_bridge.py",
        REPO / "symbioteos" / "portal" / "recursion_agents.js",
        REPO / "docs" / "PAPER_L_V100_CLOSED_LOOP_SELF_AUDITING_CO_RESEARCHER.md",
        REPO / "docs" / "paper-l-v100-closed-loop-self-auditing-co-researcher.html",
        REPO / "README.md",
    ):
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt and (chr(38) + "mdash;") not in txt and (chr(38) + "ndash;") not in txt, f"AI dash in {fp}"


def test_v100_phaseqwen4_engine_v6_phpkt535_mmse_z3_and_low_vram_ssd(tmp_path: Path):
    import struct
    import numpy as np
    from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
    from symbioteos.core.organ117_phase_gauge_lattice_lab import Organ117PhaseGaugeLatticeLab
    from symbioteos.core.phase_packet_bridge import (
        CIDX_MAGIC_U32,
        inspect_phase_packet,
        pack_phase_packet_v5_bytes,
    )
    from symbioteos.qwen4_client import build_llama_child_env, build_llama_server_cmd

    # 1. Stock fallback (env={}) stays 100% zero-regression F16 / 32K
    cmd_st, meta_st = build_llama_server_cmd(env={})
    assert meta_st["model_profile"] == "stock" and meta_st["engine_v6_active"] is False
    assert meta_st["kv_k"] == "f16" and meta_st["kv_v"] == "f16" and meta_st["engine_v6_env"] == {}
    assert "-ot" not in cmd_st

    # 2. Engine v6.0 Flagship profile (multi-slot safe Frontier=0 by default under -np 2, opt-in W=512 under -np 1)
    fake_vmean = tmp_path / "phase_qwen4_vmean_noleak.bin"
    fake_vmean.write_bytes(b"MVHP" + b"\x00" * 32)
    cmd_v6, meta_v6 = build_llama_server_cmd(
        env={
            "SYMBIOTE_MODEL_PROFILE": "phase_qwen4",
            "PHASEATTN_V_MEAN_FILE": str(fake_vmean),
        }
    )
    assert meta_v6["engine_v6_active"] is True
    assert meta_v6["kv_k"] == "phase_q2" and meta_v6["kv_v"] == "phase_e8"
    assert meta_v6["ctx_size"] == 131072 and meta_v6["max_ctx_supported"] == 1048576
    assert meta_v6["compact_idx_active"] is True and meta_v6["idx_type"] == "q8_0"
    assert meta_v6["frontier_window"] == 0 and meta_v6["waterfill_preset"] == "qwen4_l35"
    assert meta_v6["vmean_active"] is True and meta_v6["mmse_key_temp_eq"] is True
    assert meta_v6["engine_v6_env"]["PHASEATTN_COMPACT_IDX"] == "1"
    assert "PHASEATTN_FRONTIER" not in meta_v6["engine_v6_env"]
    assert meta_v6["engine_v6_env"]["PHASEATTN_WATERFILL"] == "qwen4_l35"
    _, meta_v6_np1 = build_llama_server_cmd(
        env={"SYMBIOTE_MODEL_PROFILE": "phase_qwen4", "SYMBIOTE_NP": "1", "PHASEATTN_V_MEAN_FILE": str(fake_vmean)}
    )
    assert meta_v6_np1["frontier_window"] == 512 and meta_v6_np1["engine_v6_env"]["PHASEATTN_FRONTIER"] == "512"
    child_env = build_llama_child_env(
        base_env={"HIP_VISIBLE_DEVICES": "-1", "CUDA_VISIBLE_DEVICES": "-1", "ROCR_VISIBLE_DEVICES": "-1"},
        extra_env=meta_v6_np1["engine_v6_env"],
    )
    assert "HIP_VISIBLE_DEVICES" not in child_env and "ROCR_VISIBLE_DEVICES" not in child_env
    assert child_env["PHASEATTN_FRONTIER"] == "512"

    # 3. Engine v6.0 Extreme (1.125b, single-slot W=1024, q4_0) and Low-VRAM NVMe SSD mmap + MoE CPU offload
    _, meta_ex = build_llama_server_cmd(env={"SYMBIOTE_MODEL_PROFILE": "phase_qwen4_extreme", "SYMBIOTE_NP": "1"})
    assert meta_ex["kv_k"] == "phase_e8" and meta_ex["kv_v"] == "phase_e8"
    assert meta_ex["idx_type"] == "q4_0" and meta_ex["frontier_window"] == 1024 and meta_ex["waterfill_preset"] == ""

    # 3b. Organ 114 thermal-cycle Hop-0 trigger & Organ 103 >= 5 reflexes (catches MMSE Z3 too)
    from symbioteos.core.law35_mti_interruption import plan_polymath_hop0_council
    from symbioteos.core.organ103_bio_network import DEFAULT_SYNERGY_PRIORS, ORGAN_RECEPTOR_PROFILES, Organ103BioAutonomicNetwork
    from symbioteos.core.organ108_info_game_topology_lab import Organ108InfoGameTopologyLab

    c114 = [x["organ"] for x in plan_polymath_hop0_council("Check a vendor's 75% efficient cycle between Th = 900 K and Tc = 300 K.", max_organs=6)]
    assert "Organ114_StructuralMechThermalLab" in c114
    assert Organ103BioAutonomicNetwork.MAX_REFLEX_CALLS_PER_HOP >= 5
    o108 = Organ108InfoGameTopologyLab()
    syn_map: dict[str, dict[str, float]] = {}
    for a, b, w in DEFAULT_SYNERGY_PRIORS:
        syn_map.setdefault(a, {})[b] = w
    topo_live = o108.audit_organ_ecosystem_topology(
        receptors=[p["organ"] for p in ORGAN_RECEPTOR_PROFILES] + ["Pegasus_ProjectTree", "Pegasus_ReadText"],
        synergy=syn_map,
    )
    assert topo_live["ok"] is True and topo_live["betti_0"] == 1 and topo_live["fiedler_lambda2"] > 0.0 and topo_live["disconnected_organs"] == []

    cmd_ssd, meta_ssd = build_llama_server_cmd(env={"SYMBIOTE_MODEL_PROFILE": "low_vram_ssd"})
    assert meta_ssd["low_vram_ssd"] is True and meta_ssd["load_mode"] == "mmap"
    assert "-ot" in cmd_ssd and ".ffn_.*_exps.=CPU" in cmd_ssd

    # 4. Native PHPKT535 (v5 Compact QSA CIDX + Q8_0 DeltaNet) pack, verify, reconstruct & 1-bit tamper rejection
    blk_sz = 4096  # 1024 float32 (multiple of 32) synthetic DeltaNet cell for fast pure-CPU test
    rng = np.random.Generator(np.random.PCG64(10060))
    dn_cell = rng.standard_normal(blk_sz // 4).astype(np.float32)
    raw_slot = (
        b"SLOT_HDR"
        + struct.pack("<iQ", 0, blk_sz)
        + dn_cell.tobytes()
        + b"MID_KV_DATA"
        + struct.pack("<I", CIDX_MAGIC_U32)
        + b"CIDX_TAIL"
    )
    pkt5 = tmp_path / "swarm_v5.phasepkt"
    pk = pack_phase_packet_v5_bytes(raw_slot, pkt5, meta={"n_tokens": 31998}, dn_mode="q8_0", block_bytes=blk_sz)
    assert pk["ok"] is True and pk["magic"] == "PHPKT535" and pk["n_deltanet_blocks"] == 1 and pk["cidx_present"] is True
    insp = inspect_phase_packet(pkt5, verify_sha256=True, load_tensors=True)
    assert insp["ok"] is True and insp["magic"] == "PHPKT535" and insp["sha256_verified"] is True
    assert insp["seq_len"] == 31998 and len(insp["reconstructed_bytes"]) == len(raw_slot)
    bad = tmp_path / "swarm_v5_tampered.phasepkt"
    buf = bytearray(pkt5.read_bytes())
    buf[-4] ^= 0x55
    bad.write_bytes(bytes(buf))
    insp_bad = inspect_phase_packet(bad, verify_sha256=True)
    assert insp_bad["ok"] is False and insp_bad["tamper_detected"] is True

    # 5. Z3 SMT MMSE Key Temperature Equalization Law (PROVEN_UNSAT) + Organ 117 Engine v6.0 1M profiles
    o102 = Organ102FormalProofKernel()
    pf = o102.prove_physics_domain("mmse_key_temperature_equalization")
    assert pf["ok"] is True and pf["verdict"] == "PROVEN_UNSAT" and pf["proven"] is True

    o117 = Organ117PhaseGaugeLatticeLab()
    r117 = o117.execute({"action": "deltanet_hybrid_horizon_audit", "context_tokens": 1048576, "vram_budget_gb": 3.0})
    assert r117["ok"] is True
    profs = r117["result"]["profiles"]
    assert profs["v6_flagship_q2_e8_l35_w512 (Engine v6.0 Compact q8_0)"]["total_gb"] < 2.8
    assert profs["v6_extreme_e8_e8_w1024 (Engine v6.0 Compact q4_0)"]["total_gb"] < 1.8
    assert r117["result"]["phpkt535_32k_verified_mb"] == 132.26
