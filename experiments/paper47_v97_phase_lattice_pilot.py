"""
SymbioteOS v97.0 Paper XLVII Phase 0 Pure-CPU Pilot & Falsification Runner
==========================================================================
Evaluates `PhaseLatticeCodec` strictly on CPU (`0.0 MB` extra GPU VRAM) against:
  - Pilot 0A: Real live `Organ 65` 384-d BGE RAG vectors (carrier cone energy,
              raw vs carrier-removed `VQ4D-256` & `E8-256` Top-4 Recall@4,
              cosine MAE, compression ratio, and ADC query latency).
  - Pilot 0B: Pure-NumPy Gaussian Zador MSE gains (`VQ4D-256`, `VQ4D-64`,
              `D4-32`, `E8-256`), exact Full/Partial-RoPE U(1) Parseval norm
              conservation (`hd=128` & `Qwen4 hd=256, rotary_dim=64`), bit-exact
              `uint8` packing `{3,4,5,6,8}`, and `PLV1` `2048-d` / `64-d` cosine.

Seals `receipts/paper47_v97_phase_lattice_pilot_receipt.json` with SHA-256.
Strictly 0.0 MB GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import numpy as np

from symbioteos.core.phase_lattice_codec import (
    PhaseLatticeIndex,
    apply_block_rh,
    apply_block_rh_inv,
    benchmark_gaussian_lattice_mse,
    decode_vector_plv1,
    encode_vector_plv1,
    pack_indices,
    rope_inv_freq,
    rope_rewind,
    rope_unwind,
    unpack_indices,
)


def _load_real_organ65_vectors() -> tuple[np.ndarray, str]:
    from symbioteos.runtime_paths import MEMORY_DIR

    candidates = [
        MEMORY_DIR / "organ65_hybrid_rag_vecs.npz",
        Path(os.environ.get("LOCALAPPDATA", "")) / "SymbioteOS" / "organ65_hybrid_rag_vecs.npz",
    ]
    for p_npz in candidates:
        if p_npz.is_file():
            data = np.load(str(p_npz), allow_pickle=False)
            for key in ("vectors", "arr_0"):
                if key in data:
                    vecs = np.asarray(data[key], dtype=np.float32)
                    if vecs.ndim == 2 and vecs.shape[0] >= 50 and vecs.shape[1] == 384:
                        return vecs, f"live_local_organ65_npz ({p_npz.name}, n={vecs.shape[0]})"
    # Deterministic fallback if running in an unseeded CI container
    rng = np.random.Generator(np.random.PCG64(97001))
    cone = rng.standard_normal(384, dtype=np.float32)
    cone /= np.linalg.norm(cone)
    mat = 0.72 * cone[None, :] + 0.69 * rng.standard_normal((1200, 384), dtype=np.float32) / np.sqrt(384.0)
    mat /= np.maximum(np.linalg.norm(mat, axis=1, keepdims=True), 1e-8)
    return mat.astype(np.float32), "synthetic_cone_fallback_384d"


def run_pilot_0a() -> dict:
    vecs, src_desc = _load_real_organ65_vectors()
    n, d = int(vecs.shape[0]), int(vecs.shape[1])
    # Normalize rows just as Organ 65 BGE embeddings are stored
    norms = np.maximum(np.linalg.norm(vecs, axis=1, keepdims=True), 1e-8)
    vecs = (vecs / norms).astype(np.float32)

    # Hold out 80 queries as realistic semantic lookup probes (perturbed real embeddings + random real pairs)
    rng = np.random.Generator(np.random.PCG64(97002))
    q_idx = rng.choice(n, size=min(80, n), replace=False)
    queries = vecs[q_idx] + 0.18 * rng.standard_normal((len(q_idx), d), dtype=np.float32) / np.sqrt(d)
    queries /= np.maximum(np.linalg.norm(queries, axis=1, keepdims=True), 1e-8)

    # Exact FP32 baseline
    t0 = time.perf_counter()
    fp32_scores = [vecs @ q for q in queries]
    fp32_ms = ((time.perf_counter() - t0) * 1000.0) / len(queries)
    fp32_top4 = [set(np.argsort(-s)[:4].tolist()) for s in fp32_scores]
    fp32_top1 = [int(np.argmax(s)) for s in fp32_scores]

    configs = [
        ("raw_vq4d_256_no_carrier", "vq4d_256", False),
        ("carrier_rh_vq4d_256", "vq4d_256", True),
        ("carrier_rh_vq4d_64", "vq4d_64", True),
        ("carrier_rh_e8_256", "e8_256", True),
    ]
    results = {}
    for label, preset, rem_c in configs:
        idx = PhaseLatticeIndex(dim=d, preset=preset, remove_carrier=rem_c)
        st = idx.fit(vecs)
        t_q0 = time.perf_counter()
        adc_scores = [idx.score_adc(q) for q in queries]
        adc_ms = ((time.perf_counter() - t_q0) * 1000.0) / len(queries)
        rec4_list = []
        pool24_rec4_list = []
        top1_hits = 0
        mae_list = []
        for s_exact, s_adc, gt4, gt1 in zip(fp32_scores, adc_scores, fp32_top4, fp32_top1):
            order_adc = np.argsort(-s_adc)
            pred4 = set(order_adc[:4].tolist())
            pred24 = set(order_adc[:24].tolist())
            rec4_list.append(len(gt4 & pred4) / 4.0)
            pool24_rec4_list.append(len(gt4 & pred24) / 4.0)
            if int(order_adc[0]) == gt1:
                top1_hits += 1
            mae_list.append(float(np.mean(np.abs(s_exact - s_adc))))
        results[label] = {
            **st,
            "top4_recall_pct": round(100.0 * float(np.mean(rec4_list)), 2),
            "pool24_capture_of_top4_pct": round(100.0 * float(np.mean(pool24_rec4_list)), 2),
            "top1_match_pct": round(100.0 * top1_hits / len(queries), 2),
            "cosine_mae": round(float(np.mean(mae_list)), 5),
            "adc_query_ms": round(adc_ms, 4),
            "fp32_query_ms": round(fp32_ms, 4),
        }

    vq4d_res = results["carrier_rh_vq4d_256"]
    e8_res = results["carrier_rh_e8_256"]
    # Honest Recall-First Gate: active ADC search requires >= 95% Top-4 capture in Organ 65's candidate pool
    # AND cosine MAE <= 0.025 (and >= 95% Top-1 exact match)
    vq4d_pass = bool(
        vq4d_res["pool24_capture_of_top4_pct"] >= 95.0
        and vq4d_res["top1_match_pct"] >= 95.0
        and vq4d_res["cosine_mae"] <= 0.025
    )
    e8_active_pass = bool(
        e8_res["top4_recall_pct"] >= 95.0
        and e8_res["cosine_mae"] <= 0.025
    )
    selected_active_default = "e8_256" if e8_active_pass else ("vq4d_256" if vq4d_pass else "fp32_fallback")
    return {
        "source": src_desc,
        "n_vectors": n,
        "dim": d,
        "n_queries": len(queries),
        "carrier_energy_pct": vq4d_res["carrier_energy_pct"],
        "configs": results,
        "prereg_vq4d_gate_passed": vq4d_pass,
        "prereg_e8_active_gate_passed": e8_active_pass,
        "honest_selected_active_default": selected_active_default,
        "honest_archive_qr_preset": "e8_256",
    }


def run_pilot_0b() -> dict:
    # 1. Gaussian Zador MSE gains across all 4 lattice specs
    lattice_bench = {
        name: benchmark_gaussian_lattice_mse(name)
        for name in ("vq4d_256", "vq4d_64", "d4_32", "e8_256")
    }

    # 2. Exact U(1) Pre-RoPE Parseval conservation & round-trip (Full hd=128 + Qwen4 Partial hd=256, rotary=64)
    rng = np.random.Generator(np.random.PCG64(97003))
    rope_checks = {}
    for label, hd, rdim, style in (
        ("full_rope_hd128_split", 128, 128, "split_half"),
        ("qwen4_partial_rope_hd256_r64_split", 256, 64, "split_half"),
        ("partial_rope_hd256_r64_interleaved", 256, 64, "interleaved"),
    ):
        invf = rope_inv_freq(rdim, theta_base=1_000_000.0)
        pos = np.arange(0, 512, dtype=np.float64)
        # Synthesize stationary carrier (70% energy) + zero-mean modulation in Pre-RoPE frame
        mu = rng.standard_normal(hd) * 1.15
        mod = rng.standard_normal((512, hd)) * 0.65
        k_pre_true = mu[None, :] + mod
        k_post = rope_rewind(k_pre_true, invf, pos, style=style)
        k_pre_rec = rope_unwind(k_post, invf, pos, style=style)
        k_post_rt = rope_rewind(k_pre_rec, invf, pos, style=style)

        parseval_err = float(np.max(np.abs(np.linalg.norm(k_pre_rec, axis=-1) - np.linalg.norm(k_post, axis=-1))))
        rt_err = float(np.max(np.abs(k_post_rt - k_post)))
        # Measure variance cut in high-freq rotary band [0..min(16, rdim/4)]
        hf = max(4, min(16, rdim // 4))
        var_post = float(np.var(k_post[:, :hf]))
        var_pre = float(np.var(k_pre_rec[:, :hf] - np.mean(k_pre_rec[:, :hf], axis=0, keepdims=True)))
        rope_checks[label] = {
            "head_dim": hd,
            "rotary_dim": rdim,
            "parseval_max_err": parseval_err,
            "roundtrip_max_err": rt_err,
            "hf_variance_cut_x": round(var_post / max(1e-12, var_pre), 3),
            "pass": bool(parseval_err < 1e-6 and rt_err < 1e-6),
        }

    # 3. Block-RH orthogonality across all native SymbioteOS dims
    rh_err = {}
    for d in (64, 128, 256, 384, 1024, 2048):
        v = rng.standard_normal((16, d)).astype(np.float32)
        v_rt = apply_block_rh_inv(apply_block_rh(v))
        rh_err[str(d)] = float(np.max(np.abs(v - v_rt)))

    # 4. Bit-exact uint8 pack/unpack across {3, 4, 5, 6, 8} bits
    bit_exact = {}
    for bits in (3, 4, 5, 6, 8):
        cnt = 32
        arr = rng.integers(0, 1 << bits, size=(16, cnt), dtype=np.int32)
        rt = unpack_indices(pack_indices(arr, bits), cnt, bits)
        bit_exact[f"{bits}bit"] = bool(np.array_equal(arr, rt))

    # 5. PLV1 single-vector transport fidelity (2048-d Slot-1 & 64-d Immune)
    plv1_checks = {}
    for d_name, d_val in (("slot1_2048d", 2048), ("immune_64d", 64)):
        v = rng.standard_normal(d_val).astype(np.float32)
        v /= np.linalg.norm(v)
        for preset in ("vq4d_256", "e8_256"):
            blob = encode_vector_plv1(v, preset=preset)
            v_hat = decode_vector_plv1(blob)
            cos = float(np.dot(v, v_hat) / (np.linalg.norm(v) * np.linalg.norm(v_hat) + 1e-12))
            plv1_checks[f"{d_name}_{preset}"] = {
                "fp32_bytes": d_val * 4,
                "plv1_bytes": len(blob),
                "compression_x": round((d_val * 4) / len(blob), 2),
                "cosine_sim": round(cos, 5),
            }

    # Theoretical isotropic Gaussian ceilings: sqrt(1 - 0.099) ~= 0.9492 (VQ4D-256) and sqrt(1 - 0.315) ~= 0.8276 (E8-256)
    all_pass = bool(
        lattice_bench["vq4d_256"]["mse"] <= 0.105
        and lattice_bench["vq4d_256"]["zador_gain_db"] >= 0.50
        and lattice_bench["e8_256"]["mse"] <= 0.325
        and lattice_bench["e8_256"]["zador_gain_db"] >= 0.45
        and all(v["pass"] for v in rope_checks.values())
        and all(err < 1e-5 for err in rh_err.values())
        and all(bit_exact.values())
        and plv1_checks["slot1_2048d_vq4d_256"]["cosine_sim"] >= 0.94
        and plv1_checks["slot1_2048d_e8_256"]["cosine_sim"] >= 0.81
    )
    return {
        "lattice_gaussian_bench": lattice_bench,
        "rope_parseval_checks": rope_checks,
        "block_rh_max_err": rh_err,
        "bit_exact_packing": bit_exact,
        "plv1_transport_checks": plv1_checks,
        "all_pilot_0b_gates_passed": all_pass,
    }


def main() -> None:
    t0 = time.perf_counter()
    p0a = run_pilot_0a()
    p0b = run_pilot_0b()
    body = {
        "schema": "symbioteos.paper47.phase_lattice_pilot.v1",
        "version": "97.0.0",
        "gpu_vram_mb": 0.0,
        "elapsed_sec": round(time.perf_counter() - t0, 3),
        "pilot_0a_live_organ65_rag": p0a,
        "pilot_0b_codec_and_rope_physics": p0b,
        "overall_pass": bool(p0a["prereg_vq4d_gate_passed"] and p0b["all_pilot_0b_gates_passed"]),
    }
    sha = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    ).hexdigest()
    body["receipt_sha256"] = sha
    body["receipt_sha16"] = sha[:16]

    out_path = REPO_ROOT / "receipts" / "paper47_v97_phase_lattice_pilot_receipt.json"
    out_path.write_text(json.dumps(body, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(body, indent=2))
    if not body["overall_pass"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
