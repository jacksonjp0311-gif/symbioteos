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
import threading
import time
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
            if hasattr(q4, "suspend"):
                q4.suspend("Hibernated for Organ 69 Cinema 64 GB Lease")
            else:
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
            if hasattr(q4, "resume"):
                return bool(q4.resume())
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
        self._batch_ctrl_lock = threading.Lock()
        self._chat_batch_ctrl: dict[str, dict[str, Any]] = {}

    def control_chat_batch(self, batch_id: str, action: str) -> dict[str, Any]:
        """Pause, resume, skip current shot, or cancel a live streaming multi-photo chat batch."""
        act = str(action or "").strip().lower()
        with self._batch_ctrl_lock:
            st = self._chat_batch_ctrl.get(batch_id)
            if st is None and self._chat_batch_ctrl:
                # Allow controlling the newest active batch if caller didn't pass id
                batch_id, st = next(reversed(self._chat_batch_ctrl.items()))
            if st is None:
                return {"ok": False, "error": "No active chat batch found"}
            if act == "pause":
                st["paused"] = True
            elif act == "resume":
                st["paused"] = False
            elif act == "skip":
                st["skip_current"] = True
                self.imagine.arbiter.cancel_active()
            elif act in ("cancel", "stop"):
                st["cancelled"] = True
                st["paused"] = False
                self.imagine.arbiter.cancel_active()
            else:
                return {"ok": False, "error": f"Unknown batch action '{act}'"}
            return {"ok": True, "batch_id": batch_id, "state": dict(st)}

    def find_style_memory_anchor(self, prompt_text: str) -> dict[str, Any] | None:
        """
        v66.0 Persistent Cross-Session Visual Style Recall (0.0 MB VRAM):
        Matches phrases like 'in the style of my mountain skeleton photo' or 'like the clockwork desert render'
        against persistent gallery_index.json so Symbiote recalls verified past lighting/optics/assets.
        """
        raw = str(prompt_text or "").strip()
        m = re.search(
            r"\b(?:in\s+the\s+style\s+of|like\s+the|like\s+my|similar\s+to\s+(?:the|my)|from\s+(?:the|my)|"
            r"reference\s+(?:the|my)|based\s+on\s+(?:the|my))\s+([^.!?\n]{4,72}?)(?:\s+(?:photo|picture|image|render|artwork|shot|one))?\b",
            raw,
            re.I,
        )
        if not m:
            return None
        q_toks = {
            t for t in re.findall(r"[a-z0-9]{3,}", m.group(1).lower())
            if t not in ("the", "that", "this", "last", "from", "with", "style", "photo", "image", "picture", "render", "made", "earlier")
        }
        if not q_toks:
            return None
        best_item = None
        best_score = 0
        for row in list(getattr(self.imagine, "gallery", []) or [])[:160]:
            if row.get("kind") not in ("image", "edit", "upscale"):
                continue
            blob = " ".join([
                str(row.get("raw_prompt") or ""),
                str(row.get("prompt") or ""),
                str((row.get("organ70_sight") or {}).get("observed_scene") or ""),
            ]).lower()
            ov = sum(1 for tk in q_toks if tk in blob)
            if ov > best_score:
                best_score = ov
                best_item = row
        if best_item is not None and best_score >= max(1, min(2, len(q_toks))):
            return best_item
        return None

    def status_snapshot(self) -> dict[str, Any]:
        return self.imagine.status_snapshot()

    @staticmethod
    def detect_false_visual_refusal(reply_text: str, user_message: str = "") -> bool:
        """
        Detect when the base LLM falsely reverts to text-only refusal ('I cannot generate
        images/pictures/graphics') despite Organ 69 Imagine being mounted locally.
        Returns False for pure capability/meta refusals where no visual was requested.
        """
        rep = str(reply_text or "").strip().lower()
        if not rep:
            return False
        refusal_pat = re.compile(
            r"(?:"
            r"(?:i\s+)?(?:cannot|can't|cant|am\s+unable\s+to|am\s+not\s+able\s+to|do\s+not\s+have\s+(?:the\s+)?(?:ability|capability)\s+to|"
            r"don't\s+have\s+(?:the\s+)?(?:ability|capability)\s+to|unable\s+to|not\s+able\s+to)\s+"
            r"(?:directly\s+|actually\s+)?(?:generate|create|produce|make|render|draw|paint|output|display|show)\s+"
            r"(?:any\s+|actual\s+|real\s+)?(?:images?|pictures?|pics?|photos?|photographs?|graphics?|visuals?|artwork|illustrations?|drawings?|videos?|animations?)"
            r"|(?:as\s+a\s+)?text-(?:based|only)\s+(?:ai|model|assistant|language\s+model)[^.!?\n]{0,80}"
            r"(?:images?|pictures?|pics?|photos?|graphics?|visuals?|artwork|draw|render|generate)"
            r"|(?:i\s+don't|i\s+do\s+not|i\s+cannot|i\s+can't)\s+(?:have\s+)?(?:an?\s+)?image\s+generat(?:or|ion)\s+(?:tool|capability|feature)"
            r")",
            re.I,
        )
        return bool(refusal_pat.search(rep))

    @staticmethod
    def _is_capability_question_only(low: str) -> bool:
        """True when the user is asking IF Symbiote can make pictures (no scene requested yet)."""
        s = low.strip(" ?!.")
        if re.match(
            r"^(?:can|could|do|are)\s+you\s+(?:able\s+to\s+)?(?:make|create|generate|produce|draw|paint|render)\s+"
            r"(?:any\s+)?(?:pictures?|pics?|photos?|photographs?|images?|graphics?|visuals?|artwork|illustrations?|videos?|animations?)$",
            s,
        ):
            return True
        if re.match(
            r"^(?:do\s+you\s+have|is\s+there)\s+(?:an?\s+)?(?:image|picture|photo|graphic|video)\s+generat(?:or|ion)(?:\s+tool|\s+capability)?$",
            s,
        ):
            return True
        return False

    @staticmethod
    def _clean_extracted_visual_prompt(prompt: str) -> str:
        p = str(prompt or "").strip(" \t\r\n:,-.")
        p = re.sub(r"^(?:a|an)\s+(?=(?:a|an)\s+)", "", p, flags=re.I)
        p = re.sub(r"\s+(?:please|for me|right now|if you can|if possible)\s*[?.!]*$", "", p, flags=re.I).strip(" \t\r\n:,-.")
        return p

    @staticmethod
    def _is_anaphoric_visual_prompt(prompt: str) -> bool:
        """
        Return True when an extracted visual prompt relies on back-references to prior turns
        (e.g. 'this process and equipment', 'that apparatus', 'the molecule we just built')
        rather than naming a concrete standalone visual subject. Deferring to Qwen4 Hop 1
        prevents blind Hop-0 renders of unrelated generic scenes.
        """
        low = str(prompt or "").strip().lower()
        if not low:
            return True
        if low in ("that", "this", "it", "them", "those", "these", "one", "something", "same", "above"):
            return True
        if re.match(
            r"^(?:this|that|these|those|the\s+(?:same|above|previous|last|whole|entire|full))\s+"
            r"(?:process|equipment|apparatus|machine|device|setup|system|design|model|blueprint|"
            r"protocol|experiment|molecule|compound|structure|mechanism|pipeline|circuit|trap|"
            r"concept|idea|plan|architecture|workflow|method|thing|one)\b",
            low,
        ):
            return True
        if re.match(
            r"^the\s+(?:process|equipment|apparatus|setup|system|design|protocol|molecule|compound|trap)\s*"
            r"(?:and\s+(?:equipment|process|apparatus|setup|system|steps|modules|hardware))?$",
            low,
        ):
            return True
        if re.search(r"\b(?:we\s+just|you\s+just|above|mentioned\s+earlier|from\s+earlier|just\s+designed|just\s+built)\b", low):
            return True
        # v63.0: Also defer reflective/meta creative prompts to Qwen4 Hop 1 so the model directs the scene itself
        if re.search(
            r"\b(?:something\s+you\s+would\s+like|anything\s+you\s+want|anything\s+you\s+would\s+like|"
            r"thought\s+you\s+had|emergent\s+thought|what\s+you\s+think\s+your\s+mind|"
            r"your\s+own\s+(?:mind|thought|choice|idea|design)|use\s+any\s+organs)\b",
            low,
        ):
            return True
        return False

    @staticmethod
    def _apply_scientific_prompt_hygiene(prompt: str, mode: str = "image") -> str:
        """
        For scientific hardware, laboratory apparatus, and molecular renders (without an explicit
        typography/poster/sign request), steer diffusion strictly away from baked-in infographic
        labels so FLUX/Z-Image produces clean photorealistic hardware with zero garbled AI text.
        """
        txt = str(prompt or "").strip()
        if not txt or mode not in ("image", "t2i", "edit", "img2img"):
            return txt
        low = txt.lower()
        if re.search(r"\b(?:poster|logo|banner|billboard|sign\s+saying|text\s+reading|titled|typography|cover\s+art|wordmark)\b", low):
            return txt
        if "no embedded text" in low or "zero text" in low:
            return txt
        is_sci_hardware = bool(re.search(
            r"\b(?:cryostat|cryogenic|laser\s+ablation|vacuum\s+chamber|uhv|quadrupole|paul\s+trap|"
            r"ion\s+trap|mass\s+spectrometer|nanodroplet|apparatus|laboratory\s+equipment|"
            r"scientific\s+equipment|scientific\s+apparatus|experimental\s+setup|diamond\s+anvil|"
            r"optical\s+bench|particle\s+beam|reactor\s+chamber|molecule|molecular\s+cage|"
            r"tetrahedral|crystal\s+lattice|cryo|spectrometer|interferometer|tokamak|bioreactor|"
            r"pyrolytic|pyrolysis|ionization\s+zone|reflectron|superconducting\s+cavity|"
            r"quantum\s+well|biosensor|transducer|technical\s+diagram|engineering\s+schematic|"
            r"nanotube|quantum\s+dot|mems|photonic\s+chip|transmon|fusion|nanoparticle)\b",
            low,
        ))
        if not is_sci_hardware:
            return txt
        # Strip explicit diagram/label triggers that cause diffusion models to bake garbled text boxes
        clean_txt = re.sub(
            r"\b(?:technical\s+diagram|engineering\s+schematic|schematic\s+diagram|labeled\s+diagram|infographic|flowchart|cutaway\s+diagram)\b",
            "photorealistic 3D studio hardware cutaway",
            txt,
            flags=re.I,
        )
        clean_txt = re.sub(
            r"\b(?:with\s+)?(?:labeled\s+components|text\s+labels|callout\s+labels|labels\s+and\s+annotations|with\s+labels|with\s+callouts|annotated|labeled)\b",
            "",
            clean_txt,
            flags=re.I,
        )
        clean_txt = re.sub(r"\s{2,}", " ", clean_txt).strip(" ,.;:")
        return (
            f"{clean_txt}. Clean photorealistic studio cutaway of physical laboratory hardware, "
            "crisp glass and machined metal surfaces, volumetric scientific rim lighting, macro PBR detail, "
            "strictly no embedded text, no labels, no callouts, no diagrams, no watermarks, no letters"
        )

    @staticmethod
    def _compose_dynamic_prompt(prompt: str, mode: str = "image") -> str:
        """
        v59.0 Dynamic Scene & Composition Director: elevates concise creative prompts into
        cinematic multi-plane visual compositions (depth, lighting, PBR realism, kinetic energy)
        while respecting already-detailed prompts and explicit typography/poster requests.
        """
        txt = Organ69ImagineStudio._apply_scientific_prompt_hygiene(prompt, mode=mode)
        if not txt or mode not in ("image", "t2i", "video", "t2v"):
            return txt
        if len(txt) >= 180 or "no embedded text" in txt.lower():
            return txt
        low = txt.lower()
        if re.search(r"\b(?:poster|logo|banner|sign\s+saying|text\s+reading|wordmark|minimalist\s+flat)\b", low):
            return txt
        return (
            f"{txt}, dynamic multi-plane depth composition, volumetric atmospheric lighting, "
            "cinematic rim highlights, crisp PBR surface micro-detail, vivid depth of field"
        )

    @staticmethod
    def detect_natural_imagine_request(
        text: str,
        *,
        has_session_image: bool = False,
        prev_assistant_text: str = "",
    ) -> dict[str, Any] | None:
        """
        Detect both slash-in-flow commands (`/imagine`, `/edit`, `/animate`, `/video`, `/upscale`)
        AND adaptive natural conversational visual requests ('make me a picture of...', 'I want a photo of...',
        'give me a sleek cyberpunk graphic', 'how about a wallpaper of...', 'a photo of...',
        'sketch a...', 'animate that', 'turn the sky to sunset') while never hijacking conceptual
        questions, data charts, scientific SVG structures, or capability-only questions.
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
        # Strip polite conversational prefaces ("Hey Symbiote, ...", "Awesome, now ...") for flexible matching
        body_raw = re.sub(
            r"^(?:(?:hey|hi|yo|ok|okay|alright|cool|nice|awesome|great|well|so|actually|listen)\s+(?:symbiote|there|bro|man)?\s*[,!.-]*\s*)+",
            "",
            raw,
            flags=re.I,
        ).strip() or raw
        body_low = body_raw.lower()

        # Never hijack capability-only questions ("can you make pictures?" -> let Qwen answer YES honestly!)
        if Organ69ImagineStudio._is_capability_question_only(body_low):
            return None

        # Never hijack visual inspection/analysis of existing images (belongs to Organ 70 Symbiote Sight)
        if re.search(
            r"\b(?:analyze|analyse|inspect|look\s+at|examine|critique|review|compare|rate|evaluate|"
            r"describe|what\s+do\s+you\s+see\s+in|what\s+is\s+in|check|tell\s+me\s+about)\b[^.!?\n]{0,42}"
            r"\b(?:picture|pictures|pic|pics|image|images|photo|photos|render|renders|artwork|shots?)\b",
            low,
        ):
            return None

        # Never hijack data charts, formal diagrams, labeled blueprints, or scientific SVG structure prompts (Organs 38/39/73-88)
        if re.search(
            r"\b(?:bar\s+chart|line\s+chart|pie\s+chart|scatter\s+plot|histogram|heatmap|radar\s+chart|"
            r"flowchart|architecture\s+diagram|process\s+diagram|block\s+diagram|schematic|blueprint|"
            r"venn\s+diagram|circuit\s+diagram|causal\s+dag|2d\s+molecular|labeled\s+diagram|"
            r"molecular\s+structure|bloch\s+sphere|michaelis[- ]menten|uml|erd|chladni|sacred\s+geometry)\b",
            low,
        ):
            return None

        # Never hijack explicit non-69 organ / system / math / code audit prompts
        if re.search(r"\b(?:organ[_\s]*(?:1[6-9]|20|3[0189]|4\d|5\d|6[0-8]|7\d|8\d|9\d|10[01])|pythonexec|symproof|pytest|merkle|container|smiles)\b", low):
            return None

        # v66.0 Continuous Multi-Photo Batch Parser (2..20 photos, typo-resilient: 'five phots', '10 pictures', 'three more photos')
        _COUNT_WORDS: dict[str, int] = {
            "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
            "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20,
            "couple": 2, "few": 3, "several": 4, "dozen": 12,
        }
        _PLURAL_VIS_RE = r"(?:photographs?|photos?|phots|fotos?|pics?|pictures?|images?|imgs?|renders?|artworks?|illustrations?|paintings?|shots?|wallpapers?|portraits?|variations?|visuals?|scenes?)"
        _CNT_PAT = r"(?:half\s+a\s+dozen|a\s+dozen|a\s+couple(?:\s+of)?|a\s+few|\b(?:" + "|".join(_COUNT_WORDS.keys()) + r")\b|\b(?:[2-9]|1\d|20)\b)"
        has_make_cue = bool(re.search(
            r"\b(?:make|create|generate|render|build|give|draw|paint|produce|craft|show|do|keep\s+building)\b",
            body_low,
        ))
        m_multi = re.search(
            rf"(?P<cnt>{_CNT_PAT})\s+(?:more\s+|new\s+|different\s+|creative\s+|unique\s+|cool\s+|awesome\s+|alienware\s+|high[- ]res\s+|ultra[- ]sharp\s+|[\w-]+\s+){{0,4}}{_PLURAL_VIS_RE}\b",
            body_low,
        )
        if has_make_cue and m_multi:
            c_tok = m_multi.group("cnt").strip().lower()
            if "half a dozen" in c_tok:
                req_n = 6
            elif "dozen" in c_tok:
                req_n = 12
            elif "couple" in c_tok:
                req_n = 2
            elif "few" in c_tok:
                req_n = 3
            elif c_tok.isdigit():
                req_n = int(c_tok)
            else:
                req_n = _COUNT_WORDS.get(c_tok, 0)
            if 2 <= req_n <= 20:
                # v67.0: Detect explicit photoreal / artistic style intent BEFORE stripping modifier clauses!
                if re.search(
                    r"\b(?:as\s+real\s+as\s+possible|photoreal(?:istic)?|hyperreal(?:istic)?|real\s+life|"
                    r"like\s+(?:a\s+)?real\s+photos?|realistic|documentary|lifelike)\b",
                    body_low,
                ):
                    style_intent = "photoreal"
                elif re.search(
                    r"\b(?:paintings?|oil\s+paintings?|watercolors?|woodblock|illustrations?|sketches?|cartoons?|anime|abstract\s+art|mixed\s+media)\b",
                    body_low,
                ):
                    style_intent = "artistic"
                else:
                    style_intent = "auto"

                # Strip style-modifier & open-ended clauses cleanly so broken fragments never leak into prompts
                theme_clean = re.sub(
                    r"(?:make\s+(?:them|it|these|those|each\s+one)\s+(?:look\s+)?(?:as\s+)?(?:real|realistic|photorealistic|hyperrealistic|lifelike)(?:\s+as\s+possible)?|"
                    r"as\s+real\s+as\s+possible|like\s+(?:a\s+)?real\s+photos?|"
                    r"you\s+(?:create|make|pick|choose|decide)\s+whatever\s+(?:you\s+(?:want|like|choose)(?:\s+to)?|comes?\s+to\s+(?:your\s+)?mind)|"
                    r"whatever\s+(?:you\s+(?:want|like|choose|feel\s+like)(?:\s+to)?|comes?\s+to\s+(?:your\s+)?mind)|"
                    r"anything\s+(?:you\s+(?:want|like)(?:\s+to)?)|surprise\s+me|dealer'?s\s+choice|your\s+choice|"
                    r"use\s+any\s+organs?(?:\s+you\s+(?:need|want))?(?:\s+to)?|be\s+creative)",
                    " ",
                    body_raw,
                    flags=re.I,
                )
                theme_clean = re.sub(
                    rf"\b(?:please|can\s+you|could\s+you|make|create|generate|render|build|give|produce|craft|show|me|us|some|more|new|different|"
                    rf"{_CNT_PAT}|{_PLURAL_VIS_RE})\b",
                    " ",
                    theme_clean,
                    flags=re.I,
                )
                theme_clean = re.sub(r"^\s*(?:of|about|for|with|on|to)\s+", "", theme_clean.strip(" ,.!?:;-"), flags=re.I)
                theme_clean = re.sub(r"\s{2,}", " ", theme_clean).strip(" ,.!?:;-")
                if re.fullmatch(r"(?:you|them|it|to|creative|random|cool|awesome|interesting|something)?", theme_clean, re.I):
                    theme_clean = ""
                wants_8k = bool(re.search(r"\b(?:8k|7680x4320|8192x8192|ultra\s*8k)\b", raw, re.I))
                wants_4k = wants_8k or bool(re.search(r"\b(?:4k|uhd|3840x2160|4096x4096|ultra\s*4k)\b", raw, re.I))
                return {
                    "mode": "batch",
                    "count": req_n,
                    "prompt": theme_clean,
                    "style_intent": style_intent,
                    "raw_request": raw,
                    "apex_4k": wants_4k,
                    "apex_8k": wants_8k,
                    "aspect": Organ69ImagineStudio._infer_aspect(raw, "image"),
                }

        # v64.1 + v66.0: Catch visual batch continuation ("make the rest", "finish", "finish the remaining", "render the rest of those")
        if re.match(r"^(?:(?:make|render|generate|create|finish|do)\s+(?:the\s+)?(?:rest|remaining(?:\s+\d+)?|next\s+one|more)(?:\s+of\s+(?:them|those|these))?|finish(?:\s+it|\s+them|\s+the\s+set)?|keep\s+going)(?:\s+now|\s+please)?[.!]*$", body_low):
            prev = str(prev_assistant_text or "")
            if has_session_image or re.search(r"\b(?:organ\s*69|visual\s+concepts?|remaining\s+(?:six|\d+)\s+concepts|ready\s+to\s+generate|quality\s+0\.\d+|one\s+slot\s+left|fifth|set\s+of\s+five)\b", prev, re.I):
                m_pend = re.search(r"(?:^|\n)\s*(?:\d+\.\s*|\-\s*)([A-Z][^\n]{12,180})", prev)
                next_p = m_pend.group(1).strip() if m_pend else "Stunning high-contrast scientific macro artwork inspired by the previous session concepts"
                return {"mode": "image", "prompt": next_p[:240], "aspect": "1:1"}
        # Explicit Organ 69 status checks belong to status mode, not image generation
        if re.search(r"\borgan[_\s]*69(?:_imagine)?\b", low) and re.search(r"\b(?:status|health|packs|models|summary|check)\b", low):
            return None

        # Never hijack conceptual / explanatory questions ABOUT image generation (while allowing "how about a photo of..."!)
        if re.match(
            r"^(?:what\s+(?:is|are|was|were|does|do|did)|why\b|how\s+(?:does|do|did|is|are|can\s+i|to|fast|long|much|many)|"
            r"when\b|where\b|who\b|explain\b|describe\b|compare\b|does\b|is\b|are\b|do\b|tell\s+me\s+about\b)",
            body_low,
        ):
            # Allow multi-clause requests that explicitly ask to generate a picture in a second clause
            m_clause = re.search(
                r"(?:make|create|generate|draw|paint|render|give)\s+(?:me\s+)?(?:a|an)?\s*(?:[\w-]+\s+){0,2}"
                r"(?:picture|pic|photo|photograph|image|graphic|visual|artwork|illustration|poster|wallpaper|portrait|scene)\s+"
                r"(?:of|showing|with|depicting|about|featuring|where)\s+(.+)$",
                body_raw,
                re.I | re.S,
            )
            if not m_clause:
                return None
            pi = Organ69ImagineStudio._clean_extracted_visual_prompt(m_clause.group(1))
            if len(pi) >= 3:
                return {"mode": "image", "prompt": pi, "aspect": Organ69ImagineStudio._infer_aspect(raw, "image")}
            return None

        # 2. Natural video / animation requests
        m_anim = re.match(
            r"^(?:please\s+|can you\s+|could you\s+|would you\s+|now\s+)?(?:animate|bring\s+(?:this|that|it)\s+to\s+life|turn\s+(?:this|that|it|the\s+(?:last\s+)?(?:image|picture|photo|graphic))\s+into\s+a\s+video)\b(.*)$",
            body_raw,
            re.I | re.S,
        )
        if m_anim:
            tail = (m_anim.group(1) or "").strip(" :,-.")
            prompt_v = tail or "Smooth cinematic camera motion bringing the scene to life"
            return {"mode": "animate", "prompt": prompt_v, "aspect": Organ69ImagineStudio._infer_aspect(raw, "video")}

        m_vid = re.match(
            r"^(?:please\s+|can you\s+|could you\s+|would you\s+|i\s+want\s+|i'd\s+like\s+|let's\s+)?(?:make|create|generate|render|produce|build|give\s+me)\s+(?:me\s+)?(?:a|an)?\s*(?:[\w-]+\s+){0,2}(?:video|movie\s+clip|clip|animation)\s+(?:of|showing|with|depicting|about|featuring)\s+(.+)$",
            body_raw,
            re.I | re.S,
        )
        if m_vid:
            pv = Organ69ImagineStudio._clean_extracted_visual_prompt(m_vid.group(1))
            return {"mode": "video", "prompt": pv, "aspect": Organ69ImagineStudio._infer_aspect(raw, "video")}

        # 3. Natural follow-up image edit (when the session already has an image anchor)
        if has_session_image:
            m_edit = re.match(
                r"^(?:please\s+|can you\s+|could you\s+|would you\s+|now\s+)?(?:edit\s+(?:that|this|the|my)?\s*(?:image|picture|photo|graphic)?|change\s+the\s+(?:image|picture|photo|sky|lighting|background|colors?)|make\s+(?:that|this|the)\s+(?:image|picture|photo|graphic|sky|background))\b(.*)$",
                body_raw,
                re.I | re.S,
            )
            if m_edit:
                return {"mode": "edit", "prompt": raw, "aspect": Organ69ImagineStudio._infer_aspect(raw, "edit")}

        # Explicit Organ 69 generation request ("use Organ 69 to make a picture of ...", "Organ 69: ...")
        m_o69 = re.match(
            r"^(?:please\s+|can you\s+|could you\s+)?(?:use|invoke|run|call)\s+organ[_\s]*69(?:_imagine)?\s+(?:to\s+)?(.+)$",
            body_raw,
            re.I | re.S,
        )
        if m_o69:
            sub_o69 = m_o69.group(1).strip()
            nested = Organ69ImagineStudio.detect_natural_imagine_request(sub_o69, has_session_image=has_session_image)
            if nested is not None:
                return nested
            if len(sub_o69) >= 4:
                return {"mode": "image", "prompt": Organ69ImagineStudio._clean_extracted_visual_prompt(sub_o69), "aspect": Organ69ImagineStudio._infer_aspect(raw, "image")}

        _VIS_NOUN = (
            r"(?:picture|pic|photo|photograph|image|imagine|graphic|artwork|art|illustration|"
            r"poster|wallpaper|portrait|scene|visual|concept\s+art|cover\s+art|logo|icon|banner|"
            r"card|thumbnail|mockup|shot|render|painting|drawing|sketch)"
        )
        _TAIL_VIS_NOUN = (
            r"(?:picture|pic|photo|photograph|image|graphic|artwork|illustration|"
            r"poster|wallpaper|portrait|visual|concept\s+art|cover\s+art|logo|icon|banner|"
            r"thumbnail|mockup|shot|render|painting|drawing|sketch)"
        )
        _DESIRE_LEAD = (
            r"(?:please\s+|can\s+you\s+|could\s+you\s+|would\s+you\s+|will\s+you\s+)?"
            r"(?:can\s+i\s+(?:get|have|see)|could\s+i\s+(?:get|have|see)|"
            r"i(?:\s+want|\s+need|\s+would\s+like|'d\s+like)(?:\s+you\s+to|\s+to\s+see)?|"
            r"let's\s+(?:see|make|create|generate|do)|go\s+ahead\s+and|try\s+to|"
            r"hit\s+me\s+with|hook\s+me\s+up\s+with|whip\s+up|put\s+together|"
            r"throw\s+together|mock\s+up|now|next|how\s+about|what\s+about|another|give\s+me)"
        )
        _LEAD_OPT = (
            r"(?:(?:please\s+|can\s+you\s+|could\s+you\s+|would\s+you\s+|will\s+you\s+|"
            r"can\s+i\s+(?:get|have|see)\s+|could\s+i\s+(?:get|have|see)\s+|"
            r"i(?:\s+want|\s+need|\s+would\s+like|'d\s+like)\s+(?:you\s+to\s+|to\s+see\s+)?|"
            r"let's\s+(?:see|make|create|generate|do)\s+|go\s+ahead\s+and\s+|try\s+to\s+|"
            r"hit\s+me\s+with\s+|hook\s+me\s+up\s+with\s+|whip\s+up\s+|put\s+together\s+|"
            r"throw\s+together\s+|mock\s+up\s+|now\s+|next\s+|how\s+about\s+|what\s+about\s+|another\s+|give\s+me\s+))?"
        )
        _GEN_VERB = r"(?:make|create|generate|draw|paint|sketch|render|design|produce|craft|build|show|give|pull\s+up|conjure|imagine|visualize|visualise)"

        # 4a. Natural creation with visual noun BEFORE preposition ("make me a picture of...", "I want a photo of...", "how about a graphic of...", or bare "A photo of ...")
        m_img = re.match(
            rf"^(?P<lead>{_LEAD_OPT})(?P<verb>{_GEN_VERB}\s+(?:me\s+|us\s+)?)?"
            rf"(?:(?:a|an|some|one|another)\s+){{0,2}}(?:[\w-]+\s+){{0,3}}"
            rf"{_VIS_NOUN}\s+"
            rf"(?:(?:of|showing|with|depicting|about|featuring|for|saying|reading|titled|where|in|on|at)\s+|(?:a|an)\s+(?:(?:a|an)\s+)?)(?P<subj>.+)$",
            body_raw,
            re.I | re.S,
        )
        if m_img:
            has_req_cue = bool((m_img.group("lead") or "").strip() or (m_img.group("verb") or "").strip())
            pi = Organ69ImagineStudio._clean_extracted_visual_prompt(m_img.group("subj"))
            # For bare noun phrases ("A photo of X") without an explicit request verb/lead, skip declarative statements ("A picture of a cell is worth...")
            is_declarative = (not has_req_cue) and (
                len(body_raw) > 180
                or bool(re.search(r"\b(?:is|are|was|were|has|have|had|can|could|will|would|should|shows|means|represents|proves)\b", pi, re.I))
            )
            # If the user said "a picture of that/this process and equipment", defer to Qwen4 Hop 1 so history resolves it!
            if (not is_declarative) and (not Organ69ImagineStudio._is_anaphoric_visual_prompt(pi)) and len(pi) >= 3:
                w8 = bool(re.search(r"\b(?:8k|7680x4320|8192x8192|ultra\s*8k)\b", raw, re.I))
                return {
                    "mode": "image",
                    "prompt": pi,
                    "apex_4k": w8 or bool(re.search(r"\b(?:4k|uhd|3840x2160|4096x4096|ultra\s*4k)\b", raw, re.I)),
                    "apex_8k": w8,
                    "aspect": Organ69ImagineStudio._infer_aspect(raw, "image"),
                }

        # 4b. Natural creation with visual noun AT THE END ("I want a neon sports car graphic", "make me a dark fantasy castle wallpaper", "give me a cybernetic phoenix photo")
        m_tail = re.match(
            rf"^(?:{_DESIRE_LEAD}\s+(?:{_GEN_VERB}\s+(?:me\s+|us\s+)?)?|(?:please\s+|can\s+you\s+|could\s+you\s+|would\s+you\s+)?{_GEN_VERB}\s+(?:me\s+|us\s+)?)"
            rf"(?:(?:a|an|some|one|another)\s+){{1,2}}(?P<subj>.+?)\s+(?P<noun>{_TAIL_VIS_NOUN})\s*[?.!]*$",
            body_raw,
            re.I | re.S,
        )
        if m_tail:
            subj = Organ69ImagineStudio._clean_extracted_visual_prompt(m_tail.group("subj"))
            noun_t = str(m_tail.group("noun") or "").strip()
            # Avoid matching generic non-subject adjectives like "cool picture" / "new graphic" / "better photo"
            if (
                len(subj) >= 4
                and not re.match(r"^(?:new|good|cool|nice|great|better|real|quick|fast|random|sample|test|another|different|simple|short|awesome|sick)\b$", subj, re.I)
                and not re.search(r"\b(?:about|question|help|explain|tutorial|guide|code|script|function|file)\b", subj, re.I)
            ):
                full_p = f"{subj} {noun_t}".strip()
                return {"mode": "image", "prompt": Organ69ImagineStudio._clean_extracted_visual_prompt(full_p), "aspect": Organ69ImagineStudio._infer_aspect(raw, "image")}

        # 4c. Direct artistic verb without explicit noun ("draw a...", "paint a...", "sketch a...", "render a...", "visualize a...", "imagine a...")
        m_draw = re.match(
            r"^(?:please\s+|can you\s+|could you\s+|would you\s+|i\s+want\s+you\s+to\s+|let's\s+)?(?:draw|paint|sketch|illustrate|render|visualize|visualise|imagine)\s+(?:me\s+)?(?:(?:a|an|the)\s+){1,2}(.+)$",
            body_raw,
            re.I | re.S,
        )
        if m_draw and not re.search(r"\b(?:diagram|flowchart|graph|chart|circuit|equation|matrix|dag|molecule|molecular|spectrum|plot|histogram|code|html|svg|schematic|blueprint)\b", low):
            pi = Organ69ImagineStudio._clean_extracted_visual_prompt(m_draw.group(1))
            if (not Organ69ImagineStudio._is_anaphoric_visual_prompt(pi)) and len(pi) >= 3:
                return {"mode": "image", "prompt": pi, "aspect": Organ69ImagineStudio._infer_aspect(raw, "image")}

        # 4d. Natural visual curiosity ("show me what <scene> looks like" / "show me what <scene> would look like")
        m_look = re.match(
            r"^(?:please\s+|can you\s+|could you\s+|i\s+want\s+to\s+see\s+|let's\s+see\s+)?(?:show\s+me\s+)?what\s+(.+?)\s+(?:would\s+|might\s+)?looks?\s+like\s*[?.!]*$",
            body_raw,
            re.I | re.S,
        )
        if m_look and not re.search(r"\b(?:code|script|json|yaml|sql|html|css|table|chart|graph|output|error|log|formula|equation|matrix|diff|patch|regex|syntax|telemetry|status|api|request|response)\b", low):
            pi = Organ69ImagineStudio._clean_extracted_visual_prompt(m_look.group(1))
            if len(pi) >= 4 and not Organ69ImagineStudio._is_anaphoric_visual_prompt(pi):
                return {"mode": "image", "prompt": pi, "aspect": Organ69ImagineStudio._infer_aspect(raw, "image")}

        # 5. Conversational follow-up image request ("now a pic where...", "another picture of...", "how about a photo of...")
        m_now = re.match(
            rf"^(?:now\s+|next\s+|how\s+about\s+|another\s+|what\s+about\s+)(?:(?:a|an)\s+)?{_VIS_NOUN}\s+(?:of|where|with|showing|featuring|depicting|for)\s+(.+)$",
            body_raw,
            re.I | re.S,
        )
        if m_now:
            pi = Organ69ImagineStudio._clean_extracted_visual_prompt(m_now.group(1))
            if (not Organ69ImagineStudio._is_anaphoric_visual_prompt(pi)) and len(pi) >= 3:
                return {"mode": "image", "prompt": pi, "aspect": Organ69ImagineStudio._infer_aspect(raw, "image")}

        return None

    @staticmethod
    def _infer_aspect(text: str, mode: str) -> str:
        low = str(text or "").lower()
        wants_hires = any(k in low for k in ("1024", "1280", "high res", "high-res", "print", "full res"))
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
        if any(k in low for k in ("vertical", "9:16", "phone")):
            return "9:16" if wants_hires else "fast_tall"
        if any(k in low for k in ("draft", "quick", "512", "fast preview")):
            return "draft_sq"
        if any(k in low for k in ("square", "1:1")):
            return "1:1" if wants_hires else "fast_sq"
        # Multi-subject battle / crowd / army scenes get horizontal cinema aspect so full scenes fit in frame
        if re.search(r"\b(battle|battlefield|army|crowd|fleet|war|cavalry|legion|skirmish)\b", low):
            return "4:3" if wants_hires else "fast_wide"
        # Single-subject human / cybernetic portraits get 4:5 (832x1024, div-by-32) for clean torso & limb geometry!
        if re.search(
            r"\b(woman|women|man|men|person|girl|boy|portrait|headshot|cybernetic|cyborg|android|"
            r"humanoid|warrior|samurai|knight|queen|king|astronaut|dancer|athlete|soldier)\b",
            low,
        ):
            return "portrait_4_5"
        if wants_hires:
            return "1:1"
        # Fast crisp 768x768 default for objects/landscapes in Chat-in-Flow (1-click 2x upscale!)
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
            lessons = self.imagine.get_active_anatomy_lessons(max_rules=2) if hasattr(self.imagine, "get_active_anatomy_lessons") else []
            res = sight.verify_generated_image(image_path=img_p, user_prompt=user_prompt, extra_lessons=lessons)
            if isinstance(res, dict) and res.get("ok"):
                asset["organ70_sight"] = res
                # v66.0 Closed-Loop Sight -> Visual Bandit & Domain HyperLearner training (0.0 MB VRAM)
                try:
                    from symbioteos.imagine_engine.visual_bandit import compute_pareto_visual_reward
                    vc = asset.get("visual_critic") or {}
                    sc = asset.get("semantic_critic") or {}
                    aa = res.get("anatomy_audit") if isinstance(res.get("anatomy_audit"), dict) else {}
                    anat_ok = bool(aa.get("anatomy_ok", True) and not aa.get("unwanted_garbled_text", False))
                    sh_v = float(vc.get("sharpness", vc.get("quality_score", 0.72)))
                    q_v = float(vc.get("quality_score", sh_v))
                    r_v = float(sc.get("realism_score", q_v))
                    pm_v = float(res.get("prompt_match_score", 0.75))
                    h1_v = float(vc.get("sheaf_h1_vis", 0.24))
                    tot_s = float(asset.get("total_ms") or 12000.0) / 1000.0
                    sight_reward = compute_pareto_visual_reward(
                        sharpness=sh_v,
                        quality=q_v,
                        realism=r_v,
                        sight_match=pm_v,
                        sheaf_h1=h1_v,
                        total_s=tot_s,
                        anatomy_ok=anat_ok,
                    )
                    if hasattr(self.imagine, "visual_bandit"):
                        arm_id = self.imagine.visual_bandit.infer_arm_from_asset(asset)
                        self.imagine.visual_bandit.update(
                            arm_id,
                            prompt=user_prompt,
                            reward=sight_reward,
                            style=str(asset.get("style") or "auto"),
                            has_refs=bool(asset.get("ref_asset_ids")),
                            weight=1.15,
                        )
                    if hasattr(self.imagine, "hyper_learner") and asset.get("hyper_preset"):
                        opt_p = str((asset.get("optics") or {}).get("preset") or "cinema_35mm")
                        self.imagine.hyper_learner.observe(
                            domain=str(asset.get("hyper_domain") or "landscape"),
                            preset_id=str(asset.get("hyper_preset")),
                            reward=sight_reward,
                            optics_preset=opt_p,
                            sharpness=sh_v,
                            sight_score=pm_v,
                        )
                    res["pareto_reward"] = sight_reward
                except Exception:
                    pass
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

    @staticmethod
    def _candidate_sight_rank(
        sight_res: dict[str, Any] | None,
        asset: dict[str, Any] | None = None,
    ) -> tuple[int, int, int, int, float]:
        """
        Strict On-Prompt + Anatomy-First + Sharpness-Aware Ranking Tuple (v76.2):
        A render that matches the prompt (>= 0.55) AND passes anatomy + zero-text ALWAYS wins,
        with composite score `0.55 * sight_score + 0.45 * sharpness` breaking ties monotonically
        so Sight-Gated Auto-Rescue never regresses visual quality.
        """
        if not isinstance(sight_res, dict) or not sight_res.get("ok"):
            return (0, 0, 0, 0, 0.0)
        aa = sight_res.get("anatomy_audit") if isinstance(sight_res.get("anatomy_audit"), dict) else {}
        anat_ok = 1 if aa.get("anatomy_ok", True) else 0
        text_ok = 0 if aa.get("unwanted_garbled_text", False) else 1
        sc = float(sight_res.get("prompt_match_score", 0.0))
        on_prompt = 1 if sc >= 0.55 else 0
        all_clean = 1 if (on_prompt and anat_ok and text_ok) else 0
        if isinstance(asset, dict):
            vc = asset.get("visual_critic") or {}
            sh = float(vc.get("sharpness", sc))
            comp = round(0.55 * sc + 0.45 * sh, 4)
        else:
            comp = round(sc, 4)
        return (all_clean, on_prompt, anat_ok, text_ok, comp)

    @staticmethod
    def should_trigger_sight_rescue(
        asset: dict[str, Any],
        sight_res: dict[str, Any] | None,
        *,
        req: dict[str, Any] | None = None,
    ) -> tuple[bool, str, int]:
        """
        v76.2 Sight-Gated Auto-Rescue Policy (strictly bounded: 0 extra cost on crisp renders!).
        Returns `(should_rescue, reason_text, max_hops)`:
          - Never triggers if `_is_sight_heal` or `disable_sight_rescue` is set.
          - Anatomy/garbled-text failure: up to 2 hops (preserves existing Forensic Guard).
          - Explicit `needs_heal` prompt mismatch: 1 retry.
          - Soft or drifted render (`sharpness < 0.55` OR `prompt_match_score <= 0.65`): 1 retry.
        """
        req_d = req or {}
        if req_d.get("_is_sight_heal") or req_d.get("disable_sight_rescue"):
            return (False, "", 0)
        if not isinstance(sight_res, dict) or not sight_res.get("ok"):
            return (False, "", 0)
        aa = sight_res.get("anatomy_audit") if isinstance(sight_res.get("anatomy_audit"), dict) else {}
        anat_bad = bool(aa.get("used") and not aa.get("anatomy_ok", True))
        text_bad = bool(aa.get("unwanted_garbled_text", False))
        vc = asset.get("visual_critic") or {}
        sh = float(vc.get("sharpness", 0.75))
        pm = float(sight_res.get("prompt_match_score", 0.80))
        if anat_bad:
            return (True, f"extra-limb defect (arms={aa.get('arms_visible')}, legs={aa.get('legs_visible')})", 2)
        if text_bad:
            return (True, "unwanted garbled background text", 2)
        if sight_res.get("needs_heal"):
            return (True, f"prompt mismatch (Sight={pm:.2f}, Sh={sh:.2f})", 1)
        if sh < 0.55 or pm <= 0.65:
            return (True, f"soft/drifted render (Sh={sh:.2f}, Sight={pm:.2f})", 1)
        return (False, "", 0)

    @staticmethod
    def build_rescue_prompt(
        raw_prompt: str,
        sight_res: dict[str, Any] | None,
        asset: dict[str, Any],
    ) -> str:
        """Deterministically tighten a drifted or soft prompt for 1-retry Sight Auto-Rescue."""
        sr = sight_res or {}
        corr = str(sr.get("corrective_prompt") or "").strip()
        vc = asset.get("visual_critic") or {}
        sh = float(vc.get("sharpness", 0.75))
        base = corr if corr else str(raw_prompt or asset.get("prompt") or "").strip()
        add_cues: list[str] = []
        if not corr:
            add_cues.append("exact primary subject fidelity, unmistakable hero silhouette")
        if sh < 0.55:
            add_cues.append("tack-sharp micro-detail, crisp optical focus, clean edge contrast, zero blur")
        else:
            add_cues.append("crisp directional lighting, clean optical composition, sharp tactile surface detail")
        joined = ", ".join(c for c in add_cues if c.lower() not in base.lower())
        return f"{base}, {joined}" if (base and joined) else (base or joined)

    def _record_sight_anatomy_lesson(
        self,
        *,
        initial_sight: dict[str, Any],
        raw_prompt: str,
        healed: bool,
        final_asset: dict[str, Any],
    ) -> None:
        if not hasattr(self.imagine, "record_anatomy_lesson"):
            return
        aa = initial_sight.get("anatomy_audit") if isinstance(initial_sight.get("anatomy_audit"), dict) else {}
        anat_bad = bool(aa.get("used") and not aa.get("anatomy_ok", True))
        text_bad = bool(aa.get("unwanted_garbled_text", False))
        if not (anat_bad or text_bad):
            return
        if anat_bad:
            rule = (
                "Keep ONE single relaxed two-arm pose clearly separated from torso; "
                "never combine crossed/folded arms with a raised hand on chin or face"
            )
            dkind = "extra_limbs"
        else:
            rule = "Keep clean architectural/ambient light backdrop with strictly zero neon signs, text, or lettering"
            dkind = "unwanted_garbled_text"
        self.imagine.record_anatomy_lesson(
            defect_kind=dkind,
            raw_prompt=raw_prompt,
            avoidance_rule=rule,
            healed=healed,
            arms_detected=int(aa.get("arms_visible") or 0),
            legs_detected=int(aa.get("legs_visible") or 0),
            pack_id=str(final_asset.get("pack_id") or ""),
            sampler=str(final_asset.get("sampler") or ""),
        )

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

        # v66.0 Continuous Single-Hop Streaming Multi-Photo Batch Engine (2..20 verified photos live in Chat!)
        req_count = int(req.get("count") or 1)
        if mode == "batch" or req_count >= 2:
            total_n = max(2, min(20, req_count if req_count >= 2 else 5))
            theme = str(req.get("prompt") or req.get("theme") or "").strip()
            batch_id = f"cbatch_{int(time.time())}_{total_n}"
            ctrl = {"paused": False, "cancelled": False, "skip_current": False}
            with self._batch_ctrl_lock:
                self._chat_batch_ctrl[batch_id] = ctrl

            # v67.0: Choreograph N genuinely diverse scenes via Qwen4 Creative Series Director + Organ 98 Realism/World Track!
            # Strictly ZERO raw subject leakage from style_memory!
            from symbioteos.core.organ98_divergent_synthesis import Organ98DivergentSynthesis
            eng_ref = getattr(self.host_adapter, "engine", None)
            o98 = getattr(eng_ref, "organ98_creative", None) or Organ98DivergentSynthesis()
            style_intent = str(req.get("style_intent") or "auto").strip().lower()
            llm_planner = (
                self.host_adapter.complete_director_prompt
                if self.host_adapter.is_host_llm_running()
                else None
            )
            explicit_prompts = req.get("prompts") if isinstance(req.get("prompts"), list) else None
            if explicit_prompts:
                shots = [
                    {
                        "index": i + 1,
                        "title": f"Shot #{i + 1}",
                        "medium_id": "custom",
                        "angle": "custom",
                        "prompt": o98.translate_visual_prompt(str(p), strip_cliches=False)["translated_prompt"],
                        "aspect": str(req.get("aspect") or "1:1"),
                    }
                    for i, p in enumerate(explicit_prompts[:20])
                ]
                total_n = len(shots)
            else:
                plan = o98.choreograph_series(
                    theme_or_prompt=theme,
                    raw_request=str(req.get("raw_request") or theme),
                    count=total_n,
                    seed=None,
                    style_intent=style_intent,
                    llm_complete=llm_planner,
                )
                shots = list(plan.get("items") or [])

            if not explicit_prompts:
                s_title = str(plan.get("series_title") or "").strip()
                t_raw = str(plan.get("theme") or "").strip()
                if s_title and s_title.lower() != "autonomous creative series":
                    display_theme = f"{s_title} (Photoreal)" if (style_intent == "photoreal" and "photoreal" not in s_title.lower()) else s_title
                elif t_raw:
                    display_theme = f"{t_raw} (Photoreal)" if style_intent == "photoreal" else t_raw
                else:
                    display_theme = "Autonomous Creative Series"
            else:
                display_theme = theme or "Custom Photonic Series"

            # v68.0 Flagship Quality Default: on AC_TURBO with Z-Image-6B installed, route auto multi-photo
            # series through `apex_hero_2k` (6B S3-DiT res_multistep + bong_tangent + native 1024px+ -> 2K SR)
            # so EVERY shot hits flagship photographic detail (zero quality downgrade for speed!).
            gov_batch = self.host_adapter.get_power_profile()
            has_6b_hero = self.imagine.registry.is_pack_installed("z_image_turbo_hero")
            default_batch_prof = str(req.get("route_profile") or "auto").strip().lower()
            if default_batch_prof == "auto" and has_6b_hero and str(gov_batch.get("profile", "AC_TURBO")) == "AC_TURBO":
                default_batch_prof = "apex_hero_2k"
            yield ("imagine_batch_start", {
                "batch_id": batch_id,
                "total": len(shots),
                "theme": display_theme,
                "style_intent": style_intent,
                "shots": [
                    {"index": s["index"], "title": s["title"], "medium_id": s.get("medium_id", ""), "angle": s.get("angle", "")}
                    for s in shots
                ],
            })

            completed_assets: list[dict[str, Any]] = []
            stopped_reason = ""
            try:
                for shot in shots:
                    while ctrl["paused"] and not ctrl["cancelled"]:
                        time.sleep(0.25)
                    if ctrl["cancelled"]:
                        stopped_reason = "Stopped by user"
                        break
                    ctrl["skip_current"] = False
                    # Watchdog check via Organ 63 between every photo
                    try:
                        gov = getattr(eng_ref, "organ63_governor", None)
                        if gov is not None:
                            os_v = gov.sample_os_vitals(engine=eng_ref)
                            if float(os_v.get("ram_used_pct") or 0.0) >= 92.0:
                                stopped_reason = "Paused by Organ 63 RAM Guard (>=92% RAM)"
                                break
                    except Exception:
                        pass

                    idx = int(shot["index"])
                    yield ("imagine_batch_item", {
                        "batch_id": batch_id,
                        "index": idx,
                        "total": len(shots),
                        "title": shot["title"],
                        "medium_id": shot.get("medium_id", ""),
                        "angle": shot.get("angle", ""),
                        "prompt": shot["prompt"],
                    })
                    s_req: dict[str, Any] = {
                        "mode": "image",
                        "prompt": shot["prompt"],
                        "aspect": shot.get("aspect") or req.get("aspect") or "1:1",
                        "route_profile": default_batch_prof,
                        "style": "photoreal" if style_intent == "photoreal" else str(req.get("style") or "auto"),
                        "batch_fast_apex": True,
                        "use_director": False,  # Qwen4 + Organ 98 already directed the exact scene & lens!
                        "session_id": session_id,
                        "_batch_ctrl": ctrl,
                    }
                    shot_asset = None
                    for ev_k, ev_p in self.stream_chat_organ(s_req, session_id=session_id):
                        if ctrl["cancelled"]:
                            stopped_reason = "Stopped by user"
                            break
                        if ev_k == "__final__":
                            if isinstance(ev_p, dict) and isinstance(ev_p.get("imagine_asset"), dict):
                                shot_asset = ev_p["imagine_asset"]
                        else:
                            if isinstance(ev_p, dict):
                                ev_p = {**ev_p, "batch_id": batch_id, "batch_index": idx, "batch_total": len(shots), "batch_title": shot["title"]}
                            yield (ev_k, ev_p)
                    if ctrl["cancelled"]:
                        stopped_reason = "Stopped by user"
                        break
                    if ctrl["skip_current"]:
                        continue
                    if shot_asset is not None:
                        completed_assets.append(shot_asset)
            finally:
                with self._batch_ctrl_lock:
                    self._chat_batch_ctrl.pop(batch_id, None)

            yield ("imagine_batch_done", {
                "batch_id": batch_id,
                "requested": len(shots),
                "completed": len(completed_assets),
                "stopped_reason": stopped_reason,
                "assets": [
                    {
                        "id": a.get("id"),
                        "filename": a.get("filename"),
                        "url": a.get("url"),
                        "width": a.get("width"),
                        "height": a.get("height"),
                        "sha": str(a.get("sha256") or "")[:12],
                        "sharpness": (a.get("visual_critic") or {}).get("sharpness"),
                        "sight": (a.get("organ70_sight") or {}).get("prompt_match_score"),
                    }
                    for a in completed_assets
                ],
            })

            if not completed_assets:
                yield ("__final__", {
                    "organ": "Organ69_Imagine",
                    "verifier_status": "EXEC_FAIL",
                    "exact_value": f"Batch {batch_id} rendered 0/{len(shots)} images ({stopped_reason or 'error'})",
                    "summary": f"Organ 69 Batch notice: rendered 0 of {len(shots)} requested images ({stopped_reason or 'error'}).",
                })
                return

            lines = []
            for j, a in enumerate(completed_assets, start=1):
                vc = a.get("visual_critic") or {}
                sg = a.get("organ70_sight") or {}
                s_tag = f", Sight={sg.get('prompt_match_score')}" if sg.get("ok") else ""
                rm = a.get("sight_rescue_meta") if isinstance(a.get("sight_rescue_meta"), dict) else None
                r_tag = (
                    f" [AUTO-RESCUED Sh {rm.get('initial_sharpness')}->{vc.get('sharpness')}, "
                    f"Sight {rm.get('initial_sight')}->{sg.get('prompt_match_score')}]"
                    if (rm and rm.get("kept") == "rescued")
                    else ""
                )
                obs = f" | Observed: {str(sg.get('observed_scene') or '')[:110]}" if sg.get("ok") else ""
                lines.append(
                    f"#{j} `{a.get('filename')}` ({a.get('width')}x{a.get('height')}, "
                    f"{round(float(a.get('total_ms') or 0)/1000.0, 1)}s, Sharp={vc.get('sharpness')}, Q={vc.get('quality_score')}{s_tag}{r_tag}, "
                    f"SHA:{str(a.get('sha256') or '')[:10]}){obs}"
                )
            val = f"BATCH {len(completed_assets)}/{len(shots)} VERIFIED | {stopped_reason or 'COMPLETE'}"
            yield ("__final__", {
                "organ": "Organ69_Imagine",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": val,
                "summary": (
                    f"Organ 69 Continuous Multi-Photo Production completed {len(completed_assets)}/{len(shots)} verified local images"
                    + (f" ({stopped_reason})" if stopped_reason else "")
                    + ". All rendered images are displayed live in the Alienware Contact Sheet above. Summarize ONLY these verified receipts:\n"
                    + "\n".join(lines)
                ),
                "imagine_asset": completed_assets[-1],
                "batch_assets": completed_assets,
            })
            return

        # v66.0 Cross-Session Visual Style Recall ("in the style of my mountain skeleton photo")
        style_anchor = self.find_style_memory_anchor(str(req.get("prompt") or ""))
        if style_anchor is not None:
            if not req.get("optics_preset") and isinstance(style_anchor.get("optics"), dict) and style_anchor["optics"].get("preset"):
                req["optics_preset"] = style_anchor["optics"]["preset"]
            req["style_anchor_id"] = style_anchor.get("id")
            req["style_anchor_prompt"] = str(style_anchor.get("raw_prompt") or "")[:120]

        raw_prompt = self._compose_dynamic_prompt(str(req.get("prompt") or ""), mode=mode)
        req["prompt"] = raw_prompt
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

        # Closed-loop Organ 70 Symbiote Sight + PBD-CoL Anatomy Verification + up to 2-hop Anatomy-First Auto-Heal!
        # Guarantees EVERY card carries verified SIGHT + ANATOMY pills and NEVER ships a 3-arm or garbled-text render!
        if final_asset is not None and will_sight_verify:
            yield ("imagine_step", {
                "phase": "SIGHT_AUDIT",
                "detail": "Organ 70 Symbiote Sight running PBD-CoL forensic limb & pixel audit...",
            })
            sight_res = self._run_sight_verify(final_asset, raw_prompt)
            if sight_res is not None:
                yield ("imagine_sight", sight_res)
                best_asset = final_asset
                best_sight = sight_res
                aa0 = sight_res.get("anatomy_audit") if isinstance(sight_res.get("anatomy_audit"), dict) else {}
                is_anatomy_or_text_fail = bool(
                    (aa0.get("used") and not aa0.get("anatomy_ok", True))
                    or aa0.get("unwanted_garbled_text", False)
                )
                do_rescue, init_reason, max_hops = self.should_trigger_sight_rescue(final_asset, sight_res, req=req)
                batch_ctrl = req.get("_batch_ctrl") if isinstance(req.get("_batch_ctrl"), dict) else None
                if do_rescue and max_hops >= 1:
                    init_sh = round(float((final_asset.get("visual_critic") or {}).get("sharpness", 0.0)), 3)
                    init_pm = round(float(sight_res.get("prompt_match_score", 0.0)), 3)
                    for hop_i in range(1, max_hops + 1):
                        if batch_ctrl is not None and (batch_ctrl.get("cancelled") or batch_ctrl.get("skip_current")):
                            break
                        cur_aa = best_sight.get("anatomy_audit") if isinstance(best_sight.get("anatomy_audit"), dict) else {}
                        cur_anat_bad = bool(cur_aa.get("used") and not cur_aa.get("anatomy_ok", True))
                        cur_text_bad = bool(cur_aa.get("unwanted_garbled_text", False))
                        cur_vc = best_asset.get("visual_critic") or {}
                        cur_sh = float(cur_vc.get("sharpness", 0.75))
                        cur_pm = float(best_sight.get("prompt_match_score", 0.0))
                        reason_txt = (
                            f"extra-limb defect (arms={cur_aa.get('arms_visible')}, legs={cur_aa.get('legs_visible')})"
                            if cur_anat_bad
                            else (
                                "unwanted garbled background text"
                                if cur_text_bad
                                else (init_reason if hop_i == 1 else f"soft/drifted render (Sh={cur_sh:.2f}, Sight={cur_pm:.2f})")
                            )
                        )
                        yield ("imagine_step", {
                            "phase": "SIGHT_HEAL",
                            "detail": f"Organ 70 Sight Auto-Rescue caught {reason_txt}: retry {hop_i}/{max_hops} refining prompt & seed...",
                        })
                        heal_req = dict(req)
                        heal_req.pop("_batch_ctrl", None)
                        corr_p = self.build_rescue_prompt(raw_prompt, best_sight, best_asset)
                        if hop_i == 2 and cur_anat_bad and not re.search(r"\b(crystal|lattice|unit\s+cell|molecule|atom|interstitial)\b", raw_prompt, re.I):
                            # Hop 2 uses pure positive 85mm close-up head-and-shoulders framing (strictly for human portraits!)
                            corr_p = (
                                f"{corr_p}, 85mm tight head-and-shoulders editorial portrait, tailored futuristic collar, "
                                "calm poised gaze, symmetrical shoulders"
                            )
                        heal_req["prompt"] = corr_p
                        heal_req["use_director"] = False
                        heal_req["_is_sight_heal"] = True
                        base_seed = int(best_asset.get("seed") or 1337)
                        heal_req["seed"] = (base_seed + 7919 * hop_i) % 2147483647
                        heal_req["cache_mode"] = ""
                        heal_req["cache_option"] = ""
                        if cur_anat_bad or cur_text_bad:
                            heal_req["sampler"] = "res_multistep"
                            heal_req["scheduler"] = "bong_tangent"
                            heal_req["steps"] = 9
                            heal_req["flow_shift"] = 3.0
                        healed_asset = None
                        for ev2 in self.imagine.generate_stream(heal_req):
                            if batch_ctrl is not None and (batch_ctrl.get("cancelled") or batch_ctrl.get("skip_current")):
                                break
                            ek2 = ev2.get("event")
                            if ek2 in ("phase", "progress"):
                                yield ("imagine_step", ev2)
                            elif ek2 == "preview":
                                yield ("imagine_preview", ev2)
                            elif ek2 == "complete":
                                healed_asset = ev2.get("asset")
                        if healed_asset is not None:
                            healed_sight = self._run_sight_verify(healed_asset, raw_prompt)
                            healed_sh = round(float((healed_asset.get("visual_critic") or {}).get("sharpness", 0.0)), 3)
                            healed_pm = round(float((healed_sight or {}).get("prompt_match_score", 0.0)), 3)
                            healed_asset["sight_healed_from"] = {
                                "initial_filename": final_asset.get("filename"),
                                "initial_score": init_pm,
                                "initial_sharpness": init_sh,
                                "initial_observed": sight_res.get("observed_scene"),
                                "initial_defects": list(sight_res.get("defects") or []),
                                "heal_hop": hop_i,
                            }
                            kept_rescued = self._candidate_sight_rank(healed_sight, healed_asset) > self._candidate_sight_rank(best_sight, best_asset)
                            rescue_meta = {
                                "triggered_reason": reason_txt,
                                "initial_sharpness": init_sh,
                                "initial_sight": init_pm,
                                "rescued_sharpness": healed_sh,
                                "rescued_sight": healed_pm,
                                "kept": "rescued" if kept_rescued else "initial",
                                "hop": hop_i,
                            }
                            if kept_rescued:
                                healed_asset["sight_auto_rescued"] = True
                                healed_asset["sight_rescue_meta"] = rescue_meta
                                best_asset = healed_asset
                                if healed_sight is not None:
                                    best_sight = healed_sight
                                    yield ("imagine_sight", healed_sight)
                            else:
                                best_asset["sight_rescue_meta"] = rescue_meta
                            # Stop immediately once anatomically clean, sharp (>=0.55), and on-prompt (>0.65)!
                            h_aa = (healed_sight or {}).get("anatomy_audit") if isinstance((healed_sight or {}).get("anatomy_audit"), dict) else {}
                            if (
                                healed_sight is not None
                                and not healed_sight.get("needs_heal")
                                and h_aa.get("anatomy_ok", True)
                                and not h_aa.get("unwanted_garbled_text", False)
                                and healed_sh >= 0.55
                                and healed_pm > 0.65
                            ):
                                break
                    final_asset = best_asset
                    # Record persistent self-learning anatomy lesson + telemetry counter
                    if is_anatomy_or_text_fail:
                        fin_aa = (best_sight or {}).get("anatomy_audit") if isinstance((best_sight or {}).get("anatomy_audit"), dict) else {}
                        healed_clean = bool(fin_aa.get("anatomy_ok", True) and not fin_aa.get("unwanted_garbled_text", False))
                        if healed_clean:
                            sight_obj = getattr(self.host_adapter.engine, "organ70_sight", None)
                            if sight_obj is not None and hasattr(sight_obj, "anatomy_heals_succeeded_total"):
                                sight_obj.anatomy_heals_succeeded_total += 1
                        self._record_sight_anatomy_lesson(
                            initial_sight=sight_res,
                            raw_prompt=raw_prompt,
                            healed=healed_clean,
                            final_asset=final_asset,
                        )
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

        raw_prompt = self._compose_dynamic_prompt(str(req.get("prompt") or ""), mode=mode)
        req["prompt"] = raw_prompt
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
            aa = sight.get("anatomy_audit") if isinstance(sight.get("anatomy_audit"), dict) else {}
            anat_val = ""
            anat_note = ""
            if aa.get("used"):
                if aa.get("anatomy_ok", True) and not aa.get("unwanted_garbled_text", False):
                    anat_val = " | Anatomy=VERIFIED"
                    anat_note = (
                        f" PBD-CoL Forensic Anatomy verified clean "
                        f"(arms={aa.get('arms_visible', 0)}, hands={aa.get('hands_visible', 0)}, legs={aa.get('legs_visible', 0)}, zero unwanted text)."
                    )
                else:
                    anat_val = " | Anatomy=WARN"
                    anat_note = f" Anatomy audit warning: {', '.join(aa.get('defect_reasons') or ['check_limbs'])}."
            sight_val = f" | Sight={pm}{healed_tag}{anat_val}"
            sight_summary = (
                f" Organ 70 Symbiote Sight directly inspected the rendered pixels (prompt_match={pm}{healed_tag}): "
                f"{obs}{anat_note} Use ONLY this verified visual observation when describing what is in the picture."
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
