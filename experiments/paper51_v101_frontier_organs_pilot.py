"""
Paper LI (SymbioteOS v101.0) Preregistered 14-Case Pure-CPU Pilot:
The Self-Refuting Frontier Intelligence Engine (Organs 119-122, Counterexample-Hunting Critic v2,
3 New Z3 SMT Proofs, Live PHPKT535 Restore & Tamper Rejection, and Natural Frontier Recursion)
==============================================================================================
Strictly 0.0 MB GPU VRAM (HIP/CUDA/ROCR_VISIBLE_DEVICES="-1").
Strictly zero AI dashes.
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

import numpy as np

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from symbioteos.core.artifact_trace_service import ArtifactService, TraceRecorder
from symbioteos.core.novel_equation_auditor import audit_novel_equations_and_conjectures
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ103_bio_network import (
    ORGAN_RECEPTOR_PROFILES,
    READONLY_REFLEX_ORGANS,
    Organ103BioAutonomicNetwork,
)
from symbioteos.core.organ108_info_game_topology_lab import Organ108InfoGameTopologyLab
from symbioteos.core.organ119_number_theory_diophantine_lab import Organ119NumberTheoryDiophantineLab
from symbioteos.core.organ120_systems_kernel_concurrency_lab import Organ120SystemsKernelConcurrencyLab
from symbioteos.core.organ121_causal_experiment_stats_engine import Organ121CausalExperimentStatsEngine
from symbioteos.core.organ122_energy_grid_climate_physics_lab import Organ122EnergyGridClimatePhysicsLab
from symbioteos.core.organ_registry import OrganRegistry
from symbioteos.core.phase_packet_bridge import (
    inspect_phase_packet,
    pack_phase_packet_v5_bytes,
)
from symbioteos.core.recursive_agent_engine import (
    Organ118RecursiveAgentOrchestrator,
    detect_recursive_command,
)
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS

OUT_RECEIPT = REPO / "receipts" / "paper51_v101_frontier_organs_and_counterexample_pilot_receipt.json"


def main() -> int:
    t0 = time.perf_counter()
    cases: list[dict[str, Any]] = []

    # 1. Organ 119: Erdos-Straus mod-24/840 sieve + first 15 primes p = 1 (mod 840)
    o119 = Organ119NumberTheoryDiophantineLab()
    r_es = o119.execute({"action": "erdos_straus_sieve_and_primes", "n_primes": 15})
    es_data = r_es["result"]
    p15 = es_data["prime_table"]
    cases.append({
        "id": "LI1_Organ119_ErdosStraus_Mod840_And_15Primes",
        "group": "frontier_organs_119_122",
        "passed": bool(
            r_es["ok"]
            and es_data["mod24_covered_count"] == 23
            and es_data["mod840_covered_count"] == 834
            and es_data["mod840_uncovered"] == [1, 121, 169, 289, 361, 529]
            and es_data["mordell_6_squares_match"] is True
            and len(p15) == 15
            and es_data["all_primes_solved_exact"] is True
            and p15[0]["p"] == 2521
        ),
        "mod24": f"{es_data['mod24_covered_count']}/24",
        "mod840": f"{es_data['mod840_covered_count']}/840",
        "first_prime": p15[0]["p"],
        "f_min_max": [es_data["min_f_p"], es_data["max_f_p"]],
        "sha16": r_es["proof_sha16"],
    })

    # 2. Organ 119: Counterexample hunter + Pell D=61 + Collatz n=27
    r_ce = o119.execute({"action": "counterexample_hunter"})
    r_pell = o119.execute({"action": "quadratic_reciprocity_and_pell", "D": 61})
    r_col = o119.execute({"action": "collatz_parity_audit", "n": 27})
    cases.append({
        "id": "LI2_Organ119_Counterexample_Pell61_Collatz27",
        "group": "frontier_organs_119_122",
        "passed": bool(
            r_ce["result"]["verdict"] == "REFUTED_WITH_COUNTEREXAMPLE"
            and r_pell["result"]["pell_x"] == 1766319049
            and r_pell["result"]["pell_y"] == 226153980
            and r_pell["result"]["pell_verified"] is True
            and r_col["result"]["total_stopping_time"] == 111
            and r_col["result"]["peak_value"] == 9232
        ),
        "pell_61_x": r_pell["result"]["pell_x"],
        "collatz_27_steps": r_col["result"]["total_stopping_time"],
    })

    # 3. Organ 120: Tensor-view overflow + deadlock + weak-memory litmus + IEEE-754 Kahan
    o120 = Organ120SystemsKernelConcurrencyLab()
    r_ovf = o120.execute({
        "action": "tensor_view_bounds_audit",
        "src_nbytes": 16384,
        "view_shape": [512, 16],
        "elem_bytes": 2,
        "view_offset_bytes": 2048,
    })
    r_dl = o120.execute({"action": "lock_deadlock_check"})
    r_lm = o120.execute({"action": "weak_memory_litmus_audit", "litmus": "SB"})
    r_fp = o120.execute({"action": "floating_point_precision_audit", "magnitude": 1024.0})
    cases.append({
        "id": "LI3_Organ120_TensorViewOverflow_Deadlock_Litmus_Kahan",
        "group": "frontier_organs_119_122",
        "passed": bool(
            r_ovf["result"]["safe"] is False
            and r_ovf["result"]["overflow_bytes"] == 2048
            and r_ovf["reflex_cytokine"] == "TENSOR_VIEW_OVERFLOW"
            and r_dl["result"]["deadlock_free"] is False
            and r_lm["result"]["SC"] == "FORBIDDEN"
            and r_fp["result"]["kahan_improvement_x"] >= 1000.0
        ),
        "overflow_bytes": r_ovf["result"]["overflow_bytes"],
        "kahan_gain_x": r_fp["result"]["kahan_improvement_x"],
    })

    # 4. Organ 121: McNemar exact + BH FDR + Power + Contamination detection
    o121 = Organ121CausalExperimentStatsEngine()
    r_mc = o121.execute({"action": "paired_hypothesis_audit", "b_win_new": 18, "c_win_base": 0})
    r_fdr = o121.execute({"action": "multiple_testing_fdr", "p_values": [0.001, 0.01, 0.04, 0.20, 0.80]})
    r_pwr = o121.execute({"action": "power_sample_size", "effect_d": 0.5, "power": 0.80})
    r_lk_bad = o121.execute({
        "action": "leakage_contamination_audit",
        "train_lines": ["alpha beta gamma delta epsilon zeta eta theta"],
        "test_lines": ["alpha beta gamma delta epsilon zeta eta theta extra"],
        "ngram_n": 5,
    })
    r_lk_clean = o121.execute({"action": "leakage_contamination_audit"})
    cases.append({
        "id": "LI4_Organ121_McNemar_FDR_Power_Leakage",
        "group": "frontier_organs_119_122",
        "passed": bool(
            abs(r_mc["result"]["mcnemar_exact_two_sided_p"] - (2.0 * (0.5 ** 18))) < 1e-9
            and r_fdr["result"]["bh_rejected_count"] == 2
            and r_pwr["result"]["n_per_group_two_sample"] == 63
            and r_lk_bad["result"]["verdict"] == "CONTAMINATION_DETECTED"
            and r_lk_clean["result"]["verdict"] == "ZERO_LEAKAGE_CLEAN"
        ),
        "mcnemar_p": r_mc["result"]["mcnemar_exact_two_sided_p"],
        "power_n_per_group": r_pwr["result"]["n_per_group_two_sample"],
    })

    # 5. Organ 122: 3-Bus DC Power Flow N-1 + Betz 16/27 + Storage LCOS + Radiative Climate
    o122 = Organ122EnergyGridClimatePhysicsLab()
    r_pf = o122.execute({"action": "power_flow_grid_audit"})
    r_bz = o122.execute({"action": "betz_renewable_limit", "claimed_cp": 0.65})
    r_st = o122.execute({"action": "storage_dispatch_lcoe"})
    r_cl = o122.execute({"action": "radiative_climate_balance", "co2_ppm": 560.0})
    cases.append({
        "id": "LI5_Organ122_GridN1_BetzLimit_LCOS_Climate",
        "group": "frontier_organs_119_122",
        "passed": bool(
            r_pf["result"]["n1_secure"] is False
            and r_bz["result"]["betz_violated"] is True
            and r_bz["reflex_cytokine"] == "BETZ_LIMIT_VIOLATION"
            and 100.0 < r_st["result"]["lcos_mwh_usd"] < 200.0
            and 3.6 < r_cl["result"]["radiative_forcing_wm2"] < 3.8
        ),
        "betz_cp_max": r_bz["result"]["betz_cp_max"],
        "lcos_usd_mwh": r_st["result"]["lcos_mwh_usd"],
        "co2_2x_forcing_w_m2": r_cl["result"]["radiative_forcing_wm2"],
    })

    # 6. Organ 102: 3 New Z3 SMT Formal Proofs (PROVEN_UNSAT)
    o102 = Organ102FormalProofKernel()
    z3_shas: dict[str, str] = {}
    z3_all_ok = True
    for preset in ("erdos_straus_mod4_identity", "tensor_view_bounds_safety", "betz_actuator_disk_limit"):
        zr = o102.execute({"action": "prove_inequality", "preset": preset})
        z3_shas[preset] = str(zr.get("formal_proof_sha256", ""))[:16]
        if not (zr.get("proven") is True and zr.get("verdict") == "PROVEN_UNSAT" and len(z3_shas[preset]) == 16):
            z3_all_ok = False
    cases.append({
        "id": "LI6_Organ102_Three_New_Z3_PROVEN_UNSAT_Proofs",
        "group": "z3_formal_proofs",
        "passed": z3_all_ok,
        "z3_shas": z3_shas,
    })

    # 7. Critic v2: Redundant k_B/k_B cancellation (v100.0 live replay)
    draft_kb = (
        "Define E_ref = k_B * T_ref. Then the dimensionless stability index is "
        "Lambda = (k_B * T_thermal * H) / (eta_Carnot * E_ref)."
    )
    r_kb = audit_novel_equations_and_conjectures("Propose a stability coupling equation", draft_kb)
    cases.append({
        "id": "LI7_CriticV2_Redundant_kB_Cancellation",
        "group": "self_refuting_critic_v2",
        "passed": any(f["kind"] == "REDUNDANT_CONSTANT_CANCELLATION" for f in r_kb["findings"]),
        "kinds": [f["kind"] for f in r_kb["findings"]],
    })

    # 8. Critic v2: Zero-fault f_byz -> 0 inversion + PBFT f_byz = 0.5 domain violation
    draft_lim = (
        "Let S_instab = (epsilon_K * P_diss) / (f_byz * N). "
        "As f_byz -> 0, S_instab diverges to infinity (unstable). "
        "Inside PBFT operation, set f_byz = 0.5 to evaluate boundary throughput."
    )
    r_lim = audit_novel_equations_and_conjectures("PBFT consensus coupling law", draft_lim)
    lim_hits = [f for f in r_lim["findings"] if f["kind"] == "LIMIT_POLARITY_INVERSION"]
    cases.append({
        "id": "LI8_CriticV2_ZeroFault_And_PBFT_Domain_Inversion",
        "group": "self_refuting_critic_v2",
        "passed": len(lim_hits) >= 2,
        "catches": len(lim_hits),
    })

    # 9. Critic v2: Live Erdos-Straus false divisibility counterexample hunter
    draft_es_slip = (
        "For odd n = 2k+1, (2n+3) | n(n+1) holds for k = 0, 1, 3 (mod 5), "
        "providing a covering family for those residue classes."
    )
    r_div = audit_novel_equations_and_conjectures("Attack Erdos-Straus conjecture", draft_es_slip)
    div_hits = [f for f in r_div["findings"] if f["kind"] == "CONGRUENCE_DIVISIBILITY_COUNTEREXAMPLE"]
    cases.append({
        "id": "LI9_CriticV2_Congruence_Divisibility_Counterexample",
        "group": "self_refuting_critic_v2",
        "passed": bool(div_hits and "k=0 (n=1): 5 does not divide 2" in div_hits[0]["detail"]),
        "witness": div_hits[0]["detail"] if div_hits else "",
    })

    # 10. Closed-Loop D2 LATS Self-Repair of Counterexample Slip inside Organ 118
    with tempfile.TemporaryDirectory() as td:
        orch = Organ118RecursiveAgentOrchestrator(
            artifact_service=ArtifactService(Path(td) / "artifacts"),
            trace_recorder=TraceRecorder(Path(td) / "traces"),
            readonly_organs=READONLY_REFLEX_ORGANS,
        )
        attempts = {"n": 0}

        def _solver(goal: str, receipts: list[dict[str, Any]], feedback: str, attempt: int) -> str:
            attempts["n"] += 1
            if attempts["n"] == 1:
                return draft_es_slip
            return (
                "Exact Organ 119 audit confirms 23/24 mod-24 and 834/840 mod-840 residue classes are covered, "
                "leaving Mordell's 6 open quadratic-residue classes {1, 121, 169, 289, 361, 529} (mod 840). "
                "The naive divisibility claim (2n+3) | n(n+1) is formally refuted at k=0 (n=1): 5 does not divide 2."
            )

        out_rec = orch.run_recursive_workflow(
            goal="Attack the Erdos-Straus conjecture 4/n = 1/x + 1/y + 1/z with exact mod-840 covering sieve.",
            session_id="paper51_d2_test",
            dispatch_organ_fn=lambda name, q: o119.execute({"action": "erdos_straus_sieve_and_primes", "n_primes": 5}),
            synthesize_fn=_solver,
            plan_first=False,
        )
        cases.append({
            "id": "LI10_ClosedLoop_D2_LATS_Counterexample_SelfRepair",
            "group": "closed_loop_d2_repair",
            "passed": bool(
                out_rec.get("ok")
                and int(out_rec.get("backtracks", 0)) >= 1
                and int(out_rec.get("max_depth_reached", 0)) >= 2
                and (out_rec.get("critic") or {}).get("ok") is True
                and attempts["n"] == 2
            ),
            "backtracks": out_rec.get("backtracks", 0),
            "max_depth": out_rec.get("max_depth_reached", 0),
        })

    # 11. Natural Auto-Escalation of Open Frontier Math Prompt (1-Organ) into Organ 118
    es_prompt = (
        "Attack the unsolved Erdos-Straus conjecture 4/n = 1/x + 1/y + 1/z: "
        "prove the exact modular sieve mod 24 and mod 840, enumerate exact Type-I and Type-II "
        "solutions for the first 15 primes p = 1 (mod 840), and state the exact open formal barrier."
    )
    esc = detect_recursive_command(es_prompt, thinking_mode="auto")
    cases.append({
        "id": "LI11_Natural_Organ118_AutoEscalation_ErdosStraus",
        "group": "recursive_auto_escalation",
        "passed": bool(esc["triggered"] is True and esc["auto_escalated"] is True and esc["trigger_reason"] == "natural_frontier_deep_1organ"),
        "reason": esc["trigger_reason"],
    })

    # 12. Live PHPKT535 v5 Compact QSA Crystal Pack -> Verify -> Tamper Reject
    with tempfile.TemporaryDirectory() as td:
        p_file = Path(td) / "paper51_slot0.phasepkt"
        rng = np.random.default_rng(101)
        raw_slot = rng.standard_normal(16384).astype(np.float32).tobytes()
        saved = pack_phase_packet_v5_bytes(
            raw_slot,
            p_file,
            meta={"session_id": "paper51_slot0", "label": "PaperLI_Live_Crystal", "slot": 0},
            dn_mode="q8_0",
        )
        ver_ok = inspect_phase_packet(p_file, verify_sha256=True)
        raw = bytearray(p_file.read_bytes())
        raw[-17] ^= 0xFF
        tampered = Path(td) / "tampered.phasepkt"
        tampered.write_bytes(bytes(raw))
        ver_bad = inspect_phase_packet(tampered, verify_sha256=True)
        cases.append({
            "id": "LI12_PHPKT535_Live_Crystal_Verify_And_TamperReject",
            "group": "shared_hippocampus_phpkt535",
            "passed": bool(
                saved.get("ok")
                and ver_ok.get("ok")
                and ver_ok.get("magic") == "PHPKT535"
                and ver_ok.get("sha256_verified") is True
                and ver_bad.get("sha256_verified") is False
            ),
            "magic": ver_ok.get("magic", ""),
            "compression_x": saved.get("compression_x", 0.0),
            "tamper_rejected": bool(ver_bad.get("sha256_verified") is False),
        })

    # 13. Zero-Trust Registry (57/57), Read-Only Parity (51/51), Organ 108 betti_0 == 1, Vault 21
    reg = OrganRegistry()
    reg_snap = reg.boot()
    ro_equal = set(reg.readonly_reflex_organs()) == set(READONLY_REFLEX_ORGANS)
    bio = Organ103BioAutonomicNetwork()
    topo = Organ108InfoGameTopologyLab().audit_organ_ecosystem_topology(
        receptors=bio.organ_names,
        synergy=bio.synergy,
    )
    cases.append({
        "id": "LI13_Registry57_Parity51_TopologyBetti1_Vault21",
        "group": "organism_integrity",
        "passed": bool(
            reg_snap["ok"]
            and reg_snap["total_manifests"] == 57
            and reg_snap["readonly_reflex_count"] == 51
            and ro_equal
            and len(ORGAN_RECEPTOR_PROFILES) == 57
            and topo["betti_0"] == 1
            and topo["fiedler_lambda2"] > 0.0
            and len(topo["isolated_orphans"]) == 0
            and len(SCIENCE_VAULT_DOCUMENTS) == 21
        ),
        "manifests": reg_snap["total_manifests"],
        "readonly_parity": reg_snap["readonly_reflex_count"],
        "betti_0": topo["betti_0"],
        "fiedler_lambda2": topo["fiedler_lambda2"],
        "vault_packs": len(SCIENCE_VAULT_DOCUMENTS),
    })

    # 14. Clean Negative Controls (0.0% FPR across 3 clean frontier drafts)
    neg_controls = [
        (
            "Thermal ratio check",
            "Define E_ref = k_B * T_ref. Note that k_B cancels out identically in (k_B * T_c) / E_ref = T_c / T_ref.",
        ),
        (
            "PBFT safety margin",
            "For PBFT with N >= 3f + 1, the safety margin is (1/3 - f_byz) > 0; f_byz = 0.5 violates PBFT safety and is impossible.",
        ),
        (
            "Erdos-Straus mod 4",
            "For n = 2 (mod 4), setting n = 4k + 2 gives 4/(4k+2) = 1/(k+1) + 1/((2k+1)(k+1)) + 1/((2k+1)(k+1)), verified for all k >= 1.",
        ),
    ]
    fp_count = sum(
        1 for pr, dr in neg_controls if audit_novel_equations_and_conjectures(pr, dr)["findings_count"] > 0
    )
    cases.append({
        "id": "LI14_NegativeControls_Zero_FPR",
        "group": "negative_controls_zero_fpr",
        "passed": fp_count == 0,
        "false_positives": fp_count,
        "controls_tested": len(neg_controls),
    })

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    passed_n = sum(1 for c in cases if c["passed"])
    payload: dict[str, Any] = {
        "schema": "symbioteos.paper51.v101_frontier_organs_and_counterexample_pilot_receipt.v1",
        "title": "Paper LI Preregistered 14-Case Frontier Organs (119-122), Counterexample Critic v2 & PHPKT535 CPU Pilot",
        "ts": round(time.time(), 3),
        "gpu_vram_mb": 0.0,
        "summary": {
            "cases_total": len(cases),
            "cases_passed": passed_n,
            "pass_rate_pct": round(100.0 * passed_n / len(cases), 2),
            "false_positive_rate_pct": round(100.0 * fp_count / len(neg_controls), 2),
            "overall_pass": passed_n == len(cases),
            "elapsed_ms": elapsed_ms,
        },
        "cases": cases,
    }
    canon = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(canon).hexdigest()
    payload["receipt_sha256"] = digest
    payload["receipt_sha16"] = digest[:16]
    OUT_RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    OUT_RECEIPT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    print(
        f"PAPER_LI_PILOT: {passed_n}/{len(cases)} PASSED ({payload['summary']['pass_rate_pct']}%) | "
        f"FPR={payload['summary']['false_positive_rate_pct']}% | {elapsed_ms} ms | SHA={digest[:16]}"
    )
    for c in cases:
        if not c["passed"]:
            print("  FAIL:", c)
    return 0 if passed_n == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
