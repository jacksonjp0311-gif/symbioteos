"""
SymbioteOS Core Module: Silent Claim-Level Prose Verifier (Anti-"Nonresidue" Guard)
===================================================================================
Runs 100% deterministically on CPU (< 15 ms, 0 MB GPU VRAM, pure Python stdlib)
AFTER draft prose generation and BEFORE sealing a turn, catching subtle inline
mathematical slips that occur even when an assistant is being honest!

Real failure mode this eliminates:
  During open-problem discussion (e.g. Erdős-Straus), a model can correctly
  report an Organ 16 timeout and then casually claim in prose:
    "121, 169, 289, 361, 529 are quadratic nonresidues mod 840"
  when 121 = 11^2, 169 = 13^2, 289 = 17^2, 361 = 19^2, 529 = 23^2 are literally
  perfect squares (quadratic RESIDUES mod 840)!

Deterministic checks implemented (zero eval, strict AST-only arithmetic):
  1. Quadratic residue vs. quadratic nonresidue claims (`x is a quadratic (non)residue mod m`,
     plus set-level claims `{1, 121, 169, ...} ... quadratic nonresidue(s) mod(ulo) 840`)
  2. Primality & compositeness claims (`2047 is prime`, `1681 is a prime number`, `43 is composite`)
  3. Concrete modular congruence claims (`51 * 27 mod 43 = 1`, `1377 mod 43 = 2`, `51 == 8 (mod 43)`)
  4. Exact concrete arithmetic / fraction equalities (`4/2521 = 1/631 + 1/1590751`, `231^2 = 53361`)
     while explicitly skipping approximations (`~`, `approx`, `roughly`, decimal truncation).

Zero GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import ast
import math
import re
import time
from fractions import Fraction
from typing import Any


def _is_prime_exact(n: int) -> bool:
    n = int(n)
    if n < 2:
        return False
    small = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
    for p in small:
        if n == p:
            return True
        if n % p == 0:
            return False
    d = n - 1
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if a >= n:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def _smallest_factor(n: int) -> int | None:
    n = int(n)
    if n < 4:
        return None
    if n % 2 == 0:
        return 2
    if n % 3 == 0:
        return 3
    limit = min(int(math.isqrt(n)) + 1, 200000)
    f = 5
    while f <= limit:
        if n % f == 0:
            return f
        if n % (f + 2) == 0:
            return f + 2
        f += 6
    return None


def _factor_small(m: int) -> dict[int, int]:
    out: dict[int, int] = {}
    n = abs(int(m))
    if n <= 1:
        return out
    d = 2
    while d * d <= n and d <= 100000:
        while n % d == 0:
            out[d] = out.get(d, 0) + 1
            n //= d
        d += 1 if d == 2 else 2
    if n > 1:
        out[n] = out.get(n, 0) + 1
    return out


def is_quadratic_residue_mod(a: int, m: int) -> tuple[bool, int | None]:
    """
    Exact check whether `a` is a quadratic residue modulo `m` (exists x with x^2 == a (mod m)).
    Returns (is_qr, witness_x_or_None).
    """
    m = int(m)
    if m <= 0:
        return False, None
    r = int(a) % m
    # Fast exact square witness if `a >= 0` is already an integer square
    if a >= 0:
        rt = math.isqrt(int(a))
        if rt * rt == int(a):
            return True, rt % m
    if m <= 50000:
        for x in range(m // 2 + 1):
            if (x * x) % m == r:
                return True, x
        return False, None
    # Larger m: check prime-power factorization via Euler criterion for odd primes
    fac = _factor_small(m)
    for p, e in fac.items():
        pe = p ** e
        rp = r % pe
        if rp == 0:
            continue
        if p == 2:
            # Check small modulus 2^e directly if reasonable
            if pe <= 65536:
                if not any((x * x) % pe == rp for x in range(pe // 2 + 1)):
                    return False, None
            else:
                v2 = 0
                t = rp
                while t % 2 == 0:
                    t //= 2
                    v2 += 1
                if v2 % 2 != 0:
                    return False, None
                if (e - v2) >= 3 and (t % 8) != 1:
                    return False, None
                if (e - v2) == 2 and (t % 4) != 1:
                    return False, None
        else:
            vp = 0
            t = rp
            while t % p == 0:
                t //= p
                vp += 1
            if vp % 2 != 0:
                return False, None
            if pow(t % p, (p - 1) // 2, p) != 1:
                return False, None
    return True, None


def _safe_eval_exact_expr(expr: str) -> Fraction | None:
    """
    Evaluate a pure numeric arithmetic expression with exact Fractions via AST.
    Supports only integer literals and +, -, *, /, ^, ** with bounded exponents.
    Returns None if expression contains variables, decimals, or unsafe ops.
    """
    s = str(expr or "").strip()
    if not s or len(s) > 120:
        return None
    # Reject decimals/floats (prone to intentional rounding in prose) or variable names
    if "." in s or re.search(r"[A-Za-z_]", s):
        return None
    s = s.replace("{,}", "").replace(",", "").replace("^", "**").replace("\u00d7", "*").replace("\u00b7", "*").replace("\u22c5", "*").replace("\u2212", "-")
    if not re.fullmatch(r"[0-9\s\+\-\*/\(\)]+", s):
        return None
    try:
        tree = ast.parse(s, mode="eval")
    except SyntaxError:
        return None

    def _ev(node: ast.AST) -> Fraction:
        if isinstance(node, ast.Expression):
            return _ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            if abs(node.value) > 10**18:
                raise ValueError("int too large")
            return Fraction(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            v = _ev(node.operand)
            return v if isinstance(node.op, ast.UAdd) else -v
        if isinstance(node, ast.BinOp):
            l = _ev(node.left)
            r = _ev(node.right)
            if isinstance(node.op, ast.Add):
                return l + r
            if isinstance(node.op, ast.Sub):
                return l - r
            if isinstance(node.op, ast.Mult):
                return l * r
            if isinstance(node.op, ast.Div):
                if r == 0:
                    raise ZeroDivisionError()
                return l / r
            if isinstance(node.op, ast.Pow):
                if r.denominator != 1 or abs(r.numerator) > 32 or abs(l.numerator) > 10**7:
                    raise ValueError("pow bound")
                return l ** r.numerator
        raise ValueError("unsupported node")

    try:
        return _ev(tree)
    except Exception:
        return None


# Regex patterns for deterministic claim extraction
_QR_SET_RE = re.compile(
    r"\{([\d\s,]+)\}\s*(?:[^\n.;]{0,90}?)\b(quadratic\s+non[\-\s]?residues?|quadratic\s+residues?)\b"
    r"\s*(?:mod(?:ulo)?|modulo)\s+(\d{1,7})\b",
    re.I,
)
_QR_SET_REV_RE = re.compile(
    r"\b(quadratic\s+non[\-\s]?residues?|quadratic\s+residues?)\b\s*(?:mod(?:ulo)?|modulo)\s+(\d{1,7})"
    r"\s*(?:[:=,]\s*|\s*(?:are|is|include|classes?)\s*(?:p\s*mod\s*\d+\s*in\s*)?)?\{([\d\s,]+)\}",
    re.I,
)
_QR_SINGLE_RE = re.compile(
    r"\b(\d{1,9})\s+is\s+(?:a\s+|an\s+)?(quadratic\s+non[\-\s]?residue|quadratic\s+residue)\s+(?:mod(?:ulo)?)\s+(\d{1,7})\b",
    re.I,
)
_QR_SENTENCE_SET_RE = re.compile(
    r"\{([\d\s,]+)\}[^.\n]{0,140}?\bmod(?:ulo)?\s+(\d{1,7})[^.\n]{0,140}?\b(quadratic\s+non[\-\s]?residues?|quadratic\s+residues?)\b",
    re.I,
)
_QR_MOD_BEFORE_SET_RE = re.compile(
    r"\bmod(?:ulo)?\s+(\d{1,7})\s*[,:]?\s*\{([\d\s,]+)\}[^.\n]{0,140}?\b(quadratic\s+non[\-\s]?residues?|quadratic\s+residues?)\b",
    re.I,
)

_PRIME_RE = re.compile(
    r"\b(\d{2,12})\s+is\s+(not\s+a?\s*prime|a\s+prime(?:\s+number)?|prime|composite)\b",
    re.I,
)

_MOD_EQ_RE = re.compile(
    r"(?<![A-Za-z0-9_,\^\*])(\d+(?:,\d{3})*(?:\s*(?:\*\*|[\^\*\+\-\u00d7\u00b7\u22c5])\s*\d+(?:,\d{3})*){0,4})\s*(?:mod|modulo)\s*(\d+(?:,\d{3})*)\s*(?:=|==|\u2261)\s*(-?\d+(?:,\d{3})*)\b",
    re.I,
)

def _sigma_exact(n: int) -> int | None:
    """Exact sum-of-divisors sigma(n) for positive integers up to 10^14 via trial division."""
    n = int(n)
    if n < 1 or n > 10**14:
        return None
    s = 1
    d = 2
    rem = n
    while d * d <= rem and d <= 10**7:
        if rem % d == 0:
            pk = 1
            while rem % d == 0:
                rem //= d
                pk *= d
            s *= (pk * d - 1) // (d - 1)
        d += 1 if d == 2 else 2
    if rem > 1:
        if rem > 10**7 and not _is_prime_exact(rem):
            return None
        s *= (rem + 1)
    return s


_DIV_DECIMAL_RE = re.compile(
    r"(?<![A-Za-z0-9_\.])(\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)\s*(?:\.\.\.)?\s*/\s*"
    r"(\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)\s*(?:\.\.\.)?\s*=\s*"
    r"(\d{1,3}(?:,\d{3})*\.\d+|\d+\.\d+|\d{1,3}(?:,\d{3})*(?=\s*(?:%|percent\b)))(?![\d\.])"
    r"(\s*%|\s*percent\b)?(?!\s*e[+-]?\d)",
    re.I,
)

_LIST_DEF_RE = re.compile(
    r"\b([A-Za-z][A-Za-z0-9_]{0,12})\s*=\s*\[\s*(-?\d+(?:\.\d+)?(?:\s*,\s*-?\d+(?:\.\d+)?){1,31})\s*\]"
)

_LIST_MEAN_HIGHEST_RE = re.compile(
    r"\b([A-Za-z][A-Za-z0-9_]{0,12})(?:'s)?\s+(?:mean|average)\s+is\s+(?:the\s+)?(highest|largest|greatest|lowest|smallest)\b",
    re.I,
)

_LIST_MEAN_VAL_RE = re.compile(
    r"(?:\b([A-Za-z][A-Za-z0-9_]{0,12})(?:'s)?\s+(?:mean|average)\s+(?:is|=|equals)\s*(?:highest\s*\(|lowest\s*\()?"
    r"|\b(?:mean|average)\s+of\s+([A-Za-z][A-Za-z0-9_]{0,12})\s+(?:is|=|equals)\s*)"
    r"(-?\d+(?:\.\d+)?(?:\s*/\s*\d+)?)",
    re.I,
)

_TABLE_ROW_RE = re.compile(r"^\s*\|(.+)\|\s*$")


_EXACT_EQ_RE = re.compile(
    r"(?<![A-Za-z0-9_~≈\.\u00b7\u22c5])(\d+(?:,\d{3})*(?:\s*[\+\-\*/\^\u00d7\u00b7\u22c5]\s*\d+(?:,\d{3})*)+)\s*=\s*(\d+(?:,\d{3})*(?:\s*[\+\-\*/\^\u00d7\u00b7\u22c5]\s*\d+(?:,\d{3})*)*)(?![A-Za-z0-9_%/\^\+\-\*\u00b7\u22c5,\{]|\.\d)"
)

_BINOM_CLAIM_RE = re.compile(
    r"(?:\b(?:C|comb|binom)\s*\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)|\\binom\{\s*(\d{1,3})\s*\}\{\s*(\d{1,3})\s*\})"
    r"(?:\s*([\*\/\u00d7\u00b7])\s*(\d+(?:,\d{3})*(?:\.\d+)?))?"
    r"\s*(=|\u2248|~|approx\.?|equals)\s*"
    r"(\d+(?:,\d{3})*(?:\.\d+)?)(?:\s*(thousand|million|billion))?",
    re.I,
)


class ProseClaimVerifier:
    """
    Silent deterministic CPU micro-claim auditor (< 15 ms, 0 MB GPU VRAM).
    Verifies concrete numeric/number-theoretic claims in drafted prose and
    surfaces exact corrections only when a contradiction is mathematically proved.
    """

    @classmethod
    def audit_prose(
        cls,
        prose_text: str,
        *,
        context_text: str = "",
        max_claims: int = 24,
        executed_organs: set[str] | list[str] | tuple[str, ...] | None = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = str(prose_text or "")
        # Strip inline glow tags and markdown bold/code formatting WITHOUT touching multiplication `*`!
        txt = re.sub(r"\[glow:[a-z]+\]|\[/glow\]", "", raw, flags=re.I)
        txt = txt.replace("{,}", ",")
        txt = re.sub(r"\*\*|__|`|(?<!\w)\*(?=[A-Za-z])|(?<=[A-Za-z])\*(?!\w)", "", txt)
        # Exclude fenced code blocks (may contain intentional examples or partial snippets)
        txt = re.sub(r"```[\s\S]*?```", " ", txt)

        checked: list[dict[str, Any]] = []
        contradictions: list[dict[str, Any]] = []
        seen_keys: set[str] = set()

        def _add_qr_check(nums: list[int], mod_m: int, claimed_nonres: bool, snippet: str) -> None:
            if mod_m < 2 or mod_m > 1000000 or not nums:
                return
            key = f"qr:{mod_m}:{claimed_nonres}:{tuple(nums[:12])}"
            if key in seen_keys or len(checked) >= max_claims:
                return
            seen_keys.add(key)
            bad_examples: list[str] = []
            for x in nums[:12]:
                is_qr, witness = is_quadratic_residue_mod(x, mod_m)
                if claimed_nonres and is_qr:
                    w_str = f" ({witness}^2 == {x % mod_m} mod {mod_m})" if witness is not None else ""
                    bad_examples.append(f"{x}{w_str}")
                elif (not claimed_nonres) and (not is_qr):
                    bad_examples.append(f"{x} (not a square mod {mod_m})")
            ok = len(bad_examples) == 0
            rec = {
                "kind": "QUADRATIC_RESIDUE",
                "claim": snippet[:140],
                "ok": ok,
                "detail": (
                    f"Verified {len(nums[:12])} value(s) mod {mod_m}."
                    if ok
                    else (
                        f"Claimed quadratic {'nonresidue' if claimed_nonres else 'residue'} mod {mod_m}, "
                        f"but exact check proves otherwise for: {', '.join(bad_examples[:5])}."
                    )
                ),
            }
            checked.append(rec)
            if not ok:
                contradictions.append(rec)

        # 1. Quadratic residue / nonresidue checks
        for m in _QR_SINGLE_RE.finditer(txt):
            val = int(m.group(1))
            lbl = m.group(2).lower()
            mod_m = int(m.group(3))
            _add_qr_check([val], mod_m, "non" in lbl, m.group(0))

        for m in _QR_SET_RE.finditer(txt):
            nums = [int(x) for x in re.findall(r"\d+", m.group(1))]
            lbl = m.group(2).lower()
            mod_m = int(m.group(3))
            _add_qr_check(nums, mod_m, "non" in lbl, m.group(0))

        for m in _QR_SET_REV_RE.finditer(txt):
            lbl = m.group(1).lower()
            mod_m = int(m.group(2))
            nums = [int(x) for x in re.findall(r"\d+", m.group(3))]
            _add_qr_check(nums, mod_m, "non" in lbl, m.group(0))

        for m in _QR_SENTENCE_SET_RE.finditer(txt):
            nums = [int(x) for x in re.findall(r"\d+", m.group(1))]
            mod_m = int(m.group(2))
            lbl = m.group(3).lower()
            # Guard against unrelated clause talking about "certain small primes" instead of the modulus
            window = m.group(0).lower()
            if "certain" in window and f"mod {mod_m}" not in window.split("non")[0][-35:]:
                pass
            _add_qr_check(nums, mod_m, "non" in lbl, m.group(0))

        for m in _QR_MOD_BEFORE_SET_RE.finditer(txt):
            mod_m = int(m.group(1))
            nums = [int(x) for x in re.findall(r"\d+", m.group(2))]
            lbl = m.group(3).lower()
            # Only flag when the nonresidue phrase refers to this modulus or does not explicitly qualify "modulo certain small primes"
            seg_low = m.group(0).lower()
            if "non" in lbl and ("mod certain" in seg_low or "modulo certain" in seg_low or "certain critical" in seg_low):
                # Check if the set elements are literally squares (121=11^2, 169=13^2, etc.):
                # A perfect square is ALWAYS a quadratic residue mod EVERY modulus!
                all_squares = all(math.isqrt(v) ** 2 == v for v in nums if v >= 0)
                if all_squares:
                    _add_qr_check(nums, mod_m, True, m.group(0))
            else:
                _add_qr_check(nums, mod_m, "non" in lbl, m.group(0))

        # 2. Primality / compositeness checks
        for m in _PRIME_RE.finditer(txt):
            if len(checked) >= max_claims:
                break
            # Skip negated/hypothetical phrasing or questions ("suppose 15 is prime", "22021 is prime?", "treating 22021 as prime")
            ctx_pre = txt[max(0, m.start() - 28) : m.start()].lower()
            ctx_post = txt[m.end() : m.end() + 4].lstrip()
            if ctx_post.startswith("?") or any(w in ctx_pre for w in ("if ", "suppose ", "assume ", "whether ", "claim ", "falsely ", "wrongly ", "treat ", "treating ", "pretend", "as if ")):
                continue
            n = int(m.group(1))
            if n < 2 or n > 10**12:
                continue
            lbl = m.group(2).lower()
            claimed_prime = ("prime" in lbl) and ("not" not in lbl) and ("composite" not in lbl)
            key = f"prime:{n}:{claimed_prime}"
            if key in seen_keys:
                continue
            seen_keys.add(key)
            actually_prime = _is_prime_exact(n)
            ok = (claimed_prime == actually_prime)
            if ok:
                detail = f"Verified {n} is {'prime' if actually_prime else 'composite'}."
            elif actually_prime:
                detail = f"Claimed {n} is not prime, but {n} IS prime."
            else:
                sf = _smallest_factor(n)
                fac_hint = f" ({n} = {sf} * {n // sf})" if sf else ""
                detail = f"Claimed {n} is prime, but {n} is composite{fac_hint}."
            rec = {"kind": "PRIMALITY", "claim": m.group(0), "ok": ok, "detail": detail}
            checked.append(rec)
            if not ok:
                contradictions.append(rec)

        # 3. Modular congruence checks (v75.1: supports a^b mod m and skips quoted/refuted preprint claims!)
        for m in _MOD_EQ_RE.finditer(txt):
            if len(checked) >= max_claims:
                break
            # Skip quoted or explicitly refuted preprint claims (e.g. CLAIM 2b: "3^12 mod 19 = 7" ... FATAL / false / not 7)
            ctx_pre = txt[max(0, m.start() - 56) : m.start()].lower()
            ctx_post = txt[m.end() : min(len(txt), m.end() + 72)].lower()
            if (
                '"' in ctx_pre[-6:]
                or any(w in ctx_pre for w in ("claim", "claimed", "preprint", "citing", "checksum with", "sealed their"))
                or any(w in ctx_post for w in ("fatal", "false", "impossible", "wrong", "incorrect", "not ", "error", "refut", "fail"))
            ):
                continue
            lhs_val = _safe_eval_exact_expr(m.group(1))
            mod_m = int(m.group(2).replace(",", ""))
            rhs_val = int(m.group(3).replace(",", ""))
            if lhs_val is None or lhs_val.denominator != 1 or mod_m <= 1 or mod_m > 10**9:
                continue
            key = f"mod:{m.group(1)}:{mod_m}:{rhs_val}"
            if key in seen_keys:
                continue
            seen_keys.add(key)
            actual_rem = int(lhs_val.numerator) % mod_m
            expected_rem = rhs_val % mod_m
            ok = (actual_rem == expected_rem)
            rec = {
                "kind": "MODULAR_ARITHMETIC",
                "claim": m.group(0),
                "ok": ok,
                "detail": (
                    f"Verified {m.group(1).strip()} mod {mod_m} = {actual_rem}."
                    if ok
                    else f"Claimed {m.group(0)}, but exact remainder is {m.group(1).strip()} mod {mod_m} = {actual_rem}."
                ),
            }
            checked.append(rec)
            if not ok:
                contradictions.append(rec)

        # 4. Exact concrete arithmetic / fraction equalities
        for m in _EXACT_EQ_RE.finditer(txt):
            if len(checked) >= max_claims:
                break
            # Skip date/time or approximate expressions (check only within current clause!)
            ctx_pre = txt[max(0, m.start() - 18) : m.start()].lower()
            clause_pre = re.split(r"[,.;:\n]", ctx_pre)[-1]
            ctx_post = txt[m.end() : min(len(txt), m.end() + 18)].lower()
            clause_post = re.split(r"[,.;:\n]", ctx_post)[0]
            if "..." in ctx_pre or "\u2026" in ctx_pre:
                continue
            if any(w in clause_pre for w in ("approx", "about ", "roughly", "~", "\u2248", "mod ")):
                continue
            if any(w in clause_post for w in ("mod ", "remainder", "rem ", "...")):
                continue
            # v76.1 Skip partial RHS of chained arithmetic products/sums (e.g. `5^12 = 5^8 x 5^4`)!
            if re.match(r"^\s*(?:[*^/+×·]|-\s*\d|x\s*\d)", ctx_post, re.I):
                continue
            # v96.1 Skip partial LHS of chained arithmetic expressions (e.g. `2(9) - 13 - 4 = 1` slicing `13 - 4 = 1`)!
            if re.search(r"(?:[+\-*/^×·]|(?:\d|\))\s*-)\s*$", ctx_pre):
                continue
            lhs_s, rhs_s = m.group(1).strip(), m.group(2).strip()
            # Avoid matching calendar dates like 2026-12-22
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", lhs_s) or re.fullmatch(r"\d{4}-\d{2}-\d{2}", rhs_s):
                continue
            # Avoid integer division shorthand like "33760 / 99 = 341" followed by "remainder 1"
            if "/" in lhs_s and ("/" not in rhs_s) and ("remainder" in ctx_post):
                continue
            lhs_v = _safe_eval_exact_expr(lhs_s)
            rhs_v = _safe_eval_exact_expr(rhs_s)
            if lhs_v is None or rhs_v is None:
                continue
            key = f"eq:{lhs_s}={rhs_s}"
            if key in seen_keys:
                continue
            seen_keys.add(key)
            ok = (lhs_v == rhs_v)
            rec = {
                "kind": "EXACT_ARITHMETIC",
                "claim": m.group(0),
                "ok": ok,
                "detail": (
                    f"Verified exact equality {lhs_s} = {rhs_v}."
                    if ok
                    else f"Claimed {lhs_s} = {rhs_s}, but exact value of {lhs_s} is {lhs_v} (diff = {lhs_v - rhs_v})."
                ),
            }
            checked.append(rec)
            if not ok:
                contradictions.append(rec)

        # 4b. Exact binomial / combinatorics checks (catches mental slips like C(17,5)*2 = 1,550,448 or C(37,5)/2 ~ 43 million)
        _scale_map = {"thousand": 1e3, "million": 1e6, "billion": 1e9}
        for m in _BINOM_CLAIM_RE.finditer(txt):
            if len(checked) >= max_claims:
                break
            n_s = m.group(1) or m.group(3)
            k_s = m.group(2) or m.group(4)
            if not n_s or not k_s:
                continue
            n_v, k_v = int(n_s), int(k_s)
            if n_v < 0 or k_v < 0 or k_v > n_v or n_v > 500:
                continue
            exact_val = float(math.comb(n_v, k_v))
            op = m.group(5)
            mod_s = m.group(6)
            if op and mod_s:
                mod_f = float(mod_s.replace(",", ""))
                if op == "/":
                    if abs(mod_f) < 1e-12:
                        continue
                    exact_val = exact_val / mod_f
                else:
                    exact_val = exact_val * mod_f
            eq_sym = str(m.group(7) or "=").strip().lower()
            claimed_f = float(m.group(8).replace(",", ""))
            scale_w = str(m.group(9) or "").strip().lower()
            if scale_w in _scale_map:
                claimed_f *= _scale_map[scale_w]
            key = f"binom:{n_v}:{k_v}:{op}:{mod_s}:{claimed_f}"
            if key in seen_keys:
                continue
            seen_keys.add(key)
            is_approx = eq_sym not in ("=", "equals") or bool(scale_w)
            rel_err = abs(exact_val - claimed_f) / max(1.0, abs(exact_val))
            ok = (rel_err <= 0.05) if is_approx else (abs(exact_val - claimed_f) <= 1e-6)
            exact_disp = f"{int(round(exact_val)):,}" if abs(exact_val - round(exact_val)) < 1e-9 else f"{exact_val:,.4f}"
            rec = {
                "kind": "COMBINATORICS_BINOMIAL",
                "claim": m.group(0)[:120],
                "ok": ok,
                "detail": (
                    f"Verified {m.group(0)[:80]} (exact = {exact_disp})."
                    if ok
                    else f"Claimed {m.group(0)[:80]}, but exact combinatorial value is {exact_disp}."
                ),
            }
            checked.append(rec)
            if not ok:
                contradictions.append(rec)

        # 5. Division / ratio & percentage consistency guard (handles both decimal ratios and % rates cleanly!)
        for m in _DIV_DECIMAL_RE.finditer(txt):
            if len(checked) >= max_claims:
                break
            # Skip sub-slices of chained expressions like "4 * 1.241 / 1.7320508 = 2.866" or "0.05 x 1/5 = 0.01"
            prev_ch = txt[max(0, m.start() - 8) : m.start()].rstrip()
            if prev_ch.endswith(("*", "\u00d7", "\u00b7", "+", "-", "/", "^")) or re.search(r"(?:^|[\s0-9)])[xX]$", prev_ch):
                continue
            try:
                num = float(m.group(1).replace(",", ""))
                den = float(m.group(2).replace(",", ""))
                claimed = float(m.group(3).replace(",", ""))
            except ValueError:
                continue
            if den <= 0 or not (math.isfinite(num) and math.isfinite(den) and math.isfinite(claimed)):
                continue
            is_pct = bool(m.group(4))
            true_ratio = num / den
            if is_pct:
                expected_pct = true_ratio * 100.0
                ok = abs(expected_pct - claimed) <= max(0.15, abs(expected_pct) * 0.005)
                key = f"divpct:{m.group(1)}/{m.group(2)}={m.group(3)}%"
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                rec = {
                    "kind": "DIVISION_CONSISTENCY",
                    "claim": m.group(0)[:120],
                    "ok": ok,
                    "detail": (
                        f"Verified percentage {m.group(1)} / {m.group(2)} = {expected_pct:.2f}%."
                        if ok
                        else f"Claimed {m.group(1)} / {m.group(2)} = {claimed:g}%, but exact percentage is {expected_pct:.2f}%."
                    ),
                }
            else:
                rel_err = abs(true_ratio - claimed) / max(1e-9, abs(true_ratio))
                wrong_side_of_one = ((true_ratio > 1.005 and claimed < 1.0) or (true_ratio < 0.995 and claimed > 1.0))
                ok = (not wrong_side_of_one) and (rel_err <= 0.02 or abs(true_ratio - claimed) <= 0.015)
                key = f"div:{m.group(1)}/{m.group(2)}={m.group(3)}"
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                rec = {
                    "kind": "DIVISION_CONSISTENCY",
                    "claim": m.group(0)[:120],
                    "ok": ok,
                    "detail": (
                        f"Verified ratio {m.group(1)} / {m.group(2)} ~ {true_ratio:.6g}."
                        if ok
                        else f"Claimed {m.group(1)} / {m.group(2)} = {claimed}, but exact quotient is {true_ratio:.6f}."
                    ),
                }
            checked.append(rec)
            if not ok:
                contradictions.append(rec)

        # 5b. Explicit list mean / comparative mean guard (catches prose slips like "B's mean is highest (21/3)" when all means equal 5.0!)
        defined_lists: dict[str, list[Fraction]] = {}
        scan_src = f"{context_text}\n{txt}" if context_text else txt
        for lm in _LIST_DEF_RE.finditer(scan_src):
            lname = lm.group(1)
            raw_items = [s.strip() for s in lm.group(2).split(",") if s.strip()]
            try:
                vals = [Fraction(s) for s in raw_items]
            except Exception:
                continue
            if len(vals) >= 2:
                defined_lists[lname] = vals
        if defined_lists:
            exact_means = {k: (sum(vs, Fraction(0)) / len(vs)) for k, vs in defined_lists.items()}
            for vm in _LIST_MEAN_VAL_RE.finditer(txt):
                if len(checked) >= max_claims:
                    break
                lname = vm.group(1) or vm.group(2)
                if not lname or lname not in exact_means:
                    continue
                val_str = vm.group(3).replace(" ", "")
                try:
                    claimed_m = Fraction(val_str)
                except Exception:
                    continue
                true_m = exact_means[lname]
                ok = abs(float(true_m) - float(claimed_m)) <= 0.015
                key = f"lmean:{lname}:{val_str}"
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                rec = {
                    "kind": "LIST_MEAN_CONSISTENCY",
                    "claim": vm.group(0)[:120],
                    "ok": ok,
                    "detail": (
                        f"Verified exact mean of {lname} = {true_m} ({float(true_m):.4g})."
                        if ok
                        else f"Claimed mean of {lname} is {val_str} ({float(claimed_m):.4g}), but exact mean of {lname} is {true_m} ({float(true_m):.4g})."
                    ),
                }
                checked.append(rec)
                if not ok:
                    contradictions.append(rec)
            if len(exact_means) >= 2:
                for hm in _LIST_MEAN_HIGHEST_RE.finditer(txt):
                    if len(checked) >= max_claims:
                        break
                    lname = hm.group(1)
                    superl = hm.group(2).lower()
                    if lname not in exact_means:
                        continue
                    my_m = exact_means[lname]
                    others = {k: v for k, v in exact_means.items() if k != lname}
                    want_high = superl in ("highest", "largest", "greatest")
                    ok = all(my_m > ov for ov in others.values()) if want_high else all(my_m < ov for ov in others.values())
                    key = f"lmean_cmp:{lname}:{superl}"
                    if key in seen_keys:
                        continue
                    seen_keys.add(key)
                    all_summary = ", ".join(f"{k}={v}" for k, v in exact_means.items())
                    rec = {
                        "kind": "LIST_MEAN_CONSISTENCY",
                        "claim": hm.group(0)[:120],
                        "ok": ok,
                        "detail": (
                            f"Verified {lname}'s mean is strictly {superl} ({all_summary})."
                            if ok
                            else f"Claimed {lname}'s mean is {superl}, but exact means are: {all_summary}."
                        ),
                    }
                    checked.append(rec)
                    if not ok:
                        contradictions.append(rec)

        # 6. Markdown table prime-factorization & sigma(n) consistency guard
        table_has_sigma = False
        for line in txt.splitlines():
            tm = _TABLE_ROW_RE.match(line)
            if not tm:
                table_has_sigma = False
                continue
            cells = [c.strip() for c in tm.group(1).split("|")]
            if len(cells) < 2:
                continue
            low_cells = [c.lower() for c in cells]
            if any("sigma" in c for c in low_cells) and any(("factor" in c or c == "n") for c in low_cells):
                table_has_sigma = True
                continue
            if all(re.fullmatch(r"[:\-\s]+", c) for c in cells if c):
                continue
            if len(checked) >= max_claims:
                break
            n_clean = cells[0].replace(",", "").strip()
            if not re.fullmatch(r"\d{2,14}", n_clean):
                continue
            n_val = int(n_clean)
            fac_cell = cells[1].strip()
            if re.search(r"[\*\u00d7\^]", fac_cell) and re.fullmatch(r"[0-9\s\*\u00d7\^]+", fac_cell):
                fac_prod = _safe_eval_exact_expr(fac_cell)
                if fac_prod is not None and fac_prod.denominator == 1:
                    f_key = f"tfac:{n_val}:{fac_cell}"
                    if f_key not in seen_keys:
                        seen_keys.add(f_key)
                        f_ok = (int(fac_prod.numerator) == n_val)
                        rec_f = {
                            "kind": "TABLE_FACTORIZATION",
                            "claim": f"{n_val} = {fac_cell}",
                            "ok": f_ok,
                            "detail": (
                                f"Verified factorization {n_val} = {fac_cell}."
                                if f_ok
                                else f"Table claims {n_val} = {fac_cell}, but that product equals {int(fac_prod.numerator):,} (not {n_val:,})."
                            ),
                        }
                        checked.append(rec_f)
                        if not f_ok:
                            contradictions.append(rec_f)
            if table_has_sigma and len(cells) >= 3 and len(checked) < max_claims:
                sig_clean = cells[2].replace(",", "").strip()
                if re.fullmatch(r"\d{2,15}", sig_clean):
                    claimed_sig = int(sig_clean)
                    true_sig = _sigma_exact(n_val)
                    if true_sig is not None:
                        s_key = f"tsig:{n_val}:{claimed_sig}"
                        if s_key not in seen_keys:
                            seen_keys.add(s_key)
                            s_ok = (claimed_sig == true_sig)
                            rec_s = {
                                "kind": "TABLE_SIGMA",
                                "claim": f"sigma({n_val}) = {claimed_sig}",
                                "ok": s_ok,
                                "detail": (
                                    f"Verified sigma({n_val:,}) = {true_sig:,}."
                                    if s_ok
                                    else f"Table claims sigma({n_val:,}) = {claimed_sig:,}, but exact sigma({n_val:,}) = {true_sig:,}."
                                ),
                            }
                            checked.append(rec_s)
                            if not s_ok:
                                contradictions.append(rec_s)

        # 7. v55.0 Intra-reply decomposition/reaction energy self-contradiction guard (e.g. ~250 kJ/mol vs ~1570 kJ/mol)
        kj_vals: list[float] = []
        for m_kj in re.finditer(
            r"(?:releas(?:es|ing|ed)|decompos(?:es|ing|ition)|exothermic|enthalpy|energy)[^.\n]{0,48}?(?:~|approx\.?|roughly\s+)?(\d{2,5}(?:\.\d+)?)\s*kJ/mol"
            r"|(?:~|approx\.?|roughly\s+)?(\d{2,5}(?:\.\d+)?)\s*kJ/mol\s*(?:released|of\s+energy)",
            txt,
            re.I,
        ):
            val_s = m_kj.group(1) or m_kj.group(2)
            if val_s:
                try:
                    v_kj = float(val_s)
                    if v_kj >= 20.0:
                        kj_vals.append(v_kj)
                except Exception:
                    pass
        if len(kj_vals) >= 2:
            lo_e, hi_e = min(kj_vals), max(kj_vals)
            if hi_e / max(lo_e, 1e-6) >= 2.0:
                rec_e = {
                    "kind": "ENERGY_SELF_CONTRADICTION",
                    "claim": f"{lo_e:g} kJ/mol vs {hi_e:g} kJ/mol",
                    "ok": False,
                    "detail": (
                        f"Self-contradictory reaction/decomposition energy in the same reply: "
                        f"quoted both {lo_e:g} kJ/mol and {hi_e:g} kJ/mol ({hi_e / lo_e:.1f}x discrepancy). "
                        "Verify exact thermochemistry via Organ73_ChemLab."
                    ),
                }
                checked.append(rec_e)
                contradictions.append(rec_e)

        # 8. v55.0 Isotope mass-filter m/z consistency guard (e.g. 15N2 / 15N4 paired with m/z = 56 instead of 60!)
        # Do NOT false-flag replies that explicitly explain the error and supply the corrected m/z = 60 / 59.9999.
        has_corrected_60 = bool(re.search(r"(?:m/z\s*(?:=|of|at|to)?\s*(?:60(?:\.0+)?|59\.99\d*)|nominal\s+60|\b59\.999\d*\b)", txt, re.I))
        if re.search(r"(?:\b15N(?:2|4|₂|₄)|¹⁵N(?:2|4|₂|₄))", txt) and re.search(r"\bm/z\s*(?:=|of|at|to)?\s*56\b", txt, re.I) and not has_corrected_60:
            rec_iso = {
                "kind": "ISOTOPE_MZ_CONTRADICTION",
                "claim": "15N4 with m/z = 56",
                "ok": False,
                "detail": (
                    "Isotope mass mismatch: isotopically pure 15N4+ has nominal m/z = 60 (exact 59.9999 Da), "
                    "NOT m/z = 56 (which corresponds to 14N4+)."
                ),
            }
            checked.append(rec_iso)
            contradictions.append(rec_iso)

        # 9. v55.1 Neutral-species-in-EM-ion-trap physics guard (with refutation guard so honest audits do not false-flag!)
        low_txt = txt.lower()
        has_em_trap = bool(re.search(r"\b(?:quadrupole\s+mass\s+filter|paul\s+trap|penning\s+trap|electrostatic\s+octupole)\b", low_txt))
        claims_neutral_trapped = bool(re.search(r"\b(?:neutral\s+n4|neutral\s+molecules?\b[^.\n]{0,40}\b(?:quadrupole|paul\s+trap)|uncharged\s+(?:droplets?|molecules?)\b[^.\n]{0,40}\btrap)\b", low_txt))
        refutes_neutral_trap = bool(re.search(
            r"\b(?:cannot\s+be\s+(?:mass[- ]selected|confined|trapped)|physically\s+incapable|exerts?\s+zero\s+force|"
            r"neutral_species_no_mz|fatal\s+flaw|hard\s+physics\s+violation|categorical\s+impossibilit|"
            r"must\s+be\s+ionized|require[s]?\s+(?:prior\s+)?ionization|ioniz(?:e|ing)\s+first|only\s+(?:act[s]?\s+)?on\s+charged\s+ions)\b",
            low_txt,
        ))
        if has_em_trap and claims_neutral_trapped and not refutes_neutral_trap:
            rec_em = {
                "kind": "EM_TRAP_NEUTRAL_VIOLATION",
                "claim": "Neutral species confined/filtered in EM ion trap",
                "ok": False,
                "detail": (
                    "Electromagnetic physics violation: quadrupole mass filters and Paul/Penning traps act ONLY on "
                    "charged ions (q != 0). Neutral molecules/droplets require ionization prior to mass selection or EM trapping."
                ),
            }
            checked.append(rec_em)
            contradictions.append(rec_em)

        # 10. v55.1 Claim-Level Unexecuted-Organ Guard (closes the Verification Halo Effect!)
        if executed_organs is not None:
            exec_nums: set[int] = set()
            exec_labels: list[str] = []
            for eo in executed_organs:
                s_eo = str(eo or "").strip()
                if not s_eo:
                    continue
                exec_labels.append(s_eo)
                m_en = re.search(r"organ[\s_]?(\d{2,3})(?!\d)", s_eo, re.I)
                if m_en:
                    exec_nums.add(int(m_en.group(1)))
            exec_sorted = sorted(set(exec_labels))
            unexec_flagged: set[int] = set()
            neg_guard_re = re.compile(
                r"\b(?:did\s+not|didn't|was\s+not|were\s+not|never\s+(?:actually\s+)?(?:executed|invoked|run|ran|computed|verified|called)|"
                r"not\s+(?:actually\s+)?(?:executed|invoked|run|computed|verified|called)|hadn't\s+(?:actually\s+)?(?:run|verified|executed)|"
                r"without\s+(?:firing|running|executing|verifying)|"
                r"unverified|speculative|skipped|missing|would\s+(?:need|require)|failed|schema\s+mismatch)\b",
                re.I,
            )
            claim_pats = (
                re.compile(r"\b(?:verified|confirmed|computed|sealed|proved|calculated|simulated)\s+(?:(?:by|via|from|in)\s+)?Organ[\s_]?(\d{2,3})(?!\d)", re.I),
                re.compile(r"\bOrgan[\s_]?(\d{2,3})(?!\d)(?:_[A-Za-z0-9_]+)?(?:\s*\([^)\n]{0,40}\))?\s+(?:verified|confirmed|computed|returned|sealed|proved|calculated|simulated)\b", re.I),
                re.compile(r"(?:^|\n)\s*(?:#{1,4}\s*|\d+\.\s*)?[^\n]{0,75}\((?:[^)\n]{0,30})?Organ[\s_]?(\d{2,3})(?!\d)(?:[_\s,][^)\n]{0,45})?\)", re.I),
            )
            # v72.1: Always-on per-turn native sensing organs execute automatically on every turn
            # (never emit false-positive unexecuted-organ warnings when prose reads live sensing telemetry!)
            native_sensing_nums = {18, 43, 44, 46, 48, 52, 53, 54, 55, 57, 59, 60, 63, 64, 66, 67, 68}
            for p_idx, pat_u in enumerate(claim_pats):
                for m_u in pat_u.finditer(txt):
                    o_num = int(m_u.group(1))
                    if o_num < 16 or o_num > 105 or o_num in exec_nums or o_num in native_sensing_nums or o_num in unexec_flagged:
                        continue
                    s_pos, e_pos = m_u.start(), m_u.end()
                    win_local = txt[max(0, s_pos - 70): min(len(txt), e_pos + 70)]
                    if neg_guard_re.search(win_local):
                        continue
                    if p_idx == 2:
                        # Pattern C (parenthetical organ attribution on a heading/list item) only triggers
                        # when the local section claims verified/exact output!
                        sec_pre = txt[max(0, s_pos - 260): e_pos].lower()
                        if not any(k in sec_pre for k in ("verified", "exact", "sealed", "core equation", "receipt")):
                            continue
                    unexec_flagged.add(o_num)
                    rec_u = {
                        "kind": "UNEXECUTED_ORGAN_CLAIM",
                        "claim": m_u.group(0).strip()[:100],
                        "ok": False,
                        "detail": (
                            f"Claim-level provenance lock: prose attributes a verified result to Organ {o_num}, "
                            f"but Organ {o_num} did NOT execute in this turn (executed: {', '.join(exec_sorted) if exec_sorted else 'none'}). "
                            "Treat those figures as unverified estimates until that organ actually executes."
                        ),
                    }
                    checked.append(rec_u)
                    contradictions.append(rec_u)

        # 11. v56.0 Exponent Garbling & Wien Default-Parameter Drift Guard
        # 11a. Nested scientific exponent garbling (e.g. "10^(2.12 x 10^13) seconds" instead of "2.12 x 10^13 s")
        m_nest = re.search(
            r"\b10\^\(\s*\d+(?:\.\d+)?\s*(?:x|\u00d7|\*)\s*10\^\s*(\d{2,4})\s*\)\s*(?:s|sec|seconds?|yr|years?)\b",
            txt,
            re.I,
        )
        if m_nest and int(m_nest.group(1)) >= 8:
            rec_exp = {
                "kind": "EXPONENT_OR_DEFAULT_DRIFT",
                "claim": m_nest.group(0)[:100],
                "ok": False,
                "detail": (
                    f"Nested-exponent garbling detected (`{m_nest.group(0)}`): double-exponentiating a scientific-notation "
                    "time value inflates e.g. 1.45e13 s (log10=13.16) into a meaningless tower 10^(10^13). Check exact log10 vs linear value."
                ),
            }
            checked.append(rec_exp)
            contradictions.append(rec_exp)

        # 11b. Wien blackbody peak vs temperature consistency (v75.1: skips refuted/quoted preprint claims & conditional solar note!)
        for m_wien in re.finditer(
            r"wien\s+peak[^.\n]{0,45}?(?:at|of|=|is)?\s*(\d+(?:\.\d+)?)\s*(nm|um|\u00b5m|mm)[^.\n]{0,50}?(?:corresponds?\s+to|at|for)\s*(\d+(?:\.\d+)?)\s*K\b",
            txt,
            re.I,
        ):
            w_pre = txt[max(0, m_wien.start() - 48) : m_wien.start()].lower()
            w_post = txt[m_wien.end() : min(len(txt), m_wien.end() + 72)].lower()
            if (
                any(w in w_pre for w in ("claim", "claimed", "citing", "preprint", "reported"))
                or any(w in w_post for w in ("fatal", "impossible", "false", "wrong", "incorrect", "off by", "error", "correct peak", "should be", "violat"))
            ):
                continue
            lam_v = float(m_wien.group(1))
            unit = m_wien.group(2).lower()
            temp_k = float(m_wien.group(3))
            if temp_k > 0.01:
                scale = 1e-9 if unit == "nm" else (1e-6 if unit in ("um", "\u00b5m") else 1e-3)
                lam_m = lam_v * scale
                true_m = 2.897771955e-3 / temp_k
                rel_err = abs(lam_m - true_m) / max(true_m, 1e-18)
                if rel_err > 0.25:
                    true_disp = f"{true_m * 1e9:.1f} nm" if true_m < 1e-6 else (f"{true_m * 1e6:.2f} um" if true_m < 1e-3 else f"{true_m * 1e3:.2f} mm")
                    solar_note = " (note: 501.5 nm corresponds to 5778 K sunlight, not 300 K)" if (unit == "nm" and 480.0 <= lam_v <= 525.0) else ""
                    rec_w = {
                        "kind": "EXPONENT_OR_DEFAULT_DRIFT",
                        "claim": m_wien.group(0)[:110],
                        "ok": False,
                        "detail": (
                            f"Wien displacement law mismatch: claimed {lam_v:g} {unit} at {temp_k:g} K, "
                            f"but exact Wien peak at {temp_k:g} K is {true_disp}{solar_note}."
                        ),
                    }
                    checked.append(rec_w)
                    contradictions.append(rec_w)

        # 12. v64.1 + v66.0 Phantom Image / Sight Receipt Spoofing Guard (closes fake "Quality 0.877" & bare "finish" fabrications!)
        if executed_organs is not None:
            o69_ran = any("organ69" in str(eo).lower() or "imagine" in str(eo).lower() for eo in executed_organs)
            if not o69_ran:
                phantom_hits = re.findall(
                    r"(?:Done\.\s*Quality\s+0\.\d+|Quality\s+0\.\d+\s*,\s*prompt\s+match\s+0\.\d+|"
                    r"Sight\s+(?:confirms|sees)\s+[^.\n]{8,90}|"
                    r"(?:all|both|every)\s+(?:rendered|generated)\s+locally[^.\n]{0,60}(?:verified|ready|controls)|"
                    r"here(?:'s|\s+is)\s+your\s+(?:fifth|sixth|seventh|eighth|ninth|tenth|final|next)\s+(?:and\s+final\s+)?(?:image|photo|picture|render))",
                    txt,
                    re.I,
                )
                if phantom_hits and not re.search(r"\b(?:did\s+not\s+render|no\s+images?\s+(?:were|was)\s+rendered|not\s+executed)\b", txt, re.I):
                    rec_ph = {
                        "kind": "PHANTOM_IMAGE_RECEIPT",
                        "claim": f"{len(phantom_hits)} fabricated visual/Sight receipt(s) with 0 Organ69_Imagine hops",
                        "ok": False,
                        "detail": (
                            f"Anti-spoofing lock: prose reports {len(phantom_hits)} completed image/Sight result(s) "
                            f"(e.g. `{phantom_hits[0][:72]}`), but Organ69_Imagine executed 0 times in this turn. "
                            "No images were rendered; re-run via Organ69_Imagine or Batch Studio."
                        ),
                    }
                    checked.append(rec_ph)
                    contradictions.append(rec_ph)

        # 13. v64.1 Optical Cavity g = 1 - L/R Formula & Stability Guard (catches g = 1 - L/2R slip!)
        m_wrong_g = re.search(r"\bg\s*=\s*1\s*-\s*L\s*/\s*\(?2\s*\*?\s*R\)?", txt, re.I)
        if m_wrong_g and not re.search(r"not\s+1\s*-\s*L\s*/\s*2R|instead\s+of\s+1\s*-\s*L\s*/\s*2R", txt, re.I):
            rec_cav = {
                "kind": "OPTICAL_CAVITY_FORMULA_ERROR",
                "claim": m_wrong_g.group(0),
                "ok": False,
                "detail": (
                    "Optical cavity formula error: the paraxial mirror g-parameter is g = 1 - L/R (NOT 1 - L/(2R)). "
                    "A symmetric cavity is stable iff 0 <= (1 - L/R)^2 <= 1 (i.e. 0 <= L <= 2R)."
                ),
            }
            checked.append(rec_cav)
            contradictions.append(rec_cav)
        else:
            m_cav_nums = re.search(
                r"R1\s*=\s*R2\s*=\s*(\d+(?:\.\d+)?)\s*m[^.\n]{0,40}\bL\s*=\s*(\d+(?:\.\d+)?)\s*m",
                txt,
                re.I,
            )
            if m_cav_nums:
                r_v, l_v = float(m_cav_nums.group(1)), float(m_cav_nums.group(2))
                if r_v > 0 and l_v > 2.0 * r_v * 1.01:
                    g_true = 1.0 - l_v / r_v
                    g2_true = g_true * g_true
                    claims_stable = bool(re.search(r"\bcavity\s+is\s+(?:geometrically\s+)?stable\b|\bgeometrically\s+stable\b", txt, re.I))
                    refutes_stable = bool(re.search(r"\bunstable\b|\bviolat(?:es?|ing)\s+(?:the\s+)?(?:paraxial\s+)?stability\b", txt, re.I))
                    if claims_stable and not refutes_stable:
                        rec_cs = {
                            "kind": "OPTICAL_CAVITY_FORMULA_ERROR",
                            "claim": f"R1=R2={r_v:g} m, L={l_v:g} m claimed stable",
                            "ok": False,
                            "detail": (
                                f"Optical cavity instability missed: for R1=R2={r_v:g} m and L={l_v:g} m, "
                                f"g = 1 - L/R = {g_true:.4f} so g1*g2 = {g2_true:.4f} > 1 (UNSTABLE; requires L <= {2.0*r_v:g} m)."
                            ),
                        }
                        checked.append(rec_cs)
                        contradictions.append(rec_cs)

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        suggested_heal_organ = suggest_self_heal_organ(contradictions)
        correction_note = ""
        if contradictions:
            bullets = "\n".join(f"- {c['detail']}" for c in contradictions[:4])
            correction_note = (
                f"\n\n**[Silent Claim Audit]** Exact CPU check caught {len(contradictions)} mathematical slip(s) in the prose above:\n"
                f"{bullets}"
            )
        return {
            "ok": len(contradictions) == 0,
            "claims_checked": len(checked),
            "verified_count": len(checked) - len(contradictions),
            "contradiction_count": len(contradictions),
            "contradictions": contradictions,
            "checked": checked[:12],
            "suggested_heal_organ": suggested_heal_organ,
            "correction_note": correction_note,
            "elapsed_ms": elapsed_ms,
            "gpu_vram_mb": 0.0,
        }


def suggest_self_heal_organ(contradictions: list[dict[str, Any]]) -> str:
    """
    v69.0 Pre-Commit Process Verifier (PRM) router:
    Maps empirical Organ 92 blind-spot contradiction kinds to the exact CPU organ
    capable of deterministically resolving the slip (raising self-heal closure rate).
    """
    if not contradictions:
        return ""
    kinds = {str(c.get("kind") or "").upper() for c in contradictions}
    if any(k in kinds for k in ("QUADRATIC_RESIDUE", "MODULAR_ARITHMETIC", "PRIMALITY", "EXACT_ARITHMETIC")):
        return "Organ102_FormalProofKernel"
    if "ISOTOPE_MZ_CONTRADICTION" in kinds:
        return "Organ73_ChemLab"
    if "OPTICAL_CAVITY_FORMULA_ERROR" in kinds or "EXPONENT_OR_DEFAULT_DRIFT" in kinds:
        return "Organ84_OpticsPhotonics"
    if "UNEXECUTED_ORGAN_CLAIM" in kinds or "FAILED_RECEIPT_OVERCLAIM" in kinds:
        return "Organ16_PythonExec"
    if "PHANTOM_IMAGE_RECEIPT" in kinds:
        return "Organ69_Imagine"
    return "Organ16_PythonExec"
