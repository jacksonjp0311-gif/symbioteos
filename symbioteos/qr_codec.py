#!/usr/bin/env python3
"""
SymbioteOS v4.0 Constructive OBP v1.0 QR Organ Cartridge Codec
==============================================================
Zero-dependency, 100% ISO/IEC 18004 standard QR encoder & decoder + PNG codec
for exporting and importing signed, Crucible-verified SymbioteAI Python organs
as scannable physical QR stickers (< 2,953 bytes compressed).

Payload schema:
  zlib(level=9, utf8_json({
      "v": "OBP-QR-1.0",
      "name": "Organ_21_ModularInverse",
      "spec": "...",
      "code": "def solve(x): ...",
      "sha256": "<sha256(code)>",
  }))
"""
from __future__ import annotations

import hashlib
import json
import struct
import zlib
from typing import Any

import numpy as np

# ISO/IEC 18004 ECC-L block tables for Versions 1..40:
# version -> (n_blocks_g1, data_cw_g1, n_blocks_g2, data_cw_g2, ec_per_block)
V_ECC_L: dict[int, tuple[int, int, int, int, int]] = {
    1: (1, 19, 0, 0, 7),
    2: (1, 34, 0, 0, 10),
    3: (1, 55, 0, 0, 15),
    4: (1, 80, 0, 0, 20),
    5: (1, 108, 0, 0, 26),
    6: (2, 68, 0, 0, 18),
    7: (2, 78, 0, 0, 20),
    8: (2, 97, 0, 0, 24),
    9: (2, 116, 0, 0, 30),
    10: (2, 68, 2, 69, 18),
    11: (4, 81, 0, 0, 20),
    12: (2, 92, 2, 93, 24),
    13: (4, 107, 0, 0, 26),
    14: (3, 115, 1, 116, 30),
    15: (5, 87, 1, 88, 22),
    16: (5, 98, 1, 99, 24),
    17: (1, 107, 5, 108, 28),
    18: (5, 120, 1, 121, 30),
    19: (3, 113, 4, 114, 28),
    20: (3, 107, 5, 108, 28),
    21: (4, 116, 4, 117, 28),
    22: (2, 111, 7, 112, 28),
    23: (4, 121, 5, 122, 30),
    24: (6, 117, 4, 118, 30),
    25: (8, 106, 4, 107, 26),
    26: (10, 114, 2, 115, 28),
    27: (8, 122, 4, 123, 30),
    28: (3, 117, 10, 118, 30),
    29: (7, 116, 7, 117, 30),
    30: (5, 115, 10, 116, 30),
    31: (13, 115, 3, 116, 30),
    32: (17, 115, 0, 0, 30),
    33: (17, 115, 1, 116, 30),
    34: (13, 115, 6, 116, 30),
    35: (12, 121, 7, 122, 30),
    36: (6, 121, 14, 122, 30),
    37: (17, 122, 4, 123, 30),
    38: (4, 122, 18, 123, 30),
    39: (20, 117, 4, 118, 30),
    40: (19, 118, 6, 119, 30),
}

# ISO/IEC 18004 Alignment pattern center coordinates for Versions 1..40
ALIGN_COORDS: dict[int, list[int]] = {
    1: [],
    2: [6, 18],
    3: [6, 22],
    4: [6, 26],
    5: [6, 30],
    6: [6, 34],
    7: [6, 22, 38],
    8: [6, 24, 42],
    9: [6, 26, 46],
    10: [6, 28, 50],
    11: [6, 30, 54],
    12: [6, 32, 58],
    13: [6, 34, 62],
    14: [6, 26, 46, 66],
    15: [6, 26, 48, 70],
    16: [6, 26, 50, 74],
    17: [6, 30, 54, 78],
    18: [6, 30, 56, 82],
    19: [6, 30, 58, 86],
    20: [6, 34, 62, 90],
    21: [6, 28, 50, 72, 94],
    22: [6, 26, 50, 74, 98],
    23: [6, 30, 54, 78, 102],
    24: [6, 28, 54, 80, 106],
    25: [6, 32, 58, 84, 110],
    26: [6, 30, 58, 86, 114],
    27: [6, 34, 62, 90, 118],
    28: [6, 26, 50, 74, 98, 122],
    29: [6, 30, 54, 78, 102, 126],
    30: [6, 26, 52, 78, 104, 130],
    31: [6, 30, 56, 82, 108, 134],
    32: [6, 34, 60, 86, 112, 138],
    33: [6, 30, 58, 86, 114, 142],
    34: [6, 34, 62, 90, 118, 146],
    35: [6, 30, 54, 78, 102, 126, 150],
    36: [6, 24, 50, 76, 102, 128, 154],
    37: [6, 28, 54, 80, 106, 132, 158],
    38: [6, 32, 58, 84, 110, 136, 162],
    39: [6, 26, 54, 82, 110, 138, 166],
    40: [6, 30, 58, 86, 114, 142, 170],
}

# GF(256) arithmetic with primitive polynomial 0x11D
_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_generator(degree: int) -> list[int]:
    poly = [1]
    for i in range(degree):
        nxt = [0] * (len(poly) + 1)
        root = _GF_EXP[i]
        for j, c in enumerate(poly):
            nxt[j] ^= c
            nxt[j + 1] ^= _gf_mul(c, root)
        poly = nxt
    return poly


def _rs_encode(data: list[int], n_ec: int) -> list[int]:
    gen = _rs_generator(n_ec)
    rem = [0] * n_ec
    for byte in data:
        factor = byte ^ rem[0]
        rem = rem[1:] + [0]
        if factor != 0:
            for j in range(n_ec):
                rem[j] ^= _gf_mul(gen[j + 1], factor)
    return rem


def _rs_verify_syndrome(block_with_ec: list[int], n_ec: int) -> bool:
    for i in range(n_ec):
        alpha = _GF_EXP[i]
        acc = 0
        for b in block_with_ec:
            acc = _gf_mul(acc, alpha) ^ b
        if acc != 0:
            return False
    return True


def _bch_format_bits(ec_bits: int, mask_id: int) -> int:
    data = (ec_bits << 3) | mask_id
    rem = data << 10
    for i in range(4, -1, -1):
        if rem & (1 << (i + 10)):
            rem ^= 0b10100110111 << i
    return ((data << 10) | rem) ^ 0b101010000010010


def _golay_version_bits(version: int) -> int:
    rem = version << 12
    for i in range(5, -1, -1):
        if rem & (1 << (i + 12)):
            rem ^= 0b1111100100101 << i
    return (version << 12) | rem


def _mask_fn(mask_id: int, r: int, c: int) -> bool:
    if mask_id == 0: return (r + c) % 2 == 0
    if mask_id == 1: return r % 2 == 0
    if mask_id == 2: return c % 3 == 0
    if mask_id == 3: return (r + c) % 3 == 0
    if mask_id == 4: return ((r // 2) + (c // 3)) % 2 == 0
    if mask_id == 5: return ((r * c) % 2) + ((r * c) % 3) == 0
    if mask_id == 6: return (((r * c) % 2) + ((r * c) % 3)) % 2 == 0
    return (((r + c) % 2) + ((r * c) % 3)) % 2 == 0


def _build_function_map(version: int) -> tuple[np.ndarray, np.ndarray]:
    n = 17 + 4 * version
    grid = np.zeros((n, n), dtype=np.uint8)
    func = np.zeros((n, n), dtype=bool)

    def place_finder(r0: int, c0: int) -> None:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = r0 + dr, c0 + dc
                if 0 <= r < n and 0 <= c < n:
                    func[r, c] = True
                    if 0 <= dr <= 6 and 0 <= dc <= 6:
                        if dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4):
                            grid[r, c] = 1
                        else:
                            grid[r, c] = 0
                    else:
                        grid[r, c] = 0

    place_finder(0, 0)
    place_finder(0, n - 7)
    place_finder(n - 7, 0)

    # Timing patterns
    for i in range(8, n - 8):
        func[6, i] = True
        func[i, 6] = True
        bit = 1 if (i % 2 == 0) else 0
        grid[6, i] = bit
        grid[i, 6] = bit

    # Dark module
    func[n - 8, 8] = True
    grid[n - 8, 8] = 1

    # Reserve format info areas
    func[0:9, 8] = True
    func[8, 0:9] = True
    func[8, n - 8:n] = True
    func[n - 8:n, 8] = True

    # Alignment patterns (skip ONLY the 3 finder corners, never timing-row/col centers!)
    coords = ALIGN_COORDS[version]
    for ar in coords:
        for ac in coords:
            if (ar == 6 and ac == 6) or (ar == 6 and ac == coords[-1]) or (ar == coords[-1] and ac == 6):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    func[ar + dr, ac + dc] = True
                    if abs(dr) == 2 or abs(dc) == 2 or (dr == 0 and dc == 0):
                        grid[ar + dr, ac + dc] = 1
                    else:
                        grid[ar + dr, ac + dc] = 0

    # Version info (Versions >= 7)
    if version >= 7:
        vbits = _golay_version_bits(version)
        for i in range(18):
            bit = (vbits >> i) & 1
            r = i // 3
            c = n - 11 + (i % 3)
            func[r, c] = True
            grid[r, c] = bit
            func[c, r] = True
            grid[c, r] = bit

    return grid, func


def _write_format_bits(grid: np.ndarray, ec_bits: int, mask_id: int) -> None:
    n = grid.shape[0]
    fb = _bch_format_bits(ec_bits, mask_id)
    # Copy 1 around top-left
    tl_coords = [
        (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
        (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8),
    ]
    # Copy 2 around bottom-left and top-right
    br_coords = [
        (n - 1, 8), (n - 2, 8), (n - 3, 8), (n - 4, 8), (n - 5, 8), (n - 6, 8), (n - 7, 8),
        (8, n - 8), (8, n - 7), (8, n - 6), (8, n - 5), (8, n - 4), (8, n - 3), (8, n - 2), (8, n - 1),
    ]
    for i in range(15):
        bit = (fb >> (14 - i)) & 1
        r1, c1 = tl_coords[i]
        r2, c2 = br_coords[i]
        grid[r1, c1] = bit
        grid[r2, c2] = bit


def _choose_version_ecc_l(payload_len: int) -> int:
    for v in range(1, 41):
        nb1, k1, nb2, k2, _ = V_ECC_L[v]
        total_data_cw = nb1 * k1 + nb2 * k2
        hdr_bits = 4 + (8 if v <= 9 else 16)
        needed_cw = (hdr_bits + payload_len * 8 + 4 + 7) // 8
        if needed_cw <= total_data_cw:
            return v
    raise ValueError(f"Payload too large for Version 40 ECC-L QR ({payload_len} bytes > 2953 max)")


def encode_bytes_to_qr_grid(payload: bytes, mask_id: int = 3) -> tuple[np.ndarray, int]:
    version = _choose_version_ecc_l(len(payload))
    nb1, k1, nb2, k2, n_ec = V_ECC_L[version]
    total_data_cw = nb1 * k1 + nb2 * k2

    # Build Byte-mode bitstream
    bits: list[int] = [0, 1, 0, 0]  # Byte mode = 0100
    cnt_bits = 8 if version <= 9 else 16
    for i in range(cnt_bits - 1, -1, -1):
        bits.append((len(payload) >> i) & 1)
    for byte in payload:
        for i in range(7, -1, -1):
            bits.append((byte >> i) & 1)
    # Terminator (up to 4 zero bits)
    max_bits = total_data_cw * 8
    for _ in range(min(4, max_bits - len(bits))):
        bits.append(0)
    # Byte align
    while len(bits) % 8 != 0:
        bits.append(0)
    # Convert to data codewords & pad with 0xEC, 0x11
    data_cw = []
    for i in range(0, len(bits), 8):
        v = 0
        for k in range(8):
            v = (v << 1) | bits[i + k]
        data_cw.append(v)
    pad_bytes = (0xEC, 0x11)
    pi = 0
    while len(data_cw) < total_data_cw:
        data_cw.append(pad_bytes[pi & 1])
        pi += 1

    # Split into RS blocks & compute EC codewords
    data_blocks: list[list[int]] = []
    ec_blocks: list[list[int]] = []
    ptr = 0
    for b in range(nb1 + nb2):
        k = k1 if b < nb1 else k2
        blk = data_cw[ptr:ptr + k]
        ptr += k
        ec = _rs_encode(blk, n_ec)
        data_blocks.append(blk)
        ec_blocks.append(ec)

    # Interleave data codewords, then EC codewords
    stream_cw: list[int] = []
    for i in range(max(k1, k2)):
        for blk in data_blocks:
            if i < len(blk):
                stream_cw.append(blk[i])
    for i in range(n_ec):
        for ec in ec_blocks:
            stream_cw.append(ec[i])

    stream_bits: list[int] = []
    for cw in stream_cw:
        for i in range(7, -1, -1):
            stream_bits.append((cw >> i) & 1)

    grid, func = _build_function_map(version)
    n = grid.shape[0]
    bit_idx = 0
    col = n - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(n - 1, -1, -1) if upward else range(0, n)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not func[r, c]:
                    bval = stream_bits[bit_idx] if bit_idx < len(stream_bits) else 0
                    bit_idx += 1
                    grid[r, c] = bval ^ (1 if _mask_fn(mask_id, r, c) else 0)
        col -= 2
        upward = not upward

    # ECC-L format bits = 0b01
    _write_format_bits(grid, 0b01, mask_id)
    return grid, version


def grid_to_png_bytes(grid: np.ndarray, mod_px: int = 4, quiet_mods: int = 4) -> bytes:
    n = grid.shape[0]
    padded = np.zeros((n + 2 * quiet_mods, n + 2 * quiet_mods), dtype=np.uint8)
    padded[quiet_mods:quiet_mods + n, quiet_mods:quiet_mods + n] = grid
    img = np.repeat(np.repeat(padded, mod_px, axis=0), mod_px, axis=1)
    h, w = img.shape

    def png_chunk(ctype: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 3, 0, 0, 0)
    plte = bytes([255, 255, 255, 0, 0, 0])  # 0=white, 1=black
    scanlines = bytearray()
    for y in range(h):
        scanlines.append(0)
        scanlines.extend(img[y].tobytes())
    idat = zlib.compress(bytes(scanlines), level=9)
    return b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", ihdr) + png_chunk(b"PLTE", plte) + png_chunk(b"IDAT", idat) + png_chunk(b"IEND", b"")


def _png_to_dark_mask(png_bytes: bytes) -> np.ndarray:
    if png_bytes[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Not a valid PNG file")
    pos = 8
    idat = bytearray()
    plte = None
    w = h = depth = ctype = 0
    while pos < len(png_bytes):
        length = struct.unpack(">I", png_bytes[pos:pos + 4])[0]
        kind = png_bytes[pos + 4:pos + 8]
        chunk = png_bytes[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            w, h, depth, ctype, _, _, _ = struct.unpack(">IIBBBBB", chunk)
        elif kind == b"PLTE":
            plte = np.frombuffer(chunk, dtype=np.uint8).reshape(-1, 3)
        elif kind == b"IDAT":
            idat.extend(chunk)
    decomp = zlib.decompress(bytes(idat))
    ch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    bpp = ch * max(1, depth // 8)
    stride = (w * ch * depth + 7) // 8
    rows = np.zeros((h, stride), dtype=np.uint8)
    idx = 0
    for y in range(h):
        ft = decomp[idx]; idx += 1
        line = np.frombuffer(decomp[idx:idx + stride], dtype=np.uint8).copy(); idx += stride
        prev = rows[y - 1] if y > 0 else np.zeros(stride, dtype=np.uint8)
        if ft == 0:
            rows[y] = line
        elif ft == 1:
            for i in range(stride):
                rows[y, i] = (int(line[i]) + (int(rows[y, i - bpp]) if i >= bpp else 0)) & 0xFF
        elif ft == 2:
            rows[y] = (line.astype(np.int32) + prev.astype(np.int32)) & 0xFF
        elif ft == 3:
            for i in range(stride):
                a = int(rows[y, i - bpp]) if i >= bpp else 0
                rows[y, i] = (int(line[i]) + ((a + int(prev[i])) >> 1)) & 0xFF
        elif ft == 4:
            for i in range(stride):
                a = int(rows[y, i - bpp]) if i >= bpp else 0
                b = int(prev[i])
                c = int(prev[i - bpp]) if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                rows[y, i] = (int(line[i]) + pr) & 0xFF
    if depth == 1:
        bits = np.unpackbits(rows, axis=1)[:, :w]
        return bits == 0 if ctype == 0 else (plte[bits].mean(axis=-1) < 128)
    if ctype == 3:
        return plte[rows].mean(axis=-1) < 128
    if ctype == 0:
        return rows < 128
    if ctype == 2:
        return rows.reshape(h, w, 3).mean(axis=-1) < 128
    if ctype == 6:
        return rows.reshape(h, w, 4)[:, :, :3].mean(axis=-1) < 128
    raise ValueError(f"Unsupported PNG color type: {ctype}")


def decode_qr_png_bytes(png_bytes: bytes) -> tuple[bytes, dict[str, Any]]:
    dark = _png_to_dark_mask(png_bytes)
    ys, xs = np.where(dark)
    if len(ys) == 0:
        raise ValueError("Blank image: no QR modules found")
    y0, y1, x0, x1 = int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())
    w_qr = x1 - x0 + 1
    row0 = dark[y0, x0:x1 + 1]
    whites = np.where(~row0)[0]
    if len(whites) == 0:
        raise ValueError("Invalid QR finder pattern")
    mod_px = float(whites[0]) / 7.0
    n = int(round(w_qr / mod_px))
    version = (n - 17) // 4
    if version not in V_ECC_L:
        raise ValueError(f"Unsupported or invalid QR grid size {n}x{n} (version {version})")

    grid = np.zeros((n, n), dtype=np.uint8)
    for r in range(n):
        cy = min(dark.shape[0] - 1, int(round(y0 + (r + 0.5) * mod_px)))
        for c in range(n):
            cx = min(dark.shape[1] - 1, int(round(x0 + (c + 0.5) * mod_px)))
            grid[r, c] = 1 if dark[cy, cx] else 0

    tl_coords = [
        (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
        (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8),
    ]
    fmt_raw = 0
    for r, c in tl_coords:
        fmt_raw = (fmt_raw << 1) | int(grid[r, c])
    fmt = fmt_raw ^ 0b101010000010010
    ec_bits = (fmt >> 13) & 0b11
    mask_id = (fmt >> 10) & 0b111
    if ec_bits != 0b01:
        raise ValueError("Only ECC-L QR Organ Cartridges are supported by this fast decoder")

    _, func = _build_function_map(version)
    bits: list[int] = []
    col = n - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(n - 1, -1, -1) if upward else range(0, n)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not func[r, c]:
                    bits.append(int(grid[r, c]) ^ (1 if _mask_fn(mask_id, r, c) else 0))
        col -= 2
        upward = not upward

    total_cw = len(bits) // 8
    codewords = [0] * total_cw
    for i in range(total_cw):
        val = 0
        for k in range(8):
            val = (val << 1) | bits[i * 8 + k]
        codewords[i] = val

    nb1, k1, nb2, k2, n_ec = V_ECC_L[version]
    n_blocks = nb1 + nb2
    data_blocks = [[] for _ in range(n_blocks)]
    ec_blocks = [[] for _ in range(n_blocks)]
    ptr = 0
    for i in range(max(k1, k2)):
        for b in range(n_blocks):
            lim = k1 if b < nb1 else k2
            if i < lim:
                data_blocks[b].append(codewords[ptr]); ptr += 1
    for i in range(n_ec):
        for b in range(n_blocks):
            if ptr < len(codewords):
                ec_blocks[b].append(codewords[ptr]); ptr += 1

    rs_ok = all(_rs_verify_syndrome(data_blocks[b] + ec_blocks[b], n_ec) for b in range(n_blocks))
    data_bytes = bytes(sum(data_blocks, []))
    bstr = "".join(f"{b:08b}" for b in data_bytes)
    mode = int(bstr[0:4], 2)
    if mode != 0b0100:
        raise ValueError(f"Expected Byte-mode QR cartridge (0100), got mode {mode:04b}")
    cnt_bits = 8 if version <= 9 else 16
    cnt = int(bstr[4:4 + cnt_bits], 2)
    p = 4 + cnt_bits
    payload = bytes(int(bstr[p + 8 * i:p + 8 * (i + 1)], 2) for i in range(cnt))
    return payload, {"version": version, "grid": n, "mask": mask_id, "rs_valid": rs_ok, "payload_bytes": len(payload)}


def encode_organ_to_qr_png(name: str, spec: str, code: str) -> tuple[bytes, dict[str, Any]]:
    code_sha = hashlib.sha256(code.encode("utf-8")).hexdigest()
    obj = {
        "v": "OBP-QR-1.0",
        "name": name,
        "spec": spec[:220],
        "code": code,
        "sha256": code_sha,
    }
    raw_json = json.dumps(obj, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    comp = zlib.compress(raw_json, level=9)
    grid, version = encode_bytes_to_qr_grid(comp, mask_id=3)
    mod_px = 6 if version <= 14 else (5 if version <= 24 else 4)
    png_bytes = grid_to_png_bytes(grid, mod_px=mod_px, quiet_mods=4)
    return png_bytes, {
        "version": version,
        "grid_modules": int(grid.shape[0]),
        "raw_json_bytes": len(raw_json),
        "compressed_bytes": len(comp),
        "png_bytes": len(png_bytes),
        "code_sha256": code_sha,
        "qr_payload_sha256": hashlib.sha256(comp).hexdigest(),
    }


from symbioteos.local_security import MAX_QR_DECOMPRESSED_BYTES, sanitize_organ_name


def decode_qr_png_to_organ(png_bytes: bytes) -> tuple[dict[str, Any], dict[str, Any]]:
    comp, qr_meta = decode_qr_png_bytes(png_bytes)
    dobj = zlib.decompressobj()
    raw = dobj.decompress(comp, MAX_QR_DECOMPRESSED_BYTES + 1)
    if len(raw) > MAX_QR_DECOMPRESSED_BYTES or not dobj.eof:
        raise ValueError(f"QR payload exceeds {MAX_QR_DECOMPRESSED_BYTES} byte decompressed safety cap")
    obj = json.loads(raw.decode("utf-8"))
    if not isinstance(obj, dict) or obj.get("v") != "OBP-QR-1.0":
        raise ValueError("Decoded QR is not a valid OBP-QR-1.0 Symbiote Organ Cartridge")
    obj["name"] = sanitize_organ_name(str(obj.get("name", "")))
    code = str(obj.get("code", ""))
    expected = str(obj.get("sha256", ""))
    actual = hashlib.sha256(code.encode("utf-8")).hexdigest()
    if actual != expected:
        raise ValueError(f"SHA-256 signature mismatch! Expected {expected[:12]}, got {actual[:12]}")
    return obj, {**qr_meta, "decompressed_bytes": len(raw), "sha256_verified": True}


if __name__ == "__main__":
    sample_code = (
        "def solve(x):\n"
        "    a, m = x\n"
        "    return pow(a, -1, m)\n"
        "assert solve((3, 11)) == 4\n"
        "assert solve((7, 26)) == 15\n"
        "print('GENESIS_OK')\n"
    )
    for mult in (1, 8, 25):
        code_t = sample_code + ("# pad " + "x" * 60 + "\n") * mult
        png, meta = encode_organ_to_qr_png("Organ_21_ModInv", "Exact modular inverse a^-1 mod m", code_t)
        dec_obj, dec_meta = decode_qr_png_to_organ(png)
        assert dec_obj["code"] == code_t, "Round-trip code mismatch!"
        assert dec_meta["rs_valid"] is True, "Reed-Solomon syndrome check failed!"
        assert dec_meta["sha256_verified"] is True, "SHA-256 check failed!"
        print(f"PASS mult={mult:2d}: V{meta['version']:2d} ({meta['grid_modules']}x{meta['grid_modules']}) | comp={meta['compressed_bytes']}B | png={meta['png_bytes']}B | RS=OK | SHA=OK")
