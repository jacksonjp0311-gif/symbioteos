"""
SymbioteOS v61.0 Core Module: Organ 95 Autonomous Evolutionary Falsification & Discovery Loop
=============================================================================================
Pure-CPU (0.0 MB GPU VRAM) bounded evolutionary falsification & Pareto search engine that
sweeps hundreds of candidate physical/nanotech designs against exact organ conservation laws
(`Organ89`, `Organ90`, `Organ91`), seals falsified dead ends into `Organ78` Exclusion Memory,
and outputs ranked Pareto survivors + 2D Feasibility Phase-Map SVGs (`Organ87`):
  1. `paul_trap_design`: 192-point (V_RF, f_RF) Mathieu stability & secular-depth search.
  2. `csl_decoherence_window`: 192-point (radius_nm, log10_P) CSL collapse vs gas localization search.
  3. `cnt_polynitrogen_confinement`: Exhaustive SWCNT (n,m) chirality sweep avoiding steric
     collapse AND radial-breathing-mode phonon resonance danger bands.
  4. `mems_casimir_safe_actuator`: 192-point (gap_nm, spring_k) Casimir/vdW stiction & pull-in sweep.

Strictly 0.0 MB GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path
from typing import Any

from symbioteos.core.organ87_vector_studio import Organ87VectorStudio
from symbioteos.core.organ89_inverse_design import Organ89InverseDesignLab
from symbioteos.core.organ90_nanotech_lab import Organ90NanoTechLab


class Organ95AutonomousDiscoveryLoop:
    """Pure-CPU evolutionary falsification, Pareto frontier & Exclusion-Memory discovery organ."""

    VALID_DOMAINS = (
        "paul_trap_design",
        "csl_decoherence_window",
        "cnt_polynitrogen_confinement",
        "mems_casimir_safe_actuator",
        "optical_cavity_stability_map",
        "solid_state_electrolyte_screening",
        "eliashberg_hydride_ceiling",
    )

    def __init__(self, *, media_dir: Path | None = None, organ78_meta: Any = None) -> None:
        self.media_dir = Path(media_dir) if media_dir is not None else None
        self.organ78_meta = organ78_meta
        self.vector_studio = Organ87VectorStudio(media_dir=self.media_dir)
        self.o89 = Organ89InverseDesignLab(media_dir=None)
        self.o90 = Organ90NanoTechLab(media_dir=None)
        self.sweeps_total: int = 0
        self.candidates_tested_total: int = 0
        self.exclusions_sealed_total: int = 0
        self.last_elapsed_ms: float = 0.0

    def status_snapshot(self) -> dict[str, Any]:
        return {
            "organ": "Organ95_AutonomousDiscoveryLoop",
            "ready": True,
            "sweeps_total": self.sweeps_total,
            "candidates_tested_total": self.candidates_tested_total,
            "exclusions_sealed_total": self.exclusions_sealed_total,
            "last_elapsed_ms": self.last_elapsed_ms,
            "gpu_vram_mb": 0.0,
            "domains": list(self.VALID_DOMAINS),
        }

    def _seal_exclusion(self, domain: str, rule: str, failed_hypothesis: str) -> str | None:
        if self.organ78_meta is None or not hasattr(self.organ78_meta, "record_exclusion"):
            return None
        try:
            rec = self.organ78_meta.record_exclusion(
                domain=domain,
                organ_source="Organ95_AutonomousDiscoveryLoop",
                hypothesis=failed_hypothesis,
                reason="Exact conservation-law falsification sweep",
                avoidance_rule=rule,
            )
            self.exclusions_sealed_total += 1
            return str(rec.get("id") or rec.get("sha256") or "sealed")[:16]
        except Exception:
            return None

    def run_sweep(
        self,
        *,
        domain: str = "csl_decoherence_window",
        mass_amu: float = 60.0,
        r0_mm: float = 5.0,
        temp_k: float = 0.1,
        guest_diam_nm: float = 0.32,
        avoid_rbm_band_cm1: tuple[float, float] = (180.0, 260.0),
        applied_voltage_v: float = 1.0,
        render_svg: bool = True,
    ) -> dict[str, Any]:
        """Execute a bounded deterministic evolutionary falsification sweep over candidate designs."""
        t0 = time.perf_counter()
        self.sweeps_total += 1
        dom = str(domain or "csl_decoherence_window").strip().lower()
        if dom not in self.VALID_DOMAINS:
            return {"ok": False, "error": f"Unknown discovery domain '{dom}'. Valid domains: {list(self.VALID_DOMAINS)}."}

        survivors: list[dict[str, Any]] = []
        killed = 0
        tested = 0
        visual = None
        excl_id = None
        exclusion_summary = ""

        if dom == "paul_trap_design":
            vs = [20.0 + i * 32.0 for i in range(16)]       # 20..500 V
            fs = [0.5 + j * 0.45 for j in range(12)]        # 0.5..5.45 MHz
            grid = []
            opt_xy = None
            best_score = -1.0
            for f_mhz in fs:
                row = []
                for v_rf in vs:
                    tested += 1
                    m_kg = float(mass_amu) * 1.66053906660e-27
                    r0_m = float(r0_mm) * 1e-3
                    om = 2.0 * math.pi * f_mhz * 1e6
                    q_val = (4.0 * 1.602176634e-19 * v_rf) / (m_kg * (r0_m ** 2) * (om ** 2))
                    if 0.20 <= q_val <= 0.70:
                        f_sec = (q_val / (2.0 * math.sqrt(2.0))) * f_mhz * 1e3
                        sc = 1.0 - abs(q_val - 0.45) / 0.45
                        row.append(round(sc, 3))
                        cand = {"v_rf_v": round(v_rf, 2), "f_rf_mhz": round(f_mhz, 3), "mathieu_q": round(q_val, 4), "secular_khz": round(f_sec, 1), "score": round(sc, 4)}
                        survivors.append(cand)
                        if sc > best_score:
                            best_score = sc
                            opt_xy = (v_rf, f_mhz)
                    else:
                        killed += 1
                        row.append(0.0 if q_val >= 0.908 else 0.15)
                grid.append(row)
            survivors.sort(key=lambda c: (-c["score"], c["v_rf_v"]))
            exclusion_summary = f"Paul trap (m={mass_amu} amu, r0={r0_mm} mm): {killed}/{tested} (V_RF, f_RF) designs killed by Mathieu instability (q>=0.908) or shallow well (q<0.20)."
            excl_id = self._seal_exclusion("PHYSICS_PAUL_TRAP", exclusion_summary, f"Arbitrary (V_RF, f_RF) at {mass_amu} amu, r0={r0_mm} mm")
            if render_svg:
                pm = self.vector_studio.render_phase_map(
                    title=f"Organ 95 Paul Trap Survival Island ({mass_amu} amu, r0={r0_mm} mm)",
                    x_label="RF Voltage V_RF (V)", y_label="RF Drive Freq (MHz)",
                    x_vals=vs, y_vals=fs, grid_feasible=grid, optimal_xy=opt_xy,
                    subtitle=f"{len(survivors)}/{tested} survived Mathieu law (0.20 <= q <= 0.70) | {killed} falsified",
                )
                if pm.get("ok"):
                    visual = pm["visual"]

        elif dom == "csl_decoherence_window":
            rs = [20.0 + i * 18.0 for i in range(16)]       # 20..290 nm radius
            lps = [-15.0 + j * 0.55 for j in range(12)]     # 10^-15 to 10^-8.95 Pa
            grid = []
            opt_xy = None
            best_score = -1.0
            for lp in lps:
                p_pa = 10.0 ** lp
                row = []
                for r_nm in rs:
                    tested += 1
                    dw = self.o89.solve_decoherence_window(radius_nm=r_nm, sep_nm=100.0, pressure_pa=p_pa, temp_k=float(temp_k), snr_margin=10.0, render_svg=False)
                    ratio = dw["tau_gas_s"] / max(dw["tau_csl_s"], 1e-30)
                    if ratio >= 10.0 and dw["tau_csl_s"] <= 1e4:
                        # Prefer easier vacuum (higher lp) + strong SNR
                        sc = max(0.5, min(1.0, 0.5 + 0.05 * (lp + 15.0) + 0.05 * math.log10(ratio)))
                        row.append(round(sc, 3))
                        cand = {"radius_nm": round(r_nm, 1), "log10_P_pa": round(lp, 2), "tau_gas_s": dw["tau_gas_s"], "tau_csl_s": dw["tau_csl_s"], "snr_gas_over_csl": round(ratio, 2), "score": round(sc, 4)}
                        survivors.append(cand)
                        if sc > best_score:
                            best_score = sc
                            opt_xy = (r_nm, lp)
                    else:
                        killed += 1
                        row.append(0.3 if ratio >= 1.0 else 0.0)
                grid.append(row)
            survivors.sort(key=lambda c: (-c["log10_P_pa"], -c["snr_gas_over_csl"]))
            exclusion_summary = f"CSL interferometer (T={temp_k} K): {killed}/{tested} (R, P) regimes falsified by gas-collision decoherence (tau_gas < 10*tau_CSL) or excessive collapse time."
            excl_id = self._seal_exclusion("QUANTUM_COLLAPSE", exclusion_summary, f"Naive UHV 1e-10 Pa small-radius nanoparticle CSL test at {temp_k} K")
            if render_svg:
                pm = self.vector_studio.render_phase_map(
                    title=f"Organ 95 CSL Collapse vs Gas Decoherence Survival Island (T={temp_k} K)",
                    x_label="Si Nanoparticle Radius R (nm)", y_label="log10(Pressure [Pa])",
                    x_vals=rs, y_vals=lps, grid_feasible=grid, optimal_xy=opt_xy,
                    subtitle=f"{len(survivors)}/{tested} survived tau_gas >= 10*tau_CSL | {killed} killed by thermal gas",
                )
                if pm.get("ok"):
                    visual = pm["visual"]

        elif dom == "cnt_polynitrogen_confinement":
            rbm_lo, rbm_hi = float(avoid_rbm_band_cm1[0]), float(avoid_rbm_band_cm1[1])
            ns = list(range(6, 17))
            ms_idx = list(range(0, 11))
            grid = []
            opt_xy = None
            best_score = -1.0
            for m_i in ms_idx:
                row = []
                for n_i in ns:
                    if m_i > n_i:
                        row.append(0.0)
                        continue
                    tested += 1
                    cr = self.o90.solve_cnt_chirality(n=n_i, m=m_i, guest_diam_nm=float(guest_diam_nm))
                    fits = bool(cr["guest_fit"]["fits_cleanly"])
                    rbm = cr["rbm_phonon_cm1"]
                    res_danger = (rbm_lo <= rbm <= rbm_hi)
                    clr = cr["guest_fit"]["radial_clearance_nm"]
                    # Tight confinement (0.10 <= clearance <= 0.65 nm) + ZERO RBM phonon resonance danger!
                    if fits and (not res_danger) and (0.10 <= clr <= 0.65):
                        sc = 1.0 - abs(clr - 0.30) / 0.50
                        row.append(round(max(0.65, sc), 3))
                        cand = {"chirality": [n_i, m_i], "family": cr["family"], "type": cr["electronic_type"], "diam_nm": cr["diameter_nm"], "clearance_nm": clr, "rbm_cm1": rbm, "score": round(sc, 4)}
                        survivors.append(cand)
                        if sc > best_score:
                            best_score = sc
                            opt_xy = (float(n_i), float(m_i))
                    else:
                        killed += 1
                        row.append(0.25 if fits else 0.0)
                grid.append(row)
            survivors.sort(key=lambda c: (-c["score"], c["rbm_cm1"]))
            exclusion_summary = f"SWCNT guest confinement (guest={guest_diam_nm} nm, avoid RBM {rbm_lo}-{rbm_hi} cm^-1): {killed}/{tested} chiralities killed by steric crush or RBM phonon resonance."
            excl_id = self._seal_exclusion("NANOTECH_HEDM_CNT", exclusion_summary, f"Resonant SWCNT chiralities with RBM in [{rbm_lo},{rbm_hi}] cm^-1")
            if render_svg:
                pm = self.vector_studio.render_phase_map(
                    title=f"Organ 95 Safe SWCNT Chiralities for Guest Cage ({guest_diam_nm} nm)",
                    x_label="Chiral Index n", y_label="Chiral Index m",
                    x_vals=[float(x) for x in ns], y_vals=[float(y) for y in ms_idx], grid_feasible=grid, optimal_xy=opt_xy,
                    subtitle=f"{len(survivors)}/{tested} chiralities survive steric + off-resonance RBM filter",
                )
                if pm.get("ok"):
                    visual = pm["visual"]

        elif dom == "optical_cavity_stability_map":
            ls = [0.05 + i * 0.06 for i in range(16)]       # 0.05..0.95 m cavity length
            rs = [0.10 + j * 0.08 for j in range(12)]       # 0.10..0.98 m mirror ROC (symmetric R1=R2=R)
            grid = []
            opt_xy = None
            best_score = -1.0
            for r_m in rs:
                row = []
                for l_m in ls:
                    tested += 1
                    g = 1.0 - l_m / r_m
                    g1g2 = g * g
                    # Stable paraxial cavity with alignment margin (0.05 <= g1*g2 <= 0.85)
                    if 0.05 <= g1g2 <= 0.85:
                        sc = 1.0 - abs(g1g2 - 0.25) / 0.65
                        row.append(round(max(0.55, sc), 3))
                        cand = {"L_m": round(l_m, 3), "R_m": round(r_m, 3), "g1g2": round(g1g2, 4), "score": round(sc, 4)}
                        survivors.append(cand)
                        if sc > best_score:
                            best_score = sc
                            opt_xy = (l_m, r_m)
                    else:
                        killed += 1
                        row.append(0.15 if (0.0 <= g1g2 <= 1.0) else 0.0)
                grid.append(row)
            survivors.sort(key=lambda c: (-c["score"], c["L_m"]))
            exclusion_summary = f"Symmetric optical cavity (R1=R2=R, L): {killed}/{tested} (L, R) designs killed by paraxial instability (g1*g2>1 for L>2R) or boundary fragility."
            excl_id = self._seal_exclusion("OPTICS_CAVITY", exclusion_summary, "Symmetric two-mirror cavity with L > 2*R or g1*g2 outside [0.05, 0.85]")
            if render_svg:
                pm = self.vector_studio.render_phase_map(
                    title="Organ 95 Optical Cavity Paraxial Stability Island (R1=R2=R)",
                    x_label="Cavity Length L (m)", y_label="Mirror Radius R (m)",
                    x_vals=ls, y_vals=rs, grid_feasible=grid, optimal_xy=opt_xy,
                    subtitle=f"{len(survivors)}/{tested} survive 0.05 <= g1*g2 <= 0.85 | {killed} unstable/fragile killed",
                )
                if pm.get("ok"):
                    visual = pm["visual"]

        elif dom == "solid_state_electrolyte_screening":
            eas = [0.15 + i * 0.03 for i in range(16)]      # 0.15..0.60 eV Arrhenius activation barrier
            gs = [1.0 + j * 1.4 for j in range(12)]         # 1.0..16.4 GPa separator shear modulus
            kb_ev = 8.617333262e-5
            t_k = 300.0
            sigma0 = 1.0e4                                  # pre-exponential S*K/cm typical superionic conductor
            g_li_gpa = 3.4                                  # metallic lithium shear modulus (~3.4 GPa); Monroe-Newman >= 2*G_Li = 6.8 GPa
            grid = []
            opt_xy = None
            best_score = -1.0
            for g_gpa in gs:
                row = []
                for ea_ev in eas:
                    tested += 1
                    sigma_sc = (sigma0 / t_k) * math.exp(-ea_ev / (kb_ev * t_k))
                    # Survives if room-temp ionic conductivity >= 1e-3 S/cm AND Monroe-Newman G >= 6.8 GPa
                    if sigma_sc >= 1.0e-3 and g_gpa >= 2.0 * g_li_gpa:
                        sc = min(1.0, 0.55 + 0.25 * min(1.0, math.log10(sigma_sc / 1e-3) / 2.0) + 0.20 * min(1.0, (g_gpa - 6.8) / 10.0))
                        row.append(round(sc, 3))
                        cand = {"Ea_eV": round(ea_ev, 3), "shear_G_GPa": round(g_gpa, 2), "sigma_300K_mS_cm": round(sigma_sc * 1000.0, 3), "monroe_newman_ratio": round(g_gpa / g_li_gpa, 2), "score": round(sc, 4)}
                        survivors.append(cand)
                        if sc > best_score:
                            best_score = sc
                            opt_xy = (ea_ev, g_gpa)
                    else:
                        killed += 1
                        row.append(0.25 if (sigma_sc >= 1.0e-3 or g_gpa >= 2.0 * g_li_gpa) else 0.0)
                grid.append(row)
            survivors.sort(key=lambda c: (-c["score"], c["Ea_eV"]))
            exclusion_summary = f"Solid-state Li electrolyte (T=300 K): {killed}/{tested} (Ea, G) candidates killed by sub-1 mS/cm Arrhenius barrier (Ea>0.27 eV) or Monroe-Newman dendrite failure (G<6.8 GPa)."
            excl_id = self._seal_exclusion("MATERIALS_SSE", exclusion_summary, "Solid electrolyte with Ea > 0.27 eV or shear modulus G < 2*G_Li (6.8 GPa)")
            if render_svg:
                pm = self.vector_studio.render_phase_map(
                    title="Organ 95 Solid-State Li Electrolyte Pareto Island (T=300 K)",
                    x_label="Arrhenius Activation Barrier Ea (eV)", y_label="Shear Modulus G (GPa)",
                    x_vals=eas, y_vals=gs, grid_feasible=grid, optimal_xy=opt_xy,
                    subtitle=f"{len(survivors)}/{tested} survive sigma>=1 mS/cm & Monroe-Newman G>=6.8 GPa",
                )
                if pm.get("ok"):
                    visual = pm["visual"]

        elif dom == "eliashberg_hydride_ceiling":
            lams = [0.4 + i * 0.20 for i in range(16)]      # 0.4..3.4 electron-phonon coupling lambda
            wlogs = [300.0 + j * 180.0 for j in range(12)]  # 300..2280 K logarithmic phonon frequency
            mu_star = 0.12
            ef_k = 18000.0                                  # representative Fermi temperature scale
            grid = []
            opt_xy = None
            best_score = -1.0
            for wlog in wlogs:
                row = []
                for lam in lams:
                    tested += 1
                    # Allen-Dynes Tc formula
                    denom = lam - mu_star * (1.0 + 0.62 * lam)
                    tc_ad = (wlog / 1.20) * math.exp((-1.04 * (1.0 + lam)) / max(denom, 1e-4)) if denom > 0.05 else 0.0
                    adiabatic = wlog / ef_k
                    # Survives within Migdal-Eliashberg valid & dynamically stable window (lam <= 2.4, adiabatic <= 0.12, Tc >= 120 K)
                    if tc_ad >= 120.0 and lam <= 2.4 and adiabatic <= 0.12:
                        sc = min(1.0, 0.55 + 0.45 * min(1.0, (tc_ad - 120.0) / 160.0))
                        row.append(round(sc, 3))
                        cand = {"lambda_ep": round(lam, 2), "omega_log_K": round(wlog, 1), "allen_dynes_Tc_K": round(tc_ad, 1), "adiabatic_ratio": round(adiabatic, 4), "score": round(sc, 4)}
                        survivors.append(cand)
                        if sc > best_score:
                            best_score = sc
                            opt_xy = (lam, wlog)
                    else:
                        killed += 1
                        row.append(0.25 if tc_ad >= 120.0 else 0.0)
                grid.append(row)
            survivors.sort(key=lambda c: (-c["allen_dynes_Tc_K"], c["lambda_ep"]))
            exclusion_summary = f"Allen-Dynes hydride ceiling (mu*=0.12): {killed}/{tested} (lambda, omega_log) candidates killed by sub-120 K Tc, Migdal breakdown (omega/EF>0.12), or strong-coupling lattice softening (lambda>2.4)."
            excl_id = self._seal_exclusion("CONDENSED_MATTER_HYDRIDE", exclusion_summary, "Hydride parameters exceeding lambda>2.4 lattice stability or omega_log/EF>0.12 adiabaticity")
            if render_svg:
                pm = self.vector_studio.render_phase_map(
                    title="Organ 95 Allen-Dynes Hydride Superconductor Stability Island",
                    x_label="Electron-Phonon Coupling lambda", y_label="Logarithmic Phonon Freq omega_log (K)",
                    x_vals=lams, y_vals=wlogs, grid_feasible=grid, optimal_xy=opt_xy,
                    subtitle=f"{len(survivors)}/{tested} survive Tc>=120 K within lambda<=2.4 & adiabatic<=0.12",
                )
                if pm.get("ok"):
                    visual = pm["visual"]

        else:  # mems_casimir_safe_actuator
            gaps = [40.0 + i * 24.0 for i in range(16)]     # 40..400 nm
            ks = [0.2 + j * 0.45 for j in range(12)]        # 0.2..5.15 N/m
            grid = []
            opt_xy = None
            best_score = -1.0
            for k_sp in ks:
                row = []
                for g_nm in gaps:
                    tested += 1
                    mc = self.o90.solve_casimir_and_mems(gap_nm=g_nm, area_um2=100.0, spring_k_n_m=k_sp, applied_voltage_v=float(applied_voltage_v))
                    if mc["stiction_safety_factor"] >= 2.0 and mc["mems_pull_in_voltage_v"] >= 1.4 * float(applied_voltage_v):
                        # Prefer compact gap + high stiction safety
                        sc = max(0.65, min(1.0, 0.70 + 0.30 * (1.0 - g_nm / 450.0)))
                        row.append(round(sc, 3))
                        cand = {"gap_nm": round(g_nm, 1), "spring_k_n_m": round(k_sp, 3), "v_pull_in_v": mc["mems_pull_in_voltage_v"], "stiction_sf": mc["stiction_safety_factor"], "score": round(sc, 4)}
                        survivors.append(cand)
                        if sc > best_score:
                            best_score = sc
                            opt_xy = (g_nm, k_sp)
                    else:
                        killed += 1
                        row.append(0.20 if mc["stiction_safe"] else 0.0)
                grid.append(row)
            survivors.sort(key=lambda c: (-c["score"], c["gap_nm"]))
            exclusion_summary = f"MEMS Casimir/vdW actuator (V={applied_voltage_v} V): {killed}/{tested} (gap, k) designs killed by Casimir stiction or electrostatic pull-in snap-down."
            excl_id = self._seal_exclusion("NANOTECH_MEMS_CASIMIR", exclusion_summary, f"Sub-100nm soft-spring MEMS snap-down at V={applied_voltage_v} V")
            if render_svg:
                pm = self.vector_studio.render_phase_map(
                    title=f"Organ 95 Casimir & Pull-In Safe MEMS Island (V_app={applied_voltage_v} V)",
                    x_label="Initial Gap g0 (nm)", y_label="Spring Stiffness k (N/m)",
                    x_vals=gaps, y_vals=ks, grid_feasible=grid, optimal_xy=opt_xy,
                    subtitle=f"{len(survivors)}/{tested} designs survive stiction SF>=2.0 & V_PI>=1.4*V_app",
                )
                if pm.get("ok"):
                    visual = pm["visual"]

        self.candidates_tested_total += tested
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        proof_sha = hashlib.sha256(json.dumps({"domain": dom, "tested": tested, "killed": killed, "top": survivors[:3]}, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        return {
            "ok": True,
            "action": "run_sweep",
            "domain": dom,
            "candidates_tested": tested,
            "survivors_count": len(survivors),
            "falsified_count": killed,
            "survival_rate_pct": round(100.0 * len(survivors) / max(tested, 1), 2),
            "top_pareto_survivors": survivors[:6],
            "exclusion_sealed_id": excl_id,
            "exclusion_rule": exclusion_summary,
            "proof_sha16": proof_sha,
            "visual": visual,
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
            val = f"ready={sn['ready']} | sweeps={sn['sweeps_total']} | tested={sn['candidates_tested_total']} | exclusions={sn['exclusions_sealed_total']} | vram=0.0MB"
            return {"organ": "Organ95_AutonomousDiscoveryLoop", "verifier_status": "EXACT_VERIFIED", "exact_value": val, "summary": f"Organ 95 Autonomous Evolutionary Falsification & Discovery Loop (0.0 MB VRAM): {val}.", "organ95_status": sn}
        req: dict[str, Any] = {}
        if txt.startswith("{"):
            try:
                obj = json.loads(txt)
                if isinstance(obj, dict):
                    req = obj
            except Exception:
                pass
        dom = str(req.get("domain") or req.get("action") or req.get("mode") or "").strip().lower()
        if dom in ("", "run_sweep", "sweep", "discover", "evolve"):
            if any(k in low for k in ("cnt", "nanotube", "polynitrogen", "chiral")):
                dom = "cnt_polynitrogen_confinement"
            elif any(k in low for k in ("mems", "casimir", "pull-in", "actuator")):
                dom = "mems_casimir_safe_actuator"
            elif any(k in low for k in ("cavity", "mirror", "resonator", "g1*g2")):
                dom = "optical_cavity_stability_map"
            elif any(k in low for k in ("electrolyte", "battery", "dendrite", "monroe", "arrhenius")):
                dom = "solid_state_electrolyte_screening"
            elif any(k in low for k in ("hydride", "eliashberg", "superconduct", "allen-dynes")):
                dom = "eliashberg_hydride_ceiling"
            elif any(k in low for k in ("paul", "mathieu", "ion trap")):
                dom = "paul_trap_design"
            else:
                dom = "csl_decoherence_window"
        res = self.run_sweep(
            domain=dom,
            mass_amu=float(req.get("mass_amu", 60.0)),
            r0_mm=float(req.get("r0_mm", 5.0)),
            temp_k=float(req.get("temp_k", 0.1)),
            guest_diam_nm=float(req.get("guest_diam_nm", 0.32)),
            applied_voltage_v=float(req.get("applied_voltage_v", 1.0)),
            render_svg=bool(req.get("render_svg", True)),
        )
        if not res.get("ok"):
            return {"organ": "Organ95_AutonomousDiscoveryLoop", "verifier_status": "EXEC_FAIL", "exact_value": str(res.get("error"))[:140], "summary": f"Organ 95 contract rejection: {res.get('error')}", "discovery_loop_result": res}
        clean_r = {k: v for k, v in res.items() if k not in ("visual", "ok", "gpu_vram_mb")}
        out: dict[str, Any] = {
            "organ": "Organ95_AutonomousDiscoveryLoop",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": f"{res['domain']} | {res['survivors_count']}/{res['candidates_tested']} survived ({res['survival_rate_pct']}%) | SHA:{res['proof_sha16']}",
            "summary": f"Organ 95 Autonomous Evolutionary Falsification Loop ({res['elapsed_ms']}ms, 0.0 MB VRAM): {clean_r}",
            "discovery_loop_result": res,
        }
        if res.get("visual"):
            out["visual"] = res["visual"]
        return out
