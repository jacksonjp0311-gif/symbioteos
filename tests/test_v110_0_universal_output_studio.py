"""
SymbioteOS v110.0 (Paper LX) Verification Suite:
Universal Proof-Carrying Output Studio (13 Offline Alienware Primitives,
Safe Pure-JS Math Evaluator, Co-Edit/Diff Canvas, RDKit Proof-Carrying Chem
Cards, Interactive PBFT Sim Auto-Visuals & Local Offline Dual-Voice Audio Briefings).

Strictly pure CPU (`0.0 MB` extra GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos import SYMBIOTE_VERSION_SHORT, __version__
from symbioteos.core.adaptive_audio_briefing import (
    build_spoken_briefing_script,
    synthesize_offline_audio_briefing,
)
from symbioteos.core.adaptive_canvas_engine import render_chem_proof_card
from symbioteos.core.adaptive_visual_compiler import compile_visual_from_receipt
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT, DynamicOrganSchemaRouter
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS, recall_science_vault_fast
from symbioteos.recursive_agent_routes import handle_agents_post

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_v110_rdkit_proof_carrying_chem_card(tmp_path: Path):
    # Aspirin SMILES
    res = render_chem_proof_card("CC(=O)OC1=CC=CC=C1C(=O)O", name="Aspirin", media_dir=tmp_path)
    assert res["ok"] is True
    assert res["organ"] == "Organ73_ChemLab"
    assert res["properties"]["formula"] == "C9H8O4"
    assert abs(float(res["properties"]["mw"]) - 180.16) < 0.25
    assert "<svg" in res["svg"]
    assert len(res["proof_sha16"]) == 16
    assert res["gpu_vram_mb"] == 0.0

    bad = render_chem_proof_card("NOT_A_VALID_SMILES_XYZ###", media_dir=tmp_path)
    assert bad["ok"] is False


def test_v110_offline_dual_voice_audio_briefing(tmp_path: Path):
    turns = build_spoken_briefing_script(
        "SymbioteOS v110 verifies Carnot efficiency at 68.42 percent. "
        "It also synthesizes offline dual-voice audio briefings with zero cloud calls. "
        "All GPU VRAM stays exclusively on llama-server.",
        mode="dual",
    )
    assert len(turns) >= 3
    assert any(t["role"] == "host" for t in turns)
    assert any(t["role"] == "analyst" for t in turns)

    res = synthesize_offline_audio_briefing(
        "SymbioteOS v110 local verification briefing. Carnot limit verified at 68.42 percent.",
        media_dir=tmp_path,
        mode="dual",
    )
    assert res["ok"] is True
    assert res["url"].startswith("/api/media/")
    assert res["bytes"] > 1000
    assert (tmp_path / res["filename"]).is_file()
    assert len(res["audio_sha16"]) == 16
    assert res["gpu_vram_mb"] == 0.0


def test_v110_pbft_interactive_sim_auto_visual():
    vis = compile_visual_from_receipt({
        "organ": "Organ113_CryptoPQCSystemsLab",
        "verifier_status": "EXACT_VERIFIED",
        "exact_value": "PBFT N=14 f=5 | safe=False | Q=9 overlap=4 honest_overlap=0 (min_N=16)",
        "proof_sha16": "aabbccddeeff0011",
    })
    assert vis is not None
    assert vis["kind"] == "sim"
    assert vis["proof_carrying"] is True
    assert len(vis["sliders"]) == 2
    assert len(vis["readouts"]) == 3
    assert vis["plot"]["marker_x_var"] == "f"


def test_v110_studio_pack_hygiene_budgets_and_vault_pack29():
    assert int(__version__.split(".")[0]) >= 110
    assert float(SYMBIOTE_VERSION_SHORT) >= 110.0

    toks = DynamicOrganSchemaRouter.estimate_tokens(CORE_STATIC_SYSTEM_PROMPT)
    assert toks <= 800, f"CORE_STATIC_SYSTEM_PROMPT exceeded 800 tokens: {toks}"
    for token in ("sim", "slides", "dashboard", "mindmap", "timeline", "compare", "quiz", "chem"):
        assert token in CORE_STATIC_SYSTEM_PROMPT

    idx_txt = (REPO_ROOT / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8")
    assert len(idx_txt.splitlines()) < 1000
    assert "/static/adaptive_studio_pack.js" in idx_txt

    pack_js = (REPO_ROOT / "symbioteos" / "portal" / "adaptive_studio_pack.js").read_text(encoding="utf-8")
    assert not re.search(r"\bnew\s+Function\s*\(", pack_js)
    assert not re.search(r"\beval\s*\(", pack_js)
    assert not re.search(r'onclick="[^"]*\$\{', pack_js)
    assert "\u2014" not in pack_js and "\u2013" not in pack_js
    assert "safeEvalMathExpr" in pack_js

    canvas_js = (REPO_ROOT / "symbioteos" / "portal" / "adaptive_canvas.js").read_text(encoding="utf-8")
    assert "computeSimpleLineDiff" in canvas_js
    assert "requestAudioBriefing" in canvas_js
    assert "registerRenderer" in canvas_js

    assert len(SCIENCE_VAULT_DOCUMENTS) >= 29
    rec = recall_science_vault_fast("adaptive studio pack slides dashboard mindmap audio briefing render_chem", top_k=2)
    assert "29_v110_universal_proof_carrying_output_studio" in rec


def test_v110_canvas_chem_and_audio_routes_direct():
    class _H:
        def __init__(self):
            self.code = 0
            self.payload = None
        def _send_json(self, code, payload):
            self.code = code
            self.payload = payload

    h_chem = _H()
    assert handle_agents_post(h_chem, object(), "/api/canvas/render_chem", {"smiles": "CCO", "name": "Ethanol"}) is True
    assert h_chem.code == 200
    assert h_chem.payload["ok"] is True
    assert h_chem.payload["properties"]["formula"] == "C2H6O"
    assert "<svg" in h_chem.payload["svg"]

    h_aud = _H()
    assert handle_agents_post(h_aud, object(), "/api/canvas/audio_briefing", {"text": "SymbioteOS offline briefing verified.", "mode": "dual"}) is True
    assert h_aud.code == 200
    assert h_aud.payload["ok"] is True
    assert h_aud.payload["bytes"] > 1000
