"""
SymbioteOS v112.0 Core Module: Multi-Hypothesis Falsification Tournament & Residual Abduction
=============================================================================================
Pure-CPU (`0.0 MB` extra GPU VRAM), zero-dynamic-eval test-time verification engine
that evaluates `K` orthogonal candidate hypotheses/derivations against deterministic
scientific falsifiers before choosing a survivor or triggering residual-driven abduction:

  Orthogonal Prior Framing (breaks single-mode error correlation per CORRELATED_VOTING_FLOOR):
    1. `conservative_physical_bound` : Strictly bounded by conservation laws & hard Z3 limits
    2. `cross_domain_isomorphism`    : Bridges empirical DB invariants across domains explicitly
    3. `adversarial_edge_case`       : Stress-tests boundary limits, zero-fault limits & failure modes

  5 Deterministic Pure-CPU Falsification Gates per Candidate:
    1. Novel-Equation Auditor (decimal math, dimensional check, SymPy monotonicity, denominator guard)
    2. Organ 47 Prose-Citation Non-Fabrication Guard (full-name + single-surname `et al.`)
    3. Receipt Polarity & Premise Reversal Guard (`audit_premise_polarity_and_comparisons`)
    4. SHA-256 Receipt Integrity & Grounding Audit (`HostilePeerReviewCouncil`)
    5. Epistemic Boundary Hygiene (explicit separation of bounds/screens/hypotheses, zero AI dashes)

  When ALL `K` candidates fail at least one gate, `build_abductive_repair_prompt()` constructs
  a structured Residual Matrix showing why every candidate failed so a single targeted
  abductive pass resolves every violated invariant simultaneously.

Strictly pure CPU (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from typing import Any

from symbioteos.core.novel_equation_auditor import audit_novel_equations_and_conjectures
from symbioteos.core.organ47_input_injection_guard import ProseCitationNonFabricationGuard
from symbioteos.core.hostile_peer_review import HostilePeerReviewCouncil
from symbioteos.core.recursive_agent_engine import audit_premise_polarity_and_comparisons

TOURNAMENT_SCHEMA = "symbioteos.hypothesis_tournament.v1"

ORTHOGONAL_PRIORS: tuple[dict[str, str], ...] = (
    {
        "prior_id": "conservative_physical_bound",
        "label": "Conservative Physical & Formal Bound",
        "directive": "Prioritize conservation laws, Z3 hard bounds, dimensional consistency, and strict non-overclaiming.",
    },
    {
        "prior_id": "cross_domain_isomorphism",
        "label": "Cross-Domain Structural Isomorphism",
        "directive": "Synthesize coupled invariants across empirical tables while explicitly flagging where analogies break.",
    },
    {
        "prior_id": "adversarial_edge_case",
        "label": "Adversarial Edge-Case & Boundary Stress",
        "directive": "Attack every vendor claim, check zero-fault / infinite-fault limits, and surface worst-case failure modes.",
    },
)


@dataclass(frozen=True)
class CandidateHypothesis:
    candidate_id: str
    prior_id: str
    text: str


def evaluate_candidate_falsification(
    *,
    prompt_text: str,
    candidate: CandidateHypothesis,
    receipts: list[dict[str, Any]] | None = None,
    rag_text: str = "",
) -> dict[str, Any]:
    """Run all 5 deterministic pure-CPU falsification gates on a single candidate hypothesis."""
    recs = list(receipts or [])
    txt = str(candidate.text or "")
    residuals: list[dict[str, Any]] = []

    # Gate 1: Novel-Equation, Dimensional, Sign-Flip & Denominator Singularity Auditor
    eq_aud = audit_novel_equations_and_conjectures(prompt_text, txt)
    for f in (eq_aud.get("findings") or []):
        residuals.append({
            "gate": "NOVEL_EQUATION_AUDITOR",
            "severity": "CRITICAL",
            "kind": str(f.get("kind") or "EQUATION_ERROR"),
            "detail": str(f.get("detail") or ""),
        })

    # Gate 2: Organ 47 Prose-Citation Non-Fabrication Guard
    cite_aud = ProseCitationNonFabricationGuard.scan_prose_citations(
        txt, prompt_text=prompt_text, rag_text=rag_text,
    )
    if cite_aud.get("flagged"):
        residuals.append({
            "gate": "ORGAN47_CITATION_GUARD",
            "severity": "HIGH",
            "kind": "UNGROUNDED_CITATION",
            "detail": f"Ungrounded researcher citation(s): {', '.join(cite_aud.get('flagged_names') or [])}",
        })

    # Gate 3: Premise Polarity & Numeric Comparison Reversal Guard
    pol_aud = audit_premise_polarity_and_comparisons(prompt_text, txt, recs)
    for f in (pol_aud.get("findings") or []):
        residuals.append({
            "gate": "POLARITY_GUARD",
            "severity": "CRITICAL",
            "kind": str(f.get("kind") or "POLARITY_REVERSAL"),
            "detail": str(f.get("detail") or ""),
        })

    # Gate 4: Hostile Peer Review SHA & Receipt Grounding Audit
    peer_aud = HostilePeerReviewCouncil.audit_against_receipts(txt, recs)
    for f in (peer_aud.get("findings") or []):
        residuals.append({
            "gate": "RECEIPT_PEER_REVIEW",
            "severity": "CRITICAL",
            "kind": str(f.get("kind") or "RECEIPT_MISMATCH"),
            "detail": str(f.get("detail") or f.get("message") or ""),
        })

    # Gate 5: Epistemic Boundary Hygiene & Zero AI Dashes
    _ai_dash_tokens = (chr(0x2014), chr(0x2013), "&" + "mdash;", "&" + "ndash;")
    has_ai_dash = any(ch in txt for ch in _ai_dash_tokens)
    if has_ai_dash:
        residuals.append({
            "gate": "STYLE_HYGIENE",
            "severity": "LOW",
            "kind": "AI_DASH_DETECTED",
            "detail": "Candidate emitted forbidden em/en dash characters.",
        })
    low = txt.lower()
    has_epistemic_sep = any(
        tok in low
        for tok in ("proven_bound", "local_db_screen", "cpu_simulation", "open_hypothesis", "wet-lab", "unverified", "epistemic")
    )

    crit_cnt = sum(1 for r in residuals if r["severity"] == "CRITICAL")
    high_cnt = sum(1 for r in residuals if r["severity"] == "HIGH")
    low_cnt = sum(1 for r in residuals if r["severity"] == "LOW")
    score = 100.0 - (30.0 * crit_cnt) - (18.0 * high_cnt) - (4.0 * low_cnt)
    if has_epistemic_sep:
        score = min(100.0, score + 3.0)
    score = round(max(0.0, min(100.0, score)), 2)

    return {
        "candidate_id": candidate.candidate_id,
        "prior_id": candidate.prior_id,
        "survived_clean": (crit_cnt == 0 and high_cnt == 0),
        "survival_score": score,
        "critical_residuals": crit_cnt,
        "high_residuals": high_cnt,
        "residuals_total": len(residuals),
        "residuals": residuals,
        "has_epistemic_boundary": has_epistemic_sep,
        "chars": len(txt),
    }


def build_abductive_repair_prompt(
    *,
    prompt_text: str,
    evaluations: list[dict[str, Any]],
    receipts: list[dict[str, Any]] | None = None,
) -> str:
    """
    Construct a Residual-Driven Abduction prompt when all K tournament candidates
    fail at least one falsifier, summarizing every violated invariant explicitly.
    """
    lines = [
        "[RESIDUAL-DRIVEN ABDUCTION SYNTHESIS (ALL K CANDIDATES HIT FALSIFICATION RESIDUALS)]",
        f"Goal: {str(prompt_text or '')[:320]}",
        "Structured Failure Residual Matrix:",
    ]
    for ev in evaluations:
        res_str = "; ".join(
            f"[{r['kind']}] {r['detail'][:140]}" for r in (ev.get("residuals") or [])[:4]
        ) or "none"
        lines.append(
            f"  - {ev['candidate_id']} ({ev['prior_id']}, score={ev['survival_score']}): {res_str}"
        )
    if receipts:
        lines.append(f"Verified Receipts Available: {len(receipts)} (strictly ground all claims & SHAs in these receipts).")
    lines.append(
        "Synthesize ONE unified hypothesis/derivation that eliminates EVERY residual above simultaneously, "
        "preserves exact dimensional consistency and finite zero-fault limits, cites zero ungrounded authors, "
        "and clearly separates [PROVEN_BOUND], [LOCAL_DB_SCREEN], [CPU_SIMULATION], and [OPEN_HYPOTHESIS]."
    )
    return "\n".join(lines)


def run_hypothesis_tournament(
    *,
    prompt_text: str,
    candidates: list[dict[str, str] | CandidateHypothesis],
    receipts: list[dict[str, Any]] | None = None,
    rag_text: str = "",
) -> dict[str, Any]:
    """
    Execute the K-candidate deterministic falsification tournament (`0.0 MB` GPU VRAM).
    Returns winner selection, full per-candidate residual scorecard, abduction trigger flag,
    and a SHA-256 tournament certificate.
    """
    t0 = time.perf_counter()
    parsed: list[CandidateHypothesis] = []
    for idx, c in enumerate(candidates or []):
        if isinstance(c, CandidateHypothesis):
            parsed.append(c)
        elif isinstance(c, dict):
            parsed.append(CandidateHypothesis(
                candidate_id=str(c.get("candidate_id") or f"H{idx + 1}"),
                prior_id=str(c.get("prior_id") or ORTHOGONAL_PRIORS[idx % len(ORTHOGONAL_PRIORS)]["prior_id"]),
                text=str(c.get("text") or ""),
            ))

    evals = [
        evaluate_candidate_falsification(
            prompt_text=prompt_text,
            candidate=cand,
            receipts=receipts,
            rag_text=rag_text,
        )
        for cand in parsed
    ]
    ranked = sorted(
        evals,
        key=lambda e: (1 if e["survived_clean"] else 0, e["survival_score"], 1 if e["has_epistemic_boundary"] else 0),
        reverse=True,
    )
    winner = ranked[0] if ranked else None
    all_failed = bool(ranked and not any(e["survived_clean"] for e in ranked))
    abduction_prompt = (
        build_abductive_repair_prompt(prompt_text=prompt_text, evaluations=ranked, receipts=receipts)
        if all_failed
        else ""
    )

    body = {
        "ok": True,
        "schema": TOURNAMENT_SCHEMA,
        "candidates_tested": len(parsed),
        "clean_survivors": sum(1 for e in ranked if e["survived_clean"]),
        "needs_residual_abduction": all_failed,
        "winner_id": winner["candidate_id"] if winner else "",
        "winner_score": winner["survival_score"] if winner else 0.0,
        "winner_survived_clean": bool(winner["survived_clean"]) if winner else False,
        "evaluations": ranked,
        "abduction_repair_prompt": abduction_prompt,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "gpu_vram_mb": 0.0,
    }
    sha = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    body["tournament_sha256"] = sha
    body["tournament_sha16"] = sha[:16]
    return body
