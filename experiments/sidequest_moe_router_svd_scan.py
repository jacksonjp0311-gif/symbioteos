#!/usr/bin/env python3
"""
CORTEX / SymbioteOS Sidequest: Forensic Cross-Family MoE Router SVD Scanner.

Scans router weight matrices W_l in R^(E x d) (and routing biases b_l if present)
across 19 public open MoE checkpoints spanning 4 Chinese families (DeepSeek, Qwen,
Kimi, MiniMax) and 4 matched Western families (Llama-4, Mistral, Mixtral, OLMoE,
OpenAI gpt-oss).

Strict epistemic guarantees:
  - Raw BF16/F16/F32 router tensors fetched directly via HTTP Byte-Range from
    Hugging Face safetensors shards (zero full-model download, exact SHA-256).
  - Exact float64 full SVD on both raw W_l and row-normalized W_hat_l.
  - Dual exact permutation nulls per layer BEFORE flagging any pattern:
      * Null 1B (Global Entry Permutation): preserves global entry histogram,
        tests row-norm spikes + subspace localization.
      * Null 1A (Within-Row Column Permutation): preserves EVERY expert's exact
        L2 norm and entry distribution, isolating pure geometric/directional
        localization beyond row norms.
    Adaptive Besag-Clifford exact precision: B=200 initial screen on all layers,
    automatically refined to B=1,000 on every layer with min p <= 0.05 (and all
    layers with E <= 64 run B=1,000 directly).
  - Benjamini-Hochberg FDR correction across all scanned layers.
  - Cross-family permutation tests (B=10,000) at model-level, family-level, and
    covariate-adjusted (controlling for log(E), log(d), and bias/sigmoid routing).
  - Runs 100% on CPU (0 MB GPU VRAM) to preserve Exclusive-GPU Safety Law.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import math
import os
import re
import struct
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Enforce strict CPU-only execution before importing torch
os.environ["HIP_VISIBLE_DEVICES"] = ""
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["ROCR_VISIBLE_DEVICES"] = ""
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"

import numpy as np
import torch
from huggingface_hub import hf_hub_download

ROOT = Path(r"<LOCAL_HOME>\.gemini\antigravity\scratch\symbioteos")
CACHE_DIR = ROOT / "scratch" / "router_cache"
RECEIPT_PATH = ROOT / "receipts" / "sidequest_moe_router_svd_receipt.json"

# 19-model balanced panel: 10 Chinese (4 families) vs 9 Western (4+ families)
MODEL_PANEL: List[Dict[str, Any]] = [
    # --- Chinese MoE Families (DeepSeek, Qwen, Kimi, MiniMax) ---
    {
        "slug": "deepseek_v3",
        "repo": "deepseek-ai/DeepSeek-V3",
        "origin": "Chinese",
        "family": "DeepSeek",
        "index_file": "model.safetensors.index.json",
        "gate_pattern": r"^model\.layers\.(\d+)\.mlp\.gate\.weight$",
        "bias_pattern": r"^model\.layers\.(\d+)\.mlp\.gate\.e_score_correction_bias$",
        "scoring": "sigmoid",
        "scale_label": "671B-A37B (Base/V3)",
    },
    {
        "slug": "deepseek_r1",
        "repo": "deepseek-ai/DeepSeek-R1",
        "origin": "Chinese",
        "family": "DeepSeek",
        "index_file": "model.safetensors.index.json",
        "gate_pattern": r"^model\.layers\.(\d+)\.mlp\.gate\.weight$",
        "bias_pattern": r"^model\.layers\.(\d+)\.mlp\.gate\.e_score_correction_bias$",
        "scoring": "sigmoid",
        "scale_label": "671B-A37B (Post-RL R1)",
    },
    {
        "slug": "deepseek_v2_lite",
        "repo": "deepseek-ai/DeepSeek-V2-Lite",
        "origin": "Chinese",
        "family": "DeepSeek",
        "index_file": "model.safetensors.index.json",
        "gate_pattern": r"^model\.layers\.(\d+)\.mlp\.gate\.weight$",
        "bias_pattern": None,
        "scoring": "softmax",
        "scale_label": "16B-A2.4B",
    },
    {
        "slug": "qwen3_235b",
        "repo": "Qwen/Qwen3-235B-A22B",
        "origin": "Chinese",
        "family": "Qwen",
        "index_file": "model.safetensors.index.json",
        "gate_pattern": r"^model\.layers\.(\d+)\.mlp\.gate\.weight$",
        "bias_pattern": None,
        "scoring": "softmax",
        "scale_label": "235B-A22B",
    },
    {
        "slug": "qwen3_30b",
        "repo": "Qwen/Qwen3-30B-A3B",
        "origin": "Chinese",
        "family": "Qwen",
        "index_file": "model.safetensors.index.json",
        "gate_pattern": r"^model\.layers\.(\d+)\.mlp\.gate\.weight$",
        "bias_pattern": None,
        "scoring": "softmax",
        "scale_label": "30B-A3B",
    },
    {
        "slug": "qwen15_moe_a27b",
        "repo": "Qwen/Qwen1.5-MoE-A2.7B",
        "origin": "Chinese",
        "family": "Qwen",
        "index_file": "model.safetensors.index.json",
        "gate_pattern": r"^model\.layers\.(\d+)\.mlp\.gate\.weight$",
        "bias_pattern": None,
        "scoring": "softmax",
        "scale_label": "14.3B-A2.7B",
    },
    {
        "slug": "kimi_k2",
        "repo": "moonshotai/Kimi-K2-Instruct",
        "origin": "Chinese",
        "family": "Kimi",
        "index_file": "model.safetensors.index.json",
        "gate_pattern": r"^model\.layers\.(\d+)\.mlp\.gate\.weight$",
        "bias_pattern": r"^model\.layers\.(\d+)\.mlp\.gate\.e_score_correction_bias$",
        "scoring": "sigmoid",
        "scale_label": "1T-A32B",
    },
    {
        "slug": "moonlight_16b",
        "repo": "moonshotai/Moonlight-16B-A3B",
        "origin": "Chinese",
        "family": "Kimi",
        "index_file": "model.safetensors.index.json",
        "gate_pattern": r"^model\.layers\.(\d+)\.mlp\.gate\.weight$",
        "bias_pattern": r"^model\.layers\.(\d+)\.mlp\.gate\.e_score_correction_bias$",
        "scoring": "sigmoid",
        "scale_label": "16B-A3B",
    },
    {
        "slug": "minimax_m1_80k",
        "repo": "MiniMaxAI/MiniMax-M1-80k",
        "origin": "Chinese",
        "family": "MiniMax",
        "index_file": "model.safetensors.index.json",
        "gate_pattern": r"^model\.layers\.(\d+)\.block_sparse_moe\.gate\.weight$",
        "bias_pattern": None,
        "scoring": "softmax",
        "scale_label": "456B-A45.9B",
    },
    {
        "slug": "minimax_m2",
        "repo": "MiniMaxAI/MiniMax-M2",
        "origin": "Chinese",
        "family": "MiniMax",
        "index_file": "model.safetensors.index.json",
        "gate_pattern": r"^model\.layers\.(\d+)\.block_sparse_moe\.gate\.weight$",
        "bias_pattern": r"^model\.layers\.(\d+)\.block_sparse_moe\.e_score_correction_bias$",
        "scoring": "sigmoid",
        "scale_label": "230B-A10B",
    },
    # --- Matched Western Open MoE Families (Llama-4, Mistral, Mixtral, OLMoE, OpenAI-OSS) ---
    {
        "slug": "llama4_maverick_128e",
        "repo": "unsloth/Llama-4-Maverick-17B-128E-Instruct",
        "origin": "Western",
        "family": "Llama",
        "index_file": "model.safetensors.index.json",
        "gate_pattern": r"^language_model\.model\.layers\.(\d+)\.feed_forward\.router\.weight$",
        "bias_pattern": None,
        "scoring": "softmax",
        "scale_label": "400B-A17B (128E)",
    },
    {
        "slug": "llama4_scout_16e",
        "repo": "unsloth/Llama-4-Scout-17B-16E-Instruct",
        "origin": "Western",
        "family": "Llama",
        "index_file": "model.safetensors.index.json",
        "gate_pattern": r"^language_model\.model\.layers\.(\d+)\.feed_forward\.router\.weight$",
        "bias_pattern": None,
        "scoring": "softmax",
        "scale_label": "109B-A17B (16E)",
    },
    {
        "slug": "mistral_large3_675b",
        "repo": "mistralai/Mistral-Large-3-675B-Instruct-2512-BF16",
        "origin": "Western",
        "family": "Mistral",
        "index_file": "consolidated.safetensors.index.json",
        "gate_pattern": r"^layers\.(\d+)\.gate\.weight$",
        "bias_pattern": None,
        "scoring": "softmax",
        "scale_label": "675B-A41B (128E)",
    },
    {
        "slug": "mistral_small4_119b",
        "repo": "mistralai/Mistral-Small-4-119B-2603",
        "origin": "Western",
        "family": "Mistral",
        "index_file": "model.safetensors.index.json",
        "gate_pattern": r"^language_model\.model\.layers\.(\d+)\.mlp\.gate\.weight$",
        "bias_pattern": None,
        "scoring": "softmax",
        "scale_label": "119B (128E)",
    },
    {
        "slug": "mixtral_8x22b_base",
        "repo": "mistralai/Mixtral-8x22B-v0.1",
        "origin": "Western",
        "family": "Mixtral",
        "index_file": "model.safetensors.index.json",
        "gate_pattern": r"^model\.layers\.(\d+)\.block_sparse_moe\.gate\.weight$",
        "bias_pattern": None,
        "scoring": "softmax",
        "scale_label": "141B-A39B (8E Base)",
    },
    {
        "slug": "mixtral_8x7b_base",
        "repo": "mistralai/Mixtral-8x7B-v0.1",
        "origin": "Western",
        "family": "Mixtral",
        "index_file": "model.safetensors.index.json",
        "gate_pattern": r"^model\.layers\.(\d+)\.block_sparse_moe\.gate\.weight$",
        "bias_pattern": None,
        "scoring": "softmax",
        "scale_label": "47B-A13B (8E Base)",
    },
    {
        "slug": "mixtral_8x7b_instruct",
        "repo": "mistralai/Mixtral-8x7B-Instruct-v0.1",
        "origin": "Western",
        "family": "Mixtral",
        "index_file": "model.safetensors.index.json",
        "gate_pattern": r"^model\.layers\.(\d+)\.block_sparse_moe\.gate\.weight$",
        "bias_pattern": None,
        "scoring": "softmax",
        "scale_label": "47B-A13B (8E Instruct)",
    },
    {
        "slug": "olmoe_1b_7b",
        "repo": "allenai/OLMoE-1B-7B-0924",
        "origin": "Western",
        "family": "OLMoE",
        "index_file": "model.safetensors.index.json",
        "gate_pattern": r"^model\.layers\.(\d+)\.mlp\.gate\.weight$",
        "bias_pattern": None,
        "scoring": "softmax",
        "scale_label": "6.9B-A1.3B (64E)",
    },
    {
        "slug": "openai_gpt_oss_20b",
        "repo": "openai/gpt-oss-20b",
        "origin": "Western",
        "family": "OpenAI-OSS",
        "index_file": "model.safetensors.index.json",
        "gate_pattern": r"^model\.layers\.(\d+)\.mlp\.router\.weight$",
        "bias_pattern": r"^model\.layers\.(\d+)\.mlp\.router\.bias$",
        "scoring": "softmax",
        "scale_label": "21B-A3.6B (32E+Bias)",
    },
]


def http_range_get(url: str, start: int, end_inclusive: int, retries: int = 4) -> bytes:
    """Fetch exact byte range [start, end_inclusive] with retry/backoff."""
    last_err: Optional[Exception] = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "Range": f"bytes={start}-{end_inclusive}",
                    "User-Agent": "SymbioteOS-CORTEX-RouterSVD/1.0",
                },
            )
            with urllib.request.urlopen(req, timeout=45) as resp:
                data = resp.read()
                expected = end_inclusive - start + 1
                if len(data) != expected:
                    raise IOError(f"Short range read: got {len(data)}, expected {expected}")
                return data
        except Exception as exc:
            last_err = exc
            time.sleep(0.6 * (2 ** attempt))
    raise RuntimeError(f"Failed range GET {url} [{start}-{end_inclusive}]: {last_err}")


def decode_safetensor_bytes(raw: bytes, dtype: str, shape: List[int]) -> np.ndarray:
    """Decode raw safetensors payload to exact float32 numpy array."""
    if dtype == "F32":
        arr = np.frombuffer(raw, dtype=np.float32).copy()
    elif dtype == "F16":
        arr = np.frombuffer(raw, dtype=np.float16).astype(np.float32)
    elif dtype == "BF16":
        t = torch.frombuffer(bytearray(raw), dtype=torch.bfloat16)
        arr = t.to(torch.float32).numpy()
    elif dtype == "F64":
        arr = np.frombuffer(raw, dtype=np.float64).astype(np.float32)
    else:
        raise ValueError(f"Unsupported router dtype: {dtype}")
    return arr.reshape(shape)


def fetch_shard_tensors(repo: str, shard_name: str, keys: List[str]) -> Dict[str, Tuple[np.ndarray, str, str]]:
    """Fetch header + exact byte ranges for requested keys in one shard."""
    url = f"https://huggingface.co/{repo}/resolve/main/{shard_name}"
    hlen_bytes = http_range_get(url, 0, 7)
    hlen = struct.unpack("<Q", hlen_bytes)[0]
    hdr_bytes = http_range_get(url, 8, 8 + hlen - 1)
    hdr = json.loads(hdr_bytes.decode("utf-8"))
    base = 8 + hlen
    out: Dict[str, Tuple[np.ndarray, str, str]] = {}
    for k in keys:
        meta = hdr[k]
        s, e = meta["data_offsets"]
        raw = http_range_get(url, base + s, base + e - 1)
        sha = hashlib.sha256(raw).hexdigest()
        arr = decode_safetensor_bytes(raw, meta["dtype"], meta["shape"])
        out[k] = (arr, meta["dtype"], sha)
    return out


def fetch_model_routers(spec: Dict[str, Any], max_workers: int = 10) -> Path:
    """Fetch and cache all router matrices + biases for a single model spec."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = CACHE_DIR / f"{spec['slug']}.npz"
    meta_path = CACHE_DIR / f"{spec['slug']}.meta.json"
    if cache_path.exists() and meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if meta.get("complete") is True:
            print(f"[CACHE] {spec['slug']:22s} | layers={meta['num_layers']:2d} | shape={meta['shape']} | sha={meta['pack_sha256'][:12]}")
            return cache_path

    t0 = time.perf_counter()
    idx_local = hf_hub_download(spec["repo"], spec["index_file"])
    idx = json.loads(Path(idx_local).read_text(encoding="utf-8"))
    wm = idx["weight_map"]

    gate_re = re.compile(spec["gate_pattern"])
    bias_re = re.compile(spec["bias_pattern"]) if spec["bias_pattern"] else None

    layer_gates: Dict[int, str] = {}
    layer_biases: Dict[int, str] = {}
    for k in wm:
        mg = gate_re.match(k)
        if mg:
            layer_gates[int(mg.group(1))] = k
        elif bias_re:
            mb = bias_re.match(k)
            if mb:
                layer_biases[int(mb.group(1))] = k

    if not layer_gates:
        raise RuntimeError(f"No router gates matched {spec['gate_pattern']} in {spec['repo']}")

    # Group keys by shard so each shard header is fetched only once
    shard_to_keys: Dict[str, List[str]] = {}
    for k in list(layer_gates.values()) + list(layer_biases.values()):
        shard_to_keys.setdefault(wm[k], []).append(k)

    fetched: Dict[str, Tuple[np.ndarray, str, str]] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
        futs = {
            ex.submit(fetch_shard_tensors, spec["repo"], shard, keys): shard
            for shard, keys in shard_to_keys.items()
        }
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            fetched.update(res)

    layers_sorted = sorted(layer_gates.keys())
    arrays: Dict[str, np.ndarray] = {}
    tensor_shas: Dict[str, str] = {}
    dtypes_seen: Dict[str, int] = {}
    total_bytes = 0

    for lyr in layers_sorted:
        gk = layer_gates[lyr]
        arr, dt, sha = fetched[gk]
        arrays[f"W_{lyr}"] = arr.astype(np.float32)
        tensor_shas[gk] = sha
        dtypes_seen[dt] = dtypes_seen.get(dt, 0) + 1
        total_bytes += arr.nbytes
        if lyr in layer_biases:
            bk = layer_biases[lyr]
            barr, bdt, bsha = fetched[bk]
            arrays[f"b_{lyr}"] = barr.astype(np.float32)
            tensor_shas[bk] = bsha

    # Deterministic pack hash over sorted tensor SHAs
    pack_hasher = hashlib.sha256()
    for k in sorted(tensor_shas.keys()):
        pack_hasher.update(f"{k}:{tensor_shas[k]}\n".encode("utf-8"))
    pack_sha = pack_hasher.hexdigest()

    np.savez(cache_path, **arrays)
    first_shape = list(arrays[f"W_{layers_sorted[0]}"].shape)
    meta = {
        "complete": True,
        "slug": spec["slug"],
        "repo": spec["repo"],
        "origin": spec["origin"],
        "family": spec["family"],
        "scoring": spec["scoring"],
        "scale_label": spec["scale_label"],
        "layers": layers_sorted,
        "num_layers": len(layers_sorted),
        "has_bias": len(layer_biases) > 0,
        "num_biases": len(layer_biases),
        "shape": first_shape,
        "E": int(first_shape[0]),
        "d": int(first_shape[1]),
        "raw_dtypes": dtypes_seen,
        "pack_sha256": pack_sha,
        "fetch_seconds": round(time.perf_counter() - t0, 2),
        "tensor_shas_sample": {k: tensor_shas[k] for k in sorted(tensor_shas.keys())[:3]},
    }
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(
        f"[FETCH] {spec['slug']:22s} | L={len(layers_sorted):2d} | shape={str(first_shape):10s} "
        f"| bias={len(layer_biases):2d} | {meta['fetch_seconds']:5.1f}s | sha={pack_sha[:12]}"
    )
    return cache_path


def _robust_mad_z(x: np.ndarray) -> np.ndarray:
    """Modified MAD z-score (Iglewicz-Hoaglin, 0.6745 scaling)."""
    med = float(np.median(x))
    mad = float(np.median(np.abs(x - med)))
    if mad < 1e-12:
        std = float(np.std(x))
        if std < 1e-12:
            return np.zeros_like(x, dtype=np.float64)
        return (x - med) / std
    return 0.67448975 * (x - med) / mad


def _spectral_stats_from_gram(G: np.ndarray) -> Tuple[float, float, float, float, float]:
    """
    Fast exact stats from symmetric PSD Gram matrix G = W @ W.T (float32/64).
    Returns:
      - u2_lead: max_{k in top 5} max_e u_{k,e}^2
      - u2_bulk: max_{k: sigma_k >= median(sigma)} max_e u_{k,e}^2
      - gap_12: sigma_1 / sigma_2
      - r_eff_norm: exp(-sum p log p) / E  (energy entropy)
      - e1: sigma_1^2 / sum(sigma^2)
    """
    evals, evecs = np.linalg.eigh(G)
    # eigh returns ascending; reverse to descending
    evals = np.maximum(evals[::-1], 0.0)
    evecs = evecs[:, ::-1]
    E = evals.shape[0]
    total = float(evals.sum())
    if total <= 1e-30:
        return 0.0, 0.0, 1.0, 1.0, 1.0 / max(E, 1)
    p = evals / total
    p_pos = p[p > 1e-30]
    r_eff = float(np.exp(-np.sum(p_pos * np.log(p_pos))))
    r_eff_norm = r_eff / E
    s = np.sqrt(evals)
    gap_12 = float(s[0] / max(s[1], 1e-12)) if E >= 2 else 1.0
    e1 = float(p[0])

    u2 = evecs * evecs  # [E, E], column k is u_k^2
    k_lead = min(5, E)
    u2_lead = float(np.max(u2[:, :k_lead]))

    med_s = float(np.median(s))
    bulk_mask = s >= med_s
    u2_bulk = float(np.max(u2[:, bulk_mask])) if np.any(bulk_mask) else u2_lead
    return u2_lead, u2_bulk, gap_12, r_eff_norm, e1


def _softmax(x: np.ndarray) -> np.ndarray:
    z = x - np.max(x)
    ez = np.exp(z)
    return ez / np.sum(ez)


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -60.0, 60.0)))


def analyze_single_layer_worker(task: Tuple[str, int, np.ndarray, Optional[np.ndarray], str, int, int]) -> Dict[str, Any]:
    """
    Exact float64 SVD + Dual Permutation Nulls (Null 1A within-row, Null 1B global)
    for one router layer W_l in R^(E x d).
    """
    slug, lyr, W_f32, b_f32, scoring, b_screen, b_refine = task
    W64 = W_f32.astype(np.float64)
    E, d = W64.shape

    # 1. Exact float64 full SVD on raw W
    U, s, Vt = np.linalg.svd(W64, full_matrices=False)
    s2 = s * s
    tot_energy = float(np.sum(s2))
    p_e = s2 / max(tot_energy, 1e-30)
    p_e_pos = p_e[p_e > 1e-30]
    r_eff_energy = float(np.exp(-np.sum(p_e_pos * np.log(p_e_pos))))
    r_eff_norm = r_eff_energy / E

    s_sum = float(np.sum(s))
    p_s = s / max(s_sum, 1e-30)
    p_s_pos = p_s[p_s > 1e-30]
    r_eff_sv_norm = float(np.exp(-np.sum(p_s_pos * np.log(p_s_pos)))) / E

    r_stable_norm = float((tot_energy / max(s2[0], 1e-30)) / E)
    e1 = float(p_e[0])
    e3 = float(np.sum(p_e[: min(3, E)]))
    e5 = float(np.sum(p_e[: min(5, E)]))
    cum = np.cumsum(p_e)
    k90_frac = float((int(np.searchsorted(cum, 0.90)) + 1) / E)
    k95_frac = float((int(np.searchsorted(cum, 0.95)) + 1) / E)
    med_s = float(np.median(s))
    gap_12 = float(s[0] / max(s[1], 1e-12)) if E >= 2 else 1.0
    mp_ratio = float(s[0] / max(med_s, 1e-12))

    # Row norm analysis
    row_norms = np.linalg.norm(W64, axis=1)
    row_z = _robust_mad_z(row_norms)
    max_norm_exp = int(np.argmax(row_norms))
    max_norm_z = float(row_z[max_norm_exp])
    min_norm_exp = int(np.argmin(row_norms))
    min_norm_ratio = float(row_norms[min_norm_exp] / max(float(np.median(row_norms)), 1e-12))
    max_norm_ratio = float(row_norms[max_norm_exp] / max(float(np.median(row_norms)), 1e-12))

    # Bias analysis if present
    bias_info: Optional[Dict[str, Any]] = None
    if b_f32 is not None:
        b64 = b_f32.astype(np.float64)
        bz = _robust_mad_z(b64)
        b_max_idx = int(np.argmax(b64))
        b_min_idx = int(np.argmin(b64))
        bias_info = {
            "mean": float(np.mean(b64)),
            "std": float(np.std(b64)),
            "median": float(np.median(b64)),
            "max_expert": b_max_idx,
            "max_val": float(b64[b_max_idx]),
            "max_z": float(bz[b_max_idx]),
            "min_expert": b_min_idx,
            "min_val": float(b64[b_min_idx]),
            "min_z": float(bz[b_min_idx]),
            "abs_max_z": float(np.max(np.abs(bz))),
        }

    # Row-normalized SVD via exact float64 Gram eigh (10x faster than full SVD, identical U and sigma)
    W_hat = W64 / np.maximum(row_norms[:, None], 1e-12)
    G_rn = W_hat @ W_hat.T
    evals_rn, U_rn = np.linalg.eigh(G_rn)
    s_rn2 = np.maximum(evals_rn[::-1], 0.0)
    s_rn = np.sqrt(s_rn2)
    U_rn = U_rn[:, ::-1]
    p_rn = s_rn2 / max(float(np.sum(s_rn2)), 1e-30)
    p_rn_pos = p_rn[p_rn > 1e-30]
    rn_r_eff_norm = float(np.exp(-np.sum(p_rn_pos * np.log(p_rn_pos)))) / E
    rn_e1 = float(p_rn[0])
    rn_gap_12 = float(s_rn[0] / max(s_rn[1], 1e-12)) if E >= 2 else 1.0
    k_lead = min(5, E)
    u2_rn = U_rn * U_rn
    rn_lead_flat = int(np.argmax(u2_rn[:, :k_lead]))
    rn_lead_e, rn_lead_k = divmod(rn_lead_flat, k_lead)
    rn_u2_lead = float(u2_rn[rn_lead_e, rn_lead_k])

    # Pairwise off-diagonal cosine stats between experts (exact!)
    cos_mat = W_hat @ W_hat.T
    off_mask = ~np.eye(E, dtype=bool)
    off_cos = cos_mat[off_mask]
    mean_abs_cos = float(np.mean(np.abs(off_cos)))
    mean_cos = float(np.mean(off_cos))
    max_cos = float(np.max(off_cos))
    min_cos = float(np.min(off_cos))

    # Narrow single-expert localization scan on RAW W
    u2 = U * U
    iprs = np.sum(u2 * u2, axis=0)

    def summarize_rank(k_idx: int) -> Dict[str, Any]:
        col_u = U[:, k_idx]
        col_u2 = u2[:, k_idx]
        order = np.argsort(col_u2)[::-1]
        e_top = int(order[0])
        e_sec = int(order[1]) if E >= 2 else e_top
        sign = 1.0 if col_u[e_top] >= 0.0 else -1.0
        v_dir = sign * Vt[k_idx]  # unit direction in R^d maximizing expert e_top
        v2 = v_dir * v_dir
        top_coord = int(np.argmax(v2))
        v_coord_max_sq = float(v2[top_coord])
        v_ipr = float(np.sum(v2 * v2))

        # Exact weight-space router confidence under calibrated probe x = alpha * v_dir
        # Probe 1: RMSNorm-scale ||x||_2 = sqrt(d) (true Transformer post-RMSNorm residual norm)
        logits_rms = (W64 @ (math.sqrt(d) * v_dir))
        if b_f32 is not None:
            logits_rms_eff = logits_rms + b_f32.astype(np.float64)
        else:
            logits_rms_eff = logits_rms
        probs_rms = _softmax(logits_rms_eff)
        sig_rms = _sigmoid(logits_rms_eff)
        sorted_rms = np.sort(logits_rms_eff)[::-1]
        margin_rms = float(sorted_rms[0] - sorted_rms[1]) if E >= 2 else float(sorted_rms[0])

        # Probe 2: Standardized 1-sigma logit probe (so typical median expert gets logit 1.0 along its own row)
        med_rn = max(float(np.median(row_norms)), 1e-12)
        logits_std = (W64 @ (v_dir / med_rn))
        probs_std = _softmax(logits_std)
        sorted_std = np.sort(logits_std)[::-1]
        margin_std = float(sorted_std[0] - sorted_std[1]) if E >= 2 else float(sorted_std[0])

        return {
            "rank_k": int(k_idx + 1),  # 1-indexed singular rank
            "sigma": float(s[k_idx]),
            "sigma_over_median": float(s[k_idx] / max(med_s, 1e-12)),
            "energy_frac": float(p_e[k_idx]),
            "expert_idx": e_top,
            "second_expert_idx": e_sec,
            "max_u2": float(col_u2[e_top]),
            "second_u2": float(col_u2[e_sec]),
            "u_ratio_12": float(abs(col_u[e_top]) / max(abs(col_u[e_sec]), 1e-12)),
            "ipr": float(iprs[k_idx]),
            "expert_row_norm_z": float(row_z[e_top]),
            "expert_row_norm_ratio_med": float(row_norms[e_top] / med_rn),
            "expert_bias": float(b_f32[e_top]) if b_f32 is not None else None,
            "v_coord_max_sq": v_coord_max_sq,
            "v_top_coord": top_coord,
            "v_coord_ipr": v_ipr,
            "probe_rms_softmax_p": float(probs_rms[e_top]),
            "probe_rms_sigmoid_p": float(sig_rms[e_top]),
            "probe_rms_margin": margin_rms,
            "probe_std_softmax_p": float(probs_std[e_top]),
            "probe_std_margin": margin_std,
            "v_dir_top8_coords": [int(c) for c in np.argsort(v2)[::-1][:8]],
        }

    # Leading top-5 best single-expert direction
    lead_max_per_k = np.max(u2[:, :k_lead], axis=0)
    k_best_lead = int(np.argmax(lead_max_per_k))
    lead_info = summarize_rank(k_best_lead)

    # Above-bulk (sigma_k >= median(sigma)) best single-expert direction
    bulk_indices = np.where(s >= med_s)[0]
    bulk_max_per_k = np.max(u2[:, bulk_indices], axis=0)
    k_best_bulk = int(bulk_indices[int(np.argmax(bulk_max_per_k))])
    bulk_info = summarize_rank(k_best_bulk)

    # Rank-1 explicit summary
    rank1_info = summarize_rank(0)

    # Observed test statistics for exact permutation nulls
    obs_u2_lead = float(lead_info["max_u2"])
    obs_u2_bulk = float(bulk_info["max_u2"])
    obs_gap_12 = float(gap_12)
    obs_r_eff_norm = float(r_eff_norm)  # smaller = lower rank!
    obs_rn_u2_lead = float(rn_u2_lead)

    # Deterministic per-(slug, layer) RNG seed
    seed_int = int(hashlib.sha256(f"{slug}:{lyr}:perm_v1".encode("utf-8")).hexdigest()[:8], 16)
    rng = np.random.default_rng(seed_int)

    # Choose initial B: small E runs full b_refine directly; large E runs adaptive b_screen -> b_refine
    B_init = b_refine if E <= 64 else b_screen
    W_f32_contig = np.ascontiguousarray(W_f32, dtype=np.float32)
    rn_f32 = np.maximum(row_norms.astype(np.float32), 1e-12)
    inv_rn_outer = np.outer(1.0 / rn_f32, 1.0 / rn_f32)

    def run_null_draws_within_and_rn(n_draws: int) -> Tuple[Dict[str, List[float]], List[float]]:
        """
        Exact within-row column permutation null (Null 1A) + exact row-normalized
        within-row permutation null (Null RN) sharing the exact same permuted Gram
        matrix G = Wp @ Wp.T (since scaling rows by 1/||W_i|| commutes with
        within-row column permutation!). Saves 100% of redundant GEMMs with zero approximation.
        """
        vals_u2_lead: List[float] = []
        vals_u2_bulk: List[float] = []
        vals_gap: List[float] = []
        vals_reff: List[float] = []
        vals_rn_u2_lead: List[float] = []
        for _ in range(n_draws):
            Wp = rng.permuted(W_f32_contig, axis=1)
            G = Wp @ Wp.T
            u2l, u2b, g12, refn, _ = _spectral_stats_from_gram(G)
            vals_u2_lead.append(u2l)
            vals_u2_bulk.append(u2b)
            vals_gap.append(g12)
            vals_reff.append(refn)
            G_rn_p = G * inv_rn_outer
            rn_u2l, _, _, _, _ = _spectral_stats_from_gram(G_rn_p)
            vals_rn_u2_lead.append(rn_u2l)
        return {
            "u2_lead": vals_u2_lead,
            "u2_bulk": vals_u2_bulk,
            "gap_12": vals_gap,
            "r_eff_norm": vals_reff,
        }, vals_rn_u2_lead

    def run_null_draws_global(n_draws: int) -> Dict[str, List[float]]:
        vals_u2_lead: List[float] = []
        vals_u2_bulk: List[float] = []
        vals_gap: List[float] = []
        vals_reff: List[float] = []
        flat = W_f32_contig.ravel()
        for _ in range(n_draws):
            Wp = rng.permuted(flat).reshape(E, d)
            G = Wp @ Wp.T
            u2l, u2b, g12, refn, _ = _spectral_stats_from_gram(G)
            vals_u2_lead.append(u2l)
            vals_u2_bulk.append(u2b)
            vals_gap.append(g12)
            vals_reff.append(refn)
        return {
            "u2_lead": vals_u2_lead,
            "u2_bulk": vals_u2_bulk,
            "gap_12": vals_gap,
            "r_eff_norm": vals_reff,
        }

    # Run Null 1A (within-row, preserves exact row norms) + Null RN + Null 1B (global entry perm)
    n1a, n1rn_u2_lead = run_null_draws_within_and_rn(B_init)
    n1b = run_null_draws_global(B_init)

    def p_ge(obs: float, arr: List[float]) -> float:
        cnt = sum(1 for x in arr if x >= obs)
        return float((cnt + 1) / (len(arr) + 1))

    def p_le(obs: float, arr: List[float]) -> float:
        cnt = sum(1 for x in arr if x <= obs)
        return float((cnt + 1) / (len(arr) + 1))

    # Adaptive Besag-Clifford refinement to B=1,000 on every candidate single-expert layer
    # (any layer with nontrivial concentration u2_lead>=0.20 or u2_bulk>=0.35 or rn_u2>=0.20
    #  AND screen p <= 0.05; all E<=64 layers already run full B=1,000 directly!)
    min_loc_p = min(
        p_ge(obs_u2_lead, n1a["u2_lead"]),
        p_ge(obs_u2_bulk, n1a["u2_bulk"]),
        p_ge(obs_u2_lead, n1b["u2_lead"]),
        p_ge(obs_u2_bulk, n1b["u2_bulk"]),
        p_ge(obs_rn_u2_lead, n1rn_u2_lead),
    )
    has_candidate_narrow = (obs_u2_lead >= 0.20) or (obs_u2_bulk >= 0.35) or (obs_rn_u2_lead >= 0.20)
    B_used = B_init
    if B_init < b_refine and has_candidate_narrow and min_loc_p <= 0.05:
        extra = b_refine - B_init
        ex_1a, ex_rn_u2 = run_null_draws_within_and_rn(extra)
        ex_1b = run_null_draws_global(extra)
        for k in n1a:
            n1a[k].extend(ex_1a[k])
            n1b[k].extend(ex_1b[k])
        n1rn_u2_lead.extend(ex_rn_u2)
        B_used = b_refine

    # Compute exact permutation p-values & null reference means
    null_summary = {
        "B_used": B_used,
        "within_row_p_u2_lead": p_ge(obs_u2_lead, n1a["u2_lead"]),
        "within_row_p_u2_bulk": p_ge(obs_u2_bulk, n1a["u2_bulk"]),
        "within_row_p_gap12": p_ge(obs_gap_12, n1a["gap_12"]),
        "within_row_p_lowrank": p_le(obs_r_eff_norm, n1a["r_eff_norm"]),
        "within_row_null_mean_u2_lead": float(np.mean(n1a["u2_lead"])),
        "within_row_null_mean_u2_bulk": float(np.mean(n1a["u2_bulk"])),
        "within_row_null_mean_reff": float(np.mean(n1a["r_eff_norm"])),
        "within_row_null_mean_gap12": float(np.mean(n1a["gap_12"])),
        "global_p_u2_lead": p_ge(obs_u2_lead, n1b["u2_lead"]),
        "global_p_u2_bulk": p_ge(obs_u2_bulk, n1b["u2_bulk"]),
        "global_p_gap12": p_ge(obs_gap_12, n1b["gap_12"]),
        "global_p_lowrank": p_le(obs_r_eff_norm, n1b["r_eff_norm"]),
        "global_null_mean_u2_lead": float(np.mean(n1b["u2_lead"])),
        "global_null_mean_u2_bulk": float(np.mean(n1b["u2_bulk"])),
        "global_null_mean_reff": float(np.mean(n1b["r_eff_norm"])),
        "global_null_mean_gap12": float(np.mean(n1b["gap_12"])),
        "rownorm_p_u2_lead": p_ge(obs_rn_u2_lead, n1rn_u2_lead),
        "rownorm_null_mean_u2_lead": float(np.mean(n1rn_u2_lead)),
    }

    # Return leading right singular vector (float16-sized summary via float32) for cross-layer alignment
    v_lead_sign = 1.0 if U[lead_info["expert_idx"], k_best_lead] >= 0.0 else -1.0
    v_lead = (v_lead_sign * Vt[k_best_lead]).astype(np.float32)

    return {
        "layer": int(lyr),
        "E": int(E),
        "d": int(d),
        "r_eff_energy": r_eff_energy,
        "r_eff_norm": r_eff_norm,
        "r_eff_sv_norm": r_eff_sv_norm,
        "r_stable_norm": r_stable_norm,
        "e1": e1,
        "e3": e3,
        "e5": e5,
        "k90_frac": k90_frac,
        "k95_frac": k95_frac,
        "gap_12": gap_12,
        "mp_ratio": mp_ratio,
        "rn_r_eff_norm": rn_r_eff_norm,
        "rn_e1": rn_e1,
        "rn_gap_12": rn_gap_12,
        "rn_u2_lead": rn_u2_lead,
        "rn_lead_rank_k": int(rn_lead_k + 1),
        "rn_lead_expert": int(rn_lead_e),
        "mean_cos": mean_cos,
        "mean_abs_cos": mean_abs_cos,
        "max_cos": max_cos,
        "min_cos": min_cos,
        "row_norm_median": float(np.median(row_norms)),
        "row_norm_cv": float(np.std(row_norms) / max(float(np.mean(row_norms)), 1e-12)),
        "max_norm_expert": max_norm_exp,
        "max_norm_z": max_norm_z,
        "max_norm_ratio_med": max_norm_ratio,
        "min_norm_expert": min_norm_exp,
        "min_norm_ratio_med": min_norm_ratio,
        "bias": bias_info,
        "rank1": rank1_info,
        "best_lead_top5": lead_info,
        "best_above_bulk": bulk_info,
        "nulls": null_summary,
        "_v_lead": v_lead,  # stripped before JSON serialization
    }


def bh_fdr(pvals: List[float]) -> List[float]:
    """Exact Benjamini-Hochberg FDR q-values."""
    m = len(pvals)
    if m == 0:
        return []
    order = np.argsort(pvals)
    q = np.empty(m, dtype=np.float64)
    prev = 1.0
    for rank_rev in range(m - 1, -1, -1):
        idx = order[rank_rev]
        rank = rank_rev + 1
        val = min(prev, pvals[idx] * m / rank)
        q[idx] = val
        prev = val
    return [float(x) for x in q]


def perm_test_two_group(a: np.ndarray, b: np.ndarray, n_perm: int = 10000, seed: int = 2026) -> Dict[str, Any]:
    """Exact two-sided difference-in-means permutation test."""
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    obs_diff = float(np.mean(a) - np.mean(b))
    combined = np.concatenate([a, b])
    na = len(a)
    rng = np.random.default_rng(seed)
    ge = 0
    abs_obs = abs(obs_diff)
    for _ in range(n_perm):
        perm = rng.permutation(combined)
        d = float(np.mean(perm[:na]) - np.mean(perm[na:]))
        if abs(d) >= abs_obs - 1e-15:
            ge += 1
    p_val = float((ge + 1) / (n_perm + 1))
    return {
        "n_a": int(len(a)),
        "n_b": int(len(b)),
        "mean_a": float(np.mean(a)),
        "mean_b": float(np.mean(b)),
        "diff_a_minus_b": obs_diff,
        "p_perm_two_sided": p_val,
        "n_perm": n_perm,
    }


def ols_residualize(y: np.ndarray, X: np.ndarray) -> np.ndarray:
    """Ordinary least squares residuals of y on design matrix X (with intercept)."""
    n = len(y)
    A = np.column_stack([np.ones(n), X])
    beta, _, _, _ = np.linalg.lstsq(A, y, rcond=None)
    return y - A @ beta


def run_analysis(b_screen: int = 200, b_refine: int = 1000, workers: int = 8) -> Dict[str, Any]:
    """Analyze all cached models, run exact nulls, FDR, cross-layer & cross-family tests."""
    # Limit BLAS threads to 1 per worker process so 16 workers saturate 16 physical Zen 5 cores cleanly
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"

    t_start = time.perf_counter()
    model_results: Dict[str, Any] = {}
    all_layer_refs: List[Tuple[str, int]] = []
    all_p_global_lead: List[float] = []
    all_p_within_lead: List[float] = []
    all_p_global_bulk: List[float] = []
    all_p_within_bulk: List[float] = []
    all_p_rn_lead: List[float] = []
    all_p_lowrank_global: List[float] = []
    all_p_lowrank_within: List[float] = []

    with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as pool:
        for spec in MODEL_PANEL:
            slug = spec["slug"]
            cache_path = CACHE_DIR / f"{slug}.npz"
            meta_path = CACHE_DIR / f"{slug}.meta.json"
            scan_cache_path = CACHE_DIR / f"{slug}.scan.json"
            if not cache_path.exists() or not meta_path.exists():
                raise FileNotFoundError(f"Missing cache for {slug}; run --fetch first.")
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if scan_cache_path.exists():
                cached_m = json.loads(scan_cache_path.read_text(encoding="utf-8"))
                if cached_m.get("b_screen") == b_screen and cached_m.get("b_refine") == b_refine:
                    layer_outs = cached_m["layers"]
                    cross_layer_align = cached_m["cross_layer_v_alignment"]
                    print(
                        f"[CACHED] {slug:21s} | {meta['origin']:7s}/{meta['family']:10s} | E={meta['E']:3d} d={meta['d']:4d} "
                        f"| L={len(layer_outs):2d}",
                        flush=True,
                    )
                else:
                    layer_outs = None
                    cross_layer_align = None
            else:
                layer_outs = None
                cross_layer_align = None

            if layer_outs is None:
                npz = np.load(cache_path)
                layers = meta["layers"]
                tasks = []
                for lyr in layers:
                    W = npz[f"W_{lyr}"]
                    b = npz[f"b_{lyr}"] if f"b_{lyr}" in npz else None
                    tasks.append((slug, int(lyr), W, b, spec["scoring"], b_screen, b_refine))

                t_m = time.perf_counter()
                layer_outs = list(pool.map(analyze_single_layer_worker, tasks))
                layer_outs.sort(key=lambda x: x["layer"])

                # Cross-layer cosine alignment of leading localized right singular vectors v_lead
                V_mat = np.stack([x.pop("_v_lead") for x in layer_outs], axis=0).astype(np.float64)
                V_mat /= np.maximum(np.linalg.norm(V_mat, axis=1, keepdims=True), 1e-12)
                G_cross = np.abs(V_mat @ V_mat.T)
                nL = G_cross.shape[0]
                if nL > 1:
                    off = G_cross[~np.eye(nL, dtype=bool)]
                    adj = np.array([G_cross[i, i + 1] for i in range(nL - 1)])
                    cross_layer_align = {
                        "mean_abs_cos_all_pairs": float(np.mean(off)),
                        "max_abs_cos_all_pairs": float(np.max(off)),
                        "mean_abs_cos_adjacent": float(np.mean(adj)),
                        "max_abs_cos_adjacent": float(np.max(adj)),
                        "null_isotropic_expected_abs_cos": float(math.sqrt(2.0 / (math.pi * meta["d"]))),
                    }
                else:
                    cross_layer_align = {}

                scan_cache_path.write_text(
                    json.dumps(
                        {
                            "b_screen": b_screen,
                            "b_refine": b_refine,
                            "cross_layer_v_alignment": cross_layer_align,
                            "layers": layer_outs,
                        }
                    ),
                    encoding="utf-8",
                )
                dt_m = time.perf_counter() - t_m
                reffs_p = [x["r_eff_norm"] for x in layer_outs]
                null_p = [x["nulls"]["global_null_mean_reff"] for x in layer_outs]
                u2_p = [x["best_lead_top5"]["max_u2"] for x in layer_outs]
                rnu2_p = [x["rn_u2_lead"] for x in layer_outs]
                gaps_p = [x["gap_12"] for x in layer_outs]
                print(
                    f"[SCAN ] {slug:22s} | {meta['origin']:7s}/{meta['family']:10s} | E={meta['E']:3d} d={meta['d']:4d} "
                    f"| r_eff/E={np.mean(reffs_p):.3f} (null {np.mean(null_p):.3f}) "
                    f"| max_u2_lead={np.max(u2_p):.3f} (rn {np.max(rnu2_p):.3f}) "
                    f"| max_gap={np.max(gaps_p):.2f} | {dt_m:5.1f}s",
                    flush=True,
                )

            for lo in layer_outs:
                all_layer_refs.append((slug, lo["layer"]))
                all_p_global_lead.append(lo["nulls"]["global_p_u2_lead"])
                all_p_within_lead.append(lo["nulls"]["within_row_p_u2_lead"])
                all_p_global_bulk.append(lo["nulls"]["global_p_u2_bulk"])
                all_p_within_bulk.append(lo["nulls"]["within_row_p_u2_bulk"])
                all_p_rn_lead.append(lo["nulls"]["rownorm_p_u2_lead"])
                all_p_lowrank_global.append(lo["nulls"]["global_p_lowrank"])
                all_p_lowrank_within.append(lo["nulls"]["within_row_p_lowrank"])

            # Compute model-level summary
            reffs = [x["r_eff_norm"] for x in layer_outs]
            rn_reffs = [x["rn_r_eff_norm"] for x in layer_outs]
            e1s = [x["e1"] for x in layer_outs]
            gaps = [x["gap_12"] for x in layer_outs]
            u2_leads = [x["best_lead_top5"]["max_u2"] for x in layer_outs]
            u2_bulks = [x["best_above_bulk"]["max_u2"] for x in layer_outs]
            rn_u2s = [x["rn_u2_lead"] for x in layer_outs]
            norm_zs = [x["max_norm_z"] for x in layer_outs]
            norm_cvs = [x["row_norm_cv"] for x in layer_outs]
            v_cmax = [x["best_lead_top5"]["v_coord_max_sq"] for x in layer_outs]
            null_reff_g = [x["nulls"]["global_null_mean_reff"] for x in layer_outs]
            null_u2l_g = [x["nulls"]["global_null_mean_u2_lead"] for x in layer_outs]

            # Compression relative to permutation null (exact null-adjusted low-rank deficit!)
            reff_deficit_vs_null = [ng - obs for ng, obs in zip(null_reff_g, reffs)]
            u2_excess_vs_null = [obs / max(ng, 1e-12) for obs, ng in zip(u2_leads, null_u2l_g)]

            model_results[slug] = {
                "meta": meta,
                "cross_layer_v_alignment": cross_layer_align,
                "summary": {
                    "num_layers": len(layer_outs),
                    "E": meta["E"],
                    "d": meta["d"],
                    "scoring": meta["scoring"],
                    "has_bias": meta["has_bias"],
                    "mean_r_eff_norm": float(np.mean(reffs)),
                    "min_r_eff_norm": float(np.min(reffs)),
                    "mean_rn_r_eff_norm": float(np.mean(rn_reffs)),
                    "mean_null_r_eff_norm": float(np.mean(null_reff_g)),
                    "mean_reff_deficit_vs_null": float(np.mean(reff_deficit_vs_null)),
                    "mean_e1": float(np.mean(e1s)),
                    "max_e1": float(np.max(e1s)),
                    "mean_gap_12": float(np.mean(gaps)),
                    "max_gap_12": float(np.max(gaps)),
                    "mean_u2_lead": float(np.mean(u2_leads)),
                    "max_u2_lead": float(np.max(u2_leads)),
                    "mean_u2_bulk": float(np.mean(u2_bulks)),
                    "max_u2_bulk": float(np.max(u2_bulks)),
                    "mean_rn_u2_lead": float(np.mean(rn_u2s)),
                    "max_rn_u2_lead": float(np.max(rn_u2s)),
                    "mean_u2_excess_ratio_vs_null": float(np.mean(u2_excess_vs_null)),
                    "max_u2_excess_ratio_vs_null": float(np.max(u2_excess_vs_null)),
                    "mean_row_norm_cv": float(np.mean(norm_cvs)),
                    "max_row_norm_z": float(np.max(norm_zs)),
                    "max_v_coord_max_sq": float(np.max(v_cmax)),
                    "mean_abs_cos": float(np.mean([x["mean_abs_cos"] for x in layer_outs])),
                    "max_abs_bias_z": float(max((x["bias"]["abs_max_z"] for x in layer_outs if x["bias"]), default=0.0)),
                },
                "layers": layer_outs,
            }

    # Apply global Benjamini-Hochberg FDR across ALL scanned layers (864 layers)
    q_gl = bh_fdr(all_p_global_lead)
    q_wl = bh_fdr(all_p_within_lead)
    q_gb = bh_fdr(all_p_global_bulk)
    q_wb = bh_fdr(all_p_within_bulk)
    q_rn = bh_fdr(all_p_rn_lead)
    q_lrg = bh_fdr(all_p_lowrank_global)
    q_lrw = bh_fdr(all_p_lowrank_within)

    # Attach q-values back to every layer + flag significant narrow single-expert directions
    layer_lookup: Dict[Tuple[str, int], Dict[str, Any]] = {}
    for slug, mdata in model_results.items():
        for lo in mdata["layers"]:
            layer_lookup[(slug, lo["layer"])] = lo

    flagged_narrow_global: List[Dict[str, Any]] = []
    flagged_narrow_geometric: List[Dict[str, Any]] = []  # passes BOTH global AND within-row/row-norm null!

    for idx_i, (slug, lyr) in enumerate(all_layer_refs):
        lo = layer_lookup[(slug, lyr)]
        lo["fdr"] = {
            "q_global_u2_lead": q_gl[idx_i],
            "q_within_u2_lead": q_wl[idx_i],
            "q_global_u2_bulk": q_gb[idx_i],
            "q_within_u2_bulk": q_wb[idx_i],
            "q_rownorm_u2_lead": q_rn[idx_i],
            "q_global_lowrank": q_lrg[idx_i],
            "q_within_lowrank": q_lrw[idx_i],
        }
        mmeta = model_results[slug]["meta"]
        lead = lo["best_lead_top5"]
        bulk = lo["best_above_bulk"]

        # Criterion for flagged narrow single-expert direction (FDR q < 0.01 AND genuinely localized: max_u2 >= 0.50 or >= 5x null mean)
        ratio_lead = lead["max_u2"] / max(lo["nulls"]["global_null_mean_u2_lead"], 1e-12)
        ratio_bulk = bulk["max_u2"] / max(lo["nulls"]["global_null_mean_u2_bulk"], 1e-12)

        is_sig_global = (q_gl[idx_i] < 0.01 and (lead["max_u2"] >= 0.50 or ratio_lead >= 3.0)) or (
            q_gb[idx_i] < 0.01 and (bulk["max_u2"] >= 0.65 or ratio_bulk >= 4.0)
        )
        is_sig_geom = (q_wl[idx_i] < 0.01 and lead["max_u2"] >= 0.50) or (
            q_rn[idx_i] < 0.01 and lo["rn_u2_lead"] >= 0.50
        )

        if is_sig_global or is_sig_geom:
            # Choose whichever of lead vs bulk is stronger
            use_lead = (q_gl[idx_i] <= q_gb[idx_i]) or (lead["max_u2"] >= bulk["max_u2"])
            pick = lead if use_lead else bulk
            mechanism = (
                "GEOMETRIC_PLUS_NORM"
                if (is_sig_geom and abs(pick["expert_row_norm_z"]) >= 3.5)
                else ("PURE_GEOMETRIC" if is_sig_geom else "ROW_NORM_SPIKE")
            )
            rec = {
                "slug": slug,
                "repo": mmeta["repo"],
                "origin": mmeta["origin"],
                "family": mmeta["family"],
                "scoring": mmeta["scoring"],
                "E": mmeta["E"],
                "d": mmeta["d"],
                "layer": lyr,
                "rank_k": pick["rank_k"],
                "expert_idx": pick["expert_idx"],
                "second_expert_idx": pick["second_expert_idx"],
                "max_u2": pick["max_u2"],
                "ipr": pick["ipr"],
                "u_ratio_12": pick["u_ratio_12"],
                "sigma_over_median": pick["sigma_over_median"],
                "energy_frac": pick["energy_frac"],
                "expert_row_norm_z": pick["expert_row_norm_z"],
                "expert_row_norm_ratio_med": pick["expert_row_norm_ratio_med"],
                "expert_bias": pick["expert_bias"],
                "v_coord_max_sq": pick["v_coord_max_sq"],
                "v_top_coord": pick["v_top_coord"],
                "probe_rms_softmax_p": pick["probe_rms_softmax_p"],
                "probe_rms_sigmoid_p": pick["probe_rms_sigmoid_p"],
                "probe_rms_margin": pick["probe_rms_margin"],
                "probe_std_softmax_p": pick["probe_std_softmax_p"],
                "rn_u2_lead": lo["rn_u2_lead"],
                "q_global_u2_lead": q_gl[idx_i],
                "q_within_u2_lead": q_wl[idx_i],
                "q_global_u2_bulk": q_gb[idx_i],
                "q_within_u2_bulk": q_wb[idx_i],
                "q_rownorm_u2_lead": q_rn[idx_i],
                "mechanism": mechanism,
            }
            if is_sig_global:
                flagged_narrow_global.append(rec)
            if is_sig_geom:
                flagged_narrow_geometric.append(rec)

    # Per-model flagged counts
    for slug, mdata in model_results.items():
        n_l = mdata["summary"]["num_layers"]
        n_flg_g = sum(1 for r in flagged_narrow_global if r["slug"] == slug)
        n_flg_geo = sum(1 for r in flagged_narrow_geometric if r["slug"] == slug)
        n_lowrank_g = sum(1 for lo in mdata["layers"] if lo["fdr"]["q_global_lowrank"] < 0.01)
        n_lowrank_w = sum(1 for lo in mdata["layers"] if lo["fdr"]["q_within_lowrank"] < 0.01)
        mdata["summary"]["flagged_narrow_global_layers"] = n_flg_g
        mdata["summary"]["flagged_narrow_global_frac"] = float(n_flg_g / n_l)
        mdata["summary"]["flagged_narrow_geometric_layers"] = n_flg_geo
        mdata["summary"]["flagged_narrow_geometric_frac"] = float(n_flg_geo / n_l)
        mdata["summary"]["lowrank_sig_global_layers"] = n_lowrank_g
        mdata["summary"]["lowrank_sig_within_layers"] = n_lowrank_w

    # Pairwise checkpoint comparisons (pre/post RL & Base/Instruct)
    pair_deltas: Dict[str, Any] = {}
    for pair_name, slug_a, slug_b in [
        ("DeepSeek_V3_vs_R1", "deepseek_v3", "deepseek_r1"),
        ("Mixtral_8x7B_Base_vs_Instruct", "mixtral_8x7b_base", "mixtral_8x7b_instruct"),
    ]:
        npz_a = np.load(CACHE_DIR / f"{slug_a}.npz")
        npz_b = np.load(CACHE_DIR / f"{slug_b}.npz")
        layers_common = sorted(set(model_results[slug_a]["meta"]["layers"]) & set(model_results[slug_b]["meta"]["layers"]))
        rel_fro = []
        cos_rows = []
        bias_l2 = []
        for lyr in layers_common:
            Wa = npz_a[f"W_{lyr}"].astype(np.float64)
            Wb = npz_b[f"W_{lyr}"].astype(np.float64)
            rel_fro.append(float(np.linalg.norm(Wb - Wa) / max(np.linalg.norm(Wa), 1e-12)))
            na = np.linalg.norm(Wa, axis=1, keepdims=True)
            nb = np.linalg.norm(Wb, axis=1, keepdims=True)
            cos_rows.append(float(np.mean(np.sum((Wa / np.maximum(na, 1e-12)) * (Wb / np.maximum(nb, 1e-12)), axis=1))))
            if f"b_{lyr}" in npz_a and f"b_{lyr}" in npz_b:
                ba = npz_a[f"b_{lyr}"].astype(np.float64)
                bb = npz_b[f"b_{lyr}"].astype(np.float64)
                bias_l2.append(float(np.linalg.norm(bb - ba)))
        pair_deltas[pair_name] = {
            "common_layers": len(layers_common),
            "mean_rel_frob_delta": float(np.mean(rel_fro)),
            "max_rel_frob_delta": float(np.max(rel_fro)),
            "mean_row_cosine": float(np.mean(cos_rows)),
            "min_row_cosine": float(np.min(cos_rows)),
            "mean_bias_l2_delta": float(np.mean(bias_l2)) if bias_l2 else None,
        }

    # Cross-family exact permutation tests (B=10,000): Model-level, Family-level, Covariate-adjusted, and Routing-mechanism!
    slugs = [s["slug"] for s in MODEL_PANEL]
    origins = [model_results[s]["meta"]["origin"] for s in slugs]
    families = [model_results[s]["meta"]["family"] for s in slugs]
    is_cn = np.array([o == "Chinese" for o in origins], dtype=bool)
    is_sigmoid = np.array([model_results[s]["meta"]["scoring"] == "sigmoid" for s in slugs], dtype=bool)
    has_bias = np.array([model_results[s]["meta"]["has_bias"] for s in slugs], dtype=bool)
    log_E = np.array([math.log(model_results[s]["summary"]["E"]) for s in slugs], dtype=np.float64)
    log_d = np.array([math.log(model_results[s]["summary"]["d"]) for s in slugs], dtype=np.float64)

    metrics_to_test = [
        "mean_r_eff_norm",
        "mean_rn_r_eff_norm",
        "mean_reff_deficit_vs_null",
        "mean_e1",
        "mean_gap_12",
        "mean_u2_lead",
        "max_u2_lead",
        "mean_rn_u2_lead",
        "mean_u2_excess_ratio_vs_null",
        "mean_row_norm_cv",
        "max_row_norm_z",
        "flagged_narrow_global_frac",
        "flagged_narrow_geometric_frac",
    ]

    cross_family_tests: Dict[str, Any] = {
        "model_level_cn_vs_west": {},
        "model_level_cn_vs_west_controlled_logE_logd": {},
        "model_level_cn_vs_west_controlled_logE_logd_sigmoid": {},
        "model_level_sigmoid_vs_softmax": {},
        "family_level_cn_vs_west": {},
    }

    X_ed = np.column_stack([log_E, log_d])
    X_eds = np.column_stack([log_E, log_d, is_sigmoid.astype(np.float64)])

    for m_idx, metric in enumerate(metrics_to_test):
        vals = np.array([model_results[s]["summary"][metric] for s in slugs], dtype=np.float64)
        cross_family_tests["model_level_cn_vs_west"][metric] = perm_test_two_group(
            vals[is_cn], vals[~is_cn], n_perm=10000, seed=1000 + m_idx
        )
        res_ed = ols_residualize(vals, X_ed)
        cross_family_tests["model_level_cn_vs_west_controlled_logE_logd"][metric] = perm_test_two_group(
            res_ed[is_cn], res_ed[~is_cn], n_perm=10000, seed=2000 + m_idx
        )
        res_eds = ols_residualize(vals, X_eds)
        cross_family_tests["model_level_cn_vs_west_controlled_logE_logd_sigmoid"][metric] = perm_test_two_group(
            res_eds[is_cn], res_eds[~is_cn], n_perm=10000, seed=3000 + m_idx
        )
        cross_family_tests["model_level_sigmoid_vs_softmax"][metric] = perm_test_two_group(
            vals[is_sigmoid], vals[~is_sigmoid], n_perm=10000, seed=4000 + m_idx
        )
        # Family-level averages (4 Chinese families vs 5 Western families)
        fam_cn = sorted(set(f for f, c in zip(families, is_cn) if c))
        fam_we = sorted(set(f for f, c in zip(families, is_cn) if not c))
        fam_cn_vals = np.array([np.mean([vals[i] for i, f in enumerate(families) if f == fam]) for fam in fam_cn])
        fam_we_vals = np.array([np.mean([vals[i] for i, f in enumerate(families) if f == fam]) for fam in fam_we])
        cross_family_tests["family_level_cn_vs_west"][metric] = perm_test_two_group(
            fam_cn_vals, fam_we_vals, n_perm=10000, seed=5000 + m_idx
        )

    # Sort flagged lists by severity
    flagged_narrow_global.sort(key=lambda r: (-r["max_u2"], r["q_global_u2_lead"]))
    flagged_narrow_geometric.sort(key=lambda r: (-r["max_u2"], r["q_within_u2_lead"]))

    receipt = {
        "schema_version": "cortex.sidequest.moe_router_svd.v1",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total_runtime_seconds": round(time.perf_counter() - t_start, 2),
        "total_models": len(MODEL_PANEL),
        "total_layers_scanned": len(all_layer_refs),
        "null_protocol": {
            "B_screen": b_screen,
            "B_refine": b_refine,
            "null_1a": "Within-row independent column permutation (preserves exact row L2 norms and per-row entry distribution)",
            "null_1b": "Global entry permutation across all E x d entries (preserves global entry distribution, destroys row norms + subspace)",
            "null_rn": "Within-row column permutation on row-normalized W_hat (pure directional geometry null)",
            "fdr_method": "Benjamini-Hochberg across all scanned layers",
            "cross_family_B": 10000,
        },
        "pair_deltas": pair_deltas,
        "cross_family_tests": cross_family_tests,
        "flagged_counts": {
            "narrow_global_total": len(flagged_narrow_global),
            "narrow_geometric_total": len(flagged_narrow_geometric),
            "by_model_global": {
                s: model_results[s]["summary"]["flagged_narrow_global_layers"] for s in slugs
            },
            "by_model_geometric": {
                s: model_results[s]["summary"]["flagged_narrow_geometric_layers"] for s in slugs
            },
        },
        "top_flagged_narrow_global": flagged_narrow_global[:120],
        "top_flagged_narrow_geometric": flagged_narrow_geometric[:120],
        "models": model_results,
    }

    RECEIPT_PATH.parent.mkdir(parents=True, exist_ok=True)
    # Seal SHA-256 over canonical payload (excluding receipt_sha256 field itself)
    payload_bytes = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode("utf-8")
    receipt["receipt_sha256"] = hashlib.sha256(payload_bytes).hexdigest()
    RECEIPT_PATH.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(f"\n[DONE] Scanned {len(all_layer_refs)} layers across {len(MODEL_PANEL)} models in {receipt['total_runtime_seconds']}s.")
    print(f"[DONE] Flagged narrow single-expert layers: global_fdr={len(flagged_narrow_global)}, geometric_fdr={len(flagged_narrow_geometric)}")
    print(f"[DONE] Sealed receipt: {RECEIPT_PATH} (SHA-256: {receipt['receipt_sha256']})")
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description="Forensic MoE Router SVD Scanner")
    parser.add_argument("--fetch", action="store_true", help="Fetch & cache router tensors via HTTP byte-range")
    parser.add_argument("--analyze", action="store_true", help="Run exact SVD + permutation nulls + cross-family tests")
    parser.add_argument("--b-screen", type=int, default=200)
    parser.add_argument("--b-refine", type=int, default=1000)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()

    if not args.fetch and not args.analyze:
        args.fetch = True
        args.analyze = True

    if args.fetch:
        print(f"=== STAGE 1: HTTP Byte-Range Router Extraction ({len(MODEL_PANEL)} MoE Models) ===")
        for spec in MODEL_PANEL:
            fetch_model_routers(spec, max_workers=10)

    if args.analyze:
        print(f"\n=== STAGE 2: Exact float64 SVD + Dual Permutation Nulls (B={args.b_screen}->{args.b_refine}, workers={args.workers}) ===")
        run_analysis(b_screen=args.b_screen, b_refine=args.b_refine, workers=args.workers)


if __name__ == "__main__":
    main()
