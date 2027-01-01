# Security Policy

## Supported Versions

| Version | Supported |
| :--- | :--- |
| `117.x` (latest `main`) | Yes |
| `< 117.0` | Upgrade to latest `main` |

---

## Security Architecture & Zero-Trust Invariants

SymbioteOS treats all natural-language prompts, generated code, SQL queries, organ payloads, and consolidation proposals as untrusted until verified deterministically:

1. **Localhost-Only Portal & CSRF / CSP Lockdown (`symbioteos/http_routes.py`):**
   - Binds strictly to `127.0.0.1` with per-session CSRF token enforcement (`X-Symbiote-Token`) and `Origin`/`Host` validation on all mutating `POST` routes.
   - Enforces strict Content-Security-Policy headers (`object-src 'none'`, `base-uri 'none'`, zero external CDN scripts) and jailed per-segment `/static/` path resolution rejecting symlinks and path traversal.
2. **4-Layer Python Execution Sandbox (`Organ 16`, `symbioteos/core/ncpu_coprocessor.py`):**
   - Runs isolated `python -I` subprocesses with static AST import/builtin allowlisting, unconditional `sys.addaudithook` network/filesystem blocking, and hard CPU wall-clock timeouts.
3. **Fail-Closed Read-Only SQL Firewall (`Organ 123`, `symbioteos/core/organ123_sql_science_analyst.py`):**
   - Opens `OrganDBHub` strictly via SQLite URI `mode=ro` + `PRAGMA query_only = ON`, blocks stacked statements (`;`), blocks all write/DDL/admin keywords (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `PRAGMA`, `ATTACH`, etc.), enforces a 12-table allowlist, caps rows (`<= 50`), and enforces hard progress-handler timeouts (`1,500 ms`).
4. **Zero-Trust `OrganRegistry` & Read-Only Reflex Whitelist (`symbioteos/core/organ_registry.py`):**
   - Seals all `59` organ manifests with SHA-256 digests and strict module allowlists (`^symbioteos\.core\.[A-Za-z0-9_]+$`), proves acyclicity via DFS, and prevents autonomous reflexes from invoking mutating, file-write, media, or sleep-patch organs.
5. **10-Gate Z3 Sleep Fortress & Human Sovereignty Lock (`Organ 102`):**
   - Any weight or genome consolidation proposal requires formal Z3 `PROVEN_UNSAT` verification across all 10 drift/coherence invariants plus explicit human approval (`INPUT_REQUIRED`) before any durable mutation.
6. **Automated Supply-Chain & Hygiene Gate (`scripts/security_release_gate.py`):**
   - Scans the entire codebase (`665+` files) and replays all `37/37` portable OVIP `.symproof.json` bundles (`135/135` checks) for path leaks, unsafe `eval`/`pickle`/`torch.load`, XSS sinks, and manifest tampering.

---

## Reporting a Vulnerability

If you discover a security vulnerability (sandbox escape, SQL firewall bypass, CSRF/XSS issue, path traversal, or manifest integrity flaw):

1. **Do NOT** open a public issue with exploit details before triage.
2. Open a private GitHub Security Advisory on `https://github.com/jacksonjp0311-gif/symbioteos/security/advisories/new` with a minimal reproduction case and affected file paths.
3. Verified fixes are gated against `scripts/security_release_gate.py` and sealed with regression unit tests before public disclosure.
