"""answer_values_scan.py: what the inline value would put at every `=` (and `\\approx`) of the stored final answers, read against what
the model wrote there (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer; the 2026-11-15 live run, arms B, B + --question-work, B +
--question-close). The replay (answer_values_replay.py) stops at the first place a put differs from the stored text, so it follows a
small part of the final answers; this scan reads all of them, each `=` on the model's own text (what follows a put is not shown).

Per place: the put's value checked again by gate 3; the model's next value: the same, the same value in another spelling (a fraction
for the put's decimal, `\\frac{2}{3}` for `0.6666...`), another value (the model's slip, when the put is right), another form (a step
the value skips), unread; whether the place is inside a box (the guard: never) or on the line right before one. Counted by distinct
questions as well as places.
  python scripts/pc/answer_values_scan.py > results/round10/answer-values-scan.txt
"""
import json
import re
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts' / 'pc'))
sys.stdout.reconfigure(encoding='utf-8')
from answer_values_replay import ARMS, PC   # noqa: E402
from gate3_values import value_right   # noqa: E402


def num(x):
    for f in (lambda: Fraction(x), lambda: Fraction(str(x)), lambda: Fraction(float(x))):
        try:
            return f()
        except (TypeError, ValueError, ZeroDivisionError, OverflowError):
            pass
    return None


def near(a, b):
    """Two readings of one value: equal, or equal to the places the shorter shows (a cut or rounded decimal of it)."""
    if a == b:
        return True
    return b != 0 and abs(a - b) / abs(b) < Fraction(1, 10 ** 4)


def model_kind(expr, written, v, put):
    """The model's value against the exact value of `expr`: the same value in another spelling (`\frac{2}{3}` for `0.6666...`), the
    model's own shortening (cut or rounded at the places it writes: `374.4` for 2621/7), or another value (a slip)."""
    from tools.igc.mathexpr import evaluate
    try:
        exact = evaluate(expr)
    except Exception:
        exact = None
    exact = num(exact) if exact is not None else num(put)
    w = num(written.replace(',', '').strip().strip('$').strip()) or (num(v) if v is not None else None)
    if exact is None or w is None:
        return 'another value'
    if w == exact:
        return 'same value, another spelling'
    m = re.fullmatch(r'-?\d+(?:\.(\d+))?', written.replace(',', '').strip().strip('$').strip())
    if m and exact.denominator != 1:
        d = len(m.group(1) or '')
        q = Fraction(10) ** d
        lo = Fraction(int(abs(exact) * q), q)
        if abs(w) in (lo, lo + 1 / q) and (w < 0) == (exact < 0):
            return "the model's shortening"
    return 'another value'


def main():
    from tools.igc import tir4b
    from tools.igc.sim_replay import _STOP, _as_values, _value, chain_skip, stop_kind
    total, qs = Counter(), defaultdict(set)
    for card in ('qw-full-5060', 'qw-full-4070'):
        for arm, kw in ARMS.items():
            recs = json.loads((PC / card / arm / 'records.json').read_text(encoding='utf-8'))
            for rec in recs:
                text = rec['text']
                cut = text.find('</think>')
                body = text[cut + len('</think>'):] if cut >= 0 else ''
                r = tir4b.Rollout.__new__(tir4b.Rollout)   # only the put rules are read here: no engine, no tokenizer
                r.arm = tir4b.Arm(**dict(kw, think_only=False))
                r.whole_pending, r.echo, r.echo_skips, r.last_put_long = False, ('', 0, 0), 0, False
                r.model_tokens = lambda: 0
                r.custom_ops = lambda text: set()
                for m in re.finditer(r'=|\\approx|≈', body):
                    upto = text[:cut + len('</think>') + m.end()]
                    got = r.put_value(upto) if m.group() == '=' else r.approx_put_value(upto)
                    if tir4b._in_box(upto):
                        total['places inside a box'] += 1
                        if got is not None:
                            total['PUT INSIDE A BOX'] += 1
                        continue
                    if got is None:
                        continue
                    expr, value = got[0], got[1]
                    after = body[m.end():m.end() + 200]
                    puts = _as_values(str(value))
                    put = puts[0] if puts else None
                    ok = value_right(dict(what='inline value' if m.group() == '=' else 'approx value', expr=expr, value=str(value)), '')
                    if any(chain_skip(after, p) is not None for p in puts):
                        kind = 'same'
                    elif put is None:
                        kind = 'unread put'
                    else:
                        kind = stop_kind(after, put)
                        if kind == 'another value':
                            first = _STOP.search(after.split('\n', 1)[0].lstrip())
                            line = after.split('\n', 1)[0].lstrip()
                            v = _value(line[:first.start()].strip() if first else line.strip())
                            kind = model_kind(expr, line[:first.start()].strip() if first else line.strip(), v, put)
                    before_box = '\\boxed{' in after.split('\n', 1)[0] or after.lstrip().startswith('\\boxed')
                    side = 'right' if rec.get('right') else 'wrong'
                    key = f"{'approx' if m.group() != '=' else 'inline'} {kind}"
                    total[key] += 1
                    total[f'value {"right" if ok else "unchecked" if ok is None else "WRONG"}'] += 1
                    total[f'on {side} answers'] += 1
                    total['on the line before a box'] += before_box
                    qs[key].add(rec['id'])
                    if kind in ('another value', 'same value, another spelling') or before_box or ok is not True:
                        print(f"{card} {arm} {rec['id']}#{rec['sample']} ({side}): {expr[:50]} = {str(value)[:30]} [{key}; value {ok}"
                              f"{'; before a box' if before_box else ''}]; model wrote {after.split(chr(10), 1)[0][:60]!r}")
    print(dict(total))
    print({k: len(v) for k, v in qs.items()}, '(distinct questions)')


if __name__ == '__main__':
    main()
