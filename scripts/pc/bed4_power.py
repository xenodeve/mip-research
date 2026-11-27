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


def p_pass_rows(ps, f, seeds):
    """The chance to pass on rows whose baseline miss shares differ (ps), computed exactly: a dynamic program over the (wins, losses)
    of the rows x seeds pairs, then the rule on every (wins, losses) with at least 5 discordant pairs."""
    dist = {(0, 0): 1.0}
    for p in ps:
        pw, pl = p * (1 - p * (1 - f)), p * (1 - f) * (1 - p)
        for _ in range(seeds):
            nxt = {}
            for (w, l), pr in dist.items():
                for key, q in (((w + 1, l), pw), ((w, l + 1), pl), ((w, l), 1 - pw - pl)):
                    if q > 0:
                        nxt[key] = nxt.get(key, 0.0) + pr * q
            dist = nxt
    return sum(pr for (w, l), pr in dist.items() if w + l >= 5 and w >= need(w + l))


def smoothed(m, n):
    """The baseline's miss share on a question, (m + 1) / (n + 2) (bed 3's p_of)."""
    return (m + 1) / (n + 2)


# Each arm's own A rows (results/bed4/ids.json) with the baseline's misses on record (near-current Colab L4 stack runs where the
# question ran there, else the PC layer's token-channel runs: bed 3 section 2 and mip-work/bed3/pool.json; round 9's control, whose
# per-question counts are not on this machine, at 2 of 2 samples missed: the selection was "missed", so (2 + 1) / (2 + 2)) and the
# fix rate f from section 7 of the plan (on record, or assumed 0.5).
STACK_P = {'dm_div_big-2783': (1, 6), 'dm_div_big-4138': (4, 6), 'dm_div_big-535': (2, 6), 'dm_div_big-565': (3, 5),
           'dm_div_big-9520': (3, 6), 'dm_mul_div_longer-8068': (1, 6), 'dm_simplify_surd-9937': (1, 6), 'dm_div_big-5070': (3, 4),
           'dm_div_big-9991': (2, 4), 'dm_simplify_surd-3480': (1, 4), 'dm_swr_p_sequence-3480': (2, 4), 'dm_swr_p_sequence-9951': (1, 4)}
ARMS = {
    'stack vs control (18 rows, f 0.75 on record)': ([smoothed(2, 2)] * 17 + [smoothed(1, 2)], 0.75, (2, 4)),
    'bx-route vs control (7 rows, route (a) right on all: f 1.0 by the audit)': ([smoothed(2, 2)] * 7, 1.0, (2, 4)),
    'st-closing-line (8 rows, f 0.6 on record)': ([smoothed(*STACK_P[q]) for q in ('dm_div_big-2783', 'dm_div_big-4138', 'dm_div_big-5070',
                                                   'dm_div_big-535', 'dm_div_big-565', 'dm_div_big-9520', 'dm_div_big-9991',
                                                   'dm_mul_div_longer-8068')], 0.6, (2, 4)),
    'st-suppress-wrong (6 rows, f 0.5 assumed)': ([smoothed(*STACK_P[q]) for q in ('dm_div_big-2783', 'dm_div_big-4138', 'dm_div_big-535',
                                                   'dm_div_big-565', 'dm_div_big-9991', 'dm_mul_div_longer-8068')], 0.5, (2, 4)),
    'st-relation-put (6 rows, f 0.5 assumed)': ([smoothed(*STACK_P[q]) for q in ('dm_div_big-2783', 'dm_div_big-4138', 'dm_div_big-565',
                                                 'dm_div_big-9520', 'dm_simplify_surd-3480', 'dm_simplify_surd-9937')], 0.5, (2, 4)),
}


def main():
    print('discordant pairs needed (wins of n): ' + ', '.join(f'{need(n)} of {n}' for n in (5, 6, 8, 10, 12, 15, 20, 25, 30, 40)))
    print('rows needed for an 80 % chance to pass (p: the baseline\'s miss share on the rows; f: the arm\'s fix rate; >400: more than 400):')
    for seeds in (2, 4):
        for p in (0.3, 0.5, 0.7, 0.9):
            print(f'  seeds {seeds}, p {p}: ' + '; '.join(f'f={f}: {rows_needed(p, f, seeds) or ">400"}'
                                                       for f in (0.07, 0.3, 0.5, 0.6, 0.75)))
    print('each arm on its own A rows (chance to pass, exact):')
    for name, (ps, f, seeds) in ARMS.items():
        print(f'  {name}: mean p {sum(ps) / len(ps):.2f}; ' + '; '.join(f'{s} seeds {p_pass_rows(ps, f, s):.2f}' for s in seeds))


if __name__ == '__main__':
    main()
