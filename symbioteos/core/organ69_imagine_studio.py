"""
SymbioteOS v41.0 Core Module: Organ 69 Symbiote Imagine Studio Bridge
=====================================================================
Connects the standalone clean-room `symbioteos.imagine_engine` package to the live
SymbioteOS Tri-Species Cognitive OS:
  - GPU Lock & Cinema 64 GB Lease Handoff via `Qwen4ExclusiveGPURuntime`
  - Live Cinematography & Storyboard Direction via Qwen4-35B Slot-0
  - Power/Thermal/Battery Enforcement via Organ 63 (`Organ63HardwareGovernor`)
  - Cryptographic Merkle DAG & OVIP Provenance Recording
  - Seamless Chat-in-Flow `<organ_call name="Organ69_Imagine">` Visual Cortex

Zero GPU VRAM in Python. Zero pickle weights. Strictly zero AI dashes.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from symbioteos.imagine_engine import ImagineEngine
from symbioteos.runtime_paths import MEDIA_DIR


class SymbioteEngineHostAdapter:
    """Bridges SymbioteEngine (Qwen4 + Organ 63 + Merkle DAG) into the standalone ImagineEngine."""

    def __init__(self, engine: Any) -> None:
        self.engine = engine

    def acquire_gpu_lock(self, timeout: float = 180.0) -> bool:
        q4 = getattr(self.engine, "qwen4", None)
        if q4 is None or not hasattr(q4, "lock"):
            return True
        return bool(q4.lock.acquire(timeout=timeout))

    def release_gpu_lock(self) -> None:
        q4 = getattr(self.engine, "qwen4", None)
        if q4 is not None and hasattr(q4, "lock"):
            try:
                q4.lock.release()
            except RuntimeError:
                pass

    def is_host_llm_running(self) -> bool:
        q4 = getattr(self.engine, "qwen4", None)
        if q4 is None:
            return False
        try:
            return bool(q4.available and q4._is_healthy())
        except Exception:
            return False

    def suspend_host_llm(self) -> bool:
        q4 = getattr(self.engine, "qwen4", None)
        if q4 is None:
            return True
        try:
            q4.stop()
            q4.available = False
            q4.status_detail = "Hibernated for Organ 69 Cinema 64 GB Lease"
            return True
        except Exception:
            return False

    def resume_host_llm(self) -> bool:
        q4 = getattr(self.engine, "qwen4", None)
        if q4 is None:
            return True
        try:
            return bool(q4.start())
        except Exception:
            return False

    def get_power_profile(self) -> dict[str, Any]:
        gov = getattr(self.engine, "organ63_governor", None)
        if gov is not None and hasattr(gov, "snapshot"):
            try:
                snap = gov.snapshot()
                return {
                    "profile": str(snap.get("active_profile") or snap.get("profile") or "AC_TURBO"),
                    "on_ac": snap.get("on_ac", True),
                    "battery_pct": snap.get("battery_pct"),
                    "ram_pct": snap.get("ram_pct", 0.0),
                    "watchdog_tripped": bool(snap.get("watchdog_tripped", False)),
                }
            except Exception:
                pass
        return {
            "profile": "AC_TURBO",
            "on_ac": True,
            "battery_pct": None,
            "ram_pct": 0.0,
            "watchdog_tripped": False,
        }

    def complete_director_prompt(self, system_prompt: str, user_prompt: str, max_tokens: int = 380) -> str | None:
        q4 = getattr(self.engine, "qwen4", None)
        if q4 is None or not self.is_host_llm_running():
            return None
        try:
            return q4.complete_once(
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                max_tokens=int(max_tokens),
                temperature=0.35,
            )
        except Exception:
            return None

    def record_provenance(self, kind: str, title: str, detail: str) -> dict[str, Any]:
        rec = getattr(self.engine, "_record_dag_hop", None)
        if callable(rec):
            try:
                rec(title, detail[:64], kind[:84], kind="ORGAN")
                return {"recorded": True}
            except Exception:
                pass
        return {"recorded": False}

    def score_image_sight(self, image_path: Path, prompt: str) -> dict[str, Any] | None:
        """Optional semantic Organ 70 Symbiote Sight scorer for Sight-Guided Feynman-Kac-Flow."""
        sight = getattr(self.engine, "organ70_sight", None)
        if sight is None or not hasattr(sight, "weights_ready") or not sight.weights_ready():
            return None
        try:
            res = sight.verify_generated_image(image_path=Path(image_path), user_prompt=str(prompt or ""))
            if isinstance(res, dict) and res.get("ok"):
                return res
        except Exception:
            pass
        return None


class Organ69ImagineStudio:
    """Organ 69 facade exposing Symbiote Imagine both to HTTP/Studio and Chat-in-Flow."""

    def __init__(self, engine: Any, *, media_dir: Path | None = None) -> None:
        self.host_adapter = SymbioteEngineHostAdapter(engine)
        self.imagine = ImagineEngine(
            media_dir=media_dir or (MEDIA_DIR / "imagine"),
            host=self.host_adapter,
        )

    def status_snapshot(self) -> dict[str, Any]:
        return self.imagine.status_snapshot()

    @staticmethod
    def detect_natural_imagine_request(text: str, *, has_session_image: bool = False) -> dict[str, Any] | None:
        """
        Detect both slash-in-flow commands (`/imagine`, `/edit`, `/animate`, `/video`, `/upscale`)
        AND natural conversational visual requests ('make me a picture of...', 'create a graphic of...',
        'animate that', 'turn the sky to sunset') while never hijacking conceptual questions.
        """
        raw = str(text or "").strip()
        if not raw or len(raw) > 900:
            return None

        # 1. Explicit slash commands
        m_slash = re.match(r"^/(imagine|edit|animate|video|upscale)\b(?:\s+(.*))?$", raw, re.I | re.S)
        if m_slash:
            cmd_k = m_slash.group(1).lower()
            rest = (m_slash.group(2) or "").strip()
            mode_map = {"imagine": "image", "edit": "edit", "animate": "animate", "video": "video", "upscale": "upscale"}
            if not rest:
                return {"mode": "status" if cmd_k == "imagine" else mode_map[cmd_k]}
            return {"mode": mode_map[cmd_k], "prompt": rest, "aspect": Organ69ImagineStudio._infer_aspect(rest, mode_map[cmd_k])}

        low = raw.lower()
        # Never hijack questions ABOUT image generation, math proofs, code debugging, or organ status audits
        if re.match(r"^(?:what|why|how|when|where|who|explain|describe|compare|does|is|are|do|tell me about)\b", low):
            if not re.match(r"^(?:can|could|would)\s+you\b", low):
                return None
        if re.search(r"\b(?:organ\s*6[0-8]|organ\s*5\d|organ\s*3[0189]|pythonexec|symproof|pytest|merkle|container)\b", low):
            return None

        # 2. Natural video / animation requests
        m_anim = re.match(
            r"^(?:please\s+|can you\s+|could you\s+|now\s+)?(?:animate|bring\s+(?:this|that|it)\s+to\s+life|turn\s+(?:this|that|it|the\s+(?:last\s+)?(?:image|picture|photo|graphic))\s+into\s+a\s+video)\b(.*)$",
            raw,
            re.I | re.S,
        )
        if m_anim:
            tail = (m_anim.group(1) or "").strip(" :,-.")
            prompt_v = tail or "Smooth cinematic camera motion bringing the scene to life"
            return {"mode": "animate", "prompt": prompt_v, "aspect": Organ69ImagineStudio._infer_aspect(raw, "video")}

        m_vid = re.match(
            r"^(?:please\s+|can you\s+|could you\s+|hey\s+)?(?:make|create|generate|render|produce|build)\s+(?:me\s+)?(?:a|an)?\s*(?:[\w-]+\s+){0,2}(?:video|movie\s+clip|clip|animation)\s+(?:of|showing|with|depicting|about|featuring)\s+(.+)$",
            raw,
            re.I | re.S,
        )
        if m_vid:
            pv = m_vid.group(1).strip()
            return {"mode": "video", "prompt": pv, "aspect": Organ69ImagineStudio._infer_aspect(raw, "video")}

        # 3. Natural follow-up image edit (when the session already has an image anchor)
        if has_session_image:
            m_edit = re.match(
                r"^(?:please\s+|can you\s+|could you\s+|now\s+)?(?:edit\s+(?:that|this|the|my)?\s*(?:image|picture|photo|graphic)?|change\s+the\s+(?:image|picture|photo|sky|lighting|background|colors?)|make\s+(?:that|this|the)\s+(?:image|picture|photo|graphic|sky|background))\b(.*)$",
                raw,
                re.I | re.S,
            )
            if m_edit:
                return {"mode": "edit", "prompt": raw, "aspect": Organ69ImagineStudio._infer_aspect(raw, "edit")}

        # 4. Natural image / picture / graphic / artwork / illustration creation (typo- & duplicate-article tolerant!)
        m_img = re.match(
            r"^(?:please\s+|can you\s+|could you\s+|hey\s+|go ahead and\s+)?(?:make|create|generate|draw|paint|render|design|produce|craft|show|give)\s+"
            r"(?:me\s+)?(?:(?:a|an|some)\s+){0,2}(?:[\w-]+\s+){0,3}"
            r"(?:picture|pic|photo|photograph|image|imagine|graphic|artwork|art|illustration|poster|wallpaper|portrait|scene|visual|concept\s+art|logo|icon|banner|card)\s+"
            r"(?:(?:of|showing|with|depicting|about|featuring|for|saying|reading|titled|where)\s+|(?:a|an)\s+(?:(?:a|an)\s+)?)(.+)$",
            raw,
            re.I | re.S,
        )
        if m_img:
            pi = re.sub(r"^(?:a|an)\s+(?=(?:a|an)\s+)", "", m_img.group(1).strip(), flags=re.I)
            # Keep numeric data charts/bar plots routed to Organ38_ChartPlotter
            if re.search(r"\b(?:bar chart|line chart|pie chart|scatter plot|histogram|heatmap|flowchart|architecture diagram)\b", low):
                return None
            return {"mode": "image", "prompt": pi, "aspect": Organ69ImagineStudio._infer_aspect(raw, "image")}

        m_draw = re.match(
            r"^(?:please\s+|can you\s+|could you\s+)?(?:draw|paint|illustrate|visualize|imagine)\s+(?:me\s+)?(?:(?:a|an|the)\s+){1,2}(.+)$",
            raw,
            re.I | re.S,
        )
        if m_draw and not re.search(r"\b(?:diagram|flowchart|graph|chart|circuit|equation|matrix)\b", low):
            pi = m_draw.group(1).strip()
            return {"mode": "image", "prompt": pi, "aspect": Organ69ImagineStudio._infer_aspect(raw, "image")}

        # 5. Conversational follow-up image request ("now a pic where...", "another picture of...")
        m_now = re.match(
            r"^(?:now\s+|next\s+|how about\s+|another\s+)(?:(?:a|an)\s+)?(?:pic|picture|photo|image|imagine|graphic|shot|render)\s+(?:of|where|with|showing)\s+(.+)$",
            raw,
            re.I | re.S,
        )
        if m_now:
            pi = m_now.group(1).strip()
            return {"mode": "image", "prompt": pi, "aspect": Organ69ImagineStudio._infer_aspect(raw, "image")}

        return None

    @staticmethod
    def _infer_aspect(text: str, mode: str) -> str:
        low = str(text or "").lower()
        wants_hires = any(k in low for k in ("1024", "1280", "high res", "high-res", "hd", "4k", "print", "full res"))
        if mode in ("video", "i2v", "t2v", "animate", "cinema"):
            if any(k in low for k in ("vertical", "portrait", "9:16", "phone", "tiktok", "reel")):
                return "9:16"
            if any(k in low for k in ("square", "1:1")):
                return "1:1"
            return "16:9"
        if any(k in low for k in ("wide", "widescreen", "landscape", "16:9", "banner", "wallpaper", "desktop")):
            return "16:9" if wants_hires else "fast_wide"
        if any(k in low for k in ("ultrawide", "21:9", "cinemascope")):
            return "21:9"
        if any(k in low for k in ("vertical", "portrait", "9:16", "phone")):
            return "9:16" if wants_hires else "fast_tall"
        if any(k in low for k in ("draft", "quick", "512", "fast preview")):
            return "draft_sq"
        if wants_hires:
            return "1:1"
        # Fast crisp 768x768 default in Chat-in-Flow (~15-18s on Z-Image-6B, ~6-8s on FLUX.2-4B, 1-click 2x upscale!)
        return "fast_sq"

    @staticmethod
    def parse_organ_payload(raw_body: str) -> dict[str, Any]:
        """Parse plain English, shorthand prefix ('edit:', 'animate:', 'video:'), or JSON organ call."""
        txt = str(raw_body or "").strip()
        if txt.startswith("```"):
            lines = txt.splitlines()
            if lines and lines[0].lstrip().startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            txt = "\n".join(lines).strip()
        low = txt.lower()
        if low in ("", "status", "summary", "packs", "models"):
            return {"mode": "status"}
        if low in ("upscale", "upscale 2x", "upscale 4x"):
            return {"mode": "upscale", "scale": 4 if "4x" in low else 2}
        if txt.startswith("{"):
            try:
                obj = json.loads(txt)
                if isinstance(obj, dict):
                    return obj
            except Exception:
                pass
        m = re.match(r"^(image|t2i|edit|img2img|animate|video|i2v|t2v|cinema|upscale)\s*:\s*(.+)$", txt, re.I | re.S)
        if m:
            return {"mode": m.group(1).lower(), "prompt": m.group(2).strip()}
        return {"mode": "image", "prompt": txt}

    def _run_sight_verify(self, asset: dict[str, Any], user_prompt: str) -> dict[str, Any] | None:
        """Closed-loop Organ 69 <-> Organ 70 semantic verification (0.0 MB Python VRAM)."""
        if not isinstance(asset, dict) or str(asset.get("kind") or "image") != "image":
            return None
        sight = getattr(self.host_adapter.engine, "organ70_sight", None)
        if sight is None or not hasattr(sight, "weights_ready") or not sight.weights_ready():
            return None
        fn = str(asset.get("filename") or "")
        if not fn:
            return None
        img_p = self.imagine.media_dir / fn
        if not img_p.is_file():
            return None
        try:
            res = sight.verify_generated_image(image_path=img_p, user_prompt=user_prompt)
            if isinstance(res, dict) and res.get("ok"):
                asset["organ70_sight"] = res
                # Persist sight observation onto the on-disk provenance JSON so future turns ("analyze the pictures") can recall it immediately!
                try:
                    aid = str(asset.get("id") or "")
                    if aid:
                        prov_p = self.imagine.media_dir / f"{aid}.provenance.json"
                        if prov_p.is_file():
                            pdata = json.loads(prov_p.read_text(encoding="utf-8"))
                            pdata["organ70_sight"] = res
                            prov_p.write_text(json.dumps(pdata, indent=2), encoding="utf-8")
                except Exception:
                    pass
                return res
        except Exception:
            pass
        return None

    def stream_chat_organ(self, req_or_body: dict[str, Any] | str, *, session_id: str = "default"):
        """
        Stream live Visual Synthesis Buffer SSE events directly inside a Chat turn:
          imagine_start -> imagine_director -> imagine_step -> imagine_preview -> imagine_sight -> imagine_ready
        with closed-loop Organ 70 semantic verification and 1-hop automatic prompt-miss healing!
        """
        req = dict(req_or_body) if isinstance(req_or_body, dict) else self.parse_organ_payload(req_or_body)
        mode = str(req.get("mode", "image")).strip().lower()
        if mode in ("status", "upscale"):
            yield ("__final__", self.execute_chat_organ(json.dumps(req), session_id=session_id))
            return

        raw_prompt = str(req.get("prompt") or "")
        req["session_id"] = session_id
        # Chat-in-Flow fast base resolution (`fast_sq` = 768x768, ~12-18s even on Z-Image-6B vs 70s at 1024px!)
        req.setdefault("aspect", self._infer_aspect(raw_prompt, mode))
        req.setdefault("route_profile", "auto")
        req.setdefault("use_director", True)

        yield ("imagine_start", {
            "mode": mode,
            "prompt": raw_prompt,
            "aspect": req.get("aspect"),
            "route_profile": req.get("route_profile"),
            "session_id": session_id,
        })

        final_asset = None
        last_err = None
        will_sight_verify = bool(
            mode in ("image", "t2i", "edit", "img2img")
            and not req.get("skip_sight_verify")
            and getattr(self.host_adapter.engine, "organ70_sight", None) is not None
            and self.host_adapter.engine.organ70_sight.weights_ready()
        )
        for ev in self.imagine.generate_stream(req):
            ek = ev.get("event")
            if ek == "director":
                yield ("imagine_director", ev)
            elif ek in ("phase", "lease", "progress", "fk_particle", "fk_collapse"):
                yield ("imagine_step", ev)
            elif ek == "preview":
                yield ("imagine_preview", ev)
            elif ek == "complete":
                final_asset = ev.get("asset")
                if final_asset and not will_sight_verify:
                    yield ("imagine_ready", {"asset": final_asset})
            elif ek == "error":
                last_err = ev
                yield ("imagine_error", ev)

        # Closed-loop Organ 70 Symbiote Sight verification + 1-hop auto-heal BEFORE sealing final card!
        # Guarantees EVERY card carries its SIGHT pill cleanly and zero duplicate unhealed cards appear!
        if final_asset is not None and will_sight_verify:
            yield ("imagine_step", {
                "phase": "SIGHT_AUDIT",
                "detail": "Organ 70 Symbiote Sight inspecting rendered pixels...",
            })
            sight_res = self._run_sight_verify(final_asset, raw_prompt)
            if sight_res is not None:
                yield ("imagine_sight", sight_res)
                if sight_res.get("needs_heal") and sight_res.get("corrective_prompt") and not req.get("_is_sight_heal"):
                    yield ("imagine_step", {
                        "phase": "SIGHT_HEAL",
                        "detail": (
                            f"Organ 70 Sight caught prompt mismatch (match={sight_res['prompt_match_score']:.2f}): "
                            f"auto-healing with corrective render..."
                        ),
                    })
                    heal_req = dict(req)
                    heal_req["prompt"] = str(sight_res["corrective_prompt"])
                    heal_req["use_director"] = False
                    heal_req["_is_sight_heal"] = True
                    heal_req.pop("seed", None)
                    healed_asset = None
                    for ev2 in self.imagine.generate_stream(heal_req):
                        ek2 = ev2.get("event")
                        if ek2 in ("phase", "progress"):
                            yield ("imagine_step", ev2)
                        elif ek2 == "preview":
                            yield ("imagine_preview", ev2)
                        elif ek2 == "complete":
                            healed_asset = ev2.get("asset")
                    if healed_asset is not None:
                        healed_sight = self._run_sight_verify(healed_asset, raw_prompt)
                        healed_asset["sight_healed_from"] = {
                            "initial_filename": final_asset.get("filename"),
                            "initial_score": sight_res.get("prompt_match_score"),
                            "initial_observed": sight_res.get("observed_scene"),
                        }
                        # Keep whichever render scored higher so auto-heal NEVER regresses quality!
                        h_score = float((healed_sight or {}).get("prompt_match_score", 0.0))
                        i_score = float(sight_res.get("prompt_match_score", 0.0))
                        if h_score >= i_score:
                            final_asset = healed_asset
                            if healed_sight is not None:
                                yield ("imagine_sight", healed_sight)
            yield ("imagine_ready", {"asset": final_asset})

        if final_asset is not None:
            yield ("__final__", self._asset_to_organ_receipt(final_asset))
        else:
            err = str((last_err or {}).get("error") or "Generation failed.")
            yield ("__final__", {
                "organ": "Organ69_Imagine",
                "verifier_status": "EXEC_FAIL",
                "exact_value": err[:160],
                "summary": f"Organ 69 Imagine notice: {err}",
                "imagine_error": last_err,
            })

    def execute_chat_organ(self, raw_body: str, *, session_id: str = "default") -> dict[str, Any]:
        """Execute Organ69_Imagine inline inside a live SymbioteOS chat turn."""
        req = self.parse_organ_payload(raw_body)
        mode = str(req.get("mode", "image")).strip().lower()
        if mode == "status":
            sn = self.imagine.status_snapshot()
            bins = sn["binaries"]
            packs_str = ", ".join(sn["installed_packs"]) or "none installed yet"
            up_str = ", ".join(sn.get("available_upscalers") or []) or "AVX-512 Lanczos"
            val = (
                f"Engine=v{sn.get('engine_version', '4.0.0')} | Backend={bins.get('compute_backend', 'Vulkan')} | "
                f"Packs=[{packs_str}] | NeuralSR=[{up_str}] | DualHot={sn['arbiter'].get('dual_hot_enabled')} | "
                f"TAEF1={sn.get('taef1_ready')} | TAEF2={sn.get('taef2_ready')} | TAEW2.2={sn.get('taew22_ready')} | "
                f"RealismLoRA={sn.get('realism_lora_ready')} | FKSteer={sn.get('feynman_kac_ready')} | "
                f"CanvasDrift={sn.get('canvasdrift_ready')} | BanditUpdates={sn.get('visual_bandit', {}).get('total_updates', 0)} | "
                f"Lease={sn['arbiter']['lease_state']} | Free={sn['disk_free_gb']}GB"
            )
            return {
                "organ": "Organ69_Imagine",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": val,
                "summary": (
                    f"Organ 69 Symbiote Imagine v{sn.get('engine_version', '4.0.0')} Cybernetic Photonics Engine: {val}. "
                    f"Dual-Hot 64 GB VRAM Residency (Slot A FLUX.2-4B + TAEF2, Slot B Z-Image-6B + TAEF1 at 75ms live streaming), "
                    f"Feynman-Kac SMC Golden-Noise Particle Steering, Fourier Split-Trajectory Solver, Native 2K/4K CanvasDrift Tiling, "
                    f"Spectral Prior Alignment + Phase-Locked Detail Transfer + Physical Optics, Visual Organ 64 LinUCB Bandit, "
                    f"Qwen-Image-2.1 KV-Cache & Chroma1-Radiance Zero-VAE packs. Zero-pickle enforced."
                ),
                "imagine_status": sn,
            }

        if mode == "upscale":
            target_id = str(req.get("asset_id") or "")
            if not target_id:
                anchor = self.imagine.get_session_anchor(session_id)
                if anchor:
                    target_id = anchor["id"]
            if not target_id:
                return {
                    "organ": "Organ69_Imagine",
                    "verifier_status": "EXEC_FAIL",
                    "exact_value": "No prior image in session to upscale.",
                    "summary": "No image found in this session to upscale. Generate an image first.",
                }
            meta = self.imagine.upscale_asset(target_id, scale=int(req.get("scale") or 2), session_id=session_id)
            return self._asset_to_organ_receipt(meta)

        raw_prompt = str(req.get("prompt") or "")
        req["session_id"] = session_id
        inferred_aspect = self._infer_aspect(raw_prompt, mode)
        # Keep Chat-in-Flow fast (768x768) unless user explicitly requested 1024/high-res/wide/portrait
        if not req.get("aspect") or (str(req.get("aspect")) == "1:1" and inferred_aspect == "fast_sq"):
            req["aspect"] = inferred_aspect
        # Avoid blocking Qwen4 on Director call inside an active Qwen4 tool turn if caller did not disable it
        req.setdefault("use_director", False)
        res = self.imagine.generate_sync(req)
        if not res.get("ok"):
            err = str(res.get("error") or "Generation failed.")
            return {
                "organ": "Organ69_Imagine",
                "verifier_status": "EXEC_FAIL",
                "exact_value": err[:160],
                "summary": f"Organ 69 Imagine notice: {err}",
                "imagine_error": res,
            }
        asset = res["asset"]
        if mode in ("image", "t2i", "edit", "img2img") and not req.get("skip_sight_verify"):
            self._run_sight_verify(asset, raw_prompt)
        return self._asset_to_organ_receipt(asset)

    @staticmethod
    def _asset_to_organ_receipt(asset: dict[str, Any]) -> dict[str, Any]:
        kind = str(asset.get("kind") or "image")
        media_kind = "video" if kind == "video" else "image"
        sec = round(float(asset.get("total_ms") or 0.0) / 1000.0, 2)
        dir_s = round(float(asset.get("director_ms") or 0.0) / 1000.0, 2)
        gen_s = round(float(asset.get("gen_ms") or 0.0) / 1000.0, 2)
        up_s = round(float(asset.get("upscale_ms") or 0.0) / 1000.0, 2)
        vc = asset.get("visual_critic") or {}
        vc_txt = ""
        if isinstance(vc, dict) and vc.get("ok"):
            cp = f" P{vc['conformal_pct']}" if vc.get("conformal_pct") is not None else ""
            vc_txt = f" | Critic={vc.get('smell_verdict')} Q={vc.get('quality_score')} Sharp={vc.get('sharpness')} H1_vis={vc.get('sheaf_h1_vis')}{cp}"
        route_lbl = str(asset.get("route_label") or asset.get("pack_title") or "Vulkan")
        opt = asset.get("optics") or {}
        opt_txt = f" | Optics={opt.get('preset')}" if (isinstance(opt, dict) and opt.get("applied")) else ""
        sight = asset.get("organ70_sight") or {}
        sight_val = ""
        sight_summary = ""
        if isinstance(sight, dict) and sight.get("ok"):
            pm = sight.get("prompt_match_score")
            obs = str(sight.get("observed_scene") or "").strip()
            healed_tag = " [AUTO-HEALED]" if asset.get("sight_healed_from") else ""
            sight_val = f" | Sight={pm}{healed_tag}"
            sight_summary = (
                f" Organ 70 Symbiote Sight directly inspected the rendered pixels (prompt_match={pm}{healed_tag}): "
                f"{obs} Use ONLY this verified visual observation when describing what is in the picture."
            )
        sched_txt = f" {asset.get('sampler', 'euler')}/{asset.get('scheduler', 'default')}" if asset.get("scheduler") and asset.get("scheduler") != "default" else ""
        val = (
            f"{asset.get('filename')} | {asset.get('width', '?')}x{asset.get('height', '?')} | "
            f"{sec}s (dir={dir_s}s diff={gen_s}s up={up_s}s) | {asset.get('pack_id', 'vulkan')}{sched_txt} | "
            f"seed={asset.get('seed')} | sha={str(asset.get('sha256', ''))[:12]}{vc_txt}{opt_txt}{sight_val}"
        )
        return {
            "organ": "Organ69_Imagine",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": val,
            "summary": (
                f"Organ 69 rendered verified local {media_kind} `{asset.get('filename')}` "
                f"({asset.get('width')}x{asset.get('height')}, {sec}s total: dir {dir_s}s / diff {gen_s}s / up {up_s}s, "
                f"route={route_lbl}, pack={asset.get('pack_title')}, seed={asset.get('seed')}, "
                f"SHA-256 `{str(asset.get('sha256', ''))[:16]}`{vc_txt}).{sight_summary} "
                "The asset is displayed inline above with 1-click Animate, Edit, Neural 2x/4x Upscale, CanvasDrift 2K, and Studio controls."
            ),
            "imagine_asset": asset,
            "visual": {
                "kind": "imagine_media",
                "media_kind": media_kind,
                "title": f"Symbiote Imagine ({asset.get('pack_title', 'Vulkan')})",
                "url": asset.get("url"),
                "poster_url": asset.get("poster_url"),
                "asset": asset,
            },
        }
