"""
SymbioteOS v100.0 (Paper L) Core Module: Closed-Loop Novel-Equation & Conjecture Self-Auditor
=============================================================================================
Pure-CPU (0.0 MB GPU VRAM), stdlib-only deterministic auditor wired directly into
`Organ 118` (`HostileCriticAgent`) and normal analytical turns to close the last open
verification loop in open-ended AI research: auditing BRAND-NEW equations and
conjectures invented by the LLM itself BEFORE presenting them to the user.

Four Strictly Deterministic, Zero-Dynamic-Eval Checks (< 15 ms CPU):
  1. `EQUATION_EVAL_MISMATCH`:
       Extracts inline numeric equation chains (e.g., `0.54 / 1.75 = 0.3086`,
       `exp(-0.3086) = 0.734`, `0.3086 / ln(1/0.95) = 6.02`), parses strictly
       via Python `ast` over an allowlisted math AST (numbers, +-*/**, unary,
       ln/log/log2/log10/exp/sqrt/sin/cos/tan/abs/pi/e), and catches arithmetic
       slips (> 3% relative and > 0.015 absolute error).
  2. `DIMENSIONAL_MISMATCH` / `DIMENSIONAL_UNNORMALIZED_SCORE`:
       Parses symbol unit definitions declared inside the draft itself into an
       exact 5-axis SI+Information exponent vector `[kg, m, s, K, bit]`, propagates
       dimensional exponents across newly proposed formulas (products, quotients,
       powers, sums), and catches unit-mismatched additions or raw physical units
       leaking into dimensionless scores / thresholds (e.g., `1/(bit * J)`).
  3. `BOUND_LIMIT_INVERSION`:
       Detects asymptotic tail-risk formula inversions (such as dividing by
       `ln(1/(1-delta))` instead of requiring `ln(1/delta)` audits for failure
       tolerance `delta`, or budget-canceling `p = c / B` inside `(1 - p)^B`),
       plus impossible probabilities outside `[0, 1]`.
  4. `SYMBOL_DOMAIN_BLEED`:
       Catches cross-domain organ vocabulary bleeding into unrelated formal
       definitions (e.g., defining cognitive sheaf cohomology `H^1` as a
       "binding-pocket cavity" when the prompt has no protein/ligand context).

Strictly 0.0 MB GPU VRAM. Strictly zero dynamic eval/exec. Strictly zero AI dashes.
"""
from __future__ import annotations

import ast
import math
import re
import time
from typing import Any

# 5-axis base dimension vector: (mass_kg, length_m, time_s, temp_K, info_bit)
DimVec = tuple[int, int, int, int, int]

DIM_ZERO: DimVec = (0, 0, 0, 0, 0)

_UNIT_VECTORS: tuple[tuple[re.Pattern[str], DimVec, str], ...] = (
    (re.compile(r"\b(?:dimensionless|unitless|pure\s+number|scalar|count|integer|in\s*\[0,\s*1\]|ratio|probability)\b", re.I), (0, 0, 0, 0, 0), "dimensionless"),
    (re.compile(r"\b(?:inverse\s+bits?|1\s*/\s*b(?:it)?s?|bits?\s*\^\s*-1|per\s+bit)\b", re.I), (0, 0, 0, 0, -1), "1/bit"),
    (re.compile(r"\b(?:bits?\s*/\s*s(?:ec)?|bps)\b", re.I), (0, 0, -1, 0, 1), "bit/s"),
    (re.compile(r"\b(?:bits?|nats?)\b", re.I), (0, 0, 0, 0, 1), "bit"),
    (re.compile(r"\b(?:joules?\s*/\s*kelvin|j\s*/\s*k)\b", re.I), (1, 2, -2, -1, 0), "J/K"),
    (re.compile(r"\b(?:joules?|kilojoules?|kj|mj)\b", re.I), (1, 2, -2, 0, 0), "J"),
    (re.compile(r"\b(?:watts?|kilowatts?|kw|mw)\b", re.I), (1, 2, -3, 0, 0), "W"),
    (re.compile(r"\b(?:kelvins?|kelvin)\b", re.I), (0, 0, 0, 1, 0), "K"),
    (re.compile(r"\b(?:pascals?|mpa|gpa|kpa)\b", re.I), (1, -1, -2, 0, 0), "Pa"),
    (re.compile(r"\b(?:newtons?|kn)\b", re.I), (1, 1, -2, 0, 0), "N"),
    (re.compile(r"\b(?:hertz|hz|khz|mhz|ghz|1\s*/\s*s)\b", re.I), (0, 0, -1, 0, 0), "1/s"),
    (re.compile(r"\b(?:m\s*/\s*s\^2|m/s2)\b", re.I), (0, 1, -2, 0, 0), "m/s^2"),
    (re.compile(r"\b(?:m\s*/\s*s|meters?\s+per\s+second)\b", re.I), (0, 1, -1, 0, 0), "m/s"),
    (re.compile(r"\b(?:seconds?|milliseconds?|ms)\b", re.I), (0, 0, 1, 0, 0), "s"),
    (re.compile(r"\b(?:meters?|metres?|millimeters?|mm|km)\b", re.I), (0, 1, 0, 0, 0), "m"),
    (re.compile(r"\b(?:kilograms?|grams?|kg)\b", re.I), (1, 0, 0, 0, 0), "kg"),
)

_SAFE_FUNCS: dict[str, Any] = {
    "ln": math.log,
    "log": math.log,
    "log10": math.log10,
    "log2": math.log2,
    "exp": math.exp,
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "abs": abs,
    "floor": math.floor,
    "ceil": math.ceil,
}
_SAFE_CONSTS: dict[str, float] = {
    "pi": math.pi,
    "e": math.e,
}


def _dim_add(a: DimVec, b: DimVec) -> DimVec:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2], a[3] + b[3], a[4] + b[4])


def _dim_sub(a: DimVec, b: DimVec) -> DimVec:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2], a[3] - b[3], a[4] - b[4])


def _dim_scale(a: DimVec, p: int) -> DimVec:
    return (a[0] * p, a[1] * p, a[2] * p, a[3] * p, a[4] * p)


def format_dim_vector(v: DimVec) -> str:
    """Format a 5-axis dimension vector cleanly (e.g. '1/(bit*J)' or 'kg*m^2/s^2')."""
    if v == DIM_ZERO:
        return "dimensionless"
    # Recognize common Joule combinations directly for clear scientist feedback
    if v == (1, 2, -2, 0, 0):
        return "J"
    if v == (-1, -2, 2, 0, -1):
        return "1/(bit * J)"
    if v == (-1, -2, 2, 0, 1):
        return "bit/J"
    if v == (-1, -2, 2, 0, 0):
        return "1/J"
    if v == (1, 2, -3, 0, 0):
        return "W"
    names = ("kg", "m", "s", "K", "bit")
    num: list[str] = []
    den: list[str] = []
    for nm, exp_v in zip(names, v):
        if exp_v > 0:
            num.append(nm if exp_v == 1 else f"{nm}^{exp_v}")
        elif exp_v < 0:
            den.append(nm if exp_v == -1 else f"{nm}^{-exp_v}")
    n_s = "*".join(num) if num else "1"
    if not den:
        return n_s
    d_s = "*".join(den)
    return f"{n_s}/({d_s})" if len(den) > 1 else f"{n_s}/{d_s}"


def safe_eval_numeric_expr(expr: str) -> float | None:
    """
    Strictly safe AST evaluator for pure numeric math expressions (ZERO dynamic code execution).
    Returns finite float or None if the expression contains unknown symbols or unsafe nodes.
    """
    raw = str(expr or "").strip()
    if not raw or len(raw) > 180:
        return None
    # Normalize unicode minus/multiply/caret and implicit multiplication like 0.58(2.7) or 2(9)
    s = raw.replace("\u2212", "-").replace("\u00d7", "*").replace("^", "**")
    s = re.sub(r"(\d)\s*\(", r"\1*(", s)
    s = re.sub(r"\)\s*\(", r")*(", s)
    s = re.sub(r"\)\s*(\d)", r")*\1", s)
    # Strip trailing prose punctuation or percent
    if s.endswith("%"):
        return None
    try:
        tree = ast.parse(s, mode="eval")
    except Exception:
        return None

    def _visit(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _visit(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        if isinstance(node, ast.Name):
            key = node.id.lower()
            if key in _SAFE_CONSTS:
                return _SAFE_CONSTS[key]
            raise ValueError(f"unknown_name:{node.id}")
        if isinstance(node, ast.UnaryOp):
            val = _visit(node.operand)
            if isinstance(node.op, ast.UAdd):
                return +val
            if isinstance(node.op, ast.USub):
                return -val
            raise ValueError("unsafe_unary")
        if isinstance(node, ast.BinOp):
            lhs = _visit(node.left)
            rhs = _visit(node.right)
            if isinstance(node.op, ast.Add):
                return lhs + rhs
            if isinstance(node.op, ast.Sub):
                return lhs - rhs
            if isinstance(node.op, ast.Mult):
                return lhs * rhs
            if isinstance(node.op, ast.Div):
                if abs(rhs) < 1e-15:
                    raise ValueError("div_zero")
                return lhs / rhs
            if isinstance(node.op, ast.Pow):
                if abs(rhs) > 64.0:
                    raise ValueError("pow_overflow")
                return lhs ** rhs
            raise ValueError("unsafe_binop")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            fn = _SAFE_FUNCS.get(node.func.id.lower())
            if fn is None or len(node.args) != 1 or node.keywords:
                raise ValueError("unsafe_call")
            return float(fn(_visit(node.args[0])))
        raise ValueError("unsafe_ast_node")

    try:
        res = _visit(tree)
        if not math.isfinite(res):
            return None
        return float(res)
    except Exception:
        return None


def _normalize_inline_math(text: str) -> str:
    """Normalize markdown bullets, thousands commas, Unicode operators, and `a x 10^b` scientific notation."""
    s = str(text or "").replace("`", "").replace("**", "")
    # Strip leading markdown list markers (`- `, `* `, `> `, `1. `) so `- 240 = ...` is never read as `-240`!
    s = re.sub(r"^\s*(?:[-*+>]+|\d+[.)])\s+", "", s)
    # Normalize Unicode math operators & superscripts
    s = s.replace("\u00d7", "*").replace("\u2212", "-").replace("\u00b7", "*")
    # Strip thousands commas inside large numbers (e.g. `14,260,341` -> `14260341`)
    s = re.sub(r"(?<=\d),(?=\d{3}(?:\b|\D))", "", s)
    # Convert `1.426 x 10^7` or `1.426 * 10^7` into `1.426e7`
    s = re.sub(
        r"(\d+(?:\.\d+)?)\s*(?:[xX\*])\s*10\s*\^\s*\(?([+-]?\d+)\)?",
        r"\1e\2",
        s,
    )
    return s


def _audit_inline_numeric_equations(prose_text: str) -> list[dict[str, Any]]:
    """
    Check concrete numeric equality chains written in prose (`expr = claimed_val`)
    and flag clear arithmetic slips while tolerating normal display rounding,
    scientific notation (`1.426 x 10^7`), thousands commas, and markdown bullets.
    """
    findings: list[dict[str, Any]] = []
    seen_pairs: set[str] = set()
    for line in str(prose_text or "").splitlines():
        s = line.strip()
        if not s or s.startswith("|") or len(s) > 260:
            continue
        clean = _normalize_inline_math(s)
        if "=" not in clean:
            continue
        parts = [p.strip() for p in re.split(r"\s*(?:=|~|≈)\s*", clean) if p.strip()]
        if len(parts) < 2:
            continue
        for i in range(len(parts) - 1):
            lhs_raw = parts[i]
            if ":" in lhs_raw:
                lhs_raw = lhs_raw.rsplit(":", 1)[1].strip()
            # Re-strip stray leading bullet/dash after colon or split
            lhs_raw = re.sub(r"^\s*[-*+]\s+", "", lhs_raw).strip()
            rhs_raw = parts[i + 1].rstrip(".;,$\\]}) ")
            # Evaluate RHS as a full numeric expression first (handles chains like "(0.56*1.75-0.44)/1.75 = 0.54 / 1.75 = 0.3086")!
            rhs_expr_clean = re.sub(r"\b(?:ln|log10|log2|log|exp|sqrt|sin|cos|tan|abs|pi)\b", "", rhs_raw, flags=re.I)
            rhs_expr_clean = re.sub(r"\d+(?:\.\d+)?e[+-]?\d+", "1", rhs_expr_clean, flags=re.I)
            claimed_cmp: float | None = None
            if not re.search(r"[A-Za-z_]", rhs_expr_clean):
                claimed_cmp = safe_eval_numeric_expr(rhs_raw)
            if claimed_cmp is None:
                # Only treat a leading numeric token as a scalar result if NOT followed by an arithmetic operator or `x 10`
                # Use `\.(?!\d)` so a decimal point in `0.70` can NEVER backtrack into a sentence period!
                rhs_m = re.match(r"^(-?\d+(?:\.\d+)?(?:e[+-]?\d+)?)(?:\s*(%))?(?:\s*(?:\(|\)|$|,|;|\.(?!\d)|(?![xX]\s*10)[A-Za-z]))", rhs_raw, re.I)
                if not rhs_m:
                    continue
                tail_after = rhs_raw[rhs_m.end(1):].lstrip()
                if tail_after.startswith(("^", "*", "/", "+", "-", "x ", "X ")):
                    continue
                claimed_val = float(rhs_m.group(1))
                claimed_cmp = (claimed_val / 100.0) if (rhs_m.group(2) == "%") else claimed_val
            # Require at least one operator or math function on LHS so "N = 12" isn't checked
            if not re.search(r"[\+\-\*/\^]|\b(?:ln|log|log2|log10|exp|sqrt)\s*\(", lhs_raw, re.I):
                continue
            # Skip expressions that are just negative literals like "-70.0" or "- 240"
            if re.fullmatch(r"-\s*\d+(?:\.\d+)?", lhs_raw.strip()):
                continue
            # Skip expressions with symbolic letters other than known math functions/constants
            lhs_clean = re.sub(r"\b(?:ln|log10|log2|log|exp|sqrt|sin|cos|tan|abs|pi)\b", "", lhs_raw, flags=re.I)
            # Strip scientific notation exponent 'e'
            lhs_clean = re.sub(r"\d+(?:\.\d+)?e[+-]?\d+", "1", lhs_clean, flags=re.I)
            if re.search(r"[A-Za-z_]", lhs_clean):
                continue
            val_exact = safe_eval_numeric_expr(lhs_raw)
            if val_exact is None:
                continue
            abs_err = abs(val_exact - claimed_cmp)
            rel_err = abs_err / max(1e-9, abs(val_exact))
            # Allow clean 2-3 sig-fig display rounding; flag genuine math errors (> 3.5% AND > 0.015)
            if rel_err > 0.035 and abs_err > 0.015:
                key = f"{lhs_raw[:48]}={claimed_cmp:.6g}"
                if key not in seen_pairs:
                    seen_pairs.add(key)
                    findings.append({
                        "kind": "EQUATION_EVAL_MISMATCH",
                        "expr": lhs_raw[:96],
                        "claimed": round(claimed_cmp, 6),
                        "exact": round(val_exact, 6),
                        "detail": (
                            f"Novel equation arithmetic slip: `{lhs_raw.strip()}` evaluates to "
                            f"{val_exact:.6g}, not {claimed_cmp:.6g} (rel err {rel_err*100:.1f}%)."
                        ),
                    })
    return findings


def _normalize_sym(sym: str) -> str:
    s = str(sym or "").strip()
    s = re.sub(r"\([A-Za-z0-9_,\s]+\)$", "", s)
    s = s.replace("^", "_").replace("{", "").replace("}", "").replace("*", "_star")
    s = re.sub(r"[^A-Za-z0-9_]", "", s)
    return s.lower()


def _extract_symbol_dimensions(prose_text: str) -> dict[str, tuple[DimVec, str]]:
    """
    Parse symbol-to-unit definitions stated inside the draft (e.g.
    `D_K(i): Key sensitivity ... Units: inverse bits (1/b)` or `E_verify: ... Units: Joules`).
    """
    sym_dims: dict[str, tuple[DimVec, str]] = {}
    for line in str(prose_text or "").splitlines():
        s = line.strip().lstrip("-* ").strip()
        if not s or ":" not in s or len(s) > 260:
            continue
        left, right = s.split(":", 1)
        left_clean = left.strip().replace("`", "").replace("**", "")
        # Symbol token at start: e.g. B, H^1_i, D_K(i), E_verify, eta_Carnot, alpha_i, f*_Kelly
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_^*{}\(\)]{0,24}", left_clean):
            continue
        # Only parse unit specs when line mentions units/dimensionless/joule/bit/watt/kelvin/etc.
        unit_seg = right
        m_u = re.search(r"\bunits?\s*[:=]\s*([^\.;]+)", right, re.I)
        if m_u:
            unit_seg = m_u.group(1)
        matched: tuple[DimVec, str] | None = None
        for pat, vec, lbl in _UNIT_VECTORS:
            if pat.search(unit_seg):
                matched = (vec, lbl)
                break
        if matched is not None:
            key = _normalize_sym(left_clean)
            if key:
                sym_dims[key] = matched
                # Also index base prefix without trailing `_i` / `_j` for formula lookups
                if key.endswith("_i") or key.endswith("_j"):
                    sym_dims.setdefault(key[:-2], matched)
    return sym_dims


def _eval_formula_dimension(expr: str, sym_dims: dict[str, tuple[DimVec, str]]) -> tuple[DimVec | None, list[str]]:
    """
    Evaluate the 5-axis dimension vector of a symbolic formula (`A * B / (C / D)`).
    Returns `(dim_vec, mismatch_notes)`.
    """
    s = str(expr or "").strip().replace("^", "**")
    # Convert indexed/callable tokens like H^1_i, D_K(i), eta_Carnot into valid Python identifiers
    s_norm = re.sub(r"\b([A-Za-z][A-Za-z0-9_]*)\*\*(\d+)_([A-Za-z0-9_]+)\b", r"\1_\2_\3", s)
    s_norm = re.sub(r"\b([A-Za-z][A-Za-z0-9_]*)\([A-Za-z0-9_]+\)", r"\1", s_norm)
    s_norm = re.sub(r"\*", " * ", s_norm)
    s_norm = s_norm.replace("*  *", "**")
    try:
        tree = ast.parse(s_norm, mode="eval")
    except Exception:
        return None, []

    mismatches: list[str] = []
    known_hits = 0

    def _visit(node: ast.AST) -> DimVec | None:
        nonlocal known_hits
        if isinstance(node, ast.Expression):
            return _visit(node.body)
        if isinstance(node, ast.Constant):
            return DIM_ZERO
        if isinstance(node, ast.Name):
            k = _normalize_sym(node.id)
            if k in sym_dims:
                known_hits += 1
                return sym_dims[k][0]
            if k.endswith("_i") and k[:-2] in sym_dims:
                known_hits += 1
                return sym_dims[k[:-2]][0]
            return None
        if isinstance(node, ast.UnaryOp):
            return _visit(node.operand)
        if isinstance(node, ast.BinOp):
            lv = _visit(node.left)
            rv = _visit(node.right)
            if isinstance(node.op, (ast.Add, ast.Sub)):
                if lv is not None and rv is not None and lv != rv:
                    mismatches.append(f"Incompatible additive dimensions: {format_dim_vector(lv)} vs {format_dim_vector(rv)}")
                return lv if lv is not None else rv
            if isinstance(node.op, ast.Mult):
                if lv is not None and rv is not None:
                    return _dim_add(lv, rv)
                return None
            if isinstance(node.op, ast.Div):
                if lv is not None and rv is not None:
                    return _dim_sub(lv, rv)
                return None
            if isinstance(node.op, ast.Pow):
                if lv is not None and isinstance(node.right, ast.Constant) and isinstance(node.right.value, (int, float)):
                    if float(node.right.value).is_integer():
                        return _dim_scale(lv, int(node.right.value))
                return None
        return None

    dim = _visit(tree)
    if known_hits < 2:
        return None, mismatches
    return dim, mismatches


def _audit_dimensional_consistency(prose_text: str) -> list[dict[str, Any]]:
    """
    Propagate declared symbol units across candidate formulas in prose and catch
    additive unit mismatches or raw physical units leaking into dimensionless scores.
    """
    findings: list[dict[str, Any]] = []
    sym_dims = _extract_symbol_dimensions(prose_text)
    if len(sym_dims) < 2:
        return findings

    for line in str(prose_text or "").splitlines():
        s = line.strip().replace("`", "").replace("**", "")
        if not s or s.startswith("|") or "=" not in s or len(s) > 220:
            continue
        m_eq = re.match(r"^([A-Za-z][A-Za-z0-9_^*{}\(\)]{0,24})\s*=\s*(.+)$", s)
        if not m_eq:
            continue
        lhs = m_eq.group(1).strip()
        rhs = m_eq.group(2).strip()
        # Only inspect symbolic candidate equations containing * or / or + or -
        if not re.search(r"[\*/\+\-]", rhs):
            continue
        # Stop RHS before prose trailing clause like " where ..."
        rhs_core = re.split(r"\s+\b(?:where|with|for|if|when)\b", rhs, maxsplit=1, flags=re.I)[0].strip()
        dim_vec, add_errs = _eval_formula_dimension(rhs_core, sym_dims)
        for ae in add_errs:
            findings.append({
                "kind": "DIMENSIONAL_MISMATCH",
                "formula": f"{lhs} = {rhs_core[:80]}",
                "detail": f"Dimensional mismatch inside `{lhs} = {rhs_core[:80]}`: {ae}.",
            })
        if dim_vec is not None and dim_vec != DIM_ZERO:
            lhs_low = lhs.lower()
            is_score_like = any(k in lhs_low for k in ("score", "pts", "index", "prob", "rate", "ratio", "weight", "priority"))
            # Check if prose treats this LHS as dimensionless or compares it to an un-dimensioned threshold
            if is_score_like:
                unit_str = format_dim_vector(dim_vec)
                findings.append({
                    "kind": "DIMENSIONAL_UNNORMALIZED_SCORE",
                    "formula": f"{lhs} = {rhs_core[:80]}",
                    "net_dimension": unit_str,
                    "detail": (
                        f"Score/criterion `{lhs} = {rhs_core[:80]}` is NOT dimensionless: declared symbol units "
                        f"yield net dimension `{unit_str}`. Normalize by explicit reference scales (e.g., D_0, E_0) "
                        "to make the score and threshold dimensionally consistent."
                    ),
                })
    return findings


def _audit_tail_bounds_and_limits(prose_text: str) -> list[dict[str, Any]]:
    """
    Detect subtle probability / asymptotic tail-risk inversions in newly derived
    conjecture formulas:
      1. Budget cancellation (`p_inject = c / B` inside `(1 - p_inject)^B` -> independent of `B`).
      2. Inverted `ln(1 / (1 - delta))` in denominator for small failure rate `delta`
         when `exp(-k) <= delta` actually requires `k >= ln(1 / delta)`.
      3. Impossible probabilities (`p > 1` or `R_zero > 1`).
    """
    findings: list[dict[str, Any]] = []
    txt = str(prose_text or "")
    low = txt.lower()

    # 1. Tail-risk denominator inversion: B_crit = c / ln(1 / (1 - delta)) for false-negative rate delta
    m_inv = re.search(
        r"([A-Za-z0-9_]+)\s*=\s*([A-Za-z0-9_*]+)\s*/\s*ln\s*\(\s*1\s*/\s*\(\s*1\s*-\s*(delta|\u03b4)\s*\)\s*\)",
        txt,
        re.I,
    )
    if m_inv and any(k in low for k in ("false-negative", "false negative", "undetected", "exp(-", "detection rate")):
        lhs_v = m_inv.group(1)
        findings.append({
            "kind": "BOUND_LIMIT_INVERSION",
            "formula": m_inv.group(0),
            "detail": (
                f"Tail-risk limit inversion in `{m_inv.group(0)}`: for small failure tolerance delta (e.g. 0.05), "
                f"bounding undetected probability exp(-k) <= delta requires k >= ln(1/delta) (~3.00 for delta=0.05), "
                f"whereas dividing by ln(1/(1-delta)) (~delta=0.0513) inverts the scaling for `{lhs_v}`."
            ),
        })

    # 2. Budget-cancellation check: p = f / B paired with (1 - p)^B ~ exp(-f)
    if re.search(r"p_[A-Za-z0-9_]+\s*=\s*[A-Za-z0-9_*]+\s*/\s*B\b", txt) and re.search(r"\(\s*1\s*-\s*p_[A-Za-z0-9_]+\s*\)\s*\^\s*B", txt):
        if "independent of b" not in low and "cancels b" not in low and "cancels out b" not in low:
            findings.append({
                "kind": "BOUND_LIMIT_INVERSION",
                "formula": "(1 - c/B)^B ~ exp(-c)",
                "detail": (
                    "Budget-cancellation trap: setting per-step injection probability p = c / B inside (1 - p)^B "
                    "simplifies to exp(-c), canceling B completely so increasing verification budget B does NOT "
                    "lower undetected risk. Keep expected random audits k_rand = p * B >= ln(1/delta) scaling explicitly."
                ),
            })

    # 3. v101.0 Redundant constant cancellation (e.g. k_B * T_thermal / (... * E_ref) where E_ref = k_B * T_ref, or direct (k_B * T_c) / (k_B * T_h))
    _kb_indirect = bool(
        re.search(r"k_B\s*\*\s*T_[A-Za-z0-9_]+[^\n]{0,60}/\s*\([^\n]{0,60}E_ref", txt)
        and re.search(r"E_ref\s*=\s*k_B\s*\*\s*T_[A-Za-z0-9_]+", txt)
    )
    _kb_direct = bool(re.search(r"k_B\s*\*\s*T_[A-Za-z0-9_]+\s*\)?\s*/\s*\(?\s*k_B\s*\*\s*T_[A-Za-z0-9_]+", txt))
    if (_kb_indirect or _kb_direct) and "k_b cancels" not in low and "cancels out" not in low:
        findings.append({
            "kind": "REDUNDANT_CONSTANT_CANCELLATION",
            "formula": "k_B * T / (k_B * T_ref)",
            "detail": (
                "Redundant constant cancellation: substituting E_ref = k_B * T_ref into k_B * T / (... * E_ref) "
                "cancels Boltzmann's constant k_B identically, reducing the thermal factor to T / T_ref. "
                "Normalize by an actual physical dissipation/work energy scale (e.g. P_budget * tau_round) instead."
            ),
        })

    # 4. v101.0 Zero-fault limit polarity inversion (putting Byzantine fault fraction f_byz in denominator of instability score!)
    if re.search(r"=\s*\([^\n]{0,80}\)\s*/\s*\([^\n]{0,60}f_byz", txt) and re.search(r"f_byz\s*(?:->|→)\s*0[^\n]{0,160}(?:diverges|unstable|infinity)", low):
        findings.append({
            "kind": "LIMIT_POLARITY_INVERSION",
            "formula": "f_byz in denominator (f_byz -> 0 diverges as unstable)",
            "detail": (
                "Inverted zero-fault limit: placing Byzantine fault fraction f_byz in the denominator causes "
                "zero attackers (f_byz -> 0) to diverge as 'unstable'. Place fault load in the numerator (or use "
                "margin (1/3 - f_byz) in the denominator so instability diverges at the true PBFT cliff f_byz -> 1/3)."
            ),
        })

    # 5. v101.0 PBFT fault-fraction domain check (f_byz -> 0.5 violates PBFT f < 1/3!)
    if "pbft" in low and re.search(r"f_byz\s*(?:->|→|=)\s*0\.5", low) and "impossible" not in low and "violates" not in low:
        findings.append({
            "kind": "LIMIT_POLARITY_INVERSION",
            "formula": "PBFT f_byz -> 0.5",
            "detail": (
                "PBFT safety domain violation: testing f_byz = 0.5 inside a PBFT operational boundary violates "
                "the proven N >= 3f + 1 ceiling (f_byz < 1/3 = 0.3333). The true operational cliff is f_byz -> 1/3."
            ),
        })

    return findings


def _audit_congruence_divisibility_claims(prose_text: str) -> list[dict[str, Any]]:
    """
    v101.0 Deterministic Finite Counterexample Hunter for explicit divisibility claims in prose
    (e.g., claiming `(2n+3) | n(n+1)` holds for `k = 0, 1, 3 (mod 5)` with `n = 2k+1`).
    """
    findings: list[dict[str, Any]] = []
    txt = str(prose_text or "")
    low = txt.lower()
    # Pattern: explicit "(2n+3) | n(n+1)" or "4k+5" paired with "holds for k = r1, r2 ... (mod m)"
    m_div = re.search(
        r"(?:2\s*n\s*\+\s*3|4\s*k\s*\+\s*5)[^\n]{0,140}(?:holds\s+for|divisibility\s+holds\s+for)\s+k\s*(?:=|≡|\\equiv)\s*([0-9,\s]+)\s*\(?\s*mod\s*(\d+)\s*\)?",
        low,
    )
    if m_div:
        res_vals = [int(x) for x in re.findall(r"\d+", m_div.group(1))]
        mod_m = max(1, int(m_div.group(2)))
        bad_witnesses: list[str] = []
        for k in range(0, min(60, mod_m * 6)):
            if (k % mod_m) in res_vals:
                n_val = 2 * k + 1
                div_val = 2 * n_val + 3
                num_val = n_val * (n_val + 1)
                if num_val % div_val != 0:
                    bad_witnesses.append(f"k={k} (n={n_val}): {div_val} does not divide {num_val}")
                    if len(bad_witnesses) >= 3:
                        break
        if bad_witnesses:
            findings.append({
                "kind": "CONGRUENCE_DIVISIBILITY_COUNTEREXAMPLE",
                "formula": m_div.group(0)[:100],
                "detail": (
                    f"False divisibility lemma refuted by exact CPU counterexamples: "
                    f"{'; '.join(bad_witnesses)}."
                ),
            })
    elif re.search(r"(?:2\s*n\s*\+\s*3)\s*(?:\||divides)\s*n\s*\(\s*n\s*\+\s*1\s*\)[^\n]{0,60}(?:for\s+all|always)", low):
        if "false" not in low and "does not" not in low and "refuted" not in low:
            findings.append({
                "kind": "CONGRUENCE_DIVISIBILITY_COUNTEREXAMPLE",
                "formula": "(2n+3) | n(n+1) for all n",
                "detail": (
                    "False universal divisibility claim refuted by exact CPU counterexamples: "
                    "n=1: 5 does not divide 2; n=2: 7 does not divide 6."
                ),
            })
    return findings


def _audit_symbol_domain_bleed(prompt_text: str, prose_text: str) -> list[dict[str, Any]]:
    """
    Detect cross-organ terminology bleed (e.g. defining sheaf cohomology H^1 as a
    protein 'binding-pocket cavity' inside a non-proteomics prompt).
    """
    findings: list[dict[str, Any]] = []
    p_low = str(prompt_text or "").lower()
    t_low = str(prose_text or "").lower()

    prompt_is_protein = any(k in p_low for k in ("protein", "peptide", "ligand", "pdb", "foldseek", "prostt5", "binding pocket", "binding-pocket", "residue", "amino"))
    if not prompt_is_protein:
        if re.search(r"h\^1[^\n]{0,80}binding[- ]pocket\s+cavity", t_low):
            findings.append({
                "kind": "SYMBOL_DOMAIN_BLEED",
                "detail": (
                    "Symbol domain bleed: prose defined cognitive sheaf cohomology `H^1` as a "
                    "'binding-pocket cavity' (protein geometry jargon) even though this prompt is not about proteins. "
                    "Define `H^1` strictly as first Cech/simplicial cohomology obstruction on the cognitive graph."
                ),
            })
    return findings


def _audit_zero_fault_substitution_and_monotonicity(
    prose_text: str,
    *,
    skip_refuted_quotes: bool = True,
) -> list[dict[str, Any]]:
    """
    v108.0 SymPy-assisted sign-flip, zero-fault limit substitution, and monotonicity
    auditor (0.0 MB GPU VRAM). Catches two subtle prose/math bugs in newly proposed
    dimensionless indices:
      1. ZERO_FAULT_SUBSTITUTION_ERROR: e.g., stating `epsilon_thermal = 1` (or `-> 1`)
         and then claiming `(1 - epsilon_thermal) = 1` (exact value is `0`).
      2. MONOTONICITY_SIGN_FLIP: defining `Y = ... * (1 - X)` (strictly decreasing in
         positive factor `X`, verified symbolically via SymPy derivative `dY/dX < 0`)
         while prose claims `Y increases with X` (or vice versa).
    """
    findings: list[dict[str, Any]] = []
    txt = str(prose_text or "")
    if not txt.strip():
        return findings

    # 1. Explicit substitution check for `(1 - var) = claimed` after `var = val` or `var -> val`
    assign_re = re.compile(
        r"\b([A-Za-z][A-Za-z0-9_\\^{}]{0,28})\s*(?:=|->|\u2192|\\to|\\rightarrow)\s*(-?\d+(?:\.\d+)?)\b"
    )
    seen_sub: set[str] = set()
    for m_as in assign_re.finditer(txt):
        raw_var = m_as.group(1).strip()
        if raw_var.lower() in ("if", "as", "at", "in", "to", "or", "is", "by", "of", "for", "and", "the"):
            continue
        try:
            v0 = float(m_as.group(2))
        except Exception:
            continue
        window = txt[m_as.end(): min(len(txt), m_as.end() + 180)]
        esc_var = re.escape(raw_var)
        m_sub = re.search(
            rf"\(\s*1\s*[-−]\s*{esc_var}\s*\)\s*(?:=|->|\u2192|\\to|\\approx)\s*(-?\d+(?:\.\d+)?)",
            window,
        )
        if m_sub:
            try:
                claimed = float(m_sub.group(1))
            except Exception:
                continue
            exact_val = 1.0 - v0
            if abs(exact_val - claimed) > 1e-6:
                sig = f"{raw_var}|{v0}|{claimed}"
                if sig not in seen_sub:
                    seen_sub.add(sig)
                    findings.append({
                        "kind": "ZERO_FAULT_SUBSTITUTION_ERROR",
                        "formula": f"{raw_var}={v0:g} => (1 - {raw_var}) = {claimed:g}",
                        "detail": (
                            f"Exact substitution error: when `{raw_var} = {v0:g}`, "
                            f"`(1 - {raw_var}) = {exact_val:g}`, NOT `{claimed:g}`. "
                            f"Fix the limit substitution (e.g., use `1 - (1 - {raw_var})` or evaluate at `{raw_var} = 0`)."
                        ),
                    })

    # 2. Symbolic monotonicity sign-flip check on `(1 - X)` multiplicative factors
    try:
        import sympy as sp
        _has_sp = True
    except Exception:
        _has_sp = False

    # Look for explicit `(1 - X)` factors in equations (not in denominator `/ (1 - X)`)
    fac_re = re.compile(
        r"(?<!/)\s*\(\s*1\s*[-−]\s*([A-Za-z][A-Za-z0-9_]{0,20})\s*\)"
    )
    seen_mono: set[str] = set()
    low_txt = txt.lower()
    for m_fac in fac_re.finditer(txt):
        # Skip if immediately preceded by '/' with whitespace
        pre_slice = txt[max(0, m_fac.start() - 6): m_fac.start()].strip()
        if pre_slice.endswith("/"):
            continue
        x_name = m_fac.group(1).strip()
        x_low = x_name.lower()
        if len(x_low) < 2 and x_low not in ("f", "e", "p", "q", "x", "r"):
            continue
        if x_low in seen_mono:
            continue
        # Confirm derivative of (1 - x) wrt x is strictly negative via SymPy when available
        deriv_sign = -1
        if _has_sp:
            try:
                xs = sp.Symbol(x_name, real=True, positive=True)
                dval = sp.diff(1 - xs, xs)
                deriv_sign = -1 if float(dval) < 0 else 1
            except Exception:
                deriv_sign = -1
        if deriv_sign >= 0:
            continue
        # Check if prose near the equation falsely states the index increases with x_name
        ctx_start = max(0, m_fac.start() - 120)
        ctx_end = min(len(txt), m_fac.end() + 420)
        ctx_low = low_txt[ctx_start:ctx_end]
        esc_x = re.escape(x_low)
        # Match phrases like "increases with FPR", "grows with FPR", "strictly increasing in FPR",
        # "higher FPR increases the index", avoiding negated contexts like "does not increase"
        bad_inc = re.search(
            rf"(?<!not\s)(?<!never\s)\b(?:increases|grows|rises|strictly\s+increasing)\s+(?:with|in|as)\s+(?:higher\s+)?`?{esc_x}`?\b"
            rf"|\bhigher\s+`?{esc_x}`?\s+(?:increases|raises|grows)\s+(?:the\s+)?(?:index|score|stability|value)\b",
            ctx_low,
        )
        if bad_inc:
            seen_mono.add(x_low)
            findings.append({
                "kind": "MONOTONICITY_SIGN_FLIP",
                "formula": f"(1 - {x_name}) vs '{bad_inc.group(0)[:60]}'",
                "detail": (
                    f"Symbolic monotonicity sign flip (SymPy d/d{x_name} (1 - {x_name}) = -1 < 0): "
                    f"a positive multiplicative factor `(1 - {x_name})` makes the index DECREASE as `{x_name}` increases, "
                    f"contradicting prose claiming '{bad_inc.group(0).strip()}'. "
                    f"Align either the formula sign or the monotonicity statement."
                ),
            })

    # 3. v109.0 Inverse-Proportionality Sign Flip on Capacity/Redundancy/Slack Denominators
    #    Catches equations like `K* \propto 1 / H_red` (more redundancy shrinks collapse threshold!)
    inv_prop_re = re.compile(
        r"([A-Za-z][A-Za-z0-9_*\\^{}]{0,20})\s*(?:=|\\propto|propto|\u221d|~|\\sim)\s*(?:\\frac\{\s*1\s*\}\{((?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})+)\}|1\s*/\s*([A-Za-z][A-Za-z0-9_\\^{}]{0,32}))"
    )
    cap_markers = ("h_red", "h_{\\text{red}}", "h_{red}", "redundan", "slack", "capacit", "margin", "overlap", "s_c")
    for m_inv in inv_prop_re.finditer(txt):
        lhs_s = m_inv.group(1).strip()
        den_s = (m_inv.group(2) or m_inv.group(3) or "").strip()
        den_low = den_s.lower().replace(" ", "")
        if any(cm in den_low for cm in cap_markers):
            ctx_lo = max(0, m_inv.start() - 260)
            ctx_hi = min(len(txt), m_inv.end() + 260)
            ctx_w = low_txt[ctx_lo:ctx_hi]
            if any(k in ctx_w for k in ("critical", "threshold", "collapse", "tolerance", "capacity", "absorb", "coherence")):
                findings.append({
                    "kind": "INVERSE_PROPORTIONALITY_SIGN_FLIP",
                    "formula": f"{lhs_s} propto 1 / {den_s}",
                    "detail": (
                        f"Inverse-proportionality monotonicity flip (SymPy d/d({den_s}) [1/{den_s}] = -1/{den_s}^2 < 0): "
                        f"placing redundancy/slack/capacity `{den_s}` in the denominator makes the collapse threshold `{lhs_s}` "
                        f"SHRINK toward 0 as redundancy increases, inverting physical scaling (more redundancy should increase, not decrease, tolerated frustration)."
                    ),
                })

    # 4. v109.0 Threshold-Variable Conflation Check: `(1 - K / S_c)` paired with "Below S_c, Phi > 0"
    m_ratio = re.search(
        r"\(\s*1\s*[-−]\s*(?:\\frac\{\s*([A-Za-z][A-Za-z0-9_]*)\s*\}\{\s*([A-Za-z][A-Za-z0-9_{}]*)\s*\}|([A-Za-z][A-Za-z0-9_]*)\s*/\s*([A-Za-z][A-Za-z0-9_{}]*))\s*\)",
        txt,
    )
    if m_ratio:
        num_v = (m_ratio.group(1) or m_ratio.group(3) or "").strip()
        den_v = (m_ratio.group(2) or m_ratio.group(4) or "").strip().replace("{", "").replace("}", "")
        if num_v and den_v and num_v != den_v:
            post_win = txt[m_ratio.end(): min(len(txt), m_ratio.end() + 280)]
            if re.search(rf"\bbelow\s+`?\$?{re.escape(den_v)}\$?`?[^.\n]{{0,50}}>\s*0", post_win, re.I):
                if not re.search(rf"\b{re.escape(num_v)}\s*<\s*{re.escape(den_v)}", post_win, re.I):
                    findings.append({
                        "kind": "THRESHOLD_VARIABLE_CONFLATION",
                        "formula": f"(1 - {num_v}/{den_v}) vs 'Below {den_v}, > 0'",
                        "detail": (
                            f"Threshold-variable ambiguity: `(1 - {num_v}/{den_v}) > 0` holds when `{num_v} < {den_v}` "
                            f"(numerator below threshold), NOT when `{den_v}` itself is small. State `{num_v} < {den_v}` explicitly."
                        ),
                    })

    # 5. v111.0 Stability-Index Efficiency-in-Denominator Singularity Guard:
    #    Catches stability indices like `S = (...) / (eta_Carnot * ...)` which diverge to +inf as efficiency -> 0!
    stab_eta_re = re.compile(
        r"\b([Ss]|[Ii](?:_[A-Za-z0-9{}]+)?|Stability|Index)\s*=\s*(?:\\frac\{(?:[^{}]|\{[^{}]*\})+\}\{((?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})+)\}|[^=\n]{1,80}/\s*\(?([^=\n\)]{2,60})\)?)"
    )
    for m_se in stab_eta_re.finditer(txt):
        den_part = (m_se.group(2) or m_se.group(3) or "").strip()
        den_low = den_part.lower()
        if any(k in den_low for k in ("\\eta", "eta_", "eta_carnot", "eta_loss", "efficiency")):
            ctx_se = low_txt[max(0, m_se.start() - 180): min(len(txt), m_se.end() + 260)]
            if any(k in ctx_se for k in ("stability", "coupling index", "safety index", "dimensionless", "patched")):
                lhs_low = m_se.group(1).lower()
                is_repaired_lhs = any(k in lhs_low for k in ("patch", "repair", "fix", "new", "clean", "rev"))
                is_refuted_quote = bool(
                    skip_refuted_quotes
                    and (not is_repaired_lhs)
                    and any(
                        w in ctx_se
                        for w in (
                            "defective", "singular", "singularity", "diverge", "diverges",
                            "catastrophic", "flawed", "broken", "blows up", "unbounded",
                            "-> +inf", "to infinity", "approaches infinity", "mathematically invalid",
                        )
                    )
                    and any(w in ctx_se for w in ("proposed", "vendor", "contractor", "repaired", "replaced", "audit", "sorensen", "vermeulen", "lindqvist"))
                )
                if is_refuted_quote:
                    continue
                findings.append({
                    "kind": "EFFICIENCY_DENOMINATOR_SINGULARITY",
                    "formula": f"{m_se.group(1)} = (...) / ({den_part[:48]})",
                    "detail": (
                        f"Denominator singularity in stability index: placing thermal/system efficiency (`{den_part[:48]}`) "
                        f"in the denominator causes `{m_se.group(1)} -> +infinity` as efficiency approaches 0 (system failure looks infinitely stable). "
                        f"Move efficiency strictly into the NUMERATOR (e.g., multiply by `eta_thermal` or `(1 - eta_loss)` in the numerator); NEVER place `eta` or `(1 - eta_loss)` in any denominator."
                    ),
                })
        elif any(k in den_low for k in ("honest_overlap", "quorum_overlap", "margin_pbft", "pbft_margin", "honest\\_overlap")):
            ctx_se = low_txt[max(0, m_se.start() - 180): min(len(txt), m_se.end() + 260)]
            if any(k in ctx_se for k in ("stability", "coupling index", "safety index", "dimensionless", "repaired", "patched")):
                lhs_low = m_se.group(1).lower()
                is_repaired_lhs = any(k in lhs_low for k in ("patch", "repair", "fix", "new", "clean", "rev"))
                is_refuted_quote = bool(
                    skip_refuted_quotes
                    and (not is_repaired_lhs)
                    and any(w in ctx_se for w in ("defective", "singular", "singularity", "diverge", "diverges", "catastrophic", "flawed", "broken", "blows up"))
                    and any(w in ctx_se for w in ("proposed", "vendor", "contractor", "repaired", "replaced", "audit"))
                )
                if not is_refuted_quote:
                    findings.append({
                        "kind": "CAPACITY_DENOMINATOR_SINGULARITY",
                        "formula": f"{m_se.group(1)} = (...) / ({den_part[:48]})",
                        "detail": (
                            f"Consensus/capacity denominator inversion in stability index: placing `{den_part[:48]}` "
                            f"in the denominator causes `{m_se.group(1)} -> +infinity` as honest quorum overlap collapses to 0. "
                            f"Place BOTH efficiency AND honest_overlap/margin strictly in the NUMERATOR, and stress/flux/load strictly in the DENOMINATOR."
                        ),
                    })

    return findings


def audit_novel_equations_and_conjectures(
    prompt_text: str,
    prose_text: str,
) -> dict[str, Any]:
    """
    Run all 8 deterministic pure-CPU closed-loop self-audit checks on novel
    equations and conjectures invented in draft prose (`0.0 MB` GPU VRAM).
    """
    t0 = time.perf_counter()
    findings: list[dict[str, Any]] = []
    findings.extend(_audit_inline_numeric_equations(prose_text))
    findings.extend(_audit_dimensional_consistency(prose_text))
    findings.extend(_audit_tail_bounds_and_limits(prose_text))
    findings.extend(_audit_congruence_divisibility_claims(prose_text))
    findings.extend(_audit_symbol_domain_bleed(prompt_text, prose_text))
    findings.extend(
        _audit_zero_fault_substitution_and_monotonicity(
            prose_text,
            skip_refuted_quotes=(str(prompt_text or "").strip() != str(prose_text or "").strip()),
        )
    )

    note = ""
    if findings:
        bullets = "\n".join(f"- [{f['kind']}]: {f['detail']}" for f in findings[:6])
        note = (
            f"\n\n**[v108.0 Novel-Equation & Counterexample Self-Auditor]** Caught {len(findings)} self-consistency "
            f"issue(s) in newly proposed math:\n{bullets}"
        )

    return {
        "ok": len(findings) == 0,
        "findings_count": len(findings),
        "findings": findings,
        "audit_note": note,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "gpu_vram_mb": 0.0,
    }
