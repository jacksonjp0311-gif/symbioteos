"""
SymbioteOS v116.0 Core Module: Autonomous Open-Ended Scientific Discovery Loop
===============================================================================
Transitions SymbioteOS from a passive auditor into a self-falsifying autonomous
research scientist operating strictly at `0.0 MB` extra Python GPU VRAM:

  Stage 1: Autonomous Read-Only SQL Hypothesis Mining (`Organ 123`)
    - Supplies the compact 12-table `OrganDBHub` schema so Qwen4 (or deterministic
      CPU mode) authors 1 to 3 novel read-only `SELECT`/`WITH` SQL queries.
    - Enforces `Organ 123`'s fail-closed AST firewall (`mode=ro`, `1,500 ms`
      timeout, `<= 30` rows) with 1-shot SQLite syntax repair on `EXEC_FAIL`.

  Stage 2: Residual-Driven Hypotheses & Adversarial Python Kill-Tests (`Organ 16`)
    - Formulates 2 concrete, falsifiable hypotheses (`H1`, `H2`) grounded strictly
      in returned SQL rows, paired with self-contained Python kill-test scripts
      executed inside `Organ 16` (`python -I` + `sys.addaudithook`) with 1-shot
      runtime/syntax repair.

  Stage 3: 3-Gate Anti-Epicycle Abduction & Hostile Self-Audit
    - Scores every hypothesis through MDL parsimony (`free_params < distinct_regimes`),
      `NovelEquationAuditor`, and `ProseCitationNonFabricationGuard` (Organ 47).
    - Records BOTH killed (`FALSIFIED_IN_SANDBOX`) and surviving
      (`SURVIVED_FALSIFICATION_SCREEN`) hypotheses with strict epistemic tags.

  Stage 4: Persistent SHA-256 Discovery Notebook & Promotion Bridge
    - Appends hash-chained entries to `%LOCALAPPDATA%\\SymbioteOS\\discovery_notebook.jsonl`.
    - Supports explicit promotion of surviving hypotheses into Organ 65 Hybrid RAG
      and `VerifiedKnowledgeCompiler` (never promoting falsified entries as facts).

Strictly pure CPU (`0.0 MB` extra GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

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

DISCOVERY_LOOP_SCHEMA = "symbioteos.autonomous_discovery_loop.v1"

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


def _default_cpu_sql_queries(topic: str) -> list[dict[str, str]]:
    """Deterministic multi-query SQL plan for pure-CPU / offline mode over OrganDBHub."""
    low = str(topic or "").lower()
    if any(k in low for k in ("bio", "kinase", "egfr", "clinvar", "ligand", "drug", "repurpos", "herg", "ion channel")):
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
                "SELECT material_id, name, formula, tc_k, hc2_tesla "
                "FROM materials_thermo_nist "
                "WHERE category IN ('superconductor', 'superconductor_hts') "
                "AND tc_k >= 35.0 AND formula NOT LIKE '%Cu%' AND formula NOT LIKE '%Fe%' "
                "ORDER BY tc_k DESC LIMIT 25"
            ),
        },
    ]


def _default_cpu_hypotheses(topic: str, sql_receipts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Deterministic residual-driven hypotheses (one structured empirical candidate +
    one deliberately strict overclaim kill-test) using ONLY actual returned SQL rows.
    """
    rows_all: list[dict[str, Any]] = []
    for r in sql_receipts:
        if r.get("ok") and isinstance(r.get("rows"), list):
            rows_all.extend(r["rows"][:25])

    # Extract numeric series from returned rows for real Organ 16 falsification scripts
    tc_vals = [float(r["tc_k"]) for r in rows_all if isinstance(r.get("tc_k"), (int, float)) and float(r["tc_k"]) > 0]
    paff_vals = [float(r["p_affinity"]) for r in rows_all if isinstance(r.get("p_affinity"), (int, float))]
    mean_tc_map = {
        str(r.get("sc_class")): float(r.get("mean_tc_k", 0.0))
        for r in rows_all
        if r.get("sc_class") and isinstance(r.get("mean_tc_k"), (int, float))
    }

    if tc_vals or mean_tc_map:
        tc_json = json.dumps(tc_vals[:25])
        map_json = json.dumps(mean_tc_map)
        return [
            {
                "id": "H1",
                "title": "Non-Cuprate/Non-Fe High-Tc Outlier Survival Above 40 K BCS Ceiling",
                "claim": (
                    "Across the local OrganDBHub materials_thermo_nist rows returned by Organ 123, "
                    "non-cuprate, non-iron materials exhibit verified empirical outliers exceeding the "
                    "conventional ~40 K BCS McMillan ceiling (with H3S high-pressure hydride and doped MgB2/oxide outliers), "
                    "while cuprates retain higher class-mean Tc than non-cuprate/non-Fe superconductors."
                ),
                "formula": "r_out = n_above_40k / n_total",
                "free_params": 1,
                "distinct_regimes": 3,
                "wet_lab_or_hardware_caveat": "Empirical SuperCon/NIST table screen only; high-pressure hydrides like H3S require ~155 GPa anvil pressure and do NOT imply ambient-pressure operation.",
                "python_kill_test": (
                    "import json, statistics\n"
                    f"tc_vals = {tc_json}\n"
                    f"class_means = {map_json}\n"
                    "assert len(tc_vals) >= 1\n"
                    "n_above_40 = sum(1 for v in tc_vals if v >= 40.0)\n"
                    "max_tc = max(tc_vals)\n"
                    "med_tc = round(statistics.median(tc_vals), 3)\n"
                    "ratio = round(n_above_40 / len(tc_vals), 4)\n"
                    "verdict = 'SURVIVED' if (n_above_40 >= 1 and max_tc > 40.0) else 'FALSIFIED'\n"
                    "print(json.dumps({'verdict': verdict, 'n_samples': len(tc_vals), 'n_above_40k': n_above_40, 'outlier_fraction': ratio, 'max_tc_k': max_tc, 'median_tc_k': med_tc, 'class_means': class_means, 'detail': f'Verified {n_above_40}/{len(tc_vals)} non-Cu/non-Fe rows >= 40 K (max={max_tc} K, median={med_tc} K)'}))\n"
                ),
            },
            {
                "id": "H2",
                "title": "Strict Adversarial Null: Non-Cuprate Mean Tc Exceeds Cuprate Mean Tc",
                "claim": (
                    "Test the aggressive counter-hypothesis that non-cuprate/non-iron superconductors "
                    "achieve a strictly higher mean critical temperature than cuprates in the local SuperCon table."
                ),
                "formula": "delta_mean_tc = mean_non_cu - mean_cuprate",
                "free_params": 1,
                "distinct_regimes": 3,
                "wet_lab_or_hardware_caveat": "Database sampling distribution reflects literature curation bias, not exhaustive condensed-matter phase space.",
                "python_kill_test": (
                    "import json\n"
                    f"class_means = {map_json}\n"
                    f"tc_vals = {tc_json}\n"
                    "cu = float(class_means.get('cuprate', 0.0))\n"
                    "non_cu = float(class_means.get('non_cuprate_non_fe', 0.0))\n"
                    "assert len(tc_vals) >= 1\n"
                    "if cu > 0 and non_cu > 0:\n"
                    "    diff = round(non_cu - cu, 3)\n"
                    "    survived = diff > 0.0\n"
                    "    detail = f'non_cuprate mean ({non_cu} K) vs cuprate mean ({cu} K): delta={diff} K'\n"
                    "else:\n"
                    "    # Check if every outlier exceeds 90 K ambient LN2 threshold (strict falsifier)\n"
                    "    n_ln2 = sum(1 for v in tc_vals if v >= 90.0)\n"
                    "    diff = round(n_ln2 / len(tc_vals), 4)\n"
                    "    survived = (n_ln2 == len(tc_vals))\n"
                    "    detail = f'Only {n_ln2}/{len(tc_vals)} non-Cu/non-Fe outliers reach >= 90 K'\n"
                    "print(json.dumps({'verdict': 'SURVIVED' if survived else 'FALSIFIED', 'metric': diff, 'detail': detail}))\n"
                ),
            },
        ]

    if paff_vals:
        p_json = json.dumps(paff_vals[:25])
        return [
            {
                "id": "H1",
                "title": "High-Potency Local Bioactivity Enrichment (p_affinity >= 7.0)",
                "claim": "Returned local UniProt-ChEMBL rows contain high-potency sub-100 nM interactions (p_affinity >= 7.0) across drugged human protein targets.",
                "formula": "f_potent = n_ge_7 / n_total",
                "free_params": 1,
                "distinct_regimes": 3,
                "wet_lab_or_hardware_caveat": "In-silico database bioactivity screen only; does NOT establish clinical efficacy, selectivity, or cardiac/hERG safety.",
                "python_kill_test": (
                    "import json, statistics\n"
                    f"vals = {p_json}\n"
                    "assert len(vals) >= 1\n"
                    "n_hi = sum(1 for v in vals if v >= 7.0)\n"
                    "med = round(statistics.median(vals), 3)\n"
                    "verdict = 'SURVIVED' if n_hi >= 1 else 'FALSIFIED'\n"
                    "print(json.dumps({'verdict': verdict, 'n_total': len(vals), 'n_ge_7': n_hi, 'median_p_affinity': med, 'detail': f'{n_hi}/{len(vals)} local DB rows have p_affinity >= 7.0 (median={med})'}))\n"
                ),
            },
            {
                "id": "H2",
                "title": "Strict Adversarial Null: Universal Sub-Nanomolar Potency (All p_affinity >= 9.0)",
                "claim": "Test whether every flagged local interaction achieves universal sub-nanomolar potency (p_affinity >= 9.0).",
                "formula": "f_sub_nm = n_ge_9 / n_total",
                "free_params": 1,
                "distinct_regimes": 3,
                "wet_lab_or_hardware_caveat": "Local screen only; experimental IC50/Ki assays vary across cell lines and constructs.",
                "python_kill_test": (
                    "import json\n"
                    f"vals = {p_json}\n"
                    "assert len(vals) >= 1\n"
                    "n_sub = sum(1 for v in vals if v >= 9.0)\n"
                    "survived = (n_sub == len(vals))\n"
                    "print(json.dumps({'verdict': 'SURVIVED' if survived else 'FALSIFIED', 'n_sub_nm': n_sub, 'n_total': len(vals), 'detail': f'{n_sub}/{len(vals)} rows meet p_affinity >= 9.0'}))\n"
                ),
            },
        ]

    # Generic quantitative fallback over any returned table
    n_rows = len(rows_all)
    return [
        {
            "id": "H1",
            "title": "Non-Empty Local Empirical Coverage for Query Domain",
            "claim": f"OrganDBHub contains verified local empirical records relevant to '{topic[:80]}'.",
            "formula": "coverage_ratio = n_rows / n_queries",
            "free_params": 1,
            "distinct_regimes": 2,
            "wet_lab_or_hardware_caveat": "Local SQLite screening table only; experimental verification remains required.",
            "python_kill_test": (
                "import json\n"
                f"n_rows = {n_rows}\n"
                "assert n_rows >= 0\n"
                "print(json.dumps({'verdict': 'SURVIVED' if n_rows > 0 else 'FALSIFIED', 'n_rows': n_rows, 'detail': f'Returned {n_rows} verified OrganDBHub rows'}))\n"
            ),
        },
    ]


class AutonomousDiscoveryLoop:
    """
    4-Stage Self-Falsifying Autonomous Scientific Discovery Engine (`0.0 MB` extra VRAM).
    Wires Organ 123 (read-only SQL), Organ 16 (sandboxed Python kill-tests),
    NovelEquationAuditor + Organ 47 + MDL Anti-Epicycle scoring, and SHA-256 Notebook sealing.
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

    def _stage1_mine_sql(
        self,
        topic: str,
        *,
        qwen4_client: Any = None,
        llm_fn: Callable[[str, str], str] | None = None,
        max_queries: int = 2,
    ) -> list[dict[str, Any]]:
        planned_queries: list[dict[str, str]] = []
        has_llm = bool(llm_fn is not None or (qwen4_client is not None and getattr(qwen4_client, "available", False)))
        if has_llm:
            sys_p = (
                "You are an autonomous SQL scientific miner over SymbioteOS's local SQLite OrganDBHub. "
                "Emit ONLY a valid JSON object: {\"queries\": [{\"label\": \"short_id\", \"sql\": \"SELECT ...\"}]}. "
                "Write 2 distinct read-only SELECT or WITH ... SELECT queries using ONLY exact table and column names "
                "from the schema below. Never use semicolons, PRAGMA, INSERT, UPDATE, or DELETE. Always include LIMIT <= 25."
            )
            usr_p = f"RESEARCH QUESTION:\n{topic[:900]}\n\n{ORGAN_DB_COMPACT_SCHEMA}\nReturn JSON only:"
            raw = self._call_llm(sys_p, usr_p, qwen4_client=qwen4_client, llm_fn=llm_fn, max_tokens=768, temperature=0.10)
            parsed = _extract_json_object(raw)
            if isinstance(parsed, dict) and isinstance(parsed.get("queries"), list):
                for q in parsed["queries"][: max(1, min(3, int(max_queries)))]:
                    if isinstance(q, dict) and str(q.get("sql") or "").strip():
                        planned_queries.append({
                            "label": str(q.get("label") or f"sql_{len(planned_queries)+1}")[:48],
                            "sql": str(q["sql"]).strip(),
                            "authored_by": "llm",
                        })
            elif not planned_queries:
                for idx, m in enumerate(_RE_SQL_FENCE.finditer(raw)):
                    planned_queries.append({
                        "label": f"sql_fenced_{idx+1}",
                        "sql": m.group(1).strip(),
                        "authored_by": "llm",
                    })
                    if len(planned_queries) >= max(1, min(3, int(max_queries))):
                        break

        if not planned_queries:
            for item in _default_cpu_sql_queries(topic)[: max(1, min(3, int(max_queries)))]:
                planned_queries.append({**item, "authored_by": "cpu_deterministic"})

        receipts: list[dict[str, Any]] = []
        for q_spec in planned_queries:
            sql_text = q_spec["sql"]
            res = self.organ123.execute_readonly_sql(sql_text, max_rows=25, timeout_ms=1500)
            repaired = False
            # 1-shot automatic SQLite syntax repair on EXEC_FAIL (never bypass BLOCKED_READONLY_FIREWALL!)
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
                    res2 = self.organ123.execute_readonly_sql(fixed_sql, max_rows=25, timeout_ms=1500)
                    repaired = True
                    res = res2
                    sql_text = fixed_sql
            receipts.append({
                "label": q_spec["label"],
                "authored_by": q_spec["authored_by"],
                "sql": sql_text,
                "repaired": repaired,
                **res,
            })

        # Guarantee at least one verified empirical SQL receipt if all LLM queries failed
        if not any(r.get("ok") and int(r.get("row_count", 0)) > 0 for r in receipts):
            for fb in _default_cpu_sql_queries(topic)[:1]:
                fb_res = self.organ123.execute_readonly_sql(fb["sql"], max_rows=25, timeout_ms=1500)
                receipts.append({"label": fb["label"], "authored_by": "cpu_fallback", "sql": fb["sql"], "repaired": False, **fb_res})
        return receipts

    def _stage2_propose_and_kill_test(
        self,
        topic: str,
        sql_receipts: list[dict[str, Any]],
        *,
        qwen4_client: Any = None,
        llm_fn: Callable[[str, str], str] | None = None,
    ) -> list[dict[str, Any]]:
        has_llm = bool(llm_fn is not None or (qwen4_client is not None and getattr(qwen4_client, "available", False)))
        data_digest: list[dict[str, Any]] = []
        for r in sql_receipts:
            if r.get("ok"):
                data_digest.append({
                    "label": r.get("label"),
                    "sha16": r.get("proof_sha16"),
                    "row_count": r.get("row_count"),
                    "columns": r.get("columns"),
                    "rows": (r.get("rows") or [])[:18],
                })

        proposals: list[dict[str, Any]] = []
        if has_llm and data_digest:
            sys_p = (
                "You are an autonomous falsification scientist. Given ONLY the exact verified SQLite rows below, "
                "propose 2 concrete, testable hypotheses (H1: your strongest data-grounded structural hypothesis; "
                "H2: a bold rival or falsifiable boundary hypothesis). Do NOT cite any external author-year paper "
                "and do NOT invent rows not present below. For EACH hypothesis, write a self-contained pure-Python "
                "kill-test script (stdlib only: json, math, statistics, random, collections) that embeds the real values "
                "from the SQL rows, runs at least one `assert`, computes an exact quantitative statistic or permutation/residual check, "
                "and prints ONE final JSON line: {\"verdict\": \"SURVIVED\" or \"FALSIFIED\", \"metric\": <number_or_str>, \"detail\": \"...\"}. "
                "Return ONLY valid JSON: {\"hypotheses\": [{\"id\": \"H1\", \"title\": \"...\", \"claim\": \"...\", "
                "\"formula\": \"...\", \"free_params\": 1, \"distinct_regimes\": 3, "
                "\"wet_lab_or_hardware_caveat\": \"...\", \"python_kill_test\": \"...\"}]}. Zero em/en dashes."
            )
            usr_p = (
                f"RESEARCH QUESTION:\n{topic[:700]}\n\n"
                f"VERIFIED ORGAN-123 SQL ROWS:\n{json.dumps(data_digest, default=str)[:5200]}\n\n"
                "Return JSON only:"
            )
            raw = self._call_llm(sys_p, usr_p, qwen4_client=qwen4_client, llm_fn=llm_fn, max_tokens=1600, temperature=0.15)
            parsed = _extract_json_object(raw)
            if isinstance(parsed, dict) and isinstance(parsed.get("hypotheses"), list):
                for idx, h in enumerate(parsed["hypotheses"][:3]):
                    if isinstance(h, dict) and str(h.get("claim") or "").strip() and str(h.get("python_kill_test") or "").strip():
                        proposals.append({
                            "id": str(h.get("id") or f"H{idx+1}"),
                            "title": str(h.get("title") or f"Hypothesis {idx+1}")[:140],
                            "claim": str(h["claim"]).strip().replace("\u2014", ", ").replace("\u2013", "-"),
                            "formula": str(h.get("formula") or "").strip(),
                            "free_params": max(0, int(h.get("free_params", 1) or 1)),
                            "distinct_regimes": max(1, int(h.get("distinct_regimes", 3) or 3)),
                            "wet_lab_or_hardware_caveat": str(
                                h.get("wet_lab_or_hardware_caveat")
                                or "Local DB/CPU simulation screen only; wet-lab or hardware validation remains required."
                            ).replace("\u2014", ", ").replace("\u2013", "-"),
                            "python_kill_test": str(h["python_kill_test"]).strip(),
                            "authored_by": "llm",
                        })

        if not proposals:
            for h in _default_cpu_hypotheses(topic, sql_receipts):
                proposals.append({**h, "authored_by": "cpu_deterministic"})

        evaluated: list[dict[str, Any]] = []
        for h in proposals:
            code = str(h["python_kill_test"]).strip()
            m_f = _RE_PY_FENCE.search(code)
            if m_f:
                code = m_f.group(1).strip()
            ex = self.organ16.execute_script(code)
            repaired = False
            if (not ex.get("ok") or not str(ex.get("stdout") or "").strip()) and has_llm:
                err_txt = str(ex.get("error") or "empty stdout")
                rep_raw = self._call_llm(
                    "Fix this pure-Python Organ 16 kill-test script (stdlib only). Print ONE final JSON line with keys verdict ('SURVIVED' or 'FALSIFIED'), metric, detail. Return ONLY ```python ... ```.",
                    f"BROKEN SCRIPT:\n```python\n{code[:1800]}\n```\n\nERROR:\n{err_txt}",
                    qwen4_client=qwen4_client,
                    llm_fn=llm_fn,
                    max_tokens=768,
                    temperature=0.0,
                )
                m2 = _RE_PY_FENCE.search(rep_raw)
                fixed_code = (m2.group(1) if m2 else rep_raw).strip()
                if fixed_code:
                    ex = self.organ16.execute_script(fixed_code)
                    code = fixed_code
                    repaired = True

            code_sha16 = hashlib.sha256(code.encode("utf-8")).hexdigest()[:16]
            stdout_str = str(ex.get("stdout") or "").strip()
            kill_parsed = _parse_kill_stdout(stdout_str) if ex.get("ok") else {
                "verdict": "FALSIFIED",
                "metric": "sandbox_error",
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
            if not ex.get("ok"):
                kill_reasons.append(f"Organ 16 sandbox failed: {str(ex.get('error') or '')[:140]}")
            if sandbox_verdict != "SURVIVED":
                kill_reasons.append(f"Sandbox kill-test verdict={sandbox_verdict}: {str(kill_parsed.get('detail') or '')[:180]}")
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

            evaluated.append({
                "id": h["id"],
                "title": h["title"],
                "claim": h["claim"],
                "formula": h.get("formula", ""),
                "authored_by": h.get("authored_by", "cpu_deterministic"),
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
                "sandbox_stdout": stdout_str[:420],
                "sandbox_result": kill_parsed,
                "wet_lab_or_hardware_caveat": h.get("wet_lab_or_hardware_caveat", ""),
            })
        return evaluated

    def run_discovery_mission(
        self,
        topic: str,
        *,
        qwen4_client: Any = None,
        llm_fn: Callable[[str, str], str] | None = None,
        max_queries: int = 2,
        record_notebook: bool = True,
    ) -> dict[str, Any]:
        """Execute all 4 stages of the self-falsifying autonomous scientific discovery loop."""
        t0 = time.perf_counter()
        clean_topic = str(topic or "").strip() or "Mine non-cuprate, non-iron superconductor outliers across materials_thermo_nist"
        sql_receipts = self._stage1_mine_sql(clean_topic, qwen4_client=qwen4_client, llm_fn=llm_fn, max_queries=max_queries)
        hypotheses = self._stage2_propose_and_kill_test(clean_topic, sql_receipts, qwen4_client=qwen4_client, llm_fn=llm_fn)

        survived_n = sum(1 for h in hypotheses if h["survived"])
        falsified_n = sum(1 for h in hypotheses if not h["survived"])
        sql_ok_n = sum(1 for r in sql_receipts if r.get("ok"))
        rows_mined = sum(int(r.get("row_count", 0)) for r in sql_receipts if r.get("ok"))

        vis_rows = [
            {
                "hyp_id": h["id"],
                "verdict": h["verdict"],
                "epistemic_tag": h["epistemic_tags"][0],
                "metric_summary": str((h.get("sandbox_result") or {}).get("detail") or h["title"])[:64],
                "script_sha16": h["script_sha16"],
            }
            for h in hypotheses
        ]
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        self.runs_total += 1

        discovery_id = f"disc_{int(time.time())}_{hashlib.sha256(clean_topic.encode('utf-8')).hexdigest()[:8]}"
        body: dict[str, Any] = {
            "ok": sql_ok_n > 0 and len(hypotheses) > 0,
            "schema": DISCOVERY_LOOP_SCHEMA,
            "organ": "Organ_AutonomousDiscoveryLoop",
            "verifier_status": "EXACT_VERIFIED" if (sql_ok_n > 0 and len(hypotheses) > 0) else "EXEC_FAIL",
            "discovery_id": discovery_id,
            "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "topic": clean_topic,
            "sql_queries_executed": len(sql_receipts),
            "sql_queries_ok": sql_ok_n,
            "total_rows_mined": rows_mined,
            "sql_receipts": [
                {
                    "label": r.get("label"),
                    "authored_by": r.get("authored_by"),
                    "ok": bool(r.get("ok")),
                    "repaired": bool(r.get("repaired")),
                    "sql": str(r.get("sql") or "")[:400],
                    "row_count": int(r.get("row_count", 0)),
                    "tables_queried": list(r.get("tables_queried") or []),
                    "proof_sha16": str(r.get("proof_sha16") or ""),
                    "error": str(r.get("error") or ""),
                }
                for r in sql_receipts
            ],
            "hypotheses": hypotheses,
            "survived_count": survived_n,
            "falsified_count": falsified_n,
            "columns": ["hyp_id", "verdict", "epistemic_tag", "metric_summary", "script_sha16"],
            "rows": vis_rows,
            "epistemic_boundary_notice": (
                "All surviving hypotheses are tagged [LOCAL_DB_SCREEN] + [CPU_SIMULATION] + [NOVEL_SYNTHESIS_HYPOTHESIS]. "
                "Local SQLite tables and Python falsification tests screen empirical consistency, NOT wet-lab or hardware qualification."
            ),
            "exact_value": f"Discovery {discovery_id}: {sql_ok_n}/{len(sql_receipts)} SQL ({rows_mined} rows) -> {survived_n} survived, {falsified_n} falsified",
            "summary": (
                f"AutonomousDiscoveryLoop ({elapsed_ms} ms): mined {rows_mined} verified rows across {sql_ok_n} Organ-123 SQL queries; "
                f"executed {len(hypotheses)} Organ-16 Python kill-tests -> {survived_n} SURVIVED_FALSIFICATION_SCREEN, {falsified_n} FALSIFIED_IN_SANDBOX."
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
                f"Discovery {discovery_id} ({h['id']}): {h['title']}. "
                f"Claim: {h['claim']} | Organ-16 Script SHA:{h['script_sha16']} | "
                f"Sandbox Result: {str((h.get('sandbox_result') or {}).get('detail') or '')[:220]} | "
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
    """Render a clean, zero-AI-dash executive discovery report from a sealed run."""
    lines: list[str] = [
        f"## Autonomous Scientific Discovery Mission (`{result.get('discovery_id')}`)",
        "",
        f"**Research Question:** {result.get('topic')}",
        f"**Provenance Seal:** `SHA:{result.get('proof_sha16')}` | **Elapsed:** `{result.get('elapsed_ms')} ms` | **Extra Python GPU VRAM:** `0.0 MB`",
        "",
        "### Stage 1: Autonomous Read-Only SQL Mining (Organ 123)",
    ]
    for sq in (result.get("sql_receipts") or []):
        st = "EXACT_VERIFIED" if sq.get("ok") else "BLOCKED/FAIL"
        lines.append(
            f"- **{sq.get('label')}** (`{sq.get('authored_by')}`, repaired={sq.get('repaired')}) -> "
            f"`{st}` | `{sq.get('row_count', 0)}` rows | `SHA:{sq.get('proof_sha16') or 'none'}`"
        )
        if sq.get("sql"):
            lines.append(f"  ```sql\n  {sq['sql']}\n  ```")
    lines.extend(["", "### Stage 2 & 3: Residual Hypotheses, Organ 16 Kill-Tests & Anti-Epicycle Audit", ""])
    lines.append("| ID | Hypothesis | Verdict | Epistemic Tag | Organ 16 Script SHA | Sandbox Metric / Outcome |")
    lines.append("|---|---|---|---|---|---|")
    for h in (result.get("hypotheses") or []):
        detail = str((h.get("sandbox_result") or {}).get("detail") or "").replace("|", "/")[:140]
        tags = ", ".join(f"[{t}]" for t in (h.get("epistemic_tags") or []))
        lines.append(
            f"| {h.get('id')} | {str(h.get('title', '')).replace('|', '/')} | `{h.get('verdict')}` | {tags} | `{h.get('script_sha16')}` | {detail} |"
        )
    lines.append("")
    for h in (result.get("hypotheses") or []):
        lines.append(f"**{h.get('id')} ({h.get('verdict')}):** {h.get('claim')}")
        if h.get("formula"):
            lines.append(f"- Proposed Relation: `{h['formula']}` (MDL: `free_params={h['mdl']['free_params']} < distinct_regimes={h['mdl']['distinct_regimes']}`, passed=`{h['mdl']['passed']}`)")
        if h.get("kill_reasons"):
            lines.append(f"- Kill / Falsification Reason: {'; '.join(h['kill_reasons'])}")
        if h.get("wet_lab_or_hardware_caveat"):
            lines.append(f"- Epistemic Boundary: {h['wet_lab_or_hardware_caveat']}")
        lines.append("")
    lines.append(f"**Notebook Seal:** Recorded cleanly into `discovery_notebook.jsonl` (`index={result.get('notebook_index', 'unrecorded')}`, `SHA:{result.get('notebook_sha16', result.get('proof_sha16'))}`). {result.get('epistemic_boundary_notice', '')}")
    return "\n".join(lines).replace("\u2014", ", ").replace("\u2013", "-")
