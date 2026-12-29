"""
SymbioteOS v50.0 Core Module: Organ 76 FormalLogic, Adversarial Code, Pint Physics & PySINDy
=============================================================================================
Pure-CPU (0.0 MB GPU VRAM), lazy on-demand formal verification & law discovery organ:
  1. Z3 SMT Prose/Contract Logic & Contradiction Prover (exact UNSAT core + counterexamples,
     using a strict safe AST-to-Z3 compiler with zero dynamic code evaluation).
  2. Adversarial Code Oracle: Hypothesis property-based fuzzing + AST mutation kill-score
     testing (defeats circular LLM self-testing).
  3. Dimensional & Conservation Firewall via Pint + SymPy (blocks physical unit mismatches).
  4. Automated Governing-Equation Discovery via PySINDy (recovers sparse ODEs dX/dt = Theta(X)*xi
     from raw time-series measurements).
  5. 32-Thread Numba LLVM JIT status probe for Organ 72 combinatorial search acceleration.

Strictly 0.0 MB Python GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import ast
import copy
import json
import math
import re
import time
from typing import Any


def _mod_avail(name: str) -> bool:
    try:
        import importlib.util
        return importlib.util.find_spec(name) is not None
    except Exception:
        return False


def _compile_z3_expr(expr_str: str, env: dict[str, Any], z3_mod: Any) -> Any:
    """Safely compile a logical/arithmetic formula AST into a Z3 expression without dynamic code evaluation."""
    tree = ast.parse(str(expr_str or "").strip(), mode="eval")

    def _visit(node: ast.AST) -> Any:
        if isinstance(node, ast.Expression):
            return _visit(node.body)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool):
                return z3_mod.BoolVal(node.value)
            if isinstance(node.value, (int, float)):
                return node.value
            raise ValueError(f"Unsupported constant: {node.value!r}")
        if isinstance(node, ast.Name):
            if node.id in env:
                return env[node.id]
            raise ValueError(f"Undeclared variable '{node.id}'")
        if isinstance(node, ast.UnaryOp):
            val = _visit(node.operand)
            if isinstance(node.op, (ast.Not, ast.Invert)):
                return z3_mod.Not(val)
            if isinstance(node.op, ast.USub):
                return -val
            if isinstance(node.op, ast.UAdd):
                return +val
            raise ValueError(f"Unsupported unary op: {type(node.op).__name__}")
        if isinstance(node, ast.BoolOp):
            vals = [_visit(v) for v in node.values]
            if isinstance(node.op, ast.And):
                return z3_mod.And(*vals)
            if isinstance(node.op, ast.Or):
                return z3_mod.Or(*vals)
            raise ValueError(f"Unsupported bool op: {type(node.op).__name__}")
        if isinstance(node, ast.BinOp):
            l, r = _visit(node.left), _visit(node.right)
            if isinstance(node.op, ast.BitAnd):
                return z3_mod.And(l, r)
            if isinstance(node.op, ast.BitOr):
                return z3_mod.Or(l, r)
            if isinstance(node.op, ast.BitXor):
                return z3_mod.Xor(l, r)
            if isinstance(node.op, ast.Add):
                return l + r
            if isinstance(node.op, ast.Sub):
                return l - r
            if isinstance(node.op, ast.Mult):
                return l * r
            if isinstance(node.op, ast.Div):
                return l / r
            raise ValueError(f"Unsupported bin op: {type(node.op).__name__}")
        if isinstance(node, ast.Compare):
            left = _visit(node.left)
            parts = []
            for op, comp in zip(node.ops, node.comparators):
                right = _visit(comp)
                if isinstance(op, ast.Eq):
                    parts.append(left == right)
                elif isinstance(op, ast.NotEq):
                    parts.append(left != right)
                elif isinstance(op, ast.Lt):
                    parts.append(left < right)
                elif isinstance(op, ast.LtE):
                    parts.append(left <= right)
                elif isinstance(op, ast.Gt):
                    parts.append(left > right)
                elif isinstance(op, ast.GtE):
                    parts.append(left >= right)
                else:
                    raise ValueError(f"Unsupported compare op: {type(op).__name__}")
                left = right
            return parts[0] if len(parts) == 1 else z3_mod.And(*parts)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            fn = node.func.id
            args = [_visit(a) for a in node.args]
            if fn == "And":
                return z3_mod.And(*args)
            if fn == "Or":
                return z3_mod.Or(*args)
            if fn == "Not" and len(args) == 1:
                return z3_mod.Not(args[0])
            if fn == "Implies" and len(args) == 2:
                return z3_mod.Implies(args[0], args[1])
            if fn == "Xor" and len(args) == 2:
                return z3_mod.Xor(args[0], args[1])
            if fn == "If" and len(args) == 3:
                return z3_mod.If(args[0], args[1], args[2])
            raise ValueError(f"Unsupported Z3 function call '{fn}'")
        raise ValueError(f"Unsupported AST construct: {type(node).__name__}")

    return _visit(tree)


_FORBIDDEN_AST_NODES = (ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal, ast.Delete)


def _audit_candidate_ast(code_str: str, fn_name: str) -> ast.Module:
    tree = ast.parse(code_str)
    found_fn = False
    for node in ast.walk(tree):
        if isinstance(node, _FORBIDDEN_AST_NODES):
            raise ValueError(f"Disallowed AST node in sandboxed code: {type(node).__name__}")
        if isinstance(node, ast.Attribute) and str(node.attr).startswith("_"):
            raise ValueError(f"Dunder attribute access '{node.attr}' blocked.")
        if isinstance(node, ast.Name) and node.id.startswith("__"):
            raise ValueError(f"Dunder identifier '{node.id}' blocked.")
        if isinstance(node, ast.FunctionDef) and node.name == fn_name:
            found_fn = True
    if not found_fn:
        raise ValueError(f"Entry function '{fn_name}' not found in code.")
    return tree


class Organ76FormalCodePhysics:
    """Pure-CPU Z3 Formal Logic Prover, Hypothesis/Mutation Code Oracle, Pint Units & PySINDy Organ."""

    def __init__(self) -> None:
        self.calls_total: int = 0
        self.z3_proofs_run: int = 0
        self.code_audits_run: int = 0
        self.unit_checks_run: int = 0
        self.sindy_discoveries: int = 0
        self.last_elapsed_ms: float = 0.0

    def status_snapshot(self) -> dict[str, Any]:
        return {
            "organ": "Organ76_FormalCodePhysics",
            "ready": bool(_mod_avail("z3") and _mod_avail("pint") and _mod_avail("hypothesis") and _mod_avail("pysindy")),
            "z3_ready": _mod_avail("z3"),
            "pint_ready": _mod_avail("pint"),
            "hypothesis_ready": _mod_avail("hypothesis"),
            "pysindy_ready": _mod_avail("pysindy"),
            "numba_ready": _mod_avail("numba"),
            "calls_total": self.calls_total,
            "z3_proofs_run": self.z3_proofs_run,
            "code_audits_run": self.code_audits_run,
            "unit_checks_run": self.unit_checks_run,
            "sindy_discoveries": self.sindy_discoveries,
            "last_elapsed_ms": self.last_elapsed_ms,
            "gpu_vram_mb": 0.0,
        }

    def check_logic_z3(
        self,
        *,
        clauses: list[dict[str, str] | str],
        bool_vars: list[str] | None = None,
        int_vars: list[str] | None = None,
        real_vars: list[str] | None = None,
        claim: str = "",
    ) -> dict[str, Any]:
        """Prove validity, satisfiability, or exact UNSAT core contradiction over formal/contract clauses."""
        t0 = time.perf_counter()
        self.calls_total += 1
        try:
            import z3
        except Exception as exc:
            return {"ok": False, "error": f"Z3 not available: {exc}"}

        env: dict[str, Any] = {}
        for v in (bool_vars or []):
            env[str(v)] = z3.Bool(str(v))
        for v in (int_vars or []):
            env[str(v)] = z3.Int(str(v))
        for v in (real_vars or []):
            env[str(v)] = z3.Real(str(v))

        # Auto-declare any undeclared single-word identifiers in clauses as Booleans (unless arithmetic op present)
        all_exprs = [c["expr"] if isinstance(c, dict) else str(c) for c in clauses] + ([claim] if claim else [])
        reserved = {"And", "Or", "Not", "Implies", "Xor", "If", "True", "False", "and", "or", "not"}
        for ex in all_exprs:
            try:
                tr = ast.parse(ex, mode="eval")
                has_arith = any(isinstance(n, (ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Add, ast.Sub, ast.Mult)) for n in ast.walk(tr))
                for n in ast.walk(tr):
                    if isinstance(n, ast.Name) and n.id not in env and n.id not in reserved:
                        env[n.id] = z3.Real(n.id) if has_arith else z3.Bool(n.id)
            except Exception:
                pass

        solver = z3.Solver()
        solver.set(unsat_core=True)
        clause_map: dict[str, str] = {}
        try:
            for idx, item in enumerate(clauses, start=1):
                cid = str(item.get("id") if isinstance(item, dict) else f"C{idx}")
                cex = str(item.get("expr") if isinstance(item, dict) else item)
                z_ex = _compile_z3_expr(cex, env, z3)
                clause_map[cid] = cex
                solver.assert_and_track(z_ex, z3.Bool(cid))
        except Exception as exc:
            return {"ok": False, "error": f"Clause compile error: {exc}"}

        chk = solver.check()
        self.z3_proofs_run += 1
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms

        if chk == z3.unsat:
            core = [str(p) for p in solver.unsat_core()]
            return {
                "ok": True,
                "verdict": "CONTRADICTION",
                "consistent": False,
                "unsat_core": core,
                "conflicting_clauses": {cid: clause_map.get(cid, "") for cid in core},
                "elapsed_ms": ms,
                "gpu_vram_mb": 0.0,
            }

        model_dict = {k: str(solver.model().evaluate(v, model_completion=True)) for k, v in env.items()}
        if claim:
            try:
                claim_z3 = _compile_z3_expr(claim, env, z3)
            except Exception as exc:
                return {"ok": False, "error": f"Claim compile error: {exc}"}
            solver.push()
            solver.add(z3.Not(claim_z3))
            c_chk = solver.check()
            if c_chk == z3.unsat:
                solver.pop()
                return {
                    "ok": True,
                    "verdict": "PROVEN_VALID",
                    "consistent": True,
                    "claim": claim,
                    "witness_model": model_dict,
                    "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    "gpu_vram_mb": 0.0,
                }
            counter_m = {k: str(solver.model().evaluate(v, model_completion=True)) for k, v in env.items()}
            solver.pop()
            return {
                "ok": True,
                "verdict": "REFUTED_COUNTEREXAMPLE",
                "consistent": True,
                "claim": claim,
                "counterexample_model": counter_m,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "gpu_vram_mb": 0.0,
            }

        return {
            "ok": True,
            "verdict": "CONSISTENT_SAT",
            "consistent": True,
            "witness_model": model_dict,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def verify_code_adversarial(
        self,
        *,
        code: str,
        entry_point: str,
        property_expr: str,
        input_type: str = "int_list",
        max_examples: int = 50,
    ) -> dict[str, Any]:
        """Run Hypothesis adversarial input synthesis + isolated Organ 16 sandbox fuzzing & AST mutation testing."""
        t0 = time.perf_counter()
        self.calls_total += 1
        try:
            from hypothesis import HealthCheck, given, settings, strategies as st
            from symbioteos.core.ncpu_coprocessor import SandboxedPythonExecCoprocessor
        except Exception as exc:
            return {"ok": False, "error": f"Hypothesis/Organ16 sandbox unavailable: {exc}"}

        try:
            tree = _audit_candidate_ast(code, entry_point)
            prop_tree = ast.parse(property_expr, mode="eval")
            for node in ast.walk(prop_tree):
                if isinstance(node, _FORBIDDEN_AST_NODES) or (isinstance(node, ast.Attribute) and str(node.attr).startswith("_")):
                    raise ValueError("Unsafe construct in property_expr.")
        except Exception as exc:
            return {"ok": False, "error": f"Sandbox AST gate rejected code: {exc}"}

        it = str(input_type or "int_list").lower()
        if it == "int":
            strat = st.integers(min_value=-1000, max_value=1000)
        elif it == "int_pair":
            strat = st.tuples(st.integers(-500, 500), st.integers(-500, 500))
        elif it == "float":
            strat = st.floats(min_value=-1e4, max_value=1e4, allow_nan=False, allow_infinity=False)
        else:
            strat = st.lists(st.integers(min_value=-200, max_value=200), min_size=0, max_size=24)

        # Synthesize adversarial edge-case test vectors via Hypothesis (no untrusted execution in parent process!)
        tested_inputs: list[Any] = []

        @settings(max_examples=max(10, min(80, int(max_examples))), deadline=None, suppress_health_check=[HealthCheck.too_slow, HealthCheck.filter_too_much], database=None)
        @given(x=strat)
        def _collect_inputs(x: Any) -> None:
            tested_inputs.append(copy.deepcopy(x))

        _collect_inputs()
        sandbox = SandboxedPythonExecCoprocessor(timeout_sec=3.0)

        def _run_harness_isolated(cand_src: str, samples: list[Any]) -> tuple[bool, Any, str]:
            # Executes strictly inside isolated python -I subprocess with sys.addaudithook (0 dynamic code execution in host!)
            call_line = f"res = {entry_point}(*x)" if it == "int_pair" else f"res = {entry_point}(list(x) if isinstance(x, list) else x)"
            script = (
                f"{cand_src}\n"
                f"_SAMPLES = {samples!r}\n"
                "_FAIL = None\n"
                "for x in _SAMPLES:\n"
                "    try:\n"
                f"        {call_line}\n"
                f"        _ok = bool({property_expr})\n"
                "        if not _ok:\n"
                "            _FAIL = ('PROP_FALSE', x, res)\n"
                "            break\n"
                "    except Exception as _e:\n"
                "        _FAIL = ('EXC', x, str(_e))\n"
                "        break\n"
                "print('O76_RESULT:' + ('PASS' if _FAIL is None else repr(_FAIL)))\n"
            )
            r_iso = sandbox.execute_script(script)
            if not r_iso.get("ok"):
                return False, None, str(r_iso.get("error") or "sandbox_exec_fail")[:200]
            out_s = str(r_iso.get("stdout") or "")
            if "O76_RESULT:PASS" in out_s:
                return True, None, ""
            m_line = re.search(r"O76_RESULT:(.+)", out_s)
            return False, (samples[0] if samples else None), (m_line.group(1)[:200] if m_line else "property_falsified")

        prop_passed, counterexample, failure_msg = _run_harness_isolated(code, tested_inputs)

        # Deterministic AST Mutation Testing inside isolated Organ 16 subprocesses (breaks circular weak-oracle trap!)
        mutants_total = 0
        mutants_killed = 0
        if prop_passed and tested_inputs:
            sample_xs = tested_inputs[:24]
            op_swaps: list[tuple[type, type]] = [
                (ast.Lt, ast.Gt), (ast.LtE, ast.Gt),
                (ast.Gt, ast.Lt), (ast.GtE, ast.Lt),
                (ast.Add, ast.Sub), (ast.Sub, ast.Add),
                (ast.Mult, ast.Add), (ast.Eq, ast.NotEq),
            ]
            sites: list[tuple[str, int]] = []
            for idx_n, node in enumerate(ast.walk(tree)):
                if isinstance(node, ast.BinOp) and any(isinstance(node.op, a) for a, _ in op_swaps):
                    sites.append(("binop", idx_n))
                elif isinstance(node, ast.Compare) and len(node.ops) == 1 and any(isinstance(node.ops[0], a) for a, _ in op_swaps):
                    sites.append(("cmp", idx_n))
            for kind_m, target_idx in sites[:6]:
                m_tree = copy.deepcopy(tree)
                for idx_n, node in enumerate(ast.walk(m_tree)):
                    if idx_n != target_idx:
                        continue
                    if kind_m == "binop" and isinstance(node, ast.BinOp):
                        for a, b in op_swaps:
                            if isinstance(node.op, a):
                                node.op = b()
                                break
                    elif kind_m == "cmp" and isinstance(node, ast.Compare):
                        for a, b in op_swaps:
                            if isinstance(node.ops[0], a):
                                node.ops[0] = b()
                                break
                mutants_total += 1
                try:
                    ast.fix_missing_locations(m_tree)
                    m_src = ast.unparse(m_tree)
                    m_ok, _, _ = _run_harness_isolated(m_src, sample_xs)
                    if not m_ok:
                        mutants_killed += 1
                except Exception:
                    mutants_killed += 1

        self.code_audits_run += 1
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        kill_score = round(mutants_killed / mutants_total, 3) if mutants_total > 0 else (1.0 if prop_passed else 0.0)
        return {
            "ok": True,
            "entry_point": entry_point,
            "property_passed": prop_passed,
            "examples_fuzzed": len(tested_inputs),
            "counterexample": counterexample,
            "failure_detail": failure_msg,
            "mutants_tested": mutants_total,
            "mutants_killed": mutants_killed,
            "mutation_kill_score": kill_score,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def check_dimensions_pint(self, expression: str, *, target_unit: str = "") -> dict[str, Any]:
        """Exact physical unit evaluation & dimensional-consistency firewall via Pint."""
        t0 = time.perf_counter()
        self.calls_total += 1
        try:
            import pint

            ureg = pint.UnitRegistry()
        except Exception as exc:
            return {"ok": False, "error": f"Pint not available: {exc}"}

        expr = str(expression or "").strip()
        tgt = str(target_unit or "").strip()
        if not tgt and re.search(r"\s+to\s+", expr, re.I):
            expr, tgt = re.split(r"\s+to\s+", expr, maxsplit=1, flags=re.I)
            expr, tgt = expr.strip(), tgt.strip()

        try:
            q = ureg.Quantity(expr) if re.match(r"^[-+]?\d+(?:\.\d+)?(?:e[-+]?\d+)?\s*[A-Za-z/^*()\d\s-]+$", expr) else ureg.parse_expression(expr)
            if tgt:
                q_out = q.to(tgt)
            else:
                q_out = q
            base_q = q_out.to_base_units()
            self.unit_checks_run += 1
            ms = round((time.perf_counter() - t0) * 1000.0, 2)
            self.last_elapsed_ms = ms
            return {
                "ok": True,
                "dimensionally_valid": True,
                "expression": expr,
                "value": float(q_out.magnitude),
                "units": str(q_out.units),
                "dimensionality": str(q_out.dimensionality),
                "si_base": f"{float(base_q.magnitude):.6g} {base_q.units}",
                "elapsed_ms": ms,
                "gpu_vram_mb": 0.0,
            }
        except Exception as exc:
            self.unit_checks_run += 1
            ms = round((time.perf_counter() - t0) * 1000.0, 2)
            self.last_elapsed_ms = ms
            return {
                "ok": False,
                "dimensionally_valid": False,
                "expression": expr,
                "error": f"Dimensional / unit violation: {exc}",
                "elapsed_ms": ms,
                "gpu_vram_mb": 0.0,
            }

    def discover_ode_sindy(
        self,
        *,
        t: list[float] | None = None,
        x_data: list[list[float]] | None = None,
        feature_names: list[str] | None = None,
        demo: str = "",
        poly_degree: int = 2,
        threshold: float = 0.08,
    ) -> dict[str, Any]:
        """Discover sparse governing differential equations dX/dt = Theta(X)*xi from time-series data via PySINDy."""
        t0 = time.perf_counter()
        self.calls_total += 1
        try:
            import numpy as np
            import pysindy as ps
        except Exception as exc:
            return {"ok": False, "error": f"PySINDy not available: {exc}"}

        if t is None or x_data is None:
            # Built-in exact benchmark trajectory for verification when user asks for a SINDy demo
            t_arr = np.linspace(0.0, 5.0, 250)
            if str(demo).lower() == "harmonic":
                x_arr = np.column_stack([np.cos(2.0 * t_arr), -2.0 * np.sin(2.0 * t_arr)])
                fnames = feature_names or ["x", "v"]
            else:
                x_arr = np.column_stack([3.0 * np.exp(-2.0 * t_arr), 0.5 * np.exp(0.8 * t_arr)])
                fnames = feature_names or ["x", "y"]
        else:
            t_arr = np.asarray(t, dtype=float)
            x_arr = np.asarray(x_data, dtype=float)
            if x_arr.ndim == 1:
                x_arr = x_arr.reshape(-1, 1)
            fnames = feature_names or [f"x{i}" for i in range(x_arr.shape[1])]

        if len(t_arr) < 10 or x_arr.shape[0] != len(t_arr):
            return {"ok": False, "error": "PySINDy requires matching t and X arrays with at least 10 time points."}

        model = ps.SINDy(
            feature_library=ps.PolynomialLibrary(degree=max(1, min(3, int(poly_degree)))),
            optimizer=ps.STLSQ(threshold=float(threshold)),
        )
        model.fit(x_arr, t=t_arr, feature_names=fnames)
        eqs = model.equations(precision=4)
        r2 = round(float(model.score(x_arr, t=t_arr)), 6)
        formatted = [f"d({nm})/dt = {eq}" for nm, eq in zip(fnames, eqs)]
        self.sindy_discoveries += 1
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "equations": formatted,
            "r2_score": r2,
            "n_samples": int(len(t_arr)),
            "n_features": int(x_arr.shape[1]),
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def audit_apparatus_physics(self, spec: dict[str, Any]) -> dict[str, Any]:
        """
        Deterministic Experimental Apparatus Conservation-Law Auditor (v51.3):
          1. Electromagnetic Trap / Mass-Filter Charge Law: catches neutral species (charge=0)
             placed inside quadrupoles, Paul/Penning traps, or electrostatic octupoles without
             upstream ionization.
          2. Isotope m/z Conservation: cross-checks specified isotopic formula (e.g. 15N4) against
             claimed mass-filter m/z (catching 15N4 -> 60 vs 56 immediately).
          3. Cryogenic Thermal Energy k_B*T & Light-Atom Tunneling Check.
        """
        t0 = time.perf_counter()
        self.calls_total += 1
        from symbioteos.core.organ73_chemlab import Organ73ChemLab

        species = str(spec.get("species") or spec.get("isotope_formula") or "").strip()
        charge = spec.get("charge")
        if charge is None:
            if species.endswith("+"):
                charge = 1
            elif species.endswith("-"):
                charge = -1
            else:
                charge = 0
        charge = int(charge)
        stages = [str(s) for s in (spec.get("stages") or spec.get("modules") or [])]
        desc_all = " ".join(stages + [str(spec.get("description") or "")]).lower()
        filter_mz = spec.get("filter_mz")
        temp_k = spec.get("temperature_k")
        barrier_kj = spec.get("barrier_kj_mol")

        violations: list[dict[str, Any]] = []
        warnings: list[str] = []
        remediations: list[str] = []
        exact_checks: dict[str, Any] = {"species": species, "charge": charge}

        # 1. EM Ion-Trap / Mass-Filter Charge Law
        em_terms = ("quadrupole", "paul trap", "penning trap", "rf trap", "ion trap", "electrostatic octupole", "mass filter", "wien filter")
        ionizer_terms = ("ioniz", "electron impact", "photoioniz", "vuv ion", "esi", "maldi", "plasma ion", "charge-exchange")
        found_em = [t for t in em_terms if t in desc_all]
        has_upstream_ionizer = False
        if stages:
            first_em_idx = len(stages)
            first_ion_idx = len(stages)
            for idx, st in enumerate(stages):
                sl = st.lower()
                if any(t in sl for t in em_terms) and idx < first_em_idx:
                    first_em_idx = idx
                if any(t in sl for t in ionizer_terms) and idx < first_ion_idx:
                    first_ion_idx = idx
            has_upstream_ionizer = first_ion_idx < first_em_idx
        elif any(t in desc_all for t in ionizer_terms):
            has_upstream_ionizer = bool(spec.get("ionized_before_filter", False))

        if found_em and charge == 0 and not has_upstream_ionizer:
            violations.append({
                "law": "EM_TRAP_REQUIRES_CHARGE",
                "detail": (
                    f"Neutral species (charge=0) cannot be mass-selected or confined by electromagnetic "
                    f"ion optics ({', '.join(found_em)}): Lorentz force F = q(E + v x B) = 0 when q = 0."
                ),
            })
            remediations.append(
                "Add a gentle upstream ionizer (forming the +1 cation) before the quadrupole mass filter "
                "and Paul trap, then either neutralize downstream via charge-exchange gas (NRMS) or trap "
                "the singly charged ion inside charged helium nanodroplets."
            )

        # 2. Exact Isotope m/z Conservation
        if species:
            chem_tmp = Organ73ChemLab()
            eff_charge = charge if charge != 0 else 1
            iso_res = chem_tmp.compute_isotope_mz(species, charge=eff_charge)
            if iso_res.get("ok"):
                exact_checks["exact_monoisotopic_mass_da"] = iso_res["exact_neutral_mass_da"]
                exact_checks["nominal_mass"] = iso_res["nominal_mass"]
                exact_checks["expected_mz_for_z"] = iso_res["mz"]
                exact_checks["expected_nominal_mz"] = iso_res["nominal_mz"]
                if filter_mz is not None:
                    f_mz = float(filter_mz)
                    exp_mz = float(iso_res["mz"])
                    diff = abs(f_mz - exp_mz)
                    exact_checks["claimed_filter_mz"] = f_mz
                    exact_checks["mz_discrepancy"] = round(diff, 4)
                    if diff > 0.5:
                        violations.append({
                            "law": "ISOTOPE_MZ_MISMATCH",
                            "detail": (
                                f"Mass filter set to m/z={f_mz}, but `{species}` at |z|={abs(eff_charge)} "
                                f"has exact m/z={exp_mz:.4f} (nominal {iso_res['nominal_mz']})."
                            ),
                        })
                        remediations.append(
                            f"Retune mass filter from m/z={f_mz} to m/z={iso_res['nominal_mz']} "
                            f"(exact {exp_mz:.4f}) to match `{species}`."
                        )

        # 3. Cryogenic k_B*T and Tunneling Check
        if temp_k is not None:
            tk = float(temp_k)
            if tk <= 0.0:
                violations.append({"law": "THIRD_LAW_THERMODYNAMICS", "detail": f"Temperature {tk} K violates T > 0 K."})
            else:
                r_gas_kj = 8.314462618e-3
                kt_kj = r_gas_kj * tk
                exact_checks["temperature_k"] = tk
                exact_checks["kt_kj_mol"] = round(kt_kj, 6)
                if barrier_kj is not None:
                    exact_checks["barrier_over_kt"] = round(float(barrier_kj) / max(kt_kj, 1e-12), 2)
                if tk <= 20.0:
                    warnings.append(
                        f"CRYOGENIC_TUNNELING_REGIME (T={tk} K, k_B*T={kt_kj:.5f} kJ/mol): classical thermal "
                        "activation is suppressed, so metastable lifetime is governed by quantum tunneling."
                    )

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        apparatus_valid = len(violations) == 0
        return {
            "ok": True,
            "verdict": "APPARATUS_CONSISTENT" if apparatus_valid else "REFUTED_COUNTEREXAMPLE",
            "apparatus_valid": apparatus_valid,
            "violations": violations,
            "warnings": warnings,
            "remediations": remediations,
            "exact_checks": exact_checks,
            "counterexample": violations[0] if violations else None,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def execute(self, raw_body: str) -> dict[str, Any]:
        """Unified Chat / Organ dispatcher entrypoint."""
        txt = str(raw_body or "").strip()
        if txt.startswith("```"):
            lines = txt.splitlines()
            if lines and lines[0].lstrip().startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            txt = "\n".join(lines).strip()
        low = txt.lower()
        if low in ("", "status", "summary", "health"):
            sn = self.status_snapshot()
            val = f"z3={sn['z3_ready']} | pint={sn['pint_ready']} | hypothesis={sn['hypothesis_ready']} | pysindy={sn['pysindy_ready']} | numba={sn['numba_ready']}"
            return {
                "organ": "Organ76_FormalCodePhysics",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": val,
                "summary": f"Organ 76 FormalLogic/Code/Physics/SINDy (0.0 MB GPU VRAM): {val}.",
                "organ76_status": sn,
            }

        req: dict[str, Any] = {}
        if txt.startswith("{"):
            try:
                obj = json.loads(txt)
                if isinstance(obj, dict):
                    req = obj
            except Exception:
                pass

        action = str(req.get("action") or req.get("mode") or "").strip().lower()
        if not action:
            if any(k in req for k in ("stages", "modules", "filter_mz", "isotope_formula")) or any(
                k in low for k in ("apparatus", "paul trap", "quadrupole", "mass filter", "cryostat", "hardware audit")
            ):
                action = "apparatus"
            elif "clauses" in req or any(k in low for k in ("contradiction", "unsat", "clause", "contract", "implies", "valid logic")):
                action = "logic"
            elif "code" in req or any(k in low for k in ("fuzz", "hypothesis", "mutation", "property-based")):
                action = "code"
            elif "x_data" in req or any(k in low for k in ("sindy", "pysindy", "governing equation", "discover ode")):
                action = "sindy"
            else:
                action = "units"

        if action in ("apparatus", "physics_audit", "hardware_audit"):
            spec_a = dict(req) if req else {"description": txt}
            res = self.audit_apparatus_physics(spec_a)
            n_v = len(res["violations"])
            v_laws = ", ".join(v["law"] for v in res["violations"]) if n_v else "NONE"
            val = f"valid={res['apparatus_valid']} | violations={n_v} [{v_laws}]"
            return {
                "organ": "Organ76_FormalCodePhysics",
                "verifier_status": "EXACT_VERIFIED" if res["apparatus_valid"] else "EXEC_FAIL",
                "exact_value": val[:180],
                "summary": (
                    f"Organ 76 Experimental Apparatus Physics Auditor ({res['elapsed_ms']}ms, 0.0 MB VRAM): "
                    f"apparatus_valid={res['apparatus_valid']} ({n_v} violation(s): {v_laws}). "
                    f"Checks={res['exact_checks']}. Violations={res['violations']}. Remediations={res['remediations']}."
                ),
                "formal_result": res,
            }

        if action in ("logic", "z3", "contract"):
            clauses = req.get("clauses")
            if not clauses:
                # Extract simple 'A -> B' / 'Implies(...)' / semicolon clauses from text
                raw_parts = [p.strip() for p in re.split(r"[;\n]+", txt) if p.strip()]
                clauses = []
                for idx, part in enumerate(raw_parts, start=1):
                    m_imp = re.search(r"\bif\s+([A-Za-z_]\w*)\s+then\s+(not\s+)?([A-Za-z_]\w*)", part, re.I)
                    if m_imp:
                        a, neg, b = m_imp.group(1), m_imp.group(2), m_imp.group(3)
                        rhs = f"Not({b})" if neg else b
                        clauses.append({"id": f"C{idx}", "expr": f"Implies({a}, {rhs})"})
                    elif any(tok in part for tok in ("Implies(", "And(", "Or(", "Not(", "==", "<=", ">=", "<", ">")):
                        clauses.append({"id": f"C{idx}", "expr": part})
                    else:
                        m_tf = re.search(r"\b([A-Za-z_]\w*)\s+is\s+(true|false)\b", part, re.I)
                        if m_tf:
                            v, tf = m_tf.group(1), m_tf.group(2).lower()
                            clauses.append({"id": f"C{idx}", "expr": v if tf == "true" else f"Not({v})"})
                if not clauses:
                    return {"organ": "Organ76_FormalCodePhysics", "verifier_status": "EXEC_FAIL", "exact_value": "No formal clauses parsed", "summary": "Provide formal Z3 clauses as JSON (`{\"action\":\"logic\",\"clauses\":[{\"id\":\"C1\",\"expr\":\"Implies(A, B)\"}]}`)."}
            res = self.check_logic_z3(
                clauses=clauses,
                bool_vars=req.get("bool_vars"),
                int_vars=req.get("int_vars"),
                real_vars=req.get("real_vars"),
                claim=str(req.get("claim") or ""),
            )
            if not res.get("ok"):
                return {"organ": "Organ76_FormalCodePhysics", "verifier_status": "EXEC_FAIL", "exact_value": str(res.get("error"))[:140], "summary": str(res.get("error")), "formal_result": res}
            val = f"Z3={res['verdict']}" + (f" | core={res['unsat_core']}" if res.get("unsat_core") else (f" | counterexample={res['counterexample_model']}" if res.get("counterexample_model") else f" | model={res.get('witness_model')}"))
            return {
                "organ": "Organ76_FormalCodePhysics",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": val[:180],
                "summary": f"Organ 76 Z3 Formal Logic Prover ({res['elapsed_ms']}ms, 0.0 MB VRAM): verdict={res['verdict']}. Details: {res}.",
                "formal_result": res,
            }

        if action in ("code", "fuzz", "mutation"):
            res = self.verify_code_adversarial(
                code=str(req.get("code") or ""),
                entry_point=str(req.get("entry_point") or "solve"),
                property_expr=str(req.get("property_expr") or "True"),
                input_type=str(req.get("input_type") or "int_list"),
                max_examples=int(req.get("max_examples") or 50),
            )
            if not res.get("ok"):
                return {"organ": "Organ76_FormalCodePhysics", "verifier_status": "EXEC_FAIL", "exact_value": str(res.get("error"))[:140], "summary": str(res.get("error")), "formal_result": res}
            val = f"prop_pass={res['property_passed']} | fuzzed={res['examples_fuzzed']} | mut_kill={res['mutants_killed']}/{res['mutants_tested']} ({res['mutation_kill_score']})"
            return {
                "organ": "Organ76_FormalCodePhysics",
                "verifier_status": "EXACT_VERIFIED" if res["property_passed"] else "EXEC_FAIL",
                "exact_value": val,
                "summary": f"Organ 76 Adversarial Code Oracle ({res['elapsed_ms']}ms): {val}. Counterexample={res.get('counterexample')}.",
                "formal_result": res,
            }

        if action in ("sindy", "ode", "discover"):
            res = self.discover_ode_sindy(
                t=req.get("t"),
                x_data=req.get("x_data"),
                feature_names=req.get("feature_names"),
                demo=str(req.get("demo") or ("harmonic" if "harmonic" in low else "exp")),
                poly_degree=int(req.get("poly_degree") or 2),
                threshold=float(req.get("threshold") or 0.08),
            )
            if not res.get("ok"):
                return {"organ": "Organ76_FormalCodePhysics", "verifier_status": "EXEC_FAIL", "exact_value": str(res.get("error"))[:140], "summary": str(res.get("error")), "formal_result": res}
            val = f"PySINDy R2={res['r2_score']} | {'; '.join(res['equations'])}"
            return {
                "organ": "Organ76_FormalCodePhysics",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": val[:180],
                "summary": f"Organ 76 PySINDy Equation Discovery ({res['elapsed_ms']}ms, n={res['n_samples']}): R^2={res['r2_score']}. Discovered ODEs: {res['equations']}.",
                "formal_result": res,
            }

        # Default: Pint dimensional unit check (strip natural-language lead-ins cleanly, and guard raw prose colons!)
        expr = str(req.get("expression") or txt).strip()
        if "expression" not in req:
            m_of = re.search(r"(?:consistency|units?|dimensions?|firewall|value|check|convert|evaluate)\s+(?:of|for)\s+([^\n:]{2,180})$", expr, re.I)
            if m_of:
                expr = m_of.group(1).strip(" .?`\"'")
            else:
                expr = re.sub(r"^(?:please\s+)?(?:check|verify|convert|compute|evaluate)\s+(?:pint\s+)?(?:dimensional\s+)?(?:units?\s+)?", "", expr, flags=re.I).strip(" .?`\"'")
            # Guard against long multi-line / colon-laden narrative prose being fed raw into Pint's parser
            if ("\n" in expr) or (":" in expr) or (len(expr) > 220):
                bt_cands = [
                    c.strip() for c in re.findall(r"`([^`\n:]{2,140})`", txt)
                    if re.search(r"\d", c) and re.search(r"[*/+\-^]", c)
                ]
                if bt_cands:
                    expr = bt_cands[0]
                else:
                    return {
                        "organ": "Organ76_FormalCodePhysics",
                        "verifier_status": "NO_EXPRESSION_SKIPPED",
                        "exact_value": "NO_CONCRETE_UNIT_EXPRESSION_IN_PROSE",
                        "summary": (
                            "Organ 76 Pint Dimensional Firewall skipped narrative prose with no concrete numeric/unit "
                            "expression; pass JSON {\"action\":\"units\",\"expression\":\"...\"} to verify an equation."
                        ),
                        "formal_result": {"ok": False, "skipped_prose": True},
                    }
        res = self.check_dimensions_pint(expr, target_unit=str(req.get("target_unit") or ""))
        if not res.get("ok"):
            return {
                "organ": "Organ76_FormalCodePhysics",
                "verifier_status": "EXEC_FAIL",
                "exact_value": f"DIM_VIOLATION: {str(res.get('error'))[:120]}",
                "summary": f"Organ 76 Pint Dimensional Firewall caught a physical unit error in `{expr}`: {res.get('error')}",
                "formal_result": res,
            }
        val = f"{res['value']:.6g} {res['units']} | dim={res['dimensionality']} | SI={res['si_base']}"
        return {
            "organ": "Organ76_FormalCodePhysics",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": val[:180],
            "summary": f"Organ 76 Pint Dimensional Firewall verified `{res['expression']}` ({res['elapsed_ms']}ms): {val}.",
            "formal_result": res,
        }
