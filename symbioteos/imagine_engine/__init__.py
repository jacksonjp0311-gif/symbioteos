"""
Symbiote Imagine Engine v4.0 (Cybernetic Photonics, Standalone-First Clean-Room Core)
=====================================================================================
Zero-dependency-lockin local neural image, conversational editing, and audio-video
synthesis engine designed to run either:
  1. Standalone for anyone (`python -m symbioteos.imagine_engine serve --port 8799`), OR
  2. Embedded inside SymbioteOS as Organ 69 (connecting Qwen4-35B Director, Mamba-370M,
     XDNA 2 NPU, Organ 63 Power Governor, Merkle DAG, OVIP receipts, and Chat-in-Flow).

Clean-Room Security Guarantees:
  - 0.0 MB Python GPU VRAM (all GPU math stays inside native Vulkan/ROCm/CUDA/Metal C++ binaries).
  - Zero pickle / .ckpt / .pt execution: strictly .gguf, .safetensors, and .onnx tensor weights only.
  - SHA-256 verified binary & model provisioning, shell=False, CREATE_NO_WINDOW, Job Object cleanup.
  - Zero AI dashes anywhere.
"""
from __future__ import annotations

__version__ = "4.0.0"

from .arbiter import GPUHostAdapter, ImagineGPUArbiter, ResidentSDServer, StandaloneHostAdapter
from .canvasdrift import blend_tiles_hann, make_hann_feather_mask, make_tile_grid, run_canvasdrift_tiling
from .feynman_kac import (
    boltzmann_resample_particles,
    compute_trajectory_curvature,
    evaluate_gibbs_potential,
    generate_particle_seeds,
)
from .models import (
    ALLOWED_WEIGHT_EXTS,
    BINARY_MANIFEST,
    CAMERA_MOTION_PRESETS,
    MODEL_PACKS,
    NEXT_GEN_WATCHLIST,
    ModelPackSpec,
    ModelRegistry,
    WeightFileSpec,
)
from .optics import (
    OPTICS_PRESETS,
    apply_optics_file,
    apply_optics_rgb,
    phase_locked_detail_transfer_rgb,
    spectral_prior_align_rgb,
)
from .pipeline import ImagineEngine
from .router import AdaptiveRouteDecision, analyze_and_route, build_director_system_prompt
from .visual_bandit import VisualOrgan64Bandit, extract_visual_context
from .visual_critic import (
    analyze_png_bytes,
    analyze_png_file,
    analyze_preview_step_fast,
    analyze_visual_rgb,
    detect_periodic_grid_aliasing,
    detect_periodic_grid_aliasing_rgb,
)
from .visual_semantic_critic import VisualSemanticCritic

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
    "NEXT_GEN_WATCHLIST",
    "ModelPackSpec",
    "ModelRegistry",
    "OPTICS_PRESETS",
    "ResidentSDServer",
    "StandaloneHostAdapter",
    "VisualOrgan64Bandit",
    "VisualSemanticCritic",
    "WeightFileSpec",
    "analyze_and_route",
    "analyze_png_bytes",
    "analyze_png_file",
    "analyze_preview_step_fast",
    "analyze_visual_rgb",
    "apply_optics_file",
    "apply_optics_rgb",
    "blend_tiles_hann",
    "boltzmann_resample_particles",
    "build_director_system_prompt",
    "compute_trajectory_curvature",
    "detect_periodic_grid_aliasing",
    "detect_periodic_grid_aliasing_rgb",
    "evaluate_gibbs_potential",
    "extract_visual_context",
    "generate_particle_seeds",
    "make_hann_feather_mask",
    "make_tile_grid",
    "phase_locked_detail_transfer_rgb",
    "run_canvasdrift_tiling",
    "spectral_prior_align_rgb",
]
