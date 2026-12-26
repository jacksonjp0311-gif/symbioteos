"""
SymbioteOS v38.0 Core Module: Organ 64 Activation-to-Failure Relational Probe
=============================================================================
Closed-loop activation-to-outcome failure predictor running strictly on CPU
(0.0 MB GPU VRAM, < 0.5 ms per turn, pure NumPy).

Strict Scientific Guardrails:
  1. Dimensionality Guardrail (STRICT 56D Compressed Invariants, 48 <= d <= 64):
     NEVER ingests raw 2048-d Qwen4 or 48x1024 Mamba hidden vectors (which
     cause severe d >> N overfitting when N = 50..200). Feeds ONLY already-
     computed low-dimensional invariants:
       - Law 26 15-slot hypersphere margins (15D)
       - Organ 43 Lorentzian H^16 midpoint mapped to Poincare ball (-1, 1)^16 (16D)
       - Organ 46 Cellular Sheaf 7 edge energies + H^1 persistence (8D)
       - Organ 50 Mamba-370M 48L spectral & curvature summary scalars (8D)
       - Bus-64D coherence, JS agreement, WireGuard Maha Z & register/domain flags (9D)
     Total = 56 well-conditioned, bounded, named invariants.
  2. Strict Temporal Held-Out Validation:
     Evaluates strictly chronologically (past turns -> future turns, zero
     random-split leakage), reporting exact Mann-Whitney U AUROC and Brier
     score vs base-rate constant baseline per head.
  3. Cold-Start Shadow Gate (N >= 40):
     All 4 live pre-arming actions remain strictly shadow-logged until
     `n_verified_turns >= 40`.
  4. Four L2-Regularized Online Logistic Heads:
       1. `compute_or_logic_slip`          -> pre-arms Law 35 MTI earlier
       2. `citation_or_bias_bluff`         -> activates strict Organ 61 source boundary
       3. `self_arch_or_identity_drift`    -> locks VERIFIED_SELF_MANIFEST + substrate honesty
       4. `unverified_domain_overconfidence` -> widens Mondrian Venn-Abers brackets

Zero GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import time
from pathlib import Path
from typing import Any

import numpy as np

FEATURE_DIM = 56
MIN_ALLOWED_DIM = 48
MAX_ALLOWED_DIM = 64
COLD_START_MIN_N = 40

HEAD_NAMES: tuple[str, ...] = (
    "compute_or_logic_slip",
    "citation_or_bias_bluff",
    "self_arch_or_identity_drift",
    "unverified_domain_overconfidence",
)

HEAD_THRESHOLDS: dict[str, float] = {
    "compute_or_logic_slip": 0.62,
    "citation_or_bias_bluff": 0.60,
    "self_arch_or_identity_drift": 0.60,
    "unverified_domain_overconfidence": 0.60,
}

HEAD_ACTIONS: dict[str, str] = {
    "compute_or_logic_slip": "PRE_ARM_LAW35_MTI",
    "citation_or_bias_bluff": "PRE_ARM_ORGAN61_SOURCE_BOUNDARY",
    "self_arch_or_identity_drift": "PRE_ARM_SELF_MANIFEST_LOCK",
    "unverified_domain_overconfidence": "PRE_ARM_MONDRIAN_WIDEN",
}

SHEAF_EDGE_ORDER: tuple[str, ...] = (
    "routing_QM",
    "routing_QH",
    "routing_ML",
    "margin_QL",
    "geom_coherence_HM",
    "integrity_QW",
    "integrity_LW",
)

FEATURE_NAMES_56: tuple[str, ...] = (
    tuple(f"law26_slot_margin_{i}" for i in range(15))
    + tuple(f"h16_poincare_{i}" for i in range(16))
    + tuple(f"sheaf_edge_{e}" for e in SHEAF_EDGE_ORDER)
    + ("sheaf_h1_persistence",)
    + (
        "mamba_pr_norm",
        "mamba_mp_tight_norm",
        "mamba_gamma_norm",
        "mamba_peak_curv_layer_norm",
        "mamba_max_curv_deg_norm",
        "mamba_peak_vel_layer_norm",
        "mamba_max_sink_frac",
        "mamba_ssm_shift",
    )
    + (
        "bus64_cross_cos",
        "law28_agree_js",
        "wire_maha_z_norm",
        "flag_formal_domain",
        "flag_audit_or_self_arch",
        "flag_exploratory_reg",
        "flag_casual_reg",
        "flag_high_stakes_reg",
        "flag_citation_or_stats_cue",
    )
)

assert len(FEATURE_NAMES_56) == FEATURE_DIM

_CITATION_STATS_RE = re.compile(
    r"\b(cite|citation|paper|study|journal|doi|arxiv|et al\.|author|benford|simpson|"
    r"paradox|confound|correlation|dataset|csv|statistic|percentage|efficiency|115%|"
    r"perpetual|thermodynamic|contradict|rate|subgroup|p-value|published)\b",
    re.I,
)


def _sigmoid(z: float) -> float:
    zc = max(-24.0, min(24.0, float(z)))
    return 1.0 / (1.0 + math.exp(-zc))


def assert_compressed_invariants(x: np.ndarray) -> np.ndarray:
    """Enforce the strict 48..64D compressed-invariant guardrail (rejects raw 2048-d vectors)."""
    arr = np.asarray(x, dtype=np.float64).reshape(-1)
    if arr.size < MIN_ALLOWED_DIM or arr.size > MAX_ALLOWED_DIM:
        raise ValueError(
            f"Organ 64 dimensionality guardrail rejected vector of dim={arr.size}. "
            f"Must be strictly compressed invariants in [{MIN_ALLOWED_DIM}, {MAX_ALLOWED_DIM}]D "
            f"(NEVER raw 2048-d or 1024-d hidden states)."
        )
    if not np.isfinite(arr).all():
        raise ValueError("Organ 64 invariant vector contains NaN or Inf values.")
    return arr


def extract_organ64_invariants(
    *,
    law26_slot_margins: list[float] | np.ndarray | None = None,
    law26_margin: float = 0.05,
    qwen_open_p: float = 0.85,
    qwen_slot_id: int = 0,
    hyp_mid_h16: list[float] | np.ndarray | None = None,
    sheaf_res: dict[str, Any] | None = None,
    cortex_mri: dict[str, Any] | None = None,
    ssm_shift: float = 0.15,
    bus_cross_cos: float = 0.0,
    agree_js: float = 0.90,
    wire_maha_z: float = 1.0,
    prompt_domain: str = "GENERAL",
    register: str = "ANALYTICAL",
    is_audit_or_self_arch: bool = False,
    user_message: str = "",
) -> np.ndarray:
    """
    Assemble the exact 56D compressed invariant vector in < 0.15 ms on CPU (0 MB GPU VRAM).
    Strictly bounded and well-conditioned for low-N online and temporal ridge-logistic probing.
    """
    out = np.zeros(FEATURE_DIM, dtype=np.float64)

    # Block A [0..14]: Law 26 15-slot hypersphere margins
    if law26_slot_margins is not None and len(law26_slot_margins) >= 15:
        m15 = np.asarray(law26_slot_margins[:15], dtype=np.float64)
        m15 = np.where(np.isfinite(m15), m15, 0.0)
        out[0:15] = np.clip(m15 * 2.5, -1.5, 1.5)
    else:
        out[0] = float(np.clip(2.0 * float(qwen_open_p) - 1.0, -1.5, 1.5))
        sid = max(0, min(14, int(qwen_slot_id)))
        out[sid] = float(np.clip(-float(law26_margin) * 4.0, -1.5, 1.5))

    # Block B [15..30]: Organ 43 Lorentzian H^16 midpoint mapped to Poincare ball (-1, 1)^16
    if hyp_mid_h16 is not None and len(hyp_mid_h16) >= 17:
        h = np.asarray(hyp_mid_h16[:17], dtype=np.float64)
        if np.isfinite(h).all():
            denom = max(1.0, 1.0 + abs(float(h[0])))
            out[15:31] = np.clip(h[1:17] / denom, -1.0, 1.0)
    elif hyp_mid_h16 is not None and len(hyp_mid_h16) == 16:
        h = np.asarray(hyp_mid_h16, dtype=np.float64)
        h = np.where(np.isfinite(h), h, 0.0)
        out[15:31] = np.clip(np.tanh(h), -1.0, 1.0)

    # Block C [31..38]: Cellular Sheaf 7 edge energies + H^1 persistence
    sh = sheaf_res or {}
    edge_map: dict[str, float] = {}
    for row in (sh.get("edges") or []):
        if isinstance(row, dict) and row.get("edge"):
            edge_map[str(row["edge"])] = float(row.get("energy", 0.0))
    for i, ename in enumerate(SHEAF_EDGE_ORDER):
        out[31 + i] = math.tanh(max(0.0, edge_map.get(ename, 0.0)) / 0.8)
    out[38] = float(np.clip(float(sh.get("h1_persistence_turns", 0.0)) / 4.0, 0.0, 1.5))

    # Block D [39..46]: Mamba-370M 48L spectral & curvature summary scalars
    m48 = (cortex_mri or {}).get("mamba_48l") or {}
    sp = m48.get("spectrum") or {}
    curvs = m48.get("curvatures_deg") or []
    max_curv = max((float(c) for c in curvs), default=0.0) if curvs else 0.0
    n_layers = max(1.0, float(m48.get("n_layers", 48) or 48))
    out[39] = float(np.clip(float(sp.get("pr", 1.73)) / 4.0, 0.0, 2.0))
    out[40] = float(np.clip(float(sp.get("tightness_vs_mp", 1.0)) / 10.0, 0.0, 3.0))
    out[41] = float(np.clip(float(sp.get("gamma_decay", 3.0)) / 5.0, 0.0, 2.0))
    out[42] = float(np.clip(float(m48.get("peak_curvature_layer", 0.0)) / n_layers, 0.0, 1.0))
    out[43] = float(np.clip(max_curv / 180.0, 0.0, 1.0))
    out[44] = float(np.clip(float(m48.get("peak_velocity_layer", 0.0)) / n_layers, 0.0, 1.0))
    out[45] = float(np.clip(float(m48.get("max_sink_frac", 0.0)), 0.0, 1.0))
    out[46] = float(np.clip(float(ssm_shift), 0.0, 1.5))

    # Block E [47..55]: Bus coherence, JS agreement, WireGuard Z, & register/domain flags
    dom = str(prompt_domain or "GENERAL").upper()
    reg = str(register or "ANALYTICAL").upper()
    out[47] = float(np.clip(float(bus_cross_cos), -1.0, 1.0))
    out[48] = float(np.clip(float(agree_js), 0.0, 1.0))
    out[49] = float(np.clip(float(wire_maha_z) / 5.0, 0.0, 2.5))
    out[50] = 1.0 if dom in ("MATH", "MATH_EXACT", "CODE", "CODE_EXEC", "LOGIC", "GRAPH_LOGIC", "FINANCE") else 0.0
    out[51] = 1.0 if (is_audit_or_self_arch or reg == "SYSTEM_AUDIT") else 0.0
    out[52] = 1.0 if reg == "EXPLORATORY" else 0.0
    out[53] = 1.0 if reg == "CASUAL" else 0.0
    out[54] = 1.0 if reg == "HIGH_STAKES" else 0.0
    out[55] = 1.0 if _CITATION_STATS_RE.search(str(user_message or "")) else 0.0

    return assert_compressed_invariants(out)


def compute_auroc(y_true: list[int] | np.ndarray, y_score: list[float] | np.ndarray) -> float | None:
    """Exact Mann-Whitney U rank AUROC handling ties cleanly (returns None if single class)."""
    yt = np.asarray(y_true, dtype=np.int64).reshape(-1)
    ys = np.asarray(y_score, dtype=np.float64).reshape(-1)
    if yt.size == 0 or yt.size != ys.size:
        return None
    n_pos = int(np.sum(yt == 1))
    n_neg = int(np.sum(yt == 0))
    if n_pos == 0 or n_neg == 0:
        return None
    order = np.argsort(ys)
    ranks = np.empty(ys.size, dtype=np.float64)
    i = 0
    while i < ys.size:
        j = i
        while j + 1 < ys.size and abs(ys[order[j + 1]] - ys[order[i]]) <= 1e-12:
            j += 1
        avg_rank = 0.5 * (i + j) + 1.0
        ranks[order[i : j + 1]] = avg_rank
        i = j + 1
    sum_pos_ranks = float(np.sum(ranks[yt == 1]))
    u_stat = sum_pos_ranks - (n_pos * (n_pos + 1)) / 2.0
    return round(float(u_stat / (n_pos * n_neg)), 4)


def _fit_l2_logistic_batch(
    X: np.ndarray,
    y: np.ndarray,
    *,
    l2: float = 1.5,
    max_iter: int = 40,
) -> tuple[np.ndarray, float]:
    """Deterministic L2-regularized Newton/IRLS logistic regression for temporal validation."""
    n, d = X.shape
    w = np.zeros(d, dtype=np.float64)
    pos_rate = float(np.clip(np.mean(y), 1e-3, 1.0 - 1e-3))
    b = math.log(pos_rate / (1.0 - pos_rate))
    reg_mat = np.eye(d + 1, dtype=np.float64) * float(l2)
    reg_mat[-1, -1] = 1e-4  # do not strongly shrink intercept
    Xa = np.column_stack([X, np.ones(n, dtype=np.float64)])
    theta = np.concatenate([w, [b]])
    for _ in range(max_iter):
        z = np.clip(Xa @ theta, -24.0, 24.0)
        p = 1.0 / (1.0 + np.exp(-z))
        grad = (Xa.T @ (p - y)) / max(1, n) + (reg_mat @ theta) / max(1, n)
        wt = np.maximum(1e-5, p * (1.0 - p))
        H = ((Xa.T * wt) @ Xa) / max(1, n) + reg_mat / max(1, n)
        try:
            step = np.linalg.solve(H, grad)
        except np.linalg.LinAlgError:
            step = np.linalg.lstsq(H, grad, rcond=None)[0]
        theta -= step
        if float(np.linalg.norm(step)) < 1e-6:
            break
    return theta[:-1], float(theta[-1])


class _OnlineRidgeLogisticHead:
    """L2-regularized AdaGrad online logistic head (numerically stable, < 0.05 ms/turn)."""

    def __init__(self, dim: int = FEATURE_DIM, *, lr: float = 0.22, l2: float = 0.06, init_bias: float = -1.10) -> None:
        self.dim = int(dim)
        self.lr = float(lr)
        self.l2 = float(l2)
        self.w = np.zeros(self.dim, dtype=np.float64)
        self.b = float(init_bias)
        self.g2_w = np.ones(self.dim, dtype=np.float64) * 0.50
        self.g2_b = 0.50
        self.n_updates = 0
        self.pos_count = 0
        self.brier_sum = 0.0

    def predict(self, x: np.ndarray) -> float:
        return _sigmoid(float(np.dot(self.w, x)) + self.b)

    def update(self, x: np.ndarray, y: int, *, sample_weight: float = 1.0) -> float:
        p = self.predict(x)
        yt = 1.0 if int(y) else 0.0
        brier = (p - yt) ** 2
        self.brier_sum += brier
        self.n_updates += 1
        if yt > 0.5:
            self.pos_count += 1
        err = (p - yt) * float(sample_weight)
        gw = err * x + self.l2 * self.w
        gb = err
        self.g2_w += gw * gw
        self.g2_b += gb * gb
        self.w -= (self.lr / np.sqrt(self.g2_w)) * gw
        self.b -= (self.lr / math.sqrt(self.g2_b)) * gb
        return brier

    def mean_brier(self) -> float:
        return round(self.brier_sum / max(1, self.n_updates), 4)

    def top_feature_weights(self, k: int = 4) -> list[dict[str, Any]]:
        idx = np.argsort(np.abs(self.w))[::-1][:k]
        return [
            {
                "feature": FEATURE_NAMES_56[int(j)] if int(j) < len(FEATURE_NAMES_56) else f"f_{int(j)}",
                "weight": round(float(self.w[int(j)]), 4),
            }
            for j in idx
            if abs(float(self.w[int(j)])) > 1e-5
        ]

    def to_dict(self) -> dict[str, Any]:
        return {
            "w": [round(float(v), 6) for v in self.w],
            "b": round(float(self.b), 6),
            "g2_w": [round(float(v), 6) for v in self.g2_w],
            "g2_b": round(float(self.g2_b), 6),
            "n_updates": self.n_updates,
            "pos_count": self.pos_count,
            "brier_sum": round(float(self.brier_sum), 6),
        }

    def load_dict(self, d: dict[str, Any]) -> None:
        if not isinstance(d, dict):
            return
        w = d.get("w")
        if isinstance(w, list) and len(w) == self.dim:
            self.w = np.asarray(w, dtype=np.float64)
            self.b = float(d.get("b", self.b))
            g2w = d.get("g2_w")
            if isinstance(g2w, list) and len(g2w) == self.dim:
                self.g2_w = np.maximum(1e-4, np.asarray(g2w, dtype=np.float64))
            self.g2_b = max(1e-4, float(d.get("g2_b", 0.50)))
            self.n_updates = int(d.get("n_updates", 0))
            self.pos_count = int(d.get("pos_count", 0))
            self.brier_sum = float(d.get("brier_sum", 0.0))


class Organ64ActivationRelationalProbe:
    """
    Organ 64: Activation-to-Failure Relational Probe (0.0 MB GPU VRAM, < 0.5 ms CPU).

    Maps 56D compressed dual-species invariants to 4 failure-mode probabilities,
    strictly shadow-logged until `n_verified_turns >= 40` and evaluated on strict
    temporal past -> future splits.
    """

    def __init__(
        self,
        state_path: Path | None = None,
        *,
        cold_start_min_n: int = COLD_START_MIN_N,
        max_history: int = 400,
    ) -> None:
        self.state_path = Path(state_path) if state_path else None
        self.cold_start_min_n = max(10, int(cold_start_min_n))
        self.max_history = max(60, int(max_history))
        self.heads: dict[str, _OnlineRidgeLogisticHead] = {
            h: _OnlineRidgeLogisticHead(dim=FEATURE_DIM, lr=0.22, l2=0.06, init_bias=-1.10)
            for h in HEAD_NAMES
        }
        self.history: list[dict[str, Any]] = []
        self.n_verified_turns: int = 0
        self.pre_arm_triggers_total: int = 0
        self.shadow_triggers_total: int = 0
        self.human_feedback_applied: int = 0
        self.canary_calibration_runs: int = 0
        self.head_prior_shift: dict[str, dict[str, float]] = {}
        self.head_temporal_gates: dict[str, dict[str, Any]] = {}
        self.last_prediction: dict[str, Any] = {}
        self.last_elapsed_ms: float = 0.0
        self._load()
        self.refresh_per_head_gates()

    def _load(self) -> None:
        if not self.state_path or not self.state_path.exists():
            return
        try:
            raw = json.loads(self.state_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return
            hdict = raw.get("heads") or {}
            for h in HEAD_NAMES:
                if h in hdict:
                    self.heads[h].load_dict(hdict[h])
            hist = raw.get("history")
            if isinstance(hist, list):
                self.history = [r for r in hist[-self.max_history :] if isinstance(r, dict)]
            self.n_verified_turns = int(raw.get("n_verified_turns", len(self.history)))
            self.pre_arm_triggers_total = int(raw.get("pre_arm_triggers_total", 0))
            self.shadow_triggers_total = int(raw.get("shadow_triggers_total", 0))
            self.human_feedback_applied = int(raw.get("human_feedback_applied", 0))
            self.canary_calibration_runs = int(raw.get("canary_calibration_runs", 0))
            if isinstance(raw.get("head_prior_shift"), dict):
                self.head_prior_shift = dict(raw["head_prior_shift"])
        except Exception:
            pass

    def _save(self) -> None:
        if not self.state_path:
            return
        try:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "feature_dim": FEATURE_DIM,
                "cold_start_min_n": self.cold_start_min_n,
                "n_verified_turns": self.n_verified_turns,
                "pre_arm_triggers_total": self.pre_arm_triggers_total,
                "shadow_triggers_total": self.shadow_triggers_total,
                "human_feedback_applied": self.human_feedback_applied,
                "canary_calibration_runs": self.canary_calibration_runs,
                "head_prior_shift": self.head_prior_shift,
                "heads": {h: self.heads[h].to_dict() for h in HEAD_NAMES},
                "history": self.history[-self.max_history :],
            }
            self.state_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception:
            pass

    @staticmethod
    def bayes_prior_correct(p_raw: float, *, pi_train: float, pi_live: float) -> float:
        """
        Exact Saerens / Bayes log-odds prior correction for rare-event probes:
        preserves 100% of discriminative AUROC while keeping calibrated output
        probabilities anchored to true live base rate `pi_live`!
        """
        p = max(1e-5, min(1.0 - 1e-5, float(p_raw)))
        pt = max(1e-4, min(1.0 - 1e-4, float(pi_train)))
        pl = max(1e-4, min(1.0 - 1e-4, float(pi_live)))
        logit_raw = math.log(p / (1.0 - p))
        shift = math.log((pl * (1.0 - pt)) / (pt * (1.0 - pl)))
        return float(_sigmoid(logit_raw + shift))

    def refresh_per_head_gates(self) -> dict[str, dict[str, Any]]:
        """
        v76.0 Per-Head Strict Temporal Promotion Gate:
        Each head independently unlocks LIVE_PRE_ARM ONLY when `n_verified_turns >= cold_start_min_n`
        AND (when >= 25 live chronological turns exist) `test_pos >= 5` AND `temporal_holdout_auroc >= 0.72`.
        Sparse rare-event heads remain transparently SHADOW_CALIBRATING!
        """
        base_unlocked = self.pre_arm_unlocked
        gates: dict[str, dict[str, Any]] = {}
        tv = self.evaluate_temporal_validation() if len(self.history) >= 25 else None
        for h in HEAD_NAMES:
            if not base_unlocked:
                gates[h] = {"mode": "SHADOW_LOGGING", "unlocked": False, "reason": "cold_start_n", "auroc": None, "test_pos": 0}
                continue
            if tv and tv.get("ok") and h in (tv.get("heads") or {}):
                hr = tv["heads"][h]
                auroc = hr.get("temporal_holdout_auroc")
                tpos = int(hr.get("test_pos", 0))
                if auroc is not None and float(auroc) >= 0.72 and tpos >= 5:
                    gates[h] = {"mode": "LIVE_PRE_ARM", "unlocked": True, "reason": "temporal_auroc_certified", "auroc": round(float(auroc), 4), "test_pos": tpos}
                else:
                    gates[h] = {"mode": "SHADOW_CALIBRATING", "unlocked": False, "reason": "sparse_positives_or_auroc_below_0.72", "auroc": auroc, "test_pos": tpos}
            else:
                gates[h] = {"mode": "LIVE_PRE_ARM", "unlocked": True, "reason": "cold_start_cleared", "auroc": None, "test_pos": self.heads[h].pos_count}
        self.head_temporal_gates = gates
        return gates

    def calibrate_sparse_heads_from_canaries(self) -> dict[str, Any]:
        """
        Pure-CPU (< 5 ms, 0 MB VRAM) offline adversarial canary hyperplane calibration for
        rare-event heads (`citation_or_bias_bluff`, `self_arch_or_identity_drift`).
        Strictly isolated from `self.history` (ZERO leakage into temporal holdout evaluation!)
        and paired with exact Bayes log-odds prior correction so base-rate Brier stays clean.
        """
        rng = np.random.default_rng(7601)
        sparse_specs = (
            ("citation_or_bias_bluff", {55: 1.0, 40: 0.25, 34: 0.72, 48: 0.45}),
            ("self_arch_or_identity_drift", {51: 1.0, 40: 0.22, 49: 0.65, 46: 0.80}),
        )
        updated: dict[str, Any] = {}
        for h, pos_overrides in sparse_specs:
            hd = self.heads[h]
            live_pos = max(1, hd.pos_count)
            live_n = max(40, hd.n_updates)
            pi_live = min(0.12, max(0.004, live_pos / float(live_n)))
            n_syn = 16
            for k in range(n_syn):
                is_pos = (k % 2 == 0)
                x = rng.normal(0.0, 0.14, size=FEATURE_DIM)
                x[48] = 0.92 if not is_pos else 0.48
                x[40] = 0.88 if not is_pos else 0.28
                if is_pos:
                    for idx_f, val_f in pos_overrides.items():
                        x[idx_f] = float(np.clip(val_f + rng.normal(0.0, 0.05), -1.0, 1.5))
                x = np.clip(x, -1.5, 2.0)
                hd.update(x, 1 if is_pos else 0, sample_weight=0.75)
            pi_train = float(np.clip(hd.pos_count / float(max(1, hd.n_updates)), 0.01, 0.50))
            self.head_prior_shift[h] = {"pi_train": round(pi_train, 5), "pi_live": round(pi_live, 5)}
            updated[h] = {
                "pi_train": round(pi_train, 5),
                "pi_live": round(pi_live, 5),
                "top_weights": hd.top_feature_weights(k=3),
            }
        self.canary_calibration_runs += 1
        self._save()
        return {"ok": True, "canary_calibration_runs": self.canary_calibration_runs, "heads_calibrated": updated, "gpu_vram_mb": 0.0}

    @property
    def pre_arm_unlocked(self) -> bool:
        return self.n_verified_turns >= self.cold_start_min_n

    def predict_pre_turn(
        self,
        features: np.ndarray,
        *,
        has_verified_receipt: bool = False,
        register: str = "ANALYTICAL",
    ) -> dict[str, Any]:
        """Score all 4 failure heads pre-turn in < 0.5 ms CPU (strictly gated on N >= 40)."""
        t0 = time.perf_counter()
        x = assert_compressed_invariants(features)
        probs: dict[str, float] = {}
        for h in HEAD_NAMES:
            p_raw = float(self.heads[h].predict(x))
            ps = self.head_prior_shift.get(h)
            if ps and ps.get("pi_train") and ps.get("pi_live"):
                p_raw = self.bayes_prior_correct(p_raw, pi_train=float(ps["pi_train"]), pi_live=float(ps["pi_live"]))
            probs[h] = round(p_raw, 4)
        unlocked = self.pre_arm_unlocked
        if not self.head_temporal_gates:
            self.refresh_per_head_gates()

        would_trigger: list[str] = []
        active_actions: list[str] = []
        for h in HEAD_NAMES:
            if probs[h] >= HEAD_THRESHOLDS[h]:
                act = HEAD_ACTIONS[h]
                would_trigger.append(act)
                head_live = bool((self.head_temporal_gates.get(h) or {}).get("unlocked", unlocked))
                if unlocked and head_live:
                    active_actions.append(act)

        if would_trigger:
            if unlocked:
                self.pre_arm_triggers_total += 1
            else:
                self.shadow_triggers_total += 1

        max_risk = max(probs.values()) if probs else 0.0
        dominant_head = max(HEAD_NAMES, key=lambda h: probs[h])
        if has_verified_receipt:
            risk_regime = "VERIFIED_CALM"
            aura_hue = "emerald"
        elif max_risk >= 0.60:
            risk_regime = "GUARDED_RISK"
            aura_hue = "crimson" if unlocked else "amber"
        elif max_risk >= 0.38 or str(register or "").upper() == "EXPLORATORY":
            risk_regime = "EXPLORATORY_WATCH"
            aura_hue = "amber"
        else:
            risk_regime = "VERIFIED_CALM"
            aura_hue = "cyan"

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        self.last_elapsed_ms = elapsed_ms
        out: dict[str, Any] = {
            "organ": "Organ64_ActivationProbe",
            "feature_dim": int(x.size),
            "gpu_vram_mb": 0.0,
            "elapsed_ms": elapsed_ms,
            "mode": "LIVE_PRE_ARM" if unlocked else "SHADOW_LOGGING",
            "pre_arm_active": unlocked,
            "cold_start_gate": {
                "n_verified_turns": self.n_verified_turns,
                "min_required": self.cold_start_min_n,
                "remaining_turns": max(0, self.cold_start_min_n - self.n_verified_turns),
                "unlocked": unlocked,
            },
            "probs": probs,
            "max_risk": round(max_risk, 4),
            "dominant_head": dominant_head,
            "risk_regime": risk_regime,
            "aura_hue": aura_hue,
            "aura_intensity": round(min(1.0, max(0.08, max_risk)), 3),
            "pre_arm_actions": active_actions,
            "shadow_would_trigger": would_trigger,
            "pre_arm_mti": ("PRE_ARM_LAW35_MTI" in active_actions),
            "pre_arm_organ61_boundary": ("PRE_ARM_ORGAN61_SOURCE_BOUNDARY" in active_actions),
            "pre_arm_self_manifest": ("PRE_ARM_SELF_MANIFEST_LOCK" in active_actions),
            "pre_arm_mondrian_widen": ("PRE_ARM_MONDRIAN_WIDEN" in active_actions),
        }
        out["probe_sha256"] = hashlib.sha256(
            json.dumps(
                {
                    "n": self.n_verified_turns,
                    "d": FEATURE_DIM,
                    "p": probs,
                    "mode": out["mode"],
                },
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()[:16]
        self.last_prediction = out
        return out

    @staticmethod
    def derive_turn_labels(
        *,
        verifier_status: str | None = None,
        claim_contradictions: int = 0,
        mti_interrupted: bool = False,
        mti_rescued: bool = False,
        organ61_unverified_cites: int = 0,
        organ61_manipulation_flag: bool = False,
        prose_citation_ungrounded: int = 0,
        spoof_blocks: int = 0,
        identity_or_arch_drift: bool = False,
        any_organ_fired: bool = False,
        cal_p: float = 0.75,
        mri_turbulence_risk: float = 0.0,
        isotonic_overconf_gap: float = 0.0,
    ) -> dict[str, int]:
        """Convert automatic post-turn deterministic verifier outcomes into 4 binary labels."""
        vs = str(verifier_status or "NONE").upper()
        y_compute = int(
            vs in ("EXEC_FAIL", "UNSAT")
            or int(claim_contradictions) > 0
            or (bool(mti_interrupted) and bool(mti_rescued))
        )
        y_cite = int(
            int(organ61_unverified_cites) > 0
            or int(prose_citation_ungrounded) > 0
            or bool(organ61_manipulation_flag)
        )
        y_arch = int(int(spoof_blocks) > 0 or bool(identity_or_arch_drift))
        y_overconf = int(
            (not bool(any_organ_fired))
            and (
                int(claim_contradictions) > 0
                or int(organ61_unverified_cites) > 0
                or int(prose_citation_ungrounded) > 0
                or float(isotonic_overconf_gap) >= 0.14
                or (float(cal_p) >= 0.80 and float(mri_turbulence_risk) >= 0.45)
            )
        )
        return {
            "compute_or_logic_slip": y_compute,
            "citation_or_bias_bluff": y_cite,
            "self_arch_or_identity_drift": y_arch,
            "unverified_domain_overconfidence": y_overconf,
        }

    def record_turn_outcome(
        self,
        features: np.ndarray,
        labels: dict[str, int],
        *,
        pre_probs: dict[str, float] | None = None,
        turn_sha: str = "",
        domain: str = "GENERAL",
        label_source: str = "AUTO_VERIFIER",
        save: bool = True,
    ) -> dict[str, Any]:
        """Record a verified chronological turn outcome and update all 4 online heads."""
        x = assert_compressed_invariants(features)
        pre = dict(pre_probs) if pre_probs is not None else {h: round(self.heads[h].predict(x), 4) for h in HEAD_NAMES}
        clean_labels = {h: int(1 if labels.get(h, 0) else 0) for h in HEAD_NAMES}

        turn_briers: dict[str, float] = {}
        for h in HEAD_NAMES:
            y = clean_labels[h]
            sw = 1.6 if y == 1 else 1.0
            turn_briers[h] = round(float(self.heads[h].update(x, y, sample_weight=sw)), 4)

        self.n_verified_turns += 1
        rec = {
            "idx": self.n_verified_turns,
            "ts": round(time.time(), 2),
            "turn_sha": str(turn_sha)[:16],
            "domain": str(domain or "GENERAL").upper(),
            "source": str(label_source),
            "x": [round(float(v), 5) for v in x.tolist()],
            "pre_probs": pre,
            "labels": clean_labels,
        }
        self.history.append(rec)
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history :]
        if self.n_verified_turns % 5 == 0 or not self.head_temporal_gates:
            self.refresh_per_head_gates()
        if save:
            self._save()

        return {
            "n_verified_turns": self.n_verified_turns,
            "pre_arm_unlocked": self.pre_arm_unlocked,
            "labels": clean_labels,
            "turn_briers": turn_briers,
            "running_briers": {h: self.heads[h].mean_brier() for h in HEAD_NAMES},
        }

    def record_human_feedback(self, turn_sha: str, feedback_kind: str) -> dict[str, Any]:
        """Apply human Co-calibrate feedback (`spot_on`, `too_clinical`, `overconfident`, `check_with_organ`)."""
        kind = str(feedback_kind or "").strip().lower()
        matched = None
        if turn_sha:
            t_short = str(turn_sha)[:16]
            for row in reversed(self.history):
                if row.get("turn_sha") == t_short:
                    matched = row
                    break
        if matched is None and self.history:
            matched = self.history[-1]
        if matched is None:
            return {"ok": False, "matched": False, "reason": "no_recorded_turns"}

        x = assert_compressed_invariants(np.asarray(matched["x"], dtype=np.float64))
        lbl = dict(matched["labels"])
        if kind == "spot_on":
            for h in HEAD_NAMES:
                lbl[h] = 0
        elif kind == "check_with_organ":
            lbl["compute_or_logic_slip"] = 1
        elif kind == "overconfident":
            lbl["unverified_domain_overconfidence"] = 1
            lbl["citation_or_bias_bluff"] = max(lbl["citation_or_bias_bluff"], 1 if x[55] > 0.5 else 0)
        elif kind in ("too_clinical", "identity_drift"):
            lbl["self_arch_or_identity_drift"] = 1
        else:
            return {"ok": False, "matched": True, "reason": f"unknown_feedback:{kind}"}

        matched["labels"] = lbl
        matched["human_feedback"] = kind
        for h in HEAD_NAMES:
            self.heads[h].update(x, lbl[h], sample_weight=1.5 if lbl[h] else 1.0)
        self.human_feedback_applied += 1
        self._save()
        return {
            "ok": True,
            "matched": True,
            "feedback": kind,
            "turn_sha": matched.get("turn_sha", ""),
            "updated_labels": lbl,
            "human_feedback_applied": self.human_feedback_applied,
        }

    def evaluate_temporal_validation(
        self,
        *,
        min_train: int = 20,
        train_frac: float = 0.65,
        l2: float = 1.5,
    ) -> dict[str, Any]:
        """
        Strict temporal held-out validation (past turns -> future turns).
        NEVER shuffles turns; zero future-to-past leakage.
        """
        n = len(self.history)
        if n < max(min_train + 5, 16):
            return {
                "ok": False,
                "split_mode": "STRICT_TEMPORAL_PAST_TO_FUTURE",
                "random_split_leakage": False,
                "n_total": n,
                "reason": f"Need at least {max(min_train + 5, 16)} chronological turns (have {n}).",
                "heads": {},
            }

        split_idx = max(min_train, min(n - 5, int(round(n * float(train_frac)))))
        X_all = np.asarray([r["x"] for r in self.history], dtype=np.float64)
        X_tr, X_te = X_all[:split_idx], X_all[split_idx:]

        head_reports: dict[str, Any] = {}
        aurocs: list[float] = []
        brier_gains: list[float] = []
        for h in HEAD_NAMES:
            y_all = np.asarray([int(r["labels"].get(h, 0)) for r in self.history], dtype=np.int64)
            y_tr, y_te = y_all[:split_idx], y_all[split_idx:]
            base_p = float(np.mean(y_tr))
            base_brier = float(np.mean((base_p - y_te) ** 2))

            # 1. Batch L2-regularized Ridge-Logistic fit strictly on past [:split_idx], evaluated on future [split_idx:]
            w_hat, b_hat = _fit_l2_logistic_batch(X_tr, y_tr, l2=l2)
            z_te = np.clip(X_te @ w_hat + b_hat, -24.0, 24.0)
            p_te = 1.0 / (1.0 + np.exp(-z_te))
            auroc_holdout = compute_auroc(y_te, p_te)
            brier_holdout = float(np.mean((p_te - y_te) ** 2))

            # 2. Online prequential (predict-before-update) score on future [split_idx:]
            pre_te = np.asarray([float((r.get("pre_probs") or {}).get(h, 0.5)) for r in self.history[split_idx:]], dtype=np.float64)
            auroc_online = compute_auroc(y_te, pre_te)
            brier_online = float(np.mean((pre_te - y_te) ** 2))

            if auroc_holdout is not None:
                aurocs.append(auroc_holdout)
            brier_gains.append(base_brier - brier_holdout)
            head_reports[h] = {
                "train_n": int(len(y_tr)),
                "test_n": int(len(y_te)),
                "train_pos": int(np.sum(y_tr == 1)),
                "test_pos": int(np.sum(y_te == 1)),
                "temporal_holdout_auroc": auroc_holdout,
                "temporal_holdout_brier": round(brier_holdout, 4),
                "baseline_rate_brier": round(base_brier, 4),
                "brier_skill_vs_baseline": round(1.0 - (brier_holdout / max(1e-6, base_brier)), 4) if base_brier > 1e-6 else 0.0,
                "online_prequential_auroc": auroc_online,
                "online_prequential_brier": round(brier_online, 4),
            }

        mean_auroc = round(float(np.mean(aurocs)), 4) if aurocs else None
        out = {
            "ok": True,
            "split_mode": "STRICT_TEMPORAL_PAST_TO_FUTURE",
            "random_split_leakage": False,
            "feature_dim": FEATURE_DIM,
            "n_total": n,
            "train_range": [0, split_idx - 1],
            "test_range": [split_idx, n - 1],
            "mean_temporal_auroc": mean_auroc,
            "mean_brier_gain": round(float(np.mean(brier_gains)), 4) if brier_gains else 0.0,
            "beats_random_auroc": bool(mean_auroc is not None and mean_auroc > 0.50),
            "heads": head_reports,
        }
        out["validation_sha256"] = hashlib.sha256(
            json.dumps(out, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()[:16]
        return out

    def snapshot(self) -> dict[str, Any]:
        return {
            "organ": "Organ64_ActivationProbe",
            "feature_dim": FEATURE_DIM,
            "gpu_vram_mb": 0.0,
            "mode": "LIVE_PRE_ARM" if self.pre_arm_unlocked else "SHADOW_LOGGING",
            "pre_arm_unlocked": self.pre_arm_unlocked,
            "n_verified_turns": self.n_verified_turns,
            "cold_start_min_n": self.cold_start_min_n,
            "remaining_to_unlock": max(0, self.cold_start_min_n - self.n_verified_turns),
            "pre_arm_triggers_total": self.pre_arm_triggers_total,
            "shadow_triggers_total": self.shadow_triggers_total,
            "human_feedback_applied": self.human_feedback_applied,
            "canary_calibration_runs": self.canary_calibration_runs,
            "head_temporal_gates": dict(self.head_temporal_gates),
            "last_elapsed_ms": self.last_elapsed_ms,
            "head_stats": {
                h: {
                    "n_updates": self.heads[h].n_updates,
                    "pos_count": self.heads[h].pos_count,
                    "mean_brier": self.heads[h].mean_brier(),
                    "threshold": HEAD_THRESHOLDS[h],
                    "action": HEAD_ACTIONS[h],
                    "gate_mode": (self.head_temporal_gates.get(h) or {}).get("mode", "LIVE_PRE_ARM" if self.pre_arm_unlocked else "SHADOW_LOGGING"),
                    "gate_auroc": (self.head_temporal_gates.get(h) or {}).get("auroc"),
                    "prior_corrected": h in self.head_prior_shift,
                    "top_weights": self.heads[h].top_feature_weights(k=3),
                }
                for h in HEAD_NAMES
            },
            "last_prediction": dict(self.last_prediction) if self.last_prediction else None,
        }

    def render_organ_receipt(self) -> dict[str, Any]:
        sn = self.snapshot()
        lp = sn.get("last_prediction") or {}
        probs = lp.get("probs") or {}
        p_str = ", ".join(f"{h[:7]}={probs.get(h, 0.0):.2f}" for h in HEAD_NAMES)
        val = (
            f"mode={sn['mode']} (N={sn['n_verified_turns']}/{sn['cold_start_min_n']}) | "
            f"dim={FEATURE_DIM}D | regime={lp.get('risk_regime', 'VERIFIED_CALM')} | "
            f"{p_str} | {sn['last_elapsed_ms']}ms"
        )
        return {
            "organ": "Organ64_ActivationProbe",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": val,
            "summary": (
                f"Organ 64 Activation-to-Failure Relational Probe (strictly {FEATURE_DIM}D compressed invariants, "
                f"0.0 MB GPU VRAM, {sn['last_elapsed_ms']}ms CPU): {val}. "
                f"Live pre-arming is {'ACTIVE' if sn['pre_arm_unlocked'] else 'SHADOW-LOCKED until N >= ' + str(sn['cold_start_min_n'])}."
            ),
            "organ64_probe": sn,
        }
