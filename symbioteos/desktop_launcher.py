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

import json
import os
import re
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

from symbioteos.local_security import is_pid_alive, silent_subprocess_kwargs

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

def _data_dir() -> Path:
    d = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".symbioteos"))) / "SymbioteOS"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _server_is_up(port: int = 8789, timeout: float = 0.6) -> bool:
    """Return True if the HTTP server is already bound and answering /api/boot or /api/status."""
    for ep in ("/api/boot", "/api/status"):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}{ep}", timeout=timeout) as r:
                if r.status == 200:
                    return True
        except Exception:
            continue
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


def _ensure_profile_maximized(profile_dir: Path) -> None:
    """Reset any saved cramped/minimized window placement in the standalone app profile to maximized."""
    try:
        pref_path = profile_dir / "Default" / "Preferences"
        if not pref_path.is_file():
            return
        data = json.loads(pref_path.read_text(encoding="utf-8", errors="replace"))
        if not isinstance(data, dict):
            return
        browser_cfg = data.setdefault("browser", {})
        if isinstance(browser_cfg, dict):
            wp = browser_cfg.setdefault("window_placement", {})
            if isinstance(wp, dict):
                wp["maximized"] = True
                wp["left"] = 0
                wp["top"] = 0
                pref_path.write_text(json.dumps(data), encoding="utf-8")
    except Exception:
        pass


def _snap_symbiote_window_fullscreen(timeout_s: float = 4.0) -> bool:
    """On Windows, snap any newly opened SymbioteOS standalone browser window cleanly to maximized full-screen."""
    if os.name != "nt":
        return False
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        SW_RESTORE = 9
        SW_MAXIMIZE = 3
        found_hwnds: list[int] = []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def _enum_cb(hwnd: int, _lparam: int) -> bool:
            if not user32.IsWindowVisible(hwnd):
                return True
            ln = user32.GetWindowTextLengthW(hwnd)
            if ln <= 0:
                return True
            buf = ctypes.create_unicode_buffer(ln + 1)
            user32.GetWindowTextW(hwnd, buf, ln + 1)
            title = buf.value or ""
            if "symbioteos" in title.lower():
                found_hwnds.append(int(hwnd))
            return True

        deadline = time.monotonic() + max(0.5, float(timeout_s))
        dwmapi = getattr(ctypes.windll, "dwmapi", None)
        while time.monotonic() < deadline:
            found_hwnds.clear()
            user32.EnumWindows(_enum_cb, 0)
            if found_hwnds:
                for hwnd in found_hwnds:
                    if user32.IsIconic(hwnd):
                        user32.ShowWindow(hwnd, SW_RESTORE)
                    user32.ShowWindow(hwnd, SW_MAXIMIZE)
                    # Style Win11 DWM caption to Alienware obsidian (#050810) + cyan text if user ever exits fullscreen
                    if dwmapi is not None:
                        try:
                            for attr, val in (
                                (20, 1),           # DWMWA_USE_IMMERSIVE_DARK_MODE
                                (34, 0x00403014),  # DWMWA_BORDER_COLOR
                                (35, 0x00100805),  # DWMWA_CAPTION_COLOR (#050810 BGR)
                                (36, 0x00C4F500),  # DWMWA_TEXT_COLOR (#00f5c4 BGR)
                            ):
                                cval = ctypes.c_int(val)
                                dwmapi.DwmSetWindowAttribute(
                                    wintypes.HWND(hwnd),
                                    wintypes.DWORD(attr),
                                    ctypes.byref(cval),
                                    ctypes.sizeof(cval),
                                )
                        except Exception:
                            pass
                    try:
                        user32.SetForegroundWindow(hwnd)
                    except Exception:
                        pass
                return True
            time.sleep(0.12)
    except Exception:
        pass
    return False


def _open_app_window(url: str) -> None:
    browser = _find_app_browser()
    if browser is not None:
        profile_dir = _data_dir() / "app_profile"
        profile_dir.mkdir(parents=True, exist_ok=True)
        _ensure_profile_maximized(profile_dir)
        cmd = [
            str(browser),
            f"--app={url}",
            f"--user-data-dir={profile_dir}",
            "--start-fullscreen",
            "--start-maximized",
            "--window-position=0,0",
            "--no-first-run",
            "--no-default-browser-check",
        ]
        spawn_kw: dict = {"close_fds": True}
        if os.name == "nt":
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            si.wShowWindow = 3  # SW_SHOWMAXIMIZED
            spawn_kw["startupinfo"] = si
            spawn_kw["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
        subprocess.Popen(cmd, **spawn_kw)
        _snap_symbiote_window_fullscreen(timeout_s=3.5)
    else:
        webbrowser.open(url)


def _read_live_lock_pid(lock_file: Path) -> int | None:
    if not lock_file.exists():
        return None
    try:
        raw = lock_file.read_text(encoding="utf-8", errors="replace").strip()
        if raw.startswith("{"):
            obj = json.loads(raw)
            pid = int(obj.get("pid", 0))
        else:
            pid = int(raw)
        if pid > 0 and is_pid_alive(pid):
            return pid
    except Exception:
        pass
    try:
        lock_file.unlink()
    except Exception:
        pass
    return None


def _start_server_silently(port: int = 8789, mamba_model: str = "state-spaces/mamba-370m-hf") -> None:
    data_dir = _data_dir()
    lock_file = data_dir / "boot.lock"

    # PID-verified Exclusive-GPU singleton guard (never blocks if a prior process crashed!)
    live_pid = _read_live_lock_pid(lock_file)
    if live_pid is not None:
        return

    py_exe = Path(sys.executable)
    pyw = py_exe.with_name("pythonw.exe")
    runner = str(pyw if pyw.is_file() else py_exe)

    env = os.environ.copy()
    env["PYTHONPATH"] = str(REPO_ROOT)
    env["SYMBIOTE_MAMBA_MODEL"] = mamba_model
    env["PYTHONUNBUFFERED"] = "1"

    log_path = data_dir / "symbioteos.log"
    # Cap standalone log size at 2 MB so background runs never bloat disk
    try:
        if log_path.exists() and log_path.stat().st_size > 2 * 1024 * 1024:
            log_path.write_text("", encoding="utf-8")
    except Exception:
        pass
    log_f = open(log_path, "a", encoding="utf-8")
    log_f.write(f"\n=== SymbioteOS v39.0 Silent Boot ({time.strftime('%Y-%m-%d %H:%M:%S')}) port={port} ===\n")
    log_f.flush()
    proc = subprocess.Popen(
        [runner, "-m", "symbioteos.cli", "serve", "--port", str(port), "--mamba-model", mamba_model],
        cwd=str(REPO_ROOT),
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=log_f,
        stderr=subprocess.STDOUT,
        close_fds=True,
        **silent_subprocess_kwargs(new_process_group=True),
    )
    try:
        lock_file.write_text(json.dumps({"pid": proc.pid, "port": int(port), "ts": time.time()}), encoding="utf-8")
    except Exception:
        pass


def stop_desktop_server(port: int = 8789) -> dict[str, str | bool]:
    """Gracefully shut down a running silent SymbioteOS server via authenticated /api/shutdown or PID."""
    base = f"http://127.0.0.1:{port}"
    try:
        html = urllib.request.urlopen(base + "/", timeout=2.0).read().decode("utf-8", errors="replace")
        m = re.search(r'const _t="([^"]+)"', html)
        if m:
            req = urllib.request.Request(
                base + "/api/shutdown",
                data=b"{}",
                headers={"Content-Type": "application/json", "Origin": base, "X-Symbiote-Token": m.group(1)},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=3.0) as r:
                if r.status == 200:
                    return {"ok": True, "method": "graceful_http_shutdown"}
    except Exception:
        pass
    lock_file = _data_dir() / "boot.lock"
    pid = _read_live_lock_pid(lock_file)
    if pid is None and os.name == "nt":
        # Fallback: find any process listening on 127.0.0.1:<port> (e.g. older version without /api/shutdown)
        try:
            out = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command",
                 f"(Get-NetTCPConnection -LocalPort {int(port)} -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty OwningProcess)"],
                text=True,
                timeout=4,
                **silent_subprocess_kwargs(),
            ).strip()
            if out.isdigit() and int(out) > 0:
                pid = int(out)
        except Exception:
            pass
    if pid is not None and os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, **silent_subprocess_kwargs())
        try:
            lock_file.unlink()
        except Exception:
            pass
        return {"ok": True, "method": f"taskkill_pid_{pid}"}
    return {"ok": False, "method": "not_running"}


def launch_desktop_app(port: int = 8789, mamba_model: str = "state-spaces/mamba-370m-hf") -> int:
    """
    Native silent desktop entry point (zero console windows, instant Alienware boot screen):
      - If SymbioteOS is already listening on 127.0.0.1:<port>, opens the standalone app instantly.
      - Otherwise spawns the silent server (pythonw.exe + CREATE_NO_WINDOW + SW_HIDE),
        waits < 1s for instant HTTP bind (/api/boot), and opens http://127.0.0.1:<port>/
        directly so the live Alienware boot cockpit streams real stage telemetry until ready.
    """
    if not ICON_PATH.exists():
        generate_icon(ICON_PATH)

    live_url = f"http://127.0.0.1:{port}/"
    if _server_is_up(port=port):
        _open_app_window(live_url)
        return 0

    _start_server_silently(port=port, mamba_model=mamba_model)
    # Instant HTTP bind typically completes in 1.5s - 4.5s before neural species finish loading!
    for _ in range(80):
        if _server_is_up(port=port, timeout=0.25):
            _open_app_window(live_url)
            return 0
        time.sleep(0.10)

    if BOOT_HTML_PATH.exists():
        _open_app_window(BOOT_HTML_PATH.as_uri() + f"?port={port}")
    else:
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
                **silent_subprocess_kwargs(),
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
            "$sc.Description = 'SymbioteOS v39.0 | Tri-Species XDNA 2 NPU & Living Organism v5 OS'; "
            "$sc.WindowStyle = 7; "
            "$sc.Save()"
        )
        subprocess.check_call(
            ["powershell", "-NoProfile", "-Command", ps_script],
            timeout=15,
            **silent_subprocess_kwargs(),
        )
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
