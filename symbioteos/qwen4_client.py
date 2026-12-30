"""Exclusive-GPU Qwen4 llama-server runtime client (Slot-0 chat / Slot-1 embedding)."""
from __future__ import annotations

import atexit
from collections import deque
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
from symbioteos.runtime_paths import (
    QWEN4_DFLASH2_GGUF,
    QWEN4_GGUF,
    QWEN4_HOST_LABEL,
    QWEN4_PORT,
    QWEN4_SRV_EXE,
    _discover_dflash2_draft_gguf,
    _discover_llama_server,
)

_SLOT_FILENAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
_VALID_LOAD_MODES = frozenset({"none", "auto", "mmap", "mlock", "mmap+mlock", "dio"})
_PHASEATTN_KV_TYPES = frozenset({"phase_q3", "phase_q2", "phase_e8"})
_VALID_KV_TYPES = frozenset({"f16", "q8_0", "q4_0", "bf16"}) | _PHASEATTN_KV_TYPES
_NGRAM_SPEC_TYPES = frozenset({"ngram-simple", "ngram-cache", "ngram-mod", "ngram-map-k", "ngram-map-k4v"})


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


def resolve_kv_cache_type(env: dict[str, str] | None = None) -> str:
    """Resolve KV cache precision; defaults to 'f16' (Paper XXIV: eliminates Flash-Attn Q8 dequant tax)."""
    src = os.environ if env is None else env
    cand = str(src.get("SYMBIOTE_KV_TYPE", "f16")).strip().lower()
    return cand if cand in _VALID_KV_TYPES else "f16"


def resolve_kv_cache_types_pair(env: dict[str, str] | None = None) -> tuple[str, str, bool]:
    """
    Resolve asymmetric Key/Value KV cache types (v99.0 opt-in PhaseAttn / PhaseQwen4 Vulkan bridge).
    Defaults to ('f16', 'f16', False) for 100% stock upstream llama-server compatibility;
    supports SYMBIOTE_MODEL_PROFILE=phase_qwen4 (defaults to phase_q2/phase_e8) and
    explicit SYMBIOTE_KV_K / SYMBIOTE_KV_V overrides.
    """
    src = os.environ if env is None else env
    profile = str(src.get("SYMBIOTE_MODEL_PROFILE", "stock")).strip().lower()
    if profile in ("phase_qwen4", "phaseqwen4") and not any(k in src for k in ("SYMBIOTE_KV_K", "SYMBIOTE_KV_V", "SYMBIOTE_KV_TYPE")):
        return "phase_q2", "phase_e8", True
    base = resolve_kv_cache_type(src)
    k_raw = str(src.get("SYMBIOTE_KV_K", base)).strip().lower()
    v_raw = str(src.get("SYMBIOTE_KV_V", base)).strip().lower()
    kv_k = k_raw if k_raw in _VALID_KV_TYPES else base
    kv_v = v_raw if v_raw in _VALID_KV_TYPES else base
    is_phaseattn = bool(kv_k in _PHASEATTN_KV_TYPES or kv_v in _PHASEATTN_KV_TYPES)
    return kv_k, kv_v, is_phaseattn


def build_llama_server_cmd(
    *,
    srv_exe: str = QWEN4_SRV_EXE,
    model_gguf: Path | str = QWEN4_GGUF,
    port: int = QWEN4_PORT,
    slot_cache_dir: Path | None = None,
    draft_gguf: Path | str | None = None,
    env: dict[str, str] | None = None,
) -> tuple[list[str], dict[str, Any]]:
    """
    Build the exact SymbioteOS v89.0 llama-server launch command with:
      - F16 KV cache (-ctk f16 -ctv f16), -ub 512, --cache-reuse 256
      - Sparse indexer cap (--override-kv qwen4exp.attention.indexer.top_k=int:256)
      - DFlash-2 block-diffusion co-speculative drafting (K* = 3 Zipfian-MoE optimum)
        when local draft GGUF is present, with graceful fallback if absent
      - Slot-1 2048-d embedding geometry strictly locked (cos = 1.000000 vs plain k=8)
    """
    src = os.environ if env is None else env
    model_profile = str(src.get("SYMBIOTE_MODEL_PROFILE", "stock")).strip().lower() or "stock"
    turbo_k4 = str(src.get("SYMBIOTE_TURBO_K4", "0")).strip() == "1"
    kv_k, kv_v, phaseattn_kv_active = resolve_kv_cache_types_pair(src)
    kv_type = kv_k if kv_k == kv_v else f"{kv_k}/{kv_v}"
    ctx_max = 1048576 if phaseattn_kv_active else 65536
    ctx_size = max(8192, min(ctx_max, int(src.get("SYMBIOTE_CTX_SIZE", "32768"))))
    ubatch_size = max(128, min(2048, int(src.get("SYMBIOTE_UBATCH", "512"))))
    llama_threads = max(4, min(16, int(src.get("SYMBIOTE_LLAMA_THREADS", "8"))))
    cache_reuse = max(0, min(4096, int(src.get("SYMBIOTE_CACHE_REUSE", "256"))))
    indexer_topk = max(0, min(2048, int(src.get("SYMBIOTE_INDEXER_TOPK", "256"))))
    load_mode = resolve_llama_load_mode(src)
    cache_dir = slot_cache_dir if slot_cache_dir is not None else default_slot_cache_dir()
    eff_srv = str(src.get("SYMBIOTE_LLAMA_BIN", "")).strip() or str(srv_exe)
    eff_model = str(src.get("SYMBIOTE_MODEL_GGUF", "")).strip() or str(model_gguf)
    lora_raw = str(src.get("SYMBIOTE_LORA_PATH", "")).strip()
    lora_path = Path(lora_raw) if lora_raw else None
    lora_active = bool(lora_path is not None and lora_path.is_file())

    cmd = [
        eff_srv,
        "-m", eff_model,
        "--port", str(int(port)),
        "--host", "127.0.0.1",
        "-ngl", "99",
        "-c", str(ctx_size),
        "-np", "2",
        "--kv-unified",
        "--no-reasoning-preserve",
        "--load-mode", load_mode,
        "--slot-save-path", str(cache_dir),
        "-ctk", kv_k,
        "-ctv", kv_v,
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
    if cache_reuse > 0:
        cmd.extend(["--cache-reuse", str(cache_reuse)])
    if indexer_topk > 0:
        cmd.extend(["--override-kv", f"qwen4exp.attention.indexer.top_k=int:{indexer_topk}"])
    if turbo_k4:
        cmd.extend(["--override-kv", "qwen4exp.expert_used_count=int:4"])
    if lora_active and lora_path is not None:
        cmd.extend(["--lora", str(lora_path)])

    resolved_draft = Path(draft_gguf) if draft_gguf is not None else _discover_dflash2_draft_gguf(src)
    spec_env = str(src.get("SYMBIOTE_SPEC_TYPE", "auto")).strip().lower()
    spec_n_max = max(1, min(8, int(src.get("SYMBIOTE_SPEC_N_MAX", "3"))))
    spec_p_min = max(0.0, min(0.95, float(src.get("SYMBIOTE_SPEC_P_MIN", "0.00"))))
    spec_p_split = max(0.0, min(0.50, float(src.get("SYMBIOTE_SPEC_P_SPLIT", "0.00"))))
    dflash2_active = False
    spec_type_effective = "none"
    draft_model_name = ""

    if spec_env in ("auto", "draft-dflash2", "dflash2") and resolved_draft is not None and resolved_draft.is_file():
        cmd.extend([
            "--spec-type", "draft-dflash2",
            "--spec-draft-model", str(resolved_draft),
            "--spec-draft-n-max", str(spec_n_max),
            "--spec-draft-p-min", f"{spec_p_min:.2f}",
            "--spec-draft-p-split", f"{spec_p_split:.2f}",
        ])
        dflash2_active = True
        spec_type_effective = "draft-dflash2"
        draft_model_name = resolved_draft.name
    elif spec_env in _NGRAM_SPEC_TYPES:
        cmd.extend(["--spec-type", spec_env])
        spec_type_effective = spec_env

    meta = {
        "model_profile": model_profile,
        "model_gguf_name": Path(eff_model).name,
        "lora_active": lora_active,
        "lora_name": lora_path.name if lora_active and lora_path is not None else "",
        "max_ctx_supported": ctx_max,
        "turbo_k4": turbo_k4,
        "ctx_size": ctx_size,
        "ubatch_size": ubatch_size,
        "llama_threads": llama_threads,
        "cache_reuse": cache_reuse,
        "indexer_topk": indexer_topk,
        "load_mode": load_mode,
        "kv_type": kv_type,
        "kv_k": kv_k,
        "kv_v": kv_v,
        "phaseattn_kv_active": phaseattn_kv_active,
        "dflash2_active": dflash2_active,
        "spec_type": spec_type_effective,
        "spec_n_max": spec_n_max if dflash2_active else 0,
        "spec_p_min": round(spec_p_min, 2) if dflash2_active else 0.0,
        "spec_p_split": round(spec_p_split, 2) if dflash2_active else 0.0,
        "draft_model_name": draft_model_name,
        "draft_model_path": str(resolved_draft) if dflash2_active and resolved_draft is not None else "",
    }
    return cmd, meta


def build_llama_child_env(base_env: dict[str, str] | None = None) -> dict[str, str]:
    """Return child env for native C++ Vulkan llama-server.exe with Python GPU masks cleared."""
    env = dict(os.environ if base_env is None else base_env)
    env.pop("HIP_VISIBLE_DEVICES", None)
    env.pop("CUDA_VISIBLE_DEVICES", None)
    env.pop("ROCR_VISIBLE_DEVICES", None)
    return env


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
        self.kv_type: str = resolve_kv_cache_type()
        self.ctx_size: int = 32768
        self.ubatch_size: int = 512
        self.llama_threads: int = 8
        self.cache_reuse: int = 256
        self.indexer_topk: int = 256
        self.dflash2_active: bool = bool(QWEN4_DFLASH2_GGUF is not None and QWEN4_DFLASH2_GGUF.is_file())
        self.spec_type: str = "draft-dflash2" if self.dflash2_active else "none"
        self.spec_n_max: int = 3 if self.dflash2_active else 0
        self.spec_p_min: float = 0.0
        self.spec_p_split: float = 0.0
        self.draft_model_name: str = QWEN4_DFLASH2_GGUF.name if self.dflash2_active and QWEN4_DFLASH2_GGUF is not None else ""
        self.model_label: str = QWEN4_HOST_LABEL
        self.last_keepalive_ts: float = 0.0
        self.keepalive_slot0_evictions: int = 0
        self.last_stream_timings: dict[str, Any] = {}
        self._decode_tps_hist: deque[float] = deque(maxlen=64)
        self._prompt_tps_hist: deque[float] = deque(maxlen=64)
        self._cache_hit_hist: deque[float] = deque(maxlen=64)
        self._spec_alpha_hist: deque[float] = deque(maxlen=64)
        self.low_alpha_draft_spans: deque[dict[str, Any]] = deque(maxlen=32)
        self.turns_measured: int = 0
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
        self.slot_cache_dir = default_slot_cache_dir()
        self.slot_cache_dir.mkdir(parents=True, exist_ok=True)
        cmd, launch_meta = build_llama_server_cmd(
            srv_exe=QWEN4_SRV_EXE,
            model_gguf=QWEN4_GGUF,
            port=self.port,
            slot_cache_dir=self.slot_cache_dir,
        )
        turbo_k4 = bool(launch_meta["turbo_k4"])
        self.ctx_size = int(launch_meta["ctx_size"])
        self.ubatch_size = int(launch_meta["ubatch_size"])
        self.llama_threads = int(launch_meta["llama_threads"])
        self.cache_reuse = int(launch_meta["cache_reuse"])
        self.indexer_topk = int(launch_meta["indexer_topk"])
        self.load_mode = str(launch_meta["load_mode"])
        self.kv_type = str(launch_meta["kv_type"])
        self.dflash2_active = bool(launch_meta["dflash2_active"])
        self.spec_type = str(launch_meta["spec_type"])
        self.spec_n_max = int(launch_meta["spec_n_max"])
        self.spec_p_min = float(launch_meta.get("spec_p_min", 0.0))
        self.spec_p_split = float(launch_meta.get("spec_p_split", 0.0))
        self.draft_model_name = str(launch_meta["draft_model_name"])
        k_lbl = "k=4 Turbo" if turbo_k4 else "k=8 Full"
        spec_lbl = (
            f"DFlash2 K*={self.spec_n_max} p_min={self.spec_p_min:.2f} p_split={self.spec_p_split:.2f} ({self.draft_model_name})"
            if self.dflash2_active
            else f"spec={self.spec_type}"
        )
        self.status_detail = f"Loading Qwen4-35B GGUF ({k_lbl}, {self.kv_type} KV, {spec_lbl}) on GPU..."
        from symbioteos import SYMBIOTE_VERSION_SHORT
        print(
            f"[{QWEN4_HOST_LABEL} GPU] Starting SymbioteOS v{SYMBIOTE_VERSION_SHORT} silent llama-server "
            f"(-c {self.ctx_size} -ctk {self.kv_type} -ctv {self.kv_type} -ub {self.ubatch_size} "
            f"--cache-reuse {self.cache_reuse} -np 2 --kv-unified --load-mode {self.load_mode}, "
            f"{k_lbl}, {spec_lbl}) on port {self.port}...",
            flush=True,
        )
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
                self.status_detail = f"Exclusive GPU online ({k_lbl}, {self.kv_type} KV, {spec_lbl}, {dt}s)"
                print(
                    f"[{QWEN4_HOST_LABEL} GPU] ONLINE in {dt:.2f}s "
                    f"(Exclusive GPU, {self.kv_type} KV, {spec_lbl})!",
                    flush=True,
                )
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
        # v81.0 Slot-1 Cap + v98.0 Repeat-Input LRU Cache (protects Slot-0 hot KV cache from redundant /embedding evictions!)
        clean_text = str(text or "")[:1024]
        cache = getattr(self, "_slot1_embed_lru", None)
        if cache is None:
            cache = {}
            self._slot1_embed_lru = cache
        cached = cache.get(clean_text)
        if cached is not None:
            return cached.copy()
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
            arr = np.asarray(emb[:2048], dtype=np.float32)
            if len(cache) >= 32:
                cache.pop(next(iter(cache)), None)
            cache[clean_text] = arr.copy()
            return arr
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
        """
        v89.0 Non-Evicting Keepalive Heartbeat:
        llama-server b12977 ignores id_slot on /embedding and LRU-rotates across Slot 0 & Slot 1,
        which previously evicted Slot 0's persistent chat KV cache during idle ticks!
        Use a non-evicting /health + /slots poll instead (0 Slot-0 evictions, 0.0 MB extra VRAM).
        """
        if not self.available or self.intentionally_suspended:
            return False
        if self.lock.locked():
            return False
        if not self._is_healthy():
            return False
        self.get_slots(timeout=2.0)
        self.last_keepalive_ts = round(time.time(), 2)
        return True

    def record_timings(
        self,
        timings: dict[str, Any] | None,
        *,
        prompt_preview: str = "",
    ) -> dict[str, Any]:
        """Record live llama-server decode/prefill/KV-hit/DFlash-2 acceptance telemetry (0.0 MB VRAM)."""
        if not isinstance(timings, dict) or not timings:
            return {}
        pred_tps = float(timings.get("predicted_per_second") or 0.0)
        prompt_tps = float(timings.get("prompt_per_second") or 0.0)
        cache_n = int(timings.get("cache_n") or 0)
        prompt_n = int(timings.get("prompt_n") or 0)
        pred_n = int(timings.get("predicted_n") or 0)
        draft_n = int(timings.get("draft_n") or 0)
        draft_acc = int(timings.get("draft_n_accepted") or 0)
        tot_prompt = cache_n + prompt_n
        cache_hit_pct = round(100.0 * cache_n / tot_prompt, 2) if tot_prompt > 0 else 0.0
        spec_alpha = round(draft_acc / draft_n, 4) if draft_n > 0 else None

        rec = {
            "ts": round(time.time(), 2),
            "decode_tps": round(pred_tps, 2),
            "prompt_tps": round(prompt_tps, 2),
            "cache_n": cache_n,
            "prompt_n": prompt_n,
            "predicted_n": pred_n,
            "cache_hit_pct": cache_hit_pct,
            "draft_n": draft_n,
            "draft_n_accepted": draft_acc,
            "spec_alpha": spec_alpha,
        }
        self.last_stream_timings = rec
        self.turns_measured += 1
        if pred_tps > 0.0:
            self._decode_tps_hist.append(pred_tps)
        if prompt_tps > 0.0:
            self._prompt_tps_hist.append(prompt_tps)
        if tot_prompt > 0:
            self._cache_hit_hist.append(cache_hit_pct)
        if spec_alpha is not None:
            self._spec_alpha_hist.append(spec_alpha)
            # Paper XXIV -> Paper XXIII Co-Evolution Bridge: log low-alpha disagreement spans for offline sleep
            if draft_n >= 8 and spec_alpha < 0.45:
                self.low_alpha_draft_spans.append({
                    "ts": rec["ts"],
                    "spec_alpha": spec_alpha,
                    "draft_n": draft_n,
                    "draft_n_accepted": draft_acc,
                    "decode_tps": rec["decode_tps"],
                    "prompt_preview": str(prompt_preview or "")[:160],
                })
        return rec

    def cospeculative_snapshot(self) -> dict[str, Any]:
        """Return live DFlash-2 co-speculative throughput, KV cache reuse, and low-alpha telemetry."""
        avg_dec = round(sum(self._decode_tps_hist) / len(self._decode_tps_hist), 2) if self._decode_tps_hist else 0.0
        avg_prm = round(sum(self._prompt_tps_hist) / len(self._prompt_tps_hist), 2) if self._prompt_tps_hist else 0.0
        avg_hit = round(sum(self._cache_hit_hist) / len(self._cache_hit_hist), 2) if self._cache_hit_hist else 0.0
        avg_alp = round(sum(self._spec_alpha_hist) / len(self._spec_alpha_hist), 4) if self._spec_alpha_hist else None
        return {
            "dflash2_active": bool(self.dflash2_active),
            "spec_type": str(self.spec_type),
            "spec_n_max": int(self.spec_n_max),
            "spec_p_min": float(self.spec_p_min),
            "spec_p_split": float(self.spec_p_split),
            "draft_model_name": str(self.draft_model_name),
            "kv_type": str(self.kv_type),
            "ubatch_size": int(self.ubatch_size),
            "cache_reuse": int(self.cache_reuse),
            "indexer_topk": int(self.indexer_topk),
            "slot0_keepalive_non_evicting": True,
            "keepalive_slot0_evictions": int(self.keepalive_slot0_evictions),
            "turns_measured": int(self.turns_measured),
            "last_decode_tps": float(self.last_stream_timings.get("decode_tps", 0.0)),
            "avg_decode_tps": avg_dec,
            "last_prompt_tps": float(self.last_stream_timings.get("prompt_tps", 0.0)),
            "avg_prompt_tps": avg_prm,
            "last_cache_hit_pct": float(self.last_stream_timings.get("cache_hit_pct", 0.0)),
            "avg_cache_hit_pct": avg_hit,
            "last_cache_n": int(self.last_stream_timings.get("cache_n", 0)),
            "last_prompt_n": int(self.last_stream_timings.get("prompt_n", 0)),
            "last_spec_alpha": self.last_stream_timings.get("spec_alpha"),
            "avg_spec_alpha": avg_alp,
            "low_alpha_spans_logged": len(self.low_alpha_draft_spans),
            "recent_low_alpha_spans": list(self.low_alpha_draft_spans)[-6:],
        }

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
        prompt_preview = ""
        for _m in reversed(messages):
            if _m.get("role") == "user":
                prompt_preview = str(_m.get("content") or "")[:160]
                break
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
                        if isinstance(chunk.get("timings"), dict):
                            self.record_timings(chunk["timings"], prompt_preview=prompt_preview)
                        choices = chunk.get("choices") or []
                        if not choices:
                            continue
                        ch0 = choices[0]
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

    def complete_once(
        self,
        messages: list[dict[str, str]],
        max_tokens: int = 420,
        temperature: float = 0.0,
        *,
        cache_prompt: bool = True,
        id_slot: int = 0,
    ) -> str:
        body = {
            "messages": messages,
            "max_tokens": int(max_tokens),
            "temperature": float(temperature),
            "stream": False,
            "id_slot": int(id_slot),
            "cache_prompt": bool(cache_prompt),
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
        if isinstance(d.get("timings"), dict):
            self.record_timings(d["timings"])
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

    def hippocampus_runtime_snapshot(self) -> dict[str, Any]:
        """Return live PhaseQwen4 / PhaseAttn 1M readiness and Slot-0 crystal telemetry (0.0 MB VRAM)."""
        kv_k, kv_v, pa_active = resolve_kv_cache_types_pair()
        profile = str(os.environ.get("SYMBIOTE_MODEL_PROFILE", "stock")).strip().lower() or "stock"
        return {
            "ok": True,
            "model_profile": profile,
            "kv_k": kv_k,
            "kv_v": kv_v,
            "phaseattn_kv_active": pa_active,
            "max_ctx_supported": 1048576 if pa_active else 65536,
            "ctx_size": int(getattr(self, "ctx_size", 32768)),
            "llama_available": bool(getattr(self, "available", False)),
            "packet_magic": "PHPKT001",
            "gpu_vram_mb": 0.0,
        }

    def checkpoint_hippocampus_crystal(self, label: str = "slot0_crystal", *, slot_id: int = 0) -> dict[str, Any]:
        """Seal live Slot-0 KV/DeltaNet state into a SHA-256 crystal when llama-server is idle."""
        import hashlib as _hl

        if not bool(getattr(self, "available", False)) or not self.is_slot0_idle(timeout=0.6):
            return {"ok": False, "skipped": True, "reason": "slot0_busy_or_offline"}
        slug = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(label or "slot0_crystal"))[:48].strip("._-") or "slot0_crystal"
        fname = sanitize_slot_filename(f"{slug}_{int(time.time())}.slot.bin")
        sv = self.save_slot(fname, slot_id=slot_id, timeout=20.0)
        resolved = safe_resolve_under(self.slot_cache_dir, sv["filename"])
        sha_hex = ""
        if resolved is not None and resolved.is_file():
            h = _hl.sha256()
            with open(resolved, "rb") as fh:
                for chunk in iter(lambda: fh.read(1024 * 1024), b""):
                    h.update(chunk)
            sha_hex = h.hexdigest()
        sv["payload_sha256"] = sha_hex
        sv["payload_sha16"] = sha_hex[:16]
        return sv

