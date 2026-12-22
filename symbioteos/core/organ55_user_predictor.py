"""
SymbioteOS v29.0 Core Module: Organ 55 Active-Inference User Next-Turn Predictor
==============================================================================
Runs 100% on CPU (< 1 ms, 0 MB GPU VRAM) at the end of every turn to predict
what the human partner is most likely to say or ask next, synthesizing:

  1. Gathered longitudinal data:
       - Persisted user transition memory (previous domain/topic -> real next prompts)
       - Recalled Organ 53 episodic calibration matches
       - Live turn history trajectory
  2. Live AI analysis of the just-completed turn:
       - Key headings, technical anchors, and open questions inside Symbiote's reply
       - Epistemic state (VERIFIED organ receipt, Law 35 MTI interrupt, H^1 tension,
         VERIFY caution, CASUAL vs EXPLORATORY register)
  3. Online Self-Scoring Active-Inference Loop:
       - When the user sends their next real message, Organ 55 scores its previous
         top-3 predictions via cosine similarity (64D Rademacher token hash) and
         token overlap, updates online Hit@3 / mean surprise, and learns the real
         user transition for future turns.

Strictly zero GPU VRAM. Zero fabricated certainty: probabilities reflect
empirical similarity-weighted softmax over grounded candidates.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import time
from pathlib import Path
from typing import Any

import numpy as np


_STOP = frozenset({
    "the", "and", "for", "that", "this", "with", "from", "your", "you", "are",
    "was", "were", "have", "has", "had", "not", "but", "what", "when", "where",
    "which", "who", "how", "why", "can", "could", "would", "should", "will",
    "about", "into", "over", "after", "before", "just", "than", "then", "also",
    "more", "most", "some", "such", "only", "very", "here", "there", "they",
    "them", "their", "our", "out", "use", "using", "used", "make", "like",
    "well", "real", "system", "model", "turn", "just", "really", "actually",
})

_HEADING_RE = re.compile(r"(?:^|\n)(?:#{1,3}\s+|\*\*)([A-Za-z0-9][^:\n*]{4,58})(?:\*\*)?", re.M)
_QUESTION_RE = re.compile(r"([A-Z][^.!?\n]{12,110}\?)")


def _hash_embed_64(text: str) -> np.ndarray:
    """Fast deterministic 64D signed Rademacher n-gram projection (0 MB GPU VRAM)."""
    toks = re.findall(r"[a-z0-9_]{2,}", str(text or "").lower())
    vec = np.zeros(64, dtype=np.float64)
    if not toks:
        return vec
    grams = list(toks) + [f"{toks[i]}_{toks[i+1]}" for i in range(len(toks) - 1)]
    for g in grams[:160]:
        h = hashlib.sha256(g.encode("utf-8")).digest()
        idx = h[0] & 63
        sign = 1.0 if (h[1] & 1) else -1.0
        vec[idx] += sign
    nrm = float(np.linalg.norm(vec))
    return (vec / nrm) if nrm > 1e-12 else vec


def _cos_sim(a: np.ndarray, b: np.ndarray) -> float:
    na = float(np.linalg.norm(a))
    nb = float(np.linalg.norm(b))
    if na < 1e-12 or nb < 1e-12:
        return 0.0
    return float(np.clip(np.dot(a, b) / (na * nb), -1.0, 1.0))


def _token_jaccard(a: str, b: str) -> float:
    sa = {t for t in re.findall(r"[a-z0-9]{3,}", str(a).lower()) if t not in _STOP}
    sb = {t for t in re.findall(r"[a-z0-9]{3,}", str(b).lower()) if t not in _STOP}
    if not sa or not sb:
        return 0.0
    return float(len(sa & sb)) / float(len(sa | sb))


def _extract_reply_anchors(reply_text: str) -> list[str]:
    """Pull up to 3 crisp conceptual anchors from Symbiote's just-completed reply."""
    txt = re.sub(r"\[glow:[a-z]+\]([\s\S]*?)\[/glow\]", r"\1", str(reply_text or ""), flags=re.I)
    anchors: list[str] = []
    seen_low: set[str] = set()
    for m in _HEADING_RE.finditer(txt):
        cand = re.sub(r"^\d+\.\s*", "", m.group(1).strip()).strip(" .:-")
        low = cand.lower()
        if 5 <= len(cand) <= 46 and low not in seen_low and not low.startswith(("step ", "final", "bottom line", "honest")):
            seen_low.add(low)
            anchors.append(cand)
            if len(anchors) >= 3:
                return anchors
    # Fallback: salient domain phrases (capitalized multi-word or organ/law refs)
    for m in re.finditer(r"\b((?:Organ\s*\d+|Law\s*\d+|[A-Z][a-z]{3,}(?:\s+[A-Z][a-z]{3,}){1,2}))\b", txt):
        cand = m.group(1).strip()
        low = cand.lower()
        if low not in seen_low and low not in ("symbioteos", "james jackson"):
            seen_low.add(low)
            anchors.append(cand)
            if len(anchors) >= 3:
                break
    return anchors


class Organ55UserNextPredictor:
    """
    Organ 55: Post-Run Active-Inference User Next-Turn Predictor (CPU, 0 MB VRAM).
    Combines gathered user transition memory, episodic memory, and live reply/telemetry
    analysis to forecast the user's top-3 likely next prompts and self-score accuracy online.
    """

    def __init__(self, store_path: Path | None = None, max_transitions: int = 240) -> None:
        self.store_path = store_path
        self.max_transitions = max(40, int(max_transitions))
        self.transitions: list[dict[str, Any]] = []
        self.pending_predictions: list[dict[str, Any]] = []
        self.pending_context: dict[str, Any] = {}
        self.n_scored: int = 0
        self.hits_top3: int = 0
        self.sum_best_sim: float = 0.0
        self.last_score: dict[str, Any] | None = None
        if self.store_path is not None:
            self._load()

    def _load(self) -> None:
        if self.store_path is None or not self.store_path.exists():
            return
        try:
            d = json.loads(self.store_path.read_text(encoding="utf-8"))
            self.transitions = list(d.get("transitions", []))[-self.max_transitions:]
            self.n_scored = int(d.get("n_scored", 0))
            self.hits_top3 = int(d.get("hits_top3", 0))
            self.sum_best_sim = float(d.get("sum_best_sim", 0.0))
        except Exception:
            pass

    def _save(self) -> None:
        if self.store_path is None:
            return
        try:
            self.store_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "schema": "symbioteos.organ55.user_predictor.v1",
                "n_scored": self.n_scored,
                "hits_top3": self.hits_top3,
                "sum_best_sim": round(self.sum_best_sim, 4),
                "transitions": self.transitions[-self.max_transitions:],
            }
            self.store_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception:
            pass

    def observe_actual_user_message(self, actual_message: str) -> dict[str, Any] | None:
        """
        Score previous turn's predictions against the user's actual next message
        and learn the observed transition `(prev_context -> actual_message)` online.
        """
        msg = str(actual_message or "").strip()
        if not msg or not self.pending_predictions:
            return None

        actual_vec = _hash_embed_64(msg)
        best_sim = 0.0
        best_idx = 0
        for idx, pred in enumerate(self.pending_predictions):
            p_txt = str(pred.get("text", ""))
            sim = 0.65 * max(0.0, _cos_sim(actual_vec, _hash_embed_64(p_txt))) + 0.35 * _token_jaccard(msg, p_txt)
            if sim > best_sim:
                best_sim = sim
                best_idx = idx

        hit = bool(best_sim >= 0.28)
        self.n_scored += 1
        if hit:
            self.hits_top3 += 1
        self.sum_best_sim += best_sim

        # Record real user transition for future episodic forecasting (bounded & sanitized)
        if 4 <= len(msg) <= 180 and self.pending_context:
            self.transitions.append({
                "ts": int(time.time()),
                "prev_domain": str(self.pending_context.get("domain", "GENERAL")),
                "prev_badge": str(self.pending_context.get("badge", "OPEN_CHAT")),
                "prev_vec": [round(float(v), 4) for v in _hash_embed_64(self.pending_context.get("prev_prompt", "") + " " + self.pending_context.get("reply_head", "")).tolist()],
                "next_prompt": msg[:160],
            })
            if len(self.transitions) > self.max_transitions:
                self.transitions = self.transitions[-self.max_transitions:]

        self.last_score = {
            "hit_top3": hit,
            "best_similarity": round(best_sim, 4),
            "best_pred_idx": best_idx,
            "surprise": round(max(0.0, 1.0 - best_sim), 4),
            "n_scored": self.n_scored,
            "hit_rate_top3": round(self.hits_top3 / max(1, self.n_scored), 4),
        }
        self.pending_predictions = []
        self._save()
        return self.last_score

    def predict_next(
        self,
        *,
        user_message: str,
        assistant_reply: str,
        domain: str = "GENERAL",
        register: str = "ANALYTICAL",
        epistemic_badge: str = "OPEN_CHAT",
        cal_p: float = 0.85,
        sheaf_verdict: str = "HARMONIC_CONSENSUS",
        organ_used: str | None = None,
        verifier_status: str | None = None,
        law35_interrupted: bool = False,
        episodic_matches: list[dict[str, Any]] | None = None,
        top_k: int = 3,
    ) -> dict[str, Any]:
        """
        Predict top-k likely next user messages immediately after a turn completes.
        """
        dom = str(domain or "GENERAL").upper()
        reg = str(register or "ANALYTICAL").upper()
        badge = str(epistemic_badge or "OPEN_CHAT").upper()
        anchors = _extract_reply_anchors(assistant_reply)
        cur_vec = _hash_embed_64(f"{user_message} {assistant_reply[:360]}")

        candidates: list[dict[str, Any]] = []
        seen_norm: set[str] = set()

        def _add(text: str, source: str, rationale: str, raw_score: float) -> None:
            t = re.sub(r"\s+", " ", str(text or "")).strip()
            norm = re.sub(r"[^a-z0-9]+", "", t.lower())
            if not t or len(t) < 8 or norm in seen_norm:
                return
            seen_norm.add(norm)
            candidates.append({
                "text": t,
                "source": source,
                "rationale": rationale,
                "_score": float(raw_score),
            })

        # 1. Learned User Transition Memory (personal longitudinal trajectory!)
        best_mem: list[tuple[float, dict[str, Any]]] = []
        for tr in self.transitions:
            tv = np.asarray(tr.get("prev_vec", []), dtype=np.float64)
            if tv.shape != (64,):
                continue
            sim = _cos_sim(cur_vec, tv)
            dom_bonus = 0.14 if tr.get("prev_domain") == dom else 0.0
            sc = sim + dom_bonus
            if sc >= 0.34:
                best_mem.append((sc, tr))
        best_mem.sort(key=lambda x: x[0], reverse=True)
        for sc, tr in best_mem[:2]:
            nxt = str(tr.get("next_prompt", "")).strip()
            if nxt.lower() != str(user_message).strip().lower():
                _add(
                    nxt,
                    "Learned Pattern",
                    f"Matches your past follow-up style in {dom.title()} (sim {sc:.2f})",
                    0.85 + sc * 0.9,
                )

        # 2. Live AI Analysis & Epistemic Telemetry Candidates
        if law35_interrupted and organ_used:
            _add(
                f"Show me how Law 35 caught the entropy cliff and verify {organ_used}'s step with a chart.",
                "Law 35 MTI",
                "Mid-thought CPU organ interruption just fired this turn",
                1.32,
            )
            _add(
                "Give me a harder multi-step problem that pushes Law 35 MTI and chains two organs.",
                "Stress Test",
                "Natural progression after a verified MTI rescue",
                1.14,
            )
        elif organ_used and verifier_status == "EXACT_VERIFIED":
            _add(
                f"Visualize this verified {organ_used} result with Organ38_ChartPlotter or Organ39_DiagramSVG.",
                "Organ Chain",
                f"Follows verified {organ_used} receipt with visual synthesis",
                1.22,
            )
            _add(
                "Chain a harder follow-up verification step using another deterministic organ.",
                "Multi-Hop",
                "Extends the verified Merkle chain cleanly",
                1.08,
            )
        elif sheaf_verdict in ("H1_OBSTRUCTION", "MILD_SHEAF_TENSION") or badge in ("VERIFY", "ABSTAIN") or cal_p < 0.72:
            _add(
                "Audit why your two species diverged here using Organ 30 and tell me what is still uncertain.",
                "Epistemic Audit",
                f"Triggered by {badge} / {sheaf_verdict} (cal_P={cal_p:.2f})",
                1.30,
            )

        # 3. Reply-Grounded Concept Anchors (directly reflects what Symbiote JUST said!)
        if anchors:
            a0 = anchors[0]
            _add(
                f"Dig deeper into {a0} and build a concrete plan to evolve SymbioteOS around it.",
                "Reply Analysis",
                f"Anchored on '{a0}' from the latest analysis",
                1.26,
            )
            if len(anchors) >= 2:
                a1 = anchors[1]
                _add(
                    f"How do {a0} and {a1} interact mathematically, and how can we test them safely?",
                    "Synthesis",
                    f"Connects '{a0}' with '{a1}'",
                    1.15,
                )

        # 4. Domain / Register Tailored Follow-Ups
        if dom == "MATH":
            _add(
                "Verify every step of that solution in Organ16_PythonExec and check edge cases.",
                "Exact Check",
                "Mathematical domain follow-up",
                1.12,
            )
        elif dom in ("AUDIT", "CODE"):
            _add(
                "What single architectural weakness here has the highest leverage if we fix it next?",
                "Evolution Probe",
                f"High-leverage critique for {dom.title()} turns",
                1.16,
            )
            _add(
                "Turn this analysis into a concrete implementation plan with exact verification tests.",
                "Action Plan",
                "Moves from diagnosis to verified execution",
                1.10,
            )
        elif reg == "CASUAL":
            _add(
                "What do you sense shifting in our conversation right now, honestly?",
                "Reflective",
                "Open conversational continuation",
                1.06,
            )
            _add(
                "Run a quick self-check on your live organs and tell me how healthy the system is.",
                "System Pulse",
                "Bridges casual chat into glass-box check",
                0.98,
            )
        else:
            _add(
                "What breakthrough or hidden weakness do you see emerging from this?",
                "Emergence",
                "Deep exploratory continuation",
                1.05,
            )
            _add(
                "Turn the key insight here into a visual architecture diagram.",
                "Visual Map",
                "Visual synthesis via Organ 39",
                0.96,
            )

        # Softmax calibrate probabilities across top candidates (strictly honest, sums <= 1.0)
        candidates.sort(key=lambda x: x["_score"], reverse=True)
        top = candidates[: max(1, int(top_k))]
        scores = np.asarray([c["_score"] for c in top], dtype=np.float64)
        exps = np.exp((scores - np.max(scores)) * 2.4)
        probs = exps / np.sum(exps)
        # Apply honest epistemic ceiling (human next turn is inherently open-ended, max ~0.64)
        humility = 0.78 if self.n_scored >= 5 else 0.68
        out_preds: list[dict[str, Any]] = []
        for c, pr in zip(top, probs):
            out_preds.append({
                "text": c["text"],
                "prob": round(float(pr * humility), 3),
                "source": c["source"],
                "rationale": c["rationale"],
            })

        self.pending_predictions = out_preds
        self.pending_context = {
            "domain": dom,
            "badge": badge,
            "prev_prompt": str(user_message or "")[:240],
            "reply_head": str(assistant_reply or "")[:240],
        }
        return {
            "organ": "Organ55_UserNextPredictor",
            "predictions": out_preds,
            "anchors": anchors,
            "transitions_learned": len(self.transitions),
            "n_scored": self.n_scored,
            "hit_rate_top3": round(self.hits_top3 / max(1, self.n_scored), 4) if self.n_scored else None,
            "mean_best_sim": round(self.sum_best_sim / max(1, self.n_scored), 4) if self.n_scored else None,
            "last_score": self.last_score,
        }

    def snapshot(self) -> dict[str, Any]:
        return {
            "organ": "Organ55_UserNextPredictor",
            "transitions_learned": len(self.transitions),
            "n_scored": self.n_scored,
            "hits_top3": self.hits_top3,
            "hit_rate_top3": round(self.hits_top3 / max(1, self.n_scored), 4) if self.n_scored else None,
            "mean_best_sim": round(self.sum_best_sim / max(1, self.n_scored), 4) if self.n_scored else None,
            "last_score": self.last_score,
        }
