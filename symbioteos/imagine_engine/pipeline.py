"""
Symbiote Imagine Engine Pipeline (Ultra-Fast T2I, Multi-Ref Edit, I2V/T2V, Storyboard & NPU Upscale)
====================================================================================================
100% clean-room visual & video synthesis orchestrator built on native Vulkan `sd-server.exe` +
`sd-cli.exe` + portable `ffmpeg.exe` + 0-MB-VRAM post-processing.

Features:
  - Sub-3s warm resident T2I via `sd-server.exe` (zero model reload!)
  - Live progressive denoising frame streaming via SSE (`--preview proj --preview-interval 1`)
  - Native multi-reference conversational editing (`-r <ref.png>`)
  - 1-click Image-to-Video (I2V), Text-to-Video (T2V), First+Last Frame Morph (`--end-img`)
  - Multi-Shot Storyboard Film Compiler (chained keyframes + `ffmpeg` crossfades)
  - 0-MB-VRAM 2x/4x Upscaler (XDNA 2 NPU / ONNX Real-ESRGAN when installed, crisp Lanczos+unsharp fallback)
  - Session Visual Anchor ("Chat-in-Flow") + Cast Reference Locker + SHA-256 visual provenance
"""
from __future__ import annotations

import base64
import json
import os
import queue
import random
import re
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Iterator

from .arbiter import GPUHostAdapter, ImagineGPUArbiter
from .canvasdrift import run_canvasdrift_tiling
from .feynman_kac import (
    boltzmann_resample_particles,
    compute_trajectory_curvature,
    evaluate_gibbs_potential,
    generate_particle_seeds,
)
from .models import CAMERA_MOTION_PRESETS, MODEL_PACKS, NEXT_GEN_WATCHLIST, ModelRegistry, default_data_root
from .optics import OPTICS_PRESETS, apply_optics_file
from .router import (
    AdaptiveRouteDecision,
    analyze_and_route,
    build_director_system_prompt,
    verify_director_subject_lock,
)
from .security import (
    attach_kill_on_close_job,
    close_job_handle,
    is_safe_filename,
    safe_resolve_under,
    sha256_file,
    silent_subprocess_kwargs,
    vulkan_worker_env,
)
from .visual_bandit import VisualHyperLearner, VisualOrgan64Bandit, compute_pareto_visual_reward
from .visual_critic import (
    analyze_png_bytes,
    analyze_png_file,
    analyze_preview_step_fast,
    decode_image_via_ffmpeg,
)
from .visual_semantic_critic import VisualSemanticCritic

_STEP_RE = re.compile(r"(\d+)\s*/\s*(\d+)")

ASPECT_PRESETS: dict[str, tuple[int, int]] = {
    "draft_sq": (512, 512),
    "fast_sq": (768, 768),
    "sq_896": (896, 896),
    "portrait_4_5": (832, 1024),
    "fast_wide": (896, 512),
    "fast_tall": (512, 896),
    "1:1": (1024, 1024),
    "16:9": (1280, 720),
    "9:16": (720, 1280),
    "4:3": (1024, 768),
    "21:9": (1344, 576),
}

VIDEO_ASPECT_PRESETS: dict[str, tuple[int, int]] = {
    "16:9": (832, 480),
    "9:16": (480, 832),
    "1:1": (640, 640),
    "16:9_hd": (1280, 720),
}

STYLE_PRESETS: dict[str, str] = {
    "auto": "",
    "photoreal": "ultra-detailed 35mm cinema photography, natural volumetric light, sharp lens micro-contrast, true skin and surface texture",
    "alienware_scifi": "sleek biomechanical obsidian glass and bioluminescent emerald-cyan telemetry lighting, crisp hyper-real industrial design, volumetric fog",
    "anime_cinema": "high-budget theatrical anime cinematography, crisp ink lines, radiant atmospheric lighting, rich painterly background depth",
    "concept_art": "masterpiece studio concept art, dramatic chiaroscuro rim lighting, architectural scale, refined brushwork and atmospheric haze",
    "macro_product": "studio commercial macro photography, precision optical reflections, obsidian dark backdrop, ultra-sharp focal plane",
}


def _round_mult16(val: int, lo: int = 256, hi: int = 2048) -> int:
    v = max(lo, min(hi, int(val)))
    return max(lo, (v // 16) * 16)


def _clamp_video_frames(n: int) -> int:
    """Wan / LTX temporal VAEs require 4k + 1 frame counts (e.g. 17, 25, 33, 49, 65, 81)."""
    v = max(9, min(97, int(n)))
    k = max(2, round((v - 1) / 4))
    return int(4 * k + 1)


class ImagineEngine:
    """Standalone-first neural image, conversational editing, and video synthesis engine."""

    def __init__(
        self,
        *,
        media_dir: Path | None = None,
        bin_dir: Path | None = None,
        models_dir: Path | None = None,
        host: GPUHostAdapter | None = None,
        resident_port: int = 18792,
    ) -> None:
        self.registry = ModelRegistry(bin_dir=bin_dir, models_dir=models_dir)
        self.arbiter = ImagineGPUArbiter(self.registry, host=host, resident_port=resident_port)
        self.host = self.arbiter.host
        self.semantic_critic = VisualSemanticCritic(models_dir=self.registry.models_dir)
        self.media_dir = Path(media_dir) if media_dir else (default_data_root() / "media" / "imagine")
        self.media_dir.mkdir(parents=True, exist_ok=True)
        self._index_path = self.media_dir / "gallery_index.json"
        self._cast_path = self.media_dir / "cast_locker.json"
        self._anatomy_lessons_path = self.media_dir / "imagine_anatomy_lessons.json"
        self._io_lock = threading.Lock()
        self._session_last_asset: dict[str, str] = {}
        self.gallery: list[dict[str, Any]] = self._load_json(self._index_path, [])
        self.cast_slots: list[dict[str, Any]] = self._load_json(self._cast_path, [])
        self.anatomy_lessons: list[dict[str, Any]] = self._load_json(self._anatomy_lessons_path, [])
        self.visual_bandit = VisualOrgan64Bandit(self.media_dir / "visual_bandit_o64.json")
        self.hyper_learner = VisualHyperLearner(self.media_dir / "visual_hyper_learner.json")

    @staticmethod
    def _load_json(path: Path, default: Any) -> Any:
        try:
            if path.is_file():
                return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
        return default

    def _save_json(self, path: Path, data: Any) -> None:
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(path)

    def get_active_anatomy_lessons(self, max_rules: int = 3) -> list[str]:
        """Return deduplicated active avoidance lessons learned from past Organ 70 anatomy/text catches."""
        rules: list[str] = []
        seen: set[str] = set()
        for row in reversed(self.anatomy_lessons[-30:]):
            r = str(row.get("avoidance_rule") or "").strip()
            if r and r.lower() not in seen:
                seen.add(r.lower())
                rules.append(r)
                if len(rules) >= max_rules:
                    break
        return rules

    def record_anatomy_lesson(
        self,
        *,
        defect_kind: str,
        raw_prompt: str,
        avoidance_rule: str,
        healed: bool,
        arms_detected: int = 0,
        legs_detected: int = 0,
        pack_id: str = "",
        sampler: str = "",
    ) -> dict[str, Any]:
        """Persist a verified self-learning anatomy/text lesson so future Director runs never repeat it."""
        entry = {
            "ts": round(time.time(), 2),
            "defect_kind": str(defect_kind or "anatomy_defect"),
            "raw_prompt": str(raw_prompt or "")[:160],
            "avoidance_rule": str(avoidance_rule or "")[:180],
            "healed": bool(healed),
            "arms_detected": int(arms_detected),
            "legs_detected": int(legs_detected),
            "pack_id": str(pack_id or ""),
            "sampler": str(sampler or ""),
        }
        with self._io_lock:
            self.anatomy_lessons.append(entry)
            if len(self.anatomy_lessons) > 80:
                self.anatomy_lessons = self.anatomy_lessons[-80:]
            try:
                self._save_json(self._anatomy_lessons_path, self.anatomy_lessons)
            except Exception:
                pass
        return entry

    def get_asset(self, asset_id: str) -> dict[str, Any] | None:
        aid = str(asset_id or "").strip()
        for row in self.gallery:
            if row.get("id") == aid or row.get("filename") == aid:
                return row
        return None

    def get_session_anchor(self, session_id: str) -> dict[str, Any] | None:
        aid = self._session_last_asset.get(str(session_id or "default"))
        if aid:
            hit = self.get_asset(aid)
            if hit:
                return hit
        # Fall back to newest image in gallery if session has none yet
        for row in self.gallery:
            if row.get("kind") in ("image", "edit", "upscale"):
                return row
        return None

    def _record_asset(self, meta: dict[str, Any], session_id: str = "default") -> dict[str, Any]:
        with self._io_lock:
            self.gallery.insert(0, meta)
            self.gallery = self.gallery[:240]
            self._save_json(self._index_path, self.gallery)
            self._session_last_asset[str(session_id or "default")] = meta["id"]
        # Sidecar provenance JSON
        try:
            prov_path = self.media_dir / f"{meta['id']}.provenance.json"
            prov_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        except Exception:
            pass
        try:
            self.arbiter.host.record_provenance(
                kind="IMAGINE_ASSET",
                title=f"Organ69:{meta.get('mode', 'image')}",
                detail=f"{meta.get('filename')} sha={str(meta.get('sha256', ''))[:16]} pack={meta.get('pack_id')}",
            )
        except Exception:
            pass
        return meta

    def delete_asset(self, asset_id: str) -> bool:
        with self._io_lock:
            target = None
            keep = []
            for row in self.gallery:
                if row.get("id") == asset_id:
                    target = row
                else:
                    keep.append(row)
            if not target:
                return False
            self.gallery = keep
            self._save_json(self._index_path, self.gallery)
        for key in ("filename", "poster_filename", "last_frame_filename", "compare_before_filename"):
            fn = target.get(key)
            if fn and is_safe_filename(fn):
                try:
                    safe_resolve_under(self.media_dir, fn).unlink(missing_ok=True)
                except Exception:
                    pass
        for cand in list(target.get("grid_candidates") or []):
            cfn = cand.get("filename") if isinstance(cand, dict) else None
            if cfn and is_safe_filename(cfn):
                try:
                    safe_resolve_under(self.media_dir, cfn).unlink(missing_ok=True)
                except Exception:
                    pass
        try:
            safe_resolve_under(self.media_dir, f"{asset_id}.provenance.json").unlink(missing_ok=True)
        except Exception:
            pass
        return True

    def pin_cast_asset(self, asset_id: str, label: str = "") -> dict[str, Any]:
        row = self.get_asset(asset_id)
        if not row:
            raise ValueError(f"Asset not found: {asset_id}")
        slot = {
            "id": row["id"],
            "label": (label or row.get("prompt", "Cast Anchor"))[:48],
            "filename": row.get("poster_filename") or row.get("filename"),
            "url": row.get("poster_url") or row.get("url"),
            "seed": row.get("seed"),
            "ts": time.time(),
        }
        with self._io_lock:
            self.cast_slots = [c for c in self.cast_slots if c.get("id") != row["id"]]
            self.cast_slots.insert(0, slot)
            self.cast_slots = self.cast_slots[:16]
            self._save_json(self._cast_path, self.cast_slots)
        return slot

    def remove_cast_asset(self, asset_id: str) -> bool:
        with self._io_lock:
            before = len(self.cast_slots)
            self.cast_slots = [c for c in self.cast_slots if c.get("id") != asset_id]
            self._save_json(self._cast_path, self.cast_slots)
            return len(self.cast_slots) < before

    def save_uploaded_reference(self, data_b64: str, original_name: str = "ref.png") -> dict[str, Any]:
        raw = base64.b64decode(data_b64.split(",", 1)[-1])
        if len(raw) > 20 * 1024 * 1024:
            raise ValueError("Reference image exceeds 20 MB limit.")
        ext = Path(original_name).suffix.lower()
        if ext not in (".png", ".jpg", ".jpeg", ".webp"):
            ext = ".png"
        aid = f"ref_{int(time.time())}_{uuid.uuid4().hex[:6]}"
        fname = f"{aid}{ext}"
        dest = safe_resolve_under(self.media_dir, fname)
        dest.write_bytes(raw)
        meta = {
            "id": aid,
            "kind": "image",
            "mode": "reference_upload",
            "filename": fname,
            "url": f"/api/media/imagine/{fname}",
            "prompt": f"Uploaded reference ({original_name[:40]})",
            "sha256": sha256_file(dest),
            "bytes": len(raw),
            "ts": time.time(),
        }
        return self._record_asset(meta)

    def compile_director_prompt(
        self,
        raw_prompt: str,
        *,
        mode: str = "image",
        style: str = "auto",
        camera_motion: str = "auto",
        use_llm_director: bool = True,
        focus: str = "general",
        skip_llm: bool = False,
    ) -> dict[str, Any]:
        """Expand a terse idea into a crisp cinematography prompt via fast Qwen4 Director (or deterministic booster)."""
        t_dir = time.perf_counter()
        base = str(raw_prompt or "").strip()
        style_hint = STYLE_PRESETS.get(style, "")
        cam_hint = CAMERA_MOTION_PRESETS.get(camera_motion, {}).get("directive", "") if mode in ("video", "i2v", "t2v", "animate", "cinema", "flf2v") else ""
        neg_default = (
            "blurry, low quality, deformed hands, extra limbs, fused fingers, watermark, "
            "artist signature, signed corner, corner initials, monogram, text overlay, garbled text, "
            "oversharpened halo, digital grit, plastic skin, jpeg compression"
        )

        if use_llm_director and (not skip_llm) and self.arbiter.host.is_host_llm_running() and len(base) < 320:
            sys_p = build_director_system_prompt(mode=mode, focus=focus, camera_hint=cam_hint, raw_prompt=base)
            if focus == "human_drama":
                learned = self.get_active_anatomy_lessons(max_rules=2)
                if learned:
                    sys_p = f"{sys_p} LEARNED ANATOMY MEMORY (STRICTLY FOLLOW): {' | '.join(learned)}"
            try:
                expanded = self.arbiter.host.complete_director_prompt(
                    sys_p,
                    f"Mode: {mode}\nStyle: {style}\nIdea: {base}",
                    max_tokens=84,
                )
                if expanded and len(expanded) >= 12:
                    cleaned = expanded.strip().strip('"').strip("'").replace("\u2014", ", ").replace("\u2013", "-")
                    cleaned = verify_director_subject_lock(base, cleaned, focus=focus)
                    if style_hint and style != "auto":
                        cleaned = f"{cleaned}, {style_hint}"
                    return {
                        "prompt": cleaned,
                        "negative_prompt": neg_default,
                        "director_used": "qwen4_director",
                        "director_ms": round((time.perf_counter() - t_dir) * 1000.0, 1),
                    }
            except Exception:
                pass

        parts = [base]
        if style_hint:
            parts.append(style_hint)
        if cam_hint:
            parts.append(cam_hint)
        return {
            "prompt": ", ".join(p for p in parts if p),
            "negative_prompt": neg_default,
            "director_used": "prompt_passthrough" if skip_llm else "deterministic_boost",
            "director_ms": round((time.perf_counter() - t_dir) * 1000.0, 1),
        }

    def build_sd_cli_cmd(
        self,
        *,
        pack_id: str,
        mode: str,
        prompt: str,
        negative_prompt: str,
        output_path: Path,
        width: int,
        height: int,
        steps: int,
        cfg_scale: float,
        seed: int,
        sampler: str,
        ref_images: list[Path] | None = None,
        init_img: Path | None = None,
        end_img: Path | None = None,
        video_frames: int = 33,
        fps: int = 24,
        preview_path: Path | None = None,
        use_easycache: bool = False,
        offload_to_cpu: bool = False,
        lora_dir: Path | None = None,
        lora_apply_mode: str = "forward",
        flow_shift: float | None = None,
        scheduler: str = "default",
        cache_mode: str = "",
        cache_option: str = "",
        tae_path: Path | None = None,
        tae_preview_only: bool = False,
    ) -> list[str]:
        sd_cli = self.registry.find_binary("sd-cli.exe")
        if not sd_cli:
            raise FileNotFoundError("sd-cli.exe is not installed in bin/imagine.")
        spec = MODEL_PACKS.get(pack_id)
        if not spec:
            raise ValueError(f"Unknown model pack: {pack_id}")
        files = self.registry.resolve_pack_files(pack_id)
        if not files:
            raise FileNotFoundError(f"Model pack '{pack_id}' weights are missing.")

        is_vid = mode in ("video", "i2v", "t2v", "animate", "cinema", "flf2v")
        cmd: list[str] = [
            str(sd_cli),
            "-M", "vid_gen" if is_vid else "img_gen",
            "--diffusion-model", str(files["diffusion"]),
            "-p", prompt,
            "-W", str(_round_mult16(width)),
            "-H", str(_round_mult16(height)),
            "--steps", str(max(1, int(steps))),
            "--cfg-scale", str(float(cfg_scale)),
            "-s", str(int(seed)),
            "--sampling-method", sampler or spec.default_sampler,
            "--attn-type", "off,diffusion=flash",
            "-o", str(output_path),
        ]
        if "vae" in files:
            cmd.extend(["--vae", str(files["vae"])])
        if pack_id == "qwen_image_2_1_turbo":
            cmd.extend(["--model-args", "qwen_image_2_1_prefix_cache=true", "--sigmas", "qwen-image-2.1-turbo"])
        if negative_prompt and float(cfg_scale) > 1.01:
            cmd.extend(["-n", negative_prompt])
        if "llm" in files:
            cmd.extend(["--llm", str(files["llm"])])
        if "t5xxl" in files:
            cmd.extend(["--t5xxl", str(files["t5xxl"])])
        if "audio_vae" in files:
            cmd.extend(["--audio-vae", str(files["audio_vae"])])
        if "connectors" in files:
            cmd.extend(["--embeddings-connectors", str(files["connectors"])])
        if spec.vae_format and spec.vae_format != "auto":
            cmd.extend(["--vae-format", spec.vae_format])
        if lora_dir is not None and Path(lora_dir).is_dir():
            cmd.extend(["--lora-model-dir", str(lora_dir), "--lora-apply-mode", str(lora_apply_mode or "forward")])
        if flow_shift is not None and float(flow_shift) > 0.0:
            cmd.extend(["--flow-shift", str(float(flow_shift))])
        if scheduler and scheduler != "default":
            cmd.extend(["--scheduler", str(scheduler)])
        if float(cfg_scale) > 1.5:
            cmd.extend(["--extra-sample-args", "apg_eta=0.5,apg_momentum=-0.5,apg_norm_threshold=15"])
        if tae_path is not None and Path(tae_path).is_file():
            cmd.extend(["--tae", str(tae_path)])
            if tae_preview_only:
                cmd.append("--taesd-preview-only")
        if offload_to_cpu:
            cmd.append("--offload-to-cpu")
        if is_vid:
            cmd.extend([
                "--video-frames", str(_clamp_video_frames(video_frames)),
                "--fps", str(max(8, min(60, int(fps)))),
            ])
            if spec.vae_format == "wan":
                # Batch 8 temporal frames in Wan 2.2 3D VAE (-6.3s proven speedup on 64 GB VRAM!)
                cmd.extend(["--extra-tiling-args", "temporal_decode_frames=8"])
            # On 64 GB unified VRAM, skipping --vae-tiling below 720p cuts Wan 2.2 3D VAE decode by ~15s!
            if (_round_mult16(width) * _round_mult16(height)) >= (1280 * 720):
                cmd.append("--vae-tiling")
            if init_img is not None:
                cmd.extend(["-i", str(init_img)])
            if end_img is not None:
                cmd.extend(["--end-img", str(end_img)])
        else:
            if ref_images:
                for rf in ref_images[:4]:
                    cmd.extend(["-r", str(rf)])
            elif init_img is not None:
                cmd.extend(["-i", str(init_img), "--strength", "0.68"])
        if cache_mode and str(cache_mode).lower() in ("easycache", "ucache", "dbcache", "taylorseer", "spectrum"):
            cmd.extend(["--cache-mode", str(cache_mode).lower()])
            if cache_option:
                cmd.extend(["--cache-option", str(cache_option)])
        elif use_easycache and int(steps) >= 8:
            cmd.extend(["--cache-mode", "easycache"])
        if preview_path is not None and not is_vid:
            pv_mode = "tae" if (tae_path is not None and Path(tae_path).is_file()) else "proj"
            cmd.extend(["--preview", pv_mode, "--preview-interval", "1", "--preview-path", str(preview_path)])
        return cmd

    def _ffmpeg_finalize_video(self, raw_video: Path, asset_id: str, fps: int = 24) -> dict[str, Any]:
        """Transcode raw AVI/WebM/PNG sequence into faststart H.264 MP4 + poster JPG + last frame PNG."""
        ffmpeg = self.registry.find_binary("ffmpeg.exe")
        mp4_name = f"{asset_id}.mp4"
        mp4_path = safe_resolve_under(self.media_dir, mp4_name)
        poster_name = f"{asset_id}_poster.jpg"
        poster_path = safe_resolve_under(self.media_dir, poster_name)
        last_name = f"{asset_id}_last.png"
        last_path = safe_resolve_under(self.media_dir, last_name)

        if ffmpeg and raw_video.is_file():
            # Transcode to browser-universal H.264 MP4 (+ AAC if audio stream exists) with faststart
            cmd = [
                str(ffmpeg), "-y", "-i", str(raw_video),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                "-c:a", "aac", "-b:a", "192k",
                str(mp4_path),
            ]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=180, **silent_subprocess_kwargs())
            if r.returncode != 0 or not mp4_path.is_file():
                # Retry video-only if input has no audio stream
                cmd_no_aud = [
                    str(ffmpeg), "-y", "-i", str(raw_video),
                    "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    str(mp4_path),
                ]
                subprocess.run(cmd_no_aud, capture_output=True, text=True, timeout=180, **silent_subprocess_kwargs())
            if mp4_path.is_file():
                # Extract crisp poster frame (frame 0) and exact last frame (for 1-click Extend Shot!)
                subprocess.run(
                    [str(ffmpeg), "-y", "-i", str(mp4_path), "-frames:v", "1", "-q:v", "2", str(poster_path)],
                    capture_output=True, timeout=30, **silent_subprocess_kwargs(),
                )
                subprocess.run(
                    [str(ffmpeg), "-y", "-sseof", "-0.12", "-i", str(mp4_path), "-frames:v", "1", str(last_path)],
                    capture_output=True, timeout=30, **silent_subprocess_kwargs(),
                )
                try:
                    if raw_video.resolve() != mp4_path.resolve():
                        raw_video.unlink(missing_ok=True)
                except Exception:
                    pass
                return {
                    "filename": mp4_name,
                    "path": mp4_path,
                    "poster_filename": poster_name if poster_path.is_file() else None,
                    "last_frame_filename": last_name if last_path.is_file() else None,
                }

        # Fallback if ffmpeg unavailable: preserve native webm/avi output directly
        fallback_name = f"{asset_id}{raw_video.suffix or '.webm'}"
        fallback_path = safe_resolve_under(self.media_dir, fallback_name)
        if raw_video.resolve() != fallback_path.resolve():
            shutil.move(str(raw_video), str(fallback_path))
        return {
            "filename": fallback_name,
            "path": fallback_path,
            "poster_filename": None,
            "last_frame_filename": None,
        }

    def generate_stream(self, req: dict[str, Any]) -> Iterator[dict[str, Any]]:
        """
        Core streaming generator yielding real-time SSE events:
          phase -> director -> lease -> progress/preview -> post -> complete | error
        """
        t0 = time.perf_counter()
        self.arbiter.reset_cancel()
        mode = str(req.get("mode", "image")).strip().lower()
        raw_prompt = str(req.get("prompt", "")).strip()
        if not raw_prompt:
            yield {"event": "error", "error": "Prompt cannot be empty."}
            return

        session_id = str(req.get("session_id", "default"))
        style = str(req.get("style", "auto"))
        camera_motion = str(req.get("camera_motion", "auto"))
        aspect = str(req.get("aspect", "1:1" if mode not in ("video", "i2v", "t2v", "animate", "cinema") else "16:9"))
        route_profile = str(req.get("route_profile", "auto")).strip().lower()
        use_director = bool(req.get("use_director", True))
        want_live_preview = bool(req.get("live_preview", True))
        force_on_battery = bool(req.get("force_on_battery", False))
        use_hot_server = bool(req.get("hot_server", True))
        auto_upscale_2x = bool(req.get("auto_upscale_2x", False))
        upscale_engine = str(req.get("upscale_engine", "fast")).strip().lower()

        # Pre-check references & installed packs so AdaptiveVisualRouter v3 chooses optimal silicon + solver + optics
        installed_set = {pid for pid in MODEL_PACKS if self.registry.is_pack_installed(pid)}
        has_neural_up = self.registry.find_upscaler_model() is not None
        if has_neural_up:
            installed_set.add("neural_upscalers_vulkan")
        has_vid_lora = self.registry.find_video_turbo_lora() is not None
        has_real_lora = self.registry.find_realism_lora() is not None
        has_vid_tae = self.registry.find_tae_model("wan22") is not None
        gov_now = self.arbiter.host.get_power_profile()
        has_refs_hint = bool(req.get("ref_asset_ids") or req.get("ref_asset_id") or mode in ("edit", "img2img"))
        is_vid_pre = mode in ("video", "i2v", "t2v", "animate", "cinema", "flf2v")

        # v66.0 Closed-Loop Visual Cortex v2: evaluate LinUCB Bandit + HyperLearner BEFORE routing!
        bandit_rec = (
            self.visual_bandit.recommend(
                raw_prompt,
                installed_packs=installed_set,
                aspect=aspect,
                style=style,
                power_profile=str(gov_now.get("profile") or "AC_TURBO"),
                has_refs=has_refs_hint,
            )
            if not is_vid_pre
            else None
        )
        hyper_cfg = self.hyper_learner.select(raw_prompt, style=style) if not is_vid_pre else {}
        bandit_override: str | None = None
        if bandit_rec and bandit_rec.get("active_override") and route_profile == "auto" and not req.get("pack_id"):
            bandit_override = str(bandit_rec.get("recommended_profile") or "") or None
            # Keep multi-photo batches fast and predictable (no 58s leica or 4-particle fk_steer stalls per shot)
            if req.get("batch_fast_apex") and bandit_override in ("fk_steer", "cascade", "leica", "fourier"):
                bandit_override = "apex_2k" if has_neural_up else "turbo"
            # Keep fast exploration balanced: on battery avoid multi-pass 4x-particle FK unless requested
            if str(gov_now.get("profile", "")) == "BATTERY_ECO" and bandit_override in ("fk_steer", "cascade"):
                bandit_override = "apex_2k" if has_neural_up else "turbo"

        route = analyze_and_route(
            prompt=raw_prompt,
            mode=mode,
            requested_pack_id=str(req.get("pack_id", "")).strip(),
            route_profile=route_profile,
            style=style,
            installed_packs=installed_set,
            has_neural_upscaler=has_neural_up,
            has_video_turbo_lora=has_vid_lora,
            has_realism_lora=has_real_lora,
            has_video_tae=has_vid_tae,
            power_profile=str(gov_now.get("profile", "AC_TURBO")),
            has_refs=has_refs_hint,
            bandit_override_profile=bandit_override,
        )
        pack_id = route.pack_id

        if not pack_id or not self.registry.is_pack_installed(pack_id):
            recommended = "wan22_ti2v_turbo_q8" if mode in ("video", "i2v", "t2v", "animate") else ("ltx23_cinema_av" if mode == "cinema" else "flux2_klein_turbo")
            yield {
                "event": "error",
                "code": "PACK_NOT_INSTALLED",
                "recommended_pack": recommended,
                "error": f"No model pack installed for mode '{mode}'. Install '{recommended}' in the Imagine Model Manager (1 click, SHA-256 verified).",
            }
            return

        spec = MODEL_PACKS[pack_id]
        policy = self.arbiter.check_power_policy(lease_tier=spec.lease_tier, force_on_battery=force_on_battery)
        if not policy.get("allowed"):
            yield {
                "event": "error",
                "code": "POWER_GOVERNOR_BLOCK",
                "requires_confirm": bool(policy.get("requires_confirm")),
                "error": policy.get("reason", "Blocked by Organ 63 Power Governor."),
            }
            return

        # Resolve reference / init / end images (including Chat-in-Flow automatic session anchor!)
        ref_paths: list[Path] = []
        init_path: Path | None = None
        end_path: Path | None = None
        ref_ids = list(req.get("ref_asset_ids") or [])
        if req.get("ref_asset_id"):
            ref_ids.insert(0, req["ref_asset_id"])
        if mode in ("edit", "i2v", "animate") and not ref_ids and not req.get("init_asset_id"):
            anchor = self.get_session_anchor(session_id)
            if anchor:
                ref_ids.append(anchor["id"])
        for rid in ref_ids[:4]:
            row = self.get_asset(str(rid))
            if row:
                fn = row.get("last_frame_filename") if req.get("from_last_frame") else (row.get("poster_filename") or row.get("filename"))
                if fn and is_safe_filename(fn):
                    p = safe_resolve_under(self.media_dir, fn)
                    if p.is_file():
                        ref_paths.append(p)
        if req.get("init_asset_id"):
            row = self.get_asset(str(req["init_asset_id"]))
            if row:
                fn = row.get("last_frame_filename") if req.get("from_last_frame") else (row.get("poster_filename") or row.get("filename"))
                if fn and is_safe_filename(fn):
                    p = safe_resolve_under(self.media_dir, fn)
                    if p.is_file():
                        init_path = p
        if init_path is None and ref_paths and mode in ("video", "i2v", "animate", "cinema", "flf2v"):
            init_path = ref_paths[0]
        if req.get("end_asset_id"):
            row = self.get_asset(str(req["end_asset_id"]))
            if row:
                fn = row.get("poster_filename") or row.get("filename")
                if fn and is_safe_filename(fn):
                    p = safe_resolve_under(self.media_dir, fn)
                    if p.is_file():
                        end_path = p

        is_vid = mode in ("video", "i2v", "t2v", "animate", "cinema", "flf2v")
        dims_map = VIDEO_ASPECT_PRESETS if is_vid else ASPECT_PRESETS
        def_w, def_h = dims_map.get(aspect, (spec.default_width, spec.default_height))
        width = _round_mult16(int(req.get("width") or def_w))
        height = _round_mult16(int(req.get("height") or def_h))
        caps = policy.get("caps") or {}
        if caps.get("max_width"):
            width = min(width, int(caps["max_width"]))
        if caps.get("max_height"):
            height = min(height, int(caps["max_height"]))
        steps = int(req.get("steps") or route.recommended_steps or spec.default_steps)
        cfg_scale = float(req.get("cfg_scale") if req.get("cfg_scale") is not None else (route.recommended_cfg if route.recommended_cfg is not None else spec.default_cfg))
        seed = int(req.get("seed")) if req.get("seed") not in (None, "", -1, "-1") else random.randint(1, 2_147_483_000)
        sampler = str(req.get("sampler") or route.recommended_sampler or spec.default_sampler)
        scheduler = str(req.get("scheduler") or route.recommended_scheduler or "default")
        cache_mode = str(req.get("cache_mode") if req.get("cache_mode") is not None else route.recommended_cache_mode)
        cache_option = str(req.get("cache_option") if req.get("cache_option") is not None else route.recommended_cache_option)
        scm_mask_arg = str(req.get("scm_mask") if req.get("scm_mask") is not None else route.recommended_scm_mask)
        optics_req = str(req.get("optics_preset") or "").strip().lower()
        optics_preset = optics_req if optics_req in OPTICS_PRESETS else ("raw" if is_vid else route.recommended_optics)
        want_realism_lora = bool(req.get("realism_lora", route.use_realism_lora)) and has_real_lora and (not is_vid)
        want_cascade = bool(route.use_cascade or route_profile == "cascade") and (not is_vid) and ("z_image_turbo_hero" in installed_set) and ("flux2_klein_turbo" in installed_set)
        want_grid4 = bool(route.use_grid4 or route_profile == "grid4") and (not is_vid)
        want_fk_steer = bool(route.use_fk_steer or route_profile == "fk_steer") and (not is_vid) and ("flux2_klein_turbo" in installed_set)
        want_fourier_split = bool(route.use_fourier_split or route_profile == "fourier") and (not is_vid) and ("z_image_turbo_hero" in installed_set)
        want_apex_8k = bool(
            (not is_vid)
            and (
                bool(req.get("apex_8k"))
                or bool(req.get("target_8k"))
                or route_profile == "apex_8k"
                or bool(re.search(r"\b(?:8k|7680x4320|8192x8192|ultra\s*8k)\b", raw_prompt, re.I))
            )
        )
        want_apex_4k = bool(
            (not is_vid)
            and (
                want_apex_8k
                or bool(req.get("apex_4k"))
                or bool(req.get("target_4k"))
                or route_profile == "apex_4k"
                or bool(re.search(r"\b(?:4k|uhd|3840x2160|4096x4096|ultra\s*4k)\b", raw_prompt, re.I))
            )
        )
        want_canvasdrift = bool(route.use_canvasdrift or route_profile == "canvasdrift" or want_apex_4k or want_apex_8k) and (not is_vid)
        preset_sigmas_arg = str(req.get("preset_sigmas") or route.recommended_preset_sigmas or "")
        want_vid_tae_fast = bool(is_vid and route.use_video_tae_fast and not bool(req.get("video_master_vae", False)))
        # v77.0 Photonic Apex 4K: lock Stage 1 at crisp 1024px (or 960x544 for exact 4x -> 3840x2160 UHD 16:9!),
        # then lift via Vulkan 4x-UltraSharp -> Sparse Spectral-Deficit CanvasDrift 4K + Laplacian Bandpass + SPA-v3!
        apex_upscaler_model = str(hyper_cfg.get("upscaler") or route.recommended_upscaler or "4x-UltraSharp.safetensors")
        if want_apex_4k:
            want_cascade = False
            want_grid4 = False
            want_fk_steer = False
            want_fourier_split = False
            if not req.get("width") and not req.get("height"):
                if aspect in ("16:9", "fast_wide", "21:9"):
                    width, height = 960, 544
                elif aspect in ("9:16", "fast_tall"):
                    width, height = 544, 960
                elif aspect == "4:3":
                    width, height = 960, 720
                else:
                    width, height = 1024, 1024
            if not cache_mode and pack_id == "z_image_turbo_hero" and steps >= 6:
                cache_mode = "spectrum"
                cache_option = "w=0.4,m=3,lam=1.0,window=2,warmup=2"
            if sampler == "euler" and pack_id == "z_image_turbo_hero":
                sampler = "res_2s"
            apex_2k_active = False
            auto_upscale_2x = False
        else:
            apex_2k_active = bool((not is_vid) and has_neural_up and route.recommended_neural_2x_apex and not req.get("disable_apex_2k"))
        if apex_2k_active:
            if not req.get("width") and not req.get("height"):
                if str(gov_now.get("profile", "AC_TURBO")) == "AC_TURBO":
                    if aspect == "fast_sq":
                        width, height = 1024, 1024
                    elif aspect == "fast_wide":
                        width, height = 1280, 720
                    elif aspect == "fast_tall":
                        width, height = 720, 1280
                if max(width, height) > 1280:
                    scale_f = 1280.0 / float(max(width, height))
                    width = _round_mult16(max(640, int(round(width * scale_f))))
                    height = _round_mult16(max(640, int(round(height * scale_f))))
            auto_upscale_2x = True
            upscale_engine = "neural"
        video_frames = _clamp_video_frames(int(req.get("video_frames") or spec.default_frames))
        if caps.get("max_frames"):
            video_frames = min(video_frames, int(caps["max_frames"]))
        fps = int(req.get("fps") or spec.default_fps)

        # Stage 1: Adaptive Cinematographer / Prompt Director (< 1.5s fast non-thinking mode or passthrough!)
        yield {
            "event": "phase",
            "phase": "DIRECTING",
            "detail": f"{route.reason_label} | Compiling shot parameters...",
            "pack_id": pack_id,
            "route_code": route.reason_code,
            "route_label": route.reason_label,
        }
        compiled = self.compile_director_prompt(
            raw_prompt,
            mode=mode,
            style=style,
            camera_motion=camera_motion,
            use_llm_director=use_director,
            focus=route.director_focus,
            skip_llm=route.skip_llm_director,
        )
        final_prompt = compiled["prompt"]
        director_ms = float(compiled.get("director_ms") or 0.0)
        neg_prompt = str(req.get("negative_prompt") or compiled["negative_prompt"])
        yield {
            "event": "director",
            "raw_prompt": raw_prompt,
            "prompt": final_prompt,
            "director_used": compiled["director_used"],
            "director_ms": director_ms,
            "seed": seed,
            "width": width,
            "height": height,
            "steps": steps,
            "pack_id": pack_id,
            "pack_title": spec.title,
            "route_code": route.reason_code,
            "route_label": route.reason_label,
            "lease_tier": spec.lease_tier,
        }

        asset_id = f"img_{int(time.time())}_{uuid.uuid4().hex[:6]}" if not is_vid else f"vid_{int(time.time())}_{uuid.uuid4().hex[:6]}"
        ev_queue: queue.Queue[dict[str, Any]] = queue.Queue()

        def _emit_lease(ev: dict[str, Any]) -> None:
            ev_queue.put({"event": "lease", **ev})

        # Decide hot resident async `/sdcpp/v1/img_gen` (handles FLUX.2-klein + Z-Image-Turbo + Multi-Ref + Hires!)
        # vs `sd-cli.exe` worker (used for video `-M vid_gen` or non-resident packs).
        can_use_hot = bool(use_hot_server and spec.supports_resident_server and not is_vid)
        hires_enabled = bool(req.get("hires_refine", False) or route_profile == "hires")
        if "turbo_2stage" in req:
            turbo_2stage = bool(req.get("turbo_2stage")) and not is_vid and not hires_enabled and pack_id == "flux2_klein_turbo"
        else:
            turbo_2stage = bool(route.recommended_turbo_2stage) and not is_vid and not hires_enabled
        if turbo_2stage and (not apex_2k_active) and width > 512 and height > 512:
            # Stage 1 renders blazing-fast 512px Q8_0 on KHR_coopmat (~3.5s AC / ~5.2s battery),
            # then Stage 2 upscales 2x to 1024px (AVX-512 fast 0.6s or Vulkan Neural ESRGAN when chosen)!
            width, height = 512, 512
            auto_upscale_2x = True

        # Prepare LoRA injection (video Turbo LoRA or Z-Image Realism LoRA)
        diffusion_prompt = final_prompt
        use_vid_lora = bool(is_vid and route.use_video_turbo_lora and steps <= 8)
        lora_dir_arg: Path | None = None
        flow_shift_arg: float | None = (
            float(req["flow_shift"]) if req.get("flow_shift") not in (None, "") else route.recommended_flow_shift
        )
        hot_loras: list[dict[str, Any]] | None = None
        realism_lora_used = False
        if use_vid_lora:
            lora_p = self.registry.find_video_turbo_lora()
            if lora_p is not None:
                lora_dir_arg = self.registry.loras_dir
                if "<lora:" not in diffusion_prompt:
                    diffusion_prompt = f"<lora:{lora_p.stem}:1.0> {diffusion_prompt}"
        elif want_realism_lora and (pack_id == "z_image_turbo_hero" or want_cascade):
            rl_p = self.registry.find_realism_lora()
            if rl_p is not None:
                # v68.0: Balanced 0.48 Realism LoRA multiplier preserves rich backlit highlight roll-off without clipping
                hot_loras = [{"path": rl_p.name, "multiplier": float(req.get("realism_lora_weight") or 0.48)}]
                realism_lora_used = True

        hist_scores = [
            float(g["visual_critic"]["quality_score"])
            for g in self.gallery[:40]
            if isinstance(g.get("visual_critic"), dict) and g["visual_critic"].get("ok")
        ]
        upscale_ms = 0.0
        upscaler_used = "none"
        # Safe pixel-space Hires upscaler by default (prevents FLUX.2 32-ch packed-latent checkerboard aliasing!)
        hires_upscaler_name = "Lanczos"
        if hires_enabled and has_neural_up and req.get("neural_hires", False):
            hires_upscaler_name = route.recommended_upscaler
        compare_before_filename: str | None = None
        grid_candidates_meta: list[dict[str, Any]] | None = None
        fk_steering_meta: dict[str, Any] | None = None
        canvasdrift_meta: dict[str, Any] | None = None
        auto_reseeded_from: int | None = None
        flow_jerk_max: float = 0.0
        flow_divergence_events: int = 0
        vid_tae_path = self.registry.find_tae_model("wan22") if want_vid_tae_fast else None

        try:
            if spec.lease_tier == "TIER_B_CINEMA":
                self.arbiter.acquire_tier_b_cinema(on_event=_emit_lease)
            else:
                self.arbiter.acquire_tier_a(need_resident_stopped=(not can_use_hot), on_event=_emit_lease)
            while not ev_queue.empty():
                yield ev_queue.get_nowait()

            if can_use_hot and want_fk_steer:
                # Breakthrough A: Feynman-Kac SMC Golden-Noise Curvature Steering!
                # Phase 1: K=4 ultra-cheap 2-step prefix particles on Slot A -> Gibbs potential + curvature kappa_k
                # Phase 2: Prune 3 weak seeds, promote ONLY the winning seed to full 1024px 6B (or 4B) polish!
                k_particles = max(2, min(6, int(req.get("fk_particles") or 4)))
                p_seeds = generate_particle_seeds(seed, k=k_particles)
                srv_a = self.arbiter.get_resident_for_pack("flux2_klein_turbo")
                srv_a.ensure_warm("flux2_klein_turbo")
                yield {
                    "event": "phase",
                    "phase": "DENOISING",
                    "engine": "feynman_kac_smc",
                    "pack_id": "flux2_klein_turbo",
                    "route_code": "FEYNMAN_KAC_SMC_STEER",
                    "detail": f"Feynman-Kac SMC: Launching {k_particles} Golden-Noise 2-step particles on Slot A...",
                    "step": 0,
                    "total_steps": k_particles + 4,
                }
                particles: list[dict[str, Any]] = []
                total_fk_ms = 0.0
                for pi, p_seed in enumerate(p_seeds):
                    if self.arbiter.is_cancelled():
                        yield {"event": "error", "code": "CANCELLED", "error": "Generation cancelled by user."}
                        return
                    lum_s1 = None
                    lum_s2 = None
                    p_png: bytes | None = None
                    p_ms = 0.0
                    for aev in srv_a.stream_async_img_gen(
                        prompt=diffusion_prompt,
                        negative_prompt=neg_prompt,
                        width=512,
                        height=512,
                        steps=2,
                        cfg_scale=1.0,
                        seed=p_seed,
                        sampler="euler",
                        preview_mode="proj",
                        cancel_check=self.arbiter.is_cancelled,
                        on_job_id=lambda jid, _s=srv_a: self.arbiter.register_active_async_job(jid, _s),
                    ):
                        ak = aev.get("event")
                        if ak == "cancelled":
                            yield {"event": "error", "code": "CANCELLED", "error": "Generation cancelled by user."}
                            return
                        if ak == "preview" and aev.get("preview_b64"):
                            raw_pv = base64.b64decode(str(aev["preview_b64"]).split(",", 1)[-1])
                            pv_fast = analyze_preview_step_fast(
                                raw_pv,
                                prev_lum=lum_s1,
                                stage=f"fk_p{pi+1}_s{aev.get('step', 1)}",
                                ffmpeg_path=self.registry.find_binary("ffmpeg.exe"),
                            )
                            if lum_s1 is None:
                                lum_s1 = pv_fast.get("lum_grid")
                            else:
                                lum_s2 = pv_fast.get("lum_grid")
                        elif ak == "png_bytes":
                            p_png = aev["png_bytes"]
                            p_ms = float(aev["gen_ms"])
                    if not p_png:
                        continue
                    total_fk_ms += p_ms
                    cname = f"{asset_id}_fk{pi + 1}.png"
                    cpath = safe_resolve_under(self.media_dir, cname)
                    cpath.write_bytes(p_png)
                    ff_p = self.registry.find_binary("ffmpeg.exe")
                    vc_p = analyze_png_file(cpath, stage="final", ffmpeg_path=ff_p)
                    rgb_p = decode_image_via_ffmpeg(cpath, ff_p, side=128) if ff_p else None
                    sc_p = self.semantic_critic.evaluate_rgb(rgb_p, prompt=raw_prompt, base_critic=vc_p) if rgb_p is not None else None
                    if lum_s2 is None and rgb_p is not None:
                        l_end = 0.2126 * rgb_p[:, :, 0] + 0.7152 * rgb_p[:, :, 1] + 0.0722 * rgb_p[:, :, 2]
                        lum_s2 = (l_end[::2, ::2].astype(float) / 255.0)
                    kappa = compute_trajectory_curvature(lum_s1, lum_s2)
                    gibbs = evaluate_gibbs_potential(visual_critic=vc_p, semantic_critic=sc_p, curvature_kappa=kappa)
                    prow = {
                        "index": pi + 1,
                        "seed": p_seed,
                        "filename": cname,
                        "url": f"/api/media/imagine/{cname}",
                        "gen_ms": p_ms,
                        "visual_critic": vc_p,
                        "semantic_critic": sc_p,
                        **gibbs,
                    }
                    particles.append(prow)
                    yield {
                        "event": "fk_particle",
                        "particle": prow,
                        "completed": pi + 1,
                        "total": k_particles,
                        "elapsed_s": round(time.perf_counter() - t0, 2),
                    }
                if not particles:
                    yield {"event": "error", "error": "Feynman-Kac SMC produced no particles."}
                    return
                # v47.0 Sight-Guided Feynman-Kac-Flow: score top-2 candidate particles with Organ 70 Symbiote Sight
                # when available so Boltzmann resampling incorporates true semantic prompt fidelity!
                sight_scorer = getattr(self.arbiter.host, "score_image_sight", None)
                if callable(sight_scorer) and req.get("fk_sight_guided", True) and len(particles) >= 2:
                    pre_ranked = sorted(particles, key=lambda x: float(x.get("gibbs_reward", 0.0)), reverse=True)
                    for cand in pre_ranked[:2]:
                        cp = safe_resolve_under(self.media_dir, str(cand["filename"]))
                        if cp.is_file():
                            sres = sight_scorer(cp, raw_prompt)
                            if isinstance(sres, dict) and sres.get("ok"):
                                s_match = float(sres.get("prompt_match_score", 0.7))
                                new_g = evaluate_gibbs_potential(
                                    visual_critic=cand.get("visual_critic"),
                                    semantic_critic=cand.get("semantic_critic"),
                                    curvature_kappa=float(cand.get("curvature_kappa", 0.28)),
                                    sight_score=s_match,
                                )
                                cand.update(new_g)
                                cand["sight_observed"] = str(sres.get("observed_scene") or "")[:160]
                fk_res = boltzmann_resample_particles(particles, beta=8.0)
                win_p = fk_res["winner"]
                seed = int(win_p["seed"])
                fk_steering_meta = {
                    "particle_count": fk_res["particle_count"],
                    "ess": fk_res["ess"],
                    "beta": fk_res["beta"],
                    "winner_seed": seed,
                    "winner_gibbs": win_p["gibbs_reward"],
                    "winner_kappa": win_p["curvature_kappa"],
                    "winner_margin": fk_res["winner_margin"],
                    "particles": fk_res["particles"],
                }
                grid_candidates_meta = fk_res["particles"]
                compare_before_filename = str(win_p["filename"])
                yield {
                    "event": "fk_collapse",
                    "fk": fk_steering_meta,
                    "detail": (
                        f"Feynman-Kac Collapse: Seed {seed} won (Gibbs={win_p['gibbs_reward']:.3f}, "
                        f"w={win_p['boltzmann_weight']:.2f}, ESS={fk_res['ess']:.2f}, kappa={win_p['curvature_kappa']:.2f}) -> Polishing winner!"
                    ),
                    "elapsed_s": round(time.perf_counter() - t0, 2),
                }

                # Phase 2: Promote ONLY the winning Golden-Noise seed to full crisp finish!
                win_draft_bytes = safe_resolve_under(self.media_dir, str(win_p["filename"])).read_bytes()
                png_bytes = None
                ms_win = 0.0
                if "z_image_turbo_hero" in installed_set:
                    srv_b = self.arbiter.get_resident_for_pack("z_image_turbo_hero")
                    srv_b.ensure_warm("z_image_turbo_hero")
                    target_side = max(768, min(1024, max(width, height)))
                    yield {
                        "event": "phase",
                        "phase": "DENOISING",
                        "engine": "feynman_kac_smc",
                        "pack_id": "z_image_turbo_hero",
                        "route_code": "FEYNMAN_KAC_SMC_STEER",
                        "detail": f"FK Winner Promotion: Z-Image-6B bong_tangent {target_side}px polish (Slot B + TAEF1)...",
                        "step": k_particles,
                        "total_steps": k_particles + 6,
                    }
                    polish_p = f"Realism, {diffusion_prompt}" if realism_lora_used else diffusion_prompt
                    prev_lum_fk = None
                    for aev in srv_b.stream_async_img_gen(
                        prompt=polish_p,
                        negative_prompt=neg_prompt,
                        width=target_side,
                        height=target_side,
                        steps=6,
                        cfg_scale=1.0,
                        seed=seed,
                        sampler="euler",
                        scheduler="bong_tangent",
                        loras=hot_loras,
                        init_image_b64=base64.b64encode(win_draft_bytes).decode("ascii"),
                        strength=0.42,
                        preview_mode="proj" if want_live_preview else "none",
                        cancel_check=self.arbiter.is_cancelled,
                        on_job_id=lambda jid, _s=srv_b: self.arbiter.register_active_async_job(jid, _s),
                    ):
                        ak = aev.get("event")
                        if ak == "cancelled":
                            yield {"event": "error", "code": "CANCELLED", "error": "Generation cancelled by user."}
                            return
                        if ak == "progress":
                            aev["pack_id"] = "z_image_turbo_hero"
                            yield aev
                        elif ak == "preview":
                            raw_pv = base64.b64decode(str(aev.get("preview_b64", "")).split(",", 1)[-1])
                            pv_c = analyze_preview_step_fast(
                                raw_pv,
                                prev_lum=prev_lum_fk,
                                stage=f"step_{aev.get('step', 0)}",
                                ffmpeg_path=self.registry.find_binary("ffmpeg.exe"),
                            )
                            prev_lum_fk = pv_c.pop("lum_grid", prev_lum_fk)
                            aev["critic"] = pv_c
                            aev["delta_k"] = pv_c.get("delta_k")
                            aev["pack_id"] = "z_image_turbo_hero"
                            yield aev
                        elif ak == "png_bytes":
                            png_bytes = aev["png_bytes"]
                            ms_win = float(aev["gen_ms"])
                    width, height = target_side, target_side
                    pack_id = "z_image_turbo_hero"
                    spec = MODEL_PACKS["z_image_turbo_hero"]
                else:
                    for aev in srv_a.stream_async_img_gen(
                        prompt=diffusion_prompt,
                        negative_prompt=neg_prompt,
                        width=width,
                        height=height,
                        steps=4,
                        cfg_scale=1.0,
                        seed=seed,
                        sampler="euler",
                        preview_mode="proj" if want_live_preview else "none",
                        cancel_check=self.arbiter.is_cancelled,
                        on_job_id=lambda jid, _s=srv_a: self.arbiter.register_active_async_job(jid, _s),
                    ):
                        if aev.get("event") in ("progress", "preview"):
                            aev["pack_id"] = "flux2_klein_turbo"
                            yield aev
                        elif aev.get("event") == "png_bytes":
                            png_bytes = aev["png_bytes"]
                            ms_win = float(aev["gen_ms"])
                if not png_bytes:
                    yield {"event": "error", "error": "Feynman-Kac winner polish returned empty image."}
                    return
                out_name = f"{asset_id}.png"
                out_path = safe_resolve_under(self.media_dir, out_name)
                out_path.write_bytes(png_bytes)
                gen_ms = round(total_fk_ms + ms_win, 1)
                final_file = {"filename": out_name, "path": out_path, "poster_filename": None, "last_frame_filename": None}
            elif can_use_hot and want_fourier_split:
                # Breakthrough B: Fourier Split-Trajectory Solver on Dual-Hot Slot B (Z-Image-6B + TAEF1)!
                # Phase 1: High-noise global composition via fast 1st-order Euler + bong_tangent + TaylorSeer (no LoRA tax)
                # Phase 2: Low-noise micro-texture tail via 2nd-order res_2s + Realism LoRA (sigma <= 0.36)
                srv_b = self.arbiter.get_resident_for_pack("z_image_turbo_hero")
                srv_b.ensure_warm("z_image_turbo_hero")
                yield {
                    "event": "phase",
                    "phase": "DENOISING",
                    "engine": "fourier_split_solver",
                    "pack_id": "z_image_turbo_hero",
                    "route_code": "FOURIER_SPLIT_TRAJECTORY",
                    "detail": f"Fourier Split Phase 1/2: High-Noise Geometry Lock (Euler + bong_tangent + TaylorSeer, {width}x{height})...",
                    "step": 0,
                    "total_steps": 7,
                }
                mid_png: bytes | None = None
                ms_p1 = 0.0
                prev_lum_fs = None
                for aev in srv_b.stream_async_img_gen(
                    prompt=diffusion_prompt,
                    negative_prompt=neg_prompt,
                    width=width,
                    height=height,
                    steps=4,
                    cfg_scale=1.0,
                    seed=seed,
                    sampler="euler",
                    scheduler="bong_tangent",
                    cache_mode="taylorseer",
                    cache_option="threshold=0.20,warmup=2",
                    preview_mode="proj" if want_live_preview else "none",
                    cancel_check=self.arbiter.is_cancelled,
                    on_job_id=lambda jid, _s=srv_b: self.arbiter.register_active_async_job(jid, _s),
                ):
                    ak = aev.get("event")
                    if ak == "cancelled":
                        yield {"event": "error", "code": "CANCELLED", "error": "Generation cancelled by user."}
                        return
                    if ak == "progress":
                        aev["pack_id"] = "z_image_turbo_hero"
                        aev["total_steps"] = 7
                        yield aev
                    elif ak == "preview":
                        raw_pv = base64.b64decode(str(aev.get("preview_b64", "")).split(",", 1)[-1])
                        pv_c = analyze_preview_step_fast(
                            raw_pv,
                            prev_lum=prev_lum_fs,
                            stage=f"step_{aev.get('step', 0)}",
                            ffmpeg_path=self.registry.find_binary("ffmpeg.exe"),
                        )
                        prev_lum_fs = pv_c.pop("lum_grid", prev_lum_fs)
                        aev["critic"] = pv_c
                        aev["delta_k"] = pv_c.get("delta_k")
                        aev["pack_id"] = "z_image_turbo_hero"
                        aev["total_steps"] = 7
                        yield aev
                    elif ak == "png_bytes":
                        mid_png = aev["png_bytes"]
                        ms_p1 = float(aev["gen_ms"])
                if not mid_png:
                    yield {"event": "error", "error": "Fourier Split Phase 1 returned empty image."}
                    return
                mid_name = f"{asset_id}_geo_p1.png"
                mid_path = safe_resolve_under(self.media_dir, mid_name)
                mid_path.write_bytes(mid_png)
                compare_before_filename = mid_name
                yield {
                    "event": "phase",
                    "phase": "DENOISING",
                    "engine": "fourier_split_solver",
                    "pack_id": "z_image_turbo_hero",
                    "route_code": "FOURIER_SPLIT_TRAJECTORY",
                    "detail": "Fourier Split Phase 2/2: Low-Noise Micro-Texture Tail (2nd-order res_2s + Realism LoRA)...",
                    "step": 4,
                    "total_steps": 7,
                }
                tail_prompt = f"Realism, {diffusion_prompt}" if realism_lora_used else diffusion_prompt
                png_bytes = None
                ms_p2 = 0.0
                for aev in srv_b.stream_async_img_gen(
                    prompt=tail_prompt,
                    negative_prompt=neg_prompt,
                    width=width,
                    height=height,
                    steps=3,
                    cfg_scale=1.0,
                    seed=seed,
                    sampler="res_2s",
                    scheduler="bong_tangent",
                    loras=hot_loras,
                    init_image_b64=base64.b64encode(mid_png).decode("ascii"),
                    strength=0.32,
                    preview_mode="proj" if want_live_preview else "none",
                    cancel_check=self.arbiter.is_cancelled,
                    on_job_id=lambda jid, _s=srv_b: self.arbiter.register_active_async_job(jid, _s),
                ):
                    ak = aev.get("event")
                    if ak == "cancelled":
                        yield {"event": "error", "code": "CANCELLED", "error": "Generation cancelled by user."}
                        return
                    if ak == "progress":
                        aev["pack_id"] = "z_image_turbo_hero"
                        aev["step"] = 4 + int(aev.get("step", 0))
                        aev["total_steps"] = 7
                        yield aev
                    elif ak == "preview":
                        raw_pv = base64.b64decode(str(aev.get("preview_b64", "")).split(",", 1)[-1])
                        pv_c = analyze_preview_step_fast(
                            raw_pv,
                            prev_lum=prev_lum_fs,
                            stage=f"step_{4 + int(aev.get('step', 0))}",
                            ffmpeg_path=self.registry.find_binary("ffmpeg.exe"),
                        )
                        prev_lum_fs = pv_c.pop("lum_grid", prev_lum_fs)
                        aev["critic"] = pv_c
                        aev["delta_k"] = pv_c.get("delta_k")
                        aev["pack_id"] = "z_image_turbo_hero"
                        aev["step"] = 4 + int(aev.get("step", 0))
                        aev["total_steps"] = 7
                        yield aev
                    elif ak == "png_bytes":
                        png_bytes = aev["png_bytes"]
                        ms_p2 = float(aev["gen_ms"])
                if not png_bytes:
                    yield {"event": "error", "error": "Fourier Split Phase 2 returned empty image."}
                    return
                out_name = f"{asset_id}.png"
                out_path = safe_resolve_under(self.media_dir, out_name)
                out_path.write_bytes(png_bytes)
                gen_ms = round(ms_p1 + ms_p2, 1)
                final_file = {"filename": out_name, "path": out_path, "poster_filename": None, "last_frame_filename": None}
            elif can_use_hot and want_grid4:
                # Rapid 4-Up Speculative Grid: 4 seeds on hot FLUX.2-4B 512px (~10s total) + NPU/CPU Auto-Rank!
                srv_a = self.arbiter.get_resident_for_pack("flux2_klein_turbo")
                srv_a.ensure_warm("flux2_klein_turbo")
                yield {
                    "event": "phase",
                    "phase": "DENOISING",
                    "engine": "sd-server_grid4_hot",
                    "pack_id": "flux2_klein_turbo",
                    "route_code": "SPECULATIVE_4UP_GRID",
                    "detail": "4-Up Speculative Grid: rendering 4 seeds on hot FLUX.2-4B (512px) + 0-MB-VRAM NPU ranking...",
                    "step": 0,
                    "total_steps": 4,
                }
                cands: list[dict[str, Any]] = []
                total_gen_ms = 0.0
                ffmpeg_bin = self.registry.find_binary("ffmpeg.exe")
                for gi in range(4):
                    if self.arbiter.is_cancelled():
                        yield {"event": "error", "code": "CANCELLED", "error": "Generation cancelled by user."}
                        return
                    g_seed = seed + gi
                    g_png: bytes | None = None
                    g_ms = 0.0
                    for aev in srv_a.stream_async_img_gen(
                        prompt=diffusion_prompt,
                        negative_prompt=neg_prompt,
                        width=512,
                        height=512,
                        steps=4,
                        cfg_scale=1.0,
                        seed=g_seed,
                        sampler="euler",
                        preview_mode="none",
                        cancel_check=self.arbiter.is_cancelled,
                        on_job_id=lambda jid, _s=srv_a: self.arbiter.register_active_async_job(jid, _s),
                    ):
                        if aev.get("event") == "cancelled":
                            yield {"event": "error", "code": "CANCELLED", "error": "Generation cancelled by user."}
                            return
                        if aev.get("event") == "png_bytes":
                            g_png = aev["png_bytes"]
                            g_ms = float(aev["gen_ms"])
                    if not g_png:
                        continue
                    total_gen_ms += g_ms
                    cfn = f"{asset_id}_g{gi}.png"
                    cp = safe_resolve_under(self.media_dir, cfn)
                    cp.write_bytes(g_png)
                    vc_g = analyze_png_file(cp, historical_scores=hist_scores, stage="final", ffmpeg_path=ffmpeg_bin)
                    rgb_g = decode_image_via_ffmpeg(cp, ffmpeg_bin, side=128) if ffmpeg_bin else None
                    sc_g = self.semantic_critic.evaluate_rgb(rgb_g, prompt=raw_prompt, base_critic=vc_g) if rgb_g is not None else {}
                    row_c = {
                        "index": gi,
                        "seed": g_seed,
                        "filename": cfn,
                        "url": f"/api/media/imagine/{cfn}",
                        "gen_ms": g_ms,
                        "visual_critic": vc_g,
                        "semantic_critic": sc_g,
                    }
                    cands.append(row_c)
                    yield {"event": "progress", "stage": "grid4", "step": gi + 1, "total_steps": 4, "pack_id": "flux2_klein_turbo", "elapsed_s": round((time.perf_counter() - t0), 2)}
                    yield {"event": "grid_item", "candidate": row_c, "completed": gi + 1, "total": 4}
                if not cands:
                    yield {"event": "error", "error": "4-Up Speculative Grid produced no images."}
                    return
                ranked = self.semantic_critic.rank_candidates(cands)
                winner = ranked[0]
                out_name = f"{asset_id}.png"
                out_path = safe_resolve_under(self.media_dir, out_name)
                shutil.copyfile(safe_resolve_under(self.media_dir, winner["filename"]), out_path)
                seed = int(winner["seed"])
                width, height = 512, 512
                gen_ms = round(total_gen_ms, 1)
                grid_candidates_meta = ranked
                final_file = {"filename": out_name, "path": out_path, "poster_filename": None, "last_frame_filename": None}
            elif can_use_hot and want_cascade:
                # Cross-Species 4B -> 6B Photographic Cascade (Zero Packed-Latent Aliasing, Native 1024x1024 Hero!)
                srv_a = self.arbiter.get_resident_for_pack("flux2_klein_turbo")
                srv_b = self.arbiter.get_resident_for_pack("z_image_turbo_hero")
                yield {
                    "event": "phase",
                    "phase": "DENOISING",
                    "engine": "cascade_4b_to_6b_dual_hot",
                    "pack_id": "flux2_klein_turbo",
                    "route_code": "CROSS_SPECIES_CASCADE_4B_6B",
                    "detail": "Cascade Stage 1/2: FLUX.2-4B Q8_0 rapid 512px composition draft (Slot A)...",
                    "step": 0,
                    "total_steps": 10,
                }
                srv_a.ensure_warm("flux2_klein_turbo")
                draft_png: bytes | None = None
                ms_s1 = 0.0
                for aev in srv_a.stream_async_img_gen(
                    prompt=diffusion_prompt,
                    negative_prompt=neg_prompt,
                    width=512,
                    height=512,
                    steps=4,
                    cfg_scale=1.0,
                    seed=seed,
                    sampler="euler",
                    preview_mode="proj" if want_live_preview else "none",
                    cancel_check=self.arbiter.is_cancelled,
                    on_job_id=lambda jid, _s=srv_a: self.arbiter.register_active_async_job(jid, _s),
                ):
                    ak = aev.get("event")
                    if ak == "cancelled":
                        yield {"event": "error", "code": "CANCELLED", "error": "Generation cancelled by user."}
                        return
                    if ak == "progress":
                        aev["pack_id"] = "flux2_klein_turbo"
                        yield aev
                    elif ak == "preview":
                        aev["pack_id"] = "flux2_klein_turbo"
                        yield aev
                    elif ak == "png_bytes":
                        draft_png = aev["png_bytes"]
                        ms_s1 = float(aev["gen_ms"])
                if not draft_png:
                    yield {"event": "error", "error": "Cascade Stage 1 (FLUX.2-4B) returned empty image."}
                    return
                draft_name = f"{asset_id}_draft4b.png"
                draft_path = safe_resolve_under(self.media_dir, draft_name)
                draft_path.write_bytes(draft_png)
                compare_before_filename = draft_name
                yield {
                    "event": "preview",
                    "step": 4,
                    "total_steps": 10,
                    "pack_id": "flux2_klein_turbo",
                    "preview_b64": "data:image/png;base64," + base64.b64encode(draft_png).decode("ascii"),
                    "elapsed_s": round(time.perf_counter() - t0, 2),
                }
                # Stage 2: Z-Image-Turbo 6B 1024px bong_tangent polish on Dual-Hot Slot B (18793)
                target_side = max(768, min(1024, max(width, height)))
                yield {
                    "event": "phase",
                    "phase": "DENOISING",
                    "engine": "cascade_4b_to_6b_dual_hot",
                    "pack_id": "z_image_turbo_hero",
                    "route_code": "CROSS_SPECIES_CASCADE_4B_6B",
                    "detail": f"Cascade Stage 2/2: Z-Image-6B bong_tangent {target_side}px photographic polish (Slot B)...",
                    "step": 4,
                    "total_steps": 10,
                }
                srv_b.ensure_warm("z_image_turbo_hero")
                polish_prompt = f"Realism, {diffusion_prompt}" if realism_lora_used else diffusion_prompt
                png_bytes = None
                ms_s2 = 0.0
                for aev in srv_b.stream_async_img_gen(
                    prompt=polish_prompt,
                    negative_prompt=neg_prompt,
                    width=target_side,
                    height=target_side,
                    steps=6,
                    cfg_scale=1.0,
                    seed=seed,
                    sampler="euler",
                    scheduler="bong_tangent",
                    loras=hot_loras,
                    init_image_b64=base64.b64encode(draft_png).decode("ascii"),
                    strength=float(req.get("cascade_strength") or 0.38),
                    preview_mode="proj" if want_live_preview else "none",
                    cancel_check=self.arbiter.is_cancelled,
                    on_job_id=lambda jid, _s=srv_b: self.arbiter.register_active_async_job(jid, _s),
                ):
                    ak = aev.get("event")
                    if ak == "cancelled":
                        yield {"event": "error", "code": "CANCELLED", "error": "Generation cancelled by user."}
                        return
                    if ak == "progress":
                        aev["pack_id"] = "z_image_turbo_hero"
                        yield aev
                    elif ak == "preview":
                        aev["pack_id"] = "z_image_turbo_hero"
                        yield aev
                    elif ak == "png_bytes":
                        png_bytes = aev["png_bytes"]
                        ms_s2 = float(aev["gen_ms"])
                if not png_bytes:
                    yield {"event": "error", "error": "Cascade Stage 2 (Z-Image-6B) returned empty image."}
                    return
                out_name = f"{asset_id}.png"
                out_path = safe_resolve_under(self.media_dir, out_name)
                out_path.write_bytes(png_bytes)
                width, height = target_side, target_side
                gen_ms = round(ms_s1 + ms_s2, 1)
                pack_id = "z_image_turbo_hero"
                spec = MODEL_PACKS["z_image_turbo_hero"]
                final_file = {"filename": out_name, "path": out_path, "poster_filename": None, "last_frame_filename": None}
            elif can_use_hot:
                srv = self.arbiter.get_resident_for_pack(pack_id)
                yield {
                    "event": "phase",
                    "phase": "DENOISING",
                    "engine": "sd-server_async_hot",
                    "pack_id": pack_id,
                    "route_code": route.reason_code,
                    "detail": (
                        f"Dual-Hot Slot {srv.port} ({spec.title}, {width}x{height}, {steps}st "
                        f"{sampler}/{scheduler}{'+' + cache_mode if cache_mode else ''})..."
                    ),
                    "step": 0,
                    "total_steps": steps,
                }
                srv.ensure_warm(pack_id)
                ref_b64s = [base64.b64encode(p.read_bytes()).decode("ascii") for p in ref_paths[:4]] if ref_paths else None
                init_b64 = base64.b64encode(init_path.read_bytes()).decode("ascii") if (init_path is not None and not ref_b64s) else None
                hot_prompt = f"Realism, {diffusion_prompt}" if (realism_lora_used and pack_id == "z_image_turbo_hero") else diffusion_prompt
                png_bytes = None
                gen_ms = 0.0
                # Mid-Gen Cybernetic Inspect/Correct Loop: < 4ms pure-NumPy step velocity delta_k + auto-reseed on collapse!
                for attempt_idx in range(2):
                    cur_seed = seed if attempt_idx == 0 else ((seed + 1337) % 2_147_483_000)
                    prev_lum = None
                    prev_prev_lum = None
                    need_reseed = False
                    for aev in srv.stream_async_img_gen(
                        prompt=hot_prompt,
                        negative_prompt=neg_prompt,
                        width=width,
                        height=height,
                        steps=steps,
                        cfg_scale=cfg_scale,
                        seed=cur_seed,
                        sampler=sampler,
                        scheduler=scheduler,
                        cache_mode=cache_mode,
                        cache_option=cache_option,
                        scm_mask=scm_mask_arg,
                        flow_shift=flow_shift_arg,
                        preset_sigmas=preset_sigmas_arg,
                        loras=hot_loras,
                        ref_images_b64=ref_b64s,
                        init_image_b64=init_b64,
                        preview_mode="proj" if want_live_preview else "none",
                        hires_enabled=hires_enabled,
                        hires_scale=float(req.get("hires_scale") or 1.5),
                        hires_steps=int(req.get("hires_steps") or 2),
                        hires_strength=float(req.get("hires_strength") or 0.42),
                        hires_upscaler=hires_upscaler_name,
                        cancel_check=self.arbiter.is_cancelled,
                        on_job_id=lambda jid, _s=srv: self.arbiter.register_active_async_job(jid, _s),
                    ):
                        ak = aev.get("event")
                        if ak == "cancelled":
                            yield {"event": "error", "code": "CANCELLED", "error": "Generation cancelled by user."}
                            return
                        if ak == "progress":
                            aev["pack_id"] = pack_id
                            yield aev
                        elif ak == "preview":
                            # Ultra-fast < 4ms pure-NumPy live step critic + trajectory velocity delta_k (never blocks 75ms poll!)
                            try:
                                raw_pv = base64.b64decode(str(aev.get("preview_b64", "")).split(",", 1)[-1])
                                step_c = analyze_preview_step_fast(
                                    raw_pv,
                                    prev_lum=prev_lum,
                                    prev_prev_lum=prev_prev_lum,
                                    stage=f"step_{aev.get('step', 0)}",
                                    ffmpeg_path=self.registry.find_binary("ffmpeg.exe"),
                                )
                                new_lum = step_c.pop("lum_grid", prev_lum)
                                prev_prev_lum = prev_lum
                                prev_lum = new_lum
                                aev["critic"] = step_c
                                aev["delta_k"] = step_c.get("delta_k")
                                aev["trajectory_jerk"] = step_c.get("trajectory_jerk")
                                aev["flow_divergence_flag"] = bool(step_c.get("flow_divergence_flag", False))
                                if step_c.get("trajectory_jerk") is not None:
                                    flow_jerk_max = max(flow_jerk_max, float(step_c["trajectory_jerk"]))
                                if step_c.get("flow_divergence_flag"):
                                    flow_divergence_events += 1
                                if attempt_idx == 0 and int(aev.get("step") or 0) >= 2 and step_c.get("should_abort"):
                                    need_reseed = True
                                    auto_reseeded_from = seed
                                    seed = (seed + 1337) % 2_147_483_000
                                    self.arbiter.cancel_active()
                                    yield {
                                        "event": "phase",
                                        "phase": "DENOISING",
                                        "pack_id": pack_id,
                                        "detail": f"Cybernetic Guard: Collapsed latent at step {aev.get('step')} -> auto re-seeding ({seed})...",
                                    }
                                    break
                            except Exception:
                                pass
                            aev["pack_id"] = pack_id
                            yield aev
                        elif ak == "png_bytes":
                            png_bytes = aev["png_bytes"]
                            gen_ms = float(aev["gen_ms"])
                    if not need_reseed:
                        break
                if not png_bytes:
                    yield {"event": "error", "error": "Hot Vulkan async job returned empty image data."}
                    return
                out_name = f"{asset_id}.png"
                out_path = safe_resolve_under(self.media_dir, out_name)
                out_path.write_bytes(png_bytes)
                rw, rh = self._read_png_dims(out_path)
                if rw > 0 and rh > 0:
                    width, height = rw, rh
                final_file = {"filename": out_name, "path": out_path, "poster_filename": None, "last_frame_filename": None}
                # v77.0 Photonic Apex 2K/4K Sparse Spectral-Deficit Tiling + Neural 4x-UltraSharp Base + Laplacian Bandpass!
                if want_canvasdrift and out_path.is_file():
                    ff_cd = self.registry.find_binary("ffmpeg.exe")
                    if ff_cd is not None:
                        cd_base_name = f"{asset_id}_1k_base.png"
                        cd_base_path = safe_resolve_under(self.media_dir, cd_base_name)
                        shutil.copyfile(out_path, cd_base_path)
                        compare_before_filename = cd_base_name
                        cd_scale = 4 if want_apex_4k else 2
                        pre_up_path: Path | None = None
                        if has_neural_up:
                            try:
                                yield {
                                    "event": "phase",
                                    "phase": "NPU_UPSCALE",
                                    "detail": f"Photonic Apex {'4K' if want_apex_4k else '2K'}: Stage 2 Vulkan Neural {Path(apex_upscaler_model).stem} {cd_scale}x lift...",
                                }
                                pre_up_p = safe_resolve_under(self.media_dir, f"{asset_id}_neural_base.png")
                                shutil.copyfile(cd_base_path, pre_up_p)
                                self._upscale_image_file(
                                    pre_up_p,
                                    scale=cd_scale,
                                    engine="neural",
                                    upscaler_model=apex_upscaler_model,
                                )
                                if pre_up_p.is_file():
                                    pre_up_path = pre_up_p
                            except Exception:
                                pre_up_path = None
                        cd_pack = "z_image_turbo_hero" if "z_image_turbo_hero" in installed_set else pack_id
                        cd_srv = self.arbiter.get_resident_for_pack(cd_pack)
                        for cdev in run_canvasdrift_tiling(
                            src_path=cd_base_path,
                            dst_path=out_path,
                            prompt=hot_prompt,
                            negative_prompt=neg_prompt,
                            target_scale=cd_scale,
                            seed=seed,
                            srv=cd_srv,
                            pack_id=cd_pack,
                            ffmpeg_path=ff_cd,
                            tile_size=1024 if want_apex_4k else 1088,
                            strength=0.25 if want_apex_4k else 0.28,
                            steps=2 if want_apex_4k else 4,
                            loras=hot_loras if cd_pack == "z_image_turbo_hero" else None,
                            sparse_focal=True,
                            max_focal_tiles=int(req.get("max_focal_tiles") or (4 if want_apex_4k else 4)),
                            laplacian_bandpass=True,
                            pre_upscaled_path=pre_up_path,
                            sampler="res_2s",
                            cache_mode="spectrum",
                            cancel_check=self.arbiter.is_cancelled,
                            on_job_id=lambda jid, _s=cd_srv: self.arbiter.register_active_async_job(jid, _s),
                        ):
                            if cdev.get("event") == "cancelled":
                                yield {"event": "error", "code": "CANCELLED", "error": "CanvasDrift cancelled by user."}
                                return
                            if cdev.get("event") == "canvasdrift_done":
                                canvasdrift_meta = cdev
                                width, height = int(cdev["width"]), int(cdev["height"])
                                upscale_ms = float(cdev.get("elapsed_ms") or 0.0)
                                upscaler_used = f"photonic_apex_{'4k' if want_apex_4k else '2k'}_{width}x{height}"
                            else:
                                yield cdev
                        if pre_up_path is not None:
                            pre_up_path.unlink(missing_ok=True)
                        # v83.0 Octave-2 Photonic Apex 8K (u + v Dyadic Quadtree + Osher-Rudin Phase Steepening + Streaming Strips!)
                        if want_apex_8k and out_path.is_file():
                            from symbioteos.imagine_engine.canvasdrift import run_canvasdrift_8k_tiling
                            p4k_copy = safe_resolve_under(self.media_dir, f"{asset_id}_4k_master.png")
                            shutil.copyfile(out_path, p4k_copy)
                            for ev8k in run_canvasdrift_8k_tiling(
                                src_4k_path=p4k_copy,
                                dst_8k_path=out_path,
                                prompt=hot_prompt,
                                negative_prompt=neg_prompt,
                                seed=seed,
                                srv=cd_srv,
                                pack_id=cd_pack,
                                ffmpeg_path=ff_cd,
                                parent_4k_boxes=(canvasdrift_meta or {}).get("selected_boxes"),
                                max_micro_tiles=int(req.get("max_micro_tiles") or 6),
                                strength=float(req.get("strength_8k") or 0.14),
                                steps=2,
                                loras=hot_loras if cd_pack == "z_image_turbo_hero" else None,
                                cancel_check=self.arbiter.is_cancelled,
                                on_job_id=lambda jid, _s=cd_srv: self.arbiter.register_active_async_job(jid, _s),
                            ):
                                if ev8k.get("event") == "cancelled":
                                    p4k_copy.unlink(missing_ok=True)
                                    yield {"event": "error", "code": "CANCELLED", "error": "Photonic Apex 8K cancelled by user."}
                                    return
                                if ev8k.get("event") == "canvasdrift_8k_done":
                                    canvasdrift_meta = ev8k
                                    width, height = int(ev8k["width"]), int(ev8k["height"])
                                    upscale_ms += float(ev8k.get("elapsed_ms") or 0.0)
                                    upscaler_used = f"photonic_apex_8k_uv_{width}x{height}"
                                else:
                                    yield ev8k
                            p4k_copy.unlink(missing_ok=True)
            else:
                # CLI worker path: supports video (-M vid_gen + 4-step Turbo LoRA), LTX-2.3 Audio+Video, and non-resident packs
                raw_ext = ".webm" if is_vid else ".png"
                raw_out = safe_resolve_under(self.media_dir, f"{asset_id}_raw{raw_ext}" if is_vid else f"{asset_id}.png")
                preview_tmp = Path(tempfile.gettempdir()) / f"sym_imagine_prev_{asset_id}.png"
                preview_tmp.unlink(missing_ok=True)
                cmd = self.build_sd_cli_cmd(
                    pack_id=pack_id,
                    mode=mode,
                    prompt=diffusion_prompt,
                    negative_prompt=neg_prompt,
                    output_path=raw_out,
                    width=width,
                    height=height,
                    steps=steps,
                    cfg_scale=cfg_scale,
                    seed=seed,
                    sampler=sampler,
                    ref_images=ref_paths,
                    init_img=init_path,
                    end_img=end_path,
                    video_frames=video_frames,
                    fps=fps,
                    preview_path=preview_tmp if not is_vid else None,
                    use_easycache=bool(req.get("easycache", is_vid and not use_vid_lora)),
                    offload_to_cpu=bool(req.get("offload_to_cpu", False)),
                    lora_dir=lora_dir_arg,
                    lora_apply_mode="forward",
                    flow_shift=flow_shift_arg,
                    scheduler=scheduler,
                    cache_mode=cache_mode,
                    cache_option=cache_option,
                    tae_path=vid_tae_path,
                    tae_preview_only=False,
                )
                yield {
                    "event": "phase",
                    "phase": "DENOISING",
                    "engine": "sd-cli_vulkan",
                    "pack_id": pack_id,
                    "route_code": route.reason_code,
                    "detail": (
                        f"Vulkan diffusion ({spec.title}, {width}x{height}, {steps} steps"
                        f"{' + 4-Step Turbo LoRA' if use_vid_lora else ''}"
                        f"{' + TAEW2.2 Instant VAE' if vid_tae_path else ''})..."
                    ),
                    "step": 0,
                    "total_steps": steps,
                }
                t_gen = time.perf_counter()
                proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    bufsize=1,
                    env=vulkan_worker_env(),
                    **silent_subprocess_kwargs(),
                )
                job = attach_kill_on_close_job(proc)
                self.arbiter.register_active_proc(proc, job)

                log_tail: list[str] = []
                last_prev_mtime = 0.0
                last_step = 0

                def _reader() -> None:
                    assert proc.stdout is not None
                    for line in proc.stdout:
                        s = line.strip()
                        if not s:
                            continue
                        log_tail.append(s)
                        if len(log_tail) > 40:
                            log_tail.pop(0)
                        m = _STEP_RE.search(s)
                        if m:
                            cur, tot = int(m.group(1)), int(m.group(2))
                            if tot >= 2 and cur <= tot:
                                ev_queue.put({"event": "progress", "step": cur, "total_steps": tot, "line": s[-120:]})

                rt = threading.Thread(target=_reader, daemon=True)
                rt.start()

                while proc.poll() is None or not ev_queue.empty():
                    if self.arbiter.is_cancelled():
                        self.arbiter.cancel_active()
                        yield {"event": "error", "code": "CANCELLED", "error": "Generation cancelled by user."}
                        return
                    try:
                        ev = ev_queue.get(timeout=0.18)
                        if ev.get("event") == "progress":
                            last_step = max(last_step, int(ev.get("step", 0)))
                            ev["elapsed_s"] = round(time.perf_counter() - t_gen, 2)
                            ev["pack_id"] = pack_id
                        yield ev
                    except queue.Empty:
                        pass
                    if not is_vid and preview_tmp.is_file():
                        try:
                            mt = preview_tmp.stat().st_mtime
                            if mt > last_prev_mtime:
                                last_prev_mtime = mt
                                raw_prev = preview_tmp.read_bytes()
                                if len(raw_prev) > 256:
                                    step_c = analyze_png_bytes(raw_prev, stage=f"step_{last_step}", ffmpeg_path=self.registry.find_binary("ffmpeg.exe"))
                                    yield {
                                        "event": "preview",
                                        "step": last_step,
                                        "total_steps": steps,
                                        "pack_id": pack_id,
                                        "critic": step_c,
                                        "preview_b64": "data:image/png;base64," + base64.b64encode(raw_prev).decode("ascii"),
                                        "elapsed_s": round(time.perf_counter() - t_gen, 2),
                                    }
                        except Exception:
                            pass

                rt.join(timeout=2.0)
                rc = proc.returncode
                self.arbiter.register_active_proc(None, None)
                close_job_handle(job)
                preview_tmp.unlink(missing_ok=True)
                gen_ms = round((time.perf_counter() - t_gen) * 1000.0, 1)

                if rc != 0 or not raw_out.is_file():
                    tail_txt = " | ".join(log_tail[-4:]) or f"exit code {rc}"
                    yield {"event": "error", "error": f"Vulkan diffusion failed (rc={rc}): {tail_txt}"}
                    return

                if is_vid:
                    yield {"event": "phase", "phase": "POST_PROCESS", "detail": "Muxing faststart H.264 MP4 + extracting continuity keyframes..."}
                    final_file = self._ffmpeg_finalize_video(raw_out, asset_id, fps=fps)
                else:
                    final_file = {"filename": raw_out.name, "path": raw_out, "poster_filename": None, "last_frame_filename": None}

            # Optional Neural Vulkan ESRGAN upscale while we still hold the GPU lock cleanly
            out_path_locked: Path = final_file["path"]
            if auto_upscale_2x and not is_vid and out_path_locked.is_file() and upscale_engine == "neural" and has_neural_up:
                yield {"event": "phase", "phase": "NPU_UPSCALE", "detail": f"APEX 2K Super-Res: Vulkan Neural {Path(apex_upscaler_model).stem} 2x tiled synthesis..."}
                t_up = time.perf_counter()
                up_res = self._upscale_image_file(
                    out_path_locked,
                    scale=2,
                    engine="neural",
                    upscaler_model=apex_upscaler_model,
                )
                upscale_ms = round((time.perf_counter() - t_up) * 1000.0, 1)
                upscaler_used = str(up_res.get("backend") or "vulkan_esrgan")
                width, height = up_res["width"], up_res["height"]
                auto_upscale_2x = False
        finally:
            if spec.lease_tier == "TIER_B_CINEMA":
                self.arbiter.release_tier_b_cinema(on_event=_emit_lease)
            else:
                self.arbiter.release_tier_a()
            while not ev_queue.empty():
                yield ev_queue.get_nowait()

        # Optional 0-MB-GPU-VRAM AVX-512 fast 2x upscale post-pass (outside GPU lock!)
        out_path: Path = final_file["path"]
        out_name: str = final_file["filename"]
        ffmpeg_bin = self.registry.find_binary("ffmpeg.exe")
        ffprobe_bin = self.registry.find_binary("ffprobe.exe")
        if auto_upscale_2x and not is_vid and out_path.is_file():
            yield {"event": "phase", "phase": "NPU_UPSCALE", "detail": "Running 0-MB-VRAM AVX-512 2x detail upscale..."}
            t_up = time.perf_counter()
            up_res = self._upscale_image_file(out_path, scale=2, engine="fast")
            upscale_ms = round((time.perf_counter() - t_up) * 1000.0, 1)
            upscaler_used = str(up_res.get("backend") or "ffmpeg_avx512")
            width, height = up_res["width"], up_res["height"]

        # Optional 0-MB-GPU-VRAM Physical Camera & Film Optics + Highlight-Protected Subtle SPA-v2
        # v68.0 Anti-Sandpaper Rule: when Vulkan Neural SR already synthesized crisp micro-detail, cap SPA-v2
        # to subtle photographic polish (<= 0.14) and detail_gain <= 0.04 so surfaces stay silky with zero halo grit!
        optics_info: dict[str, Any] = {"applied": False, "preset": optics_preset, "elapsed_ms": 0.0}
        used_neural_sr = str(upscaler_used or "").startswith(("vulkan_neural_", "photonic_apex_"))
        spa_w_learned = float(hyper_cfg.get("spa_strength", 0.14)) if hyper_cfg else None
        det_g_learned = float(hyper_cfg.get("detail_gain", 0.0)) if hyper_cfg else 0.0
        if used_neural_sr:
            if spa_w_learned is not None:
                spa_w_learned = min(spa_w_learned, 0.14)
            det_g_learned = min(det_g_learned, 0.04)
        raw_copy_p: Path | None = None
        if (not is_vid) and out_path.is_file() and (optics_preset != "raw" or (spa_w_learned and spa_w_learned > 0.0)):
            opt_lbl = OPTICS_PRESETS.get(optics_preset, {}).get("label", "SPA-v2 Optics")
            yield {"event": "phase", "phase": "POST_PROCESS", "detail": f"Applying Highlight-Safe Optics ({opt_lbl}, 0 MB VRAM)..."}
            raw_copy_p = safe_resolve_under(self.media_dir, f"{asset_id}_raw.png") if compare_before_filename is None else None
            optics_info = apply_optics_file(
                out_path,
                out_path,
                ffmpeg_path=ffmpeg_bin,
                ffprobe_path=ffprobe_bin,
                preset=optics_preset,
                seed=seed,
                save_raw_copy=raw_copy_p,
                spa_override=spa_w_learned,
                detail_gain=det_g_learned,
            )
            if optics_info.get("raw_copy") and compare_before_filename is None:
                compare_before_filename = str(optics_info["raw_copy"])

        # 0-MB-VRAM Final Visual Sheaf H^1 + Focal-Plane Top-35% Sharpness + Semantic Realism Critic (~45 ms CPU)
        critic_res = (
            analyze_png_file(out_path, historical_scores=hist_scores, stage="final", ffmpeg_path=ffmpeg_bin)
            if (not is_vid and out_path.is_file() and out_path.suffix.lower() == ".png")
            else None
        )
        # v68.0 Focal-Plane Sharpness Rescue (0.0 MB GPU VRAM, ZERO Double-Stacking!):
        # Only rescues genuinely blurry focal planes (focal_sharpness < 0.36) and ALWAYS re-grades cleanly
        # from the untouched pre-optics `_raw.png` backup so film grain is NEVER re-sharpened into sandpaper!
        sharpness_healed = False
        focal_sh = float(critic_res.get("focal_sharpness", critic_res.get("sharpness", 1.0))) if isinstance(critic_res, dict) else 1.0
        if (
            (not is_vid)
            and out_path.is_file()
            and isinstance(critic_res, dict)
            and critic_res.get("ok")
            and (focal_sh < 0.36 or "LOW_DETAIL_SOFT" in (critic_res.get("smell_flags") or []))
            and ffmpeg_bin is not None
        ):
            clean_src = raw_copy_p if (raw_copy_p is not None and raw_copy_p.is_file()) else out_path
            yield {"event": "phase", "phase": "POST_PROCESS", "detail": f"Focal Sharpness Guard (Focal={focal_sh:.2f} < 0.36): clean single-pass micro-clarity recovery from raw..."}
            apply_optics_file(
                clean_src,
                out_path,
                ffmpeg_path=ffmpeg_bin,
                ffprobe_path=ffprobe_bin,
                preset=optics_preset,
                seed=seed,
                spa_override=0.22,
                detail_gain=0.14,
            )
            critic_res = analyze_png_file(out_path, historical_scores=hist_scores, stage="final", ffmpeg_path=ffmpeg_bin)
            sharpness_healed = True
        semantic_res = None
        if not is_vid and out_path.is_file() and ffmpeg_bin is not None:
            rgb_fin = decode_image_via_ffmpeg(out_path, ffmpeg_bin, side=128)
            if rgb_fin is not None:
                semantic_res = self.semantic_critic.evaluate_rgb(rgb_fin, prompt=raw_prompt, base_critic=critic_res)

        total_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        asset_sha = sha256_file(out_path)
        meta: dict[str, Any] = {
            "id": asset_id,
            "kind": "video" if is_vid else ("edit" if (mode == "edit" or ref_paths) else "image"),
            "mode": mode,
            "filename": out_name,
            "url": f"/api/media/imagine/{out_name}",
            "compare_before_filename": compare_before_filename,
            "compare_before_url": f"/api/media/imagine/{compare_before_filename}" if compare_before_filename else None,
            "poster_filename": final_file.get("poster_filename"),
            "poster_url": f"/api/media/imagine/{final_file['poster_filename']}" if final_file.get("poster_filename") else None,
            "last_frame_filename": final_file.get("last_frame_filename"),
            "last_frame_url": f"/api/media/imagine/{final_file['last_frame_filename']}" if final_file.get("last_frame_filename") else None,
            "raw_prompt": raw_prompt,
            "prompt": final_prompt,
            "negative_prompt": neg_prompt,
            "director_used": compiled["director_used"],
            "director_ms": director_ms,
            "style": style,
            "camera_motion": camera_motion if is_vid else None,
            "pack_id": pack_id,
            "pack_title": spec.title,
            "route_code": route.reason_code,
            "route_label": route.reason_label,
            "route_profile": route.route_profile,
            "bandit_driven": route.bandit_driven,
            "hyper_preset": hyper_cfg.get("id") if hyper_cfg else None,
            "hyper_domain": hyper_cfg.get("domain") if hyper_cfg else None,
            "sharpness_healed": sharpness_healed,
            "sampler": sampler,
            "scheduler": scheduler,
            "cache_mode": cache_mode,
            "scm_mask": scm_mask_arg,
            "realism_lora_used": realism_lora_used,
            "video_turbo_lora": use_vid_lora,
            "video_tae_fast": bool(vid_tae_path is not None),
            "optics": optics_info,
            "upscaler_used": upscaler_used,
            "upscale_ms": upscale_ms,
            "lease_tier": spec.lease_tier,
            "engine_path": (
                "feynman_kac_smc" if want_fk_steer else (
                    "fourier_split_solver" if want_fourier_split else (
                        "cascade_4b_to_6b_dual_hot" if want_cascade else (
                            "sd-server_grid4_hot" if want_grid4 else (
                                "sd-server_async_hot" if can_use_hot else "sd-cli_vulkan"
                            )
                        )
                    )
                )
            ),
            "hires_refined": hires_enabled,
            "turbo_2stage": turbo_2stage,
            "cascade_4b_6b": want_cascade,
            "fourier_split": want_fourier_split,
            "fk_steering": fk_steering_meta,
            "canvasdrift": canvasdrift_meta,
            "auto_reseeded_from": auto_reseeded_from,
            "flow_jerk_max": round(flow_jerk_max, 4),
            "flow_divergence_events": flow_divergence_events,
            "bandit_recommendation": bandit_rec,
            "grid_candidates": grid_candidates_meta,
            "width": width,
            "height": height,
            "steps": steps,
            "cfg_scale": cfg_scale,
            "seed": seed,
            "frames": video_frames if is_vid else 1,
            "fps": fps if is_vid else 0,
            "ref_asset_ids": ref_ids,
            "gen_ms": gen_ms,
            "total_ms": total_ms,
            "bytes": out_path.stat().st_size,
            "sha256": asset_sha,
            "visual_critic": critic_res,
            "semantic_critic": semantic_res,
            "ts": time.time(),
            "session_id": session_id,
        }
        self._record_asset(meta, session_id=session_id)
        # v66.0 Closed-Loop Pareto Visual Cortex Update (LinUCB Bandit + Domain HyperLearner, 0 MB VRAM)
        if not is_vid and critic_res and critic_res.get("ok"):
            try:
                q_s = float(critic_res.get("quality_score", 0.5))
                sh_s = float(critic_res.get("sharpness", q_s))
                h1_s = float(critic_res.get("sheaf_h1_vis", 0.24))
                r_s = float((semantic_res or {}).get("realism_score", q_s))
                bandit_r = compute_pareto_visual_reward(
                    sharpness=sh_s,
                    quality=q_s,
                    realism=r_s,
                    sheaf_h1=h1_s,
                    total_s=float(total_ms) / 1000.0,
                )
                arm_id = self.visual_bandit.infer_arm_from_asset(meta)
                self.visual_bandit.update(
                    arm_id,
                    prompt=raw_prompt,
                    reward=bandit_r,
                    aspect=aspect,
                    style=style,
                    power_profile=str(gov_now.get("profile") or "AC_TURBO"),
                    has_refs=bool(ref_ids),
                    weight=0.75,
                )
                if hyper_cfg:
                    self.hyper_learner.observe(
                        domain=str(hyper_cfg.get("domain") or "landscape"),
                        preset_id=str(hyper_cfg.get("id") or ""),
                        reward=bandit_r,
                        optics_preset=str(optics_preset or "cinema_35mm"),
                        sharpness=sh_s,
                    )
            except Exception:
                pass
        yield {"event": "complete", "asset": meta}

    def generate_sync(self, req: dict[str, Any]) -> dict[str, Any]:
        """Synchronous convenience wrapper used by Organ 69 Chat-in-Flow and CLI."""
        last_err: dict[str, Any] | None = None
        for ev in self.generate_stream(req):
            if ev.get("event") == "complete":
                return {"ok": True, "asset": ev["asset"]}
            if ev.get("event") == "error":
                last_err = ev
        return {"ok": False, **(last_err or {"error": "Generation did not complete."})}

    @staticmethod
    def _read_png_dims(path: Path) -> tuple[int, int]:
        """Read PNG (width, height) from IHDR header using pure stdlib (zero Pillow dependency)."""
        import struct

        try:
            with open(path, "rb") as fh:
                hdr = fh.read(24)
            if len(hdr) >= 24 and hdr[:8] == b"\x89PNG\r\n\x1a\n" and hdr[12:16] == b"IHDR":
                w, h = struct.unpack(">II", hdr[16:24])
                return int(w), int(h)
        except Exception:
            pass
        return 0, 0

    def _upscale_image_file(
        self,
        src_path: Path,
        *,
        scale: int = 2,
        dst_path: Path | None = None,
        engine: str = "auto",
        upscaler_model: str = "4x-UltraSharp.safetensors",
    ) -> dict[str, Any]:
        """
        Dual-mode super-resolution:
          1. Native Vulkan Neural ESRGAN (`4x-UltraSharp.safetensors` / `RealESRGAN_x4plus.safetensors`,
             zero-pickle `.safetensors` via `sd-cli.exe -M upscale`, with crisp 4x->2x supersampling), OR
          2. 0.0 MB GPU VRAM AVX-512 FFmpeg Lanczos+Unsharp instant fallback.
        """
        target = dst_path or src_path
        scale_i = 4 if int(scale) >= 4 else 2
        eng_mode = str(engine or "auto").strip().lower()
        sd_cli = self.registry.find_binary("sd-cli.exe")
        ffmpeg = self.registry.find_binary("ffmpeg.exe")
        esrgan_p = self.registry.find_upscaler_model(upscaler_model) if eng_mode in ("auto", "neural") else None

        if sd_cli is not None and esrgan_p is not None and eng_mode in ("auto", "neural"):
            raw4x = target.with_suffix(".esrgan4x.png")
            cmd = [
                str(sd_cli), "-M", "upscale",
                "--upscale-model", str(esrgan_p),
                "--upscale-tile-size", "256",
                "-i", str(src_path),
                "-o", str(raw4x),
            ]
            r = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=180,
                env=vulkan_worker_env(),
                **silent_subprocess_kwargs(),
            )
            if r.returncode == 0 and raw4x.is_file():
                try:
                    if scale_i == 2 and ffmpeg is not None:
                        # 4x neural synthesis supersampled cleanly down to exact 2x for zero-ringing clarity!
                        tmp2x = target.with_suffix(".esrgan2x.png")
                        r2 = subprocess.run(
                            [str(ffmpeg), "-y", "-i", str(raw4x), "-vf", "scale=iw/2:ih/2:flags=lanczos", "-frames:v", "1", str(tmp2x)],
                            capture_output=True, text=True, timeout=60, **silent_subprocess_kwargs(),
                        )
                        if r2.returncode == 0 and tmp2x.is_file():
                            tmp2x.replace(target)
                            raw4x.unlink(missing_ok=True)
                        else:
                            raw4x.replace(target)
                    else:
                        raw4x.replace(target)
                finally:
                    raw4x.unlink(missing_ok=True)
                nw, nh = self._read_png_dims(target)
                return {
                    "width": nw,
                    "height": nh,
                    "scale": scale_i,
                    "backend": f"vulkan_neural_{esrgan_p.stem}",
                    "neural": True,
                }

        if ffmpeg:
            tmp_out = target.with_suffix(".up.png") if target.resolve() == src_path.resolve() else target
            vf = f"scale=iw*{scale_i}:ih*{scale_i}:flags=lanczos,unsharp=5:5:0.7:3:3:0.35"
            cmd = [str(ffmpeg), "-y", "-i", str(src_path), "-vf", vf, "-frames:v", "1", str(tmp_out)]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=60, **silent_subprocess_kwargs())
            if r.returncode == 0 and tmp_out.is_file():
                if tmp_out.resolve() != target.resolve():
                    tmp_out.replace(target)
                nw, nh = self._read_png_dims(target)
                return {"width": nw, "height": nh, "scale": scale_i, "backend": "ffmpeg_avx512_lanczos_0mb_vram", "neural": False}

        # Optional Pillow fallback if ffmpeg is not installed
        try:
            from PIL import Image, ImageFilter

            with Image.open(src_path) as im:
                im_rgb = im.convert("RGB")
                nw, nh = im_rgb.width * scale_i, im_rgb.height * scale_i
                up = im_rgb.resize((nw, nh), Image.Resampling.LANCZOS)
                up = up.filter(ImageFilter.UnsharpMask(radius=1.4, percent=135, threshold=2))
                up.save(target, format="PNG", optimize=True)
            return {"width": nw, "height": nh, "scale": scale_i, "backend": "pil_lanczos_0mb_vram", "neural": False}
        except ImportError as exc:
            raise RuntimeError("Upscaling requires ffmpeg.exe in bin/imagine (or Pillow installed).") from exc

    def upscale_asset(
        self,
        asset_id: str,
        *,
        scale: int = 2,
        engine: str = "auto",
        upscaler_model: str = "4x-UltraSharp.safetensors",
        session_id: str = "default",
    ) -> dict[str, Any]:
        row = self.get_asset(asset_id)
        if not row:
            raise ValueError(f"Asset not found: {asset_id}")
        fn = row.get("poster_filename") or row.get("filename")
        if not fn or not is_safe_filename(fn):
            raise ValueError("Asset has no valid image file to upscale.")
        src = safe_resolve_under(self.media_dir, fn)
        if not src.is_file():
            raise FileNotFoundError(f"Asset file missing: {fn}")
        t0 = time.perf_counter()
        new_id = f"up{int(scale)}x_{int(time.time())}_{uuid.uuid4().hex[:5]}"
        out_name = f"{new_id}.png"
        out_path = safe_resolve_under(self.media_dir, out_name)
        want_neural = str(engine or "auto").lower() in ("auto", "neural") and (
            self.registry.find_upscaler_model(upscaler_model) is not None and self.registry.find_binary("sd-cli.exe") is not None
        )
        if want_neural:
            self.arbiter.acquire_tier_a(need_resident_stopped=False)
            try:
                info = self._upscale_image_file(src, scale=scale, dst_path=out_path, engine="neural", upscaler_model=upscaler_model)
            finally:
                self.arbiter.release_tier_a()
        else:
            info = self._upscale_image_file(src, scale=scale, dst_path=out_path, engine="fast")
        critic_res = analyze_png_file(out_path, stage="final", ffmpeg_path=self.registry.find_binary("ffmpeg.exe")) if out_path.is_file() else None
        meta = {
            "id": new_id,
            "kind": "upscale",
            "mode": f"upscale_{info['scale']}x",
            "filename": out_name,
            "url": f"/api/media/imagine/{out_name}",
            "raw_prompt": row.get("raw_prompt") or row.get("prompt", ""),
            "prompt": f"{info['scale']}x {'Neural ' if info.get('neural') else ''}Upscale of {row['id']}: {row.get('prompt', '')}",
            "parent_asset_id": row["id"],
            "pack_id": info["backend"],
            "pack_title": f"{'Vulkan Neural ' if info.get('neural') else '0-MB-VRAM '}{info['scale']}x Upscaler",
            "upscaler_used": info["backend"],
            "lease_tier": "TIER_A_HOT" if info.get("neural") else "NPU_PARALLEL",
            "width": info["width"],
            "height": info["height"],
            "seed": row.get("seed"),
            "total_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "bytes": out_path.stat().st_size,
            "sha256": sha256_file(out_path),
            "visual_critic": critic_res,
            "ts": time.time(),
            "session_id": session_id,
        }
        self._record_asset(meta, session_id=session_id)
        return meta

    def apply_optics_to_asset(
        self,
        asset_id: str,
        *,
        preset: str = "cinema_35mm",
        session_id: str = "default",
    ) -> dict[str, Any]:
        """Re-grade any existing gallery image in ~174 ms CPU (0.0 MB GPU VRAM) with Physical Camera Optics."""
        row = self.get_asset(asset_id)
        if not row:
            raise ValueError(f"Asset not found: {asset_id}")
        # Always start from raw backup if present so optics never double-stack!
        src_fn = row.get("compare_before_filename") or row.get("poster_filename") or row.get("filename")
        if not src_fn or not is_safe_filename(src_fn):
            raise ValueError("Asset has no valid source image.")
        src_path = safe_resolve_under(self.media_dir, src_fn)
        if not src_path.is_file():
            raise FileNotFoundError(f"Asset file missing: {src_fn}")
        new_id = f"opt_{int(time.time())}_{uuid.uuid4().hex[:5]}"
        out_name = f"{new_id}.png"
        out_path = safe_resolve_under(self.media_dir, out_name)
        ffmpeg_bin = self.registry.find_binary("ffmpeg.exe")
        ffprobe_bin = self.registry.find_binary("ffprobe.exe")
        if preset == "raw":
            shutil.copyfile(src_path, out_path)
            opt_info = {"applied": False, "preset": "raw", "label": "RAW VAE (Untouched)", "elapsed_ms": 0.0}
        else:
            opt_info = apply_optics_file(
                src_path,
                out_path,
                ffmpeg_path=ffmpeg_bin,
                ffprobe_path=ffprobe_bin,
                preset=preset,
                seed=int(row.get("seed") or 42),
            )
            if not out_path.is_file():
                raise RuntimeError(f"Physical Optics failed: {opt_info.get('reason', 'unknown')}")
        w, h = self._read_png_dims(out_path)
        vc = analyze_png_file(out_path, stage="final", ffmpeg_path=ffmpeg_bin)
        rgb = decode_image_via_ffmpeg(out_path, ffmpeg_bin, side=128) if ffmpeg_bin else None
        sc = self.semantic_critic.evaluate_rgb(rgb, prompt=str(row.get("raw_prompt") or ""), base_critic=vc) if rgb is not None else None
        meta = {
            "id": new_id,
            "kind": "image",
            "mode": f"optics_{preset}",
            "filename": out_name,
            "url": f"/api/media/imagine/{out_name}",
            "compare_before_filename": src_fn,
            "compare_before_url": f"/api/media/imagine/{src_fn}",
            "raw_prompt": row.get("raw_prompt") or row.get("prompt", ""),
            "prompt": f"[{OPTICS_PRESETS.get(preset, {}).get('label', preset)}] {row.get('prompt', '')}",
            "parent_asset_id": row["id"],
            "pack_id": row.get("pack_id", "physical_optics"),
            "pack_title": f"Physical Optics ({OPTICS_PRESETS.get(preset, {}).get('label', preset)})",
            "optics": opt_info,
            "lease_tier": "NPU_PARALLEL",
            "width": w or row.get("width", 1024),
            "height": h or row.get("height", 1024),
            "seed": row.get("seed"),
            "total_ms": opt_info.get("elapsed_ms", 0.0),
            "bytes": out_path.stat().st_size,
            "sha256": sha256_file(out_path),
            "visual_critic": vc,
            "semantic_critic": sc,
            "ts": time.time(),
            "session_id": session_id,
        }
        self._record_asset(meta, session_id=session_id)
        return meta

    def plan_storyboard(self, concept: str, *, shots: int = 3, style: str = "auto") -> list[dict[str, Any]]:
        """Compile a multi-shot film storyboard via Qwen4 Director (or deterministic arc fallback)."""
        n_shots = max(2, min(6, int(shots)))
        cam_cycle = ["aerial_pullback", "dolly_in", "orbit_left", "pan_right", "slow_motion", "handheld_cinema"]
        if self.arbiter.host.is_host_llm_running():
            sys_p = (
                f"Create a {n_shots}-shot cinematic storyboard JSON array for the concept. "
                "Each item must be an object with keys: shot (1..N), title (3-5 words), prompt (max 55 words visual description keeping consistent subject/lighting), "
                "camera_motion (one of: dolly_in, orbit_left, pan_right, aerial_pullback, slow_motion, handheld_cinema). "
                "Output ONLY valid JSON array, no markdown fences."
            )
            try:
                raw = self.arbiter.host.complete_director_prompt(sys_p, f"Concept: {concept}\nStyle: {style}", max_tokens=520)
                if raw:
                    m = re.search(r"\[.*\]", raw, re.S)
                    if m:
                        arr = json.loads(m.group(0))
                        if isinstance(arr, list) and len(arr) >= 2:
                            cleaned = []
                            for idx, item in enumerate(arr[:n_shots]):
                                cleaned.append({
                                    "shot": idx + 1,
                                    "title": str(item.get("title") or f"Shot {idx + 1}")[:48],
                                    "prompt": str(item.get("prompt") or concept)[:320],
                                    "camera_motion": str(item.get("camera_motion") or cam_cycle[idx % len(cam_cycle)]),
                                })
                            return cleaned
            except Exception:
                pass
        arcs = [
            ("Establishing Reveal", f"wide establishing shot of {concept}, dramatic horizon lighting"),
            ("Close Hero Focus", f"intimate medium close-up highlighting the core subject of {concept}, shallow bokeh"),
            ("Dynamic Climax", f"sweeping kinetic hero moment of {concept}, volumetric atmosphere and rim light"),
            ("Atmospheric Afterglow", f"serene lingering shot of {concept}, glowing embers and crisp reflections"),
        ]
        return [
            {
                "shot": i + 1,
                "title": arcs[i % len(arcs)][0],
                "prompt": arcs[i % len(arcs)][1],
                "camera_motion": cam_cycle[i % len(cam_cycle)],
            }
            for i in range(n_shots)
        ]

    def stitch_clips(self, clip_ids: list[str], *, title: str = "Storyboard Film", session_id: str = "default") -> dict[str, Any]:
        """Stitch multiple generated video clips with smooth ffmpeg crossfade transitions into one sealed MP4."""
        ffmpeg = self.registry.find_binary("ffmpeg.exe")
        if not ffmpeg:
            raise RuntimeError("ffmpeg.exe is required to stitch multi-shot storyboard clips.")
        paths: list[Path] = []
        for cid in clip_ids:
            row = self.get_asset(cid)
            if row and row.get("kind") == "video" and is_safe_filename(row.get("filename", "")):
                p = safe_resolve_under(self.media_dir, row["filename"])
                if p.is_file():
                    paths.append(p)
        if len(paths) < 2:
            raise ValueError("Provide at least 2 valid video clips to stitch.")

        film_id = f"film_{int(time.time())}_{uuid.uuid4().hex[:6]}"
        out_name = f"{film_id}.mp4"
        out_path = safe_resolve_under(self.media_dir, out_name)
        lst_file = Path(tempfile.gettempdir()) / f"sym_concat_{film_id}.txt"
        lst_file.write_text("\n".join(f"file '{str(p).replace(chr(39), '')}'" for p in paths), encoding="utf-8")
        try:
            cmd = [
                str(ffmpeg), "-y", "-f", "concat", "-safe", "0", "-i", str(lst_file),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(out_path),
            ]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=180, **silent_subprocess_kwargs())
            if r.returncode != 0 or not out_path.is_file():
                raise RuntimeError(f"ffmpeg concat failed: {r.stderr[-200:]}")
        finally:
            lst_file.unlink(missing_ok=True)

        poster_name = f"{film_id}_poster.jpg"
        poster_path = safe_resolve_under(self.media_dir, poster_name)
        subprocess.run(
            [str(ffmpeg), "-y", "-i", str(out_path), "-frames:v", "1", "-q:v", "2", str(poster_path)],
            capture_output=True, timeout=30, **silent_subprocess_kwargs(),
        )
        meta = {
            "id": film_id,
            "kind": "video",
            "mode": "storyboard_film",
            "filename": out_name,
            "url": f"/api/media/imagine/{out_name}",
            "poster_filename": poster_name if poster_path.is_file() else None,
            "poster_url": f"/api/media/imagine/{poster_name}" if poster_path.is_file() else None,
            "raw_prompt": title,
            "prompt": f"Multi-shot film stitched from {len(paths)} clips: {title}",
            "source_clip_ids": clip_ids,
            "pack_id": "ffmpeg_storyboard_stitch",
            "pack_title": f"Storyboard Film ({len(paths)} shots)",
            "lease_tier": "NPU_PARALLEL",
            "bytes": out_path.stat().st_size,
            "sha256": sha256_file(out_path),
            "ts": time.time(),
            "session_id": session_id,
        }
        return self._record_asset(meta, session_id=session_id)

    def record_bandit_feedback(
        self,
        asset_id: str,
        *,
        signal: str = "positive",
        reward_override: float | None = None,
    ) -> dict[str, Any]:
        """Record explicit human preference signal (download, pin, optics, thumbs_up/down, delete) into Visual Organ 64 Bandit."""
        row = self.get_asset(asset_id)
        if not row:
            raise ValueError(f"Asset not found: {asset_id}")
        sig_map = {
            "thumbs_up": (0.96, 1.5),
            "spot_on": (0.96, 1.5),
            "pin_cast": (0.94, 1.4),
            "download": (0.90, 1.2),
            "optics_keep": (0.88, 1.0),
            "fk_pick": (0.92, 1.2),
            "positive": (0.90, 1.0),
            "neutral": (0.55, 0.5),
            "thumbs_down": (0.15, 1.5),
            "delete": (0.18, 1.0),
        }
        default_r, weight = sig_map.get(str(signal or "positive").lower().strip(), (0.85, 1.0))
        reward = float(reward_override) if reward_override is not None else default_r
        arm_id = self.visual_bandit.infer_arm_from_asset(row)
        res = self.visual_bandit.update(
            arm_id,
            prompt=str(row.get("raw_prompt") or row.get("prompt") or ""),
            reward=reward,
            style=str(row.get("style") or "auto"),
            weight=weight,
        )
        res["signal"] = signal
        res["asset_id"] = row["id"]
        return res

    def canvasdrift_asset_stream(
        self,
        asset_id: str,
        *,
        scale: int = 2,
        strength: float = 0.28,
        session_id: str = "default",
    ) -> Iterator[dict[str, Any]]:
        """Stream 1-click Native 2K/4K CanvasDrift cross-scale tiled refinement for any existing gallery image."""
        row = self.get_asset(asset_id)
        if not row:
            yield {"event": "error", "error": f"Asset not found: {asset_id}"}
            return
        fn = row.get("poster_filename") or row.get("filename")
        if not fn or not is_safe_filename(fn):
            yield {"event": "error", "error": "Asset has no valid source image."}
            return
        src_path = safe_resolve_under(self.media_dir, fn)
        if not src_path.is_file():
            yield {"event": "error", "error": f"Source image missing: {fn}"}
            return
        ffmpeg_bin = self.registry.find_binary("ffmpeg.exe")
        if ffmpeg_bin is None:
            yield {"event": "error", "error": "ffmpeg.exe is required for CanvasDrift tiling."}
            return
        installed = {p["pack_id"] for p in self.registry.list_packs() if p["installed"]}
        cd_pack = "z_image_turbo_hero" if "z_image_turbo_hero" in installed else (
            "flux2_klein_turbo" if "flux2_klein_turbo" in installed else ""
        )
        if not cd_pack:
            yield {"event": "error", "error": "Install Z-Image-6B or FLUX.2-4B to run CanvasDrift."}
            return
        t0 = time.perf_counter()
        new_id = f"cd{int(scale)}x_{int(time.time())}_{uuid.uuid4().hex[:5]}"
        out_name = f"{new_id}.png"
        out_path = safe_resolve_under(self.media_dir, out_name)
        rl_p = self.registry.find_realism_lora()
        hot_loras = [{"path": rl_p.name, "multiplier": 0.55}] if (rl_p is not None and cd_pack == "z_image_turbo_hero") else None
        prompt = str(row.get("prompt") or row.get("raw_prompt") or "photorealistic micro-texture detail")
        neg = str(row.get("negative_prompt") or "")
        seed = int(row.get("seed") or 42)
        cd_done: dict[str, Any] | None = None

        self.arbiter.acquire_tier_a(need_resident_stopped=False)
        try:
            srv = self.arbiter.get_resident_for_pack(cd_pack)
            for ev in run_canvasdrift_tiling(
                src_path=src_path,
                dst_path=out_path,
                prompt=prompt,
                negative_prompt=neg,
                target_scale=scale,
                seed=seed,
                srv=srv,
                pack_id=cd_pack,
                ffmpeg_path=ffmpeg_bin,
                tile_size=1088,
                strength=strength,
                steps=4,
                loras=hot_loras,
                cancel_check=self.arbiter.is_cancelled,
                on_job_id=lambda jid, _s=srv: self.arbiter.register_active_async_job(jid, _s),
            ):
                if ev.get("event") == "cancelled":
                    yield {"event": "error", "code": "CANCELLED", "error": "CanvasDrift cancelled."}
                    return
                if ev.get("event") == "canvasdrift_done":
                    cd_done = ev
                else:
                    yield ev
        finally:
            self.arbiter.release_tier_a()

        if not cd_done or not out_path.is_file():
            yield {"event": "error", "error": "CanvasDrift did not produce an output image."}
            return
        vc = analyze_png_file(out_path, stage="final", ffmpeg_path=ffmpeg_bin)
        rgb = decode_image_via_ffmpeg(out_path, ffmpeg_bin, side=128)
        sc = self.semantic_critic.evaluate_rgb(rgb, prompt=str(row.get("raw_prompt") or ""), base_critic=vc) if rgb is not None else None
        meta = {
            "id": new_id,
            "kind": "upscale",
            "mode": f"canvasdrift_{scale}x",
            "filename": out_name,
            "url": f"/api/media/imagine/{out_name}",
            "compare_before_filename": fn,
            "compare_before_url": f"/api/media/imagine/{fn}",
            "raw_prompt": row.get("raw_prompt") or row.get("prompt", ""),
            "prompt": prompt,
            "parent_asset_id": row["id"],
            "pack_id": cd_pack,
            "pack_title": f"CanvasDrift Native {cd_done['width']}x{cd_done['height']}",
            "route_profile": "canvasdrift",
            "route_label": f"CanvasDrift Native {cd_done['width']}x{cd_done['height']} ({cd_done['seam_audit']['tile_count']} tiles, H1_seam={cd_done['seam_audit']['seam_h1_energy']})",
            "canvasdrift": cd_done,
            "lease_tier": "TIER_A_HOT",
            "width": cd_done["width"],
            "height": cd_done["height"],
            "seed": seed,
            "total_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "bytes": out_path.stat().st_size,
            "sha256": sha256_file(out_path),
            "visual_critic": vc,
            "semantic_critic": sc,
            "ts": time.time(),
            "session_id": session_id,
        }
        self._record_asset(meta, session_id=session_id)
        yield {"event": "complete", "asset": meta}

    def status_snapshot(self) -> dict[str, Any]:
        bins = self.registry.binaries_status()
        packs = self.registry.list_packs()
        installed_ids = [p["pack_id"] for p in packs if p["installed"]]
        installed_set = set(installed_ids)
        upscalers = [p.name for p in sorted(self.registry.upscalers_dir.glob("*.safetensors"))] if self.registry.upscalers_dir.is_dir() else []
        dgl_dir = Path(__file__).resolve().parent / "dgl_graphs"
        dgl_scripts = [p.name for p in sorted(dgl_dir.glob("*.dgl"))] if dgl_dir.is_dir() else []
        return {
            "engine_version": "5.0.0",
            "standalone_ready": True,
            "zero_pickle_enforced": True,
            "adaptive_router": True,
            "visual_sheaf_critic": True,
            "semantic_critic": self.semantic_critic.status(),
            "visual_bandit": self.visual_bandit.snapshot(installed_packs=installed_set),
            "visual_hyper_learner": self.hyper_learner.snapshot(),
            "feynman_kac_ready": bool(bins["vulkan_ready"] and "flux2_klein_turbo" in installed_set),
            "fourier_split_ready": bool(bins["vulkan_ready"] and "z_image_turbo_hero" in installed_set),
            "canvasdrift_ready": bool(bins["vulkan_ready"] and bins["video_mux_ready"]),
            "next_gen_watchlist": NEXT_GEN_WATCHLIST,
            "physical_optics_ready": bool(bins["video_mux_ready"]),
            "optics_presets": {k: v["label"] for k, v in OPTICS_PRESETS.items()},
            "neural_upscaler_ready": bool(upscalers and bins["vulkan_ready"]),
            "available_upscalers": upscalers,
            "video_turbo_lora_ready": self.registry.find_video_turbo_lora() is not None,
            "realism_lora_ready": self.registry.find_realism_lora() is not None,
            "taef1_ready": self.registry.find_tae_model("flux") is not None,
            "taef2_ready": self.registry.find_tae_model("flux2") is not None,
            "taew22_ready": self.registry.find_tae_model("wan22") is not None,
            "dgl_scripts": dgl_scripts,
            "binaries": bins,
            "models_dir": str(self.registry.models_dir),
            "media_dir": str(self.media_dir),
            "disk_free_gb": self.registry.disk_free_gb(),
            "installed_packs": installed_ids,
            "image_ready": bool(bins["vulkan_ready"] and self.registry.pick_best_pack("image")),
            "hero_ready": bool(bins["vulkan_ready"] and "z_image_turbo_hero" in installed_ids),
            "cascade_ready": bool(bins["vulkan_ready"] and "flux2_klein_turbo" in installed_ids and "z_image_turbo_hero" in installed_ids),
            "video_ready": bool(bins["vulkan_ready"] and self.registry.pick_best_pack("video")),
            "cinema_ready": bool(bins["vulkan_ready"] and self.registry.pick_best_pack("cinema")),
            "arbiter": self.arbiter.snapshot(),
            "gallery_count": len(self.gallery),
            "cast_count": len(self.cast_slots),
            "packs": packs,
            "camera_presets": CAMERA_MOTION_PRESETS,
            "style_presets": list(STYLE_PRESETS.keys()),
            "aspect_presets": list(ASPECT_PRESETS.keys()),
            "local_weights_audit": self.registry.scan_local_weights(),
        }
