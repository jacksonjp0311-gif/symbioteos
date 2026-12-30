"""
SymbioteOS v98.0 HTTP Route Module: Google A2A AgentCard, Recursive Runs,
Versioned ArtifactService & Sanitized Public Trace Endpoints
=========================================================================
Mounted cleanly from `symbioteos/http_routes.py` to keep `server.py` < 800 lines.
All POST routes inherit `http_routes.py`'s localhost + `X-Symbiote-Token` CSRF lock.

GET routes:
  - `GET /.well-known/agent-card.json`          -> Google A2A AgentCard manifest
  - `GET /api/agents/state`                     -> Live Organ 118 roster, runs, artifacts & traces
  - `GET /api/agents/artifacts`                 -> List recent versioned artifacts
  - `GET /api/agents/artifacts/<artifact_id>`   -> Fetch full SHA-256 artifact record
  - `GET /api/agents/traces`                    -> List recent recursive span traces
  - `GET /api/agents/traces/<trace_id>`         -> Fetch full trace span tree
  - `GET /api/agents/traces/<trace_id>/public`  -> Path-sanitized public JSON + Markdown trace

POST routes (CSRF-protected):
  - `POST /api/agents/runs/<run_id>/approve`    -> Approve pending Plan Artifact (Human Sovereignty Gate)
  - `POST /api/agents/runs/<run_id>/cancel`     -> Cancel pending Plan Artifact

Strictly 0.0 MB GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import urllib.parse
from typing import Any

from symbioteos import __version__
from symbioteos.core.artifact_trace_service import build_a2a_agent_card


def _get_orch(engine: Any):
    return getattr(engine, "organ118_recursive_agents", None)


def handle_agents_get(handler: Any, engine: Any, path: str) -> bool:
    """Handle GET requests for A2A AgentCard, Artifacts, and Recursive Traces."""
    clean = str(path or "").split("?", 1)[0].rstrip("/")
    parsed = urllib.parse.urlparse(str(path or ""))
    qs = urllib.parse.parse_qs(parsed.query)

    if clean == "/.well-known/agent-card.json":
        host = handler.headers.get("Host") or "127.0.0.1:8789"
        card = build_a2a_agent_card(version=__version__, base_url=f"http://{host}")
        handler._send_json(200, card)
        return True

    if not clean.startswith("/api/agents"):
        return False

    orch = _get_orch(engine)
    if orch is None:
        handler._send_json(503, {"ok": False, "error": "organ118_recursive_agents_unavailable"})
        return True

    if clean == "/api/agents/state":
        session_id = (qs.get("session_id") or [None])[0]
        handler._send_json(200, {
            "ok": True,
            "version": __version__,
            "organ118": orch.status_snapshot(),
            "agent_card": build_a2a_agent_card(version=__version__),
            "artifacts": orch.artifacts.list_artifacts(session_id=session_id, limit=24),
            "traces": orch.traces.list_traces(limit=20),
            "gpu_vram_mb": 0.0,
        })
        return True

    if clean == "/api/agents/artifacts":
        session_id = (qs.get("session_id") or [None])[0]
        run_id = (qs.get("run_id") or [None])[0]
        limit = int((qs.get("limit") or ["30"])[0])
        handler._send_json(200, {
            "ok": True,
            "artifacts": orch.artifacts.list_artifacts(session_id=session_id, run_id=run_id, limit=limit),
        })
        return True

    if clean.startswith("/api/agents/artifacts/"):
        aid = urllib.parse.unquote(clean[len("/api/agents/artifacts/"):]).strip()
        art = orch.artifacts.get_artifact(aid)
        if art is None:
            handler._send_json(404, {"ok": False, "error": f"Artifact not found: {aid}"})
        else:
            handler._send_json(200, {"ok": True, "artifact": art})
        return True

    if clean == "/api/agents/traces":
        limit = int((qs.get("limit") or ["20"])[0])
        handler._send_json(200, {"ok": True, "traces": orch.traces.list_traces(limit=limit)})
        return True

    if clean.startswith("/api/agents/traces/"):
        rest = urllib.parse.unquote(clean[len("/api/agents/traces/"):]).strip()
        if rest.endswith("/public"):
            tid = rest[:-len("/public")].strip("/")
            pub = orch.traces.export_public_trace(tid, artifact_service=orch.artifacts)
            if pub is None:
                handler._send_json(404, {"ok": False, "error": f"Trace not found: {tid}"})
            else:
                handler._send_json(200, {"ok": True, "public_trace": pub})
            return True
        tr = orch.traces.get_trace(rest)
        if tr is None:
            handler._send_json(404, {"ok": False, "error": f"Trace not found: {rest}"})
        else:
            handler._send_json(200, {"ok": True, "trace": tr})
        return True

    return False


def handle_agents_post(handler: Any, engine: Any, path: str, body: dict[str, Any]) -> bool:
    """Handle CSRF-protected POST requests for Human Approval Gate on recursive runs."""
    clean = str(path or "").split("?", 1)[0].rstrip("/")
    if not clean.startswith("/api/agents/"):
        return False

    orch = _get_orch(engine)
    if orch is None:
        handler._send_json(503, {"ok": False, "error": "organ118_recursive_agents_unavailable"})
        return True

    if clean.startswith("/api/agents/runs/") and clean.endswith("/approve"):
        rid = urllib.parse.unquote(clean[len("/api/agents/runs/"):-len("/approve")]).strip("/")
        res = orch.approve_run(rid)
        if res is None:
            handler._send_json(404, {"ok": False, "error": f"Pending run not found: {rid}"})
        else:
            if hasattr(engine, "_record_dag_hop"):
                engine._record_dag_hop("Organ118_HumanApprovalGate", f"APPROVE:{rid}", res.get("plan_artifact_id", ""), kind="EPISTEMIC")
            handler._send_json(200, {"ok": True, "run": res})
        return True

    if clean.startswith("/api/agents/runs/") and clean.endswith("/cancel"):
        rid = urllib.parse.unquote(clean[len("/api/agents/runs/"):-len("/cancel")]).strip("/")
        res = orch.cancel_run(rid)
        if res is None:
            handler._send_json(404, {"ok": False, "error": f"Pending run not found: {rid}"})
        else:
            handler._send_json(200, {"ok": True, "run": res})
        return True

    if clean == "/api/agents/plan":
        goal = str((body or {}).get("goal") or "").strip()
        if not goal:
            handler._send_json(400, {"ok": False, "error": "Missing goal"})
            return True
        res = orch.execute({"action": "plan", "goal": goal, "plan_first": bool((body or {}).get("plan_first", False))})
        handler._send_json(200, res)
        return True

    return False
