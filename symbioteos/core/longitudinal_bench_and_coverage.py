"""
SymbioteOS v92.0 Core Module: Longitudinal Regression Benchmark Ledger &
111-Organ Coverage / Dormancy Auditor
=========================================================================
Pure-CPU (0.0 MB GPU VRAM, zero cortex_lab imports) self-optimization telemetry:
  1. LongitudinalBenchmarkLedger: SHA-256-sealed history of SymbioteOS runtime
     & verification milestones (tok/s, spec_alpha, Slot-1 cos, ECE, test counts)
     with deterministic regression detection across releases.
  2. audit_organ_coverage_and_dormancy: Scans OrganRegistry manifests and live
     invocation stats across every cluster to identify active organs, dormant
     organs, and underrepresented capability domains.

Strictly 0.0 MB GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any


def _canonical_sha(obj: dict[str, Any]) -> str:
    body = {k: v for k, v in obj.items() if k != "entry_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    ).hexdigest()


class LongitudinalBenchmarkLedger:
    """SHA-256-sealed persistent benchmark ledger catching silent regressions across versions."""

    def __init__(self, store_path: Path | str | None = None) -> None:
        self.store_path = Path(store_path) if store_path is not None else None
        self.entries: list[dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        if self.store_path is None or not self.store_path.is_file() or self.store_path.is_symlink():
            return
        try:
            raw = json.loads(self.store_path.read_text(encoding="utf-8"))
            if isinstance(raw.get("entries"), list):
                self.entries = [e for e in raw["entries"][-64:] if isinstance(e, dict)]
        except Exception:
            pass

    def _save(self) -> None:
        if self.store_path is None:
            return
        try:
            self.store_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.store_path.with_suffix(self.store_path.suffix + f".tmp.{os.getpid()}")
            tmp.write_text(
                json.dumps(
                    {
                        "schema": "symbioteos.longitudinal_bench_ledger.v1",
                        "entries": self.entries[-64:],
                        "updated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    },
                    indent=2,
                ) + "\n",
                encoding="utf-8",
            )
            os.replace(tmp, self.store_path)
        except Exception:
            pass

    def record_run(
        self,
        *,
        version: str,
        label: str = "release_benchmark",
        decode_tok_s: float,
        spec_alpha: float | None = None,
        slot1_cos: float = 1.0,
        ece: float = 0.02,
        tests_passed: int = 0,
        ovip_verified: int = 37,
        on_ac: bool = True,
    ) -> dict[str, Any]:
        prev = self.entries[-1] if self.entries else None
        tok_delta_pct = 0.0
        regression_reasons: list[str] = []
        if prev is not None and bool(prev.get("on_ac", True)) == bool(on_ac):
            prev_tps = float(prev.get("decode_tok_s", 0.0) or 0.0)
            if prev_tps > 1e-6:
                tok_delta_pct = round(100.0 * (float(decode_tok_s) - prev_tps) / prev_tps, 2)
                if tok_delta_pct < -12.0:
                    regression_reasons.append(f"decode_tok_s regressed {tok_delta_pct:+.1f}% vs {prev.get('version')}")
        if float(slot1_cos) < 0.999:
            regression_reasons.append(f"slot1_cos dropped to {float(slot1_cos):.5f} (< 0.999)")
        if float(ece) > 0.035:
            regression_reasons.append(f"ece exceeded 0.035 ({float(ece):.4f})")

        entry: dict[str, Any] = {
            "ts_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "version": str(version),
            "label": str(label)[:64],
            "on_ac": bool(on_ac),
            "decode_tok_s": round(float(decode_tok_s), 2),
            "spec_alpha": round(float(spec_alpha), 4) if spec_alpha is not None else None,
            "slot1_cos": round(float(slot1_cos), 6),
            "ece": round(float(ece), 4),
            "tests_passed": int(tests_passed),
            "ovip_verified": int(ovip_verified),
            "tok_s_delta_pct_vs_prev": tok_delta_pct,
            "regression_detected": bool(regression_reasons),
            "regression_reasons": regression_reasons,
        }
        entry["entry_sha256"] = _canonical_sha(entry)
        self.entries.append(entry)
        if len(self.entries) > 64:
            self.entries = self.entries[-64:]
        self._save()
        return entry

    def verify_integrity(self) -> dict[str, Any]:
        tampered = [
            i for i, e in enumerate(self.entries)
            if str(e.get("entry_sha256", "")) != _canonical_sha(e)
        ]
        return {
            "ok": len(tampered) == 0,
            "entries_count": len(self.entries),
            "tampered_indices": tampered,
        }

    def snapshot(self) -> dict[str, Any]:
        return {
            "ok": True,
            "schema": "symbioteos.longitudinal_bench_ledger.v1",
            "entries_count": len(self.entries),
            "latest": dict(self.entries[-1]) if self.entries else None,
            "integrity": self.verify_integrity(),
            "gpu_vram_mb": 0.0,
        }


def audit_organ_coverage_and_dormancy(registry: Any) -> dict[str, Any]:
    """
    Deterministic audit of all registered Zero-Trust organs across capability clusters:
    reports active vs dormant organs, read-only reflex share, and domain balance.
    """
    if registry is None or not hasattr(registry, "manifests"):
        return {"ok": False, "error": "organ_registry_unavailable"}
    manifests = dict(getattr(registry, "manifests", {}) or {})
    stats = dict(getattr(registry, "invocation_stats", {}) or {})
    cluster_totals: dict[str, int] = {}
    cluster_fired: dict[str, int] = {}
    active_organs: list[str] = []
    dormant_organs: list[str] = []

    for name, m in sorted(manifests.items()):
        cl = str(getattr(m, "cluster", "general") or "general")
        cluster_totals[cl] = cluster_totals.get(cl, 0) + 1
        st = stats.get(name) or {}
        calls = int(st.get("calls", 0) or 0)
        if calls > 0:
            active_organs.append(name)
            cluster_fired[cl] = cluster_fired.get(cl, 0) + 1
        else:
            dormant_organs.append(name)

    total = len(manifests)
    return {
        "ok": True,
        "total_registered_organs": total,
        "active_organs_count": len(active_organs),
        "dormant_organs_count": len(dormant_organs),
        "active_utilization_pct": round(100.0 * len(active_organs) / max(total, 1), 2),
        "cluster_manifest_counts": dict(sorted(cluster_totals.items())),
        "cluster_active_counts": dict(sorted(cluster_fired.items())),
        "dormant_sample": dormant_organs[:16],
        "gpu_vram_mb": 0.0,
    }
