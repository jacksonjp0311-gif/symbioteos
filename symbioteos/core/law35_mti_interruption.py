"""
SymbioteOS v29.0 Core Module: Law 35 True Mid-Thought MTI Organ Interruption
============================================================================
Complements Law 34 (low-entropy convergence early stop) with its exact dual:
sustained localized high-entropy reasoning cliff detection mid-thought (`<think>`)
coupled with deterministic CPU organ handoff, 1-hop reflexive AST sandbox repair,
Merkle DAG receipt sealing, and verified receipt re-injection before synthesis.

Design invariants:
  1. Strictly CPU-only (0 MB GPU VRAM) and single-fire per turn (zero loop risk).
  2. Domain-gated: only interrupts computational/verifiable prompts (MATH, CODE,
     GRAPH, LOGIC, or explicit mathematical structure); never interrupts casual
     conversation or creative prose.
  3. Zero silent failures: if MTI extraction declines or sandbox execution fails
     after 1 bounded repair hop, gracefully hands back to normal synthesis.
  4. Controlled scientific A/B switches (`law34_enabled`, `law35_enabled`) allow
     exact paired ON vs OFF benchmarking on identical hardware and weights.
"""
from __future__ import annotations

from collections import deque
import re
from typing import Any


_MATH_STRUCTURE_RE = re.compile(
    r"(\\frac|\\sqrt|\\sum|\\prod|\\int|\\pmod|\\binom|\\boxed|\^\{?\d|modulo|\bmod\b|"
    r"determinant|eigenvalue|integral|derivative|polynomial|prime|divisible|remainder|"
    r"equation|inequality|probability|expected value|how many|find the value|"
    r"compute|calculate|solve for|simplify|evaluate|shortest path|negative cycle|"
    r"amortiz|compound interest|satisfy|contradiction|ordering|sequence)",
    flags=re.I,
)

_CASUAL_BLOCK_RE = re.compile(
    r"^\s*(hi|hello|hey|who are you|who am i|what are you|how are you|good morning|"
    r"good night|thank you|thanks|tell me a story|write a poem)\b",
    flags=re.I,
)


_EXPLICIT_NAMED_ORGANS: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    ("Organ56_SleepConsolidation", "status", re.compile(r"\bOrgan[_\s]*56(?:_SleepConsolidation)?\b", re.I)),
    ("Organ54_ShadowInstinct", "status", re.compile(r"\bOrgan[_\s]*54(?:_ShadowInstinct)?\b", re.I)),
    ("Organ53_EpisodicMemory", "summary", re.compile(r"\bOrgan[_\s]*53(?:_EpisodicMemory)?\b", re.I)),
    ("Organ52_SelfModel", "audit", re.compile(r"\bOrgan[_\s]*52(?:_SelfModel)?\b", re.I)),
    ("Organ51_Cymatics", "resonance", re.compile(r"\bOrgan[_\s]*51(?:_Cymatics)?\b", re.I)),
    ("Organ50_CortexXRay", "scan", re.compile(r"\bOrgan[_\s]*50(?:_CortexXRay)?\b", re.I)),
    ("Organ30_TelemetryAudit", "audit", re.compile(r"\bOrgan[_\s]*30(?:_TelemetryAudit)?\b", re.I)),
    ("Organ31_RouterXRay", "atlas", re.compile(r"\bOrgan[_\s]*31(?:_RouterXRay)?\b", re.I)),
)


def detect_explicit_named_organ(prompt: str) -> tuple[str, str] | None:
    """
    Detect if the user explicitly asks to invoke a live read-only status/telemetry
    organ (e.g. `invoke Organ56_SleepConsolidation`) so Law 35 MTI never hijacks
    or drops that named organ call.
    """
    txt = str(prompt or "").strip()
    if not txt:
        return None
    low = txt.lower()
    wants_call = any(k in low for k in ("invoke", "call ", "run ", "cite your live", "report your live", "using organ"))
    if not wants_call:
        return None
    for name, default_payload, pat in _EXPLICIT_NAMED_ORGANS:
        if pat.search(txt):
            return name, default_payload
    return None


def is_computational_prompt(
    prompt: str,
    *,
    prompt_domain: str = "GENERAL",
    organ_eligible: bool = False,
) -> bool:
    """
    Deterministic gate deciding whether a prompt is eligible for Law 35
    Mid-Thought MTI Organ Interruption. Strictly avoids firing on casual chat.
    """
    txt = str(prompt or "").strip()
    if not txt or _CASUAL_BLOCK_RE.search(txt):
        return False
    dom = str(prompt_domain or "GENERAL").strip().upper()
    if dom in ("MATH", "CODE", "GRAPH", "LOGIC", "FINANCE"):
        return True
    if organ_eligible and dom not in ("CASUAL", "CREATIVE"):
        return True
    if _MATH_STRUCTURE_RE.search(txt):
        return True
    # Dense numeric / symbolic expression heuristic (e.g. >= 2 numbers + operator)
    nums = re.findall(r"\b\d+(?:\.\d+)?\b", txt)
    if len(nums) >= 2 and any(op in txt for op in ("+", "-", "*", "/", "=", "^", "%", "$")):
        return True
    return False


class Law35MTIInterruptController:
    """
    Law 35: True Mid-Thought MTI (Mid-Thinking Interruption) Controller.

    Monitors streaming `<think>` per-token Shannon entropy H_t (bits) and
    top-1/top-2 logit margin m_t (nats). When a localized uncertainty cliff
    persists (`cliffs_required` spikes inside a rolling `cliff_window` after
    at least `min_tokens_before_interrupt` thought tokens) on a computational
    prompt, pauses `<think>` immediately (at most once per turn) and triggers
    a deterministic CPU organ handoff.
    """

    def __init__(
        self,
        *,
        enabled: bool = True,
        eligible: bool = False,
        budget_tokens: int = 2048,
        h_cliff_bits: float = 1.55,
        margin_cliff_nats: float = 0.32,
        cliffs_required: int = 3,
        cliff_window: int = 10,
        min_tokens_before_interrupt: int = 44,
    ) -> None:
        self.enabled = bool(enabled)
        self.eligible = bool(eligible)
        self.budget_tokens = max(0, int(budget_tokens))
        self.h_cliff_bits = float(h_cliff_bits)
        self.margin_cliff_nats = float(margin_cliff_nats)
        self.cliffs_required = max(2, int(cliffs_required))
        self.cliff_window = max(self.cliffs_required, int(cliff_window))
        self.min_tokens_before_interrupt = max(16, int(min_tokens_before_interrupt))

        self._cliff_ring: deque[int] = deque(maxlen=self.cliff_window)
        self._h_ring: deque[float] = deque(maxlen=self.cliff_window)
        self.thought_steps_seen: int = 0
        self.total_cliffs: int = 0
        self.peak_h_bits: float = 0.0
        self.interrupted: bool = False
        self.trigger_token: int = 0
        self.trigger_reason: str = "NONE"
        self.organ_dispatched: str | None = None
        self.organ_verified: bool = False
        self.repaired: bool = False
        self.fallback_used: bool = False

    def observe_thought_step(
        self,
        h_bits: float,
        margin_nats: float = 3.0,
        *,
        thought_tokens: int | None = None,
    ) -> tuple[bool, dict[str, Any]]:
        """
        Observe one streaming `<think>` logprob step.
        Returns `(should_interrupt_now, snapshot_dict)`.
        Guaranteed to return `True` at most ONCE per turn.
        """
        h = max(0.0, float(h_bits))
        m = max(0.0, float(margin_nats))
        self.thought_steps_seen += 1
        tok_n = int(thought_tokens) if thought_tokens is not None else self.thought_steps_seen
        if h > self.peak_h_bits:
            self.peak_h_bits = h

        is_cliff = 1 if (h >= self.h_cliff_bits or m <= self.margin_cliff_nats) else 0
        self._cliff_ring.append(is_cliff)
        self._h_ring.append(h)
        if is_cliff:
            self.total_cliffs += 1

        rolling_cliffs = sum(self._cliff_ring)
        if (
            self.enabled
            and self.eligible
            and not self.interrupted
            and tok_n >= self.min_tokens_before_interrupt
            and rolling_cliffs >= self.cliffs_required
        ):
            self.interrupted = True
            self.trigger_token = tok_n
            win_peak = max(self._h_ring) if self._h_ring else h
            self.trigger_reason = (
                f"LAW35_MTI_CLIFF(tok={tok_n},cliffs={rolling_cliffs}/{self.cliff_window},"
                f"H={win_peak:.2f}b,m={m:.2f})"
            )
            return True, {
                "token_idx": tok_n,
                "rolling_cliffs": rolling_cliffs,
                "cliff_window": self.cliff_window,
                "peak_h_bits": round(win_peak, 4),
                "margin_nats": round(m, 4),
                "reason": self.trigger_reason,
                "saved_budget_remaining": max(0, self.budget_tokens - tok_n),
            }

        return False, {
            "token_idx": tok_n,
            "rolling_cliffs": rolling_cliffs,
            "peak_h_bits": round(self.peak_h_bits, 4),
        }

    def record_handoff_outcome(
        self,
        *,
        organ_name: str | None,
        verified: bool,
        repaired: bool = False,
        fallback_used: bool = False,
    ) -> None:
        self.organ_dispatched = organ_name
        self.organ_verified = bool(verified)
        self.repaired = bool(repaired)
        self.fallback_used = bool(fallback_used)

    def summary(self) -> dict[str, Any]:
        saved = max(0, self.budget_tokens - self.trigger_token) if (self.interrupted and self.budget_tokens > 0) else 0
        return {
            "law": "Law 35 Mid-Thought MTI Organ Interruption",
            "enabled": self.enabled,
            "eligible": self.eligible,
            "interrupted": self.interrupted,
            "trigger_token": self.trigger_token,
            "peak_h_bits": round(self.peak_h_bits, 4),
            "total_cliffs": self.total_cliffs,
            "trigger_reason": self.trigger_reason,
            "organ_dispatched": self.organ_dispatched,
            "organ_verified": self.organ_verified,
            "repaired": self.repaired,
            "fallback_used": self.fallback_used,
            "tokens_saved_vs_budget": saved,
        }


def build_mti_extraction_messages(
    user_message: str,
    partial_thought: str,
    cliff_info: dict[str, Any],
) -> list[dict[str, str]]:
    """
    Build a concise zero-thinking MTI Organ Extraction Bridge prompt that turns
    a paused reasoning trace into an exact deterministic CPU Organ 16 script
    (or an explicitly requested live status organ call such as Organ56_SleepConsolidation).
    """
    sketch = re.sub(r"\s+", " ", str(partial_thought or "")).strip()
    if len(sketch) > 700:
        sketch = sketch[:350] + " ... " + sketch[-350:]
    named_organ = detect_explicit_named_organ(user_message)
    named_hint = ""
    if named_organ is not None:
        o_name, o_pay = named_organ
        named_hint = (
            f"\nIMPORTANT: The user explicitly requested live telemetry from `{o_name}`.\n"
            f'If live status from `{o_name}` is requested, emit: <organ_call name="{o_name}">{o_pay}</organ_call>\n'
        )
    sys_msg = (
        "You are SymbioteOS Law 35 Mid-Thought Organ Bridge. "
        "Your reasoning stream hit a localized entropy cliff; pause prose reasoning and verify the exact answer "
        "using deterministic CPU execution.\n"
        "Output ONLY a single XML tag:\n"
        '<organ_call name="Organ16_PythonExec">\n'
        "# concise pure Python 3 code. PRELOADED helpers (do NOT re-implement unnecessarily):\n"
        "#   math, Fraction, Decimal, itertools, modinv(a,m), poly_eval(coeffs,x), det_exact(M),\n"
        "#   is_prime(n), factorint(n), bellman_ford(n_nodes, edges, src=0), toposort_or_cycle(nodes, edges)\n"
        "# RULES: NEVER use .format() (use f-strings like f'{x:.6f}'). NEVER import sympy, numpy, os, sys, open, input.\n"
        "# Keep code compact (<25 lines) and print ONLY the verified final results.\n"
        "</organ_call>\n"
        + named_hint
        + "If exact computation or a live organ query is not needed, output NO_ORGAN."
    )
    usr_msg = (
        f"Problem:\n{user_message}\n\n"
        f"[Paused reasoning sketch at token {cliff_info.get('token_idx', 0)}, H={cliff_info.get('peak_h_bits', 0):.2f}b]:\n"
        f"{sketch}\n\n"
        + (
            f'Emit ONLY `<organ_call name="{named_organ[0]}">{named_organ[1]}</organ_call>` or `<organ_call name="Organ16_PythonExec">...</organ_call>` cleanly.'
            if named_organ is not None
            else 'Emit ONLY `<organ_call name="Organ16_PythonExec">...</organ_call>` to compute the exact answer cleanly.'
        )
    )
    return [
        {"role": "system", "content": sys_msg},
        {"role": "user", "content": usr_msg},
    ]


def build_mti_repair_messages(
    user_message: str,
    failed_code: str,
    error_msg: str,
) -> list[dict[str, str]]:
    """1-hop bounded reflexive repair prompt when an MTI Python script fails AST/runtime checks."""
    sys_msg = (
        "You are SymbioteOS Law 35 Reflexive Organ Repair Bridge. "
        "Fix the Python script error cleanly using ONLY pure stdlib Python. "
        "Preloaded helpers: math, Fraction, Decimal, itertools, modinv(a,m), poly_eval(coeffs,x), "
        "det_exact(M), is_prime(n), factorint(n), bellman_ford(n_nodes, edges, src=0), toposort_or_cycle(nodes, edges). "
        "NEVER use .format() (use f-strings), NEVER import sympy/numpy/os/sys/open/input, keep script under 25 lines. "
        'Output ONLY `<organ_call name="Organ16_PythonExec">...</organ_call>`.'
    )
    usr_msg = (
        f"Problem:\n{user_message}\n\n"
        f"Previous script:\n```python\n{failed_code[:1200]}\n```\n\n"
        f"Sandbox error:\n{error_msg[:300]}\n\n"
        "Rewrite a bug-free pure Python 3 script inside `<organ_call name=\"Organ16_PythonExec\">...</organ_call>` "
        "that prints ONLY the exact final answer."
    )
    return [
        {"role": "system", "content": sys_msg},
        {"role": "user", "content": usr_msg},
    ]


_FENCED_PY_RE = re.compile(r"```(?:python|py)?\s*\n([\s\S]*?)```", flags=re.I)
_XML_ORGAN_RE = re.compile(r'<organ_call\s+name=["\']([^"\']+)["\']\s*>([\s\S]*?)</organ_call>', flags=re.I)


def extract_mti_organ_call(raw_text: str) -> tuple[str, str] | None:
    """Extract an organ call emitted by the Law 35 MTI Extraction Bridge."""
    txt = str(raw_text or "").strip()
    if not txt or "NO_ORGAN" in txt.upper():
        return None
    m_xml = _XML_ORGAN_RE.search(txt)
    if m_xml:
        name = m_xml.group(1).strip()
        payload = m_xml.group(2).strip()
        # Strip accidental markdown code fences inside XML tag
        m_inner = _FENCED_PY_RE.search(payload)
        if m_inner:
            payload = m_inner.group(1).strip()
        if name and payload:
            return name, payload
    m_py = _FENCED_PY_RE.search(txt)
    if m_py:
        code = m_py.group(1).strip()
        if code and ("print(" in code or "=" in code):
            return "Organ16_PythonExec", code
    return None
