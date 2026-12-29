"""SymbioteOS v89.0 Tests: DFlash-2 Co-Speculative Engine, Non-Evicting Slot-0
Keepalive, Sparse Hopfield Verifier Compute, Deep Best-of-3 Oracle & Parity.

Strictly pure CPU (0.0 MB GPU VRAM). Zero cortex_lab imports. Zero AI dashes.
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos import SYMBIOTE_VERSION_SHORT, __version__
from symbioteos.core.organ109_gauge_holonomy import Organ109GaugeHolonomyProbe
from symbioteos.core.sparse_verifier_compute import (
    SparseVerifierComputeTracker,
    compute_sparse_reasoning_budget,
    run_deep_best_of_n_verifier_oracle,
    score_candidate_with_verifiers,
    split_immutable_prefix_and_suffix,
)
from symbioteos.qwen4_client import (
    Qwen4ExclusiveGPURuntime,
    build_llama_server_cmd,
    resolve_kv_cache_type,
)
from symbioteos.runtime_paths import _discover_dflash2_draft_gguf

REPO = Path(__file__).resolve().parent.parent


def test_v89_dflash2_cmd_generation_and_graceful_fallback(tmp_path: Path):
    fake_draft = tmp_path / "dflash2-Qwen4-35B-A3B-Q8_0.gguf"
    fake_draft.write_bytes(b"GGUF_FAKE_HEADER")

    # 1. With draft GGUF present: auto-enables DFlash-2 K*=3, F16 KV, -ub 512, --cache-reuse 256, indexer top_k=256
    cmd, meta = build_llama_server_cmd(
        srv_exe="llama-server.exe",
        model_gguf="Qwen4-35B-A3B.gguf",
        port=18790,
        slot_cache_dir=tmp_path / "slots",
        draft_gguf=fake_draft,
        env={},
    )
    assert meta["dflash2_active"] is True
    assert meta["spec_type"] == "draft-dflash2"
    assert meta["spec_n_max"] == 3
    assert meta["kv_type"] == "f16"
    assert meta["ubatch_size"] == 512
    assert meta["cache_reuse"] == 256
    assert meta["indexer_topk"] == 256
    assert "-ctk" in cmd and cmd[cmd.index("-ctk") + 1] == "f16"
    assert "-ctv" in cmd and cmd[cmd.index("-ctv") + 1] == "f16"
    assert "-ub" in cmd and cmd[cmd.index("-ub") + 1] == "512"
    assert "--cache-reuse" in cmd and cmd[cmd.index("--cache-reuse") + 1] == "256"
    assert "--spec-type" in cmd and cmd[cmd.index("--spec-type") + 1] == "draft-dflash2"
    assert "--spec-draft-n-max" in cmd and cmd[cmd.index("--spec-draft-n-max") + 1] == "3"
    assert "--embeddings" in cmd and "--pooling" in cmd
    assert "qwen4exp.attention.indexer.top_k=int:256" in cmd

    # 2. Graceful fallback when draft GGUF is absent (never crashes!)
    missing_draft = tmp_path / "does_not_exist.gguf"
    cmd2, meta2 = build_llama_server_cmd(
        srv_exe="llama-server.exe",
        model_gguf="Qwen4-35B-A3B.gguf",
        port=18790,
        slot_cache_dir=tmp_path / "slots",
        draft_gguf=missing_draft,
        env={},
    )
    assert meta2["dflash2_active"] is False
    assert meta2["spec_type"] == "none"
    assert "--spec-type" not in cmd2

    # 3. Explicit disable via SYMBIOTE_SPEC_TYPE=none or SYMBIOTE_DRAFT_GGUF=none
    cmd3, meta3 = build_llama_server_cmd(
        srv_exe="llama-server.exe",
        model_gguf="Qwen4-35B-A3B.gguf",
        port=18790,
        slot_cache_dir=tmp_path / "slots",
        draft_gguf=fake_draft,
        env={"SYMBIOTE_SPEC_TYPE": "none", "SYMBIOTE_KV_TYPE": "q8_0"},
    )
    assert meta3["dflash2_active"] is False
    assert meta3["kv_type"] == "q8_0"
    assert "--spec-type" not in cmd3
    assert resolve_kv_cache_type({"SYMBIOTE_KV_TYPE": "invalid"}) == "f16"
    assert _discover_dflash2_draft_gguf({"SYMBIOTE_DRAFT_GGUF": "none"}) is None


def test_v89_non_evicting_keepalive_and_cospeculative_timings_telemetry():
    rt = Qwen4ExclusiveGPURuntime(port=18790)
    rt.available = True
    embed_called = {"n": 0}

    def _forbid_embed(*_a, **_kw):
        embed_called["n"] += 1
        raise AssertionError("keepalive_slot1_if_idle must NEVER call /embedding and evict Slot 0!")

    rt.embed_last_if_idle = _forbid_embed  # type: ignore[method-assign]
    rt._is_healthy = lambda: True  # type: ignore[method-assign]
    rt.get_slots = lambda timeout=2.0: [{"id": 0, "is_processing": False}]  # type: ignore[method-assign]

    assert rt.keepalive_slot1_if_idle() is True
    assert embed_called["n"] == 0
    assert rt.last_keepalive_ts > 0.0

    # Record a high-alpha turn and a low-alpha disagreement span
    rec_hi = rt.record_timings(
        {
            "predicted_per_second": 78.4,
            "prompt_per_second": 740.2,
            "cache_n": 1800,
            "prompt_n": 600,
            "predicted_n": 160,
            "draft_n": 60,
            "draft_n_accepted": 42,
        },
        prompt_preview="Compute 7^14 mod 23",
    )
    assert rec_hi["decode_tps"] == 78.4
    assert rec_hi["cache_hit_pct"] == 75.0
    assert rec_hi["spec_alpha"] == 0.7

    rec_lo = rt.record_timings(
        {
            "predicted_per_second": 52.1,
            "prompt_per_second": 710.0,
            "cache_n": 1200,
            "prompt_n": 400,
            "predicted_n": 120,
            "draft_n": 40,
            "draft_n_accepted": 10,
        },
        prompt_preview="Novel subtle edge-case physics proof",
    )
    assert rec_lo["spec_alpha"] == 0.25

    snap = rt.cospeculative_snapshot()
    assert snap["slot0_keepalive_non_evicting"] is True
    assert snap["turns_measured"] == 2
    assert snap["low_alpha_spans_logged"] == 1
    assert snap["recent_low_alpha_spans"][0]["spec_alpha"] == 0.25

    # Verify Organ 109 bundle automatically captures low_alpha_draft_spans for CORTEX offline sleep
    class _StubEngine:
        qwen4 = rt
        organ53_episodic = None
        organ92_telemetry = None
        topological_immune = None

    o109 = Organ109GaugeHolonomyProbe()
    bundle = o109.export_holonomy_sleep_bundle(_StubEngine())
    assert bundle["cospeculative_engine"]["low_alpha_spans_logged"] == 1
    assert len(bundle["low_alpha_draft_spans"]) == 1


def test_v89_sparse_verifier_compute_prefix_lock_and_best_of_3_oracle():
    # 1. Immutable prefix vs volatile dynamic telemetry split
    sys_raw = (
        "You are SymbioteOS v89.0.\n"
        "[LIVE CROSS-SPECIES TELEMETRY: ts=12345]\n"
        "Always verify exact math."
    )
    prefix, suffix = split_immutable_prefix_and_suffix(sys_raw, "[EXTRA TURN CTX]")
    assert "LIVE CROSS-SPECIES TELEMETRY" not in prefix
    assert "You are SymbioteOS v89.0." in prefix
    assert "LIVE CROSS-SPECIES TELEMETRY" in suffix and "[EXTRA TURN CTX]" in suffix

    # 2. Hopfield-gated zero-waste thinking budget compression
    d_bypass = compute_sparse_reasoning_budget(
        base_budget=1024,
        hop0_verified=True,
        hopfield_stages=1,
        f_holonomy=0.02,
        thinking_mode="auto",
    )
    assert d_bypass["effective_budget"] == 0
    assert d_bypass["tokens_saved"] == 1024
    assert d_bypass["regime"] == "HOP0_SPARSE_BYPASS"

    d_deep = compute_sparse_reasoning_budget(
        base_budget=512,
        hop0_verified=False,
        hopfield_stages=3,
        f_holonomy=0.35,
        thinking_mode="deep",
    )
    assert d_deep["enable_best_of_n"] is True
    assert d_deep["effective_budget"] >= 768

    # 3. Deterministic CPU Verifier Oracle beats a wrong candidate #1 by rescuing with candidate #2!
    o109 = Organ109GaugeHolonomyProbe()
    bad_audit = score_candidate_with_verifiers(
        "Compute 7^14 mod 23 and 53 * 47",
        "The result is 7^14 mod 23 = 5 and 53 * 47 = 2499.",
        organ109=o109,
    )
    good_audit = score_candidate_with_verifiers(
        "Compute 7^14 mod 23 and 53 * 47",
        "Exact calculation: 7^14 mod 23 = 2 and 53 * 47 = 2491.",
        organ109=o109,
    )
    assert bad_audit["verdict"] == "VERIFIER_FLAGGED"
    assert bad_audit["arithmetic_checks_failed"] == 2
    assert good_audit["verdict"] == "VERIFIER_CLEAN"
    assert good_audit["score"] > bad_audit["score"]

    # Markdown bold (**4**), Unicode multiplication (×), comma-formatted integers, and raw <organ_call> guard
    md_bad = score_candidate_with_verifiers(
        "Compute 7^14 mod 23 and 53 * 47",
        '<organ_call name="Organ16_PythonExec">print(1)</organ_call>\n7^14 mod 23 = **4** and 53 \u00d7 47 = **2,491**.',
        organ109=o109,
    )
    assert md_bad["verdict"] == "VERIFIER_FLAGGED"
    assert md_bad["arithmetic_checks_failed"] == 1
    assert md_bad["arithmetic_checks_passed"] == 1
    assert md_bad["contradictions"] >= 2

    class _MockQwen4:
        def __init__(self, responses: list[str]) -> None:
            self._responses = list(responses)
            self.calls = 0

        def complete_once(self, messages, max_tokens=512, temperature=0.1):
            out = self._responses[min(self.calls, len(self._responses) - 1)]
            self.calls += 1
            return out

    # Candidate #1 has arithmetic error; Candidate #2 is exact -> Best-of-3 MUST rescue!
    mock_q = _MockQwen4([
        "7^14 mod 23 = 5 and 53 * 47 = 2499.",
        "Exact verified result: 7^14 mod 23 = 2 and 53 * 47 = 2491.",
        "7^14 mod 23 = 11.",
    ])
    oracle = run_deep_best_of_n_verifier_oracle(
        mock_q,
        [{"role": "user", "content": "Compute 7^14 mod 23 and 53 * 47"}],
        prompt="Compute 7^14 mod 23 and 53 * 47",
        n_candidates=3,
        organ109=o109,
    )
    assert oracle["ok"] is True
    assert oracle["winner_idx"] == 1
    assert oracle["rescued_over_first"] is True
    assert "2491" in oracle["winner_text"]

    # Candidate #1 already perfect -> early-exit after 1 call!
    mock_fast = _MockQwen4([
        "Exact verified result: 7^14 mod 23 = 2, 53 * 47 = 2491, 2^10 mod 17 = 4.",
        "unused",
        "unused",
    ])
    oracle_fast = run_deep_best_of_n_verifier_oracle(
        mock_fast,
        [{"role": "user", "content": "Verify"}],
        prompt="Verify",
        n_candidates=3,
        organ109=o109,
    )
    assert oracle_fast["early_exited"] is True
    assert oracle_fast["candidates_evaluated"] == 1
    assert mock_fast.calls == 1

    tracker = SparseVerifierComputeTracker()
    tracker.record_budget_decision(d_bypass)
    tracker.record_oracle_result(oracle)
    tracker.record_oracle_result(oracle_fast)
    tsnap = tracker.snapshot()
    assert tsnap["monologue_tokens_saved_total"] == 1024
    assert tsnap["best_of_n_rescues_total"] == 1
    assert tsnap["best_of_n_early_exits_total"] == 1


def test_v89_version_parity_line_budgets_zero_mixing_and_zero_ai_dashes():
    major = int(__version__.split(".")[0])
    assert major >= 89
    assert float(SYMBIOTE_VERSION_SHORT) >= 89.0

    srv_lines = len((REPO / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines())
    idx_txt = (REPO / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8")
    dna_js = (REPO / "symbioteos" / "portal" / "dnalab.js").read_text(encoding="utf-8")

    assert srv_lines < 800, f"server.py exceeded 800 lines ({srv_lines})"
    assert len(idx_txt.splitlines()) < 1000, f"index.html exceeded 1000 lines ({len(idx_txt.splitlines())})"
    assert "<code>xray-diff</code>" in idx_txt
    assert f"v{SYMBIOTE_VERSION_SHORT}" in idx_txt
    assert "shadowBlur" not in dna_js
    assert "cospeculative_engine" in dna_js

    for fp in (
        REPO / "symbioteos" / "runtime_paths.py",
        REPO / "symbioteos" / "qwen4_client.py",
        REPO / "symbioteos" / "core" / "sparse_verifier_compute.py",
        REPO / "symbioteos" / "core" / "organ109_gauge_holonomy.py",
        REPO / "symbioteos" / "dna_lab_routes.py",
        REPO / "symbioteos" / "portal" / "dnalab.js",
    ):
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash detected in {fp.name}"
        assert "import cortex_lab" not in txt and "from cortex_lab" not in txt, f"Repo mixing detected in {fp.name}"
