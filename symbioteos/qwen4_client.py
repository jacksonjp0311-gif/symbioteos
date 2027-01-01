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
    PHASE_ATTN_ENGINE_V8_READY,
    PHASE_ATTN_SRV_EXE,
    PHASE_GEMMA4_26B_GGUF,
    PHASE_QWEN4_ENGINE_V6_READY,
    PHASE_QWEN4_GGUF,
    PHASE_QWEN4_SWARM_LORA,
    PHASE_QWEN4_VMEAN,
    QWEN4_DFLASH2_GGUF,
    QWEN4_GGUF,
    QWEN4_HOST_LABEL,
    QWEN4_PORT,
    QWEN4_SRV_EXE,
    _discover_dflash2_draft_gguf,
    _discover_glimmer_dflash2_draft_gguf,
    _discover_llama_server,
    _discover_phase_gemma4_26b_a4b_gguf,
    _discover_phase_glimmer_30b_gguf,
    _discover_phase_qwen4_vmean,
)

_SLOT_FILENAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
_VALID_LOAD_MODES = frozenset({"none", "auto", "mmap", "mlock", "mmap+mlock", "dio"})
_PHASEATTN_KV_TYPES = frozenset({"phase_q3", "phase_q2", "phase_e8"})
_VALID_KV_TYPES = frozenset({"f16", "q8_0", "q4_0", "bf16"}) | _PHASEATTN_KV_TYPES
_PHASE_PROFILES = frozenset({
    "phase_qwen4", "phaseqwen4", "phase_qwen4_extreme", "phaseqwen4_extreme",
    "low_vram_ssd", "phase_gemma4_26b_a4b", "gemma4_26b_a4b",
})
_VALID_IDX_TYPES = frozenset({"f16", "q8_0", "q4_0"})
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


def resolve_effective_model_profile(env: dict[str, str] | None = None) -> str:
    """
    Resolve active model runtime profile:
      - Explicit env dict (e.g. unit tests with env={}): defaults to 'stock' unless
        SYMBIOTE_MODEL_PROFILE is explicitly provided (or SYMBIOTE_LOW_VRAM_SSD=1).
      - Live runtime (env is None): defaults to 'auto', which activates 'phase_qwen4'
        (PhaseQwen4-35B-A3B Engine v6.0) when local Engine v6.0 artifacts are present
        and falls back cleanly to 'stock' for public MIT installations without PhaseQwen4.
    """
    src = os.environ if env is None else env
    raw_default = "auto" if env is None else "stock"
    raw = str(src.get("SYMBIOTE_MODEL_PROFILE", raw_default)).strip().lower() or raw_default
    if str(src.get("SYMBIOTE_LOW_VRAM_SSD", "0")).strip() == "1" and raw in ("stock", "auto"):
        return "low_vram_ssd"
    if raw == "auto":
        if env is None and not any(k in src for k in ("SYMBIOTE_KV_TYPE", "SYMBIOTE_KV_K", "SYMBIOTE_KV_V")):
            try:
                from symbioteos.core.runtime_kv_profile import load_kv_profile_preference
                saved_pref = load_kv_profile_preference()
                if saved_pref == "turbo_fp16_32k":
                    return "stock"
                if saved_pref in ("fast_hybrid_64k", "phase_glimmer_30b") and PHASE_QWEN4_ENGINE_V6_READY:
                    return saved_pref
            except Exception:
                pass
        return "phase_qwen4" if PHASE_QWEN4_ENGINE_V6_READY else "stock"
    if raw == "phaseqwen4":
        return "phase_qwen4"
    if raw == "phaseqwen4_extreme":
        return "phase_qwen4_extreme"
    if raw in ("phase_gemma4_26b_a4b", "gemma4_26b_a4b"):
        return "phase_gemma4_26b_a4b"
    if raw in ("phase_glimmer_30b", "glimmer_30b", "muse_glimmer_30b"):
        return "phase_glimmer_30b"
    if raw in ("stock", "phase_qwen4", "phase_qwen4_extreme", "low_vram_ssd", "fast_hybrid_64k"):
        return raw
    return "stock"


def infer_model_family(profile: str, model_path: str | Path = "") -> str:
    """Return canonical architecture family ('gemma4', 'glimmer', or 'qwen4') for crystal compatibility locking."""
    low = f"{profile} {Path(str(model_path)).name}".lower()
    if "glimmer" in low:
        return "glimmer"
    if "gemma4" in low or "gemma-4" in low:
        return "gemma4"
    return "qwen4"


def adapt_slot1_embedding_vector(
    emb: Any,
    *,
    model_family: str = "qwen4",
    target_dim: int = 2048,
) -> tuple[np.ndarray, dict[str, Any]]:
    """
    SymbioteOS v116.0 Adaptive Multi-Backbone Slot-1 Embedding Guard (`0.0 MB` VRAM):
      - Strictly locks Qwen4 (`model_family == 'qwen4'`) at its native 2048-d internal
        hidden vector for Law 26, Law 29, and Cellular Sheaf energy (`LOCKED_QWEN4_2048D`).
      - For non-Qwen4 backbones (`glimmer`, `gemma4`) whose native hidden dim `d != 2048`,
        deterministically projects/folds into `2048-d` with L2-norm preservation so downstream
        Law 26 / Sheaf tensors never suffer a shape-mismatch crash (`ADAPTIVE_NON_QWEN4`).
    """
    raw = np.asarray(emb, dtype=np.float32).reshape(-1)
    raw_dim = int(raw.shape[0])
    tdim = int(target_dim)
    fam = str(model_family or "qwen4").strip().lower()

    if fam == "qwen4":
        if raw_dim >= tdim:
            out = raw[:tdim].copy()
        else:
            out = np.zeros(tdim, dtype=np.float32)
            out[:raw_dim] = raw
        return out, {
            "slot1_geometry_mode": "LOCKED_QWEN4_2048D",
            "model_family": fam,
            "raw_dim": raw_dim,
            "effective_dim": tdim,
            "projected": False,
        }

    if raw_dim == tdim:
        return raw.copy(), {
            "slot1_geometry_mode": "NATIVE_MATCH_2048D",
            "model_family": fam,
            "raw_dim": raw_dim,
            "effective_dim": tdim,
            "projected": False,
        }

    # Deterministic signed-block fold/expand preserving L2 energy for non-Qwen4 backbones
    raw_norm = float(np.linalg.norm(raw))
    out = np.zeros(tdim, dtype=np.float32)
    if raw_dim > 0:
        idx = np.arange(raw_dim, dtype=np.int64)
        signs = np.where(((idx * 2654435761) >> 31) & 1, -1.0, 1.0).astype(np.float32)
        if raw_dim > tdim:
            np.add.at(out, idx % tdim, raw * signs)
        else:
            t_idx = np.arange(tdim, dtype=np.int64)
            t_signs = np.where(((t_idx * 2654435761) >> 31) & 1, -1.0, 1.0).astype(np.float32)
            out = raw[t_idx % raw_dim] * t_signs
        out_norm = float(np.linalg.norm(out))
        if raw_norm > 1e-12 and out_norm > 1e-12:
            out = out * np.float32(raw_norm / out_norm)
    return out.astype(np.float32), {
        "slot1_geometry_mode": "ADAPTIVE_NON_QWEN4",
        "model_family": fam,
        "raw_dim": raw_dim,
        "effective_dim": tdim,
        "projected": True,
    }


def resolve_kv_cache_types_pair(env: dict[str, str] | None = None) -> tuple[str, str, bool]:
    """
    Resolve asymmetric Key/Value KV cache types (PhaseAttn Engine v6.0-v9.0 Vulkan bridge).
    Defaults to ('f16', 'f16', False) for stock upstream llama-server compatibility;
    activates ('phase_q2', 'phase_e8', True) for 'phase_qwen4' / 'low_vram_ssd',
    ('phase_e8', 'phase_e8', True) for 'phase_qwen4_extreme', and ('phase_q2', 'phase_q2', True)
    for opt-in 'phase_gemma4_26b_a4b' (Algebraic K=V Fusion), while honoring explicit
    SYMBIOTE_KV_K / SYMBIOTE_KV_V / SYMBIOTE_KV_TYPE overrides.
    """
    src = os.environ if env is None else env
    profile = resolve_effective_model_profile(env)
    explicit_kv = any(k in src for k in ("SYMBIOTE_KV_K", "SYMBIOTE_KV_V", "SYMBIOTE_KV_TYPE"))
    if not explicit_kv:
        if profile in ("phase_qwen4", "low_vram_ssd", "fast_hybrid_64k"):
            return "phase_q2", "phase_e8", True
        if profile == "phase_qwen4_extreme":
            return "phase_e8", "phase_e8", True
        if profile in ("phase_gemma4_26b_a4b", "phase_glimmer_30b"):
            return "phase_q2", "phase_q2", True
    base = resolve_kv_cache_type(src)
    k_raw = str(src.get("SYMBIOTE_KV_K", base)).strip().lower()
    v_raw = str(src.get("SYMBIOTE_KV_V", base)).strip().lower()
    kv_k = k_raw if k_raw in _VALID_KV_TYPES else base
    kv_v = v_raw if v_raw in _VALID_KV_TYPES else base
    is_phaseattn = bool(kv_k in _PHASEATTN_KV_TYPES or kv_v in _PHASEATTN_KV_TYPES)
    return kv_k, kv_v, is_phaseattn


def resolve_phaseattn_v6_env(
    profile: str,
    *,
    kv_k: str,
    kv_v: str,
    phaseattn_kv_active: bool,
    model_gguf: Path | str | None = None,
    env: dict[str, str] | None = None,
) -> tuple[dict[str, str], dict[str, Any]]:
    """
    Build verified PhaseAttn Engine v6.0 child environment variables for llama-server:
      - PHASEATTN_COMPACT_IDX=1 + PHASEATTN_IDX_TYPE=q8_0|q4_0 (8x lossless Compact QSA Indexer)
      - PHASEATTN_FRONTIER=512|1024 (Biphasic FP16 Working-Memory Frontier + Split-KV LSE Merge)
      - PHASEATTN_WATERFILL=qwen4_l35 (Layer-35 Synthesis-Bus water-filling for Flagship 2.594 GiB/1M)
      - PHASEATTN_V_MEAN_FILE=<path> (zero-leak PHVM Value-centering vector when present on disk)
      - Automatic MMSE Key Temperature Equalization (1.0172x q3, 1.0630x q2, 1.4704x e8)
    Returns empty env dict for stock F16 profile so upstream llama-server stays 100% untouched.
    """
    src = os.environ if env is None else env
    if not phaseattn_kv_active and profile not in _PHASE_PROFILES:
        return {}, {
            "engine_v6_active": False,
            "compact_idx_active": False,
            "idx_type": "f16",
            "frontier_window": 0,
            "waterfill_preset": "",
            "vmean_active": False,
            "vmean_name": "",
            "mmse_key_temp_eq": False,
            "arch_k_gain_override": "",
            "arch_lse_bias": "",
            "engine_v8_lut_ready": bool(PHASE_ATTN_ENGINE_V8_READY),
            "tier_mode": "",
        }

    is_extreme = profile == "phase_qwen4_extreme"
    is_low_vram = profile == "low_vram_ssd"
    is_gemma4 = profile == "phase_gemma4_26b_a4b"
    compact_raw = str(src.get("PHASEATTN_COMPACT_IDX", src.get("SYMBIOTE_COMPACT_IDX", "0" if is_gemma4 else "1"))).strip()
    compact_active = (not is_gemma4) and (compact_raw not in ("0", "false", "off", "no"))
    default_idx = "q4_0" if (is_extreme or is_low_vram) else "q8_0"
    idx_raw = str(src.get("PHASEATTN_IDX_TYPE", src.get("SYMBIOTE_IDX_TYPE", default_idx))).strip().lower()
    idx_type = idx_raw if idx_raw in _VALID_IDX_TYPES else default_idx

    # Multi-slot (-np 2 --kv-unified --embeddings) safety lock:
    # Biphasic Frontier Split-KV (PHASEATTN_FRONTIER=512|1024) targets single-slot (-np 1) sessions;
    # interleaving Slot-1 /embedding with Slot-0 >512-tok Split-KV triggers a ggml.c view assertion.
    # Default to Frontier=0 (multi-slot safe, 2.584 GiB @ 1M) under -np 2 while auto-enabling W=512/1024
    # for single-slot SYMBIOTE_NP=1 or explicit SYMBIOTE_FRONTIER / PHASEATTN_FRONTIER opt-in.
    try:
        n_parallel = max(1, min(4, int(src.get("SYMBIOTE_NP", "2"))))
    except Exception:
        n_parallel = 2
    default_front = (1024 if is_extreme else 512) if n_parallel == 1 else 0
    front_raw = str(src.get("PHASEATTN_FRONTIER", src.get("SYMBIOTE_FRONTIER", str(default_front)))).strip()
    try:
        frontier_w = max(0, int(front_raw))
    except Exception:
        frontier_w = default_front
    if frontier_w > 0 and frontier_w < 256:
        frontier_w = 256
    if frontier_w > 0 and (frontier_w % 256) != 0:
        frontier_w = (frontier_w // 256) * 256

    default_wf = "" if (is_extreme or is_gemma4) else ("qwen4_l35" if kv_k == "phase_q2" else "")
    wf_raw = str(src.get("PHASEATTN_WATERFILL", src.get("SYMBIOTE_WATERFILL", default_wf))).strip()
    if wf_raw.lower() in ("none", "off", "0", "false"):
        wf_raw = ""

    vmean_path = None if is_gemma4 else _discover_phase_qwen4_vmean(env=src, model_gguf=model_gguf)
    if (not is_gemma4) and vmean_path is None and env is None and PHASE_QWEN4_VMEAN is not None and PHASE_QWEN4_VMEAN.is_file():
        vmean_path = PHASE_QWEN4_VMEAN

    gain_raw = str(src.get("PHASEATTN_ARCH_K_GAIN", src.get("SYMBIOTE_ARCH_K_GAIN", ""))).strip()
    # Engine v8.0 / v9.0 Two-Moment Free-Energy Partition Bias (Receipt #11):
    # - Flagship phase_q2/e8 Qwen4 sparse QSA: 0.0 (no bias needed)
    # - Extreme phase_e8/e8 Qwen4 sparse QSA: -0.5 nats (32K PPL 7.2600 -> 7.2147)
    # - Dense/MoE Gemma 4 phase_e8: -3.75 nats (center of [-3.0, -4.5] 10/10 basin; supports v9 'auto')
    default_lse_bias = "-0.5" if is_extreme else ("-3.75" if (is_gemma4 and kv_k == "phase_e8") else "")
    lse_bias_raw = str(src.get("PHASEATTN_ARCH_LSE_BIAS", src.get("SYMBIOTE_ARCH_LSE_BIAS", default_lse_bias))).strip()
    if lse_bias_raw.lower() in ("none", "off", "0", "0.0"):
        lse_bias_raw = ""
    tier_mode_raw = str(src.get("PHASEATTN_TIER_MODE", src.get("SYMBIOTE_TIER_MODE", ""))).strip()

    v6_env: dict[str, str] = {}
    if compact_active:
        v6_env["PHASEATTN_COMPACT_IDX"] = "1"
        v6_env["PHASEATTN_IDX_TYPE"] = idx_type
    if frontier_w > 0:
        v6_env["PHASEATTN_FRONTIER"] = str(frontier_w)
    if wf_raw:
        v6_env["PHASEATTN_WATERFILL"] = wf_raw
    if vmean_path is not None and vmean_path.is_file():
        v6_env["PHASEATTN_V_MEAN_FILE"] = str(vmean_path.resolve())
    if gain_raw:
        v6_env["PHASEATTN_ARCH_K_GAIN"] = gain_raw
    if lse_bias_raw:
        v6_env["PHASEATTN_ARCH_LSE_BIAS"] = lse_bias_raw
    if tier_mode_raw:
        v6_env["PHASEATTN_TIER_MODE"] = tier_mode_raw

    # v114.0 Live Bare-Metal Silicon Neurophysics Telemetry (Engine v14/v15 llama-context.cpp NDJSON):
    # Enabled automatically on live PhaseAttn boots (env is None) with zero Vulkan graph-reuse penalty;
    # PHASEATTN_LIVE_CTRL stays opt-in (SYMBIOTE_LIVE_CTRL=1) because it disables graph reuse.
    diag_enabled = (env is None) and (str(src.get("SYMBIOTE_DIAG_SILICON", "1")).strip().lower() not in ("0", "false", "off", "no"))
    diag_file_str = ""
    if diag_enabled or str(src.get("PHASEATTN_DIAG_FILE", "")).strip():
        from symbioteos.core.silicon_neurophysics_bridge import default_diag_file_path
        diag_file_str = str(src.get("PHASEATTN_DIAG_FILE", "")).strip() or str(default_diag_file_path())
        v6_env["PHASEATTN_DIAG_FILE"] = diag_file_str
        if str(src.get("SYMBIOTE_DIAG_MOE", "1")).strip().lower() not in ("0", "false", "off", "no"):
            v6_env["PHASEATTN_DIAG_MOE"] = "1"
        default_gate = "1" if profile == "phase_glimmer_30b" else "0"
        if str(src.get("SYMBIOTE_DIAG_GATE", default_gate)).strip().lower() in ("1", "true", "on", "yes"):
            v6_env["PHASEATTN_DIAG_GATE"] = "1"

    live_ctrl_str = ""
    if str(src.get("SYMBIOTE_LIVE_CTRL", "0")).strip().lower() in ("1", "true", "on", "yes") or str(src.get("PHASEATTN_LIVE_CTRL", "")).strip():
        from symbioteos.core.silicon_neurophysics_bridge import default_live_ctrl_path
        live_ctrl_str = str(src.get("PHASEATTN_LIVE_CTRL", "")).strip() or str(default_live_ctrl_path())
        v6_env["PHASEATTN_LIVE_CTRL"] = live_ctrl_str

    return v6_env, {
        "engine_v6_active": True,
        "engine_v8_lut_ready": bool(PHASE_ATTN_ENGINE_V8_READY),
        "compact_idx_active": bool(compact_active),
        "idx_type": idx_type if compact_active else "f16",
        "frontier_window": int(frontier_w),
        "waterfill_preset": wf_raw,
        "vmean_active": bool(vmean_path is not None and vmean_path.is_file()),
        "vmean_name": vmean_path.name if (vmean_path is not None and vmean_path.is_file()) else "",
        "mmse_key_temp_eq": True,
        "arch_k_gain_override": gain_raw,
        "arch_lse_bias": lse_bias_raw,
        "tier_mode": tier_mode_raw,
        "silicon_diag_file": diag_file_str,
        "live_ctrl_file": live_ctrl_str,
    }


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
    Build the exact SymbioteOS v100.0 llama-server launch command with:
      - Automatic PhaseQwen4-35B-A3B Engine v6.0 support (phase_q2/phase_e8 +
        Compact QSA Indexer + Biphasic FP16 Frontier + Layer-35 Water-Filling +
        MMSE Key Temperature Equalization + 128K default / 1M max context) when
        Engine v6.0 artifacts are installed, with 100% graceful fallback to stock
        F16 KV (-ctk f16 -ctv f16, 32K) for public MIT installations
      - Low-VRAM / NVMe SSD streaming profile (SYMBIOTE_MODEL_PROFILE=low_vram_ssd
        or SYMBIOTE_LOW_VRAM_SSD=1: --load-mode mmap + -ot ".ffn_.*_exps.=CPU")
      - DFlash-2 block-diffusion co-speculative drafting (K* = 3 Zipfian-MoE optimum)
      - Slot-1 2048-d embedding geometry strictly locked (Law 26 / Law 29 / Sheaf)
    """
    src = os.environ if env is None else env
    model_profile = resolve_effective_model_profile(env)
    low_vram_ssd = bool(model_profile == "low_vram_ssd" or str(src.get("SYMBIOTE_LOW_VRAM_SSD", "0")).strip() == "1")
    turbo_k4 = str(src.get("SYMBIOTE_TURBO_K4", "0")).strip() == "1"
    kv_k, kv_v, phaseattn_kv_active = resolve_kv_cache_types_pair(env)
    kv_type = kv_k if kv_k == kv_v else f"{kv_k}/{kv_v}"
    ctx_max = 262144 if model_profile == "phase_gemma4_26b_a4b" else (1048576 if (phaseattn_kv_active or model_profile == "phase_glimmer_30b") else 65536)
    default_ctx = (
        "65536" if model_profile == "fast_hybrid_64k"
        else ("131072" if (phaseattn_kv_active and model_profile in ("phase_qwen4", "phase_qwen4_extreme", "phase_gemma4_26b_a4b", "phase_glimmer_30b")) else "32768")
    )
    ctx_size = max(8192, min(ctx_max, int(src.get("SYMBIOTE_CTX_SIZE", default_ctx))))
    # v113.0 Velocity Fix: -ub 1024 on PhaseAttn/Glimmer profiles lifts the silent 4x n_batch clamp under --embeddings
    # while keeping stock MIT profile at -ub 512 for backward compatibility.
    default_ub = "1024" if (phaseattn_kv_active or model_profile in ("phase_qwen4", "phase_qwen4_extreme", "fast_hybrid_64k", "phase_glimmer_30b")) else "512"
    ubatch_size = max(128, min(2048, int(src.get("SYMBIOTE_UBATCH", default_ub))))
    llama_threads = max(4, min(16, int(src.get("SYMBIOTE_LLAMA_THREADS", "8"))))
    # Omit unsupported --cache-reuse on hybrid SSM/PhaseAttn contexts (llama-server disables it anyway)
    default_cache_reuse = "0" if (phaseattn_kv_active or model_profile in ("phase_qwen4", "phase_qwen4_extreme", "fast_hybrid_64k")) else "256"
    cache_reuse = max(0, min(4096, int(src.get("SYMBIOTE_CACHE_REUSE", default_cache_reuse))))
    indexer_topk = 0 if model_profile in ("phase_gemma4_26b_a4b", "phase_glimmer_30b") else max(0, min(2048, int(src.get("SYMBIOTE_INDEXER_TOPK", "256"))))
    ctx_checkpoints = max(0, min(16, int(src.get("SYMBIOTE_CTX_CHECKPOINTS", "4"))))
    load_mode = "mmap" if low_vram_ssd else resolve_llama_load_mode(src)
    cache_dir = slot_cache_dir if slot_cache_dir is not None else default_slot_cache_dir()
    eff_srv = str(src.get("SYMBIOTE_LLAMA_BIN", "")).strip() or str(srv_exe)
    gemma4_cand = _discover_phase_gemma4_26b_a4b_gguf(src) if model_profile == "phase_gemma4_26b_a4b" else None
    glimmer_cand = _discover_phase_glimmer_30b_gguf(src) if model_profile == "phase_glimmer_30b" else None
    eff_model = (
        str(src.get("SYMBIOTE_MODEL_GGUF", "")).strip()
        or (str(glimmer_cand) if glimmer_cand is not None else "")
        or (str(gemma4_cand) if gemma4_cand is not None else str(model_gguf))
    )
    model_family = infer_model_family(model_profile, eff_model)
    lora_raw = str(src.get("SYMBIOTE_LORA_PATH", "")).strip()
    lora_path = Path(lora_raw) if lora_raw else None
    lora_active = bool(lora_path is not None and lora_path.is_file())
    v6_env, v6_meta = resolve_phaseattn_v6_env(
        model_profile,
        kv_k=kv_k,
        kv_v=kv_v,
        phaseattn_kv_active=phaseattn_kv_active,
        model_gguf=eff_model,
        env=env,
    )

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
        "--ctx-checkpoints", str(ctx_checkpoints),
        "--threads-http", "4",
        "--embeddings",
        "--pooling", "last",
        "--embd-normalize", "-1",
        "--reasoning-format", "deepseek",
        "--reasoning-budget", "1024",
    ]
    if low_vram_ssd:
        cmd.extend(["-ot", ".ffn_.*_exps.=CPU"])
    if cache_reuse > 0:
        cmd.extend(["--cache-reuse", str(cache_reuse)])
    if indexer_topk > 0:
        cmd.extend(["--override-kv", f"qwen4exp.attention.indexer.top_k=int:{indexer_topk}"])
    if turbo_k4:
        cmd.extend(["--override-kv", "qwen4exp.expert_used_count=int:4"])
    if lora_active and lora_path is not None:
        cmd.extend(["--lora", str(lora_path)])

    if draft_gguf is not None:
        resolved_draft = Path(draft_gguf)
    elif model_profile == "phase_glimmer_30b" and glimmer_cand is not None:
        resolved_draft = _discover_glimmer_dflash2_draft_gguf(src)
    else:
        resolved_draft = _discover_dflash2_draft_gguf(src)
    spec_env = str(src.get("SYMBIOTE_SPEC_TYPE", "auto")).strip().lower()
    default_spec_n_max = "8" if (model_profile == "phase_glimmer_30b" and glimmer_cand is not None) else ("4" if model_profile == "phase_glimmer_30b" else "3")
    spec_n_max = max(1, min(12, int(src.get("SYMBIOTE_SPEC_N_MAX", default_spec_n_max))))
    spec_p_min = max(0.0, min(0.95, float(src.get("SYMBIOTE_SPEC_P_MIN", "0.00"))))
    spec_p_split = max(0.0, min(0.50, float(src.get("SYMBIOTE_SPEC_P_SPLIT", "0.00"))))
    dflash2_tree = str(src.get("SYMBIOTE_DFLASH2_TREE", "0")).strip() == "1"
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
        "model_family": model_family,
        "model_gguf_name": Path(eff_model).name,
        "low_vram_ssd": low_vram_ssd,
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
        "engine_v6_env": v6_env,
        "packet_formats": ["PHPKT001", "PHPKT535"],
        **v6_meta,
        "dflash2_active": dflash2_active,
        "spec_type": spec_type_effective,
        "spec_n_max": spec_n_max if dflash2_active else 0,
        "spec_p_min": round(spec_p_min, 2) if dflash2_active else 0.0,
        "spec_p_split": round(spec_p_split, 2) if dflash2_active else 0.0,
        "draft_model_name": draft_model_name,
        "draft_model_path": str(resolved_draft) if dflash2_active and resolved_draft is not None else "",
    }
    return cmd, meta


def build_llama_child_env(
    base_env: dict[str, str] | None = None,
    *,
    extra_env: dict[str, str] | None = None,
) -> dict[str, str]:
    """Return child env for native C++ Vulkan llama-server.exe with Python GPU masks cleared."""
    env = dict(os.environ if base_env is None else base_env)
    env.pop("HIP_VISIBLE_DEVICES", None)
    env.pop("CUDA_VISIBLE_DEVICES", None)
    env.pop("ROCR_VISIBLE_DEVICES", None)
    if extra_env:
        for k, v in extra_env.items():
            if v is not None and str(v) != "":
                env[str(k)] = str(v)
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
        self.model_profile: str = resolve_effective_model_profile()
        self.load_mode: str = resolve_llama_load_mode()
        self.kv_k, self.kv_v, self.phaseattn_kv_active = resolve_kv_cache_types_pair()
        self.kv_type: str = self.kv_k if self.kv_k == self.kv_v else f"{self.kv_k}/{self.kv_v}"
        self.engine_v6_active: bool = bool(self.phaseattn_kv_active or self.model_profile in _PHASE_PROFILES)
        self.compact_idx_active: bool = self.engine_v6_active
        self.idx_type: str = "q4_0" if self.model_profile in ("phase_qwen4_extreme", "low_vram_ssd") else ("q8_0" if self.engine_v6_active else "f16")
        self.frontier_window: int = 0
        self.waterfill_preset: str = "qwen4_l35" if (self.engine_v6_active and self.model_profile != "phase_qwen4_extreme" and self.kv_k == "phase_q2") else ""
        self.vmean_active: bool = bool(self.engine_v6_active and PHASE_QWEN4_VMEAN is not None and PHASE_QWEN4_VMEAN.is_file())
        self.vmean_name: str = PHASE_QWEN4_VMEAN.name if self.vmean_active and PHASE_QWEN4_VMEAN is not None else ""
        self.mmse_key_temp_eq: bool = self.engine_v6_active
        self.arch_lse_bias: str = "-0.5" if self.model_profile == "phase_qwen4_extreme" else ""
        self.tier_mode: str = ""
        self.model_gguf_name: str = Path(QWEN4_GGUF).name
        self.low_vram_ssd: bool = bool(self.model_profile == "low_vram_ssd")
        self.engine_v6_env: dict[str, str] = {}
        self.ctx_size: int = 131072 if (self.phaseattn_kv_active and self.model_profile in ("phase_qwen4", "phase_qwen4_extreme")) else 32768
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
        self.slot1_geometry_mode: str = "LOCKED_QWEN4_2048D"
        self.slot1_raw_dim: int = 2048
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
            if getattr(self, "silicon_bridge", None) is None:
                from symbioteos.core.silicon_neurophysics_bridge import SiliconNeurophysicsBridge
                self.silicon_bridge = SiliconNeurophysicsBridge()
            return True
        if not Path(QWEN4_SRV_EXE).exists() or not QWEN4_GGUF.exists():
            raise FileNotFoundError(f"Missing Qwen4 binary or GGUF: {QWEN4_SRV_EXE} / {QWEN4_GGUF}")
        t0 = time.perf_counter()
        log_path = Path(tempfile.gettempdir()) / f"symbiote_qwen4_safe_{self.port}.log"
        # Preserve prior crash/session log before truncating on restart so assertions are never lost
        try:
            if log_path.is_file() and log_path.stat().st_size > 0:
                prev_log = Path(tempfile.gettempdir()) / f"symbiote_qwen4_safe_{self.port}.prev.log"
                prev_log.write_bytes(log_path.read_bytes()[-262144:])
        except Exception:
            pass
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
        self.model_profile = str(launch_meta["model_profile"])
        self.ctx_size = int(launch_meta["ctx_size"])
        self.ubatch_size = int(launch_meta["ubatch_size"])
        self.llama_threads = int(launch_meta["llama_threads"])
        self.cache_reuse = int(launch_meta["cache_reuse"])
        self.indexer_topk = int(launch_meta["indexer_topk"])
        self.load_mode = str(launch_meta["load_mode"])
        self.kv_type = str(launch_meta["kv_type"])
        self.kv_k = str(launch_meta["kv_k"])
        self.kv_v = str(launch_meta["kv_v"])
        self.phaseattn_kv_active = bool(launch_meta["phaseattn_kv_active"])
        self.engine_v6_active = bool(launch_meta["engine_v6_active"])
        self.compact_idx_active = bool(launch_meta["compact_idx_active"])
        self.idx_type = str(launch_meta["idx_type"])
        self.frontier_window = int(launch_meta["frontier_window"])
        self.waterfill_preset = str(launch_meta["waterfill_preset"])
        self.vmean_active = bool(launch_meta["vmean_active"])
        self.vmean_name = str(launch_meta["vmean_name"])
        self.mmse_key_temp_eq = bool(launch_meta["mmse_key_temp_eq"])
        self.arch_lse_bias = str(launch_meta.get("arch_lse_bias") or "")
        self.tier_mode = str(launch_meta.get("tier_mode") or "")
        self.model_gguf_name = str(launch_meta.get("model_gguf_name") or Path(QWEN4_GGUF).name)
        self.low_vram_ssd = bool(launch_meta["low_vram_ssd"])
        self.engine_v6_env = dict(launch_meta.get("engine_v6_env") or {})
        self.silicon_diag_file = str(launch_meta.get("silicon_diag_file") or "")
        self.live_ctrl_file = str(launch_meta.get("live_ctrl_file") or "")
        from symbioteos.core.silicon_neurophysics_bridge import SiliconNeurophysicsBridge
        self.silicon_bridge = SiliconNeurophysicsBridge(
            diag_path=(self.silicon_diag_file or None),
            ctrl_path=(self.live_ctrl_file or None),
        )
        if self.silicon_diag_file:
            self.silicon_bridge.prepare_diag_file_for_boot()
        self.dflash2_active = bool(launch_meta["dflash2_active"])
        self.spec_type = str(launch_meta["spec_type"])
        self.spec_n_max = int(launch_meta["spec_n_max"])
        self.spec_p_min = float(launch_meta.get("spec_p_min", 0.0))
        self.spec_p_split = float(launch_meta.get("spec_p_split", 0.0))
        self.draft_model_name = str(launch_meta["draft_model_name"])
        k_lbl = "k=4 Turbo" if turbo_k4 else "k=8 Full"
        v6_lbl = (
            f"Engine v6.0 CompactIdx={self.idx_type} Frontier={('W' + str(self.frontier_window)) if self.frontier_window > 0 else 'MultiSlot'}"
            + (f" WF={self.waterfill_preset}" if self.waterfill_preset else "")
            + (" +mu_V" if self.vmean_active else "")
            + (" LowVRAM-SSD" if self.low_vram_ssd else "")
            if self.engine_v6_active
            else "Stock F16"
        )
        spec_lbl = (
            f"DFlash2 K*={self.spec_n_max} p_min={self.spec_p_min:.2f} p_split={self.spec_p_split:.2f} ({self.draft_model_name})"
            if self.dflash2_active
            else f"spec={self.spec_type}"
        )
        self.status_detail = f"Loading {QWEN4_HOST_LABEL} ({k_lbl}, {self.kv_k}/{self.kv_v} KV, {v6_lbl}, {spec_lbl}) on GPU..."
        from symbioteos import SYMBIOTE_VERSION_SHORT
        print(
            f"[{QWEN4_HOST_LABEL} GPU] Starting SymbioteOS v{SYMBIOTE_VERSION_SHORT} silent llama-server "
            f"(-c {self.ctx_size} -ctk {self.kv_k} -ctv {self.kv_v} -ub {self.ubatch_size} "
            f"--cache-reuse {self.cache_reuse} -np 2 --kv-unified --load-mode {self.load_mode}, "
            f"{k_lbl}, {v6_lbl}, {spec_lbl}) on port {self.port}...",
            flush=True,
        )
        self.proc = subprocess.Popen(
            cmd,
            stdout=self.log_f,
            stderr=subprocess.STDOUT,
            env=build_llama_child_env(extra_env=self.engine_v6_env),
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
                if os.environ.get("SYMBIOTE_SKIP_VULKAN_WARMUP", "0") != "1":
                    threading.Thread(target=self._precompile_vulkan_shaders_async, daemon=True).start()
                return True
            if i > 0 and i % 8 == 0:
                self.status_detail = f"Mounting GPU layers ({k_lbl}, {time.perf_counter() - t0:.1f}s)..."
            time.sleep(0.25)
        self.status_detail = "Timed out waiting for GPU /health"
        raise RuntimeError("llama-server timed out waiting for /health")

    def _precompile_vulkan_shaders_async(self) -> None:
        """
        v112.1 Non-blocking 1-token Vulkan + PhaseAttn + DFlash-2 shader warmup right after boot.
        Eliminates the 12.75s cold shader JIT stall on the user's very first prompt while
        immediately yielding if a real turn acquires `self.lock` first.
        """
        time.sleep(0.35)
        if (not self.available) or self.intentionally_suspended:
            return
        if not self.lock.acquire(blocking=False):
            return
        t0 = time.perf_counter()
        try:
            payload = {
                "model": QWEN4_MODEL_ID,
                "messages": [{"role": "user", "content": "hi"}],
                "max_tokens": 1,
                "temperature": 0.0,
                "stream": False,
                "id_slot": 0,
                "cache_prompt": False,
                "chat_template_kwargs": {"enable_thinking": False},
            }
            req = urllib.request.Request(
                f"{self.base_url}/v1/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=45) as r:
                r.read()
            dt = round(time.perf_counter() - t0, 2)
            print(f"[{QWEN4_HOST_LABEL} GPU] Vulkan + PhaseAttn shaders pre-compiled in {dt:.2f}s (zero cold-prompt freeze)!", flush=True)
        except Exception:
            pass
        finally:
            self.lock.release()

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
            fam = infer_model_family(getattr(self, "model_profile", ""), getattr(self, "model_gguf_name", ""))
            arr, gmeta = adapt_slot1_embedding_vector(emb, model_family=fam, target_dim=2048)
            self.slot1_geometry_mode = str(gmeta["slot1_geometry_mode"])
            self.slot1_raw_dim = int(gmeta["raw_dim"])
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
            fam = infer_model_family(getattr(self, "model_profile", ""), getattr(self, "model_gguf_name", ""))
            arr, gmeta = adapt_slot1_embedding_vector(emb, model_family=fam, target_dim=2048)
            self.slot1_geometry_mode = str(gmeta["slot1_geometry_mode"])
            self.slot1_raw_dim = int(gmeta["raw_dim"])
            return arr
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
            "kv_k": str(getattr(self, "kv_k", self.kv_type)),
            "kv_v": str(getattr(self, "kv_v", self.kv_type)),
            "engine_v6_active": bool(getattr(self, "engine_v6_active", False)),
            "compact_idx_active": bool(getattr(self, "compact_idx_active", False)),
            "frontier_window": int(getattr(self, "frontier_window", 0)),
            "waterfill_preset": str(getattr(self, "waterfill_preset", "")),
            "mmse_key_temp_eq": bool(getattr(self, "mmse_key_temp_eq", False)),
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
        elif not enable_thinking:
            body["reasoning_budget"] = 0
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
                pre_speech_emitted = False
                chunk1_silicon_checked = False
                last_finish_reason = ""
                for raw_line in resp:
                    line = raw_line.decode("utf-8", errors="replace").strip()
                    if not line.startswith("data:"):
                        continue
                    payload_str = line[5:].strip()
                    if payload_str == "[DONE]":
                        break
                    try:
                        chunk = json.loads(payload_str)
                        timings = chunk.get("timings")
                        if isinstance(timings, dict):
                            self.record_timings(timings, prompt_preview=prompt_preview)
                        # v107.0 Pillar 3: Capture native Engine v10+ Law VIII pre-speech telemetry when emitted by llama-server
                        diag_raw = (
                            chunk.get("phaseattn_diag")
                            or chunk.get("pre_speech_diag")
                            or (timings.get("phaseattn_diag") if isinstance(timings, dict) else None)
                        )
                        if isinstance(diag_raw, dict) and not pre_speech_emitted:
                            pre_speech_emitted = True
                            diag_out = {
                                "telemetry_mode": "NATIVE_ENGINE_V14_SILICON" if ("early_presence" in diag_raw or "adi" in diag_raw) else "NATIVE_ENGINE_V10_SILICON",
                                "df_m": diag_raw.get("df_m"),
                                "router_entropy": diag_raw.get("router_entropy"),
                                "lse_archive": diag_raw.get("lse_archive"),
                                "lse_working": diag_raw.get("lse_working"),
                                "active_tier": diag_raw.get("active_tier"),
                                "n_eff": diag_raw.get("n_eff"),
                                "early_presence": diag_raw.get("early_presence"),
                                "deep_payload": diag_raw.get("deep_payload"),
                                "cv_l23": diag_raw.get("cv_l23"),
                                "adi": diag_raw.get("adi"),
                            }
                            self.last_pre_speech_diag = diag_out
                            yield ("pre_speech_diag", diag_out)
                        choices = chunk.get("choices") or []
                        if not choices:
                            continue
                        ch0 = choices[0]
                        fr = ch0.get("finish_reason")
                        if fr:
                            last_finish_reason = str(fr)
                        delta = ch0.get("delta", {})
                        lp = ch0.get("logprobs")
                        if lp:
                            yield ("logprobs", lp)
                        r_piece = delta.get("reasoning_content")
                        if r_piece:
                            if (not chunk1_silicon_checked) and getattr(self, "silicon_bridge", None) is not None and getattr(self, "silicon_diag_file", ""):
                                chunk1_silicon_checked = True
                                try:
                                    pre_sil = self.silicon_bridge.read_latest_telemetry(max_tail_lines=80, incremental=True)
                                    if pre_sil.get("telemetry_mode") == "NATIVE_SILICON_DIAG_FILE":
                                        self.last_pre_speech_diag = pre_sil
                                        yield ("silicon_neurophysics_prefill", pre_sil)
                                except Exception:
                                    pass
                            yield ("thought", r_piece)
                        c_piece = delta.get("content")
                        if c_piece:
                            if (not chunk1_silicon_checked) and getattr(self, "silicon_bridge", None) is not None and getattr(self, "silicon_diag_file", ""):
                                chunk1_silicon_checked = True
                                try:
                                    pre_sil = self.silicon_bridge.read_latest_telemetry(max_tail_lines=80, incremental=True)
                                    if pre_sil.get("telemetry_mode") == "NATIVE_SILICON_DIAG_FILE":
                                        self.last_pre_speech_diag = pre_sil
                                        yield ("silicon_neurophysics_prefill", pre_sil)
                                except Exception:
                                    pass
                            yield ("token", c_piece)
                    except Exception:
                        continue
            finally:
                try:
                    resp.close()
                except Exception:
                    pass
            if last_finish_reason:
                yield ("finish_reason", last_finish_reason)
            # v114.0 Read live Engine v14/v15 PHASEATTN_DIAG_FILE bare-metal silicon telemetry after turn
            if getattr(self, "silicon_bridge", None) is not None and getattr(self, "silicon_diag_file", ""):
                try:
                    sil_snap = self.silicon_bridge.read_latest_telemetry(max_tail_lines=240, incremental=False)
                    if sil_snap.get("telemetry_mode") == "NATIVE_SILICON_DIAG_FILE":
                        self.last_pre_speech_diag = sil_snap
                        yield ("silicon_neurophysics", sil_snap)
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
        """Return live PhaseQwen4-35B-A3B Engine v6.0 1M readiness and Slot-0 crystal telemetry (0.0 MB VRAM)."""
        kv_k = str(getattr(self, "kv_k", "f16"))
        kv_v = str(getattr(self, "kv_v", "f16"))
        pa_active = bool(getattr(self, "phaseattn_kv_active", False))
        profile = str(getattr(self, "model_profile", resolve_effective_model_profile()))
        return {
            "ok": True,
            "model_label": str(getattr(self, "model_label", QWEN4_HOST_LABEL)),
            "model_profile": profile,
            "model_family": infer_model_family(profile, getattr(self, "model_gguf_name", "")),
            "slot1_geometry_mode": str(getattr(self, "slot1_geometry_mode", "LOCKED_QWEN4_2048D")),
            "slot1_raw_dim": int(getattr(self, "slot1_raw_dim", 2048)),
            "kv_k": kv_k,
            "kv_v": kv_v,
            "phaseattn_kv_active": pa_active,
            "engine_v6_active": bool(getattr(self, "engine_v6_active", pa_active)),
            "engine_v8_lut_ready": bool(PHASE_ATTN_ENGINE_V8_READY),
            "engine_v6_ready_on_disk": bool(PHASE_QWEN4_ENGINE_V6_READY),
            "gemma4_26b_ready_on_disk": bool(PHASE_GEMMA4_26B_GGUF is not None and PHASE_GEMMA4_26B_GGUF.is_file()),
            "arch_lse_bias": str(getattr(self, "arch_lse_bias", "")),
            "tier_mode": str(getattr(self, "tier_mode", "")),
            "compact_idx_active": bool(getattr(self, "compact_idx_active", False)),
            "idx_type": str(getattr(self, "idx_type", "f16")),
            "frontier_window": int(getattr(self, "frontier_window", 0)),
            "waterfill_preset": str(getattr(self, "waterfill_preset", "")),
            "vmean_active": bool(getattr(self, "vmean_active", False)),
            "vmean_name": str(getattr(self, "vmean_name", "")),
            "mmse_key_temp_eq": bool(getattr(self, "mmse_key_temp_eq", False)),
            "low_vram_ssd": bool(getattr(self, "low_vram_ssd", False)),
            "swarm_lora_available": bool(PHASE_QWEN4_SWARM_LORA is not None and PHASE_QWEN4_SWARM_LORA.is_file()),
            "max_ctx_supported": 1048576 if pa_active else 65536,
            "ctx_size": int(getattr(self, "ctx_size", 32768)),
            "llama_available": bool(getattr(self, "available", False)),
            "packet_magic": "PHPKT001",
            "packet_magics": ["PHPKT001", "PHPKT535"],
            "gpu_vram_mb": 0.0,
        }

    def checkpoint_hippocampus_crystal(
        self,
        label: str = "slot0_crystal",
        *,
        slot_id: int = 0,
        packet_format: str = "phpkt535",
        dn_mode: str = "q8_0",
        project_name: str = "",
        description: str = "",
    ) -> dict[str, Any]:
        """
        Seal live Slot-0 KV + DeltaNet + Compact QSA state into a SHA-256
        `.phasepkt` Project Brain crystal (`PHPKT535` v5 by default when Engine v6-v8
        is active, storing compressed Q8_0 DeltaNet + CIDX + model_family guard).
        """
        import hashlib as _hl
        from symbioteos.core.phase_packet_bridge import default_crystal_dir, pack_phase_packet_v5_bytes

        if not bool(getattr(self, "available", False)) or not self.is_slot0_idle(timeout=0.6):
            return {"ok": False, "skipped": True, "reason": "slot0_busy_or_offline"}
        slug = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(project_name or label or "slot0_crystal"))[:48].strip("._-") or "slot0_crystal"
        ts_i = int(time.time())
        fname = sanitize_slot_filename(f"{slug}_{ts_i}.slot.bin")
        sv = self.save_slot(fname, slot_id=slot_id, timeout=30.0)
        resolved = safe_resolve_under(self.slot_cache_dir, sv["filename"])
        prof = str(getattr(self, "model_profile", "stock"))
        fam = infer_model_family(prof, getattr(self, "model_gguf_name", ""))
        if str(packet_format or "phpkt535").strip().lower() == "phpkt535" and resolved is not None and resolved.is_file():
            cdir = default_crystal_dir()
            cdir.mkdir(parents=True, exist_ok=True)
            pkt_path = cdir / f"{slug}_{ts_i}.phasepkt"
            raw_bytes = resolved.read_bytes()
            pk = pack_phase_packet_v5_bytes(
                raw_bytes,
                pkt_path,
                meta={
                    "n_tokens": int(sv.get("n_saved", 0)),
                    "label": slug,
                    "project_name": str(project_name or slug)[:64],
                    "description": str(description or "")[:180],
                    "model_profile": prof,
                    "model_family": fam,
                    "arch_lse_bias": str(getattr(self, "arch_lse_bias", "")),
                    "kv_k": str(getattr(self, "kv_k", "f16")),
                    "kv_v": str(getattr(self, "kv_v", "f16")),
                    "kv_invariant": True,
                },
                dn_mode=dn_mode,
            )
            try:
                resolved.unlink(missing_ok=True)
            except Exception:
                pass
            return {**sv, **pk, "slot_source": "live_slot0_gpu"}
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

    def restore_hippocampus_crystal(
        self,
        filename: str,
        *,
        slot_id: int = 0,
        allow_cross_family: bool = False,
    ) -> dict[str, Any]:
        """
        Verify SHA-256 and model-family compatibility of a local `PHPKT535` Project Brain
        crystal in SymbioteOS/crystals/ (rejecting 1-bit tampers and cross-architecture
        mismatches BEFORE touching GPU), reconstruct the raw hybrid slot binary, and
        restore it cleanly into live Slot 0 with ZERO archive re-prefill.
        """
        from symbioteos.core.phase_packet_bridge import default_crystal_dir, inspect_phase_packet

        cdir = default_crystal_dir()
        resolved = safe_resolve_under(cdir, str(filename or "").strip())
        if resolved is None or not resolved.is_file():
            return {"ok": False, "error": f"crystal_not_found:{filename}"}
        insp = inspect_phase_packet(resolved, verify_sha256=True, load_tensors=True)
        if not insp.get("ok") or insp.get("magic") != "PHPKT535" or not isinstance(insp.get("reconstructed_bytes"), (bytes, bytearray)):
            return {
                "ok": False,
                "error": str(insp.get("error") or "unsupported_or_tampered_crystal"),
                "tamper_detected": bool(insp.get("tamper_detected", False)),
                "magic": insp.get("magic", ""),
            }
        # Model-family mismatch guard (prevents loading a Gemma 4 crystal onto Qwen4 Slot 0!)
        cur_fam = infer_model_family(str(getattr(self, "model_profile", "stock")), getattr(self, "model_gguf_name", ""))
        pkt_meta = insp.get("metadata") if isinstance(insp.get("metadata"), dict) else {}
        pkt_fam = str(pkt_meta.get("model_family") or "").strip().lower()
        if (not allow_cross_family) and pkt_fam and pkt_fam != cur_fam:
            return {
                "ok": False,
                "error": f"model_family_mismatch: crystal={pkt_fam} vs runtime={cur_fam}",
                "model_family_mismatch": True,
                "crystal_family": pkt_fam,
                "runtime_family": cur_fam,
                "magic": "PHPKT535",
            }
        if not bool(getattr(self, "available", False)) or not self.is_slot0_idle(timeout=0.8):
            return {"ok": False, "error": "slot0_busy_or_offline"}
        self.slot_cache_dir.mkdir(parents=True, exist_ok=True)
        tmp_name = sanitize_slot_filename(f"restore_{int(time.time())}.slot.bin")
        tmp_path = (self.slot_cache_dir / tmp_name).resolve()
        tmp_path.write_bytes(bytes(insp["reconstructed_bytes"]))
        try:
            rst = self.restore_slot(tmp_name, slot_id=slot_id, timeout=30.0)
        finally:
            try:
                tmp_path.unlink(missing_ok=True)
            except Exception:
                pass
        return {
            **rst,
            "crystal_filename": resolved.name,
            "magic": "PHPKT535",
            "sha256_verified": True,
            "payload_sha16": insp.get("payload_sha16", ""),
            "dn_mode": insp.get("dn_mode", ""),
        }

    def get_lora_adapters(self, timeout: float = 2.0) -> list[dict[str, Any]]:
        """Inspect loaded live KV-Invariant LoRA lenses on llama-server (0.0 MB extra VRAM)."""
        if not self.available:
            return []
        try:
            with urllib.request.urlopen(f"{self.base_url}/lora-adapters", timeout=float(timeout)) as r:
                data = json.loads(r.read().decode("utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def set_lora_scale(self, adapter_id: int = 0, scale: float = 1.0, timeout: float = 5.0) -> dict[str, Any]:
        """Hot-swap a live KV-Invariant Q/O cortical LoRA scale on llama-server with 0 re-prefill."""
        if not self.available:
            return {"ok": False, "error": "llama_offline"}
        req = urllib.request.Request(
            f"{self.base_url}/lora-adapters",
            data=json.dumps([{"id": int(adapter_id), "scale": float(scale)}]).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.lock:
            with urllib.request.urlopen(req, timeout=float(timeout)) as r:
                _ = r.read()
        return {"ok": True, "adapter_id": int(adapter_id), "scale": float(scale)}

