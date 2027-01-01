# Paper LXVII: SymbioteOS v117.0 Adversarial 2-Round Scientific Discovery Lab, Stage-0 Empirical Schema-Peek Anti-Confounding & Alienware Discovery Cockpit

**Version:** SymbioteOS `v117.0.0` (124 Organs + Adversarial 2-Round Discovery Engine, 36 Science Vault Packs)  
**Hardware:** ASUS ROG Flow Z13 (AMD Ryzen AI MAX+ 395, Radeon 8060S Exclusive GPU, 50 TOPS XDNA 2 NPU, 64 GB VRAM / 64 GB OS RAM)  
**GPU Overhead:** `0.0 MB` extra Python GPU VRAM (strictly pure-CPU `Organ 123` read-only SQLite, AST anti-collusion auditing, `Organ 16` isolated sandbox execution, `NovelEquationAuditor`, `Organ 47`, and Z3 SMT)  
**Sealed Receipt:** `receipts/paper67_v117_adversarial_discovery_receipt.json` (`6/6 PASS`, `SHA-16: 6a7ea0768664cc82`)

---

## Abstract

SymbioteOS `v117.0` directly closes the three empirical scientific failure modes exposed by `v116.0`'s first live Radeon 8060S discovery run (`disc_1798824064_f1eb9d8d`):

1. **Stage-0 Empirical Data-Shape Peek (`< 15 ms` CPU, `_stage0_schema_peek`):**
   - Before Qwen4 writes any SQL, inspects exact row counts, distinct categorical values, and 3 sample rows from topic-relevant `OrganDBHub` tables (`6.46 ms` measured in pilot) and injects deterministic Filter Hygiene Hints (such as filtering non-cuprates on `formula NOT LIKE '%Cu%' AND formula NOT LIKE '%Fe%'` instead of `category`), eliminating blind filter confounding.
2. **Strict Proposer vs. Hostile Experimentalist Separation + Injected `ROWS_BY_LABEL` + Anti-Collusion AST Audit (`audit_kill_test_script`):**
   - **Pass 2A (Proposer Only):** Emits concrete falsifiable hypotheses (`H1`, `H2`, and Round-2 `H3`) with ZERO test code.
   - **Pass 2B (Hostile Experimentalist):** Separate zero-loyalty adversarial pass writing a pure-Python kill-test operating exclusively over SymbioteOS-injected read-only globals `ROWS_BY_LABEL` and `ALL_ROWS` (eliminating invented sigmas or self-written soft passes).
   - **Static Anti-Collusion AST Audit:** Rejects any kill-test script that ignores injected rows, attempts to overwrite `ALL_ROWS`/`ROWS_BY_LABEL`, omits `assert`, or lacks an empirical conditional branch, triggering 1-shot hostile repair before `Organ 16` execution.
3. **Residual-Driven 2-Round Iterative Discovery Loop (`max_rounds = 2` default):**
   - Deterministically detects Cu/Fe formula leakage (`CONFOUND_CUPRATE_LEAKAGE`), `> 80%` zero-filled metadata columns (`CONFOUND_ZERO_METADATA_COL`), and Hostile Experimentalist confounds; whenever Round 1 kills a hypothesis, catches a confound, or leaves `<= 1` survivor, Round 2 automatically steers targeted follow-up `Organ 123` SQL and a refined `H3` hostile kill-test before sealing the full multi-round trace into hash-chained `discovery_notebook.jsonl`.
4. **Alienware Discovery Lab Cockpit (`portal/discovery_lab.js` + `portal/discovery_lab.css`):**
   - DOM-safe (`createElement` + `textContent`, zero raw HTML injection) Organ Lab panel surfacing live mission launch (1 or 2 rounds, Live Qwen4 or Pure-CPU mode), hash-chain integrity pill, confound strips, expandable SQL and `Organ 16` script viewers, and 1-click survivor-only promotion into `Organ 65` Hybrid RAG while keeping `portal/index.html = 993 < 1000`.

---

## 1. Verified Paper LXVII Pilot Scorecard (`6/6 PASS`, `SHA-16: 6a7ea0768664cc82`)

| Pilot Check | Status | Verified Cryptographic & Quantitative Evidence |
| :--- | :--- | :--- |
| Check 1: Stage-0 Schema Peek & Confound Detector | `PASS` | `6.46 ms` peek, `formula NOT LIKE '%Cu%'` hygiene hint, `CONFOUND_CUPRATE_LEAKAGE` & `CONFOUND_ZERO_METADATA_COL` caught |
| Check 2: Static Anti-Collusion AST Audit | `PASS` | Blocked hardcoded `'SURVIVED'` + `ALL_ROWS` overwrite; approved empirical `ALL_ROWS` + `assert` + conditional branch |
| Check 3: Residual-Driven 2-Round Adversarial Loop & Notebook | `PASS` | `2` rounds, `3` SQL OK, `2` survived + `1` falsified (`SHA-16: 1b3b5e208d70380a`), `proposer_falsifier_separated=True`, `injected_rows_verified=True`, chain verified |
| Check 4: Alienware Discovery Lab Cockpit UI | `PASS` | `discovery_lab.js` + `discovery_lab.css`, `node --check` exit `0`, zero raw HTML injection, zero AI dashes, mounted in `index.html` |
| Check 5: `HeldOutCrucible-15` + `SymbioteIQ-20/24` Zero-Regression | `PASS` | `15/15` (`SHA-16: 81ed78362c42c178`), `20/20` (`SHA-16: 3933caa6e02d9742`), `24/24` extended |
| Check 6: Hard Budgets, `117.0.0` Alignment & Vault Pack #36 | `PASS` | `version=117.0.0`, `server.py=788 < 800`, `index.html=993 < 1000`, `chat_orchestrator.py=2535 <= 2550`, `514.8 <= 800` prompt tokens, `36` Vault packs |

---

## 2. Strict Epistemic Boundary

Separating Proposer from Hostile Experimentalist over SymbioteOS-injected `ROWS_BY_LABEL` removes self-test collusion and silent SQL filter confounds, yet surviving hypotheses remain strictly tagged `[LOCAL_DB_SCREEN]`, `[CPU_SIMULATION]`, and `[NOVEL_SYNTHESIS_HYPOTHESIS]`. Local database screens never replace wet-lab synthesis, clinical pharmacology, or hardware qualification.
