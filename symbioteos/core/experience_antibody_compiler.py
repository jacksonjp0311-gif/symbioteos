"""
SymbioteOS v112.0 Core Module: Closed-Loop Experience & Pre-Flight Antibody Compiler
====================================================================================
Pure-CPU (`0.0 MB` extra GPU VRAM), zero-network experience compiler that closes
the open-loop learning gap between post-turn audits (`HostileCritic`, `Organ 47`
citation guard, `NovelEquationAuditor`, `ReceiptPolarityGuard`, `Organ 104`) and
pre-turn cognition:

  - Whenever an audit catches a verified mistake (polarity flip, ungrounded
    citation, novel-equation denominator singularity, sign flip, or unverified
    SHA), this module compiles a compact, SHA-256-sealed Pre-Flight Antibody Card
    persisted outside Git (`%LOCALAPPDATA%\\SymbioteOS\\compiled_antibodies_v112.jsonl`).
  - Before Qwen4 generates Token #0 on future turns, `recall_preflight_antibodies()`
    matches up to 2 domain-scoped antibodies in < 2 ms (< 120 tokens total) so
    SymbioteOS avoids repeating the same failure class across sessions.

Strictly pure CPU (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
from pathlib import Path
from typing import Any

ANTIBODY_SCHEMA = "symbioteos.experience_antibody.v1"

_STOP_WORDS: frozenset[str] = frozenset({
    "the", "and", "for", "that", "this", "with", "from", "into", "what", "when",
    "where", "which", "about", "your", "their", "there", "have", "will", "would",
    "could", "should", "using", "check", "verify", "audit", "claim", "system",
    "exact", "local", "value", "values", "model", "turn", "based", "strict",
})


def default_antibody_store_path() -> Path:
    env_p = str(os.environ.get("SYMBIOTE_ANTIBODY_PATH", "") or "").strip()
    if env_p:
        return Path(env_p).expanduser().resolve()
    local_app = str(os.environ.get("LOCALAPPDATA", "") or "").strip()
    if local_app:
        return (Path(local_app) / "SymbioteOS" / "compiled_antibodies_v112.jsonl").resolve()
    return (Path.home() / ".local" / "share" / "symbioteos" / "compiled_antibodies_v112.jsonl").resolve()


def _extract_trigger_terms(text: str, *, max_terms: int = 10) -> list[str]:
    toks = re.findall(r"[A-Za-z][A-Za-z0-9_.\-]{2,28}", str(text or ""))
    out: list[str] = []
    seen: set[str] = set()
    for t in toks:
        tl = t.lower().strip("._-")
        if len(tl) < 3 or tl in _STOP_WORDS or tl in seen:
            continue
        seen.add(tl)
        out.append(tl)
        if len(out) >= max_terms:
            break
    return out


class ExperienceAntibodyCompiler:
    """
    Persistent SHA-256-sealed Pre-Flight Antibody Memory (`0.0 MB` GPU VRAM).
    Deduplicates by `(domain, failure_class, rule_hash)` so repeated catches strengthen
    antibody priority (`hit_count`) without bloating disk or prompt tokens.
    """

    def __init__(self, store_path: str | Path | None = None, *, max_cards: int = 256) -> None:
        self.store_path = Path(store_path).expanduser().resolve() if store_path is not None else default_antibody_store_path()
        self.max_cards = max(16, int(max_cards))
        self._lock = threading.RLock()
        self.cards: dict[str, dict[str, Any]] = {}
        self.recalls_total: int = 0
        self.compilations_total: int = 0
        self._load()

    def _load(self) -> None:
        with self._lock:
            if not self.store_path.is_file():
                return
            try:
                for ln in self.store_path.read_text(encoding="utf-8", errors="replace").splitlines():
                    s = ln.strip()
                    if not s:
                        continue
                    obj = json.loads(s)
                    if isinstance(obj, dict) and obj.get("antibody_id"):
                        self.cards[str(obj["antibody_id"])] = obj
            except Exception:
                pass

    def _flush(self) -> None:
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        ordered = sorted(
            self.cards.values(),
            key=lambda c: (int(c.get("hit_count", 1)), float(c.get("updated_ts", 0.0))),
            reverse=True,
        )[: self.max_cards]
        tmp = self.store_path.with_suffix(".jsonl.tmp")
        tmp.write_text("\n".join(json.dumps(c, sort_keys=True) for c in ordered) + ("\n" if ordered else ""), encoding="utf-8")
        tmp.replace(self.store_path)

    def compile_antibody(
        self,
        *,
        domain: str,
        failure_class: str,
        exact_rule: str,
        prompt_text: str = "",
        trigger_terms: list[str] | None = None,
        source_auditor: str = "PostAudit",
    ) -> dict[str, Any]:
        """Compile or reinforce a SHA-256-sealed domain-scoped Pre-Flight Antibody Card."""
        dom = str(domain or "GENERAL").strip().upper()
        fcls = re.sub(r"[^A-Z0-9_]+", "_", str(failure_class or "AUDIT_CATCH").strip().upper())[:48] or "AUDIT_CATCH"
        rule = re.sub(r"\s+", " ", str(exact_rule or "").replace("\u2014", ", ").replace("\u2013", "-")).strip()[:220]
        if not rule:
            return {"ok": False, "error": "Empty antibody rule."}

        sig_raw = f"{dom}|{fcls}|{rule.lower()[:96]}"
        aid = "AB_" + hashlib.sha256(sig_raw.encode("utf-8")).hexdigest()[:12]
        terms = list(dict.fromkeys(
            [str(t).lower().strip() for t in (trigger_terms or []) if str(t).strip()]
            + _extract_trigger_terms(prompt_text, max_terms=8)
            + _extract_trigger_terms(rule, max_terms=4)
        ))[:12]

        now = time.time()
        with self._lock:
            existing = self.cards.get(aid)
            if existing is not None:
                existing["hit_count"] = int(existing.get("hit_count", 1)) + 1
                existing["updated_ts"] = round(now, 3)
                merged_terms = list(dict.fromkeys((existing.get("trigger_terms") or []) + terms))[:14]
                existing["trigger_terms"] = merged_terms
                card = existing
            else:
                body = {
                    "schema": ANTIBODY_SCHEMA,
                    "antibody_id": aid,
                    "domain": dom,
                    "failure_class": fcls,
                    "exact_rule": rule,
                    "trigger_terms": terms,
                    "source_auditor": str(source_auditor or "PostAudit"),
                    "hit_count": 1,
                    "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)),
                    "updated_ts": round(now, 3),
                }
                sha = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
                body["antibody_sha256"] = sha
                body["antibody_sha16"] = sha[:16]
                self.cards[aid] = body
                card = body
            self.compilations_total += 1
            self._flush()
            return {"ok": True, "antibody": dict(card), "total_antibodies": len(self.cards), "gpu_vram_mb": 0.0}

    def compile_from_post_audit(
        self,
        *,
        domain: str,
        prompt_text: str,
        claim_audit: dict[str, Any] | None = None,
        prose_cite_guard: dict[str, Any] | None = None,
        peer_review: dict[str, Any] | None = None,
        e_morph_before: float = 0.0,
    ) -> list[dict[str, Any]]:
        """Extract actionable failure classes from post-turn audits and compile persistent antibodies."""
        compiled: list[dict[str, Any]] = []
        if isinstance(prose_cite_guard, dict) and prose_cite_guard.get("flagged"):
            names = ", ".join(str(x) for x in (prose_cite_guard.get("flagged_names") or [])[:3])
            r = self.compile_antibody(
                domain=domain,
                failure_class="UNGROUNDED_CITATION",
                exact_rule=f"Never cite unverified researcher names or papers (e.g. {names}) absent from receipts or prompt; mark literature gaps explicitly.",
                prompt_text=prompt_text,
                source_auditor="Organ47_ProseCitationGuard",
            )
            if r.get("ok"):
                compiled.append(r["antibody"])

        if isinstance(peer_review, dict):
            for f in (peer_review.get("findings") or [])[:3]:
                if not isinstance(f, dict):
                    continue
                fkind = str(f.get("kind") or "PEER_REVIEW_CATCH")
                fdet = str(f.get("detail") or f.get("message") or "")[:180]
                if fdet:
                    r = self.compile_antibody(
                        domain=domain,
                        failure_class=fkind,
                        exact_rule=f"Pre-flight check ({fkind}): {fdet}",
                        prompt_text=prompt_text,
                        source_auditor="NovelEquationOrPeerAuditor",
                    )
                    if r.get("ok"):
                        compiled.append(r["antibody"])

        if isinstance(claim_audit, dict) and int(claim_audit.get("contradiction_count", 0)) > 0:
            for c in (claim_audit.get("contradictions") or [])[:2]:
                if not isinstance(c, dict):
                    continue
                ckind = str(c.get("kind") or "CLAIM_CONTRADICTION")
                cdet = str(c.get("detail") or c.get("reason") or "")[:180]
                if cdet:
                    r = self.compile_antibody(
                        domain=domain,
                        failure_class=ckind,
                        exact_rule=f"Receipt integrity lock ({ckind}): {cdet}",
                        prompt_text=prompt_text,
                        source_auditor="ClaimAudit",
                    )
                    if r.get("ok"):
                        compiled.append(r["antibody"])

        if float(e_morph_before or 0.0) >= 0.40:
            r = self.compile_antibody(
                domain=domain,
                failure_class="POLARITY_OR_RECEIPT_DRIFT",
                exact_rule="Verify exact sign/polarity of every safety gate, Z3 UNSAT verdict, and receipt boolean before writing conclusions.",
                prompt_text=prompt_text,
                source_auditor="ReceiptPolarityGuard",
            )
            if r.get("ok"):
                compiled.append(r["antibody"])

        return compiled

    def recall_preflight_antibodies(
        self,
        prompt_text: str,
        *,
        domain: str = "",
        top_k: int = 2,
    ) -> list[dict[str, Any]]:
        """Fast (< 2 ms, 0.0 MB VRAM) retrieval of up to `top_k` domain-scoped Pre-Flight Antibodies."""
        q_low = str(prompt_text or "").lower()
        q_toks = set(_extract_trigger_terms(q_low, max_terms=24))
        dom_u = str(domain or "").strip().upper()
        if not q_toks and not dom_u:
            return []

        scored: list[tuple[float, dict[str, Any]]] = []
        with self._lock:
            for card in self.cards.values():
                t_set = set(card.get("trigger_terms") or [])
                overlap = len(q_toks & t_set)
                dom_bonus = 1.25 if (dom_u and card.get("domain") == dom_u) else 0.0
                hit_bonus = min(1.0, 0.25 * max(0, int(card.get("hit_count", 1)) - 1))
                score = float(overlap) + dom_bonus + hit_bonus
                if overlap >= 2 or (overlap >= 1 and dom_bonus > 0.0):
                    scored.append((score, card))
            self.recalls_total += 1

        scored.sort(key=lambda x: x[0], reverse=True)
        return [dict(c) for _, c in scored[: max(1, min(3, int(top_k)))]]

    def format_preflight_block(self, prompt_text: str, *, domain: str = "", top_k: int = 2) -> str:
        """Render concise (< 120 tokens) silent pre-flight constraint block for Hop-0 injection."""
        hits = self.recall_preflight_antibodies(prompt_text, domain=domain, top_k=top_k)
        if not hits:
            return ""
        lines = [
            f"- [{h['antibody_id']} | {h['failure_class']} | hits={h['hit_count']}]: {h['exact_rule']}"
            for h in hits
        ]
        return "[COMPILED PRE-FLIGHT ANTIBODIES (Learned From Past Verified Audits; Strictly Obey)]:\n" + "\n".join(lines)

    def status_snapshot(self) -> dict[str, Any]:
        with self._lock:
            by_cls: dict[str, int] = {}
            for c in self.cards.values():
                fc = str(c.get("failure_class") or "OTHER")
                by_cls[fc] = by_cls.get(fc, 0) + 1
            return {
                "ok": True,
                "schema": ANTIBODY_SCHEMA,
                "store_path": str(self.store_path),
                "antibodies_total": len(self.cards),
                "compilations_total": self.compilations_total,
                "recalls_total": self.recalls_total,
                "by_failure_class": by_cls,
                "gpu_vram_mb": 0.0,
            }
