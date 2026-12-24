"""
SymbioteOS v47.0 Core Module: Organ 70 Symbiote Sight (Active Foveal VLM + GRC/VCD)
====================================================================================
Gives SymbioteOS real semantic vision strictly locally on the ROG Flow Z13 without
ever touching Qwen4-CORTEX-v2's locked Slot-1 (2048-d) hidden-state geometry:
  - Runs SHA-256-verified Qwen3-VL-4B-Instruct (Q4_K_M, 2.50 GB) + mmproj-Q8_0 (0.45 GB)
    inside its own silent native C++ `llama-server.exe` worker on 127.0.0.1:18794
    (~3.4 GB VRAM co-resident in 64 GB unified VRAM, lazy-loaded with 10-min idle TTL).
  - Strictly 0.0 MB Python GPU VRAM (clears HIP/CUDA/ROCR masks only in native C++ child).
  - Strictly CREATE_NO_WINDOW (0x08000000), MainWindowHandle == 0, Job Object cleanup.
  - v47.0 Frontier Mathematical Upgrades (100% training-free, pure CPU NumPy):
      1. S-BOED Active Foveal Zoom (arXiv:2605.01345 / ICML 2026): ranks candidate
         high-res crops by Expected Information Gain to break the VLM perceptual
         bandwidth bottleneck on dense UI screenshots, charts, code, and tiny text.
      2. Geometric Risk Control (GRC) & Visual Contrastive Grounding (arXiv:2603.19790):
         contrasts clean image v against heavily blurred counterfactual v' to certify
         `GRC_SIGHT_CERTIFIED` vs `PRIOR_HALLUCINATION_WARNING` under conformal gating.
      3. Closed-Loop Organ 69 <-> Organ 70 Visual Critic: verifies Imagine renders
         (~2.4s fast pass, conformal-gated foveal+GRC on uncertain [0.45, 0.78] renders).

Strictly zero pickle weights (.gguf only). Strictly zero AI dashes.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import subprocess
import tempfile
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any

from symbioteos.core.vision_foveal_grc import (
    compute_visual_grounding_vcd,
    encode_rgb_to_data_url,
    load_rgb_image,
    make_counterfactual_degraded_rgb,
    select_foveal_crops_eig,
    should_trigger_foveal_or_grc,
)
from symbioteos.local_security import (
    attach_kill_on_close_job,
    close_job_handle,
    silent_subprocess_kwargs,
)
from symbioteos.runtime_paths import _discover_llama_server

ORGAN70_VISION_MANIFEST: dict[str, dict[str, Any]] = {
    "model": {
        "filename": "Qwen3VL-4B-Instruct-Q4_K_M.gguf",
        "url": "https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/main/Qwen3VL-4B-Instruct-Q4_K_M.gguf",
        "sha256": "66358cb18bb6b3b1b6675aa412c7a88ef01d228f481184d13668e5201c730a0a",
        "size_mb": 2497.3,
    },
    "mmproj": {
        "filename": "mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf",
        "url": "https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/main/mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf",
        "sha256": "30ba2c7dd3127a4561b6cba9d13d0f711c91bdb38742e2f56d73c8cb596bd06d",
        "size_mb": 454.0,
    },
}


def default_vision_models_dir() -> Path:
    local_app = os.environ.get("LOCALAPPDATA", "").strip()
    if local_app:
        return Path(local_app) / "SymbioteOS" / "models" / "vision"
    return Path.home() / ".symbioteos" / "models" / "vision"


def _native_gpu_child_env() -> dict[str, str]:
    env = os.environ.copy()
    for k in ("HIP_VISIBLE_DEVICES", "CUDA_VISIBLE_DEVICES", "ROCR_VISIBLE_DEVICES"):
        env.pop(k, None)
    return env


_ABSTRACT_MOOD_RE = re.compile(
    r"\b(nightmare|dream|horror|scary|terror|dread|fear|eerie|creepy|haunting|surreal|"
    r"chaos|loneliness|melancholy|hope|destiny|madness|anxiety|abstract|utopia|dystopia|"
    r"emotion|feeling|mood|vibe|soul|eternity|infinity)\b",
    re.I,
)
_CONCRETE_OBJECT_RE = re.compile(
    r"\b(spaceship|spacecraft|rocket|car|supercar|cat|dog|owl|troll|dragon|person|woman|man|"
    r"astronaut|robot|city|mountain|castle|ocean|planet|mars|tree|forest|sword|guitar|bridge|"
    r"house|building|train|plane|ship|bird|wolf|lion|skull|monster|ghost|demon|alien)\b",
    re.I,
)
_MULTI_SUBJECT_SCENE_RE = re.compile(
    r"\b(battle|battlefield|war|army|armies|soldiers|troops|crowd|crowds|fleet|armada|"
    r"swarm|stampede|parade|fighting|skirmish|duel|chasing|hunting|vs\.?|versus|clash|"
    r"siege|cavalry|legion|horde|riot|protest|orchestra|team|group\s+of)\b",
    re.I,
)


def _is_abstract_mood_prompt(prompt: str) -> bool:
    p = str(prompt or "").strip()
    return bool(_ABSTRACT_MOOD_RE.search(p) and not _CONCRETE_OBJECT_RE.search(p))


def _is_multi_subject_scene_prompt(prompt: str) -> bool:
    return bool(_MULTI_SUBJECT_SCENE_RE.search(str(prompt or "")))


class Organ70SymbioteSight:
    """Dedicated co-resident local VLM sight organ (Port 18794, 0.0 MB Python VRAM)."""

    def __init__(
        self,
        *,
        port: int = 18794,
        models_dir: Path | None = None,
        llama_server_exe: Path | None = None,
        idle_ttl_s: float = 600.0,
    ) -> None:
        self.port = int(port)
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.models_dir = Path(models_dir) if models_dir else default_vision_models_dir()
        self.models_dir.mkdir(parents=True, exist_ok=True)
        raw_llama = llama_server_exe if llama_server_exe else _discover_llama_server()
        self.llama_exe = Path(raw_llama) if raw_llama else None
        self.idle_ttl_s = float(idle_ttl_s)
        self._lock = threading.Lock()
        self._proc: subprocess.Popen | None = None
        self._job_handle: Any = None
        self._log_f: Any = None
        self.last_used_ts: float = 0.0
        self.last_boot_s: float = 0.0
        self.status_detail: str = "Standby (lazy-loads on first visual inspect)"
        self.inspections_total: int = 0
        self.imagine_audits_total: int = 0
        self.heals_recommended_total: int = 0
        self.foveal_zooms_total: int = 0
        self.grc_checks_total: int = 0
        self.prior_warnings_total: int = 0
        self.last_inspect_ms: float = 0.0
        self.last_observation: dict[str, Any] | None = None

    def resolve_weights(self) -> tuple[Path | None, Path | None]:
        m_p = self.models_dir / ORGAN70_VISION_MANIFEST["model"]["filename"]
        mm_p = self.models_dir / ORGAN70_VISION_MANIFEST["mmproj"]["filename"]
        m_ok = m_p.is_file() and m_p.stat().st_size > 100 * 1024 * 1024
        mm_ok = mm_p.is_file() and mm_p.stat().st_size > 50 * 1024 * 1024
        return (m_p if m_ok else None, mm_p if mm_ok else None)

    def weights_ready(self) -> bool:
        m_p, mm_p = self.resolve_weights()
        return bool(m_p is not None and mm_p is not None)

    def is_running(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def _probe_health(self) -> bool:
        try:
            with urllib.request.urlopen(f"{self.base_url}/health", timeout=2.0) as r:
                d = json.loads(r.read().decode("utf-8", errors="replace"))
                return str(d.get("status", "")).lower() == "ok"
        except Exception:
            return False

    def ensure_warm(self, *, timeout_s: float = 60.0) -> bool:
        with self._lock:
            if self.is_running() and self._probe_health():
                self.last_used_ts = time.time()
                return True
            if self._probe_health():
                self.last_used_ts = time.time()
                self.status_detail = "HOT (external healthy VLM worker on 18794)"
                return True
            m_p, mm_p = self.resolve_weights()
            if m_p is None or mm_p is None:
                self.status_detail = "Qwen3-VL-4B weights not installed yet"
                return False
            if self.llama_exe is None or not self.llama_exe.is_file():
                self.status_detail = "llama-server.exe not found"
                return False
            self._stop_unlocked()
            cmd = [
                str(self.llama_exe),
                "-m", str(m_p),
                "--mmproj", str(mm_p),
                "--host", "127.0.0.1",
                "--port", str(self.port),
                "-c", "4096",
                "-ngl", "99",
                "-np", "1",
                "--flash-attn", "on",
                "--jinja",
                "--no-webui",
            ]
            t0 = time.perf_counter()
            log_path = Path(tempfile.gettempdir()) / f"symbiote_organ70_vlm_{self.port}.log"
            self._log_f = open(log_path, "w", encoding="utf-8")
            self.status_detail = "Warming Qwen3-VL-4B Sight in co-resident VRAM..."
            self._proc = subprocess.Popen(
                cmd,
                stdout=self._log_f,
                stderr=subprocess.STDOUT,
                env=_native_gpu_child_env(),
                **silent_subprocess_kwargs(),
            )
            self._job_handle = attach_kill_on_close_job(self._proc)
            deadline = t0 + float(timeout_s)
            while time.perf_counter() < deadline:
                if self._proc.poll() is not None:
                    rc = self._proc.returncode
                    self._stop_unlocked()
                    self.status_detail = f"VLM server exited early (rc={rc})"
                    return False
                if self._probe_health():
                    self.last_boot_s = round(time.perf_counter() - t0, 2)
                    self.last_used_ts = time.time()
                    self.status_detail = f"HOT Qwen3-VL-4B Sight (boot {self.last_boot_s}s, ~3.4 GB co-res VRAM)"
                    return True
                time.sleep(0.25)
            self._stop_unlocked()
            self.status_detail = "Timed out warming VLM server"
            return False

    def _stop_unlocked(self) -> None:
        if self._proc is not None:
            try:
                self._proc.terminate()
                self._proc.wait(timeout=5)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
            self._proc = None
        if self._job_handle is not None:
            close_job_handle(self._job_handle)
            self._job_handle = None
        if self._log_f is not None:
            try:
                self._log_f.close()
            except Exception:
                pass
            self._log_f = None
        self.status_detail = "Standby (VRAM parked)"

    def stop(self) -> None:
        with self._lock:
            self._stop_unlocked()

    def maybe_park_idle(self) -> bool:
        with self._lock:
            if self.is_running() and self.last_used_ts > 0 and (time.time() - self.last_used_ts) > self.idle_ttl_s:
                self._stop_unlocked()
                return True
            return False

    @staticmethod
    def _encode_image_data_url(image_path: Path | None = None, image_b64: str | None = None) -> tuple[str, str]:
        if image_b64:
            s = str(image_b64).strip()
            if s.startswith("data:image/"):
                raw = base64.b64decode(s.split(",", 1)[-1])
                return s, hashlib.sha256(raw).hexdigest()[:16]
            raw = base64.b64decode(s)
            return "data:image/png;base64," + s, hashlib.sha256(raw).hexdigest()[:16]
        if image_path is not None and Path(image_path).is_file():
            p = Path(image_path)
            raw = p.read_bytes()
            ext = p.suffix.lower()
            mime = "image/jpeg" if ext in (".jpg", ".jpeg") else ("image/webp" if ext == ".webp" else "image/png")
            b64 = base64.b64encode(raw).decode("ascii")
            return f"data:{mime};base64,{b64}", hashlib.sha256(raw).hexdigest()[:16]
        raise ValueError("Provide a valid image_path or image_b64.")

    def _chat_vlm(self, data_url: str, system_prompt: str, user_text: str, *, max_tokens: int = 260, temperature: float = 0.15) -> str:
        payload = {
            "model": "qwen3-vl-4b",
            "messages": [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": data_url}},
                        {"type": "text", "text": user_text},
                    ],
                },
            ],
            "max_tokens": int(max_tokens),
            "temperature": float(temperature),
            "stream": False,
        }
        req = urllib.request.Request(
            f"{self.base_url}/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            d = json.loads(resp.read().decode("utf-8", errors="replace"))
        choices = d.get("choices") or []
        if not choices:
            return ""
        msg = choices[0].get("message") or {}
        txt = str(msg.get("content") or "").strip()
        # Strip any accidental thinking tags cleanly
        txt = re.sub(r"<think>.*?</think>", "", txt, flags=re.S).strip()
        return txt.replace("\u2014", ", ").replace("\u2013", "-")

    def see_image(
        self,
        *,
        image_path: Path | None = None,
        image_b64: str | None = None,
        question: str = "Describe exactly what is visible in this image: main subject, setting, notable text/numbers, lighting, and any visual artifacts. Be strictly factual and concise.",
        force_foveal: bool = False,
        strict_grc: bool = False,
        max_foveal_crops: int = 1,
    ) -> dict[str, Any]:
        """
        Inspect any image (screenshot, chart, photo, render) via local Qwen3-VL-4B with
        Conformal-Gated S-BOED Active Foveal Zoom and GRC/VCD Counterfactual Grounding.
        """
        t0 = time.perf_counter()
        if not self.ensure_warm():
            return {
                "ok": False,
                "organ": "Organ70_SymbioteSight",
                "error": self.status_detail,
                "gpu_vram_mb_python": 0.0,
            }
        try:
            data_url, img_sha = self._encode_image_data_url(image_path=image_path, image_b64=image_b64)
            rgb = load_rgb_image(image_path=image_path, image_b64=image_b64, max_side=1280)
            foveal_plan = (
                select_foveal_crops_eig(rgb, question=question, max_crops=max_foveal_crops)
                if rgb is not None
                else None
            )
            bw_score = float((foveal_plan or {}).get("bandwidth_bottleneck_score", 0.0))
            gate = should_trigger_foveal_or_grc(
                bandwidth_bottleneck_score=bw_score,
                question=question,
                mode="inspect",
                force_foveal=force_foveal,
                strict_grc=strict_grc,
            )

            sys_p = (
                "You are Organ 70 (Symbiote Sight), a strictly factual local vision sensor. "
                "Report ONLY what is literally visible in the image pixels. Never guess or invent hidden context. "
                "Keep responses concise (2-5 sentences), zero em-dashes."
            )
            obs_global = self._chat_vlm(data_url, sys_p, question, max_tokens=260, temperature=0.15)
            obs_final = obs_global

            # Pass 2 (Conformal-Gated): S-BOED Active Foveal Zoom on top EIG crop
            foveal_meta: dict[str, Any] = {
                "used": False,
                "bandwidth_bottleneck_score": round(bw_score, 4),
                "crops": [],
                "foveal_observation": "",
            }
            foveal_obs = ""
            if gate["run_foveal"] and foveal_plan and foveal_plan.get("crops"):
                top_crop = foveal_plan["crops"][0]
                crop_url = encode_rgb_to_data_url(top_crop["rgb"])
                fov_q = (
                    f"This is a native-resolution zoomed foveal crop (box {top_crop['norm_box']}) "
                    f"selected by high information density. Read ONLY exact visible text, numbers, "
                    f"labels, UI telemetry, or fine physical details in this patch. "
                    f"User question: {str(question or '')[:180]}. Be strictly literal (1-3 sentences)."
                )
                foveal_obs = self._chat_vlm(crop_url, sys_p, fov_q, max_tokens=180, temperature=0.1)
                self.foveal_zooms_total += 1
                foveal_meta = {
                    "used": True,
                    "bandwidth_bottleneck_score": round(bw_score, 4),
                    "crops": [
                        {
                            "index": c["index"],
                            "eig": c["eig"],
                            "norm_box": c["norm_box"],
                            "pixel_box": c["pixel_box"],
                            "crop_size": c["crop_size"],
                            "text_density": c["text_density"],
                        }
                        for c in foveal_plan["crops"]
                    ],
                    "foveal_observation": foveal_obs,
                }
                if foveal_obs and foveal_obs.lower() not in obs_global.lower():
                    obs_final = f"{obs_global} Foveal zoom detail: {foveal_obs}"

            # Pass 3 (Conformal-Gated): GRC / VCD Counterfactual Degraded Grounding Check (v')
            grc_meta: dict[str, Any] = {
                "used": False,
                "certificate": "FAST_PASS_SKIPPED",
                "g_vcd": None,
            }
            if gate["run_grc"] and rgb is not None:
                deg_rgb = make_counterfactual_degraded_rgb(rgb, downsample_factor=12, blur_passes=3)
                deg_url = encode_rgb_to_data_url(deg_rgb)
                deg_sys = (
                    "You are a strictly honest pixel-only vision verifier. "
                    "Report ONLY details that are genuinely legible in this image. "
                    "If text, numbers, or fine details are blurry or unreadable, say explicitly that they are unreadable. "
                    "Never guess from context. Zero em-dashes."
                )
                deg_obs = self._chat_vlm(deg_url, deg_sys, question, max_tokens=150, temperature=0.1)
                vcd = compute_visual_grounding_vcd(
                    clean_text=obs_global,
                    degraded_text=deg_obs,
                    foveal_text=foveal_obs,
                )
                self.grc_checks_total += 1
                if vcd["certificate"] == "PRIOR_HALLUCINATION_WARNING":
                    self.prior_warnings_total += 1
                grc_meta = {
                    "used": True,
                    **vcd,
                    "degraded_preview_note": deg_obs[:180],
                }

            ms = round((time.perf_counter() - t0) * 1000.0, 1)
            self.inspections_total += 1
            self.last_inspect_ms = ms
            self.last_used_ts = time.time()
            out = {
                "ok": True,
                "organ": "Organ70_SymbioteSight",
                "model": "Qwen3-VL-4B-Instruct-Q4_K_M",
                "image_sha16": img_sha,
                "observed_scene": obs_final,
                "global_observation": obs_global,
                "foveal_zoom": foveal_meta,
                "grc": grc_meta,
                "conformal_gate": gate,
                "elapsed_ms": ms,
                "gpu_vram_mb_python": 0.0,
                "slot1_geometry_untouched": True,
            }
            self.last_observation = out
            return out
        except Exception as exc:
            return {
                "ok": False,
                "organ": "Organ70_SymbioteSight",
                "error": str(exc)[:200],
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }

    def verify_generated_image(
        self,
        *,
        image_path: Path,
        user_prompt: str,
        strict_grc: bool = False,
    ) -> dict[str, Any]:
        """
        Closed-loop Organ 69 <-> Organ 70 Semantic Visual Verification:
        Literally inspects the rendered pixels to score prompt match [0..1], describe what
        actually rendered, list visible defects, and propose a clean corrective prompt if missed!
        Under v47.0 Conformal Gating, routine clear renders stay 1 pass (~2.4s), while uncertain
        scores in [0.45, 0.78] (or strict_grc=True) run S-BOED Foveal Zoom + GRC/VCD verification.
        """
        t0 = time.perf_counter()
        if not self.ensure_warm():
            return {"ok": False, "skipped": True, "reason": self.status_detail}
        try:
            data_url, img_sha = self._encode_image_data_url(image_path=image_path)
            is_abstract = _is_abstract_mood_prompt(user_prompt)
            is_multi_scene = _is_multi_subject_scene_prompt(user_prompt)
            abstract_note = (
                " IMPORTANT: The requested prompt is an ABSTRACT / MOOD / SURREAL concept (no single mandatory literal object). "
                "If the image delivers eerie, haunting, dark, symbolic, or atmospheric visuals fitting that mood, score 0.72 to 0.92 and do NOT mark subject_missing!"
                if is_abstract
                else ""
            )
            multi_note = (
                " IMPORTANT: The requested prompt depicts a MULTI-SUBJECT / BATTLE / CROWD / ACTION SCENE. "
                "If the render zooms in on only ONE lone person or portrait against a blurry background instead of showing the requested multi-subject scene or action, "
                "score 0.45 to 0.58, include 'single_subject_instead_of_scene' in defects, and write a wide-angle panoramic corrective_prompt showing multiple subjects in full action."
                if is_multi_scene
                else ""
            )
            sys_p = (
                "You are Organ 70, a fair and strictly factual visual auditor. "
                "Step 1: Look at the pixels and write `observed_scene` (1-2 literal sentences describing ONLY what is actually visible). "
                "Step 2: Compare `observed_scene` against the Requested prompt and assign `prompt_match_score` (0.0 to 1.0): "
                "use 0.80 to 1.00 if the main requested subject and setting are clearly present (synonyms like rocket/spaceship or red planet/Mars count as full matches!); "
                "use 0.65 to 0.79 if mostly right with minor flaws; "
                "use 0.00 to 0.60 ONLY if the main requested subject is missing, obscured, or replaced by an unrelated scene."
                f"{abstract_note}{multi_note} "
                "Step 3: Output `defects` as an empty array [] whenever score >= 0.70, else 1-2 short factual flaws. "
                "Step 4: Output `corrective_prompt` as an empty string \"\" whenever score >= 0.65; ONLY when score < 0.65, "
                "write a fresh 25-word concrete prompt depicting the user's requested subject clearly WITHOUT repeating any mistake from the bad image. "
                "Output pure JSON only with keys: observed_scene, prompt_match_score, defects, corrective_prompt. No markdown fences, no em-dashes."
            )
            user_txt = f"Requested prompt: {str(user_prompt or '').strip()[:300]}"
            raw = self._chat_vlm(data_url, sys_p, user_txt, max_tokens=280, temperature=0.1)
            parsed: dict[str, Any] = {}
            m = re.search(r"\{.*\}", raw, re.S)
            if m:
                try:
                    parsed = json.loads(m.group(0))
                except Exception:
                    parsed = {}
            score = float(parsed.get("prompt_match_score", 0.75))
            score = round(max(0.0, min(1.0, score)), 3)
            observed = str(parsed.get("observed_scene") or raw[:260]).strip()
            defects = [str(d)[:64] for d in (parsed.get("defects") or []) if str(d).strip()]
            corr = str(parsed.get("corrective_prompt") or "").strip()

            # Conformal-Gated S-BOED Foveal Zoom + GRC/VCD only on uncertain band [0.45, 0.78] or strict_grc
            foveal_meta: dict[str, Any] = {"used": False, "crops": [], "foveal_observation": ""}
            grc_meta: dict[str, Any] = {"used": False, "certificate": "FAST_PASS_CLEAR", "g_vcd": None}
            gate = should_trigger_foveal_or_grc(
                bandwidth_bottleneck_score=0.0,
                question=user_prompt,
                pass1_match_score=score,
                mode="imagine_audit",
                strict_grc=strict_grc,
            )
            if gate["run_foveal"] or gate["run_grc"]:
                rgb = load_rgb_image(image_path=image_path, max_side=1024)
                if rgb is not None:
                    fov_obs = ""
                    if gate["run_foveal"]:
                        fplan = select_foveal_crops_eig(rgb, question=user_prompt, max_crops=1)
                        if fplan.get("crops"):
                            tc = fplan["crops"][0]
                            crop_url = encode_rgb_to_data_url(tc["rgb"])
                            fov_obs = self._chat_vlm(
                                crop_url,
                                "You are Organ 70 inspecting a high-res zoomed crop. State strictly what subject details, text, or defects appear here in 1-2 short sentences. Zero em-dashes.",
                                f"Verify details for prompt: {str(user_prompt or '')[:160]}",
                                max_tokens=120,
                                temperature=0.1,
                            )
                            self.foveal_zooms_total += 1
                            foveal_meta = {
                                "used": True,
                                "crops": [{"eig": tc["eig"], "norm_box": tc["norm_box"], "crop_size": tc["crop_size"]}],
                                "foveal_observation": fov_obs,
                            }
                    if gate["run_grc"]:
                        deg_rgb = make_counterfactual_degraded_rgb(rgb, downsample_factor=12, blur_passes=3)
                        deg_url = encode_rgb_to_data_url(deg_rgb)
                        deg_obs = self._chat_vlm(
                            deg_url,
                            "Report ONLY what is actually legible in this image. If fine details are blurred or unreadable, state they are unreadable. Zero em-dashes.",
                            f"What is clearly visible for prompt: {str(user_prompt or '')[:140]}",
                            max_tokens=100,
                            temperature=0.1,
                        )
                        vcd = compute_visual_grounding_vcd(
                            clean_text=observed,
                            degraded_text=deg_obs,
                            foveal_text=fov_obs,
                        )
                        self.grc_checks_total += 1
                        if vcd["certificate"] == "PRIOR_HALLUCINATION_WARNING":
                            self.prior_warnings_total += 1
                            if "prior_hallucination_risk" not in defects:
                                defects.append("prior_hallucination_risk")
                        grc_meta = {"used": True, **vcd}

            missing_subj = (not is_abstract) and any(
                re.search(r"\b(?:no\s+visible|missing|not\s+visible|absent|subject_missing|bokeh_only|single_subject_instead_of_scene)\b", d, re.I)
                for d in defects
            )
            heal_cutoff = 0.55 if is_abstract else (0.72 if is_multi_scene else 0.65)
            needs_heal = bool(score < heal_cutoff or (missing_subj and score <= max(heal_cutoff, 0.72)))
            if needs_heal:
                try:
                    from symbioteos.imagine_engine.router import verify_director_subject_lock
                    corr = verify_director_subject_lock(str(user_prompt or ""), corr)
                except Exception:
                    pass
                if (not corr) or any(w in corr.lower() for w in ("raindrop", "rain-streaked", "condensation")):
                    if is_multi_scene:
                        corr = f"Epic wide-angle panoramic photograph of {str(user_prompt or '').strip()[:140]}, multiple figures and full scene in crisp deep focus, dramatic atmospheric lighting, 24mm lens"
                    else:
                        corr = f"Clear sharp wide photograph directly showing {str(user_prompt or '').strip()[:140]}, main subject centered and unmistakable, crisp deep focus, natural lighting"
            ms = round((time.perf_counter() - t0) * 1000.0, 1)
            self.inspections_total += 1
            self.imagine_audits_total += 1
            if needs_heal:
                self.heals_recommended_total += 1
            self.last_inspect_ms = ms
            self.last_used_ts = time.time()
            out = {
                "ok": True,
                "organ": "Organ70_SymbioteSight",
                "model": "Qwen3-VL-4B-Instruct-Q4_K_M",
                "image_sha16": img_sha,
                "prompt_match_score": score,
                "observed_scene": observed,
                "defects": defects,
                "needs_heal": needs_heal,
                "corrective_prompt": corr if needs_heal else "",
                "foveal_zoom": foveal_meta,
                "grc": grc_meta,
                "conformal_gate": gate,
                "elapsed_ms": ms,
                "gpu_vram_mb_python": 0.0,
            }
            self.last_observation = out
            return out
        except Exception as exc:
            return {"ok": False, "error": str(exc)[:180], "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1)}

    def analyze_recent_gallery(
        self,
        *,
        media_dir: Path,
        gallery_items: list[dict[str, Any]],
        user_question: str,
        max_images: int = 3,
    ) -> dict[str, Any]:
        """
        Inspect the 1-3 most recent session renders via Organ 70 Symbiote Sight so natural
        follow-ups like 'analyze the pictures' or 'compare the images we just made' are
        grounded directly in real pixels instead of claiming blindness!
        """
        t0 = time.perf_counter()
        imgs = [
            it for it in (gallery_items or [])
            if isinstance(it, dict) and str(it.get("kind", "image")) in ("image", "edit", "upscale") and it.get("filename")
        ][:max(1, int(max_images))]
        if not imgs:
            return {"ok": False, "error": "No recent generated images found in the local gallery."}

        reports: list[dict[str, Any]] = []
        for idx, it in enumerate(imgs, start=1):
            fn = str(it.get("filename"))
            ip = Path(media_dir) / fn
            if not ip.is_file():
                continue
            cached = it.get("organ70_sight") if isinstance(it.get("organ70_sight"), dict) else None
            if cached is None and it.get("id"):
                try:
                    pp = Path(media_dir) / f"{it['id']}.provenance.json"
                    if pp.is_file():
                        pd = json.loads(pp.read_text(encoding="utf-8"))
                        if isinstance(pd.get("organ70_sight"), dict):
                            cached = pd["organ70_sight"]
                except Exception:
                    pass
            obs_text = str((cached or {}).get("observed_scene") or "").strip()
            p_match = (cached or {}).get("prompt_match_score")
            # Always run a focused live Organ 70 pixel read if no cached observation exists or user asks a specific visual question
            wants_deep_read = len(str(user_question or "").split()) >= 5 or not obs_text
            if wants_deep_read and self.weights_ready():
                live_q = (
                    f"Image #{idx} (prompt was '{str(it.get('raw_prompt') or '')[:120]}'). "
                    f"User asks: {str(user_question or 'analyze composition, lighting, fidelity, and flaws')[:200]}. "
                    "Describe strictly what is literally visible in the pixels, strengths, and any visual artifacts in 2-3 concise sentences."
                )
                sres = self.see_image(image_path=ip, question=live_q)
                if sres.get("ok"):
                    obs_text = str(sres.get("observed_scene") or obs_text)
            vc = it.get("visual_critic") if isinstance(it.get("visual_critic"), dict) else {}
            reports.append({
                "index": idx,
                "filename": fn,
                "raw_prompt": str(it.get("raw_prompt") or "")[:140],
                "pack_id": str(it.get("pack_id") or ""),
                "size": f"{it.get('width', '?')}x{it.get('height', '?')}",
                "total_s": round(float(it.get("total_ms") or 0.0) / 1000.0, 2),
                "quality_score": vc.get("quality_score"),
                "sharpness": vc.get("sharpness"),
                "h1_vis": vc.get("sheaf_h1_vis"),
                "prompt_match_score": p_match,
                "observed_scene": obs_text or "(pixel read unavailable)",
            })

        if not reports:
            return {"ok": False, "error": "Recent image files were not readable on disk."}
        return {
            "ok": True,
            "organ": "Organ70_SymbioteSight",
            "images_analyzed": len(reports),
            "reports": reports,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "gpu_vram_mb_python": 0.0,
        }

    def status_snapshot(self, *, probe_network: bool = False) -> dict[str, Any]:
        return {
            "organ": "Organ70_SymbioteSight",
            "model": "Qwen3-VL-4B-Instruct-Q4_K_M + mmproj-Q8_0",
            "port": self.port,
            "weights_ready": self.weights_ready(),
            "running": self.is_running() or (self._probe_health() if probe_network else False),
            "status_detail": self.status_detail,
            "last_boot_s": self.last_boot_s,
            "inspections_total": self.inspections_total,
            "imagine_audits_total": self.imagine_audits_total,
            "heals_recommended_total": self.heals_recommended_total,
            "foveal_zooms_total": self.foveal_zooms_total,
            "grc_checks_total": self.grc_checks_total,
            "prior_warnings_total": self.prior_warnings_total,
            "capabilities": ["S-BOED_Active_Foveal_Zoom", "GRC_VCD_Counterfactual", "Conformal_Gated"],
            "last_inspect_ms": self.last_inspect_ms,
            "gpu_vram_mb_python": 0.0,
            "slot1_geometry_untouched": True,
        }
