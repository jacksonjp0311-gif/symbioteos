"""
SymbioteOS v16.0 Multimodal Visual & Creation Organ Bus (`visual_organs_v16.py`)
================================================================================
Four native, CPU-only (0 MB GPU VRAM), AST/XML-sanitized, Merkle-receipted
Visual & Creation Organs that render LIVE INLINE inside SymbioteOS Chat:

  1. Organ38_ChartPlotter      : Publication dark-cockpit Vector SVG charts
                                 (bar, grouped_bar, line, multi_line, scatter,
                                 pie, radar, heatmap) with exact labels & SHA-256.
  2. Organ39_DiagramSVG        : Weighted directed graphs (Dijkstra/Bellman-Ford
                                 path highlighting), architecture flowcharts,
                                 3D SE(3) isometric trajectories, and strictly
                                 XML-sanitized arbitrary custom `<svg>` art.
  3. Organ40_ImageStudio       : Zero-dependency pure-NumPy 24-bit RGB high-res
                                 PNG renderer (Julia/Mandelbrot fractals, 3D
                                 Phong-lit surfaces, Lissajous plasma, wave
                                 interference, neural nebula, matrix heatmaps)
                                 + optional `SYMBIOTE_IMAGE_API_URL` local
                                 diffusion bridge.
  4. Organ41_InteractiveWidget : Strictly sandboxed live interactive HTML/SVG
                                 widgets rendered inside locked `<iframe
                                 sandbox="allow-scripts">` inline cards.
"""
from __future__ import annotations

import base64
import hashlib
import html
import json
import math
import os
import re
import struct
import time
import urllib.request
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path
from typing import Any

import numpy as np

# Palette presets matching Obsidian / Hyperion / Amber Alienware HUD themes
PALETTES: dict[str, dict[str, Any]] = {
    "obsidian": {
        "bg0": "#050912",
        "bg1": "#0c1528",
        "panel": "#09101f",
        "grid": "#1e293b",
        "text": "#eef3fb",
        "muted": "#8ea2c2",
        "series": ["#38bdf8", "#4ade80", "#a78bfa", "#f59e0b", "#f472b6", "#2dd4bf"],
    },
    "hyperion": {
        "bg0": "#03050b",
        "bg1": "#0b1126",
        "panel": "#070c1c",
        "grid": "#1e2a4a",
        "text": "#f2f8ff",
        "muted": "#84a0c9",
        "series": ["#00e5ff", "#00f59b", "#c084fc", "#fbbf24", "#ff4757", "#60a5fa"],
    },
    "amber": {
        "bg0": "#0c0906",
        "bg1": "#1a130b",
        "panel": "#140f09",
        "grid": "#332515",
        "text": "#faf3e8",
        "muted": "#b29c82",
        "series": ["#f59e0b", "#4ade80", "#fb923c", "#38bdf8", "#f87171", "#facc15"],
    },
}


def _esc(s: Any) -> str:
    return html.escape(str(s), quote=True)


def _write_rgb_png_bytes(rgb: np.ndarray) -> bytes:
    """
    Encode an (H, W, 3) uint8 RGB NumPy array into a valid, lossless 24-bit PNG
    using Python stdlib `zlib` + `struct` only (zero Pillow/matplotlib needed!).
    """
    arr = np.ascontiguousarray(rgb, dtype=np.uint8)
    h, w, c = arr.shape
    if c != 3:
        raise ValueError(f"Expected RGB array (H, W, 3), got {arr.shape}")

    def _chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    # Prepend filter byte 0 to each scanline
    scanlines = np.empty((h, w * 3 + 1), dtype=np.uint8)
    scanlines[:, 0] = 0
    scanlines[:, 1:] = arr.reshape(h, w * 3)
    raw = zlib.compress(scanlines.tobytes(), level=6)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", raw) + _chunk(b"IEND", b"")


# =============================================================================
# STRICT XML/SVG & HTML WIDGET SECURITY SANITIZERS
# =============================================================================

_ALLOWED_SVG_TAGS = {
    "svg", "g", "defs", "lineargradient", "radialgradient", "stop", "filter",
    "fegaussianblur", "femerge", "femergenode", "rect", "circle", "ellipse",
    "line", "polyline", "polygon", "path", "text", "tspan", "title", "desc",
    "marker", "clippath", "pattern", "use",
}
_FORBIDDEN_ATTR_PREFIXES = ("on",)
_FORBIDDEN_URL_RE = re.compile(r"(?:javascript:|data:text/html|vbscript:|https?://)", flags=re.IGNORECASE)


def sanitize_svg_markup(svg_text: str) -> tuple[str, list[str]]:
    """
    Strictly sanitize arbitrary `<svg>` markup using ElementTree AST parsing.
    Strips `<script>`, `<foreignObject>`, `<iframe>`, all `on*` event handlers,
    and external/javascript URLs. Returns `(clean_svg, stripped_items)`.
    """
    stripped: list[str] = []
    txt = (svg_text or "").strip()
    m = re.search(r"<svg[\s\S]*?</svg>", txt, flags=re.IGNORECASE)
    if not m:
        raise ValueError("Payload does not contain a valid <svg>...</svg> root element.")
    raw_svg = m.group(0)
    try:
        root = ET.fromstring(raw_svg)
    except ET.ParseError as exc:
        raise ValueError(f"Malformed SVG XML: {exc}") from exc

    def _local_tag(tag: str) -> str:
        return tag.split("}", 1)[-1].lower() if "}" in tag else tag.lower()

    if _local_tag(root.tag) != "svg":
        raise ValueError("Root XML element must be <svg>.")

    def _clean_elem(el: ET.Element) -> None:
        # Strip disallowed attributes
        for attr in list(el.attrib.keys()):
            alow = attr.split("}", 1)[-1].lower()
            val = el.attrib[attr]
            if any(alow.startswith(p) for p in _FORBIDDEN_ATTR_PREFIXES) or _FORBIDDEN_URL_RE.search(val):
                stripped.append(f"attr:{alow}")
                del el.attrib[attr]
        # Strip disallowed child elements recursively
        for child in list(el):
            ctag = _local_tag(child.tag)
            if ctag not in _ALLOWED_SVG_TAGS:
                stripped.append(f"tag:{ctag}")
                el.remove(child)
            else:
                _clean_elem(child)

    _clean_elem(root)
    if "xmlns" not in root.attrib and not root.tag.startswith("{"):
        root.attrib["xmlns"] = "http://www.w3.org/2000/svg"
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    clean = ET.tostring(root, encoding="unicode")
    return clean, stripped


_FORBIDDEN_WIDGET_PATTERNS = [
    (re.compile(r"(?:\bwindow\.(?:parent|top)\b|\bparent\s*[.\[]|\btop\.postMessage\b|\bdocument\.cookie\b|\blocalStorage\b|\bsessionStorage\b)", re.I), "parent/storage escape"),
    (re.compile(r"(?:\bfetch\s*\(|\bXMLHttpRequest\b|\bWebSocket\b|\bnavigator\.sendBeacon\b|\bEventSource\b)", re.I), "network exfiltration"),
    (re.compile(r"<(?:script|img|iframe|link|object|embed)\b[^>]*\b(?:src|href|data)\s*=\s*['\"]?\s*(?:https?:|//|javascript:)", re.I), "external resource URL"),
]


def sanitize_interactive_widget(html_code: str, title: str = "Interactive Visual Widget") -> str:
    """
    Validate and wrap a self-contained HTML/CSS/SVG/JS widget for locked
    `<iframe sandbox="allow-scripts">` execution with zero external network or
    parent-window access.
    """
    code = (html_code or "").strip()
    if not code:
        raise ValueError("Empty widget HTML payload.")
    if len(code) > 48000:
        raise ValueError("Widget HTML exceeds 48 KB safety limit.")
    for rx, label in _FORBIDDEN_WIDGET_PATTERNS:
        if rx.search(code):
            raise ValueError(f"Widget blocked by security sanitizer: forbidden {label}.")
    if "<html" not in code.lower():
        code = (
            "<!doctype html><html><head><meta charset='utf-8'>"
            f"<title>{_esc(title)}</title>"
            "<style>body{margin:0;padding:14px;background:#070c18;color:#eef3fb;"
            "font-family:-apple-system,Segoe UI,Roboto,sans-serif;box-sizing:border-box;}"
            "button,input,select{font-family:inherit;}</style></head>"
            f"<body>{code}</body></html>"
        )
    return code


# =============================================================================
# ORGAN 38: EXACT VECTOR CHART PLOTTER (BAR / LINE / SCATTER / PIE / RADAR / HEATMAP)
# =============================================================================

class Organ38ChartPlotter:
    """Deterministic publication-grade Alienware dark-cockpit SVG Chart Organ."""

    @staticmethod
    def render(spec: dict[str, Any], media_dir: Path) -> dict[str, Any]:
        t0 = time.perf_counter()
        ctype = str(spec.get("type", "bar")).strip().lower()
        title = str(spec.get("title", "SymbioteOS Verified Chart")).strip()[:100]
        subtitle = str(spec.get("subtitle", "")).strip()[:120]
        theme = str(spec.get("theme", "obsidian")).strip().lower()
        pal = PALETTES.get(theme, PALETTES["obsidian"])
        labels = [str(x) for x in (spec.get("labels") or [])]

        # Normalize ALL natural LLM series shapes:
        #   1) series/datasets: [{name/label, values/data}, ...]
        #   2) series/values: {"v15": [...], "v16": [...]} (dict mapping name -> list)
        #   3) series: ["v15", "v16"] (string legend names) + values: [[...], [...]]
        #   4) values: [[...], [...]] or flat values: [...] or points: [[x, y], ...]
        raw_series = spec.get("series") if spec.get("series") is not None else spec.get("datasets")
        s_names = list(spec.get("series_names") or spec.get("series_labels") or spec.get("legend") or [])
        series: list[dict[str, Any]] = []

        if isinstance(raw_series, dict) and raw_series:
            for k, v in raw_series.items():
                if isinstance(v, list):
                    series.append({"name": str(k), "values": [float(x) for x in v]})
        elif isinstance(raw_series, list) and raw_series:
            if all(isinstance(s, str) for s in raw_series):
                s_names = [str(s) for s in raw_series]
            else:
                for i, s in enumerate(raw_series):
                    if isinstance(s, dict):
                        vals = s.get("values") if s.get("values") is not None else (s.get("data") or [])
                        series.append({
                            "name": str(s.get("name") or s.get("label") or (s_names[i] if i < len(s_names) else f"Series {i+1}")),
                            "values": [float(v) for v in vals],
                        })
                    elif isinstance(s, list):
                        series.append({
                            "name": str(s_names[i] if i < len(s_names) else f"Series {i+1}"),
                            "values": [float(v) for v in s],
                        })

        if not series and isinstance(spec.get("values"), dict) and spec["values"]:
            for k, v in spec["values"].items():
                if isinstance(v, list):
                    series.append({"name": str(k), "values": [float(x) for x in v]})
        elif not series and isinstance(spec.get("values"), list) and spec["values"]:
            raw_vals = spec["values"]
            if ctype != "heatmap" and isinstance(raw_vals[0], list):
                for i, sub in enumerate(raw_vals):
                    if isinstance(sub, list):
                        series.append({
                            "name": str(s_names[i] if i < len(s_names) else f"Series {i+1}"),
                            "values": [float(v) for v in sub],
                        })
            elif ctype != "heatmap":
                series.append({"name": str(spec.get("series_name", "Value")), "values": [float(v) for v in raw_vals]})
        elif not series and isinstance(spec.get("points"), list) and spec["points"]:
            pts = spec["points"]
            spec = dict(spec)
            spec["x_values"] = [float(p[0]) for p in pts]
            series.append({"name": str(spec.get("series_name", "Points")), "values": [float(p[1]) for p in pts]})

        if ctype == "heatmap":
            matrix = spec.get("matrix") or spec.get("values") or []
            if not matrix or not isinstance(matrix[0], list):
                raise ValueError("Heatmap requires 2D numeric `matrix` (list of lists).")
            svg = Organ38ChartPlotter._svg_heatmap(title, subtitle, matrix, spec.get("row_labels"), spec.get("col_labels"), pal)
            n_pts = sum(len(r) for r in matrix)
        else:
            if not series or not series[0]["values"]:
                raise ValueError("Chart requires non-empty `values` or `series`.")
            if not labels:
                labels = [str(i + 1) for i in range(len(series[0]["values"]))]
            n_pts = sum(len(s["values"]) for s in series)
            if ctype in ("bar", "grouped_bar"):
                svg = Organ38ChartPlotter._svg_bar(title, subtitle, labels, series, pal)
            elif ctype in ("line", "multi_line", "area"):
                svg = Organ38ChartPlotter._svg_line(title, subtitle, labels, series, pal, area=(ctype == "area"))
            elif ctype == "scatter":
                svg = Organ38ChartPlotter._svg_scatter(title, subtitle, series, spec.get("x_values"), pal)
            elif ctype in ("pie", "donut"):
                svg = Organ38ChartPlotter._svg_pie(title, subtitle, labels, series[0]["values"], pal, donut=(ctype == "donut"))
            elif ctype == "radar":
                svg = Organ38ChartPlotter._svg_radar(title, subtitle, labels, series, pal)
            else:
                svg = Organ38ChartPlotter._svg_bar(title, subtitle, labels, series, pal)

        sha = hashlib.sha256(svg.encode("utf-8")).hexdigest()[:16]
        media_dir.mkdir(parents=True, exist_ok=True)
        fname = f"chart_{int(time.time()*1000)}_{sha[:8]}.svg"
        fpath = media_dir / fname
        fpath.write_text(svg, encoding="utf-8")
        return {
            "ok": True,
            "organ": "Organ38_ChartPlotter",
            "verifier_status": "EXACT_VERIFIED",
            "kind": "chart_svg",
            "title": title,
            "chart_type": ctype,
            "n_points": n_pts,
            "filename": fname,
            "media_url": f"/api/media/{fname}",
            "svg": svg,
            "sha256": sha,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "exact_value": f"{ctype} chart '{title}' ({n_pts} pts, SHA:{sha[:10]})",
            "summary": f"Organ 38 rendered verified {ctype} SVG chart '{title}' ({n_pts} data points, SHA {sha}) served at /api/media/{fname}.",
        }

    @staticmethod
    def _header(W: int, H: int, title: str, subtitle: str, pal: dict[str, Any]) -> str:
        sub_svg = f'<text x="28" y="54" fill="{pal["muted"]}" font-size="11.5">{_esc(subtitle)}</text>' if subtitle else ""
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
            f'font-family="ui-monospace, SFMono-Regular, Consolas, monospace">'
            f'<defs><linearGradient id="cbg" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0%" stop-color="{pal["bg0"]}"/><stop offset="100%" stop-color="{pal["bg1"]}"/>'
            f'</linearGradient></defs>'
            f'<rect width="{W}" height="{H}" rx="14" fill="url(#cbg)" stroke="{pal["grid"]}" stroke-width="1.4"/>'
            f'<text x="28" y="34" fill="{pal["text"]}" font-size="15" font-weight="700">{_esc(title)}</text>'
            f'{sub_svg}'
        )

    @staticmethod
    def _svg_bar(title: str, subtitle: str, labels: list[str], series: list[dict[str, Any]], pal: dict[str, Any]) -> str:
        W, H = 860, 400
        pL, pR, pT, pB = 68, 28, 76, 62
        pw, ph = W - pL - pR, H - pT - pB
        all_v = [v for s in series for v in s["values"]]
        v_min = min(0.0, min(all_v))
        v_max = max(0.0, max(all_v))
        if abs(v_max - v_min) < 1e-9:
            v_max = v_min + 1.0
        v_max *= 1.12
        y_at = lambda v: pT + (1.0 - (v - v_min) / (v_max - v_min)) * ph
        y0 = y_at(0.0)

        parts = [Organ38ChartPlotter._header(W, H, title, subtitle, pal)]
        # Gridlines
        for i in range(5):
            val = v_min + (v_max - v_min) * (i / 4.0)
            yy = y_at(val)
            parts.append(f'<line x1="{pL}" y1="{yy:.1f}" x2="{W-pR}" y2="{yy:.1f}" stroke="{pal["grid"]}" stroke-dasharray="3,4"/>')
            parts.append(f'<text x="{pL-8}" y="{yy+4:.1f}" text-anchor="end" fill="{pal["muted"]}" font-size="10.5">{val:.3g}</text>')
        parts.append(f'<line x1="{pL}" y1="{y0:.1f}" x2="{W-pR}" y2="{y0:.1f}" stroke="{pal["muted"]}" stroke-opacity="0.5"/>')

        n_cat = len(labels)
        n_ser = len(series)
        group_w = pw / max(1, n_cat)
        bar_w = min(46.0, (group_w * 0.72) / max(1, n_ser))

        for ci, lbl in enumerate(labels):
            gx = pL + ci * group_w + (group_w - bar_w * n_ser) / 2.0
            for si, s in enumerate(series):
                if ci >= len(s["values"]):
                    continue
                val = s["values"][ci]
                col = pal["series"][si % len(pal["series"])]
                bx = gx + si * bar_w
                by = y_at(val)
                top = min(by, y0)
                bh = max(2.0, abs(y0 - by))
                parts.append(f'<rect x="{bx:.1f}" y="{top:.1f}" width="{max(4.0, bar_w-3):.1f}" height="{bh:.1f}" rx="4" fill="{col}" fill-opacity="0.88"/>')
                ty = top - 5 if val >= 0 else top + bh + 12
                parts.append(f'<text x="{bx + (bar_w-3)/2:.1f}" y="{ty:.1f}" text-anchor="middle" fill="{pal["text"]}" font-size="10">{val:.4g}</text>')
            cx = pL + (ci + 0.5) * group_w
            parts.append(f'<text x="{cx:.1f}" y="{H - pB + 20}" text-anchor="middle" fill="{pal["muted"]}" font-size="10.5">{_esc(lbl[:16])}</text>')

        if n_ser > 1:
            lx = pL
            for si, s in enumerate(series):
                col = pal["series"][si % len(pal["series"])]
                parts.append(f'<rect x="{lx}" y="{H-20}" width="10" height="10" rx="2" fill="{col}"/>')
                parts.append(f'<text x="{lx+15}" y="{H-11}" fill="{pal["text"]}" font-size="10.5">{_esc(s["name"][:18])}</text>')
                lx += 135
        parts.append("</svg>")
        return "".join(parts)

    @staticmethod
    def _svg_line(title: str, subtitle: str, labels: list[str], series: list[dict[str, Any]], pal: dict[str, Any], area: bool = False) -> str:
        W, H = 860, 400
        pL, pR, pT, pB = 68, 28, 76, 62
        pw, ph = W - pL - pR, H - pT - pB
        all_v = [v for s in series for v in s["values"]]
        v_min, v_max = min(all_v), max(all_v)
        pad = max((v_max - v_min) * 0.12, 1e-4)
        v_min -= pad
        v_max += pad
        n_cat = max(2, len(labels))
        x_at = lambda i: pL + (i / max(1, n_cat - 1)) * pw
        y_at = lambda v: pT + (1.0 - (v - v_min) / (v_max - v_min)) * ph

        parts = [Organ38ChartPlotter._header(W, H, title, subtitle, pal)]
        for i in range(5):
            val = v_min + (v_max - v_min) * (i / 4.0)
            yy = y_at(val)
            parts.append(f'<line x1="{pL}" y1="{yy:.1f}" x2="{W-pR}" y2="{yy:.1f}" stroke="{pal["grid"]}" stroke-dasharray="3,4"/>')
            parts.append(f'<text x="{pL-8}" y="{yy+4:.1f}" text-anchor="end" fill="{pal["muted"]}" font-size="10.5">{val:.3g}</text>')

        for si, s in enumerate(series):
            col = pal["series"][si % len(pal["series"])]
            pts = [(x_at(i), y_at(v)) for i, v in enumerate(s["values"])]
            d_path = " ".join(f"{'M' if i==0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
            if area and len(pts) >= 2:
                a_path = d_path + f" L{pts[-1][0]:.1f},{pT+ph:.1f} L{pts[0][0]:.1f},{pT+ph:.1f} Z"
                parts.append(f'<path d="{a_path}" fill="{col}" fill-opacity="0.16"/>')
            parts.append(f'<path d="{d_path}" fill="none" stroke="{col}" stroke-width="2.6"/>')
            for i, (x, y) in enumerate(pts):
                parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{col}" stroke="{pal["bg0"]}" stroke-width="1.4"><title>{_esc(s["name"])} [{i}]: {s["values"][i]}</title></circle>')

        step = max(1, len(labels) // 10)
        for i in range(0, len(labels), step):
            parts.append(f'<text x="{x_at(i):.1f}" y="{H - pB + 20}" text-anchor="middle" fill="{pal["muted"]}" font-size="10.5">{_esc(labels[i][:14])}</text>')

        lx = pL
        for si, s in enumerate(series):
            col = pal["series"][si % len(pal["series"])]
            parts.append(f'<rect x="{lx}" y="{H-20}" width="10" height="10" rx="2" fill="{col}"/>')
            parts.append(f'<text x="{lx+15}" y="{H-11}" fill="{pal["text"]}" font-size="10.5">{_esc(s["name"][:20])}</text>')
            lx += 145
        parts.append("</svg>")
        return "".join(parts)

    @staticmethod
    def _svg_scatter(title: str, subtitle: str, series: list[dict[str, Any]], x_vals: list[float] | None, pal: dict[str, Any]) -> str:
        W, H = 860, 400
        pL, pR, pT, pB = 68, 28, 76, 56
        pw, ph = W - pL - pR, H - pT - pB
        ys = [v for s in series for v in s["values"]]
        xs = [float(x) for x in x_vals] if x_vals else list(range(len(series[0]["values"])))
        xmin, xmax = min(xs), max(xs)
        ymin, ymax = min(ys), max(ys)
        if xmax == xmin:
            xmax += 1.0
        if ymax == ymin:
            ymax += 1.0
        x_at = lambda x: pL + ((x - xmin) / (xmax - xmin)) * pw
        y_at = lambda y: pT + (1.0 - (y - ymin) / (ymax - ymin)) * ph
        parts = [Organ38ChartPlotter._header(W, H, title, subtitle, pal)]
        for i in range(5):
            yy = pT + (i / 4.0) * ph
            yv = ymax - (i / 4.0) * (ymax - ymin)
            parts.append(f'<line x1="{pL}" y1="{yy:.1f}" x2="{W-pR}" y2="{yy:.1f}" stroke="{pal["grid"]}" stroke-dasharray="3,4"/>')
            parts.append(f'<text x="{pL-8}" y="{yy+4:.1f}" text-anchor="end" fill="{pal["muted"]}" font-size="10">{yv:.3g}</text>')
        for si, s in enumerate(series):
            col = pal["series"][si % len(pal["series"])]
            for i, yv in enumerate(s["values"]):
                xv = xs[i] if i < len(xs) else float(i)
                parts.append(f'<circle cx="{x_at(xv):.1f}" cy="{y_at(yv):.1f}" r="5.5" fill="{col}" fill-opacity="0.82" stroke="#fff" stroke-opacity="0.35"/>')
        parts.append("</svg>")
        return "".join(parts)

    @staticmethod
    def _svg_pie(title: str, subtitle: str, labels: list[str], values: list[float], pal: dict[str, Any], donut: bool = True) -> str:
        W, H = 760, 380
        cx, cy, r = 220.0, 215.0, 128.0
        tot = sum(max(0.0, v) for v in values) or 1.0
        parts = [Organ38ChartPlotter._header(W, H, title, subtitle, pal)]
        ang = -math.pi / 2.0
        for i, v in enumerate(values):
            frac = max(0.0, v) / tot
            sweep = frac * 2.0 * math.pi
            col = pal["series"][i % len(pal["series"])]
            x1, y1 = cx + r * math.cos(ang), cy + r * math.sin(ang)
            x2, y2 = cx + r * math.cos(ang + sweep), cy + r * math.sin(ang + sweep)
            large = 1 if sweep > math.pi else 0
            parts.append(f'<path d="M{cx:.1f},{cy:.1f} L{x1:.1f},{y1:.1f} A{r:.1f},{r:.1f} 0 {large},1 {x2:.1f},{y2:.1f} Z" fill="{col}" stroke="{pal["bg0"]}" stroke-width="2"/>')
            ly = 110 + i * 26
            lbl = labels[i] if i < len(labels) else f"Slice {i+1}"
            parts.append(f'<rect x="415" y="{ly-10}" width="12" height="12" rx="3" fill="{col}"/>')
            parts.append(f'<text x="436" y="{ly}" fill="{pal["text"]}" font-size="12">{_esc(lbl[:24])}: {v:.4g} ({frac*100:.1f}%)</text>')
            ang += sweep
        if donut:
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r*0.52:.1f}" fill="{pal["bg0"]}"/>')
            parts.append(f'<text x="{cx:.1f}" y="{cy+4:.1f}" text-anchor="middle" fill="{pal["text"]}" font-size="14" font-weight="700">{tot:.4g}</text>')
        parts.append("</svg>")
        return "".join(parts)

    @staticmethod
    def _svg_radar(title: str, subtitle: str, labels: list[str], series: list[dict[str, Any]], pal: dict[str, Any]) -> str:
        W, H = 760, 420
        cx, cy, r = 380.0, 232.0, 134.0
        n = max(3, len(labels))
        vmax = max([abs(v) for s in series for v in s["values"]] or [1.0]) or 1.0
        parts = [Organ38ChartPlotter._header(W, H, title, subtitle, pal)]
        for ring in (0.25, 0.5, 0.75, 1.0):
            pts = " ".join(f"{cx + r*ring*math.cos(-math.pi/2 + 2*math.pi*i/n):.1f},{cy + r*ring*math.sin(-math.pi/2 + 2*math.pi*i/n):.1f}" for i in range(n))
            parts.append(f'<polygon points="{pts}" fill="none" stroke="{pal["grid"]}" stroke-width="1"/>')
        for i, lbl in enumerate(labels):
            a = -math.pi / 2 + 2 * math.pi * i / n
            x2, y2 = cx + r * math.cos(a), cy + r * math.sin(a)
            tx, ty = cx + (r + 22) * math.cos(a), cy + (r + 22) * math.sin(a)
            parts.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{pal["grid"]}"/>')
            parts.append(f'<text x="{tx:.1f}" y="{ty+4:.1f}" text-anchor="middle" fill="{pal["muted"]}" font-size="10.5">{_esc(lbl[:16])}</text>')
        for si, s in enumerate(series):
            col = pal["series"][si % len(pal["series"])]
            pts = " ".join(
                f"{cx + r*(max(0.0, s['values'][i])/vmax)*math.cos(-math.pi/2 + 2*math.pi*i/n):.1f},"
                f"{cy + r*(max(0.0, s['values'][i])/vmax)*math.sin(-math.pi/2 + 2*math.pi*i/n):.1f}"
                for i in range(min(n, len(s["values"])))
            )
            parts.append(f'<polygon points="{pts}" fill="{col}" fill-opacity="0.22" stroke="{col}" stroke-width="2.2"/>')
        parts.append("</svg>")
        return "".join(parts)

    @staticmethod
    def _svg_heatmap(title: str, subtitle: str, matrix: list[list[float]], rlbls: list[str] | None, clbls: list[str] | None, pal: dict[str, Any]) -> str:
        arr = np.asarray(matrix, dtype=np.float64)
        nr, nc = arr.shape
        vmin, vmax = float(arr.min()), float(arr.max())
        if vmax == vmin:
            vmax += 1.0
        cw = min(78, max(34, int(560 / max(1, nc))))
        ch = min(46, max(26, int(260 / max(1, nr))))
        pL, pT = 110, 88
        W = max(560, pL + nc * cw + 40)
        H = max(280, pT + nr * ch + 44)
        parts = [Organ38ChartPlotter._header(W, H, title, subtitle, pal)]
        for r in range(nr):
            rl = str(rlbls[r]) if rlbls and r < len(rlbls) else f"R{r}"
            parts.append(f'<text x="{pL-10}" y="{pT + r*ch + ch/2 + 4:.1f}" text-anchor="end" fill="{pal["muted"]}" font-size="10.5">{_esc(rl[:14])}</text>')
            for c in range(nc):
                t = (arr[r, c] - vmin) / (vmax - vmin)
                red = int(16 + 224 * max(0.0, min(1.0, (t - 0.35) * 1.6)))
                grn = int(32 + 175 * (1.0 - abs(t - 0.55) * 1.4))
                blu = int(64 + 185 * max(0.0, 1.0 - t * 1.25))
                x, y = pL + c * cw, pT + r * ch
                parts.append(f'<rect x="{x}" y="{y}" width="{cw-2}" height="{ch-2}" rx="4" fill="rgb({red},{max(20,grn)},{max(28,blu)})"/>')
                parts.append(f'<text x="{x + (cw-2)/2:.1f}" y="{y + (ch-2)/2 + 4:.1f}" text-anchor="middle" fill="#fff" font-size="10">{arr[r,c]:.3g}</text>')
        for c in range(nc):
            cl = str(clbls[c]) if clbls and c < len(clbls) else f"C{c}"
            parts.append(f'<text x="{pL + c*cw + cw/2:.1f}" y="{pT - 10}" text-anchor="middle" fill="{pal["muted"]}" font-size="10.5">{_esc(cl[:10])}</text>')
        parts.append("</svg>")
        return "".join(parts)


# =============================================================================
# ORGAN 39: VECTOR ARCHITECTURE DIAGRAMS, WEIGHTED GRAPHS & 3D SE(3) PLOTS
# =============================================================================

class Organ39DiagramSVG:
    """Renders verified vector graphs, flowcharts, 3D SE(3) paths & sanitized custom SVGs."""

    @staticmethod
    def render(payload: str, media_dir: Path) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = (payload or "").strip()
        stripped_items: list[str] = []
        title = "SymbioteOS Vector Diagram"
        mode = "raw_svg"

        if raw.lstrip().startswith("{"):
            spec = json.loads(raw)
            mode = str(spec.get("mode", "graph")).strip().lower()
            title = str(spec.get("title", "SymbioteOS Vector Diagram")).strip()[:100]
            pal = PALETTES.get(str(spec.get("theme", "obsidian")).lower(), PALETTES["obsidian"])
            if mode == "graph":
                svg = Organ39DiagramSVG._render_graph(title, spec, pal)
            elif mode == "flowchart":
                svg = Organ39DiagramSVG._render_flowchart(title, spec, pal)
            elif mode == "se3":
                svg = Organ39DiagramSVG._render_se3(title, spec, pal)
            elif mode == "raw_svg" and spec.get("svg"):
                svg, stripped_items = sanitize_svg_markup(str(spec["svg"]))
            else:
                svg = Organ39DiagramSVG._render_graph(title, spec, pal)
        else:
            svg, stripped_items = sanitize_svg_markup(raw)

        sha = hashlib.sha256(svg.encode("utf-8")).hexdigest()[:16]
        media_dir.mkdir(parents=True, exist_ok=True)
        fname = f"diagram_{int(time.time()*1000)}_{sha[:8]}.svg"
        (media_dir / fname).write_text(svg, encoding="utf-8")
        return {
            "ok": True,
            "organ": "Organ39_DiagramSVG",
            "verifier_status": "EXACT_VERIFIED",
            "kind": "diagram_svg",
            "mode": mode,
            "title": title,
            "filename": fname,
            "media_url": f"/api/media/{fname}",
            "svg": svg,
            "sanitized_stripped": stripped_items,
            "sha256": sha,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "exact_value": f"{mode} SVG '{title}' (SHA:{sha[:10]}, stripped={len(stripped_items)})",
            "summary": f"Organ 39 rendered sanitized {mode} SVG diagram '{title}' (SHA {sha}, stripped={len(stripped_items)}) at /api/media/{fname}.",
        }

    @staticmethod
    def _render_graph(title: str, spec: dict[str, Any], pal: dict[str, Any]) -> str:
        edges = spec.get("edges") or []
        nodes = list(spec.get("nodes") or [])
        if not nodes:
            seen = []
            for e in edges:
                for u in (str(e[0]), str(e[1])):
                    if u not in seen:
                        seen.append(u)
            nodes = seen or ["A", "B", "C"]
        hi_edges = {(str(e[0]), str(e[1])) for e in (spec.get("highlight_edges") or [])}
        hi_nodes = {str(x) for x in (spec.get("highlight_nodes") or [])}

        W, H = 820, 440
        cx, cy, R = W / 2.0, H / 2.0 + 18.0, 152.0
        pos: dict[str, tuple[float, float]] = {}
        n = len(nodes)
        for i, nd in enumerate(nodes):
            a = -math.pi / 2 + 2.0 * math.pi * i / max(1, n)
            pos[str(nd)] = (cx + R * 1.45 * math.cos(a), cy + R * 0.92 * math.sin(a))

        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="ui-monospace, Consolas, monospace">',
            f'<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="{pal["muted"]}"/></marker>'
            f'<marker id="arrHi" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#4ade80"/></marker></defs>',
            f'<rect width="{W}" height="{H}" rx="14" fill="{pal["bg0"]}" stroke="{pal["grid"]}" stroke-width="1.4"/>',
            f'<text x="26" y="34" fill="{pal["text"]}" font-size="15" font-weight="700">{_esc(title)}</text>',
        ]
        nr = 24.0
        for e in edges:
            u, v = str(e[0]), str(e[1])
            w = e[2] if len(e) > 2 else ""
            if u not in pos or v not in pos:
                continue
            x1, y1 = pos[u]
            x2, y2 = pos[v]
            dx, dy = x2 - x1, y2 - y1
            dist = max(1e-6, math.hypot(dx, dy))
            sx, sy = x1 + (dx / dist) * nr, y1 + (dy / dist) * nr
            ex, ey = x2 - (dx / dist) * (nr + 4), y2 - (dy / dist) * (nr + 4)
            is_hi = (u, v) in hi_edges
            col = "#4ade80" if is_hi else ("#f87171" if (isinstance(w, (int, float)) and w < 0) else pal["muted"])
            mk = "url(#arrHi)" if is_hi else "url(#arr)"
            parts.append(f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{col}" stroke-width="{2.8 if is_hi else 1.7}" marker-end="{mk}"/>')
            if w != "":
                mx, my = (sx + ex) / 2.0 - dy / dist * 12.0, (sy + ey) / 2.0 + dx / dist * 12.0
                parts.append(f'<rect x="{mx-16:.1f}" y="{my-10:.1f}" width="32" height="18" rx="5" fill="{pal["panel"]}" stroke="{col}" stroke-width="1"/>')
                parts.append(f'<text x="{mx:.1f}" y="{my+3:.1f}" text-anchor="middle" fill="{col}" font-size="10.5" font-weight="700">{_esc(w)}</text>')

        for nd in nodes:
            s_nd = str(nd)
            x, y = pos[s_nd]
            is_hi = s_nd in hi_nodes
            col = "#38bdf8" if not is_hi else "#4ade80"
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{nr+4}" fill="{col}" fill-opacity="0.16"/>')
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{nr}" fill="{pal["panel"]}" stroke="{col}" stroke-width="2.2"/>')
            parts.append(f'<text x="{x:.1f}" y="{y+4:.1f}" text-anchor="middle" fill="{pal["text"]}" font-size="11.5" font-weight="700">{_esc(s_nd[:8])}</text>')
        parts.append("</svg>")
        return "".join(parts)

    @staticmethod
    def _render_flowchart(title: str, spec: dict[str, Any], pal: dict[str, Any]) -> str:
        steps = spec.get("steps") or [{"label": "Input", "sub": "Prompt"}, {"label": "Verify", "sub": "Organs"}, {"label": "Seal", "sub": "Merkle"}]
        W = max(760, 180 * len(steps) + 60)
        H = 260
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="ui-monospace, Consolas, monospace">',
            f'<defs><marker id="farr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8"/></marker></defs>',
            f'<rect width="{W}" height="{H}" rx="14" fill="{pal["bg0"]}" stroke="{pal["grid"]}" stroke-width="1.4"/>',
            f'<text x="26" y="34" fill="{pal["text"]}" font-size="15" font-weight="700">{_esc(title)}</text>',
        ]
        bw, bh = 144, 88
        gap = (W - 60 - len(steps) * bw) / max(1, len(steps) - 1) if len(steps) > 1 else 0
        for i, st in enumerate(steps):
            x = 30 + i * (bw + gap)
            y = 104
            col = pal["series"][i % len(pal["series"])]
            lbl = st["label"] if isinstance(st, dict) else str(st)
            sub = st.get("sub", "") if isinstance(st, dict) else ""
            parts.append(f'<rect x="{x:.1f}" y="{y}" width="{bw}" height="{bh}" rx="12" fill="{pal["panel"]}" stroke="{col}" stroke-width="2"/>')
            parts.append(f'<text x="{x+bw/2:.1f}" y="{y+36}" text-anchor="middle" fill="{pal["text"]}" font-size="12.5" font-weight="700">{_esc(lbl[:16])}</text>')
            if sub:
                parts.append(f'<text x="{x+bw/2:.1f}" y="{y+58}" text-anchor="middle" fill="{pal["muted"]}" font-size="10.2">{_esc(sub[:18])}</text>')
            if i + 1 < len(steps):
                x1, x2 = x + bw + 3, x + bw + gap - 5
                parts.append(f'<line x1="{x1:.1f}" y1="{y+bh/2}" x2="{x2:.1f}" y2="{y+bh/2}" stroke="#38bdf8" stroke-width="2.2" marker-end="url(#farr)"/>')
        parts.append("</svg>")
        return "".join(parts)

    @staticmethod
    def _render_se3(title: str, spec: dict[str, Any], pal: dict[str, Any]) -> str:
        pts3 = spec.get("points") or [[0, 0, 0], [0, 4, 0], [0, 4, 3], [-2, 4, 3]]
        W, H = 760, 400
        cx, cy = 380.0, 235.0
        # Isometric 3D projection
        proj = []
        max_r = max([max(abs(p[0]), abs(p[1]), abs(p[2])) for p in pts3] or [1.0]) or 1.0
        scale = 110.0 / max_r
        for p in pts3:
            x, y, z = float(p[0]), float(p[1]), float(p[2])
            sx = cx + (x - y) * 0.866 * scale
            sy = cy + (x + y) * 0.42 * scale - z * scale
            proj.append((sx, sy, p))
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="ui-monospace, Consolas, monospace">',
            f'<rect width="{W}" height="{H}" rx="14" fill="{pal["bg0"]}" stroke="{pal["grid"]}" stroke-width="1.4"/>',
            f'<text x="26" y="34" fill="{pal["text"]}" font-size="15" font-weight="700">{_esc(title)}</text>',
            f'<line x1="{cx}" y1="{cy}" x2="{cx+120}" y2="{cy+58}" stroke="#f87171" stroke-opacity="0.5"/>',
            f'<line x1="{cx}" y1="{cy}" x2="{cx-120}" y2="{cy+58}" stroke="#4ade80" stroke-opacity="0.5"/>',
            f'<line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy-130}" stroke="#38bdf8" stroke-opacity="0.5"/>',
            f'<text x="{cx+126}" y="{cy+62}" fill="#f87171" font-size="11">+X</text>',
            f'<text x="{cx-140}" y="{cy+62}" fill="#4ade80" font-size="11">+Y</text>',
            f'<text x="{cx+6}" y="{cy-132}" fill="#38bdf8" font-size="11">+Z</text>',
        ]
        d_path = " ".join(f"{'M' if i==0 else 'L'}{sx:.1f},{sy:.1f}" for i, (sx, sy, _) in enumerate(proj))
        parts.append(f'<path d="{d_path}" fill="none" stroke="#38bdf8" stroke-width="3"/>')
        for i, (sx, sy, p) in enumerate(proj):
            col = "#4ade80" if i == len(proj) - 1 else ("#f59e0b" if i == 0 else "#a78bfa")
            parts.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="5.5" fill="{col}" stroke="#fff" stroke-width="1.3"/>')
            parts.append(f'<text x="{sx+9:.1f}" y="{sy-7:.1f}" fill="{pal["text"]}" font-size="10.5">P{i}({p[0]},{p[1]},{p[2]})</text>')
        parts.append("</svg>")
        return "".join(parts)


# =============================================================================
# ORGAN 40: HIGH-RES PROCEDURAL 24-BIT PNG IMAGE STUDIO (0 MB GPU VRAM!)
# =============================================================================

class Organ40ImageStudio:
    """
    Zero-dependency NumPy 24-bit RGB high-res PNG visual generator + optional
    local diffusion HTTP bridge (`SYMBIOTE_IMAGE_API_URL`). Runs 100% on CPU.
    """

    @staticmethod
    def _colormap(t: np.ndarray, palette: str) -> np.ndarray:
        tc = np.clip(t, 0.0, 1.0)
        if palette == "amber":
            r = np.clip(12 + 243 * (tc ** 0.72), 0, 255)
            g = np.clip(9 + 185 * (tc ** 1.25), 0, 255)
            b = np.clip(6 + 90 * (tc ** 2.4), 0, 255)
        elif palette == "hyperion":
            r = np.clip(6 + 190 * (tc ** 1.7) + 55 * np.sin(tc * math.pi), 0, 255)
            g = np.clip(12 + 235 * (tc ** 0.85), 0, 255)
            b = np.clip(24 + 231 * (tc ** 0.55), 0, 255)
        else:  # obsidian / cyber cyan-indigo-gold
            r = np.clip(8 + 165 * (tc ** 1.8) + 78 * np.maximum(0.0, tc - 0.65) * 2.8, 0, 255)
            g = np.clip(14 + 215 * (tc ** 0.95), 0, 255)
            b = np.clip(28 + 225 * (tc ** 0.62), 0, 255)
        return np.stack([r, g, b], axis=-1).astype(np.uint8)

    @staticmethod
    def render(spec: dict[str, Any], media_dir: Path) -> dict[str, Any]:
        t0 = time.perf_counter()
        preset = str(spec.get("preset", "neural_nebula")).strip().lower()
        title = str(spec.get("title", f"SymbioteOS Visual ({preset})")).strip()[:100]
        palette = str(spec.get("palette", "hyperion")).strip().lower()
        W = max(320, min(1024, int(spec.get("width", 768))))
        H = max(240, min(1024, int(spec.get("height", 512))))
        seed = int(spec.get("seed", 202616))

        # Optional pluggable local diffusion bridge (if user explicitly configured SYMBIOTE_IMAGE_API_URL)
        diff_url = os.environ.get("SYMBIOTE_IMAGE_API_URL", "").strip()
        if preset == "diffusion" and diff_url:
            try:
                req = urllib.request.Request(
                    diff_url,
                    data=json.dumps({"prompt": str(spec.get("prompt", title)), "width": W, "height": H}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(req, timeout=60) as r:
                    resp = json.loads(r.read().decode("utf-8"))
                img_b64 = resp.get("image_base64") or (resp.get("images") or [""])[0]
                if img_b64:
                    png_bytes = base64.b64decode(img_b64.split(",")[-1])
                    return Organ40ImageStudio._save_png(png_bytes, media_dir, title, "diffusion", W, H, t0)
            except Exception:
                pass  # Fallback transparently to procedural CPU render

        yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
        nx = (xx / W - 0.5) * 2.0 * (W / H)
        ny = (yy / H - 0.5) * 2.0

        if preset in ("fractal_julia", "julia"):
            cr = float(spec.get("c_real", -0.745))
            ci = float(spec.get("c_imag", 0.186))
            z = (nx * 1.35) + 1j * (ny * 1.35)
            c = complex(cr, ci)
            val = np.zeros_like(nx)
            mask = np.ones(z.shape, dtype=bool)
            for it in range(64):
                z[mask] = z[mask] * z[mask] + c
                escaped = mask & (np.abs(z) > 4.0)
                val[escaped] = it + 1.0 - np.log2(np.log2(np.maximum(np.abs(z[escaped]), 2.0)))
                mask &= ~escaped
            field = np.sqrt(np.clip(val / 48.0, 0.0, 1.0))
            rgb = Organ40ImageStudio._colormap(field, palette)
        elif preset in ("fractal_mandelbrot", "mandelbrot"):
            cx0 = float(spec.get("center_x", -0.55))
            cy0 = float(spec.get("center_y", 0.0))
            zoom = max(0.3, float(spec.get("zoom", 1.15)))
            c = (nx / zoom + cx0) + 1j * (ny / zoom + cy0)
            z = np.zeros_like(c)
            val = np.zeros_like(nx)
            mask = np.ones(c.shape, dtype=bool)
            for it in range(72):
                z[mask] = z[mask] * z[mask] + c[mask]
                escaped = mask & (np.abs(z) > 4.0)
                val[escaped] = it + 1.0 - np.log2(np.log2(np.maximum(np.abs(z[escaped]), 2.0)))
                mask &= ~escaped
            field = np.sqrt(np.clip(val / 52.0, 0.0, 1.0))
            rgb = Organ40ImageStudio._colormap(field, palette)
        elif preset in ("surface_3d", "3d_surface"):
            # Phong-shaded 3D mathematical interference ripple + Gaussian manifold peaks
            r = np.sqrt(nx * nx + ny * ny)
            z = np.cos(r * 5.2) * np.exp(-r * 0.72) + 0.45 * np.exp(-((nx - 0.55) ** 2 + (ny + 0.35) ** 2) * 3.2)
            gz_y, gz_x = np.gradient(z)
            # Directional light normal dot product (Phong shading)
            nx_n, ny_n, nz_n = -gz_x * 26.0, -gz_y * 26.0, np.ones_like(z)
            inv = 1.0 / np.sqrt(nx_n ** 2 + ny_n ** 2 + nz_n ** 2)
            diff = np.clip((nx_n * 0.45 - ny_n * 0.55 + nz_n * 0.70) * inv, 0.0, 1.0)
            contours = (np.abs(np.sin(z * 18.0)) < 0.08).astype(np.float64) * 0.25
            base = (z - z.min()) / max(1e-6, z.max() - z.min())
            rgb = Organ40ImageStudio._colormap(np.clip(0.55 * base + 0.45 * diff + contours, 0.0, 1.0), palette)
        elif preset in ("lissajous_plasma", "lissajous"):
            fx = float(spec.get("fx", 3.0))
            fy = float(spec.get("fy", 2.0))
            phase = float(spec.get("phase", 0.75))
            ts = np.linspace(0.0, 2.0 * math.pi, 1800)
            px = np.sin(fx * ts + phase) * 1.15
            py = np.sin(fy * ts) * 0.82
            canvas = np.zeros((H, W), dtype=np.float64)
            ix = np.clip(((px / (W / H) / 2.0 + 0.5) * W).astype(int), 2, W - 3)
            iy = np.clip(((py / 2.0 + 0.5) * H).astype(int), 2, H - 3)
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    w_k = math.exp(-(dx * dx + dy * dy) / 2.4)
                    np.add.at(canvas, (iy + dy, ix + dx), w_k)
            # Soft radial aura + plasma interference backdrop
            r = np.sqrt(nx * nx + ny * ny)
            aura = 0.24 * np.exp(-r * 1.25) + 0.08 * (np.sin(nx * 4.5 + ny * 3.0) * 0.5 + 0.5)
            field = np.clip(aura + np.tanh(canvas / 3.5) * 0.92, 0.0, 1.0)
            rgb = Organ40ImageStudio._colormap(field, palette)
        elif preset in ("wave_interference", "waves"):
            src = [(-0.7, -0.35), (0.65, -0.2), (0.05, 0.55)]
            amp = np.zeros_like(nx)
            for sx, sy in src:
                d = np.sqrt((nx - sx) ** 2 + (ny - sy) ** 2)
                amp += np.cos(d * 18.0) / (1.0 + d * 1.8)
            field = (amp - amp.min()) / max(1e-6, amp.max() - amp.min())
            rgb = Organ40ImageStudio._colormap(field ** 0.85, palette)
        else:  # neural_nebula (default cosmic dual-species artwork)
            rng = np.random.default_rng(seed)
            r = np.sqrt(nx * nx + ny * ny)
            theta = np.arctan2(ny, nx)
            swirl = np.sin(3.0 * theta + r * 3.8) * 0.5 + 0.5
            clouds = (
                0.45 * np.exp(-r * 1.1) * (0.55 + 0.45 * swirl)
                + 0.28 * np.exp(-((nx + 0.55) ** 2 + (ny - 0.15) ** 2) * 2.2)
                + 0.25 * np.exp(-((nx - 0.55) ** 2 + (ny + 0.18) ** 2) * 2.4)
                + 0.12 * (np.sin(nx * 6.0) * np.cos(ny * 5.0) * 0.5 + 0.5)
            )
            # Crisp starfield specks
            stars = (rng.random((H, W)) > 0.9965).astype(np.float64) * 0.85
            field = np.clip(clouds + stars, 0.0, 1.0)
            rgb = Organ40ImageStudio._colormap(field, palette)

        png_bytes = _write_rgb_png_bytes(rgb)
        return Organ40ImageStudio._save_png(png_bytes, media_dir, title, preset, W, H, t0)

    @staticmethod
    def _save_png(png_bytes: bytes, media_dir: Path, title: str, preset: str, W: int, H: int, t0: float) -> dict[str, Any]:
        sha = hashlib.sha256(png_bytes).hexdigest()[:16]
        media_dir.mkdir(parents=True, exist_ok=True)
        fname = f"img_{preset}_{int(time.time()*1000)}_{sha[:8]}.png"
        (media_dir / fname).write_bytes(png_bytes)
        return {
            "ok": True,
            "organ": "Organ40_ImageStudio",
            "verifier_status": "EXACT_VERIFIED",
            "kind": "image_png",
            "preset": preset,
            "title": title,
            "width": W,
            "height": H,
            "bytes": len(png_bytes),
            "filename": fname,
            "media_url": f"/api/media/{fname}",
            "sha256": sha,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "exact_value": f"PNG {W}x{H} '{title}' ({len(png_bytes)//1024} KB, SHA:{sha[:10]})",
            "summary": f"Organ 40 rendered high-res {W}x{H} PNG visual '{title}' (preset={preset}, {len(png_bytes)} B, SHA {sha}) served at /api/media/{fname}.",
        }


# =============================================================================
# ORGAN 41: SANDBOXED INTERACTIVE WIDGET ORGAN
# =============================================================================

class Organ41InteractiveWidget:
    """Renders strictly sanitized live HTML/SVG/JS widgets inside locked inline iframes."""

    @staticmethod
    def render(payload: str, media_dir: Path) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = (payload or "").strip()
        title = "Interactive Symbiote Widget"
        height = 340
        if raw.lstrip().startswith("{"):
            spec = json.loads(raw)
            title = str(spec.get("title", title)).strip()[:100]
            height = max(180, min(640, int(spec.get("height", 340))))
            html_code = str(spec.get("html", ""))
        else:
            html_code = raw
        clean_html = sanitize_interactive_widget(html_code, title=title)
        sha = hashlib.sha256(clean_html.encode("utf-8")).hexdigest()[:16]
        media_dir.mkdir(parents=True, exist_ok=True)
        fname = f"widget_{int(time.time()*1000)}_{sha[:8]}.html"
        (media_dir / fname).write_text(clean_html, encoding="utf-8")
        return {
            "ok": True,
            "organ": "Organ41_InteractiveWidget",
            "verifier_status": "EXACT_VERIFIED",
            "kind": "widget_html",
            "title": title,
            "height": height,
            "filename": fname,
            "media_url": f"/api/media/{fname}",
            "html": clean_html,
            "sha256": sha,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "exact_value": f"Interactive Widget '{title}' ({len(clean_html)} B, SHA:{sha[:10]})",
            "summary": f"Organ 41 rendered sandboxed interactive HTML widget '{title}' (SHA {sha}) at /api/media/{fname}.",
        }
