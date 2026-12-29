"""
SymbioteOS v39.0 Core Module: Organ 65 Private Local Hybrid RAG & Local Whisper ONNX STT
========================================================================================
Delivers two zero-GPU-VRAM capabilities powered by the decoupled XDNA 2 NPU / ONNX
sidecar lane (strictly decoupled from Qwen4's Slot-1 2048-d Law 26/29/Sheaf geometry):

  1. Organ 65 Private Local Hybrid RAG (`Organ65HybridRagEngine`):
       - Indexes local workspace docs, code, receipts, and dropped files under
         strict path-jail and secret-exclusion hygiene.
       - Fuses exact pure-Python BM25 (k1=1.5, b=0.75) with 384-d INT8 ONNX
         `bge-small-en-v1.5` dense cosine similarity via Reciprocal Rank Fusion.
       - Emits compact provenance-locked citations (path, line range, SHA-256)
         so Qwen4's 16K context is grounded in verified local files without
         retraining weights.

  2. Zero-GPU Local Whisper ONNX STT (`LocalWhisperOnnxEngine`):
       - Pure-NumPy 80-bin Slaney log-Mel spectrogram (16 kHz, n_fft=400, hop=160)
         + `onnx-community/whisper-tiny.en` INT8 ONNX encoder + KV-cached merged
         decoder (`0.0 MB` GPU VRAM, zero ffmpeg required for browser PCM16/WAV).
       - Returns crisp transcripts plus normalized waveform envelope bins for the
         3D Living Organism v5 Ultraviolet NPU Halo.

Strictly 0.0 MB extra GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import math
import os
import re
import struct
import tempfile
import threading
import time
import wave
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

from symbioteos.core.phase_lattice_codec import PhaseLatticeIndex
from symbioteos.core.xdna2_npu_sidecar import BGE_DIM, XDNA2NpuRuntime

WHISPER_REPO_ID = "onnx-community/whisper-tiny.en"
WHISPER_ENCODER_FILE = "onnx/encoder_model_int8.onnx"
WHISPER_DECODER_FILE = "onnx/decoder_model_merged_int8.onnx"
WHISPER_TOK_FILE = "tokenizer.json"

_ALLOWED_RAG_EXTS = {".md", ".py", ".txt", ".json", ".csv", ".toml"}
_SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", "scratch", ".pytest_cache", "dist", "build"}
_SKIP_FILE_RE = re.compile(r"(?:\.env|secret|token|credential|id_rsa|\.pem|\.key|password)", re.I)
_WORD_RE = re.compile(r"[a-z0-9_]{2,}")


def _tokenize_bm25(text: str) -> list[str]:
    return _WORD_RE.findall(str(text or "").lower())


def _chunk_text_lines(text: str, rel_path: str, *, max_chars: int = 900, overlap_lines: int = 3) -> list[dict[str, Any]]:
    lines = str(text or "").splitlines()
    if not lines:
        return []
    chunks: list[dict[str, Any]] = []
    i = 0
    n = len(lines)
    while i < n:
        buf: list[str] = []
        chars = 0
        start_line = i + 1
        while i < n and (chars + len(lines[i]) + 1 <= max_chars or not buf):
            buf.append(lines[i])
            chars += len(lines[i]) + 1
            i += 1
        end_line = i
        body = "\n".join(buf).strip()
        if len(body) >= 24:
            sha = hashlib.sha256(f"{rel_path}:{start_line}:{end_line}:{body}".encode("utf-8")).hexdigest()[:12]
            chunks.append({
                "path": rel_path.replace("\\", "/"),
                "line_start": start_line,
                "line_end": end_line,
                "sha12": sha,
                "text": body[:1200],
            })
        if i < n and overlap_lines > 0:
            i = max(start_line, i - overlap_lines)
    return chunks


class Organ65HybridRagEngine:
    """
    Organ 65: Private Local Hybrid RAG (BM25 + 384-d XDNA 2 / ONNX bge-small-en-v1.5
    fused via Reciprocal Rank Fusion, 0.0 MB GPU VRAM).
    """

    def __init__(
        self,
        npu_runtime: XDNA2NpuRuntime,
        *,
        index_dir: Path | None = None,
        workspace_root: Path | None = None,
    ) -> None:
        self.npu = npu_runtime
        base_local = Path(os.environ.get("LOCALAPPDATA", tempfile.gettempdir())) / "SymbioteOS"
        self.index_dir = Path(index_dir) if index_dir is not None else base_local
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.meta_path = self.index_dir / "organ65_hybrid_rag_meta.json"
        self.vec_path = self.index_dir / "organ65_hybrid_rag_vecs.npz"
        self.lattice_path = self.index_dir / "organ65_hybrid_rag_lattice.npz"
        self.workspace_root = Path(workspace_root).resolve() if workspace_root is not None else None

        self._lock = threading.Lock()
        self.chunks: list[dict[str, Any]] = []
        self.vectors: np.ndarray = np.zeros((0, BGE_DIM), dtype=np.float32)
        self.lattice_index: PhaseLatticeIndex = PhaseLatticeIndex(dim=BGE_DIM, preset="vq4d_256", remove_carrier=True)
        self._doc_tfs: list[Counter[str]] = []
        self._doc_lens: list[int] = []
        self._df: Counter[str] = Counter()
        self._postings: dict[str, list[tuple[int, int]]] = {}
        self._avgdl: float = 1.0

        self.queries_total: int = 0
        self.hits_returned_total: int = 0
        self.last_search_ms: float = 0.0
        self.last_index_ms: float = 0.0
        self.last_query: str = ""
        self.last_hits: list[dict[str, Any]] = []

        self._load_index()

    def _rebuild_bm25_stats(self) -> None:
        self._doc_tfs = []
        self._doc_lens = []
        self._df = Counter()
        self._postings = {}
        for idx, ch in enumerate(self.chunks):
            toks = _tokenize_bm25(f"{ch.get('path', '')} {ch.get('text', '')}")
            tf = Counter(toks)
            self._doc_tfs.append(tf)
            self._doc_lens.append(len(toks))
            for term, cnt in tf.items():
                self._df[term] += 1
                self._postings.setdefault(term, []).append((idx, cnt))
        self._avgdl = (sum(self._doc_lens) / max(1, len(self._doc_lens))) if self._doc_lens else 1.0

    def _rebuild_lattice_index(self) -> None:
        self.lattice_index = PhaseLatticeIndex(dim=BGE_DIM, preset="vq4d_256", remove_carrier=True)
        if self.vectors.shape[0] > 0:
            self.lattice_index.fit(self.vectors)

    def _save_index(self) -> None:
        try:
            self._rebuild_lattice_index()
            self.meta_path.write_text(
                json.dumps({"schema": "Organ65_HybridRAG_v97.0", "chunks": self.chunks}, separators=(",", ":")),
                encoding="utf-8",
            )
            np.savez_compressed(str(self.vec_path), vectors=self.vectors.astype(np.float16))
            if self.lattice_index.n_vectors > 0:
                self.lattice_index.save_npz(self.lattice_path)
        except Exception:
            pass

    def _load_index(self) -> None:
        if not (self.meta_path.exists() and self.vec_path.exists()):
            return
        try:
            meta = json.loads(self.meta_path.read_text(encoding="utf-8"))
            chunks = meta.get("chunks") or []
            npz = np.load(str(self.vec_path), allow_pickle=False)
            vecs = npz["vectors"].astype(np.float32)
            if len(chunks) == vecs.shape[0] and vecs.ndim == 2 and vecs.shape[1] == BGE_DIM:
                self.chunks = chunks
                self.vectors = vecs
                self._rebuild_bm25_stats()
                if self.lattice_path.exists():
                    try:
                        loaded_lat = PhaseLatticeIndex.load_npz(self.lattice_path)
                        if loaded_lat.n_vectors == len(chunks) and loaded_lat.dim == BGE_DIM:
                            self.lattice_index = loaded_lat
                        else:
                            self._rebuild_lattice_index()
                    except Exception:
                        self._rebuild_lattice_index()
                else:
                    self._rebuild_lattice_index()
        except Exception:
            self.chunks = []
            self.vectors = np.zeros((0, BGE_DIM), dtype=np.float32)
            self.lattice_index = PhaseLatticeIndex(dim=BGE_DIM, preset="vq4d_256", remove_carrier=True)

    def ingest_document(self, rel_path: str, text: str, *, max_chunks: int = 24) -> dict[str, Any]:
        """Index or update a single document into the Hybrid RAG store (0.0 MB VRAM)."""
        t0 = time.perf_counter()
        rel_clean = str(rel_path or "inline_doc.txt").replace("\\", "/")
        new_chunks = _chunk_text_lines(text, rel_clean)[:max_chunks]
        if not new_chunks:
            return {"ok": False, "indexed_chunks": 0, "elapsed_ms": 0.0}
        vecs, _ = self.npu.embed_texts([c["text"] for c in new_chunks])
        with self._lock:
            keep_idx = [i for i, c in enumerate(self.chunks) if c.get("path") != rel_clean]
            if len(keep_idx) != len(self.chunks):
                self.chunks = [self.chunks[i] for i in keep_idx]
                self.vectors = self.vectors[keep_idx] if keep_idx else np.zeros((0, BGE_DIM), dtype=np.float32)
            self.chunks.extend(new_chunks)
            self.vectors = np.vstack([self.vectors, vecs]) if self.vectors.shape[0] else vecs
            self._rebuild_bm25_stats()
            self._save_index()
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_index_ms = ms
        return {
            "ok": True,
            "path": rel_clean,
            "indexed_chunks": len(new_chunks),
            "total_chunks": len(self.chunks),
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def index_workspace(
        self,
        root_dir: Path | None = None,
        *,
        max_files: int = 140,
        max_chunks_total: int = 1200,
        max_file_bytes: int = 220_000,
        chunks_per_file: int = 16,
    ) -> dict[str, Any]:
        """Scan and index key workspace docs/code under strict path-jail hygiene."""
        t0 = time.perf_counter()
        root = Path(root_dir).resolve() if root_dir is not None else self.workspace_root
        if root is None or not root.exists():
            return {"ok": False, "error": "workspace_root not set", "files_indexed": 0, "chunks_indexed": 0}

        candidates: list[Path] = []
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in sorted(dirnames) if d not in _SKIP_DIRS and not d.startswith(".")]
            for fn in sorted(filenames):
                if _SKIP_FILE_RE.search(fn):
                    continue
                fp = Path(dirpath) / fn
                if fp.suffix.lower() not in _ALLOWED_RAG_EXTS:
                    continue
                try:
                    if fp.stat().st_size > max_file_bytes or fp.stat().st_size < 40:
                        continue
                except OSError:
                    continue
                candidates.append(fp)

        # Prioritize docs/readme/core modules first so the budget covers highest-value knowledge
        def _prio(p: Path) -> tuple[int, str]:
            rel = str(p.relative_to(root)).replace("\\", "/").lower()
            if rel.endswith(".md"):
                return (0, rel)
            if "symbioteos/core/" in rel:
                return (1, rel)
            if rel.startswith("symbioteos/"):
                return (2, rel)
            if "receipts/" in rel and rel.endswith(".json"):
                return (3, rel)
            return (4, rel)

        candidates.sort(key=_prio)
        all_chunks: list[dict[str, Any]] = []
        files_used = 0
        for fp in candidates[:max_files]:
            if len(all_chunks) >= max_chunks_total:
                break
            try:
                txt = fp.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            rel = str(fp.relative_to(root)).replace("\\", "/")
            v_dom = "ovip_proofs" if rel.endswith(".symproof.json") else ("receipts" if rel.startswith("receipts/") else "repo")
            chs = _chunk_text_lines(txt, rel, max_chars=900)[:max(4, int(chunks_per_file))]
            if chs:
                for c in chs:
                    c["vault_domain"] = v_dom
                remaining = max_chunks_total - len(all_chunks)
                all_chunks.extend(chs[:remaining])
                files_used += 1

        if not all_chunks:
            return {"ok": False, "files_indexed": 0, "chunks_indexed": 0, "elapsed_ms": 0.0}

        vecs, emb_ms = self.npu.embed_texts([c["text"] for c in all_chunks])
        with self._lock:
            self.chunks = all_chunks
            self.vectors = vecs
            self._rebuild_bm25_stats()
            self._save_index()
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_index_ms = ms
        return {
            "ok": True,
            "files_indexed": files_used,
            "chunks_indexed": len(all_chunks),
            "embed_ms": emb_ms,
            "elapsed_ms": ms,
            "bge_provider": self.npu.bge_provider,
            "gpu_vram_mb": 0.0,
        }

    def index_scientific_vault(
        self,
        *,
        ovip_dir: Path | None = None,
        skills_path: Path | None = None,
        science_dir: Path | None = None,
    ) -> dict[str, Any]:
        """
        Organ 65 v2 Domain-Partitioned Scientific Vault Indexer (0.0 MB GPU VRAM):
        Ingests sealed OVIP `.symproof.json` claims, verified Organ 56 Procedural Skill
        Cartridges, and optional local science_vault docs into the XDNA 2 NPU Hybrid RAG.
        """
        t0 = time.perf_counter()
        docs: list[tuple[str, str, str]] = []  # (rel_path, text, vault_domain)
        if ovip_dir is not None and Path(ovip_dir).is_dir():
            for bp in sorted(Path(ovip_dir).glob("*.symproof.json"))[-40:]:
                try:
                    obj = json.loads(bp.read_text(encoding="utf-8", errors="replace"))
                    claims_txt = "\n".join(
                        f"- [{c.get('label', 'EXACT')}] {c.get('id', '')}: {c.get('statement', '')}"
                        for c in (obj.get("claims") or [])
                    )
                    body = f"OVIP Proof Bundle: {obj.get('title', bp.stem)}\nNotes: {obj.get('notes', '')}\n{claims_txt}"
                    docs.append((f"ovip_vault/{bp.name}", body, "ovip_proofs"))
                except Exception:
                    pass
        if skills_path is not None and Path(skills_path).is_file():
            try:
                sd = json.loads(Path(skills_path).read_text(encoding="utf-8", errors="replace"))
                for sk in (sd.get("skills") or []):
                    if not sk.get("replay_verified"):
                        continue
                    body = (
                        f"Verified Procedural Skill ({sk.get('domain', 'MATH')}): {sk.get('title', '')}\n"
                        f"Lesson: {sk.get('verified_lesson', '')}\n"
                        f"Keywords: {', '.join(sk.get('trigger_keywords') or [])}\n"
                        f"Code:\n{str(sk.get('code', ''))[:650]}"
                    )
                    docs.append((f"skills_vault/{sk.get('skill_id', 'skill')}.md", body, "skills"))
            except Exception:
                pass
        if science_dir is not None and Path(science_dir).is_dir():
            for fp in sorted(Path(science_dir).rglob("*"))[:40]:
                if not fp.is_file() or fp.suffix.lower() not in (".md", ".txt", ".py", ".json"):
                    continue
                try:
                    if fp.stat().st_size > 160_000:
                        continue
                    txt = fp.read_text(encoding="utf-8", errors="ignore")
                    if len(txt.strip()) >= 40:
                        docs.append((f"science_vault/{fp.name}", txt, "science_vault"))
                except Exception:
                    pass

        new_chunks: list[dict[str, Any]] = []
        replace_paths = {d[0] for d in docs}
        for rel, body, vdom in docs:
            chs = _chunk_text_lines(body, rel, max_chars=900)[:6]
            for c in chs:
                c["vault_domain"] = vdom
            new_chunks.extend(chs)

        if new_chunks:
            vecs, _ = self.npu.embed_texts([c["text"] for c in new_chunks])
            with self._lock:
                keep_idx = [i for i, c in enumerate(self.chunks) if c.get("path") not in replace_paths]
                if len(keep_idx) != len(self.chunks):
                    self.chunks = [self.chunks[i] for i in keep_idx]
                    self.vectors = self.vectors[keep_idx] if keep_idx else np.zeros((0, BGE_DIM), dtype=np.float32)
                self.chunks.extend(new_chunks)
                self.vectors = np.vstack([self.vectors, vecs]) if self.vectors.shape[0] else vecs
                self._rebuild_bm25_stats()
                self._save_index()

        dom_counts: dict[str, int] = {}
        for c in self.chunks:
            vd = str(c.get("vault_domain") or "repo")
            dom_counts[vd] = dom_counts.get(vd, 0) + 1
        return {
            "ok": True,
            "docs_ingested": len(docs),
            "vault_chunks_added": len(new_chunks),
            "total_chunks": len(self.chunks),
            "vault_domains": dom_counts,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "gpu_vram_mb": 0.0,
        }

    def search(
        self,
        query: str,
        *,
        top_k: int = 4,
        min_rrf: float = 0.015,
        vault_domain: str | None = None,
        use_lattice_adc: bool = True,
    ) -> dict[str, Any]:
        """Hybrid BM25 + 384-d NPU Dense / PhaseLattice ADC Reciprocal Rank Fusion search (0.0 MB VRAM)."""
        t0 = time.perf_counter()
        self.queries_total += 1
        self.last_query = str(query or "")[:160]
        if not self.chunks or self.vectors.shape[0] == 0:
            self.last_hits = []
            return {
                "ok": True,
                "query": self.last_query,
                "hits": [],
                "total_chunks": 0,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "gpu_vram_mb": 0.0,
            }

        q_vec, emb_ms = self.npu.embed_one(query)
        q_toks = _tokenize_bm25(query)
        n_docs = len(self.chunks)

        # 1. Exact inverted-index BM25 + 2. Carrier-removed PhaseLattice ADC (or exact FP32) dense scoring
        dense_mode = "fp32_exact"
        with self._lock:
            n_docs = len(self.chunks)
            bm25_scores = np.zeros(n_docs, dtype=np.float32)
            if q_toks and n_docs > 0:
                k1, b = 1.5, 0.75
                avgdl = max(1.0, self._avgdl)
                for term in set(q_toks):
                    postings = self._postings.get(term)
                    if not postings:
                        continue
                    df = len(postings)
                    idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
                    for idx, tf in postings:
                        dl = self._doc_lens[idx]
                        bm25_scores[idx] += idf * ((tf * (k1 + 1.0)) / (tf + k1 * (1.0 - b + b * dl / avgdl)))
            if use_lattice_adc and self.lattice_index.n_vectors == n_docs and n_docs >= 4:
                dense_scores = self.lattice_index.score_adc(q_vec)
                dense_mode = f"phase_lattice_adc_{self.lattice_index.spec.name}"
            else:
                dense_scores = (self.vectors @ q_vec).astype(np.float32)
            chunks_snap = list(self.chunks)

        # 3. Reciprocal Rank Fusion (RRF, k=40)
        bm25_order = np.argsort(-bm25_scores)
        dense_order = np.argsort(-dense_scores)
        bm25_rank = np.empty(n_docs, dtype=np.int32)
        dense_rank = np.empty(n_docs, dtype=np.int32)
        bm25_rank[bm25_order] = np.arange(1, n_docs + 1)
        dense_rank[dense_order] = np.arange(1, n_docs + 1)

        rrf = (1.0 / (40.0 + bm25_rank)) + (1.25 / (40.0 + dense_rank))
        top_idx = np.argsort(-rrf)
        want_dom = str(vault_domain or "").strip().lower()
        k_req = max(1, int(top_k))
        pool_cap = min(n_docs, max(16, k_req * 6))

        cand_indices: list[int] = []
        cand_scores: list[float] = []
        for idx in top_idx:
            if len(cand_indices) >= pool_cap:
                break
            score = float(rrf[idx])
            d_cos = float(dense_scores[idx])
            b_sc = float(bm25_scores[idx])
            if score < min_rrf and d_cos < 0.45 and b_sc <= 0.0:
                continue
            ch = chunks_snap[int(idx)]
            ch_dom = str(ch.get("vault_domain") or "repo").lower()
            if want_dom and ch_dom != want_dom:
                continue
            cand_indices.append(int(idx))
            cand_scores.append(score)

        # v88.0 Submodular Facility-Location Max-Coverage Selection ((1 - 1/e) unique evidence guarantee!)
        if len(cand_indices) > k_req and self.vectors.shape[0] >= max(cand_indices) + 1:
            from symbioteos.core.organ109_gauge_holonomy import submodular_facility_location_select

            with self._lock:
                cand_vecs = self.vectors[cand_indices].copy()
            local_sel = submodular_facility_location_select(cand_vecs, cand_scores, k_req, diversity_weight=0.40)
            chosen_indices = [cand_indices[i] for i in local_sel]
            sel_mode = "submodular_max_coverage"
        else:
            chosen_indices = cand_indices[:k_req]
            sel_mode = "rrf_top_k"

        hits: list[dict[str, Any]] = []
        for idx in chosen_indices:
            ch = chunks_snap[int(idx)]
            ch_dom = str(ch.get("vault_domain") or "repo").lower()
            hits.append({
                "path": ch["path"],
                "vault_domain": ch_dom,
                "line_start": ch["line_start"],
                "line_end": ch["line_end"],
                "sha12": ch["sha12"],
                "dense_cos": round(float(dense_scores[idx]), 4),
                "bm25": round(float(bm25_scores[idx]), 3),
                "rrf_score": round(float(rrf[idx]), 5),
                "snippet": ch["text"][:420],
            })

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_search_ms = ms
        self.hits_returned_total += len(hits)
        self.last_hits = hits
        return {
            "ok": True,
            "query": self.last_query,
            "hits": hits,
            "selection_mode": sel_mode,
            "dense_mode": dense_mode,
            "total_chunks": n_docs,
            "embed_ms": emb_ms,
            "elapsed_ms": ms,
            "bge_provider": self.npu.bge_provider,
            "gpu_vram_mb": 0.0,
        }

    @staticmethod
    def format_prompt_block(hits: list[dict[str, Any]]) -> str:
        if not hits:
            return ""
        lines = [
            f"- [{h['path']}#L{h['line_start']}-L{h['line_end']} cos={h['dense_cos']} sha={h['sha12']}]: "
            f"{re.sub(r'\\s+', ' ', h['snippet'])[:280]}"
            for h in hits[:3]
        ]
        return "[ORGAN 65 XDNA2 NPU HYBRID RAG (Provenance-Locked Local Workspace Recall)]:\n" + "\n".join(lines)

    def snapshot(self) -> dict[str, Any]:
        unique_files = len({c.get("path", "") for c in self.chunks})
        if self.lattice_index.n_vectors != len(self.chunks) and self.vectors.shape[0] == len(self.chunks) and len(self.chunks) > 0:
            with self._lock:
                self._rebuild_lattice_index()
        return {
            "organ": "Organ65_HybridRAG",
            "total_chunks": len(self.chunks),
            "unique_files": unique_files,
            "queries_total": self.queries_total,
            "hits_returned_total": self.hits_returned_total,
            "last_search_ms": self.last_search_ms,
            "last_index_ms": self.last_index_ms,
            "bge_provider": self.npu.bge_provider,
            "bge_backend": self.npu.bge_backend,
            "lattice_memory": self.lattice_index.stats(),
            "gpu_vram_mb": 0.0,
            "slot1_geometry_locked": True,
        }


def _slaney_mel_filterbank(sr: int = 16000, n_fft: int = 400, n_mels: int = 80) -> np.ndarray:
    """Exact Slaney-normalized Whisper Mel filterbank in pure NumPy."""
    def _hz_to_mel(f: np.ndarray) -> np.ndarray:
        f_sp = 200.0 / 3.0
        min_log_hz = 1000.0
        min_log_mel = min_log_hz / f_sp
        logstep = math.log(6.4) / 27.0
        return np.where(f >= min_log_hz, min_log_mel + np.log(np.maximum(f, 1e-10) / min_log_hz) / logstep, f / f_sp)

    def _mel_to_hz(m: np.ndarray) -> np.ndarray:
        f_sp = 200.0 / 3.0
        min_log_hz = 1000.0
        min_log_mel = min_log_hz / f_sp
        logstep = math.log(6.4) / 27.0
        return np.where(m >= min_log_mel, min_log_hz * np.exp(logstep * (m - min_log_mel)), f_sp * m)

    n_freqs = n_fft // 2 + 1
    fft_freqs = np.linspace(0.0, sr / 2.0, n_freqs, dtype=np.float64)
    mel_min = float(_hz_to_mel(np.array([0.0]))[0])
    mel_max = float(_hz_to_mel(np.array([sr / 2.0]))[0])
    m_pts = np.linspace(mel_min, mel_max, n_mels + 2, dtype=np.float64)
    f_pts = _mel_to_hz(m_pts)
    f_diff = np.diff(f_pts)
    ramps = f_pts[:, None] - fft_freqs[None, :]
    weights = np.zeros((n_mels, n_freqs), dtype=np.float64)
    for i in range(n_mels):
        lower = -ramps[i] / max(1e-12, f_diff[i])
        upper = ramps[i + 2] / max(1e-12, f_diff[i + 1])
        weights[i] = np.maximum(0.0, np.minimum(lower, upper))
    enorm = 2.0 / (f_pts[2 : n_mels + 2] - f_pts[:n_mels])
    weights *= enorm[:, None]
    return weights.astype(np.float32)


def compute_whisper_log_mel(audio_16k: np.ndarray, *, n_mels: int = 80) -> np.ndarray:
    """Compute exact Whisper [1, 80, 3000] log-Mel spectrogram from 16 kHz mono float32 PCM."""
    n_fft = 400
    hop = 160
    target_samples = 16000 * 30
    wav = np.asarray(audio_16k, dtype=np.float32).ravel()
    if wav.size > target_samples:
        wav = wav[:target_samples]
    elif wav.size < target_samples:
        wav = np.pad(wav, (0, target_samples - wav.size))

    # Reflect-pad like torch.stft(center=True)
    pad = n_fft // 2
    padded = np.pad(wav, (pad, pad), mode="reflect")
    n_frames = 1 + (padded.size - n_fft) // hop
    strides = (padded.strides[0] * hop, padded.strides[0])
    frames = np.lib.stride_tricks.as_strided(padded, shape=(n_frames, n_fft), strides=strides)
    window = np.hanning(n_fft + 1)[:-1].astype(np.float32)
    spec = np.fft.rfft(frames * window[None, :], axis=1)
    magnitudes = (spec.real ** 2 + spec.imag ** 2).astype(np.float32).T[:, :-1]  # [201, 3000]
    fb = _slaney_mel_filterbank(16000, n_fft, n_mels)
    mel = fb @ magnitudes
    log_spec = np.log10(np.maximum(mel, 1e-10))
    log_spec = np.maximum(log_spec, log_spec.max() - 8.0)
    log_spec = (log_spec + 4.0) / 4.0
    if log_spec.shape[1] < 3000:
        log_spec = np.pad(log_spec, ((0, 0), (0, 3000 - log_spec.shape[1])))
    return log_spec[:, :3000][None, :, :].astype(np.float32)


def decode_audio_payload_to_16k(
    *,
    wav_b64: str = "",
    pcm16_b64: str = "",
    sample_rate: int = 16000,
) -> tuple[np.ndarray, list[float]]:
    """Decode base64 WAV or raw PCM16 mono audio into 16 kHz float32 [-1, 1] + 24 RMS bins."""
    sr = int(sample_rate or 16000)
    if wav_b64:
        raw = base64.b64decode(wav_b64)
        with wave.open(io.BytesIO(raw), "rb") as wf:
            sr = wf.getframerate()
            n_ch = wf.getnchannels()
            sw = wf.getsampwidth()
            frames = wf.readframes(wf.getnframes())
        if sw == 2:
            arr = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
        elif sw == 4:
            arr = np.frombuffer(frames, dtype=np.int32).astype(np.float32) / 2147483648.0
        else:
            arr = (np.frombuffer(frames, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
        if n_ch > 1:
            arr = arr.reshape(-1, n_ch).mean(axis=1)
    elif pcm16_b64:
        raw = base64.b64decode(pcm16_b64)
        arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    else:
        return np.zeros(0, dtype=np.float32), [0.0] * 24

    if sr != 16000 and arr.size > 4:
        new_len = max(1, int(round(arr.size * 16000.0 / float(sr))))
        x_old = np.linspace(0.0, 1.0, arr.size, dtype=np.float32)
        x_new = np.linspace(0.0, 1.0, new_len, dtype=np.float32)
        arr = np.interp(x_new, x_old, arr).astype(np.float32)

    # 24 normalized RMS waveform bins for the 3D Ultraviolet NPU Halo
    bins: list[float] = []
    if arr.size >= 24:
        step = max(1, arr.size // 24)
        for i in range(24):
            seg = arr[i * step : min(arr.size, (i + 1) * step)]
            rms = float(np.sqrt(np.mean(seg * seg))) if seg.size else 0.0
            bins.append(round(min(1.0, rms * 3.5), 3))
    else:
        bins = [0.0] * 24
    return arr, bins


class LocalWhisperOnnxEngine:
    """
    Zero-GPU local Whisper-tiny.en INT8 ONNX speech-to-text engine (`0.0 MB` GPU VRAM).
    Uses pure-NumPy log-Mel + ONNX Runtime INT8 encoder/decoder with KV cache.
    """

    def __init__(self, *, offline_safe: bool = False) -> None:
        self.offline_safe = bool(offline_safe)
        self._lock = threading.Lock()
        self._enc_sess: Any = None
        self._dec_sess: Any = None
        self._tokenizer: Any = None
        self._sot_id: int = 50257
        self._notimestamps_id: int = 50362
        self._eot_id: int = 50256
        self._dec_in_names: list[str] = []
        self._dec_out_names: list[str] = []
        self.ready: bool = False
        self.provider: str = "UNLOADED"
        self.load_ms: float = 0.0
        self.transcriptions_total: int = 0
        self.last_elapsed_ms: float = 0.0
        self.last_error: str = ""

    def ensure_loaded(self) -> bool:
        if self.ready and self._enc_sess is not None:
            return True
        if self.offline_safe:
            return False
        with self._lock:
            if self.ready and self._enc_sess is not None:
                return True
            t0 = time.perf_counter()
            try:
                import onnxruntime as ort
                from huggingface_hub import hf_hub_download
                from tokenizers import Tokenizer

                try:
                    enc_p = hf_hub_download(WHISPER_REPO_ID, WHISPER_ENCODER_FILE, local_files_only=True)
                    dec_p = hf_hub_download(WHISPER_REPO_ID, WHISPER_DECODER_FILE, local_files_only=True)
                    tok_p = hf_hub_download(WHISPER_REPO_ID, WHISPER_TOK_FILE, local_files_only=True)
                except Exception:
                    enc_p = hf_hub_download(WHISPER_REPO_ID, WHISPER_ENCODER_FILE)
                    dec_p = hf_hub_download(WHISPER_REPO_ID, WHISPER_DECODER_FILE)
                    tok_p = hf_hub_download(WHISPER_REPO_ID, WHISPER_TOK_FILE)

                so = ort.SessionOptions()
                so.log_severity_level = 3
                so.intra_op_num_threads = 4
                try:
                    so.add_session_config_entry("session.intra_op.allow_spinning", "0")
                except Exception:
                    pass
                self._enc_sess = ort.InferenceSession(enc_p, sess_options=so, providers=["CPUExecutionProvider"])
                self._dec_sess = ort.InferenceSession(dec_p, sess_options=so, providers=["CPUExecutionProvider"])
                self._tokenizer = Tokenizer.from_file(tok_p)
                self._dec_in_names = [i.name for i in self._dec_sess.get_inputs()]
                self._dec_out_names = [o.name for o in self._dec_sess.get_outputs()]

                sot = self._tokenizer.token_to_id("<|startoftranscript|>")
                nts = self._tokenizer.token_to_id("<|notimestamps|>")
                eot = self._tokenizer.token_to_id("<|endoftext|>")
                if sot is not None:
                    self._sot_id = int(sot)
                if nts is not None:
                    self._notimestamps_id = int(nts)
                if eot is not None:
                    self._eot_id = int(eot)

                self.provider = "CPUExecutionProvider_INT8_ONNX"
                self.load_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                self.ready = True
                return True
            except Exception as e:
                self.last_error = f"Whisper ONNX load failed: {e}"
                return False

    def transcribe_pcm16k(self, audio_16k: np.ndarray, *, max_new_tokens: int = 64) -> dict[str, Any]:
        """Transcribe 16 kHz mono float32 audio locally with 0.0 MB GPU VRAM."""
        t0 = time.perf_counter()
        dur_s = round(float(audio_16k.size) / 16000.0, 2)
        if audio_16k.size < 400:
            return {"ok": True, "text": "", "duration_s": dur_s, "elapsed_ms": 0.0, "provider": self.provider, "gpu_vram_mb": 0.0}
        rms = float(np.sqrt(np.mean(audio_16k * audio_16k)))
        if rms < 1e-4:
            return {"ok": True, "text": "", "duration_s": dur_s, "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2), "provider": self.provider, "gpu_vram_mb": 0.0, "silence": True}

        if not self.ensure_loaded():
            return {"ok": False, "error": self.last_error or "Whisper ONNX model not loaded", "text": "", "duration_s": dur_s, "gpu_vram_mb": 0.0}

        mel = compute_whisper_log_mel(audio_16k)
        enc_hidden = self._enc_sess.run(None, {"input_features": mel})[0]

        # KV-cached greedy autoregressive decoding on merged decoder
        prompt_ids = [self._sot_id, self._notimestamps_id]
        generated: list[int] = []
        past: dict[str, np.ndarray] = {}
        n_layers = sum(1 for n in self._dec_in_names if n.endswith(".decoder.key"))
        for l_idx in range(n_layers):
            past[f"past_key_values.{l_idx}.decoder.key"] = np.zeros((1, 6, 0, 64), dtype=np.float32)
            past[f"past_key_values.{l_idx}.decoder.value"] = np.zeros((1, 6, 0, 64), dtype=np.float32)
            past[f"past_key_values.{l_idx}.encoder.key"] = np.zeros((1, 6, 0, 64), dtype=np.float32)
            past[f"past_key_values.{l_idx}.encoder.value"] = np.zeros((1, 6, 0, 64), dtype=np.float32)

        cur_ids = np.array([prompt_ids], dtype=np.int64)
        use_cache = False
        for _step in range(max(1, int(max_new_tokens))):
            feeds: dict[str, Any] = {"input_ids": cur_ids}
            if "encoder_hidden_states" in self._dec_in_names:
                feeds["encoder_hidden_states"] = enc_hidden
            if "use_cache_branch" in self._dec_in_names:
                feeds["use_cache_branch"] = np.array([use_cache], dtype=bool)
            for k, v in past.items():
                if k in self._dec_in_names:
                    feeds[k] = v

            outs = self._dec_sess.run(None, feeds)
            logits = outs[0][0, -1, :]
            next_id = int(np.argmax(logits))
            if next_id == self._eot_id:
                break
            generated.append(next_id)

            # Update KV cache (on first step update both decoder & encoder; on cached steps preserve encoder KV!)
            for o_idx, o_name in enumerate(self._dec_out_names[1:], start=1):
                pk_name = o_name.replace("present.", "past_key_values.", 1)
                if pk_name in past:
                    if (not use_cache) or (".decoder." in pk_name):
                        past[pk_name] = outs[o_idx]
            cur_ids = np.array([[next_id]], dtype=np.int64)
            use_cache = True

        text = self._tokenizer.decode(generated, skip_special_tokens=True).strip()
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.transcriptions_total += 1
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "text": text,
            "tokens": len(generated),
            "duration_s": dur_s,
            "elapsed_ms": ms,
            "rtf": round((ms / 1000.0) / max(0.05, dur_s), 3),
            "provider": self.provider,
            "gpu_vram_mb": 0.0,
        }

    def snapshot(self) -> dict[str, Any]:
        return {
            "organ": "Organ65_WhisperSTT",
            "model": WHISPER_REPO_ID,
            "ready": self.ready,
            "provider": self.provider,
            "load_ms": self.load_ms,
            "transcriptions_total": self.transcriptions_total,
            "last_elapsed_ms": self.last_elapsed_ms,
            "gpu_vram_mb": 0.0,
            "last_error": self.last_error[:140] if self.last_error else "",
        }
