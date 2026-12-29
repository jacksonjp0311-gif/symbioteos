"""SymbioteOS v92.0 Pure-CPU Tests: Organ 110 Silicon/Circuits/EE Lab, Organ 111
Clinical Physiology/Pharmacology/Neuro Lab, Longitudinal Regression Ledger,
111-Organ Coverage Auditor, Relevance-Gated Blackboard, Contention-Immune Organ 63,
Adaptive Domain Law 38 Hysteresis & Science Vault Expansion.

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
from symbioteos.core.longitudinal_bench_and_coverage import (
    LongitudinalBenchmarkLedger,
    audit_organ_coverage_and_dormancy,
)
from symbioteos.core.organ103_bio_network import (
    DEFAULT_SYNERGY_PRIORS,
    ORGAN_RECEPTOR_PROFILES,
    READONLY_REFLEX_ORGANS,
)
from symbioteos.core.organ108_info_game_topology_lab import Organ108InfoGameTopologyLab
from symbioteos.core.organ110_silicon_circuits_ee_lab import Organ110SiliconCircuitsEELab
from symbioteos.core.organ111_clinical_physiology_neuro_lab import Organ111ClinicalPhysiologyNeuroLab
from symbioteos.core.organ63_hardware_governor import Organ63HardwareGovernor
from symbioteos.core.organ68_routing_meta_observer import Organ68RoutingMetaObserver
from symbioteos.core.organ_registry import OrganRegistry
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS
from symbioteos.core.turn_blackboard import TypedTurnBlackboard

REPO = Path(__file__).resolve().parent.parent


def test_v92_organ110_silicon_circuits_ee_lab_exact():
    o110 = Organ110SiliconCircuitsEELab()

    # 1. DC MNA: 12V driving 1k series into two parallel 2k resistors (=1k) -> V2 = 6.0 V exact!
    dc = o110.execute({"action": "dc_nodal"})
    assert dc["ok"] is True and dc["verifier_status"] == "EXACT_VERIFIED"
    assert dc["result"]["node_voltages_v"]["V1"] == pytest.approx(12.0, abs=1e-5)
    assert dc["result"]["node_voltages_v"]["V2"] == pytest.approx(6.0, abs=1e-5)
    assert dc["result"]["conservation_verified"] is True

    # 2. AC RLC series resonance: L=1mH, C=100nF -> f0 = 1/(2*pi*1e-5) = 15915.4943 Hz
    rlc = o110.execute({"action": "rlc_ac", "r_ohm": 50.0, "l_henry": 1e-3, "c_farad": 100e-9})
    assert rlc["ok"] is True
    assert rlc["result"]["resonant_freq_hz"] == pytest.approx(15915.4943, rel=1e-4)
    assert rlc["result"]["q_factor"] == pytest.approx(2.0, rel=1e-4)
    assert rlc["result"]["impedance_mag_ohm"] == pytest.approx(50.0, rel=1e-4)

    # 3. MOSFET saturation + CMOS power + thermal
    cmos = o110.execute({"action": "mosfet_cmos", "v_gs": 1.0, "v_ds": 0.85, "v_th": 0.35})
    assert cmos["ok"] is True and cmos["result"]["mosfet_region"] == "SATURATION"
    assert cmos["result"]["cmos_total_power_w"] > 0.0

    # 4. Silicon Roofline (Radeon 8060S memory-bandwidth bound single-token decode)
    roof = o110.execute({"action": "roofline_silicon", "peak_tflops": 59.4, "mem_bw_gb_s": 256.0})
    assert roof["ok"] is True and roof["result"]["bottleneck_regime"] == "MEMORY_BANDWIDTH_BOUND"
    assert roof["result"]["attainable_decode_tok_s"] > 50.0

    # 5. Shannon-Hartley + ADC SQNR (12-bit = 74.0 dB)
    comms = o110.execute({"action": "comms_adc", "bandwidth_hz": 20e6, "snr_db": 30.0, "adc_bits": 12})
    assert comms["ok"] is True
    assert comms["result"]["adc_ideal_sqnr_db"] == pytest.approx(74.0, abs=0.05)
    assert comms["result"]["shannon_capacity_mbps"] > 190.0


def test_v92_organ111_clinical_physiology_neuro_lab_exact():
    o111 = Organ111ClinicalPhysiologyNeuroLab()

    # 1. PK/PD: CL=4 L/hr, Vd=40 L -> ke=0.1/hr, t_1/2 = 6.9315 hr
    pk = o111.execute({"action": "pk_pd", "dose_mg": 500.0, "vd_l": 40.0, "cl_l_hr": 4.0})
    assert pk["ok"] is True and pk["educational_modeling_only"] is True
    assert pk["result"]["half_life_hr"] == pytest.approx(6.9315, rel=1e-3)

    # 2. ABG + Poiseuille: HCO3=24, PaCO2=40 -> pH=7.40; radius_ratio=0.8 -> 1/0.8^4 = 2.4414x
    abg = o111.execute({"action": "abg_cardiopulm", "hco3_meq_l": 24.0, "paco2_mmhg": 40.0, "radius_ratio": 0.80})
    assert abg["ok"] is True
    assert abg["result"]["arterial_ph"] == pytest.approx(7.401, abs=0.01)
    assert abg["result"]["poiseuille_resistance_multiplier"] == pytest.approx(2.4414, rel=1e-3)

    # 3. Diagnostic Bayes base-rate trap: Se=0.95, Sp=0.90, Prev=0.01 -> PPV = 0.08756
    epi = o111.execute({"action": "bayes_epi", "sensitivity": 0.95, "specificity": 0.90, "prevalence": 0.01, "beta": 0.4, "gamma": 0.1})
    assert epi["ok"] is True
    assert epi["result"]["diagnostic_ppv"] == pytest.approx(0.08756, abs=1e-3)
    assert epi["result"]["seir_r0"] == pytest.approx(4.0, abs=1e-4)
    assert epi["result"]["herd_immunity_threshold"] == pytest.approx(0.75, abs=1e-4)

    # 4. Neuro biophysics: GHK ~ -70 mV, Cable tau_m = 10 ms, STDP LTP > 0
    nb = o111.execute({"action": "neuro_biophysics", "stdp_dt_ms": 10.0})
    assert nb["ok"] is True
    assert -85.0 <= nb["result"]["ghk_resting_mv"] <= -55.0
    assert nb["result"]["cable_tau_m_ms"] == pytest.approx(10.0, rel=1e-3)
    assert nb["result"]["stdp_regime"] == "LTP_POTENTIATION"
    assert nb["result"]["lif_firing_rate_hz"] > 0.0


def test_v92_live_transcript_bugfixes_and_self_optimizing_ledger(tmp_path: Path):
    # 1. Relevance-gated cross-turn blackboard suppresses stale optical cavity echoes on unrelated turns
    bb = TypedTurnBlackboard()
    bb.begin_turn(1)
    bb.ingest_organ_result(
        {
            "organ": "Organ84_OpticsPhotonics",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": "g1=-0.5 g2=-0.5 cavity stable FSR=249.827 MHz",
            "g1": -0.5,
            "g2": -0.5,
            "g1_g2": 0.25,
            "cavity_stable": True,
            "free_spectral_range_mhz": 249.827,
        },
        hop=0,
    )
    bb.begin_turn(2)
    unrelated = bb.format_session_provenance(user_message="Are you alive or conscious when we talk deeply?")
    assert unrelated == ""
    related = bb.format_session_provenance(user_message="Check the optical cavity stability again.")
    assert "Organ84_OpticsPhotonics" in related
    prov_ask = bb.format_session_provenance(user_message="Where did that number from the previous turn come from?")
    assert "Organ84_OpticsPhotonics" in prov_ask

    # 2. Contention-immune Organ 63 AC baseline rejects GPU-contended 14.2 tok/s turns
    gov = Organ63HardwareGovernor()
    for tps in (62.0, 64.0, 66.0):
        gov.observe_turn_performance(tok_s=tps, on_ac=True, external_gpu_contended=False)
    gov.observe_turn_performance(tok_s=14.2, on_ac=True, external_gpu_contended=True)
    snap = gov.sample(power_override={"on_ac": True, "battery_pct": 85, "charging": True})
    assert snap["ac_baseline_tok_s"] == pytest.approx(64.0, abs=0.5)

    # 3. Adaptive Domain-Aware Law 38 Hysteresis: EXPLORATORY widens to [0.40, 0.46], FORMAL tightens to [0.48, 0.52]
    obs = Organ68RoutingMetaObserver()
    h_exp = obs.apply_law38_hysteresis(0.44, domain="EXPLORATORY")
    assert h_exp["cautious_latched"] is False and h_exp["band"] == "[0.40, 0.46]"
    h_form = obs.apply_law38_hysteresis(0.47, domain="FORMAL")
    assert h_form["cautious_latched"] is True and h_form["band"] == "[0.48, 0.52]"

    # 4. Longitudinal Benchmark Ledger records SHA-256 entries & detects regressions cleanly
    led = LongitudinalBenchmarkLedger(tmp_path / "bench.json")
    e1 = led.record_run(version="91.0.0", decode_tok_s=68.0, spec_alpha=0.80, slot1_cos=1.0, ece=0.015, tests_passed=418)
    e2 = led.record_run(version="92.0.0", decode_tok_s=70.5, spec_alpha=0.82, slot1_cos=1.0, ece=0.014, tests_passed=421)
    assert e1["regression_detected"] is False and e2["regression_detected"] is False
    e3 = led.record_run(version="92.1.0-bad", decode_tok_s=40.0, slot1_cos=0.98, ece=0.05)
    assert e3["regression_detected"] is True
    assert led.verify_integrity()["ok"] is True


def test_v92_registry_topology_science_vault_and_prompt_diet():
    assert int(__version__.split(".")[0]) >= 92
    assert float(SYMBIOTE_VERSION_SHORT) >= 92.0

    # Prompt diet ceiling <= 800 est tokens + exact self-model precision facts
    assert len(CORE_STATIC_SYSTEM_PROMPT) / 4.0 <= 800.0
    assert "16C/32T" in CORE_STATIC_SYSTEM_PROMPT
    assert "soldered LPDDR5X-8000" in CORE_STATIC_SYSTEM_PROMPT
    assert "Slot-1 2048-d embd locked" in CORE_STATIC_SYSTEM_PROMPT
    assert "1-alpha DFlash-2 reject" in CORE_STATIC_SYSTEM_PROMPT
    assert "O110" in CORE_STATIC_SYSTEM_PROMPT and ("O111" in CORE_STATIC_SYSTEM_PROMPT or "O110-O115" in CORE_STATIC_SYSTEM_PROMPT)

    # Zero-Trust OrganRegistry >=46 manifests + Organ 110/111 + 0 cycles + exact READONLY parity
    reg = OrganRegistry()
    snap = reg.boot()
    assert snap["ok"] is True
    assert snap["total_manifests"] >= 46
    assert snap["cycles_detected"] == []
    assert reg.readonly_reflex_organs() == READONLY_REFLEX_ORGANS
    assert "Organ110_SiliconCircuitsEELab" in reg.manifests
    assert "Organ111_ClinicalPhysiologyNeuroLab" in reg.manifests

    # Coverage auditor works deterministically
    cov = audit_organ_coverage_and_dormancy(reg)
    assert cov["ok"] is True and cov["total_registered_organs"] >= 46

    # Organ 108 Simplicial Connectome stays beta_0 == 1 with 0 orphans after adding O110 & O111
    o108 = Organ108InfoGameTopologyLab()
    names = [p["organ"] for p in ORGAN_RECEPTOR_PROFILES]
    syn = {}
    for a, b, w in DEFAULT_SYNERGY_PRIORS:
        syn.setdefault(a, {})[b] = w
    topo = o108.audit_organ_ecosystem_topology(receptors=names, synergy=syn)
    assert topo["ok"] is True
    assert topo["betti_0"] == 1
    assert topo["isolated_orphans"] == []
    assert topo["cohesive"] is True

    # Science vault expanded to 14 authoritative packs
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 14

    # Zero AI dashes & zero cortex_lab imports across all new v92 modules
    for fp in (
        REPO / "symbioteos" / "core" / "organ110_silicon_circuits_ee_lab.py",
        REPO / "symbioteos" / "core" / "organ111_clinical_physiology_neuro_lab.py",
        REPO / "symbioteos" / "core" / "longitudinal_bench_and_coverage.py",
        REPO / "symbioteos" / "core" / "science_vault_seed.py",
        REPO / "symbioteos" / "core" / "turn_blackboard.py",
        REPO / "symbioteos" / "core" / "organ68_routing_meta_observer.py",
    ):
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash in {fp.name}"
        assert "import cortex_lab" not in txt and "from cortex_lab" not in txt
