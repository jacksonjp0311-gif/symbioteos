<div align="center">

<img src="docs/assets/symbioteos_v76_hero.jpg" alt="SymbioteOS v117.0 Glass-Box Tri-Species Cognitive Operating System" width="100%" style="border-radius: 14px;" />

# SymbioteOS

### Local Glass-Box Tri-Species Cognitive OS (`GPU + CPU + NPU`), 124 Formally Verified Organs & Adversarial 2-Round Scientific Discovery Lab

**A local, auditable cognitive operating system where deterministic CPU solvers, Z3 SMT theorem proving, read-only SQL over 12 local scientific domains, and sandboxed Python falsification govern neural generation at `0.0 MB` extra Python GPU VRAM.**

[![Version](https://img.shields.io/badge/SymbioteOS-v117.0.0-00f5c4?style=for-the-badge&labelColor=0b1322)](pyproject.toml)
[![Organs](https://img.shields.io/badge/Verified_Organs-124_Deterministic-38bdf8?style=for-the-badge&labelColor=0b1322)](symbioteos/core/)
[![Manifests](https://img.shields.io/badge/Zero--Trust_Manifests-59_SHA--256-a78bfa?style=for-the-badge&labelColor=0b1322)](symbioteos/core/organ_manifests/)
[![CPU Tests](https://img.shields.io/badge/CPU_Tests-569%2F569_Passing-00ff9d?style=for-the-badge&labelColor=0b1322)](tests/)
[![OVIP Proofs](https://img.shields.io/badge/OVIP_Bundles-37%2F37_(135_Replays)-10b981?style=for-the-badge&labelColor=0b1322)](receipts/)
[![Security Gate](https://img.shields.io/badge/Security_Gate-0_Findings-fbbf24?style=for-the-badge&labelColor=0b1322)](scripts/security_release_gate.py)
[![License](https://img.shields.io/badge/License-MIT-64748b?style=for-the-badge&labelColor=0b1322)](LICENSE)

[Quick Start](#quick-start) · [Architecture](#architecture) · [Key Capabilities](#key-capabilities-v1170) · [Repository Layout](#repository-layout) · [Build an Organ](CONTRIBUTING.md) · [Security Model](SECURITY.md) · [Live Papers & Docs](https://jacksonjp0311-gif.github.io/symbioteos/) · [Hugging Face](https://huggingface.co/unifiedenergy11/SymbioteAI)

</div>

---

## Why SymbioteOS?

Most AI tooling wraps a stateless LLM with unverified tool calls and hopes math, citations, and physical constraints hold up. **SymbioteOS** flips that control loop on a single local workstation (tested on AMD ROG Flow Z13: 64 GB unified VRAM Radeon 8060S GPU, Ryzen AI MAX+ 395 CPU, 50 TOPS XDNA 2 NPU):

1. **Tri-Species Heterogeneous Execution (`0.0 MB` Extra Python GPU VRAM):**
   - **GPU Backbone (Exclusive Owner via native `llama-server`):** `PhaseQwen4-35B-A3B` (`DFlash-2` speculative drafting + PhaseAttn KV up to `131K - 1M` tokens), with adaptive multi-backbone support for `PhaseGlimmer-30B`, `PhaseGemma4-26B-A4B`, and stock F16 GGUFs.
   - **CPU Orthogonal Sentinel & 124 Specialist Organs:** `Mamba-370M` pure SSM witness (`BF16`, `0 MB` GPU VRAM) + `124` deterministic pure-CPU verification organs (`Z3` SMT, `SymPy`, `RDKit`, `SciPy`, `CoolProp`, `Organ 16` sandboxed Python, `Organ 123` read-only SQL, `Organ 124` algorithmic solver).
   - **Decoupled NPU / Local Sidecar:** `384-d` Hybrid RAG (`Organ 65`), offline Whisper STT, and independent third-witness sheaf telemetry.
2. **Proof-Carrying Epistemic Discipline:**
   Every output separates verified receipts from open speculation:
   - `[PROVEN_BOUND]` (Z3 `PROVEN_UNSAT` & `Organ 16` / `Organ 124` assertion-checked sandbox execution)
   - `[SILICON_TELEMETRY]` (live Engine v14/v15 `PHASEATTN_DIAG_FILE` bare-metal router entropy & LSE readout)
   - `[LOCAL_DB_SCREEN]` (read-only SQLite screening over `OrganDBHub`, explicitly NOT wet-lab or clinical proof)
   - `[CPU_SIMULATION]` / `[NOVEL_SYNTHESIS_HYPOTHESIS]` / `[FALSIFIED_IN_SANDBOX]`
3. **Zero-Trust Security by Construction:**
   `59` SHA-256-sealed organ manifests, `Organ 16` 4-layer AST + `sys.addaudithook` sandbox, `Organ 123` fail-closed `mode=ro` SQL firewall, 10-Gate Z3 Sleep Fortress with Human Sovereignty Lock, localhost CSRF + CSP lockdown, and `0` security findings across `665` scanned files.

---

## Quick Start

### 1. Offline Pure-CPU Install & Verification (60 Seconds, No GPU Required)

```bash
git clone https://github.com/jacksonjp0311-gif/symbioteos.git
cd symbioteos
pip install -e ".[dev]"

# Verify portable OVIP proof bundles & deterministic sandboxed replays
python -m symbioteos.cli verify-proof receipts/paper57_v50_polymath_discovery_engine.symproof.json

# Run the full security & OVIP release gate (665 files, 37/37 bundles, 135/135 replays)
python scripts/security_release_gate.py

# Run deterministic pure-CPU tests (on Windows ROCm set HIP/CUDA/ROCR_VISIBLE_DEVICES=-1)
pytest -q tests/test_v117_0_adversarial_two_round_discovery.py tests/test_v116_0_autonomous_discovery_and_velocity.py
```

On Windows PowerShell 5.1 (keeping Python strictly at `0.0 MB` GPU VRAM):
```powershell
$env:HIP_VISIBLE_DEVICES='-1'; $env:CUDA_VISIBLE_DEVICES='-1'; $env:ROCR_VISIBLE_DEVICES='-1'
pytest -q tests/test_v117_0_adversarial_two_round_discovery.py
```

### 2. Launch the Local Glass-Box Portal

```bash
pip install -e ".[runtime]"

# Default auto-detected profile (PhaseQwen4 Engine v6.0 if present, else clean Stock F16 fallback)
python -m symbioteos serve --port 8789
```

Then open **`http://127.0.0.1:8789`** in your browser (or launch the native frameless desktop shell via `python -m symbioteos.desktop_launcher`).

#### Runtime Model Profiles

| Environment Profile | Command Example | Use Case |
| :--- | :--- | :--- |
| `phase_qwen4` | `SYMBIOTE_MODEL_PROFILE=phase_qwen4 SYMBIOTE_CTX_SIZE=131072 python -m symbioteos serve` | 131K - 1M compressed `phase_q2/phase_e8` KV + DFlash-2 |
| `phase_qwen4_extreme` | `SYMBIOTE_MODEL_PROFILE=phase_qwen4_extreme SYMBIOTE_CTX_SIZE=1048576 python -m symbioteos serve` | Ultra-dense `1.125b` `phase_e8` 1M horizon (`1.61 GiB` KV) |
| `phase_glimmer_30b` | `SYMBIOTE_MODEL_PROFILE=phase_glimmer_30b python -m symbioteos serve` | `Muse-Glimmer-1.5-30B + DFlash-2` (`spec_n_max=8`, adaptive Slot-1) |
| `low_vram_ssd` | `SYMBIOTE_MODEL_PROFILE=low_vram_ssd python -m symbioteos serve` | 8 - 16 GB GPU laptops (mmap + MoE CPU offload) |
| `stock` | `SYMBIOTE_MODEL_PROFILE=stock python -m symbioteos serve` | Uncompressed F16 stock `llama-server` baseline |

### 3. Optional Local Scientific Databases & 3D Proteomics (Outside Git)

Tier-1 curated scientific tables initialize automatically at boot inside `%LOCALAPPDATA%\SymbioteOS\databases` (`~/.local/share/symbioteos/databases` on Linux/macOS). To grow your local open-science index (SuperCon, UniProt/ClinVar, ChEMBL/IUPHAR, OpenWorm, MATPOWER, IAEA/NIST AME2020, OEIS, Mathlib) or wire an optional local Foldseek DB:

```bash
# Ingest optional open-science Tier-2 packs (disk-quota guarded outside Git)
python scripts/ingest_local_db.py --help

# Optional GPL-safe local Foldseek setup for Organ 116 3D proteomics
cat docs/FOLDSEEK_SETUP.md
```

---

## Key Capabilities (`v117.0`)

| Subsystem | Core Modules | Verified Capabilities |
| :--- | :--- | :--- |
| **Adversarial 2-Round Scientific Discovery Lab (`/discover`, Papers LXVI - LXVII)** | [`autonomous_discovery_loop.py`](symbioteos/core/autonomous_discovery_loop.py), [`discovery_lab.js`](symbioteos/portal/discovery_lab.js), [`recursive_agent_routes.py`](symbioteos/recursive_agent_routes.py) | Stage-0 empirical data-shape peek (`< 15 ms` isolated, eliminating filter confounds) -> `Organ 123` LLM-authored read-only SQL (1-shot syntax repair) -> strict **Proposer (Pass 2A) vs. Hostile Experimentalist (Pass 2B)** separation over SymbioteOS-injected `ROWS_BY_LABEL` with static Anti-Collusion AST auditing + `Organ 16` execution -> residual-driven Round-2 confound steering -> hash-chained `discovery_notebook.jsonl` + survivor-only RAG promotion + Alienware Discovery Cockpit UI. |
| **Autonomous Algorithmic Solver & Read-Only SQL (`Organs 123 - 124`, Papers LXII & LXV)** | [`organ123_sql_science_analyst.py`](symbioteos/core/organ123_sql_science_analyst.py), [`organ124_algorithmic_solver.py`](symbioteos/core/organ124_algorithmic_solver.py), [`organ_db_hub.py`](symbioteos/core/organ_db_hub.py) | `Organ 124` executes arbitrary Matrix-Chain DP (with brute-force cross-check & step-by-step arithmetic breakdown), Weighted Interval DP, Bellman-Ford negative cycles, 2D Convex Hull, `4/n` Egyptian fractions, and Layer-B LLM-synthesized self-testing Python inside `Organ 16`. `Organ 123` runs AST-firewalled `SELECT`/`WITH` SQLite queries (`mode=ro`, `1,500 ms` timeout, 50-row cap) across 12 scientific domains. |
| **Live Bare-Metal Silicon Neurophysics & Zero-Overlap Benchmarks (Papers LXIII - LXIV)** | [`silicon_neurophysics_bridge.py`](symbioteos/core/silicon_neurophysics_bridge.py), [`anomic_decoupling_firewall.py`](symbioteos/core/anomic_decoupling_firewall.py), [`heldout_generalization_crucible.py`](symbioteos/core/heldout_generalization_crucible.py), [`symbiote_iq_crucible.py`](symbioteos/core/symbiote_iq_crucible.py) | Reads native Engine v14/v15 `PHASEATTN_DIAG_FILE` NDJSON (`NATIVE_SILICON_DIAG_FILE`), normalizes 256-expert Qwen4 router entropy (`router_surprise_z`, `CALM_ROUTING`), emits Chunk-#1 `silicon_neurophysics_prefill` SSE, runs Law XX Anomic Decoupling Firewall + 4-Cell Sheaf, and grades longitudinal generalization on locked `SymbioteIQ-20` (`20/20`) and zero-overlap `HeldOutCrucible-15` (`15/15` CPU, `14/15` live silicon baseline). |
| **Closed-Loop Recursive Agents & Hostile Critic (Papers XLVIII - LII, LVII)** | [`recursive_agent_engine.py`](symbioteos/core/recursive_agent_engine.py), [`novel_equation_auditor.py`](symbioteos/core/novel_equation_auditor.py), [`receipt_polarity_guard.py`](symbioteos/core/receipt_polarity_guard.py), [`experience_antibody_compiler.py`](symbioteos/core/experience_antibody_compiler.py) | Bounded ADK/A2A (`/.well-known/agent-card.json`) planning (`D <= 3`), parallel Hop-0 council + simultaneous Z3 formal proof reflexes, pre-generation formula & citation trap audits, `EFFICIENCY_DENOMINATOR_SINGULARITY` + `CAPACITY_DENOMINATOR_SINGULARITY` + `CHARGE_NEGATION_TYPO` guards, surgical D2 patching, and `< 2 ms` pre-flight Experience Antibodies. |
| **Proof-Carrying Adaptive Output Studio & Alienware UI (Papers LVIII, LX, LXVII)** | [`adaptive_visual_compiler.py`](symbioteos/core/adaptive_visual_compiler.py), [`adaptive_canvas.js`](symbioteos/portal/adaptive_canvas.js), [`app.js`](symbioteos/portal/app.js), [`dnalab.js`](symbioteos/portal/dnalab.js), [`organism3d.js`](symbioteos/portal/organism3d.js) | 100% offline KaTeX math + SymPy verification, Mermaid native-SVG diagrams, sortable proof-carrying receipt tables (`.CSV` export), interactive physics/quorum sims, split-pane Co-Edit/Diff Canvas, offline dual-voice audio briefings, Alienware bottom Copy/Fork/Share/`.MD` turn action dock, 3D Organism, and Alienware DNA Lab. |
| **Polymath Science, Engineering, Proteomics & Photonic 8K (`Organs 73 - 122`)** | [`organ102_formal_proof_kernel.py`](symbioteos/core/organ102_formal_proof_kernel.py), [`organ106_genomics_rna_lab.py`](symbioteos/core/organ106_genomics_rna_lab.py) .. [`organ122_energy_grid_climate_physics_lab.py`](symbioteos/core/organ122_energy_grid_climate_physics_lab.py), [`imagine_engine/`](symbioteos/imagine_engine/) | Z3 SMT formal kernel, IUPAC chemistry/isotopes, QuTiP quantum, RNA pseudoknots & CRISPR base-editing, Simplicial Hodge topology (`beta_0 = 1`, `0` orphans), EE/circuits, clinical PK/PD & GHK bioelectricity, LQR/Kalman/aerospace, ML-KEM PQC & PBFT, Cauchy/von Mises/Carnot, quant risk/VCG, 3D protein RMSD/TM-score/Foldseek bridge, Phase Memory lattice codec, and Photonic Apex 8K (`u + v`). |

---

## Architecture

<div align="center">
  <img src="docs/assets/symbioteos_v80_architecture.svg" alt="SymbioteOS Tri-Species Closed-Loop Architecture" width="100%" />
</div>

### Core Control Loop (Per Turn)

```text
User Prompt / /discover
  |-- Stage 0: Organ 47 Input Guard + Pre-Gen Formula/Citation Audit + Experience Antibodies (< 2 ms CPU)
  |-- Tri-Species Sensing (Parallel):
  |     [GPU Qwen4 Slot-1 2048-d] + [CPU Mamba-370M L46 BF16] + [XDNA 2 NPU 384-d RAG]
  |     -> Cellular Sheaf H^0/H^1 + Venn-Abers Conformal Calibration + 4-Axis Wilson-Loop Tensor
  |-- Hop-0 Parallel Specialist Council (Pure CPU, 0.0 MB GPU VRAM):
  |     Organ 102 (Z3) + Organ 123 (RO SQL) + Organ 124 (Organ 16 DP/Graph) + OrganDBHub + Domain Labs
  |-- Grounded Synthesis + Proof-Carrying Visual Compilation (Zero-Token Receipt Charts/Tables/Sims)
  |-- Closed-Loop Hostile Critic & Polarity Homeostasis (Math / SHA / Equation / Polarity / Citation)
  |-- SHA-256 Merkle DAG Seal + Alienware Turn Action Dock (Copy / Fork / Share / .MD)
```

---

## Repository Layout

```text
symbioteos/
  __init__.py                  # Package version (117.0.0)
  server.py                    # Slim (< 800 lines) ASGI/HTTP server & dual-species boot
  chat_orchestrator.py         # Multi-hop SSE turn orchestrator & streaming loop
  orchestrator_prompt.py       # Turn prompt assembly, Science Vault recall & pre-gen trap audits
  orchestrator_recursive.py    # Recursive ADK/A2A + /discover streaming execution
  qwen4_client.py              # Exclusive-GPU llama-server manager, Slot-1 adaptive guard & diagnostics
  http_routes.py               # Localhost CSRF/CSP API & jailed /static/ asset serving
  recursive_agent_routes.py    # A2A AgentCard, Discovery Lab, Crucible, Neurophysics & MMU APIs
  organ_dispatcher.py          # Zero-Trust OrganRegistry & native organ execution router
  desktop_launcher.py          # Frameless Windows/cross-platform desktop launcher
  core/                        # 124 deterministic pure-CPU organs, Z3 proofs, Discovery Lab, DB Hub
    organ_manifests/           # 59 SHA-256-sealed Zero-Trust organ manifests
  imagine_engine/              # Photonic Apex 4K/8K Vulkan diffusion & optics pipeline
  portal/                      # Offline Alienware UI (HTML, CSS, JS, Canvas, DNA Lab, Discovery Lab)
tests/                         # 569 pure-CPU deterministic tests (0.0 MB GPU VRAM)
scripts/                       # Security release gate, DB ingestor, Foldseek & crucible runners
experiments/                   # Reproducible pilot & receipt sealing scripts (Papers XIII - LXVII)
receipts/                      # 125 SHA-256 receipts & 37 portable OVIP .symproof.json bundles
docs/                          # Papers XIII - LXVII (Markdown + GitHub Pages HTML) & setup guides
```

---

## Recent Research Papers & Cryptographic Receipts (`Papers LVIII - LXVII`)

Full GitHub Pages index: **https://jacksonjp0311-gif.github.io/symbioteos/**

| Paper & Version | Milestone | Document & Sealed Receipt |
| :--- | :--- | :--- |
| **Paper LXVII (`v117.0`)** | Adversarial 2-Round Scientific Discovery Lab, Stage-0 Schema Peek, Proposer vs. Hostile Experimentalist over Injected `ROWS` & Alienware Discovery Cockpit | [Markdown](docs/PAPER_LXVII_V117_ADVERSARIAL_DISCOVERY.md) · [Receipt](receipts/paper67_v117_adversarial_discovery_receipt.json) (`6/6 PASS`, `SHA: 6a7ea0768664cc82`) |
| **Paper LXVI (`v116.0`)** | Autonomous Scientific Discovery Loop (`/discover`), Zero-Backtrack `Organ 124` Breakdowns & Adaptive Multi-Backbone Slot-1 Guard | [Markdown](docs/PAPER_LXVI_V116_AUTONOMOUS_DISCOVERY.md) · [Receipt](receipts/paper66_v116_autonomous_discovery_receipt.json) (`6/6 PASS`, `SHA: 7b20cd86330ebeff`) |
| **Paper LXV (`v115.0`)** | `Organ 124` Algorithmic Synthesis Solver (`14/15` live `HeldOutCrucible-15`), Chunk-#1 Silicon Interrupt & `PhaseGlimmer-30B + DFlash-2` Readiness | [Markdown](docs/PAPER_LXV_V115_ALGORITHMIC_EXEC_AND_TOKEN1.md) · [Receipt](receipts/paper65_v115_algorithmic_exec_and_token1_receipt.json) (`6/6 PASS`, `SHA: 5e26fe8329011540`) |
| **Paper LXIV (`v114.0`)** | Live Bare-Metal Silicon Neurophysics Bridge, Reply-Density Velocity Dial & Zero-Overlap `HeldOutCrucible-15` | [Markdown](docs/PAPER_LXIV_V114_CLOSING_THREE_CEILINGS.md) · [Receipt](receipts/paper64_v114_closing_three_ceilings_receipt.json) (`6/6 PASS`, `SHA: d89189634140b0b6`) |
| **Paper LXIII (`v113.0`)** | Neurophysics Velocity Engine, Law XX Anomic Decoupling Firewall, 4-Cell Sheaf & `SymbioteIQ-24` | [Markdown](docs/PAPER_LXIII_V113_NEUROPHYSICS_VELOCITY.md) · [Receipt](receipts/paper63_v113_neurophysics_velocity_receipt.json) |
| **Paper LXII (`v112.0`)** | Compounding Intelligence: Pre-Flight Antibodies, `Organ 123` Read-Only SQL & Locked `SymbioteIQ-20` Crucible | [Markdown](docs/PAPER_LXII_V112_COMPOUNDING_INTELLIGENCE.md) · [Receipt](receipts/paper62_v112_compounding_intelligence_receipt.json) |
| **Paper LXI (`v111.0`)** | Open Science Knowledge Fabric (`OrganDBHub` 12 Domains: Bioelectric, Connectome, MATPOWER, AME2020, SuperCon) | [Markdown](docs/PAPER_LXI_V111_OPEN_SCIENCE_KNOWLEDGE_FABRIC.md) · [Receipt](receipts/paper61_v111_open_science_knowledge_fabric_receipt.json) |
| **Paper LX (`v110.0`)** | Universal Proof-Carrying Output Studio (13 Offline Primitives, Co-Edit/Diff Canvas, RDKit Chem & Dual-Voice Audio) | [Markdown](docs/PAPER_LX_V110_UNIVERSAL_PROOF_CARRYING_OUTPUT_STUDIO.md) · [Receipt](receipts/paper60_v110_universal_output_studio_receipt.json) |
| **Paper LIX (`v109.0`)** | Neurophysics Control (Laws XI - XV), Specific-Heat `C_V` Thermometer & Commutative Mind MMU | [Markdown](docs/PAPER_LIX_V109_NEUROPHYSICS_CONTROL_AND_COMMUTATIVE_MINDS.md) · [Receipt](receipts/paper59_v109_neurophysics_control_receipt.json) |
| **Paper LVIII (`v108.0`)** | Proof-Carrying Adaptive Output Studio, Offline KaTeX/Mermaid & SymPy Sign-Flip Auditor | [Markdown](docs/PAPER_LVIII_V108_PROOF_CARRYING_ADAPTIVE_OUTPUT_STUDIO.md) · [Receipt](receipts/paper58_v108_adaptive_output_studio_receipt.json) |

<details>
<summary><strong>Expand Earlier Milestones (Papers XLVIII - LVII & Foundational Companion Repositories)</strong></summary>

- **Paper LVII (`v107.0`):** [Morphogenetic Homeostasis, Frozen-Organ Routing & Operational Cognitive Light Cones](docs/PAPER_LVII_V107_MORPHOGENETIC_HOMEOSTASIS_AND_LIGHT_CONE.md)
- **Paper LVI (`v106.0`):** [Engine v10 Cognitive Immune Loops & Science Vault Recall](docs/PAPER_LVI_V106_ENGINE_V10_COGNITIVE_IMMUNE_AND_LOOPS.md)
- **Paper LV (`v105.0`):** [Residual-Driven Abductive Discovery & Growing Local DB Hub](docs/PAPER_LV_V105_ABDUCTIVE_DISCOVERY_AND_LOCAL_DB_HUB.md)
- **Paper LIV (`v104.0`):** [Adaptive Trajectory Buffering & Verified Knowledge Compiler](docs/PAPER_LIV_V104_ADAPTIVE_TRAJECTORY_AND_KNOWLEDGE_COMPILER.md)
- **Paper LIII (`v103.0`):** [Cognitive MMU & Emergent Swarm Coordinator](docs/PAPER_LIII_V103_COGNITIVE_MMU_AND_EMERGENT_SWARM.md)
- **Paper LII (`v102.0`):** [Phase Memory Physics & Zero-Lag Sanctuary](docs/PAPER_LII_V102_PHASE_MEMORY_PHYSICS_AND_ZERO_LAG.md)
- **Paper LI (`v101.0`):** [Self-Refuting Frontier Intelligence Engine (`Organs 119 - 122`)](docs/PAPER_LI_V101_SELF_REFUTING_FRONTIER_ENGINE.md)
- **Paper L (`v100.0`):** [Closed-Loop Self-Auditing Novel-Equation Critic](docs/PAPER_L_V100_CLOSED_LOOP_SELF_AUDITING_CO_RESEARCHER.md)
- **Paper XLIX (`v99.0`):** [Shared-Hippocampus `PHPKT001` Crystal Bridge](docs/PAPER_XLIX_V99_SHARED_HIPPOCAMPUS_COGNITIVE_OS.md)
- **Paper XLVIII (`v98.0`):** [Deep Recursive Multi-Agent Architecture (`Organ 118`)](docs/PAPER_XLVIII_V98_DEEP_RECURSIVE_AGENTS_AND_ORGANISM.md)
- **Companion Ecosystem:** [PhaseAttn](https://github.com/jacksonjp0311-gif/phase-attn) · [Photonic Apex](https://github.com/jacksonjp0311-gif/photonic-apex) · [CORTEX Artificial Cognition](https://github.com/jacksonjp0311-gif/cortex-artificial-cognition) · [Hugging Face SymbioteAI](https://huggingface.co/unifiedenergy11/SymbioteAI)

</details>

---

## Contributing & Security

- **Building New Organs or PRs:** See [CONTRIBUTING.md](CONTRIBUTING.md) for the Zero-Trust Organ checklist, Exclusive-GPU CPU testing laws, and mandatory release gates.
- **Security Policy & Threat Model:** See [SECURITY.md](SECURITY.md) for sandbox invariants, read-only SQL/reflex whitelists, and vulnerability reporting.
- **License:** [MIT](LICENSE)
