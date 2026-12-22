"""
SymbioteOS v36.0 Core Module: Organ 61 Deterministic Dataset Bias, Manipulation
& Unverified-Citation Boundary Auditor
===============================================================================
Runs 100% deterministically on CPU (0.0 MB GPU VRAM, pure Python stdlib).

Directly tackles human-collected dataset flaws, statistical manipulation, and
unverified neural memory citations:
  1. Benford's Law First-Digit Forensics (chi-square df=8, exact p-value via
     regularized upper gamma Q(4, chi2/2), plus Nigrini MAD threshold).
  2. Terminal-Digit Rounding / Heaping Forensics (0/5 excess chi-square test
     catching hand-fabricated or rounded human measurements).
  3. Simpson's Paradox & Subgroup Stratification Reversal Detector (catches
     manipulated headline group rates that reverse inside every subgroup).
  4. Duplicate-Row Inflation, Missingness Skew & Top-Outlier Leverage Audit.
  5. Unverified Memory Citation Boundary Guard (`audit_unverified_memory_citations`):
     Separates organ-verified math/facts from unverified literature/bound cites
     drawn from neural weight memory (e.g., `Author (2021)`, `at least N ...`).

Strictly 0 MB GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
import time
from typing import Any


_BENFORD_EXPECTED = [math.log10(1.0 + 1.0 / d) for d in range(1, 10)]


def _chi2_sf_df8(chi2: float) -> float:
    """Exact survival function P(X >= chi2) for chi-square with df=8: exp(-x) * sum_{k=0}^3 x^k / k!"""
    if chi2 <= 0.0:
        return 1.0
    x = 0.5 * float(chi2)
    s = 1.0 + x + (x * x) / 2.0 + (x * x * x) / 6.0
    return max(0.0, min(1.0, math.exp(-x) * s))


def _chi2_sf_df1(chi2: float) -> float:
    """Exact survival function P(X >= chi2) for chi-square with df=1: erfc(sqrt(chi2 / 2))."""
    if chi2 <= 0.0:
        return 1.0
    return max(0.0, min(1.0, math.erfc(math.sqrt(float(chi2) / 2.0))))


def _leading_digit(val: float) -> int | None:
    a = abs(float(val))
    if not math.isfinite(a) or a <= 0.0:
        return None
    s = f"{a:.12e}"
    ch = s[0]
    return int(ch) if "1" <= ch <= "9" else None


def _parse_dataset(raw_input: str | dict[str, Any] | list[Any]) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse CSV text, JSON list-of-dicts, JSON column-dict, or raw numeric list into uniform rows."""
    if isinstance(raw_input, dict):
        if "rows" in raw_input and isinstance(raw_input["rows"], list):
            rows = [dict(r) for r in raw_input["rows"] if isinstance(r, dict)]
            cols = list(rows[0].keys()) if rows else []
            return rows, cols
        if "values" in raw_input and isinstance(raw_input["values"], list):
            return [{"value": v} for v in raw_input["values"]], ["value"]
        # Columnar dict: {col: [v1, v2, ...]}
        list_cols = {k: v for k, v in raw_input.items() if isinstance(v, list)}
        if list_cols:
            n = max(len(v) for v in list_cols.values())
            cols = list(list_cols.keys())
            rows = [{c: (list_cols[c][i] if i < len(list_cols[c]) else None) for c in cols} for i in range(n)]
            return rows, cols
        return [raw_input], list(raw_input.keys())

    if isinstance(raw_input, list):
        if not raw_input:
            return [], []
        if isinstance(raw_input[0], dict):
            rows = [dict(r) for r in raw_input if isinstance(r, dict)]
            cols = list(rows[0].keys()) if rows else []
            return rows, cols
        return [{"value": v} for v in raw_input], ["value"]

    txt = str(raw_input or "").strip()
    if not txt:
        return [], []
    if txt.startswith(("{", "[")):
        try:
            obj = json.loads(txt)
            return _parse_dataset(obj)
        except Exception:
            pass
    # Try CSV parsing if headers or commas/tabs present
    if "\n" in txt and ("," in txt or "\t" in txt):
        delim = "\t" if ("\t" in txt.splitlines()[0] and "," not in txt.splitlines()[0]) else ","
        reader = csv.DictReader(io.StringIO(txt), delimiter=delim)
        if reader.fieldnames:
            rows = [dict(r) for r in reader]
            return rows, [str(c) for c in reader.fieldnames if c is not None]
    # Fallback: extract plain numbers from text
    nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", txt)]
    return [{"value": v} for v in nums], ["value"]


def _to_float(v: Any) -> float | None:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        f = float(v)
        return f if math.isfinite(f) else None
    s = str(v).strip().replace(",", "").replace("$", "").replace("%", "")
    if not s or s.lower() in ("na", "n/a", "null", "none", "nan", "-"):
        return None
    try:
        f = float(s)
        return f if math.isfinite(f) else None
    except ValueError:
        return None


def benford_first_digit_audit(values: list[float]) -> dict[str, Any]:
    """Deterministic Benford's Law first-digit test (chi-square df=8 + Nigrini MAD)."""
    digits = [d for v in values if (d := _leading_digit(v)) is not None]
    n = len(digits)
    if n < 20:
        return {
            "applicable": False,
            "n_nonzero": n,
            "reason": "Need >= 20 positive/nonzero numeric values for reliable Benford test.",
            "flagged": False,
        }
    # Require >= 1.2 orders of magnitude span so narrow constant columns are not false-flagged
    pos_vals = [abs(v) for v in values if abs(v) > 0 and math.isfinite(v)]
    span_decades = math.log10(max(pos_vals) / max(1e-12, min(pos_vals))) if pos_vals else 0.0
    counts = [0] * 9
    for d in digits:
        counts[d - 1] += 1
    obs_freq = [c / n for c in counts]
    chi2 = sum(((counts[i] - n * _BENFORD_EXPECTED[i]) ** 2) / max(1e-9, n * _BENFORD_EXPECTED[i]) for i in range(9))
    p_val = _chi2_sf_df8(chi2)
    mad = sum(abs(obs_freq[i] - _BENFORD_EXPECTED[i]) for i in range(9)) / 9.0
    flagged = bool(span_decades >= 1.2 and p_val < 0.01 and mad > 0.015)
    conformity = (
        "NONCONFORMING_ANOMALY" if mad > 0.015
        else ("MARGINAL" if mad > 0.012 else ("ACCEPTABLE" if mad > 0.006 else "CLOSE_CONFORMITY"))
    )
    return {
        "applicable": True,
        "n_nonzero": n,
        "span_decades": round(span_decades, 2),
        "chi2_df8": round(chi2, 3),
        "p_value": round(p_val, 6),
        "mad": round(mad, 5),
        "conformity": conformity,
        "flagged": flagged,
        "observed_pct": [round(f * 100.0, 1) for f in obs_freq],
        "expected_pct": [round(e * 100.0, 1) for e in _BENFORD_EXPECTED],
    }


def terminal_digit_heaping_audit(values: list[float]) -> dict[str, Any]:
    """Detects excess 0/5 terminal digits caused by human rounding or hand fabrication."""
    ints = [int(round(abs(v))) for v in values if math.isfinite(v) and abs(v) >= 10 and abs(v - round(v)) < 1e-6]
    n = len(ints)
    if n < 20:
        return {"applicable": False, "n_integers": n, "flagged": False}
    z5 = sum(1 for x in ints if (x % 10) in (0, 5))
    exp = 0.20 * n
    chi2 = ((z5 - exp) ** 2) / max(1e-9, exp) + (((n - z5) - 0.80 * n) ** 2) / max(1e-9, 0.80 * n)
    p_val = _chi2_sf_df1(chi2)
    frac = z5 / float(n)
    flagged = bool(frac > 0.35 and p_val < 0.01)
    return {
        "applicable": True,
        "n_integers": n,
        "zero_or_five_pct": round(frac * 100.0, 1),
        "expected_pct": 20.0,
        "chi2_df1": round(chi2, 3),
        "p_value": round(p_val, 6),
        "flagged": flagged,
    }


def simpsons_paradox_audit(rows: list[dict[str, Any]], cols: list[str]) -> dict[str, Any]:
    """
    Detect Simpson's Paradox automatically on tabular datasets containing:
      - a binary/categorical `group` column (2 distinct values, e.g. A vs B / Treated vs Control),
      - a stratification `subgroup` / `stratum` column (2..8 distinct values),
      - and a numeric `outcome` (0/1 or continuous rate) column.
    """
    if len(rows) < 6 or len(cols) < 3:
        return {"checked": False, "paradox_detected": False, "details": []}

    # Classify columns
    num_cols: list[str] = []
    cat_cols: list[str] = []
    for c in cols:
        vals = [r.get(c) for r in rows]
        floats = [_to_float(v) for v in vals]
        valid_f = [f for f in floats if f is not None]
        uniq_str = {str(v).strip() for v in vals if v is not None and str(v).strip() != ""}
        if len(valid_f) >= max(4, int(0.8 * len(rows))):
            num_cols.append(c)
        elif 2 <= len(uniq_str) <= 8:
            cat_cols.append(c)

    if len(cat_cols) < 2 or not num_cols:
        return {"checked": False, "paradox_detected": False, "details": []}

    paradoxes: list[dict[str, Any]] = []
    for g_col in cat_cols:
        g_vals = sorted({str(r.get(g_col)).strip() for r in rows if r.get(g_col) is not None and str(r.get(g_col)).strip()})
        if len(g_vals) != 2:
            continue
        g0, g1 = g_vals[0], g_vals[1]
        for s_col in cat_cols:
            if s_col == g_col:
                continue
            strata = sorted({str(r.get(s_col)).strip() for r in rows if r.get(s_col) is not None and str(r.get(s_col)).strip()})
            if len(strata) < 2:
                continue
            for y_col in num_cols:
                a0 = [f for r in rows if str(r.get(g_col)).strip() == g0 and (f := _to_float(r.get(y_col))) is not None]
                a1 = [f for r in rows if str(r.get(g_col)).strip() == g1 and (f := _to_float(r.get(y_col))) is not None]
                if len(a0) < 2 or len(a1) < 2:
                    continue
                agg_diff = (sum(a0) / len(a0)) - (sum(a1) / len(a1))
                if abs(agg_diff) < 1e-6:
                    continue
                agg_sign = 1 if agg_diff > 0 else -1

                sub_signs: list[int] = []
                sub_summary: dict[str, dict[str, float]] = {}
                for st in strata:
                    s0 = [f for r in rows if str(r.get(g_col)).strip() == g0 and str(r.get(s_col)).strip() == st and (f := _to_float(r.get(y_col))) is not None]
                    s1 = [f for r in rows if str(r.get(g_col)).strip() == g1 and str(r.get(s_col)).strip() == st and (f := _to_float(r.get(y_col))) is not None]
                    if not s0 or not s1:
                        continue
                    m0 = sum(s0) / len(s0)
                    m1 = sum(s1) / len(s1)
                    if abs(m0 - m1) > 1e-6:
                        sub_signs.append(1 if (m0 - m1) > 0 else -1)
                        sub_summary[st] = {g0: round(m0, 4), g1: round(m1, 4)}

                if len(sub_signs) >= 2 and all(sg == -agg_sign for sg in sub_signs):
                    paradoxes.append({
                        "group_col": g_col,
                        "stratum_col": s_col,
                        "outcome_col": y_col,
                        "aggregate_means": {g0: round(sum(a0) / len(a0), 4), g1: round(sum(a1) / len(a1), 4)},
                        "subgroup_means": sub_summary,
                        "summary": f"Simpson's Paradox on `{y_col}`: aggregate favors {g0 if agg_sign > 0 else g1}, but EVERY subgroup in `{s_col}` favors {g1 if agg_sign > 0 else g0}!",
                    })

    return {
        "checked": True,
        "paradox_detected": len(paradoxes) > 0,
        "count": len(paradoxes),
        "details": paradoxes[:5],
    }


def audit_dataset_integrity(
    raw_input: str | dict[str, Any] | list[Any],
    *,
    dataset_name: str = "uploaded_dataset",
) -> dict[str, Any]:
    """
    Organ 61 full deterministic dataset bias, manipulation & quality audit (0 MB VRAM).
    Returns exact statistical receipts, integrity verdict, and Organ38 chart spec.
    """
    t0 = time.perf_counter()
    rows, cols = _parse_dataset(raw_input)
    n_rows = len(rows)
    if n_rows == 0:
        return {
            "ok": False,
            "organ": "Organ61_DataBiasAudit",
            "verifier_status": "EXEC_FAIL",
            "exact_value": "EMPTY_DATASET",
            "summary": "Organ 61 could not parse any tabular or numeric rows from the input.",
        }

    # 1. Duplicate-row inflation & missingness skew
    seen_rows: set[str] = set()
    dup_count = 0
    missing_cells = 0
    total_cells = max(1, n_rows * max(1, len(cols)))
    for r in rows:
        key = json.dumps(r, sort_keys=True, default=str)
        if key in seen_rows:
            dup_count += 1
        else:
            seen_rows.add(key)
        for c in cols:
            v = r.get(c)
            if v is None or str(v).strip() == "" or str(v).strip().lower() in ("na", "n/a", "null", "none", "nan"):
                missing_cells += 1

    dup_pct = round((dup_count / float(n_rows)) * 100.0, 2)
    miss_pct = round((missing_cells / float(total_cells)) * 100.0, 2)

    # 2. Pick primary numeric column(s) for Benford, heaping, & outlier leverage
    best_col = None
    best_vals: list[float] = []
    for c in cols:
        vals = [f for r in rows if (f := _to_float(r.get(c))) is not None]
        if len(vals) > len(best_vals):
            best_vals = vals
            best_col = c

    benford = benford_first_digit_audit(best_vals) if best_vals else {"applicable": False, "flagged": False}
    heaping = terminal_digit_heaping_audit(best_vals) if best_vals else {"applicable": False, "flagged": False}
    simpson = simpsons_paradox_audit(rows, cols)

    # 3. Top-1 outlier leverage & Tukey IQR fence
    outlier_count = 0
    top1_leverage_pct = 0.0
    if len(best_vals) >= 6:
        sv = sorted(best_vals)
        q1 = sv[len(sv) // 4]
        q3 = sv[(3 * len(sv)) // 4]
        iqr = max(1e-9, q3 - q1)
        lo_f, hi_f = q1 - 3.0 * iqr, q3 + 3.0 * iqr
        outlier_count = sum(1 for v in sv if v < lo_f or v > hi_f)
        tot_abs = sum(abs(v) for v in sv)
        if tot_abs > 1e-9:
            top1_leverage_pct = round((max(abs(v) for v in sv) / tot_abs) * 100.0, 2)

    flags: list[str] = []
    if benford.get("flagged"):
        flags.append(f"BENFORD_ANOMALY(p={benford['p_value']}, MAD={benford['mad']})")
    if heaping.get("flagged"):
        flags.append(f"DIGIT_HEAPING({heaping['zero_or_five_pct']}% end in 0/5, p={heaping['p_value']})")
    if simpson.get("paradox_detected"):
        flags.append(f"SIMPSONS_PARADOX({simpson['count']} reversal)")
    if dup_pct >= 15.0 and n_rows >= 10:
        flags.append(f"DUPLICATE_INFLATION({dup_pct}% exact dups)")
    if miss_pct >= 20.0:
        flags.append(f"HIGH_MISSINGNESS({miss_pct}% missing)")
    if top1_leverage_pct >= 35.0 and len(best_vals) >= 15:
        flags.append(f"EXTREME_OUTLIER_LEVERAGE(top1={top1_leverage_pct}% of sum)")

    if any(k in f for f in flags for k in ("BENFORD_ANOMALY", "SIMPSONS_PARADOX", "DIGIT_HEAPING")):
        verdict = "MANIPULATION_OR_PARADOX_FLAG"
    elif flags:
        verdict = "CAUTION_DATA_BIAS"
    else:
        verdict = "CLEAN_INTEGRITY"

    chart_spec = None
    if benford.get("applicable"):
        chart_spec = {
            "type": "grouped_bar",
            "title": f"Organ 61 Benford First-Digit Audit: {dataset_name[:34]}",
            "labels": [str(d) for d in range(1, 10)],
            "series": [
                {"name": "Observed %", "values": benford["observed_pct"]},
                {"name": "Benford %", "values": benford["expected_pct"]},
            ],
        }

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    audit_body = {
        "dataset_name": dataset_name,
        "rows": n_rows,
        "cols": cols[:12],
        "primary_numeric_col": best_col,
        "verdict": verdict,
        "flags": flags,
        "duplicate_pct": dup_pct,
        "missing_pct": miss_pct,
        "outlier_extreme_count": outlier_count,
        "top1_leverage_pct": top1_leverage_pct,
        "benford": benford,
        "digit_heaping": heaping,
        "simpsons_paradox": simpson,
        "elapsed_ms": elapsed_ms,
        "gpu_vram_mb": 0.0,
    }
    sha = hashlib.sha256(json.dumps(audit_body, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()[:16]
    audit_body["audit_sha256"] = sha
    exact_val = f"{verdict} | rows={n_rows} | flags={len(flags)} | SHA:{sha}"
    summary = (
        f"Organ 61 Deterministic Dataset Audit ({dataset_name}, {n_rows} rows, {elapsed_ms}ms, 0 MB VRAM): "
        f"Verdict={verdict}. Flags={', '.join(flags) if flags else 'NONE'}. "
        f"Duplicates={dup_pct}%, Missing={miss_pct}%, Top-1 leverage={top1_leverage_pct}%. "
        + (f"Benford p={benford['p_value']} (MAD={benford['mad']}). " if benford.get("applicable") else "")
        + (f"{simpson['details'][0]['summary']}" if simpson.get("paradox_detected") else "")
    ).strip()

    return {
        "ok": True,
        "organ": "Organ61_DataBiasAudit",
        "verifier_status": "EXACT_VERIFIED",
        "exact_value": exact_val,
        "summary": summary,
        "audit": audit_body,
        "chart_spec": chart_spec,
    }


# ---------------------------------------------------------------------------
# Unverified Memory Citation Boundary Guard
# ---------------------------------------------------------------------------

_AUTHOR_YEAR_RE = re.compile(
    r"\b([A-Z][a-z]{2,20}(?:\s+(?:and|&)\s+[A-Z][a-z]{2,20}|\s+et\s+al\.)?)\s*\((1[6-9]\d{2}|20[0-2]\d)\)"
)
_BOUND_CITE_RE = re.compile(
    r"\b(?:current record|known lower bound|proved\s+that|exceed(?:s)?\s+10\^\d+|at least\s+\d+\s+(?:distinct\s+)?prime\s+factors?)\b",
    re.I,
)


def audit_unverified_memory_citations(
    prose: str,
    *,
    has_provenance_source: bool = False,
) -> dict[str, Any]:
    """
    Flags specific published-literature attributions or record-bound claims drawn
    solely from neural weight memory (zero organ receipt, zero local source doc)
    so users always see the exact boundary between verified computation and memory.
    """
    txt = str(prose or "")
    if not txt or has_provenance_source:
        return {"unverified_cites_count": 0, "citations": [], "boundary_note": ""}

    cites: list[str] = []
    for m in _AUTHOR_YEAR_RE.finditer(txt):
        item = f"{m.group(1)} ({m.group(2)})"
        if item not in cites:
            cites.append(item)
    for m in _BOUND_CITE_RE.finditer(txt):
        span = m.group(0).strip()
        if span not in cites:
            cites.append(span)

    cites = cites[:6]
    note = (
        f"Literature/record references drawn from neural weight memory (not organ-verified): {', '.join(cites[:4])}."
        if cites
        else ""
    )
    return {
        "unverified_cites_count": len(cites),
        "citations": cites,
        "boundary_note": note,
    }


class Organ61DataBiasAuditor:
    """Stateful wrapper tracking Organ 61 dataset & citation boundary audits."""

    def __init__(self) -> None:
        self.audits_run: int = 0
        self.manipulations_flagged: int = 0
        self.citation_boundaries_flagged: int = 0
        self.last_audit: dict[str, Any] = {}

    def run_audit(self, raw_input: str | dict[str, Any] | list[Any], *, dataset_name: str = "dataset") -> dict[str, Any]:
        res = audit_dataset_integrity(raw_input, dataset_name=dataset_name)
        self.audits_run += 1
        if res.get("ok"):
            if res["audit"]["verdict"] == "MANIPULATION_OR_PARADOX_FLAG":
                self.manipulations_flagged += 1
            self.last_audit = res["audit"]
        return res

    def check_prose_citations(self, prose: str, *, has_provenance_source: bool = False) -> dict[str, Any]:
        rep = audit_unverified_memory_citations(prose, has_provenance_source=has_provenance_source)
        if rep["unverified_cites_count"] > 0:
            self.citation_boundaries_flagged += 1
        return rep

    def snapshot(self) -> dict[str, Any]:
        return {
            "organ": "Organ61_DataBiasAudit",
            "audits_run": self.audits_run,
            "manipulations_flagged": self.manipulations_flagged,
            "citation_boundaries_flagged": self.citation_boundaries_flagged,
            "last_verdict": self.last_audit.get("verdict") if self.last_audit else "READY",
            "last_audit": dict(self.last_audit) if self.last_audit else None,
            "gpu_vram_mb": 0.0,
        }

    def render_organ_receipt(self) -> dict[str, Any]:
        sn = self.snapshot()
        val = f"audits={sn['audits_run']} | flagged={sn['manipulations_flagged']} | cite_guards={sn['citation_boundaries_flagged']} | last={sn['last_verdict']}"
        return {
            "organ": "Organ61_DataBiasAudit",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": val,
            "summary": f"Organ 61 Deterministic Dataset Bias & Unverified Citation Auditor (0 MB GPU VRAM): {val}.",
        }
