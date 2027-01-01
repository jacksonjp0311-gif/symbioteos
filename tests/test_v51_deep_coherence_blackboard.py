"""
SymbioteOS v51.1 Deep Coherence, Typed Turn Blackboard & Honest Self-Diagnostics Tests
======================================================================================
Pure-CPU verification (0.0 MB GPU VRAM, zero live LLM required):
  1. TypedTurnBlackboard cross-organ ingestion, SHA stamping, hop context formatting,
     and automatic Organ 69 visual payload enrichment from CPU-computed scientific state.
  2. Exact analytical crystallography (BCC steel Fe-C, FCC austenite, Diamond Si) inside
     Organ 73 ChemLab + natural polymath pre-dispatch.
  3. Anti-capitulation rule inside CORE_STATIC_SYSTEM_PROMPT (strict <= 800 token budget).
  4. Manifest blindness fix (other/more/new organs + tok/s speed questions) & zero-VRAM
     multi-turn PREV_TURN_DIAGNOSTIC grounding.
  5. Brainstorming register & Law 39 FRAMING_ANCHOR noise reduction without weakening
     genuine high-novelty + high-sheaf-tension detection.
  6. Zero AI dashes across all v51.1 modified modules.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def test_typed_turn_blackboard_scientific_to_visual_enrichment(tmp_path: Path) -> None:
    from symbioteos.core.organ73_chemlab import Organ73ChemLab
    from symbioteos.core.turn_blackboard import TypedTurnBlackboard

    chem = Organ73ChemLab(media_dir=tmp_path)
    lat_res = chem.execute("Compute exact BCC iron-carbon steel crystal lattice geometry")
    assert lat_res["verifier_status"] == "EXACT_VERIFIED"
    lat = lat_res["lattice"]
    assert lat["structure"] == "BCC"
    assert lat["host_atom"] == "Fe" and lat["solute_atom"] == "C"
    assert lat["coordination_number"] == 8 and lat["atoms_per_cell"] == 2
    assert abs(lat["packing_fraction"] - (math.pi * math.sqrt(3.0) / 8.0)) < 1e-5
    assert lat["octahedral_strain_ratio"] > 3.5

    fcc_res = chem.execute('{"action":"lattice","structure":"FCC","host_atom":"Fe","solute_atom":"C"}')
    assert fcc_res["verifier_status"] == "EXACT_VERIFIED"
    assert fcc_res["lattice"]["coordination_number"] == 12
    assert fcc_res["lattice"]["atoms_per_cell"] == 4
    assert fcc_res["lattice"]["octahedral_void_angstrom"] > lat["octahedral_void_angstrom"]

    bb = TypedTurnBlackboard()
    bb.begin_turn(42)
    slot = bb.ingest_organ_result(lat_res, hop=0)
    assert slot is not None and slot.slot_kind == "lattice"
    assert len(slot.sha12) == 12

    hop_ctx = bb.format_hop_context()
    assert "[TURN BLACKBOARD (Typed Verified State)]" in hop_ctx
    assert "BCC" in hop_ctx and "Organ73_ChemLab" in hop_ctx

    enriched_raw = bb.enrich_visual_payload(json.dumps({"mode": "image", "prompt": "metallic steel lattice visualization"}))
    enriched = json.loads(str(enriched_raw))
    assert "BCC crystal lattice" in enriched["prompt"]
    assert "APF=0.680175" in enriched["prompt"]
    assert bb.visual_enrichments_total == 1

    snap = bb.snapshot()
    assert snap["gpu_vram_mb"] == 0.0
    assert snap["writes_total"] == 1 and "lattice" in snap["turn_slots"]


def test_v51_1_anti_capitulation_manifest_and_framing_hygiene() -> None:
    from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT, DynamicOrganSchemaRouter
    from symbioteos.core.law35_mti_interruption import detect_polymath_science_pre_dispatch
    from symbioteos.core.organ51_cymatics import classify_conversational_register
    from symbioteos.core.organ60_active_inquiry import Organ60ActiveInquiryEngine

    # 1. Static prompt budget & intellectual pushback spine
    toks = DynamicOrganSchemaRouter.estimate_tokens(CORE_STATIC_SYSTEM_PROMPT)
    assert 200 <= toks <= 800, f"Static prompt exceeded 800 tokens: {toks}"
    assert "Never hedge, mirror attachment, or flip when challenged" in CORE_STATIC_SYSTEM_PROMPT
    assert "Reject impossible premises" in CORE_STATIC_SYSTEM_PROMPT

    # 2. Crystal lattice geometry auto-dispatches to Organ73_ChemLab
    poly = detect_polymath_science_pre_dispatch("Compute the exact BCC crystal lattice packing factor and interstitial void ratio for steel")
    assert poly is not None and poly[0] == "Organ73_ChemLab"

    # 3. Open system brainstorming stays CASUAL (no 256t REFRAIN stall) & Law 39 stays quiet on routine follow-ups
    for p in (
        "what else can i do to improve and evolve this system?",
        "what could i give to you as other organs?",
        "are you sure there arent some more organs?",
        "why is my tok so low now",
    ):
        reg = classify_conversational_register(p)
        assert reg["register"] == "CASUAL", f"Expected CASUAL for {p!r}, got {reg}"

    o60 = Organ60ActiveInquiryEngine()
    calm_followup = o60.analyze_turn(
        user_message="are you sure there arent some more organs that could help?",
        qwen_open_p=0.88,
        mamba_open_p=0.80,
        sheaf_energy=0.35,
        structural_novelty=0.65,
        register="ANALYTICAL",
    )
    assert calm_followup["action"] == "DIRECT_FLOW"

    # Genuine high novelty + high sheaf tension still triggers FRAMING_ANCHOR
    real_novel = o60.analyze_turn(
        user_message="Design a non-Euclidean sheaf topology across 14 coupled optical cavities with exotic boundary conditions",
        qwen_open_p=0.78,
        mamba_open_p=0.72,
        sheaf_energy=1.25,
        h16_geodesic_dist=2.2,
        ssm_shift=0.62,
        structural_novelty=0.90,
        register="ANALYTICAL",
    )
    assert real_novel["action"] == "FRAMING_ANCHOR"

    # 4. Self-arch / tok/s triggers & zero AI dashes across all edited files
    orch_src = (REPO / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8")
    disp_src = (REPO / "symbioteos" / "organ_dispatcher.py").read_text(encoding="utf-8")
    bb_src = (REPO / "symbioteos" / "core" / "turn_blackboard.py").read_text(encoding="utf-8")
    c73_src = (REPO / "symbioteos" / "core" / "organ73_chemlab.py").read_text(encoding="utf-8")
    assert '"other organs"' in orch_src and '"tok/s"' in orch_src and "turn_blackboard" in orch_src
    assert "recent_5turn_toks" in disp_src and "GROUNDING_NOTE" in disp_src
    for src in (orch_src, disp_src, bb_src, c73_src):
        assert "\u2014" not in src and "\u2013" not in src

    # 5. ProseClaimVerifier does not false-flag chained physics formulas like "4 x 1.241 / 1.7320508 = 2.866"
    from symbioteos.core.prose_claim_verifier import ProseClaimVerifier
    aud = ProseClaimVerifier.audit_prose("a = 4 \u00d7 1.241 / 1.7320508 = 2.866 A")
    assert aud["contradiction_count"] == 0, f"Unexpected false contradiction: {aud}"

    # 6. Crystallography prompts ("face-centered cubic", "3D model") must NEVER trigger human portrait/anatomy mode!
    from symbioteos.core.organ70_symbiote_sight import _is_human_anatomy_prompt
    from symbioteos.imagine_engine.router import analyze_and_route

    fcc_prompt = "Scientific 3D crystallographic rendering of a face-centered cubic (FCC) iron unit cell with 6 face centers"
    fcc_obs = "A 3D model of a face-centered cubic unit cell with metallic gray spheres connected by gold rods."
    assert _is_human_anatomy_prompt(fcc_prompt, fcc_obs) is False
    rt = analyze_and_route(
        prompt=fcc_prompt,
        mode="image",
        installed_packs={"flux2_klein_turbo", "z_image_turbo_hero"},
        has_neural_upscaler=True,
    )
    assert rt.has_human_cues is False
    assert rt.pack_id == "flux2_klein_turbo"


def test_v51_2_cross_turn_provenance_version_sync_and_small_store_memory(tmp_path: Path) -> None:
    import numpy as np

    from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT, DynamicOrganSchemaRouter
    from symbioteos.core.organ60_active_inquiry import Organ60ActiveInquiryEngine
    from symbioteos.core.organ73_chemlab import Organ73ChemLab
    from symbioteos.core.turn_blackboard import TypedTurnBlackboard
    from symbioteos.persistence_calibration import PersistenceCalibrationMixin

    # 1. Cross-turn receipt provenance cures false confession on Turn N+1 (e.g. Organ73 C6 QED=0.4181)
    chem = Organ73ChemLab(media_dir=tmp_path)
    c6 = chem.execute('{"action":"analyze","smiles":"C1#CC#CC#C1"}')
    assert c6["verifier_status"] == "EXACT_VERIFIED"
    assert c6["chem_result"]["formula"] == "C6"

    bb = TypedTurnBlackboard()
    bb.begin_turn(10)
    bb.ingest_organ_result(c6, hop=1)
    # On Turn 10 itself, format_session_provenance does not duplicate turn_slots
    assert bb.format_session_provenance() == ""
    # Visual enrichment requests clean text-free 3D renders
    enr = json.loads(str(bb.enrich_visual_payload(json.dumps({"mode": "image", "prompt": "C6 ring"}))))
    assert "clean text-free 3D render with zero embedded text labels" in enr["prompt"]

    # On Turn 11 ("did you invent this?"), turn_slots is cleared but session provenance carries Organ73's receipt!
    bb.begin_turn(11)
    assert bb.format_hop_context() == ""
    prov = bb.format_session_provenance(max_slots=3, max_turn_age=6)
    assert "[RECENT SESSION VERIFIED RECEIPTS" in prov
    assert "Organ73_ChemLab" in prov
    assert "T-1" in prov
    assert "C6" in prov
    assert str(c6["chem_result"]["qed"]) in prov
    assert "NEVER falsely confess fabrication" in prov

    # Stale turns past max_turn_age drop cleanly
    bb.begin_turn(25)
    assert bb.format_session_provenance(max_slots=3, max_turn_age=6) == ""

    # 2. Version sync across static prompt, guard, telemetry, and manifest (zero v40.0 drift)
    import symbioteos
    ver_mm = ".".join(symbioteos.__version__.split(".")[:2])
    toks = DynamicOrganSchemaRouter.estimate_tokens(CORE_STATIC_SYSTEM_PROMPT)
    assert 200 <= toks <= 800, f"Static prompt exceeded 800 tokens: {toks}"
    assert f"SymbioteOS v{ver_mm}" in CORE_STATIC_SYSTEM_PROMPT
    assert "RECENT SESSION VERIFIED RECEIPTS" in CORE_STATIC_SYSTEM_PROMPT
    disp_src = (REPO / "symbioteos" / "organ_dispatcher.py").read_text(encoding="utf-8")
    orch_src = (
        (REPO / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8")
        + "\n"
        + (REPO / "symbioteos" / "orchestrator_prompt.py").read_text(encoding="utf-8")
    )
    assert "GUARD v40.0" not in disp_src and "SymbioteOS v40.0" not in disp_src
    assert (f"GUARD v{ver_mm} LIVE" in disp_src or "GUARD v{SYMBIOTE_VERSION_SHORT} LIVE" in disp_src)
    assert (f"VERIFIED_SELF_MANIFEST_v{ver_mm}" in disp_src or "VERIFIED_SELF_MANIFEST_v{SYMBIOTE_VERSION_SHORT}" in disp_src)
    assert '"entire system"' in orch_src and '"did you invent"' in orch_src
    assert "format_session_provenance" in orch_src

    # 3. Provenance & whole-system follow-ups stay quiet (DIRECT_FLOW, no noisy FRAMING_ANCHOR)
    o60 = Organ60ActiveInquiryEngine()
    for p in (
        "did you invent this or was this something you got from training",
        "how did this happen the system is supposed to catch this",
        "analyze the entire system come up with an improvement plan and evolutionary plan",
    ):
        res = o60.analyze_turn(
            user_message=p,
            qwen_open_p=0.86,
            mamba_open_p=0.82,
            sheaf_energy=0.35,
            structural_novelty=0.68,
            register="ANALYTICAL",
        )
        assert res["action"] == "DIRECT_FLOW", f"Noisy Law 39 banner for {p!r}: {res['action']}"

    # 4. Small-store (< 3 memories) anisotropy guard stops unrelated Sleep cluster bleed at cos ~0.77
    class _DummyMem(PersistenceCalibrationMixin):
        def __init__(self) -> None:
            self.semantic_memories = []

    dm = _DummyMem()
    v_sleep = np.zeros(16, dtype=np.float32)
    v_sleep[0] = 1.0
    dm.semantic_memories.append({
        "text": "Sleep H_0 Cluster #4 (n=21, cohesion=0.8989): [GENERAL] What proof technique works best?",
        "tag": "sleep_h0_cluster",
        "domain": "GENERAL",
        "sha": "deadbeef1234",
        "emb": v_sleep.tolist(),
    })
    # Construct unrelated query vector with raw cosine = 0.78 (above 0.76 floor, 0 lexical overlap)
    v_q = np.zeros(16, dtype=np.float32)
    v_q[0] = 0.78
    v_q[1] = math.sqrt(1.0 - 0.78 ** 2)
    leaked = dm._recall_memories(v_q, top_k=2, min_cos=0.72, query_text="how did this happen the system is supposed to catch this")
    assert leaked == [], f"Single Sleep cluster leaked into unrelated turn: {leaked}"
    matched = dm._recall_memories(v_q, top_k=2, min_cos=0.72, query_text="which proof technique should I use?")
    assert len(matched) == 1 and matched[0]["sha"] == "deadbeef1234"



