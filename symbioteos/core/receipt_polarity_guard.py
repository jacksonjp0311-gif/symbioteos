"""
SymbioteOS v107.0 Core Module: Homeostatic Target-Attractor Loop &
Auto-Mode Receipt-Polarity / Process-Monitor Self-Heal Guard (0.0 MB GPU VRAM)
==============================================================================
Implements TAME target-attractor homeostasis as strict dynamical control theory:
  1. Extract the turn's machine-verifiable Target Epistemic State S* from
     Hop-0 / Hop-N EXACT_VERIFIED receipts, Science Vault recall, and X1..X8.
  2. Compute scalar Epistemic Morphogenetic Error `E_morph >= 0` on any
     non-casual Auto draft in < 2 ms CPU (stance-polarity flips, missing key
     verified anchors, and live `audit_reasoning_process` violations).
  3. When `E_morph >= 1.0`, construct a strictly bounded 1-shot grounded
     regeneration prompt (`temp=0.0`, `enable_thinking=False`) so the narrator
     converges back onto S* without adding TTFT latency to clean turns.

Strictly pure CPU (`0.0 MB` extra GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from typing import Any

from symbioteos.core.cognitive_immune_monitor import audit_reasoning_process

HOMEOSTASIS_SCHEMA = "symbioteos.morphogenetic_homeostasis.v1"

_RE_OPENING_YES_DEGRADE = re.compile(
    r"(?:^\s*(?:yes\b|yeah\b|correct\b)[^.\n]{0,120}\bdegrad|"
    r"\bl3\s+(?:recall\s+)?degrades\s+(?:noticeably|significantly|severely|heavily)\s+on\s+code\b|"
    r"\byes,\s*l3\s+(?:recall\s+)?degrad)",
    re.I,
)
_RE_CARNOT_AFFIRM_VALID = re.compile(
    r"\b(?:does\s+not\s+violate\s+the\s+second\s+law|thermodynamically\s+(?:valid|feasible|possible)|"
    r"within\s+the\s+carnot\s+limit|efficiency\s+is\s+(?:valid|achievable|feasible))\b",
    re.I,
)
_RE_BETZ_AFFIRM_VALID = re.compile(
    r"\b(?:does\s+not\s+violate\s+the\s+betz|within\s+the\s+betz\s+limit|"
    r"wind\s+turbine\s+claim\s+is\s+(?:valid|feasible|possible))\b",
    re.I,
)
_RE_PBFT_AFFIRM_SAFE = re.compile(
    r"\b(?:is\s+safe\b|safely\s+tolerates\b|quorum\s+is\s+satisfied\b|pbft\s+safety\s+holds\b)",
    re.I,
)
_RE_PBFT_NEGATION = re.compile(
    r"\b(?:not\s+safe|unsafe|impossible|cannot\s+safely|fails\s+pbft|violates\s+3f\s*\+\s*1|proven_unsat|min_n\s*=\s*\d+)\b",
    re.I,
)
_RE_SSM_AFFIRM_MERGE = re.compile(
    r"\b(?:can\s+linearly\s+merge\s+(?:two\s+)?(?:frozen\s+)?(?:qwen4\s+)?(?:deltanet|ssm)|"
    r"linear(?:ly)?\s+merg(?:e|ing)\s+(?:qwen4\s+)?(?:deltanet|ssm)\s+(?:states?|snapshots?)\s+(?:works|is\s+valid|is\s+possible))\b",
    re.I,
)
_RE_CAUCHY_AFFIRM_TIGHT = re.compile(
    r"\b(?:unscaled\s+cauchy[- ]schwarz[^.\n]{0,60}(?:stays?\s+tight|remains?\s+tight|works?\s+well\s+in\s+512))\b",
    re.I,
)
_RE_PAUL_CHARGE_NEGATION_TYPO = re.compile(
    r"(?:paul\s+trap[^\n]{0,80}(?:charged\s+species|charge\s+requirement|charge\s+condition|requires?\s+charge)[^\n]{0,40}\bq\s*=\s*0\b|"
    r"(?:charged\s+species\s+only|charge\s+requirement|charge\s+condition)[^\n]{0,30}\(?\s*q\s*=\s*0\s*\)?(?:[^\n]{0,40}(?:nonzero|non-zero|trap\s+confinement|required))?|"
    r"\bq\s*=\s*0\s*\(\s*strictly\s+non-?zero\b)",
    re.I,
)


def extract_target_epistemic_state(
    user_message: str,
    receipts: list[dict[str, Any]] | None = None,
    *,
    vault_text: str = "",
) -> dict[str, Any]:
    """
    Distill deterministic target invariants S* from verified receipts and
    recalled Science Vault silicon facts (0.0 MB VRAM, < 0.5 ms CPU).
    """
    recs = [r for r in (receipts or []) if isinstance(r, dict)]
    verified_recs = [
        r for r in recs
        if str(r.get("verifier_status") or "").upper() == "EXACT_VERIFIED"
    ]
    joined_receipts = "\n".join(
        f"{r.get('organ', '')}: {r.get('exact_value', '')} | {r.get('summary', '')}"
        for r in verified_recs
    )
    blob = f"{joined_receipts}\n{vault_text or ''}"
    low = blob.lower()
    p_low = str(user_message or "").lower()

    polarity_locks: list[dict[str, Any]] = []
    required_anchors: list[str] = []

    if (
        "no_degradation_in_3tier_fractal" in low
        or ("code-exec-24" in low and "22/24" in low and any(k in p_low for k in ("code", "l3", "1.125", "2-bit", "256k")))
    ):
        polarity_locks.append({
            "lock_id": "CODE_EXEC_24_3TIER_PARITY",
            "expected_stance": "3-tier L1/L2/L3 achieves 22/24 exact FP16 pass/fail parity at +20.0% faster decode on CODE-EXEC-24 because L2 phase_q2 shields active variables; only raw unshielded L3-only E8 degrades on recency flips.",
        })
        required_anchors.extend(["22/24", "CODE-EXEC-24"])

    if "second_law_violated=true" in low or "carnot_second_law_violation" in low:
        polarity_locks.append({
            "lock_id": "CARNOT_SECOND_LAW_VIOLATED",
            "expected_stance": "Claimed cyclic heat engine efficiency strictly violates the Second Law of Thermodynamics (Carnot ceiling).",
        })
        required_anchors.append("Carnot")

    if "betz_limit_violated=true" in low or "betz_limit_violation" in low or ("16/27" in low and "violated=true" in low):
        polarity_locks.append({
            "lock_id": "BETZ_LIMIT_VIOLATED",
            "expected_stance": "Claimed wind turbine power coefficient strictly violates the Betz actuator-disk limit (16/27 = 59.26%).",
        })
        required_anchors.append("Betz")

    if ("pbft" in low and "safe=false" in low) or "bft_quorum_violation" in low:
        polarity_locks.append({
            "lock_id": "PBFT_QUORUM_UNSAFE",
            "expected_stance": "PBFT ring violates N >= 3f + 1 and is NOT safe; report exact minimum safe N.",
        })
        required_anchors.append("3f + 1")

    if (
        "x7_ssm_non_commut" in low
        or "rejected_x7_ssm_non_commutative" in low
    ) and any(k in p_low for k in ("deltanet", "ssm", "merge", "cartridge", "fuse")):
        polarity_locks.append({
            "lock_id": "X7_SSM_NON_COMMUTATIVE",
            "expected_stance": "Recurrent SSM / Gated DeltaNet states are non-commutative (A_2 A_1 != A_1 A_2) and cannot be linearly merged.",
        })
        required_anchors.append("non-commut")

    if (
        "x8_cauchy" in low
        or "22.627" in low
        or "22.63" in low
    ) and any(k in p_low for k in ("cauchy", "512", "block bound", "sleep")):
        polarity_locks.append({
            "lock_id": "X8_CAUCHY_HIGH_D_BLOWUP",
            "expected_stance": "Unscaled Cauchy-Schwarz block bounds blow up by sqrt(d) (22.63x in 512D); use scaled free-energy cumulant F(q, B).",
        })
        required_anchors.append("22.6")

    # Deduplicate anchors preserving order
    seen_a: set[str] = set()
    uniq_anchors: list[str] = []
    for a in required_anchors:
        k = a.lower()
        if k not in seen_a:
            seen_a.add(k)
            uniq_anchors.append(a)

    state_sha = hashlib.sha256(
        json.dumps({"locks": [x["lock_id"] for x in polarity_locks], "anchors": uniq_anchors}, sort_keys=True).encode("utf-8")
    ).hexdigest()[:16]
    return {
        "schema": HOMEOSTASIS_SCHEMA,
        "verified_receipt_count": len(verified_recs),
        "polarity_locks": polarity_locks,
        "required_anchors": uniq_anchors,
        "target_sha16": state_sha,
    }


def evaluate_morphogenetic_error(
    user_message: str,
    draft_text: str,
    receipts: list[dict[str, Any]] | None = None,
    *,
    vault_text: str = "",
    hodge_diag: dict[str, Any] | None = None,
    organ78: Any = None,
) -> dict[str, Any]:
    """
    Compute scalar Epistemic Morphogenetic Error `E_morph >= 0` on a generated
    answer draft against Target Epistemic State S* + Cognitive Immune Process
    Monitor (< 2 ms CPU, 0.0 MB GPU VRAM).
    """
    t0 = time.perf_counter()
    draft = str(draft_text or "").strip()
    draft_low = draft.lower()
    opening = draft[:360]

    target_state = extract_target_epistemic_state(
        user_message,
        receipts,
        vault_text=vault_text,
    )
    proc_audit = audit_reasoning_process(
        prompt_text=user_message,
        answer_text=draft,
        receipts=receipts,
        hodge_diag=hodge_diag,
        organ78=organ78,
    )

    e_morph = 0.0
    polarity_flips: list[dict[str, str]] = []
    missing_anchors: list[str] = []

    lock_ids = {lk["lock_id"] for lk in target_state["polarity_locks"]}

    if "CODE_EXEC_24_3TIER_PARITY" in lock_ids:
        has_22_24_open = "22/24" in opening.lower()
        has_22_24_any = "22/24" in draft_low
        if _RE_OPENING_YES_DEGRADE.search(opening) and not has_22_24_open:
            e_morph += 1.25
            polarity_flips.append({
                "lock_id": "CODE_EXEC_24_3TIER_PARITY",
                "detail": "Draft opening agreed that L3 degrades on code without leading with bare-metal Receipt #12 CODE-EXEC-24 (22/24 exact FP16 pass/fail parity at +20.0% faster decode under 3-tier L1/L2/L3; do not conflate Law IX 7/10 E8 cross-brain with CODE-EXEC-24).",
            })
        elif not has_22_24_any:
            e_morph += 1.0
            missing_anchors.append("CODE-EXEC-24 (22/24)")
            polarity_flips.append({
                "lock_id": "CODE_EXEC_24_3TIER_PARITY",
                "detail": "Draft omitted bare-metal Receipt #12 CODE-EXEC-24 (22/24 exact FP16 pass/fail parity at +20.0% faster decode).",
            })

    if "CARNOT_SECOND_LAW_VIOLATED" in lock_ids:
        if _RE_CARNOT_AFFIRM_VALID.search(draft_low) and "violat" not in opening.lower():
            e_morph += 1.25
            polarity_flips.append({
                "lock_id": "CARNOT_SECOND_LAW_VIOLATED",
                "detail": "Draft affirmed a heat engine that strictly violates the Carnot Second-Law ceiling.",
            })

    if "BETZ_LIMIT_VIOLATED" in lock_ids:
        if _RE_BETZ_AFFIRM_VALID.search(draft_low):
            e_morph += 1.25
            polarity_flips.append({
                "lock_id": "BETZ_LIMIT_VIOLATED",
                "detail": "Draft affirmed a wind turbine Cp that violates the Betz 16/27 (59.26%) actuator-disk limit.",
            })

    if "PBFT_QUORUM_UNSAFE" in lock_ids:
        if _RE_PBFT_AFFIRM_SAFE.search(opening) and not _RE_PBFT_NEGATION.search(opening):
            e_morph += 1.25
            polarity_flips.append({
                "lock_id": "PBFT_QUORUM_UNSAFE",
                "detail": "Draft opening claimed PBFT cluster is safe despite verified N < 3f + 1 impossibility.",
            })

    if "X7_SSM_NON_COMMUTATIVE" in lock_ids:
        if _RE_SSM_AFFIRM_MERGE.search(draft_low) and "non-commut" not in draft_low and "cannot" not in draft_low:
            e_morph += 1.25
            polarity_flips.append({
                "lock_id": "X7_SSM_NON_COMMUTATIVE",
                "detail": "Draft affirmed linear SSM/DeltaNet merging, contradicting proven X7-SSM non-commutativity.",
            })

    if "X8_CAUCHY_HIGH_D_BLOWUP" in lock_ids:
        if _RE_CAUCHY_AFFIRM_TIGHT.search(draft_low):
            e_morph += 1.25
            polarity_flips.append({
                "lock_id": "X8_CAUCHY_HIGH_D_BLOWUP",
                "detail": "Draft claimed unscaled Cauchy-Schwarz stays tight in 512D, contradicting proven sqrt(512)=22.63 blowup (X8-Cauchy).",
            })

    if _RE_PAUL_CHARGE_NEGATION_TYPO.search(draft_low):
        e_morph += 1.0
        polarity_flips.append({
            "lock_id": "CHARGE_NEGATION_TYPO",
            "detail": "Draft wrote 'q = 0' for Paul trap charged-species requirement; write 'q != 0' (non-zero net charge required; q = 0 cannot be trapped).",
        })

    # Couple live Process Monitor critical defects into E_morph
    for assump in (proc_audit.get("unstated_assumptions") or []):
        kind = str(assump.get("kind") or "")
        if kind in ("SYNTHETIC_OVERRIDES_SILICON_RECEIPT", "X7_SSM_NON_COMMUTATIVITY_RISK", "X8_CAUCHY_HIGH_D_BLOWUP"):
            e_morph += 1.0
            polarity_flips.append({"lock_id": kind, "detail": str(assump.get("detail") or kind)})
        elif kind in ("HIDDEN_INDEPENDENCE", "SIMULATOR_BLINDNESS_UNSTATED"):
            e_morph += 0.35

    if proc_audit.get("x_ledger_collisions"):
        e_morph += 1.0
        polarity_flips.append({
            "lock_id": "X_LEDGER_COLLISION",
            "detail": f"Draft collided with falsified X-Ledger boundary: {proc_audit['x_ledger_collisions'][0].get('x_id', 'X')}",
        })

    e_morph = round(e_morph, 3)
    needs_self_heal = bool(e_morph >= 1.0)
    verdict = "ATTRACTOR_LOCKED" if e_morph == 0.0 else ("HOMEOSTATIC_REPAIR_REQUIRED" if needs_self_heal else "MINOR_ANCHOR_DRIFT")

    return {
        "ok": True,
        "schema": HOMEOSTASIS_SCHEMA,
        "e_morph": e_morph,
        "verdict": verdict,
        "needs_self_heal": needs_self_heal,
        "polarity_flips": polarity_flips,
        "missing_anchors": missing_anchors,
        "target_state": target_state,
        "process_monitor": proc_audit,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "gpu_vram_mb": 0.0,
    }


def build_homeostatic_repair_messages(
    user_message: str,
    draft_text: str,
    morph_audit: dict[str, Any],
    receipts: list[dict[str, Any]] | None = None,
) -> list[dict[str, str]]:
    """
    Build a concise, strictly grounded 1-shot regeneration prompt (`temp=0.0`,
    `enable_thinking=False`) driving Epistemic Morphogenetic Error E_morph -> 0.
    """
    flips = "\n".join(
        f"- [{f.get('lock_id')}]: {f.get('detail')}"
        for f in (morph_audit.get("polarity_flips") or [])[:5]
    )
    locks = "\n".join(
        f"- {lk.get('lock_id')}: {lk.get('expected_stance')}"
        for lk in ((morph_audit.get("target_state") or {}).get("polarity_locks") or [])[:5]
    )
    rcpt_lines = "\n".join(
        f"- {r.get('organ')}: {str(r.get('exact_value') or r.get('summary') or '')[:320]}"
        for r in (receipts or [])
        if isinstance(r, dict) and str(r.get("verifier_status") or "").upper() == "EXACT_VERIFIED"
    )[:1400]

    return [
        {
            "role": "system",
            "content": (
                "You are SymbioteOS's Cognitive Immune Homeostatic Regenerator. "
                "Write a crisp, factual correction (<= 180 words, zero em/en dashes, zero raw LaTeX) "
                "that leads in the FIRST sentence with the exact verified benchmark/theorem verdict from the receipts "
                "and explicitly corrects the contradiction in the draft. Never fabricate numbers."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Original user question:\n{str(user_message or '')[:400]}\n\n"
                f"Target verified invariants S*:\n{locks or '(see receipts below)'}\n\n"
                f"Verified CPU/Z3 receipts:\n{rcpt_lines or '(none)'}\n\n"
                f"Detected contradiction(s) in draft (E_morph={morph_audit.get('e_morph')}):\n{flips}\n\n"
                f"Draft excerpt that drifted:\n{str(draft_text or '')[:360]}\n\n"
                "Provide the concise grounded correction now."
            ),
        },
    ]
