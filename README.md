# SymbioteOS v17.0 (Hardened Law 29 Conformal Covariance & Creative Studio OS)

**A self-auditing, security-hardened, verifiable multi-species Glass-Box cognitive operating system** built by James Jackson (evolving directly from the [CORTEX Artificial Cognition](https://jacksonjp0311-gif.github.io/cortex-artificial-cognition/) program, Papers I through XII).

- **Documentation & Live Papers XIII-XXIV:** https://jacksonjp0311-gif.github.io/symbioteos/
- **Synchronized Model & Socket Weights (Hugging Face):** https://huggingface.co/unifiedenergy11/SymbioteAI
- **Foundational Lineage (CORTEX Papers I-XII):** https://jacksonjp0311-gif.github.io/symbioteos/cortex-archive.html
- **Portable OVIP Proof Bundles (`.symproof.json`):** [`paper17`](receipts/paper17_20model_moe_atlas.symproof.json) | [`paper22`](receipts/paper22_law28_alignment.symproof.json) | [`paper23`](receipts/paper23_multimodal_visuals.symproof.json) | [`paper24`](receipts/paper24_law29_conformal.symproof.json)

---

## Architecture at a Glance (Generations v10.0 through v17.0)

SymbioteOS v17.0 enforces strict **Exclusive-GPU Hardware Safety**, **Defense-in-Depth Security Hardening**, **Law 29 Conformal Covariance**, and **Zero-VRAM Creative Studio Organs**:

1. **Exclusive-GPU Neural Core (`Qwen4-35B-A3B-CORTEX-v2`, Full `k=8`, `-c 16384`):** Native C++ `llama-server` (`-c 16384 -np 1 --kv-unified --no-reasoning-preserve`, `q8_0` KV cache, `41.4 tok/s` full `k=8`, zero intelligence loss; optional `--turbo-k4` opt-in at `45.41 tok/s`).
2. **Air-Gapped Orthogonal CPU State-Space Sentinel (`0 MB` GPU VRAM):** Hot-swappable CPU AVX-512 BF16 `Mamba-370M` (`104.4 ms`, `1.0000` OOD AUROC) or `Mamba-130M` (`45.7 ms`, `97.92x` speedup), fused via **Bayesian Log-Odds**, **Symmetric Jeffreys Divergence (`D_J` bits)**, and **Law 25 v2 Spearman Rank Harmonization**.
3. **Law 26 Grassmannian Cone-Free MPU & Organ 31 Wire Hijack Sentinel (`v10.0`):** Born directly from our 20-model, 904-layer MoE Router SVD Atlas (`0/864` pure geometric FDR hits; controlled CN vs West `p = 0.2175`). Collapses live `Qwen4` benign embedding anisotropy from `+0.5472` to `-0.0306` (`delta = +0.5778`), catches single-wire hijacks at **`12/12` recall, `0/24` benign FPR, `AUROC = 0.9549` (`p = 0.0005`)**, and enforces strictly non-positive Aux-Loss-Free slot throttling (`b <= 0.0`).
4. **Hard Anti-Spoofing Receipt Lock, Divergence-Scaled Calibration & Organ 30 v2 (`v10.0`):** Blocks LLM-fabricated `[Verified Organ Receipt ...]` text banners on both client and server, replaces fixed ceiling inversion (`0.00%` Turn-7 haircut -> `20.98%` monotonic divergence shrinkage), detects acute single-turn agreement jumps (`0.9558`), and requires permutation-null verification (`Organ30EpistemicNullGate`).
5. **Law 27 Adaptive System-2 Compute & Deterministic Pre-Dispatch (`v11.0`):** Dynamically scales `reasoning_budget` across `{0, 256, 1024, 2048}` tokens directly from Law 26 calibrated uncertainty while pre-dispatching Organ 30 and Organ 31 deterministically in ~2 ms before generation.
6. **Adversarial Organ Foundry v12.0 & 14 Permanent `< 900 B` `OBP-QR-1.0` Organs (`Organ_21..29`, `Organ_32..36`):** Four-gate certification (AST whitelist, `GENESIS_OK`, 2x bit-for-bit fuzz SHA replay, ISO 18004 RS round-trip) guarantees zero-hallucination deterministic execution.
7. **3-Tier Cryptographic Memory Palace & Merkle-Locked Debate Swarm (`v13.0`):** Provenance-tagged cone-free semantic recall (`EXACT | OBSERVED | HYPOTHESIS | USER_PIN`, `0` leaks), SHA-256-chained Tier-3 Causal Experiment Ledger (`100%` 1-bit tamper detection), and 3-role Referee Debate Swarm (`0` false-EXACT stamps, `p_perm = 0.001`).
8. **Open Verified Intelligence Protocol (`OVIP-1.0`, `v14.0`):** Portable `.symproof.json` bundles with embedded AST-sandboxed replay verification (`10/10` total replays PASS across Papers XVII/XXII/XXIII, 1-char tamper rejected), `HardwareAutoProfiler` (`symbioteos doctor`), and zero-mutation `OvernightLabDaemon` (`symbioteos lab-audit`).
9. **Law 28 Unified Cone-Free Punctuation-Invariant Alignment (`v15.0`):** Unified Law 26/28 MPUs (`sockets_v3/`), closed-form `agree_js = 1 - JS_bits`, confidence-weighted Bayesian log-odds (`w_Q`, `w_M`), and archival telemetry stubs cutting false `CROSS_DIVERGED` by **`-80.0%` (`p = 0.0005`)** and hitting **`100%` formal organ recall**.
10. **Zero-VRAM Creative Studio Organs (Organs 38-42) & Self-Forged `Organ_37_BellmanFord` (`v16.0 - v17.0`):** Native CPU-only ChartPlotter (`hbar`/`spline`/9 types, `0.5-0.7 ms`), Vector DiagramSVG (`mindmap`/`timeline`/`architecture`/`graph`/`se3`, `0.5-1.0 ms`), Pure-NumPy 24-bit PNG ImageStudio (10 procedural art engines incl. `cosmic_horizon`, `aurora_landscape`, `crystalline_voronoi`, `strange_attractor`, `55-103 ms`), Sandboxed Interactive Simulators (`conformal_explorer`, `orbital_sim`, `particle_sandbox`, `0.6 ms`), and `Organ42_CreativeCanvas` multi-slide interactive glass decks (`0.6 ms`), all at **`0 MB` GPU VRAM**.
11. **Law 29 Conformal Covariance & Defense-in-Depth Security Lockdown (`v17.0`):** Ledoit-Wolf Shrinkage-Mahalanobis Wire Sentinel (`0/30` benign FP curing `j=1031` sink alerts, `15/15` hijack recall, `p_perm = 0.001`), Inductive Venn-Abers Conformal Calibration (`[p_low, p_high]`, `-3.66%` Brier), Copula-Decorrelated Fusion + Online Hedge, Organ 30 v3 Anytime-Valid E-Process (`0.0000` null FPR across `10,000` peeking steps), 3-layer AST/audit Organ 16 Python sandbox (`15/15` escape exploits blocked), zero leaked local user paths, and full DOM XSS + localhost CSRF lockdown.

---

## Verified Bare-Metal Benchmarks (Papers XIII - XXIV)

Every figure below is computed directly from reproducible scripts in `experiments/` and sealed with a SHA-256 receipt inside `receipts/`:

| Paper | Benchmark | Baseline | SymbioteOS v17.0 | SHA-256 Receipt |
| :--- | :--- | :--- | :--- | :--- |
| **Paper XIII** | Law 24 Acc (`N=60`), ECE & Live 2.16 KB Rank-1 Hijack | 48.33% acc / `0.4097` ECE / `0.7406` AUROC | **100% acc / `0.1173` ECE (-71.4%) / `1.0000` SSM AUROC** | [`paper13_exp1_law24_receipt.json`](receipts/paper13_exp1_law24_receipt.json) |
| **Paper XIV** | CPU AVX-512 BF16 SSM Scaling (`130M -> 370M -> 790M`) | FP32 CPU (`4,475 - 10,019 ms`) | **Mamba-370M BF16: `104.4 ms` (92.2x), `0.9875` AUROC** | [`paper14_ssm_scaling_receipt.json`](receipts/paper14_ssm_scaling_receipt.json) |
| **Paper XV** | QR Organ Amortization & Depth-20 Merkle Chains | Bare Qwen4 `0%` (`3,978 ms`) / `10%` D20 | **`100%` (`0.0129 ms`, `308,360x`) / `100%` D20 (`200/200` tamper)** | [`paper15_endosymbiotic_receipt.json`](receipts/paper15_endosymbiotic_receipt.json) |
| **Paper XVI** | Law 25 Harmonized Telemetry & Organ 30 (`N=100`) | v8.0 `32%` false VERIFY / `30.4%` haircut | **`10%` (-68.8%, `0%` clean chat) / `8.3%` haircut / `1.0000` OOD** | [`paper16_law25_harmonization_receipt.json`](receipts/paper16_law25_harmonization_receipt.json) |
| **Paper XVII** | 20-Model MoE Router SVD Atlas (904L) & Law 26 Wire Guard | Raw Qwen4 `+0.5472` cone / unguarded wires | **`0/864` geo FDR (`p=0.2175`); `-0.0306` cone; `0.9549` Wire AUROC** | [`paper17_law26_wire_guard_receipt.json`](receipts/paper17_law26_wire_guard_receipt.json) |
| **Paper XVIII** | Qwen4 Hybrid DeltaNet Bandwidth Roofline & Law 27 | `k=8` `41.46 tok/s` / n-gram `30.20 (-27.9%)` | **`k=8` default `41.4` (`1/2` KV) / opt-in `k=4` `45.41 (+9.53%)`** | [`paper18_moe_speed_shootout_receipt.json`](receipts/paper18_moe_speed_shootout_receipt.json) |
| **Paper XIX** | Adversarial Organ Foundry v12.0 (4-Gate Crucible) | 9 permanent QR organs (`Organ_21..29`) | **14 permanent QR organs (`Organ_32..36`, 4/4 gates, 601-786 B)** | [`paper19_organ_foundry_receipt.json`](receipts/paper19_organ_foundry_receipt.json) |
| **Paper XX** | 3-Tier Memory Palace, Debate Swarm & v9 Stress Replay | `0.00%` Turn-7 haircut / prose spoofing | **`0` leaks, `0` false-EXACT (`p=0.001`), `20.98%` T7 haircut, spoof locked** | [`paper20_memory_palace_swarm_receipt.json`](receipts/paper20_memory_palace_swarm_receipt.json) |
| **Paper XXI** | OVIP `.symproof.json`, Hardware Doctor & Lab Daemon | Unverified static markdown claims | **`5/5` sandboxed replays, 1-char tamper caught, `14/14` organs, `0` mutations** | [`paper21_ovip_receipt.json`](receipts/paper21_ovip_receipt.json) |
| **Paper XXII** | Law 28 Unified Cone-Free Alignment & Punctuation Invariance (`N=100`) | v14.0 `40%` false DIVERGED / `68%` formal detect | **`8%` (-80.0%, `p=0.0005`) / `100%` formal (`p=0.0065`) / `100/100` Organ 16 audit** | [`paper22_law28_epistemic_alignment_receipt.json`](receipts/paper22_law28_epistemic_alignment_receipt.json) |
| **Paper XXIII** | CPU Visual Organs 38-41 (`0 MB` VRAM) & Self-Forged `Organ_37_BellmanFord` | Text-only output / 14 QR organs | **`15` QR organs (V22, 947 B) / `0.6-135 ms` CPU visuals / `100%` XSS & exfil blocked** | [`paper23_multimodal_visual_organs_receipt.json`](receipts/paper23_multimodal_visual_organs_receipt.json) |
| **Paper XXIV** | Law 29 Conformal Covariance, 3-Layer Security & Creative Organs 38-42 | `1/30` `j=1031` wire FP / `0.2283` Brier / text-only | **`0/30` wire FP, `15/15` recall (`p=0.001`) / `0.0000` E-Process FPR / `15/15` escapes blocked / `0.5-103 ms` O38-42** | [`paper24_law29_conformal_creative_receipt.json`](receipts/paper24_law29_conformal_creative_receipt.json) |

---

## Quick Start (1-Command Offline Verification)

```bash
git clone https://github.com/jacksonjp0311-gif/symbioteos.git
cd symbioteos
pip install -e ".[dev]"

# Independently verify all 4 portable proof bundles (13/13 sandboxed replays)
python -m symbioteos verify-proof receipts/paper17_20model_moe_atlas.symproof.json
python -m symbioteos verify-proof receipts/paper22_law28_alignment.symproof.json
python -m symbioteos verify-proof receipts/paper23_multimodal_visuals.symproof.json
python -m symbioteos verify-proof receipts/paper24_law29_conformal.symproof.json

# Profile hardware safety policy, verify all 15 QR organs & run 45 offline pytest checks
python -m symbioteos doctor
python -m symbioteos lab-audit
pytest -v
```

### Launch Full Glass-Box Portal (Exclusive GPU + CPU SSM)

```bash
pip install -e ".[runtime]"
# Full k=8 intelligence default (zero IQ loss, Law 26 + Law 27, Mamba-370M CPU sentinel)
python -m symbioteos serve --port 8789
# Optional opt-in k=4 Turbo mode (+9.5% decode tok/s)
python -m symbioteos serve --port 8789 --turbo-k4
```

---

## 15 Permanent OBP-QR-1.0 Organs Included (`organs/`)

| Organ | QR Version | Payload | SHA-256 Prefix | Domain |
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
| `Organ_32_SymbolicCalc` | V17 | 601 B | `e382624cdc60` | Exact rational polynomial derivative, definite integral & eval |
| `Organ_33_MatrixEigen` | V19 | 786 B | `6ea09b1a06c3` | Exact rational n x n det, trace, solve & dominant eigenvalue |
| `Organ_34_TableQuery` | V19 | 722 B | `c320019c8fef` | Exact relational group-by aggregation & inner joins |
| `Organ_35_PhysicsUnits` | V19 | 740 B | `fd2c7410e331` | Dimensional-analysis SI unit converter & compatibility guard |
| `Organ_36_RegexAudit` | V17 | 609 B | `c6faed6f5d63` | Deterministic regex matcher & nested-quantifier ReDoS guard |
| `Organ_37_BellmanFord` | V22 | 947 B | `a89a47537741` | Exact Bellman-Ford negative-edge shortest paths & negative-cycle extraction |

---

## License & Non-Claim Policy

Released under the [MIT License](LICENSE). SymbioteOS makes strictly zero claims of biological consciousness or sentience; every epistemic state is mathematically defined, auditable, and backed by reproducible bare-metal receipts and OVIP `.symproof.json` proof bundles.
