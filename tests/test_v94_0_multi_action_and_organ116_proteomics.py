"""SymbioteOS v94.0 Pure-CPU Tests: Multi-Action Full-Audit Organs 110-115,
Read-Only Hop-0 Polymath Pre-Dispatch, Z3 BFT/Carnot Reflex Arcs, and
Organ 116 Pure-MIT 3D Structural Proteomics + Optional Dormant Foldseek Bridge.

Strictly 0.0 MB GPU VRAM. Zero cortex_lab imports. Strictly zero AI dashes.
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

import pytest

from symbioteos import SYMBIOTE_VERSION_SHORT, __version__
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.law35_mti_interruption import detect_polymath_science_pre_dispatch
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ103_bio_network import (
    DEFAULT_SYNERGY_PRIORS,
    ORGAN_RECEPTOR_PROFILES,
    READONLY_REFLEX_ORGANS,
    Organ103BioAutonomicNetwork,
)
from symbioteos.core.organ108_info_game_topology_lab import Organ108InfoGameTopologyLab
from symbioteos.core.organ110_silicon_circuits_ee_lab import Organ110SiliconCircuitsEELab
from symbioteos.core.organ111_clinical_physiology_neuro_lab import Organ111ClinicalPhysiologyNeuroLab
from symbioteos.core.organ112_control_robotics_aero_lab import Organ112ControlRoboticsAeroLab
from symbioteos.core.organ113_crypto_pqc_systems_lab import Organ113CryptoPQCSystemsLab
from symbioteos.core.organ114_structural_mech_thermal_lab import Organ114StructuralMechThermalLab
from symbioteos.core.organ115_quant_econ_risk_mechanism_lab import Organ115QuantEconRiskMechanismLab
from symbioteos.core.organ116_structural_proteomics_fold_lab import (
    Organ116StructuralProteomicsFoldLab,
    generate_synthetic_backbone,
)
from symbioteos.core.organ_registry import OrganRegistry
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS

REPO = Path(__file__).resolve().parent.parent


def test_v94_multi_action_polymath_and_hop0_predispatch():
    # 1. Zero-hint multi-part crypto audit runs ECC (secp256k1 + P-256) + ALL 3 ML-KEM BKZ + Grover/Shor + PBFT(9 vs 10) + Raft(5) in 1 hop!
    crypto_prompt = (
        "Audit a post-quantum ledger: verify secp256k1 and NIST P-256 ECDH/ECDSA; compare ML-KEM-512, "
        "ML-KEM-768, and ML-KEM-1024 BKZ blocksize and Core-SVP bits; compute Grover AES-256 and Shor RSA-2048; "
        "test a 9-node PBFT cluster with f=3 versus a 10-node PBFT cluster (f=3) and a 5-node Raft cluster (f=2)."
    )
    pre_c = detect_polymath_science_pre_dispatch(crypto_prompt)
    assert pre_c is not None and pre_c[0] == "Organ113_CryptoPQCSystemsLab"

    o113 = Organ113CryptoPQCSystemsLab()
    r113 = o113.execute(crypto_prompt)
    assert r113["ok"] is True and r113["verifier_status"] == "EXACT_VERIFIED"
    assert r113["result"]["tasks_run"] >= 8
    assert r113["result"]["bft_violation_detected"] is True
    assert r113["reflex_cytokine"] == "BFT_QUORUM_VIOLATION"
    assert "BKZ beta=625" in r113["exact_value"]

    # 2. Multi-action full_audit works cleanly across O110, O111, O112, O114, O115
    assert Organ110SiliconCircuitsEELab().execute({"action": "full_audit"})["result"]["tasks_run"] == 5
    assert Organ111ClinicalPhysiologyNeuroLab().execute({"action": "full_audit"})["result"]["tasks_run"] == 4
    assert Organ112ControlRoboticsAeroLab().execute({"action": "full_audit"})["result"]["tasks_run"] == 5
    r114 = Organ114StructuralMechThermalLab().execute({"action": "full_audit", "claimed_eta": 0.85})
    assert r114["result"]["tasks_run"] == 4 and r114["result"]["carnot_violation_detected"] is True
    assert Organ115QuantEconRiskMechanismLab().execute({"action": "full_audit"})["result"]["tasks_run"] == 4

    # 3. Hop-0 pre-dispatch routes zero-hint engineering & proteomics prompts cleanly
    assert detect_polymath_science_pre_dispatch("Compute LQR Riccati poles, Kalman DARE, and Hohmann delta-v")[0] == "Organ112_ControlRoboticsAeroLab"
    assert detect_polymath_science_pre_dispatch("Audit Euler-Bernoulli beam deflection, Mohr von Mises stress, and Carnot efficiency")[0] == "Organ114_StructuralMechThermalLab"
    assert detect_polymath_science_pre_dispatch("Compute Black-Scholes Greeks, Put-Call parity, Kelly sizing, and VCG auction DSIC")[0] == "Organ115_QuantEconRiskMechanismLab"
    assert detect_polymath_science_pre_dispatch("Check protein PDB Kabsch RMSD, TM-score, LDDT, and Ramachandran geometry")[0] == "Organ116_StructuralProteomicsFoldLab"


def test_v94_z3_formal_proofs_and_cross_organ_reflex_arcs():
    o102 = Organ102FormalProofKernel()
    p_bft = o102.prove_physics_domain("pbft_bft_quorum")
    assert p_bft["ok"] is True and p_bft["verdict"] == "PROVEN_UNSAT"

    p_carnot = o102.prove_physics_domain("carnot_second_law")
    assert p_carnot["ok"] is True and p_carnot["verdict"] == "PROVEN_UNSAT"

    bionet = Organ103BioAutonomicNetwork()
    # PBFT violation in O113 -> automatic O102 Z3 reflex arc
    r_bft = Organ113CryptoPQCSystemsLab().execute({"action": "consensus_bft", "protocol": "pbft", "n_nodes": 9, "faulty_f": 3})
    cys_bft = bionet.extract_cytokines(r_bft, user_message="9-node PBFT f=3")
    assert "BFT_QUORUM_VIOLATION" in cys_bft
    arcs_bft = bionet.plan_reflex_arcs("Organ113_CryptoPQCSystemsLab", r_bft, cys_bft)
    assert any(a["dst_organ"] == "Organ102_FormalProofKernel" and "pbft_bft_quorum" in a["payload"] for a in arcs_bft)

    # Carnot Second-Law violation in O114 -> automatic O102 Z3 reflex arc
    r_car = Organ114StructuralMechThermalLab().execute({"action": "thermo_cycles", "t_hot_k": 1400.0, "t_cold_k": 300.0, "claimed_eta": 0.85})
    cys_car = bionet.extract_cytokines(r_car, user_message="85% Carnot engine")
    assert "CARNOT_SECOND_LAW_VIOLATION" in cys_car
    arcs_car = bionet.plan_reflex_arcs("Organ114_StructuralMechThermalLab", r_car, cys_car)
    assert any(a["dst_organ"] == "Organ102_FormalProofKernel" and "carnot_second_law" in a["payload"] for a in arcs_car)


def test_v94_organ116_tier1_kabsch_tmscore_lddt_and_geometry_audit():
    o116 = Organ116StructuralProteomicsFoldLab()

    # 1. Valid alpha-helix passes geometry audit (0 steric clashes, 0 broken peptide bonds)
    g_ok = o116.execute({"action": "geometry_audit", "preset": "alpha_helix", "n_res": 24})
    assert g_ok["ok"] is True and g_ok["verifier_status"] == "EXACT_VERIFIED"
    assert g_ok["result"]["physically_valid_geometry"] is True
    assert g_ok["result"]["steric_clash_count"] == 0
    assert g_ok["result"]["mean_ca_step_a"] == pytest.approx(3.80, abs=0.10)

    # 2. Injected steric clash (< 2.8 A) is caught immediately
    g_bad = o116.execute({"action": "geometry_audit", "preset": "alpha_helix", "n_res": 24, "clash_pair": [4, 15]})
    assert g_bad["ok"] is True
    assert g_bad["result"]["steric_clash_count"] >= 1
    assert g_bad["result"]["physically_valid_geometry"] is False

    # 3. Exact Kabsch SVD superposition under rigid rotation + translation -> RMSD < 1e-10, det=+1, TM=1.0, LDDT=1.0
    al = o116.execute({"action": "align_structures", "preset": "alpha_helix", "n_res": 28, "rotate_deg": 73.0, "noise_a": 0.0})
    assert al["ok"] is True
    r_al = al["result"]
    assert r_al["kabsch_rmsd_a"] < 1e-10
    assert r_al["rotation_det"] == pytest.approx(1.0, abs=1e-6)
    assert r_al["tm_score"] == pytest.approx(1.0, abs=1e-5)
    assert r_al["lddt_global"] == pytest.approx(1.0, abs=1e-5)
    assert r_al["same_fold_verdict"] == "SAME_FOLD"

    # 4. Inline PDB ATOM record parser works cleanly
    bb = generate_synthetic_backbone("alpha_helix", n_res=10)
    pdb_lines = []
    aid = 1
    for i in range(10):
        for nm in ("N", "CA", "C"):
            x, y, z = bb[nm][i]
            pdb_lines.append(f"ATOM  {aid:5d}  {nm:<3s} ALA A{i+1:4d}    {x:8.3f}{y:8.3f}{z:8.3f}  1.00 20.00           {nm[0]}")
            aid += 1
    g_pdb = o116.execute("\n".join(pdb_lines))
    assert g_pdb["ok"] is True and g_pdb["result"]["num_residues"] == 10


def test_v94_organ116_so3_holonomy_hinges_and_simplicial_pockets():
    o116 = Organ116StructuralProteomicsFoldLab()

    # 1. Rigid-domain 55-deg hinge motion -> global RMSD spikes (> 2 A), while SO(3) local frame twist pinpoints the middle hinge!
    hg = o116.execute({"action": "holonomy_hinges", "n_res": 30, "hinge_deg": 55.0})
    assert hg["ok"] is True
    r_h = hg["result"]
    assert r_h["global_rmsd_a"] > 2.0
    assert r_h["regime"] == "RIGID_DOMAIN_HINGE_MOTION"
    assert 12 <= r_h["peak_hinge_residue_idx"] <= 18
    assert r_h["peak_local_so3_twist_deg"] > 20.0

    # 2. Simplicial Hodge pocket topology on toroidal beta_barrel_ring -> detects cavity beta_1 >= 1 and positive Fiedler rigidity
    pk = o116.execute({"action": "pocket_topology", "preset": "beta_barrel_ring", "n_res": 24, "contact_cutoff_a": 7.5})
    assert pk["ok"] is True
    r_p = pk["result"]
    assert r_p["betti_0_components"] == 1
    assert r_p["betti_1_cavities"] >= 1
    assert r_p["cavity_or_channel_detected"] is True
    assert r_p["fiedler_rigidity_lambda2"] > 0.0


def test_v94_organ116_tier2_dormant_optional_db_registry_and_hygiene(tmp_path: Path):
    assert int(__version__.split(".")[0]) >= 94
    assert float(SYMBIOTE_VERSION_SHORT) >= 94.0

    # 1. Dormant Tier 2 test: empty DB folder boots with ZERO errors and clean setup instructions
    o116_empty = Organ116StructuralProteomicsFoldLab(db_dir=tmp_path / "no_foldseek_here")
    st = o116_empty.execute({"action": "foldseek_status"})
    assert st["ok"] is True
    assert st["result"]["tier1_native_geometry"] == "ONLINE"
    assert st["result"]["tier2_foldseek_bridge"] == "DORMANT_OPTIONAL_DB_NOT_INSTALLED"
    srch = o116_empty.execute({"action": "foldseek_search", "query_fasta_seq": "MKTAYIAKQRQISFVK"})
    assert srch["ok"] is True and srch["result"]["status"] == "DORMANT_OPTIONAL_DB_NOT_INSTALLED"
    # Natural-language prompt containing a raw protein sequence auto-dispatches foldseek_search alongside geometry checks!
    nl_res = o116_empty.execute(
        "Check local protein database status, run Kabsch RMSD/TM-score/LDDT geometry check, "
        "and search my local PDB database via ProstT5 for MVLSPADKTNVKAAWGKVGAHAGEYGAEALERMFLSFPTTKTYFPHFDLS"
    )
    assert nl_res["ok"] is True and nl_res["result"]["tasks_run"] >= 4
    assert any(r.get("action") == "foldseek_search" for r in nl_res["result"]["results"])
    assert "PDB L=" not in nl_res["exact_value"]
    assert (REPO / "docs" / "FOLDSEEK_SETUP.md").is_file()
    assert (REPO / "scripts" / "setup_foldseek_local.py").is_file()

    # 2. Registry 51/51 SHA-256 manifests, 45/45 READONLY parity, 0 cycles, Organ 108 beta_0 == 1 & 0 orphans
    reg = OrganRegistry()
    snap = reg.boot()
    assert snap["ok"] is True
    assert snap["total_manifests"] >= 51
    assert snap["cycles_detected"] == []
    assert reg.readonly_reflex_organs() == READONLY_REFLEX_ORGANS
    assert len(READONLY_REFLEX_ORGANS) >= 45
    assert "Organ116_StructuralProteomicsFoldLab" in reg.manifests

    o108 = Organ108InfoGameTopologyLab()
    names = [p["organ"] for p in ORGAN_RECEPTOR_PROFILES]
    syn = {}
    for a, b, w in DEFAULT_SYNERGY_PRIORS:
        syn.setdefault(a, {})[b] = w
    topo = o108.audit_organ_ecosystem_topology(receptors=names, synergy=syn)
    assert topo["ok"] is True and topo["betti_0"] == 1 and topo["isolated_orphans"] == [] and topo["cohesive"] is True

    # 3. Science Vault >= 16 packs, static prompt <= 800 est tokens, file budgets & zero AI dashes / cortex_lab imports
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 16
    assert len(CORE_STATIC_SYSTEM_PROMPT) / 4.0 <= 800.0
    assert any(f"Organs 1-{n}" in CORE_STATIC_SYSTEM_PROMPT for n in range(116, 130))
    assert len((REPO / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines()) < 800
    portal_html = (REPO / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8")
    assert len(portal_html.splitlines()) < 1000 and "<code>xray-diff</code>" in portal_html

    for fp in (
        REPO / "symbioteos" / "core" / "organ116_structural_proteomics_fold_lab.py",
        REPO / "docs" / "FOLDSEEK_SETUP.md",
        REPO / "scripts" / "setup_foldseek_local.py",
    ):
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash in {fp.name}"
        assert "import cortex_lab" not in txt and "from cortex_lab" not in txt


def test_v94_blackboard_multi_organ_cross_turn_provenance_no_overwrite():
    from symbioteos.core.turn_blackboard import TypedTurnBlackboard

    bb = TypedTurnBlackboard()
    bb.begin_turn(1)
    bb.ingest_organ_result(
        {
            "organ": "Organ116_StructuralProteomicsFoldLab",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": "Hinge peak@14=52.264 deg ; Pocket beta_1=1 ; Foldseek ONLINE | db=pdb | top=[6isu-assembly1_C]",
            "result": {
                "action": "batch",
                "results": [
                    {"action": "holonomy_hinges", "peak_hinge_residue_idx": 14, "peak_local_so3_twist_deg": 52.264},
                    {"action": "pocket_topology", "betti_1_cavities": 1, "fiedler_rigidity_lambda2": 2.09455},
                    {
                        "action": "foldseek_search",
                        "database": "pdb",
                        "hits": [{"target": "6isu-assembly1_C", "seq_identity": 0.986, "evalue": 8.5e-15}],
                    },
                    {
                        "action": "foldseek_search",
                        "database": "swissprot",
                        "hits": [{"target": "AF-P68197-F1-model_v6", "seq_identity": 1.0, "evalue": 3.13e-15}],
                    },
                ],
            },
        },
        hop=1,
    )
    bb.begin_turn(2)
    bb.ingest_organ_result(
        {
            "organ": "Organ112_ControlRoboticsAeroLab",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": "LQR Hurwitz=True | Hohmann dv=3935.4 m/s",
        },
        hop=1,
    )
    assert "proteomics" in bb.session_slots
    assert "control_aero" in bb.session_slots

    bb.begin_turn(3)
    prov = bb.format_session_provenance(
        max_slots=5,
        max_turn_age=6,
        max_chars=1200,
        user_message="Synthesize both earlier turns and verify what came from local organs.",
    )
    assert "Organ116_StructuralProteomicsFoldLab" in prov
    assert "Organ112_ControlRoboticsAeroLab" in prov
    assert "6isu-assembly1_C" in prov
    assert "AF-P68197-F1-model_v6" in prov
    assert bb.format_session_provenance(user_message="Are you alive or conscious when we talk deeply?") == ""


def test_v94_1_smooth_alienware_streaming_and_exact_nl_param_extraction(tmp_path: Path):
    from symbioteos.core.organ113_crypto_pqc_systems_lab import Organ113CryptoPQCSystemsLab
    from symbioteos.core.organ114_structural_mech_thermal_lab import Organ114StructuralMechThermalLab
    from symbioteos.core.organ115_quant_econ_risk_mechanism_lab import Organ115QuantEconRiskMechanismLab

    # 1. Alienware Liquid-Ink zero-glitch streaming locks (no horizontal padding jitter, no typewriter caret, no mid-stream wipe)
    app_js = (REPO / "symbioteos" / "portal" / "app.js").read_text(encoding="utf-8")
    css = (REPO / "symbioteos" / "portal" / "styles.css").read_text(encoding="utf-8")
    assert "function reconcileStreamingBody(" in app_js
    assert "function sanitizeStreamingTailMarkdown(" in app_js
    assert "const stepLiquidInk = (" in app_js
    assert "const setThinkingPlaceholder = (" in app_js
    assert "stream-caret" not in app_js
    assert ".stream-caret" not in css
    assert "padding-left: 10px;" not in css.split(".high-entropy-pulse .msg-body")[1][:180] if ".high-entropy-pulse .msg-body" in css else True
    assert "@keyframes alienInkMaterialize" in css
    assert ".msg.assistant.streaming .receipt-bar" in css
    assert ".msg-body::after" not in css
    assert ("padding: 18px 18px 58px;" in css or "padding: 18px 18px 34px;" in css)
    assert "\u2014" not in app_js and "\u2013" not in app_js
    assert "\u2014" not in css and "\u2013" not in css

    # 2. Organ 113 PBFT N=7, f=3 exact honest overlap = 0 (not 4!) and ML-KEM-768 q=3329 prime check
    o113 = Organ113CryptoPQCSystemsLab()
    r_pbft = o113.execute({"action": "consensus_bft", "protocol": "pbft", "n_nodes": 7, "faulty_f": 3})
    assert r_pbft["result"]["safety_verified"] is False
    assert r_pbft["result"]["quorum_size"] == 4
    assert r_pbft["result"]["min_quorum_intersection"] == 1
    assert r_pbft["result"]["guaranteed_honest_in_bft_overlap"] == 0
    assert r_pbft["result"]["min_nodes_required"] == 10
    r_kem = o113.execute({"action": "ml_kem_lattice", "variant": "ml-kem-768"})
    assert r_kem["result"]["q_is_prime"] is True
    assert "q=3329(prime=True)" in r_kem["exact_value"]

    # 3. Organ 114 & Organ 115 context-aware NL parameter extraction (never silently run defaults!)
    dossier = (
        "1. Blind Structural Proteomics: sequence RPDFCLEPPYTGPCKARIIRYFYNAKAGLCQTFVYGGCRAKRNNFKSAEDCMRTCGGA "
        "searching BOTH local PDB and local Swiss-Prot databases via ProstT5. "
        "3. Thermal & Structural: 80% thermal efficiency heat engine running between Th = 900 K and Tc = 300 K; "
        "plane stress (sx = 140 MPa, sy = -30 MPa, txy = 45 MPa, yield strength 250 MPa). "
        "4. Mission Funding: Black-Scholes European call option (S = 100, K = 105, T = 0.5 yr, r = 4%, sigma = 30%), "
        "optimal full and half Kelly bet fractions with win probability p = 0.60 and net odds b = 1.5, and VCG auction."
    )
    o114 = Organ114StructuralMechThermalLab()
    r114 = o114.execute({"action": "full_audit"}, context_text=dossier)
    r114_by = {x["action"]: x for x in r114["result"]["results"]}
    assert r114_by["thermo_cycles"]["t_hot_k"] == pytest.approx(900.0)
    assert r114_by["thermo_cycles"]["carnot_max_efficiency"] == pytest.approx(2.0 / 3.0, rel=1e-4)
    assert r114_by["thermo_cycles"]["second_law_violated"] is True
    assert r114_by["mohr_von_mises"]["von_mises_mpa"] == pytest.approx(175.43, rel=2e-3)
    assert r114_by["mohr_von_mises"]["sf_von_mises"] == pytest.approx(1.425, rel=2e-3)

    o115 = Organ115QuantEconRiskMechanismLab()
    r115 = o115.execute({"action": "full_audit"}, context_text=dossier)
    r115_by = {x["action"]: x for x in r115["result"]["results"]}
    assert r115_by["black_scholes_greeks"]["delta_call"] == pytest.approx(0.488172, abs=1e-4)
    assert r115_by["black_scholes_greeks"]["call_price"] == pytest.approx(7.188443, abs=1e-3)
    assert "BSM(S=100.0,K=105.0,T=0.5,r=0.04,sig=0.3)" in r115["exact_value"]
    assert "Vega/1%=" in r115["exact_value"]
    assert r115_by["kelly_growth"]["binary_kelly_f_star"] == pytest.approx(1.0 / 3.0, abs=1e-4)
    assert r115_by["kelly_growth"]["half_kelly_fraction"] == pytest.approx(1.0 / 6.0, abs=1e-4)

    # 4. Organ 116 full_audit pulls raw peptide sequence from context_text and puts Foldseek hits FIRST
    o116 = Organ116StructuralProteomicsFoldLab(db_dir=tmp_path / "empty_fs")
    r116 = o116.execute({"action": "full_audit"}, context_text=dossier)
    assert r116["ok"] is True
    assert r116["result"]["results"][0]["action"] == "foldseek_search"
    assert r116["result"]["results"][1]["action"] == "foldseek_search"
    assert r116["exact_value"].startswith("Foldseek ")

    # 5. Atomic Track Isolation & sequence alias: bad inputs NEVER omit exact_value/summary or crash with KeyError
    r116_alias = o116.execute({"action": "foldseek_search", "sequence": "TTCCPSIVARSNFNVCRLPGTPEAICATYTGCIIIPGATCPGDYAN", "database": "both"})
    assert r116_alias["ok"] is True and r116_alias["result"]["tasks_run"] == 2
    r114_err = o114.execute({"action": "thermo_cycles", "t_hot_k": 200.0, "t_cold_k": 400.0})
    assert r114_err["ok"] is False and r114_err["verifier_status"] == "EXEC_FAIL"
    assert "exact_value" in r114_err and "summary" in r114_err and r114_err["exact_value"]
    orch_src = (REPO / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8")
    assert 'dyn_res["exact_value"]' not in orch_src and 'dyn_res["summary"]' not in orch_src
