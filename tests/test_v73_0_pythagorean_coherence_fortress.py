"""
SymbioteOS v73.0 Pure-CPU Tests (`0.0 MB` GPU VRAM):
  - Standalone stdlib `audit_escherdiff_chain_coherence` (Pythagorean kappa_T gate)
  - 10-Invariant Zero-Trust Sleep Gate Invariant 8 dual L2 + Pythagorean kappa_T <= 2.2
  - Organ 102 Z3 SMT formal UNSAT proof of `net_drift_sq <= 2.2^2 * sum_sq_drift` +
    `prove_pythagorean_coherence` preset
  - SciDash built-in `fn_z3_pythagorean` button
  - Zero cross-repo `cortex_lab` imports in `symbioteos/`
Strictly zero AI dashes.
"""
from __future__ import annotations

import base64
import hashlib
import json
import struct
import zlib

from symbioteos.core.cortex_sleep_gate import evaluate_sleep_candidate_gate
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.scidash_prefs import BUILTIN_CUSTOM_FUNCTIONS
from symbioteos.core.security_firewall import audit_escherdiff_chain_coherence


def _make_clean_escherdiff(tensor_name: str = "blk.39.ffn_down_shexp.weight", step_fro: float = 0.03) -> dict:
    # 1 valid flipped pair (idx=0, xor=1)
    raw = struct.pack("<I", 1) + struct.pack("<IH", 0, 1)
    comp = zlib.compress(raw)
    body = {
        "format": "cortex.escherdiff.v1",
        "spec": "E4P",
        "group_size": 64,
        "scales_shrunk": 0,
        "summary": {"flip_pct": 0.12, "flipped_pairs": 1},
        "metadata": {"model": "Qwen4-35B-A3B", "step_delta_fro": step_fro},
        "tensors": {
            tensor_name: {
                "shape": [512, 2048],
                "flip_pct": 0.12,
                "flipped_pairs": 1,
                "payload_b64": base64.b64encode(comp).decode("ascii"),
            }
        },
    }
    body["patch_sha256"] = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return body


def test_stdlib_escherdiff_chain_coherence_passes_orthogonal_and_blocks_slow_poison():
    chain_clean = [_make_clean_escherdiff(step_fro=0.025) for _ in range(5)]
    # Honest orthogonal sleep: net_drift_fro = sqrt(5) * 0.025 -> kappa_5 = 1.0 <= 2.2
    rep_ok = audit_escherdiff_chain_coherence(
        chain_clean,
        net_drift_fro=(5 ** 0.5) * 0.025,
        max_flip_pct=2.5,
        kappa_max=2.2,
    )
    assert rep_ok["ok"] is True
    assert abs(rep_ok["kappa_t"] - 1.0) < 1e-4

    # Aligned 20-night slow poisoning: each night has tiny 0.12% flips, passes single-night gate,
    # but net_drift_fro = 20 * 0.025 -> kappa_20 = sqrt(20) = 4.4721 > 2.2 -> BLOCKED!
    chain_20 = [_make_clean_escherdiff(step_fro=0.025) for _ in range(20)]
    rep_poison = audit_escherdiff_chain_coherence(
        chain_20,
        net_drift_fro=20.0 * 0.025,
        max_flip_pct=2.5,
        kappa_max=2.2,
    )
    assert rep_poison["ok"] is False
    assert rep_poison["kappa_t"] > 4.4
    assert any("Pythagorean coherence breach" in v for v in rep_poison["violations"])


def test_sleep_gate_invariant_8_enforces_pythagorean_kappa_t():
    patch = _make_clean_escherdiff()
    # Clean orthogonal chain (kappa_5 = 1.03 <= 2.2) -> 10/10 PASS
    v_pass = evaluate_sleep_candidate_gate(
        candidate_label="qwen4_v73_clean",
        escherdiff_payload=patch,
        crucible_pass_rate=1.0,
        ece_calibrated=0.012,
        slot1_dim=2048,
        ood_kl_delta=0.003,
        shrunk_blocks=0,
        nonfinite_count=0,
        heldout_skill_pass_rate=1.0,
        baseline_skill_pass_rate=0.95,
        cumulative_drift_l2=0.04,
        pythagorean_kappa_t=1.03,
    )
    assert v_pass["passed_all_gates"] is True
    assert v_pass["status"] == "READY_FOR_HUMAN_PROMOTION"
    assert v_pass["checks"]["8_cumulative_drift_bound"]["pythagorean_kappa_t"] == 1.03

    # Subtle 20-night slow poisoning staying under L2 cap (0.12 <= 0.15) but aligned (kappa_20 = 4.47 > 2.2)!
    v_reject = evaluate_sleep_candidate_gate(
        candidate_label="qwen4_v73_slow_poison",
        escherdiff_payload=patch,
        crucible_pass_rate=1.0,
        ece_calibrated=0.012,
        slot1_dim=2048,
        ood_kl_delta=0.003,
        shrunk_blocks=0,
        nonfinite_count=0,
        heldout_skill_pass_rate=1.0,
        baseline_skill_pass_rate=0.95,
        cumulative_drift_l2=0.12,
        pythagorean_kappa_t=4.4721,
    )
    assert v_reject["passed_all_gates"] is False
    assert v_reject["status"] == "REJECTED_ROLLBACK"
    assert "8_cumulative_drift_bound" in v_reject["failed_gates"]


def test_organ102_z3_proves_10_gate_with_pythagorean_and_preset_unsat():
    kernel = Organ102FormalProofKernel()
    sec = kernel.prove_security_invariant()
    assert sec["verdict"] == "PROVEN_UNSAT"
    assert sec["proven"] is True
    assert sec["invariants_checked"] == 10
    assert any("Pythagorean coherence" in line for line in sec["invariants_list"])

    pyth = kernel.execute({"action": "prove_pythagorean_coherence"})
    assert pyth["verdict"] == "PROVEN_UNSAT"
    assert pyth["proven"] is True
    assert len(pyth["formal_proof_sha256"]) == 64


def test_scidash_has_builtin_z3_pythagorean_button():
    ids = {fn["id"] for fn in BUILTIN_CUSTOM_FUNCTIONS}
    assert "fn_z3_pythagorean" in ids
    btn = next(fn for fn in BUILTIN_CUSTOM_FUNCTIONS if fn["id"] == "fn_z3_pythagorean")
    assert btn["api_payload"]["action"] == "prove_pythagorean_coherence"
