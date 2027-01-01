"""
SymbioteOS v115.0 Pure-CPU Verification Suite (`0.0 MB` Extra GPU VRAM)
=======================================================================
Covers all 4 pillars of Paper LXV:
  1. Pillar 1: Organ 124 Autonomous Algorithmic Synthesis Solver (all 5 Layer-A
     Organ 16 sandbox primitives + Layer-B mock LLM synthesis & 1-shot repair +
     Hop-0 council routing + Bio-Net beta_0 == 1 + Adaptive Visual proof card)
  2. Pillar 2: 256-Expert Empirical MoE Router Calibration (`router_surprise_z`,
     `CALM_ROUTING` on healthy Qwen4 L39 `H=5.3148`, `ROUTER_CONFUSION_SPIKE` on
     spike) + Chunk-#1 `silicon_neurophysics_prefill` SSE wiring
  3. Pillar 3: Multi-Backbone `PhaseGlimmer-30B + DFlash-2` Auto-Discovery
     (`PHASEATTN_DIAG_GATE=1`, `spec_n_max=8`, Stock `env={}` isolation) &
     `CHARGE_NEGATION_TYPO` Paul-trap polarity guard
  4. Pillar 4: Science Vault Pack #34, `115.0.0` Version Alignment & Hard Budgets

Strictly pure CPU (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_organ124_all_5_algorithmic_primitives_and_visual_card() -> None:
    from symbioteos.core.adaptive_visual_compiler import compile_visuals_from_receipt
    from symbioteos.core.law35_mti_interruption import plan_polymath_hop0_council
    from symbioteos.core.organ124_algorithmic_solver import Organ124AlgorithmicSynthesisSolver

    o124 = Organ124AlgorithmicSynthesisSolver()

    # Exact Cis-Lunar Matrix-Chain DP (closes the 69,000 -> 26,000 live mental-math crack!)
    r_mc = o124.dispatch_from_prompt(
        "Compute the exact minimum number of scalar multiplications for matrix chain dimensions [10, 30, 5, 60] and [40, 20, 30, 10, 30]."
    )
    assert r_mc["ok"] is True and r_mc["verifier_status"] == "EXACT_VERIFIED"
    assert "4500" in r_mc["exact_value"] and "26000" in r_mc["exact_value"]
    assert "((A(BC))D)" in r_mc["exact_value"]
    vis = compile_visuals_from_receipt(r_mc)
    assert len(vis) == 1 and vis[0]["kind"] == "table" and "26000" in vis[0]["csv"]

    # Weighted interval DP, Bellman-Ford, Convex Hull, Egyptian 4/101
    r_wi = o124.dispatch_from_prompt("weighted interval scheduling [(1,3,5),(2,5,6),(4,6,5),(6,7,4),(5,8,11),(7,9,2)]")
    assert r_wi["ok"] is True and "max_weight=17" in r_wi["exact_value"]

    r_bf = o124.dispatch_from_prompt("Bellman-Ford negative cycle edges (0->1:4, 1->2:-6, 2->0:1, 0->3:5)")
    assert r_bf["ok"] is True and "has_reachable_negative_cycle=True" in r_bf["exact_value"] and "cycle_weight=-1" in r_bf["exact_value"]

    r_ch = o124.dispatch_from_prompt("convex hull perimeter {(0,0),(3,0),(0,4),(1,1),(1.5,0),(0,2)}")
    assert r_ch["ok"] is True and "perimeter=12.0" in r_ch["exact_value"]

    r_es = o124.dispatch_from_prompt("Erdos-Straus 4/101 = 1/x + 1/y + 1/z")
    assert r_es["ok"] is True and "4/101 = 1/" in r_es["exact_value"]

    # Hop-0 Council routes Organ 124 automatically
    council = plan_polymath_hop0_council("Find minimum scalar multiplications for matrix chain dimensions [40, 20, 30, 10, 30].", max_organs=6)
    assert any(c["organ"] == "Organ124_AlgorithmicSynthesisSolver" for c in council)


def test_organ124_layer_b_llm_synthesis_and_repair() -> None:
    from symbioteos.core.organ124_algorithmic_solver import Organ124AlgorithmicSynthesisSolver

    class _MockQwen:
        available = True
        calls = 0

        def stream_chat(self, msgs, **_kw):
            self.calls += 1
            if self.calls == 1:
                yield ("token", "```python\nassert 1 == 2\nprint('bad')\n```")
            else:
                yield ("token", "```python\nans = sum(i*i for i in range(1, 11))\nassert ans == 385\nprint(f'SUM_SQ={ans}')\n```")

    o124 = Organ124AlgorithmicSynthesisSolver()
    q = _MockQwen()
    res = o124.dispatch_from_prompt("Compute sum of squares 1^2 + ... + 10^2.", qwen4_client=q, allow_llm_synthesis=True)
    assert res["ok"] is True and "SUM_SQ=385" in res["exact_value"]
    assert res["results"][0]["repaired"] is True and q.calls == 2


def test_silicon_bridge_256_expert_calibration_and_chunk1_wiring() -> None:
    from symbioteos.core.silicon_neurophysics_bridge import parse_diag_records

    # Real bare-metal Qwen4 L39 telemetry frame (H_router = 5.3148, n_exp = 256) must read CALM_ROUTING, NOT 0.0476!
    snap_calm = parse_diag_records([
        {"kind": "moe", "step": 0, "pos": 10059, "name": "ffn_moe_logits-39", "n_exp": 256, "entropy": 5.3148, "top8_sum_p": 0.1235, "margin_8_9": 0.0102},
    ])
    assert snap_calm["telemetry_mode"] == "NATIVE_SILICON_DIAG_FILE"
    assert snap_calm["router_health_regime"] == "CALM_ROUTING"
    assert abs(float(snap_calm["router_surprise_z"])) < 0.5
    assert snap_calm["early_presence"] is None and snap_calm["adi"] == 0.0

    # Synthetic confusion spike (> 2.8 sigma above 5.30 baseline? Actually max ln(256)=5.545; test 128-exp spike H=4.75 vs 3.90 -> z=+3.4!)
    snap_spike = parse_diag_records([
        {"kind": "moe", "step": 1, "pos": 4096, "name": "ffn_moe_logits-23", "n_exp": 128, "entropy": 4.75, "top8_sum_p": 0.05, "margin_8_9": 0.001},
    ])
    assert snap_spike["router_health_regime"] == "ROUTER_CONFUSION_SPIKE"
    assert float(snap_spike["router_surprise_z"]) >= 2.8

    q4_src = (REPO_ROOT / "symbioteos" / "qwen4_client.py").read_text(encoding="utf-8")
    co_src = (REPO_ROOT / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8")
    app_src = (REPO_ROOT / "symbioteos" / "portal" / "app.js").read_text(encoding="utf-8")
    assert "silicon_neurophysics_prefill" in q4_src
    assert "silicon_neurophysics_prefill" in co_src and "SYMBIOTE_TOKEN1_ABORT" in co_src
    assert "silicon_neurophysics_prefill" in app_src


def test_glimmer_30b_autodiscovery_and_paul_charge_negation_guard(tmp_path: Path) -> None:
    from symbioteos.core.receipt_polarity_guard import evaluate_morphogenetic_error
    from symbioteos.qwen4_client import build_llama_server_cmd, resolve_phaseattn_v6_env
    from symbioteos.runtime_paths import PHASE_GLIMMER_30B_GGUF

    # Stock env={} remains untouched
    _, meta_stock = build_llama_server_cmd(env={})
    assert meta_stock["model_profile"] == "stock"

    # phase_glimmer_30b enables PHASEATTN_DIAG_GATE=1 automatically when diag file is active
    v6_gl, _ = resolve_phaseattn_v6_env(
        "phase_glimmer_30b",
        kv_k="phase_q2",
        kv_v="phase_q2",
        phaseattn_kv_active=True,
        env={"SYMBIOTE_MODEL_PROFILE": "phase_glimmer_30b", "PHASEATTN_DIAG_FILE": str(tmp_path / "gl.jsonl")},
    )
    assert v6_gl.get("PHASEATTN_DIAG_GATE") == "1"

    if PHASE_GLIMMER_30B_GGUF is not None and PHASE_GLIMMER_30B_GGUF.is_file():
        _, meta_gl = build_llama_server_cmd(env={"SYMBIOTE_MODEL_PROFILE": "phase_glimmer_30b"})
        assert "glimmer" in meta_gl["model_gguf_name"].lower()
        assert meta_gl["spec_n_max"] == 8

    # Charge negation typo guard catches 'Paul trap | Charged species only (q=0)'
    ev = evaluate_morphogenetic_error(
        "Can a Paul trap confine neutral 235UF6 (q=0)?",
        "| Paul trap | Charged species only (q=0) | RF confinement requires charge |",
        [],
    )
    assert any(pf["lock_id"] == "CHARGE_NEGATION_TYPO" for pf in ev["polarity_flips"])


def test_v115_version_vault34_bionet_and_hard_budgets() -> None:
    from symbioteos import __version__
    from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
    from symbioteos.core.organ103_bio_network import ORGAN_RECEPTOR_PROFILES
    from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS

    assert int(__version__.split(".")[0]) >= 115
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 34
    assert any("34_v115_organ124_algorithmic_exec" in d["path"] for d in SCIENCE_VAULT_DOCUMENTS)
    assert any(r["organ"] == "Organ124_AlgorithmicSynthesisSolver" for r in ORGAN_RECEPTOR_PROFILES)
    assert len((REPO_ROOT / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines()) < 800
    assert len((REPO_ROOT / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines()) < 1000
    assert len((REPO_ROOT / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8").splitlines()) <= 2550
    assert len(str(CORE_STATIC_SYSTEM_PROMPT).split()) * 1.32 <= 800.0


def test_v115_1_d2_word_boundary_eta_loss_denom_and_organ124_critic() -> None:
    from symbioteos.core.novel_equation_auditor import audit_novel_equations_and_conjectures
    from symbioteos.core.organ124_algorithmic_solver import Organ124AlgorithmicSynthesisSolver
    from symbioteos.core.recursive_agent_engine import run_hostile_critic_gate
    from symbioteos.orchestrator_recursive import apply_surgical_d2_patch

    # 1. Word-boundary-safe surgical D2 patch never leaves a mid-word `.erge` splice!
    p1 = "Each ratio can diverge or become undefined."
    patch = "<<<FIND>>>\nEach ratio can div\n<<<REPLACE>>>\nEach ratio goes beyond its physical domain.\n<<<END>>>"
    patched, n = apply_surgical_d2_patch(p1, patch)
    assert n == 1 and "erge" not in patched and "beyond its physical domain. or become undefined." in patched

    # 2. NovelEquationAuditor catches (1 - eta_loss) in denominator on I_patched!
    eq = audit_novel_equations_and_conjectures(
        "Patch the stability index.",
        "Surgical patched stability index: I_patched = quorum_overlap / ((1 - eta_loss) * (1 + pressure_drift)).",
    )
    assert any(f.get("kind") == "EFFICIENCY_DENOMINATOR_SINGULARITY" for f in (eq.get("findings") or []))
    assert "NUMERATOR" in (eq.get("audit_note") or "")

    # 3. HostileCriticAgent catches Organ 124 matrix-count drift (A_6 on 5-matrix [30,35,15,5,10,20])
    r124 = Organ124AlgorithmicSynthesisSolver().dispatch_from_prompt("matrix chain [30, 35, 15, 5, 10, 20]")
    crit = run_hostile_critic_gate(
        prompt_text="Solve matrix chain [30, 35, 15, 5, 10, 20]",
        draft_text="Optimal parenthesization is (A_1(A_2(A_3(A_4(A_5 A_6))))) with cost 11,875.",
        receipts=[r124],
    )
    assert any(f.get("kind") == "ORGAN124_MATRIX_COUNT_DRIFT" for f in (crit.get("findings") or []))

