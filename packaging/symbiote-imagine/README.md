# Symbiote Imagine v3.0 (Photonic Hyper-Engine)

Standalone, clean-room, zero-pickle local neural image, pixel-locked multi-reference editing, and video synthesis engine powered by native C++ `stable-diffusion.cpp` (`master-1299` Vulkan / ROCm HIP), pure NumPy Physical Camera Optics (`0.0 MB` GPU VRAM), and Visual Sheaf + 2D FFT Conformal Critique.

## Highlights
- **Zero-Swap Dual-Hot GPU Residency:** Keeps `FLUX.2-klein-4B Q8_0` (`~2.9s` hot) and `Z-Image-Turbo 6B Q8_0` (`~12.0s` hot) resident simultaneously with `0.00s` swap penalty on 64 GB unified VRAM hosts (automatically single-slot on battery/smaller GPUs).
- **Photonic Solver & Forecasting Stack:** Non-uniform `bong_tangent` flow scheduling, `TaylorSeer` and `Spectrum` (Chebyshev+Taylor) feature forecasting (`1.58x` speedup with higher quality), `res_2s` Leica 35mm cinema solver, automatic Adaptive Projected Guidance (APG), and `Z-Image-Turbo-Realism-LoRA`.
- **Cross-Species 4B -> 6B Cascade & 4-Up Speculative Grid:** `FLUX.2-4B` fast layout -> `Z-Image-6B` native `1024x1024` polish with zero packed-latent checkerboard aliasing, plus 4-seed speculative contact sheet auto-ranked at `0.0 MB` GPU VRAM.
- **14-Second 4-Step Video (`Wan 2.2 TI2V-5B Q8_0 + Turbo LoRA + TAEW2.2`):** Cuts 21-frame I2V/T2V from `112.9s` down to `~14.2s` (with 1-click Full Master VAE option).
- **Physical Camera & Film Optics (`0.0 MB` GPU VRAM, `~174 ms` CPU):** Linear-light highlight halation, ACES filmic shoulder, optical `cos^4` vignette, and midtone-weighted silver-halide grain with interactive Before/After split slider.
- **Strict Security & Provenance:** Zero `.ckpt`/`.pkl`/`.pt`/`.pth`/`.bin` pickle execution (`.gguf`/`.safetensors`/`.onnx` only), SHA-256 verified provisioning, loopback-only CSRF-protected web UI, silent subprocesses, and SHA-256 sidecar provenance for every render.

## Quick Start (Standalone)

```bash
python -m symbioteos.imagine_engine status
python -m symbioteos.imagine_engine serve --host 127.0.0.1 --port 8799
```

Open `http://127.0.0.1:8799` in any browser to launch the standalone Alienware Photonic Studio UI.
