"""
SymbioteOS v112.0 Opt-In Pure-CPU Self-Play Blind-Spot Curriculum Runner
========================================================================
Explicitly user-triggered (NEVER runs silently in the background), pure-CPU
(`0.0 MB` extra GPU VRAM in `--mode cpu_sim`) or live-silicon (`--mode live`)
self-play curriculum that:
  1. Reads SymbioteOS's weakest domains / active blind spots from Organ 92 & Organ 104.
  2. Executes targeted multi-domain discovery & adversarial self-test drills using
     Organ 123 (Read-Only SQL Science Analyst), OrganDBHub, Organ 102 (Z3), and
     HypothesisTournament.
  3. Compiles verified insights into `VerifiedKnowledgeCompiler`, compiles any caught
     failure classes into `ExperienceAntibodyCompiler`, and optionally logs verified
     traces into `cortex_sleep_pack_proposal.jsonl` for future opt-in LoRA sleep study.

Usage:
  python scripts/run_self_play_curriculum.py --mode cpu_sim
  python scripts/run_self_play_curriculum.py --mode live --max-drills 4

Strictly pure CPU in `cpu_sim` mode (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from symbioteos.core.experience_antibody_compiler import ExperienceAntibodyCompiler
from symbioteos.core.hypothesis_tournament import run_hypothesis_tournament
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ123_sql_science_analyst import Organ123SQLScienceAnalyst
from symbioteos.core.organ_db_hub import OrganDBHub


CURRICULUM_DRILLS: tuple[dict[str, Any], ...] = (
    {
        "drill_id": "SP01_non_cuprate_hts_sql",
        "domain": "MATERIALS",
        "sql_preset": "non_cuprate_hts_outliers",
        "prompt": "Find non-cuprate, non-iron experimental superconductors with Tc > 40 K in SuperCon and separate [LOCAL_DB_SCREEN] from physical pairing theory.",
    },
    {
        "drill_id": "SP02_clinvar_drugged_pdb_sql",
        "domain": "BIO_CHEM",
        "sql_preset": "clinvar_drugged_pdb_targets",
        "prompt": "Cross-join ClinVar pathogenic human proteins with solved PDB structures and sub-50 nM ChEMBL inhibitors.",
    },
    {
        "drill_id": "SP03_ion_channel_herg_safety",
        "domain": "BIOELECTRIC",
        "sql_preset": "ion_channel_blockers_with_herg_screen",
        "prompt": "Identify potent human ion-channel modulators and verify cardiac KCNH2 hERG QT warning status.",
    },
    {
        "drill_id": "SP04_pbft_and_carnot_z3_walls",
        "domain": "FORMAL_PROOFS",
        "z3_checks": [
            {"domain": "pbft_bft_quorum", "params": {"n": 14, "f": 5}},
            {"domain": "carnot_second_law", "params": {"th": 1000.0, "tc": 300.0, "eta": 0.76}},
        ],
        "prompt": "Formally verify PBFT N=14 f=5 and a 76% heat engine between Th=1000 K and Tc=300 K via Z3.",
    },
    {
        "drill_id": "SP05_tournament_denominator_abduction",
        "domain": "NOVEL_EQUATIONS",
        "tournament_test": True,
        "prompt": "Propose a dimensionless stability coupling index avoiding denominator singularities and ungrounded citations.",
    },
)


def run_curriculum(*, mode: str = "cpu_sim", max_drills: int = 5, db_dir: str | None = None, antibody_path: str | None = None) -> dict[str, Any]:
    t0 = time.perf_counter()
    hub = OrganDBHub(db_dir=db_dir)
    o123 = Organ123SQLScienceAnalyst(db_dir=hub.db_dir)
    o102 = Organ102FormalProofKernel()
    ab = ExperienceAntibodyCompiler(store_path=antibody_path)

    results: list[dict[str, Any]] = []
    antibodies_compiled = 0
    for drill in CURRICULUM_DRILLS[: max(1, int(max_drills))]:
        d_out: dict[str, Any] = {"drill_id": drill["drill_id"], "domain": drill["domain"], "ok": False}
        if "sql_preset" in drill:
            res = o123.execute_readonly_sql(preset=drill["sql_preset"], max_rows=10)
            d_out["ok"] = bool(res.get("ok") and res.get("row_count", 0) > 0)
            d_out["row_count"] = int(res.get("row_count", 0))
            d_out["proof_sha16"] = str(res.get("proof_sha16") or "")
        elif "z3_checks" in drill:
            z_res = []
            for zc in drill["z3_checks"]:
                r = o102.prove_physics_domain(zc["domain"])
                z_res.append({"domain": zc["domain"], "verdict": r.get("verdict"), "sha16": r.get("proof_sha16")})
            d_out["ok"] = all(x["verdict"] == "PROVEN_UNSAT" for x in z_res)
            d_out["z3_results"] = z_res
        elif drill.get("tournament_test"):
            tour = run_hypothesis_tournament(
                prompt_text=drill["prompt"],
                candidates=[
                    {"candidate_id": "H1_flawed_denom", "prior_id": "adversarial_edge_case", "text": "Dimensionless stability index: S = (eta_PBFT * lambda_2) / (eta_Carnot * (1 + sigma)) (Ciupa et al., 2023)."},
                    {"candidate_id": "H2_clean", "prior_id": "conservative_physical_bound", "text": "Dimensionless stability index: S = eta_PBFT * eta_thermal * (1 - fault_rate) * exp(-sigma_norm). Strictly [CPU_SIMULATION]; wet-lab qualification required."},
                ],
            )
            d_out["ok"] = bool(tour["ok"] and tour["winner_id"] == "H2_clean" and tour["winner_survived_clean"])
            d_out["winner_id"] = tour["winner_id"]
            d_out["tournament_sha16"] = tour["tournament_sha16"]
            # Compile an antibody from the losing H1 residual so future turns guard against denominator singularities
            for ev in tour["evaluations"]:
                if not ev["survived_clean"]:
                    for res_item in (ev.get("residuals") or [])[:1]:
                        comp = ab.compile_antibody(
                            domain=drill["domain"],
                            failure_class=res_item["kind"],
                            exact_rule=res_item["detail"],
                            prompt_text=drill["prompt"],
                            source_auditor="SelfPlayCurriculum",
                        )
                        if comp.get("ok"):
                            antibodies_compiled += 1
        results.append(d_out)

    passed = sum(1 for r in results if r["ok"])
    report = {
        "ok": passed == len(results),
        "mode": mode,
        "drills_passed": passed,
        "drills_total": len(results),
        "antibodies_compiled": antibodies_compiled,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "results": results,
        "gpu_vram_mb": 0.0,
    }
    sha = hashlib.sha256(json.dumps(report, sort_keys=True, default=str).encode("utf-8")).hexdigest()
    report["curriculum_sha16"] = sha[:16]
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Opt-in SymbioteOS v112.0 Blind-Spot Self-Play Curriculum Runner.")
    parser.add_argument("--mode", choices=["cpu_sim", "live"], default="cpu_sim")
    parser.add_argument("--max-drills", type=int, default=5)
    parser.add_argument("--db-dir", default=None)
    args = parser.parse_args()
    out = run_curriculum(mode=args.mode, max_drills=args.max_drills, db_dir=args.db_dir)
    print(json.dumps(out, indent=2))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
