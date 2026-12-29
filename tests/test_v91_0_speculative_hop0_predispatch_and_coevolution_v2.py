"""SymbioteOS v91.0 Pure-CPU Tests: Read-Only Hop-0 Speculative Organ Pre-Dispatch,
Co-Evolution Holonomy Bundle v2, Zero-Cross-Import & Release Parity.

Strictly 0.0 MB GPU VRAM. Zero cortex_lab imports. Strictly zero AI dashes.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos import SYMBIOTE_VERSION_SHORT, __version__
from symbioteos.core.organ103_bio_network import READONLY_REFLEX_ORGANS
from symbioteos.core.organ109_gauge_holonomy import (
    Organ109GaugeHolonomyProbe,
    compute_holonomy_bundle_sha256,
)
from symbioteos.core.organ63_hardware_governor import Organ63HardwareGovernor
from symbioteos.core.organ_registry import OrganRegistry
from symbioteos.core.speculative_bifurcation_radar import (
    SpeculativeBifurcationRadar,
    plan_readonly_hop0_predispatch,
)
from symbioteos.qwen4_client import Qwen4ExclusiveGPURuntime

REPO = Path(__file__).resolve().parent.parent


def test_v91_readonly_hop0_predispatch_allowlist_and_triggers():
    reg = OrganRegistry()
    reg.boot()
    ro_set = reg.readonly_reflex_organs()
    assert ro_set == READONLY_REFLEX_ORGANS

    # 1. Modular arithmetic -> Organ102_FormalProofKernel (read-only)
    p1 = plan_readonly_hop0_predispatch(
        "Compute exact 2^100 mod 97 and explain the modular reduction.",
        readonly_organs=ro_set,
    )
    assert p1 is not None
    assert p1["organ"] == "Organ102_FormalProofKernel"
    assert p1["organ"] in READONLY_REFLEX_ORGANS
    d1 = json.loads(p1["payload"])
    assert d1 == {"action": "prove_modular", "base": 2, "exp": 100, "mod": 97}

    # 2. Symmetric optical cavity -> Organ84_OpticsPhotonics (read-only)
    p2 = plan_readonly_hop0_predispatch(
        "Check symmetric optical cavity stability for R1 = R2 = 0.40 m and length L = 0.60 m.",
        readonly_organs=ro_set,
    )
    assert p2 is not None
    assert p2["organ"] == "Organ84_OpticsPhotonics"
    assert p2["organ"] in READONLY_REFLEX_ORGANS
    d2 = json.loads(p2["payload"])
    assert d2["R1_m"] == 0.4 and d2["L_m"] == 0.6

    # 3. Paul trap neutrality -> Organ102_FormalProofKernel (read-only)
    p3 = plan_readonly_hop0_predispatch(
        "Can an oscillating quadrupole Paul trap confine a neutral particle with z = 0?",
        readonly_organs=ro_set,
    )
    assert p3 is not None and p3["organ"] == "Organ102_FormalProofKernel"

    # 4. Security invariant -> Organ102_FormalProofKernel (read-only)
    p4 = plan_readonly_hop0_predispatch(
        "Run Organ102_FormalProofKernel prove_security_invariant and summarize.",
        readonly_organs=ro_set,
    )
    assert p4 is not None and p4["organ"] == "Organ102_FormalProofKernel"

    # 5. Strict allowlist enforcement: empty read-only set NEVER dispatches anything!
    assert plan_readonly_hop0_predispatch("Compute exact 2^100 mod 97.", readonly_organs=frozenset()) is None

    # 6. Creative image requests NEVER trigger Hop-0 formal pre-dispatch
    assert plan_readonly_hop0_predispatch("Draw a neon cyberpunk city with R1=R2=0.4 m and L=0.6 m.", readonly_organs=ro_set) is None


def test_v91_coevolution_holonomy_bundle_v2_and_release_parity():
    rt = Qwen4ExclusiveGPURuntime(port=18790)
    rt.record_timings(
        {
            "predicted_per_second": 46.2,
            "prompt_per_second": 710.0,
            "cache_n": 1800,
            "prompt_n": 200,
            "predicted_n": 140,
            "draft_n": 120,
            "draft_n_accepted": 32,
        },
        prompt_preview="Open architecture synthesis span",
    )
    radar = SpeculativeBifurcationRadar()
    radar.observe_turn(spec_alpha=0.2667, decode_tps=46.2, domain="prose", f_holonomy=0.0, on_ac=True)
    gov = Organ63HardwareGovernor()

    class _StubEngine:
        qwen4 = rt
        bifurcation_radar = radar
        organ63_governor = gov
        organ53_episodic = None
        organ92_telemetry = None
        topological_immune = None

    o109 = Organ109GaugeHolonomyProbe()
    bundle = o109.export_holonomy_sleep_bundle(_StubEngine())
    assert bundle["bundle_protocol_version"] == 2
    assert bundle["proposal_only"] is True
    assert bundle["human_approval_required"] is True
    assert bundle["bifurcation_radar"]["turns_observed"] == 1
    assert bundle["cospeculative_engine"]["low_alpha_spans_logged"] == 1
    assert bundle["bundle_sha256"] == compute_holonomy_bundle_sha256(bundle)

    # Version parity & hard engineering invariants
    assert __version__ == "91.0.0"
    assert SYMBIOTE_VERSION_SHORT == "91.0"
    srv_lines = len((REPO / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines())
    idx_txt = (REPO / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8")
    dna_js = (REPO / "symbioteos" / "portal" / "dnalab.js").read_text(encoding="utf-8")
    assert srv_lines < 800, f"server.py exceeded 800 lines ({srv_lines})"
    assert len(idx_txt.splitlines()) < 1000
    assert "<code>xray-diff</code>" in idx_txt
    assert "v91.0" in idx_txt
    assert "shadowBlur" not in dna_js
    assert "bifurcation_radar" in dna_js

    for fp in (
        REPO / "symbioteos" / "core" / "speculative_bifurcation_radar.py",
        REPO / "symbioteos" / "core" / "organ63_hardware_governor.py",
        REPO / "symbioteos" / "core" / "organ109_gauge_holonomy.py",
        REPO / "symbioteos" / "qwen4_client.py",
        REPO / "symbioteos" / "dna_lab_routes.py",
        REPO / "symbioteos" / "portal" / "dnalab.js",
    ):
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash in {fp.name}"
        assert "import cortex_lab" not in txt and "from cortex_lab" not in txt
