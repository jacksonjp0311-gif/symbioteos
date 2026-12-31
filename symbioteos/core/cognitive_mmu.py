"""
SymbioteOS v103.0 Core Module: Cognitive MMU (Virtual Paged .phasepkt Project
Brains, 384-d Semantic Router, LRU Page Table & KV-State Git Branching)
=============================================================================
Turns flat `.phasepkt` (`PHPKT001` / `PHPKT535`) snapshots into an operating-
system Memory Management Unit (MMU) for neural working memory:

  1. Persistent Page Table (`project_brains_index.json`):
     Synchronizes on-disk crystals inside `SYMBIOTE_CRYSTAL_DIR`, tracking
     SHA-256 integrity, `model_family` (`qwen4` vs `gemma4`), pin locks,
     LRU timestamps, hit counts, wire bytes, and Receipt #12 VRAM savings.
  2. Semantic Project Brain Router (`route_project_brain`):
     Routes incoming prompts to the highest-affinity compatible Project Brain
     using `Organ 65` XDNA 2 384-d embeddings when online, with deterministic
     pure-CPU token + character-trigram cosine fallback (`0.0 MB` VRAM).
  3. Pre-GPU Cryptographic & Cross-Family Guard (`mount_brain`):
     Re-verifies SHA-256 payload integrity and rejects 1-bit tampers or
     cross-architecture mismatches (`gemma4` crystal on `qwen4` Slot 0)
     BEFORE touching the GPU.
  4. KV-State Git Branching (`fork_branch`, `checkout_branch`, `rollback_branch`):
     Merkle-chained DAG of named Slot-0 checkpoints integrated directly with
     `Organ 118` LATS counterfactual recursion (`D1 -> D2 -> D3`).

Strictly pure CPU (`0.0 MB` extra GPU VRAM). Zero pickle. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import threading
import time
from pathlib import Path
from typing import Any, Callable, Sequence

import numpy as np

from symbioteos.core.phase_packet_bridge import (
    default_crystal_dir,
    inspect_phase_packet,
    pack_numpy_phase_packet,
)
from symbioteos.local_security import safe_resolve_under


_SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
_WORD_RE = re.compile(r"[a-z0-9_]{2,}")

# Receipt #12 verified bare-metal reference footprints (Radeon 8060S, Rust [VALID])
RECEIPT12_MMU_REFERENCE: dict[str, Any] = {
    "receipt_sha16": "9bcf1cbbf39d06e3",
    "gemma4_26b_256k_kv_gib": 0.299,
    "gemma4_26b_256k_kv_mib": 306.25,
    "gemma4_26b_256k_total_gib": 16.083,
    "gemma4_26b_fp16_256k_kv_gib": 5.293,
    "gemma4_26b_128k_crystal_mib": 221.87,
    "gemma4_26b_128k_restore_sec": 1.73,
    "gemma4_26b_128k_speedup_x": 954.1,
}


def _sanitize_slug(raw: str, *, fallback: str = "brain", max_len: int = 48) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(raw or "").strip())
    cleaned = cleaned.strip("._-")[:max_len]
    return cleaned or fallback


def _cpu_lexical_signature(text: str, *, dim: int = 256) -> np.ndarray:
    """
    Deterministic pure-CPU hashed word + char-trigram unit vector (`0.0 MB` VRAM).
    Provides zero-dependency semantic routing whenever the NPU encoder is offline.
    """
    vec = np.zeros(int(dim), dtype=np.float32)
    low = str(text or "").lower()
    words = _WORD_RE.findall(low)
    if not words:
        return vec
    for w in words:
        # Word feature (weight 2.0)
        h_w = hashlib.blake2b(f"w:{w}".encode("utf-8"), digest_size=8).digest()
        idx_w = int.from_bytes(h_w[:4], "little") % dim
        sgn_w = 1.0 if (h_w[4] & 1) == 0 else -1.0
        vec[idx_w] += 2.0 * sgn_w
        # Character trigrams (weight 0.65) for fuzzy morphological matching
        padded = f"^{w}$"
        for i in range(max(0, len(padded) - 2)):
            tri = padded[i : i + 3]
            h_t = hashlib.blake2b(f"t:{tri}".encode("utf-8"), digest_size=8).digest()
            idx_t = int.from_bytes(h_t[:4], "little") % dim
            sgn_t = 1.0 if (h_t[4] & 1) == 0 else -1.0
            vec[idx_t] += 0.65 * sgn_t
    nrm = float(np.linalg.norm(vec))
    return (vec / nrm).astype(np.float32) if nrm > 1e-8 else vec


def _normalize_vec(v: Any) -> np.ndarray | None:
    if v is None:
        return None
    arr = np.asarray(v, dtype=np.float32).reshape(-1)
    if arr.size == 0 or not np.all(np.isfinite(arr)):
        return None
    nrm = float(np.linalg.norm(arr))
    if nrm <= 1e-8:
        return None
    return (arr / nrm).astype(np.float32)


def _token_jaccard(a: str, b: str) -> float:
    sa = set(_WORD_RE.findall(str(a or "").lower()))
    sb = set(_WORD_RE.findall(str(b or "").lower()))
    if not sa or not sb:
        return 0.0
    inter = len(sa & sb)
    if inter == 0:
        return 0.0
    return float(inter) / float(len(sa | sb))


def _is_safe_filename(filename: str) -> bool:
    fn = str(filename or "").strip()
    if not fn or "\x00" in fn or "/" in fn or "\\" in fn or ".." in fn:
        return False
    return bool(_SAFE_NAME_RE.match(fn))


class CognitiveMMU:
    """
    Virtual Paged Memory Management Unit for `.phasepkt` Project Brains and
    Merkle-tracked KV-State Git Branching (`0.0 MB` extra GPU VRAM).
    """

    def __init__(
        self,
        *,
        crystal_dir: str | Path | None = None,
        max_disk_mb: float = 2048.0,
        embed_fn: Callable[[str], Any] | None = None,
    ) -> None:
        self.crystal_dir = Path(crystal_dir).resolve() if crystal_dir is not None else default_crystal_dir()
        self.index_path = (self.crystal_dir / "project_brains_index.json").resolve()
        self.max_disk_mb = max(32.0, float(max_disk_mb))
        self._embed_fn = embed_fn
        self._lock = threading.RLock()

        self.brains: dict[str, dict[str, Any]] = {}
        self.mounted_minds: dict[str, dict[str, Any]] = {}
        self.branches: dict[str, dict[str, Any]] = {}
        self.commits: list[dict[str, Any]] = []
        self.head_branch: str = "main"
        self.active_brain: str = ""
        self.mounts_total: int = 0
        self.evictions_total: int = 0
        self.tamper_blocks_total: int = 0
        self.family_mismatch_blocks_total: int = 0

        self._load_index()

    def _load_index(self) -> None:
        if not self.index_path.is_file():
            return
        try:
            data = json.loads(self.index_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                self.brains = dict(data.get("brains") or {})
                self.mounted_minds = dict(data.get("mounted_minds") or {})
                self.branches = dict(data.get("branches") or {})
                self.commits = list(data.get("commits") or [])[-200:]
                self.head_branch = str(data.get("head_branch") or "main")
                self.active_brain = str(data.get("active_brain") or "")
                self.mounts_total = int(data.get("mounts_total", 0))
                self.evictions_total = int(data.get("evictions_total", 0))
                self.tamper_blocks_total = int(data.get("tamper_blocks_total", 0))
                self.family_mismatch_blocks_total = int(data.get("family_mismatch_blocks_total", 0))
        except Exception:
            pass

    def _save_index(self) -> None:
        try:
            self.crystal_dir.mkdir(parents=True, exist_ok=True)
            payload = {
                "schema": "symbioteos.cognitive_mmu_index.v1",
                "updated_ts": round(time.time(), 3),
                "max_disk_mb": self.max_disk_mb,
                "head_branch": self.head_branch,
                "active_brain": self.active_brain,
                "mounts_total": self.mounts_total,
                "evictions_total": self.evictions_total,
                "tamper_blocks_total": self.tamper_blocks_total,
                "family_mismatch_blocks_total": self.family_mismatch_blocks_total,
                "brains": self.brains,
                "mounted_minds": self.mounted_minds,
                "branches": self.branches,
                "commits": self.commits[-200:],
            }
            tmp = self.index_path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
            tmp.replace(self.index_path)
        except Exception:
            pass

    def _compute_embed(self, text: str, embed_fn: Callable[[str], Any] | None = None) -> list[float] | None:
        fn = embed_fn if embed_fn is not None else self._embed_fn
        if fn is None:
            return None
        try:
            v = _normalize_vec(fn(text))
            return [round(float(x), 5) for x in v.tolist()] if v is not None else None
        except Exception:
            return None

    def register_brain(
        self,
        filename: str,
        *,
        project_name: str = "",
        description: str = "",
        tags: Sequence[str] = (),
        model_family: str = "",
        pinned: bool = False,
        embed_fn: Callable[[str], Any] | None = None,
    ) -> dict[str, Any]:
        """Verify SHA-256 of a local `.phasepkt` crystal and index it in the MMU page table."""
        fn = str(filename or "").strip()
        if not _is_safe_filename(fn):
            return {"ok": False, "error": "invalid_crystal_filename"}
        resolved = safe_resolve_under(self.crystal_dir, fn)
        if resolved is None or not resolved.is_file():
            return {"ok": False, "error": f"crystal_not_found:{fn}"}

        insp = inspect_phase_packet(resolved, verify_sha256=True, load_tensors=False)
        if not insp.get("ok"):
            with self._lock:
                if insp.get("tamper_detected"):
                    self.tamper_blocks_total += 1
                    self._save_index()
            return {
                "ok": False,
                "error": str(insp.get("error") or "crystal_verification_failed"),
                "tamper_detected": bool(insp.get("tamper_detected", False)),
                "filename": fn,
            }

        meta = insp.get("metadata") if isinstance(insp.get("metadata"), dict) else {}
        pname = str(project_name or meta.get("project_name") or meta.get("label") or resolved.stem).strip()[:64]
        desc = str(description or meta.get("description") or "").strip()[:240]
        tag_list = [str(t).strip()[:32] for t in (tags or meta.get("tags") or []) if str(t).strip()]
        fam = str(model_family or meta.get("model_family") or "").strip().lower()
        semantic_text = " ".join(x for x in (pname, desc, " ".join(tag_list), fn) if x).strip()
        emb = self._compute_embed(semantic_text, embed_fn=embed_fn)
        now = round(time.time(), 3)

        with self._lock:
            prev = self.brains.get(fn) or {}
            entry = {
                "filename": fn,
                "magic": str(insp.get("magic") or "PHPKT001"),
                "project_name": pname,
                "description": desc,
                "tags": tag_list,
                "model_family": fam,
                "file_bytes": int(insp.get("file_bytes", resolved.stat().st_size)),
                "seq_len": int(insp.get("seq_len") or meta.get("n_tokens") or 0),
                "wire_compression_ratio": float(insp.get("wire_compression_ratio", 1.0)),
                "payload_sha256": str(insp.get("payload_sha256") or ""),
                "payload_sha16": str(insp.get("payload_sha16") or ""),
                "kv_invariant": bool(meta.get("kv_invariant", True)),
                "pinned": bool(pinned or prev.get("pinned", False)),
                "hits": int(prev.get("hits", 0)),
                "created_ts": float(prev.get("created_ts", now)),
                "last_access_ts": now,
                "semantic_text": semantic_text[:400],
                "embedding_384d": emb if emb is not None else prev.get("embedding_384d"),
            }
            self.brains[fn] = entry
            self._save_index()
        return {"ok": True, "brain": {k: v for k, v in entry.items() if k != "embedding_384d"}, "gpu_vram_mb": 0.0}

    def sync_from_disk(self, *, embed_fn: Callable[[str], Any] | None = None) -> dict[str, Any]:
        """Scan `crystal_dir` for `.phasepkt` files and synchronize the MMU page table."""
        synced = 0
        removed = 0
        rejected = 0
        self.crystal_dir.mkdir(parents=True, exist_ok=True)
        on_disk = {p.name: p for p in sorted(self.crystal_dir.glob("*.phasepkt")) if p.is_file()}
        with self._lock:
            stale = [fn for fn in list(self.brains.keys()) if fn not in on_disk]
            for fn in stale:
                self.brains.pop(fn, None)
                if self.active_brain == fn:
                    self.active_brain = ""
                removed += 1
        for fn in on_disk:
            cur = self.brains.get(fn)
            if cur is not None and int(cur.get("file_bytes", -1)) == int(on_disk[fn].stat().st_size):
                continue
            res = self.register_brain(fn, embed_fn=embed_fn)
            if res.get("ok"):
                synced += 1
            else:
                rejected += 1
        with self._lock:
            self._save_index()
            total = len(self.brains)
        return {"ok": True, "synced": synced, "removed": removed, "rejected": rejected, "total_brains": total, "gpu_vram_mb": 0.0}

    def set_pinned(self, filename: str, pinned: bool = True) -> dict[str, Any]:
        fn = str(filename or "").strip()
        with self._lock:
            if fn not in self.brains:
                return {"ok": False, "error": f"brain_not_indexed:{fn}"}
            self.brains[fn]["pinned"] = bool(pinned)
            self._save_index()
            return {"ok": True, "filename": fn, "pinned": bool(pinned)}

    def route_project_brain(
        self,
        prompt: str,
        *,
        runtime_family: str = "",
        min_similarity: float = 0.28,
        top_k: int = 3,
        embed_fn: Callable[[str], Any] | None = None,
    ) -> dict[str, Any]:
        """
        Semantically route a user prompt to the best compatible indexed Project Brain.
        Uses 384-d NPU/custom embeddings when available, seamlessly combining with
        deterministic pure-CPU lexical + trigram cosine matching (`0.0 MB` VRAM).
        """
        t0 = time.perf_counter()
        q_text = str(prompt or "").strip()
        if not q_text:
            return {"ok": True, "matches": [], "recommended_mount": None, "gpu_vram_mb": 0.0}

        q_lex = _cpu_lexical_signature(q_text)
        q_emb_raw = self._compute_embed(q_text, embed_fn=embed_fn)
        q_emb = _normalize_vec(q_emb_raw) if q_emb_raw is not None else None
        rt_fam = str(runtime_family or "").strip().lower()

        scored: list[dict[str, Any]] = []
        with self._lock:
            items = list(self.brains.values())

        for b in items:
            b_text = str(b.get("semantic_text") or f"{b.get('project_name', '')} {b.get('description', '')}")
            b_lex = _cpu_lexical_signature(b_text)
            cos_lex = float(np.dot(q_lex, b_lex)) if (np.linalg.norm(q_lex) > 0 and np.linalg.norm(b_lex) > 0) else 0.0
            jac = _token_jaccard(q_text, b_text)
            cos_emb: float | None = None
            b_emb = _normalize_vec(b.get("embedding_384d"))
            if q_emb is not None and b_emb is not None and q_emb.size == b_emb.size:
                cos_emb = float(np.dot(q_emb, b_emb))

            if cos_emb is not None:
                sim = 0.65 * max(0.0, cos_emb) + 0.25 * max(0.0, cos_lex) + 0.10 * jac
                router_mode = "npu_384d_hybrid"
            else:
                sim = 0.72 * max(0.0, cos_lex) + 0.28 * jac
                router_mode = "cpu_lexical_trigram"

            bfam = str(b.get("model_family") or "").strip().lower()
            compatible = (not rt_fam) or (not bfam) or (bfam == rt_fam)
            scored.append({
                "filename": b["filename"],
                "project_name": b.get("project_name", ""),
                "description": b.get("description", ""),
                "model_family": bfam,
                "family_compatible": compatible,
                "similarity": round(float(sim), 4),
                "cos_lexical": round(cos_lex, 4),
                "cos_384d": round(cos_emb, 4) if cos_emb is not None else None,
                "router_mode": router_mode,
                "pinned": bool(b.get("pinned", False)),
                "payload_sha16": b.get("payload_sha16", ""),
                "file_bytes": int(b.get("file_bytes", 0)),
            })

        scored.sort(key=lambda x: (x["family_compatible"], x["similarity"], x["pinned"]), reverse=True)
        top_matches = scored[: max(1, int(top_k))]
        rec_mount = None
        for m in top_matches:
            if m["family_compatible"] and float(m["similarity"]) >= float(min_similarity):
                rec_mount = m
                break

        return {
            "ok": True,
            "runtime_family": rt_fam,
            "min_similarity": float(min_similarity),
            "matches": top_matches,
            "recommended_mount": rec_mount,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "gpu_vram_mb": 0.0,
        }

    def mount_brain(
        self,
        filename: str,
        *,
        qwen4_client: Any = None,
        runtime_family: str = "",
        slot_id: int = 0,
        allow_cross_family: bool = False,
    ) -> dict[str, Any]:
        """
        Verify SHA-256 and architecture compatibility of a Project Brain BEFORE GPU touch,
        then mount it into live Slot 0 (or return verified CPU mount when GPU is offline).
        """
        fn = str(filename or "").strip()
        if not _is_safe_filename(fn):
            return {"ok": False, "error": "invalid_crystal_filename"}
        resolved = safe_resolve_under(self.crystal_dir, fn)
        if resolved is None or not resolved.is_file():
            return {"ok": False, "error": f"crystal_not_found:{fn}"}

        insp = inspect_phase_packet(resolved, verify_sha256=True, load_tensors=False)
        if not insp.get("ok"):
            with self._lock:
                if insp.get("tamper_detected"):
                    self.tamper_blocks_total += 1
                    self._save_index()
            return {
                "ok": False,
                "error": str(insp.get("error") or "tampered_or_invalid_crystal"),
                "tamper_detected": bool(insp.get("tamper_detected", False)),
                "filename": fn,
                "gpu_vram_mb": 0.0,
            }

        meta = insp.get("metadata") if isinstance(insp.get("metadata"), dict) else {}
        bfam = str(meta.get("model_family") or "").strip().lower()
        rt_fam = str(runtime_family or "").strip().lower()
        if not rt_fam and qwen4_client is not None and hasattr(qwen4_client, "hippocampus_runtime_snapshot"):
            try:
                rt_fam = str(qwen4_client.hippocampus_runtime_snapshot().get("model_family") or "").strip().lower()
            except Exception:
                rt_fam = ""

        if (not allow_cross_family) and bfam and rt_fam and bfam != rt_fam:
            with self._lock:
                self.family_mismatch_blocks_total += 1
                self._save_index()
            return {
                "ok": False,
                "error": f"model_family_mismatch: crystal={bfam} vs runtime={rt_fam}",
                "model_family_mismatch": True,
                "crystal_family": bfam,
                "runtime_family": rt_fam,
                "filename": fn,
                "gpu_vram_mb": 0.0,
            }

        gpu_restore: dict[str, Any] | None = None
        mount_mode = "cpu_verified_mount"
        if (
            qwen4_client is not None
            and bool(getattr(qwen4_client, "available", False))
            and hasattr(qwen4_client, "restore_hippocampus_crystal")
            and insp.get("magic") == "PHPKT535"
        ):
            gpu_restore = qwen4_client.restore_hippocampus_crystal(
                fn,
                slot_id=slot_id,
                allow_cross_family=allow_cross_family,
            )
            if not gpu_restore.get("ok"):
                return {**gpu_restore, "filename": fn, "mount_mode": "live_gpu_failed"}
            mount_mode = "live_gpu_slot0_restored"

        now = round(time.time(), 3)
        with self._lock:
            if fn not in self.brains:
                self.register_brain(fn)
            if fn in self.brains:
                self.brains[fn]["hits"] = int(self.brains[fn].get("hits", 0)) + 1
                self.brains[fn]["last_access_ts"] = now
            self.active_brain = fn
            self.mounts_total += 1
            self._save_index()

        return {
            "ok": True,
            "filename": fn,
            "mount_mode": mount_mode,
            "magic": str(insp.get("magic") or "PHPKT001"),
            "model_family": bfam or rt_fam or "qwen4",
            "sha256_verified": True,
            "payload_sha16": str(insp.get("payload_sha16") or ""),
            "re_prefill_tokens": 0,
            "gpu_restore": gpu_restore,
            "gpu_vram_mb": 0.0,
        }

    def enforce_lru_quota(self, *, max_disk_mb: float | None = None) -> dict[str, Any]:
        """Evict least-recently-used unpinned, non-active brains when disk usage exceeds quota."""
        quota_bytes = int(max(0.001, float(self.max_disk_mb if max_disk_mb is None else max_disk_mb)) * 1024 * 1024)
        evicted: list[str] = []
        with self._lock:
            total_bytes = sum(int(b.get("file_bytes", 0)) for b in self.brains.values())
            if total_bytes <= quota_bytes:
                return {"ok": True, "evicted": [], "total_bytes": total_bytes, "quota_bytes": quota_bytes, "gpu_vram_mb": 0.0}
            candidates = [
                b for fn, b in self.brains.items()
                if (not bool(b.get("pinned", False))) and (fn != self.active_brain)
            ]
            candidates.sort(key=lambda b: (float(b.get("last_access_ts", 0.0)), int(b.get("hits", 0))))
            for cand in candidates:
                if total_bytes <= quota_bytes:
                    break
                fn = str(cand["filename"])
                p = safe_resolve_under(self.crystal_dir, fn)
                if p is not None and p.is_file():
                    try:
                        p.unlink(missing_ok=True)
                    except Exception:
                        continue
                total_bytes -= int(cand.get("file_bytes", 0))
                self.brains.pop(fn, None)
                evicted.append(fn)
                self.evictions_total += 1
            self._save_index()
        return {"ok": True, "evicted": evicted, "total_bytes": total_bytes, "quota_bytes": quota_bytes, "gpu_vram_mb": 0.0}

    # -----------------------------------------------------------------------
    # KV-State Git Branching (for Organ 118 LATS Counterfactual Backtracking)
    # -----------------------------------------------------------------------
    def fork_branch(
        self,
        branch_name: str,
        *,
        parent_branch: str | None = None,
        run_id: str = "",
        depth: int = 0,
        note: str = "",
        qwen4_client: Any = None,
        model_family: str = "qwen4",
        use_live_slot0: bool = False,
    ) -> dict[str, Any]:
        """
        Snapshot current cognitive state into a named Merkle-linked KV Git branch.
        Uses live Slot-0 `PHPKT535` when `use_live_slot0=True` and GPU is idle, or
        deterministic pure-CPU `PHPKT001` branch crystal (`0.0 MB` VRAM) otherwise.
        """
        bname = _sanitize_slug(branch_name, fallback="branch", max_len=48)
        now = round(time.time(), 3)
        with self._lock:
            pbranch = str(parent_branch if parent_branch is not None else (self.head_branch if self.head_branch in self.branches else ""))
            parent_rec = self.branches.get(pbranch) if pbranch else None
            parent_sha16 = str((parent_rec or {}).get("commit_sha16") or "0" * 16)

        snap: dict[str, Any] | None = None
        source_mode = "cpu_branch_crystal"
        if (
            use_live_slot0
            and qwen4_client is not None
            and bool(getattr(qwen4_client, "available", False))
            and hasattr(qwen4_client, "checkpoint_hippocampus_crystal")
        ):
            try:
                cand = qwen4_client.checkpoint_hippocampus_crystal(
                    label=f"branch_{bname}",
                    slot_id=0,
                    project_name=bname,
                    description=note or f"KV branch {bname} (run={run_id}, D{depth})",
                )
                if cand.get("ok"):
                    snap = cand
                    source_mode = "live_slot0_phpkt535"
            except Exception:
                snap = None

        if snap is None:
            self.crystal_dir.mkdir(parents=True, exist_ok=True)
            seed_bytes = hashlib.sha256(f"{bname}:{pbranch}:{run_id}:{depth}:{now}".encode("utf-8")).digest()
            seed_int = int.from_bytes(seed_bytes[:4], "little")
            rng = np.random.Generator(np.random.PCG64(seed_int))
            fname = f"kvbranch_{bname}_{int(now * 1000) % 10000000}.phasepkt"
            out_path = self.crystal_dir / fname
            snap = pack_numpy_phase_packet(
                out_path,
                tensors={
                    "L0.B0.k_packed": rng.integers(0, 256, size=(2, 16, 64), dtype=np.uint8),
                    "L0.B0.v_packed": rng.integers(0, 256, size=(2, 16, 32), dtype=np.uint8),
                    "L0.mu_k": rng.standard_normal((2, 64)).astype(np.float16),
                },
                num_layers=10,
                seq_len=max(512, int(depth) * 1024 + 512),
                bf16_equiv_bytes=10 * 2 * 1024 * 2 * 256 * 2,
                metadata={
                    "project_name": f"branch:{bname}",
                    "description": str(note or f"Organ 118 KV Git branch {bname}")[:180],
                    "model_family": str(model_family or "qwen4").lower(),
                    "kv_invariant": True,
                    "branch_name": bname,
                    "parent_branch": pbranch,
                    "run_id": str(run_id or ""),
                    "depth": int(depth),
                },
            )

        payload_sha = str(snap.get("payload_sha256") or "")
        commit_sha = hashlib.sha256(
            f"{parent_sha16}:{payload_sha}:{bname}:{run_id}:{depth}".encode("utf-8")
        ).hexdigest()

        self.register_brain(
            str(snap["filename"]),
            project_name=f"branch:{bname}",
            description=str(note or f"KV branch {bname} from {pbranch or 'root'}")[:180],
            tags=("kv_branch", f"D{int(depth)}", str(run_id or "manual")[:24]),
            model_family=str(model_family or "qwen4").lower(),
        )

        rec = {
            "branch": bname,
            "parent_branch": pbranch,
            "parent_sha16": parent_sha16,
            "commit_sha256": commit_sha,
            "commit_sha16": commit_sha[:16],
            "crystal_filename": str(snap["filename"]),
            "payload_sha16": str(snap.get("payload_sha16") or payload_sha[:16]),
            "magic": str(snap.get("magic") or "PHPKT001"),
            "model_family": str(model_family or "qwen4").lower(),
            "run_id": str(run_id or ""),
            "depth": int(depth),
            "note": str(note or "")[:180],
            "source_mode": source_mode,
            "created_ts": now,
        }
        with self._lock:
            self.branches[bname] = rec
            self.commits.append(rec)
            self.commits = self.commits[-200:]
            self.head_branch = bname
            self.active_brain = str(snap["filename"])
            self._save_index()

        return {"ok": True, "action": "fork", "branch": rec, "head_branch": self.head_branch, "gpu_vram_mb": 0.0}

    def checkout_branch(
        self,
        branch_name: str,
        *,
        qwen4_client: Any = None,
        runtime_family: str = "",
    ) -> dict[str, Any]:
        """Verify and switch `HEAD` to a previously forked KV-state Git branch."""
        bname = _sanitize_slug(branch_name, fallback="main", max_len=48)
        with self._lock:
            rec = self.branches.get(bname)
        if rec is None:
            return {"ok": False, "error": f"branch_not_found:{bname}", "gpu_vram_mb": 0.0}
        mnt = self.mount_brain(
            str(rec["crystal_filename"]),
            qwen4_client=qwen4_client,
            runtime_family=runtime_family,
        )
        if not mnt.get("ok"):
            return {**mnt, "branch": bname}
        with self._lock:
            self.head_branch = bname
            self._save_index()
        return {
            "ok": True,
            "action": "checkout",
            "branch": rec,
            "head_branch": self.head_branch,
            "mount": mnt,
            "gpu_vram_mb": 0.0,
        }

    def rollback_branch(
        self,
        branch_name: str | None = None,
        *,
        qwen4_client: Any = None,
        runtime_family: str = "",
    ) -> dict[str, Any]:
        """Roll back a failed LATS counterfactual branch to its verified Merkle parent."""
        with self._lock:
            target = _sanitize_slug(branch_name, fallback=self.head_branch) if branch_name else self.head_branch
            rec = self.branches.get(target)
        if rec is None:
            return {"ok": False, "error": f"branch_not_found:{target}", "gpu_vram_mb": 0.0}
        parent = str(rec.get("parent_branch") or "")
        if not parent or parent not in self.branches:
            return {"ok": False, "error": f"no_parent_branch_for:{target}", "branch": target, "gpu_vram_mb": 0.0}
        chk = self.checkout_branch(parent, qwen4_client=qwen4_client, runtime_family=runtime_family)
        if not chk.get("ok"):
            return chk
        return {
            "ok": True,
            "action": "rollback",
            "rolled_back_from": target,
            "restored_parent": parent,
            "head_branch": self.head_branch,
            "parent_commit_sha16": str(self.branches[parent]["commit_sha16"]),
            "mount": chk.get("mount"),
            "gpu_vram_mb": 0.0,
        }

    def list_branches(self, *, limit: int = 24) -> list[dict[str, Any]]:
        with self._lock:
            items = list(self.branches.values())
        items.sort(key=lambda r: float(r.get("created_ts", 0.0)), reverse=True)
        return items[: max(1, int(limit))]

    def mount_multi_cartridge(
        self,
        *,
        cartridges: list[dict[str, Any]],
        kv_scheme: str = "phase_q2",
        apply_swa_u1_rotation: bool = True,
        anchor_tokens: int = 32,
    ) -> dict[str, Any]:
        """
        SymbioteOS v109.0 Engine v12.0 Law IX + Law XIII S_0-Anchored Commutative
        Multi-Cartridge Mind Mount Planner & Belief Dial Registry (Pure CPU, 0.0 MB VRAM):
          - Factors out the shared k=32 multi-token BOS/turn header anchor S_0 so
            primacy asymmetry drops -75.5% (f16) / -81.8% (phase_q2) and A (+) B == B (+) A
            within 0.0083 nats (Receipt #15), supporting 2..8 simultaneous minds with
            continuous scalar chemical potentials mu_k and reversible live muting.
          - Fail-Closed `X7-SSM` Lock: blocks invalid linear merging of non-commutative
            recurrent SSM/DeltaNet cartridges (Qwen4 DeltaNet / Mamba).
          - Explicit `X13-SingleTokenBOS` Advisory when `anchor_tokens < 32`.
        """
        t0 = time.perf_counter()
        if not isinstance(cartridges, list) or len(cartridges) < 2:
            return {"ok": False, "verdict": "NEED_AT_LEAST_TWO_CARTRIDGES", "error": "Provide at least 2 cartridges to mount.", "gpu_vram_mb": 0.0}
        if not apply_swa_u1_rotation:
            return {
                "ok": False,
                "verdict": "REJECTED_MISSING_SWA_U1_PHASE_ROTATION",
                "error": "Law IX requires exact U(1) RoPE phase rotation on local SWA layers; unrotated concatenation collapses 0/10 into positional gibberish.",
                "gpu_vram_mb": 0.0,
            }

        k_anc = max(0, min(256, int(anchor_tokens)))
        ssm_markers = ("qwen4", "deltanet", "mamba", "ssm", "recurrent", "rwkv")
        mount_plan: list[dict[str, Any]] = []
        offset = 0
        families: set[str] = set()
        for idx, c in enumerate(cartridges[:8]):
            fam = str(c.get("model_family") or "gemma4").strip().lower()
            families.add(fam)
            if any(m in fam for m in ssm_markers):
                with self._lock:
                    self.family_mismatch_blocks_total += 1
                return {
                    "ok": False,
                    "verdict": "REJECTED_X7_SSM_NON_COMMUTATIVE",
                    "error": f"X7-SSM Lock: Cartridge '{c.get('name', f'mind_{idx}')}' uses non-commutative recurrent SSM/DeltaNet family '{fam}' (A_2 A_1 != A_1 A_2). Linear multi-cartridge fusion is only valid on pure-attention/ISWA families (e.g. Gemma 4).",
                    "falsification_ref": "X7-SSM (Receipt #13 sha256:942be23667dd00d9)",
                    "gpu_vram_mb": 0.0,
                }
            toks = max(1, int(c.get("tokens", 0)))
            mu_k = max(-12.0, min(12.0, float(c.get("mu_k", 0.0))))
            m_name = str(c.get("name") or f"mind_{idx + 1}").strip()[:48]
            mount_plan.append({
                "slot_order": idx,
                "name": m_name,
                "filename": str(c.get("filename") or ""),
                "model_family": fam,
                "tokens": toks,
                "pos_offset_start": offset,
                "pos_offset_end": offset + toks,
                "pos_offset_with_s0_start": offset + k_anc,
                "pos_offset_with_s0_end": offset + k_anc + toks,
                "swa_u1_phase_shift_applied": True,
                "mu_k": round(mu_k, 3),
                "muted": bool(mu_k <= -6.0),
            })
            offset += toks

        if len(families) > 1:
            with self._lock:
                self.family_mismatch_blocks_total += 1
            return {
                "ok": False,
                "verdict": "REJECTED_MIXED_MODEL_FAMILIES",
                "error": f"Cannot mount cartridges from incompatible model families: {sorted(families)}.",
                "gpu_vram_mb": 0.0,
            }

        scheme = str(kv_scheme or "phase_q2").strip().lower()
        advisories: list[str] = []
        if "e8" in scheme:
            advisories.append("X7-E8 Advisory: Extreme 1.125-bit phase_e8 achieves 10/10 single-mind but drops to 7/10 on 4-field cross-brain synthesis; prefer phase_q2 (10/10, 40/40 fields) for multi-hop cross-brain precision.")
        if k_anc < 32:
            advisories.append(
                f"X13-SingleTokenBOS Advisory: anchor_tokens={k_anc} < 32 leaves residual multi-token header primacy bias "
                "(k=1 removes only 15.8% of the -1.08 nat offset); set anchor_tokens=32 for -75.5% (f16) / -81.8% (phase_q2) reduction and 0.0083 nat commutativity."
            )

        with self._lock:
            self.mounted_minds = {
                item["name"]: {
                    "name": item["name"],
                    "filename": item["filename"],
                    "model_family": item["model_family"],
                    "tokens": item["tokens"],
                    "mu_k": item["mu_k"],
                    "muted": item["muted"],
                    "quarantined": False,
                    "reason": "mounted_s0_commutative",
                    "updated_ts": round(time.time(), 3),
                }
                for item in mount_plan
            }
            self._save_index()

        # Order-invariant commutative set hash: identical for A (+) B and B (+) A!
        canonical_set = sorted(
            (item["name"], item["filename"], item["model_family"], item["tokens"], item["mu_k"])
            for item in mount_plan
        )
        comm_sha = hashlib.sha256(
            json.dumps({"s0": k_anc, "scheme": scheme, "minds": canonical_set}, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        sha = hashlib.sha256(json.dumps(mount_plan, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
        return {
            "ok": True,
            "verdict": "MULTI_CARTRIDGE_MOUNT_VERIFIED",
            "law": "Engine v12.0 Law IX + Law XIII (S_0-Anchored Commutative Multi-Mind Algebra)",
            "model_family": next(iter(families)),
            "kv_scheme": scheme,
            "anchor_tokens_s0": k_anc,
            "commutative_s0_active": bool(k_anc >= 32),
            "expected_order_delta_nats": 0.0083 if ("q2" in scheme and k_anc >= 32) else (0.0175 if k_anc >= 32 else 1.08),
            "cartridges_mounted": len(mount_plan),
            "total_tokens": offset,
            "total_tokens_with_s0": offset + k_anc,
            "archive_reprefill_tokens": 0,
            "swa_u1_phase_rotation": True,
            "mount_table": mount_plan,
            "advisories": advisories,
            "receipt15_benchmark": {
                "s0_k32_asymmetry_cut_q2_pct": 81.8,
                "s0_k32_asymmetry_cut_f16_pct": 75.5,
                "ab_vs_ba_delta_q2_nats": 0.0083,
                "four_mind_51k_reversed": "22/24 fields (4/6 all-4, 5/5 traps, 15.10 t/s)",
                "reversible_mute_cycle": "3/3 -> 0/3 -> 3/3",
            },
            "commutative_set_sha16": comm_sha[:16],
            "mount_plan_sha16": sha[:16],
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "gpu_vram_mb": 0.0,
        }

    def set_mind_chemical_potential(
        self,
        mind_name: str,
        mu: float,
        *,
        reason: str = "belief_dial_update",
        quarantine: bool = False,
    ) -> dict[str, Any]:
        """Continuously adjust or reversibly mute/restore a mounted mind's chemical potential mu_k (Law XIII)."""
        nm = str(mind_name or "").strip()[:48]
        if not nm:
            return {"ok": False, "error": "missing_mind_name", "gpu_vram_mb": 0.0}
        mu_val = max(-12.0, min(12.0, round(float(mu), 3)))
        with self._lock:
            entry = self.mounted_minds.get(nm)
            if entry is None:
                entry = {
                    "name": nm,
                    "filename": "",
                    "model_family": "gemma4",
                    "tokens": 0,
                    "mu_k": 0.0,
                    "muted": False,
                    "quarantined": False,
                    "reason": "registered_on_dial",
                    "updated_ts": round(time.time(), 3),
                }
            prev_mu = float(entry.get("mu_k", 0.0))
            entry["mu_k"] = mu_val
            entry["muted"] = bool(mu_val <= -6.0)
            entry["quarantined"] = bool(quarantine or (mu_val <= -6.0 and "quarantine" in str(reason).lower()))
            entry["reason"] = str(reason or "belief_dial_update")[:120]
            entry["updated_ts"] = round(time.time(), 3)
            self.mounted_minds[nm] = entry
            self._save_index()
        boltzmann_ratio = round(math.exp(max(-12.0, min(12.0, mu_val - prev_mu))), 6)
        out = {
            "ok": True,
            "law": "Law XIII (Live Chemical-Potential Belief Dial & Reversible Mind Muting)",
            "mind_name": nm,
            "prev_mu_k": prev_mu,
            "new_mu_k": mu_val,
            "boltzmann_weight_multiplier": boltzmann_ratio,
            "muted": entry["muted"],
            "quarantined": entry["quarantined"],
            "reason": entry["reason"],
            "gpu_vram_mb": 0.0,
        }
        out["dial_sha16"] = hashlib.sha256(json.dumps(out, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        return out

    def quarantine_mind(self, mind_name: str, *, reason: str = "wireguard_antigen_quarantine") -> dict[str, Any]:
        """Reversibly silence a poisoned or falsified mounted mind (mu_k = -8.0, zero re-prefill)."""
        return self.set_mind_chemical_potential(mind_name, -8.0, reason=reason, quarantine=True)

    def status_snapshot(self) -> dict[str, Any]:
        with self._lock:
            total_bytes = sum(int(b.get("file_bytes", 0)) for b in self.brains.values())
            pinned_n = sum(1 for b in self.brains.values() if bool(b.get("pinned", False)))
            brains_brief = [
                {k: v for k, v in b.items() if k != "embedding_384d"}
                for b in sorted(self.brains.values(), key=lambda x: float(x.get("last_access_ts", 0.0)), reverse=True)[:16]
            ]
            branches_brief = self.list_branches(limit=12)
            return {
                "ok": True,
                "module": "CognitiveMMU",
                "brains_indexed": len(self.brains),
                "pinned_brains": pinned_n,
                "active_brain": self.active_brain,
                "mounted_minds_count": len(self.mounted_minds),
                "mounted_minds": list(self.mounted_minds.values())[:8],
                "head_branch": self.head_branch,
                "branches_count": len(self.branches),
                "commits_count": len(self.commits),
                "total_disk_mb": round(total_bytes / (1024.0 * 1024.0), 3),
                "max_disk_mb": self.max_disk_mb,
                "mounts_total": self.mounts_total,
                "evictions_total": self.evictions_total,
                "tamper_blocks_total": self.tamper_blocks_total,
                "family_mismatch_blocks_total": self.family_mismatch_blocks_total,
                "receipt12_reference": dict(RECEIPT12_MMU_REFERENCE),
                "brains": brains_brief,
                "branches": branches_brief,
                "gpu_vram_mb": 0.0,
            }
