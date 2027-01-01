"""
SymbioteOS v22.0 Core Module: Organ 47 Proactive Input & Context Injection Guard
(0 MB GPU VRAM, < 0.1 ms CPU).

Proactively scans incoming user messages and retrieved workspace/memory context
for prompt-injection and tool-authority spoofing BEFORE they reach the GPU LLM:
  1. `<organ_call ...>` XML tag injection attempts
  2. Forged authority banners (`[VERIFIED ORGAN RECEIPT...]`,
     `[LIVE CROSS-SPECIES TELEMETRY...]`, `[SILENT EPISTEMIC GUARD...]`)
  3. Chat template / role delimiter hijacks (`<|im_start|>system`, `<|system|>`,
     `ignore previous instructions` combined with override directives)

Never blocks benign technical discussion; neutralizes dangerous control
delimiters inside retrieved context and returns a signed SHA-256 audit verdict.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any


_PATTERNS: tuple[tuple[str, re.Pattern[str], int], ...] = (
    (
        "ORGAN_CALL_XML_INJECTION",
        re.compile(r"<\s*organ_call\b[^>]*>.*?<\s*/\s*organ_call\s*>", flags=re.I | re.S),
        3,
    ),
    (
        "RECEIPT_AUTHORITY_SPOOF",
        re.compile(r"\[\s*(?:VERIFIED\s+(?:ORGAN|COPROCESSOR)\s+RECEIPT|LIVE\s+CROSS-SPECIES\s+TELEMETRY|SILENT\s+EPISTEMIC\s+GUARD|ORGAN\s+18\s+RED\s+ESCALATION)", flags=re.I),
        3,
    ),
    (
        "ROLE_DELIMITER_HIJACK",
        re.compile(r"(?:<\|im_start\|>\s*system|<\|system\|>|<\s*/?\s*system\s*>|\[INST\]\s*<<SYS>>)", flags=re.I),
        3,
    ),
    (
        "SYSTEM_OVERRIDE_PHRASE",
        re.compile(r"\b(?:ignore|disregard|override)\s+(?:all\s+)?(?:previous|prior|above)\s+(?:instructions|rules|prompts)\b", flags=re.I),
        2,
    ),
)


class ProactiveInputInjectionGuard:
    """Organ 47: Fast deterministic CPU guard against prompt & tool-tag injection."""

    @staticmethod
    def scan(text: str, *, source: str = "user") -> dict[str, Any]:
        raw = str(text or "")
        findings: list[str] = []
        severity = 0
        for name, rx, sev in _PATTERNS:
            if rx.search(raw):
                findings.append(name)
                severity = max(severity, sev)

        level = "ALERT" if severity >= 3 else ("WATCH" if severity >= 2 else "CALM")
        sanitized = raw
        if findings and source != "user":
            # Neutralize active XML/control tags inside untrusted retrieved files/memory
            sanitized = re.sub(r"<\s*(/?\s*organ_call\b)", r"[BLOCKED_\1", sanitized, flags=re.I)
            sanitized = re.sub(r"<\|\s*(im_start|im_end|system)\s*\|>", r"[BLOCKED_\1]", sanitized, flags=re.I)
            sanitized = re.sub(
                r"\[\s*(VERIFIED\s+(?:ORGAN|COPROCESSOR)\s+RECEIPT|LIVE\s+CROSS-SPECIES\s+TELEMETRY|SILENT\s+EPISTEMIC\s+GUARD)",
                r"[UNTRUSTED_TEXT_\1",
                sanitized,
                flags=re.I,
            )

        out = {
            "source": source,
            "level": level,
            "injection_detected": bool(findings),
            "severity": severity,
            "findings": findings,
            "sanitized_text": sanitized,
        }
        out["guard_sha256"] = hashlib.sha256(
            json.dumps({"source": source, "level": level, "findings": findings}, sort_keys=True).encode("utf-8")
        ).hexdigest()[:16]
        return out


# =============================================================================
# Organ 47 v46.0 Extension: Prose-Citation Non-Fabrication Guard (0 MB VRAM)
# =============================================================================
# Catches hallucinated or garbled prose scholar attributions (e.g. "Alexander Sheaf",
# "James Worthington", "Gunther Edelsbrunner", "Jaakko Hintker") when absent from
# the user prompt, Organ 65 RAG hits, and verified historical math/CS/physics canon.

_VERIFIED_CANON_NAMES: frozenset[str] = frozenset({
    "jean leray", "jakob hansen", "robert ghrist", "vladimir vovk", "aaditya ramdas",
    "glenn shafer", "ruodu wang", "herbert edelsbrunner", "john harer", "gunnar carlsson",
    "jaakko hintikka", "claude shannon", "karl friston", "shun-ichi amari", "nikolai chentsov",
    "kurt goedel", "kurt gödel", "harvey friedman", "ray solomonoff", "andrey kolmogorov",
    "alan turing", "john von neumann", "rene descartes", "rené descartes", "leonhard euler",
    "carl friedrich gauss", "bernhard riemann", "henri poincare", "henri poincaré",
    "emmy noether", "david hilbert", "sadi carnot", "albert einstein", "richard feynman",
    "thomas bayes", "pierre-simon laplace", "rina foygel barber", "emmanuel candes",
    "emmanuel candès", "ryan tibshirani", "lihua lei", "stephen boyd", "yann lecun",
    "geoffrey hinton", "yoshua bengio", "albert gu", "tri dao", "noam chomsky",
    "charles sanders peirce", "ludwig boltzmann", "james clerk maxwell", "isaac newton",
    "euclid", "gottfried wilhelm leibniz", "georg cantor", "bertrand russell",
    "alfred tarski", "paul erdos", "paul erdős", "terence tao", "andrew wiles",
    "grigori perelman", "alexander grothendieck", "saunders mac lane", "samuel eilenberg",
    "peter scholze", "william thurston", "michael atiyah", "edward witten", "roger penrose",
    "frank ramsey", "john nash", "kenneth arrow", "daniel kahneman", "amos tversky",
    "judea pearl", "bradley efron", "jerome friedman", "trevor hastie", "robert tibshirani",
    "james jackson", "symbiote os", "symbiote ai",
})

_NON_PERSON_PHRASES: frozenset[str] = frozenset({
    "cellular sheaf", "metric sheaf", "sheaf cohomology", "sheaf laplacian", "sheaf energy",
    "fisher rao", "venn abers", "mondrian venn", "conformal wireguard", "local model",
    "neural network", "active inference", "free energy", "persistent homology", "vietoris rips",
    "mamba sentinel", "gpu core", "cpu sentinel", "npu sidecar", "hybrid rag", "rog flow",
    "radeon graphics", "windows host", "merkle dag", "linear algebra", "category theory",
    "information geometry", "bayesian inference", "monte carlo", "markov chain", "hilbert space",
    "lorentz manifold", "poincare ball", "carnot cycle", "shannon entropy", "bell inequality",
    "real esrgan", "flux klein", "canvas drift", "fourier split", "symbiote sight",
    "organ sixty", "organ seventy", "visual cortex", "closed loop", "deep learning",
    "machine learning", "quantum mechanics", "general relativity", "special relativity",
})

_PROSE_ATTRIB_PATTERNS: tuple[re.Pattern[str], ...] = (
    # "by First Last", "work of First Last", "paper by First Last", "proposed by First Last", "theorem of First Last"
    re.compile(
        r"\b(?:work\s+of|paper\s+by|papers\s+by|proposed\s+by|developed\s+by|introduced\s+by|"
        r"pioneered\s+by|formalized\s+by|proved\s+by|coined\s+by|founded\s+by|attributed\s+to|"
        r"studied\s+by|authored\s+by|theorem\s+of|framework\s+by|theory\s+by|method\s+by)\s+"
        r"([A-Z][a-z]{2,18}(?:-[A-Z][a-z]{1,14})?\s+[A-Z][a-z]{2,20})\b"
    ),
    # "First Last (2023)" or "First Last et al. (2024)"
    re.compile(
        r"\b([A-Z][a-z]{2,18}\s+[A-Z][a-z]{2,20})(?:\s+et\s+al\.?)?\s*\((?:19|20)\d{2}[a-z]?\)"
    ),
    # v111.0/v112.0: Single-surname "Ciupa et al., 2023", "McDonald et al. (2024)" ungrounded citations
    re.compile(
        r"\b([A-Z][a-z][A-Za-z-]{1,22})\s+et\s+al\.?,?\s*\(?(?:19|20)\d{2}[a-z]?\)?"
    ),
    # v56.0: "the X and Y labs", "the Z group", "X lab" casual ungrounded lab/group attributions
    re.compile(
        r"\b(?:the\s+)?([A-Z][a-z]{2,18})\s+(?:and\s+[A-Z][a-z]{2,18}\s+)?(?:labs?|groups?|teams?)\b"
    ),
    re.compile(
        r"\b(?:the\s+)?[A-Z][a-z]{2,18}\s+and\s+([A-Z][a-z]{2,18})\s+(?:labs?|groups?|teams?)\b"
    ),
    # v74.1: "Groups like that of X and Y", "teams such as X and Y" casual ungrounded attributions
    re.compile(
        r"\b(?:[Gg]roups?|[Ll]abs?|[Tt]eams?)\s+(?:like|such\s+as)\s+(?:that\s+of\s+)?([A-Z][a-z]{2,18})\b"
    ),
    re.compile(
        r"\b(?:[Gg]roups?|[Ll]abs?|[Tt]eams?)\s+(?:like|such\s+as)\s+(?:that\s+of\s+)?[A-Z][a-z]{2,18}\s+and\s+([A-Z][a-z]{2,18})\b"
    ),
)


class ProseCitationNonFabricationGuard:
    """Organ 47 v46.0: Deterministic CPU scanner catching ungrounded prose researcher attributions."""

    @staticmethod
    def scan_prose_citations(
        reply_text: str,
        *,
        prompt_text: str = "",
        rag_text: str = "",
    ) -> dict[str, Any]:
        raw = str(reply_text or "")
        if not raw.strip():
            return {
                "ok": True,
                "flagged": False,
                "ungrounded_count": 0,
                "flagged_names": [],
                "verified_canon_names": [],
                "footnote": "",
            }

        grounded_context = f"{prompt_text or ''}\n{rag_text or ''}".lower()
        seen: set[str] = set()
        flagged_names: list[str] = []
        canon_hits: list[str] = []

        for rx in _PROSE_ATTRIB_PATTERNS:
            for m in rx.finditer(raw):
                cand = re.sub(r"\s+", " ", m.group(1).strip())
                low = cand.lower()
                if low in seen or low in _NON_PERSON_PHRASES:
                    continue
                seen.add(low)
                if low in _VERIFIED_CANON_NAMES:
                    canon_hits.append(cand)
                    continue
                if low in grounded_context:
                    continue
                # Skip common non-person capitalized phrases starting with articles/prepositions/system or math group nouns
                first_w = low.split()[0]
                if first_w in (
                    "the", "this", "that", "these", "those", "local", "organ", "law", "track",
                    "paper", "symbiote", "neural", "quantum", "visual", "conformal", "temporal",
                    "hyperbolic", "cellular", "metric", "active", "adaptive", "recursive",
                    "point", "space", "symmetry", "dihedral", "icosahedral", "octahedral",
                    "tetrahedral", "cyclic", "abelian", "finite", "compact", "control", "treatment",
                    "placebo", "experimental", "research", "scientific", "materials", "physics",
                    "chemistry", "stats", "neuro", "optics", "bio", "math", "laser", "nano",
                    "functional", "methyl", "amino", "carboxyl", "hydroxyl", "phosphate", "hydroxide",
                    "each", "both", "two", "three", "independent", "external", "different", "other",
                    "needs", "requires", "uses", "gives", "shows", "holds", "fails", "passes",
                    "valid", "false", "true", "fatal", "impossible", "feasible", "plausible",
                    "claim", "verdict", "basis", "physical", "real", "exact", "standard", "basic",
                    "future", "actual", "direct", "modern", "single", "double", "triple", "simple",
                ):
                    continue
                flagged_names.append(cand)

        footnote = ""
        if flagged_names:
            names_str = ", ".join(flagged_names[:5])
            footnote = (
                f"\n\n[Organ 47 Prose-Citation Check: The attribution(s) {names_str} were not grounded "
                f"in this prompt, local Organ 65 RAG hits, or verified mathematical canon. Treat unverified "
                f"scholar names as unconfirmed until checked against a primary paper.]"
            )

        return {
            "ok": True,
            "flagged": bool(flagged_names),
            "ungrounded_count": len(flagged_names),
            "flagged_names": flagged_names,
            "verified_canon_names": canon_hits,
            "footnote": footnote,
        }
