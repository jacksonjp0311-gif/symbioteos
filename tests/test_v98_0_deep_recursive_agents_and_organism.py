"""
SymbioteOS v98.0 Pure-CPU Verification Suite (0.0 MB GPU VRAM):
  - Google ADK/A2A ArtifactService versioning, SHA-256 sealing & compact pointers
  - OpenTelemetry-style TraceRecorder & path-sanitized Public Trace Export
  - Canonical A2A AgentCard (/.well-known/agent-card.json) schema & 5-agent roster
  - Organ 118 Deep Recursive Agent Orchestrator: PlanReAct, Parallel Verify,
    bounded D<=3 LATS counterfactual backtracking, cycle protection, "no agents"
    delegation refusal, and A2A INPUT_REQUIRED Human Approval Gate
  - HostileCriticAgent Premise-Polarity Reversal, Numeric Comparison Inversion &
    SHA-Receipt Grounding checks
  - Opt-in PhaseAttn native Vulkan KV flags in build_llama_server_cmd + default f16 parity
  - 53/53 SHA-256 OrganRegistry manifests, 47/47 READONLY parity, Organ 108 beta_0 == 1
  - Zero-allocation organism3d.js sprite cache, budgets (<800 / <1000 / <=800 tok), zero AI dashes
"""
from __future__ import annotations

import json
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
    sanitize_public_text,
)
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.organ103_bio_network import (
    DEFAULT_SYNERGY_PRIORS,
    ORGAN_RECEPTOR_PROFILES,
    READONLY_REFLEX_ORGANS,
)
from symbioteos.core.organ108_info_game_topology_lab import Organ108InfoGameTopologyLab
from symbioteos.core.organ113_crypto_pqc_systems_lab import Organ113CryptoPQCSystemsLab
from symbioteos.core.organ_registry import OrganRegistry
from symbioteos.core.recursive_agent_engine import (
    MAX_RECURSION_DEPTH,
    MAX_RECURSION_NODES,
    Organ118RecursiveAgentOrchestrator,
    audit_premise_polarity_and_comparisons,
    detect_recursive_command,
    run_hostile_critic_gate,
)
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS
from symbioteos.qwen4_client import build_llama_server_cmd

REPO = Path(__file__).resolve().parent.parent


def test_v98_artifact_service_traces_sanitization_and_a2a_card(tmp_path: Path):
    svc = ArtifactService(root_dir=tmp_path)
    a1 = svc.save_artifact(session_id="s1", kind="plan", title="My Plan", content={"steps": [1, 2]}, run_id="t1")
    a2 = svc.save_artifact(session_id="s1", kind="plan", title="My Plan", content={"steps": [1, 2, 3]}, run_id="t1")
    assert a1["version"] == 1 and a2["version"] == 2
    assert a1["sha256"] != a2["sha256"]
    assert svc.get_artifact(a2["artifact_id"])["version"] == 2
    assert len(svc.compact_pointer(a2["artifact_id"])) <= 220

    tr = TraceRecorder(root_dir=tmp_path)
    fake_path = "C:\\" + "Users" + "\\secretuser\\proj\\app.py"
    fake_tok = "ghp" + "_" + "abcdef0123456789abcd"
    rec = tr.start_trace(goal=f"Inspect {fake_path} with {fake_tok}", session_id="s1")
    sp1 = tr.record_span(rec["trace_id"], parent_span_id=None, depth=0, agent_role="PlannerAgent", workflow_kind="PLAN_REACT", title="Plan", status="DONE", artifact_refs=[a2["artifact_id"]])
    tr.record_span(rec["trace_id"], parent_span_id=sp1["span_id"], depth=2, agent_role="HostileCriticAgent", workflow_kind="BACKTRACK", title="Retry", status="BACKTRACKED", backtrack_reason="PREMISE_POLARITY_REVERSAL")
    fin = tr.finish_trace(rec["trace_id"], status="COMPLETED")
    assert fin["max_depth_reached"] == 2 and fin["backtracks_total"] == 1

    pub = tr.export_public_trace(rec["trace_id"], artifact_service=svc)
    assert pub is not None
    raw = json.dumps(pub)
    assert "secretuser" not in raw and fake_tok[:14] not in raw
    assert "<USER_HOME>" in raw and "<REDACTED_TOKEN>" in raw
    assert sanitize_public_text("/home/bob/private.txt") == "<USER_HOME>/private.txt"

    card = build_a2a_agent_card(version=__version__)
    assert card["schema"] == "symbioteos.a2a.agent_card.v1"
    assert len(card["agents"]) == 5
    assert card["capabilities"]["humanApprovalGate"] is True
    assert card["capabilities"]["boundedRecursionMaxDepth"] == MAX_RECURSION_DEPTH


def test_v98_organ118_recursion_backtracking_critic_and_governance(tmp_path: Path):
    svc = ArtifactService(root_dir=tmp_path)
    tr = TraceRecorder(root_dir=tmp_path)
    orch = Organ118RecursiveAgentOrchestrator(artifact_service=svc, trace_recorder=tr, readonly_organs=READONLY_REFLEX_ORGANS)
    o113 = Organ113CryptoPQCSystemsLab()

    # 1. Command detection (/plan, /recurse, mode='recursive', AND natural auto-escalation without slash commands!)
    c_plan = detect_recursive_command("/plan Verify PBFT N=12 f=4")
    assert c_plan["triggered"] is True and c_plan["plan_first"] is True and c_plan["goal"] == "Verify PBFT N=12 f=4"
    c_norm = detect_recursive_command("Hello world", thinking_mode="auto")
    assert c_norm["triggered"] is False
    c_fast = detect_recursive_command("Verify PBFT N=12 f=4 and Carnot Th=900K Tc=300K", thinking_mode="fast")
    assert c_fast["triggered"] is False
    c_nat_plan = detect_recursive_command("Make a plan first to verify Carnot Th=800K Tc=300K", thinking_mode="auto")
    assert c_nat_plan["triggered"] is True and c_nat_plan["plan_first"] is True and c_nat_plan["auto_escalated"] is True
    c_nat_multi = detect_recursive_command(
        "Audit a 256K Partial-RoPE KV budget (rotary_dim=64), check PBFT N=12 f=4 safety, and test a 75% heat engine Th=800K Tc=300K.",
        thinking_mode="auto",
    )
    assert c_nat_multi["triggered"] is True and c_nat_multi["plan_first"] is False and c_nat_multi["auto_escalated"] is True
    c_no_ag = detect_recursive_command(
        "Audit a 256K Partial-RoPE KV budget and PBFT N=12 f=4 without any sub-agents.",
        thinking_mode="auto",
    )
    assert c_no_ag["triggered"] is False

    # 2. Directional premise-polarity & numeric-comparison catches
    pol1 = audit_premise_polarity_and_comparisons(
        "The vendor claims giving fewer bits to Keys than Values lowers distortion.",
        "Z3 proved a_K > a_V (more bits to Keys). The vendor's directional claim is correct.",
        [{"summary": "asymmetric_key_dominance a_K > a_V"}],
    )
    assert pol1["ok"] is False and pol1["findings"][0]["kind"] == "PREMISE_POLARITY_REVERSAL"

    pol2 = audit_premise_polarity_and_comparisons(
        "Check ML-KEM-512 classical bits.",
        "This 118.6 bits exceeds the NIST L1 target of 128 bits.",
        [],
    )
    assert pol2["ok"] is False and pol2["findings"][0]["kind"] == "NUMERIC_COMPARISON_REVERSAL"

    gate = run_hostile_critic_gate(
        prompt_text="Verify PBFT N=12 f=4.",
        draft_text="PBFT N=12 f=4 is impossible. Formal proof SHA-256: deadbeefcafebabe.",
        receipts=[o113.execute("Verify PBFT N=12 f=4")],
    )
    assert gate["exit_loop"] is False and any(f["kind"] == "UNVERIFIED_SHA_CITATION" for f in gate["findings"])

    # 3. Full D2 LATS backtracking recovery + Maker-Checker self-repair
    tripped = {"once": False}

    def _flaky(org: str, pay: str) -> dict:
        if not tripped["once"]:
            tripped["once"] = True
            return {"ok": False, "organ": org, "verifier_status": "EXEC_FAIL", "summary": "transient_fail"}
        return o113.execute(pay)

    def _synth(g: str, recs: list, fb: str, it: int) -> str:
        if it == 1:
            return "118.6 bits exceeds 128 bits."
        return "118.6 bits is below 128 bits; PBFT N=12 f=4 is impossible (min N=13)."

    res = orch.run_recursive_workflow(
        goal="Verify FIPS 203 ML-KEM-512 q=3329 and PBFT N=12 f=4 consensus safety.",
        session_id="t_rec",
        dispatch_organ_fn=_flaky,
        fallback_organ_fn=lambda o, p, e: o113.execute(p),
        synthesize_fn=_synth,
    )
    assert res["ok"] is True and res["status"] == "COMPLETED"
    assert res["backtracks"] >= 2 and res["max_depth_reached"] >= 2 and res["max_depth_reached"] <= MAX_RECURSION_DEPTH
    assert res["critic"]["ok"] is True and len(res["artifact_ids"]) == 3

    # 4. Explicit "no agents" refusal & Human Approval Gate for mutating plans
    r_no = orch.run_recursive_workflow(goal="Answer this without any sub-agents please.")
    assert r_no["status"] == "DELEGATION_REFUSED"

    r_mut = orch.run_recursive_workflow(goal="Edit file symbioteos/server.py and push to github.")
    assert r_mut["status"] == "INPUT_REQUIRED" and r_mut["plan"]["mutating_detected"] is True
    appr = orch.approve_run(r_mut["run_id"])
    assert appr is not None and appr["status"] == "APPROVED"

    # 5. Direct Organ 118 execute() interface
    r_org = orch.execute({"action": "agent_card"})
    assert r_org["ok"] is True and r_org["verifier_status"] == "EXACT_VERIFIED"


def test_v98_registry_53_phaseattn_hook_organism_optimization_and_hygiene():
    assert int(__version__.split(".")[0]) >= 98

    # 1. Opt-in PhaseAttn native Vulkan KV flags + default f16 zero-regression
    cmd_def, meta_def = build_llama_server_cmd(env={})
    assert meta_def["kv_type"] == "f16" and meta_def["phaseattn_kv_active"] is False and meta_def["ctx_size"] == 32768
    cmd_pa, meta_pa = build_llama_server_cmd(env={"SYMBIOTE_KV_K": "phase_q2", "SYMBIOTE_KV_V": "phase_e8", "SYMBIOTE_CTX_SIZE": "131072"})
    assert meta_pa["phaseattn_kv_active"] is True and meta_pa["kv_k"] == "phase_q2" and meta_pa["kv_v"] == "phase_e8" and meta_pa["ctx_size"] == 131072
    assert "-ctk" in cmd_pa and "phase_q2" in cmd_pa and "-ctv" in cmd_pa and "phase_e8" in cmd_pa

    # 2. 53/53 SHA-256 Registry manifests, 47/47 READONLY parity, Organ 108 beta_0 == 1 & 0 orphans, 18 Science Vault packs
    reg = OrganRegistry()
    snap = reg.boot()
    assert snap["ok"] is True
    assert snap["total_manifests"] >= 53
    assert snap["cycles_detected"] == []
    assert reg.readonly_reflex_organs() == READONLY_REFLEX_ORGANS
    assert len(READONLY_REFLEX_ORGANS) >= 47
    assert "Organ118_RecursiveAgentOrchestrator" in reg.manifests

    o108 = Organ108InfoGameTopologyLab()
    syn: dict[str, dict[str, float]] = {}
    for a, b, w in DEFAULT_SYNERGY_PRIORS:
        syn.setdefault(a, {})[b] = w
    topo = o108.audit_organ_ecosystem_topology(receptors=[p["organ"] for p in ORGAN_RECEPTOR_PROFILES], synergy=syn)
    assert topo["ok"] is True and topo["betti_0"] == 1 and topo["isolated_orphans"] == [] and topo["cohesive"] is True
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 18

    # 3. 3D Organism optimization markers + Hard line/token budgets + Zero AI dashes
    org3d = (REPO / "symbioteos" / "portal" / "organism3d.js").read_text(encoding="utf-8")
    assert "_glowSpriteCache" in org3d and "_drawGlowSprite" in org3d and "bio:agent_plan" in org3d
    assert "bioState.mode === 'dna_lab'" in org3d
    assert "ctx.shadowBlur = 14" not in org3d

    assert len(CORE_STATIC_SYSTEM_PROMPT) / 4.0 <= 800.0
    assert ("Organs 1-118" in CORE_STATIC_SYSTEM_PROMPT or "Organs 1-122" in CORE_STATIC_SYSTEM_PROMPT)
    assert len((REPO / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines()) < 800
    assert len((REPO / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines()) < 1000
    assert (REPO / "receipts" / "paper48_v98_recursive_agent_pilot_receipt.json").is_file()

    for fp in (
        REPO / "symbioteos" / "core" / "artifact_trace_service.py",
        REPO / "symbioteos" / "core" / "recursive_agent_engine.py",
        REPO / "symbioteos" / "recursive_agent_routes.py",
        REPO / "symbioteos" / "portal" / "recursion_agents.js",
        REPO / "symbioteos" / "portal" / "recursion_agents.css",
        REPO / "docs" / "PAPER_XLVIII_V98_DEEP_RECURSIVE_AGENTS_AND_ORGANISM.md",
        REPO / "docs" / "paper-xlviii-v98-deep-recursive-agents-and-organism.html",
        REPO / "README.md",
    ):
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt and (chr(38) + "mdash;") not in txt and (chr(38) + "ndash;") not in txt, f"AI dash in {fp}"

    # 4. Shorthand PBFT N=14 f=5 extraction + Partial-RoPE KV budget council dispatch
    from symbioteos.core.law35_mti_interruption import plan_polymath_hop0_council
    o113 = Organ113CryptoPQCSystemsLab()
    r_short = o113.execute("Check whether PBFT N=14 f=5 is safe.")
    assert r_short["ok"] is True
    assert r_short["result"]["n_nodes"] == 14 and r_short["result"]["faulty_f"] == 5 and r_short["result"]["safety_verified"] is False
    c_short = [x["organ"] for x in plan_polymath_hop0_council(
        "Audit a 256K Partial-RoPE KV budget (rotary_dim=64, 10 full-attention layers, 1.00 GB VRAM limit), check whether PBFT N=14 f=5 is safe, and verify a 74% heat engine claim between Th=950K and Tc=300K.",
        max_organs=6,
    )]
    assert "Organ113_CryptoPQCSystemsLab" in c_short
    assert "Organ114_StructuralMechThermalLab" in c_short
    assert "Organ117_PhaseGaugeLatticeLab" in c_short

    # 5. Z3 reflex SHA propagation (zero false-positive critic backtracks) + 6-domain council + Organ 115 heading-safe Kelly
    from symbioteos.core.organ115_quant_econ_risk_mechanism_lab import Organ115QuantEconRiskMechanismLab
    o115 = Organ115QuantEconRiskMechanismLab()
    r115 = o115.execute(
        "6. Payload Option Hedge & Kelly Sizing: Compute the exact Black-Scholes European call price, put price, "
        "Greeks (Delta, Gamma, Vega per 1% vol), and Put-Call parity for S=140, K=150, T=0.5 yr, r=4.5%, sigma=36%, "
        "plus exact full and half Kelly bet fractions for win probability p=0.55 and net odds b=1.85."
    )
    assert r115["ok"] is True and "Kelly(p=0.55,b=1.85)" in r115["exact_value"]

    r_ref = run_hostile_critic_gate(
        prompt_text="Verify PBFT N=10 f=4 and Carnot Th=920K Tc=310K",
        draft_text="Verified by Organ 102 Z3 formal proof SHA:8dfcd9903f00e3c0 and SHA:84f87a090c9c198a.",
        receipts=[{
            "organ": "Organ113_CryptoPQCSystemsLab",
            "verifier_status": "EXACT_VERIFIED",
            "proof_sha16": "dc4366e4f53d09fd",
            "exact_value": "PBFT N=10 f=4 | safe=False",
            "reflex_receipts": [
                {"organ": "Organ102_FormalProofKernel", "verifier_status": "EXACT_VERIFIED", "exact_value": "PROVEN_UNSAT | prove_inequality | SHA:8dfcd9903f00e3c0", "reflex_cytokine": "BFT_QUORUM_VIOLATION"},
                {"organ": "Organ102_FormalProofKernel", "verifier_status": "EXACT_VERIFIED", "exact_value": "PROVEN_UNSAT | prove_inequality | SHA:84f87a090c9c198a", "reflex_cytokine": "CARNOT_SECOND_LAW_VIOLATION"},
            ],
        }],
    )
    assert r_ref["ok"] is True and r_ref["findings_count"] == 0

    c_six = [x["organ"] for x in plan_polymath_hop0_council(
        "1. ProstT5 local PDB Swiss-Prot TM-score LDDT Kabsch allosteric hinge. "
        "2. 256K Partial-RoPE KV budget rotary_dim=64 VQ4D-256 E8-256. "
        "3. FIPS 203 ML-KEM-1024 PBFT N=14 f=5. "
        "4. 73% heat engine Th=1000K Tc=300K plane stress von Mises. "
        "5. LQR Riccati Kalman Denavit-Hartenberg Rankine-Hugoniot Hohmann. "
        "6. Black-Scholes European call Greeks Kelly.",
        max_organs=6,
    )]
    assert len(c_six) == 6
    assert "Organ116_StructuralProteomicsFoldLab" in c_six
    assert "Organ117_PhaseGaugeLatticeLab" in c_six
