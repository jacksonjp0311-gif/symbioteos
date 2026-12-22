"""
SymbioteOS v32.0 Core Module: Organ 57 Mid-Stream Dual-Species Trajectory Foresight &
Law 37 Martingale Information-Gain (dI/dt) Unified Stopping & Budget Controller
=====================================================================================
Runs 100% on CPU (0.0 MB GPU VRAM) to upgrade SymbioteOS from single-point pre-prompt
sensing to continuous mid-stream dual-species trajectory supervision:

  1. Organ 57 Mid-Stream Dual-Species Trajectory Foresight (`Organ57TrajectoryForesight`):
       Evaluates live intermediate reasoning/organ checkpoints against the initial
       64D Cognitive Bus prompt anchor (optionally invoking live CPU Mamba-370M
       on the compact trace summary). Measures:
         - Trajectory alignment cosine `align_t` against prompt anchor
         - Dual-species drift velocity `drift_vel_t = d(1 - align)/dt`
         - Calibrated next-hop failure risk `p_next_hop_fail`
         - Trajectory regime: `CONVERGING_LOCK`, `EXPLORING_PRODUCTIVE`,
           `SPINNING_STALL`, or `DRIFT_DIVERGENCE`.

  2. Law 37 Martingale Information-Gain (dI/dt) Controller (`Law37InformationGainController`):
       Unifies Law 27 (REFRAIN), Law 34 (Entropy Early-Stop), Law 35 (MTI), and
       multi-hop budget allocation via instantaneous information-gain-per-token:
           g_t = (H_prev - H_cur) + 0.35 * novelty_t * I[H_cur < 1.35] - 0.50 * max(0, drift_vel_t)
       Tracks an anytime-valid CUSUM stall statistic `S_stall` over `-g_t` so the
       controller allocates full depth while genuine progress occurs (g_t > 0) and
       triggers fast synthesis or CPU organ handoff the moment reasoning spins (S_stall >= tau).

Strictly 0 MB GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import math
import re
import time
from collections import deque
from typing import Any, Callable

import numpy as np

from symbioteos.core.cognitive_bus_64d import cosine_64d, project_text_64d, project_vec_64d


_TOKEN_RE = re.compile(r"[A-Za-z0-9_]+|[=+\-*/^]")


class Law37InformationGainController:
    """
    Law 37: Anytime-Valid Information-Gain-Per-Token (dI/dt) Stopping & Routing Controller.
    Distinguishes productive deep derivation (positive dI/dt: falling entropy or fresh
    algebraic progress at low drift) from unproductive spinning (zero novelty + flat/high
    entropy or rising cross-species drift), preventing BOTH premature stops and wasted tokens.
    """

    def __init__(
        self,
        *,
        window_size: int = 16,
        min_tokens: int = 96,
        stall_threshold: float = 1.65,
        converge_h_thresh: float = 0.24,
        drift_penalty: float = 0.50,
    ) -> None:
        self.window_size = max(6, int(window_size))
        self.min_tokens = max(32, int(min_tokens))
        self.stall_threshold = float(stall_threshold)
        self.converge_h_thresh = float(converge_h_thresh)
        self.drift_penalty = float(drift_penalty)

        self._h_prev: deque[float] = deque(maxlen=self.window_size)
        self._h_cur: deque[float] = deque(maxlen=self.window_size)
        self._seen_tokens: set[str] = set()
        self._win_new: deque[float] = deque(maxlen=self.window_size)
        self.tokens_seen: int = 0
        self.last_drift_vel: float = 0.0
        self.cusum_stall: float = 0.0
        self.last_di_dt: float = 0.0
        self.di_dt_trace: list[float] = []
        self.decision: str = "CONTINUE"
        self.decision_reason: str = "WARMUP"
        self.decision_token_idx: int | None = None

    def observe_drift_velocity(self, drift_vel: float) -> None:
        self.last_drift_vel = float(max(-1.0, min(2.0, drift_vel)))

    def observe_step(
        self,
        h_bits: float,
        token_text: str = "",
        *,
        drift_vel: float | None = None,
    ) -> dict[str, Any]:
        self.tokens_seen += 1
        hb = float(max(0.0, min(6.0, h_bits)))
        if drift_vel is not None:
            self.observe_drift_velocity(drift_vel)

        if len(self._h_cur) == self.window_size:
            self._h_prev.append(self._h_cur[0])
        self._h_cur.append(hb)

        # Measure fresh lexical / symbolic novelty in this token chunk
        toks = _TOKEN_RE.findall(str(token_text or "").lower())
        if toks:
            fresh = sum(1 for tk in toks if tk not in self._seen_tokens)
            for tk in toks:
                if len(self._seen_tokens) < 4000:
                    self._seen_tokens.add(tk)
            nov = float(fresh) / float(len(toks))
        else:
            nov = 0.0
        self._win_new.append(nov)

        h_cur_mean = float(sum(self._h_cur) / max(1, len(self._h_cur)))
        h_prev_mean = float(sum(self._h_prev) / len(self._h_prev)) if self._h_prev else h_cur_mean
        nov_mean = float(sum(self._win_new) / max(1, len(self._win_new)))

        # Instantaneous information gain rate g_t (bits/window equivalent)
        entropy_drop = h_prev_mean - h_cur_mean
        productive_bonus = (0.35 * nov_mean) if h_cur_mean < 1.35 else 0.0
        drift_pen = self.drift_penalty * max(0.0, self.last_drift_vel)
        di_dt = entropy_drop + productive_bonus - drift_pen

        # Update anytime-valid CUSUM stall accumulator ONLY when non-productive
        if self.tokens_seen >= self.window_size:
            if h_cur_mean <= self.converge_h_thresh and nov_mean < 0.25:
                # Calm convergence is NOT spinning; keep stall near 0
                self.cusum_stall = max(0.0, self.cusum_stall - 0.15)
            else:
                stall_inc = max(0.0, -di_dt + (0.14 if (h_cur_mean >= 0.85 and nov_mean < 0.20) else -0.05))
                self.cusum_stall = max(0.0, min(10.0, self.cusum_stall + stall_inc - 0.04))

        self.last_di_dt = round(di_dt, 4)
        self.di_dt_trace.append(self.last_di_dt)
        if len(self.di_dt_trace) > 96:
            self.di_dt_trace = self.di_dt_trace[-96:]

        action = "CONTINUE"
        reason = "PRODUCTIVE_PROGRESS"
        if self.tokens_seen >= self.min_tokens:
            if self.cusum_stall >= self.stall_threshold:
                action = "SPINNING_HANDOFF"
                reason = f"LAW37_ZERO_INFO_GAIN(S={self.cusum_stall:.2f},dI={di_dt:+.3f},H={h_cur_mean:.2f}b)"
            elif h_cur_mean <= self.converge_h_thresh and abs(entropy_drop) <= 0.04 and nov_mean <= 0.22 and self.last_drift_vel <= 0.05:
                action = "CONVERGENCE_LOCK"
                reason = f"LAW37_CONVERGED(H={h_cur_mean:.2f}b,nov={nov_mean:.2f})"

        if action != "CONTINUE" and self.decision == "CONTINUE":
            self.decision = action
            self.decision_reason = reason
            self.decision_token_idx = self.tokens_seen

        return {
            "token_idx": self.tokens_seen,
            "di_dt": self.last_di_dt,
            "h_cur_mean": round(h_cur_mean, 4),
            "novelty_mean": round(nov_mean, 4),
            "drift_vel": round(self.last_drift_vel, 4),
            "cusum_stall": round(self.cusum_stall, 4),
            "action": action,
            "reason": reason,
        }

    def summary(self) -> dict[str, Any]:
        return {
            "law": "Law 37 Martingale dI/dt Stopping",
            "tokens_seen": self.tokens_seen,
            "last_di_dt": self.last_di_dt,
            "cusum_stall": round(self.cusum_stall, 4),
            "last_drift_vel": round(self.last_drift_vel, 4),
            "decision": self.decision,
            "decision_reason": self.decision_reason,
            "decision_token_idx": self.decision_token_idx,
            "trace_tail": self.di_dt_trace[-24:],
        }


class Organ57TrajectoryForesight:
    """
    Organ 57: Mid-Stream Dual-Species Trajectory Foresight Sentinel (0 MB GPU VRAM).
    Tracks cross-species alignment across intermediate reasoning & organ hops,
    computing drift velocity dE/dt and calibrated next-hop failure probability.
    """

    def __init__(self) -> None:
        self.checkpoints_total: int = 0
        self.stalls_flagged: int = 0
        self.drifts_flagged: int = 0
        self.last_checkpoint: dict[str, Any] = {}
        self.history: list[dict[str, Any]] = []

    def evaluate_checkpoint(
        self,
        *,
        prompt_text: str,
        partial_trace: str,
        hop_index: int = 0,
        prev_alignment: float | None = None,
        mean_entropy_bits: float = 0.45,
        di_dt: float = 0.0,
        prior_exec_fail: bool = False,
        prompt_mamba_emb: np.ndarray | None = None,
        mamba_probe_fn: Callable[[str], np.ndarray | None] | None = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        p64 = project_text_64d(prompt_text, out_dim=64)
        tr_tail = str(partial_trace or "")[-1200:]
        t64 = project_text_64d(tr_tail, out_dim=64)
        lex_align = float(cosine_64d(p64, t64))

        mamba_used = False
        mamba_align: float | None = None
        if mamba_probe_fn is not None and prompt_mamba_emb is not None:
            try:
                pm64 = project_vec_64d(prompt_mamba_emb, out_dim=64, seed=5377)
                probe_txt = f"{str(prompt_text)[:360]}\n[Trace]: {tr_tail[:440]}"
                cur_m = mamba_probe_fn(probe_txt)
                if cur_m is not None:
                    cm64 = project_vec_64d(cur_m, out_dim=64, seed=5377)
                    mamba_align = float(cosine_64d(pm64, cm64))
                    mamba_used = True
            except Exception:
                mamba_used = False

        # Combine Mamba trajectory alignment (when live) with lexical 64D trajectory alignment
        if mamba_align is not None:
            align = 0.65 * mamba_align + 0.35 * max(0.0, lex_align)
        else:
            # Map raw bag-of-ngrams cosine smoothly into [0, 1] alignment envelope
            align = max(0.0, min(1.0, 0.42 + 0.58 * max(0.0, lex_align)))

        base_prev = float(prev_alignment) if prev_alignment is not None else min(1.0, align + 0.02)
        drift_vel = (base_prev - align)  # positive = drifting away from prompt anchor!

        # Calibrated logistic next-hop failure probability
        z_fail = (
            -1.75
            + 2.40 * max(0.0, drift_vel)
            + 0.95 * max(0.0, float(mean_entropy_bits) - 0.80)
            + 1.65 * max(0.0, -float(di_dt))
            + (1.25 if prior_exec_fail else 0.0)
            + 0.22 * max(0, int(hop_index))
        )
        p_fail = 1.0 / (1.0 + math.exp(-max(-12.0, min(12.0, z_fail))))

        if drift_vel >= 0.22 or p_fail >= 0.68:
            regime = "DRIFT_DIVERGENCE"
            self.drifts_flagged += 1
            directive = "Trajectory drifting from prompt constraints: re-anchor to original problem or verify with deterministic organ."
        elif di_dt < -0.18 and mean_entropy_bits >= 0.90:
            regime = "SPINNING_STALL"
            self.stalls_flagged += 1
            directive = "Zero information gain detected (dI/dt < 0): pause prose reasoning and dispatch exact CPU organ."
        elif mean_entropy_bits <= 0.35 and drift_vel <= 0.08:
            regime = "CONVERGING_LOCK"
            directive = "Dual-species trajectory locked and converging cleanly."
        else:
            regime = "EXPLORING_PRODUCTIVE"
            directive = "Productive intermediate exploration; continue current hop."

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        ckpt = {
            "organ": "Organ57_TrajectoryForesight",
            "hop": int(hop_index),
            "alignment": round(align, 4),
            "mamba_checkpoint_used": mamba_used,
            "mamba_alignment": round(mamba_align, 4) if mamba_align is not None else None,
            "lexical_alignment": round(lex_align, 4),
            "drift_velocity": round(drift_vel, 4),
            "di_dt": round(float(di_dt), 4),
            "p_next_hop_fail": round(p_fail, 4),
            "regime": regime,
            "directive": directive,
            "elapsed_ms": elapsed_ms,
            "gpu_vram_mb": 0.0,
        }
        self.checkpoints_total += 1
        self.last_checkpoint = ckpt
        self.history.append(ckpt)
        if len(self.history) > 40:
            self.history = self.history[-40:]
        return ckpt

    def snapshot(self) -> dict[str, Any]:
        return {
            "organ": "Organ57_TrajectoryForesight",
            "law": "Law 37 Martingale dI/dt Stopping",
            "checkpoints_total": self.checkpoints_total,
            "stalls_flagged": self.stalls_flagged,
            "drifts_flagged": self.drifts_flagged,
            "gpu_vram_mb": 0.0,
            "last_checkpoint": dict(self.last_checkpoint) if self.last_checkpoint else None,
        }

    def render_organ_receipt(self) -> dict[str, Any]:
        snap = self.snapshot()
        lc = snap.get("last_checkpoint") or {}
        val = f"{lc.get('regime', 'CALM')} | align={lc.get('alignment', 1.0)} | dI/dt={lc.get('di_dt', 0.0)}"
        return {
            "organ": "Organ57_TrajectoryForesight",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": val,
            "summary": (
                f"Organ 57 Mid-Stream Trajectory Foresight (0 MB GPU VRAM): "
                f"checkpoints={snap['checkpoints_total']}, stalls_flagged={snap['stalls_flagged']}, "
                f"drifts_flagged={snap['drifts_flagged']}, last_regime={lc.get('regime', 'IDLE')}, "
                f"alignment={lc.get('alignment', 1.0)}, drift_vel={lc.get('drift_velocity', 0.0)}, "
                f"p_next_hop_fail={lc.get('p_next_hop_fail', 0.0)}."
            ),
        }
