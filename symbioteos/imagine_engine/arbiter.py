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
        self.status_detail: str = "Standby"
        self.last_boot_s: float | None = None
        self.last_used_ts: float = 0.0
        self.capabilities: dict[str, Any] = {}
        self._lock = threading.Lock()
        atexit.register(self.stop)

    def is_running(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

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
            "--vae", str(files["vae"]),
            "--attn-type", "off,diffusion=flash",
            "--eager-load",
            "--conditioning-cache-size", "32",
            "--max-vram", str(self.max_vram_gb),
            "--weight-residency-ttl", "900",
        ]
        if "llm" in files:
            cmd.extend(["--llm", str(files["llm"])])
        if "t5xxl" in files:
            cmd.extend(["--t5xxl", str(files["t5xxl"])])
        if spec.vae_format and spec.vae_format != "auto":
            cmd.extend(["--vae-format", spec.vae_format])
        if self.registry.upscalers_dir.is_dir():
            cmd.extend(["--hires-upscalers-dir", str(self.registry.upscalers_dir)])
        if self.registry.loras_dir.is_dir():
            cmd.extend(["--lora-model-dir", str(self.registry.loras_dir)])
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
                    self.last_used_ts = time.time()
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
        ref_images_b64: list[str] | None = None,
        init_image_b64: str | None = None,
        strength: float = 0.65,
        preview_mode: str = "proj",
        hires_enabled: bool = False,
        hires_scale: float = 1.5,
        hires_steps: int = 2,
        hires_strength: float = 0.42,
        hires_upscaler: str = "Latent (bicubic antialiased)",
        cancel_check: Callable[[], bool] | None = None,
        on_job_id: Callable[[str | None], None] | None = None,
        timeout_s: float = 180.0,
    ):
        """
        Execute native async `POST /sdcpp/v1/img_gen` on the hot Vulkan `sd-server.exe`,
        yielding real-time progress + progressive latent preview frames + final PNG bytes,
        supporting hot multi-reference editing (`ref_images`) and native latent hires fix
        with zero cold weight reload.
        """
        payload: dict[str, Any] = {
            "prompt": prompt,
            "negative_prompt": negative_prompt if float(cfg_scale) > 1.01 else "",
            "width": int(width),
            "height": int(height),
            "seed": int(seed),
            "output_format": "png",
            "preview": preview_mode if preview_mode in ("none", "proj", "tae", "vae") else "proj",
            "preview_interval": 1,
            "sample_params": {
                "sample_steps": int(steps),
                "sample_method": sampler or "euler",
                "guidance": {"txt_cfg": float(cfg_scale)},
            },
        }
        if ref_images_b64:
            payload["ref_images"] = list(ref_images_b64[:4])
        elif init_image_b64:
            payload["init_image"] = init_image_b64
            payload["strength"] = float(strength)
        if hires_enabled:
            payload["hires"] = {
                "enabled": True,
                "scale": float(hires_scale),
                "steps": max(1, int(hires_steps)),
                "denoising_strength": float(hires_strength),
                "upscaler": str(hires_upscaler or "Latent (bicubic antialiased)"),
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
                    if (pv_pass, pv_step) != last_prev_key:
                        last_prev_key = (pv_pass, pv_step)
                        raw_b64 = str(pv["b64_json"]).split(",", 1)[-1]
                        yield {
                            "event": "preview",
                            "pass": pv_pass,
                            "step": pv_step,
                            "total_steps": pv_tot,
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
                time.sleep(0.22)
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
            "status_detail": self.status_detail,
            "last_boot_s": self.last_boot_s,
            "max_vram_gb": self.max_vram_gb,
        }


class ImagineGPUArbiter:
    """
    Exclusive-GPU safety arbitrator for Radeon 8060S (and any Vulkan/CUDA/Metal host).
    Guarantees zero concurrent GPU kernel collision between LLM decode and diffusion.
    """

    def __init__(
        self,
        registry: ModelRegistry,
        host: GPUHostAdapter | None = None,
        *,
        resident_port: int = 18792,
    ) -> None:
        self.registry = registry
        self.host: GPUHostAdapter = host if host is not None else StandaloneHostAdapter()
        self.resident = ResidentSDServer(registry, port=resident_port)
        self.lease_state: str = "IDLE"  # IDLE, TIER_A_HOT, TIER_A_LOCK, TIER_B_CINEMA, CINEMA_WARM_HOLD, WAKING_LLM
        self.keep_cinema_warm: bool = False
        self.host_llm_suspended_by_us: bool = False
        self._active_proc: subprocess.Popen[Any] | None = None
        self._active_job: int | None = None
        self._active_async_job_id: str | None = None
        self._cancel_event = threading.Event()
        self._op_lock = threading.Lock()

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

    def register_active_async_job(self, job_id: str | None) -> None:
        self._active_async_job_id = job_id

    def background_prewarm_if_ac(self) -> bool:
        """Silently warm hot Vulkan sd-server in background on AC_TURBO only (never drains battery)."""
        gov = self.host.get_power_profile()
        if str(gov.get("profile", "")) != "AC_TURBO" or gov.get("watchdog_tripped"):
            return False
        pack_id = self.registry.pick_best_pack("image")
        if not pack_id or not self.registry.binaries_status().get("vulkan_ready"):
            return False

        def _warm() -> None:
            try:
                if self.resident.is_running():
                    return
                self.acquire_tier_a(need_resident_stopped=False)
                try:
                    self.resident.ensure_warm(pack_id)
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
            if self.resident.cancel_job(self._active_async_job_id):
                killed = True
            self._active_async_job_id = None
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
        self.resident.stop()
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
        if need_resident_stopped and self.resident.is_running():
            self.resident.stop()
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
        """Hand full 64 GB Radeon 8060S VRAM to Cinema video by suspending resident sd-server and host LLM."""
        if self.resident.is_running():
            self.resident.stop()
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
            "resident_server": self.resident.snapshot(),
            "power_profile": self.host.get_power_profile(),
        }
