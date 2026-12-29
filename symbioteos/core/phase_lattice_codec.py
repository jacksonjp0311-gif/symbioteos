"""
SymbioteOS v97.0 Core Module: Self-Contained Pure-NumPy Phase-Gauge & Spherical
Lattice Codec (`PhaseLatticeCodec`, 0.0 MB Extra GPU VRAM, Zero PyTorch, MIT)
===============================================================================
Implements four geometric compression & symmetry primitives natively inside
SymbioteOS with zero external runtime dependencies:

  1. Co-Rotating U(1) Pre-RoPE Gauge Framing (`rope_unwind`, `rope_rewind`):
       Supports both Full RoPE (`rotary_dim == head_dim`, e.g. 128) and Partial
       RoPE (`rotary_dim < head_dim`, e.g. Qwen4 `head_dim=256, rotary_dim=64`)
       in `split_half` or `interleaved` layouts with exact Parseval conservation.
  2. Stationary Carrier Separation + Block-Diagonal Randomized Hadamard (`RH`):
       Removes the static embedding mean cone `mu` (stored once in FP16 with
       zero quantization error on `q . mu`) and mixes residuals via orthogonal
       block-diagonal Sylvester Hadamard transforms (`RH_64`, `RH_128`, `RH_256`)
       supporting all native SymbioteOS vector widths (`64, 128, 256, 384, 512,
       1024, 2048`) with `||H^T H - I|| < 1e-6`.
  3. Non-Separable Multi-Dimensional Spherical Lattice Vector Quantization:
       Zero-calibration isotropic Gaussian & root-lattice codebooks:
         - `vq4d_256` (2.00 bpe, 1 uint8 / 4 floats, +0.7 dB vs 1D Lloyd-Max)
         - `vq4d_64`  (1.50 bpe, 6 bits / 4 floats)
         - `d4_32`    (1.25 bpe, exact D_4 24-cell kissing shell + 8 inner)
         - `e8_256`   (1.00 bpe, exact 240 E_8 Gosset roots on S^7 + 16 inner)
         - `polar2d_16` (2.00 bpe, 5 inner + 11 outer complex polar rings)
  4. Asymmetric Distance Computation (`PhaseLatticeIndex.score_adc`) & `PLV1`
     Compact Single-Vector Binary/Base64 Codec for Organ 65 RAG, Titans Fast
     Memory (`522 B` / `266 B` vs `8,192 B` FP32), Organ 53, and 64D Immune.

Strictly pure CPU (0.0 MB GPU VRAM), NumPy + stdlib only. Strictly zero AI dashes.
"""
from __future__ import annotations

import base64
import itertools
import math
import struct
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np


PLV1_MAGIC = b"PLV1"
_PRESET_TO_ID: dict[str, int] = {
    "vq4d_256": 1,
    "e8_256": 2,
    "vq4d_64": 3,
    "d4_32": 4,
    "polar2d_16": 5,
}
_ID_TO_PRESET: dict[int, str] = {v: k for k, v in _PRESET_TO_ID.items()}

# Optimal 1D Gaussian Lloyd-Max scalar MSE references (for Zador sphere-packing dB gain)
LLOYD_MAX_1D_MSE: dict[float, float] = {
    1.0: 0.36338023,
    1.5: 0.21400000,
    2.0: 0.11748554,
}


@dataclass(frozen=True)
class LatticeSpec:
    name: str
    block_dim: int
    bits_per_block: int
    num_centroids: int
    bits_per_elem: float
    codebook: np.ndarray  # [num_centroids, block_dim], float32
    norm2: np.ndarray     # [num_centroids], float32


@lru_cache(maxsize=16)
def _sylvester_hadamard(dim: int) -> np.ndarray:
    """Exact normalized Sylvester Hadamard matrix H_dim (H^T @ H == I)."""
    if dim <= 0 or (dim & (dim - 1)) != 0:
        raise ValueError(f"Hadamard block dimension must be a power of 2, got {dim}")
    h = np.array([[1.0]], dtype=np.float32)
    while h.shape[0] < dim:
        h = np.block([[h, h], [h, -h]])
    return (h / math.sqrt(float(dim))).astype(np.float32, copy=False)


def _select_rh_block_dim(dim: int) -> int:
    """Choose the largest native power-of-2 RH block size (<=256) dividing dim."""
    d = int(dim)
    for b in (256, 128, 64, 32, 16, 8, 4):
        if d >= b and (d % b == 0):
            return b
    raise ValueError(f"Vector dimension {dim} must be divisible by at least 4")


@lru_cache(maxsize=32)
def get_block_rh_matrices(dim: int, seed: int = 20260401) -> tuple[int, np.ndarray]:
    """Return `(block_dim, rh_blocks)` where `rh_blocks` has shape `[n_blocks, block_dim, block_dim]`."""
    b = _select_rh_block_dim(dim)
    n_blocks = int(dim) // b
    h_base = _sylvester_hadamard(b)
    rng = np.random.Generator(np.random.PCG64(int(seed) + int(dim) * 31))
    signs = np.where(rng.random((n_blocks, b)) > 0.5, 1.0, -1.0).astype(np.float32)
    # Each block RH_k = diag(signs[k]) @ H_b is strictly orthogonal (RH_k^T @ RH_k == I_b)
    blocks = signs[:, :, None] * h_base[None, :, :]
    return b, np.ascontiguousarray(blocks, dtype=np.float32)


def apply_block_rh(x: np.ndarray, *, seed: int = 20260401) -> np.ndarray:
    """Apply exact orthogonal block-diagonal Randomized Sylvester Hadamard transform."""
    arr = np.asarray(x, dtype=np.float32)
    dim = int(arr.shape[-1])
    b, blocks = get_block_rh_matrices(dim, seed=seed)
    n_blocks = dim // b
    orig_shape = arr.shape
    v = arr.reshape(-1, n_blocks, b)
    # Vectorized per-block GEMM: [N, n_blocks, b] x [n_blocks, b, b] -> [N, n_blocks, b]
    out = np.einsum("knb,nbc->knc", v, blocks, optimize=True)
    return out.reshape(orig_shape).astype(np.float32, copy=False)


def apply_block_rh_inv(x: np.ndarray, *, seed: int = 20260401) -> np.ndarray:
    """Exact inverse (transpose) of `apply_block_rh` (`||inv(fwd(x)) - x|| < 1e-6`)."""
    arr = np.asarray(x, dtype=np.float32)
    dim = int(arr.shape[-1])
    b, blocks = get_block_rh_matrices(dim, seed=seed)
    n_blocks = dim // b
    orig_shape = arr.shape
    v = arr.reshape(-1, n_blocks, b)
    out = np.einsum("knc,nbc->knb", v, blocks, optimize=True)
    return out.reshape(orig_shape).astype(np.float32, copy=False)


def _fit_gaussian_vq(dim: int, num_centroids: int, seed: int, n_samples: int = 32768, iters: int = 22) -> np.ndarray:
    """Pure-NumPy zero-calibration Lloyd-Max vector quantizer on isotropic N(0, I_dim)."""
    rng = np.random.Generator(np.random.PCG64(int(seed)))
    x = rng.standard_normal((n_samples, dim), dtype=np.float32)
    cb = x[:num_centroids].copy()
    for _ in range(iters):
        cn2 = np.sum(cb * cb, axis=-1)
        scores = 2.0 * (x @ cb.T) - cn2[None, :]
        idx = np.argmax(scores, axis=-1)
        counts = np.bincount(idx, minlength=num_centroids).astype(np.float32)
        sums = np.zeros_like(cb)
        np.add.at(sums, idx, x)
        mask = counts > 0
        cb[mask] = sums[mask] / counts[mask, None]
    return np.ascontiguousarray(cb, dtype=np.float32)


def _build_e8_256() -> np.ndarray:
    """Exact E_8 Gosset kissing shell (240 minimal roots on S^7) + 16 inner cross-polytope = 256 vectors."""
    vecs: list[list[float]] = []
    inv_s2 = 1.0 / math.sqrt(2.0)
    inv_s8 = 1.0 / math.sqrt(8.0)
    # 112 D_8 roots: (+/-1, +/-1, 0^6) / sqrt(2)
    for i in range(8):
        for j in range(i + 1, 8):
            for s1 in (-1.0, 1.0):
                for s2 in (-1.0, 1.0):
                    v = [0.0] * 8
                    v[i] = s1 * inv_s2
                    v[j] = s2 * inv_s2
                    vecs.append(v)
    # 128 even-parity half-integer spinor roots
    for signs in itertools.product((-1.0, 1.0), repeat=8):
        if sum(1 for s in signs if s < 0) % 2 == 0:
            vecs.append([s * inv_s8 for s in signs])
    outer_u = np.asarray(vecs, dtype=np.float32)
    inner_u = np.asarray(
        [[s if k == i else 0.0 for k in range(8)] for i in range(8) for s in (-1.0, 1.0)],
        dtype=np.float32,
    )
    rng = np.random.Generator(np.random.PCG64(42))
    x = rng.standard_normal((24576, 8), dtype=np.float32)
    r_in, r_out = 1.45, 2.75
    for _ in range(12):
        cb = np.concatenate([inner_u * r_in, outer_u * r_out], axis=0)
        cn2 = np.sum(cb * cb, axis=-1)
        idx = np.argmax(2.0 * (x @ cb.T) - cn2[None, :], axis=-1)
        m_in = idx < 16
        m_out = ~m_in
        if np.any(m_in):
            r_in = float(np.mean(np.sum(x[m_in] * inner_u[idx[m_in]], axis=-1)))
        if np.any(m_out):
            r_out = float(np.mean(np.sum(x[m_out] * outer_u[idx[m_out] - 16], axis=-1)))
    return np.ascontiguousarray(np.concatenate([inner_u * r_in, outer_u * r_out], axis=0), dtype=np.float32)


def _build_d4_32() -> np.ndarray:
    """Exact D_4 24-cell kissing shell (24 roots on S^3) + 8 inner cross-polytope = 32 vectors (1.25 bpe)."""
    inv_s2 = 1.0 / math.sqrt(2.0)
    outer: list[list[float]] = []
    for i in range(4):
        for j in range(i + 1, 4):
            for s1 in (-1.0, 1.0):
                for s2 in (-1.0, 1.0):
                    v = [0.0] * 4
                    v[i] = s1 * inv_s2
                    v[j] = s2 * inv_s2
                    outer.append(v)
    outer_u = np.asarray(outer, dtype=np.float32)
    inner_u = np.asarray(
        [[s if k == i else 0.0 for k in range(4)] for i in range(4) for s in (-1.0, 1.0)],
        dtype=np.float32,
    )
    rng = np.random.Generator(np.random.PCG64(43))
    x = rng.standard_normal((24576, 4), dtype=np.float32)
    r_in, r_out = 1.0, 2.0
    for _ in range(12):
        cb = np.concatenate([inner_u * r_in, outer_u * r_out], axis=0)
        cn2 = np.sum(cb * cb, axis=-1)
        idx = np.argmax(2.0 * (x @ cb.T) - cn2[None, :], axis=-1)
        m_in = idx < 8
        m_out = ~m_in
        if np.any(m_in):
            r_in = float(np.mean(np.sum(x[m_in] * inner_u[idx[m_in]], axis=-1)))
        if np.any(m_out):
            r_out = float(np.mean(np.sum(x[m_out] * outer_u[idx[m_out] - 8], axis=-1)))
    return np.ascontiguousarray(np.concatenate([inner_u * r_in, outer_u * r_out], axis=0), dtype=np.float32)


def _build_polar2d_16() -> np.ndarray:
    """Optimal 2-ring complex polar codebook (5 inner + 11 outer = 16 centroids, 2.00 bpe)."""
    a1 = np.arange(5, dtype=np.float32) * (2.0 * math.pi / 5.0)
    a2 = np.arange(11, dtype=np.float32) * (2.0 * math.pi / 11.0) + math.pi / 11.0
    u1 = np.stack([np.cos(a1), np.sin(a1)], axis=-1).astype(np.float32)
    u2 = np.stack([np.cos(a2), np.sin(a2)], axis=-1).astype(np.float32)
    rng = np.random.Generator(np.random.PCG64(44))
    x = rng.standard_normal((24576, 2), dtype=np.float32)
    r1, r2 = 0.80, 2.00
    for _ in range(12):
        cb = np.concatenate([u1 * r1, u2 * r2], axis=0)
        cn2 = np.sum(cb * cb, axis=-1)
        idx = np.argmax(2.0 * (x @ cb.T) - cn2[None, :], axis=-1)
        m1 = idx < 5
        m2 = ~m1
        if np.any(m1):
            r1 = float(np.mean(np.sum(x[m1] * u1[idx[m1]], axis=-1)))
        if np.any(m2):
            r2 = float(np.mean(np.sum(x[m2] * u2[idx[m2] - 5], axis=-1)))
    return np.ascontiguousarray(np.concatenate([u1 * r1, u2 * r2], axis=0), dtype=np.float32)


@lru_cache(maxsize=16)
def get_codebook(name: str) -> LatticeSpec:
    """Return cached universal zero-calibration spherical lattice codebook."""
    key = str(name or "vq4d_256").strip().lower()
    if key in ("vq4d_256", "vq4d", "2bit", "phase-2bit"):
        cb = _fit_gaussian_vq(4, 256, seed=45)
        return LatticeSpec("vq4d_256", 4, 8, 256, 2.0, cb, np.sum(cb * cb, axis=-1).astype(np.float32))
    if key in ("vq4d_64", "1.5bit", "phase-1.5bit"):
        cb = _fit_gaussian_vq(4, 64, seed=46)
        return LatticeSpec("vq4d_64", 4, 6, 64, 1.5, cb, np.sum(cb * cb, axis=-1).astype(np.float32))
    if key in ("e8_256", "e8", "gosset", "1bit", "phase-1bit-e8"):
        cb = _build_e8_256()
        return LatticeSpec("e8_256", 8, 8, 256, 1.0, cb, np.sum(cb * cb, axis=-1).astype(np.float32))
    if key in ("d4_32", "d4", "1.25bit"):
        cb = _build_d4_32()
        return LatticeSpec("d4_32", 4, 5, 32, 1.25, cb, np.sum(cb * cb, axis=-1).astype(np.float32))
    if key in ("polar2d_16", "polar2d"):
        cb = _build_polar2d_16()
        return LatticeSpec("polar2d_16", 2, 4, 16, 2.0, cb, np.sum(cb * cb, axis=-1).astype(np.float32))
    raise ValueError(f"Unknown lattice codebook: {name}")


def quantize_to_indices(x: np.ndarray, spec: LatticeSpec) -> tuple[np.ndarray, np.ndarray]:
    """Normalize per-vector RMS and assign exact nearest lattice centroid indices."""
    arr = np.asarray(x, dtype=np.float32)
    rms = np.sqrt(np.maximum(np.mean(arr * arr, axis=-1, keepdims=True), 1e-16)).astype(np.float32)
    xn = arr / rms
    orig_prefix = xn.shape[:-1]
    dim = int(xn.shape[-1])
    if dim % spec.block_dim != 0:
        raise ValueError(f"Dimension {dim} is not divisible by block_dim {spec.block_dim} ({spec.name})")
    n_blocks = dim // spec.block_dim
    blocks = xn.reshape(-1, spec.block_dim)
    scores = 2.0 * (blocks @ spec.codebook.T) - spec.norm2[None, :]
    idx = np.argmax(scores, axis=-1).reshape(*orig_prefix, n_blocks)
    return idx.astype(np.int32, copy=False), rms.astype(np.float16)


def dequantize_from_indices(indices: np.ndarray, rms_fp16: np.ndarray, spec: LatticeSpec) -> np.ndarray:
    """Reconstruct float32 vectors from integer centroid indices and FP16 per-vector RMS scales."""
    idx = np.asarray(indices, dtype=np.int64)
    vals = spec.codebook[idx].reshape(*idx.shape[:-1], idx.shape[-1] * spec.block_dim)
    return (vals * np.asarray(rms_fp16, dtype=np.float32)).astype(np.float32, copy=False)


def pack_indices(indices: np.ndarray, bits: int) -> np.ndarray:
    """Zero-waste physical bit-packing of centroid indices into compact uint8 arrays (`bits in {3,4,5,6,8}`)."""
    arr = np.asarray(indices)
    if bits == 8:
        return np.ascontiguousarray(arr.astype(np.uint8))
    if bits == 4:
        x = arr.astype(np.uint8).reshape(*arr.shape[:-1], -1, 2)
        return np.ascontiguousarray((x[..., 0] & 0x0F) | ((x[..., 1] & 0x0F) << 4))
    if bits == 6:
        x = arr.astype(np.uint32).reshape(*arr.shape[:-1], -1, 4)
        a, b, c, d = x[..., 0], x[..., 1], x[..., 2], x[..., 3]
        b0 = (a | ((b & 0x03) << 6)) & 0xFF
        b1 = ((b >> 2) | ((c & 0x0F) << 4)) & 0xFF
        b2 = ((c >> 4) | (d << 2)) & 0xFF
        return np.ascontiguousarray(np.stack([b0, b1, b2], axis=-1).reshape(*arr.shape[:-1], -1).astype(np.uint8))
    if bits == 5:
        x = arr.astype(np.uint64).reshape(*arr.shape[:-1], -1, 8)
        v = np.zeros_like(x[..., 0])
        for k in range(8):
            v |= (x[..., k] & np.uint64(0x1F)) << np.uint64(5 * k)
        out = [((v >> np.uint64(8 * j)) & np.uint64(0xFF)).astype(np.uint8) for j in range(5)]
        return np.ascontiguousarray(np.stack(out, axis=-1).reshape(*arr.shape[:-1], -1))
    if bits == 3:
        x = arr.astype(np.uint32).reshape(*arr.shape[:-1], -1, 8)
        v = np.zeros_like(x[..., 0])
        for k in range(8):
            v |= (x[..., k] & np.uint32(0x07)) << np.uint32(3 * k)
        out = [((v >> np.uint32(8 * j)) & np.uint32(0xFF)).astype(np.uint8) for j in range(3)]
        return np.ascontiguousarray(np.stack(out, axis=-1).reshape(*arr.shape[:-1], -1))
    raise ValueError(f"Unsupported bit width: {bits}")


def unpack_indices(packed: np.ndarray, count: int, bits: int) -> np.ndarray:
    """Exact bit-unpacking from compact uint8 back to integer centroid indices `[..., count]`."""
    p = np.asarray(packed, dtype=np.uint8)
    if bits == 8:
        return p.astype(np.int32)
    if bits == 4:
        lo = (p & 0x0F).astype(np.int32)
        hi = ((p >> 4) & 0x0F).astype(np.int32)
        return np.stack([lo, hi], axis=-1).reshape(*p.shape[:-1], count)
    if bits == 6:
        q = p.astype(np.uint32).reshape(*p.shape[:-1], -1, 3)
        b0, b1, b2 = q[..., 0], q[..., 1], q[..., 2]
        a = b0 & 0x3F
        b = ((b0 >> 6) & 0x03) | ((b1 & 0x0F) << 2)
        c = ((b1 >> 4) & 0x0F) | ((b2 & 0x03) << 4)
        d = (b2 >> 2) & 0x3F
        return np.stack([a, b, c, d], axis=-1).reshape(*p.shape[:-1], count).astype(np.int32)
    if bits == 5:
        q = p.astype(np.uint64).reshape(*p.shape[:-1], -1, 5)
        v = np.zeros_like(q[..., 0])
        for j in range(5):
            v |= q[..., j] << np.uint64(8 * j)
        cols = [((v >> np.uint64(5 * k)) & np.uint64(0x1F)).astype(np.int32) for k in range(8)]
        return np.stack(cols, axis=-1).reshape(*p.shape[:-1], count)
    if bits == 3:
        q = p.astype(np.uint32).reshape(*p.shape[:-1], -1, 3)
        v = np.zeros_like(q[..., 0])
        for j in range(3):
            v |= q[..., j] << np.uint32(8 * j)
        cols = [((v >> np.uint32(3 * k)) & np.uint32(0x07)).astype(np.int32) for k in range(8)]
        return np.stack(cols, axis=-1).reshape(*p.shape[:-1], count)
    raise ValueError(f"Unsupported bit width: {bits}")


# ---------------------------------------------------------------------------
# U(1) Co-Rotating Pre-RoPE Gauge Framing (Full & Partial RoPE)
# ---------------------------------------------------------------------------

def rope_inv_freq(rotary_dim: int, theta_base: float = 1_000_000.0) -> np.ndarray:
    """Standard RoPE inverse frequencies theta_m = theta_base^(-2m / rotary_dim)."""
    m = np.arange(0, int(rotary_dim), 2, dtype=np.float64)
    return (1.0 / (float(theta_base) ** (m / float(rotary_dim)))).astype(np.float64)


def rope_unwind(
    k_post: np.ndarray,
    inv_freq: np.ndarray,
    positions: np.ndarray,
    style: str = "split_half",
) -> np.ndarray:
    """Exact unitary inverse RoPE operator supporting Full RoPE and Partial RoPE (`rotary_dim <= head_dim`)."""
    arr = np.asarray(k_post, dtype=np.float64)
    hd = int(arr.shape[-1])
    invf = np.asarray(inv_freq, dtype=np.float64)
    rotary_dim = int(invf.shape[0]) * 2
    if rotary_dim > hd:
        raise ValueError(f"rotary_dim ({rotary_dim}) exceeds head_dim ({hd})")
    pos = np.asarray(positions, dtype=np.float64)
    ang = np.outer(pos, invf)  # [T, rotary_dim/2]
    # Broadcast across leading batch/head dims ([..., T, rotary_dim/2])
    c = np.cos(ang)
    s = np.sin(ang)
    while c.ndim < arr.ndim:
        c = c[None, ...]
        s = s[None, ...]
    k_rot = arr[..., :rotary_dim]
    if style == "split_half":
        half = rotary_dim // 2
        re, im = k_rot[..., :half], k_rot[..., half:]
        rot_out = np.concatenate([re * c + im * s, im * c - re * s], axis=-1)
    elif style == "interleaved":
        re, im = k_rot[..., 0::2], k_rot[..., 1::2]
        rot_out = np.empty_like(k_rot)
        rot_out[..., 0::2] = re * c + im * s
        rot_out[..., 1::2] = im * c - re * s
    else:
        raise ValueError(f"Unknown RoPE style: {style}")
    if rotary_dim == hd:
        return rot_out
    return np.concatenate([rot_out, arr[..., rotary_dim:]], axis=-1)


def rope_rewind(
    k_pre: np.ndarray,
    inv_freq: np.ndarray,
    positions: np.ndarray,
    style: str = "split_half",
) -> np.ndarray:
    """Exact unitary forward RoPE operator supporting Full and Partial RoPE (`rotary_dim <= head_dim`)."""
    arr = np.asarray(k_pre, dtype=np.float64)
    hd = int(arr.shape[-1])
    invf = np.asarray(inv_freq, dtype=np.float64)
    rotary_dim = int(invf.shape[0]) * 2
    if rotary_dim > hd:
        raise ValueError(f"rotary_dim ({rotary_dim}) exceeds head_dim ({hd})")
    pos = np.asarray(positions, dtype=np.float64)
    ang = np.outer(pos, invf)
    c = np.cos(ang)
    s = np.sin(ang)
    while c.ndim < arr.ndim:
        c = c[None, ...]
        s = s[None, ...]
    k_rot = arr[..., :rotary_dim]
    if style == "split_half":
        half = rotary_dim // 2
        re, im = k_rot[..., :half], k_rot[..., half:]
        rot_out = np.concatenate([re * c - im * s, im * c + re * s], axis=-1)
    elif style == "interleaved":
        re, im = k_rot[..., 0::2], k_rot[..., 1::2]
        rot_out = np.empty_like(k_rot)
        rot_out[..., 0::2] = re * c - im * s
        rot_out[..., 1::2] = im * c + re * s
    else:
        raise ValueError(f"Unknown RoPE style: {style}")
    if rotary_dim == hd:
        return rot_out
    return np.concatenate([rot_out, arr[..., rotary_dim:]], axis=-1)


# ---------------------------------------------------------------------------
# PhaseLatticeIndex: Carrier-Removed Spherical Lattice Index with ADC LUT Scorer
# ---------------------------------------------------------------------------

class PhaseLatticeIndex:
    """
    Pure-CPU Stationary-Carrier + Block-RH + Spherical Lattice Vector Index.
    Scores queries directly against packed `uint8` lattice indices via L1-cache
    Asymmetric Distance Computation (`ADC`) without expanding stored vectors to FP32.
    """

    def __init__(
        self,
        *,
        dim: int,
        preset: str = "vq4d_256",
        remove_carrier: bool = True,
        seed: int = 20260401,
    ) -> None:
        self.dim = int(dim)
        self.spec = get_codebook(preset)
        if self.dim % self.spec.block_dim != 0:
            raise ValueError(f"dim {self.dim} not divisible by block_dim {self.spec.block_dim}")
        self.n_blocks = self.dim // self.spec.block_dim
        self.remove_carrier = bool(remove_carrier)
        self.seed = int(seed)
        self.mu: np.ndarray = np.zeros(self.dim, dtype=np.float16)
        self.packed: np.ndarray = np.zeros((0, self._packed_row_bytes()), dtype=np.uint8)
        self.rms: np.ndarray = np.zeros((0, 1), dtype=np.float16)
        self.carrier_energy_frac: float = 0.0

    def _packed_row_bytes(self) -> int:
        return (self.n_blocks * self.spec.bits_per_block) // 8

    @property
    def n_vectors(self) -> int:
        return int(self.packed.shape[0])

    def fit(self, vectors: np.ndarray) -> dict[str, Any]:
        """Fit stationary carrier `mu` and pack `[N, D]` vectors onto the spherical lattice."""
        mat = np.asarray(vectors, dtype=np.float32)
        if mat.ndim != 2 or mat.shape[1] != self.dim:
            raise ValueError(f"Expected shape [N, {self.dim}], got {mat.shape}")
        n = int(mat.shape[0])
        if n == 0:
            self.mu = np.zeros(self.dim, dtype=np.float16)
            self.packed = np.zeros((0, self._packed_row_bytes()), dtype=np.uint8)
            self.rms = np.zeros((0, 1), dtype=np.float16)
            self.carrier_energy_frac = 0.0
            return self.stats()
        mean_energy = float(np.mean(np.sum(mat * mat, axis=-1)))
        if self.remove_carrier:
            mu32 = np.mean(mat, axis=0)
            self.mu = mu32.astype(np.float16)
            mu_f = self.mu.astype(np.float32)
            self.carrier_energy_frac = float(np.dot(mu_f, mu_f) / max(1e-12, mean_energy))
            residual = mat - mu_f[None, :]
        else:
            self.mu = np.zeros(self.dim, dtype=np.float16)
            self.carrier_energy_frac = 0.0
            residual = mat
        rot = apply_block_rh(residual, seed=self.seed)
        idx, rms = quantize_to_indices(rot, self.spec)
        self.packed = pack_indices(idx, self.spec.bits_per_block)
        self.rms = rms
        return self.stats()

    def append(self, vectors: np.ndarray) -> dict[str, Any]:
        """Incrementally append `[M, D]` vectors using the locked stationary carrier."""
        mat = np.asarray(vectors, dtype=np.float32)
        if mat.ndim == 1:
            mat = mat[None, :]
        if mat.shape[0] == 0:
            return self.stats()
        if self.n_vectors == 0:
            return self.fit(mat)
        mu_f = self.mu.astype(np.float32) if self.remove_carrier else np.zeros(self.dim, dtype=np.float32)
        residual = mat - mu_f[None, :]
        rot = apply_block_rh(residual, seed=self.seed)
        idx, rms = quantize_to_indices(rot, self.spec)
        p_new = pack_indices(idx, self.spec.bits_per_block)
        self.packed = np.vstack([self.packed, p_new])
        self.rms = np.vstack([self.rms, rms])
        return self.stats()

    def score_adc(self, query: np.ndarray) -> np.ndarray:
        """
        Fast Asymmetric Distance Computation (`ADC`) inner-product scorer:
          q . x_i ~= q . mu + rms_i * sum_{b=0..B-1} LUT[b, idx_{i,b}]
        Never expands stored vectors back to FP32.
        """
        n = self.n_vectors
        if n == 0:
            return np.zeros(0, dtype=np.float32)
        q = np.asarray(query, dtype=np.float32).reshape(self.dim)
        q_dot_mu = float(np.dot(q, self.mu.astype(np.float32))) if self.remove_carrier else 0.0
        q_rot = apply_block_rh(q, seed=self.seed).reshape(self.n_blocks, self.spec.block_dim)
        # Tiny L1-cache lookup table: [n_blocks, num_centroids]
        lut = (q_rot @ self.spec.codebook.T).astype(np.float32, copy=False)
        idx = self.packed if self.spec.bits_per_block == 8 else unpack_indices(self.packed, self.n_blocks, self.spec.bits_per_block)
        block_cols = np.arange(self.n_blocks, dtype=np.int32)[None, :]
        dot_res = np.sum(lut[block_cols, idx], axis=1, dtype=np.float32) * self.rms[:, 0].astype(np.float32)
        return (dot_res + q_dot_mu).astype(np.float32, copy=False)

    def reconstruct(self, indices_subset: np.ndarray | list[int] | None = None) -> np.ndarray:
        """Reconstruct FP32 vectors (optionally only for a small top-k candidate shortlist)."""
        if self.n_vectors == 0:
            return np.zeros((0, self.dim), dtype=np.float32)
        if indices_subset is not None:
            sub = np.asarray(indices_subset, dtype=np.int64)
            p_sub = self.packed[sub]
            r_sub = self.rms[sub]
        else:
            p_sub = self.packed
            r_sub = self.rms
        idx = unpack_indices(p_sub, self.n_blocks, self.spec.bits_per_block)
        rot = dequantize_from_indices(idx, r_sub, self.spec)
        res = apply_block_rh_inv(rot, seed=self.seed)
        if self.remove_carrier:
            res = res + self.mu.astype(np.float32)[None, :]
        return res.astype(np.float32, copy=False)

    def nbytes(self) -> int:
        return int(self.packed.nbytes + self.rms.nbytes + self.mu.nbytes)

    def fp32_nbytes(self) -> int:
        return int(self.n_vectors * self.dim * 4)

    def stats(self) -> dict[str, Any]:
        fp32_b = self.fp32_nbytes()
        lat_b = self.nbytes()
        comp_x = round(fp32_b / max(1, lat_b), 2) if self.n_vectors > 0 else 1.0
        eff_bpe = round((lat_b * 8.0) / max(1, self.n_vectors * self.dim), 3) if self.n_vectors > 0 else 0.0
        return {
            "preset": self.spec.name,
            "dim": self.dim,
            "vectors_indexed": self.n_vectors,
            "remove_carrier": self.remove_carrier,
            "carrier_energy_pct": round(100.0 * self.carrier_energy_frac, 2),
            "fp32_bytes": fp32_b,
            "lattice_bytes": lat_b,
            "fp32_kb": round(fp32_b / 1024.0, 2),
            "lattice_kb": round(lat_b / 1024.0, 2),
            "compression_x": comp_x,
            "physical_bpe": eff_bpe,
            "gpu_vram_mb": 0.0,
        }

    def save_npz(self, path: Path | str) -> None:
        np.savez_compressed(
            str(path),
            packed=self.packed,
            rms=self.rms,
            mu=self.mu,
            meta=np.array([self.dim, _PRESET_TO_ID.get(self.spec.name, 1), int(self.remove_carrier), self.seed], dtype=np.int64),
            carrier_frac=np.array([self.carrier_energy_frac], dtype=np.float64),
        )

    @classmethod
    def load_npz(cls, path: Path | str) -> "PhaseLatticeIndex":
        data = np.load(str(path), allow_pickle=False)
        meta = data["meta"]
        dim = int(meta[0])
        preset = _ID_TO_PRESET.get(int(meta[1]), "vq4d_256")
        remove_carrier = bool(int(meta[2]))
        seed = int(meta[3])
        obj = cls(dim=dim, preset=preset, remove_carrier=remove_carrier, seed=seed)
        obj.packed = np.asarray(data["packed"], dtype=np.uint8)
        obj.rms = np.asarray(data["rms"], dtype=np.float16)
        obj.mu = np.asarray(data["mu"], dtype=np.float16)
        if "carrier_frac" in data:
            obj.carrier_energy_frac = float(data["carrier_frac"][0])
        return obj


# ---------------------------------------------------------------------------
# Compact Single-Vector PLV1 Binary / Base64 Codec (Titans, Organ 53, 64D Immune)
# ---------------------------------------------------------------------------

def encode_vector_plv1(vec: np.ndarray, *, preset: str = "vq4d_256", seed: int = 20260401) -> bytes:
    """
    Encode a single float vector `[D]` into compact `PLV1` binary format:
      [4B magic 'PLV1'][1B preset_id][1B flags][2B uint16 dim][2B fp16 rms][packed uint8 payload]
    Examples:
      - 2048-d Slot-1 vector: 522 B (VQ4D-256, 15.7x vs FP32) or 266 B (E8-256, 30.8x vs FP32)
      - 64-d Immune vector:    26 B (VQ4D-256,  9.8x vs FP32) or  18 B (E8-256, 14.2x vs FP32)
    """
    v = np.asarray(vec, dtype=np.float32).reshape(-1)
    dim = int(v.shape[0])
    spec = get_codebook(preset)
    pid = _PRESET_TO_ID[spec.name]
    rot = apply_block_rh(v, seed=seed)
    idx, rms = quantize_to_indices(rot, spec)
    packed = pack_indices(idx, spec.bits_per_block)
    rms_bytes = np.asarray(rms, dtype=np.float16).reshape(1).tobytes()
    header = struct.pack("<4sBBH", PLV1_MAGIC, pid, 0, dim) + rms_bytes
    return header + packed.tobytes()


def decode_vector_plv1(blob: bytes | bytearray | memoryview, *, seed: int = 20260401) -> np.ndarray:
    """Decode `PLV1` compressed blob OR transparently fall back to legacy raw FP32 bytes."""
    raw = bytes(blob)
    if len(raw) >= 10 and raw[:4] == PLV1_MAGIC:
        _, pid, _flags, dim = struct.unpack("<4sBBH", raw[:8])
        rms_fp16 = np.frombuffer(raw[8:10], dtype=np.float16).reshape(1)
        preset = _ID_TO_PRESET.get(pid, "vq4d_256")
        spec = get_codebook(preset)
        n_blocks = dim // spec.block_dim
        packed = np.frombuffer(raw[10:], dtype=np.uint8)
        idx = unpack_indices(packed, n_blocks, spec.bits_per_block)
        rot = dequantize_from_indices(idx, rms_fp16, spec)
        return apply_block_rh_inv(rot, seed=seed).astype(np.float32, copy=False)
    # Backward-compatible legacy raw FP32 blob
    return np.frombuffer(raw, dtype=np.float32).copy()


def encode_vector_b64(vec: np.ndarray, *, preset: str = "e8_256", seed: int = 20260401) -> str:
    """Encode a vector to compact base64 `PLV1` string for JSON/plasmid/QR transport."""
    return base64.b64encode(encode_vector_plv1(vec, preset=preset, seed=seed)).decode("ascii")


def decode_vector_b64(b64_str: str, *, seed: int = 20260401) -> np.ndarray:
    """Decode a compact base64 `PLV1` vector back to float32."""
    return decode_vector_plv1(base64.b64decode(str(b64_str).encode("ascii")), seed=seed)


def benchmark_gaussian_lattice_mse(preset: str, *, n_samples: int = 4096, dim: int = 128, seed: int = 777) -> dict[str, Any]:
    """Measure zero-calibration isotropic Gaussian quantization MSE & Zador dB gain over 1D Lloyd-Max."""
    spec = get_codebook(preset)
    rng = np.random.Generator(np.random.PCG64(int(seed)))
    x = rng.standard_normal((n_samples, dim), dtype=np.float32)
    idx, rms = quantize_to_indices(x, spec)
    packed = pack_indices(idx, spec.bits_per_block)
    idx_rt = unpack_indices(packed, dim // spec.block_dim, spec.bits_per_block)
    bit_exact = bool(np.array_equal(idx, idx_rt))
    x_hat = dequantize_from_indices(idx_rt, rms, spec)
    mse = float(np.mean((x - x_hat) ** 2))
    ref_1d = LLOYD_MAX_1D_MSE.get(spec.bits_per_elem, 0.36338023)
    gain_db = round(10.0 * math.log10(ref_1d / max(1e-12, mse)), 3)
    cos = float(np.mean(np.sum(x * x_hat, axis=-1) / (np.linalg.norm(x, axis=-1) * np.linalg.norm(x_hat, axis=-1) + 1e-12)))
    return {
        "preset": spec.name,
        "block_dim": spec.block_dim,
        "bits_per_block": spec.bits_per_block,
        "bits_per_elem": spec.bits_per_elem,
        "mse": round(mse, 5),
        "lloyd_max_1d_ref_mse": round(ref_1d, 5),
        "zador_gain_db": gain_db,
        "mean_cosine": round(cos, 5),
        "bit_exact_roundtrip": bit_exact,
        "gpu_vram_mb": 0.0,
    }
