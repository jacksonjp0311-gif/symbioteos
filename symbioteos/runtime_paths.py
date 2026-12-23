"""Shared SymbioteOS runtime paths, model discovery, and static slot definitions."""
from __future__ import annotations

import os
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_HOME = Path.home()
_SCRATCH = _HOME / ".gemini" / "antigravity" / "scratch"
SYMB_DIR = Path(os.environ.get("SYMBIOTE_DATA_DIR", str(_SCRATCH / "symbiote-ai-v1")))


def _discover_llama_server() -> str:
    env_bin = os.environ.get("SYMBIOTE_LLAMA_SERVER", "").strip()
    if env_bin:
        return env_bin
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
QWEN4_GGUF = _CORTEX_V2_GGUF if _CORTEX_V2_GGUF.exists() else _BASE_QWEN4_GGUF
QWEN4_HOST_LABEL = "Qwen4-35B-A3B-CORTEX-v2" if QWEN4_GGUF == _CORTEX_V2_GGUF else "Qwen4-35B-A3B"
QWEN4_PORT = 18790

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

