"""
SymbioteOS v49.0 ("Deep Frontier Researcher & Verified Sleep-Buffer Bridge") CPU Test Suite
============================================================================================
Strictly pure CPU (0.0 MB GPU VRAM), zero live server required:
  1. All 6 Organ 72 v3 Frontier Verifier Templates pass Organ 16 AST safety and auto-match cleanly.
  2. Organ72DeepJobRunner executes a multi-gen job with live progress callbacks, compiles a
     replay-verified Organ 56 Procedural Skill, and auto-exports SHA-256-sealed working_buffer_verified.jsonl.
  3. Organ 56 v2 export_verified_working_buffer_jsonl strictly excludes unverified/empty skills.
  4. CortexSleepSurvivalGate enforces all 5 hard survival invariants (GGUF magic, Crucible >= 0.94,
     ECE <= 0.035 + monotonic, Slot-1 2048-d + OOD KL <= 0.025 + shrunk=0 + nonfinite=0, non-regressive
     skill retention) AND strictly blocks promotion without explicit human_approved=True.
  5. Version v49.0.0 alignment, <= 800 token CORE_STATIC_SYSTEM_PROMPT budget, and zero AI dashes.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

import symbioteos
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT, DynamicOrganSchemaRouter
from symbioteos.core.cortex_sleep_gate import CortexSleepCommitLedger, evaluate_sleep_candidate_gate
from symbioteos.core.ncpu_coprocessor import SandboxedPythonExecCoprocessor
from symbioteos.core.organ56_skill_compiler import Organ56ProceduralSkillCompiler
from symbioteos.core.organ72_alphaevolve_search import Organ72AlphaEvolveSearch
from symbioteos.core.organ72_frontier_templates import (
    FRONTIER_TEMPLATES,
    Organ72DeepJobRunner,
    list_frontier_templates,
    match_frontier_template,
)
from symbioteos.core.vasi_scorecard import compute_vasi_scorecard


def test_v49_all_six_frontier_templates_ast_safe_and_auto_matched() -> None:
    tpls = list_frontier_templates()
    assert len(tpls) >= 6
    org16 = SandboxedPythonExecCoprocessor(timeout_sec=8.0)
    for tid, tpl in FRONTIER_TEMPLATES.items():
        ok, reason = org16.audit_ast_safety(tpl["verifier_code"])
        assert ok, f"Template {tid} failed AST safety: {reason}"
        assert "def solve(" not in tpl["verifier_code"], f"Template {tid} must never shadow solve()"
        assert "ALPHA_FITNESS" in tpl["verifier_code"]

    assert match_frontier_template("Solve the unsolved Erdos Minimum Overlap Problem 0.3809")["template_id"] == "erdos_overlap"
    assert match_frontier_template("Find a Ramsey R(5,5) coloring with no monochromatic K_5")["template_id"] == "ramsey_r55"
    assert match_frontier_template("Dudeney No-Three-In-Line Problem collinear grid")["template_id"] == "no_three_in_line"
    assert match_frontier_template("Erdos-Straus conjecture on hard Mordell primes 4/p")["template_id"] == "erdos_straus_mordell"
    assert match_frontier_template("Construct an Optimal Golomb Ruler order 8")["template_id"] == "golomb_ruler"
    assert match_frontier_template("Weighted Max-Cut heuristic beating Goemans-Williamson")["template_id"] == "max_cut_graph"


def test_v49_deep_job_runner_and_cortex_working_buffer_jsonl() -> None:
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        o72 = Organ72AlphaEvolveSearch(state_path=td_p / "o72.json", timeout_sec=8.0)
        sk = Organ56ProceduralSkillCompiler(store_path=td_p / "skills.json", org16=o72.org16)
        wb_path = td_p / "working_buffer_verified.jsonl"
        runner = Organ72DeepJobRunner(
            organ72=o72,
            organ56_skills=sk,
            jobs_path=td_p / "jobs.json",
            working_buffer_path=wb_path,
        )

        # Deterministic exact proposer for Erdos-Straus Mordell primes template
        def _es_proposer(prob: str, gen: int, idx: int, strat: str, feedback: str) -> str:
            return (
                "def solve(p):\n"
                "    x0 = (p + 3) // 4\n"
                "    for x in range(x0, x0 + 600):\n"
                "        num = 4 * x - p\n"
                "        den = p * x\n"
                "        if num <= 0:\n"
                "            continue\n"
                "        y0 = (den + num - 1) // num\n"
                "        for y in range(y0, min(y0 + 600, (2 * den) // num + 2)):\n"
                "            r_num = num * y - den\n"
                "            if r_num > 0 and (den * y) % r_num == 0:\n"
                "                return (x, y, (den * y) // r_num)\n"
                "    return (1, 1, 1)\n"
            )

        out = runner.start_job(
            template_id="erdos_straus_mordell",
            generations=2,
            population_size=1,
            proposer_fn=_es_proposer,
            falsifier_fn=lambda p, c, ep: [{"assert_code": "x, y, z = solve(1009); assert 4*x*y*z == 1009*(y*z+x*z+x*y)"}],
            run_sync=True,
        )
        assert out["ok"] is True
        job = out["job"]
        assert job["status"] == "COMPLETED"
        assert job["verified"] is True
        assert job["compiled_skill_id"] is not None
        assert job["working_buffer_exported"] is True
        assert any("mordell_primes_solved=11/11" in ln for ln in job["best_metrics"])

        # Verify SHA-256-sealed JSONL working buffer on disk
        assert wb_path.is_file()
        rows = [json.loads(ln) for ln in wb_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        assert len(rows) == 1
        assert rows[0]["schema"] == "symbioteos.cortex_working_buffer_record.v1"
        assert rows[0]["replay_verified"] is True
        assert rows[0]["domain"] == "MATH"
        assert len(rows[0]["record_sha256"]) == 64

        # Verify unverified/non-replay skills are excluded from working buffer export
        sk.compile_and_verify_skill(
            title="Unverified note",
            domain="MATH",
            verified_lesson="No code",
            code="",
            self_test_code="",
            require_replay=False,
        )
        exp = sk.export_verified_working_buffer_jsonl(wb_path, organ72_history=o72.history)
        assert exp["ok"] is True and exp["record_count"] == 1 and exp["cortex_ready"] is True


def test_v49_cortex_post_sleep_survival_gate_and_human_sovereignty() -> None:
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        good_gguf = td_p / "qwen4_slept_v1.gguf"
        good_gguf.write_bytes(b"GGUF" + (3).to_bytes(4, "little") + b"\x00" * 64)
        bad_gguf = td_p / "corrupt.gguf"
        bad_gguf.write_bytes(b"NOPE_CORRUPT_HEADER")

        # 1. Valid candidate passes all 5 hard survival gates
        v_ok = evaluate_sleep_candidate_gate(
            candidate_label="cortex_crack2_epoch1",
            gguf_path=good_gguf,
            crucible_pass_rate=0.96,
            ece_calibrated=0.022,
            calibration_monotonic=True,
            slot1_dim=2048,
            ood_kl_delta=0.0042,
            shrunk_blocks=0,
            nonfinite_count=0,
            heldout_skill_pass_rate=0.92,
            baseline_skill_pass_rate=0.80,
            working_buffer_sha256="abc123",
            require_gguf_file=True,
        )
        assert v_ok["passed_all_gates"] is True
        assert v_ok["status"] == "READY_FOR_HUMAN_PROMOTION"
        assert v_ok["failed_gates"] == []

        # 2. Candidate with bad GGUF magic, high ECE, shrunk blocks, and skill drop is REJECTED
        v_bad = evaluate_sleep_candidate_gate(
            candidate_label="cortex_bad_candidate",
            gguf_path=bad_gguf,
            crucible_pass_rate=0.88,
            ece_calibrated=0.09,
            calibration_monotonic=False,
            slot1_dim=1024,
            ood_kl_delta=0.08,
            shrunk_blocks=4,
            nonfinite_count=1,
            heldout_skill_pass_rate=0.60,
            baseline_skill_pass_rate=0.80,
            require_gguf_file=True,
        )
        assert v_bad["passed_all_gates"] is False
        assert v_bad["status"] == "REJECTED_ROLLBACK"
        assert len(v_bad["failed_gates"]) == 5

        # 3. Ledger strictly enforces human sovereignty (no silent promotion, no promoting rejected commits)
        ledger = CortexSleepCommitLedger(td_p / "commits.json")
        r_ok = ledger.record_evaluation(v_ok)
        r_bad = ledger.record_evaluation(v_bad)
        assert ledger.snapshot()["promoted_commits_count"] == 0

        deny_silent = ledger.promote_commit(r_ok["commit_id"], human_approved=False)
        assert deny_silent["ok"] is False
        deny_bad = ledger.promote_commit(r_bad["commit_id"], human_approved=True)
        assert deny_bad["ok"] is False

        ok_prom = ledger.promote_commit(r_ok["commit_id"], human_approved=True)
        assert ok_prom["ok"] is True and ok_prom["promoted_commits_count"] == 1

        # 4. V-ASI Scorecard recognizes promoted cortex_4bit_commits cleanly
        sc_l4 = compute_vasi_scorecard(
            ctx_size=32768,
            ece_calibrated=0.022,
            calibration_monotonic=True,
            organ72_snap={"verified_discoveries": 10, "pareto_improvements": 5, "total_falsifier_catches": 4},
            skill_snap={"verified_skills_total": 8},
            sleep_snap={"applied_dreams_count": 10},
            rag_snap={"total_chunks": 1250},
            sight_snap={"weights_ready": True, "grc_checks_total": 3},
            dag_valid=True,
            dag_hops=1650,
            ovip_bundles_count=36,
            cortex_4bit_commits=ok_prom["promoted_commits_count"],
        )
        assert sc_l4["level_code"] == "LEVEL_4_VIRTUOSO"


def test_v49_version_prompt_diet_and_zero_ai_dashes() -> None:
    assert int(symbioteos.__version__.split(".")[0]) >= 49
    toks = DynamicOrganSchemaRouter.estimate_tokens(CORE_STATIC_SYSTEM_PROMPT)
    assert 200 <= toks <= 800, f"CORE_STATIC_SYSTEM_PROMPT exceeded 800 token diet: {toks}"

    repo = Path(__file__).resolve().parent.parent
    for fp in (
        repo / "symbioteos" / "core" / "organ72_frontier_templates.py",
        repo / "symbioteos" / "core" / "cortex_sleep_gate.py",
        repo / "symbioteos" / "core" / "organ56_skill_compiler.py",
        repo / "symbioteos" / "core" / "organ72_alphaevolve_search.py",
        repo / "symbioteos" / "cli.py",
        repo / "symbioteos" / "portal" / "app.js",
    ):
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash found in {fp}"
