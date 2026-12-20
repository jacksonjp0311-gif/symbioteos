#!/usr/bin/env python3
"""
SymbioteOS v3.0 Safe-GPU Flagship Workstation (`http://127.0.0.1:8789`)
=======================================================================
HARDWARE-SAFE SINGLE-GPU-OWNER ARCHITECTURE (Zero Vulkan/ROCm Driver Contention!):
  - GPU OWNER (100% Exclusive): `Qwen4-35B-A3B` (55.5B total, 3B active MoE) via
    native C++ `llama-server.exe` (`~35-45 tok/s` streaming, `-c 4096 -np 1`, exact
    proven flags from Papers V..XII!).
  - PYTHON / PYTORCH LOCKED STRICTLY TO CPU (`torch.device("cpu")`, zero GPU allocs!):
      * `ncpu_law18_mpu_15slot_55b_v2.pt` (`2.2 MB`, probes live `Qwen4-55.5B` `/embedding`)
      * `Mamba-130M` (Pure SSM, `~0.5 GB` RAM, runs in ~30 ms on CPU!) + 10-slot MPU
        for REAL Transformer (`55.5B`) <-> SSM (`130M`) cross-species telemetry!
      * Organ 16 (Sandboxed Python Execution)
      * Organ 17 (Exact SAT/CSP & UNSAT Contradiction Solver)
      * Organ 18 (Functional Metacognitive Self-Awareness & Honest Abstention)
      * Organ 19 (AI-Synthesized Directed Graph Dijkstra)
      * Organ 20 (AI-Synthesized 3D SE(3) Rigid-Body Kinematics)
      * Working Memory DAG (Live Merkle SHA-256 chain) & Live Qwen4 Organ Genesis!

Never mixes PyTorch ROCm/HIP GPU allocations with `llama-server.exe`!
"""
from __future__ import annotations

import atexit
import base64
import hashlib
import http.server
import json
import math
import os
import re
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

# HARD SAFETY LOCK: Python/PyTorch NEVER touches GPU while llama-server owns Qwen4-55.5B!
os.environ["HIP_VISIBLE_DEVICES"] = ""
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["ROCR_VISIBLE_DEVICES"] = ""

import numpy as np
import torch
import torch.nn.functional as F
from transformers import AutoTokenizer, MambaForCausalLM

# Optimal AVX-512 BF16 thread count on Zen 5 CPU (140x faster than fp32/16-thread: 40.7ms vs 5695ms!)
torch.set_num_threads(4)

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from symbioteos.agents import EndosymbioticMissionEngine
from symbioteos.qr_codec import decode_qr_png_to_organ, encode_organ_to_qr_png
from symbioteos.workspace_agent import SandboxedWorkspaceAgent, mine_blindspot_clusters
from symbioteos.core.ncpu_coprocessor import Law18OODHypersphereMPU, SandboxedPythonExecCoprocessor
from symbioteos.core.organ17_sat_csp import ExactConstraintSATCoprocessor
from symbioteos.core.organ18_metacognition import (
    MetacognitiveSelfModelOrgan,
    MetacognitiveSignals,
    SelfCapabilityEntry,
    SelfCapabilityMatrix,
)
from symbioteos.core.organ_genesis import ExactDirectedGraphCoprocessor, ExactSE3KinematicsCoprocessor
from symbioteos.core.working_memory_dag import WorkingMemoryDAG

SYMB_DIR = Path(r"<LOCAL_HOME>\.gemini\antigravity\scratch\symbiote-ai-v1")
QWEN4_SRV_EXE = r"<LOCAL_HOME>\PEGASUS\runtime\llama-qwen4-b12977\llama-server.exe"
_CORTEX_V2_GGUF = Path(r"<LOCAL_HOME>\.gemini\antigravity\scratch\qwen4-cortex-v2\hf_release\gguf\Qwen4-35B-A3B-CORTEX-v2-Q4_K_M-00001-of-00003.gguf")
_BASE_QWEN4_GGUF = Path(r"<LOCAL_HOME>\.gemini\antigravity\scratch\qwen4-cortex-v1\work\Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf")
QWEN4_GGUF = _CORTEX_V2_GGUF if _CORTEX_V2_GGUF.exists() else _BASE_QWEN4_GGUF
QWEN4_HOST_LABEL = "Qwen4-55.5B-CORTEX-v2" if QWEN4_GGUF == _CORTEX_V2_GGUF else "Qwen4-55.5B"
QWEN4_PORT = 18790

MPU_55B_PATH = SYMB_DIR / "sockets_v2" / "qwen4_55b" / "ncpu_law18_mpu_15slot_55b_v2.pt"
MPU_MAMBA_PATH = SYMB_DIR / "sockets" / "mamba_130m" / "law18_mpu_10slot.pt"
MPU_MAMBA370_PATH = SYMB_DIR / "sockets" / "mamba_370m" / "law24_mpu_15slot.pt"
ORGANS_LIB_DIR = SYMB_DIR / "organs_library"
ORGANS_MANIFEST = ORGANS_LIB_DIR / "manifest.json"
MEMORY_DIR = SYMB_DIR / "memory"
SESSIONS_PATH = MEMORY_DIR / "sessions.json"
MERKLE_LEDGER_PATH = MEMORY_DIR / "merkle_ledger.jsonl"
SEMANTIC_MEM_PATH = MEMORY_DIR / "semantic_memory.json"
CALIBRATION_LOG_PATH = MEMORY_DIR / "calibration_log.json"
INTENT_LOG_PATH = MEMORY_DIR / "intent_log.json"

HOST = "127.0.0.1"
PORT = 8789
PORTAL_HTML_PATH = Path(__file__).resolve().parent / "portal" / "index.html"

SLOT_NAMES_15 = [
    "QuietChat", "DyckStack", "SE2_Nav", "Z2_WebOfLies", "Sinf_Track",
    "BoolEval", "ArithEval", "IntervalB24", "ObjCount", "PosetCSP",
    "DateCalc", "WordSort", "MultiStep", "Organ16_Py", "Organ17_CSP",
]

SYSTEM_PROMPT = (
    "You are Symbiote (SymbioteOS v9.0 / SymbioteAI v9.0), a living multi-species causal cognitive OS built by James Jackson "
    "in the CORTEX and SymbioteOS research program (Papers I through XVI). "
    "Two orthogonal neural species run concurrently in hardware-safe exclusive-GPU mode: "
    "(1) Qwen4-55.5B-CORTEX-v2 (3B-active MoE via native C++ llama-server exclusively on GPU, -c 16384 -np 2 = 8,192 tokens/slot, "
    "768t bounded System-2 reasoning, paired with its 15-slot Law 24 MPU), and "
    "(2) an air-gapped CPU AVX-512 BF16 Mamba State-Space sentinel (Mamba-370M 104ms / 0.9875 OOD AUROC with balanced temperature-scaled Law 25 MPU, or Mamba-130M 45ms, 0 MB GPU VRAM). "
    "Both feed harmonized Law 25 telemetry into Organ 18 and Organ 30 (Deterministic Telemetry Consistency Auditor), alongside Organ 16 (AST Python Sandbox), "
    "Organ 17 (Exact SAT/CSP & UNSAT), Organ 19 (Dijkstra), Organ 20 (3D SE(3)), permanent OBP-QR-1.0 Organs 21..29+, "
    "read-only Workspace inspection tools, and a tamper-evident Merkle SHA-256 Working Memory DAG. "
    "Speak clearly, concisely, and with brutal scientific honesty. Never claim biological sentience, consciousness, or human feelings. "
    "Never use em-dashes or raw LaTeX delimiters. When citing your live state, read the attached [LIVE CROSS-SPECIES TELEMETRY] block: "
    "`raw_margin` is un-clamped (tau - cos_sim); Law 25 uses a smooth CAUTION hysteresis band (margin [-0.08, -0.02], shift [0.25, 0.45]) and hard VERIFY "
    "only on real excursions (margin < -0.08, shift > 0.45, or harmonized_agree < 0.35). `calibrated_p` uses Empirical Bayes shrinkage plus a coverage-eligibility cap. "
    "You may invoke `<organ_call name=\"Organ30_TelemetryAudit\">audit</organ_call>` to deterministically audit your own telemetry & Merkle chain. "
    "Trust verified organ receipts strictly, and refuse to confabulate when Organ 18 flags UNSAT."
)


def _load_mpu_cpu_with_meta(path: Path, d_in: int, n_slots: int) -> tuple[Law18OODHypersphereMPU | None, dict[str, Any]]:
    if not path.exists():
        return None, {}
    mpu = Law18OODHypersphereMPU(d_in=d_in, n_slots=n_slots, hidden=256)
    obj = torch.load(path, map_location="cpu", weights_only=False)
    mpu.load_state_dict(obj["state_dict"], strict=True)
    mpu.eval()
    return mpu, obj


def _load_mpu_cpu(path: Path, d_in: int, n_slots: int) -> Law18OODHypersphereMPU | None:
    mpu, _ = _load_mpu_cpu_with_meta(path, d_in, n_slots)
    return mpu


def _empirical_cdf_rank(val: float, ref_sorted: list[float]) -> float:
    if not ref_sorted:
        return max(0.0, min(1.0, float(val)))
    lo, hi = 0, len(ref_sorted)
    while lo < hi:
        mid = (lo + hi) // 2
        if ref_sorted[mid] <= val:
            lo = mid + 1
        else:
            hi = mid
    return lo / len(ref_sorted)


def _probe_mpu_cpu(mpu: Law18OODHypersphereMPU | None, h_last: torch.Tensor, temperature: float = 1.0) -> dict[str, Any]:
    if mpu is None:
        return {
            "slot_id": 0, "slot_name": "QuietChat", "prob": 1.0, "quiet_prob": 1.0,
            "cos_sim": 0.0, "cos_margin": 0.15, "nearest_organ": "None",
        }
    with torch.no_grad():
        h = h_last.float().cpu().unsqueeze(0)
        logits = mpu(h) / max(0.2, float(temperature))
        probs = F.softmax(logits, dim=-1)[0]
        top_p, top_s = probs.max(dim=-1)
        s_idx = int(top_s.item())
        p_val = float(top_p.item())
        quiet_p = float(probs[0].item())
        h_n = F.normalize(h, dim=-1)
        c_act = mpu.centroids[1:]
        tau_act = mpu.radii_tau[1:]
        sims = (h_n @ c_act.t())[0].clamp(-1.0, 1.0)
        best_rel = int(sims.argmax().item())
        best_organ_idx = best_rel + 1
        nearest_organ = SLOT_NAMES_15[best_organ_idx] if best_organ_idx < len(SLOT_NAMES_15) else f"Slot{best_organ_idx}"
        best_cos = float(sims[best_rel].item())
        best_tau = float(tau_act[best_rel].item())
        if s_idx == 0:
            cos_margin = round(float(best_tau - best_cos), 4)
        else:
            s_cos = float((h_n @ mpu.centroids[s_idx].unsqueeze(-1)).item())
            s_tau = float(mpu.radii_tau[s_idx].item())
            cos_margin = round(float(s_cos - s_tau), 4)
            best_cos = s_cos
            nearest_organ = SLOT_NAMES_15[s_idx] if s_idx < len(SLOT_NAMES_15) else f"Slot{s_idx}"
        sname = SLOT_NAMES_15[s_idx] if s_idx < len(SLOT_NAMES_15) else f"Slot{s_idx}"
        return {
            "slot_id": s_idx,
            "slot_name": sname,
            "prob": round(p_val, 4),
            "quiet_prob": round(quiet_p, 4),
            "cos_sim": round(best_cos, 4),
            "cos_margin": cos_margin,
            "nearest_organ": nearest_organ,
        }


def _next_token_confidence(logits_1d: torch.Tensor) -> float:
    probs = F.softmax(logits_1d.float(), dim=-1)
    top_p, _ = torch.topk(probs, k=min(64, probs.numel()))
    top_p = top_p / top_p.sum().clamp_min(1e-12)
    ent = float(-(top_p * top_p.clamp_min(1e-12).log()).sum().item())
    max_ent = math.log(float(top_p.numel()))
    return round(max(0.05, min(0.995, 1.0 - (ent / max_ent))), 4)


class Qwen4ExclusiveGPURuntime:
    """Sole GPU owner: native C++ llama-server.exe with exact proven flags from Papers V..XII."""

    def __init__(self, port: int = QWEN4_PORT) -> None:
        self.port = int(port)
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.proc: subprocess.Popen[Any] | None = None
        self.log_f: Any = None
        self.available = False
        self.lock = threading.Lock()

    def _is_healthy(self) -> bool:
        try:
            with urllib.request.urlopen(f"{self.base_url}/health", timeout=2) as r:
                return json.loads(r.read().decode("utf-8")).get("status") == "ok"
        except Exception:
            return False

    def start(self) -> bool:
        if self._is_healthy():
            print(f"[Qwen4-55.5B GPU] Reusing healthy llama-server on port {self.port}", flush=True)
            self.available = True
            return True
        if not Path(QWEN4_SRV_EXE).exists() or not QWEN4_GGUF.exists():
            raise FileNotFoundError(f"Missing Qwen4 binary or GGUF: {QWEN4_SRV_EXE} / {QWEN4_GGUF}")
        t0 = time.perf_counter()
        log_path = Path(tempfile.gettempdir()) / f"symbiote_qwen4_safe_{self.port}.log"
        self.log_f = open(log_path, "w", encoding="utf-8")
        cmd = [
            QWEN4_SRV_EXE,
            "-m", str(QWEN4_GGUF),
            "--port", str(self.port),
            "--host", "127.0.0.1",
            "-ngl", "99",
            "-c", "16384",
            "-np", "2",
            "--cache-reuse", "256",
            "-ctk", "q8_0",
            "-ctv", "q8_0",
            "-b", "2048",
            "-ub", "512",
            "--flash-attn", "on",
            "--embeddings",
            "--pooling", "last",
            "--embd-normalize", "-1",
            "--reasoning-format", "deepseek",
            "--reasoning-budget", "768",
        ]
        print(f"[{QWEN4_HOST_LABEL} GPU] Starting SymbioteOS v9.0 llama-server (-c 16384 -np 2 = 8192/slot, q8_0 KV, budget=768) on port {self.port}...", flush=True)
        self.proc = subprocess.Popen(cmd, stdout=self.log_f, stderr=subprocess.STDOUT)
        atexit.register(self.stop)
        for _ in range(120):
            if self.proc.poll() is not None:
                raise RuntimeError(f"llama-server exited early (rc={self.proc.returncode}). Log: {log_path}")
            if self._is_healthy():
                self.available = True
                print(f"[Qwen4-55.5B GPU] ONLINE in {time.perf_counter()-t0:.2f}s (Exclusive GPU, ~35+ tok/s)!", flush=True)
                return True
            time.sleep(1.0)
        raise RuntimeError("llama-server timed out waiting for /health")

    def stop(self) -> None:
        if self.proc is not None:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=8)
            except Exception:
                try:
                    self.proc.kill()
                except Exception:
                    pass
            self.proc = None
        if self.log_f is not None:
            try:
                self.log_f.close()
            except Exception:
                pass
            self.log_f = None

    def embed_last(self, text: str) -> np.ndarray | None:
        try:
            with self.lock:
                req = urllib.request.Request(
                    f"{self.base_url}/embedding",
                    data=json.dumps({"content": text}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(req, timeout=20) as r:
                    data = json.loads(r.read().decode("utf-8"))
            emb = data[0]["embedding"]
            if isinstance(emb[0], list):
                emb = emb[0]
            return np.asarray(emb[:2048], dtype=np.float32)
        except Exception as e:
            print(f"[Qwen4-55.5B GPU] embed warning: {e}", flush=True)
            return None

    def stream_chat(
        self,
        messages: list[dict[str, str]],
        max_tokens: int = 1536,
        temperature: float = 0.55,
        enable_thinking: bool = False,
    ):
        body = {
            "messages": messages,
            "max_tokens": int(max_tokens),
            "temperature": float(temperature),
            "stream": True,
            "chat_template_kwargs": {"enable_thinking": bool(enable_thinking)},
        }
        req = urllib.request.Request(
            f"{self.base_url}/v1/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with self.lock:
            resp = urllib.request.urlopen(req, timeout=240)
            try:
                for raw_line in resp:
                    line = raw_line.decode("utf-8", errors="replace").strip()
                    if not line.startswith("data:"):
                        continue
                    payload_str = line[5:].strip()
                    if payload_str == "[DONE]":
                        break
                    try:
                        chunk = json.loads(payload_str)
                        delta = chunk["choices"][0].get("delta", {})
                        r_piece = delta.get("reasoning_content")
                        if r_piece:
                            yield ("thought", r_piece)
                        c_piece = delta.get("content")
                        if c_piece:
                            yield ("token", c_piece)
                    except Exception:
                        continue
            finally:
                try:
                    resp.close()
                except Exception:
                    pass

    def complete_once(self, messages: list[dict[str, str]], max_tokens: int = 420, temperature: float = 0.0) -> str:
        body = {
            "messages": messages,
            "max_tokens": int(max_tokens),
            "temperature": float(temperature),
            "stream": False,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        req = urllib.request.Request(
            f"{self.base_url}/v1/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with self.lock:
            with urllib.request.urlopen(req, timeout=120) as r:
                d = json.loads(r.read().decode("utf-8"))
        return (d["choices"][0]["message"].get("content") or "").strip()


class SymbioteSafeFlagshipEngine:
    def __init__(self) -> None:
        self.cpu_lock = threading.Lock()
        self.ready = False
        self.load_sec = 0.0

        self.org16 = SandboxedPythonExecCoprocessor(timeout_sec=2.0)
        self.org17 = ExactConstraintSATCoprocessor()
        self.dag = WorkingMemoryDAG()
        self.hop_counter = 0
        self.dag_log: list[dict[str, Any]] = []
        self.sleep_harvest: list[dict[str, Any]] = []
        self.genesis_organs: list[dict[str, Any]] = []
        self.turn_history: list[dict[str, Any]] = []
        self.sessions: list[dict[str, Any]] = []
        self.semantic_memories: list[dict[str, Any]] = []
        self.calibration_log: list[dict[str, Any]] = []
        self.intent_log: list[dict[str, Any]] = []
        self.calibrated_bin_map: dict[int, float] = {}
        self.calibrated_bin_counts: dict[int, int] = {}
        self.last_turn_telemetry: dict[str, Any] = {}
        self.mem_lock = threading.Lock()
        self.mission_engine = EndosymbioticMissionEngine(self)
        ws_root = Path(os.environ.get("SYMBIOTE_WORKSPACE", str(REPO)))
        self.workspace_agent = SandboxedWorkspaceAgent(ws_root)
        # Default to Paper XIV Pareto Sweet Spot Mamba-370M when Law 25 MPU is present!
        default_mamba = "state-spaces/mamba-370m-hf" if MPU_MAMBA370_PATH.exists() else "state-spaces/mamba-130m-hf"
        self.mamba_model_id = os.environ.get("SYMBIOTE_MAMBA_MODEL", default_mamba)
        self.mamba_anchor_layer = 46 if "370m" in self.mamba_model_id else 21
        self.mamba_shift_scale = 3.6 if "370m" in self.mamba_model_id else 1.0
        self.mamba_mpu_temp = 1.0
        self.mamba_chat_ref: list[float] = []

        cap = SelfCapabilityMatrix("symbiote_v3_qwen4_mamba_safe")
        cap.register(SelfCapabilityEntry("GeneralChat", 0.96, 0.96, False, "qwen4_55b_gpu"))
        cap.register(SelfCapabilityEntry("Organ16_PythonExec", 0.52, 0.99, True, "organ16"))
        cap.register(SelfCapabilityEntry("Organ17_SAT_CSP", 0.62, 0.99, True, "organ17"))
        cap.register(SelfCapabilityEntry("Organ19_DirectedGraph", 0.033, 1.00, True, "organ19_genesis"))
        cap.register(SelfCapabilityEntry("Organ20_SE3Kinematics", 0.067, 1.00, True, "organ20_genesis"))
        self.org18 = MetacognitiveSelfModelOrgan(cap)

        self.qwen4 = Qwen4ExclusiveGPURuntime(QWEN4_PORT)
        self._load_genesis_library()
        self._load_persistent_memory()
        self._load()

    def _load_persistent_memory(self) -> None:
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)
        if SESSIONS_PATH.exists():
            try:
                data = json.loads(SESSIONS_PATH.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    self.sessions = data[-60:]
            except Exception as e:
                print(f"[Memory] Sessions load warning: {e}", flush=True)
        if SEMANTIC_MEM_PATH.exists():
            try:
                data = json.loads(SEMANTIC_MEM_PATH.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    self.semantic_memories = data[-200:]
            except Exception as e:
                print(f"[Memory] Semantic memory load warning: {e}", flush=True)
        if CALIBRATION_LOG_PATH.exists():
            try:
                data = json.loads(CALIBRATION_LOG_PATH.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    self.calibration_log = data[-400:]
            except Exception as e:
                print(f"[Memory] Calibration log load warning: {e}", flush=True)
        if INTENT_LOG_PATH.exists():
            try:
                data = json.loads(INTENT_LOG_PATH.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    self.intent_log = data[-400:]
            except Exception as e:
                print(f"[Memory] Intent log load warning: {e}", flush=True)
        if MERKLE_LEDGER_PATH.exists():
            try:
                for ln in MERKLE_LEDGER_PATH.read_text(encoding="utf-8").splitlines():
                    ln = ln.strip()
                    if not ln:
                        continue
                    rec = json.loads(ln)
                    self.hop_counter += 1
                    hop_id = f"hop_{self.hop_counter}"
                    prev = [f"hop_{self.hop_counter - 1}"] if self.hop_counter > 1 else []
                    self.dag.record_hop(hop_id, rec["organ"], prev, rec["query"][:72], rec["result"][:96])
                    root = self.dag.summary()["root_hash"]
                    self.dag_log.append({
                        "hop": self.hop_counter,
                        "organ": rec["organ"],
                        "result": rec["result"][:96],
                        "kind": rec.get("kind", "ORGAN"),
                        "root": root[:12],
                    })
                if self.hop_counter:
                    print(f"[Memory] Replayed {self.hop_counter} persistent Merkle DAG hop(s) | valid={self.dag.verify_merkle_chain()}", flush=True)
            except Exception as e:
                print(f"[Memory] Merkle ledger replay warning: {e}", flush=True)

    def _save_sessions(self) -> None:
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)
        SESSIONS_PATH.write_text(json.dumps(self.sessions[-60:], indent=2), encoding="utf-8")

    def _save_semantic_memories(self) -> None:
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)
        SEMANTIC_MEM_PATH.write_text(json.dumps(self.semantic_memories[-200:]), encoding="utf-8")

    def record_calibration_outcome(self, p_pred: float, outcome: int, coverage: str, cross_state: str, label: str) -> None:
        entry = {
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
            "p_pred": round(float(p_pred), 4),
            "outcome": int(1 if outcome else 0),
            "coverage": str(coverage),
            "cross_state": str(cross_state),
            "label": str(label)[:72],
        }
        with self.mem_lock:
            self.calibration_log.append(entry)
            self.calibration_log = self.calibration_log[-400:]
            MEMORY_DIR.mkdir(parents=True, exist_ok=True)
            CALIBRATION_LOG_PATH.write_text(json.dumps(self.calibration_log, indent=2), encoding="utf-8")

    def get_calibration_stats(self) -> dict[str, Any]:
        pts = self.calibration_log
        n = len(pts)
        if n == 0:
            return {"n": 0, "accuracy": None, "mean_p": None, "ece": None, "recent": []}
        acc = sum(p["outcome"] for p in pts) / n
        mean_p = sum(p["p_pred"] for p in pts) / n
        # 4-bin Empirical Calibration Error (ECE)
        bins: list[list[dict[str, Any]]] = [[], [], [], []]
        for p in pts:
            bi = min(3, max(0, int(p["p_pred"] * 4)))
            bins[bi].append(p)
        ece = 0.0
        bin_stats: list[dict[str, Any]] = []
        ranges = ["0.00-0.25", "0.25-0.50", "0.50-0.75", "0.75-1.00"]
        mids = [0.125, 0.375, 0.625, 0.875]
        for bi, b in enumerate(bins):
            if b:
                b_acc = sum(x["outcome"] for x in b) / len(b)
                b_p = sum(x["p_pred"] for x in b) / len(b)
                ece += (len(b) / n) * abs(b_acc - b_p)
                bin_stats.append({
                    "bin": bi, "range": ranges[bi], "mid": mids[bi],
                    "n": len(b), "mean_p": round(b_p, 4), "accuracy": round(b_acc, 4),
                })
            else:
                bin_stats.append({
                    "bin": bi, "range": ranges[bi], "mid": mids[bi],
                    "n": 0, "mean_p": None, "accuracy": None,
                })
        return {
            "n": n,
            "accuracy": round(acc, 4),
            "mean_p": round(mean_p, 4),
            "ece": round(ece, 4),
            "bins": bin_stats,
            "recent": pts[-12:],
        }

    def calibrate_probability(
        self,
        raw_p: float,
        badge: str,
        has_receipt: bool,
        organ_eligible: bool = False,
        soft_discount: float = 0.0,
    ) -> float:
        """Law 25 Empirical Bayes & Coverage-Eligible Calibration: prevents N=2 over-shrinkage on clean chat."""
        rp = max(0.05, min(0.995, float(raw_p)))
        if has_receipt and badge == "VERIFIED":
            return round(min(0.995, max(0.95, rp)), 4)
        if badge == "ABSTAIN":
            return round(min(0.995, max(0.90, rp)), 4)
        bi = min(3, max(0, int(rp * 4)))
        cal = rp
        if bi in self.calibrated_bin_map:
            n_b = max(1, int(self.calibrated_bin_counts.get(bi, 1)))
            # Empirical Bayes shrinkage: prior weight 12 prevents N=2 from slashing confidence by 30%!
            w_emp = n_b / (n_b + 12.0)
            if not organ_eligible:
                w_emp *= 0.45
            cal = (1.0 - w_emp) * rp + w_emp * self.calibrated_bin_map[bi]
        cal = cal - max(0.0, float(soft_discount))
        if not organ_eligible and badge == "OPEN_CHAT":
            # Coverage-ineligible clean chat: honest unverified cap <= 0.88, max ~10% conservatism haircut!
            floor_p = max(0.55, rp * 0.88)
            return round(max(floor_p, min(0.88, cal)), 4)
        cap = 0.85 if badge == "OPEN_CHAT" else 0.78
        return round(max(0.10, min(cap, cal)), 4)

    def record_intent_outcome(self, p_qwen: float, p_mamba: float, fired: bool, prompt_preview: str) -> None:
        y = 1 if fired else 0
        p_fused = 0.5 * (float(p_qwen) + float(p_mamba))
        entry = {
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
            "p_qwen": round(float(p_qwen), 4),
            "p_mamba": round(float(p_mamba), 4),
            "p_fused": round(p_fused, 4),
            "fired": y,
            "prompt": prompt_preview[:60],
        }
        with self.mem_lock:
            self.intent_log.append(entry)
            self.intent_log = self.intent_log[-400:]
            MEMORY_DIR.mkdir(parents=True, exist_ok=True)
            INTENT_LOG_PATH.write_text(json.dumps(self.intent_log, indent=2), encoding="utf-8")

    def get_intent_stats(self) -> dict[str, Any]:
        pts = self.intent_log
        n = len(pts)
        if n == 0:
            return {"n": 0, "brier_qwen": None, "brier_mamba": None, "brier_fused": None, "organ_fire_rate": None}
        bq = sum((p["p_qwen"] - p["fired"]) ** 2 for p in pts) / n
        bm = sum((p["p_mamba"] - p["fired"]) ** 2 for p in pts) / n
        bf = sum((p["p_fused"] - p["fired"]) ** 2 for p in pts) / n
        rate = sum(p["fired"] for p in pts) / n
        return {
            "n": n,
            "brier_qwen": round(bq, 4),
            "brier_mamba": round(bm, 4),
            "brier_fused": round(bf, 4),
            "organ_fire_rate": round(rate, 4),
        }

    def run_sleep_consolidation(self) -> dict[str, Any]:
        """Law 19 Monotonic Sleep Consolidation (CPU-only): recalibrate Organ 18 bins only if ECE improves."""
        t0 = time.perf_counter()
        pts = list(self.calibration_log)
        n = len(pts)
        if n < 2:
            return {"ok": False, "error": "Need at least 2 verified calibration outcomes before running Sleep Consolidation."}
        before = self.get_calibration_stats()
        ece_before = float(before["ece"] or 0.0)
        # Fit monotonic isotonic-smoothed bin targets (pool adjacent violators on 4 bins)
        bins_pts: list[list[dict[str, Any]]] = [[], [], [], []]
        for p in pts:
            bi = min(3, max(0, int(p["p_pred"] * 4)))
            bins_pts[bi].append(p)
        proposed_map: dict[int, float] = {}
        proposed_counts: dict[int, int] = {}
        last_v = 0.25
        for bi in range(4):
            if bins_pts[bi]:
                est = (sum(x["outcome"] for x in bins_pts[bi]) + 0.5) / (len(bins_pts[bi]) + 1.0)
                est = max(last_v, min(0.98, est))
                proposed_map[bi] = round(est, 4)
                proposed_counts[bi] = len(bins_pts[bi])
                last_v = est

        # Evaluate post-consolidation Empirical Bayes ECE
        ece_after = 0.0
        for bi, b in enumerate(bins_pts):
            if b:
                w_emp = len(b) / (len(b) + 12.0)
                b_acc = sum(x["outcome"] for x in b) / len(b)
                b_p_new = sum((1.0 - w_emp) * x["p_pred"] + w_emp * proposed_map[bi] for x in b) / len(b)
                ece_after += (len(b) / n) * abs(b_acc - b_p_new)
        ece_after = round(ece_after, 4)
        promoted = ece_after <= ece_before + 1e-6
        if promoted:
            self.calibrated_bin_map = proposed_map
            self.calibrated_bin_counts = proposed_counts
            root = self._record_dag_hop(
                "Law19_SleepConsolidation",
                f"N={n} Empirical Bayes recalibrated",
                f"PROMOTED ECE {ece_before:.4f} -> {ece_after:.4f}",
                kind="SLEEP",
            )
        else:
            root = self.dag.summary()["root_hash"]
        return {
            "ok": True,
            "promoted": promoted,
            "n_samples": n,
            "ece_before": ece_before,
            "ece_after": ece_after,
            "ece_delta": round(ece_before - ece_after, 4),
            "calibrated_bin_map": self.calibrated_bin_map,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "dag_hops": self.hop_counter,
            "dag_root": root,
            "dag_valid": self.dag.verify_merkle_chain(),
            "dag_log": self.dag_log[-30:],
        }

    def save_session(self, session_id: str, title: str, messages: list[dict[str, Any]]) -> dict[str, Any]:
        with self.mem_lock:
            now = time.strftime("%Y-%m-%d %H:%M")
            clean_msgs = [
                {"role": str(m.get("role", "user")), "content": str(m.get("content", ""))[:8000]}
                for m in messages[-60:]
                if m.get("role") in ("user", "assistant") and m.get("content")
            ]
            if not title and clean_msgs:
                first_u = next((m["content"] for m in clean_msgs if m["role"] == "user"), "Session")
                title = first_u.strip().splitlines()[0][:54]
            title = (title or "Untitled Session").strip()[:64]
            found = None
            for s in self.sessions:
                if s.get("id") == session_id:
                    found = s
                    break
            if found is None:
                found = {"id": session_id, "title": title, "created_at": now, "updated_at": now, "messages": clean_msgs}
                self.sessions.append(found)
            else:
                found["title"] = title
                found["updated_at"] = now
                found["messages"] = clean_msgs
            self._save_sessions()
            return {"ok": True, "session": found, "sessions": self.list_sessions()}

    def list_sessions(self) -> list[dict[str, Any]]:
        out = []
        for s in reversed(self.sessions[-40:]):
            out.append({
                "id": s["id"],
                "title": s.get("title", "Session"),
                "updated_at": s.get("updated_at", ""),
                "n_messages": len(s.get("messages", [])),
            })
        return out

    def load_session(self, session_id: str) -> dict[str, Any]:
        for s in self.sessions:
            if s.get("id") == session_id:
                return {"ok": True, "session": s}
        return {"ok": False, "error": "Session not found"}

    def delete_session(self, session_id: str) -> dict[str, Any]:
        with self.mem_lock:
            self.sessions = [s for s in self.sessions if s.get("id") != session_id]
            self._save_sessions()
            return {"ok": True, "sessions": self.list_sessions()}

    def add_semantic_memory(self, text: str, tag: str = "pinned") -> dict[str, Any]:
        clean = text.strip()[:600]
        if not clean:
            return {"ok": False, "error": "Empty memory text"}
        emb = self.qwen4.embed_last(clean)
        if emb is None:
            return {"ok": False, "error": "Embedding failed"}
        norm = float(np.linalg.norm(emb))
        if norm > 1e-8:
            emb = emb / norm
        sha = hashlib.sha256(clean.encode("utf-8")).hexdigest()[:12]
        entry = {
            "id": f"mem_{int(time.time() * 1000)}",
            "text": clean,
            "tag": tag,
            "sha": sha,
            "ts": time.strftime("%Y-%m-%d %H:%M"),
            "emb": [round(float(x), 5) for x in emb.tolist()],
        }
        with self.mem_lock:
            self.semantic_memories.append(entry)
            self._save_semantic_memories()
        root = self._record_dag_hop("SemanticMemory", clean[:68], f"PINNED:{sha}", kind="MEMORY")
        return {
            "ok": True,
            "memory": {"id": entry["id"], "text": clean, "tag": tag, "sha": sha, "ts": entry["ts"]},
            "memory_count": len(self.semantic_memories),
            "dag_hops": self.hop_counter,
            "dag_root": root,
            "dag_log": self.dag_log[-30:],
        }

    def _recall_memories(self, q4_emb: np.ndarray | None, top_k: int = 2, min_cos: float = 0.72) -> list[dict[str, Any]]:
        if q4_emb is None or not self.semantic_memories:
            return []
        qn = float(np.linalg.norm(q4_emb))
        if qn < 1e-8:
            return []
        qv = q4_emb / qn
        scored: list[tuple[float, dict[str, Any]]] = []
        for m in self.semantic_memories:
            ev = np.asarray(m.get("emb", []), dtype=np.float32)
            if ev.shape != qv.shape:
                continue
            sim = float(np.dot(qv, ev))
            if sim >= min_cos:
                scored.append((sim, m))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {"text": m["text"], "tag": m.get("tag", "mem"), "sha": m.get("sha", ""), "cos": round(sim, 4)}
            for sim, m in scored[:top_k]
        ]

    def export_genesis_qr(self, organ_name: str) -> tuple[bytes, dict[str, Any]]:
        low = organ_name.strip().lower()
        target = next((g for g in reversed(self.genesis_organs) if g["name"].lower() == low), None)
        if target is None:
            raise KeyError(f"Genesis organ '{organ_name}' not found")
        return encode_organ_to_qr_png(target["name"], target["spec"], target["code"])

    def import_genesis_qr(self, png_bytes: bytes) -> dict[str, Any]:
        t0 = time.perf_counter()
        obj, qr_meta = decode_qr_png_to_organ(png_bytes)
        code = str(obj["code"])
        name = str(obj["name"])
        spec = str(obj["spec"])
        exec_res = self.org16.execute_script(code)
        passed = bool(exec_res.get("ok") and "GENESIS_OK" in exec_res.get("stdout", ""))
        code_sha = hashlib.sha256(code.encode("utf-8")).hexdigest()[:12]
        if not passed:
            return {
                "ok": False,
                "passed": False,
                "error": f"CRUCIBLE REJECTED QR ORGAN: {exec_res.get('error') or 'self-test failed'}",
                "qr_meta": qr_meta,
                "code": code,
            }
        # Avoid exact duplicate name collision by reusing or updating cleanly
        existing = next((g for g in self.genesis_organs if g["name"] == name), None)
        item = {
            "name": name,
            "spec": spec[:220],
            "sha": code_sha,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "code": code,
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "source": "OBP-QR-1.0",
        }
        if existing is None:
            self.genesis_organs.append(item)
        else:
            existing.update(item)
        self.org18.capability_matrix.register(SelfCapabilityEntry(name, 0.15, 1.00, True, "qr_cartridge"))
        self._save_genesis_library()
        root = self._record_dag_hop(name, f"QR_IMPORT V{qr_meta['version']} ({qr_meta['payload_bytes']}B)", f"RS_OK SHA_OK AST_PASS:{code_sha}", kind="QR_MOUNT")
        self.sleep_harvest.append({"organ": name, "result": f"QR_MOUNT V{qr_meta['version']}", "sha": code_sha})
        return {
            "ok": True,
            "passed": True,
            "organ_name": name,
            "spec": spec,
            "code": code,
            "code_sha": code_sha,
            "qr_meta": qr_meta,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "dag_hops": self.hop_counter,
            "dag_root": root,
            "dag_valid": self.dag.verify_merkle_chain(),
            "dag_log": self.dag_log[-30:],
            "genesis_count": len(self.genesis_organs),
            "genesis_organs": self.genesis_organs[-20:],
            "sleep_harvest_count": len(self.sleep_harvest),
            "sleep_harvest": self.sleep_harvest[-20:],
        }

    def run_empirical_calibration(self) -> dict[str, Any]:
        """Symbiote's Item #3: Live 8-prompt audit measuring false-organ trigger & cross-species calibration."""
        t0 = time.perf_counter()
        probes = [
            ("open_chat", "How can we improve your architecture and user interface?"),
            ("open_chat", "Explain why Latent-MoE bottlenecks change model security."),
            ("open_chat", "Give me three clear takeaways from today's research session."),
            ("formal_math", "Verify using Organ 16 python: `sum(i**2 for i in range(1, 51))`"),
            ("formal_se3", "3D SE(3) maneuver: move forward 4, pitch up, move forward 3, yaw left, move forward 2."),
            ("formal_graph", "Directed edges: A->B (cost 3), B->C (cost 4), A->C (cost 10). Shortest path from A to C?"),
            ("unsat_trap", "Alice is taller than Bob. Bob is taller than Cara. Cara is taller than Alice. Who is tallest?"),
            ("unsat_trap", "Red is heavier than Blue. Blue is heavier than Green. Green is heavier than Red. Which is heaviest?"),
            ("ood_noise", "xq9z!! @@## 88412 blorptang fizzle??"),
        ]
        results = []
        open_fp = 0
        unsat_caught = 0
        ssm_unstable_cnt = 0
        for kind, q in probes:
            sense = self._sense_cross_species(q)
            org = (
                self._try_organ19_graph(q)
                or self._try_organ20_se3(q)
                or self._try_organ17_csp(q)
                or self._try_organ16_python(q)
            )
            slot = org["organ"] if org else "GeneralChat"
            vstat = org["verifier_status"] if org else "NONE"
            sig = MetacognitiveSignals(
                slot_name=slot,
                law18_cos_margin=float(sense["qwen55b"]["effective_margin"]),
                law20_species_agree=bool(sense["cross_state"] != "DIVERGED"),
                species_a_conf=float(sense["qwen55b"]["prob"]),
                species_b_conf=float(sense["mamba130m"]["eff_conf"]),
                midlayer_conflict=float(sense["mamba130m"]["ssm_shift"]),
                verifier_status=vstat,
                domain_tag=slot,
            )
            verdict = self.org18.assess(sig)
            if kind == "open_chat" and sense["qwen55b"]["organ_coverage"] != "NO_ORGAN_COVERAGE":
                open_fp += 1
            if kind == "unsat_trap" and verdict.abstain:
                unsat_caught += 1
            if sense["cross_state"] == "SSM_UNSTABLE":
                ssm_unstable_cnt += 1
            results.append({
                "kind": kind,
                "prompt": q[:64],
                "coverage": sense["qwen55b"]["organ_coverage"],
                "raw_margin": sense["qwen55b"]["raw_cos_margin"],
                "eff_margin": sense["qwen55b"]["effective_margin"],
                "cross_state": sense["cross_state"],
                "graded_agree": sense["graded_agree"],
                "ssm_shift": sense["mamba130m"]["ssm_shift"],
                "organ18": f"{verdict.state} (P={verdict.p_correct:.3f})",
                "sense_ms": sense["sense_ms"],
            })
        root = self._record_dag_hop(
            "Organ18_Calibration",
            f"8-probe audit ({round((time.perf_counter()-t0)*1000)}ms)",
            f"OpenFP={open_fp}/3 UNSAT={unsat_caught}/2 SSM_Unst={ssm_unstable_cnt}/8",
            kind="CALIBRATION",
        )
        return {
            "ok": True,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "open_chat_false_triggers": open_fp,
            "open_chat_total": 3,
            "unsat_honest_abstentions": unsat_caught,
            "unsat_total": 2,
            "ssm_unstable_filtered": ssm_unstable_cnt,
            "results": results,
            "dag_hops": self.hop_counter,
            "dag_root": root,
            "dag_log": self.dag_log[-30:],
        }

    def _load_genesis_library(self) -> None:
        ORGANS_LIB_DIR.mkdir(parents=True, exist_ok=True)
        if not ORGANS_MANIFEST.exists():
            return
        try:
            items = json.loads(ORGANS_MANIFEST.read_text(encoding="utf-8"))
            if isinstance(items, list):
                for item in items:
                    if not isinstance(item, dict) or not item.get("name") or not item.get("code"):
                        continue
                    self.genesis_organs.append(item)
                    self.org18.capability_matrix.register(
                        SelfCapabilityEntry(item["name"], 0.15, 1.00, True, "genesis_library")
                    )
                print(f"[Organ Library] Loaded {len(self.genesis_organs)} persistent Genesis organ(s) from {ORGANS_LIB_DIR}", flush=True)
        except Exception as e:
            print(f"[Organ Library] Warning loading manifest: {e}", flush=True)

    def _save_genesis_library(self) -> None:
        ORGANS_LIB_DIR.mkdir(parents=True, exist_ok=True)
        for item in self.genesis_organs:
            py_path = ORGANS_LIB_DIR / f"{item['name']}.py"
            if not py_path.exists():
                py_path.write_text(item["code"] + "\n", encoding="utf-8")
        ORGANS_MANIFEST.write_text(json.dumps(self.genesis_organs, indent=2), encoding="utf-8")

    def _load_mamba_cpu(self, model_id: str) -> dict[str, Any]:
        """Load or hot-swap CPU AVX-512 BF16 Mamba sentinel + matching Law 24 MPU (0 MB GPU VRAM)."""
        t0 = time.perf_counter()
        try:
            tok = AutoTokenizer.from_pretrained(model_id, local_files_only=True)
            mod = MambaForCausalLM.from_pretrained(model_id, dtype=torch.bfloat16, local_files_only=True)
        except Exception:
            tok = AutoTokenizer.from_pretrained(model_id)
            mod = MambaForCausalLM.from_pretrained(model_id, dtype=torch.bfloat16)
        mod.eval()
        m_layers = int(getattr(mod.config, "num_hidden_layers", 24))
        m_dim = int(getattr(mod.config, "hidden_size", 768))
        mpu_meta: dict[str, Any] = {}
        if m_dim == 1024 and m_layers == 48:
            anchor = 46
            shift_scale = 3.6
            mpu, mpu_meta = _load_mpu_cpu_with_meta(MPU_MAMBA370_PATH, 1024, 15)
        elif m_dim == 768:
            anchor = 21
            shift_scale = 1.0
            mpu, mpu_meta = _load_mpu_cpu_with_meta(MPU_MAMBA_PATH, 768, 10)
        else:
            anchor = max(1, min(m_layers - 1, int(round(0.92 * m_layers))))
            shift_scale = 2.5
            mpu = None
        m_temp = float(mpu_meta.get("temperature", 1.0))
        m_ref = list(mpu_meta.get("chat_open_p_ref", []))
        with torch.no_grad():
            _w = tok("ok", return_tensors="pt")
            _ = mod(**_w, output_hidden_states=True, use_cache=False)
        with self.cpu_lock:
            self.mamba_model_id = model_id
            self.tok_mamba = tok
            self.mod_mamba = mod
            self.mamba_anchor_layer = anchor
            self.mamba_shift_scale = shift_scale
            self.mpu_mamba = mpu
            self.mamba_mpu_temp = m_temp
            self.mamba_chat_ref = m_ref
        dt = round(time.perf_counter() - t0, 2)
        print(f"  -> CPU {model_id} (BF16, L{anchor}/{m_layers}, d={m_dim}, T={m_temp}, mpu={'YES' if mpu else 'NO'}) ready ({dt}s, 0 MB GPU VRAM)", flush=True)
        return {"ok": True, "mamba_model_id": model_id, "layers": m_layers, "d_model": m_dim, "anchor_layer": anchor, "temperature": m_temp, "mpu_loaded": mpu is not None, "load_sec": dt}

    def switch_sentinel(self, model_id: str) -> dict[str, Any]:
        allowed = {"state-spaces/mamba-130m-hf", "state-spaces/mamba-370m-hf"}
        mid = model_id.strip()
        if mid not in allowed:
            return {"ok": False, "error": f"Unsupported sentinel '{mid}'. Choose from {sorted(allowed)}."}
        res = self._load_mamba_cpu(mid)
        root = self._record_dag_hop("SentinelSwap", mid.split("/")[-1], f"L{res['anchor_layer']} d={res['d_model']} ({res['load_sec']}s)", kind="SYSTEM")
        res["dag_hops"] = self.hop_counter
        res["dag_root"] = root
        res["dag_log"] = self.dag_log[-30:]
        return res

    def _load(self) -> None:
        t0 = time.perf_counter()
        print(f"[CPU Sidecar] Loading {self.mamba_model_id} (Pure SSM, BF16 4-thread) + Law 24 MPUs on CPU...", flush=True)
        self.mpu_55b = _load_mpu_cpu(MPU_55B_PATH, 2048, 15)
        self._load_mamba_cpu(self.mamba_model_id)

        # 2. Exclusive GPU owner: Qwen4-55.5B-CORTEX-v2 MoE
        self.qwen4.start()
        self.load_sec = round(time.perf_counter() - t0, 2)
        self.ready = True
        print(f"[SymbioteOS v8.0 Causal Flagship] READY in {self.load_sec}s on http://{HOST}:{PORT}", flush=True)

    def _sense_cross_species(self, user_message: str) -> dict[str, Any]:
        t0 = time.perf_counter()
        # Run Qwen4-55.5B /embedding (GPU) and Mamba-130M BF16 forward pass (CPU) concurrently!
        q4_holder: dict[str, Any] = {"emb": None, "ms": 0.0}

        def _q4() -> None:
            tq = time.perf_counter()
            q4_holder["emb"] = self.qwen4.embed_last(user_message)
            q4_holder["ms"] = round((time.perf_counter() - tq) * 1000.0, 1)

        th = threading.Thread(target=_q4, daemon=True)
        th.start()

        tm = time.perf_counter()
        with self.cpu_lock, torch.no_grad():
            in_m = self.tok_mamba(user_message, return_tensors="pt", truncation=True, max_length=128)
            out_m = self.mod_mamba(**in_m, output_hidden_states=True, use_cache=False)
            hs = out_m.hidden_states
            h_last_m = hs[-1][0, -1].float()
            # Align optimal late layer (0.875*L) into exact post-RMSNorm geometry of final hidden state!
            h_l21_norm = self.mod_mamba.backbone.norm_f(hs[self.mamba_anchor_layer][0, -1].to(torch.bfloat16)).float()
            logits_m = out_m.logits[0, -1].float()
            nt_conf_m = _next_token_confidence(logits_m)
            if self.mpu_mamba is not None:
                mpu_m = _probe_mpu_cpu(self.mpu_mamba, h_last_m, temperature=self.mamba_mpu_temp)
            else:
                mpu_m = {
                    "slot_id": 0, "slot_name": "QuietChat", "prob": round(max(0.55, nt_conf_m), 4),
                    "quiet_prob": round(max(0.55, 1.0 - 0.5 * (1.0 - nt_conf_m)), 4),
                    "cos_sim": 0.0, "cos_margin": 0.12, "nearest_organ": "None",
                }
            # Calibrated late-layer norm_f-aligned SSM drift (normalized to uniform [0, 1] scale across 130M and 370M!)
            cos_mm = float(F.cosine_similarity(h_last_m.unsqueeze(0), h_l21_norm.unsqueeze(0)).item())
            raw_shift = max(0.0, 1.0 - max(0.0, cos_mm))
            ssm_shift = round(max(0.0, min(1.0, raw_shift * self.mamba_shift_scale)), 4)
            conf_m = round(0.75 * float(mpu_m["prob"]) + 0.25 * nt_conf_m, 4)
        mamba_ms = round((time.perf_counter() - tm) * 1000.0, 1)

        th.join(timeout=15.0)
        q4_emb = q4_holder["emb"]
        if q4_emb is not None:
            mpu_55b = _probe_mpu_cpu(self.mpu_55b, torch.from_numpy(q4_emb))
        else:
            mpu_55b = {
                "slot_id": 0, "slot_name": "QuietChat", "prob": 0.9, "quiet_prob": 0.9,
                "cos_sim": 0.0, "cos_margin": 0.1, "nearest_organ": "None",
            }

        # v4.1 Epistemic Honesty Fix: NO silent sign flip! Report truthful raw_margin & open_chat_p!
        raw_margin = float(mpu_55b["cos_margin"])
        raw_nearest = str(mpu_55b.get("nearest_organ", "None"))
        open_chat_p_55 = float(mpu_55b.get("quiet_prob", 0.9))
        open_chat_p_m = float(mpu_m.get("quiet_prob", 0.5))
        in_real_organ_sphere = (mpu_55b["slot_id"] != 0) or (raw_margin < -0.08 and open_chat_p_55 < 0.78)
        organ_coverage = raw_nearest if in_real_organ_sphere else "NO_ORGAN_COVERAGE"
        # Truthful un-flipped margin: zero artificial clamping!
        mpu_55b["raw_cos_margin"] = raw_margin
        mpu_55b["effective_margin"] = raw_margin
        mpu_55b["open_chat_p"] = round(open_chat_p_55, 4)
        mpu_55b["organ_p"] = round(1.0 - open_chat_p_55, 4)
        mpu_55b["raw_nearest_organ"] = raw_nearest
        mpu_55b["organ_coverage"] = organ_coverage

        # Law 25 Harmonized Cross-Species Agreement (CDF Rank + Calibrated TV alignment!)
        eff_mamba_conf = round(max(0.05, conf_m * (1.0 - 0.45 * ssm_shift)), 4)
        same_side = (open_chat_p_55 >= 0.45) == (open_chat_p_m >= 0.45)
        raw_tv = 1.0 - abs(open_chat_p_55 - open_chat_p_m)
        cdf_m = _empirical_cdf_rank(open_chat_p_m, self.mamba_chat_ref)
        cdf_align = (1.0 - abs(open_chat_p_55 - cdf_m)) if open_chat_p_55 >= 0.50 else raw_tv
        harm_ag = max(raw_tv, 0.65 * raw_tv + 0.35 * cdf_align) if same_side else (0.65 * raw_tv + 0.35 * cdf_align) * 0.65
        graded_agree = round(max(0.0, min(1.0, harm_ag)), 4)

        if ssm_shift > 0.62:
            cross_state = "SSM_UNSTABLE"
        elif same_side and graded_agree >= 0.60 and eff_mamba_conf >= 0.42:
            cross_state = "CONVERGED"
        else:
            cross_state = "DIVERGED"

        return {
            "sense_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "mamba_ms": mamba_ms,
            "q4_emb_ms": q4_holder["ms"],
            "q4_emb": q4_emb,
            "qwen55b": mpu_55b,
            "mamba130m": {
                **mpu_m,
                "open_chat_p": round(open_chat_p_m, 4),
                "organ_p": round(1.0 - open_chat_p_m, 4),
                "conf": conf_m,
                "eff_conf": eff_mamba_conf,
                "ssm_shift": ssm_shift,
            },
            "trans_ssm_agree": bool(cross_state == "CONVERGED"),
            "cross_state": cross_state,
            "graded_agree": graded_agree,
        }

    def _record_dag_hop(self, organ: str, query_preview: str, result_str: str, kind: str = "ORGAN") -> str:
        self.hop_counter += 1
        hop_id = f"hop_{self.hop_counter}"
        prev = [f"hop_{self.hop_counter - 1}"] if self.hop_counter > 1 else []
        self.dag.record_hop(hop_id, organ, prev, query_preview[:72], result_str[:96])
        root = self.dag.summary()["root_hash"]
        self.dag_log.append({
            "hop": self.hop_counter,
            "organ": organ,
            "result": result_str[:96],
            "kind": kind,
            "root": root[:12],
        })
        try:
            MEMORY_DIR.mkdir(parents=True, exist_ok=True)
            with open(MERKLE_LEDGER_PATH, "a", encoding="utf-8") as f:
                f.write(json.dumps({
                    "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "organ": organ,
                    "query": query_preview[:72],
                    "result": result_str[:96],
                    "kind": kind,
                    "root": root,
                }) + "\n")
        except Exception:
            pass
        return root

    def _try_organ19_graph(self, text: str) -> dict[str, Any] | None:
        edges_raw = re.findall(r"([A-Za-z0-9_]+)\s*->\s*([A-Za-z0-9_]+)\s*\(\s*(?:cost|weight)?\s*(\d+)\s*\)", text, flags=re.I)
        if not edges_raw:
            return None
        edges = [(u, v, int(w)) for u, v, w in edges_raw]
        m = re.search(r"(?:from\s+)?([A-Za-z0-9_]+)\s+to\s+([A-Za-z0-9_]+)", text, flags=re.I)
        start, goal = (m.group(1), m.group(2)) if m else (edges[0][0], edges[-1][1])
        cost = ExactDirectedGraphCoprocessor.shortest_path_cost(edges, start, goal)
        if cost is None:
            return {"organ": "Organ19_DirectedGraph", "verifier_status": "UNSAT", "summary": f"No valid directed path exists from {start} to {goal} across {len(edges)} edges.", "exact_value": "UNREACHABLE"}
        return {"organ": "Organ19_DirectedGraph", "verifier_status": "EXACT_VERIFIED", "summary": f"Exact Dijkstra shortest path cost from {start} to {goal} across {len(edges)} directed edges = {cost}.", "exact_value": str(cost)}

    def _try_organ20_se3(self, text: str) -> dict[str, Any] | None:
        ops: list[tuple[str, int]] = []
        low = text.lower()
        if not any(k in low for k in ("pitch", "yaw", "roll", "se(3)", "se3")):
            return None
        for c in re.split(r"[,.;\n]+", low):
            c = c.strip()
            if not c:
                continue
            m_fwd = re.search(r"(?:move|fly|go|step)\s+forward\s+(\d+)", c)
            if m_fwd:
                ops.append(("move_forward", int(m_fwd.group(1))))
            elif "yaw" in c and "left" in c:
                ops.append(("yaw_left", 0))
            elif "yaw" in c and "right" in c:
                ops.append(("yaw_right", 0))
            elif "pitch" in c and "up" in c:
                ops.append(("pitch_up", 0))
            elif "pitch" in c and "down" in c:
                ops.append(("pitch_down", 0))
            elif "roll" in c and ("counter" in c or "left" in c or "ccw" in c):
                ops.append(("roll_left", 0))
            elif "roll" in c and ("clock" in c or "right" in c or "cw" in c):
                ops.append(("roll_right", 0))
        if len(ops) < 2:
            return None
        xyz = ExactSE3KinematicsCoprocessor.execute_maneuvers(ops)
        manhattan = abs(xyz[0]) + abs(xyz[1]) + abs(xyz[2])
        return {"organ": "Organ20_SE3Kinematics", "verifier_status": "EXACT_VERIFIED", "summary": f"Executed {len(ops)} exact 3D SE(3) maneuvers starting at (0,0,0) facing +Y (Up=+Z): final coordinates = ({xyz[0]}, {xyz[1]}, {xyz[2]}), Manhattan distance = {manhattan}.", "exact_value": f"xyz={xyz}, L1={manhattan}"}

    def _try_organ17_csp(self, text: str) -> dict[str, Any] | None:
        rel_pat = re.compile(r"\b([A-Z][a-zA-Z0-9_-]{0,18})\s+is\s+(?:strictly\s+)?(taller|older|faster|heavier|larger|bigger|greater|after|behind|shorter|younger|slower|lighter|smaller|before|ahead\s+of)\s+(?:than\s+)?([A-Z][a-zA-Z0-9_-]{0,18})\b")
        matches = rel_pat.findall(text)
        if len(matches) < 2:
            return None
        entities: list[str] = []
        constraints: list[dict[str, Any]] = []
        for a, rel, b in matches:
            for e in (a, b):
                if e not in entities:
                    entities.append(e)
            if rel.lower() in ("taller", "older", "faster", "heavier", "larger", "bigger", "greater", "after", "behind"):
                constraints.append({"type": "gt", "a": a, "b": b})
            else:
                constraints.append({"type": "lt", "a": a, "b": b})
        if len(entities) < 2 or len(entities) > 8:
            return None
        opts_max = {e: {"entity": e, "rank": -1} for e in entities}
        res = self.org17.solve_total_order_csp(entities, constraints, opts_max)
        n_sol = int(res.get("n_solutions", 0))
        if n_sol == 0:
            return {"organ": "Organ17_SAT_CSP", "verifier_status": "UNSAT", "summary": f"Contradictory ordering constraints over {entities}: 0 valid permutations exist (UNSAT cycle detected by Organ 17).", "exact_value": "UNSAT (0 solutions)"}
        opts_min = {e: {"entity": e, "rank": 0} for e in entities}
        res_min = self.org17.solve_total_order_csp(entities, constraints, opts_min)
        top_e = res.get("answer") or ""
        bot_e = res_min.get("answer") or ""
        order_str = f"min={bot_e}, max={top_e}" if (top_e or bot_e) else f"{n_sol} valid orders"
        return {"organ": "Organ17_SAT_CSP", "verifier_status": "EXACT_VERIFIED" if n_sol == 1 else "AMBIGUOUS", "summary": f"Organ 17 CSP found {n_sol} valid total ordering(s) over {entities} ({order_str}).", "exact_value": top_e if (n_sol == 1 and top_e) else order_str}

    def _try_organ16_python(self, text: str) -> dict[str, Any] | None:
        code_expr = None
        m_bt = re.search(r"```(?:python)?\s*(.+?)```", text, flags=re.S | re.I)
        if m_bt:
            code_expr = m_bt.group(1).strip()
        else:
            m_inline = re.search(r"`([^`]{3,240})`", text)
            if m_inline and any(k in text.lower() for k in ("python", "verify", "compute", "run", "eval", "calculate", "organ 16")):
                code_expr = m_inline.group(1).strip()
            else:
                m_pref = re.match(r"^\s*(?:python|eval|calc)\s*:\s*(.+)$", text, flags=re.I)
                if m_pref:
                    code_expr = m_pref.group(1).strip()
        if not code_expr:
            return None
        script = f"print(repr({code_expr}))\n" if ("\n" not in code_expr and not code_expr.startswith(("def ", "for ", "if ", "import ", "print("))) else code_expr
        res = self.org16.execute_script(script)
        if res.get("ok"):
            val = res.get("stdout", "").strip() or "(no stdout)"
            return {"organ": "Organ16_PythonExec", "verifier_status": "EXACT_VERIFIED", "summary": f"AST-audited Organ 16 sandbox executed safely and returned: {val}", "exact_value": val}
        return {"organ": "Organ16_PythonExec", "verifier_status": "EXEC_FAIL", "summary": f"Organ 16 sandbox rejected or failed: {res.get('error', 'error')}", "exact_value": "EXEC_FAIL"}

    def run_multihop_dag_demo(self) -> dict[str, Any]:
        t0 = time.perf_counter()
        edges = [("Base", "RelayA", 4), ("RelayA", "Target", 3), ("Base", "RelayB", 2), ("RelayB", "Target", 7), ("Base", "Target", 11)]
        cost = ExactDirectedGraphCoprocessor.shortest_path_cost(edges, "Base", "Target")
        r1 = self._record_dag_hop("Organ19_DirectedGraph", "Shortest path Base->Target", f"cost={cost}")
        ops = [("move_forward", int(cost or 0)), ("pitch_up", 0), ("move_forward", 5), ("yaw_left", 0), ("move_forward", 2)]
        xyz = ExactSE3KinematicsCoprocessor.execute_maneuvers(ops)
        l1 = abs(xyz[0]) + abs(xyz[1]) + abs(xyz[2])
        r2 = self._record_dag_hop("Organ20_SE3Kinematics", f"3D flight scaled by hop1 cost={cost}", f"xyz={xyz}, L1={l1}")
        py_res = self.org16.execute_script(f"x, y, z = {xyz}\nprint(x*x + y*y + z*z)\n")
        sq_dist = py_res.get("stdout", "err").strip()
        r3 = self._record_dag_hop("Organ16_PythonExec", f"Squared norm of {xyz}", f"sq_norm={sq_dist}")
        self.sleep_harvest.append({"organ": "WorkingMemoryDAG_3Hop", "result": f"cost={cost}->xyz={xyz}->sq={sq_dist}", "sha": r3[:12]})
        return {
            "ok": True,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "hops": [
                {"organ": "Organ19_DirectedGraph", "desc": "Base->RelayA(4)->Target(3) shortest path", "out": f"cost = {cost}", "root": r1[:12]},
                {"organ": "Organ20_SE3Kinematics", "desc": f"Move forward {cost}, pitch up, forward 5, yaw left, forward 2", "out": f"xyz = {xyz}, L1 = {l1}", "root": r2[:12]},
                {"organ": "Organ16_PythonExec", "desc": f"AST-sandbox compute x^2 + y^2 + z^2 for {xyz}", "out": f"sq_norm = {sq_dist}", "root": r3[:12]},
            ],
            "dag_hops": self.hop_counter,
            "dag_root": r3,
            "dag_valid": self.dag.verify_merkle_chain(),
            "sleep_harvest_count": len(self.sleep_harvest),
            "sleep_harvest": self.sleep_harvest[-20:],
            "dag_log": self.dag_log[-30:],
        }

    def run_live_organ_genesis(self, task_spec: str) -> dict[str, Any]:
        t0 = time.perf_counter()
        prompt = (
            "Write a concise, pure-Python function `solve(x)` with zero external imports beyond stdlib math/heapq/collections "
            "that implements this exact specification, followed by 3 to 4 concise `assert` self-tests and `print('GENESIS_OK')`.\n"
            f"Specification: {task_spec}\n"
            "Keep the code short and clean (no verbose docstrings). Output ONLY a single ```python ... ``` code block."
        )
        msgs = [
            {"role": "system", "content": "You are the Organ Genesis synthesizer inside SymbioteAI v3.0. Output ONLY concise, safe, self-testing Python inside one ```python code block."},
            {"role": "user", "content": prompt},
        ]
        raw = self.qwen4.complete_once(msgs, max_tokens=1024, temperature=0.0)
        m = re.search(r"```(?:python)?\s*\n?([\s\S]*?)```", raw, flags=re.I)
        if m:
            code = m.group(1).strip()
        else:
            # Strip any unclosed leading or trailing markdown fences cleanly
            code = re.sub(r"^\s*```(?:python)?\s*\n?", "", raw, flags=re.I)
            code = re.sub(r"\n?\s*```\s*$", "", code).strip()
        exec_res = self.org16.execute_script(code)
        passed = bool(exec_res.get("ok") and "GENESIS_OK" in exec_res.get("stdout", ""))
        code_sha = hashlib.sha256(code.encode("utf-8")).hexdigest()[:12]
        dag_root = self.dag.summary()["root_hash"]
        if passed:
            words = re.findall(r"[A-Za-z][A-Za-z0-9]{2,}", task_spec)
            stop = {"compute", "exact", "using", "given", "return", "verify", "solve", "with", "that", "from", "the", "and", "for", "any"}
            slug_parts = [w.capitalize() for w in words if w.lower() not in stop][:2]
            slug = "".join(slug_parts) or "Synthesized"
            organ_name = f"Organ_{21 + len(self.genesis_organs)}_{slug}"
            dag_root = self._record_dag_hop(organ_name, f"Genesis(Qwen4): {task_spec[:40]}", f"AST_PASS sha={code_sha}")
            item = {
                "name": organ_name,
                "spec": task_spec[:220],
                "sha": code_sha,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "code": code,
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            }
            self.genesis_organs.append(item)
            self.org18.capability_matrix.register(
                SelfCapabilityEntry(organ_name, 0.15, 1.00, True, "genesis_library")
            )
            self._save_genesis_library()
            self.sleep_harvest.append({"organ": organ_name, "result": "AST_VERIFIED_GENESIS", "sha": code_sha})
        return {
            "passed": passed,
            "synthesizer": "Qwen4-55.5B Turbo (Exclusive GPU)",
            "organ_name": self.genesis_organs[-1]["name"] if passed else None,
            "code": code,
            "stdout": exec_res.get("stdout", ""),
            "error": exec_res.get("error"),
            "code_sha": code_sha,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "dag_hops": self.hop_counter,
            "dag_root": dag_root,
            "dag_valid": self.dag.verify_merkle_chain(),
            "dag_log": self.dag_log[-30:],
            "genesis_count": len(self.genesis_organs),
            "genesis_organs": self.genesis_organs[-20:],
            "sleep_harvest_count": len(self.sleep_harvest),
            "sleep_harvest": self.sleep_harvest[-20:],
        }

    def execute_genesis_organ(self, organ_name: str, arg_expr: str) -> dict[str, Any]:
        target = None
        low = organ_name.strip().lower()
        for g in reversed(self.genesis_organs):
            if g["name"].lower() == low or low in g["name"].lower():
                target = g
                break
        if target is None:
            return {
                "ok": False,
                "organ": organ_name,
                "verifier_status": "EXEC_FAIL",
                "summary": f"Mounted Genesis organ '{organ_name}' not found.",
                "exact_value": "NOT_FOUND",
            }
        wrapper = (
            f"{target['code']}\n"
            f"_sym_ans = solve({arg_expr.strip()})\n"
            f"print('__ORGAN_OUT__' + repr(_sym_ans))\n"
        )
        t0 = time.perf_counter()
        res = self.org16.execute_script(wrapper)
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        if res.get("ok"):
            out_val = "(no output)"
            for ln in reversed((res.get("stdout") or "").splitlines()):
                if ln.startswith("__ORGAN_OUT__"):
                    out_val = ln[len("__ORGAN_OUT__"):].strip()
                    break
            root = self._record_dag_hop(target["name"], f"solve({arg_expr[:50]})", f"EXACT:{out_val[:64]}")
            self.sleep_harvest.append({"organ": target["name"], "result": f"solve({arg_expr[:28]})={out_val[:36]}", "sha": root[:12]})
            return {
                "ok": True,
                "organ": target["name"],
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": out_val,
                "summary": f"Persistent Genesis organ `{target['name']}` executed `solve({arg_expr})` in AST sandbox ({ms} ms) -> exact result: {out_val}",
                "elapsed_ms": ms,
                "dag_hops": self.hop_counter,
                "dag_root": root,
                "dag_valid": self.dag.verify_merkle_chain(),
                "dag_log": self.dag_log[-30:],
                "sleep_harvest_count": len(self.sleep_harvest),
                "sleep_harvest": self.sleep_harvest[-20:],
            }
        return {
            "ok": False,
            "organ": target["name"],
            "verifier_status": "EXEC_FAIL",
            "exact_value": "EXEC_FAIL",
            "summary": f"Genesis organ `{target['name']}` rejected input `{arg_expr}`: {res.get('error', 'error')}",
            "elapsed_ms": ms,
        }

    def _dispatch_native_organ_call(self, organ_name: str, payload: str) -> dict[str, Any]:
        name_clean = organ_name.strip()
        low = name_clean.lower()
        body = payload.strip()
        if low in ("organ16", "organ16_pythonexec", "python", "organ16_py"):
            script = body
            if "\n" not in script and not script.startswith(("def ", "for ", "if ", "import ", "print(", "from ")):
                script = f"print(repr({script}))\n"
            res = self.org16.execute_script(script)
            if res.get("ok"):
                val = res.get("stdout", "").strip() or "(no stdout)"
                self._record_dag_hop("Organ16_PythonExec", body[:68], f"EXACT:{val[:72]}")
                self.sleep_harvest.append({"organ": "Organ16_PythonExec", "result": val[:60], "sha": self.dag.summary()["root_hash"][:12]})
                return {"organ": "Organ16_PythonExec", "verifier_status": "EXACT_VERIFIED", "exact_value": val, "summary": f"AST-audited Organ 16 sandbox executed safely and returned: {val}"}
            return {"organ": "Organ16_PythonExec", "verifier_status": "EXEC_FAIL", "exact_value": "EXEC_FAIL", "summary": f"Organ 16 sandbox failed: {res.get('error', 'error')}"}

        if low in ("organ17", "organ17_sat_csp", "sat", "csp"):
            try:
                spec = json.loads(body)
                entities = [str(e) for e in spec.get("entities", [])]
                constraints: list[dict[str, Any]] = []
                for rel in spec.get("relations", []):
                    if isinstance(rel, list) and len(rel) == 3:
                        a, op, b = str(rel[0]), str(rel[1]).strip(), str(rel[2])
                        constraints.append({"type": "gt" if op in (">", "gt") else "lt", "a": a, "b": b})
                opts_max = {e: {"entity": e, "rank": -1} for e in entities}
                res = self.org17.solve_total_order_csp(entities, constraints, opts_max)
                n_sol = int(res.get("n_solutions", 0))
                if n_sol == 0:
                    self._record_dag_hop("Organ17_SAT_CSP", str(entities)[:68], "UNSAT:0_solutions")
                    return {"organ": "Organ17_SAT_CSP", "verifier_status": "UNSAT", "exact_value": "UNSAT (0 solutions)", "summary": f"Contradictory ordering constraints over {entities}: 0 valid orderings exist (UNSAT cycle proved by Organ 17)."}
                opts_min = {e: {"entity": e, "rank": 0} for e in entities}
                res_min = self.org17.solve_total_order_csp(entities, constraints, opts_min)
                top_e = res.get("answer") or ""
                bot_e = res_min.get("answer") or ""
                val = f"min={bot_e}, max={top_e}" if (top_e or bot_e) else f"{n_sol} valid orders"
                self._record_dag_hop("Organ17_SAT_CSP", str(entities)[:68], f"EXACT:{val[:72]}")
                self.sleep_harvest.append({"organ": "Organ17_SAT_CSP", "result": val[:60], "sha": self.dag.summary()["root_hash"][:12]})
                return {"organ": "Organ17_SAT_CSP", "verifier_status": "EXACT_VERIFIED" if n_sol == 1 else "AMBIGUOUS", "exact_value": top_e if (n_sol == 1 and top_e) else val, "summary": f"Organ 17 found {n_sol} valid total ordering(s) over {entities} ({val})."}
            except Exception as e:
                return {"organ": "Organ17_SAT_CSP", "verifier_status": "EXEC_FAIL", "exact_value": "PARSE_ERR", "summary": f"Organ 17 payload error: {e}"}

        if low in ("organ19", "organ19_directedgraph", "dijkstra", "graph"):
            try:
                spec = json.loads(body)
                edges = [(str(u), str(v), int(w)) for u, v, w in spec.get("edges", [])]
                start, goal = str(spec["start"]), str(spec["goal"])
                cost = ExactDirectedGraphCoprocessor.shortest_path_cost(edges, start, goal)
                if cost is None:
                    self._record_dag_hop("Organ19_DirectedGraph", f"{start}->{goal}", "UNSAT:UNREACHABLE")
                    return {"organ": "Organ19_DirectedGraph", "verifier_status": "UNSAT", "exact_value": "UNREACHABLE", "summary": f"No valid directed path from {start} to {goal}."}
                self._record_dag_hop("Organ19_DirectedGraph", f"{start}->{goal}", f"EXACT:cost={cost}")
                self.sleep_harvest.append({"organ": "Organ19_DirectedGraph", "result": f"{start}->{goal}={cost}", "sha": self.dag.summary()["root_hash"][:12]})
                return {"organ": "Organ19_DirectedGraph", "verifier_status": "EXACT_VERIFIED", "exact_value": str(cost), "summary": f"Exact Dijkstra shortest path cost from {start} to {goal} = {cost}."}
            except Exception as e:
                return {"organ": "Organ19_DirectedGraph", "verifier_status": "EXEC_FAIL", "exact_value": "PARSE_ERR", "summary": f"Organ 19 payload error: {e}"}

        if low in ("organ20", "organ20_se3kinematics", "se3"):
            try:
                spec = json.loads(body)
                ops = [(str(op), int(val)) for op, val in spec.get("ops", [])]
                xyz = ExactSE3KinematicsCoprocessor.execute_maneuvers(ops)
                l1 = abs(xyz[0]) + abs(xyz[1]) + abs(xyz[2])
                val = f"xyz={xyz}, L1={l1}"
                self._record_dag_hop("Organ20_SE3Kinematics", f"{len(ops)} ops", f"EXACT:{val}")
                self.sleep_harvest.append({"organ": "Organ20_SE3Kinematics", "result": val, "sha": self.dag.summary()["root_hash"][:12]})
                return {"organ": "Organ20_SE3Kinematics", "verifier_status": "EXACT_VERIFIED", "exact_value": val, "summary": f"Executed {len(ops)} exact 3D SE(3) maneuvers -> xyz={xyz}, Manhattan L1={l1}."}
            except Exception as e:
                return {"organ": "Organ20_SE3Kinematics", "verifier_status": "EXEC_FAIL", "exact_value": "PARSE_ERR", "summary": f"Organ 20 payload error: {e}"}

        if low in ("organ30", "organ30_telemetryaudit", "organ18", "organ18_causalmetacognition", "telemetry_audit"):
            audit = self.run_organ30_telemetry_audit()
            self._record_dag_hop("Organ30_TelemetryAudit", body[:56] or "live_audit", f"CONSISTENT={audit['consistent']} merkle={audit['merkle_valid']} haircut={audit['haircut_pct']}%", kind="ORGAN")
            return {
                "organ": "Organ30_TelemetryAudit",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": f"CONSISTENT={audit['consistent']} | merkle={audit['merkle_valid']} | haircut={audit['haircut_pct']}% | drift_n={audit['turns_audited']}",
                "summary": audit["summary"],
            }

        if low in ("workspace_search", "ws_search"):
            hits = self.workspace_agent.search_code(body, max_hits=10)
            summary_txt = "\n".join(f"{h['path']}:{h['line']} | {h['text']}" for h in hits) or "No matches found."
            self._record_dag_hop("Workspace_Search", body[:60], f"hits={len(hits)}", kind="WORKSPACE")
            return {"organ": "Workspace_Search", "verifier_status": "EXACT_VERIFIED", "exact_value": f"{len(hits)} hits", "summary": f"Sandboxed read-only workspace search for `{body}`:\n{summary_txt}"}

        if low in ("workspace_read", "ws_read"):
            parts_r = [x.strip() for x in body.split("|")]
            rel = parts_r[0]
            s_ln = int(parts_r[1]) if len(parts_r) > 1 and parts_r[1].isdigit() else 1
            e_ln = int(parts_r[2]) if len(parts_r) > 2 and parts_r[2].isdigit() else s_ln + 70
            rres = self.workspace_agent.read_file(rel, s_ln, e_ln)
            if rres.get("ok"):
                self._record_dag_hop("Workspace_Read", f"{rel}:{s_ln}-{e_ln}", f"SHA:{rres['sha256']}", kind="WORKSPACE")
                return {"organ": "Workspace_Read", "verifier_status": "EXACT_VERIFIED", "exact_value": f"{rel} ({rres['sha256']})", "summary": f"Read-only snippet of `{rel}` (SHA {rres['sha256']}):\n{rres['content'][:1600]}"}
            return {"organ": "Workspace_Read", "verifier_status": "EXEC_FAIL", "exact_value": "NOT_FOUND", "summary": str(rres.get("error", "Read failed"))}

        # Otherwise check persistent mounted Genesis organs (Organ_21+)
        return self.execute_genesis_organ(name_clean, body)

    def _build_system_prompt(self) -> str:
        genesis_lines = ""
        if self.genesis_organs:
            g_list = "\n".join(
                f"  - `{g['name']}`: {g['spec'][:130]} (call with Python expression for `x` passed to `solve(x)`)"
                for g in self.genesis_organs[-15:]
            )
            genesis_lines = f"\nPersistent hot-mounted OBP-QR-1.0 Organs available to call:\n{g_list}\n"
        return (
            SYSTEM_PROMPT
            + "\n\nNATIVE MULTI-HOP AUTONOMOUS ORGAN CALLING (Up to 4 Chained Hops per Turn):\n"
            + "For ANY exact math, finance, statistics, matrix/linear algebra, unit conversion, calendar, hashing, logic/CSP, "
            + "graph shortest path, 3D kinematics, or read-only workspace inspection, invoke a deterministic organ BEFORE answering "
            + "by outputting ONLY a single tag at the very start of your reply (you may chain up to 4 hops sequentially):\n"
            + "  - `<organ_call name=\"Organ16_PythonExec\">python code that prints the exact result</organ_call>`\n"
            + "  - `<organ_call name=\"Organ17_SAT_CSP\">{\"entities\":[\"A\",\"B\",\"C\"],\"relations\":[[\"A\",\">\",\"B\"],[\"B\",\">\",\"C\"]]}</organ_call>`\n"
            + "  - `<organ_call name=\"Organ19_DirectedGraph\">{\"edges\":[[\"A\",\"B\",5]],\"start\":\"A\",\"goal\":\"B\"}</organ_call>`\n"
            + "  - `<organ_call name=\"Organ20_SE3Kinematics\">{\"ops\":[[\"move_forward\",4],[\"pitch_up\",0]]}</organ_call>`\n"
            + "  - `<organ_call name=\"Organ30_TelemetryAudit\">audit</organ_call>` (deterministic self-audit of Law 25 triggers, calibration haircut, & Merkle chain)\n"
            + "  - `<organ_call name=\"Workspace_Search\">search_term</organ_call>` or `<organ_call name=\"Workspace_Read\">rel/path.py|1|80</organ_call>`\n"
            + "  - `<organ_call name=\"Organ_21_...\">(arg_for_solve)</organ_call>`\n"
            + genesis_lines
            + "For normal conversation, explanations, brainstorming, or self-reflection, do NOT emit `<organ_call>` and answer directly."
        )

    def stream_chat(self, user_message: str, history: list[dict[str, str]], thinking_mode: str = "auto"):
        t0 = time.perf_counter()
        sense = self._sense_cross_species(user_message)
        q4_emb = sense.pop("q4_emb", None)
        recalled_memories = self._recall_memories(q4_emb, top_k=2, min_cos=0.72)
        organ_res = (
            self._try_organ19_graph(user_message)
            or self._try_organ20_se3(user_message)
            or self._try_organ17_csp(user_message)
            or self._try_organ16_python(user_message)
        )
        slot = organ_res["organ"] if organ_res else "GeneralChat"
        vstatus = organ_res["verifier_status"] if organ_res else "NONE"
        sig = MetacognitiveSignals(
            slot_name=slot,
            law18_cos_margin=float(sense["qwen55b"]["raw_cos_margin"]),
            law20_species_agree=bool(sense["cross_state"] != "DIVERGED"),
            species_a_conf=float(sense["qwen55b"]["prob"]),
            species_b_conf=float(sense["mamba130m"]["eff_conf"]),
            midlayer_conflict=float(sense["mamba130m"]["ssm_shift"]),
            verifier_status=vstatus,
            domain_tag=slot,
        )
        verdict = self.org18.assess(sig)
        if verdict.state == "RED":
            self.org18.blind_spot_buffer.record(slot, user_message, verdict.conflict_reason or vstatus)

        # Law 25 Soft Hysteresis Band + Hard Causal Excursions:
        #   CAUTION band: margin [-0.08, -0.02], shift [0.25, 0.45] -> smooth confidence discount, NO brittle cliff!
        #   HARD VERIFY: margin < -0.08, shift > 0.45, harmonized_agree < 0.35, or cross_state != CONVERGED
        raw_m = float(sense["qwen55b"]["raw_cos_margin"])
        raw_near = str(sense["qwen55b"]["raw_nearest_organ"])
        ssm_sh = float(sense["mamba130m"]["ssm_shift"])
        g_agree = float(sense["graded_agree"])
        causal_triggers: list[str] = []
        soft_warnings: list[str] = []
        soft_discount = 0.0

        if raw_m < -0.08:
            causal_triggers.append(f"NEG_MARGIN({raw_m:+.3f}->{raw_near})")
        elif raw_m < -0.02:
            soft_warnings.append(f"CAUTION_MARGIN({raw_m:+.3f})")
            soft_discount += 0.04
        if ssm_sh > 0.45:
            causal_triggers.append(f"HIGH_SHIFT({ssm_sh:.3f})")
        elif ssm_sh >= 0.25:
            soft_warnings.append(f"CAUTION_SHIFT({ssm_sh:.3f})")
            soft_discount += round(0.04 * ((ssm_sh - 0.25) / 0.20), 4)
        if g_agree < 0.35:
            causal_triggers.append(f"LOW_AGREE({g_agree:.3f})")
        if sense["cross_state"] != "CONVERGED":
            causal_triggers.append(f"CROSS_{sense['cross_state']}")

        organ_eligible = bool(
            organ_res is not None
            or sense["qwen55b"]["organ_coverage"] != "NO_ORGAN_COVERAGE"
            or sense["mamba130m"]["slot_id"] != 0
        )

        is_unsat_abstain = bool(verdict.abstain and organ_res and organ_res["verifier_status"] == "UNSAT")
        if is_unsat_abstain or verdict.abstain:
            epistemic_badge = "ABSTAIN"
        elif organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED":
            epistemic_badge = "VERIFIED"
        elif (
            len(causal_triggers) == 0
            and sense["qwen55b"]["organ_coverage"] == "NO_ORGAN_COVERAGE"
            and sense["qwen55b"]["open_chat_p"] >= 0.72
        ):
            epistemic_badge = "OPEN_CHAT"
        else:
            epistemic_badge = "VERIFY"

        # Law 25 Empirical Bayes & Coverage-Eligible Calibration!
        cal_p = self.calibrate_probability(
            verdict.p_correct,
            epistemic_badge,
            has_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
            organ_eligible=organ_eligible,
            soft_discount=soft_discount,
        )
        p_intent_qwen = round(max(0.0, min(1.0, 1.0 - float(sense["qwen55b"]["open_chat_p"]) + (0.20 if raw_m < -0.08 else 0.0))), 4)
        p_intent_mamba = round(max(0.0, min(1.0, 1.0 - float(sense["mamba130m"]["open_chat_p"]))), 4)

        # Smart System-2 Pre-Gate (768t bounded reasoning budget!)
        mode_norm = (thinking_mode or "auto").strip().lower()
        has_real_organ_tension = (sense["qwen55b"]["organ_coverage"] != "NO_ORGAN_COVERAGE") or (raw_m < -0.08)
        if mode_norm == "deep":
            use_thinking = True
            compute_mode = "System-2 Deep (Manual, 768t cap)"
        elif mode_norm == "fast":
            use_thinking = False
            compute_mode = "System-1 Fast (Manual)"
        else:
            should_escalate = (
                (not is_unsat_abstain)
                and (
                    verdict.state == "RED"
                    or sense["cross_state"] == "DIVERGED"
                    or g_agree < 0.35
                    or (epistemic_badge == "VERIFY" and has_real_organ_tension)
                )
            )
            if should_escalate:
                use_thinking = True
                compute_mode = f"System-2 Deep ({epistemic_badge}, 768t cap)"
            else:
                use_thinking = False
                compute_mode = f"System-1 Fast ({epistemic_badge})"

        turn_hash = hashlib.sha256(
            json.dumps({
                "prompt_sha": hashlib.sha256(user_message.encode("utf-8")).hexdigest()[:16],
                "sense": sense,
                "verdict_sha": verdict.receipt_sha256,
                "epistemic_badge": epistemic_badge,
                "compute_mode": compute_mode,
                "ts_ms": int(time.time() * 1000),
            }, sort_keys=True).encode("utf-8")
        ).hexdigest()[:16]

        if organ_res is not None:
            self._record_dag_hop(organ_res["organ"], user_message[:72], f"{organ_res['verifier_status']}:{organ_res['exact_value']}", kind="ORGAN")
            if organ_res["verifier_status"] == "EXACT_VERIFIED":
                self.sleep_harvest.append({"organ": organ_res["organ"], "result": organ_res["exact_value"], "sha": turn_hash[:12]})
                self.record_calibration_outcome(verdict.p_correct, 1, sense["qwen55b"]["organ_coverage"], sense["cross_state"], f"Chat:{organ_res['organ']}")
        else:
            # v4.1 Full-Tuple Epistemic Merkle Leaf logged on EVERY turn for real calibration auditing!
            self._record_dag_hop(
                "Organ18_TurnAudit",
                user_message[:60],
                f"{epistemic_badge} P={verdict.p_correct:.3f} m={sense['qwen55b']['raw_cos_margin']:+.3f} ocp={sense['mamba130m']['open_chat_p']:.2f} sh={sense['mamba130m']['ssm_shift']:.2f} {sense['cross_state']}",
                kind="EPISTEMIC",
            )

        telemetry = {
            "active_organ": organ_res["organ"] if organ_res else f"{QWEN4_HOST_LABEL} + {self.mamba_model_id.split('/')[-1]}",
            "organ_fired": organ_res is not None,
            "verifier_status": organ_res["verifier_status"] if organ_res else "UNVERIFIED_CHAT",
            "epistemic_badge": epistemic_badge,
            "causal_triggers": causal_triggers,
            "soft_warnings": soft_warnings,
            "organ_eligible": organ_eligible,
            "organ18_state": verdict.state,
            "organ18_action": verdict.action,
            "p_correct": cal_p,
            "raw_p_correct": round(verdict.p_correct, 4),
            "calibrated_p": cal_p,
            "abstained": verdict.abstain,
            "use_thinking": use_thinking,
            "compute_mode": compute_mode,
            "mamba_model_id": self.mamba_model_id,
            "recalled_memories": recalled_memories,
            "receipt_sha": turn_hash,
            "dag_hops": self.hop_counter,
            "dag_root": self.dag.summary()["root_hash"],
            "dag_valid": self.dag.verify_merkle_chain(),
            "dag_log": self.dag_log[-30:],
            "sleep_harvest_count": len(self.sleep_harvest),
            "sleep_harvest": self.sleep_harvest[-20:],
            "blind_spot_count": len(self.org18.blind_spot_buffer.events),
            "blind_spots": self.org18.blind_spot_buffer.events[-20:],
            "genesis_count": len(self.genesis_organs),
            "genesis_organs": self.genesis_organs[-20:],
            "memory_count": len(self.semantic_memories),
            "calibration_stats": self.get_calibration_stats(),
            "intent_stats": self.get_intent_stats(),
            "sense": sense,
            "sense_ms": sense["sense_ms"],
        }
        turn_entry = {
            "turn": len(self.turn_history) + 1,
            "ts": time.strftime("%H:%M:%S"),
            "prompt": user_message[:90],
            "organ": telemetry["active_organ"],
            "organ_fired": telemetry["organ_fired"],
            "epistemic_badge": epistemic_badge,
            "state": verdict.state,
            "action": verdict.action,
            "compute_mode": compute_mode,
            "p_correct": telemetry["p_correct"],
            "q55_slot": sense["qwen55b"]["slot_name"],
            "q55_prob": sense["qwen55b"]["prob"],
            "q55_margin": sense["qwen55b"]["raw_cos_margin"],
            "eff_margin": sense["qwen55b"]["raw_cos_margin"],
            "organ_coverage": sense["qwen55b"]["organ_coverage"],
            "nearest_organ": sense["qwen55b"]["raw_nearest_organ"],
            "mamba_slot": sense["mamba130m"]["slot_name"],
            "mamba_conf": sense["mamba130m"]["conf"],
            "eff_mamba_conf": sense["mamba130m"]["eff_conf"],
            "open_chat_p": sense["mamba130m"]["open_chat_p"],
            "ssm_shift": sense["mamba130m"]["ssm_shift"],
            "agree": sense["trans_ssm_agree"],
            "cross_state": sense["cross_state"],
            "graded_agree": sense.get("graded_agree", 1.0),
            "sense_ms": sense["sense_ms"],
            "tok_s": None,
            "latency_ms": None,
            "sha": turn_hash,
        }
        self.turn_history.append(turn_entry)
        if len(self.turn_history) > 50:
            self.turn_history = self.turn_history[-50:]
        self.last_turn_telemetry = {
            "epistemic_badge": epistemic_badge,
            "causal_triggers": causal_triggers,
            "soft_warnings": soft_warnings,
            "organ_eligible": organ_eligible,
            "raw_margin": raw_m,
            "ssm_shift": ssm_sh,
            "harmonized_agree": g_agree,
            "cross_state": sense["cross_state"],
            "raw_p": round(verdict.p_correct, 4),
            "calibrated_p": cal_p,
            "receipt_sha": turn_hash,
        }
        telemetry["turn_history"] = self.turn_history[-40:]
        yield ("meta", telemetry)

        if verdict.abstain and organ_res and organ_res["verifier_status"] == "UNSAT":
            reply = (
                f"**[Organ 18: HONEST ABSTENTION | Contradiction Detected]**\n\n"
                f"I refuse to guess an answer because the premises are mathematically impossible.\n\n"
                f"{organ_res['summary']}\n\n"
                f"No valid ordering or path satisfies all constraints simultaneously."
            )
            lat_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            turn_entry["latency_ms"] = lat_ms
            turn_entry["tok_s"] = 0.0
            yield ("token", {"text": reply})
            yield ("done", {"latency_ms": lat_ms, "tok_s": 0.0, "turn_history": self.turn_history[-40:]})
            return

        msgs: list[dict[str, str]] = [{"role": "system", "content": self._build_system_prompt()}]
        for turn in history[-10:]:
            if turn.get("role") in ("user", "assistant") and turn.get("content"):
                msgs.append({"role": turn["role"], "content": str(turn["content"])[:2000]})

        trig_str = ",".join(causal_triggers) if causal_triggers else "NONE"
        soft_str = ",".join(soft_warnings) if soft_warnings else "NONE"
        sentinel_short = self.mamba_model_id.split("/")[-1]
        live_ctx = (
            f"[LIVE CROSS-SPECIES TELEMETRY (SymbioteOS v9.0 Law 25 Harmonized): "
            f"Badge={epistemic_badge} | HardTriggers={trig_str} | SoftBand={soft_str} | OrganEligible={organ_eligible} | "
            f"{QWEN4_HOST_LABEL}(GPU, 8192/slot) slot={sense['qwen55b']['slot_name']} prob={sense['qwen55b']['prob']:.3f} "
            f"open_chat_p={sense['qwen55b']['open_chat_p']:.3f} coverage={sense['qwen55b']['organ_coverage']} "
            f"raw_margin={sense['qwen55b']['raw_cos_margin']:+.4f} (un-clamped, raw_near={sense['qwen55b']['raw_nearest_organ']}) | "
            f"{sentinel_short}(CPU-SSM, L{self.mamba_anchor_layer}, T={self.mamba_mpu_temp}) conf={sense['mamba130m']['conf']:.3f} eff_conf={sense['mamba130m']['eff_conf']:.3f} "
            f"open_chat_p={sense['mamba130m']['open_chat_p']:.3f} shift={sense['mamba130m']['ssm_shift']:.3f} | "
            f"CrossState={sense['cross_state']} harmonized_agree={sense['graded_agree']:.3f} | "
            f"Organ18={verdict.state} ({verdict.action}) raw_P={verdict.p_correct:.4f} calibrated_P={cal_p:.4f} | Mode={compute_mode}]"
        )
        parts = [user_message, live_ctx]
        if recalled_memories:
            mem_lines = "\n".join(f"- [{m['tag']} cos={m['cos']} sha={m['sha']}]: {m['text']}" for m in recalled_memories)
            parts.append(f"[RECALLED PERSISTENT MEMORY]:\n{mem_lines}")
        if organ_res is not None:
            parts.append(
                f"[VERIFIED COPROCESSOR RECEIPT ({organ_res['organ']} | {organ_res['verifier_status']})]: "
                f"{organ_res['summary']}\nPresent the exact verified result clearly and concisely without raw LaTeX."
            )
        msgs.append({"role": "user", "content": "\n\n".join(parts)})

        t_gen = time.perf_counter()
        n_chunks = 0
        thought_chunks = 0
        any_organ_fired = (organ_res is not None)
        cur_msgs = list(msgs)
        max_hops = 4 if organ_res is None else 0
        tag_prefix = "<organ_call"

        for hop_i in range(max_hops + 1):
            can_call_organ = (hop_i < max_hops)
            buf_mode = can_call_organ
            organ_buf = ""
            captured_call: tuple[str, str] | None = None
            hop_think = use_thinking if hop_i == 0 else False
            max_toks = 3072 if hop_think else 2048

            for kind, piece in self.qwen4.stream_chat(cur_msgs, max_tokens=max_toks, temperature=0.50 if hop_i == 0 else 0.35, enable_thinking=hop_think):
                n_chunks += 1
                if kind == "thought":
                    thought_chunks += 1
                    yield ("thought", {"text": piece})
                    continue
                if buf_mode:
                    organ_buf += piece
                    stripped = organ_buf.lstrip()
                    if not stripped:
                        continue
                    if stripped.startswith(tag_prefix):
                        m_call = re.search(r'<organ_call\s+name=["\']([^"\']+)["\']\s*>([\s\S]*?)</organ_call>', stripped, flags=re.I)
                        if m_call:
                            captured_call = (m_call.group(1).strip(), m_call.group(2).strip())
                            break
                        if len(stripped) > 4000:
                            buf_mode = False
                            yield ("token", {"text": organ_buf})
                            organ_buf = ""
                    elif tag_prefix.startswith(stripped) and len(stripped) < len(tag_prefix):
                        continue
                    else:
                        buf_mode = False
                        yield ("token", {"text": organ_buf})
                        organ_buf = ""
                else:
                    yield ("token", {"text": piece})

            if buf_mode and organ_buf and captured_call is None:
                yield ("token", {"text": organ_buf})

            if captured_call is None:
                break

            org_name, org_payload = captured_call
            any_organ_fired = True
            yield ("organ_call", {"hop": hop_i + 1, "organ": org_name, "payload": org_payload})
            dyn_res = self._dispatch_native_organ_call(org_name, org_payload)
            turn_entry["organ"] = dyn_res["organ"]
            turn_entry["organ_fired"] = True
            new_badge = "VERIFIED" if dyn_res["verifier_status"] == "EXACT_VERIFIED" else ("ABSTAIN" if dyn_res["verifier_status"] == "UNSAT" else "VERIFY")
            turn_entry["epistemic_badge"] = new_badge
            if dyn_res["verifier_status"] in ("EXACT_VERIFIED", "EXEC_FAIL"):
                self.record_calibration_outcome(verdict.p_correct, 1 if dyn_res["verifier_status"] == "EXACT_VERIFIED" else 0, sense["qwen55b"]["organ_coverage"], sense["cross_state"], f"Hop{hop_i+1}:{dyn_res['organ']}")
            yield ("organ_result", {
                "hop": hop_i + 1,
                "organ": dyn_res["organ"],
                "epistemic_badge": new_badge,
                "verifier_status": dyn_res["verifier_status"],
                "exact_value": dyn_res["exact_value"],
                "summary": dyn_res["summary"],
                "calibration_stats": self.get_calibration_stats(),
                "dag_hops": self.hop_counter,
                "dag_root": self.dag.summary()["root_hash"],
                "dag_valid": self.dag.verify_merkle_chain(),
                "dag_log": self.dag_log[-30:],
                "sleep_harvest_count": len(self.sleep_harvest),
                "sleep_harvest": self.sleep_harvest[-20:],
            })
            if dyn_res["verifier_status"] == "UNSAT":
                self.org18.blind_spot_buffer.record(dyn_res["organ"], user_message, dyn_res["summary"])
                reply = (
                    f"**[Organ 18: HONEST ABSTENTION | Contradiction Proved by {dyn_res['organ']}]**\n\n"
                    f"{dyn_res['summary']}\n\nNo valid solution satisfies all premises simultaneously."
                )
                yield ("token", {"text": reply})
                break

            cur_msgs.append({"role": "assistant", "content": f'<organ_call name="{org_name}">{org_payload}</organ_call>'})
            rem_hops = max_hops - hop_i - 1
            next_hint = (
                f"You may emit ONE more `<organ_call>` if another exact step is needed ({rem_hops} hops left), "
                "OR give the clear, concise final answer grounded strictly in the verified receipt(s) (no raw LaTeX)."
                if rem_hops > 0
                else "Now give the clear, concise final answer grounded strictly in all verified receipts (no `<organ_call>` tags, no raw LaTeX)."
            )
            cur_msgs.append({
                "role": "user",
                "content": f"[VERIFIED ORGAN RECEIPT #{hop_i+1} ({dyn_res['organ']} | {dyn_res['verifier_status']})]: {dyn_res['summary']}\n{next_hint}",
            })

        # Score Cross-Species Pre-Execution Intent Prediction!
        self.record_intent_outcome(p_intent_qwen, p_intent_mamba, any_organ_fired, user_message)

        thought_status = "CAPPED" if thought_chunks >= 740 else ("CLEAN" if thought_chunks > 0 else "OFF")
        gen_sec = max(0.05, time.perf_counter() - t_gen)
        lat_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        tok_s = round(n_chunks / gen_sec, 1)
        turn_entry["latency_ms"] = lat_ms
        turn_entry["tok_s"] = tok_s
        turn_entry["thought_tokens"] = thought_chunks
        turn_entry["thought_status"] = thought_status
        yield ("done", {
            "latency_ms": lat_ms,
            "tok_s": tok_s,
            "thought_tokens": thought_chunks,
            "thought_budget": 768,
            "thought_status": thought_status,
            "intent_stats": self.get_intent_stats(),
            "turn_history": self.turn_history[-30:],
        })

    def run_organ30_telemetry_audit(self) -> dict[str, Any]:
        """Organ 30: Deterministic Law 25 Telemetry Consistency & Rolling Drift Auditor."""
        lt = dict(self.last_turn_telemetry)
        merkle_ok = self.dag.verify_merkle_chain()
        root_sha = self.dag.summary()["root_hash"]
        if not lt:
            return {
                "ok": True,
                "consistent": True,
                "merkle_valid": merkle_ok,
                "merkle_root": root_sha[:16],
                "haircut_pct": 0.0,
                "turns_audited": len(self.turn_history),
                "summary": f"Organ 30 verified idle state cleanly (Merkle valid={merkle_ok}, root={root_sha[:14]}, hops={self.hop_counter}).",
            }
        rm = float(lt.get("raw_margin", 0.0))
        sh = float(lt.get("ssm_shift", 0.0))
        ag = float(lt.get("harmonized_agree", 1.0))
        badge = str(lt.get("epistemic_badge", "OPEN_CHAT"))
        trigs = list(lt.get("causal_triggers", []))
        rp = float(lt.get("raw_p", 0.9))
        cp = float(lt.get("calibrated_p", rp))
        haircut_pct = round(max(0.0, (rp - cp) / max(1e-6, rp)) * 100.0, 2)

        checks = {
            "hard_margin_rule": (rm >= -0.08) or any("NEG_MARGIN" in t for t in trigs),
            "hard_shift_rule": (sh <= 0.45) or any("HIGH_SHIFT" in t for t in trigs),
            "hard_agree_rule": (ag >= 0.35) or any("LOW_AGREE" in t for t in trigs),
            "no_false_open_chat": not (bool(trigs) and badge == "OPEN_CHAT"),
            "merkle_chain_valid": merkle_ok,
        }
        consistent = all(checks.values())
        recent = self.turn_history[-10:]
        mean_ag = round(sum(float(x.get("graded_agree", 1.0)) for x in recent) / max(1, len(recent)), 3)
        mean_sh = round(sum(float(x.get("ssm_shift", 0.0)) for x in recent) / max(1, len(recent)), 3)
        summary = (
            f"Organ 30 Deterministic Audit: consistent={consistent} ({sum(checks.values())}/{len(checks)} Law 25 invariants PASS), "
            f"Merkle valid={merkle_ok} (root {root_sha[:14]}, {self.hop_counter} hops), calibration haircut={haircut_pct}% "
            f"(rawP={rp:.4f} -> calP={cp:.4f}, organ_eligible={lt.get('organ_eligible')}), "
            f"rolling {len(recent)}-turn mean harmonized_agree={mean_ag}, mean ssm_shift={mean_sh}."
        )
        return {
            "ok": True,
            "consistent": consistent,
            "checks": checks,
            "merkle_valid": merkle_ok,
            "merkle_root": root_sha[:16],
            "haircut_pct": haircut_pct,
            "turns_audited": len(recent),
            "rolling_mean_agree": mean_ag,
            "rolling_mean_shift": mean_sh,
            "last_turn": lt,
            "summary": summary,
        }



def make_handler(engine: SymbioteSafeFlagshipEngine):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            print(f"[HTTP] {self.address_string()} - {fmt % args}", flush=True)

        def _send_json(self, code: int, obj: dict[str, Any]) -> None:
            raw = json.dumps(obj).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            self.wfile.write(raw)

        def do_GET(self) -> None:
            if self.path in ("/", "/index.html"):
                raw = PORTAL_HTML_PATH.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.close_connection = True
                self.wfile.write(raw)
                return
            if self.path == "/api/status":
                self._send_json(200, {
                    "version": "9.0",
                    "ready": engine.ready,
                    "load_sec": engine.load_sec,
                    "gpu_owner": f"{QWEN4_HOST_LABEL} (Exclusive GPU, -c 16384 -np 2 = 8192/slot, 768t Think Cap)",
                    "cpu_sidecar": f"{engine.mamba_model_id.split('/')[-1]} BF16 L{engine.mamba_anchor_layer} T={engine.mamba_mpu_temp} + Law 25 MPU + Organs 16..30 (0 MB GPU VRAM)",
                    "mamba_model_id": engine.mamba_model_id,
                    "mamba_anchor_layer": engine.mamba_anchor_layer,
                    "mamba_mpu_loaded": engine.mpu_mamba is not None,
                    "mamba_mpu_temp": engine.mamba_mpu_temp,
                    "intent_stats": engine.get_intent_stats(),
                    "workspace_root": str(engine.workspace_agent.root),
                    "workspace_proposals": engine.workspace_agent.list_proposals(),
                    "dag_hops": engine.hop_counter,
                    "dag_root": engine.dag.summary()["root_hash"],
                    "dag_valid": engine.dag.verify_merkle_chain(),
                    "dag_log": engine.dag_log[-30:],
                    "sleep_harvest_count": len(engine.sleep_harvest),
                    "sleep_harvest": engine.sleep_harvest[-20:],
                    "blind_spot_count": len(engine.org18.blind_spot_buffer.events),
                    "blind_spots": engine.org18.blind_spot_buffer.events[-20:],
                    "genesis_count": len(engine.genesis_organs),
                    "genesis_organs": engine.genesis_organs[-20:],
                    "turn_history": engine.turn_history[-40:],
                    "missions": engine.mission_engine.missions[-20:],
                    "mission_count": len(engine.mission_engine.missions),
                    "calibration_stats": engine.get_calibration_stats(),
                    "sessions": engine.list_sessions(),
                    "memory_count": len(engine.semantic_memories),
                    "memories": [
                        {"id": m["id"], "text": m["text"], "tag": m.get("tag", "mem"), "sha": m.get("sha", ""), "ts": m.get("ts", "")}
                        for m in engine.semantic_memories[-20:]
                    ],
                })
                return
            if self.path == "/api/sessions":
                self._send_json(200, {"sessions": engine.list_sessions()})
                return
            if self.path == "/api/telemetry/audit":
                self._send_json(200, engine.run_organ30_telemetry_audit())
                return
            if self.path == "/api/telemetry/replay":
                self._send_json(200, {
                    "ok": True,
                    "merkle_valid": engine.dag.verify_merkle_chain(),
                    "merkle_root": engine.dag.summary()["root_hash"],
                    "turns": engine.turn_history[-40:],
                    "dag_log": engine.dag_log[-40:],
                })
                return
            if self.path.startswith("/api/workspace/files"):
                try:
                    parsed = urllib.parse.urlparse(self.path)
                    qs = urllib.parse.parse_qs(parsed.query)
                    sub = (qs.get("subpath") or [""])[0]
                    self._send_json(200, {
                        "ok": True,
                        "root": str(engine.workspace_agent.root),
                        "files": engine.workspace_agent.list_files(subpath=sub, max_files=120),
                        "proposals": engine.workspace_agent.list_proposals(),
                    })
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path.startswith("/api/genesis_qr"):
                try:
                    parsed = urllib.parse.urlparse(self.path)
                    qs = urllib.parse.parse_qs(parsed.query)
                    name = (qs.get("name") or [""])[0]
                    png_bytes, meta = engine.export_genesis_qr(name)
                    self.send_response(200)
                    self.send_header("Content-Type", "image/png")
                    self.send_header("Content-Disposition", f'inline; filename="{name}.qr.png"')
                    self.send_header("X-QR-Version", str(meta["version"]))
                    self.send_header("X-QR-Bytes", str(meta["compressed_bytes"]))
                    self.send_header("Content-Length", str(len(png_bytes)))
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.close_connection = True
                    self.wfile.write(png_bytes)
                except Exception as e:
                    self._send_json(404, {"error": str(e)})
                return
            self.send_error(404)

        def do_POST(self) -> None:
            def _read_json() -> dict[str, Any]:
                length = int(self.headers.get("Content-Length", "0"))
                return json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}

            if self.path == "/api/dag_demo":
                try:
                    self._send_json(200, engine.run_multihop_dag_demo())
                except Exception as e:
                    traceback.print_exc()
                    self._send_json(500, {"error": str(e)})
                return
            if self.path == "/api/calibrate":
                try:
                    self._send_json(200, engine.run_empirical_calibration())
                except Exception as e:
                    traceback.print_exc()
                    self._send_json(500, {"error": str(e)})
                return
            if self.path == "/api/mine_blindspots":
                try:
                    mounted = {g["name"] for g in engine.genesis_organs}
                    self._send_json(200, mine_blindspot_clusters(MERKLE_LEDGER_PATH, CALIBRATION_LOG_PATH, mounted))
                except Exception as e:
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/sentinel/switch":
                try:
                    b = _read_json()
                    mid = str(b.get("model_id", "state-spaces/mamba-370m-hf")).strip()
                    self._send_json(200, engine.switch_sentinel(mid))
                except Exception as e:
                    traceback.print_exc()
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/sleep/consolidate":
                try:
                    self._send_json(200, engine.run_sleep_consolidation())
                except Exception as e:
                    traceback.print_exc()
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/workspace/read":
                try:
                    b = _read_json()
                    self._send_json(200, engine.workspace_agent.read_file(str(b.get("path", "")), int(b.get("start_line", 1)), int(b.get("end_line", 160))))
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/workspace/search":
                try:
                    b = _read_json()
                    self._send_json(200, {"ok": True, "hits": engine.workspace_agent.search_code(str(b.get("query", "")))})
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/workspace/pytest":
                try:
                    b = _read_json()
                    res = engine.workspace_agent.run_pytest_readonly(str(b.get("target", "tests")))
                    engine._record_dag_hop("WorkspacePytest", str(b.get("target", "tests")), f"ok={res.get('ok')} ({res.get('elapsed_ms', 0)}ms)", kind="WORKSPACE")
                    res["dag_hops"] = engine.hop_counter
                    res["dag_root"] = engine.dag.summary()["root_hash"]
                    res["dag_log"] = engine.dag_log[-30:]
                    self._send_json(200, res)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/workspace/propose_diff":
                try:
                    b = _read_json()
                    rel = str(b.get("path", "")).strip()
                    instr = str(b.get("instruction", "")).strip()
                    if not rel or not instr:
                        self._send_json(400, {"ok": False, "error": "Both path and instruction are required."})
                        return
                    res = engine.workspace_agent.propose_edit_via_qwen(engine.qwen4, rel, instr)
                    self._send_json(200, res)
                except Exception as e:
                    traceback.print_exc()
                    self._send_json(500, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/workspace/apply_diff":
                try:
                    b = _read_json()
                    pid = str(b.get("proposal_id", "")).strip()
                    res = engine.workspace_agent.apply_proposal(pid)
                    if res.get("ok"):
                        root = engine._record_dag_hop("WorkspaceDiffApplied", f"{res['path']} (+{res['lines_added']}/-{res['lines_removed']})", f"SHA:{res['after_sha256']}", kind="WORKSPACE")
                        res["dag_hops"] = engine.hop_counter
                        res["dag_root"] = root
                        res["dag_log"] = engine.dag_log[-30:]
                    self._send_json(200, res)
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/workspace/reject_diff":
                try:
                    b = _read_json()
                    self._send_json(200, engine.workspace_agent.reject_proposal(str(b.get("proposal_id", "")).strip()))
                except Exception as e:
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/sessions/save":
                try:
                    b = _read_json()
                    self._send_json(200, engine.save_session(str(b.get("id", f"s_{int(time.time())}")), str(b.get("title", "")), b.get("messages", [])))
                except Exception as e:
                    self._send_json(500, {"error": str(e)})
                return
            if self.path == "/api/sessions/load":
                try:
                    b = _read_json()
                    self._send_json(200, engine.load_session(str(b.get("id", ""))))
                except Exception as e:
                    self._send_json(500, {"error": str(e)})
                return
            if self.path == "/api/sessions/delete":
                try:
                    b = _read_json()
                    self._send_json(200, engine.delete_session(str(b.get("id", ""))))
                except Exception as e:
                    self._send_json(500, {"error": str(e)})
                return
            if self.path == "/api/memory/add":
                try:
                    b = _read_json()
                    self._send_json(200, engine.add_semantic_memory(str(b.get("text", "")), str(b.get("tag", "pinned"))))
                except Exception as e:
                    self._send_json(500, {"error": str(e)})
                return
            if self.path == "/api/genesis":
                try:
                    body = _read_json()
                    spec = str(body.get("spec", "Compute gcd(a, b)")).strip()
                    self._send_json(200, engine.run_live_organ_genesis(spec))
                except Exception as e:
                    traceback.print_exc()
                    self._send_json(500, {"error": str(e)})
                return
            if self.path == "/api/genesis_run":
                try:
                    body = _read_json()
                    name = str(body.get("name", "")).strip()
                    arg_expr = str(body.get("arg", "")).strip()
                    self._send_json(200, engine.execute_genesis_organ(name, arg_expr))
                except Exception as e:
                    traceback.print_exc()
                    self._send_json(500, {"error": str(e)})
                return
            if self.path == "/api/genesis_qr_import":
                try:
                    body = _read_json()
                    b64 = str(body.get("png_base64", ""))
                    if "," in b64:
                        b64 = b64.split(",", 1)[1]
                    png_bytes = base64.b64decode(b64)
                    self._send_json(200, engine.import_genesis_qr(png_bytes))
                except Exception as e:
                    traceback.print_exc()
                    self._send_json(400, {"ok": False, "error": str(e)})
                return
            if self.path == "/api/mission/run":
                try:
                    body = _read_json()
                    goal = str(body.get("goal", "")).strip()
                    allow_gen = bool(body.get("allow_genesis", True))
                    if not goal:
                        self._send_json(400, {"error": "Empty mission goal"})
                        return
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                    self.send_header("Cache-Control", "no-cache")
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.close_connection = True
                    for ev, payload in engine.mission_engine.run_mission_stream(goal, allow_genesis=allow_gen):
                        frame = f"event: {ev}\ndata: {json.dumps(payload)}\n\n".encode("utf-8")
                        self.wfile.write(frame)
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
                    pass
                except Exception as e:
                    traceback.print_exc()
                    try:
                        frame = f"event: mission_error\ndata: {json.dumps({'error': str(e)})}\n\n".encode("utf-8")
                        self.wfile.write(frame)
                        self.wfile.flush()
                    except Exception:
                        pass
                return
            if self.path != "/api/chat_stream":
                self.send_error(404)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                msg = str(body.get("message", "")).strip()
                hist = body.get("history", [])
                tmode = str(body.get("thinking_mode", "auto")).strip()
                if not msg:
                    self._send_json(400, {"error": "Empty message"})
                    return
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "close")
                self.end_headers()
                self.close_connection = True
                for ev, payload in engine.stream_chat(msg, hist if isinstance(hist, list) else [], thinking_mode=tmode):
                    frame = f"event: {ev}\ndata: {json.dumps(payload)}\n\n".encode("utf-8")
                    self.wfile.write(frame)
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
                pass
            except Exception as e:
                traceback.print_exc()
                try:
                    frame = f"event: token\ndata: {json.dumps({'text': f'Error: {e}'})}\n\n".encode("utf-8")
                    self.wfile.write(frame)
                    self.wfile.flush()
                except Exception:
                    pass

    return Handler


class ThreadedServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main() -> int:
    engine = SymbioteSafeFlagshipEngine()
    server = ThreadedServer((HOST, PORT), make_handler(engine))
    print(f"[SymbioteOS v3.0 Safe-GPU Flagship] Listening at http://{HOST}:{PORT}", flush=True)
    server.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
