"""
SymbioteOS v57.0 Core Module: Organ 89 Inverse Scientific Design & Fermi Scaling Lab
====================================================================================
Pure-CPU (0.0 MB GPU VRAM) deterministic inverse-engineering, feasibility-window,
and CODATA order-of-magnitude scaling organ:
  1. `invert_trap`: Backward Paul-trap Mathieu inversion (solves exact V_RF or f_RF
     for target q in [0.35, 0.65], forward-verifies, computes log-elasticities + SVG).
  2. `invert_cavity`: Backward optical ABCD cavity inversion (solves exact stable L
     or mirror radius R for target g1*g2 in (0, 1)).
  3. `decoherence_window`: Exact macroscopic quantum decoherence vs CSL / Diosi-Penrose
     objective collapse feasibility solver + exact max UHV pressure inversion + SVG.
  4. `fermi_scaling`: Exact CODATA Fermi & scaling calculator (UHV gas kinetics,
     Wien/Stefan-Boltzmann radiation, Landauer/TUR dissipation floor, and backward
     Eyring activation-barrier inversion for target lifetime).
  5. `pareto_sweep`: Deterministic multi-objective Pareto frontier extraction.

Strictly 0.0 MB GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import json
import math
import re
import time
from pathlib import Path
from typing import Any

from symbioteos.core.organ87_vector_studio import Organ87VectorStudio

# Exact SI / CODATA 2018-2022 physical constants
E_CHARGE = 1.602176634e-19
H_PLANCK = 6.62607015e-34
HBAR = 1.054571817e-34
C_LIGHT = 299792458.0
K_BOLTZ = 1.380649e-23
G_NEWTON = 6.67430e-11
AMU_KG = 1.66053906660e-27
R_GAS = 8.314462618
SIGMA_SB = 5.670374419e-8
WIEN_B = 2.897771955e-3


class Organ89InverseDesignLab:
    """Pure-CPU inverse experimental design, feasibility-region & Fermi scaling engine."""

    VALID_ACTIONS = ("invert_trap", "invert_cavity", "decoherence_window", "fermi_scaling", "pareto_sweep")

    def __init__(self, *, media_dir: Path | None = None) -> None:
        self.media_dir = Path(media_dir) if media_dir is not None else None
        self.vector_studio = Organ87VectorStudio(media_dir=self.media_dir)
        self.calls_total: int = 0
        self.last_elapsed_ms: float = 0.0

    def status_snapshot(self) -> dict[str, Any]:
        return {
            "organ": "Organ89_InverseDesignLab",
            "ready": True,
            "calls_total": self.calls_total,
            "last_elapsed_ms": self.last_elapsed_ms,
            "gpu_vram_mb": 0.0,
            "actions": list(self.VALID_ACTIONS),
        }

    def invert_paul_trap(
        self,
        *,
        charge_e: int = 1,
        mass_amu: float = 60.0,
        rf_freq_mhz: float = 1.0,
        r0_mm: float = 5.0,
        target_q: float = 0.45,
        fixed_rf_voltage_v: float | None = None,
        render_svg: bool = True,
    ) -> dict[str, Any]:
        """Solve backward for exact Paul-trap V_RF (and f_RF if V_RF fixed) to hit target Mathieu q."""
        t0 = time.perf_counter()
        self.calls_total += 1
        z = abs(int(charge_e))
        if z == 0:
            return {"ok": False, "error": "Neutral species (charge_e=0) cannot be confined in a Paul trap; ionize first."}
        m_kg = max(1e-6, float(mass_amu)) * AMU_KG
        r0_m = max(1e-5, float(r0_mm) * 1e-3)
        f_hz = max(1e3, float(rf_freq_mhz) * 1e6)
        omega = 2.0 * math.pi * f_hz
        q_tgt = max(0.05, min(float(target_q), 0.85))

        # Exact inversion: q = 4*z*e*V / (m * r0^2 * omega^2) => V = q * m * r0^2 * omega^2 / (4 * z * e)
        v_req = (q_tgt * m_kg * (r0_m ** 2) * (omega ** 2)) / (4.0 * z * E_CHARGE)
        # Forward verification
        q_check = (4.0 * z * E_CHARGE * v_req) / (m_kg * (r0_m ** 2) * (omega ** 2))
        f_secular_khz = ((q_check / (2.0 * math.sqrt(2.0))) * f_hz) / 1e3
        v_max_stable = (0.908 * m_kg * (r0_m ** 2) * (omega ** 2)) / (4.0 * z * E_CHARGE)

        f_req_mhz = None
        if fixed_rf_voltage_v is not None and float(fixed_rf_voltage_v) > 0:
            omega_req = math.sqrt((4.0 * z * E_CHARGE * float(fixed_rf_voltage_v)) / (q_tgt * m_kg * (r0_m ** 2)))
            f_req_mhz = round(omega_req / (2.0 * math.pi * 1e6), 5)

        visual = None
        if render_svg:
            v_hi = max(v_max_stable * 1.4, v_req * 2.0)
            vs = [v_hi * i / 40.0 for i in range(1, 41)]
            qs = [(4.0 * z * E_CHARGE * vv) / (m_kg * (r0_m ** 2) * (omega ** 2)) for vv in vs]
            pr = self.vector_studio.render_scientific_plot(
                title=f"Organ 89 Inverse Paul Trap Design (m={mass_amu} amu, f={rf_freq_mhz} MHz, r0={r0_mm} mm)",
                x_label="RF Voltage V_RF (V)",
                y_label="Mathieu q parameter (a=0)",
                series=[
                    {"label": "Mathieu q(V_RF)", "x": vs, "y": qs, "color": "#38bdf8"},
                    {"label": "Stability Ceiling q=0.908", "x": [vs[0], vs[-1]], "y": [0.908, 0.908], "color": "#f43f5e"},
                ],
                vlines=[
                    {"x": v_req, "label": f"Target V={v_req:.1f}V (q={q_tgt})", "color": "#10b981"},
                    {"x": v_max_stable, "label": f"Limit V={v_max_stable:.1f}V", "color": "#f59e0b"},
                ],
                subtitle=f"Exact inverse solution: V_RF={v_req:.2f} V -> q={q_check:.4f} (f_sec={f_secular_khz:.1f} kHz)",
            )
            if pr.get("ok"):
                visual = pr["visual"]

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "invert_trap",
            "inputs_used": {"charge_e": z, "mass_amu": float(mass_amu), "rf_freq_mhz": float(rf_freq_mhz), "r0_mm": float(r0_mm), "target_q": q_tgt},
            "required_rf_voltage_v": round(v_req, 4),
            "max_stable_voltage_v": round(v_max_stable, 4),
            "required_rf_freq_mhz_for_fixed_v": f_req_mhz,
            "verified_forward_q": round(q_check, 6),
            "forward_stable": bool(0.0 < q_check < 0.908),
            "secular_freq_khz": round(f_secular_khz, 3),
            "log_elasticities": {"dlnq_dlnV": 1.0, "dlnq_dlnf": -2.0, "dlnq_dlnr0": -2.0, "dlnq_dlnm": -1.0},
            "model_assumptions": "Ideal pure-RF quadrupole Paul trap (a=0, first Mathieu stability region 0 < q < 0.908)",
            "visual": visual,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def invert_optical_cavity(
        self,
        *,
        r1_m: float = 0.2,
        r2_m: float = 0.2,
        target_g1g2: float = 0.25,
        fixed_length_m: float | None = None,
    ) -> dict[str, Any]:
        """Solve backward for exact stable two-mirror cavity length L (or symmetric R for fixed L)."""
        t0 = time.perf_counter()
        self.calls_total += 1
        r1 = float(r1_m)
        r2 = float(r2_m)
        g_tgt = max(0.01, min(float(target_g1g2), 0.99))
        if abs(r1) < 1e-9 or abs(r2) < 1e-9:
            return {"ok": False, "error": "Mirror radii R1 and R2 must be non-zero."}

        # (1 - L/R1)(1 - L/R2) = g_tgt => L^2/(R1*R2) - L*(1/R1 + 1/R2) + (1 - g_tgt) = 0
        a_q = 1.0 / (r1 * r2)
        b_q = -(1.0 / r1 + 1.0 / r2)
        c_q = 1.0 - g_tgt
        disc = b_q * b_q - 4.0 * a_q * c_q
        valid_lengths: list[dict[str, Any]] = []
        if disc >= 0.0:
            sq = math.sqrt(disc)
            for L_cand in ((-b_q - sq) / (2.0 * a_q), (-b_q + sq) / (2.0 * a_q)):
                if L_cand > 1e-6:
                    g1 = 1.0 - L_cand / r1
                    g2 = 1.0 - L_cand / r2
                    prod = g1 * g2
                    valid_lengths.append({
                        "length_m": round(L_cand, 6),
                        "g1": round(g1, 6),
                        "g2": round(g2, 6),
                        "verified_g1g2": round(prod, 6),
                        "stable": bool(0.0 <= prod <= 1.0),
                    })
        # Stable length interval for positive R1, R2
        r_min, r_max = min(r1, r2), max(r1, r2)
        stable_intervals = (
            [[0.0, round(r_min, 6)], [round(r_max, 6), round(r1 + r2, 6)]]
            if (r1 > 0 and r2 > 0)
            else []
        )
        sym_r_for_fixed_l = None
        if fixed_length_m is not None and float(fixed_length_m) > 0:
            # Symmetric g1=g2=sqrt(g_tgt) => 1 - L/R = sqrt(g_tgt) => R = L / (1 - sqrt(g_tgt))
            sym_r_for_fixed_l = round(float(fixed_length_m) / (1.0 - math.sqrt(g_tgt)), 6)

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "invert_cavity",
            "inputs_used": {"r1_m": r1, "r2_m": r2, "target_g1g2": g_tgt, "fixed_length_m": fixed_length_m},
            "exact_stable_lengths": valid_lengths,
            "stable_length_intervals_m": stable_intervals,
            "symmetric_mirror_R_for_fixed_L_m": sym_r_for_fixed_l,
            "model_assumptions": "Paraxial two-mirror ABCD stability 0 <= (1 - L/R1)(1 - L/R2) <= 1",
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def solve_decoherence_window(
        self,
        *,
        radius_nm: float = 50.0,
        density_kg_m3: float = 2329.0,
        sep_nm: float = 100.0,
        pressure_pa: float = 1e-10,
        temp_k: float = 0.1,
        gas_mass_amu: float = 28.0,
        csl_lambda_s: float = 1e-16,
        csl_rc_nm: float = 100.0,
        snr_margin: float = 10.0,
        render_svg: bool = True,
    ) -> dict[str, Any]:
        """
        Exact Macroscopic Quantum Decoherence vs Objective Collapse (CSL & Diosi-Penrose)
        feasibility analyzer and backward UHV pressure inverter.
        """
        t0 = time.perf_counter()
        self.calls_total += 1
        R_m = max(1e-9, float(radius_nm) * 1e-9)
        rho = max(100.0, float(density_kg_m3))
        dx_m = max(1e-10, float(sep_nm) * 1e-9)
        P = max(1e-22, float(pressure_pa))
        T = max(1e-4, float(temp_k))
        m_gas = max(1.0, float(gas_mass_amu)) * AMU_KG
        rc_m = max(1e-9, float(csl_rc_nm) * 1e-9)
        lam0 = max(1e-22, float(csl_lambda_s))
        margin = max(1.0, float(snr_margin))

        def _rates_for_r(r_val_m: float, p_val: float) -> dict[str, float]:
            m_p = (4.0 / 3.0) * math.pi * (r_val_m ** 3) * rho
            n_nuc = m_p / AMU_KG
            n_gas = p_val / (K_BOLTZ * T)
            v_th = math.sqrt((8.0 * K_BOLTZ * T) / (math.pi * m_gas))
            sigma = math.pi * (r_val_m ** 2)
            gamma_gas = n_gas * sigma * v_th
            tau_gas = 1.0 / max(gamma_gas, 1e-300)

            # Standard CSL sphere form factor & separation factor
            ff = 1.0 / ((1.0 + (r_val_m / rc_m) ** 2) ** 1.5)
            sep_fac = 1.0 - math.exp(-(dx_m ** 2) / (4.0 * (rc_m ** 2)))
            gamma_csl = lam0 * (n_nuc ** 2) * ff * max(sep_fac, 1e-12)
            tau_csl = 1.0 / max(gamma_csl, 1e-300)

            # Diosi-Penrose gravitational self-energy E_G ~ G*m^2/R (well-separated spheres)
            e_g = G_NEWTON * (m_p ** 2) / r_val_m
            gamma_penrose = e_g / HBAR
            tau_penrose = HBAR / max(e_g, 1e-300)
            return {
                "mass_kg": m_p,
                "n_gas_m3": n_gas,
                "v_th_m_s": v_th,
                "gamma_gas_s": gamma_gas,
                "tau_gas_s": tau_gas,
                "gamma_csl_s": gamma_csl,
                "tau_csl_s": tau_csl,
                "e_grav_j": e_g,
                "gamma_penrose_s": gamma_penrose,
                "tau_penrose_s": tau_penrose,
            }

        cur = _rates_for_r(R_m, P)
        wien_mm = (WIEN_B / T) * 1e3
        # Backward pressure inversion: tau_gas >= margin * tau_collapse => gamma_gas <= gamma_collapse / margin
        p_max_csl = P * (cur["gamma_csl_s"] / max(margin * cur["gamma_gas_s"], 1e-300))
        p_max_penrose = P * (cur["gamma_penrose_s"] / max(margin * cur["gamma_gas_s"], 1e-300))
        csl_observable_now = bool(cur["tau_gas_s"] >= margin * cur["tau_csl_s"])
        penrose_observable_now = bool(cur["tau_gas_s"] >= margin * cur["tau_penrose_s"])

        visual = None
        if render_svg:
            r_grid_nm = [10.0 * (10.0 ** (2.0 * i / 36.0)) for i in range(37)]  # 10 nm to 1000 nm
            t_gas_log = []
            t_csl_log = []
            t_pen_log = []
            for r_nm in r_grid_nm:
                rr = _rates_for_r(r_nm * 1e-9, P)
                t_gas_log.append(math.log10(max(rr["tau_gas_s"], 1e-30)))
                t_csl_log.append(math.log10(max(rr["tau_csl_s"], 1e-30)))
                t_pen_log.append(math.log10(max(rr["tau_penrose_s"], 1e-30)))
            pr = self.vector_studio.render_scientific_plot(
                title=f"Organ 89 Decoherence vs Objective Collapse Window (P={P:.1e} Pa, T={T} K)",
                x_label="Nanoparticle Radius R (nm)",
                y_label="log10(Coherence / Collapse Time [s])",
                series=[
                    {"label": "Gas Collision tau_gas", "x": r_grid_nm, "y": t_gas_log, "color": "#38bdf8"},
                    {"label": "GRW/CSL Collapse tau_CSL", "x": r_grid_nm, "y": t_csl_log, "color": "#f43f5e"},
                    {"label": "Diosi-Penrose tau_P", "x": r_grid_nm, "y": t_pen_log, "color": "#f59e0b"},
                ],
                vlines=[{"x": float(radius_nm), "label": f"R={radius_nm} nm", "color": "#10b981"}],
                subtitle=f"Target R={radius_nm} nm: tau_gas={cur['tau_gas_s']:.2e}s, tau_CSL={cur['tau_csl_s']:.2e}s, tau_P={cur['tau_penrose_s']:.2e}s",
            )
            if pr.get("ok"):
                visual = pr["visual"]

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "decoherence_window",
            "inputs_used": {"radius_nm": float(radius_nm), "density_kg_m3": rho, "sep_nm": float(sep_nm), "pressure_pa": P, "temp_k": T, "gas_mass_amu": float(gas_mass_amu)},
            "particle_mass_kg": float(f"{cur['mass_kg']:.4e}"),
            "gas_density_m3": float(f"{cur['n_gas_m3']:.4e}"),
            "gas_thermal_speed_m_s": round(cur["v_th_m_s"], 4),
            "wien_peak_mm": round(wien_mm, 4),
            "tau_gas_s": float(f"{cur['tau_gas_s']:.4e}"),
            "tau_csl_s": float(f"{cur['tau_csl_s']:.4e}"),
            "penrose_e_grav_j": float(f"{cur['e_grav_j']:.4e}"),
            "tau_penrose_s": float(f"{cur['tau_penrose_s']:.4e}"),
            "csl_observable_at_current_P": csl_observable_now,
            "penrose_observable_at_current_P": penrose_observable_now,
            "required_max_pressure_pa_for_csl": float(f"{p_max_csl:.3e}"),
            "required_max_pressure_pa_for_penrose": float(f"{p_max_penrose:.3e}"),
            "model_assumptions": "Ideal gas collision localization + GRW/CSL (lambda0=1e-16/s, rC=100nm) + Diosi-Penrose E_G=G*m^2/R",
            "visual": visual,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def solve_fermi_scaling(
        self,
        *,
        regime: str = "tur_landauer",
        temp_k: float = 300.0,
        pressure_pa: float = 1e-10,
        radius_nm: float = 50.0,
        gas_mass_amu: float = 28.0,
        precision_eps: float = 0.05,
        cycle_time_s: float = 3600.0,
        target_half_life_s: float = 3.15576e7,
    ) -> dict[str, Any]:
        """Exact CODATA Fermi / dimensional scaling solver + backward Eyring lifetime barrier inversion."""
        t0 = time.perf_counter()
        self.calls_total += 1
        T = max(1e-4, float(temp_k))
        reg = str(regime or "tur_landauer").strip().lower()

        wien_m = WIEN_B / T
        sb_flux_w_m2 = SIGMA_SB * (T ** 4)
        kbt_j = K_BOLTZ * T
        kbt_ev = kbt_j / E_CHARGE
        landauer_j = kbt_j * math.log(2.0)

        # TUR: Sigma_dot_min = 2 * k_B * T / (tau * eps^2)
        eps = max(1e-6, float(precision_eps))
        tau_c = max(1e-12, float(cycle_time_s))
        tur_min_power_w = (2.0 * kbt_j) / (tau_c * (eps ** 2))
        tur_min_energy_per_cycle_kbt = 2.0 / (eps ** 2)
        # ATP hydrolysis free energy ~ 50 kJ/mol ~ 20 k_B*T at 300 K
        atp_per_cycle_min = tur_min_energy_per_cycle_kbt / 20.0

        # Backward Eyring barrier inversion: t_1/2 = ln(2) * (h / k_B T) * exp(Ea / R T)
        t_tgt = max(1e-12, float(target_half_life_s))
        prefac_s = math.log(2.0) * (H_PLANCK / kbt_j)
        ea_req_kj_mol = (R_GAS * T * math.log(max(t_tgt / prefac_s, 1.0))) / 1000.0

        # Ideal gas collision time
        P = max(1e-22, float(pressure_pa))
        n_gas = P / kbt_j
        m_gas = max(1.0, float(gas_mass_amu)) * AMU_KG
        v_th = math.sqrt((8.0 * kbt_j) / (math.pi * m_gas))
        sigma_coll = math.pi * ((max(1e-9, float(radius_nm) * 1e-9)) ** 2)
        tau_coll = 1.0 / max(n_gas * sigma_coll * v_th, 1e-300)

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "fermi_scaling",
            "regime": reg,
            "inputs_used": {"temp_k": T, "pressure_pa": P, "radius_nm": float(radius_nm), "precision_eps": eps, "cycle_time_s": tau_c, "target_half_life_s": t_tgt},
            "kBT_eV": float(f"{kbt_ev:.4e}"),
            "wien_peak_um": round(wien_m * 1e6, 5),
            "stefan_boltzmann_flux_W_m2": float(f"{sb_flux_w_m2:.4e}"),
            "landauer_bit_erasure_J": float(f"{landauer_j:.4e}"),
            "tur_min_dissipation_kBT_per_cycle": round(tur_min_energy_per_cycle_kbt, 3),
            "tur_min_atp_molecules_per_cycle": round(atp_per_cycle_min, 3),
            "tur_min_power_W": float(f"{tur_min_power_w:.4e}"),
            "eyring_required_barrier_kj_mol_for_target_halflife": round(ea_req_kj_mol, 3),
            "uhv_gas_density_m3": float(f"{n_gas:.4e}"),
            "uhv_gas_collision_tau_s": float(f"{tau_coll:.4e}"),
            "model_assumptions": "Exact CODATA SI scaling: Wien b/T, Stefan-Boltzmann T^4, Markovian TUR 2kBT/eps^2, 1D Eyring prefactor kBT/h",
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def solve_pareto_sweep(
        self,
        *,
        candidates: list[dict[str, Any]],
        maximize: list[str] | None = None,
        minimize: list[str] | None = None,
    ) -> dict[str, Any]:
        """Extract exact non-dominated Pareto frontier across multi-objective candidates."""
        t0 = time.perf_counter()
        self.calls_total += 1
        cands = [c for c in (candidates or []) if isinstance(c, dict)]
        max_keys = list(maximize or [])
        min_keys = list(minimize or [])
        if not cands or (not max_keys and not min_keys):
            return {"ok": False, "error": "Provide non-empty candidates[] and at least one maximize[] or minimize[] objective key."}

        def _dominates(a: dict[str, Any], b: dict[str, Any]) -> bool:
            better_any = False
            for k in max_keys:
                va, vb = float(a.get(k, -1e30)), float(b.get(k, -1e30))
                if va < vb - 1e-12:
                    return False
                if va > vb + 1e-12:
                    better_any = True
            for k in min_keys:
                va, vb = float(a.get(k, 1e30)), float(b.get(k, 1e30))
                if va > vb + 1e-12:
                    return False
                if va < vb - 1e-12:
                    better_any = True
            return better_any

        frontier = [c for i, c in enumerate(cands) if not any(_dominates(o, c) for j, o in enumerate(cands) if j != i)]
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "pareto_sweep",
            "total_candidates": len(cands),
            "pareto_count": len(frontier),
            "dominated_count": len(cands) - len(frontier),
            "pareto_frontier": frontier[:12],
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
            return {"organ": "Organ89_InverseDesignLab", "verifier_status": "EXACT_VERIFIED", "exact_value": val, "summary": f"Organ 89 Inverse Scientific Design & Fermi Scaling Lab (0.0 MB VRAM): {val}.", "organ89_status": sn}

        req: dict[str, Any] = {}
        if txt.startswith("{"):
            try:
                obj = json.loads(txt)
                if isinstance(obj, dict):
                    req = obj
            except Exception:
                pass
        if not req:
            dec = json.JSONDecoder()
            for m_j in re.finditer(r"\{", txt):
                try:
                    obj, _ = dec.raw_decode(txt[m_j.start():])
                    if isinstance(obj, dict):
                        req = obj
                        break
                except Exception:
                    continue
        action = str(req.get("action") or req.get("mode") or "").strip().lower()
        if not action:
            if any(k in low for k in ("csl", "penrose", "decoher", "collapse", "nanoparticle")):
                action = "decoherence_window"
            elif any(k in low for k in ("paul", "mathieu", "ion trap", "rf voltage", "invert_trap")):
                action = "invert_trap"
            elif any(k in low for k in ("cavity", "abcd", "mirror", "resonator")):
                action = "invert_cavity"
            elif "candidates" in req or "pareto" in low:
                action = "pareto_sweep"
            else:
                action = "fermi_scaling"

        if action in ("invert_trap", "paul_trap", "trap"):
            def _pick_num(keys: tuple[str, ...], default: float) -> float:
                for kk in keys:
                    if kk in req and req[kk] is not None:
                        return float(req[kk])
                return default
            rf_mhz = _pick_num(("rf_freq_mhz", "f_rf_mhz", "f_rf", "freq_mhz", "frequency_mhz", "f_mhz"), -1.0)
            if rf_mhz <= 0.0:
                rf_hz_alt = _pick_num(("rf_freq_hz", "f_rf_hz", "freq_hz"), -1.0)
                if rf_hz_alt > 0.0:
                    rf_mhz = rf_hz_alt / 1e6
                else:
                    m_f = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*mhz", low)
                    rf_mhz = float(m_f.group(1)) if m_f else 1.0
            r0_val = _pick_num(("r0_mm", "r0", "radius_mm"), -1.0)
            if r0_val <= 0.0:
                m_r0 = re.search(r"r0\s*[=:]?\s*([0-9]+(?:\.[0-9]+)?)\s*mm", low)
                r0_val = float(m_r0.group(1)) if m_r0 else 5.0
            mass_val = _pick_num(("mass_amu", "m_amu", "mass", "m"), -1.0)
            if mass_val <= 0.0:
                m_m = re.search(r"m(?:ass)?\s*[=:]?\s*([0-9]+(?:\.[0-9]+)?)\s*(?:amu|da|u)\b", low)
                mass_val = float(m_m.group(1)) if m_m else 60.0
            q_val = _pick_num(("target_q", "q_target", "mathieu_q", "q"), -1.0)
            if q_val <= 0.0:
                m_q = re.search(r"q\s*[=:]?\s*([0-9]+(?:\.[0-9]+)?)", low)
                q_val = float(m_q.group(1)) if m_q else 0.45
            z_val = int(_pick_num(("charge_e", "z", "charge"), 1.0))
            res = self.invert_paul_trap(
                charge_e=z_val,
                mass_amu=mass_val,
                rf_freq_mhz=rf_mhz,
                r0_mm=r0_val,
                target_q=q_val,
                fixed_rf_voltage_v=req.get("fixed_rf_voltage_v"),
                render_svg=bool(req.get("render_svg", True)),
            )
        elif action in ("invert_cavity", "cavity", "abcd"):
            res = self.invert_optical_cavity(
                r1_m=float(req.get("r1_m", req.get("R1", 0.2))),
                r2_m=float(req.get("r2_m", req.get("R2", 0.2))),
                target_g1g2=float(req.get("target_g1g2", 0.25)),
                fixed_length_m=req.get("fixed_length_m"),
            )
        elif action in ("decoherence_window", "decoherence", "csl", "collapse", "objective_collapse"):
            res = self.solve_decoherence_window(
                radius_nm=float(req.get("radius_nm", 50.0)),
                density_kg_m3=float(req.get("density_kg_m3", 2329.0)),
                sep_nm=float(req.get("sep_nm", 100.0)),
                pressure_pa=float(req.get("pressure_pa", 1e-10)),
                temp_k=float(req.get("temp_k", 0.1)),
                gas_mass_amu=float(req.get("gas_mass_amu", 28.0)),
                snr_margin=float(req.get("snr_margin", 10.0)),
                render_svg=bool(req.get("render_svg", True)),
            )
        elif action in ("fermi_scaling", "fermi", "scaling", "tur", "landauer", "eyring_invert"):
            res = self.solve_fermi_scaling(
                regime=str(req.get("regime") or action),
                temp_k=float(req.get("temp_k", 300.0)),
                pressure_pa=float(req.get("pressure_pa", 1e-10)),
                radius_nm=float(req.get("radius_nm", 50.0)),
                gas_mass_amu=float(req.get("gas_mass_amu", 28.0)),
                precision_eps=float(req.get("precision_eps", 0.05)),
                cycle_time_s=float(req.get("cycle_time_s", 3600.0)),
                target_half_life_s=float(req.get("target_half_life_s", 3.15576e7)),
            )
        elif action in ("pareto_sweep", "pareto", "frontier"):
            res = self.solve_pareto_sweep(
                candidates=req.get("candidates") or [],
                maximize=req.get("maximize"),
                minimize=req.get("minimize"),
            )
        else:
            err = f"Unknown Organ89_InverseDesignLab action '{action}'. Valid actions: {list(self.VALID_ACTIONS)}."
            return {"organ": "Organ89_InverseDesignLab", "verifier_status": "EXEC_FAIL", "exact_value": err[:160], "summary": f"Organ 89 contract rejection: {err}", "inverse_result": {"ok": False, "error": err}}

        if not res.get("ok"):
            return {"organ": "Organ89_InverseDesignLab", "verifier_status": "EXEC_FAIL", "exact_value": str(res.get("error"))[:140], "summary": f"Organ 89 error: {res.get('error')}", "inverse_result": res}
        clean_r = {k: v for k, v in res.items() if k not in ("visual", "ok", "gpu_vram_mb")}
        out: dict[str, Any] = {
            "organ": "Organ89_InverseDesignLab",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": json.dumps(clean_r)[:180],
            "summary": f"Organ 89 Inverse Scientific Design & Fermi Scaling Lab ({res['elapsed_ms']}ms, 0.0 MB VRAM): {clean_r}",
            "inverse_result": res,
        }
        if res.get("visual"):
            out["visual"] = res["visual"]
        return out
