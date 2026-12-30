"""
SymbioteOS v100.0 (Paper L) Pure-CPU Verification Suite:
Closed-Loop Self-Auditing Novel-Equation Critic (Safe-AST Inline Math,
5-Axis Dimensional Algebra, Tail-Bound/Budget-Cancellation Checks,
Symbol Domain Bleed, D2 LATS Self-Repair & 0.0% FPR Controls).
Strictly 0.0 MB Extra GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos import __version__
from symbioteos.core.artifact_trace_service import (
    ArtifactService,
    TraceRecorder,
    build_a2a_agent_card,
)
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.novel_equation_auditor import (
    audit_novel_equations_and_conjectures,
    format_dim_vector,
    safe_eval_numeric_expr,
)
from symbioteos.core.organ103_bio_network import READONLY_REFLEX_ORGANS
from symbioteos.core.organ113_crypto_pqc_systems_lab import Organ113CryptoPQCSystemsLab
from symbioteos.core.recursive_agent_engine import (
    Organ118RecursiveAgentOrchestrator,
    run_hostile_critic_gate,
)
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS

REPO = Path(__file__).resolve().parent.parent


def test_v100_novel_equation_auditor_catches_and_zero_fpr():
    # 1. Safe-AST evaluator accuracy & security
    assert abs(safe_eval_numeric_expr("ln(1 / 0.05)") - 2.99573227) < 1e-5
    assert abs(safe_eval_numeric_expr("(0.56 * 1.75 - 0.44) / 1.75") - (0.54 / 1.75)) < 1e-9
    assert safe_eval_numeric_expr("__import__('os').system('echo nope')") is None
    assert format_dim_vector((-1, -2, 2, 0, -1)) == "1/(bit * J)"

    # 2. Catches all 3 real v98.0 conjecture slips simultaneously
    draft_bad = (
        "- H^1_i: First Betti number of the binding-pocket cavity. Dimensionless integer.\n"
        "- D_K(i): Key sensitivity. Units: inverse bits (1/b).\n"
        "- E_verify: Verification energy. Units: Joules.\n"
        "- eta_Carnot: Carnot bound. Dimensionless in [0,1].\n"
        "- alpha_i: Shapley weight. Dimensionless in [0,1].\n"
        "PTS(i) = H^1_i * D_K(i) * alpha_i / (E_verify / eta_Carnot)\n"
        "Set p_inject = f*_Kelly / B so R_zero <= (1 - p_inject)^B ~ exp(-f*_Kelly).\n"
        "For false-negative rate delta = 0.05: B_critical = f*_Kelly / ln(1 / (1 - delta))\n"
        "Numeric check: k_rand = ln(1 / 0.05) = 0.0513.\n"
    )
    res = audit_novel_equations_and_conjectures("Audit epistemic gauge-symmetry breaking on PBFT swarm.", draft_bad)
    kinds = {f["kind"] for f in res["findings"]}
    assert res["ok"] is False
    assert "DIMENSIONAL_UNNORMALIZED_SCORE" in kinds
    assert "BOUND_LIMIT_INVERSION" in kinds
    assert "SYMBOL_DOMAIN_BLEED" in kinds
    assert "EQUATION_EVAL_MISMATCH" in kinds

    # 3. Additive dimensional collision (Joules + Watts)
    r_add = audit_novel_equations_and_conjectures(
        "Derive energy-power balance.",
        "- E_in: Energy. Units: Joules.\n- P_out: Power. Units: Watts.\nQ_tot = E_in + P_out\n",
    )
    assert r_add["ok"] is False and any(f["kind"] == "DIMENSIONAL_MISMATCH" for f in r_add["findings"])

    # 4. Clean negative controls (0.0% FPR!)
    clean_draft = (
        "- H^1_i: First Cech cohomology obstruction count. Dimensionless integer.\n"
        "- D_K(i): Key sensitivity. Units: inverse bits (1/b).\n"
        "- D_0: Reference sensitivity. Units: inverse bits (1/b).\n"
        "- E_verify: Verification energy. Units: Joules.\n"
        "- E_0: Reference energy. Units: Joules.\n"
        "- eta_Carnot: Carnot bound. Dimensionless in [0,1].\n"
        "- alpha_i: Shapley weight. Dimensionless in [0,1].\n"
        "PTS_norm(i) = H^1_i * (D_K(i) / D_0) * alpha_i / ((E_verify / E_0) / eta_Carnot)\n"
        "Carnot: 1 - 300/850 = 0.6471\n"
        "Kelly: (0.56 * 1.75 - 0.44) / 1.75 = 0.54 / 1.75 = 0.3086\n"
        "Tail bound: ln(1 / 0.05) = 2.9957\n"
    )
    r_ok = audit_novel_equations_and_conjectures("Audit epistemic gauge-symmetry breaking on PBFT swarm.", clean_draft)
    assert r_ok["ok"] is True and r_ok["findings_count"] == 0

    # Protein prompt legitimately mentioning binding-pocket cavity must NOT trigger domain bleed!
    r_prot = audit_novel_equations_and_conjectures(
        "Run 3D protein geometry check and binding-pocket cavity beta_1 on PDB 1UBQ.",
        "- H^1_i: First Betti number of the binding-pocket cavity. Dimensionless integer.",
    )
    assert r_prot["ok"] is True and r_prot["findings_count"] == 0


def test_v100_closed_loop_hostile_critic_d2_repair_and_hygiene(tmp_path: Path):
    assert int(__version__.split(".")[0]) >= 100

    # 1. HostileCriticAgent catches novel-equation slip and D2 LATS repairs it cleanly
    o113 = Organ113CryptoPQCSystemsLab()
    svc = ArtifactService(root_dir=tmp_path)
    tr = TraceRecorder(root_dir=tmp_path)
    orch = Organ118RecursiveAgentOrchestrator(artifact_service=svc, trace_recorder=tr, readonly_organs=READONLY_REFLEX_ORGANS)

    def _synth(g: str, recs: list, fb: str, it: int) -> str:
        if it == 1:
            return "Tail bound check: k_rand = ln(1 / 0.05) = 0.42 audits per turn."
        return "Tail bound check: k_rand = ln(1 / 0.05) = 2.9957 audits per turn."

    res = orch.run_recursive_workflow(
        goal="Verify PBFT N=10 f=3 consensus and derive tail-bound audits.",
        session_id="s100",
        dispatch_organ_fn=lambda o, p: o113.execute(p),
        synthesize_fn=_synth,
    )
    assert res["ok"] is True and res["backtracks"] == 1 and res["max_depth_reached"] >= 2 and res["critic"]["ok"] is True

    # 2. Direct run_hostile_critic_gate exposes novel_equation_catches count
    g_res = run_hostile_critic_gate(
        prompt_text="Derive Carnot bound.",
        draft_text="Carnot efficiency: 1 - 300/850 = 0.85.",
        receipts=[],
    )
    assert g_res["exit_loop"] is False and g_res["novel_equation_catches"] == 1

    # 3. A2A AgentCard, Science Vault >= 20 packs, budgets, receipt & zero AI dashes
    card = build_a2a_agent_card(version=__version__)
    assert card["capabilities"]["selfAuditingNovelEquationCritic"] is True
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 20
    assert len(CORE_STATIC_SYSTEM_PROMPT) / 4.0 <= 800.0
    assert len((REPO / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines()) < 800
    assert len((REPO / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines()) < 1000
    assert (REPO / "receipts" / "paper50_v100_closed_loop_critic_pilot_receipt.json").is_file()

    for fp in (
        REPO / "symbioteos" / "core" / "novel_equation_auditor.py",
        REPO / "docs" / "PAPER_L_V100_CLOSED_LOOP_SELF_AUDITING_CO_RESEARCHER.md",
        REPO / "docs" / "paper-l-v100-closed-loop-self-auditing-co-researcher.html",
        REPO / "README.md",
    ):
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt and (chr(38) + "mdash;") not in txt and (chr(38) + "ndash;") not in txt, f"AI dash in {fp}"
