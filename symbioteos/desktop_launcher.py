"""
SymbioteOS Native Desktop App Launcher & Pure-NumPy Multi-Res Icon Generator.

Provides a zero-console, native-feeling desktop experience on Windows (and clean
cross-platform fallback on macOS/Linux):
  - Generates a crisp multi-resolution RGBA Windows icon (`symbioteos.ico`,
    16..256 px) using pure NumPy + zlib with zero external image dependencies.
  - `launch_desktop_app()` checks if SymbioteOS is already listening on
    `127.0.0.1:8789`; if not, starts the server silently (`pythonw.exe`,
    `CREATE_NO_WINDOW`, logging to `%LOCALAPPDATA%/SymbioteOS/symbioteos.log`)
    with a singleton boot lock to protect Exclusive-GPU safety, then opens a
    standalone frameless app window (Edge/Chrome `--app=` mode) with an instant
    animated splash screen that smoothly transitions to the live portal.
  - `install_desktop_shortcut()` creates a native `SymbioteOS.lnk` shortcut on
    the active Windows Desktop (including OneDrive-redirected Desktop folders).
"""
from __future__ import annotations

import os
import struct
import subprocess
import sys
import time
import urllib.request
import webbrowser
import zlib
from pathlib import Path
from typing import Optional

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
PORTAL_DIR = Path(__file__).resolve().parent / "portal"
ICON_PATH = PORTAL_DIR / "symbioteos.ico"
BOOT_HTML_PATH = PORTAL_DIR / "booting.html"


# =============================================================================
# 1. PURE-NUMPY 32-BIT RGBA PNG & WINDOWS MULTI-RES .ICO GENERATOR
# =============================================================================

def _encode_rgba_png(rgba: np.ndarray) -> bytes:
    """Encode an [H, W, 4] uint8 RGBA array into a valid PNG byte stream."""
    h, w, c = rgba.shape
    assert c == 4
    raw_rows = b"".join(b"\x00" + rgba[y].tobytes() for y in range(h))
    compressed = zlib.compress(raw_rows, level=9)

    def _chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)  # 8-bit RGBA
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", compressed)
        + _chunk(b"IEND", b"")
    )


def _render_icon_rgba(size: int) -> np.ndarray:
    """
    Procedurally render the SymbioteOS emblem at `size x size` RGBA:
      - Obsidian rounded squircle badge with subtle sapphire rim highlight
      - Concentric Lorentzian Poincare hyperbolic rings
      - Glowing dual-species cyan (Qwen4) & amber (Mamba) orbital arcs
      - Luminous central iris + Einstein Midpoint violet accent node
    """
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    u = (xx + 0.5) / size * 2.0 - 1.0  # [-1, 1]
    v = (yy + 0.5) / size * 2.0 - 1.0  # [-1, 1]
    r = np.sqrt(u * u + v * v)
    ang = np.arctan2(v, u)

    # Smooth squircle SDF (superellipse p=4.6) for crisp modern desktop app icon
    sq = (np.abs(u) ** 4.6 + np.abs(v) ** 4.6) ** (1.0 / 4.6)
    aa = max(1.8 / size, 0.015)
    alpha = np.clip((0.94 - sq) / aa, 0.0, 1.0)

    # Deep obsidian radial gradient backdrop
    bg_r = 7.0 + 14.0 * np.exp(-2.0 * r * r) + 10.0 * np.clip(-v, 0.0, 1.0)
    bg_g = 11.0 + 24.0 * np.exp(-1.9 * r * r) + 14.0 * np.clip(-v, 0.0, 1.0)
    bg_b = 22.0 + 48.0 * np.exp(-1.6 * r * r) + 26.0 * np.clip(-u * 0.5 - v * 0.5, 0.0, 1.0)

    # Outer cyan-indigo squircle rim highlight
    rim = np.exp(-((sq - 0.90) / (0.045 + 0.6 / size)) ** 2)
    bg_r += rim * 42.0
    bg_g += rim * 128.0
    bg_b += rim * 210.0

    # Concentric Poincare hyperbolic rings (L2 outer, L1 mid)
    ring_outer = np.exp(-((r - 0.67) / (0.032 + 0.5 / size)) ** 2)
    ring_mid = np.exp(-((r - 0.44) / (0.024 + 0.4 / size)) ** 2)
    # Dual-species angular tint: cyan on upper-left, warm amber on lower-right
    cyan_w = 0.5 + 0.5 * np.cos(ang + 2.35)
    amber_w = 1.0 - cyan_w

    bg_r += ring_outer * (56.0 * cyan_w + 245.0 * amber_w) * 0.92
    bg_g += ring_outer * (189.0 * cyan_w + 158.0 * amber_w) * 0.92
    bg_b += ring_outer * (248.0 * cyan_w + 28.0 * amber_w) * 0.92

    bg_r += ring_mid * 135.0 * 0.65
    bg_g += ring_mid * 125.0 * 0.65
    bg_b += ring_mid * 250.0 * 0.72

    # Central glowing iris core (Harmonic H^0 Sheaf nucleus)
    core_halo = np.exp(-((r / 0.24) ** 2))
    core_dot = np.exp(-((r / 0.11) ** 2))
    bg_r += core_halo * 75.0 + core_dot * 175.0
    bg_g += core_halo * 195.0 + core_dot * 235.0
    bg_b += core_halo * 255.0 + core_dot * 255.0

    # Three crisp orbital nodes: Qwen4 (cyan), Mamba (amber), Midpoint (violet)
    nodes = [
        (-0.47, -0.47, (56.0, 215.0, 255.0), 0.115),
        (0.47, 0.47, (255.0, 178.0, 48.0), 0.115),
        (0.42, -0.44, (186.0, 148.0, 255.0), 0.095),
    ]
    for nx, ny, (nr, ng, nb), rad in nodes:
        dn = np.sqrt((u - nx) ** 2 + (v - ny) ** 2)
        glow = np.exp(-((dn / (rad * 1.45)) ** 2))
        solid = np.clip((rad * 0.62 - dn) / aa, 0.0, 1.0)
        bg_r += glow * nr * 0.85 + solid * (255.0 - bg_r) * 0.65
        bg_g += glow * ng * 0.85 + solid * (255.0 - bg_g) * 0.65
        bg_b += glow * nb * 0.85 + solid * (255.0 - bg_b) * 0.65

    out = np.zeros((size, size, 4), dtype=np.uint8)
    out[..., 0] = np.clip(bg_r, 0, 255).astype(np.uint8)
    out[..., 1] = np.clip(bg_g, 0, 255).astype(np.uint8)
    out[..., 2] = np.clip(bg_b, 0, 255).astype(np.uint8)
    out[..., 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    return out


def generate_icon(out_path: Path = ICON_PATH) -> Path:
    """Build a multi-resolution PNG-embedded Windows .ico file (16..256 px)."""
    sizes = (256, 128, 64, 48, 32, 16)
    pngs = [_encode_rgba_png(_render_icon_rgba(sz)) for sz in sizes]

    header = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    entries = []
    for sz, pbytes in zip(sizes, pngs):
        w_b = 0 if sz >= 256 else sz
        h_b = 0 if sz >= 256 else sz
        entries.append(struct.pack("<BBBBHHII", w_b, h_b, 0, 0, 1, 32, len(pbytes), offset))
        offset += len(pbytes)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(header + b"".join(entries) + b"".join(pngs))
    return out_path


# =============================================================================
# 2. SILENT SERVER BOOT + STANDALONE APP WINDOW LAUNCHER
# =============================================================================

def _server_is_up(port: int = 8789, timeout: float = 0.8) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status", timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


def _find_app_browser() -> Optional[Path]:
    candidates = [
        Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Google" / "Chrome" / "Application" / "chrome.exe",
        Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")) / "Google" / "Chrome" / "Application" / "chrome.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Google" / "Chrome" / "Application" / "chrome.exe",
    ]
    for c in candidates:
        if c.is_file():
            return c
    return None


def _open_app_window(url: str) -> None:
    browser = _find_app_browser()
    if browser is not None:
        profile_dir = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "SymbioteOS" / "app_profile"
        profile_dir.mkdir(parents=True, exist_ok=True)
        cmd = [
            str(browser),
            f"--app={url}",
            f"--user-data-dir={profile_dir}",
            "--window-size=1360,880",
            "--no-first-run",
            "--no-default-browser-check",
        ]
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0)
        subprocess.Popen(cmd, creationflags=flags, close_fds=True)
    else:
        webbrowser.open(url)


def _start_server_silently(port: int = 8789, mamba_model: str = "state-spaces/mamba-370m-hf") -> None:
    data_dir = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".symbioteos"))) / "SymbioteOS"
    data_dir.mkdir(parents=True, exist_ok=True)
    lock_file = data_dir / "boot.lock"

    # Singleton Exclusive-GPU guard: skip spawning if another boot started within the last 25 seconds
    if lock_file.exists():
        try:
            age = time.time() - lock_file.stat().st_mtime
            if age < 25.0:
                return
        except Exception:
            pass
    try:
        lock_file.write_text(str(os.getpid()), encoding="utf-8")
    except Exception:
        pass

    py_exe = Path(sys.executable)
    pyw = py_exe.with_name("pythonw.exe")
    runner = str(pyw if pyw.is_file() else py_exe)

    env = os.environ.copy()
    env["PYTHONPATH"] = str(REPO_ROOT)
    env["SYMBIOTE_MAMBA_MODEL"] = mamba_model

    log_path = data_dir / "symbioteos.log"
    log_f = open(log_path, "a", encoding="utf-8")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
    subprocess.Popen(
        [runner, "-m", "symbioteos.cli", "serve", "--port", str(port), "--mamba-model", mamba_model],
        cwd=str(REPO_ROOT),
        env=env,
        stdout=log_f,
        stderr=subprocess.STDOUT,
        creationflags=flags,
        close_fds=True,
    )


def launch_desktop_app(port: int = 8789, mamba_model: str = "state-spaces/mamba-370m-hf") -> int:
    """
    Native desktop entry point (called silently by the Desktop shortcut):
      - If SymbioteOS is already running, opens the standalone app window instantly.
      - Otherwise boots the server silently in the background and opens the instant
        animated splash screen that auto-transitions into http://127.0.0.1:<port>.
    """
    if not ICON_PATH.exists():
        generate_icon(ICON_PATH)

    live_url = f"http://127.0.0.1:{port}"
    if _server_is_up(port=port):
        _open_app_window(live_url)
        return 0

    _start_server_silently(port=port, mamba_model=mamba_model)
    if BOOT_HTML_PATH.exists():
        splash_url = BOOT_HTML_PATH.as_uri() + f"?port={port}"
        _open_app_window(splash_url)
    else:
        for _ in range(60):
            if _server_is_up(port=port, timeout=0.6):
                break
            time.sleep(0.5)
        _open_app_window(live_url)
    return 0


# =============================================================================
# 3. WINDOWS DESKTOP SHORTCUT INSTALLER (ONEDRIVE-AWARE, ZERO HARDCODED PATHS)
# =============================================================================

def _resolve_active_desktop() -> Path:
    if os.name == "nt":
        try:
            out = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"],
                text=True,
                timeout=8,
            ).strip()
            if out and Path(out).is_dir():
                return Path(out)
        except Exception:
            pass
    cand = Path.home() / "Desktop"
    return cand if cand.is_dir() else Path.home()


def install_desktop_shortcut(port: int = 8789, name: str = "SymbioteOS") -> dict[str, str]:
    """Generate the icon and install a silent native Desktop shortcut."""
    icon_p = generate_icon(ICON_PATH)
    desktop_dir = _resolve_active_desktop()
    py_exe = Path(sys.executable)
    pyw = py_exe.with_name("pythonw.exe")
    target = str(pyw if pyw.is_file() else py_exe)

    if os.name == "nt":
        lnk_path = desktop_dir / f"{name}.lnk"
        # Build shortcut via WScript.Shell cleanly with zero console window (WindowStyle = 7)
        ps_script = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$sc = $ws.CreateShortcut('{str(lnk_path).replace(chr(39), chr(39)*2)}'); "
            f"$sc.TargetPath = '{target.replace(chr(39), chr(39)*2)}'; "
            f"$sc.Arguments = '-m symbioteos.cli launch --port {int(port)}'; "
            f"$sc.WorkingDirectory = '{str(REPO_ROOT).replace(chr(39), chr(39)*2)}'; "
            f"$sc.IconLocation = '{str(icon_p).replace(chr(39), chr(39)*2)},0'; "
            "$sc.Description = 'SymbioteOS v22.0 - Local Glass-Box Cognitive OS'; "
            "$sc.WindowStyle = 7; "
            "$sc.Save()"
        )
        subprocess.check_call(["powershell", "-NoProfile", "-Command", ps_script], timeout=15)
        return {
            "ok": "true",
            "shortcut": str(lnk_path),
            "icon": str(icon_p),
            "runner": target,
            "desktop": str(desktop_dir),
        }

    # Cross-platform POSIX .desktop fallback
    desk_file = desktop_dir / f"{name}.desktop"
    desk_file.write_text(
        f"[Desktop Entry]\nType=Application\nName={name}\n"
        f"Exec={target} -m symbioteos.cli launch --port {int(port)}\n"
        f"Path={REPO_ROOT}\nTerminal=false\n",
        encoding="utf-8",
    )
    return {"ok": "true", "shortcut": str(desk_file), "icon": str(icon_p), "runner": target, "desktop": str(desktop_dir)}
