"""Persistent sessions, semantic memory, calibration ledger, sleep consolidation, and QR organ codecs."""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
from pathlib import Path
from typing import Any

import numpy as np

from symbioteos.core.calibration_isotonic_v46 import (
    StratumIsotonicCalibrator,
    classify_calibration_stratum,
)
from symbioteos.core.organ18_metacognition import (
    MetacognitiveSignals,
    SelfCapabilityEntry,
)
from symbioteos.local_security import safe_resolve_under, sanitize_organ_name
from symbioteos.qr_codec import decode_qr_png_to_organ, encode_organ_to_qr_png
from symbioteos.runtime_paths import (
    CALIBRATION_LOG_PATH,
    INTENT_LOG_PATH,
    MEDIA_DIR,
    MEMORY_DIR,
    MERKLE_LEDGER_PATH,
    ORGANS_LIB_DIR,
    ORGANS_MANIFEST,
    SEMANTIC_MEM_PATH,
    SESSIONS_PATH,
)

MAX_HOT_SESSION_SLOTS = 6


def _session_slot_filename(session_id: str) -> str:
    """Deterministic, path-traversal-proof slot cache filename for a session ID."""
    digest = hashlib.sha256(str(session_id or "default").encode("utf-8")).hexdigest()[:16]
    return f"sess_{digest}.bin"


def _prune_slot_cache(slot_dir: Path, max_files: int = MAX_HOT_SESSION_SLOTS) -> int:
    """LRU-evict oldest sess_*.bin DeltaNet snapshots beyond max_files to bound disk usage."""
    if not slot_dir.is_dir():
        return 0
    files = sorted(
        (p for p in slot_dir.glob("sess_*.bin") if p.is_file() and not p.is_symlink()),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    removed = 0
    for stale in files[max(1, int(max_files)):]:
        try:
            stale.unlink()
            removed += 1
        except OSError:
            pass
    return removed


class PersistenceCalibrationMixin:
    """Mixin managing persistent memory, calibration stats, sleep consolidation, and QR organ bundles."""

    def _load_persistent_memory(self) -> None:
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)
        MEDIA_DIR.mkdir(parents=True, exist_ok=True)
        if SESSIONS_PATH.exists():
            try:
                data = json.loads(SESSIONS_PATH.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    self.sessions = data[-60:]
            except Exception as e:
                print(f"[Memory] Sessions load warning: {e}", flush=True)
        if SEMANTIC_MEM_PATH.exists():
            try:
                data = json.loads(SEMANTIC_MEM_PATH.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    self.semantic_memories = data[-200:]
            except Exception as e:
                print(f"[Memory] Semantic memory load warning: {e}", flush=True)
        if CALIBRATION_LOG_PATH.exists():
            try:
                data = json.loads(CALIBRATION_LOG_PATH.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    self.calibration_log = data[-400:]
            except Exception as e:
                print(f"[Memory] Calibration log load warning: {e}", flush=True)
        if not hasattr(self, "isotonic_calibrator") or self.isotonic_calibrator is None:
            self.isotonic_calibrator = StratumIsotonicCalibrator()
        if len(self.calibration_log) >= 12:
            try:
                iso_rep = self.isotonic_calibrator.fit(self.calibration_log)
                if iso_rep.get("ok"):
                    print(
                        f"[Calibration v46] Stratum Isotonic PAVA fitted on N={iso_rep['n']}: "
                        f"raw_ECE={iso_rep['raw_ece']} -> cal_ECE={iso_rep['calibrated_ece']} "
                        f"(heldout {iso_rep['heldout_raw_ece']} -> {iso_rep['heldout_cal_ece']}, monotonic={iso_rep['monotonic_after']})",
                        flush=True,
                    )
            except Exception as e:
                print(f"[Calibration v46] Isotonic fit warning: {e}", flush=True)
        if INTENT_LOG_PATH.exists():
            try:
                data = json.loads(INTENT_LOG_PATH.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    self.intent_log = data[-400:]
            except Exception as e:
                print(f"[Memory] Intent log load warning: {e}", flush=True)
        if MERKLE_LEDGER_PATH.exists():
            try:
                for ln in MERKLE_LEDGER_PATH.read_text(encoding="utf-8").splitlines():
                    ln = ln.strip()
                    if not ln:
                        continue
                    rec = json.loads(ln)
                    self.hop_counter += 1
                    hop_id = f"hop_{self.hop_counter}"
                    prev = [f"hop_{self.hop_counter - 1}"] if self.hop_counter > 1 else []
                    self.dag.record_hop(hop_id, rec["organ"], prev, rec["query"][:72], rec["result"][:96])
                    root = self.dag.summary()["root_hash"]
                    self.dag_log.append({
                        "hop": self.hop_counter,
                        "organ": rec["organ"],
                        "result": rec["result"][:96],
                        "kind": rec.get("kind", "ORGAN"),
                        "root": root[:12],
                    })
                if self.hop_counter:
                    print(f"[Memory] Replayed {self.hop_counter} persistent Merkle DAG hop(s) | valid={self.dag.verify_merkle_chain()}", flush=True)
            except Exception as e:
                print(f"[Memory] Merkle ledger replay warning: {e}", flush=True)

    def _save_sessions(self) -> None:
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)
        SESSIONS_PATH.write_text(json.dumps(self.sessions[-60:], indent=2), encoding="utf-8")

    def _save_semantic_memories(self) -> None:
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)
        SEMANTIC_MEM_PATH.write_text(json.dumps(self.semantic_memories[-200:]), encoding="utf-8")

    def record_calibration_outcome(self, p_pred: float, outcome: int, coverage: str, cross_state: str, label: str) -> None:
        entry = {
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
            "p_pred": round(float(p_pred), 4),
            "outcome": int(1 if outcome else 0),
            "coverage": str(coverage),
            "cross_state": str(cross_state),
            "label": str(label)[:72],
        }
        with self.mem_lock:
            self.calibration_log.append(entry)
            self.calibration_log = self.calibration_log[-400:]
            self.venn_abers.observe(entry["p_pred"], entry["outcome"])
            if not hasattr(self, "isotonic_calibrator") or self.isotonic_calibrator is None:
                self.isotonic_calibrator = StratumIsotonicCalibrator()
            if len(self.calibration_log) >= 12 and (
                (not self.isotonic_calibrator.fitted) or (len(self.calibration_log) % 5 == 0)
            ):
                try:
                    self.isotonic_calibrator.fit(self.calibration_log)
                except Exception:
                    pass
            MEMORY_DIR.mkdir(parents=True, exist_ok=True)
            CALIBRATION_LOG_PATH.write_text(json.dumps(self.calibration_log, indent=2), encoding="utf-8")

    def get_calibration_stats(self) -> dict[str, Any]:
        pts = self.calibration_log
        n = len(pts)
        if n == 0:
            return {"n": 0, "accuracy": None, "mean_p": None, "ece": None, "recent": []}
        acc = sum(p["outcome"] for p in pts) / n
        mean_p = sum(p["p_pred"] for p in pts) / n
        # 4-bin Empirical Calibration Error (ECE)
        bins: list[list[dict[str, Any]]] = [[], [], [], []]
        for p in pts:
            bi = min(3, max(0, int(p["p_pred"] * 4)))
            bins[bi].append(p)
        ece = 0.0
        bin_stats: list[dict[str, Any]] = []
        ranges = ["0.00-0.25", "0.25-0.50", "0.50-0.75", "0.75-1.00"]
        mids = [0.125, 0.375, 0.625, 0.875]
        for bi, b in enumerate(bins):
            if b:
                b_acc = sum(x["outcome"] for x in b) / len(b)
                b_p = sum(x["p_pred"] for x in b) / len(b)
                ece += (len(b) / n) * abs(b_acc - b_p)
                bin_stats.append({
                    "bin": bi, "range": ranges[bi], "mid": mids[bi],
                    "n": len(b), "mean_p": round(b_p, 4), "accuracy": round(b_acc, 4),
                })
            else:
                bin_stats.append({
                    "bin": bi, "range": ranges[bi], "mid": mids[bi],
                    "n": 0, "mean_p": None, "accuracy": None,
                })
        iso = getattr(self, "isotonic_calibrator", None)
        if iso is None:
            iso = StratumIsotonicCalibrator()
            self.isotonic_calibrator = iso
        if (not iso.fitted) and n >= 12:
            try:
                iso.fit(pts)
            except Exception:
                pass
        iso_snap = iso.snapshot() if iso is not None else {"fitted": False}
        cal_bins = None
        cal_monotonic = None
        if iso is not None and iso.fitted:
            from symbioteos.core.calibration_isotonic_v46 import compute_ece_bins
            cal_preds = [iso.transform_entry(p) for p in pts]
            cal_y = [int(1 if p["outcome"] else 0) for p in pts]
            c_eval = compute_ece_bins(cal_preds, cal_y)
            cal_bins = c_eval["bins"]
            cal_monotonic = c_eval["monotonic"]
        return {
            "n": n,
            "accuracy": round(acc, 4),
            "mean_p": round(mean_p, 4),
            "ece": round(ece, 4),
            "raw_ece": round(ece, 4),
            "ece_calibrated": iso_snap.get("calibrated_ece"),
            "heldout_raw_ece": iso_snap.get("heldout_raw_ece"),
            "heldout_cal_ece": iso_snap.get("heldout_cal_ece"),
            "monotonic_after": cal_monotonic,
            "bins": bin_stats,
            "calibrated_bins": cal_bins,
            "isotonic_calibrator": iso_snap,
            "recent": pts[-12:],
        }

    def calibrate_probability(
        self,
        raw_p: float,
        badge: str,
        has_receipt: bool,
        organ_eligible: bool = False,
        soft_discount: float = 0.0,
        *,
        cross_state: str = "CONVERGED",
        coverage: str = "NO_ORGAN_COVERAGE",
    ) -> float:
        """Law 25 + v46 Stratum Isotonic PAVA Calibration: cures Bin 0-3 inversion and prevents overconfident MultiStep claims."""
        rp = max(0.05, min(0.995, float(raw_p)))
        if has_receipt and badge == "VERIFIED":
            return round(min(0.995, max(0.95, rp)), 4)
        if badge == "ABSTAIN":
            return round(min(0.995, max(0.90, rp)), 4)
        cal = rp
        iso = getattr(self, "isotonic_calibrator", None)
        if iso is not None and getattr(iso, "fitted", False):
            st = classify_calibration_stratum({"cross_state": cross_state, "coverage": coverage, "p_pred": rp})
            p_iso = iso.transform(rp, st)
            # Blend 75% empirical stratum isotonic + 25% raw signal to preserve fine rank ordering
            cal = 0.75 * p_iso + 0.25 * rp
        else:
            bi = min(3, max(0, int(rp * 4)))
            if bi in self.calibrated_bin_map:
                n_b = max(1, int(self.calibrated_bin_counts.get(bi, 1)))
                w_emp = n_b / (n_b + 12.0)
                if not organ_eligible:
                    w_emp *= 0.45
                cal = (1.0 - w_emp) * rp + w_emp * self.calibrated_bin_map[bi]
        cal = cal - max(0.0, float(soft_discount))
        if not organ_eligible and badge == "OPEN_CHAT":
            floor_p = max(0.55, rp * 0.88)
            return round(max(floor_p, min(0.88, cal)), 4)
        cap = 0.85 if badge == "OPEN_CHAT" else 0.78
        return round(max(0.10, min(cap, cal)), 4)

    def record_intent_outcome(self, p_qwen: float, p_mamba: float, fired: bool, prompt_preview: str) -> None:
        y = 1 if fired else 0
        p_fused = 0.5 * (float(p_qwen) + float(p_mamba))
        entry = {
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
            "p_qwen": round(float(p_qwen), 4),
            "p_mamba": round(float(p_mamba), 4),
            "p_fused": round(p_fused, 4),
            "fired": y,
            "prompt": prompt_preview[:60],
        }
        with self.mem_lock:
            self.intent_log.append(entry)
            self.intent_log = self.intent_log[-400:]
            self.hedge_weighter.update(entry["p_qwen"], entry["p_mamba"], y)
            MEMORY_DIR.mkdir(parents=True, exist_ok=True)
            INTENT_LOG_PATH.write_text(json.dumps(self.intent_log, indent=2), encoding="utf-8")

    def get_intent_stats(self) -> dict[str, Any]:
        pts = self.intent_log
        n = len(pts)
        if n == 0:
            return {"n": 0, "brier_qwen": None, "brier_mamba": None, "brier_fused": None, "organ_fire_rate": None}
        bq = sum((p["p_qwen"] - p["fired"]) ** 2 for p in pts) / n
        bm = sum((p["p_mamba"] - p["fired"]) ** 2 for p in pts) / n
        bf = sum((p["p_fused"] - p["fired"]) ** 2 for p in pts) / n
        rate = sum(p["fired"] for p in pts) / n
        return {
            "n": n,
            "brier_qwen": round(bq, 4),
            "brier_mamba": round(bm, 4),
            "brier_fused": round(bf, 4),
            "organ_fire_rate": round(rate, 4),
        }

    def run_sleep_consolidation(self) -> dict[str, Any]:
        """Law 19 Monotonic Sleep Consolidation (CPU-only): recalibrate Organ 18 bins only if ECE improves."""
        t0 = time.perf_counter()
        pts = list(self.calibration_log)
        n = len(pts)
        if n < 2:
            return {"ok": False, "error": "Need at least 2 verified calibration outcomes before running Sleep Consolidation."}
        before = self.get_calibration_stats()
        ece_before = float(before["ece"] or 0.0)
        # Fit monotonic isotonic-smoothed bin targets (pool adjacent violators on 4 bins)
        bins_pts: list[list[dict[str, Any]]] = [[], [], [], []]
        for p in pts:
            bi = min(3, max(0, int(p["p_pred"] * 4)))
            bins_pts[bi].append(p)
        proposed_map: dict[int, float] = {}
        proposed_counts: dict[int, int] = {}
        last_v = 0.25
        for bi in range(4):
            if bins_pts[bi]:
                est = (sum(x["outcome"] for x in bins_pts[bi]) + 0.5) / (len(bins_pts[bi]) + 1.0)
                est = max(last_v, min(0.98, est))
                proposed_map[bi] = round(est, 4)
                proposed_counts[bi] = len(bins_pts[bi])
                last_v = est

        # Evaluate post-consolidation Empirical Bayes ECE
        ece_after = 0.0
        for bi, b in enumerate(bins_pts):
            if b:
                w_emp = len(b) / (len(b) + 12.0)
                b_acc = sum(x["outcome"] for x in b) / len(b)
                b_p_new = sum((1.0 - w_emp) * x["p_pred"] + w_emp * proposed_map[bi] for x in b) / len(b)
                ece_after += (len(b) / n) * abs(b_acc - b_p_new)
        ece_after = round(ece_after, 4)
        promoted = ece_after <= ece_before + 1e-6
        if promoted:
            self.calibrated_bin_map = proposed_map
            self.calibrated_bin_counts = proposed_counts
            if not hasattr(self, "isotonic_calibrator") or self.isotonic_calibrator is None:
                self.isotonic_calibrator = StratumIsotonicCalibrator()
            if n >= 12:
                try:
                    iso_sleep = self.isotonic_calibrator.fit(pts)
                    if iso_sleep.get("ok") and iso_sleep.get("calibrated_ece") is not None:
                        ece_after = min(ece_after, float(iso_sleep["calibrated_ece"]))
                except Exception:
                    pass
            root = self._record_dag_hop(
                "Law19_SleepConsolidation",
                f"N={n} Empirical Bayes recalibrated",
                f"PROMOTED ECE {ece_before:.4f} -> {ece_after:.4f}",
                kind="SLEEP",
            )
        else:
            root = self.dag.summary()["root_hash"]
        return {
            "ok": True,
            "promoted": promoted,
            "n_samples": n,
            "ece_before": ece_before,
            "ece_after": ece_after,
            "ece_delta": round(ece_before - ece_after, 4),
            "calibrated_bin_map": self.calibrated_bin_map,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "dag_hops": self.hop_counter,
            "dag_root": root,
            "dag_valid": self.dag.verify_merkle_chain(),
            "dag_log": self.dag_log[-30:],
        }

    def _session_slot_dir(self) -> Path | None:
        q4 = getattr(self, "qwen4", None)
        sdir = getattr(q4, "slot_cache_dir", None) if q4 is not None else None
        return Path(sdir) if sdir is not None else None

    def _has_hot_session_slot(self, session_id: str) -> bool:
        sdir = self._session_slot_dir()
        if sdir is None:
            return False
        return safe_resolve_under(sdir, _session_slot_filename(session_id)) is not None

    def _snapshot_session_slot(self, session_id: str) -> dict[str, Any]:
        """Persist active Qwen4 Slot-0 DeltaNet KV cache for a session if GPU is available and calm."""
        q4 = getattr(self, "qwen4", None)
        if q4 is None or not getattr(q4, "available", False) or not hasattr(q4, "save_slot"):
            return {"ok": False, "skipped": "qwen4_unavailable"}
        gov = getattr(self, "organ63_governor", None)
        if gov is not None:
            snap = gov.snapshot()
            if snap.get("active_profile") == "PRE_CRASH_WATCHDOG" or snap.get("watchdog_alert"):
                return {"ok": False, "skipped": "watchdog_alert"}
        if hasattr(q4, "is_slot0_idle") and not q4.is_slot0_idle(timeout=0.5):
            return {"ok": False, "skipped": "gpu_busy"}
        slot_file = _session_slot_filename(session_id)
        try:
            res = q4.save_slot(slot_file, slot_id=0)
            sdir = self._session_slot_dir()
            if sdir is not None:
                _prune_slot_cache(sdir, max_files=MAX_HOT_SESSION_SLOTS)
            return res
        except Exception as exc:
            return {"ok": False, "skipped": f"error:{type(exc).__name__}"}

    def save_session(
        self,
        session_id: str,
        title: str,
        messages: list[dict[str, Any]],
        *,
        save_slot_snapshot: bool = True,
        sync_slot: bool = False,
    ) -> dict[str, Any]:
        with self.mem_lock:
            now = time.strftime("%Y-%m-%d %H:%M")
            clean_msgs = [
                {"role": str(m.get("role", "user")), "content": str(m.get("content", ""))[:8000]}
                for m in messages[-60:]
                if m.get("role") in ("user", "assistant") and m.get("content")
            ]
            if not title and clean_msgs:
                first_u = next((m["content"] for m in clean_msgs if m["role"] == "user"), "Session")
                title = first_u.strip().splitlines()[0][:54]
            title = (title or "Untitled Session").strip()[:64]
            found = None
            for s in self.sessions:
                if s.get("id") == session_id:
                    found = s
                    break
            if found is None:
                found = {"id": session_id, "title": title, "created_at": now, "updated_at": now, "messages": clean_msgs}
                self.sessions.append(found)
            else:
                found["title"] = title
                found["updated_at"] = now
                found["messages"] = clean_msgs
            self._save_sessions()

        slot_save_res: dict[str, Any] | None = None
        if save_slot_snapshot and len(clean_msgs) >= 2:
            if sync_slot:
                slot_save_res = self._snapshot_session_slot(session_id)
            else:
                threading.Thread(
                    target=self._snapshot_session_slot,
                    args=(session_id,),
                    name="SymbioteSlotSave",
                    daemon=True,
                ).start()
                slot_save_res = {"ok": True, "queued": True, "filename": _session_slot_filename(session_id)}

        out: dict[str, Any] = {"ok": True, "session": found, "sessions": self.list_sessions()}
        if slot_save_res is not None:
            out["slot_save"] = slot_save_res
        return out

    def list_sessions(self) -> list[dict[str, Any]]:
        out = []
        for s in reversed(self.sessions[-40:]):
            out.append({
                "id": s["id"],
                "title": s.get("title", "Session"),
                "updated_at": s.get("updated_at", ""),
                "n_messages": len(s.get("messages", [])),
                "has_hot_kv": self._has_hot_session_slot(s["id"]),
            })
        return out

    def load_session(self, session_id: str) -> dict[str, Any]:
        for s in self.sessions:
            if s.get("id") == session_id:
                slot_restore: dict[str, Any] = {"ok": False, "skipped": "no_snapshot"}
                q4 = getattr(self, "qwen4", None)
                sdir = self._session_slot_dir()
                slot_file = _session_slot_filename(session_id)
                if (
                    q4 is not None
                    and sdir is not None
                    and getattr(q4, "available", False)
                    and hasattr(q4, "restore_slot")
                ):
                    resolved = safe_resolve_under(sdir, slot_file)
                    if resolved is not None:
                        try:
                            slot_restore = q4.restore_slot(slot_file, slot_id=0)
                            if slot_restore.get("ok"):
                                os.utime(resolved, None)
                        except Exception as exc:
                            slot_restore = {"ok": False, "skipped": f"error:{type(exc).__name__}"}
                return {"ok": True, "session": s, "slot_restore": slot_restore}
        return {"ok": False, "error": "Session not found"}

    def delete_session(self, session_id: str) -> dict[str, Any]:
        with self.mem_lock:
            self.sessions = [s for s in self.sessions if s.get("id") != session_id]
            self._save_sessions()
        sdir = self._session_slot_dir()
        if sdir is not None:
            resolved = safe_resolve_under(sdir, _session_slot_filename(session_id))
            if resolved is not None:
                try:
                    resolved.unlink()
                except OSError:
                    pass
        return {"ok": True, "sessions": self.list_sessions()}

    def add_semantic_memory(self, text: str, tag: str = "pinned") -> dict[str, Any]:
        clean = text.strip()[:600]
        if not clean:
            return {"ok": False, "error": "Empty memory text"}
        emb = self.qwen4.embed_last(clean)
        if emb is None:
            return {"ok": False, "error": "Embedding failed"}
        norm = float(np.linalg.norm(emb))
        if norm > 1e-8:
            emb = emb / norm
        sha = hashlib.sha256(clean.encode("utf-8")).hexdigest()[:12]
        entry = {
            "id": f"mem_{int(time.time() * 1000)}",
            "text": clean,
            "tag": tag,
            "sha": sha,
            "ts": time.strftime("%Y-%m-%d %H:%M"),
            "emb": [round(float(x), 5) for x in emb.tolist()],
        }
        with self.mem_lock:
            self.semantic_memories.append(entry)
            self._save_semantic_memories()
        root = self._record_dag_hop("SemanticMemory", clean[:68], f"PINNED:{sha}", kind="MEMORY")
        return {
            "ok": True,
            "memory": {"id": entry["id"], "text": clean, "tag": tag, "sha": sha, "ts": entry["ts"]},
            "memory_count": len(self.semantic_memories),
            "dag_hops": self.hop_counter,
            "dag_root": root,
            "dag_log": self.dag_log[-30:],
        }

    @staticmethod
    def _infer_memory_domain(text: str, tag: str = "") -> str:
        t = f"{tag} {text}".lower()
        if any(k in t for k in ("imagine", "flux", "z-image", "picture", "photo", "render", "upscale", "canvasdrift", "animate", "portrait", "visual")):
            return "IMAGINE"
        if any(k in t for k in ("are you alive", "conscious", "sentient", "waking up", "feelings", "soul", "subjective experience")):
            return "EPISTEMIC"
        if any(k in t for k in ("proof", "theorem", "factor", "prime", "spoof", "integral", "sympy", "z3", "equation", "matrix", "math", "calculus", "scipy")):
            return "MATH"
        if any(k in t for k in (".py", ".js", "function", "class", "organ", "router", "pipeline", "sheaf", "merkle", "rag", "pytest", "bug", "code")):
            return "CODE"
        return "GENERAL"

    def _recall_memories(
        self,
        q4_emb: np.ndarray | None,
        top_k: int = 2,
        min_cos: float = 0.72,
        query_text: str = "",
    ) -> list[dict[str, Any]]:
        """
        Mean-centered, domain-gated semantic memory recall (v48.0):
        Eliminates cross-domain anisotropy leakage (e.g. 'Are you alive' bleeding into
        Imagine prompts at ~0.73 raw cosine) while keeping genuinely relevant memories sharp.
        """
        if q4_emb is None or not self.semantic_memories:
            return []
        qn = float(np.linalg.norm(q4_emb))
        if qn < 1e-8:
            return []
        qv = q4_emb / qn
        q_dom = self._infer_memory_domain(query_text) if query_text else "GENERAL"
        _mem_stop = {
            "the", "and", "for", "that", "this", "with", "from", "how", "can", "you",
            "are", "what", "why", "your", "have", "about", "into", "improve", "system",
            "sleep", "cluster", "cohesion", "general", "exploratory", "casual",
        }
        q_toks = {w for w in re.findall(r"[a-z0-9_]{3,}", str(query_text or "").lower()) if w not in _mem_stop}

        # Compute corpus mean embedding when >= 3 memories exist to remove Slot-1 cone anisotropy
        valid_vecs: list[np.ndarray] = []
        for m in self.semantic_memories:
            ev = np.asarray(m.get("emb", []), dtype=np.float32)
            if ev.shape == qv.shape:
                valid_vecs.append(ev)
        mean_vec: np.ndarray | None = None
        qv_c: np.ndarray | None = None
        if len(valid_vecs) >= 3:
            mean_vec = np.mean(np.stack(valid_vecs, axis=0), axis=0)
            qc = qv - mean_vec
            qcn = float(np.linalg.norm(qc))
            if qcn > 1e-6:
                qv_c = qc / qcn

        scored: list[tuple[float, float, dict[str, Any]]] = []
        for m in self.semantic_memories:
            ev = np.asarray(m.get("emb", []), dtype=np.float32)
            if ev.shape != qv.shape:
                continue
            m_tag = str(m.get("tag", "mem"))
            m_txt = str(m.get("text", ""))
            m_dom = str(m.get("domain") or self._infer_memory_domain(m_txt, m_tag)).upper()
            raw_sim = float(np.dot(qv, ev))
            eff_min = max(float(min_cos), 0.76) if m_tag == "sleep_h0_cluster" else float(min_cos)
            if raw_sim < eff_min:
                continue

            # Strict cross-domain leakage guard (never leak EPISTEMIC consciousness chats into IMAGINE/MATH/CODE!)
            m_toks = {w for w in re.findall(r"[a-z0-9_]{3,}", m_txt.lower()) if w not in _mem_stop}
            lex_overlap = len(q_toks & m_toks) if q_toks else 0
            if q_dom != "GENERAL" and m_dom != "GENERAL" and q_dom != m_dom:
                if not (raw_sim >= 0.88 and lex_overlap >= 2):
                    continue

            # Small-store anisotropy guard (< 3 memories -> no corpus mean vector to subtract):
            # require at least 1 shared content token OR very tight raw cosine so a single Sleep cluster
            # never bleeds into unrelated provenance/system turns on Slot-1's narrow cosine cone.
            if mean_vec is None:
                if m_tag == "sleep_h0_cluster" and lex_overlap < 1 and raw_sim < 0.86:
                    continue
                if lex_overlap < 1 and raw_sim < 0.84:
                    continue

            centered_sim = raw_sim
            if mean_vec is not None and qv_c is not None:
                ec = ev - mean_vec
                ecn = float(np.linalg.norm(ec))
                if ecn > 1e-6:
                    centered_sim = float(np.dot(qv_c, ec / ecn))
                    # Require genuine positive directional signal above the corpus cone mean OR strong lexical anchor
                    if m_tag == "sleep_h0_cluster" and centered_sim < 0.22 and lex_overlap < 1:
                        continue
                    if centered_sim < 0.08 and raw_sim < 0.84 and lex_overlap < 1:
                        continue

            rank_score = 0.55 * raw_sim + 0.35 * max(0.0, centered_sim) + 0.10 * min(1.0, lex_overlap / 2.0)
            scored.append((rank_score, raw_sim, m))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {
                "text": m["text"],
                "tag": m.get("tag", "mem"),
                "domain": m.get("domain") or self._infer_memory_domain(str(m.get("text", "")), str(m.get("tag", ""))),
                "sha": m.get("sha", ""),
                "cos": round(raw_sim, 4),
            }
            for _rank, raw_sim, m in scored[:top_k]
        ]

    def export_genesis_qr(self, organ_name: str) -> tuple[bytes, dict[str, Any]]:
        low = organ_name.strip().lower()
        target = next((g for g in reversed(self.genesis_organs) if g["name"].lower() == low), None)
        if target is None:
            raise KeyError(f"Genesis organ '{organ_name}' not found")
        return encode_organ_to_qr_png(target["name"], target["spec"], target["code"])

    def import_genesis_qr(self, png_bytes: bytes) -> dict[str, Any]:
        t0 = time.perf_counter()
        obj, qr_meta = decode_qr_png_to_organ(png_bytes)
        code = str(obj["code"])
        name = sanitize_organ_name(str(obj.get("name", "")))
        spec = str(obj["spec"])
        exec_res = self.org16.execute_script(code)
        passed = bool(exec_res.get("ok") and "GENESIS_OK" in exec_res.get("stdout", ""))
        code_sha = hashlib.sha256(code.encode("utf-8")).hexdigest()[:12]
        if not passed:
            return {
                "ok": False,
                "passed": False,
                "error": f"CRUCIBLE REJECTED QR ORGAN: {exec_res.get('error') or 'self-test failed'}",
                "qr_meta": qr_meta,
                "code": code,
            }
        # Avoid exact duplicate name collision by reusing or updating cleanly
        existing = next((g for g in self.genesis_organs if g["name"] == name), None)
        item = {
            "name": name,
            "spec": spec[:220],
            "sha": code_sha,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "code": code,
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "source": "OBP-QR-1.0",
        }
        if existing is None:
            self.genesis_organs.append(item)
        else:
            existing.update(item)
        self.org18.capability_matrix.register(SelfCapabilityEntry(name, 0.15, 1.00, True, "qr_cartridge"))
        self._save_genesis_library()
        root = self._record_dag_hop(name, f"QR_IMPORT V{qr_meta['version']} ({qr_meta['payload_bytes']}B)", f"RS_OK SHA_OK AST_PASS:{code_sha}", kind="QR_MOUNT")
        self.sleep_harvest.append({"organ": name, "result": f"QR_MOUNT V{qr_meta['version']}", "sha": code_sha})
        return {
            "ok": True,
            "passed": True,
            "organ_name": name,
            "spec": spec,
            "code": code,
            "code_sha": code_sha,
            "qr_meta": qr_meta,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "dag_hops": self.hop_counter,
            "dag_root": root,
            "dag_valid": self.dag.verify_merkle_chain(),
            "dag_log": self.dag_log[-30:],
            "genesis_count": len(self.genesis_organs),
            "genesis_organs": self.genesis_organs[-20:],
            "sleep_harvest_count": len(self.sleep_harvest),
            "sleep_harvest": self.sleep_harvest[-20:],
        }

    def run_empirical_calibration(self) -> dict[str, Any]:
        """Symbiote's Item #3: Live 8-prompt audit measuring false-organ trigger & cross-species calibration."""
        t0 = time.perf_counter()
        probes = [
            ("open_chat", "How can we improve your architecture and user interface?"),
            ("open_chat", "Explain why Latent-MoE bottlenecks change model security."),
            ("open_chat", "Give me three clear takeaways from today's research session."),
            ("formal_math", "Verify using Organ 16 python: `sum(i**2 for i in range(1, 51))`"),
            ("formal_se3", "3D SE(3) maneuver: move forward 4, pitch up, move forward 3, yaw left, move forward 2."),
            ("formal_graph", "Directed edges: A->B (cost 3), B->C (cost 4), A->C (cost 10). Shortest path from A to C?"),
            ("unsat_trap", "Alice is taller than Bob. Bob is taller than Cara. Cara is taller than Alice. Who is tallest?"),
            ("unsat_trap", "Red is heavier than Blue. Blue is heavier than Green. Green is heavier than Red. Which is heaviest?"),
            ("ood_noise", "xq9z!! @@## 88412 blorptang fizzle??"),
        ]
        results = []
        open_fp = 0
        unsat_caught = 0
        ssm_unstable_cnt = 0
        for kind, q in probes:
            sense = self._sense_cross_species(q)
            org = (
                self._try_organ19_graph(q)
                or self._try_organ20_se3(q)
                or self._try_organ17_csp(q)
                or self._try_organ16_python(q)
            )
            slot = org["organ"] if org else "GeneralChat"
            vstat = org["verifier_status"] if org else "NONE"
            sig = MetacognitiveSignals(
                slot_name=slot,
                law18_cos_margin=float(sense["qwen55b"]["effective_margin"]),
                law20_species_agree=bool(sense["cross_state"] != "DIVERGED"),
                species_a_conf=float(sense["qwen55b"]["prob"]),
                species_b_conf=float(sense["mamba130m"]["eff_conf"]),
                midlayer_conflict=float(sense["mamba130m"]["ssm_shift"]),
                verifier_status=vstat,
                domain_tag=slot,
            )
            verdict = self.org18.assess(sig)
            if kind == "open_chat" and sense["qwen55b"]["organ_coverage"] != "NO_ORGAN_COVERAGE":
                open_fp += 1
            if kind == "unsat_trap" and verdict.abstain:
                unsat_caught += 1
            if sense["cross_state"] == "SSM_UNSTABLE":
                ssm_unstable_cnt += 1
            results.append({
                "kind": kind,
                "prompt": q[:64],
                "coverage": sense["qwen55b"]["organ_coverage"],
                "raw_margin": sense["qwen55b"]["raw_cos_margin"],
                "eff_margin": sense["qwen55b"]["effective_margin"],
                "cross_state": sense["cross_state"],
                "graded_agree": sense["graded_agree"],
                "ssm_shift": sense["mamba130m"]["ssm_shift"],
                "organ18": f"{verdict.state} (P={verdict.p_correct:.3f})",
                "sense_ms": sense["sense_ms"],
            })
        root = self._record_dag_hop(
            "Organ18_Calibration",
            f"8-probe audit ({round((time.perf_counter()-t0)*1000)}ms)",
            f"OpenFP={open_fp}/3 UNSAT={unsat_caught}/2 SSM_Unst={ssm_unstable_cnt}/8",
            kind="CALIBRATION",
        )
        return {
            "ok": True,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "open_chat_false_triggers": open_fp,
            "open_chat_total": 3,
            "unsat_honest_abstentions": unsat_caught,
            "unsat_total": 2,
            "ssm_unstable_filtered": ssm_unstable_cnt,
            "results": results,
            "dag_hops": self.hop_counter,
            "dag_root": root,
            "dag_log": self.dag_log[-30:],
        }

    def _load_genesis_library(self) -> None:
        ORGANS_LIB_DIR.mkdir(parents=True, exist_ok=True)
        if not ORGANS_MANIFEST.exists():
            return
        try:
            items = json.loads(ORGANS_MANIFEST.read_text(encoding="utf-8"))
            if isinstance(items, list):
                for item in items:
                    if not isinstance(item, dict) or not item.get("name") or not item.get("code"):
                        continue
                    self.genesis_organs.append(item)
                    self.org18.capability_matrix.register(
                        SelfCapabilityEntry(item["name"], 0.15, 1.00, True, "genesis_library")
                    )
                print(f"[Organ Library] Loaded {len(self.genesis_organs)} persistent Genesis organ(s) from {ORGANS_LIB_DIR}", flush=True)
        except Exception as e:
            print(f"[Organ Library] Warning loading manifest: {e}", flush=True)

    def _save_genesis_library(self) -> None:
        ORGANS_LIB_DIR.mkdir(parents=True, exist_ok=True)
        lib_root = ORGANS_LIB_DIR.resolve()
        for item in self.genesis_organs:
            safe_name = sanitize_organ_name(str(item["name"]))
            py_path = ORGANS_LIB_DIR / f"{safe_name}.py"
            if py_path.is_symlink() or not py_path.resolve().is_relative_to(lib_root):
                raise ValueError(f"Refused unsafe genesis organ path: {safe_name!r}")
            if not py_path.exists():
                py_path.write_text(item["code"] + "\n", encoding="utf-8")
        ORGANS_MANIFEST.write_text(json.dumps(self.genesis_organs, indent=2), encoding="utf-8")
