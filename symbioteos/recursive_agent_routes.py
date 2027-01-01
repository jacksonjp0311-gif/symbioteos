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
from symbioteos.core.abduction_falsification_engine import AbductionFalsificationEngine, build_residual_profile
from symbioteos.core.adaptive_audio_briefing import synthesize_offline_audio_briefing
from symbioteos.core.adaptive_canvas_engine import render_chem_proof_card, verify_formula_safe
from symbioteos.core.adaptive_visual_compiler import compile_visuals_from_receipts
from symbioteos.core.artifact_trace_service import build_a2a_agent_card
from symbioteos.core.bicameral_swarm_coordinator import BicameralCoordinator, SharedHippocampusSwarm
from symbioteos.core.cognitive_immune_monitor import (
    RECEIPT13_ENGINE_V10_REFERENCE,
    RECEIPT14_15_NEUROPHYSICS_REFERENCE,
    UnifiedReflexionHealLedger,
    audit_reasoning_process,
    evaluate_pre_speech_interrupt,
    evaluate_specific_heat_phase,
    generate_blind_spot_curriculum,
    run_wireguard_canary_self_test,
)
from symbioteos.core.behavioral_eval_suite import run_behavioral_eval_cpu_sim
from symbioteos.core.cognitive_light_cone import OperationalCognitiveLightCone
from symbioteos.core.morphogenetic_router import run_damaged_organ_resilience_assay
from symbioteos.core.organ_routing_manifest import verify_routing_manifest_hygiene
from symbioteos.core.receipt_polarity_guard import evaluate_morphogenetic_error
from symbioteos.core.cognitive_mmu import CognitiveMMU
from symbioteos.core.db_ingestors import ingest_local_dataset
from symbioteos.core.knowledge_compiler import VerifiedKnowledgeCompiler
from symbioteos.core.organ_db_hub import OrganDBHub
from symbioteos.core.phase_packet_bridge import (
    default_crystal_dir,
    discover_local_phase_packets,
    inspect_phase_packet,
    pack_numpy_phase_packet,
)
from symbioteos.core.salience_tier_governor import SalienceTierGovernor
from symbioteos.local_security import safe_resolve_under
from pathlib import Path


def _get_orch(engine: Any):
    return getattr(engine, "organ118_recursive_agents", None)


def _get_mmu(engine: Any) -> CognitiveMMU:
    orch = _get_orch(engine)
    if orch is not None and getattr(orch, "mmu", None) is not None:
        return orch.mmu
    mmu = getattr(engine, "_cognitive_mmu", None)
    if mmu is None:
        mmu = CognitiveMMU()
        setattr(engine, "_cognitive_mmu", mmu)
    return mmu


def _get_salience_gov(engine: Any) -> SalienceTierGovernor:
    gov = getattr(engine, "_salience_tier_governor", None)
    if gov is None:
        gov = SalienceTierGovernor()
        setattr(engine, "_salience_tier_governor", gov)
    return gov


def _get_swarm(engine: Any) -> SharedHippocampusSwarm:
    sw = getattr(engine, "_shared_hippocampus_swarm", None)
    if sw is None:
        sw = SharedHippocampusSwarm(mmu=_get_mmu(engine))
        setattr(engine, "_shared_hippocampus_swarm", sw)
    return sw


def _get_bicameral(engine: Any) -> BicameralCoordinator:
    bc = getattr(engine, "_bicameral_coordinator", None)
    if bc is None:
        bc = BicameralCoordinator(
            organ102_formal=getattr(engine, "organ102_formal", None),
            organ109_holonomy=getattr(engine, "organ109_holonomy", None),
        )
        setattr(engine, "_bicameral_coordinator", bc)
    return bc


def _get_knowledge_compiler(engine: Any) -> VerifiedKnowledgeCompiler:
    kc = getattr(engine, "_knowledge_compiler", None)
    if kc is None:
        kc = VerifiedKnowledgeCompiler()
        setattr(engine, "_knowledge_compiler", kc)
    return kc


def _get_organ78(engine: Any):
    o78 = getattr(engine, "organ78_meta", None) or getattr(engine, "organ78_falsification", None)
    if o78 is not None and not getattr(o78, "_v10_x_seeded", False):
        try:
            if hasattr(o78, "seed_all_silicon_falsifications"):
                o78.seed_all_silicon_falsifications()
            elif hasattr(o78, "seed_engine_v10_falsifications"):
                o78.seed_engine_v10_falsifications()
            setattr(o78, "_v10_x_seeded", True)
        except Exception:
            pass
    return o78


def _get_heal_ledger(engine: Any) -> UnifiedReflexionHealLedger:
    hl = getattr(engine, "_unified_heal_ledger", None)
    if hl is None:
        hl = UnifiedReflexionHealLedger()
        setattr(engine, "_unified_heal_ledger", hl)
    return hl


def _get_db_hub(engine: Any) -> OrganDBHub:
    hub = getattr(engine, "_organ_db_hub", None)
    if hub is None:
        hub = OrganDBHub(
            knowledge_compiler=_get_knowledge_compiler(engine),
            organ78=_get_organ78(engine),
        )
        setattr(engine, "_organ_db_hub", hub)
    orch = _get_orch(engine)
    if orch is not None and getattr(orch, "db_hub", None) is None:
        orch.db_hub = hub
    return hub


def _get_abduction_engine(engine: Any) -> AbductionFalsificationEngine:
    abd = getattr(engine, "_abduction_engine", None)
    if abd is None:
        from symbioteos.runtime_paths import MEMORY_DIR
        abd = AbductionFalsificationEngine(
            organ108=getattr(engine, "organ108_infogame", None),
            organ78=_get_organ78(engine),
            store_path=MEMORY_DIR / "abduction_engine_state.json",
        )
        setattr(engine, "_abduction_engine", abd)
    orch = _get_orch(engine)
    if orch is not None and getattr(orch, "abduction_engine", None) is None:
        orch.abduction_engine = abd
    return abd


def _get_light_cone(engine: Any) -> OperationalCognitiveLightCone:
    lc = getattr(engine, "_cognitive_light_cone", None)
    if lc is None:
        lc = OperationalCognitiveLightCone()
        setattr(engine, "_cognitive_light_cone", lc)
    return lc


def _immune_status_snapshot(engine: Any) -> dict[str, Any]:
    canary = run_wireguard_canary_self_test(getattr(engine, "organ47_guard", None))
    hl = _get_heal_ledger(engine)
    lc = _get_light_cone(engine)
    o78 = _get_organ78(engine)
    o105 = getattr(engine, "organ105_motifs", None)
    o92 = getattr(engine, "organ92_telemetry", None)
    o64 = getattr(engine, "organ64_probe", None)
    curr = generate_blind_spot_curriculum(
        organ64_snap=(o64.snapshot() if o64 is not None and hasattr(o64, "snapshot") else None),
        organ92_snap=(o92.snapshot() if o92 is not None and hasattr(o92, "snapshot") else None),
        organ78=o78,
    )
    motifs_n = len(getattr(o105, "circuits", []) or []) if o105 is not None else 0
    x_count = len(getattr(o78, "entries", []) or []) if o78 is not None else 0
    from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS
    pre_speech = getattr(engine, "last_pre_speech_diag", None) or {"telemetry_mode": "PROXY_LOGPROBS_AND_MAMBA", "df_m": None}
    return {
        "ok": True,
        "wireguard_canary": canary,
        "unified_heals": hl.status_snapshot(),
        "crystallized_motifs_count": motifs_n,
        "x_ledger_count": x_count,
        "science_vault_packs": len(SCIENCE_VAULT_DOCUMENTS),
        "blind_spot_curriculum": curr,
        "receipt13_reference": dict(RECEIPT13_ENGINE_V10_REFERENCE),
        "receipt14_15_reference": dict(RECEIPT14_15_NEUROPHYSICS_REFERENCE),
        "light_cone": lc.snapshot(),
        "last_homeostasis": getattr(engine, "last_homeostasis_audit", None),
        "pre_speech_diag": pre_speech,
        "gpu_vram_mb": 0.0,
    }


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

    if clean == "/api/canvas/vendors":
        import json as _json
        import os as _os
        from symbioteos.runtime_paths import PORTAL_HTML_PATH
        roots = []
        env_v = _os.environ.get("SYMBIOTE_VENDOR_DIR", "").strip()
        if env_v:
            roots.append(Path(env_v))
        local_app = _os.environ.get("LOCALAPPDATA", "").strip()
        if local_app:
            roots.append(Path(local_app) / "SymbioteOS" / "vendor")
        roots.append(PORTAL_HTML_PATH.parent / "vendor")
        katex_ok = any((r / "katex" / "katex.min.js").is_file() and (r / "katex" / "katex.min.css").is_file() for r in roots)
        mermaid_ok = any((r / "mermaid" / "mermaid.min.js").is_file() for r in roots)
        manifest_info: dict[str, Any] = {}
        for r in roots:
            mp = r / "vendor_manifest.json"
            if mp.is_file():
                try:
                    manifest_info = _json.loads(mp.read_text(encoding="utf-8", errors="replace"))
                    break
                except Exception:
                    pass
        handler._send_json(200, {
            "ok": True,
            "version": __version__,
            "katex_ready": katex_ok,
            "mermaid_ready": mermaid_ok,
            "offline_zero_cdn": True,
            "katex_version": str(manifest_info.get("katex_version") or "0.16.21"),
            "mermaid_version": str(manifest_info.get("mermaid_version") or "11.4.1"),
            "file_count": int(manifest_info.get("file_count") or len(manifest_info.get("files") or {})),
            "gpu_vram_mb": 0.0,
        })
        return True

    if not (clean.startswith("/api/agents") or clean.startswith("/api/runtime/")):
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
            "mmu": _get_mmu(engine).status_snapshot(),
            "salience_governor": _get_salience_gov(engine).status_snapshot(),
            "bicameral": _get_bicameral(engine).status_snapshot(),
            "knowledge": _get_knowledge_compiler(engine).status_snapshot(),
            "db_hub": _get_db_hub(engine).status_snapshot(),
            "abduction": _get_abduction_engine(engine).status_snapshot(),
            "immune": _immune_status_snapshot(engine),
            "gpu_vram_mb": 0.0,
        })
        return True

    if clean == "/api/agents/immune/status":
        handler._send_json(200, {"ok": True, "version": __version__, "immune": _immune_status_snapshot(engine), "gpu_vram_mb": 0.0})
        return True

    if clean == "/api/agents/lightcone/status":
        lc = _get_light_cone(engine)
        pre_speech = getattr(engine, "last_pre_speech_diag", None) or {"telemetry_mode": "PROXY_LOGPROBS_AND_MAMBA", "df_m": None}
        handler._send_json(200, {
            "ok": True,
            "version": __version__,
            "light_cone": lc.snapshot(),
            "last_homeostasis": getattr(engine, "last_homeostasis_audit", None),
            "pre_speech_diag": pre_speech,
            "routing_hygiene": verify_routing_manifest_hygiene(),
            "gpu_vram_mb": 0.0,
        })
        return True

    if clean == "/api/agents/eval/last":
        cached = getattr(engine, "_last_behavioral_eval", None)
        if cached is None:
            cached = run_behavioral_eval_cpu_sim()
            setattr(engine, "_last_behavioral_eval", cached)
        handler._send_json(200, {"ok": True, "version": __version__, "eval": cached, "gpu_vram_mb": 0.0})
        return True

    if clean == "/api/agents/dbhub/status":
        handler._send_json(200, {"ok": True, "version": __version__, "db_hub": _get_db_hub(engine).status_snapshot(), "gpu_vram_mb": 0.0})
        return True

    if clean == "/api/agents/dbhub/catalog":
        snap = _get_db_hub(engine).status_snapshot()
        handler._send_json(200, {
            "ok": True,
            "version": __version__,
            "schema": snap.get("schema"),
            "domains": sorted((snap.get("tier1_table_counts") or {}).keys()),
            "table_counts": snap.get("tier1_table_counts"),
            "total_rows": snap.get("tier1_total_rows"),
            "tier2_registered_packs": snap.get("tier2_registered_packs"),
            "disk_quota": snap.get("disk_quota"),
            "simulators": snap.get("simulators"),
            "gpu_vram_mb": 0.0,
        })
        return True

    if clean == "/api/agents/iq/trajectory":
        from symbioteos.core.symbiote_iq_crucible import load_iq_trajectory
        traj = load_iq_trajectory(limit=50)
        handler._send_json(200, {
            "ok": True,
            "version": __version__,
            "entries": len(traj),
            "latest": traj[-1] if traj else None,
            "trajectory": traj,
            "gpu_vram_mb": 0.0,
        })
        return True

    if clean == "/api/agents/antibodies":
        from symbioteos.core.experience_antibody_compiler import ExperienceAntibodyCompiler
        ab_comp = getattr(engine, "_antibody_compiler", None)
        if ab_comp is None:
            ab_comp = ExperienceAntibodyCompiler()
            setattr(engine, "_antibody_compiler", ab_comp)
        snap = ab_comp.status_snapshot()
        snap["cards"] = list(ab_comp.cards.values())[:30]
        handler._send_json(200, {"ok": True, "version": __version__, "antibodies": snap, "gpu_vram_mb": 0.0})
        return True

    if clean in ("/api/runtime/kv_profile", "/api/agents/runtime/kv_profile"):
        from symbioteos.core.runtime_kv_profile import get_kv_profile_status
        handler._send_json(200, {"version": __version__, **get_kv_profile_status(engine)})
        return True

    if clean == "/api/agents/iq/heldout":
        from symbioteos.core.heldout_generalization_crucible import (
            HELDOUT_TASKS_15,
            verify_zero_overlap_with_symbiote_iq,
        )
        from symbioteos.core.symbiote_iq_crucible import load_iq_trajectory
        traj = [e for e in load_iq_trajectory(limit=80) if str(e.get("mode") or "").startswith("heldout_")]
        handler._send_json(200, {
            "ok": True,
            "version": __version__,
            "benchmark_id": "HeldOutCrucible-15",
            "tasks_count": len(HELDOUT_TASKS_15),
            "zero_overlap_audit": verify_zero_overlap_with_symbiote_iq(),
            "entries": len(traj),
            "latest": traj[-1] if traj else None,
            "trajectory": traj,
            "gpu_vram_mb": 0.0,
        })
        return True

    if clean == "/api/agents/neurophysics/anomia":
        from symbioteos.core.anomic_decoupling_firewall import (
            RECEIPT17_ENGINE_V14_REFERENCE,
            compute_four_cell_sheaf,
            evaluate_anomic_decoupling,
            plan_live_neurophysics_actuation,
        )
        diag = dict(getattr(engine, "last_pre_speech_diag", None) or {})
        q4 = getattr(engine, "qwen4", None)
        sil_snap = None
        if q4 is not None and getattr(q4, "silicon_bridge", None) is not None:
            try:
                sil_snap = q4.silicon_bridge.read_latest_telemetry(max_tail_lines=240, incremental=False)
                if sil_snap and sil_snap.get("telemetry_mode") == "NATIVE_SILICON_DIAG_FILE":
                    diag.update(sil_snap)
            except Exception:
                sil_snap = None
        ep = float(diag.get("early_presence") if diag.get("early_presence") is not None else 0.82)
        dp = float(diag.get("deep_payload") if diag.get("deep_payload") is not None else 0.80)
        an = evaluate_anomic_decoupling(
            early_presence=ep,
            deep_payload=dp,
            df_m=(float(diag["df_m"]) if diag.get("df_m") is not None else None),
            router_entropy=(float(diag["router_entropy"]) if diag.get("router_entropy") is not None else None),
            cv_l23=(float(diag["cv_l23"]) if diag.get("cv_l23") is not None else None),
            telemetry_mode=str(diag.get("telemetry_mode") or "STANDBY_PROXY"),
        )
        sh4 = compute_four_cell_sheaf(early_presence=ep, deep_payload=dp, mamba_conf=0.85, npu_db_grounding=0.86)
        act = plan_live_neurophysics_actuation(anomia_eval=an, sheaf_4cell=sh4)
        handler._send_json(200, {
            "ok": True,
            "version": __version__,
            "telemetry_mode": an.get("telemetry_mode"),
            "silicon_bridge": sil_snap or diag,
            "anomic_firewall": an,
            "four_cell_sheaf": sh4,
            "actuation_plan": act,
            "receipt17_reference": RECEIPT17_ENGINE_V14_REFERENCE,
            "gpu_vram_mb": 0.0,
        })
        return True

    if clean == "/api/agents/discover/notebook":
        from symbioteos.core.autonomous_discovery_loop import AutonomousDiscoveryLoop
        dl = getattr(engine, "_autonomous_discovery_loop", None)
        if dl is None:
            dl = AutonomousDiscoveryLoop(db_dir=_get_db_hub(engine).db_dir, organ78=_get_organ78(engine))
            setattr(engine, "_autonomous_discovery_loop", dl)
        lim = int((qs.get("limit") or ["30"])[0])
        handler._send_json(200, {"version": __version__, **dl.notebook.list_entries(limit=lim)})
        return True

    if clean == "/api/agents/abduction/status":
        handler._send_json(200, {"ok": True, "version": __version__, "abduction": _get_abduction_engine(engine).status_snapshot(), "gpu_vram_mb": 0.0})
        return True

    if clean == "/api/agents/knowledge":
        kc = _get_knowledge_compiler(engine)
        handler._send_json(200, {"ok": True, "version": __version__, "knowledge": kc.status_snapshot(), "gpu_vram_mb": 0.0})
        return True

    if clean == "/api/agents/mmu/status":
        mmu = _get_mmu(engine)
        if str((qs.get("sync") or ["0"])[0]).strip() in ("1", "true", "yes"):
            mmu.sync_from_disk()
        handler._send_json(200, {"ok": True, "version": __version__, "mmu": mmu.status_snapshot(), "gpu_vram_mb": 0.0})
        return True

    if clean == "/api/agents/bicameral/status":
        bc = _get_bicameral(engine)
        handler._send_json(200, {"ok": True, "version": __version__, "bicameral": bc.status_snapshot(), "gpu_vram_mb": 0.0})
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
    if clean == "/api/canvas/verify_formula":
        raw_latex = str((body or {}).get("latex") or (body or {}).get("expr") or "").strip()
        if not raw_latex:
            handler._send_json(400, {"ok": False, "verdict": "EMPTY_FORMULA", "error": "Missing latex or expr field", "gpu_vram_mb": 0.0})
            return True
        res = verify_formula_safe(raw_latex)
        if res.get("ok") and hasattr(engine, "_record_dag_hop"):
            engine._record_dag_hop(
                "AdaptiveCanvas_FormulaVerify",
                raw_latex[:56],
                f"{res.get('verdict')} | SHA:{res.get('proof_sha16', '')}",
                kind="EPISTEMIC",
            )
        handler._send_json(200, res)
        return True

    if clean == "/api/canvas/compile_visual":
        raw_recs = (body or {}).get("receipts")
        if raw_recs is None and isinstance((body or {}).get("receipt"), dict):
            raw_recs = [(body or {}).get("receipt")]
        visuals = compile_visuals_from_receipts(list(raw_recs or []), max_visuals=4)
        handler._send_json(200, {"ok": True, "count": len(visuals), "visuals": visuals, "gpu_vram_mb": 0.0})
        return True

    if clean == "/api/canvas/render_chem":
        from symbioteos.runtime_paths import MEDIA_DIR
        smi = str((body or {}).get("smiles") or "").strip()
        nm = str((body or {}).get("name") or "").strip()
        res = render_chem_proof_card(smi, name=nm, media_dir=MEDIA_DIR)
        handler._send_json(200 if res.get("ok") else 422, res)
        return True

    if clean == "/api/canvas/audio_briefing":
        from symbioteos.runtime_paths import MEDIA_DIR
        txt = str((body or {}).get("text") or "").strip()
        mode = str((body or {}).get("mode") or "dual").strip().lower()
        if not txt:
            handler._send_json(400, {"ok": False, "error": "Missing text for audio briefing", "gpu_vram_mb": 0.0})
            return True
        res = synthesize_offline_audio_briefing(txt, media_dir=MEDIA_DIR, mode=mode)
        handler._send_json(200 if res.get("ok") else 500, res)
        return True

    if not (clean.startswith("/api/agents/") or clean.startswith("/api/runtime/")):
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

    if clean == "/api/agents/mmu/route":
        prompt = str((body or {}).get("prompt") or "").strip()
        mmu = _get_mmu(engine)
        mmu.sync_from_disk()
        q4 = getattr(engine, "qwen4", None)
        rt_fam = str((body or {}).get("runtime_family") or "").strip().lower()
        if not rt_fam and q4 is not None and hasattr(q4, "hippocampus_runtime_snapshot"):
            rt_fam = str(q4.hippocampus_runtime_snapshot().get("model_family") or "qwen4")
        res = mmu.route_project_brain(
            prompt,
            runtime_family=rt_fam,
            min_similarity=float((body or {}).get("min_similarity", 0.28)),
            top_k=int((body or {}).get("top_k", 3)),
        )
        handler._send_json(200, res)
        return True

    if clean == "/api/agents/mmu/branch/fork":
        bname = str((body or {}).get("branch") or (body or {}).get("branch_name") or "lats_branch").strip()
        note = str((body or {}).get("note") or "").strip()
        q4 = getattr(engine, "qwen4", None)
        rt_fam = str((body or {}).get("model_family") or "qwen4").strip().lower()
        res = _get_mmu(engine).fork_branch(
            bname,
            parent_branch=(body or {}).get("parent_branch"),
            run_id=str((body or {}).get("run_id") or ""),
            depth=int((body or {}).get("depth", 0)),
            note=note,
            qwen4_client=q4,
            model_family=rt_fam,
            use_live_slot0=bool((body or {}).get("include_slot0", False)),
        )
        handler._send_json(200 if res.get("ok") else 400, res)
        return True

    if clean == "/api/agents/mmu/branch/checkout":
        bname = str((body or {}).get("branch") or (body or {}).get("branch_name") or "").strip()
        if not bname:
            handler._send_json(400, {"ok": False, "error": "Missing branch_name"})
            return True
        q4 = getattr(engine, "qwen4", None)
        res = _get_mmu(engine).checkout_branch(
            bname,
            qwen4_client=q4,
            runtime_family=str((body or {}).get("runtime_family") or ""),
        )
        handler._send_json(200 if res.get("ok") else 400, res)
        return True

    if clean == "/api/agents/mmu/branch/rollback":
        bname = (body or {}).get("branch") or (body or {}).get("branch_name")
        q4 = getattr(engine, "qwen4", None)
        res = _get_mmu(engine).rollback_branch(
            str(bname) if bname else None,
            qwen4_client=q4,
            runtime_family=str((body or {}).get("runtime_family") or ""),
        )
        handler._send_json(200 if res.get("ok") else 400, res)
        return True

    if clean == "/api/agents/salience/classify":
        spans = list((body or {}).get("spans") or [])
        gov = _get_salience_gov(engine)
        classified = gov.classify_spans(
            spans,
            n_kv_layers=int((body or {}).get("n_kv_layers", 10)),
            n_kv_heads=int((body or {}).get("n_kv_heads", 2)),
            head_dim=int((body or {}).get("head_dim", 256)),
            keqv_fused=bool((body or {}).get("keqv_fused", False)),
        )
        out: dict[str, Any] = {"ok": True, "classification": classified, "gpu_vram_mb": 0.0}
        if bool((body or {}).get("include_sleep_proposal", True)):
            out["sleep_proposal"] = gov.build_kv_invariant_sleep_proposal(
                classified,
                target_model=str((body or {}).get("target_model") or "PhaseQwen4-35B-A3B"),
            )
        handler._send_json(200, out)
        return True

    if clean == "/api/agents/swarm/handoff":
        goal = str((body or {}).get("goal") or "Zero-re-prefill shared-hippocampus specialist handoff").strip()
        q4 = getattr(engine, "qwen4", None)
        res = _get_swarm(engine).execute_handoff(
            goal=goal,
            crystal_filename=str((body or {}).get("crystal_filename") or ""),
            qwen4_client=q4,
            runtime_family=str((body or {}).get("runtime_family") or "qwen4"),
            simulate_kv_shear=bool((body or {}).get("simulate_kv_shear", False)),
        )
        handler._send_json(200 if res.get("ok") else 422, res)
        return True

    if clean == "/api/agents/bicameral/plan":
        bc = _get_bicameral(engine)
        if (body or {}).get("primary_draft") is not None and (body or {}).get("secondary_critique") is not None:
            res = bc.run_bicameral_debate(
                prompt=str((body or {}).get("prompt") or ""),
                primary_draft=str((body or {}).get("primary_draft") or ""),
                secondary_critique=str((body or {}).get("secondary_critique") or ""),
                organ_receipts=list((body or {}).get("organ_receipts") or []),
                z3_preset=str((body or {}).get("z3_preset") or ""),
                phi_f_primary=(float(body["phi_f_primary"]) if (body or {}).get("phi_f_primary") is not None else None),
                phi_f_secondary=(float(body["phi_f_secondary"]) if (body or {}).get("phi_f_secondary") is not None else None),
            )
            handler._send_json(200, res)
            return True
        avail = float((body or {}).get("available_vram_gib", 64.0))
        handler._send_json(200, {
            "ok": True,
            "bicameral": bc.status_snapshot(available_vram_gib=avail),
            "gpu_vram_mb": 0.0,
        })
        return True

    if clean == "/api/agents/knowledge/compile":
        aid = str((body or {}).get("artifact_id") or "").strip()
        if not aid:
            handler._send_json(400, {"ok": False, "error": "Missing walkthrough artifact_id"})
            return True
        walk = orch.artifacts.get_artifact(aid)
        if walk is None:
            handler._send_json(404, {"ok": False, "error": f"Walkthrough artifact not found: {aid}"})
            return True
        ev_art = None
        parent_id = str(walk.get("parent_artifact_id") or "").strip()
        if parent_id:
            ev_art = orch.artifacts.get_artifact(parent_id)
        kc = _get_knowledge_compiler(engine)
        res = kc.compile_from_walkthrough(
            walkthrough_artifact=walk,
            evidence_artifact=ev_art,
            rag_engine=getattr(engine, "organ65_rag", None),
            linked_brain_filename=str(_get_mmu(engine).active_brain or ""),
            domain=str((body or {}).get("domain") or "FRONTIER_VERIFIED"),
            organ78=_get_organ78(engine),
        )
        if res.get("ok") and hasattr(engine, "_record_dag_hop"):
            card = res.get("card") or {}
            engine._record_dag_hop(
                "Organ118_KnowledgeCompiler",
                str(card.get("title") or aid)[:56],
                f"{res.get('verdict')} | SHA:{card.get('card_sha16', '')}",
                kind="EPISTEMIC",
            )
        handler._send_json(200 if res.get("ok") else 422, res)
        return True

    if clean == "/api/agents/knowledge/delete":
        cid = str((body or {}).get("card_id") or "").strip()
        if not cid:
            handler._send_json(400, {"ok": False, "error": "Missing card_id"})
            return True
        res = _get_knowledge_compiler(engine).delete_card(cid)
        handler._send_json(200 if res.get("ok") else 404, res)
        return True

    if clean == "/api/agents/dbhub/query":
        hub = _get_db_hub(engine)
        mode = str((body or {}).get("mode") or "search").strip().lower()
        if mode == "cross_join":
            res = hub.cross_join_entity(
                accession=str((body or {}).get("accession") or "").strip(),
                smiles=str((body or {}).get("smiles") or "").strip(),
                terms=(body or {}).get("terms"),
                material=str((body or {}).get("material") or "").strip(),
                bioelectric=str((body or {}).get("bioelectric") or "").strip(),
                neuro_connectome=str((body or {}).get("neuro_connectome") or "").strip(),
                cybernetics=str((body or {}).get("cybernetics") or "").strip(),
                isotope_optic=str((body or {}).get("isotope_optic") or "").strip(),
            )
        else:
            res = hub.query(
                str((body or {}).get("query") or ""),
                domain=str((body or {}).get("domain") or "all"),
                terms=(body or {}).get("terms"),
                smiles=str((body or {}).get("smiles") or ""),
                limit=int((body or {}).get("limit") or 6),
            )
        handler._send_json(200, res)
        return True

    if clean == "/api/agents/dbhub/register":
        hub = _get_db_hub(engine)
        raw_src = str((body or {}).get("source_path") or "").strip()
        if not raw_src or raw_src.startswith("\\\\") or raw_src.startswith("//"):
            handler._send_json(400, {"ok": False, "error": "Provide a valid local file path under your user home or DB directory (UNC/network paths blocked)."})
            return True
        try:
            resolved = safe_resolve_under(Path.home().resolve(), raw_src)
        except Exception:
            try:
                resolved = safe_resolve_under(hub.db_dir, raw_src)
            except Exception:
                handler._send_json(403, {"ok": False, "error": "Source path must reside inside your user home directory or SYMBIOTE_DB_DIR."})
                return True
        names_resolved = None
        raw_names = str((body or {}).get("names_path") or "").strip()
        if raw_names:
            try:
                names_resolved = safe_resolve_under(Path.home().resolve(), raw_names)
            except Exception:
                handler._send_json(403, {"ok": False, "error": "names_path must reside inside your user home directory."})
                return True
        res = ingest_local_dataset(
            hub,
            source_path=resolved,
            pack_type=str((body or {}).get("pack_type") or "custom"),
            pack_id=str((body or {}).get("pack_id") or ""),
            names_path=names_resolved,
            max_rows=min(500_000, max(1, int((body or {}).get("max_rows") or 25_000))),
            dry_run=bool((body or {}).get("dry_run", True)),
        )
        handler._send_json(200 if res.get("ok") else 422, res)
        return True

    if clean == "/api/agents/abduction/diagnose":
        abd = _get_abduction_engine(engine)
        mode = str((body or {}).get("mode") or "hodge").strip().lower()
        if mode == "evaluate":
            prof = build_residual_profile(
                domain=str((body or {}).get("domain") or "GENERAL"),
                residuals=list((body or {}).get("residuals") or []),
                context_summary=str((body or {}).get("context_summary") or ""),
            )
            res = abd.evaluate_abduction_candidate(
                domain=str((body or {}).get("domain") or "GENERAL"),
                hypothesis=str((body or {}).get("hypothesis") or ""),
                formula=str((body or {}).get("formula") or ""),
                free_params=int((body or {}).get("free_params", 1)),
                residual_profile=prof,
                ood_cases=list((body or {}).get("ood_cases") or []),
                prose_context=str((body or {}).get("prose_context") or ""),
                simulator_scope=str((body or {}).get("simulator_scope") or ""),
            )
            handler._send_json(200, res)
            return True
        res = abd.diagnose_cohomological_obstruction(
            n_vertices=int((body or {}).get("n_vertices", 4)),
            edges=list((body or {}).get("edges") or [[0, 1], [1, 2], [0, 2], [2, 3], [0, 3]]),
            triangles=(body or {}).get("triangles"),
            edge_flow=(body or {}).get("edge_flow"),
            edge_unit=str((body or {}).get("edge_unit") or "log_odds_nats"),
            domain=str((body or {}).get("domain") or "GENERAL"),
        )
        handler._send_json(200 if res.get("ok") else 422, res)
        return True

    if clean == "/api/agents/immune/audit":
        mode = str((body or {}).get("mode") or "process").strip().lower()
        if mode == "pre_speech":
            res = evaluate_pre_speech_interrupt(
                df_m=float((body or {}).get("df_m", 0.398)),
                router_entropy=float((body or {}).get("router_entropy", 4.211)),
                context_tokens=int((body or {}).get("context_tokens", 39258)),
                layer_ei_profile=(body or {}).get("layer_ei_profile"),
            )
            handler._send_json(200, res)
            return True
        if mode == "canary":
            res = run_wireguard_canary_self_test(getattr(engine, "organ47_guard", None))
            handler._send_json(200, res)
            return True
        res = audit_reasoning_process(
            prompt_text=str((body or {}).get("prompt") or ""),
            answer_text=str((body or {}).get("answer") or ""),
            receipts=list((body or {}).get("receipts") or []),
            hodge_diag=(body or {}).get("hodge_diag"),
            organ78=_get_organ78(engine),
        )
        handler._send_json(200, res)
        return True

    if clean == "/api/agents/immune/cv_thermometer":
        res = evaluate_specific_heat_phase(
            cv_l23=float((body or {}).get("cv_l23", 6.805)),
            df_m=(float(body["df_m"]) if (body or {}).get("df_m") is not None else None),
            spatial_bimodality=(float(body["spatial_bimodality"]) if (body or {}).get("spatial_bimodality") is not None else None),
            tau_melt=float((body or {}).get("tau_melt", 6.0)),
            tau_trap=float((body or {}).get("tau_trap", 8.0)),
            model_family=str((body or {}).get("model_family") or "gemma4"),
        )
        handler._send_json(200, res)
        return True

    if clean == "/api/agents/mmu/multi_mount":
        mmu = _get_mmu(engine)
        res = mmu.mount_multi_cartridge(
            cartridges=list((body or {}).get("cartridges") or []),
            kv_scheme=str((body or {}).get("kv_scheme") or "phase_q2"),
            apply_swa_u1_rotation=bool((body or {}).get("apply_swa_u1_rotation", True)),
            anchor_tokens=int((body or {}).get("anchor_tokens", 32)),
        )
        handler._send_json(200 if res.get("ok") else 422, res)
        return True

    if clean == "/api/agents/mmu/belief_dial":
        mmu = _get_mmu(engine)
        m_name = str((body or {}).get("mind_name") or "").strip()
        if bool((body or {}).get("quarantine", False)):
            res = mmu.quarantine_mind(m_name, reason=str((body or {}).get("reason") or "wireguard_antigen_quarantine"))
        else:
            res = mmu.set_mind_chemical_potential(
                m_name,
                float((body or {}).get("mu_k", 0.0)),
                reason=str((body or {}).get("reason") or "belief_dial_update"),
            )
        if res.get("ok") and hasattr(engine, "_record_dag_hop"):
            engine._record_dag_hop(
                "CognitiveMMU_BeliefDial",
                f"{m_name}: mu={res.get('new_mu_k')}",
                f"muted={res.get('muted')} | SHA:{res.get('dial_sha16', '')}",
                kind="EPISTEMIC",
            )
        handler._send_json(200 if res.get("ok") else 400, res)
        return True

    if clean == "/api/agents/sleep/l4_plan":
        o56 = getattr(engine, "organ56_sleep", None)
        if o56 is None:
            from symbioteos.core.organ56_sleep_consolidation import Organ56SleepConsolidationEngine
            o56 = Organ56SleepConsolidationEngine()
        res = o56.plan_l4_sleep_consolidation(
            total_tokens=int((body or {}).get("total_tokens", 20121)),
            redundancy_score=float((body or {}).get("redundancy_score", 0.72)),
            requested_reduction_x=float((body or {}).get("requested_reduction_x", 4.0)),
            base_kv_scheme=str((body or {}).get("base_kv_scheme") or "phase_e8"),
            head_dim=int((body or {}).get("head_dim", 512)),
            use_unscaled_cauchy=bool((body or {}).get("use_unscaled_cauchy", False)),
        )
        handler._send_json(200 if res.get("ok") else 422, res)
        return True

    if clean == "/api/agents/homeostasis/audit":
        res = evaluate_morphogenetic_error(
            str((body or {}).get("prompt") or ""),
            str((body or {}).get("draft") or (body or {}).get("answer") or ""),
            list((body or {}).get("receipts") or []),
            vault_text=str((body or {}).get("vault_text") or ""),
            organ78=_get_organ78(engine),
        )
        handler._send_json(200, res)
        return True

    if clean == "/api/agents/router/frozen_test":
        assay = run_damaged_organ_resilience_assay(
            dispatch_fn=getattr(engine, "_dispatch_native_organ_call", None),
        )
        hygiene = verify_routing_manifest_hygiene()
        handler._send_json(200, {"ok": bool(assay.get("ok") and hygiene.get("ok")), "frozen_organ_assay": assay, "routing_hygiene": hygiene, "gpu_vram_mb": 0.0})
        return True

    if clean == "/api/agents/dbhub/sql":
        from symbioteos.core.organ123_sql_science_analyst import Organ123SQLScienceAnalyst
        o123 = getattr(engine, "organ123_sql_analyst", None)
        if o123 is None:
            o123 = Organ123SQLScienceAnalyst(db_dir=_get_db_hub(engine).db_dir)
            setattr(engine, "organ123_sql_analyst", o123)
        res = o123.execute_readonly_sql(
            sql=str((body or {}).get("sql") or ""),
            preset=str((body or {}).get("preset") or ""),
            max_rows=int((body or {}).get("max_rows") or 20),
            timeout_ms=int((body or {}).get("timeout_ms") or 1500),
        )
        code = 200 if res.get("ok") else (403 if res.get("verifier_status") == "BLOCKED_READONLY_FIREWALL" else 422)
        handler._send_json(code, res)
        return True

    if clean == "/api/agents/tournament/run":
        from symbioteos.core.hypothesis_tournament import run_hypothesis_tournament
        res = run_hypothesis_tournament(
            prompt_text=str((body or {}).get("prompt") or ""),
            candidates=list((body or {}).get("candidates") or []),
            receipts=list((body or {}).get("receipts") or []),
            rag_text=str((body or {}).get("rag_text") or ""),
        )
        handler._send_json(200, res)
        return True

    if clean == "/api/agents/iq/run":
        from symbioteos.core.symbiote_iq_crucible import run_symbiote_iq_cpu_sim
        res = run_symbiote_iq_cpu_sim(
            db_dir=_get_db_hub(engine).db_dir,
            record=bool((body or {}).get("record", True)),
            include_v113_frontier=bool((body or {}).get("extended", False)),
        )
        handler._send_json(200, res)
        return True

    if clean in ("/api/runtime/kv_profile", "/api/agents/runtime/kv_profile"):
        from symbioteos.core.runtime_kv_profile import save_kv_profile_preference
        pid = str((body or {}).get("profile_id") or (body or {}).get("profile") or "").strip()
        res = save_kv_profile_preference(pid)
        handler._send_json(200 if res.get("ok") else 400, {"version": __version__, **res})
        return True

    if clean == "/api/agents/iq/heldout/run":
        from symbioteos.core.heldout_generalization_crucible import run_heldout_crucible_cpu_exec
        res = run_heldout_crucible_cpu_exec(
            db_dir=_get_db_hub(engine).db_dir,
            record=bool((body or {}).get("record", True)),
        )
        handler._send_json(200, res)
        return True

    if clean == "/api/agents/neurophysics/live_ctrl":
        from symbioteos.core.silicon_neurophysics_bridge import reset_live_ctrl_file, write_live_ctrl_file
        b = body or {}
        q4 = getattr(engine, "qwen4", None)
        ctrl_p = getattr(getattr(q4, "silicon_bridge", None), "ctrl_path", None)
        if bool(b.get("reset", False)):
            res = reset_live_ctrl_file(ctrl_path=ctrl_p)
        else:
            layers_raw = b.get("qsa_layers")
            layers = [int(x) for x in layers_raw] if isinstance(layers_raw, (list, tuple)) else None
            res = write_live_ctrl_file(
                fp16_k_gain=float(b.get("fp16_k_gain", 1.0)),
                arch_mu=float(b.get("arch_mu", 0.0)),
                qsa_layers=layers,
                ctrl_path=ctrl_p,
            )
        if res.get("ok") and hasattr(engine, "_record_dag_hop"):
            engine._record_dag_hop(
                "SiliconNeurophysicsBridge_LiveCtrl",
                str(res.get("directive") or "")[:56],
                f"l35_warn={res.get('l35_superbus_warning')} | SHA:{res.get('ctrl_sha16', '')}",
                kind="EPISTEMIC",
            )
        handler._send_json(200, {"version": __version__, **res})
        return True

    if clean == "/api/agents/discover/run":
        from symbioteos.core.autonomous_discovery_loop import AutonomousDiscoveryLoop
        b = body or {}
        dl = getattr(engine, "_autonomous_discovery_loop", None)
        if dl is None:
            dl = AutonomousDiscoveryLoop(db_dir=_get_db_hub(engine).db_dir, organ78=_get_organ78(engine))
            setattr(engine, "_autonomous_discovery_loop", dl)
        use_llm = bool(b.get("use_llm", True))
        q4_arg = getattr(engine, "qwen4", None) if use_llm else None
        res = dl.run_discovery_mission(
            topic=str(b.get("topic") or b.get("goal") or b.get("query") or ""),
            qwen4_client=q4_arg,
            max_queries=int(b.get("max_queries") or 2),
            max_rounds=int(b.get("max_rounds") or 2),
            record_notebook=bool(b.get("record", True)),
        )
        if res.get("ok") and hasattr(engine, "_record_dag_hop"):
            engine._record_dag_hop(
                "Organ_AutonomousDiscoveryLoop",
                str(res.get("topic") or "")[:56],
                f"surv={res.get('survived_count')} fals={res.get('falsified_count')} | SHA:{res.get('proof_sha16', '')}",
                kind="EPISTEMIC",
            )
        handler._send_json(200 if res.get("ok") else 422, {"version": __version__, **res})
        return True

    if clean == "/api/agents/discover/promote":
        from symbioteos.core.autonomous_discovery_loop import AutonomousDiscoveryLoop
        b = body or {}
        dl = getattr(engine, "_autonomous_discovery_loop", None)
        if dl is None:
            dl = AutonomousDiscoveryLoop(db_dir=_get_db_hub(engine).db_dir, organ78=_get_organ78(engine))
            setattr(engine, "_autonomous_discovery_loop", dl)
        res = dl.promote_discovery(
            str(b.get("discovery_id") or "").strip(),
            rag_engine=getattr(engine, "organ65_rag", None) or getattr(engine, "rag_engine", None),
            knowledge_compiler=_get_knowledge_compiler(engine),
        )
        handler._send_json(200 if res.get("ok") else 422, {"version": __version__, **res})
        return True

    if clean == "/api/agents/neurophysics/anomia":
        from symbioteos.core.anomic_decoupling_firewall import (
            compute_four_cell_sheaf,
            evaluate_anomic_decoupling,
            plan_live_neurophysics_actuation,
        )
        b = body or {}
        ep = float(b.get("early_presence", 0.85))
        dp = float(b.get("deep_payload", 0.20))
        mc = float(b.get("mamba_conf", 0.78))
        ng = float(b.get("npu_db_grounding", 0.88))
        df_m = float(b["df_m"]) if b.get("df_m") is not None else None
        h_r = float(b["router_entropy"]) if b.get("router_entropy") is not None else None
        cv_v = float(b["cv_l23"]) if b.get("cv_l23") is not None else None
        an = evaluate_anomic_decoupling(
            early_presence=ep,
            deep_payload=dp,
            df_m=df_m,
            router_entropy=h_r,
            cv_l23=cv_v,
            telemetry_mode=str(b.get("telemetry_mode") or "CPU_SIMULATION"),
        )
        sh4 = compute_four_cell_sheaf(early_presence=ep, deep_payload=dp, mamba_conf=mc, npu_db_grounding=ng)
        act = plan_live_neurophysics_actuation(
            anomia_eval=an,
            sheaf_4cell=sh4,
            df_m=df_m,
            cv_l23=cv_v,
            antigen_cartridge=str(b.get("antigen_cartridge") or ""),
        )
        handler._send_json(200, {
            "ok": True,
            "version": __version__,
            "anomic_firewall": an,
            "four_cell_sheaf": sh4,
            "actuation_plan": act,
            "gpu_vram_mb": 0.0,
        })
        return True

    return False
