"""
SymbioteOS v48.0 Core Module: Organ 72 AlphaEvolve Verifier-Guided Evolutionary Search
======================================================================================
Pure-CPU orchestrator (0.0 MB Python GPU VRAM) turning Qwen4's fast local decode into a
closed-loop System-2 evolutionary discovery engine grounded in AlphaEvolve (DeepMind 2025)
and Absolute Zero (Tsinghua / BIGAI, NeurIPS 2025):

  1. Diverse Generation-0 Population: proposes K distinct algorithmic/mathematical candidate
     programs using orthogonal strategies (direct_exact, symbolic_or_smt, constructive_opt).
  2. Exact CPU Verifier Execution: runs every candidate strictly inside Organ 16 v2's
     defense-in-depth sandbox (SymPy, mpmath, SciPy, NumPy, NetworkX, Z3, physics checks),
     measuring exact test pass rate, execution runtime (ms), and AST conciseness.
  3. Adversarial Self-Falsifier: attempts to break the leading candidate with edge-case
     counterexamples; any counterexample that breaks the leader is added to the test bank
     and drives the next evolutionary mutation generation!
  4. Pareto Frontier & Procedural Skill Handoff: seals the best verified solution with a
     SHA-256 hash and emits a replay-verified Procedural Skill candidate for Organ 56.

Zero GPU VRAM in Python. Zero pickle. Strictly zero AI dashes.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import time
from pathlib import Path
from typing import Any, Callable

from symbioteos.core.ncpu_coprocessor import SandboxedPythonExecCoprocessor


_CODE_BLOCK_RE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.S | re.I)


def extract_python_code(text: str) -> str:
    """Extract clean Python source from an LLM response (fenced or bare)."""
    s = str(text or "").strip()
    m = _CODE_BLOCK_RE.search(s)
    if m:
        return m.group(1).strip()
    # Strip any accidental markdown prose lines before first def/import/class
    lines = s.splitlines()
    for i, ln in enumerate(lines):
        st = ln.strip()
        if st.startswith(("import ", "from ", "def ", "class ")):
            return "\n".join(lines[i:]).strip()
    return s


_OPT_FRONTIER_RE = re.compile(
    r"\b(minimiz\w*|maximiz\w*|overlap|ramsey|clique|coloring|frontier|lower[- ]bound|upper[- ]bound|"
    r"beat\w*\s+the|naive\s+[\d\.]+|push\w*\s+as\s+close|optimal|heuristic|annealing|local\s+search|k_?5)\b",
    re.I,
)


def strip_shadowed_entrypoint(verifier_code: str, entry_point: str) -> tuple[str, bool]:
    """
    Anti-reward-hacking AST guard: if an LLM-drafted verifier accidentally defines
    `def <entry_point>(...)` at module level, it would shadow the evolved candidate!
    Remove any top-level function definition named `entry_point` from `verifier_code`.
    """
    src = str(verifier_code or "").strip()
    if not src or not entry_point:
        return src, False
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return src, False
    bad_spans: list[tuple[int, int]] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == entry_point:
            if getattr(node, "lineno", None) and getattr(node, "end_lineno", None):
                bad_spans.append((int(node.lineno), int(node.end_lineno)))
    if not bad_spans:
        return src, False
    lines = src.splitlines()
    keep = []
    for ln_no, line in enumerate(lines, start=1):
        if not any(a <= ln_no <= b for a, b in bad_spans):
            keep.append(line)
    return "\n".join(keep).strip(), True


def is_frontier_optimization_problem(problem: str) -> bool:
    """Detect continuous-objective or non-unique constructive frontier optimization prompts."""
    return bool(_OPT_FRONTIER_RE.search(str(problem or "")))


def compute_pareto_fitness(
    *,
    pass_rate: float,
    runtime_ms: float,
    code_len: int,
    ok: bool,
    extra_score: float | None = None,
) -> float:
    """
    Scalarized Pareto fitness in [0.0, 1.0]:
      - Exactness / objective score dominates (0.85 weight) so fast wrong code NEVER beats right code.
      - Speed bonus (0.10) rewards fast algorithmic improvements once validity/threshold passes.
      - Simplicity bonus (0.05) favors crisp, maintainable code.
    """
    pr = max(0.0, min(1.0, float(pass_rate)))
    if not ok and pr <= 0.0:
        return 0.0
    if extra_score is not None:
        es = max(0.0, min(1.0, float(extra_score)))
        base = 0.85 * es if pr == es else (0.65 * pr + 0.20 * es)
        bonus_gate = bool(ok and es >= 0.55)
    else:
        base = 0.85 * pr
        bonus_gate = bool(pr >= 0.999)
    speed_bonus = 0.10 * (1.0 / (1.0 + max(0.0, float(runtime_ms)) / 600.0)) if bonus_gate else 0.0
    simp_bonus = 0.05 * (1.0 / (1.0 + max(0.0, float(code_len) - 300.0) / 2200.0)) if bonus_gate else 0.0
    return round(max(0.0, min(1.0, base + speed_bonus + simp_bonus)), 4)


class Organ72AlphaEvolveSearch:
    """
    Organ 72 v2: Frontier Verifier-Guided Evolutionary Search & Adversarial Self-Falsifier.
    Operates strictly on CPU over Organ 16 v2's sandboxed execution engine (0.0 MB Python VRAM).
    """

    def __init__(
        self,
        *,
        org16: SandboxedPythonExecCoprocessor | None = None,
        state_path: Path | None = None,
        timeout_sec: float = 12.0,
    ) -> None:
        self.org16 = org16 or SandboxedPythonExecCoprocessor(timeout_sec=float(timeout_sec))
        self.state_path = Path(state_path) if state_path else None
        self.timeout_sec = float(timeout_sec)
        self.total_runs: int = 0
        self.verified_discoveries: int = 0
        self.total_candidates_evaluated: int = 0
        self.total_falsifier_catches: int = 0
        self.pareto_improvements: int = 0
        self.history: list[dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        if not self.state_path or not self.state_path.is_file():
            return
        try:
            d = json.loads(self.state_path.read_text(encoding="utf-8", errors="replace"))
            self.total_runs = int(d.get("total_runs", 0))
            self.verified_discoveries = int(d.get("verified_discoveries", 0))
            self.total_candidates_evaluated = int(d.get("total_candidates_evaluated", 0))
            self.total_falsifier_catches = int(d.get("total_falsifier_catches", 0))
            self.pareto_improvements = int(d.get("pareto_improvements", 0))
            if isinstance(d.get("history"), list):
                self.history = d["history"][-40:]
        except Exception:
            pass

    def _save(self) -> None:
        if not self.state_path:
            return
        try:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "schema": "symbioteos.organ72.alphaevolve.v1",
                "total_runs": self.total_runs,
                "verified_discoveries": self.verified_discoveries,
                "total_candidates_evaluated": self.total_candidates_evaluated,
                "total_falsifier_catches": self.total_falsifier_catches,
                "pareto_improvements": self.pareto_improvements,
                "history": self.history[-40:],
                "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            }
            self.state_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception:
            pass

    def evaluate_candidate(
        self,
        *,
        candidate_code: str,
        verifier_code: str = "",
        test_cases: list[dict[str, Any]] | None = None,
        entry_point: str = "solve",
    ) -> dict[str, Any]:
        """
        Execute one candidate Python solution inside Organ 16 v2's sandboxed runner
        against `verifier_code` and/or explicit `test_cases`, returning exact fitness.
        """
        t0 = time.perf_counter()
        code = extract_python_code(candidate_code)
        if not code:
            return {
                "ok": False,
                "passed_tests": 0,
                "total_tests": max(1, len(test_cases or [])),
                "pass_rate": 0.0,
                "fitness": 0.0,
                "runtime_ms": 0.0,
                "stdout": "",
                "error": "Empty candidate code",
                "code": "",
                "code_sha16": "",
            }

        harness_parts = [code, ""]
        if test_cases:
            harness_parts.append("_o72_passed = 0")
            harness_parts.append(f"_o72_total = {len(test_cases)}")
            harness_parts.append("_o72_errs = []")
            for idx, tc in enumerate(test_cases):
                if tc.get("assert_code"):
                    blk = str(tc["assert_code"]).strip()
                    indented = "\n".join("    " + ln for ln in blk.splitlines())
                    harness_parts.append(
                        f"try:\n{indented}\n    _o72_passed += 1\n"
                        f"except Exception as _e:\n    _o72_errs.append(f'case#{idx}: {{repr(_e)}}')"
                    )
                else:
                    inp = str(tc.get("input_expr", ""))
                    exp = str(tc.get("expected_expr", ""))
                    harness_parts.append(
                        f"try:\n"
                        f"    _got = {entry_point}({inp})\n"
                        f"    _exp = {exp}\n"
                        f"    assert _got == _exp, f'got {{_got!r}} != expected {{_exp!r}}'\n"
                        f"    _o72_passed += 1\n"
                        f"except Exception as _e:\n"
                        f"    _o72_errs.append(f'case#{idx}({inp[:40]}): {{_e}}')"
                    )
            harness_parts.append("print(f'__O72_CASES__={_o72_passed}/{_o72_total}')")
            harness_parts.append("if _o72_errs: print('__O72_ERRS__=' + ' | '.join(_o72_errs[:4]))")

        if verifier_code.strip():
            harness_parts.append(verifier_code.strip())

        full_script = "\n".join(harness_parts) + "\n"
        res = self.org16.execute_script(full_script, timeout_sec=self.timeout_sec)
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        stdout = str(res.get("stdout") or "")
        err = res.get("error")

        passed = 0
        total = len(test_cases or [])
        extra_score: float | None = None
        case_errs = ""

        m_cases = re.search(r"__O72_CASES__=(\d+)/(\d+)", stdout)
        if m_cases:
            passed = int(m_cases.group(1))
            total = max(1, int(m_cases.group(2)))
        m_ce = re.search(r"__O72_ERRS__=(.+)", stdout)
        if m_ce:
            case_errs = m_ce.group(1).strip()
        m_fit = re.search(r"ALPHA_FITNESS=([0-9]+(?:\.[0-9]+)?)", stdout)
        if m_fit:
            try:
                extra_score = max(0.0, min(1.0, float(m_fit.group(1))))
            except Exception:
                extra_score = None

        if total == 0:
            total = 1
            if res.get("ok") and (extra_score is None or extra_score >= 0.55):
                passed = 1
            else:
                passed = 0

        pass_rate = (passed / float(total)) if total > 0 else (1.0 if res.get("ok") else 0.0)
        continuous_opt = bool(m_fit and not m_cases)
        if continuous_opt:
            pass_rate = float(extra_score or 0.0) if res.get("ok") else 0.0
        if not res.get("ok") and not m_cases:
            pass_rate = 0.0

        fit = compute_pareto_fitness(
            pass_rate=pass_rate,
            runtime_ms=ms,
            code_len=len(code),
            ok=bool(res.get("ok")),
            extra_score=extra_score,
        )
        combined_err = str(err or case_errs or "").strip()[:320]
        is_verified_ok = (
            bool(res.get("ok") and float(extra_score or 0.0) >= 0.55)
            if continuous_opt
            else bool(res.get("ok") and pass_rate >= 0.999)
        )
        return {
            "ok": is_verified_ok,
            "exec_ok": bool(res.get("ok")),
            "passed_tests": passed,
            "total_tests": total,
            "pass_rate": round(pass_rate, 4),
            "extra_score": extra_score,
            "fitness": fit,
            "runtime_ms": ms,
            "code_len": len(code),
            "stdout": stdout[:900],
            "error": combined_err,
            "code": code,
            "code_sha16": hashlib.sha256(code.encode("utf-8")).hexdigest()[:16],
        }

    def run_evolution(
        self,
        *,
        problem: str,
        entry_point: str = "solve",
        test_cases: list[dict[str, Any]] | None = None,
        verifier_code: str = "",
        proposer_fn: Callable[[str, int, int, str, str], str] | None = None,
        falsifier_fn: Callable[[str, str, str], list[dict[str, Any]]] | None = None,
        qwen4_complete: Callable[..., str | None] | None = None,
        generations: int = 3,
        population_size: int = 3,
        run_falsifier: bool = True,
        domain: str = "MATH",
        progress_cb: Callable[[dict[str, Any]], None] | None = None,
        cancel_event: Any = None,
    ) -> dict[str, Any]:
        """
        Execute a verified AlphaEvolve evolutionary search loop:
          - Generation 0: diverse candidate strategies (direct_exact, symbolic_smt, constructive)
          - Evaluation: exact execution inside Organ 16 v2 CPU sandbox
          - Adversarial Self-Falsifier: hunts for edge cases that break a 100%-passing leader
          - Mutation Generations 1..G-1: repairs failures / optimizes Pareto speed using tracebacks
        Returns complete glass-box lineage, best verified solution, and Organ 56 Skill candidate!
        """
        t0 = time.perf_counter()
        n_gen = max(1, min(12, int(generations)))
        pop_k = max(1, min(5, int(population_size)))
        active_tests: list[dict[str, Any]] = [dict(tc) for tc in (test_cases or [])]
        is_opt = is_frontier_optimization_problem(problem)
        matched_template_id = ""
        if not active_tests and not verifier_code.strip():
            try:
                from symbioteos.core.organ72_frontier_templates import match_frontier_template
                tpl = match_frontier_template(problem)
                if tpl is not None and tpl.get("verifier_code"):
                    verifier_code = str(tpl["verifier_code"]).strip()
                    matched_template_id = str(tpl["template_id"])
                    is_opt = True
            except Exception:
                pass

        def _try_ast_repair(code_s: str, *, is_verifier: bool = False) -> str:
            clean = extract_python_code(code_s)
            if not clean:
                return ""
            safe, reason = self.org16.audit_ast_safety(clean)
            if safe or not callable(qwen4_complete):
                return clean
            role_lbl = "verification harness" if is_verifier else f"complete Python function `{entry_point}`"
            r_resp = qwen4_complete(
                [
                    {
                        "role": "system",
                        "content": (
                            f"Fix the {role_lbl} so it parses cleanly and passes Organ 16 AST safety. "
                            "Rules: complete all functions cleanly (no truncation), <= 75 lines, no docstrings, "
                            "NO dunder attributes (__name__, __class__, etc.), NO eval/exec/open/os/sys/ctypes. "
                            "Output ONLY one complete ```python ... ``` block."
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"AST/Syntax error to fix: {reason}\nBroken code:\n```python\n{clean[:2200]}\n```",
                    },
                ],
                max_tokens=1800,
                temperature=0.15,
            )
            repaired = extract_python_code(str(r_resp or ""))
            if repaired:
                ok_r, _ = self.org16.audit_ast_safety(repaired)
                if ok_r:
                    return repaired
            return clean

        def _default_llm_propose(prob: str, gen: int, idx: int, strat: str, feedback: str) -> str:
            if not callable(qwen4_complete):
                return ""
            sys_p = (
                "You are Organ 72 v2 (AlphaEvolve Frontier Optimizer) inside SymbioteOS v48.0. "
                f"Write a COMPLETE, self-contained, fast, bug-free Python function `{entry_point}` solving the problem. "
                "You may import math, random, fractions, itertools, collections, heapq, functools, numpy, sympy, mpmath, scipy, networkx, or z3. "
                "CRITICAL RULES: keep code concise (<= 75 lines), omit long docstrings/comments so code NEVER truncates, "
                "NEVER use dunder attributes (__name__, etc.) or os/sys/open/eval/exec/subprocess/ctypes. "
                "RUNTIME BUDGET RULE: total execution across ALL test sizes MUST finish in under 3 seconds! "
                "Use vectorized NumPy (e.g. np.correlate(a, b, mode='full').max(), matrix ops, bitmasks, or O(n) incremental swap deltas) "
                "and strictly cap inner loops (<= 800 iterations for O(n^2) steps, <= 2500 for O(n) steps) so you NEVER time out! "
                "Output ONLY clean Python code inside one ```python ... ``` block, zero prose, zero em-dashes."
            )
            contract_hint = (
                f"Verification harness contract (your `{entry_point}` MUST match these exact argument & return types):\n```python\n{verifier_code[:1200]}\n```\n"
                if verifier_code.strip()
                else ""
            )
            user_p = (
                f"Problem: {prob}\n"
                f"Generation: {gen}, Strategy: {strat}\n"
                + contract_hint
                + (f"Previous feedback / measured metrics / tracebacks to fix or beat:\n{feedback}\n" if feedback else "")
                + f"Define `{entry_point}` completely and optimize both exactness and objective score."
            )
            temp = 0.25 if gen == 0 and idx == 0 else (0.55 if gen == 0 else 0.35)
            resp = qwen4_complete(
                [{"role": "system", "content": sys_p}, {"role": "user", "content": user_p}],
                max_tokens=2048,
                temperature=temp,
            )
            return _try_ast_repair(str(resp or ""), is_verifier=False)

        def _default_llm_falsify(prob: str, code_str: str, ep: str) -> list[dict[str, Any]]:
            if not callable(qwen4_complete):
                return []
            if is_opt:
                sys_p = (
                    "You are an adversarial formal-methods falsifier for a constructive optimization problem. "
                    "Because optimal outputs are NOT unique, emit ONLY a JSON array of 1 to 2 invariant-checking test objects "
                    '[{"assert_code": "res = solve(...); assert ..."}] verifying structural validity and mathematical bounds '
                    "(e.g. exact cardinality, distinct bounds, symmetry, zero diagonal, no forbidden subgraphs, beating naive baseline). "
                    "NEVER hardcode a specific unique output list! NO dunder attrs, NO os/sys/open. JSON array only."
                )
            else:
                sys_p = (
                    "You are an adversarial formal-methods falsifier. Given a problem and a candidate Python function, "
                    "output ONLY a JSON array of 1 to 3 tricky edge-case test objects of the form "
                    '[{"assert_code": "assert solve(...) == ..."}] that are mathematically guaranteed true from the specification '
                    "and designed to catch subtle boundary bugs (empty, zero, negative, ties, duplicates, large inputs). "
                    "NO dunder attrs, NO os/sys/open. No markdown prose outside the JSON array."
                )
            ver_hint = (
                f"\nVerification harness contract (use identical argument & return types):\n```python\n{verifier_code[:900]}\n```"
                if verifier_code.strip()
                else ""
            )
            resp = qwen4_complete(
                [
                    {"role": "system", "content": sys_p},
                    {"role": "user", "content": f"Problem: {prob}\nEntry point: {ep}{ver_hint}\nCandidate code:\n```python\n{code_str[:1800]}\n```"},
                ],
                max_tokens=450,
                temperature=0.2,
            )
            raw = str(resp or "")
            m = re.search(r"\[.*\]", raw, re.S)
            if not m:
                return []
            try:
                arr = json.loads(m.group(0))
                if isinstance(arr, list):
                    valid_cases = []
                    for x in arr:
                        if not isinstance(x, dict):
                            continue
                        ac = str(x.get("assert_code") or "").strip()
                        if ac:
                            ok_a, _ = self.org16.audit_ast_safety(ac)
                            if ok_a:
                                valid_cases.append({"assert_code": ac})
                        elif "input_expr" in x and "expected_expr" in x:
                            valid_cases.append(x)
                    return valid_cases[:3]
            except Exception:
                pass
            return []

        propose = proposer_fn if callable(proposer_fn) else _default_llm_propose
        falsify = falsifier_fn if callable(falsifier_fn) else _default_llm_falsify

        # If caller supplied neither test_cases nor verifier_code, ask Qwen4 to draft a fast verifier once
        if not active_tests and not verifier_code.strip() and callable(qwen4_complete):
            if is_opt:
                v_sys = (
                    f"Write a concise deterministic Python verification & continuous-scoring harness calling `{entry_point}(...)` "
                    "on 2 to 4 concrete sizes from the user's problem (bounded so total execution stays under 8 seconds). "
                    f"CRITICAL ANTI-BUG RULES:\n"
                    f"1. NEVER define `def {entry_point}(...)` inside this harness (the candidate provides `{entry_point}`!).\n"
                    "2. Check minimax/quantifier direction carefully (e.g. for Minimum Overlap, objective is `max` overlap over all shifts k in [-2n..2n], NEVER `min` over k; for Ramsey K_5-free, verify ZERO monochromatic 5-cliques of 1s AND 0s).\n"
                    "3. Assert every hard structural invariant (size, bounds, distinctness, symmetry, zero diagonal, etc.).\n"
                    "4. Print one clear `METRIC:` line per tested size with the exact measured value.\n"
                    "5. Compute a continuous score `s` in `[0.0, 1.0]` where `0.0` = naive baseline, `0.60+` = genuinely beats baseline, "
                    "and `1.0` = achieves target frontier, and print `f'ALPHA_FITNESS={s:.4f}'`.\n"
                    "Pure math/numpy/python only, <= 55 lines, zero dunder attributes, zero os/sys/open, inside ```python ... ```."
                )
            else:
                v_sys = (
                    f"Write a concise deterministic Python verification block calling `{entry_point}(...)` on 3-5 exact test assertions "
                    f"for the user's problem (NEVER define `def {entry_point}` in this block; use standard Python types) and printing `ALPHA_FITNESS=1.0` if all pass. "
                    "Pure math/python only, <= 45 lines, zero dunder attributes, zero os/sys/open, inside ```python ... ```."
                )
            v_resp = qwen4_complete(
                [
                    {"role": "system", "content": v_sys},
                    {"role": "user", "content": f"Problem: {problem}\nEntry point: {entry_point}"},
                ],
                max_tokens=800,
                temperature=0.1,
            )
            verifier_code = _try_ast_repair(str(v_resp or ""), is_verifier=True)
            verifier_code, _ = strip_shadowed_entrypoint(verifier_code, entry_point)

            # Anti-Reward-Hacking Semantic Critic on auto-drafted optimization verifiers!
            if is_opt and verifier_code.strip():
                crit_resp = qwen4_complete(
                    [
                        {
                            "role": "system",
                            "content": (
                                f"You are an adversarial formal-methods verifier auditor. Inspect this verification harness for `{entry_point}` "
                                "and FIX any reward-hacking or mathematical bug:\n"
                                f"- Must NOT define `def {entry_point}` anywhere.\n"
                                "- Check minimax direction (`max` vs `min` over shifts/pairs/cliques! E.g. Erdos overlap is MAX over all shifts k in [-2n, 2n] of |{a in A : a+k in B}|, NEVER min over k!).\n"
                                "- Check that a trivial/naive input would score ~0.0 (NOT 1.0!).\n"
                                "- Check that every printed `METRIC:` and `ALPHA_FITNESS=` reflects the exact mathematical definition.\n"
                                "Output ONLY the audited/fixed complete Python harness inside one ```python ... ``` block (<= 60 lines, no dunder attrs, no os/sys/open)."
                            ),
                        },
                        {
                            "role": "user",
                            "content": f"Problem: {problem}\nDrafted harness:\n```python\n{verifier_code[:2200]}\n```",
                        },
                    ],
                    max_tokens=850,
                    temperature=0.05,
                )
                audited = _try_ast_repair(str(crit_resp or ""), is_verifier=True)
                audited, _ = strip_shadowed_entrypoint(audited, entry_point)
                if audited and ("ALPHA_FITNESS" in audited):
                    verifier_code = audited

        strategies = (
            ("seeded_local_search_annealing", "algebraic_periodic_circulant", "hybrid_constructive_swap", "vectorized_numpy_refine", "pareto_frontier_push")
            if is_opt
            else ("direct_exact", "symbolic_or_smt_verified", "constructive_optimized", "edge_case_hardened", "pareto_speed_opt")
        )
        archive: list[dict[str, Any]] = []
        best: dict[str, Any] | None = None
        best_verified_ever: dict[str, Any] | None = None
        gen0_best_fit = 0.0
        falsifier_catches = 0
        falsifier_survived = False
        falsifier_notes: list[str] = []

        for g in range(n_gen):
            if cancel_event is not None and callable(getattr(cancel_event, "is_set", None)) and cancel_event.is_set():
                break
            feedback = ""
            ref_parent = best if (best is not None and best["fitness"] > 0.0) else best_verified_ever
            if ref_parent is not None:
                stdout_snip = str(ref_parent.get("stdout") or "").strip()[:360]
                feedback = (
                    f"Best so far (gen={ref_parent['gen']}, ok={ref_parent['ok']}, pass={ref_parent['passed_tests']}/{ref_parent['total_tests']}, "
                    f"fitness={ref_parent['fitness']}, runtime={ref_parent['runtime_ms']}ms):\n"
                    + (f"Measured stdout/metrics:\n{stdout_snip}\n" if stdout_snip else "")
                    + f"Error/Counterexample: {ref_parent.get('error') or 'none (push objective higher / optimize speed & edge cases)'}\n"
                    + f"Code:\n```python\n{ref_parent['code'][:1600]}\n```"
                )
            elif archive:
                last_err = "; ".join(f"cand#{i}: {c.get('error', '')[:110]}" for i, c in enumerate(archive[-2:]) if c.get("error"))
                if last_err:
                    speed_warn = (
                        " CRITICAL: PREVIOUS CANDIDATE TIMED OUT! Cut loop iterations by 10x and replace Python sets/loops "
                        "with vectorized NumPy (e.g. np.correlate / int bitmasks / O(n) incremental delta updates) so runtime < 2 seconds!"
                        if "timeout" in last_err.lower() or "timed out" in last_err.lower()
                        else ""
                    )
                    feedback = f"Previous candidates failed with: {last_err}{speed_warn}\nFix all errors completely and emit fast concise valid code."

            gen_cands: list[dict[str, Any]] = []
            for ci in range(pop_k):
                if cancel_event is not None and callable(getattr(cancel_event, "is_set", None)) and cancel_event.is_set():
                    break
                strat = strategies[(g * pop_k + ci) % len(strategies)] if g == 0 else ("mutation_repair" if (best and not best["ok"]) else "frontier_gradient_climb")
                raw_code = propose(problem, g, ci, strat, feedback)
                if not str(raw_code or "").strip():
                    continue
                ev = self.evaluate_candidate(
                    candidate_code=raw_code,
                    verifier_code=verifier_code,
                    test_cases=active_tests,
                    entry_point=entry_point,
                )
                ev["gen"] = g
                ev["cand_idx"] = ci
                ev["strategy"] = strat
                archive.append(ev)
                gen_cands.append(ev)
                self.total_candidates_evaluated += 1
                # Monotonic elitism: never let a lower-fitness or broken candidate replace a stronger leader!
                if best is None or ev["fitness"] > best["fitness"] or (ev["ok"] and not best["ok"]):
                    best = ev
                if ev["ok"] and (best_verified_ever is None or ev["fitness"] > best_verified_ever["fitness"]):
                    best_verified_ever = ev

            if g == 0 and best is not None:
                gen0_best_fit = float(best["fitness"])

            if callable(progress_cb):
                try:
                    progress_cb({
                        "gen": g,
                        "total_gens": n_gen,
                        "candidates_evaluated": len(archive),
                        "best_fitness": float(best["fitness"]) if best is not None else 0.0,
                        "best_ok": bool(best["ok"]) if best is not None else False,
                        "best_stdout": str(best.get("stdout") or "") if best is not None else "",
                        "template_id": matched_template_id or "custom",
                    })
                except Exception:
                    pass

            # Adversarial Self-Falsifier whenever leader reaches verified ok
            if run_falsifier and best is not None and best["ok"]:
                adv_cases = falsify(problem, best["code"], entry_point) or []
                if adv_cases:
                    adv_eval = self.evaluate_candidate(
                        candidate_code=best["code"],
                        test_cases=adv_cases,
                        entry_point=entry_point,
                    )
                    if adv_eval["ok"]:
                        falsifier_survived = True
                        falsifier_notes.append(f"Gen {g}: survived {len(adv_cases)} adversarial check(s).")
                        active_tests.extend(adv_cases)
                        # On exact unit-test tasks stop early; on continuous optimization keep climbing unless near 1.0!
                        if (not is_opt) or float(best.get("extra_score") or 0.0) >= 0.96:
                            break
                    else:
                        falsifier_catches += 1
                        self.total_falsifier_catches += 1
                        falsifier_survived = False
                        falsifier_notes.append(f"Gen {g}: falsifier broke leader -> {adv_eval.get('error', 'counterexample')[:120]}")
                        active_tests.extend(adv_cases)
                        re_ev = self.evaluate_candidate(
                            candidate_code=best["code"],
                            verifier_code=verifier_code,
                            test_cases=active_tests,
                            entry_point=entry_point,
                        )
                        re_ev["gen"] = best["gen"]
                        re_ev["cand_idx"] = best["cand_idx"]
                        re_ev["strategy"] = best["strategy"]
                        best = re_ev
                        if best_verified_ever is not None and best_verified_ever.get("code_sha16") == re_ev.get("code_sha16") and not re_ev["ok"]:
                            best_verified_ever = None
                else:
                    falsifier_survived = True
                    if (not is_opt) or float(best.get("extra_score") or 0.0) >= 0.96:
                        break

        # Final monotonic elite guard: if a verified candidate exists that survived active_tests, prefer it over a broken final mutant
        if best_verified_ever is not None and (best is None or not best["ok"]):
            chk_elite = self.evaluate_candidate(
                candidate_code=best_verified_ever["code"],
                verifier_code=verifier_code,
                test_cases=active_tests,
                entry_point=entry_point,
            )
            if chk_elite["ok"]:
                chk_elite["gen"] = best_verified_ever["gen"]
                chk_elite["cand_idx"] = best_verified_ever["cand_idx"]
                chk_elite["strategy"] = best_verified_ever["strategy"]
                best = chk_elite

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        self.total_runs += 1
        final_ok = bool(best is not None and best["ok"])
        final_fit = float(best["fitness"]) if best is not None else 0.0
        evo_gain = round(final_fit - gen0_best_fit, 4)
        if final_ok:
            self.verified_discoveries += 1
        if evo_gain > 0.005 or (falsifier_catches > 0 and final_ok):
            self.pareto_improvements += 1

        # Build ready-to-compile Organ 56 Procedural Skill Cartridge candidate
        skill_candidate = None
        if final_ok and best is not None:
            test_lines = []
            for tc in active_tests[:8]:
                if tc.get("assert_code"):
                    test_lines.append(str(tc["assert_code"]).strip())
                elif "input_expr" in tc and "expected_expr" in tc:
                    test_lines.append(f"assert {entry_point}({tc['input_expr']}) == {tc['expected_expr']}")
            if verifier_code.strip():
                test_lines.append(verifier_code.strip())
            self_test_code = best["code"] + "\n\n" + "\n".join(test_lines) + "\nprint('SKILL_SELF_TEST_OK')\n"
            skill_candidate = {
                "title": str(problem or "Verified AlphaEvolve Algorithm")[:88],
                "domain": str(domain or "MATH").upper(),
                "entry_point": entry_point,
                "code": best["code"],
                "self_test_code": self_test_code,
                "fitness": best["fitness"],
                "runtime_ms": best["runtime_ms"],
                "falsifier_survived": falsifier_survived,
                "code_sha16": best["code_sha16"],
            }

        summary_row = {
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
            "problem": str(problem or "")[:100],
            "domain": str(domain or "MATH").upper(),
            "verified": final_ok,
            "generations_used": (max((c["gen"] for c in archive), default=0) + 1) if archive else 0,
            "candidates_evaluated": len(archive),
            "gen0_best_fitness": round(gen0_best_fit, 4),
            "final_best_fitness": round(final_fit, 4),
            "evolutionary_gain": evo_gain,
            "falsifier_catches": falsifier_catches,
            "falsifier_survived": falsifier_survived,
            "best_runtime_ms": best["runtime_ms"] if best else 0.0,
            "best_sha16": best["code_sha16"] if best else "",
            "elapsed_ms": elapsed_ms,
        }
        self.history.append(summary_row)
        self._save()

        return {
            "ok": True,
            "organ": "Organ72_AlphaEvolve",
            "verified": final_ok,
            "problem": str(problem or "")[:240],
            "domain": str(domain or "MATH").upper(),
            "generations_used": summary_row["generations_used"],
            "candidates_evaluated": len(archive),
            "gen0_best_fitness": summary_row["gen0_best_fitness"],
            "final_best_fitness": summary_row["final_best_fitness"],
            "evolutionary_gain": evo_gain,
            "falsifier_catches": falsifier_catches,
            "falsifier_survived": falsifier_survived,
            "falsifier_notes": falsifier_notes,
            "best_candidate": best,
            "lineage": [
                {
                    "gen": c["gen"],
                    "cand_idx": c["cand_idx"],
                    "strategy": c["strategy"],
                    "passed": f"{c['passed_tests']}/{c['total_tests']}",
                    "fitness": c["fitness"],
                    "runtime_ms": c["runtime_ms"],
                    "ok": c["ok"],
                    "error": c["error"][:120],
                }
                for c in archive
            ],
            "skill_candidate": skill_candidate,
            "elapsed_ms": elapsed_ms,
            "gpu_vram_mb_python": 0.0,
        }

    def verify_with_formal_kernel(
        self,
        *,
        variables: list[str],
        assumptions: list[str],
        goal: str,
        domain: str = "real",
        title: str = "",
    ) -> dict[str, Any]:
        """
        v70.0 ThetaEvolve -> Organ 102 Formal Proof Bridge:
        Runs machine-checked Z3 SMT verification over an evolved mathematical/algorithmic
        invariant and seals a formal proof certificate (0.0 MB GPU VRAM).
        """
        from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
        o102 = Organ102FormalProofKernel()
        cert = o102.prove_inequality(
            variables=variables,
            assumptions=assumptions,
            goal=goal,
            domain=domain,
            title=title or "Organ72_ThetaEvolve_Formal_Invariant",
        )
        if cert.get("proven"):
            self.verified_discoveries += 1
            self.history.append({
                "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                "problem": str(cert.get("title", ""))[:100],
                "domain": "FORMAL_PROOF",
                "verified": True,
                "generations_used": 1,
                "candidates_evaluated": 1,
                "gen0_best_fitness": 1.0,
                "final_best_fitness": 1.0,
                "evolutionary_gain": 0.0,
                "falsifier_catches": 0,
                "falsifier_survived": True,
                "best_runtime_ms": cert.get("elapsed_ms", 0.0),
                "best_sha16": str(cert.get("formal_proof_sha256", ""))[:16],
                "elapsed_ms": cert.get("elapsed_ms", 0.0),
            })
            self._save()
        return cert

    def snapshot(self) -> dict[str, Any]:
        return {
            "organ": "Organ72_AlphaEvolve",
            "gpu_vram_mb_python": 0.0,
            "total_runs": self.total_runs,
            "verified_discoveries": self.verified_discoveries,
            "total_candidates_evaluated": self.total_candidates_evaluated,
            "total_falsifier_catches": self.total_falsifier_catches,
            "pareto_improvements": self.pareto_improvements,
            "recent_runs": self.history[-6:],
        }
