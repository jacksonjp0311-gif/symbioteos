"""
SymbioteOS v84.0 Core Module: Zero-Trust Data-Driven Organ Registry
====================================================================
Single source of truth for organ manifests, capability/trigger indexes,
dependency DAG cycle validation, manifest-derived read-only reflex permissions,
Phase-2 dual-mode dispatch, and CSRF-gated zero-trust safe hot-reload.

Security invariants (0.0 MB GPU VRAM, zero external YAML dependencies):
  1. Pure stdlib JSON manifests with canonical SHA-256 digests (`organ_manifests/*.json`).
  2. Strict module path allowlist (`^symbioteos\\.core\\.[A-Za-z0-9_]+$`) blocking
     arbitrary imports, path traversal, and untrusted file execution.
  3. Capability security tiers (`read_only`, `stateful_local`, `human_approval_write`)
     from which `readonly_reflex_organs()` is derived directly.
  4. Atomic drain-and-rollback hot-reload gated behind explicit authenticated API calls
     (never blind unauthenticated filesystem auto-exec).
"""
from __future__ import annotations

import hashlib
import importlib
import json
import re
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_MODULE_ALLOWLIST_RE = re.compile(r"^symbioteos\.core\.[A-Za-z][A-Za-z0-9_]{1,80}$")
_ORGAN_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{2,64}$")
_CLASS_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{1,64}$")
_VALID_STATUS = frozenset({"active", "deprecated", "experimental", "disabled"})
_VALID_ACCESS = frozenset({"read_only", "stateful_local", "human_approval_write"})
_VALID_SUBSTRATE = frozenset({"cpu", "gpu", "npu", "hybrid"})

DEFAULT_MANIFEST_DIR = Path(__file__).resolve().parent / "organ_manifests"


class RegistryError(ValueError):
    """Raised when an organ manifest fails zero-trust schema, security, or DAG validation."""


def compute_manifest_digest(payload: dict[str, Any]) -> str:
    """Compute canonical SHA-256 digest of a manifest dict excluding `manifest_sha256`."""
    body = {k: v for k, v in payload.items() if k != "manifest_sha256"}
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class OrganManifest:
    id: int
    organ: str
    version: str
    status: str
    description: str
    cluster: str
    module_path: str
    class_name: str
    engine_attr: str
    access_tier: str
    substrate: str
    max_vram_mb: int
    requires: tuple[str, ...] = field(default_factory=tuple)
    optional: tuple[str, ...] = field(default_factory=tuple)
    capabilities: tuple[str, ...] = field(default_factory=tuple)
    triggers: tuple[str, ...] = field(default_factory=tuple)
    sheaf_participation: bool = True
    manifest_sha256: str = ""
    source_file: str = ""

    def to_dict(self, *, include_digest: bool = True) -> dict[str, Any]:
        d: dict[str, Any] = {
            "id": int(self.id),
            "organ": self.organ,
            "version": self.version,
            "status": self.status,
            "description": self.description,
            "cluster": self.cluster,
            "module_path": self.module_path,
            "class_name": self.class_name,
            "engine_attr": self.engine_attr,
            "access_tier": self.access_tier,
            "substrate": self.substrate,
            "max_vram_mb": int(self.max_vram_mb),
            "requires": list(self.requires),
            "optional": list(self.optional),
            "capabilities": list(self.capabilities),
            "triggers": list(self.triggers),
            "sheaf_participation": bool(self.sheaf_participation),
        }
        if include_digest:
            d["manifest_sha256"] = self.manifest_sha256 or compute_manifest_digest(d)
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any], *, source_file: str = "", verify_digest: bool = True) -> "OrganManifest":
        if not isinstance(data, dict):
            raise RegistryError(f"Manifest {source_file or '<dict>'} must be a JSON object.")
        oid = int(data.get("id", -1))
        organ = str(data.get("organ") or "").strip()
        version = str(data.get("version") or "1.0.0").strip()
        status = str(data.get("status") or "active").strip().lower()
        description = str(data.get("description") or "").strip()
        cluster = str(data.get("cluster") or "general").strip().lower()
        module_path = str(data.get("module_path") or "").strip()
        class_name = str(data.get("class_name") or "").strip()
        engine_attr = str(data.get("engine_attr") or "").strip()
        access_tier = str(data.get("access_tier") or "read_only").strip().lower()
        substrate = str(data.get("substrate") or "cpu").strip().lower()
        max_vram_mb = int(data.get("max_vram_mb", 0))
        requires = tuple(str(x).strip() for x in (data.get("requires") or []) if str(x).strip())
        optional = tuple(str(x).strip() for x in (data.get("optional") or []) if str(x).strip())
        capabilities = tuple(str(x).strip().lower() for x in (data.get("capabilities") or []) if str(x).strip())
        triggers = tuple(str(x).strip().lower() for x in (data.get("triggers") or []) if str(x).strip())
        sheaf_part = bool(data.get("sheaf_participation", True))
        claimed_sha = str(data.get("manifest_sha256") or "").strip()

        errors: list[str] = []
        if not (1 <= oid <= 999):
            errors.append(f"invalid id={oid}")
        if not _ORGAN_NAME_RE.match(organ):
            errors.append(f"invalid organ name={organ!r}")
        if status not in _VALID_STATUS:
            errors.append(f"invalid status={status!r}")
        if not _MODULE_ALLOWLIST_RE.match(module_path):
            errors.append(f"module_path violates zero-trust allowlist: {module_path!r}")
        if not _CLASS_NAME_RE.match(class_name):
            errors.append(f"invalid class_name={class_name!r}")
        if access_tier not in _VALID_ACCESS:
            errors.append(f"invalid access_tier={access_tier!r}")
        if substrate not in _VALID_SUBSTRATE:
            errors.append(f"invalid substrate={substrate!r}")
        if max_vram_mb < 0:
            errors.append(f"negative max_vram_mb={max_vram_mb}")
        if organ in requires:
            errors.append("self-dependency in requires")

        expected_sha = compute_manifest_digest(data)
        if verify_digest and claimed_sha and claimed_sha != expected_sha:
            errors.append(f"manifest_sha256 mismatch (claimed={claimed_sha[:12]}, expected={expected_sha[:12]})")
        if errors:
            raise RegistryError(f"Manifest validation failed ({organ or source_file}): {'; '.join(errors)}")

        return cls(
            id=oid,
            organ=organ,
            version=version,
            status=status,
            description=description,
            cluster=cluster,
            module_path=module_path,
            class_name=class_name,
            engine_attr=engine_attr,
            access_tier=access_tier,
            substrate=substrate,
            max_vram_mb=max_vram_mb,
            requires=requires,
            optional=optional,
            capabilities=capabilities,
            triggers=triggers,
            sheaf_participation=sheaf_part,
            manifest_sha256=expected_sha,
            source_file=str(source_file),
        )


def _find_cycles_dfs(adj: dict[str, list[str]]) -> list[list[str]]:
    """Pure-stdlib 3-color DFS cycle detector over the hard dependency graph."""
    WHITE, GRAY, BLACK = 0, 1, 2
    color: dict[str, int] = {n: WHITE for n in adj}
    stack: list[str] = []
    cycles: list[list[str]] = []

    def _dfs(u: str) -> None:
        color[u] = GRAY
        stack.append(u)
        for v in adj.get(u, []):
            if v not in color:
                continue
            if color[v] == GRAY:
                idx = stack.index(v)
                cycles.append(stack[idx:] + [v])
            elif color[v] == WHITE:
                _dfs(v)
        stack.pop()
        color[u] = BLACK

    for node in sorted(adj.keys()):
        if color[node] == WHITE:
            _dfs(node)
    return cycles


class OrganRegistry:
    """
    Zero-Trust Data-Driven Organ Registry (0.0 MB GPU VRAM).
    Loads & SHA-256 verifies per-organ JSON manifests, validates the hard dependency
    DAG for zero cycles, derives `readonly_reflex_organs()`, builds inverted capability
    and trigger indexes, binds live stateful engine instances, and supports safe
    CSRF-gated hot-reload with automatic rollback on failure.
    """

    def __init__(self, manifest_dir: Path | str | None = None, *, verify_digests: bool = True) -> None:
        self.manifest_dir = Path(manifest_dir) if manifest_dir is not None else DEFAULT_MANIFEST_DIR
        self.verify_digests = bool(verify_digests)
        self._lock = threading.RLock()
        self._organ_locks: dict[str, threading.RLock] = {}

        self.manifests: dict[str, OrganManifest] = {}
        self.by_id: dict[int, str] = {}
        self.by_alias: dict[str, str] = {}
        self.instances: dict[str, Any] = {}
        self.capability_index: dict[str, list[str]] = {}
        self.trigger_index: dict[str, list[str]] = {}
        self.dep_graph: dict[str, list[str]] = {}
        self.stats: dict[str, dict[str, Any]] = {}
        self.cycles_detected: list[list[str]] = []
        self.load_errors: list[str] = []
        self.reloads_total: int = 0
        self.last_reload: dict[str, Any] | None = None
        self.registry_sha256: str = ""
        self.loaded_at: float = 0.0

    def boot(self, engine: Any = None) -> dict[str, Any]:
        """Load, validate, verify zero circular dependencies, index, and optionally bind engine instances."""
        with self._lock:
            self.load_manifests()
            if engine is not None:
                self.bind_engine(engine)
            return self.snapshot()

    def load_manifests(self) -> int:
        with self._lock:
            if not self.manifest_dir.is_dir():
                self.load_errors = [f"manifest_dir_missing:{self.manifest_dir}"]
                return 0
            loaded: dict[str, OrganManifest] = {}
            by_id: dict[int, str] = {}
            errors: list[str] = []
            for p in sorted(self.manifest_dir.glob("*.json")):
                try:
                    raw = json.loads(p.read_text(encoding="utf-8"))
                    m = OrganManifest.from_dict(raw, source_file=p.name, verify_digest=self.verify_digests)
                    if m.organ in loaded:
                        raise RegistryError(f"Duplicate organ name {m.organ!r} in {p.name}")
                    if m.id in by_id:
                        raise RegistryError(f"Duplicate organ id {m.id} ({m.organ} vs {by_id[m.id]})")
                    loaded[m.organ] = m
                    by_id[m.id] = m.organ
                except Exception as exc:
                    errors.append(f"{p.name}: {exc}")

            # Validate hard dependency DAG (zero cycles allowed!)
            dep_graph: dict[str, list[str]] = {nm: list(m.requires) for nm, m in loaded.items()}
            cycles = _find_cycles_dfs(dep_graph)
            if cycles:
                raise RegistryError(f"Circular organ dependencies detected: {cycles}")

            self.manifests = loaded
            self.by_id = by_id
            self.dep_graph = dep_graph
            self.cycles_detected = cycles
            self.load_errors = errors
            self._rebuild_indexes()
            self.loaded_at = round(time.time(), 2)
            return len(self.manifests)

    def _rebuild_indexes(self) -> None:
        cap_idx: dict[str, list[str]] = {}
        trig_idx: dict[str, list[str]] = {}
        aliases: dict[str, str] = {}
        digest_parts: list[str] = []
        for nm in sorted(self.manifests.keys()):
            m = self.manifests[nm]
            digest_parts.append(f"{nm}:{m.manifest_sha256}")
            if m.status != "active":
                continue
            aliases[nm.lower()] = nm
            aliases[f"organ{m.id}"] = nm
            aliases[f"o{m.id}"] = nm
            if m.engine_attr:
                aliases[m.engine_attr.lower()] = nm
            for cap in m.capabilities:
                cap_idx.setdefault(cap, []).append(nm)
            for tr in m.triggers:
                trig_idx.setdefault(tr, []).append(nm)
            self._organ_locks.setdefault(nm, threading.RLock())
            self.stats.setdefault(nm, {"calls": 0, "errors": 0, "total_ms": 0.0, "last_status": "IDLE"})
        self.capability_index = cap_idx
        self.trigger_index = trig_idx
        self.by_alias = aliases
        self.registry_sha256 = hashlib.sha256("|".join(digest_parts).encode("utf-8")).hexdigest()[:16]

    def resolve_name(self, name_or_alias: str) -> str | None:
        key = str(name_or_alias or "").strip().lower()
        return self.by_alias.get(key)

    def readonly_reflex_organs(self) -> frozenset[str]:
        """Derive the strict read-only autonomic reflex allowlist directly from active manifests."""
        with self._lock:
            return frozenset(
                nm for nm, m in self.manifests.items()
                if m.status == "active" and m.access_tier == "read_only"
            )

    def bind_engine(self, engine: Any) -> int:
        """Bind live stateful organ instances already mounted on `engine` without triggering lazy GPU properties."""
        bound = 0
        eng_cls = type(engine)
        with self._lock:
            for nm, m in self.manifests.items():
                if not m.engine_attr:
                    continue
                # Avoid eagerly evaluating lazy @property descriptors (e.g., imagine_studio) at boot
                if isinstance(getattr(eng_cls, m.engine_attr, None), property):
                    inst = getattr(engine, f"_{m.engine_attr}_inst", None)
                else:
                    inst = getattr(engine, m.engine_attr, None)
                if inst is not None:
                    self.instances[nm] = inst
                    bound += 1
        return bound

    def record_invocation(self, organ_name: str, *, elapsed_ms: float = 0.0, ok: bool = True, status: str = "EXACT_VERIFIED") -> None:
        canon = self.resolve_name(organ_name)
        if not canon:
            return
        with self._lock:
            st = self.stats.setdefault(canon, {"calls": 0, "errors": 0, "total_ms": 0.0, "last_status": "IDLE"})
            st["calls"] = int(st["calls"]) + 1
            if not ok:
                st["errors"] = int(st["errors"]) + 1
            st["total_ms"] = round(float(st["total_ms"]) + max(0.0, float(elapsed_ms)), 3)
            st["last_status"] = str(status)

    def route(self, query: str, *, top_k: int = 6, substrate: str | None = None) -> list[dict[str, Any]]:
        """Fast 0-MB-VRAM capability + trigger query router returning ranked active organs."""
        low = str(query or "").strip().lower()
        if not low:
            return []
        tokens = set(re.findall(r"[a-z0-9][a-z0-9_\-\+/]{1,28}", low))
        scores: dict[str, float] = {}
        matched_terms: dict[str, list[str]] = {}
        with self._lock:
            for tr, orgs in self.trigger_index.items():
                hit = (tr in low) if (" " in tr or "-" in tr) else (tr in tokens or tr in low)
                if not hit:
                    continue
                wt = 1.6 if (" " in tr or len(tr) >= 7) else 1.0
                for nm in orgs:
                    m = self.manifests.get(nm)
                    if m is None or m.status != "active":
                        continue
                    if substrate and m.substrate != substrate:
                        continue
                    scores[nm] = scores.get(nm, 0.0) + wt
                    matched_terms.setdefault(nm, []).append(tr)
            for cap, orgs in self.capability_index.items():
                cap_clean = cap.replace("_", " ")
                if cap_clean in low or cap in tokens:
                    for nm in orgs:
                        m = self.manifests.get(nm)
                        if m is None or m.status != "active":
                            continue
                        if substrate and m.substrate != substrate:
                            continue
                        scores[nm] = scores.get(nm, 0.0) + 1.2
                        matched_terms.setdefault(nm, []).append(f"cap:{cap}")

            ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[: max(1, int(top_k))]
            return [
                {
                    "organ": nm,
                    "id": self.manifests[nm].id,
                    "score": round(sc, 3),
                    "substrate": self.manifests[nm].substrate,
                    "access_tier": self.manifests[nm].access_tier,
                    "matched": sorted(set(matched_terms.get(nm, [])))[:6],
                }
                for nm, sc in ranked
            ]

    def dispatch_registered(self, organ_name: str, payload: str) -> dict[str, Any] | None:
        """
        Phase-2 Dual-Mode Dispatch hook: if a registered, active, bound organ exposes `.execute(payload)`
        and is dynamically loaded via the registry (no special-case wrapper needed), execute safely under
        its per-organ drain lock and record invocation telemetry. Returns None to let legacy wrappers run.
        """
        canon = self.resolve_name(organ_name)
        if not canon:
            return None
        with self._lock:
            m = self.manifests.get(canon)
            inst = self.instances.get(canon)
            olock = self._organ_locks.get(canon)
        if m is None or m.status != "active" or inst is None or not hasattr(inst, "execute"):
            return None
        t0 = time.perf_counter()
        ctx = olock if olock is not None else threading.RLock()
        with ctx:
            res = inst.execute(payload)
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        ok = isinstance(res, dict) and str(res.get("verifier_status", "")).upper() == "EXACT_VERIFIED"
        self.record_invocation(canon, elapsed_ms=dt_ms, ok=ok, status=str((res or {}).get("verifier_status", "UNKNOWN")))
        return res

    def reload_organ(self, organ_name: str, *, engine: Any = None, reimport_module: bool = True) -> dict[str, Any]:
        """
        Zero-Trust Safe Hot-Reload with drain lock and atomic rollback.
        Only reloads modules matching `^symbioteos\\.core\\.[A-Za-z0-9_]+$` whose JSON
        manifest passes schema, SHA-256, and acyclic dependency validation.
        """
        t0 = time.perf_counter()
        canon = self.resolve_name(organ_name) or str(organ_name or "").strip()
        with self._lock:
            old_manifest = self.manifests.get(canon)
            if old_manifest is None:
                return {"ok": False, "error": f"Unknown organ {organ_name!r}"}
            m_path = self.manifest_dir / old_manifest.source_file
            if not m_path.is_file():
                return {"ok": False, "error": f"Manifest file missing: {old_manifest.source_file}"}
            olock = self._organ_locks.setdefault(canon, threading.RLock())

        with olock:
            old_inst = self.instances.get(canon)
            try:
                raw = json.loads(m_path.read_text(encoding="utf-8"))
                new_m = OrganManifest.from_dict(raw, source_file=m_path.name, verify_digest=self.verify_digests)
                if new_m.organ != canon:
                    raise RegistryError(f"Manifest organ rename not allowed during hot-reload ({canon} -> {new_m.organ})")

                # Validate DAG acyclicity with candidate manifest before mutating state
                cand_graph = dict(self.dep_graph)
                cand_graph[canon] = list(new_m.requires)
                cycles = _find_cycles_dfs(cand_graph)
                if cycles:
                    raise RegistryError(f"Reload rejected: introduces dependency cycle {cycles}")

                mod = importlib.import_module(new_m.module_path)
                if reimport_module:
                    mod = importlib.reload(mod)
                cls_obj = getattr(mod, new_m.class_name, None)
                if cls_obj is None:
                    raise RegistryError(f"Class {new_m.class_name!r} not found in {new_m.module_path}")

                # Keep existing stateful instance if engine is provided and constructor needs runtime args;
                # safely re-bind class/instance only when zero-arg or media_dir constructor succeeds.
                rebound_instance = False
                if engine is not None and new_m.engine_attr:
                    existing_e = getattr(engine, new_m.engine_attr, None)
                    if existing_e is not None:
                        self.instances[canon] = existing_e
                        rebound_instance = True

                with self._lock:
                    self.manifests[canon] = new_m
                    self.dep_graph[canon] = list(new_m.requires)
                    self._rebuild_indexes()
                    self.reloads_total += 1
                    rec = {
                        "ok": True,
                        "organ": canon,
                        "version": new_m.version,
                        "module_path": new_m.module_path,
                        "class_name": new_m.class_name,
                        "manifest_sha256": new_m.manifest_sha256[:16],
                        "reimported": bool(reimport_module),
                        "rebound_instance": rebound_instance,
                        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                        "reloaded_at": round(time.time(), 2),
                    }
                    self.last_reload = rec
                    return rec
            except Exception as exc:
                # Atomic rollback preserves previous verified manifest & live instance
                with self._lock:
                    self.manifests[canon] = old_manifest
                    if old_inst is not None:
                        self.instances[canon] = old_inst
                return {
                    "ok": False,
                    "organ": canon,
                    "rolled_back": True,
                    "error": f"{type(exc).__name__}: {exc}",
                }

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            substrates: dict[str, int] = {}
            tiers: dict[str, int] = {}
            active_n = 0
            rows: list[dict[str, Any]] = []
            for nm in sorted(self.manifests.keys(), key=lambda k: self.manifests[k].id):
                m = self.manifests[nm]
                if m.status == "active":
                    active_n += 1
                substrates[m.substrate] = substrates.get(m.substrate, 0) + 1
                tiers[m.access_tier] = tiers.get(m.access_tier, 0) + 1
                st = self.stats.get(nm) or {}
                calls = int(st.get("calls", 0))
                rows.append({
                    "id": m.id,
                    "organ": m.organ,
                    "version": m.version,
                    "status": m.status,
                    "cluster": m.cluster,
                    "substrate": m.substrate,
                    "access_tier": m.access_tier,
                    "bound": nm in self.instances,
                    "calls": calls,
                    "avg_ms": round(float(st.get("total_ms", 0.0)) / calls, 2) if calls > 0 else 0.0,
                    "sha12": m.manifest_sha256[:12],
                })
            return {
                "ok": len(self.load_errors) == 0 and len(self.cycles_detected) == 0,
                "registry": "OrganRegistry_ZeroTrust_v84",
                "manifest_dir": str(self.manifest_dir),
                "total_manifests": len(self.manifests),
                "active_manifests": active_n,
                "bound_instances": len(self.instances),
                "readonly_reflex_count": len(self.readonly_reflex_organs()),
                "cycles_detected": list(self.cycles_detected),
                "load_errors": list(self.load_errors),
                "substrate_counts": substrates,
                "access_tier_counts": tiers,
                "reloads_total": self.reloads_total,
                "last_reload": dict(self.last_reload) if self.last_reload else None,
                "registry_sha256": self.registry_sha256,
                "gpu_vram_mb": 0.0,
                "organs": rows,
            }


# ---------------------------------------------------------------------------
# Canonical Built-In Manifest Spec Table (57 Active Zero-Trust Manifests)
# ---------------------------------------------------------------------------

CANONICAL_ORGAN_SPECS: tuple[dict[str, Any], ...] = (
    {"id": 16, "organ": "Organ16_PythonExec", "module_path": "symbioteos.core.ncpu_coprocessor", "class_name": "SandboxedPythonExecCoprocessor", "engine_attr": "org16", "cluster": "formal", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["python_sandbox", "symbolic_cas", "numerical_computation"], "description": "4-layer AST-audited Python CAS sandbox (SymPy, mpmath, SciPy, NumPy, Z3, 0 MB VRAM)."},
    {"id": 17, "organ": "Organ17_SAT_CSP", "module_path": "symbioteos.core.organ17_sat_csp", "class_name": "ExactConstraintSATCoprocessor", "engine_attr": "org17", "cluster": "formal", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["sat_csp_solver", "total_order_constraints", "unsat_detection"], "description": "Exact constraint satisfaction, ordering solver, and UNSAT contradiction prover."},
    {"id": 19, "organ": "Organ19_DirectedGraph", "module_path": "symbioteos.core.organ_genesis", "class_name": "ExactDirectedGraphCoprocessor", "engine_attr": "", "cluster": "formal", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["dijkstra_shortest_path", "directed_graph_routing", "graph_reachability"], "description": "Exact weighted directed graph Dijkstra shortest-path and reachability solver."},
    {"id": 20, "organ": "Organ20_SE3Kinematics", "module_path": "symbioteos.core.organ_genesis", "class_name": "ExactSE3KinematicsCoprocessor", "engine_attr": "", "cluster": "physics", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["se3_rigid_body", "kinematics_3d", "homogeneous_transforms"], "description": "Exact 3D SE(3) rigid-body kinematics and homogeneous coordinate transformation engine."},
    {"id": 61, "organ": "Organ61_DataBiasAudit", "module_path": "symbioteos.core.organ61_data_bias_auditor", "class_name": "Organ61DataBiasAuditor", "engine_attr": "organ61_auditor", "cluster": "forensics", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["benford_audit", "simpson_check", "dataset_forensics"], "description": "Dataset fraud, Benford digit-heaping, and Simpson paradox bias auditor."},
    {"id": 69, "organ": "Organ69_Imagine", "module_path": "symbioteos.core.organ69_imagine_studio", "class_name": "Organ69ImagineStudio", "engine_attr": "imagine_studio", "cluster": "creative", "access_tier": "stateful_local", "substrate": "gpu", "max_vram_mb": 22000, "capabilities": ["image_generation", "photonic_4k", "photonic_8k", "video_generation"], "description": "Photonic Apex 2K/4K/8K u+v sparse Vulkan visual studio (Osher-Rudin phase steepening + streaming strips)."},
    {"id": 70, "organ": "Organ70_SymbioteSight", "module_path": "symbioteos.core.organ70_symbiote_sight", "class_name": "Organ70SymbioteSight", "engine_attr": "organ70_sight", "cluster": "creative", "access_tier": "stateful_local", "substrate": "gpu", "max_vram_mb": 4000, "capabilities": ["visual_inspection", "limb_audit", "foveal_zoom"], "description": "Co-resident Qwen3-VL-4B pixel inspection and forensic visual audit organ."},
    {"id": 73, "organ": "Organ73_ChemLab", "module_path": "symbioteos.core.organ73_chemlab", "class_name": "Organ73ChemLab", "engine_attr": "organ73_chem", "cluster": "chem", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["chemistry_analysis", "isotope_mass_spec", "molecular_orbitals"], "description": "RDKit valence/QED/MMFF94, exact IUPAC isotope m/z, Eyring/WKB, and Extended-Huckel MO lab."},
    {"id": 74, "organ": "Organ74_BioEngine", "module_path": "symbioteos.core.organ74_bio_engine", "class_name": "Organ74BioEngine", "engine_attr": "organ74_bio", "cluster": "bio", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["dna_analysis", "crispr_design", "population_genetics", "grn_ode"], "description": "Biopython ORF/CRISPR/alignment, Hardy-Weinberg/F_ST, and Hill GRN dynamics lab."},
    {"id": 75, "organ": "Organ75_QuantumLab", "module_path": "symbioteos.core.organ75_quantum_lab", "class_name": "Organ75QuantumLab", "engine_attr": "organ75_quantum", "cluster": "quantum", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["quantum_circuits", "bell_chsh", "lindblad_decoherence", "schrodinger_1d"], "description": "QuTiP Bell/CHSH, Lindblad decoherence, transverse Ising, and 1D Schrodinger barrier lab."},
    {"id": 76, "organ": "Organ76_FormalCodePhysics", "module_path": "symbioteos.core.organ76_formal_code_physics", "class_name": "Organ76FormalCodePhysics", "engine_attr": "organ76_formal", "cluster": "formal", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["unit_verification", "apparatus_audit", "sindy_discovery"], "description": "Pint dimensional checks, Hypothesis/mutation checks, PySINDy, and apparatus auditing."},
    {"id": 77, "organ": "Organ77_CausalStrategy", "module_path": "symbioteos.core.organ77_causal_strategy", "class_name": "Organ77CausalStrategy", "engine_attr": "organ77_causal", "cluster": "formal", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["causal_inference", "simpson_adjustment", "bayesian_update", "convex_opt"], "description": "Pearl do-calculus/backdoor adjustment, Simpson paradox audit, Bayesian updating, and CVXPY."},
    {"id": 78, "organ": "Organ78_FalsificationIsomorphism", "module_path": "symbioteos.core.organ78_falsification_isomorphism", "class_name": "Organ78FalsificationIsomorphism", "engine_attr": "organ78_meta", "cluster": "discovery", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["falsification_check", "exclusion_memory", "ceiling_audit"], "description": "Physical impossibility ceilings, exclusion theorem ledger, and cross-domain bridges."},
    {"id": 79, "organ": "Organ79_MathAnalysis", "module_path": "symbioteos.core.organ79_math_analysis", "class_name": "Organ79MathAnalysis", "engine_attr": "organ79_math", "cluster": "formal", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["symbolic_calculus", "linear_algebra", "series_expansion"], "description": "Exact SymPy calculus, series expansion, matrix determinant, and analytic identity lab."},
    {"id": 80, "organ": "Organ80_StatsLab", "module_path": "symbioteos.core.organ80_stats_lab", "class_name": "Organ80StatsLab", "engine_attr": "organ80_stats", "cluster": "formal", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["hypothesis_testing", "fdr_control", "bootstrap_ci"], "description": "Welch t-test, ANOVA, chi-square, Benjamini-Hochberg FDR, power analysis, and bootstrap lab."},
    {"id": 81, "organ": "Organ81_SacredGeometry", "module_path": "symbioteos.core.organ81_sacred_geometry", "class_name": "Organ81SacredGeometry", "engine_attr": "organ81_sacred", "cluster": "creative", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["polyhedra_geometry", "golden_ratio", "symmetry_groups"], "description": "Exact Platonic/Archimedean polyhedra, Fibonacci/golden ratio, and symmetry invariants."},
    {"id": 82, "organ": "Organ82_PhysicsLab", "module_path": "symbioteos.core.organ82_physics_lab", "class_name": "Organ82PhysicsLab", "engine_attr": "organ82_physics", "cluster": "physics", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["classical_mechanics", "electromagnetism", "thermodynamics", "relativity"], "description": "Lagrangian/Hamiltonian mechanics, Lorentz/Mathieu traps, Carnot bounds, and relativity lab."},
    {"id": 83, "organ": "Organ83_SignalsControl", "module_path": "symbioteos.core.organ83_signals_control", "class_name": "Organ83SignalsControl", "engine_attr": "organ83_signals", "cluster": "physics", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["spectral_fft", "control_stability", "nonlinear_chaos"], "description": "FFT power spectra, Bode/Kalman stability, and Lorenz Lyapunov chaos analysis."},
    {"id": 84, "organ": "Organ84_OpticsPhotonics", "module_path": "symbioteos.core.organ84_optics_photonics", "class_name": "Organ84OpticsPhotonics", "engine_attr": "organ84_optics", "cluster": "physics", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["cavity_stability", "gaussian_optics", "wien_blackbody"], "description": "ABCD Fabry-Perot optical cavity stability, Gaussian beam waist, FSR, and Wien blackbody lab."},
    {"id": 85, "organ": "Organ85_Astrophysics", "module_path": "symbioteos.core.organ85_astrophysics", "class_name": "Organ85Astrophysics", "engine_attr": "organ85_astro", "cluster": "physics", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["orbital_mechanics", "flrw_cosmology", "delta_v"], "description": "Hohmann transfers, Tsiolkovsky delta-v, and flat FLRW cosmological distance integrals."},
    {"id": 86, "organ": "Organ86_MaterialsLab", "module_path": "symbioteos.core.organ86_materials_lab", "class_name": "Organ86MaterialsLab", "engine_attr": "organ86_materials", "cluster": "materials", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["superconductivity_bcs", "band_structure", "mechanical_stress"], "description": "BCS/Migdal-Eliashberg Tc bounds, graphene Dirac tight-binding, and von Mises stress lab."},
    {"id": 87, "organ": "Organ87_VectorStudio", "module_path": "symbioteos.core.organ87_vector_studio", "class_name": "Organ87VectorStudio", "engine_attr": "organ87_vector", "cluster": "creative", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["svg_schematics", "scientific_plots", "phase_maps"], "description": "Deterministic SVG scientific schematics, phase maps, and labeled vector blueprints."},
    {"id": 88, "organ": "Organ88_NeuroLab", "module_path": "symbioteos.core.organ88_neuro_lab", "class_name": "Organ88NeuroLab", "engine_attr": "organ88_neuro", "cluster": "bio", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["hodgkin_huxley", "kuramoto_synchrony", "connectome_laplacian"], "description": "Hodgkin-Huxley spiking neurons, Nernst/GHK, STDP, Hopfield, and Kuramoto synchrony lab."},
    {"id": 89, "organ": "Organ89_InverseDesignLab", "module_path": "symbioteos.core.organ89_inverse_design", "class_name": "Organ89InverseDesignLab", "engine_attr": "organ89_inverse", "cluster": "physics", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["paul_trap_inversion", "cavity_inversion", "diosi_penrose_uhv"], "description": "Exact inverse parameter design for Paul traps, optical cavities, and cryogenic Diosi-Penrose UHV."},
    {"id": 90, "organ": "Organ90_NanoTechLab", "module_path": "symbioteos.core.organ90_nanotech_lab", "class_name": "Organ90NanoTechLab", "engine_attr": "organ90_nanotech", "cluster": "materials", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["swcnt_chirality", "quantum_dots", "casimir_hamaker"], "description": "SWCNT chirality & guest confinement, Brus quantum dots, Casimir/Hamaker, and nanopore lab."},
    {"id": 91, "organ": "Organ91_FrontierTechLab", "module_path": "symbioteos.core.organ91_frontier_tech", "class_name": "Organ91FrontierTechLab", "engine_attr": "organ91_frontier", "cluster": "materials", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["fusion_lawson", "surface_code_qec", "silicon_photonics"], "description": "Bosch-Hale D-T fusion Lawson triple product, surface-code QEC, microrings, and cortical BCI."},
    {"id": 92, "organ": "Organ92_ResearchTelemetryHub", "module_path": "symbioteos.core.organ92_research_telemetry", "class_name": "Organ92ResearchTelemetryHub", "engine_attr": "organ92_telemetry", "cluster": "bionet", "access_tier": "stateful_local", "substrate": "cpu", "capabilities": ["telemetry_ledger", "blind_spot_curriculum", "proposal_export"], "description": "Proposal-only verified research telemetry ledger and blind-spot curriculum tracker."},
    {"id": 93, "organ": "Organ93_FieldPDE", "module_path": "symbioteos.core.organ93_field_pde", "class_name": "Organ93FieldPDE", "engine_attr": "organ93_field_pde", "cluster": "physics", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["pde_2d_solver", "electrostatic_quadrupole", "thermal_diffusion"], "description": "Sparse 2D finite-difference PDE solver for waves, electrostatics, quantum dots, and heat."},
    {"id": 94, "organ": "Organ94_SymbolicDiscovery", "module_path": "symbioteos.core.organ94_symbolic_discovery", "class_name": "Organ94SymbolicDiscovery", "engine_attr": "organ94_discovery", "cluster": "discovery", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["buckingham_pi", "dimensional_analysis", "scaling_laws"], "description": "Buckingham-Pi dimensionless group derivation and sparse symbolic ODE law discovery."},
    {"id": 95, "organ": "Organ95_AutonomousDiscoveryLoop", "module_path": "symbioteos.core.organ95_autonomous_discovery", "class_name": "Organ95AutonomousDiscoveryLoop", "engine_attr": "organ95_autoloop", "cluster": "discovery", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["parameter_sweep", "survival_islands", "falsification_campaign"], "description": "Multi-candidate phase-space parameter sweep and survival-island discovery engine."},
    {"id": 96, "organ": "Organ96_SalienceSpillMemory", "module_path": "symbioteos.core.organ96_salience_spill_memory", "class_name": "Organ96SalienceSpillMemory", "engine_attr": "organ96_salience", "cluster": "forensics", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["config_flip_audit", "salience_anomaly", "bloom_spill"], "description": "Single-character config flip detector and salience boundary anomaly memory."},
    {"id": 97, "organ": "Organ97_ForensicPeerReviewer", "module_path": "symbioteos.core.organ97_forensic_auditor", "class_name": "Organ97ForensicPeerReviewer", "engine_attr": "organ97_forensic", "cluster": "forensics", "access_tier": "read_only", "substrate": "cpu", "requires": ["Organ73_ChemLab"], "capabilities": ["preprint_audit", "grim_granularity", "physics_forensics"], "description": "Hostile scientific preprint auditor unifying Organ 73 IUPAC mass, Wien, cavity, Paul, and GRIM checks."},
    {"id": 98, "organ": "Organ98_DivergentSynthesis", "module_path": "symbioteos.core.organ98_divergent_synthesis", "class_name": "Organ98DivergentSynthesis", "engine_attr": "organ98_creative", "cluster": "creative", "access_tier": "stateful_local", "substrate": "cpu", "capabilities": ["anti_cliche_prompt", "divergent_ideation", "prompt_translation"], "description": "MAP-Elites divergent creative synthesis and literal anti-pun scientific prompt translator."},
    {"id": 99, "organ": "Organ99_AcousticSynthLab", "module_path": "symbioteos.core.organ99_acoustic_synth", "class_name": "Organ99AcousticSynthLab", "engine_attr": "organ99_acoustic", "cluster": "creative", "access_tier": "stateful_local", "substrate": "cpu", "capabilities": ["wav_synthesis", "scientific_sonification", "chirp_audio"], "description": "Deterministic PCM WAV waveform synthesizer and physical signal sonification lab."},
    {"id": 100, "organ": "Organ100_SpatialCADLab", "module_path": "symbioteos.core.organ100_spatial_cad", "class_name": "Organ100SpatialCADLab", "engine_attr": "organ100_cad", "cluster": "creative", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["parametric_cad", "stl_export", "manifold_euler_chi"], "description": "Parametric watertight 3D printable STL/OBJ mesh generator with verified Euler characteristic."},
    {"id": 101, "organ": "Organ101_AnalogicalIsomorphism", "module_path": "symbioteos.core.organ101_analogical_isomorphism", "class_name": "Organ101AnalogicalIsomorphism", "engine_attr": "organ101_analogy", "cluster": "discovery", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["structural_analogy", "cross_domain_transfer", "breakdown_boundaries"], "description": "Cross-domain mathematical isomorphism mapping with explicit physical breakdown limits."},
    {"id": 102, "organ": "Organ102_FormalProofKernel", "module_path": "symbioteos.core.organ102_formal_proof_kernel", "class_name": "Organ102FormalProofKernel", "engine_attr": "organ102_formal", "cluster": "formal", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["z3_smt_proof", "security_invariants", "modular_proofs"], "description": "Z3 SMT theorem prover for 10 sleep invariants, cavity/Paul/Eigen laws, and SHA-256 certificates."},
    {"id": 103, "organ": "Organ103_BioNetwork", "module_path": "symbioteos.core.organ103_bio_network", "class_name": "Organ103BioAutonomicNetwork", "engine_attr": "organ103_bionet", "cluster": "bionet", "access_tier": "stateful_local", "substrate": "hybrid", "capabilities": ["receptor_binding", "parallel_reflexes", "hodge_arbitration"], "description": "36-receptor Hill-kinetics Bio-Net, parallel CPU reflexes, and Hodge-Helmholtz conflict arbitration."},
    {"id": 104, "organ": "Organ104_CyberneticControlSpine", "module_path": "symbioteos.core.organ104_cybernetic_spine", "class_name": "Organ104CyberneticControlSpine", "engine_attr": "organ104_cybernetic", "cluster": "bionet", "access_tier": "read_only", "substrate": "cpu", "optional": ["Organ102_FormalProofKernel"], "capabilities": ["conformal_risk_pid", "blind_spot_shield", "three_factor_neuromodulation"], "description": "Closed-loop Conformal Risk PID, 3-factor human neuromodulation, and blind-spot immune shield."},
    {"id": 105, "organ": "Organ105_MotifCrystallizer", "module_path": "symbioteos.core.organ105_motif_crystallizer", "class_name": "Organ105ProceduralMotifCrystallizer", "engine_attr": "organ105_motifs", "cluster": "bionet", "access_tier": "read_only", "substrate": "cpu", "optional": ["Organ103_BioNetwork"], "capabilities": ["motif_mining", "triadic_circuits", "procedural_crystallization"], "description": "Replay-verified SHA-256 read-only triadic organ circuit miner and crystallizer."},
    {"id": 106, "organ": "Organ106_GenomicsRNALab", "module_path": "symbioteos.core.organ106_genomics_rna_lab", "class_name": "Organ106GenomicsRNALab", "engine_attr": "organ106_genomics", "cluster": "bio", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["rna_zuker_mfe", "mccaskill_partition", "sheaf_rigidity", "crispr_offtarget"], "description": "Zuker-Turner MFE RNA folding, McCaskill partition function, Persistent Sheaf rigidity, and Grantham/CRISPR audit."},
    {"id": 107, "organ": "Organ107_LivingOrganismLab", "module_path": "symbioteos.core.organ107_organism_systems_lab", "class_name": "Organ107LivingOrganismLab", "engine_attr": "organ107_organism", "cluster": "bio", "access_tier": "read_only", "substrate": "cpu", "optional": ["Organ102_FormalProofKernel"], "capabilities": ["gillespie_ssa", "turing_morphogenesis", "eigen_error_threshold", "price_equation"], "description": "Gillespie SSA stochastic gene circuits, Gray-Scott Turing PDE, Eigen threshold, Moran/Price, and Kleiber scaling."},
    {"id": 108, "organ": "Organ108_InfoGameTopologyLab", "module_path": "symbioteos.core.organ108_info_game_topology_lab", "class_name": "Organ108InfoGameTopologyLab", "engine_attr": "organ108_infogame", "cluster": "math", "access_tier": "read_only", "substrate": "cpu", "capabilities": ["blahut_arimoto", "nash_equilibrium", "shapley_value", "simplicial_hodge", "self_topology_audit"], "description": "Blahut-Arimoto capacity, exact Nash/Shapley game theory, Simplicial Hodge decomposition, and Symbiote self-topology audit."},
    {"id": 109, "organ": "Organ109_GaugeHolonomyProbe", "module_path": "symbioteos.core.organ109_gauge_holonomy", "class_name": "Organ109GaugeHolonomyProbe", "engine_attr": "organ109_holonomy", "cluster": "formal", "access_tier": "read_only", "substrate": "cpu", "optional": ["Organ102_FormalProofKernel", "Organ108_InfoGameTopologyLab"], "capabilities": ["inverse_bijection_holonomy", "tri_species_parallel_transport", "hopfield_ninio_stages", "band_gated_actuation", "holonomy_sleep_bundle"], "description": "Black-box inverse-bijection holonomy, tri-species SO(64) parallel transport curl, Hopfield-Ninio stage allocation, and open sleep bundle export."},
    {"id": 110, "organ": "Organ110_SiliconCircuitsEELab", "module_path": "symbioteos.core.organ110_silicon_circuits_ee_lab", "class_name": "Organ110SiliconCircuitsEELab", "engine_attr": "organ110_silicon", "cluster": "physics", "access_tier": "read_only", "substrate": "cpu", "optional": ["Organ82_PhysicsLab", "Organ83_SignalsControl", "Organ102_FormalProofKernel"], "capabilities": ["dc_nodal", "rlc_ac", "mosfet_cmos", "roofline_silicon", "comms_adc"], "description": "Exact DC MNA circuits, AC RLC resonance, MOSFET/CMOS power and thermals, silicon Roofline/AMAT/Amdahl, Shannon-Hartley and ADC SQNR."},
    {"id": 111, "organ": "Organ111_ClinicalPhysiologyNeuroLab", "module_path": "symbioteos.core.organ111_clinical_physiology_neuro_lab", "class_name": "Organ111ClinicalPhysiologyNeuroLab", "engine_attr": "organ111_clinical_neuro", "cluster": "bio", "access_tier": "read_only", "substrate": "cpu", "optional": ["Organ74_BioEngine", "Organ88_NeuroLab", "Organ106_GenomicsRNALab", "Organ107_LivingOrganismLab"], "capabilities": ["pk_pd", "abg_cardiopulm", "bayes_epi", "neuro_biophysics"], "description": "Educational systems physiology, pharmacokinetics/PD, arterial blood gas, diagnostic Bayes/SEIR, and GHK/Cable-Theory/LIF/STDP neuro biophysics."},
    {"id": 112, "organ": "Organ112_ControlRoboticsAeroLab", "module_path": "symbioteos.core.organ112_control_robotics_aero_lab", "class_name": "Organ112ControlRoboticsAeroLab", "engine_attr": "organ112_control_aero", "cluster": "physics", "access_tier": "read_only", "substrate": "cpu", "optional": ["Organ82_PhysicsLab", "Organ83_SignalsControl", "Organ85_Astrophysics", "Organ102_FormalProofKernel"], "capabilities": ["lti_lqr_riccati", "kalman_filter", "kinematics_dh", "fluids_aero", "orbital_rocket"], "description": "Exact LTI/PID/LQR CARE Riccati stability, Joseph PSD Kalman filtering, N-DOF DH FK/IK kinematics, Reynolds/Mach aerodynamics, and Tsiolkovsky/Hohmann orbital maneuvers."},
    {"id": 113, "organ": "Organ113_CryptoPQCSystemsLab", "module_path": "symbioteos.core.organ113_crypto_pqc_systems_lab", "class_name": "Organ113CryptoPQCSystemsLab", "engine_attr": "organ113_crypto_pqc", "cluster": "formal", "access_tier": "read_only", "substrate": "cpu", "optional": ["Organ16_PythonExec", "Organ75_QuantumLab", "Organ102_FormalProofKernel", "Organ108_InfoGameTopologyLab"], "capabilities": ["ecc_finite_field", "ml_kem_lattice", "quantum_complexity", "consensus_bft"], "description": "Exact prime-field ECC (secp256k1/P-256 ECDH & ECDSA), FIPS 203 ML-KEM Module-LWE Core-SVP security, Grover/Shor resource bounds, and PBFT/Raft quorum intersection verification."},
    {"id": 114, "organ": "Organ114_StructuralMechThermalLab", "module_path": "symbioteos.core.organ114_structural_mech_thermal_lab", "class_name": "Organ114StructuralMechThermalLab", "engine_attr": "organ114_structural_thermal", "cluster": "materials", "access_tier": "read_only", "substrate": "cpu", "optional": ["Organ82_PhysicsLab", "Organ86_MaterialsLab", "Organ93_FieldPDE", "Organ100_SpatialCADLab", "Organ102_FormalProofKernel"], "capabilities": ["beam_buckling", "mohr_von_mises", "heat_exchanger", "thermo_cycles"], "description": "Exact Euler-Bernoulli beams and Euler/Johnson buckling, 3D Cauchy stress/Mohr/von Mises safety factors, LMTD/NTU heat exchangers with Second-Law checks, and Carnot/Brayton/Otto cycles."},
    {"id": 115, "organ": "Organ115_QuantEconRiskMechanismLab", "module_path": "symbioteos.core.organ115_quant_econ_risk_mechanism_lab", "class_name": "Organ115QuantEconRiskMechanismLab", "engine_attr": "organ115_quant_econ", "cluster": "formal", "access_tier": "read_only", "substrate": "cpu", "optional": ["Organ77_CausalStrategy", "Organ80_StatsLab", "Organ108_InfoGameTopologyLab", "Organ102_FormalProofKernel"], "capabilities": ["black_scholes_greeks", "kelly_growth", "vcg_mechanism", "markowitz_cvar"], "description": "Educational quantitative modeling: exact Black-Scholes/Greeks/IV, Kelly optimal log-growth, VCG auction DSIC truthfulness verification, and Markowitz/CVaR coherent risk optimization."},
    {"id": 116, "organ": "Organ116_StructuralProteomicsFoldLab", "module_path": "symbioteos.core.organ116_structural_proteomics_fold_lab", "class_name": "Organ116StructuralProteomicsFoldLab", "engine_attr": "organ116_proteomics", "cluster": "bio", "access_tier": "read_only", "substrate": "cpu", "optional": ["Organ74_BioEngine", "Organ106_GenomicsRNALab", "Organ108_InfoGameTopologyLab", "Organ109_GaugeHolonomyProbe", "Organ73_ChemLab"], "capabilities": ["geometry_audit", "align_structures", "holonomy_hinges", "pocket_topology", "foldseek_status", "foldseek_search"], "description": "Pure-MIT 3D structural proteomics (Kabsch RMSD, TM-score, LDDT, Ramachandran/steric audit, SO(3) hinge holonomy, Simplicial pocket beta_1) plus optional dormant-until-configured external Foldseek DB bridge."},
    {"id": 117, "organ": "Organ117_PhaseGaugeLatticeLab", "module_path": "symbioteos.core.organ117_phase_gauge_lattice_lab", "class_name": "Organ117PhaseGaugeLatticeLab", "engine_attr": "organ117_phase_lattice", "cluster": "formal", "access_tier": "read_only", "substrate": "cpu", "optional": ["Organ102_FormalProofKernel", "Organ108_InfoGameTopologyLab", "Organ109_GaugeHolonomyProbe", "Organ110_SiliconCircuitsEELab", "Organ16_PythonExec"], "capabilities": ["pre_rope_gauge_audit", "lattice_codec_bench", "kv_vram_horizon_planner", "memory_index_audit"], "description": "Pure-NumPy U(1) Pre-RoPE gauge framing (Full & Partial RoPE), VQ4D/D4/E8 Gosset spherical lattice benchmarks, physical 4K-1M KV VRAM horizon planning, and SymbioteOS living memory carrier-cone audits."},
    {"id": 118, "organ": "Organ118_RecursiveAgentOrchestrator", "module_path": "symbioteos.core.recursive_agent_engine", "class_name": "Organ118RecursiveAgentOrchestrator", "engine_attr": "organ118_recursive_agents", "cluster": "bionet", "access_tier": "read_only", "substrate": "cpu", "optional": ["Organ102_FormalProofKernel", "Organ103_BioNetwork", "Organ97_ForensicPeerReviewer", "Organ117_PhaseGaugeLatticeLab"], "capabilities": ["plan", "agent_card", "run_recursive", "public_trace"], "description": "Google ADK/A2A bounded recursive multi-agent orchestrator with LATS counterfactual backtracking, versioned SHA-256 artifacts, HostileCriticAgent Maker-Checker, and sanitized Public Traces."},
    {"id": 119, "organ": "Organ119_NumberTheoryDiophantineLab", "module_path": "symbioteos.core.organ119_number_theory_diophantine_lab", "class_name": "Organ119NumberTheoryDiophantineLab", "engine_attr": "organ119_number_theory", "cluster": "math", "access_tier": "read_only", "substrate": "cpu", "optional": ["Organ102_FormalProofKernel", "Organ16_PythonExec", "Organ113_CryptoPQCSystemsLab"], "capabilities": ["erdos_straus_sieve_and_primes", "counterexample_hunter", "quadratic_reciprocity_and_pell", "collatz_parity_audit"], "description": "Pure-CPU arbitrary-precision number theory & Diophantine lab: Erdos-Straus mod-24/840 sieve and exact prime enumerator, automated divisibility counterexample hunter, Pell continued fractions, quadratic reciprocity, and Collatz parity audits."},
    {"id": 120, "organ": "Organ120_SystemsKernelConcurrencyLab", "module_path": "symbioteos.core.organ120_systems_kernel_concurrency_lab", "class_name": "Organ120SystemsKernelConcurrencyLab", "engine_attr": "organ120_systems_kernel", "cluster": "formal", "access_tier": "read_only", "substrate": "cpu", "optional": ["Organ102_FormalProofKernel", "Organ110_SiliconCircuitsEELab", "Organ117_PhaseGaugeLatticeLab"], "capabilities": ["tensor_view_bounds_audit", "lock_deadlock_check", "weak_memory_litmus_audit", "floating_point_precision_audit"], "description": "Pure-CPU low-level systems & GPU kernel verifier: N-D strided tensor view bounds checker, lock-order wait-for deadlock detector, SC/TSO/ARM/Vulkan weak-memory litmus analyzer, and IEEE-754 ULP/Kahan precision auditor."},
    {"id": 121, "organ": "Organ121_CausalExperimentStatsEngine", "module_path": "symbioteos.core.organ121_causal_experiment_stats_engine", "class_name": "Organ121CausalExperimentStatsEngine", "engine_attr": "organ121_causal_stats", "cluster": "math", "access_tier": "read_only", "substrate": "cpu", "optional": ["Organ80_StatsLab", "Organ77_CausalStrategy", "Organ61_DataBiasAudit", "Organ102_FormalProofKernel"], "capabilities": ["paired_hypothesis_audit", "multiple_testing_fdr", "power_sample_size", "leakage_contamination_audit"], "description": "Pure-CPU publishable-grade statistical rigor engine: exact paired McNemar/bootstrap CIs, Benjamini-Hochberg FDR and Holm-Bonferroni FWER, statistical power/sample-size calculator, and n-gram train/test leakage auditor."},
    {"id": 122, "organ": "Organ122_EnergyGridClimatePhysicsLab", "module_path": "symbioteos.core.organ122_energy_grid_climate_physics_lab", "class_name": "Organ122EnergyGridClimatePhysicsLab", "engine_attr": "organ122_energy_climate", "cluster": "physics", "access_tier": "read_only", "substrate": "cpu", "optional": ["Organ102_FormalProofKernel", "Organ114_StructuralMechThermalLab", "Organ82_PhysicsLab"], "capabilities": ["power_flow_grid_audit", "betz_renewable_limit", "storage_dispatch_lcoe", "radiative_climate_balance"], "description": "Pure-CPU energy grid & earth-system physics lab: 3-bus DC power flow & N-1 outage contingency, Betz actuator-disk & Shockley-Queisser limits, battery LCOS/RTE optimization, and Stefan-Boltzmann/CO2 radiative climate balance."},
)


def generate_canonical_manifests(manifest_dir: Path | str | None = None, *, overwrite: bool = True) -> list[Path]:
    """Generate and SHA-256-seal all canonical per-organ JSON manifests cleanly."""
    from symbioteos.core.organ103_bio_network import ORGAN_RECEPTOR_PROFILES

    out_dir = Path(manifest_dir) if manifest_dir is not None else DEFAULT_MANIFEST_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    trigs_by_organ = {
        str(p["organ"]): list(p.get("triggers") or [])
        for p in ORGAN_RECEPTOR_PROFILES
    }
    written: list[Path] = []
    for spec in CANONICAL_ORGAN_SPECS:
        organ_nm = str(spec["organ"])
        oid = int(spec["id"])
        triggers = trigs_by_organ.get(organ_nm) or list(spec.get("capabilities") or [])
        body = {
            "id": oid,
            "organ": organ_nm,
            "version": "84.0.0",
            "status": "active",
            "description": str(spec["description"]),
            "cluster": str(spec["cluster"]),
            "module_path": str(spec["module_path"]),
            "class_name": str(spec["class_name"]),
            "engine_attr": str(spec["engine_attr"]),
            "access_tier": str(spec["access_tier"]),
            "substrate": str(spec["substrate"]),
            "max_vram_mb": int(spec.get("max_vram_mb", 0)),
            "requires": list(spec.get("requires") or []),
            "optional": list(spec.get("optional") or []),
            "capabilities": list(spec.get("capabilities") or []),
            "triggers": list(triggers),
            "sheaf_participation": True,
        }
        body["manifest_sha256"] = compute_manifest_digest(body)
        # Validate immediately before writing
        OrganManifest.from_dict(body, source_file=f"O{oid:03d}_{organ_nm}.json", verify_digest=True)
        fname = out_dir / f"O{oid:03d}_{organ_nm}.json"
        if overwrite or not fname.exists():
            fname.write_text(json.dumps(body, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        written.append(fname)
    return written
