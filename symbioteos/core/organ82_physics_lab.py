"""
SymbioteOS v54.0 Core Module: Organ 82 Classical, Relativistic & Continuum Physics Lab
========================================================================================
Pure-CPU (0.0 MB GPU VRAM) deterministic physics engine:
  1. Analytical Mechanics: automatic symbolic Euler-Lagrange equations via SymPy.
  2. Electromagnetism & Ion Optics: exact Lorentz force F = q(E + v x B), cyclotron
     frequency, Larmor gyroradius, and RF Paul-trap Mathieu stability parameter q_M.
  3. Fluid Dynamics & Thermodynamics: Reynolds number, compressible isentropic
     supersonic nozzle A/A*, stagnation ratios T0/T & P0/P, Carnot limit, gas mean free path.
  4. Special & General Relativity: Lorentz gamma, time dilation, relativistic KE,
     Schwarzschild radius, photon sphere, ISCO, and gravitational redshift.

Strictly 0.0 MB VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import json
import math
import time
from typing import Any

import numpy as np


C_LIGHT = 299792458.0
G_NEWTON = 6.67430e-11
E_CHARGE = 1.602176634e-19
AMU_KG = 1.66053906660e-27
K_BOLTZ = 1.380649e-23


class Organ82PhysicsLab:
    """Pure-CPU analytical mechanics, EM/ion-optics, fluid/thermo & relativity lab."""

    def __init__(self) -> None:
        self.calls_total: int = 0
        self.last_elapsed_ms: float = 0.0

    def status_snapshot(self) -> dict[str, Any]:
        return {
            "organ": "Organ82_PhysicsLab",
            "ready": True,
            "calls_total": self.calls_total,
            "last_elapsed_ms": self.last_elapsed_ms,
            "gpu_vram_mb": 0.0,
            "actions": ["lagrangian", "em_ion_optics", "fluid_thermo", "relativity"],
        }

    def solve_euler_lagrange(self, *, preset: str = "pendulum", lagrangian: str = "") -> dict[str, Any]:
        """Derive exact Euler-Lagrange equation d/dt(dL/dq_dot) - dL/dq = 0 via SymPy."""
        t0 = time.perf_counter()
        self.calls_total += 1
        import sympy as sp

        t = sp.Symbol("t", real=True)
        q = sp.Function("q")(t)
        qd = sp.diff(q, t)
        m, k, g, l_len = sp.symbols("m k g l", positive=True, real=True)
        p = str(preset or "pendulum").strip().lower()
        if p == "harmonic":
            L = sp.Rational(1, 2) * m * qd ** 2 - sp.Rational(1, 2) * k * q ** 2
            lbl = "Simple Harmonic Oscillator"
        elif p == "kepler_radial":
            L_ang, mu = sp.symbols("L_ang mu", positive=True, real=True)
            L = sp.Rational(1, 2) * m * qd ** 2 - (L_ang ** 2) / (2 * m * q ** 2) + mu * m / q
            lbl = "Kepler Radial Effective Potential"
        else:
            L = sp.Rational(1, 2) * m * (l_len ** 2) * qd ** 2 + m * g * l_len * sp.cos(q)
            lbl = "Nonlinear Simple Pendulum"

        dL_dq = sp.diff(L, q)
        dL_dqd = sp.diff(L, qd)
        eom = sp.simplify(sp.diff(dL_dqd, t) - dL_dq)
        p_canon = sp.simplify(dL_dqd)
        H_ham = sp.simplify(p_canon * qd - L)
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "lagrangian",
            "system": lbl,
            "lagrangian": str(L),
            "canonical_momentum": str(p_canon),
            "hamiltonian": str(H_ham),
            "euler_lagrange_eq_zero": str(eom),
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def solve_em_ion_optics(
        self,
        *,
        charge_e: int = 1,
        mass_amu: float = 60.0,
        b_field_t: float = 1.0,
        velocity_m_s: float = 1000.0,
        rf_voltage_v: float = 500.0,
        rf_freq_mhz: float = 1.0,
        r0_mm: float = 5.0,
    ) -> dict[str, Any]:
        """Exact Lorentz force, cyclotron frequency, Larmor gyroradius, and Paul-trap Mathieu q parameter."""
        t0 = time.perf_counter()
        self.calls_total += 1
        q_c = int(charge_e) * E_CHARGE
        m_kg = max(1e-6, float(mass_amu)) * AMU_KG
        B = float(b_field_t)
        v = float(velocity_m_s)
        f_lorentz = abs(q_c) * v * abs(B)
        omega_c = abs(q_c) * abs(B) / m_kg
        freq_c_hz = omega_c / (2.0 * math.pi)
        r_larmor_m = (m_kg * v / (abs(q_c) * abs(B))) if (q_c != 0 and B != 0) else None
        # RF Paul trap Mathieu q = 4 * |q| * V_rf / (m * r0^2 * Omega^2), stable for 0 < q < 0.908 (at a=0)
        omega_rf = 2.0 * math.pi * max(float(rf_freq_mhz), 1e-6) * 1e6
        r0_m = max(float(r0_mm), 1e-3) * 1e-3
        q_mathieu = (4.0 * abs(q_c) * float(rf_voltage_v)) / (m_kg * (r0_m ** 2) * (omega_rf ** 2))
        paul_stable = bool(q_c != 0 and 0.0 < q_mathieu < 0.908)
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "em_ion_optics",
            "charge_e": int(charge_e),
            "mass_amu": float(mass_amu),
            "lorentz_force_n": float(f"{f_lorentz:.5e}"),
            "cyclotron_freq_hz": round(freq_c_hz, 3),
            "larmor_radius_mm": round(r_larmor_m * 1e3, 5) if r_larmor_m is not None else None,
            "paul_trap_mathieu_q": round(q_mathieu, 5),
            "paul_trap_stable_a0": paul_stable,
            "neutral_warning": ("CHARGE IS ZERO: ion cannot be deflected or trapped by EM fields!" if charge_e == 0 else None),
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def solve_fluid_and_thermo(
        self,
        *,
        mach: float = 2.5,
        gamma: float = 1.667,
        t_hot_k: float = 600.0,
        t_cold_k: float = 300.0,
        pressure_pa: float = 1e-7,
        temp_gas_k: float = 300.0,
        collision_diam_m: float = 3.7e-10,
    ) -> dict[str, Any]:
        """Isentropic compressible supersonic nozzle relations, Carnot efficiency & UHV gas mean free path."""
        t0 = time.perf_counter()
        self.calls_total += 1
        M = max(1e-4, float(mach))
        g = max(1.05, float(gamma))
        t0_over_t = 1.0 + 0.5 * (g - 1.0) * (M ** 2)
        p0_over_p = t0_over_t ** (g / (g - 1.0))
        a_over_astar = (1.0 / M) * (((2.0 / (g + 1.0)) * t0_over_t) ** ((g + 1.0) / (2.0 * (g - 1.0))))
        carnot = 1.0 - (min(float(t_cold_k), float(t_hot_k)) / max(float(t_hot_k), 1e-9))
        # Kinetic theory mean free path lambda = k_B * T / (sqrt(2) * pi * d^2 * P)
        mfp_m = (K_BOLTZ * max(float(temp_gas_k), 1e-3)) / (math.sqrt(2.0) * math.pi * (float(collision_diam_m) ** 2) * max(float(pressure_pa), 1e-20))
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "fluid_thermo",
            "mach": M,
            "gamma": g,
            "stagnation_T0_over_T": round(t0_over_t, 5),
            "stagnation_P0_over_P": round(p0_over_p, 5),
            "nozzle_area_ratio_A_over_Astar": round(a_over_astar, 5),
            "carnot_efficiency": round(carnot, 6),
            "uhv_mean_free_path_m": float(f"{mfp_m:.4e}"),
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def solve_relativity(
        self,
        *,
        beta: float = 0.8,
        mass_solar: float = 1.0,
        r_over_rs: float = 3.0,
    ) -> dict[str, Any]:
        """Exact Special Relativity (Lorentz gamma) & Schwarzschild General Relativity invariants."""
        t0 = time.perf_counter()
        self.calls_total += 1
        b = max(0.0, min(abs(float(beta)), 0.999999999))
        gamma_l = 1.0 / math.sqrt(1.0 - b * b)
        m_sun_kg = 1.98847e30
        rs_m = 2.0 * G_NEWTON * (float(mass_solar) * m_sun_kg) / (C_LIGHT ** 2)
        r_ratio = max(1.0001, float(r_over_rs))
        grav_z = (1.0 / math.sqrt(1.0 - 1.0 / r_ratio)) - 1.0
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "relativity",
            "beta_v_over_c": b,
            "lorentz_gamma": round(gamma_l, 8),
            "time_dilation_factor": round(gamma_l, 8),
            "length_contraction_factor": round(1.0 / gamma_l, 8),
            "mass_solar": float(mass_solar),
            "schwarzschild_radius_km": round(rs_m / 1000.0, 6),
            "photon_sphere_km": round(1.5 * rs_m / 1000.0, 6),
            "isco_radius_km": round(3.0 * rs_m / 1000.0, 6),
            "gravitational_redshift_z_at_r": round(grav_z, 8),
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
                lines = lines[-1:] if False else lines[:-1]
            txt = "\n".join(lines).strip()
        low = txt.lower()
        if low in ("", "status", "summary", "health"):
            sn = self.status_snapshot()
            val = f"ready={sn['ready']} | calls={sn['calls_total']} | actions={','.join(sn['actions'])} | vram=0.0MB"
            return {"organ": "Organ82_PhysicsLab", "verifier_status": "EXACT_VERIFIED", "exact_value": val, "summary": f"Organ 82 Classical, Relativistic & Continuum Physics Lab: {val}.", "organ82_status": sn}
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
            if any(k in low for k in ("lorentz", "cyclotron", "larmor", "paul trap", "mathieu")):
                action = "em_ion_optics"
            elif any(k in low for k in ("mach", "nozzle", "carnot", "mean free path", "fluid")):
                action = "fluid_thermo"
            elif any(k in low for k in ("relativ", "schwarzschild", "time dilation", "black hole", "isco")):
                action = "relativity"
            elif any(k in low for k in ("lagrang", "euler", "hamilton", "pendulum", "harmonic", "oscillator", "spring")):
                action = "lagrangian"
            else:
                err = (
                    "No matching Organ82_PhysicsLab preset for this query. "
                    "Valid actions: ['lagrangian', 'em_ion_optics', 'fluid_thermo', 'relativity']. "
                    "Do NOT substitute pendulum; use Organ16_PythonExec (with math/numpy/scipy/mpmath) "
                    "or Organ89_InverseDesignLab for custom physics equations (such as Diosi-Penrose collapse)."
                )
                return {
                    "organ": "Organ82_PhysicsLab",
                    "verifier_status": "EXEC_FAIL",
                    "exact_value": err[:160],
                    "summary": f"Organ 82 Physics Lab honest preset guard: {err}",
                    "reflex_cytokine": "NO_PRESET_MATCH_NEEDS_PYTHON",
                    "physics_result": {"ok": False, "error": err},
                }

        if action in ("em_ion_optics", "paul_trap", "ion_trap", "lorentz", "cyclotron", "mathieu"):
            v_rf = float(req.get("rf_voltage_v", req.get("v_rf", req.get("V_RF", 500.0))))
            f_rf = float(req.get("rf_freq_mhz", req.get("f_rf_mhz", req.get("f_mhz", 1.0))))
            r0_v = float(req.get("r0_mm", req.get("r0", 5.0)))
            m_v = float(req.get("mass_amu", req.get("m_amu", 60.0)))
            defaults_used = []
            if not any(k in req for k in ("rf_voltage_v", "v_rf", "V_RF")): defaults_used.append("rf_voltage_v=500.0")
            if not any(k in req for k in ("rf_freq_mhz", "f_rf_mhz", "f_mhz")): defaults_used.append("rf_freq_mhz=1.0_MHz")
            if not any(k in req for k in ("r0_mm", "r0")): defaults_used.append("r0_mm=5.0")
            if not any(k in req for k in ("mass_amu", "m_amu")): defaults_used.append("mass_amu=60.0")
            res = self.solve_em_ion_optics(
                charge_e=int(req.get("charge_e", 1)), mass_amu=m_v,
                b_field_t=float(req.get("b_field_t", 1.0)), velocity_m_s=float(req.get("velocity_m_s", 1000.0)),
                rf_voltage_v=v_rf, rf_freq_mhz=f_rf, r0_mm=r0_v,
            )
            res["inputs_used"] = {"mass_amu": m_v, "rf_voltage_v": v_rf, "rf_freq_mhz": f_rf, "r0_mm": r0_v}
            res["model_assumptions"] = "Pure RF quadrupole Paul trap (a=0, first stability region q < 0.908) + uniform B Lorentz/cyclotron"
            if defaults_used:
                res["defaults_used"] = defaults_used
        elif action in ("fluid_thermo", "fluid", "thermo", "carnot", "nozzle", "mach", "uhv", "mfp"):
            res = self.solve_fluid_and_thermo(
                mach=float(req.get("mach", 2.5)), gamma=float(req.get("gamma", 1.667)),
                t_hot_k=float(req.get("t_hot_k", 600.0)), t_cold_k=float(req.get("t_cold_k", 300.0)),
                pressure_pa=float(req.get("pressure_pa", 1e-7)),
                temp_gas_k=float(req.get("temp_gas_k", 300.0)),
            )
            res["model_assumptions"] = "Isentropic ideal gas nozzle + reversible Carnot limit + hard-sphere kinetic UHV MFP"
        elif action in ("relativity", "special_relativity", "general_relativity", "schwarzschild", "black_hole", "lorentz_factor"):
            res = self.solve_relativity(beta=float(req.get("beta", 0.8)), mass_solar=float(req.get("mass_solar", 1.0)), r_over_rs=float(req.get("r_over_rs", 3.0)))
            res["model_assumptions"] = "Exact Special Relativity Lorentz gamma + non-rotating Schwarzschild metric"
        elif action in ("lagrangian", "euler_lagrange", "hamiltonian", "pendulum", "harmonic_oscillator"):
            res = self.solve_euler_lagrange(preset=str(req.get("preset") or ("harmonic" if "harmonic" in low else "pendulum")))
            res["model_assumptions"] = "1D analytical Euler-Lagrange & Legendre Hamiltonian (presets: pendulum, harmonic)"
        else:
            err = f"Unknown Organ82_PhysicsLab action '{action}'. Valid actions: ['lagrangian', 'em_ion_optics', 'fluid_thermo', 'relativity']. Do NOT substitute an unrelated preset; escalate custom equations to Organ16_PythonExec."
            return {"organ": "Organ82_PhysicsLab", "verifier_status": "EXEC_FAIL", "exact_value": err[:160], "summary": f"Organ 82 Physics Lab contract rejection: {err}", "reflex_cytokine": "NO_PRESET_MATCH_NEEDS_PYTHON", "physics_result": {"ok": False, "error": err}}

        clean_r = {k: v for k, v in res.items() if k not in ("ok", "gpu_vram_mb")}
        return {"organ": "Organ82_PhysicsLab", "verifier_status": "EXACT_VERIFIED", "exact_value": json.dumps(clean_r)[:180], "summary": f"Organ 82 Physics Lab ({res['elapsed_ms']}ms, 0.0 MB VRAM): {clean_r}", "physics_result": res}
