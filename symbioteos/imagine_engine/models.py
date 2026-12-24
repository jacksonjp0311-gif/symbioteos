"""Curated SHA-256-pinned model packs, binary manifests, and zero-pickle local registry."""
from __future__ import annotations

import dataclasses
import os
import shutil
import threading
import time
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Callable

from .security import (
    ALLOWED_WEIGHT_EXTS,
    FORBIDDEN_PICKLE_EXTS,
    safe_resolve_under,
    sha256_file,
    validate_safe_weight_path,
)


@dataclasses.dataclass(frozen=True)
class WeightFileSpec:
    role: str  # diffusion, llm, t5xxl, vae, audio_vae, connectors, upscale
    filename: str
    url: str
    sha256: str
    size_mb: float


@dataclasses.dataclass(frozen=True)
class ModelPackSpec:
    pack_id: str
    title: str
    tagline: str
    kind: str  # image_edit, video_fast, video_cinema_av, upscale_npu
    lease_tier: str  # TIER_A_HOT, TIER_A_LOCK, TIER_B_CINEMA, NPU_PARALLEL
    supports_resident_server: bool
    supports_t2i: bool
    supports_edit: bool
    supports_i2v: bool
    supports_t2v: bool
    supports_native_audio: bool
    vram_est_gb: float
    default_steps: int
    default_cfg: float
    default_width: int
    default_height: int
    default_frames: int
    default_fps: int
    default_sampler: str
    vae_format: str
    files: tuple[WeightFileSpec, ...]

    @property
    def total_disk_mb(self) -> float:
        return round(sum(f.size_mb for f in self.files), 1)


# Official SHA-256-pinned native Windows compute binaries (verified 2026-12-23)
BINARY_MANIFEST: dict[str, dict[str, Any]] = {
    "sd_vulkan": {
        "title": "stable-diffusion.cpp Vulkan x64 (master-1299-3972554)",
        "url": "https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1299-3972554/sd-master-3972554-bin-win-vulkan-x64.zip",
        "sha256": "82b5a1cecd91ac2e4fb07f0ec2644d1d394ee8d45d6f5261e8bb93e771c29988",
        "size_mb": 31.4,
        "subdir": "vulkan_1299",
        "binaries": ("sd-server.exe", "sd-cli.exe"),
    },
    "sd_rocm_101": {
        "title": "stable-diffusion.cpp Windows ROCm 10.1 HIP (master-1299-3972554, requires AMD ROCm 10.1 SDK)",
        "url": "https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1299-3972554/sd-master-3972554-bin-win-rocm-10.1.0-x64.zip",
        "sha256": "f676f3eb60e7fa78aef12083dc490587232f47b5df2c9d941e0a439e95d7d49c",
        "size_mb": 283.1,
        "subdir": "rocm_1299",
        "binaries": ("sd-server.exe", "sd-cli.exe"),
    },
    "ffmpeg_win64": {
        "title": "FFmpeg 8.1 Portable Win64 GPL",
        "url": "https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/download/latest/ffmpeg-n8.1-latest-win64-gpl-8.1.zip",
        "sha256": "88098baedb067818b36f73490d9489b9c6dd6f532b28e3087b08127f87d8488b",
        "size_mb": 187.9,
        "binaries": ("ffmpeg.exe", "ffprobe.exe"),
    },
}


# Curated zero-pickle (.gguf / .safetensors ONLY) model packs with verified Hugging Face LFS SHA-256 digests
MODEL_PACKS: dict[str, ModelPackSpec] = {
    "flux2_klein_turbo": ModelPackSpec(
        pack_id="flux2_klein_turbo",
        title="FLUX.2-klein-4B Turbo (Q8_0)",
        tagline="2 to 4 second hot-resident 4-step T2I + native multi-reference image editing alongside Qwen4.",
        kind="image_edit",
        lease_tier="TIER_A_HOT",
        supports_resident_server=True,
        supports_t2i=True,
        supports_edit=True,
        supports_i2v=False,
        supports_t2v=False,
        supports_native_audio=False,
        vram_est_gb=7.6,
        default_steps=4,
        default_cfg=1.0,
        default_width=1024,
        default_height=1024,
        default_frames=1,
        default_fps=24,
        default_sampler="euler",
        vae_format="flux2",
        files=(
            WeightFileSpec(
                role="diffusion",
                filename="flux-2-klein-4b-Q8_0.gguf",
                url="https://huggingface.co/leejet/FLUX.2-klein-4B-GGUF/resolve/main/flux-2-klein-4b-Q8_0.gguf",
                sha256="0bba6951258ec8f92d51114a8fa13e66828297bfff58a738f52729b3ef66fa28",
                size_mb=4101.4,
            ),
            WeightFileSpec(
                role="llm",
                filename="Qwen3-4B-Q4_K_M.gguf",
                url="https://huggingface.co/unsloth/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf",
                sha256="f6f851777709861056efcdad3af01da38b31223a3ba26e61a4f8bf3a2195813a",
                size_mb=2381.6,
            ),
            WeightFileSpec(
                role="vae",
                filename="flux2-vae.safetensors",
                url="https://huggingface.co/Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors",
                sha256="d64f3a68e1cc4f9f4e29b6e0da38a0204fe9a49f2d4053f0ec1fa1ca02f9c4b5",
                size_mb=320.6,
            ),
        ),
    ),
    "z_image_turbo_hero": ModelPackSpec(
        pack_id="z_image_turbo_hero",
        title="Z-Image-Turbo 6B Hero (Q8_0)",
        tagline="Flagship 6B S3-DiT (8-step, reuses Qwen3-4B) for photorealistic humans, accurate hands, and crisp typography.",
        kind="image_hero",
        lease_tier="TIER_A_HOT",
        supports_resident_server=True,
        supports_t2i=True,
        supports_edit=False,
        supports_i2v=False,
        supports_t2v=False,
        supports_native_audio=False,
        vram_est_gb=10.2,
        default_steps=8,
        default_cfg=1.0,
        default_width=1024,
        default_height=1024,
        default_frames=1,
        default_fps=24,
        default_sampler="euler",
        vae_format="flux",
        files=(
            WeightFileSpec(
                role="diffusion",
                filename="z_image_turbo-Q8_0.gguf",
                url="https://huggingface.co/leejet/Z-Image-Turbo-GGUF/resolve/main/z_image_turbo-Q8_0.gguf",
                sha256="df1c5baa86d1398c979495a6072dbcee79444fdb884a2445582ba0769c44e9a1",
                size_mb=6272.7,
            ),
            WeightFileSpec(
                role="llm",
                filename="Qwen3-4B-Q4_K_M.gguf",
                url="https://huggingface.co/unsloth/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf",
                sha256="f6f851777709861056efcdad3af01da38b31223a3ba26e61a4f8bf3a2195813a",
                size_mb=2381.6,
            ),
            WeightFileSpec(
                role="vae",
                filename="ae.safetensors",
                url="https://huggingface.co/Comfy-Org/z_image_turbo/resolve/main/split_files/vae/ae.safetensors",
                sha256="afc8e28272cd15db3919bacdb6918ce9c1ed22e96cb12c4d5ed0fba823529e38",
                size_mb=319.8,
            ),
        ),
    ),
    "neural_upscalers_vulkan": ModelPackSpec(
        pack_id="neural_upscalers_vulkan",
        title="Neural Super-Res (Real-ESRGAN x4+ & 4x-UltraSharp)",
        tagline="Zero-pickle .safetensors Vulkan neural 2x/4x detail synthesis + native Hires upscalers (127 MB total).",
        kind="upscale_neural",
        lease_tier="TIER_A_HOT",
        supports_resident_server=False,
        supports_t2i=False,
        supports_edit=False,
        supports_i2v=False,
        supports_t2v=False,
        supports_native_audio=False,
        vram_est_gb=0.9,
        default_steps=1,
        default_cfg=1.0,
        default_width=2048,
        default_height=2048,
        default_frames=1,
        default_fps=24,
        default_sampler="euler",
        vae_format="auto",
        files=(
            WeightFileSpec(
                role="upscale_photo",
                filename="upscalers/RealESRGAN_x4plus.safetensors",
                url="https://huggingface.co/easygoing0114/AI_upscalers/resolve/main/RealESRGAN_x4plus.safetensors",
                sha256="37f9a931c215f040aa6d50f711f2cb115f713c46df1d0d6469a8bd7bfe9a60bb",
                size_mb=63.8,
            ),
            WeightFileSpec(
                role="upscale_sharp",
                filename="upscalers/4x-UltraSharp.safetensors",
                url="https://huggingface.co/easygoing0114/AI_upscalers/resolve/main/4x-UltraSharp.safetensors",
                sha256="36a340b5509b699d2c06cb445ddc1d3d39199ac734d889ed6d7915f60e05bcbc",
                size_mb=63.8,
            ),
        ),
    ),
    "wan22_ti2v_turbo_q8": ModelPackSpec(
        pack_id="wan22_ti2v_turbo_q8",
        title="Wan 2.2 TI2V-5B Turbo Video (Q8_0 + 4-Step LoRA)",
        tagline="Ultra-fast 4-step distilled Q8_0 KHR_coopmat I2V/T2V video while Qwen4 stays warm in VRAM.",
        kind="video_fast",
        lease_tier="TIER_A_LOCK",
        supports_resident_server=False,
        supports_t2i=False,
        supports_edit=False,
        supports_i2v=True,
        supports_t2v=True,
        supports_native_audio=False,
        vram_est_gb=15.4,
        default_steps=4,
        default_cfg=1.0,
        default_width=832,
        default_height=480,
        default_frames=25,
        default_fps=24,
        default_sampler="euler",
        vae_format="wan",
        files=(
            WeightFileSpec(
                role="diffusion",
                filename="Wan2.2-TI2V-5B-Q8_0.gguf",
                url="https://huggingface.co/QuantStack/Wan2.2-TI2V-5B-GGUF/resolve/main/Wan2.2-TI2V-5B-Q8_0.gguf",
                sha256="57bece983817ab2f957546683bb670f13be7d99022d45674840cd999a050ea8f",
                size_mb=5150.0,
            ),
            WeightFileSpec(
                role="t5xxl",
                filename="umt5-xxl-encoder-Q4_K_M.gguf",
                url="https://huggingface.co/city96/umt5-xxl-encoder-gguf/resolve/main/umt5-xxl-encoder-Q4_K_M.gguf",
                sha256="17cf97a5bbbc60a646d6105b832b6f657ce904a8a1ad970e4b59df0c67584a40",
                size_mb=3485.8,
            ),
            WeightFileSpec(
                role="vae",
                filename="wan2.2_vae.safetensors",
                url="https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/vae/wan2.2_vae.safetensors",
                sha256="e40321bd36b9709991dae2530eb4ac303dd168276980d3e9bc4b6e2b75fed156",
                size_mb=1344.1,
            ),
            WeightFileSpec(
                role="lora_turbo",
                filename="loras/Wan22_TI2V_5B_Turbo_lora_rank_64_fp16.safetensors",
                url="https://huggingface.co/Kijai/WanVideo_comfy/resolve/main/LoRAs/Wan22-Turbo/Wan22_TI2V_5B_Turbo_lora_rank_64_fp16.safetensors",
                sha256="0ace5244e3d1256f884662c261b017249796cf5b95f05d5ed93cc02a478967b8",
                size_mb=317.0,
            ),
        ),
    ),
    "flux2_klein_lite": ModelPackSpec(
        pack_id="flux2_klein_lite",
        title="FLUX.2-klein-4B Lite (Q4_K_M)",
        tagline="Ultra-compact 5.2 GB disk / 5.8 GB VRAM pack for fast laptops and tight storage.",
        kind="image_edit",
        lease_tier="TIER_A_HOT",
        supports_resident_server=True,
        supports_t2i=True,
        supports_edit=True,
        supports_i2v=False,
        supports_t2v=False,
        supports_native_audio=False,
        vram_est_gb=5.8,
        default_steps=4,
        default_cfg=1.0,
        default_width=1024,
        default_height=1024,
        default_frames=1,
        default_fps=24,
        default_sampler="euler",
        vae_format="flux2",
        files=(
            WeightFileSpec(
                role="diffusion",
                filename="flux-2-klein-4b-Q4_K_M.gguf",
                url="https://huggingface.co/unsloth/FLUX.2-klein-4B-GGUF/resolve/main/flux-2-klein-4b-Q4_K_M.gguf",
                sha256="0b25d143c8469b342bc5af3bce92b783bf6b0636d285f7b2f75e38af63af9a15",
                size_mb=2483.7,
            ),
            WeightFileSpec(
                role="llm",
                filename="Qwen3-4B-Q4_K_M.gguf",
                url="https://huggingface.co/unsloth/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf",
                sha256="f6f851777709861056efcdad3af01da38b31223a3ba26e61a4f8bf3a2195813a",
                size_mb=2381.6,
            ),
            WeightFileSpec(
                role="vae",
                filename="flux2-vae.safetensors",
                url="https://huggingface.co/Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors",
                sha256="d64f3a68e1cc4f9f4e29b6e0da38a0204fe9a49f2d4053f0ec1fa1ca02f9c4b5",
                size_mb=320.6,
            ),
        ),
    ),
    "wan22_ti2v_fast": ModelPackSpec(
        pack_id="wan22_ti2v_fast",
        title="Wan 2.2 TI2V-5B Fast Video (Q4_K_M)",
        tagline="1-click Image-to-Video & Text-to-Video (24fps) running Co-Resident while Qwen4 stays warm.",
        kind="video_fast",
        lease_tier="TIER_A_LOCK",
        supports_resident_server=False,
        supports_t2i=False,
        supports_edit=False,
        supports_i2v=True,
        supports_t2v=True,
        supports_native_audio=False,
        vram_est_gb=13.5,
        default_steps=20,
        default_cfg=5.0,
        default_width=832,
        default_height=480,
        default_frames=33,
        default_fps=24,
        default_sampler="euler",
        vae_format="wan",
        files=(
            WeightFileSpec(
                role="diffusion",
                filename="Wan2.2-TI2V-5B-Q4_K_M.gguf",
                url="https://huggingface.co/QuantStack/Wan2.2-TI2V-5B-GGUF/resolve/main/Wan2.2-TI2V-5B-Q4_K_M.gguf",
                sha256="95b19697b7f98e65b0a543640e9ca7b4dfec32e2a6e3731e8e10708be52655e2",
                size_mb=3274.1,
            ),
            WeightFileSpec(
                role="t5xxl",
                filename="umt5-xxl-encoder-Q4_K_M.gguf",
                url="https://huggingface.co/city96/umt5-xxl-encoder-gguf/resolve/main/umt5-xxl-encoder-Q4_K_M.gguf",
                sha256="17cf97a5bbbc60a646d6105b832b6f657ce904a8a1ad970e4b59df0c67584a40",
                size_mb=3485.8,
            ),
            WeightFileSpec(
                role="vae",
                filename="wan2.2_vae.safetensors",
                url="https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/vae/wan2.2_vae.safetensors",
                sha256="e40321bd36b9709991dae2530eb4ac303dd168276980d3e9bc4b6e2b75fed156",
                size_mb=1344.1,
            ),
        ),
    ),
    "flux2_klein_9b_pro": ModelPackSpec(
        pack_id="flux2_klein_9b_pro",
        title="FLUX.2-klein-9B Pro Edit (Q8_0)",
        tagline="9B big-brother 4-step studio T2I + ultra-precise multi-reference editing (64 GB Z13 co-resident).",
        kind="image_edit",
        lease_tier="TIER_A_HOT",
        supports_resident_server=True,
        supports_t2i=True,
        supports_edit=True,
        supports_i2v=False,
        supports_t2v=False,
        supports_native_audio=False,
        vram_est_gb=15.8,
        default_steps=4,
        default_cfg=1.0,
        default_width=1024,
        default_height=1024,
        default_frames=1,
        default_fps=24,
        default_sampler="euler",
        vae_format="flux2",
        files=(
            WeightFileSpec(
                role="diffusion",
                filename="flux-2-klein-9b-Q8_0.gguf",
                url="https://huggingface.co/leejet/FLUX.2-klein-9B-GGUF/resolve/main/flux-2-klein-9b-Q8_0.gguf",
                sha256="67ca777c7aa2d6a0d63d4a7564f823c63af88e9688643df727e1867789062982",
                size_mb=9516.0,
            ),
            WeightFileSpec(
                role="llm",
                filename="Qwen3-8B-Q4_K_M.gguf",
                url="https://huggingface.co/unsloth/Qwen3-8B-GGUF/resolve/main/Qwen3-8B-Q4_K_M.gguf",
                sha256="120307ba529eb2439d6c430d94104dabd578497bc7bfe7e322b5d9933b449bd4",
                size_mb=4794.9,
            ),
            WeightFileSpec(
                role="vae",
                filename="flux2-vae.safetensors",
                url="https://huggingface.co/Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors",
                sha256="d64f3a68e1cc4f9f4e29b6e0da38a0204fe9a49f2d4053f0ec1fa1ca02f9c4b5",
                size_mb=320.6,
            ),
        ),
    ),
    "ltx23_cinema_av": ModelPackSpec(
        pack_id="ltx23_cinema_av",
        title="LTX-2.3 22B Distilled Audio+Video (Q4_0, Tier-B 64 GB)",
        tagline="8-step flagship joint synchronized Audio+Video cinema diffusion with Gemma-3 + Audio/Video VAEs on 64 GB Lease Handoff.",
        kind="video_cinema_av",
        lease_tier="TIER_B_CINEMA",
        supports_resident_server=False,
        supports_t2i=False,
        supports_edit=False,
        supports_i2v=True,
        supports_t2v=True,
        supports_native_audio=True,
        vram_est_gb=26.5,
        default_steps=8,
        default_cfg=1.0,
        default_width=1280,
        default_height=720,
        default_frames=49,
        default_fps=24,
        default_sampler="euler",
        vae_format="auto",
        files=(
            WeightFileSpec(
                role="diffusion",
                filename="ltx-2.3-22b-distilled-1.1-Q4_0.gguf",
                url="https://huggingface.co/unsloth/LTX-2.3-GGUF/resolve/main/distilled-1.1/ltx-2.3-22b-distilled-1.1-Q4_0.gguf",
                sha256="1e6aa3f8506fa6f0445542fcd9ebfedd5de46bf1e9069462f9d0df928952a25a",
                size_mb=12127.1,
            ),
            WeightFileSpec(
                role="llm",
                filename="gemma-3-12b-it-Q4_K_M.gguf",
                url="https://huggingface.co/unsloth/gemma-3-12b-it-GGUF/resolve/main/gemma-3-12b-it-Q4_K_M.gguf",
                sha256="15b8fd9d8672cd4240c178c217ca781409291f34e353d2e913b29c7602ceb3ff",
                size_mb=6962.6,
            ),
            WeightFileSpec(
                role="vae",
                filename="ltx-2.3-22b-distilled_video_vae.safetensors",
                url="https://huggingface.co/unsloth/LTX-2.3-GGUF/resolve/main/vae/ltx-2.3-22b-distilled_video_vae.safetensors",
                sha256="e68d6d8f8a42942ac9b862cc315beb3bc30805a8876c7ad63ba5bf7a2b8e168a",
                size_mb=1385.0,
            ),
            WeightFileSpec(
                role="audio_vae",
                filename="ltx-2.3-22b-distilled_audio_vae.safetensors",
                url="https://huggingface.co/unsloth/LTX-2.3-GGUF/resolve/main/vae/ltx-2.3-22b-distilled_audio_vae.safetensors",
                sha256="3cd6a6eb8cb28f5ecc12f1f3126952b2a3d2b0b42ad3270e63cefafafe0d9b57",
                size_mb=348.0,
            ),
            WeightFileSpec(
                role="connectors",
                filename="ltx-2.3-22b-distilled_embeddings_connectors.safetensors",
                url="https://huggingface.co/unsloth/LTX-2.3-GGUF/resolve/main/text_encoders/ltx-2.3-22b-distilled_embeddings_connectors.safetensors",
                sha256="c61cbb396e2a8175d8b2da51f0fdac885a4ccd22c9f64dafa5aa2c455dc8a507",
                size_mb=2205.0,
            ),
        ),
    ),
    "photonic_enhancers_v3": ModelPackSpec(
        pack_id="photonic_enhancers_v3",
        title="Photonic v3 Boosters (TAEF2 + TAEW2.2 + Realism LoRA)",
        tagline="113 MB zero-pickle accelerator pack: 14s Wan 2.2 TAE video decoder, crisp FLUX.2 TAE live previews, and Z-Image Realism LoRA.",
        kind="enhancer_pack",
        lease_tier="TIER_A_HOT",
        supports_resident_server=False,
        supports_t2i=False,
        supports_edit=False,
        supports_i2v=False,
        supports_t2v=False,
        supports_native_audio=False,
        vram_est_gb=0.3,
        default_steps=1,
        default_cfg=1.0,
        default_width=1024,
        default_height=1024,
        default_frames=1,
        default_fps=24,
        default_sampler="euler",
        vae_format="auto",
        files=(
            WeightFileSpec(
                role="tae_flux2",
                filename="tae/taef2.safetensors",
                url="https://huggingface.co/madebyollin/taef2/resolve/main/taef2.safetensors",
                sha256="701d31c0ecbef3b609fe236e2e3a65ffb17f3a94237acdd771e8ea3194df557a",
                size_mb=10.2,
            ),
            WeightFileSpec(
                role="tae_flux1",
                filename="tae/taef1.safetensors",
                url="https://huggingface.co/madebyollin/taef1/resolve/main/diffusion_pytorch_model.safetensors",
                sha256="47a6c2bff850da04b267cab70fe3553fef57255eb9a8e76852baa0a87850e54d",
                size_mb=9.9,
            ),
            WeightFileSpec(
                role="tae_wan22",
                filename="tae/taew2_2.safetensors",
                url="https://huggingface.co/lightx2v/Autoencoders/resolve/main/taew2_2.safetensors",
                sha256="5243c5c9d77ecf2d74800d672bac3678c0d72462899f1b3b10aa1bbc11eae461",
                size_mb=21.8,
            ),
            WeightFileSpec(
                role="lora_realism",
                filename="loras/z_image_turbo_realism_lora.safetensors",
                url="https://huggingface.co/suayptalha/Z-Image-Turbo-Realism-LoRA/resolve/main/pytorch_lora_weights.safetensors",
                sha256="b38b074964f1f6564c22fee42125accd7a218a916966b5d0f0b2f63d4939c2f7",
                size_mb=81.2,
            ),
        ),
    ),
    "seedvr2_3b_upscaler": ModelPackSpec(
        pack_id="seedvr2_3b_upscaler",
        title="SeedVR2-3B 1-Step Diffusion Super-Res (Q8_0, Opt-In)",
        tagline="Next-gen ByteDance 1-step diffusion super-resolution (synthesizes real skin pores & fabric weave beyond ESRGAN).",
        kind="upscale_diffusion",
        lease_tier="TIER_A_LOCK",
        supports_resident_server=False,
        supports_t2i=False,
        supports_edit=False,
        supports_i2v=False,
        supports_t2v=False,
        supports_native_audio=False,
        vram_est_gb=6.5,
        default_steps=1,
        default_cfg=1.0,
        default_width=2048,
        default_height=2048,
        default_frames=1,
        default_fps=24,
        default_sampler="euler",
        vae_format="auto",
        files=(
            WeightFileSpec(
                role="diffusion",
                filename="seedvr2_ema_3b-Q8_0.gguf",
                url="https://huggingface.co/cmeka/SeedVR2-GGUF/resolve/main/seedvr2_ema_3b-Q8_0.gguf",
                sha256="be0d60083a2051a265eb4b77f28edf494e6db67ffc250216f32b72292e5cbd96",
                size_mb=3491.0,
            ),
        ),
    ),
    "qwen_image_2_1_turbo": ModelPackSpec(
        pack_id="qwen_image_2_1_turbo",
        title="Qwen-Image-2.1 Turbo 7B (Causal KV-Cache, Opt-In)",
        tagline="Unified 7B T2I + multi-ref editing DiT with native qwen_image_2_1_prefix_cache (>4x-6x edit speedup) & Qwen3-VL-8B encoder.",
        kind="image_hero",
        lease_tier="TIER_A_HOT",
        supports_resident_server=True,
        supports_t2i=True,
        supports_edit=True,
        supports_i2v=False,
        supports_t2v=False,
        supports_native_audio=False,
        vram_est_gb=14.2,
        default_steps=8,
        default_cfg=1.0,
        default_width=1024,
        default_height=1024,
        default_frames=1,
        default_fps=24,
        default_sampler="euler",
        vae_format="auto",
        files=(
            WeightFileSpec(
                role="diffusion",
                filename="qwen-image-2.1-turbo-Q8_0.gguf",
                url="https://huggingface.co/unsloth/Qwen-Image-2.1-Turbo-GGUF/resolve/main/qwen-image-2.1-turbo-Q8_0.gguf",
                sha256="399d2ddc3636f36456e2f5bfa57187da4e38721bc046430317f42a9eab5b1712",
                size_mb=7286.9,
            ),
            WeightFileSpec(
                role="llm",
                filename="Qwen3-VL-8B-Instruct-Q4_K_M.gguf",
                url="https://huggingface.co/unsloth/Qwen3-VL-8B-Instruct-GGUF/resolve/main/Qwen3-VL-8B-Instruct-Q4_K_M.gguf",
                sha256="108e7ff92b78eefd3db4741885104acba514255c11b617d3c7b197a5f46efe89",
                size_mb=5027.8,
            ),
            WeightFileSpec(
                role="vae",
                filename="qwen_image_vae.safetensors",
                url="https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI/resolve/main/split_files/vae/qwen_image_vae.safetensors",
                sha256="a70580f0213e67967ee9c95f05bb400e8fb08307e017a924bf3441223e023d1f",
                size_mb=254.0,
            ),
        ),
    ),
    "chroma1_radiance_pixel": ModelPackSpec(
        pack_id="chroma1_radiance_pixel",
        title="Chroma1-Radiance v0.4 Pixel-Space (Zero-VAE, Opt-In)",
        tagline="True pixel-space diffusion natively supported in sd.cpp: skips VAE decode completely to eliminate plastic smoothing.",
        kind="image_pixel",
        lease_tier="TIER_A_HOT",
        supports_resident_server=True,
        supports_t2i=True,
        supports_edit=False,
        supports_i2v=False,
        supports_t2v=False,
        supports_native_audio=False,
        vram_est_gb=14.6,
        default_steps=20,
        default_cfg=4.0,
        default_width=1024,
        default_height=1024,
        default_frames=1,
        default_fps=24,
        default_sampler="euler",
        vae_format="auto",
        files=(
            WeightFileSpec(
                role="diffusion",
                filename="Chroma1-Radiance-v0.4-Q8_0.gguf",
                url="https://huggingface.co/silveroxides/Chroma1-Radiance-GGUF/resolve/main/Chroma1-Radiance-v0.4/Chroma1-Radiance-v0.4-Q8_0.gguf",
                sha256="a92bb87e5241cbc876d8e40052cd78b5f7bc851c8a45a66c8fe06ab2082cb0b1",
                size_mb=10387.0,
            ),
            WeightFileSpec(
                role="t5xxl",
                filename="t5-v1_1-xxl-encoder-Q4_K_M.gguf",
                url="https://huggingface.co/city96/t5-v1_1-xxl-encoder-gguf/resolve/main/t5-v1_1-xxl-encoder-Q4_K_M.gguf",
                sha256="6be2b0b7e2de7cf2919340c88cb802a103a997ce46c53131cec91958c1db1af4",
                size_mb=2896.1,
            ),
        ),
    ),
    "hyperflow_h3_flash_av": ModelPackSpec(
        pack_id="hyperflow_h3_flash_av",
        title="HyperFlow-H3 Flash 14B Audio+Video (Q4_K_M, Opt-In)",
        tagline="4-step native joint Audio+Video FL2VA DiT with built-in hyperflow-h3-flash-4 sigma preset.",
        kind="video_cinema_av",
        lease_tier="TIER_B_CINEMA",
        supports_resident_server=False,
        supports_t2i=False,
        supports_edit=False,
        supports_i2v=True,
        supports_t2v=True,
        supports_native_audio=True,
        vram_est_gb=18.0,
        default_steps=4,
        default_cfg=1.0,
        default_width=832,
        default_height=480,
        default_frames=33,
        default_fps=24,
        default_sampler="euler",
        vae_format="auto",
        files=(
            WeightFileSpec(
                role="diffusion",
                filename="minimax_h3_fl2va_hyperflow_flash_14b-Q4_K_M.gguf",
                url="https://huggingface.co/VideoRebirthAI/hyperflow-h3-flash/resolve/main/fl2va_gguf/minimax_h3_fl2va_hyperflow_flash_14b-Q4_K_M.gguf",
                sha256="ee251661dffdebfa4a8c2555d2967b642f0efe9f2e350830a6e5c691935e23c3",
                size_mb=8634.0,
            ),
        ),
    ),
}


CAMERA_MOTION_PRESETS: dict[str, dict[str, str]] = {
    "auto": {"label": "Auto Director", "directive": "natural cinematic camera movement with physically consistent lighting and subtle depth of field"},
    "dolly_in": {"label": "Dolly In", "directive": "smooth cinematic slow dolly-in forward toward the subject, shallow depth of field, crisp optical parallax"},
    "orbit_left": {"label": "Orbit Left", "directive": "fluid 35mm cinema camera orbiting slowly counter-clockwise around the subject, steady horizon, volumetric light sweep"},
    "pan_right": {"label": "Pan Right", "directive": "smooth horizontal camera pan sweeping steadily to the right across the scene, crisp motion continuity"},
    "aerial_pullback": {"label": "Drone Pullback", "directive": "sweeping aerial drone pullback ascending smoothly upward and backward to reveal the vast environment"},
    "handheld_cinema": {"label": "Handheld Live", "directive": "subtle organic handheld documentary camera motion, realistic micro-breathing, natural bokeh shift"},
    "slow_motion": {"label": "Ultra Slow-Mo", "directive": "dramatic high-frame-rate slow motion capture, floating atmospheric particles, fluid micro-physics"},
    "static_breathe": {"label": "Living Still", "directive": "locked tripod camera frame while lighting, wind, reflections, clouds, and fine textures animate smoothly"},
}


NEXT_GEN_WATCHLIST: dict[str, dict[str, str]] = {
    "imf_scm_meanflow": {
        "status": "inference_adapter_ready",
        "note": "MeanFlow / iMF (arXiv:2512.02012) & sCM require upstream trained checkpoints; sd.cpp sefi/tcd/preset_sigmas active today.",
    },
    "pixeldit_pmf": {
        "status": "chroma1_radiance_active_today",
        "note": "Zero-VAE pixel-space diffusion live today via Chroma1-Radiance GGUF; PixelDiT-1300M / pMF PyTorch watched for GGUF port.",
    },
    "repr_moe": {
        "status": "tri_species_expert_routing_active",
        "note": "Training-time sparse DiT MoE; SymbioteOS approximates sparse expert capacity today via Dual-Hot multi-pack + Wan 2.2 dual-noise MoE.",
    },
}


def default_data_root() -> Path:
    """Resolve user-local data root strictly outside git repositories."""
    env_dir = os.environ.get("SYMBIOTE_IMAGINE_HOME", "").strip()
    if env_dir:
        return Path(env_dir)
    local_app = os.environ.get("LOCALAPPDATA", "").strip()
    if local_app:
        return Path(local_app) / "SymbioteOS"
    return Path.home() / ".symbiote_imagine"


class ModelRegistry:
    """Manages verified binary discovery, SHA-256-pinned downloads, and zero-pickle weight auditing."""

    def __init__(
        self,
        *,
        bin_dir: Path | None = None,
        models_dir: Path | None = None,
    ) -> None:
        root = default_data_root()
        self.bin_dir = Path(bin_dir) if bin_dir else (root / "bin" / "imagine")
        env_models = os.environ.get("SYMBIOTE_IMAGINE_MODELS_DIR", "").strip()
        self.models_dir = Path(models_dir) if models_dir else (Path(env_models) if env_models else (root / "models" / "imagine"))
        self.bin_dir.mkdir(parents=True, exist_ok=True)
        self.models_dir.mkdir(parents=True, exist_ok=True)
        (self.models_dir / "upscalers").mkdir(parents=True, exist_ok=True)
        (self.models_dir / "loras").mkdir(parents=True, exist_ok=True)
        (self.models_dir / "tae").mkdir(parents=True, exist_ok=True)
        (self.models_dir / "critic").mkdir(parents=True, exist_ok=True)
        self._dl_lock = threading.Lock()
        self._active_downloads: dict[str, dict[str, Any]] = {}
        self._rocm_probe_cache: bool | None = None

    @property
    def upscalers_dir(self) -> Path:
        return self.models_dir / "upscalers"

    @property
    def loras_dir(self) -> Path:
        return self.models_dir / "loras"

    @property
    def tae_dir(self) -> Path:
        return self.models_dir / "tae"

    def find_upscaler_model(self, preferred: str = "RealESRGAN_x4plus.safetensors") -> Path | None:
        cands = [preferred, "RealESRGAN_x4plus.safetensors", "4x-UltraSharp.safetensors"]
        for name in cands:
            if not name:
                continue
            try:
                p = validate_safe_weight_path(safe_resolve_under(self.upscalers_dir, Path(name).name))
                if p.is_file() and p.stat().st_size > 1024 * 1024:
                    return p
            except Exception:
                continue
        return None

    def find_video_turbo_lora(self) -> Path | None:
        try:
            p = validate_safe_weight_path(
                safe_resolve_under(self.loras_dir, "Wan22_TI2V_5B_Turbo_lora_rank_64_fp16.safetensors")
            )
            if p.is_file() and p.stat().st_size > 1024 * 1024:
                return p
        except Exception:
            pass
        return None

    def find_realism_lora(self) -> Path | None:
        try:
            p = validate_safe_weight_path(
                safe_resolve_under(self.loras_dir, "z_image_turbo_realism_lora.safetensors")
            )
            if p.is_file() and p.stat().st_size > 1024 * 1024:
                return p
        except Exception:
            pass
        return None

    def find_tae_model(self, family: str = "flux2") -> Path | None:
        fam = str(family or "flux2").lower().strip()
        if fam.startswith("wan"):
            fname = "taew2_2.safetensors"
        elif fam in ("flux", "flux1", "zimage", "z_image"):
            fname = "taef1.safetensors"
        else:
            fname = "taef2.safetensors"
        try:
            p = validate_safe_weight_path(safe_resolve_under(self.tae_dir, fname))
            if p.is_file() and p.stat().st_size > 1024 * 1024:
                return p
        except Exception:
            pass
        return None

    def probe_rocm_ready(self) -> bool:
        """Probe isolated ROCm 10.1 HIP binary once; returns True only if gfx1151/HIP device enumerates cleanly."""
        if self._rocm_probe_cache is not None:
            return self._rocm_probe_cache
        cli = self.bin_dir / "rocm_1299" / "sd-cli.exe"
        if not cli.is_file():
            self._rocm_probe_cache = False
            return False
        try:
            import subprocess
            from .security import silent_subprocess_kwargs, vulkan_worker_env

            r = subprocess.run(
                [str(cli), "--list-devices"],
                capture_output=True, text=True, timeout=12,
                env=vulkan_worker_env(), **silent_subprocess_kwargs(),
            )
            txt = (r.stdout or "") + "\n" + (r.stderr or "")
            ok = r.returncode == 0 and any(tok in txt for tok in ("ROCm", "HIP", "gfx1151", "8060S"))
            self._rocm_probe_cache = bool(ok)
            return self._rocm_probe_cache
        except Exception:
            self._rocm_probe_cache = False
            return False

    def active_compute_backend(self) -> str:
        if self.probe_rocm_ready():
            return "ROCm 10.1 HIP (master-1299)"
        if (self.bin_dir / "vulkan_1299" / "sd-server.exe").is_file():
            return "Vulkan KHR_coopmat (master-1299)"
        return "Vulkan KHR_coopmat (master-1292)"

    def find_binary(self, exe_name: str) -> Path | None:
        if exe_name in ("sd-server.exe", "sd-cli.exe"):
            if self.probe_rocm_ready():
                rocm_p = self.bin_dir / "rocm_1299" / exe_name
                if rocm_p.is_file():
                    return rocm_p
            v1299 = self.bin_dir / "vulkan_1299" / exe_name
            if v1299.is_file():
                return v1299
        local = self.bin_dir / exe_name
        if local.is_file():
            return local
        if os.name != "nt" and exe_name.endswith(".exe"):
            alt = self.bin_dir / exe_name[:-4]
            if alt.is_file():
                return alt
        found = shutil.which(exe_name) or (shutil.which(exe_name[:-4]) if exe_name.endswith(".exe") else None)
        return Path(found) if found else None

    def binaries_status(self) -> dict[str, Any]:
        sd_server = self.find_binary("sd-server.exe")
        sd_cli = self.find_binary("sd-cli.exe")
        ffmpeg = self.find_binary("ffmpeg.exe")
        ffprobe = self.find_binary("ffprobe.exe")
        rocm_bin_present = (self.bin_dir / "rocm_1299" / "sd-cli.exe").is_file()
        rocm_ready = self.probe_rocm_ready()
        return {
            "bin_dir": str(self.bin_dir),
            "sd_server": str(sd_server) if sd_server else None,
            "sd_cli": str(sd_cli) if sd_cli else None,
            "ffmpeg": str(ffmpeg) if ffmpeg else None,
            "ffprobe": str(ffprobe) if ffprobe else None,
            "vulkan_ready": bool(sd_server and sd_cli),
            "rocm_staged": rocm_bin_present,
            "rocm_ready": rocm_ready,
            "compute_backend": self.active_compute_backend(),
            "video_mux_ready": bool(ffmpeg),
        }

    def weight_path(self, filename: str) -> Path:
        p = safe_resolve_under(self.models_dir, filename)
        return validate_safe_weight_path(p)

    def resolve_pack_files(self, pack_id: str) -> dict[str, Path] | None:
        spec = MODEL_PACKS.get(pack_id)
        if not spec:
            return None
        resolved: dict[str, Path] = {}
        for wf in spec.files:
            p = self.weight_path(wf.filename)
            if not p.is_file() or p.stat().st_size < 1024 * 1024:
                return None
            resolved[wf.role] = p
        return resolved

    def is_pack_installed(self, pack_id: str) -> bool:
        return self.resolve_pack_files(pack_id) is not None

    def pick_best_pack(self, mode: str) -> str | None:
        m = str(mode or "image").strip().lower()
        if m in ("edit", "img2img"):
            for pid in ("flux2_klein_turbo", "flux2_klein_9b_pro", "flux2_klein_lite"):
                if self.is_pack_installed(pid):
                    return pid
            return None
        if m in ("image", "t2i", "variation"):
            for pid in ("flux2_klein_turbo", "z_image_turbo_hero", "flux2_klein_9b_pro", "flux2_klein_lite"):
                if self.is_pack_installed(pid):
                    return pid
            return None
        if m in ("video", "i2v", "t2v", "animate", "storyboard"):
            for pid in ("wan22_ti2v_turbo_q8", "wan22_ti2v_fast", "ltx23_cinema_av"):
                if self.is_pack_installed(pid):
                    return pid
            return None
        if m in ("cinema", "cinema_av", "audio_video", "flf2v"):
            for pid in ("ltx23_cinema_av", "wan22_ti2v_turbo_q8", "wan22_ti2v_fast"):
                if self.is_pack_installed(pid):
                    return pid
            return None
        return None

    def scan_local_weights(self) -> dict[str, Any]:
        safe_files: list[dict[str, Any]] = []
        blocked_files: list[str] = []
        for p in sorted(self.models_dir.rglob("*")):
            if not p.is_file():
                continue
            ext = p.suffix.lower()
            rel = str(p.relative_to(self.models_dir)).replace("\\", "/")
            if ext in FORBIDDEN_PICKLE_EXTS:
                blocked_files.append(rel)
            elif ext in ALLOWED_WEIGHT_EXTS:
                safe_files.append({
                    "name": rel,
                    "ext": ext,
                    "size_mb": round(p.stat().st_size / (1024 * 1024), 1),
                })
        return {"safe_files": safe_files, "blocked_pickle_files": blocked_files}

    def disk_free_gb(self) -> float:
        try:
            usage = shutil.disk_usage(self.models_dir)
            return round(usage.free / (1024 ** 3), 1)
        except Exception:
            return 0.0

    def list_packs(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for pid, spec in MODEL_PACKS.items():
            file_rows = []
            installed_count = 0
            for wf in spec.files:
                p = self.weight_path(wf.filename)
                exists = p.is_file() and p.stat().st_size >= 1024 * 1024
                if exists:
                    installed_count += 1
                file_rows.append({
                    "role": wf.role,
                    "filename": wf.filename,
                    "size_mb": wf.size_mb,
                    "sha256_prefix": wf.sha256[:12],
                    "installed": exists,
                })
            dl = self._active_downloads.get(pid)
            out.append({
                "pack_id": pid,
                "title": spec.title,
                "tagline": spec.tagline,
                "kind": spec.kind,
                "lease_tier": spec.lease_tier,
                "supports_resident_server": spec.supports_resident_server,
                "supports_t2i": spec.supports_t2i,
                "supports_edit": spec.supports_edit,
                "supports_i2v": spec.supports_i2v,
                "supports_t2v": spec.supports_t2v,
                "supports_native_audio": spec.supports_native_audio,
                "vram_est_gb": spec.vram_est_gb,
                "total_disk_mb": spec.total_disk_mb,
                "installed": installed_count == len(spec.files),
                "installed_files": installed_count,
                "total_files": len(spec.files),
                "files": file_rows,
                "download": dl,
            })
        return out

    def download_verified_file(
        self,
        url: str,
        dest: Path,
        expected_sha256: str,
        *,
        on_progress: Callable[[dict[str, Any]], None] | None = None,
    ) -> dict[str, Any]:
        """Download a file to .part, verify exact SHA-256 before atomic promotion."""
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.is_file():
            cur_sha = sha256_file(dest)
            if cur_sha == expected_sha256.lower():
                if on_progress:
                    on_progress({"file": dest.name, "status": "verified_cached", "pct": 100.0})
                return {"ok": True, "cached": True, "path": str(dest), "sha256": cur_sha}

        part = dest.with_suffix(dest.suffix + ".part")
        req = urllib.request.Request(url, headers={"User-Agent": "SymbioteImagine/1.0"})
        t0 = time.perf_counter()
        downloaded = 0
        total = 0
        h = __import__("hashlib").sha256()
        with urllib.request.urlopen(req, timeout=60) as resp:
            total = int(resp.headers.get("Content-Length") or 0)
            last_emit = 0.0
            with open(part, "wb") as fh:
                while True:
                    chunk = resp.read(1024 * 1024)
                    if not chunk:
                        break
                    fh.write(chunk)
                    h.update(chunk)
                    downloaded += len(chunk)
                    now = time.perf_counter()
                    if on_progress and (now - last_emit >= 0.4 or downloaded == total):
                        last_emit = now
                        pct = round((downloaded / total) * 100.0, 1) if total > 0 else 0.0
                        mb_s = round((downloaded / (1024 * 1024)) / max(0.05, now - t0), 1)
                        on_progress({
                            "file": dest.name,
                            "status": "downloading",
                            "downloaded_mb": round(downloaded / (1024 * 1024), 1),
                            "total_mb": round(total / (1024 * 1024), 1),
                            "pct": pct,
                            "mb_s": mb_s,
                        })

        actual_sha = h.hexdigest().lower()
        if actual_sha != expected_sha256.lower():
            try:
                part.unlink(missing_ok=True)
            except Exception:
                pass
            raise ValueError(
                f"SHA-256 verification failed for {dest.name}: expected {expected_sha256[:16]}..., got {actual_sha[:16]}..."
            )
        if dest.exists():
            dest.unlink()
        part.replace(dest)
        if on_progress:
            on_progress({"file": dest.name, "status": "verified", "pct": 100.0, "sha256": actual_sha[:16]})
        return {
            "ok": True,
            "cached": False,
            "path": str(dest),
            "sha256": actual_sha,
            "elapsed_s": round(time.perf_counter() - t0, 2),
        }

    def install_pack(
        self,
        pack_id: str,
        *,
        on_progress: Callable[[dict[str, Any]], None] | None = None,
    ) -> dict[str, Any]:
        spec = MODEL_PACKS.get(pack_id)
        if not spec:
            raise ValueError(f"Unknown model pack: {pack_id}")
        with self._dl_lock:
            if pack_id in self._active_downloads and self._active_downloads[pack_id].get("status") == "running":
                return {"ok": False, "error": f"Pack '{pack_id}' is already downloading."}
            self._active_downloads[pack_id] = {"status": "running", "pack_id": pack_id, "pct": 0.0, "file": ""}
        results: list[dict[str, Any]] = []
        try:
            for idx, wf in enumerate(spec.files):
                dest = self.weight_path(wf.filename)

                def _cb(ev: dict[str, Any], _i: int = idx, _n: int = len(spec.files)) -> None:
                    overall = round(((_i + (float(ev.get("pct", 0.0)) / 100.0)) / max(1, _n)) * 100.0, 1)
                    st = dict(ev)
                    st["pack_id"] = pack_id
                    st["file_index"] = _i + 1
                    st["file_count"] = _n
                    st["overall_pct"] = overall
                    self._active_downloads[pack_id] = {"status": "running", **st}
                    if on_progress:
                        on_progress(st)

                r = self.download_verified_file(wf.url, dest, wf.sha256, on_progress=_cb)
                results.append(r)
            self._active_downloads[pack_id] = {"status": "done", "pack_id": pack_id, "overall_pct": 100.0}
            return {"ok": True, "pack_id": pack_id, "files": results}
        except Exception as exc:
            self._active_downloads[pack_id] = {"status": "error", "pack_id": pack_id, "error": str(exc)}
            raise

    def install_binary_bundle(
        self,
        bundle_id: str,
        *,
        on_progress: Callable[[dict[str, Any]], None] | None = None,
    ) -> dict[str, Any]:
        spec = BINARY_MANIFEST.get(bundle_id)
        if not spec:
            raise ValueError(f"Unknown binary bundle: {bundle_id}")
        zip_dest = self.bin_dir / f"{bundle_id}.zip"
        dl = self.download_verified_file(spec["url"], zip_dest, spec["sha256"], on_progress=on_progress)
        with zipfile.ZipFile(zip_dest, "r") as zf:
            if bundle_id in ("sd_vulkan", "sd_rocm_101"):
                sub = spec.get("subdir")
                extract_root = (self.bin_dir / sub) if sub else self.bin_dir
                extract_root.mkdir(parents=True, exist_ok=True)
                for member in zf.namelist():
                    if member.endswith("/") or ".." in member or member.startswith("/"):
                        continue
                    target = safe_resolve_under(extract_root, Path(member).name)
                    with zf.open(member) as src, open(target, "wb") as dst:
                        shutil.copyfileobj(src, dst)
            else:
                wanted = set(spec["binaries"])
                for member in zf.namelist():
                    bn = Path(member).name
                    if bn in wanted:
                        target = safe_resolve_under(self.bin_dir, bn)
                        with zf.open(member) as src, open(target, "wb") as dst:
                            shutil.copyfileobj(src, dst)
        try:
            zip_dest.unlink(missing_ok=True)
        except Exception:
            pass
        return {"ok": True, "bundle_id": bundle_id, "sha256": dl["sha256"], "binaries": self.binaries_status()}
