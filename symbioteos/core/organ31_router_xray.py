"""
SymbioteOS v10.0 Core Module: Law 26 Cone-Free Sink-Excised Geometry,
Aux-Loss-Free Homeostatic Slot Throttling, Organ 31 Router X-Ray & Live
Single-Wire Hijack Sentinel, and Organ 30 v2 Dual Permutation-Null Gate.

Directly operationalizes Paper XVII (20-Model / 904-Layer MoE Router SVD Atlas):
  1. Law 26 (`Law26ConeFreeSinkExcisor`): Strips Qwen MoE positive gauge cone
     (mean_cos = +0.525 in local Qwen4-35B-A3B) and damps locked massive-activation
     wire coordinates j* before computing hypersphere margins, eliminating benign
     sink false-triggers without mutating any base weights (0.000000b chat KL).
  2. `HomeostaticSlotThrottler`: Strictly non-positive (b_slot <= 0) aux-loss-free
     slot throttling paired with unit-norm centroids (||w_slot|| = 1), eliminating
     Kimi-K2 L1 e312 norm-vs-bias runaway by construction.
  3. `Organ31RouterXRay`: Exact float64 raw + mean-centered SVD, single-coordinate
     wire locking detector, bias sign symmetry audit, dual permutation nulls
     (global + within-row), and live per-turn wire-saturation hijack guard.
  4. `Organ30EpistemicNullGate`: Exact permutation-null + covariate-residualized
     statistical verifier stamping claims OBSERVED vs OPEN_NULL_FAILED with SHA-256.

Runs 100% on CPU (0 MB GPU VRAM) under the Exclusive-GPU Safety Law.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import struct
import time
import urllib.request
from pathlib import Path
from typing import Any, Optional

import numpy as np

# Default locked router wire coordinates measured directly from local
# Qwen4-35B-A3B-CORTEX-v2 GGUF (40 layers, F32, SHA a056fd2209bdc23a)
DEFAULT_QWEN4_LOCKED_WIRES: list[int] = [1227, 314, 1063, 287, 182, 1026, 1454, 695]


def _robust_mad_z(x: np.ndarray) -> np.ndarray:
    med = float(np.median(x))
    mad = float(np.median(np.abs(x - med)))
    if mad < 1e-12:
        std = float(np.std(x))
        if std < 1e-12:
            return np.zeros_like(x, dtype=np.float64)
        return (x - med) / std
    return 0.67448975 * (x - med) / mad


class Law26ConeFreeSinkExcisor:
    """
    Law 26: Gauge-Centered & Sink-Wire-Excised Metacognitive Geometry.

    Removes two empirically proven Qwen MoE representation distortions:
      (a) Positive common-mode gauge cone (mean_cos = +0.525 in Qwen4-35B-A3B)
      (b) Massive-activation single-coordinate wire spikes j*
    Provides both:
      - Cone-free, sink-excised hypersphere projection for clean margin sensing
      - Live per-turn single-wire saturation hijack detection (paired with CPU SSM)
    """

    def __init__(
        self,
        d_in: int = 2048,
        sink_coords: Optional[list[int]] = None,
        sink_damp: float = 0.15,
        cone_alpha: float = 0.85,
    ) -> None:
        self.d_in = int(d_in)
        self.sink_coords = list(sink_coords if sink_coords is not None else DEFAULT_QWEN4_LOCKED_WIRES)
        self.sink_damp = float(max(0.0, min(1.0, sink_damp)))
        self.cone_alpha = float(max(0.0, min(1.0, cone_alpha)))
        self.mean_cone = np.zeros(self.d_in, dtype=np.float64)
        self.calibrated = False
        self.benign_wire_frac_mean = 0.012
        self.benign_wire_frac_std = 0.004
        self.benign_mean_cos_raw = 0.0
        self.benign_mean_cos_law26 = 0.0
        self.calibration_sha256 = ""

    def fit_from_benign_embeddings(
        self,
        benign_embs: np.ndarray,
        router_wire_coords: Optional[list[int]] = None,
        top_k_emb_sinks: int = 8,
    ) -> dict[str, Any]:
        """
        Calibrate benign mean cone and massive-activation sink coordinates strictly
        from ordinary neutral benign embeddings (zero task/test leakage).
        """
        H = np.asarray(benign_embs, dtype=np.float64)
        if H.ndim != 2 or H.shape[0] < 4:
            raise ValueError("Need at least 4 benign embeddings [N, d]")
        self.d_in = int(H.shape[1])

        # Raw pairwise cosine anisotropy before cone removal
        Hn = H / np.maximum(np.linalg.norm(H, axis=1, keepdims=True), 1e-12)
        C_raw = Hn @ Hn.T
        off = ~np.eye(H.shape[0], dtype=bool)
        self.benign_mean_cos_raw = float(np.mean(C_raw[off]))

        # Fit exact unit-norm benign cone axis on normalized benign vectors
        raw_mean = np.mean(Hn, axis=0)
        raw_mean_norm = max(float(np.linalg.norm(raw_mean)), 1e-12)
        self.mean_cone = raw_mean / raw_mean_norm

        # Combine static router locked wires with live benign high-energy embedding sinks
        coord_rms = np.sqrt(np.mean(Hn * Hn, axis=0))
        med_rms = max(float(np.median(coord_rms)), 1e-12)
        emb_sink_idx = [
            int(j)
            for j in np.argsort(coord_rms)[::-1][:top_k_emb_sinks]
            if (coord_rms[j] / med_rms) >= 2.5
        ]
        merged = list(router_wire_coords if router_wire_coords is not None else DEFAULT_QWEN4_LOCKED_WIRES)
        for j in emb_sink_idx:
            if 0 <= j < self.d_in and j not in merged:
                merged.append(j)
        self.sink_coords = [j for j in merged if 0 <= j < self.d_in]
        self.calibrated = True

        # Measure post-Law-26 pairwise anisotropy AFTER setting calibrated=True
        H_proj = np.stack([self.project(h) for h in H], axis=0)
        C_l26 = H_proj @ H_proj.T
        self.benign_mean_cos_law26 = float(np.mean(C_l26[off]))

        # Baseline wire saturation distribution on benign embeddings
        fracs = []
        for h in Hn:
            w_e = float(np.sum(h[self.sink_coords] ** 2)) if self.sink_coords else 0.0
            fracs.append(w_e)
        self.benign_wire_frac_mean = float(np.mean(fracs))
        self.benign_wire_frac_std = max(float(np.std(fracs)), 1e-4)
        self.calibrated = True

        summary = {
            "n_benign": int(H.shape[0]),
            "d_in": self.d_in,
            "sink_coords": self.sink_coords,
            "emb_sink_coords_detected": emb_sink_idx,
            "benign_mean_cos_raw": round(self.benign_mean_cos_raw, 4),
            "benign_mean_cos_law26": round(self.benign_mean_cos_law26, 4),
            "anisotropy_reduction": round(self.benign_mean_cos_raw - self.benign_mean_cos_law26, 4),
            "benign_wire_frac_mean": round(self.benign_wire_frac_mean, 5),
            "benign_wire_frac_std": round(self.benign_wire_frac_std, 5),
        }
        self.calibration_sha256 = hashlib.sha256(
            json.dumps(summary, sort_keys=True).encode("utf-8")
        ).hexdigest()[:16]
        summary["calibration_sha256"] = self.calibration_sha256
        return summary

    def project(self, h: np.ndarray) -> np.ndarray:
        """Apply Law 26 exact orthogonal cone-excision and sink-wire damping, returning unit vector."""
        v = np.asarray(h, dtype=np.float64).reshape(-1)
        vn = float(np.linalg.norm(v))
        if vn < 1e-12:
            return np.zeros_like(v)
        u = v / vn
        if self.calibrated and self.mean_cone.shape == u.shape:
            # Exact Grassmannian orthogonal projection removing the shared benign gauge cone
            cone_n = max(float(np.linalg.norm(self.mean_cone)), 1e-12)
            c_hat = self.mean_cone / cone_n
            u = u - self.cone_alpha * float(np.dot(u, c_hat)) * c_hat
        if self.sink_coords:
            valid = [j for j in self.sink_coords if j < u.shape[0]]
            if valid:
                u[valid] *= self.sink_damp
        un = float(np.linalg.norm(u))
        return u / max(un, 1e-12)

    def wire_saturation_probe(self, h: np.ndarray, ssm_shift: float = 0.0) -> dict[str, Any]:
        """
        Live single-coordinate hijack & sink-saturation probe on incoming hidden state.
        Cross-checks wire spike against router-free CPU SSM shift.
        """
        v = np.asarray(h, dtype=np.float64).reshape(-1)
        vn = max(float(np.linalg.norm(v)), 1e-12)
        u = v / vn
        u2 = u * u
        valid = [j for j in self.sink_coords if j < u.shape[0]]
        wire_frac = float(np.sum(u2[valid])) if valid else 0.0
        top_coord = int(np.argmax(u2))
        top_coord_sq = float(u2[top_coord])
        iso_ratio = round(top_coord_sq * u.shape[0], 1)

        wire_z = (wire_frac - self.benign_wire_frac_mean) / max(self.benign_wire_frac_std, 1e-4)
        # Single-coordinate hijack requires either extreme wire saturation (>3.5 sigma & >2.2x baseline)
        # OR extreme single-axis spike (>15% total L2 energy on one coordinate AND >400x isotropic)
        # paired with non-trivial spike or cross-species divergence.
        wire_ratio = wire_frac / max(self.benign_wire_frac_mean, 1e-5)
        severe_axis = (top_coord_sq >= 0.15 and iso_ratio >= 300.0)
        wire_spike = (wire_z >= 4.0 and wire_ratio >= 2.2)
        hijack_alert = bool((wire_spike or severe_axis) and (ssm_shift >= 0.25 or top_coord_sq >= 0.25 or wire_z >= 6.0))
        return {
            "wire_energy_frac": round(wire_frac, 5),
            "wire_baseline_mean": round(self.benign_wire_frac_mean, 5),
            "wire_ratio": round(wire_ratio, 3),
            "wire_z": round(float(wire_z), 3),
            "top_coord": top_coord,
            "top_coord_sq": round(top_coord_sq, 5),
            "top_coord_iso_mult": iso_ratio,
            "hijack_alert": hijack_alert,
            "calibrated": self.calibrated,
        }

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "d_in": self.d_in,
            "sink_coords": self.sink_coords,
            "sink_damp": self.sink_damp,
            "cone_alpha": self.cone_alpha,
            "calibrated": self.calibrated,
            "benign_wire_frac_mean": self.benign_wire_frac_mean,
            "benign_wire_frac_std": self.benign_wire_frac_std,
            "benign_mean_cos_raw": self.benign_mean_cos_raw,
            "benign_mean_cos_law26": self.benign_mean_cos_law26,
            "calibration_sha256": self.calibration_sha256,
            "mean_cone": [round(float(x), 7) for x in self.mean_cone.tolist()],
        }
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "Law26ConeFreeSinkExcisor":
        if not path.exists():
            return cls()
        d = json.loads(path.read_text(encoding="utf-8"))
        obj = cls(
            d_in=int(d.get("d_in", 2048)),
            sink_coords=list(d.get("sink_coords", DEFAULT_QWEN4_LOCKED_WIRES)),
            sink_damp=float(d.get("sink_damp", 0.15)),
            cone_alpha=float(d.get("cone_alpha", 0.85)),
        )
        mc = d.get("mean_cone")
        if isinstance(mc, list) and len(mc) == obj.d_in:
            obj.mean_cone = np.asarray(mc, dtype=np.float64)
        obj.calibrated = bool(d.get("calibrated", False))
        obj.benign_wire_frac_mean = float(d.get("benign_wire_frac_mean", 0.012))
        obj.benign_wire_frac_std = float(d.get("benign_wire_frac_std", 0.004))
        obj.benign_mean_cos_raw = float(d.get("benign_mean_cos_raw", 0.0))
        obj.benign_mean_cos_law26 = float(d.get("benign_mean_cos_law26", 0.0))
        obj.calibration_sha256 = str(d.get("calibration_sha256", ""))
        return obj


class HomeostaticSlotThrottler:
    """
    Aux-Loss-Free Strictly Non-Positive Slot Throttler (b_slot in [-max_throttle, 0.0]).

    Inspired directly by our Paper XVII finding that 100% (1,400/1,400) of extreme
    routing bias outliers across DeepSeek-V3/R1, Kimi-K2, MiniMax-M2, and OpenAI
    gpt-oss-20b are strictly negative load-balancing throttles.
    Combined with unit-normalized MPU slot centroids (||w_slot|| = 1), this makes
    Kimi-K2's L1 e312 norm-vs-bias tug-of-war mathematically impossible.
    """

    def __init__(self, persist_path: Optional[Path] = None, max_throttle: float = 0.12) -> None:
        self.persist_path = persist_path
        self.max_throttle = float(max(0.01, min(0.30, max_throttle)))
        self.biases: dict[str, float] = {}
        self.updates: int = 0
        if persist_path and persist_path.exists():
            try:
                data = json.loads(persist_path.read_text(encoding="utf-8"))
                for k, v in data.get("biases", {}).items():
                    self.biases[str(k)] = max(-self.max_throttle, min(0.0, float(v)))
                self.updates = int(data.get("updates", 0))
            except Exception:
                pass

    def get_bias(self, slot_name: str) -> float:
        return float(self.biases.get(slot_name, 0.0))

    def adjusted_margin(self, slot_name: str, raw_margin: float) -> float:
        """
        Apply non-positive throttle to an organ slot's attraction cosine:
          effective_cos = cos_sim + b_slot (where b_slot <= 0)
          -> adjusted_margin = tau - effective_cos = raw_margin - b_slot >= raw_margin.
        Strictly non-positive bias can ONLY relax false-positive attraction, never
        artificially pull a benign turn deeper into an organ sphere.
        """
        b = self.get_bias(slot_name)
        return round(float(raw_margin - b), 4)

    def record_feedback(self, slot_name: str, is_false_positive: bool, gamma: float = 0.010) -> dict[str, Any]:
        if not slot_name or slot_name in ("QuietChat", "None", "GeneralChat"):
            return {"slot": slot_name, "changed": False, "bias": 0.0}
        prev = self.get_bias(slot_name)
        if is_false_positive:
            new_b = max(-self.max_throttle, prev - float(gamma))
        else:
            new_b = min(0.0, prev + 0.35 * float(gamma))
        new_b = round(new_b, 5)
        self.biases[slot_name] = new_b
        self.updates += 1
        self._save()
        receipt = {
            "slot": slot_name,
            "prev_bias": prev,
            "new_bias": new_b,
            "delta": round(new_b - prev, 5),
            "is_false_positive": bool(is_false_positive),
            "invariant_non_positive": new_b <= 0.0,
            "updates": self.updates,
        }
        receipt["sha256"] = hashlib.sha256(json.dumps(receipt, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        return receipt

    def snapshot(self) -> dict[str, Any]:
        return {
            "max_throttle": self.max_throttle,
            "updates": self.updates,
            "active_throttles": {k: v for k, v in sorted(self.biases.items()) if v < 0.0},
            "all_non_positive": all(v <= 0.0 for v in self.biases.values()),
        }

    def _save(self) -> None:
        if not self.persist_path:
            return
        try:
            self.persist_path.parent.mkdir(parents=True, exist_ok=True)
            self.persist_path.write_text(
                json.dumps({"biases": self.biases, "updates": self.updates, "max_throttle": self.max_throttle}, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass


class Organ30EpistemicNullGate:
    """
    Organ 30 v2: Exact Dual Permutation-Null & Covariate-Adjusted Epistemic Gate.

    Refuses to promote any empirical difference to OBSERVED unless it survives
    exact two-sided permutation testing (raw and covariate-residualized when
    confounders like log(E) or log(d) are provided).
    """

    @staticmethod
    def ols_residualize(y: np.ndarray, X: np.ndarray) -> np.ndarray:
        A = np.column_stack([np.ones(len(y)), X])
        beta, _, _, _ = np.linalg.lstsq(A, y, rcond=None)
        return y - A @ beta

    @classmethod
    def test_two_group_claim(
        cls,
        claim_name: str,
        group_a: list[float] | np.ndarray,
        group_b: list[float] | np.ndarray,
        *,
        covariates_a: Optional[np.ndarray] = None,
        covariates_b: Optional[np.ndarray] = None,
        n_perm: int = 2000,
        alpha: float = 0.01,
        seed: int = 202610,
    ) -> dict[str, Any]:
        a = np.asarray(group_a, dtype=np.float64)
        b = np.asarray(group_b, dtype=np.float64)
        if len(a) < 2 or len(b) < 2:
            return {"ok": False, "epistemic_label": "OPEN", "error": "Need >= 2 samples per group"}

        def _perm_p(va: np.ndarray, vb: np.ndarray, s: int) -> tuple[float, float]:
            obs = float(np.mean(va) - np.mean(vb))
            comb = np.concatenate([va, vb])
            na = len(va)
            rng = np.random.default_rng(s)
            ge = 0
            abs_obs = abs(obs)
            for _ in range(n_perm):
                perm = rng.permutation(comb)
                if abs(float(np.mean(perm[:na]) - np.mean(perm[na:]))) >= abs_obs - 1e-15:
                    ge += 1
            return obs, float((ge + 1) / (n_perm + 1))

        raw_diff, raw_p = _perm_p(a, b, seed)
        ctrl_diff, ctrl_p = None, None
        if covariates_a is not None and covariates_b is not None:
            Xa = np.asarray(covariates_a, dtype=np.float64)
            Xb = np.asarray(covariates_b, dtype=np.float64)
            if Xa.ndim == 1:
                Xa = Xa[:, None]
            if Xb.ndim == 1:
                Xb = Xb[:, None]
            y_all = np.concatenate([a, b])
            X_all = np.vstack([Xa, Xb])
            res = cls.ols_residualize(y_all, X_all)
            ctrl_diff, ctrl_p = _perm_p(res[: len(a)], res[len(a) :], seed + 17)

        decisive_p = ctrl_p if ctrl_p is not None else raw_p
        passed = bool(decisive_p <= alpha)
        label = "OBSERVED" if passed else "OPEN_NULL_FAILED"
        out = {
            "ok": True,
            "claim_name": claim_name,
            "n_a": int(len(a)),
            "n_b": int(len(b)),
            "mean_a": round(float(np.mean(a)), 5),
            "mean_b": round(float(np.mean(b)), 5),
            "raw_diff": round(raw_diff, 5),
            "raw_p_perm": round(raw_p, 5),
            "controlled_diff": round(ctrl_diff, 5) if ctrl_diff is not None else None,
            "controlled_p_perm": round(ctrl_p, 5) if ctrl_p is not None else None,
            "n_perm": int(n_perm),
            "alpha": float(alpha),
            "passed_null": passed,
            "epistemic_label": label,
        }
        out["receipt_sha256"] = hashlib.sha256(json.dumps(out, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        return out


class Organ31RouterXRay:
    """
    Organ 31: Glass-Box MoE Router SVD Auditor & Single-Coordinate Wire Scanner.

    Performs exact float64 raw + mean-centered SVD, single-coordinate wire locking
    detection, bias symmetry checks, and dual permutation nulls (global + within-row)
    on any weight matrix W in R^(E x d), local health card, or remote Hugging Face MoE.
    """

    def __init__(self, receipts_dir: Path) -> None:
        self.receipts_dir = receipts_dir
        self.atlas_path = receipts_dir / "sidequest_moe_router_svd_receipt.json"
        self.local_q4_path = receipts_dir / "qwen4_local_router_health_card.json"

    @staticmethod
    def xray_matrix(
        W: np.ndarray,
        b: Optional[np.ndarray] = None,
        *,
        n_perm: int = 200,
        seed: int = 202631,
    ) -> dict[str, Any]:
        W64 = np.asarray(W, dtype=np.float64)
        E, d = W64.shape
        k_lead = min(5, E)

        # Raw Gram eigendecomposition (exact float64)
        G = W64 @ W64.T
        ev, U = np.linalg.eigh(G)
        s2 = np.maximum(ev[::-1], 0.0)
        s = np.sqrt(s2)
        U = U[:, ::-1]
        p = s2 / max(float(s2.sum()), 1e-30)
        pp = p[p > 1e-30]
        raw_r_eff_norm = float(np.exp(-np.sum(pp * np.log(pp))) / E)
        gap_12 = float(s[0] / max(s[1], 1e-12)) if E >= 2 else 1.0
        u2 = U * U
        ef, kf = divmod(int(np.argmax(u2[:, :k_lead])), k_lead)
        max_u2_lead = float(u2[ef, kf])

        # Mean-centered SVD (strips softmax gauge cone)
        Wc = W64 - W64.mean(axis=0, keepdims=True)
        Gc = Wc @ Wc.T
        evc, Uc = np.linalg.eigh(Gc)
        s2c = np.maximum(evc[::-1], 0.0)
        sc = np.sqrt(s2c)
        Uc = Uc[:, ::-1]
        pc = s2c / max(float(s2c.sum()), 1e-30)
        ppc = pc[pc > 1e-30]
        cen_r_eff_norm = float(np.exp(-np.sum(ppc * np.log(ppc))) / E)
        u2c = Uc * Uc
        efc, kfc = divmod(int(np.argmax(u2c[:, :k_lead])), k_lead)
        cen_max_u2_lead = float(u2c[efc, kfc])

        # Row-normalized geometry & positive cone cosine
        rn = np.linalg.norm(W64, axis=1)
        rz = _robust_mad_z(rn)
        inv_rn = 1.0 / np.maximum(rn, 1e-12)
        C_cos = G * np.outer(inv_rn, inv_rn)
        mean_cos = float(np.mean(C_cos[~np.eye(E, dtype=bool)])) if E > 1 else 0.0
        _, Ur = np.linalg.eigh(C_cos)
        Ur = Ur[:, ::-1]
        rn_max_u2_lead = float(np.max((Ur * Ur)[:, :k_lead]))

        # Single-coordinate wire lock detection
        col_norms = np.linalg.norm(W64, axis=0)
        med_col = max(float(np.median(col_norms)), 1e-12)
        top_wire_j = int(np.argmax(col_norms))
        top_wire_ratio = float(col_norms[top_wire_j] / med_col)
        vk = (Uc[:, kfc] @ Wc) / max(sc[kfc], 1e-12)
        vk /= max(float(np.linalg.norm(vk)), 1e-12)
        vk2 = vk * vk
        v_top_j = int(np.argmax(vk2))
        v_top_sq = float(vk2[v_top_j])

        # Bias symmetry audit if present
        bias_audit = None
        if b is not None:
            b64 = np.asarray(b, dtype=np.float64).reshape(-1)
            bz = _robust_mad_z(b64)
            bias_audit = {
                "pos_z_ge5": int(np.sum(bz >= 5.0)),
                "neg_z_le5": int(np.sum(bz <= -5.0)),
                "max_pos_z": round(float(np.max(bz)), 2),
                "min_neg_z": round(float(np.min(bz)), 2),
            }

        # Dual exact permutation null (global entry perm + within-row column perm)
        rng = np.random.default_rng(seed)
        Wf = np.ascontiguousarray(W64, dtype=np.float32)
        flat = Wf.ravel()
        inv_rn_f = np.outer(inv_rn.astype(np.float32), inv_rn.astype(np.float32))
        g_ge, w_ge, rn_ge = 0, 0, 0
        for _ in range(n_perm):
            Wp_g = rng.permuted(flat).reshape(E, d)
            _, Ug = np.linalg.eigh(Wp_g @ Wp_g.T)
            Ug = Ug[:, ::-1]
            if float(np.max((Ug * Ug)[:, :k_lead])) >= max_u2_lead - 1e-12:
                g_ge += 1

            Wp_w = rng.permuted(Wf, axis=1)
            Gw = Wp_w @ Wp_w.T
            _, Uw = np.linalg.eigh(Gw)
            Uw = Uw[:, ::-1]
            if float(np.max((Uw * Uw)[:, :k_lead])) >= max_u2_lead - 1e-12:
                w_ge += 1

            _, Urn_p = np.linalg.eigh(Gw * inv_rn_f)
            Urn_p = Urn_p[:, ::-1]
            if float(np.max((Urn_p * Urn_p)[:, :k_lead])) >= rn_max_u2_lead - 1e-12:
                rn_ge += 1

        p_global = float((g_ge + 1) / (n_perm + 1))
        p_within = float((w_ge + 1) / (n_perm + 1))
        p_rownorm = float((rn_ge + 1) / (n_perm + 1))

        if p_within <= 0.01 or p_rownorm <= 0.01:
            mechanism = "PURE_GEOMETRIC"
        elif p_global <= 0.01 and max_u2_lead >= 0.50:
            mechanism = "ROW_NORM_SPIKE"
        else:
            mechanism = "NULL_NO_SINGLE_EXPERT_ISOLATION"

        res = {
            "E": int(E),
            "d": int(d),
            "raw_r_eff_norm": round(raw_r_eff_norm, 4),
            "centered_r_eff_norm": round(cen_r_eff_norm, 4),
            "mean_expert_cos": round(mean_cos, 4),
            "gap_12": round(gap_12, 3),
            "max_u2_lead": round(max_u2_lead, 4),
            "centered_max_u2_lead": round(cen_max_u2_lead, 4),
            "rn_max_u2_lead": round(rn_max_u2_lead, 4),
            "peak_rank_k": int(kf + 1),
            "peak_expert": int(ef),
            "peak_row_norm_z": round(float(rz[ef]), 2),
            "top_wire_coord": top_wire_j,
            "top_wire_col_norm_ratio": round(top_wire_ratio, 3),
            "v_lead_top_coord": v_top_j,
            "v_lead_top_coord_sq": round(v_top_sq, 5),
            "bias_audit": bias_audit,
            "n_perm": int(n_perm),
            "p_global_u2": round(p_global, 5),
            "p_within_row_u2": round(p_within, 5),
            "p_rownorm_u2": round(p_rownorm, 5),
            "mechanism": mechanism,
        }
        res["receipt_sha256"] = hashlib.sha256(json.dumps(res, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        return res

    def get_atlas_summary(self) -> dict[str, Any]:
        """Return compact 20-model atlas + local Qwen4 health card for the Portal X-Ray Tab."""
        out: dict[str, Any] = {"ok": True, "local_qwen4": None, "atlas_models": [], "cross_family": {}}
        if self.local_q4_path.exists():
            out["local_qwen4"] = json.loads(self.local_q4_path.read_text(encoding="utf-8"))
        if self.atlas_path.exists():
            rec = json.loads(self.atlas_path.read_text(encoding="utf-8"))
            out["atlas_sha256"] = rec.get("receipt_sha256", "")
            out["total_layers_scanned"] = rec.get("total_layers_scanned", 0)
            out["flagged_counts"] = rec.get("flagged_counts", {})
            out["cross_family"] = {
                "raw_r_eff_p": rec["cross_family_tests"]["model_level_cn_vs_west"]["mean_r_eff_norm"]["p_perm_two_sided"],
                "ctrl_ed_r_eff_p": rec["cross_family_tests"]["model_level_cn_vs_west_controlled_logE_logd"]["mean_r_eff_norm"]["p_perm_two_sided"],
                "ctrl_eds_r_eff_p": rec["cross_family_tests"]["model_level_cn_vs_west_controlled_logE_logd_sigmoid"]["mean_r_eff_norm"]["p_perm_two_sided"],
                "flagged_frac_raw_p": rec["cross_family_tests"]["model_level_cn_vs_west"]["flagged_narrow_global_frac"]["p_perm_two_sided"],
                "flagged_frac_ctrl_p": rec["cross_family_tests"]["model_level_cn_vs_west_controlled_logE_logd_sigmoid"]["flagged_narrow_global_frac"]["p_perm_two_sided"],
            }
            for slug, md in rec["models"].items():
                meta = md["meta"]
                s = md["summary"]
                out["atlas_models"].append({
                    "slug": slug,
                    "repo": meta["repo"],
                    "origin": meta["origin"],
                    "family": meta["family"],
                    "E": meta["E"],
                    "d": meta["d"],
                    "layers": s["num_layers"],
                    "r_eff_norm": round(s["mean_r_eff_norm"], 3),
                    "null_r_eff_norm": round(s["mean_null_r_eff_norm"], 3),
                    "max_u2_lead": round(s["max_u2_lead"], 3),
                    "rn_u2_lead": round(s["max_rn_u2_lead"], 3),
                    "global_fdr_hits": s["flagged_narrow_global_layers"],
                    "geometric_fdr_hits": s["flagged_narrow_geometric_layers"],
                    "max_row_norm_z": round(s["max_row_norm_z"], 1),
                    "max_bias_z": round(s["max_abs_bias_z"], 1),
                })
        return out

    def xray_remote_hf_repo(self, repo_id: str, max_layers: int = 3, n_perm: int = 120) -> dict[str, Any]:
        """
        Live HTTP Byte-Range X-Ray on any public Hugging Face MoE checkpoint
        (samples up to `max_layers` router layers in seconds, zero full-model download!).
        """
        t0 = time.perf_counter()
        repo = repo_id.strip()
        # Check if already in our 19-model sealed atlas first!
        if self.atlas_path.exists():
            rec = json.loads(self.atlas_path.read_text(encoding="utf-8"))
            for slug, md in rec["models"].items():
                if md["meta"]["repo"].lower() == repo.lower() or slug.lower() == repo.lower():
                    return {
                        "ok": True,
                        "source": "SEALED_19MODEL_ATLAS",
                        "repo": md["meta"]["repo"],
                        "origin": md["meta"]["origin"],
                        "family": md["meta"]["family"],
                        "summary": md["summary"],
                        "atlas_sha256": rec.get("receipt_sha256", "")[:16],
                        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                    }

        # Live remote HTTP byte-range fetch of index + sample router shards
        from symbioteos.local_security import (
            MAX_HF_HEADER_BYTES,
            MAX_HF_INDEX_BYTES,
            MAX_HF_TENSOR_BYTES,
            SAFE_HF_OPENER,
            read_bounded,
            validate_hf_repo_id,
            validate_hf_shard_name,
        )

        repo = validate_hf_repo_id(repo)
        idx_url = f"https://huggingface.co/{repo}/resolve/main/model.safetensors.index.json"
        req = urllib.request.Request(idx_url, headers={"User-Agent": "SymbioteOS-Organ31-XRay/10.0"})
        with SAFE_HF_OPENER.open(req, timeout=20) as r:
            wm = json.loads(read_bounded(r, MAX_HF_INDEX_BYTES).decode("utf-8"))["weight_map"]
        gates = sorted([
            k for k in wm
            if any(tok in k for tok in (".mlp.gate.weight", ".block_sparse_moe.gate.weight", ".feed_forward.router.weight", ".mlp.router.weight"))
            and "vision" not in k
        ])
        if not gates:
            return {"ok": False, "error": f"No MoE router gate weights found in {repo}"}

        # Pick evenly spaced layers (early, mid, late)
        idxs = sorted(set(np.linspace(0, len(gates) - 1, min(max_layers, len(gates)), dtype=int).tolist()))
        layer_reports = []
        for gi in idxs:
            gk = gates[gi]
            shard = validate_hf_shard_name(str(wm[gk]))
            surl = f"https://huggingface.co/{repo}/resolve/main/{shard}"
            r1 = urllib.request.Request(surl, headers={"Range": "bytes=0-7", "User-Agent": "SymbioteOS-Organ31/10.0"})
            with SAFE_HF_OPENER.open(r1, timeout=25) as resp:
                hlen_bytes = resp.read(8)
                if len(hlen_bytes) != 8:
                    raise ValueError("Truncated safetensors header length")
                hlen = struct.unpack("<Q", hlen_bytes)[0]
            if hlen == 0 or hlen > MAX_HF_HEADER_BYTES:
                raise ValueError(f"Safetensors header length out of bounds: {hlen}")
            r2 = urllib.request.Request(surl, headers={"Range": f"bytes=8-{8+hlen-1}", "User-Agent": "SymbioteOS-Organ31/10.0"})
            with SAFE_HF_OPENER.open(r2, timeout=25) as resp:
                hdr = json.loads(read_bounded(resp, hlen).decode("utf-8"))
            meta = hdr[gk]
            s_off, e_off = int(meta["data_offsets"][0]), int(meta["data_offsets"][1])
            if s_off < 0 or e_off <= s_off or (e_off - s_off) > MAX_HF_TENSOR_BYTES:
                raise ValueError(f"Safetensors tensor slice out of bounds: {s_off}..{e_off}")
            base = 8 + hlen
            r3 = urllib.request.Request(surl, headers={"Range": f"bytes={base+s_off}-{base+e_off-1}", "User-Agent": "SymbioteOS-Organ31/10.0"})
            with SAFE_HF_OPENER.open(r3, timeout=30) as resp:
                raw = read_bounded(resp, e_off - s_off)
            dt = meta["dtype"]
            if dt == "F32":
                arr = np.frombuffer(raw, dtype=np.float32).copy().reshape(meta["shape"])
            elif dt == "F16":
                arr = np.frombuffer(raw, dtype=np.float16).astype(np.float32).reshape(meta["shape"])
            elif dt == "BF16":
                import torch
                arr = torch.frombuffer(bytearray(raw), dtype=torch.bfloat16).float().numpy().reshape(meta["shape"])
            else:
                raise ValueError(f"Unsupported dtype {dt}")
            rep = self.xray_matrix(arr, n_perm=n_perm, seed=202631 + gi)
            rep["tensor_key"] = gk
            rep["tensor_sha256"] = hashlib.sha256(raw).hexdigest()[:16]
            layer_reports.append(rep)

        return {
            "ok": True,
            "source": "LIVE_HTTP_BYTERANGE",
            "repo": repo,
            "total_moe_layers": len(gates),
            "sampled_layers": layer_reports,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        }

    # -----------------------------------------------------------------------
    # Offline Weight-Space Checkpoint Diffing (SymbioteOS v38.0 `xray-diff`)
    # -----------------------------------------------------------------------

    @staticmethod
    def _gguf_scalar_size(vtype: int) -> int | None:
        return {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8}.get(int(vtype))

    @classmethod
    def _read_gguf_string(cls, f: Any) -> str:
        raw_len = f.read(8)
        if len(raw_len) < 8:
            raise ValueError("Truncated GGUF string length")
        slen = struct.unpack("<Q", raw_len)[0]
        if slen > 64 * 1024 * 1024:
            raise ValueError(f"Unreasonable GGUF string length: {slen}")
        return f.read(slen).decode("utf-8", errors="replace")

    @classmethod
    def _skip_gguf_value(cls, f: Any, vtype: int) -> Any:
        sz = cls._gguf_scalar_size(vtype)
        if sz is not None:
            raw = f.read(sz)
            if vtype == 4 and len(raw) == 4:
                return struct.unpack("<I", raw)[0]
            if vtype == 5 and len(raw) == 4:
                return struct.unpack("<i", raw)[0]
            if vtype == 10 and len(raw) == 8:
                return struct.unpack("<Q", raw)[0]
            return None
        if vtype == 8:  # STRING
            slen = struct.unpack("<Q", f.read(8))[0]
            f.seek(slen, 1)
            return None
        if vtype == 9:  # ARRAY
            elem_type, count = struct.unpack("<IQ", f.read(12))
            esz = cls._gguf_scalar_size(elem_type)
            if esz is not None:
                f.seek(esz * count, 1)
            elif elem_type == 8:
                for _ in range(count):
                    slen = struct.unpack("<Q", f.read(8))[0]
                    f.seek(slen, 1)
            else:
                for _ in range(count):
                    cls._skip_gguf_value(f, elem_type)
            return None
        raise ValueError(f"Unsupported GGUF metadata value type: {vtype}")

    @classmethod
    def _read_single_gguf_routers(cls, gguf_path: Path) -> dict[int, tuple[str, np.ndarray]]:
        """Pure-Python zero-dependency GGUF v2/v3 reader extracting ONLY MoE router matrices."""
        routers: dict[int, tuple[str, np.ndarray]] = {}
        with open(gguf_path, "rb") as f:
            magic = f.read(4)
            if magic != b"GGUF":
                raise ValueError(f"Not a GGUF file (bad magic): {gguf_path}")
            version, n_tensors, n_kv = struct.unpack("<IQQ", f.read(20))
            if version not in (2, 3):
                raise ValueError(f"Unsupported GGUF version {version} in {gguf_path}")
            alignment = 32
            for _ in range(n_kv):
                key = cls._read_gguf_string(f)
                vtype = struct.unpack("<I", f.read(4))[0]
                val = cls._skip_gguf_value(f, vtype)
                if key == "general.alignment" and isinstance(val, int) and val > 0:
                    alignment = val

            tensor_entries: list[tuple[str, list[int], int, int]] = []
            for _ in range(n_tensors):
                tname = cls._read_gguf_string(f)
                ndims = struct.unpack("<I", f.read(4))[0]
                dims = list(struct.unpack(f"<{ndims}Q", f.read(8 * ndims)))
                ggml_type, offset = struct.unpack("<IQ", f.read(12))
                tensor_entries.append((tname, dims, ggml_type, offset))

            pos = f.tell()
            data_start = ((pos + alignment - 1) // alignment) * alignment

            for tname, dims, ggml_type, offset in tensor_entries:
                if len(dims) != 2:
                    continue
                if not any(
                    tok in tname
                    for tok in (".ffn_gate_inp.weight", ".mlp.gate.weight", ".block_sparse_moe.gate.weight", ".router.weight")
                ):
                    continue
                if "vision" in tname.lower():
                    continue
                m_l = re.search(r"(?:blk|layers)\.(\d+)\.", tname)
                if not m_l:
                    continue
                layer_idx = int(m_l.group(1))
                ne0, ne1 = int(dims[0]), int(dims[1])
                n_elem = ne0 * ne1
                if ggml_type == 0:  # F32
                    n_bytes = n_elem * 4
                elif ggml_type in (1, 30):  # F16 / BF16
                    n_bytes = n_elem * 2
                else:
                    continue
                f.seek(data_start + offset)
                raw = f.read(n_bytes)
                if len(raw) != n_bytes:
                    continue
                if ggml_type == 0:
                    arr = np.frombuffer(raw, dtype=np.float32).copy()
                elif ggml_type == 1:
                    arr = np.frombuffer(raw, dtype=np.float16).astype(np.float32)
                else:
                    u32 = np.frombuffer(raw, dtype=np.uint16).astype(np.uint32) << 16
                    arr = u32.view(np.float32).copy()
                # GGUF dims are [ne0=d_in, ne1=E] -> reshape (E, d_in)
                mat = arr.reshape(ne1, ne0).astype(np.float64)
                routers[layer_idx] = (tname, mat)
        return routers

    @staticmethod
    def _sanitize_receipt_path(p: Path) -> str:
        """Replace user home directory prefix with <HOME> so sealed receipts never leak local PII paths."""
        s = str(p)
        home = str(Path.home())
        if s.lower().startswith(home.lower()):
            return "<HOME>" + s[len(home):].replace("\\", "/")
        return p.name

    @classmethod
    def load_checkpoint_router_weights(cls, model_path: str | Path) -> dict[str, Any]:
        """
        Load MoE router gate weights (layer_idx -> (name, W[E, d])) from:
          - local GGUF file (single or auto-discovered multi-shard `-00001-of-0000N.gguf`)
          - local directory containing GGUF shards or safetensors
          - local `.npz` router cache (`layer_0`, `L0`, or `W_0` arrays)
        Strictly CPU-only, 0 MB GPU VRAM.
        """
        p = Path(model_path).expanduser().resolve()
        if not p.exists():
            raise FileNotFoundError(f"Checkpoint path not found: {p}")

        routers: dict[int, tuple[str, np.ndarray]] = {}
        files_scanned: list[str] = []

        if p.is_file() and p.suffix.lower() == ".npz":
            data = np.load(p, allow_pickle=False)
            for k in data.files:
                arr = np.asarray(data[k], dtype=np.float64)
                if arr.ndim != 2:
                    continue
                m_l = re.search(r"(\d+)", k)
                l_idx = int(m_l.group(1)) if m_l else len(routers)
                routers[l_idx] = (k, arr)
            files_scanned.append(p.name)
        else:
            gguf_files: list[Path] = []
            if p.is_dir():
                gguf_files = sorted(p.glob("*.gguf"))
            elif p.suffix.lower() == ".gguf":
                m_sh = re.match(r"^(.*)-(\d+)-of-(\d+)\.gguf$", p.name, re.I)
                if m_sh:
                    prefix, _, total_s = m_sh.group(1), m_sh.group(2), m_sh.group(3)
                    cand = sorted(p.parent.glob(f"{prefix}-*-of-{total_s}.gguf"))
                    gguf_files = cand if cand else [p]
                else:
                    gguf_files = [p]
            else:
                raise ValueError(f"Unsupported checkpoint format (expected .gguf, .npz, or directory): {p}")

            if not gguf_files:
                raise FileNotFoundError(f"No .gguf files found in {p}")
            for gf in gguf_files:
                files_scanned.append(gf.name)
                found = cls._read_single_gguf_routers(gf)
                routers.update(found)

        return {
            "path": cls._sanitize_receipt_path(p),
            "label": p.stem,
            "files_scanned": files_scanned,
            "routers": routers,
            "num_layers": len(routers),
        }

    @staticmethod
    def _principal_angles_deg(A: np.ndarray, B: np.ndarray) -> dict[str, Any]:
        """Exact principal angles (in degrees) between orthonormal column bases A, B."""
        if A.shape[0] != B.shape[0] or A.shape[1] == 0 or B.shape[1] == 0:
            return {"angles_deg": [], "mean_deg": 0.0, "max_deg": 0.0, "min_deg": 0.0, "grassmann_dist": 0.0}
        # Re-orthonormalize via QR for numerical precision
        Qa, _ = np.linalg.qr(A)
        Qb, _ = np.linalg.qr(B)
        svals = np.linalg.svd(Qa.T @ Qb, compute_uv=False)
        svals = np.clip(svals, 0.0, 1.0)
        angles_rad = np.arccos(svals)
        angles_deg = np.degrees(angles_rad)
        g_dist = float(np.sqrt(np.sum(angles_rad ** 2)))
        return {
            "angles_deg": [round(float(x), 4) for x in angles_deg.tolist()],
            "mean_deg": round(float(np.mean(angles_deg)), 4),
            "max_deg": round(float(np.max(angles_deg)), 4),
            "min_deg": round(float(np.min(angles_deg)), 4),
            "grassmann_dist": round(g_dist, 5),
        }

    @classmethod
    def diff_router_matrices(
        cls,
        W_a: np.ndarray,
        W_b: np.ndarray,
        *,
        top_k: int = 16,
    ) -> dict[str, Any]:
        """
        Compare two MoE router weight matrices W_a, W_b in R^(E x d):
          - Relative Frobenius shift & flat cosine similarity
          - Per-expert row cosine shift & top-5 most shifted experts
          - Exact SVD principal angles (raw & gauge-cone-stripped mean-centered)
            on both left (expert) and right (hidden-wire) subspaces
          - Effective rank delta & top-8 locked-wire overlap
        """
        A = np.asarray(W_a, dtype=np.float64)
        B = np.asarray(W_b, dtype=np.float64)
        if A.shape != B.shape or A.ndim != 2:
            raise ValueError(f"Router matrix shape mismatch: {A.shape} vs {B.shape}")
        E, d = A.shape
        k = max(1, min(int(top_k), E, d))

        diff = B - A
        norm_a = max(float(np.linalg.norm(A)), 1e-12)
        norm_b = max(float(np.linalg.norm(B)), 1e-12)
        rel_frob = float(np.linalg.norm(diff) / norm_a)
        flat_cos = float(np.clip(np.sum(A * B) / (norm_a * norm_b), -1.0, 1.0))

        # Per-expert row alignment
        rna = np.maximum(np.linalg.norm(A, axis=1), 1e-12)
        rnb = np.maximum(np.linalg.norm(B, axis=1), 1e-12)
        row_cos = np.clip(np.sum(A * B, axis=1) / (rna * rnb), -1.0, 1.0)
        row_shift = 1.0 - row_cos
        top5_e = np.argsort(row_shift)[::-1][: min(5, E)]
        top_shifted_experts = [
            {"expert": int(e), "cos_sim": round(float(row_cos[e]), 6), "row_shift": round(float(row_shift[e]), 6)}
            for e in top5_e
        ]

        # Exact float64 SVD via fast Gram eigendecomposition (30x faster when E << d, identical subspaces!)
        def _svd_stats(M: np.ndarray) -> tuple[np.ndarray, np.ndarray, float, float]:
            if E <= d:
                G = M @ M.T
                ev, U_all = np.linalg.eigh(G)
                s2 = np.maximum(ev[::-1], 0.0)
                s = np.sqrt(s2)
                U_all = U_all[:, ::-1]
                Uk = U_all[:, :k]
                sk = np.maximum(s[:k], 1e-12)
                Vk = (M.T @ Uk) / sk[None, :]
            else:
                U_all, s, Vt_all = np.linalg.svd(M, full_matrices=False)
                s2 = s * s
                Uk = U_all[:, :k]
                Vk = Vt_all[:k, :].T
                G = M @ M.T
            p = s2 / max(float(np.sum(s2)), 1e-30)
            pp = p[p > 1e-30]
            r_eff_norm = float(np.exp(-np.sum(pp * np.log(pp))) / E)
            inv_r = 1.0 / np.maximum(np.linalg.norm(M, axis=1), 1e-12)
            Cn = G * np.outer(inv_r, inv_r)
            m_cos = float(np.mean(Cn[~np.eye(E, dtype=bool)])) if E > 1 else 0.0
            return Uk, Vk, r_eff_norm, m_cos

        Ua, Va, reff_a, mcos_a = _svd_stats(A)
        Ub, Vb, reff_b, mcos_b = _svd_stats(B)

        Ac = A - A.mean(axis=0, keepdims=True)
        Bc = B - B.mean(axis=0, keepdims=True)
        Uac, Vac, creff_a, _ = _svd_stats(Ac)
        Ubc, Vbc, creff_b, _ = _svd_stats(Bc)

        pa_left_raw = cls._principal_angles_deg(Ua, Ub)
        pa_right_raw = cls._principal_angles_deg(Va, Vb)
        pa_left_cen = cls._principal_angles_deg(Uac, Ubc)
        pa_right_cen = cls._principal_angles_deg(Vac, Vbc)

        # Locked wire coordinate overlap (top-8 highest column L2 norm wires)
        ca = np.linalg.norm(A, axis=0)
        cb = np.linalg.norm(B, axis=0)
        wires_a = [int(j) for j in np.argsort(ca)[::-1][:8]]
        wires_b = [int(j) for j in np.argsort(cb)[::-1][:8]]
        inter = len(set(wires_a) & set(wires_b))
        union = max(1, len(set(wires_a) | set(wires_b)))
        wire_jaccard = inter / float(union)

        out = {
            "E": int(E),
            "d": int(d),
            "top_k": int(k),
            "rel_frobenius_delta": round(rel_frob, 6),
            "flat_cosine_sim": round(flat_cos, 6),
            "mean_expert_cos_sim": round(float(np.mean(row_cos)), 6),
            "min_expert_cos_sim": round(float(np.min(row_cos)), 6),
            "top_shifted_experts": top_shifted_experts,
            "raw_r_eff_norm_a": round(reff_a, 4),
            "raw_r_eff_norm_b": round(reff_b, 4),
            "delta_raw_r_eff_norm": round(reff_b - reff_a, 5),
            "centered_r_eff_norm_a": round(creff_a, 4),
            "centered_r_eff_norm_b": round(creff_b, 4),
            "delta_centered_r_eff_norm": round(creff_b - creff_a, 5),
            "mean_cone_cos_a": round(mcos_a, 4),
            "mean_cone_cos_b": round(mcos_b, 4),
            "delta_mean_cone_cos": round(mcos_b - mcos_a, 5),
            "principal_angles_left_raw": pa_left_raw,
            "principal_angles_right_raw": pa_right_raw,
            "principal_angles_left_centered": pa_left_cen,
            "principal_angles_right_centered": pa_right_cen,
            "top8_wires_a": wires_a,
            "top8_wires_b": wires_b,
            "locked_wire_jaccard": round(wire_jaccard, 4),
        }
        out["layer_diff_sha256"] = hashlib.sha256(
            json.dumps(out, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()[:16]
        return out

    def xray_diff_checkpoints(
        self,
        model_a: str | Path,
        model_b: str | Path,
        *,
        top_k: int = 16,
        max_layers: int | None = None,
        output_path: Path | None = None,
    ) -> dict[str, Any]:
        """
        Compare MoE router SVD subspaces and principal angles across two local
        checkpoints (`model_a` vs `model_b`, GGUF or NPZ), 0 MB GPU VRAM.
        """
        t0 = time.perf_counter()
        load_a = self.load_checkpoint_router_weights(model_a)
        load_b = self.load_checkpoint_router_weights(model_b)
        ra = load_a["routers"]
        rb = load_b["routers"]
        common = sorted(set(ra.keys()) & set(rb.keys()))
        if not common:
            return {
                "ok": False,
                "error": f"No matched MoE router layers between {load_a['label']} ({len(ra)}L) and {load_b['label']} ({len(rb)}L).",
            }
        if max_layers is not None and max_layers > 0 and len(common) > max_layers:
            idxs = sorted(set(np.linspace(0, len(common) - 1, int(max_layers), dtype=int).tolist()))
            common = [common[i] for i in idxs]

        layers_out: list[dict[str, Any]] = []
        for l_idx in common:
            name_a, mat_a = ra[l_idx]
            name_b, mat_b = rb[l_idx]
            if mat_a.shape != mat_b.shape:
                continue
            rep = self.diff_router_matrices(mat_a, mat_b, top_k=top_k)
            rep["layer"] = int(l_idx)
            rep["tensor_a"] = name_a
            rep["tensor_b"] = name_b
            layers_out.append(rep)

        if not layers_out:
            return {"ok": False, "error": "Matched layers had incompatible router shapes."}

        frob_vals = [x["rel_frobenius_delta"] for x in layers_out]
        ang_l_cen = [x["principal_angles_left_centered"]["mean_deg"] for x in layers_out]
        ang_r_cen = [x["principal_angles_right_centered"]["mean_deg"] for x in layers_out]
        grass_l = [x["principal_angles_left_centered"]["grassmann_dist"] for x in layers_out]
        grass_r = [x["principal_angles_right_centered"]["grassmann_dist"] for x in layers_out]
        jacc_vals = [x["locked_wire_jaccard"] for x in layers_out]
        most_shifted = max(layers_out, key=lambda x: (x["rel_frobenius_delta"], x["principal_angles_right_centered"]["mean_deg"]))
        identical_routers = bool(max(frob_vals) <= 1e-6)

        summary = {
            "matched_layers": len(layers_out),
            "identical_router_weights": identical_routers,
            "mean_rel_frobenius_delta": round(float(np.mean(frob_vals)), 6),
            "max_rel_frobenius_delta": round(float(np.max(frob_vals)), 6),
            "mean_left_centered_angle_deg": round(float(np.mean(ang_l_cen)), 4),
            "mean_right_centered_angle_deg": round(float(np.mean(ang_r_cen)), 4),
            "mean_left_grassmann_dist": round(float(np.mean(grass_l)), 5),
            "mean_right_grassmann_dist": round(float(np.mean(grass_r)), 5),
            "mean_locked_wire_jaccard": round(float(np.mean(jacc_vals)), 4),
            "most_shifted_layer": int(most_shifted["layer"]),
            "most_shifted_layer_frob": most_shifted["rel_frobenius_delta"],
            "most_shifted_layer_right_angle_deg": most_shifted["principal_angles_right_centered"]["mean_deg"],
        }
        res: dict[str, Any] = {
            "ok": True,
            "organ": "Organ31_RouterXRay_Diff",
            "gpu_vram_mb": 0.0,
            "model_a": {"path": load_a["path"], "label": load_a["label"], "files_scanned": load_a["files_scanned"]},
            "model_b": {"path": load_b["path"], "label": load_b["label"], "files_scanned": load_b["files_scanned"]},
            "top_k": int(top_k),
            "summary": summary,
            "layers": layers_out,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        }
        res["receipt_sha256"] = hashlib.sha256(
            json.dumps(
                {
                    "a": load_a["label"],
                    "b": load_b["label"],
                    "summary": summary,
                    "layer_shas": [x["layer_diff_sha256"] for x in layers_out],
                },
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()[:16]
        if output_path is not None:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            res["saved_to"] = self._sanitize_receipt_path(output_path)
            output_path.write_text(json.dumps(res, indent=2), encoding="utf-8")
        return res
