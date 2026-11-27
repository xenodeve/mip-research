"""bed4_power.py: rows needed per arm for select_best.py's rule (a lead of at least 2 discordant pairs and a one-sided sign test
p < 0.05) to pass with 80 % chance, by the baseline's miss share p on the rows and the arm's fix rate f (bed 4, 2026-11-27).

The model is bed 3's (scripts/pc/bed3_rows.py, p_pass), computed exactly instead of simulated: each (row, seed) pair draws the
baseline's miss with p and the arm's with p (1 - f), independently, so a pair is a win (baseline wrong, arm right) with
pw = p (1 - p (1 - f)) and a loss with pl = p (1 - f) (1 - p). With N = rows x seeds pairs, the discordant count d is Binomial(N,
pw + pl) and, given d, the wins are Binomial(d, pw / (pw + pl)); the rule passes when d >= 5 and the wins reach min_wins(d). An arm
that turns right answers wrong is the trade-off part's to find, not this one's. CPU only.

  python -I scripts/pc/bed4_power.py
"""
import math


def min_wins(n, alpha=0.05):
    for k in range(n + 1):
        tail = sum(math.comb(n, j) for j in range(k, n + 1)) / 2 ** n
        if tail < alpha and 2 * k - n >= 2:
            return k
    return None


_NEED = {}


def need(n):
    """min_wins(n) by the exact integer sums for n <= 60 (select_best.py's own range), by the float tail above (lgamma; the
    difference from the exact sums is below 1e-12, far from the 0.05 bound)."""
    if n not in _NEED:
        if n <= 60:
            _NEED[n] = min_wins(n)
        else:
            pmf = _binom_pmf(n, 0.5)
            tail, k = 0.0, n + 1
            while k > 0 and tail + pmf[k - 1] < 0.05:
                k -= 1
                tail += pmf[k]
            _NEED[n] = max(k, (n + 2 + 1) // 2)
    return _NEED[n]


def _binom_pmf(n, q):
    """The pmf of Binomial(n, q) as a list (log-space, so n in the thousands is fine)."""
    if q <= 0:
        return [1.0] + [0.0] * n
    if q >= 1:
        return [0.0] * n + [1.0]
    lq, l1 = math.log(q), math.log1p(-q)
    return [math.exp(math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1) + k * lq + (n - k) * l1) for k in range(n + 1)]


def _tail(d, r, k):
    """P(Binomial(d, r) >= k)."""
    if k is None or k > d:
        return 0.0
    return sum(_binom_pmf(d, r)[k:])


def p_pass(p, f, rows, seeds):
    pw, pl = p * (1 - p * (1 - f)), p * (1 - f) * (1 - p)
    q = pw + pl
    if q == 0:
        return 0.0
    r = pw / q
    total = 0.0
    for d, pd in enumerate(_binom_pmf(rows * seeds, q)):
        if d >= 5 and pd > 1e-12:
            total += pd * _tail(d, r, need(d))
    return total


def rows_needed(p, f, seeds, target=0.8, top=400):
    """The fewest rows with p_pass >= target, by bisection (p_pass grows with the rows but for the sign test's steps; the answer is
    checked one row below, so a step can only make it one too large), or None above `top`."""
    if p_pass(p, f, top, seeds) < target:
        return None
    lo, hi = 1, top
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if p_pass(p, f, mid, seeds) >= target:
            hi = mid
        else:
            lo = mid
    return hi


def main():
    print('discordant pairs needed (wins of n): ' + ', '.join(f'{need(n)} of {n}' for n in (5, 6, 8, 10, 12, 15, 20, 25, 30, 40)))
    print('rows needed for an 80 % chance to pass (p: the baseline\'s miss share on the rows; f: the arm\'s fix rate; >400: more than 400):')
    for seeds in (2, 4):
        for p in (0.3, 0.5, 0.7, 0.9):
            print(f'  seeds {seeds}, p {p}: ' + '; '.join(f'f={f}: {rows_needed(p, f, seeds) or ">400"}'
                                                       for f in (0.07, 0.3, 0.5, 0.6, 0.75)))


if __name__ == '__main__':
    main()
