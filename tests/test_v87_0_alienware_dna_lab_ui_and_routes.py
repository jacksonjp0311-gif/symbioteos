"""SymbioteOS v87.0 Tests: Alienware DNA Lab UI Contracts, CSRF-Protected /api/dna/* Routes & Living Genome Integration (0 MB VRAM)."""
from __future__ import annotations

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
from symbioteos.core.cognitive_epigenome import CognitiveEpigenome
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ106_genomics_rna_lab import Organ106GenomicsRNALab
from symbioteos.core.organ107_organism_systems_lab import Organ107LivingOrganismLab
from symbioteos.core.organ74_bio_engine import Organ74BioEngine
from symbioteos.core.organ_registry import OrganRegistry
from symbioteos.core.pegasus_agent_tools import PegasusAdaptiveGenomeStore
from symbioteos.core.topological_immune_memory import TopologicalImmuneMemory
from symbioteos.http_routes import ThreadedServer, make_handler

REPO = Path(__file__).resolve().parent.parent


def test_dna_lab_http_routes_csrf_epigenome_evolution_and_assays(tmp_path: Path):
    reg = OrganRegistry()
    reg.boot()
    epi = CognitiveEpigenome(tmp_path / "epigenome.json")
    imm = TopologicalImmuneMemory(tmp_path / "immune.json")
    gstore = PegasusAdaptiveGenomeStore(tmp_path / "genome_store.json")
    gstore.ensure_baseline({"epigenome_clusters": dict(epi.cluster_expression)})

    engine = SimpleNamespace(
        ready=True,
        organ_registry=reg,
        cognitive_epigenome=epi,
        topological_immune=imm,
        organ102_formal=Organ102FormalProofKernel(),
        organ106_genomics=Organ106GenomicsRNALab(media_dir=tmp_path),
        organ107_organism=Organ107LivingOrganismLab(media_dir=tmp_path),
        organ74_bio=Organ74BioEngine(media_dir=tmp_path),
        pegasus_tools=SimpleNamespace(genome_store=gstore),
        last_sheaf={"verdict": "HARMONIC_CONSENSUS", "sheaf_energy": 0.12, "dominant_edge": "routing_QM", "sheaf_consensus": 0.96},
    )
    tok = "v87-dna-csrf-token"
    srv = ThreadedServer(("127.0.0.1", 0), make_handler(engine, session_token=tok))
    port = srv.server_address[1]
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        # 1. GET /api/dna/state
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/dna/state", timeout=5) as r:
            assert r.status == 200
            st = json.loads(r.read().decode("utf-8"))
        assert st["ok"] is True
        assert st["version"] == SYMBIOTE_VERSION_SHORT
        assert st["organ_registry"]["total_manifests"] >= 43
        assert len(st["epigenome"]["genes"]) >= 43

        # 2. GET /api/dna/plasmid/export
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/dna/plasmid/export?organ=Organ106_GenomicsRNALab", timeout=5) as r_pl:
            pl = json.loads(r_pl.read().decode("utf-8"))
        assert pl["ok"] is True
        assert pl["plasmid"]["schema"] == "symbioteos.plasmid.v1"

        # 3. Unauthenticated POSTs MUST fail with HTTP 403
        for ep in ("/api/dna/epigenome/modulate", "/api/dna/evolve/propose", "/api/dna/lab/run"):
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
            with urllib.request.urlopen(req, timeout=10) as resp:
                assert resp.status == 200
                return json.loads(resp.read().decode("utf-8"))

        # 4. Authenticated epigenome preset modulation
        m_res = _post("/api/dna/epigenome/modulate", {"preset": "genomics_bio_research"})
        assert m_res["ok"] is True
        assert m_res["state"]["epigenome"]["active_preset"] == "genomics_bio_research"

        # 5. Authenticated Eigen + Z3 somatic mutation commit + rollback
        ev_res = _post("/api/dna/evolve/propose", {"cluster": "math", "delta": 0.08, "apply": True})
        assert ev_res["ok"] is True
        assert ev_res["committed"] is True
        assert ev_res["z3_gate"]["verdict"] == "PROVEN_UNSAT"
        assert ev_res["genome_release_id"].startswith("genome_v")
        rb_res = _post("/api/dna/evolve/rollback", {})
        assert rb_res["ok"] is True
        assert rb_res["rolled_back_to"]["release_id"].startswith("genome_v1_")

        # 6. Authenticated frontier RNA pseudoknot & Hopfield-Ninio kinetic proofreading assays
        pk_res = _post("/api/dna/lab/run", {"assay": "fold_pseudoknot", "params": {"sequence": "GGGGCCAACCCCCUUGGCCAAAAGGGGG", "mg_mM": 5.0}})
        assert pk_res["ok"] is True
        assert pk_res["pseudoknot_detected"] is True
        assert pk_res["visual"]["media_url"].startswith("/api/media/")

        kp_res = _post("/api/dna/lab/run", {"assay": "kinetic_proofreading", "params": {"ddg_kcal_mol": 4.2, "stages": 2}})
        assert kp_res["ok"] is True
        assert kp_res["error_reduction_factor"] > 1e5
    finally:
        srv.shutdown()
        srv.server_close()


def test_alienware_dna_lab_ui_contracts_line_budgets_and_zero_ai_dashes():
    assert tuple(int(x) for x in __version__.split(".")[:2]) >= (87, 0)
    assert tuple(int(x) for x in SYMBIOTE_VERSION_SHORT.split(".")[:2]) >= (87, 0)

    pdir = REPO / "symbioteos" / "portal"
    idx = (pdir / "index.html").read_text(encoding="utf-8")
    org_js = (pdir / "organism3d.js").read_text(encoding="utf-8")
    dna_js = (pdir / "dnalab.js").read_text(encoding="utf-8")
    dna_css = (pdir / "dnalab.css").read_text(encoding="utf-8")
    srv_src = (REPO / "symbioteos" / "server.py").read_text(encoding="utf-8")

    assert len(idx.splitlines()) < 1000, f"index.html exceeded 1000 lines ({len(idx.splitlines())})"
    assert len(srv_src.splitlines()) < 800, f"server.py exceeded 800 lines ({len(srv_src.splitlines())})"
    assert 'data-orgmode="dna_lab"' in idx
    assert 'id="dnaLabOverlay"' in idx
    assert '/static/dnalab.css' in idx
    assert '/static/dnalab.js' in idx
    assert '<code>xray-diff</code>' in idx
    assert "window.SymbioteDNALab" in org_js
    assert "dnaHelixCanvas" in dna_js
    assert "OrganismEventBus" in dna_js
    assert "shadowBlur" not in dna_js  # zero-lag 60fps canvas invariant

    for fp in (
        pdir / "dnalab.js",
        pdir / "dnalab.css",
        REPO / "symbioteos" / "dna_lab_routes.py",
    ):
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash detected in {fp.name}"
