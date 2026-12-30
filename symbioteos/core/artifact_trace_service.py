"""
SymbioteOS v98.0 Core Module: Google ADK/A2A ArtifactService & Public Trace Ledger
===================================================================================
Pure-CPU (0.0 MB GPU VRAM), stdlib-only persistence and observability layer
implementing Google ADK (`ArtifactService`, OpenTelemetry-style span trees)
and Google A2A (`AgentCard`, `Task`, `Artifact`, `Part`) patterns natively
inside SymbioteOS:

  1. Versioned `ArtifactService`:
       Stores heavy structured payloads (`plan`, `evidence`, `critique`,
       `walkthrough`, `trace_export`, `code_diff`) outside raw LLM chat
       context with SHA-256 sealing, version counters, and compact LLM
       pointer handles so recursive agents never overflow context windows.
  2. Hierarchical `TraceRecorder` & Public Trace Sanitizer:
       Records parent-child execution spans (`depth`, `agent_role`,
       `workflow_kind`, `state_delta`, `organ_calls`, `backtrack_reason`,
       `latency_ms`) and exports path-sanitized public JSON/Markdown traces
       for reproducible offline study.
  3. Canonical A2A `AgentCard` Builder (`/.well-known/agent-card.json`):
       Publishes SymbioteOS's 5 bounded specialist agents, read-only vs
       human-approval-gated skills, and zero-trust guarantees.

Strictly 0.0 MB GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
from pathlib import Path
from typing import Any


_ALLOWED_ARTIFACT_KINDS = frozenset({
    "plan",
    "evidence",
    "critique",
    "walkthrough",
    "trace_export",
    "code_diff",
    "phasepkt",
    "kv_crystal",
})

_SAFE_ID_RE = re.compile(r"[^A-Za-z0-9_.-]+")
_WIN_USER_PATH_RE = re.compile(r"[A-Za-z]:\\Users\\[^\\\s\"'`]+", re.IGNORECASE)
_POSIX_USER_PATH_RE = re.compile(r"/(?:Users|home)/[^/\s\"'`]+")
_CRYSTAL_ABS_PATH_RE = re.compile(
    r"(?:[A-Za-z]:\\[^\s\"'`]+|/(?:Users|home|var|tmp|opt)/[^\s\"'`]+)\.(?:phasepkt|slot\.bin)\b",
    re.IGNORECASE,
)


def sanitize_public_text(text: str) -> str:
    """Strip local OS user paths, crystal paths, and tokens so exported public traces leak zero personal paths."""
    s = str(text or "")
    s = _CRYSTAL_ABS_PATH_RE.sub("<HIPPOCAMPUS_CRYSTAL>", s)
    s = _WIN_USER_PATH_RE.sub("<USER_HOME>", s)
    s = _POSIX_USER_PATH_RE.sub("<USER_HOME>", s)
    s = re.sub(r"\b(?:ghp|gho|hf)_[A-Za-z0-9]{16,}\b", "<REDACTED_TOKEN>", s)
    return s


def sanitize_public_obj(obj: Any) -> Any:
    """Recursively sanitize nested dicts/lists/strings for public trace export."""
    if isinstance(obj, str):
        return sanitize_public_text(obj)
    if isinstance(obj, list):
        return [sanitize_public_obj(v) for v in obj]
    if isinstance(obj, dict):
        return {str(k): sanitize_public_obj(v) for k, v in obj.items()}
    return obj


def _default_artifact_root() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".symbioteos"))) / "SymbioteOS" / "artifacts"
    return base


def _clean_slug(raw: str, fallback: str = "default", max_len: int = 48) -> str:
    s = _SAFE_ID_RE.sub("_", str(raw or "").strip()).strip("._-")
    return (s[:max_len] or fallback)


def _sha256_canonical(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class ArtifactService:
    """
    Google ADK-inspired Versioned ArtifactStore (0.0 MB GPU VRAM).
    Keeps heavy plans, organ receipts, critiques, and walkthroughs out of raw
    prompt history while sealing every version with SHA-256 provenance.
    """

    def __init__(self, root_dir: Path | None = None, *, max_in_memory: int = 200) -> None:
        self.root_dir = Path(root_dir) if root_dir is not None else _default_artifact_root()
        self.max_in_memory = max(32, int(max_in_memory))
        self._lock = threading.RLock()
        self._index: dict[str, dict[str, Any]] = {}
        self._order: list[str] = []
        self._versions: dict[tuple[str, str, str], int] = {}
        self._load_recent()

    def _load_recent(self) -> None:
        idx_file = self.root_dir / "index.json"
        if not idx_file.is_file():
            return
        try:
            raw = json.loads(idx_file.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                items = raw.get("artifacts") or []
                for meta in items[-self.max_in_memory:]:
                    if isinstance(meta, dict) and meta.get("artifact_id"):
                        aid = str(meta["artifact_id"])
                        self._index[aid] = meta
                        self._order.append(aid)
                        vkey = (str(meta.get("session_id", "default")), str(meta.get("kind", "plan")), str(meta.get("title_slug", "item")))
                        self._versions[vkey] = max(self._versions.get(vkey, 0), int(meta.get("version", 1)))
        except Exception:
            pass

    def _persist_index(self) -> None:
        try:
            self.root_dir.mkdir(parents=True, exist_ok=True)
            idx_file = self.root_dir / "index.json"
            payload = {
                "schema": "symbioteos.artifact_index.v1",
                "updated_ts": round(time.time(), 3),
                "artifacts": [self._index[aid] for aid in self._order[-self.max_in_memory:] if aid in self._index],
            }
            idx_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception:
            pass

    def save_artifact(
        self,
        *,
        session_id: str,
        kind: str,
        title: str,
        content: Any,
        metadata: dict[str, Any] | None = None,
        parent_artifact_id: str | None = None,
        requires_approval: bool = False,
        run_id: str = "",
    ) -> dict[str, Any]:
        k = str(kind or "plan").strip().lower()
        if k not in _ALLOWED_ARTIFACT_KINDS:
            k = "evidence"
        sid = _clean_slug(session_id, "default", 40)
        tslug = _clean_slug(title, k, 40)
        with self._lock:
            vkey = (sid, k, tslug)
            ver = self._versions.get(vkey, 0) + 1
            self._versions[vkey] = ver

            body_obj = content if isinstance(content, (dict, list)) else {"text": str(content or "")}
            sha_full = _sha256_canonical({"kind": k, "title": title, "version": ver, "content": body_obj})
            aid = f"art_{k}_{sha_full[:12]}_v{ver}"

            if isinstance(content, str):
                one_line = " ".join(content.strip().splitlines()[:2])[:180]
            elif isinstance(content, dict):
                one_line = str(content.get("summary") or content.get("goal") or content.get("verdict") or json.dumps(content, default=str))[:180]
            else:
                one_line = json.dumps(content, default=str)[:180]

            record = {
                "schema": "symbioteos.a2a.artifact.v1",
                "artifact_id": aid,
                "session_id": sid,
                "run_id": str(run_id or ""),
                "kind": k,
                "title": str(title or k)[:120],
                "title_slug": tslug,
                "version": ver,
                "sha256": sha_full,
                "sha16": sha_full[:16],
                "created_ts": round(time.time(), 3),
                "parent_artifact_id": parent_artifact_id,
                "requires_approval": bool(requires_approval),
                "approval_state": "PENDING" if requires_approval else "AUTO_VERIFIED",
                "summary_1line": one_line,
                "metadata": dict(metadata or {}),
                "parts": [
                    {
                        "type": "data" if isinstance(content, (dict, list)) else "text",
                        "mime_type": "application/json" if isinstance(content, (dict, list)) else "text/markdown",
                        "content": body_obj,
                    }
                ],
            }
            raw_bytes = json.dumps(record, indent=2, default=str).encode("utf-8")
            record["bytes"] = len(raw_bytes)

            try:
                sdir = self.root_dir / sid
                sdir.mkdir(parents=True, exist_ok=True)
                (sdir / f"{aid}.json").write_bytes(raw_bytes)
            except Exception:
                pass

            meta_entry = {k2: v2 for k2, v2 in record.items() if k2 != "parts"}
            self._index[aid] = meta_entry
            if aid not in self._order:
                self._order.append(aid)
            if len(self._order) > self.max_in_memory:
                drop = self._order.pop(0)
                self._index.pop(drop, None)
            self._persist_index()
            return record

    def get_artifact(self, artifact_id: str) -> dict[str, Any] | None:
        aid = _clean_slug(artifact_id, "", 80)
        if not aid:
            return None
        with self._lock:
            meta = self._index.get(aid)
            if meta:
                sid = str(meta.get("session_id", "default"))
                fp = self.root_dir / sid / f"{aid}.json"
                if fp.is_file():
                    try:
                        return json.loads(fp.read_text(encoding="utf-8"))
                    except Exception:
                        pass
                return dict(meta)
        return None

    def set_approval_state(self, artifact_id: str, state: str) -> dict[str, Any] | None:
        st = str(state or "").strip().upper()
        if st not in ("APPROVED", "REJECTED", "PENDING", "AUTO_VERIFIED"):
            return None
        with self._lock:
            art = self.get_artifact(artifact_id)
            if not art:
                return None
            art["approval_state"] = st
            art["approved_ts"] = round(time.time(), 3)
            sid = str(art.get("session_id", "default"))
            try:
                fp = self.root_dir / sid / f"{art['artifact_id']}.json"
                fp.parent.mkdir(parents=True, exist_ok=True)
                fp.write_text(json.dumps(art, indent=2, default=str), encoding="utf-8")
            except Exception:
                pass
            if art["artifact_id"] in self._index:
                self._index[art["artifact_id"]]["approval_state"] = st
                self._persist_index()
            return art

    def list_artifacts(self, *, session_id: str | None = None, run_id: str | None = None, limit: int = 30) -> list[dict[str, Any]]:
        with self._lock:
            items = [self._index[aid] for aid in reversed(self._order) if aid in self._index]
        if session_id:
            sid = _clean_slug(session_id, "default", 40)
            items = [m for m in items if m.get("session_id") == sid]
        if run_id:
            items = [m for m in items if m.get("run_id") == str(run_id)]
        return items[:max(1, min(100, int(limit)))]

    def compact_pointer(self, artifact_id: str) -> str:
        with self._lock:
            meta = self._index.get(str(artifact_id))
        if not meta:
            return f"[ARTIFACT:{artifact_id} missing]"
        return (
            f"[ARTIFACT:{meta['kind']} id={meta['artifact_id']} v{meta['version']} sha={meta['sha16']}] "
            f"{meta['title']}: {meta['summary_1line'][:120]}"
        )


class TraceRecorder:
    """
    OpenTelemetry-style Hierarchical Recursive Execution Trace Ledger (0.0 MB GPU VRAM).
    Records parent-child spans across Planner -> Parallel Verifier -> Recursive Solver ->
    Hostile Critic -> Synthesizer and exports sanitized public traces for offline study.
    """

    def __init__(self, root_dir: Path | None = None, *, max_traces: int = 60) -> None:
        self.root_dir = (Path(root_dir) if root_dir is not None else _default_artifact_root()) / "traces"
        self.max_traces = max(12, int(max_traces))
        self._lock = threading.RLock()
        self._traces: dict[str, dict[str, Any]] = {}
        self._order: list[str] = []
        self._load_recent()

    def _load_recent(self) -> None:
        if not self.root_dir.is_dir():
            return
        try:
            files = sorted(self.root_dir.glob("trace_*.json"), key=lambda p: p.stat().st_mtime)
            for fp in files[-self.max_traces:]:
                data = json.loads(fp.read_text(encoding="utf-8"))
                tid = str(data.get("trace_id") or "")
                if tid:
                    self._traces[tid] = data
                    self._order.append(tid)
        except Exception:
            pass

    def start_trace(self, *, goal: str, session_id: str = "default", mode: str = "recursive") -> dict[str, Any]:
        ts = time.time()
        tid = "trace_" + hashlib.sha256(f"{goal}:{ts}:{session_id}".encode("utf-8")).hexdigest()[:14]
        rec = {
            "schema": "symbioteos.adk.trace.v1",
            "trace_id": tid,
            "session_id": _clean_slug(session_id, "default", 40),
            "mode": str(mode or "recursive"),
            "goal": str(goal or "")[:600],
            "started_ts": round(ts, 3),
            "finished_ts": None,
            "duration_ms": 0.0,
            "status": "RUNNING",
            "max_depth_reached": 0,
            "backtracks_total": 0,
            "artifact_ids": [],
            "spans": [],
            "gpu_vram_mb": 0.0,
        }
        with self._lock:
            self._traces[tid] = rec
            self._order.append(tid)
            if len(self._order) > self.max_traces:
                old = self._order.pop(0)
                self._traces.pop(old, None)
        return rec

    def record_span(
        self,
        trace_id: str,
        *,
        parent_span_id: str | None,
        depth: int,
        agent_role: str,
        workflow_kind: str,
        title: str,
        status: str,
        duration_ms: float = 0.0,
        organ_calls: list[str] | None = None,
        artifact_refs: list[str] | None = None,
        state_delta: dict[str, Any] | None = None,
        verdict: str = "",
        backtrack_reason: str = "",
        tokens_est: int = 0,
    ) -> dict[str, Any]:
        with self._lock:
            tr = self._traces.get(trace_id)
            if tr is None:
                return {}
            idx = len(tr["spans"]) + 1
            sid = f"sp_{idx:02d}_d{int(depth)}_{_clean_slug(agent_role, 'ag', 14)}"
            span = {
                "span_id": sid,
                "parent_span_id": parent_span_id,
                "depth": int(depth),
                "agent_role": str(agent_role or "AGENT"),
                "workflow_kind": str(workflow_kind or "SEQUENTIAL"),
                "title": str(title or "")[:140],
                "status": str(status or "DONE").upper(),
                "ts": round(time.time(), 3),
                "duration_ms": round(float(duration_ms), 2),
                "organ_calls": list(organ_calls or []),
                "artifact_refs": list(artifact_refs or []),
                "state_delta": dict(state_delta or {}),
                "verdict": str(verdict or "")[:120],
                "backtrack_reason": str(backtrack_reason or "")[:200],
                "tokens_est": int(tokens_est),
            }
            tr["spans"].append(span)
            tr["max_depth_reached"] = max(int(tr["max_depth_reached"]), int(depth))
            if span["status"] == "BACKTRACKED" or backtrack_reason:
                tr["backtracks_total"] = int(tr["backtracks_total"]) + 1
            for aid in (artifact_refs or []):
                if aid and aid not in tr["artifact_ids"]:
                    tr["artifact_ids"].append(aid)
            return span

    def finish_trace(self, trace_id: str, *, status: str = "COMPLETED", summary: str = "") -> dict[str, Any]:
        with self._lock:
            tr = self._traces.get(trace_id)
            if tr is None:
                return {}
            now = time.time()
            tr["finished_ts"] = round(now, 3)
            tr["duration_ms"] = round((now - float(tr["started_ts"])) * 1000.0, 2)
            tr["status"] = str(status or "COMPLETED").upper()
            tr["summary"] = str(summary or "")[:400]
            tr["trace_sha256"] = _sha256_canonical({k: v for k, v in tr.items() if k != "trace_sha256"})
            tr["trace_sha16"] = tr["trace_sha256"][:16]
            try:
                self.root_dir.mkdir(parents=True, exist_ok=True)
                (self.root_dir / f"{trace_id}.json").write_text(json.dumps(tr, indent=2, default=str), encoding="utf-8")
            except Exception:
                pass
            return dict(tr)

    def get_trace(self, trace_id: str) -> dict[str, Any] | None:
        with self._lock:
            tr = self._traces.get(str(trace_id))
            return dict(tr) if tr else None

    def list_traces(self, *, limit: int = 20) -> list[dict[str, Any]]:
        with self._lock:
            out: list[dict[str, Any]] = []
            for tid in reversed(self._order[-max(1, min(60, int(limit))):]):
                tr = self._traces.get(tid)
                if tr:
                    out.append({
                        "trace_id": tr["trace_id"],
                        "session_id": tr.get("session_id"),
                        "mode": tr.get("mode"),
                        "goal": tr.get("goal", "")[:120],
                        "status": tr.get("status"),
                        "spans_count": len(tr.get("spans") or []),
                        "max_depth_reached": tr.get("max_depth_reached", 0),
                        "backtracks_total": tr.get("backtracks_total", 0),
                        "duration_ms": tr.get("duration_ms", 0.0),
                        "trace_sha16": tr.get("trace_sha16", ""),
                        "started_ts": tr.get("started_ts"),
                    })
            return out

    def export_public_trace(self, trace_id: str, *, artifact_service: ArtifactService | None = None) -> dict[str, Any] | None:
        """Export a strictly path-sanitized public trace bundle (JSON + Markdown) safe to share."""
        tr = self.get_trace(trace_id)
        if not tr:
            return None
        clean_tr = sanitize_public_obj(tr)
        attached: list[dict[str, Any]] = []
        if artifact_service is not None:
            for aid in (tr.get("artifact_ids") or [])[:12]:
                art = artifact_service.get_artifact(aid)
                if art:
                    attached.append(sanitize_public_obj({
                        "artifact_id": art.get("artifact_id"),
                        "kind": art.get("kind"),
                        "title": art.get("title"),
                        "version": art.get("version"),
                        "sha16": art.get("sha16"),
                        "approval_state": art.get("approval_state"),
                        "summary_1line": art.get("summary_1line"),
                    }))
        lines = [
            f"# SymbioteOS Public Recursive Execution Trace ({clean_tr['trace_id']})",
            f"- **Goal:** {clean_tr.get('goal', '')}",
            f"- **Status:** {clean_tr.get('status')} | **Max Depth:** D{clean_tr.get('max_depth_reached', 0)} | **Backtracks:** {clean_tr.get('backtracks_total', 0)} | **Duration:** {clean_tr.get('duration_ms', 0)} ms",
            "",
            "## Span Tree",
        ]
        for sp in clean_tr.get("spans") or []:
            indent = "  " * int(sp.get("depth", 0))
            orgs = f" organs={','.join(sp.get('organ_calls') or [])}" if sp.get("organ_calls") else ""
            bt = f" [BACKTRACK: {sp.get('backtrack_reason')}]" if sp.get("backtrack_reason") else ""
            lines.append(
                f"{indent}- `[D{sp.get('depth', 0)} | {sp.get('agent_role')} | {sp.get('workflow_kind')}]` "
                f"**{sp.get('title')}** -> `{sp.get('status')}` ({sp.get('duration_ms', 0)} ms){orgs}{bt}"
            )
        bundle = {
            "schema": "symbioteos.public_trace_export.v1",
            "sanitized_personal_paths": True,
            "trace": clean_tr,
            "artifacts": attached,
            "markdown": "\n".join(lines),
        }
        bundle["public_trace_sha256"] = _sha256_canonical(bundle)
        bundle["public_trace_sha16"] = bundle["public_trace_sha256"][:16]
        return bundle


def build_a2a_agent_card(*, version: str = "98.0.0", base_url: str = "http://127.0.0.1:8789") -> dict[str, Any]:
    """Build canonical Google A2A-aligned AgentCard metadata for /.well-known/agent-card.json."""
    return {
        "schema": "symbioteos.a2a.agent_card.v1",
        "protocolVersion": "0.2",
        "name": "SymbioteOS Tri-Species Recursive Cognitive OS",
        "version": str(version),
        "description": (
            "Local-first tri-species cognitive operating system (GPU Qwen4-35B + CPU Mamba-370M + XDNA 2 NPU) "
            "with Google ADK/A2A-aligned PlanReAct recursive agents, versioned SHA-256 ArtifactService, "
            "Z3 formal verification reflexes, and 0.0 MB extra Python GPU VRAM."
        ),
        "url": str(base_url).rstrip("/"),
        "capabilities": {
            "streaming": True,
            "pushNotifications": False,
            "stateTransitionHistory": True,
            "artifacts": True,
            "publicTraceExport": True,
            "humanApprovalGate": True,
            "boundedRecursionMaxDepth": 3,
            "boundedRecursionMaxNodes": 12,
            "sharedHippocampusPhasePkt": True,
            "phasePktMagic": "PHPKT001",
            "maxOptInPhaseAttnContextTokens": 1048576,
            "selfAuditingNovelEquationCritic": True,
        },
        "defaultInputModes": ["text/plain", "application/json"],
        "defaultOutputModes": ["text/markdown", "application/json"],
        "agents": [
            {
                "id": "planner_agent",
                "name": "PlannerAgent",
                "adk_pattern": "PlanReActPlanner",
                "role": "Decomposes complex requests into bounded DAG Plan Artifacts with explicit verification rules.",
                "read_only": True,
            },
            {
                "id": "verifier_agent",
                "name": "VerifierAgent",
                "adk_pattern": "ParallelAgent",
                "role": "Executes deterministic CPU organs (O16-O118), Organ 65 Hybrid RAG, and PEGASUS read-only search in parallel.",
                "read_only": True,
            },
            {
                "id": "recursive_solver_agent",
                "name": "RecursiveSolverAgent",
                "adk_pattern": "LoopAgent+LATS_Backtrack",
                "role": "Executes dependency-ordered steps with Merkle checkpointing and bounded D<=3 counterfactual backtracking.",
                "read_only": True,
            },
            {
                "id": "hostile_critic_agent",
                "name": "HostileCriticAgent",
                "adk_pattern": "LoopAgent_ExitGate",
                "role": "Audits drafts for SHA-receipt alignment, math slips, premise polarity, AND newly invented conjecture equations (AST eval, dimensional algebra, tail bounds, symbol bleed).",
                "read_only": True,
            },
            {
                "id": "synthesizer_agent",
                "name": "SynthesizerAgent",
                "adk_pattern": "SequentialAgent_Sink",
                "role": "Compiles verified receipts and child artifacts into a final response and Verification Walkthrough Artifact.",
                "read_only": True,
            },
        ],
        "skills": [
            {"id": "recursive_plan_execute", "name": "Bounded Recursive Plan-Verify-Refine", "approval_required_for_writes": True},
            {"id": "polymath_cpu_verification", "name": "122-Organ Deterministic Science, Math, Crypto, Systems, Stats, Energy & Proteomics Audit", "approval_required_for_writes": False},
            {"id": "z3_formal_proofs", "name": "Z3 SMT Formal Theorem & Safety-Invariant Prover", "approval_required_for_writes": False},
            {"id": "public_trace_artifacts", "name": "Versioned SHA-256 Artifacts & Sanitized Public Trace Export", "approval_required_for_writes": False},
            {"id": "shared_hippocampus_phasepkt", "name": "Zero-Pickle PHPKT535 Shared-Hippocampus Memory Crystals & KV-Invariance Verification", "approval_required_for_writes": False},
        ],
        "security_invariants": {
            "readonly_reflex_enforcement": True,
            "human_sovereignty_lock": True,
            "csrf_required_for_mutations": True,
            "extra_python_gpu_vram_mb": 0.0,
        },
    }
