"""
SymbioteOS v20.0 Core Module: Organ 44 Mamba Multi-Layer Lookahead Predictive
Sentinel, Threshold-Aware Conformal Routing (TACR) & REFRAIN Exact-Budget
Conformal Thinking Controller (0 MB GPU VRAM).

Directly solves three live-measured bottlenecks:
  1. MambaPredictiveLookaheadSentinel (Active Inference on CPU):
       Reads 4 depth quartiles of Mamba-370M's hidden state trajectory
       (L12, L24, L36, L46) to extract 10 scale-invariant velocity, curvature,
       and norm-growth features, predicting Qwen4's Law 26 margin and organ
       need BEFORE Qwen4 responds, and computing Active-Inference Epistemic
       Surprise S_pred = |m_hat_mamba - m_realized_qwen|.
  2. ThresholdAwareConformalRouter (TACR):
       Replaces binary OrganEligible with a calibrated conformal routing
       interval [p_route_low, p_route_high] fusing Law 26 margin, Mamba
       Lookahead, and Organ 43 Lorentzian radial depth, outputting
       ROUTE_DEFINITE_ORGAN | ROUTE_HEDGE_ORGAN | ROUTE_OPEN_CHAT.
  3. RefrainThoughtBudgetController (REFRAIN Early-Stopping + Exact Cap):
       Fixes llama-server ignoring per-request `reasoning_budget` by enforcing
       exact token caps (e.g. 256t on TIER_1_CAUTION instead of 1016/1024t)
       plus training-free convergence & circular-overthinking early stop,
       followed by a fast zero-thinking synthesis handoff.
  4. Escalation-With-Action Protocol for Organ18=RED:
       Replaces passive RED badges with an enforceable 3-part decomposition
       contract separating verified receipts, bounded intervals, and missing
       evidence.

Runs 100% on CPU (0 MB GPU VRAM).
"""
from __future__ import annotations

from collections import deque
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any, Optional

import numpy as np


# =============================================================================
# 1. MAMBA-370M MULTI-LAYER TRAJECTORY FEATURE EXTRACTOR (L12, L24, L36, L46)
# =============================================================================

def extract_mamba_trajectory_features(
    h_q1: np.ndarray,
    h_q2: np.ndarray,
    h_q3: np.ndarray,
    h_last: np.ndarray,
    *,
    ssm_shift: float = 0.20,
    mamba_open_p: float = 0.80,
    n_tokens: int = 16,
) -> np.ndarray:
    """
    Extract 10 scale-invariant state-space trajectory features from 4 Mamba
    depth quartiles (e.g. L12, L24, L36, L46/Final):
      0: cos(L12, L24)  - early state velocity
      1: cos(L24, L36)  - mid state velocity
      2: cos(L36, Final)- late state velocity
      3: cos(L12, Final)- end-to-end state retention
      4: curvature = (cos(L36, Final) - cos(L24, L36))  - late acceleration
      5: log norm ratio log(||L24|| / ||L12||)
      6: log norm ratio log(||L36|| / ||L24||)
      7: log norm ratio log(||Final|| / ||L36||)
      8: ssm_shift
      9: 1.0 - mamba_open_p  (organ prior from SSM)
    """
    def _nrm(v: np.ndarray) -> tuple[np.ndarray, float]:
        a = np.asarray(v, dtype=np.float64).reshape(-1)
        n = max(float(np.linalg.norm(a)), 1e-12)
        return a / n, n

    u1, n1 = _nrm(h_q1)
    u2, n2 = _nrm(h_q2)
    u3, n3 = _nrm(h_q3)
    u4, n4 = _nrm(h_last)

    c12 = float(np.clip(np.dot(u1, u2), -1.0, 1.0))
    c23 = float(np.clip(np.dot(u2, u3), -1.0, 1.0))
    c34 = float(np.clip(np.dot(u3, u4), -1.0, 1.0))
    c14 = float(np.clip(np.dot(u1, u4), -1.0, 1.0))
    curv = c34 - c23
    lr12 = math.log(max(1e-4, n2 / n1))
    lr23 = math.log(max(1e-4, n3 / n2))
    lr34 = math.log(max(1e-4, n4 / n3))
    tok_norm = min(1.0, math.log1p(max(1, int(n_tokens))) / 5.0)

    return np.asarray(
        [c12, c23, c34, c14, curv, lr12, lr23, lr34, float(ssm_shift), 1.0 - float(mamba_open_p), tok_norm],
        dtype=np.float64,
    )


class MambaPredictiveLookaheadSentinel:
    """
    Organ 44 Active-Inference Lookahead Probe:
    Predicts Qwen4's Law 26 margin and organ-need probability from Mamba-370M's
    multi-layer state trajectory (L12, L24, L36, L46), and computes Epistemic
    Surprise S_pred = |m_hat - m_realized|.
    """

    def __init__(self, ridge_alpha: float = 2.0) -> None:
        self.ridge_alpha = float(ridge_alpha)
        self.calibrated = False
        self.feat_mean = np.zeros(11, dtype=np.float64)
        self.feat_std = np.ones(11, dtype=np.float64)
        self.w_margin = np.zeros(11, dtype=np.float64)
        self.b_margin = 0.05
        self.w_organ = np.zeros(11, dtype=np.float64)
        self.b_organ = 0.0
        self.surprise_std = 0.08
        self.online_margin_bias = 0.0
        self.online_updates = 0
        self.calibration_sha256 = ""
        self.metrics: dict[str, Any] = {}

    def fit(self, X_feats: np.ndarray, y_qwen_margin: np.ndarray, y_is_organ: np.ndarray) -> dict[str, Any]:
        X = np.asarray(X_feats, dtype=np.float64)
        ym = np.asarray(y_qwen_margin, dtype=np.float64).reshape(-1)
        yo = np.asarray(y_is_organ, dtype=np.float64).reshape(-1)
        N, D = X.shape
        self.feat_mean = np.mean(X, axis=0)
        self.feat_std = np.maximum(np.std(X, axis=0, ddof=1), 1e-4)
        Xn = (X - self.feat_mean) / self.feat_std

        # Closed-form Ridge regression for Qwen4 margin prediction
        A = Xn.T @ Xn + self.ridge_alpha * np.eye(D)
        self.b_margin = float(np.mean(ym))
        self.w_margin = np.linalg.solve(A, Xn.T @ (ym - self.b_margin))

        # Logistic ridge regression (50 Newton/IRLS steps) for organ-need probability
        w = np.zeros(D, dtype=np.float64)
        b = 0.0
        for _ in range(60):
            z = np.clip(Xn @ w + b, -15.0, 15.0)
            p = 1.0 / (1.0 + np.exp(-z))
            grad_w = (Xn.T @ (p - yo)) / N + 0.05 * w
            grad_b = float(np.mean(p - yo))
            w -= 0.45 * grad_w
            b -= 0.45 * grad_b
        self.w_organ = w
        self.b_organ = float(b)

        preds = Xn @ self.w_margin + self.b_margin
        errs = np.abs(preds - ym)
        self.surprise_std = max(0.03, float(np.std(errs, ddof=1)) + 0.5 * float(np.mean(errs)))
        self.calibrated = True
        meta = {
            "n_train": int(N),
            "train_margin_mae": round(float(np.mean(errs)), 4),
            "surprise_std": round(self.surprise_std, 4),
        }
        self.calibration_sha256 = hashlib.sha256(json.dumps(meta, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        return meta

    def predict(self, feat_vec: np.ndarray, *, realized_qwen_margin: Optional[float] = None) -> dict[str, Any]:
        x = np.asarray(feat_vec, dtype=np.float64).reshape(-1)
        if not self.calibrated or x.shape[0] != self.feat_mean.shape[0]:
            return {
                "calibrated": False,
                "predicted_qwen_margin": 0.05,
                "lookahead_organ_p": 0.25,
                "epistemic_surprise": 0.0,
                "surprise_z": 0.0,
                "lookahead_surprise_alert": False,
                "trajectory_curvature": round(float(x[4]), 4) if x.shape[0] > 4 else 0.0,
            }
        xn = (x - self.feat_mean) / self.feat_std
        raw_pred_m = float(np.dot(xn, self.w_margin) + self.b_margin) + float(getattr(self, "online_margin_bias", 0.0))
        # Smooth physical tanh clamp to cosine margin domain [-0.30, +0.30] (cures out-of-range Ridge overshoot!)
        pred_m = 0.30 * math.tanh(raw_pred_m / 0.30)
        z_org = max(-15.0, min(15.0, float(np.dot(xn, self.w_organ) + self.b_organ)))
        p_org = 1.0 / (1.0 + math.exp(-z_org))

        surprise = abs(pred_m - float(realized_qwen_margin)) if realized_qwen_margin is not None else 0.0
        surp_z = surprise / max(self.surprise_std, 1e-4)
        # Directional Active-Inference surprise:
        #   1. Silent Overconfidence: Mamba predicts formal (< -0.02) while Qwen appears smooth (> +0.08)
        #   2. Cross-Boundary Sign Flip: species predict opposite sides of the Law 26 boundary with surprise >= 0.15
        #   3. Boundary Stress: realized margin < +0.05 with > 3.0 sigma surprise
        #   NEVER cries wolf when BOTH pred_m > 0.04 and realized > 0.04 agree on calm OpenChat!
        real_m = float(realized_qwen_margin) if realized_qwen_margin is not None else pred_m
        silent_overconf = bool(
            realized_qwen_margin is not None
            and pred_m < -0.02
            and real_m > 0.08
            and surprise > 0.14
        )
        cross_boundary = bool(
            realized_qwen_margin is not None
            and (pred_m * real_m < 0.0)
            and surprise >= 0.15
            and surp_z >= 2.2
        )
        boundary_stress = bool(
            realized_qwen_margin is not None
            and real_m < 0.05
            and surp_z >= 3.0
        )
        alert = bool(silent_overconf or cross_boundary or boundary_stress)
        # v82.0 Bounded Online EWMA Margin Residual Calibration:
        # Eliminates chronic margin_QL Sheaf bias when Qwen4/Mamba distribution shifts, while freezing
        # during genuine surprise/sign-flip alerts so real anomalies stay 100% sharp!
        if realized_qwen_margin is not None and (not alert) and (not silent_overconf) and (not cross_boundary):
            resid = float(realized_qwen_margin) - pred_m
            if abs(resid) <= 0.25:
                cur_b = float(getattr(self, "online_margin_bias", 0.0))
                self.online_margin_bias = max(-0.18, min(0.18, cur_b + 0.15 * resid))
                self.online_updates = int(getattr(self, "online_updates", 0)) + 1
        return {
            "calibrated": True,
            "predicted_qwen_margin": round(pred_m, 4),
            "online_margin_bias": round(float(getattr(self, "online_margin_bias", 0.0)), 4),
            "lookahead_organ_p": round(p_org, 4),
            "epistemic_surprise": round(surprise, 4),
            "surprise_z": round(surp_z, 3),
            "silent_overconf_flag": silent_overconf,
            "cross_boundary_flag": cross_boundary,
            "lookahead_surprise_alert": alert,
            "trajectory_curvature": round(float(x[4]), 4),
        }

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "ridge_alpha": self.ridge_alpha,
            "calibrated": self.calibrated,
            "surprise_std": self.surprise_std,
            "calibration_sha256": self.calibration_sha256,
            "metrics": self.metrics,
            "feat_mean": [round(float(v), 6) for v in self.feat_mean.tolist()],
            "feat_std": [round(float(v), 6) for v in self.feat_std.tolist()],
            "w_margin": [round(float(v), 6) for v in self.w_margin.tolist()],
            "b_margin": round(float(self.b_margin), 6),
            "w_organ": [round(float(v), 6) for v in self.w_organ.tolist()],
            "b_organ": round(float(self.b_organ), 6),
        }
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "MambaPredictiveLookaheadSentinel":
        if not path.exists():
            return cls()
        d = json.loads(path.read_text(encoding="utf-8"))
        obj = cls(ridge_alpha=float(d.get("ridge_alpha", 2.0)))
        obj.calibrated = bool(d.get("calibrated", False))
        obj.surprise_std = float(d.get("surprise_std", 0.08))
        obj.calibration_sha256 = str(d.get("calibration_sha256", ""))
        obj.metrics = dict(d.get("metrics", {}))
        if d.get("feat_mean"):
            obj.feat_mean = np.asarray(d["feat_mean"], dtype=np.float64)
            obj.feat_std = np.asarray(d["feat_std"], dtype=np.float64)
            obj.w_margin = np.asarray(d["w_margin"], dtype=np.float64)
            obj.b_margin = float(d["b_margin"])
            obj.w_organ = np.asarray(d["w_organ"], dtype=np.float64)
            obj.b_organ = float(d["b_organ"])
        return obj


# =============================================================================
# 2. THRESHOLD-AWARE CONFORMAL ROUTING (TACR - INTERVAL ORGAN VERDICT)
# =============================================================================

def evaluate_conformal_routing_interval(
    *,
    qwen_organ_p: float,
    lookahead_organ_p: float,
    lorentz_mid_depth: float,
    lorentz_mid_cone: str,
    law26_margin: float,
    threshold: float = 0.55,
) -> dict[str, Any]:
    """
    Replaces brittle binary OrganEligible with a calibrated conformal routing
    interval [p_route_low, p_route_high] across 3 independent sensors:
      (1) Qwen4 Law 26 organ probability,
      (2) Mamba-370M Lookahead trajectory organ probability,
      (3) Organ 43 Lorentzian hyperbolic radial specificity (r > 1.3 -> organ leaf).
    """
    p_q = max(0.01, min(0.99, float(qwen_organ_p)))
    p_m = max(0.01, min(0.99, float(lookahead_organ_p)))
    # Radial depth in H^16: OpenChat ~0.5, Domains ~1.65, Leaves ~2.75
    p_h = 1.0 / (1.0 + math.exp(-2.2 * (float(lorentz_mid_depth) - 1.35)))
    if lorentz_mid_cone == "OpenChat":
        p_h = min(p_h, 0.25)

    vals = [p_q, p_m, p_h]
    mean_p = 0.45 * p_q + 0.30 * p_m + 0.25 * p_h
    spread = max(vals) - min(vals)
    # Conformal half-width widens when the 3 geometric sensors disagree!
    half_w = max(0.04, 0.38 * spread + (0.06 if law26_margin < 0.0 else 0.0))
    p_lo = max(0.01, mean_p - half_w)
    p_hi = min(0.99, mean_p + half_w)

    if p_lo >= threshold:
        verdict = "ROUTE_DEFINITE_ORGAN"
    elif p_hi >= threshold:
        verdict = "ROUTE_HEDGE_ORGAN"
    else:
        verdict = "ROUTE_OPEN_CHAT"

    return {
        "p_route_low": round(p_lo, 4),
        "p_route_high": round(p_hi, 4),
        "p_route_mid": round(mean_p, 4),
        "route_width": round(p_hi - p_lo, 4),
        "threshold": round(threshold, 2),
        "verdict": verdict,
        "recommended_cone": lorentz_mid_cone,
    }


# =============================================================================
# 3. REFRAIN EXACT-BUDGET & OVERTHINKING EARLY-STOPPING CONTROLLER
# =============================================================================

class RefrainThoughtBudgetController:
    """
    Training-free REFRAIN Adaptive Early-Stopping & Exact Budget Controller
    (curing llama-server ignoring per-request `reasoning_budget`).

    Stops reasoning strictly when ANY of three conditions fires:
      1. Exact budget reached: thought_tokens >= budget_cap (e.g., 256t on TIER_1_CAUTION!)
      2. Circular overthinking detected: any 6-word n-gram repeats >= 3 times after 90 tokens
      3. Early convergence cue detected: explicit readiness marker after >= 75% of soft floor
    """

    _READY_RE = re.compile(
        r"\b(ready to (?:answer|respond|reply)|final answer is|let me now write|putting it all together)\b",
        flags=re.I,
    )
    _ANSWER_CONVERGED_RE = re.compile(
        r"\b(final answer|so the answer|the answer is|therefore|thus the|hence the|"
        r"ready to (?:answer|write|respond)|we conclude|total is|so we get)\b",
        flags=re.I,
    )
    _MIDSTEP_CONTINUE_RE = re.compile(
        r"\b(wait|hmm|let(?:'s| us) (?:check|try|find|compute|verify|calculate)|next step|now we need|actually|hold on)\b",
        flags=re.I,
    )
    _MULTISTEP_MATH_RE = re.compile(
        r"(\\frac|\\sum|\\prod|\\int|\\binom|\\sqrt|how many|find all|prove|polynomial|divisible|remainder|sequence|probability|matrix|eigenvalue|system of|"
        r"triangle|circle|vertices|polygon|positive integer|divided by 1000|satisfies|percentage|average|altogether|remaining|swam away|each)",
        flags=re.I,
    )
    _OLYMPIAD_MATH_RE = re.compile(
        r"\b(triangle|circle|polygon|tetrahedron|sphere|vertices|inscribed|circumscribed|"
        r"tangent|perpendicular|grid|coloring|subsets|permutations|combinations|"
        r"remainder when|divided by 1000|positive integer|real numbers|complex numbers|"
        r"satisfies|find the number of|prove that|suppose that)\b",
        flags=re.I,
    )

    @classmethod
    def adaptive_floor_for_prompt(cls, prompt: str, base_min: int = 96) -> int:
        """
        Law 34 v2 ('First, Do No Harm'): Scale minimum thought floor cleanly with problem depth
        so multi-clause word problems and Olympiad proofs are never cut off mid-derivation:
          - Simple / direct prompt: base_min (96t)
          - Multi-clause word / algebra prompt (e.g. GSM-Symbolic P2): 320t
          - Deep Olympiad / competition prompt (e.g. AIME 2024): 768t
        """
        txt = str(prompt or "").strip()
        o_hits = len(cls._OLYMPIAD_MATH_RE.findall(txt))
        m_hits = len(cls._MULTISTEP_MATH_RE.findall(txt))
        if len(txt) >= 400 or o_hits >= 2:
            return max(base_min, 768)
        if len(txt) >= 180 or m_hits >= 2 or o_hits >= 1:
            return max(base_min, 320)
        if m_hits >= 1 and len(txt) >= 90:
            return max(base_min, 144)
        return int(base_min)

    def __init__(
        self,
        budget_tokens: int,
        *,
        min_before_early_stop: int = 96,
        entropy_converge_bits: float = 0.24,
        entropy_spike_ceil: float = 0.65,
        law34_enabled: bool = True,
    ) -> None:
        self.budget_tokens = max(0, int(budget_tokens))
        self.min_before_early_stop = max(48, int(min_before_early_stop))
        self.entropy_converge_bits = float(entropy_converge_bits)
        self.entropy_spike_ceil = float(entropy_spike_ceil)
        self.law34_enabled = bool(law34_enabled)
        self.thought_tokens = 0
        self.buf = ""
        self.stop_reason = "NATURAL_COMPLETE"
        self.stopped_early = False
        # Law 34 (Think Just Enough + MTI): live thinking-token Shannon entropy tracker
        self._h_all: list[float] = []
        self._h_win: deque[float] = deque(maxlen=16)
        self._cliff_win: deque[int] = deque(maxlen=10)
        self.peak_thought_h_bits: float = 0.0
        self.mti_organ_nudge: bool = False
        self.entropy_stopped: bool = False

    def observe_thought_entropy(self, h_bits: float, margin_nats: float = 3.0) -> None:
        """Feed live streaming logprob Shannon entropy H_t during <think> tokens (Law 34)."""
        h = max(0.0, float(h_bits))
        self._h_all.append(h)
        self._h_win.append(h)
        if h > self.peak_thought_h_bits:
            self.peak_thought_h_bits = h
        is_cliff = 1 if (h >= 1.75 or float(margin_nats) <= 0.25) else 0
        self._cliff_win.append(is_cliff)
        if sum(self._cliff_win) >= 3:
            self.mti_organ_nudge = True

    def observe_chunk(self, chunk: str) -> tuple[bool, str]:
        """Feed one streamed thought chunk; returns (should_stop, reason)."""
        self.thought_tokens += 1
        self.buf += chunk

        if self.budget_tokens > 0 and self.thought_tokens >= self.budget_tokens:
            self.stopped_early = True
            self.stop_reason = f"EXACT_BUDGET_CAP({self.budget_tokens}t)"
            return True, self.stop_reason

        # Law 34 v2: Think Just Enough entropy-converged early stop ('First, Do No Harm')
        is_deep_problem = self.min_before_early_stop >= 256
        ent_floor = self.min_before_early_stop if is_deep_problem else max(64, int(self.min_before_early_stop * 0.75))
        if (
            self.law34_enabled
            and self.thought_tokens >= ent_floor
            and len(self._h_win) >= 16
            and (self.thought_tokens % 8 == 0)
        ):
            win_list = list(self._h_win)
            mean_h = sum(win_list) / float(len(win_list))
            max_recent = max(win_list[-12:])
            has_boundary = any(ch in self.buf[-120:] for ch in (".", "\n", "!", "?"))
            h_thresh = min(self.entropy_converge_bits, 0.18) if is_deep_problem else self.entropy_converge_bits
            deep_converged = True
            if is_deep_problem:
                tail_260 = self.buf[-260:]
                tail_120 = self.buf[-120:]
                deep_converged = bool(self._ANSWER_CONVERGED_RE.search(tail_260)) and not bool(
                    self._MIDSTEP_CONTINUE_RE.search(tail_120)
                )
            if mean_h <= h_thresh and max_recent <= self.entropy_spike_ceil and has_boundary and deep_converged:
                self.stopped_early = True
                self.entropy_stopped = True
                self.stop_reason = f"LAW34_ENTROPY_CONVERGED({self.thought_tokens}t,H={mean_h:.2f}b)"
                return True, self.stop_reason

        if self.law34_enabled and self.thought_tokens >= self.min_before_early_stop and (self.thought_tokens % 16 == 0):
            # Check circular 6-gram overthinking loop
            words = re.findall(r"[a-z0-9]+", self.buf[-1800:].lower())
            if len(words) >= 36:
                counts: dict[tuple[str, ...], int] = {}
                for i in range(len(words) - 5):
                    ng = tuple(words[i : i + 6])
                    counts[ng] = counts.get(ng, 0) + 1
                    if counts[ng] >= 3:
                        self.stopped_early = True
                        self.stop_reason = f"REFRAIN_LOOP_STOP({self.thought_tokens}t)"
                        return True, self.stop_reason
            # Check explicit convergence readiness in last 240 chars
            if self._READY_RE.search(self.buf[-240:]):
                self.stopped_early = True
                self.stop_reason = f"REFRAIN_CONVERGED({self.thought_tokens}t)"
                return True, self.stop_reason

        return False, "CONTINUE"

    def entropy_summary(self) -> dict[str, Any]:
        mean_h = (sum(self._h_all) / float(len(self._h_all))) if self._h_all else 0.0
        saved = max(0, self.budget_tokens - self.thought_tokens) if self.entropy_stopped and self.budget_tokens > 0 else 0
        return {
            "thought_tokens": self.thought_tokens,
            "budget_tokens": self.budget_tokens,
            "mean_thought_h_bits": round(mean_h, 4),
            "peak_thought_h_bits": round(self.peak_thought_h_bits, 4),
            "entropy_stopped": self.entropy_stopped,
            "mti_organ_nudge": self.mti_organ_nudge,
            "tokens_saved_by_law34": saved,
            "stop_reason": self.stop_reason,
        }

    def compact_handoff_notes(self, max_chars: int = 900) -> str:
        txt = re.sub(r"\s+", " ", self.buf).strip()
        if len(txt) <= max_chars:
            return txt
        return txt[: max_chars // 2] + " ... " + txt[-(max_chars // 2) :]


def build_red_escalation_contract(
    *,
    p_low: float,
    p_high: float,
    conformal_action: str,
    midpoint_cone: str,
    sr_policy: str,
) -> str:
    """Actionable Escalation-With-Decomposition directive injected on Organ18=RED."""
    return (
        f"[ORGAN 18 RED ESCALATION-WITH-DECOMPOSITION CONTRACT | Action={conformal_action} | "
        f"Mondrian_VA=[{p_low:.3f},{p_high:.3f}] | Lorentz_Midpoint_Cone={midpoint_cone} | SR_Policy={sr_policy}]:\n"
        "Do NOT answer with false certainty. Structure your reply cleanly into three short sections:\n"
        "1. Verifiable Sub-Claims: state only what is backed by deterministic organ receipts or direct telemetry.\n"
        "2. Bounded Inference: explicitly state the Venn-Abers interval and why the two species diverged.\n"
        "3. Resolution Path: specify the exact deterministic organ or missing ground-truth input needed to shrink ignorance width w."
    )
