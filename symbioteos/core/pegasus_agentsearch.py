"""
SymbioteOS v68.0 Core Module: Clean-Room PEGASUS AgentSearch, Hybrid TF-IDF/LSA Ranker & Evidence Verifier
===========================================================================================================
100% pure-CPU (0.0 MB GPU VRAM), pure Python stdlib (sqlite3 FTS5 trigram + hashlib + difflib),
standalone inside `symbioteos` (zero cross-repo imports). Strictly zero AI dashes.

Provides three formally grounded retrieval and verification primitives:
  1. `rank_hybrid(rows, query, mode="hybrid")`:
       Bounded local TF-IDF + Gram-matrix orthogonal deflated LSA (`RANK=6`, `ITERATIONS=16`)
       with a connected-component reachability barrier (`gram[i][j] > 1e-12`) so latent semantic
       similarity can never jump across disconnected term components (`0.6*lexical + 0.4*latent`).
  2. `PegasusAgentSearchEngine`:
       SQLite WAL + FTS5 trigram incremental workspace index (`names_fts`, `contents_fts`) with:
         - mtime_ns / ctime_ns / size incremental delta sync (fast refresh without re-reading unchanged files)
         - Deterministic top-k min-heap ranking + pruned `SequenceMatcher >= 0.65` fuzzy filename fallback
         - Live-byte TOCTOU-safe re-read and SHA-256 receipt verification (`verify_evidence`)
         - Strict `PegasusPathJail` symlink, NTFS junction/reparse, hardlink, and private-file exclusion
         - Content-free operational latency/receipt metrics
  3. `evaluate_char_coverage(required_paths, char_reads)`:
       Exact decoded-character interval coverage checker (`covered_characters`, `missing_ranges`,
       and SHA-256 staleness detection across paginated reads).
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from difflib import SequenceMatcher
from functools import lru_cache
import hashlib
import heapq
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import stat
import threading
import time
from typing import Any

from symbioteos.core.pegasus_agent_tools import (
    PegasusPathJail,
    is_private_name,
    is_reparse_or_link,
)

SCHEMA_VERSION = "1"
MAX_FILE_BYTES_DEFAULT = 1_048_576
MAX_MATCH_TEXT_CHARS = 32_000
BINARY_CACHE_SKIP_EXTS = frozenset({
    ".npz", ".npy", ".gguf", ".safetensors", ".pt", ".pth", ".bin", ".onnx",
    ".pkl", ".pickle", ".tar", ".gz", ".zip", ".7z", ".mp4", ".webm", ".wav",
    ".mp3", ".flac", ".png", ".jpg", ".jpeg", ".webp", ".exe", ".dll", ".pyd",
})

# Bounded local TF-IDF + Gram-Matrix Deflated LSA constants
HYBRID_MAX_DOCUMENTS = 64
HYBRID_MAX_TERMS = 512
HYBRID_RANK = 6
HYBRID_ITERATIONS = 16
HYBRID_STOP = frozenset(
    "the a an and or to of in for on with this that is are be it use read check file task please".split()
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _fold_path(path: str | Path) -> str:
    return os.path.normcase(os.path.normpath(str(path)))


def _file_identity(st: os.stat_result) -> tuple[int, int, int, int, int]:
    # On Windows, stat() reports creation time in st_ctime_ns while fstat() reports change time;
    # st_birthtime_ns is comparable across both path stat and open-descriptor fstat APIs.
    stamp = int(getattr(st, "st_birthtime_ns", st.st_ctime_ns)) if os.name == "nt" else int(st.st_ctime_ns)
    return (
        int(getattr(st, "st_dev", 0)),
        int(getattr(st, "st_ino", 0)),
        int(st.st_size),
        int(st.st_mtime_ns),
        stamp,
    )


def _phrase_fts(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _decode_bytes(raw: bytes) -> tuple[str | None, str]:
    try:
        if raw.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")):
            text = raw.decode("utf-32")
        elif raw.startswith((b"\xff\xfe", b"\xfe\xff")):
            text = raw.decode("utf-16")
        else:
            if b"\x00" in raw:
                return None, "binary"
            text = raw.decode("utf-8-sig")
        if "\x00" in text:
            return None, "binary"
        return text, "indexed"
    except UnicodeDecodeError:
        return None, "unsupported_encoding"


def _source_offset(line: str, folded_offset: int, case_sensitive: bool) -> int:
    if case_sensitive or len(line.casefold()) == len(line):
        return folded_offset
    pos = 0
    for idx, ch in enumerate(line):
        width = len(ch.casefold())
        if pos + width > folded_offset:
            return idx
        pos += width
    return len(line)


# ---------------------------------------------------------------------------
# 1. Bounded Local TF-IDF + Graph-Reachable Deflated LSA Hybrid Ranker
# ---------------------------------------------------------------------------

def hybrid_terms(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9_]{3,}", str(text or "").casefold())) - HYBRID_STOP


def rank_hybrid(
    rows: list[dict[str, Any]],
    query: str,
    *,
    mode: str = "hybrid",
    text_key: str = "text",
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """
    Bounded local TF-IDF + Gram-Matrix Deflated LSA hybrid reranker (0.0 MB GPU VRAM).
    Never expands the supplied corpus; connected-component reachability barrier guarantees
    zero latent similarity jumps across disconnected document graphs.
    """
    if mode not in ("lexical", "hybrid"):
        raise ValueError("mode must be 'lexical' or 'hybrid'.")
    q_terms = hybrid_terms(query)
    docs = [hybrid_terms(str(row.get(text_key, ""))) for row in rows]
    lexical = [len(q_terms & doc) / max(1, len(q_terms)) for doc in docs]
    metadata: dict[str, Any] = {
        "mode": mode,
        "semantic_available": False,
        "semantic_unavailable": None,
        "algorithm": "literal-token-overlap",
        "corpus_count": len(rows),
        "documents_used": 0,
        "vocabulary_size": 0,
        "latent_rank": 0,
        "limits": {
            "documents": HYBRID_MAX_DOCUMENTS,
            "terms": HYBRID_MAX_TERMS,
            "rank": HYBRID_RANK,
            "iterations": HYBRID_ITERATIONS,
        },
        "meaning": "Retrieval relevance only; not confidence, ground truth, or permission.",
    }
    scores = list(lexical)
    semantic = [0.0] * len(rows)

    if mode == "hybrid" and rows:
        selected = sorted(range(len(rows)), key=lambda i: (-lexical[i], i))[:HYBRID_MAX_DOCUMENTS]
        counts: dict[str, int] = {}
        for i in selected:
            for w in docs[i]:
                counts[w] = counts.get(w, 0) + 1
        vocab = sorted(counts, key=lambda w: (w not in q_terms, -counts[w], w))[:HYBRID_MAX_TERMS]
        weights = {w: math.log((1 + len(selected)) / (1 + counts[w])) + 1.0 for w in vocab}
        vectors = [{w: weights[w] for w in docs[i] if w in weights} for i in selected]
        for vec in vectors:
            norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
            for w in vec:
                vec[w] /= norm
        q_vec = {w: weights[w] for w in q_terms if w in weights}
        q_norm_raw = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0
        q_vec = {w: v / q_norm_raw for w, v in q_vec.items()}
        metadata["documents_used"] = len(selected)
        metadata["vocabulary_size"] = len(vocab)

        if len(selected) < 3 or not q_vec:
            metadata["semantic_unavailable"] = "insufficient_corpus_or_unknown_query_terms"
        else:
            n = len(selected)
            gram = [
                [sum(val * vectors[j].get(w, 0.0) for w, val in vectors[i].items()) for j in range(n)]
                for i in range(n)
            ]
            kernel = [sum(val * q_vec.get(w, 0.0) for w, val in vec.items()) for vec in vectors]
            # Connected-component reachability barrier: zero latent hops to disconnected docs
            reachable = {i for i, val in enumerate(kernel) if val > 0.0}
            while True:
                expanded = reachable | {j for i in reachable for j in range(n) if gram[i][j] > 1e-12}
                if expanded == reachable:
                    break
                reachable = expanded

            components: list[tuple[list[float], float]] = []
            for comp in range(min(HYBRID_RANK, max(1, n - 1))):
                vec_c = [math.sin((i + 1) * (comp + 1) + 0.5) for i in range(n)]
                norm_c = 0.0
                for _ in range(HYBRID_ITERATIONS):
                    val_c = [sum(gram[i][j] * vec_c[j] for j in range(n)) for i in range(n)]
                    for prior, _ev in components:
                        proj = sum(a * b for a, b in zip(val_c, prior))
                        val_c = [a - proj * b for a, b in zip(val_c, prior)]
                    norm_c = math.sqrt(sum(x * x for x in val_c))
                    if norm_c < 1e-10:
                        break
                    vec_c = [x / norm_c for x in val_c]
                eigen = sum(vec_c[i] * sum(gram[i][j] * vec_c[j] for j in range(n)) for i in range(n))
                if norm_c < 1e-10 or eigen < 1e-8:
                    continue
                components.append((vec_c, eigen))

            q_lat = [sum(a * b for a, b in zip(kernel, vec_c)) / math.sqrt(ev) for vec_c, ev in components]
            q_lat_norm = math.sqrt(sum(x * x for x in q_lat))
            for local_i, orig_i in enumerate(selected):
                d_lat = [vec_c[local_i] * math.sqrt(ev) for vec_c, ev in components]
                d_norm = math.sqrt(sum(x * x for x in d_lat))
                sim = (
                    sum(a * b for a, b in zip(q_lat, d_lat)) / (q_lat_norm * d_norm)
                    if (q_lat_norm > 0.0 and d_norm > 0.0 and local_i in reachable)
                    else 0.0
                )
                semantic[orig_i] = max(0.0, min(1.0, sim))
                scores[orig_i] = 0.6 * lexical[orig_i] + 0.4 * semantic[orig_i]
            metadata["semantic_available"] = bool(components and q_lat_norm > 0.0)
            metadata["latent_rank"] = len(components)
            metadata["algorithm"] = "literal-token-overlap + local-tfidf-lsa"
            if not metadata["semantic_available"]:
                metadata["semantic_unavailable"] = "degenerate_projection"

    ranked: list[tuple[float, dict[str, Any]]] = []
    for i, row in enumerate(rows):
        if q_terms and lexical[i] <= 0.0 and semantic[i] < 0.15:
            continue
        ranked.append((
            scores[i],
            {
                **row,
                "relevance": round(scores[i], 6),
                "lexical_relevance": round(lexical[i], 6),
                "latent_relevance": round(semantic[i], 6),
            },
        ))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return [row for _, row in ranked], metadata


# ---------------------------------------------------------------------------
# 2. Exact Decoded-Character Interval Coverage Verifier
# ---------------------------------------------------------------------------

def evaluate_char_coverage(
    required_paths: list[str],
    char_reads: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Compute exact covered vs missing character intervals and SHA-256 consistency
    for a list of required workspace file paths.
    """
    obligations: list[dict[str, Any]] = []
    for path in dict.fromkeys(required_paths):
        pages = [r for r in char_reads if r.get("path") == path]
        if not pages:
            obligations.append({"path": path, "state": "unread", "missing_ranges": None})
            continue
        key = (str(pages[0].get("sha256", "")), int(pages[0].get("total_chars", 0)))
        if any((str(r.get("sha256", "")), int(r.get("total_chars", 0))) != key for r in pages):
            obligations.append({"path": path, "state": "changed", "missing_ranges": None})
            continue
        end = 0
        covered = 0
        missing: list[list[int]] = []
        for pg in sorted(pages, key=lambda r: int(r.get("offset", 0))):
            off = max(0, int(pg.get("offset", 0)))
            pg_end = max(off, int(pg.get("end", off)))
            if off > end:
                missing.append([end, off])
            covered += max(0, pg_end - max(end, off))
            end = max(end, pg_end)
        if end < key[1]:
            missing.append([end, key[1]])
        state = "complete" if not missing else "partial"
        obligations.append({
            "path": path,
            "sha256": key[0][:16],
            "state": state,
            "covered_characters": covered,
            "total_characters": key[1],
            "missing_ranges": missing,
        })
    return {
        "required_sources_known": bool(required_paths),
        "obligations": obligations,
        "complete": bool(required_paths) and all(o["state"] == "complete" for o in obligations),
        "unit": "decoded_source_characters",
    }


# ---------------------------------------------------------------------------
# 3. Deterministic Top-k Min-Heap & Pruned Fuzzy Scorer
# ---------------------------------------------------------------------------

class _RankedHit:
    __slots__ = ("score", "path", "hit")

    def __init__(self, score: float, path: str, hit: dict[str, Any]) -> None:
        self.score = score
        self.path = path
        self.hit = hit

    def __lt__(self, other: "_RankedHit") -> bool:
        if self.score != other.score:
            return self.score < other.score
        return self.path > other.path


def _make_fuzzy_scorer():
    @lru_cache(maxsize=8192)
    def ratio(term: str, piece: str) -> float:
        total = len(term) + len(piece)
        if not total or (2 * min(len(term), len(piece)) / total) < 0.65:
            return 0.0
        matcher = SequenceMatcher(None, term, piece, autojunk=False)
        if matcher.quick_ratio() < 0.65:
            return 0.0
        return matcher.ratio()

    @lru_cache(maxsize=4096)
    def pieces(name: str) -> tuple[str, ...]:
        stem = Path(name).stem
        return tuple(dict.fromkeys((name, stem, *stem.replace("-", "_").split("_"))))

    return ratio, pieces


def _enable_wal(conn: sqlite3.Connection) -> None:
    deadline = time.perf_counter() + 5.0
    delay = 0.01
    while True:
        try:
            mode = conn.execute("PRAGMA journal_mode=WAL").fetchone()[0]
            if str(mode).lower() != "wal":
                raise ValueError("SQLite did not enable WAL mode for AgentSearch index.")
            return
        except sqlite3.OperationalError as exc:
            code = getattr(exc, "sqlite_errorcode", 0) & 0xFF
            if code not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED) or time.perf_counter() >= deadline:
                raise
            time.sleep(delay)
            delay = min(delay * 2.0, 0.1)


# ---------------------------------------------------------------------------
# 4. SQLite WAL + FTS5 Trigram Incremental AgentSearch Engine (0.0 MB VRAM)
# ---------------------------------------------------------------------------

class PegasusAgentSearchEngine:
    """
    Hardened SQLite WAL + FTS5 trigram workspace search & live-byte SHA-256
    evidence engine jailed strictly inside `workspace_root` (0.0 MB GPU VRAM).
    """

    def __init__(
        self,
        workspace_root: Path,
        db_path: Path,
        *,
        max_file_bytes: int = MAX_FILE_BYTES_DEFAULT,
    ) -> None:
        self.jail = PegasusPathJail(workspace_root)
        self.root = self.jail.root
        self.db_path = Path(db_path).expanduser().resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.max_file_bytes = max(4096, min(8_388_608, int(max_file_bytes)))
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self.db_path), timeout=5.0, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._char_reads: list[dict[str, Any]] = []
        self._metrics: dict[str, Any] = {
            "calls": 0,
            "index_runs": 0,
            "file_searches": 0,
            "content_searches": 0,
            "reads": 0,
            "evidence_verifications": 0,
            "evidence_matches": 0,
            "evidence_mismatches": 0,
            "jail_blocks": 0,
            "total_elapsed_ms": 0.0,
        }
        self._init_db()

    def _init_db(self) -> None:
        with self._lock:
            self._conn.execute("PRAGMA busy_timeout=5000")
            self._conn.execute("PRAGMA synchronous=FULL")
            tables = {r[0] for r in self._conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not tables:
                _enable_wal(self._conn)
                self._conn.execute("BEGIN IMMEDIATE")
                self._conn.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
                self._conn.execute(
                    """CREATE TABLE IF NOT EXISTS files (
                        id INTEGER PRIMARY KEY,
                        rel_path TEXT NOT NULL UNIQUE,
                        path_key TEXT NOT NULL,
                        name TEXT NOT NULL,
                        name_fold TEXT NOT NULL,
                        size INTEGER NOT NULL,
                        mtime_ns INTEGER NOT NULL,
                        ctime_ns INTEGER NOT NULL,
                        content_status TEXT NOT NULL,
                        content_hash TEXT
                    )"""
                )
                self._conn.execute("CREATE INDEX IF NOT EXISTS idx_files_path_key ON files(path_key)")
                self._conn.execute(
                    "CREATE VIRTUAL TABLE IF NOT EXISTS names_fts USING fts5(name, rel_path, tokenize='trigram case_sensitive 1')"
                )
                self._conn.execute(
                    "CREATE VIRTUAL TABLE IF NOT EXISTS contents_fts USING fts5(body, tokenize='trigram case_sensitive 1')"
                )
                self._set_meta("schema_version", SCHEMA_VERSION)
                self._set_meta("root", str(self.root))
                self._conn.commit()
            else:
                _enable_wal(self._conn)
                if self._meta("root") != str(self.root):
                    self._conn.execute("BEGIN IMMEDIATE")
                    self._conn.execute("DELETE FROM names_fts")
                    self._conn.execute("DELETE FROM contents_fts")
                    self._conn.execute("DELETE FROM files")
                    self._set_meta("root", str(self.root))
                    self._set_meta("last_index", "")
                    self._conn.commit()

    def close(self) -> None:
        with self._lock:
            try:
                self._conn.close()
            except Exception:
                pass

    def _meta(self, key: str) -> str | None:
        row = self._conn.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return None if row is None else str(row[0])

    def _set_meta(self, key: str, value: str) -> None:
        self._conn.execute(
            "INSERT INTO meta(key,value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value),
        )

    def _is_internal_db(self, path: Path) -> bool:
        try:
            sp = str(path.resolve())
        except OSError:
            sp = str(path)
        db_s = str(self.db_path)
        return sp in {db_s, db_s + "-wal", db_s + "-shm", db_s + "-journal"}

    def _safe_rel(self, rel_path: str, *, allow_dir: bool = False) -> tuple[str, Path]:
        try:
            resolved = self.jail.resolve(rel_path, must_exist=True, allow_dir=allow_dir, allow_root=allow_dir)
            if self._is_internal_db(resolved):
                raise PermissionError("Index database files are internal and excluded.")
            rel_posix = "" if resolved == self.root else self.jail.rel_posix(resolved)
            return rel_posix, resolved
        except PermissionError:
            self._metrics["jail_blocks"] += 1
            raise

    def _load_live_text(self, rel_path: str) -> tuple[str | None, str, str | None, bool, int]:
        """TOCTOU-safe bounded live-byte read verifying stat identity before & after open."""
        _, target = self._safe_rel(rel_path, allow_dir=False)
        before_path = target.stat()
        if not stat.S_ISREG(before_path.st_mode):
            return None, "not_regular", None, False, 0
        if before_path.st_size > self.max_file_bytes:
            return None, "too_large", None, False, int(before_path.st_size)

        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        flags |= getattr(os, "O_CLOEXEC", 0)
        fd = os.open(target, flags)
        with os.fdopen(fd, "rb") as stream:
            opened = os.fstat(stream.fileno())
            if (opened.st_dev, opened.st_ino) != (before_path.st_dev, before_path.st_ino):
                return None, "changed_during_read", None, True, int(opened.st_size)
            if opened.st_size > self.max_file_bytes:
                return None, "too_large", None, False, int(opened.st_size)
            raw = stream.read(self.max_file_bytes + 1)
            closed = os.fstat(stream.fileno())

        if len(raw) > self.max_file_bytes:
            return None, "too_large", None, False, len(raw)
        text, status = _decode_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        changed = (opened.st_size, opened.st_mtime_ns, opened.st_ctime_ns) != (
            closed.st_size,
            closed.st_mtime_ns,
            closed.st_ctime_ns,
        )
        try:
            after_path = target.stat()
            if is_reparse_or_link(target) or _file_identity(closed) != _file_identity(after_path):
                changed = True
        except OSError:
            changed = True
        return text, status, digest, changed, len(raw)

    def index(self, *, force: bool = False) -> dict[str, Any]:
        """Incremental mtime/ctime/size delta sync of workspace into SQLite WAL + FTS5 trigram."""
        t0 = time.perf_counter()
        seen_count = updated = unchanged = removed = 0
        skipped: Counter[str] = Counter()
        errors: list[dict[str, str]] = []
        error_count = 0

        def _rec_err(p: Path, exc: Exception) -> None:
            nonlocal error_count
            error_count += 1
            if len(errors) < 20:
                errors.append({"path": str(p.name), "error": str(exc)[:160]})

        with self._lock:
            self._metrics["calls"] += 1
            self._metrics["index_runs"] += 1
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                self._conn.execute("CREATE TEMP TABLE IF NOT EXISTS scan_seen (rel_path TEXT PRIMARY KEY)")
                self._conn.execute("DELETE FROM scan_seen")
                stack = [self.root]
                while stack:
                    cur_dir = stack.pop()
                    if is_reparse_or_link(cur_dir):
                        skipped["links_or_reparse"] += 1
                        continue
                    try:
                        with os.scandir(cur_dir) as entries:
                            for entry in entries:
                                p = Path(entry.path)
                                try:
                                    if is_private_name(entry.name):
                                        skipped["private_or_excluded"] += 1
                                        continue
                                    info = entry.stat(follow_symlinks=False)
                                    if entry.is_symlink() or is_reparse_or_link(p):
                                        skipped["links_or_reparse"] += 1
                                        continue
                                    if self._is_internal_db(p):
                                        skipped["index_state"] += 1
                                        continue
                                    if entry.is_dir(follow_symlinks=False):
                                        stack.append(p)
                                        continue
                                    if not stat.S_ISREG(info.st_mode):
                                        skipped["not_regular"] += 1
                                        continue
                                    if getattr(info, "st_nlink", 1) > 1:
                                        skipped["hardlinks"] += 1
                                        continue
                                    if p.suffix.lower() in BINARY_CACHE_SKIP_EXTS:
                                        skipped["binary_cache"] += 1
                                        continue
                                    rel = p.relative_to(self.root).as_posix()
                                    self._conn.execute("INSERT OR IGNORE INTO scan_seen(rel_path) VALUES (?)", (rel,))
                                    seen_count += 1
                                    old = self._conn.execute("SELECT * FROM files WHERE rel_path=?", (rel,)).fetchone()
                                    sig = (int(info.st_size), int(info.st_mtime_ns), int(info.st_ctime_ns))
                                    if (
                                        not force
                                        and old is not None
                                        and sig == (old["size"], old["mtime_ns"], old["ctime_ns"])
                                        and old["content_status"] not in ("unreadable", "changed_during_read")
                                    ):
                                        unchanged += 1
                                        continue

                                    body = None
                                    content_hash = None
                                    content_status = "too_large"
                                    if info.st_size <= self.max_file_bytes:
                                        try:
                                            body, content_status, content_hash, changing, _ = self._load_live_text(rel)
                                            if changing:
                                                body = None
                                                content_status = "changed_during_read"
                                                _rec_err(p, OSError("File changed during read"))
                                        except (OSError, ValueError, PermissionError) as exc:
                                            content_status = "unreadable"
                                            _rec_err(p, exc)

                                    if old is None:
                                        cur = self._conn.execute(
                                            "INSERT INTO files(rel_path,path_key,name,name_fold,size,mtime_ns,ctime_ns,content_status,content_hash) "
                                            "VALUES (?,?,?,?,?,?,?,?,?)",
                                            (rel, _fold_path(rel), p.name, p.name.casefold(), *sig, content_status, content_hash),
                                        )
                                        rowid = int(cur.lastrowid)
                                        self._conn.execute(
                                            "INSERT INTO names_fts(rowid,name,rel_path) VALUES (?,?,?)",
                                            (rowid, p.name.casefold(), rel.casefold()),
                                        )
                                    else:
                                        rowid = int(old["id"])
                                        self._conn.execute(
                                            "UPDATE files SET size=?,mtime_ns=?,ctime_ns=?,content_status=?,content_hash=? WHERE id=?",
                                            (*sig, content_status, content_hash, rowid),
                                        )
                                        self._conn.execute("DELETE FROM contents_fts WHERE rowid=?", (rowid,))
                                    if body is not None:
                                        self._conn.execute(
                                            "INSERT INTO contents_fts(rowid,body) VALUES (?,?)",
                                            (rowid, body.casefold()),
                                        )
                                    updated += 1
                                except (OSError, ValueError, PermissionError) as exc:
                                    _rec_err(p, exc)
                    except (OSError, ValueError) as exc:
                        _rec_err(cur_dir, exc)

                if error_count == 0:
                    self._conn.execute(
                        "DELETE FROM names_fts WHERE rowid IN (SELECT id FROM files WHERE rel_path NOT IN (SELECT rel_path FROM scan_seen))"
                    )
                    self._conn.execute(
                        "DELETE FROM contents_fts WHERE rowid IN (SELECT id FROM files WHERE rel_path NOT IN (SELECT rel_path FROM scan_seen))"
                    )
                    removed = self._conn.execute(
                        "DELETE FROM files WHERE rel_path NOT IN (SELECT rel_path FROM scan_seen)"
                    ).rowcount

                counts = dict(self._conn.execute("SELECT content_status, COUNT(*) FROM files GROUP BY content_status").fetchall())
                generation = int(self._meta("generation") or "0") + 1
                self._set_meta("generation", str(generation))
                elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                receipt = {
                    "ok": True,
                    "generation": generation,
                    "force": bool(force),
                    "complete": error_count == 0,
                    "finished_at": _utc_now(),
                    "scanned_files": seen_count,
                    "updated": updated,
                    "unchanged": unchanged,
                    "removed": removed,
                    "skipped": dict(skipped),
                    "content_counts": counts,
                    "errors": errors,
                    "error_count": error_count,
                    "elapsed_ms": elapsed_ms,
                    "gpu_vram_mb": 0.0,
                }
                self._set_meta("last_index", json.dumps(receipt))
                self._conn.commit()
                try:
                    self._conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                except sqlite3.OperationalError:
                    pass
                self._metrics["total_elapsed_ms"] += elapsed_ms
                return receipt
            except BaseException:
                self._conn.rollback()
                raise

    def _ensure_indexed(self) -> None:
        if not self._meta("last_index"):
            self.index(force=False)

    def _filters(self, scope: str | None, ext: str | None, *, only_text: bool = False) -> tuple[str, list[Any]]:
        clauses: list[str] = []
        vals: list[Any] = []
        if scope:
            rel_dir, _ = self._safe_rel(scope, allow_dir=True)
            if rel_dir:
                prefix = _fold_path(rel_dir).rstrip(os.sep) + os.sep
                clauses.append("substr(f.path_key,1,?)=?")
                vals.extend((len(prefix), prefix))
        if ext:
            e = str(ext).strip().lstrip(".").casefold()
            if not e or any(c in e for c in "/\\\x00"):
                raise ValueError("ext must be a clean file extension.")
            clauses.append("substr(f.name_fold,-?)=?")
            vals.extend((len(e) + 1, "." + e))
        if only_text:
            clauses.append("f.content_status='indexed'")
        return (" AND " + " AND ".join(clauses) if clauses else ""), vals

    def index_status(self) -> dict[str, Any]:
        with self._lock:
            self._metrics["calls"] += 1
            self._ensure_indexed()
            last_raw = self._meta("last_index")
            last = json.loads(last_raw) if last_raw else None
            total = int(self._conn.execute("SELECT COUNT(*) FROM files").fetchone()[0])
            text_files = int(self._conn.execute("SELECT COUNT(*) FROM files WHERE content_status='indexed'").fetchone()[0])
            return {
                "ok": True,
                "backend": "sqlite_wal_fts5_trigram",
                "schema_version": SCHEMA_VERSION,
                "generation": int(self._meta("generation") or "0"),
                "files": total,
                "text_files": text_files,
                "last_index": last,
                "gpu_vram_mb": 0.0,
            }

    def file_search(
        self,
        query: str,
        *,
        limit: int = 20,
        scope: str | None = None,
        ext: str | None = None,
        budget_ms: int = 1200,
    ) -> dict[str, Any]:
        q = str(query or "").strip().casefold()
        if not q:
            return {"ok": False, "error": "query cannot be empty."}
        lim = max(1, min(200, int(limit)))
        bud = max(50, min(15000, int(budget_ms)))
        t0 = time.perf_counter()

        with self._lock:
            self._metrics["calls"] += 1
            self._metrics["file_searches"] += 1
            self._ensure_indexed()
            suffix, vals = self._filters(scope, ext, only_text=False)
            terms = q.split()[:32]
            long_terms = [t for t in terms if len(t) >= 3]
            deadline = time.perf_counter() + bud / 1000.0
            self._conn.set_progress_handler(lambda: int(time.perf_counter() >= deadline), 1000)
            heap: list[_RankedHit] = []
            matches = examined = 0
            complete = True
            warnings: list[str] = []
            strategy = "fts_trigram_literal" if long_terms else "literal_scan"

            def _collect(row: sqlite3.Row, score: float, kind: str) -> None:
                nonlocal matches, complete
                matches += 1
                contender = _RankedHit(score, str(row["rel_path"]), {})
                if len(heap) >= lim and not (heap[0] < contender):
                    return
                try:
                    rel_clean, abs_p = self._safe_rel(str(row["rel_path"]), allow_dir=False)
                    info = abs_p.stat()
                except (OSError, ValueError, PermissionError):
                    complete = False
                    return
                hit = {
                    "path": rel_clean,
                    "name": abs_p.name,
                    "score": round(score, 4),
                    "size": int(info.st_size),
                    "match": kind,
                    "metadata_changed": (info.st_size, info.st_mtime_ns, info.st_ctime_ns)
                    != (row["size"], row["mtime_ns"], row["ctime_ns"]),
                }
                item = _RankedHit(score, rel_clean, hit)
                if len(heap) < lim:
                    heapq.heappush(heap, item)
                elif heap[0] < item:
                    heapq.heapreplace(heap, item)

            self._conn.execute("BEGIN")
            try:
                if long_terms:
                    sql = "SELECT f.* FROM files f JOIN names_fts ON names_fts.rowid=f.id WHERE names_fts MATCH ?" + suffix
                    args = [" AND ".join(_phrase_fts(t) for t in long_terms), *vals]
                else:
                    sql = "SELECT f.* FROM files f WHERE 1=1" + suffix
                    args = vals
                for row in self._conn.execute(sql, args):
                    examined += 1
                    if time.perf_counter() >= deadline:
                        complete = False
                        break
                    full = str(row["rel_path"]).casefold()
                    name = str(row["name_fold"])
                    if all(t in full for t in terms):
                        sc = 1000.0 if name == q else (900.0 if name.startswith(q) else (800.0 if q in name else 700.0))
                        _collect(row, sc - len(name) / 10000.0, "literal")

                if not heap and complete:
                    strategy = "fuzzy_pruned_scan"
                    ratio_fn, pieces_fn = _make_fuzzy_scorer()
                    for row in self._conn.execute("SELECT f.* FROM files f WHERE 1=1" + suffix, vals):
                        examined += 1
                        if time.perf_counter() >= deadline:
                            complete = False
                            break
                        sc_list: list[float] = []
                        full = str(row["rel_path"]).casefold()
                        for t in terms:
                            best = 1.0 if t in full else max(ratio_fn(t, pc) for pc in pieces_fn(str(row["name_fold"])))
                            if best < 0.65:
                                break
                            sc_list.append(best)
                        if len(sc_list) == len(terms):
                            _collect(row, 500.0 * sum(sc_list) / len(sc_list), "fuzzy")
            except sqlite3.OperationalError as exc:
                if "interrupt" not in str(exc).lower():
                    raise
                complete = False
                warnings.append("Search budget exhausted in SQLite.")
            finally:
                self._conn.set_progress_handler(None, 0)
                self._conn.rollback()

            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            self._metrics["total_elapsed_ms"] += elapsed_ms
            hits = [it.hit for it in sorted(heap, key=lambda it: (-it.score, it.path))]
            return {
                "ok": True,
                "query": query,
                "hits": hits,
                "complete": complete,
                "strategy": strategy,
                "examined": examined,
                "matched": matches,
                "warnings": warnings,
                "elapsed_ms": elapsed_ms,
                "gpu_vram_mb": 0.0,
            }

    def content_search(
        self,
        pattern: str,
        *,
        limit: int = 20,
        per_file: int = 3,
        scope: str | None = None,
        ext: str | None = None,
        budget_ms: int = 1500,
        case_sensitive: bool = False,
        fresh: bool = False,
        rerank_mode: str = "hybrid",
    ) -> dict[str, Any]:
        pat = str(pattern or "").strip()
        if not pat or "\n" in pat or "\r" in pat:
            return {"ok": False, "error": "pattern must be non-empty single-line text."}
        lim = max(1, min(100, int(limit)))
        pf = max(1, min(20, int(per_file)))
        bud = max(50, min(15000, int(budget_ms)))
        t0 = time.perf_counter()

        with self._lock:
            self._metrics["calls"] += 1
            self._metrics["content_searches"] += 1
            if fresh:
                self.index(force=False)
            else:
                self._ensure_indexed()
            suffix, vals = self._filters(scope, ext, only_text=True)
            folded = pat.casefold()
            needle = pat if case_sensitive else folded
            indexed = len(folded) >= 3
            if indexed:
                sql = (
                    "SELECT f.* FROM files f JOIN contents_fts ON contents_fts.rowid=f.id "
                    "WHERE contents_fts MATCH ?" + suffix + " ORDER BY f.rel_path"
                )
                args: list[Any] = [_phrase_fts(folded), *vals]
            else:
                sql = (
                    "SELECT f.* FROM files f JOIN contents_fts ON contents_fts.rowid=f.id "
                    "WHERE instr(contents_fts.body,?)>0" + suffix + " ORDER BY f.rel_path"
                )
                args = [folded, *vals]

            deadline = time.perf_counter() + bud / 1000.0
            self._conn.set_progress_handler(lambda: int(time.perf_counter() >= deadline), 1000)
            files_out: list[dict[str, Any]] = []
            complete = True
            examined = 0
            text_chars = 0
            stale = 0
            warnings: list[str] = []

            self._conn.execute("BEGIN")
            try:
                for row in self._conn.execute(sql, args):
                    if time.perf_counter() >= deadline:
                        complete = False
                        warnings.append("Search budget exhausted.")
                        break
                    examined += 1
                    rel = str(row["rel_path"])
                    try:
                        body, cstatus, digest, changing, _ = self._load_live_text(rel)
                    except (OSError, ValueError, PermissionError):
                        complete = False
                        continue
                    if body is None or changing:
                        complete = False
                        continue
                    if digest != row["content_hash"]:
                        stale += 1
                        complete = False
                    found: list[dict[str, Any]] = []
                    trunc = False
                    for lno, line in enumerate(body.splitlines(), start=1):
                        hay = line if case_sensitive else line.casefold()
                        if needle in hay:
                            if len(found) >= pf:
                                trunc = True
                                break
                            rem = MAX_MATCH_TEXT_CHARS - text_chars
                            if rem <= 0:
                                complete = False
                                trunc = True
                                break
                            pos = _source_offset(line, hay.find(needle), case_sensitive)
                            off = max(0, pos - 160)
                            snip = line[off : off + min(1200, rem)]
                            text_chars += len(snip)
                            found.append({"line": lno, "column": pos + 1, "text": snip})
                    if found:
                        if len(files_out) >= lim:
                            complete = False
                            warnings.append("File result limit reached.")
                            break
                        files_out.append({
                            "path": rel,
                            "matches": found,
                            "matches_truncated": trunc,
                            "content_sha256": digest,
                            "changed_since_index": digest != row["content_hash"],
                            "text": f"{rel} " + " ".join(m["text"] for m in found),
                        })
            except sqlite3.OperationalError as exc:
                if "interrupt" not in str(exc).lower():
                    raise
                complete = False
                warnings.append("Search budget exhausted in SQLite.")
            finally:
                self._conn.set_progress_handler(None, 0)
                self._conn.rollback()

            rank_meta: dict[str, Any] = {}
            if files_out and rerank_mode in ("hybrid", "lexical"):
                reranked, rank_meta = rank_hybrid(files_out, pat, mode=rerank_mode, text_key="text")
                if reranked:
                    files_out = reranked
            for f_item in files_out:
                f_item.pop("text", None)

            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            self._metrics["total_elapsed_ms"] += elapsed_ms
            return {
                "ok": True,
                "pattern": pat,
                "files": files_out,
                "complete": complete,
                "strategy": "fts_trigram_verified" if indexed else "short_cached_verified",
                "rank_metadata": rank_meta,
                "stale_candidates": stale,
                "examined": examined,
                "warnings": warnings,
                "elapsed_ms": elapsed_ms,
                "gpu_vram_mb": 0.0,
            }

    def read_file(
        self,
        rel_path: str,
        *,
        start_line: int = 1,
        max_lines: int = 100,
        max_chars: int = 16000,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        s_ln = max(1, int(start_line))
        m_ln = max(1, min(500, int(max_lines)))
        m_ch = max(256, min(48000, int(max_chars)))
        with self._lock:
            self._metrics["calls"] += 1
            self._metrics["reads"] += 1
            try:
                rel_clean, _ = self._safe_rel(rel_path, allow_dir=False)
                body, status, digest, changing, n_bytes = self._load_live_text(rel_clean)
            except Exception as exc:
                return {"ok": False, "error": str(exc)}
            if changing:
                return {"ok": False, "error": "Source file changed during read; repeat for stable receipt."}
            if body is None:
                return {"ok": False, "error": f"File unreadable as bounded text: {status}"}
            lines = body.splitlines()
            selected = lines[s_ln - 1 : s_ln - 1 + m_ln]
            joined = "\n".join(selected)
            output = joined[:m_ch]
            trunc = len(joined) > m_ch or (s_ln - 1 + m_ln) < len(lines)
            end_ln = s_ln - 1 if not selected else s_ln + output.count("\n")

            # Compute exact character offset span for interval-coverage evidence tracking
            # (preserve full end-of-file coverage when the read reached EOF including trailing newline)
            char_off = 0 if s_ln == 1 else sum(len(ln) + 1 for ln in lines[: s_ln - 1])
            char_end = len(body) if not trunc else min(len(body), char_off + len(output))
            self._char_reads.append({
                "path": rel_clean,
                "sha256": digest or "",
                "offset": char_off,
                "end": char_end,
                "total_chars": len(body),
            })
            if len(self._char_reads) > 250:
                self._char_reads = self._char_reads[-250:]

            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            self._metrics["total_elapsed_ms"] += elapsed_ms
            return {
                "ok": True,
                "path": rel_clean,
                "text": output,
                "start_line": s_ln,
                "end_line": end_ln,
                "total_lines": len(lines),
                "total_chars": len(body),
                "bytes": n_bytes,
                "truncated": trunc,
                "complete": not trunc,
                "content_sha256": digest,
                "elapsed_ms": elapsed_ms,
                "gpu_vram_mb": 0.0,
            }

    def capture_receipt(self, rel_path: str) -> dict[str, Any]:
        """Capture TOCTOU-safe live-byte SHA-256 evidence receipt for a jailed workspace file."""
        with self._lock:
            self._metrics["calls"] += 1
            rel_clean, target = self._safe_rel(rel_path, allow_dir=False)
            before = target.stat()
            if not stat.S_ISREG(before.st_mode) or before.st_size > self.max_file_bytes:
                raise ValueError("Evidence target must be a regular file within size limit.")
            digest = hashlib.sha256()
            flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
            fd = os.open(target, flags)
            with os.fdopen(fd, "rb") as fh:
                opened = os.fstat(fh.fileno())
                if (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino):
                    raise RuntimeError("File replaced during open.")
                total = 0
                while True:
                    chunk = fh.read(min(65536, self.max_file_bytes - total + 1))
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > self.max_file_bytes:
                        raise ValueError("File grew beyond size limit during receipt capture.")
                    digest.update(chunk)
                closed = os.fstat(fh.fileno())
            after = target.stat()
            if (
                is_reparse_or_link(target)
                or _file_identity(before) != _file_identity(after)
                or _file_identity(closed) != _file_identity(after)
                or (opened.st_size, opened.st_mtime_ns, opened.st_ctime_ns)
                != (closed.st_size, closed.st_mtime_ns, closed.st_ctime_ns)
            ):
                raise RuntimeError("File changed during receipt capture.")
            return {
                "ok": True,
                "path": rel_clean,
                "sha256": digest.hexdigest(),
                "bytes": int(after.st_size),
                "algorithm": "sha256",
            }

    def verify_evidence(
        self,
        rel_path: str,
        *,
        expected_sha256: str = "",
        expected_bytes: int | None = None,
    ) -> dict[str, Any]:
        """Verify live file bytes against an expected SHA-256 (or capture a fresh receipt if none supplied)."""
        with self._lock:
            self._metrics["evidence_verifications"] += 1
            try:
                actual = self.capture_receipt(rel_path)
            except Exception as exc:
                self._metrics["evidence_mismatches"] += 1
                return {"ok": False, "verified": False, "path": rel_path, "error": str(exc)}
            exp = str(expected_sha256 or "").strip().lower()
            if not exp:
                self._metrics["evidence_matches"] += 1
                return {**actual, "verified": True, "mode": "fresh_capture"}
            sha_ok = actual["sha256"].startswith(exp) if len(exp) >= 12 else (actual["sha256"] == exp)
            bytes_ok = True if expected_bytes is None else (actual["bytes"] == int(expected_bytes))
            matched = bool(sha_ok and bytes_ok)
            if matched:
                self._metrics["evidence_matches"] += 1
            else:
                self._metrics["evidence_mismatches"] += 1
            return {
                "ok": True,
                "verified": matched,
                "path": actual["path"],
                "actual_sha256": actual["sha256"],
                "expected_sha256": exp,
                "actual_bytes": actual["bytes"],
                "expected_bytes": expected_bytes,
                "algorithm": "sha256",
            }

    def coverage_progress(self, required_paths: list[str]) -> dict[str, Any]:
        with self._lock:
            return evaluate_char_coverage(required_paths, list(self._char_reads))

    def integrity_check(self) -> dict[str, Any]:
        with self._lock:
            self._ensure_indexed()
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                sq_res = [r[0] for r in self._conn.execute("PRAGMA integrity_check")]
                self._conn.execute("INSERT INTO names_fts(names_fts) VALUES ('integrity-check')")
                self._conn.execute("INSERT INTO contents_fts(contents_fts) VALUES ('integrity-check')")
                miss_n = int(self._conn.execute(
                    "SELECT COUNT(*) FROM files f WHERE NOT EXISTS (SELECT 1 FROM names_fts n WHERE n.rowid=f.id)"
                ).fetchone()[0])
                orph_n = int(self._conn.execute(
                    "SELECT COUNT(*) FROM names_fts n WHERE NOT EXISTS (SELECT 1 FROM files f WHERE f.id=n.rowid)"
                ).fetchone()[0])
                miss_t = int(self._conn.execute(
                    "SELECT COUNT(*) FROM files f WHERE f.content_status='indexed' AND NOT EXISTS (SELECT 1 FROM contents_fts c WHERE c.rowid=f.id)"
                ).fetchone()[0])
                orph_t = int(self._conn.execute(
                    "SELECT COUNT(*) FROM contents_fts c WHERE NOT EXISTS (SELECT 1 FROM files f WHERE f.id=c.rowid AND f.content_status='indexed')"
                ).fetchone()[0])
                clean = sq_res == ["ok"] and not any((miss_n, orph_n, miss_t, orph_t))
                return {
                    "ok": clean,
                    "sqlite": sq_res,
                    "fts_integrity": "ok",
                    "missing_names": miss_n,
                    "orphan_names": orph_n,
                    "missing_text": miss_t,
                    "orphan_text": orph_t,
                }
            finally:
                self._conn.rollback()

    def metrics(self) -> dict[str, Any]:
        with self._lock:
            return {
                "ok": True,
                "content_free": True,
                "gpu_vram_mb": 0.0,
                **dict(self._metrics),
                "total_elapsed_ms": round(float(self._metrics["total_elapsed_ms"]), 2),
                "char_reads_tracked": len(self._char_reads),
            }
