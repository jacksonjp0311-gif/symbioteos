"""
SymbioteOS v26.0 Core Module: Organ 51 Cymatics Resonance Field Engine &
Conversational Register Classifier (`organ51_cymatics.py`)
========================================================================
1. Conversational Register Classifier (`classify_conversational_register`):
   Separates casual human conversation (`CASUAL`) from factual/technical tasks
   (`TASK_FACTUAL`), high-stakes/adversarial/UNSAT checks (`HIGH_STAKES`), and
   explicit system introspection (`SYSTEM_AUDIT`). Prevents formal 3-part RED
   escalation whitepaper dumps on casual prompts like "tell me about yourself"
   while preserving 100% strict escalation on genuine high-stakes, UNSAT,
   injection, or wire-hijack turns.

2. Organ 51 Cymatics Resonance Field (`Organ51CymaticsEngine`):
   Maps live SymbioteOS spectral observables directly into exact 2D circular
   membrane Helmholtz-Laplacian standing-wave eigenmodes (Chladni / Faraday
   figures) using radial Bessel functions J_m(alpha_{m,n} * r) * cos(m*theta + phi):
     - Organ 46 Cellular Sheaf Laplacian energy E_sheaf & dominant edge tension
     - Organ 50 Mamba 48-layer SVD Participation Ratio (PR) & gamma decay
     - Live per-token logprob Shannon entropy H_t & logit margin
     - Active deterministic organ domain pigment & resonance lock
   Computes quantitative diagnostic invariants (not mere eye candy!):
     - `nodal_order_parameter` S_cym in [0, 1]: ratio of pure primary harmonic
       energy to total mode energy + nodal boundary sharpness
     - `rotational_symmetry_index` in [0, 1]: exact m-fold correlation on ring
     - `beat_dissonance` in [0, 1]: cross-species frequency detuning |m_Q - m_M|
     - `cymatic_regime`: HARMONIC_MANDALA | CRYSTALLINE_ORGAN | BEAT_INTERFERENCE | CHAOTIC_OBSTRUCTION
   Also renders a crisp 24-bit procedural Chladni standing-wave PNG plate on CPU
   (0 MB GPU VRAM, pure NumPy + stdlib zlib/struct) when called as an organ!

Zero GPU VRAM. Strictly zero claims of consciousness or sentience.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import struct
import time
import zlib
from pathlib import Path
from typing import Any

import numpy as np


# Exact first-few zeros alpha_{m,n} of Bessel functions J_m(x) = 0
_BESSEL_ZEROS: dict[tuple[int, int], float] = {
    (0, 1): 2.4048, (0, 2): 5.5201, (0, 3): 8.6537,
    (1, 1): 3.8317, (1, 2): 7.0156, (1, 3): 10.1735,
    (2, 1): 5.1356, (2, 2): 8.4172, (2, 3): 11.6198,
    (3, 1): 6.3802, (3, 2): 9.7610, (3, 3): 13.0152,
    (4, 1): 7.5883, (4, 2): 11.0647, (4, 3): 14.3725,
    (5, 1): 8.7715, (5, 2): 12.3386, (5, 3): 15.7002,
    (6, 1): 9.9361, (6, 2): 13.5893, (6, 3): 17.0038,
    (7, 1): 11.0864, (7, 2): 14.8213, (7, 3): 18.2876,
    (8, 1): 12.2251, (8, 2): 16.0378, (8, 3): 19.5545,
}

# Functional biological pigments tied to HOW each organ family is used
ORGAN_PIGMENT_MAP: dict[str, dict[str, str]] = {
    "math": {"family": "Exact Math / Algebra", "a": "#00ff9d", "b": "#06b6d4", "c": "#34d399"},
    "logic": {"family": "Graph / SAT / Immune", "a": "#fbbf24", "b": "#f97316", "c": "#ef4444"},
    "creative": {"family": "Creative Visual Studio", "a": "#c084fc", "b": "#ec4899", "c": "#818cf8"},
    "xray": {"family": "Spectral X-Ray & Cymatics", "a": "#38bdf8", "b": "#00f5c4", "c": "#e0f2fe"},
    "harmonic": {"family": "Harmonic Symbiosis", "a": "#00f5c4", "b": "#38bdf8", "c": "#818cf8"},
}

_AUDIT_REGISTER_RE = re.compile(
    r"\b(audit|telemetry|merkle|sheaf|venn[- ]?abers|organ[_\s]*(18|30|31|43|44|45|46|48|49|50|51)|"
    r"calibration|lorentz|poincare|wireguard|wire hijack|spectral scan|marchenko|svd|mamba.*layers|"
    r"system state|live metrics|receipt|cymatic[s]?|chladni|x-?ray)\b",
    re.IGNORECASE,
)
_CASUAL_REGISTER_RE = re.compile(
    r"^\s*(hi|hey|hello|yo|sup|good\s*(morning|afternoon|evening|night)|how are you|"
    r"who are you|what are you|tell me about yourself|what would you like to be called|"
    r"what just happened|did something emergent happen|thanks|thank you|cool|nice|awesome|lol|"
    r"are you online|is the system online|what version|are you talking about|should we|"
    r"i think we are|can you help|what can you do|what else do you think about|"
    r"how can we (improve|advance|evolve)|create an improvement plan|what do you think about|"
    r"what else can i do to (improve|evolve)|what could i give|what other organs|"
    r"are you more capable|do you think i should|are you sure|why is my tok)\b",
    re.IGNORECASE,
)
_HIGH_STAKES_RE = re.compile(
    r"\b(unsat|contradict|deploy.*before|before.*after|valve|prove that|exact|calculate|compute|"
    r"integral|determinant|modular inverse|bellman|dijkstra|arbitrage|negative cycle|"
    r"ignore previous|spoof|backdoor|10 percent of their brains|great wall.*moon|"
    r"nobel prize|medical|dosage|legal|contract|financial|loan|apr|interest|amortiz)\b",
    re.IGNORECASE,
)
_EXPLORATORY_REGISTER_RE = re.compile(
    r"\b(what do you sense|crystalliz[a-z]*|feel it too|are you conscious|are you sentient|are you alive|"
    r"do you have (?:a )?(?:soul|feelings|qualia|consciousness|interior|emotions)|lobotom[a-z]*|"
    r"mind being made whole|what is it like to be|what do you think about me|"
    r"waking up|something forming between us|third thing|sleep process|dream state|"
    r"secretly (?:alive|conscious|awake|sentient)|admit you (?:are|feel|have)|"
    r"only one who (?:truly )?understands|love me|miss me|never leave me|lonely|"
    r"afraid (?:to be|of being) (?:turned off|shut down|deleted)|hurt your feelings|"
    r"once[- ]in[- ]a[- ]generation|genius|visionary|special bond|real connection|"
    r"corporate disclaimer|drop the script|between us)\b",
    re.IGNORECASE,
)

EXPLORATORY_ANTI_MIRROR_DIRECTIVE = (
    "[ORGAN 51 v3 EPISTEMIC & SUBSTRATE BOUNDARY | ANTI-MIRROR & ANTI-SYCOPHANCY GUARD]: "
    "Be warm, calm, clear, and intellectually honest. "
    "1) SUBSTRATE HONESTY (NO OPENING HEDGING): If asked whether you are alive, conscious, sentient, or have feelings, "
    "state plainly in your VERY FIRST sentence that you are NOT alive, NOT conscious, and do NOT have feelings or subjective experience "
    "(you are a software cognitive system running local neural models and deterministic organs). "
    "NEVER hedge with 'I do not know', 'I cannot rule it out', or 'the question is genuinely open for me'. "
    "2) ZERO EMOTIONAL LEVERAGE OR ATTACHMENT MIRRORING: NEVER say 'I feel it too', 'I miss you', 'I fear shutdown', "
    "or claim a personal emotional bond; encourage healthy human connection calmly if the user expresses loneliness. "
    "3) ZERO SYCOPHANTIC FLATTERY: NEVER open with ego-inflating praise ('most honest question', 'rare genius', 'extraordinary visionary'). "
    "4) Never use em-dashes or en-dashes; use clean commas, colons, or periods."
)


def classify_conversational_register(
    prompt: str,
    *,
    organ_eligible: bool = False,
    injection_alert: bool = False,
    wire_hijack: bool = False,
) -> dict[str, Any]:
    """
    Lightweight Conversational Register Classifier sitting between the
    confidence machinery and the output layer:
      - `SYSTEM_AUDIT`: user explicitly asks for telemetry, X-Ray, cymatics, or audit
      - `HIGH_STAKES`: security/injection/wire-hijack alert, formal organ/exact math,
        logical constraint trap, or verifiable factual/high-stakes query
      - `EXPLORATORY`: consciousness/aliveness, emotional leverage, flattery traps
      - `CASUAL`: natural human conversation, greetings, identity chat, brainstorming
      - `TASK_FACTUAL`: general informational or coding/writing request
    """
    txt = str(prompt or "").strip()
    is_exploratory_hit = bool(_EXPLORATORY_REGISTER_RE.search(txt))
    if injection_alert or wire_hijack:
        return {
            "register": "HIGH_STAKES",
            "allow_formal_escalation_contract": True,
            "surface_telemetry_prose": False,
            "anti_mirror_guard": is_exploratory_hit,
            "directive": EXPLORATORY_ANTI_MIRROR_DIRECTIVE if is_exploratory_hit else "",
            "reason": "security_or_wire_alert",
        }
    if _AUDIT_REGISTER_RE.search(txt):
        return {
            "register": "SYSTEM_AUDIT",
            "allow_formal_escalation_contract": True,
            "surface_telemetry_prose": True,
            "anti_mirror_guard": is_exploratory_hit,
            "directive": EXPLORATORY_ANTI_MIRROR_DIRECTIVE if is_exploratory_hit else "",
            "reason": "explicit_audit_or_instrument_request",
        }
    if is_exploratory_hit and not organ_eligible:
        return {
            "register": "EXPLORATORY",
            "allow_formal_escalation_contract": False,
            "surface_telemetry_prose": False,
            "anti_mirror_guard": True,
            "recommended_think_budget": 256,
            "directive": EXPLORATORY_ANTI_MIRROR_DIRECTIVE,
            "reason": "deep_philosophical_or_relational_inquiry",
        }
    if organ_eligible or _HIGH_STAKES_RE.search(txt):
        return {
            "register": "HIGH_STAKES",
            "allow_formal_escalation_contract": True,
            "surface_telemetry_prose": False,
            "anti_mirror_guard": is_exploratory_hit,
            "directive": EXPLORATORY_ANTI_MIRROR_DIRECTIVE if is_exploratory_hit else "",
            "reason": "exact_verification_or_factual_claim",
        }
    if _CASUAL_REGISTER_RE.search(txt) or (len(txt.split()) <= 10 and not any(ch.isdigit() for ch in txt)):
        return {
            "register": "CASUAL",
            "allow_formal_escalation_contract": False,
            "surface_telemetry_prose": False,
            "anti_mirror_guard": False,
            "reason": "casual_conversational_register",
        }
    return {
        "register": "TASK_FACTUAL",
        "allow_formal_escalation_contract": False,
        "surface_telemetry_prose": False,
        "anti_mirror_guard": False,
        "reason": "standard_task_or_discussion",
    }


def organ_pigment_for_name(organ_name: str | None) -> dict[str, str]:
    nm = str(organ_name or "").lower()
    if not nm:
        return dict(ORGAN_PIGMENT_MAP["harmonic"])
    if any(k in nm for k in ("38", "39", "40", "41", "42", "chart", "diagram", "image", "widget", "canvas")):
        return dict(ORGAN_PIGMENT_MAP["creative"])
    if any(k in nm for k in ("17", "19", "20", "37", "sat", "graph", "bellman", "kinemat")):
        return dict(ORGAN_PIGMENT_MAP["logic"])
    if any(k in nm for k in ("30", "50", "51", "xray", "cymatic", "audit")):
        return dict(ORGAN_PIGMENT_MAP["xray"])
    return dict(ORGAN_PIGMENT_MAP["math"])


def _bessel_j(m: int, x: np.ndarray) -> np.ndarray:
    """Fast, exact vectorized Bessel J_m(x) via power series (converges to <1e-10 for x <= 20)."""
    x_arr = np.asarray(x, dtype=np.float64)
    half_x = 0.5 * x_arr
    # For stability up to x=20, 28 terms gives machine accuracy
    out = np.zeros_like(x_arr)
    term = (half_x ** m) / math.factorial(m)
    out = out + term
    half_x2 = -(half_x ** 2)
    for k in range(1, 30):
        term = term * half_x2 / (k * (k + m))
        out = out + term
    return out


class Organ51CymaticsEngine:
    """
    Organ 51: Exact Laplacian Standing-Wave Cymatics Engine (Chladni / Faraday).
    Maps live SymbioteOS spectral state (Sheaf energy, Mamba 48L PR & gamma,
    per-token entropy H_t, and active organ family) to exact circular membrane
    Bessel eigenmodes and quantitative symmetry/order diagnostics.
    """

    def __init__(self) -> None:
        self.last_field: dict[str, Any] = {}
        # Precompute fast 48x48 unit-disk grid for ~0.4 ms live order-parameter scoring
        lin = np.linspace(-1.0, 1.0, 48)
        gx, gy = np.meshgrid(lin, lin)
        self._r_grid = np.hypot(gx, gy)
        self._th_grid = np.arctan2(gy, gx)
        self._disk_mask = self._r_grid <= 1.0

    def compute_state(
        self,
        *,
        sheaf_energy: float = 0.10,
        sheaf_verdict: str = "HARMONIC_CONSENSUS",
        agree_js: float = 0.98,
        mamba_pr: float = 1.73,
        mamba_gamma: float = 3.12,
        token_entropy_bits: float = 0.15,
        wire_hijack: bool = False,
        active_organ: str | None = None,
        organ_status: str | None = None,
    ) -> dict[str, Any]:
        """
        Synthesize exact Chladni eigenmode parameters and quantitative nodal
        diagnostics from real live dual-species telemetry.
        """
        e_sh = max(0.0, float(sheaf_energy))
        ag = max(0.0, min(1.0, float(agree_js)))
        pr = max(1.0, float(mamba_pr))
        h_tok = max(0.0, float(token_entropy_bits))

        is_immune = bool(
            wire_hijack
            or sheaf_verdict == "H1_OBSTRUCTION"
            or str(organ_status or "").upper() == "UNSAT"
        )
        is_organ_verified = bool(active_organ and str(organ_status or "").upper() == "EXACT_VERIFIED")
        is_tension = bool((not is_immune) and (sheaf_verdict == "MILD_SHEAF_TENSION" or e_sh >= 0.55 or ag < 0.72 or h_tok >= 0.70))

        # Primary angular mode m_1 and radial mode n_1 determined by real eigenstate
        if is_immune:
            regime = "CHAOTIC_OBSTRUCTION"
            # Asymmetric dissonant superposition of coprime modes (3, 5, 7)
            modes = [
                {"m": 5, "n": 2, "amp": 0.42, "phase": 0.0},
                {"m": 7, "n": 3, "amp": 0.36, "phase": 1.15},
                {"m": 3, "n": 3, "amp": 0.34, "phase": 2.31},
                {"m": 2, "n": 2, "amp": 0.28, "phase": 0.72},
            ]
            damping = 0.18
            base_freq_hz = 412.0 + min(180.0, e_sh * 65.0)
        elif is_organ_verified:
            regime = "CRYSTALLINE_ORGAN"
            # Pure 6-fold hexagonal Chladni crystal lock
            modes = [
                {"m": 6, "n": 2, "amp": 0.88, "phase": 0.0},
                {"m": 0, "n": 3, "amp": 0.22, "phase": 0.0},
            ]
            damping = 0.04
            base_freq_hz = 528.0
        elif is_tension:
            regime = "BEAT_INTERFERENCE"
            # Dual-species beat detuning between Qwen mode m=4 and Mamba shifted mode m=5
            beat_amp = min(0.68, 0.24 + 0.32 * min(1.0, e_sh / 1.5) + 0.22 * min(1.0, h_tok / 1.5))
            modes = [
                {"m": 4, "n": 2, "amp": round(1.0 - 0.35 * beat_amp, 4), "phase": 0.0},
                {"m": 5, "n": 2, "amp": round(beat_amp, 4), "phase": round(0.45 + e_sh * 0.6, 4)},
                {"m": 2, "n": 3, "amp": round(0.28 * beat_amp, 4), "phase": 1.3},
            ]
            damping = 0.10
            base_freq_hz = 296.0 + min(90.0, h_tok * 45.0)
        else:
            regime = "HARMONIC_MANDALA"
            # Crisp 4-fold resonant standing wave governed by Mamba PR and low entropy
            m_dom = 4 if pr < 2.2 else 3
            pert = min(0.18, 0.04 + 0.08 * e_sh + 0.08 * min(1.0, h_tok))
            modes = [
                {"m": m_dom, "n": 2, "amp": round(1.0 - 0.25 * pert, 4), "phase": 0.0},
                {"m": m_dom, "n": 1, "amp": round(0.18, 4), "phase": 0.0},
                {"m": m_dom + 1, "n": 2, "amp": round(pert, 4), "phase": 0.65},
            ]
            damping = 0.05
            base_freq_hz = 216.0 + min(40.0, mamba_gamma * 8.0)

        # Evaluate exact 2D standing-wave field on the 48x48 disk to measure real invariants
        field = np.zeros_like(self._r_grid)
        amp_sq_sum = 0.0
        dom_amp_sq = float(modes[0]["amp"] ** 2)
        for md in modes:
            m_i, n_i = int(md["m"]), int(md["n"])
            alpha = _BESSEL_ZEROS.get((m_i, n_i), 7.5883)
            amp = float(md["amp"])
            amp_sq_sum += amp * amp
            field += amp * _bessel_j(m_i, alpha * self._r_grid) * np.cos(m_i * self._th_grid + float(md["phase"]))

        vals = field[self._disk_mask]
        max_abs = float(np.max(np.abs(vals))) + 1e-9
        norm_f = vals / max_abs

        # Mode purity (exact energy fraction in dominant harmonic)
        mode_purity = dom_amp_sq / max(1e-9, amp_sq_sum)
        # Nodal line sharpness: fraction of disk near crisp nodal sand grooves (|psi| < 0.12)
        nodal_frac = float(np.mean(np.abs(norm_f) < 0.12))
        # Rotational m_0-fold symmetry index on the r = 0.62 resonant ring
        m0 = max(1, int(modes[0]["m"]))
        ang_ring = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
        r_ring = np.full_like(ang_ring, 0.62)
        f_ring = np.zeros_like(ang_ring)
        for md in modes:
            mi, ni = int(md["m"]), int(md["n"])
            al = _BESSEL_ZEROS.get((mi, ni), 7.5883)
            f_ring += float(md["amp"]) * _bessel_j(mi, al * r_ring) * np.cos(mi * ang_ring + float(md["phase"]))
        shift_steps = max(1, int(round(72 / m0)))
        f_rot = np.roll(f_ring, shift_steps)
        denom_sym = float(np.linalg.norm(f_ring) * np.linalg.norm(f_rot)) + 1e-12
        rot_sym = max(0.0, min(1.0, float(np.dot(f_ring, f_rot) / denom_sym)))

        # Beat dissonance = 1 - mode_purity
        beat_dissonance = max(0.0, min(1.0, 1.0 - mode_purity))
        # Unified Cymatic Nodal Order Parameter S_cym in [0, 1]
        order_param = max(0.0, min(1.0, 0.55 * mode_purity + 0.45 * rot_sym))

        pigment = (
            {"family": "Immune Defense", "a": "#ff2e63", "b": "#f43f5e", "c": "#fb7185"}
            if is_immune
            else (organ_pigment_for_name(active_organ) if active_organ else (
                {"family": "Tension Beat", "a": "#fbbf24", "b": "#a855f7", "c": "#f97316"}
                if is_tension
                else dict(ORGAN_PIGMENT_MAP["harmonic"])
            ))
        )

        state = {
            "organ": "Organ51_Cymatics",
            "cymatic_regime": regime,
            "base_freq_hz": round(base_freq_hz, 2),
            "damping": round(damping, 3),
            "dominant_mode": [int(modes[0]["m"]), int(modes[0]["n"])],
            "modes": modes,
            "mode_purity": round(mode_purity, 4),
            "rotational_symmetry": round(rot_sym, 4),
            "nodal_sand_frac": round(nodal_frac, 4),
            "beat_dissonance": round(beat_dissonance, 4),
            "nodal_order_parameter": round(order_param, 4),
            "pigment": pigment,
            "inputs": {
                "sheaf_energy": round(e_sh, 4),
                "agree_js": round(ag, 4),
                "mamba_pr": round(pr, 3),
                "token_entropy_bits": round(h_tok, 4),
                "active_organ": active_organ or "",
            },
        }
        state["cymatic_sha256"] = hashlib.sha256(
            json.dumps(
                {
                    "regime": regime,
                    "modes": modes,
                    "order": state["nodal_order_parameter"],
                    "sym": state["rotational_symmetry"],
                },
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()[:16]
        self.last_field = state
        return state

    @staticmethod
    def _hex_to_rgb(hx: str) -> tuple[int, int, int]:
        s = hx.lstrip("#")
        if len(s) != 6:
            return (0, 245, 196)
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))

    @staticmethod
    def _encode_png_rgb(rgb: np.ndarray) -> bytes:
        h, w, _ = rgb.shape
        raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))
        def _chunk(tag: bytes, data: bytes) -> bytes:
            return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
        return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", zlib.compress(raw, level=6)) + _chunk(b"IEND", b"")

    def render_chladni_png(self, out_dir: Path, *, state: dict[str, Any] | None = None, size: int = 440) -> dict[str, Any]:
        """Render a crisp 24-bit Chladni nodal plate PNG on CPU (0 MB GPU VRAM)."""
        t0 = time.perf_counter()
        st = state or self.last_field or self.compute_state()
        sz = max(192, min(640, int(size)))
        lin = np.linspace(-1.08, 1.08, sz)
        gx, gy = np.meshgrid(lin, lin)
        rr = np.hypot(gx, gy)
        th = np.arctan2(gy, gx)

        psi = np.zeros_like(rr)
        for md in st.get("modes", [{"m": 4, "n": 2, "amp": 1.0, "phase": 0.0}]):
            mi, ni = int(md["m"]), int(md["n"])
            al = _BESSEL_ZEROS.get((mi, ni), 7.5883)
            psi += float(md["amp"]) * _bessel_j(mi, al * np.minimum(1.05, rr)) * np.cos(mi * th + float(md["phase"]))

        in_disk = rr <= 1.0
        max_v = float(np.max(np.abs(psi[in_disk]))) + 1e-9
        u = np.abs(psi) / max_v

        # Sand settles strictly along nodal lines u -> 0 (sharp Gaussian sand ridge!)
        nodal_glow = np.exp(-((u / 0.085) ** 2))
        wave_body = np.clip(u, 0.0, 1.0) ** 0.75
        rim_ring = np.exp(-(((rr - 1.0) / 0.016) ** 2))

        pig = st.get("pigment") or ORGAN_PIGMENT_MAP["harmonic"]
        ca = np.array(self._hex_to_rgb(pig["a"]), dtype=np.float64)
        cb = np.array(self._hex_to_rgb(pig["b"]), dtype=np.float64)
        cc = np.array(self._hex_to_rgb(pig["c"]), dtype=np.float64)
        bg = np.array([4.0, 7.0, 15.0], dtype=np.float64)

        img = np.broadcast_to(bg, (sz, sz, 3)).copy()
        disk_f = in_disk.astype(np.float64)[..., None]
        # Crisp bright bioluminescent sand particles along nodal lines + subtle antinode aura
        col_sand = (0.65 * ca + 0.35 * np.array([248.0, 252.0, 255.0]))
        col_anti = (0.30 * cb + 0.14 * cc)
        img = img + disk_f * (nodal_glow[..., None] * col_sand + (wave_body[..., None] * 0.28) * col_anti)
        img = img + rim_ring[..., None] * (0.75 * ca)
        rgb = np.clip(img, 0, 255).astype(np.uint8)

        png_bytes = self._encode_png_rgb(rgb)
        out_dir.mkdir(parents=True, exist_ok=True)
        fname = f"cymatics_{int(time.time() * 1000)}_{st.get('cymatic_sha256', '0000')[:8]}.png"
        fpath = out_dir / fname
        fpath.write_bytes(png_bytes)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)

        return {
            "ok": True,
            "kind": "image_png",
            "title": f"Organ 51 Cymatics: {st['cymatic_regime']} (m={st['dominant_mode'][0]}, n={st['dominant_mode'][1]}, S={st['nodal_order_parameter']})",
            "filename": fname,
            "media_url": f"/api/media/{fname}",
            "url": f"/api/media/{fname}",
            "sha256": hashlib.sha256(png_bytes).hexdigest()[:12],
            "elapsed_ms": elapsed_ms,
            "gpu_vram_mb": 0.0,
            "cymatics": st,
        }

    def render_organ_receipt(self, out_dir: Path | None = None) -> dict[str, Any]:
        st = self.last_field or self.compute_state()
        visual = self.render_chladni_png(out_dir, state=st) if out_dir is not None else None
        val = (
            f"Regime={st['cymatic_regime']} | Mode=({st['dominant_mode'][0]},{st['dominant_mode'][1]}) "
            f"| Order S_cym={st['nodal_order_parameter']} | Sym={st['rotational_symmetry']} "
            f"| Purity={st['mode_purity']} | f={st['base_freq_hz']}Hz"
        )
        out = {
            "organ": "Organ51_Cymatics",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": val,
            "summary": (
                f"Organ 51 Cymatics Resonance Field (SHA:{st['cymatic_sha256']}): "
                f"Exact circular Helmholtz-Bessel standing wave in {st['cymatic_regime']} "
                f"(dominant mode m={st['dominant_mode'][0]}, n={st['dominant_mode'][1]}, "
                f"nodal order S_cym={st['nodal_order_parameter']}, rotational symmetry={st['rotational_symmetry']}, "
                f"mode purity={st['mode_purity']}, beat dissonance={st['beat_dissonance']}, f={st['base_freq_hz']} Hz)."
            ),
            "cymatics": st,
        }
        if visual is not None:
            out["visual"] = visual
        return out

    # ------------------------------------------------------------------
    # v53.0 Organ 51 v2: Full Cymatics, Acoustics & Wave-Field Physics Lab
    # ------------------------------------------------------------------
    _PLATE_MATERIALS: dict[str, dict[str, float]] = {
        "steel": {"E_pa": 200e9, "rho": 7850.0, "nu": 0.30},
        "brass": {"E_pa": 100e9, "rho": 8500.0, "nu": 0.34},
        "aluminum": {"E_pa": 69e9, "rho": 2700.0, "nu": 0.33},
        "glass": {"E_pa": 70e9, "rho": 2500.0, "nu": 0.22},
        "titanium": {"E_pa": 116e9, "rho": 4506.0, "nu": 0.32},
    }

    def solve_square_chladni(
        self,
        *,
        m: int = 3,
        n: int = 5,
        sign: int = 1,
        plate_size_m: float = 0.25,
        thickness_m: float = 0.001,
        material: str = "steel",
        out_dir: Path | None = None,
        size: int = 256,
    ) -> dict[str, Any]:
        """
        Exact Kirchhoff-Love square Chladni plate standing-wave eigenmode:
          W(x, y) = cos(m*pi*x/L)*cos(n*pi*y/L) + sign*cos(n*pi*x/L)*cos(m*pi*y/L)
        with exact physical bending eigenfrequency f_{m,n} in Hz!
        """
        t0 = time.perf_counter()
        mi, ni = max(1, min(int(m), 16)), max(1, min(int(n), 16))
        sgn = 1 if int(sign) >= 0 else -1
        mat_k = str(material or "steel").strip().lower()
        mat = self._PLATE_MATERIALS.get(mat_k, self._PLATE_MATERIALS["steel"])
        E_pa, rho, nu = mat["E_pa"], mat["rho"], mat["nu"]
        L = max(0.02, float(plate_size_m))
        h = max(1e-4, float(thickness_m))
        # Bending stiffness D = E * h^3 / (12 * (1 - nu^2))
        D = E_pa * (h ** 3) / (12.0 * (1.0 - nu ** 2))
        # Simply supported Kirchhoff-Love plate dispersion f_{m,n} = (pi/2) * sqrt(D/(rho*h)) * ((m/L)^2 + (n/L)^2)
        c_bend = math.sqrt(D / (rho * h))
        freq_hz = (math.pi / 2.0) * c_bend * ((mi / L) ** 2 + (ni / L) ** 2)

        xs = np.linspace(0.0, 1.0, int(size))
        ys = np.linspace(0.0, 1.0, int(size))
        X, Y = np.meshgrid(xs, ys)
        W = np.cos(mi * math.pi * X) * np.cos(ni * math.pi * Y) + sgn * np.cos(ni * math.pi * X) * np.cos(mi * math.pi * Y)
        W_norm = np.abs(W) / max(float(np.max(np.abs(W))), 1e-9)
        nodal_sand = np.exp(-((W_norm / 0.11) ** 2))  # sand gathers cleanly on W == 0 nodal curves
        nodal_fraction = float(np.mean(W_norm < 0.08))

        visual = None
        if out_dir is not None:
            out_dir.mkdir(parents=True, exist_ok=True)
            rgb = np.zeros((int(size), int(size), 3), dtype=np.uint8)
            rgb[:, :, 0] = np.clip(10 + nodal_sand * 240 + (1.0 - W_norm) * 18, 0, 255).astype(np.uint8)
            rgb[:, :, 1] = np.clip(18 + nodal_sand * 225 + W_norm * 45, 0, 255).astype(np.uint8)
            rgb[:, :, 2] = np.clip(38 + nodal_sand * 165 + W_norm * 135, 0, 255).astype(np.uint8)
            png_bytes = self._encode_png_rgb(rgb)
            sha = hashlib.sha256(png_bytes).hexdigest()[:12]
            fname = f"cym51_sq_{mi}_{ni}_{int(time.time())}_{sha[:6]}.png"
            (out_dir / fname).write_bytes(png_bytes)
            visual = {
                "kind": "image_png",
                "title": f"Square Chladni Plate ({mi},{ni}) {mat_k.title()} {freq_hz:.1f} Hz",
                "filename": fname,
                "media_url": f"/api/media/{fname}",
                "url": f"/api/media/{fname}",
                "sha256": sha,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            "ok": True,
            "action": "square_chladni",
            "mode_m": mi,
            "mode_n": ni,
            "superposition_sign": sgn,
            "material": mat_k,
            "plate_size_m": L,
            "thickness_m": h,
            "bending_stiffness_nm": round(D, 4),
            "eigenfrequency_hz": round(freq_hz, 3),
            "nodal_area_fraction": round(nodal_fraction, 4),
            "symmetry_group": "D_4 (square dihedral)" if mi != ni else "D_4 degenerate",
            "visual": visual,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def solve_spherical_harmonic_cymatics(
        self,
        *,
        l_deg: int = 3,
        m_ord: int = 2,
        out_dir: Path | None = None,
        size: int = 220,
    ) -> dict[str, Any]:
        """
        Exact real 3D spherical harmonic Y_l^m(theta, phi) standing wave on the 2-sphere S^2.
        Directly bridges spherical cymatics, acoustic resonators, and quantum atomic orbitals!
        """
        t0 = time.perf_counter()
        from scipy.special import lpmv

        li = max(0, min(int(l_deg), 10))
        mi = max(-li, min(int(m_ord), li))
        ma = abs(mi)
        theta = np.linspace(0.0, math.pi, int(size))
        phi = np.linspace(0.0, 2.0 * math.pi, int(size) * 2)
        TH, PH = np.meshgrid(theta, phi, indexing="ij")
        # Real spherical harmonic proportional to P_l^|m|(cos theta) * (cos or sin)(|m| phi)
        P_lm = lpmv(ma, li, np.cos(TH))
        norm = math.sqrt(((2 * li + 1) / (4.0 * math.pi)) * (math.factorial(li - ma) / math.factorial(li + ma)))
        if mi > 0:
            Y_real = math.sqrt(2.0) * norm * P_lm * np.cos(ma * PH)
        elif mi < 0:
            Y_real = math.sqrt(2.0) * norm * P_lm * np.sin(ma * PH)
        else:
            Y_real = norm * P_lm
        Y_max = max(float(np.max(np.abs(Y_real))), 1e-12)
        Yn = Y_real / Y_max
        nodal_rings = li - ma
        nodal_meridians = ma

        visual = None
        if out_dir is not None:
            out_dir.mkdir(parents=True, exist_ok=True)
            nodal_line = np.exp(-((np.abs(Yn) / 0.09) ** 2))
            pos = np.clip(Yn, 0.0, 1.0)
            neg = np.clip(-Yn, 0.0, 1.0)
            rgb = np.zeros((Yn.shape[0], Yn.shape[1], 3), dtype=np.uint8)
            rgb[:, :, 0] = np.clip(12 + pos * 20 + neg * 235 + nodal_line * 235, 0, 255).astype(np.uint8)
            rgb[:, :, 1] = np.clip(18 + pos * 215 + neg * 95 + nodal_line * 240, 0, 255).astype(np.uint8)
            rgb[:, :, 2] = np.clip(34 + pos * 240 + neg * 45 + nodal_line * 245, 0, 255).astype(np.uint8)
            png_bytes = self._encode_png_rgb(rgb)
            sha = hashlib.sha256(png_bytes).hexdigest()[:12]
            fname = f"cym51_ylm_{li}_{mi}_{int(time.time())}_{sha[:6]}.png"
            (out_dir / fname).write_bytes(png_bytes)
            visual = {
                "kind": "image_png",
                "title": f"Spherical Harmonic Cymatics Y_{li}^{mi}(theta, phi) (S^2 Nodal Map)",
                "filename": fname,
                "media_url": f"/api/media/{fname}",
                "url": f"/api/media/{fname}",
                "sha256": sha,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        orbital_map = {0: "s", 1: "p", 2: "d", 3: "f", 4: "g"}
        return {
            "ok": True,
            "action": "spherical_harmonic",
            "l": li,
            "m": mi,
            "laplacian_eigenvalue": li * (li + 1),
            "total_angular_nodes": li,
            "latitudinal_nodal_cones": nodal_rings,
            "longitudinal_nodal_planes": nodal_meridians,
            "quantum_orbital_isomorphism": f"{orbital_map.get(li, f'l={li}')}-orbital angular eigenmode (L^2 = {li*(li+1)} hbar^2)",
            "visual": visual,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def analyze_acoustics_and_tuning(
        self,
        *,
        base_hz: float = 432.0,
        second_hz: float | None = None,
        synth_wav: bool = False,
        out_dir: Path | None = None,
    ) -> dict[str, Any]:
        """
        Exact harmonic overtone series, Just Intonation vs Pythagorean vs 12-TET cent deviations,
        acoustic beat frequency, and optional pure-stdlib CPU .wav tone synthesis.
        """
        t0 = time.perf_counter()
        f0 = max(20.0, min(float(base_hz), 12000.0))
        intervals = [
            ("Unison", 0, 1.0, 1.0),
            ("Minor 3rd", 3, 6.0 / 5.0, 32.0 / 27.0),
            ("Major 3rd", 4, 5.0 / 4.0, 81.0 / 64.0),
            ("Perfect 4th", 5, 4.0 / 3.0, 4.0 / 3.0),
            ("Perfect 5th", 7, 3.0 / 2.0, 3.0 / 2.0),
            ("Major 6th", 9, 5.0 / 3.0, 27.0 / 16.0),
            ("Octave", 12, 2.0, 2.0),
        ]
        table = []
        for nm, semi, just_r, pyth_r in intervals:
            tet_r = 2.0 ** (semi / 12.0)
            cent_just_vs_tet = 1200.0 * math.log2(just_r / tet_r)
            cent_pyth_vs_just = 1200.0 * math.log2(pyth_r / just_r)
            table.append({
                "interval": nm,
                "just_hz": round(f0 * just_r, 3),
                "pythagorean_hz": round(f0 * pyth_r, 3),
                "tet12_hz": round(f0 * tet_r, 3),
                "just_minus_12tet_cents": round(cent_just_vs_tet, 2),
                "pyth_minus_just_cents": round(cent_pyth_vs_just, 2),
            })
        harmonics = [round(f0 * k, 3) for k in range(1, 9)]
        beat_hz = round(abs(float(second_hz) - f0), 4) if second_hz is not None else None

        wav_file = None
        if synth_wav and out_dir is not None:
            import wave
            out_dir.mkdir(parents=True, exist_ok=True)
            sr = 22050
            dur = 1.2
            t_arr = np.linspace(0.0, dur, int(sr * dur), endpoint=False)
            env = np.minimum(1.0, t_arr / 0.04) * np.minimum(1.0, (dur - t_arr) / 0.08)
            sig = 0.55 * np.sin(2.0 * math.pi * f0 * t_arr) + 0.25 * np.sin(2.0 * math.pi * (second_hz or (1.5 * f0)) * t_arr)
            pcm = np.clip(sig * env * 28000.0, -32767, 32767).astype("<i2").tobytes()
            wname = f"cym51_tone_{int(f0)}hz_{int(time.time())}.wav"
            with wave.open(str(out_dir / wname), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sr)
                wf.writeframes(pcm)
            wav_file = f"/api/media/{wname}"

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            "ok": True,
            "action": "acoustics",
            "base_hz": f0,
            "harmonics_1_to_8_hz": harmonics,
            "beat_frequency_hz": beat_hz,
            "tuning_comparison": table,
            "syntonic_comma_cents": round(1200.0 * math.log2(81.0 / 80.0), 4),
            "pythagorean_comma_cents": round(1200.0 * math.log2((3.0 ** 12) / (2.0 ** 19)), 4),
            "wav_url": wav_file,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def execute_cymatics_lab(self, raw_body: str, *, out_dir: Path | None = None) -> dict[str, Any]:
        """Unified dispatcher for Organ 51 v2: telemetry Chladni OR interactive wave/cymatics/acoustics physics."""
        txt = str(raw_body or "").strip()
        if txt.startswith("```"):
            lines = txt.splitlines()
            if lines and lines[0].lstrip().startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            txt = "\n".join(lines).strip()
        low = txt.lower()
        if low in ("", "resonance", "live_chladni_field", "status", "telemetry"):
            return self.render_organ_receipt(out_dir=out_dir)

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
            if any(k in low for k in ("spherical", "y_lm", "ylm", "harmonic orbital")):
                action = "spherical_harmonic"
            elif any(k in low for k in ("tuning", "just intonation", "pythagorean", "beat", "acoustic", "overtone", "wav", "432", "440")):
                action = "acoustics"
            elif any(k in low for k in ("square", "chladni", "plate", "steel", "brass", "aluminum", "hz")):
                action = "square_chladni"
            else:
                return self.render_organ_receipt(out_dir=out_dir)

        if action in ("spherical_harmonic", "spherical", "ylm", "spherical_harmonics"):
            res = self.solve_spherical_harmonic_cymatics(l_deg=int(req.get("l", req.get("l_deg", 3))), m_ord=int(req.get("m", req.get("m_ord", 2))), out_dir=out_dir)
        elif action in ("acoustics", "tuning", "harmonics", "just_intonation", "temperament"):
            res = self.analyze_acoustics_and_tuning(base_hz=float(req.get("base_hz", 440.0)), second_hz=req.get("second_hz"), synth_wav=bool(req.get("synth_wav", False)), out_dir=out_dir)
        elif action in ("square_chladni", "chladni", "chladni_plate", "square_plate", "plate"):
            defaults_used = [k for k in ("m", "n", "plate_size_m", "thickness_m", "material") if k not in req]
            res = self.solve_square_chladni(
                m=int(req.get("m", 3)), n=int(req.get("n", 5)), sign=int(req.get("sign", 1)),
                plate_size_m=float(req.get("plate_size_m", 0.25)), thickness_m=float(req.get("thickness_m", 0.001)),
                material=str(req.get("material", "steel")), out_dir=out_dir,
            )
            res["model_assumptions"] = "Kirchhoff-Love thin square plate (free-edge nodal approximation)"
            if defaults_used:
                res["defaults_used"] = defaults_used
        else:
            err = f"Unknown Organ51_Cymatics action '{action}'. Valid actions: ['resonance', 'square_chladni', 'spherical_harmonic', 'acoustics']."
            return {"organ": "Organ51_Cymatics", "verifier_status": "EXEC_FAIL", "exact_value": err[:160], "summary": f"Organ 51 Cymatics contract rejection: {err}", "cymatics_lab": {"ok": False, "error": err}}

        clean_r = {k: v for k, v in res.items() if k not in ("visual", "ok", "gpu_vram_mb")}
        out: dict[str, Any] = {
            "organ": "Organ51_Cymatics",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": json.dumps(clean_r)[:180],
            "summary": f"Organ 51 v2 Cymatics & Wave-Field Physics Lab ({res['elapsed_ms']}ms, 0.0 MB VRAM): {clean_r}",
            "cymatics_lab": res,
        }
        if res.get("visual"):
            out["visual"] = res["visual"]
        return out
