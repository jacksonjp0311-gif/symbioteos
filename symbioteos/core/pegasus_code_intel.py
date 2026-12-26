"""
SymbioteOS v68.0 Core Module: Clean-Room PEGASUS Project-Wide Code Intelligence (0.0 MB VRAM)
=============================================================================================
100% pure-CPU, pure Python stdlib (ast + re + hashlib), standalone inside `symbioteos`.
Strictly zero cross-repo imports. Strictly zero AI dashes.

Provides bounded, read-only, project-wide symbol definition, possible reference,
call-syntax, and import impact graphs across Python (parsed stdlib AST) and
JavaScript/TypeScript (comment-and-string-masked lexical scan preserving exact
line/column offsets), jailed strictly through `PegasusPathJail` with TOCTOU
live-byte SHA-256 verification.
"""
from __future__ import annotations

import ast
import hashlib
import os
from pathlib import Path
import re
import time
from typing import Any

from symbioteos.core.pegasus_agent_tools import (
    PegasusPathJail,
    is_private_name,
    is_reparse_or_link,
)

SCHEMA = "symbioteos.pegasus_code_intel.v1"
MAX_FILES = 500
MAX_DIRECTORIES = 1000
MAX_ENTRIES_PER_DIRECTORY = 2000
MAX_FILE_BYTES = 300_000
MAX_TOTAL_BYTES = 8_000_000
MAX_SECONDS = 5.0
MAX_DEFINITIONS = 80
MAX_REFERENCES = 120
MAX_IMPORTS = 60

SUPPORTED_SUFFIXES = {
    ".py": "python",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".js": "javascript",
    ".jsx": "javascript",
}

IDENTIFIER_RE = re.compile(r"^[A-Za-z_$][\w$]*$")
JS_DEFINITION_RE = re.compile(
    r"(?m)^[ \t]*(?:(?:export|default|declare|async)\s+)*"
    r"(function|class|interface|type|enum|const|let|var)\s+([A-Za-z_$][\w$]*)\b"
)


def mask_javascript(source: str) -> str:
    """
    Replace comments (//, /* */) and string/template literals (', ", `) with spaces
    while preserving exact character offsets and newline positions.
    """
    chars = list(source)
    i = 0
    n = len(chars)
    state = "code"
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


def _offset_to_line_col(source: str, offset: int) -> tuple[int, int]:
    line = source.count("\n", 0, offset) + 1
    return line, offset - source.rfind("\n", 0, offset)


def _python_symbol_entries(
    source: str,
    symbol: str,
    relative: str,
    digest: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    tree = ast.parse(source, filename=relative)
    call_targets = {
        id(node.func)
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, (ast.Name, ast.Attribute))
    }
    definitions: list[dict[str, Any]] = []
    references: list[dict[str, Any]] = []
    imports: list[dict[str, Any]] = []

    class _Visitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.scope: list[str] = []

        def _add_def(self, node: ast.AST, name: str, kind: str) -> None:
            if name == symbol:
                definitions.append({
                    "path": relative,
                    "line": int(getattr(node, "lineno", 1)),
                    "column": int(getattr(node, "col_offset", 0)) + 1,
                    "name": name,
                    "qualified_name": ".".join([*self.scope, name]),
                    "kind": kind,
                    "language": "python",
                    "sha256": digest[:16],
                    "confidence": "parsed_ast",
                })

        def visit_ClassDef(self, node: ast.ClassDef) -> None:
            self._add_def(node, node.name, "class")
            self.scope.append(node.name)
            self.generic_visit(node)
            self.scope.pop()

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            self._add_def(node, node.name, "function")
            self.scope.append(node.name)
            self.generic_visit(node)
            self.scope.pop()

        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
            self._add_def(node, node.name, "async_function")
            self.scope.append(node.name)
            self.generic_visit(node)
            self.scope.pop()

        def visit_Assign(self, node: ast.Assign) -> None:
            if len(self.scope) <= 1:
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        self._add_def(target, target.id, "binding")
            self.generic_visit(node)

        def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
            if len(self.scope) <= 1 and isinstance(node.target, ast.Name):
                self._add_def(node.target, node.target.id, "binding")
            self.generic_visit(node)

        def visit_Import(self, node: ast.Import) -> None:
            for alias in node.names:
                if alias.name.split(".")[-1] == symbol or alias.asname == symbol:
                    imports.append({
                        "path": relative,
                        "line": node.lineno,
                        "column": node.col_offset + 1,
                        "language": "python",
                        "imported_name": alias.name,
                        "alias": alias.asname,
                        "sha256": digest[:16],
                        "confidence": "parsed_ast",
                    })

        def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
            for alias in node.names:
                if alias.name == symbol or alias.asname == symbol:
                    imports.append({
                        "path": relative,
                        "line": node.lineno,
                        "column": node.col_offset + 1,
                        "language": "python",
                        "module": node.module or "",
                        "imported_name": alias.name,
                        "alias": alias.asname,
                        "sha256": digest[:16],
                        "confidence": "parsed_ast",
                    })

        def visit_Name(self, node: ast.Name) -> None:
            if node.id == symbol and isinstance(node.ctx, ast.Load):
                references.append({
                    "path": relative,
                    "line": node.lineno,
                    "column": node.col_offset + 1,
                    "language": "python",
                    "kind": "call_syntax" if id(node) in call_targets else "name",
                    "sha256": digest[:16],
                    "confidence": "possible_reference",
                })

        def visit_Attribute(self, node: ast.Attribute) -> None:
            if node.attr == symbol and isinstance(node.ctx, ast.Load):
                references.append({
                    "path": relative,
                    "line": node.lineno,
                    "column": None,
                    "language": "python",
                    "kind": "call_syntax" if id(node) in call_targets else "attribute",
                    "sha256": digest[:16],
                    "confidence": "possible_reference",
                })
            self.generic_visit(node)

    _Visitor().visit(tree)
    return definitions, references, imports


def _javascript_symbol_entries(
    source: str,
    symbol: str,
    relative: str,
    digest: str,
    language: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    visible = mask_javascript(source)
    definitions: list[dict[str, Any]] = []
    references: list[dict[str, Any]] = []
    imports: list[dict[str, Any]] = []
    decl_offsets: set[int] = set()

    for m in JS_DEFINITION_RE.finditer(visible):
        if m.group(2) != symbol:
            continue
        decl_offsets.add(m.start(2))
        line, col = _offset_to_line_col(source, m.start(2))
        definitions.append({
            "path": relative,
            "line": line,
            "column": col,
            "name": symbol,
            "qualified_name": symbol,
            "kind": m.group(1),
            "language": language,
            "sha256": digest[:16],
            "confidence": "lexical_masked",
        })

    ident_pat = re.compile(r"(?<![\w$])" + re.escape(symbol) + r"(?![\w$])")
    for m in ident_pat.finditer(visible):
        if m.start() in decl_offsets:
            continue
        line, col = _offset_to_line_col(source, m.start())
        after = visible[m.end() : m.end() + 80]
        references.append({
            "path": relative,
            "line": line,
            "column": col,
            "language": language,
            "kind": "call_syntax" if re.match(r"\s*\(", after) else "identifier",
            "sha256": digest[:16],
            "confidence": "possible_reference",
        })

    for m in re.finditer(r"(?m)^\s*import\b[^;\n]*", visible):
        tok = ident_pat.search(m.group(0))
        if tok:
            line, col = _offset_to_line_col(source, m.start() + tok.start())
            imports.append({
                "path": relative,
                "line": line,
                "column": col,
                "language": language,
                "imported_name": symbol,
                "sha256": digest[:16],
                "confidence": "lexical_masked",
            })

    return definitions, references, imports


class PegasusCodeIntelligence:
    """Project-wide read-only Python AST + masked JS/TS symbol & impact analyzer (0.0 MB VRAM)."""

    def __init__(self, workspace_root: Path) -> None:
        self.jail = PegasusPathJail(workspace_root)
        self.root = self.jail.root

    def _iter_candidates(
        self,
        rel_path: str | None,
        deadline: float,
        reasons: set[str],
    ):
        if rel_path:
            resolved = self.jail.resolve(rel_path, must_exist=True, allow_dir=True, allow_root=True)
            if resolved.is_file():
                if resolved.suffix.lower() not in SUPPORTED_SUFFIXES:
                    raise ValueError(f"Unsupported source extension: {resolved.suffix}")
                yield self.jail.rel_posix(resolved), resolved
                return
            base_walk = resolved
        else:
            base_walk = self.root

        directories = 0
        for dirpath, dirnames, filenames in os.walk(base_walk, followlinks=False):
            if time.monotonic() > deadline:
                reasons.add("time_limit")
                return
            directories += 1
            if directories > MAX_DIRECTORIES:
                reasons.add("directory_limit")
                return
            dp = Path(dirpath)
            if is_reparse_or_link(dp):
                dirnames[:] = []
                continue
            if len(dirnames) > MAX_ENTRIES_PER_DIRECTORY or len(filenames) > MAX_ENTRIES_PER_DIRECTORY:
                reasons.add("directory_entry_limit")
            dirnames[:] = [
                d
                for d in sorted(dirnames[:MAX_ENTRIES_PER_DIRECTORY])
                if not is_private_name(d) and not is_reparse_or_link(dp / d)
            ]
            for fn in sorted(filenames[:MAX_ENTRIES_PER_DIRECTORY]):
                if time.monotonic() > deadline:
                    reasons.add("time_limit")
                    return
                if is_private_name(fn) or Path(fn).suffix.lower() not in SUPPORTED_SUFFIXES:
                    continue
                cand = dp / fn
                if is_reparse_or_link(cand):
                    continue
                rel = cand.relative_to(self.root).as_posix()
                try:
                    resolved = self.jail.resolve(rel, must_exist=True, allow_dir=False)
                    yield rel, resolved
                except (PermissionError, FileNotFoundError, OSError):
                    continue

    def inspect(
        self,
        operation: str,
        query: str,
        *,
        path: str | None = None,
    ) -> dict[str, Any]:
        """Run bounded project-wide `symbols` or `impact` analysis (never executes target code)."""
        t0 = time.perf_counter()
        op = str(operation or "impact").strip().lower()
        if op not in ("symbols", "impact"):
            return {"ok": False, "error": "operation must be 'symbols' or 'impact'."}
        sym = str(query or "").strip()
        if not sym or len(sym) > 128 or not IDENTIFIER_RE.fullmatch(sym):
            return {"ok": False, "error": "Provide one exact code identifier up to 128 characters."}

        deadline = time.monotonic() + MAX_SECONDS
        definitions: list[dict[str, Any]] = []
        references: list[dict[str, Any]] = []
        imports: list[dict[str, Any]] = []
        counts = {
            "definitions": 0,
            "possible_references": 0,
            "imports": 0,
            "files_scanned": 0,
            "files_skipped": 0,
            "bytes_scanned": 0,
        }
        reasons: set[str] = set()

        try:
            cand_iter = list(self._iter_candidates(path, deadline, reasons))
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

        for relative, candidate in cand_iter:
            if counts["files_scanned"] >= MAX_FILES:
                reasons.add("file_limit")
                break
            if time.monotonic() > deadline:
                reasons.add("time_limit")
                break
            counts["files_scanned"] += 1
            try:
                before = candidate.stat()
                size = int(before.st_size)
                if size > MAX_FILE_BYTES or counts["bytes_scanned"] + size > MAX_TOTAL_BYTES:
                    counts["files_skipped"] += 1
                    reasons.add("size_limit")
                    continue
                with candidate.open("rb") as fh:
                    raw = fh.read(size)
                counts["bytes_scanned"] += len(raw)
                after = candidate.stat()
                if len(raw) != size or after.st_size != size or after.st_mtime_ns != before.st_mtime_ns:
                    counts["files_skipped"] += 1
                    reasons.add("changed_during_scan")
                    continue
                if b"\x00" in raw:
                    counts["files_skipped"] += 1
                    reasons.add("binary_file")
                    continue
                source = raw.decode("utf-8")
                digest = hashlib.sha256(raw).hexdigest()
                lang = SUPPORTED_SUFFIXES[candidate.suffix.lower()]
                if lang == "python":
                    found = _python_symbol_entries(source, sym, relative, digest)
                else:
                    found = _javascript_symbol_entries(source, sym, relative, digest, lang)
            except (OSError, UnicodeError, SyntaxError):
                counts["files_skipped"] += 1
                reasons.add("unreadable_or_unparseable")
                continue

            for bucket, items, key, maximum in (
                (definitions, found[0], "definitions", MAX_DEFINITIONS),
                (references, found[1], "possible_references", MAX_REFERENCES),
                (imports, found[2], "imports", MAX_IMPORTS),
            ):
                counts[key] += len(items)
                if len(bucket) < maximum:
                    bucket.extend(items[: maximum - len(bucket)])
                if counts[key] > maximum:
                    reasons.add("result_limit")

        affected_files = sorted(
            {r["path"] for r in definitions}
            | ({r["path"] for r in references} | {r["path"] for r in imports} if op == "impact" else set())
        )
        out: dict[str, Any] = {
            "ok": True,
            "schema": SCHEMA,
            "operation": op,
            "query": sym,
            "scope": path or "workspace",
            "definitions": definitions,
            "affected_files": affected_files,
            "counts": counts,
            "truncated": bool(reasons),
            "limit_reasons": sorted(reasons),
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "gpu_vram_mb": 0.0,
        }
        if op == "impact":
            out["possible_references"] = references
            out["imports"] = imports
        return out
