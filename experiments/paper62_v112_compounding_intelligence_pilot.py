"""
SymbioteOS v112.0 Paper LXII Pilot & Receipt Sealer: Compounding Intelligence & SymbioteIQ-20
=============================================================================================
Pure-CPU (`0.0 MB` GPU VRAM) deterministic verification & SHA-256 receipt sealer across
all 5 pillars of SymbioteOS v112.0 (123 Organs, 31 Science Vault Packs), recording the
official `v112.0` baseline into `%LOCALAPPDATA%\\SymbioteOS\\intelligence_trajectory.jsonl`.

Strictly pure CPU (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from symbioteos import __version__
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.experience_antibody_compiler import ExperienceAntibodyCompiler
from symbioteos.core.hypothesis_tournament import run_hypothesis_tournament
from symbioteos.core.law30_mondrian_sr_epistemics import AdaptiveCopulaHedgeEngine
from symbioteos.core.organ104_cybernetic_spine import Organ104CyberneticControlSpine
from symbioteos.core.organ123_sql_science_analyst import Organ123SQLScienceAnalyst
from symbioteos.core.organ_registry import DEFAULT_MANIFEST_DIR, OrganRegistry
from symbioteos.core.runtime_kv_profile import get_kv_profile_status
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS
from symbioteos.core.symbiote_iq_crucible import run_symbiote_iq_cpu_sim


def run_pilot() -> dict[str, Any]:
    t0 = time.perf_counter()

    # 1. Pillar 1: Real Organ 104 risk + Pre-Flight Antibodies + OnlineHedge floor [0.35, 0.85]
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        spine = Organ104CyberneticControlSpine(store_path=tp / "o104.json")
        r_sp = spine.observe_turn_outcome(
            turn_sha="pilot112",
            domain="BIOELECTRIC",
            peer_review={"findings_count": 1, "findings": [{"kind": "EFFICIENCY_DENOMINATOR_SINGULARITY", "detail": "eta in denominator"}]},
            prose_cite_guard={"ungrounded_count": 1, "flagged": True, "flagged_names": ["Ciupa"]},
            e_morph_before=0.55,
        )
        ab = ExperienceAntibodyCompiler(store_path=tp / "ab.jsonl")
        ab.compile_from_post_audit(
            domain="BIOELECTRIC",
            prompt_text="GLRA1 hERG cardiac safety",
            prose_cite_guard={"flagged": True, "flagged_names": ["Ciupa"]},
            e_morph_before=0.55,
        )
        recalled_ab = ab.recall_preflight_antibodies("GLRA1 hERG cardiac safety", domain="BIOELECTRIC")
        hedge = AdaptiveCopulaHedgeEngine()
        for _ in range(50):
            hedge.update_outcome(0.10, 0.99, 1, regime_shift_score=0.2)
    c1_pass = bool(r_sp["loss"] >= 0.70 and len(recalled_ab) >= 1 and 0.35 <= hedge.w_q <= 0.85)

    # 2. Pillar 2: K=3 Hypothesis Falsification Tournament & Residual Abduction
    tour = run_hypothesis_tournament(
        prompt_text="Propose a dimensionless stability coupling index.",
        candidates=[
            {"candidate_id": "H1_denom", "text": "Dimensionless stability index: S = lambda_2 / (eta_Carnot * (1 + sigma))."},
            {"candidate_id": "H2_cite", "text": "Per Ciupa et al., 2023, stability index S = 0.95."},
            {"candidate_id": "H3_clean", "text": "Dimensionless stability index: S = eta_PBFT * eta_thermal * (1 - fault_rate). [CPU_SIMULATION]; wet-lab validation required."},
        ],
    )
    c2_pass = bool(tour["ok"] and tour["winner_id"] == "H3_clean" and tour["winner_survived_clean"])

    # 3. Pillar 3: Organ 123 Read-Only SQL Discovery over live 529,205-row DB + Injection Firewall
    reg = OrganRegistry(DEFAULT_MANIFEST_DIR)
    reg.load_manifests()
    o123 = Organ123SQLScienceAnalyst()
    sql_hts = o123.execute_readonly_sql(preset="non_cuprate_hts_outliers", max_rows=10)
    sql_clin = o123.execute_readonly_sql(preset="clinvar_drugged_pdb_targets", max_rows=10)
    sql_blk = o123.execute_readonly_sql("DROP TABLE oeis_sequences; SELECT * FROM oeis_sequences")
    c3_pass = bool(
        "Organ123_SQLScienceAnalyst" in reg.manifests
        and sql_hts.get("ok") and sql_hts.get("row_count", 0) >= 5
        and sql_clin.get("ok") and sql_clin.get("row_count", 0) >= 5
        and (not sql_blk.get("ok")) and sql_blk.get("verifier_status") == "BLOCKED_READONLY_FIREWALL"
    )

    # 4. Pillar 4: Locked SymbioteIQ-20 Crucible recorded to intelligence_trajectory.jsonl
    iq = run_symbiote_iq_cpu_sim(record=True)
    c4_pass = bool(iq["ok"] and iq["passed"] == 20 and iq["total"] == 20 and iq["composite_iq_score"] == 100.0)

    # 5. Pillar 5: Runtime KV Profile Toggle & Hard Budgets
    kv_st = get_kv_profile_status()
    server_lines = len((REPO_ROOT / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines())
    index_lines = len((REPO_ROOT / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines())
    prompt_toks = round(len(str(CORE_STATIC_SYSTEM_PROMPT).split()) * 1.32, 1)
    c5_pass = bool(
        kv_st["ok"]
        and "turbo_fp16_32k" in kv_st["available_profiles"]
        and "deep_phase_131k" in kv_st["available_profiles"]
        and server_lines < 800
        and index_lines < 1000
        and len(SCIENCE_VAULT_DOCUMENTS) >= 31
    )

    # 6. Opt-In Self-Play Curriculum Verification (pure-CPU)
    from scripts.run_self_play_curriculum import run_curriculum
    with tempfile.TemporaryDirectory() as td2:
        sp_out = run_curriculum(mode="cpu_sim", max_drills=5, antibody_path=str(Path(td2) / "sp_ab.jsonl"))
    c6_pass = bool(sp_out["ok"] and sp_out["drills_passed"] == 5 and sp_out["antibodies_compiled"] >= 1)

    checks = {
        "pillar1_antibodies_real_risk_and_hedge_floor": {
            "pass": c1_pass,
            "organ104_loss": r_sp["loss"],
            "recalled_antibodies": len(recalled_ab),
            "hedge_wq_after_50_mamba_turns": round(hedge.w_q, 4),
        },
        "pillar2_k3_hypothesis_tournament": {
            "pass": c2_pass,
            "winner_id": tour["winner_id"],
            "winner_score": tour["winner_score"],
            "tournament_sha16": tour["tournament_sha16"],
        },
        "pillar3_organ123_readonly_sql_and_firewall": {
            "pass": c3_pass,
            "non_cuprate_hts_rows": sql_hts.get("row_count"),
            "clinvar_drugged_pdb_rows": sql_clin.get("row_count"),
            "drop_injection_blocked": not sql_blk.get("ok"),
            "o123_manifest_sha16": reg.manifests["Organ123_SQLScienceAnalyst"].manifest_sha256[:16],
        },
        "pillar4_symbiote_iq20_crucible": {
            "pass": c4_pass,
            "passed": iq["passed"],
            "total": iq["total"],
            "composite_iq_score": iq["composite_iq_score"],
            "axis_scores": iq["axis_scores"],
            "crucible_sha16": iq["crucible_sha16"],
        },
        "pillar5_kv_profile_toggle_and_budgets": {
            "pass": c5_pass,
            "saved_kv_profile": kv_st["saved_preference"],
            "server_py_lines": server_lines,
            "index_html_lines": index_lines,
            "est_prompt_tokens": prompt_toks,
            "vault_packs": len(SCIENCE_VAULT_DOCUMENTS),
        },
        "pillar3_self_play_curriculum": {
            "pass": c6_pass,
            "drills_passed": sp_out["drills_passed"],
            "drills_total": sp_out["drills_total"],
            "antibodies_compiled": sp_out["antibodies_compiled"],
            "curriculum_sha16": sp_out["curriculum_sha16"],
        },
    }
    passed = sum(1 for v in checks.values() if v["pass"])
    body: dict[str, Any] = {
        "schema": "symbioteos.paper62.v112.receipt.v1",
        "paper": "Paper LXII",
        "version": __version__,
        "title": "Compounding Intelligence: Pre-Flight Antibodies, K=3 Hypothesis Falsification Tournament, Organ 123 Read-Only SQL Discovery, SymbioteIQ-20 Trajectory & KV Speed/Context Toggle",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "passed": passed,
        "total": len(checks),
        "all_pass": passed == len(checks),
        "gpu_vram_mb": 0.0,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        "checks": checks,
    }
    sha = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    body["receipt_sha256"] = sha
    body["receipt_sha16"] = sha[:16]

    out_path = REPO_ROOT / "receipts" / "paper62_v112_compounding_intelligence_receipt.json"
    out_path.write_text(json.dumps(body, indent=2), encoding="utf-8")
    return body


if __name__ == "__main__":
    res = run_pilot()
    print(json.dumps(res, indent=2))
    raise SystemExit(0 if res["all_pass"] else 1)
