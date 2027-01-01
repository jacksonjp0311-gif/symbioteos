"""
SymbioteOS v76.0 Verification Suite: The Self-Crystallizing Metaplastic Organism
================================================================================
Pure CPU verification (0.0 MB GPU VRAM, zero base-weight mutation, zero AI dashes):
  1. Pillar 1: Discounted Blind-Spot Mastery Graduation (Organ 92 -> Organ 104)
     + Z3 formal proof `blind_spot_relapse_safety` (PROVEN_UNSAT).
  2. Pillar 2: BCM Metaplastic Sliding Quorum Threshold (`theta_M in [0.58, 0.84]`),
     true 3-regime REST / LOCAL_REFLEX / GLOBAL_IGNITION economy, saturation damping,
     + Z3 formal proof `bcm_metaplastic_bounds` (PROVEN_UNSAT).
  3. Pillar 3: Organ 105 Procedural Motif Crystallizer (`organ105_motif_crystallizer.py`)
     read-only triad mining, zero-trust unsafe-organ rejection, deterministic replay seal,
     zero-prompt Organ 103 matching, and Organ 92 proposal-only sleep-pack export.
  4. Pillar 4: Organ 64 Per-Head Strict Temporal AUROC Promotion Gate, exact Bayes
     log-odds prior correction, and isolated zero-leakage canary calibration.
  5. Pillar 5: Organ 66 reboot persistence (`organ66_critic_runtime.json`), portal UI
     wiring (`O105 Motif`, `Mine Motifs`, `Verify Z3 (3)`), and strictly zero AI dashes.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

import numpy as np

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.organ64_activation_probe import FEATURE_DIM, HEAD_NAMES, Organ64ActivationRelationalProbe
from symbioteos.core.organ66_closed_loop_critic import Organ66ClosedLoopCritic
from symbioteos.core.organ92_research_telemetry import Organ92ResearchTelemetryHub
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ103_bio_network import Organ103BioAutonomicNetwork
from symbioteos.core.organ104_cybernetic_spine import Organ104CyberneticControlSpine
from symbioteos.core.organ105_motif_crystallizer import Organ105ProceduralMotifCrystallizer

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_pillar1_z3_relapse_and_bcm_formal_theorems() -> None:
    o102 = Organ102FormalProofKernel()

    r_rel = o102.prove_physics_domain("blind_spot_relapse_safety")
    assert r_rel["ok"] is True
    assert r_rel["verdict"] == "PROVEN_UNSAT"
    assert len(str(r_rel.get("formal_proof_sha256", ""))) == 64

    r_rel_act = o102.execute({"action": "prove_blind_spot_relapse_safety"})
    assert r_rel_act["ok"] is True and r_rel_act["verdict"] == "PROVEN_UNSAT"

    r_bcm = o102.prove_physics_domain("bcm_metaplastic_bounds")
    assert r_bcm["ok"] is True
    assert r_bcm["verdict"] == "PROVEN_UNSAT"
    assert len(str(r_bcm.get("formal_proof_sha256", ""))) == 64

    r_bcm_act = o102.execute({"action": "prove_bcm_metaplastic_bounds"})
    assert r_bcm_act["ok"] is True and r_bcm_act["verdict"] == "PROVEN_UNSAT"


def test_pillar1_discounted_blind_spot_mastery_and_instant_relapse(tmp_path: Path) -> None:
    hub = Organ92ResearchTelemetryHub(store_path=tmp_path / "organ92_v76.jsonl")
    spine = Organ104CyberneticControlSpine(store_path=tmp_path / "organ104_v76.json")

    # 1. Three consecutive modular arithmetic slips -> ACTIVE_HIGH
    for i in range(3):
        hub.record_turn_telemetry(
            prompt_domain="MATH_EXACT",
            claim_audit={"contradiction_count": 1, "contradictions": [{"kind": "MODULAR_ARITHMETIC"}]},
            prompt_snippet=f"slip turn {i}",
        )
    st_high = hub.status_snapshot()
    bs_high = {b["target"]: b for b in st_high["blind_spot_curriculum"]}
    assert bs_high["MODULAR_ARITHMETIC"]["mastery_state"] == "ACTIVE_HIGH"
    assert bs_high["MODULAR_ARITHMETIC"]["all_time_incidents"] == 3
    assert bs_high["MODULAR_ARITHMETIC"]["effective_pressure"] >= 1.80

    reg_active = spine.pre_turn_regulate(
        "Compute exact modular remainder of 3^12 mod 19",
        domain="MATH_EXACT",
        blind_spot_curriculum=st_high["blind_spot_curriculum"],
    )
    assert any(s["target"] == "MODULAR_ARITHMETIC" for s in reg_active["active_shields"])
    assert reg_active["effective_kd"] < reg_active["pid_kd"]

    # 2. Twenty-five clean turns -> decays smoothly to MASTERED while preserving permanent history!
    for i in range(25):
        hub.record_turn_telemetry(
            prompt_domain="MATH_EXACT",
            claim_audit={"contradiction_count": 0, "contradictions": []},
            prompt_snippet=f"clean turn {i}",
        )
    st_mast = hub.status_snapshot()
    bs_mast = {b["target"]: b for b in st_mast["blind_spot_curriculum"]}
    assert bs_mast["MODULAR_ARITHMETIC"]["mastery_state"] == "MASTERED"
    assert bs_mast["MODULAR_ARITHMETIC"]["all_time_incidents"] == 3
    assert bs_mast["MODULAR_ARITHMETIC"]["clean_streak"] >= 25
    assert bs_mast["MODULAR_ARITHMETIC"]["effective_pressure"] < 0.25
    assert st_mast["blind_spot_mastery_summary"]["MASTERED"] >= 1

    # Organ 104 stands down MASTERED targets (zero shield over-firing!)
    reg_mast = spine.pre_turn_regulate(
        "Compute exact modular remainder of 3^12 mod 19",
        domain="MATH_EXACT",
        blind_spot_curriculum=st_mast["blind_spot_curriculum"],
    )
    assert reg_mast["active_shields"] == []
    assert "MODULAR_ARITHMETIC" in reg_mast["mastered_targets"]
    assert reg_mast["effective_kd"] == reg_mast["pid_kd"]

    # 3. Single +1 relapse IMMEDIATELY snaps back to ACTIVE_MEDIUM (E_next >= 1.0) and re-arms Organ 104!
    hub.record_turn_telemetry(
        prompt_domain="MATH_EXACT",
        claim_audit={"contradiction_count": 1, "contradictions": [{"kind": "MODULAR_ARITHMETIC"}]},
        prompt_snippet="relapse turn",
    )
    st_rel = hub.status_snapshot()
    bs_rel = {b["target"]: b for b in st_rel["blind_spot_curriculum"]}
    assert bs_rel["MODULAR_ARITHMETIC"]["mastery_state"] == "ACTIVE_MEDIUM"
    assert bs_rel["MODULAR_ARITHMETIC"]["effective_pressure"] >= 1.0
    assert bs_rel["MODULAR_ARITHMETIC"]["clean_streak"] == 0

    reg_rel = spine.pre_turn_regulate(
        "Compute exact modular remainder of 3^12 mod 19",
        domain="MATH_EXACT",
        blind_spot_curriculum=st_rel["blind_spot_curriculum"],
    )
    assert any(s["target"] == "MODULAR_ARITHMETIC" for s in reg_rel["active_shields"])
    assert reg_rel["effective_kd"] < reg_rel["pid_kd"]


def test_pillar2_bcm_sliding_quorum_three_regimes_and_saturation_damping(tmp_path: Path) -> None:
    p103 = tmp_path / "organ103_bcm.json"
    bionet = Organ103BioAutonomicNetwork(store_path=p103)

    # 1. Casual greeting -> REST
    ig_rest = bionet.sense_and_ignite("hey buddy how is your night going", register="CASUAL")
    assert ig_rest["quorum_state"] == "REST"

    # 2. Single-domain focused chemistry lookup -> LOCAL_REFLEX (cures 18 Global / 0 Local skew!)
    ig_local = bionet.sense_and_ignite(
        "Calculate the exact molecular weight and SMILES formula of aspirin CC(=O)Oc1ccccc1C(=O)O",
        register="ANALYTICAL",
    )
    assert ig_local["quorum_state"] == "LOCAL_REFLEX"
    assert ig_local["recommended_max_tools"] == 4

    # 3. Multi-cluster forensic + formal proof + optical cavity audit -> GLOBAL_IGNITION
    ig_glob = bionet.sense_and_ignite(
        "Audit leaked preprint claiming neutral 13C2 Paul trap confinement, optical cavity R=0.25m L=1.2m, "
        "and formally prove via Z3 SMT that 3^12 mod 19 = 7 is false while inverse designing RF voltage.",
        register="ANALYTICAL",
        sheaf_energy=0.82,
    )
    assert ig_glob["quorum_state"] == "GLOBAL_IGNITION"
    assert ig_glob["recommended_max_tools"] == 8

    # 4. BCM sliding threshold stays strictly inside [0.58, 0.84] and persists across reload
    for _ in range(15):
        bionet.sense_and_ignite(
            "Audit leaked preprint with neutral 13C2 Paul trap, Z3 proof, and inverse optical cavity design",
            register="ANALYTICAL",
            sheaf_energy=0.90,
        )
    assert bionet.BCM_THETA_MIN <= bionet.bcm_theta_m <= bionet.BCM_THETA_MAX
    assert bionet.bcm_theta_m > 0.66  # Slid upward under sustained global ignition load

    theta_saved = bionet.bcm_theta_m
    bionet_reloaded = Organ103BioAutonomicNetwork(store_path=p103)
    assert abs(bionet_reloaded.bcm_theta_m - theta_saved) < 1e-4

    # 5. BCM metaplastic saturation damping slows LTP delta above 0.70 compared to fresh edges
    bionet.synergy.setdefault("Organ73_ChemLab", {})["Organ84_OpticsPhotonics"] = 0.30
    bionet.update_hebbian_plasticity(
        verified_organs=["Organ73_ChemLab", "Organ84_OpticsPhotonics"],
        claim_contradictions=0,
    )
    delta_fresh = bionet.synergy["Organ73_ChemLab"]["Organ84_OpticsPhotonics"] - 0.30

    bionet.synergy.setdefault("Organ97_ForensicPeerReviewer", {})["Organ102_FormalProofKernel"] = 0.80
    bionet.update_hebbian_plasticity(
        verified_organs=["Organ97_ForensicPeerReviewer", "Organ102_FormalProofKernel"],
        claim_contradictions=0,
    )
    delta_high = bionet.synergy["Organ97_ForensicPeerReviewer"]["Organ102_FormalProofKernel"] - 0.80
    assert delta_fresh > 0.03 and delta_high > 0.0
    assert delta_high < delta_fresh * 0.25


def test_pillar3_organ105_triad_crystallization_readonly_lock_and_matching(tmp_path: Path) -> None:
    vault_p = tmp_path / "organ56_procedural_circuits.json"
    o105 = Organ105ProceduralMotifCrystallizer(store_path=vault_p)

    # Real emergent W_syn topology + deliberate unsafe write/media organ injection attempt
    syn = {
        "Organ97_ForensicPeerReviewer": {
            "Organ102_FormalProofKernel": 0.74,
            "Organ89_InverseDesignLab": 0.65,
            "Organ49_SelfPatcher": 0.95,  # MUST be blocked!
        },
        "Organ102_FormalProofKernel": {
            "Organ89_InverseDesignLab": 0.52,
            "Organ69_Imagine": 0.92,  # MUST be blocked!
        },
        "Organ89_InverseDesignLab": {
            "Organ102_FormalProofKernel": 0.48,
        },
    }

    # First verify replay rejection gate works
    res_rej = o105.crystallize_and_verify(syn, replay_fn=lambda orgs: (False, "forced_fail"))
    assert res_rej["promoted_count"] == 0
    assert res_rej["rejected_replay"] >= 1
    assert res_rej["rejected_unsafe"] >= 2

    # Now verify clean deterministic replay promotion + SHA-256 vault persistence
    res_ok = o105.crystallize_and_verify(syn, replay_fn=lambda orgs: (True, "replay_ok"))
    assert res_ok["ok"] is True
    assert res_ok["promoted_count"] >= 1
    assert res_ok["rejected_unsafe"] >= 2
    triads = [c for c in res_ok["circuits"] if c["topology"] == "TRIAD_BIDIRECTIONAL"]
    assert len(triads) == 1
    tri = triads[0]
    assert set(tri["organs"]) == {
        "Organ97_ForensicPeerReviewer",
        "Organ102_FormalProofKernel",
        "Organ89_InverseDesignLab",
    }
    assert all("Organ49_SelfPatcher" not in c["organs"] and "Organ69_Imagine" not in c["organs"] for c in o105.circuits)
    assert vault_p.is_file()

    # Reload from disk and verify zero-prompt matching through Organ 103
    o105_reloaded = Organ105ProceduralMotifCrystallizer(store_path=vault_p)
    assert len(o105_reloaded.circuits) == len(o105.circuits)

    bionet = Organ103BioAutonomicNetwork(store_path=tmp_path / "organ103_m.json")
    ig = bionet.sense_and_ignite(
        "Audit leaked physics preprint with neutral 13C2 Paul trap and prove the impossibility mathematically",
        crystallized_motifs=o105_reloaded.circuits,
        sheaf_energy=0.80,
    )
    assert len(ig["matched_motifs"]) >= 1
    brief = bionet.format_prompt_briefing(ig)
    assert "Crystallized Circuit:" in brief

    # Verify Organ 92 exports crystallized motifs strictly as proposal_only (zero weight mutations!)
    hub = Organ92ResearchTelemetryHub(store_path=tmp_path / "o92_mot.jsonl")
    exp = hub.export_cortex_sleep_pack(
        out_path=tmp_path / "sleep_proposal.jsonl",
        crystallized_motifs=o105_reloaded.circuits,
    )
    assert exp["ok"] is True
    assert exp["proposal_only"] is True
    assert exp["weights_mutated"] is False
    assert exp["sample_count"] >= 1
    assert "ORGAN105_CRYSTALLIZED_MOTIF" in (tmp_path / "sleep_proposal.jsonl").read_text(encoding="utf-8")


def test_pillar4_organ64_per_head_temporal_gate_bayes_prior_and_isolated_canaries(tmp_path: Path) -> None:
    # 1. Exact Bayes log-odds prior correction preserves strict monotonicity while calibrating base rate
    p_lo = Organ64ActivationRelationalProbe.bayes_prior_correct(0.30, pi_train=0.50, pi_live=0.02)
    p_hi = Organ64ActivationRelationalProbe.bayes_prior_correct(0.85, pi_train=0.50, pi_live=0.02)
    assert 0.0 < p_lo < p_hi < 0.85
    p_id = Organ64ActivationRelationalProbe.bayes_prior_correct(0.42, pi_train=0.20, pi_live=0.20)
    assert abs(p_id - 0.42) < 1e-6

    # 2. Construct realistic chronological history:
    #    - Head 1 (`compute_or_logic_slip`) has clear separable positives in both train and test (>= 5 test pos, AUROC >= 0.72)
    #    - Head 2 (`citation_or_bias_bluff`) has sparse positives (1 total -> test_pos < 5)
    probe = Organ64ActivationRelationalProbe(state_path=tmp_path / "organ64_v76.json", cold_start_min_n=40)
    rng = np.random.default_rng(7602)
    for t in range(80):
        x = rng.normal(0.0, 0.15, size=FEATURE_DIM)
        is_math_slip = (t % 3 == 0)
        if is_math_slip:
            x[41] = 1.25
            x[48] = 0.20
        else:
            x[41] = -0.50
            x[48] = 0.95
        x = np.clip(x, -1.5, 2.0)
        labels = {h: 0 for h in HEAD_NAMES}
        labels["compute_or_logic_slip"] = 1 if is_math_slip else 0
        if t == 10:
            labels["citation_or_bias_bluff"] = 1
        probe.record_turn_outcome(x, labels)

    gates = probe.refresh_per_head_gates()
    assert gates["compute_or_logic_slip"]["mode"] == "LIVE_PRE_ARM"
    assert gates["compute_or_logic_slip"]["unlocked"] is True
    assert float(gates["compute_or_logic_slip"]["auroc"]) >= 0.72

    assert gates["citation_or_bias_bluff"]["mode"] == "SHADOW_CALIBRATING"
    assert gates["citation_or_bias_bluff"]["unlocked"] is False

    # 3. Offline canary calibration MUST NOT add synthetic rows into live chronological `self.history`!
    hist_len_before = len(probe.history)
    cal_r = probe.calibrate_sparse_heads_from_canaries()
    assert cal_r["ok"] is True
    assert len(probe.history) == hist_len_before
    assert "citation_or_bias_bluff" in probe.head_prior_shift
    assert "self_arch_or_identity_drift" in probe.head_prior_shift


def test_pillar5_organ66_reboot_persistence_and_v76_ui_zero_ai_dashes(tmp_path: Path) -> None:
    obs_path = tmp_path / "organ66_obs.json"
    c1 = Organ66ClosedLoopCritic(state_path=obs_path)
    for i in range(3):
        pre = c1.evaluate_pre_turn(
            user_message=f"Verify exact optical cavity stability {i}",
            qwen_open_p=0.82,
            mamba_open_p=0.79,
            sheaf_energy=0.14,
            sheaf_verdict="COHERENT",
            ssm_shift=0.05,
            h16_geodesic=0.12,
            law26_margin=0.65,
            o64_pred=None,
            o64_invariants=None,
            npu_screen=None,
        )
        c1.critique_and_seal_turn(
            user_message=f"Verify exact optical cavity stability {i}",
            draft_reply="The symmetric cavity satisfies 0 <= g1*g2 <= 1.",
            pre_state=pre,
            cal_p=0.90,
            any_organ_fired=True,
            claim_contradictions=0,
            npu_witness_alert=False,
            turn_sha=f"sha_{i}",
        )

    runtime_file = tmp_path / "organ66_critic_runtime.json"
    assert runtime_file.is_file()
    w_saved = c1.surprise_loop.W.copy()
    cal_saved = list(c1.meta_router.cal_scores)

    # Fresh instance simulates full SymbioteOS daemon reboot!
    c2 = Organ66ClosedLoopCritic(state_path=obs_path)
    assert c2.turns_evaluated == 3
    assert c2.surprise_loop.n_updates == c1.surprise_loop.n_updates
    assert len(c2.meta_router.cal_scores) == len(cal_saved)
    assert np.allclose(c2.surprise_loop.W, w_saved, atol=1e-5)

    # Verify v76.0 portal UI wiring & strictly zero AI dashes across all v76.0 touched files
    files = [
        REPO_ROOT / "symbioteos" / "core" / "organ105_motif_crystallizer.py",
        REPO_ROOT / "symbioteos" / "core" / "organ102_formal_proof_kernel.py",
        REPO_ROOT / "symbioteos" / "core" / "organ103_bio_network.py",
        REPO_ROOT / "symbioteos" / "core" / "organ104_cybernetic_spine.py",
        REPO_ROOT / "symbioteos" / "core" / "organ92_research_telemetry.py",
        REPO_ROOT / "symbioteos" / "core" / "organ64_activation_probe.py",
        REPO_ROOT / "symbioteos" / "core" / "organ66_closed_loop_critic.py",
        REPO_ROOT / "symbioteos" / "core" / "scidash_prefs.py",
        REPO_ROOT / "symbioteos" / "portal" / "organism3d.js",
        REPO_ROOT / "symbioteos" / "portal" / "scidash.js",
        REPO_ROOT / "symbioteos" / "portal" / "index.html",
        REPO_ROOT / "symbioteos" / "http_routes.py",
        REPO_ROOT / "symbioteos" / "chat_orchestrator.py",
        REPO_ROOT / "symbioteos" / "server.py",
    ]
    org3d_txt = (REPO_ROOT / "symbioteos" / "portal" / "organism3d.js").read_text(encoding="utf-8")
    sci_txt = (REPO_ROOT / "symbioteos" / "portal" / "scidash.js").read_text(encoding="utf-8")
    idx_txt = (REPO_ROOT / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8")

    assert "Organ105_MotifCrystallizer" in org3d_txt and "crystallizedMotifs" in org3d_txt
    assert "Organ 104/105 Metaplastic Control" in sci_txt
    assert "Mine Motifs" in sci_txt and "Verify Z3 (3)" in sci_txt
    assert re.search(r"v(?:7[6-9]|[89]\d|1\d\d)\.", idx_txt) is not None

    for p in files:
        txt = p.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash found in {p}"
        assert ("&" + "mdash;") not in txt and ("&" + "ndash;") not in txt, f"HTML dash entity found in {p}"


def test_v76_1_five_live_precision_fixes() -> None:
    import json
    from symbioteos.core.organ69_imagine_studio import Organ69ImagineStudio
    from symbioteos.core.organ73_chemlab import Organ73ChemLab
    from symbioteos.core.organ100_spatial_cad import Organ100SpatialCADLab
    from symbioteos.core.prose_claim_verifier import ProseClaimVerifier

    # 1. Organ 73 multi-isotope concatenated formula parsing (fixes 13C15N -> 195.05 Da bug!)
    chem = Organ73ChemLab()
    r_13c15n = chem.compute_isotope_mz("13C15N+")
    assert r_13c15n["ok"] is True
    assert r_13c15n["charge"] == 1
    assert r_13c15n["nominal_mass"] == 28
    assert abs(r_13c15n["exact_neutral_mass_da"] - 28.003464) < 1e-4
    assert abs(r_13c15n["mz"] - 28.00292) < 1e-4

    r_12c14n = chem.compute_isotope_mz("12C14N+")
    assert r_12c14n["ok"] is True and r_12c14n["nominal_mass"] == 26
    assert abs(r_12c14n["exact_neutral_mass_da"] - 26.003074) < 1e-4

    r_13c18o = chem.compute_isotope_mz("13C18O")
    assert r_13c18o["ok"] is True and r_13c18o["nominal_mass"] == 31
    assert abs(r_13c18o["exact_neutral_mass_da"] - 31.002514) < 1e-4

    r_d2o18 = chem.compute_isotope_mz("2H218O")
    assert r_d2o18["ok"] is True and r_d2o18["nominal_mass"] == 22
    assert abs(r_d2o18["exact_neutral_mass_da"] - 22.027363) < 1e-4

    r_benz13 = chem.compute_isotope_mz("13C6H6")
    assert r_benz13["ok"] is True and r_benz13["nominal_mass"] == 84
    assert abs(r_benz13["exact_neutral_mass_da"] - 84.06708) < 1e-3

    r_sucrose = chem.compute_isotope_mz("C12H22O11")
    assert r_sucrose["ok"] is True and r_sucrose["nominal_mass"] == 342
    assert abs(r_sucrose["exact_neutral_mass_da"] - 342.11621) < 1e-3

    ex_13c15n = chem.execute("Compare exact monoisotopic mass and m/z of singly ionized 13C15N+ versus 12C14N+")
    assert ex_13c15n["verifier_status"] == "EXACT_VERIFIED"
    assert abs(ex_13c15n["chem_result"]["exact_neutral_mass_da"] - 28.003464) < 1e-4

    # 2. Organ 90 -> Organ 100 automatic SWCNT (7,5) STL/OBJ CAD reflex
    bionet = Organ103BioAutonomicNetwork()
    cad = Organ100SpatialCADLab()
    swcnt_prompt = (
        "Design a chiral (7,5) single-walled carbon nanotube host cage encapsulating tetrahedral N4 "
        "and generate a watertight 3D-printable STL/OBJ geometry with verified Euler characteristic chi = 2."
    )
    mock_o90 = {
        "organ": "Organ90_NanoTechLab",
        "verifier_status": "EXACT_VERIFIED",
        "exact_value": "(7,5) SWCNT d=0.8179nm",
        "summary": "Verified (7,5) SWCNT diameter and radial clearance for tetrahedral N4.",
    }
    arcs = bionet.execute_reflex_cascade(
        "Organ90_NanoTechLab",
        mock_o90,
        lambda dst, payload: cad.execute(payload) if dst == "Organ100_SpatialCADLab" else {},
        user_message=swcnt_prompt,
    )
    cad_arcs = [a for a in arcs if a["dst_organ"] == "Organ100_SpatialCADLab"]
    assert len(cad_arcs) == 1
    assert cad_arcs[0]["cytokine"] == "SWCNT_CAD_REQUESTED"
    assert cad_arcs[0]["receipt"]["verifier_status"] == "EXACT_VERIFIED"
    assert "chi=2" in cad_arcs[0]["receipt"]["exact_value"]
    assert "(7,5)" in cad_arcs[0]["receipt"]["summary"]

    # 3. Diosi-Penrose cryogenic buffer gas mass extraction (He = 4.0026 amu, H2, Ar, default N2)
    dp_he = Organ103BioAutonomicNetwork._infer_diosi_penrose_params(
        "Diosi-Penrose collapse of a 2.0 x 10^-15 kg fused-silica nanosphere (density 2200 kg/m^3) "
        "superposed by 120 nm at T = 0.05 K in residual He gas at P = 10^-8 Pa"
    )
    assert abs(dp_he["radius_nm"] - 600.95) < 0.1
    assert abs(dp_he["gas_mass_amu"] - 4.0026) < 1e-3
    assert abs(dp_he["pressure_pa"] - 1e-8) < 1e-12
    assert abs(dp_he["temp_k"] - 0.05) < 1e-6

    dp_h2 = Organ103BioAutonomicNetwork._infer_diosi_penrose_params("10^-9 Pa H2 gas at T = 0.1 K")
    assert abs(dp_h2["gas_mass_amu"] - 2.01588) < 1e-3
    dp_n2 = Organ103BioAutonomicNetwork._infer_diosi_penrose_params("10^-9 Pa residual N2 vacuum at T = 0.1 K")
    assert abs(dp_n2["gas_mass_amu"] - 28.014) < 1e-2

    # 4. Silent Claim Audit skips partial RHS of chained products (5^12 = 5^8 x 5^4) while still catching 625 mod 29 = 3
    audit = ProseClaimVerifier.audit_prose(
        "Computing step by step: 5^4 = 625 mod 29 = 3, 5^12 = 5^8 x 5^4 = 9 x 3 = 27 mod 29."
    )
    kinds = [c["kind"] for c in audit["contradictions"]]
    assert "MODULAR_ARITHMETIC" in kinds
    assert not any("5^12 = 5^8" in c.get("detail", "") for c in audit["contradictions"])

    # 5. Creative 2K photo batch matches natural imagine detector and suppresses Law 39 FRAMING_ANCHOR + GROUNDING_VERIFY
    nat = Organ69ImagineStudio.detect_natural_imagine_request(
        "Create three completely different 2K photographs from whatever comes to your mind, pushing lighting and texture."
    )
    assert nat is not None and int(nat.get("count", 1)) == 3
    orch_txt = (REPO_ROOT / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8")
    assert '("FRAMING_ANCHOR", "GROUNDING_VERIFY")' in orch_txt
    assert "Organ69ImagineStudio.detect_natural_imagine_request(user_message)" in orch_txt


def test_v76_2_organ69_sight_gated_1retry_auto_rescue() -> None:
    from symbioteos.core.organ69_imagine_studio import Organ69ImagineStudio

    # 1. Exact Shot #3 profile (Sh=0.475, Sight=0.65, needs_heal=False) MUST trigger 1-retry rescue!
    shot3_asset = {"seed": 12345, "visual_critic": {"sharpness": 0.475, "quality_score": 0.731}}
    shot3_sight = {"ok": True, "prompt_match_score": 0.65, "needs_heal": False, "anatomy_audit": {"used": True, "anatomy_ok": True}}
    do_r, reason, hops = Organ69ImagineStudio.should_trigger_sight_rescue(shot3_asset, shot3_sight)
    assert do_r is True and hops == 1 and "soft/drifted" in reason

    # 2. Crisp Shots #1/#2 profile (Sh=0.88, Sight=0.85) MUST NOT waste GPU seconds!
    shot1_asset = {"seed": 999, "visual_critic": {"sharpness": 0.88, "quality_score": 0.934}}
    shot1_sight = {"ok": True, "prompt_match_score": 0.85, "needs_heal": False, "anatomy_audit": {"used": True, "anatomy_ok": True}}
    do_r1, _, hops1 = Organ69ImagineStudio.should_trigger_sight_rescue(shot1_asset, shot1_sight)
    assert do_r1 is False and hops1 == 0

    # 3. Strict loop bound: `_is_sight_heal=True` NEVER triggers another retry
    do_loop, _, _ = Organ69ImagineStudio.should_trigger_sight_rescue(shot3_asset, shot3_sight, req={"_is_sight_heal": True})
    assert do_loop is False

    # 4. Deterministic rescue prompt builder tightens soft/drifted prompts cleanly
    rp = Organ69ImagineStudio.build_rescue_prompt("Lone astronaut on cracked mirror salt flat under twilight lightning", shot3_sight, shot3_asset)
    assert "astronaut" in rp.lower()
    assert "tack-sharp micro-detail" in rp.lower()
    assert "exact primary subject fidelity" in rp.lower()

    # 5. Monotonic composite ranking (0.55*Sight + 0.45*Sharp) keeps better candidate strictly
    rank_init = Organ69ImagineStudio._candidate_sight_rank(shot3_sight, shot3_asset)
    rescued_good_asset = {"visual_critic": {"sharpness": 0.86}}
    rescued_good_sight = {"ok": True, "prompt_match_score": 0.85, "anatomy_audit": {"used": True, "anatomy_ok": True}}
    rank_good = Organ69ImagineStudio._candidate_sight_rank(rescued_good_sight, rescued_good_asset)
    assert rank_good > rank_init

    rescued_bad_asset = {"visual_critic": {"sharpness": 0.35}}
    rescued_bad_sight = {"ok": True, "prompt_match_score": 0.58, "anatomy_audit": {"used": True, "anatomy_ok": True}}
    rank_bad = Organ69ImagineStudio._candidate_sight_rank(rescued_bad_sight, rescued_bad_asset)
    assert rank_bad < rank_init

    # Zero AI dashes in organ69_imagine_studio.py
    o69_txt = (REPO_ROOT / "symbioteos" / "core" / "organ69_imagine_studio.py").read_text(encoding="utf-8")
    assert "\u2014" not in o69_txt and "\u2013" not in o69_txt
    assert ("&" + "mdash;") not in o69_txt and ("&" + "ndash;") not in o69_txt


def test_v76_3_zero_surge_enter_and_wddm_gpu_pacing() -> None:
    q4_txt = (REPO_ROOT / "symbioteos" / "qwen4_client.py").read_text(encoding="utf-8")
    orch_txt = (REPO_ROOT / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8")
    org3d_txt = (REPO_ROOT / "symbioteos" / "portal" / "organism3d.js").read_text(encoding="utf-8")
    app_txt = (REPO_ROOT / "symbioteos" / "portal" / "app.js").read_text(encoding="utf-8")

    # 1. WDDM-safe physical micro-batch default (-ub 512 stock / -ub 1024 PhaseAttn) instead of blocking -ub 2048 surges
    assert (
        'SYMBIOTE_UBATCH", "256"' in q4_txt
        or 'SYMBIOTE_UBATCH", "512"' in q4_txt
        or ('default_ub = "1024"' in q4_txt and 'else "512"' in q4_txt and 'SYMBIOTE_UBATCH", default_ub' in q4_txt)
    )
    assert '"-ub", str(ubatch_size)' in q4_txt

    # 2. Expanded DeltaNet KV-prefix preservation window (22,000 chars / 18 msgs)
    assert "raw_hist_chars > 22000 or len(raw_hist_clean) > 18" in orch_txt

    # 3. Steady 1.25 DPR prevents full-screen GPU canvas texture destruction/reallocation on Enter while slashing pixel fill load
    assert "const maxDpr = 1.25;" in org3d_txt

    # 4. Prefill FPS pacer + rAF-batched tethers/phase/sync + telemetry-gated off-screen canvas draws
    assert "let isPrefilling = false;" in app_txt
    assert "function scheduleSyncAllTabs(" in app_txt
    assert "_pendingTetherQueue" in app_txt
    assert "_pendingAlienPhase" in app_txt
    assert "if (activeTab === 'telemetry' && d.copula" in app_txt

    for txt in (q4_txt, orch_txt, org3d_txt, app_txt):
        assert "\u2014" not in txt and "\u2013" not in txt
        assert ("&" + "mdash;") not in txt and ("&" + "ndash;") not in txt


def test_v76_4_ultra_light_organism_and_dynamic_paul_mass() -> None:
    import re as _re

    org3d_txt = (REPO_ROOT / "symbioteos" / "portal" / "organism3d.js").read_text(encoding="utf-8")
    css_txt = (REPO_ROOT / "symbioteos" / "portal" / "styles.css").read_text(encoding="utf-8")
    app_txt = (REPO_ROOT / "symbioteos" / "portal" / "app.js").read_text(encoding="utf-8")
    o103_txt = (REPO_ROOT / "symbioteos" / "core" / "organ103_bio_network.py").read_text(encoding="utf-8")

    # 1. Zero Skia CPU path dashing (`ctx.setLineDash(`) in hot drawLivingOrganism, drawMicroscopicOrganelle, & drawCortexXRay3D loops
    m_org_fn = org3d_txt.split("function drawLivingOrganism(t) {", 1)[1].split("function drawCymaticsPlate(", 1)[0]
    assert "ctx.setLineDash(" not in m_org_fn, "Hot drawLivingOrganism loop must not call ctx.setLineDash (Skia CPU dasher burn)"
    m_glyph_fn = org3d_txt.split("function drawMicroscopicOrganelle(", 1)[1].split("function drawConstellation3D(", 1)[0]
    assert "ctx.setLineDash(" not in m_glyph_fn, "Hot drawMicroscopicOrganelle loop must not call ctx.setLineDash"
    m_xray_fn = org3d_txt.split("function drawCortexXRay3D(", 1)[1].split("function _hydrateBioWaves(", 1)[0]
    assert "ctx.setLineDash(" not in m_xray_fn, "Hot drawCortexXRay3D loop must not call ctx.setLineDash"
    assert "const maxDpr = 1.25;" in org3d_txt
    assert "batched into 4 GPU paths" in org3d_txt

    # 2. Zero live backdrop-filter blur overlays sitting over the 3D living organism canvas at idle
    for sel in (".bio-hover-tip {", ".org-mode-seg {", ".org-ctrl-btn {", ".xray-scrubber-dock {", ".bio-actuator-card {", ".meta-pill {"):
        idx = css_txt.find(sel)
        assert idx != -1, f"Missing CSS selector {sel}"
        block = css_txt[idx : css_txt.find("}", idx) + 1]
        assert "backdrop-filter" not in block, f"backdrop-filter must not sit over live canvas in {sel}"

    # 3. Steady 30 FPS idle (33ms) / 24 FPS streaming (42ms) / 20 FPS prefill (50ms) frame pacer in app.js
    assert "const minIntervalMs = isPrefilling" in app_txt
    assert "? (isEco ? 75 : 50)" in app_txt
    assert ": (isStreaming ? (isEco ? 55 : 42) : ((isEco || isIdle) ? 66 : 33));" in app_txt

    # 4. Dynamic Organ 73 IUPAC mass inference in Organ 103 (ignores 300K / 400V physical units cleanly!)
    p_13c15n = Organ103BioAutonomicNetwork._infer_paul_trap_params(
        "Inside a 300K cavity with 400V, confine singly ionized 13C15N+ in an 18 MHz Paul trap (r0 = 2.0 mm, q = 0.45)"
    )
    assert abs(p_13c15n["mass_amu"] - 28.003464) < 1e-4
    assert p_13c15n["rf_freq_mhz"] == 18.0
    assert p_13c15n["r0_mm"] == 2.0
    assert p_13c15n["target_q"] == 0.45

    p_13c18o = Organ103BioAutonomicNetwork._infer_paul_trap_params(
        "Compute required RF voltage for q = 0.45 on 13C18O+ in a 15 MHz Paul trap with r0 = 2.5 mm"
    )
    assert abs(p_13c18o["mass_amu"] - 31.002514) < 1e-4

    # 5. PAUL_TRAP_INVERSE_VRF does NOT over-fire when only neutrality is discussed (no RF voltage asked),
    #    and DOES fire when RF voltage / q = 0.45 IS explicitly requested.
    mock_chem = {
        "organ": "Organ73_ChemLab",
        "verifier_status": "EXACT_VERIFIED",
        "exact_value": "13C18O+ | z=+1 | exact=31.001966 Da",
        "summary": "Neutral 13C18O (z=0) experiences zero restoring force in a Paul trap.",
    }
    cy_no_vrf = Organ103BioAutonomicNetwork.extract_cytokines(
        mock_chem,
        user_message="Compute the exact monoisotopic mass of singly ionized 13C18O+ vs neutral 13C18O and prove why neutral feels zero Paul-trap restoring force.",
    )
    assert "NEUTRAL_PAUL_TRAP" in cy_no_vrf
    assert "PAUL_TRAP_INVERSE_VRF" not in cy_no_vrf

    cy_with_vrf = Organ103BioAutonomicNetwork.extract_cytokines(
        mock_chem,
        user_message="Compute the exact RF voltage needed for q = 0.45 if 13C18O were singly ionized in a 12 MHz Paul trap (r0 = 2.0 mm).",
    )
    assert "PAUL_TRAP_INVERSE_VRF" in cy_with_vrf

    # 6. Strictly zero AI dashes across all v76.4 touched files
    for txt in (org3d_txt, css_txt, app_txt, o103_txt):
        assert "\u2014" not in txt and "\u2013" not in txt
        assert ("&" + "mdash;") not in txt and ("&" + "ndash;") not in txt




