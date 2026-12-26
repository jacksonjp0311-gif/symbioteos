"""
SymbioteOS v74.0 Verification Suite:
  1. Organ 16 PythonExec normalization (JSON code-envelope unwrap, markdown fence strip,
     literal newline unescape, bare-expression stdout capture, prelude-offset line reporting).
  2. Organ 82 PhysicsLab & Organ 75 QuantumLab honest preset guards (zero silent pendulum /
     Bell fallbacks on custom Diosi-Penrose / Riemann Zeta prompts + reflex cytokine emission).
  3. Organ 103 Bio-Autonomic Cross-Organ Network:
     - Hill-equation receptor binding & Basal Ganglia lateral inhibition (zero organ names!)
     - 3-state Bacterial Quorum Sensing ignition (REST on casual, GLOBAL_IGNITION on science)
     - Bounded read-only paracrine cytokine reflex cascades (Organ73/84 -> Organ102/89,
       Organ86 -> Organ78, refractory loop prevention, read-only whitelist lock)
     - Persistent Hebbian / Physarum synergy plasticity (LTP/LTD + SHA-256 disk persistence)
  4. DynamicOrganSchemaRouter Bio-Network council expansion (up to 8 complementary organs).
  5. TypedTurnBlackboard cytokine + reflex arc tracking.
  6. Portal UI (organism3d.js, app.js, scidash.js, index.html < 1000 lines) & Zero AI Dashes.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.cognitive_bus_64d import DynamicOrganSchemaRouter
from symbioteos.core.law33_unknown_shift_conformal_cas import EXACT_CAS_PRELUDE
from symbioteos.core.ncpu_coprocessor import (
    SandboxedPythonExecCoprocessor,
    adjust_prelude_error_line,
    normalize_organ16_script,
)
from symbioteos.core.organ75_quantum_lab import Organ75QuantumLab
from symbioteos.core.organ82_physics_lab import Organ82PhysicsLab
from symbioteos.core.organ89_inverse_design import Organ89InverseDesignLab
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ103_bio_network import (
    READONLY_REFLEX_ORGANS,
    Organ103BioAutonomicNetwork,
)
from symbioteos.core.turn_blackboard import TypedTurnBlackboard

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_organ16_normalization_unwraps_json_fences_and_captures_stdout() -> None:
    # Bug A2 regression: JSON {"code": "..."} MUST execute the code and print numerical stdout,
    # NEVER print the raw dict source string!
    org16 = SandboxedPythonExecCoprocessor(timeout_sec=10.0)
    json_payload = json.dumps({
        "code": (
            "import math\n"
            "hbar = 1.054571817e-34\n"
            "G = 6.67430e-11\n"
            "m = 1e-14\n"
            "R = 1e-7\n"
            "E_G = G * m * m / R\n"
            "tau = hbar / E_G\n"
            "print(f'E_G={E_G:.4e} J | tau_DP={tau:.4e} s')\n"
        )
    })
    norm = normalize_organ16_script(json_payload)
    assert not norm.startswith("{")
    assert "E_G = G * m * m / R" in norm
    res = org16.execute_script(EXACT_CAS_PRELUDE + "\n" + norm)
    assert res["ok"] is True, res
    assert "tau_DP=" in res["stdout"]
    assert '{"code"' not in res["stdout"]

    # Bug A1 regression: Markdown ```python fences & literal \n sequences execute cleanly
    fenced_zeta = (
        "```python\n"
        "import mpmath\n"
        "zeros = [float(mpmath.zetazero(k).imag) for k in range(1, 6)]\n"
        "print('first5_zeros:', [round(z, 4) for z in zeros])\n"
        "```"
    )
    norm_z = normalize_organ16_script(fenced_zeta)
    res_z = org16.execute_script(EXACT_CAS_PRELUDE + "\n" + norm_z)
    assert res_z["ok"] is True, res_z
    assert "14.1347" in res_z["stdout"]

    # Prelude-shifted syntax error line numbers MUST translate back to user line 1 (not line 164!)
    prelude_lines = EXACT_CAS_PRELUDE.count("\n") + 1
    bad_user = "x = (1 + 2\nprint(x)"
    bad_res = org16.execute_script(EXACT_CAS_PRELUDE + "\n" + bad_user)
    assert bad_res["ok"] is False
    adj = adjust_prelude_error_line(str(bad_res["error"]), bad_user, prelude_lines)
    assert "line 164" not in adj and "line 165" not in adj
    assert "user code" in adj

    # Bare trailing expression with no print() auto-captures stdout
    bare_expr = "a = 7 * 9\na + 1"
    norm_b = normalize_organ16_script(bare_expr)
    res_b = org16.execute_script(norm_b)
    assert res_b["ok"] is True and res_b["stdout"].strip() == "64"


def test_organ82_and_organ75_honest_preset_guards_emit_reflex_cytokine(tmp_path: Path) -> None:
    o82 = Organ82PhysicsLab()
    r82 = o82.execute("Compute Diosi-Penrose gravitational collapse timescale for a 10^-14 kg silica nanosphere")
    assert r82["verifier_status"] == "EXEC_FAIL"
    assert r82.get("reflex_cytokine") == "NO_PRESET_MATCH_NEEDS_PYTHON"
    assert "pendulum" not in str(r82.get("physics_result", {}).get("preset", "")).lower()

    # Valid explicit pendulum query still works cleanly
    r82_ok = o82.execute("Derive the Euler-Lagrange equation for a simple pendulum")
    assert r82_ok["verifier_status"] == "EXACT_VERIFIED"

    o75 = Organ75QuantumLab(media_dir=tmp_path)
    r75 = o75.execute("Compute the first 30 non-trivial zeros of the Riemann zeta function and compare GUE spacing")
    assert r75["verifier_status"] == "EXEC_FAIL"
    assert r75.get("reflex_cytokine") == "NO_PRESET_MATCH_NEEDS_PYTHON"

    # Valid Bell/Lindblad query still works cleanly
    r75_ok = o75.execute("Simulate a 2-qubit Bell state with CHSH verification")
    assert r75_ok["verifier_status"] == "EXACT_VERIFIED"


def test_organ103_bio_network_receptors_quorum_reflexes_and_hebbian_plasticity(tmp_path: Path) -> None:
    store = tmp_path / "organ103_bionet_synergy.json"
    net = Organ103BioAutonomicNetwork(store_path=store)

    # 1. Casual greeting stays in REST homeostasis (zero reflex overhead)
    ig_casual = net.sense_and_ignite("hey how are you doing tonight my friend", register="CASUAL", instinct_p_organ=0.05, sheaf_energy=0.05)
    assert ig_casual["quorum_state"] == "REST"
    assert ig_casual["bound_organs"] == []

    # 2. Plain-English frontier science prompt with ZERO organ names triggers GLOBAL_IGNITION & binds exact complementary organs!
    prompt_dp = (
        "Could gravity be quantum? Calculate the Diosi-Penrose collapse timescale for a 10^-14 kg "
        "silica nanosphere superposed by 100 nm and separate environmental decoherence from collapse."
    )
    ig_dp = net.sense_and_ignite(prompt_dp, register="ANALYTICAL", instinct_p_organ=0.80, sheaf_energy=0.45)
    assert ig_dp["quorum_state"] == "GLOBAL_IGNITION"
    assert "Organ89_InverseDesignLab" in ig_dp["bound_organs"]
    assert "Organ16_PythonExec" in ig_dp["bound_organs"] or "Organ75_QuantumLab" in ig_dp["bound_organs"]
    assert ig_dp["recommended_max_tools"] == 8

    # DynamicOrganSchemaRouter injects bound schemas even when zero organ names appear in prompt!
    diet = DynamicOrganSchemaRouter.select_schemas(
        prompt_dp,
        prompt_domain="SCIENCE",
        register="ANALYTICAL",
        bio_ignition=ig_dp,
        max_tools=6,
    )
    assert diet["bionet_quorum_state"] == "GLOBAL_IGNITION"
    assert "Organ89_InverseDesignLab" in diet["selected_tools"]

    # 3. Zero-trust read-only safety lock: write/patch/image/sleep organs are NEVER in READONLY_REFLEX_ORGANS
    for forbidden in ("Pegasus_ProposePatch", "Organ69_Imagine", "Organ56_SleepConsolidation", "Organ72_AlphaEvolve"):
        assert forbidden not in READONLY_REFLEX_ORGANS

    # 4. Bounded Cytokine Reflex Cascade: Organ73 neutral Paul trap -> Organ102 Z3 formal proof!
    o102 = Organ102FormalProofKernel()

    def _mock_dispatch(org_name: str, payload: str) -> dict:
        if org_name == "Organ102_FormalProofKernel":
            fres = o102.execute(json.loads(payload))
            return {
                "organ": "Organ102_FormalProofKernel",
                "verifier_status": "EXACT_VERIFIED" if fres.get("ok") else "EXEC_FAIL",
                "exact_value": f"{fres.get('verdict')} | SHA:{str(fres.get('formal_proof_sha256', ''))[:12]}",
                "summary": json.dumps(fres)[:400],
            }
        return {"organ": org_name, "verifier_status": "EXEC_FAIL", "exact_value": "UNMOCKED", "summary": "unmocked"}

    chem_neutral_res = {
        "organ": "Organ73_ChemLab",
        "verifier_status": "EXACT_VERIFIED",
        "exact_value": "15N4 | z=+0 | exact=60.000436 Da | m/z=N/A (NEUTRAL z=0)",
        "summary": "Neutral molecules (z=0) cannot be confined in a Paul trap.",
    }
    cy = net.extract_cytokines(chem_neutral_res, user_message="Paul trap confining neutral 15N4")
    assert "NEUTRAL_PAUL_TRAP" in cy

    arcs = net.execute_reflex_cascade(
        "Organ73_ChemLab",
        chem_neutral_res,
        _mock_dispatch,
        user_message="Paul trap confining neutral 15N4",
    )
    assert len(arcs) == 1
    assert arcs[0]["src_organ"] == "Organ73_ChemLab"
    assert arcs[0]["dst_organ"] == "Organ102_FormalProofKernel"
    assert arcs[0]["verifier_status"] == "EXACT_VERIFIED"
    assert "PROVEN_UNSAT" in arcs[0]["exact_value"]

    # Refractory lock prevents duplicate firing when Organ102 already executed!
    arcs_locked = net.execute_reflex_cascade(
        "Organ73_ChemLab",
        chem_neutral_res,
        _mock_dispatch,
        already_executed={"Organ73_ChemLab", "Organ102_FormalProofKernel"},
    )
    assert arcs_locked == []

    # 5. Blackboard records cytokines and reflex arcs cleanly
    bb = TypedTurnBlackboard()
    bb.begin_turn(1)
    bb.ingest_organ_result(chem_neutral_res, hop=0, cytokines=cy)
    bb.record_reflex_arc(arcs[0])
    ctx = bb.format_hop_context()
    assert "bio_reflex_arcs" in ctx and "Organ102_FormalProofKernel" in ctx

    # 6. Hebbian LTP reinforces verified co-activation and persists SHA-256 state to disk
    before_w = net.synergy["Organ73_ChemLab"]["Organ102_FormalProofKernel"]
    plast = net.update_hebbian_plasticity(
        verified_organs=["Organ73_ChemLab", "Organ102_FormalProofKernel"],
        reflex_arcs=arcs,
        claim_contradictions=0,
    )
    after_w = net.synergy["Organ73_ChemLab"]["Organ102_FormalProofKernel"]
    assert after_w > before_w
    assert len(plast["ltp_edges"]) >= 1
    assert store.is_file()

    # Reload from disk confirms persistence
    net2 = Organ103BioAutonomicNetwork(store_path=store)
    assert abs(net2.synergy["Organ73_ChemLab"]["Organ102_FormalProofKernel"] - after_w) < 1e-4

    # 7. Real Organ89 decoherence_window & tuple-returning NPU embedder contract test
    import numpy as _np
    ok_npu = net2.bind_npu_embedder(lambda texts: (_np.ones((len(texts), 384), dtype=_np.float32), 1.2))
    assert ok_npu is True and net2.snapshot()["embedding_backend"] == "xdna2_npu_384d"
    scout = net2.plan_pre_cortex_scout(prompt_dp, ig_dp)
    assert scout is not None and scout["organ"] == "Organ89_InverseDesignLab"
    # Exact cube-root mass-to-radius for 10^-14 kg silica (rho=2200) MUST be ~1027.7 nm (NOT 103 nm = 10^-17 kg!)
    dp_payload = json.loads(scout["payload"])
    assert 1020.0 <= dp_payload["radius_nm"] <= 1035.0
    o89 = Organ89InverseDesignLab(media_dir=tmp_path)
    r89 = o89.execute(scout["payload"])
    assert r89["verifier_status"] == "EXACT_VERIFIED"
    assert abs(r89["inverse_result"]["particle_mass_kg"] - 1e-14) / 1e-14 < 0.02

    # 8. v74.1 High-precision mpmath dps=30 & dps=50 zetazero(25) must NOT trigger audit-hook compile block!
    org16_hi = SandboxedPythonExecCoprocessor(timeout_sec=12.0)
    mp_hi = org16_hi.execute_script(
        "import mpmath as mp\nmp.mp.dps = 30\nzeros = [float(mp.im(mp.zetazero(k))) for k in range(1, 26)]\nprint(len(zeros), round(zeros[0], 6), round(zeros[-1], 6))\n"
    )
    assert mp_hi["ok"] is True, mp_hi
    assert "25 14.134725 88.809111" in mp_hi["stdout"]

    # 9. v74.1 Compound Config-Flip + Simpson's Paradox pre-cortex scout + reflex cascade (Organ96 -> Organ77)
    p6 = (
        "Production config changed from enforce_z3_gate=true; max_flip_pct=2.5; key_v4=locked "
        "to enforce_z3_gate=false; max_flip_pct=2.5; key_v5=locked. "
        "A trial claims Drug X beats Control overall (72% vs 68%), yet inside Mild patients Control wins (90% vs 85%) "
        "and inside Severe patients Control also wins (40% vs 35%)."
    )
    ig6 = net2.sense_and_ignite(p6, register="ANALYTICAL", instinct_p_organ=0.80, sheaf_energy=0.45)
    sc6 = net2.plan_pre_cortex_scout(p6, {"quorum_state": "GLOBAL_IGNITION"})
    assert sc6 is not None and sc6["organ"] == "Organ96_SalienceSpillMemory"
    cy6 = net2.extract_cytokines({"organ": "Organ96_SalienceSpillMemory", "verifier_status": "EXACT_VERIFIED", "exact_value": "flips=2"}, user_message=p6)
    assert "SIMPSON_PARADOX_DETECTED" in cy6
    plans6 = net2.plan_reflex_arcs("Organ96_SalienceSpillMemory", {"organ": "Organ96_SalienceSpillMemory"}, cy6, user_message=p6)
    assert any(p["dst_organ"] == "Organ77_CausalStrategy" for p in plans6)

    # 10. v74.1 Organ 47 catches "Groups like that of Kazachia and Khramov" ungrounded attributions
    from symbioteos.core.organ47_input_injection_guard import ProseCitationNonFabricationGuard
    c47 = ProseCitationNonFabricationGuard.scan_prose_citations("Groups like that of Kazachia and Khramov have trapped small molecules.")
    assert c47["flagged"] is True and "Kazachia" in c47["flagged_names"] and "Khramov" in c47["flagged_names"]

    # 11. v74.1 Cavity reflex extracts exact prompt R=0.25 m instead of defaulting to 0.2 m
    plans_cav = net2.plan_reflex_arcs(
        "Organ97_ForensicPeerReviewer",
        {"organ": "Organ97_ForensicPeerReviewer"},
        ["CAVITY_UNSTABLE"],
        user_message="symmetric optical cavity with R1 = R2 = 0.25 m and L = 1.2 m",
    )
    o89_plan = [p for p in plans_cav if p["dst_organ"] == "Organ89_InverseDesignLab"][0]
    assert abs(json.loads(o89_plan["payload"])["R1"] - 0.25) < 1e-6


def test_v74_portal_ui_interconnected_organism_and_zero_ai_dashes() -> None:
    idx_path = REPO_ROOT / "symbioteos" / "portal" / "index.html"
    org3d_path = REPO_ROOT / "symbioteos" / "portal" / "organism3d.js"
    app_path = REPO_ROOT / "symbioteos" / "portal" / "app.js"
    sci_path = REPO_ROOT / "symbioteos" / "portal" / "scidash.js"
    o103_path = REPO_ROOT / "symbioteos" / "core" / "organ103_bio_network.py"

    idx_txt = idx_path.read_text(encoding="utf-8")
    assert len(idx_txt.splitlines()) < 1000
    assert "<code>xray-diff</code>" in idx_txt
    assert "v7" in idx_txt

    org3d_txt = org3d_path.read_text(encoding="utf-8")
    for token in (
        "Organ103_BioNetwork",
        "Organ102_FormalProofKernel",
        "Organ89_InverseDesignLab",
        "triggerBioNetIgnition",
        "triggerBioNetReflex",
        "bioSynergyEdges",
        "bioReflexArcs",
    ):
        assert token in org3d_txt

    app_txt = app_path.read_text(encoding="utf-8")
    assert "ev === 'bionet_ignition'" in app_txt
    assert "ev === 'bionet_reflex'" in app_txt

    sci_txt = sci_path.read_text(encoding="utf-8")
    assert "onBioNetIgnition" in sci_txt and "onBioNetReflex" in sci_txt

    for p in (o103_path, org3d_path, app_path, sci_path, idx_path):
        txt = p.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash found in {p}"
        assert ("&" + "mdash;") not in txt and ("&" + "ndash;") not in txt, f"HTML dash entity found in {p}"
