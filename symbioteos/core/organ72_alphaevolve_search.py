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
      - Exactness dominates (0.85 weight) so fast wrong code NEVER beats slower right code!
      - Speed bonus (0.10) rewards O(n log n) / O(n) improvements once tests pass.
      - Simplicity bonus (0.05) favors crisp, maintainable code.
    """
    pr = max(0.0, min(1.0, float(pass_rate)))
    if not ok and pr <= 0.0:
        return 0.0
    if extra_score is not None:
        base = 0.65 * pr + 0.20 * max(0.0, min(1.0, float(extra_score)))
    else:
        base = 0.85 * pr
    speed_bonus = 0.10 * (1.0 / (1.0 + max(0.0, float(runtime_ms)) / 250.0)) if pr >= 0.999 else 0.0
    simp_bonus = 0.05 * (1.0 / (1.0 + max(0.0, float(code_len) - 200.0) / 1500.0)) if pr >= 0.999 else 0.0
    return round(max(0.0, min(1.0, base + speed_bonus + simp_bonus)), 4)


class Organ72AlphaEvolveSearch:
    """
    Organ 72: Verifier-Guided Evolutionary Search & Adversarial Self-Falsifier.
    Operates strictly on CPU over Organ 16 v2's sandboxed execution engine (0.0 MB Python VRAM).
    """

    def __init__(
        self,
        *,
        org16: SandboxedPythonExecCoprocessor | None = None,
        state_path: Path | None = None,
        timeout_sec: float = 6.0,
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
            if res.get("ok") and (extra_score is None or extra_score > 0.0):
                passed = 1 if (extra_score is None or extra_score >= 0.999) else 0
            else:
                passed = 0

        pass_rate = (passed / float(total)) if total > 0 else (1.0 if res.get("ok") else 0.0)
        if m_fit and not m_cases:
            pass_rate = float(extra_score or 0.0)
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
        return {
            "ok": bool(res.get("ok") and pass_rate >= 0.999),
            "exec_ok": bool(res.get("ok")),
            "passed_tests": passed,
            "total_tests": total,
            "pass_rate": round(pass_rate, 4),
            "extra_score": extra_score,
            "fitness": fit,
            "runtime_ms": ms,
            "code_len": len(code),
            "stdout": stdout[:600],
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
        n_gen = max(1, min(6, int(generations)))
        pop_k = max(1, min(5, int(population_size)))
        active_tests: list[dict[str, Any]] = [dict(tc) for tc in (test_cases or [])]

        def _default_llm_propose(prob: str, gen: int, idx: int, strat: str, feedback: str) -> str:
            if not callable(qwen4_complete):
                return ""
            sys_p = (
                "You are Organ 72 (AlphaEvolve) inside SymbioteOS v48.0. "
                f"Write a self-contained, fast, bug-free Python function `{entry_point}` solving the problem. "
                "You may import math, fractions, itertools, collections, heapq, functools, numpy, sympy, mpmath, scipy, networkx, or z3. "
                "NEVER import os, sys, open, subprocess, or ctypes. "
                "Output ONLY clean Python code inside one ```python ... ``` block, zero prose, zero em-dashes."
            )
            contract_hint = (
                f"Verification harness contract (your `{entry_point}` MUST match these exact argument & return types):\n```python\n{verifier_code[:900]}\n```\n"
                if verifier_code.strip()
                else ""
            )
            user_p = (
                f"Problem: {prob}\n"
                f"Generation: {gen}, Strategy: {strat}\n"
                + contract_hint
                + (f"Previous feedback / tracebacks to fix or outperform:\n{feedback}\n" if feedback else "")
                + f"Define `{entry_point}` cleanly and handle all edge cases."
            )
            temp = 0.25 if gen == 0 and idx == 0 else (0.55 if gen == 0 else 0.35)
            resp = qwen4_complete(
                [{"role": "system", "content": sys_p}, {"role": "user", "content": user_p}],
                max_tokens=900,
                temperature=temp,
            )
            return str(resp or "")

        def _default_llm_falsify(prob: str, code_str: str, ep: str) -> list[dict[str, Any]]:
            if not callable(qwen4_complete):
                return []
            sys_p = (
                "You are an adversarial formal-methods falsifier. Given a problem and a candidate Python function, "
                "output ONLY a JSON array of 1 to 3 tricky edge-case test objects of the form "
                '[{"assert_code": "assert solve(...) == ..."}] that are mathematically guaranteed true from the specification '
                "and designed to catch subtle boundary bugs (empty, zero, negative, ties, duplicates, large inputs). "
                "No markdown prose outside the JSON array."
            )
            ver_hint = (
                f"\nVerification harness contract (use identical argument & return types):\n```python\n{verifier_code[:700]}\n```"
                if verifier_code.strip()
                else ""
            )
            resp = qwen4_complete(
                [
                    {"role": "system", "content": sys_p},
                    {"role": "user", "content": f"Problem: {prob}\nEntry point: {ep}{ver_hint}\nCandidate code:\n```python\n{code_str[:1600]}\n```"},
                ],
                max_tokens=360,
                temperature=0.25,
            )
            raw = str(resp or "")
            m = re.search(r"\[.*\]", raw, re.S)
            if not m:
                return []
            try:
                arr = json.loads(m.group(0))
                if isinstance(arr, list):
                    return [x for x in arr if isinstance(x, dict) and (x.get("assert_code") or ("input_expr" in x and "expected_expr" in x))][:3]
            except Exception:
                pass
            return []

        propose = proposer_fn if callable(proposer_fn) else _default_llm_propose
        falsify = falsifier_fn if callable(falsifier_fn) else _default_llm_falsify

        # If caller supplied neither test_cases nor verifier_code, ask Qwen4 to draft a fast property verifier once
        if not active_tests and not verifier_code.strip() and callable(qwen4_complete):
            v_resp = qwen4_complete(
                [
                    {
                        "role": "system",
                        "content": (
                            f"Write a concise deterministic Python verification block calling `{entry_point}(...)` on 3-5 exact test assertions "
                            "for the user's problem (using clear standard Python types like lists/tuples/ints/None) and printing `ALPHA_FITNESS=1.0` if all pass. "
                            "Pure math/python only, zero dunder attributes, zero os/sys/open, inside ```python ... ```."
                        ),
                    },
                    {"role": "user", "content": f"Problem: {problem}\nEntry point: {entry_point}"},
                ],
                max_tokens=450,
                temperature=0.15,
            )
            verifier_code = extract_python_code(str(v_resp or ""))

        strategies = ("direct_exact", "symbolic_or_smt_verified", "constructive_optimized", "edge_case_hardened", "pareto_speed_opt")
        archive: list[dict[str, Any]] = []
        best: dict[str, Any] | None = None
        gen0_best_fit = 0.0
        falsifier_catches = 0
        falsifier_survived = False
        falsifier_notes: list[str] = []

        for g in range(n_gen):
            feedback = ""
            if best is not None:
                feedback = (
                    f"Best so far (gen={best['gen']}, pass={best['passed_tests']}/{best['total_tests']}, "
                    f"fitness={best['fitness']}, runtime={best['runtime_ms']}ms):\n"
                    f"Error/Counterexample: {best.get('error') or 'none (optimize speed/edge cases)'}\n"
                    f"Code:\n```python\n{best['code'][:1200]}\n```"
                )
            gen_cands: list[dict[str, Any]] = []
            for ci in range(pop_k):
                strat = strategies[(g * pop_k + ci) % len(strategies)] if g == 0 else ("mutation_repair" if (best and not best["ok"]) else "pareto_refine")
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
                if best is None or ev["fitness"] > best["fitness"]:
                    best = ev

            if g == 0 and best is not None:
                gen0_best_fit = float(best["fitness"])

            # Adversarial Self-Falsifier whenever leader reaches 100% pass on current test bank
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
                        falsifier_notes.append(f"Gen {g}: survived {len(adv_cases)} adversarial edge case(s).")
                        # Merge verified adversarial checks into permanent test bank & stop early if fast!
                        active_tests.extend(adv_cases)
                        break
                    else:
                        falsifier_catches += 1
                        self.total_falsifier_catches += 1
                        falsifier_survived = False
                        falsifier_notes.append(f"Gen {g}: falsifier broke leader -> {adv_eval.get('error', 'counterexample')[:120]}")
                        # Add breaking counterexamples to active_tests and re-score leader honestly!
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
                else:
                    falsifier_survived = True
                    break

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
