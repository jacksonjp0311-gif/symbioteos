"""
Local HTTP, filesystem, checkpoint, and outbound-fetch security helpers for SymbioteOS.

Covers:
  * DNS-rebinding defense   : strict Host header pinning to loopback + exact bound port.
  * CSRF / cross-port guard : strict Origin pinning to this server's exact bound port,
                              Fetch Metadata cross-site blocking, and per-session token checks.
  * Path traversal defense  : strict organ-name regex and safe_resolve_under (is_relative_to +
                              symlink rejection).
  * Safe checkpoint loading : safe_torch_load using weights_only=True with minimal numpy scalar
                              safe_globals (never falls back to weights_only=False).
  * HF X-Ray fetch guard    : strict repo_id/shard validation, bounded reads, and HTTPS-only
                              redirect validation blocking loopback/private/metadata IPs.
  * Child env scrubbing     : strips secret API keys/tokens before running workspace pytest.

Pure stdlib (torch/numpy imported lazily inside safe_torch_load).
"""
from __future__ import annotations

import ctypes
import hmac
import ipaddress
import os
import posixpath
import re
import socket
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Mapping

LOOPBACK_HOSTNAMES = frozenset({"127.0.0.1", "localhost", "::1"})

ORGAN_NAME_RE = re.compile(r"^[A-Za-z0-9_]{1,64}$")
HF_REPO_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}/[A-Za-z0-9._-]{1,128}$")
HF_SHARD_SEG_RE = re.compile(r"^[A-Za-z0-9._-]{1,160}$")

ALLOWED_HF_REDIRECT_SUFFIXES = (
    "huggingface.co",
    "hf.co",
    "cloudfront.net",
    "amazonaws.com",
)

MAX_JSON_BODY_BYTES = 16 * 1024 * 1024  # 16 MiB cap on POST JSON payloads
MAX_QR_DECOMPRESSED_BYTES = 256 * 1024  # 256 KiB cap against zlib bombs
MAX_HF_INDEX_BYTES = 32 * 1024 * 1024   # 32 MiB cap on HF index JSON
MAX_HF_HEADER_BYTES = 64 * 1024 * 1024  # 64 MiB cap on safetensors JSON header
MAX_HF_TENSOR_BYTES = 64 * 1024 * 1024  # 64 MiB cap on a single router gate tensor

_SECRET_ENV_SUBSTRINGS = (
    "API_KEY",
    "SECRET",
    "TOKEN",
    "PASSWORD",
    "PASSWD",
    "CREDENTIAL",
    "PRIVATE_KEY",
    "AUTH",
)
_SECRET_ENV_PREFIXES = (
    "OPENAI_",
    "ANTHROPIC_",
    "GEMINI_",
    "GOOGLE_API",
    "HF_",
    "HUGGING_FACE_",
    "GITHUB_",
    "GH_",
    "AWS_",
    "AZURE_",
    "GCP_",
    "ANTIGRAVITY_",
    "SYMBIOTE_IMAGE_API",
)


# =============================================================================
# Host / Origin / Token checks
# =============================================================================

def parse_host_header(host: str) -> tuple[str, int | None] | None:
    """Parse an HTTP Host header into (lowercase hostname without brackets, port|None)."""
    host = (host or "").strip().lower()
    if not host or any(c in host for c in "/\\@ \t?#"):
        return None
    if host.startswith("["):
        end = host.find("]")
        if end < 0:
            return None
        name = host[1:end]
        rest = host[end + 1:]
        if rest and not rest.startswith(":"):
            return None
        port_s = rest[1:] if rest else ""
    else:
        if host.count(":") > 1:
            return None
        name, _, port_s = host.partition(":")
    port: int | None = None
    if port_s:
        if not port_s.isdigit():
            return None
        port = int(port_s)
        if not 0 < port < 65536:
            return None
    if not name:
        return None
    return name, port


def _allowed_hostnames(bound_host: str | None) -> set[str]:
    names = set(LOOPBACK_HOSTNAMES)
    bh = (bound_host or "").strip().lower().strip("[]")
    if bh and bh not in ("0.0.0.0", "::", ""):
        names.add(bh)
    return names


def is_trusted_host(host_header: str | None, server_port: int, *, bound_host: str | None = None) -> bool:
    """True iff Host names a loopback host (or explicit bound host) AND this server's port."""
    parsed = parse_host_header(host_header or "")
    if parsed is None:
        return False
    name, port = parsed
    if name not in _allowed_hostnames(bound_host):
        return False
    effective_port = port if port is not None else 80
    return effective_port == int(server_port)


def trusted_origins(server_port: int, *, bound_host: str | None = None) -> frozenset[str]:
    out: set[str] = set()
    p = int(server_port)
    for name in _allowed_hostnames(bound_host):
        lit = f"[{name}]" if ":" in name else name
        out.add(f"http://{lit}:{p}")
        if p == 80:
            out.add(f"http://{lit}")
    return frozenset(out)


def is_trusted_origin(origin: str | None, server_port: int, *, bound_host: str | None = None) -> bool:
    """Absent Origin -> allowed (non-browser / same-origin GET); null or any other host/port -> rejected."""
    o = (origin or "").strip().lower().rstrip("/")
    if not o:
        return True
    if o == "null":
        return False
    return o in trusted_origins(server_port, bound_host=bound_host)


def is_trusted_local_request(
    headers: Mapping[str, str] | Any,
    server_port: int,
    *,
    bound_host: str | None = None,
) -> bool:
    """Combined DNS-rebinding (Host) + port-pinned Origin + Fetch-Metadata check."""
    if not is_trusted_host(headers.get("Host"), server_port, bound_host=bound_host):
        return False
    if not is_trusted_origin(headers.get("Origin"), server_port, bound_host=bound_host):
        return False
    sfs = (headers.get("Sec-Fetch-Site") or "").strip().lower()
    mode = (headers.get("Sec-Fetch-Mode") or "").strip().lower()
    if sfs == "cross-site" and mode != "navigate":
        return False
    return True


def verify_session_token(headers: Mapping[str, str] | Any, expected_token: str) -> bool:
    """Constant-time verification of the per-session X-Symbiote-Token header."""
    supplied = (headers.get("X-Symbiote-Token") or "").strip()
    if not supplied or not expected_token:
        return False
    return hmac.compare_digest(supplied, expected_token)


# =============================================================================
# Filesystem / Organ-name safety
# =============================================================================

def sanitize_organ_name(name: str) -> str:
    """Validate an organ name strictly against path traversal and unsafe filename characters."""
    s = (name or "").strip()
    if not ORGAN_NAME_RE.fullmatch(s):
        raise ValueError(
            f"Invalid organ name {s!r}: must match ^[A-Za-z0-9_]{{1,64}}$ (no path separators or dots)"
        )
    return s


def safe_resolve_under(base_dir: Path, raw_name: str) -> Path | None:
    """Resolve a single filename strictly inside base_dir, rejecting traversal and symlinks."""
    if not raw_name or "\x00" in raw_name or "/" in raw_name or "\\" in raw_name or ".." in raw_name:
        return None
    base = base_dir.resolve()
    raw_cand = base / raw_name
    if raw_cand.name != raw_name or raw_cand.is_symlink():
        return None
    try:
        resolved = raw_cand.resolve()
    except OSError:
        return None
    if not resolved.is_relative_to(base):
        return None
    if not resolved.is_file():
        return None
    return resolved


# =============================================================================
# Safe checkpoint loading (weights_only=True)
# =============================================================================

def safe_torch_load(path: Any, map_location: Any = "cpu") -> Any:
    """
    Load a PyTorch checkpoint with weights_only=True (blocks arbitrary pickle code execution).

    If a legacy checkpoint carries numpy scalar/dtype metadata, retry with ONLY those minimal
    numpy reconstructors via torch.serialization.safe_globals. Never falls back to weights_only=False.
    """
    import pickle

    import torch

    try:
        return torch.load(str(path), map_location=map_location, weights_only=True)
    except pickle.UnpicklingError as exc:
        if "numpy" not in str(exc):
            raise
        import numpy as np

        np_core = getattr(np, "_core", None) or getattr(np, "core")
        allow: list[Any] = [np_core.multiarray.scalar, np.dtype]
        for nm in ("Float64DType", "Float32DType", "Float16DType", "Int64DType", "Int32DType", "BoolDType"):
            dt_cls = getattr(getattr(np, "dtypes", None), nm, None)
            if dt_cls is not None:
                allow.append(dt_cls)
        with torch.serialization.safe_globals(allow):
            return torch.load(str(path), map_location=map_location, weights_only=True)


# =============================================================================
# Hugging Face remote X-Ray URL & redirect safety
# =============================================================================

def validate_hf_repo_id(repo_id: str) -> str:
    s = (repo_id or "").strip()
    if not HF_REPO_ID_RE.fullmatch(s) or ".." in s:
        raise ValueError(f"Invalid Hugging Face repo_id: {s!r}")
    return s


def validate_hf_shard_name(shard: str) -> str:
    s = (shard or "").strip()
    if not s or s.startswith("/") or "\\" in s or ":" in s or "?" in s or "#" in s or "\x00" in s:
        raise ValueError(f"Invalid Hugging Face shard path: {s!r}")
    parts = s.split("/")
    if any((not p or p in (".", "..") or not HF_SHARD_SEG_RE.fullmatch(p)) for p in parts):
        raise ValueError(f"Invalid Hugging Face shard segment: {s!r}")
    norm = posixpath.normpath(s)
    if norm.startswith("..") or norm.startswith("/"):
        raise ValueError(f"Unsafe Hugging Face shard path: {s!r}")
    return norm


def _is_forbidden_remote_ip(ip: ipaddress._BaseAddress) -> bool:
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return bool(
        ip.is_loopback
        or ip.is_private
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_unspecified
        or ip.is_reserved
    )


def validate_hf_redirect_url(url: str, *, resolve: bool = True) -> str:
    """Allow HTTPS redirects ONLY to verified Hugging Face / CDN hosts resolving to public IPs."""
    parts = urllib.parse.urlsplit((url or "").strip())
    if parts.scheme.lower() != "https":
        raise ValueError(f"Blocked non-HTTPS redirect: {parts.scheme}")
    host = (parts.hostname or "").strip().lower()
    if not host:
        raise ValueError("Blocked redirect without hostname")
    if not any(host == suf or host.endswith("." + suf) for suf in ALLOWED_HF_REDIRECT_SUFFIXES):
        raise ValueError(f"Blocked redirect to untrusted host: {host}")
    try:
        ip_lit = ipaddress.ip_address(host)
    except ValueError:
        ip_lit = None
    if ip_lit is not None:
        raise ValueError("Blocked redirect to IP literal")
    if resolve:
        try:
            infos = socket.getaddrinfo(host, parts.port or 443, proto=socket.IPPROTO_TCP)
        except OSError:
            infos = []
        for info in infos:
            try:
                ip_obj = ipaddress.ip_address(str(info[4][0]).split("%", 1)[0])
            except ValueError:
                continue
            if _is_forbidden_remote_ip(ip_obj):
                raise ValueError(f"Blocked redirect resolving to non-public IP: {ip_obj}")
    return url


class _SafeHFRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        target = urllib.parse.urljoin(req.full_url, newurl)
        try:
            validate_hf_redirect_url(target)
        except ValueError as exc:
            raise urllib.error.HTTPError(req.full_url, code, f"Redirect blocked: {exc}", headers, fp) from None
        return super().redirect_request(req, fp, code, msg, headers, target)


SAFE_HF_OPENER = urllib.request.build_opener(_SafeHFRedirectHandler)


def read_bounded(resp: Any, max_bytes: int) -> bytes:
    """Read at most max_bytes from an HTTP response, raising ValueError if truncated/oversized."""
    data = resp.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError(f"Remote response exceeded {max_bytes} byte limit")
    return data


# =============================================================================
# Subprocess environment scrubbing
# =============================================================================

def scrub_subprocess_env(
    base_env: Mapping[str, str] | None = None,
    extra: Mapping[str, str] | None = None,
) -> dict[str, str]:
    """Return a copy of base_env with API keys, tokens, and cloud credentials removed."""
    src = os.environ if base_env is None else base_env
    clean: dict[str, str] = {}
    for k, v in src.items():
        ku = k.upper()
        if any(ku.startswith(pref) for pref in _SECRET_ENV_PREFIXES):
            continue
        if any(sub in ku for sub in _SECRET_ENV_SUBSTRINGS):
            continue
        clean[k] = str(v)
    if extra:
        for k, v in extra.items():
            clean[k] = str(v)
    return clean


# =============================================================================
# Silent Windows subprocess & orphan-proof Job Object helpers
# =============================================================================

def silent_subprocess_kwargs(*, new_process_group: bool = False) -> dict[str, Any]:
    """
    Return platform-safe kwargs that guarantee ZERO flashing console windows
    on Windows (CREATE_NO_WINDOW + STARTF_USESHOWWINDOW/SW_HIDE) without
    combining conflicting DETACHED_PROCESS flags. Returns {} on POSIX.
    """
    if os.name != "nt":
        return {}
    flags = int(getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000))
    if new_process_group:
        flags |= int(getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200))
    si = subprocess.STARTUPINFO()
    si.dwFlags |= int(getattr(subprocess, "STARTF_USESHOWWINDOW", 0x00000001))
    si.wShowWindow = int(getattr(subprocess, "SW_HIDE", 0))
    return {"creationflags": flags, "startupinfo": si}


def is_pid_alive(pid: int) -> bool:
    """Return True iff the given OS process ID is currently running."""
    try:
        pid = int(pid)
    except Exception:
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        try:
            k32 = ctypes.windll.kernel32
            PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            STILL_ACTIVE = 259
            h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
            if not h:
                return False
            try:
                code = ctypes.c_ulong(0)
                if k32.GetExitCodeProcess(h, ctypes.byref(code)):
                    return int(code.value) == STILL_ACTIVE
                return False
            finally:
                k32.CloseHandle(h)
        except Exception:
            return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def attach_kill_on_close_job(proc: subprocess.Popen[Any]) -> int | None:
    """
    Bind a Windows child process (e.g. llama-server.exe) to an anonymous Job
    Object with JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE so the child is guaranteed
    to terminate if the parent server crashes or exits unexpectedly.
    """
    if os.name != "nt" or proc is None:
        return None
    try:
        k32 = ctypes.windll.kernel32
        job = k32.CreateJobObjectW(None, None)
        if not job:
            return None

        class _IO_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("ReadOperationCount", ctypes.c_uint64),
                ("WriteOperationCount", ctypes.c_uint64),
                ("OtherOperationCount", ctypes.c_uint64),
                ("ReadTransferCount", ctypes.c_uint64),
                ("WriteTransferCount", ctypes.c_uint64),
                ("OtherTransferCount", ctypes.c_uint64),
            ]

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
        k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info))
        if not k32.AssignProcessToJobObject(job, int(proc._handle)):
            k32.CloseHandle(job)
            return None
        return int(job)
    except Exception:
        return None


def close_job_handle(job_handle: int | None) -> None:
    if os.name == "nt" and job_handle:
        try:
            ctypes.windll.kernel32.CloseHandle(int(job_handle))
        except Exception:
            pass
