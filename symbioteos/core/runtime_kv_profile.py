"""
SymbioteOS v112.0 Core Module: Runtime KV Speed vs. Deep-Context Profile Switcher
=================================================================================
Persists James's preferred Exclusive-GPU `llama-server` KV cache operating profile
strictly outside Git (`%LOCALAPPDATA%\\SymbioteOS\\runtime_kv_profile.json`):

  - `deep_phase_131k` (Default):
      `-c 131072 -ctk phase_q2 -ctv phase_e8` (PhaseQwen4 Engine v6.0-v8.0,
      ultra-compact 131K - 1M deep research context, ~33 - 45 tok/s).
  - `turbo_fp16_32k`:
      `-c 32768 -ctk f16 -ctv f16` (Uncompressed FP16 KV, zero per-token
      dequantization tax on short turns, ~42 - 55+ tok/s).

Explicit environment variables (`SYMBIOTE_KV_TYPE`, `SYMBIOTE_MODEL_PROFILE`)
always take precedence over the persisted user preference. Switching profiles
writes the preference atomically and applies cleanly on the next server restart
(never interrupting an active turn).

Strictly pure CPU (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

KV_PROFILE_SCHEMA = "symbioteos.runtime_kv_profile.v1"

KV_PROFILES: dict[str, dict[str, Any]] = {
    "deep_phase_131k": {
        "profile_id": "deep_phase_131k",
        "label": "Deep PhaseQwen4 (131K Context, phase_q2/phase_e8, -ub 1024)",
        "model_profile": "phase_qwen4",
        "kv_k": "phase_q2",
        "kv_v": "phase_e8",
        "ctx_size": 131072,
        "expected_tok_s": "35 - 50 tok/s",
        "notes": "Best for deep 32K - 1M research sessions, .phasepkt cartridges, and multi-organ audits.",
    },
    "fast_hybrid_64k": {
        "profile_id": "fast_hybrid_64k",
        "label": "Fast Hybrid PhaseQwen4 (64K Context, phase_q2/phase_e8, -ub 1024)",
        "model_profile": "fast_hybrid_64k",
        "kv_k": "phase_q2",
        "kv_v": "phase_e8",
        "ctx_size": 65536,
        "expected_tok_s": "38 - 54 tok/s",
        "notes": "Balanced 64K research window with 2x un-clamped prefill batch and lighter checkpoint flushes.",
    },
    "turbo_fp16_32k": {
        "profile_id": "turbo_fp16_32k",
        "label": "Turbo FP16 (32K Context, f16/f16 Zero-Dequant)",
        "model_profile": "stock",
        "kv_k": "f16",
        "kv_v": "f16",
        "ctx_size": 32768,
        "expected_tok_s": "44 - 58+ tok/s",
        "notes": "Eliminates short-context lattice dequant overhead when 32K context is plenty.",
    },
    "phase_glimmer_30b": {
        "profile_id": "phase_glimmer_30b",
        "label": "PhaseGlimmer-30B Ready (1M Pure-NoPE Unified [K|V] MLA + DFlash-2)",
        "model_profile": "phase_glimmer_30b",
        "kv_k": "phase_q2",
        "kv_v": "phase_q2",
        "ctx_size": 131072,
        "expected_tok_s": "20 - 30 tok/s (45 - 70 tok/s w/ DFlash-2 Lattice-Tree)",
        "notes": "Meta Muse-Glimmer-1.5-30B profile (13 pure-NoPE global layers, 0.457 GiB @ 1M MLA+q2; falls back to Qwen4 if GGUF not local).",
    },
}


def default_kv_profile_path() -> Path:
    env_p = str(os.environ.get("SYMBIOTE_KV_PROFILE_PATH", "") or "").strip()
    if env_p:
        return Path(env_p).expanduser().resolve()
    local_app = str(os.environ.get("LOCALAPPDATA", "") or "").strip()
    if local_app:
        return (Path(local_app) / "SymbioteOS" / "runtime_kv_profile.json").resolve()
    return (Path.home() / ".local" / "share" / "symbioteos" / "runtime_kv_profile.json").resolve()


def load_kv_profile_preference(path: str | Path | None = None) -> str:
    p = Path(path).expanduser().resolve() if path is not None else default_kv_profile_path()
    if p.is_file():
        try:
            obj = json.loads(p.read_text(encoding="utf-8", errors="replace"))
            pid = str(obj.get("selected_profile") or "").strip().lower()
            if pid in KV_PROFILES:
                return pid
        except Exception:
            pass
    return "deep_phase_131k"


def save_kv_profile_preference(profile_id: str, path: str | Path | None = None) -> dict[str, Any]:
    pid = str(profile_id or "").strip().lower()
    if pid not in KV_PROFILES:
        return {
            "ok": False,
            "error": f"Unknown KV profile '{pid}'. Choose one of {sorted(KV_PROFILES.keys())}.",
            "available_profiles": KV_PROFILES,
            "gpu_vram_mb": 0.0,
        }
    p = Path(path).expanduser().resolve() if path is not None else default_kv_profile_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": KV_PROFILE_SCHEMA,
        "selected_profile": pid,
        "spec": KV_PROFILES[pid],
        "updated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    tmp.replace(p)
    return {
        "ok": True,
        "selected_profile": pid,
        "spec": KV_PROFILES[pid],
        "restart_required": True,
        "store_path": str(p),
        "gpu_vram_mb": 0.0,
    }


def get_kv_profile_status(engine: Any = None, path: str | Path | None = None) -> dict[str, Any]:
    saved = load_kv_profile_preference(path)
    q4 = getattr(engine, "qwen4", None) if engine is not None else None
    active_kv_k = str(getattr(q4, "kv_k", "phase_q2")) if q4 is not None else KV_PROFILES[saved]["kv_k"]
    active_kv_v = str(getattr(q4, "kv_v", "phase_e8")) if q4 is not None else KV_PROFILES[saved]["kv_v"]
    active_ctx = int(getattr(q4, "ctx_size", KV_PROFILES[saved]["ctx_size"])) if q4 is not None else KV_PROFILES[saved]["ctx_size"]
    active_id = "turbo_fp16_32k" if (active_kv_k == "f16" and active_kv_v == "f16") else "deep_phase_131k"
    return {
        "ok": True,
        "schema": KV_PROFILE_SCHEMA,
        "active_profile": active_id,
        "saved_preference": saved,
        "restart_pending": active_id != saved,
        "active_runtime": {"kv_k": active_kv_k, "kv_v": active_kv_v, "ctx_size": active_ctx},
        "available_profiles": KV_PROFILES,
        "gpu_vram_mb": 0.0,
    }
