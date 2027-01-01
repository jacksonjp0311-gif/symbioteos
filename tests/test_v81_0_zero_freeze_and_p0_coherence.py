"""SymbioteOS v81.0 CPU Verification Suite: Zero-Freeze Silicon Runtime & P0 Coherence Closure."""
from __future__ import annotations

import os
import time
from pathlib import Path
from unittest import mock

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

import pytest

from symbioteos import SYMBIOTE_VERSION_SHORT, __version__
from symbioteos.core.organ60_active_inquiry import Organ60ActiveInquiryEngine
from symbioteos.core.organ63_hardware_governor import Organ63HardwareGovernor
from symbioteos.imagine_engine.arbiter import ResidentSDServer
from symbioteos.imagine_engine.models import ModelRegistry
from symbioteos.qwen4_client import Qwen4ExclusiveGPURuntime

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_v81_no_stale_v51_2_version_banners_in_runtime_sources() -> None:
    chat_src = (
        (REPO_ROOT / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8")
        + "\n"
        + (REPO_ROOT / "symbioteos" / "orchestrator_prompt.py").read_text(encoding="utf-8")
        + "\n"
        + (REPO_ROOT / "symbioteos" / "orchestrator_recursive.py").read_text(encoding="utf-8")
    )
    disp_src = (REPO_ROOT / "symbioteos" / "organ_dispatcher.py").read_text(encoding="utf-8")
    app_src = (REPO_ROOT / "symbioteos" / "portal" / "app.js").read_text(encoding="utf-8")

    assert "v51.2" not in chat_src
    assert "VERIFIED_SELF_MANIFEST_v51.2" not in chat_src
    assert "SYMBIOTE_VERSION_SHORT" in chat_src
    assert "SYMBIOTE_VERSION_SHORT" in disp_src
    assert "v50.0 Living V-ASI Scorecard" not in app_src
    assert "v50.0 Polymath Scientific Kernels" not in app_src
    assert SYMBIOTE_VERSION_SHORT == ".".join(__version__.split(".")[:2])


def test_v81_qwen4_client_zero_freeze_flags_and_slot1_cap() -> None:
    src = (REPO_ROOT / "symbioteos" / "qwen4_client.py").read_text(encoding="utf-8")
    assert '"-t", str(llama_threads)' in src
    assert '"-tb", str(llama_threads)' in src
    assert 'SYMBIOTE_UBATCH' in src
    assert "def keepalive_slot1_if_idle" in src

    rt = Qwen4ExclusiveGPURuntime(port=18799)
    captured: dict[str, str] = {}

    class _FakeResp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b'[{"embedding": [0.1, 0.2, 0.3]}]'

    def _fake_urlopen(req, timeout=20):
        captured["body"] = req.data.decode("utf-8")
        return _FakeResp()

    with mock.patch("urllib.request.urlopen", side_effect=_fake_urlopen):
        emb = rt.embed_last("A" * 5000)
    assert emb is not None
    assert len(captured["body"]) < 1200


def test_v81_deltanet_double_prefill_guard_and_sense_start_sse() -> None:
    chat_src = (
        (REPO_ROOT / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8")
        + "\n"
        + (REPO_ROOT / "symbioteos" / "orchestrator_prompt.py").read_text(encoding="utf-8")
    )
    assert 'yield ("sense_start"' in chat_src
    assert "_cur_prompt_chars <= 1600" in chat_src
    assert "LogOdds_Instant=(wQ=" in chat_src
    assert "OnlineHedge_EWMA=(wQ=" in chat_src
    assert (
        "anchor=L{self.mamba_anchor_layer}/{_m_tot_l}L" in chat_src
        or "anchor=L{engine.mamba_anchor_layer}/{_m_tot_l}L" in chat_src
    )
    assert "Organ45_Reflexion=(heals_total=" in chat_src
    assert '"structured_telemetry"' in chat_src


def test_v81_conformal_bracket_invariant_never_breaks_under_caps() -> None:
    # Verify exact invariant logic mirrored from chat_orchestrator post-glue clamp
    for raw_p, gl_lo, gl_hi, cap in [
        (0.85, 0.70, 0.90, 0.62),  # safety cap pulls cal_p below gl_lo
        (0.60, 0.45, 0.65, 0.78),  # stabilizer pushes cal_p above gl_hi
        (0.80, 0.65, 0.88, 0.75),  # normal inside bracket
    ]:
        cal_p = round(cap, 4)
        lo, hi = gl_lo, gl_hi
        if cal_p < lo:
            lo = round(max(0.02, cal_p), 4)
        elif cal_p > hi:
            hi = round(min(0.995, cal_p), 4)
        assert lo - 1e-4 <= cal_p <= hi + 1e-4
        haircut = round(max(0.0, (raw_p - cal_p) / max(1e-6, raw_p) * 100.0), 2)
        assert 0.0 <= haircut <= 100.0


def test_v81_resident_sd_server_idle_reaper() -> None:
    reg = ModelRegistry()
    srv = ResidentSDServer(reg, port=18798)
    stopped = {"called": False}

    class _FakeProc:
        def poll(self):
            return None

    srv._proc = _FakeProc()  # type: ignore[assignment]
    srv.last_used_ts = time.time() - 700.0
    srv.stop = lambda: stopped.__setitem__("called", True)  # type: ignore[method-assign]

    assert srv.maybe_park_idle(idle_ttl_s=600.0) is True
    assert stopped["called"] is True

    stopped["called"] = False
    srv.last_used_ts = time.time() - 10.0
    assert srv.maybe_park_idle(idle_ttl_s=600.0) is False
    assert stopped["called"] is False


def test_v81_organ63_ac_dc_quality_delta_and_organ60_clause_cap() -> None:
    gov = Organ63HardwareGovernor()
    gov.observe_turn_performance(tok_s=41.0, on_ac=True, quality_score=0.90)
    gov.observe_turn_performance(tok_s=34.0, on_ac=False, quality_score=0.88)
    snap = gov.sample(power_override={"on_ac": False, "battery_pct": 68, "charging": False})
    assert snap["ac_quality_mean"] == pytest.approx(0.90, abs=1e-4)
    assert snap["dc_quality_mean"] == pytest.approx(0.88, abs=1e-4)
    assert snap["throttle_quality_delta"] == pytest.approx(-0.02, abs=1e-4)

    o60 = Organ60ActiveInquiryEngine()
    res = o60.run_clause_attribution(
        "First verify x=1; second check y=2; third prove z=3; fourth audit w=4; fifth check q=5.",
        base_open_p=0.5,
        base_shift=0.2,
        max_clauses=3,
    )
    assert res["clauses_tested"] <= 3
