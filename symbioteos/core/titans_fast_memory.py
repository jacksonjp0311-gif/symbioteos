"""
SymbioteOS v69.0 Core Module: Titans / MIRAS Three-Timescale Surprise-Gated
Session Fast Memory (CPU 0.0 MB GPU VRAM, Zero-Trust Firewall-Gated)
===========================================================================
Bridges short-term KV working memory and overnight CORTEX 4-bit `.escherdiff`
sleep consolidation with a live session-timescale associative memory module
inspired by Google Titans / MIRAS / Nested Learning:

  1. Surprise-Gated Writes (Driven by SymbioteOS Native Telemetry):
       Writes occur ONLY when a turn carries either:
         - High cognitive surprise (Cellular Sheaf H^1 dissonance, Mamba/Qwen
           divergence, or Organ 96 intrinsic salience >= threshold), OR
         - An exact verified Organ receipt (`EXACT_VERIFIED`).
       Every candidate trace is first cleared by `security_firewall.scan_untrusted_text`
       so hostile external text can NEVER poison session fast memory.
  2. Whole-Symbol BLAKE2b Pinning + Slot-1 2048-d Cosine Recall:
       Exact high-entropy identifiers (numeric fractions like `28/192`, constants
       like `9659.24 nm`, codes like `DRAIN-OMEGA-9`) are hashed into a 128-byte
       BLAKE2b Bloom signature alongside optional Slot-1 2048-d unit vectors so
       recalled exact facts never blur across turns.
  3. MIRAS Momentum & Retention Decay:
       Maintains an associative momentum weight `m_t = beta * m_{t-1} + eta * surprise`
       with adaptive retention decay that evicts low-surprise stale noise while
       pinning verified receipts within a bounded ring capacity.

Strictly pure CPU (0.0 MB GPU VRAM), SQLite WAL + NumPy/stdlib. Zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from symbioteos.core.phase_lattice_codec import PLV1_MAGIC, decode_vector_plv1, encode_vector_plv1
from symbioteos.core.security_firewall import scan_untrusted_text


_SYMBOL_RE = re.compile(r"\b[A-Za-z0-9_./:-]{3,40}\b")


def extract_high_salience_symbols(text: str) -> list[str]:
    """Extract exact high-entropy numeric/alphanumeric symbols (digits, codes, formulas)."""
    out: list[str] = []
    seen: set[str] = set()
    for m in _SYMBOL_RE.finditer(str(text or "")):
        tok = m.group(0).strip(".,;:()[]{}")
        if len(tok) < 2:
            continue
        has_digit = any(c.isdigit() for c in tok)
        has_code = ("_" in tok or "-" in tok or "/" in tok) and any(c.isupper() or c.isdigit() for c in tok)
        if has_digit or has_code:
            key = tok.lower()
            if key not in seen:
                seen.add(key)
                out.append(tok)
    return out[:32]


def build_blake2b_bloom128(symbols: Sequence[str]) -> bytes:
    """128-byte (1024-bit) deterministic BLAKE2b whole-symbol Bloom filter."""
    buf = bytearray(128)
    for sym in symbols:
        s = str(sym).strip().lower().encode("utf-8")
        if not s:
            continue
        for salt in (b"k0:", b"k1:", b"k2:"):
            digest = hashlib.blake2b(salt + s, digest_size=4).digest()
            bit_idx = int.from_bytes(digest, "little") & 1023
            buf[bit_idx >> 3] |= 1 << (bit_idx & 7)
    return bytes(buf)


def bloom_match_ratio(query_symbols: Sequence[str], bloom128: bytes) -> float:
    if not query_symbols or len(bloom128) != 128:
        return 0.0
    hits = 0
    for sym in query_symbols:
        s = str(sym).strip().lower().encode("utf-8")
        if not s:
            continue
        ok = True
        for salt in (b"k0:", b"k1:", b"k2:"):
            digest = hashlib.blake2b(salt + s, digest_size=4).digest()
            bit_idx = int.from_bytes(digest, "little") & 1023
            if not (bloom128[bit_idx >> 3] & (1 << (bit_idx & 7))):
                ok = False
                break
        if ok:
            hits += 1
    return float(hits) / max(len(query_symbols), 1)


def _lexical_terms(text: str) -> set[str]:
    return {
        t.lower()
        for t in re.findall(r"[A-Za-z0-9_./-]{3,32}", str(text or ""))
        if t.lower() not in {"the", "and", "for", "with", "that", "this", "from", "what", "when", "where", "how"}
    }


class TitansSurpriseFastMemory:
    """
    MIRAS / Titans-style surprise-gated associative session fast memory.
    Runs 100% on CPU (0.0 MB GPU VRAM) with SQLite WAL persistence and bounded
    capacity (`max_entries=256`).
    """

    def __init__(
        self,
        db_path: str | Path | None = None,
        *,
        max_entries: int = 256,
        surprise_threshold: float = 0.28,
        decay_beta: float = 0.94,
    ) -> None:
        self.db_path = Path(db_path) if db_path else None
        self.max_entries = max(16, int(max_entries))
        self.surprise_threshold = float(surprise_threshold)
        self.decay_beta = float(decay_beta)
        self._lock = threading.Lock()
        self._momentum: float = 0.0
        self._writes_total: int = 0
        self._blocked_firewall: int = 0
        self._recalls_total: int = 0
        self._conn = self._open_db()

    def _open_db(self) -> sqlite3.Connection:
        target = ":memory:" if self.db_path is None else str(self.db_path)
        if self.db_path is not None:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(target, check_same_thread=False)
        con.execute("PRAGMA journal_mode=WAL;")
        con.execute("PRAGMA synchronous=NORMAL;")
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS fast_traces (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trace_sha TEXT UNIQUE NOT NULL,
                query_text TEXT NOT NULL,
                fact_text TEXT NOT NULL,
                organ_name TEXT NOT NULL,
                verified INTEGER NOT NULL,
                surprise REAL NOT NULL,
                retention_weight REAL NOT NULL,
                symbols_json TEXT NOT NULL,
                bloom128 BLOB NOT NULL,
                slot1_vec BLOB,
                created_ts REAL NOT NULL,
                last_recalled_ts REAL NOT NULL
            )
            """
        )
        con.commit()
        return con

    def close(self) -> None:
        with self._lock:
            try:
                self._conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                self._conn.close()
            except Exception:
                pass

    def write_trace(
        self,
        *,
        query_text: str,
        fact_text: str,
        organ_name: str = "VERIFIED_TURN",
        verified: bool = True,
        sheaf_h1: float = 0.0,
        salience: float = 0.5,
        slot1_vec: Sequence[float] | np.ndarray | None = None,
    ) -> dict[str, Any]:
        """
        Surprise-gated, firewall-verified fast-memory write.
        Applies MIRAS retention decay across older unverified entries and pins verified facts.
        """
        # 1. Zero-Trust Prompt-Injection Firewall check BEFORE touching memory!
        fw_q = scan_untrusted_text(query_text, source="titans_query", quarantine=False)
        fw_f = scan_untrusted_text(fact_text, source="titans_fact", quarantine=False)
        if (not fw_q["safe"]) or (not fw_f["safe"]):
            with self._lock:
                self._blocked_firewall += 1
            return {
                "written": False,
                "blocked_by_firewall": True,
                "reason": "Blocked hostile injection pattern from entering Titans fast memory",
                "risk_score": max(fw_q["risk_score"], fw_f["risk_score"]),
            }

        # 2. Titans Surprise Gate (combines Sheaf H^1, salience, and verified-organ boost)
        raw_surprise = min(1.0, 0.45 * float(sheaf_h1) + 0.40 * float(salience) + (0.35 if verified else 0.0))
        with self._lock:
            self._momentum = 0.60 * self._momentum + 0.40 * raw_surprise
            effective_surprise = max(raw_surprise, self._momentum)

        if (not verified) and effective_surprise < self.surprise_threshold:
            return {
                "written": False,
                "blocked_by_firewall": False,
                "reason": "Below Titans surprise gate threshold",
                "surprise": round(effective_surprise, 4),
            }

        q_clean = str(query_text or "").strip()[:600]
        f_clean = str(fact_text or "").strip()[:1200]
        symbols = extract_high_salience_symbols(q_clean + " " + f_clean)
        bloom = build_blake2b_bloom128(symbols)
        trace_sha = hashlib.sha256(f"{organ_name}|{q_clean}|{f_clean}".encode("utf-8")).hexdigest()[:24]

        vec_blob: bytes | None = None
        if slot1_vec is not None:
            v = np.asarray(slot1_vec, dtype=np.float32).ravel()
            nrm = float(np.linalg.norm(v))
            if nrm > 1e-9:
                v_unit = v / nrm
                if v_unit.size >= 64 and (v_unit.size % 8 == 0):
                    vec_blob = encode_vector_plv1(v_unit, preset="vq4d_256")
                else:
                    vec_blob = v_unit.astype(np.float16).tobytes()

        now = time.time()
        init_weight = min(2.0, (1.25 if verified else 0.65) + 0.55 * effective_surprise)

        with self._lock:
            # MIRAS retention decay on existing traces (verified traces decay slower than speculative ones)
            self._conn.execute(
                "UPDATE fast_traces SET retention_weight = retention_weight * CASE WHEN verified = 1 THEN ? ELSE ? END",
                (min(0.995, self.decay_beta + 0.045), self.decay_beta),
            )
            self._conn.execute(
                """
                INSERT INTO fast_traces (
                    trace_sha, query_text, fact_text, organ_name, verified, surprise,
                    retention_weight, symbols_json, bloom128, slot1_vec, created_ts, last_recalled_ts
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(trace_sha) DO UPDATE SET
                    surprise = MAX(surprise, excluded.surprise),
                    retention_weight = MIN(2.0, retention_weight + 0.35),
                    slot1_vec = COALESCE(excluded.slot1_vec, fast_traces.slot1_vec),
                    last_recalled_ts = excluded.last_recalled_ts
                """,
                (
                    trace_sha,
                    q_clean,
                    f_clean,
                    str(organ_name)[:64],
                    1 if verified else 0,
                    float(effective_surprise),
                    float(init_weight),
                    json.dumps(symbols),
                    bloom,
                    vec_blob,
                    now,
                    now,
                ),
            )
            # Prune lowest-retention entries beyond capacity
            self._conn.execute(
                """
                DELETE FROM fast_traces WHERE id NOT IN (
                    SELECT id FROM fast_traces ORDER BY retention_weight DESC, last_recalled_ts DESC LIMIT ?
                )
                """,
                (self.max_entries,),
            )
            self._conn.commit()
            self._writes_total += 1

        return {
            "written": True,
            "blocked_by_firewall": False,
            "trace_sha": trace_sha,
            "surprise": round(effective_surprise, 4),
            "symbols_pinned": len(symbols),
            "retention_weight": round(init_weight, 4),
        }

    def recall(
        self,
        query_text: str,
        *,
        slot1_vec: Sequence[float] | np.ndarray | None = None,
        top_k: int = 3,
        min_score: float = 0.22,
    ) -> list[dict[str, Any]]:
        """
        Retrieve top-k high-salience session fast-memory traces combining:
          - Whole-symbol BLAKE2b Bloom exact match
          - Lexical term overlap
          - Slot-1 2048-d cosine similarity (when provided)
          - MIRAS retention weight
        """
        q_syms = extract_high_salience_symbols(query_text)
        q_terms = _lexical_terms(query_text)
        q_vec: np.ndarray | None = None
        if slot1_vec is not None:
            v = np.asarray(slot1_vec, dtype=np.float32).ravel()
            nrm = float(np.linalg.norm(v))
            if nrm > 1e-9:
                q_vec = v / nrm

        with self._lock:
            rows = self._conn.execute(
                """
                SELECT id, trace_sha, query_text, fact_text, organ_name, verified,
                       surprise, retention_weight, symbols_json, bloom128, slot1_vec
                FROM fast_traces
                ORDER BY retention_weight DESC
                LIMIT ?
                """,
                (self.max_entries,),
            ).fetchall()

        scored: list[tuple[float, dict[str, Any]]] = []
        for row in rows:
            (rid, tsha, qt, ft, org, ver, surp, rwt, syms_j, bloom, vblob) = row
            b_score = bloom_match_ratio(q_syms, bloom) if q_syms else 0.0
            row_terms = _lexical_terms(qt + " " + ft)
            lex_score = (len(q_terms & row_terms) / max(len(q_terms), 1)) if q_terms else 0.0
            cos_score = 0.0
            if q_vec is not None and vblob is not None:
                raw_b = bytes(vblob)
                if len(raw_b) >= 10 and raw_b[:4] == PLV1_MAGIC:
                    rv = decode_vector_plv1(raw_b)
                    rn = float(np.linalg.norm(rv))
                    if rn > 1e-9:
                        rv = rv / rn
                else:
                    rv = np.frombuffer(raw_b, dtype=np.float16).astype(np.float32)
                if rv.shape == q_vec.shape:
                    cos_score = max(0.0, float(np.dot(q_vec, rv)))

            if q_vec is not None and vblob is not None:
                sim = 0.45 * b_score + 0.30 * lex_score + 0.25 * cos_score
            else:
                sim = 0.55 * b_score + 0.45 * lex_score
            # Boost by MIRAS retention weight & verified status
            final = sim * (0.70 + 0.25 * min(1.5, float(rwt))) + (0.05 if ver and sim > 0.15 else 0.0)
            if final >= float(min_score):
                scored.append((
                    final,
                    {
                        "id": int(rid),
                        "trace_sha": tsha,
                        "organ_name": org,
                        "verified": bool(ver),
                        "score": round(final, 4),
                        "bloom_match": round(b_score, 3),
                        "lex_match": round(lex_score, 3),
                        "slot1_cos": round(cos_score, 3),
                        "surprise": round(float(surp), 4),
                        "retention_weight": round(float(rwt), 4),
                        "fact_text": ft,
                    },
                ))

        scored.sort(key=lambda x: x[0], reverse=True)
        out = [item for _, item in scored[:max(1, int(top_k))]]
        if out:
            now = time.time()
            with self._lock:
                self._recalls_total += 1
                for item in out:
                    self._conn.execute(
                        "UPDATE fast_traces SET last_recalled_ts = ?, retention_weight = MIN(2.0, retention_weight + 0.08) WHERE id = ?",
                        (now, item["id"]),
                    )
                self._conn.commit()
        return out

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            row = self._conn.execute(
                "SELECT COUNT(*), SUM(verified), AVG(retention_weight) FROM fast_traces"
            ).fetchone()
            n_tot = int(row[0] or 0)
            n_ver = int(row[1] or 0)
            avg_rw = round(float(row[2] or 0.0), 4)
            v_rows = self._conn.execute("SELECT slot1_vec FROM fast_traces WHERE slot1_vec IS NOT NULL").fetchall()
        plv1_cnt = 0
        legacy_cnt = 0
        stored_b = 0
        fp32_eq_b = 0
        for (vb,) in v_rows:
            raw = bytes(vb)
            stored_b += len(raw)
            if len(raw) >= 10 and raw[:4] == PLV1_MAGIC:
                plv1_cnt += 1
                dim = int.from_bytes(raw[6:8], "little")
                fp32_eq_b += dim * 4
            else:
                legacy_cnt += 1
                fp32_eq_b += (len(raw) // 2) * 4
        return {
            "ok": True,
            "gpu_vram_mb_python": 0.0,
            "entries_total": n_tot,
            "verified_entries": n_ver,
            "avg_retention_weight": avg_rw,
            "surprise_momentum": round(self._momentum, 4),
            "writes_total": self._writes_total,
            "recalls_total": self._recalls_total,
            "blocked_firewall_total": self._blocked_firewall,
            "max_entries": self.max_entries,
            "lattice_memory": {
                "preset": "vq4d_256",
                "plv1_compressed_vectors": plv1_cnt,
                "legacy_fp16_vectors": legacy_cnt,
                "stored_vector_bytes": stored_b,
                "fp32_equiv_bytes": fp32_eq_b,
                "compression_x_vs_fp32": round(fp32_eq_b / max(1, stored_b), 2) if stored_b > 0 else 1.0,
            },
        }
