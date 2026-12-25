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
            "modes": ["schematic", "plot", "callout"],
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

        action = str(req.get("action") or req.get("mode") or "").strip().lower()
        if not action:
            if "series" in req:
                action = "plot"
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
        else:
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

        if not res.get("ok"):
            return {
                "organ": "Organ87_VectorStudio",
                "verifier_status": "EXEC_FAIL",
                "exact_value": str(res.get("error") or "render_failed")[:140],
                "summary": f"Organ 87 Vector Studio error: {res.get('error')}",
                "vector_result": res,
            }

        vis = res["visual"]
        val = f"{res['mode']} | {res['title'][:48]} | SHA:{vis['sha256'][:10]} | {res['elapsed_ms']}ms"
        return {
            "organ": "Organ87_VectorStudio",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": val,
            "summary": (
                f"Organ 87 Vector Studio rendered crisp SVG `{res['title']}` ({res['mode']}, "
                f"{res['elapsed_ms']}ms, 0.0 MB VRAM, SHA {vis['sha256'][:12]}, exact typography with zero AI text distortion)."
            ),
            "visual": vis,
            "vector_result": res,
        }
