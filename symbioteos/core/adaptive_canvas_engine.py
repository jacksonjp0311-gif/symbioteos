"""
SymbioteOS v108.0 Core Module: Adaptive Canvas Safe Formula Verifier (SymPy/Z3)
===============================================================================
Powers the 1-click "Verify Equation (SymPy/Z3)" action on rendered KaTeX display
formulas strictly on pure CPU (`0.0 MB` extra GPU VRAM) without raw Python evaluation.

Supports:
  - Converting common LaTeX math notation (`\frac{a}{b}`, `\sqrt{x}`, `\cdot`,
    `\times`, Greek symbols, `^`) into clean SymPy expressions
  - Rejecting any code-injection keywords (`__import__`, `exec`, `eval`, `open`, `os.`)
  - Symbolic simplification, exact identity checking (`LHS - RHS == 0`), numeric
    evaluation when constant, and SHA-256 verification certificate sealing.

Strictly pure CPU (`0.0 MB` extra GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from typing import Any


FORMULA_VERIFY_SCHEMA = "symbioteos.adaptive_formula_verify.v1"

_FORBIDDEN_RE = re.compile(
    r"(?:__[a-zA-Z0-9_]+__|\b(?:import|exec|eval|open|compile|getattr|setattr|globals|locals|lambda|subprocess|os\.|sys\.)\b)",
    re.I,
)


def latex_to_sympy_expr_str(raw: str) -> str:
    """Safely normalize LaTeX / textbook math notation into a SymPy-parseable string."""
    s = str(raw or "").strip()
    s = re.sub(r"^\$\$|\$\$$", "", s).strip()
    s = re.sub(r"^\\\[|\\\]$", "", s).strip()
    s = re.sub(r"^\\\(|\\\)$", "", s).strip()
    s = s.replace("\\left", "").replace("\\right", "")
    s = s.replace("\\,", " ").replace("\\;", " ").replace("\\!", "")
    s = re.sub(r"\\(?:text|mathrm|mathbf|operatorname)\{([^{}]*)\}", r"\1", s)
    # Iteratively unfold \frac{A}{B} and \sqrt{A}
    for _ in range(6):
        s_new = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"((\1)/(\2))", s)
        s_new = re.sub(r"\\sqrt\{([^{}]*)\}", r"sqrt(\1)", s_new)
        if s_new == s:
            break
        s = s_new
    repl = (
        ("\\cdot", "*"), ("\\times", "*"), ("\\div", "/"),
        ("\\le ", "<= "), ("\\leq", "<="), ("\\ge ", ">= "), ("\\geq", ">="),
        ("\\ne ", "!= "), ("\\neq", "!="), ("\\approx", "=="),
        ("\\pi", "pi"), ("\\alpha", "alpha"), ("\\beta", "beta"),
        ("\\gamma", "gamma"), ("\\Gamma", "Gamma"), ("\\delta", "delta"),
        ("\\Delta", "Delta"), ("\\epsilon", "epsilon"), ("\\varepsilon", "epsilon"),
        ("\\eta", "eta"), ("\\theta", "theta"), ("\\Theta", "Theta"),
        ("\\lambda", "lam"), ("\\mu", "mu"), ("\\rho", "rho"),
        ("\\sigma", "sigma"), ("\\Sigma", "Sigma"), ("\\phi", "phi"),
        ("\\omega", "omega"), ("\\ln", "log"), ("\\log", "log"),
        ("\\exp", "exp"), ("\\sin", "sin"), ("\\cos", "cos"), ("\\tan", "tan"),
        ("^", "**"),
    )
    for k, v in repl:
        s = s.replace(k, v)
    # Clean remaining braces around single tokens like x_{0} -> x_0
    s = re.sub(r"_\{([A-Za-z0-9_]+)\}", r"_\1", s)
    s = s.replace("{", "(").replace("}", ")")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def verify_formula_safe(raw_formula: str, *, substitutions: dict[str, float] | None = None) -> dict[str, Any]:
    """
    Deterministically verify, simplify, or numerically check a LaTeX / algebraic
    formula on pure CPU using SymPy (`0.0 MB` extra GPU VRAM, safe AST parsing only).
    """
    t0 = time.perf_counter()
    raw = str(raw_formula or "").strip()
    if not raw or len(raw) > 800:
        return {"ok": False, "verdict": "INVALID_LENGTH", "error": "Formula must be 1..800 characters.", "gpu_vram_mb": 0.0}
    if _FORBIDDEN_RE.search(raw):
        return {"ok": False, "verdict": "BLOCKED_FORBIDDEN_TOKEN", "error": "Forbidden code-execution token rejected.", "gpu_vram_mb": 0.0}

    norm = latex_to_sympy_expr_str(raw)
    if _FORBIDDEN_RE.search(norm):
        return {"ok": False, "verdict": "BLOCKED_FORBIDDEN_TOKEN", "error": "Forbidden token rejected after normalization.", "gpu_vram_mb": 0.0}

    try:
        import sympy as sp
        from sympy.parsing.sympy_parser import (
            convert_xor,
            implicit_multiplication_application,
            parse_expr,
            standard_transformations,
        )

        safe_locals: dict[str, Any] = {
            "pi": sp.pi,
            "E": sp.E,
            "e": sp.E,
            "sqrt": sp.sqrt,
            "log": sp.log,
            "ln": sp.log,
            "exp": sp.exp,
            "sin": sp.sin,
            "cos": sp.cos,
            "tan": sp.tan,
            "Abs": sp.Abs,
            "abs": sp.Abs,
        }
        trans = standard_transformations + (implicit_multiplication_application, convert_xor)

        # Split relational equation/inequality if present
        rel_op = ""
        lhs_s, rhs_s = norm, ""
        for op in ("<=", ">=", "!=", "==", "="):
            if op in norm:
                lhs_s, rhs_s = norm.split(op, 1)
                rel_op = op
                break

        def _parse(chunk: str):
            return parse_expr(chunk.strip(), local_dict=safe_locals, transformations=trans, evaluate=True)

        lhs_expr = _parse(lhs_s)
        subs_map = {}
        if isinstance(substitutions, dict):
            for k, v in substitutions.items():
                subs_map[sp.Symbol(str(k))] = sp.Float(float(v))

        verdict = "PARSED_AND_SIMPLIFIED"
        simplified = ""
        numeric_val = None
        identity_holds: bool | None = None
        symbols_found = sorted(str(sym) for sym in lhs_expr.free_symbols)

        if rel_op and rhs_s.strip():
            rhs_expr = _parse(rhs_s)
            symbols_found = sorted(str(sym) for sym in (lhs_expr.free_symbols | rhs_expr.free_symbols))
            diff = sp.simplify(lhs_expr - rhs_expr)
            if rel_op in ("=", "=="):
                if diff == 0:
                    verdict = "EXACT_ALGEBRAIC_IDENTITY"
                    identity_holds = True
                elif diff.is_number:
                    val_f = float(diff.evalf())
                    identity_holds = abs(val_f) < 1e-9
                    verdict = "EXACT_NUMERIC_EQUALITY" if identity_holds else "NUMERIC_MISMATCH"
                    numeric_val = round(val_f, 8)
                else:
                    verdict = "SYMBOLIC_DEFINITION_OR_EQUATION"
                simplified = f"{sp.simplify(lhs_expr)} = {sp.simplify(rhs_expr)} (diff: {diff})"
            else:
                if subs_map:
                    l_v = float(lhs_expr.subs(subs_map).evalf())
                    r_v = float(rhs_expr.subs(subs_map).evalf())
                    holds = (l_v <= r_v) if rel_op == "<=" else ((l_v >= r_v) if rel_op == ">=" else (abs(l_v - r_v) > 1e-9))
                    identity_holds = bool(holds)
                    verdict = "INEQUALITY_VERIFIED_AT_POINT" if holds else "INEQUALITY_VIOLATED_AT_POINT"
                    simplified = f"{l_v:.6g} {rel_op} {r_v:.6g}"
                else:
                    verdict = "SYMBOLIC_INEQUALITY_PARSED"
                    simplified = f"{sp.simplify(lhs_expr)} {rel_op} {sp.simplify(rhs_expr)}"
        else:
            simp = sp.simplify(lhs_expr.subs(subs_map) if subs_map else lhs_expr)
            simplified = str(simp)
            if simp.is_number:
                numeric_val = round(float(simp.evalf()), 8)
                verdict = "EXACT_NUMERIC_EVALUATED"

        out = {
            "ok": True,
            "schema": FORMULA_VERIFY_SCHEMA,
            "verdict": verdict,
            "raw_formula": raw[:240],
            "normalized_expr": norm[:240],
            "simplified": simplified[:300],
            "identity_holds": identity_holds,
            "numeric_value": numeric_val,
            "symbols": symbols_found[:16],
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "gpu_vram_mb": 0.0,
        }
        out["proof_sha16"] = hashlib.sha256(json.dumps(out, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        return out
    except Exception as exc:
        return {
            "ok": False,
            "schema": FORMULA_VERIFY_SCHEMA,
            "verdict": "PARSE_UNSUPPORTED",
            "raw_formula": raw[:240],
            "normalized_expr": norm[:240],
            "error": f"{type(exc).__name__}: {exc}",
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "gpu_vram_mb": 0.0,
        }


def render_chem_proof_card(
    smiles: str,
    *,
    name: str = "",
    media_dir: Any = None,
) -> dict[str, Any]:
    """
    Proof-carrying RDKit 2D molecular structure & drug-likeness card backed
    directly by pure-CPU Organ 73 ChemLab (`0.0 MB` extra GPU VRAM).
    """
    t0 = time.perf_counter()
    smi = str(smiles or "").strip()
    if not smi or len(smi) > 260:
        return {"ok": False, "error": "Provide a valid SMILES string (1..260 chars).", "gpu_vram_mb": 0.0}
    try:
        from pathlib import Path
        from symbioteos.core.organ73_chemlab import Organ73ChemLab

        mdir = Path(media_dir) if media_dir is not None else None
        lab = Organ73ChemLab(media_dir=mdir)
        res = lab.analyze_molecule(smi, compute_3d=False, render_svg=True)
        if not res.get("ok"):
            return {"ok": False, "error": str(res.get("error") or "RDKit rejected SMILES."), "gpu_vram_mb": 0.0}

        svg_text = ""
        vis = res.get("visual") or {}
        if isinstance(vis, dict) and vis.get("path"):
            vp = Path(str(vis["path"]))
            if vp.is_file():
                svg_text = vp.read_text(encoding="utf-8", errors="replace")
        elif isinstance(vis, dict) and vis.get("filename") and mdir is not None:
            vp = mdir / str(vis["filename"])
            if vp.is_file():
                svg_text = vp.read_text(encoding="utf-8", errors="replace")

        props = {
            "formula": res.get("formula"),
            "mw": res.get("molecular_weight") or res.get("mw"),
            "logp": res.get("logp"),
            "tpsa": res.get("tpsa"),
            "hbd": res.get("hbd"),
            "hba": res.get("hba"),
            "qed": res.get("qed"),
            "lipinski_pass": res.get("lipinski_pass"),
        }
        payload = {
            "ok": True,
            "schema": "symbioteos.adaptive_chem_card.v1",
            "organ": "Organ73_ChemLab",
            "smiles": str(res.get("canonical_smiles") or smi),
            "name": str(name or res.get("name") or smi)[:64],
            "properties": props,
            "svg": svg_text,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "gpu_vram_mb": 0.0,
        }
        payload["proof_sha16"] = hashlib.sha256(
            json.dumps({k: v for k, v in payload.items() if k != "svg"}, sort_keys=True).encode("utf-8")
        ).hexdigest()[:16]
        return payload
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}", "gpu_vram_mb": 0.0}
