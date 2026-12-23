# Symbiote Imagine v2.0 (Standalone Adaptive Local Neural Image, Edit & Video Studio)

Clean-room, zero-pickle, single-binary Vulkan/CUDA/Metal adaptive neural image, multi-reference editing, neural super-resolution, and video synthesis engine built inside SymbioteOS v43.0 and structured from Day 1 for zero-coupling standalone release.

## Why It Is Fast, Adaptive, and Safe

- **Adaptive Visual Cortex Router (`router.py`, < 0.1 ms CPU):** Automatically routes human portraits, multi-person scenes, hands, and exact typography/posters to **`Z-Image-Turbo 6B Hero (Q8_0)`** (8-step S3-DiT), instant concepts and pixel-locked multi-reference edits to **`FLUX.2-klein-4B Turbo (Q8_0)`** (4-step KHR_coopmat), fast video to **`Wan 2.2 TI2V-5B Q8_0 + 4-Step Turbo LoRA`**, and 64 GB Cinema Audio+Video to **`LTX-2.3 22B Distilled 1.1`**.
- **Warm Resident Async Vulkan Daemon (`sd-server.exe`):** Streams native async `/sdcpp/v1/img_gen` with live step-by-step previews, `--eager-load`, `--attn-type off,diffusion=flash`, `--conditioning-cache-size 32`, `--hires-upscalers-dir`, and `--lora-model-dir`.
- **Vulkan Neural Super-Resolution:** Native zero-pickle `.safetensors` **`RealESRGAN_x4plus`** and **`4x-UltraSharp`** via `sd-cli.exe -M upscale` with 4x-to-2x supersampling plus instant 0-MB-VRAM AVX-512 Lanczos fallback.
- **0-MB-VRAM Visual Sheaf H^1 & 2D FFT Conformal Critic (`visual_critic.py`):** Evaluates every progressive preview frame and final render in < 10 ms pure CPU (2D Fourier frequency balance, 4x4 patch Visual Sheaf coboundary energy, collapse/fry smell test, and running Conformal Quality Percentile).
- **Zero-Pickle Weight Law & SHA-256 Pinning:** Strictly allows `.gguf`, `.safetensors`, and `.onnx`; hard-rejects `.ckpt`, `.pkl`, `.pt`, `.pth`, and `.bin`.
- **0.0 MB Python GPU VRAM:** All diffusion and neural super-res run inside native C++ GGML workers with `shell=False`, `CREATE_NO_WINDOW`, and Windows Job Object cleanup.

## Quick Standalone Launch

```powershell
# Inspect Vulkan binaries, installed packs, and security audit
python -m symbioteos.imagine_engine status

# Launch standalone Studio UI on http://127.0.0.1:8799
python -m symbioteos.imagine_engine serve --port 8799
```

## Embedded Inside SymbioteOS (Organ 69 Chat-in-Flow)

Inside SymbioteOS, Organ 69 connects `ImagineEngine` to Qwen4-35B Cinematographer Direction, Organ 63 Power Governance, Merkle DAG provenance, and zero-latency slash-in-flow commands right in Chat:

- `/imagine obsidian biomechanical observatory under emerald aurora`
- `/edit change the sky to crimson sunset and add wet reflections`
- `/animate slow dolly-in with drifting atmospheric mist`
- `/upscale`
