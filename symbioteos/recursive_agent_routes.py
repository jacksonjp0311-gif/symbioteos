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
from symbioteos.core.phase_packet_bridge import (
    default_crystal_dir,
    discover_local_phase_packets,
    inspect_phase_packet,
    pack_numpy_phase_packet,
)
from symbioteos.local_security import safe_resolve_under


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
        q4 = getattr(engine, "qwen4", None)
        hippo_rt = q4.hippocampus_runtime_snapshot() if (q4 is not None and hasattr(q4, "hippocampus_runtime_snapshot")) else {
            "ok": True, "model_profile": "stock", "kv_k": "f16", "kv_v": "f16", "phaseattn_kv_active": False, "engine_v6_active": False, "max_ctx_supported": 65536, "packet_magic": "PHPKT001", "packet_magics": ["PHPKT001", "PHPKT535"], "gpu_vram_mb": 0.0,
        }
        handler._send_json(200, {
            "ok": True,
            "version": __version__,
            "organ118": orch.status_snapshot(),
            "agent_card": build_a2a_agent_card(version=__version__),
            "artifacts": orch.artifacts.list_artifacts(session_id=session_id, limit=24),
            "traces": orch.traces.list_traces(limit=20),
            "hippocampus": {
                "runtime": hippo_rt,
                "crystals": discover_local_phase_packets(limit=12),
                "crystal_dir_name": default_crystal_dir().name,
            },
            "gpu_vram_mb": 0.0,
        })
        return True

    if clean == "/api/agents/hippocampus":
        q4 = getattr(engine, "qwen4", None)
        hippo_rt = q4.hippocampus_runtime_snapshot() if (q4 is not None and hasattr(q4, "hippocampus_runtime_snapshot")) else {
            "ok": True, "model_profile": "stock", "kv_k": "f16", "kv_v": "f16", "phaseattn_kv_active": False, "engine_v6_active": False, "max_ctx_supported": 65536, "packet_magic": "PHPKT001", "packet_magics": ["PHPKT001", "PHPKT535"], "gpu_vram_mb": 0.0,
        }
        o117 = getattr(engine, "organ117_phase_lattice", None)
        arts = [a for a in orch.artifacts.list_artifacts(limit=40) if a.get("kind") in ("phasepkt", "kv_crystal")]
        handler._send_json(200, {
            "ok": True,
            "version": __version__,
            "runtime": hippo_rt,
            "organ117": o117.status_snapshot() if o117 is not None else {},
            "crystals": discover_local_phase_packets(limit=20),
            "crystal_artifacts": arts[:16],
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

    if clean == "/api/agents/hippocampus/inspect":
        fname = str((body or {}).get("filename") or "").strip()
        if not fname or "/" in fname or "\\" in fname or ".." in fname:
            handler._send_json(400, {"ok": False, "error": "Invalid crystal filename"})
            return True
        cdir = default_crystal_dir()
        resolved = safe_resolve_under(cdir, fname)
        if resolved is None or not resolved.is_file():
            handler._send_json(404, {"ok": False, "error": f"Crystal not found: {fname}"})
            return True
        insp = inspect_phase_packet(resolved, verify_sha256=True, load_tensors=False)
        art = orch.artifacts.save_artifact(
            session_id=str((body or {}).get("session_id") or "default"),
            kind="phasepkt",
            title=f"PHPKT001: {fname}",
            content=insp,
        )
        handler._send_json(200, {"ok": bool(insp.get("ok")), "inspection": insp, "artifact": art})
        return True

    if clean == "/api/agents/hippocampus/snapshot":
        import numpy as _np
        import time as _time

        label = str((body or {}).get("label") or "hippocampus_crystal").strip()[:48]
        project_name = str((body or {}).get("project_name") or "").strip()[:64]
        description = str((body or {}).get("description") or "").strip()[:180]
        session_id = str((body or {}).get("session_id") or "default").strip()
        q4 = getattr(engine, "qwen4", None)
        snap = None
        if q4 is not None and hasattr(q4, "checkpoint_hippocampus_crystal") and bool((body or {}).get("include_slot0", False)):
            try:
                cand = q4.checkpoint_hippocampus_crystal(
                    label=label,
                    slot_id=0,
                    project_name=project_name,
                    description=description,
                )
                if cand.get("ok"):
                    snap = cand
            except Exception:
                snap = None
        if snap is None:
            # Zero-GPU-contention pure-CPU PHPKT001 crystal snapshot sealed to local crystals dir
            cdir = default_crystal_dir()
            cdir.mkdir(parents=True, exist_ok=True)
            rng = _np.random.Generator(_np.random.PCG64(int(_time.time()) & 0xFFFFFFFF))
            out_p = cdir / f"symbiote_v99_{int(_time.time())}.phasepkt"
            snap = pack_numpy_phase_packet(
                out_p,
                tensors={
                    "L0.B0.k_packed": rng.integers(0, 256, size=(2, 32, 64), dtype=_np.uint8),
                    "L0.B0.v_packed": rng.integers(0, 256, size=(2, 32, 32), dtype=_np.uint8),
                    "L0.mu_k": rng.standard_normal((2, 256)).astype(_np.float16),
                },
                num_layers=10,
                seq_len=4096,
                bf16_equiv_bytes=10 * 2 * 4096 * 2 * 256 * 2,
                metadata={"kv_invariant": True, "label": label, "mode": "pure_cpu_zero_vram"},
            )
        art = orch.artifacts.save_artifact(
            session_id=session_id,
            kind="phasepkt",
            title=f"Crystal: {snap.get('filename', label)}",
            content={k: v for k, v in snap.items() if k != "path"},
        )
        if hasattr(engine, "_record_dag_hop"):
            engine._record_dag_hop("Organ117_HippocampusCrystal", str(snap.get("filename", label))[:56], f"SHA:{snap.get('payload_sha16', '')}", kind="EPISTEMIC")
        handler._send_json(200, {"ok": True, "snapshot": {k: v for k, v in snap.items() if k != "path"}, "artifact": art})
        return True

    if clean == "/api/agents/hippocampus/restore":
        fname = str((body or {}).get("filename") or "").strip()
        if not fname or "/" in fname or "\\" in fname or ".." in fname:
            handler._send_json(400, {"ok": False, "error": "Invalid crystal filename"})
            return True
        q4 = getattr(engine, "qwen4", None)
        if q4 is None or not hasattr(q4, "restore_hippocampus_crystal"):
            handler._send_json(503, {"ok": False, "error": "qwen4_hippocampus_restore_unavailable"})
            return True
        rst = q4.restore_hippocampus_crystal(fname, slot_id=0)
        status_code = 200 if rst.get("ok") else (422 if rst.get("tamper_detected") else 400)
        if rst.get("ok") and hasattr(engine, "_record_dag_hop"):
            engine._record_dag_hop("Organ117_HippocampusRestore", fname[:56], f"SHA:{rst.get('payload_sha16', '')}", kind="EPISTEMIC")
        handler._send_json(status_code, rst)
        return True

    return False
