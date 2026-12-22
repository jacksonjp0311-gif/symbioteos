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
