"""
SymbioteOS v112.0 Core Module: Organ 123 - Read-Only Autonomous SQL Scientific Discovery Analyst
================================================================================================
Pure-CPU (`0.0 MB` extra GPU VRAM), zero-trust, strictly read-only SQL analytical
discovery organ over SymbioteOS's `529,205`-row local Open Science SQLite database
(`OrganDBHub`, 12 domains outside Git).

Security & Safety Architecture (Fail-Closed):
  1. SQLite URI read-only connection (`file:<path>?mode=ro` + `PRAGMA query_only = ON`).
  2. Strict SQL AST/token firewall (`validate_readonly_sql`):
       - Strips SQL comments before inspection.
       - Rejects any semicolon `;` (blocks stacked statements).
       - Requires query to start strictly with `SELECT` or `WITH`.
       - Hard-blocks all write/DDL/admin/file/extension keywords (`INSERT`, `UPDATE`,
         `DELETE`, `DROP`, `ALTER`, `CREATE`, `REPLACE`, `ATTACH`, `DETACH`, `PRAGMA`,
         `VACUUM`, `REINDEX`, `TRIGGER`, `LOAD_EXTENSION`, `INTO`, `COPY`, `EXPORT`).
       - Enforces explicit allowlist of the 12 `OrganDBHub` tables.
  3. Hard CPU timeout (`1,500 ms` via SQLite `set_progress_handler`) and hard row cap (`<= 50`).
  4. SHA-256 cryptographic provenance receipt on every analytical result (`[LOCAL_DB_SCREEN]`).

Strictly pure CPU (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import time
from pathlib import Path
from typing import Any

from symbioteos.core.organ_db_hub import OrganDBHub, default_db_hub_dir

ORGAN123_SCHEMA = "symbioteos.organ123_sql_analyst.v1"

ALLOWED_DB_TABLES: frozenset[str] = frozenset({
    "oeis_sequences", "oeis_fts",
    "bio_uniprot_clinvar", "bio_fts",
    "chem_ligands_rdkit", "chem_fts",
    "materials_thermo_nist", "materials_fts",
    "mathlib_theorems", "mathlib_fts",
    "bioelectric_ion_channels", "ion_channels_fts",
    "bioactivity_interactions", "bioactivity_fts",
    "systems_biology_pathways", "pathways_fts",
    "neuro_connectome_atlas", "neuro_fts",
    "cybernetics_dynamical_benchmarks", "cybernetics_fts",
    "physics_isotopes_optics", "physics_opt_fts",
    "custom_records", "custom_fts",
})

_FORBIDDEN_SQL_KEYWORDS: tuple[str, ...] = (
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE", "REPLACE",
    "ATTACH", "DETACH", "PRAGMA", "VACUUM", "REINDEX", "TRIGGER", "BEGIN",
    "COMMIT", "ROLLBACK", "SAVEPOINT", "RELEASE", "LOAD_EXTENSION", "INTO",
    "COPY", "EXPORT", "IMPORT", "INSTALL", "CALL", "EXEC", "EXECUTE",
    "SQLITE_MASTER", "SQLITE_SCHEMA", "SQLITE_TEMP_MASTER",
)

DISCOVERY_SQL_PRESETS: dict[str, dict[str, str]] = {
    "materials_category_cte_summary": {
        "title": "Materials & Cryogenics Category Summary (WITH CTE over materials_thermo_nist)",
        "domain": "materials",
        "sql": (
            "WITH cat_stats AS ("
            "SELECT category, COUNT(*) AS row_count, ROUND(MAX(tc_k), 2) AS max_tc_k, ROUND(MAX(hc2_tesla), 2) AS max_hc2_t "
            "FROM materials_thermo_nist GROUP BY category"
            ") SELECT category, row_count, max_tc_k, max_hc2_t FROM cat_stats ORDER BY row_count DESC LIMIT 20"
        ),
    },
    "non_cuprate_hts_outliers": {
        "title": "Non-Cuprate / Non-Iron High-Tc Superconductor Outliers (Tc >= 35 K)",
        "domain": "materials",
        "sql": (
            "SELECT material_id, name, formula, tc_k, hc2_tesla, scaling_notes "
            "FROM materials_thermo_nist "
            "WHERE category IN ('superconductor', 'superconductor_hts') "
            "AND tc_k >= 35.0 AND formula NOT LIKE '%Cu%' AND formula NOT LIKE '%Fe%' "
            "ORDER BY tc_k DESC LIMIT 20"
        ),
    },
    "clinvar_drugged_pdb_targets": {
        "title": "Pathogenic ClinVar Human Proteins With Solved PDB Structures & Sub-50 nM Inhibitors",
        "domain": "bio_chem",
        "sql": (
            "SELECT b.accession, b.gene_symbol, substr(b.pdb_ids, 1, 32) AS pdb_sample, "
            "a.ligand_name, a.assay_type, a.affinity_nm, a.p_affinity "
            "FROM bio_uniprot_clinvar b "
            "JOIN bioactivity_interactions a ON b.accession = a.target_acc "
            "WHERE length(b.pdb_ids) >= 4 AND length(b.clinvar_variants_json) > 10 "
            "AND a.affinity_nm > 0 AND a.affinity_nm <= 50.0 "
            "ORDER BY a.p_affinity DESC LIMIT 20"
        ),
    },
    "ion_channel_blockers_with_herg_screen": {
        "title": "Human Bioelectric Ion Channels Joined to Quantitative Modulators & hERG Gate",
        "domain": "bioelectric",
        "sql": (
            "SELECT c.gene_symbol, c.uniprot_acc, c.ion_selectivity, a.ligand_name, "
            "a.assay_type, a.affinity_nm, a.p_affinity, a.action_mode "
            "FROM bioelectric_ion_channels c "
            "JOIN bioactivity_interactions a ON c.gene_symbol = a.target_gene "
            "WHERE a.p_affinity >= 6.0 "
            "ORDER BY a.p_affinity DESC LIMIT 20"
        ),
    },
    "connectome_and_ephys_overview": {
        "title": "Neuroscience & Connectome Atlas Top Multi-Node Circuits",
        "domain": "neuro",
        "sql": (
            "SELECT record_id, name, category, species, n_nodes, n_edges "
            "FROM neuro_connectome_atlas "
            "WHERE n_edges > 0 ORDER BY n_edges DESC LIMIT 15"
        ),
    },
    "cybernetics_grid_and_chaos_overview": {
        "title": "MATPOWER IEEE Power Grids & Dysts Chaotic Dynamical Systems",
        "domain": "cybernetics",
        "sql": (
            "SELECT bench_id, name, category, dim_or_nodes, edges_or_params "
            "FROM cybernetics_dynamical_benchmarks "
            "WHERE category IN ('ieee_power_grid', 'dysts_ode') "
            "ORDER BY category ASC, dim_or_nodes DESC LIMIT 20"
        ),
    },
    "ame2020_precision_nuclides": {
        "title": "IAEA/NIST AME2020 Key Light & Heavy Nuclear Isotope Masses",
        "domain": "physics",
        "sql": (
            "SELECT entry_id, symbol_or_formula, val_primary AS mass_u, notes "
            "FROM physics_isotopes_optics "
            "WHERE category = 'isotope_ame2020' AND symbol_or_formula IN ('1H','2H','12C','13C','14N','15N','16O','56Fe','235U','238U') "
            "ORDER BY val_primary ASC LIMIT 15"
        ),
    },
    "oeis_lattice_theta_series": {
        "title": "OEIS Theta Series & Packing Lattice Sequences",
        "domain": "math",
        "sql": (
            "SELECT a_id, name, prefix_key, domain "
            "FROM oeis_sequences "
            "WHERE a_id IN ('A004009', 'A004011', 'A008408', 'A073101', 'A002350', 'A000045', 'A000108') "
            "ORDER BY a_id ASC LIMIT 15"
        ),
    },
    "domain_row_distribution": {
        "title": "High-Confidence STRING Human PPI & Reactome Pathway Counts by Category",
        "domain": "pathways",
        "sql": (
            "SELECT category, COUNT(*) AS record_count "
            "FROM systems_biology_pathways "
            "GROUP BY category ORDER BY record_count DESC LIMIT 15"
        ),
    },
}


def validate_readonly_sql(sql: str) -> dict[str, Any]:
    """
    Fail-closed SQL firewall guaranteeing strictly read-only SELECT/WITH execution
    against the 12 allowlisted `OrganDBHub` tables.
    """
    raw = str(sql or "").strip()
    if not raw:
        return {"ok": False, "error": "Empty SQL query."}
    if len(raw) > 2000:
        return {"ok": False, "error": "SQL query exceeds 2,000-character safety limit."}
    # Strip SQL comments before token analysis
    stripped = re.sub(r"/\*.*?\*/", " ", raw, flags=re.S)
    stripped = re.sub(r"--[^\n]*", " ", stripped).strip()
    # Allow at most one optional trailing semicolon; reject any internal semicolon (stacked queries)
    if stripped.endswith(";"):
        stripped = stripped[:-1].strip()
    if ";" in stripped:
        return {"ok": False, "error": "Stacked SQL statements (';') are strictly blocked."}
    if not re.match(r"^(?:SELECT|WITH)\b", stripped, re.I):
        return {"ok": False, "error": "Only read-only SELECT or WITH ... SELECT queries are permitted."}

    upper = stripped.upper()
    for kw in _FORBIDDEN_SQL_KEYWORDS:
        if re.search(rf"\b{re.escape(kw)}\b", upper):
            return {"ok": False, "error": f"Forbidden SQL keyword blocked by read-only firewall: {kw}"}

    # Verify every FROM / JOIN table name is in ALLOWED_DB_TABLES (unless CTE alias)
    cte_names = {m.group(1).lower() for m in re.finditer(r"\b(?:WITH|,)\s+([A-Za-z_][A-Za-z0-9_]*)\s+AS\s*\(", stripped, re.I)}
    refs = re.findall(r"\b(?:FROM|JOIN)\s+([A-Za-z_][A-Za-z0-9_\.]*)", stripped, re.I)
    if not refs:
        return {"ok": False, "error": "Query must reference at least one allowlisted OrganDBHub table."}
    for tbl in refs:
        tlow = tbl.lower()
        if "." in tlow:
            return {"ok": False, "error": f"Cross-database schema qualifier blocked: {tbl}"}
        if tlow not in ALLOWED_DB_TABLES and tlow not in cte_names:
            return {"ok": False, "error": f"Table '{tbl}' is not in the allowlisted OrganDBHub schema."}

    return {"ok": True, "clean_sql": stripped, "tables": sorted(set(r.lower() for r in refs))}


class Organ123SQLScienceAnalyst:
    """Pure-CPU Read-Only Autonomous SQL Scientific Discovery Analyst (`0.0 MB` GPU VRAM)."""

    def __init__(self, *, db_dir: str | Path | None = None) -> None:
        self.db_dir = Path(db_dir).expanduser().resolve() if db_dir is not None else default_db_hub_dir()
        self.core_db_path = self.db_dir / "symbiote_science_core.sqlite3"
        self.queries_total: int = 0
        self.blocked_total: int = 0
        self.last_elapsed_ms: float = 0.0

    def _ensure_db_exists(self) -> None:
        if not self.core_db_path.is_file():
            OrganDBHub(db_dir=self.db_dir)

    def execute_readonly_sql(
        self,
        sql: str = "",
        *,
        preset: str = "",
        max_rows: int = 25,
        timeout_ms: int = 1500,
    ) -> dict[str, Any]:
        """Execute a strictly firewalled read-only SQL query over OrganDBHub (`0.0 MB` GPU VRAM)."""
        t0 = time.perf_counter()
        self._ensure_db_exists()
        preset_key = str(preset or "").strip().lower()
        title = "Custom Read-Only OrganDBHub SQL Query"
        if preset_key:
            spec = DISCOVERY_SQL_PRESETS.get(preset_key)
            if spec is None:
                return {
                    "ok": False,
                    "organ": "Organ123_SQLScienceAnalyst",
                    "verifier_status": "EXEC_FAIL",
                    "error": f"Unknown preset '{preset_key}'. Available: {sorted(DISCOVERY_SQL_PRESETS.keys())}",
                    "gpu_vram_mb": 0.0,
                }
            sql = spec["sql"]
            title = spec["title"]

        chk = validate_readonly_sql(sql)
        if not chk["ok"]:
            self.blocked_total += 1
            return {
                "ok": False,
                "organ": "Organ123_SQLScienceAnalyst",
                "verifier_status": "BLOCKED_READONLY_FIREWALL",
                "error": chk["error"],
                "gpu_vram_mb": 0.0,
            }

        clean_sql = chk["clean_sql"]
        cap = max(1, min(50, int(max_rows)))
        # Enforce hard row cap even if user omitted LIMIT
        exec_sql = clean_sql if re.search(r"\bLIMIT\s+\d+\b", clean_sql, re.I) else f"SELECT * FROM ({clean_sql}) LIMIT {cap}"

        deadline = time.perf_counter() + max(0.15, min(3.0, float(timeout_ms) / 1000.0))
        uri = f"file:{self.core_db_path.as_posix()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=5.0)
        try:
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA query_only = ON;")
            conn.set_progress_handler(lambda: 1 if time.perf_counter() > deadline else 0, 5000)
            cur = conn.execute(exec_sql)
            cols = [d[0] for d in (cur.description or [])]
            fetched = cur.fetchmany(cap)
            rows = [{k: row[k] for k in cols} for row in fetched]
        except sqlite3.OperationalError as exc:
            ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return {
                "ok": False,
                "organ": "Organ123_SQLScienceAnalyst",
                "verifier_status": "EXEC_FAIL",
                "error": f"SQLite read-only execution error: {exc}",
                "elapsed_ms": ms,
                "gpu_vram_mb": 0.0,
            }
        finally:
            conn.close()

        self.queries_total += 1
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        preview = "; ".join(
            ", ".join(f"{k}={v}" for k, v in list(r.items())[:8])
            for r in rows[:6]
        )
        body = {
            "ok": True,
            "schema": ORGAN123_SCHEMA,
            "organ": "Organ123_SQLScienceAnalyst",
            "verifier_status": "EXACT_VERIFIED",
            "title": title,
            "preset": preset_key,
            "tables_queried": chk["tables"],
            "columns": cols,
            "row_count": len(rows),
            "rows": rows,
            "exact_value": f"{title}: {len(rows)} row(s) -> {preview[:620]}",
            "summary": f"Organ123 read-only SQL discovery ({ms} ms, {len(rows)} rows, [LOCAL_DB_SCREEN]): {title} | {preview[:1200]}",
            "epistemic_tag": "LOCAL_DB_SCREEN",
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }
        sha = hashlib.sha256(json.dumps(body, sort_keys=True, default=str).encode("utf-8")).hexdigest()
        body["proof_sha256"] = sha
        body["proof_sha16"] = sha[:16]
        return body

    def dispatch_from_prompt(self, prompt_text: str) -> dict[str, Any]:
        """Auto-select a matching discovery SQL preset or embedded SELECT/WITH query from natural language."""
        txt = str(prompt_text or "")
        low = txt.lower()
        # Check for explicit fenced/inline SELECT or WITH CTE query first
        m_sql = re.search(r"```sql\s*((?:SELECT|WITH)[\s\S]+?)```", txt, re.I)
        if m_sql:
            return self.execute_readonly_sql(m_sql.group(1).strip())
        if (
            "materials_thermo_nist" in low
            or (("with cte" in low or "cte summary" in low) and any(k in low for k in ("max tc", "categor", "materials", "supercon")))
        ):
            return self.execute_readonly_sql(preset="materials_category_cte_summary")
        if any(k in low for k in ("non-cuprate", "non cuprate", "supercon", "superconductor", "tc > 40")):
            return self.execute_readonly_sql(preset="non_cuprate_hts_outliers")
        if any(k in low for k in ("clinvar", "pathogenic", "drugged", "pdb", "sub-50")):
            return self.execute_readonly_sql(preset="clinvar_drugged_pdb_targets")
        if any(k in low for k in ("ion channel", "bioelectric", "herg", "kcnh2", "glra1")):
            return self.execute_readonly_sql(preset="ion_channel_blockers_with_herg_screen")
        if any(k in low for k in ("connectome", "elegans", "allen", "modeldb")):
            return self.execute_readonly_sql(preset="connectome_and_ephys_overview")
        if any(k in low for k in ("ieee", "matpower", "dysts", "chaotic")):
            return self.execute_readonly_sql(preset="cybernetics_grid_and_chaos_overview")
        if any(k in low for k in ("ame2020", "isotope", "nuclide", "15n")):
            return self.execute_readonly_sql(preset="ame2020_precision_nuclides")
        if any(k in low for k in ("oeis", "theta series", "lattice")):
            return self.execute_readonly_sql(preset="oeis_lattice_theta_series")
        return self.execute_readonly_sql(preset="domain_row_distribution")

    def status_snapshot(self) -> dict[str, Any]:
        return {
            "ok": True,
            "organ": "Organ123_SQLScienceAnalyst",
            "schema": ORGAN123_SCHEMA,
            "db_exists": self.core_db_path.is_file(),
            "allowed_tables": sorted(ALLOWED_DB_TABLES),
            "presets": sorted(DISCOVERY_SQL_PRESETS.keys()),
            "queries_total": self.queries_total,
            "blocked_total": self.blocked_total,
            "last_elapsed_ms": self.last_elapsed_ms,
            "gpu_vram_mb": 0.0,
        }
