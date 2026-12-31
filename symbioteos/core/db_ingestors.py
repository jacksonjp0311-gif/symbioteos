"""
SymbioteOS v105.0 Core Module: Growing Tier-2 Local Scientific Dataset Ingestors
================================================================================
Opt-in, path-jailed, disk-quota-checked pure-CPU ingestors allowing James to grow
local scientific databases inside `%LOCALAPPDATA%\\SymbioteOS\\databases\\` (outside Git)
with dry-run byte estimation and SHA-256 provenance manifests:

  Supported Local Formats (zero silent external downloads):
    - `oeis`      : local OEIS `stripped` / `stripped.gz` + optional `names` / `names.gz`
    - `chem`      : local `.smi`, `.csv`, `.tsv` compound libraries -> RDKit Morgan FP + Murcko
    - `bio`       : local UniProt / ClinVar `.tsv`, `.csv`, `.txt(.gz)` -> `bio_uniprot_clinvar`
    - `materials` : local SuperCon / NIST `.csv`, `.tsv`, `.jsonl`, `.parquet` -> `materials_thermo_nist`
    - `mathlib`   : local Mathlib4 `.json` / `.jsonl` theorem declarations -> `mathlib_theorems`
    - `custom`    : any local `.csv`, `.tsv`, `.jsonl`, `.parquet` -> `custom_records` + `custom_fts`

Strictly pure CPU (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import re
import time
from pathlib import Path
from typing import Any, Iterator

from symbioteos.core.organ_db_hub import (
    OrganDBHub,
    _compute_rdkit_ligand_props,
    normalize_sequence_prefix,
)

SUPPORTED_PACK_TYPES = ("oeis", "chem", "bio", "materials", "mathlib", "custom")


def _file_sha256(path: Path, max_bytes: int = 64 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    read_total = 0
    with open(path, "rb") as fh:
        while read_total < max_bytes:
            chunk = fh.read(min(1024 * 1024, max_bytes - read_total))
            if not chunk:
                break
            h.update(chunk)
            read_total += len(chunk)
    return h.hexdigest()


def _open_text_maybe_gz(path: Path):
    if path.suffix.lower() == ".gz":
        return gzip.open(path, "rt", encoding="utf-8", errors="replace")
    return open(path, "rt", encoding="utf-8", errors="replace")


def _iter_tabular_records(path: Path, max_rows: int = 50_000) -> Iterator[dict[str, Any]]:
    suf = path.suffix.lower()
    if suf == ".parquet":
        import pyarrow.parquet as pq
        table = pq.read_table(str(path))
        for idx, row in enumerate(table.to_pylist()):
            if idx >= max_rows:
                break
            yield dict(row)
        return
    if suf == ".jsonl" or (suf == ".gz" and path.name.lower().endswith(".jsonl.gz")):
        with _open_text_maybe_gz(path) as fh:
            for idx, line in enumerate(fh):
                if idx >= max_rows:
                    break
                s = line.strip()
                if not s:
                    continue
                obj = json.loads(s)
                if isinstance(obj, dict):
                    yield obj
        return
    if suf == ".json":
        obj = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        rows = obj if isinstance(obj, list) else (obj.get("records") or obj.get("declarations") or obj.get("items") or [])
        for idx, item in enumerate(rows):
            if idx >= max_rows:
                break
            if isinstance(item, dict):
                yield item
        return
    if suf == ".smi":
        with _open_text_maybe_gz(path) as fh:
            for idx, line in enumerate(fh):
                if idx >= max_rows:
                    break
                parts = line.strip().split()
                if not parts or parts[0].startswith("#"):
                    continue
                yield {"smiles": parts[0], "name": parts[1] if len(parts) > 1 else f"LIG_{idx + 1}", "ligand_id": parts[1] if len(parts) > 1 else f"SMI_{idx + 1}"}
        return
    # Default CSV / TSV / TXT
    delim = "\t" if suf in (".tsv", ".txt") or path.name.lower().endswith((".tsv.gz", ".txt.gz")) else ","
    with _open_text_maybe_gz(path) as fh:
        reader = csv.DictReader(fh, delimiter=delim)
        for idx, row in enumerate(reader):
            if idx >= max_rows:
                break
            yield {str(k or "").strip(): ("" if v is None else str(v).strip()) for k, v in row.items()}


def _safe_float(val: Any, default: float = 0.0) -> float:
    try:
        return float(val)
    except Exception:
        return default


def ingest_local_dataset(
    hub: OrganDBHub,
    *,
    source_path: str | Path,
    pack_type: str,
    pack_id: str = "",
    names_path: str | Path | None = None,
    max_rows: int = 25_000,
    dry_run: bool = False,
) -> dict[str, Any]:
    """
    Opt-in, path-jailed, disk-quota-enforced local dataset ingestion into OrganDBHub.
    Set `dry_run=True` to preview file size, quota status, and sample parsed rows
    without modifying SQLite.
    """
    t0 = time.perf_counter()
    ptype = str(pack_type or "custom").strip().lower()
    if ptype not in SUPPORTED_PACK_TYPES:
        return {"ok": False, "error": f"Unsupported pack_type '{ptype}'. Use one of {SUPPORTED_PACK_TYPES}."}

    src = Path(source_path).expanduser().resolve()
    if not src.is_file():
        return {"ok": False, "error": f"Source file does not exist or is not a regular file: {src.name}"}

    src_bytes = int(src.stat().st_size)
    # Conservative indexed footprint estimate (~2.2x raw size, or ~4.5x for gzip)
    est_bytes = int(src_bytes * (4.5 if src.suffix.lower() == ".gz" else 2.2))
    quota = hub.disk_quota_status(incoming_bytes=est_bytes)
    if not quota["allowed"]:
        return {
            "ok": False,
            "error": f"Disk quota or host headroom guard blocked ingestion ({quota['reason']}).",
            "disk_quota": quota,
        }

    pid = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(pack_id or f"{ptype}_{src.stem}")).strip("_")[:48] or f"{ptype}_pack"
    sha256_hex = _file_sha256(src)

    if dry_run:
        sample: list[dict[str, Any]] = []
        if ptype == "oeis":
            with _open_text_maybe_gz(src) as fh:
                for line in fh:
                    s = line.strip()
                    if not s or s.startswith("#"):
                        continue
                    m = re.match(r"^(A\d{6})\s+,?(.+)$", s)
                    if m:
                        sample.append({"a_id": m.group(1), "terms_preview": m.group(2)[:64]})
                    if len(sample) >= 3:
                        break
        else:
            for row in _iter_tabular_records(src, max_rows=3):
                sample.append({k: str(v)[:80] for k, v in list(row.items())[:6]})
        return {
            "ok": True,
            "dry_run": True,
            "pack_id": pid,
            "pack_type": ptype,
            "source_name": src.name,
            "source_mb": round(src_bytes / (1024 ** 2), 3),
            "estimated_indexed_mb": round(est_bytes / (1024 ** 2), 3),
            "source_sha256": sha256_hex,
            "disk_quota": quota,
            "sample_rows": sample,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "gpu_vram_mb": 0.0,
        }

    inserted = 0
    with hub._lock:
        conn = hub._connect()
        try:
            if ptype == "oeis":
                name_map: dict[str, str] = {}
                if names_path is not None:
                    np_file = Path(names_path).expanduser().resolve()
                    if np_file.is_file():
                        with _open_text_maybe_gz(np_file) as nf:
                            for line in nf:
                                m = re.match(r"^(A\d{6})\s+(.+)$", line.strip())
                                if m:
                                    name_map[m.group(1)] = m.group(2).strip()[:240]
                with _open_text_maybe_gz(src) as fh:
                    for line in fh:
                        if inserted >= max_rows:
                            break
                        s = line.strip()
                        if not s or s.startswith("#"):
                            continue
                        m = re.match(r"^(A\d{6})\s+,?(.+)$", s)
                        if not m:
                            continue
                        aid = m.group(1)
                        nums = [int(x) for x in re.findall(r"-?\d+", m.group(2))[:24]]
                        if not nums:
                            continue
                        nm = name_map.get(aid, f"OEIS sequence {aid}")
                        pk = normalize_sequence_prefix(nums, max_terms=6)
                        conn.execute(
                            "INSERT OR REPLACE INTO oeis_sequences VALUES (?,?,?,?,?,?,?)",
                            (aid, nm, pk, json.dumps(nums), "", "oeis_imported", pid),
                        )
                        conn.execute("DELETE FROM oeis_fts WHERE a_id = ?", (aid,))
                        conn.execute("INSERT INTO oeis_fts VALUES (?,?,?,?)", (aid, nm, "", "oeis_imported"))
                        inserted += 1

            elif ptype == "chem":
                for idx, row in enumerate(_iter_tabular_records(src, max_rows=max_rows)):
                    smi = str(row.get("smiles") or row.get("SMILES") or row.get("canonical_smiles") or "").strip()
                    if not smi:
                        continue
                    lid = str(row.get("ligand_id") or row.get("chembl_id") or row.get("id") or f"{pid}_{idx + 1}").strip()
                    nm = str(row.get("name") or row.get("pref_name") or lid).strip()
                    targets = str(row.get("target_accessions") or row.get("targets") or "").strip()
                    mech = str(row.get("mechanism") or row.get("notes") or "").strip()
                    props = _compute_rdkit_ligand_props(smi)
                    conn.execute(
                        "INSERT OR REPLACE INTO chem_ligands_rdkit VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (
                            lid, nm, props["canonical_smiles"], props["inchikey"],
                            props["mw"], props["clogp"], props["tpsa"], props["hbd"], props["hba"],
                            props["qed"], props["murcko_scaffold"], props["morgan_hex"],
                            targets, mech, pid,
                        ),
                    )
                    conn.execute("DELETE FROM chem_fts WHERE ligand_id = ?", (lid,))
                    conn.execute(
                        "INSERT INTO chem_fts VALUES (?,?,?,?,?,?)",
                        (lid, nm, props["canonical_smiles"], props["murcko_scaffold"], targets, mech),
                    )
                    inserted += 1

            elif ptype == "bio":
                for idx, row in enumerate(_iter_tabular_records(src, max_rows=max_rows)):
                    acc = str(row.get("accession") or row.get("Entry") or row.get("uniprot_id") or "").strip()
                    if not acc:
                        continue
                    gene = str(row.get("gene_symbol") or row.get("GeneSymbol") or row.get("Gene Names") or "").strip()
                    pname = str(row.get("protein_name") or row.get("Protein names") or gene or acc).strip()[:240]
                    pdbs = str(row.get("pdb_ids") or row.get("PDB") or "").strip()
                    fold = str(row.get("fold_family") or row.get("Protein families") or "").strip()[:200]
                    act = str(row.get("active_site_residues") or row.get("Active site") or "").strip()[:240]
                    notes = str(row.get("pocket_notes") or row.get("PhenotypeList") or "").strip()[:280]
                    var_list = []
                    if row.get("ClinicalSignificance") or row.get("variant"):
                        var_list.append({
                            "variant": str(row.get("variant") or row.get("Name") or "variant"),
                            "significance": str(row.get("ClinicalSignificance") or "Reported"),
                            "phenotype": str(row.get("PhenotypeList") or ""),
                        })
                    tier = str(row.get("druggability_tier") or "Imported_UniProt_ClinVar").strip()
                    conn.execute(
                        "INSERT OR REPLACE INTO bio_uniprot_clinvar VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (acc, gene, pname, pdbs, fold, act, notes, json.dumps(var_list), tier, pid),
                    )
                    conn.execute("DELETE FROM bio_fts WHERE accession = ?", (acc,))
                    conn.execute("INSERT INTO bio_fts VALUES (?,?,?,?,?,?,?)", (acc, gene, pname, pdbs, fold, act, notes))
                    inserted += 1

            elif ptype == "materials":
                for idx, row in enumerate(_iter_tabular_records(src, max_rows=max_rows)):
                    mid = str(row.get("material_id") or row.get("id") or f"{pid}_{idx + 1}").strip()
                    nm = str(row.get("name") or row.get("material") or row.get("formula") or mid).strip()
                    cat = str(row.get("category") or "imported_material").strip()
                    form = str(row.get("formula") or nm).strip()
                    tc = _safe_float(row.get("tc_k") or row.get("Tc") or row.get("critical_temp"), 0.0)
                    hc2 = _safe_float(row.get("hc2_tesla") or row.get("Hc2"), 0.0)
                    ympa = _safe_float(row.get("yield_mpa"), 0.0)
                    egpa = _safe_float(row.get("youngs_gpa"), 0.0)
                    kth = _safe_float(row.get("thermal_cond_w_mk"), 0.0)
                    rho = _safe_float(row.get("density_kg_m3"), 0.0)
                    ct = _safe_float(row.get("crit_temp_k"), 0.0)
                    cp = _safe_float(row.get("crit_press_mpa"), 0.0)
                    notes = str(row.get("scaling_notes") or row.get("notes") or "").strip()[:280]
                    conn.execute(
                        "INSERT OR REPLACE INTO materials_thermo_nist VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (mid, nm, cat, form, tc, hc2, ympa, egpa, kth, rho, ct, cp, notes, pid),
                    )
                    conn.execute("DELETE FROM materials_fts WHERE material_id = ?", (mid,))
                    conn.execute("INSERT INTO materials_fts VALUES (?,?,?,?,?)", (mid, nm, cat, form, notes))
                    inserted += 1

            elif ptype == "mathlib":
                for idx, row in enumerate(_iter_tabular_records(src, max_rows=max_rows)):
                    tid = str(row.get("theorem_id") or row.get("name") or f"{pid}_{idx + 1}").strip()
                    nm = str(row.get("name") or tid).strip()
                    dom = str(row.get("domain") or "mathlib_imported").strip()
                    stmt = str(row.get("statement") or row.get("type") or "").strip()[:400]
                    hyps = row.get("hypotheses") if isinstance(row.get("hypotheses"), list) else []
                    conc = str(row.get("conclusion") or stmt).strip()[:300]
                    z3p = str(row.get("z3_preset") or "").strip()
                    mod = str(row.get("lean4_module") or row.get("module") or "Mathlib").strip()
                    conn.execute(
                        "INSERT OR REPLACE INTO mathlib_theorems VALUES (?,?,?,?,?,?,?,?,?)",
                        (tid, nm, dom, stmt, json.dumps(hyps), conc, z3p, mod, pid),
                    )
                    conn.execute("DELETE FROM mathlib_fts WHERE theorem_id = ?", (tid,))
                    conn.execute("INSERT INTO mathlib_fts VALUES (?,?,?,?,?,?)", (tid, nm, dom, stmt, conc, mod))
                    inserted += 1

            else:  # custom
                for idx, row in enumerate(_iter_tabular_records(src, max_rows=max_rows)):
                    rkey = str(row.get("id") or row.get("key") or f"row_{idx + 1}").strip()
                    dom = str(row.get("domain") or pid).strip()
                    title = str(row.get("title") or row.get("name") or rkey).strip()[:200]
                    body = str(row.get("body") or row.get("text") or " ".join(f"{k}={v}" for k, v in row.items())).strip()[:600]
                    conn.execute(
                        "INSERT OR REPLACE INTO custom_records VALUES (?,?,?,?,?,?)",
                        (pid, rkey, dom, title, body, json.dumps(row, default=str)[:1200]),
                    )
                    conn.execute("DELETE FROM custom_fts WHERE pack_id = ? AND record_key = ?", (pid, rkey))
                    conn.execute("INSERT INTO custom_fts VALUES (?,?,?,?,?)", (pid, rkey, dom, title, body))
                    inserted += 1

            conn.commit()
        finally:
            conn.close()

    meta = {
        "pack_id": pid,
        "pack_type": ptype,
        "source_name": src.name,
        "source_bytes": src_bytes,
        "source_sha256": sha256_hex,
        "rows_ingested": inserted,
        "ingested_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    hub.record_pack_manifest(pid, meta)
    return {
        "ok": True,
        "dry_run": False,
        **meta,
        "disk_quota": hub.disk_quota_status(),
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "gpu_vram_mb": 0.0,
    }
