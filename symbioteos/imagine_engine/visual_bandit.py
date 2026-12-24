"""
Visual Organ 64: Self-Improving Contextual Preference Bandit (LinUCB, 0.0 MB VRAM)
==================================================================================
Closes the self-improvement loop for Symbiote Imagine strictly on CPU (< 0.2 ms, 0 MB VRAM):
  - Maps every prompt + hardware state to a compact 16-dimensional context vector x in R^16.
  - Maintains Ridge-regularized LinUCB statistics (A_a, b_a) per visual synthesis arm:
      a* = argmax_a ( theta_a^T x + alpha * sqrt(x^T A_a^-1 x) )
  - Updates incrementally from BOTH passive verification signals (isotropic 2D FFT Critic Q,
    Semantic Realism R, Sheaf H^1 stability) AND explicit human preference actions
    (Download, Pin Cast, FK/Grid Winner click, 35mm Optics apply, Co-Calibrate, Delete).
  - Strictly glass-box: every selection emits an exact human-readable UCB rationale and
    never silently mutates neural weights.

Zero imports from symbioteos.server. Strictly zero AI dashes.
"""
from __future__ import annotations

import json
import math
import re
import threading
import time
from pathlib import Path
from typing import Any

import numpy as np

CONTEXT_DIM = 16

BANDIT_ARMS: dict[str, dict[str, Any]] = {
    "turbo_4b_optics": {
        "label": "FLUX.2-4B Turbo + Optics",
        "route_profile": "turbo",
        "required_packs": ("flux2_klein_turbo",),
        "prior_bias": 0.62,
    },
    "hero_6b_bong_taylor": {
        "label": "Z-Image-6B Hero (bong_tangent + TaylorSeer)",
        "route_profile": "hero",
        "required_packs": ("z_image_turbo_hero",),
        "prior_bias": 0.72,
    },
    "fourier_split_6b": {
        "label": "Fourier Split-Trajectory 6B (Euler->res_2s+LoRA)",
        "route_profile": "fourier",
        "required_packs": ("z_image_turbo_hero",),
        "prior_bias": 0.76,
    },
    "cascade_4b_6b_1024": {
        "label": "Cross-Species 4B->6B 1024px Cascade",
        "route_profile": "cascade",
        "required_packs": ("flux2_klein_turbo", "z_image_turbo_hero"),
        "prior_bias": 0.74,
    },
    "fk_steered_cascade": {
        "label": "Feynman-Kac SMC Steered (K=4 -> Winner)",
        "route_profile": "fk_steer",
        "required_packs": ("flux2_klein_turbo",),
        "prior_bias": 0.75,
    },
    "leica_res2s_35mm": {
        "label": "Leica 35mm Cinema (res_2s + Realism LoRA)",
        "route_profile": "leica",
        "required_packs": ("z_image_turbo_hero",),
        "prior_bias": 0.73,
    },
}

_HUMAN_RE = re.compile(r"\b(person|man|woman|portrait|face|hand|samurai|warrior|soldier|astronaut|human|crowd|child)\b", re.I)
_CREATURE_RE = re.compile(r"\b(troll|dragon|wolf|monster|alien|creature|beast|owl|koi|animal|cat|dog|phoenix)\b", re.I)
_SCIFI_RE = re.compile(r"\b(cyber|neon|sci-?fi|futuristic|hologram|drone|mech|spaceship|singularity|obsidian|biolum)\b", re.I)
_TYPO_RE = re.compile(r"\b(text|logo|poster|sign|title|typography|lettering|banner|billboard|headline)\b", re.I)
_LANDSCAPE_RE = re.compile(r"\b(city|forest|mountain|ocean|tree|island|sky|valley|temple|castle|street|alley|rain)\b", re.I)
_ANIME_RE = re.compile(r"\b(anime|manga|cartoon|concept\s+art|illustration|painting|ghibli|pixel)\b", re.I)
_PHOTO_RE = re.compile(r"\b(photo|photoreal|35mm|leica|camera|lens|cinematic|film|documentary|realistic|macro)\b", re.I)
_ACTION_RE = re.compile(r"\b(battle|fight|destroy|explosion|running|flying|duel|attack|storm|lightning|rain)\b", re.I)


def extract_visual_context(
    prompt: str,
    *,
    aspect: str = "1:1",
    style: str = "auto",
    power_profile: str = "AC_TURBO",
    has_refs: bool = False,
) -> np.ndarray:
    """Encode prompt semantics & Z13 silicon context into a bounded unit-scale R^16 vector."""
    p = str(prompt or "").strip()
    words = p.split()
    st = str(style or "auto").strip().lower()
    asp = str(aspect or "1:1").strip().lower()
    x = np.zeros(CONTEXT_DIM, dtype=np.float64)
    x[0] = 1.0  # bias intercept
    x[1] = 1.0 if _HUMAN_RE.search(p) else 0.0
    x[2] = 1.0 if _CREATURE_RE.search(p) else 0.0
    x[3] = 1.0 if _SCIFI_RE.search(p) else 0.0
    x[4] = 1.0 if (_TYPO_RE.search(p) or '"' in p or "'" in p) else 0.0
    x[5] = 1.0 if _LANDSCAPE_RE.search(p) else 0.0
    x[6] = 1.0 if (_ANIME_RE.search(p) or st in ("anime_cinema", "concept_art")) else 0.0
    x[7] = 1.0 if (_PHOTO_RE.search(p) or st in ("photoreal", "macro_product")) else 0.0
    x[8] = 1.0 if _ACTION_RE.search(p) else 0.0
    x[9] = min(1.0, len(words) / 36.0)
    x[10] = 1.0 if asp in ("16:9", "21:9", "4:3") else 0.0
    x[11] = 1.0 if asp == "9:16" else 0.0
    x[12] = 1.0 if asp in ("1:1", "fast_sq") else 0.0
    x[13] = 1.0 if str(power_profile).upper() == "AC_TURBO" else 0.0
    x[14] = 1.0 if has_refs else 0.0
    x[15] = 1.0 if st == "alienware_scifi" else 0.0
    return x


class VisualOrgan64Bandit:
    """Persistent 16D Contextual LinUCB Visual Strategy Learner (0.0 MB VRAM, < 0.2 ms CPU)."""

    def __init__(self, state_path: Path, *, alpha: float = 0.28, ridge: float = 2.0) -> None:
        self.state_path = Path(state_path)
        self.alpha = float(alpha)
        self.ridge = float(ridge)
        self._lock = threading.Lock()
        self._arms: dict[str, dict[str, Any]] = {}
        self._total_updates = 0
        self._init_arms()
        self._load()

    def _init_arms(self) -> None:
        for arm_id, spec in BANDIT_ARMS.items():
            A = np.eye(CONTEXT_DIM, dtype=np.float64) * self.ridge
            b = np.zeros(CONTEXT_DIM, dtype=np.float64)
            # Weak informative prior along intercept x[0]
            b[0] = float(spec["prior_bias"]) * self.ridge
            self._arms[arm_id] = {
                "A": A,
                "b": b,
                "pulls": 0,
                "reward_sum": 0.0,
                "last_reward": None,
                "last_ts": 0.0,
            }

    def _load(self) -> None:
        if not self.state_path.is_file():
            return
        try:
            raw = json.loads(self.state_path.read_text(encoding="utf-8"))
            self._total_updates = int(raw.get("total_updates") or 0)
            saved_arms = raw.get("arms") or {}
            for arm_id, row in saved_arms.items():
                if arm_id not in self._arms or not isinstance(row, dict):
                    continue
                A = np.asarray(row.get("A"), dtype=np.float64)
                b = np.asarray(row.get("b"), dtype=np.float64)
                if A.shape == (CONTEXT_DIM, CONTEXT_DIM) and b.shape == (CONTEXT_DIM,):
                    self._arms[arm_id]["A"] = A
                    self._arms[arm_id]["b"] = b
                    self._arms[arm_id]["pulls"] = int(row.get("pulls") or 0)
                    self._arms[arm_id]["reward_sum"] = float(row.get("reward_sum") or 0.0)
                    self._arms[arm_id]["last_reward"] = row.get("last_reward")
                    self._arms[arm_id]["last_ts"] = float(row.get("last_ts") or 0.0)
        except Exception:
            pass

    def _save_unlocked(self) -> None:
        try:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "version": "o64_visual_bandit_v1",
                "dim": CONTEXT_DIM,
                "alpha": self.alpha,
                "total_updates": self._total_updates,
                "arms": {
                    aid: {
                        "A": np.round(st["A"], 6).tolist(),
                        "b": np.round(st["b"], 6).tolist(),
                        "pulls": st["pulls"],
                        "reward_sum": round(st["reward_sum"], 4),
                        "last_reward": st["last_reward"],
                        "last_ts": st["last_ts"],
                    }
                    for aid, st in self._arms.items()
                },
            }
            tmp = self.state_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            tmp.replace(self.state_path)
        except Exception:
            pass

    def recommend(
        self,
        prompt: str,
        *,
        installed_packs: set[str],
        aspect: str = "1:1",
        style: str = "auto",
        power_profile: str = "AC_TURBO",
        has_refs: bool = False,
        min_updates_to_override: int = 8,
    ) -> dict[str, Any]:
        """Score every eligible arm via LinUCB and return glass-box recommendation."""
        t0 = time.perf_counter()
        x = extract_visual_context(
            prompt, aspect=aspect, style=style, power_profile=power_profile, has_refs=has_refs
        )
        scored: list[dict[str, Any]] = []
        with self._lock:
            total_n = self._total_updates
            for arm_id, spec in BANDIT_ARMS.items():
                if not all(req_p in installed_packs for req_p in spec["required_packs"]):
                    continue
                st = self._arms[arm_id]
                try:
                    A_inv = np.linalg.inv(st["A"])
                except np.linalg.LinAlgError:
                    A_inv = np.eye(CONTEXT_DIM, dtype=np.float64) / self.ridge
                theta = A_inv @ st["b"]
                mean_pred = float(np.dot(theta, x))
                uncert = float(math.sqrt(max(0.0, float(x @ A_inv @ x))))
                ucb = mean_pred + self.alpha * uncert
                scored.append({
                    "arm_id": arm_id,
                    "label": spec["label"],
                    "route_profile": spec["route_profile"],
                    "ucb": round(ucb, 4),
                    "mean_pred": round(mean_pred, 4),
                    "uncertainty": round(uncert, 4),
                    "pulls": st["pulls"],
                    "mean_reward": round(st["reward_sum"] / st["pulls"], 3) if st["pulls"] > 0 else None,
                })
        scored.sort(key=lambda r: r["ucb"], reverse=True)
        best = scored[0] if scored else None
        active = bool(best is not None and total_n >= int(min_updates_to_override))
        return {
            "ok": best is not None,
            "active_override": active,
            "total_updates": total_n,
            "min_updates_gate": int(min_updates_to_override),
            "recommended_arm": best["arm_id"] if best else None,
            "recommended_profile": best["route_profile"] if best else None,
            "recommended_label": best["label"] if best else None,
            "ucb_score": best["ucb"] if best else 0.0,
            "all_arms": scored,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }

    def update(
        self,
        arm_id: str,
        *,
        prompt: str,
        reward: float,
        aspect: str = "1:1",
        style: str = "auto",
        power_profile: str = "AC_TURBO",
        has_refs: bool = False,
        weight: float = 1.0,
    ) -> dict[str, Any]:
        """Apply a bounded [0..1] reward observation to arm_id with optional signal weight."""
        aid = str(arm_id or "").strip()
        if aid not in self._arms:
            return {"ok": False, "error": f"Unknown bandit arm: {aid}"}
        r = max(0.0, min(1.0, float(reward)))
        w = max(0.1, min(3.0, float(weight)))
        x = extract_visual_context(
            prompt, aspect=aspect, style=style, power_profile=power_profile, has_refs=has_refs
        )
        with self._lock:
            st = self._arms[aid]
            st["A"] = st["A"] + w * np.outer(x, x)
            st["b"] = st["b"] + (w * r) * x
            st["pulls"] += 1
            st["reward_sum"] += r
            st["last_reward"] = round(r, 3)
            st["last_ts"] = time.time()
            self._total_updates += 1
            self._save_unlocked()
            pulls = st["pulls"]
            mean_r = round(st["reward_sum"] / pulls, 3)
            tot = self._total_updates
        return {
            "ok": True,
            "arm_id": aid,
            "reward": round(r, 3),
            "pulls": pulls,
            "mean_reward": mean_r,
            "total_updates": tot,
        }

    @staticmethod
    def infer_arm_from_asset(asset: dict[str, Any]) -> str:
        """Map a completed gallery asset back to its canonical Visual Organ 64 Bandit arm."""
        prof = str(asset.get("route_profile") or "").lower()
        if prof == "fk_steer" or asset.get("fk_steering"):
            return "fk_steered_cascade"
        if prof == "fourier" or asset.get("fourier_split"):
            return "fourier_split_6b"
        if prof == "cascade" or asset.get("cascade_4b_6b"):
            return "cascade_4b_6b_1024"
        if prof == "leica":
            return "leica_res2s_35mm"
        if str(asset.get("pack_id") or "") == "z_image_turbo_hero":
            return "hero_6b_bong_taylor"
        return "turbo_4b_optics"

    def snapshot(self, installed_packs: set[str] | None = None) -> dict[str, Any]:
        with self._lock:
            rows = []
            for aid, spec in BANDIT_ARMS.items():
                st = self._arms[aid]
                avail = True if installed_packs is None else all(p in installed_packs for p in spec["required_packs"])
                rows.append({
                    "arm_id": aid,
                    "label": spec["label"],
                    "route_profile": spec["route_profile"],
                    "available": avail,
                    "pulls": st["pulls"],
                    "mean_reward": round(st["reward_sum"] / st["pulls"], 3) if st["pulls"] > 0 else None,
                    "last_reward": st["last_reward"],
                })
            return {
                "ready": True,
                "algorithm": "LinUCB-16D",
                "gpu_vram_mb": 0.0,
                "total_updates": self._total_updates,
                "alpha": self.alpha,
                "arms": rows,
            }
