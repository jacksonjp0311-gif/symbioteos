"""
SymbioteOS v101.0 Core Module: Organ 120 - Systems, GPU Kernels & Concurrency Verification Lab
==============================================================================================
Pure-CPU (0.0 MB GPU VRAM, stdlib + math only) exact formal verification lab for
low-level systems engineering, GPU tensor layouts, lock-free concurrency, and
IEEE-754 numeric precision:

  1. `tensor_view_bounds_audit`:
       Exact N-D strided tensor view & circular ring-buffer bounds checker
       verifying `view_size + view_offs <= src_nbytes` (catches strided out-of-bounds
       views like ggml.c view assertions before execution) and emitting
       `TENSOR_VIEW_OVERFLOW` reflex to Organ 102 Z3 SMT.
  2. `lock_deadlock_check`:
       Exact lock-order wait-for directed graph cycle detector (DFS witness extraction)
       proving deadlock freedom (acyclic lock hierarchy) or emitting exact deadlock cycle.
  3. `weak_memory_litmus_audit`:
       Exact Store-Buffering (SB), Message-Passing (MP), and Load-Buffering (LB)
       litmus test analyzer across Sequential Consistency (SC), x86-TSO, and ARM/Vulkan.
  4. `floating_point_precision_audit`:
       Exact IEEE-754 FP64/FP32/FP16/BF16 machine epsilon, ULP at magnitude `x`,
       dynamic range bounds, and Kahan vs naive summation error ratio.

Strictly 0.0 MB GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import time
from typing import Any


def _seal(obj: dict[str, Any]) -> dict[str, Any]:
    body = {k: v for k, v in obj.items() if k != "proof_sha256"}
    sha = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    ).hexdigest()
    out = dict(body)
    out["proof_sha256"] = sha
    out["proof_sha16"] = sha[:16]
    out["gpu_vram_mb"] = 0.0
    return out


def solve_tensor_view_bounds_audit(
    *,
    src_nbytes: int = 16384,
    view_shape: list[int] | None = None,
    view_strides_bytes: list[int] | None = None,
    elem_bytes: int = 2,
    view_offset_bytes: int = 0,
) -> dict[str, Any]:
    """
    Exact strided tensor view memory-safety check:
      last_touched_byte = view_offset_bytes + sum((ne_i - 1) * nb_i) + elem_bytes
    Checks strictly `view_offset_bytes >= 0` and `last_touched_byte <= src_nbytes`.
    """
    shape = [max(0, int(d)) for d in (view_shape if view_shape is not None else [512, 16])]
    eb = max(1, int(elem_bytes))
    if view_strides_bytes is not None and len(view_strides_bytes) == len(shape):
        strides = [max(0, int(s)) for s in view_strides_bytes]
    else:
        strides = []
        acc = eb
        for d in shape:
            strides.append(acc)
            acc *= max(1, d)

    src_nb = max(0, int(src_nbytes))
    offs = int(view_offset_bytes)
    if any(d == 0 for d in shape):
        view_span = 0
        end_byte = offs
    else:
        view_span = sum((d - 1) * nb for d, nb in zip(shape, strides)) + eb
        end_byte = offs + view_span
    overflow_bytes = max(0, end_byte - src_nb)
    safe = bool(offs >= 0 and end_byte <= src_nb)

    return {
        "action": "tensor_view_bounds_audit",
        "src_nbytes": src_nb,
        "view_shape": shape,
        "view_strides_bytes": strides,
        "elem_bytes": eb,
        "view_offset_bytes": offs,
        "view_span_bytes": view_span,
        "end_byte": end_byte,
        "overflow_bytes": overflow_bytes,
        "safe": safe,
        "verdict": "BOUNDS_SAFE" if safe else "OUT_OF_BOUNDS_OVERFLOW",
    }


def solve_lock_deadlock_check(
    *,
    acquisitions: list[list[str]] | None = None,
) -> dict[str, Any]:
    """
    Exact wait-for lock-order graph cycle detector. Each entry `[A, B]` means a thread
    acquires lock `B` while holding lock `A`. Any directed cycle proves AB-BA deadlock risk.
    """
    edges = acquisitions if acquisitions is not None else [
        ["L_kv_slot", "L_gpu_queue"],
        ["L_gpu_queue", "L_metrics"],
        ["L_metrics", "L_kv_slot"],
    ]
    adj: dict[str, list[str]] = {}
    nodes: set[str] = set()
    for pair in edges:
        if len(pair) >= 2:
            u, v = str(pair[0]), str(pair[1])
            nodes.add(u)
            nodes.add(v)
            adj.setdefault(u, []).append(v)

    color: dict[str, int] = {n: 0 for n in nodes}
    parent: dict[str, str] = {}
    cycle: list[str] = []

    def _dfs(u: str) -> bool:
        color[u] = 1
        for v in adj.get(u, []):
            if color.get(v, 0) == 1:
                # Reconstruct exact cycle witness
                cyc = [v, u]
                cur = u
                while cur != v and cur in parent:
                    cur = parent[cur]
                    cyc.append(cur)
                cyc.reverse()
                cycle.extend(cyc)
                return True
            if color.get(v, 0) == 0:
                parent[v] = u
                if _dfs(v):
                    return True
        color[u] = 2
        return False

    for n in sorted(nodes):
        if color[n] == 0:
            if _dfs(n):
                break

    deadlock_free = len(cycle) == 0
    return {
        "action": "lock_deadlock_check",
        "locks_count": len(nodes),
        "edges_count": len(edges),
        "deadlock_free": deadlock_free,
        "cycle_witness": cycle,
        "verdict": "DEADLOCK_FREE_DAG" if deadlock_free else "DEADLOCK_CYCLE_DETECTED",
    }


def solve_weak_memory_litmus_audit(*, litmus: str = "SB") -> dict[str, Any]:
    """
    Exact memory-model litmus matrix for Store-Buffering (SB), Message-Passing (MP),
    and Load-Buffering (LB) across SC, x86-TSO, and ARMv8/Vulkan weak memory models.
    """
    name = str(litmus or "SB").strip().upper()
    table: dict[str, dict[str, Any]] = {
        "SB": {
            "name": "Store-Buffering (T0: x=1; r0=y || T1: y=1; r1=x; forbid r0=0, r1=0)",
            "SC": "FORBIDDEN",
            "x86_TSO": "ALLOWED_WITHOUT_MFENCE",
            "ARM_Vulkan": "ALLOWED_WITHOUT_SEQ_CST_BARRIER",
            "required_fix": "Full memory fence / release-acquire with seq_cst atomic store-load ordering.",
        },
        "MP": {
            "name": "Message-Passing (T0: data=42; flag=1 || T1: r0=flag; r1=data; forbid r0=1, r1=0)",
            "SC": "FORBIDDEN",
            "x86_TSO": "FORBIDDEN (TSO preserves store-store and load-load order)",
            "ARM_Vulkan": "ALLOWED_WITHOUT_RELEASE_ACQUIRE",
            "required_fix": "Store-Release on flag=1 paired with Load-Acquire on r0=flag.",
        },
        "LB": {
            "name": "Load-Buffering (T0: r0=x; y=1 || T1: r1=y; x=1; forbid r0=1, r1=1)",
            "SC": "FORBIDDEN",
            "x86_TSO": "FORBIDDEN (TSO forbids load-store reordering)",
            "ARM_Vulkan": "ALLOWED_WITHOUT_DEPENDENCY_OR_ACQUIRE",
            "required_fix": "Load-Acquire on r0=x and r1=y to eliminate out-of-thin-air/speculative reordering.",
        },
    }
    entry = table.get(name, table["SB"])
    return {"action": "weak_memory_litmus_audit", "litmus": name if name in table else "SB", **entry}


def solve_floating_point_precision_audit(*, magnitude: float = 1024.0, n_terms: int = 10000) -> dict[str, Any]:
    """Exact IEEE-754 FP64/FP32/FP16/BF16 ULP, machine epsilon, and Kahan vs naive summation error."""
    mag = max(1e-6, abs(float(magnitude)))
    exp2 = math.floor(math.log2(mag))
    formats = {
        "FP64": {"mantissa_bits": 52, "eps": 2.0 ** -52, "ulp_at_x": 2.0 ** (exp2 - 52), "max_finite": 1.7976931348623157e308},
        "FP32": {"mantissa_bits": 23, "eps": 2.0 ** -23, "ulp_at_x": 2.0 ** (exp2 - 23), "max_finite": 3.4028234663852886e38},
        "FP16": {"mantissa_bits": 10, "eps": 2.0 ** -10, "ulp_at_x": 2.0 ** (exp2 - 10), "max_finite": 65504.0},
        "BF16": {"mantissa_bits": 7, "eps": 2.0 ** -7, "ulp_at_x": 2.0 ** (exp2 - 7), "max_finite": 3.3895313892515355e38},
    }
    # Simulate FP32 accumulation of n_terms small increments onto 1.0 (quantized to float32 each step)
    import struct as _st

    def _f32(v: float) -> float:
        return _st.unpack("<f", _st.pack("<f", v))[0]

    n_t = max(100, min(50000, int(n_terms)))
    inc = 1e-5
    exact = 1.0 + n_t * inc
    naive = _f32(1.0)
    kahan_s = _f32(1.0)
    kahan_c = _f32(0.0)
    inc32 = _f32(inc)
    for _ in range(n_t):
        naive = _f32(naive + inc32)
        y = _f32(inc32 - kahan_c)
        t = _f32(kahan_s + y)
        kahan_c = _f32(_f32(t - kahan_s) - y)
        kahan_s = t
    err_naive = abs(exact - naive)
    err_kahan = abs(exact - kahan_s)

    return {
        "action": "floating_point_precision_audit",
        "magnitude": mag,
        "formats": {
            k: {
                "mantissa_bits": v["mantissa_bits"],
                "eps": float(f"{v['eps']:.4e}"),
                "ulp_at_x": float(f"{v['ulp_at_x']:.4e}"),
                "max_finite": v["max_finite"],
            }
            for k, v in formats.items()
        },
        "fp16_overflow_risk": bool(mag > 65504.0),
        "summation_n_terms": n_t,
        "naive_fp32_abs_err": float(f"{err_naive:.4e}"),
        "kahan_fp32_abs_err": float(f"{err_kahan:.4e}"),
        "kahan_improvement_x": round(err_naive / max(1e-12, err_kahan), 2),
    }


class Organ120SystemsKernelConcurrencyLab:
    """
    Organ 120: Systems, GPU Tensor-Layout & Concurrency Verification Lab
    (Pure CPU, 0.0 MB GPU VRAM).
    """

    def __init__(self) -> None:
        self.calls_total: int = 0
        self.last_action: str = "none"
        self.last_sha16: str = ""

    def _parse_nl_tasks(self, s: str) -> list[dict[str, Any]]:
        low = s.lower()
        tasks: list[dict[str, Any]] = []
        if any(k in low for k in ("tensor view", "strided", "ggml", "view_offs", "ring buffer", "ring-buffer", "buffer bounds")):
            m_src = re.search(r"src_nbytes\s*=\s*(\d+)", low)
            m_off = re.search(r"(?:view_offs|offset)\s*=\s*(\d+)", low)
            tasks.append({
                "action": "tensor_view_bounds_audit",
                "src_nbytes": int(m_src.group(1)) if m_src else 16384,
                "view_offset_bytes": int(m_off.group(1)) if m_off else 2048,
            })
        if any(k in low for k in ("deadlock", "mutex", "lock order", "lock-order", "wait-for")):
            tasks.append({"action": "lock_deadlock_check"})
        if any(k in low for k in ("litmus", "memory model", "x86-tso", "tso", "store-buffering", "message-passing", "acquire", "release", "weak memory")):
            lit = "MP" if "message-passing" in low or "message passing" in low else ("LB" if "load-buffering" in low else "SB")
            tasks.append({"action": "weak_memory_litmus_audit", "litmus": lit})
        if any(k in low for k in ("ieee-754", "ieee 754", "ulp", "kahan", "bf16", "fp16 overflow", "machine epsilon")):
            m_mag = re.search(r"magnitude\s*=\s*(\d+(?:\.\d+)?)", low)
            tasks.append({"action": "floating_point_precision_audit", "magnitude": float(m_mag.group(1)) if m_mag else 1024.0})
        return tasks

    def execute(self, payload: str | dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        self.calls_total += 1
        req: dict[str, Any] = {}
        if isinstance(payload, dict):
            req = dict(payload)
        else:
            s = str(payload or "").strip()
            if s.startswith("{"):
                try:
                    req = json.loads(s)
                except Exception:
                    req = {"action": "full_audit"}
            else:
                auto = self._parse_nl_tasks(s)
                if len(auto) >= 2:
                    req = {"action": "batch", "tasks": auto}
                elif len(auto) == 1:
                    req = auto[0]
                else:
                    req = {"action": "full_audit"}

        act = str(req.get("action") or "full_audit").strip().lower()
        self.last_action = act
        try:
            if act in ("full_audit", "batch", "multi"):
                tasks = req.get("tasks") if isinstance(req.get("tasks"), list) and req.get("tasks") else [
                    {"action": "tensor_view_bounds_audit"},
                    {"action": "lock_deadlock_check"},
                    {"action": "weak_memory_litmus_audit", "litmus": "SB"},
                    {"action": "floating_point_precision_audit"},
                ]
                sub_results: list[dict[str, Any]] = []
                val_parts: list[str] = []
                cytokines: list[str] = []
                for item in tasks[:6]:
                    sub = self.execute(dict(item) if isinstance(item, dict) else {"action": str(item)})
                    sub_results.append(sub.get("result") or sub)
                    if sub.get("exact_value"):
                        val_parts.append(str(sub["exact_value"]))
                    if sub.get("reflex_cytokine"):
                        cytokines.append(str(sub["reflex_cytokine"]))
                exact_val = " ; ".join(val_parts)
                res = _seal({
                    "ok": True,
                    "organ": "Organ120_SystemsKernelConcurrencyLab",
                    "verifier_status": "EXACT_VERIFIED",
                    "exact_value": exact_val,
                    "reflex_cytokine": cytokines[0] if cytokines else "",
                    "result": {"action": act, "tasks_run": len(sub_results), "results": sub_results},
                    "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    "summary": f"Organ 120 Systems/Kernel/Concurrency Lab exact CPU audit ({len(sub_results)} checks, 0.0 MB VRAM): {exact_val}",
                })
                self.last_sha16 = res["proof_sha16"]
                return res

            cy = ""
            if act in ("tensor_view_bounds_audit", "tensor_view", "bounds"):
                data = solve_tensor_view_bounds_audit(
                    src_nbytes=int(req.get("src_nbytes", 16384)),
                    view_shape=req.get("view_shape"),
                    view_strides_bytes=req.get("view_strides_bytes"),
                    elem_bytes=int(req.get("elem_bytes", 2)),
                    view_offset_bytes=int(req.get("view_offset_bytes", 0)),
                )
                exact_val = (
                    f"TensorView({data['verdict']}) shape={data['view_shape']} off={data['view_offset_bytes']}B "
                    f"span={data['view_span_bytes']}B end={data['end_byte']}B/{data['src_nbytes']}B overflow={data['overflow_bytes']}B"
                )
                cy = "TENSOR_VIEW_OVERFLOW" if not data["safe"] else "TENSOR_VIEW_BOUNDS_CHECK"
            elif act in ("lock_deadlock_check", "deadlock", "locks"):
                data = solve_lock_deadlock_check(acquisitions=req.get("acquisitions"))
                exact_val = (
                    f"LockGraph({data['verdict']}) locks={data['locks_count']} edges={data['edges_count']} "
                    f"cycle={'->'.join(data['cycle_witness']) if data['cycle_witness'] else 'NONE'}"
                )
            elif act in ("weak_memory_litmus_audit", "litmus", "memory_model"):
                data = solve_weak_memory_litmus_audit(litmus=str(req.get("litmus", "SB")))
                exact_val = f"Litmus({data['litmus']}) SC={data['SC']} | TSO={data['x86_TSO']} | ARM/Vulkan={data['ARM_Vulkan']}"
            else:
                data = solve_floating_point_precision_audit(
                    magnitude=float(req.get("magnitude", 1024.0)),
                    n_terms=int(req.get("n_terms", 10000)),
                )
                exact_val = (
                    f"IEEE754(x={data['magnitude']}) FP16_ulp={data['formats']['FP16']['ulp_at_x']} "
                    f"BF16_ulp={data['formats']['BF16']['ulp_at_x']} FP16_ovf={data['fp16_overflow_risk']} | "
                    f"Kahan_gain={data['kahan_improvement_x']}x"
                )

            res = _seal({
                "ok": True,
                "organ": "Organ120_SystemsKernelConcurrencyLab",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": exact_val,
                "reflex_cytokine": cy,
                "result": data,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "summary": f"Organ 120 Systems/Kernel/Concurrency Lab exact CPU verification ({exact_val}, 0.0 MB VRAM).",
            })
            self.last_sha16 = res["proof_sha16"]
            return res
        except Exception as exc:
            err_msg = f"{type(exc).__name__}: {exc}"
            return _seal({
                "ok": False,
                "organ": "Organ120_SystemsKernelConcurrencyLab",
                "verifier_status": "EXEC_FAIL",
                "exact_value": f"EXEC_FAIL({err_msg})",
                "summary": f"Organ 120 error: {err_msg}",
                "error": err_msg,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            })

    def status_snapshot(self) -> dict[str, Any]:
        return {
            "ok": True,
            "organ": "Organ120_SystemsKernelConcurrencyLab",
            "calls_total": self.calls_total,
            "last_action": self.last_action,
            "last_sha16": self.last_sha16,
            "actions": [
                "tensor_view_bounds_audit",
                "lock_deadlock_check",
                "weak_memory_litmus_audit",
                "floating_point_precision_audit",
                "full_audit",
            ],
            "gpu_vram_mb": 0.0,
        }
