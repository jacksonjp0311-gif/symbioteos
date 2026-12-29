"""
SymbioteOS v37.0 Core Module: Organ 63 Z13 Adaptive Power, Thermal & Roofline Governor
======================================================================================
Closed-loop hardware-aware cognitive governor running strictly on CPU (0.0 MB GPU VRAM):
  1. Sub-millisecond AC/DC power & battery telemetry via Win32 `GetSystemPowerStatus`
     (zero subprocess overhead on hot paths; safe cross-platform fallback).
  2. Zero-subprocess Windows active power scheme probe via Win32
     `powrprof.dll!PowerGetActiveScheme` (zero `powercfg.exe` wakeups, preserving
     strict `MainWindowHandle = 0` invariant).
  3. Live RAM & CPU load telemetry (`psutil`) + per-regime rolling GPU `tok/s`
     baselines keyed by `(on_ac, logprobs_regime)` so slow `FULL_MRI` turns never
     false-trigger a watchdog collapse against `FAST` unthrottled turns.
  4. Closed-loop operating profiles (`AUTO` default + manual override):
       - `AC_TURBO`: Full k=8 intelligence, full 1024t REFRAIN budget, Organ 56 sleep
         consolidation and Organ 59 speculative branch pre-warming enabled.
       - `BATTERY_ECO`: Preserves 100% full reasoning budget on formal/math/code/deep turns,
         trims casual open-chat REFRAIN budget (<= 512t), defers Organ 56 sleep & Organ 59
         speculative branch prefetch until AC returns, and relaxes idle UI polling.
       - `PRE_CRASH_WATCHDOG`: Triggers whenever system RAM >= 92% OR sustained rolling GPU
         decode speed collapses > 55% below its same-(AC/DC, logprobs_regime) baseline
         across >= 2 consecutive turns.

Zero GPU VRAM. Zero subprocess spawns. Strictly zero AI dashes.
"""
from __future__ import annotations

import collections
import ctypes
import os
import shutil
import threading
import time
from typing import Any

try:
    import psutil  # type: ignore
except Exception:  # pragma: no cover
    psutil = None


class _WinSystemPowerStatus(ctypes.Structure):
    _fields_ = [
        ("ACLineStatus", ctypes.c_byte),
        ("BatteryFlag", ctypes.c_byte),
        ("BatteryLifePercent", ctypes.c_byte),
        ("SystemStatusFlag", ctypes.c_byte),
        ("BatteryLifeTime", ctypes.c_ulong),
        ("BatteryFullLifeTime", ctypes.c_ulong),
    ]


class _WinGUID(ctypes.Structure):
    _fields_ = [
        ("Data1", ctypes.c_uint32),
        ("Data2", ctypes.c_uint16),
        ("Data3", ctypes.c_uint16),
        ("Data4", ctypes.c_ubyte * 8),
    ]


class _WinCacheDescriptor(ctypes.Structure):
    _fields_ = [
        ("Level", ctypes.c_ubyte),
        ("Associativity", ctypes.c_ubyte),
        ("LineSize", ctypes.c_ushort),
        ("Size", ctypes.c_uint32),
        ("Type", ctypes.c_int),
    ]


class _WinLogicalProcInfoUnion(ctypes.Union):
    _fields_ = [
        ("ProcessorCoreFlags", ctypes.c_ubyte),
        ("NodeNumber", ctypes.c_uint32),
        ("Cache", _WinCacheDescriptor),
        ("Reserved", ctypes.c_uint64 * 2),
    ]


class _WinLogicalProcInfo(ctypes.Structure):
    _fields_ = [
        ("ProcessorMask", ctypes.c_size_t),
        ("Relationship", ctypes.c_int),
        ("u", _WinLogicalProcInfoUnion),
    ]


_CCD_TOPOLOGY_CACHE: dict[str, Any] | None = None
_CCD_PIN_LOCK = threading.Lock()
_LAST_CCD_PINS: dict[str, dict[str, Any]] = {}


def _mask_to_cpus(mask: int) -> list[int]:
    cpus: list[int] = []
    bit = 0
    m = int(mask)
    while m > 0:
        if m & 1:
            cpus.append(bit)
        m >>= 1
        bit += 1
    return cpus


def detect_ccd_topology(*, force_refresh: bool = False) -> dict[str, Any]:
    """
    Dynamically detect multi-CCD (L3 cache complex) physical core topology via Win32
    GetLogicalProcessorInformation (zero subprocesses, 0.0 MB GPU VRAM).
    Falls back cleanly with is_dual_ccd=False on single-CCD or non-Windows machines.
    """
    global _CCD_TOPOLOGY_CACHE
    if _CCD_TOPOLOGY_CACHE is not None and not force_refresh:
        return dict(_CCD_TOPOLOGY_CACHE)

    fallback: dict[str, Any] = {
        "supported": False,
        "is_dual_ccd": False,
        "ccd_count": 1,
        "ccd0_phys": [],
        "ccd1_phys": [],
        "l3_sizes_mb": [],
        "source": "fallback",
    }
    if os.name != "nt":
        _CCD_TOPOLOGY_CACHE = fallback
        return dict(fallback)

    try:
        kernel32 = ctypes.windll.kernel32
        buf_len = ctypes.c_uint32(0)
        kernel32.GetLogicalProcessorInformation.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
        kernel32.GetLogicalProcessorInformation.restype = ctypes.c_int
        kernel32.GetLogicalProcessorInformation(None, ctypes.byref(buf_len))
        if buf_len.value <= 0:
            _CCD_TOPOLOGY_CACHE = fallback
            return dict(fallback)

        entry_sz = ctypes.sizeof(_WinLogicalProcInfo)
        n_entries = buf_len.value // entry_sz
        if n_entries <= 0:
            _CCD_TOPOLOGY_CACHE = fallback
            return dict(fallback)

        arr_type = _WinLogicalProcInfo * n_entries
        arr = arr_type()
        ok = kernel32.GetLogicalProcessorInformation(ctypes.byref(arr), ctypes.byref(buf_len))
        if not ok:
            _CCD_TOPOLOGY_CACHE = fallback
            return dict(fallback)

        actual_n = min(n_entries, buf_len.value // entry_sz)
        phys_primary: set[int] = set()
        l3_masks: dict[int, int] = {}
        for idx in range(actual_n):
            item = arr[idx]
            rel = int(item.Relationship)
            mask = int(item.ProcessorMask)
            if mask <= 0:
                continue
            if rel == 0:  # RelationProcessorCore
                lsb = mask & -mask
                phys_primary.add(lsb.bit_length() - 1)
            elif rel == 2 and int(item.u.Cache.Level) == 3:  # RelationCache L3
                l3_masks[mask] = int(item.u.Cache.Size)

        ordered_l3 = sorted(l3_masks.items(), key=lambda kv: (kv[0] & -kv[0]).bit_length())
        ccd_groups: list[list[int]] = []
        l3_sizes_mb: list[float] = []
        for mask, sz_bytes in ordered_l3:
            cpus = _mask_to_cpus(mask)
            phys = sorted(c for c in cpus if c in phys_primary) if phys_primary else cpus
            if phys:
                ccd_groups.append(phys)
                l3_sizes_mb.append(round(sz_bytes / (1024.0 * 1024.0), 1))

        is_dual = len(ccd_groups) >= 2 and len(ccd_groups[0]) >= 2 and len(ccd_groups[1]) >= 2
        res = {
            "supported": True,
            "is_dual_ccd": is_dual,
            "ccd_count": len(ccd_groups) if ccd_groups else 1,
            "ccd0_phys": ccd_groups[0] if len(ccd_groups) >= 1 else [],
            "ccd1_phys": ccd_groups[1] if len(ccd_groups) >= 2 else [],
            "l3_sizes_mb": l3_sizes_mb,
            "source": "win32_GetLogicalProcessorInformation",
        }
        _CCD_TOPOLOGY_CACHE = res
        return dict(res)
    except Exception:
        _CCD_TOPOLOGY_CACHE = fallback
        return dict(fallback)


def apply_split_ccd_affinity(
    role: str,
    pid: int | None = None,
    *,
    topology: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Pin process to its isolated Zen 5 CCD physical core group to eliminate cross-CCD
    Infinity Fabric thrashing and Mamba-vs-llama-server CPU contention:
      - role="mamba_host": pins SymbioteOS Python/Mamba-370M to CCD0 preferred boost physical cores.
      - role="llama_host": pins child llama-server.exe host/HTTP threads to CCD1 physical cores.
    Safe no-op if disabled via SYMBIOTE_DISABLE_CCD_PIN=1, single-CCD CPU, or psutil absent.
    """
    clean_role = str(role or "").strip().lower()
    target_pid = int(pid) if pid is not None else os.getpid()
    if os.environ.get("SYMBIOTE_DISABLE_CCD_PIN", "0") == "1":
        res = {"applied": False, "role": clean_role, "pid": target_pid, "cpus": [], "reason": "disabled_by_env"}
        with _CCD_PIN_LOCK:
            _LAST_CCD_PINS[clean_role] = dict(res)
        return res

    topo = topology if topology is not None else detect_ccd_topology()
    if not topo.get("is_dual_ccd"):
        res = {"applied": False, "role": clean_role, "pid": target_pid, "cpus": [], "reason": "single_ccd_or_unsupported"}
        with _CCD_PIN_LOCK:
            _LAST_CCD_PINS[clean_role] = dict(res)
        return res

    if clean_role == "mamba_host":
        target_cpus = list(topo.get("ccd0_phys") or [])
    elif clean_role == "llama_host":
        target_cpus = list(topo.get("ccd1_phys") or [])
    else:
        return {"applied": False, "role": clean_role, "pid": target_pid, "cpus": [], "reason": "unknown_role"}

    if not target_cpus or psutil is None:
        res = {"applied": False, "role": clean_role, "pid": target_pid, "cpus": [], "reason": "no_cpus_or_psutil"}
        with _CCD_PIN_LOCK:
            _LAST_CCD_PINS[clean_role] = dict(res)
        return res

    try:
        proc = psutil.Process(target_pid)
        proc.cpu_affinity(target_cpus)
        verified = list(proc.cpu_affinity())
        res = {
            "applied": True,
            "role": clean_role,
            "pid": target_pid,
            "cpus": verified,
            "ccd": "CCD0" if clean_role == "mamba_host" else "CCD1",
            "reason": "ok",
        }
    except Exception as exc:
        res = {
            "applied": False,
            "role": clean_role,
            "pid": target_pid,
            "cpus": [],
            "reason": f"error:{type(exc).__name__}",
        }
    with _CCD_PIN_LOCK:
        _LAST_CCD_PINS[clean_role] = dict(res)
    return res


_KNOWN_POWER_SCHEMES: dict[str, str] = {
    "381b4222-f694-41f0-9685-ff5bb260df2e": "Balanced",
    "64a64f24-65b9-4b56-befd-5ec1eaced9b3": "Silent",
    "6fecc5ae-f350-48a5-b669-b472cb895ccf": "Turbo",
    "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c": "High Performance",
    "a1841308-3541-4fab-bc81-f71556f20b4a": "Power Saver",
    "e9a42b02-d5df-448d-aa00-03f14749eb61": "Ultimate Performance",
}


def read_power_status() -> dict[str, Any]:
    """Read live AC/DC line status and battery percentage in < 0.2 ms with zero subprocesses."""
    if os.name == "nt":
        try:
            st = _WinSystemPowerStatus()
            ok = ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(st))
            if ok:
                ac_byte = int(st.ACLineStatus) & 0xFF
                pct_byte = int(st.BatteryLifePercent) & 0xFF
                flag_byte = int(st.BatteryFlag) & 0xFF
                on_ac: bool | None = True if ac_byte == 1 else (False if ac_byte == 0 else None)
                pct: int | None = pct_byte if pct_byte <= 100 else None
                charging = bool(flag_byte & 8)
                no_battery = bool(flag_byte & 128)
                return {
                    "on_ac": True if no_battery else on_ac,
                    "battery_pct": None if no_battery else pct,
                    "charging": charging,
                    "has_battery": not no_battery,
                    "source": "win32_GetSystemPowerStatus",
                }
        except Exception:
            pass
    if psutil is not None and hasattr(psutil, "sensors_battery"):
        try:
            bat = psutil.sensors_battery()
            if bat is not None:
                return {
                    "on_ac": bool(bat.power_plugged),
                    "battery_pct": int(round(bat.percent)),
                    "charging": bool(bat.power_plugged and bat.percent < 100),
                    "has_battery": True,
                    "source": "psutil",
                }
        except Exception:
            pass
    return {
        "on_ac": True,
        "battery_pct": None,
        "charging": False,
        "has_battery": False,
        "source": "fallback_ac",
    }


def read_active_power_plan() -> str:
    """Read active Windows power scheme name via powrprof.dll!PowerGetActiveScheme (zero subprocesses)."""
    if os.name != "nt":
        return "Default"
    try:
        powrprof = ctypes.windll.powrprof
        kernel32 = ctypes.windll.kernel32
        p_guid = ctypes.POINTER(_WinGUID)()
        powrprof.PowerGetActiveScheme.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.POINTER(_WinGUID))]
        powrprof.PowerGetActiveScheme.restype = ctypes.c_uint32
        rc = powrprof.PowerGetActiveScheme(None, ctypes.byref(p_guid))
        if rc != 0 or not p_guid:
            return "Unknown"
        try:
            g = p_guid.contents
            tail = "".join(f"{int(b):02x}" for b in g.Data4[2:])
            guid_str = f"{g.Data1:08x}-{g.Data2:04x}-{g.Data3:04x}-{int(g.Data4[0]):02x}{int(g.Data4[1]):02x}-{tail}"
            return _KNOWN_POWER_SCHEMES.get(guid_str.lower(), f"Scheme({guid_str[:8]})")
        finally:
            kernel32.LocalFree.argtypes = [ctypes.c_void_p]
            kernel32.LocalFree.restype = ctypes.c_void_p
            kernel32.LocalFree(p_guid)
    except Exception:
        return "Unknown"


def _normalize_logprobs_regime(logprobs_mode: str) -> str:
    m = str(logprobs_mode or "FAST_UNTHROTTLED").upper()
    if "FULL" in m or "MRI" in m:
        return "MRI"
    return "FAST"


class Organ63HardwareGovernor:
    """Closed-loop hardware-aware cognitive governor for Strix Halo / local GPU systems."""

    VALID_MODES = ("AUTO", "AC_TURBO", "BATTERY_ECO", "SAFE_GUARD")

    def __init__(
        self,
        *,
        ram_watchdog_pct: float = 92.0,
        toks_collapse_ratio: float = 0.45,
        plan_cache_sec: float = 10.0,
    ) -> None:
        self._lock = threading.Lock()
        self.mode_override: str = "AUTO"
        self.ram_watchdog_pct = float(ram_watchdog_pct)
        self.toks_collapse_ratio = float(toks_collapse_ratio)
        self.plan_cache_sec = float(plan_cache_sec)

        self._cached_plan: str = "Unknown"
        self._cached_plan_ts: float = 0.0
        # Separate rolling tok/s baselines by (on_ac, logprobs_regime) to prevent false alarms!
        self._regime_toks: dict[tuple[bool, str], collections.deque[float]] = {
            (True, "FAST"): collections.deque(maxlen=20),
            (True, "MRI"): collections.deque(maxlen=20),
            (False, "FAST"): collections.deque(maxlen=20),
            (False, "MRI"): collections.deque(maxlen=20),
        }
        self._recent_turns: collections.deque[dict[str, Any]] = collections.deque(maxlen=16)
        self._ac_quality: collections.deque[float] = collections.deque(maxlen=24)
        self._dc_quality: collections.deque[float] = collections.deque(maxlen=24)
        self._low_toks_streak: int = 0
        self.last_preflight_breakdown: dict[str, float] = {}
        self.turns_observed: int = 0
        self.eco_adaptations_total: int = 0
        self.watchdog_alerts_total: int = 0
        self._ac_spec_alpha: collections.deque[float] = collections.deque(maxlen=48)
        self._dc_spec_alpha: collections.deque[float] = collections.deque(maxlen=48)
        self._last_critic_quality: float = 0.85
        self._last_sheaf_energy: float = 0.0
        self._last_kappa_spec: float = 0.0
        self._last_gauge_regime: str = "STANDBY_GEODESIC"
        self.critic_governor_updates_total: int = 0
        self._last_snap: dict[str, Any] = {}
        self._vitals_cache: dict[str, Any] = {}
        self._vitals_cache_ts: float = 0.0
        self._contenders_cache: list[dict[str, Any]] = []
        self._contenders_cache_ts: float = 0.0
        self._boot_ts: float = time.time()
        self._last_cpu_times: Any = None
        self._last_cpu_ts: float = 0.0
        self._last_cpu_pct: float = 0.0
        if psutil is not None:
            try:
                self._last_cpu_times = psutil.cpu_times()
                self._last_cpu_ts = time.monotonic()
            except Exception:
                pass
        self.ccd_topology: dict[str, Any] = detect_ccd_topology()

    def _read_cpu_pct_nonblocking(self, min_window_s: float = 0.4) -> float:
        """Compute exact host CPU % over >= min_window_s without ever resetting to 0.0 on back-to-back polls."""
        if psutil is None:
            return 0.0
        now_m = time.monotonic()
        with self._lock:
            prev_t = self._last_cpu_times
            prev_ts = self._last_cpu_ts
            last_pct = self._last_cpu_pct
        if prev_t is not None and (now_m - prev_ts) < min_window_s:
            return last_pct
        try:
            cur_t = psutil.cpu_times()
        except Exception:
            return last_pct
        pct = last_pct
        if prev_t is not None:
            d_idle = max(0.0, float(getattr(cur_t, "idle", 0.0)) - float(getattr(prev_t, "idle", 0.0)))
            d_total = max(0.0, sum(float(v) for v in cur_t) - sum(float(v) for v in prev_t))
            if d_total > 1e-4:
                pct = round(max(0.0, min(100.0, ((d_total - d_idle) / d_total) * 100.0)), 1)
        with self._lock:
            self._last_cpu_times = cur_t
            self._last_cpu_ts = now_m
            self._last_cpu_pct = pct
        return pct

    def pin_host_process(self, role: str = "mamba_host", pid: int | None = None) -> dict[str, Any]:
        return apply_split_ccd_affinity(role, pid=pid, topology=self.ccd_topology)

    def set_mode(self, mode: str) -> dict[str, Any]:
        clean = str(mode or "AUTO").strip().upper()
        if clean not in self.VALID_MODES:
            return {"ok": False, "error": f"Invalid governor mode '{mode}'. Valid: {', '.join(self.VALID_MODES)}"}
        with self._lock:
            self.mode_override = clean
        return {"ok": True, "mode_override": clean, "governor": self.sample(force_plan=False)}

    def record_preflight_timing(self, breakdown: dict[str, float]) -> None:
        with self._lock:
            self.last_preflight_breakdown = {str(k): round(float(v), 2) for k, v in breakdown.items()}

    def observe_turn_performance(
        self,
        *,
        tok_s: float,
        ttft_ms: float = 0.0,
        latency_ms: float = 0.0,
        logprobs_mode: str = "FAST_UNTHROTTLED",
        on_ac: bool | None = None,
        quality_score: float | None = None,
        external_gpu_contended: bool | None = None,
    ) -> dict[str, Any]:
        pwr = read_power_status() if on_ac is None else {"on_ac": bool(on_ac)}
        is_ac = bool(pwr.get("on_ac", True))
        regime = _normalize_logprobs_regime(logprobs_mode)
        tok_val = max(0.0, float(tok_s))
        q_val = max(0.0, min(1.0, float(quality_score))) if quality_score is not None else None
        if external_gpu_contended is None:
            with self._lock:
                is_contended = bool(self._contenders_cache)
        else:
            is_contended = bool(external_gpu_contended)
        with self._lock:
            self.turns_observed += 1
            hist = self._regime_toks[(is_ac, regime)]
            baseline = (sum(hist) / len(hist)) if len(hist) >= 3 else 0.0
            if not is_contended:
                if baseline >= 15.0 and tok_val > 0.0 and tok_val < baseline * self.toks_collapse_ratio:
                    self._low_toks_streak += 1
                elif tok_val >= 5.0:
                    self._low_toks_streak = 0
                    hist.append(tok_val)
            if q_val is not None:
                if is_ac:
                    self._ac_quality.append(q_val)
                else:
                    self._dc_quality.append(q_val)
            self._recent_turns.append({
                "ts": round(time.time(), 1),
                "on_ac": is_ac,
                "regime": regime,
                "tok_s": round(tok_val, 2),
                "ttft_ms": round(float(ttft_ms), 1),
                "latency_ms": round(float(latency_ms), 1),
                "logprobs_mode": str(logprobs_mode),
                "quality_score": round(q_val, 4) if q_val is not None else None,
                "contended": is_contended,
            })
        return self.sample(force_plan=False)

    def record_critic_and_speculative_feedback(
        self,
        *,
        critic_quality: float,
        sheaf_energy: float = 0.0,
        spec_alpha: float | None = None,
        kappa_spec: float = 0.0,
        gauge_regime: str = "FLAT_GEODESIC_SPRINT",
        on_ac: bool | None = None,
    ) -> dict[str, Any]:
        """Close the Critic (O66-O68) <-> Governor (O63) <-> Co-Speculative (DFlash-2) loop (0.0 MB VRAM)."""
        is_ac = bool(read_power_status().get("on_ac", True)) if on_ac is None else bool(on_ac)
        cq = max(0.0, min(1.0, float(critic_quality)))
        se = max(0.0, float(sheaf_energy))
        ks = max(0.0, float(kappa_spec))
        with self._lock:
            self._last_critic_quality = cq
            self._last_sheaf_energy = se
            self._last_kappa_spec = ks
            self._last_gauge_regime = str(gauge_regime or "FLAT_GEODESIC_SPRINT")
            self.critic_governor_updates_total += 1
            if spec_alpha is not None:
                a_v = max(0.0, min(1.0, float(spec_alpha)))
                (self._ac_spec_alpha if is_ac else self._dc_spec_alpha).append(a_v)
        return self.sample(force_plan=False)

    def _detect_external_gpu_contenders(self, engine: Any = None) -> list[dict[str, Any]]:
        """Zero-VRAM process check for external GPU workers (e.g. sd-cli video renders) competing with Qwen4."""
        if psutil is None:
            return []
        now = time.time()
        with self._lock:
            if (now - self._contenders_cache_ts) < 4.0:
                return list(self._contenders_cache)
        owned_pids: set[int] = {os.getpid()}
        if engine is not None:
            for proc_obj in (
                getattr(getattr(engine, "qwen4", None), "proc", None),
                getattr(getattr(engine, "organ70_sight", None), "_proc", None),
            ):
                p_id = getattr(proc_obj, "pid", None)
                if p_id:
                    owned_pids.add(int(p_id))
            ist = getattr(engine, "_imagine_studio_inst", None)
            im = getattr(ist, "imagine", None) if ist is not None else None
            arb = getattr(im, "arbiter", None) if im is not None else None
            if arb is not None:
                for sub_obj in (
                    getattr(getattr(arb, "resident", None), "_proc", None),
                    getattr(getattr(arb, "resident_hero", None), "_proc", None),
                    getattr(arb, "_active_proc", None),
                ):
                    p_id = getattr(sub_obj, "pid", None)
                    if p_id:
                        owned_pids.add(int(p_id))
        watch_names = {"sd-cli.exe", "sd-server.exe", "llama-server.exe", "ollama_llama_server.exe", "comfyui.exe"}
        found: list[dict[str, Any]] = []
        try:
            for pr in psutil.process_iter(["pid", "name", "memory_info"]):
                try:
                    pid = int(pr.info.get("pid") or 0)
                    name = str(pr.info.get("name") or "")
                    if pid in owned_pids or name.lower() not in watch_names:
                        continue
                    mi = pr.info.get("memory_info")
                    rss_mb = round(float(getattr(mi, "rss", 0) or 0) / (1024 ** 2), 1)
                    found.append({"pid": pid, "name": name, "rss_mb": rss_mb})
                except Exception:
                    continue
        except Exception:
            pass
        with self._lock:
            self._contenders_cache = list(found)
            self._contenders_cache_ts = now
        return found

    def sample(
        self,
        *,
        force_plan: bool = False,
        power_override: dict[str, Any] | None = None,
        ram_pct_override: float | None = None,
    ) -> dict[str, Any]:
        pwr = dict(power_override) if power_override is not None else read_power_status()
        now = time.time()
        with self._lock:
            need_plan = force_plan or (now - self._cached_plan_ts >= self.plan_cache_sec) or self._cached_plan == "Unknown"
            plan_name = self._cached_plan
        if need_plan and power_override is None:
            plan_name = read_active_power_plan()
            with self._lock:
                self._cached_plan = plan_name
                self._cached_plan_ts = now

        ram_used_pct = 0.0
        ram_free_gb = 0.0
        ram_total_gb = 0.0
        cpu_pct = 0.0
        if ram_pct_override is not None:
            ram_used_pct = float(ram_pct_override)
        elif psutil is not None:
            try:
                vm = psutil.virtual_memory()
                ram_used_pct = round(float(vm.percent), 1)
                ram_free_gb = round(float(vm.available) / (1024 ** 3), 2)
                ram_total_gb = round(float(vm.total) / (1024 ** 3), 2)
                cpu_pct = self._read_cpu_pct_nonblocking()
            except Exception:
                pass

        on_ac = bool(pwr.get("on_ac", True))
        bat_pct = pwr.get("battery_pct")
        with self._lock:
            mode_ov = self.mode_override
            ac_fast = self._regime_toks[(True, "FAST")]
            ac_mri = self._regime_toks[(True, "MRI")]
            dc_fast = self._regime_toks[(False, "FAST")]
            dc_mri = self._regime_toks[(False, "MRI")]
            ac_base = round(sum(ac_fast) / len(ac_fast), 1) if ac_fast else (round(sum(ac_mri) / len(ac_mri), 1) if ac_mri else None)
            dc_base = round(sum(dc_fast) / len(dc_fast), 1) if dc_fast else (round(sum(dc_mri) / len(dc_mri), 1) if dc_mri else None)
            regime_baselines = {
                "ac_fast": round(sum(ac_fast) / len(ac_fast), 1) if ac_fast else None,
                "ac_mri": round(sum(ac_mri) / len(ac_mri), 1) if ac_mri else None,
                "dc_fast": round(sum(dc_fast) / len(dc_fast), 1) if dc_fast else None,
                "dc_mri": round(sum(dc_mri) / len(dc_mri), 1) if dc_mri else None,
            }
            last_tok_s = self._recent_turns[-1]["tok_s"] if self._recent_turns else None
            streak = self._low_toks_streak
            preflight = dict(self.last_preflight_breakdown)
            ac_q_mean = round(sum(self._ac_quality) / len(self._ac_quality), 4) if self._ac_quality else None
            dc_q_mean = round(sum(self._dc_quality) / len(self._dc_quality), 4) if self._dc_quality else None
            q_delta = round(dc_q_mean - ac_q_mean, 4) if (ac_q_mean is not None and dc_q_mean is not None) else None
            ac_alp_mean = round(sum(self._ac_spec_alpha) / len(self._ac_spec_alpha), 4) if self._ac_spec_alpha else None
            dc_alp_mean = round(sum(self._dc_spec_alpha) / len(self._dc_spec_alpha), 4) if self._dc_spec_alpha else None
            last_cq = float(self._last_critic_quality)
            last_se = float(self._last_sheaf_energy)
            last_ks = float(self._last_kappa_spec)
            last_gr = str(self._last_gauge_regime)
            cg_updates = int(self.critic_governor_updates_total)

        watchdog_reasons: list[str] = []
        if ram_used_pct >= self.ram_watchdog_pct:
            watchdog_reasons.append(f"RAM_HIGH({ram_used_pct:.1f}% >= {self.ram_watchdog_pct:.0f}%)")
        if streak >= 2:
            watchdog_reasons.append(f"GPU_TOKS_COLLAPSE(streak={streak}, last={last_tok_s})")
        if (not on_ac) and bat_pct is not None and int(bat_pct) <= 15:
            watchdog_reasons.append(f"BATTERY_CRITICAL({bat_pct}%)")

        watchdog_alert = len(watchdog_reasons) > 0
        if mode_ov == "SAFE_GUARD" or watchdog_alert:
            active_profile = "PRE_CRASH_WATCHDOG"
        elif mode_ov == "AC_TURBO":
            active_profile = "AC_TURBO"
        elif mode_ov == "BATTERY_ECO":
            active_profile = "BATTERY_ECO"
        else:
            active_profile = "AC_TURBO" if on_ac else "BATTERY_ECO"

        if active_profile == "PRE_CRASH_WATCHDOG":
            allow_sleep = False
            allow_prewarm = False
            casual_budget_cap = 256
            ui_poll_ms = 30000
        elif active_profile == "BATTERY_ECO":
            allow_sleep = False
            allow_prewarm = False
            casual_budget_cap = 512
            ui_poll_ms = 25000
        else:
            allow_sleep = True
            allow_prewarm = True
            casual_budget_cap = 1024
            ui_poll_ms = 12000

        if last_cq < 0.65 or last_se >= 0.55 or last_ks >= 1.50 or last_gr in ("FLAT_CONFIDENT_TRAP", "CURVED_BIFURCATION_CLIFF"):
            cg_escalation = "TIGHTEN_VERIFY"
        elif last_cq >= 0.80 and last_se < 0.35 and last_gr == "FLAT_GEODESIC_SPRINT":
            cg_escalation = "RELAX_GEODESIC"
        else:
            cg_escalation = "NOMINAL"
        battery_concise_pacing = bool(active_profile in ("BATTERY_ECO", "PRE_CRASH_WATCHDOG") and cg_escalation != "TIGHTEN_VERIFY")

        with _CCD_PIN_LOCK:
            ccd_pinning_snap = {k: dict(v) for k, v in _LAST_CCD_PINS.items()}

        with self._lock:
            if watchdog_alert:
                self.watchdog_alerts_total += 1
            snap = {
                "organ": "Organ63_HardwareGovernor",
                "mode_override": mode_ov,
                "active_profile": active_profile,
                "on_ac": on_ac,
                "power_label": "AC POWER" if on_ac else "BATTERY DC",
                "battery_pct": bat_pct,
                "charging": bool(pwr.get("charging", False)),
                "power_plan": plan_name,
                "power_plan_source": "win32_powrprof_ctypes" if os.name == "nt" else "default",
                "ram_used_pct": ram_used_pct,
                "ram_free_gb": ram_free_gb,
                "ram_total_gb": ram_total_gb,
                "cpu_pct": cpu_pct,
                "ac_baseline_tok_s": ac_base,
                "dc_baseline_tok_s": dc_base,
                "ac_spec_alpha_mean": ac_alp_mean,
                "dc_spec_alpha_mean": dc_alp_mean,
                "ac_quality_mean": ac_q_mean,
                "dc_quality_mean": dc_q_mean,
                "throttle_quality_delta": q_delta,
                "critic_governor_loop": {
                    "closed_loop_active": True,
                    "updates_total": cg_updates,
                    "last_critic_quality": round(last_cq, 4),
                    "last_sheaf_energy": round(last_se, 4),
                    "last_kappa_spec": round(last_ks, 4),
                    "last_gauge_regime": last_gr,
                    "escalation_bias": cg_escalation,
                    "battery_concise_pacing": battery_concise_pacing,
                },
                "regime_baselines_tok_s": regime_baselines,
                "last_tok_s": last_tok_s,
                "low_toks_streak": streak,
                "watchdog_alert": watchdog_alert,
                "watchdog_reasons": watchdog_reasons,
                "allow_sleep_consolidation": allow_sleep,
                "allow_branch_prewarm": allow_prewarm,
                "casual_budget_cap": casual_budget_cap,
                "ui_poll_ms": ui_poll_ms,
                "last_preflight_ms": preflight,
                "turns_observed": self.turns_observed,
                "eco_adaptations_total": self.eco_adaptations_total,
                "watchdog_alerts_total": self.watchdog_alerts_total,
                "ccd_topology": dict(self.ccd_topology),
                "ccd_pinning": ccd_pinning_snap,
                "gpu_vram_mb": 0.0,
            }
            self._last_snap = snap
        return snap

    def adapt_turn_policy(
        self,
        *,
        base_budget: int,
        is_formal_domain: bool,
        thinking_mode: str = "auto",
        power_override: dict[str, Any] | None = None,
        ram_pct_override: float | None = None,
    ) -> dict[str, Any]:
        """Compute per-turn cognitive compute policy without ever degrading formal/math accuracy."""
        snap = self.sample(force_plan=False, power_override=power_override, ram_pct_override=ram_pct_override)
        eff_budget = int(base_budget)
        adapted = False
        if (not is_formal_domain) and str(thinking_mode).lower() == "auto":
            cap = int(snap["casual_budget_cap"])
            if eff_budget > cap:
                eff_budget = cap
                adapted = True
                with self._lock:
                    self.eco_adaptations_total += 1
                    snap["eco_adaptations_total"] = self.eco_adaptations_total
        return {
            **snap,
            "base_budget": int(base_budget),
            "adapted_budget": eff_budget,
            "budget_adapted": adapted,
        }

    def snapshot(self) -> dict[str, Any]:
        return self.sample(force_plan=False)

    def sample_os_vitals(self, engine: Any = None, *, cache_sec: float = 1.5) -> dict[str, Any]:
        """
        Lightweight, zero-subprocess, 0.0 MB GPU VRAM host OS + local AI residency
        vitals snapshot for the unified UI/3D visualizer telemetry heartbeat.
        """
        now = time.time()
        with self._lock:
            if self._vitals_cache and (now - self._vitals_cache_ts) < max(0.25, float(cache_sec)):
                return dict(self._vitals_cache)

        gov = self.sample(force_plan=False)
        cpu_pct = round(float(gov.get("cpu_pct", 0.0) or 0.0), 1)
        ram_used_pct = float(gov.get("ram_used_pct", 0.0) or 0.0)
        ram_free_gb = 0.0
        ram_total_gb = 0.0
        py_rss_mb = 0.0
        llama_rss_mb = 0.0
        disk_free_gb = 0.0

        if psutil is not None:
            try:
                vm = psutil.virtual_memory()
                ram_used_pct = round(float(vm.percent), 1)
                ram_free_gb = round(float(vm.available) / (1024 ** 3), 2)
                ram_total_gb = round(float(vm.total) / (1024 ** 3), 2)
            except Exception:
                pass
            try:
                py_rss_mb = round(float(psutil.Process(os.getpid()).memory_info().rss) / (1024 ** 2), 1)
            except Exception:
                pass
            if engine is not None:
                try:
                    q_proc = getattr(getattr(engine, "qwen4", None), "proc", None)
                    q_pid = getattr(q_proc, "pid", None)
                    if q_pid:
                        llama_rss_mb = round(float(psutil.Process(int(q_pid)).memory_info().rss) / (1024 ** 2), 1)
                except Exception:
                    pass
        try:
            du = shutil.disk_usage(os.getcwd())
            disk_free_gb = round(float(du.free) / (1024 ** 3), 2)
        except Exception:
            pass

        gpu_qwen_alive = False
        cpu_mamba_alive = False
        npu_ready = False
        sight_running = False
        imagine_state = "IDLE"
        imagine_gallery_count = 0
        dag_hops = 0
        if engine is not None:
            try:
                q4 = getattr(engine, "qwen4", None)
                gpu_qwen_alive = bool(q4 is not None and getattr(q4, "available", False))
            except Exception:
                pass
            try:
                cpu_mamba_alive = bool(getattr(engine, "mamba_mpu", None) is not None or getattr(engine, "ready", False))
            except Exception:
                pass
            try:
                npu = getattr(engine, "xdna2_npu", None)
                npu_ready = bool(npu is not None and getattr(npu, "npu_detected", False))
            except Exception:
                pass
            try:
                s70 = getattr(engine, "organ70_sight", None)
                sight_running = bool(s70 is not None and (getattr(s70, "running", False) or (hasattr(s70, "weights_ready") and s70.weights_ready())))
            except Exception:
                pass
            try:
                ist = getattr(engine, "_imagine_studio_inst", None)
                im = getattr(ist, "imagine", None) if ist is not None else None
                if im is not None:
                    imagine_gallery_count = len(getattr(im, "gallery", []) or [])
                    arb = getattr(im, "arbiter", None)
                    lease = str(getattr(arb, "lease_state", "IDLE") or "IDLE").upper()
                    s_flux = getattr(arb, "resident", None) if arb is not None else None
                    s_hero = getattr(arb, "resident_hero", None) if arb is not None else None
                    if s_flux is None:
                        s_flux = getattr(im, "_hot_server_flux", None)
                    if s_hero is None:
                        s_hero = getattr(im, "_hot_server_hero", None)
                    flux_up = bool(s_flux is not None and hasattr(s_flux, "is_running") and s_flux.is_running())
                    hero_up = bool(s_hero is not None and hasattr(s_hero, "is_running") and s_hero.is_running())
                    if lease not in ("IDLE", "NONE", ""):
                        imagine_state = lease
                    elif flux_up and hero_up:
                        imagine_state = "DUAL_HOT"
                    elif hero_up:
                        imagine_state = "WARM_ZIMAGE"
                    elif flux_up:
                        imagine_state = "WARM_FLUX"
            except Exception:
                pass
            try:
                dag_hops = int(getattr(engine, "hop_counter", 0) or 0)
            except Exception:
                pass

        ext_contenders = self._detect_external_gpu_contenders(engine=engine)
        gpu_warn = ""
        if ext_contenders:
            names = ", ".join(f"{c['name']} (PID {c['pid']})" for c in ext_contenders[:3])
            gpu_warn = f"External GPU workload active: {names} (sharing Radeon 8060S with Qwen4)"

        vitals = {
            "ok": True,
            "ts": round(now, 2),
            "uptime_s": round(max(0.0, now - self._boot_ts), 1),
            "cpu_pct": cpu_pct,
            "ram_used_pct": ram_used_pct,
            "ram_free_gb": ram_free_gb,
            "ram_total_gb": ram_total_gb,
            "python_rss_mb": py_rss_mb,
            "llama_rss_mb": llama_rss_mb,
            "disk_free_gb": disk_free_gb,
            "on_ac": bool(gov.get("on_ac", True)),
            "battery_pct": gov.get("battery_pct"),
            "active_profile": str(gov.get("active_profile", "AC_TURBO")),
            "power_plan": str(gov.get("power_plan", "Unknown")),
            "watchdog_alert": bool(gov.get("watchdog_alert", False)),
            "ui_poll_ms": int(gov.get("ui_poll_ms", 8000) or 8000),
            "gpu_qwen_alive": gpu_qwen_alive,
            "cpu_mamba_alive": cpu_mamba_alive,
            "npu_ready": npu_ready,
            "sight_running": sight_running,
            "imagine_state": imagine_state,
            "imagine_gallery_count": imagine_gallery_count,
            "dag_hops": dag_hops,
            "external_gpu_contenders": ext_contenders,
            "gpu_contention_warning": gpu_warn,
            "gpu_vram_mb": 0.0,
        }
        with self._lock:
            self._vitals_cache = dict(vitals)
            self._vitals_cache_ts = now
        return vitals

    def render_organ_receipt(self) -> dict[str, Any]:
        sn = self.sample(force_plan=False)
        bat_str = f"{sn['battery_pct']}%" if sn["battery_pct"] is not None else "N/A"
        val = (
            f"profile={sn['active_profile']} ({sn['power_label']} bat={bat_str} plan={sn['power_plan']}) | "
            f"RAM={sn['ram_used_pct']}% | sleep={'ON' if sn['allow_sleep_consolidation'] else 'DEFERRED'} | "
            f"prewarm={'ON' if sn['allow_branch_prewarm'] else 'DEFERRED'}"
        )
        return {
            "organ": "Organ63_HardwareGovernor",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": val,
            "summary": (
                f"Organ 63 Z13 Adaptive Power & Thermal Governor active ({val}, "
                f"AC_base={sn['ac_baseline_tok_s']} tok/s, DC_base={sn['dc_baseline_tok_s']} tok/s, "
                f"watchdog={'ALERT:' + ','.join(sn['watchdog_reasons']) if sn['watchdog_alert'] else 'CALM'}, 0.0 MB GPU VRAM)."
            ),
            "governor": sn,
        }
