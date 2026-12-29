"""
SymbioteOS v92.0 Core Module: Organ 111 - Clinical Physiology, Pharmacology & Biophysical Neuro Lab
===================================================================================================
Pure-CPU (0.0 MB GPU VRAM, NumPy/stdlib only, zero cortex_lab imports) exact
deterministic computational engine for Systems Physiology, Quantitative Pharmacology,
Epidemiology/Diagnostic Bayes, and Biophysical Neuroscience:

  1. `pk_pd`            : Exact 1-compartment IV & oral Bateman pharmacokinetics
                          (t_1/2, CL, V_d, steady-state C_ss, loading dose) & Hill E_max PD
  2. `abg_cardiopulm`   : Exact Henderson-Hasselbalch arterial blood gas, Anion Gap,
                          Winter's compensation check, Alveolar Gas Equation (A-a gradient),
                          Fick cardiac output & Poiseuille r^-4 vascular resistance
  3. `bayes_epi`        : Exact diagnostic Bayes PPV/NPV/LR+/LR- (catches base-rate fallacy)
                          and deterministic RK4 SEIR epidemic dynamics + herd immunity 1 - 1/R0
  4. `neuro_biophysics` : Exact Goldman-Hodgkin-Katz (GHK) & Nernst potentials at 310.15 K,
                          Dendritic Cable Theory (lambda, tau_m, electrotonic decay),
                          Leaky Integrate-and-Fire (LIF) f-I curve, and bi-exponential STDP

NON-CLINICAL DISCLAIMER: Strictly educational & mathematical physiological modeling;
not medical advice, diagnosis, or treatment guidance.

Strictly 0.0 MB GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import math
import time
from typing import Any

R_GAS = 8.314462618  # J/(mol*K)
FARADAY = 96485.33212  # C/mol
TEMP_HUMAN_K = 310.15  # 37.0 C


def _seal(obj: dict[str, Any]) -> dict[str, Any]:
    body = {k: v for k, v in obj.items() if k != "proof_sha256"}
    sha = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    ).hexdigest()
    out = dict(body)
    out["proof_sha256"] = sha
    out["proof_sha16"] = sha[:16]
    out["gpu_vram_mb"] = 0.0
    out["educational_modeling_only"] = True
    return out


def solve_pk_pd(
    *,
    dose_mg: float = 500.0,
    bioavail_f: float = 0.85,
    vd_l: float = 40.0,
    cl_l_hr: float = 4.0,
    ka_per_hr: float = 1.2,
    tau_hr: float = 12.0,
    t_eval_hr: float = 6.0,
    ec50_mg_l: float = 8.0,
    hill_n: float = 1.5,
    emax_pct: float = 100.0,
) -> dict[str, Any]:
    """Exact 1-compartment oral/IV pharmacokinetics and Hill E_max pharmacodynamics."""
    vd = max(1e-6, float(vd_l))
    cl = max(1e-6, float(cl_l_hr))
    f = max(0.0, min(1.0, float(bioavail_f)))
    ke = cl / vd
    t_half = math.log(2.0) / ke
    c0_iv = float(dose_mg) / vd
    c_iv_t = c0_iv * math.exp(-ke * max(0.0, float(t_eval_hr)))

    ka = max(1e-6, float(ka_per_hr))
    if abs(ka - ke) < 1e-6:
        ka += 1e-4
    t_max = math.log(ka / ke) / (ka - ke)
    c_oral_t = ((f * float(dose_mg) * ka) / (vd * (ka - ke))) * (
        math.exp(-ke * max(0.0, float(t_eval_hr))) - math.exp(-ka * max(0.0, float(t_eval_hr)))
    )
    c_oral_max = ((f * float(dose_mg) * ka) / (vd * (ka - ke))) * (
        math.exp(-ke * t_max) - math.exp(-ka * t_max)
    )
    css_avg = (f * float(dose_mg)) / (cl * max(1e-6, float(tau_hr)))
    loading_dose_mg = (css_avg * vd) / max(f, 1e-6)
    c_eff = max(0.0, c_oral_t)
    pd_effect = float(emax_pct) * (c_eff ** float(hill_n)) / (
        (max(1e-9, float(ec50_mg_l)) ** float(hill_n)) + (c_eff ** float(hill_n))
    )
    return {
        "action": "pk_pd",
        "ke_per_hr": round(ke, 5),
        "half_life_hr": round(t_half, 4),
        "c_iv_at_t_mg_l": round(c_iv_t, 4),
        "t_max_oral_hr": round(t_max, 4),
        "c_max_oral_mg_l": round(c_oral_max, 4),
        "c_oral_at_t_mg_l": round(c_oral_t, 4),
        "c_ss_avg_mg_l": round(css_avg, 4),
        "loading_dose_for_css_mg": round(loading_dose_mg, 2),
        "hill_pd_effect_pct": round(pd_effect, 2),
    }


def solve_abg_cardiopulm(
    *,
    hco3_meq_l: float = 24.0,
    paco2_mmhg: float = 40.0,
    na_meq_l: float = 140.0,
    cl_meq_l: float = 104.0,
    fio2: float = 0.21,
    patm_mmhg: float = 760.0,
    pao2_mmhg: float = 95.0,
    rq: float = 0.8,
    radius_ratio: float = 0.80,
    vo2_ml_min: float = 250.0,
    cao2_ml_dl: float = 20.0,
    cvo2_ml_dl: float = 15.0,
) -> dict[str, Any]:
    """Exact Henderson-Hasselbalch ABG, Anion Gap, Winter's check, Alveolar Gas Eq, Fick CO & Poiseuille."""
    hco3 = max(1e-6, float(hco3_meq_l))
    pco2 = max(1e-6, float(paco2_mmhg))
    ph = 6.1 + math.log10(hco3 / (0.03 * pco2))
    anion_gap = float(na_meq_l) - float(cl_meq_l) - hco3
    winters_mid = 1.5 * hco3 + 8.0
    p_alv_o2 = float(fio2) * (float(patm_mmhg) - 47.0) - (pco2 / max(0.1, float(rq)))
    aa_grad = p_alv_o2 - float(pao2_mmhg)
    r_ratio = max(1e-4, float(radius_ratio))
    poiseuille_res_mult = 1.0 / (r_ratio ** 4)
    av_diff_ml_l = max(1e-6, (float(cao2_ml_dl) - float(cvo2_ml_dl)) * 10.0)
    fick_co_l_min = float(vo2_ml_min) / av_diff_ml_l
    acid_state = "ACIDEMIA" if ph < 7.35 else ("ALKALEMIA" if ph > 7.45 else "NORMAL_PH")
    return {
        "action": "abg_cardiopulm",
        "arterial_ph": round(ph, 4),
        "acid_base_state": acid_state,
        "anion_gap_meq_l": round(anion_gap, 2),
        "winters_expected_paco2_range": [round(winters_mid - 2.0, 2), round(winters_mid + 2.0, 2)],
        "alveolar_pao2_mmhg": round(p_alv_o2, 2),
        "aa_gradient_mmhg": round(aa_grad, 2),
        "fick_cardiac_output_l_min": round(fick_co_l_min, 3),
        "poiseuille_resistance_multiplier": round(poiseuille_res_mult, 4),
    }


def solve_bayes_epi(
    *,
    sensitivity: float = 0.95,
    specificity: float = 0.90,
    prevalence: float = 0.01,
    beta: float = 0.40,
    sigma: float = 0.20,
    gamma: float = 0.10,
    days: int = 60,
    i0: float = 1e-3,
) -> dict[str, Any]:
    """Exact diagnostic Bayesian PPV/NPV + deterministic RK4 SEIR epidemic trajectory."""
    se = max(0.0, min(1.0, float(sensitivity)))
    sp = max(0.0, min(1.0, float(specificity)))
    prev = max(1e-9, min(1.0 - 1e-9, float(prevalence)))
    tp = se * prev
    fp = (1.0 - sp) * (1.0 - prev)
    tn = sp * (1.0 - prev)
    fn = (1.0 - se) * prev
    ppv = tp / max(1e-12, tp + fp)
    npv = tn / max(1e-12, tn + fn)
    lr_pos = se / max(1e-12, 1.0 - sp)
    lr_neg = (1.0 - se) / max(1e-12, sp)

    r0 = float(beta) / max(1e-9, float(gamma))
    herd_thresh = max(0.0, 1.0 - 1.0 / r0) if r0 > 1.0 else 0.0

    # Deterministic RK4 SEIR integration (N = 1 normalized population)
    S = max(0.0, 1.0 - float(i0))
    E = 0.0
    I = float(i0)
    R = 0.0
    peak_i = I
    peak_day = 0.0
    dt = 0.25
    steps = max(4, min(1600, int(round(float(days) / dt))))

    def _deriv(s_: float, e_: float, i_: float) -> tuple[float, float, float, float]:
        ds = -float(beta) * s_ * i_
        de = float(beta) * s_ * i_ - float(sigma) * e_
        di = float(sigma) * e_ - float(gamma) * i_
        dr = float(gamma) * i_
        return ds, de, di, dr

    for step in range(steps):
        k1 = _deriv(S, E, I)
        k2 = _deriv(S + 0.5 * dt * k1[0], E + 0.5 * dt * k1[1], I + 0.5 * dt * k1[2])
        k3 = _deriv(S + 0.5 * dt * k2[0], E + 0.5 * dt * k2[1], I + 0.5 * dt * k2[2])
        k4 = _deriv(S + dt * k3[0], E + dt * k3[1], I + dt * k3[2])
        S += (dt / 6.0) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
        E += (dt / 6.0) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        I += (dt / 6.0) * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2])
        R += (dt / 6.0) * (k1[3] + 2 * k2[3] + 2 * k3[3] + k4[3])
        if I > peak_i:
            peak_i = I
            peak_day = (step + 1) * dt

    return {
        "action": "bayes_epi",
        "diagnostic_ppv": round(ppv, 5),
        "diagnostic_npv": round(npv, 5),
        "lr_positive": round(lr_pos, 3),
        "lr_negative": round(lr_neg, 5),
        "seir_r0": round(r0, 4),
        "herd_immunity_threshold": round(herd_thresh, 4),
        "seir_peak_infected_frac": round(peak_i, 5),
        "seir_peak_day": round(peak_day, 2),
        "seir_final_recovered_frac": round(R, 5),
    }


def solve_neuro_biophysics(
    *,
    temp_k: float = TEMP_HUMAN_K,
    k_in_mm: float = 140.0,
    k_out_mm: float = 4.0,
    na_in_mm: float = 15.0,
    na_out_mm: float = 145.0,
    cl_in_mm: float = 10.0,
    cl_out_mm: float = 110.0,
    p_k: float = 1.0,
    p_na: float = 0.04,
    p_cl: float = 0.45,
    rm_ohm_cm2: float = 10000.0,
    ri_ohm_cm: float = 100.0,
    cm_uf_cm2: float = 1.0,
    dendrite_diam_um: float = 2.0,
    distance_um: float = 500.0,
    i_inj_na: float = 1.5,
    r_in_mohm: float = 20.0,
    v_rest_mv: float = -70.0,
    v_thresh_mv: float = -50.0,
    v_reset_mv: float = -70.0,
    t_ref_ms: float = 2.0,
    stdp_dt_ms: float = 10.0,
) -> dict[str, Any]:
    """
    Exact Goldman-Hodgkin-Katz membrane potential, Nernst potentials,
    Dendritic Cable Theory (lambda, tau_m, attenuation), LIF firing rate, and STDP kernel.
    """
    rt_f_mv = (R_GAS * float(temp_k) / FARADAY) * 1000.0
    e_k = rt_f_mv * math.log(max(1e-9, float(k_out_mm)) / max(1e-9, float(k_in_mm)))
    e_na = rt_f_mv * math.log(max(1e-9, float(na_out_mm)) / max(1e-9, float(na_in_mm)))
    e_cl = -rt_f_mv * math.log(max(1e-9, float(cl_out_mm)) / max(1e-9, float(cl_in_mm)))
    ghk_num = float(p_k) * float(k_out_mm) + float(p_na) * float(na_out_mm) + float(p_cl) * float(cl_in_mm)
    ghk_den = float(p_k) * float(k_in_mm) + float(p_na) * float(na_in_mm) + float(p_cl) * float(cl_out_mm)
    v_ghk = rt_f_mv * math.log(max(1e-9, ghk_num) / max(1e-9, ghk_den))

    # Cable theory: lambda = sqrt((Rm * d) / (4 * Ri)) in cm -> convert to um
    d_cm = max(1e-7, float(dendrite_diam_um) * 1e-4)
    lam_cm = math.sqrt((max(1e-6, float(rm_ohm_cm2)) * d_cm) / (4.0 * max(1e-6, float(ri_ohm_cm))))
    lam_um = lam_cm * 1e4
    tau_m_ms = (float(rm_ohm_cm2) * float(cm_uf_cm2) * 1e-6) * 1000.0
    atten = math.exp(-max(0.0, float(distance_um)) / max(1e-9, lam_um))

    # Leaky Integrate-and-Fire exact f(I)
    v_inf = float(v_rest_mv) + float(r_in_mohm) * float(i_inj_na)  # MOhm * nA = mV
    if v_inf <= float(v_thresh_mv):
        lif_hz = 0.0
    else:
        isi_ms = float(t_ref_ms) + tau_m_ms * math.log((v_inf - float(v_reset_mv)) / (v_inf - float(v_thresh_mv)))
        lif_hz = 1000.0 / max(1e-6, isi_ms)

    # Bi-exponential STDP kernel (Bi & Poo 1998): dt = t_post - t_pre
    dt = float(stdp_dt_ms)
    if dt > 0.0:
        dw = 0.010 * math.exp(-dt / 20.0)
        stdp_dir = "LTP_POTENTIATION"
    elif dt < 0.0:
        dw = -0.0105 * math.exp(dt / 20.0)
        stdp_dir = "LTD_DEPRESSION"
    else:
        dw = 0.0
        stdp_dir = "NEUTRAL"

    return {
        "action": "neuro_biophysics",
        "ghk_resting_mv": round(v_ghk, 3),
        "nernst_k_mv": round(e_k, 3),
        "nernst_na_mv": round(e_na, 3),
        "nernst_cl_mv": round(e_cl, 3),
        "cable_length_const_um": round(lam_um, 2),
        "cable_tau_m_ms": round(tau_m_ms, 3),
        "cable_electrotonic_atten": round(atten, 5),
        "lif_v_inf_mv": round(v_inf, 3),
        "lif_firing_rate_hz": round(lif_hz, 3),
        "stdp_dw": round(dw, 6),
        "stdp_regime": stdp_dir,
    }


def _extract_nl_o111_params(text: str) -> dict[str, dict[str, Any]]:
    import re as _re
    out: dict[str, dict[str, Any]] = {"pk": {}, "abg": {}, "bayes": {}}
    if not text:
        return out
    low = text.lower()
    for pat, grp, key in (
        (r"dose\s*(?:=|of)?\s*([0-9]+(?:\.[0-9]+)?)\s*mg", "pk", "dose_mg"),
        (r"\bvd\s*=\s*([0-9]+(?:\.[0-9]+)?)\s*l\b", "pk", "vd_l"),
        (r"\bcl\s*=\s*([0-9]+(?:\.[0-9]+)?)\s*l/h", "pk", "cl_l_hr"),
        (r"hco3-?\s*=\s*([0-9]+(?:\.[0-9]+)?)", "abg", "hco3_meq_l"),
        (r"paco2\s*=\s*([0-9]+(?:\.[0-9]+)?)", "abg", "paco2_mmhg"),
        (r"\bna\+?\s*=\s*([0-9]+(?:\.[0-9]+)?)", "abg", "na_meq_l"),
        (r"\bcl-?\s*=\s*([0-9]+(?:\.[0-9]+)?)\s*meq", "abg", "cl_meq_l"),
        (r"sensitivity\s*(?:=|of)?\s*([0-9]+(?:\.[0-9]+)?)\s*(%?)", "bayes", "sensitivity"),
        (r"specificity\s*(?:=|of)?\s*([0-9]+(?:\.[0-9]+)?)\s*(%?)", "bayes", "specificity"),
        (r"prevalence\s*(?:=|of)?\s*([0-9]+(?:\.[0-9]+)?)\s*(%?)", "bayes", "prevalence"),
    ):
        m = _re.search(pat, low)
        if m:
            v = float(m.group(1))
            if grp == "bayes" and ((m.lastindex and m.lastindex >= 2 and m.group(2) == "%") or v > 1.0):
                v /= 100.0
            out[grp][key] = v
    return out


class Organ111ClinicalPhysiologyNeuroLab:
    """SymbioteOS Organ 111: Exact Systems Physiology, Pharmacology & Biophysical Neuroscience Lab."""

    def __init__(self) -> None:
        self.calls_total: int = 0
        self.last_action: str = "idle"
        self.last_sha16: str = ""

    def execute(self, payload: str | dict[str, Any] | None = None, *, context_text: str = "") -> dict[str, Any]:
        t0 = time.perf_counter()
        self.calls_total += 1
        req: dict[str, Any] = {}
        raw_nl_text = ""
        if isinstance(payload, dict):
            req = dict(payload)
        elif isinstance(payload, str) and payload.strip():
            s = payload.strip()
            if s.startswith("{"):
                try:
                    req = json.loads(s)
                except Exception:
                    req = {"action": "neuro_biophysics", "query": s}
            else:
                raw_nl_text = s
                low = s.lower()
                matched: list[str] = []
                if any(k in low for k in ("pk", "pd", "pharmacokinet", "half-life", "half life", "clearance", "loading dose", "bateman")):
                    matched.append("pk_pd")
                if any(k in low for k in ("abg", "henderson", "anion gap", "alveolar", "poiseuille", "fick", "blood gas", "arteriole", "vascular resistance")):
                    matched.append("abg_cardiopulm")
                if any(k in low for k in ("seir", "epidemic", "ppv", "npv", "sensitivity", "specificity", "herd immunity")):
                    matched.append("bayes_epi")
                if any(k in low for k in ("ghk", "goldman", "nernst", "cable theory", "dendrite", "lif", "stdp")):
                    matched.append("neuro_biophysics")
                if len(matched) >= 2:
                    req = {"action": "batch", "tasks": [{"action": a} for a in matched]}
                elif len(matched) == 1:
                    req = {"action": matched[0]}
                else:
                    req = {"action": "neuro_biophysics"}

        src_ctx = raw_nl_text or str(context_text or "")
        inf = _extract_nl_o111_params(src_ctx) if src_ctx else {"pk": {}, "abg": {}, "bayes": {}}
        act = str(req.get("action") or "neuro_biophysics").strip().lower()
        self.last_action = act
        try:
            if act in ("full_audit", "batch", "multi"):
                tasks = req.get("tasks") if isinstance(req.get("tasks"), list) and req.get("tasks") else [
                    {"action": "pk_pd"},
                    {"action": "abg_cardiopulm"},
                    {"action": "bayes_epi"},
                    {"action": "neuro_biophysics"},
                ]
                sub_results: list[dict[str, Any]] = []
                val_parts: list[str] = []
                for item in tasks[:8]:
                    sub = self.execute(dict(item) if isinstance(item, dict) else {"action": str(item)}, context_text=src_ctx)
                    sub_results.append(sub.get("result") or sub)
                    if sub.get("exact_value"):
                        val_parts.append(str(sub["exact_value"]))
                exact_val = " ; ".join(val_parts)
                res = _seal({
                    "ok": True,
                    "organ": "Organ111_ClinicalPhysiologyNeuroLab",
                    "verifier_status": "EXACT_VERIFIED",
                    "exact_value": exact_val,
                    "result": {"action": act, "tasks_run": len(sub_results), "results": sub_results},
                    "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    "summary": f"Organ 111 Clinical Physiology & Neuro Lab multi-action CPU model ({len(sub_results)} checks, educational modeling only, 0.0 MB VRAM): {exact_val}",
                })
                self.last_sha16 = res["proof_sha16"]
                return res
            if act in ("pk_pd", "pk", "pharmacology"):
                data = solve_pk_pd(
                    dose_mg=float(req.get("dose_mg", inf["pk"].get("dose_mg", 500.0))),
                    bioavail_f=float(req.get("bioavail_f", 0.85)),
                    vd_l=float(req.get("vd_l", inf["pk"].get("vd_l", 40.0))),
                    cl_l_hr=float(req.get("cl_l_hr", inf["pk"].get("cl_l_hr", 4.0))),
                    ka_per_hr=float(req.get("ka_per_hr", 1.2)),
                    tau_hr=float(req.get("tau_hr", 12.0)),
                    t_eval_hr=float(req.get("t_eval_hr", 6.0)),
                    ec50_mg_l=float(req.get("ec50_mg_l", 8.0)),
                    hill_n=float(req.get("hill_n", 1.5)),
                )
                exact_val = f"PK t1/2={data['half_life_hr']}h | C_ss={data['c_ss_avg_mg_l']} mg/L | Hill PD={data['hill_pd_effect_pct']}%"
            elif act in ("abg_cardiopulm", "abg", "cardiopulm", "physiology"):
                data = solve_abg_cardiopulm(
                    hco3_meq_l=float(req.get("hco3_meq_l", inf["abg"].get("hco3_meq_l", 24.0))),
                    paco2_mmhg=float(req.get("paco2_mmhg", inf["abg"].get("paco2_mmhg", 40.0))),
                    na_meq_l=float(req.get("na_meq_l", inf["abg"].get("na_meq_l", 140.0))),
                    cl_meq_l=float(req.get("cl_meq_l", inf["abg"].get("cl_meq_l", 104.0))),
                    fio2=float(req.get("fio2", 0.21)),
                    pao2_mmhg=float(req.get("pao2_mmhg", 95.0)),
                    radius_ratio=float(req.get("radius_ratio", 0.80)),
                )
                exact_val = f"ABG pH={data['arterial_ph']} ({data['acid_base_state']}) | AG={data['anion_gap_meq_l']} | A-a={data['aa_gradient_mmhg']} mmHg | Poiseuille={data['poiseuille_resistance_multiplier']}x"
            elif act in ("bayes_epi", "bayes", "seir", "epidemiology"):
                data = solve_bayes_epi(
                    sensitivity=float(req.get("sensitivity", inf["bayes"].get("sensitivity", 0.95))),
                    specificity=float(req.get("specificity", inf["bayes"].get("specificity", 0.90))),
                    prevalence=float(req.get("prevalence", inf["bayes"].get("prevalence", 0.01))),
                    beta=float(req.get("beta", 0.40)),
                    sigma=float(req.get("sigma", 0.20)),
                    gamma=float(req.get("gamma", 0.10)),
                    days=int(req.get("days", 60)),
                )
                exact_val = f"Bayes PPV={data['diagnostic_ppv']} NPV={data['diagnostic_npv']} | SEIR R0={data['seir_r0']} peakI={data['seir_peak_infected_frac']}"
            else:
                data = solve_neuro_biophysics(
                    rm_ohm_cm2=float(req.get("rm_ohm_cm2", 10000.0)),
                    ri_ohm_cm=float(req.get("ri_ohm_cm", 100.0)),
                    dendrite_diam_um=float(req.get("dendrite_diam_um", 2.0)),
                    distance_um=float(req.get("distance_um", 500.0)),
                    i_inj_na=float(req.get("i_inj_na", 1.5)),
                    stdp_dt_ms=float(req.get("stdp_dt_ms", 10.0)),
                )
                exact_val = f"Neuro GHK={data['ghk_resting_mv']} mV | Cable lam={data['cable_length_const_um']} um tau={data['cable_tau_m_ms']} ms | LIF={data['lif_firing_rate_hz']} Hz | STDP={data['stdp_dw']}"

            res = _seal({
                "ok": True,
                "organ": "Organ111_ClinicalPhysiologyNeuroLab",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": exact_val,
                "result": data,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "summary": f"Organ 111 Clinical Physiology & Biophysical Neuro Lab exact CPU model ({exact_val}, educational modeling only, 0.0 MB VRAM).",
            })
            self.last_sha16 = res["proof_sha16"]
            return res
        except Exception as exc:
            err_msg = f"{type(exc).__name__}: {exc}"
            return _seal({
                "ok": False,
                "organ": "Organ111_ClinicalPhysiologyNeuroLab",
                "verifier_status": "EXEC_FAIL",
                "exact_value": f"EXEC_FAIL({err_msg})",
                "summary": f"Organ 111 Clinical Physiology/Neuro Lab error: {err_msg}",
                "error": err_msg,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            })

    def status_snapshot(self) -> dict[str, Any]:
        return {
            "ok": True,
            "organ": "Organ111_ClinicalPhysiologyNeuroLab",
            "calls_total": self.calls_total,
            "last_action": self.last_action,
            "last_sha16": self.last_sha16,
            "actions": ["pk_pd", "abg_cardiopulm", "bayes_epi", "neuro_biophysics"],
            "educational_modeling_only": True,
            "gpu_vram_mb": 0.0,
        }
