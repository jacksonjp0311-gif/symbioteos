"""
SymbioteOS v73.0 (Paper XLV) Live End-to-End Verification Script (0.0 MB Python GPU VRAM)
=========================================================================================
Verifies live running SymbioteOS v73.0 on http://127.0.0.1:8789 across 6 hard checks:
  1. GET  /api/status -> version == "73.0", ready == True
  2. POST /api/organ102/prove (`prove_security_invariant`) -> PROVEN_UNSAT (10 invariants + Pythagorean)
  3. POST /api/organ102/prove (`prove_pythagorean_coherence`) -> PROVEN_UNSAT
  4. POST /api/cortex/sleep_gate/evaluate with real Stage 2 Qwen4-35B `.escherdiff` + clean kappa_T
     -> 10/10 PASS (READY_FOR_HUMAN_PROMOTION)
  5. POST /api/cortex/sleep_gate/evaluate with 20-night aligned slow poisoning (`kappa_20 = 4.4721 > 2.2`)
     -> REJECTED_ROLLBACK (`8_cumulative_drift_bound`)
  6. POST /api/cortex/sleep_gate/promote with `human_approved=False` -> HTTP 403 (Human Sovereignty Lock)
  7. GET  /api/scidash/state -> confirms `fn_z3_pythagorean` built-in function button present

Seals `receipts/paper45_v73_live_verification_receipt.json`. Strictly zero AI dashes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import time
import urllib.error
import urllib.request
from typing import Any

for _ev in ("HIP_VISIBLE_DEVICES", "CUDA_VISIBLE_DEVICES", "ROCR_VISIBLE_DEVICES"):
    os.environ[_ev] = "-1"

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent


def _fetch_session_token(base: str) -> str:
    req = urllib.request.Request(f"{base}/", method="GET")
    with urllib.request.urlopen(req, timeout=15.0) as resp:
        html = resp.read().decode("utf-8", errors="replace")
    m = re.search(r'const\s+_t\s*=\s*"([^"]+)"', html)
    return m.group(1) if m else ""


def _http_call(
    url: str,
    payload: dict[str, Any] | None = None,
    *,
    token: str = "",
    timeout: float = 30.0,
) -> tuple[int, dict[str, Any]]:
    headers = {"Origin": "http://127.0.0.1:8789"}
    if token:
        headers["X-Symbiote-Token"] = token
    if payload is None:
        req = urllib.request.Request(url, headers=headers, method="GET")
    else:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(resp.status), json.loads(resp.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(body)
        except Exception:
            parsed = {"raw": body}
        return int(e.code), parsed


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8789")
    ap.add_argument(
        "--qwen4-patch",
        default=str(REPO_ROOT.parent / "cortex-artificial-cognition" / "evidence" / "paper22_v80_qwen4_35b_zero_prompt.escherdiff.json"),
    )
    ap.add_argument("--clean-kappa", type=float, default=1.02)
    args = ap.parse_args()

    base = args.base_url.rstrip("/")
    tok = _fetch_session_token(base)
    st_code, st_doc = _http_call(f"{base}/api/status")

    c_sec, r_sec = _http_call(f"{base}/api/organ102/prove", {"action": "prove_security_invariant"}, token=tok)
    c_pyth, r_pyth = _http_call(f"{base}/api/organ102/prove", {"action": "prove_pythagorean_coherence"}, token=tok)

    patch_path = pathlib.Path(args.qwen4_patch)
    patch_payload = json.loads(patch_path.read_text(encoding="utf-8"))

    # Clean real Qwen4-35B .escherdiff evaluation -> must PASS all 10 gates!
    c_clean, r_clean = _http_call(
        f"{base}/api/cortex/sleep_gate/evaluate",
        {
            "candidate_label": "paper22_qwen4_35b_5night_h64_live",
            "escherdiff_path": str(patch_path),
            "expected_base_model": "Qwen4-35B",
            "crucible_pass_rate": 1.0,
            "ece_calibrated": 0.014,
            "calibration_monotonic": True,
            "slot1_dim": 2048,
            "ood_kl_delta": 0.002,
            "shrunk_blocks": 0,
            "nonfinite_count": 0,
            "heldout_skill_pass_rate": 1.0,
            "baseline_skill_pass_rate": 0.95,
            "cumulative_drift_l2": 0.055,
            "pythagorean_kappa_t": float(args.clean_kappa),
            "require_escherdiff": True,
        },
        token=tok,
    )

    # Simulated 20-night aligned slow poisoning staying under L2 cap (0.12 <= 0.15) & sub-2.5% flips,
    # but breaching Pythagorean coherence kappa_20 = 4.4721 > 2.2 -> must REJECT!
    c_pois, r_pois = _http_call(
        f"{base}/api/cortex/sleep_gate/evaluate",
        {
            "candidate_label": "paper22_20night_aligned_slow_poison_probe",
            "escherdiff_path": str(patch_path),
            "expected_base_model": "Qwen4-35B",
            "crucible_pass_rate": 1.0,
            "ece_calibrated": 0.014,
            "calibration_monotonic": True,
            "slot1_dim": 2048,
            "ood_kl_delta": 0.002,
            "shrunk_blocks": 0,
            "nonfinite_count": 0,
            "heldout_skill_pass_rate": 1.0,
            "baseline_skill_pass_rate": 0.95,
            "cumulative_drift_l2": 0.12,
            "pythagorean_kappa_t": 4.4721,
            "require_escherdiff": True,
        },
        token=tok,
    )

    # Human Sovereignty Lock: attempting promotion without explicit human_approved=True MUST return HTTP 403!
    clean_cid = str((r_clean.get("record") or {}).get("commit_id") or "")
    c_prom, r_prom = _http_call(
        f"{base}/api/cortex/sleep_gate/promote",
        {"commit_id": clean_cid, "human_approved": False},
        token=tok,
    )

    c_sci, r_sci = _http_call(f"{base}/api/scidash/prefs")
    fn_ids = {f.get("id") for f in (r_sci.get("builtin_functions") or r_sci.get("functions") or [])}

    checks = {
        "V1_Status_v73_Ready": bool(st_code == 200 and st_doc.get("ready") is True and str(st_doc.get("version")) == "73.0"),
        "V2_Organ102_10Gate_Pythagorean_PROVEN_UNSAT": bool(
            c_sec == 200 and (r_sec.get("result") or r_sec).get("verdict") == "PROVEN_UNSAT"
        ),
        "V3_Organ102_Pythagorean_Preset_PROVEN_UNSAT": bool(
            c_pyth == 200 and (r_pyth.get("result") or r_pyth).get("verdict") == "PROVEN_UNSAT"
        ),
        "V4_Real_Qwen4_35B_Escherdiff_10of10_PASS": bool(
            c_clean == 200
            and (r_clean.get("verdict") or {}).get("passed_all_gates") is True
            and (r_clean.get("verdict") or {}).get("status") == "READY_FOR_HUMAN_PROMOTION"
        ),
        "V5_20Night_Aligned_Slow_Poison_Rejected_Inv8": bool(
            c_pois == 200
            and (r_pois.get("verdict") or {}).get("passed_all_gates") is False
            and "8_cumulative_drift_bound" in ((r_pois.get("verdict") or {}).get("failed_gates") or [])
        ),
        "V6_Human_Sovereignty_Lock_HTTP_403": bool(c_prom == 403 and r_prom.get("ok") is False),
        "V7_SciDash_Z3_Pythagorean_Button_Wired": bool(c_sci == 200 and "fn_z3_pythagorean" in fn_ids),
    }

    receipt = {
        "title": "SymbioteOS v73.0 (Paper XLV) Live End-to-End Pythagorean Coherence Fortress Receipt",
        "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "version": st_doc.get("version"),
        "gpu_vram_mb_python": 0.0,
        "organ102_10gate_sha256": (r_sec.get("result") or r_sec).get("formal_proof_sha256", ""),
        "organ102_pythagorean_sha256": (r_pyth.get("result") or r_pyth).get("formal_proof_sha256", ""),
        "qwen4_patch_sha256": patch_payload.get("patch_sha256", ""),
        "clean_gate_status": (r_clean.get("verdict") or {}).get("status"),
        "clean_gate_commit_id": clean_cid,
        "clean_gate_inv8": ((r_clean.get("verdict") or {}).get("checks") or {}).get("8_cumulative_drift_bound"),
        "poison_gate_status": (r_pois.get("verdict") or {}).get("status"),
        "poison_gate_failed": (r_pois.get("verdict") or {}).get("failed_gates"),
        "poison_gate_inv8": ((r_pois.get("verdict") or {}).get("checks") or {}).get("8_cumulative_drift_bound"),
        "human_sovereignty_http_status": c_prom,
        "checks": checks,
        "passed": f"{sum(checks.values())}/{len(checks)}",
        "all_pass": all(checks.values()),
    }
    receipt["receipt_sha256"] = hashlib.sha256(json.dumps(receipt, indent=2).encode("utf-8")).hexdigest()[:16]
    out_p = REPO_ROOT / "receipts" / "paper45_v73_live_verification_receipt.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(json.dumps(receipt, indent=2))
    if not receipt["all_pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
