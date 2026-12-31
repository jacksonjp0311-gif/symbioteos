"""
SymbioteOS v104.0 Pure-CPU Verification Suite (`0.0 MB` Extra GPU VRAM)
=======================================================================
Tests all 4 v104.0 upgrades end to end:
  1. 6-Organ Parallel Council: verifies 5-domain audit matches Organ 113, 114,
     117, 121, AND 122 simultaneously without dropping Organ 122.
  2. `< 1 ms` Pure-CPU Deterministic SHA Self-Heal: heals a 2-char hex SHA typo
     (`b04e2e71` -> `b04e2ea7`), emits `draft_replace`, passes Critic re-check
     with 0 GPU tokens, and fails closed when no unique close SHA exists.
  3. Organ 117 `rem_frontier_thermometer` 1-line equation anchor (`eq=-clamp(...)`).
  4. Proof-Carrying Verified Knowledge Compiler: fail-closed admission gate
     (rejects unverified/contradicted walkthroughs), separates `verified_facts`
     from `open_hypotheses`, canonical SHA-256 deduplication, live RAG indexing,
     and clean deletion.
  5. Zero AI dashes and hard budgets (`server.py < 800`, `index.html < 1000`,
     `CORE_STATIC_SYSTEM_PROMPT <= 800` est tok).
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos import __version__
from symbioteos.core.artifact_trace_service import ArtifactService
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.knowledge_compiler import VerifiedKnowledgeCompiler
from symbioteos.core.organ117_phase_gauge_lattice_lab import Organ117PhaseGaugeLatticeLab
from symbioteos.core.recursive_agent_engine import (
    Organ118RecursiveAgentOrchestrator,
    attempt_deterministic_sha_repair,
    build_recursive_plan,
    run_hostile_critic_gate,
)


def test_v104_0_six_organ_parallel_council_includes_organ122() -> None:
    goal = (
        "Audit Engine v9.0 Frontier Thermometer phi_f=-0.35 N_eff=32768, "
        "PBFT N=16 f=6 with ML-KEM-768, 82% Carnot engine Th=1200K Tc=300K "
        "and titanium stress sx=230 MPa sy=-70 MPa txy=60 MPa, "
        "63% Betz wind turbine, and McNemar 16 wins 0 losses with p-values [0.002, 0.015, 0.045, 0.18, 0.75]."
    )
    ro = {
        "Organ113_CryptoPQCSystemsLab",
        "Organ114_StructuralMechThermalLab",
        "Organ117_PhaseGaugeLatticeLab",
        "Organ121_CausalExperimentStatsEngine",
        "Organ122_EnergyGridClimatePhysicsLab",
    }
    plan = build_recursive_plan(goal, readonly_organs=ro)
    matched = set(plan.get("matched_organs") or [])
    assert len(matched) == 5, f"Expected all 5 organs matched, got {matched}"
    assert "Organ122_EnergyGridClimatePhysicsLab" in matched


def test_v104_0_deterministic_sha_self_heal_and_fail_closed(tmp_path: Path) -> None:
    receipts = [
        {
            "organ": "Organ102_FormalProofKernel",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": "PROVEN_UNSAT | asymmetric_key_dominance | SHA:b04e2ea714906f05",
            "formal_proof_sha256": "b04e2ea714906f0511223344556677889900aabbccddeeff0011223344556677",
        }
    ]
    bad_draft = "As proven by Z3 (Organ 102, SHA b04e2e71), finer key lattices reduce distortion."
    critic = run_hostile_critic_gate(prompt_text="Verify key dominance", draft_text=bad_draft, receipts=receipts)
    assert critic["ok"] is False
    assert critic["findings"][0]["kind"] == "UNVERIFIED_SHA_CITATION"

    heal = attempt_deterministic_sha_repair(
        prompt_text="Verify key dominance",
        draft_text=bad_draft,
        critic_res=critic,
        receipts=receipts,
    )
    assert heal["healed"] is True
    assert "b04e2ea7" in heal["healed_text"]
    assert "b04e2e71" not in heal["healed_text"]
    assert heal["recheck"]["exit_loop"] is True

    # Fail closed when cited SHA is completely fabricated (edit distance > 3)
    fab_draft = "As proven by Z3 (SHA deadbeef), the claim is valid."
    critic_fab = run_hostile_critic_gate(prompt_text="Verify key dominance", draft_text=fab_draft, receipts=receipts)
    heal_fab = attempt_deterministic_sha_repair(
        prompt_text="Verify key dominance",
        draft_text=fab_draft,
        critic_res=critic_fab,
        receipts=receipts,
    )
    assert heal_fab["healed"] is False

    # End-to-end Organ 118 run: heals SHA typo in 1 pass (0 LLM D2 rewrites, emits draft_replace!)
    events: list[tuple[str, dict]] = []
    calls = {"n": 0}

    def _synth(g, recs, fb, it):
        calls["n"] += 1
        return bad_draft

    orch = Organ118RecursiveAgentOrchestrator(
        artifact_service=ArtifactService(root_dir=tmp_path / "arts"),
        readonly_organs={"Organ102_FormalProofKernel", "Organ113_CryptoPQCSystemsLab"},
    )
    wf = orch.run_recursive_workflow(
        goal="Verify PBFT N=16 f=6",
        session_id="sha_test",
        dispatch_organ_fn=lambda org, g: receipts[0],
        synthesize_fn=_synth,
        emit_cb=lambda ev, p: events.append((ev, p)),
    )
    assert wf["ok"] is True
    assert calls["n"] == 1
    assert wf["sha_heals"] == 1
    assert wf["backtracks"] == 0
    assert "b04e2ea7" in wf["final_text"]
    assert any(ev == "draft_replace" and p.get("reason") == "deterministic_sha_self_heal" for ev, p in events)


def test_v104_0_organ117_equation_anchor() -> None:
    o117 = Organ117PhaseGaugeLatticeLab()
    res = o117.execute({"action": "rem_frontier_thermometer", "phi_f": -0.35, "n_eff": 32768, "sigma0": 3.5, "carrier_c": 0.75})
    assert res["ok"] is True
    assert "eq=-clamp(eta*(1.5+sqrt(2*ln(N_eff))*ReLU(1.8-phi_f)),0,4.8)" in res["exact_value"]


def test_v104_0_verified_knowledge_compiler_gate_rag_and_sovereignty(tmp_path: Path) -> None:
    kc = VerifiedKnowledgeCompiler(vault_path=tmp_path / "vault.json")

    class _MockRag:
        def __init__(self) -> None:
            self.docs: list[tuple[str, str]] = []

        def ingest_document(self, path: str, text: str) -> None:
            self.docs.append((path, text))

    rag = _MockRag()

    # 1. Fail-closed rejection of unverified or critic-failed walkthrough
    bad_walk = {
        "artifact_id": "art_bad_1",
        "title": "Unverified Draft",
        "content": {"goal": "Guess stuff", "critic_ok": False, "verified_receipts": 0, "final_preview": "Unchecked claim."},
    }
    rej = kc.compile_from_walkthrough(walkthrough_artifact=bad_walk, rag_engine=rag)
    assert rej["ok"] is False and rej["verdict"] == "REJECTED_UNVERIFIED"
    assert len(rag.docs) == 0

    # 2. Clean Walkthrough + Evidence compiles cleanly, separates verified_facts vs open_hypotheses, indexes into RAG
    good_walk = {
        "artifact_id": "art_walk_good_1",
        "sha16": "abcd1234ef567890",
        "run_id": "trace_good_1",
        "title": "Walkthrough: Dual-Needle & PBFT Audit",
        "content": {
            "goal": "Verify Dual-Needle Impossibility and PBFT N=16 f=6",
            "critic_ok": True,
            "verified_receipts": 2,
            "verified_receipt_shas": ["6319be0268597425", "b30942154cfd7d85"],
            "final_preview": (
                "## What is established\n"
                "- PBFT N=16 f=6 is IMPOSSIBLE; minimum safe N = 19 (SHA: b30942154cfd7d85).\n"
                "- Dual-Needle Scalar Impossibility Band is PROVEN_UNSAT (SHA: 6319be0268597425).\n"
                "## What remains an open hypothesis\n"
                "- Whether phi_f = -0.35 predicts general hallucinations outside compressed archives.\n"
            ),
        },
    }
    good_ev = {
        "content": {
            "receipts": [
                {"organ": "Organ113_CryptoPQCSystemsLab", "verifier_status": "EXACT_VERIFIED", "exact_value": "PBFT N=16 f=6 safe=False min_N=19", "proof_sha16": "b30942154cfd7d85"},
                {"organ": "Organ102_FormalProofKernel", "verifier_status": "EXACT_VERIFIED", "exact_value": "PROVEN_UNSAT | dual_needle_scalar_impossibility_band", "proof_sha16": "6319be0268597425"},
            ]
        }
    }
    comp = kc.compile_from_walkthrough(walkthrough_artifact=good_walk, evidence_artifact=good_ev, rag_engine=rag, linked_brain_filename="project_a.phasepkt")
    assert comp["ok"] is True and comp["verdict"] == "COMPILED_VERIFIED_KNOWLEDGE"
    assert comp["rag_indexed"] is True and len(rag.docs) == 1
    card = comp["card"]
    assert len(card["verified_facts"]) >= 2
    assert len(card["open_hypotheses"]) >= 1
    assert all("hallucinations outside compressed archives" not in f.lower() for f in card["verified_facts"])
    assert any("hallucinations outside compressed archives" in h.lower() for h in card["open_hypotheses"])

    # 3. Canonical SHA-256 deduplication on re-compile
    dup = kc.compile_from_walkthrough(walkthrough_artifact=good_walk, evidence_artifact=good_ev, rag_engine=rag)
    assert dup["ok"] is True and dup["deduplicated"] is True and len(rag.docs) == 1

    # 4. Human sovereignty delete
    d_res = kc.delete_card(card["card_id"])
    assert d_res["ok"] is True and kc.get_card(card["card_id"]) is None


def test_v104_0_version_zero_dashes_and_hard_budgets() -> None:
    repo = Path(__file__).resolve().parent.parent
    assert int(__version__.split(".")[0]) >= 104
    assert len(CORE_STATIC_SYSTEM_PROMPT) / 4.0 <= 800.0
    assert len((repo / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines()) < 800
    assert len((repo / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines()) < 1000
    for fp in (
        repo / "symbioteos" / "core" / "knowledge_compiler.py",
        repo / "symbioteos" / "core" / "recursive_agent_engine.py",
        repo / "symbioteos" / "chat_orchestrator.py",
        repo / "symbioteos" / "recursive_agent_routes.py",
        repo / "symbioteos" / "portal" / "recursion_agents.js",
        repo / "symbioteos" / "portal" / "recursion_agents.css",
    ):
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash found in {fp.name}"
        assert "&" + "mdash;" not in txt and "&" + "ndash;" not in txt, f"HTML AI dash found in {fp.name}"
