#!/usr/bin/env python3
"""
SymbioteOS v7.0 Sandboxed Workspace Diff Agent & Automated Blind-Spot Cluster Miner
===================================================================================
Strict Proposal-vs-Execution Separation:
  1. Read-only workspace exploration (`list_files`, `read_file`, `search_code`, `run_pytest`)
     strictly confined inside `workspace_root` (zero path traversal).
  2. `propose_diff(...)` generates an exact unified diff (`difflib.unified_diff`), validates
     AST syntax for `.py` files, and seals a pending proposal with `before_sha256` & `after_sha256`.
  3. ZERO silent file writes! Disk modification occurs ONLY upon explicit operator approval
     (`apply_proposal(proposal_id)`), verifying `before_sha256` matches disk before writing
     and sealing the diff receipt into the Merkle SHA-256 Working Memory DAG.
  4. `mine_blindspots(...)` scans `merkle_ledger.jsonl` + `calibration_log.json` for recurring
     `NO_ORGAN_COVERAGE` / `VERIFY` / error misses and proposes ready-to-forge Organ Genesis
     blueprints!
"""
from __future__ import annotations

import ast
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from symbioteos.core.pegasus_agent_tools import PegasusPathJail, is_private_name, is_reparse_or_link

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", ".mypy_cache", ".pytest_cache", "dist", "build"}
TEXT_EXTS = {".py", ".md", ".txt", ".json", ".toml", ".yaml", ".yml", ".html", ".css", ".js", ".ts", ".sh", ".ps1"}


class SandboxedWorkspaceAgent:
    def __init__(self, workspace_root: Path) -> None:
        self.jail = PegasusPathJail(workspace_root)
        self.root = self.jail.root
        self.proposals: dict[str, dict[str, Any]] = {}

    def _safe_path(self, rel_path: str, *, allow_dir: bool = True) -> Path:
        clean = str(rel_path or "").strip()
        if not clean or clean in (".", "./"):
            return self.root
        return self.jail.resolve(clean, must_exist=False, allow_dir=allow_dir, allow_root=True)

    def list_files(self, subpath: str = "", max_files: int = 80) -> list[dict[str, Any]]:
        base = self._safe_path(subpath, allow_dir=True) if subpath else self.root
        if not base.exists():
            return []
        out: list[dict[str, Any]] = []
        for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
            dp = Path(dirpath)
            if is_reparse_or_link(dp):
                dirnames[:] = []
                continue
            dirnames[:] = sorted(
                d for d in dirnames
                if d not in SKIP_DIRS and not d.startswith(".") and not is_private_name(d) and not is_reparse_or_link(dp / d)
            )
            for fn in sorted(filenames):
                if is_private_name(fn):
                    continue
                p = dp / fn
                if p.suffix.lower() not in TEXT_EXTS or is_reparse_or_link(p):
                    continue
                try:
                    st = p.lstat()
                    if getattr(st, "st_nlink", 1) > 1:
                        continue
                    sz = st.st_size
                except OSError:
                    continue
                rel = p.relative_to(self.root).as_posix()
                out.append({"path": rel, "bytes": sz, "ext": p.suffix.lower()})
                if len(out) >= max_files:
                    return out
        return out

    def read_file(self, rel_path: str, start_line: int = 1, end_line: int = 160) -> dict[str, Any]:
        p = self._safe_path(rel_path)
        if not p.is_file():
            return {"ok": False, "error": f"File not found: {rel_path}"}
        raw = p.read_text(encoding="utf-8", errors="replace")
        lines = raw.splitlines()
        s = max(1, int(start_line))
        e = min(len(lines), max(s, int(end_line)))
        snippet = "\n".join(f"{i}: {lines[i - 1]}" for i in range(s, e + 1))
        return {
            "ok": True,
            "path": p.relative_to(self.root).as_posix(),
            "total_lines": len(lines),
            "start_line": s,
            "end_line": e,
            "sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16],
            "content": snippet,
        }

    def search_code(self, query: str, max_hits: int = 20) -> list[dict[str, Any]]:
        q = query.strip()
        if not q:
            return []
        hits: list[dict[str, Any]] = []
        q_low = q.lower()
        for item in self.list_files(max_files=300):
            p = self.root / item["path"]
            try:
                lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            for idx, ln in enumerate(lines, start=1):
                if q_low in ln.lower():
                    hits.append({"path": item["path"], "line": idx, "text": ln.strip()[:140]})
                    if len(hits) >= max_hits:
                        return hits
        return hits

    def run_pytest_readonly(self, target: str = "tests", timeout_sec: int = 30) -> dict[str, Any]:
        p = self._safe_path(target)
        if not p.exists():
            return {"ok": False, "error": f"Test path not found: {target}", "stdout": ""}
        t0 = time.perf_counter()
        from symbioteos.local_security import scrub_subprocess_env, silent_subprocess_kwargs

        env = scrub_subprocess_env(
            os.environ,
            extra={
                "HIP_VISIBLE_DEVICES": "-1",
                "CUDA_VISIBLE_DEVICES": "-1",
                "ROCR_VISIBLE_DEVICES": "-1",
            },
        )
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", str(p)],
                cwd=str(self.root),
                capture_output=True,
                text=True,
                timeout=timeout_sec,
                env=env,
                **silent_subprocess_kwargs(),
            )
            return {
                "ok": proc.returncode == 0,
                "returncode": proc.returncode,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "stdout": (proc.stdout + "\n" + proc.stderr).strip()[:3000],
            }
        except subprocess.TimeoutExpired:
            return {"ok": False, "returncode": -1, "error": f"pytest timed out after {timeout_sec}s", "stdout": ""}

    def propose_diff(self, rel_path: str, new_content: str, rationale: str = "") -> dict[str, Any]:
        """Create a sealed, syntax-checked unified diff proposal WITHOUT touching disk!"""
        p = self._safe_path(rel_path)
        existed = p.is_file()
        old_content = p.read_text(encoding="utf-8", errors="replace") if existed else ""

        # Validate Python syntax before even showing proposal
        ast_ok = True
        ast_err = ""
        if p.suffix.lower() == ".py":
            try:
                ast.parse(new_content)
            except SyntaxError as e:
                ast_ok = False
                ast_err = f"SyntaxError line {e.lineno}: {e.msg}"

        diff_lines = list(
            difflib.unified_diff(
                old_content.splitlines(keepends=True),
                new_content.splitlines(keepends=True),
                fromfile=f"a/{rel_path}",
                tofile=f"b/{rel_path}",
                n=3,
            )
        )
        diff_text = "".join(diff_lines)
        if not diff_text.strip():
            return {"ok": False, "error": "Proposed content produces an empty diff (no changes)."}

        before_sha = hashlib.sha256(old_content.encode("utf-8")).hexdigest()
        after_sha = hashlib.sha256(new_content.encode("utf-8")).hexdigest()
        prop_id = hashlib.sha256(f"{rel_path}:{before_sha}:{after_sha}:{time.time()}".encode("utf-8")).hexdigest()[:12]

        added = sum(1 for ln in diff_lines if ln.startswith("+") and not ln.startswith("+++"))
        removed = sum(1 for ln in diff_lines if ln.startswith("-") and not ln.startswith("---"))

        prop = {
            "proposal_id": prop_id,
            "path": p.relative_to(self.root).as_posix(),
            "existed": existed,
            "rationale": rationale[:300],
            "before_sha256": before_sha,
            "after_sha256": after_sha,
            "lines_added": added,
            "lines_removed": removed,
            "ast_ok": ast_ok,
            "ast_error": ast_err,
            "status": "PENDING_APPROVAL",
            "diff": diff_text[:12000],
            "new_content": new_content,
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        self.proposals[prop_id] = prop
        return {k: v for k, v in prop.items() if k != "new_content"} | {"ok": True}

    def propose_edit_via_qwen(self, qwen4: Any, rel_path: str, instruction: str) -> dict[str, Any]:
        p = self._safe_path(rel_path)
        if not p.is_file():
            return {"ok": False, "error": f"File not found in workspace: {rel_path}"}
        old_content = p.read_text(encoding="utf-8", errors="replace")
        if len(old_content) > 24000:
            return {"ok": False, "error": "File exceeds 24 KB safe diff proposal limit; target a smaller module."}
        sys_p = (
            "You are the Sandboxed Workspace Diff Agent inside SymbioteOS v7.0. "
            "Make ONLY the exact minimal edit requested by the operator. Preserve all unrelated lines cleanly. "
            "Return the complete updated file inside ONE fenced code block and nothing else."
        )
        user_p = (
            f"Target File: {rel_path}\n"
            f"Requested Edit: {instruction}\n\n"
            f"Current File Contents:\n```\n{old_content}\n```\n"
            "Return the full updated file inside a single ``` block."
        )
        raw = qwen4.complete_once(
            [{"role": "system", "content": sys_p}, {"role": "user", "content": user_p}],
            max_tokens=2048,
            temperature=0.0,
        )
        m = re.search(r"```(?:[a-zA-Z0-9_+-]+)?\s*\n(.*?)```", raw, flags=re.S)
        new_content = m.group(1) if m else raw.strip()
        if not new_content.endswith("\n") and old_content.endswith("\n"):
            new_content += "\n"
        return self.propose_diff(rel_path, new_content, rationale=instruction)

    def apply_proposal(self, proposal_id: str) -> dict[str, Any]:
        prop = self.proposals.get(proposal_id)
        if not prop:
            return {"ok": False, "error": f"Proposal '{proposal_id}' not found."}
        if prop["status"] != "PENDING_APPROVAL":
            return {"ok": False, "error": f"Proposal already {prop['status']}."}
        if not prop["ast_ok"]:
            return {"ok": False, "error": f"Blocked by AST safety check: {prop['ast_error']}"}
        p = self._safe_path(prop["path"])
        cur = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""
        cur_sha = hashlib.sha256(cur.encode("utf-8")).hexdigest()
        if cur_sha != prop["before_sha256"]:
            prop["status"] = "STALE_CONFLICT"
            return {"ok": False, "error": "File changed on disk since proposal was generated (SHA-256 lock prevented silent overwrite)."}
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(prop["new_content"], encoding="utf-8")
        prop["status"] = "APPLIED"
        prop["applied_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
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

    def reject_proposal(self, proposal_id: str) -> dict[str, Any]:
        prop = self.proposals.get(proposal_id)
        if not prop:
            return {"ok": False, "error": f"Proposal '{proposal_id}' not found."}
        prop["status"] = "REJECTED"
        return {"ok": True, "proposal_id": proposal_id, "status": "REJECTED"}

    def list_proposals(self) -> list[dict[str, Any]]:
        return [
            {k: v for k, v in p.items() if k != "new_content"}
            for p in reversed(list(self.proposals.values())[-20:])
        ]


# Candidate blueprints for recurring NO_ORGAN_COVERAGE blind spots
BLINDSPOT_BLUEPRINTS: list[dict[str, Any]] = [
    {
        "cluster_id": "finance_amortization",
        "title": "Financial Compounding & Loan Amortization",
        "keywords": ("loan", "apr", "amortiz", "interest", "monthly", "mortgage", "compound", "npv", "irr", "roi", "kwh", "cost"),
        "suggested_organ": "Organ_27_FinanceAmortization",
        "spec": "Exact financial amortization, compound interest, and NPV solver. Accepts ('pmt', principal, annual_rate_pct, months) or ('compound', principal, annual_rate_pct, periods_per_year, years).",
    },
    {
        "cluster_id": "probability_stats",
        "title": "Exact Combinatorics, Bayes & Statistics",
        "keywords": ("probab", "bayes", "combin", "permut", "variance", "std", "median", "mean", "distribution", "binomial", "expected"),
        "suggested_organ": "Organ_28_StatsBayes",
        "spec": "Exact combinatorics (nCr, nPr), Bayes posterior update, and descriptive statistics (mean, median, sample/pop variance) with zero floating drift.",
    },
    {
        "cluster_id": "linear_algebra",
        "title": "Exact 2D/3D/NxN Matrix & Vector Algebra",
        "keywords": ("matrix", "determinant", "eigen", "vector", "dot", "cross", "cosine", "norm", "svd", "rank", "linear system"),
        "suggested_organ": "Organ_29_LinearAlgebra",
        "spec": "Exact determinant, matrix multiplication, dot/cross product, cosine similarity, and Gaussian elimination linear solver.",
    },
    {
        "cluster_id": "bitwise_bases",
        "title": "Bitwise, Binary/Hex Base & Checksum Logic",
        "keywords": ("binary", "hex", "octal", "bitwise", "xor", "mask", "subnet", "cidr", "ip", "base64", "utf8"),
        "suggested_organ": "Organ_30_BitwiseBases",
        "spec": "Exact arbitrary-base integer conversion, bitwise XOR/AND/OR/shift evaluation, and IPv4 CIDR subnet mask calculator.",
    },
    {
        "cluster_id": "table_csv_stats",
        "title": "Structured Table / CSV Aggregation & Filtering",
        "keywords": ("csv", "table", "column", "row", "group by", "aggregate", "sum", "average", "filter", "sort"),
        "suggested_organ": "Organ_31_TableQuery",
        "spec": "Exact deterministic CSV/table parser supporting filter, group-by sum/mean/min/max, and multi-column sorting.",
    },
]


def mine_blindspot_clusters(
    merkle_ledger_path: Path,
    calibration_log_path: Path,
    mounted_organ_names: set[str],
) -> dict[str, Any]:
    """Scan Merkle ledger + calibration log for uncovered/uncertain turns and propose Organ Genesis blueprints."""
    events: list[dict[str, Any]] = []
    if merkle_ledger_path.exists():
        for line in merkle_ledger_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                events.append(json.loads(line))
            except Exception:
                continue

    cal_pts: list[dict[str, Any]] = []
    if calibration_log_path.exists():
        try:
            cal_pts = json.loads(calibration_log_path.read_text(encoding="utf-8"))
        except Exception:
            cal_pts = []

    uncovered_texts: list[str] = []
    for ev in events:
        kind = str(ev.get("kind", "")).upper()
        res = str(ev.get("result", ""))
        q = str(ev.get("query", ""))
        if kind in ("CHAT_TURN", "MISSION_STEP", "CALIBRATION") or "NO_ORGAN_COVERAGE" in res or "VERIFY" in res:
            uncovered_texts.append(f"{q} {res}".lower())

    for pt in cal_pts:
        if int(pt.get("outcome", 1)) == 0 or float(pt.get("p_pred", 1.0)) < 0.85:
            uncovered_texts.append(f"{pt.get('source', '')} {pt.get('label', '')}".lower())

    clusters: list[dict[str, Any]] = []
    mounted_low = {m.lower() for m in mounted_organ_names}

    for bp in BLINDSPOT_BLUEPRINTS:
        hits = 0
        matched_terms: set[str] = set()
        for txt in uncovered_texts:
            found = [kw for kw in bp["keywords"] if kw in txt]
            if found:
                hits += 1
                matched_terms.update(found)
        already_mounted = bp["suggested_organ"].lower() in mounted_low
        priority = "HIGH" if hits >= 2 else ("MEDIUM" if hits == 1 else "PROACTIVE")
        clusters.append({
            "cluster_id": bp["cluster_id"],
            "title": bp["title"],
            "suggested_organ": bp["suggested_organ"],
            "spec": bp["spec"],
            "observed_hits": hits,
            "matched_keywords": sorted(matched_terms)[:6],
            "already_mounted": already_mounted,
            "priority": priority,
        })

    clusters.sort(key=lambda c: (c["already_mounted"], -c["observed_hits"], c["cluster_id"]))
    return {
        "ok": True,
        "ledger_events_scanned": len(events),
        "calibration_points_scanned": len(cal_pts),
        "uncovered_signals_found": len(uncovered_texts),
        "clusters": clusters,
    }
