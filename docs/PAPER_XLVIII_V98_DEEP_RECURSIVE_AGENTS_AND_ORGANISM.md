# Paper XLVIII: Artifact-Driven Deep Recursive Multi-Agent Architecture, Google ADK/A2A Planning & Traces, and Zero-Allocation 3D Living Organism Optimization (SymbioteOS v98.0)

**Author:** James Jackson  
**System:** SymbioteOS v98.0 (`118` Verified Organs, `53/53` SHA-256 Zero-Trust `OrganRegistry` Manifests, `47/47` Read-Only Reflex Parity, `0.0 MB` Extra Python GPU VRAM)  
**Hardware:** AMD ROG Flow Z13 (Ryzen AI MAX+ 395, Radeon 8060S 64 GB Unified VRAM, 50 TOPS XDNA 2 NPU)  
**Preregistered Pilot Receipt:** `receipts/paper48_v98_recursive_agent_pilot_receipt.json` (`12/12 PASS`, `886.86 ms`, `SHA: 434b33715b7a8bbb`)

---

## Abstract

Unstructured single-pass Chain-of-Thought generation fails silently along two orthogonal axes: (1) transient tool or solver failures compound without recovery, and (2) even when deterministic CPU organs produce exact verified numbers and Z3 formal proofs, natural-language synthesis can still introduce directional polarity reversals (for example, agreeing with an inverted vendor claim while proving the opposite theorem, or asserting `118.6 exceeds 128`) or misattribute SHA-256 hashes across simultaneous proofs.

**SymbioteOS v98.0** integrates Google's open **ADK** (`PlanReActPlanner`, `SequentialAgent`, `ParallelAgent`, `LoopAgent`, `ArtifactService`, OpenTelemetry-style span traces), **A2A** (`AgentCard`, `Task`, `Artifact`, `INPUT_REQUIRED` human approval), and **LATS** bounded counterfactual backtracking directly into the main Chat Sanctuary as **`Organ 118_RecursiveAgentOrchestrator`** (`0.0 MB` extra Python GPU VRAM). Across a preregistered 12-case bare-metal CPU pilot (`SHA: 434b33715b7a8bbb`), bounded recursive execution (`D <= 3`, `nodes <= 12`, cycle-hash guarded) achieves **`12/12 (100.0%)`** overall pass and **`5/5 (100.0%)`** recovery on backtracking and hostile-critic traps where a flat single-pass baseline scores **`0/5 (0.0%)`**. Simultaneously, we optimize `portal/organism3d.js` with a zero-allocation offscreen radial glow sprite cache (`_glowSpriteCache`), pure-GPU segmented rollback paths, and visibility-aware hidden-overlay gating (`0%` draw work while `DNA Lab` or `Token MRI` is open), while adding a Slot-1 repeat-embedding LRU cache and opt-in `PhaseAttn v3.0.1` native Vulkan KV cache hooks (`phase_q3`, `phase_q2`, `phase_e8`, up to `262,144` context) in `qwen4_client.py`.

---

## 1. Architecture: Bounded Google ADK/A2A Multi-Agent Recursion on One Local Machine

Rather than spawning unconstrained LLM loops that thrash GPU VRAM and bloat context windows, `Organ 118` separates deterministic workflow control from shared-GPU synthesis:

1. **`PlannerAgent` (`PlanReActPlanner`, Depth `D0`):** Evaluates `Organ 58`'s `evaluate_delegation_policy()` (strictly honoring explicit `"no agents"` refusals), maps prompt clauses to read-only deterministic organs (`O16-O117`), detects mutating intent, and seals a versioned **`PlanArtifact`** (`symbioteos.plan_artifact.v1`, `SHA-256`).
2. **A2A Human Approval Gate (`INPUT_REQUIRED`):** Whenever `plan_first=True` (via `/plan` or the in-chat **Plan First** toggle) or any mutating intent is detected, execution pauses cleanly and surfaces inline **Approve & Run / Cancel** controls backed by CSRF-protected `POST /api/agents/runs/<run_id>/approve`.
3. **`VerifierAgent` (`ParallelAgent`, Depth `D1`) + LATS Backtracking (`D2`):** Fans out matched read-only organs in parallel via `ThreadPoolExecutor` (`0.0 MB` VRAM) and triggers `Organ 103` automatic Z3 reflexes. Any `EXEC_FAIL` triggers bounded counterfactual backtracking (`depth + 1`, hard ceilings `MAX_DEPTH = 3`, `MAX_NODES = 12`, SHA-256 cycle guard) and seals an **`EvidenceArtifact`** outside the chat prompt.
4. **`RecursiveSolverAgent` <-> `HostileCriticAgent` (`LoopAgent`, `<= 3` iterations):** Synthesizes over a byte-immutable Slot-0 system prefix to maximize KV prefix reuse, then audits drafts through a deterministic `< 2 ms` CPU Maker-Checker exit gate combining:
   - `ProseClaimVerifier` (exact math, primality, and unit consistency),
   - `HostilePeerReviewCouncil` (default-parameter bleed and `UNVERIFIED_SHA_CITATION` grounding across multi-proof turns), and
   - `audit_premise_polarity_and_comparisons()` (`NUMERIC_COMPARISON_REVERSAL` and `PREMISE_POLARITY_REVERSAL`).
   Only when all hard checks pass (`exit_loop = True`) does `SynthesizerAgent` seal the final **`WalkthroughArtifact`** and path-sanitized **Public Trace Export** (`symbioteos.public_trace_export.v1`, stripping all OS user paths and tokens).

---

## 2. Preregistered 12-Case Bare-Metal CPU Pilot Results (`SHA: 434b33715b7a8bbb`)

Executed via `experiments/paper48_v98_recursive_agent_pilot.py` strictly on CPU (`HIP/CUDA/ROCR_VISIBLE_DEVICES="-1"`, `0.0 MB` GPU VRAM, `886.86 ms` total wall time):

| Test Group | Cases | Flat Single-Pass Baseline | Organ 118 Recursive Engine | Verified Mechanism |
| :--- | :---: | :---: | :---: | :--- |
| **Multi-Domain Parallel Plans (`O113/114/115/117`)** | `4` | N/A (unstructured) | **`4/4 (100.0%)`** | `Plan -> Evidence -> Walkthrough` 3-artifact SHA-256 chain |
| **LATS `D2` Counterfactual Backtracking** | `2` | `0/2 (0.0%)` | **`2/2 (100.0%)`** | `D1 EXEC_FAIL -> D2 BACKTRACKED -> VERIFIED` |
| **HostileCritic Maker-Checker Traps (`CR1-CR3`)** | `3` | `0/3 (0.0%)` | **`3/3 (100.0%)`** | Caught & repaired `PREMISE_POLARITY_REVERSAL`, `NUMERIC_COMPARISON_REVERSAL`, `UNVERIFIED_SHA_CITATION` |
| **Zero-Trust Governance & Public Trace Sanitization** | `3` | N/A | **`3/3 (100.0%)`** | `"no agents"` refused, mutating `INPUT_REQUIRED` gate, `<USER_HOME>` & `<REDACTED_TOKEN>` scrubbing + 5-agent A2A `AgentCard` |
| **Total Preregistered Pilot** | **`12`** | **`0/5` on traps** | **`12/12 (100.0%)`** | **`0.0 MB` GPU VRAM, `SHA: 434b33715b7a8bbb`** |

---

## 3. In-Chat Console, Zero-Allocation 3D Living Organism & Slot-0 KV Hardening

- **In-Chat Glass-Box Console (`portal/recursion_agents.js`, `recursion_agents.css`, `recursive_agent_routes.py`):** Mounts a **`Recursive`** mode pill beside `Auto | Fast | Deep`, a **`Plan First`** toggle chip, an **`Agents · Traces`** inspector drawer (`/.well-known/agent-card.json`, `/api/agents/state`, `/api/agents/artifacts/<id>`, `/api/agents/traces/<id>/public`), and live in-chat **Plan & Step Checklist Cards** with depth badges (`D0..D2`), backtrack notices, clickable Artifact pills, and 1-click sanitized **Copy Public JSON** export (`portal/index.html = 981 < 1000` lines, `server.py = 788 < 800` lines).
- **3D Living Organism Optimization (`portal/organism3d.js`, `portal/app.js`):**
  - Replaced `10+` per-frame `ctx.createRadialGradient(...)` allocations with a cached `128x128` offscreen GPU sprite atlas (`_glowSpriteCache`).
  - Eliminated remaining hot-loop `ctx.setLineDash` (`drawConstellation3D`) and `ctx.shadowBlur` (`drawAwakenFrame`).
  - Added visibility-aware zero-draw gating when `document.hidden`, `bioState.mode === 'dna_lab'`, `bioState.mode === 'token_mri'`, or non-chat tabs are active, plus `15 FPS` ambient idle pacing.
  - Wired `bio:agent_plan`, `bio:agent_span`, `bio:agent_backtrack`, and `bio:artifact_seal` onto `OrganismEventBus` to visualize live `D0/D1/D2` recursion orbits and specialist agent handoff filaments.
- **Slot-0 Prefix Protection & Opt-In `PhaseAttn` Native Vulkan KV Hook (`qwen4_client.py`):**
  - Added a 32-entry Slot-1 repeat-embedding LRU cache inside `embed_last()` to avoid redundant `POST /embedding` calls that disturb Slot-0 prefix reuse.
  - Added opt-in `SYMBIOTE_KV_K` / `SYMBIOTE_KV_V` / `SYMBIOTE_LLAMA_BIN` support (`phase_q3`, `phase_q2`, `phase_e8`, raising the context cap to `262,144` when enabled) while preserving `-ctk f16 -ctv f16 -c 32768` as the zero-regression default.

---

## 4. Epistemic Boundaries & Non-Claim Policy

SymbioteOS v98.0 is a local, deterministic-plus-neural software architecture with strictly zero claims of biological consciousness, sentience, or AGI. Bounded recursion (`D <= 3`, `nodes <= 12`) and deterministic critics catch provable math, SHA-citation, numeric-comparison, and premise-polarity errors, while open-ended judgment, external hardware anomalies, and live physical experiments still require human domain review.
