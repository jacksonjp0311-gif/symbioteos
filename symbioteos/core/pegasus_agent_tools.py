"""
SymbioteOS v31.0 Core Module: Ported PEGASUS Adaptive Agentic Technology & Hardened Tool Suite
==============================================================================================
Natively integrates battle-tested adaptive agent architecture and security boundaries
from James Jackson's PEGASUS engine into SymbioteOS (100% CPU, 0 MB GPU VRAM):

  1. Hardened Path Jail (`PegasusPathJail`):
       Rejects null bytes, drive prefixes, absolute paths, `..` traversal, symlinks,
       Windows NTFS junctions / reparse points, hardlinked files (`st_nlink > 1`),
       and private/secret files or directories (`.git`, `.venv`, `.env*`, `.ssh`,
       `.aws`, `.azure`, `.pem`, `.key`, `.pfx`, `.p12`, `.sqlite`, `.db`, `id_rsa`,
       `credentials.json`, `.netrc`).
  2. Bounded Reading Budget (`PegasusReadingBudget`) + Evidence Planner (`PegasusEvidencePlanner`):
       Enforces a 48,000-char reading cap per turn, binary-search tree trimming with
       explicit omission notices, exact covered vs missing line/char ranges per file,
       SHA-256 staleness detection, and synthesis-reserve advice.
  3. Wilson-Lower-Bound Effort Advisor (`PegasusWilsonEffortAdvisor`):
       Conservative shadow-mode recommender scoring `fast` vs `deep` reasoning profiles
       per task kind using exact 95% Wilson lower confidence bounds penalized by latency.
  4. Versioned Adaptive Genome Store (`PegasusAdaptiveGenomeStore`):
       Atomic symlink-proof JSON registry (`os.replace`) storing SHA-256-hashed
       harness/agent genome releases with 1-click rollback to any prior release.
  5. Multi-Language Code Intelligence (`Pegasus_CodeMap`):
       Pure-CPU Python AST + comment/string-masked JS/TS lexical symbol mapper.
  6. 5 Read-Only + 2 Human-Approval-Gated Native `<organ_call>` Tools:
       Read-Only: `Pegasus_ProjectTree`, `Pegasus_ReadText`, `Pegasus_SearchText`,
                  `Pegasus_CodeMap`, `Pegasus_Monitor`.
       Approval-Gated / Allowlisted: `Pegasus_ProposePatch` (ZERO silent disk writes!
                  Requires unique exact match + `before_sha256` lock + AST check +
                  explicit human 1-click Approve), `Pegasus_SafeCheck` (strictly
                  allowlisted in-process `py_compile` or Job-Object-contained CPU
                  `pytest` with zero arbitrary shell execution).

Strictly 0 MB GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import ast
import ctypes
import difflib
import hashlib
import json
import math
import os
import re
import shutil
import stat
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# 1. Hardened PEGASUS Path Jail
# ---------------------------------------------------------------------------

EXCLUDED_DIR_NAMES = frozenset({
    ".git", ".hg", ".svn", ".venv", "venv", "node_modules", "__pycache__",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", ".ssh", ".aws", ".azure",
    ".gnupg", "runtime", "models", "dist", "build", "target", ".next",
    ".cache", "coverage", "vendor",
})

PRIVATE_EXACT_NAMES = frozenset({
    ".env", ".netrc", ".npmrc", ".pypirc", "id_rsa", "id_ed25519", "id_dsa",
    "id_ecdsa", "credentials.json", "token.json", "secrets.json", "secrets.yaml",
    "secrets.yml", ".htpasswd", "shadow", "authorized_keys",
})

PRIVATE_SUFFIXES = (
    ".pem", ".key", ".pfx", ".p12", ".jks", ".keystore", ".sqlite",
    ".sqlite3", ".db", ".secret", ".kdbx", ".ovpn",
)

TEXT_SUFFIXES = frozenset({
    ".py", ".md", ".txt", ".json", ".toml", ".yaml", ".yml", ".html",
    ".css", ".js", ".jsx", ".ts", ".tsx", ".sh", ".ps1", ".cfg", ".ini", ".csv",
})

CODE_MAP_SUFFIXES = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".html": "html_script",
}

FILE_ATTRIBUTE_REPARSE_POINT = 0x0400


def is_reparse_or_link(path: Path) -> bool:
    """Detect symlinks and Windows NTFS junctions / reparse points reliably."""
    try:
        if path.is_symlink():
            return True
    except OSError:
        return True
    is_junc = getattr(path, "is_junction", None)
    if callable(is_junc):
        try:
            if is_junc():
                return True
        except OSError:
            return True
    try:
        st = path.lstat()
        if stat.S_ISLNK(st.st_mode):
            return True
        attrs = getattr(st, "st_file_attributes", 0)
        if attrs and (attrs & FILE_ATTRIBUTE_REPARSE_POINT):
            return True
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return False


def is_private_name(part: str) -> bool:
    low = str(part or "").strip().lower()
    if not low:
        return False
    if low in EXCLUDED_DIR_NAMES or low in PRIVATE_EXACT_NAMES:
        return True
    if low.startswith(".env") or low.endswith(".env"):
        return True
    if low.endswith(PRIVATE_SUFFIXES):
        return True
    return False


class PegasusPathJail:
    """Hardened PEGASUS-grade workspace path jail (blocks traversal, links, hardlinks, secrets)."""

    def __init__(self, workspace_root: Path) -> None:
        raw_root = Path(workspace_root)
        if is_reparse_or_link(raw_root) or not raw_root.is_dir():
            raise PermissionError("Workspace root must be a real directory, not a link.")
        self.root = raw_root.resolve(strict=True)

    def resolve(
        self,
        rel_path: str,
        *,
        must_exist: bool = False,
        allow_dir: bool = False,
        allow_root: bool = False,
    ) -> Path:
        if not isinstance(rel_path, str):
            raise PermissionError("Path must be a relative string.")
        cleaned = rel_path.strip()
        if not cleaned or cleaned in (".", "./"):
            if allow_root:
                return self.root
            raise PermissionError("Empty path is not allowed for file operations.")
        if "\x00" in cleaned or ":" in cleaned:
            raise PermissionError(f"Forbidden character or drive prefix in path: {rel_path}")
        norm = cleaned.replace("\\", "/")
        if norm.startswith("/") or norm.startswith("~"):
            raise PermissionError(f"Absolute or home path blocked by jail: {rel_path}")

        parts = [p for p in norm.split("/") if p]
        if not parts:
            if allow_root:
                return self.root
            raise PermissionError("Empty relative path.")

        cur = self.root
        for part in parts:
            if part in (".", ".."):
                raise PermissionError(f"Path traversal component blocked by jail: {rel_path}")
            if is_private_name(part):
                raise PermissionError(f"Private or excluded path blocked by jail: {part}")
            cur = cur / part
            if is_reparse_or_link(cur):
                raise PermissionError(f"Symlink or NTFS junction blocked by jail: {rel_path}")

        if must_exist and not cur.exists():
            raise FileNotFoundError(f"Path not found in workspace: {rel_path}")

        resolved = cur.resolve(strict=must_exist)
        try:
            resolved.relative_to(self.root)
        except ValueError as exc:
            raise PermissionError(f"Resolved path escapes workspace jail: {rel_path}") from exc

        if resolved.exists():
            if is_reparse_or_link(resolved):
                raise PermissionError(f"Linked target blocked by jail: {rel_path}")
            if resolved.is_file():
                try:
                    st = resolved.lstat()
                    if getattr(st, "st_nlink", 1) > 1:
                        raise PermissionError(f"Hardlinked file blocked by jail (nlink={st.st_nlink}): {rel_path}")
                except PermissionError:
                    raise
                except OSError as exc:
                    raise PermissionError(f"Cannot verify file link metadata: {rel_path}") from exc
            elif resolved.is_dir() and not allow_dir:
                raise PermissionError(f"Directory path requires allow_dir=True: {rel_path}")
        return resolved

    def rel_posix(self, path: Path) -> str:
        return path.resolve().relative_to(self.root).as_posix()


# ---------------------------------------------------------------------------
# 2. Bounded Reading Budget & PEGASUS Evidence Planner
# ---------------------------------------------------------------------------

class PegasusReadingBudget:
    """Enforces a hard serialized character reading budget per turn without corrupting receipts."""

    def __init__(self, max_chars: int = 48000) -> None:
        self.max_chars = max(2000, int(max_chars))
        self.used_chars = 0

    def remaining(self) -> int:
        return max(0, self.max_chars - self.used_chars)

    def consume(self, n_chars: int) -> bool:
        n = max(0, int(n_chars))
        if self.used_chars + n > self.max_chars:
            return False
        self.used_chars += n
        return True

    def reset(self) -> None:
        self.used_chars = 0


def fit_project_tree(entries: list[str], *, max_chars: int = 8000) -> tuple[list[str], int]:
    """Binary-search largest prefix of sorted paths fitting cleanly inside `max_chars`."""
    if not entries:
        return [], 0
    full_len = sum(len(e) + 1 for e in entries)
    if full_len <= max_chars:
        return entries, 0
    lo, hi = 0, len(entries)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        notice_len = 64
        if sum(len(e) + 1 for e in entries[:mid]) + notice_len <= max_chars:
            lo = mid
        else:
            hi = mid - 1
    kept = entries[:lo]
    omitted = len(entries) - lo
    return kept, omitted


class PegasusEvidencePlanner:
    """
    Ported from PEGASUS `evidence_planner.py`: tracks exact line/character coverage
    and SHA-256 consistency across read receipts so agents never cite unread or stale code.
    """

    def __init__(self) -> None:
        self.reads: list[dict[str, Any]] = []

    def record_read(self, *, path: str, sha256: str, start_line: int, end_line: int, total_lines: int) -> None:
        self.reads.append({
            "path": path,
            "sha256": sha256,
            "start_line": int(start_line),
            "end_line": int(end_line),
            "total_lines": int(total_lines),
            "ts": int(time.time()),
        })
        if len(self.reads) > 200:
            self.reads = self.reads[-200:]

    def evaluate_progress(
        self,
        required_paths: list[str],
        *,
        remaining_iterations: int = 3,
        remaining_chars: int = 48000,
        reserve: int = 1,
    ) -> dict[str, Any]:
        obligations: list[dict[str, Any]] = []
        for path in dict.fromkeys(required_paths):
            pages = [r for r in self.reads if r["path"] == path]
            if not pages:
                obligations.append({"path": path, "state": "unread", "missing_line_ranges": None})
                continue
            key = (pages[0]["sha256"], pages[0]["total_lines"])
            if any((r["sha256"], r["total_lines"]) != key for r in pages):
                obligations.append({"path": path, "state": "changed", "missing_line_ranges": None})
                continue
            end_cov = 0
            covered = 0
            missing: list[list[int]] = []
            for pg in sorted(pages, key=lambda r: r["start_line"]):
                s, e = int(pg["start_line"]), int(pg["end_line"])
                if s > end_cov + 1:
                    missing.append([end_cov + 1, s - 1])
                eff_s = max(end_cov + 1, s)
                if e >= eff_s:
                    covered += (e - eff_s + 1)
                    end_cov = max(end_cov, e)
            if end_cov < key[1]:
                missing.append([end_cov + 1, key[1]])
            state = "complete" if not missing else "partial"
            obligations.append({
                "path": path,
                "sha256": key[0][:16],
                "state": state,
                "covered_lines": covered,
                "total_lines": key[1],
                "missing_line_ranges": missing,
            })

        complete = bool(required_paths) and all(o["state"] == "complete" for o in obligations)
        if complete:
            action = "finish"
            reason = "All required source ranges are completely read with matching SHA-256."
        elif remaining_iterations <= reserve:
            action = "hold"
            reason = "Preserve final synthesis reserve; report missing ranges honestly."
        elif remaining_chars <= 0:
            action = "hold"
            reason = "Reading budget exhausted; missing source ranges remain unread."
        elif not required_paths:
            action = "resolve_sources"
            reason = "Target source obligations not yet resolved."
        else:
            nxt = next(o for o in obligations if o["state"] != "complete")
            action = "read_missing"
            reason = f"Read missing lines of {nxt['path']} before broadening discovery."
        return {
            "schema": "symbioteos.pegasus_evidence_plan.v1",
            "complete": complete,
            "action": action,
            "reason": reason,
            "obligations": obligations,
        }


# ---------------------------------------------------------------------------
# 3. PEGASUS Wilson-Lower-Bound Adaptive Effort Advisor (Shadow Mode)
# ---------------------------------------------------------------------------

def wilson_lower_bound(wins: int, total: int, z: float = 1.96) -> float:
    if total <= 0:
        return 0.0
    p = float(wins) / float(total)
    z2 = z * z
    denom = 1.0 + z2 / float(total)
    num = p + z2 / (2.0 * total) - z * math.sqrt(max(0.0, p * (1.0 - p) / total + z2 / (4.0 * total * total)))
    return max(0.0, num / denom)


def classify_effort_task_kind(text: str) -> str:
    low = str(text or "").casefold()
    if any(w in low for w in ("fix", "implement", "repair", "patch", "edit", "refactor", "build")):
        return "implementation"
    if any(w in low for w in ("verify", "review", "check", "prove", "audit", "test", "pytest")):
        return "verification"
    if any(w in low for w in ("analy", "assess", "research", "inspect", "codemap", "search", "explain")):
        return "inspection"
    return "conversation"


class PegasusWilsonEffortAdvisor:
    """
    Ported from PEGASUS `effort_advisor.py`: tracks verified outcomes across
    `fast` vs `deep` reasoning profiles per task kind and advises using exact
    95% Wilson lower confidence bounds penalized by mean latency.
    Runs strictly in shadow mode (never overrides explicit human mode choice!).
    """

    def __init__(self, store_path: Path | None = None, *, min_samples: int = 8) -> None:
        self.store_path = Path(store_path) if store_path else None
        self.min_samples = max(3, int(min_samples))
        self.records: list[dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        if not self.store_path or not self.store_path.exists() or is_reparse_or_link(self.store_path):
            return
        try:
            data = json.loads(self.store_path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                self.records = data[-400:]
        except Exception:
            pass

    def _save(self) -> None:
        if not self.store_path or is_reparse_or_link(self.store_path):
            return
        try:
            self.store_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.store_path.with_suffix("." + uuid.uuid4().hex[:8] + ".tmp")
            tmp.write_text(json.dumps(self.records[-400:], indent=2), encoding="utf-8")
            os.replace(tmp, self.store_path)
        except Exception:
            pass

    def observe_outcome(
        self,
        *,
        task_kind: str,
        profile: str,
        passed: bool,
        seconds: float,
        source_sha: str = "",
    ) -> None:
        prof = "deep" if str(profile).lower() in ("deep", "tier_2", "tier_3") else "fast"
        sec = max(0.0, min(1200.0, float(seconds)))
        self.records.append({
            "ts": int(time.time()),
            "task_kind": str(task_kind or "conversation"),
            "profile": prof,
            "verdict": "pass" if passed else "fail",
            "seconds": round(sec, 3),
            "source_sha": str(source_sha)[:16],
        })
        if len(self.records) > 400:
            self.records = self.records[-400:]
        self._save()

    def recommend(self, text_or_kind: str, *, selected: str = "fast") -> dict[str, Any]:
        kind = text_or_kind if text_or_kind in ("implementation", "verification", "inspection", "conversation") else classify_effort_task_kind(text_or_kind)
        sel = "deep" if str(selected).lower() == "deep" else "fast"
        scores: list[dict[str, Any]] = []
        for prof in ("fast", "deep"):
            grp = [r for r in self.records if r.get("task_kind") == kind and r.get("profile") == prof]
            cnt = len(grp)
            wins = sum(1 for r in grp if r.get("verdict") == "pass")
            avg_s = (sum(float(r.get("seconds", 0.0)) for r in grp) / cnt) if cnt else None
            lb = wilson_lower_bound(wins, cnt)
            sc = round(lb - 0.1 * (avg_s / 600.0), 4) if avg_s is not None else None
            scores.append({
                "profile": prof,
                "samples": cnt,
                "passed": wins,
                "wilson_lower": round(lb, 4),
                "mean_seconds": round(avg_s, 2) if avg_s is not None else None,
                "score": sc,
            })
        sufficient = all(s["samples"] >= self.min_samples for s in scores)
        best = max(scores, key=lambda s: s["score"] if s["score"] is not None else -1.0)
        rec = best["profile"] if sufficient else sel
        return {
            "schema": "symbioteos.pegasus_effort_advice.v1",
            "mode": "shadow",
            "task_kind": kind,
            "selected": sel,
            "recommended": rec,
            "evidence_sufficient": sufficient,
            "automatic_routing": False,
            "profiles": scores,
        }


# ---------------------------------------------------------------------------
# 4. PEGASUS Versioned Adaptive Harness Genome Store (Atomic + Rollback)
# ---------------------------------------------------------------------------

class PegasusAdaptiveGenomeStore:
    """
    Ported from PEGASUS `agent_genome/core.py`: stores SHA-256-hashed adaptive
    harness/agent genome releases using atomic temp-file replacement with strict
    symlink rejection and 1-click rollback to any prior version!
    """

    def __init__(self, store_path: Path | None = None) -> None:
        self.store_path = Path(store_path) if store_path else None
        self._lock = threading.RLock()
        self.data: dict[str, Any] = {
            "schema": "symbioteos.pegasus_genome_registry.v1",
            "active_release_id": None,
            "releases": [],
        }
        self._load()

    @staticmethod
    def _hash_obj(obj: Any) -> str:
        return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]

    def _load(self) -> None:
        if not self.store_path or not self.store_path.exists():
            return
        if is_reparse_or_link(self.store_path):
            raise PermissionError("Genome registry cannot be a symlink or junction.")
        try:
            raw = json.loads(self.store_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict) and isinstance(raw.get("releases"), list):
                self.data = raw
        except Exception:
            pass

    def _save(self) -> None:
        if not self.store_path:
            return
        if is_reparse_or_link(self.store_path) or (self.store_path.parent.exists() and is_reparse_or_link(self.store_path.parent)):
            raise PermissionError("Genome registry path cannot be a link.")
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.store_path.with_suffix("." + uuid.uuid4().hex[:8] + ".tmp")
        try:
            tmp.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, self.store_path)
        finally:
            tmp.unlink(missing_ok=True)

    def ensure_baseline(self, config: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            if self.data["releases"]:
                return self.active_release()
            return self.commit_release(config, source="baseline", reason="Initial SymbioteOS harness baseline")

    def commit_release(
        self,
        config: dict[str, Any],
        *,
        source: str = "organ56_sleep_approved",
        reason: str = "",
        epoch_id: int = 0,
    ) -> dict[str, Any]:
        with self._lock:
            ver = len(self.data["releases"]) + 1
            cfg_hash = self._hash_obj(config)
            rel_id = f"genome_v{ver}_{cfg_hash[:8]}"
            prev = self.data.get("active_release_id")
            rel = {
                "release_id": rel_id,
                "version": ver,
                "previous_release_id": prev,
                "epoch_id": int(epoch_id),
                "source": str(source)[:64],
                "reason": str(reason)[:240],
                "config_sha256": cfg_hash,
                "config": dict(config),
                "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
            self.data["releases"].append(rel)
            if len(self.data["releases"]) > 50:
                self.data["releases"] = self.data["releases"][-50:]
            self.data["active_release_id"] = rel_id
            self._save()
            return rel

    def active_release(self) -> dict[str, Any]:
        with self._lock:
            aid = self.data.get("active_release_id")
            for r in reversed(self.data.get("releases", [])):
                if r.get("release_id") == aid:
                    return dict(r)
            return dict(self.data["releases"][-1]) if self.data.get("releases") else {}

    def rollback(self, release_id: str | None = None) -> dict[str, Any]:
        with self._lock:
            rels = self.data.get("releases", [])
            if len(rels) < 2 and not release_id:
                return {"ok": False, "error": "No previous genome release available for rollback."}
            target = None
            if release_id:
                for r in rels:
                    if r.get("release_id") == release_id:
                        target = r
                        break
            else:
                cur = self.active_release()
                prev_id = cur.get("previous_release_id")
                for r in reversed(rels):
                    if r.get("release_id") == prev_id:
                        target = r
                        break
                if target is None and len(rels) >= 2:
                    target = rels[-2]
            if not target:
                return {"ok": False, "error": f"Genome release '{release_id}' not found."}
            self.data["active_release_id"] = target["release_id"]
            self._save()
            return {"ok": True, "rolled_back_to": dict(target)}

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            act = self.active_release()
            return {
                "active_release_id": self.data.get("active_release_id"),
                "total_releases": len(self.data.get("releases", [])),
                "active_config": act.get("config", {}),
                "active_sha256": act.get("config_sha256", ""),
                "recent_releases": [
                    {
                        "release_id": r["release_id"],
                        "version": r["version"],
                        "source": r["source"],
                        "config_sha256": r["config_sha256"],
                        "created_utc": r["created_utc"],
                        "reason": r.get("reason", ""),
                    }
                    for r in self.data.get("releases", [])[-8:]
                ],
            }


# ---------------------------------------------------------------------------
# 5. Multi-Language Code Intelligence (Python AST + JS/TS Comment-Masked Map)
# ---------------------------------------------------------------------------

_JS_DEF_RE = re.compile(
    r"(?m)^[ \t]*(?:(?:export|default|declare|async)\s+)*"
    r"(function|class|interface|type|enum|const|let|var)\s+([A-Za-z_$][\w$]*)\b"
)


def _mask_js_comments_strings(source: str) -> str:
    """Ported from PEGASUS `code_intelligence.py`: preserves newlines while masking JS comments/strings."""
    chars = list(source)
    i = 0
    state = "code"
    n = len(chars)
    while i < n:
        ch = chars[i]
        nxt = chars[i + 1] if i + 1 < n else ""
        if state == "code":
            if ch == "/" and nxt == "/":
                state = "line"
                chars[i] = chars[i + 1] = " "
                i += 2
                continue
            if ch == "/" and nxt == "*":
                state = "block"
                chars[i] = chars[i + 1] = " "
                i += 2
                continue
            if ch in ("'", '"', "`"):
                state = ch
                chars[i] = " "
        elif state == "line":
            if ch == "\n":
                state = "code"
            else:
                chars[i] = " "
        elif state == "block":
            if ch == "*" and nxt == "/":
                chars[i] = chars[i + 1] = " "
                state = "code"
                i += 2
                continue
            if ch != "\n":
                chars[i] = " "
        else:
            if ch == "\\" and nxt:
                chars[i] = " "
                if nxt != "\n":
                    chars[i + 1] = " "
                i += 2
                continue
            if ch == state:
                state = "code"
            if ch != "\n":
                chars[i] = " "
        i += 1
    return "".join(chars)


def _map_python_ast(source: str) -> dict[str, Any]:
    tree = ast.parse(source)
    imports: list[str] = []
    classes: list[dict[str, Any]] = []
    functions: list[dict[str, Any]] = []
    constants: list[str] = []

    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            names = ",".join(a.name for a in node.names[:4])
            imports.append(f"{mod}:{names}")
        elif isinstance(node, ast.ClassDef):
            bases = [ast.unparse(b) if hasattr(ast, "unparse") else "" for b in node.bases[:3]]
            methods = [
                f"{m.name}({len(m.args.args)}a)@{m.lineno}"
                for m in node.body
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
            ][:24]
            classes.append({
                "name": node.name,
                "lines": [node.lineno, getattr(node, "end_lineno", node.lineno)],
                "bases": bases,
                "methods": methods,
            })
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            arg_names = [a.arg for a in node.args.args[:6]]
            functions.append({
                "name": node.name,
                "async": isinstance(node, ast.AsyncFunctionDef),
                "args": arg_names,
                "lines": [node.lineno, getattr(node, "end_lineno", node.lineno)],
            })
        elif isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id.isupper():
                    constants.append(f"{tgt.id}@{node.lineno}")

    return {
        "language": "python",
        "imports": imports[:40],
        "classes": classes[:30],
        "functions": functions[:50],
        "constants": constants[:30],
    }


def _map_js_lexical(source: str, *, is_html: bool = False) -> dict[str, Any]:
    text = source
    line_offset = 0
    if is_html:
        m = re.search(r"<script\b[^>]*>([\s\S]*?)</script>", source, flags=re.I)
        if not m:
            return {"language": "html_script", "definitions": []}
        line_offset = source[: m.start(1)].count("\n")
        text = m.group(1)
    masked = _mask_js_comments_strings(text)
    defs: list[dict[str, Any]] = []
    for m in _JS_DEF_RE.finditer(masked):
        kind, name = m.group(1), m.group(2)
        ln = masked[: m.start()].count("\n") + 1 + line_offset
        defs.append({"kind": kind, "name": name, "line": ln})
        if len(defs) >= 80:
            break
    return {"language": "html_script" if is_html else "javascript", "definitions": defs}


# ---------------------------------------------------------------------------
# 6. Windows Job-Object Safe Subprocess Containment (Zero Orphan Processes)
# ---------------------------------------------------------------------------

def _run_contained_cpu_subprocess(argv: list[str], *, cwd: Path, timeout_sec: float) -> subprocess.CompletedProcess[str]:
    """
    Runs a strictly allowlisted CPU-only subprocess (shell=False) inside a
    Windows Job Object with JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE so no child
    process can outlive timeout or escape GPU-free isolation.
    """
    env = dict(os.environ)
    env["HIP_VISIBLE_DEVICES"] = "-1"
    env["CUDA_VISIBLE_DEVICES"] = "-1"
    env["ROCR_VISIBLE_DEVICES"] = "-1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    if os.name != "nt":
        return subprocess.run(
            argv, cwd=str(cwd), capture_output=True, text=True,
            timeout=timeout_sec, env=env, shell=False,
        )

    kernel32 = ctypes.windll.kernel32
    job_handle = kernel32.CreateJobObjectW(None, None)
    try:
        if job_handle:
            class _IO_COUNTERS(ctypes.Structure):
                _fields_ = [("ReadOperationCount", ctypes.c_uint64), ("WriteOperationCount", ctypes.c_uint64),
                            ("OtherOperationCount", ctypes.c_uint64), ("ReadTransferCount", ctypes.c_uint64),
                            ("WriteTransferCount", ctypes.c_uint64), ("OtherTransferCount", ctypes.c_uint64)]
            class _BASIC_LIMIT(ctypes.Structure):
                _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                            ("LimitFlags", ctypes.c_uint32), ("MinimumWorkingSetSize", ctypes.c_size_t),
                            ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", ctypes.c_uint32),
                            ("Affinity", ctypes.c_size_t), ("PriorityClass", ctypes.c_uint32),
                            ("SchedulingClass", ctypes.c_uint32)]
            class _EXTENDED_LIMIT(ctypes.Structure):
                _fields_ = [("BasicLimitInformation", _BASIC_LIMIT), ("IoInfo", _IO_COUNTERS),
                            ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                            ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]
            info = _EXTENDED_LIMIT()
            info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            kernel32.SetInformationJobObject(job_handle, 9, ctypes.byref(info), ctypes.sizeof(info))

        from symbioteos.local_security import silent_subprocess_kwargs
        proc = subprocess.Popen(
            argv, cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, env=env, shell=False, **silent_subprocess_kwargs(),
        )
        if job_handle:
            try:
                kernel32.AssignProcessToJobObject(job_handle, int(proc._handle))
            except Exception:
                pass
        try:
            stdout, stderr = proc.communicate(timeout=timeout_sec)
            return subprocess.CompletedProcess(argv, proc.returncode, stdout, stderr)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()
            raise
    finally:
        if job_handle:
            kernel32.CloseHandle(job_handle)


# ---------------------------------------------------------------------------
# 7. Unified PEGASUS Agentic Tool Suite (Wired into SymbioteOS)
# ---------------------------------------------------------------------------

_SAFE_PYTEST_K_RE = re.compile(r"^[A-Za-z0-9_ \-\(\)]{1,96}$")


class PegasusAgentToolSuite:
    """
    SymbioteOS's hardened PEGASUS adaptive agentic subsystem (0 MB GPU VRAM):
      - Read-Only: project_tree, read_text, search_text, code_map, monitor_host
      - Human-Approval-Gated: propose_patch (unified diff + SHA-256 lock -> NEVER auto-writes!),
        approve_patch, reject_patch, safe_check (py_compile / allowlisted CPU pytest)
      - Adaptive Telemetry: EvidencePlanner, WilsonEffortAdvisor, AdaptiveGenomeStore
    """

    def __init__(
        self,
        workspace_root: Path,
        *,
        memory_dir: Path | None = None,
        workspace_agent: Any = None,
    ) -> None:
        self.jail = PegasusPathJail(workspace_root)
        self.root = self.jail.root
        self.memory_dir = Path(memory_dir) if memory_dir else None
        self.workspace_agent = workspace_agent
        self.budget = PegasusReadingBudget(max_chars=48000)
        self.evidence = PegasusEvidencePlanner()
        self.effort_advisor = PegasusWilsonEffortAdvisor(
            (self.memory_dir / "pegasus_effort_advisor.json") if self.memory_dir else None
        )
        self.genome_store = PegasusAdaptiveGenomeStore(
            (self.memory_dir / "pegasus_harness_genome.json") if self.memory_dir else None
        )
        self._agentsearch: Any = None
        self._code_intel: Any = None
        self.proposals: dict[str, dict[str, Any]] = {}
        self.tool_calls_total: int = 0
        self.jail_blocks_total: int = 0

    @property
    def agentsearch(self) -> Any:
        if self._agentsearch is None:
            import tempfile
            from symbioteos.core.pegasus_agentsearch import PegasusAgentSearchEngine

            if self.memory_dir is not None:
                db_p = self.memory_dir / "pegasus_agentsearch.sqlite3"
            else:
                h_root = hashlib.sha256(str(self.root).encode("utf-8")).hexdigest()[:12]
                db_p = Path(tempfile.gettempdir()) / "symbiote_agentsearch" / f"idx_{h_root}.sqlite3"
            self._agentsearch = PegasusAgentSearchEngine(self.root, db_p)
        return self._agentsearch

    @property
    def code_intel(self) -> Any:
        if self._code_intel is None:
            from symbioteos.core.pegasus_code_intel import PegasusCodeIntelligence

            self._code_intel = PegasusCodeIntelligence(self.root)
        return self._code_intel

    def reset_turn_budget(self) -> None:
        self.budget.reset()

    @staticmethod
    def _parse_payload(raw: str) -> dict[str, Any]:
        s = str(raw or "").strip()
        if s.startswith("{"):
            try:
                obj = json.loads(s)
                if isinstance(obj, dict):
                    return obj
            except Exception:
                pass
        return {"raw": s}

    # --- Tool 1: Pegasus_ProjectTree ---
    def project_tree(self, subpath: str = "", *, max_entries: int = 120, max_chars: int = 7500) -> dict[str, Any]:
        self.tool_calls_total += 1
        try:
            base = self.jail.resolve(subpath, must_exist=True, allow_dir=True, allow_root=True)
        except Exception as exc:
            self.jail_blocks_total += 1
            return {"ok": False, "error": str(exc)}

        paths: list[str] = []
        max_entries = max(10, min(400, int(max_entries)))
        for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
            dp = Path(dirpath)
            if is_reparse_or_link(dp):
                dirnames[:] = []
                continue
            dirnames[:] = sorted(
                d for d in dirnames
                if not is_private_name(d) and not is_reparse_or_link(dp / d)
            )
            for fn in sorted(filenames):
                if is_private_name(fn):
                    continue
                fp = dp / fn
                if is_reparse_or_link(fp):
                    continue
                try:
                    if getattr(fp.lstat(), "st_nlink", 1) > 1:
                        continue
                    rel = self.jail.rel_posix(fp)
                except Exception:
                    continue
                paths.append(rel)
                if len(paths) >= max_entries:
                    break
            if len(paths) >= max_entries:
                break

        kept, omitted = fit_project_tree(paths, max_chars=min(max_chars, max(1000, self.budget.remaining())))
        text = "\n".join(kept)
        if omitted > 0:
            text += f"\n... [{omitted} paths omitted to respect reading budget]"
        self.budget.consume(len(text))
        return {
            "ok": True,
            "root": self.root.name,
            "subpath": subpath or ".",
            "count": len(kept),
            "omitted": omitted,
            "entries": kept,
            "text": text,
            "budget_remaining_chars": self.budget.remaining(),
        }

    # --- Tool 2: Pegasus_ReadText ---
    def read_text(self, rel_path: str, *, start_line: int = 1, end_line: int = 120) -> dict[str, Any]:
        self.tool_calls_total += 1
        try:
            p = self.jail.resolve(rel_path, must_exist=True, allow_dir=False)
        except Exception as exc:
            self.jail_blocks_total += 1
            return {"ok": False, "error": str(exc)}
        try:
            raw_bytes = p.read_bytes()
        except OSError as exc:
            return {"ok": False, "error": f"Read failed: {exc}"}
        if len(raw_bytes) > 600_000:
            return {"ok": False, "error": f"File exceeds 600 KB safe reading limit ({len(raw_bytes)} bytes)."}
        sha_full = hashlib.sha256(raw_bytes).hexdigest()
        raw_txt = raw_bytes.decode("utf-8", errors="replace")
        lines = raw_txt.splitlines()
        total = len(lines)
        s = max(1, int(start_line))
        e = min(total, max(s, min(s + 220, int(end_line)))) if total > 0 else 0
        numbered = "\n".join(f"{i}: {lines[i - 1]}" for i in range(s, e + 1)) if total > 0 else ""
        if len(numbered) > self.budget.remaining():
            return {
                "ok": False,
                "error": f"Reading budget exceeded ({self.budget.remaining()} chars left); request a smaller line range.",
            }
        self.budget.consume(len(numbered))
        rel_clean = self.jail.rel_posix(p)
        self.evidence.record_read(path=rel_clean, sha256=sha_full, start_line=s, end_line=e, total_lines=total)
        return {
            "ok": True,
            "path": rel_clean,
            "sha256": sha_full[:16],
            "sha256_full": sha_full,
            "start_line": s,
            "end_line": e,
            "total_lines": total,
            "content": numbered,
            "budget_remaining_chars": self.budget.remaining(),
        }

    # --- Tool 3: Pegasus_SearchText ---
    def search_text(self, query: str, *, subpath: str = "", max_hits: int = 20, is_regex: bool = False) -> dict[str, Any]:
        self.tool_calls_total += 1
        q = str(query or "").strip()
        if not q:
            return {"ok": False, "error": "Empty search query."}
        try:
            base = self.jail.resolve(subpath, must_exist=True, allow_dir=True, allow_root=True)
        except Exception as exc:
            self.jail_blocks_total += 1
            return {"ok": False, "error": str(exc)}

        pat = None
        if is_regex:
            try:
                pat = re.compile(q, re.I)
            except re.error as exc:
                return {"ok": False, "error": f"Invalid regex: {exc}"}
        q_low = q.lower()
        hits: list[dict[str, Any]] = []
        max_hits = max(1, min(60, int(max_hits)))
        files_scanned = 0

        for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
            dp = Path(dirpath)
            if is_reparse_or_link(dp):
                dirnames[:] = []
                continue
            dirnames[:] = sorted(
                (d for d in dirnames if not is_private_name(d) and not is_reparse_or_link(dp / d)),
                key=lambda d: (0 if d == "symbioteos" else (1 if d == "tests" else 2), d),
            )
            for fn in sorted(filenames):
                if is_private_name(fn):
                    continue
                fp = dp / fn
                if fp.suffix.lower() not in TEXT_SUFFIXES or is_reparse_or_link(fp):
                    continue
                try:
                    st = fp.lstat()
                    if getattr(st, "st_nlink", 1) > 1 or st.st_size > 400_000:
                        continue
                    lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
                except OSError:
                    continue
                files_scanned += 1
                rel = self.jail.rel_posix(fp)
                path_matched = bool(pat.search(rel)) if pat is not None else (q_low in rel.lower())
                if path_matched:
                    hits.append({"path": rel, "line": 1, "text": f"[FILE_MATCH] {rel}"})
                    if len(hits) >= max_hits:
                        return {"ok": True, "query": q, "files_scanned": files_scanned, "hits": hits}
                for idx, ln in enumerate(lines, start=1):
                    matched = bool(pat.search(ln)) if pat is not None else (q_low in ln.lower())
                    if matched:
                        hits.append({"path": rel, "line": idx, "text": ln.strip()[:160]})
                        if len(hits) >= max_hits:
                            return {"ok": True, "query": q, "files_scanned": files_scanned, "hits": hits}
                if files_scanned >= 450:
                    return {"ok": True, "query": q, "files_scanned": files_scanned, "hits": hits, "truncated_scan": True}
        return {"ok": True, "query": q, "files_scanned": files_scanned, "hits": hits}

    # --- Tool 4: Pegasus_CodeMap ---
    def code_map(self, rel_path: str) -> dict[str, Any]:
        self.tool_calls_total += 1
        try:
            p = self.jail.resolve(rel_path, must_exist=True, allow_dir=False)
        except Exception as exc:
            self.jail_blocks_total += 1
            return {"ok": False, "error": str(exc)}
        ext = p.suffix.lower()
        if ext not in CODE_MAP_SUFFIXES:
            return {"ok": False, "error": f"Unsupported file type for CodeMap: {ext}"}
        raw = p.read_text(encoding="utf-8", errors="replace")
        if len(raw) > 500_000:
            return {"ok": False, "error": "File exceeds 500 KB CodeMap bound."}
        sha = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
        try:
            if ext == ".py":
                mapped = _map_python_ast(raw)
            else:
                mapped = _map_js_lexical(raw, is_html=(ext == ".html"))
        except SyntaxError as exc:
            return {"ok": False, "error": f"SyntaxError line {exc.lineno}: {exc.msg}"}
        return {
            "ok": True,
            "path": self.jail.rel_posix(p),
            "sha256": sha,
            "total_lines": len(raw.splitlines()),
            **mapped,
        }

    # --- Tool 5: Pegasus_Monitor (Read-Only Hardware & Process Health, 0 MB VRAM) ---
    def monitor_host(self) -> dict[str, Any]:
        self.tool_calls_total += 1
        t0 = time.perf_counter()
        disk = shutil.disk_usage(str(self.root))
        disk_free_gb = round(disk.free / (1024 ** 3), 2)
        disk_total_gb = round(disk.total / (1024 ** 3), 2)

        ram_total_gb = 0.0
        ram_free_gb = 0.0
        ram_used_pct = 0.0
        cpu_count = os.cpu_count() or 1
        cpu_load_pct: float | None = None
        llama_running = False
        llama_rss_mb = 0.0
        py_rss_mb = 0.0

        # Fast zero-subprocess Windows GlobalMemoryStatusEx for exact RAM
        if os.name == "nt":
            try:
                class _MEMSTAT(ctypes.Structure):
                    _fields_ = [
                        ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_uint64), ("ullAvailPhys", ctypes.c_uint64),
                        ("ullTotalPageFile", ctypes.c_uint64), ("ullAvailPageFile", ctypes.c_uint64),
                        ("ullTotalVirtual", ctypes.c_uint64), ("ullAvailVirtual", ctypes.c_uint64),
                        ("ullAvailExtendedVirtual", ctypes.c_uint64),
                    ]
                ms = _MEMSTAT()
                ms.dwLength = ctypes.sizeof(_MEMSTAT)
                if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):
                    ram_total_gb = round(ms.ullTotalPhys / (1024 ** 3), 2)
                    ram_free_gb = round(ms.ullAvailPhys / (1024 ** 3), 2)
                    ram_used_pct = float(ms.dwMemoryLoad)
            except Exception:
                pass
            # Lightweight read-only tasklist check for llama-server (fixed hardcoded args, zero user input!)
            try:
                from symbioteos.local_security import silent_subprocess_kwargs
                tl = subprocess.run(
                    ["tasklist", "/FI", "IMAGENAME eq llama-server.exe", "/FO", "CSV", "/NH"],
                    capture_output=True, text=True, timeout=2.0, shell=False,
                    **silent_subprocess_kwargs(),
                )
                for ln in (tl.stdout or "").splitlines():
                    if "llama-server.exe" in ln.lower():
                        llama_running = True
                        m_kb = re.search(r'"([\d,]+)\s*K"', ln)
                        if m_kb:
                            llama_rss_mb = round(int(m_kb.group(1).replace(",", "")) / 1024.0, 1)
                        break
            except Exception:
                pass

        try:
            import psutil  # type: ignore
            cpu_load_pct = round(float(psutil.cpu_percent(interval=0.05)), 1)
            py_rss_mb = round(float(psutil.Process(os.getpid()).memory_info().rss) / (1024 ** 2), 1)
            if ram_total_gb <= 0:
                vm = psutil.virtual_memory()
                ram_total_gb = round(vm.total / (1024 ** 3), 2)
                ram_free_gb = round(vm.available / (1024 ** 3), 2)
                ram_used_pct = round(float(vm.percent), 1)
        except Exception:
            pass

        return {
            "ok": True,
            "cpu_cores": cpu_count,
            "cpu_load_pct": cpu_load_pct,
            "ram_free_gb": ram_free_gb,
            "ram_total_gb": ram_total_gb,
            "ram_used_pct": ram_used_pct,
            "disk_free_gb": disk_free_gb,
            "disk_total_gb": disk_total_gb,
            "llama_server_running": llama_running,
            "llama_server_rss_mb": llama_rss_mb,
            "python_rss_mb": py_rss_mb,
            "gpu_vram_used_by_monitor_mb": 0.0,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        }

    # --- Tool 6: Pegasus_ProposePatch (Human-Approval-Gated, ZERO Silent Writes!) ---
    def propose_patch(
        self,
        *,
        rel_path: str,
        old_text: str | None = None,
        new_text: str | None = None,
        new_content: str | None = None,
        expected_outcome: str = "",
        confidence: float = 0.80,
        confidence_basis: str = "",
    ) -> dict[str, Any]:
        """
        Generates a sealed, AST-validated unified diff proposal with SHA-256 pre-image lock.
        NEVER modifies disk! Requires explicit human approval via `approve_patch(proposal_id)`.
        """
        self.tool_calls_total += 1
        try:
            p = self.jail.resolve(rel_path, must_exist=False, allow_dir=False)
        except Exception as exc:
            self.jail_blocks_total += 1
            return {"ok": False, "error": str(exc)}

        existed = p.is_file()
        old_full = p.read_text(encoding="utf-8", errors="replace") if existed else ""

        if new_content is not None:
            target_full = str(new_content)
        elif old_text is not None and new_text is not None:
            if not existed:
                return {"ok": False, "error": f"Cannot replace old_text in non-existent file: {rel_path}"}
            occ = old_full.count(old_text)
            if occ == 0:
                return {"ok": False, "error": "old_text was not found verbatim in file; read exact lines first."}
            if occ > 1:
                return {"ok": False, "error": f"old_text matched {occ} times; provide more surrounding context for a unique match."}
            target_full = old_full.replace(old_text, new_text, 1)
        else:
            return {"ok": False, "error": "Provide either (old_text + new_text) or new_content."}

        ast_ok = True
        ast_err = ""
        if p.suffix.lower() == ".py":
            try:
                ast.parse(target_full)
            except SyntaxError as exc:
                ast_ok = False
                ast_err = f"SyntaxError line {exc.lineno}: {exc.msg}"

        rel_clean = self.jail.rel_posix(p)
        diff_lines = list(
            difflib.unified_diff(
                old_full.splitlines(keepends=True),
                target_full.splitlines(keepends=True),
                fromfile=f"a/{rel_clean}",
                tofile=f"b/{rel_clean}",
                n=3,
            )
        )
        diff_text = "".join(diff_lines)
        if not diff_text.strip():
            return {"ok": False, "error": "Patch produces zero changes."}

        before_sha = hashlib.sha256(old_full.encode("utf-8")).hexdigest()
        after_sha = hashlib.sha256(target_full.encode("utf-8")).hexdigest()
        pid = hashlib.sha256(f"{rel_clean}:{before_sha}:{after_sha}:{time.time()}".encode("utf-8")).hexdigest()[:12]
        added = sum(1 for ln in diff_lines if ln.startswith("+") and not ln.startswith("+++"))
        removed = sum(1 for ln in diff_lines if ln.startswith("-") and not ln.startswith("---"))

        prop = {
            "proposal_id": pid,
            "path": rel_clean,
            "existed": existed,
            "expected_outcome": str(expected_outcome or "")[:300],
            "confidence": round(max(0.0, min(1.0, float(confidence))), 3),
            "confidence_basis": str(confidence_basis or "")[:300],
            "before_sha256": before_sha,
            "after_sha256": after_sha,
            "lines_added": added,
            "lines_removed": removed,
            "ast_ok": ast_ok,
            "ast_error": ast_err,
            "status": "PENDING_HUMAN_APPROVAL",
            "diff": diff_text[:12000],
            "new_content": target_full,
            "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self.proposals[pid] = prop
        # Mirror into workspace_agent proposals if attached so Workspace tab stays unified
        if self.workspace_agent is not None and hasattr(self.workspace_agent, "proposals"):
            self.workspace_agent.proposals[pid] = {
                **prop,
                "rationale": prop["expected_outcome"],
                "status": "PENDING_APPROVAL",
                "created_at": prop["created_utc"],
            }
        return {k: v for k, v in prop.items() if k != "new_content"} | {"ok": True}

    def approve_patch(self, proposal_id: str) -> dict[str, Any]:
        prop = self.proposals.get(proposal_id)
        if not prop:
            return {"ok": False, "error": f"Proposal '{proposal_id}' not found."}
        if prop["status"] != "PENDING_HUMAN_APPROVAL":
            return {"ok": False, "error": f"Proposal already {prop['status']}."}
        if not prop["ast_ok"]:
            return {"ok": False, "error": f"Blocked by AST syntax check: {prop['ast_error']}"}
        try:
            p = self.jail.resolve(prop["path"], must_exist=False, allow_dir=False)
        except Exception as exc:
            self.jail_blocks_total += 1
            return {"ok": False, "error": str(exc)}
        cur_txt = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""
        cur_sha = hashlib.sha256(cur_txt.encode("utf-8")).hexdigest()
        if cur_sha != prop["before_sha256"]:
            prop["status"] = "STALE_CONFLICT"
            return {"ok": False, "error": "SHA-256 pre-image lock failed: file changed on disk since proposal."}
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(p.suffix + "." + uuid.uuid4().hex[:8] + ".tmp")
        try:
            tmp.write_text(prop["new_content"], encoding="utf-8")
            os.replace(tmp, p)
        finally:
            tmp.unlink(missing_ok=True)
        prop["status"] = "APPLIED"
        prop["applied_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        if self.workspace_agent is not None and proposal_id in getattr(self.workspace_agent, "proposals", {}):
            self.workspace_agent.proposals[proposal_id]["status"] = "APPLIED"
        return {
            "ok": True,
            "proposal_id": proposal_id,
            "path": prop["path"],
            "before_sha256": prop["before_sha256"][:16],
            "after_sha256": prop["after_sha256"][:16],
            "lines_added": prop["lines_added"],
            "lines_removed": prop["lines_removed"],
            "status": "APPLIED",
        }

    def reject_patch(self, proposal_id: str) -> dict[str, Any]:
        prop = self.proposals.get(proposal_id)
        if not prop:
            return {"ok": False, "error": f"Proposal '{proposal_id}' not found."}
        prop["status"] = "REJECTED"
        if self.workspace_agent is not None and proposal_id in getattr(self.workspace_agent, "proposals", {}):
            self.workspace_agent.proposals[proposal_id]["status"] = "REJECTED"
        return {"ok": True, "proposal_id": proposal_id, "status": "REJECTED"}

    def list_proposals(self) -> list[dict[str, Any]]:
        return [
            {k: v for k, v in p.items() if k != "new_content"}
            for p in reversed(list(self.proposals.values())[-24:])
        ]

    # --- Tool 7: Pegasus_SafeCheck (Strictly Allowlisted, Zero Arbitrary Shell RCE!) ---
    def safe_check(
        self,
        *,
        mode: str = "py_compile",
        path: str = "",
        target: str = "tests",
        k: str = "",
        timeout_sec: float = 20.0,
    ) -> dict[str, Any]:
        self.tool_calls_total += 1
        m = str(mode or "").strip().lower()
        t0 = time.perf_counter()

        if m == "py_compile":
            try:
                p = self.jail.resolve(path, must_exist=True, allow_dir=False)
            except Exception as exc:
                self.jail_blocks_total += 1
                return {"ok": False, "mode": "py_compile", "error": str(exc)}
            if p.suffix.lower() != ".py":
                return {"ok": False, "mode": "py_compile", "error": "py_compile accepts .py files only."}
            raw = p.read_text(encoding="utf-8", errors="replace")
            try:
                compile(raw, self.jail.rel_posix(p), "exec")
                return {
                    "ok": True,
                    "mode": "py_compile",
                    "path": self.jail.rel_posix(p),
                    "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    "output": f"Syntax OK: {self.jail.rel_posix(p)} ({len(raw.splitlines())} lines)",
                }
            except SyntaxError as exc:
                return {
                    "ok": False,
                    "mode": "py_compile",
                    "path": self.jail.rel_posix(p),
                    "error": f"SyntaxError line {exc.lineno}: {exc.msg}",
                }

        if m == "pytest":
            try:
                tp = self.jail.resolve(target or "tests", must_exist=True, allow_dir=True)
            except Exception as exc:
                self.jail_blocks_total += 1
                return {"ok": False, "mode": "pytest", "error": str(exc)}
            argv = [sys.executable, "-m", "pytest", "-q", str(tp)]
            if k:
                k_clean = str(k).strip()
                if not _SAFE_PYTEST_K_RE.fullmatch(k_clean):
                    self.jail_blocks_total += 1
                    return {"ok": False, "mode": "pytest", "error": "Unsafe characters in pytest -k filter."}
                argv.extend(["-k", k_clean])
            tout = max(3.0, min(25.0, float(timeout_sec)))
            try:
                proc = _run_contained_cpu_subprocess(argv, cwd=self.root, timeout_sec=tout)
                out = (proc.stdout + "\n" + proc.stderr).strip()[:3200]
                return {
                    "ok": proc.returncode == 0,
                    "mode": "pytest",
                    "returncode": proc.returncode,
                    "target": self.jail.rel_posix(tp),
                    "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                    "output": out,
                }
            except subprocess.TimeoutExpired:
                return {"ok": False, "mode": "pytest", "error": f"pytest timed out after {tout}s (contained by Job Object)."}

        self.jail_blocks_total += 1
        return {"ok": False, "error": f"Unsupported mode '{mode}'. Allowed read-only modes: py_compile, pytest."}

    # --- Native <organ_call> Dispatch Router ---
    def dispatch(self, tool_name: str, body: str) -> dict[str, Any] | None:
        low = str(tool_name or "").strip().lower()
        p = self._parse_payload(body)

        if low in ("pegasus_projecttree", "pegasus_project_tree", "project_tree"):
            res = self.project_tree(str(p.get("subpath", "" if "subpath" in p else p.get("raw", ""))), max_entries=int(p.get("max_entries", 120)))
            return self._wrap("Pegasus_ProjectTree", res, f"{res.get('count', 0)} files", res.get("text") or res.get("error", ""))

        if low in ("pegasus_readtext", "pegasus_read_text", "read_text"):
            if "path" in p:
                rel = str(p["path"])
                s_ln = int(p.get("start_line", 1))
                e_ln = int(p.get("end_line", s_ln + 100))
            else:
                parts = [x.strip() for x in str(p.get("raw", "")).split("|")]
                rel = parts[0] if parts else ""
                s_ln = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 1
                e_ln = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else s_ln + 100
            res = self.read_text(rel, start_line=s_ln, end_line=e_ln)
            val = f"{res.get('path')} L{res.get('start_line')}-{res.get('end_line')} ({res.get('sha256')})" if res.get("ok") else "READ_ERR"
            summ = f"File `{res.get('path')}` (SHA {res.get('sha256')}, lines {res.get('start_line')}-{res.get('end_line')}/{res.get('total_lines')}):\n{res.get('content', '')[:2600]}" if res.get("ok") else str(res.get("error"))
            return self._wrap("Pegasus_ReadText", res, val, summ)

        if low in ("pegasus_searchtext", "pegasus_search_text", "search_text"):
            q = str(p.get("query", p.get("raw", "")))
            res = self.search_text(q, subpath=str(p.get("subpath", "")), max_hits=int(p.get("max_hits", 20)), is_regex=bool(p.get("is_regex", False)))
            hits = res.get("hits", [])
            lines = "\n".join(f"{h['path']}:{h['line']} | {h['text']}" for h in hits) or "No matches found."
            return self._wrap("Pegasus_SearchText", res, f"{len(hits)} hits", f"Search `{q}` ({res.get('files_scanned', 0)} files):\n{lines}" if res.get("ok") else str(res.get("error")))

        if low in ("pegasus_codemap", "pegasus_code_map", "code_map"):
            rel = str(p.get("path", p.get("raw", "")))
            res = self.code_map(rel)
            if res.get("ok"):
                if res.get("language") == "python":
                    cls_s = ", ".join(f"{c['name']}@{c['lines'][0]}({len(c['methods'])}m)" for c in res.get("classes", [])[:12]) or "none"
                    fn_s = ", ".join(f"{f['name']}@{f['lines'][0]}" for f in res.get("functions", [])[:18]) or "none"
                    summ = f"CodeMap `{res['path']}` (SHA {res['sha256']}, {res['total_lines']} lines)\nClasses: {cls_s}\nFunctions: {fn_s}\nImports: {', '.join(res.get('imports', [])[:12])}"
                    val = f"{len(res.get('classes', []))} classes, {len(res.get('functions', []))} funcs"
                else:
                    defs = res.get("definitions", [])
                    d_s = ", ".join(f"{d['kind']} {d['name']}@{d['line']}" for d in defs[:20]) or "none"
                    summ = f"CodeMap `{res['path']}` ({res.get('language')}, {res['total_lines']} lines)\nDefinitions: {d_s}"
                    val = f"{len(defs)} defs"
            else:
                val, summ = "CODEMAP_ERR", str(res.get("error"))
            return self._wrap("Pegasus_CodeMap", res, val, summ)

        if low in ("pegasus_monitor", "host_monitor", "system_monitor"):
            res = self.monitor_host()
            val = f"RAM {res['ram_free_gb']}/{res['ram_total_gb']}GB | Disk {res['disk_free_gb']}GB | llama={'UP' if res['llama_server_running'] else 'DOWN'}"
            summ = (
                f"Host Monitor (0 MB GPU VRAM, {res['elapsed_ms']}ms): "
                f"CPU cores={res['cpu_cores']} (load={res['cpu_load_pct']}%), "
                f"RAM free={res['ram_free_gb']}/{res['ram_total_gb']} GB ({res['ram_used_pct']}% used), "
                f"Disk free={res['disk_free_gb']}/{res['disk_total_gb']} GB, "
                f"llama-server={'RUNNING' if res['llama_server_running'] else 'STOPPED'} ({res['llama_server_rss_mb']} MB RSS), "
                f"Python RSS={res['python_rss_mb']} MB."
            )
            return self._wrap("Pegasus_Monitor", res, val, summ)

        if low in ("pegasus_proposepatch", "pegasus_propose_patch", "propose_patch"):
            if "path" not in p:
                return self._wrap("Pegasus_ProposePatch", {"ok": False}, "PATCH_ERR", "JSON payload with `path` and (`old_text`+`new_text` or `new_content`) is required.")
            res = self.propose_patch(
                rel_path=str(p.get("path", "")),
                old_text=p.get("old_text"),
                new_text=p.get("new_text"),
                new_content=p.get("new_content"),
                expected_outcome=str(p.get("expected_outcome", p.get("rationale", ""))),
                confidence=float(p.get("confidence", 0.80)),
                confidence_basis=str(p.get("confidence_basis", "")),
            )
            if res.get("ok"):
                val = f"PENDING {res['proposal_id']} (+{res['lines_added']}/-{res['lines_removed']})"
                summ = (
                    f"Patch proposal `{res['proposal_id']}` queued for HUMAN APPROVAL (zero disk writes performed!). "
                    f"Target: `{res['path']}` (+{res['lines_added']}/-{res['lines_removed']}, ast_ok={res['ast_ok']}, "
                    f"before_sha={res['before_sha256'][:12]}). Expected outcome: {res['expected_outcome']}\n"
                    f"Unified diff preview:\n{res['diff'][:1400]}"
                )
            else:
                val, summ = "PATCH_ERR", str(res.get("error"))
            return self._wrap("Pegasus_ProposePatch", res, val, summ)

        if low in ("pegasus_agentsearch", "pegasus_agent_search", "agentsearch", "agent_search"):
            self.tool_calls_total += 1
            act = str(p.get("action") or p.get("op") or "").strip().lower()
            raw_q = str(p.get("raw") or "").strip()
            if not act:
                if raw_q.lower() in ("", "status", "index_status"):
                    act = "index_status"
                elif raw_q.lower() in ("metrics", "check", "index"):
                    act = raw_q.lower()
                elif "pattern" in p:
                    act = "content_search"
                elif "path" in p and ("expected_sha256" in p or "sha256" in p):
                    act = "verify_evidence"
                elif "path" in p:
                    act = "read_file"
                elif "query" in p or raw_q:
                    act = "file_search"
                else:
                    act = "index_status"
            try:
                if act in ("status", "index_status"):
                    res = self.agentsearch.index_status()
                    val = f"gen={res.get('generation')} files={res.get('files')} text={res.get('text_files')}"
                    summ = f"Pegasus AgentSearch FTS5 Index (0 MB VRAM): {val}, backend={res.get('backend')}."
                elif act in ("index", "reindex", "refresh"):
                    res = self.agentsearch.index(force=bool(p.get("force", False)))
                    val = f"gen={res.get('generation')} scanned={res.get('scanned_files')} updated={res.get('updated')} ({res.get('elapsed_ms')}ms)"
                    summ = f"Pegasus AgentSearch incremental sync complete: {val}, unchanged={res.get('unchanged')}, removed={res.get('removed')}."
                elif act in ("file_search", "files", "search"):
                    q = str(p.get("query") or raw_q)
                    res = self.agentsearch.file_search(
                        q,
                        limit=int(p.get("limit", 20)),
                        scope=p.get("scope"),
                        ext=p.get("ext"),
                        budget_ms=int(p.get("budget_ms", 1200)),
                    )
                    hits = res.get("hits", [])
                    lines = "\n".join(f"{h['path']} (score={h['score']}, match={h['match']}, {h['size']}B)" for h in hits[:20]) or "No matching files."
                    val = f"{len(hits)} files ({res.get('strategy')}, {res.get('elapsed_ms')}ms)"
                    summ = f"Pegasus AgentSearch file_search `{q}` ({val}):\n{lines}" if res.get("ok") else str(res.get("error"))
                elif act in ("content_search", "grep", "content"):
                    pat = str(p.get("pattern") or p.get("query") or raw_q)
                    res = self.agentsearch.content_search(
                        pat,
                        limit=int(p.get("limit", 15)),
                        per_file=int(p.get("per_file", 3)),
                        scope=p.get("scope"),
                        ext=p.get("ext"),
                        budget_ms=int(p.get("budget_ms", 1500)),
                        case_sensitive=bool(p.get("case_sensitive", False)),
                        fresh=bool(p.get("fresh", False)),
                        rerank_mode=str(p.get("rerank_mode", "hybrid")),
                    )
                    flist = res.get("files", [])
                    lines = []
                    for frow in flist[:12]:
                        rel_sc = f" rel={frow.get('relevance')}" if "relevance" in frow else ""
                        m0 = frow["matches"][0] if frow.get("matches") else {"line": 0, "text": ""}
                        lines.append(f"{frow['path']}:{m0['line']} [sha={str(frow.get('content_sha256', ''))[:12]}{rel_sc}] | {m0['text'][:140]}")
                    val = f"{len(flist)} files verified ({res.get('elapsed_ms')}ms)"
                    summ = (f"Pegasus AgentSearch content_search `{pat}` ({val}):\n" + ("\n".join(lines) or "No matches.")) if res.get("ok") else str(res.get("error"))
                elif act in ("read", "read_file"):
                    res = self.agentsearch.read_file(
                        str(p.get("path") or raw_q),
                        start_line=int(p.get("start_line", 1)),
                        max_lines=int(p.get("max_lines", 100)),
                        max_chars=int(p.get("max_chars", 14000)),
                    )
                    if res.get("ok"):
                        self.evidence.record_read(
                            path=res["path"],
                            sha256=str(res.get("content_sha256") or ""),
                            start_line=res["start_line"],
                            end_line=res["end_line"],
                            total_lines=res["total_lines"],
                        )
                        val = f"{res['path']} L{res['start_line']}-{res['end_line']} ({str(res.get('content_sha256', ''))[:12]})"
                        summ = f"Verified Read `{res['path']}` (SHA {str(res.get('content_sha256', ''))[:16]}, L{res['start_line']}-{res['end_line']}/{res['total_lines']}):\n{res.get('text', '')[:2800]}"
                    else:
                        val, summ = "READ_ERR", str(res.get("error"))
                elif act in ("verify", "verify_evidence", "receipt"):
                    res = self.agentsearch.verify_evidence(
                        str(p.get("path") or raw_q),
                        expected_sha256=str(p.get("expected_sha256") or p.get("sha256") or ""),
                        expected_bytes=p.get("expected_bytes"),
                    )
                    val = f"verified={res.get('verified')} sha={str(res.get('actual_sha256') or res.get('sha256') or '')[:12]}"
                    summ = f"Live-byte SHA-256 evidence check for `{res.get('path')}`: {val}."
                elif act in ("coverage", "evidence_progress"):
                    req_paths = list(p.get("paths") or p.get("required") or [])
                    res = self.agentsearch.coverage_progress(req_paths)
                    res["ok"] = True
                    val = f"complete={res.get('complete')} ({len(res.get('obligations', []))} files)"
                    summ = f"Interval-Coverage Evidence Plan: {json.dumps(res)[:1600]}"
                elif act == "check":
                    res = self.agentsearch.integrity_check()
                    val = f"integrity_ok={res.get('ok')}"
                    summ = f"AgentSearch SQLite/FTS5 integrity check: {json.dumps(res)}"
                elif act == "metrics":
                    res = self.agentsearch.metrics()
                    val = f"calls={res.get('calls')} verified={res.get('evidence_matches')}"
                    summ = f"AgentSearch content-free metrics: {json.dumps(res)}"
                else:
                    res = {"ok": False, "error": f"Unknown AgentSearch action '{act}'."}
                    val, summ = "ACTION_ERR", res["error"]
            except Exception as exc:
                res = {"ok": False, "error": str(exc)}
                val, summ = "SEARCH_ERR", str(exc)
            return self._wrap("Pegasus_AgentSearch", res, val, summ)

        if low in ("pegasus_codeintel", "pegasus_code_intel", "code_intel", "codeintel"):
            self.tool_calls_total += 1
            op = str(p.get("operation") or p.get("action") or "impact").strip().lower()
            query_sym = str(p.get("query") or p.get("symbol") or p.get("raw") or "").strip()
            rel_scope = p.get("path") or None
            res = self.code_intel.inspect(op, query_sym, path=rel_scope)
            if res.get("ok"):
                cnt = res.get("counts") or {}
                defs = res.get("definitions") or []
                refs = res.get("possible_references") or []
                imps = res.get("imports") or []
                d_txt = ", ".join(f"{d['path']}:{d['line']}({d['kind']})" for d in defs[:10]) or "none"
                r_txt = ", ".join(f"{r['path']}:{r['line']}({r['kind']})" for r in refs[:14]) or "none"
                i_txt = ", ".join(f"{i['path']}:{i['line']}" for i in imps[:8]) or "none"
                val = f"{query_sym}: {cnt.get('definitions', 0)} defs, {cnt.get('possible_references', 0)} refs, {cnt.get('imports', 0)} imports ({res.get('elapsed_ms')}ms)"
                summ = (
                    f"Pegasus CodeIntel `{op}` for `{query_sym}` across {cnt.get('files_scanned', 0)} files ({res.get('elapsed_ms')}ms, 0 MB VRAM):\n"
                    f"Definitions: {d_txt}\n"
                    f"Affected files ({len(res.get('affected_files', []))}): {', '.join(res.get('affected_files', [])[:14])}\n"
                    + (f"Possible references: {r_txt}\nImports: {i_txt}" if op == "impact" else "")
                )
            else:
                val, summ = "CODEINTEL_ERR", str(res.get("error"))
            return self._wrap("Pegasus_CodeIntel", res, val, summ)

        if low in ("pegasus_safecheck", "pegasus_safe_check", "safe_check"):
            res = self.safe_check(
                mode=str(p.get("mode", "py_compile")),
                path=str(p.get("path", p.get("raw", ""))),
                target=str(p.get("target", "tests")),
                k=str(p.get("k", "")),
                timeout_sec=float(p.get("timeout_sec", 20.0)),
            )
            val = f"{res.get('mode', 'check')}: {'PASS' if res.get('ok') else 'FAIL'}"
            summ = str(res.get("output") or res.get("error") or "Done.")[:1800]
            return self._wrap("Pegasus_SafeCheck", res, val, summ)

        return None

    @staticmethod
    def _wrap(organ_name: str, res: dict[str, Any], exact_val: str, summary: str) -> dict[str, Any]:
        return {
            "organ": organ_name,
            "verifier_status": "EXACT_VERIFIED" if res.get("ok") else "EXEC_FAIL",
            "exact_value": exact_val,
            "summary": summary,
            "agent_payload": res,
        }

    def snapshot(self) -> dict[str, Any]:
        pending = [p for p in self.proposals.values() if p.get("status") == "PENDING_HUMAN_APPROVAL"]
        return {
            "suite": "PegasusAgentToolSuite",
            "workspace_root_name": self.root.name,
            "tool_calls_total": self.tool_calls_total,
            "jail_blocks_total": self.jail_blocks_total,
            "pending_proposals_count": len(pending),
            "proposals": self.list_proposals(),
            "reading_budget_remaining": self.budget.remaining(),
            "evidence_reads_recorded": len(self.evidence.reads),
            "agentsearch_ready": True,
            "code_intel_ready": True,
            "genome": self.genome_store.snapshot(),
            "effort_advice_snapshot": {
                k: self.effort_advisor.recommend(k)
                for k in ("implementation", "verification", "inspection")
            },
        }
