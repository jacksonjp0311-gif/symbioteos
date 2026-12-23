"""Clean-room standalone security, path jailing, SHA-256 verification, and silent Job Object execution."""
from __future__ import annotations

import ctypes
import hashlib
import os
import re
import subprocess
from pathlib import Path
from typing import Any

ALLOWED_WEIGHT_EXTS: frozenset[str] = frozenset({".gguf", ".safetensors", ".onnx"})
FORBIDDEN_PICKLE_EXTS: frozenset[str] = frozenset({".ckpt", ".pkl", ".pickle", ".pt", ".pth", ".bin"})
ALLOWED_MEDIA_EXTS: frozenset[str] = frozenset({".png", ".jpg", ".jpeg", ".webp", ".mp4", ".webm", ".gif", ".wav", ".json"})

_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
_SAFE_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

CREATE_NO_WINDOW = 0x08000000


def is_safe_filename(name: str) -> bool:
    """Validate a single path segment without traversal or shell characters."""
    if not name or "/" in name or "\\" in name or ".." in name:
        return False
    return bool(_SAFE_ID_RE.match(name))


def safe_resolve_under(base_dir: Path, rel_or_name: str) -> Path:
    """Resolve a path strictly inside base_dir, rejecting symlinks or parent traversal."""
    root = base_dir.resolve()
    raw = str(rel_or_name or "").strip().lstrip("/\\")
    if not raw or "\x00" in raw:
        raise ValueError("Empty or null path rejected")
    cand = (root / raw).resolve()
    try:
        cand.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"Path escape rejected: {rel_or_name}") from exc
    return cand


def validate_safe_weight_path(path: Path) -> Path:
    """Enforce zero-pickle weight policy: strictly .gguf, .safetensors, or .onnx only."""
    p = Path(path)
    ext = p.suffix.lower()
    if ext in FORBIDDEN_PICKLE_EXTS:
        raise ValueError(
            f"Security rejection: pickle/checkpoint format '{ext}' is forbidden ({p.name}). "
            "Only pure tensor formats (.gguf, .safetensors, .onnx) are permitted."
        )
    if ext not in ALLOWED_WEIGHT_EXTS:
        raise ValueError(f"Unsupported weight extension '{ext}' ({p.name}). Permitted: {sorted(ALLOWED_WEIGHT_EXTS)}")
    return p


def sha256_file(path: Path, chunk_bytes: int = 1024 * 1024) -> str:
    """Compute lowercase SHA-256 hex digest of a file in streaming chunks."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            buf = fh.read(chunk_bytes)
            if not buf:
                break
            h.update(buf)
    return h.hexdigest().lower()


def verify_sha256(path: Path, expected_sha256: str) -> bool:
    """Verify exact SHA-256 match against a 64-char hex digest."""
    exp = str(expected_sha256 or "").strip().lower()
    if not _SAFE_SHA256_RE.match(exp):
        raise ValueError(f"Invalid SHA-256 pin format: {expected_sha256!r}")
    if not path.is_file():
        return False
    return sha256_file(path) == exp


def silent_subprocess_kwargs() -> dict[str, Any]:
    """Return subprocess.Popen kwargs that guarantee zero visible console windows on Windows."""
    if os.name != "nt":
        return {}
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 0
    return {
        "creationflags": CREATE_NO_WINDOW,
        "startupinfo": si,
    }


def cpu_only_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    """Return environment dict preserving 0.0 MB Python GPU VRAM isolation (Win32 ROCm requires '-1')."""
    env = dict(os.environ)
    env["HIP_VISIBLE_DEVICES"] = "-1"
    env["CUDA_VISIBLE_DEVICES"] = "-1"
    env["ROCR_VISIBLE_DEVICES"] = "-1"
    if extra:
        env.update(extra)
    return env


def vulkan_worker_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    """Return clean environment for native C++ Vulkan sd-cli/sd-server workers."""
    env = dict(os.environ)
    # Native C++ ggml-vulkan uses Vulkan ICD directly, not HIP/CUDA/ROCR Python bindings.
    env.pop("HIP_VISIBLE_DEVICES", None)
    env.pop("CUDA_VISIBLE_DEVICES", None)
    env.pop("ROCR_VISIBLE_DEVICES", None)
    if extra:
        env.update(extra)
    return env


def attach_kill_on_close_job(proc: subprocess.Popen[Any]) -> int | None:
    """Bind a child process to a Windows Job Object with KILL_ON_JOB_CLOSE so orphans never linger."""
    if os.name != "nt" or proc is None or proc.pid is None:
        return None
    try:
        kernel32 = ctypes.windll.kernel32
        job = kernel32.CreateJobObjectW(None, None)
        if not job:
            return None

        class _IO_COUNTERS(ctypes.Structure):
            _fields_ = [(n, ctypes.c_uint64) for n in (
                "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                "ReadTransferCount", "WriteTransferCount", "OtherTransferCount",
            )]

        class _BASIC_LIMIT(ctypes.Structure):
            _fields_ = [
                ("PerProcessUserTimeLimit", ctypes.c_int64),
                ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", ctypes.c_uint32),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", ctypes.c_uint32),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", ctypes.c_uint32),
                ("SchedulingClass", ctypes.c_uint32),
            ]

        class _EXTENDED_LIMIT(ctypes.Structure):
            _fields_ = [
                ("BasicLimitInformation", _BASIC_LIMIT),
                ("IoInfo", _IO_COUNTERS),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t),
            ]

        info = _EXTENDED_LIMIT()
        info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        ok = kernel32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info))
        if not ok:
            kernel32.CloseHandle(job)
            return None
        h_proc = getattr(proc, "_handle", None)
        if not h_proc:
            kernel32.CloseHandle(job)
            return None
        if not kernel32.AssignProcessToJobObject(job, int(h_proc)):
            kernel32.CloseHandle(job)
            return None
        return int(job)
    except Exception:
        return None


def close_job_handle(job_handle: int | None) -> None:
    """Close a Windows Job Object handle cleanly."""
    if os.name == "nt" and job_handle:
        try:
            ctypes.windll.kernel32.CloseHandle(int(job_handle))
        except Exception:
            pass
