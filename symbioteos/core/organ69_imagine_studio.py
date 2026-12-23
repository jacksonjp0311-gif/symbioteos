"""
SymbioteOS v41.0 Core Module: Organ 69 Symbiote Imagine Studio Bridge
=====================================================================
Connects the standalone clean-room `symbioteos.imagine_engine` package to the live
SymbioteOS Tri-Species Cognitive OS:
  - GPU Lock & Cinema 64 GB Lease Handoff via `Qwen4ExclusiveGPURuntime`
  - Live Cinematography & Storyboard Direction via Qwen4-35B Slot-0
  - Power/Thermal/Battery Enforcement via Organ 63 (`Organ63HardwareGovernor`)
  - Cryptographic Merkle DAG & OVIP Provenance Recording
  - Seamless Chat-in-Flow `<organ_call name="Organ69_Imagine">` Visual Cortex

Zero GPU VRAM in Python. Zero pickle weights. Strictly zero AI dashes.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from symbioteos.imagine_engine import ImagineEngine
from symbioteos.runtime_paths import MEDIA_DIR


class SymbioteEngineHostAdapter:
    """Bridges SymbioteEngine (Qwen4 + Organ 63 + Merkle DAG) into the standalone ImagineEngine."""

    def __init__(self, engine: Any) -> None:
        self.engine = engine

    def acquire_gpu_lock(self, timeout: float = 180.0) -> bool:
        q4 = getattr(self.engine, "qwen4", None)
        if q4 is None or not hasattr(q4, "lock"):
            return True
        return bool(q4.lock.acquire(timeout=timeout))

    def release_gpu_lock(self) -> None:
        q4 = getattr(self.engine, "qwen4", None)
        if q4 is not None and hasattr(q4, "lock"):
            try:
                q4.lock.release()
            except RuntimeError:
                pass

    def is_host_llm_running(self) -> bool:
        q4 = getattr(self.engine, "qwen4", None)
        if q4 is None:
            return False
        try:
            return bool(q4.available and q4._is_healthy())
        except Exception:
            return False

    def suspend_host_llm(self) -> bool:
        q4 = getattr(self.engine, "qwen4", None)
        if q4 is None:
            return True
        try:
            q4.stop()
            q4.available = False
            q4.status_detail = "Hibernated for Organ 69 Cinema 64 GB Lease"
            return True
        except Exception:
            return False

    def resume_host_llm(self) -> bool:
        q4 = getattr(self.engine, "qwen4", None)
        if q4 is None:
            return True
        try:
            return bool(q4.start())
        except Exception:
            return False

    def get_power_profile(self) -> dict[str, Any]:
        gov = getattr(self.engine, "organ63_governor", None)
        if gov is not None and hasattr(gov, "snapshot"):
            try:
                snap = gov.snapshot()
                return {
                    "profile": str(snap.get("active_profile") or snap.get("profile") or "AC_TURBO"),
                    "on_ac": snap.get("on_ac", True),
                    "battery_pct": snap.get("battery_pct"),
                    "ram_pct": snap.get("ram_pct", 0.0),
                    "watchdog_tripped": bool(snap.get("watchdog_tripped", False)),
                }
            except Exception:
                pass
        return {
            "profile": "AC_TURBO",
            "on_ac": True,
            "battery_pct": None,
            "ram_pct": 0.0,
            "watchdog_tripped": False,
        }

    def complete_director_prompt(self, system_prompt: str, user_prompt: str, max_tokens: int = 380) -> str | None:
        q4 = getattr(self.engine, "qwen4", None)
        if q4 is None or not self.is_host_llm_running():
            return None
        try:
            return q4.complete_once(
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                max_tokens=int(max_tokens),
                temperature=0.35,
            )
        except Exception:
            return None

    def record_provenance(self, kind: str, title: str, detail: str) -> dict[str, Any]:
        rec = getattr(self.engine, "_record_dag_hop", None)
        if callable(rec):
            try:
                rec(title, detail[:64], kind[:84], kind="ORGAN")
                return {"recorded": True}
            except Exception:
                pass
        return {"recorded": False}


class Organ69ImagineStudio:
    """Organ 69 facade exposing Symbiote Imagine both to HTTP/Studio and Chat-in-Flow."""

    def __init__(self, engine: Any, *, media_dir: Path | None = None) -> None:
        self.host_adapter = SymbioteEngineHostAdapter(engine)
        self.imagine = ImagineEngine(
            media_dir=media_dir or (MEDIA_DIR / "imagine"),
            host=self.host_adapter,
        )

    def status_snapshot(self) -> dict[str, Any]:
        return self.imagine.status_snapshot()

    @staticmethod
    def parse_organ_payload(raw_body: str) -> dict[str, Any]:
        """Parse plain English, shorthand prefix ('edit:', 'animate:', 'video:'), or JSON organ call."""
        txt = str(raw_body or "").strip()
        if txt.startswith("```"):
            lines = txt.splitlines()
            if lines and lines[0].lstrip().startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            txt = "\n".join(lines).strip()
        low = txt.lower()
        if low in ("", "status", "summary", "packs", "models"):
            return {"mode": "status"}
        if low in ("upscale", "upscale 2x", "upscale 4x"):
            return {"mode": "upscale", "scale": 4 if "4x" in low else 2}
        if txt.startswith("{"):
            try:
                obj = json.loads(txt)
                if isinstance(obj, dict):
                    return obj
            except Exception:
                pass
        m = re.match(r"^(image|t2i|edit|img2img|animate|video|i2v|t2v|cinema|upscale)\s*:\s*(.+)$", txt, re.I | re.S)
        if m:
            return {"mode": m.group(1).lower(), "prompt": m.group(2).strip()}
        return {"mode": "image", "prompt": txt}

    def execute_chat_organ(self, raw_body: str, *, session_id: str = "default") -> dict[str, Any]:
        """Execute Organ69_Imagine inline inside a live SymbioteOS chat turn."""
        req = self.parse_organ_payload(raw_body)
        mode = str(req.get("mode", "image")).strip().lower()
        if mode == "status":
            sn = self.imagine.status_snapshot()
            bins = sn["binaries"]
            packs_str = ", ".join(sn["installed_packs"]) or "none installed yet"
            val = (
                f"Vulkan={'READY' if bins['vulkan_ready'] else 'MISSING'} | "
                f"FFmpeg={'READY' if bins['video_mux_ready'] else 'MISSING'} | "
                f"Packs=[{packs_str}] | Lease={sn['arbiter']['lease_state']} | "
                f"Gallery={sn['gallery_count']} | Free={sn['disk_free_gb']}GB"
            )
            return {
                "organ": "Organ69_Imagine",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": val,
                "summary": (
                    f"Organ 69 Symbiote Imagine Studio status: {val}. "
                    f"Resident hot Vulkan server: {sn['arbiter']['resident_server']['status_detail']}. "
                    f"Zero-pickle enforcement active (.gguf/.safetensors only)."
                ),
                "imagine_status": sn,
            }

        if mode == "upscale":
            target_id = str(req.get("asset_id") or "")
            if not target_id:
                anchor = self.imagine.get_session_anchor(session_id)
                if anchor:
                    target_id = anchor["id"]
            if not target_id:
                return {
                    "organ": "Organ69_Imagine",
                    "verifier_status": "EXEC_FAIL",
                    "exact_value": "No prior image in session to upscale.",
                    "summary": "No image found in this session to upscale. Generate an image first.",
                }
            meta = self.imagine.upscale_asset(target_id, scale=int(req.get("scale") or 2), session_id=session_id)
            return self._asset_to_organ_receipt(meta)

        req["session_id"] = session_id
        # Avoid blocking Qwen4 on Director call inside an active Qwen4 tool turn if caller did not disable it
        req.setdefault("use_director", False)
        res = self.imagine.generate_sync(req)
        if not res.get("ok"):
            err = str(res.get("error") or "Generation failed.")
            return {
                "organ": "Organ69_Imagine",
                "verifier_status": "EXEC_FAIL",
                "exact_value": err[:160],
                "summary": f"Organ 69 Imagine notice: {err}",
                "imagine_error": res,
            }
        return self._asset_to_organ_receipt(res["asset"])

    @staticmethod
    def _asset_to_organ_receipt(asset: dict[str, Any]) -> dict[str, Any]:
        kind = str(asset.get("kind") or "image")
        media_kind = "video" if kind == "video" else "image"
        sec = round(float(asset.get("total_ms") or 0.0) / 1000.0, 2)
        val = (
            f"{asset.get('filename')} | {asset.get('width', '?')}x{asset.get('height', '?')} | "
            f"{sec}s ({asset.get('engine_path', 'vulkan')}) | seed={asset.get('seed')} | "
            f"sha={str(asset.get('sha256', ''))[:12]}"
        )
        return {
            "organ": "Organ69_Imagine",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": val,
            "summary": (
                f"Organ 69 rendered verified local {media_kind} `{asset.get('filename')}` "
                f"({asset.get('width')}x{asset.get('height')}, {sec}s, pack={asset.get('pack_title')}, "
                f"seed={asset.get('seed')}, SHA-256 `{str(asset.get('sha256', ''))[:16]}`). "
                "The asset is displayed inline above with 1-click Animate, Edit, Upscale, and Studio controls."
            ),
            "imagine_asset": asset,
            "visual": {
                "kind": "imagine_media",
                "media_kind": media_kind,
                "title": f"Symbiote Imagine ({asset.get('pack_title', 'Vulkan')})",
                "url": asset.get("url"),
                "poster_url": asset.get("poster_url"),
                "asset": asset,
            },
        }
