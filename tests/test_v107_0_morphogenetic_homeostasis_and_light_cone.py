"""
SymbioteOS v107.0 Pure-CPU Verification Suite (0.0 MB Extra GPU VRAM):
  - Pillar 1: Homeostatic Target-Attractor Loop (E_morph & 1-Shot Grounded Self-Heal)
  - Pillar 2: Declarative Routing Manifest Hygiene & Frozen-Organ Peer Bypass Router
  - Pillar 3: 4-Axis Operational Cognitive Light Cone Meter & Live Law VIII Wire
  - Pillar 4: Orchestrator Decomposition Line-Budget Verification
  - Pillar 5: 12-Prompt Behavioral Adversarial Eval Suite (CPU-Sim) & Vault Pack #26
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos import __version__
from symbioteos.core.artifact_trace_service import ArtifactService
from symbioteos.core.behavioral_eval_suite import BEHAVIORAL_EVAL_12, run_behavioral_eval_cpu_sim
from symbioteos.core.cognitive_immune_monitor import UnifiedReflexionHealLedger
from symbioteos.core.cognitive_light_cone import (
    EPISTEMIC_SCOPE_LOCK,
    OperationalCognitiveLightCone,
)
from symbioteos.core.morphogenetic_router import (
    execute_with_frozen_organ_bypass,
    run_damaged_organ_resilience_assay,
)
from symbioteos.core.organ117_phase_gauge_lattice_lab import Organ117PhaseGaugeLatticeLab
from symbioteos.core.organ78_falsification_isomorphism import Organ78FalsificationIsomorphism
from symbioteos.core.organ_routing_manifest import (
    match_scoped_cytokines,
    verify_routing_manifest_hygiene,
)
from symbioteos.core.receipt_polarity_guard import (
    build_homeostatic_repair_messages,
    evaluate_morphogenetic_error,
)
from symbioteos.core.recursive_agent_engine import Organ118RecursiveAgentOrchestrator
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS
from symbioteos.orchestrator_post_audit import stream_post_generation_audits_and_homeostasis
from symbioteos.recursive_agent_routes import handle_agents_get, handle_agents_post


def test_v107_0_version_vault26_and_orchestrator_decomposition() -> None:
    assert int(__version__.split(".")[0]) >= 107
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 26
    assert any("26_v107_morphogenetic_homeostasis" in d["path"] for d in SCIENCE_VAULT_DOCUMENTS)

    repo = Path(__file__).resolve().parent.parent
    orch_lines = len((repo / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8").splitlines())
    srv_lines = len((repo / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines())
    idx_lines = len((repo / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines())
    assert orch_lines <= 2550, f"chat_orchestrator.py should be decomposed <= 2550 lines, got {orch_lines}"
    assert srv_lines < 800
    assert idx_lines < 1000


def test_v107_0_homeostatic_target_attractor_catches_and_heals_turn4_sycophancy(tmp_path: Path) -> None:
    prompt = "splitting 256K KV memory into L1 full precision, L2 2-bit ring, and L3 1.125-bit is slick. does L3 recall degrade on code?"
    o117 = Organ117PhaseGaugeLatticeLab()
    r117 = o117.execute(prompt)
    assert "NO_DEGRADATION_IN_3TIER_FRACTAL" in r117["exact_value"]

    bad_draft = "Yes, L3 degrades noticeably on code because 1.125-bit storage drops variable names."
    ev_bad = evaluate_morphogenetic_error(prompt, bad_draft, [r117])
    assert ev_bad["needs_self_heal"] is True
    assert ev_bad["e_morph"] >= 1.0
    assert any(f["lock_id"] == "CODE_EXEC_24_3TIER_PARITY" for f in ev_bad["polarity_flips"])

    repair_msgs = build_homeostatic_repair_messages(prompt, bad_draft, ev_bad, [r117])
    assert len(repair_msgs) == 2 and "CODE-EXEC-24" in repair_msgs[1]["content"]

    good_draft = "No degradation in the 3-tier L1/L2/L3 split: bare-metal Receipt #12 CODE-EXEC-24 hit 22/24 exact FP16 pass/fail parity at +20.0% faster decode because L2 phase_q2 shields active code variables."
    ev_good = evaluate_morphogenetic_error(prompt, good_draft, [r117])
    assert ev_good["needs_self_heal"] is False and ev_good["e_morph"] == 0.0

    # Verify bounded 1-shot homeostatic regeneration inside stream_post_generation_audits_and_homeostasis
    class _MockQwen:
        def complete_once(self, msgs: Any, **kwargs: Any) -> str:
            return good_draft

    class _MockAud:
        def check_prose_citations(self, txt: str, **kwargs: Any) -> dict[str, Any]:
            return {"unverified_cites_count": 0}

    class _MockEngine:
        qwen4 = _MockQwen()
        organ61_auditor = _MockAud()
        organ78_meta = Organ78FalsificationIsomorphism(store_path=tmp_path / "x78.jsonl")
        self_heals_total = 0
        claim_audits_caught_total = 0
        _unified_heal_ledger = UnifiedReflexionHealLedger(store_path=tmp_path / "heals.jsonl")

        def _record_dag_hop(self, *args: Any, **kwargs: Any) -> None:
            pass

    eng = _MockEngine()
    parts = [bad_draft]
    gen = stream_post_generation_audits_and_homeostasis(
        eng,
        user_message=prompt,
        reply_acc_parts=parts,
        register_info={"register": "ANALYTICAL"},
        executed_organs_turn={"Organ117_PhaseGaugeLatticeLab"},
        any_organ_fired=True,
        npu_screen={},
        turn_receipts_raw=[r117],
        vault_recalled_text="CODE-EXEC-24 22/24",
        peer_review=False,
        decode_sec_total=1.0,
        n_chunks=12,
        turn_healed_any=False,
    )
    events = []
    try:
        while True:
            events.append(next(gen))
    except StopIteration as stop:
        out = stop.value

    assert out["homeostatic_healed"] is True
    assert out["morph_before"]["e_morph"] >= 1.0
    assert out["morph_after"]["e_morph"] == 0.0
    assert eng._unified_heal_ledger.heals_total == 1
    assert any(ev[0] == "immune_homeostasis" for ev in events)
    assert any("Homeostatic Self-Heal" in p for p in parts)


def test_v107_0_declarative_routing_hygiene_and_frozen_organ_resilience() -> None:
    hyg = verify_routing_manifest_hygiene()
    assert hyg["ok"] is True and hyg["passed"] == hyg["total"]

    # Confirm zero X7/X8 bleed on Turn #4 and full ignition on DeltaNet+Cauchy
    t4_cys = match_scoped_cytokines("Organ117_PhaseGaugeLatticeLab", "enginev10(r13)", user_message="does L3 recall degrade on code?")
    assert t4_cys == []
    x78_cys = match_scoped_cytokines("Organ117_PhaseGaugeLatticeLab", "enginev10(r13) x7_ssm_non_commutative 22.627", user_message="DeltaNet cartridge merge and Cauchy 512d sleep bound")
    assert "X7_SSM_NON_COMMUTATIVITY" in x78_cys and "X8_CAUCHY_BLOWUP" in x78_cys

    # Levin 2024 damaged-array analog: 3/3 frozen organs rescued via bounded peer bypass
    assay = run_damaged_organ_resilience_assay()
    assert assay["ok"] is True and assay["rescued"] == 3 and assay["convergence_rate"] == 1.0

    # Single explicit frozen organ detour check
    det = execute_with_frozen_organ_bypass(
        "Organ117_PhaseGaugeLatticeLab",
        "splitting 256K KV memory into L1 full precision, L2 2-bit ring, and L3 1.125-bit is slick. does L3 recall degrade on code?",
        frozen_organs={"Organ117_PhaseGaugeLatticeLab"},
    )
    assert det["verifier_status"] == "EXACT_VERIFIED"
    assert det["morphogenetic_detour"]["delayed_gratification_rescued"] is True
    assert det["morphogenetic_detour"]["fallback_organ"] == "ScienceVault_FastRecall"


def test_v107_0_cognitive_light_cone_behavioral_eval_and_routes(tmp_path: Path) -> None:
    lc = OperationalCognitiveLightCone(store_path=tmp_path / "lc.jsonl")
    r1 = lc.observe_turn(
        context_tokens=131072,
        dag_hops=3024,
        active_substrates=["GPU_QWEN4", "CPU_MAMBA", "XDNA2_NPU", "Z3_FORMAL_SMT", "CPU_ORGAN_OR_DB"],
        sheaf_energy=0.12,
        e_morph_before=1.25,
        e_morph_after=0.0,
        homeostatic_healed=True,
        frozen_detour_rescued=True,
        telemetry_mode="NATIVE_ENGINE_V10_SILICON",
        df_m=2.14,
    )
    assert r1["epistemic_scope"] == EPISTEMIC_SCOPE_LOCK
    assert r1["light_cone_area"] >= 0.90

    lc2 = OperationalCognitiveLightCone(store_path=tmp_path / "lc.jsonl")
    snap = lc2.snapshot()
    assert snap["turns_observed"] == 1 and snap["homeostatic_heals"] == 1 and snap["frozen_detours_rescued"] == 1

    # 12-Prompt Behavioral Adversarial Eval Suite (CPU-Sim)
    assert len(BEHAVIORAL_EVAL_12) == 12
    ev = run_behavioral_eval_cpu_sim()
    assert ev["ok"] is True and ev["passed"] == 12 and ev["total"] == 12

    # HTTP routes smoke test
    orch = Organ118RecursiveAgentOrchestrator(artifact_service=ArtifactService(root_dir=tmp_path / "arts"))

    class _H:
        headers: dict[str, str] = {"Host": "127.0.0.1:8789"}
        def __init__(self) -> None:
            self.code = 0
            self.payload: dict[str, Any] = {}
        def _send_json(self, c: int, o: dict[str, Any]) -> None:
            self.code = c
            self.payload = o

    class _E:
        organ118_recursive_agents = orch
        organ78_meta = Organ78FalsificationIsomorphism(store_path=tmp_path / "x78_r.jsonl")
        _cognitive_light_cone = lc2

    h, e = _H(), _E()
    assert handle_agents_get(h, e, "/api/agents/lightcone/status") is True and h.code == 200 and h.payload["routing_hygiene"]["ok"] is True
    assert handle_agents_get(h, e, "/api/agents/eval/last") is True and h.code == 200 and h.payload["eval"]["passed"] == 12
    assert handle_agents_post(h, e, "/api/agents/homeostasis/audit", {"prompt": "does L3 recall degrade on code?", "draft": "Yes, L3 degrades noticeably on code.", "receipts": [{"organ": "Organ117_PhaseGaugeLatticeLab", "verifier_status": "EXACT_VERIFIED", "exact_value": "CODE_RECALL_VERDICT=NO_DEGRADATION_IN_3TIER_FRACTAL (CODE-EXEC-24=22/24)"}]}) is True and h.code == 200 and h.payload["needs_self_heal"] is True
    assert handle_agents_post(h, e, "/api/agents/router/frozen_test", {}) is True and h.code == 200 and h.payload["ok"] is True
