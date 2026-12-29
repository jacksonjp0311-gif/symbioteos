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
    assert int(__version__.split(".")[0]) >= 91
    assert float(SYMBIOTE_VERSION_SHORT) >= 91.0
    srv_lines = len((REPO / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines())
    idx_txt = (REPO / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8")
    dna_js = (REPO / "symbioteos" / "portal" / "dnalab.js").read_text(encoding="utf-8")
    assert srv_lines < 800, f"server.py exceeded 800 lines ({srv_lines})"
    assert len(idx_txt.splitlines()) < 1000
    assert "<code>xray-diff</code>" in idx_txt
    assert f"v{SYMBIOTE_VERSION_SHORT}" in idx_txt
    assert "shadowBlur" not in dna_js
    assert "bifurcation_radar" in dna_js

    for fp in (
        REPO / "symbioteos" / "core" / "speculative_bifurcation_radar.py",
        REPO / "symbioteos" / "core" / "organ63_hardware_governor.py",
        REPO / "symbioteos" / "core" / "organ109_gauge_holonomy.py",
        REPO / "symbioteos" / "qwen4_client.py",
        REPO / "symbioteos" / "dna_lab_routes.py",
        REPO / "symbioteos" / "portal" / "dnalab.js",
        REPO / "symbioteos" / "runtime_coherence.py",
    ):
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash in {fp.name}"
        assert "import cortex_lab" not in txt and "from cortex_lab" not in txt


def test_v91_idle_gpu_reaper_arbiter_wiring_and_external_contender_vitals():
    import time
    from symbioteos.runtime_coherence import RuntimeCoherenceMixin
    from symbioteos.imagine_engine.arbiter import ResidentSDServer
    from symbioteos.imagine_engine.models import ModelRegistry

    # 1. ResidentSDServer parks pre-warmed-but-unused server via _started_ts fallback
    reg = ModelRegistry()
    srv = ResidentSDServer(reg, port=18799)
    stopped = {"called": False}

    class _FakeProc:
        pid = 999991
        def poll(self):
            return None

    srv._proc = _FakeProc()  # type: ignore[assignment]
    srv.last_used_ts = 0.0
    srv._started_ts = time.time() - 700.0
    srv.stop = lambda: stopped.__setitem__("called", True)  # type: ignore[method-assign]
    assert srv.maybe_park_idle(idle_ttl_s=600.0) is True
    assert stopped["called"] is True

    # 2. RuntimeCoherenceMixin.park_idle_gpu_workers_once reaps arbiter.resident & arbiter.resident_hero
    class _FakeSrv:
        def __init__(self, running: bool = True, park_ok: bool = True) -> None:
            self._running = running
            self._park_ok = park_ok
            self.parked = False

        def is_running(self) -> bool:
            return self._running

        def maybe_park_idle(self, *, idle_ttl_s: float = 600.0) -> bool:
            if self._park_ok:
                self.parked = True
                return True
            return False

    class _FakeArbiter:
        lease_state = "IDLE"
        resident = _FakeSrv(True, True)
        resident_hero = _FakeSrv(True, True)

    class _FakeImagine:
        arbiter = _FakeArbiter()
        gallery = []

    class _FakeStudio:
        imagine = _FakeImagine()

    class _FakeEngine(RuntimeCoherenceMixin):
        def __init__(self) -> None:
            self.organ63_governor = Organ63HardwareGovernor()
            self._imagine_studio_inst = _FakeStudio()

    eng = _FakeEngine()
    # 3. Organ 63 sample_os_vitals accurately detects DUAL_HOT via im.arbiter.resident/resident_hero
    vit = eng.organ63_governor.sample_os_vitals(engine=eng)
    assert vit["imagine_state"] == "DUAL_HOT"
    assert isinstance(vit["external_gpu_contenders"], list)
    assert isinstance(vit["gpu_contention_warning"], str)
    assert vit["gpu_vram_mb"] == 0.0

    res = eng.park_idle_gpu_workers_once()
    assert "sd_server_flux" in res["parked"]
    assert "sd_server_hero" in res["parked"]
    assert _FakeArbiter.resident.parked is True
    assert _FakeArbiter.resident_hero.parked is True

    # 4. UI polling & 30fps DNA Lab throttle guards present
    app_js = (REPO / "symbioteos" / "portal" / "app.js").read_text(encoding="utf-8")
    dna_js = (REPO / "symbioteos" / "portal" / "dnalab.js").read_text(encoding="utf-8")
    http_py = (REPO / "symbioteos" / "http_routes.py").read_text(encoding="utf-8")
    chat_py = (REPO / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8")
    assert "_statusInFlight" in app_js
    assert "gpu_contention_warning" in app_js
    assert "elapsedMs >= 32" in dna_js
    assert '"/api/os/vitals' in http_py or "'\"GET /api/os/vitals HTTP/'" in http_py
    assert "DFLASH2_RADAR_FAST" in chat_py
    assert "_sparse_base_budget" in chat_py


def test_v91_periodic_full_attn_rank4_slot1_dflash2_z3_sleep_gate():
    import base64
    import hashlib
    import struct
    import zlib
    from symbioteos.core.cortex_sleep_gate import evaluate_sleep_candidate_gate
    from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel

    def _make_patch(tensor_names: list[str], *, max_rank: int = 4, max_eff_rank: float = 3.2, recipe: str = "periodic_full_attn_q_o_r4") -> dict:
        raw = struct.pack("<I", 2) + struct.pack("<II", 0, 5) + bytes([1, 2]) + bytes([0, 3])
        comp = zlib.compress(raw, level=9)
        b64 = base64.b64encode(comp).decode("ascii")
        tensors = {
            t: {
                "shape": [64, 64],
                "total_pairs": 4096,
                "flipped_pairs": 2,
                "flip_pct": 0.0488,
                "payload_b64": b64,
            }
            for t in tensor_names
        }
        body = {
            "format": "cortex.escherdiff.v1",
            "scales_shrunk": 0,
            "summary": {"tensors_count": len(tensors), "flip_pct": 0.0488},
            "metadata": {
                "model": "Qwen4-35B-A3B",
                "sleep_recipe": recipe,
                "max_rank": max_rank,
                "max_effective_rank": max_eff_rank,
                "deltanet_touched": 0,
                "moe_experts_touched": 0,
            },
            "tensors": tensors,
        }
        p = dict(body)
        p["patch_sha256"] = hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return p

    # 1. Z3 10-Invariant Fortress formally proves Slot-1 cos>=0.999 + DFlash-2 alpha + Periodic Rank<=4 lock
    k = Organ102FormalProofKernel()
    sec = k.prove_security_invariant()
    assert sec["ok"] is True and sec["proven"] is True and sec["verdict"] == "PROVEN_UNSAT"
    assert sec["invariants_checked"] == 10

    # 2. Clean Periodic Full-Attention q/o Rank-4 patch PASSES all 10 gates
    clean_p = _make_patch(["blk.3.attn_q.weight", "blk.35.attn_output.weight", "blk.39.attn_output.weight"])
    v_ok = evaluate_sleep_candidate_gate(
        candidate_label="qwen4_periodic_qo_r4_clean",
        escherdiff_payload=clean_p,
        expected_base_model="Qwen4-35B-A3B",
        crucible_pass_rate=0.98,
        ece_calibrated=0.015,
        slot1_cos=0.9996,
        dflash2_alpha_delta=-0.008,
        enforce_periodic_full_attn=True,
        max_rank=4,
    )
    assert v_ok["passed_all_gates"] is True
    assert v_ok["checks"]["6_escherdiff_anti_poisoning"]["periodic_full_attn_verified"] is True

    # 3. DeltaNet / non-periodic layer REJECTED
    bad_dn = _make_patch(["blk.2.ssm_out.weight", "blk.3.attn_q.weight"])
    v_dn = evaluate_sleep_candidate_gate(
        candidate_label="qwen4_bad_deltanet",
        escherdiff_payload=bad_dn,
        crucible_pass_rate=0.98,
        ece_calibrated=0.015,
        slot1_cos=0.9996,
        dflash2_alpha_delta=0.0,
        enforce_periodic_full_attn=True,
    )
    assert v_dn["passed_all_gates"] is False
    assert "6_escherdiff_anti_poisoning" in v_dn["failed_gates"]

    # 4. Slot-1 cosine drift < 0.999 REJECTED
    v_slot = evaluate_sleep_candidate_gate(
        candidate_label="qwen4_slot1_drift",
        escherdiff_payload=clean_p,
        crucible_pass_rate=0.98,
        ece_calibrated=0.015,
        slot1_cos=0.985,
        dflash2_alpha_delta=0.0,
        enforce_periodic_full_attn=True,
    )
    assert v_slot["passed_all_gates"] is False
    assert "4_slot1_and_highway_shield" in v_slot["failed_gates"]

    # 5. DFlash-2 acceptance drop > 0.03 REJECTED
    v_df = evaluate_sleep_candidate_gate(
        candidate_label="qwen4_dflash_drop",
        escherdiff_payload=clean_p,
        crucible_pass_rate=0.98,
        ece_calibrated=0.015,
        slot1_cos=0.9998,
        dflash2_alpha_delta=-0.06,
        enforce_periodic_full_attn=True,
    )
    assert v_df["passed_all_gates"] is False
    assert "4_slot1_and_highway_shield" in v_df["failed_gates"]

    # 6. Rank > 4 REJECTED
    bad_rank = _make_patch(["blk.35.attn_output.weight"], max_rank=8, max_eff_rank=6.2)
    v_rk = evaluate_sleep_candidate_gate(
        candidate_label="qwen4_over_rank",
        escherdiff_payload=bad_rank,
        crucible_pass_rate=0.98,
        ece_calibrated=0.015,
        slot1_cos=0.9998,
        dflash2_alpha_delta=0.0,
        enforce_periodic_full_attn=True,
        max_rank=4,
    )
    assert v_rk["passed_all_gates"] is False
    assert "6_escherdiff_anti_poisoning" in v_rk["failed_gates"]

    # 7. Organ 109 Holonomy Bundle v2 advertises the exact periodic_full_attn_q_o_r4 recipe
    o109 = Organ109GaugeHolonomyProbe()
    class _MinEng:
        qwen4 = None
        bifurcation_radar = None
        organ63_governor = None
        organ53_episodic = None
        organ92_telemetry = None
        topological_immune = None
    b = o109.export_holonomy_sleep_bundle(_MinEng())
    assert b["recommended_sleep_recipe"]["recipe"] == "periodic_full_attn_q_o_r4"
    assert b["recommended_sleep_recipe"]["max_rank"] == 4
    assert b["recommended_sleep_recipe"]["min_slot1_cos"] == 0.999
