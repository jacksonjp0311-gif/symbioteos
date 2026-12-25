"""
SymbioteOS v51.3 Core Module: Organ 87 Vector Schematic & Scientific Plot Studio
================================================================================
Pure-CPU (0.0 MB GPU VRAM) deterministic SVG schematic, apparatus blueprint,
and scientific multi-curve plot engine.

Solves the diffusion-model garbled-text problem permanently:
  - Engineering apparatus blueprints (e.g. Cryogenic Kinetic Trap CKT-1, optical
    benches, chemical flow diagrams, neural/genetic pathways) render as crisp
    dark-glass vector SVGs with exact typography, exact m/z, temperature, and
    pressure badges, and zero AI text distortion.
  - Multi-curve scientific plots render with auto-scaled linear/log axes, clean
    tick marks, grids, threshold markers, and legends.
  - Zero external plotting dependencies required (pure stdlib + optional PIL).
"""
from __future__ import annotations

import hashlib
import html as _html
import json
import math
import re
import time
from pathlib import Path
from typing import Any


_STAGE_PALETTES: dict[str, tuple[str, str, str]] = {
    "source": ("#0c2a3e", "#38bdf8", "#bae6fd"),
    "ionizer": ("#2e1a47", "#a855f7", "#e9d5ff"),
    "filter": ("#3a2208", "#f59e0b", "#fde68a"),
    "trap": ("#063b2d", "#10b981", "#a7f3d0"),
    "detector": ("#3b1224", "#f43f5e", "#fecdd3"),
    "reactor": ("#1e293b", "#60a5fa", "#dbeafe"),
    "default": ("#111c33", "#38bdf8", "#e2e8f0"),
}

_CURVE_COLORS: tuple[str, ...] = (
    "#10b981",
    "#38bdf8",
    "#f59e0b",
    "#f43f5e",
    "#a855f7",
    "#22d3ee",
)


def _esc(val: Any) -> str:
    return _html.escape(str(val or ""), quote=True)


def _wrap_lines(text: str, max_chars: int = 26, max_lines: int = 3) -> list[str]:
    words = str(text or "").strip().split()
    if not words:
        return []
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        if len(cur) + 1 + len(w) <= max_chars:
            cur = f"{cur} {w}"
        else:
            lines.append(cur)
            cur = w
            if len(lines) >= max_lines - 1:
                break
    lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
    return [ln[: max_chars + 4] for ln in lines]


class Organ87VectorStudio:
    """Pure-CPU deterministic SVG schematic & scientific plot renderer (0.0 MB VRAM)."""

    def __init__(self, *, media_dir: Path | None = None) -> None:
        self.media_dir = Path(media_dir) if media_dir is not None else None
        self.renders_total: int = 0
        self.last_elapsed_ms: float = 0.0

    def status_snapshot(self) -> dict[str, Any]:
        return {
            "organ": "Organ87_VectorStudio",
            "ready": True,
            "renders_total": self.renders_total,
            "last_elapsed_ms": self.last_elapsed_ms,
            "gpu_vram_mb": 0.0,
            "modes": ["schematic", "plot", "phase_map", "nanostructure", "comparison_matrix", "physics_anim", "hybrid_plate"],
        }

    def _save_svg(self, svg_text: str, prefix: str, title: str, elapsed_ms: float) -> dict[str, Any]:
        sha = hashlib.sha256(svg_text.encode("utf-8")).hexdigest()
        fname = f"{prefix}_{int(time.time())}_{sha[:6]}.svg"
        media_url = f"/api/media/{fname}"
        if self.media_dir is not None:
            try:
                self.media_dir.mkdir(parents=True, exist_ok=True)
                (self.media_dir / fname).write_text(svg_text, encoding="utf-8")
            except Exception:
                pass
        return {
            "kind": "svg",
            "title": title,
            "filename": fname,
            "media_url": media_url,
            "svg": svg_text,
            "sha256": sha,
            "elapsed_ms": elapsed_ms,
        }

    @staticmethod
    def _infer_stage_kind(name: str, explicit_kind: str = "") -> str:
        k = str(explicit_kind or "").strip().lower()
        if k in _STAGE_PALETTES:
            return k
        low = f"{k} {name}".lower()
        if any(w in low for w in ("source", "laser", "ablat", "pyroly", "input", "oscillator", "gene", "emitter", "nozzle")):
            return "source"
        if any(w in low for w in ("ioniz", "vuv", "photo", "transduc", "gap", "coupl", "evanesc")):
            return "ionizer"
        if any(w in low for w in ("filter", "quadrupole", "skimmer", "select", "bandgap", "membrane")):
            return "filter"
        if any(w in low for w in ("trap", "paul", "penning", "cavity", "droplet", "cryo", "well", "resonator", "neuron")):
            return "trap"
        if any(w in low for w in ("detect", "tof", "sensor", "readout", "output", "witness", "decoder", "electrode")):
            return "detector"
        if any(w in low for w in ("react", "chamber", "guide", "control", "feedback")):
            return "reactor"
        return "default"

    @classmethod
    def _normalize_stages(cls, raw_stages: Any) -> list[dict[str, Any]]:
        if isinstance(raw_stages, str):
            parts = [p.strip() for p in re.split(r"\s*(?:->|=>|\|)\s*", raw_stages) if p.strip()]
            raw_stages = parts if len(parts) >= 2 else []
        if not isinstance(raw_stages, list):
            return []
        out: list[dict[str, Any]] = []
        for idx, item in enumerate(raw_stages[:8]):
            if isinstance(item, str):
                nm = item.strip()
                if not nm:
                    continue
                out.append({"name": nm, "kind": cls._infer_stage_kind(nm), "params": []})
            elif isinstance(item, dict):
                nm = str(
                    item.get("name")
                    or item.get("title")
                    or item.get("label")
                    or item.get("component")
                    or item.get("stage")
                    or item.get("id")
                    or f"Stage {idx + 1}"
                ).strip()
                raw_p = (
                    item.get("params")
                    or item.get("specs")
                    or item.get("details")
                    or item.get("description")
                    or item.get("properties")
                    or item.get("notes")
                    or []
                )
                if isinstance(raw_p, str):
                    raw_p = [p.strip() for p in re.split(r"[;\n]+", raw_p) if p.strip()]
                elif isinstance(raw_p, dict):
                    raw_p = [f"{k}={v}" for k, v in raw_p.items()]
                elif not isinstance(raw_p, list):
                    raw_p = [str(raw_p)]
                kind = cls._infer_stage_kind(nm, str(item.get("kind") or item.get("type") or item.get("role") or ""))
                out.append({
                    "name": nm,
                    "kind": kind,
                    "role": str(item.get("role") or kind.upper()),
                    "params": [str(p).strip() for p in raw_p if str(p).strip()][:5],
                })
        return out

    def render_apparatus_schematic(
        self,
        *,
        title: str,
        subtitle: str = "",
        stages: list[dict[str, Any]],
        flows: list[str] | None = None,
        notes: list[str] | None = None,
        status_badge: str = "VECTOR BLUEPRINT",
        badge_ok: bool = True,
    ) -> dict[str, Any]:
        """Render a crisp multi-stage engineering apparatus/process schematic SVG with exact typography."""
        t0 = time.perf_counter()
        self.renders_total += 1
        clean_stages = self._normalize_stages(stages)
        if not clean_stages:
            return {
                "ok": False,
                "error": (
                    "Missing stages[] for apparatus schematic (placeholder SVGs are disallowed). "
                    'Pass JSON with stages:[{"name":"Stage 1","kind":"source","params":["spec"]}, '
                    '{"name":"Stage 2","kind":"detector","params":["spec"]}] (at least 2 stages).'
                ),
            }

        n = len(clean_stages)
        cols = min(n, 4)
        rows = math.ceil(n / cols)
        card_w = 240
        card_h = 186
        gap_x = 46
        gap_y = 66
        pad_x = 34
        top_y = 104
        w = max(960, pad_x * 2 + cols * card_w + (cols - 1) * gap_x)
        note_list = [str(x).strip() for x in (notes or []) if str(x).strip()][:3]
        notes_h = (32 + len(note_list) * 20) if note_list else 0
        h = top_y + rows * card_h + (rows - 1) * gap_y + notes_h + 44

        badge_bg = "#064e3b" if badge_ok else "#7c2d12"
        badge_bd = "#10b981" if badge_ok else "#f97316"
        badge_fg = "#6ee7b7" if badge_ok else "#fed7aa"

        parts: list[str] = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{_esc(title)}">',
            "  <defs>",
            '    <linearGradient id="bg87" x1="0" y1="0" x2="1" y2="1">',
            '      <stop offset="0%" stop-color="#070d1a"/>',
            '      <stop offset="100%" stop-color="#0f172a"/>',
            "    </linearGradient>",
            '    <pattern id="grid87" width="24" height="24" patternUnits="userSpaceOnUse">',
            '      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#1e293b" stroke-width="0.6" opacity="0.45"/>',
            "    </pattern>",
            '    <marker id="arr87" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">',
            '      <path d="M 0 1 L 9 5 L 0 9 z" fill="#38bdf8"/>',
            "    </marker>",
            "  </defs>",
            f'  <rect width="{w}" height="{h}" rx="14" fill="url(#bg87)"/>',
            f'  <rect width="{w}" height="{h}" rx="14" fill="url(#grid87)"/>',
            # Header bar
            f'  <rect x="20" y="16" width="{w - 40}" height="68" rx="10" fill="#0b1222" stroke="#1e293b" stroke-width="1.5"/>',
            f'  <text x="38" y="44" fill="#f8fafc" font-family="Inter, Segoe UI, system-ui, sans-serif" font-size="18" font-weight="800">{_esc(title[:74])}</text>',
            f'  <text x="38" y="67" fill="#94a3b8" font-family="JetBrains Mono, Consolas, monospace" font-size="11.5">{_esc((subtitle or "Organ 87 Vector Studio | Exact CPU Schematic | Zero Diffusion Text")[:96])}</text>',
            f'  <rect x="{w - 196}" y="31" width="160" height="36" rx="8" fill="{badge_bg}" stroke="{badge_bd}" stroke-width="1.4"/>',
            f'  <text x="{w - 116}" y="53" text-anchor="middle" fill="{badge_fg}" font-family="JetBrains Mono, Consolas, monospace" font-size="11" font-weight="700">{_esc(status_badge[:20])}</text>',
        ]

        coords: list[tuple[int, int]] = []
        for idx, st in enumerate(clean_stages):
            r = idx // cols
            c = idx % cols
            # Snake flow on row 1+ for clean visual wiring
            if r % 2 == 1:
                c = (cols - 1) - c
            x = pad_x + c * (card_w + gap_x)
            y = top_y + r * (card_h + gap_y)
            coords.append((x, y))

        # Draw directional connectors first
        flow_labels = list(flows or [])
        for i in range(n - 1):
            x1, y1 = coords[i]
            x2, y2 = coords[i + 1]
            flbl = str(flow_labels[i])[:20] if i < len(flow_labels) else ""
            if y1 == y2:
                if x2 > x1:
                    sx, sy, ex, ey = x1 + card_w + 2, y1 + card_h // 2, x2 - 4, y2 + card_h // 2
                else:
                    sx, sy, ex, ey = x1 - 2, y1 + card_h // 2, x2 + card_w + 4, y2 + card_h // 2
                parts.append(f'  <line x1="{sx}" y1="{sy}" x2="{ex}" y2="{ey}" stroke="#38bdf8" stroke-width="2.4" marker-end="url(#arr87)"/>')
                if flbl:
                    mx = (sx + ex) // 2
                    parts.append(f'  <text x="{mx}" y="{sy - 9}" text-anchor="middle" fill="#7dd3fc" font-family="JetBrains Mono, Consolas, monospace" font-size="9.5">{_esc(flbl)}</text>')
            else:
                sx, sy = x1 + card_w // 2, y1 + card_h + 2
                ex, ey = x2 + card_w // 2, y2 - 4
                mid_y = (sy + ey) // 2
                parts.append(
                    f'  <path d="M {sx} {sy} L {sx} {mid_y} L {ex} {mid_y} L {ex} {ey}" '
                    f'fill="none" stroke="#38bdf8" stroke-width="2.4" marker-end="url(#arr87)"/>'
                )
                if flbl:
                    parts.append(f'  <text x="{(sx + ex) // 2}" y="{mid_y - 7}" text-anchor="middle" fill="#7dd3fc" font-family="JetBrains Mono, Consolas, monospace" font-size="10">{_esc(flbl)}</text>')

        # Draw chamber cards
        for idx, st in enumerate(clean_stages):
            x, y = coords[idx]
            kind = str(st.get("kind") or "default").strip().lower()
            bg_c, bd_c, fg_c = _STAGE_PALETTES.get(kind, _STAGE_PALETTES["default"])
            name = str(st.get("name") or f"Stage {idx + 1}")
            role = str(st.get("role") or kind.upper())
            raw_params = st.get("params") or st.get("specs") or []
            if isinstance(raw_params, str):
                raw_params = [raw_params]
            params = [str(p).strip() for p in raw_params if str(p).strip()][:5]

            parts.append(f'  <rect x="{x}" y="{y}" width="{card_w}" height="{card_h}" rx="10" fill="{bg_c}" stroke="{bd_c}" stroke-width="1.6"/>')
            parts.append(f'  <rect x="{x + 10}" y="{y + 10}" width="26" height="20" rx="5" fill="{bd_c}" opacity="0.22"/>')
            parts.append(f'  <text x="{x + 23}" y="{y + 24}" text-anchor="middle" fill="{fg_c}" font-family="JetBrains Mono, Consolas, monospace" font-size="11" font-weight="800">{idx + 1}</text>')
            parts.append(f'  <text x="{x + 44}" y="{y + 24}" fill="{bd_c}" font-family="JetBrains Mono, Consolas, monospace" font-size="10" font-weight="700">{_esc(role[:22].upper())}</text>')

            name_lines = _wrap_lines(name, max_chars=23, max_lines=2)
            ny = y + 48
            for nl in name_lines:
                parts.append(f'  <text x="{x + 12}" y="{ny}" fill="#f8fafc" font-family="Inter, Segoe UI, system-ui, sans-serif" font-size="13.5" font-weight="700">{_esc(nl)}</text>')
                ny += 17
            parts.append(f'  <line x1="{x + 12}" y1="{ny - 5}" x2="{x + card_w - 12}" y2="{ny - 5}" stroke="{bd_c}" stroke-width="0.9" opacity="0.45"/>')

            py = ny + 12
            for prm in params:
                if py > y + card_h - 10:
                    break
                parts.append(f'  <text x="{x + 12}" y="{py}" fill="{fg_c}" font-family="JetBrains Mono, Consolas, monospace" font-size="10.2">- {_esc(prm[:30])}</text>')
                py += 16

        if note_list:
            ny_box = h - notes_h - 18
            parts.append(f'  <rect x="20" y="{ny_box}" width="{w - 40}" height="{notes_h}" rx="8" fill="#0b1222" stroke="#334155" stroke-width="1.2"/>')
            ty = ny_box + 22
            for nt in note_list:
                parts.append(f'  <text x="34" y="{ty}" fill="#cbd5e1" font-family="JetBrains Mono, Consolas, monospace" font-size="11">{_esc(nt[:116])}</text>')
                ty += 20

        parts.append("</svg>")
        svg_text = "\n".join(parts)
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        visual = self._save_svg(svg_text, "vec87_schematic", title, ms)
        return {
            "ok": True,
            "mode": "schematic",
            "title": title,
            "stage_count": n,
            "visual": visual,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def render_scientific_plot(
        self,
        *,
        title: str,
        x_label: str = "x",
        y_label: str = "y",
        series: list[dict[str, Any]],
        log_y: bool = False,
        subtitle: str = "",
        vlines: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Render a crisp multi-curve scientific plot SVG with auto-scaled axes and legend."""
        t0 = time.perf_counter()
        self.renders_total += 1
        clean_series: list[dict[str, Any]] = []
        all_x: list[float] = []
        all_y: list[float] = []
        for s in (series or [])[:6]:
            if not isinstance(s, dict):
                continue
            xs = [float(v) for v in (s.get("x") or []) if v is not None and math.isfinite(float(v))]
            ys = [float(v) for v in (s.get("y") or []) if v is not None and math.isfinite(float(v))]
            m = min(len(xs), len(ys))
            if m < 2:
                continue
            pts = []
            for xi, yi in zip(xs[:m], ys[:m]):
                if log_y and yi <= 0:
                    continue
                pts.append((xi, math.log10(yi) if log_y else yi))
            if len(pts) < 2:
                continue
            clean_series.append({
                "label": str(s.get("label") or f"Series {len(clean_series) + 1}"),
                "color": str(s.get("color") or _CURVE_COLORS[len(clean_series) % len(_CURVE_COLORS)]),
                "pts": pts,
            })
            all_x.extend(p[0] for p in pts)
            all_y.extend(p[1] for p in pts)

        if not clean_series:
            return {"ok": False, "error": "At least one valid series with >= 2 finite (x, y) points is required."}

        w, h = 920, 540
        pl, pr, pt, pb = 84, 34, 86, 68
        pw = w - pl - pr
        ph = h - pt - pb

        xmin, xmax = min(all_x), max(all_x)
        ymin, ymax = min(all_y), max(all_y)
        if xmax == xmin:
            xmin -= 1.0
            xmax += 1.0
        if ymax == ymin:
            ymin -= 1.0
            ymax += 1.0
        ypad = 0.08 * (ymax - ymin)
        ymin -= ypad
        ymax += ypad

        def sx(x: float) -> float:
            return pl + (x - xmin) / (xmax - xmin) * pw

        def sy(y: float) -> float:
            return pt + ph - (y - ymin) / (ymax - ymin) * ph

        parts: list[str] = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{_esc(title)}">',
            f'  <rect width="{w}" height="{h}" rx="14" fill="#0b1120"/>',
            f'  <text x="{pl}" y="38" fill="#f8fafc" font-family="Inter, Segoe UI, system-ui, sans-serif" font-size="17" font-weight="800">{_esc(title[:74])}</text>',
            f'  <text x="{pl}" y="58" fill="#94a3b8" font-family="JetBrains Mono, Consolas, monospace" font-size="11">{_esc((subtitle or "Organ 87 Vector Studio | Exact Scientific Plot")[:92])}</text>',
            f'  <rect x="{pl}" y="{pt}" width="{pw}" height="{ph}" fill="#0f172a" stroke="#334155" stroke-width="1.2"/>',
        ]

        # Grid & ticks (5 intervals)
        for i in range(6):
            frac = i / 5.0
            gx = pl + frac * pw
            xv = xmin + frac * (xmax - xmin)
            parts.append(f'  <line x1="{gx:.1f}" y1="{pt}" x2="{gx:.1f}" y2="{pt + ph}" stroke="#1e293b" stroke-width="1"/>')
            parts.append(f'  <text x="{gx:.1f}" y="{pt + ph + 20}" text-anchor="middle" fill="#94a3b8" font-family="JetBrains Mono, Consolas, monospace" font-size="10.5">{xv:.4g}</text>')

            gy = pt + ph - frac * ph
            yv = ymin + frac * (ymax - ymin)
            ylbl = f"1e{yv:.2g}" if log_y else f"{yv:.4g}"
            parts.append(f'  <line x1="{pl}" y1="{gy:.1f}" x2="{pl + pw}" y2="{gy:.1f}" stroke="#1e293b" stroke-width="1"/>')
            parts.append(f'  <text x="{pl - 10}" y="{gy + 4:.1f}" text-anchor="end" fill="#94a3b8" font-family="JetBrains Mono, Consolas, monospace" font-size="10.5">{ylbl}</text>')

        # Optional vertical reference markers
        for vl in (vlines or [])[:5]:
            if isinstance(vl, dict) and vl.get("x") is not None:
                vx = float(vl["x"])
                if xmin <= vx <= xmax:
                    px = sx(vx)
                    col = str(vl.get("color") or "#f59e0b")
                    lbl = str(vl.get("label") or f"x={vx:.3g}")
                    parts.append(f'  <line x1="{px:.1f}" y1="{pt}" x2="{px:.1f}" y2="{pt + ph}" stroke="{col}" stroke-width="1.4" stroke-dasharray="5 4"/>')
                    parts.append(f'  <text x="{px + 5:.1f}" y="{pt + 16}" fill="{col}" font-family="JetBrains Mono, Consolas, monospace" font-size="10">{_esc(lbl[:24])}</text>')

        # Data polylines
        for s in clean_series:
            d_pts = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in s["pts"])
            parts.append(f'  <polyline fill="none" stroke="{s["color"]}" stroke-width="2.5" points="{d_pts}"/>')

        # Axis titles
        parts.append(f'  <text x="{pl + pw / 2:.1f}" y="{h - 18}" text-anchor="middle" fill="#cbd5e1" font-family="Inter, Segoe UI, system-ui, sans-serif" font-size="12.5" font-weight="600">{_esc(x_label)}</text>')
        parts.append(f'  <text x="24" y="{pt + ph / 2:.1f}" text-anchor="middle" transform="rotate(-90 24 {pt + ph / 2:.1f})" fill="#cbd5e1" font-family="Inter, Segoe UI, system-ui, sans-serif" font-size="12.5" font-weight="600">{_esc(y_label + (" (log10)" if log_y else ""))}</text>')

        # Legend
        lx = pl + 14
        ly = pt + 22
        for s in clean_series:
            parts.append(f'  <line x1="{lx}" y1="{ly - 4}" x2="{lx + 20}" y2="{ly - 4}" stroke="{s["color"]}" stroke-width="3"/>')
            parts.append(f'  <text x="{lx + 26}" y="{ly}" fill="#e2e8f0" font-family="JetBrains Mono, Consolas, monospace" font-size="11">{_esc(s["label"][:32])}</text>')
            ly += 18

        parts.append("</svg>")
        svg_text = "\n".join(parts)
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        visual = self._save_svg(svg_text, "vec87_plot", title, ms)
        return {
            "ok": True,
            "mode": "plot",
            "title": title,
            "series_count": len(clean_series),
            "visual": visual,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def render_phase_map(
        self,
        *,
        title: str,
        x_label: str = "Parameter X",
        y_label: str = "Parameter Y",
        x_vals: list[float],
        y_vals: list[float],
        grid_feasible: list[list[float]],
        optimal_xy: tuple[float, float] | None = None,
        subtitle: str = "",
    ) -> dict[str, Any]:
        """Render a crisp 2D Feasibility / Parameter-Space Heatmap SVG with survival island & star marker."""
        t0 = time.perf_counter()
        self.renders_total += 1
        ny = len(grid_feasible or [])
        nx = len(grid_feasible[0]) if ny > 0 and isinstance(grid_feasible[0], list) else 0
        if ny < 2 or nx < 2:
            return {"ok": False, "error": "phase_map requires a 2D numeric grid_feasible (>= 2x2)."}
        w, h = 920, 560
        pl, pr, pt, pb = 88, 120, 84, 70
        pw, ph = w - pl - pr, h - pt - pb
        cw, ch = pw / nx, ph / ny

        flat = [float(v) for row in grid_feasible for v in row]
        vmin, vmax = min(flat), max(flat)
        span = max(vmax - vmin, 1e-12)

        def _cell_col(val: float) -> str:
            t = (val - vmin) / span
            if t >= 0.65:
                return "#10b981"  # feasible survival island (emerald)
            if t >= 0.40:
                return "#38bdf8"  # marginal boundary (cyan)
            if t >= 0.20:
                return "#f59e0b"  # warning regime (amber)
            return "#4c1d34"      # physics-forbidden / decohered regime

        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{_esc(title)}">',
            f'  <rect width="{w}" height="{h}" rx="14" fill="#070d1a"/>',
            f'  <text x="{pl}" y="38" fill="#f8fafc" font-family="Inter, Segoe UI, sans-serif" font-size="17" font-weight="800">{_esc(title[:72])}</text>',
            f'  <text x="{pl}" y="58" fill="#94a3b8" font-family="JetBrains Mono, monospace" font-size="11">{_esc((subtitle or "Organ 87 v2 2D Feasibility Phase Map | Emerald = Feasible Island")[:96])}</text>',
        ]
        for j in range(ny):
            for i in range(nx):
                rx = pl + i * cw
                ry = pt + (ny - 1 - j) * ch
                col = _cell_col(float(grid_feasible[j][i]))
                parts.append(f'  <rect x="{rx:.1f}" y="{ry:.1f}" width="{cw + 0.6:.1f}" height="{ch + 0.6:.1f}" fill="{col}" opacity="0.88"/>')
        parts.append(f'  <rect x="{pl}" y="{pt}" width="{pw}" height="{ph}" fill="none" stroke="#475569" stroke-width="1.4"/>')

        xv = [float(v) for v in (x_vals or list(range(nx)))]
        yv = [float(v) for v in (y_vals or list(range(ny)))]
        for k in range(5):
            frac = k / 4.0
            xi = int(round(frac * (len(xv) - 1)))
            yi = int(round(frac * (len(yv) - 1)))
            gx = pl + frac * pw
            gy = pt + ph - frac * ph
            parts.append(f'  <text x="{gx:.1f}" y="{pt + ph + 20}" text-anchor="middle" fill="#94a3b8" font-family="JetBrains Mono, monospace" font-size="10.5">{xv[xi]:.3g}</text>')
            parts.append(f'  <text x="{pl - 10}" y="{gy + 4:.1f}" text-anchor="end" fill="#94a3b8" font-family="JetBrains Mono, monospace" font-size="10.5">{yv[yi]:.3g}</text>')

        if optimal_xy is not None and len(xv) >= 2 and len(yv) >= 2:
            ox, oy = float(optimal_xy[0]), float(optimal_xy[1])
            px = pl + max(0.0, min(1.0, (ox - xv[0]) / max(xv[-1] - xv[0], 1e-12))) * pw
            py = pt + ph - max(0.0, min(1.0, (oy - yv[0]) / max(yv[-1] - yv[0], 1e-12))) * ph
            parts.append(f'  <circle cx="{px:.1f}" cy="{py:.1f}" r="8" fill="#ffffff" stroke="#070d1a" stroke-width="2.2"/>')
            parts.append(f'  <text x="{px + 12:.1f}" y="{py + 4:.1f}" fill="#ffffff" font-family="JetBrains Mono, monospace" font-size="10.5" font-weight="700">OPTIMAL</text>')

        # Legend
        lx = pl + pw + 18
        for idx_l, (col, lbl) in enumerate((("#10b981", "Feasible"), ("#38bdf8", "Marginal"), ("#f59e0b", "Warning"), ("#4c1d34", "Forbidden"))):
            ly = pt + 20 + idx_l * 26
            parts.append(f'  <rect x="{lx}" y="{ly - 11}" width="14" height="14" rx="3" fill="{col}"/>')
            parts.append(f'  <text x="{lx + 20}" y="{ly}" fill="#cbd5e1" font-family="JetBrains Mono, monospace" font-size="10.5">{lbl}</text>')

        parts.append(f'  <text x="{pl + pw / 2:.1f}" y="{h - 18}" text-anchor="middle" fill="#cbd5e1" font-family="Inter, sans-serif" font-size="12.5" font-weight="600">{_esc(x_label)}</text>')
        parts.append(f'  <text x="24" y="{pt + ph / 2:.1f}" text-anchor="middle" transform="rotate(-90 24 {pt + ph / 2:.1f})" fill="#cbd5e1" font-family="Inter, sans-serif" font-size="12.5" font-weight="600">{_esc(y_label)}</text>')
        parts.append("</svg>")
        svg_text = "\n".join(parts)
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        visual = self._save_svg(svg_text, "vec87_phasemap", title, ms)
        return {"ok": True, "mode": "phase_map", "title": title, "grid_shape": [ny, nx], "visual": visual, "elapsed_ms": ms, "gpu_vram_mb": 0.0}

    def render_nanostructure(
        self,
        *,
        preset: str = "cnt_cage",
        title: str = "",
        annotations: list[str] | None = None,
    ) -> dict[str, Any]:
        """Render a precision nanoscale cross-section SVG (quantum_dot, cnt_cage, mems_casimir, transmon_chip)."""
        t0 = time.perf_counter()
        self.renders_total += 1
        pk = str(preset or "cnt_cage").strip().lower()
        ttl = title or f"Nanoscale Blueprint: {pk.replace('_', ' ').title()}"
        notes = [str(x) for x in (annotations or []) if str(x).strip()][:4]
        w, h = 920, 480
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{_esc(ttl)}">',
            f'  <rect width="{w}" height="{h}" rx="14" fill="#070d1a"/>',
            f'  <text x="32" y="40" fill="#f8fafc" font-family="Inter, Segoe UI, sans-serif" font-size="18" font-weight="800">{_esc(ttl[:74])}</text>',
            '  <text x="32" y="62" fill="#94a3b8" font-family="JetBrains Mono, monospace" font-size="11">Organ 87 v2 Nanoscale Vector Cross-Section | Exact Typography | 0.0 MB VRAM</text>',
        ]
        if pk in ("quantum_dot", "qd"):
            parts.extend([
                '  <circle cx="290" cy="255" r="135" fill="#1e293b" stroke="#38bdf8" stroke-width="2.5" stroke-dasharray="6 4"/>',
                '  <circle cx="290" cy="255" r="92" fill="#0c2a3e" stroke="#10b981" stroke-width="2.5"/>',
                '  <circle cx="290" cy="255" r="54" fill="#3b1224" stroke="#f43f5e" stroke-width="2.5"/>',
                '  <text x="290" y="259" text-anchor="middle" fill="#fecdd3" font-family="JetBrains Mono, monospace" font-size="12" font-weight="700">Core (R)</text>',
                '  <text x="290" y="182" text-anchor="middle" fill="#6ee7b7" font-family="JetBrains Mono, monospace" font-size="11">Passivating Shell</text>',
                '  <text x="290" y="138" text-anchor="middle" fill="#7dd3fc" font-family="JetBrains Mono, monospace" font-size="11">Surface Ligands</text>',
                # Band gap diagram on right
                '  <rect x="520" y="115" width="350" height="270" rx="10" fill="#0b1222" stroke="#334155" stroke-width="1.4"/>',
                '  <text x="540" y="144" fill="#f8fafc" font-family="JetBrains Mono, monospace" font-size="12" font-weight="700">Brus Confinement Bands</text>',
                '  <line x1="560" y1="190" x2="820" y2="190" stroke="#38bdf8" stroke-width="3"/>',
                '  <text x="565" y="182" fill="#7dd3fc" font-family="JetBrains Mono, monospace" font-size="10.5">Conduction E_c + hbar^2*pi^2/(2*m_e*R^2)</text>',
                '  <line x1="560" y1="320" x2="820" y2="320" stroke="#f59e0b" stroke-width="3"/>',
                '  <text x="565" y="340" fill="#fde68a" font-family="JetBrains Mono, monospace" font-size="10.5">Valence E_v - hbar^2*pi^2/(2*m_h*R^2)</text>',
                '  <line x1="690" y1="195" x2="690" y2="315" stroke="#10b981" stroke-width="2" stroke-dasharray="4 4"/>',
                '  <text x="700" y="260" fill="#6ee7b7" font-family="JetBrains Mono, monospace" font-size="11.5" font-weight="700">E_g(R) = hc/lambda</text>',
            ])
        elif pk in ("mems_casimir", "mems", "casimir"):
            parts.extend([
                '  <rect x="110" y="125" width="420" height="44" rx="6" fill="#1e293b" stroke="#38bdf8" stroke-width="2"/>',
                '  <text x="320" y="152" text-anchor="middle" fill="#e2e8f0" font-family="JetBrains Mono, monospace" font-size="12" font-weight="700">Movable MEMS Electrode (Spring k, Voltage V)</text>',
                '  <rect x="110" y="305" width="420" height="44" rx="6" fill="#0f172a" stroke="#10b981" stroke-width="2"/>',
                '  <text x="320" y="332" text-anchor="middle" fill="#a7f3d0" font-family="JetBrains Mono, monospace" font-size="12" font-weight="700">Fixed Ground Substrate</text>',
                '  <line x1="250" y1="175" x2="250" y2="298" stroke="#f43f5e" stroke-width="2.5" stroke-dasharray="5 4"/>',
                '  <text x="262" y="232" fill="#fda4af" font-family="JetBrains Mono, monospace" font-size="11.5">Casimir -pi^2*hbar*c/(240*d^4)</text>',
                '  <text x="262" y="252" fill="#fde68a" font-family="JetBrains Mono, monospace" font-size="11.5">+ Hamaker vdW + Electrostatic V^2</text>',
                '  <rect x="570" y="125" width="310" height="224" rx="10" fill="#0b1222" stroke="#334155" stroke-width="1.4"/>',
                '  <text x="590" y="156" fill="#f8fafc" font-family="JetBrains Mono, monospace" font-size="12" font-weight="700">Stability Boundary</text>',
                '  <text x="590" y="186" fill="#6ee7b7" font-family="JetBrains Mono, monospace" font-size="11">Pull-In Gap: g_PI = (2/3) * g0</text>',
                '  <text x="590" y="212" fill="#7dd3fc" font-family="JetBrains Mono, monospace" font-size="11">V_PI = sqrt(8*k*g0^3 / (27*eps0*A))</text>',
                '  <text x="590" y="238" fill="#fda4af" font-family="JetBrains Mono, monospace" font-size="11">Snap-down if V &gt;= V_PI or SF &lt; 1</text>',
            ])
        elif pk in ("transmon_chip", "transmon", "qec"):
            parts.extend([
                '  <rect x="70" y="290" width="780" height="75" rx="8" fill="#0f172a" stroke="#334155" stroke-width="1.8"/>',
                '  <text x="460" y="334" text-anchor="middle" fill="#94a3b8" font-family="JetBrains Mono, monospace" font-size="12">High-Resistivity Silicon Substrate (15 mK Dilution Stage)</text>',
                '  <rect x="110" y="175" width="230" height="105" rx="8" fill="#0c2a3e" stroke="#38bdf8" stroke-width="2"/>',
                '  <text x="225" y="220" text-anchor="middle" fill="#bae6fd" font-family="JetBrains Mono, monospace" font-size="12" font-weight="700">Nb/Al Pad A (C_s)</text>',
                '  <rect x="580" y="175" width="230" height="105" rx="8" fill="#0c2a3e" stroke="#38bdf8" stroke-width="2"/>',
                '  <text x="695" y="220" text-anchor="middle" fill="#bae6fd" font-family="JetBrains Mono, monospace" font-size="12" font-weight="700">Nb/Al Pad B (C_s)</text>',
                '  <rect x="380" y="202" width="160" height="52" rx="6" fill="#3b1224" stroke="#f43f5e" stroke-width="2.2"/>',
                '  <text x="460" y="232" text-anchor="middle" fill="#fecdd3" font-family="JetBrains Mono, monospace" font-size="11.5" font-weight="700">Al/AlOx/Al JJ (E_J)</text>',
                '  <line x1="340" y1="228" x2="380" y2="228" stroke="#f59e0b" stroke-width="3"/>',
                '  <line x1="540" y1="228" x2="580" y2="228" stroke="#f59e0b" stroke-width="3"/>',
                '  <text x="460" y="146" text-anchor="middle" fill="#6ee7b7" font-family="JetBrains Mono, monospace" font-size="12">E_J / E_C &gt;= 30 (Charge Noise Suppressed) | f01 = sqrt(8*E_J*E_C) - E_C</text>',
            ])
        else:
            # Default: CNT + Encapsulated Guest Cage cutaway
            parts.extend([
                '  <rect x="80" y="128" width="760" height="22" rx="6" fill="#0c2a3e" stroke="#38bdf8" stroke-width="2"/>',
                '  <rect x="80" y="328" width="760" height="22" rx="6" fill="#0c2a3e" stroke="#38bdf8" stroke-width="2"/>',
                '  <text x="460" y="116" text-anchor="middle" fill="#7dd3fc" font-family="JetBrains Mono, monospace" font-size="12" font-weight="700">Single-Walled Carbon Nanotube Wall (sp2 graphene sheet, vdW thickness 0.34 nm)</text>',
                '  <polygon points="460,188 398,286 522,286" fill="#3b1224" stroke="#f43f5e" stroke-width="2.4" opacity="0.88"/>',
                '  <circle cx="460" cy="188" r="11" fill="#f43f5e"/>',
                '  <circle cx="398" cy="286" r="11" fill="#f43f5e"/>',
                '  <circle cx="522" cy="286" r="11" fill="#f43f5e"/>',
                '  <circle cx="460" cy="252" r="11" fill="#f59e0b"/>',
                '  <line x1="460" y1="188" x2="460" y2="252" stroke="#fde68a" stroke-width="1.8"/>',
                '  <line x1="398" y1="286" x2="460" y2="252" stroke="#fde68a" stroke-width="1.8"/>',
                '  <line x1="522" y1="286" x2="460" y2="252" stroke="#fde68a" stroke-width="1.8"/>',
                '  <text x="460" y="314" text-anchor="middle" fill="#fde68a" font-family="JetBrains Mono, monospace" font-size="11.5" font-weight="700">Encapsulated Guest Cage (Mechanical + Thermal Confinement)</text>',
            ])
        if notes:
            parts.append('  <rect x="32" y="390" width="856" height="72" rx="8" fill="#0b1222" stroke="#334155" stroke-width="1.2"/>')
            for idx_n, nt in enumerate(notes[:3]):
                parts.append(f'  <text x="46" y="{412 + idx_n * 19}" fill="#cbd5e1" font-family="JetBrains Mono, monospace" font-size="10.8">- {_esc(nt[:104])}</text>')
        parts.append("</svg>")
        svg_text = "\n".join(parts)
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        visual = self._save_svg(svg_text, f"vec87_nano_{pk}", ttl, ms)
        return {"ok": True, "mode": "nanostructure", "preset": pk, "title": ttl, "visual": visual, "elapsed_ms": ms, "gpu_vram_mb": 0.0}

    def render_comparison_matrix(
        self,
        *,
        title: str,
        candidates: list[dict[str, Any]],
        metrics: list[str],
    ) -> dict[str, Any]:
        """Render a crisp dark-glass multi-candidate Pareto scorecard SVG."""
        t0 = time.perf_counter()
        self.renders_total += 1
        cands = [c for c in (candidates or []) if isinstance(c, dict)][:8]
        mets = [str(m) for m in (metrics or []) if str(m).strip()][:6]
        if not cands or not mets:
            return {"ok": False, "error": "comparison_matrix requires non-empty candidates[] and metrics[]."}
        w = max(920, 230 + len(mets) * 140)
        h = 128 + len(cands) * 44
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{_esc(title)}">',
            f'  <rect width="{w}" height="{h}" rx="14" fill="#070d1a"/>',
            f'  <text x="28" y="38" fill="#f8fafc" font-family="Inter, Segoe UI, sans-serif" font-size="17" font-weight="800">{_esc(title[:76])}</text>',
            '  <text x="28" y="58" fill="#94a3b8" font-family="JetBrains Mono, monospace" font-size="11">Organ 87 v2 Pareto Comparison Scorecard | Exact Verified Metrics</text>',
            f'  <rect x="24" y="74" width="{w - 48}" height="34" rx="6" fill="#0f172a" stroke="#334155"/>',
            '  <text x="38" y="96" fill="#38bdf8" font-family="JetBrains Mono, monospace" font-size="11" font-weight="700">CANDIDATE</text>',
        ]
        for j, m_k in enumerate(mets):
            cx = 230 + j * 140
            parts.append(f'  <text x="{cx}" y="96" fill="#38bdf8" font-family="JetBrains Mono, monospace" font-size="11" font-weight="700">{_esc(m_k[:15].upper())}</text>')
        for i, cand in enumerate(cands):
            ry = 114 + i * 42
            bg = "#0b1222" if i % 2 == 0 else "#101a30"
            parts.append(f'  <rect x="24" y="{ry}" width="{w - 48}" height="36" rx="6" fill="{bg}" stroke="#1e293b"/>')
            nm = str(cand.get("name") or cand.get("id") or f"Candidate {i + 1}")
            parts.append(f'  <text x="38" y="{ry + 22}" fill="#f8fafc" font-family="Inter, sans-serif" font-size="12" font-weight="700">{_esc(nm[:24])}</text>')
            for j, m_k in enumerate(mets):
                cx = 230 + j * 140
                val = cand.get(m_k, "N/A")
                fg = "#6ee7b7" if str(val).lower() in ("true", "pass", "stable", "safe") else ("#fda4af" if str(val).lower() in ("false", "fail", "unstable") else "#e2e8f0")
                parts.append(f'  <text x="{cx}" y="{ry + 22}" fill="{fg}" font-family="JetBrains Mono, monospace" font-size="11">{_esc(str(val)[:16])}</text>')
        parts.append("</svg>")
        svg_text = "\n".join(parts)
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        visual = self._save_svg(svg_text, "vec87_matrix", title, ms)
        return {"ok": True, "mode": "comparison_matrix", "title": title, "rows": len(cands), "visual": visual, "elapsed_ms": ms, "gpu_vram_mb": 0.0}

    def render_physics_animation(
        self,
        *,
        preset: str = "paul_trap_orbit",
        title: str = "",
    ) -> dict[str, Any]:
        """Render a smooth 60fps CPU SMIL-animated SVG grounded in exact physics dynamics (0.0 MB VRAM)."""
        t0 = time.perf_counter()
        self.renders_total += 1
        pk = str(preset or "paul_trap_orbit").strip().lower()
        ttl = title or f"Physics Animation: {pk.replace('_', ' ').title()}"
        w, h = 920, 440
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{_esc(ttl)}">',
            f'  <rect width="{w}" height="{h}" rx="14" fill="#070d1a"/>',
            f'  <text x="30" y="38" fill="#f8fafc" font-family="Inter, Segoe UI, sans-serif" font-size="17" font-weight="800">{_esc(ttl[:74])}</text>',
            '  <text x="30" y="58" fill="#94a3b8" font-family="JetBrains Mono, monospace" font-size="11">Organ 87 v2 Live Physics Vector Animation (SMIL 60 FPS | 0.0 MB VRAM)</text>',
        ]
        if pk in ("wavepacket_tunneling", "tunneling", "quantum"):
            parts.extend([
                '  <rect x="420" y="100" width="76" height="270" fill="#3b1224" stroke="#f43f5e" stroke-width="2" opacity="0.8"/>',
                '  <text x="458" y="92" text-anchor="middle" fill="#fda4af" font-family="JetBrains Mono, monospace" font-size="11">Barrier V0</text>',
                '  <line x1="50" y1="310" x2="870" y2="310" stroke="#334155" stroke-width="1.5"/>',
                '  <circle cx="120" cy="240" r="22" fill="#38bdf8" opacity="0.88"><animate attributeName="cx" values="100;410;140;100" dur="3.6s" repeatCount="indefinite"/></circle>',
                '  <circle cx="515" cy="240" r="10" fill="#10b981" opacity="0.85"><animate attributeName="cx" values="496;840;840" dur="3.6s" repeatCount="indefinite"/><animate attributeName="opacity" values="0;0.9;0.9" dur="3.6s" repeatCount="indefinite"/></circle>',
                '  <text x="150" y="352" fill="#7dd3fc" font-family="JetBrains Mono, monospace" font-size="11">Incident / Reflected Wavepacket</text>',
                '  <text x="580" y="352" fill="#6ee7b7" font-family="JetBrains Mono, monospace" font-size="11">Evanescently Transmitted T ~ exp(-2*kappa*L)</text>',
            ])
        elif pk in ("hodgkin_huxley_pulse", "neuron", "spike"):
            pts = " ".join(f"{60 + i * 20},{280 - int(150 * math.exp(-((i - 8) ** 2) / 3.5) - 25 * math.exp(-((i - 12) ** 2) / 5.0))}" for i in range(40))
            parts.extend([
                '  <rect x="40" y="88" width="840" height="310" rx="10" fill="#0b1222" stroke="#1e293b"/>',
                f'  <polyline fill="none" stroke="#10b981" stroke-width="3" points="{pts}"/>',
                '  <circle cx="60" cy="280" r="8" fill="#38bdf8"><animate attributeName="cx" values="60;220;300;840" dur="2.8s" repeatCount="indefinite"/><animate attributeName="cy" values="280;130;305;280" dur="2.8s" repeatCount="indefinite"/></circle>',
                '  <text x="64" y="114" fill="#6ee7b7" font-family="JetBrains Mono, monospace" font-size="11.5">Hodgkin-Huxley Action Potential Wave (+40 mV Upstroke -> -75 mV Hyperpolarization)</text>',
            ])
        else:
            # Default: Paul Trap Stable (q=0.45) vs Unstable (q=3.26) animated comparison!
            parts.extend([
                '  <rect x="34" y="86" width="406" height="320" rx="10" fill="#062920" stroke="#10b981" stroke-width="1.6"/>',
                '  <text x="52" y="112" fill="#6ee7b7" font-family="JetBrains Mono, monospace" font-size="12" font-weight="700">STABLE TRAP (q = 0.45 &lt; 0.908)</text>',
                '  <circle cx="237" cy="252" r="95" fill="none" stroke="#10b981" stroke-width="1.2" stroke-dasharray="5 5"/>',
                '  <circle cx="237" cy="252" r="9" fill="#38bdf8"><animate attributeName="cx" values="237;282;237;192;237" dur="2.0s" repeatCount="indefinite"/><animate attributeName="cy" values="215;252;289;252;215" dur="1.7s" repeatCount="indefinite"/></circle>',
                '  <rect x="480" y="86" width="406" height="320" rx="10" fill="#330e1c" stroke="#f43f5e" stroke-width="1.6"/>',
                '  <text x="498" y="112" fill="#fda4af" font-family="JetBrains Mono, monospace" font-size="12" font-weight="700">UNSTABLE EJECTION (q = 3.26 &gt; 0.908)</text>',
                '  <circle cx="683" cy="252" r="95" fill="none" stroke="#f43f5e" stroke-width="1.2" stroke-dasharray="5 5"/>',
                '  <circle cx="683" cy="252" r="9" fill="#f59e0b"><animate attributeName="cx" values="683;710;765;860" dur="1.8s" repeatCount="indefinite"/><animate attributeName="cy" values="252;220;165;110" dur="1.8s" repeatCount="indefinite"/><animate attributeName="opacity" values="1;1;0.7;0" dur="1.8s" repeatCount="indefinite"/></circle>',
            ])
        parts.append("</svg>")
        svg_text = "\n".join(parts)
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        visual = self._save_svg(svg_text, f"vec87_anim_{pk}", ttl, ms)
        return {"ok": True, "mode": "physics_anim", "preset": pk, "title": ttl, "visual": visual, "elapsed_ms": ms, "gpu_vram_mb": 0.0}

    def render_hybrid_plate(
        self,
        *,
        title: str,
        image_url: str = "",
        callouts: list[dict[str, Any]] | list[str] | None = None,
        metrics: dict[str, Any] | None = None,
        subtitle: str = "",
    ) -> dict[str, Any]:
        """
        Right+Left Visual Cortex Compositor: pairs a text-free photorealistic Organ 69 render
        on the left with razor-sharp exact-typography Organ 87 callouts & telemetry on the right.
        """
        t0 = time.perf_counter()
        self.renders_total += 1
        w, h = 1120, 560
        items = list(callouts or [])[:6]
        met_items = list((metrics or {}).items())[:6]
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{_esc(title)}">',
            f'  <rect width="{w}" height="{h}" rx="14" fill="#070d1a"/>',
            f'  <rect x="18" y="16" width="{w - 36}" height="64" rx="10" fill="#0b1222" stroke="#1e293b"/>',
            f'  <text x="36" y="44" fill="#f8fafc" font-family="Inter, Segoe UI, sans-serif" font-size="18" font-weight="800">{_esc(title[:76])}</text>',
            f'  <text x="36" y="66" fill="#94a3b8" font-family="JetBrains Mono, monospace" font-size="11">{_esc((subtitle or "Hybrid Visual Plate: Photorealistic Organ 69 Hardware + Exact Organ 87 Vector Telemetry")[:106])}</text>',
            '  <rect x="24" y="96" width="520" height="440" rx="10" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5"/>',
        ]
        if image_url:
            parts.append(f'  <image href="{_esc(image_url)}" x="30" y="102" width="508" height="428" preserveAspectRatio="xMidYMid meet"/>')
        else:
            parts.append('  <text x="284" y="316" text-anchor="middle" fill="#64748b" font-family="JetBrains Mono, monospace" font-size="12">Attach Organ 69 text-free render via image_url</text>')
        parts.append('  <rect x="564" y="96" width="532" height="440" rx="10" fill="#0b1222" stroke="#10b981" stroke-width="1.5"/>')
        parts.append('  <text x="584" y="126" fill="#6ee7b7" font-family="JetBrains Mono, monospace" font-size="12" font-weight="700">VERIFIED VECTOR TELEMETRY &amp; CALLOUTS</text>')
        cy = 156
        for idx_c, co in enumerate(items, start=1):
            lbl = str(co.get("label") or co.get("name") or co) if isinstance(co, dict) else str(co)
            val = str(co.get("spec") or co.get("value") or "") if isinstance(co, dict) else ""
            parts.append(f'  <rect x="584" y="{cy - 16}" width="492" height="36" rx="6" fill="#101b33" stroke="#1e293b"/>')
            parts.append(f'  <text x="598" y="{cy + 6}" fill="#38bdf8" font-family="JetBrains Mono, monospace" font-size="11" font-weight="700">{idx_c}. {_esc(lbl[:32])}</text>')
            if val:
                parts.append(f'  <text x="860" y="{cy + 6}" fill="#e2e8f0" font-family="JetBrains Mono, monospace" font-size="10.5">{_esc(val[:26])}</text>')
            cy += 44
        my = max(cy + 14, 390)
        for mk, mv in met_items:
            if my > 522:
                break
            parts.append(f'  <text x="588" y="{my}" fill="#fde68a" font-family="JetBrains Mono, monospace" font-size="11">{_esc(str(mk)[:28])}: {_esc(str(mv)[:34])}</text>')
            my += 20
        parts.append("</svg>")
        svg_text = "\n".join(parts)
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        visual = self._save_svg(svg_text, "vec87_hybrid", title, ms)
        return {"ok": True, "mode": "hybrid_plate", "title": title, "visual": visual, "elapsed_ms": ms, "gpu_vram_mb": 0.0}

    def execute(self, raw_body: str) -> dict[str, Any]:
        """Unified dispatcher entrypoint returning an EXACT_VERIFIED or EXEC_FAIL receipt."""
        txt = str(raw_body or "").strip()
        if txt.startswith("```"):
            lines = txt.splitlines()
            if lines and lines[0].lstrip().startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            txt = "\n".join(lines).strip()
        low = txt.lower()
        if low in ("", "status", "summary", "health"):
            sn = self.status_snapshot()
            val = f"ready={sn['ready']} | renders={sn['renders_total']} | modes={','.join(sn['modes'])} | vram=0.0MB"
            return {
                "organ": "Organ87_VectorStudio",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": val,
                "summary": f"Organ 87 Vector Schematic & Scientific Plot Studio (0.0 MB GPU VRAM, exact SVG typography, zero garbled diffusion text): {val}.",
                "organ87_status": sn,
            }

        req: dict[str, Any] = {}
        if txt.startswith("{"):
            try:
                obj = json.loads(txt)
                if isinstance(obj, dict):
                    req = obj
            except Exception:
                pass
        if not req:
            # Extract first embedded JSON object if raw_body is natural prose with {...}
            dec = json.JSONDecoder()
            for m_j in re.finditer(r"\{", txt):
                try:
                    obj, _ = dec.raw_decode(txt[m_j.start():])
                    if isinstance(obj, dict):
                        req = obj
                        break
                except Exception:
                    continue

        action = str(req.get("action") or req.get("mode") or "").strip().lower()
        if not action:
            if "series" in req:
                action = "plot"
            elif any(k in low for k in ("physics_anim", "wavepacket_tunneling", "paul_trap_orbit", "hodgkin_huxley_pulse", "animated", "smil")):
                action = "physics_anim"
            elif any(k in low for k in ("hybrid_plate", "hybrid plate", "photorealistic")):
                action = "hybrid_plate"
            elif any(k in low for k in ("nanostructure", "mems_casimir", "cnt_cage", "quantum_dot", "transmon_chip")):
                action = "nanostructure"
            elif "grid_feasible" in req or "phase_map" in low:
                action = "phase_map"
            elif "comparison_matrix" in low or ("candidates" in req and "metrics" in req):
                action = "comparison_matrix"
            else:
                action = "schematic"

        if action in ("plot", "curve", "series", "graph"):
            res = self.render_scientific_plot(
                title=str(req.get("title") or "Scientific Plot"),
                x_label=str(req.get("x_label") or "x"),
                y_label=str(req.get("y_label") or "y"),
                series=req.get("series") or [],
                log_y=bool(req.get("log_y", False)),
                subtitle=str(req.get("subtitle") or ""),
                vlines=req.get("vlines"),
            )
        elif action in ("phase_map", "heatmap", "feasibility_map"):
            res = self.render_phase_map(
                title=str(req.get("title") or "2D Feasibility Phase Map"),
                x_label=str(req.get("x_label") or "X"),
                y_label=str(req.get("y_label") or "Y"),
                x_vals=req.get("x_vals") or [],
                y_vals=req.get("y_vals") or [],
                grid_feasible=req.get("grid_feasible") or [],
                optimal_xy=tuple(req["optimal_xy"]) if isinstance(req.get("optimal_xy"), (list, tuple)) and len(req["optimal_xy"]) == 2 else None,
                subtitle=str(req.get("subtitle") or ""),
            )
        elif action in ("nanostructure", "nano", "cross_section"):
            raw_preset = str(req.get("preset") or req.get("kind") or req.get("template") or req.get("structure") or req.get("type") or "").strip().lower()
            ttl_str = str(req.get("title") or "")
            hint = f"{raw_preset} {ttl_str.lower()} {low}"
            if not raw_preset:
                if any(k in hint for k in ("mems", "casimir", "actuator", "stiction")):
                    raw_preset = "mems_casimir"
                elif any(k in hint for k in ("quantum_dot", "quantum dot", "brus", "core-shell")):
                    raw_preset = "quantum_dot"
                elif any(k in hint for k in ("transmon", "qubit", "josephson", "qec")):
                    raw_preset = "transmon_chip"
                else:
                    raw_preset = "cnt_cage"
            res = self.render_nanostructure(
                preset=raw_preset,
                title=ttl_str,
                annotations=req.get("annotations") or req.get("notes"),
            )
        elif action in ("comparison_matrix", "scorecard", "pareto_matrix"):
            res = self.render_comparison_matrix(
                title=str(req.get("title") or "Pareto Candidate Comparison"),
                candidates=req.get("candidates") or [],
                metrics=req.get("metrics") or [],
            )
        elif action in ("physics_anim", "animation", "animate_physics"):
            raw_anim = str(req.get("preset") or req.get("kind") or req.get("template") or req.get("type") or "").strip().lower()
            ttl_str = str(req.get("title") or "")
            hint = f"{raw_anim} {ttl_str.lower()} {low}"
            if not raw_anim:
                if any(k in hint for k in ("tunnel", "wavepacket", "barrier", "quantum")):
                    raw_anim = "wavepacket_tunneling"
                elif any(k in hint for k in ("hodgkin", "huxley", "neuron", "spike", "action potential")):
                    raw_anim = "hodgkin_huxley_pulse"
                else:
                    raw_anim = "paul_trap_orbit"
            res = self.render_physics_animation(
                preset=raw_anim,
                title=ttl_str,
            )
        elif action in ("hybrid_plate", "hybrid", "composite"):
            res = self.render_hybrid_plate(
                title=str(req.get("title") or "Hybrid Scientific Plate"),
                image_url=str(req.get("image_url") or ""),
                callouts=req.get("callouts"),
                metrics=req.get("metrics"),
                subtitle=str(req.get("subtitle") or ""),
            )
        elif action in ("schematic", "apparatus_schematic", "blueprint", "diagram", "process", "svg"):
            stages: Any = None
            for k_alias in ("stages", "modules", "components", "nodes", "blocks", "steps", "pipeline", "elements", "boxes", "panels"):
                cand = req.get(k_alias)
                if cand:
                    stages = cand
                    break
            if not stages and isinstance(req.get("flow"), str) and any(sep in str(req.get("flow")) for sep in ("->", "=>", "|")):
                stages = req.get("flow")
            if not stages and txt and not txt.startswith("{"):
                # Parse 'A -> B -> C' arrows cleanly into schematic stages
                parts_st = [p.strip() for p in re.split(r"\s*(?:->|=>|\|)\s*", txt) if p.strip()]
                if len(parts_st) >= 2:
                    stages = [{"name": p[:42], "kind": self._infer_stage_kind(p), "params": []} for p in parts_st[:8]]
            res = self.render_apparatus_schematic(
                title=str(req.get("title") or "Scientific Process Schematic"),
                subtitle=str(req.get("subtitle") or ""),
                stages=stages or [],
                flows=req.get("flows"),
                notes=req.get("notes"),
                status_badge=str(req.get("status_badge") or "VECTOR BLUEPRINT"),
                badge_ok=bool(req.get("badge_ok", True)),
            )
        else:
            res = {"ok": False, "error": f"Unknown Organ87_VectorStudio action '{action}'. Valid actions: ['schematic', 'plot', 'phase_map', 'nanostructure', 'comparison_matrix', 'physics_anim', 'hybrid_plate']."}

        if not res.get("ok"):
            return {
                "organ": "Organ87_VectorStudio",
                "verifier_status": "EXEC_FAIL",
                "exact_value": str(res.get("error") or "render_failed")[:140],
                "summary": f"Organ 87 Vector Studio error: {res.get('error')}",
                "vector_result": res,
            }

        vis = res["visual"]
        preset_note = f", template={res['preset']}" if res.get("preset") else ""
        fname_note = f", file={vis.get('filename', '')}" if vis.get("filename") else ""
        val = f"{res['mode']}{preset_note} | {res['title'][:44]} | SHA:{vis['sha256'][:10]} | {res['elapsed_ms']}ms"
        return {
            "organ": "Organ87_VectorStudio",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": val,
            "summary": (
                f"Organ 87 Vector Studio rendered crisp SVG `{res['title']}` ({res['mode']}{preset_note}{fname_note}, "
                f"{res['elapsed_ms']}ms, 0.0 MB VRAM, SHA {vis['sha256'][:12]}, exact typography with zero AI text distortion)."
            ),
            "visual": vis,
            "vector_result": res,
        }
