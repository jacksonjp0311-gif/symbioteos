"""
SymbioteOS v61.0 Core Module: Hostile Peer-Reviewer Council (Two-Pass Adversarial Audit)
========================================================================================
Pure-CPU deterministic receipt-alignment verifier + optional second-pass hostile LLM review:
  1. Deterministic Receipt Alignment Audit (< 1 ms, 0.0 MB VRAM):
     Cross-checks Pass 1 draft prose directly against raw organ receipts (`defaults_used`,
     `model_assumptions`, `verifier_status`) to catch:
       - Default solar Wien (5778 K) or default 20 um slit misattributed to user lab setups
       - 1D diatomic phononic chain overclaimed as a verified 2D square/Penrose crystal
       - EXEC_FAIL organ receipts misrepresented as verified
  2. Optional Second-Pass Hostile LLM Prompt Builder (`peer_review=True` on `/api/chat_stream`):
     Builds an adversarial zero-loyalty reviewer prompt that audits Pass 1 strictly against
     the sealed Merkle receipts before final delivery.

Strictly 0.0 MB extra GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import re
import time
from typing import Any


class HostilePeerReviewCouncil:
    """Adversarial receipt-alignment & optional two-pass hostile peer-review engine."""

    @staticmethod
    def audit_against_receipts(
        prose_text: str,
        receipts: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Deterministic CPU hostile cross-check of Pass 1 prose against raw executed organ receipts."""
        t0 = time.perf_counter()
        txt = str(prose_text or "")
        low = txt.lower()
        findings: list[dict[str, str]] = []
        succeeded_organs = {
            str(r.get("organ") or "")
            for r in (receipts or [])
            if isinstance(r, dict) and str(r.get("verifier_status") or "") == "EXACT_VERIFIED"
        }

        for r in (receipts or []):
            if not isinstance(r, dict):
                continue
            org = str(r.get("organ") or "")
            status = str(r.get("verifier_status") or "")
            summary = str(r.get("summary") or "")
            s_low = summary.lower()

            # 1. Solar blackbody default misattribution (5778 K Sun -> 300 K room temp)
            if "blackbody_temp_k=5778.0_k_sun_default" in s_low:
                if re.search(r"501(?:\.\d+)?\s*nm[^.;\n]{0,45}300\s*k", low) and not re.search(r"5778\s*k|9\.66\s*um|not\s+300\s*k", low):
                    findings.append({
                        "kind": "DEFAULT_TEMP_BLEED",
                        "organ": org,
                        "detail": "Organ 84 used its default solar temperature (5778 K -> 501.5 nm), NOT 300 K (exact 300 K Wien peak is 9.66 um).",
                    })

            # 2. Default 20 um slit misattribution to nanoscale slit (< 1 um)
            if "slit_width_um=20.0_um" in s_low:
                if re.search(r"3\.05\s*(?:deg|degrees)[^.\n]{0,60}(?:100\s*nm|nanometer\s+slit)", low) or re.search(r"(?:100\s*nm\s+slit)[^.\n]{0,60}3\.05\s*(?:deg|degrees)", low):
                    findings.append({
                        "kind": "DEFAULT_SLIT_BLEED",
                        "organ": org,
                        "detail": "Organ 84 computed 3.05 deg using its default 20 um slit, NOT a 100 nm slit (1064 nm light cannot produce a Fraunhofer minimum through a 100 nm slit because lambda > a).",
                    })

            # 3. 1D diatomic phononic chain misstated as 2D square/Penrose lattice in Organ 86
            if "1d diatomic chain" in s_low and org == "Organ86_MaterialsLab":
                if re.search(r"square[- ]lattice\s+phononic\s+crystal[^.\n]{0,60}7\.38", low) and "1d" not in low:
                    findings.append({
                        "kind": "MODEL_DIMENSIONALITY_OVERCLAIM",
                        "organ": org,
                        "detail": "Organ 86 computed a 1D diatomic chain phononic gap (7.38-11.27 THz), NOT a 2D square-lattice phononic crystal. Use Organ93_FieldPDE for actual 2D Penrose/square wave eigenmodes.",
                    })

            # 4. EXEC_FAIL misrepresented without mentioning error/rejection (skip if organ self-healed to EXACT_VERIFIED later in same turn!)
            if status == "EXEC_FAIL" and org and org not in succeeded_organs:
                org_short = org.split("_")[0].lower()
                if re.search(rf"{re.escape(org_short)}[^.\n]{{0,35}}(?:verified|confirmed|proved)", low) and not any(
                    w in low for w in ("fail", "error", "mismatch", "reject", "not run", "did not", "unverified")
                ):
                    findings.append({
                        "kind": "FAILED_RECEIPT_OVERCLAIM",
                        "organ": org,
                        "detail": f"{org} returned EXEC_FAIL in this turn and must not be cited as verified.",
                    })

        # 5. v97.0 SHA-Receipt Grounding Guard (< 1 ms CPU): catch fabricated or scrambled SHA-256 hex citations!
        valid_shas: set[str] = set()
        valid_sha_labels: list[str] = []
        expanded_receipts: list[dict[str, Any]] = []
        for r in (receipts or []):
            if not isinstance(r, dict):
                continue
            expanded_receipts.append(r)
            for rf in (r.get("reflex_receipts") or []):
                if isinstance(rf, dict):
                    expanded_receipts.append(rf)

        for r in expanded_receipts:
            org = str(r.get("organ") or "UnknownOrgan")
            cy_lbl = str(r.get("reflex_cytokine") or "").strip()
            candidates: list[str] = []
            for k in ("proof_sha256", "proof_sha16", "formal_proof_sha256", "receipt_sha256", "sha256", "proof_sha"):
                v = str(r.get(k) or "").strip().lower()
                if re.fullmatch(r"[0-9a-f]{6,64}", v):
                    candidates.append(v)
            sub_res = r.get("result")
            if isinstance(sub_res, dict):
                for k in ("proof_sha256", "proof_sha16", "formal_proof_sha256", "sha256"):
                    v = str(sub_res.get(k) or "").strip().lower()
                    if re.fullmatch(r"[0-9a-f]{6,64}", v):
                        candidates.append(v)
            for txt_field in (str(r.get("exact_value") or ""), str(r.get("summary") or "")):
                for m_sh in re.finditer(r"\bsha(?:[-_]?256)?[:=\s]+([0-9a-f]{6,64})\b", txt_field, re.I):
                    candidates.append(m_sh.group(1).lower())
            for h in candidates:
                valid_shas.add(h)
            if candidates:
                best_h = max(candidates, key=len)[:16]
                tag = f"{org}({cy_lbl})" if cy_lbl else org
                entry = f"{tag}={best_h}"
                if entry not in valid_sha_labels:
                    valid_sha_labels.append(entry)

        if valid_shas:
            cited_bad: list[str] = []
            for m_cite in re.finditer(
                r"\bsha(?:[-_]?256)?(?:\s+(?:certificate|hash|receipt|proof|digest|id))?[:=\s]+`?([0-9a-f]{6,64})`?",
                txt,
                re.I,
            ):
                tok_h = m_cite.group(1).lower()
                if not any(vs.startswith(tok_h) or tok_h.startswith(vs) for vs in valid_shas):
                    if tok_h not in cited_bad:
                        cited_bad.append(tok_h)
            if cited_bad:
                findings.append({
                    "kind": "UNVERIFIED_SHA_CITATION",
                    "organ": "HostilePeerReviewCouncil",
                    "detail": (
                        f"Prose cited SHA prefix(es) {', '.join(cited_bad[:4])} that do NOT match any sealed receipt "
                        f"from this turn. Actual verified receipt SHAs: {', '.join(valid_sha_labels[:6])}."
                    ),
                })
        else:
            phantom_shas = [
                m_c.group(1).lower()
                for m_c in re.finditer(
                    r"\b(?:formal\s+proof|proof|receipt|certificate)\s+sha(?:[-_]?256)?[:=\s]+`?([0-9a-f]{6,64})`?",
                    txt,
                    re.I,
                )
            ]
            if phantom_shas:
                findings.append({
                    "kind": "UNVERIFIED_SHA_CITATION",
                    "organ": "HostilePeerReviewCouncil",
                    "detail": (
                        f"Prose cited proof/receipt SHA prefix(es) {', '.join(phantom_shas[:4])}, "
                        "but 0 sealed SHA receipts were produced in this turn."
                    ),
                })

        note = ""
        if findings:
            bullets = "\n".join(f"- [{f['kind']} | {f['organ']}]: {f['detail']}" for f in findings[:4])
            note = f"\n\n**[Hostile Peer-Review Council]** Deterministic receipt audit caught {len(findings)} alignment issue(s):\n{bullets}"

        return {
            "ok": len(findings) == 0,
            "findings_count": len(findings),
            "findings": findings,
            "review_note": note,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "gpu_vram_mb": 0.0,
        }

    @staticmethod
    def build_hostile_llm_review_messages(
        user_message: str,
        pass1_reply: str,
        receipts: list[dict[str, Any]],
    ) -> list[dict[str, str]]:
        """Build a zero-loyalty adversarial reviewer prompt for opt-in Two-Pass Peer Review."""
        rec_lines = "\n".join(
            f"- {r.get('organ')} [{r.get('verifier_status')}]: {str(r.get('summary', ''))[:320]}"
            for r in (receipts or [])[:8]
        ) or "(no organs executed)"
        sys_p = (
            "You are SymbioteOS Hostile Peer-Reviewer (Two-Pass Science Council). "
            "You have ZERO loyalty to Pass 1. Compare Pass 1 strictly against the sealed Merkle organ receipts below. "
            "Hunt ONLY for concrete errors: misread default parameters (e.g. 5778 K Sun vs 300 K), "
            "unverified mental math contradicting physics, overclaimed 1D->2D model assumptions, or ungrounded scholar names. "
            "If Pass 1 is physically and mathematically sound against the receipts, reply with ONLY `PEER_REVIEW_CLEAR`. "
            "Otherwise list 1-3 terse bullet points stating ONLY concrete proven flaws (no em-dashes, no raw LaTeX)."
        )
        usr_p = (
            f"USER QUESTION:\n{user_message[:900]}\n\n"
            f"SEALED MERKLE RECEIPTS:\n{rec_lines}\n\n"
            f"PASS 1 DRAFT TO ATTACK:\n{pass1_reply[:2400]}\n\n"
            "Verdict (`PEER_REVIEW_CLEAR` or 1-3 concrete proven flaws):"
        )
        return [{"role": "system", "content": sys_p}, {"role": "user", "content": usr_p}]
