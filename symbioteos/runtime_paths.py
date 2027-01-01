"""Shared SymbioteOS runtime paths, model discovery, and static slot definitions."""
from __future__ import annotations

import os
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_HOME = Path.home()
_SCRATCH = _HOME / ".gemini" / "antigravity" / "scratch"
SYMB_DIR = Path(os.environ.get("SYMBIOTE_DATA_DIR", str(_SCRATCH / "symbiote-ai-v1")))


def _discover_phase_attn_server(env: dict[str, str] | None = None) -> Path | None:
    """Discover local PhaseAttn Engine v6.0 Vulkan llama-server binary (graceful None if absent)."""
    src = os.environ if env is None else env
    raw_env = str(src.get("SYMBIOTE_PHASE_LLAMA_SERVER", "")).strip()
    if raw_env:
        if raw_env.lower() in ("none", "off", "0", "false"):
            return None
        p_env = Path(raw_env)
        return p_env if p_env.is_file() else None
    candidates = [
        _SCRATCH / "phase-attn-llamacpp" / "build" / "bin" / "llama-server.exe",
        _SCRATCH / "phase-attn-llamacpp" / "build" / "bin" / "Release" / "llama-server.exe",
        _SCRATCH / "phase-attn-llamacpp" / "build" / "bin" / "llama-server",
        _HOME / "models" / "PhaseQwen4-35B-A3B" / "bin" / "llama-server.exe",
        _HOME / "models" / "PhaseQwen4-35B-A3B" / "bin" / "llama-server",
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def _discover_phase_qwen4_gguf(env: dict[str, str] | None = None) -> Path | None:
    """Discover local PhaseQwen4-35B-A3B Engine v6.0 GGUF shard 1 (graceful None if absent)."""
    src = os.environ if env is None else env
    raw_env = str(src.get("SYMBIOTE_PHASE_QWEN4_GGUF", "")).strip()
    if raw_env:
        if raw_env.lower() in ("none", "off", "0", "false"):
            return None
        p_env = Path(raw_env)
        return p_env if p_env.is_file() else None
    candidates = [
        _SCRATCH / "phase-qwen4" / "hf_repo" / "gguf" / "PhaseQwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf",
        _HOME / "models" / "PhaseQwen4-35B-A3B" / "gguf" / "PhaseQwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf",
        _SCRATCH / "models" / "PhaseQwen4-35B-A3B" / "PhaseQwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf",
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def _discover_phase_qwen4_vmean(env: dict[str, str] | None = None, model_gguf: Path | str | None = None) -> Path | None:
    """Discover local PhaseQwen4 zero-leak Value mean calibration file (graceful None if absent)."""
    src = os.environ if env is None else env
    for key in ("PHASEATTN_V_MEAN_FILE", "SYMBIOTE_PHASE_VMEAN"):
        raw_env = str(src.get(key, "")).strip()
        if raw_env:
            if raw_env.lower() in ("none", "off", "0", "false"):
                return None
            p_env = Path(raw_env)
            return p_env if p_env.is_file() else None
    candidates: list[Path] = []
    if model_gguf is not None:
        try:
            candidates.append(Path(model_gguf).resolve().parent / "phase_qwen4_vmean_noleak.bin")
        except Exception:
            pass
    candidates.extend([
        _SCRATCH / "phase-qwen4" / "hf_repo" / "gguf" / "phase_qwen4_vmean_noleak.bin",
        _HOME / "models" / "PhaseQwen4-35B-A3B" / "gguf" / "phase_qwen4_vmean_noleak.bin",
    ])
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def _discover_phase_qwen4_swarm_lora(env: dict[str, str] | None = None) -> Path | None:
    """Discover local KV-Invariant Q/O swarm specialist LoRA GGUF (graceful None if absent)."""
    src = os.environ if env is None else env
    raw_env = str(src.get("SYMBIOTE_SWARM_LORA_GGUF", "")).strip()
    if raw_env:
        if raw_env.lower() in ("none", "off", "0", "false"):
            return None
        p_env = Path(raw_env)
        return p_env if p_env.is_file() else None
    candidates = [
        _SCRATCH / "phase-qwen4" / "hf_repo" / "adapters" / "PhaseQwen4-35B-QO-Swarm-Specialist.gguf",
        _HOME / "models" / "PhaseQwen4-35B-A3B" / "adapters" / "PhaseQwen4-35B-QO-Swarm-Specialist.gguf",
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def _discover_phase_gemma4_26b_a4b_gguf(env: dict[str, str] | None = None) -> Path | None:
    """Discover optional local Gemma 4 26B-A4B MoE GGUF (graceful None if absent)."""
    src = os.environ if env is None else env
    raw_env = str(src.get("SYMBIOTE_GEMMA4_26B_GGUF", "")).strip()
    if raw_env:
        if raw_env.lower() in ("none", "off", "0", "false"):
            return None
        p_env = Path(raw_env)
        return p_env if p_env.is_file() else None
    search_dirs = [
        _SCRATCH / "phase-gemma4" / "models",
        _HOME / "models" / "PhaseGemma4-26B-A4B",
    ]
    for d in search_dirs:
        if d.is_dir():
            for p in sorted(d.glob("*26[bB]*[aA]4[bB]*.gguf")):
                if p.is_file():
                    return p
    return None


def _discover_phase_glimmer_30b_gguf(env: dict[str, str] | None = None) -> Path | None:
    """Discover optional local Meta Muse-Glimmer-1.5-30B GGUF (graceful None if absent)."""
    src = os.environ if env is None else env
    raw_env = str(src.get("SYMBIOTE_GLIMMER_30B_GGUF", "")).strip()
    if raw_env:
        if raw_env.lower() in ("none", "off", "0", "false"):
            return None
        p_env = Path(raw_env)
        return p_env if p_env.is_file() else None
    search_dirs = [
        _SCRATCH / "phase-glimmer" / "models",
        _HOME / "models" / "PhaseGlimmer-30B",
    ]
    for d in search_dirs:
        if d.is_dir():
            for p in sorted(d.glob("*Glimmer*30B*.gguf")):
                if p.is_file() and "dflash" not in p.name.lower():
                    return p
    return None


def _discover_glimmer_dflash2_draft_gguf(env: dict[str, str] | None = None) -> Path | None:
    """Discover optional local DFlash-2 draft GGUF for Muse-Glimmer-1.5-30B."""
    src = os.environ if env is None else env
    raw_env = str(src.get("SYMBIOTE_GLIMMER_DRAFT_GGUF", "")).strip()
    if raw_env:
        if raw_env.lower() in ("none", "off", "0", "false"):
            return None
        p_env = Path(raw_env)
        return p_env if p_env.is_file() else None
    search_dirs = [
        _SCRATCH / "phase-glimmer" / "models",
        _HOME / "PEGASUS" / "models" / "drafts",
    ]
    for d in search_dirs:
        if d.is_dir():
            for p in sorted(d.glob("*dflash*Glimmer*.gguf")):
                if p.is_file():
                    return p
    return None


PHASE_ATTN_SRV_EXE: Path | None = _discover_phase_attn_server()
PHASE_QWEN4_GGUF: Path | None = _discover_phase_qwen4_gguf()
PHASE_QWEN4_VMEAN: Path | None = _discover_phase_qwen4_vmean(model_gguf=PHASE_QWEN4_GGUF)
PHASE_QWEN4_SWARM_LORA: Path | None = _discover_phase_qwen4_swarm_lora()
PHASE_GEMMA4_26B_GGUF: Path | None = _discover_phase_gemma4_26b_a4b_gguf()
PHASE_GLIMMER_30B_GGUF: Path | None = _discover_phase_glimmer_30b_gguf()
GLIMMER_DFLASH2_GGUF: Path | None = _discover_glimmer_dflash2_draft_gguf()
PHASE_QWEN4_ENGINE_V6_READY: bool = bool(PHASE_ATTN_SRV_EXE is not None and PHASE_QWEN4_GGUF is not None)
PHASE_ATTN_ENGINE_V8_READY: bool = bool(
    PHASE_ATTN_SRV_EXE is not None
    and (PHASE_ATTN_SRV_EXE.parent / "ggml-vulkan.dll").is_file()
)


def _discover_llama_server() -> str:
    env_bin = os.environ.get("SYMBIOTE_LLAMA_SERVER", "").strip()
    if env_bin:
        return env_bin
    prof = os.environ.get("SYMBIOTE_MODEL_PROFILE", "auto").strip().lower()
    if prof != "stock" and PHASE_QWEN4_ENGINE_V6_READY and PHASE_ATTN_SRV_EXE is not None:
        return str(PHASE_ATTN_SRV_EXE)
    cands = [p for p in _HOME.glob("*/runtime/llama*/llama-server.exe") if p.is_file()]
    if cands:
        # Prefer Qwen4-capable builds first, then newest build folder name
        cands.sort(key=lambda p: ("qwen4" in p.parent.name.lower(), p.parent.name.lower()), reverse=True)
        return str(cands[0])
    return "llama-server"


QWEN4_SRV_EXE = _discover_llama_server()
_CORTEX_V2_GGUF = Path(
    os.environ.get(
        "SYMBIOTE_GGUF_V2",
        str(_SCRATCH / "qwen4-cortex-v2" / "hf_release" / "gguf" / "Qwen4-35B-A3B-CORTEX-v2-Q4_K_M-00001-of-00003.gguf"),
    )
)
_BASE_QWEN4_GGUF = Path(
    os.environ.get(
        "SYMBIOTE_GGUF_BASE",
        str(_SCRATCH / "qwen4-cortex-v1" / "work" / "Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf"),
    )
)
_REQ_PROFILE = os.environ.get("SYMBIOTE_MODEL_PROFILE", "auto").strip().lower()
if _REQ_PROFILE != "stock" and PHASE_QWEN4_ENGINE_V6_READY and PHASE_QWEN4_GGUF is not None:
    QWEN4_GGUF = PHASE_QWEN4_GGUF
    QWEN4_HOST_LABEL = "PhaseQwen4-35B-A3B (Engine v6.0)"
elif _CORTEX_V2_GGUF.exists():
    QWEN4_GGUF = _CORTEX_V2_GGUF
    QWEN4_HOST_LABEL = "Qwen4-35B-A3B-CORTEX-v2"
else:
    QWEN4_GGUF = _BASE_QWEN4_GGUF
    QWEN4_HOST_LABEL = "Qwen4-35B-A3B"
QWEN4_PORT = 18790
GEMMA4_SECONDARY_PORT = 18791


def resolve_bicameral_config(env: dict[str, str] | None = None) -> dict[str, object]:
    """
    Resolve strictly opt-in Bicameral Dual-Model configuration (`SYMBIOTE_BICAMERAL=1`).
    Default is `enabled=False` so single-owner Exclusive-GPU `PhaseQwen4-35B-A3B` stays
    untouched unless explicitly opted in on a >= 48 GiB VRAM host (e.g. 64 GB Z13).
    """
    src = os.environ if env is None else env
    raw_on = str(src.get("SYMBIOTE_BICAMERAL", "0")).strip().lower()
    enabled = raw_on in ("1", "true", "yes", "on")
    try:
        sec_port = int(src.get("SYMBIOTE_SECONDARY_PORT", str(GEMMA4_SECONDARY_PORT)))
    except Exception:
        sec_port = GEMMA4_SECONDARY_PORT
    try:
        max_bud = float(src.get("SYMBIOTE_BICAMERAL_MAX_VRAM_GIB", "48.0"))
    except Exception:
        max_bud = 48.0
    g4_path = _discover_phase_gemma4_26b_a4b_gguf(env)
    return {
        "enabled": enabled,
        "primary_port": QWEN4_PORT,
        "secondary_port": sec_port,
        "secondary_family": "gemma4",
        "secondary_gguf_ready": bool(g4_path is not None and g4_path.is_file()),
        "secondary_tier_mode": str(src.get("SYMBIOTE_SECONDARY_TIER_MODE", "3tier")).strip() or "3tier",
        "secondary_lse_bias": str(src.get("SYMBIOTE_SECONDARY_LSE_BIAS", "auto")).strip() or "auto",
        "max_vram_budget_gib": max_bud,
    }


def _discover_dflash2_draft_gguf(env: dict[str, str] | None = None) -> Path | None:
    """Discover local Apache-2.0 DFlash-2 block-diffusion draft GGUF (graceful None if absent)."""
    src = os.environ if env is None else env
    raw_env = str(src.get("SYMBIOTE_DRAFT_GGUF", "")).strip()
    if raw_env:
        if raw_env.lower() in ("none", "off", "0", "false"):
            return None
        p_env = Path(raw_env)
        return p_env if p_env.is_file() else None
    candidates = [
        _HOME / "PEGASUS" / "models" / "drafts" / "dflash2-Qwen4-35B-A3B-Q8_0.gguf",
        _HOME / "PEGASUS" / "models" / "drafts" / "Qwen4-35B-A3B-DFlash2-Q4_K_M.gguf",
        _SCRATCH / "models" / "drafts" / "dflash2-Qwen4-35B-A3B-Q8_0.gguf",
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


QWEN4_DFLASH2_GGUF: Path | None = _discover_dflash2_draft_gguf()

_REPO_SOCKETS_V3 = Path(__file__).resolve().parent.parent / "sockets_v3"
MPU_55B_LAW26_PATH = SYMB_DIR / "sockets_v3" / "qwen4_law26_mpu_15slot.pt"
if not MPU_55B_LAW26_PATH.exists() and (_REPO_SOCKETS_V3 / "qwen4_law26_mpu_15slot.pt").exists():
    MPU_55B_LAW26_PATH = _REPO_SOCKETS_V3 / "qwen4_law26_mpu_15slot.pt"
MPU_55B_PATH = SYMB_DIR / "sockets_v2" / "qwen4_55b" / "ncpu_law18_mpu_15slot_55b_v2.pt"
MPU_MAMBA_PATH = SYMB_DIR / "sockets" / "mamba_130m" / "law18_mpu_10slot.pt"
MPU_MAMBA370_LAW28_PATH = SYMB_DIR / "sockets_v3" / "mamba370m_law28_mpu.pt"
if not MPU_MAMBA370_LAW28_PATH.exists() and (_REPO_SOCKETS_V3 / "mamba370m_law28_mpu.pt").exists():
    MPU_MAMBA370_LAW28_PATH = _REPO_SOCKETS_V3 / "mamba370m_law28_mpu.pt"
MPU_MAMBA370_PATH = SYMB_DIR / "sockets" / "mamba_370m" / "law24_mpu_15slot.pt"
ORGANS_LIB_DIR = SYMB_DIR / "organs_library"
ORGANS_MANIFEST = ORGANS_LIB_DIR / "manifest.json"
MEMORY_DIR = SYMB_DIR / "memory"
MEDIA_DIR = MEMORY_DIR / "media"
SESSIONS_PATH = MEMORY_DIR / "sessions.json"
MERKLE_LEDGER_PATH = MEMORY_DIR / "merkle_ledger.jsonl"
SEMANTIC_MEM_PATH = MEMORY_DIR / "semantic_memory.json"
CALIBRATION_LOG_PATH = MEMORY_DIR / "calibration_log.json"
INTENT_LOG_PATH = MEMORY_DIR / "intent_log.json"

HOST = "127.0.0.1"
PORT = 8789
PORTAL_HTML_PATH = Path(__file__).resolve().parent / "portal" / "index.html"

SLOT_NAMES_15 = [
    "QuietChat", "DyckStack", "SE2_Nav", "Z2_WebOfLies", "Sinf_Track",
    "BoolEval", "ArithEval", "IntervalB24", "ObjCount", "PosetCSP",
    "DateCalc", "WordSort", "MultiStep", "Organ16_Py", "Organ17_CSP",
]

