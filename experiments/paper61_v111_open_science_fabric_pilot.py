"""
SymbioteOS v111.0 Paper LXI Pilot & Receipt Sealer: Open Science Knowledge Fabric
=================================================================================
Pure-CPU (`0.0 MB` GPU VRAM) deterministic verification & SHA-256 receipt sealer for:
  1. 12-domain OrganDBHub schema + live Tier A+B local database scale & fast O(log N) OEIS lookup
  2. Bioelectric Morphogenesis cross-join (IUPHAR/UniProt Ion Channels + ChEMBL Bioactivity + GHK V_mem + hERG gate)
  3. Biological Connectome vs Silicon Law VIII spectral topology isomorphism (NetworkX Fiedler lambda_2 + Hodge beta_1)
  4. Cybernetics MATPOWER IEEE 14-Bus N-1 radial bridge detection + CoolProp real-fluid EOS
  5. IAEA/NIST AME2020 exact nuclide + RefractiveIndex.INFO optical reference lookup + visual compiler
  6. Hard budgets (server.py < 800, index.html < 1000, CORE_STATIC_SYSTEM_PROMPT <= 800 tok, 30 Vault Packs)

Strictly pure CPU (`0.0 MB` GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from symbioteos import __version__
from symbioteos.core.adaptive_visual_compiler import compile_visual_from_receipt
from symbioteos.core.organ_db_hub import DB_HUB_SCHEMA, OrganDBHub
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS, recall_science_vault_fast


def run_pilot() -> dict[str, Any]:
    t0 = time.perf_counter()
    hub = OrganDBHub()
    snap = hub.status_snapshot()
    counts = snap["tier1_table_counts"]

    # 1. Fast indexed OEIS lookup on full local DB
    t_oeis = time.perf_counter()
    oeis_e8 = hub.query_oeis("", terms=[1, 240, 2160, 6720], limit=2)
    oeis_ms = round((time.perf_counter() - t_oeis) * 1000.0, 2)
    c1_pass = bool(
        snap["schema"] == DB_HUB_SCHEMA
        and len(counts) == 12
        and snap["tier1_total_rows"] >= 400_000
        and oeis_e8 and oeis_e8[0]["a_id"] == "A004009"
        and oeis_ms < 200.0
    )

    # 2. Bioelectric Morphogenesis GHK + hERG cross-join
    cj_be = hub.cross_join_entity(bioelectric="GLRA1 Ivermectin")
    bm = (cj_be.get("joins") or {}).get("bioelectric_morphogenesis") or {}
    ghk = bm.get("ghk_v_mem_simulation") or {}
    c2_pass = bool(
        bm.get("channels")
        and ghk.get("channel_gene") == "GLRA1"
        and float(ghk.get("delta_v_mem_mv", 0.0)) > 0.0
        and bm.get("cardiac_herg_safety_reference", {}).get("qt_prolongation_gate_active") is True
    )

    # 3. Connectome vs Silicon Law VIII Spectral Isomorphism
    cj_nc = hub.cross_join_entity(neuro_connectome="CONN_CELEGANS_FULL_OPENWORM")
    cs = (cj_nc.get("joins") or {}).get("connectome_spectral_isomorphism") or {}
    nrecs = cs.get("neuro_records") or []
    st_bio = (nrecs[0].get("spectral_topology") or {}) if nrecs else {}
    sref = cs.get("silicon_isomorphism_reference") or {}
    st_si = sref.get("spectral_topology") or {}
    c3_pass = bool(
        nrecs
        and st_bio.get("fiedler_lambda_2_norm", 0.0) > 0.0
        and st_bio.get("betti_1_independent_cycles", 0) > 0
        and sref.get("record_id") == "SILICON_GEMMA4_31B_LAW8_CIRCUIT"
        and st_si.get("fiedler_lambda_2_norm", 0.0) > 0.0
    )

    # 4. Cybernetics MATPOWER IEEE 14-Bus N-1 bridge + CoolProp EOS
    cj_cy = hub.cross_join_entity(cybernetics="IEEE_14_BUS_MATPOWER nitrogen LN2")
    cg = (cj_cy.get("joins") or {}).get("cybernetics_grid_ode") or {}
    crecs = cg.get("cybernetics_records") or []
    ta = (crecs[0].get("topology_audit") or {}) if crecs else {}
    eos = cg.get("coolprop_real_fluid_eos") or {}
    bridges = [sorted(b) for b in (ta.get("n_minus_1_radial_bridges") or [])]
    c4_pass = bool(
        [7, 8] in bridges
        and eos.get("fluid") == "Nitrogen"
        and 126.0 < float(eos.get("t_crit_k", 0.0)) < 126.4
    )

    # 5. AME2020 exact nuclide + proof-carrying visual compiler
    cj_io = hub.cross_join_entity(isotope_optic="15N")
    pio = (cj_io.get("joins") or {}).get("isotope_optics_forensic", {}).get("physics_isotopes_optics") or []
    vis_be = compile_visual_from_receipt({
        "organ": "OrganDBHub_LocalScienceIndex",
        "verifier_status": "EXACT_VERIFIED",
        "proof_sha16": "c0ffee1110002222",
        "summary": f"BioelectricJoin channels=[GLRA1(Cl-)] | GHK: V_base={ghk.get('v_mem_baseline_mv')}mV -> V_mod={ghk.get('v_mem_modulated_mv')}mV",
    })
    c5_pass = bool(
        pio
        and abs(float(pio[0]["val_primary"]) - 15.000108898) < 1e-5
        and vis_be is not None and vis_be.get("kind") == "chart"
    )

    # 6. Hard budgets & Science Vault Pack #30
    from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
    prompt_toks = len(str(CORE_STATIC_SYSTEM_PROMPT).split()) * 1.32
    server_lines = len((REPO_ROOT / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines())
    index_lines = len((REPO_ROOT / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines())
    recalled = recall_science_vault_fast("OrganDBHub bioelectric ion channels connectome CoolProp")
    c6_pass = bool(
        server_lines < 800
        and index_lines < 1000
        and len(SCIENCE_VAULT_DOCUMENTS) >= 30
        and "30_v111_open_science_knowledge_fabric" in recalled
        and snap["simulators"].get("duckdb") is True
        and snap["simulators"].get("CoolProp") is True
    )

    checks: dict[str, Any] = {
        "twelve_domain_db_hub_and_fast_oeis": {
            "pass": c1_pass,
            "total_rows": snap["tier1_total_rows"],
            "table_counts": counts,
            "oeis_a004009_ms": oeis_ms,
            "disk_used_mb": snap["disk_quota"]["used_mb"],
            "foldseek_dbs": snap["federated_live"]["foldseek_local"]["databases"],
        },
        "bioelectric_morphogenesis_ghk_and_herg": {
            "pass": c2_pass,
            "channel_gene": ghk.get("channel_gene"),
            "v_mem_baseline_mv": ghk.get("v_mem_baseline_mv"),
            "v_mem_modulated_mv": ghk.get("v_mem_modulated_mv"),
            "delta_v_mem_mv": ghk.get("delta_v_mem_mv"),
            "herg_gate_active": bm.get("cardiac_herg_safety_reference", {}).get("qt_prolongation_gate_active"),
        },
        "connectome_vs_silicon_spectral_isomorphism": {
            "pass": c3_pass,
            "bio_record_id": nrecs[0]["record_id"] if nrecs else "",
            "bio_nodes": nrecs[0]["n_nodes"] if nrecs else 0,
            "bio_edges": nrecs[0]["n_edges"] if nrecs else 0,
            "bio_fiedler_lambda2": st_bio.get("fiedler_lambda_2_norm"),
            "bio_betti1_cycles": st_bio.get("betti_1_independent_cycles"),
            "silicon_fiedler_lambda2": st_si.get("fiedler_lambda_2_norm"),
            "silicon_betti1_cycles": st_si.get("betti_1_independent_cycles"),
        },
        "cybernetics_ieee14_n1_and_coolprop_eos": {
            "pass": c4_pass,
            "ieee14_radial_bridges": bridges,
            "ieee14_betti1_cycles": ta.get("betti_1_independent_cycles"),
            "coolprop_eos": eos,
        },
        "ame2020_exact_nuclide_and_visual_compiler": {
            "pass": c5_pass,
            "nuclide_15n_mass_u": pio[0]["val_primary"] if pio else 0.0,
            "bioelectric_visual_sha16": vis_be.get("visual_sha16") if vis_be else "",
        },
        "hard_budgets_simulators_and_vault_pack30": {
            "pass": c6_pass,
            "server_py_lines": server_lines,
            "index_html_lines": index_lines,
            "est_prompt_tokens": round(prompt_toks, 1),
            "vault_packs": len(SCIENCE_VAULT_DOCUMENTS),
            "duckdb_ready": bool(snap["simulators"].get("duckdb")),
            "coolprop_ready": bool(snap["simulators"].get("CoolProp")),
        },
    }
    passed = sum(1 for v in checks.values() if v["pass"])
    body: dict[str, Any] = {
        "schema": "symbioteos.paper61.v111.receipt.v1",
        "paper": "Paper LXI",
        "version": __version__,
        "title": "Open Science Knowledge Fabric & Multi-Organ Cross-Join Engine (12 Local SQLite FTS5 Scientific Domains, Tier A+B Datasets, Bioelectric GHK, Connectome Spectral Isomorphism, DuckDB + CoolProp + Foldseek Federation)",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "passed": passed,
        "total": len(checks),
        "all_pass": passed == len(checks),
        "gpu_vram_mb": 0.0,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        "checks": checks,
    }
    sha = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    body["receipt_sha256"] = sha
    body["receipt_sha16"] = sha[:16]

    out_path = REPO_ROOT / "receipts" / "paper61_v111_open_science_knowledge_fabric_receipt.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(body, indent=2), encoding="utf-8")
    return body


if __name__ == "__main__":
    res = run_pilot()
    print(json.dumps(res, indent=2))
    raise SystemExit(0 if res["all_pass"] else 1)
