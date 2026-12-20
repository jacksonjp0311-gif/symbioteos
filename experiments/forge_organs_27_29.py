#!/usr/bin/env python3
"""
Forge, AST-Crucible-Verify, and Encode Permanent OBP-QR-1.0 Organs 27, 28, and 29
=================================================================================
Addresses the top blind-spot clusters discovered by SymbioteOS's Automated Blind-Spot Miner:
  - Organ_27_FinanceAmortization: Exact monthly loan PMT, total interest, compound interest, NPV
  - Organ_28_StatsBayes: Exact nCr/nPr combinatorics, Bayes posterior, mean/median/variance
  - Organ_29_LinearAlgebra: Exact 2x2/3x3 determinant, dot/cross product, cosine similarity, matmul

Verifies every organ inside Organ 16 AST Sandbox, encodes < 900 B OBP-QR-1.0 PNG stickers,
decodes back with Reed-Solomon + SHA-256 verification, and syncs to both symbioteos/organs/
and symbiote-ai-v1/organs_library/.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

SYMB_REPO = Path(r"<LOCAL_HOME>\.gemini\antigravity\scratch\symbioteos")
LIVE_LIB = Path(r"<LOCAL_HOME>\.gemini\antigravity\scratch\symbiote-ai-v1\organs_library")
sys.path.insert(0, str(SYMB_REPO))

from symbioteos.core.ncpu_coprocessor import SandboxedPythonExecCoprocessor
from symbioteos.qr_codec import decode_qr_png_to_organ, encode_organ_to_qr_png

NEW_ORGANS = [
    {
        "name": "Organ_27_FinanceAmortization",
        "spec": "Exact loan amortization, compound interest & NPV solver. Accepts ('pmt', P, apr_pct, months), ('compound', P, apr_pct, n_per_yr, yrs), or ('npv', rate_pct, cashflows).",
        "code": """def solve(x):
    op = x[0]
    if op == 'pmt':
        p, apr, n = float(x[1]), float(x[2]) / 100.0, int(x[3])
        r = apr / 12.0
        pmt = p / n if r == 0 else p * (r * (1 + r) ** n) / ((1 + r) ** n - 1)
        tot = pmt * n
        return {'pmt': round(pmt, 2), 'total': round(tot, 2), 'interest': round(tot - p, 2)}
    if op == 'compound':
        p, apr, k, y = float(x[1]), float(x[2]) / 100.0, int(x[3]), float(x[4])
        bal = p * (1.0 + apr / k) ** (k * y)
        return {'balance': round(bal, 2), 'interest': round(bal - p, 2)}
    if op == 'npv':
        r = float(x[1]) / 100.0
        return round(sum(float(cf) / ((1.0 + r) ** t) for t, cf in enumerate(x[2])), 4)
    raise ValueError(f"Unknown op: {op}")

assert solve(('pmt', 42500, 6.4, 60)) == {'pmt': 829.57, 'total': 49774.32, 'interest': 7274.32}
assert solve(('compound', 1000, 10, 1, 2)) == {'balance': 1210.0, 'interest': 210.0}
assert solve(('npv', 10, [-100, 110])) == 0.0
print('GENESIS_OK')""",
    },
    {
        "name": "Organ_28_StatsBayes",
        "spec": "Exact combinatorics (nCr, nPr), Bayes posterior update, and descriptive statistics (mean, median, pop/sample variance).",
        "code": """import math

def solve(x):
    op = str(x[0]).strip().lower()
    if op in ('ncr', 'comb'):
        return math.comb(int(x[1]), int(x[2]))
    if op in ('npr', 'perm'):
        return math.perm(int(x[1]), int(x[2]))
    if op == 'bayes':
        prior, sens, fpr = float(x[1]), float(x[2]), float(x[3])
        num = prior * sens
        den = num + (1.0 - prior) * fpr
        if den <= 0:
            raise ValueError('Zero denominator in Bayes update')
        return round(num / den, 6)
    if op == 'stats':
        vals = sorted(float(v) for v in x[1])
        n = len(vals)
        mean = sum(vals) / n
        med = vals[n // 2] if n % 2 else 0.5 * (vals[n // 2 - 1] + vals[n // 2])
        pvar = sum((v - mean) ** 2 for v in vals) / n
        svar = sum((v - mean) ** 2 for v in vals) / (n - 1) if n > 1 else 0.0
        return {'n': n, 'mean': round(mean, 6), 'median': round(med, 6), 'pvar': round(pvar, 6), 'svar': round(svar, 6)}
    raise ValueError(f"Unknown op: {op}")

assert solve(('nCr', 12, 4)) == 495
assert solve(('ncr', 10, 3)) == 120
assert solve(('nPr', 5, 2)) == 20
assert solve(('bayes', 0.01, 0.99, 0.05)) == 0.166667
assert solve(('stats', [2, 4, 4, 4, 5, 5, 7, 9]))['pvar'] == 4.0
print('GENESIS_OK')""",
    },
    {
        "name": "Organ_29_LinearAlgebra",
        "spec": "Exact 2D/3D vector dot, cross, cosine similarity, matrix multiply, and 2x2/3x3 determinant solver.",
        "code": """import math

def solve(x):
    op = x[0]
    if op == 'dot':
        return round(sum(float(a) * float(b) for a, b in zip(x[1], x[2])), 8)
    if op == 'cross':
        a, b = [float(v) for v in x[1]], [float(v) for v in x[2]]
        return [round(a[1]*b[2]-a[2]*b[1], 8), round(a[2]*b[0]-a[0]*b[2], 8), round(a[0]*b[1]-a[1]*b[0], 8)]
    if op == 'cos':
        a, b = [float(v) for v in x[1]], [float(v) for v in x[2]]
        na, nb = math.sqrt(sum(v*v for v in a)), math.sqrt(sum(v*v for v in b))
        return round(sum(u*v for u, v in zip(a, b)) / (na * nb), 8)
    if op == 'det':
        m = [[float(v) for v in r] for r in x[1]]
        if len(m) == 2:
            return round(m[0][0]*m[1][1] - m[0][1]*m[1][0], 8)
        if len(m) == 3:
            d = m[0][0]*(m[1][1]*m[2][2]-m[1][2]*m[2][1]) - m[0][1]*(m[1][0]*m[2][2]-m[1][2]*m[2][0]) + m[0][2]*(m[1][0]*m[2][1]-m[1][1]*m[2][0])
            return round(d, 8)
        raise ValueError('det supports 2x2 or 3x3')
    if op == 'matmul':
        a, b = x[1], x[2]
        return [[round(sum(float(a[i][k]) * float(b[k][j]) for k in range(len(b))), 8) for j in range(len(b[0]))] for i in range(len(a))]
    raise ValueError(f"Unknown op: {op}")

assert solve(('dot', [1, 2, 3], [4, 5, 6])) == 32.0
assert solve(('cross', [1, 0, 0], [0, 1, 0])) == [0.0, 0.0, 1.0]
assert solve(('det', [[1, 2, 3], [0, 1, 4], [5, 6, 0]])) == 1.0
assert solve(('matmul', [[1, 2], [3, 4]], [[2, 0], [1, 2]])) == [[4.0, 4.0], [10.0, 8.0]]
print('GENESIS_OK')""",
    },
]


def main() -> None:
    org16 = SandboxedPythonExecCoprocessor(timeout_sec=3.0)
    repo_org_dir = SYMB_REPO / "organs"
    qr_docs_dir = SYMB_REPO / "docs" / "assets" / "qr"
    qr_docs_dir.mkdir(parents=True, exist_ok=True)
    LIVE_LIB.mkdir(parents=True, exist_ok=True)

    for target_dir in (repo_org_dir, LIVE_LIB):
        mpath = target_dir / "manifest.json"
        manifest = json.loads(mpath.read_text(encoding="utf-8")) if mpath.exists() else []
        by_name = {m["name"]: m for m in manifest}
        for spec_obj in NEW_ORGANS:
            t0 = time.perf_counter()
            code = spec_obj["code"].strip()
            res = org16.execute_script(code)
            if not (res.get("ok") and "GENESIS_OK" in (res.get("stdout") or "")):
                raise RuntimeError(f"AST Crucible failed for {spec_obj['name']}: {res}")
            png_bytes, meta = encode_organ_to_qr_png(spec_obj["name"], spec_obj["spec"], code)
            dec_obj, dec_meta = decode_qr_png_to_organ(png_bytes)
            assert dec_obj["code"] == code and dec_meta["rs_valid"] is True
            sha = hashlib.sha256(code.encode("utf-8")).hexdigest()[:12]

            (target_dir / f"{spec_obj['name']}.py").write_text(code + "\n", encoding="utf-8")
            (target_dir / f"{spec_obj['name']}.qr.png").write_bytes(png_bytes)
            if target_dir == repo_org_dir:
                shutil.copy2(target_dir / f"{spec_obj['name']}.qr.png", qr_docs_dir / f"{spec_obj['name']}.qr.png")
                print(
                    f"[FORGED] {spec_obj['name']:28s} | QR V{meta['version']:2d} | {meta['compressed_bytes']:4d} B | "
                    f"RS={dec_meta['rs_valid']} | AST=PASS | SHA={sha}",
                    flush=True,
                )

            item = {
                "name": spec_obj["name"],
                "spec": spec_obj["spec"],
                "sha": sha,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "code": code,
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "source": "BLINDSPOT_MINER_OBP_QR",
            }
            if spec_obj["name"] in by_name:
                by_name[spec_obj["name"]].update(item)
            else:
                manifest.append(item)
                by_name[spec_obj["name"]] = item
        mpath.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("FORGED_ORGANS_27_29_OK total_organs=", len(manifest))


if __name__ == "__main__":
    main()
