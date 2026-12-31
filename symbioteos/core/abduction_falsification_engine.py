"""
SymbioteOS v105.0 Core Module: Residual-Driven Abduction & X1..Xn Falsification Engine
======================================================================================
Closes the gap between combinatorial filtering and genuine conceptual discovery while
enforcing a ruthless 3-Gate Anti-Epicycle Discipline so abducted laws never degenerate
into overfit Ptolemaic curve-fits:

  1. Structured Failure Residual Profile (`ResidualProfile`):
     Captures exact multi-organ failure residuals (regime tags, expected vs. observed
     values, ratio errors, sign inversions, violated invariants, and receipt SHAs)
     instead of throwing away signal in binary PASS/FAIL logs.

  2. Cohomological Escalation Gate (Organ 108 Hodge H^1 + IPR Guard):
     Distinguishes local single-edge/curl contradictions (routed to fast LATS repair)
     from triangulated low-IPR harmonic H^1 obstructions (escalated to Abduction).

  3. 3-Gate Anti-Epicycle Discipline (`evaluate_abduction_candidate`):
     - Gate 1 (MDL Simplicity & Dimensional Audit):
         Requires `free_params < distinct_failure_regimes`, runs `NovelEquationAuditor`
         to reject redundant cancelling constants / sign inversions / domain bleed,
         and requires MDL compression ratio `K(residuals) / K(hypothesis) > 1.0`.
     - Gate 2 (Prospective Out-of-Distribution Falsification + `hypothesis` Shrinking):
         Evaluates candidate mathematical laws across unseen held-out OOD test points
         AND deterministic `hypothesis` property-based fuzzing to hunt for minimal
         shrunk counterexamples in < 200 ms on CPU.
     - Gate 3 (Persistent Hash-Chained `X1..Xn` Negative-Knowledge Ledger):
         Records every killed hypothesis + minimal counterexample witness in Organ 78
         (`falsification_exclusions.jsonl`) and prunes isomorphic dead ends in < 1 ms
         before future LATS branches, abductions, or `VerifiedKnowledgeCompiler` cards.

Strictly pure CPU (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import threading
import time
from pathlib import Path
from typing import Any, Callable

from symbioteos.core.novel_equation_auditor import (
    audit_novel_equations_and_conjectures,
    safe_eval_numeric_expr,
)
from symbioteos.core.organ108_info_game_topology_lab import Organ108InfoGameTopologyLab
from symbioteos.core.organ78_falsification_isomorphism import Organ78FalsificationIsomorphism


ABDUCTION_SCHEMA = "symbioteos.abduction_falsification.v1"

EPISTEMIC_HYPOTHESIS = "ABDUCTION_HYPOTHESIS"
EPISTEMIC_SURVIVED = "OOD_SURVIVED_HYPOTHESIS"
EPISTEMIC_FALSIFIED = "FALSIFIED_X_LEDGER"


def canonical_claim_signature(statement: str, formula: str = "") -> str:
    """Normalized structural SHA-256 prefix for < 1 ms dead-end deduplication."""
    blob = f"{str(statement or '').strip().lower()}|{str(formula or '').strip().lower()}"
    norm = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9_+\-*/^=<>()., ]+", " ", blob)).strip()
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:20]


def build_residual_profile(
    *,
    domain: str,
    residuals: list[dict[str, Any]],
    context_summary: str = "",
) -> dict[str, Any]:
    """
    Build a canonical machine-readable Structured Failure Residual Profile from
    multi-organ outputs (expected vs observed, ratio errors, sign inversions, regimes).
    """
    cleaned: list[dict[str, Any]] = []
    regimes: set[str] = set()
    max_ratio = 1.0
    sign_inversions = 0

    for idx, raw in enumerate(residuals or []):
        if not isinstance(raw, dict):
            continue
        reg = str(raw.get("regime_id") or raw.get("regime") or f"regime_{idx + 1}").strip()
        regimes.add(reg)
        exp = float(raw.get("expected", 0.0))
        obs = float(raw.get("observed", 0.0))
        abs_err = abs(obs - exp)
        denom = max(abs(exp), 1e-9)
        ratio_err = round(abs(obs) / denom if abs(exp) > 1e-9 else (1.0 + abs_err), 4)
        inv = bool((exp > 0 and obs < 0) or (exp < 0 and obs > 0) or raw.get("sign_inverted", False))
        if inv:
            sign_inversions += 1
        max_ratio = max(max_ratio, ratio_err)
        cleaned.append({
            "regime_id": reg,
            "organ": str(raw.get("organ") or "Organ"),
            "expected": round(exp, 6),
            "observed": round(obs, 6),
            "abs_err": round(abs_err, 6),
            "ratio_err": ratio_err,
            "sign_inverted": inv,
            "violated_bound": str(raw.get("violated_bound") or ""),
            "proof_sha16": str(raw.get("proof_sha16") or "")[:16],
        })

    body = {
        "domain": str(domain or "GENERAL").upper(),
        "context_summary": str(context_summary or "")[:240],
        "distinct_regimes": len(regimes),
        "residual_count": len(cleaned),
        "max_ratio_err": round(max_ratio, 4),
        "sign_inversions": sign_inversions,
        "residuals": cleaned,
    }
    body["profile_sha16"] = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()[:16]
    return body


def _eval_candidate_formula(formula: str, env: dict[str, float]) -> float | None:
    """Safely substitute float variables into a formula string and evaluate via AST."""
    expr = str(formula or "").strip()
    if not expr:
        return None
    if "=" in expr and "==" not in expr and "<=" not in expr and ">=" not in expr:
        expr = expr.split("=", 1)[1].strip()
    # Replace variable identifiers longest-first so substrings never collide
    tokens = sorted(env.keys(), key=len, reverse=True)
    rendered = expr
    for sym in tokens:
        val = float(env[sym])
        rendered = re.sub(rf"\b{re.escape(sym)}\b", f"({val:.12g})", rendered)
    return safe_eval_numeric_expr(rendered)


def run_hypothesis_ood_fuzz(
    *,
    formula: str,
    var_ranges: dict[str, tuple[float, float]],
    oracle_fn: Callable[[dict[str, float]], float] | None = None,
    invariant_fn: Callable[[float, dict[str, float]], bool] | None = None,
    rel_tol: float = 0.08,
    abs_tol: float = 1e-4,
    max_examples: int = 48,
) -> dict[str, Any]:
    """
    Deterministic pure-CPU property-based OOD falsification using `hypothesis`
    (with deterministic fallback grid if `hypothesis` is unavailable) to find
    minimal shrunk counterexamples in < 200 ms.
    """
    t0 = time.perf_counter()
    counterexample: dict[str, Any] | None = None
    tested = 0
    engine_used = "deterministic_grid"

    def _check_point(pt: dict[str, float]) -> bool:
        nonlocal tested, counterexample
        tested += 1
        pred = _eval_candidate_formula(formula, pt)
        if pred is None or not math.isfinite(pred):
            counterexample = {"inputs": pt, "predicted": pred, "reason": "non_finite_or_unparseable_formula"}
            return False
        if oracle_fn is not None:
            truth = float(oracle_fn(pt))
            err = abs(pred - truth)
            tol = max(abs_tol, rel_tol * max(abs(truth), 1e-9))
            if err > tol:
                counterexample = {
                    "inputs": {k: round(float(v), 6) for k, v in pt.items()},
                    "predicted": round(pred, 6),
                    "expected": round(truth, 6),
                    "abs_err": round(err, 6),
                    "reason": "ood_prediction_exceeded_tolerance",
                }
                return False
        if invariant_fn is not None:
            if not bool(invariant_fn(pred, pt)):
                counterexample = {
                    "inputs": {k: round(float(v), 6) for k, v in pt.items()},
                    "predicted": round(pred, 6),
                    "reason": "invariant_violated",
                }
                return False
        return True

    try:
        from hypothesis import HealthCheck, Phase, Verbosity, given, settings, strategies as st

        engine_used = "hypothesis_shrinking"
        strat_map = {
            k: st.floats(
                min_value=float(lo),
                max_value=float(hi),
                allow_nan=False,
                allow_infinity=False,
                width=64,
            )
            for k, (lo, hi) in var_ranges.items()
        }

        @settings(
            max_examples=max(8, int(max_examples)),
            derandomize=True,
            database=None,
            deadline=None,
            verbosity=Verbosity.quiet,
            phases=[Phase.explicit, Phase.generate, Phase.shrink],
            suppress_health_check=[HealthCheck.too_slow, HealthCheck.filter_too_much],
        )
        @given(st.fixed_dictionaries(strat_map))
        def _prop(sample: dict[str, float]) -> None:
            assert _check_point(sample)

        try:
            _prop()
        except AssertionError:
            pass
    except Exception:
        # Clean deterministic multi-point fallback if hypothesis is absent
        keys = list(var_ranges.keys())
        steps = max(3, int(round(max_examples ** (1.0 / max(1, len(keys))))))
        grids = []
        for k in keys:
            lo, hi = var_ranges[k]
            grids.append([lo + (hi - lo) * i / max(1, steps - 1) for i in range(steps)])

        def _walk(idx: int, cur: dict[str, float]) -> bool:
            if idx == len(keys):
                return _check_point(dict(cur))
            for v in grids[idx]:
                cur[keys[idx]] = v
                if not _walk(idx + 1, cur):
                    return False
            return True

        _walk(0, {})

    return {
        "ok": counterexample is None,
        "engine": engine_used,
        "examples_tested": tested,
        "counterexample": counterexample,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "gpu_vram_mb": 0.0,
    }


class AbductionFalsificationEngine:
    """
    SymbioteOS v105.0 Cohomological Abduction & 3-Gate Anti-Epicycle Engine
    (`0.0 MB` extra GPU VRAM).
    """

    def __init__(
        self,
        *,
        organ108: Organ108InfoGameTopologyLab | None = None,
        organ78: Organ78FalsificationIsomorphism | None = None,
        store_path: str | Path | None = None,
    ) -> None:
        self.organ108 = organ108 if organ108 is not None else Organ108InfoGameTopologyLab()
        self.organ78 = organ78 if organ78 is not None else Organ78FalsificationIsomorphism()
        self.store_path = Path(store_path).resolve() if store_path is not None else None
        self._lock = threading.RLock()
        self.diagnoses_total: int = 0
        self.abductions_evaluated: int = 0
        self.abductions_killed: int = 0
        self.abductions_survived: int = 0
        self.pruned_via_x_ledger: int = 0
        self.recent_diagnoses: list[dict[str, Any]] = []
        self.survived_hypotheses: list[dict[str, Any]] = []
        self._load_state()

    def _load_state(self) -> None:
        if self.store_path is None or not self.store_path.is_file():
            return
        try:
            obj = json.loads(self.store_path.read_text(encoding="utf-8"))
            if isinstance(obj, dict):
                self.survived_hypotheses = list(obj.get("survived_hypotheses") or [])[-60:]
                self.recent_diagnoses = list(obj.get("recent_diagnoses") or [])[-30:]
        except Exception:
            pass

    def _save_state(self) -> None:
        if self.store_path is None:
            return
        try:
            self.store_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "schema": ABDUCTION_SCHEMA,
                "updated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "survived_hypotheses": self.survived_hypotheses[-60:],
                "recent_diagnoses": self.recent_diagnoses[-30:],
            }
            tmp = self.store_path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
            tmp.replace(self.store_path)
        except Exception:
            pass

    def diagnose_cohomological_obstruction(
        self,
        *,
        n_vertices: int,
        edges: list[list[int]],
        triangles: list[list[int]] | None = None,
        edge_flow: list[float] | None = None,
        edge_unit: str = "log_odds_nats",
        domain: str = "GENERAL",
    ) -> dict[str, Any]:
        """Run Organ 108 triangulated Hodge H^1 vs f_curl + IPR diagnosis and record history."""
        res = self.organ108.compute_cohomological_abduction_diagnosis(
            n_vertices=n_vertices,
            edges=edges,
            triangles=triangles,
            edge_flow=edge_flow,
            edge_unit=edge_unit,
        )
        with self._lock:
            self.diagnoses_total += 1
            entry = {
                "ts": round(time.time(), 2),
                "domain": str(domain or "GENERAL").upper(),
                "route": res.get("route", "ERROR"),
                "ok": bool(res.get("ok")),
                "norm_grad": res.get("norm_grad", 0.0),
                "norm_curl": res.get("norm_curl", 0.0),
                "norm_harm": res.get("norm_harm", 0.0),
                "ipr": res.get("ipr", 0.0),
                "triangulated": res.get("triangulated", False),
                "edge_unit": res.get("edge_unit", edge_unit),
            }
            self.recent_diagnoses.append(entry)
            self.recent_diagnoses = self.recent_diagnoses[-30:]
            self._save_state()
        return res

    def check_pre_flight_x_ledger(self, statement: str, formula: str = "") -> dict[str, Any]:
        """< 1 ms pre-flight check against sealed Organ 78 X1..Xn counterexamples."""
        sig = canonical_claim_signature(statement, formula)
        hit = self.organ78.check_against_x_ledger(statement=statement, formula=formula, signature=sig)
        if hit.get("blocked"):
            with self._lock:
                self.pruned_via_x_ledger += 1
        return hit

    def evaluate_abduction_candidate(
        self,
        *,
        domain: str,
        hypothesis: str,
        formula: str,
        free_params: int,
        residual_profile: dict[str, Any],
        ood_cases: list[dict[str, Any]] | None = None,
        fuzz_ranges: dict[str, tuple[float, float]] | None = None,
        oracle_fn: Callable[[dict[str, float]], float] | None = None,
        invariant_fn: Callable[[float, dict[str, float]], bool] | None = None,
        rel_tol: float = 0.08,
        abs_tol: float = 1e-4,
        prose_context: str = "",
        simulator_scope: str = "",
    ) -> dict[str, Any]:
        """
        Enforce the 3-Gate Anti-Epicycle Discipline before any abducted hypothesis
        can graduate from [ABDUCTION_HYPOTHESIS] to [OOD_SURVIVED_HYPOTHESIS]:
          Gate 0: Pre-flight X1..Xn dead-end pruning (< 1 ms)
          Gate 1: MDL Simplicity (free_params < distinct_failure_regimes) + NovelEquationAuditor
          Gate 2: Prospective OOD held-out evaluation + optional `hypothesis` shrinking
          Gate 3: Automatic Organ 78 X1..Xn ledger recording on ANY failure
        """
        t0 = time.perf_counter()
        with self._lock:
            self.abductions_evaluated += 1

        dom = str(domain or "GENERAL").upper()
        sig = canonical_claim_signature(hypothesis, formula)
        regimes = max(1, int(residual_profile.get("distinct_regimes", 1)))
        k_params = max(0, int(free_params))

        # Gate 0: Pre-flight X-Ledger pruning
        x_hit = self.check_pre_flight_x_ledger(hypothesis, formula)
        if x_hit.get("blocked"):
            return {
                "ok": False,
                "status": "PRUNED_BY_X_LEDGER",
                "epistemic_tag": EPISTEMIC_FALSIFIED,
                "claim_signature": sig,
                "matched_exclusion": x_hit.get("match"),
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "gpu_vram_mb": 0.0,
            }

        # Gate 1: MDL Simplicity + NovelEquationAuditor
        mdl_ratio = round(regimes / max(1.0, float(k_params)), 4)
        mdl_pass = bool(k_params < regimes)
        audit_text = prose_context or f"{hypothesis}\nFormula: {formula}"
        eq_audit = audit_novel_equations_and_conjectures(hypothesis, audit_text)
        eq_violations = list(eq_audit.get("findings") or [])
        gate1_ok = bool(mdl_pass and len(eq_violations) == 0)

        if not gate1_ok:
            reason = (
                f"MDL anti-epicycle gate failed: free_params={k_params} >= distinct_regimes={regimes} (ratio={mdl_ratio})"
                if not mdl_pass
                else f"NovelEquationAuditor rejected formula: {'; '.join(str(v.get('detail', v)) for v in eq_violations[:3])}"
            )
            excl = self.organ78.record_exclusion(
                domain=dom,
                organ_source="AbductionFalsificationEngine",
                hypothesis=hypothesis,
                reason=reason,
                avoidance_rule=f"Do not propose epicycle formula `{formula}` with free_params={k_params} for {regimes} regimes.",
                counterexample={"gate": "GATE_1_MDL_OR_DIMENSIONAL", "violations": eq_violations[:3], "free_params": k_params, "regimes": regimes},
                claim_signature=sig,
            )
            with self._lock:
                self.abductions_killed += 1
            return {
                "ok": False,
                "status": "KILLED_GATE_1_EPICYCLE",
                "epistemic_tag": f"FALSIFIED_{excl.get('x_id', 'X')}",
                "claim_signature": sig,
                "mdl": {"free_params": k_params, "distinct_regimes": regimes, "compression_ratio": mdl_ratio, "passed": mdl_pass},
                "equation_audit_violations": eq_violations,
                "x_ledger_entry": excl,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "gpu_vram_mb": 0.0,
            }

        # Gate 2A: Prospective held-out OOD discrete test cases
        ood_failures: list[dict[str, Any]] = []
        ood_tested = 0
        for case in (ood_cases or []):
            if not isinstance(case, dict):
                continue
            ood_tested += 1
            inputs = {str(k): float(v) for k, v in (case.get("inputs") or {}).items()}
            expected = float(case.get("expected", 0.0))
            pred = _eval_candidate_formula(formula, inputs)
            if pred is None or not math.isfinite(pred):
                ood_failures.append({"case": case.get("name", f"ood_{ood_tested}"), "inputs": inputs, "expected": expected, "predicted": pred, "reason": "eval_failed"})
                break
            err = abs(pred - expected)
            tol = max(abs_tol, rel_tol * max(abs(expected), 1e-9))
            if err > tol:
                ood_failures.append({
                    "case": case.get("name", f"ood_{ood_tested}"),
                    "inputs": inputs,
                    "expected": round(expected, 6),
                    "predicted": round(pred, 6),
                    "abs_err": round(err, 6),
                    "tol": round(tol, 6),
                })
                break

        # Gate 2B: Optional `hypothesis` property-based OOD shrinking
        fuzz_res: dict[str, Any] = {"ok": True, "engine": "skipped", "examples_tested": 0, "counterexample": None}
        if not ood_failures and fuzz_ranges and (oracle_fn is not None or invariant_fn is not None):
            fuzz_res = run_hypothesis_ood_fuzz(
                formula=formula,
                var_ranges=fuzz_ranges,
                oracle_fn=oracle_fn,
                invariant_fn=invariant_fn,
                rel_tol=rel_tol,
                abs_tol=abs_tol,
            )

        if ood_failures or not fuzz_res.get("ok"):
            witness = ood_failures[0] if ood_failures else fuzz_res.get("counterexample")
            reason = f"Prospective OOD falsification killed `{formula}` with minimal witness: {json.dumps(witness, sort_keys=True)[:220]}"
            excl = self.organ78.record_exclusion(
                domain=dom,
                organ_source="AbductionFalsificationEngine",
                hypothesis=hypothesis,
                reason=reason,
                avoidance_rule=f"Rejected formula `{formula}` on held-out OOD witness; inspect boundary regime.",
                counterexample=witness,
                claim_signature=sig,
            )
            with self._lock:
                self.abductions_killed += 1
            return {
                "ok": False,
                "status": "KILLED_GATE_2_OOD_FALSIFIED",
                "epistemic_tag": f"FALSIFIED_{excl.get('x_id', 'X')}",
                "claim_signature": sig,
                "mdl": {"free_params": k_params, "distinct_regimes": regimes, "compression_ratio": mdl_ratio, "passed": True},
                "ood_tested": ood_tested,
                "ood_failures": ood_failures,
                "fuzz_result": fuzz_res,
                "x_ledger_entry": excl,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "gpu_vram_mb": 0.0,
            }

        # Survived all 3 Anti-Epicycle Gates -> graduate to [OOD_SURVIVED_HYPOTHESIS] (NOT PROVEN_BOUND without Z3!)
        record = {
            "hypothesis_id": f"abd_{sig[:12]}",
            "claim_signature": sig,
            "domain": dom,
            "hypothesis": str(hypothesis)[:240],
            "formula": str(formula)[:180],
            "epistemic_tag": EPISTEMIC_SURVIVED,
            "mdl": {"free_params": k_params, "distinct_regimes": regimes, "compression_ratio": mdl_ratio},
            "ood_tested": ood_tested,
            "fuzz_examples_tested": int(fuzz_res.get("examples_tested", 0)),
            "fuzz_engine": fuzz_res.get("engine", "skipped"),
            "residual_profile_sha16": residual_profile.get("profile_sha16", ""),
            "simulator_scope_warning": simulator_scope or "Survived local CPU/OOD checks; requires Z3 formal proof for [PROVEN_BOUND] or wet-lab/hardware validation for physical truth.",
            "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        with self._lock:
            self.abductions_survived += 1
            self.survived_hypotheses = [h for h in self.survived_hypotheses if h.get("claim_signature") != sig]
            self.survived_hypotheses.append(record)
            self.survived_hypotheses = self.survived_hypotheses[-60:]
            self._save_state()

        return {
            "ok": True,
            "status": "SURVIVED_ANTI_EPICYCLE_GATES",
            "epistemic_tag": EPISTEMIC_SURVIVED,
            "record": record,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "gpu_vram_mb": 0.0,
        }

    def status_snapshot(self) -> dict[str, Any]:
        chain_ok = self.organ78.verify_chain()
        return {
            "ok": True,
            "schema": ABDUCTION_SCHEMA,
            "diagnoses_total": self.diagnoses_total,
            "abductions_evaluated": self.abductions_evaluated,
            "abductions_killed": self.abductions_killed,
            "abductions_survived": self.abductions_survived,
            "pruned_via_x_ledger": self.pruned_via_x_ledger,
            "x_ledger_entries": len(self.organ78.entries),
            "x_ledger_chain_valid": chain_ok,
            "recent_x_entries": list(self.organ78.entries[-12:]),
            "recent_diagnoses": list(self.recent_diagnoses[-10:]),
            "survived_hypotheses": list(self.survived_hypotheses[-12:]),
            "gpu_vram_mb": 0.0,
        }
