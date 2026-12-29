"""SymbioteOS v84.0 Tests: Zero-Trust Organ Registry, llama-server Auto-Recovery Watchdog & server.py Cleanup (0 MB GPU VRAM)."""
from __future__ import annotations

import importlib
import json
import os
import threading
import urllib.error
import urllib.request
from pathlib import Path
from types import SimpleNamespace

import pytest

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos import SYMBIOTE_VERSION_SHORT, __version__
from symbioteos.core.organ103_bio_network import READONLY_REFLEX_ORGANS
from symbioteos.core.organ69_imagine_studio import SymbioteEngineHostAdapter
from symbioteos.core.organ_registry import (
    DEFAULT_MANIFEST_DIR,
    OrganManifest,
    OrganRegistry,
    RegistryError,
    compute_manifest_digest,
)
from symbioteos.http_routes import ThreadedServer, make_handler
from symbioteos.qwen4_client import Qwen4ExclusiveGPURuntime

REPO = Path(__file__).resolve().parent.parent


def _write_manifest(dest_dir: Path, payload: dict, *, seal: bool = True) -> Path:
    body = dict(payload)
    if seal:
        body["manifest_sha256"] = compute_manifest_digest(body)
    p = dest_dir / f"O{int(body['id']):03d}_{body['organ']}.json"
    p.write_text(json.dumps(body, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return p


def test_all_43_canonical_manifests_load_verify_import_and_match_readonly_pool():
    reg = OrganRegistry()
    snap = reg.boot()
    assert snap["ok"] is True
    assert snap["total_manifests"] >= 43
    assert snap["active_manifests"] >= 43
    assert snap["cycles_detected"] == []
    assert snap["load_errors"] == []
    assert snap["gpu_vram_mb"] == 0.0
    assert len(snap["registry_sha256"]) == 16

    for nm, m in reg.manifests.items():
        mod = importlib.import_module(m.module_path)
        assert hasattr(mod, m.class_name), f"Missing {m.class_name} in {m.module_path} for {nm}"

    ro_reg = reg.readonly_reflex_organs()
    assert ro_reg == READONLY_REFLEX_ORGANS
    for forbidden in (
        "Organ69_Imagine",
        "Organ70_SymbioteSight",
        "Organ92_ResearchTelemetryHub",
        "Organ98_DivergentSynthesis",
        "Organ99_AcousticSynthLab",
        "Organ103_BioNetwork",
    ):
        assert forbidden not in ro_reg


def test_zero_trust_manifest_rejections_cycles_and_atomic_rollback(tmp_path: Path):
    base = {
        "id": 901,
        "organ": "Organ901_TestAlpha",
        "version": "84.0.0",
        "status": "active",
        "description": "Test organ alpha",
        "cluster": "formal",
        "module_path": "symbioteos.core.organ102_formal_proof_kernel",
        "class_name": "Organ102FormalProofKernel",
        "engine_attr": "",
        "access_tier": "read_only",
        "substrate": "cpu",
        "max_vram_mb": 0,
        "requires": [],
        "optional": [],
        "capabilities": ["test_alpha"],
        "triggers": ["alpha_probe"],
        "sheaf_participation": True,
    }

    # 1. Untrusted module paths strictly rejected
    for bad_mod in ("os", "subprocess", "yaml", "symbioteos.server", "../evil", "symbioteos.core.a..b"):
        bad = dict(base, module_path=bad_mod)
        bad["manifest_sha256"] = compute_manifest_digest(bad)
        with pytest.raises(RegistryError):
            OrganManifest.from_dict(bad)

    # 2. Tampered SHA-256 strictly rejected
    tampered = dict(base, manifest_sha256="0" * 64)
    with pytest.raises(RegistryError):
        OrganManifest.from_dict(tampered, verify_digest=True)

    # 3. Circular dependency DAG strictly rejected
    cyc_dir = tmp_path / "cyc"
    cyc_dir.mkdir()
    _write_manifest(cyc_dir, dict(base, id=901, organ="Organ901_A", requires=["Organ902_B"]))
    _write_manifest(cyc_dir, dict(base, id=902, organ="Organ902_B", requires=["Organ901_A"]))
    with pytest.raises(RegistryError, match="Circular organ dependencies"):
        OrganRegistry(cyc_dir).load_manifests()

    # 4. Atomic rollback on corrupted hot-reload preserves previous verified manifest
    rl_dir = tmp_path / "reload"
    rl_dir.mkdir()
    p_a = _write_manifest(rl_dir, base)
    reg = OrganRegistry(rl_dir)
    reg.boot()
    orig_sha = reg.manifests["Organ901_TestAlpha"].manifest_sha256
    # Corrupt manifest on disk with mismatched digest
    corrupt = dict(base, description="tampered without resealing", manifest_sha256=orig_sha)
    p_a.write_text(json.dumps(corrupt), encoding="utf-8")
    res_fail = reg.reload_organ("Organ901_TestAlpha", reimport_module=False)
    assert res_fail["ok"] is False
    assert res_fail["rolled_back"] is True
    assert reg.manifests["Organ901_TestAlpha"].manifest_sha256 == orig_sha
    assert reg.manifests["Organ901_TestAlpha"].description == "Test organ alpha"


def test_registry_routing_and_phase2_dual_mode_dispatch():
    reg = OrganRegistry()
    reg.boot()

    rna_hits = reg.route("RNA Zuker MFE folding and CRISPR off-target")
    assert rna_hits and rna_hits[0]["organ"] == "Organ106_GenomicsRNALab"

    hodge_hits = reg.route("simplicial Hodge decomposition and Nash equilibrium")
    assert hodge_hits and hodge_hits[0]["organ"] == "Organ108_InfoGameTopologyLab"

    cpu_only = reg.route("photonic image generation and cavity stability", substrate="cpu")
    assert all(r["substrate"] == "cpu" for r in cpu_only)

    class _DummyOrgan:
        def execute(self, payload: str) -> dict:
            return {
                "organ": "Organ108_InfoGameTopologyLab",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": f"ECHO:{payload}",
                "summary": "dummy phase-2 dispatch",
            }

    reg.instances["Organ108_InfoGameTopologyLab"] = _DummyOrgan()
    out = reg.dispatch_registered("Organ108_InfoGameTopologyLab", "ping")
    assert out is not None and out["exact_value"] == "ECHO:ping"
    assert reg.stats["Organ108_InfoGameTopologyLab"]["calls"] == 1


def test_http_registry_endpoint_and_csrf_protected_reload():
    reg = OrganRegistry()
    reg.boot()
    dummy_engine = SimpleNamespace(organ_registry=reg, ready=True)
    token = "test-csrf-token-v84"
    srv = ThreadedServer(("127.0.0.1", 0), make_handler(dummy_engine, session_token=token))
    port = srv.server_address[1]
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        # 1. GET /api/registry?q=... returns 43 manifests + live route matches
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/registry?q=RNA+folding", timeout=5) as r:
            assert r.status == 200
            data = json.loads(r.read().decode("utf-8"))
        assert data["ok"] is True
        assert data["total_manifests"] >= 43
        assert data["version"] == SYMBIOTE_VERSION_SHORT
        assert data["route_matches"][0]["organ"] == "Organ106_GenomicsRNALab"

        # 2. GET /api/registry/reload must NOT execute reload (404)
        with pytest.raises(urllib.error.HTTPError) as ei_get:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/api/registry/reload", timeout=5)
        assert ei_get.value.code == 404

        # 3. POST /api/registry/reload without CSRF token must return 403
        req_unauth = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/registry/reload",
            data=json.dumps({"organ": "Organ106_GenomicsRNALab", "reimport": False}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as ei_403:
            urllib.request.urlopen(req_unauth, timeout=5)
        assert ei_403.value.code == 403

        # 4. POST /api/registry/reload WITH CSRF token succeeds cleanly
        req_auth = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/registry/reload",
            data=json.dumps({"organ": "Organ106_GenomicsRNALab", "reimport": False}).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-Symbiote-Token": token},
            method="POST",
        )
        with urllib.request.urlopen(req_auth, timeout=5) as r2:
            assert r2.status == 200
            res_rl = json.loads(r2.read().decode("utf-8"))
        assert res_rl["ok"] is True
        assert res_rl["organ"] == "Organ106_GenomicsRNALab"
        assert reg.reloads_total == 1
    finally:
        srv.shutdown()
        srv.server_close()


def test_llama_watchdog_recovery_and_cinema_suspend_guard():
    q4 = Qwen4ExclusiveGPURuntime(port=19999)
    starts = {"count": 0}

    def _fake_start() -> bool:
        starts["count"] += 1
        q4.available = True
        q4.intentionally_suspended = False
        q4.proc = SimpleNamespace(pid=4242, poll=lambda: None)
        return True

    q4.start = _fake_start  # type: ignore[method-assign]
    q4.stop = lambda: setattr(q4, "proc", None)  # type: ignore[method-assign]
    q4._is_healthy = lambda: False  # type: ignore[method-assign]

    # 1. Intentional Cinema suspend prevents watchdog from fighting Cinema GPU lease
    host = SymbioteEngineHostAdapter(SimpleNamespace(qwen4=q4))
    assert host.suspend_host_llm() is True
    assert q4.intentionally_suspended is True
    res_susp = q4.ensure_alive_or_recover()
    assert res_susp["ok"] is True
    assert res_susp["action"] == "skipped_suspended"
    assert starts["count"] == 0

    # Resume clears suspension cleanly
    assert host.resume_host_llm() is True
    assert q4.intentionally_suspended is False
    assert starts["count"] == 1

    # 2. Crashed process (poll() != None) recovers immediately
    q4.proc = SimpleNamespace(pid=4242, poll=lambda: 137)
    res_crash = q4.ensure_alive_or_recover()
    assert res_crash["ok"] is True
    assert res_crash["action"] == "recovered"
    assert res_crash["reason"] == "process_exited"
    assert res_crash["recoveries_total"] == 1
    assert starts["count"] == 2

    # 3. Hung process (/health failing 3 consecutive times) recovers on 3rd miss
    q4.proc = SimpleNamespace(pid=4242, poll=lambda: None)
    r1 = q4.ensure_alive_or_recover(fail_threshold=3)
    r2 = q4.ensure_alive_or_recover(fail_threshold=3)
    r3 = q4.ensure_alive_or_recover(fail_threshold=3)
    assert r1["action"] == "health_miss"
    assert r2["action"] == "health_miss"
    assert r3["action"] == "recovered"
    assert r3["recoveries_total"] == 2
    assert starts["count"] == 3


def test_server_py_v84_hygiene_version_and_zero_ai_dashes():
    major = int(__version__.split(".")[0])
    assert major >= 84
    assert float(SYMBIOTE_VERSION_SHORT) >= 84.0

    server_src = (REPO / "symbioteos" / "server.py").read_text(encoding="utf-8")
    lines = server_src.splitlines()
    assert len(lines) < 800, f"server.py exceeded 800-line budget ({len(lines)} lines)"
    header = "\n".join(lines[:25])
    assert f"SymbioteOS v{SYMBIOTE_VERSION_SHORT}" in header
    assert "-c 32768" in header
    assert "Mamba-370M" in header
    assert "OrganRegistry" in header
    assert "SymbioteOS v3.0" not in header
    assert "Mamba-130M" not in header
    assert "-c 4096" not in header
    assert 'SYMBIOTE_TORCH_THREADS' in server_src
    assert 'os.cpu_count()' not in server_src
    assert "Organ59CognitiveBranchPredictor(hit_cos_threshold=0.58, min_prob_admit=0.15, max_branches=16)" in server_src

    for fp in (
        REPO / "symbioteos" / "server.py",
        REPO / "symbioteos" / "qwen4_client.py",
        REPO / "symbioteos" / "runtime_coherence.py",
        REPO / "symbioteos" / "core" / "organ_registry.py",
        *sorted(DEFAULT_MANIFEST_DIR.glob("*.json")),
    ):
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash detected in {fp.name}"
