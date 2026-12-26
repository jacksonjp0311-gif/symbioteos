"""
SymbioteOS v71.0 Scientific Command Dashboard State & Custom Function Store (`scidash_prefs.py`).
Strictly CPU / stdlib-only (`0.0 MB` extra GPU VRAM), zero `cortex_lab` imports, zero `eval`.
Persists:
  - Last active stage mode (`3d_on` vs `3d_off` Scientific Command Dashboard)
  - Independent split ratios (`47%` default for 3D-On, `65%` default for 3D-Off)
  - Right-pane visual/thinking routing preferences & adaptive auto-focus toggles
  - Bounded adaptive cognitive runtime controls (thought budget override, MTI sensitivity, sheaf actuation)
  - Strictly schema-validated programmable custom scientific function buttons (Prompt Macro, Direct API Probe, Chain)
"""
from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path
from typing import Any

ALLOWED_API_PROBE_ENDPOINTS: tuple[str, ...] = (
    "/api/organ102/prove",
    "/api/bionet",
    "/api/bionet/probe",
    "/api/cybernetic",
    "/api/cybernetic/verify_bounds",
    "/api/motifs",
    "/api/motifs/crystallize",
    "/api/organ64/calibrate_canaries",
    "/api/security/fortress",
    "/api/titans/recall",
    "/api/cortex/sleep_gate",
    "/api/research/telemetry",
    "/api/pulse",
    "/api/vasi/scorecard",
    "/api/vision/status",
)

ALLOWED_CATEGORIES: tuple[str, ...] = ("Math", "Security", "Vision", "System", "Science", "Custom")
ALLOWED_KINDS: tuple[str, ...] = ("prompt_macro", "api_probe", "chain")
ALLOWED_MODES: tuple[str, ...] = ("auto", "fast", "deep")
ALLOWED_MTI_SENSITIVITY: tuple[str, ...] = ("conservative", "balanced", "aggressive")
ALLOWED_RIGHT_LAYOUTS: tuple[str, ...] = ("split", "visuals", "mamba", "functions", "control")

_UNSAFE_HTML_RE = re.compile(r"<\s*script\b|javascript\s*:|on\w+\s*=", re.IGNORECASE)
_COLOR_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
_SAFE_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{2,48}$")

BUILTIN_CUSTOM_FUNCTIONS: list[dict[str, Any]] = [
    {
        "id": "fn_z3_sleep_gate",
        "title": "Z3 Prove 10-Gate",
        "category": "Security",
        "color": "#10b981",
        "kind": "api_probe",
        "mode": "fast",
        "api_endpoint": "/api/organ102/prove",
        "api_method": "POST",
        "api_payload": {"action": "prove_security_invariant"},
        "description": "Formally prove all 10 zero-trust sleep invariants & Human Sovereignty Lock UNSAT via Z3 SMT.",
        "builtin": True,
    },
    {
        "id": "fn_z3_cavity",
        "title": "Z3 Cavity Law",
        "category": "Math",
        "color": "#38bdf8",
        "kind": "api_probe",
        "mode": "fast",
        "api_endpoint": "/api/organ102/prove",
        "api_method": "POST",
        "api_payload": {"action": "prove_physics_domain", "preset": "optical_cavity_stability"},
        "description": "Prove symmetric optical cavity paraxial stability (0 <= L <= 2R => 0 <= g1*g2 <= 1).",
        "builtin": True,
    },
    {
        "id": "fn_z3_paul_trap",
        "title": "Z3 Paul Neutral",
        "category": "Science",
        "color": "#60a5fa",
        "kind": "api_probe",
        "mode": "fast",
        "api_endpoint": "/api/organ102/prove",
        "api_method": "POST",
        "api_payload": {"action": "prove_physics_domain", "preset": "paul_trap_neutral"},
        "description": "Formally prove neutral molecules (z=0) have zero Mathieu confinement (q=0) for all V.",
        "builtin": True,
    },
    {
        "id": "fn_fortress_canary",
        "title": "Fortress Canary",
        "category": "Security",
        "color": "#f59e0b",
        "kind": "api_probe",
        "mode": "fast",
        "api_endpoint": "/api/security/fortress",
        "api_method": "GET",
        "api_payload": {},
        "description": "Run live 4/4 adversarial prompt-injection, sleep-poison, and tool-spoof canary probes.",
        "builtin": True,
    },
    {
        "id": "fn_z3_pythagorean",
        "title": "Z3 Pythagorean",
        "category": "Security",
        "color": "#14b8a6",
        "kind": "api_probe",
        "mode": "fast",
        "api_endpoint": "/api/organ102/prove",
        "api_method": "POST",
        "api_payload": {"action": "prove_pythagorean_coherence"},
        "description": "Formally prove orthogonal multi-night sleep obeys Pythagorean kappa_T <= 2.2 via Z3 SMT.",
        "builtin": True,
    },
    {
        "id": "fn_cybernetic_spine",
        "title": "Cybernetic PID",
        "category": "System",
        "color": "#38bdf8",
        "kind": "api_probe",
        "mode": "fast",
        "api_endpoint": "/api/cybernetic",
        "api_method": "GET",
        "api_payload": {},
        "description": "Inspect Organ 104 Closed-Loop Conformal Risk PID K_d(d), competitive organ reliability gains, Blind-Spot Mastery Graduation, TTFV, and 3-factor neuromodulation.",
        "builtin": True,
    },
    {
        "id": "fn_motif_circuits",
        "title": "Motif Circuits",
        "category": "System",
        "color": "#fbbf24",
        "kind": "api_probe",
        "mode": "fast",
        "api_endpoint": "/api/motifs",
        "api_method": "GET",
        "api_payload": {},
        "description": "Inspect Organ 105 crystallized read-only triadic circuits mined from Organ 103 W_syn and sealed into Organ 56.",
        "builtin": True,
    },
    {
        "id": "fn_bionet_scan",
        "title": "Bio-Net Matrix",
        "category": "System",
        "color": "#00ff9d",
        "kind": "api_probe",
        "mode": "fast",
        "api_endpoint": "/api/bionet",
        "api_method": "GET",
        "api_payload": {},
        "description": "Inspect Organ 103 Bio-Autonomic receptor bank, Quorum Ignition state, reflex arcs, and Hebbian synergy weights W_syn.",
        "builtin": True,
    },
    {
        "id": "fn_sleep_ledger",
        "title": "10-Gate Ledger",
        "category": "System",
        "color": "#a78bfa",
        "kind": "api_probe",
        "mode": "fast",
        "api_endpoint": "/api/cortex/sleep_gate",
        "api_method": "GET",
        "api_payload": {},
        "description": "Inspect CORTEX 10-gate sleep candidate receipts, Pythagorean kappa_T, and Human Sovereignty Lock.",
        "builtin": True,
    },
    {
        "id": "fn_mamba_xray",
        "title": "48L Mamba X-Ray",
        "category": "Science",
        "color": "#00f5c4",
        "kind": "prompt_macro",
        "mode": "auto",
        "prompt_template": "Invoke Organ50_CortexXRay right now to run a live 48-layer Mamba SVD spectral scan and Qwen4 thin-shell MRI, reporting exact PR vs Marchenko-Pastur tightness and peak curvature layer.",
        "description": "Trigger live 48-layer Mamba-370M SVD scan + thin-shell MRI.",
        "builtin": True,
    },
    {
        "id": "fn_cymatics_plate",
        "title": "Cymatics Plate",
        "category": "Vision",
        "color": "#ec4899",
        "kind": "prompt_macro",
        "mode": "fast",
        "prompt_template": "Invoke Organ51_Cymatics right now to compute my live Helmholtz-Bessel Chladni standing-wave resonance field and render the 24-bit cymatic plate.",
        "description": "Render live Bessel-Chladni standing-wave eigenmode PNG straight to the Visual Stage.",
        "builtin": True,
    },
    {
        "id": "fn_redteam_audit",
        "title": "Forensic Audit",
        "category": "Security",
        "color": "#fb7185",
        "kind": "prompt_macro",
        "mode": "deep",
        "prompt_template": "Run Organ97_ForensicAuditor and Organ102_FormalProofKernel on the following claim or text, exposing every physical, dimensional, isotope, statistical, or citation flaw with exact inverse fixes:\n{{input}}",
        "description": "Run hostile physics, math, and citation peer review on composer text.",
        "builtin": True,
    },
]


def default_scidash_prefs() -> dict[str, Any]:
    return {
        "schema_version": 1,
        "stage_mode": "3d_on",
        "split_pct_3d_on": 47.0,
        "split_pct_3d_off": 65.0,
        "dock_media_right": True,
        "dock_thinking_right": True,
        "adaptive_auto_focus": True,
        "right_layout": "split",
        "right_split_pct": 52.0,
        "controls": {
            "max_thought_budget_override": 0,
            "mti_sensitivity": "balanced",
            "adaptive_calm": True,
            "sheaf_actuation": True,
        },
        "custom_functions": [],
        "updated_utc": "",
    }


def _check_safe_text(val: str, field_name: str, max_len: int) -> str:
    s = str(val or "").strip()
    if len(s) > max_len:
        raise ValueError(f"{field_name} exceeds max length {max_len}")
    if _UNSAFE_HTML_RE.search(s):
        raise ValueError(f"{field_name} contains disallowed script or event-handler markup")
    return s


def validate_custom_function(fn: dict[str, Any], idx: int = 0) -> dict[str, Any]:
    if not isinstance(fn, dict):
        raise ValueError("Custom function entry must be a JSON object")
    fid = str(fn.get("id") or f"ufn_{idx}_{int(time.time())}").strip()
    if not _SAFE_ID_RE.fullmatch(fid):
        raise ValueError(f"Invalid function id: {fid!r}")
    title = _check_safe_text(fn.get("title") or "", "title", 64)
    if not title:
        raise ValueError("Custom function title is required")
    cat = str(fn.get("category") or "Custom").strip()
    if cat not in ALLOWED_CATEGORIES:
        cat = "Custom"
    color = str(fn.get("color") or "#38bdf8").strip()
    if not _COLOR_HEX_RE.fullmatch(color):
        color = "#38bdf8"
    kind = str(fn.get("kind") or "prompt_macro").strip().lower()
    if kind not in ALLOWED_KINDS:
        raise ValueError(f"Unsupported function kind: {kind!r}")
    mode = str(fn.get("mode") or "auto").strip().lower()
    if mode not in ALLOWED_MODES:
        mode = "auto"
    desc = _check_safe_text(fn.get("description") or "", "description", 200)

    out: dict[str, Any] = {
        "id": fid,
        "title": title,
        "category": cat,
        "color": color,
        "kind": kind,
        "mode": mode,
        "description": desc,
        "builtin": False,
    }
    if kind == "prompt_macro":
        tpl = _check_safe_text(fn.get("prompt_template") or "", "prompt_template", 2000)
        if not tpl:
            raise ValueError("prompt_macro requires non-empty prompt_template")
        out["prompt_template"] = tpl
    elif kind == "api_probe":
        ep = str(fn.get("api_endpoint") or "").strip()
        if ep not in ALLOWED_API_PROBE_ENDPOINTS:
            raise ValueError(f"Disallowed api_endpoint: {ep!r}")
        method = str(fn.get("api_method") or "GET").strip().upper()
        if method not in ("GET", "POST"):
            method = "GET"
        payload = fn.get("api_payload") or {}
        if not isinstance(payload, dict):
            raise ValueError("api_payload must be a JSON object")
        raw_p = json.dumps(payload)
        if len(raw_p) > 2048 or _UNSAFE_HTML_RE.search(raw_p):
            raise ValueError("api_payload invalid or exceeds 2048 bytes")
        out["api_endpoint"] = ep
        out["api_method"] = method
        out["api_payload"] = payload
    else:
        steps = fn.get("chain_steps") or []
        if not isinstance(steps, list) or not (1 <= len(steps) <= 4):
            raise ValueError("chain requires 1 to 4 steps")
        clean_steps = []
        for st in steps:
            if not isinstance(st, dict):
                raise ValueError("chain step must be an object")
            st_kind = str(st.get("kind") or "api_probe").strip().lower()
            if st_kind == "api_probe":
                ep = str(st.get("api_endpoint") or "").strip()
                if ep not in ALLOWED_API_PROBE_ENDPOINTS:
                    raise ValueError(f"Disallowed chain api_endpoint: {ep!r}")
                method = str(st.get("api_method") or "GET").strip().upper()
                if method not in ("GET", "POST"):
                    method = "GET"
                payload = st.get("api_payload") or {}
                if not isinstance(payload, dict) or len(json.dumps(payload)) > 2048:
                    raise ValueError("Invalid chain step api_payload")
                clean_steps.append({
                    "kind": "api_probe",
                    "api_endpoint": ep,
                    "api_method": method,
                    "api_payload": payload,
                })
            elif st_kind == "prompt_macro":
                tpl = _check_safe_text(st.get("prompt_template") or "", "chain prompt_template", 1500)
                if not tpl:
                    raise ValueError("chain prompt_macro requires prompt_template")
                clean_steps.append({"kind": "prompt_macro", "prompt_template": tpl})
            else:
                raise ValueError(f"Unsupported chain step kind: {st_kind!r}")
        out["chain_steps"] = clean_steps
    return out


def validate_scidash_controls(ctrl: dict[str, Any], base: dict[str, Any] | None = None) -> dict[str, Any]:
    cur = dict(base or default_scidash_prefs()["controls"])
    if not isinstance(ctrl, dict):
        raise ValueError("controls must be a JSON object")
    if "max_thought_budget_override" in ctrl:
        raw_b = int(ctrl["max_thought_budget_override"])
        if raw_b <= 0:
            cur["max_thought_budget_override"] = 0
        else:
            cur["max_thought_budget_override"] = max(128, min(2048, raw_b))
    if "mti_sensitivity" in ctrl:
        ms = str(ctrl["mti_sensitivity"] or "balanced").strip().lower()
        if ms not in ALLOWED_MTI_SENSITIVITY:
            raise ValueError(f"Invalid mti_sensitivity: {ms!r}")
        cur["mti_sensitivity"] = ms
    if "adaptive_calm" in ctrl:
        cur["adaptive_calm"] = bool(ctrl["adaptive_calm"])
    if "sheaf_actuation" in ctrl:
        cur["sheaf_actuation"] = bool(ctrl["sheaf_actuation"])
    return cur


class SciDashStateManager:
    """Thread-safe JSON persistence for SymbioteOS v71.0 Scientific Command Dashboard."""

    def __init__(self, memory_dir: Path | str):
        self._lock = threading.Lock()
        self.path = Path(memory_dir) / "scidash_prefs.json"
        self._state = default_scidash_prefs()
        self._load()

    def _load(self) -> None:
        if not self.path.is_file():
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8", errors="replace"))
            if isinstance(raw, dict):
                self._state = self._merge_validated(self._state, raw)
        except Exception:
            self._state = default_scidash_prefs()

    def _save_locked(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self._state, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    def _merge_validated(self, base: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
        out = json.loads(json.dumps(base))
        if "stage_mode" in patch:
            sm = str(patch["stage_mode"] or "3d_on").strip().lower()
            if sm not in ("3d_on", "3d_off"):
                raise ValueError(f"Invalid stage_mode: {sm!r}")
            out["stage_mode"] = sm
        if "split_pct_3d_on" in patch:
            out["split_pct_3d_on"] = round(max(35.0, min(70.0, float(patch["split_pct_3d_on"]))), 1)
        if "split_pct_3d_off" in patch:
            out["split_pct_3d_off"] = round(max(45.0, min(82.0, float(patch["split_pct_3d_off"]))), 1)
        if "right_split_pct" in patch:
            out["right_split_pct"] = round(max(25.0, min(75.0, float(patch["right_split_pct"]))), 1)
        for bk in ("dock_media_right", "dock_thinking_right", "adaptive_auto_focus"):
            if bk in patch:
                out[bk] = bool(patch[bk])
        if "right_layout" in patch:
            rl = str(patch["right_layout"] or "split").strip().lower()
            if rl not in ALLOWED_RIGHT_LAYOUTS:
                raise ValueError(f"Invalid right_layout: {rl!r}")
            out["right_layout"] = rl
        if "controls" in patch:
            out["controls"] = validate_scidash_controls(patch["controls"], out.get("controls"))
        if "custom_functions" in patch:
            fns = patch["custom_functions"]
            if not isinstance(fns, list) or len(fns) > 24:
                raise ValueError("custom_functions must be a list of at most 24 entries")
            out["custom_functions"] = [validate_custom_function(f, i) for i, f in enumerate(fns)]
        out["updated_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        return out

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            snap = json.loads(json.dumps(self._state))
        snap["builtin_functions"] = BUILTIN_CUSTOM_FUNCTIONS
        snap["allowed_api_endpoints"] = list(ALLOWED_API_PROBE_ENDPOINTS)
        snap["gpu_vram_mb_python"] = 0.0
        return snap

    def update_prefs(self, patch: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(patch, dict):
            raise ValueError("Payload must be a JSON object")
        with self._lock:
            self._state = self._merge_validated(self._state, patch)
            self._save_locked()
            snap = json.loads(json.dumps(self._state))
        snap["builtin_functions"] = BUILTIN_CUSTOM_FUNCTIONS
        snap["allowed_api_endpoints"] = list(ALLOWED_API_PROBE_ENDPOINTS)
        snap["gpu_vram_mb_python"] = 0.0
        return snap

    def update_controls(self, ctrl_patch: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self._state["controls"] = validate_scidash_controls(ctrl_patch, self._state.get("controls"))
            self._state["updated_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            self._save_locked()
            ctrl_out = dict(self._state["controls"])
        return {"ok": True, "controls": ctrl_out, "gpu_vram_mb_python": 0.0}

    def get_active_controls(self) -> dict[str, Any]:
        with self._lock:
            return dict(self._state.get("controls") or default_scidash_prefs()["controls"])
