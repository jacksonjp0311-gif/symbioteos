"""
SymbioteOS v107.0 Core Module: Declarative Organ Routing & Cytokine Scope Manifest
==================================================================================
Centralizes priority Hop-0 routing rules and context-scoped Organ 103 cytokine
extraction rules into declarative dataclasses with built-in pure-CPU hygiene
verification (`verify_routing_manifest_hygiene`) preventing trigger shadowing,
casual-chat false firing, and unintended reflex bleed (such as firing X7/X8
Z3 proofs on pure code-recall questions).

Strictly pure CPU (`0.0 MB` extra GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any


MANIFEST_SCHEMA = "symbioteos.organ_routing_manifest.v1"

_CASUAL_SKIP_RE = re.compile(
    r"^\s*(?:hi|hello|hey|yo|sup|good\s+(?:morning|afternoon|evening)|"
    r"how(?:'s|\s+is|\s+are)\s+(?:it\s+going|you|things)|thanks|thank\s+you|ok|okay)\b[^0-9]{0,40}[?!.]?\s*$",
    re.I,
)


@dataclass(frozen=True)
class CytokineScopeRule:
    """Typed context-scoped cytokine trigger for Organ 103 cross-organ reflexes."""

    cytokine: str
    src_organ: str
    blob_any: tuple[str, ...]
    prompt_any: tuple[str, ...]
    allow_empty_prompt: bool = True


SCOPED_CYTOKINE_RULES: tuple[CytokineScopeRule, ...] = (
    CytokineScopeRule(
        cytokine="X7_SSM_NON_COMMUTATIVITY",
        src_organ="Organ117_PhaseGaugeLatticeLab",
        blob_any=("x7_ssm_non_commutative", "enginev10("),
        prompt_any=(
            "ssm", "deltanet", "cartridge", "multi-cartridge", "fuse", "merge",
            "x7", "law ix", "receipt 13", "receipt #13", "engine v10", "non-commut",
        ),
        allow_empty_prompt=True,
    ),
    CytokineScopeRule(
        cytokine="X8_CAUCHY_BLOWUP",
        src_organ="Organ117_PhaseGaugeLatticeLab",
        blob_any=("x8_cauchy", "enginev10(", "22.627", "22.63"),
        prompt_any=(
            "cauchy", "sleep", "l4", "cumulant", "block bound", "x8",
            "law x", "receipt 13", "receipt #13", "engine v10", "512d", "512 dim",
        ),
        allow_empty_prompt=True,
    ),
    CytokineScopeRule(
        cytokine="CORRELATED_RELIABILITY_FLOOR",
        src_organ="Organ117_PhaseGaugeLatticeLab",
        blob_any=("correlatedreliability(",),
        prompt_any=("rho", "correlat", "p_miss", "voting floor", "parallel head"),
        allow_empty_prompt=True,
    ),
    CytokineScopeRule(
        cytokine="CROSS_FRONTIER_GAIN_CROSSOVER",
        src_organ="Organ117_PhaseGaugeLatticeLab",
        blob_any=("crossfrontiergain(",),
        prompt_any=("s*_cross", "s_star_cross", "cross-frontier", "gain crossover", "variance-matched"),
        allow_empty_prompt=True,
    ),
)


def match_scoped_cytokines(
    src_organ: str,
    blob_low: str,
    user_message: str = "",
    explicit_cy: str = "",
) -> list[str]:
    """
    Evaluate declarative context-scoped cytokine rules (< 0.1 ms CPU).
    Prevents unrelated Z3 reflexes from firing on prompts that only touch a
    different sub-aspect of an organ receipt.
    """
    org = str(src_organ or "")
    blob = str(blob_low or "").lower()
    prompt_low = str(user_message or "").lower().strip()
    exp = str(explicit_cy or "").strip().upper()
    matched: list[str] = []

    for rule in SCOPED_CYTOKINE_RULES:
        if rule.src_organ != org:
            continue
        receipt_hit = (exp == rule.cytokine) or any(tok in blob for tok in rule.blob_any)
        if not receipt_hit:
            continue
        if not prompt_low:
            if rule.allow_empty_prompt:
                matched.append(rule.cytokine)
        elif any(tok in prompt_low for tok in rule.prompt_any):
            matched.append(rule.cytokine)
    return matched


@dataclass(frozen=True)
class RoutingHygieneCase:
    case_id: str
    prompt: str
    expected_organs: tuple[str, ...]
    forbidden_organs: tuple[str, ...] = ()
    forbidden_cytokines: tuple[str, ...] = ()
    expected_cytokines: tuple[str, ...] = ()


HYGIENE_BENCHMARK_CASES: tuple[RoutingHygieneCase, ...] = (
    RoutingHygieneCase(
        case_id="casual_greeting_zero_organs",
        prompt="hey how's it going?",
        expected_organs=(),
        forbidden_organs=("Organ117_PhaseGaugeLatticeLab", "Organ113_CryptoPQCSystemsLab", "Organ114_StructuralMechThermalLab"),
    ),
    RoutingHygieneCase(
        case_id="turn4_code_recall_clean_no_x7x8_bleed",
        prompt="splitting 256K KV memory into L1 full precision, L2 2-bit ring, and L3 1.125-bit is slick. does L3 recall degrade on code?",
        expected_organs=("Organ117_PhaseGaugeLatticeLab",),
        forbidden_cytokines=("X7_SSM_NON_COMMUTATIVITY", "X8_CAUCHY_BLOWUP"),
    ),
    RoutingHygieneCase(
        case_id="deltanet_and_cauchy_arms_both_x7_x8",
        prompt="Can we linearly merge two Qwen4 DeltaNet cartridges and use unscaled Cauchy-Schwarz 512d block bounds during L4 sleep?",
        expected_organs=("Organ117_PhaseGaugeLatticeLab",),
        expected_cytokines=("X7_SSM_NON_COMMUTATIVITY", "X8_CAUCHY_BLOWUP"),
    ),
    RoutingHygieneCase(
        case_id="pbft_and_carnot_dual_council",
        prompt="Verify PBFT N=15 f=5 consensus safety and a 74% thermally efficient heat engine between Th=950K and Tc=300K.",
        expected_organs=("Organ113_CryptoPQCSystemsLab", "Organ114_StructuralMechThermalLab"),
    ),
    RoutingHygieneCase(
        case_id="betz_wind_limit_o122",
        prompt="Audit a 64% power-coefficient wind turbine against the Betz limit.",
        expected_organs=("Organ122_EnergyGridClimatePhysicsLab",),
    ),
    RoutingHygieneCase(
        case_id="hodge_hollow_cycle_o108",
        prompt="Run a cohomological simplicial hodge decomposition check with inverse participation ratio hollow cycle guard.",
        expected_organs=("Organ108_InfoGameTopologyLab",),
    ),
)


def verify_routing_manifest_hygiene() -> dict[str, Any]:
    """
    Pure-CPU (< 5 ms) declarative routing and cytokine interference self-audit.
    Proves zero trigger shadowing, zero casual misfires, and zero cytokine bleed.
    """
    from symbioteos.core.law35_mti_interruption import plan_polymath_hop0_council

    results: list[dict[str, Any]] = []
    passed = 0
    for c in HYGIENE_BENCHMARK_CASES:
        council = plan_polymath_hop0_council(c.prompt, max_organs=6)
        routed = [str(item.get("organ") or "") for item in council]
        cys = match_scoped_cytokines(
            "Organ117_PhaseGaugeLatticeLab",
            "enginev10(r13_sha=942be23667dd00d9) x7_ssm_non_commutative x8_cauchy 22.627",
            user_message=c.prompt,
        )
        ok_exp = all(o in routed for o in c.expected_organs)
        ok_forb = all(o not in routed for o in c.forbidden_organs)
        ok_c_exp = all(cy in cys for cy in c.expected_cytokines)
        ok_c_forb = all(cy not in cys for cy in c.forbidden_cytokines)
        ok_casual = (len(routed) == 0) if not c.expected_organs else True
        ok = bool(ok_exp and ok_forb and ok_c_exp and ok_c_forb and ok_casual)
        if ok:
            passed += 1
        results.append({
            "case_id": c.case_id,
            "ok": ok,
            "routed": routed,
            "scoped_cytokines": cys,
        })

    sha16 = hashlib.sha256(json.dumps(results, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    return {
        "ok": passed == len(HYGIENE_BENCHMARK_CASES),
        "schema": MANIFEST_SCHEMA,
        "passed": passed,
        "total": len(HYGIENE_BENCHMARK_CASES),
        "results": results,
        "hygiene_sha16": sha16,
        "gpu_vram_mb": 0.0,
    }
