"""bed2_reach.py: what the gated mechanisms can meet on test bed 2 (scripts/pc/bed2_rows.py), on the tree in hand. PC only; no model.

  python scripts/pc/bed2_reach.py ROWS.jsonl [--dollar]        (run from the repo root of the tree to measure)

Per row: the form trust_gate gives the question (form_of); the value --system-route (a) writes at once (tir4b's route_at_start through
the stub rollout of tools/test_review_1126, the real path) and whether it equals the gold; whether the gold passes act_allowed for
'close' (--verified-candidate-close) and 'write' (--system-route (b), --verified-close); whether a wrong value (gold + 1) passes
'wrong_path' (--wrong-path) and 'return' (--system-route (c)); for a non-integer gold, that its integer part (floor and truncation) is
refused, as the rulings of 2026-11-26 say. `--dollar` measures a presentation variant (the formulas of `Solve <eq> for <x>.` put in
`$...$`), for information only: the bed's rows are the dataset's text.

What each mechanism can meet: --verified-candidate-close and --wrong-path meet a row only when the gate trusts its form (a right
candidate for the close, a false one for the wrong path); with --system-route a row route (a) answers is answered with no thinking,
so neither meets it there. Prints per module, ids and counts only, never question text; the reasons for a refusal are the gate's own.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def dollar(q):
    m = re.match(r'Solve (.+) for ([a-z])\.(\s.*)?$', q, re.S)
    return f'Solve ${m.group(1)}$ for ${m.group(2)}$.' + (m.group(3) or '') if m else q


def frac_text(v):
    return str(v.numerator) if v.denominator == 1 else f'{v.numerator}/{v.denominator}'


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    from tools.igc import trust_gate as tg
    from tools.test_review_1126 import route_a
    rows = [json.loads(line) for line in Path(argv[0]).read_text(encoding='utf-8').splitlines() if line.strip()]
    use_dollar = '--dollar' in argv
    per = defaultdict(Counter)
    refusals = defaultdict(Counter)
    for r in rows:
        q = dollar(r['question']) if use_dollar else r['question']
        c = per[r['group']]
        c['rows'] += 1
        form = tg.form_of(q)
        c['form: ' + form] += 1
        gold = Fraction(r['answer'].replace(' ', ''))   # DeepMind golds here are integers or p/q
        wrote = route_a(q)
        if wrote is not None:
            c['route (a) answers'] += 1
            try:
                c['route (a) = gold'] += Fraction(str(wrote)) == gold
            except (ValueError, ZeroDivisionError):
                c['route (a) value unreadable'] += 1
        g = frac_text(gold)
        for act in ('close', 'write'):
            ok, why = tg.act_allowed(act, q, g)
            c[f'gold {act} allowed'] += ok
            if not ok:
                refusals[(r['group'], act)][why] += 1
        wrong = frac_text(gold + 1)
        for act in ('wrong_path', 'return'):
            ok, why = tg.act_allowed(act, q, wrong)
            c[f'gold+1 {act} allowed'] += ok
            if not ok:
                refusals[(r['group'], act)][why] += 1
        if gold.denominator != 1:
            c['non-integer gold'] += 1
            for part in {Fraction(gold.numerator // gold.denominator), Fraction(int(gold))}:
                ok, why = tg.act_allowed('wrong_path', q, frac_text(part))
                c['integer part wrong_path allowed (should be 0)'] += ok
        trusted = form in tg.TRUSTED_FORMS
        c['meets vcc / wrong-path (no route)'] += trusted
        c['meets vcc / wrong-path (with route)'] += trusted and wrote is None
    total = Counter()
    for grp, c in per.items():
        total.update(c)
        print(grp, dict(c))
    print('TOTAL', dict(total))
    for (grp, act), why in sorted(refusals.items()):
        print('refused', grp, act, dict(why))


if __name__ == '__main__':
    main()
