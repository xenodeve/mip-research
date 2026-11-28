"""Census: in the model's thinking, where does it write a calculation's result, and what share sits after `=` vs other relations?
A point = a relation token (below) whose text just before ends with an expression software reads (an operator in it, a value).
python scripts/pc/stream_census.py REPO OUT.json (token channel phases 2-4, 2026-11-23)"""
import json, re, sys, time
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

REPO = Path(sys.argv[1]); sys.path.insert(0, str(REPO))
from tools.igc.unified_detect import expression_before_exact  # noqa: E402

REL = [
    ('=', re.compile(r'(?<![<>!=:\\])=(?!=)')),
    ('approx', re.compile(r'\\approx|≈')),
    ('equiv', re.compile(r'\\equiv|≡')),
    ('arrow', re.compile(r'\\to\b|\\rightarrow\b|→|\\Rightarrow\b|⇒|\\implies\b|->')),
    ('is/equals', re.compile(r'\b(?:is|equals|gives|makes|yields|becomes|leaves)\b')),
    ('colon', re.compile(r'(?<=[\d)}\]])\s*:\s*(?=-?\d)')),
]
NUM = re.compile(r'\s*\$?\s*\\?\(?\s*(-?\d[\d,]*(?:\.\d+)?)(?:\s*/\s*(\d+))?')


def num_after(s):
    m = NUM.match(s)
    if not m:
        return None
    try:
        v = Fraction(m.group(1).replace(',', ''))
        if m.group(2):
            v /= int(m.group(2))
        return v
    except (ValueError, ZeroDivisionError):
        return None


def census(text):
    th = text.split('</think>', 1)[0]
    out = []
    for kind, rx in REL:
        for m in rx.finditer(th):
            pre = th[max(0, m.start() - 4000):m.start()]
            line = pre.rsplit('\n', 1)[-1]
            if len(line) > 600:
                continue
            pre = pre.rstrip().rstrip('$').rstrip()
            if not pre or not re.search(r'\d', pre.rsplit('\n', 1)[-1]):
                continue
            try:
                got = expression_before_exact(pre)
            except Exception:
                got = None
            if not got:
                continue
            expr, val = got
            said = num_after(th[m.end():m.end() + 60])
            agree = None
            if isinstance(val, Fraction) and said is not None:
                agree = (said == val) or (val.denominator != 1 and abs(float(val) - float(said)) < 10 ** -6 * max(1, abs(float(val))))
            out.append((kind, agree))
    return out


def main():
    rows = []
    base = REPO / 'results' / 'token-channel'
    for sp in ('dev1', 'dev2', 'miss1'):
        for arm in ('a', 'b'):
            for r in json.loads((base / sp / arm / 'records.json').read_text(encoding='utf-8')):
                rows.append((f'{sp}/{arm}', r['id'], r['sample'], r['text']))
    tot = defaultdict(Counter)
    by_group = defaultdict(Counter)
    t0 = time.time()
    for i, (src, rid, s, text) in enumerate(rows):
        g = 'math500' if 'stdmath' in rid else rid.split('-')[0].replace('dm_', '')
        for kind, agree in census(text):
            tot[src][kind] += 1
            tot[src][kind + (':agree' if agree else ':differ' if agree is False else ':nonum')] += 1
            tot['ALL'][kind] += 1
            tot['ALL'][kind + (':agree' if agree else ':differ' if agree is False else ':nonum')] += 1
            by_group[g][kind] += 1
        if i % 20 == 0:
            print(i, len(rows), round(time.time() - t0), flush=True)
    res = dict(total={k: dict(v) for k, v in tot.items()}, by_group={k: dict(v) for k, v in by_group.items()}, answers=len(rows))
    Path(sys.argv[2]).write_text(json.dumps(res, indent=1), encoding='utf-8')
    kinds = [k for k, _ in REL]
    for name, c in [('ALL', tot['ALL'])] + sorted(by_group.items()):
        n = sum(c[k] for k in kinds)
        print(f"{name:20s} n={n:6d} " + ' '.join(f"{k}={c[k]}({100*c[k]/max(n,1):.1f}%)" for k in kinds))
    c = tot['ALL']
    for k in kinds:
        print(k, 'agree', c[k + ':agree'], 'differ', c[k + ':differ'], 'no number after', c[k + ':nonum'])


if __name__ == '__main__':
    main()
