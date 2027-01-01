"""Localhost HTTP + SSE API routes, CSRF/session token guards, and jailed /static/ asset serving."""
from __future__ import annotations

import base64
import http.server
import json
import math
import os
import re
import secrets
import socketserver
import threading
import time
import traceback
import urllib.parse
from pathlib import Path
from typing import Any

import numpy as np

from symbioteos.core.ablation_northstar_v25 import run_ablation_and_northstar_audit
from symbioteos.core.law27_adaptive_trinity import CounterfactualReplayAuditor
from symbioteos.core.law32_sheaf_conformal_arbiter import ClosedLoopSelfModulatingEProcess
from symbioteos.core.law33_unknown_shift_conformal_cas import CompositeUnknownShiftEProcess
from symbioteos import SYMBIOTE_VERSION_SHORT
from symbioteos.core.mamba_fast_scan import fast_mamba_scan_status
from symbioteos.core.organ31_router_xray import Organ30EpistemicNullGate
from symbioteos.core.organ45_reflexion_redteam import Organ45AdversarialCrucibleCalibrator
from symbioteos.core.organ49_typed_composition import Organ49TypedCompositionBus
from symbioteos.core.organ58_verified_missions import build_signed_sleep_digest
from symbioteos.core.ovip_protocol_v14 import (
    HardwareAutoProfiler,
    OvernightLabDaemon,
    SymProofBundle,
)
from symbioteos.core.visual_organs_v16 import Organ38ChartPlotter
from symbioteos.dna_lab_routes import handle_dna_get, handle_dna_post
from symbioteos.recursive_agent_routes import handle_agents_get, handle_agents_post
from symbioteos.imagine_engine.http_api import handle_imagine_get, handle_imagine_post
from symbioteos.local_security import (
    MAX_JSON_BODY_BYTES,
    is_trusted_host as _sec_is_trusted_host,
    is_trusted_local_request as _sec_is_trusted_local_request,
    is_trusted_origin as _sec_is_trusted_origin,
    safe_resolve_under,
    verify_session_token,
)
from symbioteos.runtime_paths import (
    CALIBRATION_LOG_PATH,
    HOST,
    MEDIA_DIR,
    MEMORY_DIR,
    MERKLE_LEDGER_PATH,
    PORT,
    PORTAL_HTML_PATH,
    QWEN4_HOST_LABEL,
    REPO,
)
from symbioteos.workspace_agent import mine_blindspot_clusters

STATIC_MIME_MAP: dict[str, str] = {
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".ico": "image/x-icon",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".ttf": "font/ttf",
}
_SAFE_STATIC_NAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
_SAFE_VENDOR_REL_RE = re.compile(r"^[A-Za-z0-9._/-]{1,220}$")


def _offline_vendor_roots() -> list[Path]:
    roots: list[Path] = []
    env_v = os.environ.get("SYMBIOTE_VENDOR_DIR", "").strip()
    if env_v:
        roots.append(Path(env_v))
    local_app = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")) / "SymbioteOS" / "vendor"
    roots.append(local_app)
    roots.append(PORTAL_HTML_PATH.parent / "vendor")
    return roots


def _safe_resolve_vendor_rel(base_dir: Path, rel_path: str) -> Path | None:
    """Resolve a relative vendor asset path (1..4 segments) strictly inside base_dir, rejecting traversal and symlinks."""
    if not rel_path or "\x00" in rel_path or "\\" in rel_path or ".." in rel_path:
        return None
    parts = [p for p in rel_path.split("/") if p != ""]
    if not (1 <= len(parts) <= 4) or "/".join(parts) != rel_path:
        return None
    base = base_dir.resolve()
    cur = base
    for seg in parts:
        if seg in (".", "..") or not _SAFE_STATIC_NAME_RE.fullmatch(seg):
            return None
        cur = cur / seg
        if cur.is_symlink():
            return None
    try:
        resolved = cur.resolve()
    except OSError:
        return None
    if not resolved.is_relative_to(base) or not resolved.is_file():
        return None
    return resolved


def _is_trusted_local_origin(host_hdr: str, origin_hdr: str, *, server_port: int | None = None) -> bool:
    """Reject cross-site DNS-rebinding or cross-port browser CSRF requests to localhost."""
    port = int(server_port) if server_port is not None else int(PORT)
    if not _sec_is_trusted_host(host_hdr, port):
        return False
    return _sec_is_trusted_origin(origin_hdr, port)


def _inject_portal_session_token(html_bytes: bytes, session_token: str) -> bytes:
    """Inject a scoped fetch wrapper into the portal HTML so same-origin POSTs include X-Symbiote-Token."""
    tok_js = json.dumps(session_token)
    snippet = (
        "<script>(function(){"
        f"const _t={tok_js};let _cur=_t;"
        "const _f=window.fetch.bind(window);"
        "async function _resync(){try{const r=await _f('/',{cache:'no-store'});if(!r.ok)return false;"
        "const h=await r.text();const m=h.match(/const _t=\"([^\"]+)\"/);"
        "if(m&&m[1]){_cur=m[1];return true;}}catch(_e){}return false;}"
        "window.fetch=function(input,init){"
        "try{"
        "const u=typeof input==='string'?input:(input&&input.url?input.url:'');"
        "const resolved=new URL(u,window.location.href);"
        "const method=((init&&init.method)||(input&&input.method)||'GET').toUpperCase();"
        "if(resolved.origin===window.location.origin&&method!=='GET'&&method!=='HEAD'){"
        "const mk=()=>{const next=Object.assign({},init||{});"
        "const hdrs=new Headers(next.headers||(input&&input.headers)||undefined);"
        "hdrs.set('X-Symbiote-Token',_cur);next.headers=hdrs;return next;};"
        "return _f(input,mk()).then(async(res)=>{"
        "if(res.status===403&&await _resync()){return _f(input,mk());}"
        "return res;});"
        "}"
        "}catch(_e){}"
        "return _f(input,init);"
        "};"
        "})();</script>"
    ).encode("utf-8")
    marker = b"</head>"
    idx = html_bytes.lower().find(marker)
    if idx >= 0:
        return html_bytes[:idx] + snippet + html_bytes[idx:]
    return snippet + html_bytes


def make_handler(engine: Any, *, session_token: str | None = None):
    active_token = session_token or secrets.token_urlsafe(32)

    class Handler(http.server.BaseHTTPRequestHandler):
        session_token: str = active_token

        def log_message(self, fmt: str, *args: Any) -> None:
            msg = fmt % args
            if '"GET /api/os/vitals HTTP/' in msg and ' 200 ' in msg:
                return
            print(f"[HTTP] {self.address_string()} - {msg}", flush=True)

        def _is_trusted_request(self) -> bool:
            addr = getattr(self.server, "server_address", (HOST, PORT))
            return _sec_is_trusted_local_request(self.headers, int(addr[1]), bound_host=str(addr[0]))

        def end_headers(self) -> None:
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            super().end_headers()

        def _send_json(self, code: int, obj: dict[str, Any]) -> None:
            raw = json.dumps(obj).encode("utf-8")
            self._send_raw_json(code, raw)

        def _send_raw_json(self, code: int, raw: bytes) -> None:
            try:
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.close_connection = True
                self.wfile.write(raw)
            except (ConnectionAbortedError, BrokenPipeError, ConnectionResetError):
                return

        def do_GET(self) -> None:
            if not self._is_trusted_request():
                self._send_json(403, {"ok": False, "error": "Forbidden: untrusted Host or cross-origin request"})
                return
            path_only = self.path.split("?", 1)[0]
            if path_only == "/favicon.ico":
                ico_p = PORTAL_HTML_PATH.parent / "symbioteos.ico"
                if ico_p.is_file():
                    raw_ico = ico_p.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", "image/x-icon")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Content-Length", str(len(raw_ico)))
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.close_connection = True
                    self.wfile.write(raw_ico)
                    return
                self.send_response(204)
                self.end_headers()
                return
            if path_only.startswith("/static/vendor/"):
                rel_v = urllib.parse.unquote(path_only[len("/static/vendor/"):]).lstrip("/")
                if (
                    not _SAFE_VENDOR_REL_RE.fullmatch(rel_v)
                    or ".." in rel_v
                    or "\\" in rel_v
                    or "//" in rel_v
                ):
                    self._send_json(403, {"ok": False, "error": "Forbidden vendor asset path"})
                    return
                target = None
                for vroot in _offline_vendor_roots():
                    if not vroot.is_dir():
                        continue
                    cand = _safe_resolve_vendor_rel(vroot, rel_v)
                    if cand is not None:
                        target = cand
                        break
                if target is None:
                    self.send_error(404)
                    return
                mime = STATIC_MIME_MAP.get(target.suffix.lower())
                if not mime:
                    self.send_error(404)
                    return
                raw_asset = target.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", mime)
                self.send_header("Cache-Control", "public, max-age=86400")
                self.send_header("Content-Length", str(len(raw_asset)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.close_connection = True
                self.wfile.write(raw_asset)
                return
            if path_only.startswith("/static/"):
                rel_name = urllib.parse.unquote(path_only[len("/static/"):])
                if not _SAFE_STATIC_NAME_RE.fullmatch(rel_name) or ".." in rel_name or "/" in rel_name or "\\" in rel_name:
                    self._send_json(403, {"ok": False, "error": "Forbidden static asset path"})
                    return
                portal_root = PORTAL_HTML_PATH.parent.resolve()
                target = (portal_root / rel_name).resolve()
                if target.parent != portal_root or not target.is_file():
                    self.send_error(404)
                    return
                mime = STATIC_MIME_MAP.get(target.suffix.lower())
                if not mime:
                    self.send_error(404)
                    return
                raw_asset = target.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", mime)
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(raw_asset)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.close_connection = True
                self.wfile.write(raw_asset)
                return
            if path_only == "/api/boot":
                self._send_json(200, engine.get_boot_state())
                return
            if path_only in ("/", "/index.html"):
                boot_p = PORTAL_HTML_PATH.parent / "booting.html"
                html_src = PORTAL_HTML_PATH if (getattr(engine, "ready", True) or not boot_p.is_file()) else boot_p
                raw = _inject_portal_session_token(html_src.read_bytes(), active_token)
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header(
                    "Content-Security-Policy",
                    "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                    "img-src 'self' data: blob:; connect-src 'self'; frame-src 'self'; object-src 'none'; "
                    "base-uri 'none'; form-action 'self';",
                )
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.close_connection = True
                self.wfile.write(raw)
                return
            if self.path == "/api/sleep/status":
                self._send_json(200, engine.organ56_sleep.snapshot())
                return
            if path_only == "/api/status":
                now_ts = time.perf_counter()
                fresh = "fresh=1" in self.path
                st_cache = getattr(engine, "_status_json_cache", None)
                if (
                    (not fresh)
                    and getattr(engine, "ready", False)
                    and isinstance(st_cache, tuple)
                    and len(st_cache) == 2
                    and (now_ts - float(st_cache[0])) < 1.5
                ):
                    self._send_raw_json(200, st_cache[1])
                    return
                turbo_k4 = os.environ.get("SYMBIOTE_TURBO_K4", "0") == "1"
                media_items = []
                if MEDIA_DIR.exists():
                    for p in sorted(MEDIA_DIR.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True)[:24]:
                        if p.is_file() and p.suffix.lower() in (".svg", ".png", ".html", ".wav", ".stl", ".obj"):
                            suf = p.suffix.lower()
                            mkind = (
                                "image_png" if suf == ".png" else
                                "widget_html" if suf == ".html" else
                                "audio_wav" if suf == ".wav" else
                                "cad_stl" if suf == ".stl" else
                                "cad_obj" if suf == ".obj" else "svg"
                            )
                            media_items.append({
                                "filename": p.name,
                                "kind": mkind,
                                "url": f"/api/media/{p.name}",
                                "bytes": p.stat().st_size,
                            })
                status_payload = {
                    "version": SYMBIOTE_VERSION_SHORT,
                    "ready": engine.ready,
                    "boot": engine.get_boot_state(),
                    "boot_coherence": getattr(engine, "boot_coherence", None) or (engine.run_boot_coherence_check() if hasattr(engine, "run_boot_coherence_check") else {}),
                    "structured_telemetry": getattr(engine, "last_structured_telemetry", None) or {},
                    "load_sec": engine.load_sec,
                    "turbo_k4": turbo_k4,
                    "mpu_55b_cone_free": engine.mpu_55b_cone_free,
                    "gpu_owner": (
                        f"{QWEN4_HOST_LABEL} (Exclusive GPU, -c {getattr(engine.qwen4, 'ctx_size', 32768)} "
                        f"-ctk {getattr(engine.qwen4, 'kv_k', getattr(engine.qwen4, 'kv_type', 'f16'))} "
                        f"-ctv {getattr(engine.qwen4, 'kv_v', getattr(engine.qwen4, 'kv_type', 'f16'))} "
                        f"-ub {getattr(engine.qwen4, 'ubatch_size', 512)} --cache-reuse {getattr(engine.qwen4, 'cache_reuse', 256)} "
                        f"-t {getattr(engine.qwen4, 'llama_threads', 8)}, {'k=4 Turbo' if turbo_k4 else 'k=8 Full'}, "
                        f"{('Engine v6.0 CompactIdx=' + str(getattr(engine.qwen4, 'idx_type', 'q8_0')) + ' Frontier=' + (('W' + str(getattr(engine.qwen4, 'frontier_window', 0))) if int(getattr(engine.qwen4, 'frontier_window', 0) or 0) > 0 else 'MultiSlot') + (' WF=' + str(getattr(engine.qwen4, 'waterfill_preset', '')) if getattr(engine.qwen4, 'waterfill_preset', '') else '') + ' MMSE-Eq=ON, ') if getattr(engine.qwen4, 'engine_v6_active', False) else ''}"
                        f"{('DFlash-2 K*=' + str(getattr(engine.qwen4, 'spec_n_max', 3)) + ' p_split=' + format(float(getattr(engine.qwen4, 'spec_p_split', 0.0)), '.2f')) if getattr(engine.qwen4, 'dflash2_active', False) else 'Plain Decode'}, "
                        f"Two-Axis 1-alpha/F_inv Radar + Law 34/35/37/38/39)"
                    ),
                    "phase_engine_v6": engine.qwen4.hippocampus_runtime_snapshot() if hasattr(engine.qwen4, "hippocampus_runtime_snapshot") else {},
                    "cospeculative_engine": engine.qwen4.cospeculative_snapshot() if hasattr(engine.qwen4, "cospeculative_snapshot") else {},
                    "sparse_compute": engine.sparse_compute.snapshot() if hasattr(engine, "sparse_compute") else {},
                    "bifurcation_radar": engine.bifurcation_radar.snapshot() if hasattr(engine, "bifurcation_radar") else {},
                    "organ72_evolve": engine.organ72_evolve.snapshot() if hasattr(engine, "organ72_evolve") else {},
                    "organ72_jobs": engine.organ72_jobs.snapshot() if hasattr(engine, "organ72_jobs") else {},
                    "organ56_skills": engine.organ56_skills.snapshot() if hasattr(engine, "organ56_skills") else {},
                    "cortex_sleep_gate": engine.cortex_sleep_ledger.snapshot() if hasattr(engine, "cortex_sleep_ledger") else {},
                    "titans_fast_memory": engine.titans_memory.snapshot() if hasattr(engine, "titans_memory") else {},
                    "organ102_formal": engine.organ102_formal.snapshot() if hasattr(engine, "organ102_formal") else {},
                    "organ103_bionet": engine.organ103_bionet.snapshot() if hasattr(engine, "organ103_bionet") else {},
                    "organ104_cybernetic": engine.organ104_cybernetic.snapshot() if hasattr(engine, "organ104_cybernetic") else {},
                    "organ105_motifs": engine.organ105_motifs.snapshot() if hasattr(engine, "organ105_motifs") else {},
                    "organ106_genomics": engine.organ106_genomics.status_snapshot() if hasattr(engine, "organ106_genomics") else {},
                    "organ107_organism": engine.organ107_organism.status_snapshot() if hasattr(engine, "organ107_organism") else {},
                    "organ108_infogame": engine.organ108_infogame.status_snapshot() if hasattr(engine, "organ108_infogame") else {},
                    "organ109_holonomy": engine.organ109_holonomy.status_snapshot() if hasattr(engine, "organ109_holonomy") else {},
                    "organ117_phase_lattice": engine.organ117_phase_lattice.status_snapshot() if hasattr(engine, "organ117_phase_lattice") else {},
                    "organ118_recursive_agents": engine.organ118_recursive_agents.status_snapshot() if hasattr(engine, "organ118_recursive_agents") else {},
                    "organ119_number_theory": engine.organ119_number_theory.status_snapshot() if hasattr(engine, "organ119_number_theory") else {},
                    "organ120_systems_kernel": engine.organ120_systems_kernel.status_snapshot() if hasattr(engine, "organ120_systems_kernel") else {},
                    "organ121_causal_stats": engine.organ121_causal_stats.status_snapshot() if hasattr(engine, "organ121_causal_stats") else {},
                    "organ122_energy_climate": engine.organ122_energy_climate.status_snapshot() if hasattr(engine, "organ122_energy_climate") else {},
                    "organ_registry": engine.organ_registry.snapshot() if hasattr(engine, "organ_registry") else {},
                    "topological_immune": engine.topological_immune.snapshot() if hasattr(engine, "topological_immune") else {},
                    "cognitive_epigenome": engine.cognitive_epigenome.snapshot(registry=getattr(engine, "organ_registry", None)) if hasattr(engine, "cognitive_epigenome") else {},
                    "llama_watchdog": engine.qwen4.watchdog_snapshot() if hasattr(engine.qwen4, "watchdog_snapshot") else {},
                    "scidash": engine.scidash_state.snapshot() if hasattr(engine, "scidash_state") else {},
                    "vasi_scorecard": engine.compute_vasi_scorecard_live() if hasattr(engine, "compute_vasi_scorecard_live") else {},
                    "cpu_sidecar": f"{engine.mamba_model_id.split('/')[-1]} L2-FastScan BF16 48L + 64D Bus + Law 38-39 + Organ 57-63 Precision & Z13 Governor + PEGASUS Suite (0 MB GPU VRAM)",
                    "fast_mamba_scan": fast_mamba_scan_status(),
                    "cognitive_bus": engine.cognitive_bus.snapshot(),
                    "claim_audits_caught_total": engine.claim_audits_caught_total,
                    "last_claim_audit": engine.last_claim_audit,
                    "pegasus_agent": engine.pegasus_tools.snapshot(),
                    "organ57_foresight": engine.organ57_foresight.snapshot(),
                    "organ58_missions": engine.organ58_missions.snapshot(),
                    "law38_actuation": engine.law38_sheaf_act.snapshot(),
                    "outcome_calibration": engine.outcome_calibrator.last_report,
                    "organ59_branch": engine.organ59_branch.snapshot(),
                    "organ60_inquiry": engine.organ60_inquiry.snapshot(),
                    "organ61_auditor": engine.organ61_auditor.snapshot(),
                    "organ62_lab": engine.organ62_lab.snapshot(),
                    "organ63_governor": engine.organ63_governor.snapshot(),
                    "organ64_probe": engine.organ64_probe.snapshot(),
                    "organ_lifecycle": engine.organ_lifecycle.snapshot(),
                    "xdna2_npu": engine.xdna2_npu.status_snapshot(),
                    "organ65_rag": engine.organ65_rag.snapshot(),
                    "organ65_witness": engine.organ65_witness.snapshot(),
                    "whisper_stt": engine.whisper_stt.snapshot(),
                    "organ66_critic": engine.organ66_critic.snapshot(),
                    "container_probe": engine.container_probe.snapshot(engine=engine, probe_llama=False),
                    "state_observatory": engine.organ66_critic.observatory.snapshot(),
                    "organ68_observer": engine.organ68_observer.snapshot(),
                    "organ70_sight": engine.organ70_sight.status_snapshot(),
                    "organ96_salience": engine.organ96_salience.status_snapshot(),
                    "organ97_forensic": engine.organ97_forensic.status_snapshot(),
                    "organ98_creative": engine.organ98_creative.status_snapshot(),
                    "organ99_acoustic": engine.organ99_acoustic.status_snapshot(),
                    "organ100_cad": engine.organ100_cad.status_snapshot(),
                    "organ101_analogy": engine.organ101_analogy.status_snapshot(),
                    "imagine_batches": engine.list_imagine_batches(),
                    "polymath_organs": {
                        "organ73_chem": engine.organ73_chem.status_snapshot(),
                        "organ74_bio": engine.organ74_bio.status_snapshot(),
                        "organ75_quantum": engine.organ75_quantum.status_snapshot(),
                        "organ76_formal": engine.organ76_formal.status_snapshot(),
                        "organ77_causal": engine.organ77_causal.status_snapshot(),
                        "organ78_meta": engine.organ78_meta.status_snapshot(),
                    },
                    "last_mamba_ms": engine.last_mamba_ms,
                    "history_distill": engine.last_history_distill,
                    "law33_unknown_shift": engine.law33_eproc.snapshot(),
                    "law33_mri": engine.law33_mri_eproc.snapshot(),
                    "cortex_mri": engine.organ50_mri.last_mri,
                    "cymatics": engine.organ51_cymatics.last_field or engine.organ51_cymatics.compute_state(),
                    "self_model": {**(engine.last_self_model or {}), **engine.organ52_self_model.snapshot()},
                    "episodic_memory": engine.organ53_episodic.summary(),
                    "shadow_instinct": engine.organ54_instinct.snapshot(),
                    "user_predictor": engine.organ55_predictor.snapshot(),
                    "sleep_consolidation": engine.organ56_sleep.snapshot(),
                    "domain_reliability": engine.domain_ledger.snapshot(),
                    "media_count": len(media_items),
                    "media_files": media_items,
                    "mamba_model_id": engine.mamba_model_id,
                    "mamba_num_layers": int(getattr(engine, "mamba_num_layers", 48 if "370m" in str(engine.mamba_model_id) else 24)),
                    "mamba_anchor_layer": engine.mamba_anchor_layer,
                    "mamba_mpu_loaded": engine.mpu_mamba is not None,
                    "mamba_mpu_temp": engine.mamba_mpu_temp,
                    "law26": {
                        "calibrated": engine.law26.calibrated,
                        "raw_mean_cos": round(engine.law26.benign_mean_cos_raw, 4),
                        "law26_mean_cos": round(engine.law26.benign_mean_cos_law26, 4),
                        "sink_coords": engine.law26.sink_coords,
                        "tau_floor": round(engine.law26_tau_floor, 4),
                    },
                    "law29": {
                        "wire_sentinel_calibrated": engine.wire_sentinel_l29.calibrated,
                        "benign_sink_coords": engine.wire_sentinel_l29.benign_sink_coords[:20],
                        "calibration_sha256": engine.wire_sentinel_l29.calibration_sha256,
                        "e_process": engine.e_process.snapshot(),
                        "hedge": engine.copula_hedge.snapshot(),
                        "venn_abers_n": len(engine.venn_abers.scores),
                    },
                    "law30": {
                        "mondrian_coverage": engine.mondrian_cal.coverage_and_bias_report(),
                        "sr_3ch": engine.sr_detector.snapshot(),
                        "copula_hedge": engine.copula_hedge.snapshot(),
                        "organ43_calibrated": engine.organ43_hyp.calibrated,
                        "organ43_metrics": engine.organ43_hyp.metrics,
                        "organ44_calibrated": engine.organ44_lookahead.calibrated,
                        "organ44_metrics": engine.organ44_lookahead.metrics,
                        "self_heals_total": engine.self_heals_total,
                        "refrain_stops_total": engine.refrain_stops_total,
                        "mti_interrupts_total": engine.mti_interrupts_total,
                        "mti_verified_total": engine.mti_verified_total,
                    },
                    "law31_sheaf": engine.last_sheaf,
                    "law32_sheaf_conformal": engine.last_law32,
                    "closed_loop_eproc": engine.closed_loop_eproc.snapshot(),
                    "organ48_arbiter": engine.last_arbiter,
                    "organ49_recipes_count": len(Organ49TypedCompositionBus.list_recipes()),
                    "throttler": engine.slot_throttler.snapshot(),
                    "memory_palace": engine.memory_palace.summary(),
                    "spoof_blocks_total": engine.spoof_blocks_total,
                    "intent_stats": engine.get_intent_stats(),
                    "workspace_root": str(engine.workspace_agent.root),
                    "workspace_proposals": engine.workspace_agent.list_proposals(),
                    "dag_hops": engine.hop_counter,
                    "dag_root": engine.dag.summary()["root_hash"],
                    "dag_valid": engine.dag.verify_merkle_chain(),
                    "dag_log": engine.dag_log[-30:],
                    "sleep_harvest_count": len(engine.sleep_harvest),
                    "sleep_harvest": engine.sleep_harvest[-20:],
                    "blind_spot_count": len(engine.org18.blind_spot_buffer.events),
                    "blind_spots": engine.org18.blind_spot_buffer.events[-20:],
                    "genesis_count": len(engine.genesis_organs),
                    "genesis_organs": engine.genesis_organs[-25:],
                    "turn_history": engine.turn_history[-40:],
                    "turn_blackboard": engine.turn_blackboard.snapshot(),
                    "missions": engine.mission_engine.missions[-20:],
                    "mission_count": len(engine.mission_engine.missions),
                    "calibration_stats": engine.get_calibration_stats(),
                    "sessions": engine.list_sessions(),
                    "memory_count": len(engine.semantic_memories),
                    "memories": [
                        {"id": m["id"], "text": m["text"], "tag": m.get("tag", "mem"), "sha": m.get("sha", ""), "ts": m.get("ts", "")}
                        for m in engine.semantic_memories[-20:]
                    ],
                }
                raw_status = json.dumps(status_payload).encode("utf-8")
                if getattr(engine, "ready", False):
                    engine._status_json_cache = (now_ts, raw_status)
                self._send_raw_json(200, raw_status)
                return
            if self.path == "/api/compose/recipes":
                self._send_json(200, {
                    "ok": True,
                    "registry": Organ49TypedCompositionBus.get_registry(),
                    "recipes": Organ49TypedCompositionBus.list_recipes(),
                })
                return
            if self.path == "/api/merkle/verify":
                self._send_json(200, {
                    "ok": True,
                    "dag_valid": engine.dag.verify_merkle_chain(),
                    "dag_hops": engine.hop_counter,
                    "dag_root": engine.dag.summary()["root_hash"],
                    "mondrian_ledger": engine.mondrian_cal.coverage_and_bias_report(),
                    "palace_summary": engine.memory_palace.summary(),
                    "verified_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                })
                return
            if self.path == "/api/xray/atlas":
                self._send_json(200, engine.organ31.get_atlas_summary())
                return
            if self.path == "/api/xray/mri":
                self._send_json(200, {
                    "ok": True,
                    "cortex_mri": engine.organ50_mri.last_mri,
                    "law33_mri": engine.law33_mri_eproc.snapshot(),
                    "receipt": engine.organ50_mri.render_organ_receipt(),
                })
                return
            if self.path == "/api/cymatics/field":
                cym = engine.organ51_cymatics.last_field or engine.organ51_cymatics.compute_state()
                self._send_json(200, {
                    "ok": True,
                    "cymatics": cym,
                    "receipt": engine.organ51_cymatics.render_organ_receipt(out_dir=None),
                })
                return
            if self.path == "/api/self_model/summary":
                sm = {**(engine.last_self_model or {}), **engine.organ52_self_model.snapshot()}
                self._send_json(200, {
                    "ok": True,
                    "self_model": sm,
                    "receipt": engine.organ52_self_model.render_organ_receipt(),
                })
                return
            if self.path == "/api/episodic/summary":
                self._send_json(200, {
                    "ok": True,
                    "episodic": engine.organ53_episodic.summary(),
                    "receipt": engine.organ53_episodic.render_organ_receipt(),
                })
                return
            if self.path == "/api/instinct/summary":
                self._send_json(200, {
                    "ok": True,
                    "instinct": engine.organ54_instinct.snapshot(),
                    "receipt": engine.organ54_instinct.render_organ_receipt(),
                })
                return
            if self.path == "/api/telemetry/reliability":
                self._send_json(200, CounterfactualReplayAuditor.compute_reliability_report(engine.calibration_log))
                return
            if self.path == "/api/palace/summary":
                self._send_json(200, {
                    "ok": True,
                    "summary": engine.memory_palace.summary(),
                    "nodes": [
                        {k: v for k, v in n.items() if k != "emb"}
                        for n in engine.memory_palace.nodes[-25:]
                    ],
                    "causal_entries": engine.memory_palace.causal_entries[-25:],
                })
                return
            if self.path == "/api/doctor":
                self._send_json(200, HardwareAutoProfiler.profile())
                return
            if self.path == "/api/agent/state":
                self._send_json(200, {"ok": True, **engine.pegasus_tools.snapshot()})
                return
            if self.path == "/api/agent/monitor":
                self._send_json(200, engine.pegasus_tools.monitor_host())
                return
            if self.path == "/api/foresight/status":
                self._send_json(200, {"ok": True, "foresight": engine.organ57_foresight.snapshot(), "receipt": engine.organ57_foresight.render_organ_receipt()})
                return
            if self.path == "/api/missions/constellation":
                self._send_json(200, {"ok": True, **engine.organ58_missions.constellation_payload(engine.dag_log)})
                return
            if self.path == "/api/sleep/digest":
                dig = build_signed_sleep_digest(
                    sleep_snap=engine.organ56_sleep.snapshot(),
                    episodic_summary=engine.organ53_episodic.summary(),
                    predictor_snap=engine.organ55_predictor.snapshot(),
                    genome_snap=engine.pegasus_tools.genome_store.snapshot(),
                    out_path=None,
                )
                self._send_json(200, {"ok": True, "digest": dig})
                return
            if self.path == "/api/inquiry/status":
                self._send_json(200, {
                    "ok": True,
                    "version": "39.0",
                    "organ60_inquiry": engine.organ60_inquiry.snapshot(),
                    "receipt": engine.organ60_inquiry.render_organ_receipt(),
                })
                return
            if self.path == "/api/discovery/templates":
                self._send_json(200, {
                    "ok": True,
                    "version": "39.0",
                    **engine.organ62_lab.snapshot(),
                })
                return
            if self.path == "/api/actuation/status":
                self._send_json(200, {
                    "ok": True,
                    "version": "39.0",
                    "law38_actuation": engine.law38_sheaf_act.snapshot(),
                    "outcome_calibration": engine.outcome_calibrator.last_report,
                    "organ59_branch": engine.organ59_branch.snapshot(),
                    "organ60_inquiry": engine.organ60_inquiry.snapshot(),
                    "organ61_auditor": engine.organ61_auditor.snapshot(),
                    "organ62_lab": engine.organ62_lab.snapshot(),
                    "organ63_governor": engine.organ63_governor.snapshot(),
                    "organ64_probe": engine.organ64_probe.snapshot(),
                    "organ_lifecycle": engine.organ_lifecycle.snapshot(),
                    "fast_mamba_scan": fast_mamba_scan_status(),
                    "last_mamba_ms": engine.last_mamba_ms,
                    "history_distill": engine.last_history_distill,
                    "episodic_memory": engine.organ53_episodic.summary(),
                    "receipt": engine.organ59_branch.render_organ_receipt(law38_snap=engine.law38_sheaf_act.snapshot()),
                })
                return
            if self.path == "/api/governor/status":
                self._send_json(200, {
                    "ok": True,
                    "version": "39.0",
                    "organ63_governor": engine.organ63_governor.snapshot(),
                    "receipt": engine.organ63_governor.render_organ_receipt(),
                })
                return
            if self.path == "/api/os/vitals":
                self._send_json(200, engine.organ63_governor.sample_os_vitals(engine=engine))
                return
            if self.path == "/api/blackboard":
                self._send_json(200, {"ok": True, "turn_blackboard": engine.turn_blackboard.snapshot()})
                return
            if self.path == "/api/organ64/status":
                self._send_json(200, {
                    "ok": True,
                    "organ64_probe": engine.organ64_probe.snapshot(),
                    "temporal_validation": engine.organ64_probe.evaluate_temporal_validation(),
                    "receipt": engine.organ64_probe.render_organ_receipt(),
                })
                return
            if self.path == "/api/lifecycle/status":
                self._send_json(200, {
                    "ok": True,
                    "organ_lifecycle": engine.organ_lifecycle.snapshot(),
                    "governor": engine.organ63_governor.snapshot(),
                })
                return
            if self.path == "/api/npu/status":
                self._send_json(200, {
                    "ok": True,
                    "version": "48.0",
                    "xdna2_npu": engine.xdna2_npu.status_snapshot(),
                    "organ65_rag": engine.organ65_rag.snapshot(),
                    "organ65_witness": engine.organ65_witness.snapshot(),
                    "whisper_stt": engine.whisper_stt.snapshot(),
                })
                return
            if self.path == "/api/container/probe":
                self._send_json(200, engine.container_probe.snapshot(engine=engine, probe_llama=True))
                return
            if self.path == "/api/critic/status":
                self._send_json(200, engine.organ66_critic.snapshot())
                return
            if self.path == "/api/observatory/trace":
                self._send_json(200, engine.organ66_critic.observatory.snapshot())
                return
            if self.path == "/api/meta/observer":
                self._send_json(200, engine.organ68_observer.snapshot())
                return
            if self.path == "/api/research/telemetry":
                self._send_json(200, {"ok": True, "version": SYMBIOTE_VERSION_SHORT, **engine.organ92_telemetry.status_snapshot()})
                return
            if self.path == "/api/vision/status":
                self._send_json(200, {
                    "ok": True,
                    "version": SYMBIOTE_VERSION_SHORT,
                    "organ70_sight": engine.organ70_sight.status_snapshot(),
                    "organ96_salience": engine.organ96_salience.status_snapshot(),
                    "organ97_forensic": engine.organ97_forensic.status_snapshot(),
                    "organ98_creative": engine.organ98_creative.status_snapshot(),
                    "organ99_acoustic": engine.organ99_acoustic.status_snapshot(),
                    "organ100_cad": engine.organ100_cad.status_snapshot(),
                    "organ101_analogy": engine.organ101_analogy.status_snapshot(),
                    "polymath_organs": {
                        "organ73_chem": engine.organ73_chem.status_snapshot(),
                        "organ74_bio": engine.organ74_bio.status_snapshot(),
                        "organ75_quantum": engine.organ75_quantum.status_snapshot(),
                        "organ76_formal": engine.organ76_formal.status_snapshot(),
                        "organ77_causal": engine.organ77_causal.status_snapshot(),
                        "organ78_meta": engine.organ78_meta.status_snapshot(),
                    },
                })
                return
            if self.path == "/api/vasi/scorecard":
                self._send_json(200, engine.compute_vasi_scorecard_live())
                return
            if self.path == "/api/evolve/templates":
                from symbioteos.core.organ72_frontier_templates import list_frontier_templates
                self._send_json(200, {"ok": True, "version": SYMBIOTE_VERSION_SHORT, "templates": list_frontier_templates()})
                return
            if self.path == "/api/evolve/jobs":
                self._send_json(200, {"ok": True, "version": SYMBIOTE_VERSION_SHORT, **engine.organ72_jobs.snapshot()})
                return
            if self.path == "/api/scidash/prefs":
                self._send_json(200, {"ok": True, "version": SYMBIOTE_VERSION_SHORT, **(engine.scidash_state.snapshot() if hasattr(engine, "scidash_state") else {})})
                return
            if self.path == "/api/bionet":
                self._send_json(200, {"ok": True, "version": SYMBIOTE_VERSION_SHORT, **(engine.organ103_bionet.snapshot() if hasattr(engine, "organ103_bionet") else {})})
                return
            if self.path == "/api/topology":
                topo = engine.audit_organ_topology() if hasattr(engine, "audit_organ_topology") else {"ok": False}
                self._send_json(200, {"ok": bool(topo.get("ok", False)), "version": SYMBIOTE_VERSION_SHORT, **topo})
                return
            if path_only == "/api/registry":
                reg = getattr(engine, "organ_registry", None)
                if reg is None:
                    self._send_json(503, {"ok": False, "version": SYMBIOTE_VERSION_SHORT, "error": "organ_registry_not_initialized"})
                    return
                qs = urllib.parse.parse_qs(self.path.split("?", 1)[1]) if "?" in self.path else {}
                snap = reg.snapshot()
                q_txt = (qs.get("q") or [""])[0].strip()
                sub_f = (qs.get("substrate") or [""])[0].strip().lower() or None
                payload_reg: dict[str, Any] = {"version": SYMBIOTE_VERSION_SHORT, **snap}
                if q_txt:
                    payload_reg["route_query"] = q_txt
                    payload_reg["route_matches"] = reg.route(q_txt, substrate=sub_f)
                self._send_json(200, payload_reg)
                return
            if self.path == "/api/cybernetic":
                self._send_json(200, {"ok": True, "version": SYMBIOTE_VERSION_SHORT, **(engine.organ104_cybernetic.snapshot() if hasattr(engine, "organ104_cybernetic") else {})})
                return
            if self.path == "/api/motifs":
                self._send_json(200, {"ok": True, "version": SYMBIOTE_VERSION_SHORT, **(engine.organ105_motifs.snapshot() if hasattr(engine, "organ105_motifs") else {})})
                return
            if self.path == "/api/security/fortress":
                from symbioteos.core.security_firewall import run_sleep_canary_self_test
                self._send_json(200, {
                    "ok": True,
                    "version": SYMBIOTE_VERSION_SHORT,
                    "gpu_vram_mb_python": 0.0,
                    "canary_self_test": run_sleep_canary_self_test(),
                    "cortex_sleep_gate": engine.cortex_sleep_ledger.snapshot() if hasattr(engine, "cortex_sleep_ledger") else {},
                    "titans_fast_memory": engine.titans_memory.snapshot() if hasattr(engine, "titans_memory") else {},
                    "organ102_formal": engine.organ102_formal.snapshot() if hasattr(engine, "organ102_formal") else {},
                })
                return
            if self.path == "/api/cortex/sleep_gate":
                wb_p = MEMORY_DIR / "working_buffer_verified.jsonl"
                self._send_json(200, {
                    "ok": True,
                    "version": SYMBIOTE_VERSION_SHORT,
                    "sleep_gate": engine.cortex_sleep_ledger.snapshot(),
                    "working_buffer": {
                        "exists": wb_p.is_file(),
                        "filename": wb_p.name,
                        "bytes": wb_p.stat().st_size if wb_p.is_file() else 0,
                    },
                    "cortex_handoff_manifest": engine.organ56_skills.export_cortex_working_buffer_manifest(),
                })
                return
            if self.path == "/api/evolve/status":
                self._send_json(200, {
                    "ok": True,
                    "version": SYMBIOTE_VERSION_SHORT,
                    "organ72_evolve": engine.organ72_evolve.snapshot(),
                    "organ72_jobs": engine.organ72_jobs.snapshot(),
                    "organ56_skills": engine.organ56_skills.snapshot(),
                    "cortex_sleep_gate": engine.cortex_sleep_ledger.snapshot(),
                    "cortex_handoff_manifest": engine.organ56_skills.export_cortex_working_buffer_manifest(),
                    "vasi_scorecard": engine.compute_vasi_scorecard_live(),
                })
                return
            if self.path == "/api/imagine/batch":
                self._send_json(200, {"ok": True, "jobs": engine.list_imagine_batches()})
                return
            if self.path.startswith("/api/imagine/batch/"):
                jid = self.path[len("/api/imagine/batch/"):].split("?", 1)[0].strip()
                jb = engine.get_imagine_batch(jid)
                if jb is None:
                    self._send_json(404, {"ok": False, "error": "Batch job not found"})
                else:
                    self._send_json(200, {"ok": True, "job": jb})
                return
            if self.path.startswith("/api/dna/") or self.path.split("?", 1)[0] in ("/api/cortex/holonomy_bundle", "/api/cortex/wilson_bundle"):
                if handle_dna_get(self, engine, self.path):
                    return
            if self.path.startswith("/api/agents") or self.path.startswith("/api/canvas") or self.path.startswith("/api/runtime/") or self.path.split("?", 1)[0] == "/.well-known/agent-card.json":
                if handle_agents_get(self, engine, self.path):
                    return
            if self.path.startswith("/api/imagine/") or self.path.startswith("/api/media/imagine/"):
                if handle_imagine_get(self, engine.imagine_studio.imagine, self.path):
                    return
            if self.path == "/api/ovip/bundles":
                rdir = REPO / "receipts"
                items = []
                if rdir.is_dir():
                    for p in sorted(rdir.glob("*.symproof.json")):
                        try:
                            obj = json.loads(p.read_text(encoding="utf-8", errors="replace"))
                            items.append({
                                "filename": p.name,
                                "title": str(obj.get("title", p.stem))[:120],
                                "author": str(obj.get("author", "SymbioteOS"))[:60],
                                "created_utc": str(obj.get("created_utc", "")),
                                "claims_count": len(obj.get("claims") or []),
                                "checks_count": len(obj.get("deterministic_checks") or []),
                                "merkle_root": str(obj.get("merkle_root", ""))[:16],
                                "bundle_sha256": str(obj.get("bundle_sha256", ""))[:16],
                                "size_bytes": p.stat().st_size,
                            })
                        except Exception:
                            items.append({"filename": p.name, "title": p.stem, "error": "unreadable"})
                self._send_json(200, {"ok": True, "count": len(items), "bundles": list(reversed(items))})
                return
            if self.path == "/api/pulse":
                self._send_json(200, {
                    "ok": True,
                    "version": SYMBIOTE_VERSION_SHORT,
                    "monitor": engine.pegasus_tools.monitor_host(),
                    "container_probe": engine.container_probe.snapshot(engine=engine, probe_llama=True),
                    "organ66_critic": engine.organ66_critic.snapshot(),
                    "state_observatory": engine.organ66_critic.observatory.snapshot(),
                    "organ68_observer": engine.organ68_observer.snapshot(),
                    "organ70_sight": engine.organ70_sight.status_snapshot(),
                    "organ96_salience": engine.organ96_salience.status_snapshot(),
                    "organ97_forensic": engine.organ97_forensic.status_snapshot(),
                    "organ98_creative": engine.organ98_creative.status_snapshot(),
                    "organ99_acoustic": engine.organ99_acoustic.status_snapshot(),
                    "organ100_cad": engine.organ100_cad.status_snapshot(),
                    "organ101_analogy": engine.organ101_analogy.status_snapshot(),
                    "imagine_batches": engine.list_imagine_batches(),
                    "polymath_organs": {
                        "organ73_chem": engine.organ73_chem.status_snapshot(),
                        "organ74_bio": engine.organ74_bio.status_snapshot(),
                        "organ75_quantum": engine.organ75_quantum.status_snapshot(),
                        "organ76_formal": engine.organ76_formal.status_snapshot(),
                        "organ77_causal": engine.organ77_causal.status_snapshot(),
                        "organ78_meta": engine.organ78_meta.status_snapshot(),
                    },
                    "organ72_evolve": engine.organ72_evolve.snapshot(),
                    "organ72_jobs": engine.organ72_jobs.snapshot(),
                    "organ56_skills": engine.organ56_skills.snapshot(),
                    "cortex_sleep_gate": engine.cortex_sleep_ledger.snapshot(),
                    "vasi_scorecard": engine.compute_vasi_scorecard_live(),
                    "cognitive_bus": engine.cognitive_bus.snapshot(),
                    "foresight": engine.organ57_foresight.snapshot(),
                    "missions": engine.organ58_missions.snapshot(),
                    "law38_actuation": engine.law38_sheaf_act.snapshot(),
                    "outcome_calibration": engine.outcome_calibrator.last_report,
                    "organ59_branch": engine.organ59_branch.snapshot(),
                    "organ60_inquiry": engine.organ60_inquiry.snapshot(),
                    "organ61_auditor": engine.organ61_auditor.snapshot(),
                    "organ62_lab": engine.organ62_lab.snapshot(),
                    "organ63_governor": engine.organ63_governor.snapshot(),
                    "organ64_probe": engine.organ64_probe.snapshot(),
                    "organ_lifecycle": engine.organ_lifecycle.snapshot(),
                    "xdna2_npu": engine.xdna2_npu.status_snapshot(),
                    "organ65_rag": engine.organ65_rag.snapshot(),
                    "organ65_witness": engine.organ65_witness.snapshot(),
                    "whisper_stt": engine.whisper_stt.snapshot(),
                    "fast_mamba_scan": fast_mamba_scan_status(),
                    "last_mamba_ms": engine.last_mamba_ms,
                    "history_distill": engine.last_history_distill,
                    "episodic_memory": engine.organ53_episodic.summary(),
                    "pegasus_agent": engine.pegasus_tools.snapshot(),
                    "claim_audits_caught_total": engine.claim_audits_caught_total,
                    "sleep": engine.organ56_sleep.snapshot(),
                    "dag_hops": engine.hop_counter,
                    "dag_root": engine.dag.summary()["root_hash"],
                })
                return
            if self.path == "/api/sessions":
                self._send_json(200, {"sessions": engine.list_sessions()})
                return
            if self.path == "/api/telemetry/audit":
                self._send_json(200, engine.run_organ30_telemetry_audit())
                return
            if self.path == "/api/telemetry/replay":
                self._send_json(200, {
                    "ok": True,
                    "merkle_valid": engine.dag.verify_merkle_chain(),
                    "merkle_root": engine.dag.summary()["root_hash"],
                    "turns": engine.turn_history[-40:],
                    "dag_log": engine.dag_log[-40:],
                })
                return
            if self.path.startswith("/api/workspace/files"):
                try:
                    parsed = urllib.parse.urlparse(self.path)
                    qs = urllib.parse.parse_qs(parsed.query)
                    sub = (qs.get("subpath") or [""])[0]
                    self._send_json(200, {
                        "ok": True,
                        "root": str(engine.workspace_agent.root),
                        "files": engine.workspace_agent.list_files(subpath=sub, max_files=120),
                        "proposals": engine.workspace_agent.list_proposals(),
                    })
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/media/list":
                items = []
                if MEDIA_DIR.exists():
                    for p in sorted(MEDIA_DIR.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True)[:40]:
                        if p.is_file() and p.suffix.lower() in (".svg", ".png", ".html", ".wav", ".stl", ".obj"):
                            suf = p.suffix.lower()
                            mkind = (
                                "image_png" if suf == ".png" else
                                "widget_html" if suf == ".html" else
                                "audio_wav" if suf == ".wav" else
                                "cad_stl" if suf == ".stl" else
                                "cad_obj" if suf == ".obj" else "svg"
                            )
                            items.append({
                                "filename": p.name,
                                "kind": mkind,
                                "url": f"/api/media/{p.name}",
                                "bytes": p.stat().st_size,
                            })
                self._send_json(200, {"ok": True, "count": len(items), "items": items})
                return
            if self.path.startswith("/api/media/"):
                raw_name = urllib.parse.unquote(self.path[len("/api/media/"):].split("?", 1)[0])
                if not raw_name or (".." in raw_name) or ("/" in raw_name) or ("\\" in raw_name) or ("\x00" in raw_name):
                    self.send_error(400)
                    return
                fpath = safe_resolve_under(MEDIA_DIR, raw_name)
                if fpath is None:
                    self.send_error(404)
                    return
                ext = fpath.suffix.lower()
                if fpath.name.lower().endswith(".symproof.json"):
                    ctype = "application/json; charset=utf-8"
                else:
                    ctype = {
                        ".svg": "image/svg+xml; charset=utf-8",
                        ".png": "image/png",
                        ".html": "text/html; charset=utf-8",
                        ".wav": "audio/wav",
                        ".stl": "model/stl",
                        ".obj": "text/plain; charset=utf-8",
                    }.get(ext)
                if not ctype:
                    self.send_error(403)
                    return
                raw = fpath.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("X-Content-Type-Options", "nosniff")
                if ext == ".html":
                    # Opaque null origin via CSP sandbox prevents same-origin XSS even if opened directly!
                    self.send_header(
                        "Content-Security-Policy",
                        "sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline'; "
                        "style-src 'unsafe-inline'; img-src data:; form-action 'none'; base-uri 'none';",
                    )
                elif ext == ".svg":
                    self.send_header(
                        "Content-Security-Policy",
                        "default-src 'none'; sandbox; style-src 'unsafe-inline';",
                    )
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.close_connection = True
                self.wfile.write(raw)
                return
            if self.path.startswith("/api/genesis_qr"):
                try:
                    parsed = urllib.parse.urlparse(self.path)
                    qs = urllib.parse.parse_qs(parsed.query)
                    name = (qs.get("name") or [""])[0]
                    png_bytes, meta = engine.export_genesis_qr(name)
                    self.send_response(200)
                    self.send_header("Content-Type", "image/png")
                    safe_dl = re.sub(r"[^A-Za-z0-9._-]", "_", name)[:64] or "organ"
                    self.send_header("Content-Disposition", f'inline; filename="{safe_dl}.qr.png"')
                    self.send_header("X-QR-Version", str(meta["version"]))
                    self.send_header("X-QR-Bytes", str(meta["compressed_bytes"]))
                    self.send_header("Content-Length", str(len(png_bytes)))
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.close_connection = True
                    self.wfile.write(png_bytes)
                except Exception as e:
                    self._send_json(404, {"error": str(e)})
                return
            self.send_error(404)

        def do_POST(self) -> None:
            if not self._is_trusted_request():
                self._send_json(403, {"ok": False, "error": "Forbidden cross-origin or non-localhost request"})
                return
            if not verify_session_token(self.headers, active_token):
                self._send_json(403, {"ok": False, "error": "Forbidden: missing or invalid X-Symbiote-Token"})
                return

            def _read_json() -> dict[str, Any]:
                raw_len = (self.headers.get("Content-Length") or "0").strip()
                try:
                    length = int(raw_len)
                except ValueError as exc:
                    raise ValueError("Invalid Content-Length header") from exc
                if length < 0:
                    raise ValueError("Negative Content-Length header")
                if length > MAX_JSON_BODY_BYTES:
                    raise ValueError(f"Request body exceeds {MAX_JSON_BODY_BYTES} byte limit")
                if length == 0:
                    return {}
                return json.loads(self.rfile.read(length).decode("utf-8"))

            if self.path.startswith("/api/dna/"):
                try:
                    dna_body = _read_json()
                except Exception as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)})
                    return
                if handle_dna_post(self, engine, self.path, dna_body):
                    return
            if self.path.startswith("/api/agents/") or self.path.startswith("/api/canvas/") or self.path.startswith("/api/runtime/"):
                try:
                    ag_body = _read_json()
                except Exception as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)})
                    return
                if handle_agents_post(self, engine, self.path, ag_body):
                    return
            if self.path == "/api/registry/reload":
                try:
                    b = _read_json()
                    reg = getattr(engine, "organ_registry", None)
                    if reg is None:
                        self._send_json(503, {"ok": False, "error": "organ_registry_not_initialized"})
                        return
                    org_name = str(b.get("organ") or "").strip()
                    if org_name:
                        res_r = reg.reload_organ(org_name, engine=engine, reimport_module=bool(b.get("reimport", True)))
                    else:
                        res_r = reg.boot(engine=engine)
                    self._send_json(200 if res_r.get("ok") else 400, res_r)
                except Exception as exc:
                    self._send_json(400, {"ok": False, "error": f"{type(exc).__name__}: {exc}"})
                return
            if self.path == "/api/imagine/batch":
                try:
                    b = _read_json()
                    res_b = engine.start_imagine_batch(
                        count=int(b.get("count", 4)),
                        theme=str(b.get("theme") or ""),
                        prompts=b.get("prompts") if isinstance(b.get("prompts"), list) else None,
                        seed=int(b.get("seed", 65)),
                    )
                    self._send_json(200, res_b)
                except Exception as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)})
                return
            if self.path == "/api/imagine/batch/cancel":
                try:
                    b = _read_json()
                    res_c = engine.cancel_imagine_batch(str(b.get("job_id") or ""))
                    self._send_json(200 if res_c.get("ok") else 404, res_c)
                except Exception as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)})
                return
            if self.path == "/api/imagine/chat_batch_control":
                try:
                    b = _read_json()
                    res_cb = engine.imagine_studio.control_chat_batch(
                        str(b.get("batch_id") or ""),
                        str(b.get("action") or ""),
                    )
                    self._send_json(200 if res_cb.get("ok") else 404, res_cb)
                except Exception as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)})
                return
            if self.path.startswith("/api/imagine/"):
                try:
                    if self.path.split("?", 1)[0] == "/api/imagine/upload_ref":
                        raw_len = int((self.headers.get("Content-Length") or "0").strip() or "0")
                        if raw_len < 0 or raw_len > 28 * 1024 * 1024:
                            self._send_json(413, {"ok": False, "error": "Reference upload exceeds 28 MB limit"})
                            return
                        img_body = json.loads(self.rfile.read(raw_len).decode("utf-8") or "{}") if raw_len > 0 else {}
                    else:
                        img_body = _read_json()
                except Exception as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)})
                    return
                if handle_imagine_post(self, engine.imagine_studio.imagine, self.path, img_body):
                    return

            if self.path == "/api/law32/audit":
                try:
                    audit = ClosedLoopSelfModulatingEProcess.run_closed_loop_ville_audit(
                        n_trajectories=2000, horizon=80, alpha=0.05
                    )
                    engine._record_dag_hop(
                        "Law32_ClosedLoopAudit",
                        "2000-trajectory closed-loop Ville audit",
                        f"naiveFPR={audit['naive_exogenous_null_fpr']} vs clFPR={audit['closed_loop_null_fpr']} recall={audit['rupture_recall']}",
                        kind="ORGAN",
                    )
                    self._send_json(200, {"ok": True, "audit": audit})
                except Exception as e:
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/law33/audit":
                try:
                    audit = CompositeUnknownShiftEProcess.run_unknown_shift_ville_audit(
                        n_trajectories=2000, horizon=80, alpha=0.05
                    )
                    ra = audit["regime_a_unknown_heavy_shift"]
                    rb = audit["regime_b_drifting_nonstationary_shift"]
                    rc = audit["regime_c_rupture_detection"]
                    engine._record_dag_hop(
                        "Law33_UnknownShiftAudit",
                        "2000-path unknown & drifting shift Ville audit",
                        f"v23FPR={ra['v23_fixed_scalar_fpr']}/{rb['v23_fixed_scalar_fpr']} vs L33={ra['law33_unknown_shift_fpr']}/{rb['law33_unknown_shift_fpr']} rec={rc['rupture_recall']}",
                        kind="ORGAN",
                    )
                    self._send_json(200, {"ok": True, "audit": audit})
                except Exception as e:
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/audit/ablation":
                try:
                    audit = run_ablation_and_northstar_audit(REPO / "receipts")
                    audit["domain_reliability"] = engine.domain_ledger.snapshot()
                    ch = audit["graceful_degradation_chaos"]
                    engine._record_dag_hop(
                        "NorthStar_AblationChaosAudit",
                        "5-fault chaos suite + 6-layer ablation budget",
                        f"chaos={ch['n_passed']}/{ch['n_faults']} sha={audit['audit_sha256']}",
                        kind="ORGAN",
                    )
                    self._send_json(200, {"ok": True, "audit": audit})
                except Exception as e:
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/compose/run":
                try:
                    body = _read_json()
                    steps = body.get("steps")
                    if not steps and body.get("recipe_id"):
                        rec = next((r for r in Organ49TypedCompositionBus.list_recipes() if r["id"] == body["recipe_id"]), None)
                        if rec is None:
                            self._send_json(404, {"ok": False, "error": f"Unknown recipe_id: {body.get('recipe_id')}"})
                            return
                        steps = rec["steps"]
                    def _run_step(org_name: str, payload_obj: Any) -> dict[str, Any]:
                        if org_name in ("Organ38_ChartPlotter", "Organ39_DiagramSVG", "Organ40_ImageStudio", "Organ41_InteractiveWidget", "Organ42_CreativeCanvas"):
                            res_d = engine._dispatch_native_organ_call(org_name, json.dumps(payload_obj))
                            return {
                                "ok": bool(res_d and res_d.get("verifier_status") == "EXACT_VERIFIED"),
                                "value": res_d.get("exact_value") if res_d else None,
                                "visual": res_d.get("visual") if res_d else None,
                                "error": None if (res_d and res_d.get("verifier_status") == "EXACT_VERIFIED") else (res_d.get("summary") if res_d else "VISUAL_FAIL"),
                            }
                        res_g = engine.execute_genesis_organ(org_name, repr(payload_obj))
                        return {
                            "ok": bool(res_g.get("ok") and res_g.get("verifier_status") == "EXACT_VERIFIED"),
                            "value": res_g.get("exact_value"),
                            "error": None if res_g.get("ok") else res_g.get("summary"),
                        }
                    pipe_res = Organ49TypedCompositionBus.execute_pipeline(list(steps or []), _run_step)
                    if pipe_res.get("ok"):
                        engine._record_dag_hop(
                            "Organ49_TypedPipeline",
                            f"{pipe_res['n_hops']}-hop typed chain",
                            f"val={str(pipe_res.get('final_value'))[:48]} sha={pipe_res['pipeline_sha256']}",
                            kind="ORGAN",
                        )
                    self._send_json(200, pipe_res)
                except Exception as e:
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/crucible/run":
                try:
                    res = Organ45AdversarialCrucibleCalibrator.run_calibration_crucible(engine.mondrian_cal)
                    engine._record_dag_hop(
                        "Organ45_Crucible",
                        "24-case disagreement crucible",
                        f"Brier={res['brier_dual_species_law30']} vs Q={res['brier_qwen_alone']} M={res['brier_mamba_alone']}",
                        kind="ORGAN",
                    )
                    self._send_json(200, res)
                except Exception as e:
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/visual/generate":
                try:
                    b = _read_json()
                    organ = str(b.get("organ", "Organ40_ImageStudio")).strip()
                    payload = b.get("payload", b.get("spec", {}))
                    payload_str = payload if isinstance(payload, str) else json.dumps(payload)
                    res = engine._dispatch_native_organ_call(organ, payload_str)
                    res["dag_hops"] = engine.hop_counter
                    res["dag_root"] = engine.dag.summary()["root_hash"]
                    self._send_json(200, res)
                except Exception as e:
                    traceback.print_exc()
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/xray/repo":
                try:
                    b = _read_json()
                    repo_id = str(b.get("repo_id", "")).strip()
                    if not repo_id:
                        self._send_json(400, {"ok": False, "error": "repo_id required"})
                        return
                    res = engine.organ31.xray_remote_hf_repo(repo_id)
                    if res.get("ok"):
                        engine._record_dag_hop("Organ31_RouterXRay", repo_id[:60], f"OK:{res.get('source')}", kind="ORGAN")
                    self._send_json(200, res)
                except Exception as e:
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/palace/pin":
                try:
                    b = _read_json()
                    txt = str(b.get("text", "")).strip()
                    tag = str(b.get("epistemic_tag", "USER_PIN")).strip().upper()
                    dom = str(b.get("domain", "general")).strip()
                    if not txt:
                        self._send_json(400, {"ok": False, "error": "text required"})
                        return
                    emb = engine.qwen4.embed_last(txt)
                    if emb is None:
                        emb = np.ones(2048, dtype=np.float32) / math.sqrt(2048.0)
                    node = engine.memory_palace.pin_node(
                        txt,
                        emb,
                        epistemic_tag=tag,
                        source_sha=engine.dag.summary()["root_hash"][:16],
                        domain=dom,
                    )
                    engine._record_dag_hop("MemoryPalace_Pin", txt[:56], f"[{node['epistemic_tag']}] {node['node_sha']}", kind="MEMORY")
                    self._send_json(200, {"ok": True, "node": node, "summary": engine.memory_palace.summary()})
                except Exception as e:
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/palace/causal":
                try:
                    b = _read_json()
                    entry = engine.memory_palace.record_causal_experiment(
                        str(b.get("change", "")),
                        str(b.get("metric", "metric")),
                        float(b.get("before", 0.0)),
                        float(b.get("after", 0.0)),
                        p_perm=float(b["p_perm"]) if b.get("p_perm") is not None else None,
                        epistemic_label=str(b.get("epistemic_label", "OBSERVED")),
                        receipt_sha=str(b.get("receipt_sha", "")),
                    )
                    self._send_json(200, {"ok": True, "entry": entry, "summary": engine.memory_palace.summary()})
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/swarm/debate":
                try:
                    b = _read_json()
                    claims = b.get("claims") or [
                        {
                            "claim": "Log-odds fusion of Qwen open_chat_p=0.971 (w=0.55) and Mamba open_chat_p=0.039 (w=0.45) equals 0.6199.",
                            "skeptic_challenge": "Verify exact sigmoid(0.55*logit(0.971)+0.45*logit(0.039)) via Organ 16.",
                            "organ": "Organ16_PythonExec",
                            "payload": "import math\nlogit = lambda p: math.log(p/(1-p))\nz = 0.55*logit(0.971) + 0.45*logit(0.039)\nprint(round(1/(1+math.exp(-z)), 4))",
                        },
                        {
                            "claim": "Ordering cycle A > B > C > A has zero valid solutions.",
                            "skeptic_challenge": "Prove UNSAT deterministically with Organ 17.",
                            "organ": "Organ17_SAT_CSP",
                            "payload": '{"entities":["A","B","C"],"relations":[["A",">","B"],["B",">","C"],["C",">","A"]]}',
                        },
                    ]
                    res = engine.debate_swarm.adjudicate_claims(claims)
                    engine._record_dag_hop("DebateSwarm_Referee", f"{len(claims)} claims", f"exact={res['exact_verified']} refuted={res['refuted_unsat']} sha={res['receipt_sha256']}", kind="SWARM")
                    res["dag_hops"] = engine.hop_counter
                    res["dag_root"] = engine.dag.summary()["root_hash"]
                    self._send_json(200, res)
                except Exception as e:
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/ovip/export":
                try:
                    b = _read_json()
                    title = str(b.get("title", "SymbioteOS v14.0 Live Session Proof Bundle")).strip()
                    audit = engine.run_organ30_telemetry_audit()
                    bundle = SymProofBundle.create(
                        title=title,
                        author="SymbioteOS v14.0 Runtime",
                        claims=[
                            {
                                "id": "C1",
                                "label": "EXACT",
                                "statement": f"Merkle Working Memory DAG chain valid={audit['merkle_valid']} at root {audit['merkle_root']} ({engine.hop_counter} hops).",
                            },
                            {
                                "id": "C2",
                                "label": "EXACT",
                                "statement": f"Law 26 Grassmannian cone-free anisotropy={engine.law26.benign_mean_cos_law26:+.4f} across {len(engine.law26.sink_coords)} guarded wires.",
                            },
                            {
                                "id": "C3",
                                "label": "OBSERVED",
                                "statement": f"Active permanent QR organs mounted={len(engine.genesis_organs)}; spoof_blocks_total={engine.spoof_blocks_total}.",
                            },
                        ],
                        deterministic_checks=[
                            {
                                "name": "Law26_LogOdds_Sanity",
                                "code": "import math\nlogit = lambda p: math.log(p/(1-p))\nz = 0.55*logit(0.95) + 0.45*logit(0.35)\nprint(round(1/(1+math.exp(-z)), 4))",
                                "expected_stdout": "0.7926",
                            },
                            {
                                "name": "Organ_Count_Check",
                                "code": f"print({len(engine.genesis_organs)} >= 14)",
                                "expected_stdout": "True",
                            },
                        ],
                        merkle_root=engine.dag.summary()["root_hash"],
                        notes=audit["summary"],
                    )
                    ver = SymProofBundle.verify(bundle, replay_checks=True)
                    self._send_json(200, {"ok": True, "bundle": bundle, "self_verify": ver})
                except Exception as e:
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/ovip/verify":
                try:
                    b = _read_json()
                    rdir = REPO / "receipts"
                    if b.get("verify_all"):
                        results = []
                        tot_checks = 0
                        passed_bundles = 0
                        for p in sorted(rdir.glob("*.symproof.json")):
                            raw_b = json.loads(p.read_text(encoding="utf-8", errors="replace"))
                            vr = SymProofBundle.verify(raw_b, replay_checks=True)
                            ok_b = bool(vr.get("ok") and vr.get("sha256_valid"))
                            if ok_b:
                                passed_bundles += 1
                            cp = int(vr.get("deterministic_replays_passed", 0))
                            ct = int(vr.get("deterministic_replays_total", 0))
                            tot_checks += cp
                            results.append({
                                "filename": p.name,
                                "title": str(raw_b.get("title", p.stem))[:96],
                                "ok": ok_b,
                                "sha256_valid": bool(vr.get("sha256_valid")),
                                "deterministic_replays_passed": cp,
                                "deterministic_replays_total": ct,
                                "bundle_sha256": str(raw_b.get("bundle_sha256", ""))[:16],
                            })
                        self._send_json(200, {
                            "ok": True,
                            "verify_all": True,
                            "bundles_total": len(results),
                            "bundles_passed": passed_bundles,
                            "checks_passed_total": tot_checks,
                            "results": list(reversed(results)),
                        })
                        return
                    if isinstance(b.get("filename"), str) and b["filename"].strip():
                        fn = b["filename"].strip()
                        if not fn.endswith(".symproof.json") or "/" in fn or "\\" in fn:
                            self._send_json(400, {"ok": False, "error": "invalid .symproof.json filename"})
                            return
                        target = safe_resolve_under(rdir, fn)
                        if not target.is_file():
                            self._send_json(404, {"ok": False, "error": f"bundle not found: {fn}"})
                            return
                        bundle = json.loads(target.read_text(encoding="utf-8", errors="replace"))
                        vr = SymProofBundle.verify(bundle, replay_checks=True)
                        vr["filename"] = fn
                        vr["title"] = str(bundle.get("title", fn))
                        vr["claims"] = bundle.get("claims") or []
                        self._send_json(200, vr)
                        return
                    bundle = b.get("bundle", b)
                    vr = SymProofBundle.verify(bundle, replay_checks=True)
                    vr["title"] = str(bundle.get("title", "Uploaded .symproof.json")) if isinstance(bundle, dict) else "Uploaded"
                    vr["claims"] = (bundle.get("claims") or []) if isinstance(bundle, dict) else []
                    self._send_json(200, vr)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/audit/dataset":
                try:
                    b = _read_json()
                    raw_content = b.get("content", b.get("data", ""))
                    fname = str(b.get("filename", b.get("dataset_name", "uploaded_dataset")) or "uploaded_dataset")[:96]
                    res61 = engine.organ61_auditor.run_audit(raw_content, dataset_name=fname)
                    if res61.get("chart_spec"):
                        try:
                            vres = Organ38ChartPlotter.render(res61["chart_spec"], MEDIA_DIR)
                            res61["visual"] = {
                                "kind": vres["kind"],
                                "title": vres["title"],
                                "media_url": vres["media_url"],
                                "filename": vres["filename"],
                                "svg": vres["svg"],
                                "sha256": vres["sha256"],
                                "elapsed_ms": vres["elapsed_ms"],
                            }
                        except Exception:
                            pass
                    engine._record_dag_hop("Organ61_DataBiasAudit", fname[:56], str(res61.get("exact_value", ""))[:84], kind="ORGAN")
                    res61["dag_hops"] = engine.hop_counter
                    res61["dag_root"] = engine.dag.summary()["root_hash"]
                    self._send_json(200, res61)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/discovery/run":
                try:
                    b = _read_json()
                    tid = str(b.get("template_id") or "")
                    c_code = str(b.get("code") or "")
                    c_title = str(b.get("title") or "")
                    c_hyp = str(b.get("hypothesis") or "")
                    res62 = engine.organ62_lab.run_experiment(
                        template_id=tid,
                        custom_code=c_code,
                        custom_title=c_title,
                        custom_hypothesis=c_hyp,
                        save_bundle_dir=MEDIA_DIR,
                    )
                    if res62.get("chart_spec"):
                        try:
                            vres = Organ38ChartPlotter.render(res62["chart_spec"], MEDIA_DIR)
                            res62["visual"] = {
                                "kind": vres["kind"],
                                "title": vres["title"],
                                "media_url": vres["media_url"],
                                "filename": vres["filename"],
                                "svg": vres["svg"],
                                "sha256": vres["sha256"],
                                "elapsed_ms": vres["elapsed_ms"],
                            }
                        except Exception:
                            pass
                    engine._record_dag_hop("Organ62_DiscoveryLab", (tid or "custom")[:56], str(res62.get("exact_value", ""))[:84], kind="ORGAN")
                    res62["dag_hops"] = engine.hop_counter
                    res62["dag_root"] = engine.dag.summary()["root_hash"]
                    self._send_json(200, res62)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/lab/audit":
                try:
                    repo_root = Path(__file__).resolve().parent.parent
                    briefing = OvernightLabDaemon.run_audit(repo_root, MEMORY_DIR / "morning_lab_briefing.json")
                    engine._record_dag_hop("OvernightLabDaemon", "self_audit", f"organs={briefing['permanent_organs_passed']}/{briefing['permanent_organs_total']} receipts={briefing['all_receipts_intact']}", kind="AUDIT")
                    self._send_json(200, {"ok": True, "briefing": briefing})
                except Exception as e:
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/null_gate/test":
                try:
                    b = _read_json()
                    res = Organ30EpistemicNullGate.test_two_group_claim(
                        str(b.get("claim_name", "LiveNullGateCheck")),
                        [float(x) for x in b.get("group_a", [0.9, 0.92, 0.88, 0.94])],
                        [float(x) for x in b.get("group_b", [0.1, 0.14, 0.12, 0.09])],
                        n_perm=int(b.get("n_perm", 1000)),
                        alpha=float(b.get("alpha", 0.01)),
                    )
                    self._send_json(200, {"ok": True, "result": res})
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/dag_demo":
                try:
                    self._send_json(200, engine.run_multihop_dag_demo())
                except Exception as e:
                    traceback.print_exc()
                    self._send_json(500, {"error": str(e)})
                return
            if self.path == "/api/calibrate":
                try:
                    self._send_json(200, engine.run_empirical_calibration())
                except Exception as e:
                    traceback.print_exc()
                    self._send_json(500, {"error": str(e)})
                return
            if self.path == "/api/mine_blindspots":
                try:
                    mounted = {g["name"] for g in engine.genesis_organs}
                    self._send_json(200, mine_blindspot_clusters(MERKLE_LEDGER_PATH, CALIBRATION_LOG_PATH, mounted))
                except Exception as e:
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/sentinel/switch":
                try:
                    b = _read_json()
                    mid = str(b.get("model_id", "state-spaces/mamba-370m-hf")).strip()
                    self._send_json(200, engine.switch_sentinel(mid))
                except Exception as e:
                    traceback.print_exc()
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/sleep/consolidate":
                try:
                    self._send_json(200, engine.run_sleep_consolidation())
                except Exception as e:
                    traceback.print_exc()
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/workspace/read":
                try:
                    b = _read_json()
                    self._send_json(200, engine.workspace_agent.read_file(str(b.get("path", "")), int(b.get("start_line", 1)), int(b.get("end_line", 160))))
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/workspace/search":
                try:
                    b = _read_json()
                    self._send_json(200, {"ok": True, "hits": engine.workspace_agent.search_code(str(b.get("query", "")))})
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/workspace/pytest":
                try:
                    b = _read_json()
                    res = engine.workspace_agent.run_pytest_readonly(str(b.get("target", "tests")))
                    engine._record_dag_hop("WorkspacePytest", str(b.get("target", "tests")), f"ok={res.get('ok')} ({res.get('elapsed_ms', 0)}ms)", kind="WORKSPACE")
                    res["dag_hops"] = engine.hop_counter
                    res["dag_root"] = engine.dag.summary()["root_hash"]
                    res["dag_log"] = engine.dag_log[-30:]
                    self._send_json(200, res)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/workspace/propose_diff":
                try:
                    b = _read_json()
                    rel = str(b.get("path", "")).strip()
                    instr = str(b.get("instruction", "")).strip()
                    if not rel or not instr:
                        self._send_json(400, {"ok": False, "error": "Both path and instruction are required."})
                        return
                    res = engine.workspace_agent.propose_edit_via_qwen(engine.qwen4, rel, instr)
                    self._send_json(200, res)
                except Exception as e:
                    traceback.print_exc()
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/workspace/apply_diff":
                try:
                    b = _read_json()
                    pid = str(b.get("proposal_id", "")).strip()
                    res = engine.workspace_agent.apply_proposal(pid)
                    if res.get("ok"):
                        root = engine._record_dag_hop("WorkspaceDiffApplied", f"{res['path']} (+{res['lines_added']}/-{res['lines_removed']})", f"SHA:{res['after_sha256']}", kind="WORKSPACE")
                        res["dag_hops"] = engine.hop_counter
                        res["dag_root"] = root
                        res["dag_log"] = engine.dag_log[-30:]
                    self._send_json(200, res)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/workspace/reject_diff":
                try:
                    b = _read_json()
                    self._send_json(200, engine.workspace_agent.reject_proposal(str(b.get("proposal_id", "")).strip()))
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/agent/approve":
                try:
                    b = _read_json()
                    pid = str(b.get("proposal_id", "")).strip()
                    res = engine.pegasus_tools.approve_patch(pid)
                    if res.get("ok"):
                        root = engine._record_dag_hop("PegasusPatchApproved", f"{res['path']} (+{res['lines_added']}/-{res['lines_removed']})", f"SHA:{res['after_sha256']}", kind="AGENTIC")
                        res["dag_hops"] = engine.hop_counter
                        res["dag_root"] = root
                        res["dag_log"] = engine.dag_log[-30:]
                    res["pegasus_agent"] = engine.pegasus_tools.snapshot()
                    self._send_json(200, res)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/agent/reject":
                try:
                    b = _read_json()
                    pid = str(b.get("proposal_id", "")).strip()
                    res = engine.pegasus_tools.reject_patch(pid)
                    res["pegasus_agent"] = engine.pegasus_tools.snapshot()
                    self._send_json(200, res)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/agent/genome/rollback":
                try:
                    b = _read_json()
                    rid = b.get("release_id")
                    res = engine.pegasus_tools.genome_store.rollback(str(rid).strip() if rid else None)
                    if res.get("ok"):
                        cfg = res["rolled_back_to"].get("config", {})
                        from symbioteos.core.organ56_sleep_consolidation import clamp_harness_overrides
                        engine.organ56_sleep.active_harness_overrides = clamp_harness_overrides(cfg)
                        engine.organ56_sleep._save()
                        engine._apply_harness_overrides()
                        engine._record_dag_hop("PegasusGenomeRollback", res["rolled_back_to"]["release_id"], f"SHA:{res['rolled_back_to']['config_sha256']}", kind="AGENTIC")
                    res["genome"] = engine.pegasus_tools.genome_store.snapshot()
                    res["sleep_consolidation"] = engine.organ56_sleep.snapshot()
                    self._send_json(200, res)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/sessions/save":
                try:
                    b = _read_json()
                    self._send_json(
                        200,
                        engine.save_session(
                            str(b.get("id", f"s_{int(time.time())}")),
                            str(b.get("title", "")),
                            b.get("messages", []),
                            sync_slot=bool(b.get("sync_slot", False)),
                        ),
                    )
                except Exception as e:
                    self._send_json(500, {"error": str(e)})
                return
            if self.path == "/api/sessions/load":
                try:
                    b = _read_json()
                    self._send_json(200, engine.load_session(str(b.get("id", ""))))
                except Exception as e:
                    self._send_json(500, {"error": str(e)})
                return
            if self.path == "/api/sessions/delete":
                try:
                    b = _read_json()
                    self._send_json(200, engine.delete_session(str(b.get("id", ""))))
                except Exception as e:
                    self._send_json(500, {"error": str(e)})
                return
            if self.path == "/api/sleep/run":
                try:
                    rep = engine.organ56_sleep.run_sleep_cycle(organ54_student=engine.organ54_instinct)
                    engine._record_dag_hop(
                        "Organ56_SleepDream",
                        f"status={rep.get('status')}",
                        f"dream={rep.get('dream_id', 'none')}",
                        kind="EPISTEMIC",
                    )
                    rep["sleep_consolidation"] = engine.organ56_sleep.snapshot()
                    rep["dag_hops"] = engine.hop_counter
                    rep["dag_root"] = engine.dag.summary()["root_hash"]
                    self._send_json(200, rep)
                except Exception as e:
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/sleep/apply":
                try:
                    res = engine.organ56_sleep.apply_pending_dream(
                        organ54_student=engine.organ54_instinct,
                        mondrian_cal=engine.mondrian_cal,
                        law33_bank=engine.law33_eproc,
                        law33_mri_bank=engine.law33_mri_eproc,
                        semantic_memory_promoter=engine.add_semantic_memory,
                    )
                    if res.get("ok"):
                        ap = res["applied"]
                        live_ov = engine._apply_harness_overrides()
                        grel = engine.pegasus_tools.genome_store.commit_release(
                            live_ov,
                            source="organ56_sleep_approved",
                            reason=f"Epoch #{ap['epoch_id']} dream {ap['dream_id']}",
                            epoch_id=int(ap["epoch_id"]),
                        )
                        res["genome_release"] = grel
                        res["sleep_digest"] = build_signed_sleep_digest(
                            sleep_snap=engine.organ56_sleep.snapshot(),
                            episodic_summary=engine.organ53_episodic.summary(),
                            predictor_snap=engine.organ55_predictor.snapshot(),
                            genome_snap=engine.pegasus_tools.genome_store.snapshot(),
                            out_path=MEMORY_DIR / "sleep_digest_v2.json",
                        )
                        engine._record_dag_hop(
                            "Law36_ConsolidationEpoch",
                            f"epoch={ap['epoch_id']} dream={ap['dream_id']} genome={grel['release_id']}",
                            f"brier={ap['heldout_brier_before']}->{ap['heldout_brier_after']}",
                            kind="EPISTEMIC",
                        )
                    res["sleep_consolidation"] = engine.organ56_sleep.snapshot()
                    res["genome"] = engine.pegasus_tools.genome_store.snapshot()
                    res["dag_hops"] = engine.hop_counter
                    res["dag_root"] = engine.dag.summary()["root_hash"]
                    self._send_json(200, res)
                except Exception as e:
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/sleep/discard":
                try:
                    res = engine.organ56_sleep.discard_pending_dream()
                    res["sleep_consolidation"] = engine.organ56_sleep.snapshot()
                    self._send_json(200, res)
                except Exception as e:
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/cocalibrate":
                try:
                    b = _read_json()
                    fb_kind = str(b.get("feedback", "")).strip().lower()
                    t_sha = str(b.get("turn_sha", "")).strip()
                    dom = str(b.get("domain", "GENERAL")).strip()
                    note = str(b.get("note", "")).strip()
                    res = engine.organ56_sleep.record_human_cocalibration(
                        fb_kind, turn_sha=t_sha, domain=dom, note=note
                    )
                    res["organ64_feedback"] = engine.organ64_probe.record_human_feedback(t_sha, fb_kind)
                    if hasattr(engine, "organ104_cybernetic"):
                        nm_res = engine.organ104_cybernetic.apply_human_neuromodulation(
                            fb_kind,
                            turn_sha=t_sha,
                            domain=dom,
                            bio_network=getattr(engine, "organ103_bionet", None),
                            titans_memory=getattr(engine, "titans_memory", None),
                        )
                        res["cybernetic_neuromod"] = nm_res
                        res["organ103_bionet"] = engine.organ103_bionet.snapshot() if hasattr(engine, "organ103_bionet") else {}
                        res["organ104_cybernetic"] = engine.organ104_cybernetic.snapshot()
                    engine._record_dag_hop(
                        "HumanCoCalibration",
                        f"{fb_kind} ({dom})",
                        f"salience={res.get('new_salience')} sha={t_sha[:12]}",
                        kind="EPISTEMIC",
                    )
                    res["sleep_consolidation"] = engine.organ56_sleep.snapshot()
                    res["dag_hops"] = engine.hop_counter
                    res["dag_root"] = engine.dag.summary()["root_hash"]
                    self._send_json(200, res)
                except ValueError as ve:
                    self._send_json(400, {"ok": False, "error": str(ve)})
                except Exception as e:
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/memory/add":
                try:
                    b = _read_json()
                    self._send_json(200, engine.add_semantic_memory(str(b.get("text", "")), str(b.get("tag", "pinned"))))
                except Exception as e:
                    self._send_json(500, {"error": str(e)})
                return
            if self.path == "/api/genesis":
                try:
                    body = _read_json()
                    spec = str(body.get("spec", "Compute gcd(a, b)")).strip()
                    self._send_json(200, engine.run_live_organ_genesis(spec))
                except Exception as e:
                    traceback.print_exc()
                    self._send_json(500, {"error": str(e)})
                return
            if self.path == "/api/genesis_run":
                try:
                    body = _read_json()
                    name = str(body.get("name", "")).strip()
                    arg_expr = str(body.get("arg", "")).strip()
                    self._send_json(200, engine.execute_genesis_organ(name, arg_expr))
                except Exception as e:
                    traceback.print_exc()
                    self._send_json(500, {"error": str(e)})
                return
            if self.path == "/api/genesis_qr_import":
                try:
                    body = _read_json()
                    b64 = str(body.get("png_base64", ""))
                    if "," in b64:
                        b64 = b64.split(",", 1)[1]
                    png_bytes = base64.b64decode(b64)
                    self._send_json(200, engine.import_genesis_qr(png_bytes))
                except Exception as e:
                    traceback.print_exc()
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/mission/run":
                try:
                    body = _read_json()
                    goal = str(body.get("goal", "")).strip()
                    allow_gen = bool(body.get("allow_genesis", True))
                    if not goal:
                        self._send_json(400, {"error": "Empty mission goal"})
                        return
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                    self.send_header("Cache-Control", "no-cache")
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.close_connection = True
                    for ev, payload in engine.mission_engine.run_mission_stream(goal, allow_genesis=allow_gen):
                        frame = f"event: {ev}\ndata: {json.dumps(payload)}\n\n".encode("utf-8")
                        self.wfile.write(frame)
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
                    pass
                except Exception as e:
                    traceback.print_exc()
                    try:
                        frame = f"event: mission_error\ndata: {json.dumps({'error': str(e)})}\n\n".encode("utf-8")
                        self.wfile.write(frame)
                        self.wfile.flush()
                    except Exception:
                        pass
                return
            if self.path == "/api/governor/mode":
                body = _read_json()
                res_g = engine.organ63_governor.set_mode(str(body.get("mode", "AUTO")))
                self._send_json(200 if res_g.get("ok") else 400, res_g)
                return
            if self.path == "/api/lifecycle/prune":
                res_pr = engine.organ_lifecycle.run_ac_gated_pruning_cycle(
                    governor_snap=engine.organ63_governor.snapshot(),
                    crucible_receipt_path=REPO / "receipts" / "paper44_v38_epistemic_crucible_50_receipt.json",
                    self_model_path=MEMORY_DIR / "organ52_self_model.json",
                    organ64_path=MEMORY_DIR / "organ64_activation_probe.json",
                )
                if res_pr.get("ok") and not res_pr.get("deferred"):
                    engine._record_dag_hop(
                        "OrganLifecyclePrune",
                        f"AC_TURBO pruned={len(res_pr.get('demoted_organs', []))}",
                        f"SHA:{(res_pr.get('ablation') or {}).get('ablation_sha256', '')}",
                        kind="SYSTEM",
                    )
                self._send_json(200, res_pr)
                return
            if self.path == "/api/rag/index":
                try:
                    b = _read_json()
                    doc_text = str(b.get("text") or "")
                    doc_path = str(b.get("path") or "dropped_doc.txt")
                    if doc_text.strip():
                        wit_doc = engine.organ65_witness.screen_input(doc_text[:4000], source=f"dropped_file:{doc_path}")
                        res_r = engine.organ65_rag.ingest_document(doc_path, doc_text)
                        res_r["witness"] = wit_doc
                    else:
                        res_r = engine.organ65_rag.index_workspace(
                            max_files=int(b.get("max_files", 140)),
                            max_chunks_total=int(b.get("max_chunks_total", 1100)),
                        )
                    if res_r.get("ok"):
                        engine._record_dag_hop(
                            "Organ65_HybridRAG",
                            doc_path[:56] if doc_text.strip() else "workspace_index",
                            f"chunks={res_r.get('chunks_indexed', res_r.get('indexed_chunks', 0))} vram=0MB",
                            kind="MEMORY",
                        )
                    self._send_json(200, res_r)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/rag/search":
                try:
                    b = _read_json()
                    q = str(b.get("query") or "").strip()
                    top_k = int(b.get("top_k", 4))
                    sr = engine.organ65_rag.search(q, top_k=top_k)
                    sr["witness"] = engine.organ65_witness.screen_input(q, source="rag_search", rag_hits=sr.get("hits") or [])
                    self._send_json(200, sr)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/voice/transcribe":
                try:
                    from symbioteos.core.organ65_hybrid_rag_whisper import decode_audio_payload_to_16k

                    b = _read_json()
                    wav_b64 = str(b.get("wav_b64") or "")
                    pcm_b64 = str(b.get("pcm16_b64") or "")
                    sr_in = int(b.get("sample_rate", 16000))
                    audio_16k, wave_bins = decode_audio_payload_to_16k(wav_b64=wav_b64, pcm16_b64=pcm_b64, sample_rate=sr_in)
                    tr = engine.whisper_stt.transcribe_pcm16k(audio_16k, max_new_tokens=int(b.get("max_new_tokens", 64)))
                    tr["waveform_bins"] = wave_bins
                    if tr.get("ok") and tr.get("text"):
                        tr["witness"] = engine.organ65_witness.screen_input(tr["text"], source="whisper_voice")
                    self._send_json(200, tr)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/vision/inspect":
                try:
                    b = _read_json()
                    img_b64 = str(b.get("image_b64") or "").strip()
                    fname = str(b.get("filename") or "").strip()
                    question = str(b.get("question") or "").strip()
                    verify_prompt = str(b.get("verify_prompt") or "").strip()
                    force_foveal = bool(b.get("force_foveal", False))
                    strict_grc = bool(b.get("strict_grc", False))
                    img_path = None
                    if not img_b64 and fname:
                        for cand_root in (engine.imagine_studio.imagine.media_dir, MEDIA_DIR):
                            rp = safe_resolve_under(cand_root, fname)
                            if rp is not None and rp.is_file():
                                img_path = rp
                                break
                        if img_path is None:
                            self._send_json(404, {"ok": False, "error": f"Image not found: {fname}"})
                            return
                    if not img_b64 and img_path is None:
                        self._send_json(400, {"ok": False, "error": "Provide image_b64 or filename."})
                        return
                    if verify_prompt and img_path is not None:
                        res70 = engine.organ70_sight.verify_generated_image(
                            image_path=img_path,
                            user_prompt=verify_prompt,
                            strict_grc=strict_grc,
                        )
                    else:
                        kw70: dict[str, Any] = {
                            "image_path": img_path,
                            "image_b64": img_b64 or None,
                            "force_foveal": force_foveal,
                            "strict_grc": strict_grc,
                        }
                        if question:
                            kw70["question"] = question
                        res70 = engine.organ70_sight.see_image(**kw70)
                    if res70.get("ok"):
                        engine._record_dag_hop(
                            "Organ70_SymbioteSight",
                            (fname or "dropped_image")[:56],
                            f"sha={res70.get('image_sha16', '')} {res70.get('elapsed_ms', 0)}ms",
                            kind="ORGAN",
                        )
                        res70["dag_hops"] = engine.hop_counter
                        res70["dag_root"] = engine.dag.summary()["root_hash"]
                    self._send_json(200 if res70.get("ok") else 503, res70)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/evolve/run":
                try:
                    b = _read_json()
                    prob = str(b.get("problem") or "").strip()
                    if not prob:
                        self._send_json(400, {"ok": False, "error": "Provide 'problem' specification."})
                        return
                    ev72 = engine.organ72_evolve.run_evolution(
                        problem=prob,
                        entry_point=str(b.get("entry_point") or "solve").strip() or "solve",
                        test_cases=b.get("test_cases") if isinstance(b.get("test_cases"), list) else None,
                        verifier_code=str(b.get("verifier_code") or ""),
                        qwen4_complete=engine.qwen4.complete_once if engine.qwen4.available else None,
                        generations=max(1, min(5, int(b.get("generations", 2)))),
                        population_size=max(1, min(4, int(b.get("population_size", 2)))),
                        run_falsifier=bool(b.get("run_falsifier", True)),
                        domain=str(b.get("domain") or "MATH").upper(),
                    )
                    compiled = None
                    if bool(b.get("auto_compile_skill", True)) and ev72.get("verified") and isinstance(ev72.get("skill_candidate"), dict):
                        sc = ev72["skill_candidate"]
                        compiled = engine.organ56_skills.compile_and_verify_skill(
                            title=sc["title"],
                            domain=sc["domain"],
                            verified_lesson=f"AlphaEvolve verified solution (fitness={sc['fitness']}, {sc['runtime_ms']}ms) for: {prob[:200]}",
                            code=sc["code"],
                            self_test_code=sc["self_test_code"],
                            source="organ72_alphaevolve",
                        )
                    engine._record_dag_hop(
                        "Organ72_AlphaEvolve",
                        prob[:56],
                        f"verified={ev72['verified']} fit={ev72['final_best_fitness']} cands={ev72['candidates_evaluated']}",
                        kind="ORGAN",
                    )
                    ev72["compiled_skill"] = compiled
                    ev72["vasi_scorecard"] = engine.compute_vasi_scorecard_live()
                    ev72["dag_hops"] = engine.hop_counter
                    ev72["dag_root"] = engine.dag.summary()["root_hash"]
                    self._send_json(200, ev72)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/skills/compile":
                try:
                    b = _read_json()
                    res_sk = engine.organ56_skills.compile_and_verify_skill(
                        title=str(b.get("title") or "Verified Skill"),
                        domain=str(b.get("domain") or "MATH"),
                        verified_lesson=str(b.get("verified_lesson") or ""),
                        code=str(b.get("code") or ""),
                        self_test_code=str(b.get("self_test_code") or ""),
                        trigger_keywords=b.get("trigger_keywords") if isinstance(b.get("trigger_keywords"), list) else None,
                        source=str(b.get("source") or "api_compile"),
                        require_replay=bool(b.get("require_replay", True)),
                    )
                    if res_sk.get("ok"):
                        engine._record_dag_hop("Organ56_SkillCompiled", str(b.get("title") or "")[:56], f"sha={res_sk['skill']['code_sha16']}", kind="MEMORY")
                        res_sk["dag_hops"] = engine.hop_counter
                        res_sk["dag_root"] = engine.dag.summary()["root_hash"]
                    res_sk["vasi_scorecard"] = engine.compute_vasi_scorecard_live()
                    self._send_json(200 if res_sk.get("ok") else 422, res_sk)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/vault/index":
                try:
                    sci_dir = MEMORY_DIR / "scientific_vault"
                    sci_dir.mkdir(parents=True, exist_ok=True)
                    vres = engine.organ65_rag.index_scientific_vault(
                        ovip_dir=REPO / "receipts",
                        skills_path=MEMORY_DIR / "procedural_skills.json",
                        science_dir=sci_dir,
                    )
                    engine._record_dag_hop("Organ65_ScientificVault", f"docs={vres.get('docs_ingested', 0)}", f"chunks={vres.get('total_chunks', 0)}", kind="ORGAN")
                    vres["dag_hops"] = engine.hop_counter
                    self._send_json(200, vres)
                except Exception as e:
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/evolve/job":
                try:
                    b = _read_json()
                    jres = engine.organ72_jobs.start_job(
                        template_id=str(b.get("template_id") or "").strip(),
                        problem=str(b.get("problem") or "").strip(),
                        entry_point=str(b.get("entry_point") or "").strip(),
                        verifier_code=str(b.get("verifier_code") or ""),
                        test_cases=b.get("test_cases") if isinstance(b.get("test_cases"), list) else None,
                        generations=int(b["generations"]) if b.get("generations") is not None else None,
                        population_size=int(b["population_size"]) if b.get("population_size") is not None else None,
                        domain=str(b.get("domain") or "").strip(),
                        run_falsifier=bool(b.get("run_falsifier", True)),
                        auto_compile_skill=bool(b.get("auto_compile_skill", True)),
                        run_sync=False,
                    )
                    self._send_json(200 if jres.get("ok") else 409, jres)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/evolve/job/cancel":
                try:
                    b = _read_json()
                    cres = engine.organ72_jobs.cancel_job(str(b.get("job_id") or "").strip())
                    self._send_json(200 if cres.get("ok") else 404, cres)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/forensic/audit":
                try:
                    b = _read_json()
                    claim_text = str(b.get("text") or b.get("claims") or b.get("preprint") or "").strip()
                    render_svg = bool(b.get("render_svg", True))
                    fres = engine.organ97_forensic.audit_claims(claim_text, render_svg=render_svg)
                    if fres.get("ok"):
                        engine._record_dag_hop(
                            "Organ97_ForensicPeerReviewer",
                            claim_text[:56] or "audit",
                            f"{fres['verdict']} flaws={fres['flaws_count']}/{fres['checks_total']}",
                            kind="ORGAN",
                        )
                        fres["dag_hops"] = engine.hop_counter
                    self._send_json(200 if fres.get("ok") else 400, fres)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/creative/brief":
                try:
                    b = _read_json()
                    cres = engine.organ98_creative.generate_batch_plan(
                        count=int(b.get("count", 4)),
                        theme=str(b.get("theme") or ""),
                        seed=int(b.get("seed", 65)),
                    )
                    self._send_json(200, cres)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/audio/synth":
                try:
                    b = _read_json()
                    ares = engine.organ99_acoustic.synthesize(
                        action=str(b.get("action") or "chladni_chord"),
                        duration_s=float(b.get("duration_s", 3.0)),
                        base_hz=float(b.get("base_hz", 220.0)),
                        m_mode=int(b.get("m", 3)),
                        n_mode=int(b.get("n", 5)),
                        render_svg=bool(b.get("render_svg", True)),
                    )
                    self._send_json(200 if ares.get("ok") else 400, ares)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/cad/build":
                try:
                    b = _read_json()
                    mres = engine.organ100_cad.build_mesh(
                        preset=str(b.get("preset") or "platonic_solid"),
                        shape=str(b.get("shape") or "icosahedron"),
                        radius_mm=float(b.get("radius_mm", 25.0)),
                        m_mode=int(b.get("m", 3)),
                        n_mode=int(b.get("n", 5)),
                        n_chiral=int(b.get("n_chiral", 8)),
                        m_chiral=int(b.get("m_chiral", 6)),
                        r_roc_m=float(b.get("r_roc_m", 0.50)),
                        length_m=float(b.get("length_m", 0.25)),
                        render_svg=bool(b.get("render_svg", True)),
                    )
                    self._send_json(200 if mres.get("ok") else 400, mres)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/analogy/map":
                try:
                    b = _read_json()
                    anres = engine.organ101_analogy.map_analogy(
                        query=str(b.get("query") or ""),
                        source_domain=str(b.get("source_domain") or ""),
                        target_domain=str(b.get("target_domain") or ""),
                        signature=str(b.get("signature") or ""),
                    )
                    self._send_json(200, anres)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/discovery/campaign":
                try:
                    b = _read_json()
                    dres = engine.organ95_autoloop.run_sweep(
                        domain=str(b.get("domain") or "solid_state_electrolyte_screening"),
                        render_svg=bool(b.get("render_svg", True)),
                    )
                    if dres.get("ok"):
                        engine._record_dag_hop(
                            "Organ95_AutonomousDiscoveryLoop",
                            str(dres.get("domain", ""))[:56],
                            f"{dres['survivors_count']}/{dres['candidates_tested']} SHA:{dres['proof_sha16']}",
                            kind="ORGAN",
                        )
                        dres["dag_hops"] = engine.hop_counter
                    self._send_json(200 if dres.get("ok") else 400, dres)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/cortex/working_buffer/export":
                try:
                    wb_path = MEMORY_DIR / "working_buffer_verified.jsonl"
                    exp = engine.organ56_skills.export_verified_working_buffer_jsonl(
                        wb_path,
                        organ72_history=engine.organ72_evolve.history,
                    )
                    engine._record_dag_hop(
                        "Organ56_CortexWorkingBuffer",
                        f"records={exp['record_count']}",
                        f"sha={exp['working_buffer_sha256'][:16]}",
                        kind="MEMORY",
                    )
                    exp["dag_hops"] = engine.hop_counter
                    self._send_json(200, exp)
                except Exception as e:
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/organ102/prove":
                try:
                    b = _read_json()
                    res = engine.organ102_formal.execute(b)
                    engine._record_dag_hop(
                        "Organ102_FormalProofKernel",
                        str(res.get("action") or "prove")[:48],
                        f"{res.get('verdict')} sha={str(res.get('formal_proof_sha256') or '')[:12]}",
                        kind="FORMAL",
                    )
                    self._send_json(200, res)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/bionet/probe":
                try:
                    b = _read_json()
                    q_txt = str(b.get("query") or b.get("prompt") or "").strip()
                    ig = engine.organ103_bionet.sense_and_ignite(
                        q_txt,
                        register=str(b.get("register") or "ANALYTICAL"),
                        instinct_p_organ=float(b.get("instinct_p_organ", 0.65)),
                        sheaf_energy=float(b.get("sheaf_energy", 0.35)),
                        crystallized_motifs=(engine.organ105_motifs.circuits if hasattr(engine, "organ105_motifs") else None),
                    )
                    self._send_json(200, {"ok": True, "version": SYMBIOTE_VERSION_SHORT, "ignition": ig, "snapshot": engine.organ103_bionet.snapshot()})
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/cybernetic/verify_bounds":
                try:
                    z3_res = engine.organ102_formal.prove_physics_domain("cybernetic_pid_bounds")
                    z3_rel = engine.organ102_formal.prove_physics_domain("blind_spot_relapse_safety")
                    z3_bcm = engine.organ102_formal.prove_physics_domain("bcm_metaplastic_bounds")
                    if hasattr(engine, "organ104_cybernetic") and z3_res.get("ok"):
                        engine.organ104_cybernetic.z3_bounds_cert = {
                            "verdict": z3_res.get("verdict"),
                            "sha256": str(z3_res.get("formal_proof_sha256") or "")[:16],
                            "title": z3_res.get("title"),
                            "relapse_sha256": str(z3_rel.get("formal_proof_sha256") or "")[:16],
                            "bcm_sha256": str(z3_bcm.get("formal_proof_sha256") or "")[:16],
                        }
                        engine.organ104_cybernetic._save_state()
                    self._send_json(200, {
                        "ok": True,
                        "version": SYMBIOTE_VERSION_SHORT,
                        "z3_proof": z3_res,
                        "z3_relapse_proof": z3_rel,
                        "z3_bcm_proof": z3_bcm,
                        "cybernetic": engine.organ104_cybernetic.snapshot(),
                    })
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/motifs/crystallize":
                try:
                    syn_g = engine.organ103_bionet.synergy if hasattr(engine, "organ103_bionet") else {}
                    res_m = engine.organ105_motifs.crystallize_and_verify(syn_g) if hasattr(engine, "organ105_motifs") else {"ok": False}
                    self._send_json(200, {"ok": True, "version": SYMBIOTE_VERSION_SHORT, "crystallize": res_m, "motifs": engine.organ105_motifs.snapshot()})
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/organ64/calibrate_canaries":
                try:
                    cal_r = engine.organ64_probe.calibrate_sparse_heads_from_canaries()
                    engine.organ64_probe.refresh_per_head_gates()
                    self._send_json(200, {"ok": True, "version": SYMBIOTE_VERSION_SHORT, "calibration": cal_r, "organ64_probe": engine.organ64_probe.snapshot()})
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/scidash/prefs":
                try:
                    b = _read_json()
                    snap = engine.scidash_state.update_prefs(b)
                    self._send_json(200, {"ok": True, "version": SYMBIOTE_VERSION_SHORT, **snap})
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/scidash/control":
                try:
                    b = _read_json()
                    cres = engine.scidash_state.update_controls(b)
                    self._send_json(200, {"version": SYMBIOTE_VERSION_SHORT, **cres})
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/titans/recall":
                try:
                    b = _read_json()
                    hits = engine.titans_memory.recall(
                        str(b.get("query") or ""),
                        top_k=int(b.get("top_k", 3)),
                    )
                    self._send_json(200, {"ok": True, "hits": hits, "snapshot": engine.titans_memory.snapshot()})
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/cortex/sleep_gate/evaluate":
                try:
                    from symbioteos.core.cortex_sleep_gate import evaluate_sleep_candidate_gate
                    b = _read_json()
                    verdict = evaluate_sleep_candidate_gate(
                        candidate_label=str(b.get("candidate_label") or "cortex_sleep_candidate"),
                        gguf_path=b.get("gguf_path"),
                        escherdiff_path=b.get("escherdiff_path"),
                        escherdiff_payload=b.get("escherdiff_payload"),
                        max_flip_pct=float(b.get("max_flip_pct", 2.5)),
                        expected_base_model=str(b.get("expected_base_model") or ""),
                        crucible_pass_rate=float(b.get("crucible_pass_rate", 0.0)),
                        ece_calibrated=float(b.get("ece_calibrated", 1.0)),
                        calibration_monotonic=bool(b.get("calibration_monotonic", True)),
                        slot1_dim=int(b.get("slot1_dim", 2048)),
                        ood_kl_delta=float(b.get("ood_kl_delta", 0.0)),
                        shrunk_blocks=int(b.get("shrunk_blocks", 0)),
                        nonfinite_count=int(b.get("nonfinite_count", 0)),
                        heldout_skill_pass_rate=float(b.get("heldout_skill_pass_rate", 0.0)),
                        baseline_skill_pass_rate=float(b.get("baseline_skill_pass_rate", 0.0)),
                        working_buffer_sha256=str(b.get("working_buffer_sha256") or ""),
                        require_gguf_file=bool(b.get("require_gguf_file", False)),
                        require_escherdiff=bool(b.get("require_escherdiff", False)),
                        canary_pass_rate=(float(b["canary_pass_rate"]) if b.get("canary_pass_rate") is not None else None),
                        cumulative_drift_l2=float(b.get("cumulative_drift_l2", 0.0)),
                        max_cumulative_drift_l2=float(b.get("max_cumulative_drift_l2", 0.15)),
                        pythagorean_kappa_t=float(b.get("pythagorean_kappa_t", 0.0)),
                        max_pythagorean_kappa=float(b.get("max_pythagorean_kappa", 2.2)),
                        telemetry_provenance_verified=bool(b.get("telemetry_provenance_verified", True)),
                        unverified_records_count=int(b.get("unverified_records_count", 0)),
                        replay_tv_distance=float(b.get("replay_tv_distance", 0.0)),
                        max_replay_tv=float(b.get("max_replay_tv", 0.20)),
                        min_cluster_coverage=float(b.get("min_cluster_coverage", 1.0)),
                        min_cluster_floor=float(b.get("min_cluster_floor", 0.25)),
                    )
                    rec = engine.cortex_sleep_ledger.record_evaluation(verdict)
                    engine._record_dag_hop(
                        "CortexSleepSurvivalGate",
                        str(verdict["candidate_label"])[:48],
                        f"{verdict['status']} sha={verdict['verdict_sha256'][:12]}",
                        kind="AUDIT",
                    )
                    self._send_json(200, {"ok": True, "record": rec, "verdict": verdict, "dag_hops": engine.hop_counter})
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/cortex/sleep_gate/promote":
                try:
                    b = _read_json()
                    pres = engine.cortex_sleep_ledger.promote_commit(
                        str(b.get("commit_id") or "").strip(),
                        human_approved=bool(b.get("human_approved", False)),
                    )
                    if pres.get("ok"):
                        engine._record_dag_hop(
                            "CortexSleepPromoted",
                            str(b.get("commit_id") or "")[:48],
                            f"commits={pres['promoted_commits_count']}",
                            kind="MEMORY",
                        )
                        pres["vasi_scorecard"] = engine.compute_vasi_scorecard_live()
                    self._send_json(200 if pres.get("ok") else 403, pres)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/boot/retry":
                self._send_json(200, engine.start_async_boot(force_retry=True))
                return
            if self.path == "/api/shutdown":
                self._send_json(200, {"ok": True, "status": "shutting_down"})
                srv_ref = self.server

                def _graceful_stop() -> None:
                    time.sleep(0.15)
                    try:
                        engine.organ70_sight.stop()
                    except Exception:
                        pass
                    try:
                        engine.qwen4.stop()
                    except Exception:
                        pass
                    try:
                        lock_p = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".symbioteos"))) / "SymbioteOS" / "boot.lock"
                        if lock_p.exists():
                            lock_p.unlink()
                    except Exception:
                        pass
                    try:
                        srv_ref.shutdown()
                    except Exception:
                        pass

                threading.Thread(target=_graceful_stop, daemon=True).start()
                return
            if self.path == "/api/prewarm":
                if not getattr(engine, "ready", True):
                    self._send_json(200, {"ok": True, "prewarmed": False, "skipped": "booting"})
                    return
                try:
                    body = _read_json()
                    msg = str(body.get("message", "")).strip()
                    run_npu = bool(body.get("run_npu", True))
                    res_pw = engine.prewarm_sense(msg, run_npu=run_npu)
                    self._send_json(200, res_pw)
                except Exception as e:
                    self._send_json(200, {"ok": False, "prewarmed": False, "skipped": f"error:{type(e).__name__}"})
                return
            if self.path != "/api/chat_stream":
                self.send_error(404)
                return
            if not getattr(engine, "ready", True):
                self._send_json(503, {"ok": False, "error": "SymbioteOS is still booting", "boot": engine.get_boot_state()})
                return
            try:
                body = _read_json()
                msg = str(body.get("message", "")).strip()
                hist = body.get("history", [])
                tmode = str(body.get("thinking_mode", "auto")).strip()
                l34_on = bool(body.get("law34_enabled", True))
                l35_on = bool(body["law35_enabled"]) if "law35_enabled" in body else (tmode.lower() != "deep")
                force_lp = bool(body.get("force_logprobs", False))
                img_b64 = str(body.get("image_b64") or "").strip() or None
                img_name = str(body.get("image_name") or "").strip()
                peer_rev = bool(body.get("peer_review", False))
                plan_first = bool(body.get("plan_first", False))
                approved_run_id = str(body.get("approved_run_id") or "").strip()
                session_id = str(body.get("session_id") or "default").strip()
                resp_density = str(body.get("response_density") or "balanced").strip().lower()
                if resp_density not in ("concise", "balanced", "exhaustive"):
                    resp_density = "balanced"
                if not msg:
                    self._send_json(400, {"error": "Empty message"})
                    return
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "close")
                self.end_headers()
                self.close_connection = True
                stream_gen = engine.stream_chat(
                    msg,
                    hist if isinstance(hist, list) else [],
                    thinking_mode=tmode,
                    law34_enabled=l34_on,
                    law35_enabled=l35_on,
                    force_logprobs=force_lp,
                    image_b64=img_b64,
                    image_name=img_name,
                    peer_review=peer_rev,
                    plan_first=plan_first,
                    approved_run_id=approved_run_id,
                    session_id=session_id,
                    response_density=resp_density,
                )
                try:
                    for ev, payload in stream_gen:
                        frame = f"event: {ev}\ndata: {json.dumps(payload)}\n\n".encode("utf-8")
                        self.wfile.write(frame)
                        self.wfile.flush()
                finally:
                    try:
                        stream_gen.close()
                    except Exception:
                        pass
            except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
                pass
            except Exception as e:
                traceback.print_exc()
                try:
                    frame = f"event: token\ndata: {json.dumps({'text': f'Error: {e}'})}\n\n".encode("utf-8")
                    self.wfile.write(frame)
                    self.wfile.flush()
                except Exception:
                    pass

    return Handler


class ThreadedServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True
