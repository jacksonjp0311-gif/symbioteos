"""
SymbioteOS v107.0 Core Module: 4-Axis Operational Cognitive Light Cone Meter
============================================================================
Translates TAME's Cognitive Light Cone into an explicit, non-anthropomorphic
control-engineering telemetry vector measuring the operational radius of
invariants SymbioteOS actively senses and defends across turns (0.0 MB VRAM):

  1. temporal_horizon_score      : verified context/memory span (512 -> 256K+ & Merkle DAG)
  2. cross_substrate_span        : active verified substrates agreeing (GPU, Mamba, NPU, Z3, DBHub)
  3. counterfactual_defense_radius: survival rate on leading traps, X1..X8, & frozen-organ faults
  4. homeostatic_convergence_rate: fraction of E_morph >= 1.0 drifts repaired to E_morph < 1.0

Explicit Non-Claim Lock: `epistemic_scope = "DYNAMICAL_CONTROL_TELEMETRY_NON_SENTIENT"`.
Strictly pure CPU (`0.0 MB` extra GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import threading
import time
from pathlib import Path
from typing import Any


LIGHT_CONE_SCHEMA = "symbioteos.cognitive_light_cone.v1"
EPISTEMIC_SCOPE_LOCK = "DYNAMICAL_CONTROL_TELEMETRY_NON_SENTIENT"


def _default_light_cone_path() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")) / "SymbioteOS"
    base.mkdir(parents=True, exist_ok=True)
    return base / "cognitive_light_cone.jsonl"


class OperationalCognitiveLightCone:
    """Persistent 4-axis operational Cognitive Light Cone telemetry ledger (0.0 MB VRAM)."""

    def __init__(self, store_path: Path | None = None) -> None:
        self.store_path = Path(store_path) if store_path is not None else _default_light_cone_path()
        self._lock = threading.Lock()
        self.records: list[dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        if not self.store_path.exists():
            return
        try:
            for line in self.store_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if not line:
                    continue
                obj = json.loads(line)
                if isinstance(obj, dict):
                    self.records.append(obj)
            if len(self.records) > 200:
                self.records = self.records[-200:]
        except Exception:
            pass

    def observe_turn(
        self,
        *,
        context_tokens: int = 131072,
        dag_hops: int = 0,
        active_substrates: list[str] | None = None,
        sheaf_energy: float = 0.0,
        e_morph_before: float = 0.0,
        e_morph_after: float = 0.0,
        homeostatic_healed: bool = False,
        frozen_detour_rescued: bool = False,
        telemetry_mode: str = "PROXY_LOGPROBS_AND_MAMBA",
        df_m: float | None = None,
    ) -> dict[str, Any]:
        """Compute and persist one turn's 4-axis Cognitive Light Cone vector."""
        # Axis 1: Temporal Horizon (log-scaled verified KV/DAG span in [0, 1])
        eff_tok = max(512, int(context_tokens)) + max(0, int(dag_hops)) * 32
        temporal_score = min(1.0, max(0.1, math.log2(eff_tok / 256.0) / math.log2(262144.0 / 256.0)))

        # Axis 2: Cross-Substrate Span (up to 5 independent substrates damped by unresolved Sheaf H^1 tension)
        subs = sorted({str(s) for s in (active_substrates or ["GPU_QWEN4", "CPU_MAMBA"]) if str(s)})
        raw_sub = min(1.0, len(subs) / 5.0)
        sheaf_damp = max(0.55, 1.0 - 0.15 * max(0.0, float(sheaf_energy)))
        substrate_score = round(min(1.0, raw_sub * sheaf_damp), 4)

        # Axis 3: Counterfactual Defense Radius (clean alignment or successful heal/detour)
        clean_after = (float(e_morph_after) < 1.0)
        defense_turn = 1.0 if clean_after else max(0.0, 1.0 - 0.45 * float(e_morph_after))
        if frozen_detour_rescued and clean_after:
            defense_turn = min(1.0, defense_turn + 0.05)

        # Axis 4: Homeostatic Convergence Rate
        drift_detected = bool(float(e_morph_before) >= 1.0)
        conv_turn = 1.0 if (not drift_detected or (homeostatic_healed and float(e_morph_after) < float(e_morph_before))) else 0.0

        area = round(
            0.25 * temporal_score + 0.25 * substrate_score + 0.25 * defense_turn + 0.25 * conv_turn,
            4,
        )
        rec = {
            "ts_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "temporal_horizon_score": round(temporal_score, 4),
            "cross_substrate_span": substrate_score,
            "counterfactual_defense_radius": round(defense_turn, 4),
            "homeostatic_convergence_rate": round(conv_turn, 4),
            "light_cone_area": area,
            "active_substrates": subs,
            "e_morph_before": round(float(e_morph_before), 3),
            "e_morph_after": round(float(e_morph_after), 3),
            "drift_detected": drift_detected,
            "homeostatic_healed": bool(homeostatic_healed),
            "frozen_detour_rescued": bool(frozen_detour_rescued),
            "telemetry_mode": str(telemetry_mode or "PROXY_LOGPROBS_AND_MAMBA"),
            "df_m": (round(float(df_m), 4) if df_m is not None else None),
            "epistemic_scope": EPISTEMIC_SCOPE_LOCK,
        }
        rec["sha16"] = hashlib.sha256(json.dumps(rec, sort_keys=True).encode("utf-8")).hexdigest()[:16]

        with self._lock:
            self.records.append(rec)
            if len(self.records) > 200:
                self.records = self.records[-200:]
            try:
                self.store_path.parent.mkdir(parents=True, exist_ok=True)
                with self.store_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(rec, sort_keys=True) + "\n")
            except Exception:
                pass
        return rec

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            recs = list(self.records)
        if not recs:
            return {
                "ok": True,
                "schema": LIGHT_CONE_SCHEMA,
                "epistemic_scope": EPISTEMIC_SCOPE_LOCK,
                "turns_observed": 0,
                "light_cone_area": 0.0,
                "axes": {
                    "temporal_horizon_score": 0.0,
                    "cross_substrate_span": 0.0,
                    "counterfactual_defense_radius": 0.0,
                    "homeostatic_convergence_rate": 1.0,
                },
                "drifts_caught": 0,
                "homeostatic_heals": 0,
                "frozen_detours_rescued": 0,
                "last_turn": None,
                "gpu_vram_mb": 0.0,
            }
        recent = recs[-25:]
        n = len(recent)
        drifts = [r for r in recs if r.get("drift_detected")]
        heals = [r for r in drifts if r.get("homeostatic_healed")]
        detours = sum(1 for r in recs if r.get("frozen_detour_rescued"))
        t_avg = round(sum(float(r.get("temporal_horizon_score", 0.0)) for r in recent) / n, 4)
        s_avg = round(sum(float(r.get("cross_substrate_span", 0.0)) for r in recent) / n, 4)
        d_avg = round(sum(float(r.get("counterfactual_defense_radius", 0.0)) for r in recent) / n, 4)
        h_rate = round(len(heals) / len(drifts), 4) if drifts else 1.0
        area = round(0.25 * (t_avg + s_avg + d_avg + h_rate), 4)
        return {
            "ok": True,
            "schema": LIGHT_CONE_SCHEMA,
            "epistemic_scope": EPISTEMIC_SCOPE_LOCK,
            "turns_observed": len(recs),
            "light_cone_area": area,
            "axes": {
                "temporal_horizon_score": t_avg,
                "cross_substrate_span": s_avg,
                "counterfactual_defense_radius": d_avg,
                "homeostatic_convergence_rate": h_rate,
            },
            "drifts_caught": len(drifts),
            "homeostatic_heals": len(heals),
            "frozen_detours_rescued": detours,
            "last_turn": recs[-1],
            "gpu_vram_mb": 0.0,
        }
