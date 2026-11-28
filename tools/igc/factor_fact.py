"""Detect trial-division loops on a large integer and report its true primality / prime factorization (Class D loop, Stage 2).

Pure standard-library analysis over the trailing non-empty reasoning lines; exact arithmetic comes from tools.igc.mathbackend.
No hints, no imperatives, and every emitted string is a standalone true mathematical fact.
"""
import re

from tools.igc.mathbackend import BadInput, NotCovered, _is_prime_small, run

MIN_N = 100
MAX_N = 10 ** 15
DIV_WINDOW = 24
PAIR_WINDOW = 40
MIN_DIVS = 5
MIN_PRIMES = 4
MIN_NON_DIVS = 3

_THOUSANDS_RE = re.compile(r'\b\d{1,3}(?:,\d{3})+\b')
_FRAC_RE = re.compile(r'\\(?:d|t)?frac\s*\{\s*(\d+)\s*\}\s*\{\s*(\d+)\s*\}')
_SLASH_DIV_RE = re.compile(r'(?<![\d.])(\d+)\s*(?://|/|÷|\\div\b)\s*(\d+)(?!\d|\.\d|\^)')
_MOD_RE = re.compile(r'(?<![\d.])(\d+)\s*(?:\\bmod\b|\\pmod\b|bmod\b|pmod\b|mod\b|%)\s*\{?\s*(\d+)\s*\}?(?!\d|\.\d|\^)')
_MID_RE = re.compile(r'(?<![\d.])(\d+)\s*\\(?:nmid|not\s*\\mid|mid)\b\s*(\d+)(?!\d|\.\d|\^)')
_MUL_RE = re.compile(
    r'(?<![\d.])(\d+)\s*(?:=|\\approx|≈)\s*(\d+)\s*(?:\*|×|·|\\times\b|\\cdot\b)\s*(\d+)(?!\d|\.\d|\^)'
)
_DIVIDE_VERB_RE = re.compile(r'(?i)\bdivid(?:e|ing)\s+(\d+)\s+by\s+(\d+(?:\s*(?:,|and|or)\s*\d+)*)')
_DIVISIBLE_RE = re.compile(r'(?i)\b(?:divisible|divided)\s+by\s+(\d+(?:\s*(?:,|and|or)\s*\d+)*)')
_INT_RE = re.compile(r'(?<![\d.])(\d+)(?!\d|\.\d)')


def _norm_line(line):
    """Strip LaTeX thin-comma separators and normalize thousands commas without merging comma-separated lists."""
    s = line.replace('{,}', ',')
    return _THOUSANDS_RE.sub(lambda m: m.group(0).replace(',', ''), s)


def _in_range(n):
    return MIN_N <= n <= MAX_N


def _unique_context_n(line):
    """Return the sole integer in [MIN_N, MAX_N] on a header line, if any."""
    nums = [int(m.group(1)) for m in _INT_RE.finditer(line) if _in_range(int(m.group(1)))]
    return nums[0] if len(nums) == 1 else None


def _extract_line_trials(line, prev_context_n):
    """Return (trials, ratios) extracted from one normalized line.

    trials: list of (N, d) with MIN_N <= N <= MAX_N and 2 <= d < N.
    ratios: list of (num, den) ratio pairs with both endpoints in [MIN_N, MAX_N] and num != den.
    """
    trials, ratios = [], []
    for pat in (_FRAC_RE, _SLASH_DIV_RE):
        for m in pat.finditer(line):
            n, d = int(m.group(1)), int(m.group(2))
            if _in_range(n) and 2 <= d < n:
                trials.append((n, d))
            if _in_range(n) and _in_range(d) and n != d:
                ratios.append((n, d))
    for m in _MOD_RE.finditer(line):
        n, d = int(m.group(1)), int(m.group(2))
        if _in_range(n) and 2 <= d < n:
            trials.append((n, d))
    for m in _MID_RE.finditer(line):
        d, n = int(m.group(1)), int(m.group(2))
        if _in_range(n) and 2 <= d < n:
            trials.append((n, d))
    for m in _MUL_RE.finditer(line):
        n, a, b = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if _in_range(n) and 2 <= min(a, b) and max(a, b) < n:
            # Record only the smaller factor as the trial divisor so the quotient is not double-counted.
            trials.append((n, min(a, b)))
    for m in _DIVIDE_VERB_RE.finditer(line):
        n = int(m.group(1))
        if _in_range(n):
            for ds in re.findall(r'\d+', m.group(2)):
                d = int(ds)
                if 2 <= d < n:
                    trials.append((n, d))
    for m in _DIVISIBLE_RE.finditer(line):
        before = line[:m.start()]
        ns = [int(k.group(1)) for k in _INT_RE.finditer(before) if _in_range(int(k.group(1)))]
        n = ns[-1] if ns else prev_context_n
        if n is not None and _in_range(n):
            for ds in re.findall(r'\d+', m.group(1)):
                d = int(ds)
                if 2 <= d < n:
                    trials.append((n, d))
    return trials, ratios


def _find_paired_partner(target_n, target_divs, ratio_hits, all_divs):
    """Return a paired numerator/denominator M for target_n (to include gcd(a, b)), or None."""
    best = None
    for idx, num, den in ratio_hits:
        if num != target_n and den != target_n:
            continue
        partner = num if den == target_n else den
        if not _in_range(partner) or partner == target_n:
            continue
        partner_as_num = partner == num
        p_divs = all_divs.get(partner, set())
        if partner in target_divs and not partner_as_num and len(p_divs) < 2:
            continue
        shared = len(target_divs & p_divs)
        score = (shared >= 2, len(p_divs) >= 2, partner_as_num, partner not in target_divs, idx, partner)
        if best is None or score > best[0]:
            best = (score, partner)
    return best[1] if best is not None else None


def _format_fact(n, partner=None):
    """Compute and format the exact primality or prime factorization (and optional gcd) via mathbackend."""
    try:
        if run('numbers.is_prime', n):
            core = f'${n}$ is prime'
        else:
            fac = run('numbers.factorint', n)
            parts = [f'{p}^{{{e}}}' if e > 1 else str(p) for p, e in sorted(fac.items())]
            rhs = ' \\times '.join(parts)
            core = f'${n} = {rhs}$'
        if partner is not None:
            a, b = min(n, partner), max(n, partner)
            g = run('numbers.gcd', a, b)
            return f'{core}; $\\gcd({a}, {b}) = {g}$.', (a, b)
        return f'{core}.', None
    except (BadInput, NotCovered):
        return None


def detect(lines, ignore=()):
    """Inspect trailing reasoning lines for an active Class D trial-division loop.

    Accepts either raw text (split by lines) or a sequence of line strings.
    Returns (n, fact_text, sorted_divisors, gcd_pair) or None.
    """
    raw = lines.splitlines() if isinstance(lines, str) else lines
    non_empty = [_norm_line(ln.strip()) for ln in raw if ln and ln.strip()]
    if not non_empty:
        return None

    pair_lines = non_empty[-PAIR_WINDOW:]
    div_offset = max(0, len(pair_lines) - DIV_WINDOW)

    div_window = {}
    last_line = {}
    all_divs = {}
    ratio_hits = []
    prev_context_n = None
    ignored = set(ignore)

    for idx, line in enumerate(pair_lines):
        trials, ratios = _extract_line_trials(line, prev_context_n)
        for a, b in ratios:
            ratio_hits.append((idx, a, b))
        for n, d in trials:
            all_divs.setdefault(n, set()).add(d)
            if idx >= div_offset and n not in ignored:
                div_window.setdefault(n, set()).add(d)
                last_line[n] = idx
        prev_context_n = _unique_context_n(line)

    candidates = []
    for n, divs in div_window.items():
        if len(divs) < MIN_DIVS:
            continue
        primes = sum(1 for d in divs if _is_prime_small(d) is True)
        if primes < MIN_PRIMES:
            continue
        non_divs = sum(1 for d in divs if n % d != 0)
        if non_divs < MIN_NON_DIVS:
            continue
        candidates.append((len(divs), last_line[n], n))

    if not candidates:
        return None

    _, _, best_n = max(candidates)
    divs = div_window[best_n]
    partner = _find_paired_partner(best_n, divs, ratio_hits, all_divs)
    formatted = _format_fact(best_n, partner)
    if formatted is None:
        return None
    fact_text, gcd_pair = formatted
    return best_n, fact_text, sorted(divs), gcd_pair
