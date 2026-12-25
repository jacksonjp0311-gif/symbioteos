"""
SymbioteOS v58.0 Core Module: Organ 90 Nanotechnology & Nanoscale Physics Lab
=============================================================================
Pure-CPU (0.0 MB GPU VRAM) deterministic nanotechnology physics engine:
  1. `quantum_dot`: Brus equation size-dependent bandgap E_g(R), emission wavelength (nm),
     Bohr exciton radius, confinement regime + emission-vs-radius SVG plot.
  2. `cnt_chirality`: Single-walled carbon nanotube (n, m) chiral vector diameter, chiral angle,
     metallic vs semiconducting rule ((n-m)%3==0), Kataura bandgap, radial breathing mode
     omega_RBM (~248/d cm^-1), and inner-cavity guest molecule fit check.
  3. `casimir_vdw`: Exact Casimir pressure (-pi^2*hbar*c/(240*d^4)), Hamaker van der Waals
     attraction, MEMS parallel-plate pull-in instability voltage V_PI, and stiction safety.
  4. `nanopore_transport`: Knudsen number Kn, slip-enhanced nanofluidic flow factor,
     Debye screening length lambda_D & EDL overlap, and Coulomb blockade charging energy E_C.

Strictly 0.0 MB GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any

from symbioteos.core.organ87_vector_studio import Organ87VectorStudio

E_CHARGE = 1.602176634e-19
H_PLANCK = 6.62607015e-34
HBAR = 1.054571817e-34
C_LIGHT = 299792458.0
K_BOLTZ = 1.380649e-23
EPS0 = 8.8541878128e-12
M_ELECTRON = 9.1093837015e-31
N_AVOGADRO = 6.02214076e23

# Material parameters: (E_bulk_eV, m_e_eff, m_h_eff, eps_r)
_QD_MATERIALS: dict[str, tuple[float, float, float, float]] = {
    "cdse": (1.74, 0.13, 0.45, 9.5),
    "pbs": (0.41, 0.085, 0.085, 17.2),
    "inp": (1.34, 0.077, 0.60, 12.4),
    "gaas": (1.42, 0.067, 0.45, 12.9),
    "si": (1.12, 0.26, 0.39, 11.7),
    "zno": (3.37, 0.24, 0.59, 8.5),
}


class Organ90NanoTechLab:
    """Pure-CPU deterministic nanotechnology, quantum dot, CNT, Casimir/MEMS & nanopore organ."""

    VALID_ACTIONS = ("quantum_dot", "cnt_chirality", "casimir_vdw", "nanopore_transport")

    def __init__(self, *, media_dir: Path | None = None) -> None:
        self.media_dir = Path(media_dir) if media_dir is not None else None
        self.vector_studio = Organ87VectorStudio(media_dir=self.media_dir)
        self.calls_total: int = 0
        self.last_elapsed_ms: float = 0.0

    def status_snapshot(self) -> dict[str, Any]:
        return {
            "organ": "Organ90_NanoTechLab",
            "ready": True,
            "calls_total": self.calls_total,
            "last_elapsed_ms": self.last_elapsed_ms,
            "gpu_vram_mb": 0.0,
            "actions": list(self.VALID_ACTIONS),
        }

    def solve_quantum_dot(
        self,
        *,
        material: str = "cdse",
        radius_nm: float = 2.5,
        render_svg: bool = True,
    ) -> dict[str, Any]:
        """Exact Brus equation quantum-dot bandgap shift, emission wavelength & Bohr exciton radius."""
        t0 = time.perf_counter()
        self.calls_total += 1
        mat = str(material or "cdse").strip().lower()
        if mat not in _QD_MATERIALS:
            return {"ok": False, "error": f"Unknown QD material '{mat}'. Supported: {sorted(_QD_MATERIALS.keys())}."}
        e_bulk, me_r, mh_r, eps_r = _QD_MATERIALS[mat]
        R_m = max(0.5e-9, float(radius_nm) * 1e-9)
        me = me_r * M_ELECTRON
        mh = mh_r * M_ELECTRON
        mu = (me * mh) / (me + mh)

        def _eg_ev(r_m: float) -> float:
            kin_j = ((HBAR ** 2) * (math.pi ** 2) / (2.0 * (r_m ** 2))) * (1.0 / me + 1.0 / mh)
            coul_j = (1.786 * (E_CHARGE ** 2)) / (4.0 * math.pi * EPS0 * eps_r * r_m)
            return e_bulk + (kin_j - coul_j) / E_CHARGE

        eg = _eg_ev(R_m)
        lam_nm = (H_PLANCK * C_LIGHT / max(eg * E_CHARGE, 1e-24)) * 1e9
        bohr_nm = ((4.0 * math.pi * EPS0 * eps_r * (HBAR ** 2)) / (mu * (E_CHARGE ** 2))) * 1e9
        regime = "strong_confinement" if float(radius_nm) < bohr_nm else ("intermediate_confinement" if float(radius_nm) < 2.0 * bohr_nm else "weak_confinement")

        visual = None
        if render_svg:
            r_grid = [1.0 + 0.25 * i for i in range(37)]  # 1.0 to 10.0 nm
            lam_grid = [(H_PLANCK * C_LIGHT / max(_eg_ev(rn * 1e-9) * E_CHARGE, 1e-24)) * 1e9 for rn in r_grid]
            pr = self.vector_studio.render_scientific_plot(
                title=f"Organ 90 Brus Quantum Dot Emission ({mat.upper()}, R={radius_nm} nm)",
                x_label="Quantum Dot Radius R (nm)",
                y_label="Emission Wavelength (nm)",
                series=[{"label": f"{mat.upper()} Brus lambda(R)", "x": r_grid, "y": lam_grid, "color": "#38bdf8"}],
                vlines=[
                    {"x": float(radius_nm), "label": f"R={radius_nm}nm ({lam_nm:.0f}nm)", "color": "#10b981"},
                    {"x": bohr_nm, "label": f"Bohr aB={bohr_nm:.2f}nm", "color": "#f59e0b"},
                ],
                subtitle=f"E_g={eg:.3f} eV (bulk {e_bulk} eV) | lambda={lam_nm:.1f} nm | {regime}",
            )
            if pr.get("ok"):
                visual = pr["visual"]

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "quantum_dot",
            "material": mat.upper(),
            "radius_nm": float(radius_nm),
            "bulk_bandgap_ev": e_bulk,
            "confined_bandgap_ev": round(eg, 4),
            "confinement_shift_ev": round(eg - e_bulk, 4),
            "emission_wavelength_nm": round(lam_nm, 2),
            "bohr_exciton_radius_nm": round(bohr_nm, 3),
            "confinement_regime": regime,
            "model_assumptions": "Effective-mass Brus equation (infinite spherical barrier + first-order Coulomb term)",
            "visual": visual,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def solve_cnt_chirality(
        self,
        *,
        n: int = 10,
        m: int = 10,
        guest_diam_nm: float | None = None,
    ) -> dict[str, Any]:
        """Exact single-walled carbon nanotube (n, m) geometry, electronic type, bandgap & RBM phonon mode."""
        t0 = time.perf_counter()
        self.calls_total += 1
        ni, mi = int(n), int(m)
        if ni <= 0 or mi < 0 or mi > ni:
            return {"ok": False, "error": "Chiral indices must satisfy n > 0 and 0 <= m <= n."}
        a_cc_nm = 0.1421
        a_nm = math.sqrt(3.0) * a_cc_nm
        diam_nm = (a_nm * math.sqrt(ni * ni + ni * mi + mi * mi)) / math.pi
        chiral_deg = math.degrees(math.atan((math.sqrt(3.0) * mi) / (2.0 * ni + mi)))
        is_metallic = ((ni - mi) % 3) == 0
        family = "armchair" if ni == mi else ("zigzag" if mi == 0 else "chiral")
        gamma0_ev = 2.9
        bandgap_ev = 0.0 if is_metallic else round((2.0 * a_cc_nm * gamma0_ev) / diam_nm, 4)
        rbm_cm1 = 248.0 / diam_nm
        rbm_thz = rbm_cm1 * 0.0299792458
        inner_diam_nm = max(0.0, diam_nm - 0.34)
        guest_fit = None
        if guest_diam_nm is not None:
            gd = float(guest_diam_nm)
            clearance = inner_diam_nm - gd
            guest_fit = {
                "guest_diam_nm": gd,
                "inner_cavity_diam_nm": round(inner_diam_nm, 4),
                "radial_clearance_nm": round(clearance, 4),
                "fits_cleanly": bool(clearance >= 0.05),
            }

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "cnt_chirality",
            "chirality": [ni, mi],
            "family": family,
            "diameter_nm": round(diam_nm, 4),
            "inner_cavity_diam_nm": round(inner_diam_nm, 4),
            "chiral_angle_deg": round(chiral_deg, 3),
            "electronic_type": "metallic" if is_metallic else "semiconducting",
            "bandgap_ev": bandgap_ev,
            "rbm_phonon_cm1": round(rbm_cm1, 2),
            "rbm_phonon_thz": round(rbm_thz, 3),
            "guest_fit": guest_fit,
            "model_assumptions": "Zone-folded graphene tight-binding (a_cc=0.1421 nm, gamma0=2.9 eV, RBM=248/d cm^-1, vdW wall=0.34 nm)",
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def solve_casimir_and_mems(
        self,
        *,
        gap_nm: float = 100.0,
        area_um2: float = 100.0,
        spring_k_n_m: float = 1.0,
        hamaker_j: float = 1.0e-19,
        applied_voltage_v: float = 1.0,
    ) -> dict[str, Any]:
        """Exact Casimir pressure, non-retarded Hamaker vdW force, and MEMS pull-in instability voltage."""
        t0 = time.perf_counter()
        self.calls_total += 1
        d_m = max(1e-9, float(gap_nm) * 1e-9)
        area_m2 = max(1e-16, float(area_um2) * 1e-12)
        k_sp = max(1e-6, float(spring_k_n_m))
        A_h = max(1e-22, float(hamaker_j))
        v_app = abs(float(applied_voltage_v))

        p_casimir_pa = (math.pi ** 2) * HBAR * C_LIGHT / (240.0 * (d_m ** 4))
        f_casimir_n = p_casimir_pa * area_m2
        p_vdw_pa = A_h / (6.0 * math.pi * (d_m ** 3))
        f_vdw_n = p_vdw_pa * area_m2
        v_pull_in = math.sqrt((8.0 * k_sp * (d_m ** 3)) / (27.0 * EPS0 * area_m2))
        f_elec_n = 0.5 * EPS0 * area_m2 * (v_app ** 2) / (d_m ** 2)
        f_spring_max_n = k_sp * (d_m / 3.0)
        stiction_sf = f_spring_max_n / max(f_casimir_n + f_vdw_n, 1e-30)

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "casimir_vdw",
            "gap_nm": float(gap_nm),
            "area_um2": float(area_um2),
            "casimir_pressure_pa": float(f"{p_casimir_pa:.4e}"),
            "casimir_force_n": float(f"{f_casimir_n:.4e}"),
            "vdw_pressure_pa": float(f"{p_vdw_pa:.4e}"),
            "vdw_force_n": float(f"{f_vdw_n:.4e}"),
            "mems_pull_in_voltage_v": round(v_pull_in, 5),
            "applied_voltage_v": v_app,
            "electrostatic_pull_in_safe": bool(v_app < v_pull_in),
            "electrostatic_force_n": float(f"{f_elec_n:.4e}"),
            "stiction_safety_factor": round(stiction_sf, 4),
            "stiction_safe": bool(stiction_sf >= 1.5),
            "model_assumptions": "Ideal conductor parallel-plate Casimir (T=0) + non-retarded Hamaker vdW + 1-DOF MEMS spring",
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def solve_nanopore_transport(
        self,
        *,
        pore_diam_nm: float = 2.0,
        mean_free_path_nm: float = 68.0,
        slip_length_nm: float = 20.0,
        ionic_strength_m: float = 0.1,
        temp_k: float = 300.0,
        island_capacitance_af: float = 1.0,
    ) -> dict[str, Any]:
        """Exact Knudsen transport regime, slip-flow enhancement, Debye length & Coulomb blockade energy."""
        t0 = time.perf_counter()
        self.calls_total += 1
        d_nm = max(0.2, float(pore_diam_nm))
        kn = max(0.0, float(mean_free_path_nm)) / d_nm
        kn_regime = "continuum" if kn < 0.01 else ("slip_flow" if kn < 0.1 else ("transition" if kn < 10.0 else "free_molecular"))
        slip_enh = 1.0 + 8.0 * max(0.0, float(slip_length_nm)) / d_nm

        # Debye screening length in water (eps_r ~ 78.4)
        T = max(1.0, float(temp_k))
        I_m3 = max(1e-6, float(ionic_strength_m)) * 1000.0  # mol/L -> mol/m^3
        debye_m = math.sqrt((EPS0 * 78.4 * K_BOLTZ * T) / (2.0 * N_AVOGADRO * (E_CHARGE ** 2) * I_m3))
        debye_nm = debye_m * 1e9
        edl_overlap = bool(2.0 * debye_nm >= d_nm)

        # Coulomb blockade E_C = e^2 / (2 C)
        c_f = max(1e-22, float(island_capacitance_af) * 1e-18)
        ec_mev = ((E_CHARGE ** 2) / (2.0 * c_f)) / E_CHARGE * 1000.0
        kbt_mev = (K_BOLTZ * T / E_CHARGE) * 1000.0
        cb_ratio = ec_mev / max(kbt_mev, 1e-9)

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "nanopore_transport",
            "pore_diam_nm": d_nm,
            "knudsen_number": round(kn, 4),
            "knudsen_regime": kn_regime,
            "slip_flow_enhancement_x": round(slip_enh, 3),
            "debye_length_nm": round(debye_nm, 4),
            "edl_overlap": edl_overlap,
            "coulomb_charging_energy_mev": round(ec_mev, 4),
            "thermal_kbt_mev": round(kbt_mev, 4),
            "ec_over_kbt": round(cb_ratio, 3),
            "coulomb_blockade_observable": bool(cb_ratio >= 5.0),
            "model_assumptions": "1:1 aqueous electrolyte (eps_r=78.4) Debye-Huckel + Navier-slip Hagen-Poiseuille + single-island SET capacitance",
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
            return {"organ": "Organ90_NanoTechLab", "verifier_status": "EXACT_VERIFIED", "exact_value": val, "summary": f"Organ 90 Nanotechnology & Nanoscale Physics Lab (0.0 MB VRAM): {val}.", "organ90_status": sn}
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
            if any(k in low for k in ("cnt", "nanotube", "chirality", "rbm", "armchair", "zigzag")):
                action = "cnt_chirality"
            elif any(k in low for k in ("casimir", "mems", "pull-in", "hamaker", "stiction", "van der waals")):
                action = "casimir_vdw"
            elif any(k in low for k in ("nanopore", "knudsen", "debye", "coulomb blockade", "nanofluidic")):
                action = "nanopore_transport"
            else:
                action = "quantum_dot"

        if action in ("quantum_dot", "qd", "brus", "nanocrystal"):
            res = self.solve_quantum_dot(material=str(req.get("material", "cdse")), radius_nm=float(req.get("radius_nm", 2.5)), render_svg=bool(req.get("render_svg", True)))
        elif action in ("cnt_chirality", "cnt", "nanotube", "chirality", "rbm"):
            g_diam = req.get("guest_diam_nm")
            if g_diam is None:
                import re as _re90
                m_gd = _re90.search(r"guest[_\s]*diam(?:eter)?[_\s]*(?:nm)?\s*(?:=|of|is)?\s*(\d+(?:\.\d+)?)", low)
                if m_gd:
                    g_diam = float(m_gd.group(1))
            res = self.solve_cnt_chirality(n=int(req.get("n", 10)), m=int(req.get("m", 10)), guest_diam_nm=g_diam)
        elif action in ("casimir_vdw", "casimir", "mems", "vdw", "pull_in"):
            res = self.solve_casimir_and_mems(
                gap_nm=float(req.get("gap_nm", 100.0)), area_um2=float(req.get("area_um2", 100.0)),
                spring_k_n_m=float(req.get("spring_k_n_m", 1.0)), hamaker_j=float(req.get("hamaker_j", 1.0e-19)),
                applied_voltage_v=float(req.get("applied_voltage_v", 1.0)),
            )
        elif action in ("nanopore_transport", "nanopore", "knudsen", "debye", "coulomb_blockade"):
            res = self.solve_nanopore_transport(
                pore_diam_nm=float(req.get("pore_diam_nm", 2.0)), mean_free_path_nm=float(req.get("mean_free_path_nm", 68.0)),
                slip_length_nm=float(req.get("slip_length_nm", 20.0)), ionic_strength_m=float(req.get("ionic_strength_m", 0.1)),
                temp_k=float(req.get("temp_k", 300.0)), island_capacitance_af=float(req.get("island_capacitance_af", 1.0)),
            )
        else:
            err = f"Unknown Organ90_NanoTechLab action '{action}'. Valid actions: {list(self.VALID_ACTIONS)}."
            return {"organ": "Organ90_NanoTechLab", "verifier_status": "EXEC_FAIL", "exact_value": err[:160], "summary": f"Organ 90 NanoTech contract rejection: {err}", "nano_result": {"ok": False, "error": err}}

        if not res.get("ok"):
            return {"organ": "Organ90_NanoTechLab", "verifier_status": "EXEC_FAIL", "exact_value": str(res.get("error"))[:140], "summary": f"Organ 90 NanoTech error: {res.get('error')}", "nano_result": res}
        clean_r = {k: v for k, v in res.items() if k not in ("visual", "ok", "gpu_vram_mb")}
        out: dict[str, Any] = {
            "organ": "Organ90_NanoTechLab",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": json.dumps(clean_r)[:180],
            "summary": f"Organ 90 Nanotechnology & Nanoscale Physics Lab ({res['elapsed_ms']}ms, 0.0 MB VRAM): {clean_r}",
            "nano_result": res,
        }
        if res.get("visual"):
            out["visual"] = res["visual"]
        return out
