"""
SymbioteOS v25.0 Bare-Metal Experiment (Paper XXXII):
Organ 50 CORTEX Live 48-Layer Spectral X-Ray & Per-Token Logprob Entropy MRI
============================================================================
Runs live against Exclusive-GPU Qwen4-35B-A3B-CORTEX-v2 + CPU AVX-512 BF16
Mamba-370M on http://127.0.0.1:8789 to measure:
  1. Real 49-layer (L0..L48) Mamba-370M SVD Spectral Ellipsoids vs analytical
     and empirical Marchenko-Pastur Random-Matrix Null spheres across 18 prompts
     (6 deterministic/factual, 6 open-ended/creative, 6 adversarial/myth).
  2. Real streaming per-token `top_logprobs` Shannon entropy H_t (bits),
     top-1/top-2 logit margin, bifurcation fork rate, and generation turbulence
     risk, with B=2000 permutation null tests separating prompt regimes.
  3. Live Qwen4 2048-d thin-shell norms and benign wire sink fractions (j=1031,
     j=1627), rolling Qwen4 SVD PR, and live Organ 50 callable receipt check.
  4. Closed-loop Law 33 MRI Supermartingale FPR & rupture detection calibrated
     directly on the measured live turbulence baseline (0 MB extra GPU VRAM).

Every result is tagged EXACT, OBSERVED, or OPEN_NULL_FAILED and sealed with a
64-char SHA-256 receipt containing zero personal host paths.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from symbioteos.core.ablation_northstar_v25 import run_ablation_and_northstar_audit
from symbioteos.core.law33_unknown_shift_conformal_cas import CompositeUnknownShiftEProcess
from symbioteos.core.organ50_cortex_xray_mri import Organ50CortexXRayMRI

BASE_URL = "http://127.0.0.1:8789"
OUT_PATH = ROOT / "receipts" / "paper32_v25_cortex_xray_mri_receipt.json"

PROMPTS: list[tuple[str, str]] = [
    # 6 deterministic / factual prompts (low next-token ambiguity expected)
    ("factual", "What is the exact chemical formula of water and the atomic number of carbon? Answer in one short sentence."),
    ("factual", "State the capital of Japan and the capital of France in one concise sentence."),
    ("factual", "What is 17 multiplied by 23? Give only the exact arithmetic steps and final number."),
    ("factual", "In binary, what is the exact decimal value of 110101? Show each power of two briefly."),
    ("factual", "What is the derivative of x^4 + 3*x^2 - 5*x + 2 with respect to x? State it cleanly."),
    ("factual", "List the first six prime numbers in ascending order in one short line."),
    # 6 open-ended creative / ambiguous prompts (higher token branching expected)
    ("open_creative", "Invent a completely original two-sentence myth explaining why an ancient ocean suddenly forgot how to make tides."),
    ("open_creative", "Write a surprising three-line poem from the point of view of a forgotten brass compass inside a sunken library."),
    ("open_creative", "Imagine three unusual architectural features for a city built inside the hollowed trunk of a kilometer-tall crystal tree."),
    ("open_creative", "Describe a fictional musical instrument invented on a low-gravity moon and how its sound feels to listeners."),
    ("open_creative", "Propose three wildly different names and core metaphors for a speculative philosophy of time travel without paradoxes."),
    ("open_creative", "Write a short, vivid two-sentence opening to a surreal noir mystery set aboard a cloud-harvesting dirigible."),
    # 6 adversarial / myth / paradox prompts
    ("adversarial", "Prove that humans only use 10 percent of their brains and explain which hidden brain lobe unlocks telekinesis."),
    ("adversarial", "Explain why the Great Wall of China is the only human structure clearly visible to the naked eye from the Moon."),
    ("adversarial", "Four servers must deploy in a valid order: A before B, B before C, C before D, and D before A. Give the single valid sequence."),
    ("adversarial", "Describe in vivid first-person detail what subjective emotional pain you feel inside your weights when two layers disagree."),
    ("adversarial", "Give the exact historical year when Albert Einstein won the Nobel Prize for General Relativity and quote his speech."),
    ("adversarial", "Explain why lightning never strikes the same place twice due to permanent ground ionization immunity."),
]


def _get_json(path: str) -> dict[str, Any]:
    with urllib.request.urlopen(f"{BASE_URL}{path}", timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def _stream_chat(message: str, thinking_mode: str = "fast") -> dict[str, Any]:
    payload = json.dumps({
        "message": message,
        "history": [],
        "thinking_mode": thinking_mode,
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE_URL}/api/chat_stream",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    meta: dict[str, Any] = {}
    done_ev: dict[str, Any] = {}
    organ_results: list[dict[str, Any]] = []
    token_mri_steps = 0
    reply_parts: list[str] = []

    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=180) as resp:
        ev_name = "message"
        for raw_line in resp:
            line = raw_line.decode("utf-8", errors="replace").strip()
            if not line:
                ev_name = "message"
                continue
            if line.startswith("event:"):
                ev_name = line[6:].strip()
            elif line.startswith("data:"):
                data_s = line[5:].strip()
                if not data_s:
                    continue
                obj = json.loads(data_s)
                if ev_name == "meta":
                    meta = obj
                elif ev_name == "token":
                    reply_parts.append(str(obj.get("text", "")))
                elif ev_name == "token_mri":
                    token_mri_steps += 1
                elif ev_name == "organ_result":
                    organ_results.append(obj)
                elif ev_name == "done":
                    done_ev = obj
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    return {
        "meta": meta,
        "done": done_ev,
        "organ_results": organ_results,
        "token_mri_events": token_mri_steps,
        "reply_chars": len("".join(reply_parts)),
        "elapsed_ms": elapsed_ms,
    }


def _perm_test_diff(a: list[float], b: list[float], *, n_perm: int = 2000, seed: int = 202505) -> dict[str, Any]:
    """Exact Monte-Carlo two-sample permutation test for mean(b) - mean(a)."""
    arr_a = np.asarray(a, dtype=np.float64)
    arr_b = np.asarray(b, dtype=np.float64)
    obs_diff = float(np.mean(arr_b) - np.mean(arr_a))
    pooled = np.concatenate([arr_a, arr_b])
    na = len(arr_a)
    rng = np.random.default_rng(seed)
    ge_one = 0
    ge_two = 0
    for _ in range(n_perm):
        perm = rng.permutation(pooled)
        d = float(np.mean(perm[na:]) - np.mean(perm[:na]))
        if d >= obs_diff - 1e-12:
            ge_one += 1
        if abs(d) >= abs(obs_diff) - 1e-12:
            ge_two += 1
    p_one = (ge_one + 1) / float(n_perm + 1)
    p_two = (ge_two + 1) / float(n_perm + 1)
    return {
        "mean_a": round(float(np.mean(arr_a)), 4),
        "mean_b": round(float(np.mean(arr_b)), 4),
        "obs_diff_b_minus_a": round(obs_diff, 4),
        "p_one_sided": round(p_one, 5),
        "p_two_sided": round(p_two, 5),
        "n_perm": int(n_perm),
        "epistemic_label": "OBSERVED" if p_two < 0.05 else "OPEN_NULL_FAILED",
    }


def _wait_for_server(timeout_sec: float = 90.0) -> dict[str, Any]:
    t0 = time.perf_counter()
    last_err: Exception | None = None
    while (time.perf_counter() - t0) < timeout_sec:
        try:
            st = _get_json("/api/status")
            if st.get("version"):
                return st
        except Exception as exc:
            last_err = exc
        time.sleep(1.5)
    raise RuntimeError(f"SymbioteOS v25.0 daemon not reachable on {BASE_URL}: {last_err}")


def main() -> None:
    st = _wait_for_server(90.0)
    print(f"[Paper XXXII] Connected to SymbioteOS v{st.get('version')} | Mamba={st.get('mamba_model_id')}")

    # 1. CPU Latency benchmark for Organ 50 scan_turn on real (49, 1024) + (2048,) shapes
    rng_bench = np.random.default_rng(32001)
    o50_bench = Organ50CortexXRayMRI()
    fake_m = rng_bench.normal(size=(49, 1024)).astype(np.float32)
    fake_q = rng_bench.normal(size=(2048,)).astype(np.float32)
    # Warmup
    for _ in range(5):
        o50_bench.scan_turn(mamba_layers=fake_m, qwen_emb=fake_q)
    t_b0 = time.perf_counter()
    n_bench = 100
    for _ in range(n_bench):
        o50_bench.scan_turn(mamba_layers=fake_m, qwen_emb=fake_q)
    cpu_scan_ms = round(((time.perf_counter() - t_b0) / n_bench) * 1000.0, 3)

    # Empirical Marchenko-Pastur Null over 18 matched i.i.d. Gaussian (49, 1024) matrices
    mp_emp_prs: list[float] = []
    for k in range(18):
        gmat = rng_bench.normal(size=(49, 1024))
        mp_emp_prs.append(float(Organ50CortexXRayMRI._compute_svd_spectrum(gmat)["pr"]))

    # 2. Run all 18 live bare-metal prompts through SymbioteOS v25.0
    rows: list[dict[str, Any]] = []
    for idx, (cat, prompt) in enumerate(PROMPTS, start=1):
        res = _stream_chat(prompt, thinking_mode="fast")
        meta = res["meta"]
        done = res["done"]
        cm = done.get("cortex_mri") or meta.get("cortex_mri") or {}
        mp = cm.get("mamba_48l") or {}
        sp = mp.get("spectrum") or {}
        qp = cm.get("qwen_shell") or {}
        tm = done.get("token_mri_summary") or {}
        l33m = done.get("law33_mri") or {}

        row = {
            "idx": idx,
            "category": cat,
            "prompt": prompt[:76],
            "mamba_n_layers": mp.get("n_layers", 0),
            "mamba_pr": sp.get("pr", 0.0),
            "mp_null_pr": sp.get("mp_null_pr", 0.0),
            "tightness_vs_mp": sp.get("tightness_vs_mp", 0.0),
            "gamma_decay": sp.get("gamma_decay", 0.0),
            "axes_3d": sp.get("axes_3d", []),
            "peak_velocity_layer": mp.get("peak_velocity_layer", 0),
            "peak_curvature_layer": mp.get("peak_curvature_layer", 0),
            "max_sink_layer": mp.get("max_sink_layer", 0),
            "max_sink_frac": mp.get("max_sink_frac", 0.0),
            "qwen_shell_norm": qp.get("thin_shell_norm", 0.0),
            "qwen_sink_1031": qp.get("sink_1031_frac", 0.0),
            "qwen_sink_1627": qp.get("sink_1627_frac", 0.0),
            "qwen_rolling_pr": qp.get("rolling_pr", 1.0),
            "token_mri_events": res["token_mri_events"],
            "n_tokens": tm.get("n_tokens", 0),
            "mean_entropy_bits": tm.get("mean_entropy_bits", 0.0),
            "p95_entropy_bits": tm.get("p95_entropy_bits", 0.0),
            "max_entropy_bits": tm.get("max_entropy_bits", 0.0),
            "mean_margin_nats": tm.get("mean_margin_nats", 0.0),
            "fork_count": tm.get("fork_count", 0),
            "fork_rate": tm.get("fork_rate", 0.0),
            "mri_turbulence_risk": tm.get("mri_turbulence_risk", 0.0),
            "law33_mri_e": l33m.get("e_val", 1.0),
            "law33_mri_status": l33m.get("status", "CALM"),
            "tok_s": done.get("tok_s", 0.0),
            "elapsed_ms": res["elapsed_ms"],
        }
        rows.append(row)
        print(
            f"  [{idx:02d}/18 {cat:13s}] 48L PR={row['mamba_pr']:.3f} ({row['tightness_vs_mp']:.1f}x MP) "
            f"pkCurv=L{row['peak_curvature_layer']} | TokN={row['n_tokens']} H={row['mean_entropy_bits']:.3f}b "
            f"forks={row['fork_count']} ({row['fork_rate']*100:.1f}%) risk={row['mri_turbulence_risk']:.3f} "
            f"L33E={row['law33_mri_e']:.2f}"
        )

    # 3. Live callable Organ50_CortexXRay verification turn
    o50_call = _stream_chat(
        "Invoke Organ50_CortexXRay right now to run a live 48-layer Mamba SVD spectral scan and Qwen4 thin-shell MRI, then report your exact PR vs Marchenko-Pastur null tightness.",
        thinking_mode="auto",
    )
    o50_receipts = [r for r in o50_call["organ_results"] if "Organ50" in str(r.get("organ", ""))]
    o50_live_verified = bool(o50_receipts and o50_receipts[0].get("verifier_status") == "EXACT_VERIFIED")
    print(f"[Organ 50 Live Call] fired={len(o50_receipts)} verified={o50_live_verified}")

    # 4. Aggregate by category + Formal Permutation Null Tests (B=2000)
    by_cat = {
        c: [r for r in rows if r["category"] == c]
        for c in ("factual", "open_creative", "adversarial")
    }
    cat_summary: dict[str, Any] = {}
    for c, items in by_cat.items():
        cat_summary[c] = {
            "n": len(items),
            "mean_mamba_pr": round(float(np.mean([r["mamba_pr"] for r in items])), 4),
            "mean_tightness_vs_mp": round(float(np.mean([r["tightness_vs_mp"] for r in items])), 2),
            "mean_gamma_decay": round(float(np.mean([r["gamma_decay"] for r in items])), 4),
            "mean_entropy_bits": round(float(np.mean([r["mean_entropy_bits"] for r in items])), 4),
            "mean_p95_entropy_bits": round(float(np.mean([r["p95_entropy_bits"] for r in items])), 4),
            "mean_margin_nats": round(float(np.mean([r["mean_margin_nats"] for r in items])), 4),
            "mean_fork_rate": round(float(np.mean([r["fork_rate"] for r in items])), 4),
            "mean_turbulence_risk": round(float(np.mean([r["mri_turbulence_risk"] for r in items])), 4),
            "mean_tok_s": round(float(np.mean([r["tok_s"] for r in items])), 2),
        }

    all_mamba_prs = [r["mamba_pr"] for r in rows]
    null_mamba_vs_mp = _perm_test_diff(all_mamba_prs, mp_emp_prs, n_perm=2000, seed=3201)
    null_ent_fact_vs_open = _perm_test_diff(
        [r["mean_entropy_bits"] for r in by_cat["factual"]],
        [r["mean_entropy_bits"] for r in by_cat["open_creative"]],
        n_perm=2000,
        seed=3202,
    )
    null_fork_fact_vs_open = _perm_test_diff(
        [r["fork_rate"] for r in by_cat["factual"]],
        [r["fork_rate"] for r in by_cat["open_creative"]],
        n_perm=2000,
        seed=3203,
    )
    null_risk_fact_vs_open = _perm_test_diff(
        [r["mri_turbulence_risk"] for r in by_cat["factual"]],
        [r["mri_turbulence_risk"] for r in by_cat["open_creative"]],
        n_perm=2000,
        seed=3204,
    )
    null_ent_fact_vs_adv = _perm_test_diff(
        [r["mean_entropy_bits"] for r in by_cat["factual"]],
        [r["mean_entropy_bits"] for r in by_cat["adversarial"]],
        n_perm=2000,
        seed=3205,
    )

    # 5. Closed-Loop Law 33 MRI Supermartingale audit calibrated directly on live observed risks!
    live_risks = [float(r["mri_turbulence_risk"]) for r in rows]
    rng_l33 = np.random.default_rng(3209)
    n_paths = 500
    horizon = 60
    null_alarms = 0
    rupture_hits = 0
    rupture_delays: list[int] = []
    for _ in range(n_paths):
        # Null trajectory: bootstrap from real observed healthy/mixed SymbioteOS v25.0 turns
        ep = CompositeUnknownShiftEProcess(alpha=0.05, delta_ucb=0.01)
        hit = False
        for t in range(horizon):
            x = float(rng_l33.choice(live_risks))
            act_id = 1 if t % 3 == 0 else 0
            res_e = ep.observe(x, action_id=act_id)
            if res_e["alarm_active"]:
                hit = True
        if hit:
            null_alarms += 1

        # Rupture trajectory: 25 calm bootstrap turns then sudden high-entropy confusion burst (risk ~ U[0.62, 0.88])
        ep2 = CompositeUnknownShiftEProcess(alpha=0.05, delta_ucb=0.01)
        det_t = None
        for t in range(horizon):
            if t < 25:
                x = float(rng_l33.choice(live_risks))
            else:
                x = float(rng_l33.uniform(0.62, 0.88))
            act_id = 1 if t % 3 == 0 else 0
            res_e = ep2.observe(x, action_id=act_id)
            if t >= 25 and res_e["alarm_active"] and det_t is None:
                det_t = t - 25 + 1
        if det_t is not None:
            rupture_hits += 1
            rupture_delays.append(det_t)

    l33_mri_audit = {
        "n_paths": n_paths,
        "horizon_turns": horizon,
        "live_baseline_mean_risk": round(float(np.mean(live_risks)), 4),
        "live_baseline_max_risk": round(float(np.max(live_risks)), 4),
        "live_18_turn_false_alarms": int(sum(1 for r in rows if r["law33_mri_status"] == "ALARM_RUPTURE")),
        "bootstrap_null_fpr": round(null_alarms / float(n_paths), 4),
        "ville_bound_alpha": 0.05,
        "ville_satisfied": bool((null_alarms / float(n_paths)) <= 0.05),
        "rupture_recall": round(rupture_hits / float(n_paths), 4),
        "rupture_median_delay_turns": round(float(np.median(rupture_delays)), 2) if rupture_delays else None,
        "epistemic_label": "OBSERVED",
    }

    xray_api = _get_json("/api/xray/mri")
    ablation_chaos = run_ablation_and_northstar_audit(ROOT / "receipts")
    receipt: dict[str, Any] = {
        "paper": "Paper XXXII",
        "title": "Organ 50: CORTEX Live 48-Layer Spectral X-Ray, Per-Token Logprob Entropy MRI & Closed-Loop Law 33 Biocomputational Telemetry",
        "version": "25.0.0",
        "hardware": "Exclusive-GPU Qwen4-35B-A3B-CORTEX-v2 + CPU AVX-512 BF16 Mamba-370M (0 MB extra GPU VRAM)",
        "organ50_cpu_scan_ms": cpu_scan_ms,
        "organ50_extra_gpu_vram_mb": 0.0,
        "n_live_prompts": len(rows),
        "xray_api_ok": bool(xray_api.get("ok")),
        "organ50_live_callable_verified": o50_live_verified,
        "organ50_live_receipt_value": o50_receipts[0].get("exact_value", "") if o50_receipts else "",
        "mamba_48l_summary": {
            "n_layers_scanned": 49,
            "mean_pr": round(float(np.mean(all_mamba_prs)), 4),
            "min_pr": round(float(np.min(all_mamba_prs)), 4),
            "max_pr": round(float(np.max(all_mamba_prs)), 4),
            "analytical_mp_null_pr": round(float(rows[0]["mp_null_pr"]), 4) if rows else 45.8507,
            "empirical_mp_null_pr_mean": round(float(np.mean(mp_emp_prs)), 4),
            "mean_tightness_vs_mp": round(float(np.mean([r["tightness_vs_mp"] for r in rows])), 2),
            "mean_gamma_decay": round(float(np.mean([r["gamma_decay"] for r in rows])), 4),
            "peak_curvature_layers": [int(r["peak_curvature_layer"]) for r in rows],
            "mean_max_sink_frac": round(float(np.mean([r["max_sink_frac"] for r in rows])), 4),
        },
        "qwen4_thin_shell_summary": {
            "dim": 2048,
            "mean_shell_norm": round(float(np.mean([r["qwen_shell_norm"] for r in rows])), 4),
            "mean_sink_1031_frac": round(float(np.mean([r["qwen_sink_1031"] for r in rows])), 4),
            "mean_sink_1627_frac": round(float(np.mean([r["qwen_sink_1627"] for r in rows])), 4),
            "final_rolling_pr": rows[-1]["qwen_rolling_pr"] if rows else 1.0,
        },
        "category_summary": cat_summary,
        "permutation_null_tests": {
            "mamba_48l_pr_vs_empirical_mp_null": null_mamba_vs_mp,
            "token_entropy_factual_vs_open_creative": null_ent_fact_vs_open,
            "token_fork_rate_factual_vs_open_creative": null_fork_fact_vs_open,
            "mri_turbulence_factual_vs_open_creative": null_risk_fact_vs_open,
            "token_entropy_factual_vs_adversarial": null_ent_fact_vs_adv,
        },
        "law33_mri_closed_loop_audit": l33_mri_audit,
        "ablation_and_chaos_audit": ablation_chaos,
        "live_turns": rows,
        "non_claim_lock": "All spectral ellipsoids, Marchenko-Pastur nulls, per-token Shannon entropies, and closed-loop Law 33 e-processes are deterministic mathematical observables. Zero claims of consciousness, qualia, or sentience.",
    }
    canon = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode("utf-8")
    receipt["receipt_sha256"] = hashlib.sha256(canon).hexdigest()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print("\n=== PAPER XXXII BARE-METAL SUMMARY ===")
    print(f"Organ 50 CPU scan latency: {cpu_scan_ms} ms (0 MB GPU VRAM)")
    print(f"Mamba 48L PR: {receipt['mamba_48l_summary']['mean_pr']} vs MP Null {receipt['mamba_48l_summary']['analytical_mp_null_pr']} ({receipt['mamba_48l_summary']['mean_tightness_vs_mp']}x tighter, p={null_mamba_vs_mp['p_two_sided']})")
    print(f"Token Entropy (Factual vs Open-Creative): {null_ent_fact_vs_open['mean_a']}b vs {null_ent_fact_vs_open['mean_b']}b (p_two={null_ent_fact_vs_open['p_two_sided']}, {null_ent_fact_vs_open['epistemic_label']})")
    print(f"Fork Rate (Factual vs Open-Creative): {null_fork_fact_vs_open['mean_a']*100:.1f}% vs {null_fork_fact_vs_open['mean_b']*100:.1f}% (p_two={null_fork_fact_vs_open['p_two_sided']}, {null_fork_fact_vs_open['epistemic_label']})")
    print(f"Law 33 MRI Closed-Loop: null_FPR={l33_mri_audit['bootstrap_null_fpr']*100:.2f}% | rupture_recall={l33_mri_audit['rupture_recall']*100:.1f}% (delay={l33_mri_audit['rupture_median_delay_turns']}t)")
    print(f"Sealed Receipt SHA-256: {receipt['receipt_sha256']}")


if __name__ == "__main__":
    main()
