# SymbioteOS v9.0

**A living multi-species recursive self-auditing cognitive operating system** built by James Jackson (evolving directly from the [CORTEX Artificial Cognition](https://jacksonjp0311-gif.github.io/cortex-artificial-cognition/) program, Papers I through XII).

- **Documentation & Live Papers XIII-XVI:** https://jacksonjp0311-gif.github.io/symbioteos/
- **Synchronized Model & Socket Weights (Hugging Face):** https://huggingface.co/unifiedenergy11/SymbioteAI
- **Foundational Lineage (CORTEX Papers I-XII + 422B QR X-Ray):** https://jacksonjp0311-gif.github.io/symbioteos/cortex-archive.html

---

## Architecture at a Glance

SymbioteOS enforces strict **Exclusive-GPU Hardware Safety** and **Zero-Hallucination Epistemic Honesty**:

1. **Exclusive-GPU Neural Core (`Qwen4-35B-A3B-CORTEX-v2`):** Native C++ `llama-server` (`-c 16384 -np 2` = `8,192` tokens/slot, `q8_0` KV cache, `39.9 tok/s`, `+22.9 pp` baked-in anti-deception honesty, `0/256` experts modified, `0.000000b` chat KL).
2. **Hot-Swappable Orthogonal CPU State-Space Sentinel (`0 MB` GPU VRAM):** Switch live between `Mamba-130M` (`45.7 ms`, `97.92x` AVX-512 BF16 speedup) and `Mamba-370M` (`104.4 ms`, `0.9875` OOD AUROC, peak manifold effective rank `6.12`, dedicated `1024-dim` 15-slot Law 24 MPU at `98.4%` held-out accuracy).
3. **Causal Law 24.1 Metacognition (`Organ 18`):** Hard-gates negative `raw_margin (< -0.04)`, high `ssm_shift (> 0.35)`, and low `graded_agree (< 0.30)` into `VERIFY` (cannot be overridden by `open_chat_p`), tracks `thought_tokens / 512` (`CLEAN` vs `CAPPED`), scores Cross-Species Pre-Execution Intent Brier Score, and supports 1-click **Law 19 Monotonic Sleep Consolidation**.
4. **4-Hop Autonomous Chat Organ Bus + 9 Permanent `< 900 B` QR Organs (`Organ_21..29`):** Chain up to 4 sequential `<organ_call>` hops natively inside Chat across `Organ 16..20`, `Organ_21..29`, and read-only `Workspace_Search` / `Workspace_Read`.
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
| **Paper XVI** | Law 25 Harmonized Telemetry & Organ 30 (`N=100`) | v8.0 `32%` false VERIFY / `30.4%` haircut | **v9.0 `10%` (-68.8%, `0%` clean chat) / `8.3%` haircut / `1.0000` OOD AUROC** | [`paper16_law25_harmonization_receipt.json`](receipts/paper16_law25_harmonization_receipt.json) |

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
| `Organ_27_FinanceAmortization` | V18 | 646 B | `9702ba990c06` | Exact loan PMT, total interest, compound interest & NPV |
| `Organ_28_StatsBayes` | V18 | 694 B | `3d3a9befb717` | Exact nCr/nPr, Bayes posterior & descriptive statistics |
| `Organ_29_LinearAlgebra` | V19 | 755 B | `8cc2ba667a49` | Exact dot, cross, cosine, 2x2/3x3 det & matrix multiply |

---

## License & Non-Claim Policy

Released under the [MIT License](LICENSE). SymbioteOS makes strictly zero claims of biological consciousness or sentience; every epistemic state is mathematically defined, auditable, and backed by reproducible bare-metal receipts.
