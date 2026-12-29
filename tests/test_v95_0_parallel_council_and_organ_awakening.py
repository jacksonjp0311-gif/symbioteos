"""SymbioteOS v95.0 Pure-CPU Tests: Parallel Hop-0 Multi-Organ Council,
51/51 Bio-Net Receptor Awakening, Organ 52 Autonomic vs Callable Metabolism,
Canonical Alias Resolution, Single-ProstT5 Dual-DB Acceleration, O110-O112 NL
Parameter Extraction, and Portal Council Spine Uniqueness (0.0 MB GPU VRAM).
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

import pytest

from symbioteos import __version__
from symbioteos.core.cognitive_bus_64d import (
    BUILTIN_TOOL_SCHEMAS,
    CORE_STATIC_SYSTEM_PROMPT,
    DynamicOrganSchemaRouter,
)
from symbioteos.core.law35_mti_interruption import plan_polymath_hop0_council
from symbioteos.core.organ103_bio_network import (
    DEFAULT_SYNERGY_PRIORS,
    ORGAN_RECEPTOR_PROFILES,
)
from symbioteos.core.organ108_info_game_topology_lab import Organ108InfoGameTopologyLab
from symbioteos.core.organ110_silicon_circuits_ee_lab import Organ110SiliconCircuitsEELab
from symbioteos.core.organ111_clinical_physiology_neuro_lab import Organ111ClinicalPhysiologyNeuroLab
from symbioteos.core.organ112_control_robotics_aero_lab import Organ112ControlRoboticsAeroLab
from symbioteos.core.organ116_structural_proteomics_fold_lab import (
    Organ116StructuralProteomicsFoldLab,
    run_external_foldseek_multi_search,
)
from symbioteos.core.organ52_recursive_self_model import (
    AUTONOMIC_ALWAYS_ON_ORGANS,
    Organ52RecursiveSelfModel,
)
from symbioteos.core.organ_registry import OrganRegistry

REPO = Path(__file__).resolve().parents[1]


def test_v95_full_51_bionet_awakening_schema_coverage_and_autonomic_metabolism(tmp_path: Path):
    assert tuple(int(x) for x in __version__.split(".")[:3]) >= (95, 0, 0)

    # 1. 51/51 registered organs have Bio-Net receptor profiles and form 1 cohesive component (beta_0 == 1, 0 orphans)
    reg = OrganRegistry()
    snap = reg.boot()
    assert snap["ok"] is True and snap["total_manifests"] >= 51
    bionet_names = {p["organ"] for p in ORGAN_RECEPTOR_PROFILES}
    missing = set(reg.manifests.keys()) - bionet_names
    assert missing == set(), f"Missing Bio-Net receptors: {sorted(missing)}"

    o108 = Organ108InfoGameTopologyLab()
    syn = {}
    for a, b, w in DEFAULT_SYNERGY_PRIORS:
        syn.setdefault(a, {})[b] = w
    topo = o108.audit_organ_ecosystem_topology(receptors=sorted(bionet_names), synergy=syn)
    assert topo["ok"] is True and topo["betti_0"] == 1 and topo["isolated_orphans"] == []

    # 2. Organ109_GaugeHolonomyProbe is wired into BUILTIN_TOOL_SCHEMAS and GLOBAL_IGNITION widens max_tools to 8
    bus_names = {e.name for e in BUILTIN_TOOL_SCHEMAS}
    assert "Organ109_GaugeHolonomyProbe" in bus_names
    assert len(CORE_STATIC_SYSTEM_PROMPT) / 4.0 <= 800.0
    diet = DynamicOrganSchemaRouter.select_schemas(
        "Verify ML-KEM-1024 PBFT consensus, Carnot 80% heat engine, Black-Scholes Greeks, Kelly criterion, "
        "Kabsch RMSD ProstT5 PDB protein fold, and SO(3) gauge holonomy curvature.",
        bio_ignition={"quorum_state": "GLOBAL_IGNITION", "recommended_max_tools": 6, "bound_details": []},
        max_tools=6,
    )
    assert len(diet["selected_tools"]) >= 7

    # 3. Organ 52 separates AUTONOMIC_ALWAYS_ON (never mislabeled DORMANT) from ON_DEMAND_CALLABLE
    o52 = Organ52RecursiveSelfModel(state_path=tmp_path / "o52.json")
    o52.turns_observed = 50
    o52.record_organ_invocation("Organ113_CryptoPQCSystemsLab", verified=True)
    m_snap = o52.snapshot()
    met = m_snap["organ_metabolism"]
    for anm in AUTONOMIC_ALWAYS_ON_ORGANS:
        assert met[anm]["mode"] == "AUTONOMIC_ALWAYS_ON"
        assert met[anm]["status"] == "AUTONOMIC_LIVE"
        assert met[anm]["autonomic_ticks"] == 50
    assert met["Organ113_CryptoPQCSystemsLab"]["mode"] == "ON_DEMAND_CALLABLE"
    assert met["Organ113_CryptoPQCSystemsLab"]["status"] == "ACTIVE"
    assert m_snap["metabolism_summary"]["autonomic_live_count"] == len(AUTONOMIC_ALWAYS_ON_ORGANS)


def test_v95_dependency_ordered_hop0_council_and_o110_o112_nl_params(tmp_path: Path):
    # 1. Dependency-ordered Hop-0 Council puts Tier-0 pure-CPU (O113, O114, O115) BEFORE Tier-1 external-DB (O116)
    prompt = (
        "1. Blind Protein ID: TTCCPSIVARSNFNVCRLPGTPEAICATYTGCIIIPGATCPGDYAN search PDB and Swiss-Prot via ProstT5 "
        "and run Kabsch RMSD, TM-score, LDDT, allosteric hinge, binding pocket audit. "
        "2. Thermal & Structural: 75% thermally efficient power cycle between Th = 800 K and Tc = 300 K; "
        "plane stress sx = 180 MPa, sy = -50 MPa, txy = 60 MPa, yield strength 320 MPa. "
        "3. Post-Quantum: ML-KEM-1024 q = 3329 primality and 11-node PBFT tolerating f = 4 Byzantine faults. "
        "4. Risk: Black-Scholes European call option (S = 120, K = 130, T = 0.25 yr, r = 5%, sigma = 40%) and Kelly p = 0.58, b = 1.8."
    )
    council = plan_polymath_hop0_council(prompt, max_organs=4)
    orgs = [c["organ"] for c in council]
    assert len(council) == 4
    assert "Organ113_CryptoPQCSystemsLab" in orgs
    assert "Organ114_StructuralMechThermalLab" in orgs
    assert "Organ115_QuantEconRiskMechanismLab" in orgs
    assert orgs[-1] == "Organ116_StructuralProteomicsFoldLab"
    assert [c["tier"] for c in council] == [0, 0, 0, 1]

    # 2. Organ 110, 111, 112 extract real prompt numbers via context_text instead of running hardcoded defaults
    o110 = Organ110SiliconCircuitsEELab()
    r110 = o110.execute(
        {"action": "comms_adc"},
        context_text="Compute Shannon-Hartley capacity for bandwidth = 50 MHz, SNR = 20 dB, and a 16-bit ADC.",
    )
    assert r110["ok"] is True
    assert r110["result"]["adc_ideal_sqnr_db"] == pytest.approx(6.02 * 16 + 1.76, abs=0.2)

    o111 = Organ111ClinicalPhysiologyNeuroLab()
    r111 = o111.execute(
        {"action": "bayes_epi"},
        context_text="Diagnostic test has sensitivity = 98%, specificity = 95%, prevalence = 2%.",
    )
    assert r111["ok"] is True
    expected_ppv = (0.98 * 0.02) / (0.98 * 0.02 + 0.05 * 0.98)
    assert r111["result"]["diagnostic_ppv"] == pytest.approx(expected_ppv, abs=1e-3)

    o112 = Organ112ControlRoboticsAeroLab()
    r112 = o112.execute(
        {"action": "orbital_rocket"},
        context_text="Compute Tsiolkovsky delta-v for Isp = 450 s, m0 = 200,000 kg, mf = 20,000 kg.",
    )
    assert r112["ok"] is True
    assert r112["result"]["tsiolkovsky_delta_v_m_s"] > 10000.0

    # 3. Single-ProstT5 multi-DB search gracefully falls back cleanly when DB folder is empty (dormant mode)
    multi_dormant = run_external_foldseek_multi_search(
        query_fasta_seq="MQIFVKTLTGKTITLEVEPSDTIENVKAKIQDKEGIPPDQQRLIFAGKQLEDGRTLSDYNIQKESTLHLVLRLRGG",
        databases=("pdb", "swissprot"),
        db_dir=tmp_path / "no_db",
    )
    assert len(multi_dormant) == 2
    assert all(m["status"] == "DORMANT_OPTIONAL_DB_NOT_INSTALLED" for m in multi_dormant)

    # 4. Canonical numeric alias resolver & portal council spine uniqueness locks
    disp_src = (REPO / "symbioteos" / "organ_dispatcher.py").read_text(encoding="utf-8")
    assert "_CANON_BY_NUM" in disp_src and '"79": "organ79_mathanalysis"' in disp_src
    app_js = (REPO / "symbioteos" / "portal" / "app.js").read_text(encoding="utf-8")
    assert "node.dataset.organ = orgKey" in app_js
    assert "Council T${payload.council_tier" in app_js
    assert len((REPO / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines()) < 800
    portal_html = (REPO / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8")
    assert len(portal_html.splitlines()) < 1000 and "<code>xray-diff</code>" in portal_html
