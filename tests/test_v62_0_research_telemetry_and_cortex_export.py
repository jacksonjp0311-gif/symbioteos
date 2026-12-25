"""
SymbioteOS v62.0 Unit Tests: Organ 92 Research Telemetry Observatory, Blind-Spot
Curriculum, Dashboard SVG, and Proposal-Only CORTEX 4-Bit Sleep-Pack Exporter.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT, DynamicOrganSchemaRouter
from symbioteos.core.organ78_falsification_isomorphism import Organ78FalsificationIsomorphism
from symbioteos.core.organ92_research_telemetry import Organ92ResearchTelemetryHub


def test_organ92_telemetry_recording_dashboard_and_cortex_export(tmp_path: Path):
    o78 = Organ78FalsificationIsomorphism(store_path=tmp_path / "exclusions.json")
    o78.record_exclusion(
        domain="PHYSICS",
        organ_source="Organ95_AutonomousDiscoveryLoop",
        hypothesis="500V 1MHz 5mm 15N4+ Paul trap",
        reason="q=3.26 > 0.908",
        avoidance_rule="Keep V_RF <= 139 V at 1 MHz",
    )
    store = tmp_path / "telemetry_v62.jsonl"
    hub = Organ92ResearchTelemetryHub(store_path=store, media_dir=tmp_path, organ78_meta=o78)

    # Record a self-healed turn + a clean turn
    hub.record_turn_telemetry(
        prompt_domain="SCIENCE",
        receipts=[
            {"organ": "Organ87_VectorStudio", "verifier_status": "EXEC_FAIL"},
            {"organ": "Organ87_VectorStudio", "verifier_status": "EXACT_VERIFIED"},
            {"organ": "Organ89_InverseDesignLab", "verifier_status": "EXACT_VERIFIED"},
        ],
        claim_audit={"contradiction_count": 1, "contradictions": [{"kind": "UNEXECUTED_ORGAN_CLAIM"}]},
        peer_review={"findings_count": 0, "findings": []},
        sheaf_energy=0.18,
        wall_s=12.4,
        tok_s=34.5,
        epistemic_badge="VERIFIED",
        prompt_snippet="Invert Paul trap and render blueprint",
    )
    hub.record_turn_telemetry(
        prompt_domain="SCIENCE",
        receipts=[{"organ": "Organ90_NanoTechLab", "verifier_status": "EXACT_VERIFIED"}],
        claim_audit={"contradiction_count": 0, "contradictions": []},
        peer_review={"findings_count": 0, "findings": []},
        sheaf_energy=0.05,
        wall_s=8.2,
        tok_s=36.0,
        epistemic_badge="VERIFIED",
        prompt_snippet="Check (10,10) CNT chirality",
    )

    dash = hub.execute(json.dumps({"action": "dashboard"}))
    assert dash["verifier_status"] == "EXACT_VERIFIED"
    tr = dash["telemetry_result"]
    assert tr["total_turns_recorded"] == 2
    assert tr["self_heal_success_rate_pct"] == 100.0
    assert tr["organ_coverage_entropy_bits"] > 0.5
    assert tr["organ78_exclusions_count"] >= 1
    assert len(tr["blind_spot_curriculum"]) >= 1
    assert dash["visual"]["svg"].startswith("<svg ")

    # Proposal-only CORTEX sleep-pack export (never mutates weights!)
    exp = hub.execute(json.dumps({"action": "export_cortex_pack"}))
    assert exp["verifier_status"] == "EXACT_VERIFIED"
    er = exp["telemetry_result"]
    assert er["proposal_only"] is True
    assert er["weights_mutated"] is False
    assert er["sample_count"] >= 2
    assert er["written"] is True
    assert Path(er["output_path"]).is_file()

    # Unknown action rejected
    assert hub.execute(json.dumps({"action": "bogus_tel"}))["verifier_status"] == "EXEC_FAIL"


def test_v62_static_prompt_diet_ceiling():
    toks = DynamicOrganSchemaRouter.estimate_tokens(CORE_STATIC_SYSTEM_PROMPT)
    assert toks <= 800, f"CORE_STATIC_SYSTEM_PROMPT exceeded 800-token KV prefix cap: {toks}"
    assert "SymbioteOS v6" in CORE_STATIC_SYSTEM_PROMPT
