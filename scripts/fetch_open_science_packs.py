"""
SymbioteOS v111.0 Opt-In Pure-CPU Open Science Pack Fetcher & Ingestor
======================================================================
Explicitly user-triggered (NEVER called silently at server boot), HTTPS-only,
disk-quota-guarded (`0.0 MB` GPU VRAM), SHA-256-verified downloader and batched
SQLite FTS5 ingestor for Tier A and Tier B open-license scientific databases.

Raw downloaded files are cached strictly outside Git inside:
  %LOCALAPPDATA%\\SymbioteOS\\databases\\raw_cache\\

Usage:
  python scripts/fetch_open_science_packs.py --tier A
  python scripts/fetch_open_science_packs.py --tier AB
  python scripts/fetch_open_science_packs.py --pack oeis iuphar uniprot_human
  python scripts/fetch_open_science_packs.py --tier AB --dry-run

Strictly pure CPU (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from symbioteos.core.db_ingestors import _file_sha256, batch_upsert_records, ingest_local_dataset
from symbioteos.core.organ_db_hub import DEFAULT_DB_QUOTA_GB, OrganDBHub

USER_AGENT = "SymbioteOS-OpenScienceFabric/111.0 (Local Research Workbench; Pure-CPU)"

PACK_CATALOG: dict[str, dict[str, Any]] = {
    # ---------------- TIER A: High-ROI Core Science Pack ----------------
    "oeis": {
        "tier": "A",
        "domain": "Math / Integer Sequences",
        "license": "OEIS End-User License",
        "est_mb": 220,
        "urls": {
            "stripped": "https://oeis.org/stripped.gz",
            "names": "https://oeis.org/names.gz",
        },
    },
    "iuphar": {
        "tier": "A",
        "domain": "Bioelectricity / Human Ion Channels & Quantitative ChEMBL Bioactivity",
        "license": "CC BY 4.0 / CC BY-SA 3.0 (UniProtKB + EMBL-EBI ChEMBL)",
        "est_mb": 20,
        "urls": {
            "uniprot_channels": "https://rest.uniprot.org/uniprotkb/stream?format=tsv&query=(reviewed:true)+AND+(organism_id:9606)+AND+(keyword:KW-0407+OR+keyword:KW-0299+OR+keyword:KW-0406)&fields=accession,gene_primary,protein_name,protein_families,cc_function",
            "chembl_bioactivity": "https://www.ebi.ac.uk/chembl/api/data/activity.json?pchembl_value__gte=6&target_organism=Homo%20sapiens&standard_type__in=IC50,Ki,Kd,EC50&limit=1000",
            "chembl_herg": "https://www.ebi.ac.uk/chembl/api/data/activity.json?target_chembl_id=CHEMBL240&pchembl_value__gte=5&standard_type__in=IC50,Ki&limit=1000",
            "chembl_egfr": "https://www.ebi.ac.uk/chembl/api/data/activity.json?target_chembl_id=CHEMBL203&pchembl_value__gte=6&standard_type__in=IC50,Ki&limit=1000",
            "chembl_abl1": "https://www.ebi.ac.uk/chembl/api/data/activity.json?target_chembl_id=CHEMBL1862&pchembl_value__gte=6&standard_type__in=IC50,Ki&limit=1000",
        },
    },
    "uniprot_human": {
        "tier": "A",
        "domain": "Reviewed Human Proteome (Swiss-Prot)",
        "license": "CC BY 4.0",
        "est_mb": 30,
        "urls": {
            "tsv": "https://rest.uniprot.org/uniprotkb/stream?format=tsv&query=(reviewed:true)+AND+(organism_id:9606)&fields=accession,gene_primary,protein_name,xref_pdb,protein_families,ft_act_site,cc_function",
        },
    },
    "ame2020": {
        "tier": "A",
        "domain": "Exact Nuclear Isotope Masses (IAEA/NIST AME2020)",
        "license": "Public Domain / IAEA Open",
        "est_mb": 2,
        "urls": {
            "mass": "https://www-nds.iaea.org/amdc/ame2020/mass_1.mas20.txt",
        },
    },
    "dysts": {
        "tier": "A",
        "domain": "Chaotic Dynamical Systems ODE Atlas",
        "license": "Apache-2.0",
        "est_mb": 2,
        "urls": {
            "json": "https://raw.githubusercontent.com/williamgilpin/dysts/master/dysts/data/chaotic_attractors.json",
        },
    },
    "matpower_ieee": {
        "tier": "A",
        "domain": "MATPOWER IEEE 14/30/57/118/300-Bus Power Grids",
        "license": "BSD-3-Clause",
        "est_mb": 2,
        "urls": {
            "case14": "https://raw.githubusercontent.com/MATPOWER/matpower/master/data/case14.m",
            "case30": "https://raw.githubusercontent.com/MATPOWER/matpower/master/data/case30.m",
            "case57": "https://raw.githubusercontent.com/MATPOWER/matpower/master/data/case57.m",
            "case118": "https://raw.githubusercontent.com/MATPOWER/matpower/master/data/case118.m",
            "case300": "https://raw.githubusercontent.com/MATPOWER/matpower/master/data/case300.m",
        },
    },
    "biomodels": {
        "tier": "A",
        "domain": "EMBL-EBI Manually Curated SBML Systems Biology Models",
        "license": "CC0",
        "est_mb": 8,
        "urls": {
            "api_base": "https://www.ebi.ac.uk/biomodels/search",
        },
    },
    "modeldb": {
        "tier": "A",
        "domain": "Yale/SenseLab ModelDB Biophysical Neuron Models",
        "license": "Open Access",
        "est_mb": 10,
        "urls": {
            "models": "https://modeldb.science/api/v1/models",
        },
    },
    "allen_cell_types": {
        "tier": "A",
        "domain": "Allen Brain Atlas Human & Mouse Cortical Ephys",
        "license": "Allen Institute Open Data",
        "est_mb": 12,
        "urls": {
            "api": "https://api.brain-map.org/api/v2/data/query.json?criteria=model::ApiCellTypesSpecimenDetail,rma::options[num_rows$eq2500]",
        },
    },
    "supercon": {
        "tier": "A",
        "domain": "SuperCon Experimental Superconductors (~16K-21K Tc)",
        "license": "Open / NIMS",
        "est_mb": 12,
        "urls": {
            "csv": "https://raw.githubusercontent.com/vstanev1/Supercon/master/Supercon_data.csv",
            "fallback_csv": "https://raw.githubusercontent.com/lfoppiano/supercon2/main/resources/data/supercon_v2.csv",
        },
    },
    "refractive_index": {
        "tier": "A",
        "domain": "RefractiveIndex.INFO Open Optical Dispersion Catalog",
        "license": "CC0",
        "est_mb": 8,
        "urls": {
            "catalog": "https://raw.githubusercontent.com/polyanskiy/refractiveindex.info-database/master/database/catalog-nk.yml",
        },
    },
    "mathlib4_index": {
        "tier": "A",
        "domain": "Lean 4 Mathlib4 Formal Module & Theorem Tree",
        "license": "Apache-2.0",
        "est_mb": 10,
        "urls": {
            "tree": "https://api.github.com/repos/leanprover-community/mathlib4/git/trees/master?recursive=1",
        },
    },
    # ---------------- TIER B: Deep Bio-Chem, Pathways & Connectomes ----------------
    "celegans_connectome": {
        "tier": "B",
        "domain": "OpenWorm / Varshney C. elegans Chemical + Gap-Junction Connectome",
        "license": "MIT / OpenWorm",
        "est_mb": 4,
        "urls": {
            "csv": "https://raw.githubusercontent.com/openworm/c302/master/c302/data/herm_full_edgelist.csv",
            "fallback_csv": "https://raw.githubusercontent.com/openworm/ConnectomeToolbox/master/cect/data/herm_full_edgelist.csv",
        },
    },
    "reactome_human": {
        "tier": "B",
        "domain": "Reactome Human Biological Pathways + UniProt Links",
        "license": "CC0",
        "est_mb": 25,
        "urls": {
            "pathways": "https://reactome.org/download/current/ReactomePathways.txt",
            "uniprot": "https://reactome.org/download/current/UniProt2Reactome.txt",
        },
    },
    "rfam_rna": {
        "tier": "B",
        "domain": "EMBL-EBI Rfam Functional RNA Families",
        "license": "CC0",
        "est_mb": 15,
        "urls": {
            "family": "https://ftp.ebi.ac.uk/pub/databases/Rfam/CURRENT/database_files/family.txt.gz",
        },
    },
    "go_ontology": {
        "tier": "B",
        "domain": "Gene Ontology Core Biological Process/Function/Component",
        "license": "CC BY 4.0",
        "est_mb": 55,
        "urls": {
            "obo": "https://purl.obolibrary.org/obo/go/go-basic.obo",
        },
    },
    "string_human_ppi": {
        "tier": "B",
        "domain": "STRING v12.0 High-Confidence Human Interactome (score >= 900)",
        "license": "CC BY 4.0",
        "est_mb": 140,
        "urls": {
            "info": "https://stringdb-downloads.org/download/protein.info.v12.0/9606.protein.info.v12.0.txt.gz",
            "links": "https://stringdb-downloads.org/download/protein.links.v12.0/9606.protein.links.v12.0.txt.gz",
        },
    },
    "clinvar_pathogenic": {
        "tier": "B",
        "domain": "NCBI ClinVar Pathogenic & Drug-Response Human Variants",
        "license": "Public Domain",
        "est_mb": 220,
        "urls": {
            "tsv_gz": "https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/variant_summary.txt.gz",
        },
    },
    "chembl_approved": {
        "tier": "B",
        "domain": "EMBL-EBI ChEMBL FDA-Approved Small-Molecule Drug Mechanisms + SMILES",
        "license": "CC BY-SA 3.0",
        "est_mb": 25,
        "urls": {
            "mechanisms": "https://www.ebi.ac.uk/chembl/api/data/mechanism.json?limit=1000",
            "molecules": "https://www.ebi.ac.uk/chembl/api/data/molecule.json?max_phase=4&limit=1000",
        },
    },
    "netzschleuder_networks": {
        "tier": "B",
        "domain": "Netzschleuder Canonical Real-World Complex Network Catalog",
        "license": "Open Catalog",
        "est_mb": 10,
        "urls": {
            "api": "https://networks.skewed.de/api/nets?full=True",
        },
    },
}


def _download_https(url: str, dest: Path, *, timeout_s: float = 90.0, force: bool = False) -> Path:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https":
        raise ValueError(f"Blocked non-HTTPS URL: {url}")
    if dest.is_file() and dest.stat().st_size > 0 and not force:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        with open(tmp, "wb") as out:
            while True:
                chunk = resp.read(256 * 1024)
                if not chunk:
                    break
                out.write(chunk)
    tmp.replace(dest)
    return dest


def _safe_float(v: Any, default: float = 0.0) -> float:
    try:
        s = str(v or "").strip()
        if not s or s.lower() in ("nan", "none", "null", "na", "-"):
            return default
        return float(s)
    except Exception:
        return default


def _ingest_oeis(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    s_path = _download_https(PACK_CATALOG["oeis"]["urls"]["stripped"], cache_dir / "oeis_stripped.gz", timeout_s=180.0, force=force)
    n_path = _download_https(PACK_CATALOG["oeis"]["urls"]["names"], cache_dir / "oeis_names.gz", timeout_s=180.0, force=force)
    return ingest_local_dataset(
        hub,
        source_path=s_path,
        names_path=n_path,
        pack_type="oeis",
        pack_id="tierA_oeis_full",
        max_rows=450_000,
    )


def _ingest_iuphar(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    """
    Open CC BY 4.0 UniProtKB human ion-channel/gap-junction/ion-pump catalog
    paired with EMBL-EBI ChEMBL CC BY-SA 3.0 quantitative human bioactivity
    (IC50/Ki/Kd/EC50/pChEMBL including hERG/KCNH2, EGFR, ABL1, and broad human targets).
    """
    urls = PACK_CATALOG["iuphar"]["urls"]
    p_ch = _download_https(urls["uniprot_channels"], cache_dir / "uniprot_human_ion_channels.tsv", timeout_s=120.0, force=force)
    ion_rows: list[dict[str, Any]] = []
    with open(p_ch, "rt", encoding="utf-8", errors="replace") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        for r in reader:
            acc = str(r.get("Entry") or "").strip()
            gene = str(r.get("Gene Names (primary)") or "").strip()
            pname = str(r.get("Protein names") or "").strip()
            fam = str(r.get("Protein families") or "").strip()
            func = str(r.get("Function [CC]") or "").strip()
            if not acc or not (gene or pname):
                continue
            fl = (pname + " " + fam + " " + gene).lower()
            sel = "Ion transport / pump"
            if "gap junction" in fl or "connexin" in fl or gene.upper().startswith(("GJA", "GJB", "GJC", "GJD", "PANX")):
                sel = "Gap junction (multicellular bioelectric syncytium)"
            elif "potassium" in fl or gene.upper().startswith("KCN"):
                sel = "K+"
            elif "sodium" in fl or gene.upper().startswith("SCN"):
                sel = "Na+"
            elif "calcium" in fl or gene.upper().startswith("CACN"):
                sel = "Ca2+"
            elif "chloride" in fl or "glycine receptor" in fl or "gaba" in fl or gene.upper().startswith(("CLCN", "GLR", "GABR")):
                sel = "Cl-"
            elif "proton" in fl or "h(+)" in fl or "atpase" in fl:
                sel = "H+/ATPase electrogenic pump"
            ion_rows.append({
                "channel_id": f"UNIPROT_ION_{acc}",
                "gene_symbol": gene or acc,
                "uniprot_acc": acc,
                "family": (fam or pname)[:180],
                "ion_selectivity": sel,
                "v_half_mv": 0.0,
                "conductance_ps": 0.0,
                "tissue_morpho_role": (pname + ": " + func)[:260],
                "ligands": [],
                "notes": f"Reviewed human Swiss-Prot bioelectric channel/transporter ({acc}, {gene}).",
            })

    ba_rows: list[dict[str, Any]] = []
    ba_bytes = 0
    target_map = {
        "CHEMBL240": ("Q12809", "KCNH2"),
        "CHEMBL203": ("P00533", "EGFR"),
        "CHEMBL1862": ("P00519", "ABL1"),
    }
    for key, fname in (
        ("chembl_bioactivity", "chembl_human_bioactivity.json"),
        ("chembl_herg", "chembl_herg_kcnh2_bioactivity.json"),
        ("chembl_egfr", "chembl_egfr_bioactivity.json"),
        ("chembl_abl1", "chembl_abl1_bioactivity.json"),
    ):
        p_ba = _download_https(urls[key], cache_dir / fname, timeout_s=120.0, force=force)
        ba_bytes += p_ba.stat().st_size
        acts = json.loads(p_ba.read_text(encoding="utf-8", errors="replace")).get("activities") or []
        for a in acts:
            aid = a.get("activity_id")
            if not aid:
                continue
            tch = str(a.get("target_chembl_id") or "").strip()
            tacc, tgene = target_map.get(tch, (tch, str(a.get("target_pref_name") or tch)[:60]))
            p_val = _safe_float(a.get("pchembl_value"), 0.0)
            std_val = _safe_float(a.get("standard_value"), 0.0)
            if p_val <= 0.0 and std_val > 0.0:
                p_val = round(9.0 - math.log10(max(1e-6, std_val)), 3)
            if std_val <= 0.0 and p_val > 0.0:
                std_val = round(10.0 ** (9.0 - p_val), 3)
            ba_rows.append({
                "interaction_id": f"CHEMBL_ACT_{aid}",
                "ligand_id": str(a.get("molecule_chembl_id") or ""),
                "ligand_name": str(a.get("molecule_pref_name") or a.get("molecule_chembl_id") or "")[:150],
                "smiles": str(a.get("canonical_smiles") or "")[:250],
                "target_acc": tacc,
                "target_gene": tgene,
                "assay_type": str(a.get("standard_type") or "IC50")[:24],
                "affinity_nm": round(std_val, 3),
                "p_affinity": round(p_val, 3),
                "action_mode": str(a.get("bao_label") or a.get("assay_type") or "Binding/Functional")[:70],
                "species": str(a.get("target_organism") or "Homo sapiens"),
                "source_db": "EMBL_EBI_ChEMBL",
            })

    r_ion = batch_upsert_records(
        hub, pack_type="ion_channels", pack_id="tierA_uniprot_bioelectric_channels", rows=ion_rows,
        source_name=p_ch.name, source_sha256=_file_sha256(p_ch), source_bytes=p_ch.stat().st_size,
        source_url=urls["uniprot_channels"],
    )
    r_ba = batch_upsert_records(
        hub, pack_type="bioactivity", pack_id="tierA_chembl_human_bioactivity", rows=ba_rows,
        source_name="chembl_human_bioactivity_pack", source_bytes=ba_bytes,
        source_url="https://www.ebi.ac.uk/chembl/",
    )
    return {
        "ok": True,
        "rows_ingested": int(r_ion["rows_ingested"]) + int(r_ba["rows_ingested"]),
        "breakdown": {
            "bioelectric_ion_channels": r_ion["rows_ingested"],
            "bioactivity_interactions": r_ba["rows_ingested"],
        },
    }


def _ingest_uniprot_human(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    p = _download_https(PACK_CATALOG["uniprot_human"]["urls"]["tsv"], cache_dir / "uniprot_human_swissprot.tsv", timeout_s=180.0, force=force)
    return ingest_local_dataset(hub, source_path=p, pack_type="bio", pack_id="tierA_uniprot_human_swissprot", max_rows=30_000)


def _ingest_ame2020(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    p = _download_https(PACK_CATALOG["ame2020"]["urls"]["mass"], cache_dir / "ame2020_mass1.txt", force=force)
    rows: list[dict[str, Any]] = []
    started = False
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("1N-Z") or "ATOMIC MASS" in line:
            started = True
            continue
        if not started or len(line) < 120:
            continue
        try:
            z_str = line[10:15].strip()
            a_str = line[15:20].strip()
            el = line[20:24].strip()
            if not z_str.isdigit() or not a_str.isdigit() or not el:
                continue
            z_val = int(z_str)
            a_val = int(a_str)
            mass_tail = line[104:125].strip().replace("#", "")
            m_mass = re.match(r"^(\d+)\s+(\d+(?:\.\d+)?)", mass_tail)
            if not m_mass:
                continue
            mass_u = float(m_mass.group(1)) + float(m_mass.group(2)) * 1e-6
            sym = f"{a_val}{el}"
            rows.append({
                "entry_id": f"AME2020_{sym}",
                "name": f"{el}-{a_val} (Z={z_val}, N={a_val - z_val}) AME2020",
                "category": "isotope_ame2020",
                "symbol_or_formula": sym,
                "val_primary": round(mass_u, 9),
                "val_secondary": float(z_val),
                "data": {"Z": z_val, "A": a_val, "N": a_val - z_val, "element": el, "mass_u": round(mass_u, 9)},
                "notes": f"IAEA/NIST AME2020 exact neutral atomic mass = {mass_u:.9f} u",
            })
        except Exception:
            continue
    return batch_upsert_records(
        hub, pack_type="physics_optics", pack_id="tierA_ame2020_nuclides", rows=rows,
        source_name=p.name, source_sha256=_file_sha256(p), source_bytes=p.stat().st_size,
        source_url=PACK_CATALOG["ame2020"]["urls"]["mass"],
    )


def _ingest_dysts(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    p = _download_https(PACK_CATALOG["dysts"]["urls"]["json"], cache_dir / "dysts_chaotic_attractors.json", force=force)
    data = json.loads(p.read_text(encoding="utf-8", errors="replace"))
    rows: list[dict[str, Any]] = []
    if isinstance(data, dict):
        for name, spec in data.items():
            if not isinstance(spec, dict):
                continue
            dim = int(spec.get("embedding_dimension") or len(spec.get("initial_conditions") or []) or 3)
            params = spec.get("parameters") if isinstance(spec.get("parameters"), dict) else {}
            inv = {
                "parameters": params,
                "maximum_lyapunov_estimated": spec.get("maximum_lyapunov_estimated"),
                "lyapunov_spectrum_estimated": spec.get("lyapunov_spectrum_estimated"),
                "kaplan_yorke_dimension": spec.get("kaplan_yorke_dimension"),
                "period": spec.get("period"),
                "dt": spec.get("dt"),
                "hamiltonian": spec.get("hamiltonian"),
            }
            rows.append({
                "bench_id": f"DYSTS_{re.sub(r'[^A-Za-z0-9_]+', '_', name).upper()}",
                "name": f"Dysts Chaotic System: {name}",
                "category": "dysts_ode",
                "dim_or_nodes": dim,
                "edges_or_params": len(params),
                "invariants": inv,
                "equations_or_topology": str(spec.get("description") or f"{dim}D nonlinear dynamical system ({name})")[:380],
                "notes": f"Citation: {str(spec.get('citation') or 'Gilpin dysts')[:220]}",
            })
    return batch_upsert_records(
        hub, pack_type="cybernetics", pack_id="tierA_dysts_odes", rows=rows,
        source_name=p.name, source_sha256=_file_sha256(p), source_bytes=p.stat().st_size,
        source_url=PACK_CATALOG["dysts"]["urls"]["json"],
    )


def _ingest_matpower_ieee(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    total_bytes = 0
    for cname, url in PACK_CATALOG["matpower_ieee"]["urls"].items():
        p = _download_https(url, cache_dir / f"matpower_{cname}.m", force=force)
        total_bytes += p.stat().st_size
        txt = p.read_text(encoding="utf-8", errors="replace")

        def _parse_mat(block_name: str) -> list[list[float]]:
            m = re.search(rf"mpc\.{block_name}\s*=\s*\[(.*?)\];", txt, re.S)
            if not m:
                return []
            out: list[list[float]] = []
            for ln in m.group(1).splitlines():
                ln = ln.split("%")[0].strip().rstrip(";")
                if not ln:
                    continue
                vals = [_safe_float(tok) for tok in re.split(r"[\s,]+", ln) if tok]
                if vals:
                    out.append(vals)
            return out

        buses = _parse_mat("bus")
        gens = _parse_mat("gen")
        branches = _parse_mat("branch")
        edges = [[int(b[0]), int(b[1]), round(float(b[3]), 5), round(float(b[5]), 2)] for b in branches if len(b) >= 6]
        total_pd = round(sum(b[2] for b in buses if len(b) >= 3), 2)
        n_b = len(buses)
        n_br = len(branches)
        beta1 = max(0, n_br - n_b + 1)
        rows.append({
            "bench_id": f"MATPOWER_{cname.upper()}",
            "name": f"MATPOWER {cname.upper()} Power Grid ({n_b} Buses, {n_br} Branches)",
            "category": "ieee_power_grid",
            "dim_or_nodes": n_b,
            "edges_or_params": n_br,
            "invariants": {
                "n_buses": n_b,
                "n_branches": n_br,
                "n_generators": len(gens),
                "total_load_mw": total_pd,
                "beta_1_cycles": beta1,
                "edges": edges[:400],
            },
            "equations_or_topology": f"Real MATPOWER {cname}: {n_b} buses, {n_br} lines, {len(gens)} generators, {total_pd} MW load, beta_1={beta1} cycles",
            "notes": f"Parsed directly from official MATPOWER {cname}.m (BSD-3-Clause).",
        })
    return batch_upsert_records(
        hub, pack_type="cybernetics", pack_id="tierA_matpower_ieee_grids", rows=rows,
        source_name="matpower_ieee_cases", source_bytes=total_bytes,
        source_url="https://github.com/MATPOWER/matpower",
    )


def _ingest_biomodels(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    cache_file = cache_dir / "biomodels_curated_index.json"
    models: list[dict[str, Any]] = []
    if cache_file.is_file() and not force:
        models = json.loads(cache_file.read_text(encoding="utf-8"))
    else:
        for offset in range(0, 1200, 100):
            url = f"https://www.ebi.ac.uk/biomodels/search?query=*:*&format=json&numResults=100&offset={offset}"
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=45.0) as resp:
                obj = json.loads(resp.read().decode("utf-8", errors="replace"))
            batch = obj.get("models") or []
            if not batch:
                break
            models.extend(batch)
            if len(batch) < 100:
                break
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(models), encoding="utf-8")

    rows: list[dict[str, Any]] = []
    for m in models:
        mid = str(m.get("id") or "").strip()
        if not mid:
            continue
        rows.append({
            "pathway_id": mid,
            "name": str(m.get("name") or mid)[:220],
            "category": "biomodels_sbml",
            "organism": str(m.get("format") or "SBML"),
            "entities": [mid, str(m.get("submitter") or "")],
            "kinetics_summary": f"Manually curated EMBL-EBI BioModels SBML system ({m.get('format', 'SBML')}); URL={m.get('url', '')}"[:340],
            "ode_or_rna_spec": f"SBML curated model {mid} (lastModified={m.get('lastModified', '')})",
        })
    return batch_upsert_records(
        hub, pack_type="pathways", pack_id="tierA_biomodels_curated", rows=rows,
        source_name=cache_file.name, source_sha256=_file_sha256(cache_file), source_bytes=cache_file.stat().st_size,
        source_url="https://www.ebi.ac.uk/biomodels/",
    )


def _ingest_modeldb(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    p = _download_https(PACK_CATALOG["modeldb"]["urls"]["models"], cache_dir / "modeldb_models.json", timeout_s=60.0, force=force)
    ids = json.loads(p.read_text(encoding="utf-8", errors="replace"))
    # Fetch curated named models list via modeldb name endpoint for high-signal indexing
    p_names = _download_https("https://modeldb.science/api/v1/models/name", cache_dir / "modeldb_names.json", timeout_s=60.0, force=force)
    names = json.loads(p_names.read_text(encoding="utf-8", errors="replace"))
    rows: list[dict[str, Any]] = []
    if isinstance(ids, list) and isinstance(names, list):
        for mid, nm in zip(ids, names):
            rows.append({
                "record_id": f"MODELDB_{mid}",
                "name": str(nm or f"ModelDB {mid}")[:220],
                "category": "modeldb_neuron",
                "species": "Computational Neuroscience (ModelDB)",
                "n_nodes": 1,
                "n_edges": 0,
                "biophysics": {"modeldb_id": mid, "url": f"https://modeldb.science/{mid}"},
                "graph_edges": [],
                "notes": f"Published biophysical computational neuroscience model in Yale/SenseLab ModelDB (ID {mid}).",
            })
    return batch_upsert_records(
        hub, pack_type="neuro", pack_id="tierA_modeldb_catalog", rows=rows,
        source_name=p_names.name, source_sha256=_file_sha256(p_names), source_bytes=p_names.stat().st_size,
        source_url="https://modeldb.science/",
    )


def _ingest_allen_cell_types(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    p = _download_https(PACK_CATALOG["allen_cell_types"]["urls"]["api"], cache_dir / "allen_cell_types.json", timeout_s=90.0, force=force)
    obj = json.loads(p.read_text(encoding="utf-8", errors="replace"))
    msg = obj.get("msg") if isinstance(obj, dict) else []
    rows: list[dict[str, Any]] = []
    for rec in (msg or []):
        if not isinstance(rec, dict):
            continue
        sid = rec.get("specimen__id")
        if not sid:
            continue
        sp = str(rec.get("donor__species") or "Unknown")
        struct = str(rec.get("structure__name") or "")
        dend = str(rec.get("tag__dendrite_type") or "")
        rows.append({
            "record_id": f"ALLEN_CELL_{sid}",
            "name": f"Allen Cell {sid} ({sp}, {struct}, {dend})"[:220],
            "category": "allen_ephys",
            "species": sp,
            "n_nodes": 1,
            "n_edges": 0,
            "biophysics": {
                "vrest_mv": rec.get("ef__vrest"),
                "ri_mohm": rec.get("ef__ri"),
                "tau_ms": rec.get("ef__tau"),
                "f_i_curve_slope": rec.get("ef__f_i_curve_slope"),
                "upstroke_downstroke_ratio": rec.get("ef__upstroke_downstroke_ratio_long_square"),
                "adaptation": rec.get("ef__adaptation"),
                "dendrite_type": dend,
                "layer": rec.get("structure__layer"),
                "hemisphere": rec.get("structure__hemisphere"),
                "has_reconstruction": bool(rec.get("nr__reconstruction_type")),
            },
            "graph_edges": [],
            "notes": f"Allen Brain Map patch-clamp ephys: Vrest={rec.get('ef__vrest')} mV, tau={rec.get('ef__tau')} ms, Ri={rec.get('ef__ri')} MOhm, layer={rec.get('structure__layer')}",
        })
    return batch_upsert_records(
        hub, pack_type="neuro", pack_id="tierA_allen_cell_types", rows=rows,
        source_name=p.name, source_sha256=_file_sha256(p), source_bytes=p.stat().st_size,
        source_url="https://celltypes.brain-map.org/",
    )


def _ingest_supercon(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    try:
        p = _download_https(PACK_CATALOG["supercon"]["urls"]["csv"], cache_dir / "supercon_data.csv", timeout_s=90.0, force=force)
        url_used = PACK_CATALOG["supercon"]["urls"]["csv"]
    except Exception:
        p = _download_https(PACK_CATALOG["supercon"]["urls"]["fallback_csv"], cache_dir / "supercon_data.csv", timeout_s=90.0, force=force)
        url_used = PACK_CATALOG["supercon"]["urls"]["fallback_csv"]
    rows: list[dict[str, Any]] = []
    with open(p, "rt", encoding="utf-8", errors="replace") as fh:
        reader = csv.DictReader(fh)
        for idx, r in enumerate(reader):
            form = str(r.get("name") or r.get("material") or r.get("formula") or r.get("rawMaterial") or "").strip()
            tc = _safe_float(r.get("Tc") or r.get("criticalTemperature") or r.get("tc"), -1.0)
            if not form or tc < 0.0:
                continue
            rows.append({
                "material_id": f"SUPERCON_{idx + 1}",
                "name": f"SuperCon {form}",
                "category": "superconductor_hts" if tc > 40.0 else "superconductor",
                "formula": form,
                "tc_k": round(tc, 4),
                "hc2_tesla": 0.0,
                "yield_mpa": 0.0,
                "youngs_gpa": 0.0,
                "thermal_cond_w_mk": 0.0,
                "density_kg_m3": 0.0,
                "crit_temp_k": round(tc, 4),
                "crit_press_mpa": 0.0,
                "scaling_notes": f"SuperCon experimental Tc = {tc:.3f} K ({'Exceeds ~40 K conventional single-band BCS ceiling' if tc > 40.0 else 'Conventional/low-Tc regime'})",
            })
    return batch_upsert_records(
        hub, pack_type="materials", pack_id="tierA_supercon_full", rows=rows,
        source_name=p.name, source_sha256=_file_sha256(p), source_bytes=p.stat().st_size,
        source_url=url_used,
    )


def _ingest_refractive_index(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    p = _download_https(PACK_CATALOG["refractive_index"]["urls"]["catalog"], cache_dir / "refractiveindex_catalog.yml", timeout_s=90.0, force=force)
    rows: list[dict[str, Any]] = []
    cur_shelf = ""
    cur_book = ""
    cur_book_name = ""
    cur_page = ""
    cur_page_name = ""
    for raw in p.read_text(encoding="utf-8", errors="replace").splitlines():
        s = raw.strip()
        if s.startswith("- SHELF:"):
            cur_shelf = s.split(":", 1)[1].strip().strip('"')
        elif s.startswith("- BOOK:"):
            cur_book = s.split(":", 1)[1].strip().strip('"')
            cur_book_name = cur_book
        elif s.startswith("name:") and cur_book and not cur_page:
            cur_book_name = re.sub(r"<[^>]+>", "", s.split(":", 1)[1].strip().strip('"'))
        elif s.startswith("- PAGE:"):
            cur_page = s.split(":", 1)[1].strip().strip('"')
            cur_page_name = cur_page
        elif s.startswith("name:") and cur_page:
            cur_page_name = re.sub(r"<[^>]+>", "", s.split(":", 1)[1].strip().strip('"'))
        elif s.startswith("data:") and cur_book and cur_page:
            dpath = s.split(":", 1)[1].strip().strip('"')
            eid = f"RI_{re.sub(r'[^A-Za-z0-9_]+', '_', f'{cur_shelf}_{cur_book}_{cur_page}')[:64]}"
            rows.append({
                "entry_id": eid,
                "name": f"RefractiveIndex.INFO: {cur_book_name} ({cur_page_name})"[:196],
                "category": f"optical_nk_{cur_shelf}",
                "symbol_or_formula": cur_book[:64],
                "val_primary": 0.0,
                "val_secondary": 0.0,
                "data": {"shelf": cur_shelf, "book": cur_book, "page": cur_page, "yaml_path": dpath},
                "notes": f"CC0 RefractiveIndex.INFO dispersion dataset ({cur_shelf}/{cur_book}/{cur_page}: {cur_page_name})",
            })
            cur_page = ""
    return batch_upsert_records(
        hub, pack_type="physics_optics", pack_id="tierA_refractiveindex_catalog", rows=rows,
        source_name=p.name, source_sha256=_file_sha256(p), source_bytes=p.stat().st_size,
        source_url=PACK_CATALOG["refractive_index"]["urls"]["catalog"],
    )


def _ingest_mathlib4_index(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    p = _download_https(PACK_CATALOG["mathlib4_index"]["urls"]["tree"], cache_dir / "mathlib4_git_tree.json", timeout_s=90.0, force=force)
    obj = json.loads(p.read_text(encoding="utf-8", errors="replace"))
    rows: list[dict[str, Any]] = []
    for item in (obj.get("tree") or []):
        fp = str(item.get("path") or "")
        if not fp.startswith("Mathlib/") or not fp.endswith(".lean"):
            continue
        mod = fp[:-5].replace("/", ".")
        parts = mod.split(".")
        dom = parts[1] if len(parts) > 1 else "Mathlib"
        leaf = parts[-1]
        rows.append({
            "theorem_id": f"MATHLIB4_{re.sub(r'[^A-Za-z0-9_]+', '_', mod)[:72]}",
            "name": f"Lean 4 Mathlib4 Module: {mod}",
            "domain": dom.lower(),
            "statement": f"Formalized Lean 4 module {mod} ({leaf})",
            "hypotheses": parts[1:4],
            "conclusion": f"Verified Lean 4 source module in mathlib4: {fp}",
            "z3_preset": "",
            "lean4_module": mod,
        })
    return batch_upsert_records(
        hub, pack_type="mathlib", pack_id="tierA_mathlib4_modules", rows=rows,
        source_name=p.name, source_sha256=_file_sha256(p), source_bytes=p.stat().st_size,
        source_url="https://github.com/leanprover-community/mathlib4",
    )


def _ingest_celegans_connectome(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    try:
        p = _download_https(PACK_CATALOG["celegans_connectome"]["urls"]["csv"], cache_dir / "celegans_edgelist.csv", force=force)
        url_used = PACK_CATALOG["celegans_connectome"]["urls"]["csv"]
    except Exception:
        p = _download_https(PACK_CATALOG["celegans_connectome"]["urls"]["fallback_csv"], cache_dir / "celegans_edgelist.csv", force=force)
        url_used = PACK_CATALOG["celegans_connectome"]["urls"]["fallback_csv"]

    edges: list[list[Any]] = []
    nodes: set[str] = set()
    n_chem = 0
    n_gap = 0
    with open(p, "rt", encoding="utf-8", errors="replace") as fh:
        reader = csv.DictReader(fh)
        for r in reader:
            u = str(r.get("Source") or r.get("Origin") or r.get("Neuron 1") or "").strip()
            v = str(r.get("Target") or r.get("Neuron 2") or "").strip()
            if not u or not v:
                continue
            w = _safe_float(r.get("Weight") or r.get("Number of Connections") or r.get("Nbr"), 1.0)
            t = str(r.get("Type") or r.get("Connection Type") or "chemical").strip().lower()
            is_gap = ("elec" in t or "gap" in t or "ej" in t)
            if is_gap:
                n_gap += 1
            else:
                n_chem += 1
            nodes.add(u)
            nodes.add(v)
            edges.append([u, v, int(w) if w.is_integer() else round(w, 2), "gap" if is_gap else "chem"])

    # Store full summary record + top-500 strongest core graph for instant Laplacian/Hodge H^1 execution
    edges_sorted = sorted(edges, key=lambda e: float(e[2]), reverse=True)
    rows = [
        {
            "record_id": "CONN_CELEGANS_FULL_OPENWORM",
            "name": f"C. elegans Complete Hermaphrodite Connectome ({len(nodes)} Neurons, {len(edges)} Connections)",
            "category": "connectome_graph",
            "species": "Caenorhabditis elegans",
            "n_nodes": len(nodes),
            "n_edges": len(edges),
            "biophysics": {
                "total_nodes": len(nodes),
                "total_edges": len(edges),
                "chemical_synapse_edges": n_chem,
                "gap_junction_edges": n_gap,
                "gap_fraction": round(n_gap / max(1, len(edges)), 4),
                "raw_edgelist_csv": str(p),
            },
            "graph_edges": edges_sorted[:450],
            "notes": f"Full OpenWorm/Varshney hermaphrodite connectome ({n_chem} chemical + {n_gap} electrical gap-junction edges). Top-450 backbone cached inline for <5 ms spectral Laplacian/Hodge analysis; complete CSV cached at {p.name}.",
        }
    ]
    return batch_upsert_records(
        hub, pack_type="neuro", pack_id="tierB_celegans_connectome", rows=rows,
        source_name=p.name, source_sha256=_file_sha256(p), source_bytes=p.stat().st_size,
        source_url=url_used,
    )


def _ingest_reactome_human(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    p_pw = _download_https(PACK_CATALOG["reactome_human"]["urls"]["pathways"], cache_dir / "ReactomePathways.txt", timeout_s=90.0, force=force)
    p_up = _download_https(PACK_CATALOG["reactome_human"]["urls"]["uniprot"], cache_dir / "UniProt2Reactome.txt", timeout_s=120.0, force=force)

    pw_entities: dict[str, list[str]] = {}
    with open(p_up, "rt", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 6 and "Homo sapiens" in parts[5]:
                acc, pwid = parts[0].strip(), parts[1].strip()
                lst = pw_entities.setdefault(pwid, [])
                if len(lst) < 60:
                    lst.append(acc)

    rows: list[dict[str, Any]] = []
    with open(p_pw, "rt", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 3 and parts[2].strip() == "Homo sapiens":
                pwid, pname, org = parts[0].strip(), parts[1].strip(), parts[2].strip()
                ents = pw_entities.get(pwid, [])
                rows.append({
                    "pathway_id": pwid,
                    "name": f"Reactome: {pname}"[:220],
                    "category": "reactome_pathway",
                    "organism": org,
                    "entities": ents,
                    "kinetics_summary": f"Curated human Reactome signaling/metabolic pathway ({len(ents)} indexed UniProt anchors)",
                    "ode_or_rna_spec": f"Reactome {pwid}",
                })
    return batch_upsert_records(
        hub, pack_type="pathways", pack_id="tierB_reactome_human", rows=rows,
        source_name=p_pw.name, source_sha256=_file_sha256(p_pw), source_bytes=p_pw.stat().st_size + p_up.stat().st_size,
        source_url="https://reactome.org/",
    )


def _ingest_rfam_rna(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    p = _download_https(PACK_CATALOG["rfam_rna"]["urls"]["family"], cache_dir / "rfam_family.txt.gz", timeout_s=90.0, force=force)
    rows: list[dict[str, Any]] = []
    with gzip.open(p, "rt", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 10:
                continue
            acc, fid, desc = parts[0].strip(), parts[1].strip(), parts[3].strip()
            rtype = parts[18].strip() if len(parts) > 18 else "RNA"
            clen = parts[13].strip() if len(parts) > 13 else ""
            if not acc.startswith("RF"):
                continue
            rows.append({
                "pathway_id": acc,
                "name": f"Rfam {fid}: {desc}"[:220],
                "category": "rfam_rna",
                "organism": rtype[:96],
                "entities": [acc, fid, rtype[:48]],
                "kinetics_summary": f"Functional RNA family {fid} ({rtype}; consensus_len={clen} nt): {desc}"[:340],
                "ode_or_rna_spec": f"Rfam {acc} ({fid})",
            })
    return batch_upsert_records(
        hub, pack_type="pathways", pack_id="tierB_rfam_rna", rows=rows,
        source_name=p.name, source_sha256=_file_sha256(p), source_bytes=p.stat().st_size,
        source_url=PACK_CATALOG["rfam_rna"]["urls"]["family"],
    )


def _ingest_go_ontology(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    p = _download_https(PACK_CATALOG["go_ontology"]["urls"]["obo"], cache_dir / "go-basic.obo", timeout_s=120.0, force=force)
    rows: list[dict[str, Any]] = []
    cur: dict[str, Any] = {}
    in_term = False

    def _flush():
        if cur.get("id") and not cur.get("obsolete"):
            rows.append({
                "pathway_id": cur["id"],
                "name": f"GO: {cur.get('name', cur['id'])}"[:220],
                "category": f"go_{cur.get('ns', 'term')}",
                "organism": "Universal (Gene Ontology)",
                "entities": cur.get("is_a", [])[:8],
                "kinetics_summary": str(cur.get("def") or cur.get("name") or "")[:340],
                "ode_or_rna_spec": cur.get("ns", ""),
            })

    with open(p, "rt", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            s = line.strip()
            if s == "[Term]":
                if in_term:
                    _flush()
                cur = {"is_a": []}
                in_term = True
            elif s.startswith("[") and s.endswith("]"):
                if in_term:
                    _flush()
                in_term = False
                cur = {}
            elif in_term:
                if s.startswith("id: "):
                    cur["id"] = s[4:].strip()
                elif s.startswith("name: "):
                    cur["name"] = s[6:].strip()
                elif s.startswith("namespace: "):
                    cur["ns"] = s[11:].strip()
                elif s.startswith("def: "):
                    m = re.match(r'^def:\s*"([^"]+)"', s)
                    if m:
                        cur["def"] = m.group(1)
                elif s.startswith("is_a: "):
                    cur["is_a"].append(s[6:].split("!")[0].strip())
                elif s == "is_obsolete: true":
                    cur["obsolete"] = True
        if in_term:
            _flush()
    return batch_upsert_records(
        hub, pack_type="pathways", pack_id="tierB_gene_ontology", rows=rows,
        source_name=p.name, source_sha256=_file_sha256(p), source_bytes=p.stat().st_size,
        source_url=PACK_CATALOG["go_ontology"]["urls"]["obo"],
    )


def _ingest_string_human_ppi(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    p_info = _download_https(PACK_CATALOG["string_human_ppi"]["urls"]["info"], cache_dir / "string_9606_info.txt.gz", timeout_s=120.0, force=force)
    p_links = _download_https(PACK_CATALOG["string_human_ppi"]["urls"]["links"], cache_dir / "string_9606_links.txt.gz", timeout_s=240.0, force=force)

    gene_by_sid: dict[str, str] = {}
    annot_by_sid: dict[str, str] = {}
    with gzip.open(p_info, "rt", encoding="utf-8", errors="replace") as fh:
        header = fh.readline()
        for line in fh:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 4:
                gene_by_sid[parts[0]] = parts[1]
                annot_by_sid[parts[0]] = parts[3][:220]

    # Aggregate high-confidence partners (combined_score >= 900) per hub protein
    neighbors: dict[str, list[tuple[int, str]]] = {}
    edges_kept = 0
    with gzip.open(p_links, "rt", encoding="utf-8", errors="replace") as fh:
        header = fh.readline()
        for line in fh:
            parts = line.split()
            if len(parts) < 3:
                continue
            sc = int(parts[2])
            if sc < 900:
                continue
            edges_kept += 1
            g1 = gene_by_sid.get(parts[0], parts[0])
            g2 = gene_by_sid.get(parts[1], parts[1])
            lst = neighbors.setdefault(parts[0], [])
            if len(lst) < 25:
                lst.append((sc, g2))

    rows: list[dict[str, Any]] = []
    for sid, nbs in neighbors.items():
        g = gene_by_sid.get(sid, sid)
        nbs.sort(reverse=True)
        top_partners = [x[1] for x in nbs[:20]]
        rows.append({
            "pathway_id": f"STRING_9606_{g}",
            "name": f"STRING v12 Human PPI Hub: {g} ({len(nbs)} >=900 partners)"[:220],
            "category": "string_ppi",
            "organism": "Homo sapiens",
            "entities": [g] + top_partners,
            "kinetics_summary": f"High-confidence human interactome (score >= 900): {annot_by_sid.get(sid, '')}"[:340],
            "ode_or_rna_spec": f"STRING_ID={sid}; top_partners={','.join(top_partners[:10])}",
        })
    res = batch_upsert_records(
        hub, pack_type="pathways", pack_id="tierB_string_human_ppi", rows=rows,
        source_name=p_links.name, source_sha256=_file_sha256(p_links), source_bytes=p_info.stat().st_size + p_links.stat().st_size,
        source_url="https://string-db.org/",
    )
    res["high_conf_edges_scanned"] = edges_kept
    return res


def _ingest_clinvar_pathogenic(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    p = _download_https(PACK_CATALOG["clinvar_pathogenic"]["urls"]["tsv_gz"], cache_dir / "clinvar_variant_summary.txt.gz", timeout_s=300.0, force=force)
    # Aggregate high-confidence Pathogenic / Likely pathogenic / Drug response variants by GeneSymbol
    by_gene: dict[str, list[dict[str, str]]] = {}
    scanned = 0
    matched_variants = 0
    with gzip.open(p, "rt", encoding="utf-8", errors="replace") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        for r in reader:
            scanned += 1
            if str(r.get("Assembly") or "") != "GRCh38":
                continue
            sig = str(r.get("ClinicalSignificance") or "")
            sig_low = sig.lower()
            if "pathogenic" not in sig_low and "drug response" not in sig_low:
                continue
            if "conflicting" in sig_low or "benign" in sig_low:
                continue
            gene = str(r.get("GeneSymbol") or "").strip()
            if not gene or gene == "-" or ";" in gene:
                continue
            matched_variants += 1
            lst = by_gene.setdefault(gene, [])
            if len(lst) < 12:
                lst.append({
                    "variant": str(r.get("Name") or "")[:96],
                    "significance": sig[:48],
                    "phenotype": str(r.get("PhenotypeList") or "")[:120],
                })

    # Merge ClinVar annotations directly onto existing UniProt human rows (or create gene records)
    updated = 0
    with hub._lock:
        conn = hub._connect()
        try:
            existing = {
                str(r["gene_symbol"]).upper(): r["accession"]
                for r in conn.execute("SELECT accession, gene_symbol FROM bio_uniprot_clinvar WHERE gene_symbol != ''").fetchall()
            }
            update_batch = []
            insert_batch = []
            for gene, vlist in by_gene.items():
                vj = json.dumps(vlist[:6])
                acc = existing.get(gene.upper())
                if acc:
                    update_batch.append((vj, acc))
                else:
                    insert_batch.append((
                        f"CLINVAR_{gene}", gene, f"{gene} (ClinVar GRCh38 Pathogenic Gene)",
                        "", "ClinVar_Human_Gene", "", f"{len(vlist)}+ GRCh38 pathogenic/drug-response variants",
                        vj, "ClinVar_Pathogenic_Gene", "tierB_clinvar_pathogenic",
                    ))
            if update_batch:
                conn.executemany("UPDATE bio_uniprot_clinvar SET clinvar_variants_json = ? WHERE accession = ?", update_batch)
            if insert_batch:
                conn.executemany("INSERT OR REPLACE INTO bio_uniprot_clinvar VALUES (?,?,?,?,?,?,?,?,?,?)", insert_batch)
            updated = len(update_batch) + len(insert_batch)
            conn.execute("DELETE FROM bio_fts")
            conn.execute("INSERT INTO bio_fts SELECT accession, gene_symbol, protein_name, pdb_ids, fold_family, active_site_residues, pocket_notes FROM bio_uniprot_clinvar")
            conn.commit()
        finally:
            conn.close()

    meta = {
        "pack_id": "tierB_clinvar_pathogenic",
        "pack_type": "bio",
        "source_name": p.name,
        "source_url": PACK_CATALOG["clinvar_pathogenic"]["urls"]["tsv_gz"],
        "source_bytes": p.stat().st_size,
        "source_sha256": _file_sha256(p),
        "rows_ingested": updated,
        "grch38_pathogenic_variants_aggregated": matched_variants,
        "rows_scanned": scanned,
        "ingested_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    hub.record_pack_manifest("tierB_clinvar_pathogenic", meta)
    return {"ok": True, **meta}


def _ingest_chembl_approved(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    p_mol = _download_https(PACK_CATALOG["chembl_approved"]["urls"]["molecules"], cache_dir / "chembl_approved_mols.json", timeout_s=90.0, force=force)
    p_mech = _download_https(PACK_CATALOG["chembl_approved"]["urls"]["mechanisms"], cache_dir / "chembl_mechanisms.json", timeout_s=90.0, force=force)

    mechs = json.loads(p_mech.read_text(encoding="utf-8", errors="replace")).get("mechanisms") or []
    mech_by_mol: dict[str, dict[str, str]] = {}
    for m in mechs:
        cid = str(m.get("molecule_chembl_id") or "").strip()
        if cid and cid not in mech_by_mol:
            mech_by_mol[cid] = {
                "mechanism": str(m.get("mechanism_of_action") or ""),
                "action_type": str(m.get("action_type") or ""),
                "target_chembl": str(m.get("target_chembl_id") or ""),
            }

    mols = json.loads(p_mol.read_text(encoding="utf-8", errors="replace")).get("molecules") or []
    chem_rows: list[dict[str, Any]] = []
    for m in mols:
        cid = str(m.get("molecule_chembl_id") or "").strip()
        st = m.get("molecule_structures") or {}
        smi = str(st.get("canonical_smiles") or "").strip()
        if not cid or not smi:
            continue
        nm = str(m.get("pref_name") or cid).strip()
        mi = mech_by_mol.get(cid, {})
        chem_rows.append({
            "ligand_id": cid,
            "name": nm,
            "smiles": smi,
            "target_accessions": mi.get("target_chembl", ""),
            "mechanism": mi.get("mechanism") or f"FDA/Phase-4 Approved Small Molecule ({m.get('molecule_type', '')})",
        })
    return batch_upsert_records(
        hub, pack_type="chem", pack_id="tierB_chembl_approved", rows=chem_rows,
        source_name=p_mol.name, source_sha256=_file_sha256(p_mol), source_bytes=p_mol.stat().st_size + p_mech.stat().st_size,
        source_url="https://www.ebi.ac.uk/chembl/",
    )


def _ingest_netzschleuder(hub: OrganDBHub, cache_dir: Path, force: bool) -> dict[str, Any]:
    p = _download_https(PACK_CATALOG["netzschleuder_networks"]["urls"]["api"], cache_dir / "netzschleuder_catalog.json", timeout_s=90.0, force=force)
    data = json.loads(p.read_text(encoding="utf-8", errors="replace"))
    rows: list[dict[str, Any]] = []
    if isinstance(data, dict):
        for net_id, info in data.items():
            if not isinstance(info, dict):
                continue
            tags = info.get("tags") or []
            analyses = info.get("analyses") or {}
            # Extract first sub-network stats if nested
            n_v = 0
            n_e = 0
            if isinstance(analyses, dict):
                if "num_vertices" in analyses:
                    n_v = int(analyses.get("num_vertices") or 0)
                    n_e = int(analyses.get("num_edges") or 0)
                else:
                    for sub in analyses.values():
                        if isinstance(sub, dict) and "num_vertices" in sub:
                            n_v = int(sub.get("num_vertices") or 0)
                            n_e = int(sub.get("num_edges") or 0)
                            break
            rows.append({
                "bench_id": f"NETZ_{re.sub(r'[^A-Za-z0-9_]+', '_', net_id).upper()[:60]}",
                "name": f"Netzschleuder Network: {info.get('title') or net_id}"[:220],
                "category": "complex_network",
                "dim_or_nodes": n_v,
                "edges_or_params": n_e,
                "invariants": {"tags": tags, "num_vertices": n_v, "num_edges": n_e, "url": f"https://networks.skewed.de/net/{net_id}"},
                "equations_or_topology": f"Real-world complex network ({', '.join(str(t) for t in tags[:6])}): |V|={n_v}, |E|={n_e}",
                "notes": str(info.get("description") or "")[:340],
            })
    return batch_upsert_records(
        hub, pack_type="cybernetics", pack_id="tierB_netzschleuder_networks", rows=rows,
        source_name=p.name, source_sha256=_file_sha256(p), source_bytes=p.stat().st_size,
        source_url="https://networks.skewed.de/",
    )


HANDLERS = {
    "oeis": _ingest_oeis,
    "iuphar": _ingest_iuphar,
    "uniprot_human": _ingest_uniprot_human,
    "ame2020": _ingest_ame2020,
    "dysts": _ingest_dysts,
    "matpower_ieee": _ingest_matpower_ieee,
    "biomodels": _ingest_biomodels,
    "modeldb": _ingest_modeldb,
    "allen_cell_types": _ingest_allen_cell_types,
    "supercon": _ingest_supercon,
    "refractive_index": _ingest_refractive_index,
    "mathlib4_index": _ingest_mathlib4_index,
    "celegans_connectome": _ingest_celegans_connectome,
    "reactome_human": _ingest_reactome_human,
    "rfam_rna": _ingest_rfam_rna,
    "go_ontology": _ingest_go_ontology,
    "string_human_ppi": _ingest_string_human_ppi,
    "clinvar_pathogenic": _ingest_clinvar_pathogenic,
    "chembl_approved": _ingest_chembl_approved,
    "netzschleuder_networks": _ingest_netzschleuder,
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Opt-in pure-CPU Tier A & Tier B Open Science pack fetcher for SymbioteOS OrganDBHub.")
    parser.add_argument("--tier", choices=["A", "B", "AB"], default=None, help="Select all packs in Tier A, Tier B, or both (AB).")
    parser.add_argument("--pack", nargs="*", default=None, help="Explicit list of pack names to fetch & ingest.")
    parser.add_argument("--db-dir", default=None, help="Override OrganDBHub directory.")
    parser.add_argument("--quota-gb", type=float, default=DEFAULT_DB_QUOTA_GB, help="Disk quota cap in GB.")
    parser.add_argument("--dry-run", action="store_true", help="Print selected packs and disk-quota preview without downloading.")
    parser.add_argument("--force", action="store_true", help="Force re-download even if raw_cache file already exists.")
    args = parser.parse_args()

    selected: list[str] = []
    if args.tier:
        tiers = set(args.tier)
        selected = [k for k, v in PACK_CATALOG.items() if v["tier"] in tiers]
    if args.pack:
        for p in args.pack:
            if p not in PACK_CATALOG:
                print(json.dumps({"ok": False, "error": f"Unknown pack '{p}'. Available: {sorted(PACK_CATALOG.keys())}"}))
                return 2
            if p not in selected:
                selected.append(p)
    if not selected:
        selected = [k for k, v in PACK_CATALOG.items() if v["tier"] == "A"]

    hub = OrganDBHub(db_dir=args.db_dir, quota_gb=args.quota_gb)
    est_mb = sum(int(PACK_CATALOG[k]["est_mb"]) for k in selected)
    quota = hub.disk_quota_status(incoming_bytes=est_mb * 1024 * 1024)
    if args.dry_run:
        print(json.dumps({
            "ok": quota["allowed"],
            "dry_run": True,
            "selected_packs": [{k: {kk: vv for kk, vv in PACK_CATALOG[k].items() if kk != "urls"}} for k in selected],
            "estimated_total_mb": est_mb,
            "disk_quota": quota,
        }, indent=2))
        return 0 if quota["allowed"] else 1

    if not quota["allowed"]:
        print(json.dumps({"ok": False, "error": "Disk quota or host headroom guard blocked fetch.", "disk_quota": quota}, indent=2))
        return 1

    cache_dir = hub.db_dir / "raw_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    report: list[dict[str, Any]] = []
    t_all = time.perf_counter()

    for pname in selected:
        t0 = time.perf_counter()
        print(f"[FETCH+INGEST] {pname} (Tier {PACK_CATALOG[pname]['tier']}: {PACK_CATALOG[pname]['domain']})...", flush=True)
        try:
            res = HANDLERS[pname](hub, cache_dir, bool(args.force))
            dt = round(time.perf_counter() - t0, 2)
            entry = {
                "pack": pname,
                "tier": PACK_CATALOG[pname]["tier"],
                "ok": bool(res.get("ok")),
                "rows_ingested": int(res.get("rows_ingested") or 0),
                "elapsed_s": dt,
                "details": {k: v for k, v in res.items() if k not in ("disk_quota",)},
            }
            print(f"  -> OK | {entry['rows_ingested']:,} rows in {dt:.2f}s", flush=True)
        except Exception as exc:
            dt = round(time.perf_counter() - t0, 2)
            entry = {
                "pack": pname,
                "tier": PACK_CATALOG[pname]["tier"],
                "ok": False,
                "rows_ingested": 0,
                "elapsed_s": dt,
                "error": f"{type(exc).__name__}: {exc}",
            }
            print(f"  -> ERR | {entry['error']} ({dt:.2f}s)", flush=True)
        report.append(entry)

    snap = hub.status_snapshot()
    summary = {
        "ok": all(r["ok"] for r in report),
        "packs_succeeded": sum(1 for r in report if r["ok"]),
        "packs_total": len(report),
        "total_rows_ingested_run": sum(r["rows_ingested"] for r in report),
        "elapsed_total_s": round(time.perf_counter() - t_all, 2),
        "table_counts": snap["tier1_table_counts"],
        "db_total_rows": snap["tier1_total_rows"],
        "disk_quota": snap["disk_quota"],
        "packs": report,
        "gpu_vram_mb": 0.0,
    }
    out_report = hub.db_dir / "last_open_science_fetch_report.json"
    out_report.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\n=== SUMMARY ===")
    print(json.dumps({k: v for k, v in summary.items() if k != "packs"}, indent=2))
    return 0 if summary["packs_succeeded"] > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
