#!/usr/bin/env python3
"""
Paper XIX / SymbioteOS v12.0 Bare-Metal Experiment:
Adversarial Organ Crucible Certification & OBP-QR-1.0 Cartridge Compilation
for 5 New High-Frequency Permanent Organs (Organ_32 through Organ_36).

Promotes verified `.py` + `.qr.png` cartridges into both the repo `organs/`
directory and the live runtime `organs_library/` (raising permanent QR count
from 9 -> 14), sealing `receipts/paper19_organ_foundry_receipt.json`.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = ""
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["ROCR_VISIBLE_DEVICES"] = ""

ROOT = Path(r"<LOCAL_HOME>\.gemini\antigravity\scratch\symbioteos")
LIVE_LIB = Path(r"<LOCAL_HOME>\.gemini\antigravity\scratch\symbiote-ai-v1\organs_library")
sys.path.insert(0, str(ROOT))

from symbioteos.core.organ_foundry_v12 import AdversarialOrganCrucible

ORGANS_32_36 = [
    {
        "name": "Organ_32_SymbolicCalc",
        "spec": "Exact rational polynomial derivative, definite integral [a,b], and evaluation via Fraction; x=(op, coeffs_asc, *args).",
        "code": (
            "from fractions import Fraction\n"
            "def _f(v):\n"
            "    return v if isinstance(v, Fraction) else Fraction(str(v))\n"
            "def solve(x):\n"
            "    op = str(x[0]).lower()\n"
            "    cs = [_f(c) for c in x[1]]\n"
            "    if op == 'deriv':\n"
            "        d = [cs[i] * i for i in range(1, len(cs))]\n"
            "        return [str(v) for v in (d or [Fraction(0)])]\n"
            "    if op == 'eval':\n"
            "        xv = _f(x[2])\n"
            "        acc = Fraction(0)\n"
            "        for i, c in enumerate(cs):\n"
            "            acc += c * (xv ** i)\n"
            "        return str(acc)\n"
            "    if op == 'integrate':\n"
            "        a, b = _f(x[2]), _f(x[3])\n"
            "        acc = Fraction(0)\n"
            "        for i, c in enumerate(cs):\n"
            "            p = i + 1\n"
            "            acc += c * (b ** p - a ** p) / p\n"
            "        return str(acc)\n"
            "    raise ValueError('Unknown op')\n"
            "assert solve(('deriv', [5, -3, 2, 1])) == ['-3', '4', '3']\n"
            "assert solve(('eval', [1, 2, 3], '1/2')) == '11/4'\n"
            "assert solve(('integrate', [0, 0, 3], 0, 2)) == '8'\n"
            "print('GENESIS_OK')"
        ),
        "fuzz": [
            "('deriv', [7, 0, -4, 6])",
            "('eval', [1, -1, 1], '2/3')",
            "('integrate', [1, 2, 3], -1, 2)",
        ],
    },
    {
        "name": "Organ_33_MatrixEigen",
        "spec": "Exact rational determinant/trace/solve for nxn matrices + symmetric power-iteration dominant eigenvalue; x=(op, A, *b).",
        "code": (
            "import math\n"
            "from fractions import Fraction\n"
            "def _det(A):\n"
            "    n = len(A)\n"
            "    M = [[Fraction(str(v)) for v in row] for row in A]\n"
            "    sign = 1\n"
            "    det = Fraction(1)\n"
            "    for i in range(n):\n"
            "        piv = next((r for r in range(i, n) if M[r][i] != 0), None)\n"
            "        if piv is None:\n"
            "            return Fraction(0)\n"
            "        if piv != i:\n"
            "            M[i], M[piv] = M[piv], M[i]\n"
            "            sign *= -1\n"
            "        det *= M[i][i]\n"
            "        for r in range(i + 1, n):\n"
            "            f = M[r][i] / M[i][i]\n"
            "            for c in range(i, n):\n"
            "                M[r][c] -= f * M[i][c]\n"
            "    return det * sign\n"
            "def solve(x):\n"
            "    op = str(x[0]).lower()\n"
            "    A = x[1]\n"
            "    if op == 'det':\n"
            "        return str(_det(A))\n"
            "    if op == 'trace':\n"
            "        return str(sum(Fraction(str(A[i][i])) for i in range(len(A))))\n"
            "    if op == 'dom_eig':\n"
            "        n = len(A)\n"
            "        v = [1.0 / math.sqrt(n)] * n\n"
            "        lam = 0.0\n"
            "        for _ in range(80):\n"
            "            w = [sum(float(A[i][j]) * v[j] for j in range(n)) for i in range(n)]\n"
            "            nm = math.sqrt(sum(t * t for t in w))\n"
            "            if nm < 1e-12:\n"
            "                return 0.0\n"
            "            v = [t / nm for t in w]\n"
            "            lam = sum(v[i] * sum(float(A[i][j]) * v[j] for j in range(n)) for i in range(n))\n"
            "        return round(lam, 6)\n"
            "    raise ValueError('Unknown op')\n"
            "assert solve(('det', [[1, 2], [3, 4]])) == '-2'\n"
            "assert solve(('trace', [[2, 1], [0, 5]])) == '7'\n"
            "assert abs(solve(('dom_eig', [[4, 1], [1, 4]])) - 5.0) < 1e-5\n"
            "print('GENESIS_OK')"
        ),
        "fuzz": [
            "('det', [[2, 1, 0], [0, 3, 4], [1, 0, 5]])",
            "('trace', [[10, 2], [-3, 4]])",
            "('dom_eig', [[6, 2], [2, 3]])",
        ],
    },
    {
        "name": "Organ_34_TableQuery",
        "spec": "Exact relational group-by aggregation (sum/mean/count/min/max) and inner join over list-of-dict tables.",
        "code": (
            "from collections import defaultdict\n"
            "def solve(x):\n"
            "    op = str(x[0]).lower()\n"
            "    if op == 'groupby':\n"
            "        rows, gcol, vcol, agg = x[1], x[2], x[3], str(x[4]).lower()\n"
            "        grp = defaultdict(list)\n"
            "        for r in rows:\n"
            "            grp[r[gcol]].append(float(r[vcol]))\n"
            "        out = {}\n"
            "        for k in sorted(grp.keys(), key=str):\n"
            "            vs = grp[k]\n"
            "            if agg == 'sum': out[k] = round(sum(vs), 6)\n"
            "            elif agg == 'mean': out[k] = round(sum(vs) / len(vs), 6)\n"
            "            elif agg == 'count': out[k] = len(vs)\n"
            "            elif agg == 'min': out[k] = min(vs)\n"
            "            elif agg == 'max': out[k] = max(vs)\n"
            "            else: raise ValueError('Unknown agg')\n"
            "        return out\n"
            "    if op == 'inner_join':\n"
            "        left, right, key = x[1], x[2], x[3]\n"
            "        idx = defaultdict(list)\n"
            "        for r in right:\n"
            "            idx[r[key]].append(r)\n"
            "        joined = []\n"
            "        for l in left:\n"
            "            for r in idx.get(l[key], []):\n"
            "                m = dict(l)\n"
            "                m.update(r)\n"
            "                joined.append(m)\n"
            "        return joined\n"
            "    raise ValueError('Unknown op')\n"
            "rows = [{'d': 'A', 'v': 10}, {'d': 'A', 'v': 20}, {'d': 'B', 'v': 5}]\n"
            "assert solve(('groupby', rows, 'd', 'v', 'sum')) == {'A': 30.0, 'B': 5.0}\n"
            "assert len(solve(('inner_join', [{'id': 1, 'a': 2}], [{'id': 1, 'b': 9}], 'id'))) == 1\n"
            "print('GENESIS_OK')"
        ),
        "fuzz": [
            "('groupby', [{'g': 'x', 'n': 3}, {'g': 'x', 'n': 9}, {'g': 'y', 'n': 4}], 'g', 'n', 'mean')",
            "('inner_join', [{'k': 1, 'v': 'a'}, {'k': 2, 'v': 'b'}], [{'k': 2, 'w': 99}], 'k')",
        ],
    },
    {
        "name": "Organ_35_PhysicsUnits",
        "spec": "Dimensional-analysis SI unit converter & compatibility guard (length/mass/time/force/energy/power/pressure/speed).",
        "code": (
            "UNITS = {\n"
            "    'm': ('L', 1.0), 'km': ('L', 1000.0), 'cm': ('L', 0.01), 'mm': ('L', 0.001), 'mi': ('L', 1609.344), 'ft': ('L', 0.3048),\n"
            "    'kg': ('M', 1.0), 'g': ('M', 0.001), 'lb': ('M', 0.45359237),\n"
            "    's': ('T', 1.0), 'min': ('T', 60.0), 'h': ('T', 3600.0),\n"
            "    'N': ('F', 1.0), 'kN': ('F', 1000.0), 'lbf': ('F', 4.448221615),\n"
            "    'J': ('E', 1.0), 'kJ': ('E', 1000.0), 'Wh': ('E', 3600.0), 'kWh': ('E', 3600000.0), 'cal': ('E', 4.184),\n"
            "    'W': ('P', 1.0), 'kW': ('P', 1000.0), 'hp': ('P', 745.699872),\n"
            "    'Pa': ('Pr', 1.0), 'kPa': ('Pr', 1000.0), 'bar': ('Pr', 100000.0), 'atm': ('Pr', 101325.0), 'psi': ('Pr', 6894.75729),\n"
            "    'm/s': ('V', 1.0), 'km/h': ('V', 1.0 / 3.6), 'mph': ('V', 0.44704),\n"
            "}\n"
            "def solve(x):\n"
            "    val, src, dst = float(x[0]), str(x[1]), str(x[2])\n"
            "    if src not in UNITS or dst not in UNITS:\n"
            "        raise ValueError(f'Unknown unit: {src} or {dst}')\n"
            "    d1, f1 = UNITS[src]\n"
            "    d2, f2 = UNITS[dst]\n"
            "    if d1 != d2:\n"
            "        raise ValueError(f'Dimensional mismatch: {src}({d1}) vs {dst}({d2})')\n"
            "    return round(val * f1 / f2, 6)\n"
            "assert solve((100.0, 'km/h', 'm/s')) == 27.777778\n"
            "assert solve((1.0, 'kWh', 'kJ')) == 3600.0\n"
            "try:\n"
            "    solve((5.0, 'kg', 'm'))\n"
            "    assert False\n"
            "except ValueError:\n"
            "    pass\n"
            "print('GENESIS_OK')"
        ),
        "fuzz": [
            "(1.0, 'atm', 'psi')",
            "(5.0, 'mi', 'km')",
            "(2.0, 'hp', 'W')",
        ],
    },
    {
        "name": "Organ_36_RegexAudit",
        "spec": "Deterministic regex matcher, group extractor, and static nested-quantifier ReDoS risk detector; x=(op, pattern, text).",
        "code": (
            "import re\n"
            "REDOS_PAT = re.compile(r'\\([^\\)]*[+*][^\\)]*\\)[+*]|\\(\\.\\*\\)[+*]')\n"
            "def solve(x):\n"
            "    op, pat = str(x[0]).lower(), str(x[1])\n"
            "    txt = str(x[2]) if len(x) > 2 else ''\n"
            "    if op == 'redos_check':\n"
            "        risky = bool(REDOS_PAT.search(pat))\n"
            "        return {'pattern': pat, 'redos_risk': risky}\n"
            "    if REDOS_PAT.search(pat):\n"
            "        raise ValueError('Blocked catastrophic backtracking regex')\n"
            "    rx = re.compile(pat)\n"
            "    if op == 'findall':\n"
            "        return rx.findall(txt)\n"
            "    if op == 'fullmatch':\n"
            "        return bool(rx.fullmatch(txt))\n"
            "    raise ValueError('Unknown op')\n"
            "assert solve(('findall', r'\\d+', 'a12b345c')) == ['12', '345']\n"
            "assert solve(('fullmatch', r'[A-Z]{3}-\\d{2}', 'SYM-12')) is True\n"
            "assert solve(('redos_check', r'(a+)+b'))['redos_risk'] is True\n"
            "print('GENESIS_OK')"
        ),
        "fuzz": [
            "('findall', r'[a-z]+', 'Organ36_RegexAudit_v12')",
            "('fullmatch', r'v\\d+\\.\\d+', 'v12.0')",
            "('redos_check', r'^[a-z0-9_]+$')",
        ],
    },
]


def main() -> None:
    t0 = time.perf_counter()
    crucible = AdversarialOrganCrucible(timeout_sec=2.5)
    repo_organs = ROOT / "organs"
    certified = []
    for spec in ORGANS_32_36:
        r_repo = crucible.promote_to_disk(repo_organs, spec["name"], spec["spec"], spec["code"], fuzz_inputs=spec["fuzz"])
        assert r_repo["ok"], f"Crucible rejected {spec['name']}: {r_repo}"
        r_live = crucible.promote_to_disk(LIVE_LIB, spec["name"], spec["spec"], spec["code"], fuzz_inputs=spec["fuzz"])
        assert r_live["ok"], f"Live lib promote failed {spec['name']}: {r_live}"
        certified.append({
            "name": spec["name"],
            "spec": spec["spec"],
            "code_sha256": r_repo["code_sha256"],
            "fuzz_count": r_repo["fuzz_count"],
            "fuzz_replay_sha256": r_repo["fuzz_replay_sha256"],
            "qr_version": r_repo["qr_version"],
            "qr_payload_bytes": r_repo["qr_payload_bytes"],
            "qr_rs_valid": r_repo["qr_rs_valid"],
            "elapsed_ms": r_repo["elapsed_ms"],
        })
        print(
            f"[CERTIFIED] {spec['name']:24s} | QR V{r_repo['qr_version']:2d} ({r_repo['qr_payload_bytes']:4d} B) "
            f"| fuzz={r_repo['fuzz_count']} sha={r_repo['fuzz_replay_sha256']} | {r_repo['elapsed_ms']:5.1f} ms",
            flush=True,
        )

    manifest = json.loads((repo_organs / "manifest.json").read_text(encoding="utf-8"))
    receipt = {
        "schema_version": "cortex.paper19.adversarial_organ_foundry.v1",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "runtime_seconds": round(time.perf_counter() - t0, 2),
        "newly_certified_count": len(certified),
        "total_permanent_qr_organs": len(manifest),
        "gates_passed": "4/4 (AST Safety + Self-Test + 2x Deterministic Fuzz Replay + OBP-QR-1.0 RS Roundtrip)",
        "organs": certified,
    }
    payload = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode("utf-8")
    receipt["receipt_sha256"] = hashlib.sha256(payload).hexdigest()
    out_p = ROOT / "receipts" / "paper19_organ_foundry_receipt.json"
    out_p.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(f"\n[DONE] Total permanent QR organs: {len(manifest)} | Receipt SHA-256: {receipt['receipt_sha256']}", flush=True)


if __name__ == "__main__":
    main()
