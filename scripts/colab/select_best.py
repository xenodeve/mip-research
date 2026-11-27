"""select_best.py: the final stage's choice of the best configuration (Colab session 3, stage `pb-select`; the developer's decision of
2026-11-27: "winners per point chosen by a rule written before any result ... a tie adopts nothing; then the combination against
control on rows nobody has seen"). It reads the main stage's records and writes the combination the stage `pb-run` runs as `final`
and `bx-final` (scripts/colab/run_sandbox_available.sh, FINAL_FLAGS). Label of every input: 4B NVFP4 W4A8 · llama.cpp+MIP · Colab
(the card of the session).

  python3 select_best.py --pc /content/pc_out/pilot --out /content/pb_out/final.json
  python3 select_best.py --largest --out FILE      # the largest combination the rule can choose (the smoke's stand-in, the tests)

THE RULE (written 2026-11-27, before any record of the main stage exists; nothing below may change after the session starts)

Inputs. Each arm's `records.json` in its folder under --pc (a cut arm's file holds its finished answers; nothing else is read). An
answer is a (question id, sample) pair. It is right by the rule score when the record's `right` is true, and right by the exact scorer
when `exact.verdict` is `right`. "cannot decide" counts as not right. No API reader runs on the VM; the PC reads the reader's score
afterwards and reports it apart; it changes nothing chosen here.

One comparison: a variant arm against its reference arm, on the pairs both arms answered. Let k be the pairs only the variant got right
and m the pairs only the reference got right. Under one scorer the variant wins when k - m >= 2 (MIN_NET) and the one-sided sign test
on the k + m discordant pairs gives P(X >= k | n = k + m, 1/2) < 0.05 (ALPHA). The variant is adopted only when it wins under BOTH
scorers. Anything less (a tie, a smaller lead, a lead under one scorer only) adopts nothing: the reference stays. The smallest win is
5-0 (p = 1/32); 4-0 (p = 1/16) and 6-1 (p = 8/128 = 1/16) do not win.

Two beds. A point measured on both beds (stack, --verified-close, --system-route) pools its two comparisons' pairs (the beds share no
question) and wins only when the pooled pairs win under both scorers AND the reference does not win against the variant, by the same
test, on either bed alone.

The points, in this order, each with its reference and its variants (listed from the least software to the most):
  1. stack           MATH `control` against `stack`, bed 2 `bx-control` against `bx-stack` (two beds). The base is smoke_l4.BEST_STACK,
                     unless control wins against the stack: then the base is control's empty set.
  2. single flags    MATH `st-<name>` against `stack`, one point per flag of smoke_l4.SINGLE_FLAGS except --verified-close (point 3).
                     Each adopted flag is added to the base; none is adopted when the base is control's (they were measured on the stack).
  3. --verified-close   MATH `st-verified-close` against `stack`, bed 2 `bx-vclose` against `bx-control` (two beds); when the base
                     is control's, bed 2 alone (its MATH comparison was made on the stack).
  4. convention      MATH `convention` (--write-convention think) against `control`; `convsys` (--write-convention system) is measured
                     and reported but never adopted: a system line that guides is a hint (AGENTS.md, "no hints at all").
  5. Sandbox         MATH `tool`, `fence`, `open`, `open-cr` against `control`.
  6. wrong path      bed 2 `bx-wp-silent`, `bx-wp-check`, `bx-wp-fact` against `bx-control`; `bx-wp-sentence` is measured only (a
                     fixed sentence in software's voice is a hint).
  7. --verified-candidate-close   bed 2 `bx-vcc` against `bx-control`.
  8. --system-route  MATH `best-route` against `best`, bed 2 `bx-best-route` against `bx-best` (two beds: the route on top of the
                     combined arm, where the final arm will use it).
When several variants of one point win, the one with the largest lead is taken (the smaller of its two scorers' k - m), then the
smaller p (the larger of its two scorers' p), then the earlier in the list above. A variant's flags are its arm's own flags less its
reference arm's (smoke_l4.arm_table: the one source of the launcher's flags).

Measured and reported, never used to choose: `best` against `control`, `bx-best` against `bx-control`, `bx-conv` against `bx-control`,
`bx-route` against `bx-control`, `bx-stack-all` against `bx-stack`, `open-cr` against `open`, and the hint arms above.

The combination: the base, then the adopted single flags, --verified-close, the convention, the Sandbox variant, the wrong-path variant,
--verified-candidate-close and --system-route, in that order. It is checked by tir4b itself (its argparse, write_convention,
sandbox_available, flag_checks) under the record-only set; if tir4b refuses it, the adopted variant with the smallest lead is dropped,
then the next, until tir4b accepts (each drop recorded in the JSON). With nothing adopted and the stack kept, `final` is the stack
alone.

Output (JSON): `flags` (the combination, one word each), `base`, `adopted` {point: variant or null}, `comparisons` (every comparison:
arms, beds, per scorer pairs, k, m, p, win), `dropped` (by the tir4b check), `missing` (arms with no records), `rule` (this text).
"""
import argparse
import importlib.util
import json
import math
import shlex
import sys
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MIN_NET = 2       # the developer's brief of 2026-11-27: a lead of at least 2 pairs
ALPHA = 0.05      # the same one-sided sign test as the PC layer's gate (AGENTS.md, "The PC layer")
SCORERS = ('rule', 'exact')
HINTS = ('convsys', 'bx-wp-sentence')   # measured only, never adopted (AGENTS.md "no hints at all")


def smoke():
    spec = importlib.util.spec_from_file_location('smoke_l4_for_select', HERE / 'smoke_l4.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


SM = smoke()
SINGLE = tuple(f'st-{n}' for n, _ in SM.SINGLE_FLAGS if n != 'verified-close')
# (point, [(variant, reference, bed), ...] per variant group) in the rule's order; a point with one entry per bed pools its beds
POINTS = (
    ('stack', [[('control', 'stack', 'math'), ('bx-control', 'bx-stack', 'bed2')]]),
) + tuple((f'single {a[3:]}', [[(a, 'stack', 'math')]]) for a in SINGLE) + (
    ('verified-close', [[('st-verified-close', 'stack', 'math'), ('bx-vclose', 'bx-control', 'bed2')]]),
    ('convention', [[('convention', 'control', 'math')], [('convsys', 'control', 'math')]]),
    ('sandbox', [[(v, 'control', 'math')] for v in ('tool', 'fence', 'open', 'open-cr')]),
    ('wrong-path', [[(v, 'bx-control', 'bed2')] for v in ('bx-wp-silent', 'bx-wp-check', 'bx-wp-fact', 'bx-wp-sentence')]),
    ('verified-candidate-close', [[('bx-vcc', 'bx-control', 'bed2')]]),
    ('system-route', [[('best-route', 'best', 'math'), ('bx-best-route', 'bx-best', 'bed2')]]),
)
REPORTED = (('best', 'control'), ('bx-best', 'bx-control'), ('bx-conv', 'bx-control'), ('bx-route', 'bx-control'),
            ('bx-stack-all', 'bx-stack'), ('open-cr', 'open'))
ORDER = ['stack'] + [f'single {a[3:]}' for a in SINGLE] + ['verified-close', 'convention', 'sandbox', 'wrong-path',
                                                            'verified-candidate-close', 'system-route']


def sign_p(k, n):
    """One-sided sign test: P(X >= k) for X ~ Binomial(n, 1/2); 1.0 when n is 0."""
    if n <= 0:
        return 1.0
    return sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n


def is_right(rec, scorer):
    if scorer == 'rule':
        return bool(rec.get('right'))
    return (rec.get('exact') or {}).get('verdict') == 'right'


def load(pc, arm):
    """{(id, sample): record} of an arm's records.json, or None when there is none."""
    f = Path(pc) / arm / 'records.json'
    if not f.exists():
        return None
    try:
        recs = json.loads(f.read_text(encoding='utf-8'))
    except ValueError:
        return None
    return {(r['id'], r.get('sample', 0)): r for r in recs if 'id' in r}


def counts(variant, reference):
    """Per scorer: pairs both answered, k (only the variant right), m (only the reference right), p, win."""
    out = {}
    both = sorted(set(variant or {}) & set(reference or {}))
    for s in SCORERS:
        k = sum(1 for key in both if is_right(variant[key], s) and not is_right(reference[key], s))
        m = sum(1 for key in both if is_right(reference[key], s) and not is_right(variant[key], s))
        p = sign_p(k, k + m)
        out[s] = dict(pairs=len(both), k=k, m=m, p=p, win=(k - m >= MIN_NET and p < ALPHA))
    return out


def wins(c):
    return all(c[s]['win'] for s in SCORERS)


def compare(pc, entries, cache):
    """One variant group (one entry per bed): the pooled counts, each bed's own and its reverse, and whether the variant wins."""
    def recs(arm):
        if arm not in cache:
            cache[arm] = load(pc, arm)
        return cache[arm]
    pooled_v, pooled_r, beds = {}, {}, []
    for variant, reference, bed in entries:
        v, r = recs(variant) or {}, recs(reference) or {}
        pooled_v.update({(bed,) + key: x for key, x in v.items()})
        pooled_r.update({(bed,) + key: x for key, x in r.items()})
        beds.append(dict(variant=variant, reference=reference, bed=bed, counts=counts(v, r), reverse_win=wins(counts(r, v))))
    pooled = counts(pooled_v, pooled_r)
    win = wins(pooled) and not (len(entries) > 1 and any(b['reverse_win'] for b in beds))
    return dict(variant=entries[0][0], beds=beds, pooled=pooled, win=win, hint=entries[0][0] in HINTS)


def lead(c):
    return min(c['pooled'][s]['k'] - c['pooled'][s]['m'] for s in SCORERS)


def worst_p(c):
    return max(c['pooled'][s]['p'] for s in SCORERS)


def extra_flags(table, variant, reference):
    """The variant arm's own flags less its reference arm's (a prefix of them)."""
    v, r = table[variant], table[reference]
    if v[:len(r)] != r:
        raise ValueError(f'{variant}\'s flags do not start with {reference}\'s')
    return v[len(r):]


def tir4b_accepts(flags):
    """(True, '') when tir4b parses the record-only set + `flags` and its argument refusals pass; (False, why) otherwise."""
    sys.path.insert(0, str(ROOT))
    from tools.igc import tir4b
    import argparse as ap
    argv = ['run', '--model', 'm', '--server', 'http://127.0.0.1:1', '--rows', 'r.jsonl', '--out', 'o', '--ids',
            '--channel-port', '8096'] + shlex.split(SM.PILOT_RECORD_ONLY) + list(flags)
    seen = {}
    try:
        with mock.patch.object(tir4b, 'run', side_effect=lambda a: seen.update(vars(a))):
            tir4b.main(argv)
        ns = ap.Namespace(**seen)
        tir4b.write_convention(ns)
        tir4b.sandbox_available(ns)
        tir4b.flag_checks(ns)
    except SystemExit as e:
        return False, str(e)
    return True, ''


def combine(base, chosen, table):
    """The combination's flags: the base, then each adopted variant's own flags in the rule's order."""
    flags = list(base)
    for point in ORDER:
        if point == 'stack' or not chosen.get(point):
            continue
        variant, reference = chosen[point]
        flags += extra_flags(table, variant, reference)
    return flags


def choose(pc):
    table = SM.arm_table({})
    cache, comparisons, chosen, leads = {}, [], {}, {}
    stack_kept = True
    for point, groups in POINTS:
        if point == 'verified-close' and not stack_kept:   # its MATH comparison was made on the stack: bed 2 alone
            groups = [[e for e in g if e[2] == 'bed2'] for g in groups]
        results = [compare(pc, g, cache) for g in groups]
        for r in results:
            comparisons.append(dict(point=point, **r))
        if point == 'stack':
            stack_kept = not results[0]['win']   # the variant here is control: its win drops the stack
            continue
        if point.startswith('single ') and not stack_kept:
            continue
        winners = [(i, r) for i, r in enumerate(results) if r['win'] and not r['hint']]
        if winners:
            i, best = min(winners, key=lambda ir: (-lead(ir[1]), worst_p(ir[1]), ir[0]))
            chosen[point] = (best['variant'], groups[i][0][1])
            leads[point] = lead(best)
    for variant, reference in REPORTED:
        comparisons.append(dict(point='reported', **compare(pc, [(variant, reference, 'math' if not variant.startswith('bx-') else 'bed2')],
                                                            cache)))
    base = shlex.split(SM.BEST_STACK) if stack_kept else []
    dropped = []
    flags = combine(base, chosen, table)
    ok, why = tir4b_accepts(flags)
    while not ok and chosen:
        point = min(chosen, key=lambda p: (leads[p], -ORDER.index(p)))
        dropped.append(dict(point=point, variant=chosen.pop(point)[0], refused=why))
        flags = combine(base, chosen, table)
        ok, why = tir4b_accepts(flags)
    if not ok:
        raise SystemExit(f'tir4b refuses even the base: {why}')
    missing = sorted(a for a, recs in cache.items() if recs is None)
    return dict(flags=flags, base='stack' if stack_kept else 'control',
                adopted={p: (chosen[p][0] if p in chosen else None) for p in ORDER if p != 'stack'},
                comparisons=comparisons, dropped=dropped, missing=missing, min_net=MIN_NET, alpha=ALPHA,
                rule=__doc__[__doc__.index('THE RULE'):__doc__.index('Output (JSON)')].strip())


def largest_combination(sandbox='open-cr', wrong_path='bx-wp-fact'):
    """The combination with every non-hint point adopted (the Sandbox and wrong-path variants as given): the smoke's stand-in for
    `final`, and what the tests check tir4b accepts."""
    table = SM.arm_table({})
    chosen = {f'single {a[3:]}': (a, 'stack') for a in SINGLE}
    chosen.update({'verified-close': ('st-verified-close', 'stack'), 'convention': ('convention', 'control'),
                   'sandbox': (sandbox, 'control'), 'wrong-path': (wrong_path, 'bx-control'),
                   'verified-candidate-close': ('bx-vcc', 'bx-control'), 'system-route': ('best-route', 'best')})
    return combine(shlex.split(SM.BEST_STACK), chosen, table)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--pc', help="the main stage's arm folders (OUT/MODE of run_sandbox_available.sh)")
    ap.add_argument('--out', required=True)
    ap.add_argument('--largest', action='store_true', help='write the largest combination (no records read)')
    a = ap.parse_args(argv)
    if a.largest:
        flags = largest_combination()
        ok, why = tir4b_accepts(flags)
        if not ok:
            raise SystemExit(f'tir4b refuses the largest combination: {why}')
        res = dict(flags=flags, base='stack', largest=True)
    else:
        if not a.pc:
            ap.error('--pc is required unless --largest')
        res = choose(a.pc)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps(dict(flags=res['flags'], base=res['base'], adopted=res.get('adopted'), dropped=res.get('dropped'),
                          missing=res.get('missing'))), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
