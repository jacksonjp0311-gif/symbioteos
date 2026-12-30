"""
SymbioteOS Native Desktop App Launcher & Pure-NumPy Multi-Res Icon Generator.

Provides a zero-console, true frameless Alienware desktop experience on Windows
(and clean cross-platform fallback on macOS/Linux):
  - Generates a crisp multi-resolution RGBA Windows icon (`symbioteos.ico`,
    16..256 px) using pure NumPy + zlib with zero external image dependencies.
  - `launch_desktop_app()` checks if SymbioteOS is already listening on
    `127.0.0.1:8789`; if not, starts the server silently (`pythonw.exe`,
    `CREATE_NO_WINDOW`, logging to `%LOCALAPPDATA%/SymbioteOS/symbioteos.log`)
    with a singleton boot lock to protect Exclusive-GPU safety, then opens a
    true frameless native Edge WebView2 Alienware window (zero Windows blue
    title bar, instant obsidian `#050810` surface, native taskbar icon, and
    custom Alienware topbar window actuators) with graceful browser fallback.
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
import urllib.parse
import urllib.request
import webbrowser
import zlib
from pathlib import Path
from typing import Any, Optional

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


def _append_native_shell_param(url: str) -> str:
    """Append shell=native query parameter so the portal activates frameless Alienware controls on frame 0."""
    parsed = urllib.parse.urlsplit(url)
    pairs = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    if not any(k == "shell" for k, _ in pairs):
        pairs.append(("shell", "native"))
    return urllib.parse.urlunsplit((
        parsed.scheme,
        parsed.netloc,
        parsed.path,
        urllib.parse.urlencode(pairs),
        parsed.fragment,
    ))


def _query_primary_work_area_logical() -> tuple[int, int, int, int]:
    """Return DPI-aware primary monitor working area (x, y, w, h) in logical pixels."""
    if os.name != "nt":
        return (0, 0, 1440, 900)
    try:
        import ctypes
        from ctypes import wintypes

        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass
        rect = wintypes.RECT()
        SPI_GETWORKAREA = 0x0030
        if ctypes.windll.user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0):
            try:
                dpi = int(ctypes.windll.user32.GetDpiForSystem()) or 96
            except Exception:
                dpi = 96
            scale = max(1.0, dpi / 96.0)
            lx = int(round(rect.left / scale))
            ly = int(round(rect.top / scale))
            lw = max(960, int(round((rect.right - rect.left) / scale)))
            lh = max(620, int(round((rect.bottom - rect.top) / scale)))
            return (lx, ly, lw, lh)
    except Exception:
        pass
    return (0, 0, 1280, 800)


def _apply_dwm_obsidian_chrome(hwnd: int, *, rounded: bool = False) -> None:
    """Apply Windows 11 DWM obsidian border/dark-mode attributes to a frameless or fallback window."""
    if os.name != "nt" or not hwnd:
        return
    try:
        import ctypes
        from ctypes import wintypes

        dwmapi = getattr(ctypes.windll, "dwmapi", None)
        if dwmapi is None:
            return
        # DWMWA_WINDOW_CORNER_PREFERENCE: 1=DWMWCP_DONOTROUND (maximized/fs), 2=DWMWCP_ROUND (windowed)
        corner = 2 if rounded else 1
        # DWMWA_BORDER_COLOR: obsidian-cyan rim when windowed, DWMWA_COLOR_NONE (0xFFFFFFFE) when maximized/fs
        border = 0x00403014 if rounded else 0xFFFFFFFE
        for attr, val in (
            (20, 1),           # DWMWA_USE_IMMERSIVE_DARK_MODE
            (33, corner),      # DWMWA_WINDOW_CORNER_PREFERENCE
            (34, border),      # DWMWA_BORDER_COLOR
            (35, 0x00100805),  # DWMWA_CAPTION_COLOR (#050810 BGR)
            (36, 0x00C4F500),  # DWMWA_TEXT_COLOR (#00f5c4 BGR)
        ):
            cval = ctypes.c_uint32(val)
            dwmapi.DwmSetWindowAttribute(
                wintypes.HWND(hwnd),
                wintypes.DWORD(attr),
                ctypes.byref(cval),
                ctypes.sizeof(cval),
            )
    except Exception:
        pass


def _ui_shell_lock_path() -> Path:
    return _data_dir() / "ui_shell.lock"


def _focus_existing_native_shell() -> bool:
    """If a native frameless SymbioteOS shell window is already open, restore and focus it cleanly."""
    if os.name != "nt":
        return False
    lock_p = _ui_shell_lock_path()
    if not lock_p.is_file():
        return False
    try:
        obj = json.loads(lock_p.read_text(encoding="utf-8", errors="replace"))
        pid = int(obj.get("pid", 0))
        hwnd = int(obj.get("hwnd", 0))
        if pid > 0 and hwnd > 0 and is_pid_alive(pid):
            import ctypes

            user32 = ctypes.windll.user32
            if user32.IsWindow(hwnd):
                if user32.IsIconic(hwnd):
                    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
                else:
                    user32.ShowWindow(hwnd, 5)  # SW_SHOW
                user32.SetForegroundWindow(hwnd)
                return True
    except Exception:
        pass
    try:
        lock_p.unlink()
    except Exception:
        pass
    return False


class SymbioteWindowBridge:
    """JS-to-Python native frameless Alienware window controller exposed as window.pywebview.api."""

    def __init__(self) -> None:
        self._win: Any = None
        self._maximized: bool = True
        self._fullscreen: bool = False

    def attach(self, win: Any) -> None:
        self._win = win

    def _get_form_and_hwnd(self) -> tuple[Any, int]:
        if self._win is None:
            return (None, 0)
        form = getattr(self._win, "native", None)
        if form is None:
            return (None, 0)
        try:
            hwnd = int(form.Handle.ToInt64())
        except Exception:
            try:
                hwnd = int(form.Handle.ToInt32())
            except Exception:
                hwnd = 0
        return (form, hwnd)

    def _ui_invoke(self, fn: Any, *, async_dispatch: bool = False) -> None:
        form, _ = self._get_form_and_hwnd()
        if form is None:
            return
        try:
            from System import Action

            act = Action(fn)
            if async_dispatch:
                form.BeginInvoke(act)
            elif getattr(form, "InvokeRequired", False):
                form.Invoke(act)
            else:
                fn()
        except Exception:
            try:
                fn()
            except Exception:
                pass

    def _apply_mode_on_ui(self, mode: str) -> None:
        form, hwnd = self._get_form_and_hwnd()
        if form is None:
            return
        try:
            import ctypes
            import System.Windows.Forms as WinForms
            from System.Drawing import Rectangle

            scr = WinForms.Screen.FromControl(form)
            wa = scr.WorkingArea
            fb = scr.Bounds
            form.FormBorderStyle = getattr(WinForms.FormBorderStyle, "None")

            if mode == "fullscreen":
                form.WindowState = WinForms.FormWindowState.Normal
                form.MaximizedBounds = Rectangle.Empty
                form.Bounds = fb
                if hwnd:
                    ctypes.windll.user32.SetWindowPos(hwnd, 0, fb.X, fb.Y, fb.Width, fb.Height, 0x0040)
                _apply_dwm_obsidian_chrome(hwnd, rounded=False)
                self._fullscreen = True
                self._maximized = True
            elif mode == "maximized":
                form.WindowState = WinForms.FormWindowState.Normal
                form.MaximizedBounds = wa
                form.Bounds = wa
                form.WindowState = WinForms.FormWindowState.Maximized
                _apply_dwm_obsidian_chrome(hwnd, rounded=False)
                self._fullscreen = False
                self._maximized = True
            else:
                # Centered Alienware floating glass window (88% x 86% of working area)
                form.WindowState = WinForms.FormWindowState.Normal
                form.MaximizedBounds = wa
                rw = max(min(wa.Width, 1024), int(wa.Width * 0.88))
                rh = max(min(wa.Height, 660), int(wa.Height * 0.86))
                rx = wa.X + max(0, (wa.Width - rw) // 2)
                ry = wa.Y + max(0, (wa.Height - rh) // 2)
                form.Bounds = Rectangle(rx, ry, rw, rh)
                _apply_dwm_obsidian_chrome(hwnd, rounded=True)
                self._fullscreen = False
                self._maximized = False
        except Exception:
            pass

    def get_state(self) -> dict[str, Any]:
        return {
            "ok": True,
            "native": True,
            "maximized": bool(self._maximized),
            "fullscreen": bool(self._fullscreen),
            "shell": "webview2_frameless",
        }

    def minimize(self) -> dict[str, Any]:
        if self._win is not None:
            try:
                self._win.minimize()
            except Exception:
                pass
        return self.get_state()

    def toggle_maximize(self) -> dict[str, Any]:
        target = "windowed" if (self._maximized and not self._fullscreen) else "maximized"
        self._ui_invoke(lambda: self._apply_mode_on_ui(target))
        return self.get_state()

    def toggle_fullscreen(self) -> dict[str, Any]:
        target = "maximized" if self._fullscreen else "fullscreen"
        self._ui_invoke(lambda: self._apply_mode_on_ui(target))
        return self.get_state()

    def begin_drag(self) -> dict[str, Any]:
        """Trigger native Windows DWM drag (Aero Snap compatible) without blocking the JS bridge."""
        if os.name != "nt":
            return self.get_state()

        def _do_drag() -> None:
            form, hwnd = self._get_form_and_hwnd()
            if form is None or not hwnd:
                return
            try:
                import ctypes
                from ctypes import wintypes
                import System.Windows.Forms as WinForms
                from System.Drawing import Rectangle

                user32 = ctypes.windll.user32
                if self._fullscreen or self._maximized:
                    pt = wintypes.POINT()
                    user32.GetCursorPos(ctypes.byref(pt))
                    scr = WinForms.Screen.FromPoint(WinForms.Cursor.Position)
                    wa = scr.WorkingArea
                    rw = max(min(wa.Width, 1024), int(wa.Width * 0.86))
                    rh = max(min(wa.Height, 660), int(wa.Height * 0.84))
                    frac = max(0.15, min(0.85, (pt.x - wa.X) / max(1, wa.Width)))
                    rx = int(pt.x - rw * frac)
                    ry = max(wa.Y, int(pt.y - 24))
                    form.WindowState = WinForms.FormWindowState.Normal
                    form.MaximizedBounds = wa
                    form.Bounds = Rectangle(rx, ry, rw, rh)
                    _apply_dwm_obsidian_chrome(hwnd, rounded=True)
                    self._fullscreen = False
                    self._maximized = False

                user32.ReleaseCapture()
                user32.SendMessageW(hwnd, 0x00A1, 2, 0)  # WM_NCLBUTTONDOWN, HTCAPTION
                # Sync maximized flag if user Aero-snapped the window to the top edge
                if form.WindowState == WinForms.FormWindowState.Maximized:
                    self._maximized = True
                    _apply_dwm_obsidian_chrome(hwnd, rounded=False)
            except Exception:
                pass

        self._ui_invoke(_do_drag, async_dispatch=True)
        return self.get_state()

    def close_window(self) -> dict[str, Any]:
        try:
            _ui_shell_lock_path().unlink(missing_ok=True)
        except Exception:
            pass
        form, _ = self._get_form_and_hwnd()
        if form is not None:
            self._ui_invoke(lambda: form.Close(), async_dispatch=True)
        elif self._win is not None:
            try:
                self._win.destroy()
            except Exception:
                pass
        return {"ok": True, "closing": True}


def _open_native_webview_window(url: str) -> bool:
    """
    Launch SymbioteOS inside a true frameless native Edge WebView2 Alienware window:
      - Zero Windows blue title bar or Edge browser chrome
      - Opens snapped full-screen to monitor work area on frame 0 with #050810 obsidian surface
      - Native SymbioteOS taskbar icon (AppUserModelID + symbioteos.ico)
      - Exclusive-GPU safe (0.0 MB Python VRAM)
    Returns True if native window ran cleanly, or False to trigger browser fallback.
    """
    if os.name != "nt" or os.environ.get("SYMBIOTE_FORCE_BROWSER_APP") == "1":
        return False
    try:
        # Exclusive-GPU Safety Law: keep Python launcher strictly at 0.0 MB GPU VRAM (Win32 ROCm needs "-1")
        os.environ["HIP_VISIBLE_DEVICES"] = "-1"
        os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
        os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

        import ctypes
        import webview

        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("SymbioteOS.TriSpecies.v39")
        except Exception:
            pass

        webview.settings["ALLOW_DOWNLOADS"] = True
        webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True

        native_url = _append_native_shell_param(url)
        lx, ly, lw, lh = _query_primary_work_area_logical()
        bridge = SymbioteWindowBridge()

        win = webview.create_window(
            title="SymbioteOS v99.0",
            url=native_url,
            js_api=bridge,
            x=lx,
            y=ly,
            width=lw,
            height=lh,
            min_size=(960, 620),
            resizable=True,
            frameless=True,
            easy_drag=False,
            shadow=True,
            focus=True,
            maximized=False,
            background_color="#050810",
            text_select=True,
            zoomable=True,
            draggable=True,
        )
        if win is None:
            return False
        bridge.attach(win)

        def _on_shown() -> None:
            bridge._ui_invoke(lambda: bridge._apply_mode_on_ui("maximized"))
            _, hwnd = bridge._get_form_and_hwnd()
            if hwnd:
                try:
                    _ui_shell_lock_path().write_text(
                        json.dumps({"pid": os.getpid(), "hwnd": int(hwnd), "ts": time.time()}),
                        encoding="utf-8",
                    )
                except Exception:
                    pass
                try:
                    ctypes.windll.user32.SetForegroundWindow(hwnd)
                except Exception:
                    pass

        def _on_closed() -> None:
            try:
                _ui_shell_lock_path().unlink(missing_ok=True)
            except Exception:
                pass

        win.events.shown += _on_shown
        win.events.closed += _on_closed

        storage_dir = _data_dir() / "webview2_profile"
        storage_dir.mkdir(parents=True, exist_ok=True)
        icon_arg = str(ICON_PATH) if ICON_PATH.is_file() else None
        webview.start(
            gui="edgechromium",
            private_mode=False,
            storage_path=str(storage_dir),
            icon=icon_arg,
        )
        return True
    except Exception:
        try:
            _ui_shell_lock_path().unlink(missing_ok=True)
        except Exception:
            pass
        return False


def _open_app_window(url: str) -> None:
    if _focus_existing_native_shell():
        return
    if _open_native_webview_window(url):
        return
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
    log_f.write(f"\n=== SymbioteOS v99.0 Silent Boot ({time.strftime('%Y-%m-%d %H:%M:%S')}) port={port} ===\n")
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
            "$sc.Description = 'SymbioteOS v99.0 | 118-Organ Shared-Hippocampus PHPKT001, Deep Recursive ADK/A2A Agents & Algebraic Gauge Cognitive OS, Alienware DNA Lab & Photonic Apex 8K'; "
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
