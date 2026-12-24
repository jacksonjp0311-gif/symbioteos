"""
Clean-Room HTTP / SSE / Byte-Range Media Router for Symbiote Imagine
====================================================================
Runs BOTH:
  1. Mounted cleanly into SymbioteOS's `http_routes.py` under `/api/imagine/*` and `/api/media/imagine/*`, AND
  2. Standalone via `python -m symbioteos.imagine_engine serve --port 8799` for open-source users.

Includes strict path jailing (`safe_resolve_under`), HTTP 206 Partial Content video seeking,
live SSE generation + model install streams, and zero external web frameworks.
"""
from __future__ import annotations

import json
import re
import urllib.parse
from pathlib import Path
from typing import Any

from .pipeline import ImagineEngine
from .security import ALLOWED_MEDIA_EXTS, is_safe_filename, safe_resolve_under

MEDIA_MIME_MAP: dict[str, str] = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".wav": "audio/wav",
    ".json": "application/json; charset=utf-8",
}

_RANGE_RE = re.compile(r"^bytes=(\d*)-(\d*)$")


def _send_json(handler: Any, obj: Any, status: int = 200) -> None:
    body = json.dumps(obj).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def _send_sse_line(handler: Any, event_name: str, payload: dict[str, Any]) -> None:
    chunk = f"event: {event_name}\ndata: {json.dumps(payload)}\n\n".encode("utf-8")
    handler.wfile.write(chunk)
    handler.wfile.flush()


def serve_range_media(handler: Any, media_dir: Path, raw_filename: str) -> None:
    """Serve jailed image/video files with HTTP 206 Partial Content support for instant video scrubbing."""
    name = urllib.parse.unquote(str(raw_filename or "").split("?", 1)[0]).strip()
    if not is_safe_filename(name):
        _send_json(handler, {"error": "Invalid media filename."}, 400)
        return
    try:
        fpath = safe_resolve_under(media_dir, name)
    except ValueError:
        _send_json(handler, {"error": "Path rejected."}, 403)
        return
    ext = fpath.suffix.lower()
    if ext not in ALLOWED_MEDIA_EXTS or not fpath.is_file():
        _send_json(handler, {"error": "Media asset not found."}, 404)
        return

    total = fpath.stat().st_size
    mime = MEDIA_MIME_MAP.get(ext, "application/octet-stream")
    range_hdr = (handler.headers.get("Range") or "").strip()

    start = 0
    end = total - 1
    status = 200
    if range_hdr:
        m = _RANGE_RE.match(range_hdr)
        if m:
            s_raw, e_raw = m.group(1), m.group(2)
            if s_raw:
                start = int(s_raw)
                end = int(e_raw) if e_raw else total - 1
            elif e_raw:
                suffix = int(e_raw)
                start = max(0, total - suffix)
                end = total - 1
            if start >= total or start > end:
                handler.send_response(416)
                handler.send_header("Content-Range", f"bytes */{total}")
                handler.end_headers()
                return
            end = min(end, total - 1)
            status = 206

    length = max(0, end - start + 1)
    handler.send_response(status)
    handler.send_header("Content-Type", mime)
    handler.send_header("Accept-Ranges", "bytes")
    handler.send_header("Cache-Control", "public, max-age=3600")
    handler.send_header("X-Content-Type-Options", "nosniff")
    if status == 206:
        handler.send_header("Content-Range", f"bytes {start}-{end}/{total}")
    handler.send_header("Content-Length", str(length))
    handler.end_headers()

    with open(fpath, "rb") as fh:
        fh.seek(start)
        rem = length
        while rem > 0:
            buf = fh.read(min(256 * 1024, rem))
            if not buf:
                break
            try:
                handler.wfile.write(buf)
            except (BrokenPipeError, ConnectionResetError):
                break
            rem -= len(buf)


def handle_imagine_get(handler: Any, imagine: ImagineEngine, path: str) -> bool:
    """Handle all GET /api/imagine/* and /api/media/imagine/* requests. Returns True if handled."""
    clean = path.split("?", 1)[0]
    if clean.startswith("/api/media/imagine/"):
        raw_name = clean[len("/api/media/imagine/"):]
        serve_range_media(handler, imagine.media_dir, raw_name)
        return True
    if clean == "/api/imagine/status":
        _send_json(handler, imagine.status_snapshot())
        return True
    if clean == "/api/imagine/models":
        _send_json(handler, {
            "packs": imagine.registry.list_packs(),
            "binaries": imagine.registry.binaries_status(),
            "disk_free_gb": imagine.registry.disk_free_gb(),
            "models_dir": str(imagine.registry.models_dir),
            "local_weights_audit": imagine.registry.scan_local_weights(),
        })
        return True
    if clean == "/api/imagine/gallery":
        _send_json(handler, {
            "items": imagine.gallery,
            "cast": imagine.cast_slots,
            "count": len(imagine.gallery),
        })
        return True
    if clean == "/api/imagine/bandit":
        installed = {p["pack_id"] for p in imagine.registry.list_packs() if p["installed"]}
        _send_json(handler, imagine.visual_bandit.snapshot(installed_packs=installed))
        return True
    if clean.startswith("/api/imagine/provenance/"):
        aid = urllib.parse.unquote(clean[len("/api/imagine/provenance/"):]).strip()
        row = imagine.get_asset(aid)
        if not row:
            _send_json(handler, {"error": "Asset not found."}, 404)
            return True
        _send_json(handler, {"ok": True, "provenance": row})
        return True
    return False


def handle_imagine_post(handler: Any, imagine: ImagineEngine, path: str, body: dict[str, Any]) -> bool:
    """Handle all POST /api/imagine/* requests (caller verifies CSRF/session token first). Returns True if handled."""
    clean = path.split("?", 1)[0]
    if not clean.startswith("/api/imagine/"):
        return False

    if clean == "/api/imagine/generate":
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream; charset=utf-8")
        handler.send_header("Cache-Control", "no-cache")
        handler.send_header("Connection", "close")
        handler.send_header("X-Accel-Buffering", "no")
        handler.end_headers()
        handler.close_connection = True
        try:
            for ev in imagine.generate_stream(body):
                ev_name = str(ev.get("event") or "progress")
                _send_sse_line(handler, ev_name, ev)
        except (BrokenPipeError, ConnectionResetError):
            imagine.arbiter.cancel_active()
        except Exception as exc:
            try:
                _send_sse_line(handler, "error", {"event": "error", "error": str(exc)})
            except Exception:
                pass
        return True

    if clean == "/api/imagine/cancel":
        killed = imagine.arbiter.cancel_active()
        _send_json(handler, {"ok": True, "cancelled": True, "killed_proc": killed})
        return True

    if clean == "/api/imagine/warm":
        pack_id = str(body.get("pack_id") or imagine.registry.pick_best_pack("image") or "")
        warm_dual = bool(body.get("dual_hot", True))
        if not pack_id:
            _send_json(handler, {"ok": False, "error": "No image pack installed to warm."}, 400)
            return True
        try:
            imagine.arbiter.acquire_tier_a(need_resident_stopped=False)
            try:
                srv = imagine.arbiter.get_resident_for_pack(pack_id)
                srv.ensure_warm(pack_id)
                if warm_dual and imagine.arbiter.dual_hot_enabled():
                    if pack_id != "z_image_turbo_hero" and imagine.registry.is_pack_installed("z_image_turbo_hero"):
                        imagine.arbiter.resident_hero.ensure_warm("z_image_turbo_hero")
                    elif pack_id != "flux2_klein_turbo" and imagine.registry.is_pack_installed("flux2_klein_turbo"):
                        imagine.arbiter.resident.ensure_warm("flux2_klein_turbo")
            finally:
                imagine.arbiter.release_tier_a()
            _send_json(handler, {
                "ok": True,
                "resident_server": imagine.arbiter.resident.snapshot(),
                "resident_hero_server": imagine.arbiter.resident_hero.snapshot(),
            })
        except Exception as exc:
            _send_json(handler, {"ok": False, "error": str(exc)}, 500)
        return True

    if clean == "/api/imagine/park":
        imagine.arbiter.stop_all_residents()
        _send_json(handler, {
            "ok": True,
            "resident_server": imagine.arbiter.resident.snapshot(),
            "resident_hero_server": imagine.arbiter.resident_hero.snapshot(),
        })
        return True

    if clean == "/api/imagine/cinema_hold":
        imagine.arbiter.keep_cinema_warm = bool(body.get("keep_cinema_warm", False))
        if not imagine.arbiter.keep_cinema_warm and imagine.arbiter.host_llm_suspended_by_us:
            imagine.arbiter.wake_host_llm()
        _send_json(handler, {"ok": True, "arbiter": imagine.arbiter.snapshot()})
        return True

    if clean == "/api/imagine/wake_llm":
        ok = imagine.arbiter.wake_host_llm()
        _send_json(handler, {"ok": ok, "arbiter": imagine.arbiter.snapshot()})
        return True

    if clean == "/api/imagine/models/install":
        pack_id = str(body.get("pack_id") or "").strip()
        bundle_id = str(body.get("bundle_id") or "").strip()
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream; charset=utf-8")
        handler.send_header("Cache-Control", "no-cache")
        handler.send_header("Connection", "close")
        handler.end_headers()
        handler.close_connection = True
        try:
            def _on_prog(ev: dict[str, Any]) -> None:
                _send_sse_line(handler, "progress", ev)

            if bundle_id:
                res = imagine.registry.install_binary_bundle(bundle_id, on_progress=_on_prog)
            else:
                res = imagine.registry.install_pack(pack_id, on_progress=_on_prog)
            _send_sse_line(handler, "complete", res)
        except Exception as exc:
            try:
                _send_sse_line(handler, "error", {"ok": False, "error": str(exc)})
            except Exception:
                pass
        return True

    if clean == "/api/imagine/optics":
        try:
            meta = imagine.apply_optics_to_asset(
                str(body.get("asset_id") or ""),
                preset=str(body.get("preset") or "cinema_35mm"),
                session_id=str(body.get("session_id") or "default"),
            )
            _send_json(handler, {"ok": True, "asset": meta})
        except Exception as exc:
            _send_json(handler, {"ok": False, "error": str(exc)}, 400)
        return True

    if clean == "/api/imagine/feedback":
        try:
            res = imagine.record_bandit_feedback(
                str(body.get("asset_id") or ""),
                signal=str(body.get("signal") or "positive"),
                reward_override=body.get("reward"),
            )
            _send_json(handler, res)
        except Exception as exc:
            _send_json(handler, {"ok": False, "error": str(exc)}, 400)
        return True

    if clean == "/api/imagine/canvasdrift":
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream; charset=utf-8")
        handler.send_header("Cache-Control", "no-cache")
        handler.send_header("Connection", "close")
        handler.send_header("X-Accel-Buffering", "no")
        handler.end_headers()
        handler.close_connection = True
        try:
            for ev in imagine.canvasdrift_asset_stream(
                str(body.get("asset_id") or ""),
                scale=int(body.get("scale") or 2),
                strength=float(body.get("strength") or 0.28),
                session_id=str(body.get("session_id") or "default"),
            ):
                _send_sse_line(handler, str(ev.get("event") or "progress"), ev)
        except (BrokenPipeError, ConnectionResetError):
            imagine.arbiter.cancel_active()
        except Exception as exc:
            try:
                _send_sse_line(handler, "error", {"event": "error", "error": str(exc)})
            except Exception:
                pass
        return True

    if clean == "/api/imagine/upscale":
        try:
            meta = imagine.upscale_asset(
                str(body.get("asset_id") or ""),
                scale=int(body.get("scale") or 2),
                engine=str(body.get("engine") or "auto"),
                upscaler_model=str(body.get("upscaler_model") or "4x-UltraSharp.safetensors"),
                session_id=str(body.get("session_id") or "default"),
            )
            _send_json(handler, {"ok": True, "asset": meta})
        except Exception as exc:
            _send_json(handler, {"ok": False, "error": str(exc)}, 400)
        return True

    if clean == "/api/imagine/storyboard/plan":
        try:
            shots = imagine.plan_storyboard(
                str(body.get("concept") or ""),
                shots=int(body.get("shots") or 3),
                style=str(body.get("style") or "auto"),
            )
            _send_json(handler, {"ok": True, "shots": shots})
        except Exception as exc:
            _send_json(handler, {"ok": False, "error": str(exc)}, 400)
        return True

    if clean == "/api/imagine/storyboard/stitch":
        try:
            meta = imagine.stitch_clips(
                list(body.get("clip_ids") or []),
                title=str(body.get("title") or "Storyboard Film"),
                session_id=str(body.get("session_id") or "default"),
            )
            _send_json(handler, {"ok": True, "asset": meta})
        except Exception as exc:
            _send_json(handler, {"ok": False, "error": str(exc)}, 400)
        return True

    if clean == "/api/imagine/upload_ref":
        try:
            meta = imagine.save_uploaded_reference(
                str(body.get("data_b64") or ""),
                original_name=str(body.get("filename") or "ref.png"),
            )
            _send_json(handler, {"ok": True, "asset": meta})
        except Exception as exc:
            _send_json(handler, {"ok": False, "error": str(exc)}, 400)
        return True

    if clean == "/api/imagine/cast/pin":
        try:
            slot = imagine.pin_cast_asset(str(body.get("asset_id") or ""), label=str(body.get("label") or ""))
            _send_json(handler, {"ok": True, "slot": slot, "cast": imagine.cast_slots})
        except Exception as exc:
            _send_json(handler, {"ok": False, "error": str(exc)}, 400)
        return True

    if clean == "/api/imagine/cast/remove":
        ok = imagine.remove_cast_asset(str(body.get("asset_id") or ""))
        _send_json(handler, {"ok": ok, "cast": imagine.cast_slots})
        return True

    if clean == "/api/imagine/asset/delete":
        ok = imagine.delete_asset(str(body.get("asset_id") or ""))
        _send_json(handler, {"ok": ok})
        return True

    _send_json(handler, {"error": f"Unknown imagine route: {clean}"}, 404)
    return True
