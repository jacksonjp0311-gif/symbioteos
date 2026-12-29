"""
SymbioteOS v85.0 Core Module: Active Topological Immune Memory & Kinetic Proofreading
=====================================================================================
Pure-CPU (0.0 MB GPU VRAM) implementation of Active Topological Immunology over
SymbioteOS's real tri-species geometry:
  - Real substrate dimensions: Qwen4 Slot-1 (2048-d) + Mamba-370M L46 (1024-d) +
    XDNA 2 NPU BGE (384-d), unified into the 64-d `UnifiedCognitiveBus64D`.
  - Layer 1 (Topological Antigen Detection): Tracks adaptive running thresholds
    `theta_e` across Organ 46's 7 Cellular Sheaf edges + Organ 66 typed H^1 edges
    and fires structured sigmoid antigen events `A_e(x) = sigmoid(tau*(r_e - theta_e))`.
  - Layer 2 (Persistent 64D Antibody Memory Sheaf): Stores resolved sheaf-tear
    geometries as SHA-256-sealed antibody traces `(phi_64d, fired_edges, residuals,
    resolved_weights, rescuing_organs, outcome_verified)`.
  - Layer 3 (Kernel Parallel-Transport Pre-Compensation): Before Qwen4 decodes
    token #1, queries the cosine neighborhood `N_eps(phi_64d)` of prior verified
    antibodies to compute bounded species weight shifts `(dw_Q, dw_M, dw_N)`
    clamped to [-0.12, +0.12] and pre-arm rescuing organs in Organ 103/104.
  - Layer 4 (Exact Cohomological Repertoire Diversity via Organ 108): Builds the
    Vietoris-Rips neighborhood complex over stored antibody fingerprints and
    computes exact Betti numbers (beta_0 failure families, beta_1 cyclic
    substrate obstructions) and Hodge curl energy.
  - Layer 5 (Self-Design Kinetic Proofreading Gate): Pure-CPU Hopfield-Ninio
    post-generation check catching substrate-dimension drift, miscounted printed
    DNA/RNA sequence lengths, and unexecuted RNA fold claims before sealing.

Strictly 0.0 MB Python GPU VRAM. Pure stdlib + NumPy. Zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import threading
import time
from pathlib import Path
from typing import Any

import numpy as np


# Ground-truth bare-metal ROG Flow Z13 substrate dimensions (immutable hardware facts)
REAL_SUBSTRATE_DIMS: dict[str, int] = {
    "qwen4_slot1": 2048,
    "mamba370m_l46": 1024,
    "xdna2_npu_bge": 384,
    "cognitive_bus": 64,
    "organ64_probe": 56,
}

# Default adaptive residual thresholds per sheaf edge (higher residual = higher disagreement)
DEFAULT_EDGE_THRESHOLDS: dict[str, float] = {
    "routing_QM": 0.34,
    "routing_QH": 0.36,
    "routing_ML": 0.34,
    "margin_QL": 0.32,
    "geom_coherence_HM": 0.38,
    "integrity_QW": 0.30,
    "integrity_LW": 0.35,
    "gpu_cpu": 0.34,
    "gpu_npu": 0.36,
    "cpu_npu": 0.34,
}


def _sigmoid(z: float) -> float:
    zc = max(-30.0, min(30.0, float(z)))
    return 1.0 / (1.0 + math.exp(-zc))


def _unit64(vec: Any) -> np.ndarray:
    if vec is None:
        return np.zeros(64, dtype=np.float32)
    arr = np.asarray(vec, dtype=np.float32).reshape(-1)
    if arr.size != 64 or not np.isfinite(arr).all():
        out = np.zeros(64, dtype=np.float32)
        n = min(64, arr.size)
        if n > 0 and np.isfinite(arr[:n]).all():
            out[:n] = arr[:n]
        arr = out
    nrm = float(np.linalg.norm(arr))
    if nrm < 1e-8:
        return np.zeros(64, dtype=np.float32)
    return (arr / nrm).astype(np.float32)


def _atomic_write_json(path: Path, obj: dict[str, Any]) -> None:
    if path.exists() and path.is_symlink():
        raise PermissionError(f"Refusing to write through symlink: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".tmp.{os.getpid()}")
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


class TopologicalImmuneMemory:
    """
    Active Topological Immune System over SymbioteOS's 64D Cognitive Bus & Cellular Sheaf.
    """

    MAX_ANTIBODIES: int = 256
    NEIGHBOR_COS_THRESH: float = 0.72
    MAX_WEIGHT_SHIFT: float = 0.12
    TAU_SHARPNESS: float = 10.0

    def __init__(self, store_path: Path | str | None = None) -> None:
        self.store_path = Path(store_path) if store_path is not None else None
        self._lock = threading.RLock()

        self.thresholds: dict[str, float] = dict(DEFAULT_EDGE_THRESHOLDS)
        self.edge_ema: dict[str, dict[str, float]] = {
            e: {"mean": th * 0.55, "var": 0.012, "n": 0}
            for e, th in self.thresholds.items()
        }
        self.antibodies: list[dict[str, Any]] = []
        self.antigens_fired_total: int = 0
        self.precompensations_total: int = 0
        self.kinetic_catches_total: int = 0
        self.last_antigen_event: dict[str, Any] = {}
        self.last_precomp: dict[str, Any] = {}
        self.last_diversity: dict[str, Any] = {
            "antibody_count": 0,
            "beta_0": 0,
            "beta_1": 0,
            "hodge_curl_energy": 0.0,
            "repertoire_diversity": 0.0,
            "vr_edges": 0,
            "vr_triangles": 0,
        }
        self.last_proofread: dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        if self.store_path is None or not self.store_path.is_file():
            return
        if self.store_path.is_symlink():
            return
        try:
            raw = json.loads(self.store_path.read_text(encoding="utf-8"))
            if isinstance(raw.get("thresholds"), dict):
                for k, v in raw["thresholds"].items():
                    if k in self.thresholds:
                        self.thresholds[k] = round(max(0.16, min(0.75, float(v))), 4)
            if isinstance(raw.get("edge_ema"), dict):
                for k, v in raw["edge_ema"].items():
                    if k in self.edge_ema and isinstance(v, dict):
                        self.edge_ema[k] = {
                            "mean": float(v.get("mean", 0.15)),
                            "var": max(1e-4, float(v.get("var", 0.012))),
                            "n": int(v.get("n", 0)),
                        }
            if isinstance(raw.get("antibodies"), list):
                self.antibodies = [a for a in raw["antibodies"][-self.MAX_ANTIBODIES:] if isinstance(a, dict)]
            self.antigens_fired_total = int(raw.get("antigens_fired_total", 0))
            self.precompensations_total = int(raw.get("precompensations_total", 0))
            self.kinetic_catches_total = int(raw.get("kinetic_catches_total", 0))
            if isinstance(raw.get("last_diversity"), dict):
                self.last_diversity = dict(raw["last_diversity"])
        except Exception:
            pass

    def _save(self) -> None:
        if self.store_path is None:
            return
        try:
            _atomic_write_json(
                self.store_path,
                {
                    "schema": "symbioteos.topological_immune_memory.v1",
                    "thresholds": self.thresholds,
                    "edge_ema": self.edge_ema,
                    "antibodies": self.antibodies[-self.MAX_ANTIBODIES:],
                    "antigens_fired_total": self.antigens_fired_total,
                    "precompensations_total": self.precompensations_total,
                    "kinetic_catches_total": self.kinetic_catches_total,
                    "last_diversity": self.last_diversity,
                    "updated_at": round(time.time(), 2),
                },
            )
        except Exception:
            pass

    @staticmethod
    def _extract_edge_residuals(
        sheaf_res: dict[str, Any] | None = None,
        typed_h1: dict[str, Any] | None = None,
    ) -> dict[str, float]:
        residuals: dict[str, float] = {}
        sr = sheaf_res if isinstance(sheaf_res, dict) else {}
        er = sr.get("edge_residuals") or sr.get("edges") or {}
        if isinstance(er, dict):
            for k, v in er.items():
                if isinstance(v, (int, float)):
                    residuals[str(k)] = round(abs(float(v)), 4)
                elif isinstance(v, dict) and "residual" in v:
                    residuals[str(k)] = round(abs(float(v["residual"])), 4)
        elif isinstance(er, list):
            for item in er:
                if isinstance(item, dict) and item.get("edge"):
                    residuals[str(item["edge"])] = round(abs(float(item.get("residual", item.get("energy", 0.0)))), 4)
        th1 = typed_h1 if isinstance(typed_h1, dict) else {}
        for field_nm in ("pairwise_energies", "edge_pressures", "edges"):
            ep = th1.get(field_nm)
            if isinstance(ep, dict):
                for k, v in ep.items():
                    kl = str(k).lower().replace("-", "_")
                    if isinstance(v, (int, float)):
                        residuals[kl] = round(abs(float(v)), 4)
        # Fallback from scalar sheaf_energy if per-edge dict is absent
        if not residuals and sr.get("sheaf_energy") is not None:
            e_val = max(0.0, float(sr.get("sheaf_energy", 0.0)))
            dom = str(sr.get("dominant_edge") or "routing_QM")
            residuals[dom] = round(min(1.5, math.sqrt(e_val / 2.0)), 4)
        return residuals

    def pre_turn_sense_and_compensate(
        self,
        *,
        bus_vec_64d: Any,
        sheaf_res: dict[str, Any] | None = None,
        typed_h1: dict[str, Any] | None = None,
        base_weights: tuple[float, float, float] = (0.34, 0.33, 0.33),
        prompt_preview: str = "",
    ) -> dict[str, Any]:
        """
        Layer 1 + Layer 3 (< 0.5 ms CPU, 0 MB VRAM):
          1. Score live sheaf edge residuals against adaptive thresholds -> antigen activations A_e(x).
          2. Query 64D antibody memory neighborhood for kernel parallel-transport pre-compensation.
        """
        t0 = time.perf_counter()
        phi = _unit64(bus_vec_64d)
        residuals = self._extract_edge_residuals(sheaf_res, typed_h1)
        fired_edges: list[dict[str, Any]] = []
        antigen_load = 0.0

        with self._lock:
            for edge, res_val in sorted(residuals.items()):
                th = float(self.thresholds.get(edge, 0.35))
                act = _sigmoid(self.TAU_SHARPNESS * (res_val - th))
                if act > 0.5:
                    fired_edges.append({
                        "edge": edge,
                        "residual": round(res_val, 4),
                        "threshold": round(th, 4),
                        "activation": round(act, 4),
                        "coherence": round(max(0.0, 1.0 - res_val), 4),
                    })
                    antigen_load += act

            if fired_edges:
                self.antigens_fired_total += 1

            # Kernel parallel-transport over verified 64D antibody traces in N_eps(phi)
            matches: list[tuple[float, dict[str, Any]]] = []
            if float(np.linalg.norm(phi)) > 0.5 and self.antibodies:
                now_ts = time.time()
                for ab in self.antibodies:
                    if not ab.get("outcome_verified", True):
                        continue
                    v = _unit64(ab.get("phi_64d"))
                    cos = float(np.dot(phi, v))
                    if cos >= self.NEIGHBOR_COS_THRESH:
                        age_h = max(0.0, (now_ts - float(ab.get("ts", now_ts))) / 3600.0)
                        recency = math.exp(-age_h / 72.0)
                        kern_w = ((cos - self.NEIGHBOR_COS_THRESH) / (1.0 - self.NEIGHBOR_COS_THRESH + 1e-6)) * (0.4 + 0.6 * recency)
                        matches.append((kern_w, ab))

            matches.sort(key=lambda kv: -kv[0])
            top_matches = matches[:6]
            dw = np.zeros(3, dtype=np.float64)
            prearmed: dict[str, float] = {}
            if top_matches:
                w_sum = sum(w for w, _ in top_matches) + 1e-9
                base_arr = np.asarray(base_weights, dtype=np.float64)
                for w, ab in top_matches:
                    rw = ab.get("resolved_weights")
                    if isinstance(rw, (list, tuple)) and len(rw) == 3:
                        dw += (w / w_sum) * (np.asarray(rw, dtype=np.float64) - base_arr)
                    for org in ab.get("rescuing_organs") or []:
                        prearmed[str(org)] = max(prearmed.get(str(org), 0.0), round(min(0.25, 0.12 + 0.15 * w), 4))
                # Strict homeostatic clamp so no substrate is ever zeroed out
                dw = np.clip(dw * 0.65, -self.MAX_WEIGHT_SHIFT, self.MAX_WEIGHT_SHIFT)
                self.precompensations_total += 1

            comp_raw = np.clip(np.asarray(base_weights, dtype=np.float64) + dw, 0.12, 0.72)
            comp_norm = comp_raw / float(np.sum(comp_raw))

            antigen_ev = {
                "fired": len(fired_edges) > 0,
                "antigen_load": round(antigen_load, 4),
                "fired_edges": fired_edges,
                "edge_coherence": {k: round(max(0.0, 1.0 - v), 4) for k, v in residuals.items()},
                "prompt_preview": str(prompt_preview or "")[:72],
                "ts": round(time.time(), 2),
            }
            precomp_ev = {
                "active": len(top_matches) > 0,
                "matched_antibodies": len(top_matches),
                "top_match_sha": str(top_matches[0][1].get("sha16", "")) if top_matches else "",
                "base_weights": [round(float(x), 4) for x in base_weights],
                "compensated_weights": [round(float(x), 4) for x in comp_norm],
                "weight_delta": [round(float(x), 4) for x in dw],
                "prearmed_organs": sorted(prearmed.keys()),
                "prearm_boosts": prearmed,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            }
            self.last_antigen_event = antigen_ev
            self.last_precomp = precomp_ev
            return {
                "antigen": antigen_ev,
                "precompensation": precomp_ev,
                "prearmed_organs": precomp_ev["prearmed_organs"],
                "prearm_boosts": prearmed,
                "compensated_weights": precomp_ev["compensated_weights"],
            }

    def record_resolution(
        self,
        *,
        bus_vec_64d: Any,
        sheaf_res: dict[str, Any] | None = None,
        typed_h1: dict[str, Any] | None = None,
        resolved_weights: tuple[float, float, float] | list[float] = (0.34, 0.33, 0.33),
        rescuing_organs: list[str] | None = None,
        outcome_verified: bool = True,
        domain: str = "GENERAL",
        prompt_preview: str = "",
        organ108: Any = None,
        pre_turn_antigen_fired: bool = False,
        w_holonomy: float = 0.0,
    ) -> dict[str, Any]:
        """
        Layer 2 + Layer 4:
          - Update running adaptive edge thresholds theta_e (homeostatic EMA).
          - If an antigen fired (or sheaf energy >= 0.45), store a SHA-256-sealed 64D antibody.
          - Recompute exact Vietoris-Rips beta_0, beta_1, and Hodge repertoire diversity.
        """
        phi = _unit64(bus_vec_64d)
        residuals = self._extract_edge_residuals(sheaf_res, typed_h1)
        sheaf_e = float((sheaf_res or {}).get("sheaf_energy", 0.0))
        fired = [e for e, rv in residuals.items() if rv > float(self.thresholds.get(e, 0.35))]

        with self._lock:
            # Homeostatic threshold adaptation (slow EMA keeps thresholds tracking steady-state noise floor)
            alpha = 0.06
            for e, rv in residuals.items():
                st = self.edge_ema.setdefault(e, {"mean": rv, "var": 0.012, "n": 0})
                diff = rv - st["mean"]
                st["mean"] = round(st["mean"] + alpha * diff, 5)
                st["var"] = round(max(0.001, (1.0 - alpha) * st["var"] + alpha * (diff * diff)), 5)
                st["n"] = int(st["n"]) + 1
                self.thresholds[e] = round(max(0.18, min(0.72, st["mean"] + 1.8 * math.sqrt(st["var"]))), 4)

            stored = False
            ab_rec: dict[str, Any] | None = None
            has_rescue = bool(rescuing_organs) and bool(outcome_verified)
            should_crystallize = bool(
                fired
                or sheaf_e >= 0.45
                or pre_turn_antigen_fired
                or (float(w_holonomy) >= 0.16 and has_rescue)
            )
            # Deduplicate near-identical antibody vectors (cos >= 0.988) to keep Vietoris-Rips repertoire diverse
            near_dup = False
            if should_crystallize and float(np.linalg.norm(phi)) > 0.5 and self.antibodies:
                for existing in self.antibodies[-32:]:
                    ev = _unit64(existing.get("phi_64d"))
                    if float(np.dot(phi, ev)) >= 0.988 and str(existing.get("domain", "")) == str(domain or "GENERAL"):
                        near_dup = True
                        break
            if should_crystallize and (not near_dup) and float(np.linalg.norm(phi)) > 0.5:
                rw = [round(float(x), 4) for x in list(resolved_weights)[:3]]
                if len(rw) < 3:
                    rw = [0.34, 0.33, 0.33]
                body = {
                    "phi_64d": [round(float(x), 5) for x in phi.tolist()],
                    "fired_edges": sorted(set(fired or [str((sheaf_res or {}).get("dominant_edge") or "wilson_loop_rescue")])),
                    "edge_residuals": residuals,
                    "sheaf_energy": round(sheaf_e, 4),
                    "w_holonomy": round(float(w_holonomy), 5),
                    "resolved_weights": rw,
                    "rescuing_organs": sorted(set(str(o) for o in (rescuing_organs or []) if o))[:8],
                    "outcome_verified": bool(outcome_verified),
                    "domain": str(domain or "GENERAL"),
                    "prompt_preview": str(prompt_preview or "")[:72],
                    "ts": round(time.time(), 2),
                }
                sha = hashlib.sha256(
                    json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
                ).hexdigest()
                body["sha16"] = sha[:16]
                self.antibodies.append(body)
                if len(self.antibodies) > self.MAX_ANTIBODIES:
                    self.antibodies = self.antibodies[-self.MAX_ANTIBODIES:]
                stored = True
                ab_rec = body

            self.last_diversity = self.compute_repertoire_diversity(organ108=organ108)
            self._save()
            return {
                "stored": stored,
                "antibody_sha16": ab_rec["sha16"] if ab_rec else "",
                "fired_edges": fired,
                "repertoire": self.last_diversity,
            }

    def compute_repertoire_diversity(self, *, organ108: Any = None, vr_cos_thresh: float = 0.65) -> dict[str, Any]:
        """
        Compute exact Vietoris-Rips simplicial Betti numbers (beta_0, beta_1) and Hodge
        curl energy over stored 64D antibody fingerprints (using Organ 108 if supplied,
        or exact pure-NumPy boundary matrices B1/B2 directly).
        """
        with self._lock:
            n = len(self.antibodies)
            if n == 0:
                return {
                    "antibody_count": 0,
                    "beta_0": 0,
                    "beta_1": 0,
                    "hodge_curl_energy": 0.0,
                    "repertoire_diversity": 0.0,
                    "vr_edges": 0,
                    "vr_triangles": 0,
                }
            vecs = np.vstack([_unit64(a.get("phi_64d")) for a in self.antibodies[-64:]])
            m = vecs.shape[0]
            sim = vecs @ vecs.T
            edges: list[tuple[int, int]] = []
            edge_flows: list[float] = []
            adj: dict[int, set[int]] = {i: set() for i in range(m)}
            for i in range(m):
                for j in range(i + 1, m):
                    if float(sim[i, j]) >= float(vr_cos_thresh):
                        edges.append((i, j))
                        adj[i].add(j)
                        adj[j].add(i)
                        ei = float(self.antibodies[-m + i].get("sheaf_energy", 0.0))
                        ej = float(self.antibodies[-m + j].get("sheaf_energy", 0.0))
                        edge_flows.append(round(ej - ei, 4))
            triangles: list[tuple[int, int, int]] = []
            for i in range(m):
                for j in sorted(adj[i]):
                    if j <= i:
                        continue
                    for k in sorted(adj[i] & adj[j]):
                        if k > j:
                            triangles.append((i, j, k))

            if organ108 is not None and hasattr(organ108, "simplicial_hodge_decompose") and edges:
                try:
                    hres = organ108.simplicial_hodge_decompose(
                        n_nodes=m,
                        edges=edges,
                        triangles=triangles,
                        edge_flow=edge_flows,
                    )
                    b0 = int(hres.get("beta_0", 1))
                    b1 = int(hres.get("beta_1", 0))
                    curl_e = round(float(hres.get("curl_energy", 0.0)), 4)
                    div = round((b0 + b1) / max(1.0, float(m)), 4)
                    return {
                        "antibody_count": n,
                        "beta_0": b0,
                        "beta_1": b1,
                        "hodge_curl_energy": curl_e,
                        "repertoire_diversity": div,
                        "vr_edges": len(edges),
                        "vr_triangles": len(triangles),
                    }
                except Exception:
                    pass

            # Exact fallback boundary rank computation: beta_0 = V - rank(B1), beta_1 = E - rank(B1) - rank(B2)
            ne = len(edges)
            nt = len(triangles)
            if ne == 0:
                b0 = m
                b1 = 0
                curl_e = 0.0
            else:
                b1_mat = np.zeros((m, ne), dtype=np.float64)
                edge_idx = {}
                for idx, (u, v) in enumerate(edges):
                    b1_mat[u, idx] = -1.0
                    b1_mat[v, idx] = 1.0
                    edge_idx[(u, v)] = idx
                r1 = int(np.linalg.matrix_rank(b1_mat))
                b0 = max(1, m - r1)
                if nt > 0:
                    b2_mat = np.zeros((ne, nt), dtype=np.float64)
                    for t_idx, (u, v, w) in enumerate(triangles):
                        b2_mat[edge_idx[(u, v)], t_idx] = 1.0
                        b2_mat[edge_idx[(v, w)], t_idx] = 1.0
                        b2_mat[edge_idx[(u, w)], t_idx] = -1.0
                    r2 = int(np.linalg.matrix_rank(b2_mat))
                    # Curl component norm via projection onto col(B2)
                    flow_v = np.asarray(edge_flows, dtype=np.float64)
                    q_b2, _ = np.linalg.qr(b2_mat)
                    curl_v = q_b2 @ (q_b2.T @ flow_v)
                    curl_e = round(float(np.dot(curl_v, curl_v)), 4)
                else:
                    r2 = 0
                    curl_e = 0.0
                b1 = max(0, ne - r1 - r2)
            div = round((b0 + b1) / max(1.0, float(m)), 4)
            return {
                "antibody_count": n,
                "beta_0": b0,
                "beta_1": b1,
                "hodge_curl_energy": curl_e,
                "repertoire_diversity": div,
                "vr_edges": ne,
                "vr_triangles": nt,
            }

    def kinetic_proofread_self_design(
        self,
        prose: str,
        *,
        executed_organs: list[str] | set[str] | None = None,
    ) -> dict[str, Any]:
        """
        Layer 5: Self-Design Kinetic Proofreading Gate (Hopfield-Ninio post-check).
        Catches concrete self-architecture & biological-sequence slips before sealing:
          1. Misstated Z13 substrate embedding dims (real: Qwen4=2048, Mamba-370M=1024, NPU=384).
          2. Printed RNA/DNA sequence length contradictions (e.g., claiming '180nt' for a 327nt block).
          3. Claiming ViennaRNA or Organ 106 thermodynamic MFE output when Organ106_GenomicsRNALab did not run.
        """
        txt = str(prose or "")
        exec_set = {str(o).strip().lower() for o in (executed_organs or [])}
        findings: list[dict[str, str]] = []

        # Check 1: Substrate dimension drift
        if re.search(r"\bd_G\s*=\s*8192\b|qwen4[^.\n]{0,35}8192\s*-?d", txt, re.I):
            findings.append({
                "kind": "SUBSTRATE_DIM_DRIFT",
                "detail": "Claimed Qwen4 Slot-1 dim = 8192; verified bare-metal Slot-1 hidden dim is 2048-d.",
            })
        if re.search(r"\bd_C\s*=\s*768\b|mamba-?370m[^.\n]{0,35}768\s*-?d", txt, re.I):
            findings.append({
                "kind": "SUBSTRATE_DIM_DRIFT",
                "detail": "Claimed Mamba-370M dim = 768; verified bare-metal Mamba-370M L46 hidden dim is 1024-d.",
            })
        if re.search(r"\bd_N\s*=\s*2048\b|npu[^.\n]{0,35}2048\s*-?d\s+embedding", txt, re.I):
            findings.append({
                "kind": "SUBSTRATE_DIM_DRIFT",
                "detail": "Claimed XDNA 2 NPU embedding dim = 2048; verified BGE-Small-INT8 NPU dim is 384-d (Qwen4 Slot-1 is 2048-d).",
            })

        # Check 2: Claimed vs. actual nucleotide sequence length in codon blocks
        claimed_m = re.search(r"\b(?:full\s+genomic\s+sequence|sequence)\s*\(\s*(\d{2,4})\s*nt\s*\)", txt, re.I)
        if claimed_m:
            claimed_nt = int(claimed_m.group(1))
            codon_lines = re.findall(r"(?:^|\n)\s*((?:[ACGTU]{3}(?:\s+[ACGTU]{3}){5,}))", txt)
            if codon_lines:
                actual_nt = sum(len(re.sub(r"\s+", "", blk)) for blk in codon_lines)
                if actual_nt >= 30 and abs(actual_nt - claimed_nt) > max(6, int(0.10 * claimed_nt)):
                    findings.append({
                        "kind": "SEQUENCE_LENGTH_MISMATCH",
                        "detail": f"Claimed {claimed_nt} nt sequence, but printed nucleotide blocks total {actual_nt} nt.",
                    })

        # Check 3: Unexecuted RNA folding engine claim
        if re.search(r"organ\s*106[^.\n]{0,40}viennarna", txt, re.I):
            findings.append({
                "kind": "ENGINE_MISATTRIBUTION",
                "detail": "Organ 106 runs SymbioteOS's pure-CPU Zuker-Turner + Pseudoknot DP engine (not external ViennaRNA).",
            })
        o106_ran = any("organ106" in o or "genomics" in o for o in exec_set)
        if (not o106_ran) and re.search(r"verified\s+by\s+organ\s*106|organ\s*106\s+returned\s+mfe", txt, re.I):
            findings.append({
                "kind": "UNEXECUTED_BIO_FOLD",
                "detail": "Referenced verified Organ 106 MFE fold output without executing Organ106_GenomicsRNALab in this turn.",
            })

        footnote = ""
        if findings:
            with self._lock:
                self.kinetic_catches_total += len(findings)
            lines = [f"- [{f['kind']}] {f['detail']}" for f in findings]
            footnote = "\n\n[Kinetic Proofreading Audit] Exact CPU check caught " + str(len(findings)) + " self-design discrepancy(s):\n" + "\n".join(lines)

        res = {
            "ok": len(findings) == 0,
            "findings_count": len(findings),
            "findings": findings,
            "footnote": footnote,
            "gpu_vram_mb": 0.0,
        }
        with self._lock:
            self.last_proofread = res
        return res

    def encode_lattice_repertoire(self, *, preset: str = "vq4d_256") -> dict[str, Any]:
        """Compress stored 64D antibody centroids onto a carrier-removed spherical lattice (0.0 MB VRAM)."""
        from symbioteos.core.phase_lattice_codec import PhaseLatticeIndex, encode_vector_b64

        with self._lock:
            vecs = [
                np.asarray(a.get("phi_64d") or a.get("centroid_64d") or ([0.0] * 64), dtype=np.float32).reshape(-1)[:64]
                for a in self.antibodies
                if (a.get("phi_64d") or a.get("centroid_64d"))
            ]
        idx = PhaseLatticeIndex(dim=64, preset=preset, remove_carrier=True)
        if vecs:
            mat = np.stack([v if v.size == 64 else np.pad(v, (0, 64 - v.size)) for v in vecs], axis=0)
            idx.fit(mat)
            compact_b64 = [encode_vector_b64(row, preset=preset) for row in mat[-16:]]
        else:
            compact_b64 = []
        return {
            "ok": True,
            "stats": idx.stats(),
            "recent_plv1_b64": compact_b64,
        }

    def snapshot(self) -> dict[str, Any]:
        lat_rep = self.encode_lattice_repertoire(preset="vq4d_256")
        with self._lock:
            recent = [
                {
                    "sha16": a.get("sha16", ""),
                    "domain": a.get("domain", "GENERAL"),
                    "fired_edges": a.get("fired_edges", []),
                    "sheaf_energy": a.get("sheaf_energy", 0.0),
                    "resolved_weights": a.get("resolved_weights", [0.34, 0.33, 0.33]),
                    "rescuing_organs": a.get("rescuing_organs", []),
                    "outcome_verified": bool(a.get("outcome_verified", True)),
                    "prompt_preview": a.get("prompt_preview", ""),
                    "ts": a.get("ts", 0.0),
                }
                for a in self.antibodies[-24:][::-1]
            ]
            return {
                "ok": True,
                "schema": "symbioteos.topological_immune_memory.v1",
                "substrate_dims": dict(REAL_SUBSTRATE_DIMS),
                "antibody_count": len(self.antibodies),
                "antigens_fired_total": self.antigens_fired_total,
                "precompensations_total": self.precompensations_total,
                "kinetic_catches_total": self.kinetic_catches_total,
                "thresholds": dict(self.thresholds),
                "last_antigen_event": dict(self.last_antigen_event),
                "last_precomp": dict(self.last_precomp),
                "repertoire": dict(self.last_diversity),
                "last_proofread": dict(self.last_proofread),
                "lattice_repertoire": lat_rep["stats"],
                "recent_antibodies": recent,
                "gpu_vram_mb": 0.0,
            }
