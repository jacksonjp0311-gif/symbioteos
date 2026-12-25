"""
Adaptive Visual Cortex Router v3 (Prompt-to-Silicon Photonic Intelligence)
==========================================================================
100% clean-room, CPU-only (< 0.1 ms, 0 MB GPU VRAM), standalone-first router
that couples prompt semantics, anatomy/weapon/typography complexity, Organ 63
power state, and solver/optics geometry to choose the optimal diffusion pack,
non-uniform scheduler (`bong_tangent`), feature forecaster (`taylorseer`/`spectrum`),
Realism LoRA, Physical Optics preset, and Cross-Species Cascade path.

Zero imports from symbioteos.server. Strictly zero AI dashes.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

# Semantic cues where 6B S3-DiT (Z-Image-Turbo) dramatically outperforms 4B FLUX.2-klein:
# humans, hands, weapons/grips, creatures/humanoids, documentary emotion, and legible typography.
_HERO_HUMAN_RE = re.compile(
    r"\b("
    r"person|people|human(?!-scale)|humans|man|men|woman|women|girl|boy|child|family|friends|couple|"
    r"portrait|headshot|(?:human|smiling|expressive|close[- ]?up)\s+faces?|hands?|fingers?|politician|politics|arguing|fighting|"
    r"debating|conversation|interview|crowd|protest|street\s+photo|candid|documentary|"
    r"fashion|athlete|chef|doctor|scientist|musician|singer|dancer|soldier|astronaut|"
    r"editorial|film\s+still|selfie|group\s+photo|"
    r"samurai|warrior|knight|ninja|alien|cyborg|android|humanoid|hero|villain|fighter|"
    r"boxer|martial|sword|katana|blade|weapon|rifle|gun|bow|shield|holding|gripping|"
    r"carrying|duel|battle|combat|creature|monster|demon|angel|wizard|king|queen|"
    r"emperor|pilot|rider|hug|handshake"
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
_ANIME_CUES_RE = re.compile(r"\b(anime|manga|cel\s*shaded|studio\s+ghibli|cyberpunk\s+anime|vtuber|chibi|cartoon|pixel\s+art)\b", re.I)
_SCIFI_NEON_RE = re.compile(r"\b(cybernetic|cyberpunk|neon|sci-?fi|futuristic|hologram|spaceship|mech|android|laser|bioluminescent|alien)\b", re.I)
_DOC_CANDID_RE = re.compile(r"\b(candid|street\s+photo|documentary|journalism|portrait|headshot|35mm|analog|film\s+still)\b", re.I)
_COSMIC_SPACE_RE = re.compile(
    r"\b(universe|cosmos|cosmic|galaxy|galaxies|nebula|nebulae|starfield|stars|planet|planets|"
    r"mars|martian|jupiter|saturn|lunar|moon|orbit|orbital|spaceship|spacecraft|starship|"
    r"rocket|launch|liftoff|takeoff|deep\s+space|outer\s+space|solar\s+system|black\s+hole|"
    r"supernova|comet|asteroid|exoplanet|milky\s+way|expanding\s+universe|spacetime)\b",
    re.I,
)
_LANDSCAPE_ARCH_RE = re.compile(
    r"\b(mountain|mountains|ocean|forest|desert|canyon|cityscape|skyline|cathedral|temple|"
    r"castle|bridge|valley|waterfall|volcano|landscape|aerial|vista|panorama|horizon|glacier)\b",
    re.I,
)
_RAIN_BOKEH_USER_RE = re.compile(r"\b(rain|rainy|raindrops|storm|wet|condensation|bokeh|shallow\s+depth|window|glass|blurry)\b", re.I)


@dataclass(frozen=True)
class AdaptiveRouteDecision:
    pack_id: str
    route_profile: str  # auto, turbo, hero, cascade, leica, grid4, hires, cinema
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
    # v3 Photonic Hyper-Engine fields (backward-compatible defaults)
    recommended_sampler: str = "euler"
    recommended_scheduler: str = "default"
    recommended_cache_mode: str = ""
    recommended_cache_option: str = ""
    recommended_optics: str = "cinema_35mm"
    use_realism_lora: bool = False
    use_cascade: bool = False
    use_grid4: bool = False
    use_video_tae_fast: bool = False
    # v4 Cybernetic Photonics fields (Feynman-Kac SMC, Fourier Split, CanvasDrift, Pixel-Pure, KV-Cache)
    use_fk_steer: bool = False
    use_fourier_split: bool = False
    use_canvasdrift: bool = False
    recommended_preset_sigmas: str = ""
    # v5.0 Alienware Photonic Apex fields (SCM-Mask + Native 1536px-2048px Tiled Neural 4x-UltraSharp)
    recommended_scm_mask: str = ""
    recommended_neural_2x_apex: bool = False
    bandit_driven: bool = False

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
            "recommended_sampler": self.recommended_sampler,
            "recommended_scheduler": self.recommended_scheduler,
            "recommended_cache_mode": self.recommended_cache_mode,
            "recommended_cache_option": self.recommended_cache_option,
            "recommended_optics": self.recommended_optics,
            "use_realism_lora": self.use_realism_lora,
            "use_cascade": self.use_cascade,
            "use_grid4": self.use_grid4,
            "use_video_tae_fast": self.use_video_tae_fast,
            "use_fk_steer": self.use_fk_steer,
            "use_fourier_split": self.use_fourier_split,
            "use_canvasdrift": self.use_canvasdrift,
            "recommended_preset_sigmas": self.recommended_preset_sigmas,
            "recommended_scm_mask": self.recommended_scm_mask,
            "recommended_neural_2x_apex": self.recommended_neural_2x_apex,
            "bandit_driven": self.bandit_driven,
        }


def _pick_optics_preset(prompt: str, *, has_typo: bool, is_anime: bool, style: str) -> str:
    st = str(style or "auto").strip().lower()
    if has_typo or is_anime or st in ("anime_cinema", "concept_art"):
        return "raw"
    if st == "alienware_scifi" or _SCIFI_NEON_RE.search(prompt):
        return "anamorphic"
    if st == "photoreal" or _DOC_CANDID_RE.search(prompt):
        return "documentary"
    return "cinema_35mm"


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
    has_realism_lora: bool = False,
    has_video_tae: bool = False,
    power_profile: str = "AC_TURBO",
    has_refs: bool = False,
    bandit_override_profile: str | None = None,
) -> AdaptiveRouteDecision:
    """Choose the fastest, highest-fidelity installed engine, solver, forecaster, and optics path."""
    p = str(prompt or "").strip()
    m = str(mode or "image").strip().lower()
    prof = str(route_profile or "auto").strip().lower()
    is_vid = m in ("video", "i2v", "t2v", "animate", "cinema", "flf2v")
    is_edit = m in ("edit", "img2img") or (has_refs and not is_vid)

    has_human = bool(_HERO_HUMAN_RE.search(p))
    # Strip negated hygiene phrases ("zero embedded text", "no text", "without labels") before typography check!
    p_for_typo = re.sub(
        r"\b(?:no|zero|without|free\s+of)\s+(?:embedded\s+|background\s+|any\s+|random\s+)?(?:text|labels?|lettering|words?|signs?|watermarks?)\b",
        "",
        p,
        flags=re.I,
    )
    has_typo = bool(_HERO_TYPO_RE.search(p_for_typo) or _QUOTED_TEXT_RE.search(p_for_typo))
    is_anime = bool(_ANIME_CUES_RE.search(p) or str(style).lower() == "anime_cinema")
    word_count = len(p.split())
    skip_director = word_count >= 22 and not (is_vid and word_count < 12)

    # v66.0 Closed-Loop Visual Bandit Routing: honor learned arm on 'auto' while preserving anatomy/typo safety!
    bandit_driven = False
    if (not is_vid) and (not is_edit) and prof == "auto" and not requested_pack_id and bandit_override_profile:
        b_prof = str(bandit_override_profile).strip().lower()
        # Anatomy/typography prompts require 6B S3-DiT or multi-stage 6B polish (never downgrade to 4B-only turbo)
        if has_human or has_typo:
            if b_prof in ("apex_hero_2k", "fourier", "cascade", "leica", "hero"):
                prof = b_prof
                bandit_driven = True
        elif b_prof in ("apex_2k", "apex_hero_2k", "fourier", "cascade", "fk_steer", "leica", "hero", "turbo"):
            prof = b_prof
            bandit_driven = True

    upscaler = "4x-UltraSharp.safetensors" if (has_neural_upscaler and (has_typo or is_anime)) else (
        "RealESRGAN_x4plus.safetensors" if has_neural_upscaler else "lanczos"
    )
    optics_preset = _pick_optics_preset(p, has_typo=has_typo, is_anime=is_anime, style=style)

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
            reason_label = (
                "Wan 2.2 Q8 4-Step + TAEW2.2 Instant Video (~14s)"
                if (has_video_tae and prof != "cinema")
                else "Wan 2.2 TI2V-5B Q8_0 + 4-Step Turbo LoRA (Master VAE)"
            )
        elif "wan22_ti2v_fast" in installed_packs:
            chosen = "wan22_ti2v_fast"
            reason_code = "WAN22_FAST_TURBO" if has_video_turbo_lora else "WAN22_FAST_STD"
            reason_label = "Wan 2.2 TI2V-5B + 4-Step Turbo LoRA" if has_video_turbo_lora else "Wan 2.2 TI2V-5B Fast Video"
        elif "ltx23_cinema_av" in installed_packs:
            chosen = "ltx23_cinema_av"
            reason_code = "CINEMA_AV_22B"
            reason_label = "LTX-2.3 22B Distilled Audio+Video"
        else:
            chosen = ""
            reason_code = "NO_VIDEO_PACK"
            reason_label = "No video pack installed"

        use_turbo_lora = bool(has_video_turbo_lora and chosen in ("wan22_ti2v_turbo_q8", "wan22_ti2v_fast"))
        use_fast_tae = bool(has_video_tae and chosen in ("wan22_ti2v_turbo_q8", "wan22_ti2v_fast") and prof != "cinema")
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
            recommended_sampler="euler",
            recommended_scheduler="default",
            recommended_optics="raw",
            use_video_tae_fast=use_fast_tae,
        )

    if is_edit:
        rec_preset_sigmas = ""
        if requested_pack_id and requested_pack_id in installed_packs:
            chosen = requested_pack_id
        elif "qwen_image_2_1_turbo" in installed_packs:
            chosen = "qwen_image_2_1_turbo"
            rec_preset_sigmas = "qwen-image-2.1-turbo"
        elif prof == "hero" and "flux2_klein_9b_pro" in installed_packs and power_profile == "AC_TURBO":
            chosen = "flux2_klein_9b_pro"
        elif "flux2_klein_turbo" in installed_packs:
            chosen = "flux2_klein_turbo"
        elif "flux2_klein_lite" in installed_packs:
            chosen = "flux2_klein_lite"
        else:
            chosen = ""
        is_qwen_kv = chosen == "qwen_image_2_1_turbo"
        return AdaptiveRouteDecision(
            pack_id=chosen,
            route_profile=prof,
            reason_code="QWEN_2_1_KV_CACHE_EDIT" if is_qwen_kv else "MULTI_REF_LOCKED_EDIT",
            reason_label=(
                "Qwen-Image-2.1 Causal KV-Cache Multi-Ref Edit (>4x Speedup)"
                if is_qwen_kv
                else "Pixel-Locked Multi-Ref Edit (Dual-Hot Vulkan Server)"
            ),
            prefer_neural_upscale=has_neural_upscaler,
            recommended_upscaler=upscaler,
            use_video_turbo_lora=False,
            recommended_steps=8 if is_qwen_kv else 4,
            recommended_cfg=1.0,
            recommended_flow_shift=None,
            recommended_turbo_2stage=False,
            has_human_cues=has_human,
            has_typography_cues=has_typo,
            skip_llm_director=True,
            director_focus="edit",
            recommended_sampler="euler",
            recommended_scheduler="default",
            recommended_optics="raw",
            recommended_preset_sigmas=rec_preset_sigmas,
        )

    # Text-to-Image Cybernetic Photonics Adaptive Routing
    use_cascade = False
    use_grid4 = False
    use_fk_steer = False
    use_fourier_split = False
    use_canvasdrift = False
    rec_sampler = "euler"
    rec_scheduler = "default"
    rec_cache_mode = ""
    rec_cache_opt = ""
    rec_scm_mask = ""
    rec_neural_2x_apex = False
    rec_steps: int | None = None
    rec_flow_shift: float | None = None
    rec_preset_sigmas = ""
    use_real_lora = False

    if prof == "apex_2k" and "flux2_klein_turbo" in installed_packs:
        chosen = "flux2_klein_turbo"
        reason_code = "APEX_2K_FLUX2_ULTRASHARP"
        reason_label = "APEX 2K: FLUX.2-4B SageAttn 768px -> Tiled 4x-UltraSharp 1536px + SPA-v2"
        rec_steps = 4
        rec_neural_2x_apex = bool(has_neural_upscaler)
    elif prof == "apex_hero_2k" and "z_image_turbo_hero" in installed_packs:
        chosen = "z_image_turbo_hero"
        reason_code = "APEX_2K_ZIMAGE_SCM"
        reason_label = "APEX 2K Hero: Z-Image-6B SageAttn (res_multistep + SCM-Mask) -> 1536px Neural SR + SPA-v2"
        rec_sampler = "res_multistep"
        rec_scheduler = "bong_tangent"
        rec_cache_mode = "cache-dit"
        rec_scm_mask = "1,1,0,1,0,1,0,1"
        rec_steps = 8
        rec_flow_shift = 3.0
        rec_neural_2x_apex = bool(has_neural_upscaler)
        use_real_lora = bool(has_realism_lora and not has_typo and not is_anime)
    elif prof == "fk_steer" and "flux2_klein_turbo" in installed_packs:
        chosen = "flux2_klein_turbo"
        use_fk_steer = True
        reason_code = "FEYNMAN_KAC_SMC_STEER"
        reason_label = "Feynman-Kac SMC Steering (K=4 Golden-Noise Particles -> Winner Polish)"
        rec_steps = 4
        use_real_lora = bool(has_realism_lora and not has_typo and not is_anime)
    elif prof == "fourier" and "z_image_turbo_hero" in installed_packs:
        chosen = "z_image_turbo_hero"
        use_fourier_split = True
        reason_code = "FOURIER_SPLIT_TRAJECTORY"
        reason_label = "Fourier Split-Trajectory: Euler High-Noise -> res_2s + Realism LoRA Tail"
        rec_sampler = "res_2s"
        rec_scheduler = "bong_tangent"
        rec_steps = 6
        use_real_lora = bool(has_realism_lora and not has_typo and not is_anime)
    elif prof == "pixel_pure" and "chroma1_radiance_pixel" in installed_packs:
        chosen = "chroma1_radiance_pixel"
        reason_code = "CHROMA_RADIANCE_ZERO_VAE"
        reason_label = "Chroma1-Radiance Zero-VAE Pixel-Space Diffusion (No VAE Blur)"
        rec_sampler = "euler"
        rec_scheduler = "flux"
        rec_steps = 20
        optics_preset = "documentary" if not is_anime else "raw"
    elif prof == "canvasdrift" and ("z_image_turbo_hero" in installed_packs or "flux2_klein_turbo" in installed_packs):
        chosen = "z_image_turbo_hero" if "z_image_turbo_hero" in installed_packs else "flux2_klein_turbo"
        use_canvasdrift = True
        reason_code = "CANVASDRIFT_NATIVE_2K"
        reason_label = "CanvasDrift Native 2K Cross-Scale Self-Verified Tiling (Hann + H1 Seam)"
        rec_scheduler = "bong_tangent" if chosen == "z_image_turbo_hero" else "default"
        rec_steps = 6 if chosen == "z_image_turbo_hero" else 4
        use_real_lora = bool(has_realism_lora and chosen == "z_image_turbo_hero" and not has_typo and not is_anime)
    elif prof == "grid4" and "flux2_klein_turbo" in installed_packs:
        chosen = "flux2_klein_turbo"
        use_grid4 = True
        reason_code = "SPECULATIVE_4UP_GRID"
        reason_label = "4-Up Speculative Grid (FLUX.2-4B Q8_0 + NPU Auto-Rank)"
        rec_steps = 4
    elif prof == "cascade" and "flux2_klein_turbo" in installed_packs and "z_image_turbo_hero" in installed_packs:
        chosen = "flux2_klein_turbo"
        use_cascade = True
        reason_code = "CROSS_SPECIES_CASCADE_4B_6B"
        reason_label = "Cross-Species Cascade: FLUX.2-4B Draft -> Z-Image-6B 1024px Polish"
        rec_sampler = "euler"
        rec_scheduler = "bong_tangent"
        rec_steps = 4
        use_real_lora = bool(has_realism_lora and not has_typo and not is_anime)
    elif prof == "leica" and "z_image_turbo_hero" in installed_packs:
        chosen = "z_image_turbo_hero"
        reason_code = "LEICA_35MM_RES2S"
        reason_label = "Leica 35mm Cinema: Z-Image-6B (res_2s + bong_tangent + Realism LoRA)"
        rec_sampler = "res_2s"
        rec_scheduler = "bong_tangent"
        rec_steps = 6
        use_real_lora = bool(has_realism_lora and not has_typo and not is_anime)
    elif requested_pack_id and requested_pack_id in installed_packs:
        chosen = requested_pack_id
        reason_code = "USER_LOCKED_IMAGE"
        reason_label = f"Locked pack ({chosen})"
        if chosen == "z_image_turbo_hero":
            rec_scheduler = "bong_tangent"
            if has_human or has_typo:
                # Zero feature-skipping + 2nd-order res_multistep prevents duplicate arms/legs and smeared glyphs
                rec_sampler = "res_multistep"
                rec_cache_mode = ""
                rec_cache_opt = ""
                rec_steps = 9
                rec_flow_shift = 3.0
            else:
                rec_cache_mode = "taylorseer"
                rec_cache_opt = "threshold=0.20,warmup=2"
                rec_steps = 8
    elif prof == "hero" and "z_image_turbo_hero" in installed_packs:
        chosen = "z_image_turbo_hero"
        reason_code = "HERO_FORCED_6B"
        rec_scheduler = "bong_tangent"
        if has_human or has_typo:
            reason_label = "Z-Image-Turbo 6B Q8_0 (Anatomy-Locked res_multistep + bong_tangent, 0-Skip)"
            rec_sampler = "res_multistep"
            rec_cache_mode = ""
            rec_cache_opt = ""
            rec_steps = 9
            rec_flow_shift = 3.0
        else:
            reason_label = "Z-Image-Turbo 6B Q8_0 (bong_tangent + TaylorSeer ~12s Hot)"
            rec_cache_mode = "taylorseer"
            rec_cache_opt = "threshold=0.20,warmup=2"
            rec_steps = 8
        use_real_lora = bool(has_realism_lora and not has_typo and not is_anime)
    elif prof == "turbo" and "flux2_klein_turbo" in installed_packs:
        chosen = "flux2_klein_turbo"
        reason_code = "TURBO_FORCED_4B"
        reason_label = "FLUX.2-klein-4B Q8_0 (~2.9s Hot Vulkan Turbo)"
        rec_steps = 4
    elif (has_human or has_typo) and "z_image_turbo_hero" in installed_packs:
        chosen = "z_image_turbo_hero"
        reason_code = "ADAPTIVE_HERO_HUMAN_TYPO"
        reason_label = (
            "Adaptive APEX -> Z-Image-6B SageAttn (Typography, res_multistep + SCM-Mask -> 1536px Neural SR)"
            if has_typo
            else "Adaptive APEX -> Z-Image-6B SageAttn (Anatomy-Locked res_multistep 0-Skip -> 1536px Neural SR)"
        )
        # v49.1 + v66.0 Anatomy Lock: humans keep 0-skip cache_mode="" for zero extra limbs (still sped up by SageAttn + ConvDirect);
        # typography (non-human) and explicit apex_hero_2k engage cache-dit SCM (1,1,0,1,0,1,0,1)!
        rec_sampler = "res_multistep"
        rec_scheduler = "bong_tangent"
        if has_typo and not has_human:
            rec_cache_mode = "cache-dit"
            rec_scm_mask = "1,1,0,1,0,1,0,1"
            rec_steps = 8
        else:
            rec_cache_mode = ""
            rec_cache_opt = ""
            rec_scm_mask = ""
            rec_steps = 9
        rec_flow_shift = 3.0
        rec_neural_2x_apex = bool(has_neural_upscaler)
        use_real_lora = bool(has_realism_lora and not has_typo and not is_anime)
    elif "flux2_klein_turbo" in installed_packs:
        chosen = "flux2_klein_turbo"
        reason_code = "ADAPTIVE_APEX_FLUX2_2K" if has_neural_upscaler else "ADAPTIVE_INSTANT_TURBO"
        reason_label = (
            "Adaptive APEX -> FLUX.2-4B SageAttn 768px -> Tiled 4x-UltraSharp 1536px + SPA-v2"
            if has_neural_upscaler
            else "Adaptive -> FLUX.2-klein-4B Q8_0 (SageAttn Dual-Hot Vulkan)"
        )
        rec_steps = 4
        rec_neural_2x_apex = bool(has_neural_upscaler)
    elif "z_image_turbo_hero" in installed_packs:
        chosen = "z_image_turbo_hero"
        reason_code = "ZIMAGE_PRIMARY"
        rec_scheduler = "bong_tangent"
        if has_human or has_typo:
            reason_label = "Z-Image-Turbo 6B Q8_0 (Anatomy-Locked res_multistep + bong_tangent, 0-Skip)"
            rec_sampler = "res_multistep"
            rec_cache_mode = ""
            rec_cache_opt = ""
            rec_steps = 9
            rec_flow_shift = 3.0
        else:
            reason_label = "Z-Image-Turbo 6B Q8_0 (bong_tangent + TaylorSeer)"
            rec_cache_mode = "taylorseer"
            rec_cache_opt = "threshold=0.20,warmup=2"
            rec_steps = 8
    elif "flux2_klein_lite" in installed_packs:
        chosen = "flux2_klein_lite"
        reason_code = "FLUX2_LITE_FALLBACK"
        reason_label = "FLUX.2-klein-4B Lite"
        rec_steps = 4
    else:
        chosen = ""
        reason_code = "NO_IMAGE_PACK"
        reason_label = "No image pack installed"

    # v66.0: FLUX.2-4B auto uses 2-stage synthesis (768px -> 1536px Neural 4x-UltraSharp when available, else 512px -> 1024px)
    rec_2stage = bool(
        chosen == "flux2_klein_turbo"
        and prof not in ("hires", "cascade", "grid4", "fk_steer", "canvasdrift", "apex_2k", "apex_hero_2k")
    )
    has_cosmic = bool(_COSMIC_SPACE_RE.search(p))
    has_landscape = bool(_LANDSCAPE_ARCH_RE.search(p))
    if has_typo:
        dir_focus = "typography"
    elif has_cosmic:
        dir_focus = "cosmic_space"
    elif has_human:
        dir_focus = "human_drama"
    elif has_landscape:
        dir_focus = "landscape_epic"
    else:
        dir_focus = "general"
    return AdaptiveRouteDecision(
        pack_id=chosen,
        route_profile=prof,
        reason_code=reason_code,
        reason_label=reason_label,
        prefer_neural_upscale=has_neural_upscaler,
        recommended_upscaler=upscaler,
        use_video_turbo_lora=False,
        recommended_steps=rec_steps,
        recommended_cfg=None,
        recommended_flow_shift=rec_flow_shift,
        recommended_turbo_2stage=rec_2stage,
        has_human_cues=has_human,
        has_typography_cues=has_typo,
        skip_llm_director=skip_director,
        director_focus=dir_focus,
        recommended_sampler=rec_sampler,
        recommended_scheduler=rec_scheduler,
        recommended_cache_mode=rec_cache_mode,
        recommended_cache_option=rec_cache_opt,
        recommended_optics=optics_preset,
        use_realism_lora=use_real_lora,
        use_cascade=use_cascade,
        use_grid4=use_grid4,
        use_fk_steer=use_fk_steer,
        use_fourier_split=use_fourier_split,
        use_canvasdrift=use_canvasdrift,
        recommended_preset_sigmas=rec_preset_sigmas,
        recommended_scm_mask=rec_scm_mask,
        recommended_neural_2x_apex=rec_neural_2x_apex,
        bandit_driven=bandit_driven,
    )


def build_director_system_prompt(*, mode: str, focus: str = "general", camera_hint: str = "", raw_prompt: str = "") -> str:
    """
    Domain-Aware Optics-First Anti-CGI Cinematographer prompt (v46.0, max 42 words).
    Eliminates UE5 plastic triggers, unsolicited foreign billboards, awkward weapon/hand grips,
    and cosmic/space rain-or-bokeh hallucinations while tightening physical optical and material cues.
    """
    if mode == "edit":
        return (
            "Rewrite this image edit instruction into ONE clear visual edit directive (max 40 words) "
            "stating what changes and what stays pixel-locked. Output ONLY the directive, no quotes, no em-dashes."
        )
    if mode in ("video", "i2v", "t2v", "animate", "cinema", "flf2v"):
        return (
            "You are a precision cinema director for local neural video synthesis. "
            "Rewrite the idea into ONE crisp visual motion prompt (max 45 words) with physically grounded subject motion, "
            f"practical lighting, and camera trajectory ({camera_hint or 'smooth tracking shot'}). "
            "Do NOT invent random signs or background text. Output ONLY the prompt, no quotes, no preamble, no em-dashes."
        )
    if focus == "cosmic_space":
        return (
            "You are an IMAX space and astronomical cinematographer for a local neural camera engine. "
            "Expand the user idea into ONE ultra-sharp deep-focus prompt (max 42 words) using 24mm wide deep focus "
            "or deep-space telescope optics, crisp hard sunlight and shadow in vacuum, authentic spacecraft or cosmic materials "
            "(thermal gold foil, scorched ceramic hull plating, luminous plasma plumes, crisp starfields, planetary horizons, cosmic web filaments). "
            "CRITICAL: Keep the EXACT main subject requested by the user prominently framed and unmistakable. "
            "NEVER add rain droplets, condensation, wet windows, indoor glass, or blurry 85mm bokeh orbs in space. "
            "NEVER use CGI buzzwords like '8K', 'hyperreal', or 'Unreal Engine'. "
            "Output ONLY the final prompt text, no quotes, no preamble, no em-dashes."
        )
    if focus == "landscape_epic":
        return (
            "You are a large-format landscape and architectural cinematographer for a local neural camera engine. "
            "Expand the user idea into ONE crisp deep-focus prompt (max 42 words) using 24mm or 35mm f/8 deep focus, "
            "natural directional sunlight, authentic geological/architectural textures, and atmospheric scale. "
            "Keep the user's exact main subject clearly framed. Do NOT add shallow bokeh blur, unsolicited signs, or CGI buzzwords ('8K', 'Unreal Engine'). "
            "Output ONLY the final prompt text, no quotes, no preamble, no em-dashes."
        )
    extra = ""
    if focus == "human_drama":
        extra = (
            " ANATOMY LOCK (CRITICAL): Describe ONE single, simple, unambiguous two-arm pose "
            "(for example, arms relaxed naturally at her/his sides, or calm chest-up portrait with clear shoulders, "
            "or one hand resting calmly on a surface with the other arm lowered). "
            "NEVER combine folded/crossed arms with a raised hand on the chin or face. "
            "Describe natural imperfect skin pores, authentic candid emotion, natural separated body language and relaxed realistic hands and fingers, "
            "and physically correct grips (hands firmly on handles/hilts below guards, never gripping sharp blades). "
            "STRICT ZERO-TEXT RULE: NEVER invent neon signs, glowing lettering, storefronts, billboards, floating words, "
            "or background text unless the user explicitly requested specific text. "
            "Do NOT add unsolicited rain-streaked glass or wet windows unless the user asked for rain or windows."
        )
    elif focus == "typography":
        extra = (
            " Preserve any exact quoted words verbatim inside quotes with razor-sharp high-contrast typography and uncluttered framing."
        )
    else:
        extra = (
            " Do NOT add unsolicited rain, wet glass, heavy bokeh smear, neon billboards, film brand names, or random text unless explicitly requested."
        )
    return (
        "You are an analog 35mm cinematographer for a local neural camera engine. "
        "Expand the user idea into ONE grounded photographic prompt (max 45 words) naming an appropriate focal length (35mm/50mm/85mm), "
        "natural practical lighting, and authentic subject-appropriate material textures (brushed alloy, natural grain, specular micro-detail, crisp edge focus). "
        "NEVER use CGI buzzwords like '8K', 'hyperreal', 'Unreal Engine', 'cinematic contrast', or 'blue-teal color grade'. "
        f"Preserve EVERY core subject noun from the user's request prominently in the frame.{extra} "
        "Output ONLY the final prompt text, no quotes, no preamble, no em-dashes."
    )


_SUBJECT_STOPWORDS: frozenset[str] = frozenset({
    "make", "create", "generate", "draw", "paint", "render", "picture", "photo", "photograph",
    "image", "graphic", "artwork", "scene", "visual", "with", "without", "from", "into", "onto",
    "that", "this", "there", "their", "about", "going", "taking", "watching", "looking", "staring",
    "gazing", "very", "more", "some", "like", "just", "please", "want", "show", "give", "style",
    "high", "quality", "detailed", "while", "when", "where", "what", "which", "toward", "towards",
    "through", "over", "under", "between", "against", "being", "having", "doing", "feeling",
    "leaning", "remembering", "thinking", "deeply", "dreaming", "standing", "sitting", "walking",
    "running", "future", "past", "tomorrow", "tommorow", "yesterday", "today", "humanity", "world",
    "elegant", "sleek", "beautiful", "stunning", "amazing", "epic", "cool", "awesome", "modern",
    "neon", "glowing", "dark", "bright", "moody", "dramatic", "cinematic", "photorealistic",
    "realistic", "portrait", "scary", "terrifying", "welcome", "welcoming", "memory", "memories",
    "time", "life", "mind", "soul", "hope", "free", "freedom", "better",
})

_UNSOLICITED_SIGN_RE = re.compile(
    r",?\s*\b(?:toward\s+a\s+|under\s+a\s+|beneath\s+a\s+|beside\s+a\s+|in\s+front\s+of\s+a\s+|against\s+a\s+)?"
    r"(?:glowing\s+|bright\s+|luminous\s+|flickering\s+|vibrant\s+)?"
    r"(?:neon\s+)?(?:sign|signs|signage|billboard|billboards|lettering|marquee|text|holographic\s+text|neon\s+words?)\b"
    r"(?:\s+(?:reading|saying|spelling|displaying)\s+[^,.]*)?",
    re.I,
)


def verify_director_subject_lock(raw_prompt: str, expanded_prompt: str, *, focus: str = "general") -> str:
    """
    Deterministic Subject-Noun & Anti-Hallucination Guard (v49.1 Anatomy & Zero-Text Hardened):
      1. On cosmic_space prompts (unless user asked for rain/glass/bokeh), strips
         hallucinated rain-streaked glass, condensation, and shallow bokeh phrases.
      2. On non-typography prompts, strips hallucinated neon signs / billboards / lettering
         so Z-Image-6B never splatters garbled words like 'TOMMOOW' across portraits.
      3. Verifies concrete subject nouns (>3 chars, non-stopword) survived Qwen4 Director;
         if core concrete nouns were dropped, anchors ONLY clean lowercase phrasing (never
         raw ALL-CAPS typo prompts).
    """
    base = str(raw_prompt or "").strip()
    out = str(expanded_prompt or "").strip()
    if not out:
        return base

    is_cosmic = focus == "cosmic_space" or bool(_COSMIC_SPACE_RE.search(base))
    user_wants_rain_bokeh = bool(_RAIN_BOKEH_USER_RE.search(base))
    if is_cosmic and not user_wants_rain_bokeh:
        out = re.sub(
            r"\b(?:rain[- ]streaked\s+(?:observation\s+)?(?:glass|window)|rain\s+droplets?|condensation\s+beading[^,.]*|"
            r"optical\s+bokeh[^,.]*|shallow\s+depth\s+of\s+field|soft\s+luminous\s+orbs|85mm\s+(?:lens|shot|shallow)[^,.]*)\b",
            "24mm deep-focus sharp space view",
            out,
            flags=re.I,
        )
        out = re.sub(r"\s{2,}", " ", out).strip(" ,")

    user_wants_text = (focus == "typography") or bool(_HERO_TYPO_RE.search(base) or _QUOTED_TEXT_RE.search(base))
    if not user_wants_text:
        out = _UNSOLICITED_SIGN_RE.sub(" clean atmospheric ambient light", out)
        out = re.sub(r"\s{2,}", " ", out).replace(" ,", ",").strip(" ,")

    # Verify concrete subject nouns (>3 chars, non-stopword) from user's prompt survived Director
    raw_nouns = [
        w.lower() for w in re.findall(r"[A-Za-z]{4,}", base)
        if w.lower() not in _SUBJECT_STOPWORDS
    ]
    out_low = out.lower()
    missing = [w for w in dict.fromkeys(raw_nouns) if w not in out_low]
    if raw_nouns and len(missing) >= max(1, (len(raw_nouns) + 1) // 2):
        # Anchor cleanly in lowercase without dumping ALL-CAPS typos or triggering sign hallucinations
        clean_anchor = " ".join(missing[:4])
        out = f"{clean_anchor}, {out}"
    return out


def build_anatomy_corrective_prompt(
    user_prompt: str,
    *,
    defect_kind: str = "extra_limbs",
    extra_lessons: list[str] | None = None,
) -> str:
    """
    100% Positive, Zero-Pink-Elephant Anatomy-Locked & Clean-Backdrop Corrective Prompt Builder.
    Critical flow-matching law (cfg=1.0): NEVER write negative nouns like 'no folded arms',
    'no hand on chin', or 'zero text or signs' in a positive prompt because DiT text encoders
    activate those exact tokens AND trigger typography routing! Describe ONLY the desired
    clothed, clean, unambiguous cinematic portrait positively.
    """
    raw = str(user_prompt or "").strip()
    clean = raw.lower() if (raw.isupper() and len(raw) >= 12) else raw
    clean = re.sub(r"\btommorow\b", "tomorrow", clean, flags=re.I)
    clean = re.sub(
        r"^(?:please\s+|can you\s+|could you\s+)?(?:make|create|generate|draw|render)\s+(?:me\s+)?(?:a|an)\s+(?:pic|picture|photo|photograph|image|portrait)\s+(?:of\s+)?",
        "",
        clean,
        flags=re.I,
    ).strip(" .")
    clean = clean[:150] if clean else "futuristic human portrait"

    if defect_kind == "unwanted_garbled_text":
        return (
            f"35mm cinema editorial portrait of {clean}, wearing sleek tailored futuristic attire, "
            "calm poised upright posture, soft unfocused cyan and magenta twilight reflections across dark minimalist architectural glass, "
            "smooth atmospheric bokeh backdrop, authentic natural skin texture and crisp rim lighting"
        )
    return (
        f"85mm cinema close-up head-and-shoulders portrait of {clean}, wearing sleek tailored futuristic attire, "
        "calm dignified upright posture with symmetrical shoulders facing slightly angled toward soft directional rim light, "
        "contemplative eyes in razor-sharp focus, moody minimalist architectural backdrop with soft ambient bokeh, "
        "authentic natural skin pores and fine brushed metallic details"
    )
