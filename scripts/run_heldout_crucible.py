"""
SymbioteOS v114.0 CLI Runner: HeldOutCrucible-15 External Generalization Benchmark
==================================================================================
Runs the zero-overlap 15-task external generalization suite either deterministically
on pure CPU (`--mode cpu_exec`, `0.0 MB` VRAM) or end-to-end against live SymbioteOS
silicon (`--mode live_silicon` against `http://127.0.0.1:8789`).

Strictly zero AI dashes.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("HIP_VISIBLE_DEVICES", "-1")
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "-1")
os.environ.setdefault("ROCR_VISIBLE_DEVICES", "-1")

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from symbioteos.core.heldout_generalization_crucible import (
    run_heldout_crucible_cpu_exec,
    run_heldout_live_silicon_probe,
)


def main() -> int:
    ap = argparse.ArgumentParser(description="Run SymbioteOS HeldOutCrucible-15 external generalization benchmark.")
    ap.add_argument("--mode", choices=("cpu_exec", "live_silicon"), default="cpu_exec")
    ap.add_argument("--base-url", default="http://127.0.0.1:8789")
    ap.add_argument("--limit", type=int, default=3, help="Number of tasks for live_silicon mode.")
    ap.add_argument("--density", choices=("concise", "balanced", "exhaustive"), default="concise")
    ap.add_argument("--record", action="store_true", help="Append SHA-256 snapshot to intelligence_trajectory.jsonl.")
    ap.add_argument("--json", action="store_true", help="Print compact JSON payload.")
    args = ap.parse_args()

    if args.mode == "cpu_exec":
        res = run_heldout_crucible_cpu_exec(record=args.record)
    else:
        res = run_heldout_live_silicon_probe(
            base_url=args.base_url,
            limit=args.limit,
            response_density=args.density,
            record=args.record,
        )

    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(
            f"[HeldOutCrucible-15 | mode={res['mode']}] "
            f"passed={res['passed']}/{res['total']} score={res['composite_iq_score']} "
            f"elapsed_ms={res['elapsed_ms']} SHA:{res['crucible_sha16']}"
        )
        for c in res.get("cases") or []:
            mark = "PASS" if c.get("passed") else "FAIL"
            print(f"  [{mark}] {c['task_id']} ({c['track']}) -> {c.get('detail') or c.get('matched_tokens')}")
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
