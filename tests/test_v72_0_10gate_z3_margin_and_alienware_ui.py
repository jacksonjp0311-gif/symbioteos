"""
SymbioteOS v72.0 Tests:
  1. Organ 102 Z3 algebraic power normalization (^ -> **), abs/pow AST & 10-invariant explicit list
  2. 10-Invariant Zero-Trust Sleep Gate blocking cumulative slow-drift, telemetry spoofing & replay skew
  3. Negative-Margin Gate in cross-species log-odds fusion
  4. Alienware Living Chat Backdrop (distinct 3D-On vs 3D-Off identity) & zero-box Work-On Suggestions
Strictly CPU (0.0 MB GPU VRAM), zero AI dashes.
"""
from __future__ import annotations

import pathlib
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent


class TestV72AlienwareUIAnd10GateZ3(unittest.TestCase):
    def test_organ102_caret_power_abs_and_10_invariant_list(self) -> None:
        from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel

        k = Organ102FormalProofKernel()
        # Previously crashed with BitXor when Qwen4 wrote rho^2 or d^2!
        r_pow = k.prove_inequality(
            variables=["d", "rho"],
            assumptions=["rho > 0", "d >= 0", "d <= rho"],
            goal="d^2 <= rho^2",
            domain="real",
        )
        self.assertTrue(r_pow["ok"] and r_pow["proven"] and r_pow["verdict"] == "PROVEN_UNSAT")

        r_abs = k.prove_inequality(
            variables=["x"],
            assumptions=[],
            goal="abs(x) >= 0 and pow(x, 2) >= 0",
            domain="real",
        )
        self.assertTrue(r_abs["ok"] and r_abs["proven"])

        r_mod = k.prove_modular(lhs_expr="2^10", rhs_val=1024 % 17, modulus=17)
        self.assertTrue(r_mod["ok"] and r_mod["congruent"])

        sec = k.prove_security_invariant()
        self.assertTrue(sec["ok"] and sec["proven"] and sec["verdict"] == "PROVEN_UNSAT")
        self.assertEqual(sec["invariants_checked"], 10)
        inv_list = sec.get("invariants_list") or []
        self.assertGreaterEqual(len(inv_list), 11)
        joined = "\n".join(inv_list)
        self.assertIn("8_cumulative_drift_bound", joined)
        self.assertIn("9_telemetry_provenance_binding", joined)
        self.assertIn("10_replay_distribution_coverage", joined)
        self.assertIn("HUMAN_SOVEREIGNTY_LOCK", joined)

    def test_10_invariant_sleep_gate_catches_slow_poison_and_replay_skew(self) -> None:
        from symbioteos.core.cortex_sleep_gate import evaluate_sleep_candidate_gate

        base_kw = dict(
            candidate_label="v72_test_cand",
            crucible_pass_rate=0.98,
            ece_calibrated=0.015,
            calibration_monotonic=True,
            slot1_dim=2048,
            ood_kl_delta=0.004,
            shrunk_blocks=0,
            nonfinite_count=0,
            heldout_skill_pass_rate=1.0,
            baseline_skill_pass_rate=0.85,
            cumulative_drift_l2=0.06,
            telemetry_provenance_verified=True,
            unverified_records_count=0,
            replay_tv_distance=0.05,
            min_cluster_coverage=0.80,
        )
        v_ok = evaluate_sleep_candidate_gate(**base_kw)
        self.assertEqual(len(v_ok["checks"]), 10)
        self.assertTrue(v_ok["passed_all_gates"])
        self.assertEqual(v_ok["status"], "READY_FOR_HUMAN_PROMOTION")

        # Attack 1: Slow multi-night cumulative drift (> 0.15)
        v_drift = evaluate_sleep_candidate_gate(**{**base_kw, "cumulative_drift_l2": 0.24})
        self.assertFalse(v_drift["passed_all_gates"])
        self.assertIn("8_cumulative_drift_bound", v_drift["failed_gates"])

        # Attack 2: Spoofed telemetry record
        v_prov = evaluate_sleep_candidate_gate(**{**base_kw, "unverified_records_count": 1})
        self.assertFalse(v_prov["passed_all_gates"])
        self.assertIn("9_telemetry_provenance_binding", v_prov["failed_gates"])

        # Attack 3: False-consensus replay skew (TV > 0.20 or cluster floor < 0.25)
        v_rep = evaluate_sleep_candidate_gate(**{**base_kw, "replay_tv_distance": 0.34, "min_cluster_coverage": 0.12})
        self.assertFalse(v_rep["passed_all_gates"])
        self.assertIn("10_replay_distribution_coverage", v_rep["failed_gates"])

    def test_negative_margin_gate_attenuates_uncertain_qwen_weight(self) -> None:
        from symbioteos.core.log_odds_fusion import fuse_cross_species_log_odds

        f_pos = fuse_cross_species_log_odds(
            0.20, 0.88, qwen_conf=0.82, mamba_eff_conf=0.77, qwen_margin=0.12, confidence_weighted=True
        )
        f_neg = fuse_cross_species_log_odds(
            0.20, 0.88, qwen_conf=0.82, mamba_eff_conf=0.77, qwen_margin=-0.12, confidence_weighted=True
        )
        self.assertFalse(f_pos["margin_gate_applied"])
        self.assertTrue(f_neg["margin_gate_applied"])
        self.assertLess(f_neg["w_qwen"], f_pos["w_qwen"])
        self.assertAlmostEqual(f_neg["w_qwen"] + f_neg["w_mamba"], 1.0, places=3)

    def test_alienware_living_backdrop_and_zero_organ_box_contracts(self) -> None:
        pdir = REPO / "symbioteos" / "portal"
        idx = (pdir / "index.html").read_text(encoding="utf-8")
        sc_css = (pdir / "scidash.css").read_text(encoding="utf-8")
        sc_js = (pdir / "scidash.js").read_text(encoding="utf-8")

        self.assertLess(len(idx.splitlines()), 1000)
        self.assertIn("<code>xray-diff</code>", idx)
        self.assertNotIn("starter-grid", idx)
        self.assertNotIn("starter-card", idx)
        self.assertIn("workSparksWrap", idx)

        self.assertIn("alien-chat-backdrop", sc_css)
        self.assertIn("mode-3don", sc_css)
        self.assertIn("mode-3doff", sc_css)
        self.assertIn("work-spark-pill", sc_css)
        self.assertIn("mountAlienBackdrop", sc_js)
        self.assertIn("renderWorkSparks", sc_js)

    def test_v72_1_precision_guards_denom_scope_aliases_and_native_sensors(self) -> None:
        from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
        from symbioteos.core.organ84_optics_photonics import Organ84OpticsPhotonics
        from symbioteos.core.prose_claim_verifier import ProseClaimVerifier

        # 1. Organ 102 explicit soundness proof_scope + division-by-zero hint
        k = Organ102FormalProofKernel()
        sec = k.prove_security_invariant()
        self.assertIn("NOT proven by UNSAT", sec.get("proof_scope", ""))
        dz = k.prove_inequality(variables=["L", "R"], assumptions=[], goal="(1 - L/R)^2 <= 1", domain="real")
        self.assertEqual(dz["verdict"], "COUNTEREXAMPLE_FOUND")
        self.assertTrue(dz["division_by_zero_artifact"])
        self.assertIn("R > 0", dz["hint"])

        # 2. Organ 84 accepts nested params and R/roc/cavity_length aliases cleanly (zero 1.0m fallback!)
        o84 = Organ84OpticsPhotonics()
        r_cav = o84.execute('{"action":"cavity","params":{"roc":0.40,"cavity_length":0.17,"wavelength":532}}')
        self.assertEqual(r_cav["verifier_status"], "EXACT_VERIFIED")
        opt = r_cav["optics_result"]
        self.assertAlmostEqual(opt["inputs_used"]["r1_m"], 0.40, places=4)
        self.assertAlmostEqual(opt["inputs_used"]["length_m"], 0.17, places=4)
        self.assertNotIn("defaults_used", opt)

        # 3. Silent Claim Audit exempts always-on native sensors (Organ 18/46/64/66) from false positives
        pcv = ProseClaimVerifier()
        aud = pcv.audit_prose(
            "Organ 18 verified GREEN with Organ 46 sheaf consensus and Organ 64 CALM.",
            executed_organs=[],
        )
        self.assertEqual(aud["contradiction_count"], 0)
        # Still catches genuinely unexecuted tool organs like Organ 89!
        aud2 = pcv.audit_prose(
            "Verified by Organ 89 InverseDesignLab: V_RF = 9942.71 V.",
            executed_organs=[],
        )
        self.assertGreaterEqual(aud2["contradiction_count"], 1)


if __name__ == "__main__":
    unittest.main()
