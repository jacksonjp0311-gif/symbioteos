# Symbiote Imagine (Standalone Local Neural Image, Edit & Video Studio)

Clean-room, zero-pickle, single-binary Vulkan/CUDA/Metal neural image, multi-reference editing, and video synthesis engine built inside SymbioteOS v41.0 and structured from Day 1 for zero-coupling standalone release.

## Why It Is Fast and Safe

- **Warm Resident Vulkan Daemon (`sd-server.exe`):** Keeps `FLUX.2-klein-4B` hot in VRAM with `--eager-load`, `--diffusion-fa`, `--conditioning-cache-size 16`, and `--max-vram` bounds so back-to-back renders run in seconds without disk reloads.
- **Zero-Pickle Weight Law:** Strictly allows pure tensor formats (`.gguf`, `.safetensors`, `.onnx`) and hard-rejects `.ckpt`, `.pkl`, `.pt`, `.pth`, and `.bin`.
- **SHA-256 Pinned Supply Chain:** Official `leejet/stable-diffusion.cpp` binaries, portable `ffmpeg`, and curated Hugging Face model packs are verified against pinned SHA-256 digests before activation.
- **Exclusive-GPU Lease Arbitration:** Serializes Tier A renders behind an optional LLM mutex (keeping local chat models hot), and performs clean Tier B full-VRAM Lease Handoff for heavy Cinema video models (`LTX-2` / `Wan 2.2`).
- **0.0 MB Python GPU VRAM:** All diffusion runs inside native C++ GGML workers with `shell=False`, `CREATE_NO_WINDOW`, and Windows Job Object cleanup.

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
