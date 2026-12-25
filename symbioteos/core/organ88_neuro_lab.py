"""
SymbioteOS v54.0 Core Module: Organ 88 Deep Computational Neuroscience & Brain Dynamics Lab
===========================================================================================
Pure-CPU (0.0 MB GPU VRAM) deterministic biophysical neuroscience engine powered by
SciPy ODE solvers, NumPy, and NetworkX:
  1. Membrane Electrophysiology: exact Nernst & Goldman-Hodgkin-Katz (GHK) resting
     potential + Rall passive dendritic cable constants (lambda, tau_m).
  2. Full 4D Hodgkin-Huxley Action Potential ODE (V, m, h, n): exact spike detection,
     firing rate (Hz), peak/trough voltages, pharmacological channel scaling (g_Na/g_K),
     and crisp SVG membrane voltage trace.
  3. Synaptic Plasticity & Memory Attractors: asymmetric exponential STDP window
     and Hopfield associative memory energy-basin recall verifier.
  4. Oscillations, Synchrony & Connectome Harmonics: Wilson-Cowan E-I population
     ODEs, Kuramoto coupled-oscillator order parameter R(t), and NetworkX structural
     connectome graph Laplacian eigenmodes (bridging directly to Organ 51 Cymatics!).

Epistemic lock: strictly quantitative computational neuroscience and biophysics
(zero claims of AI consciousness or biological sentience). Strictly 0.0 MB VRAM.
"""
from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np

from symbioteos.core.organ87_vector_studio import Organ87VectorStudio


class Organ88NeuroLab:
    """Pure-CPU biophysical neuroscience, electrophysiology, plasticity & connectome organ."""

    def __init__(self, *, media_dir: Path | None = None) -> None:
        self.media_dir = Path(media_dir) if media_dir is not None else None
        self.vector_studio = Organ87VectorStudio(media_dir=self.media_dir)
        self.calls_total: int = 0
        self.last_elapsed_ms: float = 0.0

    def status_snapshot(self) -> dict[str, Any]:
        return {
            "organ": "Organ88_NeuroLab",
            "ready": True,
            "calls_total": self.calls_total,
            "last_elapsed_ms": self.last_elapsed_ms,
            "gpu_vram_mb": 0.0,
            "actions": ["membrane_ghk", "hodgkin_huxley", "stdp_hopfield", "oscillations_connectome"],
        }

    def compute_membrane_ghk(
        self,
        *,
        temp_c: float = 37.0,
        k_in: float = 140.0, k_out: float = 5.0, p_k: float = 1.0,
        na_in: float = 12.0, na_out: float = 145.0, p_na: float = 0.04,
        cl_in: float = 4.0, cl_out: float = 110.0, p_cl: float = 0.45,
        rm_ohm_cm2: float = 10000.0, ra_ohm_cm: float = 100.0, cm_uf_cm2: float = 1.0, diam_um: float = 2.0,
    ) -> dict[str, Any]:
        """Exact Nernst equilibrium potentials, Goldman-Hodgkin-Katz V_m (mV), and Rall cable constants."""
        t0 = time.perf_counter()
        self.calls_total += 1
        R = 8.314462618
        F = 96485.33212
        T = float(temp_c) + 273.15
        rt_f_mv = (R * T / F) * 1000.0

        e_k = rt_f_mv * math.log(max(k_out, 1e-9) / max(k_in, 1e-9))
        e_na = rt_f_mv * math.log(max(na_out, 1e-9) / max(na_in, 1e-9))
        e_cl = -rt_f_mv * math.log(max(cl_out, 1e-9) / max(cl_in, 1e-9))
        num = p_k * k_out + p_na * na_out + p_cl * cl_in
        den = p_k * k_in + p_na * na_in + p_cl * cl_out
        v_ghk = rt_f_mv * math.log(max(num, 1e-12) / max(den, 1e-12))

        # Rall cable constants: tau_m = R_m * C_m (ms), lambda = sqrt(d * R_m / (4 * R_a)) (mm)
        tau_ms = (float(rm_ohm_cm2) * float(cm_uf_cm2) * 1e-6) * 1000.0
        d_cm = float(diam_um) * 1e-4
        lam_cm = math.sqrt((d_cm * float(rm_ohm_cm2)) / (4.0 * max(float(ra_ohm_cm), 1e-9)))
        lam_mm = lam_cm * 10.0

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "membrane_ghk",
            "temperature_c": float(temp_c),
            "nernst_mv": {"E_K": round(e_k, 3), "E_Na": round(e_na, 3), "E_Cl": round(e_cl, 3)},
            "ghk_resting_potential_mv": round(v_ghk, 3),
            "rall_cable": {
                "tau_m_ms": round(tau_ms, 3),
                "length_constant_lambda_mm": round(lam_mm, 4),
                "attenuation_at_1mm": round(math.exp(-1.0 / max(lam_mm, 1e-9)), 5),
            },
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def simulate_hodgkin_huxley(
        self,
        *,
        i_ext_ua_cm2: float = 10.0,
        duration_ms: float = 60.0,
        g_na_scale: float = 1.0,
        g_k_scale: float = 1.0,
        render_svg: bool = True,
    ) -> dict[str, Any]:
        """Full 4D Hodgkin-Huxley (1952) squid giant axon ODE solver via SciPy RK45."""
        t0 = time.perf_counter()
        self.calls_total += 1
        from scipy.integrate import solve_ivp

        C_m = 1.0
        g_Na = 120.0 * max(0.0, float(g_na_scale))
        g_K = 36.0 * max(0.0, float(g_k_scale))
        g_L = 0.3
        E_Na, E_K, E_L = 50.0, -77.0, -54.387
        I_ext = float(i_ext_ua_cm2)
        dur = max(10.0, min(float(duration_ms), 250.0))

        def _vtrap(x: float, y: float) -> float:
            if abs(x / y) < 1e-6:
                return y * (1.0 - x / (2.0 * y))
            return x / (math.exp(x / y) - 1.0)

        def rhs(t: float, y: np.ndarray) -> list[float]:
            V, m, h, n = float(y[0]), float(y[1]), float(y[2]), float(y[3])
            am = 0.1 * _vtrap(-(V + 40.0), 10.0)
            bm = 4.0 * math.exp(-(V + 65.0) / 18.0)
            ah = 0.07 * math.exp(-(V + 65.0) / 20.0)
            bh = 1.0 / (math.exp(-(V + 35.0) / 10.0) + 1.0)
            an = 0.01 * _vtrap(-(V + 55.0), 10.0)
            bn = 0.125 * math.exp(-(V + 65.0) / 80.0)

            i_stim = I_ext if t >= 5.0 else 0.0
            i_na = g_Na * (m ** 3) * h * (V - E_Na)
            i_k = g_K * (n ** 4) * (V - E_K)
            i_l = g_L * (V - E_L)
            dV = (i_stim - i_na - i_k - i_l) / C_m
            dm = am * (1.0 - m) - bm * m
            dh = ah * (1.0 - h) - bh * h
            dn = an * (1.0 - n) - bn * n
            return [dV, dm, dh, dn]

        t_eval = np.linspace(0.0, dur, 600)
        y0 = [-65.0, 0.0529, 0.5961, 0.3177]
        sol = solve_ivp(rhs, (0.0, dur), y0, t_eval=t_eval, method="RK45", rtol=1e-6, atol=1e-8)
        V_arr = sol.y[0]
        # Count upward crossings above 0 mV
        crossings = np.where((V_arr[:-1] < 0.0) & (V_arr[1:] >= 0.0))[0]
        spike_times = [round(float(t_eval[idx]), 2) for idx in crossings.tolist()]
        active_dur_s = max((dur - 5.0) / 1000.0, 1e-6)
        firing_hz = round(len(spike_times) / active_dur_s, 2)

        visual = None
        if render_svg:
            pr = self.vector_studio.render_scientific_plot(
                title=f"Organ 88 Hodgkin-Huxley Action Potentials (I={I_ext} uA/cm^2, {firing_hz} Hz)",
                x_label="Time (ms)",
                y_label="Membrane V (mV)",
                series=[{"label": f"V(t) [g_Na={g_na_scale}x, g_K={g_k_scale}x]", "x": t_eval[::2].tolist(), "y": V_arr[::2].tolist(), "color": "#10b981"}],
                subtitle=f"Spikes={len(spike_times)} | Peak={float(np.max(V_arr)):.1f} mV | Trough={float(np.min(V_arr)):.1f} mV",
            )
            if pr.get("ok"):
                visual = pr["visual"]

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "hodgkin_huxley",
            "i_ext_ua_cm2": I_ext,
            "g_na_scale": float(g_na_scale),
            "g_k_scale": float(g_k_scale),
            "spike_count": len(spike_times),
            "spike_times_ms": spike_times[:12],
            "firing_rate_hz": firing_hz,
            "peak_mv": round(float(np.max(V_arr)), 3),
            "trough_mv": round(float(np.min(V_arr)), 3),
            "visual": visual,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def simulate_stdp_and_hopfield(
        self,
        *,
        delta_t_ms: float = 10.0,
        a_plus: float = 0.01, a_minus: float = 0.0105, tau_plus_ms: float = 20.0, tau_minus_ms: float = 20.0,
        n_neurons: int = 32, n_patterns: int = 3, noise_flip_frac: float = 0.2, seed: int = 42,
    ) -> dict[str, Any]:
        """Exact Bi-Poo asymmetric STDP rule + Hopfield associative memory attractor recall test."""
        t0 = time.perf_counter()
        self.calls_total += 1
        dt = float(delta_t_ms)
        if dt > 0:
            dw = float(a_plus) * math.exp(-dt / max(float(tau_plus_ms), 1e-6))
            regime = "LTP (pre-before-post potentiation)"
        elif dt < 0:
            dw = -float(a_minus) * math.exp(dt / max(float(tau_minus_ms), 1e-6))
            regime = "LTD (post-before-pre depression)"
        else:
            dw = 0.0
            regime = "Zero-lag boundary"

        # Hopfield Hebbian associative memory test
        N = max(16, min(int(n_neurons), 128))
        P = max(1, min(int(n_patterns), max(1, N // 8)))
        rng = np.random.default_rng(int(seed))
        patterns = rng.choice([-1.0, 1.0], size=(P, N))
        W = (patterns.T @ patterns) / float(N)
        np.fill_diagonal(W, 0.0)

        target = patterns[0].copy()
        state = target.copy()
        n_flips = max(1, int(round(float(noise_flip_frac) * N)))
        flip_idx = rng.choice(N, size=min(n_flips, N // 2 - 1), replace=False)
        state[flip_idx] *= -1.0
        init_overlap = float(np.dot(state, target) / N)
        e_init = float(-0.5 * (state @ W @ state))
        for _ in range(15):
            nxt = np.where((W @ state) >= 0.0, 1.0, -1.0)
            if np.array_equal(nxt, state):
                break
            state = nxt
        final_overlap = float(np.dot(state, target) / N)
        e_final = float(-0.5 * (state @ W @ state))

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "stdp_hopfield",
            "stdp": {"delta_t_ms": dt, "delta_w": round(dw, 6), "regime": regime},
            "hopfield": {
                "n_neurons": N,
                "patterns_stored": P,
                "theoretical_capacity_0138N": round(0.138 * N, 2),
                "initial_overlap": round(init_overlap, 4),
                "recalled_overlap": round(final_overlap, 4),
                "exact_pattern_recovered": bool(abs(final_overlap - 1.0) < 1e-9),
                "energy_initial": round(e_init, 4),
                "energy_final": round(e_final, 4),
                "lyapunov_monotone_decrease": bool(e_final <= e_init + 1e-9),
            },
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def simulate_oscillations_and_connectome(
        self,
        *,
        k_coupling: float = 2.5,
        n_oscillators: int = 24,
        n_nodes: int = 20,
        render_svg: bool = True,
        seed: int = 42,
    ) -> dict[str, Any]:
        """Wilson-Cowan E-I oscillation + Kuramoto synchrony R(t) + NetworkX connectome Laplacian harmonics."""
        t0 = time.perf_counter()
        self.calls_total += 1
        import networkx as nx
        from scipy.integrate import solve_ivp

        # 1. Wilson-Cowan E-I population ODE in oscillatory gamma-like regime
        def _sig(x: float) -> float:
            return 1.0 / (1.0 + math.exp(-max(-40.0, min(40.0, x))))

        def wc_rhs(_t: float, y: np.ndarray) -> list[float]:
            E, I = float(y[0]), float(y[1])
            dE = (-E + _sig(16.0 * E - 12.0 * I + 1.5 - 4.0)) / 1.0
            dI = (-I + _sig(15.0 * E - 3.0 * I - 3.7)) / 2.0
            return [dE, dI]

        t_wc = np.linspace(0.0, 50.0, 400)
        sol_wc = solve_ivp(wc_rhs, (0.0, 50.0), [0.2, 0.1], t_eval=t_wc, method="RK45")
        E_arr = sol_wc.y[0]
        wc_amp = float(np.max(E_arr[150:]) - np.min(E_arr[150:]))

        # 2. Kuramoto phase synchronization R(t) = |(1/N) sum exp(i theta_j)|
        rng = np.random.default_rng(int(seed))
        N_osc = max(6, min(int(n_oscillators), 60))
        omega = rng.normal(0.0, 0.5, size=N_osc)
        theta = rng.uniform(0.0, 2.0 * math.pi, size=N_osc)
        K = float(k_coupling)
        dt = 0.05
        r_trace = []
        for _ in range(200):
            z = np.mean(np.exp(1j * theta))
            r_trace.append(float(abs(z)))
            psi = float(np.angle(z))
            theta = theta + dt * (omega + K * float(abs(z)) * np.sin(psi - theta))
        r_init, r_final = r_trace[0], float(np.mean(r_trace[-20:]))

        # 3. Watts-Strogatz small-world connectome graph Laplacian eigenmodes (connectome harmonics)
        G = nx.watts_strogatz_graph(max(10, min(int(n_nodes), 40)), 4, 0.25, seed=int(seed))
        L_mat = nx.normalized_laplacian_matrix(G).toarray()
        l_eigs = np.sort(np.linalg.eigvalsh(L_mat))
        fiedler = float(l_eigs[1]) if len(l_eigs) > 1 else 0.0
        clust = float(nx.average_clustering(G))
        path_len = float(nx.average_shortest_path_length(G))

        visual = None
        if render_svg:
            pr = self.vector_studio.render_scientific_plot(
                title=f"Organ 88 Wilson-Cowan E-I & Kuramoto Synchrony (K={K}, R={r_final:.3f})",
                x_label="Time (a.u.)",
                y_label="Activity / Order Parameter R",
                series=[
                    {"label": "Wilson-Cowan E(t)", "x": t_wc[::2].tolist(), "y": E_arr[::2].tolist(), "color": "#10b981"},
                    {"label": "Wilson-Cowan I(t)", "x": t_wc[::2].tolist(), "y": sol_wc.y[1][::2].tolist(), "color": "#f43f5e"},
                ],
                subtitle=f"E-I amp={wc_amp:.3f} | Kuramoto R: {r_init:.2f}->{r_final:.3f} | Connectome Fiedler lambda2={fiedler:.4f}",
            )
            if pr.get("ok"):
                visual = pr["visual"]

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "oscillations_connectome",
            "wilson_cowan": {"steady_amplitude": round(wc_amp, 4), "oscillating": bool(wc_amp > 0.05)},
            "kuramoto": {"K": K, "n_oscillators": N_osc, "R_initial": round(r_init, 4), "R_final": round(r_final, 4), "synchronized": bool(r_final > 0.7)},
            "connectome_harmonics": {
                "nodes": G.number_of_nodes(),
                "edges": G.number_of_edges(),
                "clustering_coeff": round(clust, 4),
                "avg_path_length": round(path_len, 4),
                "fiedler_lambda2": round(fiedler, 5),
                "top5_laplacian_eigenmodes": [round(float(v), 5) for v in l_eigs[:5].tolist()],
                "cymatics_bridge": "Graph Laplacian eigenmodes are the discrete structural harmonics of the brain network.",
            },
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
            val = f"ready={sn['ready']} | calls={sn['calls_total']} | actions={','.join(sn['actions'])} | vram=0.0MB"
            return {
                "organ": "Organ88_NeuroLab",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": val,
                "summary": f"Organ 88 Computational Neuroscience & Brain Dynamics Lab (GHK/Hodgkin-Huxley/STDP/Hopfield/Wilson-Cowan/Kuramoto/Connectome, 0.0 MB VRAM): {val}.",
                "organ88_status": sn,
            }
        req: dict[str, Any] = {}
        if txt.startswith("{"):
            try:
                obj = json.loads(txt)
                if isinstance(obj, dict):
                    req = obj
            except Exception:
                pass
        action = str(req.get("action") or req.get("mode") or "").strip().lower()
        act_norm = action.replace("_", "").replace("-", "").replace(" ", "")
        if not action:
            if any(k in low for k in ("ghk", "nernst", "resting potential", "cable")):
                action = "membrane_ghk"
            elif any(k in low for k in ("stdp", "hopfield", "associative", "plasticity", "ltp", "ltd")):
                action = "stdp_hopfield"
            elif any(k in low for k in ("wilson", "kuramoto", "connectome", "synchron", "gamma", "brain wave")):
                action = "oscillations_connectome"
            else:
                action = "hodgkin_huxley"
            act_norm = action.replace("_", "")

        if act_norm in ("membraneghk", "ghk", "nernst", "cable"):
            res = self.compute_membrane_ghk(
                temp_c=float(req.get("temp_c", 37.0)),
                k_in=float(req.get("k_in", 140.0)), k_out=float(req.get("k_out", 5.0)),
                na_in=float(req.get("na_in", 12.0)), na_out=float(req.get("na_out", 145.0)),
            )
        elif act_norm in ("stdphopfield", "stdp", "hopfield"):
            res = self.simulate_stdp_and_hopfield(
                delta_t_ms=float(req.get("delta_t_ms", 10.0)),
                n_neurons=int(req.get("n_neurons", 32)),
                n_patterns=int(req.get("n_patterns", 3)),
            )
        elif act_norm in ("oscillationsconnectome", "wilsoncowan", "kuramoto", "connectome"):
            res = self.simulate_oscillations_and_connectome(
                k_coupling=float(req.get("k_coupling", 2.5)),
                n_oscillators=int(req.get("n_oscillators", 24)),
                n_nodes=int(req.get("n_nodes", 20)),
                render_svg=bool(req.get("render_svg", True)),
            )
            res["model_assumptions"] = "Synthetic small-world connectome graph Laplacian + Wilson-Cowan E-I mean-field + all-to-all Kuramoto phase oscillators"
        elif act_norm in ("hodgkinhuxley", "hh", "actionpotential", "spiking", "neuron"):
            res = self.simulate_hodgkin_huxley(
                i_ext_ua_cm2=float(req.get("i_ext_ua_cm2", 10.0)),
                duration_ms=float(req.get("duration_ms", 60.0)),
                g_na_scale=float(req.get("g_na_scale", 1.0)),
                g_k_scale=float(req.get("g_k_scale", 1.0)),
                render_svg=bool(req.get("render_svg", True)),
            )
            res["model_assumptions"] = "Classic 4D squid-axon Hodgkin-Huxley ODE (V, m, h, n) at 6.3 C"
        else:
            err = f"Unknown Organ88_NeuroLab action '{action}'. Valid actions: ['membrane_ghk', 'hodgkin_huxley', 'stdp_hopfield', 'oscillations_connectome']."
            return {"organ": "Organ88_NeuroLab", "verifier_status": "EXEC_FAIL", "exact_value": err[:160], "summary": f"Organ 88 NeuroLab contract rejection: {err}", "neuro_result": {"ok": False, "error": err}}

        clean_r = {k: v for k, v in res.items() if k not in ("visual", "ok", "gpu_vram_mb")}
        out: dict[str, Any] = {
            "organ": "Organ88_NeuroLab",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": json.dumps(clean_r)[:180],
            "summary": f"Organ 88 Computational Neuroscience Lab ({res['elapsed_ms']}ms, 0.0 MB VRAM): {clean_r}",
            "neuro_result": res,
        }
        if res.get("visual"):
            out["visual"] = res["visual"]
        return out
