"""Exclusive-GPU Qwen4 llama-server runtime client (Slot-0 chat / Slot-1 embedding)."""
from __future__ import annotations

import atexit
import json
import os
import subprocess
import tempfile
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np

from symbioteos.local_security import (
    attach_kill_on_close_job,
    close_job_handle,
    silent_subprocess_kwargs,
)
from symbioteos.runtime_paths import (
    QWEN4_GGUF,
    QWEN4_HOST_LABEL,
    QWEN4_PORT,
    QWEN4_SRV_EXE,
    _discover_llama_server,
)


class Qwen4ExclusiveGPURuntime:
    """Sole GPU owner: native C++ llama-server.exe with exact proven flags from Papers V..XII."""

    def __init__(self, port: int = QWEN4_PORT) -> None:
        self.port = int(port)
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.proc: subprocess.Popen[Any] | None = None
        self._job_handle: int | None = None
        self.log_f: Any = None
        self.available = False
        self.status_detail = "Standby"
        self.lock = threading.Lock()

    def _is_healthy(self) -> bool:
        try:
            with urllib.request.urlopen(f"{self.base_url}/health", timeout=1.5) as r:
                return json.loads(r.read().decode("utf-8")).get("status") == "ok"
        except Exception:
            return False

    def start(self) -> bool:
        if self._is_healthy():
            print(f"[Qwen4-55.5B GPU] Reusing healthy llama-server on port {self.port}", flush=True)
            self.available = True
            self.status_detail = f"Reused active GPU core on :{self.port}"
            return True
        if not Path(QWEN4_SRV_EXE).exists() or not QWEN4_GGUF.exists():
            raise FileNotFoundError(f"Missing Qwen4 binary or GGUF: {QWEN4_SRV_EXE} / {QWEN4_GGUF}")
        t0 = time.perf_counter()
        log_path = Path(tempfile.gettempdir()) / f"symbiote_qwen4_safe_{self.port}.log"
        self.log_f = open(log_path, "w", encoding="utf-8")
        turbo_k4 = os.environ.get("SYMBIOTE_TURBO_K4", "0") == "1"
        cmd = [
            QWEN4_SRV_EXE,
            "-m", str(QWEN4_GGUF),
            "--port", str(self.port),
            "--host", "127.0.0.1",
            "-ngl", "99",
            "-c", "16384",
            "-np", "2",
            "--kv-unified",
            "--no-reasoning-preserve",
            "-ctk", "q8_0",
            "-ctv", "q8_0",
            "-b", "2048",
            "-ub", "2048",
            "--flash-attn", "on",
            "--ctx-checkpoints", "16",
            "--cache-reuse", "256",
            "--threads-http", "4",
            "--embeddings",
            "--pooling", "last",
            "--embd-normalize", "-1",
            "--reasoning-format", "deepseek",
            "--reasoning-budget", "1024",
        ]
        if turbo_k4:
            cmd.extend(["--override-kv", "qwen4exp.expert_used_count=int:4"])
        spec_type = os.environ.get("SYMBIOTE_SPEC_TYPE", "none").strip().lower()
        if spec_type in ("ngram-simple", "ngram-cache", "ngram-mod", "ngram-map-k", "ngram-map-k4v"):
            cmd.extend(["--spec-type", spec_type])
        k_lbl = "k=4 Turbo" if turbo_k4 else "k=8 Full"
        self.status_detail = f"Loading Qwen4-35B GGUF ({k_lbl}) on GPU..."
        print(f"[{QWEN4_HOST_LABEL} GPU] Starting SymbioteOS v40.0 silent llama-server (-c 16384 -np 2 --kv-unified --no-reasoning-preserve, {k_lbl}, spec={spec_type}) on port {self.port}...", flush=True)
        self.proc = subprocess.Popen(
            cmd,
            stdout=self.log_f,
            stderr=subprocess.STDOUT,
            **silent_subprocess_kwargs(),
        )
        self._job_handle = attach_kill_on_close_job(self.proc)
        atexit.register(self.stop)
        for i in range(480):
            if self.proc.poll() is not None:
                self.status_detail = f"llama-server exited early (rc={self.proc.returncode})"
                raise RuntimeError(f"llama-server exited early (rc={self.proc.returncode}). Log: {log_path}")
            if self._is_healthy():
                self.available = True
                dt = round(time.perf_counter() - t0, 2)
                self.status_detail = f"Exclusive GPU online ({k_lbl}, {dt}s)"
                print(f"[{QWEN4_HOST_LABEL} GPU] ONLINE in {dt:.2f}s (Exclusive GPU, ~38+ tok/s)!", flush=True)
                return True
            if i > 0 and i % 8 == 0:
                self.status_detail = f"Mounting GPU layers ({k_lbl}, {time.perf_counter() - t0:.1f}s)..."
            time.sleep(0.25)
        self.status_detail = "Timed out waiting for GPU /health"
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
        if self._job_handle is not None:
            close_job_handle(self._job_handle)
            self._job_handle = None
        if self.log_f is not None:
            try:
                self.log_f.close()
            except Exception:
                pass
            self.log_f = None

    def embed_last(self, text: str) -> np.ndarray | None:
        try:
            with self.lock:
                # Pin embeddings strictly to Slot 1 so Slot 0's persistent chat KV cache is NEVER evicted!
                req = urllib.request.Request(
                    f"{self.base_url}/embedding",
                    data=json.dumps({"content": text, "id_slot": 1}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(req, timeout=20) as r:
                    data = json.loads(r.read().decode("utf-8"))
            emb = data[0]["embedding"]
            if isinstance(emb[0], list):
                emb = emb[0]
            return np.asarray(emb[:2048], dtype=np.float32)
        except Exception as e:
            print(f"[{QWEN4_HOST_LABEL} GPU] embed warning: {e}", flush=True)
            return None

    def stream_chat(
        self,
        messages: list[dict[str, str]],
        max_tokens: int = 2048,
        temperature: float = 0.55,
        enable_thinking: bool = False,
        reasoning_budget: int = 0,
        want_logprobs: bool = False,
    ):
        eff_max = max(int(max_tokens), int(reasoning_budget) + 1600) if enable_thinking else int(max_tokens)
        body: dict[str, Any] = {
            "messages": messages,
            "max_tokens": eff_max,
            "temperature": float(temperature),
            "stream": True,
            "id_slot": 0,
            "cache_prompt": True,
            "chat_template_kwargs": {"enable_thinking": bool(enable_thinking)},
        }
        if want_logprobs:
            body["logprobs"] = True
            body["top_logprobs"] = 5
        if enable_thinking and reasoning_budget > 0:
            body["reasoning_budget"] = int(reasoning_budget)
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
                        ch0 = chunk["choices"][0]
                        delta = ch0.get("delta", {})
                        lp = ch0.get("logprobs")
                        if lp:
                            yield ("logprobs", lp)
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

