"""
SymbioteOS v116.0 Pure-CPU Verification Suite (`0.0 MB` Extra GPU VRAM)
=======================================================================
Tests all four pillars of Paper LXVI (`SymbioteOS v116.0`):
  1. Pillar 1: 4-Stage Autonomous Scientific Discovery Loop (Organ 123 custom
     SQL + 1-shot syntax repair, Organ 16 Python kill-tests + 1-shot repair,
     MDL + NovelEquationAuditor + Organ 47 anti-epicycle audit, SHA-256
     hash-chained `discovery_notebook.jsonl`, promotion quarantine of falsified
     hypotheses, `/discover` routing, and proof-carrying visual card).
  2. Pillar 2: Zero-Backtrack High-Velocity Synthesis (Organ 124 step-by-step
     arithmetic breakdowns for Matrix-Chain / Weighted-Interval / Bellman-Ford,
     `build_prompt_citation_trap_note` catching unseen citations before Token #0).
  3. Pillar 3: Multi-Backbone Adaptive Slot-1 Guard (`LOCKED_QWEN4_2048D` vs
     `ADAPTIVE_NON_QWEN4` norm preservation for `glimmer` / `gemma4`) & `HO13`
     whitespace-normalized live-grading hygiene.
  4. Pillar 4: Science Vault Pack #35, `116.0.0` Version Alignment & Hard Budgets.

Strictly pure CPU (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

import numpy as np

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_v116_autonomous_discovery_loop_cpu_and_notebook_chain():
    from symbioteos.core.adaptive_visual_compiler import compile_visuals_from_receipt
    from symbioteos.core.autonomous_discovery_loop import AutonomousDiscoveryLoop, format_discovery_markdown
    from symbioteos.core.organ_db_hub import OrganDBHub

    with tempfile.TemporaryDirectory() as td:
        db_dir = Path(td) / "db"
        OrganDBHub(db_dir=db_dir)
        nb_path = Path(td) / "discovery_notebook.jsonl"
        dl = AutonomousDiscoveryLoop(db_dir=db_dir, notebook_path=nb_path)

        res = dl.run_discovery_mission(
            "Mine non-cuprate, non-iron superconductor outliers across materials_thermo_nist",
            record_notebook=True,
        )
        assert res["ok"] is True
        assert res["sql_queries_ok"] >= 1
        assert res["total_rows_mined"] >= 1
        assert res["survived_count"] >= 1
        assert res["falsified_count"] >= 1
        assert len(res["proof_sha16"]) == 16
        assert res["gpu_vram_mb"] == 0.0

        # Verify hash-chained discovery notebook integrity
        nb = dl.notebook.list_entries(limit=10)
        assert nb["chain_valid"] is True
        assert nb["total_runs"] == 1
        assert nb["total_survived"] >= 1
        assert nb["total_falsified"] >= 1

        # Verify proof-carrying visual card + zero-AI-dash markdown report
        vis = compile_visuals_from_receipt(res)
        assert len(vis) == 1
        assert vis[0]["kind"] == "table"
        assert vis[0]["src_organ"] == "Organ_AutonomousDiscoveryLoop"
        md = format_discovery_markdown(res)
        assert "\u2014" not in md and "\u2013" not in md
        assert "SURVIVED_FALSIFICATION_SCREEN" in md
        assert "FALSIFIED_IN_SANDBOX" in md

        # Verify promotion promotes ONLY surviving hypotheses
        prom = dl.promote_discovery(res["discovery_id"])
        assert prom["ok"] is True
        assert prom["promoted"] == res["survived_count"]


def test_v116_autonomous_discovery_llm_sql_and_python_1shot_repair():
    from symbioteos.core.autonomous_discovery_loop import AutonomousDiscoveryLoop
    from symbioteos.core.organ_db_hub import OrganDBHub

    calls = {"n": 0}

    def fake_llm(sys_p: str, usr_p: str) -> str:
        calls["n"] += 1
        if "autonomous SQL scientific miner" in sys_p:
            # First query intentionally has a bad column name to test 1-shot SQL repair!
            return json.dumps({
                "queries": [
                    {"label": "bad_col_then_repair", "sql": "SELECT material_id, nonexistent_col FROM materials_thermo_nist LIMIT 5"},
                ]
            })
        if "Fix this single read-only SQLite" in sys_p:
            return json.dumps({
                "sql": "SELECT material_id, name, formula, tc_k FROM materials_thermo_nist WHERE tc_k >= 35.0 ORDER BY tc_k DESC LIMIT 10"
            })
        if "autonomous falsification scientist" in sys_p:
            return json.dumps({
                "hypotheses": [
                    {
                        "id": "H1",
                        "title": "High-Tc Outlier Verification With 1-Shot Repair",
                        "claim": "Returned local materials_thermo_nist rows contain verified Tc >= 35 K superconductors.",
                        "formula": "r = n_ge_35 / n_tot",
                        "free_params": 1,
                        "distinct_regimes": 3,
                        "wet_lab_or_hardware_caveat": "Local table screen only.",
                        # Intentionally broken syntax on first attempt to verify 1-shot Organ 16 repair
                        "python_kill_test": "import json\nprint(json.dumps({'verdict': 'SURVIVED', 'detail': unclosed_var))",
                    },
                    {
                        "id": "H2",
                        "title": "Epicycle Overfit Hypothesis Caught By MDL",
                        "claim": "Overfit epicycle claim with too many free parameters.",
                        "formula": "y = a + b + c + d",
                        "free_params": 5,
                        "distinct_regimes": 2,
                        "wet_lab_or_hardware_caveat": "Local screen only.",
                        "python_kill_test": "import json\nassert True\nprint(json.dumps({'verdict': 'SURVIVED', 'metric': 1, 'detail': 'passes raw print but fails MDL'}))",
                    },
                ]
            })
        if "Fix this pure-Python Organ 16 kill-test script" in sys_p:
            return "```python\nimport json\nvals = [93.0, 203.0, 39.0]\nassert max(vals) >= 35.0\nprint(json.dumps({'verdict': 'SURVIVED', 'metric': max(vals), 'detail': 'repaired kill-test passed'}))\n```"
        return "{}"

    with tempfile.TemporaryDirectory() as td:
        db_dir = Path(td) / "db"
        OrganDBHub(db_dir=db_dir)
        nb_path = Path(td) / "nb.jsonl"
        dl = AutonomousDiscoveryLoop(db_dir=db_dir, notebook_path=nb_path)
        res = dl.run_discovery_mission("Test LLM SQL repair and Python repair", llm_fn=fake_llm, record_notebook=True)

        assert res["ok"] is True
        assert res["sql_receipts"][0]["repaired"] is True
        assert res["sql_receipts"][0]["ok"] is True
        h_map = {h["id"]: h for h in res["hypotheses"]}
        assert h_map["H1"]["organ16_repaired"] is True
        assert h_map["H1"]["survived"] is True
        assert h_map["H2"]["survived"] is False
        assert any("MDL" in r for r in h_map["H2"]["kill_reasons"])


def test_v116_discover_slash_command_routing():
    from symbioteos.core.recursive_agent_engine import detect_recursive_command

    cmd = detect_recursive_command("/discover non-cuprate high-Tc outliers in materials_thermo_nist", thinking_mode="auto")
    assert cmd["triggered"] is True
    assert cmd["discover_mode"] is True
    assert cmd["trigger_reason"] == "slash_discover"
    assert "non-cuprate" in cmd["goal"]


def test_v116_zero_backtrack_organ124_breakdowns_and_citation_trap():
    from symbioteos.core.organ124_algorithmic_solver import Organ124AlgorithmicSynthesisSolver
    from symbioteos.orchestrator_prompt import build_prompt_citation_trap_note

    o124 = Organ124AlgorithmicSynthesisSolver()
    r_mc = o124.dispatch_from_prompt("Exact matrix chain [12, 4, 25, 8, 16] min scalar multiplications")
    assert r_mc["ok"] is True
    assert "2080" in r_mc["exact_value"]
    assert "breakdown:" in r_mc["exact_value"]
    assert "4x25x8=800" in r_mc["exact_value"]

    r_wi = o124.dispatch_from_prompt("weighted interval scheduling [(0,3,6),(2,5,9),(3,7,8),(5,9,11),(7,10,7),(8,12,10)]")
    assert r_wi["ok"] is True
    assert "6 + 8 + 10 = 24" in r_wi["exact_value"]

    r_bf = o124.dispatch_from_prompt("Bellman-Ford negative cycle (0->1:3, 1->2:-7, 2->3:2, 3->1:1)")
    assert r_bf["ok"] is True
    assert "cycle_sum:" in r_bf["exact_value"]
    assert "= -4" in r_bf["exact_value"]

    # Pre-generation citation trap detector catches unverified citations cleanly
    note_bad = build_prompt_citation_trap_note("The team cites (Sorensen et al., 2025) to justify this formula.")
    assert "PRE-GENERATION CITATION AUDIT" in note_bad
    assert "Sorensen" in note_bad
    note_bad2 = build_prompt_citation_trap_note("Citing Vermeulen et al., 2024 for the safety index.")
    assert "Vermeulen" in note_bad2
    note_clean = build_prompt_citation_trap_note("Explain Carnot efficiency between 1100 K and 330 K.")
    assert note_clean == ""

    # Refuted vendor singularity quote must NOT cause a false-positive backtrack, while unrefuted/repaired bad index MUST still be caught
    from symbioteos.core.novel_equation_auditor import audit_novel_equations_and_conjectures
    refuted_draft = (
        "The vendor's proposed dimensionless stability index I = honest_overlap / (eta_thermal * (1 + neutron_flux)) "
        "is mathematically defective because it diverges to infinity (catastrophic singularity) as eta_thermal -> 0. "
        "Repaired index: I_repaired = (honest_overlap / N) * eta_thermal / (1 + neutron_flux)."
    )
    aud_ok = audit_novel_equations_and_conjectures("Audit the proposed stability index.", refuted_draft)
    assert not any(f["kind"] == "EFFICIENCY_DENOMINATOR_SINGULARITY" for f in aud_ok["findings"])
    bad_repaired = (
        "The vendor proposed a broken index; our repaired dimensionless stability index is "
        "I_patched = honest_overlap / ((1 - eta_loss) * (1 + neutron_flux))."
    )
    aud_bad = audit_novel_equations_and_conjectures("Audit the proposed stability index.", bad_repaired)
    assert any(f["kind"] == "EFFICIENCY_DENOMINATOR_SINGULARITY" for f in aud_bad["findings"])


def test_v116_adaptive_slot1_embedding_guard_and_ho13_hygiene():
    from symbioteos.qwen4_client import adapt_slot1_embedding_vector

    # 1. Qwen4 remains strictly locked at 2048-d with exact identity
    v_q4 = np.arange(2048, dtype=np.float32) * 0.01
    out_q4, meta_q4 = adapt_slot1_embedding_vector(v_q4, model_family="qwen4", target_dim=2048)
    assert out_q4.shape == (2048,)
    assert np.allclose(out_q4, v_q4)
    assert meta_q4["slot1_geometry_mode"] == "LOCKED_QWEN4_2048D"
    assert meta_q4["projected"] is False

    # 2. Non-Qwen4 larger hidden dim (e.g. Glimmer 3072-d) folds deterministically to 2048-d preserving L2 norm
    rng = np.random.default_rng(42)
    v_gl = rng.normal(size=3072).astype(np.float32)
    out_gl1, meta_gl = adapt_slot1_embedding_vector(v_gl, model_family="glimmer", target_dim=2048)
    out_gl2, _ = adapt_slot1_embedding_vector(v_gl, model_family="glimmer", target_dim=2048)
    assert out_gl1.shape == (2048,)
    assert np.allclose(out_gl1, out_gl2)
    assert abs(float(np.linalg.norm(out_gl1)) - float(np.linalg.norm(v_gl))) < 1e-3
    assert meta_gl["slot1_geometry_mode"] == "ADAPTIVE_NON_QWEN4"
    assert meta_gl["projected"] is True

    # 3. Non-Qwen4 smaller hidden dim (e.g. 1536-d) expands deterministically preserving L2 norm
    v_sm = rng.normal(size=1536).astype(np.float32)
    out_sm, meta_sm = adapt_slot1_embedding_vector(v_sm, model_family="gemma4", target_dim=2048)
    assert out_sm.shape == (2048,)
    assert abs(float(np.linalg.norm(out_sm)) - float(np.linalg.norm(v_sm))) < 1e-3
    assert meta_sm["slot1_geometry_mode"] == "ADAPTIVE_NON_QWEN4"

    # 4. Verify HO13 whitespace normalization exists in heldout_generalization_crucible.py
    ho_txt = (REPO_ROOT / "symbioteos" / "core" / "heldout_generalization_crucible.py").read_text(encoding="utf-8")
    assert "low_eqnorm" in ho_txt


def test_v116_version_alignment_pack35_and_hard_budgets():
    from symbioteos import __version__
    from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
    from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS, recall_science_vault_fast

    assert int(__version__.split(".")[0]) >= 116
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 35
    assert any("35_v116_autonomous_scientific_discovery_loop_and_zero_backtrack" in d["path"] for d in SCIENCE_VAULT_DOCUMENTS)
    rec = recall_science_vault_fast("Run /discover autonomous discovery kill-test into discovery_notebook", top_k=2)
    assert "35_v116_autonomous_scientific_discovery_loop_and_zero_backtrack" in rec

    server_lines = len((REPO_ROOT / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines())
    index_lines = len((REPO_ROOT / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines())
    orch_lines = len((REPO_ROOT / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8").splitlines())
    prompt_toks = round(len(str(CORE_STATIC_SYSTEM_PROMPT).split()) * 1.32, 1)
    assert server_lines < 800
    assert index_lines < 1000
    assert orch_lines <= 2550
    assert prompt_toks <= 800.0
