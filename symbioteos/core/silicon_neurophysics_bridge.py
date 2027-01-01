"""
SymbioteOS v114.0 Core Module: Live Bare-Metal Silicon Neurophysics Telemetry
& Zero-Restart Control Bridge (`PHASEATTN_DIAG_FILE` + `PHASEATTN_LIVE_CTRL`)
=============================================================================
Pure-CPU (`0.0 MB` extra GPU VRAM) native bridge connecting SymbioteOS directly
to the live Engine v14/v15 `llama-server.exe` (`llama-context.cpp` & `qwen4exp.cpp`):

  1. Live NDJSON Silicon Telemetry Tail-Reader (`SiliconNeurophysicsBridge`):
     Incrementally tails `%LOCALAPPDATA%\\SymbioteOS\\phaseattn_diag.jsonl` emitted
     by `PHASEATTN_DIAG_FILE` + `PHASEATTN_DIAG_MOE=1` + `PHASEATTN_DIAG_GATE`:
       - `kind == "moe"` (`ffn_moe_logits-*`): live per-layer MoE router Shannon
         entropy (`H_router`), `top1_p`, `top8_sum_p`, and `margin_8_9` across all
         40 Qwen4 layers, splitting Early (`L0..L19`) vs Deep (`L20..L39`) + L35.
       - `kind == "lse"` (`phase_lse_*`): live per-layer Split-KV Archive vs
         Working free-energy (`LSE`) splitting Early QSA (`L3..L19` Presence) vs
         Deep QSA (`L23..L39` Payload) for Law XX Anomic Decoupling (`ADI`).
       - `kind == "gate"` (`attn_gate_sig-*`): live per-head sigmoid gate RMS
         sparsity (`PhaseGate` readiness for Muse-Glimmer-1.5-30B).
     Upgrades SymbioteOS's Law XX Firewall & 4-Cell Sheaf from `[CPU_SIMULATION]`
     proxy to real bare-metal `[SILICON_TELEMETRY]` (`NATIVE_SILICON_DIAG_FILE`).

  2. Bounded Zero-Restart Live Control Writer (`write_live_ctrl_file`):
     Writes strictly clamped `PHASEATTN_LIVE_CTRL` directives (`fp16_k_gain`,
     `arch_mu`, `qsa_layers`) consumed by `qwen4exp.cpp` without restarting the
     GPU server, enforcing `L35` Super-Bus warning lock and instant reset.

Strictly pure CPU (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path
from typing import Any

SILICON_BRIDGE_SCHEMA = "symbioteos.silicon_neurophysics_bridge.v1"
QWEN4_QSA_LAYERS: tuple[int, ...] = (3, 7, 11, 15, 19, 23, 27, 31, 35, 39)
EARLY_QSA_LAYERS: frozenset[int] = frozenset({3, 7, 11, 15, 19})
DEEP_QSA_LAYERS: frozenset[int] = frozenset({23, 27, 31, 35, 39})
MAX_DIAG_FILE_BYTES: int = 20 * 1024 * 1024


def default_diag_file_path() -> Path:
    env_p = str(os.environ.get("PHASEATTN_DIAG_FILE", "") or "").strip()
    if env_p:
        return Path(env_p).expanduser().resolve()
    local_app = str(os.environ.get("LOCALAPPDATA", "") or "").strip()
    if local_app:
        return (Path(local_app) / "SymbioteOS" / "phaseattn_diag.jsonl").resolve()
    return (Path.home() / ".local" / "share" / "symbioteos" / "phaseattn_diag.jsonl").resolve()


def default_live_ctrl_path() -> Path:
    env_p = str(os.environ.get("PHASEATTN_LIVE_CTRL", "") or "").strip()
    if env_p:
        return Path(env_p).expanduser().resolve()
    local_app = str(os.environ.get("LOCALAPPDATA", "") or "").strip()
    if local_app:
        return (Path(local_app) / "SymbioteOS" / "phaseattn_live_ctrl.txt").resolve()
    return (Path.home() / ".local" / "share" / "symbioteos" / "phaseattn_live_ctrl.txt").resolve()


def _extract_layer_idx(tensor_name: str) -> int | None:
    s = str(tensor_name or "").strip().lower()
    for pat in (
        r"[-_](\d+)$",
        r"(?:^|[-_])l?(\d+)(?:[-_][a-z0-9]+)?$",
        r"(?:^|[-_])l(\d+)(?:[-_]|$)",
    ):
        m = re.search(pat, s)
        if m:
            try:
                return int(m.group(1))
            except Exception:
                return None
    return None


def parse_diag_records(records: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Aggregate raw NDJSON telemetry frames emitted by Engine v14/v15 `llama-server`
    into live neurophysics signals for Law VIII, Law XV, Law XX & 4-Cell Sheaf.
    """
    moe_all: list[float] = []
    moe_early: list[float] = []
    moe_deep: list[float] = []
    moe_top8: list[float] = []
    moe_m89: list[float] = []
    l35_ent: list[float] = []
    moe_layers_seen: set[int] = set()

    lse_early_a: list[float] = []
    lse_early_f: list[float] = []
    lse_deep_a: list[float] = []
    lse_deep_f: list[float] = []
    lse_layers_seen: set[int] = set()

    gate_sparsities: list[float] = []
    n_exp_seen: int = 0
    last_step = 0
    last_pos = 0

    for rec in (records or []):
        if not isinstance(rec, dict):
            continue
        kind = str(rec.get("kind") or "").strip().lower()
        name = str(rec.get("name") or "")
        step = int(rec.get("step") or 0)
        pos = int(rec.get("pos") or 0)
        if step > last_step:
            last_step = step
        if pos > last_pos:
            last_pos = pos
        layer = _extract_layer_idx(name)

        if kind == "moe":
            ent = float(rec.get("entropy") or 0.0)
            moe_all.append(ent)
            if rec.get("n_exp") is not None:
                n_exp_seen = max(n_exp_seen, int(rec["n_exp"]))
            if rec.get("top8_sum_p") is not None:
                moe_top8.append(float(rec["top8_sum_p"]))
            if rec.get("margin_8_9") is not None:
                moe_m89.append(float(rec["margin_8_9"]))
            if layer is not None:
                moe_layers_seen.add(layer)
                if layer <= 19:
                    moe_early.append(ent)
                else:
                    moe_deep.append(ent)
                if layer == 35:
                    l35_ent.append(ent)

        elif kind == "lse":
            lname = name.lower()
            if "cv_lo" in lname or "cv_hi" in lname:
                continue
            mean_v = float(rec.get("mean") or 0.0)
            is_front = ("_f_" in lname) or lname.endswith("_f") or ("front" in lname) or ("work" in lname)
            is_arch = (not is_front) and (("_a_" in lname) or lname.endswith("_a") or ("arch" in lname) or ("_a_raw" in lname))
            if not (is_front or is_arch):
                continue
            if layer is not None:
                lse_layers_seen.add(layer)
                if layer in EARLY_QSA_LAYERS or layer <= 19:
                    if is_front:
                        lse_early_f.append(mean_v)
                    else:
                        lse_early_a.append(mean_v)
                else:
                    if is_front:
                        lse_deep_f.append(mean_v)
                    else:
                        lse_deep_a.append(mean_v)
            else:
                if is_front:
                    lse_deep_f.append(mean_v)
                elif is_arch:
                    lse_deep_a.append(mean_v)

        elif kind == "gate":
            rms_vals = rec.get("head_rms")
            if isinstance(rms_vals, list) and rms_vals:
                muted = sum(1 for x in rms_vals if float(x) < 0.04)
                gate_sparsities.append(muted / float(len(rms_vals)))

    has_live = bool(moe_all or lse_early_a or lse_deep_a or gate_sparsities)
    mean_ent = round(sum(moe_all) / len(moe_all), 4) if moe_all else None
    max_ent = round(max(moe_all), 4) if moe_all else None
    early_ent = round(sum(moe_early) / len(moe_early), 4) if moe_early else None
    deep_ent = round(sum(moe_deep) / len(moe_deep), 4) if moe_deep else None
    mean_top8 = round(sum(moe_top8) / len(moe_top8), 4) if moe_top8 else None
    min_m89 = round(min(moe_m89), 4) if moe_m89 else None
    l35_mean = round(sum(l35_ent) / len(l35_ent), 4) if l35_ent else None

    df_m: float | None = None
    early_presence: float | None = None
    deep_payload: float | None = None

    if lse_deep_a and lse_deep_f:
        df_m = round((sum(lse_deep_a) / len(lse_deep_a)) - (sum(lse_deep_f) / len(lse_deep_f)), 4)
        e_pull = (sum(lse_early_a) / len(lse_early_a)) - (sum(lse_early_f) / len(lse_early_f)) if (lse_early_a and lse_early_f) else df_m
        early_presence = round(max(0.0, min(1.0, 0.5 + 0.18 * e_pull)), 4)
        deep_payload = round(max(0.0, min(1.0, 0.5 + 0.18 * df_m)), 4)
        adi: float | None = round(early_presence - deep_payload, 4)
    elif early_ent is not None and deep_ent is not None:
        # Differential MoE stage calibration when BOTH early (L0..19) and deep (L20..39) layers are observed
        h_max = 5.5452 if n_exp_seen >= 200 else 4.8520
        early_presence = round(max(0.0, min(1.0, 1.0 - (early_ent / h_max))), 4)
        deep_payload = round(max(0.0, min(1.0, 1.0 - (deep_ent / h_max))), 4)
        adi = round(early_presence - deep_payload, 4)
    else:
        # Single-layer MoE telemetry (e.g. Qwen4 L39 under DFlash-2): keep ADI neutral (0.0) and judge via calibrated Z-score
        adi = 0.0 if has_live else None

    # v115.0 Empirical Architecture-Aware MoE Router Surprise Z-Score (calibrated on live Z13 silicon:
    # Qwen4-35B 256-expert L39 healthy baseline mu=5.30, sigma=0.15; Gemma4 128-expert mu=3.90, sigma=0.25)
    router_surprise_z: float | None = None
    router_health_regime = "STANDBY"
    if mean_ent is not None:
        mu_base, sig_base = (5.30, 0.15) if (n_exp_seen == 0 or n_exp_seen >= 200) else (3.90, 0.25)
        router_surprise_z = round((mean_ent - mu_base) / max(1e-6, sig_base), 3)
        if router_surprise_z >= 2.8:
            router_health_regime = "ROUTER_CONFUSION_SPIKE"
        elif router_surprise_z >= 1.5:
            router_health_regime = "ELEVATED_DISPERSION"
        else:
            router_health_regime = "CALM_ROUTING"
    gate_sparse = round(sum(gate_sparsities) / len(gate_sparsities), 4) if gate_sparsities else None

    out: dict[str, Any] = {
        "ok": True,
        "schema": SILICON_BRIDGE_SCHEMA,
        "telemetry_mode": "NATIVE_SILICON_DIAG_FILE" if has_live else "STANDBY_PROXY",
        "epistemic_tag": "SILICON_TELEMETRY" if has_live else "CPU_SIMULATION",
        "frames_parsed": len(records or []),
        "last_step": last_step,
        "last_pos": last_pos,
        "moe_frames": len(moe_all),
        "lse_frames": len(lse_early_a) + len(lse_early_f) + len(lse_deep_a) + len(lse_deep_f),
        "gate_frames": len(gate_sparsities),
        "n_exp_observed": n_exp_seen,
        "router_entropy": mean_ent,
        "router_entropy_max": max_ent,
        "router_surprise_z": router_surprise_z,
        "router_health_regime": router_health_regime,
        "moe_early_entropy": early_ent,
        "moe_deep_entropy": deep_ent,
        "moe_l35_superbus_entropy": l35_mean,
        "moe_top8_sum_p": mean_top8,
        "moe_min_margin_8_9": min_m89,
        "moe_layers_observed": len(moe_layers_seen),
        "lse_layers_observed": len(lse_layers_seen),
        "df_m": df_m,
        "early_presence": early_presence,
        "deep_payload": deep_payload,
        "adi": adi,
        "phasegate_head_sparsity": gate_sparse,
        "gpu_vram_mb": 0.0,
    }
    sha = hashlib.sha256(json.dumps(out, sort_keys=True, default=str).encode("utf-8")).hexdigest()
    out["telemetry_sha16"] = sha[:16]
    return out


class SiliconNeurophysicsBridge:
    """Zero-VRAM incremental tail-reader for live Engine v14/v15 `PHASEATTN_DIAG_FILE` NDJSON."""

    def __init__(
        self,
        *,
        diag_path: str | Path | None = None,
        ctrl_path: str | Path | None = None,
    ) -> None:
        self.diag_path = Path(diag_path).expanduser().resolve() if diag_path is not None else default_diag_file_path()
        self.ctrl_path = Path(ctrl_path).expanduser().resolve() if ctrl_path is not None else default_live_ctrl_path()
        self._last_offset: int = 0
        self.last_snapshot: dict[str, Any] = parse_diag_records([])

    def prepare_diag_file_for_boot(self) -> Path:
        """Ensure diag file parent exists and rotate cleanly if oversized (>20 MB)."""
        self.diag_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            if self.diag_path.is_file() and self.diag_path.stat().st_size > MAX_DIAG_FILE_BYTES:
                prev = self.diag_path.with_suffix(".prev.jsonl")
                tail_bytes = self.diag_path.read_bytes()[-1024 * 1024:]
                prev.write_bytes(tail_bytes)
                self.diag_path.write_bytes(b"")
        except Exception:
            pass
        self._last_offset = self.diag_path.stat().st_size if self.diag_path.is_file() else 0
        return self.diag_path

    def read_latest_telemetry(self, *, max_tail_lines: int = 240, incremental: bool = False) -> dict[str, Any]:
        """Read recent live NDJSON records emitted by `llama-server.exe` (`0.0 MB` VRAM)."""
        if not self.diag_path.is_file():
            return self.last_snapshot
        try:
            size = self.diag_path.stat().st_size
            if size <= 0:
                return self.last_snapshot
            if incremental and size >= self._last_offset and self._last_offset > 0:
                read_from = max(self._last_offset, size - 262144)
            else:
                read_from = max(0, size - 262144)
            with self.diag_path.open("rb") as fh:
                fh.seek(read_from)
                raw = fh.read().decode("utf-8", errors="replace")
            self._last_offset = size
        except Exception:
            return self.last_snapshot

        lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        if read_from > 0 and lines and not lines[0].startswith("{"):
            lines = lines[1:]
        recs: list[dict[str, Any]] = []
        for ln in lines[-max(10, int(max_tail_lines)):]:
            if ln.startswith("{") and ln.endswith("}"):
                try:
                    recs.append(json.loads(ln))
                except Exception:
                    continue
        if recs:
            snap = parse_diag_records(recs)
            snap["diag_file"] = str(self.diag_path)
            snap["diag_file_bytes"] = size
            self.last_snapshot = snap
        return self.last_snapshot


def write_live_ctrl_file(
    *,
    fp16_k_gain: float = 1.0,
    arch_mu: float = 0.0,
    qsa_layers: list[int] | tuple[int, ...] | None = None,
    ctrl_path: str | Path | None = None,
) -> dict[str, Any]:
    """
    Safely write a bounded `PHASEATTN_LIVE_CTRL` file consumed by `qwen4exp.cpp`
    with zero server restart (`0.0 MB` GPU VRAM). Enforces hard safety clamps and
    explicitly flags `L35` Super-Bus warnings if `L35` is muted (`arch_mu < -2.0`).
    """
    p = Path(ctrl_path).expanduser().resolve() if ctrl_path is not None else default_live_ctrl_path()
    gain = round(max(0.5, min(3.0, float(fp16_k_gain))), 4)
    mu = round(max(-20.0, min(20.0, float(arch_mu))), 4)
    clean_layers: list[int] = []
    if qsa_layers:
        for lv in qsa_layers:
            iv = int(lv)
            if iv in QWEN4_QSA_LAYERS and iv not in clean_layers:
                clean_layers.append(iv)
        clean_layers.sort()

    l35_warning = bool((not clean_layers or 35 in clean_layers) and mu < -2.0)
    tokens = [f"fp16_k_gain={gain:.4f}", f"arch_mu={mu:.4f}"]
    if clean_layers:
        tokens.append("qsa_layers=" + ",".join(str(x) for x in clean_layers))
    content = " ".join(tokens) + "\n"

    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".txt.tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(p)

    out = {
        "ok": True,
        "schema": "symbioteos.phaseattn_live_ctrl.v1",
        "ctrl_path": str(p),
        "directive": content.strip(),
        "fp16_k_gain": gain,
        "arch_mu": mu,
        "qsa_layers": clean_layers,
        "l35_superbus_warning": l35_warning,
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "gpu_vram_mb": 0.0,
    }
    out["ctrl_sha16"] = hashlib.sha256(json.dumps(out, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    return out


def reset_live_ctrl_file(ctrl_path: str | Path | None = None) -> dict[str, Any]:
    """Reset `PHASEATTN_LIVE_CTRL` immediately back to neutral (`fp16_k_gain=1.0 arch_mu=0.0`)."""
    return write_live_ctrl_file(fp16_k_gain=1.0, arch_mu=0.0, qsa_layers=None, ctrl_path=ctrl_path)
