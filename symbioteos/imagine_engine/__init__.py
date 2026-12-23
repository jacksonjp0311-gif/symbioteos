"""
Symbiote Imagine Engine (Standalone-First Clean-Room Visual & Video Synthesis Core)
===================================================================================
Zero-dependency-lockin local neural image, conversational editing, and audio-video
synthesis engine designed to run either:
  1. Standalone for anyone (`python -m symbioteos.imagine_engine serve --port 8799`), OR
  2. Embedded inside SymbioteOS as Organ 69 (connecting Qwen4-35B Director, Mamba-370M,
     XDNA 2 NPU, Organ 63 Power Governor, Merkle DAG, OVIP receipts, and Chat-in-Flow).

Clean-Room Security Guarantees:
  - 0.0 MB Python GPU VRAM (all GPU math stays inside native Vulkan/CUDA/Metal C++ binaries).
  - Zero pickle / .ckpt / .pt execution: strictly .gguf and .safetensors tensor weights only.
  - SHA-256 verified binary & model provisioning, shell=False, CREATE_NO_WINDOW, Job Object cleanup.
  - Zero AI dashes anywhere.
"""
from __future__ import annotations

__version__ = "2.0.0"

from .arbiter import GPUHostAdapter, ImagineGPUArbiter, ResidentSDServer, StandaloneHostAdapter
from .models import (
    ALLOWED_WEIGHT_EXTS,
    BINARY_MANIFEST,
    CAMERA_MOTION_PRESETS,
    MODEL_PACKS,
    ModelPackSpec,
    ModelRegistry,
    WeightFileSpec,
)
from .pipeline import ImagineEngine
from .router import AdaptiveRouteDecision, analyze_and_route, build_director_system_prompt
from .visual_critic import analyze_png_bytes, analyze_png_file, analyze_visual_rgb

__all__ = [
    "__version__",
    "ALLOWED_WEIGHT_EXTS",
    "AdaptiveRouteDecision",
    "BINARY_MANIFEST",
    "CAMERA_MOTION_PRESETS",
    "GPUHostAdapter",
    "ImagineEngine",
    "ImagineGPUArbiter",
    "MODEL_PACKS",
    "ModelPackSpec",
    "ModelRegistry",
    "ResidentSDServer",
    "StandaloneHostAdapter",
    "WeightFileSpec",
    "analyze_and_route",
    "analyze_png_bytes",
    "analyze_png_file",
    "analyze_visual_rgb",
    "build_director_system_prompt",
]
