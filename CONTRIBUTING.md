# Contributing to SymbioteOS

Thank you for building on **SymbioteOS**. This guide covers the local development setup, the Zero-Trust Organ contract, and the deterministic quality gates required before any pull request or release.

---

## 1. Development Environment & Exclusive-GPU Safety Law

SymbioteOS runs a strict single-GPU-owner architecture: native `llama-server` owns the GPU exclusively, while **all Python tests, verification organs, and release gates MUST execute strictly on CPU (`0.0 MB` extra Python GPU VRAM)**.

```bash
git clone https://github.com/jacksonjp0311-gif/symbioteos.git
cd symbioteos
pip install -e ".[dev]"
```

On Windows ROCm/CUDA systems, always export `"-1"` (not empty string) for CPU test runs:

```powershell
$env:HIP_VISIBLE_DEVICES='-1'
$env:CUDA_VISIBLE_DEVICES='-1'
$env:ROCR_VISIBLE_DEVICES='-1'
pytest -q
```

---

## 2. How to Add a New Zero-Trust Deterministic Organ

1. **Implement pure-CPU solver in `symbioteos/core/`:**
   - Keep `gpu_vram_mb: 0.0` and return structured JSON dicts with `ok`, `organ`, `verifier_status` (`EXACT_VERIFIED` or `EXEC_FAIL`), `exact_value`, `summary`, and SHA-256 provenance (`proof_sha256`, `proof_sha16`).
   - Tag empirical database screens `[LOCAL_DB_SCREEN]`, formal Z3/sandbox bounds `[PROVEN_BOUND]`, and unverified proposals `[NOVEL_SYNTHESIS_HYPOTHESIS]`.
2. **Generate a SHA-256 Zero-Trust Organ Manifest in `symbioteos/core/organ_manifests/`:**
   - Every organ added to `READONLY_REFLEX_ORGANS` in `symbioteos/core/organ103_bio_network.py` MUST have a matching manifest JSON sealed via `compute_manifest_digest` from `symbioteos/core/organ_registry.py`.
   - Maintain `Organ 108` connectome cohesion (`beta_0 == 1`, `0` orphan organs).
3. **Wire dispatch and routing cleanly:**
   - Register in `symbioteos/organ_dispatcher.py`, `symbioteos/core/organ103_bio_network.py`, and (if Hop-0 eligible) `symbioteos/core/law35_mti_interruption.py`.
   - Keep `symbioteos/server.py < 800` lines, `symbioteos/portal/index.html < 1000` lines, `symbioteos/chat_orchestrator.py <= 2550` lines, and `CORE_STATIC_SYSTEM_PROMPT <= 800` estimated tokens.
4. **Add pure-CPU tests in `tests/`:**
   - Verify both positive deterministic proofs and adversarial failure/rejection cases with zero network dependency.

---

## 3. Mandatory Pre-Commit Quality & Security Gates

Run all four checks before opening a PR:

```bash
# 1. Pure-CPU unit & regression suite
pytest -q

# 2. Full security & OVIP proof-bundle gate (must report 0 findings)
python scripts/security_release_gate.py

# 3. Portal JavaScript syntax check
node --check symbioteos/portal/app.js
node --check symbioteos/portal/adaptive_canvas.js
node --check symbioteos/portal/discovery_lab.js

# 4. OVIP portable proof replay check
python -m symbioteos.cli verify-proof receipts/paper57_v50_polymath_discovery_engine.symproof.json
```

---

## 4. Style & Provenance Hygiene

- Keep user-local databases (`%LOCALAPPDATA%\SymbioteOS\databases`), logs, weights (`.gguf`, `.safetensors`), and scratch files strictly outside Git.
- Never commit hardcoded API tokens, credentials, or personal machine file paths.
- Use plain ASCII punctuation (`-`, `:`, `,`) rather than typographic em/en dashes (`U+2014`, `U+2013`) across code, UI copy, and docs.
- Never fabricate receipts, metrics, or benchmark outcomes; every published figure must come from a reproducible script in `experiments/` or `tests/`.
