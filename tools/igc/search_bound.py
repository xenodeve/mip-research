"""--search-bound: a trial division past the square root is over, by mathematics (loop plan, 2026-11-15).

The case, stated without a set: the model searches for a factor of N by dividing N by one divisor after another, and goes on with
divisors past sqrt(N). A factor of N above its root pairs with one below it, so past the root no new factor can turn up: the search is
finished whatever the question is, and the text after that point is a loop the counting check's guard (`--guard-progress`) lets go
because each round's divisor is new. Measured on stored records (results/loop-latency): 61-83 % of the tokens on trial division, by arm,
are past the root; the model goes on even after writing `12301 is prime` itself.

The action (the developer, 2026-11-15: "close it and tell the model, so the KV cache and self-attention hold the fact"): software states
the search's result, exact (MathBackend `numbers.factorint`): `$12301$ is prime.` or `$73388 = 2^{2} \\times 7 \\times 2621$.`, then the
close the phase already has (the loop close in the thinking, the answer close in the final answer). The statement is true however the
search was done, so it is complete even when the model skipped divisors below the root.

Detection: in the last LINES lines of the phase, one dividend N divided by at least SEARCH distinct divisors (a search, as
`loop_class._search` defines it), and its last PAST lines that divide N all with a divisor below N, past isqrt(N), and larger than the
line before. One past-root line can be a check; PAST in a row, each with a new larger divisor, is the search going on past its end.
"""
import re
from math import isqrt

DIV = re.compile(r'(-?\d{3,})\s*(?:/|\\div|÷|\bmod\b|\\bmod|\\pmod\{?|\brem\b)\s*\(?(\d+)')
LINES, SEARCH, PAST = 60, 5, 3


def past_root_search(text):
    """(N, divisor) of a trial division of N gone past sqrt(N) at the end of `text`, or None."""
    lines = [l for l in text.split('\n') if l.strip()][-LINES:]
    by, hits = {}, []
    for i, line in enumerate(lines):
        for a, b in DIV.findall(line):
            n, d = int(a.lstrip('-')), int(b)
            if n < 4 or not 2 <= d < n:   # a trial divisor is below N (`5647 / 1237763` is a fraction, not a trial)
                continue
            by.setdefault(n, set()).add(d)
            hits.append((i, n, d))
    if not hits:
        return None
    # the number searched: the dividend with the most different divisors, the larger on a tie. Long division by hand writes a partial
    # dividend under each trial divisor (`1110617 / 31.` then `111 / 31 = 3 rem 18`), so the last line's dividend can be a partial one
    n = max(by, key=lambda m: (len(by[m]), m))
    if len(by[n]) < SEARCH:
        return None
    last = {}   # the last divisor on each line that divides n, in line order
    for i, m, d in hits:
        if m == n:
            last[i] = d
    tail = list(last.values())[-PAST:]
    root = isqrt(n)
    # past the root, and moving on: a search tries a new, larger divisor each line (one fraction written again is no search)
    if len(tail) == PAST and all(d > root for d in tail) and all(a < b for a, b in zip(tail, tail[1:])):
        return n, tail[-1]
    return None


def search_fact(n):
    """The search's result for n, exact: `$n$ is prime.` or `$n = p^{e} \\times q$.`; None when MathBackend refuses."""
    from tools.igc.mathbackend import run, NotCovered, BadInput
    try:
        f = run('numbers.factorint', n)
    except (NotCovered, BadInput):
        return None
    if f == {n: 1}:
        return f'${n}$ is prime.'
    parts = [f'{p}^{{{e}}}' if e > 1 else str(p) for p, e in sorted(f.items())]
    return f'${n} = ' + ' \\times '.join(parts) + '$.'
