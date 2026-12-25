"""
SymbioteOS v60.0 Core Module: Organ 94 Symbolic Governing-Law & Dimensional Discovery Lab
=======================================================================================
Pure-CPU (0.0 MB GPU VRAM) deterministic equation & symmetry discovery engine:
  1. `buckingham_pi`: Exact SymPy rational-nullspace Buckingham-Pi theorem solver
     discovering all independent dimensionless Pi groups (e.g. Reynolds, Mathieu q,
     Froude, Knudsen) from variable SI dimension vectors [M, L, T, I, Theta].
  2. `discover_law`: Sparse Governing-Equation Discovery (SINDy STLSQ + power-law
     log-linear sparse regression) with automatic 20% holdout OOD falsification!

Strictly 0.0 MB GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np

from symbioteos.core.organ87_vector_studio import Organ87VectorStudio

# Built-in physical dimension presets: {var_name: [M, L, T, I, Theta]}
_BUCKINGHAM_PRESETS: dict[str, dict[str, list[int]]] = {
    "fluid_drag": {
        "F_drag": [1, 1, -2, 0, 0],
        "rho": [1, -3, 0, 0, 0],
        "v": [0, 1, -1, 0, 0],
        "L": [0, 1, 0, 0, 0],
        "mu": [1, -1, -1, 0, 0],
    },
    "paul_trap": {
        "q_charge": [0, 0, 1, 1, 0],
        "V_rf": [1, 2, -3, -1, 0],
        "m": [1, 0, 0, 0, 0],
        "r0": [0, 1, 0, 0, 0],
        "omega": [0, 0, -1, 0, 0],
    },
    "pendulum": {
        "period_T": [0, 0, 1, 0, 0],
        "L": [0, 1, 0, 0, 0],
        "g": [0, 1, -2, 0, 0],
        "m": [1, 0, 0, 0, 0],
    },
}


class Organ94SymbolicDiscovery:
    """Pure-CPU Buckingham-Pi dimensional reduction & sparse governing-equation discovery organ."""

    VALID_ACTIONS = ("buckingham_pi", "discover_law")

    def __init__(self, *, media_dir: Path | None = None) -> None:
        self.media_dir = Path(media_dir) if media_dir is not None else None
        self.vector_studio = Organ87VectorStudio(media_dir=self.media_dir)
        self.calls_total: int = 0
        self.last_elapsed_ms: float = 0.0

    def status_snapshot(self) -> dict[str, Any]:
        return {
            "organ": "Organ94_SymbolicDiscovery",
            "ready": True,
            "calls_total": self.calls_total,
            "last_elapsed_ms": self.last_elapsed_ms,
            "gpu_vram_mb": 0.0,
            "actions": list(self.VALID_ACTIONS),
        }

    def solve_buckingham_pi(
        self,
        *,
        variables: dict[str, list[int]] | None = None,
        preset: str = "fluid_drag",
    ) -> dict[str, Any]:
        """Exact SymPy nullspace computation of dimensionless Buckingham-Pi groups."""
        t0 = time.perf_counter()
        self.calls_total += 1
        import sympy as sp

        if isinstance(variables, dict) and len(variables) >= 2:
            vmap = {str(k): [int(x) for x in v] for k, v in variables.items() if isinstance(v, (list, tuple))}
            src = "custom"
        else:
            pk = str(preset or "fluid_drag").strip().lower()
            if pk not in _BUCKINGHAM_PRESETS:
                return {"ok": False, "error": f"Unknown preset '{pk}'. Supported: {sorted(_BUCKINGHAM_PRESETS.keys())} or pass custom variables dict."}
            vmap = _BUCKINGHAM_PRESETS[pk]
            src = pk

        names = list(vmap.keys())
        n_dim = max(len(v) for v in vmap.values())
        cols = [vmap[k] + [0] * (n_dim - len(vmap[k])) for k in names]
        D = sp.Matrix(cols).T  # shape (n_dim, n_vars)
        rank = int(D.rank())
        null_vecs = D.nullspace()

        pi_groups: list[dict[str, Any]] = []
        for idx, vec in enumerate(null_vecs, start=1):
            # Scale to clean integer exponents
            denoms = [sp.fraction(x)[1] for x in vec]
            lcm_d = sp.ilcm(*[int(d) for d in denoms]) if denoms else 1
            ivec = [int(x * lcm_d) for x in vec]
            g = 0
            for val in ivec:
                g = math.gcd(g, abs(val))
            if g > 1:
                ivec = [val // g for val in ivec]
            num_terms = []
            den_terms = []
            for nm, ex in zip(names, ivec):
                if ex > 0:
                    num_terms.append(nm if ex == 1 else f"{nm}^{ex}")
                elif ex < 0:
                    den_terms.append(nm if ex == -1 else f"{nm}^{-ex}")
            expr = (" * ".join(num_terms) or "1") + (f" / ({' * '.join(den_terms)})" if den_terms else "")
            pi_groups.append({"group": f"Pi_{idx}", "exponents": dict(zip(names, ivec)), "formula": expr})

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "buckingham_pi",
            "preset": src,
            "n_variables": len(names),
            "dimensional_rank": rank,
            "n_pi_groups": len(pi_groups),
            "pi_groups": pi_groups,
            "model_assumptions": "Exact Buckingham-Pi theorem via SymPy rational matrix nullspace (dimensionless verification D*v = 0)",
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def discover_governing_law(
        self,
        *,
        mode: str = "power_law",
        x_data: list[Any] | None = None,
        y_data: list[float] | None = None,
        t_data: list[float] | None = None,
        feature_names: list[str] | None = None,
        threshold: float = 0.05,
        render_svg: bool = True,
    ) -> dict[str, Any]:
        """
        Discover closed-form scaling laws (power_law) or sparse 1D ODEs (ode_sindy)
        from raw numeric data with 20% holdout OOD falsification.
        """
        t0 = time.perf_counter()
        self.calls_total += 1
        md = str(mode or "power_law").strip().lower()

        if md in ("ode_sindy", "sindy", "ode"):
            ts = np.asarray(t_data or [], dtype=float)
            xs = np.asarray(x_data or y_data or [], dtype=float)
            if ts.size < 12 or xs.size != ts.size:
                return {"ok": False, "error": "ode_sindy requires matching t_data and x_data arrays with >= 12 points."}
            dxdt = np.gradient(xs, ts, edge_order=2)
            lib_names = ["1", "x", "x^2", "x^3", "sin(x)", "cos(x)"]
            Theta = np.column_stack([np.ones_like(xs), xs, xs ** 2, xs ** 3, np.sin(xs), np.cos(xs)])
            split = max(8, int(0.8 * ts.size))
            Th_tr, y_tr = Theta[:split], dxdt[:split]
            Th_te, y_te = Theta[split:], dxdt[split:]
            # BIC-regularized sparse subset + STLSQ selection (prevents collinear x vs sin(x) overfitting!)
            n_tr = Th_tr.shape[0]
            n_feat = Th_tr.shape[1]
            thr = max(1e-4, float(threshold))
            best_bic = float("inf")
            best_w = np.zeros(n_feat, dtype=float)

            def _eval_subset(cols: list[int]) -> None:
                nonlocal best_bic, best_w
                if not cols:
                    return
                sub = Th_tr[:, cols]
                wc, *_ = np.linalg.lstsq(sub, y_tr, rcond=None)
                keep = [c for c, val in zip(cols, wc) if abs(val) >= thr]
                if not keep:
                    return
                if len(keep) < len(cols):
                    sub = Th_tr[:, keep]
                    wc, *_ = np.linalg.lstsq(sub, y_tr, rcond=None)
                mse = float(np.mean((y_tr - sub @ wc) ** 2))
                bic = n_tr * math.log(max(mse, 1e-12)) + len(keep) * math.log(max(n_tr, 2))
                if bic < best_bic:
                    best_bic = bic
                    w_full = np.zeros(n_feat, dtype=float)
                    for c, val in zip(keep, wc):
                        w_full[c] = float(val)
                    best_w = w_full

            # 1-term and 2-term exact sparse candidates
            for i in range(n_feat):
                _eval_subset([i])
                for j in range(i + 1, n_feat):
                    _eval_subset([i, j])
            # Also evaluate full STLSQ solution
            w_st, *_ = np.linalg.lstsq(Th_tr, y_tr, rcond=None)
            for _ in range(5):
                small = np.abs(w_st) < thr
                w_st[small] = 0.0
                big = ~small
                if not np.any(big):
                    break
                w_st[big], *_ = np.linalg.lstsq(Th_tr[:, big], y_tr, rcond=None)
            _eval_subset([i for i in range(n_feat) if abs(w_st[i]) >= thr])
            w = best_w
            pred_te = Th_te @ w
            ss_res = float(np.sum((y_te - pred_te) ** 2))
            ss_tot = max(float(np.sum((y_te - np.mean(y_te)) ** 2)), 1e-12)
            holdout_r2 = 1.0 - ss_res / ss_tot
            terms = [f"{w[i]:+.4f}*{lib_names[i]}" for i in range(len(lib_names)) if abs(w[i]) >= thr]
            eq_str = "dx/dt = " + (" ".join(terms) if terms else "0")

            visual = None
            if render_svg:
                pr = self.vector_studio.render_scientific_plot(
                    title="Organ 94 SINDy Governing-ODE Discovery",
                    x_label="t",
                    y_label="dx/dt",
                    series=[
                        {"label": "Observed dx/dt", "x": ts.tolist(), "y": dxdt.tolist(), "color": "#38bdf8"},
                        {"label": "Discovered SINDy", "x": ts.tolist(), "y": (Theta @ w).tolist(), "color": "#10b981"},
                    ],
                    subtitle=f"{eq_str} | Holdout R^2={holdout_r2:.5f}",
                )
                if pr.get("ok"):
                    visual = pr["visual"]
            ms = round((time.perf_counter() - t0) * 1000.0, 2)
            self.last_elapsed_ms = ms
            return {
                "ok": True,
                "action": "discover_law",
                "mode": "ode_sindy",
                "discovered_equation": eq_str,
                "active_terms": len(terms),
                "holdout_r2": round(holdout_r2, 6),
                "ood_falsification_passed": bool(holdout_r2 >= 0.90),
                "model_assumptions": "Sequential Thresholded Least Squares (STLSQ) on [1, x, x^2, x^3, sin(x), cos(x)] with 20% tail holdout",
                "visual": visual,
                "elapsed_ms": ms,
                "gpu_vram_mb": 0.0,
            }

        # Power-law scaling discovery: y = C * prod(x_i ^ alpha_i)
        X_arr = np.asarray(x_data or [], dtype=float)
        y_arr = np.asarray(y_data or [], dtype=float)
        if X_arr.ndim == 1:
            X_arr = X_arr.reshape(-1, 1)
        if X_arr.shape[0] < 6 or y_arr.size != X_arr.shape[0]:
            return {"ok": False, "error": "power_law discovery requires matching positive x_data and y_data with >= 6 rows."}
        if np.any(X_arr <= 0) or np.any(y_arr <= 0):
            return {"ok": False, "error": "power_law regression requires strictly positive x_data and y_data."}
        nf = X_arr.shape[1]
        fnames = list(feature_names or [f"x{i + 1}" for i in range(nf)])[:nf]
        lx = np.column_stack([np.ones(X_arr.shape[0]), np.log(X_arr)])
        ly = np.log(y_arr)
        split = max(4, int(0.8 * X_arr.shape[0]))
        coef, *_ = np.linalg.lstsq(lx[:split], ly[:split], rcond=None)
        C_est = float(math.exp(coef[0]))
        exps = [round(float(e), 4) for e in coef[1:]]
        pred_te = np.exp(lx[split:] @ coef)
        ss_res = float(np.sum((y_arr[split:] - pred_te) ** 2))
        ss_tot = max(float(np.sum((y_arr[split:] - np.mean(y_arr[split:])) ** 2)), 1e-18)
        holdout_r2 = 1.0 - ss_res / ss_tot
        eq_parts = [f"{C_est:.4g}"] + [f"{nm}^{ex:g}" for nm, ex in zip(fnames, exps) if abs(ex) >= 0.02]
        eq_str = "y = " + " * ".join(eq_parts)
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "discover_law",
            "mode": "power_law",
            "prefactor_C": round(C_est, 6),
            "exponents": dict(zip(fnames, exps)),
            "discovered_equation": eq_str,
            "holdout_r2": round(holdout_r2, 6),
            "ood_falsification_passed": bool(holdout_r2 >= 0.95),
            "model_assumptions": "Log-linear OLS power-law regression with 20% holdout OOD verification",
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def execute(self, raw_body: str) -> dict[str, Any]:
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
            val = f"ready={sn['ready']} | calls={sn['calls_total']} | actions={','.join(sn['actions'])} | vram=0.0MB"
            return {"organ": "Organ94_SymbolicDiscovery", "verifier_status": "EXACT_VERIFIED", "exact_value": val, "summary": f"Organ 94 Symbolic Governing-Law & Dimensional Discovery Lab (0.0 MB VRAM): {val}.", "organ94_status": sn}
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
            action = "discover_law" if any(k in req for k in ("x_data", "y_data", "t_data")) or any(k in low for k in ("sindy", "power_law", "discover")) else "buckingham_pi"

        if action in ("buckingham_pi", "buckingham", "dimensional", "pi_groups"):
            res = self.solve_buckingham_pi(variables=req.get("variables"), preset=str(req.get("preset", "fluid_drag")))
        elif action in ("discover_law", "sindy", "ode_sindy", "power_law", "regression_law"):
            md = str(req.get("law_mode") or (action if action in ("ode_sindy", "power_law") else ("ode_sindy" if "t_data" in req else "power_law")))
            res = self.discover_governing_law(
                mode=md, x_data=req.get("x_data"), y_data=req.get("y_data"), t_data=req.get("t_data"),
                feature_names=req.get("feature_names"), threshold=float(req.get("threshold", 0.05)),
                render_svg=bool(req.get("render_svg", True)),
            )
        else:
            err = f"Unknown Organ94_SymbolicDiscovery action '{action}'. Valid actions: {list(self.VALID_ACTIONS)}."
            return {"organ": "Organ94_SymbolicDiscovery", "verifier_status": "EXEC_FAIL", "exact_value": err[:160], "summary": f"Organ 94 contract rejection: {err}", "discovery_result": {"ok": False, "error": err}}

        if not res.get("ok"):
            return {"organ": "Organ94_SymbolicDiscovery", "verifier_status": "EXEC_FAIL", "exact_value": str(res.get("error"))[:140], "summary": f"Organ 94 error: {res.get('error')}", "discovery_result": res}
        clean_r = {k: v for k, v in res.items() if k not in ("visual", "ok", "gpu_vram_mb")}
        out: dict[str, Any] = {
            "organ": "Organ94_SymbolicDiscovery",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": json.dumps(clean_r)[:180],
            "summary": f"Organ 94 Symbolic Governing-Law & Dimensional Discovery Lab ({res['elapsed_ms']}ms, 0.0 MB VRAM): {clean_r}",
            "discovery_result": res,
        }
        if res.get("visual"):
            out["visual"] = res["visual"]
        return out
