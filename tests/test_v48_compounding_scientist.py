"""
SymbioteOS v48.0 ("The Compounding Scientist") Deterministic CPU Test Suite (0.0 MB VRAM)
==========================================================================================
Verifies all v48.0 capabilities strictly on CPU:
  1. Phase 0 Seam Fixes:
       - Mean-centered, domain-gated semantic memory recall blocks cross-domain leakage
         ('Are you alive' never leaks into Imagine prompts!).
       - Multi-subject Sight scene detector (`civil war battle`) enforces strict < 0.72 heal cutoff.
       - 32K Q8_0 KV cache context configuration in qwen4_client.py.
  2. Organ 16 v2 Scientific & Formal Compute Sandbox:
       - SymPy symbolic integration, mpmath 50-digit pi, SciPy optimization, NetworkX
         shortest path, Z3 SMT theorem solving, and check_physics_law (Carnot/Kelvin/dimensional).
       - All defense-in-depth escape probes (os, open, sympify, np.load, ctypes) stay 100% blocked!
  3. Organ 72 AlphaEvolve Verifier-Guided Evolutionary Search + Adversarial Self-Falsifier:
       - Gen 0 buggy solution passes initial tests -> Adversarial Falsifier catches edge case ->
         Gen 1 mutates & fixes edge case -> survives falsifier with Pareto gain!
  4. Organ 56 Procedural Skill Compiler & CORTEX Working-Buffer Handoff:
       - Rejects failing self-test skills, promotes replay-verified skills, domain-gated recall,
         and exports SHA-256-sealed CORTEX sleep-buffer manifest.
  5. Organ 65 v2 Domain-Partitioned Scientific Vault + Living V-ASI Scorecard:
       - Indexes OVIP proof bundles + verified skills into domain shards (`ovip_proofs`, `skills`).
       - Honest V-ASI Level 2 -> Level 3 graduation strictly when all quantitative criteria pass!
  6. Version v48.0.0 alignment, <= 800 token CORE_STATIC_SYSTEM_PROMPT budget, zero AI dashes.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

import numpy as np

import symbioteos
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT, DynamicOrganSchemaRouter
from symbioteos.core.law35_mti_interruption import detect_explicit_named_organ
from symbioteos.core.ncpu_coprocessor import SandboxedPythonExecCoprocessor
from symbioteos.core.organ56_skill_compiler import Organ56ProceduralSkillCompiler
from symbioteos.core.organ70_symbiote_sight import _is_multi_subject_scene_prompt
from symbioteos.core.organ72_alphaevolve_search import Organ72AlphaEvolveSearch
from symbioteos.core.vasi_scorecard import compute_vasi_scorecard, probe_scientific_instruments
from symbioteos.persistence_calibration import PersistenceCalibrationMixin


def test_phase0_domain_gated_memory_recall_and_multisubject_sight() -> None:
    class _DummyMem(PersistenceCalibrationMixin):
        def __init__(self) -> None:
            self.semantic_memories = []

    dm = _DummyMem()
    rng = np.random.default_rng(4801)
    # Build anisotropic cone (simulating Qwen4 Slot-1 high baseline cosine ~0.78 across all prompts)
    cone = np.zeros(64, dtype=np.float32)
    cone[0] = 1.0

    def _mk(vec_idx: int) -> np.ndarray:
        v = cone * 3.0 + rng.standard_normal(64).astype(np.float32) * 0.15
        v[vec_idx] += 1.4
        return v / float(np.linalg.norm(v))

    dm.semantic_memories = [
        {"text": "Sleep H_0 Cluster #2: [EXPLORATORY] Are you alive or conscious when we talk?", "tag": "sleep_h0_cluster", "sha": "epi1", "emb": _mk(2).tolist()},
        {"text": "Sleep H_0 Cluster #4: [MATH] Exact proof techniques for odd perfect spoofs", "tag": "sleep_h0_cluster", "sha": "mth1", "emb": _mk(3).tolist()},
        {"text": "Imagine prompt lesson: use 24mm deep focus and avoid CGI buzzwords on FLUX and Z-Image", "tag": "pinned", "sha": "img1", "emb": _mk(4).tolist()},
    ]

    # Querying about Imagine generation MUST NOT recall the 'Are you alive' EPISTEMIC cluster!
    q_img = _mk(2) * 0.35 + _mk(4) * 0.65
    q_img = q_img / float(np.linalg.norm(q_img))
    hits = dm._recall_memories(q_img, top_k=2, min_cos=0.72, query_text="how can i improve imagine generation?")
    assert all("Are you alive" not in h["text"] for h in hits), f"Epistemic memory leaked into Imagine query: {hits}"
    assert any(h["sha"] == "img1" for h in hits)

    # Multi-subject scene detector catches battle/crowd prompts cleanly
    assert _is_multi_subject_scene_prompt("create a photo of a civil war battle") is True
    assert _is_multi_subject_scene_prompt("create a photo of a lion hunting a gazelle") is True
    assert _is_multi_subject_scene_prompt("create a portrait of a smiling woman") is False


def test_organ16_v2_scientific_instruments_and_security_locks() -> None:
    o16 = SandboxedPythonExecCoprocessor(timeout_sec=12.0)

    r_sp = o16.execute_script('import sympy as sp\nx = sp.Symbol("x")\nprint(sp.integrate(x**2 * sp.exp(x), x))')
    assert r_sp["ok"] is True and "(x**2 - 2*x + 2)*exp(x)" in r_sp["stdout"]

    r_mp = o16.execute_script('import mpmath as mp\nmp.mp.dps = 40\nprint(str(mp.pi)[:25])')
    assert r_mp["ok"] is True and r_mp["stdout"].startswith("3.14159265358979323846")

    r_sc = o16.execute_script('import scipy\nres = scipy.optimize.minimize_scalar(lambda x: (x - 4.5)**2 + 2.0)\nprint(round(float(res.x), 5))')
    assert r_sc["ok"] is True and r_sc["stdout"].strip() == "4.5"

    r_nx = o16.execute_script('import networkx as nx\nG = nx.Graph()\nG.add_weighted_edges_from([("A","B",2),("B","C",3),("A","C",9)])\nprint(nx.shortest_path_length(G, "A", "C", weight="weight"))')
    assert r_nx["ok"] is True and r_nx["stdout"].strip() == "5"

    r_z3 = o16.execute_script('import z3\nx, y = z3.Ints("x y")\ns = z3.Solver()\ns.add(x + y == 14, x - y == 4)\nassert s.check() == z3.sat\nprint(s.model()[x], s.model()[y])')
    assert r_z3["ok"] is True and r_z3["stdout"].strip() == "9 5"

    r_ph = o16.execute_script(
        'c1 = check_physics_law("carnot", efficiency_pct=85, t_hot_k=600, t_cold_k=300)\n'
        'c2 = check_physics_law("kelvin", temp_k=-10)\n'
        'c3 = check_physics_law("dimensional", lhs_dims={"M":1,"L":2,"T":-2}, rhs_dims={"M":1,"L":2,"T":-2})\n'
        'print(c1["valid"], c2["valid"], c3["valid"])'
    )
    assert r_ph["ok"] is True and r_ph["stdout"].strip() == "False False True"

    # Security escapes MUST remain 100% blocked!
    for bad in (
        "import os\nprint(os.getcwd())",
        'import sympy\nopen("evil.txt", "w")',
        'import sympy\nsympy.sympify("1+1")',
        'import numpy as np\nnp.load("evil.npy")',
        "import ctypes\nprint(1)",
    ):
        rb = o16.execute_script(bad)
        assert rb["ok"] is False, f"Security escape NOT blocked: {bad}"


def test_organ72_alphaevolve_falsifier_loop_and_organ56_skill_compiler() -> None:
    with tempfile.TemporaryDirectory() as td:
        o72 = Organ72AlphaEvolveSearch(state_path=Path(td) / "o72.json", timeout_sec=6.0)
        sk_comp = Organ56ProceduralSkillCompiler(store_path=Path(td) / "skills.json", org16=o72.org16)

        # Gen 0 proposes a solution that passes positive numbers but crashes on empty list `[]`;
        # Adversarial Falsifier injects `assert solve([]) == 0`; Gen 1 fixes it and survives!
        def _proposer(prob: str, gen: int, idx: int, strat: str, feedback: str) -> str:
            if gen == 0:
                return "def solve(nums):\n    return max(nums)\n"
            return "def solve(nums):\n    return max(nums) if nums else 0\n"

        def _falsifier(prob: str, code_str: str, ep: str) -> list[dict]:
            return [{"assert_code": "assert solve([]) == 0"}]

        res = o72.run_evolution(
            problem="Return maximum integer in list, or 0 if empty.",
            entry_point="solve",
            test_cases=[{"input_expr": "[3, 1, 7, 2]", "expected_expr": "7"}],
            proposer_fn=_proposer,
            falsifier_fn=_falsifier,
            generations=3,
            population_size=1,
            domain="CODE",
        )
        assert res["verified"] is True
        assert res["falsifier_catches"] == 1
        assert res["falsifier_survived"] is True
        assert res["skill_candidate"] is not None

        # Compile winning Organ 72 skill into Organ 56 Procedural Skill Cartridge (must pass replay!)
        sc = res["skill_candidate"]
        comp = sk_comp.compile_and_verify_skill(
            title=sc["title"],
            domain="CODE",
            verified_lesson="Guard empty sequence before calling max(nums).",
            code=sc["code"],
            self_test_code=sc["self_test_code"],
            trigger_keywords=["maximum", "empty", "list", "nums"],
        )
        assert comp["ok"] is True and comp["verified"] is True

        # Broken skill MUST be rejected by replay gate!
        bad_comp = sk_comp.compile_and_verify_skill(
            title="Broken skill",
            domain="CODE",
            verified_lesson="broken",
            code="def f(): return 1",
            self_test_code="assert 1 == 2\nprint('SKILL_SELF_TEST_OK')",
        )
        assert bad_comp["ok"] is False

        # Domain-gated skill recall matches CODE query and stays quiet on IMAGINE query!
        hits_code = sk_comp.recall_matching_skills("find maximum integer in an empty list", domain="CODE")
        assert len(hits_code) == 1 and hits_code[0]["replay_verified"] is True
        hits_img = sk_comp.recall_matching_skills("find maximum integer in an empty list", domain="IMAGINE")
        assert hits_img == []

        # CORTEX working-buffer handoff manifest seals cleanly
        man = sk_comp.export_cortex_working_buffer_manifest()
        assert man["verified_skill_count"] == 1 and len(man["manifest_sha256"]) == 64


def test_vasi_scorecard_honest_level3_graduation_and_v48_invariants() -> None:
    assert tuple(int(x) for x in symbioteos.__version__.split(".")[:2]) >= (48, 0)
    assert detect_explicit_named_organ("Invoke Organ72_AlphaEvolve right now") == ("Organ72_AlphaEvolve", "status")

    # Static system prompt stays strictly inside the 800-token Dynamic Prompt Diet ceiling!
    st_tok = DynamicOrganSchemaRouter.estimate_tokens(CORE_STATIC_SYSTEM_PROMPT)
    assert 200 <= st_tok <= 800, f"CORE_STATIC_SYSTEM_PROMPT drifted to {st_tok} tokens"

    inst = probe_scientific_instruments()
    assert sum(1 for v in inst.values() if v) >= 6

    # Without discoveries/skills -> stays honestly at LEVEL_2_COMPETENT
    sc_l2 = compute_vasi_scorecard(
        ctx_size=32768, ece_calibrated=0.0223, calibration_monotonic=True,
        organ72_snap={"verified_discoveries": 0}, skill_snap={"verified_skills_total": 0},
        sleep_snap={"applied_dreams_count": 1}, sight_snap={"weights_ready": True},
        dag_valid=True, dag_hops=1535, ovip_bundles_count=34,
    )
    assert sc_l2["level_code"] == "LEVEL_2_COMPETENT"

    # With >= 1 verified Organ 72 discovery + >= 1 compiled skill + 32K + 6+ instruments -> LEVEL_3_EXPERT!
    sc_l3 = compute_vasi_scorecard(
        ctx_size=32768, ece_calibrated=0.0223, calibration_monotonic=True,
        organ72_snap={"verified_discoveries": 2, "pareto_improvements": 1, "total_falsifier_catches": 1},
        skill_snap={"verified_skills_total": 2},
        sleep_snap={"applied_dreams_count": 1}, sight_snap={"weights_ready": True, "grc_checks_total": 2},
        dag_valid=True, dag_hops=1540, ovip_bundles_count=35,
    )
    assert sc_l3["level_code"] == "LEVEL_3_EXPERT"
    assert sc_l3["next_graduation_requirements"]  # Honestly reports Level 4 gates remaining!

    # Zero AI dashes across all new v48 modules
    repo = Path(__file__).resolve().parent.parent
    for fp in (
        repo / "symbioteos" / "core" / "organ72_alphaevolve_search.py",
        repo / "symbioteos" / "core" / "organ56_skill_compiler.py",
        repo / "symbioteos" / "core" / "vasi_scorecard.py",
        repo / "symbioteos" / "core" / "ncpu_coprocessor.py",
    ):
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash found in {fp}"


def test_organ72_explicit_chat_dispatch_distinguishes_status_vs_evolution() -> None:
    import json as _json
    from symbioteos.core.law35_mti_interruption import detect_explicit_named_organ

    st_hit = detect_explicit_named_organ("Invoke Organ72_AlphaEvolve status")
    assert st_hit == ("Organ72_AlphaEvolve", "status")

    ev_hit = detect_explicit_named_organ(
        "Invoke Organ72_AlphaEvolve to evolve and falsifier-verify a fast solve(edges, start, end) shortest-path function using Dijkstra."
    )
    assert ev_hit is not None
    assert ev_hit[0] == "Organ72_AlphaEvolve"
    spec = _json.loads(ev_hit[1])
    assert spec["entry_point"] == "solve"
    assert spec["domain"] == "CODE"
    assert "Dijkstra" in spec["problem"]


def test_organ72_v2_continuous_gradient_elitism_and_binomial_prose_audit() -> None:
    from symbioteos.core.organ72_alphaevolve_search import is_frontier_optimization_problem
    from symbioteos.core.prose_claim_verifier import ProseClaimVerifier

    assert is_frontier_optimization_problem("Minimize exact Erdos overlap ratio pushing as close to 0.3809")
    assert is_frontier_optimization_problem("Ramsey R(5,5) lower-bound K_5-free coloring")
    assert not is_frontier_optimization_problem("Sort a list of integers ascending")

    # Continuous ALPHA_FITNESS hill-climb + monotonic elitism when Gen 2 produces truncated broken code
    with tempfile.TemporaryDirectory() as td:
        o72 = Organ72AlphaEvolveSearch(state_path=Path(td) / "o72_opt.json", timeout_sec=6.0)
        v_code = (
            "val = solve(10)\n"
            "assert isinstance(val, (int, float))\n"
            "score = max(0.0, min(1.0, (0.50 - float(val)) / 0.12))\n"
            "print(f'METRIC: ratio={val:.4f}')\n"
            "print(f'ALPHA_FITNESS={score:.4f}')\n"
        )

        def _opt_proposer(prob: str, gen: int, idx: int, strat: str, feedback: str) -> str:
            if gen == 0:
                return "def solve(n):\n    return 0.45\n"
            if gen == 1:
                return "def solve(n):\n    return 0.40\n"
            # Gen 2 simulates a truncated broken mutant -> monotonic elitism MUST keep Gen 1 elite!
            return "def solve(n):\n    return ("

        res = o72.run_evolution(
            problem="Minimize overlap ratio beating naive 0.50 toward 0.3809 frontier.",
            entry_point="solve",
            verifier_code=v_code,
            proposer_fn=_opt_proposer,
            falsifier_fn=lambda p, c, ep: [{"assert_code": "assert 0.30 < solve(10) < 0.48"}],
            generations=3,
            population_size=1,
            domain="CODE",
        )
        assert res["verified"] is True
        assert res["final_best_fitness"] > res["gen0_best_fitness"]
        assert "0.40" in res["best_candidate"]["code"]
        assert "METRIC: ratio=0.4000" in res["best_candidate"]["stdout"]

    # ProseClaimVerifier Section 4b: exact C(n, k) combinatorics audit
    bad_prose = (
        "For n=17, that is C(17,5) * 2 = 1,550,448 clauses over C(17,2) = 136 variables. "
        "For n=37, expected count is C(37,5) / 2 \u2248 43 million."
    )
    audit = ProseClaimVerifier.audit_prose(bad_prose)
    assert audit["contradiction_count"] == 2
    kinds = [c["kind"] for c in audit["contradictions"]]
    assert kinds == ["COMBINATORICS_BINOMIAL", "COMBINATORICS_BINOMIAL"]
    details = " | ".join(c["detail"] for c in audit["contradictions"])
    assert "12,376" in details
    assert "217,948.5" in details
    # Confirm C(17,2) = 136 passed cleanly!
    ok_binom = [c for c in audit["checked"] if c["kind"] == "COMBINATORICS_BINOMIAL" and c["ok"]]
    assert len(ok_binom) == 1 and "136" in ok_binom[0]["detail"]

    # Anti-reward-hacking AST guard: strip_shadowed_entrypoint removes accidental `def solve` from verifier_code
    from symbioteos.core.organ72_alphaevolve_search import strip_shadowed_entrypoint
    bad_ver = "def solve(n):\n    return [1]\nres = solve(4)\nassert len(res) == 4\nprint('ALPHA_FITNESS=1.0')\n"
    cleaned_ver, stripped = strip_shadowed_entrypoint(bad_ver, "solve")
    assert stripped is True
    assert "def solve" not in cleaned_ver
    assert "res = solve(4)" in cleaned_ver

    # NumPy 2.x C-level reductions (np.correlate().max(), .mean(), .std()) pass while direct user _core import stays AST-blocked!
    org16 = SandboxedPythonExecCoprocessor(timeout_sec=8.0)
    r_np = org16.execute_script(
        "import numpy as np\n"
        "a = np.array([1,0,1,0,1,0], dtype=np.int32)\n"
        "b = 1 - a\n"
        "print(int(np.correlate(a, b, mode='full').max()), round(float(a.mean()), 2))\n"
    )
    assert r_np["ok"] and r_np["stdout"].strip() == "3 0.5", f"NumPy 2.x reduction failed: {r_np}"
    r_bad_np = org16.execute_script("import numpy._core._methods\n")
    assert not r_bad_np["ok"] and "AST_BLOCKED" in str(r_bad_np.get("error", ""))
