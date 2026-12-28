"""Exclusive-GPU Qwen4 llama-server runtime client (Slot-0 chat / Slot-1 embedding)."""
from __future__ import annotations

import atexit
import json
import os
import re
import subprocess
import tempfile
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np

from symbioteos.core.organ63_hardware_governor import apply_split_ccd_affinity
from symbioteos.local_security import (
    attach_kill_on_close_job,
    close_job_handle,
    safe_resolve_under,
    silent_subprocess_kwargs,
)

_SLOT_FILENAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
_VALID_LOAD_MODES = frozenset({"none", "auto", "mmap", "mlock", "mmap+mlock", "dio"})


def default_slot_cache_dir() -> Path:
    """Return dedicated local directory for llama-server --slot-save-path hot KV banks."""
    env_dir = os.environ.get("SYMBIOTE_SLOT_CACHE_DIR", "").strip()
    if env_dir:
        return Path(env_dir).resolve()
    base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".symbioteos")))
    return (base / "SymbioteOS" / "slot_cache").resolve()


def sanitize_slot_filename(name: str) -> str:
    """Strictly validate a slot cache filename (no separators, traversal, or hidden dots)."""
    raw = str(name or "").strip()
    if not raw or "\x00" in raw or "/" in raw or "\\" in raw or ".." in raw:
        raise ValueError(f"Invalid slot filename: {name!r}")
    if not _SLOT_FILENAME_RE.match(raw):
        raise ValueError(f"Unsafe slot filename characters: {name!r}")
    if not raw.lower().endswith(".bin"):
        raw = raw + ".bin"
    return raw


def resolve_llama_load_mode(env: dict[str, str] | None = None) -> str:
    """Resolve --load-mode flag; defaults to 'none' (AC roofline verified) with mmap escape hatch."""
    src = os.environ if env is None else env
    if str(src.get("SYMBIOTE_USE_MMAP", "0")).strip() == "1":
        return "mmap"
    cand = str(src.get("SYMBIOTE_LOAD_MODE", "none")).strip().lower()
    return cand if cand in _VALID_LOAD_MODES else "none"


def build_llama_child_env(base_env: dict[str, str] | None = None) -> dict[str, str]:
    """Return child env for native C++ Vulkan llama-server.exe with Python GPU masks cleared."""
    env = dict(os.environ if base_env is None else base_env)
    env.pop("HIP_VISIBLE_DEVICES", None)
    env.pop("CUDA_VISIBLE_DEVICES", None)
    env.pop("ROCR_VISIBLE_DEVICES", None)
    return env
from symbioteos.runtime_paths import (
    QWEN4_GGUF,
    QWEN4_HOST_LABEL,
    QWEN4_PORT,
    QWEN4_SRV_EXE,
    _discover_llama_server,
)


class Qwen4ExclusiveGPURuntime:
    """Sole GPU owner: native C++ llama-server.exe with exact proven flags from Papers V..XII."""

    def __init__(self, port: int = QWEN4_PORT) -> None:
        self.port = int(port)
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.proc: subprocess.Popen[Any] | None = None
        self._job_handle: int | None = None
        self.log_f: Any = None
        self.available = False
        self.status_detail = "Standby"
        self.ccd_affinity: dict[str, Any] = {}
        self.slot_cache_dir: Path = default_slot_cache_dir()
        self.load_mode: str = resolve_llama_load_mode()
        self.intentionally_suspended: bool = False
        self.watchdog_recoveries_total: int = 0
        self.watchdog_failures_total: int = 0
        self.consecutive_health_failures: int = 0
        self.last_recovery_ts: float = 0.0
        self.last_watchdog_check_ts: float = 0.0
        self.last_watchdog_event: str = "STANDBY"
        self.lock = threading.Lock()

    def _is_healthy(self) -> bool:
        try:
            with urllib.request.urlopen(f"{self.base_url}/health", timeout=1.5) as r:
                return json.loads(r.read().decode("utf-8")).get("status") == "ok"
        except Exception:
            return False

    def start(self) -> bool:
        if self._is_healthy():
            print(f"[Qwen4-55.5B GPU] Reusing healthy llama-server on port {self.port}", flush=True)
            self.available = True
            self.intentionally_suspended = False
            self.consecutive_health_failures = 0
            self.last_watchdog_event = "REUSED_HEALTHY"
            self.status_detail = f"Reused active GPU core on :{self.port}"
            return True
        if not Path(QWEN4_SRV_EXE).exists() or not QWEN4_GGUF.exists():
            raise FileNotFoundError(f"Missing Qwen4 binary or GGUF: {QWEN4_SRV_EXE} / {QWEN4_GGUF}")
        t0 = time.perf_counter()
        log_path = Path(tempfile.gettempdir()) / f"symbiote_qwen4_safe_{self.port}.log"
        self.log_f = open(log_path, "w", encoding="utf-8")
        turbo_k4 = os.environ.get("SYMBIOTE_TURBO_K4", "0") == "1"
        ctx_size = max(8192, min(65536, int(os.environ.get("SYMBIOTE_CTX_SIZE", "32768"))))
        self.ctx_size = ctx_size
        # v81.0 WDDM Zero-Freeze GPU Pacing + 1:1 CCD1 Pinning:
        # -t 8 -tb 8 matches the 8 physical CCD1 cores 1:1 (eliminates 16-on-8 spinlock thrashing!).
        # -ub 256 (overrideable via SYMBIOTE_UBATCH) splits long prompt prefills into ~180 ms GPU micro-batches
        # so Windows DWM + PyWebView WebView2 stay silky smooth even during 6K+ token prefills on DC power!
        ubatch_size = max(128, min(2048, int(os.environ.get("SYMBIOTE_UBATCH", "256"))))
        self.ubatch_size = ubatch_size
        llama_threads = max(4, min(16, int(os.environ.get("SYMBIOTE_LLAMA_THREADS", "8"))))
        self.llama_threads = llama_threads
        self.slot_cache_dir = default_slot_cache_dir()
        self.slot_cache_dir.mkdir(parents=True, exist_ok=True)
        self.load_mode = resolve_llama_load_mode()
        cmd = [
            QWEN4_SRV_EXE,
            "-m", str(QWEN4_GGUF),
            "--port", str(self.port),
            "--host", "127.0.0.1",
            "-ngl", "99",
            "-c", str(ctx_size),
            "-np", "2",
            "--kv-unified",
            "--no-reasoning-preserve",
            "--load-mode", self.load_mode,
            "--slot-save-path", str(self.slot_cache_dir),
            "-ctk", "q8_0",
            "-ctv", "q8_0",
            "-b", "2048",
            "-ub", str(ubatch_size),
            "-t", str(llama_threads),
            "-tb", str(llama_threads),
            "--flash-attn", "on",
            "--ctx-checkpoints", "16",
            "--threads-http", "4",
            "--embeddings",
            "--pooling", "last",
            "--embd-normalize", "-1",
            "--reasoning-format", "deepseek",
            "--reasoning-budget", "1024",
        ]
        if turbo_k4:
            cmd.extend(["--override-kv", "qwen4exp.expert_used_count=int:4"])
        spec_type = os.environ.get("SYMBIOTE_SPEC_TYPE", "none").strip().lower()
        if spec_type in ("ngram-simple", "ngram-cache", "ngram-mod", "ngram-map-k", "ngram-map-k4v"):
            cmd.extend(["--spec-type", spec_type])
        k_lbl = "k=4 Turbo" if turbo_k4 else "k=8 Full"
        self.status_detail = f"Loading Qwen4-35B GGUF ({k_lbl}, lm={self.load_mode}) on GPU..."
        print(f"[{QWEN4_HOST_LABEL} GPU] Starting SymbioteOS v48.0 silent llama-server (-c {ctx_size} -ctk q8_0 -ctv q8_0 -np 2 --kv-unified --load-mode {self.load_mode} --slot-save-path, {k_lbl}, spec={spec_type}) on port {self.port}...", flush=True)
        self.proc = subprocess.Popen(
            cmd,
            stdout=self.log_f,
            stderr=subprocess.STDOUT,
            env=build_llama_child_env(),
            **silent_subprocess_kwargs(),
        )
        self._job_handle = attach_kill_on_close_job(self.proc)
        try:
            self.ccd_affinity = apply_split_ccd_affinity("llama_host", pid=self.proc.pid)
        except Exception:
            self.ccd_affinity = {"applied": False, "role": "llama_host", "reason": "exception"}
        atexit.register(self.stop)
        for i in range(480):
            if self.proc.poll() is not None:
                self.status_detail = f"llama-server exited early (rc={self.proc.returncode})"
                raise RuntimeError(f"llama-server exited early (rc={self.proc.returncode}). Log: {log_path}")
            if self._is_healthy():
                self.available = True
                self.intentionally_suspended = False
                self.consecutive_health_failures = 0
                self.last_watchdog_event = "ONLINE"
                dt = round(time.perf_counter() - t0, 2)
                self.status_detail = f"Exclusive GPU online ({k_lbl}, {dt}s)"
                print(f"[{QWEN4_HOST_LABEL} GPU] ONLINE in {dt:.2f}s (Exclusive GPU, ~38+ tok/s)!", flush=True)
                return True
            if i > 0 and i % 8 == 0:
                self.status_detail = f"Mounting GPU layers ({k_lbl}, {time.perf_counter() - t0:.1f}s)..."
            time.sleep(0.25)
        self.status_detail = "Timed out waiting for GPU /health"
        raise RuntimeError("llama-server timed out waiting for /health")

    def stop(self) -> None:
        if self.proc is not None:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=8)
            except Exception:
                try:
                    self.proc.kill()
                except Exception:
                    pass
            self.proc = None
        if self._job_handle is not None:
            close_job_handle(self._job_handle)
            self._job_handle = None
        if self.log_f is not None:
            try:
                self.log_f.close()
            except Exception:
                pass
            self.log_f = None

    def suspend(self, reason: str = "Hibernated for Organ 69 Cinema 64 GB Lease") -> None:
        """Gracefully suspend llama-server for exclusive Cinema GPU leases so the watchdog stands down."""
        self.intentionally_suspended = True
        self.consecutive_health_failures = 0
        self.stop()
        self.available = False
        self.status_detail = str(reason)
        self.last_watchdog_event = "INTENTIONALLY_SUSPENDED"

    def resume(self) -> bool:
        """Resume llama-server after an intentional GPU lease suspension."""
        self.intentionally_suspended = False
        self.consecutive_health_failures = 0
        ok = bool(self.start())
        if ok:
            self.last_watchdog_event = "RESUMED"
        return ok

    def watchdog_snapshot(self) -> dict[str, Any]:
        """Return non-blocking llama-server watchdog & process health telemetry (0 MB GPU VRAM)."""
        proc_running = self.proc is not None and self.proc.poll() is None
        return {
            "available": bool(self.available),
            "proc_running": bool(proc_running),
            "pid": int(self.proc.pid) if proc_running and self.proc is not None else None,
            "intentionally_suspended": bool(self.intentionally_suspended),
            "consecutive_health_failures": int(self.consecutive_health_failures),
            "recoveries_total": int(self.watchdog_recoveries_total),
            "failures_total": int(self.watchdog_failures_total),
            "last_recovery_ts": float(self.last_recovery_ts),
            "last_check_ts": float(self.last_watchdog_check_ts),
            "last_event": str(self.last_watchdog_event),
            "status_detail": str(self.status_detail),
        }

    def ensure_alive_or_recover(self, *, fail_threshold: int = 3) -> dict[str, Any]:
        """
        v84.0 Crash/OOM Auto-Recovery Watchdog for llama-server.
        Skips cleanly when intentionally suspended for Cinema leases or during active inference.
        Restarts llama-server under lock with full CCD1 affinity if the process exited or failed
        `fail_threshold` consecutive /health probes.
        """
        self.last_watchdog_check_ts = round(time.time(), 2)
        if self.intentionally_suspended:
            self.consecutive_health_failures = 0
            self.last_watchdog_event = "SKIPPED_SUSPENDED"
            return {"ok": True, "action": "skipped_suspended", **self.watchdog_snapshot()}

        proc_dead = self.proc is not None and self.proc.poll() is not None
        if self.lock.locked() and not proc_dead:
            self.last_watchdog_event = "BUSY_SKIPPED"
            return {"ok": True, "action": "busy_skipped", **self.watchdog_snapshot()}

        healthy = (not proc_dead) and self._is_healthy()
        if healthy:
            self.consecutive_health_failures = 0
            self.available = True
            self.last_watchdog_event = "HEALTHY"
            return {"ok": True, "action": "healthy", **self.watchdog_snapshot()}

        self.consecutive_health_failures += 1
        thresh = max(1, int(fail_threshold))
        if (not proc_dead) and self.consecutive_health_failures < thresh:
            self.last_watchdog_event = f"HEALTH_MISS_{self.consecutive_health_failures}"
            return {"ok": False, "action": "health_miss", **self.watchdog_snapshot()}

        if not self.lock.acquire(timeout=5.0):
            self.last_watchdog_event = "RECOVERY_LOCK_BUSY"
            return {"ok": False, "action": "lock_busy", **self.watchdog_snapshot()}
        try:
            if self.intentionally_suspended:
                self.consecutive_health_failures = 0
                self.last_watchdog_event = "SKIPPED_SUSPENDED"
                return {"ok": True, "action": "skipped_suspended", **self.watchdog_snapshot()}
            reason = "process_exited" if proc_dead else f"health_timeout_{self.consecutive_health_failures}"
            print(f"[{QWEN4_HOST_LABEL} Watchdog] Recovering llama-server ({reason})...", flush=True)
            self.stop()
            self.available = False
            ok = bool(self.start())
            if ok:
                self.watchdog_recoveries_total += 1
                self.consecutive_health_failures = 0
                self.last_recovery_ts = round(time.time(), 2)
                self.last_watchdog_event = "RECOVERED_CRASH" if proc_dead else "RECOVERED_HEALTH_TIMEOUT"
                return {"ok": True, "action": "recovered", "reason": reason, **self.watchdog_snapshot()}
            self.watchdog_failures_total += 1
            self.last_watchdog_event = "RECOVERY_START_FALSE"
            return {"ok": False, "action": "recovery_failed", "reason": reason, **self.watchdog_snapshot()}
        except Exception as exc:
            self.watchdog_failures_total += 1
            self.available = False
            self.last_watchdog_event = f"RECOVERY_FAILED:{type(exc).__name__}"
            return {
                "ok": False,
                "action": "recovery_failed",
                "error": f"{type(exc).__name__}: {exc}",
                **self.watchdog_snapshot(),
            }
        finally:
            self.lock.release()

    def embed_last(self, text: str) -> np.ndarray | None:
        # v81.0 Slot-1 Cap: bound embedding input to 1024 chars so huge pasted logs never stall Slot-1!
        clean_text = str(text or "")[:1024]
        try:
            with self.lock:
                # Pin embeddings strictly to Slot 1 so Slot 0's persistent chat KV cache is NEVER evicted!
                req = urllib.request.Request(
                    f"{self.base_url}/embedding",
                    data=json.dumps({"content": clean_text, "id_slot": 1}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(req, timeout=20) as r:
                    data = json.loads(r.read().decode("utf-8"))
            emb = data[0]["embedding"]
            if isinstance(emb[0], list):
                emb = emb[0]
            return np.asarray(emb[:2048], dtype=np.float32)
        except Exception as e:
            print(f"[{QWEN4_HOST_LABEL} GPU] embed warning: {e}", flush=True)
            return None

    def embed_last_if_idle(self, text: str, *, timeout: float = 12.0) -> np.ndarray | None:
        """Non-blocking Slot-1 embedding for idle-GPU pre-warm; returns None immediately if busy."""
        if not self.is_slot0_idle(timeout=0.5):
            return None
        if not self.lock.acquire(blocking=False):
            return None
        clean_text = str(text or "")[:1024]
        try:
            req = urllib.request.Request(
                f"{self.base_url}/embedding",
                data=json.dumps({"content": clean_text, "id_slot": 1}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=float(timeout)) as r:
                data = json.loads(r.read().decode("utf-8"))
            emb = data[0]["embedding"]
            if isinstance(emb[0], list):
                emb = emb[0]
            return np.asarray(emb[:2048], dtype=np.float32)
        except Exception:
            return None
        finally:
            self.lock.release()

    def keepalive_slot1_if_idle(self) -> bool:
        """v81.0 Lightweight 1-token non-blocking Slot-1 warm heartbeat preventing WDDM idle working-set eviction."""
        if not self.available:
            return False
        return self.embed_last_if_idle("ok", timeout=4.0) is not None

    def stream_chat(
        self,
        messages: list[dict[str, str]],
        max_tokens: int = 2048,
        temperature: float = 0.55,
        enable_thinking: bool = False,
        reasoning_budget: int = 0,
        want_logprobs: bool = False,
    ):
        eff_max = max(int(max_tokens), int(reasoning_budget) + 1600) if enable_thinking else int(max_tokens)
        body: dict[str, Any] = {
            "messages": messages,
            "max_tokens": eff_max,
            "temperature": float(temperature),
            "stream": True,
            "id_slot": 0,
            "cache_prompt": True,
            "chat_template_kwargs": {"enable_thinking": bool(enable_thinking)},
        }
        if want_logprobs:
            body["logprobs"] = True
            body["top_logprobs"] = 5
        if enable_thinking and reasoning_budget > 0:
            body["reasoning_budget"] = int(reasoning_budget)
        req = urllib.request.Request(
            f"{self.base_url}/v1/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with self.lock:
            resp = urllib.request.urlopen(req, timeout=240)
            try:
                for raw_line in resp:
                    line = raw_line.decode("utf-8", errors="replace").strip()
                    if not line.startswith("data:"):
                        continue
                    payload_str = line[5:].strip()
                    if payload_str == "[DONE]":
                        break
                    try:
                        chunk = json.loads(payload_str)
                        ch0 = chunk["choices"][0]
                        delta = ch0.get("delta", {})
                        lp = ch0.get("logprobs")
                        if lp:
                            yield ("logprobs", lp)
                        r_piece = delta.get("reasoning_content")
                        if r_piece:
                            yield ("thought", r_piece)
                        c_piece = delta.get("content")
                        if c_piece:
                            yield ("token", c_piece)
                    except Exception:
                        continue
            finally:
                try:
                    resp.close()
                except Exception:
                    pass

    def complete_once(self, messages: list[dict[str, str]], max_tokens: int = 420, temperature: float = 0.0) -> str:
        body = {
            "messages": messages,
            "max_tokens": int(max_tokens),
            "temperature": float(temperature),
            "stream": False,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        req = urllib.request.Request(
            f"{self.base_url}/v1/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with self.lock:
            with urllib.request.urlopen(req, timeout=120) as r:
                d = json.loads(r.read().decode("utf-8"))
        return (d["choices"][0]["message"].get("content") or "").strip()

    def get_slots(self, timeout: float = 1.5) -> list[dict[str, Any]]:
        """Query llama-server /slots telemetry (non-locking read)."""
        try:
            with urllib.request.urlopen(f"{self.base_url}/slots", timeout=float(timeout)) as r:
                data = json.loads(r.read().decode("utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def is_slot0_idle(self, timeout: float = 1.0) -> bool:
        """Fast non-blocking check confirming Slot 0 is idle before background pre-warm."""
        if self.lock.locked():
            return False
        slots = self.get_slots(timeout=timeout)
        if not slots:
            return False
        for s in slots:
            if int(s.get("id", -1)) == 0:
                return not bool(s.get("is_processing", False))
        return not bool(slots[0].get("is_processing", False))

    def save_slot(self, filename: str, *, slot_id: int = 0, timeout: float = 30.0) -> dict[str, Any]:
        """Persist Slot KV/DeltaNet state to a sanitized file inside slot_cache_dir."""
        safe_name = sanitize_slot_filename(filename)
        base = self.slot_cache_dir.resolve()
        base.mkdir(parents=True, exist_ok=True)
        cand = (base / safe_name).resolve()
        if cand.parent != base or not cand.is_relative_to(base):
            raise ValueError(f"Slot path escapes cache directory: {filename!r}")
        t0 = time.perf_counter()
        req = urllib.request.Request(
            f"{self.base_url}/slots/{int(slot_id)}?action=save",
            data=json.dumps({"filename": safe_name}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.lock:
            with urllib.request.urlopen(req, timeout=float(timeout)) as r:
                res = json.loads(r.read().decode("utf-8"))
        wall_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        saved_file = safe_resolve_under(base, safe_name)
        size_bytes = saved_file.stat().st_size if saved_file is not None else 0
        return {
            "ok": True,
            "action": "save",
            "slot_id": int(slot_id),
            "filename": safe_name,
            "n_saved": int(res.get("n_saved", 0)),
            "t_save_ms": round(float(res.get("timings", {}).get("save_ms", 0.0)), 2),
            "wall_ms": wall_ms,
            "size_bytes": int(size_bytes),
        }

    def restore_slot(self, filename: str, *, slot_id: int = 0, timeout: float = 30.0) -> dict[str, Any]:
        """Restore Slot KV/DeltaNet state from a sanitized file inside slot_cache_dir."""
        safe_name = sanitize_slot_filename(filename)
        resolved = safe_resolve_under(self.slot_cache_dir, safe_name)
        if resolved is None:
            return {"ok": False, "action": "restore", "filename": safe_name, "error": "slot_file_not_found"}
        t0 = time.perf_counter()
        req = urllib.request.Request(
            f"{self.base_url}/slots/{int(slot_id)}?action=restore",
            data=json.dumps({"filename": safe_name}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.lock:
            with urllib.request.urlopen(req, timeout=float(timeout)) as r:
                res = json.loads(r.read().decode("utf-8"))
        wall_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            "ok": True,
            "action": "restore",
            "slot_id": int(slot_id),
            "filename": safe_name,
            "n_restored": int(res.get("n_restored", 0)),
            "t_restore_ms": round(float(res.get("timings", {}).get("restore_ms", 0.0)), 2),
            "wall_ms": wall_ms,
        }

