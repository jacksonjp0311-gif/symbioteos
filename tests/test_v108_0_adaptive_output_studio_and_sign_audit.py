"""
SymbioteOS v108.0 (Paper LVIII) Verification Suite:
Proof-Carrying Adaptive Output Studio, Offline KaTeX & Split-Pane Canvas,
Receipt-to-Visual Materialization, and SymPy Sign-Flip Auditing.

Strictly pure CPU (`0.0 MB` extra GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

import pytest

from symbioteos import SYMBIOTE_VERSION_SHORT, __version__
from symbioteos.core.adaptive_canvas_engine import latex_to_sympy_expr_str, verify_formula_safe
from symbioteos.core.adaptive_visual_compiler import (
    VISUAL_COMPILER_SCHEMA,
    compile_visual_from_receipt,
    compile_visuals_from_receipts,
)
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT, DynamicOrganSchemaRouter
from symbioteos.core.law35_mti_interruption import plan_polymath_hop0_council
from symbioteos.core.novel_equation_auditor import (
    _audit_zero_fault_substitution_and_monotonicity,
    audit_novel_equations_and_conjectures,
)
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS, recall_science_vault_fast
from symbioteos.recursive_agent_routes import handle_agents_get, handle_agents_post


REPO_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# 1. Pillar 1: Safe LaTeX -> SymPy Formula Verification (Zero eval(), 0 MB VRAM)
# ---------------------------------------------------------------------------

def test_v108_formula_verifier_exact_algebraic_identity():
    res = verify_formula_safe(r"$$\frac{(a+b)^2 - (a^2 + 2ab + b^2)}{1} = 0$$")
    assert res["ok"] is True
    assert res["verdict"] == "EXACT_ALGEBRAIC_IDENTITY"
    assert res["identity_holds"] is True
    assert len(res["proof_sha16"]) == 16
    assert res["gpu_vram_mb"] == 0.0


def test_v108_formula_verifier_numeric_carnot_and_mismatch():
    ok_res = verify_formula_safe(r"1 - \frac{300}{950}")
    assert ok_res["ok"] is True
    assert ok_res["verdict"] == "EXACT_NUMERIC_EVALUATED"
    assert abs(float(ok_res["numeric_value"]) - (1.0 - 300.0 / 950.0)) < 1e-6

    bad_res = verify_formula_safe(r"1 - \frac{300}{950} = 0.74")
    assert bad_res["ok"] is True
    assert bad_res["verdict"] == "NUMERIC_MISMATCH"
    assert bad_res["identity_holds"] is False


@pytest.mark.parametrize(
    "payload",
    [
        "__import__('os').system('echo pwn')",
        "eval('1+1')",
        "exec('x=1')",
        "open('/etc/passwd').read()",
        "subprocess.run(['cmd'])",
    ],
)
def test_v108_formula_verifier_blocks_rce_payloads(payload: str):
    res = verify_formula_safe(payload)
    assert res["ok"] is False
    assert res["verdict"] == "BLOCKED_FORBIDDEN_TOKEN"
    assert res["gpu_vram_mb"] == 0.0


def test_v108_latex_normalization_helpers():
    norm = latex_to_sympy_expr_str(r"\[\Delta F = \frac{1 - \alpha}{2\alpha} \cdot \sigma_0^2\]")
    assert "Delta" in norm and "alpha" in norm and "sigma_0**2" in norm


# ---------------------------------------------------------------------------
# 2. Pillar 3: Proof-Carrying Receipt-to-Visual Materialization (0 Extra Tokens)
# ---------------------------------------------------------------------------

def test_v108_visual_compiler_carnot_betz_hodge_phase_dbhub():
    receipts = [
        {
            "organ": "Organ114_StructuralMechThermalLab",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": "Carnot(Th=950K,Tc=300K)=0.6842 claimed=0.74 Brayton=0.482 Otto=0.564",
            "proof_sha16": "a1b2c3d4e5f60708",
        },
        {
            "organ": "Organ122_EnergyGridClimatePhysicsLab",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": "Betz limit 16/27=59.26% | claimed=64.0% VIOLATION",
            "proof_sha16": "1122334455667788",
        },
        {
            "organ": "Organ108_InfoGameTopologyLab",
            "verifier_status": "EXACT_VERIFIED",
            "infogame_result": {
                "hollow": {"norm_curl": 0.0, "norm_harm": 0.8165, "ipr": 0.72},
                "triangulated_local": {"norm_curl": 0.9129, "norm_harm": 0.0, "ipr": 0.68},
                "triangulated_global": {"norm_curl": 0.0, "norm_harm": 1.0, "ipr": 0.1667},
            },
            "proof_sha16": "9988776655443322",
        },
        {
            "organ": "Organ117_PhaseGaugeLatticeLab",
            "verifier_status": "EXACT_VERIFIED",
            "result": {"action": "engine_v10_intelligence_audit"},
            "proof_sha16": "abcdef0123456789",
        },
        {
            "organ": "OrganDBHub_LocalScienceIndex",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": "EGFR (P00533) -> ABL1 (P00519), CDK2 (P24941)",
            "proof_sha16": "fedcba9876543210",
        },
    ]
    for r in receipts:
        vis = compile_visual_from_receipt(r)
        assert vis is not None
        assert vis["schema"] == VISUAL_COMPILER_SCHEMA
        assert vis["proof_carrying"] is True
        assert len(vis["visual_sha16"]) == 16
        assert vis["gpu_vram_mb"] == 0.0

    # Batch cap & dedup
    batch = compile_visuals_from_receipts(receipts + [receipts[0]], max_visuals=3)
    assert len(batch) == 3
    assert len({v["title"] for v in batch}) == 3

    # Non-verified receipts never materialize proof-carrying visuals
    unver = compile_visual_from_receipt({"organ": "Organ114_StructuralMechThermalLab", "verifier_status": "EXEC_FAIL", "exact_value": "Carnot(Th=950K,Tc=300K)=0.6842"})
    assert unver is None


# ---------------------------------------------------------------------------
# 3. Pillar 4: SymPy Zero-Fault Substitution & Monotonicity Sign-Flip Auditor
# ---------------------------------------------------------------------------

def test_v108_auditor_catches_zero_fault_substitution_and_monotonicity_flip():
    bad_prose = (
        "Define the dimensionless risk index $R = M_{th} \\cdot M_{pbft} \\cdot (1 - FPR)$. "
        "At the zero-fault limit, when epsilon_thermal = 1, the factor (1 - epsilon_thermal) = 1. "
        "Furthermore, the stability index increases with FPR across all operating regimes."
    )
    findings = _audit_zero_fault_substitution_and_monotonicity(bad_prose)
    kinds = {f["kind"] for f in findings}
    assert "ZERO_FAULT_SUBSTITUTION_ERROR" in kinds
    assert "MONOTONICITY_SIGN_FLIP" in kinds

    full = audit_novel_equations_and_conjectures("Propose a risk index", bad_prose)
    assert full["ok"] is False
    assert full["findings_count"] >= 2
    assert full["gpu_vram_mb"] == 0.0


def test_v108_auditor_accepts_clean_zero_fault_limit_and_sign():
    good_prose = (
        "Define $R = M_{th} \\cdot M_{pbft} \\cdot (1 - FPR)$. "
        "When epsilon_thermal = 0, the factor (1 - epsilon_thermal) = 1. "
        "The index strictly decreases as FPR rises toward 1."
    )
    findings = _audit_zero_fault_substitution_and_monotonicity(good_prose)
    assert findings == []


# ---------------------------------------------------------------------------
# 4. Pillar 2 & 5: Offline Vendors, Budgets, Prompts, Science Vault & Routes
# ---------------------------------------------------------------------------

def test_v108_version_budgets_prompts_and_portal_hygiene():
    assert int(__version__.split(".")[0]) >= 108
    assert float(SYMBIOTE_VERSION_SHORT) >= 108.0

    # Static system prompt stays <= 800 tokens and enables LaTeX + adaptive fences
    toks = DynamicOrganSchemaRouter.estimate_tokens(CORE_STATIC_SYSTEM_PROMPT)
    assert toks <= 800, f"CORE_STATIC_SYSTEM_PROMPT exceeded 800 token ceiling: {toks}"
    assert "LaTeX" in CORE_STATIC_SYSTEM_PROMPT
    assert "mermaid" in CORE_STATIC_SYSTEM_PROMPT
    assert "without raw LaTeX" not in CORE_STATIC_SYSTEM_PROMPT

    # Portal line budget & XSS safety
    idx_txt = (REPO_ROOT / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8")
    assert len(idx_txt.splitlines()) < 1000
    assert "/static/vendor/katex/katex.min.js" in idx_txt
    assert "/static/vendor/mermaid/mermaid.min.js" in idx_txt
    assert "/static/adaptive_canvas.js" in idx_txt

    canvas_js = (REPO_ROOT / "symbioteos" / "portal" / "adaptive_canvas.js").read_text(encoding="utf-8")
    assert not re.search(r"\bnew\s+Function\s*\(", canvas_js)
    assert not re.search(r'onclick="[^"]*\$\{', canvas_js)
    assert "\u2014" not in canvas_js and "\u2013" not in canvas_js
    assert "htmlLabels: false" in canvas_js
    assert "convertForeignObjectToSvgText" in canvas_js
    assert "polishAlienwareMermaidSvg" in canvas_js

    # Organ 108 Hop-0 Hodge + IPR trigger & Science Vault Pack #27 + Pack #23 wire rate
    council_108 = plan_polymath_hop0_council("audit cohomological hodge h^1 and ipr hollow cycle")
    assert any(c.get("organ") == "Organ108_InfoGameTopologyLab" for c in council_108)
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 27
    recalled = recall_science_vault_fast("adaptive canvas katex mermaid proof carrying visual sympy verify", top_k=2)
    assert "27_v108_proof_carrying_adaptive_output_studio" in recalled
    pack23 = [d for d in SCIENCE_VAULT_DOCUMENTS if "23_" in d["path"]][0]
    assert "1.125" in pack23["text"]


def test_v108_canvas_http_routes_direct():
    class _FakeHandler:
        def __init__(self):
            self.headers = {"Host": "127.0.0.1:8789"}
            self.code = 0
            self.payload = None

        def _send_json(self, code, payload):
            self.code = code
            self.payload = payload

    class _FakeEngine:
        pass

    h_get = _FakeHandler()
    assert handle_agents_get(h_get, _FakeEngine(), "/api/canvas/vendors") is True
    assert h_get.code == 200
    assert h_get.payload["ok"] is True
    assert h_get.payload["offline_zero_cdn"] is True
    assert h_get.payload["katex_ready"] is True
    assert h_get.payload["mermaid_ready"] is True

    h_post = _FakeHandler()
    assert handle_agents_post(h_post, _FakeEngine(), "/api/canvas/verify_formula", {"latex": r"1 - \frac{300}{900} = \frac{2}{3}"}) is True
    assert h_post.code == 200
    assert h_post.payload["ok"] is True
    assert h_post.payload["verdict"] in ("EXACT_ALGEBRAIC_IDENTITY", "EXACT_NUMERIC_EQUALITY")

    h_vis = _FakeHandler()
    assert handle_agents_post(
        h_vis,
        _FakeEngine(),
        "/api/canvas/compile_visual",
        {"receipt": {"organ": "Organ122_EnergyGridClimatePhysicsLab", "verifier_status": "EXACT_VERIFIED", "exact_value": "Betz 16/27=59.26% claimed=64%"}},
    ) is True
    assert h_vis.code == 200
    assert h_vis.payload["count"] == 1
    assert h_vis.payload["visuals"][0]["proof_carrying"] is True


def test_v108_vendor_jail_resolver_nested_and_traversal():
    from symbioteos.http_routes import _offline_vendor_roots, _safe_resolve_vendor_rel

    vroot = next((r for r in _offline_vendor_roots() if (r / "katex" / "katex.min.js").is_file()), None)
    assert vroot is not None
    assert _safe_resolve_vendor_rel(vroot, "katex/katex.min.js") is not None
    assert _safe_resolve_vendor_rel(vroot, "katex/katex.min.css") is not None
    assert _safe_resolve_vendor_rel(vroot, "katex/fonts/KaTeX_Main-Regular.woff2") is not None
    assert _safe_resolve_vendor_rel(vroot, "mermaid/mermaid.min.js") is not None
    assert _safe_resolve_vendor_rel(vroot, "../etc/passwd") is None
    assert _safe_resolve_vendor_rel(vroot, "katex/../../etc/passwd") is None
    assert _safe_resolve_vendor_rel(vroot, "katex\\katex.min.js") is None

