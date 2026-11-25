"""value_audit2.py: every value software put or steered, checked by a second evaluator written apart from the one that produced it
(master plan C7). CPU only, standard library only for the check itself.

Why: the audits before re-evaluated each value with tools.igc.mathexpr, the evaluator that had produced it, and four wrong steered values
passed (`171 / 2221234 \\times 10^6` steered as 171/2221234000000). This one shares no code with mathexpr or exactexpr (tools/igc/second_eval.py). It reads a small
grammar and follows the standard precedence strictly: `^` binds tightest (right to left, an integer exponent), then unary sign, then `*`
and `/` strictly left to right (`a / b \\times 10^k` is (a/b) x 10^k), then `+` and `-` left to right. What it cannot read is reported as
"not checked" with the reason, never guessed: an implicit product after a division in its term (`6/2(1+2)`: two readings; `-572(1764)`
and `3! 1!` have one and are read), a factorial after a power, a letter or function (`\\binom`, `gcd`, `\\sin`), `%`, a congruence's
modulus. A value with a root that is not rational, or pi, is compared in 60-digit decimals; `\\pm` is checked for both signs.

The values it compares, as the record spells them: an integer, a/b, a terminating decimal, a decimal cut with `...` (the digits must be the
exact value's cut toward zero at those places), `q rem r` / `q \\text{ rem } r` (N = d q + r, 0 <= r < |d|, for an expression N / d of
integers), `a \\equiv b` (only a = the value is checked), a tuple (componentwise).

Events read: every event in results/**/records.json that has `expr` and `value` (`inline value`, `steered value`, `question value`).

Then, for every value that differs, the current evaluators (tools.igc.mathexpr.evaluate and tools.igc.exactexpr.evaluate, after the
2026-11-25 fix) are asked for the same expression: a value, or a refusal.

    python scripts/pc/value_audit2.py [--out results/value-audit2.txt]
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


# The second evaluator and the comparison of a recorded value live in tools/igc/second_eval.py (master plan I9), which also guards
# the puts under --two-evaluators; this audit reads every stored event with it.
sys.path.insert(0, str(ROOT))
from tools.igc.second_eval import NotChecked, check  # noqa: E402


# ------------------------------------------------------------------------------------------------------------------- the current evaluators

def current(expr):
    sys.path.insert(0, str(ROOT))
    out = []
    try:
        from tools.igc.mathexpr import evaluate
        v = evaluate(expr)
        out.append(f'mathexpr {v}' if v is not None else 'mathexpr refused')
    except Exception as e:   # noqa: BLE001 - a crash is reported, not hidden
        out.append(f'mathexpr crash {type(e).__name__}')
    try:
        from tools.igc.exactexpr import evaluate as ex, NotExact
        try:
            v = ex(expr)
            r = v.rational() if v is not None and hasattr(v, 'rational') else v
            out.append('exactexpr refused' if v is None else f'exactexpr {r if r is not None else v}')
        except NotExact as e:
            out.append(f'exactexpr refused ({e})')
    except Exception as e:   # noqa: BLE001
        out.append(f'exactexpr crash {type(e).__name__}')
    return '; '.join(out)


def context(text, expr, value):
    """The text around the first place the record writes the expression followed by `=` and the value (or the expression alone)."""
    for probe in (expr, expr.replace(' ', '')):
        i = text.find(probe)
        while i >= 0:
            tail = text[i + len(probe):i + len(probe) + 80]
            if re.match(r'\s*\$?\s*=', tail):
                return text[max(0, i - 220):i + len(probe) + 220].replace('\n', ' / ')
            i = text.find(probe, i + 1)
    i = text.find(expr)
    return text[max(0, i - 220):i + len(expr) + 220].replace('\n', ' / ') if i >= 0 else '(expression not found in the text)'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out')
    args = ap.parse_args()
    lines = []
    say = lines.append
    total = Counter()
    reasons = Counter()
    differs = []
    for f in sorted(ROOT.glob('results/**/records.json')):
        rel = f.relative_to(ROOT).as_posix()
        c = Counter()
        for r in json.loads(f.read_text(encoding='utf-8')):
            for e in r.get('events') or []:
                if 'expr' not in e or 'value' not in e:
                    continue
                c['events'] += 1
                try:
                    verdict, mine, detail = check(e['expr'], e['value'])
                except NotChecked as why:
                    c['not checked'] += 1
                    reasons[str(why)] += 1
                    continue
                except (ZeroDivisionError, OverflowError, RecursionError, ValueError) as why:
                    c['not checked'] += 1
                    reasons[type(why).__name__] += 1
                    continue
                c['checked'] += 1
                c[verdict] += 1
                if detail:
                    c['~' + detail] += 1
                if verdict == 'differ':
                    differs.append((rel, r['id'], r.get('sample'), r.get('right'), e, mine, context(r.get('text') or '', e['expr'],
                                                                                                    e['value'])))
        total.update(c)
        how = ', '.join(f'{k[1:]} {v}' for k, v in sorted(c.items()) if k.startswith('~'))
        say(f"{rel}: events {c['events']}, checked {c['checked']}, agree {c['agree']}, differ {c['differ']}, "
            f"not checked {c['not checked']}" + (f" (of the checked: {how})" if how else ''))
    say(f"TOTAL: events {total['events']}, checked {total['checked']}, agree {total['agree']}, differ {total['differ']}, "
        f"not checked {total['not checked']}")
    say('not checked, by reason: ' + ', '.join(f'{k} {v}' for k, v in reasons.most_common()))
    say('')
    say(f'{len(differs)} values differ:')
    for rel, rid, sample, right, e, mine, ctx in differs:
        say(f"- {rel} {rid}#{sample} (answer {'right' if right else 'wrong'}) {e['kind']}"
            + (f" ({e.get('what')})" if e.get('what') else '') + f" at {e.get('at')}: `{e['expr']}` recorded {e['value']!r}, "
            f"second evaluator {mine}; now: {current(e['expr'])}")
        say(f'    text: ...{ctx}...')
    out = '\n'.join(lines)
    print(out)
    if args.out:
        Path(args.out).write_text(out + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
