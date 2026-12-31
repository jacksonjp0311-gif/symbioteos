"""
SymbioteOS v105.0 Pure-CPU CLI Tool: Growing Local Scientific Database Ingestor
===============================================================================
Usage:
  python scripts/ingest_local_db.py --pack-type oeis --source path/to/stripped.gz --names path/to/names.gz --dry-run
  python scripts/ingest_local_db.py --pack-type chem --source path/to/ligands.smi --pack-id my_ligands

Enforces HIP/CUDA/ROCR_VISIBLE_DEVICES="-1" (0.0 MB GPU VRAM) and disk quota caps.
Strictly zero AI dashes.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from symbioteos.core.db_ingestors import SUPPORTED_PACK_TYPES, ingest_local_dataset
from symbioteos.core.organ_db_hub import DEFAULT_DB_QUOTA_GB, OrganDBHub


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest a local scientific dataset into SymbioteOS OrganDBHub (0.0 MB GPU VRAM).")
    parser.add_argument("--pack-type", choices=SUPPORTED_PACK_TYPES, required=True, help="Dataset format/domain type.")
    parser.add_argument("--source", required=True, help="Path to local dataset file (.gz, .csv, .tsv, .smi, .json, .jsonl, .parquet).")
    parser.add_argument("--names", default=None, help="Optional OEIS names.gz companion file.")
    parser.add_argument("--pack-id", default="", help="Optional pack identifier stored in db_hub_manifest.json.")
    parser.add_argument("--db-dir", default=None, help="Optional override for OrganDBHub directory (default: %LOCALAPPDATA%\\SymbioteOS\\databases).")
    parser.add_argument("--quota-gb", type=float, default=DEFAULT_DB_QUOTA_GB, help="Disk quota ceiling in GB.")
    parser.add_argument("--max-rows", type=int, default=25_000, help="Maximum rows to ingest in one pass.")
    parser.add_argument("--dry-run", action="store_true", help="Estimate indexed size and preview sample rows without writing.")
    args = parser.parse_args()

    hub = OrganDBHub(db_dir=args.db_dir, quota_gb=args.quota_gb)
    res = ingest_local_dataset(
        hub,
        source_path=args.source,
        pack_type=args.pack_type,
        pack_id=args.pack_id,
        names_path=args.names,
        max_rows=args.max_rows,
        dry_run=bool(args.dry_run),
    )
    print(json.dumps(res, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
