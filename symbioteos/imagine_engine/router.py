"""
Adaptive Visual Cortex Router (Prompt-to-Silicon Intelligence)
==============================================================
100% clean-room, CPU-only (< 0.1 ms, 0 MB GPU VRAM), standalone-first router
that couples prompt semantics, anatomy/typography complexity, Organ 63 power state,
and cognitive telemetry to choose the optimal Vulkan diffusion model, step count,
LoRA acceleration, and neural super-resolution path.

Zero imports from symbioteos.server. Strictly zero AI dashes.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

# Semantic cues where 6B S3-DiT (Z-Image-Turbo) dramatically outperforms 4B distilled FLUX.2-klein:
# multi-person interactions, human hands/faces, documentary emotion, and crisp legible typography/logos.
_HERO_HUMAN_RE = re.compile(
    r"\b("
    r"person|people|human|humans|man|men|woman|women|girl|boy|child|family|friends|couple|"
    r"portrait|headshot|face|faces|hands?|fingers?|politician|politics|arguing|fighting|"
    r"debating|conversation|interview|crowd|protest|street\s+photo|candid|documentary|"
    r"fashion|athlete|chef|doctor|scientist|musician|singer|dancer|soldier|astronaut|"
    r"editorial|photorealistic|film\s+still|selfie|group\s+photo"
    r")\b",
    re.I,
)

_HERO_TYPO_RE = re.compile(
    r"\b("
    r"text|title|poster|logo|banner|sign|neon\s+sign|billboard|book\s+cover|magazine|"
    r"typography|lettering|written|quote|saying|reads|label|badge|emblem|flyer|"
    r"infographic|thumbnail|album\s+cover|wordmark|watermark-free\s+poster|card|headline"
    r")\b",
    re.I,
)

_QUOTED_TEXT_RE = re.compile(r'["\'][^"\']{2,48}["\']')

_ANIME_CUES_RE = re.compile(r"\b(anime|manga|cel\s*shaded|studio\s+ghibli|cyberpunk\s+anime|vtuber|chibi)\b", re.I)


@dataclass(frozen=True)
class AdaptiveRouteDecision:
    pack_id: str
    route_profile: str  # auto, turbo, hero, hires, cinema
    reason_code: str
    reason_label: str
    prefer_neural_upscale: bool
    recommended_upscaler: str  # RealESRGAN_x4plus.safetensors | 4x-UltraSharp.safetensors | lanczos
    use_video_turbo_lora: bool
    recommended_steps: int | None
    recommended_cfg: float | None
    recommended_flow_shift: float | None
    recommended_turbo_2stage: bool
    has_human_cues: bool
    has_typography_cues: bool
    skip_llm_director: bool
    director_focus: str  # general, human_drama, typography, edit, video

    def to_dict(self) -> dict[str, Any]:
        return {
            "pack_id": self.pack_id,
            "route_profile": self.route_profile,
            "reason_code": self.reason_code,
            "reason_label": self.reason_label,
            "prefer_neural_upscale": self.prefer_neural_upscale,
            "recommended_upscaler": self.recommended_upscaler,
            "use_video_turbo_lora": self.use_video_turbo_lora,
            "recommended_steps": self.recommended_steps,
            "recommended_cfg": self.recommended_cfg,
            "recommended_flow_shift": self.recommended_flow_shift,
            "recommended_turbo_2stage": self.recommended_turbo_2stage,
            "has_human_cues": self.has_human_cues,
            "has_typography_cues": self.has_typography_cues,
            "skip_llm_director": self.skip_llm_director,
            "director_focus": self.director_focus,
        }


def analyze_and_route(
    *,
    prompt: str,
    mode: str,
    requested_pack_id: str = "",
    route_profile: str = "auto",
    style: str = "auto",
    installed_packs: set[str],
    has_neural_upscaler: bool = False,
    has_video_turbo_lora: bool = False,
    power_profile: str = "AC_TURBO",
    has_refs: bool = False,
) -> AdaptiveRouteDecision:
    """Choose the fastest, highest-fidelity installed engine path for this prompt and hardware state."""
    p = str(prompt or "").strip()
    m = str(mode or "image").strip().lower()
    prof = str(route_profile or "auto").strip().lower()
    is_vid = m in ("video", "i2v", "t2v", "animate", "cinema", "flf2v")
    is_edit = m in ("edit", "img2img") or (has_refs and not is_vid)

    has_human = bool(_HERO_HUMAN_RE.search(p))
    has_typo = bool(_HERO_TYPO_RE.search(p) or _QUOTED_TEXT_RE.search(p))
    is_anime = bool(_ANIME_CUES_RE.search(p) or str(style).lower() == "anime_cinema")
    word_count = len(p.split())
    # Detailed user prompts (>= 22 words) already encode staging; skip LLM expansion to save 1-3s!
    skip_director = word_count >= 22 and not (is_vid and word_count < 12)

    upscaler = "4x-UltraSharp.safetensors" if (has_neural_upscaler and (has_typo or is_anime)) else (
        "RealESRGAN_x4plus.safetensors" if has_neural_upscaler else "lanczos"
    )

    if is_vid:
        if requested_pack_id and requested_pack_id in installed_packs:
            chosen = requested_pack_id
            reason_code = "USER_LOCKED_VIDEO"
            reason_label = f"Locked video pack ({chosen})"
        elif (m in ("cinema", "flf2v") or prof == "cinema") and "ltx23_cinema_av" in installed_packs:
            chosen = "ltx23_cinema_av"
            reason_code = "CINEMA_AV_22B"
            reason_label = "LTX-2.3 22B Distilled Audio+Video (64 GB Cinema Lease)"
        elif "wan22_ti2v_turbo_q8" in installed_packs:
            chosen = "wan22_ti2v_turbo_q8"
            reason_code = "WAN22_Q8_TURBO_4STEP"
            reason_label = "Wan 2.2 TI2V-5B Q8_0 + 4-Step Turbo LoRA (KHR_coopmat)"
        elif "wan22_ti2v_fast" in installed_packs:
            chosen = "wan22_ti2v_fast"
            reason_code = "WAN22_FAST_TURBO" if has_video_turbo_lora else "WAN22_FAST_STD"
            reason_label = "Wan 2.2 TI2V-5B + 4-Step Turbo LoRA" if has_video_turbo_lora else "Wan 2.2 TI2V-5B Fast Video"
        elif "ltx23_cinema_av" in installed_packs:
            chosen = "ltx23_cinema_av"
            reason_code = "CINEMA_AV_22B"
            reason_label = "LTX-2.3 22B Distilled Audio+Video"
        elif "ltx2_cinema_av" in installed_packs:
            chosen = "ltx2_cinema_av"
            reason_code = "CINEMA_LTX2"
            reason_label = "LTX-2 19B Cinema Video"
        else:
            chosen = ""
            reason_code = "NO_VIDEO_PACK"
            reason_label = "No video pack installed"

        use_turbo_lora = bool(has_video_turbo_lora and chosen in ("wan22_ti2v_turbo_q8", "wan22_ti2v_fast"))
        return AdaptiveRouteDecision(
            pack_id=chosen,
            route_profile=prof,
            reason_code=reason_code,
            reason_label=reason_label,
            prefer_neural_upscale=False,
            recommended_upscaler=upscaler,
            use_video_turbo_lora=use_turbo_lora,
            recommended_steps=4 if use_turbo_lora else (8 if chosen == "ltx23_cinema_av" else None),
            recommended_cfg=1.0 if use_turbo_lora else (1.0 if chosen == "ltx23_cinema_av" else None),
            recommended_flow_shift=5.0 if use_turbo_lora else None,
            recommended_turbo_2stage=False,
            has_human_cues=has_human,
            has_typography_cues=has_typo,
            skip_llm_director=skip_director,
            director_focus="video",
        )

    if is_edit:
        if requested_pack_id and requested_pack_id in installed_packs:
            chosen = requested_pack_id
        elif prof == "hero" and "flux2_klein_9b_pro" in installed_packs and power_profile == "AC_TURBO":
            chosen = "flux2_klein_9b_pro"
        elif "flux2_klein_turbo" in installed_packs:
            chosen = "flux2_klein_turbo"
        elif "flux2_klein_lite" in installed_packs:
            chosen = "flux2_klein_lite"
        else:
            chosen = ""
        return AdaptiveRouteDecision(
            pack_id=chosen,
            route_profile=prof,
            reason_code="MULTI_REF_LOCKED_EDIT",
            reason_label="Pixel-Locked Multi-Ref Edit (Hot Vulkan Server)",
            prefer_neural_upscale=has_neural_upscaler,
            recommended_upscaler=upscaler,
            use_video_turbo_lora=False,
            recommended_steps=4,
            recommended_cfg=1.0,
            recommended_flow_shift=None,
            recommended_turbo_2stage=False,
            has_human_cues=has_human,
            has_typography_cues=has_typo,
            skip_llm_director=True,
            director_focus="edit",
        )

    # Text-to-Image Adaptive Routing
    if requested_pack_id and requested_pack_id in installed_packs:
        chosen = requested_pack_id
        reason_code = "USER_LOCKED_IMAGE"
        reason_label = f"Locked pack ({chosen})"
    elif prof == "hero" and "z_image_turbo_hero" in installed_packs:
        chosen = "z_image_turbo_hero"
        reason_code = "HERO_FORCED_6B"
        reason_label = "Z-Image-Turbo 6B Q8_0 (Hero Studio Precision)"
    elif prof == "turbo" and "flux2_klein_turbo" in installed_packs:
        chosen = "flux2_klein_turbo"
        reason_code = "TURBO_FORCED_4B"
        reason_label = "FLUX.2-klein-4B Q8_0 (Instant 4-Step Turbo)"
    elif (has_human or has_typo) and "z_image_turbo_hero" in installed_packs:
        chosen = "z_image_turbo_hero"
        reason_code = "ADAPTIVE_HERO_HUMAN_TYPO"
        reason_label = (
            "Adaptive -> Z-Image-Turbo 6B Q8_0 (Typography & Graphic Precision)"
            if has_typo
            else "Adaptive -> Z-Image-Turbo 6B Q8_0 (Human Anatomy & Realism)"
        )
    elif "flux2_klein_turbo" in installed_packs:
        chosen = "flux2_klein_turbo"
        reason_code = "ADAPTIVE_INSTANT_TURBO"
        reason_label = "Adaptive -> FLUX.2-klein-4B Q8_0 (Sub-4s Hot Vulkan Turbo)"
    elif "z_image_turbo_hero" in installed_packs:
        chosen = "z_image_turbo_hero"
        reason_code = "ZIMAGE_PRIMARY"
        reason_label = "Z-Image-Turbo 6B Q8_0"
    elif "flux2_klein_lite" in installed_packs:
        chosen = "flux2_klein_lite"
        reason_code = "FLUX2_LITE_FALLBACK"
        reason_label = "FLUX.2-klein-4B Lite"
    else:
        chosen = ""
        reason_code = "NO_IMAGE_PACK"
        reason_label = "No image pack installed"

    # For Z-Image-Turbo on AC_TURBO, native 768/1024 gives razor-sharp text & faces;
    # for FLUX.2-klein-4B Turbo, 2-stage 512 -> Neural ESRGAN 1024 is blazingly fast + super crisp!
    rec_2stage = bool(chosen == "flux2_klein_turbo" and prof != "hires")
    dir_focus = "typography" if has_typo else ("human_drama" if has_human else "general")
    return AdaptiveRouteDecision(
        pack_id=chosen,
        route_profile=prof,
        reason_code=reason_code,
        reason_label=reason_label,
        prefer_neural_upscale=has_neural_upscaler,
        recommended_upscaler=upscaler,
        use_video_turbo_lora=False,
        recommended_steps=None,
        recommended_cfg=None,
        recommended_flow_shift=None,
        recommended_turbo_2stage=rec_2stage,
        has_human_cues=has_human,
        has_typography_cues=has_typo,
        skip_llm_director=skip_director,
        director_focus=dir_focus,
    )


def build_director_system_prompt(*, mode: str, focus: str = "general", camera_hint: str = "") -> str:
    """Fast, disciplined visual director prompt eliminating hallucinated background text & hand tangles."""
    if mode == "edit":
        return (
            "Rewrite this image edit instruction into ONE crystal-clear visual edit directive (max 45 words) "
            "specifying exactly what changes and what stays pixel-locked. Output ONLY the directive, no quotes, no em-dashes."
        )
    if mode in ("video", "i2v", "t2v", "animate", "cinema", "flf2v"):
        return (
            "You are a concise cinema director for local neural video synthesis. "
            "Rewrite the user idea into ONE crisp visual motion prompt (max 55 words) with physically grounded subject motion, "
            f"lighting, and camera trajectory ({camera_hint or 'smooth cinematic tracking shot'}). "
            "Do NOT invent random signs or background text. Output ONLY the prompt text, no quotes, no preamble, no em-dashes."
        )
    extra = ""
    if focus == "human_drama":
        extra = (
            " For people, explicitly specify distinct authentic facial expressions matching the emotion, "
            "natural separated body language and clear hands (never tangled overlapping fingers), and candid 35mm documentary lighting."
        )
    elif focus == "typography":
        extra = (
            " Preserve any exact quoted words or brand names verbatim inside quotes with clean high-contrast typography and uncluttered layout."
        )
    else:
        extra = (
            " Do NOT add unsolicited signs, neon letters, Chinese/Japanese billboards, or random text unless the user explicitly asked for text."
        )
    return (
        "You are a fast precision cinematographer for a local neural image engine. "
        "Expand the user idea into ONE vivid visual generation prompt (max 55 words) covering subject, lighting, camera lens, and material texture. "
        f"Preserve every detail the user asked for.{extra} "
        "Output ONLY the final prompt text, no quotes, no preamble, no em-dashes."
    )
