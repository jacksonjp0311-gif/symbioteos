"""
SymbioteOS v107.0 CLI: 12-Prompt Behavioral Adversarial & Frozen-Organ Eval Suite.
Usage:
  python scripts/run_behavioral_eval.py --mode cpu-sim
  python scripts/run_behavioral_eval.py --mode live --url http://127.0.0.1:8789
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

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from symbioteos.core.behavioral_eval_suite import (
    run_behavioral_eval_cpu_sim,
    run_behavioral_eval_live,
)


def main() -> int:
    ap = argparse.ArgumentParser(description="Run SymbioteOS v107.0 Behavioral Adversarial Eval Suite.")
    ap.add_argument("--mode", choices=("cpu-sim", "live"), default="cpu-sim")
    ap.add_argument("--url", default="http://127.0.0.1:8789")
    ap.add_argument("--limit", type=int, default=12)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    res = (
        run_behavioral_eval_cpu_sim()
        if args.mode == "cpu-sim"
        else run_behavioral_eval_live(base_url=args.url, limit=args.limit)
    )
    txt = json.dumps(res, indent=2)
    if args.out:
        Path(args.out).write_text(txt + "\n", encoding="utf-8")
    print(txt)
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
