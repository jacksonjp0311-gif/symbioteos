"""
SymbioteOS v23.0 Core Module: Organ 49 Typed Organ Composition Protocol.
========================================================================
Declares explicit static input/output type signatures for all deterministic
and visual SymbioteOS organs (Organs 21-42) and executes type-checked,
Merkle-audited multi-organ pipelines with automatic schema adaptation.

Solves two real failure modes discovered during live v15-v22 torture testing:
  1. Signature Mismatch Failures (e.g., passing two positional ints to
     Organ_21_ModularInverse instead of a `(a, m)` tuple).
  2. Manual Multi-Hop Friction: enables automatic, statically verified chains
     such as:
       - Organ_32_SymbolicCalc (INT) + Organ_33_MatrixEigen (INT)
         -> Organ_21_ModularInverse (INT)
       - Organ_29_LinearAlgebra (MATRIX/VECTOR) -> Organ_33_MatrixEigen (SPECTRUM)
         -> Organ38_ChartPlotter (SVG)
       - Organ_37_BellmanFord (SHORTEST_PATH) -> Organ39_DiagramSVG (SVG)

Runs 100% deterministically on CPU (0 MB GPU VRAM).
"""
from __future__ import annotations

import ast
import hashlib
import json
import time
from dataclasses import dataclass
from typing import Any, Callable


# Canonical Organ Type Lattice
ORGAN_TYPES = frozenset({
    "INT", "FLOAT", "NUMBER", "RATIONAL", "PAIR_INT", "VECTOR", "MATRIX",
    "GRAPH", "PATH_RESULT", "INTERVAL", "TABLE", "EXPR", "REGEX", "DATE",
    "FINANCE_SPEC", "BAYES_SPEC", "PHYSICS_SPEC", "TEXT", "SVG", "PNG",
    "WIDGET_HTML", "ANY",
})

# Subtype compatibility: (produced_type, accepted_type)
_SUBTYPES: dict[str, set[str]] = {
    "INT": {"INT", "NUMBER", "FLOAT", "RATIONAL", "TEXT", "ANY"},
    "FLOAT": {"FLOAT", "NUMBER", "TEXT", "ANY"},
    "RATIONAL": {"RATIONAL", "NUMBER", "TEXT", "ANY"},
    "NUMBER": {"NUMBER", "FLOAT", "TEXT", "ANY"},
    "PAIR_INT": {"PAIR_INT", "VECTOR", "ANY"},
    "VECTOR": {"VECTOR", "ANY"},
    "MATRIX": {"MATRIX", "ANY"},
    "GRAPH": {"GRAPH", "ANY"},
    "PATH_RESULT": {"PATH_RESULT", "GRAPH", "TEXT", "ANY"},
    "INTERVAL": {"INTERVAL", "TEXT", "ANY"},
    "TABLE": {"TABLE", "ANY"},
    "TEXT": {"TEXT", "ANY"},
    "SVG": {"SVG", "ANY"},
    "PNG": {"PNG", "ANY"},
    "WIDGET_HTML": {"WIDGET_HTML", "ANY"},
    "ANY": set(ORGAN_TYPES),
}


def types_compatible(produced: str, required: str) -> bool:
    p = str(produced or "ANY").upper()
    r = str(required or "ANY").upper()
    if r == "ANY" or p == r:
        return True
    return r in _SUBTYPES.get(p, {p, "ANY"})


@dataclass(frozen=True)
class OrganTypeSignature:
    organ_name: str
    input_type: str
    output_type: str
    description: str
    payload_hint: str


# Formal Type Registry for SymbioteOS Organs 21-42
ORGAN_TYPE_REGISTRY: dict[str, OrganTypeSignature] = {
    "Organ_21_ModularInverse": OrganTypeSignature(
        "Organ_21_ModularInverse", "PAIR_INT", "INT",
        "Exact modular multiplicative inverse a^-1 mod m via Extended Euclidean Algorithm",
        "(a, m) tuple of two integers",
    ),
    "Organ_22_RationalAlgebra": OrganTypeSignature(
        "Organ_22_RationalAlgebra", "EXPR", "RATIONAL",
        "Exact rational arithmetic over Q with zero floating-point drift",
        "expression string e.g. '3/7 + 5/11'",
    ),
    "Organ_23_UnitsDimensions": OrganTypeSignature(
        "Organ_23_UnitsDimensions", "PHYSICS_SPEC", "FLOAT",
        "Exact SI unit conversion and dimensional consistency check",
        "(value, from_unit, to_unit)",
    ),
    "Organ_24_CalendarDates": OrganTypeSignature(
        "Organ_24_CalendarDates", "DATE", "TEXT",
        "Exact Gregorian calendar day-of-week & date-delta arithmetic",
        "('2026-12-21', 45) or date tuple",
    ),
    "Organ_25_IntervalBounds": OrganTypeSignature(
        "Organ_25_IntervalBounds", "INTERVAL", "INTERVAL",
        "Rigorous interval arithmetic with guaranteed lower/upper enclosures",
        "('add'|'mul', (lo1, hi1), (lo2, hi2))",
    ),
    "Organ_26_HashEncoding": OrganTypeSignature(
        "Organ_26_HashEncoding", "TEXT", "TEXT",
        "Exact SHA-256, Base64, and CRC32 cryptographic digests",
        "('sha256'|'b64enc', 'text')",
    ),
    "Organ_27_FinanceAmortization": OrganTypeSignature(
        "Organ_27_FinanceAmortization", "FINANCE_SPEC", "FLOAT",
        "Exact loan amortization, compound interest, and NPV schedules",
        "('compound'|'loan', ...)",
    ),
    "Organ_28_StatsBayes": OrganTypeSignature(
        "Organ_28_StatsBayes", "BAYES_SPEC", "FLOAT",
        "Exact Bayesian posterior updates, combinatorics, and normal CDF/z-scores",
        "('bayes', prior, sens, fpr)",
    ),
    "Organ_29_LinearAlgebra": OrganTypeSignature(
        "Organ_29_LinearAlgebra", "MATRIX", "VECTOR",
        "Exact Gaussian elimination Ax=b, matrix multiplication, and determinant",
        "('solve'|'det'|'mul', ...)",
    ),
    "Organ_32_SymbolicCalc": OrganTypeSignature(
        "Organ_32_SymbolicCalc", "EXPR", "NUMBER",
        "Exact symbolic polynomial differentiation, definite integration, and roots",
        "('integrate', [c0, c1, ...], a, b) or ('diff', ...)",
    ),
    "Organ_33_MatrixEigen": OrganTypeSignature(
        "Organ_33_MatrixEigen", "MATRIX", "NUMBER",
        "Exact 2x2/3x3 determinant, trace, characteristic polynomial, and eigenvalues",
        "('det'|'eigen2x2'|'trace', [[...]])",
    ),
    "Organ_34_TableQuery": OrganTypeSignature(
        "Organ_34_TableQuery", "TABLE", "TABLE",
        "Exact SQL-style filter, group-by, and aggregation over structured rows",
        "(rows, group_col, agg_col, op)",
    ),
    "Organ_35_PhysicsUnits": OrganTypeSignature(
        "Organ_35_PhysicsUnits", "PHYSICS_SPEC", "FLOAT",
        "Exact classical mechanics, kinematics, and energy conservation formulas",
        "('kinetic'|'escape_v'|'kepler', ...)",
    ),
    "Organ_36_RegexAudit": OrganTypeSignature(
        "Organ_36_RegexAudit", "REGEX", "TEXT",
        "Static ReDoS catastrophic-backtracking audit & safe match verification",
        "('audit'|'match', pattern, text)",
    ),
    "Organ_37_BellmanFord": OrganTypeSignature(
        "Organ_37_BellmanFord", "GRAPH", "PATH_RESULT",
        "Exact shortest path with negative edge weights and negative-cycle extraction",
        "(n_nodes, edges, src, dst)",
    ),
    "Organ38_ChartPlotter": OrganTypeSignature(
        "Organ38_ChartPlotter", "VECTOR", "SVG",
        "Deterministic zero-VRAM dark-cockpit SVG chart engine",
        "JSON chart spec {type, title, labels, values}",
    ),
    "Organ39_DiagramSVG": OrganTypeSignature(
        "Organ39_DiagramSVG", "GRAPH", "SVG",
        "Deterministic zero-VRAM SVG architecture, graph, and mindmap renderer",
        "JSON diagram spec {mode, title, nodes, edges}",
    ),
    "Organ40_ImageStudio": OrganTypeSignature(
        "Organ40_ImageStudio", "TEXT", "PNG",
        "Deterministic procedural 24-bit PNG visual synthesizer",
        "JSON scene spec {scene, palette, title}",
    ),
    "Organ41_InteractiveWidget": OrganTypeSignature(
        "Organ41_InteractiveWidget", "TEXT", "WIDGET_HTML",
        "Sandboxed interactive HTML5/SVG physics & conformal widget engine",
        "JSON widget spec {template, title}",
    ),
    "Organ42_CreativeCanvas": OrganTypeSignature(
        "Organ42_CreativeCanvas", "TEXT", "WIDGET_HTML",
        "Multi-slide glass presentation deck composer",
        "JSON deck spec {title, slides}",
    ),
    "Pegasus_CodeMap": OrganTypeSignature(
        "Pegasus_CodeMap", "TEXT", "TEXT",
        "Bounded Python AST & JS/TS symbol mapper inside PEGASUS path jail",
        '{"path": "symbioteos/workspace_agent.py"}',
    ),
    "Pegasus_Monitor": OrganTypeSignature(
        "Pegasus_Monitor", "TEXT", "TEXT",
        "Read-only host CPU/RAM/Disk/llama-server health probe (0 MB GPU VRAM)",
        "status",
    ),
    "Pegasus_ProjectTree": OrganTypeSignature(
        "Pegasus_ProjectTree", "TEXT", "TEXT",
        "Jailed bounded directory tree listing excluding secrets and links",
        '{"subpath": "symbioteos/core", "max_entries": 80}',
    ),
    "Pegasus_SafeCheck": OrganTypeSignature(
        "Pegasus_SafeCheck", "TEXT", "TEXT",
        "Allowlisted CPU-only py_compile or Job-Object-contained pytest verifier",
        '{"mode": "py_compile", "path": "symbioteos/server.py"}',
    ),
    "Organ57_TrajectoryForesight": OrganTypeSignature(
        "Organ57_TrajectoryForesight", "TEXT", "TEXT",
        "Mid-stream dual-species trajectory alignment and Law 37 dI/dt status",
        "status",
    ),
}


def adapt_organ_payload(organ_name: str, raw_payload: Any, prev_outputs: dict[str, Any]) -> Any:
    """
    Type-safe automatic payload adapter preventing common LLM signature errors
    (such as passing two args instead of a `(a, m)` tuple to Organ_21_ModularInverse)
    and resolving `$step_id` references across chained hops.
    """
    def _resolve_refs(obj: Any) -> Any:
        if isinstance(obj, str) and obj.startswith("$"):
            key = obj[1:]
            if key in prev_outputs:
                return prev_outputs[key]
        if isinstance(obj, list):
            return [_resolve_refs(x) for x in obj]
        if isinstance(obj, tuple):
            return tuple(_resolve_refs(x) for x in obj)
        if isinstance(obj, dict):
            return {k: _resolve_refs(v) for k, v in obj.items()}
        return obj

    val = _resolve_refs(raw_payload)

    # Coerce numeric strings cleanly when a prior organ returned repr/str
    def _as_int(x: Any) -> int:
        if isinstance(x, bool):
            raise TypeError("Expected integer, got bool")
        if isinstance(x, int):
            return x
        if isinstance(x, float) and x.is_integer():
            return int(x)
        s = str(x).strip().strip("'\"")
        if "/" in s:
            num, den = s.split("/", 1)
            if int(den) == 1:
                return int(num)
        return int(float(s)) if "." in s and float(s).is_integer() else int(s)

    if organ_name == "Organ_21_ModularInverse":
        if isinstance(val, dict) and "a" in val and "m" in val:
            return (_as_int(val["a"]), _as_int(val["m"]))
        if isinstance(val, (list, tuple)) and len(val) == 2:
            return (_as_int(val[0]), _as_int(val[1]))
    if organ_name == "Organ_37_BellmanFord":
        if isinstance(val, (list, tuple)) and len(val) >= 3:
            return (int(val[0]), list(val[1]), int(val[2]))
    return val


def adapt_live_arg_expr(organ_name: str, raw_arg: str) -> str:
    """
    Organ 49 Live Chat Auto-Adapter (v24.0):
    Normalizes common LLM-emitted JSON/dict/tuple payload variants for mounted
    permanent QR organs (especially Organ_37_BellmanFord and Organ_21_ModularInverse)
    BEFORE sandbox execution so Hop #1 succeeds with zero schema-retry hops!
    """
    txt = str(raw_arg or "").strip()
    if not txt:
        return txt
    parsed: Any = None
    try:
        parsed = json.loads(txt)
    except Exception:
        try:
            parsed = ast.literal_eval(txt)
        except Exception:
            return txt

    if organ_name == "Organ_37_BellmanFord":
        def _norm_edges(raw_edges: Any) -> list[tuple[int, int, float]]:
            out_e: list[tuple[int, int, float]] = []
            if not isinstance(raw_edges, (list, tuple)):
                return out_e
            for e in raw_edges:
                if isinstance(e, (list, tuple)) and len(e) >= 3:
                    w = float(e[2])
                    out_e.append((int(e[0]), int(e[1]), int(w) if w.is_integer() else w))
                elif isinstance(e, dict):
                    u = e.get("from", e.get("u", e.get("src", e.get("source", 0))))
                    v = e.get("to", e.get("v", e.get("dst", e.get("target", 0))))
                    w = float(e.get("weight", e.get("w", e.get("cost", 0))))
                    out_e.append((int(u), int(v), int(w) if w.is_integer() else w))
            return out_e

        if isinstance(parsed, dict):
            edges = _norm_edges(parsed.get("edges", []))
            src = int(parsed.get("source", parsed.get("src", parsed.get("start", 0))))
            n_val = parsed.get("n_nodes", parsed.get("n", parsed.get("num_nodes", parsed.get("vertices"))))
            if n_val is None:
                nodes_field = parsed.get("nodes")
                if isinstance(nodes_field, int):
                    n_val = nodes_field
                elif isinstance(nodes_field, (list, tuple)):
                    n_val = len(nodes_field)
                elif edges:
                    n_val = max(max(u, v) for u, v, _ in edges) + 1
                else:
                    n_val = 1
            return repr((int(n_val), edges, src))
        if isinstance(parsed, (list, tuple)) and len(parsed) >= 3:
            # Handle (n_nodes, edges, source[, target]) cleanly
            n_val = int(parsed[0]) if isinstance(parsed[0], (int, float)) else (len(parsed[0]) if isinstance(parsed[0], (list, tuple)) else 1)
            edges = _norm_edges(parsed[1])
            src = int(parsed[2])
            return repr((n_val, edges, src))

    if organ_name == "Organ_21_ModularInverse":
        if isinstance(parsed, dict) and "a" in parsed and "m" in parsed:
            return repr((int(parsed["a"]), int(parsed["m"])))
        if isinstance(parsed, (list, tuple)) and len(parsed) == 2:
            return repr((int(parsed[0]), int(parsed[1])))

    return txt


class Organ49TypedCompositionBus:
    """
    Organ 49: Statically Type-Checked Multi-Organ Composition & Execution Bus.
    """

    @staticmethod
    def get_registry() -> dict[str, dict[str, str]]:
        return {
            name: {
                "organ_name": sig.organ_name,
                "input_type": sig.input_type,
                "output_type": sig.output_type,
                "description": sig.description,
                "payload_hint": sig.payload_hint,
            }
            for name, sig in ORGAN_TYPE_REGISTRY.items()
        }

    @staticmethod
    def validate_pipeline(steps: list[dict[str, Any]]) -> dict[str, Any]:
        """
        Statically validate a multi-organ pipeline before executing a single hop.
        Each step: {"id": "s1", "organ": "Organ_32_SymbolicCalc", "payload": ..., "consumes": ["s0"] (optional)}.
        """
        if not steps or len(steps) > 6:
            return {"ok": False, "error": f"Pipeline length {len(steps)} outside [1, 6].", "edges": []}
        produced: dict[str, str] = {}
        edges: list[dict[str, Any]] = []
        for idx, st in enumerate(steps):
            sid = str(st.get("id") or f"step_{idx + 1}")
            org = str(st.get("organ") or "")
            if org not in ORGAN_TYPE_REGISTRY:
                return {"ok": False, "error": f"Unknown organ in typed registry: {org}", "edges": edges}
            sig = ORGAN_TYPE_REGISTRY[org]
            consumes = list(st.get("consumes") or [])
            # Multi-input fan-in: two INT/NUMBER outputs naturally pair into PAIR_INT!
            if len(consumes) == 2 and sig.input_type == "PAIR_INT":
                t0 = produced.get(consumes[0], "UNKNOWN")
                t1 = produced.get(consumes[1], "UNKNOWN")
                if not (types_compatible(t0, "NUMBER") and types_compatible(t1, "NUMBER")):
                    return {
                        "ok": False,
                        "error": f"Type mismatch at {sid} ({org}): cannot pair ({t0}, {t1}) into PAIR_INT",
                        "edges": edges,
                    }
                edges.append({"from": consumes, "to": sid, "types": f"({t0}, {t1}) -> PAIR_INT", "valid": True})
            else:
                for src in consumes:
                    if src not in produced:
                        return {"ok": False, "error": f"Step {sid} references undefined prior step '{src}'", "edges": edges}
                    src_t = produced[src]
                    # Visual organs accept adapted NUMBER/VECTOR/PATH_RESULT payloads transparently
                    target_t = "ANY" if org in ("Organ38_ChartPlotter", "Organ39_DiagramSVG") else sig.input_type
                    if not types_compatible(src_t, target_t):
                        return {
                            "ok": False,
                            "error": f"Type mismatch: {src} produces {src_t}, incompatible with {org} ({sig.input_type})",
                            "edges": edges,
                        }
                    edges.append({"from": src, "to": sid, "types": f"{src_t} -> {sig.input_type}", "valid": True})
            produced[sid] = sig.output_type
        return {"ok": True, "error": None, "n_steps": len(steps), "produced_types": produced, "edges": edges}

    @staticmethod
    def execute_pipeline(
        steps: list[dict[str, Any]],
        organ_executor: Callable[[str, Any], dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Validate types statically, then execute every step in order, resolving
        `$step_id` references and adapting payloads automatically.
        """
        t0 = time.perf_counter()
        val = Organ49TypedCompositionBus.validate_pipeline(steps)
        if not val["ok"]:
            return {"ok": False, "stage_failed": "TYPE_CHECK", "error": val["error"], "hops": []}

        prev_outputs: dict[str, Any] = {}
        hops: list[dict[str, Any]] = []
        for idx, st in enumerate(steps):
            sid = str(st.get("id") or f"step_{idx + 1}")
            org = str(st["organ"])
            adapted_payload = adapt_organ_payload(org, st.get("payload"), prev_outputs)
            try:
                res = organ_executor(org, adapted_payload)
            except Exception as exc:
                res = {"ok": False, "error": f"UNHANDLED_ORGAN_CRASH: {exc}"}
            if not res.get("ok"):
                hops.append({
                    "id": sid,
                    "organ": org,
                    "ok": False,
                    "adapted_payload": repr(adapted_payload)[:160],
                    "error": res.get("error") or "EXEC_FAIL",
                })
                return {
                    "ok": False,
                    "stage_failed": sid,
                    "error": f"Step {sid} ({org}) failed: {res.get('error')}",
                    "hops": hops,
                    "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                }
            raw_val = res.get("value")
            # Parse Python literal cleanly if executor returned repr string
            parsed_val = raw_val
            if isinstance(raw_val, str):
                try:
                    parsed_val = ast.literal_eval(raw_val)
                except Exception:
                    parsed_val = raw_val
            prev_outputs[sid] = parsed_val
            hops.append({
                "id": sid,
                "organ": org,
                "ok": True,
                "input_type": ORGAN_TYPE_REGISTRY[org].input_type,
                "output_type": ORGAN_TYPE_REGISTRY[org].output_type,
                "adapted_payload": repr(adapted_payload)[:160],
                "value": parsed_val,
                "result_str": str(res.get("value", ""))[:180],
                "visual": res.get("visual"),
            })

        chain_sha = hashlib.sha256(
            json.dumps(
                [{"id": h["id"], "organ": h["organ"], "result": h["result_str"]} for h in hops],
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()[:16]
        return {
            "ok": True,
            "error": None,
            "n_hops": len(hops),
            "type_edges": val["edges"],
            "hops": hops,
            "final_value": hops[-1]["value"] if hops else None,
            "final_visual": hops[-1].get("visual") if hops else None,
            "pipeline_sha256": chain_sha,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }

    @staticmethod
    def list_recipes() -> list[dict[str, Any]]:
        """Curated verified multi-organ typed pipelines ready for 1-click Organ Lab execution."""
        return [
            {
                "id": "calc_eigen_modinv",
                "title": "Integral + Matrix Det -> Modular Inverse (3-Hop Typed Chain)",
                "steps": [
                    {"id": "s1", "organ": "Organ_32_SymbolicCalc", "payload": ("integrate", [5, 2, -6, 4], 0, 3)},
                    {"id": "s2", "organ": "Organ_33_MatrixEigen", "payload": ("det", [[3, 1, 2], [0, 4, 1], [2, 1, 5]])},
                    {"id": "s3", "organ": "Organ_21_ModularInverse", "consumes": ["s1", "s2"], "payload": ["$s1", "$s2"]},
                ],
            },
            {
                "id": "bellman_to_diagram",
                "title": "Negative-Weight Bellman-Ford -> SVG Graph Diagram (2-Hop)",
                "steps": [
                    {"id": "g1", "organ": "Organ_37_BellmanFord", "payload": (4, [(0, 1, 4), (0, 2, 5), (1, 2, -3), (2, 3, 2)], 0)},
                    {
                        "id": "v1",
                        "organ": "Organ39_DiagramSVG",
                        "consumes": ["g1"],
                        "payload": {
                            "mode": "graph",
                            "title": "Bellman-Ford Shortest Path (0 -> 3)",
                            "nodes": ["N0 (d=0)", "N1 (d=4)", "N2 (d=1)", "N3 (d=3)"],
                            "edges": [
                                {"from": "N0 (d=0)", "to": "N1 (d=4)", "label": "+4"},
                                {"from": "N0 (d=0)", "to": "N2 (d=1)", "label": "+5"},
                                {"from": "N1 (d=4)", "to": "N2 (d=1)", "label": "-3"},
                                {"from": "N2 (d=1)", "to": "N3 (d=3)", "label": "+2"},
                            ],
                        },
                    },
                ],
            },
            {
                "id": "pegasus_codemap_to_svg",
                "title": "PEGASUS CodeMap -> Live Architecture Diagram (2-Hop Cross-Domain)",
                "steps": [
                    {"id": "cm1", "organ": "Pegasus_CodeMap", "payload": '{"path": "symbioteos/core/organ57_trajectory_foresight.py"}'},
                    {
                        "id": "v2",
                        "organ": "Organ39_DiagramSVG",
                        "consumes": ["cm1"],
                        "payload": {
                            "mode": "architecture",
                            "title": "Organ 57 + Law 37 Trajectory Foresight Topology",
                            "center": "Organ57 + Law37",
                            "branches": [
                                {"label": "Mid-Stream Sensing", "items": ["64D Bus Anchor", "Mamba Checkpoint"]},
                                {"label": "Stopping Law", "items": ["dI/dt Rate", "CUSUM Stall"]},
                            ],
                        },
                    },
                ],
            },
        ]
