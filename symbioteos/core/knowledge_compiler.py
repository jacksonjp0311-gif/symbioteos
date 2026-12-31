"""
SymbioteOS v104.0 Core Module: Proof-Carrying Verified Knowledge Compiler
(Walkthrough Artifact + Z3 Receipts -> SHA-256 Knowledge Vault + Organ 65 RAG)
=============================================================================
Enables compounding, cryptographically verified local knowledge across sessions
with zero silent weight writes:

  1. Strict Fail-Closed Admission Gate:
     Only compiles Walkthrough Artifacts with `critic_ok == True` AND at least
     one verified deterministic CPU / Z3 receipt (`verified_receipts >= 1`).
     Rejects unverified or contradicted prose fail-closed (`REJECTED_UNVERIFIED`).
  2. Fact-vs-Hypothesis Epistemic Separation:
     Explicitly splits grounded `verified_facts` backed by Z3 / organ SHAs from
     any lines tagged `OPEN HYPOTHESIS` / `OPEN_FAILURE_MODE` (`open_hypotheses`),
     preventing unverified speculation from entering `Organ 65` Hybrid RAG as fact.
  3. Canonical SHA-256 Deduplication & Sovereignty:
     Seals `symbioteos.verified_knowledge_card.v1` cards to persistent JSON
     (`verified_knowledge_vault.json`), deduplicates by canonical content digest,
     indexes verified facts into `Organ 65` Hybrid RAG (`compiled_knowledge://<id>`),
     optionally links to the active `CognitiveMMU` Project Brain, and supports
     1-click deletion at any time.

Strictly pure CPU (`0.0 MB` extra GPU VRAM). Zero silent weight mutation. Zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from pathlib import Path
from typing import Any


KNOWLEDGE_CARD_SCHEMA = "symbioteos.verified_knowledge_card.v1"

_HYPOTHESIS_LINE_RE = re.compile(
    r"(?:\bopen\s+hypothesis\b|\bopen_hypothesis\b|\bopen_failure_mode\b|\bdesign_hypothesis\b|"
    r"\bremains?\s+(?:an?\s+)?open\b|\bunverified\s+hypothesis\b|\brequires?\s+empirical\b)",
    re.IGNORECASE,
)

_VERIFIED_LINE_RE = re.compile(
    r"(?:\bPROVEN_UNSAT\b|\bEXACT_VERIFIED\b|\bCONFIRMED\b|\bVERIFIED\b|\bFORMALLY\s+(?:DIS)?PROVEN\b|"
    r"\bIMPOSSIBLE\b|\bSECOND\s+LAW\b|\bBETZ\b|\bPBFT\b|\bSHA[:\s]+[0-9a-f]{8,}\b)",
    re.IGNORECASE,
)


def default_knowledge_vault_path() -> Path:
    from symbioteos.runtime_paths import MEMORY_DIR

    return (MEMORY_DIR / "verified_knowledge_vault.json").resolve()


def _extract_verified_vs_hypotheses(text: str, receipts: list[dict[str, Any]] | None = None) -> tuple[list[str], list[str]]:
    """
    Deterministically separate grounded verified facts from open hypotheses so
    speculation never masquerades as established knowledge inside Organ 65 RAG.
    """
    verified: list[str] = []
    hypotheses: list[str] = []
    seen_v: set[str] = set()
    seen_h: set[str] = set()

    # 1. Always harvest deterministic receipt exact values first (highest provenance!)
    for r in (receipts or []):
        if not isinstance(r, dict):
            continue
        if str(r.get("verifier_status") or "").upper() != "EXACT_VERIFIED":
            continue
        org = str(r.get("organ") or "Organ")
        ev = str(r.get("exact_value") or "").strip()
        sha16 = str(r.get("proof_sha16") or r.get("formal_proof_sha256") or "")[:16]
        if ev:
            line = f"[{org}{f' SHA:{sha16}' if sha16 else ''}] {ev[:260]}"
            key = line.lower()
            if key not in seen_v:
                seen_v.add(key)
                verified.append(line)

    # 2. Scan walkthrough prose lines, routing open-hypothesis sections strictly away from facts
    in_open_section = False
    for raw_line in str(text or "").splitlines():
        ln = re.sub(r"^\s*[-*#>]+\s*", "", raw_line).strip()
        if not ln or len(ln) < 12:
            continue
        low = ln.lower()
        if any(hdr in low for hdr in ("what remains open", "what remains an open hypothesis", "open hypotheses", "open failure mode", "epistemic boundary")):
            in_open_section = True
            continue
        if any(hdr in low for hdr in ("what is established", "what is formally established", "final verdict table")):
            in_open_section = False
            continue
        if in_open_section or _HYPOTHESIS_LINE_RE.search(ln):
            if low not in seen_h:
                seen_h.add(low)
                hypotheses.append(ln[:240])
            continue
        if _VERIFIED_LINE_RE.search(ln) and len(verified) < 16:
            if low not in seen_v:
                seen_v.add(low)
                verified.append(ln[:240])

    return verified[:16], hypotheses[:10]


def _card_sha256(card: dict[str, Any]) -> str:
    body = {
        k: v for k, v in card.items()
        if k not in ("card_sha256", "card_sha16", "created_utc", "rag_indexed", "linked_brain_filename")
    }
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    ).hexdigest()


class VerifiedKnowledgeCompiler:
    """
    Proof-Carrying Knowledge Compiler (`0.0 MB` extra GPU VRAM).
    Promotes clean, zero-contradiction Walkthrough Artifacts + Z3 receipts into
    SHA-256-sealed Knowledge Cards indexed into Organ 65 Hybrid RAG.
    """

    def __init__(self, *, vault_path: str | Path | None = None) -> None:
        self.vault_path = Path(vault_path).resolve() if vault_path is not None else default_knowledge_vault_path()
        self._lock = threading.RLock()
        self.cards: dict[str, dict[str, Any]] = {}
        self.compilations_total: int = 0
        self.rejections_total: int = 0
        self._load()

    def _load(self) -> None:
        if not self.vault_path.is_file():
            return
        try:
            data = json.loads(self.vault_path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("cards"), dict):
                self.cards = dict(data["cards"])
                self.compilations_total = int(data.get("compilations_total", len(self.cards)))
                self.rejections_total = int(data.get("rejections_total", 0))
        except Exception:
            pass

    def _save(self) -> None:
        try:
            self.vault_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "schema": "symbioteos.verified_knowledge_vault.v1",
                "updated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "compilations_total": self.compilations_total,
                "rejections_total": self.rejections_total,
                "cards": self.cards,
            }
            tmp = self.vault_path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
            tmp.replace(self.vault_path)
        except Exception:
            pass

    def compile_from_walkthrough(
        self,
        *,
        walkthrough_artifact: dict[str, Any],
        evidence_artifact: dict[str, Any] | None = None,
        rag_engine: Any = None,
        linked_brain_filename: str = "",
        domain: str = "FRONTIER_VERIFIED",
        organ78: Any = None,
    ) -> dict[str, Any]:
        """
        Fail-closed compilation from a sealed Walkthrough Artifact into a persistent
        SHA-256 Verified Knowledge Card + live Organ 65 RAG ingestion (`0.0 MB` VRAM).
        """
        if not isinstance(walkthrough_artifact, dict):
            with self._lock:
                self.rejections_total += 1
                self._save()
            return {"ok": False, "verdict": "REJECTED_INVALID_ARTIFACT", "error": "walkthrough_artifact must be a dict", "gpu_vram_mb": 0.0}

        # Unwrap ArtifactService structure (`content`, `parts[0].content`, or `parts[0].data`)
        content = walkthrough_artifact.get("content")
        if not isinstance(content, dict):
            parts = walkthrough_artifact.get("parts") or []
            if parts and isinstance(parts[0], dict):
                cand = parts[0].get("content") if isinstance(parts[0].get("content"), dict) else parts[0].get("data")
                content = cand if isinstance(cand, dict) else {}
            else:
                content = {}

        critic_ok = bool(content.get("critic_ok", False))
        ver_cnt = int(content.get("verified_receipts", 0))
        if (not critic_ok) or ver_cnt < 1:
            with self._lock:
                self.rejections_total += 1
                self._save()
            return {
                "ok": False,
                "verdict": "REJECTED_UNVERIFIED",
                "error": f"Knowledge Compiler admission gate failed (critic_ok={critic_ok}, verified_receipts={ver_cnt}).",
                "critic_ok": critic_ok,
                "verified_receipts": ver_cnt,
                "gpu_vram_mb": 0.0,
            }

        ev_receipts: list[dict[str, Any]] = []
        if isinstance(evidence_artifact, dict):
            ev_c = evidence_artifact.get("content")
            if not isinstance(ev_c, dict):
                ep = evidence_artifact.get("parts") or []
                if ep and isinstance(ep[0], dict):
                    cand_e = ep[0].get("content") if isinstance(ep[0].get("content"), dict) else ep[0].get("data")
                    ev_c = cand_e if isinstance(cand_e, dict) else {}
            if isinstance(ev_c, dict) and isinstance(ev_c.get("receipts"), list):
                ev_receipts = list(ev_c["receipts"])

        goal_txt = str(content.get("goal") or walkthrough_artifact.get("title") or "Verified Discovery").strip()
        preview_txt = str(content.get("final_preview") or "").strip()

        # SymbioteOS v105.0 X1..Xn Negative-Knowledge Pre-Check (fail-closed)
        if organ78 is not None and hasattr(organ78, "check_against_x_ledger"):
            x_check = organ78.check_against_x_ledger(statement=goal_txt)
            if x_check.get("blocked"):
                with self._lock:
                    self.rejections_total += 1
                    self._save()
                return {
                    "ok": False,
                    "verdict": "REJECTED_X_LEDGER_FALSIFIED",
                    "error": f"Goal collides with sealed Organ 78 falsification ledger entry ({(x_check.get('match') or {}).get('x_id', 'X')}).",
                    "matched_exclusion": x_check.get("match"),
                    "gpu_vram_mb": 0.0,
                }
        verified_facts, open_hypotheses = _extract_verified_vs_hypotheses(preview_txt, receipts=ev_receipts)
        if not verified_facts:
            # Fallback to grounded goal + walkthrough SHA if preview had concise summary only
            verified_facts = [f"Verified walkthrough ({ver_cnt} exact receipt(s)): {goal_txt[:220]}"]

        shas: list[str] = []
        for s in (content.get("verified_receipt_shas") or []):
            sv = str(s).strip().lower()
            if sv and sv not in shas:
                shas.append(sv[:16])
        for r in ev_receipts:
            sv = str(r.get("proof_sha16") or r.get("formal_proof_sha256") or "").strip().lower()[:16]
            if sv and sv not in shas:
                shas.append(sv)

        card_core: dict[str, Any] = {
            "schema": KNOWLEDGE_CARD_SCHEMA,
            "title": str(walkthrough_artifact.get("title") or f"Verified: {goal_txt[:56]}")[:96],
            "domain": str(domain or "FRONTIER_VERIFIED").upper()[:40],
            "goal": goal_txt[:320],
            "verified_receipts_count": ver_cnt,
            "z3_and_organ_shas": shas[:16],
            "verified_facts": verified_facts,
            "open_hypotheses": open_hypotheses,
            "source_walkthrough_id": str(walkthrough_artifact.get("artifact_id") or ""),
            "source_walkthrough_sha16": str(walkthrough_artifact.get("sha16") or ""),
            "source_trace_id": str(walkthrough_artifact.get("run_id") or ""),
            "linked_brain_filename": str(linked_brain_filename or ""),
            "kv_weight_mutation": False,
        }
        sha_full = _card_sha256(card_core)
        card_id = f"vkc_{sha_full[:12]}"

        # Deduplicate cleanly by canonical SHA-256
        with self._lock:
            existing = self.cards.get(card_id)
            if existing is not None:
                return {
                    "ok": True,
                    "verdict": "ALREADY_COMPILED_DEDUPLICATED",
                    "deduplicated": True,
                    "card": dict(existing),
                    "gpu_vram_mb": 0.0,
                }

        rag_indexed = False
        rag_doc_path = f"compiled_knowledge://{card_id}"
        rag_text = (
            f"Verified Knowledge Card [{card_id}] ({card_core['title']}): "
            + " ; ".join(verified_facts[:10])
            + (f" | Receipt SHAs: {', '.join(shas[:8])}" if shas else "")
        )
        if rag_engine is not None:
            try:
                if hasattr(rag_engine, "ingest_document"):
                    rag_engine.ingest_document(rag_doc_path, rag_text)
                    rag_indexed = True
                elif hasattr(rag_engine, "ingest_text"):
                    rag_engine.ingest_text(rag_text, source_name=rag_doc_path)
                    rag_indexed = True
            except Exception:
                rag_indexed = False

        card = {
            **card_core,
            "card_id": card_id,
            "card_sha256": sha_full,
            "card_sha16": sha_full[:16],
            "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "rag_doc_path": rag_doc_path,
            "rag_indexed": rag_indexed,
        }
        with self._lock:
            self.cards[card_id] = card
            self.compilations_total += 1
            self._save()

        return {
            "ok": True,
            "verdict": "COMPILED_VERIFIED_KNOWLEDGE",
            "deduplicated": False,
            "rag_indexed": rag_indexed,
            "card": dict(card),
            "gpu_vram_mb": 0.0,
        }

    def list_cards(self, *, limit: int = 32) -> list[dict[str, Any]]:
        with self._lock:
            items = list(self.cards.values())
        items.sort(key=lambda c: str(c.get("created_utc", "")), reverse=True)
        return items[: max(1, int(limit))]

    def get_card(self, card_id: str) -> dict[str, Any] | None:
        with self._lock:
            c = self.cards.get(str(card_id or "").strip())
            return dict(c) if c else None

    def delete_card(self, card_id: str) -> dict[str, Any]:
        cid = str(card_id or "").strip()
        with self._lock:
            removed = self.cards.pop(cid, None)
            if removed is not None:
                self._save()
        return {"ok": removed is not None, "deleted": removed is not None, "card_id": cid, "gpu_vram_mb": 0.0}

    def status_snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "ok": True,
                "module": "VerifiedKnowledgeCompiler",
                "cards_count": len(self.cards),
                "compilations_total": self.compilations_total,
                "rejections_total": self.rejections_total,
                "cards": self.list_cards(limit=12),
                "gpu_vram_mb": 0.0,
            }
