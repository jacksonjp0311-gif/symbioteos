"""Unit tests for SymbioteOS v68.0: Photonic Ultra-Quality Overhaul + PEGASUS AgentSearch, Hybrid Ranker & CodeIntel (0.0 MB VRAM)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import symbioteos
from symbioteos.core.cognitive_bus_64d import (
    BUILTIN_TOOL_SCHEMAS,
    CORE_STATIC_SYSTEM_PROMPT,
    DynamicOrganSchemaRouter,
)
from symbioteos.core.organ98_divergent_synthesis import Organ98DivergentSynthesis
from symbioteos.core.pegasus_agent_tools import PegasusAgentToolSuite
from symbioteos.core.pegasus_agentsearch import (
    PegasusAgentSearchEngine,
    evaluate_char_coverage,
    rank_hybrid,
)
from symbioteos.core.pegasus_code_intel import PegasusCodeIntelligence, mask_javascript
from symbioteos.imagine_engine.optics import (
    OPTICS_PRESETS,
    phase_locked_detail_transfer_rgb,
    spectral_prior_align_rgb,
)
from symbioteos.imagine_engine.visual_bandit import _HYPER_CANDIDATES
from symbioteos.imagine_engine.visual_critic import analyze_visual_rgb


def test_v68_pegasus_agentsearch_fts5_fuzzy_sha256_and_jail(tmp_path: Path) -> None:
    ws = tmp_path / "repo"
    (ws / "src").mkdir(parents=True)
    (ws / "src" / "photonic_router.py").write_text(
        "def compute_focal_sharpness(patches):\n    return sum(patches) / max(1, len(patches))\n",
        encoding="utf-8",
    )
    (ws / "src" / "optics_guard.py").write_text(
        "# highlight rolloff mask protects backlit skin\ndef apply_highlight_mask(lum):\n    return 1.0 - lum ** 2.5\n",
        encoding="utf-8",
    )
    # Private secret file MUST be excluded from index and blocked from reads
    (ws / ".env").write_text("SECRET_TOKEN=do_not_index_me\n", encoding="utf-8")

    db_p = tmp_path / "state" / "agentsearch.sqlite3"
    eng = PegasusAgentSearchEngine(ws, db_p)
    try:
        idx1 = eng.index()
        assert idx1["ok"] is True
        assert idx1["scanned_files"] == 2
        assert idx1["updated"] == 2

        # Incremental sync skips unchanged files cleanly
        idx2 = eng.index()
        assert idx2["unchanged"] == 2
        assert idx2["updated"] == 0

        # FTS5 trigram literal + pruned fuzzy filename search
        fs_lit = eng.file_search("photonic_router")
        assert fs_lit["ok"] is True
        assert any(h["path"] == "src/photonic_router.py" for h in fs_lit["hits"])
        fs_fuz = eng.file_search("photnic_routr")
        assert fs_fuz["ok"] is True
        assert fs_fuz["strategy"] == "fuzzy_pruned_scan"
        assert any(h["path"] == "src/photonic_router.py" for h in fs_fuz["hits"])

        # Content search with live-byte SHA-256 verification
        cs = eng.content_search("compute_focal_sharpness", rerank_mode="hybrid")
        assert cs["ok"] is True
        assert len(cs["files"]) == 1
        sha = cs["files"][0]["content_sha256"]
        assert len(sha) == 64

        # Secret file never indexed or returned
        cs_sec = eng.content_search("do_not_index_me")
        assert cs_sec["files"] == []

        # Live-byte SHA-256 verification detects live disk mutation!
        v_ok = eng.verify_evidence("src/photonic_router.py", expected_sha256=sha)
        assert v_ok["verified"] is True

        (ws / "src" / "photonic_router.py").write_text(
            "def compute_focal_sharpness(patches):\n    return 0.99\n",
            encoding="utf-8",
        )
        v_stale = eng.verify_evidence("src/photonic_router.py", expected_sha256=sha)
        assert v_stale["verified"] is False

        # Read + character-interval coverage verification
        rd = eng.read_file("src/optics_guard.py", start_line=1, max_lines=50)
        assert rd["ok"] is True and rd["complete"] is True
        cov = eng.coverage_progress(["src/optics_guard.py", "src/photonic_router.py"])
        assert cov["complete"] is False
        st_map = {o["path"]: o["state"] for o in cov["obligations"]}
        assert st_map["src/optics_guard.py"] == "complete"
        assert st_map["src/photonic_router.py"] == "unread"

        # SQLite + FTS5 integrity & content-free metrics
        chk = eng.integrity_check()
        assert chk["ok"] is True
        met = eng.metrics()
        assert met["content_free"] is True
        assert met["evidence_matches"] >= 1 and met["evidence_mismatches"] >= 1
    finally:
        eng.close()


def test_v68_hybrid_tfidf_lsa_reachability_barrier_and_interval_coverage() -> None:
    rows = [
        {"id": "d1", "text": "quantum cavity mirror stability paraxial abcd"},
        {"id": "d2", "text": "paraxial abcd gaussian waist rayleigh range"},
        {"id": "d3", "text": "completely unrelated banana recipe baking oven"},
        {"id": "d4", "text": "another disconnected dessert sugar frosting cake"},
    ]
    ranked, meta = rank_hybrid(rows, "quantum cavity mirror", mode="hybrid")
    assert meta["semantic_available"] is True
    ids = [r["id"] for r in ranked]
    assert ids[0] == "d1"
    # d2 is connected to d1 via shared 'paraxial abcd' terms; d3/d4 are disconnected and MUST have 0 latent jump!
    for r in ranked:
        if r["id"] in ("d3", "d4"):
            assert r["latent_relevance"] == 0.0
    assert "d3" not in ids and "d4" not in ids

    # Character interval coverage detects gaps and SHA changes
    cov = evaluate_char_coverage(
        ["a.py", "b.py"],
        [
            {"path": "a.py", "sha256": "abc123", "offset": 0, "end": 50, "total_chars": 100},
            {"path": "a.py", "sha256": "abc123", "offset": 70, "end": 100, "total_chars": 100},
            {"path": "b.py", "sha256": "aaa", "offset": 0, "end": 20, "total_chars": 40},
            {"path": "b.py", "sha256": "bbb", "offset": 20, "end": 40, "total_chars": 40},
        ],
    )
    assert cov["complete"] is False
    by_p = {o["path"]: o for o in cov["obligations"]}
    assert by_p["a.py"]["state"] == "partial"
    assert by_p["a.py"]["missing_ranges"] == [[50, 70]]
    assert by_p["b.py"]["state"] == "changed"


def test_v68_pegasus_code_intel_ast_and_masked_js_impact(tmp_path: Path) -> None:
    ws = tmp_path / "proj"
    ws.mkdir()
    (ws / "core.py").write_text(
        "class PhotonicCore:\n"
        "    def refine_frame(self, img):\n"
        "        return img\n\n"
        "def run_pipeline(core, img):\n"
        "    return core.refine_frame(img)\n",
        encoding="utf-8",
    )
    (ws / "caller.py").write_text(
        "from core import PhotonicCore\n"
        "def go(x):\n"
        "    c = PhotonicCore()\n"
        "    return c.refine_frame(x)\n",
        encoding="utf-8",
    )
    (ws / "ui.js").write_text(
        "// refine_frame in comment should be masked out\n"
        "const fake = 'refine_frame in string';\n"
        "export function refine_frame(canvas) { return canvas; }\n"
        "function draw(c) { return refine_frame(c); }\n",
        encoding="utf-8",
    )

    masked = mask_javascript("// refine_frame\nconst s = 'refine_frame';\nrefine_frame();")
    assert masked.count("refine_frame") == 1

    ci = PegasusCodeIntelligence(ws)
    imp = ci.inspect("impact", "refine_frame")
    assert imp["ok"] is True
    def_paths = {d["path"] for d in imp["definitions"]}
    assert "core.py" in def_paths and "ui.js" in def_paths
    ref_paths = {r["path"] for r in imp["possible_references"]}
    assert "core.py" in ref_paths and "caller.py" in ref_paths and "ui.js" in ref_paths
    # Comment and string mentions in ui.js were masked: only 1 call reference in ui.js!
    ui_refs = [r for r in imp["possible_references"] if r["path"] == "ui.js"]
    assert len(ui_refs) == 1 and ui_refs[0]["kind"] == "call_syntax"

    # End-to-end tool suite dispatch for BOTH new PEGASUS organs
    suite = PegasusAgentToolSuite(ws, memory_dir=tmp_path / "mem")
    try:
        r_ci = suite.dispatch("Pegasus_CodeIntel", json.dumps({"operation": "impact", "query": "refine_frame"}))
        assert r_ci is not None and r_ci["verifier_status"] == "EXACT_VERIFIED"
        r_as = suite.dispatch("Pegasus_AgentSearch", json.dumps({"action": "content_search", "pattern": "PhotonicCore"}))
        assert r_as is not None and r_as["verifier_status"] == "EXACT_VERIFIED"
    finally:
        if suite._agentsearch is not None:
            suite._agentsearch.close()


def test_v68_patch_prerequisite_corouting_and_hybrid_schema_router() -> None:
    # Asking to patch/modify code MUST co-inject ReadText, AgentSearch, CodeIntel, SafeCheck alongside ProposePatch!
    res = DynamicOrganSchemaRouter.select_schemas(
        "propose a patch to modify the pipeline optics function in symbioteos",
        prompt_domain="CODE",
        register="ANALYTICAL",
    )
    sel = set(res["selected_tools"])
    assert res["patch_corouted"] is True
    for req_tool in (
        "Pegasus_ProposePatch",
        "Pegasus_ReadText",
        "Pegasus_AgentSearch",
        "Pegasus_CodeIntel",
        "Pegasus_SafeCheck",
    ):
        assert req_tool in sel, f"Missing co-routed prerequisite {req_tool} in {sel}"

    # Pure casual small talk still injects ZERO tools!
    res_cas = DynamicOrganSchemaRouter.select_schemas("hey how are you doing tonight?", prompt_domain="GENERAL", register="CASUAL")
    assert res_cas["selected_tools"] == []


def test_v68_highlight_safe_optics_focal_sharpness_and_series_title() -> None:
    # 1. Highlight protection mask suppresses sharpening delta on bright backlit areas (lum > 0.90) vs midtones
    yy, xx = np.mgrid[0:64, 0:64].astype(np.float32)
    ripple = 0.04 * np.sin(xx * 1.1) * np.cos(yy * 1.1)
    mid = np.clip(np.stack([0.45 + ripple] * 3, axis=-1), 0.0, 1.0)
    bright = np.clip(np.stack([0.93 + ripple] * 3, axis=-1), 0.0, 1.0)

    d_mid = float(np.mean(np.abs(phase_locked_detail_transfer_rgb(mid, mid, radius=2, gain=0.40) - mid)))
    d_bright = float(np.mean(np.abs(phase_locked_detail_transfer_rgb(bright, bright, radius=2, gain=0.40) - bright)))
    assert d_bright < d_mid * 0.45, f"Highlight mask did not damp bright delta ({d_bright} vs {d_mid})"

    spa_b = spectral_prior_align_rgb(bright, strength=0.25)
    assert np.isfinite(spa_b).all()

    # 2. Default optics and hyper presets stay subtle (anti-sandpaper!)
    for pk in ("cinema_35mm", "anamorphic", "documentary"):
        assert OPTICS_PRESETS[pk]["spa_strength"] <= 0.18
    for dom, cands in _HYPER_CANDIDATES.items():
        for c in cands:
            assert c["spa_strength"] <= 0.18, f"Aggressive SPA in {dom}/{c['id']}"
            assert c["detail_gain"] <= 0.08, f"Aggressive detail_gain in {dom}/{c['id']}"

    # 3. Focal-plane top-25% sharpness accurately scores shallow-DOF scenes with crisp subject + soft background
    img_dof = np.full((128, 128, 3), 120, dtype=np.uint8)
    # Realistic photographic-contrast detailed subject in center 32x32 patch, smooth bokeh everywhere else
    patch_y, patch_x = np.mgrid[0:32, 0:32]
    tex = np.clip(120 + 26 * np.sin(patch_x * 1.4) * np.cos(patch_y * 1.4), 0, 255).astype(np.uint8)
    img_dof[48:80, 48:80, 0] = tex
    img_dof[48:80, 48:80, 1] = tex
    img_dof[48:80, 48:80, 2] = tex
    vc = analyze_visual_rgb(img_dof)
    assert vc["ok"] is True
    assert "focal_sharpness" in vc
    assert vc["focal_sharpness"] > vc["sharpness"] + 0.10

    # 4. Organ 98 Qwen4 Director supports series_title JSON object and adds unsigned full-bleed hygiene
    o98 = Organ98DivergentSynthesis()

    def _mock_obj(_sys: str, _usr: str, max_tokens: int = 800) -> str:
        return json.dumps({
            "series_title": "Forgotten Coastal Machines",
            "shots": [
                {"title": "Tidal Brass Lighthouse", "aspect": "16:9", "prompt": "Weathered riveted copper lighthouse beacon rising from wet basalt sea cliffs under stormy silver dawn sky with Atlantic spray."},
                {"title": "Sunken Clockwork Pier", "aspect": "1:1", "prompt": "Moss-covered Victorian iron gears submerged beneath clear turquoise harbor tidepools as morning sunbeams illuminate drifting kelp."},
            ],
        })

    plan = o98.choreograph_series(theme_or_prompt="", raw_request="make me two cool scenes", count=2, llm_complete=_mock_obj)
    assert plan["series_title"] == "Forgotten Coastal Machines"
    assert plan["count"] == 2
    assert all("unsigned full-bleed" in it["prompt"].lower() for it in plan["items"])


def test_v68_manifests_native_1024_and_summary_only_batch_lock() -> None:
    assert int(symbioteos.__version__.split(".")[0]) >= 68
    approx_tokens = len(CORE_STATIC_SYSTEM_PROMPT.split()) * 1.35
    assert approx_tokens <= 800, f"CORE_STATIC_SYSTEM_PROMPT bloated: {approx_tokens:.1f}"
    assert "SymbioteOS v" in CORE_STATIC_SYSTEM_PROMPT

    schema_names = {e.name for e in BUILTIN_TOOL_SCHEMAS}
    assert "Pegasus_AgentSearch" in schema_names
    assert "Pegasus_CodeIntel" in schema_names

    # Pipeline keeps native 1024px+ base and checks focal_sharpness < 0.36 from clean raw copy
    pipe_txt = Path("symbioteos/imagine_engine/pipeline.py").read_text(encoding="utf-8")
    assert "focal_sharpness" in pipe_txt
    assert "focal_sh < 0.36" in pipe_txt
    assert "width, height = 1024, 1024" in pipe_txt
    assert "if width >= 1024 and height >= 1024:\n                    width, height = 768, 768" not in pipe_txt

    # Post-batch summary-only lock prevents surprise (N+1)th Hop #1 image
    orch_txt = Path("symbioteos/chat_orchestrator.py").read_text(encoding="utf-8")
    assert "is_completed_imagine_batch" in orch_txt
    assert "max_hops = 0 if is_completed_imagine_batch" in orch_txt

    # Contact Sheet 1-click CanvasDrift 2K Diff button (zero inline onclick!)
    im_js = Path("symbioteos/portal/imagine.js").read_text(encoding="utf-8")
    assert "canvasdrift-slot" in im_js
    assert "onclick=" not in im_js.lower()

    # Zero cross-repo imports from PEGASUS or CORTEX inside our new clean-room modules
    for mod in ("symbioteos/core/pegasus_agentsearch.py", "symbioteos/core/pegasus_code_intel.py"):
        src = Path(mod).read_text(encoding="utf-8")
        assert "from agentsearch" not in src and "import agentsearch" not in src
        assert "import retrieval_rank" not in src and "import code_intelligence" not in src
        assert "\u2014" not in src and "\u2013" not in src

    assert len(Path("symbioteos/portal/index.html").read_text(encoding="utf-8").splitlines()) < 1000
    assert len(Path("symbioteos/server.py").read_text(encoding="utf-8").splitlines()) < 800
