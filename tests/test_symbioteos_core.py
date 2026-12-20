"""Comprehensive offline CPU verification suite for SymbioteOS v7.0."""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from symbioteos.core.ncpu_coprocessor import SandboxedPythonExecCoprocessor
from symbioteos.core.organ17_sat_csp import ExactConstraintSATCoprocessor
from symbioteos.core.organ18_metacognition import (
    MetacognitiveSelfModelOrgan,
    MetacognitiveSignals,
    SelfCapabilityEntry,
    SelfCapabilityMatrix,
)
from symbioteos.core.organ_genesis import ExactDirectedGraphCoprocessor, ExactSE3KinematicsCoprocessor
from symbioteos.core.working_memory_dag import WorkingMemoryDAG
from symbioteos.qr_codec import decode_qr_png_to_organ, encode_organ_to_qr_png
from symbioteos.workspace_agent import SandboxedWorkspaceAgent, mine_blindspot_clusters

REPO_ROOT = Path(__file__).resolve().parent.parent
ORGANS_DIR = REPO_ROOT / "organs"


def test_organ16_ast_sandbox_exact_and_blocks_unsafe():
    org16 = SandboxedPythonExecCoprocessor(timeout_sec=2.0)
    ok_res = org16.execute_script("print(sum(i**2 for i in range(1, 51)))")
    assert ok_res["ok"] is True
    assert ok_res["stdout"].strip() == "42925"

    bad_res = org16.execute_script("import os\nprint(os.listdir('.'))")
    assert bad_res["ok"] is False


def test_organ17_sat_and_unsat_contradiction():
    org17 = ExactConstraintSATCoprocessor()
    ents = ["Alice", "Bob", "Cara"]
    sat_cons = [{"type": "gt", "a": "Alice", "b": "Bob"}, {"type": "gt", "a": "Bob", "b": "Cara"}]
    opts = {e: {"entity": e, "rank": -1} for e in ents}
    res_sat = org17.solve_total_order_csp(ents, sat_cons, opts)
    assert res_sat["n_solutions"] == 1
    assert res_sat["answer"] == "Alice"

    unsat_cons = sat_cons + [{"type": "gt", "a": "Cara", "b": "Alice"}]
    res_unsat = org17.solve_total_order_csp(ents, unsat_cons, opts)
    assert res_unsat["n_solutions"] == 0
    assert res_unsat["status"] == "UNSAT"


def test_organ19_dijkstra_and_organ20_se3():
    edges = [("A", "B", 3), ("B", "C", 4), ("A", "C", 10), ("C", "D", 2)]
    assert ExactDirectedGraphCoprocessor.shortest_path_cost(edges, "A", "D") == 9
    assert ExactDirectedGraphCoprocessor.shortest_path_cost(edges, "D", "A") is None

    xyz = ExactSE3KinematicsCoprocessor.execute_maneuvers([
        ("move_forward", 4),
        ("pitch_up", 0),
        ("move_forward", 3),
        ("yaw_left", 0),
        ("move_forward", 2),
    ])
    assert abs(xyz[0]) + abs(xyz[1]) + abs(xyz[2]) == 9


def test_organ18_honest_abstention_on_unsat():
    cap = SelfCapabilityMatrix("test_host")
    cap.register(SelfCapabilityEntry("Organ17_SAT_CSP", 0.60, 0.99, True, "organ17"))
    org18 = MetacognitiveSelfModelOrgan(cap)
    sig = MetacognitiveSignals(
        slot_name="Organ17_SAT_CSP",
        law18_cos_margin=0.05,
        law20_species_agree=True,
        species_a_conf=0.95,
        species_b_conf=0.80,
        midlayer_conflict=0.10,
        verifier_status="UNSAT",
        domain_tag="Organ17_SAT_CSP",
    )
    verdict = org18.assess(sig)
    assert verdict.abstain is True
    assert verdict.state == "RED"


def test_merkle_working_memory_dag_and_1bit_tamper_detection():
    dag = WorkingMemoryDAG()
    prev = []
    for i in range(1, 21):
        hid = f"hop_{i}"
        dag.record_hop(hid, f"Organ_{i}", prev, f"input_{i}", str(i * 17))
        prev = [hid]
    assert dag.verify_merkle_chain() is True

    # Single-byte historical tamper at hop 7 must invalidate chain immediately
    orig = dag.nodes[6]
    dag.nodes[6] = replace(orig, verified_output=orig.verified_output + "!")
    assert dag.verify_merkle_chain() is False
    dag.nodes[6] = orig
    assert dag.verify_merkle_chain() is True


def test_all_permanent_qr_organs_roundtrip_and_crucible():
    manifest = json.loads((ORGANS_DIR / "manifest.json").read_text(encoding="utf-8"))
    assert len(manifest) >= 9
    org16 = SandboxedPythonExecCoprocessor(timeout_sec=2.0)

    for item in manifest:
        name = item["name"]
        qr_path = ORGANS_DIR / f"{name}.qr.png"
        assert qr_path.exists(), f"Missing QR sticker: {qr_path}"
        obj, meta = decode_qr_png_to_organ(qr_path.read_bytes())
        assert obj["name"] == name
        assert meta["rs_valid"] is True
        assert meta["payload_bytes"] < 2953
        res = org16.execute_script(obj["code"])
        assert res["ok"] is True
        assert "GENESIS_OK" in res["stdout"]


def test_qr_codec_encode_decode_roundtrip():
    code = "def solve(x):\n    return x * x\nassert solve(7) == 49\nprint('GENESIS_OK')"
    png_bytes, meta = encode_organ_to_qr_png("Organ_Test_Square", "Square integer", code)
    assert meta["compressed_bytes"] < 500
    obj, dec_meta = decode_qr_png_to_organ(png_bytes)
    assert obj["name"] == "Organ_Test_Square"
    assert obj["code"] == code
    assert dec_meta["rs_valid"] is True


def test_workspace_diff_agent_sandbox_and_sha_lock(tmp_path: Path):
    sample = tmp_path / "demo.py"
    sample.write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    ws = SandboxedWorkspaceAgent(tmp_path)

    # Path traversal must raise PermissionError
    with pytest.raises(PermissionError):
        ws.read_file("../outside.txt")

    # Propose valid diff (must NOT modify disk yet!)
    prop = ws.propose_diff("demo.py", "def add(a, b):\n    return int(a) + int(b)\n", rationale="Cast inputs")
    assert prop["ok"] is True
    assert prop["ast_ok"] is True
    assert prop["status"] == "PENDING_APPROVAL"
    assert sample.read_text(encoding="utf-8") == "def add(a, b):\n    return a + b\n"

    # Bad syntax proposal must be blocked by AST safety check on apply
    bad_prop = ws.propose_diff("demo.py", "def add(a, b:\n    return a + b\n", rationale="Broken syntax")
    assert bad_prop["ast_ok"] is False
    bad_apply = ws.apply_proposal(bad_prop["proposal_id"])
    assert bad_apply["ok"] is False

    # Explicit apply modifies disk cleanly
    res = ws.apply_proposal(prop["proposal_id"])
    assert res["ok"] is True
    assert "int(a)" in sample.read_text(encoding="utf-8")


def test_blindspot_cluster_miner(tmp_path: Path):
    ledger = tmp_path / "merkle.jsonl"
    cal = tmp_path / "cal.json"
    ledger.write_text(
        json.dumps({"kind": "CHAT_TURN", "query": "Calculate monthly loan APR amortization", "result": "NO_ORGAN_COVERAGE"}) + "\n",
        encoding="utf-8",
    )
    cal.write_text(json.dumps([{"p_pred": 0.6, "outcome": 0, "label": "loan interest"}]), encoding="utf-8")
    mined = mine_blindspot_clusters(ledger, cal, set())
    assert mined["ok"] is True
    assert mined["clusters"][0]["cluster_id"] == "finance_amortization"
    assert mined["clusters"][0]["observed_hits"] >= 1


def test_organ28_case_insensitive_and_law25_cdf_rank():
    # Verify Organ 28 accepts both 'nCr' and 'ncr' cleanly after v9.0 polish
    code = (ORGANS_DIR / "Organ_28_StatsBayes.py").read_text(encoding="utf-8")
    ns = {}
    exec(compile(code, "<org28>", "exec"), ns, ns)
    assert ns["solve"](("nCr", 12, 4)) == 495
    assert ns["solve"](("ncr", 12, 4)) == 495

    from symbioteos.server import _empirical_cdf_rank
    ref = [0.2, 0.5, 0.8, 0.95]
    assert _empirical_cdf_rank(0.1, ref) == 0.0
    assert _empirical_cdf_rank(0.85, ref) == 0.75
    assert _empirical_cdf_rank(0.99, ref) == 1.0
