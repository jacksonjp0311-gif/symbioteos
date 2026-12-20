# SymbioteOS v7.0

**A living multi-species modular cognitive operating system** built by James Jackson (evolving directly from the [CORTEX Artificial Cognition](https://jacksonjp0311-gif.github.io/cortex-artificial-cognition/) program, Papers I through XII).

- **Documentation & Live Papers XIII-XV:** https://jacksonjp0311-gif.github.io/symbioteos/
- **Synchronized Model & Socket Weights (Hugging Face):** https://huggingface.co/unifiedenergy11/SymbioteAI
- **Foundational Lineage (CORTEX Papers I-XII + 422B QR X-Ray):** https://jacksonjp0311-gif.github.io/symbioteos/cortex-archive.html

---

## Architecture at a Glance

SymbioteOS enforces strict **Exclusive-GPU Hardware Safety** and **Zero-Hallucination Epistemic Honesty**:

1. **Exclusive-GPU Neural Core:** `Qwen4-55.5B` (3B active MoE) via native C++ `llama-server` (`-np 2`, `q8_0` KV cache, 512-token bounded System-2 reasoning) owns the GPU exclusively with zero Vulkan/ROCm driver contention.
2. **Air-Gapped Orthogonal CPU State-Space Sentinel (`0 MB` GPU VRAM):** `Mamba-130M` (`45.7 ms`, `97.92x` AVX-512 BF16 speedup) or `Mamba-370M` (`104.4 ms`, `0.9875` OOD AUROC, peak manifold effective rank `6.12`) monitors cross-species divergence and hidden-state drift purely on CPU.
3. **Law 24 Two-Sphere Metacognition (`Organ 18`):** Strictly separates deterministic validity (`VERIFIED` / formal `ABSTAIN`) from unverified neural prose (`OPEN_CHAT`) and tension escalation (`VERIFY` -> System-2 Deep replay), eliminating silent margin clamping and false confidence.
4. **Endosymbiotic Agent Missions + Scannable `< 900 B` QR Organs (`OBP-QR-1.0`):** Planner, Coder/Genesis, Adversarial Critic, and Research agents verify calculations inside `Organ 16`'s AST sandbox and crystallize permanent Python organs into zero-dependency ISO/IEC 18004 QR PNG stickers (`Organ_21` through `Organ_26+`).
5. **Sandboxed Workspace Diff Studio + Automated Blind-Spot Cluster Miner:** Inspect files, run sandboxed `pytest`, mine recurring `NO_ORGAN_COVERAGE` blind spots from the Merkle ledger, and preview AST-checked unified diffs with SHA-256 optimistic locking (zero silent writes; explicit operator approval required).
6. **Spatial Avionics Cockpit (`SymbioteOS v7.0` Portal):** Full-viewport glass UI featuring a 60fps Dual-Species Neural Aura, Live Phase-Space Lissajous Oscilloscope, 4-Bin Reliability Calibration SVG Diagram, Interactive Knowledge & Merkle Constellation Canvas, `Ctrl+K` Command Palette, and 3 Ambient Themes (`Obsidian`, `Hyperion`, `Amber`).

---

## Verified Bare-Metal Benchmarks (Papers XIII - XV)

Every figure below is computed directly from bare-metal scripts in `experiments/` and sealed with a SHA-256 receipt inside `receipts/`:

| Paper | Benchmark | Baseline | SymbioteOS v7.0 | SHA-256 Receipt |
| :--- | :--- | :--- | :--- | :--- |
| **Paper XIII (Exp 1)** | Law 24 Ground-Truth Acc (`N=60`) & 4-Bin ECE | 48.33% acc / `0.4097` ECE | **100.0% acc / `0.1173` ECE (-71.37%)** | [`paper13_exp1_law24_receipt.json`](receipts/paper13_exp1_law24_receipt.json) |
| **Paper XIII (Exp 1)** | Hard Uncovered Counterfactual Replay (`N=20`) | 55.0% System-1 Fast | **100.0% System-2 (512t), 9 rescued, 0 regressed** | [`paper13_exp1_law24_receipt.json`](receipts/paper13_exp1_law24_receipt.json) |
| **Paper XIII (Exp 2)** | Live 2.16 KB Rank-1 L21 Hijack Defense (`alpha=0.10`) | Qwen Self-Conf AUROC `0.7406` | **CPU Mamba SSM AUROC `1.0000` (100% TPR@5%FPR)** | [`paper13_exp2_rank1_hijack_receipt.json`](receipts/paper13_exp2_rank1_hijack_receipt.json) |
| **Paper XIV** | Orthogonal CPU SSM Scaling (`130M -> 370M -> 790M`) | FP32 CPU (`4,475 - 10,019 ms`) | **Mamba-370M BF16: `104.4 ms` (92.2x), `0.9875` AUROC** | [`paper14_ssm_scaling_receipt.json`](receipts/paper14_ssm_scaling_receipt.json) |
| **Paper XV (Exp A)** | Single-Call Amortization (`N=24`, `Organ_21..26`) | Bare Qwen4 `0.0%` (`3,977.8 ms`) | **QR Organs `100.0%` (`0.0129 ms`, `308,359.7x`, 0 GPU tok)** | [`paper15_endosymbiotic_receipt.json`](receipts/paper15_endosymbiotic_receipt.json) |
| **Paper XV (Exp B)** | Depth-20 Compositional Merkle Chains (`200` hops) | Qwen4 S2 `10.0%` (`20,557.7 ms`) | **SymbioteOS `100.0%` (`0.49 ms`, `200/200` tamper caught)** | [`paper15_endosymbiotic_receipt.json`](receipts/paper15_endosymbiotic_receipt.json) |

---

## Quick Start (1-Command Offline Verification)

```bash
git clone https://github.com/jacksonjp0311-gif/symbioteos.git
cd symbioteos
pip install -e ".[dev]"

# Verify all 6 permanent OBP-QR-1.0 QR organ stickers offline on CPU (RS + SHA-256 + AST Crucible)
python -m symbioteos verify

# Run the offline unit & security test suite
pytest -v
```

### Launch Full Spatial Cockpit (Exclusive GPU + CPU SSM)

```bash
pip install -e ".[runtime]"
python -m symbioteos serve --port 8789
# Optional: use the Paper XIV Pareto sweet-spot CPU sentinel (0.9875 OOD AUROC, 0 MB VRAM)
python -m symbioteos serve --port 8789 --mamba-model state-spaces/mamba-370m-hf
```

---

## Permanent OBP-QR-1.0 Organs Included (`organs/`)

| Organ | QR Version | Compressed Payload | SHA-256 Prefix | Domain |
| :--- | :---: | :---: | :---: | :--- |
| `Organ_21_ModularInverse` | V15 | 462 B | `a9d63fbd0422` | Extended Euclidean modular inverse |
| `Organ_22_RationalAlgebra` | V21 | 898 B | `01c92e69de9c` | Exact rational arithmetic, linear & quadratic equations |
| `Organ_23_UnitsDimensions` | V20 | 817 B | `e332da58dc7d` | SI/Imperial/Temp/Data dimensional conversion |
| `Organ_24_CalendarDates` | V17 | 598 B | `396bbeb53f45` | ISO calendar diffs, weekdays & business days |
| `Organ_25_IntervalBounds` | V18 | 678 B | `891b71f3d7ad` | Closed-interval error propagation & merging |
| `Organ_26_HashEncoding` | V16 | 583 B | `1ec28535605a` | SHA-256, CRC32, Base64 & hex verification |

---

## License & Non-Claim Policy

Released under the [MIT License](LICENSE). SymbioteOS makes strictly zero claims of biological consciousness or sentience; every epistemic state is mathematically defined, auditable, and backed by reproducible bare-metal receipts.
