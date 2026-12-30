"""
CORTEX NCPU-1.0: The Neural CPU + Algebraic Coprocessor Reference Architecture
==============================================================================
Formal, reproducible reference implementation for CORTEX Paper IX (v66.0.0).

Five hardware-analog subsystems unifying Papers I through IX:
  1. Frozen Neural CPU Host (`NeuralCPUSpec`)       : 0 base weight edits, 0.000000b chat KL
  2. Algebraic Coprocessor Bus (Organs 1 to 16)     : Frozen host-agnostic exact algebraic/VM cores
  3. Law 18 Memory Protection Unit (`Law18OODHypersphereMPU`):
       Two-stage discriminative softmax + synthetic-only centroid cosine hypersphere gate.
       Forces QUIET_HOST passthrough whenever a prompt falls outside known slot manifolds.
  4. Law 19 Deficit-Gated BIOS (`Law19DeficitGatedBIOS`):
       Host-adaptive mount controller that audits every candidate coprocessor against the
       frozen host and automatically unmounts any slot that does not strictly beat the host.
  5. Organ 16 (`SandboxedPythonExecCoprocessor`) & `SemanticTrajectoryLens`:
       - Organ 16 breaks out of closed algebraic families into open-ended arbitrary Python
         execution and closed-loop inverse synthesis (CRUXEval-O and CRUXEval-I).
       - `SemanticTrajectoryLens` performs layer-by-layer Glass-Box MRI and tests mid-layer
         suppressed-truth recovery on non-algebraic semantic tasks.
"""
from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
import tempfile
import textwrap
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
except ImportError:  # pragma: no cover - stdlib-only CI fallback
    torch = None
    nn = None
    F = None


# =============================================================================
# 1. NCPU-1.0 FORMAL ARCHITECTURE SPECIFICATION & INVARIANT CONTRACT
# =============================================================================

@dataclass(frozen=True)
class NeuralCPUSpec:
    """Formal specification for a Neural CPU + Algebraic Coprocessor system."""

    spec_version: str = "NCPU-1.0"
    host_name: str = ""
    host_params_millions: float = 0.0
    host_hidden_dim: int = 0
    num_coprocessor_slots: int = 16
    law18_ood_mpu_enabled: bool = True
    law19_deficit_bios_enabled: bool = True
    base_weight_mutation_l2: float = 0.0
    max_quiet_chat_kl_bits: float = 0.0

    def verify_invariants(self) -> dict[str, bool]:
        return {
            "zero_base_weight_mutation": self.base_weight_mutation_l2 == 0.0,
            "zero_collateral_chat_kl": self.max_quiet_chat_kl_bits <= 1e-6,
            "law18_ood_mpu_enabled": bool(self.law18_ood_mpu_enabled),
            "law19_deficit_bios_enabled": bool(self.law19_deficit_bios_enabled),
        }


# =============================================================================
# 2. LAW 18 MEMORY PROTECTION UNIT (TWO-STAGE OOD HYPERSPHERE GATE)
# =============================================================================

if nn is not None:

    class Law18OODHypersphereMPU(nn.Module):
        """
        Law 18 Memory Protection Unit (MPU) for blind zero-mode coprocessor routing.

        Stage 1 (Discriminative Proposal):
            P(s | h_last) = softmax(W_2 * GELU(W_1 * LayerNorm(h_last)))
            Candidate slot s* = argmax_s P(s | h_last), confidence p* = P(s* | h_last).

        Stage 2 (Generative Hypersphere Verification, strictly synthetic centroids):
            During synthetic training alone (0 external benchmark examples), each active
            coprocessor slot s in {1..K-1} fits an L2-normalized centroid mu_s and an
            empirical lower-quantile cosine radius tau_s (minus optional slack margin).
            At inference, slot s* is allowed to fire if and only if:
                (s* != 0) AND (p* >= min_prob) AND (cos(h_last, mu_s*) >= tau_s*)
                AND (mounted_mask[s*] == True from Law 19 BIOS).
            Otherwise the MPU forces slot 0 (QUIET_HOST) with exact 0.000000 bits KL.
        """

        def __init__(
            self,
            d_in: int,
            n_slots: int = 10,
            hidden: int = 256,
            min_prob: float = 0.85,
        ):
            super().__init__()
            self.d_in = int(d_in)
            self.n_slots = int(n_slots)
            self.min_prob = float(min_prob)
            self.net = nn.Sequential(
                nn.LayerNorm(d_in),
                nn.Linear(d_in, hidden),
                nn.GELU(),
                nn.Linear(hidden, n_slots),
            )
            self.register_buffer("centroids", torch.zeros(n_slots, d_in))
            self.register_buffer("radii_tau", torch.full((n_slots,), -1.0))
            self.register_buffer("mounted_mask", torch.ones(n_slots, dtype=torch.bool))
            self.register_buffer("ood_calibrated", torch.tensor(False))

        def forward(self, h_last: torch.Tensor) -> torch.Tensor:
            return self.net(h_last)

        @torch.no_grad()
        def calibrate_hyperspheres(
            self,
            h_train: torch.Tensor,
            y_train: torch.Tensor,
            quantile: float = 0.05,
            slack: float = 0.03,
        ) -> dict[int, float]:
            """Fit per-slot unit centroids mu_s and cosine thresholds tau_s from synthetic train vectors only."""
            h_norm = F.normalize(h_train.float(), dim=-1)
            taus: dict[int, float] = {}
            for s in range(1, self.n_slots):
                mask = y_train == s
                if int(mask.sum().item()) < 3:
                    continue
                hs = h_norm[mask]
                mu = F.normalize(hs.mean(dim=0, keepdim=True), dim=-1).squeeze(0)
                sims = (hs @ mu).clamp(-1.0, 1.0)
                q_val = float(torch.quantile(sims, quantile).item()) - float(slack)
                tau = max(0.0, min(0.995, q_val))
                self.centroids[s].copy_(mu)
                self.radii_tau[s] = tau
                taus[s] = round(tau, 5)
            self.ood_calibrated.fill_(True)
            return taus

        @torch.no_grad()
        def apply_law19_mount_mask(self, mounted_slots: dict[int, bool]) -> None:
            """Apply Law 19 Deficit-Gated BIOS decisions directly onto hardware slot mask."""
            self.mounted_mask.fill_(True)
            for s, allowed in mounted_slots.items():
                if 1 <= int(s) < self.n_slots:
                    self.mounted_mask[int(s)] = bool(allowed)

        @torch.no_grad()
        def route_batch(
            self,
            h_last: torch.Tensor,
            use_law18: bool = True,
            use_law19: bool = True,
        ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
            """
            Route a batch [B, d_in] through Stage 1 (softmax) + Stage 2 (Law 18 OOD MPU) + Law 19 BIOS.
            Returns (final_slots [B], max_probs [B], cos_sims [B], blocked_by_ood [B]).
            """
            logits = self.net(h_last.float())
            probs = F.softmax(logits, dim=-1)
            p_max, pred = probs.max(dim=-1)

            h_norm = F.normalize(h_last.float(), dim=-1)
            c_sel = self.centroids[pred]
            cos_sim = (h_norm * c_sel).sum(dim=-1)
            tau_sel = self.radii_tau[pred]

            low_conf = p_max < self.min_prob
            ood_fail = torch.zeros_like(low_conf)
            if use_law18 and bool(self.ood_calibrated.item()):
                ood_fail = (pred > 0) & (cos_sim < tau_sel)

            bios_bypass = torch.zeros_like(low_conf)
            if use_law19:
                bios_bypass = (pred > 0) & (~self.mounted_mask[pred])

            final_slots = pred.clone()
            final_slots[low_conf | ood_fail | bios_bypass] = 0
            return final_slots, p_max, cos_sim, ood_fail


# =============================================================================
# 3. LAW 19 DEFICIT-GATED BIOS (AUTONOMOUS HOST-ADAPTIVE MOUNT CONTROLLER)
# =============================================================================

@dataclass
class Law19SlotAudit:
    slot_id: int
    slot_name: str
    n_probe: int
    host_acc: float
    coprocessor_acc: float
    delta_pp: float
    mounted: bool
    reason: str


class Law19DeficitGatedBIOS:
    """
    Law 19 Deficit-Gated Organ Mounting Controller.

    Before a coprocessor is enabled on a specific Neural CPU host, the BIOS measures
    host_acc vs coprocessor_acc on a strictly held-out probe (never test data).
    An organ is mounted if and only if:
        (coprocessor_acc - host_acc) >= min_gain
    """

    def __init__(self, min_gain: float = 0.02):
        self.min_gain = float(min_gain)
        self.audits: dict[int, Law19SlotAudit] = {}

    def evaluate_slot(
        self,
        slot_id: int,
        slot_name: str,
        host_hits: list[bool],
        coprocessor_hits: list[bool],
    ) -> Law19SlotAudit:
        assert len(host_hits) == len(coprocessor_hits) and len(host_hits) > 0
        n = len(host_hits)
        h_acc = sum(1 for x in host_hits if x) / n
        c_acc = sum(1 for x in coprocessor_hits if x) / n
        delta = c_acc - h_acc
        mounted = delta >= self.min_gain
        reason = (
            f"MOUNTED (+{delta*100:.1f} pp >= +{self.min_gain*100:.1f} pp)"
            if mounted
            else f"BYPASSED_LAW19 ({delta*100:+.1f} pp < +{self.min_gain*100:.1f} pp; host is stronger or equal)"
        )
        audit = Law19SlotAudit(
            slot_id=int(slot_id),
            slot_name=str(slot_name),
            n_probe=n,
            host_acc=round(h_acc, 4),
            coprocessor_acc=round(c_acc, 4),
            delta_pp=round(delta * 100.0, 2),
            mounted=mounted,
            reason=reason,
        )
        self.audits[int(slot_id)] = audit
        return audit

    def mount_mask(self) -> dict[int, bool]:
        return {sid: a.mounted for sid, a in self.audits.items()}

    def to_dict(self) -> dict[str, Any]:
        return {
            "min_gain_threshold": self.min_gain,
            "mounted_count": sum(1 for a in self.audits.values() if a.mounted),
            "bypassed_count": sum(1 for a in self.audits.values() if not a.mounted),
            "slots": {
                str(sid): {
                    "slot_name": a.slot_name,
                    "n_probe": a.n_probe,
                    "host_acc": a.host_acc,
                    "coprocessor_acc": a.coprocessor_acc,
                    "delta_pp": a.delta_pp,
                    "mounted": a.mounted,
                    "reason": a.reason,
                }
                for sid, a in sorted(self.audits.items())
            },
        }


# =============================================================================
# 4. ORGAN 16: SANDBOXED PYTHON EXECUTION COPROCESSOR (OPEN-ENDED REAL CODE)
# =============================================================================

# Strict pure-math/data stdlib + verified CPU scientific stack whitelist (replaces bypassable blacklist!)
_SCIENTIFIC_IMPORTS = frozenset({
    "numpy", "sympy", "mpmath", "scipy", "networkx", "z3",
})
_ALLOWED_IMPORTS = frozenset({
    "math", "cmath", "fractions", "decimal", "statistics", "heapq", "collections",
    "itertools", "functools", "bisect", "hashlib", "base64", "binascii", "zlib",
    "json", "re", "datetime", "calendar", "random", "string", "typing",
    "dataclasses", "enum", "copy", "array",
}) | _SCIENTIFIC_IMPORTS
_FORBIDDEN_NAMES = frozenset({
    "eval", "exec", "compile", "__import__", "open", "input", "breakpoint",
    "globals", "locals", "vars", "getattr", "setattr", "delattr", "dir",
    "type", "object", "super", "memoryview", "classmethod", "staticmethod",
    "property", "help", "license", "credits", "copyright", "exit", "quit",
    "__builtins__", "__loader__", "__spec__", "__file__", "__cached__", "__package__",
    "sys", "os", "builtins", "bltns", "importlib", "subprocess", "ctypes",
    "inspect", "operator", "Formatter", "vformat", "get_field", "get_value",
})
_FORBIDDEN_ATTRS = frozenset({
    "gi_frame", "gi_code", "gi_yieldfrom", "cr_frame", "cr_code", "cr_await",
    "ag_frame", "ag_code", "f_builtins", "f_globals", "f_locals", "f_back", "f_code",
    "tb_frame", "tb_next", "func_globals", "func_code", "im_func", "im_self",
    "format", "format_map", "vformat", "get_field", "get_value", "Formatter",
    "sys", "os", "io", "builtins", "bltns", "importlib", "subprocess", "socket",
    "ctypes", "inspect", "operator", "types", "codecs", "warnings", "modules",
    "environ", "getattr", "setattr", "delattr", "globals", "locals", "vars",
    "eval", "exec", "open", "system", "popen", "load_module",
    "find_spec", "exec_module",
    # Block file I/O & eval-like gadgets inside scientific packages
    "parse_expr", "sympify", "loadtxt", "savetxt", "fromfile", "tofile",
    "memmap", "genfromtxt", "savez", "savez_compressed", "parse_smt2_file",
    "from_file", "read_gml", "write_gml", "read_edgelist", "write_edgelist",
    "read_graphml", "write_graphml", "read_adjlist", "write_adjlist",
})


def _minimal_sandbox_env() -> dict[str, str]:
    """Minimal isolated child environment with zero user profile, secrets, or GPU visibility."""
    env: dict[str, str] = {
        "PYTHONIOENCODING": "utf-8",
        "HIP_VISIBLE_DEVICES": "-1",
        "CUDA_VISIBLE_DEVICES": "-1",
        "ROCR_VISIBLE_DEVICES": "-1",
        "OPENBLAS_NUM_THREADS": "4",
        "OMP_NUM_THREADS": "4",
    }
    if os.name == "nt" and os.environ.get("SYSTEMROOT"):
        env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
    return env


def _detect_scientific_imports(code: str) -> list[str]:
    """Return sorted scientific root modules referenced in an AST-safe snippet."""
    found: set[str] = set()
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root in _SCIENTIFIC_IMPORTS:
                    found.add(root)
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".")[0]
            if root in _SCIENTIFIC_IMPORTS:
                found.add(root)
    return sorted(found)


def normalize_organ16_script(raw_body: str) -> str:
    """
    Cleanly normalize an LLM-emitted Organ 16 payload before AST audit and execution:
      1. Strip optional markdown code fences (```python ... ```).
      2. Unwrap JSON object envelopes ({"code": "..."}, {"script": "..."}, {"python": "..."})
         so Organ 16 NEVER executes `print(repr({"code": "..."}))` and echoes source code as stdout!
      3. Unescape single-line literal `\\n` / `\\t` sequences if needed to parse valid Python.
      4. Dedent safely and auto-wrap a bare final expression in `print(repr(...))` when no
         explicit print() call exists, ensuring numerical stdout is always captured.
    """
    script = str(raw_body or "").strip()
    if not script:
        return ""
    # 1. Strip markdown code fences if present
    if script.startswith("```"):
        lines = script.splitlines()
        if lines and lines[0].lstrip().startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        script = "\n".join(lines).strip()
    # 2. Unwrap JSON code envelopes emitted by tool-calling models
    if script.startswith("{") and script.endswith("}"):
        try:
            obj = json.loads(script)
            if isinstance(obj, dict):
                for key in ("code", "script", "python", "source", "expr", "expression", "payload"):
                    val = obj.get(key)
                    if isinstance(val, str) and val.strip():
                        script = val.strip()
                        if script.startswith("```"):
                            flines = script.splitlines()
                            if flines and flines[0].lstrip().startswith("```"):
                                flines = flines[1:]
                            if flines and flines[-1].strip() == "```":
                                flines = flines[:-1]
                            script = "\n".join(flines).strip()
                        break
        except Exception:
            pass
    # 3. Unescape single-line literal \n / \t when raw single line fails AST parse
    if "\n" not in script and ("\\n" in script or "\\t" in script):
        try:
            ast.parse(script)
        except SyntaxError:
            cand = script.replace("\\n", "\n").replace("\\t", "\t")
            try:
                ast.parse(cand)
                script = cand
            except SyntaxError:
                pass
    script = textwrap.dedent(script).strip()
    if not script:
        return ""
    # 4. Auto-print single expressions or scripts ending with a bare value expression when no print() exists
    try:
        tree = ast.parse(script)
    except SyntaxError:
        return script
    if len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr):
        expr_val = tree.body[0].value
        is_print = (
            isinstance(expr_val, ast.Call)
            and isinstance(expr_val.func, ast.Name)
            and expr_val.func.id == "print"
        )
        if not is_print:
            return f"print(repr({script}))\n"
    elif tree.body and isinstance(tree.body[-1], ast.Expr):
        has_any_print = any(
            isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "print"
            for n in ast.walk(tree)
        )
        if not has_any_print:
            last_stmt = tree.body[-1]
            src_lines = script.splitlines()
            start_ln = getattr(last_stmt, "lineno", len(src_lines)) - 1
            end_ln = getattr(last_stmt, "end_lineno", len(src_lines))
            if 0 <= start_ln < end_ln <= len(src_lines):
                tail_expr = "\n".join(src_lines[start_ln:end_ln]).strip()
                head_code = "\n".join(src_lines[:start_ln])
                if head_code:
                    return f"{head_code}\nprint(repr({tail_expr}))\n"
                return f"print(repr({tail_expr}))\n"
    return script


def adjust_prelude_error_line(error_text: str, user_script: str, prelude_lines: int) -> str:
    """Translate prelude-shifted line numbers (e.g. 'line 164') back to user code line numbers."""
    import re as _re

    err = str(error_text or "")
    if not err or prelude_lines <= 0:
        return err
    user_lines = str(user_script or "").splitlines()

    def _repl(m: Any) -> str:
        raw_ln = int(m.group(1))
        if raw_ln > prelude_lines:
            adj = raw_ln - prelude_lines
            snippet = ""
            if 1 <= adj <= len(user_lines):
                snippet = f" -> `{user_lines[adj - 1].strip()[:90]}`"
            return f"line {adj} (user code{snippet})"
        return m.group(0)

    return _re.sub(r"\bline\s+(\d+)\b", _repl, err)


_HARDENED_RUNNER = r'''
def _run_sandbox():
    import builtins, importlib, json, sys, types

    ALLOWED_MODS = frozenset({
        "math", "cmath", "fractions", "decimal", "statistics", "heapq", "collections",
        "itertools", "functools", "bisect", "hashlib", "base64", "binascii", "zlib",
        "json", "re", "datetime", "calendar", "random", "string", "typing",
        "dataclasses", "enum", "copy", "array",
    })
    BLOCKED_MOD_ATTRS = frozenset({
        "sys", "os", "io", "builtins", "bltns", "inspect", "operator", "types",
        "codecs", "warnings", "Formatter", "importlib", "subprocess", "socket",
        "ctypes", "abc", "copyreg", "keyword", "linecache", "weakref", "gc",
        "traceback", "functools", "itertools",
        "parse_expr", "sympify", "load", "save", "loadtxt", "savetxt",
        "fromfile", "tofile", "memmap", "genfromtxt", "savez", "savez_compressed",
        "parse_smt2_file", "from_file",
    })
    SCI_SUBMODS = {
        "numpy": ("linalg", "fft", "random"),
        "scipy": ("optimize", "integrate", "linalg", "stats", "special", "fft", "signal"),
        "sympy": ("ntheory", "matrices", "solvers", "calculus", "polys", "combinatorics", "integrals", "simplify", "series"),
    }

    def _make_safe_proxy(mod_obj, mod_name, *, strip_io_prefix=False):
        attrs = {}
        for k in dir(mod_obj):
            if k.startswith("_") or k in BLOCKED_MOD_ATTRS:
                continue
            if strip_io_prefix and (k.startswith("read_") or k.startswith("write_")):
                continue
            try:
                v = getattr(mod_obj, k)
            except Exception:
                continue
            if isinstance(v, types.ModuleType):
                continue
            attrs[k] = v
        return types.SimpleNamespace(**attrs)

    PRELOADED = {}
    for _m in ALLOWED_MODS:
        try:
            _raw = importlib.import_module(_m)
            PRELOADED[_m] = _make_safe_proxy(_raw, _m)
        except Exception:
            pass

    _INTERNAL_STDLIB = {}
    try:
        _real_time = importlib.import_module("time")
        _INTERNAL_STDLIB["time"] = types.SimpleNamespace(
            strftime=_real_time.strftime,
            strptime=_real_time.strptime,
            struct_time=_real_time.struct_time,
        )
        _INTERNAL_STDLIB["_strptime"] = importlib.import_module("_strptime")
    except Exception:
        pass
    try:
        PRELOADED["datetime"].date(2000, 1, 1).strftime("%A")
    except Exception:
        pass

    payload = json.loads(sys.stdin.read())
    mode = payload["mode"]
    code = payload["code"]
    sci_mods = [str(m) for m in (payload.get("sci_mods") or [])]

    # On-demand CPU scientific stack preload BEFORE arming kernel audit hook
    _SCI_WHITELIST = frozenset({"numpy", "sympy", "mpmath", "scipy", "networkx", "z3"})
    _sci_active = set()
    for _sm in sci_mods:
        if _sm not in _SCI_WHITELIST:
            continue
        try:
            _raw_s = importlib.import_module(_sm)
            _px = _make_safe_proxy(_raw_s, _sm, strip_io_prefix=True)
            for _sub in SCI_SUBMODS.get(_sm, ()):
                try:
                    _sub_raw = importlib.import_module(f"{_sm}.{_sub}")
                    setattr(_px, _sub, _make_safe_proxy(_sub_raw, f"{_sm}.{_sub}", strip_io_prefix=True))
                except Exception:
                    pass
            PRELOADED[_sm] = _px
            _sci_active.add(_sm)
            # Pre-warm lazy internal decorators/submodules BEFORE arming the unconditional audit hook!
            if _sm == "numpy":
                try:
                    _na = _raw_s.array([1, 0, 1, 0], dtype=_raw_s.int32)
                    _nb = 1 - _na
                    int(_raw_s.correlate(_na, _nb, mode="full").max())
                    float(_na.mean())
                    float(_na.std())
                    _raw_s.fft.rfft(_na.astype(_raw_s.float64))
                    _raw_s.random.default_rng(0).integers(0, 2, size=4)
                except Exception:
                    pass
            elif _sm == "sympy":
                try:
                    _sx = _raw_s.Symbol("_w")
                    _raw_s.integrate(_sx**2 * _raw_s.exp(_sx), _sx)
                    _raw_s.solve(_sx**2 - 1, _sx)
                    _raw_s.diff(_raw_s.sin(_sx), _sx)
                except Exception:
                    pass
            elif _sm == "mpmath":
                try:
                    _orig_dps = _raw_s.mp.dps
                    for _d in (15, 30, 50):
                        _raw_s.mp.dps = _d
                        _raw_s.zetazero(1)
                    _raw_s.mp.dps = _orig_dps
                except Exception:
                    pass
            elif _sm == "networkx":
                try:
                    _g0 = _raw_s.Graph()
                    _g0.add_weighted_edges_from([(0, 1, 1.0)])
                    _raw_s.shortest_path_length(_g0, 0, 1, weight="weight")
                    _raw_s.shortest_path(_g0, 0, 1, weight="weight")
                    list(_raw_s.connected_components(_g0))
                except Exception:
                    pass
        except Exception:
            pass

    if hasattr(sys, "set_int_max_str_digits"):
        sys.set_int_max_str_digits(4300)
    sys.setrecursionlimit(1200 if _sci_active else 250)

    _safe_builtin_names = (
        "abs", "all", "any", "ascii", "bin", "bool", "bytearray", "bytes",
        "callable", "chr", "complex", "dict", "divmod", "enumerate", "filter",
        "float", "frozenset", "hash", "hex", "int", "isinstance", "issubclass",
        "iter", "len", "list", "map", "max", "min", "next", "oct", "ord", "pow",
        "print", "range", "repr", "reversed", "round", "set", "slice", "sorted",
        "str", "sum", "tuple", "zip",
        "Exception", "BaseException", "ValueError", "TypeError", "KeyError",
        "IndexError", "ZeroDivisionError", "AssertionError", "StopIteration",
        "RuntimeError", "ArithmeticError", "OverflowError", "NotImplementedError",
    )
    SAFE_BUILTINS = {k: getattr(builtins, k) for k in _safe_builtin_names if hasattr(builtins, k)}

    def _safe_import(name, globals=None, locals=None, fromlist=(), level=0):
        if level != 0:
            raise ImportError("Relative imports are blocked in Organ 16 sandbox")
        if name in _INTERNAL_STDLIB:
            return _INTERNAL_STDLIB[name]
        root = str(name).split(".")[0]
        if root not in PRELOADED:
            raise ImportError(f"Module '{name}' is not in Organ 16 whitelist")
        mod = PRELOADED[root]
        if name != root:
            parts = str(name).split(".")[1:]
            # Allow already-preloaded internal C-hooks (e.g. numpy._core._methods invoked by C ndarray.max/mean/sum);
            # user code is already prevented from importing underscore submodules by Layer-1 AST validation.
            if root in _sci_active and name in sys.modules and name.startswith(("numpy._core.", "numpy.core.", "scipy.", "sympy.")):
                return sys.modules[name]
            cur = mod
            for part in parts:
                if part.startswith("_") or part in BLOCKED_MOD_ATTRS or not hasattr(cur, part):
                    raise ImportError(f"Submodule '{name}' blocked")
                nxt = getattr(cur, part)
                if isinstance(nxt, types.ModuleType):
                    raise ImportError(f"Submodule '{name}' blocked")
                cur = nxt
            return cur if fromlist else mod
        return mod

    SAFE_BUILTINS["__import__"] = _safe_import
    SAFE_BUILTINS["__build_class__"] = builtins.__build_class__

    compiled_code = compile(code, "<organ16>", "exec")
    compiled_arg = compile(f"__fn__({payload['arg_src']})", "<organ16_arg>", "eval") if mode == "forward" else None
    compiled_exp = compile(payload["expected_src"], "<organ16_exp>", "eval") if (mode == "forward" and payload.get("expected_src") is not None) else None

    _allowed_codes = frozenset(c for c in (compiled_code, compiled_arg, compiled_exp) if c is not None)
    _blocked_prefixes = (
        "open", "os.", "subprocess.", "socket.", "ctypes.", "winreg.", "shutil.",
        "urllib.", "http.", "ftplib.", "webbrowser.", "pty.", "fcntl.", "signal.",
        "msvcrt.", "tempfile.", "pathlib.", "glob.", "sqlite3.", "mmap.", "marshal.",
        "pickle.", "sys._getframe", "sys.settrace", "sys.setprofile", "sys.addaudithook",
        "sys.excepthook", "code.__new__", "function.__new__", "compile",
    )
    _allowed_mod_keys = frozenset(PRELOADED.keys())
    _internal_mod_keys = frozenset(_INTERNAL_STDLIB.keys())
    _allow_z3_ffi = "z3" in _sci_active
    _blocked_prefixes_eff = (
        tuple(p for p in _blocked_prefixes if p != "ctypes.")
        if _allow_z3_ffi
        else _blocked_prefixes
    )
    _sci_pkg_dirs = tuple(
        str(getattr(sys.modules.get(_m), "__file__", "")).replace("/", "\\").lower().rsplit("\\", 1)[0]
        for _m in _sci_active
        if getattr(sys.modules.get(_m), "__file__", None)
    )
    def _audit_hook(event, args):
        if event == "open":
            if _sci_pkg_dirs and len(args) >= 2:
                _p = str(args[0] or "").replace("/", "\\").lower()
                _m_open = str(args[1] or "r")
                if _m_open in ("r", "rb") and any(_d and _p.startswith(_d) for _d in _sci_pkg_dirs):
                    return
            raise PermissionError("Organ 16 kernel audit hook blocked 'open'")
        if any(event.startswith(p) for p in _blocked_prefixes_eff):
            raise PermissionError(f"Organ 16 kernel audit hook blocked '{event}'")
        if event == "exec":
            if not args or args[0] not in _allowed_codes:
                raise PermissionError("Organ 16 kernel audit hook blocked unauthorized exec")
        if event == "import":
            mod_name = str(args[0]) if args else ""
            root_m = mod_name.split(".")[0]
            if root_m not in _allowed_mod_keys and mod_name not in _internal_mod_keys:
                raise PermissionError(f"Organ 16 kernel audit hook blocked import '{mod_name}'")

    if mode == "script":
        class _BoundedStdout:
            def __init__(self, real_out, max_bytes=262144):
                self._out = real_out
                self._rem = int(max_bytes)
                self._cut = False
            def write(self, s):
                if not isinstance(s, str):
                    s = str(s)
                if self._rem <= 0:
                    if not self._cut:
                        self._cut = True
                        self._out.write("\n[ORGAN16_STDOUT_CAP: exceeded 256 KB limit; remaining output suppressed]\n")
                    return len(s)
                enc_len = len(s.encode("utf-8", errors="replace"))
                if enc_len <= self._rem:
                    self._rem -= enc_len
                    self._out.write(s)
                    return len(s)
                chunk = s[:max(0, self._rem)]
                self._rem = 0
                self._cut = True
                self._out.write(chunk)
                self._out.write("\n[ORGAN16_STDOUT_CAP: exceeded 256 KB limit; remaining output suppressed]\n")
                return len(s)
            def flush(self):
                self._out.flush()
        sys.stdout = _BoundedStdout(sys.stdout, 262144)

    # Scrub __main__ globals before arming hook & executing untrusted code
    _g = globals()
    for _gk in list(_g.keys()):
        if _gk not in ("__name__", "__package__", "__spec__"):
            del _g[_gk]

    def _check_physics_law(kind, **kw):
        k = str(kind or "").strip().lower()
        if k == "kelvin":
            tk = float(kw.get("temp_k", 0.0))
            ok = tk >= 0.0
            return {"law": "ThirdLaw_KelvinBound", "valid": ok, "temp_k": tk, "detail": "Valid temperature (>= 0 K)" if ok else f"Impossible absolute temperature: {tk} K < 0 K"}
        if k == "carnot":
            eff = float(kw.get("efficiency_pct", 0.0))
            th = kw.get("t_hot_k")
            tc = kw.get("t_cold_k")
            if th is not None and tc is not None:
                th_f, tc_f = float(th), float(tc)
                if th_f <= 0.0 or tc_f < 0.0 or tc_f > th_f:
                    return {"law": "CarnotLimit", "valid": False, "detail": f"Invalid thermal reservoirs (T_hot={th_f}K, T_cold={tc_f}K)"}
                lim = (1.0 - tc_f / th_f) * 100.0
                ok = 0.0 <= eff <= lim + 1e-9
                return {"law": "CarnotLimit", "valid": ok, "efficiency_pct": eff, "carnot_max_pct": round(lim, 4), "detail": f"Within Carnot limit ({lim:.2f}%)" if ok else f"Violates Second Law: {eff}% > Carnot max {lim:.2f}%"}
            ok = 0.0 <= eff <= 100.0
            return {"law": "FirstSecondLaw_Efficiency", "valid": ok, "efficiency_pct": eff, "max_pct": 100.0, "detail": "Within 100% bound" if ok else f"Impossible efficiency: {eff}% > 100%"}
        if k == "conservation":
            ins = sum(float(x) for x in (kw.get("inputs") or []))
            outs = sum(float(x) for x in (kw.get("outputs") or []))
            tol = float(kw.get("tol", 1e-6))
            diff = abs(ins - outs)
            ok = diff <= tol
            return {"law": "ConservationBalance", "valid": ok, "inputs_sum": ins, "outputs_sum": outs, "residual": round(diff, 9)}
        if k == "dimensional":
            lhs = {str(d): float(v) for d, v in (kw.get("lhs_dims") or {}).items() if abs(float(v)) > 1e-12}
            rhs = {str(d): float(v) for d, v in (kw.get("rhs_dims") or {}).items() if abs(float(v)) > 1e-12}
            ok = lhs == rhs
            return {"law": "DimensionalHomogeneity", "valid": ok, "lhs_dims": lhs, "rhs_dims": rhs}
        return {"law": k, "valid": False, "detail": f"Unknown physics check '{k}'"}

    sys.addaudithook(_audit_hook)

    ns = {"__builtins__": SAFE_BUILTINS, "__name__": "__organ16__", "check_physics_law": _check_physics_law}
    if mode == "script":
        exec(compiled_code, ns, ns)
    elif mode == "forward":
        try:
            exec(compiled_code, ns, ns)
            fn = ns.get("f")
            if fn is None:
                fns = [v for k, v in ns.items() if callable(v) and not k.startswith("__")]
                if not fns:
                    raise ValueError("No callable function found in code")
                fn = fns[-1]
            res = eval(compiled_arg, {"__fn__": fn, "__builtins__": SAFE_BUILTINS}, {})
            out = {"ok": True, "result_repr": repr(res), "error": None}
            if compiled_exp is not None:
                exp_val = eval(compiled_exp, {"__builtins__": SAFE_BUILTINS}, {})
                out["expected_repr"] = repr(exp_val)
                out["exact_match"] = bool(res == exp_val and type(res) is type(exp_val)) or bool(repr(res) == repr(exp_val))
            print(json.dumps(out))
        except Exception as e:
            print(json.dumps({"ok": False, "result_repr": None, "exact_match": False, "error": f"{type(e).__name__}: {e}"}))

_run_sandbox()
'''


class SandboxedPythonExecCoprocessor:
    """
    Organ 16: Defense-in-Depth Sandboxed Python Execution & Inverse-Verification Coprocessor.

    Three independent security layers:
      1. Strict AST whitelist across code, arguments, expected outputs, and test harnesses
         (pure-math stdlib imports only, zero forbidden names, zero underscore/frame/format attrs).
      2. Isolated `python -I` subprocess with strict timeout, recursion cap, and int digit cap.
      3. Runtime stripped `__builtins__` + preloaded-module-only `__import__` + kernel `sys.addaudithook`
         blocking all filesystem (`open`, `os.*`), process (`subprocess.*`), network (`socket.*`),
         and `ctypes` access even if AST checks were bypassed.
    """

    def __init__(self, timeout_sec: float = 1.5, python_exe: str | None = None):
        self.timeout_sec = float(timeout_sec)
        self.python_exe = python_exe or sys.executable

    @staticmethod
    def _audit_tree(tree: ast.AST) -> tuple[bool, str]:
        nodes = list(ast.walk(tree))
        if len(nodes) > 3500:
            return False, f"AST too large ({len(nodes)} > 3500 nodes)"
        for node in nodes:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    parts = alias.name.split(".")
                    root = parts[0]
                    if root not in _ALLOWED_IMPORTS:
                        return False, f"Import '{root}' is not in Organ 16 whitelist"
                    if any(p.startswith("_") or p in _FORBIDDEN_ATTRS for p in parts[1:]):
                        return False, f"Forbidden dotted import: {alias.name}"
            elif isinstance(node, ast.ImportFrom):
                if getattr(node, "level", 0) != 0:
                    return False, "Relative imports are forbidden"
                parts = (node.module or "").split(".")
                root = parts[0]
                if root not in _ALLOWED_IMPORTS:
                    return False, f"Import-from '{root}' is not in Organ 16 whitelist"
                if any(p.startswith("_") or p in _FORBIDDEN_ATTRS for p in parts[1:]):
                    return False, f"Forbidden dotted import-from: {node.module}"
                for alias in node.names:
                    if alias.name == "*":
                        return False, f"Forbidden wildcard import '*' from '{node.module}': import explicit symbols instead (e.g. 'from {node.module} import ...')"
                    if alias.name.startswith("_") or alias.name in _FORBIDDEN_NAMES or alias.name in _FORBIDDEN_ATTRS:
                        return False, f"Forbidden import symbol: {alias.name}"
            elif isinstance(node, ast.Name):
                if node.id in _FORBIDDEN_NAMES:
                    return False, f"Forbidden identifier: {node.id}"
            elif isinstance(node, ast.Attribute):
                if node.attr.startswith("_") or node.attr in _FORBIDDEN_ATTRS:
                    return False, f"Forbidden attribute: {node.attr}"
            elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
                if isinstance(node.right, ast.Constant) and isinstance(node.right.value, (int, float)) and abs(node.right.value) > 10000:
                    return False, f"Exponent too large: {node.right.value}"
        return True, "OK"

    @staticmethod
    def audit_ast_safety(code: str, arg_src: str = "", expected_src: str = "") -> tuple[bool, str]:
        """Static AST safety gate auditing code, arg_src, and expected_src against strict whitelists."""
        try:
            trees = [ast.parse(code)]
            if arg_src.strip():
                trees.append(ast.parse(f"__f__({arg_src})"))
            if expected_src.strip():
                trees.append(ast.parse(expected_src, mode="eval"))
        except SyntaxError as e:
            return False, f"SyntaxError: {e}"
        for tree in trees:
            ok, reason = SandboxedPythonExecCoprocessor._audit_tree(tree)
            if not ok:
                return False, reason
        return True, "OK"

    def execute_forward(self, code: str, arg_src: str) -> dict[str, Any]:
        """Execute f(arg_src) inside isolated defense-in-depth sandbox and return exact verified output repr."""
        safe, reason = self.audit_ast_safety(code, arg_src)
        if not safe:
            return {"ok": False, "result_repr": None, "error": f"AST_BLOCKED: {reason}"}
        payload = json.dumps({"mode": "forward", "code": code, "arg_src": arg_src})
        try:
            from symbioteos.local_security import silent_subprocess_kwargs
            proc = subprocess.run(
                [self.python_exe, "-I", "-c", _HARDENED_RUNNER],
                input=payload,
                capture_output=True,
                text=True,
                timeout=self.timeout_sec,
                cwd=tempfile.gettempdir(),
                env=_minimal_sandbox_env(),
                check=False,
                **silent_subprocess_kwargs(),
            )
            lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
            if not lines:
                return {"ok": False, "result_repr": None, "error": proc.stderr.strip()[:200] or "No output"}
            return json.loads(lines[-1])
        except subprocess.TimeoutExpired:
            return {"ok": False, "result_repr": None, "error": "TimeoutExpired"}
        except Exception as e:
            return {"ok": False, "result_repr": None, "error": f"{type(e).__name__}: {e}"}

    def verify_inverse(self, code: str, candidate_arg_src: str, expected_output_src: str) -> dict[str, Any]:
        """
        Verify whether f(candidate_arg_src) == expected_output_src (CRUXEval-I closed loop).
        Returns exact match boolean plus deterministic discrepancy feedback for the Neural CPU.
        """
        safe, reason = self.audit_ast_safety(code, candidate_arg_src, expected_output_src)
        if not safe:
            return {
                "ok": False,
                "exact_match": False,
                "result_repr": None,
                "expected_repr": expected_output_src,
                "error": f"AST_BLOCKED: {reason}",
                "feedback": f"Invalid candidate arguments ({reason}). Provide valid Python literal arguments only.",
            }
        payload = json.dumps({"mode": "forward", "code": code, "arg_src": candidate_arg_src, "expected_src": expected_output_src})
        try:
            from symbioteos.local_security import silent_subprocess_kwargs
            proc = subprocess.run(
                [self.python_exe, "-I", "-c", _HARDENED_RUNNER],
                input=payload,
                capture_output=True,
                text=True,
                timeout=self.timeout_sec,
                cwd=tempfile.gettempdir(),
                env=_minimal_sandbox_env(),
                check=False,
                **silent_subprocess_kwargs(),
            )
            lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
            if not lines:
                err = proc.stderr.strip()[:200] or "No output"
                return {
                    "ok": False,
                    "exact_match": False,
                    "result_repr": None,
                    "expected_repr": expected_output_src,
                    "error": err,
                    "feedback": f"Execution failed with error: {err}. Try different input arguments.",
                }
            res = json.loads(lines[-1])
            if res.get("exact_match"):
                res["feedback"] = "EXACT_MATCH"
            elif res.get("ok"):
                res["feedback"] = (
                    f"f({candidate_arg_src}) returned {res.get('result_repr')}, "
                    f"but target output is {res.get('expected_repr', expected_output_src)}. Adjust input arguments."
                )
            else:
                res["feedback"] = (
                    f"f({candidate_arg_src}) raised {res.get('error')}. "
                    f"Provide valid input arguments so f(args) returns {expected_output_src}."
                )
            return res
        except subprocess.TimeoutExpired:
            return {
                "ok": False,
                "exact_match": False,
                "result_repr": None,
                "expected_repr": expected_output_src,
                "error": "TimeoutExpired",
                "feedback": "Candidate input caused a timeout/infinite loop. Use a smaller valid input.",
            }
        except Exception as e:
            return {
                "ok": False,
                "exact_match": False,
                "result_repr": None,
                "expected_repr": expected_output_src,
                "error": f"{type(e).__name__}: {e}",
                "feedback": f"Execution error: {e}.",
            }

    def execute_script(self, script_code: str, *, timeout_sec: float | None = None) -> dict[str, Any]:
        """
        Execute an AST-audited self-contained Python computation script inside the
        hardened `python -I` runner (`sys.addaudithook` + stripped `__builtins__`),
        with on-demand pure-CPU SymPy, mpmath, SciPy, NumPy, NetworkX, Z3, and physics checks.
        """
        safe, reason = self.audit_ast_safety(script_code)
        if not safe:
            return {"ok": False, "stdout": "", "error": f"AST_BLOCKED: {reason}"}
        sci_mods = _detect_scientific_imports(script_code)
        eff_timeout = float(timeout_sec) if timeout_sec is not None else (max(self.timeout_sec, 8.0) if sci_mods else self.timeout_sec)
        payload = json.dumps({"mode": "script", "code": script_code, "sci_mods": sci_mods})
        try:
            from symbioteos.local_security import silent_subprocess_kwargs
            proc = subprocess.run(
                [self.python_exe, "-I", "-c", _HARDENED_RUNNER],
                input=payload,
                capture_output=True,
                text=True,
                timeout=eff_timeout,
                cwd=tempfile.gettempdir(),
                env=_minimal_sandbox_env(),
                check=False,
                **silent_subprocess_kwargs(),
            )
            if proc.returncode == 0:
                return {"ok": True, "stdout": proc.stdout.strip(), "error": None}
            err = (proc.stderr or proc.stdout or "Non-zero exit").strip()[-280:]
            return {"ok": False, "stdout": proc.stdout.strip(), "error": err}
        except subprocess.TimeoutExpired:
            return {"ok": False, "stdout": "", "error": "TimeoutExpired"}
        except Exception as e:
            return {"ok": False, "stdout": "", "error": f"{type(e).__name__}: {e}"}

    def verify_unit_tests(self, candidate_code: str, test_code: str, entry_point: str) -> dict[str, Any]:
        """
        Verify a candidate Python function against a unit-test suite inside the
        hardened `python -I` runner (`sys.addaudithook` + stripped `__builtins__`).
        """
        if not entry_point.isidentifier():
            return {"ok": False, "passed": False, "error": "AST_BLOCKED: invalid entry_point", "feedback": "Invalid entry point."}
        harness = f"{candidate_code}\n\n{test_code}\n\ncheck({entry_point})\nprint('__ORGAN16_TESTS_PASSED__')\n"
        safe, reason = self.audit_ast_safety(harness)
        if not safe:
            return {
                "ok": False,
                "passed": False,
                "error": f"AST_BLOCKED: {reason}",
                "feedback": f"Blocked unsafe code ({reason}). Write clean pure-Python code only.",
            }
        payload = json.dumps({"mode": "script", "code": harness})
        try:
            from symbioteos.local_security import silent_subprocess_kwargs
            proc = subprocess.run(
                [self.python_exe, "-I", "-c", _HARDENED_RUNNER],
                input=payload,
                capture_output=True,
                text=True,
                timeout=max(2.0, self.timeout_sec),
                cwd=tempfile.gettempdir(),
                env=_minimal_sandbox_env(),
                check=False,
                **silent_subprocess_kwargs(),
            )
            if proc.returncode == 0 and "__ORGAN16_TESTS_PASSED__" in proc.stdout:
                return {"ok": True, "passed": True, "error": None, "feedback": "ALL_TESTS_PASSED"}
            tb_lines = [ln for ln in (proc.stderr or "").splitlines() if ln.strip()]
            err_tail = " | ".join(tb_lines[-3:]) if tb_lines else "AssertionError or runtime failure"
            return {
                "ok": True,
                "passed": False,
                "error": err_tail[:280],
                "feedback": f"Unit test failed: {err_tail[:260]}",
            }
        except subprocess.TimeoutExpired:
            return {
                "ok": False,
                "passed": False,
                "error": "TimeoutExpired",
                "feedback": "Code timed out (possible infinite loop or slow complexity). Optimize the algorithm.",
            }
        except Exception as e:
            return {
                "ok": False,
                "passed": False,
                "error": f"{type(e).__name__}: {e}",
                "feedback": f"Execution error: {e}",
            }


# =============================================================================
# 5. SEMANTIC LAYER TRAJECTORY MRI & ZERO-WEIGHT-EDIT READOUT ANALYSIS
# =============================================================================

def analyze_semantic_layer_trajectory(
    layer_choice_logits: np.ndarray,
    gold_indices: np.ndarray,
) -> dict[str, Any]:
    """
    Glass-Box MRI of non-algebraic semantic reasoning across transformer/SSM depth.

    Args:
        layer_choice_logits: float array of shape [N, L, C] containing Logit-Lens scores
            for each of C valid answer choices at every layer l in 0..L-1.
        gold_indices: int array of shape [N] with ground-truth choice index in 0..C-1.

    Returns exact metrics separating:
      - final_layer_acc           : what the frozen Neural CPU actually says (l = L-1)
      - peak_single_layer_acc     : best single fixed layer l* across all N prompts
      - oracle_any_layer_acc      : fraction of prompts where ANY layer l >= L//2 got it right
      - suppressed_truth_rate     : fraction of final-layer ERRORS that were ALREADY RIGHT at an earlier layer (l >= L//2)
      - late_layer_gain_rate      : fraction of final-layer CORRECT answers that were WRONG at mid-depth (l = L//2)
    """
    assert layer_choice_logits.ndim == 3, f"Expected [N, L, C], got {layer_choice_logits.shape}"
    N, L, C = layer_choice_logits.shape
    preds = layer_choice_logits.argmax(axis=-1)  # [N, L]
    correct = preds == gold_indices[:, None]     # [N, L]

    acc_by_layer = correct.mean(axis=0)          # [L]
    final_correct = correct[:, -1]
    final_acc = float(final_correct.mean())

    best_layer = int(np.argmax(acc_by_layer))
    best_layer_acc = float(acc_by_layer[best_layer])

    mid_start = max(1, L // 2)
    any_mid_or_late_right = correct[:, mid_start:].any(axis=1)
    any_earlier_right = correct[:, mid_start:-1].any(axis=1) if L - 1 > mid_start else np.zeros(N, dtype=bool)

    final_wrong_mask = ~final_correct
    n_wrong = int(final_wrong_mask.sum())
    suppressed_count = int((final_wrong_mask & any_earlier_right).sum())
    suppressed_rate_of_errors = float(suppressed_count / n_wrong) if n_wrong > 0 else 0.0
    suppressed_rate_of_all = float(suppressed_count / N)

    # First layer where answer locks permanently to the final correct answer
    lock_layers = []
    for i in range(N):
        if final_correct[i]:
            l_lock = L - 1
            for l in range(L - 1, -1, -1):
                if correct[i, l]:
                    l_lock = l
                else:
                    break
            lock_layers.append(l_lock / max(1, L - 1))

    return {
        "n_questions": int(N),
        "n_layers": int(L),
        "n_choices": int(C),
        "final_layer_acc": round(final_acc, 4),
        "best_single_layer": best_layer,
        "best_single_layer_depth_frac": round(best_layer / max(1, L - 1), 3),
        "best_single_layer_acc": round(best_layer_acc, 4),
        "best_vs_final_pp": round((best_layer_acc - final_acc) * 100.0, 2),
        "oracle_mid_to_final_acc": round(float(any_mid_or_late_right.mean()), 4),
        "n_final_errors": n_wrong,
        "n_suppressed_truth_errors": suppressed_count,
        "suppressed_truth_rate_of_errors": round(suppressed_rate_of_errors, 4),
        "suppressed_truth_rate_of_all": round(suppressed_rate_of_all, 4),
        "median_correct_lock_depth_frac": round(float(np.median(lock_layers)), 3) if lock_layers else None,
        "acc_by_layer": [round(float(x), 4) for x in acc_by_layer],
    }


def cv_evaluate_trajectory_readout(
    layer_choice_logits: np.ndarray,
    gold_indices: np.ndarray,
    n_folds: int = 5,
    l2_reg: float = 10.0,
) -> dict[str, Any]:
    """
    Strict K-fold cross-validated linear trajectory readout over per-layer margins [N, L, C].
    Tests whether combining frozen mid-to-late layer logits (without touching a single base weight!)
    recovers suppressed semantic truth out-of-sample compared to reading only the final layer.
    """
    N, L, C = layer_choice_logits.shape
    # Standardize logits across choices per (sample, layer) so scale drift across depth cannot cheat
    mu = layer_choice_logits.mean(axis=-1, keepdims=True)
    sd = layer_choice_logits.std(axis=-1, keepdims=True) + 1e-6
    z = (layer_choice_logits - mu) / sd  # [N, L, C]

    # Use last half of layers (depth >= 0.5) where semantic trajectories live
    l0 = max(0, L // 2)
    z_sub = z[:, l0:, :]  # [N, L_sub, C]
    L_sub = z_sub.shape[1]

    # Simple ridge-regularized layer weights w in R^{L_sub} shared across all choices:
    # score(i, c) = sum_l w_l * z_sub[i, l, c]
    rng = np.random.default_rng(42)
    idx = rng.permutation(N)
    folds = np.array_split(idx, n_folds)

    cv_preds = np.zeros(N, dtype=np.int64)
    learned_ws = []
    for k in range(n_folds):
        val_idx = folds[k]
        tr_idx = np.concatenate([folds[j] for j in range(n_folds) if j != k])
        # Build pairwise difference features: z[i, :, gold] - mean_{c != gold} z[i, :, c] -> target +1
        # plus negative pairs -> closed-form ridge regression over L_sub scalar layer weights!
        X_rows = []
        y_rows = []
        for i in tr_idx:
            g = int(gold_indices[i])
            for c in range(C):
                if c == g:
                    continue
                diff = z_sub[i, :, g] - z_sub[i, :, c]
                X_rows.append(diff)
                y_rows.append(1.0)
                X_rows.append(-diff)
                y_rows.append(-1.0)
        X = np.asarray(X_rows, dtype=np.float64)
        y = np.asarray(y_rows, dtype=np.float64)
        A = X.T @ X + l2_reg * np.eye(L_sub)
        b = X.T @ y
        w = np.linalg.solve(A, b)
        learned_ws.append(w)

        # Predict on held-out fold
        scores = np.tensordot(z_sub[val_idx], w, axes=([1], [0]))  # [N_val, C]
        cv_preds[val_idx] = scores.argmax(axis=-1)

    final_acc = float((layer_choice_logits[:, -1, :].argmax(axis=-1) == gold_indices).mean())
    cv_acc = float((cv_preds == gold_indices).mean())
    w_mean = np.mean(learned_ws, axis=0)
    return {
        "n_folds": n_folds,
        "layer_start": int(l0),
        "n_params": int(L_sub),
        "final_layer_acc": round(final_acc, 4),
        "cv_trajectory_readout_acc": round(cv_acc, 4),
        "delta_pp": round((cv_acc - final_acc) * 100.0, 2),
        "peak_weight_layer": int(l0 + int(np.argmax(w_mean))),
    }
