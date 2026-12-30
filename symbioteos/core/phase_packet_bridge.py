"""
SymbioteOS v99.0 Core Module: Shared-Hippocampus PHPKT001 Binary Crystal Bridge
================================================================================
Pure-CPU (0.0 MB GPU VRAM), NumPy + stdlib ONLY (zero torch, zero pickle)
cryptographic codec, inspector, and KV-invariance verifier bit-for-bit
compatible with `PhaseAttn v4.0.0` `.phasepkt` (`PACKET_MAGIC = b"PHPKT001"`).

Core Guarantees:
  1. Zero-Pickle Binary Safety: Strictly validates magic header, bounded JSON
     manifest length (<= 8 MB), non-negative tensor offsets inside payload
     bounds, and exact SHA-256 payload digest before trusting any crystal.
  2. Cross-Backend Interoperability: Reads real `.phasepkt` files exported by
     `phase-attn` / `PhaseQwen4-35B-A3B` AND packs pure-NumPy hippocampal
     crystals (e.g., Organ 117 lattice states or Titans memory snapshots) in
     identical `PHPKT001` wire format.
  3. Base-Hippocampus / Cortical-Adapter KV-Invariance Audit:
     Verifies `||K_A - K_B|| = 0` and `||V_A - V_B|| = 0` for KV-Invariant
     Q/O/MLP specialist LoRAs (`0.0` drift, `0` re-prefill handoff), while
     catching KV-mutating adapters that shear the Value/Key coordinate frame.

Strictly 0.0 MB GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import os
import struct
import time
import zlib
from pathlib import Path
from typing import Any

import numpy as np

PACKET_MAGIC = b"PHPKT001"
PACKET_MAGIC_V5 = b"PHPKT535"
CIDX_MAGIC_U32 = 0x43494458
DELTANET_S_BYTES = 32 * 128 * 128 * 4  # 2,097,152 B per F32 DeltaNet layer cell
MAX_HEADER_BYTES = 8 * 1024 * 1024

_DTYPE_BYTES: dict[str, int] = {
    "uint8": 1,
    "int8": 1,
    "float16": 2,
    "bfloat16": 2,
    "uint16": 2,
    "int16": 2,
    "float32": 4,
    "int32": 4,
    "float64": 8,
    "int64": 8,
}

_NP_TO_TAG: dict[str, str] = {
    "uint8": "uint8",
    "int32": "int32",
    "float16": "float16",
    "float32": "float32",
    "uint16": "bfloat16",
}


def default_crystal_dir() -> Path:
    """Return local SymbioteOS directory for sealed PHPKT001 Hippocampal Crystals."""
    env_dir = os.environ.get("SYMBIOTE_CRYSTAL_DIR", "").strip()
    if env_dir:
        return Path(env_dir).resolve()
    base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".symbioteos")))
    return (base / "SymbioteOS" / "crystals").resolve()


def _array_to_wire_bytes(arr: np.ndarray, *, force_tag: str = "") -> tuple[str, list[int], bytes]:
    a = np.ascontiguousarray(arr)
    tag = force_tag or _NP_TO_TAG.get(str(a.dtype), "")
    if tag == "uint8":
        raw = a.astype("u1", copy=False).tobytes()
    elif tag == "float16":
        raw = a.astype("<f2", copy=False).tobytes()
    elif tag == "float32":
        raw = a.astype("<f4", copy=False).tobytes()
    elif tag == "int32":
        raw = a.astype("<i4", copy=False).tobytes()
    elif tag == "bfloat16":
        # Store IEEE bf16 payload as little-endian uint16 words (compatible with PyTorch view(uint16))
        if a.dtype == np.uint16:
            raw = a.astype("<u2", copy=False).tobytes()
        else:
            u32 = a.astype("<f4", copy=False).view("<u4")
            raw = (u32 >> 16).astype("<u2").tobytes()
    else:
        tag = "float32"
        raw = a.astype("<f4", copy=False).tobytes()
    return tag, [int(d) for d in a.shape], raw


def _wire_bytes_to_array(tag: str, shape: list[int], buf: memoryview) -> np.ndarray:
    if tag == "uint8":
        return np.frombuffer(buf, dtype="u1").copy().reshape(shape)
    if tag == "float16":
        return np.frombuffer(buf, dtype="<f2").copy().reshape(shape)
    if tag == "float32":
        return np.frombuffer(buf, dtype="<f4").copy().reshape(shape)
    if tag == "int32":
        return np.frombuffer(buf, dtype="<i4").copy().reshape(shape)
    if tag == "bfloat16":
        u16 = np.frombuffer(buf, dtype="<u2").copy().reshape(shape)
        u32 = u16.astype("<u4") << 16
        return u32.view("<f4")
    raise ValueError(f"Unsupported PhasePacket dtype tag: {tag!r}")


def pack_numpy_phase_packet(
    path: str | Path,
    *,
    tensors: dict[str, np.ndarray],
    config: dict[str, Any] | None = None,
    num_layers: int = 10,
    seq_len: int = 4096,
    layers_meta: list[dict[str, Any]] | None = None,
    metadata: dict[str, Any] | None = None,
    bf16_equiv_bytes: int = 0,
    dtype_overrides: dict[str, str] | None = None,
) -> dict[str, Any]:
    """
    Write a valid zero-pickle SHA-256 `PHPKT001` binary crystal strictly from
    NumPy arrays (0.0 MB GPU VRAM, bit-compatible with PhaseAttn v4.0.0).
    """
    t0 = time.perf_counter()
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ov = dtype_overrides or {}

    blob = bytearray()
    manifest: list[dict[str, Any]] = []
    for name in sorted(tensors.keys()):
        arr = tensors[name]
        if arr is None:
            continue
        tag, shape, raw = _array_to_wire_bytes(np.asarray(arr), force_tag=str(ov.get(name, "")))
        off = len(blob)
        blob.extend(raw)
        manifest.append({
            "name": str(name),
            "dtype": tag,
            "shape": shape,
            "offset": off,
            "nbytes": len(raw),
        })

    payload_sha256 = hashlib.sha256(blob).hexdigest()
    cfg = dict(config or {
        "preset": "phase-1.5bit-asym",
        "key_codebook": "vq4d_256",
        "value_codebook": "e8_256",
        "sink_tokens": 4,
        "recent_window": 32,
        "rope_style": "partial_rope_64_192",
        "waterfill_alpha": 0.25,
    })
    meta_out = dict(metadata or {})
    meta_out.setdefault("producer", "SymbioteOS v99.0 Shared-Hippocampus Bridge")
    meta_out.setdefault("created_ts", round(time.time(), 3))
    if bf16_equiv_bytes > 0:
        meta_out["bf16_equiv_bytes"] = int(bf16_equiv_bytes)

    header = {
        "format": "phasepkt.v1",
        "config": cfg,
        "num_layers": int(num_layers),
        "seq_len": int(seq_len),
        "layers": list(layers_meta or [{"seq_len": int(seq_len), "dtype": "bfloat16", "has_gauge": True, "blocks": []} for _ in range(int(num_layers))]),
        "manifest": manifest,
        "payload_sha256": payload_sha256,
        "metadata": meta_out,
    }
    header_bytes = json.dumps(header, sort_keys=True, separators=(",", ":")).encode("utf-8")

    with open(out_path, "wb") as f:
        f.write(PACKET_MAGIC)
        f.write(struct.pack("<I", len(header_bytes)))
        f.write(header_bytes)
        f.write(blob)

    file_bytes = int(out_path.stat().st_size)
    wire_cut = round(float(bf16_equiv_bytes) / max(1, file_bytes), 3) if bf16_equiv_bytes > 0 else 1.0
    return {
        "ok": True,
        "format": "phasepkt.v1",
        "magic": PACKET_MAGIC.decode("ascii"),
        "path": str(out_path),
        "filename": out_path.name,
        "file_bytes": file_bytes,
        "bf16_equiv_bytes": int(bf16_equiv_bytes),
        "wire_compression_ratio": wire_cut,
        "num_layers": int(num_layers),
        "seq_len": int(seq_len),
        "tensor_count": len(manifest),
        "payload_sha256": payload_sha256,
        "payload_sha16": payload_sha256[:16],
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "gpu_vram_mb": 0.0,
    }


def _quant_q8_block32(f32_bytes: bytes) -> bytes:
    arr = np.frombuffer(f32_bytes, dtype=np.float32).reshape(-1, 32)
    scales = (np.max(np.abs(arr), axis=-1, keepdims=True) / 127.0).astype(np.float16)
    sc_f32 = scales.astype(np.float32)
    safe = np.where(sc_f32 > 1e-12, sc_f32, 1.0)
    q = np.clip(np.round(arr / safe), -127, 127).astype(np.int8)
    return scales.tobytes() + q.tobytes()


def _dequant_q8_block32(qbytes: bytes, n_floats: int) -> bytes:
    n_blk = n_floats // 32
    sc_bytes = n_blk * 2
    scales = np.frombuffer(qbytes[:sc_bytes], dtype=np.float16).astype(np.float32).reshape(n_blk, 1)
    q = np.frombuffer(qbytes[sc_bytes : sc_bytes + n_floats], dtype=np.int8).astype(np.float32).reshape(n_blk, 32)
    return (q * scales).astype(np.float32).tobytes()


def find_deltanet_s_blocks(raw: bytes, *, block_bytes: int = DELTANET_S_BYTES) -> list[int]:
    """Locate exact (type=0 [F32], s_size_row=block_bytes) DeltaNet s_l tensor blocks in a hybrid slot."""
    pat = struct.pack("<iQ", 0, int(block_bytes))
    cidx_pos = raw.rfind(struct.pack("<I", CIDX_MAGIC_U32))
    limit = cidx_pos if cidx_pos > 0 else len(raw)
    blocks: list[int] = []
    pos = 0
    while True:
        idx = raw.find(pat, pos, limit)
        if idx < 0:
            break
        data_off = idx + 12
        next_idx = raw.find(pat, data_off, limit)
        span = (next_idx if next_idx > 0 else limit) - data_off
        n_cells = span // int(block_bytes)
        if 1 <= n_cells <= 4:
            for c in range(n_cells):
                off = data_off + c * int(block_bytes)
                arr = np.frombuffer(raw[off : off + int(block_bytes)], dtype=np.float32)
                if np.isfinite(arr).all():
                    blocks.append(off)
            pos = data_off + n_cells * int(block_bytes)
        else:
            pos = idx + 4
    return blocks


def pack_phase_packet_v5_bytes(
    raw_slot_bytes: bytes,
    path: str | Path,
    *,
    meta: dict[str, Any] | None = None,
    dn_mode: str = "q8_0",
    block_bytes: int = DELTANET_S_BYTES,
) -> dict[str, Any]:
    """
    Pack a native PhaseQwen4 Engine v6.0 `.phasepkt` v5 (`PHPKT535`) crystal
    with Compact QSA `CIDX` + `Q8_0`/`FP16` Gated DeltaNet compression and SHA-256
    integrity lock (strictly pure CPU, 0.0 MB GPU VRAM, zero pickle).
    """
    t0 = time.perf_counter()
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    raw = bytes(raw_slot_bytes)
    mode = str(dn_mode or "q8_0").strip().lower()
    if mode not in ("q8_0", "fp16", "raw"):
        mode = "q8_0"

    blocks = find_deltanet_s_blocks(raw, block_bytes=int(block_bytes))
    base_parts: list[bytes] = []
    dn_parts: list[bytes] = []
    cursor = 0
    for off in blocks:
        base_parts.append(raw[cursor:off])
        blk = raw[off : off + int(block_bytes)]
        if mode == "q8_0":
            dn_parts.append(_quant_q8_block32(blk))
        elif mode == "fp16":
            dn_parts.append(np.frombuffer(blk, dtype=np.float32).astype(np.float16).tobytes())
        else:
            dn_parts.append(blk)
        cursor = off + int(block_bytes)
    base_parts.append(raw[cursor:])

    base_comp = zlib.compress(b"".join(base_parts), level=3)
    dn_comp = zlib.compress(b"".join(dn_parts), level=3)
    full_meta = {
        **(meta or {}),
        "format": "phasepkt.v5",
        "dn_mode": mode,
        "raw_len": len(raw),
        "cidx_present": bool(raw.rfind(struct.pack("<I", CIDX_MAGIC_U32)) >= 0),
        "dn_block_offsets": blocks,
        "dn_block_bytes": int(block_bytes),
        "dn_encoded_item_bytes": len(dn_parts[0]) if dn_parts else 0,
    }
    meta_bytes = json.dumps(full_meta, sort_keys=True).encode("utf-8")
    digest = hashlib.sha256(meta_bytes + base_comp + dn_comp).digest()

    with open(out_path, "wb") as f:
        f.write(PACKET_MAGIC_V5)
        f.write(struct.pack("<III", len(meta_bytes), len(base_comp), len(dn_comp)))
        f.write(digest)
        f.write(meta_bytes)
        f.write(base_comp)
        f.write(dn_comp)

    file_bytes = int(out_path.stat().st_size)
    return {
        "ok": True,
        "format": "phasepkt.v5",
        "magic": PACKET_MAGIC_V5.decode("ascii"),
        "path": str(out_path),
        "filename": out_path.name,
        "dn_mode": mode,
        "cidx_present": bool(full_meta["cidx_present"]),
        "n_deltanet_blocks": len(blocks),
        "raw_slot_bytes": len(raw),
        "file_bytes": file_bytes,
        "wire_compression_ratio": round(len(raw) / max(1, file_bytes), 3),
        "payload_sha256": digest.hex(),
        "payload_sha16": digest.hex()[:16],
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "gpu_vram_mb": 0.0,
    }


def _inspect_phase_packet_v5(p: Path, raw: bytes, *, verify_sha256: bool = True, reconstruct: bool = False) -> dict[str, Any]:
    t0 = time.perf_counter()
    if len(raw) < 52:
        return {"ok": False, "error": "truncated_v5_header", "magic": "PHPKT535", "filename": p.name, "gpu_vram_mb": 0.0}
    mlen, blen, dlen = struct.unpack_from("<III", raw, 8)
    if mlen <= 0 or mlen > MAX_HEADER_BYTES or (52 + mlen + blen + dlen) != len(raw):
        return {"ok": False, "error": "invalid_or_truncated_v5_bounds", "magic": "PHPKT535", "filename": p.name, "gpu_vram_mb": 0.0}
    expected = raw[20:52]
    meta_bytes = raw[52 : 52 + mlen]
    base_comp = raw[52 + mlen : 52 + mlen + blen]
    dn_comp = raw[52 + mlen + blen : 52 + mlen + blen + dlen]
    actual = hashlib.sha256(meta_bytes + base_comp + dn_comp).digest()
    sha_ok = bool(actual == expected)
    try:
        meta = json.loads(meta_bytes.decode("utf-8"))
    except Exception as exc:
        return {"ok": False, "error": f"malformed_v5_meta_json:{type(exc).__name__}", "magic": "PHPKT535", "filename": p.name, "gpu_vram_mb": 0.0}

    offsets = meta.get("dn_block_offsets") if isinstance(meta.get("dn_block_offsets"), list) else []
    raw_len = int(meta.get("raw_len") or 0)
    blk_sz = int(meta.get("dn_block_bytes") or DELTANET_S_BYTES)
    enc_sz = int(meta.get("dn_encoded_item_bytes") or 0)
    dn_mode = str(meta.get("dn_mode") or "q8_0")
    bounds_ok = bool(raw_len >= 0 and blk_sz > 0 and all(isinstance(o, int) and 0 <= o <= raw_len for o in offsets))
    valid = bool(bounds_ok and (sha_ok or not verify_sha256))

    reconstructed_bytes: bytes | None = None
    if valid and reconstruct:
        base_raw = zlib.decompress(base_comp)
        dn_raw = zlib.decompress(dn_comp)
        n_floats = blk_sz // 4
        out_buf = bytearray()
        bcur = 0
        raw_cursor = 0
        for i, off in enumerate(offsets):
            seg_len = off - raw_cursor
            out_buf.extend(base_raw[bcur : bcur + seg_len])
            bcur += seg_len
            item = dn_raw[i * enc_sz : (i + 1) * enc_sz]
            if dn_mode == "q8_0":
                out_buf.extend(_dequant_q8_block32(item, n_floats))
            elif dn_mode == "fp16":
                out_buf.extend(np.frombuffer(item, dtype=np.float16).astype(np.float32).tobytes())
            else:
                out_buf.extend(item)
            raw_cursor = off + blk_sz
        out_buf.extend(base_raw[bcur:])
        if len(out_buf) != raw_len:
            valid = False
            bounds_ok = False
        else:
            reconstructed_bytes = bytes(out_buf)

    out: dict[str, Any] = {
        "ok": valid,
        "format": "phasepkt.v5",
        "magic": PACKET_MAGIC_V5.decode("ascii"),
        "filename": p.name,
        "file_bytes": len(raw),
        "raw_slot_bytes": raw_len,
        "base_comp_bytes": blen,
        "dn_comp_bytes": dlen,
        "dn_mode": dn_mode,
        "cidx_present": bool(meta.get("cidx_present", True)),
        "n_deltanet_blocks": len(offsets),
        "num_layers": int(meta.get("num_layers") or 40),
        "seq_len": int(meta.get("n_tokens") or meta.get("seq_len") or 0),
        "metadata": meta,
        "claimed_sha256": expected.hex(),
        "actual_sha256": actual.hex(),
        "payload_sha16": actual.hex()[:16],
        "sha256_verified": sha_ok,
        "bounds_verified": bounds_ok,
        "tamper_detected": bool(verify_sha256 and (not sha_ok)),
        "wire_compression_ratio": round(raw_len / max(1, len(raw)), 3) if raw_len > 0 else None,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "gpu_vram_mb": 0.0,
    }
    if not valid:
        out["error"] = "sha256_mismatch_tamper_detected" if (verify_sha256 and not sha_ok) else "v5_manifest_bounds_invalid"
    if reconstruct and valid and reconstructed_bytes is not None:
        out["reconstructed_bytes"] = reconstructed_bytes
    return out


def inspect_phase_packet(
    path: str | Path,
    *,
    verify_sha256: bool = True,
    load_tensors: bool = False,
) -> dict[str, Any]:
    """
    Safely inspect and cryptographically verify either a `PHPKT001` (v1) or
    Engine v6.0 `PHPKT535` (v5 Compact QSA CIDX + Q8_0 DeltaNet) `.phasepkt`
    binary file strictly on CPU (0.0 MB GPU VRAM, zero pickle, bounds-checked).
    """
    t0 = time.perf_counter()
    p = Path(path)
    if not p.is_file():
        return {"ok": False, "error": "file_not_found", "filename": p.name, "gpu_vram_mb": 0.0}

    raw = p.read_bytes()
    if len(raw) >= 8 and raw[:8] == PACKET_MAGIC_V5:
        return _inspect_phase_packet_v5(p, raw, verify_sha256=verify_sha256, reconstruct=load_tensors)
    if len(raw) < 12 or raw[:8] != PACKET_MAGIC:
        return {
            "ok": False,
            "error": "invalid_magic_header",
            "expected_magic": f"{PACKET_MAGIC.decode('ascii')}|{PACKET_MAGIC_V5.decode('ascii')}",
            "filename": p.name,
            "gpu_vram_mb": 0.0,
        }

    hdr_len = int(struct.unpack_from("<I", raw, 8)[0])
    if hdr_len <= 0 or hdr_len > MAX_HEADER_BYTES or (12 + hdr_len) > len(raw):
        return {"ok": False, "error": "invalid_or_truncated_header", "filename": p.name, "gpu_vram_mb": 0.0}

    try:
        header = json.loads(raw[12 : 12 + hdr_len].decode("utf-8"))
    except Exception as exc:
        return {"ok": False, "error": f"malformed_header_json:{type(exc).__name__}", "filename": p.name, "gpu_vram_mb": 0.0}

    payload_mv = memoryview(raw)[12 + hdr_len :]
    actual_sha = hashlib.sha256(payload_mv).hexdigest()
    claimed_sha = str(header.get("payload_sha256") or "")
    sha_ok = bool(claimed_sha and actual_sha == claimed_sha)

    manifest = header.get("manifest") if isinstance(header.get("manifest"), list) else []
    bounds_ok = True
    total_manifest_bytes = 0
    tensors_loaded: dict[str, np.ndarray] = {}
    for entry in manifest:
        if not isinstance(entry, dict):
            bounds_ok = False
            break
        off = int(entry.get("offset", -1))
        nb = int(entry.get("nbytes", -1))
        tag = str(entry.get("dtype", ""))
        shape = entry.get("shape")
        if off < 0 or nb < 0 or (off + nb) > len(payload_mv) or tag not in _DTYPE_BYTES or not isinstance(shape, list):
            bounds_ok = False
            break
        elems = 1
        for d in shape:
            if int(d) < 0:
                bounds_ok = False
                break
            elems *= int(d)
        if not bounds_ok or elems * _DTYPE_BYTES[tag] != nb:
            bounds_ok = False
            break
        total_manifest_bytes += nb
        if load_tensors:
            tensors_loaded[str(entry["name"])] = _wire_bytes_to_array(tag, [int(d) for d in shape], payload_mv[off : off + nb])

    meta = header.get("metadata") if isinstance(header.get("metadata"), dict) else {}
    bf16_equiv = int(meta.get("bf16_equiv_bytes") or 0)
    file_bytes = len(raw)
    wire_cut = round(float(bf16_equiv) / max(1, file_bytes), 3) if bf16_equiv > 0 else None
    valid = bool(bounds_ok and (sha_ok or not verify_sha256))

    out: dict[str, Any] = {
        "ok": valid,
        "format": str(header.get("format") or "phasepkt.v1"),
        "magic": PACKET_MAGIC.decode("ascii"),
        "filename": p.name,
        "file_bytes": file_bytes,
        "payload_bytes": len(payload_mv),
        "manifest_bytes": total_manifest_bytes,
        "tensor_count": len(manifest),
        "num_layers": int(header.get("num_layers") or 0),
        "seq_len": int(header.get("seq_len") or 0),
        "config": header.get("config") if isinstance(header.get("config"), dict) else {},
        "metadata": meta,
        "claimed_sha256": claimed_sha,
        "actual_sha256": actual_sha,
        "payload_sha16": actual_sha[:16],
        "sha256_verified": sha_ok,
        "bounds_verified": bounds_ok,
        "tamper_detected": bool(verify_sha256 and (not sha_ok)),
        "wire_compression_ratio": wire_cut,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "gpu_vram_mb": 0.0,
    }
    if not valid:
        out["error"] = "sha256_mismatch_tamper_detected" if (verify_sha256 and not sha_ok) else "manifest_bounds_invalid"
    if load_tensors and valid:
        out["tensors"] = tensors_loaded
    return out


def compute_kv_invariance_audit(
    k_agent_a: np.ndarray,
    v_agent_a: np.ndarray,
    k_agent_b: np.ndarray,
    v_agent_b: np.ndarray,
    *,
    tol: float = 1e-6,
) -> dict[str, Any]:
    """
    Certify whether Agent A and Agent B share the exact same Pre-RoPE K/V
    coordinate frame (`0.0` drift => zero-reprefill `.phasepkt` handoff safe)
    or whether Agent B mutated `W_K`/`W_V` (`KV_MUTATING_SHEAR`).
    """
    ka = np.asarray(k_agent_a, dtype=np.float64).reshape(-1)
    va = np.asarray(v_agent_a, dtype=np.float64).reshape(-1)
    kb = np.asarray(k_agent_b, dtype=np.float64).reshape(-1)
    vb = np.asarray(v_agent_b, dtype=np.float64).reshape(-1)
    if ka.size == 0 or ka.size != kb.size or va.size == 0 or va.size != vb.size:
        raise ValueError("K/V tensor shape mismatch during KV-invariance audit")

    k_max_diff = float(np.max(np.abs(ka - kb)))
    v_max_diff = float(np.max(np.abs(va - vb)))
    k_cos = float(np.dot(ka, kb) / max(1e-12, float(np.linalg.norm(ka) * np.linalg.norm(kb))))
    v_cos = float(np.dot(va, vb) / max(1e-12, float(np.linalg.norm(va) * np.linalg.norm(vb))))
    kv_invariant = bool(k_max_diff <= tol and v_max_diff <= tol)

    return {
        "ok": True,
        "kv_invariant": kv_invariant,
        "verdict": "KV_INVARIANT_ZERO_DRIFT" if kv_invariant else "KV_MUTATING_SHEAR",
        "k_write_max_diff": round(k_max_diff, 12),
        "v_write_max_diff": round(v_max_diff, 12),
        "k_cosine": round(k_cos, 8),
        "v_cosine": round(v_cos, 8),
        "zero_reprefill_safe": kv_invariant,
        "reflex_cytokine": "" if kv_invariant else "KV_INVARIANCE_VIOLATION",
        "gpu_vram_mb": 0.0,
    }


def discover_local_phase_packets(extra_dirs: list[Path] | None = None, *, limit: int = 24) -> list[dict[str, Any]]:
    """List verified `.phasepkt` crystals from allowlisted local directories (0.0 MB VRAM)."""
    dirs: list[Path] = [default_crystal_dir()]
    if extra_dirs:
        for d in extra_dirs:
            if d and d not in dirs:
                dirs.append(Path(d))
    found: list[dict[str, Any]] = []
    seen: set[str] = set()
    for d in dirs:
        if not d.is_dir():
            continue
        try:
            for fp in sorted(d.glob("*.phasepkt"), key=lambda x: x.stat().st_mtime, reverse=True):
                key = str(fp.resolve())
                if key in seen:
                    continue
                seen.add(key)
                info = inspect_phase_packet(fp, verify_sha256=True, load_tensors=False)
                found.append(info)
                if len(found) >= limit:
                    return found
        except Exception:
            continue
    return found
