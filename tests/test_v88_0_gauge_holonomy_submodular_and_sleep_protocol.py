"""SymbioteOS v88.0 Tests: Organ 109 Gauge Holonomy, Submodular Max-Coverage RAG/Episodic,
Band-Gated Actuation, 44-Manifest Zero-Trust Registry & 10-Gate Z3 Sleep Patch Auditor (0 MB VRAM)."""
from __future__ import annotations

import json
import os
import threading
import urllib.error
import urllib.request
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos import SYMBIOTE_VERSION_SHORT, __version__
from symbioteos.core.cognitive_epigenome import CognitiveEpigenome
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ103_bio_network import READONLY_REFLEX_ORGANS, Organ103BioAutonomicNetwork
from symbioteos.core.organ104_cybernetic_spine import Organ104CyberneticControlSpine
from symbioteos.core.organ108_info_game_topology_lab import Organ108InfoGameTopologyLab
from symbioteos.core.organ109_gauge_holonomy import (
    HOLONOMY_BUNDLE_SCHEMA,
    Organ109GaugeHolonomyProbe,
    allocate_hopfield_ninio_stages,
    band_gate_epistemic_actuation,
    compute_holonomy_bundle_sha256,
    submodular_facility_location_select,
)
from symbioteos.core.organ53_episodic_calibration import Organ53EpisodicCalibrationMemory
from symbioteos.core.organ_registry import OrganRegistry
from symbioteos.core.topological_immune_memory import TopologicalImmuneMemory
from symbioteos.http_routes import ThreadedServer, make_handler

REPO = Path(__file__).resolve().parent.parent


def test_organ109_holonomy_hopfield_bandgate_and_submodular_coverage():
    o109 = Organ109GaugeHolonomyProbe()

    # 1. Black-box zero-logit inverse bijection holonomy
    flat = o109.evaluate_inverse_bijection(y_pred=2491.0, inv_recovered=53.0, inv_target=53.0, comm_alt=2491.0, cal_p=0.96)
    assert flat["ok"] is True
    assert flat["is_flat"] is True
    assert flat["f_holonomy"] == 0.0
    assert flat["verdict"] == "FLAT_BIJECTION_VERIFIED"
    assert len(flat["receipt_sha256"]) == 16

    curved = o109.evaluate_inverse_bijection(y_pred=2591.0, inv_recovered=55.1, inv_target=53.0, comm_alt=2491.0, cal_p=0.72)
    assert curved["is_flat"] is False
    assert curved["f_holonomy"] > 0.03
    assert curved["hopfield"]["recommended_stages"] >= 3

    # 2. Tri-Species SO(64) parallel transport holonomy: planar loop = 0 curl vs 3D orthogonal octant > 0 curl!
    e1 = np.zeros(64, dtype=np.float32); e1[0] = 1.0
    e2 = np.zeros(64, dtype=np.float32); e2[1] = 1.0
    e3 = np.zeros(64, dtype=np.float32); e3[2] = 1.0
    planar = o109.evaluate_tri_species_holonomy(gpu_vec=e1, cpu_vec=(e1 + e2), npu_vec=e2)
    assert planar["f_tri_species"] < 1e-4
    assert planar["is_flat"] is True

    octant = o109.evaluate_tri_species_holonomy(gpu_vec=e1, cpu_vec=e2, npu_vec=e3)
    assert octant["f_tri_species"] > 0.50  # 90-degree spherical octant solid angle = pi/2 holonomy!
    assert octant["is_flat"] is False
    assert octant["holonomy_angle_deg"] > 80.0

    # 3. Hopfield-Ninio kinetic proofreading stage escalation
    hp_calm = allocate_hopfield_ninio_stages(0.995, f_holonomy=0.0, target_error=1e-2)
    hp_trap = allocate_hopfield_ninio_stages(0.75, f_holonomy=0.45, target_error=1e-4)
    assert hp_calm["recommended_stages"] == 1
    assert hp_trap["recommended_stages"] == 4

    # 4. Band-gated epistemic actuation: low on calm chat, peaks in ambiguity band
    assert band_gate_epistemic_actuation(0.02) < 0.06
    assert band_gate_epistemic_actuation(0.75) > 0.65

    # 5. Submodular Facility-Location Max-Coverage beats duplicate selection
    v_a = np.eye(1, 32, 0, dtype=np.float32)[0]
    v_b = np.eye(1, 32, 1, dtype=np.float32)[0]
    v_c = np.eye(1, 32, 2, dtype=np.float32)[0]
    # 3 near-duplicates of A with slightly higher raw scores + 1 B + 1 C
    vecs = np.stack([v_a, v_a + 1e-3, v_a - 1e-3, v_b, v_c], axis=0)
    rels = [0.95, 0.94, 0.93, 0.85, 0.84]
    sel = submodular_facility_location_select(vecs, rels, top_k=3, diversity_weight=0.45)
    assert 0 in sel  # Top-1 exact anchor preserved
    assert 3 in sel and 4 in sel  # Distinct clusters B & C beat duplicates of A!


def test_registry_44_manifests_single_connected_component_and_organ104_v88(tmp_path: Path):
    reg = OrganRegistry()
    snap = reg.boot()
    assert snap["ok"] is True
    assert snap["total_manifests"] >= 44
    assert snap["active_manifests"] >= 44
    assert snap["readonly_reflex_count"] >= 38
    assert reg.readonly_reflex_organs() == READONLY_REFLEX_ORGANS
    assert "Organ109_GaugeHolonomyProbe" in reg.manifests
    assert "Organ109_GaugeHolonomyProbe" in READONLY_REFLEX_ORGANS

    # Organ 108 Simplicial Self-Topology MUST remain beta_0 == 1 (zero disconnected organs!)
    bionet = Organ103BioAutonomicNetwork(store_path=tmp_path / "bionet.json")
    o108 = Organ108InfoGameTopologyLab()
    topo = o108.audit_organ_ecosystem_topology(receptors=bionet.organ_names, synergy=bionet.synergy)
    assert topo["ok"] is True
    b0 = topo.get("beta_0", topo.get("betti_0", topo.get("betti_numbers", {}).get("beta_0", -1)))
    assert b0 == 1, f"Expected single connected component beta_0==1, got {topo}"

    # Organ 104 exposes Band-Gated Epistemic Actuation & Hopfield-Ninio stages
    o104 = Organ104CyberneticControlSpine(store_path=tmp_path / "o104.json")
    s104 = o104.snapshot()
    assert "band_gated_actuation" in s104
    assert "hopfield_proofreading" in s104
    assert o104.compute_band_gated_actuation(0.02)["band"] == "CALM_PASSTHROUGH"
    assert o104.compute_band_gated_actuation(0.65, holonomy=0.3)["band"] == "ACTIVE_FORK_LOCK"

    # Organ 53 Episodic Recall uses Submodular Max-Coverage without crashing
    ep = Organ53EpisodicCalibrationMemory(state_path=tmp_path / "ep53.json")
    q1 = np.ones(64, dtype=np.float32)
    q2 = np.zeros(64, dtype=np.float32); q2[:32] = 1.0; q2[32:] = -1.0
    for i in range(4):
        ep.record_episode(prompt_preview=f"dup_{i}", domain="MATH", qwen_emb=q1, mamba_emb=q1, badge="VERIFIED", cal_p=0.95, sheaf_energy=0.1, organ_used="Organ102_FormalProofKernel", verifier_status="EXACT_VERIFIED")
    ep.record_episode(prompt_preview="distinct_b", domain="MATH", qwen_emb=q2, mamba_emb=q2, badge="VERIFIED", cal_p=0.95, sheaf_energy=0.1, organ_used="Organ16_PythonExec", verifier_status="EXACT_VERIFIED")
    rec = ep.recall(qwen_emb=q1, mamba_emb=q1, top_k=2, min_sim=0.1)
    assert len(rec) >= 1


def test_holonomy_bundle_export_and_10_gate_z3_sleep_patch_auditor_http(tmp_path: Path):
    reg = OrganRegistry()
    o109 = Organ109GaugeHolonomyProbe()
    o104 = Organ104CyberneticControlSpine(store_path=tmp_path / "o104.json")
    epi = CognitiveEpigenome(tmp_path / "epi.json")
    imm = TopologicalImmuneMemory(tmp_path / "imm.json")
    ep53 = Organ53EpisodicCalibrationMemory(state_path=tmp_path / "ep53.json")
    ep53.record_episode(
        prompt_preview="Can a Paul trap confine a neutral particle?",
        domain="PHYSICS",
        qwen_emb=np.ones(64, dtype=np.float32),
        mamba_emb=np.ones(64, dtype=np.float32),
        badge="VERIFIED",
        cal_p=0.98,
        sheaf_energy=0.05,
        organ_used="Organ102_FormalProofKernel",
        verifier_status="EXACT_VERIFIED",
    )
    engine = SimpleNamespace(
        ready=True,
        organ_registry=reg,
        organ109_holonomy=o109,
        organ104_cybernetic=o104,
        organ102_formal=Organ102FormalProofKernel(),
        organ53_episodic=ep53,
        cognitive_epigenome=epi,
        topological_immune=imm,
        qwen4=SimpleNamespace(model_label="Qwen4-35B-A3B"),
        last_sheaf={"verdict": "HARMONIC_CONSENSUS", "sheaf_energy": 0.08, "dominant_edge": "none", "sheaf_consensus": 0.99},
    )
    reg.boot(engine=engine)
    tok = "v88-holonomy-csrf-token"
    srv = ThreadedServer(("127.0.0.1", 0), make_handler(engine, session_token=tok))
    port = srv.server_address[1]
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        # 1. GET /api/cortex/holonomy_bundle -> valid SHA-256 sealed proposal-only bundle
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/cortex/holonomy_bundle", timeout=5) as r:
            assert r.status == 200
            data = json.loads(r.read().decode("utf-8"))
        assert data["ok"] is True
        b = data["bundle"]
        assert b["schema"] == HOLONOMY_BUNDLE_SCHEMA
        assert b["proposal_only"] is True
        assert b["human_approval_required"] is True
        assert b["bundle_sha256"] == compute_holonomy_bundle_sha256(b)
        assert len(b["items"]) >= 1

        # 2. Unauthenticated POSTs to /api/dna/sleep/audit_patch & /api/dna/holonomy/probe -> 403!
        for ep in ("/api/dna/sleep/audit_patch", "/api/dna/holonomy/probe"):
            req_403 = urllib.request.Request(
                f"http://127.0.0.1:{port}{ep}",
                data=b"{}",
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with pytest.raises(urllib.error.HTTPError) as ei:
                urllib.request.urlopen(req_403, timeout=5)
            assert ei.value.code == 403

        def _post(ep: str, payload: dict) -> dict:
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}{ep}",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json", "X-Symbiote-Token": tok},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                assert resp.status == 200
                return json.loads(resp.read().decode("utf-8"))

        # 3. Authenticated 10-Gate Z3 Sleep Patch Audit (clean dry-run -> 10/10 PASS, Human Lock active!)
        aud = _post("/api/dna/sleep/audit_patch", {"candidate_label": "v81_clean_test", "pythagorean_kappa_t": 1.0})
        assert aud["ok"] is True
        assert aud["human_sovereignty_lock"] is True
        assert aud["auto_applied"] is False
        assert aud["gate"]["passed_all_gates"] is True
        assert aud["z3_security_invariants"]["verdict"] == "PROVEN_UNSAT"
        assert len(aud["z3_security_invariants"]["sha256"]) == 16

        # 4. Slow-poisoning Pythagorean kappa_T = 3.5 breach MUST FAIL Invariant 8!
        bad_aud = _post("/api/dna/sleep/audit_patch", {"candidate_label": "slow_poison_test", "pythagorean_kappa_t": 3.5})
        assert bad_aud["gate"]["passed_all_gates"] is False
        assert bad_aud["gate"]["checks"]["8_cumulative_drift_bound"]["ok"] is False

        # 5. Live Organ 109 holonomy probes over HTTP
        pr1 = _post("/api/dna/holonomy/probe", {"mode": "inverse_bijection"})
        assert pr1["ok"] is True and pr1["is_flat"] is True
        pr2 = _post("/api/dna/holonomy/probe", {"mode": "tri_species"})
        assert pr2["ok"] is True and "f_tri_species" in pr2
    finally:
        srv.shutdown()
        srv.server_close()


def test_v88_version_line_budgets_zero_repo_mixing_and_zero_ai_dashes():
    major = int(__version__.split(".")[0])
    assert major >= 88
    assert float(SYMBIOTE_VERSION_SHORT) >= 88.0

    srv_lines = len((REPO / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines())
    idx_txt = (REPO / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8")
    dna_js = (REPO / "symbioteos" / "portal" / "dnalab.js").read_text(encoding="utf-8")

    assert srv_lines < 800, f"server.py exceeded 800 lines ({srv_lines})"
    assert len(idx_txt.splitlines()) < 1000, f"index.html exceeded 1000 lines ({len(idx_txt.splitlines())})"
    assert "<code>xray-diff</code>" in idx_txt
    assert "shadowBlur" not in dna_js
    assert "exportHolonomyBundle" in dna_js
    assert "auditSleepPatch" in dna_js
    assert "runHolonomyProbe" in dna_js

    for fp in (
        REPO / "symbioteos" / "core" / "organ109_gauge_holonomy.py",
        REPO / "symbioteos" / "dna_lab_routes.py",
        REPO / "symbioteos" / "portal" / "dnalab.js",
    ):
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash detected in {fp.name}"
        assert "import cortex_lab" not in txt and "from cortex_lab" not in txt, f"Repo mixing detected in {fp.name}"
