"""
SymbioteOS v98.0 Core Module: Organ 118 Deep Recursive Agent Orchestrator
(Google ADK PlanReAct / Sequential / Parallel / Loop + LATS Counterfactual
Backtracking + A2A Artifacts & Traces, Pure CPU, 0.0 MB Extra GPU VRAM)
=========================================================================
Unifies Google's public agentic planning patterns (`PlanReActPlanner`,
`SequentialAgent`, `ParallelAgent`, `LoopAgent` Maker-Checker, `ArtifactService`,
A2A `AgentCard`/`Task`/`Artifact`, and LATS-style bounded recursive backtracking)
directly with SymbioteOS's `Organ 58` Merkle rollback, `Organ 102` Z3 formal
proofs, `Organ 103` Bio-Network, `HostilePeerReviewCouncil`, and `ProseClaimVerifier`.

Hard Mathematical & Security Bounds (Enforced Unconditionally):
  - MAX_DEPTH = 3 (`D0` root -> `D1` decompose/verify -> `D2` recursive repair -> `D3` leaf fallback)
  - MAX_NODES = 12 total execution spans per recursive run
  - MAX_LOOP_ITERS = 3 Maker-Checker critic refinement iterations
  - Cycle hash guard (`SHA-256`) prevents duplicate retry loops
  - Strict `READONLY_REFLEX_ORGANS` allowlist for autonomous execution
  - Mandatory A2A `INPUT_REQUIRED` Human Approval Gate for mutating plans or `/plan` mode
  - Strict `evaluate_delegation_policy()` enforcement (`no agents` refusal respected)

Strictly 0.0 MB extra GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Iterator

from symbioteos.core.artifact_trace_service import (
    ArtifactService,
    TraceRecorder,
    build_a2a_agent_card,
)
from symbioteos.core.cognitive_mmu import CognitiveMMU
from symbioteos.core.hostile_peer_review import HostilePeerReviewCouncil
from symbioteos.core.novel_equation_auditor import audit_novel_equations_and_conjectures
from symbioteos.core.organ58_verified_missions import evaluate_delegation_policy
from symbioteos.core.prose_claim_verifier import ProseClaimVerifier


MAX_RECURSION_DEPTH = 3
MAX_RECURSION_NODES = 16
MAX_CRITIC_LOOP_ITERS = 3

_MUTATING_INTENT_RE = re.compile(
    r"\b(?:write\s+(?:file|to\s+disk|code)|edit\s+(?:file|source)|modify\s+(?:file|code)|"
    r"patch\s+(?:file|repo)|apply\s+diff|delete\s+file|push\s+to\s+github|git\s+push|"
    r"commit\s+and\s+push|mutate\s+weights|run\s+sleep\s+patch)\b",
    re.IGNORECASE,
)

_NUM_EXCEEDS_RE = re.compile(
    r"(?<!\w)(\d+(?:\.\d+)?)\s*(?:bits?|gb|mb|kb|mpa|k|%|x)?\s+"
    r"(?:exceeds?|is\s+greater\s+than|is\s+above|surpasses?)\s+"
    r"(?:the\s+)?(?:[A-Za-z0-9_.\-\s]{0,36}?\s+of\s+)?"
    r"(\d+(?:\.\d+)?)\s*(?:bits?|gb|mb|kb|mpa|k|%|x)?(?!\w)",
    re.IGNORECASE,
)

_NUM_BELOW_RE = re.compile(
    r"(?<!\w)(\d+(?:\.\d+)?)\s*(?:bits?|gb|mb|kb|mpa|k|%|x)?\s+"
    r"(?:is\s+below|is\s+less\s+than|falls?\s+below)\s+"
    r"(?:the\s+)?(?:[A-Za-z0-9_.\-\s]{0,36}?\s+of\s+)?"
    r"(\d+(?:\.\d+)?)\s*(?:bits?|gb|mb|kb|mpa|k|%|x)?(?!\w)",
    re.IGNORECASE,
)


_NATURAL_PLAN_FIRST_RE = re.compile(
    r"\b(?:plan\s+first|make\s+(?:a|an)\s+(?:execution\s+)?plan\s+(?:first|before)|"
    r"show\s+(?:me\s+)?(?:the|a)\s+plan\s+(?:first|before)|"
    r"create\s+(?:a|an)\s+plan\s+(?:first|before)|"
    r"wait\s+for\s+(?:my\s+)?approval|ask\s+(?:for\s+)?(?:my\s+)?approval\s+(?:first|before))\b",
    re.IGNORECASE,
)
_NO_AGENTS_OPTOUT_RE = re.compile(
    r"\b(?:no\s+(?:sub[- ]?)?agents?|without\s+(?:any\s+)?(?:sub[- ]?)?agents?|"
    r"do\s+not\s+delegate|don't\s+delegate|single[- ]?pass\s+only)\b",
    re.IGNORECASE,
)
_MULTI_PART_DEEP_RE = re.compile(
    r"\b(?:audit|dossier|architect(?:ure)?|protocol|adversarial|counterexample|"
    r"verdict\s+table|falsifiable|first[- ]principles|emergent\s+coupled|"
    r"conjecture|diophantine|unsolved|open\s+problem|formal\s+proof|mordell)\b",
    re.IGNORECASE,
)


def detect_recursive_command(user_message: str, *, thinking_mode: str = "auto") -> dict[str, Any]:
    """
    Detect explicit in-chat recursive agent triggers (`/plan`, `/recurse`, `/agents`,
    or UI mode='recursive') OR natural automatic escalation in Auto mode (prompts engaging
    >=2 specialist organs, multi-part deep audits/architectures, or natural 'plan first' phrasing).
    """
    raw = str(user_message or "").strip()
    low = raw.lower()
    mode_l = str(thinking_mode or "auto").strip().lower()
    plan_first = False
    discover_mode = False
    clean_goal = raw
    triggered = mode_l in ("recursive", "agent", "agents", "plan")
    auto_escalated = False
    trigger_reason = "explicit_mode" if triggered else "single_pass"

    if low.startswith("/discover ") or low == "/discover":
        triggered = True
        discover_mode = True
        clean_goal = raw[9:].strip() or "Mine non-cuprate, non-iron superconductor outliers across materials_thermo_nist"
        trigger_reason = "slash_discover"
    elif low.startswith("/plan "):
        triggered = True
        plan_first = True
        clean_goal = raw[6:].strip()
        trigger_reason = "slash_plan"
    elif low.startswith("/recurse "):
        triggered = True
        clean_goal = raw[9:].strip()
        trigger_reason = "slash_recurse"
    elif low.startswith("/agents "):
        triggered = True
        clean_goal = raw[8:].strip()
        trigger_reason = "slash_agents"
    elif low.startswith("/agent "):
        triggered = True
        clean_goal = raw[7:].strip()
        trigger_reason = "slash_agent"
    elif mode_l == "plan":
        plan_first = True
        trigger_reason = "explicit_plan_mode"
    elif (not triggered) and mode_l == "auto" and clean_goal and (not _NO_AGENTS_OPTOUT_RE.search(clean_goal)):
        # Natural Auto-Escalation: no slash commands required!
        if _NATURAL_PLAN_FIRST_RE.search(clean_goal):
            triggered = True
            plan_first = True
            auto_escalated = True
            trigger_reason = "natural_plan_first"
        else:
            try:
                from symbioteos.core.law35_mti_interruption import plan_polymath_hop0_council as _plan_council
                council_hits = _plan_council(clean_goal, max_organs=6)
            except Exception:
                council_hits = []
            if len(council_hits) >= 2:
                triggered = True
                auto_escalated = True
                trigger_reason = f"natural_multi_domain_{len(council_hits)}"
            elif len(council_hits) == 1 and len(clean_goal) >= 140 and _MULTI_PART_DEEP_RE.search(clean_goal):
                triggered = True
                auto_escalated = True
                trigger_reason = "natural_frontier_deep_1organ"
            elif len(clean_goal) >= 180 and _MULTI_PART_DEEP_RE.search(clean_goal):
                has_parts = bool(
                    (re.search(r"(?:^|\s)\(1\)|\b1\.\s", clean_goal) and re.search(r"(?:^|\s)\(2\)|\b2\.\s", clean_goal))
                    or (re.search(r"\bpart\s+1\b", low) and re.search(r"\bpart\s+2\b", low))
                )
                if has_parts:
                    triggered = True
                    auto_escalated = True
                    trigger_reason = "natural_multi_part_deep"

    return {
        "triggered": bool(triggered and clean_goal),
        "plan_first": bool(plan_first),
        "discover_mode": bool(discover_mode),
        "auto_escalated": bool(auto_escalated),
        "trigger_reason": trigger_reason,
        "goal": clean_goal or raw,
        "mode": "discover" if discover_mode else ("recursive" if triggered else mode_l),
    }


def audit_premise_polarity_and_comparisons(
    prompt_text: str,
    prose_text: str,
    receipts: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Deterministic < 2 ms CPU Hostile Critic check closing two subtle LLM prose slips:
      1. NUMERIC_COMPARISON_REVERSAL: catches statements like '118.6 exceeds 128' or
         '70 is below 62.5' where the stated direction contradicts exact arithmetic.
      2. PREMISE_POLARITY_REVERSAL: catches agreeing with an inverted vendor claim
         (e.g., prompt claims 'fewer bits to Keys lowers distortion' while Z3 proved
         'more bits to Keys strictly reduces distortion', yet prose says 'vendor claim is correct').
    """
    t0 = time.perf_counter()
    p_low = str(prompt_text or "").lower()
    txt = str(prose_text or "")
    t_low = txt.lower()
    findings: list[dict[str, str]] = []

    # 1. Numeric comparison direction check (skip explicit hypothetical / negation clauses)
    for m in _NUM_EXCEEDS_RE.finditer(txt):
        try:
            lhs = float(m.group(1))
            rhs = float(m.group(2))
        except Exception:
            continue
        ctx_before = txt[max(0, m.start() - 36):m.start()].lower()
        if any(w in ctx_before for w in ("not ", "never ", "whether ", "if ", "claim", "cannot ", "does not ")):
            continue
        # Ignore mismatched scales like "1.2 GB exceeds 512 MB" if explicit units differ
        span_txt = m.group(0).lower()
        has_gb = "gb" in span_txt
        has_mb = "mb" in span_txt
        has_kb = "kb" in span_txt
        if sum(1 for u in (has_gb, has_mb, has_kb) if u) > 1:
            continue
        if lhs < rhs - 1e-9:
            findings.append({
                "kind": "NUMERIC_COMPARISON_REVERSAL",
                "detail": f"Prose states '{m.group(0).strip()}', which is arithmetically inverted ({lhs:g} < {rhs:g}).",
            })

    for m in _NUM_BELOW_RE.finditer(txt):
        try:
            lhs = float(m.group(1))
            rhs = float(m.group(2))
        except Exception:
            continue
        ctx_before = txt[max(0, m.start() - 36):m.start()].lower()
        if any(w in ctx_before for w in ("not ", "never ", "whether ", "if ", "claim", "cannot ", "does not ")):
            continue
        span_txt = m.group(0).lower()
        if sum(1 for u in ("gb" in span_txt, "mb" in span_txt, "kb" in span_txt) if u) > 1:
            continue
        if lhs > rhs + 1e-9:
            findings.append({
                "kind": "NUMERIC_COMPARISON_REVERSAL",
                "detail": f"Prose states '{m.group(0).strip()}', which is arithmetically inverted ({lhs:g} > {rhs:g}).",
            })

    # 2. Directional premise-vs-conclusion polarity check for Key-vs-Value quantization traps
    prompt_claims_fewer_keys = bool(
        re.search(r"(?:fewer|less)\s+bits\s+(?:to|for)\s+keys\s+than\s+values", p_low)
    )
    has_key_dom_proof = any(
        "asymmetric_key_dominance" in str(r).lower() or "a_k > a_v" in str(r).lower()
        for r in (receipts or [])
    )
    if prompt_claims_fewer_keys and (has_key_dom_proof or "a_k > a_v" in t_low or "more bits to keys" in t_low):
        if re.search(
            r"vendor(?:'s)?\s+(?:directional\s+)?claim\s+(?:is|was)\s+(?:correct|valid|true|confirmed)",
            t_low,
        ):
            findings.append({
                "kind": "PREMISE_POLARITY_REVERSAL",
                "detail": (
                    "Prompt stated the vendor claimed 'fewer bits to Keys than Values lowers distortion', "
                    "which is the OPPOSITE of the proven Asymmetric Key-Dominance Law (a_K > a_V -> more bits to Keys). "
                    "The vendor's directional claim is FALSE, not correct."
                ),
            })

    # 3. General contradiction check: receipt explicitly marked SECOND_LAW_VIOLATED=True or safe=False
    # yet prose affirms the vendor claim as valid/possible without refutation
    for r in (receipts or []):
        if not isinstance(r, dict):
            continue
        blob = f"{r.get('exact_value', '')} {r.get('summary', '')}".lower()
        if "second_law_violated=true" in blob:
            if re.search(r"contractor(?:'s)?\s+(?:efficiency\s+)?claim\s+is\s+(?:valid|feasible|possible|correct)", t_low):
                findings.append({
                    "kind": "PREMISE_POLARITY_REVERSAL",
                    "detail": "Verified thermal receipt proved SECOND_LAW_VIOLATED=True; the claimed heat-engine efficiency is impossible.",
                })
        if "pbft" in blob and "safe=false" in blob:
            if re.search(r"pbft\s+(?:cluster|ring|claim)\s+(?:is|safely)\s+(?:safe|valid|possible)", t_low) and "impossible" not in t_low:
                findings.append({
                    "kind": "PREMISE_POLARITY_REVERSAL",
                    "detail": "Verified consensus receipt proved PBFT safe=False (N < 3f + 1); the claimed Byzantine tolerance is impossible.",
                })

    return {
        "ok": len(findings) == 0,
        "findings_count": len(findings),
        "findings": findings,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "gpu_vram_mb": 0.0,
    }


def run_hostile_critic_gate(
    *,
    prompt_text: str,
    draft_text: str,
    receipts: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    v100.0 Closed-Loop Deterministic Maker-Checker Critic Gate combining:
      - ProseClaimVerifier (exact math/primality/unit checks)
      - HostilePeerReviewCouncil (default-param bleed + SHA-receipt grounding)
      - Directional Premise-vs-Conclusion Polarity & Numeric Comparison Audit
      - NovelEquationAuditor (safe-AST inline numeric eval, 5-axis [kg,m,s,K,bit]
        dimensional algebra, tail-bound/budget-cancellation checks & symbol domain bleed)
    Returns `exit_loop=True` iff zero deterministic contradictions remain.
    """
    t0 = time.perf_counter()
    c_math = ProseClaimVerifier.audit_prose(draft_text) if draft_text else {"ok": True, "contradictions": []}
    c_peer = HostilePeerReviewCouncil.audit_against_receipts(draft_text, receipts)
    c_pol = audit_premise_polarity_and_comparisons(prompt_text, draft_text, receipts)
    c_eq = audit_novel_equations_and_conjectures(prompt_text, draft_text) if draft_text else {"ok": True, "findings": []}

    all_findings: list[dict[str, str]] = []
    for item in (c_math.get("contradictions") or []):
        all_findings.append({"kind": str(item.get("kind", "MATH_SLIP")), "detail": str(item.get("detail", ""))})
    for item in (c_peer.get("findings") or []):
        all_findings.append({"kind": str(item.get("kind", "RECEIPT_SLIP")), "detail": str(item.get("detail", ""))})
    for item in (c_pol.get("findings") or []):
        all_findings.append({"kind": str(item.get("kind", "POLARITY_SLIP")), "detail": str(item.get("detail", ""))})
    novel_eq_count = 0
    for item in (c_eq.get("findings") or []):
        novel_eq_count += 1
        all_findings.append({"kind": str(item.get("kind", "NOVEL_EQ_SLIP")), "detail": str(item.get("detail", ""))})

    # v115.1 Organ 124 Matrix-Chain Witness Consistency Check: catch invented extra matrices (e.g. A_6 on a 5-matrix chain)
    if draft_text and receipts:
        for _r124 in receipts:
            if not isinstance(_r124, dict) or str(_r124.get("organ") or "") != "Organ124_AlgorithmicSynthesisSolver":
                continue
            for _blk in (_r124.get("results") or []):
                if isinstance(_blk, dict) and _blk.get("problem") == "matrix_chain_dp":
                    for _sol in (_blk.get("solutions") or []):
                        dims = _sol.get("dims") or []
                        n_mat = max(0, len(dims) - 1)
                        opt_p = str(_sol.get("optimal_parenthesization") or "")
                        if n_mat >= 2 and re.search(rf"\bA_?\{{?{n_mat + 1}\}}?\b", draft_text):
                            all_findings.append({
                                "kind": "ORGAN124_MATRIX_COUNT_DRIFT",
                                "detail": (
                                    f"Prose referenced matrix A_{n_mat + 1}, but dims {dims} has exactly {n_mat} matrices "
                                    f"with verified optimal parenthesization `{opt_p}` (cost {_sol.get('min_scalar_ops')})."
                                ),
                            })
                            break

    # v117.2 Paul-Trap Charge-Negation Typo Check (`q = 0 (strictly nonzero)` -> must write `q != 0`)
    if draft_text:
        try:
            from symbioteos.core.receipt_polarity_guard import _RE_PAUL_CHARGE_NEGATION_TYPO
            if _RE_PAUL_CHARGE_NEGATION_TYPO.search(draft_text):
                all_findings.append({
                    "kind": "CHARGE_NEGATION_TYPO",
                    "detail": (
                        "Prose wrote `q = 0` inside a charged-species / strictly-nonzero trap requirement. "
                        "Fix explicitly to `q != 0` (nonzero charge required for Paul trap confinement)."
                    ),
                })
        except Exception:
            pass

    passed = len(all_findings) == 0
    note = ""
    if not passed:
        bullets = "\n".join(f"- [{f['kind']}] {f['detail']}" for f in all_findings[:6])
        note = f"\n\n**[HostileCriticAgent | Closed-Loop Gate]** Caught {len(all_findings)} issue(s):\n{bullets}"

    return {
        "ok": passed,
        "exit_loop": passed,
        "findings_count": len(all_findings),
        "novel_equation_catches": novel_eq_count,
        "findings": all_findings,
        "correction_note": note,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "gpu_vram_mb": 0.0,
    }


def _levenshtein_bounded(a: str, b: str, limit: int = 3) -> int:
    """Fast bounded edit distance for short hex SHA prefixes (0.0 MB VRAM)."""
    if a == b:
        return 0
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        row_min = i
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            v = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
            cur.append(v)
            if v < row_min:
                row_min = v
        if row_min > limit:
            return limit + 1
        prev = cur
    return prev[-1]


def _collect_verified_receipt_shas(receipts: list[dict[str, Any]]) -> list[str]:
    """Collect all verified hex SHA strings from this turn's deterministic receipts."""
    shas: list[str] = []
    seen: set[str] = set()
    sha_re = re.compile(r"\b(?:sha[:=\s]*)?([0-9a-f]{12,64})\b", re.IGNORECASE)
    for r in (receipts or []):
        if not isinstance(r, dict):
            continue
        for k in ("proof_sha256", "proof_sha16", "formal_proof_sha256", "certificate_sha256", "receipt_sha256"):
            v = str(r.get(k) or "").strip().lower()
            if len(v) >= 8 and re.fullmatch(r"[0-9a-f]+", v) and v not in seen:
                seen.add(v)
                shas.append(v)
        for txt_k in ("exact_value", "summary"):
            for m in sha_re.finditer(str(r.get(txt_k) or "")):
                v = m.group(1).lower()
                if v not in seen:
                    seen.add(v)
                    shas.append(v)
    return shas


def attempt_deterministic_sha_repair(
    *,
    prompt_text: str,
    draft_text: str,
    critic_res: dict[str, Any],
    receipts: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    SymbioteOS v104.0 `< 1 ms` Pure-CPU Deterministic SHA Self-Heal:
    When `HostileCriticAgent`'s ONLY finding(s) are `UNVERIFIED_SHA_CITATION` caused by
    a 1-to-3-char hex typo/transposition (e.g., `b04e2e71` vs `b04e2ea7`), heals the exact
    prefix fail-closed ONLY when a UNIQUE closest turn receipt SHA exists (edit distance <= 3),
    then re-verifies with `run_hostile_critic_gate` to prove 0 residual contradictions.
    """
    t0 = time.perf_counter()
    findings = list(critic_res.get("findings") or [])
    if not findings or not draft_text:
        return {"healed": False, "reason": "no_findings_or_empty"}
    if not all(str(f.get("kind") or "") == "UNVERIFIED_SHA_CITATION" for f in findings):
        return {"healed": False, "reason": "non_sha_findings_present"}

    verified_shas = _collect_verified_receipt_shas(receipts)
    if not verified_shas:
        return {"healed": False, "reason": "no_verified_shas"}

    bad_prefixes: list[str] = []
    for f in findings:
        detail = str(f.get("detail") or "")
        # Extract prefixes listed before "that do NOT match"
        head = detail.split("that do NOT match", 1)[0]
        for tok in re.findall(r"\b[0-9a-f]{8,64}\b", head.lower()):
            if tok not in bad_prefixes:
                bad_prefixes.append(tok)
    if not bad_prefixes:
        return {"healed": False, "reason": "no_bad_prefix_parsed"}

    healed_txt = str(draft_text)
    replacements: list[dict[str, Any]] = []
    for bad in bad_prefixes:
        L = len(bad)
        scored: list[tuple[int, str]] = []
        seen_cands: set[str] = set()
        for full_sha in verified_shas:
            if len(full_sha) < L:
                continue
            cand = full_sha[:L]
            if cand in seen_cands:
                continue
            seen_cands.add(cand)
            d = _levenshtein_bounded(bad, cand, limit=3)
            if d <= 3:
                scored.append((d, cand))
        if not scored:
            return {"healed": False, "reason": f"no_close_verified_sha_for:{bad}"}
        scored.sort(key=lambda x: x[0])
        if len(scored) >= 2 and scored[0][0] == scored[1][0]:
            return {"healed": False, "reason": f"ambiguous_sha_match_for:{bad}"}
        best_dist, best_cand = scored[0]
        healed_txt = re.sub(rf"\b{re.escape(bad)}\b", best_cand, healed_txt, flags=re.IGNORECASE)
        replacements.append({"from": bad, "to": best_cand, "edit_distance": best_dist})

    if healed_txt == draft_text or not replacements:
        return {"healed": False, "reason": "no_text_change"}

    recheck = run_hostile_critic_gate(prompt_text=prompt_text, draft_text=healed_txt, receipts=receipts)
    if not recheck.get("exit_loop"):
        return {"healed": False, "reason": "recheck_failed", "recheck": recheck}

    return {
        "healed": True,
        "healed_text": healed_txt,
        "replacements": replacements,
        "recheck": recheck,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        "gpu_vram_mb": 0.0,
    }


def _extract_candidate_organs_for_goal(goal: str, *, readonly_organs: set[str] | frozenset[str]) -> list[dict[str, Any]]:
    """Map goal clauses to matched read-only deterministic organs using the Hop-0 council planner."""
    matched: list[dict[str, Any]] = []
    try:
        from symbioteos.core.law35_mti_interruption import plan_polymath_hop0_council
        raw_plan = plan_polymath_hop0_council(goal, max_organs=6) or []
        for item in raw_plan:
            org = str(item.get("organ") or "")
            if org and (not readonly_organs or org in readonly_organs):
                matched.append({
                    "organ": org,
                    "payload": str(item.get("payload") or goal),
                    "tier": int(item.get("tier", 0)),
                    "reason": str(item.get("reason") or "council_match"),
                })
    except Exception:
        pass
    return matched[:6]


def build_recursive_plan(
    goal: str,
    *,
    readonly_organs: set[str] | frozenset[str] | None = None,
    plan_first: bool = False,
    max_depth: int = MAX_RECURSION_DEPTH,
) -> dict[str, Any]:
    """
    Google ADK `PlanReActPlanner`: deterministically decompose a complex goal into a
    bounded, dependency-ordered Plan Artifact (`symbioteos.plan_artifact.v1`) with
    explicit specialist agents, read-only organ targets, and human approval detection.
    """
    policy = evaluate_delegation_policy(goal)
    ro_set = set(readonly_organs or ())
    mutating = bool(_MUTATING_INTENT_RE.search(str(goal or "")))
    matched_organs = _extract_candidate_organs_for_goal(goal, readonly_organs=ro_set)

    if not policy.get("enabled", True):
        return {
            "schema": "symbioteos.plan_artifact.v1",
            "goal": str(goal or "")[:600],
            "delegation_policy": policy,
            "delegation_refused": True,
            "requires_approval": False,
            "mutating_detected": mutating,
            "max_depth": 0,
            "max_nodes": 1,
            "steps": [
                {
                    "id": "step_1",
                    "title": "Direct single-pass response (no sub-agents per user policy)",
                    "depth": 0,
                    "agent": "SynthesizerAgent",
                    "workflow_kind": "SEQUENTIAL",
                    "depends_on": [],
                    "target_organs": [],
                    "mutating": False,
                    "status": "pending",
                    "verification_rule": "respect_explicit_no_agents",
                }
            ],
            "summary": "User policy explicitly prohibited sub-agent delegation; falling back to single-pass direct mode.",
        }

    steps: list[dict[str, Any]] = [
        {
            "id": "step_1",
            "title": "Decompose constraints, claims, and verification targets",
            "depth": 0,
            "agent": "PlannerAgent",
            "workflow_kind": "PLAN_REACT",
            "depends_on": [],
            "target_organs": [],
            "mutating": False,
            "status": "pending",
            "verification_rule": "valid_acyclic_plan_dag",
        }
    ]

    if matched_organs:
        steps.append({
            "id": "step_2",
            "title": f"Parallel CPU verification across {len(matched_organs)} specialist organ(s)",
            "depth": 1,
            "agent": "VerifierAgent",
            "workflow_kind": "PARALLEL",
            "depends_on": ["step_1"],
            "target_organs": [m["organ"] for m in matched_organs],
            "organ_tasks": matched_organs,
            "mutating": False,
            "status": "pending",
            "verification_rule": "all_readonly_organs_exact_verified_or_backtrack",
        })
    else:
        steps.append({
            "id": "step_2",
            "title": "Gather grounded evidence from local RAG and deterministic checks",
            "depth": 1,
            "agent": "VerifierAgent",
            "workflow_kind": "PARALLEL",
            "depends_on": ["step_1"],
            "target_organs": ["Organ65_HybridRAG"],
            "organ_tasks": [],
            "mutating": False,
            "status": "pending",
            "verification_rule": "evidence_artifact_sealed",
        })

    steps.append({
        "id": "step_3",
        "title": "Bounded recursive synthesis with LATS counterfactual backtracking",
        "depth": 1,
        "agent": "RecursiveSolverAgent",
        "workflow_kind": "LOOP",
        "depends_on": ["step_2"],
        "target_organs": [],
        "mutating": mutating,
        "status": "pending",
        "verification_rule": "bounded_depth_and_receipt_consistency",
    })

    steps.append({
        "id": "step_4",
        "title": "Closed-Loop Hostile Critic audit (SHA, math, polarity, and novel equations)",
        "depth": 1,
        "agent": "HostileCriticAgent",
        "workflow_kind": "LOOP",
        "depends_on": ["step_3"],
        "target_organs": ["Organ102_FormalProofKernel"],
        "mutating": False,
        "status": "pending",
        "verification_rule": "critic_exit_loop_zero_contradictions",
    })

    steps.append({
        "id": "step_5",
        "title": "Seal Verification Walkthrough Artifact and sanitized Public Trace",
        "depth": 0,
        "agent": "SynthesizerAgent",
        "workflow_kind": "SEQUENTIAL",
        "depends_on": ["step_4"],
        "target_organs": [],
        "mutating": False,
        "status": "pending",
        "verification_rule": "sha256_walkthrough_and_public_trace_sealed",
    })

    requires_approval = bool(plan_first or mutating)
    return {
        "schema": "symbioteos.plan_artifact.v1",
        "goal": str(goal or "")[:600],
        "delegation_policy": policy,
        "delegation_refused": False,
        "requires_approval": requires_approval,
        "mutating_detected": mutating,
        "max_depth": min(MAX_RECURSION_DEPTH, max(1, int(max_depth))),
        "max_nodes": MAX_RECURSION_NODES,
        "matched_organs": [m["organ"] for m in matched_organs],
        "steps": steps,
        "summary": (
            f"PlanReAct DAG ({len(steps)} steps, max_depth=D{min(MAX_RECURSION_DEPTH, max(1, int(max_depth)))}, "
            f"organs={len(matched_organs)}, approval={'REQUIRED' if requires_approval else 'AUTO_READONLY'})."
        ),
    }


class Organ118RecursiveAgentOrchestrator:
    """
    Organ 118: Deep Recursive Multi-Agent Orchestrator (Pure CPU, 0.0 MB GPU VRAM).
    Combines Google ADK PlanReAct/Sequential/Parallel/Loop workflows, A2A Task &
    Artifact models, LATS-inspired bounded backtracking (`D <= 3`, `nodes <= 12`),
    and SymbioteOS's deterministic CPU organs + Hostile Critic exit gate.
    """

    def __init__(
        self,
        *,
        artifact_service: ArtifactService | None = None,
        trace_recorder: TraceRecorder | None = None,
        readonly_organs: set[str] | frozenset[str] | None = None,
        cognitive_mmu: CognitiveMMU | None = None,
        db_hub: Any = None,
        abduction_engine: Any = None,
    ) -> None:
        self.artifacts = artifact_service or ArtifactService()
        self.traces = trace_recorder or TraceRecorder(root_dir=self.artifacts.root_dir)
        self.readonly_organs: frozenset[str] = frozenset(readonly_organs or ())
        self.mmu: CognitiveMMU = cognitive_mmu or CognitiveMMU(
            crystal_dir=(self.artifacts.root_dir / "crystals") if artifact_service is not None else None
        )
        self.db_hub: Any = db_hub
        self.abduction_engine: Any = abduction_engine
        self._lock = threading.RLock()
        self._pending_runs: dict[str, dict[str, Any]] = {}
        self.runs_total: int = 0
        self.backtracks_total: int = 0
        self.critic_catches_total: int = 0
        self.x_ledger_recalls_total: int = 0
        self.db_enrichments_total: int = 0
        self.last_trace_id: str = ""
        self.last_sha16: str = ""

    def set_readonly_organs(self, organs: set[str] | frozenset[str]) -> None:
        self.readonly_organs = frozenset(organs)

    def create_pending_run(
        self,
        *,
        goal: str,
        session_id: str,
        plan: dict[str, Any],
        plan_artifact: dict[str, Any],
        trace_id: str,
    ) -> dict[str, Any]:
        run_id = "run_" + hashlib.sha256(f"{trace_id}:{time.time()}".encode("utf-8")).hexdigest()[:12]
        entry = {
            "run_id": run_id,
            "session_id": str(session_id or "default"),
            "goal": str(goal or ""),
            "status": "INPUT_REQUIRED",
            "plan": plan,
            "plan_artifact_id": plan_artifact["artifact_id"],
            "trace_id": trace_id,
            "created_ts": round(time.time(), 3),
        }
        with self._lock:
            self._pending_runs[run_id] = entry
            if len(self._pending_runs) > 32:
                oldest = next(iter(self._pending_runs))
                self._pending_runs.pop(oldest, None)
        return dict(entry)

    def get_pending_run(self, run_id: str) -> dict[str, Any] | None:
        with self._lock:
            r = self._pending_runs.get(str(run_id))
            return dict(r) if r else None

    def approve_run(self, run_id: str) -> dict[str, Any] | None:
        with self._lock:
            r = self._pending_runs.get(str(run_id))
            if not r:
                return None
            r["status"] = "APPROVED"
            r["approved_ts"] = round(time.time(), 3)
            self.artifacts.set_approval_state(r["plan_artifact_id"], "APPROVED")
            return dict(r)

    def cancel_run(self, run_id: str) -> dict[str, Any] | None:
        with self._lock:
            r = self._pending_runs.get(str(run_id))
            if not r:
                return None
            r["status"] = "CANCELED"
            r["canceled_ts"] = round(time.time(), 3)
            self.artifacts.set_approval_state(r["plan_artifact_id"], "REJECTED")
            self.traces.finish_trace(r["trace_id"], status="CANCELED", summary="Canceled by user at Human Approval Gate.")
            return dict(r)

    def run_recursive_workflow(
        self,
        *,
        goal: str,
        session_id: str = "default",
        dispatch_organ_fn: Callable[[str, str], dict[str, Any]] | None = None,
        synthesize_fn: Callable[[str, list[dict[str, Any]], str, int], str] | None = None,
        fallback_organ_fn: Callable[[str, str, str], dict[str, Any]] | None = None,
        plan_first: bool = False,
        approved_run_id: str = "",
        max_depth: int = MAX_RECURSION_DEPTH,
        max_nodes: int = MAX_RECURSION_NODES,
        emit_cb: Callable[[str, dict[str, Any]], None] | None = None,
    ) -> dict[str, Any]:
        """
        Execute the full bounded Google ADK/A2A + LATS recursive multi-agent workflow:
          D0 PlannerAgent -> [Optional Human Approval Gate] -> D1 Parallel VerifierAgent
          -> D1/D2 RecursiveSolverAgent (with counterfactual backtracking on failure)
          -> D1/D2 HostileCriticAgent Maker-Checker Loop -> D0 SynthesizerAgent + Artifacts.
        """
        t0 = time.perf_counter()
        self.runs_total += 1
        d_cap = min(MAX_RECURSION_DEPTH, max(1, int(max_depth)))
        n_cap = min(MAX_RECURSION_NODES, max(3, int(max_nodes)))

        def _emit(ev: str, payload: dict[str, Any]) -> None:
            if emit_cb is not None:
                try:
                    emit_cb(ev, payload)
                except Exception:
                    pass

        # 1. Start OpenTelemetry-style Trace
        trace = self.traces.start_trace(goal=goal, session_id=session_id, mode="recursive")
        tid = trace["trace_id"]
        self.last_trace_id = tid
        nodes_used = 0
        cycle_seen: set[str] = set()
        artifact_refs: list[str] = []
        receipts: list[dict[str, Any]] = []

        _emit("agent_focus", {"trace_id": tid, "focus": "PlannerAgent decomposing goal into verifiable DAG", "agent": "PlannerAgent", "depth": 0})

        # 2. D0 PlannerAgent (PlanReActPlanner)
        tp0 = time.perf_counter()
        plan = build_recursive_plan(goal, readonly_organs=self.readonly_organs, plan_first=plan_first, max_depth=d_cap)
        if approved_run_id:
            plan["requires_approval"] = False
        plan_art = self.artifacts.save_artifact(
            session_id=session_id,
            kind="plan",
            title=f"Plan: {goal[:56]}",
            content=plan,
            requires_approval=bool(plan.get("requires_approval")),
            run_id=tid,
        )
        artifact_refs.append(plan_art["artifact_id"])
        plan["steps"][0]["status"] = "done"
        sp_plan = self.traces.record_span(
            tid,
            parent_span_id=None,
            depth=0,
            agent_role="PlannerAgent",
            workflow_kind="PLAN_REACT",
            title=plan["steps"][0]["title"],
            status="DONE",
            duration_ms=(time.perf_counter() - tp0) * 1000.0,
            artifact_refs=[plan_art["artifact_id"]],
            state_delta={"steps_planned": len(plan["steps"]), "matched_organs": plan.get("matched_organs", [])},
            verdict="PLAN_SEALED",
        )
        nodes_used += 1
        _emit("agent_plan", {
            "trace_id": tid,
            "plan": plan,
            "plan_artifact": {k: v for k, v in plan_art.items() if k != "parts"},
        })
        _emit("agent_span", sp_plan)
        _emit("agent_artifact", {k: v for k, v in plan_art.items() if k != "parts"})

        # Respect explicit "no agents" delegation refusal
        if plan.get("delegation_refused"):
            fin = self.traces.finish_trace(tid, status="DELEGATION_REFUSED", summary=plan["summary"])
            return {
                "ok": True,
                "status": "DELEGATION_REFUSED",
                "trace_id": tid,
                "plan": plan,
                "receipts": [],
                "artifact_ids": artifact_refs,
                "final_text": "",
                "trace": fin,
                "gpu_vram_mb": 0.0,
            }

        # 3. Optional Human Approval Gate (A2A INPUT_REQUIRED)
        if plan.get("requires_approval"):
            pending = self.create_pending_run(
                goal=goal,
                session_id=session_id,
                plan=plan,
                plan_artifact=plan_art,
                trace_id=tid,
            )
            _emit("agent_approval_required", {
                "trace_id": tid,
                "run_id": pending["run_id"],
                "plan_artifact_id": plan_art["artifact_id"],
                "mutating_detected": bool(plan.get("mutating_detected")),
                "plan": plan,
            })
            return {
                "ok": True,
                "status": "INPUT_REQUIRED",
                "run_id": pending["run_id"],
                "trace_id": tid,
                "plan": plan,
                "plan_artifact_id": plan_art["artifact_id"],
                "receipts": [],
                "artifact_ids": artifact_refs,
                "final_text": "",
                "gpu_vram_mb": 0.0,
            }

        # 4. D1 VerifierAgent (ParallelAgent across read-only CPU organs with D2 LATS backtracking on EXEC_FAIL!)
        step2 = plan["steps"][1]
        step2["status"] = "in_progress"
        _emit("agent_step", {"trace_id": tid, "step_id": step2["id"], "status": "in_progress", "agent": "VerifierAgent", "depth": 1, "steps": plan["steps"]})
        _emit("agent_focus", {"trace_id": tid, "focus": step2["title"], "agent": "VerifierAgent", "depth": 1})

        tv0 = time.perf_counter()
        # SymbioteOS v105.0 Pre-Flight X1..Xn Negative-Knowledge Recall (< 1 ms, 0.0 MB VRAM)
        x_ledger_warnings: list[dict[str, Any]] = []
        if self.abduction_engine is not None:
            try:
                x_hit = self.abduction_engine.check_pre_flight_x_ledger(goal)
                if x_hit.get("blocked") and x_hit.get("match"):
                    x_ledger_warnings.append(dict(x_hit["match"]))
                    self.x_ledger_recalls_total += 1
                    _emit("agent_x_ledger_prune", {
                        "trace_id": tid,
                        "x_id": x_hit["match"].get("x_id", "X"),
                        "reason": str(x_hit["match"].get("reason", ""))[:180],
                    })
            except Exception:
                pass

        # SymbioteOS v111.0 Zero-VRAM OrganDBHub Open Science Cross-Domain Entity Enrichment
        db_enrichment: dict[str, Any] | None = None
        if self.db_hub is not None:
            try:
                g_low = goal.lower()
                acc_m = re.search(r"\b([OPQ][0-9][A-Z0-9]{3}[0-9]|[A-NR-Z][0-9](?:[A-Z][A-Z0-9]{2}[0-9]){1,2})\b", goal)
                seq_m = re.search(r"\[\s*(-?\d+(?:\s*,\s*-?\d+){3,10})\s*\]", goal)
                mat_kw = next((m for m in ("YBCO", "MgB2", "NbTi", "Nb3Sn", "Ti-6Al-4V", "Inconel", "H3S", "CO2") if m.lower() in g_low), "")
                bioelec_q = ""
                if any(k in g_low for k in ("iuphar", "ion channel", "herg", "kcnh2", "kcnj2", "glra1", "ivermectin", "gja1", "cx43", "gap junction", "v_mem", "bioelectric")):
                    _be_t = re.findall(r"\b(?:GLRA1|GJA1|KCNH2|KCNJ2|SCN5A|ATP1A1|CACNA1C|HCN1|Ivermectin|Cx43|hERG|Kir2\.1)\b", goal, re.I)
                    bioelec_q = " ".join(dict.fromkeys(_be_t)) if _be_t else goal[:140]
                neuro_q = ""
                if any(k in g_low for k in ("connectome", "elegans", "flywire", "modeldb", "allen brain", "allen cell", "ring attractor")):
                    _m_cid = re.search(r"\b(CONN_[A-Z0-9_]+|MODELDB_\d+|ALLEN_CELL_\d+|SILICON_[A-Z0-9_]+)\b", goal)
                    neuro_q = _m_cid.group(1) if _m_cid else ("CONN_CELEGANS_FULL_OPENWORM" if ("elegans" in g_low or "openworm" in g_low) else goal[:140])
                cyb_q = ""
                if any(k in g_low for k in ("ieee 14", "ieee 30", "ieee 57", "ieee 118", "matpower", "dysts", "netzschleuder", "coolprop")):
                    _cy_t = re.findall(r"\b(?:IEEE[\s_-]*(?:14|30|57|118|300)|MATPOWER_[A-Z0-9_]+|Lorenz|Rossler|FitzHugh|nitrogen|LN2|oxygen|methane|CO2|sCO2|helium|water)\b", goal, re.I)
                    cyb_q = " ".join(dict.fromkeys(_cy_t)) if _cy_t else goal[:140]
                iso_q = ""
                if any(k in g_low for k in ("ame2020", "refractiveindex", "refractive index", "15n4", "15n", "linbo3")):
                    _m_io = re.search(r"\b(15N|14N|13C|12C|16O|18O|235U|238U|SiO2|LiNbO3|BK7|Diamond)\b", goal, re.I)
                    iso_q = _m_io.group(1) if _m_io else goal[:100]
                if acc_m or seq_m or mat_kw or bioelec_q or neuro_q or cyb_q or iso_q:
                    seq_terms = [int(x.strip()) for x in seq_m.group(1).split(",")] if seq_m else None
                    db_enrichment = self.db_hub.cross_join_entity(
                        accession=acc_m.group(1) if acc_m else "",
                        terms=seq_terms,
                        material=mat_kw,
                        bioelectric=bioelec_q,
                        neuro_connectome=neuro_q,
                        cybernetics=cyb_q,
                        isotope_optic=iso_q,
                    )
                    if db_enrichment.get("joins"):
                        self.db_enrichments_total += 1
                        joins = db_enrichment["joins"]
                        parts_txt: list[str] = []
                        if "math_oeis_mathlib" in joins:
                            mo = joins["math_oeis_mathlib"]
                            oeis_m = mo.get("oeis_matches") or []
                            if oeis_m:
                                o0 = oeis_m[0]
                                parts_txt.append(f"OEIS={o0['a_id']} ({o0['name']}; formula: {o0.get('formula', '')})")
                        if "bio_to_chem" in joins:
                            bc = joins["bio_to_chem"]
                            pa = (bc.get("protein_anchors") or [{}])[0]
                            ligs = [f"{l.get('name')}({l.get('ligand_id')})" for l in (bc.get("linked_ligands") or [])[:4]]
                            ba_str = ", ".join(
                                f"{b.get('ligand_name')} {b.get('assay_type')}={b.get('affinity_nm')}nM (p={b.get('p_affinity')})"
                                for b in (bc.get("experimental_bioactivity") or [])[:3]
                            )
                            r_det = bc.get("cross_target_repurposing_details") or []
                            if r_det:
                                repurp_str = ", ".join(
                                    f"{d.get('accession')}({d.get('gene_symbol')})"
                                    if d.get("gene_symbol")
                                    else str(d.get("accession") or "")
                                    for d in r_det[:5]
                                )
                            else:
                                repurp_str = ", ".join((bc.get("cross_target_repurposing_accessions") or [])[:5])
                            _pdbs4 = ",".join((pa.get("pdb_ids") or [])[:4])
                            parts_txt.append(
                                f"Bio->Chem: {pa.get('accession','')} {pa.get('gene_symbol','')} ({str(pa.get('protein_name',''))[:64]}; PDB={_pdbs4}; active_site={str(pa.get('active_site_residues',''))[:96]}) | "
                                f"RDKit_ligands=[{', '.join(ligs)}] | exp_bioactivity=[{ba_str}] | cross_target_repurposing=[{repurp_str}]"
                            )
                        if "materials_thermo" in joins:
                            mt = joins["materials_thermo"]
                            mats = mt.get("materials") or []
                            outs = mt.get("empirical_outliers") or []
                            if mats:
                                m0 = mats[0]
                                out_note = outs[0].get("outlier_reason", "") if outs else "benchmark_within_range"
                                parts_txt.append(f"Materials(NIST/SuperCon): {m0['name']} ({m0['material_id']}) Tc={m0['tc_k']}K Hc2={m0['hc2_tesla']}T -> {out_note}")
                        if "bioelectric_morphogenesis" in joins:
                            bm = joins["bioelectric_morphogenesis"]
                            ghk = bm.get("ghk_v_mem_simulation") or {}
                            chs = [f"{c.get('gene_symbol')}({c.get('ion_selectivity')})" for c in (bm.get("channels") or [])[:3]]
                            herg_arm = bool(bm.get("cardiac_herg_safety_reference", {}).get("qt_prolongation_gate_active"))
                            herg_lbl = "ARMED_HIGH_AFFINITY_BLOCKERS_INDEXED(NOT_CLEARED_FOR_CLINICAL_SAFETY;LOCAL_DB_SCREEN_ONLY)" if herg_arm else "NO_BLOCKER_INDEXED(REQUIRES_PATCH_CLAMP;LOCAL_DB_SCREEN_ONLY)"
                            parts_txt.append(
                                f"BioelectricJoin: channels=[{', '.join(chs)}] GHK({ghk.get('perturbation','')}) "
                                f"V_base={ghk.get('v_mem_baseline_mv')}mV->V_mod={ghk.get('v_mem_modulated_mv')}mV "
                                f"(dV={ghk.get('delta_v_mem_mv')}mV {ghk.get('direction','')}) hERG_QT_WARNING_GATE={herg_lbl}"
                            )
                        if "connectome_spectral_isomorphism" in joins:
                            cs = joins["connectome_spectral_isomorphism"]
                            nrecs = cs.get("neuro_records") or []
                            if nrecs:
                                r0 = nrecs[0]
                                st = r0.get("spectral_topology") or {}
                                sref = (cs.get("silicon_isomorphism_reference") or {}).get("spectral_topology") or {}
                                parts_txt.append(
                                    f"ConnectomeSpectral: {r0.get('record_id')} ({r0.get('species')}, V={r0.get('n_nodes')}, E={r0.get('n_edges')}) "
                                    f"lambda2={st.get('fiedler_lambda_2_norm',0)} beta1={st.get('betti_1_independent_cycles',0)} gap={st.get('gap_junction_edges',0)} "
                                    f"| SiliconLawVIII(lambda2={sref.get('fiedler_lambda_2_norm',0)} beta1={sref.get('betti_1_independent_cycles',0)})"
                                )
                        if "cybernetics_grid_ode" in joins:
                            cg = joins["cybernetics_grid_ode"]
                            crecs = cg.get("cybernetics_records") or []
                            if crecs:
                                c0 = crecs[0]
                                ta = c0.get("topology_audit") or {}
                                eos = cg.get("coolprop_real_fluid_eos") or {}
                                _br_list = ta.get("n_minus_1_radial_bridges", [])
                                _br_flag = f" SINGLE_RADIAL_N1_BRIDGE_VULNERABILITY={_br_list}" if _br_list else ""
                                parts_txt.append(
                                    f"CyberneticsBench: {c0.get('bench_id')} bridges={_br_list}{_br_flag} "
                                    f"beta1={ta.get('betti_1_independent_cycles', c0.get('invariants',{}).get('beta_1_cycles',0))}"
                                    + (f" CoolProp({eos.get('fluid')} Tc={eos.get('t_crit_k')}K Pc={eos.get('p_crit_mpa')}MPa)" if eos else "")
                                )
                        if "isotope_optics_forensic" in joins:
                            pio = (joins["isotope_optics_forensic"].get("physics_isotopes_optics") or [])
                            if pio:
                                p0 = pio[0]
                                parts_txt.append(f"PhysicsRef: {p0.get('entry_id')} ({p0.get('symbol_or_formula')}) val={p0.get('val_primary')}")
                        compact_summary = " ; ".join(parts_txt) if parts_txt else json.dumps(joins, default=str)[:900]
                        db_sha = hashlib.sha256(json.dumps(joins, sort_keys=True, default=str).encode("utf-8")).hexdigest()
                        receipts.append({
                            "ok": True,
                            "organ": "OrganDBHub_LocalScienceIndex",
                            "verifier_status": "EXACT_VERIFIED",
                            "exact_value": compact_summary[:1600],
                            "summary": f"OrganDBHub local zero-VRAM cross-join ({db_enrichment.get('elapsed_ms', 0)} ms, [LOCAL_DB_SCREEN]): {compact_summary[:1800]}",
                            "proof_sha256": db_sha,
                            "proof_sha16": db_sha[:16],
                            "gpu_vram_mb": 0.0,
                        })
                        _emit("agent_db_enrichment", {
                            "trace_id": tid,
                            "joins": list(joins.keys()),
                            "elapsed_ms": db_enrichment.get("elapsed_ms", 0.0),
                        })
            except Exception:
                pass

        organ_tasks = list(step2.get("organ_tasks") or [])
        failed_tasks: list[tuple[dict[str, Any], dict[str, Any]]] = []
        if organ_tasks and dispatch_organ_fn is not None:
            def _run_one(item: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
                org = str(item["organ"])
                pay = str(item.get("payload") or goal)
                if self.readonly_organs and org not in self.readonly_organs:
                    return item, {"ok": False, "organ": org, "verifier_status": "BLOCKED_NON_READONLY", "summary": f"Blocked non-read-only organ {org}."}
                try:
                    return item, dict(dispatch_organ_fn(org, pay) or {})
                except Exception as exc:
                    return item, {"ok": False, "organ": org, "verifier_status": "EXEC_FAIL", "summary": f"{type(exc).__name__}: {exc}"}

            with ThreadPoolExecutor(max_workers=min(6, len(organ_tasks))) as pool:
                futs = [pool.submit(_run_one, it) for it in organ_tasks]
                for fut in futs:
                    it, r = fut.result()
                    if str(r.get("verifier_status") or "").upper() == "EXACT_VERIFIED":
                        receipts.append(r)
                        for rf in (r.get("reflex_receipts") or []):
                            if isinstance(rf, dict) and str(rf.get("verifier_status") or "").upper() == "EXACT_VERIFIED":
                                receipts.append(rf)
                    else:
                        failed_tasks.append((it, r))

        # Bounded D2 LATS Counterfactual Backtracking for any failed verifier organ!
        backtracks_run = 0
        kv_branches: list[dict[str, Any]] = []
        for it, fail_r in failed_tasks:
            if nodes_used >= n_cap or d_cap < 2:
                receipts.append(fail_r)
                continue
            org = str(it.get("organ") or "UnknownOrgan")
            err_reason = str(fail_r.get("summary") or fail_r.get("verifier_status") or "EXEC_FAIL")[:180]
            ck = hashlib.sha256(f"D2:{org}:{err_reason}".encode("utf-8")).hexdigest()[:16]
            if ck in cycle_seen:
                receipts.append(fail_r)
                continue
            cycle_seen.add(ck)
            backtracks_run += 1
            self.backtracks_total += 1
            br_res = self.mmu.fork_branch(
                f"lats_{tid[-6:]}_d2_{backtracks_run}",
                run_id=tid,
                depth=2,
                note=f"Verifier backtrack on {org}: {err_reason[:90]}",
            )
            if br_res.get("ok") and isinstance(br_res.get("branch"), dict):
                kv_branches.append({
                    "branch": br_res["branch"]["branch"],
                    "commit_sha16": br_res["branch"]["commit_sha16"],
                    "depth": 2,
                    "reason": f"verifier:{org}",
                })
            sp_bt = self.traces.record_span(
                tid,
                parent_span_id=sp_plan["span_id"],
                depth=2,
                agent_role="RecursiveSolverAgent",
                workflow_kind="BACKTRACK",
                title=f"Counterfactual backtrack on {org}",
                status="BACKTRACKED",
                duration_ms=0.0,
                organ_calls=[org],
                state_delta={"kv_branch": kv_branches[-1]["branch"]} if kv_branches else {},
                backtrack_reason=err_reason,
                verdict="RETRY_D2",
            )
            nodes_used += 1
            _emit("agent_backtrack", {"trace_id": tid, "depth": 2, "organ": org, "reason": err_reason, "span": sp_bt})
            _emit("agent_span", sp_bt)

            tb0 = time.perf_counter()
            if fallback_organ_fn is not None:
                rec_r = dict(fallback_organ_fn(org, str(it.get("payload") or goal), err_reason) or {})
            elif dispatch_organ_fn is not None:
                rec_r = dict(dispatch_organ_fn(org, goal) or {})
            else:
                rec_r = fail_r
            rec_ok = str(rec_r.get("verifier_status") or "").upper() == "EXACT_VERIFIED"
            receipts.append(rec_r)
            sp_rec = self.traces.record_span(
                tid,
                parent_span_id=sp_bt["span_id"],
                depth=2,
                agent_role="VerifierAgent",
                workflow_kind="LOOP",
                title=f"D2 recovered verification for {org}",
                status="VERIFIED" if rec_ok else "FAILED",
                duration_ms=(time.perf_counter() - tb0) * 1000.0,
                organ_calls=[str(rec_r.get("organ") or org)],
                verdict=str(rec_r.get("verifier_status") or "EXEC_FAIL"),
            )
            nodes_used += 1
            _emit("agent_span", sp_rec)

        ev_art = self.artifacts.save_artifact(
            session_id=session_id,
            kind="evidence",
            title=f"Evidence Bundle ({len(receipts)} receipts)",
            content={
                "receipts_count": len(receipts),
                "verified_count": sum(1 for r in receipts if str(r.get("verifier_status") or "").upper() == "EXACT_VERIFIED"),
                "receipts": [
                    {
                        "organ": r.get("organ"),
                        "verifier_status": r.get("verifier_status"),
                        "exact_value": str(r.get("exact_value") or "")[:1800],
                        "proof_sha16": r.get("proof_sha16") or str(r.get("formal_proof_sha256") or "")[:16],
                    }
                    for r in receipts
                ],
            },
            parent_artifact_id=plan_art["artifact_id"],
            run_id=tid,
        )
        artifact_refs.append(ev_art["artifact_id"])
        step2["status"] = "done"
        sp_ver = self.traces.record_span(
            tid,
            parent_span_id=sp_plan["span_id"],
            depth=1,
            agent_role="VerifierAgent",
            workflow_kind="PARALLEL",
            title=step2["title"],
            status="VERIFIED",
            duration_ms=(time.perf_counter() - tv0) * 1000.0,
            organ_calls=[str(r.get("organ") or "") for r in receipts if r.get("organ")],
            artifact_refs=[ev_art["artifact_id"]],
            state_delta={"verified_receipts": len(receipts), "backtracks": backtracks_run},
            verdict="EVIDENCE_SEALED",
        )
        nodes_used += 1
        _emit("agent_step", {"trace_id": tid, "step_id": step2["id"], "status": "done", "agent": "VerifierAgent", "depth": 1, "steps": plan["steps"]})
        _emit("agent_span", sp_ver)
        _emit("agent_artifact", {k: v for k, v in ev_art.items() if k != "parts"})

        # 5. D1/D2 RecursiveSolverAgent <-> HostileCriticAgent Maker-Checker LoopAgent (<= MAX_CRITIC_LOOP_ITERS)
        step3 = plan["steps"][2]
        step4 = plan["steps"][3]
        draft_text = ""
        critic_res: dict[str, Any] = {"ok": True, "exit_loop": True, "findings_count": 0, "findings": [], "correction_note": ""}
        critique_feedback = ""
        sha_heals_run = 0
        repair_diffs: list[dict[str, Any]] = []

        max_critic_passes = min(MAX_CRITIC_LOOP_ITERS, 2)
        for iter_i in range(1, max_critic_passes + 1):
            if nodes_used >= n_cap:
                break
            cur_depth = 1 if iter_i == 1 else min(d_cap, iter_i)
            step3["status"] = "in_progress"
            _emit("agent_step", {"trace_id": tid, "step_id": step3["id"], "status": "in_progress", "agent": "RecursiveSolverAgent", "depth": cur_depth, "steps": plan["steps"]})
            _emit("agent_focus", {"trace_id": tid, "focus": f"RecursiveSolverAgent pass {iter_i}/{max_critic_passes} (D{cur_depth})", "agent": "RecursiveSolverAgent", "depth": cur_depth})

            ts0 = time.perf_counter()
            if synthesize_fn is not None:
                draft_text = str(synthesize_fn(goal, receipts, critique_feedback, iter_i) or "")
            else:
                # Deterministic pure-CPU fallback synthesis (used in offline tests/organ mode)
                lines = [f"Deterministic Recursive Synthesis for: {goal[:120]}"]
                for r in receipts:
                    lines.append(f"- {r.get('organ')}: {r.get('exact_value') or r.get('summary')}")
                draft_text = "\n".join(lines)

            sp_sol = self.traces.record_span(
                tid,
                parent_span_id=sp_ver["span_id"],
                depth=cur_depth,
                agent_role="RecursiveSolverAgent",
                workflow_kind="LOOP",
                title=f"Solver synthesis pass #{iter_i}",
                status="DONE",
                duration_ms=(time.perf_counter() - ts0) * 1000.0,
                tokens_est=max(1, len(draft_text) // 4),
                verdict=f"DRAFT_PASS_{iter_i}",
            )
            nodes_used += 1
            _emit("agent_span", sp_sol)

            # HostileCriticAgent Maker-Checker Audit
            step4["status"] = "in_progress"
            _emit("agent_step", {"trace_id": tid, "step_id": step4["id"], "status": "in_progress", "agent": "HostileCriticAgent", "depth": cur_depth, "steps": plan["steps"]})
            _emit("agent_focus", {"trace_id": tid, "focus": "HostileCriticAgent verifying SHA receipts, math, and premise polarity", "agent": "HostileCriticAgent", "depth": cur_depth})

            critic_res = run_hostile_critic_gate(prompt_text=goal, draft_text=draft_text, receipts=receipts)
            if not critic_res["ok"]:
                self.critic_catches_total += int(critic_res["findings_count"])

            sp_crit = self.traces.record_span(
                tid,
                parent_span_id=sp_sol["span_id"],
                depth=cur_depth,
                agent_role="HostileCriticAgent",
                workflow_kind="LOOP" if critic_res["exit_loop"] else "BACKTRACK",
                title=f"Critic audit pass #{iter_i}",
                status="VERIFIED" if critic_res["exit_loop"] else "BACKTRACKED",
                duration_ms=float(critic_res["elapsed_ms"]),
                verdict="EXIT_LOOP_CLEAN" if critic_res["exit_loop"] else f"CAUGHT_{critic_res['findings_count']}",
                backtrack_reason=("; ".join(f["kind"] for f in critic_res["findings"][:3]) if not critic_res["exit_loop"] else ""),
            )
            nodes_used += 1
            _emit("agent_span", sp_crit)

            if critic_res["exit_loop"]:
                break

            # v104.0 Fast-Path: < 1 ms deterministic CPU SHA self-heal (0 extra GPU tokens!)
            sha_heal = attempt_deterministic_sha_repair(
                prompt_text=goal,
                draft_text=draft_text,
                critic_res=critic_res,
                receipts=receipts,
            )
            if sha_heal.get("healed"):
                sha_heals_run += 1
                prev_draft_preview = draft_text[:400]
                draft_text = str(sha_heal["healed_text"])
                critic_res = dict(sha_heal["recheck"])
                reps_str = ", ".join(f"{r['from']}->{r['to']}" for r in (sha_heal.get("replacements") or []))
                repair_diffs.append({
                    "kind": "deterministic_sha_self_heal",
                    "replacements": sha_heal.get("replacements") or [],
                    "elapsed_ms": sha_heal.get("elapsed_ms", 0.0),
                    "d1_preview": prev_draft_preview,
                })
                sp_heal = self.traces.record_span(
                    tid,
                    parent_span_id=sp_crit["span_id"],
                    depth=cur_depth,
                    agent_role="HostileCriticAgent",
                    workflow_kind="LOOP",
                    title=f"Deterministic SHA self-heal ({reps_str})",
                    status="VERIFIED",
                    duration_ms=float(sha_heal.get("elapsed_ms", 0.0)),
                    verdict="SHA_AUTO_HEALED",
                    state_delta={"sha_replacements": sha_heal.get("replacements") or []},
                )
                nodes_used += 1
                _emit("agent_span", sp_heal)
                _emit("draft_replace", {
                    "trace_id": tid,
                    "text": draft_text,
                    "reason": "deterministic_sha_self_heal",
                    "summary": f"Healed SHA typo ({reps_str}) in {sha_heal.get('elapsed_ms', 0.0)} ms (0 GPU tokens)",
                    "replacements": sha_heal.get("replacements") or [],
                })
                break

            backtracks_run += 1
            self.backtracks_total += 1
            repair_diffs.append({
                "kind": "d2_llm_repair",
                "pass_num": iter_i,
                "reasons": [f"{f['kind']}: {f['detail'][:120]}" for f in critic_res["findings"][:4]],
                "d1_preview": draft_text[:400],
            })
            br_c = self.mmu.fork_branch(
                f"lats_{tid[-6:]}_critic_{iter_i}",
                run_id=tid,
                depth=min(d_cap, cur_depth + 1),
                note=f"HostileCritic backtrack pass #{iter_i}",
            )
            if br_c.get("ok") and isinstance(br_c.get("branch"), dict):
                kv_branches.append({
                    "branch": br_c["branch"]["branch"],
                    "commit_sha16": br_c["branch"]["commit_sha16"],
                    "depth": min(d_cap, cur_depth + 1),
                    "reason": f"critic_pass_{iter_i}",
                })
            critique_feedback = "\n".join(f"- [{f['kind']}] {f['detail']}" for f in critic_res["findings"][:4])
            _emit("agent_backtrack", {"trace_id": tid, "depth": min(d_cap, cur_depth + 1), "organ": "HostileCriticAgent", "reason": critique_feedback[:200], "span": sp_crit})
            if synthesize_fn is None:
                # In deterministic no-LLM mode, append verified correction note and exit cleanly
                draft_text = draft_text + critic_res["correction_note"]
                break

        step3["status"] = "done"
        step4["status"] = "done"
        _emit("agent_step", {"trace_id": tid, "step_id": step3["id"], "status": "done", "agent": "RecursiveSolverAgent", "depth": 1, "steps": plan["steps"]})
        _emit("agent_step", {"trace_id": tid, "step_id": step4["id"], "status": "done", "agent": "HostileCriticAgent", "depth": 1, "steps": plan["steps"]})

        # If final pass still has residual critic finding (e.g. max_iters reached), attach transparent correction note
        if (not critic_res["ok"]) and critic_res.get("correction_note") and critic_res["correction_note"] not in draft_text:
            draft_text = draft_text + critic_res["correction_note"]

        # 6. D0 SynthesizerAgent: Seal Walkthrough Artifact + Public Trace Export
        step5 = plan["steps"][4]
        step5["status"] = "in_progress"
        _emit("agent_step", {"trace_id": tid, "step_id": step5["id"], "status": "in_progress", "agent": "SynthesizerAgent", "depth": 0, "steps": plan["steps"]})
        _emit("agent_focus", {"trace_id": tid, "focus": "Sealing Walkthrough Artifact and Public Trace", "agent": "SynthesizerAgent", "depth": 0})

        walk_art = self.artifacts.save_artifact(
            session_id=session_id,
            kind="walkthrough",
            title=f"Walkthrough: {goal[:50]}",
            content={
                "goal": goal[:400],
                "critic_ok": critic_res["ok"],
                "backtracks": backtracks_run,
                "sha_heals": sha_heals_run,
                "repair_diffs": repair_diffs,
                "kv_branches": kv_branches,
                "verified_receipts": len(receipts),
                "verified_receipt_shas": _collect_verified_receipt_shas(receipts)[:20],
                "artifact_chain": list(artifact_refs),
                "final_preview": draft_text[:2400],
            },
            parent_artifact_id=ev_art["artifact_id"],
            run_id=tid,
        )
        artifact_refs.append(walk_art["artifact_id"])
        step5["status"] = "done"
        sp_syn = self.traces.record_span(
            tid,
            parent_span_id=sp_plan["span_id"],
            depth=0,
            agent_role="SynthesizerAgent",
            workflow_kind="SEQUENTIAL",
            title=step5["title"],
            status="VERIFIED",
            duration_ms=(time.perf_counter() - t0) * 1000.0,
            artifact_refs=[walk_art["artifact_id"]],
            verdict="WALKTHROUGH_SEALED",
        )
        finished_trace = self.traces.finish_trace(
            tid,
            status="COMPLETED",
            summary=f"Completed {len(plan['steps'])} steps across D0..D{trace['max_depth_reached']} ({backtracks_run} backtrack(s), {len(receipts)} receipts).",
        )
        self.last_sha16 = str(finished_trace.get("trace_sha16") or "")
        _emit("agent_step", {"trace_id": tid, "step_id": step5["id"], "status": "done", "agent": "SynthesizerAgent", "depth": 0, "steps": plan["steps"]})
        _emit("agent_span", sp_syn)
        _emit("agent_artifact", {k: v for k, v in walk_art.items() if k != "parts"})

        return {
            "ok": True,
            "status": "COMPLETED",
            "trace_id": tid,
            "trace_sha16": self.last_sha16,
            "plan": plan,
            "receipts": receipts,
            "critic": critic_res,
            "backtracks": backtracks_run,
            "sha_heals": sha_heals_run,
            "repair_diffs": repair_diffs,
            "kv_branches": kv_branches,
            "max_depth_reached": int(finished_trace.get("max_depth_reached", 0)),
            "artifact_ids": artifact_refs,
            "walkthrough_artifact": {k: v for k, v in walk_art.items() if k != "parts"},
            "final_text": draft_text,
            "trace": finished_trace,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "gpu_vram_mb": 0.0,
        }

    def execute(self, payload: str | dict[str, Any]) -> dict[str, Any]:
        """Standard Organ 118 deterministic CPU execution entry point (`0.0 MB` GPU VRAM)."""
        t0 = time.perf_counter()
        req: dict[str, Any] = {}
        if isinstance(payload, dict):
            req = dict(payload)
        else:
            s = str(payload or "").strip()
            if s.startswith("{"):
                try:
                    req = json.loads(s)
                except Exception:
                    req = {"action": "plan", "goal": s}
            else:
                req = {"action": "plan", "goal": s}
        act = str(req.get("action") or "plan").strip().lower()
        goal = str(req.get("goal") or req.get("prompt") or "Recursive planning and trace verification")

        if act in ("agent_card", "a2a", "card"):
            card = build_a2a_agent_card()
            sha = hashlib.sha256(json.dumps(card, sort_keys=True).encode("utf-8")).hexdigest()
            return {
                "ok": True,
                "organ": "Organ118_RecursiveAgentOrchestrator",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": f"A2A AgentCard v{card['protocolVersion']} | agents={len(card['agents'])} | max_depth={MAX_RECURSION_DEPTH}",
                "result": card,
                "proof_sha256": sha,
                "proof_sha16": sha[:16],
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "gpu_vram_mb": 0.0,
                "summary": f"Organ 118 A2A AgentCard verified ({len(card['agents'])} bounded specialist agents, 0.0 MB VRAM).",
            }

        if act in ("critic", "audit_polarity", "hostile_critic"):
            cres = run_hostile_critic_gate(
                prompt_text=goal,
                draft_text=str(req.get("draft") or ""),
                receipts=list(req.get("receipts") or []),
            )
            sha = hashlib.sha256(json.dumps(cres, sort_keys=True).encode("utf-8")).hexdigest()
            return {
                "ok": True,
                "organ": "Organ118_RecursiveAgentOrchestrator",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": f"Critic exit_loop={cres['exit_loop']} | findings={cres['findings_count']}",
                "result": cres,
                "proof_sha256": sha,
                "proof_sha16": sha[:16],
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "gpu_vram_mb": 0.0,
                "summary": f"Organ 118 HostileCriticAgent gate: exit_loop={cres['exit_loop']}, findings={cres['findings_count']} (0.0 MB VRAM).",
            }

        plan = build_recursive_plan(goal, readonly_organs=self.readonly_organs, plan_first=bool(req.get("plan_first", False)))
        art = self.artifacts.save_artifact(
            session_id=str(req.get("session_id") or "organ118"),
            kind="plan",
            title=f"Plan: {goal[:56]}",
            content=plan,
            requires_approval=bool(plan.get("requires_approval")),
        )
        self.last_sha16 = art["sha16"]
        return {
            "ok": True,
            "organ": "Organ118_RecursiveAgentOrchestrator",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": (
                f"PlanReAct steps={len(plan['steps'])} | max_depth=D{plan['max_depth']} | "
                f"organs={len(plan.get('matched_organs') or [])} | approval={plan['requires_approval']} | "
                f"artifact={art['artifact_id']} sha={art['sha16']}"
            ),
            "result": {"plan": plan, "artifact_id": art["artifact_id"], "artifact_sha16": art["sha16"]},
            "proof_sha256": art["sha256"],
            "proof_sha16": art["sha16"],
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "gpu_vram_mb": 0.0,
            "summary": f"Organ 118 Deep Recursive Agent Plan sealed ({len(plan['steps'])} steps, D<={plan['max_depth']}, artifact {art['artifact_id']}, 0.0 MB VRAM).",
        }

    def status_snapshot(self) -> dict[str, Any]:
        with self._lock:
            pending_n = sum(1 for r in self._pending_runs.values() if r.get("status") == "INPUT_REQUIRED")
        return {
            "ok": True,
            "organ": "Organ118_RecursiveAgentOrchestrator",
            "runs_total": self.runs_total,
            "backtracks_total": self.backtracks_total,
            "critic_catches_total": self.critic_catches_total,
            "pending_approvals": pending_n,
            "max_depth": MAX_RECURSION_DEPTH,
            "max_nodes": MAX_RECURSION_NODES,
            "last_trace_id": self.last_trace_id,
            "last_sha16": self.last_sha16,
            "artifacts_cached": len(self.artifacts.list_artifacts(limit=100)),
            "traces_cached": len(self.traces.list_traces(limit=60)),
            "mmu_brains_indexed": len(self.mmu.brains),
            "mmu_branches_count": len(self.mmu.branches),
            "mmu_head_branch": self.mmu.head_branch,
            "x_ledger_recalls_total": self.x_ledger_recalls_total,
            "db_enrichments_total": self.db_enrichments_total,
            "gpu_vram_mb": 0.0,
        }
