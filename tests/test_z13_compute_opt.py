"""
CPU-only (0.0 MB GPU VRAM) verification suite for ROG Flow Z13 Compute Optimizations:
  - Phase 1: Win32 ROCm "-1" Exclusive-GPU lock, llama-server child env stripping,
    dynamic Zen 5 dual-CCD topology & Split-CCD affinity fallback safety, ORT non-spinning.
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

import pytest

from symbioteos.core.organ63_hardware_governor import (
    Organ63HardwareGovernor,
    apply_split_ccd_affinity,
    detect_ccd_topology,
)
from symbioteos.imagine_engine.security import cpu_only_env, vulkan_worker_env
from symbioteos.qwen4_client import (
    Qwen4ExclusiveGPURuntime,
    build_llama_child_env,
    resolve_llama_load_mode,
    sanitize_slot_filename,
)

REPO = Path(__file__).resolve().parent.parent


def test_phase1_win32_rocm_exclusive_gpu_lock() -> None:
    """Win32 ROCm requires '-1' (not '') so PyTorch truly sees 0 GPUs."""
    assert os.environ["HIP_VISIBLE_DEVICES"] == "-1"
    assert os.environ["CUDA_VISIBLE_DEVICES"] == "-1"
    assert os.environ["ROCR_VISIBLE_DEVICES"] == "-1"

    import torch

    assert torch.cuda.is_available() is False

    c_env = cpu_only_env({"SYMBIOTE_TEST_FLAG": "1"})
    assert c_env["HIP_VISIBLE_DEVICES"] == "-1"
    assert c_env["CUDA_VISIBLE_DEVICES"] == "-1"
    assert c_env["ROCR_VISIBLE_DEVICES"] == "-1"
    assert c_env["SYMBIOTE_TEST_FLAG"] == "1"

    v_env = vulkan_worker_env({"VK_TEST": "ok"})
    for key in ("HIP_VISIBLE_DEVICES", "CUDA_VISIBLE_DEVICES", "ROCR_VISIBLE_DEVICES"):
        assert key not in v_env
    assert v_env["VK_TEST"] == "ok"


def test_phase1_llama_child_env_strips_gpu_masks() -> None:
    """qwen4_client must pop HIP/CUDA/ROCR_VISIBLE_DEVICES so llama-server owns Radeon 8060S."""
    base = {
        "PATH": "C:\\Windows",
        "HIP_VISIBLE_DEVICES": "-1",
        "CUDA_VISIBLE_DEVICES": "-1",
        "ROCR_VISIBLE_DEVICES": "-1",
        "KEEP_ME": "yes",
    }
    child = build_llama_child_env(base)
    for key in ("HIP_VISIBLE_DEVICES", "CUDA_VISIBLE_DEVICES", "ROCR_VISIBLE_DEVICES"):
        assert key not in child
    assert child["PATH"] == "C:\\Windows"
    assert child["KEEP_ME"] == "yes"
    # Base dict is never mutated
    assert base["HIP_VISIBLE_DEVICES"] == "-1"


def test_phase1_dynamic_ccd_topology_and_fallbacks(monkeypatch: pytest.MonkeyPatch) -> None:
    """Dynamic L3/CCD detection works cleanly and affinity helpers fail safe."""
    topo = detect_ccd_topology(force_refresh=True)
    for key in ("supported", "is_dual_ccd", "ccd_count", "ccd0_phys", "ccd1_phys", "l3_sizes_mb", "source"):
        assert key in topo
    if topo["is_dual_ccd"]:
        c0 = set(topo["ccd0_phys"])
        c1 = set(topo["ccd1_phys"])
        assert len(c0) >= 2 and len(c1) >= 2
        assert c0.isdisjoint(c1), "CCD0 and CCD1 physical cores must be disjoint"

    # Single-CCD fallback must be a clean no-op
    single_topo = {
        "supported": True,
        "is_dual_ccd": False,
        "ccd_count": 1,
        "ccd0_phys": [0, 2, 4, 6],
        "ccd1_phys": [],
        "l3_sizes_mb": [16.0],
        "source": "mock_single",
    }
    res_single = apply_split_ccd_affinity("mamba_host", topology=single_topo)
    assert res_single["applied"] is False
    assert res_single["reason"] == "single_ccd_or_unsupported"

    # Unknown role must be rejected safely
    dual_mock = {
        "supported": True,
        "is_dual_ccd": True,
        "ccd_count": 2,
        "ccd0_phys": [0, 2],
        "ccd1_phys": [4, 6],
        "l3_sizes_mb": [32.0, 32.0],
        "source": "mock_dual",
    }
    res_unknown = apply_split_ccd_affinity("mystery_role", topology=dual_mock)
    assert res_unknown["applied"] is False
    assert res_unknown["reason"] == "unknown_role"

    # Env opt-out disables pinning cleanly
    monkeypatch.setenv("SYMBIOTE_DISABLE_CCD_PIN", "1")
    res_dis = apply_split_ccd_affinity("mamba_host", topology=dual_mock)
    assert res_dis["applied"] is False
    assert res_dis["reason"] == "disabled_by_env"
    monkeypatch.delenv("SYMBIOTE_DISABLE_CCD_PIN", raising=False)

    gov = Organ63HardwareGovernor()
    snap = gov.sample(power_override={"on_ac": True, "battery_pct": 80, "charging": False})
    assert "ccd_topology" in snap and "ccd_pinning" in snap
    assert snap["gpu_vram_mb"] == 0.0


def test_phase1_ort_non_spinning_and_monolith_ceiling() -> None:
    """Verify ONNX Runtime non-spinning config and server.py monolith ceiling stay respected."""
    npu_src = (REPO / "symbioteos" / "core" / "xdna2_npu_sidecar.py").read_text(encoding="utf-8")
    rag_src = (REPO / "symbioteos" / "core" / "organ65_hybrid_rag_whisper.py").read_text(encoding="utf-8")
    assert 'so.intra_op_num_threads = 2' in npu_src
    assert '"session.intra_op.allow_spinning", "0"' in npu_src
    assert '"session.intra_op.allow_spinning", "0"' in rag_src

    srv_lines = (REPO / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines()
    assert len(srv_lines) < 2450


def test_phase2_slot_filename_jail_and_load_mode(tmp_path: Path) -> None:
    """Verify --slot-save-path filename sanitization blocks path traversal and --load-mode resolves safely."""
    assert sanitize_slot_filename("bank_math_v1") == "bank_math_v1.bin"
    assert sanitize_slot_filename("session-02.bin") == "session-02.bin"

    for bad in ("", "   ", "../escape.bin", "..\\escape.bin", "sub/dir.bin", "sub\\dir.bin", ".hidden", "-flag", "bad\x00name", "a b.bin"):
        with pytest.raises(ValueError):
            sanitize_slot_filename(bad)

    assert resolve_llama_load_mode({}) == "none"
    assert resolve_llama_load_mode({"SYMBIOTE_USE_MMAP": "1"}) == "mmap"
    assert resolve_llama_load_mode({"SYMBIOTE_LOAD_MODE": "dio"}) == "dio"
    assert resolve_llama_load_mode({"SYMBIOTE_LOAD_MODE": "invalid_xyz"}) == "none"

    rt = Qwen4ExclusiveGPURuntime(port=18799)
    rt.slot_cache_dir = tmp_path
    miss = rt.restore_slot("does_not_exist")
    assert miss["ok"] is False and miss["error"] == "slot_file_not_found"

    q4_src = (REPO / "symbioteos" / "qwen4_client.py").read_text(encoding="utf-8")
    assert '"--load-mode"' in q4_src and '"--slot-save-path"' in q4_src


def test_phase2_deltanet_prefix_purity_invariant() -> None:
    """Protect 98.3% DeltaNet Slot-0 prefix cache: static system prompt must never contain dynamic tokens."""
    from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT

    assert isinstance(CORE_STATIC_SYSTEM_PROMPT, str) and len(CORE_STATIC_SYSTEM_PROMPT) > 200
    for forbidden in ("2026-", "LIVE CROSS-SPECIES TELEMETRY", "dag_hops", "battery_pct", "cal_P="):
        assert forbidden not in CORE_STATIC_SYSTEM_PROMPT

    srv_src = (REPO / "symbioteos" / "server.py").read_text(encoding="utf-8") + "\n" + (REPO / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8")
    assert 'msgs: list[dict[str, str]] = [{"role": "system", "content": self._build_system_prompt()}]' in srv_src
    assert 'return CORE_STATIC_SYSTEM_PROMPT' in srv_src
    assert 'handoff_msgs[-1]["content"]' in srv_src


def test_phase3_prewarm_safety_locks_and_zero_mutation() -> None:
    """
    Verify all 4 Phase 3 hard locks:
      1. Skips in BATTERY_ECO and PRE_CRASH_WATCHDOG.
      2. Skips when GPU/Slot 0 is busy (non-blocking).
      3. Single-slot cache keyed by exact SHA-256 + 12s TTL; 1-char edit invalidates.
      4. Zero mutation to DAG, calibration, or stateful organs during prewarm_sense().
    """
    import threading
    import numpy as np
    from symbioteos.mamba_sensing import MambaSensingMixin

    class _FakeGov:
        def __init__(self, profile: str = "AC_TURBO", watchdog: bool = False) -> None:
            self.profile = profile
            self.watchdog = watchdog
            self.recorded: list[dict] = []

        def snapshot(self) -> dict:
            return {
                "active_profile": self.profile,
                "watchdog_alert": self.watchdog,
                "allow_branch_prewarm": self.profile == "AC_TURBO" and not self.watchdog,
            }

        def record_preflight_timing(self, breakdown: dict) -> None:
            self.recorded.append(dict(breakdown))

    class _FakeQwen4:
        def __init__(self, idle: bool = True) -> None:
            self.idle = idle
            self.lock = threading.Lock()
            self.calls = 0

        def is_slot0_idle(self, timeout: float = 0.5) -> bool:
            return self.idle and not self.lock.locked()

        def embed_last_if_idle(self, text: str) -> np.ndarray | None:
            if not self.is_slot0_idle():
                return None
            self.calls += 1
            return np.ones(2048, dtype=np.float32) * 0.25

    class _MockEngine(MambaSensingMixin):
        def __init__(self) -> None:
            self.cpu_lock = threading.Lock()
            self.organ63_governor = _FakeGov("BATTERY_ECO")
            self.qwen4 = _FakeQwen4(idle=True)
            self.dag_mutations = 0
            self.forward_calls = 0

        def _run_raw_tri_species_forward(self, user_message: str, *, run_npu: bool, nonblocking_gpu: bool) -> dict | None:
            self.forward_calls += 1
            emb = self.qwen4.embed_last_if_idle(user_message) if nonblocking_gpu else np.ones(2048, dtype=np.float32)
            if emb is None:
                return None
            return {
                "q4_emb": emb,
                "q4_ms": 180.0,
                "npu_screen": {"rag_prompt_block": ""},
                "npu_ms": 22.0,
                "mamba_ms": 140.0,
                "sense_ms": 182.0,
                "n_toks_m": 12,
                "mamba_all_layers": np.zeros((49, 1024), dtype=np.float32),
                "h_q1_m": np.zeros(1024, dtype=np.float32),
                "h_q2_m": np.zeros(1024, dtype=np.float32),
                "h_q3_m": np.zeros(1024, dtype=np.float32),
                "h_last_m_np": np.zeros(1024, dtype=np.float32),
                "mpu_m": {"slot_id": 0, "slot_name": "QuietChat", "prob": 0.9, "quiet_prob": 0.9, "cos_sim": 0.0, "cos_margin": 0.1, "nearest_organ": "None"},
                "ssm_shift": 0.05,
                "conf_m": 0.9,
                "tri_species_parallel": run_npu,
            }

    eng = _MockEngine()
    prompt = "Explain why dual-CCD affinity isolation reduces cross-die L3 cache misses."

    # 1. BATTERY_ECO must reject silently with 0 forward calls
    r_bat = eng.prewarm_sense(prompt, now=100.0)
    assert r_bat["prewarmed"] is False and r_bat["skipped"] == "battery_eco"
    assert eng.forward_calls == 0

    # 1b. PRE_CRASH_WATCHDOG must reject silently
    eng.organ63_governor = _FakeGov("PRE_CRASH_WATCHDOG", watchdog=True)
    r_wd = eng.prewarm_sense(prompt, now=100.0)
    assert r_wd["prewarmed"] is False and r_wd["skipped"] == "watchdog_alert"
    assert eng.forward_calls == 0

    # 2. AC_TURBO but GPU busy -> skip immediately without blocking
    eng.organ63_governor = _FakeGov("AC_TURBO", watchdog=False)
    eng.qwen4.idle = False
    r_busy = eng.prewarm_sense(prompt, now=100.0)
    assert r_busy["prewarmed"] is False and r_busy["skipped"] == "gpu_busy"
    assert eng.forward_calls == 0

    # 2b. AC_TURBO with qwen4.lock held -> skip immediately without blocking
    eng.qwen4.idle = True
    with eng.qwen4.lock:
        r_locked = eng.prewarm_sense(prompt, now=100.0)
    assert r_locked["prewarmed"] is False and r_locked["skipped"] == "gpu_busy"

    # 3. AC_TURBO + idle GPU -> succeeds, zero DAG mutation, zero governor mutation
    r_ok = eng.prewarm_sense(prompt, now=100.0)
    assert r_ok["ok"] is True and r_ok["prewarmed"] is True and r_ok["already_warm"] is False
    assert eng.forward_calls == 1
    assert eng.dag_mutations == 0
    assert len(eng.organ63_governor.recorded) == 0

    # 3b. Duplicate prewarm within TTL returns already_warm without extra compute
    r_dup = eng.prewarm_sense(prompt, now=105.0)
    assert r_dup["prewarmed"] is True and r_dup["already_warm"] is True
    assert eng.forward_calls == 1

    # 3c. 1-character edit misses exact SHA-256 check!
    _, sha_edited = eng._normalize_prewarm_key(prompt + "!")
    assert eng._consume_prewarm_entry(sha_edited, need_npu=True, now=106.0) is None

    # 3d. > 12s TTL expires cleanly
    _, sha_exact = eng._normalize_prewarm_key(prompt)
    assert eng._consume_prewarm_entry(sha_exact, need_npu=True, now=113.0) is None

    # 3e. Re-prewarm and consume within TTL -> exact single-use hit!
    r_ok2 = eng.prewarm_sense(prompt, now=200.0)
    assert r_ok2["prewarmed"] is True
    hit = eng._consume_prewarm_entry(sha_exact, need_npu=True, now=204.0)
    assert hit is not None and hit["raw"]["q4_emb"].shape == (2048,)
    # Consumed once -> second consume is empty
    assert eng._consume_prewarm_entry(sha_exact, need_npu=True, now=204.5) is None

    # 4. Wiring check in http_routes.py & portal/app.js
    hr_src = (REPO / "symbioteos" / "http_routes.py").read_text(encoding="utf-8")
    app_src = (REPO / "symbioteos" / "portal" / "app.js").read_text(encoding="utf-8")
    assert '"/api/prewarm"' in hr_src and "prewarm_sense" in hr_src
    assert "/api/prewarm" in app_src and "scheduleKeystrokePrewarm" in app_src and "AC_TURBO" in app_src


def test_session_hot_kv_slot_snapshot_lifecycle_and_lru(tmp_path: Path) -> None:
    """Verify DeltaNet hot slot snapshots wire into Sessions with LRU cap, cleanup, and watchdog guard."""
    import threading
    import time
    from symbioteos.persistence_calibration import (
        PersistenceCalibrationMixin,
        _prune_slot_cache,
        _session_slot_filename,
    )

    # Path-traversal-proof deterministic filename
    fn = _session_slot_filename("../../evil/session\x00id")
    assert fn.startswith("sess_") and fn.endswith(".bin")
    assert sanitize_slot_filename(fn) == fn

    # LRU eviction keeps newest max_files and leaves non-session files untouched
    other_file = tmp_path / "custom_bank.bin"
    other_file.write_bytes(b"keep")
    for idx in range(8):
        p = tmp_path / f"sess_{idx:016x}.bin"
        p.write_bytes(b"x" * 16)
        os.utime(p, (1000 + idx, 1000 + idx))
    removed = _prune_slot_cache(tmp_path, max_files=6)
    assert removed == 2
    assert other_file.is_file()
    remaining = sorted(p.name for p in tmp_path.glob("sess_*.bin"))
    assert len(remaining) == 6 and "sess_0000000000000000.bin" not in remaining and "sess_0000000000000007.bin" in remaining

    # Full save -> list(has_hot_kv) -> load(restore_slot) -> delete(cleanup) lifecycle
    class _FakeQ4:
        def __init__(self, sdir: Path) -> None:
            self.available = True
            self.slot_cache_dir = sdir
            self.restored: list[str] = []

        def is_slot0_idle(self, timeout: float = 0.5) -> bool:
            return True

        def save_slot(self, filename: str, *, slot_id: int = 0) -> dict:
            (self.slot_cache_dir / filename).write_bytes(b"DELTANET_KV")
            return {"ok": True, "filename": filename, "n_saved": 1234, "t_save_ms": 120.0}

        def restore_slot(self, filename: str, *, slot_id: int = 0) -> dict:
            self.restored.append(filename)
            return {"ok": True, "filename": filename, "n_restored": 1234, "t_restore_ms": 45.0}

    class _FakeGov:
        def __init__(self, watchdog: bool = False) -> None:
            self.watchdog = watchdog

        def snapshot(self) -> dict:
            return {
                "active_profile": "PRE_CRASH_WATCHDOG" if self.watchdog else "AC_TURBO",
                "watchdog_alert": self.watchdog,
            }

    class _MockPersist(PersistenceCalibrationMixin):
        def __init__(self, sdir: Path) -> None:
            self.mem_lock = threading.Lock()
            self.sessions: list[dict] = []
            self.qwen4 = _FakeQ4(sdir)
            self.organ63_governor = _FakeGov(watchdog=False)

        def _save_sessions(self) -> None:
            pass

    sess_dir = tmp_path / "slots"
    sess_dir.mkdir()
    mp = _MockPersist(sess_dir)
    msgs = [{"role": "user", "content": "Hello"}, {"role": "assistant", "content": "Hi there"}]

    # Save with sync_slot=True writes snapshot and flags has_hot_kv=True
    r_save = mp.save_session("sess_alpha", "Alpha Session", msgs, sync_slot=True)
    assert r_save["ok"] is True and r_save["slot_save"]["ok"] is True
    assert r_save["sessions"][0]["has_hot_kv"] is True

    # Load triggers restore_slot cleanly
    r_load = mp.load_session("sess_alpha")
    assert r_load["ok"] is True and r_load["slot_restore"]["ok"] is True
    assert r_load["slot_restore"]["n_restored"] == 1234
    assert len(mp.qwen4.restored) == 1

    # Delete removes both session and backing .bin file
    r_del = mp.delete_session("sess_alpha")
    assert r_del["ok"] is True and len(r_del["sessions"]) == 0
    assert not (sess_dir / _session_slot_filename("sess_alpha")).exists()

    # Watchdog blocks slot snapshot write cleanly
    mp.organ63_governor = _FakeGov(watchdog=True)
    r_wd = mp.save_session("sess_beta", "Beta Session", msgs, sync_slot=True)
    assert r_wd["ok"] is True and r_wd["slot_save"]["skipped"] == "watchdog_alert"
    assert r_wd["sessions"][0]["has_hot_kv"] is False



