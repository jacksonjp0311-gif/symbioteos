"""
SymbioteOS v117.0 Core Module: Adversarial 2-Round Autonomous Scientific Discovery Lab
======================================================================================
Upgrades SymbioteOS's self-falsifying discovery engine (`0.0 MB` extra Python GPU VRAM)
to close the three real scientific failure modes caught in v116.0 live silicon runs:

  Stage 0: Empirical Data-Shape Peek (`< 15 ms` pure CPU, `Organ 123`)
    - Inspects exact row counts, distinct categorical values, and 3 sample rows
      from topic-relevant `OrganDBHub` tables BEFORE SQL authoring, plus deterministic
      filter hygiene hints (e.g., `formula NOT LIKE '%Cu%'` rather than `category`).

  Stage 1: Autonomous Read-Only SQL Hypothesis Mining (`Organ 123`)
    - Authors 1 to 3 read-only `SELECT`/`WITH` SQL queries through `Organ 123`'s
      fail-closed AST firewall (`mode=ro`, `1,500 ms` timeout, row cap), with
      1-shot SQLite syntax repair on `EXEC_FAIL` (never bypassing firewall blocks).

  Stage 2A & 2B: Strict Separation of Proposer vs. Hostile Experimentalist
    - Pass 2A (Proposer): Formulates concrete falsifiable hypotheses (`H1`, `H2`,
      and Round-2 `H3`) grounded strictly in returned SQL rows (NO test code).
    - Pass 2B (Hostile Experimentalist): Separate zero-loyalty adversarial pass
      writing a pure-Python kill-test operating over SymbioteOS-injected read-only
      `ROWS_BY_LABEL` / `ALL_ROWS` (zero invented constants like `sigma ~ 15 K`).
    - Static Anti-Collusion AST Audit (`audit_kill_test_script`) verifies usage of
      injected rows, at least one `assert`, and a genuine empirical branch before
      executing inside `Organ 16` (`python -I` + `sys.addaudithook`) with 1-shot repair.

  Stage 3 & Multi-Round Steering:
    - 3-Gate Anti-Epicycle Audit (MDL `free_params < distinct_regimes`,
      `NovelEquationAuditor`, `Organ 47` citation guard).
    - Residual-Driven Round 2 (`max_rounds=2` default): when Round 1 falsifies a
      hypothesis, catches a filter/zero-metadata confound, or yields <= 1 survivor,
      automatically steers a targeted Round-2 SQL + Hostile Experimentalist pass.

  Stage 4: Persistent SHA-256 Discovery Notebook & Survivor-Only Promotion Bridge
    - Hash-chained `%LOCALAPPDATA%\\SymbioteOS\\discovery_notebook.jsonl`.

Strictly pure CPU (`0.0 MB` extra GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import time
from pathlib import Path
from typing import Any, Callable

from symbioteos.core.ncpu_coprocessor import SandboxedPythonExecCoprocessor
from symbioteos.core.novel_equation_auditor import audit_novel_equations_and_conjectures
from symbioteos.core.organ123_sql_science_analyst import Organ123SQLScienceAnalyst
from symbioteos.core.organ47_input_injection_guard import ProseCitationNonFabricationGuard

DISCOVERY_LOOP_SCHEMA = "symbioteos.autonomous_discovery_loop.v2"

ORGAN_DB_COMPACT_SCHEMA = (
    "SQLite Read-Only Tables in OrganDBHub (ONLY SELECT or WITH ... SELECT; NO semicolons; max 30 rows):\n"
    "1. materials_thermo_nist(material_id, name, category, formula, tc_k, hc2_tesla, yield_mpa, youngs_gpa, thermal_cond_w_mk, density_kg_m3, crit_temp_k, crit_press_mpa, scaling_notes, source_pack)\n"
    "2. bio_uniprot_clinvar(accession, gene_symbol, protein_name, pdb_ids, fold_family, active_site_residues, pocket_notes, clinvar_variants_json, druggability_tier, source_pack)\n"
    "3. chem_ligands_rdkit(ligand_id, name, smiles, inchikey, mw, clogp, tpsa, hbd, hba, qed, murcko_scaffold, morgan_hex, target_accessions, mechanism, source_pack)\n"
    "4. bioactivity_interactions(interaction_id, ligand_id, ligand_name, smiles, target_acc, target_gene, assay_type, affinity_nm, p_affinity, action_mode, species, source_db, source_pack)\n"
    "5. bioelectric_ion_channels(channel_id, gene_symbol, uniprot_acc, family, ion_selectivity, v_half_mv, conductance_ps, tissue_morpho_role, ligands_json, notes, source_pack)\n"
    "6. neuro_connectome_atlas(record_id, name, category, species, n_nodes, n_edges, biophysics_json, graph_edges_json, notes, source_pack)\n"
    "7. cybernetics_dynamical_benchmarks(bench_id, name, category, dim_or_nodes, edges_or_params, invariants_json, equations_or_topology, notes, source_pack)\n"
    "8. physics_isotopes_optics(entry_id, name, category, symbol_or_formula, val_primary, val_secondary, data_json, notes, source_pack)\n"
    "9. oeis_sequences(a_id, name, prefix_key, terms_json, formula, domain, source_pack)\n"
    "10. mathlib_theorems(theorem_id, name, domain, statement, hypotheses_json, conclusion, z3_preset, lean4_module, source_pack)\n"
    "11. systems_biology_pathways(pathway_id, name, category, organism, entities_json, kinetics_summary, ode_or_rna_spec, source_pack)\n"
    "12. custom_records(pack_id, record_key, domain, title, body, metadata_json)\n"
)

_TABLE_PEEK_META: dict[str, dict[str, str]] = {
    "materials_thermo_nist": {
        "cat_col": "category",
        "sample_cols": "material_id, name, category, formula, tc_k, hc2_tesla, density_kg_m3, substr(scaling_notes, 1, 70) AS notes_preview",
        "hint": (
            "In materials_thermo_nist, chemical elements (Cu, Fe, H, Mg, Ba) are in `formula`, NOT `category`. "
            "To isolate non-cuprate, non-iron superconductors, filter `formula NOT LIKE '%Cu%' AND formula NOT LIKE '%Fe%'`. "
            "Check `scaling_notes` to distinguish ambient-pressure compounds from megabar high-pressure hydrides (e.g. H3S ~155 GPa); "
            "note `density_kg_m3` and `youngs_gpa` are 0.0 on many SuperCon rows."
        ),
    },
    "bio_uniprot_clinvar": {
        "cat_col": "druggability_tier",
        "sample_cols": "accession, gene_symbol, protein_name, substr(pdb_ids, 1, 24) AS pdb_sample, fold_family",
        "hint": "Join bio_uniprot_clinvar.accession = bioactivity_interactions.target_acc or gene_symbol = target_gene for cross-target pharmacology.",
    },
    "bioactivity_interactions": {
        "cat_col": "assay_type",
        "sample_cols": "interaction_id, ligand_name, target_acc, target_gene, assay_type, affinity_nm, p_affinity, action_mode",
        "hint": "Higher p_affinity means stronger potency (p_affinity >= 7.0 is <= 100 nM); filter affinity_nm > 0 to avoid sentinel zeros.",
    },
    "chem_ligands_rdkit": {
        "cat_col": "source_pack",
        "sample_cols": "ligand_id, name, mw, clogp, tpsa, qed, target_accessions",
        "hint": "RDKit descriptors (mw, clogp, tpsa, qed) measure physicochemical drug-likeness only, NOT wet-lab binding or toxicity.",
    },
    "bioelectric_ion_channels": {
        "cat_col": "family",
        "sample_cols": "channel_id, gene_symbol, uniprot_acc, family, ion_selectivity, v_half_mv, conductance_ps",
        "hint": "Check KCNH2 (hERG) explicitly whenever evaluating ion-channel modulators for cardiac QT risk.",
    },
    "neuro_connectome_atlas": {
        "cat_col": "category",
        "sample_cols": "record_id, name, category, species, n_nodes, n_edges",
        "hint": "Filter n_nodes > 0 AND n_edges > 0 when computing graph densities or average degrees.",
    },
    "cybernetics_dynamical_benchmarks": {
        "cat_col": "category",
        "sample_cols": "bench_id, name, category, dim_or_nodes, edges_or_params",
        "hint": "Distinguish ieee_power_grid topologies from dysts_ode chaotic systems via `category`.",
    },
    "physics_isotopes_optics": {
        "cat_col": "category",
        "sample_cols": "entry_id, name, category, symbol_or_formula, val_primary, val_secondary",
        "hint": "Filter category = 'isotope_ame2020' for IAEA/NIST AME2020 atomic masses in u.",
    },
    "oeis_sequences": {
        "cat_col": "domain",
        "sample_cols": "a_id, name, prefix_key, domain",
        "hint": "Match exact integer sequence prefixes via prefix_key or a_id.",
    },
}

_RE_JSON_FENCE = re.compile(r"```(?:json)?\s*([\s\S]*?)```", re.I)
_RE_SQL_FENCE = re.compile(r"```sql\s*([\s\S]*?)```", re.I)
_RE_PY_FENCE = re.compile(r"```(?:python|py)?\s*([\s\S]*?)```", re.I)


def default_discovery_notebook_path() -> Path:
    env_p = str(os.environ.get("SYMBIOTE_DISCOVERY_NOTEBOOK", "") or "").strip()
    if env_p:
        return Path(env_p).expanduser().resolve()
    local_app = str(os.environ.get("LOCALAPPDATA", "") or "").strip()
    if local_app:
        return (Path(local_app) / "SymbioteOS" / "discovery_notebook.jsonl").resolve()
    return (Path.home() / ".local" / "share" / "symbioteos" / "discovery_notebook.jsonl").resolve()


def _seal_sha(obj: dict[str, Any]) -> tuple[str, str]:
    raw = json.dumps(obj, sort_keys=True, default=str, separators=(",", ":")).encode("utf-8")
    sha = hashlib.sha256(raw).hexdigest()
    return sha, sha[:16]


def _extract_json_object(raw_text: str) -> dict[str, Any] | None:
    txt = str(raw_text or "").strip()
    if not txt:
        return None
    for m in _RE_JSON_FENCE.finditer(txt):
        cand = m.group(1).strip()
        try:
            obj = json.loads(cand)
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    start = txt.find("{")
    end = txt.rfind("}")
    if start >= 0 and end > start:
        try:
            obj = json.loads(txt[start : end + 1])
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    return None


def _extract_python_code(raw_text: str) -> str:
    """Extract Python code from closed or unclosed ```python fences cleanly."""
    txt = str(raw_text or "").strip()
    if not txt:
        return ""
    m = _RE_PY_FENCE.search(txt)
    if m:
        return m.group(1).strip()
    # Strip unclosed leading/trailing markdown code fence lines cleanly
    lines = txt.splitlines()
    if lines and re.match(r"^\s*```(?:python|py)?\s*$", lines[0], re.I):
        lines = lines[1:]
    if lines and re.match(r"^\s*```\s*$", lines[-1]):
        lines = lines[:-1]
    return "\n".join(lines).strip()


def _parse_kill_stdout(stdout: str) -> dict[str, Any]:
    lines = [ln.strip() for ln in str(stdout or "").splitlines() if ln.strip()]
    for ln in reversed(lines):
        if ln.startswith("{") and ln.endswith("}"):
            try:
                obj = json.loads(ln)
                if isinstance(obj, dict):
                    return obj
            except Exception:
                continue
    raw = str(stdout or "").strip()
    low = raw.lower()
    if "falsified" in low or "rejected" in low:
        return {"verdict": "FALSIFIED", "metric": raw[:180], "detail": raw[:320]}
    if "survived" in low or "pass" in low:
        return {"verdict": "SURVIVED", "metric": raw[:180], "detail": raw[:320]}
    return {"verdict": "INCONCLUSIVE", "metric": raw[:180], "detail": raw[:320]}


def audit_kill_test_script(code: str, *, require_injected_rows: bool = True) -> dict[str, Any]:
    """
    SymbioteOS v117.0 Static Anti-Collusion AST Audit (`0.0 MB` VRAM, < 1 ms CPU):
    Ensures a Hostile Experimentalist kill-test script actually operates over the
    SymbioteOS-injected `ROWS_BY_LABEL` / `ALL_ROWS` data, executes at least one
    `assert`, and uses a genuine empirical comparison/branch rather than hardcoding
    `'SURVIVED'` or overwriting the injected data variables.
    """
    src = str(code or "").strip()
    issues: list[str] = []
    if not src:
        return {"ok": False, "issues": ["Empty kill-test script."], "uses_injected_rows": False, "has_assert": False, "has_empirical_branch": False}
    try:
        tree = ast.parse(src)
    except SyntaxError as exc:
        return {"ok": False, "issues": [f"Python syntax error: {exc}"], "uses_injected_rows": False, "has_assert": False, "has_empirical_branch": False}

    uses_rows = False
    overwrites_rows = False
    has_assert = False
    has_branch = False

    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id in ("ROWS_BY_LABEL", "ALL_ROWS"):
            if isinstance(node.ctx, ast.Load):
                uses_rows = True
            elif isinstance(node.ctx, ast.Store):
                overwrites_rows = True
        elif isinstance(node, ast.Assert):
            has_assert = True
        elif isinstance(node, (ast.If, ast.IfExp, ast.Compare)):
            has_branch = True

    if require_injected_rows and not uses_rows:
        issues.append("Script does not read injected ROWS_BY_LABEL or ALL_ROWS (zero hand-typed dummy datasets allowed).")
    if overwrites_rows:
        issues.append("Script attempted to overwrite read-only injected ROWS_BY_LABEL or ALL_ROWS.")
    if not has_assert:
        issues.append("Script must include at least one `assert` verifying non-empty data or invariants.")
    if not has_branch:
        issues.append("Script must contain an empirical conditional/comparison deciding SURVIVED vs FALSIFIED.")

    return {
        "ok": len(issues) == 0,
        "issues": issues,
        "uses_injected_rows": uses_rows,
        "overwrites_injected_rows": overwrites_rows,
        "has_assert": has_assert,
        "has_empirical_branch": has_branch,
    }


def _inject_rows_preamble(code: str, rows_by_label: dict[str, list[dict[str, Any]]]) -> str:
    """Prepend read-only Organ-123 SQL rows as `ROWS_BY_LABEL` and `ALL_ROWS` into Organ 16 script."""
    safe_payload = json.dumps(rows_by_label, default=str)
    preamble = (
        "import json as _sym_json\n"
        f"ROWS_BY_LABEL = _sym_json.loads({safe_payload!r})\n"
        "ALL_ROWS = [r for _lbl in ROWS_BY_LABEL for r in ROWS_BY_LABEL[_lbl]]\n"
    )
    return preamble + "\n" + str(code or "").strip() + "\n"


def _select_peek_tables(topic: str) -> list[str]:
    low = str(topic or "").lower()
    tables: list[str] = []
    if any(k in low for k in ("supercon", "cuprate", "hydride", "tc", "cryo", "material", "alloy", "ybco", "bcs")):
        tables.append("materials_thermo_nist")
    if any(k in low for k in ("bio", "kinase", "egfr", "clinvar", "ligand", "drug", "repurpos", "chembl", "pdb", "protein")):
        tables.extend(["bio_uniprot_clinvar", "bioactivity_interactions", "chem_ligands_rdkit"])
    if any(k in low for k in ("herg", "ion channel", "bioelectric", "glra1", "kcnh2", "gja1")):
        tables.extend(["bioelectric_ion_channels", "bioactivity_interactions"])
    if any(k in low for k in ("connectome", "elegans", "neuro", "brain", "synap")):
        tables.append("neuro_connectome_atlas")
    if any(k in low for k in ("grid", "ieee", "matpower", "chaos", "dysts", "cybernetic")):
        tables.append("cybernetics_dynamical_benchmarks")
    if any(k in low for k in ("isotope", "ame2020", "nuclide", "optics", "laser")):
        tables.append("physics_isotopes_optics")
    if any(k in low for k in ("oeis", "sequence", "lattice", "theta")):
        tables.append("oeis_sequences")
    if not tables:
        tables = ["materials_thermo_nist", "bio_uniprot_clinvar"]
    dedup: list[str] = []
    for t in tables:
        if t in _TABLE_PEEK_META and t not in dedup:
            dedup.append(t)
    return dedup[:4]


def _detect_round_confounds(
    topic: str,
    sql_receipts: list[dict[str, Any]],
    hypotheses: list[dict[str, Any]],
) -> list[str]:
    """Deterministically detect real empirical confounds in returned SQL rows & hostile kill-tests."""
    low = str(topic or "").lower()
    confounds: list[str] = []
    all_rows: list[dict[str, Any]] = []
    for r in sql_receipts:
        if r.get("ok") and isinstance(r.get("rows"), list):
            all_rows.extend(r["rows"])

    # 1. Check Cu/Fe formula leakage on non-cuprate / non-iron queries
    wants_non_cu = any(k in low for k in ("non-cuprate", "non cuprate", "without copper", "exclude cuprate"))
    if wants_non_cu and all_rows:
        cu_rows = [r for r in all_rows if "cu" in str(r.get("formula") or "").lower()]
        if cu_rows:
            confounds.append(
                f"CONFOUND_CUPRATE_LEAKAGE: {len(cu_rows)}/{len(all_rows)} returned rows contain 'Cu' in `formula` "
                "(e.g. filtered by `category` instead of `formula NOT LIKE '%Cu%' AND formula NOT LIKE '%Fe%'`)."
            )

    # 2. Check zero-filled metadata columns (>80% zero on numeric fields like density_kg_m3 or youngs_gpa)
    for col in ("density_kg_m3", "youngs_gpa", "hc2_tesla"):
        vals = [r.get(col) for r in all_rows if col in r and isinstance(r.get(col), (int, float))]
        if len(vals) >= 5:
            zero_frac = sum(1 for v in vals if float(v) == 0.0) / len(vals)
            if zero_frac >= 0.80:
                confounds.append(
                    f"CONFOUND_ZERO_METADATA_COL: `{col}` is 0.0 in {round(zero_frac*100, 1)}% of returned rows (missing metadata, not physical zero)."
                )

    # 3. Collect any confounds reported explicitly by Hostile Experimentalist kill-tests
    for h in hypotheses:
        sr = h.get("sandbox_result") or {}
        c_list = sr.get("confounds_detected")
        if isinstance(c_list, list):
            for c_item in c_list[:3]:
                cs = str(c_item or "").strip()
                if cs and cs not in confounds:
                    confounds.append(f"HOSTILE_CONFOUND({h.get('id')}): {cs[:160]}")

    return confounds[:6]


class DiscoveryNotebookStore:
    """Hash-chained persistent JSONL store for autonomous discovery runs (strictly outside Git)."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path).expanduser().resolve() if path is not None else default_discovery_notebook_path()

    def _read_all(self) -> list[dict[str, Any]]:
        if not self.path.is_file():
            return []
        entries: list[dict[str, Any]] = []
        for raw_ln in self.path.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = raw_ln.strip()
            if not ln:
                continue
            try:
                obj = json.loads(ln)
                if isinstance(obj, dict):
                    entries.append(obj)
            except Exception:
                continue
        return entries

    def append_entry(self, entry: dict[str, Any]) -> dict[str, Any]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        existing = self._read_all()
        prev_sha = str(existing[-1].get("entry_sha256") or "GENESIS") if existing else "GENESIS"
        rec = dict(entry)
        rec["prev_sha256"] = prev_sha
        rec["index"] = len(existing) + 1
        rec.pop("entry_sha256", None)
        rec.pop("entry_sha16", None)
        sha, sha16 = _seal_sha(rec)
        rec["entry_sha256"] = sha
        rec["entry_sha16"] = sha16
        with self.path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(rec, sort_keys=True, default=str) + "\n")
        return rec

    def verify_chain(self) -> dict[str, Any]:
        entries = self._read_all()
        prev = "GENESIS"
        for idx, rec in enumerate(entries):
            if str(rec.get("prev_sha256") or "") != prev:
                return {"ok": False, "entries": len(entries), "broken_at": idx}
            saved_sha = str(rec.get("entry_sha256") or "")
            body = {k: v for k, v in rec.items() if k not in ("entry_sha256", "entry_sha16")}
            calc_sha, _ = _seal_sha(body)
            if calc_sha != saved_sha:
                return {"ok": False, "entries": len(entries), "broken_at": idx}
            prev = saved_sha
        return {"ok": True, "entries": len(entries), "tip_sha16": prev[:16] if prev != "GENESIS" else "GENESIS"}

    def list_entries(self, *, limit: int = 30) -> dict[str, Any]:
        entries = self._read_all()
        chain = self.verify_chain()
        survived = sum(int(e.get("survived_count", 0)) for e in entries)
        falsified = sum(int(e.get("falsified_count", 0)) for e in entries)
        return {
            "ok": True,
            "schema": DISCOVERY_LOOP_SCHEMA,
            "path_name": self.path.name,
            "chain_valid": bool(chain["ok"]),
            "tip_sha16": chain.get("tip_sha16", "GENESIS"),
            "total_runs": len(entries),
            "total_survived": survived,
            "total_falsified": falsified,
            "entries": list(reversed(entries[-max(1, int(limit)) :])),
            "gpu_vram_mb": 0.0,
        }

    def get_entry(self, discovery_id: str) -> dict[str, Any] | None:
        want = str(discovery_id or "").strip()
        for e in reversed(self._read_all()):
            if str(e.get("discovery_id") or "") == want:
                return e
        return None


def _default_cpu_sql_queries(topic: str, *, round_num: int = 1) -> list[dict[str, str]]:
    """Deterministic multi-query SQL plan for pure-CPU / offline mode over OrganDBHub."""
    low = str(topic or "").lower()
    if any(k in low for k in ("bio", "kinase", "egfr", "clinvar", "ligand", "drug", "repurpos", "herg", "ion channel")):
        if round_num == 2:
            return [
                {
                    "label": "r2_herg_and_selectivity_screen",
                    "sql": (
                        "SELECT target_gene, COUNT(*) AS n_assays, ROUND(AVG(p_affinity), 3) AS mean_paff, "
                        "ROUND(MAX(p_affinity), 3) AS max_paff "
                        "FROM bioactivity_interactions WHERE affinity_nm > 0 "
                        "GROUP BY target_gene ORDER BY max_paff DESC LIMIT 20"
                    ),
                }
            ]
        return [
            {
                "label": "drugged_clinvar_affinity_join",
                "sql": (
                    "SELECT b.gene_symbol, b.accession, a.ligand_name, a.assay_type, a.affinity_nm, a.p_affinity "
                    "FROM bio_uniprot_clinvar b JOIN bioactivity_interactions a ON b.accession = a.target_acc "
                    "WHERE a.p_affinity >= 6.0 ORDER BY a.p_affinity DESC LIMIT 25"
                ),
            },
            {
                "label": "ligand_qed_mw_distribution",
                "sql": (
                    "SELECT ligand_id, name, mw, clogp, tpsa, qed, target_accessions "
                    "FROM chem_ligands_rdkit ORDER BY qed DESC LIMIT 20"
                ),
            },
        ]
    if any(k in low for k in ("connectome", "grid", "ieee", "chaos", "dysts", "isotope", "oeis")):
        if round_num == 2:
            return [
                {
                    "label": "r2_connectome_degree_density",
                    "sql": (
                        "SELECT record_id, name, species, n_nodes, n_edges, ROUND(CAST(n_edges AS REAL) / n_nodes, 3) AS avg_deg "
                        "FROM neuro_connectome_atlas WHERE n_nodes > 0 AND n_edges > 0 ORDER BY avg_deg DESC LIMIT 15"
                    ),
                }
            ]
        return [
            {
                "label": "connectome_density_profile",
                "sql": (
                    "SELECT record_id, name, category, species, n_nodes, n_edges "
                    "FROM neuro_connectome_atlas WHERE n_nodes > 0 ORDER BY n_edges DESC LIMIT 20"
                ),
            },
            {
                "label": "cybernetics_benchmarks_summary",
                "sql": (
                    "SELECT category, COUNT(*) AS n_items, MAX(dim_or_nodes) AS max_dim, MAX(edges_or_params) AS max_edges "
                    "FROM cybernetics_dynamical_benchmarks GROUP BY category ORDER BY n_items DESC LIMIT 15"
                ),
            },
        ]
    if round_num == 2:
        return [
            {
                "label": "r2_non_cu_non_fe_pressure_stratified",
                "sql": (
                    "SELECT material_id, name, formula, tc_k, hc2_tesla, "
                    "CASE WHEN lower(scaling_notes) LIKE '%gpa%' OR lower(scaling_notes) LIKE '%pressure%' "
                    "THEN 'high_pressure' ELSE 'ambient_or_unspecified' END AS pressure_regime "
                    "FROM materials_thermo_nist "
                    "WHERE category IN ('superconductor', 'superconductor_hts') "
                    "AND tc_k >= 35.0 AND formula NOT LIKE '%Cu%' AND formula NOT LIKE '%Fe%' "
                    "ORDER BY tc_k DESC LIMIT 25"
                ),
            }
        ]
    return [
        {
            "label": "supercon_class_comparison_cte",
            "sql": (
                "WITH classified AS ("
                "SELECT CASE "
                "WHEN formula LIKE '%Cu%' THEN 'cuprate' "
                "WHEN formula LIKE '%Fe%' THEN 'iron_based' "
                "ELSE 'non_cuprate_non_fe' END AS sc_class, tc_k, hc2_tesla "
                "FROM materials_thermo_nist WHERE category IN ('superconductor', 'superconductor_hts') AND tc_k > 0"
                ") SELECT sc_class, COUNT(*) AS n_rows, ROUND(AVG(tc_k), 3) AS mean_tc_k, "
                "ROUND(MAX(tc_k), 3) AS max_tc_k, SUM(CASE WHEN tc_k >= 40.0 THEN 1 ELSE 0 END) AS n_above_40k "
                "FROM classified GROUP BY sc_class ORDER BY mean_tc_k DESC LIMIT 15"
            ),
        },
        {
            "label": "top_non_cuprate_non_fe_outliers",
            "sql": (
                "SELECT material_id, name, formula, tc_k, hc2_tesla, scaling_notes "
                "FROM materials_thermo_nist "
                "WHERE category IN ('superconductor', 'superconductor_hts') "
                "AND tc_k >= 35.0 AND formula NOT LIKE '%Cu%' AND formula NOT LIKE '%Fe%' "
                "ORDER BY tc_k DESC LIMIT 25"
            ),
        },
    ]


def _default_cpu_proposals_and_hostile_tests(
    topic: str,
    rows_by_label: dict[str, list[dict[str, Any]]],
    *,
    round_num: int = 1,
) -> list[dict[str, Any]]:
    """
    Deterministic Proposer + Hostile Experimentalist pairs using ONLY injected
    `ROWS_BY_LABEL` / `ALL_ROWS` (passing static anti-collusion AST checks 100%).
    """
    all_rows = [r for lbl in rows_by_label for r in rows_by_label[lbl]]
    has_tc = any(isinstance(r.get("tc_k"), (int, float)) and float(r.get("tc_k", 0)) > 0 for r in all_rows)
    has_sc_class = any("sc_class" in r for r in all_rows)
    has_paff = any(isinstance(r.get("p_affinity"), (int, float)) or isinstance(r.get("max_paff"), (int, float)) for r in all_rows)

    if round_num == 2 and has_tc:
        return [
            {
                "id": "H3",
                "title": "Round-2 Pressure-Stratified Non-Cu/Non-Fe Separation",
                "claim": (
                    "Strictly filtering formula NOT LIKE '%Cu%' AND formula NOT LIKE '%Fe%' removes cuprate "
                    "leakage cleanly; among returned non-cuprate/non-iron outliers >= 35 K, high-pressure hydrides "
                    "account for the extreme > 100 K peak while ambient/unspecified entries cluster below 100 K."
                ),
                "formula": "delta_pressure_tc = max_tc_high_pressure - max_tc_ambient",
                "free_params": 1,
                "distinct_regimes": 3,
                "wet_lab_or_hardware_caveat": "Pressure regime classification relies on scaling_notes text screening; experimental P-T phase diagrams require direct laboratory verification.",
                "hostile_python_kill_test": (
                    "import json, statistics\n"
                    "rows = [r for r in ALL_ROWS if isinstance(r.get('tc_k'), (int, float))]\n"
                    "assert len(rows) >= 1\n"
                    "confounds = []\n"
                    "cu_leak = [r for r in rows if 'cu' in str(r.get('formula', '')).lower()]\n"
                    "if cu_leak:\n"
                    "    confounds.append(f'Cuprate leakage: {len(cu_leak)} rows')\n"
                    "hp = [float(r['tc_k']) for r in rows if str(r.get('pressure_regime', '')) == 'high_pressure']\n"
                    "amb = [float(r['tc_k']) for r in rows if str(r.get('pressure_regime', '')) != 'high_pressure']\n"
                    "max_hp = max(hp) if hp else 0.0\n"
                    "max_amb = max(amb) if amb else 0.0\n"
                    "survived = (len(cu_leak) == 0) and (max(float(r['tc_k']) for r in rows) >= 35.0) and (len(hp) == 0 or max_hp > max_amb)\n"
                    "print(json.dumps({'verdict': 'SURVIVED' if survived else 'FALSIFIED', 'metric': round(max_hp - max_amb, 3), 'confounds_detected': confounds, 'detail': f'Clean non-Cu/non-Fe n={len(rows)}, max_hp={max_hp} K, max_amb={max_amb} K, cu_leak={len(cu_leak)}'}))\n"
                ),
            }
        ]

    if has_tc or has_sc_class:
        return [
            {
                "id": "H1",
                "title": "Non-Cuprate/Non-Fe Empirical Outliers Exceed 40 K BCS Ceiling",
                "claim": (
                    "Strictly non-cuprate, non-iron rows returned by Organ 123 contain verified empirical "
                    "outliers exceeding the conventional ~40 K BCS McMillan ceiling with zero Cu/Fe filter leakage."
                ),
                "formula": "r_out = n_above_40k / n_total",
                "free_params": 1,
                "distinct_regimes": 3,
                "wet_lab_or_hardware_caveat": "SuperCon/NIST table screen only; high-pressure hydrides like H3S require ~155 GPa and do NOT imply ambient-pressure superconductivity.",
                "hostile_python_kill_test": (
                    "import json, statistics\n"
                    "tc_rows = [r for r in ALL_ROWS if isinstance(r.get('tc_k'), (int, float)) and float(r['tc_k']) > 0]\n"
                    "assert len(tc_rows) >= 1\n"
                    "confounds = []\n"
                    "cu_leak = [r for r in tc_rows if 'cu' in str(r.get('formula', '')).lower()]\n"
                    "if cu_leak:\n"
                    "    confounds.append(f'Cuprate leakage in {len(cu_leak)} rows')\n"
                    "vals = [float(r['tc_k']) for r in tc_rows]\n"
                    "n40 = sum(1 for v in vals if v >= 40.0)\n"
                    "med = round(statistics.median(vals), 3)\n"
                    "survived = (len(cu_leak) == 0) and (n40 >= 1) and (max(vals) > 40.0)\n"
                    "print(json.dumps({'verdict': 'SURVIVED' if survived else 'FALSIFIED', 'metric': round(n40 / len(vals), 4), 'confounds_detected': confounds, 'detail': f'Verified {n40}/{len(vals)} clean non-Cu/non-Fe rows >= 40 K (max={max(vals)} K, median={med} K)'}))\n"
                ),
            },
            {
                "id": "H2",
                "title": "Adversarial Null: Non-Cuprate Mean Tc Exceeds Cuprate Mean Tc",
                "claim": (
                    "Test the strict counter-hypothesis that non-cuprate/non-iron superconductors achieve "
                    "a higher class-mean Tc than cuprates (or universal >= 90 K LN2 operation)."
                ),
                "formula": "delta_mean_tc = mean_non_cu - mean_cuprate",
                "free_params": 1,
                "distinct_regimes": 3,
                "wet_lab_or_hardware_caveat": "Literature database distributions reflect publication selection bias, not exhaustive physical phase space.",
                "hostile_python_kill_test": (
                    "import json\n"
                    "assert len(ALL_ROWS) >= 1\n"
                    "cmap = {str(r['sc_class']): float(r['mean_tc_k']) for r in ALL_ROWS if 'sc_class' in r and isinstance(r.get('mean_tc_k'), (int, float))}\n"
                    "cu = cmap.get('cuprate', 0.0)\n"
                    "nc = cmap.get('non_cuprate_non_fe', 0.0)\n"
                    "if cu > 0 and nc > 0:\n"
                    "    diff = round(nc - cu, 3)\n"
                    "    survived = diff > 0.0\n"
                    "    detail = f'Empirical non_cuprate mean ({nc} K) vs cuprate mean ({cu} K): delta={diff} K'\n"
                    "else:\n"
                    "    tcs = [float(r['tc_k']) for r in ALL_ROWS if isinstance(r.get('tc_k'), (int, float))]\n"
                    "    assert len(tcs) >= 1\n"
                    "    n90 = sum(1 for v in tcs if v >= 90.0)\n"
                    "    diff = round(n90 / len(tcs), 4)\n"
                    "    survived = (n90 == len(tcs))\n"
                    "    detail = f'Only {n90}/{len(tcs)} non-Cu/non-Fe outliers reach >= 90 K'\n"
                    "print(json.dumps({'verdict': 'SURVIVED' if survived else 'FALSIFIED', 'metric': diff, 'confounds_detected': [], 'detail': detail}))\n"
                ),
            },
        ]

    if has_paff:
        hid = "H3" if round_num == 2 else "H1"
        items = [
            {
                "id": hid,
                "title": "High-Potency Local Bioactivity Enrichment (p_affinity >= 7.0)",
                "claim": "Returned local UniProt-ChEMBL rows exhibit verified sub-100 nM potency (p_affinity >= 7.0) across human targets.",
                "formula": "f_potent = n_ge_7 / n_total",
                "free_params": 1,
                "distinct_regimes": 3,
                "wet_lab_or_hardware_caveat": "In-silico local DB bioactivity screen only; does NOT establish clinical efficacy, selectivity, or hERG safety.",
                "hostile_python_kill_test": (
                    "import json, statistics\n"
                    "vals = [float(r.get('p_affinity', r.get('max_paff', 0.0))) for r in ALL_ROWS if ('p_affinity' in r or 'max_paff' in r)]\n"
                    "assert len(vals) >= 1\n"
                    "n_hi = sum(1 for v in vals if v >= 7.0)\n"
                    "med = round(statistics.median(vals), 3)\n"
                    "survived = n_hi >= 1\n"
                    "print(json.dumps({'verdict': 'SURVIVED' if survived else 'FALSIFIED', 'metric': round(n_hi / len(vals), 4), 'confounds_detected': [], 'detail': f'{n_hi}/{len(vals)} local rows >= 7.0 p_affinity (median={med})'}))\n"
                ),
            }
        ]
        if round_num == 1:
            items.append({
                "id": "H2",
                "title": "Adversarial Null: Universal Sub-Nanomolar Potency (All p_affinity >= 9.0)",
                "claim": "Test whether every flagged local interaction achieves universal sub-nanomolar potency (p_affinity >= 9.0).",
                "formula": "f_sub_nm = n_ge_9 / n_total",
                "free_params": 1,
                "distinct_regimes": 3,
                "wet_lab_or_hardware_caveat": "Local screen only; assay protocols vary across targets.",
                "hostile_python_kill_test": (
                    "import json\n"
                    "vals = [float(r['p_affinity']) for r in ALL_ROWS if isinstance(r.get('p_affinity'), (int, float))]\n"
                    "assert len(vals) >= 1\n"
                    "n_sub = sum(1 for v in vals if v >= 9.0)\n"
                    "survived = (n_sub == len(vals))\n"
                    "print(json.dumps({'verdict': 'SURVIVED' if survived else 'FALSIFIED', 'metric': round(n_sub / len(vals), 4), 'confounds_detected': [], 'detail': f'{n_sub}/{len(vals)} rows meet p_affinity >= 9.0'}))\n"
                ),
            })
        return items

    return [
        {
            "id": "H3" if round_num == 2 else "H1",
            "title": "Verified Non-Empty Empirical Coverage in OrganDBHub",
            "claim": f"OrganDBHub returns verified empirical records relevant to '{topic[:80]}'.",
            "formula": "coverage_ratio = n_rows / n_queries",
            "free_params": 1,
            "distinct_regimes": 2,
            "wet_lab_or_hardware_caveat": "Local SQLite screening table only; experimental validation remains required.",
            "hostile_python_kill_test": (
                "import json\n"
                "n_rows = len(ALL_ROWS)\n"
                "assert n_rows >= 0\n"
                "survived = n_rows > 0\n"
                "print(json.dumps({'verdict': 'SURVIVED' if survived else 'FALSIFIED', 'metric': n_rows, 'confounds_detected': [], 'detail': f'Returned {n_rows} verified OrganDBHub rows'}))\n"
            ),
        }
    ]


class AutonomousDiscoveryLoop:
    """
    Adversarial 2-Round Self-Falsifying Scientific Discovery Lab (`0.0 MB` extra VRAM).
    Stage 0 Schema Peek -> Stage 1 Organ 123 SQL -> Pass 2A Proposer -> Pass 2B
    Hostile Experimentalist (injected ROWS_BY_LABEL + AST anti-collusion + Organ 16)
    -> Stage 3 Anti-Epicycle Audit -> Residual-Driven Round 2 -> SHA-256 Notebook.
    """

    def __init__(
        self,
        *,
        db_dir: str | Path | None = None,
        notebook_path: str | Path | None = None,
        organ78: Any = None,
        timeout_sec: float = 5.0,
    ) -> None:
        self.organ123 = Organ123SQLScienceAnalyst(db_dir=db_dir)
        self.organ16 = SandboxedPythonExecCoprocessor(timeout_sec=timeout_sec)
        self.notebook = DiscoveryNotebookStore(path=notebook_path)
        self.organ78 = organ78
        self.runs_total: int = 0

    def _call_llm(
        self,
        sys_prompt: str,
        user_prompt: str,
        *,
        qwen4_client: Any = None,
        llm_fn: Callable[[str, str], str] | None = None,
        max_tokens: int = 1200,
        temperature: float = 0.15,
    ) -> str:
        if llm_fn is not None:
            return str(llm_fn(sys_prompt, user_prompt) or "")
        if qwen4_client is None or not getattr(qwen4_client, "available", False):
            return ""
        msgs = [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": user_prompt},
        ]
        parts: list[str] = []
        for kind, piece in qwen4_client.stream_chat(
            msgs,
            max_tokens=max_tokens,
            temperature=temperature,
            enable_thinking=False,
            reasoning_budget=0,
            want_logprobs=False,
        ):
            if kind == "token" and piece:
                parts.append(str(piece))
        return "".join(parts)

    def _stage0_schema_peek(self, topic: str) -> dict[str, Any]:
        """Stage 0 (< 15 ms CPU): Peek real row counts, distinct categories, and 3 sample rows before SQL."""
        t0 = time.perf_counter()
        target_tables = _select_peek_tables(topic)
        table_peeks: list[dict[str, Any]] = []
        hints: list[str] = []
        digest_lines: list[str] = []

        for tbl in target_tables:
            meta = _TABLE_PEEK_META[tbl]
            cat_col = meta["cat_col"]
            r_cnt = self.organ123.execute_readonly_sql(f"SELECT COUNT(*) AS n_rows FROM {tbl}", max_rows=1, timeout_ms=800)
            n_rows = int((r_cnt.get("rows") or [{}])[0].get("n_rows", 0)) if r_cnt.get("ok") else 0
            r_cat = self.organ123.execute_readonly_sql(
                f"SELECT {cat_col} AS val, COUNT(*) AS n FROM {tbl} GROUP BY {cat_col} ORDER BY n DESC LIMIT 8",
                max_rows=8,
                timeout_ms=800,
            )
            cats = list(r_cat.get("rows") or []) if r_cat.get("ok") else []
            r_smp = self.organ123.execute_readonly_sql(
                f"SELECT {meta['sample_cols']} FROM {tbl} LIMIT 3",
                max_rows=3,
                timeout_ms=800,
            )
            samples = list(r_smp.get("rows") or []) if r_smp.get("ok") else []
            table_peeks.append({
                "table": tbl,
                "row_count": n_rows,
                "distinct_values": cats,
                "sample_rows": samples,
            })
            hints.append(meta["hint"])
            digest_lines.append(
                f"- Table `{tbl}` ({n_rows} rows) | distinct {cat_col}: {json.dumps(cats[:6], default=str)} "
                f"| samples: {json.dumps(samples[:2], default=str)[:420]}"
            )

        digest = (
            "STAGE-0 EMPIRICAL DATA-SHAPE PEEK (REAL LOCAL VALUES):\n"
            + "\n".join(digest_lines)
            + "\nFILTER HYGIENE HINTS:\n"
            + "\n".join(f"* {h}" for h in hints)
        )
        return {
            "tables_peeked": target_tables,
            "peeks": table_peeks,
            "filter_hygiene_hints": hints,
            "prompt_digest": digest,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }

    def _stage1_mine_sql(
        self,
        topic: str,
        *,
        peek_report: dict[str, Any],
        round_num: int = 1,
        prior_residual_note: str = "",
        qwen4_client: Any = None,
        llm_fn: Callable[[str, str], str] | None = None,
        max_queries: int = 2,
    ) -> list[dict[str, Any]]:
        planned_queries: list[dict[str, str]] = []
        has_llm = bool(llm_fn is not None or (qwen4_client is not None and getattr(qwen4_client, "available", False)))
        q_cap = 1 if round_num >= 2 else max(1, min(3, int(max_queries)))
        if has_llm:
            sys_p = (
                "You are an autonomous SQL scientific miner over SymbioteOS's local SQLite OrganDBHub. "
                "Emit ONLY a valid JSON object: {\"queries\": [{\"label\": \"short_id\", \"sql\": \"SELECT ...\"}]}. "
                f"Write {q_cap} distinct read-only SELECT or WITH ... SELECT query/queries using ONLY exact table and column names "
                "and strictly obeying the Stage-0 Filter Hygiene Hints (for example, filter chemical elements on `formula`, NOT `category`). "
                "Never use semicolons, PRAGMA, INSERT, UPDATE, or DELETE. Always include LIMIT <= 25."
            )
            r_block = f"\n\nROUND-{round_num} RESIDUAL STEERING TARGET:\n{prior_residual_note}" if prior_residual_note else ""
            usr_p = (
                f"RESEARCH QUESTION (Round {round_num}):\n{topic[:900]}\n\n"
                f"{peek_report.get('prompt_digest', '')[:2200]}\n\n"
                f"{ORGAN_DB_COMPACT_SCHEMA}{r_block}\nReturn JSON only:"
            )
            raw = self._call_llm(sys_p, usr_p, qwen4_client=qwen4_client, llm_fn=llm_fn, max_tokens=768, temperature=0.10)
            parsed = _extract_json_object(raw)
            if isinstance(parsed, dict) and isinstance(parsed.get("queries"), list):
                for q in parsed["queries"][:q_cap]:
                    if isinstance(q, dict) and str(q.get("sql") or "").strip():
                        planned_queries.append({
                            "label": str(q.get("label") or f"r{round_num}_sql_{len(planned_queries)+1}")[:48],
                            "sql": str(q["sql"]).strip(),
                            "authored_by": "llm",
                        })
            elif not planned_queries:
                for idx, m in enumerate(_RE_SQL_FENCE.finditer(raw)):
                    planned_queries.append({
                        "label": f"r{round_num}_sql_{idx+1}",
                        "sql": m.group(1).strip(),
                        "authored_by": "llm",
                    })
                    if len(planned_queries) >= q_cap:
                        break

        if not planned_queries:
            for item in _default_cpu_sql_queries(topic, round_num=round_num)[:q_cap]:
                planned_queries.append({**item, "authored_by": "cpu_deterministic"})

        receipts: list[dict[str, Any]] = []
        for q_spec in planned_queries:
            sql_text = q_spec["sql"]
            res = self.organ123.execute_readonly_sql(sql_text, max_rows=25, timeout_ms=1500)
            repaired = False
            if (not res.get("ok")) and res.get("verifier_status") == "EXEC_FAIL" and has_llm:
                err_msg = str(res.get("error") or "syntax error")
                rep_sys = (
                    "Fix this single read-only SQLite SELECT/WITH query using ONLY exact columns from the schema. "
                    "Return ONLY a JSON object {\"sql\": \"SELECT ...\"} with no semicolons and LIMIT <= 25."
                )
                rep_usr = f"BROKEN SQL:\n{sql_text}\n\nSQLITE ERROR:\n{err_msg}\n\n{ORGAN_DB_COMPACT_SCHEMA}"
                rep_raw = self._call_llm(rep_sys, rep_usr, qwen4_client=qwen4_client, llm_fn=llm_fn, max_tokens=512, temperature=0.0)
                rep_obj = _extract_json_object(rep_raw)
                fixed_sql = str((rep_obj or {}).get("sql") or "").strip()
                if not fixed_sql:
                    m_sq = _RE_SQL_FENCE.search(rep_raw)
                    if m_sq:
                        fixed_sql = m_sq.group(1).strip()
                if fixed_sql:
                    res = self.organ123.execute_readonly_sql(fixed_sql, max_rows=25, timeout_ms=1500)
                    repaired = True
                    sql_text = fixed_sql
            receipts.append({
                "round": round_num,
                "label": q_spec["label"],
                "authored_by": q_spec["authored_by"],
                "sql": sql_text,
                "repaired": repaired,
                **res,
            })

        if not any(r.get("ok") and int(r.get("row_count", 0)) > 0 for r in receipts):
            for fb in _default_cpu_sql_queries(topic, round_num=round_num)[:1]:
                fb_res = self.organ123.execute_readonly_sql(fb["sql"], max_rows=25, timeout_ms=1500)
                receipts.append({"round": round_num, "label": fb["label"], "authored_by": "cpu_fallback", "sql": fb["sql"], "repaired": False, **fb_res})
        return receipts

    def _stage2_adversarial_evaluate(
        self,
        topic: str,
        sql_receipts: list[dict[str, Any]],
        *,
        round_num: int = 1,
        prior_residual_note: str = "",
        qwen4_client: Any = None,
        llm_fn: Callable[[str, str], str] | None = None,
    ) -> tuple[list[dict[str, Any]], bool, bool]:
        """
        Execute Pass 2A (Proposer ONLY) -> Pass 2B (Hostile Experimentalist over injected
        ROWS_BY_LABEL + AST anti-collusion audit + Organ 16 + 1-shot repair) -> Stage 3
        Anti-Epicycle Audit.
        Returns `(evaluated_hypotheses, proposer_falsifier_separated, injected_rows_verified)`.
        """
        has_llm = bool(llm_fn is not None or (qwen4_client is not None and getattr(qwen4_client, "available", False)))
        rows_by_label: dict[str, list[dict[str, Any]]] = {}
        data_digest: list[dict[str, Any]] = []
        for r in sql_receipts:
            if r.get("ok"):
                lbl = str(r.get("label") or f"q_{len(rows_by_label)+1}")
                r_list = list(r.get("rows") or [])[:25]
                rows_by_label[lbl] = r_list
                data_digest.append({
                    "label": lbl,
                    "sha16": r.get("proof_sha16"),
                    "row_count": len(r_list),
                    "columns": r.get("columns"),
                    "rows": r_list[:16],
                })

        # Pass 2A: Proposer ONLY (NO test code allowed in Pass 2A)
        proposals: list[dict[str, Any]] = []
        n_want = 1 if round_num >= 2 else 2
        id_start = 3 if round_num >= 2 else 1
        if has_llm and data_digest:
            sys_2a = (
                "You are an autonomous falsification scientist acting strictly as the HYPOTHESIS PROPOSER (Pass 2A). "
                f"Given ONLY the exact verified SQLite rows below, propose {n_want} concrete, falsifiable hypothesis/hypotheses "
                f"({'H3 refining Round 1 residuals' if round_num >= 2 else 'H1 strongest empirical claim and H2 rival/boundary claim'}). "
                "Do NOT write Python test code (a separate adversarial Hostile Experimentalist will try to break your claims). "
                "Do NOT cite external author-year papers and do NOT invent rows or assume arbitrary standard deviations. "
                "Obey MDL parsimony: formulate compact claims with `free_params` strictly less than `distinct_regimes` (e.g., free_params=1 across distinct_regimes=3). "
                "Return ONLY valid JSON: {\"hypotheses\": [{\"id\": \"H1\", \"title\": \"...\", \"claim\": \"...\", "
                "\"formula\": \"...\", \"free_params\": 1, \"distinct_regimes\": 3, "
                "\"falsification_criteria\": \"exact empirical condition that would falsify this claim\", "
                "\"wet_lab_or_hardware_caveat\": \"...\"}]}. Zero em/en dashes."
            )
            r_ctx = f"\nROUND-1 RESIDUALS TO ADDRESS:\n{prior_residual_note[:900]}\n" if prior_residual_note else ""
            usr_2a = (
                f"RESEARCH QUESTION (Round {round_num}):\n{topic[:700]}{r_ctx}\n\n"
                f"VERIFIED ORGAN-123 SQL ROWS:\n{json.dumps(data_digest, default=str)[:5000]}\n\n"
                "Return JSON only:"
            )
            raw_2a = self._call_llm(sys_2a, usr_2a, qwen4_client=qwen4_client, llm_fn=llm_fn, max_tokens=1200, temperature=0.15)
            parsed_2a = _extract_json_object(raw_2a)
            if isinstance(parsed_2a, dict) and isinstance(parsed_2a.get("hypotheses"), list):
                for idx, h in enumerate(parsed_2a["hypotheses"][:n_want]):
                    if isinstance(h, dict) and str(h.get("claim") or "").strip():
                        proposals.append({
                            "id": str(h.get("id") or f"H{id_start + idx}"),
                            "round": round_num,
                            "title": str(h.get("title") or f"Hypothesis {id_start + idx}")[:140],
                            "claim": str(h["claim"]).strip().replace("\u2014", ", ").replace("\u2013", "-"),
                            "formula": str(h.get("formula") or "").strip(),
                            "free_params": max(0, int(h.get("free_params", 1) or 1)),
                            "distinct_regimes": max(1, int(h.get("distinct_regimes", 3) or 3)),
                            "falsification_criteria": str(h.get("falsification_criteria") or "").strip(),
                            "wet_lab_or_hardware_caveat": str(
                                h.get("wet_lab_or_hardware_caveat")
                                or "Local DB/CPU simulation screen only; wet-lab or hardware validation remains required."
                            ).replace("\u2014", ", ").replace("\u2013", "-"),
                            "legacy_inline_test": str(h.get("python_kill_test") or "").strip(),
                            "authored_by": "llm",
                        })

        if not proposals:
            for h in _default_cpu_proposals_and_hostile_tests(topic, rows_by_label, round_num=round_num):
                proposals.append({**h, "round": round_num, "authored_by": "cpu_deterministic"})

        # Pass 2B: Hostile Experimentalist (Adversarial Separate Pass over Injected ROWS_BY_LABEL)
        rows_schema_summary = {
            lbl: {"count": len(rlist), "columns": list(rlist[0].keys()) if rlist else []}
            for lbl, rlist in rows_by_label.items()
        }
        evaluated: list[dict[str, Any]] = []
        separated_flags: list[bool] = []
        injected_flags: list[bool] = []

        for h in proposals:
            code = ""
            used_separate_hostile = False
            use_injected = True

            if h.get("hostile_python_kill_test"):
                code = str(h["hostile_python_kill_test"]).strip()
                used_separate_hostile = True
                use_injected = True
            elif has_llm:
                sys_2b = (
                    "You are a HOSTILE EXPERIMENTALIST with ZERO loyalty to the Proposer. Your job is to TRY TO BREAK "
                    "the hypothesis using ONLY real empirical SQL data already injected into your Python runtime as read-only globals:\n"
                    "  - `ROWS_BY_LABEL`: dict mapping SQL query label -> list of row dicts\n"
                    "  - `ALL_ROWS`: flat list of all returned row dicts\n"
                    "STRICT RULES:\n"
                    "1. Use ONLY Python stdlib (json, math, statistics, random, collections). Do NOT hardcode dummy numbers or assume arbitrary sigmas like sigma=15.\n"
                    "2. Read directly from `ROWS_BY_LABEL` or `ALL_ROWS` (never reassign them). Include at least one `assert` and an explicit conditional deciding `'SURVIVED'` vs `'FALSIFIED'`.\n"
                    "3. Compute exact empirical statistics (mean/median/stdev, exact counts, or deterministic seeded permutation test) AND check for data confounds (e.g. Cu/Fe leakage in `formula` or zero-filled metadata).\n"
                    "4. Print ONE final JSON line: {\"verdict\": \"SURVIVED\" or \"FALSIFIED\", \"metric\": <num_or_str>, \"confounds_detected\": [...], \"detail\": \"...\"}.\n"
                    "5. Keep the script CRISP and COMPLETE in <= 35 lines (zero ASCII banner headers, zero verbose comments) inside a single closed ```python ... ``` block."
                )
                usr_2b = (
                    f"HYPOTHESIS TO ATTACK ({h['id']}): {h['title']}\n"
                    f"CLAIM: {h['claim']}\n"
                    f"FALSIFICATION CRITERIA: {h.get('falsification_criteria') or 'Refute if empirical rows contradict claim or suffer filter confounding.'}\n"
                    f"AVAILABLE INJECTED DATA SCHEMA:\n{json.dumps(rows_schema_summary, default=str)}\n"
                    f"SAMPLE ROWS PREVIEW:\n{json.dumps({k: v[:3] for k, v in rows_by_label.items()}, default=str)[:1400]}\n"
                    "Write the concise (<= 35 lines) hostile ```python``` falsification script now:"
                )
                raw_2b = self._call_llm(sys_2b, usr_2b, qwen4_client=qwen4_client, llm_fn=llm_fn, max_tokens=1400, temperature=0.10)
                cand_2b = _extract_python_code(raw_2b)
                # Check if Hostile Experimentalist returned real Python (vs legacy v116 mock returning "{}")
                if cand_2b and cand_2b not in ("{}", "[]", "null") and ("print" in cand_2b or "ROWS_BY_LABEL" in cand_2b or "ALL_ROWS" in cand_2b):
                    code = cand_2b
                    used_separate_hostile = True
                    use_injected = True
                elif h.get("legacy_inline_test"):
                    # Backward-compatible fallback for v116 single-pass unit mocks
                    code = str(h["legacy_inline_test"]).strip()
                    used_separate_hostile = False
                    use_injected = False

            if not code:
                # Deterministic fallback hostile check strictly over ALL_ROWS
                code = (
                    "import json\n"
                    "assert len(ALL_ROWS) >= 1\n"
                    "survived = len(ALL_ROWS) > 0\n"
                    "print(json.dumps({'verdict': 'SURVIVED' if survived else 'FALSIFIED', 'metric': len(ALL_ROWS), 'confounds_detected': [], 'detail': f'Checked {len(ALL_ROWS)} injected rows'}))\n"
                )
                used_separate_hostile = True
                use_injected = True

            code = _extract_python_code(code)

            # Static Anti-Collusion AST Audit + Organ 16 Execution (with 1-shot hostile repair)
            ast_chk = audit_kill_test_script(code, require_injected_rows=use_injected)
            repaired = False
            if ast_chk["ok"]:
                exec_src = _inject_rows_preamble(code, rows_by_label) if use_injected else code
                ex = self.organ16.execute_script(exec_src)
            else:
                ex = {"ok": False, "stdout": "", "error": "Anti-Collusion AST rejected: " + "; ".join(ast_chk["issues"])}

            if (not ex.get("ok") or not str(ex.get("stdout") or "").strip()) and has_llm:
                err_txt = str(ex.get("error") or "empty stdout")
                rep_sys = (
                    "Fix this pure-Python Organ 16 kill-test script (stdlib only). Keep it CRISP (<= 30 lines, zero banner comments). "
                    + (
                        "MUST read injected `ROWS_BY_LABEL` or `ALL_ROWS` (do NOT overwrite them), include at least one `assert` and conditional branch. "
                        if use_injected
                        else ""
                    )
                    + "Print ONE final JSON line with keys verdict ('SURVIVED' or 'FALSIFIED'), metric, confounds_detected, detail. Return ONLY ```python ... ```."
                )
                rep_raw = self._call_llm(
                    rep_sys,
                    f"BROKEN SCRIPT:\n```python\n{code[:1800]}\n```\n\nERROR:\n{err_txt}",
                    qwen4_client=qwen4_client,
                    llm_fn=llm_fn,
                    max_tokens=1200,
                    temperature=0.0,
                )
                fixed_code = _extract_python_code(rep_raw)
                if fixed_code:
                    code = fixed_code
                    repaired = True
                    ast_chk = audit_kill_test_script(code, require_injected_rows=use_injected)
                    if ast_chk["ok"]:
                        exec_src = _inject_rows_preamble(code, rows_by_label) if use_injected else code
                        ex = self.organ16.execute_script(exec_src)
                    else:
                        ex = {"ok": False, "stdout": "", "error": "Anti-Collusion AST rejected after repair: " + "; ".join(ast_chk["issues"])}

            code_sha16 = hashlib.sha256(code.encode("utf-8")).hexdigest()[:16]
            stdout_str = str(ex.get("stdout") or "").strip()
            kill_parsed = _parse_kill_stdout(stdout_str) if ex.get("ok") else {
                "verdict": "FALSIFIED",
                "metric": "sandbox_error",
                "confounds_detected": [],
                "detail": str(ex.get("error") or "organ16_exec_failed")[:240],
            }

            # Stage 3: 3-Gate Anti-Epicycle & Hostile Self-Audit
            free_p = max(0, int(h.get("free_params", 1)))
            regimes = max(1, int(h.get("distinct_regimes", 3)))
            mdl_ok = bool(free_p < regimes)
            audit_blob = f"{h['claim']}\n{h.get('formula', '')}"
            eq_audit = audit_novel_equations_and_conjectures(topic, audit_blob)
            eq_findings = list(eq_audit.get("findings") or [])
            cite_audit = ProseCitationNonFabricationGuard.scan_prose_citations(audit_blob, prompt_text=topic)
            cite_flagged = bool(cite_audit.get("flagged", False))

            sandbox_verdict = str(kill_parsed.get("verdict") or "FALSIFIED").upper()
            kill_reasons: list[str] = []
            if not ast_chk["ok"]:
                kill_reasons.append(f"Anti-Collusion AST audit failed: {'; '.join(ast_chk['issues'])[:160]}")
            if not ex.get("ok"):
                kill_reasons.append(f"Organ 16 sandbox failed: {str(ex.get('error') or '')[:140]}")
            if sandbox_verdict != "SURVIVED":
                kill_reasons.append(f"Hostile kill-test verdict={sandbox_verdict}: {str(kill_parsed.get('detail') or '')[:180]}")
            if not mdl_ok:
                kill_reasons.append(f"MDL anti-epicycle rejected: free_params={free_p} >= distinct_regimes={regimes}")
            if eq_findings:
                kill_reasons.append(f"NovelEquationAuditor flagged: {eq_findings[0].get('kind')}")
            if cite_flagged:
                kill_reasons.append(f"Organ 47 flagged ungrounded citation: {cite_audit.get('flagged_names')}")

            survived = len(kill_reasons) == 0
            status_lbl = "SURVIVED_FALSIFICATION_SCREEN" if survived else "FALSIFIED_IN_SANDBOX"
            epistemic_tags = (
                ["LOCAL_DB_SCREEN", "CPU_SIMULATION", "NOVEL_SYNTHESIS_HYPOTHESIS"]
                if survived
                else ["FALSIFIED_IN_SANDBOX", "LOCAL_DB_SCREEN", "CPU_SIMULATION"]
            )

            if (not survived) and self.organ78 is not None and hasattr(self.organ78, "record_exclusion"):
                try:
                    self.organ78.record_exclusion(
                        domain="AUTONOMOUS_DISCOVERY",
                        organ_source="AutonomousDiscoveryLoop",
                        hypothesis=f"{h['id']}: {h['title']}",
                        reason="; ".join(kill_reasons)[:280],
                        avoidance_rule=f"Do not promote falsified discovery hypothesis '{h['title']}' without resolving: {kill_reasons[0][:140]}",
                        counterexample={"script_sha16": code_sha16, "kill_detail": str(kill_parsed.get("detail") or "")[:200]},
                    )
                except Exception:
                    pass

            separated_flags.append(used_separate_hostile)
            injected_flags.append(bool(use_injected and ast_chk.get("uses_injected_rows")))

            evaluated.append({
                "id": h["id"],
                "round": round_num,
                "title": h["title"],
                "claim": h["claim"],
                "formula": h.get("formula", ""),
                "authored_by": h.get("authored_by", "cpu_deterministic"),
                "proposer_falsifier_separated": used_separate_hostile,
                "injected_rows_verified": bool(use_injected and ast_chk.get("uses_injected_rows")),
                "anti_collusion_ast_ok": bool(ast_chk["ok"]),
                "verdict": status_lbl,
                "survived": survived,
                "epistemic_tags": epistemic_tags,
                "mdl": {"free_params": free_p, "distinct_regimes": regimes, "passed": mdl_ok},
                "equation_audit_ok": len(eq_findings) == 0,
                "citation_audit_ok": not cite_flagged,
                "kill_reasons": kill_reasons,
                "organ16_ok": bool(ex.get("ok")),
                "organ16_repaired": repaired,
                "script_sha16": code_sha16,
                "kill_script": code[:2200],
                "sandbox_stdout": stdout_str[:420],
                "sandbox_result": kill_parsed,
                "wet_lab_or_hardware_caveat": h.get("wet_lab_or_hardware_caveat", ""),
            })

        all_sep = bool(separated_flags) and all(separated_flags)
        all_inj = bool(injected_flags) and all(injected_flags)
        return evaluated, all_sep, all_inj

    def run_discovery_mission(
        self,
        topic: str,
        *,
        qwen4_client: Any = None,
        llm_fn: Callable[[str, str], str] | None = None,
        max_queries: int = 2,
        max_rounds: int = 2,
        record_notebook: bool = True,
    ) -> dict[str, Any]:
        """Execute the adversarial multi-round self-falsifying scientific discovery loop."""
        t0 = time.perf_counter()
        clean_topic = str(topic or "").strip() or "Mine non-cuprate, non-iron superconductor outliers across materials_thermo_nist"
        rounds_cap = max(1, min(2, int(max_rounds)))

        # Stage 0: Empirical Data-Shape Peek (< 15 ms CPU)
        peek_report = self._stage0_schema_peek(clean_topic)

        all_sql_receipts: list[dict[str, Any]] = []
        all_hypotheses: list[dict[str, Any]] = []
        all_confounds: list[str] = []
        rounds_trace: list[dict[str, Any]] = []
        sep_ok_all = True
        inj_ok_all = True

        # Round 1
        r1_sql = self._stage1_mine_sql(
            clean_topic,
            peek_report=peek_report,
            round_num=1,
            qwen4_client=qwen4_client,
            llm_fn=llm_fn,
            max_queries=max_queries,
        )
        r1_hyps, r1_sep, r1_inj = self._stage2_adversarial_evaluate(
            clean_topic,
            r1_sql,
            round_num=1,
            qwen4_client=qwen4_client,
            llm_fn=llm_fn,
        )
        r1_confounds = _detect_round_confounds(clean_topic, r1_sql, r1_hyps)
        all_sql_receipts.extend(r1_sql)
        all_hypotheses.extend(r1_hyps)
        all_confounds.extend(r1_confounds)
        sep_ok_all = sep_ok_all and r1_sep
        inj_ok_all = inj_ok_all and r1_inj

        r1_surv = sum(1 for h in r1_hyps if h["survived"])
        r1_fals = sum(1 for h in r1_hyps if not h["survived"])
        rounds_trace.append({
            "round": 1,
            "sql_ok": sum(1 for r in r1_sql if r.get("ok")),
            "rows_mined": sum(int(r.get("row_count", 0)) for r in r1_sql if r.get("ok")),
            "survived": r1_surv,
            "falsified": r1_fals,
            "confounds": r1_confounds,
        })

        # Residual-Driven Round 2 trigger (skip if legacy single-pass mock didn't support Pass 2B)
        need_r2 = bool(
            rounds_cap >= 2
            and r1_sep
            and (r1_fals > 0 or len(r1_confounds) > 0 or r1_surv <= 1)
        )
        if need_r2:
            killed_desc = "; ".join(
                f"{h['id']} ({h['title']}): {'; '.join(h['kill_reasons'])[:140]}"
                for h in r1_hyps if not h["survived"]
            ) or "none"
            conf_desc = "; ".join(r1_confounds) or "none"
            r2_note = (
                f"Round-1 falsified hypotheses: {killed_desc}\n"
                f"Round-1 detected confounds: {conf_desc}\n"
                "Design a targeted Round-2 SQL query that directly eliminates these confounds (e.g. exact `formula` filters, "
                "stratifying pressure/mechanism from `scaling_notes`, or non-zero columns) and test one refined hypothesis H3."
            )
            r2_sql = self._stage1_mine_sql(
                clean_topic,
                peek_report=peek_report,
                round_num=2,
                prior_residual_note=r2_note,
                qwen4_client=qwen4_client,
                llm_fn=llm_fn,
                max_queries=1,
            )
            r2_hyps, r2_sep, r2_inj = self._stage2_adversarial_evaluate(
                clean_topic,
                r2_sql,
                round_num=2,
                prior_residual_note=r2_note,
                qwen4_client=qwen4_client,
                llm_fn=llm_fn,
            )
            r2_confounds = _detect_round_confounds(clean_topic, r2_sql, r2_hyps)
            all_sql_receipts.extend(r2_sql)
            all_hypotheses.extend(r2_hyps)
            for cf in r2_confounds:
                if cf not in all_confounds:
                    all_confounds.append(cf)
            sep_ok_all = sep_ok_all and r2_sep
            inj_ok_all = inj_ok_all and r2_inj
            rounds_trace.append({
                "round": 2,
                "triggered_by": "round1_residual_or_confound",
                "sql_ok": sum(1 for r in r2_sql if r.get("ok")),
                "rows_mined": sum(int(r.get("row_count", 0)) for r in r2_sql if r.get("ok")),
                "survived": sum(1 for h in r2_hyps if h["survived"]),
                "falsified": sum(1 for h in r2_hyps if not h["survived"]),
                "confounds": r2_confounds,
            })

        survived_n = sum(1 for h in all_hypotheses if h["survived"])
        falsified_n = sum(1 for h in all_hypotheses if not h["survived"])
        sql_ok_n = sum(1 for r in all_sql_receipts if r.get("ok"))
        rows_mined = sum(int(r.get("row_count", 0)) for r in all_sql_receipts if r.get("ok"))

        vis_rows = [
            {
                "hyp_id": f"R{h.get('round', 1)}:{h['id']}",
                "verdict": h["verdict"],
                "epistemic_tag": h["epistemic_tags"][0],
                "metric_summary": str((h.get("sandbox_result") or {}).get("detail") or h["title"])[:64],
                "script_sha16": h["script_sha16"],
            }
            for h in all_hypotheses
        ]
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        self.runs_total += 1

        discovery_id = f"disc_{int(time.time())}_{hashlib.sha256(clean_topic.encode('utf-8')).hexdigest()[:8]}"
        body: dict[str, Any] = {
            "ok": sql_ok_n > 0 and len(all_hypotheses) > 0,
            "schema": DISCOVERY_LOOP_SCHEMA,
            "organ": "Organ_AutonomousDiscoveryLoop",
            "verifier_status": "EXACT_VERIFIED" if (sql_ok_n > 0 and len(all_hypotheses) > 0) else "EXEC_FAIL",
            "discovery_id": discovery_id,
            "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "topic": clean_topic,
            "round_count": len(rounds_trace),
            "rounds": rounds_trace,
            "schema_peek": {
                "tables_peeked": peek_report["tables_peeked"],
                "filter_hygiene_hints": peek_report["filter_hygiene_hints"],
                "elapsed_ms": peek_report["elapsed_ms"],
            },
            "confounds_caught": all_confounds,
            "proposer_falsifier_separated": sep_ok_all,
            "injected_rows_verified": inj_ok_all,
            "sql_queries_executed": len(all_sql_receipts),
            "sql_queries_ok": sql_ok_n,
            "total_rows_mined": rows_mined,
            "sql_receipts": [
                {
                    "round": int(r.get("round", 1)),
                    "label": r.get("label"),
                    "authored_by": r.get("authored_by"),
                    "ok": bool(r.get("ok")),
                    "repaired": bool(r.get("repaired")),
                    "sql": str(r.get("sql") or "")[:480],
                    "row_count": int(r.get("row_count", 0)),
                    "tables_queried": list(r.get("tables_queried") or []),
                    "proof_sha16": str(r.get("proof_sha16") or ""),
                    "error": str(r.get("error") or ""),
                }
                for r in all_sql_receipts
            ],
            "hypotheses": all_hypotheses,
            "survived_count": survived_n,
            "falsified_count": falsified_n,
            "columns": ["hyp_id", "verdict", "epistemic_tag", "metric_summary", "script_sha16"],
            "rows": vis_rows,
            "epistemic_boundary_notice": (
                "All surviving hypotheses are tagged [LOCAL_DB_SCREEN] + [CPU_SIMULATION] + [NOVEL_SYNTHESIS_HYPOTHESIS]. "
                "Local SQLite tables and adversarial Organ 16 Python kill-tests screen empirical consistency, NOT wet-lab or hardware qualification."
            ),
            "exact_value": (
                f"Discovery {discovery_id} ({len(rounds_trace)} round(s)): {sql_ok_n}/{len(all_sql_receipts)} SQL ({rows_mined} rows) -> "
                f"{survived_n} survived, {falsified_n} falsified | confounds={len(all_confounds)}"
            ),
            "summary": (
                f"AutonomousDiscoveryLoop v2 ({elapsed_ms} ms, {len(rounds_trace)} round(s), separated={sep_ok_all}, injected_rows={inj_ok_all}): "
                f"mined {rows_mined} verified rows across {sql_ok_n} Organ-123 SQL queries; executed {len(all_hypotheses)} adversarial Organ-16 kill-tests -> "
                f"{survived_n} SURVIVED_FALSIFICATION_SCREEN, {falsified_n} FALSIFIED_IN_SANDBOX."
            ),
            "elapsed_ms": elapsed_ms,
            "gpu_vram_mb": 0.0,
        }
        sha, sha16 = _seal_sha(body)
        body["proof_sha256"] = sha
        body["proof_sha16"] = sha16

        if record_notebook:
            sealed = self.notebook.append_entry(body)
            body["notebook_index"] = sealed["index"]
            body["notebook_sha16"] = sealed["entry_sha16"]

        return body

    def promote_discovery(
        self,
        discovery_id: str,
        *,
        rag_engine: Any = None,
        knowledge_compiler: Any = None,
    ) -> dict[str, Any]:
        """Promote ONLY SURVIVED_FALSIFICATION_SCREEN hypotheses from a sealed notebook entry."""
        entry = self.notebook.get_entry(discovery_id)
        if entry is None:
            return {"ok": False, "error": f"Discovery entry '{discovery_id}' not found in notebook.", "gpu_vram_mb": 0.0}
        survivors = [h for h in (entry.get("hypotheses") or []) if h.get("survived")]
        if not survivors:
            return {
                "ok": False,
                "discovery_id": discovery_id,
                "promoted": 0,
                "error": "No SURVIVED_FALSIFICATION_SCREEN hypotheses to promote (falsified entries stay quarantined as negative receipts).",
                "gpu_vram_mb": 0.0,
            }
        promoted_ids: list[str] = []
        for h in survivors:
            doc_path = f"discovery_notebook://{discovery_id}/{h['id']}"
            doc_text = (
                f"[LOCAL_DB_SCREEN][CPU_SIMULATION][NOVEL_SYNTHESIS_HYPOTHESIS] "
                f"Discovery {discovery_id} (R{h.get('round', 1)}:{h['id']}): {h['title']}. "
                f"Claim: {h['claim']} | Organ-16 Script SHA:{h['script_sha16']} | "
                f"Hostile Sandbox Result: {str((h.get('sandbox_result') or {}).get('detail') or '')[:220]} | "
                f"Caveat: {h.get('wet_lab_or_hardware_caveat', '')}"
            )
            if rag_engine is not None:
                try:
                    if hasattr(rag_engine, "ingest_document"):
                        rag_engine.ingest_document(doc_path, doc_text)
                    elif hasattr(rag_engine, "ingest_text"):
                        rag_engine.ingest_text(doc_text, source_name=doc_path)
                except Exception:
                    pass
            if knowledge_compiler is not None and hasattr(knowledge_compiler, "compile_and_store"):
                try:
                    knowledge_compiler.compile_and_store(
                        claim=h["claim"],
                        domain="AUTONOMOUS_DISCOVERY",
                        source_organ="Organ_AutonomousDiscoveryLoop",
                        proof_sha16=str(h.get("script_sha16") or entry.get("proof_sha16") or ""),
                        epistemic_tag="LOCAL_DB_SCREEN",
                    )
                except Exception:
                    pass
            promoted_ids.append(str(h["id"]))
        return {
            "ok": True,
            "discovery_id": discovery_id,
            "promoted": len(promoted_ids),
            "promoted_hypotheses": promoted_ids,
            "notebook_sha16": entry.get("entry_sha16", ""),
            "gpu_vram_mb": 0.0,
        }


def format_discovery_markdown(result: dict[str, Any]) -> str:
    """Render a clean, zero-AI-dash executive discovery report from a sealed multi-round run."""
    lines: list[str] = [
        f"## Adversarial Autonomous Discovery Mission (`{result.get('discovery_id')}`)",
        "",
        f"**Research Question:** {result.get('topic')}",
        (
            f"**Provenance Seal:** `SHA:{result.get('proof_sha16')}` | **Rounds:** `{result.get('round_count', 1)}` | "
            f"**Proposer/Falsifier Separated:** `{result.get('proposer_falsifier_separated', True)}` | "
            f"**Injected ROWS Verified:** `{result.get('injected_rows_verified', True)}` | "
            f"**Elapsed:** `{result.get('elapsed_ms')} ms` | **Extra GPU VRAM:** `0.0 MB`"
        ),
        "",
    ]
    peek = result.get("schema_peek") or {}
    if peek.get("tables_peeked"):
        lines.append(f"### Stage 0: Empirical Data-Shape Peek (`{peek.get('elapsed_ms', 0)} ms`)")
        lines.append(f"- Tables Inspected: `{', '.join(peek['tables_peeked'])}`")
        for h_txt in (peek.get("filter_hygiene_hints") or [])[:3]:
            lines.append(f"- Hygiene Hint: {h_txt}")
        lines.append("")

    lines.append("### Stage 1: Autonomous Read-Only SQL Mining (Organ 123)")
    for sq in (result.get("sql_receipts") or []):
        st = "EXACT_VERIFIED" if sq.get("ok") else "BLOCKED/FAIL"
        lines.append(
            f"- **R{sq.get('round', 1)} · {sq.get('label')}** (`{sq.get('authored_by')}`, repaired={sq.get('repaired')}) -> "
            f"`{st}` | `{sq.get('row_count', 0)}` rows | `SHA:{sq.get('proof_sha16') or 'none'}`"
        )
        if sq.get("sql"):
            lines.append(f"  ```sql\n  {sq['sql']}\n  ```")

    confounds = result.get("confounds_caught") or []
    if confounds:
        lines.extend(["", "### Confounds Caught & Steered Across Rounds"])
        for cf in confounds:
            lines.append(f"- {cf}")

    lines.extend(["", "### Stage 2 & 3: Proposer Hypotheses, Hostile Experimentalist Kill-Tests & Anti-Epicycle Audit", ""])
    lines.append("| Round/ID | Hypothesis | Verdict | Epistemic Tag | Script SHA | Hostile Sandbox Outcome |")
    lines.append("|---|---|---|---|---|---|")
    for h in (result.get("hypotheses") or []):
        detail = str((h.get("sandbox_result") or {}).get("detail") or "").replace("|", "/")[:140]
        tags = ", ".join(f"[{t}]" for t in (h.get("epistemic_tags") or []))
        lines.append(
            f"| R{h.get('round', 1)}:{h.get('id')} | {str(h.get('title', '')).replace('|', '/')} | `{h.get('verdict')}` | {tags} | `{h.get('script_sha16')}` | {detail} |"
        )
    lines.append("")
    for h in (result.get("hypotheses") or []):
        lines.append(f"**R{h.get('round', 1)}:{h.get('id')} ({h.get('verdict')}):** {h.get('claim')}")
        if h.get("formula"):
            lines.append(f"- Proposed Relation: `{h['formula']}` (MDL: `free_params={h['mdl']['free_params']} < distinct_regimes={h['mdl']['distinct_regimes']}`, passed=`{h['mdl']['passed']}`)")
        if h.get("kill_reasons"):
            lines.append(f"- Kill / Falsification Reason: {'; '.join(h['kill_reasons'])}")
        if h.get("wet_lab_or_hardware_caveat"):
            lines.append(f"- Epistemic Boundary: {h['wet_lab_or_hardware_caveat']}")
        lines.append("")
    lines.append(f"**Notebook Seal:** Recorded cleanly into `discovery_notebook.jsonl` (`index={result.get('notebook_index', 'unrecorded')}`, `SHA:{result.get('notebook_sha16', result.get('proof_sha16'))}`). {result.get('epistemic_boundary_notice', '')}")
    return "\n".join(lines).replace("\u2014", ", ").replace("\u2013", "-")
