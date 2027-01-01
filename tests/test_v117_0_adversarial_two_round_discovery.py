"""
SymbioteOS v117.0 Pure-CPU Verification Suite (`0.0 MB` Extra GPU VRAM)
=======================================================================
Tests all five pillars of Paper LXVII (`SymbioteOS v117.0`):
  1. Stage-0 Empirical Data-Shape Peek & Filter Hygiene Hints (`_stage0_schema_peek`).
  2. Strict Proposer vs. Hostile Experimentalist Separation, SymbioteOS-injected
     `ROWS_BY_LABEL` / `ALL_ROWS`, and Static Anti-Collusion AST Audit
     (`audit_kill_test_script`, catching hardcoded soft passes & row overwrites
     and repairing via 1-shot hostile repair).
  3. Residual-Driven 2-Round Iterative Discovery Loop (Round-1 confound/falsification
     automatically triggers targeted Round-2 SQL + `H3` hostile kill-test and seals
     multi-round trajectory cleanly into hash-chained `discovery_notebook.jsonl`).
  4. Alienware Discovery Lab Cockpit (`portal/discovery_lab.js`, `discovery_lab.css`,
     `portal/index.html` mount, `node --check`, zero DOM `innerHTML` injection).
  5. Science Vault Pack #36, `117.0.0` Version Alignment & Hard Budgets.

Strictly pure CPU (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_v117_stage0_schema_peek_and_confound_detector():
    from symbioteos.core.autonomous_discovery_loop import AutonomousDiscoveryLoop, _detect_round_confounds
    from symbioteos.core.organ_db_hub import OrganDBHub

    with tempfile.TemporaryDirectory() as td:
        db_dir = Path(td) / "db"
        OrganDBHub(db_dir=db_dir)
        dl = AutonomousDiscoveryLoop(db_dir=db_dir, notebook_path=Path(td) / "nb.jsonl")
        peek = dl._stage0_schema_peek("Mine non-cuprate, non-iron superconductor outliers in materials_thermo_nist")
        assert "materials_thermo_nist" in peek["tables_peeked"]
        assert any("formula NOT LIKE '%Cu%'" in h for h in peek["filter_hygiene_hints"])
        assert "STAGE-0 EMPIRICAL DATA-SHAPE PEEK" in peek["prompt_digest"]

        # Confound detector catches Cuprate formula leakage + >80% zero metadata column
        fake_receipts = [{
            "ok": True,
            "rows": [
                {"formula": "Y1Ba2Cu3O7", "tc_k": 93.0, "density_kg_m3": 0.0},
                {"formula": "HgBa2Ca2Cu3O8", "tc_k": 134.0, "density_kg_m3": 0.0},
                {"formula": "H3S", "tc_k": 203.0, "density_kg_m3": 0.0},
                {"formula": "MgB2", "tc_k": 39.0, "density_kg_m3": 0.0},
                {"formula": "Nb3Sn", "tc_k": 18.0, "density_kg_m3": 0.0},
            ],
        }]
        confounds = _detect_round_confounds("Mine non-cuprate superconductors", fake_receipts, [])
        assert any("CONFOUND_CUPRATE_LEAKAGE" in c for c in confounds)
        assert any("CONFOUND_ZERO_METADATA_COL" in c for c in confounds)


def test_v117_anti_collusion_ast_audit():
    from symbioteos.core.autonomous_discovery_loop import audit_kill_test_script

    # 1. Hardcoded soft pass ignoring ROWS_BY_LABEL / ALL_ROWS MUST be rejected!
    bad_hardcoded = "import json\nprint(json.dumps({'verdict': 'SURVIVED', 'metric': 4.0}))"
    chk1 = audit_kill_test_script(bad_hardcoded, require_injected_rows=True)
    assert chk1["ok"] is False
    assert chk1["uses_injected_rows"] is False
    assert chk1["has_assert"] is False
    assert chk1["has_empirical_branch"] is False

    # 2. Attempting to overwrite read-only ALL_ROWS MUST be rejected!
    bad_overwrite = "import json\nALL_ROWS = [{'tc_k': 999}]\nassert len(ALL_ROWS) > 0\nprint(json.dumps({'verdict': 'SURVIVED' if ALL_ROWS else 'FALSIFIED'}))"
    chk2 = audit_kill_test_script(bad_overwrite, require_injected_rows=True)
    assert chk2["ok"] is False
    assert chk2["overwrites_injected_rows"] is True

    # 3. Genuine hostile script reading ALL_ROWS with assert + empirical branch MUST pass!
    good_hostile = (
        "import json\n"
        "vals = [float(r['tc_k']) for r in ALL_ROWS if 'tc_k' in r]\n"
        "assert len(vals) >= 1\n"
        "ok = max(vals) > 40.0\n"
        "print(json.dumps({'verdict': 'SURVIVED' if ok else 'FALSIFIED', 'metric': max(vals), 'detail': 'exact'}))"
    )
    chk3 = audit_kill_test_script(good_hostile, require_injected_rows=True)
    assert chk3["ok"] is True
    assert chk3["uses_injected_rows"] is True
    assert chk3["has_assert"] is True
    assert chk3["has_empirical_branch"] is True


def test_v117_adversarial_two_round_separated_llm_flow_and_hostile_ast_repair():
    from symbioteos.core.autonomous_discovery_loop import AutonomousDiscoveryLoop, format_discovery_markdown
    from symbioteos.core.organ_db_hub import OrganDBHub

    seen_roles: list[str] = []
    hostile_calls = {"n": 0}

    def adversarial_mock_llm(sys_p: str, usr_p: str) -> str:
        if "autonomous SQL scientific miner" in sys_p:
            seen_roles.append("sql_miner")
            if "Round 2" in usr_p:
                return json.dumps({
                    "queries": [{
                        "label": "r2_clean_non_cu",
                        "sql": "SELECT material_id, formula, tc_k, scaling_notes FROM materials_thermo_nist WHERE category IN ('superconductor', 'superconductor_hts') AND tc_k >= 35.0 AND formula NOT LIKE '%Cu%' AND formula NOT LIKE '%Fe%' ORDER BY tc_k DESC LIMIT 15",
                    }]
                })
            # Round 1 deliberately omits formula filter so Cu leaks -> triggers confound + Round 2!
            return json.dumps({
                "queries": [{
                    "label": "r1_leaky_category",
                    "sql": "SELECT material_id, category, formula, tc_k FROM materials_thermo_nist WHERE category IN ('superconductor', 'superconductor_hts') AND tc_k > 0 ORDER BY tc_k DESC LIMIT 15",
                }]
            })

        if "HYPOTHESIS PROPOSER (Pass 2A)" in sys_p:
            seen_roles.append("proposer_2a")
            if "Round 2" in usr_p:
                return json.dumps({
                    "hypotheses": [{
                        "id": "H3",
                        "title": "Clean Non-Cuprate Outlier Confirmation",
                        "claim": "After removing Cu and Fe via formula filters, clean non-cuprate outliers still exceed 40 K.",
                        "formula": "r_clean = n_ge_40 / n_clean",
                        "free_params": 1,
                        "distinct_regimes": 3,
                        "falsification_criteria": "Falsified if any Cu leaks or max Tc <= 40 K.",
                        "wet_lab_or_hardware_caveat": "SuperCon table screen only.",
                    }]
                })
            return json.dumps({
                "hypotheses": [
                    {
                        "id": "H1",
                        "title": "R1 Claim Tested With Collusion AST Guard",
                        "claim": "Returned superconductor rows exceed 40 K without cuprate contamination.",
                        "formula": "r = n_ge_40 / n_all",
                        "free_params": 1,
                        "distinct_regimes": 3,
                        "falsification_criteria": "Falsified if Cu appears in formula.",
                        "wet_lab_or_hardware_caveat": "Local DB screen only.",
                    },
                ]
            })

        if "HOSTILE EXPERIMENTALIST" in sys_p:
            seen_roles.append("hostile_2b")
            hostile_calls["n"] += 1
            if hostile_calls["n"] == 1:
                # First try deliberately ignores ALL_ROWS to verify static Anti-Collusion AST catches and triggers 1-shot repair!
                return "```python\nimport json\nprint(json.dumps({'verdict': 'SURVIVED', 'metric': 4.0, 'detail': 'assumed sigma=15'}))\n```"
            # Round 2 clean hostile script reading injected ALL_ROWS
            return (
                "```python\n"
                "import json\n"
                "assert len(ALL_ROWS) >= 1\n"
                "cu = [r for r in ALL_ROWS if 'cu' in str(r.get('formula', '')).lower()]\n"
                "tcs = [float(r['tc_k']) for r in ALL_ROWS if isinstance(r.get('tc_k'), (int, float))]\n"
                "assert len(tcs) >= 1\n"
                "ok = (len(cu) == 0) and (max(tcs) > 40.0)\n"
                "print(json.dumps({'verdict': 'SURVIVED' if ok else 'FALSIFIED', 'metric': max(tcs), 'confounds_detected': (['cu_leak'] if cu else []), 'detail': f'n={len(tcs)}, max={max(tcs)}K, cu={len(cu)}'}))\n"
                "```"
            )

        if "Fix this pure-Python Organ 16 kill-test script" in sys_p:
            seen_roles.append("hostile_repair")
            # Repaired Round 1 hostile script reads ALL_ROWS and CATCHES the Cuprate leakage -> FALSIFIED!
            return (
                "```python\n"
                "import json\n"
                "assert len(ALL_ROWS) >= 1\n"
                "cu = [r for r in ALL_ROWS if 'cu' in str(r.get('formula', '')).lower()]\n"
                "ok = len(cu) == 0\n"
                "print(json.dumps({'verdict': 'SURVIVED' if ok else 'FALSIFIED', 'metric': len(cu), 'confounds_detected': [f'cu_leak={len(cu)}'] if cu else [], 'detail': f'Caught {len(cu)} Cuprate rows leaking into non-cuprate table'}))\n"
                "```"
            )
        return "{}"

    with tempfile.TemporaryDirectory() as td:
        db_dir = Path(td) / "db"
        OrganDBHub(db_dir=db_dir)
        dl = AutonomousDiscoveryLoop(db_dir=db_dir, notebook_path=Path(td) / "nb.jsonl")
        res = dl.run_discovery_mission(
            "Mine non-cuprate superconductor outliers across materials_thermo_nist",
            llm_fn=adversarial_mock_llm,
            max_rounds=2,
            record_notebook=True,
        )

        assert res["ok"] is True
        assert res["round_count"] == 2
        assert res["proposer_falsifier_separated"] is True
        assert res["injected_rows_verified"] is True
        assert "proposer_2a" in seen_roles and "hostile_2b" in seen_roles and "hostile_repair" in seen_roles
        assert any("CONFOUND_CUPRATE_LEAKAGE" in c for c in res["confounds_caught"])

        h_map = {h["id"]: h for h in res["hypotheses"]}
        assert h_map["H1"]["organ16_repaired"] is True
        assert h_map["H1"]["survived"] is False
        assert h_map["H3"]["round"] == 2
        assert h_map["H3"]["survived"] is True

        md = format_discovery_markdown(res)
        assert "\u2014" not in md and "\u2013" not in md
        assert "Stage 0: Empirical Data-Shape Peek" in md
        assert "Confounds Caught" in md


def test_v117_cpu_deterministic_two_round_and_ui_cockpit_hygiene():
    from symbioteos import __version__
    from symbioteos.core.autonomous_discovery_loop import AutonomousDiscoveryLoop
    from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
    from symbioteos.core.organ_db_hub import OrganDBHub
    from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS, recall_science_vault_fast

    # 1. Pure-CPU 2-round discovery passes end-to-end
    with tempfile.TemporaryDirectory() as td:
        db_dir = Path(td) / "db"
        OrganDBHub(db_dir=db_dir)
        dl = AutonomousDiscoveryLoop(db_dir=db_dir, notebook_path=Path(td) / "nb.jsonl")
        res = dl.run_discovery_mission("Mine non-cuprate, non-iron superconductor outliers", max_rounds=2, record_notebook=True)
        assert res["ok"] is True
        assert res["round_count"] == 2
        assert res["proposer_falsifier_separated"] is True
        assert res["injected_rows_verified"] is True
        assert res["survived_count"] >= 2
        assert res["falsified_count"] >= 1
        assert dl.notebook.verify_chain()["ok"] is True

    # 2. Alienware Discovery Lab UI cockpit exists, passes node --check, zero innerHTML, zero AI dashes
    js_p = REPO_ROOT / "symbioteos" / "portal" / "discovery_lab.js"
    css_p = REPO_ROOT / "symbioteos" / "portal" / "discovery_lab.css"
    idx_p = REPO_ROOT / "symbioteos" / "portal" / "index.html"
    assert js_p.is_file() and css_p.is_file()
    js_txt = js_p.read_text(encoding="utf-8")
    css_txt = css_p.read_text(encoding="utf-8")
    idx_txt = idx_p.read_text(encoding="utf-8")
    assert "innerHTML" not in js_txt
    assert "\u2014" not in js_txt and "\u2013" not in js_txt
    assert "\u2014" not in css_txt and "\u2013" not in css_txt
    assert "discoveryLabPanel" in idx_txt
    assert "/static/discovery_lab.js" in idx_txt
    assert "/static/discovery_lab.css" in idx_txt
    cp = subprocess.run(["node", "--check", str(js_p)], capture_output=True, text=True, check=False)
    assert cp.returncode == 0, f"node --check failed on discovery_lab.js: {cp.stderr}"

    # 3. Version Alignment, Pack #36 & Hard Budgets
    assert int(__version__.split(".")[0]) >= 117
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 36
    rec = recall_science_vault_fast("Run two-round discovery schema peek hostile experimentalist anti-collusion rows_by_label", top_k=2)
    assert "36_v117_adversarial_two_round_discovery_lab" in rec

    server_lines = len((REPO_ROOT / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines())
    index_lines = len(idx_txt.splitlines())
    orch_lines = len((REPO_ROOT / "symbioteos" / "chat_orchestrator.py").read_text(encoding="utf-8").splitlines())
    prompt_toks = round(len(str(CORE_STATIC_SYSTEM_PROMPT).split()) * 1.32, 1)
    assert server_lines < 800
    assert index_lines < 1000
    assert orch_lines <= 2550
    assert prompt_toks <= 800.0


def test_v117_2_alienware_turn_dock_table_card_and_critic_guards():
    from symbioteos.core.novel_equation_auditor import audit_novel_equations_and_conjectures
    from symbioteos.core.recursive_agent_engine import run_hostile_critic_gate

    # 1. Capacity/honest_overlap denominator inversion caught cleanly
    bad_idx = (
        "Repaired dimensionless stability index: "
        "I_repaired = (eta_thermal * (1 + solar_flux)) / (honest_overlap * (1 + eps))."
    )
    aud = audit_novel_equations_and_conjectures("Propose a repaired dimensionless stability index.", bad_idx)
    assert any(f["kind"] == "CAPACITY_DENOMINATOR_SINGULARITY" for f in aud["findings"])

    # 2. Paul-trap `Charge condition: q=0 (strictly nonzero)` caught directly by HostileCriticAgent
    crit = run_hostile_critic_gate(
        prompt_text="Audit neutral N2 in a Paul ion trap.",
        draft_text="Exact operating bounds:\nCharge condition: q=0 (strictly nonzero for trap confinement)",
        receipts=[],
    )
    assert crit["ok"] is False
    assert any(f["kind"] == "CHARGE_NEGATION_TYPO" for f in crit["findings"])

    # 3. Alienware bottom Copy/Fork/Share tab & native table renderer wired and pass node --check
    app_p = REPO_ROOT / "symbioteos" / "portal" / "app.js"
    canv_p = REPO_ROOT / "symbioteos" / "portal" / "adaptive_canvas.js"
    css_p = REPO_ROOT / "symbioteos" / "portal" / "styles.css"
    app_txt = app_p.read_text(encoding="utf-8")
    canv_txt = canv_p.read_text(encoding="utf-8")
    css_txt = css_p.read_text(encoding="utf-8")
    assert "mountAlienwareBottomTab" in app_txt and "forkConversationBranch" in app_txt
    assert ".aw-turn-dock" in css_txt and ".aw-tab-btn" in css_txt
    assert "rec.kind === 'csv' || rec.kind === 'table'" in canv_txt
    for f in (app_p, canv_p):
        cp = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True, check=False)
        assert cp.returncode == 0, f"node --check failed for {f.name}: {cp.stderr}"

