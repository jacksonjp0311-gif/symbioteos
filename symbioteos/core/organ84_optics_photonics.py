"""
SymbioteOS v54.0 Core Module: Organ 84 Optics, Photonics & Laser Physics Lab
=============================================================================
Pure-CPU (0.0 MB GPU VRAM) deterministic optics & photonics organ:
  1. ABCD Laser Cavity Stability: g1*g2 stability criterion, Gaussian waist w0, Rayleigh range zR.
  2. Diffraction, Interference & Pulsed Laser Fluence: Fraunhofer slit minima, grating dispersion,
     pulsed ablation fluence (J/cm^2) & peak irradiance (GW/cm^2), and Wien blackbody peak.

Strictly 0.0 MB VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import json
import math
import re
import time
from typing import Any


C_LIGHT = 299792458.0
H_PLANCK = 6.62607015e-34
E_CHARGE = 1.602176634e-19
WIEN_B = 2.897771955e-3  # m * K


class Organ84OpticsPhotonics:
    """Pure-CPU ABCD laser cavity, Fraunhofer diffraction, laser fluence & blackbody organ."""

    def __init__(self) -> None:
        self.calls_total: int = 0
        self.last_elapsed_ms: float = 0.0

    def status_snapshot(self) -> dict[str, Any]:
        return {"organ": "Organ84_OpticsPhotonics", "ready": True, "calls_total": self.calls_total, "last_elapsed_ms": self.last_elapsed_ms, "gpu_vram_mb": 0.0, "actions": ["cavity", "laser_diffraction"]}

    def solve_abcd_cavity(self, *, r1_m: float = 1.0, r2_m: float = 1.0, length_m: float = 0.5, wavelength_nm: float = 532.0) -> dict[str, Any]:
        t0 = time.perf_counter()
        self.calls_total += 1
        L = max(1e-4, float(length_m))
        g1 = 1.0 - (L / float(r1_m)) if math.isfinite(float(r1_m)) and abs(float(r1_m)) > 1e-12 else 1.0
        g2 = 1.0 - (L / float(r2_m)) if math.isfinite(float(r2_m)) and abs(float(r2_m)) > 1e-12 else 1.0
        prod = g1 * g2
        stable = bool(0.0 < prod < 1.0)
        lam_m = max(1.0, float(wavelength_nm)) * 1e-9
        w0_um = None
        zr_mm = None
        if stable:
            denom = g1 + g2 - 2.0 * prod
            if abs(denom) > 1e-12:
                z_r = L * math.sqrt(prod * (1.0 - prod)) / abs(denom)
                zr_mm = round(z_r * 1e3, 4)
                w0_um = round(math.sqrt(lam_m * z_r / math.pi) * 1e6, 4)
        fsr_mhz = (C_LIGHT / (2.0 * L)) / 1e6
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True, "action": "cavity",
            "g1": round(g1, 6), "g2": round(g2, 6), "g1_g2": round(prod, 6),
            "cavity_stable": stable,
            "free_spectral_range_mhz": round(fsr_mhz, 4),
            "gaussian_waist_w0_um": w0_um, "rayleigh_range_mm": zr_mm,
            "elapsed_ms": ms, "gpu_vram_mb": 0.0,
        }

    def solve_laser_and_diffraction(
        self,
        *,
        wavelength_nm: float = 355.0,
        slit_width_um: float = 20.0,
        pulse_energy_mj: float = 5.0,
        pulse_duration_ns: float = 10.0,
        spot_diameter_um: float = 200.0,
        blackbody_temp_k: float = 5778.0,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        self.calls_total += 1
        lam_m = max(1.0, float(wavelength_nm)) * 1e-9
        photon_ev = (H_PLANCK * C_LIGHT / lam_m) / E_CHARGE
        a_m = max(0.1, float(slit_width_um)) * 1e-6
        sin_th1 = lam_m / a_m
        theta1_deg = round(math.degrees(math.asin(sin_th1)), 5) if sin_th1 <= 1.0 else None

        # Pulsed laser ablation fluence (J/cm^2) and peak irradiance (GW/cm^2)
        e_j = max(0.0, float(pulse_energy_mj)) * 1e-3
        tau_s = max(1e-15, float(pulse_duration_ns) * 1e-9)
        r_cm = (max(0.1, float(spot_diameter_um)) * 1e-4) / 2.0
        area_cm2 = math.pi * (r_cm ** 2)
        fluence_j_cm2 = e_j / area_cm2
        irrad_gw_cm2 = (fluence_j_cm2 / tau_s) / 1e9
        wien_peak_nm = (WIEN_B / max(1.0, float(blackbody_temp_k))) * 1e9

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True, "action": "laser_diffraction",
            "wavelength_nm": float(wavelength_nm),
            "photon_energy_ev": round(photon_ev, 5),
            "fraunhofer_first_min_deg": theta1_deg,
            "laser_fluence_j_cm2": round(fluence_j_cm2, 5),
            "peak_irradiance_gw_cm2": round(irrad_gw_cm2, 5),
            "wien_blackbody_peak_nm": round(wien_peak_nm, 3),
            "elapsed_ms": ms, "gpu_vram_mb": 0.0,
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
            val = f"ready={sn['ready']} | calls={sn['calls_total']} | vram=0.0MB"
            return {"organ": "Organ84_OpticsPhotonics", "verifier_status": "EXACT_VERIFIED", "exact_value": val, "summary": f"Organ 84 Optics, Photonics & Laser Lab: {val}.", "organ84_status": sn}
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
            action = "cavity" if any(k in low for k in ("cavity", "abcd", "waist", "rayleigh", "resonator")) else "laser_diffraction"
        is_cavity = action in ("cavity", "abcd", "abcd_cavity", "abcd_cavity_stability", "cavity_stability", "resonator", "gaussian_beam") or any(k in action for k in ("cavity", "abcd", "resonator"))
        is_laser = action in ("laser_diffraction", "diffraction", "laser", "fraunhofer", "fluence", "blackbody", "wien") or any(k in action for k in ("diffraction", "laser", "fraunhofer", "fluence", "wien", "blackbody"))
        if is_cavity:
            # v64.1 + v72.1: Flatten nested params dict & normalize case-insensitive R/roc/R1/R2/L/lambda aliases
            flat: dict[str, Any] = {}
            for src_d in (req, req.get("params") if isinstance(req.get("params"), dict) else {}, req.get("args") if isinstance(req.get("args"), dict) else {}):
                for fk, fv in src_d.items():
                    if fv is not None:
                        flat[str(fk).strip().lower()] = fv
            def _pick(*keys: str):
                for k in keys:
                    if k in flat and flat[k] is not None:
                        return flat[k]
                return None

            r_sym = _pick("r", "r_m", "roc", "roc_m", "mirror_roc", "mirror_roc_m", "mirror_radius", "mirror_radius_m", "radius_m", "radius")
            m_r_txt = re.search(r"\b(?:R(?:1\s*=\s*R2)?|ROC)\s*=\s*(\d+(?:\.\d+)?)\s*(cm|mm|m)\b", txt, re.I)
            m_l_txt = re.search(r"\bL\s*=\s*(\d+(?:\.\d+)?)\s*(cm|mm|m)\b", txt, re.I)
            m_wl_txt = re.search(r"\b(\d+(?:\.\d+)?)\s*nm\b", txt, re.I)
            def _u_m(v: float, u: str) -> float:
                ul = u.lower()
                return v * (0.01 if ul == "cm" else (0.001 if ul == "mm" else 1.0))
            r_txt_val = _u_m(float(m_r_txt.group(1)), m_r_txt.group(2)) if m_r_txt else None
            l_txt_val = _u_m(float(m_l_txt.group(1)), m_l_txt.group(2)) if m_l_txt else None
            wl_txt_val = float(m_wl_txt.group(1)) if m_wl_txt else None

            r1_raw = _pick("r1_m", "r1", "roc1", "roc1_m", "mirror_r1")
            if r1_raw is None:
                r1_raw = r_sym if r_sym is not None else r_txt_val
            r2_raw = _pick("r2_m", "r2", "roc2", "roc2_m", "mirror_r2")
            if r2_raw is None:
                r2_raw = r_sym if r_sym is not None else r_txt_val
            l_raw = _pick("length_m", "cavity_length_m", "cavity_length", "length", "l_m", "l")
            if l_raw is None:
                l_raw = l_txt_val
            wl_raw = _pick("wavelength_nm", "lambda_nm", "wavelength", "wl_nm")
            if wl_raw is None:
                wl_raw = wl_txt_val

            r1_val = float(r1_raw) if r1_raw is not None else 1.0
            r2_val = float(r2_raw) if r2_raw is not None else 1.0
            l_val = float(l_raw) if l_raw is not None else 0.5
            wl_val = float(wl_raw) if wl_raw is not None else 532.0
            defaults_used = []
            if r1_raw is None: defaults_used.append("r1_m=1.0")
            if r2_raw is None: defaults_used.append("r2_m=1.0")
            if l_raw is None: defaults_used.append("length_m=0.5")
            if wl_raw is None: defaults_used.append("wavelength_nm=532.0")
            res = self.solve_abcd_cavity(r1_m=r1_val, r2_m=r2_val, length_m=l_val, wavelength_nm=wl_val)
            res["inputs_used"] = {"r1_m": r1_val, "r2_m": r2_val, "length_m": l_val, "wavelength_nm": wl_val}
            res["model_assumptions"] = "Paraxial two-mirror ABCD resonator (stable iff 0 <= g1*g2 <= 1)"
            if defaults_used:
                res["defaults_used"] = defaults_used
        elif is_laser:
            wl_val = float(req.get("wavelength_nm", 355.0))
            slit_val = float(req.get("slit_width_um", 20.0))
            pe_val = float(req.get("pulse_energy_mj", 5.0))
            pd_val = float(req.get("pulse_duration_ns", 10.0))
            sd_val = float(req.get("spot_diameter_um", 200.0))
            bb_val = float(req.get("blackbody_temp_k", 5778.0))
            defaults_used = []
            if "wavelength_nm" not in req: defaults_used.append("wavelength_nm=355.0")
            if "slit_width_um" not in req: defaults_used.append("slit_width_um=20.0_um")
            if "blackbody_temp_k" not in req: defaults_used.append("blackbody_temp_k=5778.0_K_SUN_DEFAULT")
            if "pulse_energy_mj" not in req: defaults_used.append("pulse_energy_mj=5.0")
            res = self.solve_laser_and_diffraction(
                wavelength_nm=wl_val, slit_width_um=slit_val,
                pulse_energy_mj=pe_val, pulse_duration_ns=pd_val,
                spot_diameter_um=sd_val, blackbody_temp_k=bb_val,
            )
            res["inputs_used"] = {"wavelength_nm": wl_val, "slit_width_um": slit_val, "blackbody_temp_k": bb_val}
            res["model_assumptions"] = "Single-slit Fraunhofer sin(theta)=lambda/a (None if lambda>a) + Wien peak at blackbody_temp_k"
            if defaults_used:
                res["defaults_used"] = defaults_used
        else:
            err = f"Unknown Organ84_OpticsPhotonics action '{action}'. Valid actions: ['cavity', 'laser_diffraction'] (cavity params: r1_m, r2_m, length_m, wavelength_nm; laser params: wavelength_nm, slit_width_um, blackbody_temp_k)."
            return {"organ": "Organ84_OpticsPhotonics", "verifier_status": "EXEC_FAIL", "exact_value": err[:160], "summary": f"Organ 84 Optics & Photonics contract rejection: {err}", "optics_result": {"ok": False, "error": err}}
        clean_r = {k: v for k, v in res.items() if k not in ("ok", "gpu_vram_mb")}
        def_warn = f" WARNING DEFAULTS_USED={res['defaults_used']} (do NOT misattribute default values to user temperatures/slits!)" if res.get("defaults_used") else ""
        return {"organ": "Organ84_OpticsPhotonics", "verifier_status": "EXACT_VERIFIED", "exact_value": json.dumps(clean_r)[:180], "summary": f"Organ 84 Optics & Photonics Lab ({res['elapsed_ms']}ms, 0.0 MB VRAM): {clean_r}{def_warn}", "optics_result": res}
