"""
Universal GPU Lease Arbitrator & Warm Resident Vulkan Daemon Manager
====================================================================
Provides zero-TDR GPU arbitration across two tiers:
  - TIER_A_HOT / TIER_A_LOCK: Keeps ultra-fast FLUX.2-klein resident in `sd-server.exe`
    (~7.6 GB VRAM) alongside Qwen4-35B (~21 GB VRAM) on 64 GB unified VRAM, serialized
    via a sub-millisecond mutex so Vulkan compute and LLM decode never collide.
  - TIER_B_CINEMA: Gracefully pauses the host LLM + resident sd-server to hand 100% of
    the GPU (up to 64 GB) to Cinema video diffusion (LTX-2 / heavy Wan 2.2), with an
    optional "Keep Cinema Warm for Batch" mode and automatic host LLM wake recovery.

Zero imports from symbioteos.server so this module runs identically standalone or inside SymbioteOS.
"""
from __future__ import annotations

import atexit
import base64
import json
import secrets
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Protocol

from .models import MODEL_PACKS, ModelRegistry
from .security import (
    attach_kill_on_close_job,
    close_job_handle,
    silent_subprocess_kwargs,
    vulkan_worker_env,
)


class GPUHostAdapter(Protocol):
    """Pluggable host interface so ImagineEngine runs standalone or embedded in SymbioteOS."""

    def acquire_gpu_lock(self, timeout: float = 180.0) -> bool: ...
    def release_gpu_lock(self) -> None: ...
    def is_host_llm_running(self) -> bool: ...
    def suspend_host_llm(self) -> bool: ...
    def resume_host_llm(self) -> bool: ...
    def get_power_profile(self) -> dict[str, Any]: ...
    def complete_director_prompt(self, system_prompt: str, user_prompt: str, max_tokens: int = 380) -> str | None: ...
    def record_provenance(self, kind: str, title: str, detail: str) -> dict[str, Any]: ...


class StandaloneHostAdapter:
    """Zero-dependency default adapter when Symbiote Imagine runs as a standalone tool for the people."""

    def __init__(self) -> None:
        self._lock = threading.Lock()

    def acquire_gpu_lock(self, timeout: float = 180.0) -> bool:
        return self._lock.acquire(timeout=timeout)

    def release_gpu_lock(self) -> None:
        try:
            self._lock.release()
        except RuntimeError:
            pass

    def is_host_llm_running(self) -> bool:
        return False

    def suspend_host_llm(self) -> bool:
        return True

    def resume_host_llm(self) -> bool:
        return True

    def get_power_profile(self) -> dict[str, Any]:
        return {
            "profile": "AC_TURBO",
            "on_ac": True,
            "battery_pct": None,
            "ram_pct": 0.0,
            "watchdog_tripped": False,
        }

    def complete_director_prompt(self, system_prompt: str, user_prompt: str, max_tokens: int = 380) -> str | None:
        return None

    def record_provenance(self, kind: str, title: str, detail: str) -> dict[str, Any]:
        return {"recorded": False, "standalone": True}


class ResidentSDServer:
    """Manages a persistent, warm, silent Vulkan `sd-server.exe` daemon for sub-3s generation."""

    def __init__(self, registry: ModelRegistry, *, port: int = 18792, max_vram_gb: int = 22) -> None:
        self.registry = registry
        self.port = int(port)
        self.max_vram_gb = int(max_vram_gb)
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._api_key = secrets.token_urlsafe(24)
        self._proc: subprocess.Popen[Any] | None = None
        self._job_handle: int | None = None
        self._log_f: Any = None
        self.active_pack_id: str | None = None
        self.tae_loaded: bool = False
        self.status_detail: str = "Standby"
        self.last_boot_s: float | None = None
        self.last_used_ts: float = 0.0
        self._started_ts: float = 0.0
        self.capabilities: dict[str, Any] = {}
        self._lock = threading.Lock()
        atexit.register(self.stop)

    def is_running(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def maybe_park_idle(self, *, idle_ttl_s: float = 600.0) -> bool:
        """v81.0+ Exclusive-GPU Idle Reaper: cleanly terminate resident sd-server after idle_ttl_s of non-use."""
        with self._lock:
            if not self.is_running():
                return False
            ref_ts = self.last_used_ts if self.last_used_ts > 0.0 else self._started_ts
            if ref_ts <= 0.0:
                return False
            if (time.time() - ref_ts) <= max(30.0, float(idle_ttl_s)):
                return False
        self.stop()
        return True

    def _probe_alive(self) -> bool:
        headers = {"X-Api-Key": self._api_key, "Authorization": f"Bearer {self._api_key}"}
        for ep in ("/sdcpp/v1/capabilities", "/v1/models", "/"):
            try:
                req = urllib.request.Request(f"{self.base_url}{ep}", headers=headers)
                with urllib.request.urlopen(req, timeout=1.5) as resp:
                    if 200 <= resp.status < 400:
                        if ep == "/sdcpp/v1/capabilities":
                            try:
                                self.capabilities = json.loads(resp.read().decode("utf-8", errors="replace"))
                            except Exception:
                                pass
                        return True
            except urllib.error.HTTPError as he:
                if he.code in (200, 401, 404, 405):
                    return True
            except Exception:
                continue
        return False

    def build_server_cmd(self, pack_id: str) -> list[str]:
        sd_srv = self.registry.find_binary("sd-server.exe")
        if not sd_srv:
            raise FileNotFoundError("sd-server.exe is not installed in bin/imagine.")
        spec = MODEL_PACKS.get(pack_id)
        if not spec or not spec.supports_resident_server:
            raise ValueError(f"Pack '{pack_id}' does not support resident sd-server mode.")
        files = self.registry.resolve_pack_files(pack_id)
        if not files:
            raise FileNotFoundError(f"Model pack '{pack_id}' weights are not installed yet.")

        cmd = [
            str(sd_srv),
            "--listen-ip", "127.0.0.1",
            "--listen-port", str(self.port),
            "--api-key", self._api_key,
            "--autodl", "off",
            "--no-media-view",
            "--model-dir", str(self.registry.models_dir),
            "--diffusion-model", str(files["diffusion"]),
            "--attn-type", "off,diffusion=sage",
            "--conv-direct", "auto,diffusion=on,vae=on",
            "--eager-load",
            "--conditioning-cache-size", "32",
            "--max-vram", str(self.max_vram_gb),
            "--weight-residency-ttl", "900",
        ]
        if "vae" in files:
            cmd.extend(["--vae", str(files["vae"])])
        if "llm" in files:
            cmd.extend(["--llm", str(files["llm"])])
        if "t5xxl" in files:
            cmd.extend(["--t5xxl", str(files["t5xxl"])])
        if spec.vae_format and spec.vae_format != "auto":
            cmd.extend(["--vae-format", spec.vae_format])
        if pack_id == "qwen_image_2_1_turbo":
            # Grok Breakthrough #1: Native Hybrid Causal KV-Prefix Cache (>4x-6x multi-ref edit speedup)
            cmd.extend(["--model-args", "qwen_image_2_1_prefix_cache=true"])
        if self.registry.upscalers_dir.is_dir():
            cmd.extend(["--hires-upscalers-dir", str(self.registry.upscalers_dir)])
        if self.registry.loras_dir.is_dir():
            cmd.extend(["--lora-model-dir", str(self.registry.loras_dir), "--lora-apply-mode", "forward"])
        # Attach Tiny AutoEncoders for crisp full-color real-time live previews on BOTH Dual-Hot slots
        # (TAEF2 for 32-ch FLUX.2 Slot A, TAEF1 for 16-ch FLUX/Z-Image Slot B; zero final VAE quality loss!)
        self.tae_loaded = False
        if spec.vae_format in ("flux2", "flux"):
            tae_p = self.registry.find_tae_model(spec.vae_format)
            if tae_p is not None:
                cmd.extend(["--tae", str(tae_p), "--taesd-preview-only"])
                self.tae_loaded = True
        return cmd

    def ensure_warm(self, pack_id: str, *, timeout_s: float = 90.0) -> bool:
        with self._lock:
            if self.is_running() and self.active_pack_id == pack_id and self._probe_alive():
                self.last_used_ts = time.time()
                return True
            if self.is_running():
                self._stop_unlocked()
            cmd = self.build_server_cmd(pack_id)
            t0 = time.perf_counter()
            log_path = Path(tempfile.gettempdir()) / f"symbiote_imagine_sdserver_{self.port}.log"
            self._log_f = open(log_path, "w", encoding="utf-8")
            self.status_detail = f"Warming {pack_id} in Vulkan VRAM..."
            self._proc = subprocess.Popen(
                cmd,
                stdout=self._log_f,
                stderr=subprocess.STDOUT,
                env=vulkan_worker_env(),
                **silent_subprocess_kwargs(),
            )
            self._job_handle = attach_kill_on_close_job(self._proc)
            deadline = t0 + float(timeout_s)
            while time.perf_counter() < deadline:
                if self._proc.poll() is not None:
                    rc = self._proc.returncode
                    self._stop_unlocked()
                    self.status_detail = f"sd-server exited (rc={rc})"
                    raise RuntimeError(f"sd-server exited early (rc={rc}). See {log_path}")
                if self._probe_alive():
                    self.active_pack_id = pack_id
                    self.last_boot_s = round(time.perf_counter() - t0, 2)
                    now_ts = time.time()
                    self._started_ts = now_ts
                    self.last_used_ts = now_ts
                    self.status_detail = f"HOT in Vulkan VRAM ({pack_id}, boot {self.last_boot_s}s)"
                    return True
                time.sleep(0.25)
            self._stop_unlocked()
            self.status_detail = "Timed out warming sd-server"
            raise TimeoutError(f"sd-server timed out after {timeout_s}s. See {log_path}")

    def _stop_unlocked(self) -> None:
        if self._proc is not None:
            try:
                self._proc.terminate()
                self._proc.wait(timeout=6)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
            self._proc = None
        if self._job_handle is not None:
            close_job_handle(self._job_handle)
            self._job_handle = None
        if self._log_f is not None:
            try:
                self._log_f.close()
            except Exception:
                pass
            self._log_f = None
        self.active_pack_id = None
        self.status_detail = "Standby"

    def stop(self) -> None:
        with self._lock:
            self._stop_unlocked()

    def _api_json(self, method: str, path: str, body: dict[str, Any] | None = None, *, timeout_s: float = 90.0) -> dict[str, Any]:
        headers = {
            "X-Api-Key": self._api_key,
            "Authorization": f"Bearer {self._api_key}",
        }
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            return json.loads(resp.read().decode("utf-8", errors="replace"))

    def cancel_job(self, job_id: str) -> bool:
        if not job_id or not self.is_running():
            return False
        try:
            self._api_json("POST", f"/sdcpp/v1/jobs/{job_id}/cancel", {}, timeout_s=5.0)
            return True
        except Exception:
            return False

    def stream_async_img_gen(
        self,
        *,
        prompt: str,
        negative_prompt: str,
        width: int,
        height: int,
        steps: int,
        cfg_scale: float,
        seed: int,
        sampler: str = "euler",
        scheduler: str = "default",
        cache_mode: str = "",
        cache_option: str = "",
        scm_mask: str = "",
        flow_shift: float | None = None,
        custom_sigmas: list[float] | None = None,
        preset_sigmas: str = "",
        extra_sample_args: str = "",
        loras: list[dict[str, Any]] | None = None,
        ref_images_b64: list[str] | None = None,
        init_image_b64: str | None = None,
        strength: float = 0.65,
        preview_mode: str = "proj",
        hires_enabled: bool = False,
        hires_scale: float = 1.5,
        hires_steps: int = 2,
        hires_strength: float = 0.42,
        hires_upscaler: str = "Lanczos",
        cancel_check: Callable[[], bool] | None = None,
        on_job_id: Callable[[str | None], None] | None = None,
        timeout_s: float = 180.0,
    ):
        """
        Execute native async `POST /sdcpp/v1/img_gen` on the hot Vulkan/ROCm `sd-server.exe`,
        supporting bong_tangent schedulers, TaylorSeer/Spectrum forecasting, res_2s solvers,
        rollout-optimal custom sigmas, APG guidance, Realism LoRAs, TAEF1/TAEF2 crisp live
        previews at 75ms poll cadence, multi-ref KV-cached editing, and safe Hires Fix.
        """
        eff_preview = preview_mode
        if eff_preview == "proj" and self.tae_loaded:
            eff_preview = "tae"
        if eff_preview not in ("none", "proj", "tae", "vae"):
            eff_preview = "proj"

        sample_params: dict[str, Any] = {
            "sample_steps": int(steps),
            "sample_method": sampler or "euler",
            "guidance": {"txt_cfg": float(cfg_scale)},
        }
        if custom_sigmas:
            sample_params["custom_sigmas"] = [float(s) for s in custom_sigmas]
        elif preset_sigmas:
            sample_params["preset_sigmas"] = str(preset_sigmas)
        elif scheduler and scheduler != "default":
            sample_params["scheduler"] = str(scheduler)
        if flow_shift is not None and float(flow_shift) > 0.0:
            sample_params["flow_shift"] = float(flow_shift)
        if extra_sample_args:
            sample_params["extra_sample_args"] = str(extra_sample_args)
        elif float(cfg_scale) > 1.5:
            # Automatically engage Adaptive Projected Guidance (APG) for CFG > 1.5 to prevent fried oversaturation
            sample_params["extra_sample_args"] = "apg_eta=0.5,apg_momentum=-0.5,apg_norm_threshold=15"

        payload: dict[str, Any] = {
            "prompt": prompt,
            "negative_prompt": negative_prompt if float(cfg_scale) > 1.01 else "",
            "width": int(width),
            "height": int(height),
            "seed": int(seed),
            "output_format": "png",
            "preview": eff_preview,
            "preview_interval": 1,
            "sample_params": sample_params,
        }
        if cache_mode and str(cache_mode).lower() in ("easycache", "ucache", "dbcache", "taylorseer", "cache-dit", "spectrum"):
            payload["cache_mode"] = str(cache_mode).lower()
            if cache_option:
                payload["cache_option"] = str(cache_option)
            if scm_mask and str(cache_mode).lower() in ("cache-dit", "dbcache"):
                payload["scm_mask"] = str(scm_mask)
        if loras:
            payload["lora"] = [
                {"path": str(it["path"]), "multiplier": float(it.get("multiplier", 1.0))}
                for it in loras
                if it.get("path")
            ]
        if ref_images_b64:
            payload["ref_images"] = list(ref_images_b64[:4])
        elif init_image_b64:
            payload["init_image"] = init_image_b64
            payload["strength"] = float(strength)
        if hires_enabled:
            # Critical bug guards (empirically verified on Radeon 8060S Vulkan master-1299):
            # 1. sd-server requires bare upscaler stem without path/extension (common.cpp:2060).
            # 2. FLUX.2 32-ch packed latents must never use Latent resize (checkerboard aliasing).
            # 3. Single-pass DiT hires > 1280px can OOM/segfault Vulkan buffers; cap scale safely.
            raw_up = str(hires_upscaler or "Lanczos").strip()
            safe_up = Path(raw_up).stem if raw_up.lower().endswith((".safetensors", ".pth", ".bin")) else raw_up
            if self.active_pack_id and "flux2" in self.active_pack_id and safe_up.lower().startswith("latent"):
                safe_up = "Lanczos"
            max_side_now = max(int(width), int(height), 1)
            safe_scale = min(float(hires_scale), 1280.0 / float(max_side_now)) if max_side_now > 640 else float(hires_scale)
            safe_scale = max(1.25, round(safe_scale, 2))
            payload["hires"] = {
                "enabled": True,
                "scale": safe_scale,
                "steps": max(1, int(hires_steps)),
                "denoising_strength": float(hires_strength),
                "upscaler": safe_up,
            }

        t0 = time.perf_counter()
        job = self._api_json("POST", "/sdcpp/v1/img_gen", payload, timeout_s=30.0)
        job_id = str(job.get("id") or "")
        if not job_id:
            raise RuntimeError(f"sd-server async job did not return an id: {job}")
        if on_job_id:
            on_job_id(job_id)

        last_step_key = (-1, -1, "")
        last_prev_key = (-1, -1)
        deadline = t0 + float(timeout_s)
        try:
            while time.perf_counter() < deadline:
                if cancel_check and cancel_check():
                    self.cancel_job(job_id)
                    yield {"event": "cancelled", "job_id": job_id}
                    return
                pj = self._api_json("GET", f"/sdcpp/v1/jobs/{job_id}", timeout_s=15.0)
                status = str(pj.get("status") or "")
                prog = pj.get("progress") or {}
                stage = str(prog.get("stage") or status or "sampling")
                comp = int(prog.get("completed") or 0)
                tot = int(prog.get("total") or steps)
                p_pass = int(prog.get("pass") or 1)
                elapsed_s = round(time.perf_counter() - t0, 2)

                step_key = (p_pass, comp, stage)
                if step_key != last_step_key and status == "generating":
                    last_step_key = step_key
                    yield {
                        "event": "progress",
                        "stage": stage,
                        "pass": p_pass,
                        "step": comp,
                        "total_steps": tot if stage == "sampling" else int(steps),
                        "elapsed_s": elapsed_s,
                    }

                pv = pj.get("preview")
                if isinstance(pv, dict) and pv.get("b64_json"):
                    pv_pass = int(pv.get("pass") or p_pass)
                    pv_step = int(pv.get("step") or comp)
                    pv_tot = int(pv.get("total_steps") or steps)
                    raw_b64 = str(pv["b64_json"]).split(",", 1)[-1]
                    prev_sig = (pv_pass, pv_step, len(raw_b64))
                    if prev_sig != last_prev_key:
                        last_prev_key = prev_sig
                        yield {
                            "event": "preview",
                            "pass": pv_pass,
                            "step": pv_step,
                            "total_steps": pv_tot,
                            "preview_mode": eff_preview,
                            "preview_b64": "data:image/png;base64," + raw_b64,
                            "elapsed_s": elapsed_s,
                        }

                if status == "completed":
                    res = pj.get("result") or {}
                    imgs = res.get("images") or []
                    if not imgs:
                        raise RuntimeError("sd-server async job completed without images.")
                    im0 = imgs[0]
                    raw_b64 = im0.get("b64_json", "") if isinstance(im0, dict) else str(im0)
                    raw_b64 = raw_b64.split(",", 1)[-1]
                    self.last_used_ts = time.time()
                    yield {
                        "event": "png_bytes",
                        "png_bytes": base64.b64decode(raw_b64),
                        "gen_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                    }
                    return
                if status in ("failed", "cancelled"):
                    if status == "cancelled":
                        yield {"event": "cancelled", "job_id": job_id}
                        return
                    raise RuntimeError(f"sd-server async job failed: {pj.get('error') or 'unknown error'}")
                time.sleep(0.075)
            self.cancel_job(job_id)
            raise TimeoutError(f"sd-server async job {job_id} timed out after {timeout_s}s")
        finally:
            if on_job_id:
                on_job_id(None)

    def generate_image_hot(
        self,
        *,
        prompt: str,
        negative_prompt: str,
        width: int,
        height: int,
        steps: int,
        cfg_scale: float,
        seed: int,
        sampler: str = "euler",
        timeout_s: float = 120.0,
    ) -> bytes:
        """Invoke the warm Vulkan sd-server for zero-reload image synthesis, returning PNG bytes."""
        headers = {
            "Content-Type": "application/json",
            "X-Api-Key": self._api_key,
            "Authorization": f"Bearer {self._api_key}",
        }
        # Prefer /sdapi/v1/txt2img because it honors exact steps, cfg_scale, seed, sampler, and negative_prompt.
        sdapi_body = {
            "prompt": prompt,
            "negative_prompt": negative_prompt,
            "width": int(width),
            "height": int(height),
            "steps": int(steps),
            "cfg_scale": float(cfg_scale),
            "seed": int(seed),
            "sampler_name": sampler,
            "batch_size": 1,
            "n_iter": 1,
        }
        last_err: Exception | None = None
        try:
            req = urllib.request.Request(
                f"{self.base_url}/sdapi/v1/txt2img",
                data=json.dumps(sdapi_body).encode("utf-8"),
                headers=headers,
            )
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            imgs = data.get("images") or []
            if imgs:
                raw_b64 = imgs[0].split(",", 1)[-1]
                self.last_used_ts = time.time()
                return base64.b64decode(raw_b64)
        except Exception as exc:
            last_err = exc

        # Fallback: OpenAI-compatible /v1/images/generations endpoint
        extra_args = (
            f"<sd_cpp_extra_args>"
            f"{json.dumps({'steps': int(steps), 'cfg_scale': float(cfg_scale), 'seed': int(seed), 'sampling_method': sampler})}"
            f"</sd_cpp_extra_args>"
        )
        oai_body = {
            "prompt": f"{prompt} {extra_args}",
            "n": 1,
            "size": f"{int(width)}x{int(height)}",
            "response_format": "b64_json",
        }
        try:
            req = urllib.request.Request(
                f"{self.base_url}/v1/images/generations",
                data=json.dumps(oai_body).encode("utf-8"),
                headers=headers,
            )
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            rows = data.get("data") or []
            if rows and rows[0].get("b64_json"):
                self.last_used_ts = time.time()
                return base64.b64decode(rows[0]["b64_json"])
        except Exception as exc:
            last_err = exc

        raise RuntimeError(f"Warm sd-server inference failed: {last_err}")

    def snapshot(self) -> dict[str, Any]:
        return {
            "running": self.is_running(),
            "port": self.port,
            "active_pack_id": self.active_pack_id,
            "tae_preview_active": self.tae_loaded,
            "status_detail": self.status_detail,
            "last_boot_s": self.last_boot_s,
            "max_vram_gb": self.max_vram_gb,
        }


class ImagineGPUArbiter:
    """
    Exclusive-GPU safety arbitrator & Zero-Swap Dual-Hot 64 GB VRAM pool manager.
    On AC_TURBO with 64 GB VRAM: keeps BOTH Slot A (18792, FLUX.2-4B ~7.6 GB) and
    Slot B (18793, Z-Image-6B ~10.2 GB) co-resident alongside Qwen4-35B (~21 GB)
    so switching between Instant 4B and Hero 6B has 0.00s swap latency.
    On BATTERY_ECO or Tier-B Cinema Video: parks secondary slots automatically.
    """

    def __init__(
        self,
        registry: ModelRegistry,
        host: GPUHostAdapter | None = None,
        *,
        resident_port: int = 18792,
        hero_port: int = 18793,
    ) -> None:
        self.registry = registry
        self.host: GPUHostAdapter = host if host is not None else StandaloneHostAdapter()
        self.resident = ResidentSDServer(registry, port=resident_port, max_vram_gb=14)
        self.resident_hero = ResidentSDServer(registry, port=hero_port, max_vram_gb=16)
        self.lease_state: str = "IDLE"  # IDLE, TIER_A_HOT, TIER_A_LOCK, TIER_B_CINEMA, CINEMA_WARM_HOLD, WAKING_LLM
        self.keep_cinema_warm: bool = False
        self.host_llm_suspended_by_us: bool = False
        self._active_proc: subprocess.Popen[Any] | None = None
        self._active_job: int | None = None
        self._active_async_job_id: str | None = None
        self._active_async_server: ResidentSDServer | None = None
        self._cancel_event = threading.Event()
        self._op_lock = threading.Lock()

    def dual_hot_enabled(self) -> bool:
        """Allow Dual-Hot Slot A + Slot B residency strictly on AC_TURBO when healthy."""
        gov = self.host.get_power_profile()
        return str(gov.get("profile", "AC_TURBO")) == "AC_TURBO" and not bool(gov.get("watchdog_tripped", False))

    def get_resident_for_pack(self, pack_id: str) -> ResidentSDServer:
        """Route Hero 6B packs to Slot B (18793) and Turbo/Edit packs to Slot A (18792) with 0s swap on AC."""
        is_hero_slot = pack_id in ("z_image_turbo_hero", "qwen_image_2_1_turbo")
        if self.dual_hot_enabled():
            return self.resident_hero if is_hero_slot else self.resident
        # On BATTERY_ECO, keep only 1 resident server alive to save RAM & battery
        if is_hero_slot:
            if self.resident.is_running():
                self.resident.stop()
            return self.resident_hero
        if self.resident_hero.is_running():
            self.resident_hero.stop()
        return self.resident

    def stop_all_residents(self) -> None:
        self.resident.stop()
        self.resident_hero.stop()

    def check_power_policy(self, *, lease_tier: str, force_on_battery: bool = False) -> dict[str, Any]:
        gov = self.host.get_power_profile()
        profile = str(gov.get("profile", "AC_TURBO"))
        if gov.get("watchdog_tripped") or profile == "PRE_CRASH_WATCHDOG":
            return {
                "allowed": False,
                "reason": "Organ 63 PRE_CRASH_WATCHDOG active (high RAM or thermal drop). Close heavy apps before rendering.",
                "profile": profile,
                "caps": {},
            }
        if profile == "BATTERY_ECO":
            if lease_tier == "TIER_B_CINEMA" and not force_on_battery:
                return {
                    "allowed": False,
                    "requires_confirm": True,
                    "reason": f"On battery ({gov.get('battery_pct')}%). Cinema 64 GB video uses high wattage; plug in AC or enable 'Allow on Battery'.",
                    "profile": profile,
                    "caps": {"max_width": 832, "max_height": 480, "max_frames": 33},
                }
            return {
                "allowed": True,
                "profile": profile,
                "caps": {"max_width": 1024, "max_height": 1024, "max_frames": 33},
            }
        return {"allowed": True, "profile": profile, "caps": {}}

    def register_active_proc(self, proc: subprocess.Popen[Any] | None, job: int | None = None) -> None:
        self._active_proc = proc
        self._active_job = job

    def register_active_async_job(self, job_id: str | None, server: ResidentSDServer | None = None) -> None:
        self._active_async_job_id = job_id
        self._active_async_server = server if job_id else None

    def background_prewarm_if_ac(self) -> bool:
        """Silently warm Dual-Hot Vulkan sd-server slots (FLUX.2-4B + Z-Image-6B) on AC_TURBO only."""
        gov = self.host.get_power_profile()
        if str(gov.get("profile", "")) != "AC_TURBO" or gov.get("watchdog_tripped"):
            return False
        if not self.registry.binaries_status().get("vulkan_ready"):
            return False
        pack_a = "flux2_klein_turbo" if self.registry.is_pack_installed("flux2_klein_turbo") else self.registry.pick_best_pack("image")
        pack_b = "z_image_turbo_hero" if self.registry.is_pack_installed("z_image_turbo_hero") else None
        if not pack_a and not pack_b:
            return False

        def _warm() -> None:
            try:
                if pack_a and not self.resident.is_running():
                    self.acquire_tier_a(need_resident_stopped=False)
                    try:
                        self.resident.ensure_warm(pack_a)
                    finally:
                        self.release_tier_a()
                if pack_b and self.dual_hot_enabled() and not self.resident_hero.is_running():
                    self.acquire_tier_a(need_resident_stopped=False)
                    try:
                        self.resident_hero.ensure_warm(pack_b)
                    finally:
                        self.release_tier_a()
            except Exception:
                pass

        threading.Thread(target=_warm, daemon=True, name="symbiote-imagine-prewarm").start()
        return True

    def cancel_active(self) -> bool:
        self._cancel_event.set()
        killed = False
        if self._active_async_job_id:
            srv = self._active_async_server or self.resident
            if srv.cancel_job(self._active_async_job_id):
                killed = True
            self._active_async_job_id = None
            self._active_async_server = None
        proc = self._active_proc
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=3)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
            killed = True
        if self._active_job is not None:
            close_job_handle(self._active_job)
            self._active_job = None
        self._active_proc = None
        return killed

    def is_cancelled(self) -> bool:
        return self._cancel_event.is_set()

    def reset_cancel(self) -> None:
        self._cancel_event.clear()

    def wake_host_llm(self, *, on_event: Callable[[dict[str, Any]], None] | None = None) -> bool:
        if not self.host_llm_suspended_by_us:
            return True
        self.stop_all_residents()
        self.lease_state = "WAKING_LLM"
        if on_event:
            on_event({"phase": "lease", "lease_state": "WAKING_LLM", "detail": "Waking Qwen4-35B on GPU..."})
        ok = self.host.resume_host_llm()
        self.host_llm_suspended_by_us = False
        self.lease_state = "IDLE"
        if on_event:
            on_event({"phase": "lease", "lease_state": "IDLE", "detail": "Qwen4-35B GPU restored."})
        return ok

    def acquire_tier_a(
        self,
        *,
        need_resident_stopped: bool = False,
        on_event: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        """Serialize Vulkan GPU execution cleanly behind the host LLM mutex."""
        if self.host_llm_suspended_by_us and not self.keep_cinema_warm:
            self.wake_host_llm(on_event=on_event)
        if need_resident_stopped:
            self.stop_all_residents()
        if not self.host.acquire_gpu_lock(timeout=180.0):
            raise TimeoutError("GPU is busy with an active Qwen4 turn. Try again in a moment.")
        self.lease_state = "TIER_A_LOCK" if need_resident_stopped else "TIER_A_HOT"
        if on_event:
            on_event({
                "phase": "lease",
                "lease_state": self.lease_state,
                "detail": "Co-Resident GPU lock acquired (Qwen4 stays warm in VRAM).",
            })

    def release_tier_a(self) -> None:
        self.host.release_gpu_lock()
        self.lease_state = "CINEMA_WARM_HOLD" if self.host_llm_suspended_by_us else "IDLE"

    def acquire_tier_b_cinema(self, *, on_event: Callable[[dict[str, Any]], None] | None = None) -> None:
        """Hand full 64 GB Radeon 8060S VRAM to Cinema video by suspending resident sd-servers and host LLM."""
        self.stop_all_residents()
        if self.host.is_host_llm_running():
            self.lease_state = "TIER_B_CINEMA"
            if on_event:
                on_event({
                    "phase": "lease",
                    "lease_state": "TIER_B_CINEMA",
                    "detail": "Cinema 64 GB Lease Handoff: suspending Qwen4 GPU cleanly (CPU Mamba + NPU stay live).",
                })
            if not self.host.acquire_gpu_lock(timeout=180.0):
                raise TimeoutError("Could not acquire GPU lock for Cinema Lease Handoff.")
            try:
                self.host.suspend_host_llm()
                self.host_llm_suspended_by_us = True
            finally:
                self.host.release_gpu_lock()
        else:
            self.lease_state = "TIER_B_CINEMA"

    def release_tier_b_cinema(self, *, on_event: Callable[[dict[str, Any]], None] | None = None) -> None:
        if self.host_llm_suspended_by_us:
            if self.keep_cinema_warm:
                self.lease_state = "CINEMA_WARM_HOLD"
                if on_event:
                    on_event({
                        "phase": "lease",
                        "lease_state": "CINEMA_WARM_HOLD",
                        "detail": "Cinema Batch Hold active (64 GB free for next clip). Click 'Wake Qwen4' when ready to chat.",
                    })
            else:
                self.wake_host_llm(on_event=on_event)
        else:
            self.lease_state = "IDLE"

    def snapshot(self) -> dict[str, Any]:
        return {
            "lease_state": self.lease_state,
            "keep_cinema_warm": self.keep_cinema_warm,
            "host_llm_suspended_by_us": self.host_llm_suspended_by_us,
            "host_llm_running": self.host.is_host_llm_running(),
            "dual_hot_enabled": self.dual_hot_enabled(),
            "resident_server": self.resident.snapshot(),
            "resident_hero_server": self.resident_hero.snapshot(),
            "power_profile": self.host.get_power_profile(),
        }
