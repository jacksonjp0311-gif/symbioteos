"""
SymbioteOS v13.0 Core Module: 3-Tier Cryptographic Memory Palace &
Merkle-Locked Endosymbiotic Debate Swarm.

Architecture:
  1. Tier 2 Provenance-Tagged Cone-Free Semantic Memory Graph:
       - Every stored memory node carries an immutable `epistemic_tag` in
         {"EXACT", "OBSERVED", "HYPOTHESIS", "USER_PIN"}, source turn SHA-256,
         and Law 26 cone-free unit embedding so semantic recall never confuses
         a past hypothesis with a cryptographically verified fact.
  2. Tier 3 Causal Experiment Ledger (`causal_experiment_ledger.jsonl`):
       - Append-only SHA-256-chained ledger recording engineering interventions
         (`change -> metric_before -> metric_after -> p_perm -> epistemic_label -> receipt_sha`)
         for longitudinal institutional memory across weeks and months.
  3. Endosymbiotic Merkle-Locked Debate Swarm:
       - Turns `CROSS_DIVERGED` or high-stakes prompts from a passive badge
         into an actionable 3-role verification protocol:
           Role A (Architect Proposer) -> Role B (Adversarial Skeptic hunting
           confounds, gauge artifacts & counterexamples) -> Role C (Deterministic
           Organ Referee dispatching Organs 16/17/30/31 before stamping claims).
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Callable, Optional

import numpy as np

VALID_EPISTEMIC_TAGS = {"EXACT", "OBSERVED", "HYPOTHESIS", "USER_PIN"}


class CryptographicMemoryPalace:
    """
    3-Tier Tamper-Evident Institutional Memory:
      - Tier 1: Merkle Working Memory DAG (passed in / owned by server)
      - Tier 2: Provenance-Tagged Cone-Free Semantic Graph (`semantic_palace.json`)
      - Tier 3: Hash-Chained Causal Experiment Ledger (`causal_ledger.jsonl`)
    """

    def __init__(self, memory_dir: Path, cone_projector: Optional[Callable[[np.ndarray], np.ndarray]] = None) -> None:
        self.memory_dir = Path(memory_dir)
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        self.palace_path = self.memory_dir / "semantic_palace.json"
        self.causal_path = self.memory_dir / "causal_experiment_ledger.jsonl"
        self.cone_projector = cone_projector
        self.nodes: list[dict[str, Any]] = []
        self.causal_entries: list[dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        if self.palace_path.exists():
            try:
                data = json.loads(self.palace_path.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    self.nodes = data[-500:]
            except Exception:
                self.nodes = []
        if self.causal_path.exists():
            try:
                self.causal_entries = [
                    json.loads(ln)
                    for ln in self.causal_path.read_text(encoding="utf-8").splitlines()
                    if ln.strip()
                ][-300:]
            except Exception:
                self.causal_entries = []

    def _save_nodes(self) -> None:
        self.palace_path.write_text(json.dumps(self.nodes[-500:], indent=2), encoding="utf-8")

    def _embed_norm(self, emb: np.ndarray) -> np.ndarray:
        v = np.asarray(emb, dtype=np.float64).reshape(-1)
        if self.cone_projector is not None:
            return self.cone_projector(v)
        n = max(float(np.linalg.norm(v)), 1e-12)
        return v / n

    def pin_node(
        self,
        text: str,
        emb: np.ndarray,
        *,
        epistemic_tag: str = "USER_PIN",
        source_sha: str = "",
        domain: str = "general",
    ) -> dict[str, Any]:
        tag = str(epistemic_tag).upper()
        if tag not in VALID_EPISTEMIC_TAGS:
            tag = "HYPOTHESIS"
        clean = text.strip()[:800]
        vec = self._embed_norm(emb)
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        body = {"text": clean, "epistemic_tag": tag, "source_sha": source_sha, "domain": domain, "ts": ts}
        node_sha = hashlib.sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        entry = {
            "id": f"mp_{int(time.time() * 1000)}_{node_sha[:6]}",
            **body,
            "node_sha": node_sha,
            "cone_free": self.cone_projector is not None,
            "emb": [round(float(x), 5) for x in vec.tolist()],
        }
        self.nodes.append(entry)
        self._save_nodes()
        return {k: v for k, v in entry.items() if k != "emb"}

    def recall(
        self,
        query_emb: np.ndarray,
        *,
        top_k: int = 3,
        min_cos: float = 0.28,
        allowed_tags: Optional[set[str]] = None,
    ) -> list[dict[str, Any]]:
        if not self.nodes:
            return []
        qv = self._embed_norm(query_emb)
        scored: list[tuple[float, dict[str, Any]]] = []
        for n in self.nodes:
            if allowed_tags and n.get("epistemic_tag") not in allowed_tags:
                continue
            ev = np.asarray(n.get("emb", []), dtype=np.float64)
            if ev.shape != qv.shape:
                continue
            sim = float(np.dot(qv, ev))
            if sim >= min_cos:
                scored.append((sim, n))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {
                "id": m["id"],
                "text": m["text"],
                "epistemic_tag": m["epistemic_tag"],
                "source_sha": m.get("source_sha", ""),
                "node_sha": m["node_sha"],
                "domain": m.get("domain", "general"),
                "cos": round(sim, 4),
            }
            for sim, m in scored[:top_k]
        ]

    def record_causal_experiment(
        self,
        change_desc: str,
        metric_name: str,
        metric_before: float,
        metric_after: float,
        *,
        p_perm: Optional[float] = None,
        epistemic_label: str = "OBSERVED",
        receipt_sha: str = "",
    ) -> dict[str, Any]:
        prev_hash = self.causal_entries[-1]["chain_sha256"] if self.causal_entries else "GENESIS_CAUSAL"
        entry = {
            "idx": len(self.causal_entries) + 1,
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "change": change_desc[:220],
            "metric": metric_name,
            "before": round(float(metric_before), 5),
            "after": round(float(metric_after), 5),
            "delta": round(float(metric_after - metric_before), 5),
            "p_perm": round(float(p_perm), 5) if p_perm is not None else None,
            "epistemic_label": str(epistemic_label).upper(),
            "receipt_sha": receipt_sha,
            "prev_sha256": prev_hash,
        }
        entry["chain_sha256"] = hashlib.sha256(json.dumps(entry, sort_keys=True).encode("utf-8")).hexdigest()[:24]
        self.causal_entries.append(entry)
        with open(self.causal_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
        return entry

    def verify_causal_chain(self) -> bool:
        prev = "GENESIS_CAUSAL"
        for e in self.causal_entries:
            if e.get("prev_sha256") != prev:
                return False
            check = {k: v for k, v in e.items() if k != "chain_sha256"}
            expected = hashlib.sha256(json.dumps(check, sort_keys=True).encode("utf-8")).hexdigest()[:24]
            if e.get("chain_sha256") != expected:
                return False
            prev = expected
        return True

    def summary(self) -> dict[str, Any]:
        tag_counts: dict[str, int] = {}
        for n in self.nodes:
            t = str(n.get("epistemic_tag", "HYPOTHESIS"))
            tag_counts[t] = tag_counts.get(t, 0) + 1
        return {
            "semantic_nodes": len(self.nodes),
            "by_epistemic_tag": tag_counts,
            "causal_experiments": len(self.causal_entries),
            "causal_chain_valid": self.verify_causal_chain(),
            "latest_causal_sha": self.causal_entries[-1]["chain_sha256"] if self.causal_entries else "EMPTY",
        }


class EndosymbioticDebateSwarm:
    """
    Merkle-Locked 3-Role Adversarial Debate Protocol:
      1. Architect Proposer: formulates concrete hypotheses / claims
      2. Adversarial Skeptic: explicitly hunts for gauge artifacts, confounds,
         missing controls, and falsifiable counterexamples
      3. Deterministic Organ Referee: executes verifiable checks via Organ 16/17/30/31
         and stamps every surviving claim `[EXACT]`, `[OBSERVED]`, or `[OPEN]`.
    """

    def __init__(self, organ_dispatcher: Callable[[str, str], dict[str, Any]]) -> None:
        self.dispatch = organ_dispatcher

    def adjudicate_claims(self, claims: list[dict[str, Any]]) -> dict[str, Any]:
        """
        Deterministic Referee pass over structured debate claims:
        Each claim dict may supply `claim`, `skeptic_challenge`, and optional
        `organ` + `payload` for deterministic verification.
        """
        verdicts = []
        exact_cnt = 0
        rejected_cnt = 0
        open_cnt = 0
        for idx, c in enumerate(claims):
            text = str(c.get("claim", "")).strip()
            challenge = str(c.get("skeptic_challenge", "")).strip()
            org = str(c.get("organ", "")).strip()
            payload = str(c.get("payload", "")).strip()
            if org and payload:
                res = self.dispatch(org, payload)
                vstat = str(res.get("verifier_status", "EXEC_FAIL"))
                if vstat == "EXACT_VERIFIED":
                    label = "EXACT"
                    exact_cnt += 1
                elif vstat == "UNSAT":
                    label = "REFUTED_UNSAT"
                    rejected_cnt += 1
                else:
                    label = "OPEN"
                    open_cnt += 1
                verdicts.append({
                    "id": idx + 1,
                    "claim": text,
                    "skeptic_challenge": challenge,
                    "organ": res.get("organ", org),
                    "verifier_status": vstat,
                    "exact_value": res.get("exact_value"),
                    "epistemic_label": label,
                })
            else:
                open_cnt += 1
                verdicts.append({
                    "id": idx + 1,
                    "claim": text,
                    "skeptic_challenge": challenge,
                    "organ": None,
                    "verifier_status": "UNVERIFIED_PROSE",
                    "exact_value": None,
                    "epistemic_label": "OPEN",
                })
        out = {
            "ok": True,
            "total_claims": len(verdicts),
            "exact_verified": exact_cnt,
            "refuted_unsat": rejected_cnt,
            "open_unverified": open_cnt,
            "verdicts": verdicts,
        }
        sha = hashlib.sha256(json.dumps(out, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        out["debate_sha256"] = sha
        out["receipt_sha256"] = sha
        return out
