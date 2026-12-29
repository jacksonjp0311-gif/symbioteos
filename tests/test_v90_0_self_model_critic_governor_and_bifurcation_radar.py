"""SymbioteOS v90.0 Pure-CPU Tests: Self-Model Precision, Zero-Prune/Anti-Tree-Split
DFlash-2 Flags, Two-Axis 1-alpha/F_inv Bifurcation Radar, and Closed Critic-Governor Loop.

Strictly 0.0 MB GPU VRAM. Zero cortex_lab imports. Strictly zero AI dashes.
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.organ63_hardware_governor import Organ63HardwareGovernor
from symbioteos.core.speculative_bifurcation_radar import (
    SpeculativeBifurcationRadar,
    normalize_radar_domain,
)
from symbioteos.qwen4_client import build_llama_server_cmd

REPO = Path(__file__).resolve().parent.parent


def test_v90_self_model_precision_fixes_all_five_slips():
    disp = (REPO / "symbioteos" / "organ_dispatcher.py").read_text(encoding="utf-8")
    # 1. Organ 109 present in both static prompt and VERIFIED_SELF_MANIFEST
    assert ("Organs 1-109" in CORE_STATIC_SYSTEM_PROMPT or "Organs 1-111" in CORE_STATIC_SYSTEM_PROMPT)
    assert "O109" in CORE_STATIC_SYSTEM_PROMPT
    assert "O109=Organ109_GaugeHolonomyProbe" in disp
    # 2. Law 29 WireGuard explicitly disambiguated from VPN
    assert "NOT the WireGuard VPN protocol" in CORE_STATIC_SYSTEM_PROMPT
    assert "NOT VPN" in disp
    # 3. k=8 explicitly described as active MoE experts of 256, not batch size
    assert "k=8 active MoE experts of 256" in CORE_STATIC_SYSTEM_PROMPT
    assert "k=8 active MoE experts of 256" in disp
    # 4. F16 KV > Q8_0 on Radeon 8060S Vulkan (no stale Q8_0 KV in O63 manifest)
    assert "F16 KV" in CORE_STATIC_SYSTEM_PROMPT
    assert "Qwen4 -c 32768 Q8_0 KV" not in disp
    # 5. Mamba-370M GPT-NeoX 50K tokenizer witness note
    assert "GPT-NeoX 50K" in CORE_STATIC_SYSTEM_PROMPT
    assert "GPT-NeoX 50K" in disp


def test_v90_dflash2_zero_prune_and_anti_tree_split_flags(tmp_path: Path):
    draft = tmp_path / "dflash2-Qwen4-35B-A3B-Q8_0.gguf"
    draft.write_bytes(b"GGUF_STUB")
    cmd, meta = build_llama_server_cmd(
        srv_exe="llama-server.exe",
        model_gguf="Qwen4-35B-A3B.gguf",
        port=18790,
        slot_cache_dir=tmp_path / "slots",
        draft_gguf=draft,
        env={},
    )
    assert meta["dflash2_active"] is True
    assert meta["spec_n_max"] == 3
    assert meta["spec_p_min"] == 0.0
    assert meta["spec_p_split"] == 0.0
    assert "--spec-draft-p-min" in cmd and cmd[cmd.index("--spec-draft-p-min") + 1] == "0.00"
    assert "--spec-draft-p-split" in cmd and cmd[cmd.index("--spec-draft-p-split") + 1] == "0.00"


def test_v90_two_axis_bifurcation_radar_and_logprobs_tax_skip():
    radar = SpeculativeBifurcationRadar()
    assert normalize_radar_domain("math_exact") == "math"
    assert normalize_radar_domain("factual_qa", "CASUAL") == "prose"

    # 1. Flat Geodesic Sprint (high alpha, zero holonomy)
    s1 = radar.observe_turn(spec_alpha=0.78, decode_tps=74.5, domain="math_exact", f_holonomy=0.0, on_ac=True)
    assert s1["regime"] == "FLAT_GEODESIC_SPRINT"
    assert s1["rejection"] == 0.22

    # 2. Branching Creative Flow (low alpha, zero holonomy)
    s2 = radar.observe_turn(spec_alpha=0.28, decode_tps=46.0, domain="factual_qa", register="CASUAL", f_holonomy=0.0, on_ac=False)
    assert s2["regime"] == "BRANCHING_CREATIVE_FLOW"

    # 3. Flat Confident Trap (high alpha, high F_inv holonomy!)
    s3 = radar.observe_turn(spec_alpha=0.75, decode_tps=71.0, domain="math_exact", f_holonomy=0.45, on_ac=True)
    assert s3["regime"] == "FLAT_CONFIDENT_TRAP"
    assert s3["policy"] == "ESCALATE_DETERMINISTIC_CPU_VERIFIER"

    # 4. Logprobs tax skip: allowed ONLY on clean Hop-0 verified non-security DFlash-2 turns
    assert radar.should_skip_whitebox_logprobs(
        force_logprobs=False,
        wire_hijack=False,
        epistemic_badge="VERIFIED",
        sheaf_obstructed=False,
        is_audit_query=False,
        hop_think=False,
        dflash2_active=True,
        hop0_verified=True,
    ) is True
    assert radar.should_skip_whitebox_logprobs(
        force_logprobs=False,
        wire_hijack=True,
        epistemic_badge="VERIFIED",
        sheaf_obstructed=False,
        is_audit_query=False,
        hop_think=False,
        dflash2_active=True,
        hop0_verified=True,
    ) is False

    snap = radar.snapshot()
    assert snap["turns_observed"] == 3
    assert snap["flat_confident_traps_caught"] == 1
    assert snap["logprobs_tax_skips_total"] == 1
    assert snap["ac_mean_alpha"] is not None and snap["dc_mean_alpha"] is not None


def test_v90_closed_critic_governor_feedback_loop():
    gov = Organ63HardwareGovernor()
    # High quality + geodesic on battery DC -> battery_concise_pacing ON & RELAX_GEODESIC
    s_dc = gov.record_critic_and_speculative_feedback(
        critic_quality=0.88,
        sheaf_energy=0.18,
        spec_alpha=0.65,
        kappa_spec=0.1,
        gauge_regime="FLAT_GEODESIC_SPRINT",
        on_ac=False,
    )
    snap_dc = gov.sample(power_override={"on_ac": False, "battery_pct": 70, "charging": False})
    cg_dc = snap_dc["critic_governor_loop"]
    assert cg_dc["closed_loop_active"] is True
    assert cg_dc["escalation_bias"] == "RELAX_GEODESIC"
    assert cg_dc["battery_concise_pacing"] is True
    assert snap_dc["dc_spec_alpha_mean"] == 0.65

    # Low critic quality / flat confident trap -> TIGHTEN_VERIFY & disables concise battery shortcut
    gov.record_critic_and_speculative_feedback(
        critic_quality=0.52,
        sheaf_energy=0.72,
        spec_alpha=0.74,
        kappa_spec=0.0,
        gauge_regime="FLAT_CONFIDENT_TRAP",
        on_ac=False,
    )
    snap_tight = gov.sample(power_override={"on_ac": False, "battery_pct": 70, "charging": False})
    assert snap_tight["critic_governor_loop"]["escalation_bias"] == "TIGHTEN_VERIFY"
    assert snap_tight["critic_governor_loop"]["battery_concise_pacing"] is False
    _ = s_dc
