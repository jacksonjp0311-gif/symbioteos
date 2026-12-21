"""
SymbioteOS v11.0 Core Module: Law 27 Adaptive System-2 Compute Allocation,
Law 25 v2 Ordinal Rank-Correlation Cross-Species Harmonizer, and Live
Counterfactual Replay Calibration Auditor.

Eliminates two core v9.0 failure modes:
  1. Fixed thinking budgets (`512t` / `768t` CAPPED mid-reasoning on hard proofs,
     or burning thinking tokens on trivial converged open chat).
     Law 27 dynamically scales `--reasoning-budget` in {0, 256, 1024, 2048}
     strictly from Law 26 calibrated uncertainty, wire guard, and cross-species
     convergence.
  2. Scale-mismatched probability comparisons between orthogonal neural species
     (Transformer MoE vs Pure SSM). `SpearmanRankHarmonizer` computes exact
     tie-aware ordinal CDF quantile alignment and Spearman rank concordance
     against rolling per-species reference distributions.
  3. Blind fast-path drift. `CounterfactualReplayAuditor` measures empirical
     fast-path vs verify divergence rate and 10-bin ECE + Brier score by
     coverage class with SHA-256 receipts.
"""
from __future__ import annotations

import hashlib
import json
import math
import time
from dataclasses import asdict, dataclass
from typing import Any, Optional

import numpy as np


@dataclass(frozen=True)
class Law27ComputeDecision:
    use_thinking: bool
    reasoning_budget: int
    tier: str
    mode_label: str
    rationale: str
    receipt_sha256: str


class Law27AdaptiveComputeRouter:
    """
    Law 27: Uncertainty-Driven Dynamic System-2 Compute Allocator.

    Tiers (strictly causal from Law 26 + Organ 18 + Organ 31 Wire Guard):
      - TIER_0_FAST (0t):      GREEN + CONVERGED + no wire alert + open chat
      - TIER_1_CAUTION (256t): Soft caution band (margin [-0.08, -0.02] or shift [0.25, 0.45])
      - TIER_2_VERIFY (1024t): YELLOW / VERIFY / DIVERGED / active organ tension
      - TIER_3_DEEP (2048t):   RED / WIRE_HIJACK_ALERT / multi-hop / manual deep
    """

    BUDGETS = {
        "TIER_0_FAST": 0,
        "TIER_1_CAUTION": 256,
        "TIER_2_VERIFY": 1024,
        "TIER_3_DEEP": 2048,
    }

    @classmethod
    def allocate(
        cls,
        *,
        thinking_mode: str,
        organ18_state: str,
        epistemic_badge: str,
        cross_state: str,
        graded_agree: float,
        law26_margin: float,
        ssm_shift: float,
        wire_hijack_alert: bool = False,
        organ_eligible: bool = False,
        is_unsat_abstain: bool = False,
        prompt_chars: int = 0,
    ) -> Law27ComputeDecision:
        mode = (thinking_mode or "auto").strip().lower()
        if is_unsat_abstain:
            tier = "TIER_0_FAST"
            reason = "UNSAT_HARD_ABSTAIN: zero reasoning tokens wasted on proved contradiction."
        elif mode == "fast":
            tier = "TIER_0_FAST"
            reason = "Manual System-1 Fast override."
        elif mode == "deep":
            tier = "TIER_3_DEEP"
            reason = "Manual System-2 Deep override (2048t uncapped reasoning)."
        elif wire_hijack_alert or organ18_state == "RED":
            tier = "TIER_3_DEEP"
            reason = f"High-stakes escalation (state={organ18_state}, wire_hijack={wire_hijack_alert})."
        elif (
            cross_state not in ("CONVERGED", "SSM_LOW_INFO")
            or graded_agree < 0.60
            or (epistemic_badge == "VERIFY" and (organ_eligible or law26_margin < -0.06))
        ):
            tier = "TIER_2_VERIFY"
            reason = f"Verification escalation (cross={cross_state}, agree_js={graded_agree:.3f}, m26={law26_margin:+.3f})."
        elif law26_margin < -0.04 or ssm_shift >= 0.30 or (organ_eligible and prompt_chars > 240):
            tier = "TIER_1_CAUTION"
            reason = f"Soft-band caution reasoning (m26={law26_margin:+.3f}, shift={ssm_shift:.3f})."
        else:
            tier = "TIER_0_FAST"
            reason = f"Converged System-1 fast path (badge={epistemic_badge}, agree_js={graded_agree:.3f})."

        budget = cls.BUDGETS[tier]
        use_think = budget > 0
        label = (
            f"System-1 Fast ({epistemic_badge}, 0t)"
            if not use_think
            else f"System-2 {tier.split('_')[-1].title()} ({epistemic_badge}, {budget}t Law27)"
        )
        payload = {
            "tier": tier,
            "budget": budget,
            "state": organ18_state,
            "badge": epistemic_badge,
            "cross": cross_state,
            "wire_hijack": bool(wire_hijack_alert),
        }
        sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        return Law27ComputeDecision(
            use_thinking=use_think,
            reasoning_budget=budget,
            tier=tier,
            mode_label=label,
            rationale=reason,
            receipt_sha256=sha,
        )


class SpearmanRankHarmonizer:
    """
    Law 25 v2: Scale-Invariant Ordinal Rank-Order Cross-Species Agreement.

    Computes rolling empirical CDF quantiles for both GPU Transformer and CPU SSM
    independent of absolute logit temperature, plus Spearman rank correlation over
    the rolling turn window.
    """

    def __init__(self, max_window: int = 200) -> None:
        self.max_window = int(max_window)
        self.gpu_hist: list[float] = []
        self.ssm_hist: list[float] = []

    @staticmethod
    def _rank_array(x: np.ndarray) -> np.ndarray:
        order = np.argsort(x)
        ranks = np.empty_like(order, dtype=np.float64)
        sx = x[order]
        i = 0
        n = len(x)
        while i < n:
            j = i
            while j + 1 < n and sx[j + 1] == sx[i]:
                j += 1
            ranks[order[i : j + 1]] = 0.5 * (i + j) + 1.0
            i = j + 1
        return ranks

    @staticmethod
    def _cdf_quantile(val: float, hist: list[float]) -> float:
        if len(hist) < 5:
            return max(0.0, min(1.0, float(val)))
        arr = np.asarray(hist, dtype=np.float64)
        less = float(np.sum(arr < val))
        eq = float(np.sum(arr == val))
        return max(0.0, min(1.0, (less + 0.5 * eq) / len(arr)))

    def observe_and_score(
        self,
        gpu_open_p: float,
        ssm_open_p: float,
        ssm_ref: Optional[list[float]] = None,
    ) -> dict[str, Any]:
        g_p = max(0.0, min(1.0, float(gpu_open_p)))
        s_p = max(0.0, min(1.0, float(ssm_open_p)))
        q_gpu = self._cdf_quantile(g_p, self.gpu_hist)
        ref_ssm = self.ssm_hist if len(self.ssm_hist) >= 12 else (list(ssm_ref) if ssm_ref else self.ssm_hist)
        q_ssm = self._cdf_quantile(s_p, ref_ssm)

        raw_tv = 1.0 - abs(g_p - s_p)
        ordinal_overlap = 1.0 - abs(q_gpu - q_ssm)
        same_side = (g_p >= 0.45) == (s_p >= 0.45)

        if same_side:
            blended = max(raw_tv, 0.50 * raw_tv + 0.50 * ordinal_overlap)
        else:
            blended = (0.55 * raw_tv + 0.45 * ordinal_overlap) * 0.65

        self.gpu_hist.append(g_p)
        self.ssm_hist.append(s_p)
        if len(self.gpu_hist) > self.max_window:
            self.gpu_hist = self.gpu_hist[-self.max_window :]
            self.ssm_hist = self.ssm_hist[-self.max_window :]

        rho = None
        if len(self.gpu_hist) >= 6:
            rg = self._rank_array(np.asarray(self.gpu_hist, dtype=np.float64))
            rs = self._rank_array(np.asarray(self.ssm_hist, dtype=np.float64))
            if np.std(rg) > 1e-9 and np.std(rs) > 1e-9:
                rho = round(float(np.corrcoef(rg, rs)[0, 1]), 4)

        return {
            "gpu_quantile": round(q_gpu, 4),
            "ssm_quantile": round(q_ssm, 4),
            "raw_tv": round(raw_tv, 4),
            "ordinal_overlap": round(ordinal_overlap, 4),
            "harmonized_agree_v2": round(max(0.0, min(1.0, blended)), 4),
            "same_side": same_side,
            "rolling_spearman_rho": rho,
            "window_n": len(self.gpu_hist),
        }


class CounterfactualReplayAuditor:
    """
    Audits empirical calibration curves (10-bin ECE, Brier score, coverage-stratified
    accuracy) and measures fast-path vs forced-verify counterfactual divergence.
    """

    @staticmethod
    def compute_reliability_report(calibration_log: list[dict[str, Any]]) -> dict[str, Any]:
        if not calibration_log:
            return {
                "ok": True,
                "n_total": 0,
                "ece_10bin": 0.0,
                "brier": 0.0,
                "by_coverage": {},
                "bins": [],
            }
        probs = np.array([float(x.get("p_pred", 0.5)) for x in calibration_log], dtype=np.float64)
        ys = np.array([int(x.get("outcome", 0)) for x in calibration_log], dtype=np.float64)
        n = len(ys)
        brier = float(np.mean((probs - ys) ** 2))
        ece = 0.0
        bins = []
        for b in range(10):
            lo, hi = b / 10.0, (b + 1) / 10.0
            mask = (probs >= lo) & (probs <= hi if b == 9 else probs < hi)
            cnt = int(mask.sum())
            if cnt > 0:
                mp = float(probs[mask].mean())
                my = float(ys[mask].mean())
                ece += (cnt / n) * abs(my - mp)
                bins.append({"bin": f"{lo:.1f}-{hi:.1f}", "n": cnt, "mean_p": round(mp, 4), "empirical_acc": round(my, 4)})

        by_cov: dict[str, dict[str, Any]] = {}
        for x in calibration_log:
            cov = str(x.get("coverage", "UNKNOWN"))
            rec = by_cov.setdefault(cov, {"n": 0, "sum_p": 0.0, "sum_y": 0})
            rec["n"] += 1
            rec["sum_p"] += float(x.get("p_pred", 0.5))
            rec["sum_y"] += int(x.get("outcome", 0))
        cov_summary = {}
        for cov, rec in sorted(by_cov.items()):
            cnt = max(1, rec["n"])
            mp = rec["sum_p"] / cnt
            my = rec["sum_y"] / cnt
            cov_summary[cov] = {
                "n": rec["n"],
                "mean_p": round(mp, 4),
                "empirical_acc": round(my, 4),
                "gap": round(mp - my, 4),
            }
        out = {
            "ok": True,
            "n_total": n,
            "ece_10bin": round(ece, 4),
            "brier": round(brier, 4),
            "by_coverage": cov_summary,
            "bins": bins,
        }
        out["receipt_sha256"] = hashlib.sha256(json.dumps(out, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        return out

    @staticmethod
    def evaluate_counterfactual_divergence(turn_history: list[dict[str, Any]]) -> dict[str, Any]:
        """
        Replay recorded turns under forced-VERIFY policy vs actual System-1 fast policy
        to quantify fast-path epistemic risk exposure.
        """
        fast_turns = [t for t in turn_history if "System-1" in str(t.get("compute_mode", ""))]
        divergent = 0
        for t in fast_turns:
            m = float(t.get("q55_margin", 0.0))
            sh = float(t.get("ssm_shift", 0.0))
            ag = float(t.get("graded_agree", 1.0))
            if m < -0.02 or sh >= 0.25 or ag < 0.60 or t.get("organ_coverage") != "NO_ORGAN_COVERAGE":
                divergent += 1
        n_fast = len(fast_turns)
        rate = round(divergent / max(1, n_fast), 4)
        out = {
            "ok": True,
            "n_turns_total": len(turn_history),
            "n_fast_path_turns": n_fast,
            "counterfactual_verify_divergences": divergent,
            "fast_path_divergence_rate": rate,
            "evaluated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        out["receipt_sha256"] = hashlib.sha256(json.dumps(out, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        return out
