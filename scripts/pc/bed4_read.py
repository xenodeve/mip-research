"""bed4_read.py: read bed4_reach.py's replays: per arm, where its own software acted on the stored misses (part A) and on stored right
answers (part B), whether each act's value is right (checked again here, independently of the code that made it), and where the act
falls against the answer's first false line (T13) and the stack's first close (bed 4, master plan T27, 2026-11-27). CPU only.

  python -I scripts/pc/bed4_read.py --reach DIR --sets SETS.json [--tok DIR] [--json OUT.json] [--txt OUT.txt]

An arm's own act is the event its flag makes (scripts/pc/integration_gate.EXERCISE, per answer): `closing line`, `verified close`, a
a loop trim wherever it is recorded (`cut_tokens` on a `loop close` or `closing line`, or a `loop trim` event: tir4b.loop_trim_cut), `factor fact` / `factor cut`, `verified candidate close`, a stream action with
`info.wrong_path`, a route act (`exact answer` / `verified close` via the route, `answer returned`), a steered `relation value` or
`suppress wrong`, a stream action by a loop detector (stream act), a steered value after a glued `=`, `two evaluators refused`. For
`stack` (against control) every act counts. The replay's text after an act is the stored text (fake_llama_server.py, "Limits"), so
only the first act of an answer is where the arm diverges; later acts are listed, not read as a path.

Places are token indices of the replay's output: up to the first act they are the stored answer's; a steered value that differs from
the stored tokens or a cut shifts what follows by its own length, so "before the first false line" is read with a margin of 32 tokens
(the length of one written line in the stored answers is 10-40 tokens), and an act counted "before the close" is one whose index is
below the index of the first loop close or answer close in the same replay. Ids and counts only, never question text.
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
T13 = ROOT / 'results' / 'wrong-answers' / '2026-11-25.json'
SRC_KEY = {'tc-dev1-a': 'token-channel:dev1/a', 'tc-dev1-b': 'token-channel:dev1/b', 'tc-dev2-a': 'token-channel:dev2/a',
           'tc-dev2-b': 'token-channel:dev2/b', 'tc-miss1-a': 'token-channel:miss1/a', 'tc-miss1-b': 'token-channel:miss1/b',
           'f10-a': 'frozen10:a', 'f10-a2': 'frozen10:a2', 'f10-a3': 'frozen10:a3', 'p24-a': 'p24:a', 'p24-b': 'p24:b', 'p24-c': 'p24:c'}
LOOP = ('early_cycle', 'repeat_cycle', 'line_back')


def _glued_at(rec, outs, tok):
    out = outs.get((rec['id'], rec['sample'])) or []
    n = []
    for e in rec.get('events', ()):
        at = e.get('at')
        if e.get('kind') == 'steered value' and isinstance(at, int) and 0 < at <= len(out):
            piece = tok.decode([out[at - 1]])
            if piece.endswith('=') and piece.strip() != '=':
                n.append(e)
    return n


def _trimmed(e):
    from tools.igc.tir4b import loop_trim_cut
    return loop_trim_cut(e) > 0


OWN = {
    'st-closing-line': lambda e: e.get('kind') == 'closing line',
    'st-verified-close': lambda e: e.get('kind') == 'verified close',
    'st-loop-trim': lambda e: _trimmed(e),   # wherever the trim is recorded (tir4b.loop_trim_cut; 2026-11-28 fix)
    'st-factor-fact': lambda e: e.get('kind') in ('factor fact', 'factor cut') or (e.get('kind') == 'steered value' and e.get('what') == 'factor fact'),
    'bx-vcc': lambda e: e.get('kind') == 'verified candidate close',
    'bx-wp-check': lambda e: str(e.get('kind', '')).startswith('stream action') and (e.get('info') or {}).get('wrong_path'),
    'bx-route': lambda e: (e.get('kind') in ('exact answer', 'verified close') and e.get('via') == 'route') or e.get('kind') == 'answer returned',
    'st-relation-put': lambda e: e.get('kind') == 'steered value' and str(e.get('what', '')).startswith('relation value'),
    'st-suppress-wrong': lambda e: e.get('kind') == 'steered value' and e.get('what') == 'suppress wrong',
    'st-stream-act': lambda e: str(e.get('kind', '')).startswith('stream action') and e.get('by') in LOOP,
    'st-two-eval': lambda e: e.get('kind') == 'two evaluators refused',
    'stack': lambda e: e.get('kind') in ('loop close', 'answer close', 'answer rewind', 'steered value', 'stream action', 'line end'),
}
OWN['best'] = lambda e: OWN['bx-vcc'](e) or OWN['bx-wp-check'](e)
OWN['best-route'] = lambda e: OWN['best'](e) or OWN['bx-route'](e)


def num(text):
    """A value written as an integer, a fraction p/q, \\frac{p}{q} or a finite decimal; None otherwise."""
    if text is None:
        return None
    t = str(text).strip().strip('$').replace(' ', '').replace('\\dfrac', '\\frac').replace('−', '-')
    m = re.fullmatch(r'(-?)\\frac\{(-?\d+)\}\{(\d+)\}', t)
    if m:
        return Fraction(int(m.group(2)), int(m.group(3))) * (-1 if m.group(1) else 1)
    try:
        return Fraction(t)
    except (ValueError, ZeroDivisionError):
        return None


def _prime(n):
    """Miller-Rabin with the bases that are exact below 3.3e24 (no sympy under `python -I`)."""
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41):
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d, s = d // 2, s + 1
    for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41):
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def check_value(e, gold):
    """'right' / 'wrong' / 'unread' for an act's value, checked again here: the value against the expression evaluated anew
    (exactexpr, an evaluator apart from the planner), and for an answer-level act (closing line, verified close, route, verified
    candidate) against the dataset's gold."""
    from tools.igc import exactexpr
    from tools.igc.sim_replay import _as_values
    kind = e.get('kind')
    v = e.get('value')
    if kind in ('closing line', 'verified close', 'exact answer', 'verified candidate close'):
        a, g = num(v if v is not None else e.get('answer')), num(gold)
        if a is None:
            a = num(e.get('candidate'))
        if a is None or g is None:
            return 'unread'
        return 'right' if a == g else 'wrong'
    if kind == 'answer returned':
        a, g = num(e.get('answer') or e.get('value')), num(gold)
        if a is None or g is None:
            return 'unread'
        return 'right' if a != g else 'wrong'   # sending back a right answer is a wrong act
    if kind == 'steered value' and e.get('expr') and v is not None:
        x = exactexpr.evaluate(str(e['expr']))
        if x is None:
            return 'unread'
        if not isinstance(x, exactexpr.Value):
            x = exactexpr.Value.of(x)
        text = str(v).strip().strip('$').strip()
        m = re.fullmatch(r'(-?\d+)\s*(?:\\text\{\s*rem\s*\}|rem)\s*(\d+)', text)
        q = x.rational()
        ab = re.fullmatch(r'\s*(-?\d+)\s*(?:/|\\div)\s*(-?\d+)\s*', str(e['expr']))
        if str(e.get('what', '')).startswith('approx') and re.fullmatch(r'-?\d+', text):   # an approximation to a whole number
            lo, hi = x.interval(30)
            return 'right' if lo - 1 <= int(text) <= hi + 1 else 'wrong'
        if m and ab:   # `219 rem 1070` for `1237763 / 5647`: a = q b + r, 0 <= r < |b|
            a_, b_ = int(ab.group(1)), int(ab.group(2))
            return 'right' if a_ == int(m.group(1)) * b_ + int(m.group(2)) and 0 <= int(m.group(2)) < abs(b_) else 'wrong'
        m = re.fullmatch(r'(-?)(\d+)\.(\d+)(?:\.\.\.)?(?:\s*\\times\s*10\^\{?(-?\d+)\}?)?', text)
        if m:   # a decimal (cut `...` or rounded, or an approximation, maybe x 10^k): the exact value within one unit of its last place
            k = len(m.group(3))
            e10 = int(m.group(4) or 0)
            d = Fraction(m.group(2) + '.' + m.group(3)) * (-1 if m.group(1) else 1) * Fraction(10) ** e10
            lo, hi = x.interval(30)
            ulp = Fraction(1, 10 ** k) * Fraction(10) ** e10
            return 'right' if lo - ulp <= d <= hi + ulp else 'wrong'
        del q
        m = re.fullmatch(r'\$?(\d+)\$? is prime\.?', text)
        if m:
            return 'right' if _prime(int(m.group(1))) else 'wrong'
        y = exactexpr.evaluate(text)
        if y is not None:
            return 'right' if (y if isinstance(y, exactexpr.Value) else exactexpr.Value.of(y)) == x else 'wrong'
        vals = _as_values(text)
        if not vals:
            return 'unread'
        return 'right' if any(x == w for w in vals) else 'wrong'
    if str(kind).startswith('stream action') and (e.get('info') or {}).get('wrong_path'):
        info = e['info']
        line = info.get('line') or info.get('text') or ''
        lhs, rhs = info.get('lhs'), info.get('rhs')
        if lhs is not None and rhs is not None:
            a, b = exactexpr.evaluate(str(lhs)), exactexpr.evaluate(str(rhs))
            if a is not None and b is not None:
                return 'right' if a != b else 'wrong'   # a path named false must be false
        c, g = num(info.get('candidate') or info.get('value')), num(gold)
        if c is not None and g is not None:
            return 'right' if c != g else 'wrong'
        return 'unread'
    return 'n/a'


def first_false_token(t13a, out_ids, tok):
    """The token index where T13's first consequential false line (else the first false line) of the answer starts, or None."""
    ff = [f for f in t13a.get('first_false') or [] if f.get('part') == 'thinking']
    if not ff:
        return None
    f = next((x for x in ff if x.get('consequential')), ff[0])
    text = tok.decode(out_ids)
    think = text.split('</think>', 1)[0]
    lines = think.split('\n')
    if f['line'] >= len(lines):
        return None
    off = sum(len(x) + 1 for x in lines[:f['line']])
    lo, hi = 0, len(out_ids)
    while lo < hi:
        mid = (lo + hi) // 2
        if len(tok.decode(out_ids[:mid])) < off:
            lo = mid + 1
        else:
            hi = mid
    return lo


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--reach', required=True)
    ap.add_argument('--sets', required=True)
    ap.add_argument('--tok', default=str(Path.home() / 'mip-work' / 'keep-2026-11-25' / 'q4b-tok'))
    ap.add_argument('--json', default='')
    ap.add_argument('--txt', default='')
    ap.add_argument('--reached', default='', help='write the questions today\'s stack reaches (the drop rule) to this JSON file')
    a = ap.parse_args(argv)
    try:
        from transformers import AutoTokenizer
    except ImportError:
        from tools.igc.stand_in_tokenizer import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(a.tok)
    sets = json.loads(Path(a.sets).read_text(encoding='utf-8'))
    t13 = {x['key']: x for x in json.loads(T13.read_text(encoding='utf-8'))['answers']}
    W = {(s, k) for s, ks in sets['W'].items() for k in ks}
    R = {(s, k) for s, ks in sets['R'].items() for k in ks}
    stored_cache = {}

    def stored_out(run, key):
        if run not in stored_cache:
            d = {}
            for line in open(Path(run) / 'ids.jsonl', encoding='utf-8'):
                x = json.loads(line)
                d[f"{x['id']}#{x['sample']}"] = x['out_ids']
            stored_cache[run] = d
        return stored_cache[run].get(key) or []

    res = defaultdict(lambda: dict(W=[], R=[]))
    for d in sorted(Path(a.reach).iterdir()):
        done = d / 'done.json'
        if not d.is_dir() or not done.exists() or '--' not in d.name:
            continue
        job = json.loads(done.read_text(encoding='utf-8'))
        arm, src = d.name.split('--', 1)
        src = src.replace('-R', '') if src.endswith('-a-R') else src
        recs = json.loads((d / 'run' / 'records.json').read_text(encoding='utf-8'))
        outs = {}
        for line in open(d / 'run' / 'ids.jsonl', encoding='utf-8'):
            x = json.loads(line)
            outs[(x['id'], x['sample'])] = x['out_ids']
        seen = set()
        for r in recs:
            key = f"{r['id']}#{r['sample']}"
            if key in seen or ((src, key) not in W and (src, key) not in R):
                continue
            seen.add(key)
            part = 'W' if (src, key) in W else 'R'
            if arm == 'st-glued-equals':
                acts = _glued_at(r, outs, tok)
            else:
                acts = [e for e in r.get('events') or [] if OWN.get(arm, lambda e: False)(e)]
            closes = [e.get('at') for e in r.get('events') or [] if e.get('kind') in ('loop close', 'answer close') and isinstance(e.get('at'), int)]
            first_close = min(closes) if closes else None
            row = dict(src=src, key=key, qid=r['id'], family=r['id'].rsplit('-', 1)[0], acts=len(acts),
                       first_at=acts[0].get('at') if acts else None, first_kind=acts[0].get('kind') if acts else None,
                       first_close=first_close, values=Counter(check_value(e, r.get('answer')) for e in acts))
            if part == 'W':
                t = t13.get(f'{SRC_KEY[src]}:{key}')
                row['t13_cls'] = t['cls'] if t else None
                ft = first_false_token(t, stored_out(job['run'], key), tok) if t else None
                row['false_at'] = ft
                if arm == 'stack' and ft is not None:   # today's stack steers a value at the first false line (the drop rule)
                    row['steered_near'] = any(e.get('kind') == 'steered value' and isinstance(e.get('at'), int)
                                              and ft - 8 <= e['at'] <= ft + 40 for e in r.get('events') or [])
                if acts and isinstance(row['first_at'], int):
                    row['before_false'] = ft is not None and row['first_at'] <= ft + 32
                    row['before_close'] = first_close is None or row['first_at'] < first_close or (
                        acts[0].get('kind') in ('closing line', 'verified close', 'loop close') and row['first_at'] <= first_close + 8)
            res[arm][part].append(row)
    lines, out = [], {}
    for arm in sorted(res):
        o = {}
        for part in ('W', 'R'):
            rows = res[arm][part]
            hit = [x for x in rows if x['acts']]
            vals = Counter()
            for x in hit:
                vals.update(x['values'])
            o[part] = dict(answers=len(rows), questions=len({x['qid'] for x in rows}), acted=len(hit),
                           acted_questions=sorted({x['qid'] for x in hit}),
                           acted_families=dict(Counter(f for f in {(x['qid'], x['family']) for x in hit}).most_common()) and
                           dict(Counter(fam for _q, fam in {(x['qid'], x['family']) for x in hit})),
                           values=dict(vals), rows=[{k: (dict(v) if isinstance(v, Counter) else v) for k, v in x.items()} for x in rows])
            if part == 'W':
                o[part]['before_false_line'] = sorted({x['qid'] for x in hit if x.get('before_false')})
                o[part]['by_t13_class'] = dict(Counter(x.get('t13_cls') for x in hit))
        out[arm] = o
        w, r = o['W'], o['R']
        lines.append(f"{arm}: W acted {w['acted']}/{w['answers']} answers, {len(w['acted_questions'])}/{w['questions']} q "
                     f"{w['acted_families']}; values {w['values']}; before the first false line (+32 tok) "
                     f"{len(w['before_false_line'])} q {w['before_false_line']}; T13 class of acted {w['by_t13_class']} | "
                     f"R acted {r['acted']}/{r['answers']} answers, {len(r['acted_questions'])}/{r['questions']} q; values {r['values']}")
        lines.append('   W acted q: ' + ', '.join(w['acted_questions']))
        lines.append('   R acted q: ' + ', '.join(r['acted_questions']))
    reached = sorted({x['qid'] for x in res.get('stack', {}).get('W', []) if x.get('t13_cls') in (2, 3) and x.get('steered_near')})
    lines.append(f'today\'s stack steers a value at the first false line of a class-2/3 miss (the drop rule): {len(reached)} q {reached}')
    if a.reached:
        Path(a.reached).write_text(json.dumps(reached), encoding='utf-8')
    text = '\n'.join(lines) + '\n'
    print(text, end='')
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    if a.txt:
        Path(a.txt).write_text(text, encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
