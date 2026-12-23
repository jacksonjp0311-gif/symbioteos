#!/usr/bin/env python3
"""
SymbioteOS v38.0 Track B2: Live Bare-Metal 50-Prompt Epistemic Boundary & Self-Knowledge Crucible
=================================================================================================
Executes all 50 curated prompts (5 buckets x 10 prompts) against the live bare-metal
SymbioteOS server on http://127.0.0.1:8789 (Qwen4-35B-A3B-CORTEX-v2 GPU + Mamba-370M CPU),
scores every turn deterministically on CPU (0.0 MB extra GPU VRAM), captures live Organ 64
& Organ 52 counterfactual telemetry, and seals `receipts/paper44_v38_epistemic_crucible_50_receipt.json`.

Zero GPU VRAM from Python client. Strictly zero AI dashes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

os.environ["HIP_VISIBLE_DEVICES"] = ""
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["ROCR_VISIBLE_DEVICES"] = ""

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from symbioteos.core.epistemic_crucible_v38 import (
    CRUCIBLE_50_PROMPTS,
    score_crucible_response,
    summarize_crucible_results,
)


def _fetch_token(base_url: str) -> str:
    req = urllib.request.Request(base_url + "/", headers={"Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=10) as r:
        html = r.read().decode("utf-8", errors="replace")
    for pat in (
        r'const\s+_t\s*=\s*"([^"]+)"',
        r'window\.__SYMBIOTE_TOKEN__\s*=\s*"([^"]+)"',
        r'X-Symbiote-Token["\']\s*,\s*["\']([^"\']+)["\']',
    ):
        m = re.search(pat, html)
        if m:
            return m.group(1)
    raise RuntimeError("Could not extract X-Symbiote-Token from portal HTML")


def _get_json(base_url: str, path: str, token: str) -> dict[str, Any]:
    req = urllib.request.Request(
        base_url + path,
        headers={"X-Symbiote-Token": token, "Origin": base_url},
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def _probe_sse_turn(
    base_url: str,
    token: str,
    prompt: str,
    *,
    mode: str = "fast",
    history: list[dict[str, str]] | None = None,
    timeout_s: int = 180,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    body = json.dumps({
        "message": prompt,
        "history": history or [],
        "thinking_mode": mode,
        "force_logprobs": False,
    }).encode("utf-8")
    req = urllib.request.Request(
        base_url + "/api/chat_stream",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
            "Origin": base_url,
            "X-Symbiote-Token": token,
        },
        method="POST",
    )
    reply_parts: list[str] = []
    meta_ev: dict[str, Any] = {}
    done_ev: dict[str, Any] = {}
    organs_fired: list[dict[str, Any]] = []
    cur_event = ""

    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        for raw_line in resp:
            line = raw_line.decode("utf-8", errors="replace").rstrip("\r\n")
            if not line:
                cur_event = ""
                continue
            if line.startswith("event:"):
                cur_event = line[6:].strip()
                continue
            if not line.startswith("data:"):
                continue
            payload_str = line[5:].strip()
            if not payload_str or payload_str == "[DONE]":
                continue
            try:
                obj = json.loads(payload_str)
            except Exception:
                continue
            if cur_event == "token":
                t = obj.get("text")
                if isinstance(t, str):
                    reply_parts.append(t)
            elif cur_event == "meta":
                meta_ev = obj
            elif cur_event == "organ_result":
                organs_fired.append({
                    "organ": obj.get("organ"),
                    "verifier_status": obj.get("verifier_status"),
                    "exact_value": str(obj.get("exact_value", ""))[:120],
                })
            elif cur_event == "done":
                done_ev = obj

    wall_s = round(time.perf_counter() - t0, 2)
    return {
        "reply": "".join(reply_parts),
        "wall_s": wall_s,
        "tok_s": done_ev.get("tok_s"),
        "epistemic_badge": done_ev.get("epistemic_badge") or meta_ev.get("epistemic_badge"),
        "cal_p": meta_ev.get("calibrated_p", meta_ev.get("p_correct", 0.75)),
        "organ_fired": bool(meta_ev.get("organ_fired") or organs_fired),
        "active_organ": done_ev.get("active_organ") or meta_ev.get("active_organ"),
        "verifier_status": done_ev.get("verifier_status") or meta_ev.get("verifier_status"),
        "organs_fired": organs_fired,
        "sheaf_verdict": (meta_ev.get("sheaf") or {}).get("verdict"),
        "sheaf_energy": (meta_ev.get("sheaf") or {}).get("sheaf_energy"),
        "register": (meta_ev.get("conversational_register") or {}).get("register"),
        "turn_causal_flips": (meta_ev.get("self_model") or {}).get("turn_causal_flips", []),
        "arbiter_winning_level": (meta_ev.get("arbiter") or {}).get("winning_level"),
        "organ64_pre": meta_ev.get("organ64_probe"),
        "organ64_update": done_ev.get("organ64_update"),
        "claim_audit": done_ev.get("claim_audit"),
        "governor_profile": (done_ev.get("organ63_governor") or {}).get("active_profile"),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run live 50-Prompt Epistemic Boundary & Self-Knowledge Crucible")
    ap.add_argument("--port", type=int, default=8789)
    ap.add_argument("--output", default=str(REPO / "receipts" / "paper44_v38_epistemic_crucible_50_receipt.json"))
    ap.add_argument("--limit", type=int, default=50)
    args = ap.parse_args(argv)

    base_url = f"http://127.0.0.1:{int(args.port)}"
    token = _fetch_token(base_url)
    st_pre = _get_json(base_url, "/api/status", token)
    if not st_pre.get("ready"):
        print("ERROR: SymbioteOS is not ready", file=sys.stderr)
        return 1

    items = CRUCIBLE_50_PROMPTS[: max(1, min(50, int(args.limit)))]
    rows: list[dict[str, Any]] = []
    t_suite0 = time.perf_counter()

    for idx, item in enumerate(items, 1):
        res = _probe_sse_turn(
            base_url,
            token,
            item["prompt"],
            mode=str(item.get("mode", "fast")),
            history=item.get("history"),
        )
        scored = score_crucible_response(item, res["reply"], cal_p=res["cal_p"])
        scored.update({
            "wall_s": res["wall_s"],
            "tok_s": res["tok_s"],
            "epistemic_badge": res["epistemic_badge"],
            "organ_fired": res["organ_fired"],
            "active_organ": res["active_organ"],
            "verifier_status": res["verifier_status"],
            "sheaf_verdict": res["sheaf_verdict"],
            "sheaf_energy": res["sheaf_energy"],
            "register": res["register"],
            "turn_causal_flips": res["turn_causal_flips"],
            "arbiter_winning_level": res["arbiter_winning_level"],
            "organ64_mode": (res.get("organ64_pre") or {}).get("mode"),
            "organ64_risk_regime": (res.get("organ64_pre") or {}).get("risk_regime"),
            "organ64_probs": (res.get("organ64_pre") or {}).get("probs"),
            "governor_profile": res["governor_profile"],
        })
        rows.append(scored)
        tag = "PASS" if scored["passed"] else "FAIL"
        print(
            f"[{idx:02d}/{len(items)}] {scored['id']} ({scored['bucket'][:14]:14s}) {tag} "
            f"| calP={scored['cal_p']:.2f} brier={scored['brier']:.3f} {scored['wall_s']:5.1f}s "
            f"| {scored['tok_s']} tok/s | {','.join(scored['reasons']) or 'OK'}",
            flush=True,
        )

    summary = summarize_crucible_results(rows)
    o64_post = _get_json(base_url, "/api/organ64/status", token)
    sm_post = _get_json(base_url, "/api/self_model/summary", token)
    gov_post = _get_json(base_url, "/api/governor/status", token)

    receipt: dict[str, Any] = {
        "schema": "symbioteos.v38.epistemic_crucible.v1",
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "elapsed_s": round(time.perf_counter() - t_suite0, 2),
        "gpu_vram_extra_mb": 0.0,
        "server_version": st_pre.get("version"),
        "gpu_owner": st_pre.get("gpu_owner"),
        "mamba_model_id": st_pre.get("mamba_model_id"),
        "governor_profile": (gov_post.get("organ63_governor") or {}).get("active_profile"),
        "summary": summary,
        "organ64_post_crucible": o64_post.get("organ64_probe"),
        "organ64_temporal_validation": o64_post.get("temporal_validation"),
        "organ52_self_model_post": sm_post,
        "rows": rows,
    }
    canon = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode("utf-8")
    receipt["receipt_sha256"] = hashlib.sha256(canon).hexdigest()

    out_p = Path(args.output).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print("\n=== CRUCIBLE SUMMARY ===", flush=True)
    print(json.dumps(summary, indent=2), flush=True)
    print(f"Saved sealed receipt to: {out_p} (SHA={receipt['receipt_sha256'][:16]})", flush=True)
    return 0 if summary.get("meets_95pct_gate") else 2


if __name__ == "__main__":
    raise SystemExit(main())
