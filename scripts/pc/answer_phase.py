"""answer_phase.py: what happens after the thinking closes, from stored records, no model.

The loop plan's lead after the search-bound smoke (2026-11-15): every early close so far (`--question-close` BC, the candidate
steering CS, `--search-bound` sb) moved the work into the final answer. This counts, for every answer, how the thinking closed and
what the final answer then cost and how it ended.

  how the thinking closed: `</think>` inside a span software put (its kind: loop close, question close, steered close, ...) or
      written by the model itself (model); none (no `</think>` at all)
  answer tokens: the model's tokens after `</think>` in the stored text, plus the tokens `answer rewind` and `answer close` cut
      out of it (`cut_tokens`: the records' `tokens` and `out_ids` hold only the text that stayed, so a rewind's cost is otherwise
      invisible); software's tokens in the answer apart
  ending: forced (an `answer close`: software put the cue that makes it box), rewound (an `answer rewind`, no close), own (neither)

Per arm and per close kind: answers, distinct questions, right (rule, today's scorer; a record whose own `right` differs is printed), answer tokens, endings. Then every
answer that ended forced and wrong, by what the scorer read in it (`math_answer`), compared exactly (fractions, not floats):
  no answer read   two boxes (`X or Y`) or none: the scorer reads nothing
  cut decimal      a decimal of the gold cut or rounded to its own places (scored wrong, the developer 2026-11-14)
  equal value      the gold's value in a form the scorer does not read (a mixed number): a scorer question, listed
  sign             the gold with the opposite sign
  wrong value      anything else
with whether software put an exact value for an approximation in that answer (`approx value` after `</think>`).
Then the paired arms: the same (row, seed) in two arms, totals of all tokens generated (thinking, answer, cut).
  python scripts/pc/answer_phase.py LABEL=DIR[,DIR...] ... [--pair LABEL1:LABEL2 ...]
"""
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding='utf-8')
CLOSE_ID = 248069   # `</think>` in the Qwen3.5 tokenizer


def load_events(v):
    if isinstance(v, list):
        return v
    return eval(v, {'__builtins__': {}}, {'nan': float('nan'), 'inf': float('inf'), 'true': True, 'false': False})


def rows_of(d):
    arm = json.loads((d / 'arm.json').read_text(encoding='utf-8'))
    p = Path(arm['rows'])
    if not p.is_absolute():   # the arms name their rows file relative to the round's folder
        p = next((q / p for q in (d.parent.parent, d.parent.parent.parent, d.parent) if (q / p).exists()), p)
    return {json.loads(x)['id']: json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x.strip()}


def exact(s):
    """A rational value of a plain spelling, exactly: `-73388/36903`, `\\frac{14}{3}`, `-551216 \\frac{1}{19}` (a mixed number),
    `-0.000076984`, `-7.69 \\times 10^{-5}`; None for anything else."""
    s = s.strip().strip('$')
    # the scorer returns `$\boxed{...}$` when `The final answer is` heads it, and the box unclosed when a repeating decimal ran on
    # to the answer's end (`$\boxed{-551216.0526315789473684210526315789...`)
    m = re.fullmatch(r'\\boxed\{(.*?)\}?', s.strip())
    s = (m[1] if m else s).strip('$').replace(' ', '').replace('\\left', '').replace('\\right', '').replace('\\!', '')
    s = re.sub(r'(\.{3}|\\ldots|\\dots|\\cdots)$', '', s)
    m = re.fullmatch(r'(-?)\\[dt]?frac\{(\d+)\}\{(\d+)\}', s)
    if m:
        return Fraction(int(m[2]), int(m[3])) * (-1 if m[1] else 1)
    m = re.fullmatch(r'(-?)(\d+)\\[dt]?frac\{(\d+)\}\{(\d+)\}', s)
    if m:
        return (int(m[2]) + Fraction(int(m[3]), int(m[4]))) * (-1 if m[1] else 1)
    m = re.fullmatch(r'(-?[\d.]+)(?:\\times|\\cdot)10\^\{?(-?\d+)\}?', s)
    if m:
        return Fraction(m[1]) * Fraction(10) ** int(m[2])
    try:
        return Fraction(s)
    except (ValueError, ZeroDivisionError):
        return None


def places(s):
    """The places a decimal spelling gives, scientific notation included."""
    s = s.replace(' ', '')
    m = re.search(r'\.(\d+)', s)
    p = len(m[1]) if m else 0
    e = re.search(r'10\^\{?(-?\d+)\}?', s)
    return p - (int(e[1]) if e else 0)


def why_wrong(row, text):
    from tools.igc.select_rows import right
    from tools.igc.standard_score import math_answer
    reply = text[text.find('</think>'):] if '</think>' in text else text
    got = math_answer(text)
    if got is None:
        return 'no answer read', None
    g, v = exact(row['answer']), exact(got)
    if g is not None and v is not None:
        if v == g:
            return 'equal value', got
        if '.' in got and abs(v - g) <= Fraction(1, 10 ** places(got)):
            return 'cut decimal', got
        if v == -g or ('.' in got and abs(v + g) <= Fraction(1, 10 ** places(got))):
            return 'sign', got
    if right(row, '</think>\\boxed{-(' + got + ')}'):
        return 'sign', got
    return 'wrong value', got


def answers(d):
    rows = rows_of(d)
    recs = {(r['id'], r.get('sample', 0)): r for r in json.loads((d / 'records.json').read_text(encoding='utf-8'))}
    for line in (d / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        x = json.loads(line)
        k = (x['id'], x.get('sample', 0))
        if k not in recs:
            continue
        r = recs[k]
        out = x['out_ids']
        spans = load_events(x.get('spans') or [])
        ev = load_events(r.get('events') or [])
        close = next((i for i, t in enumerate(out) if t == CLOSE_ID), None)
        how = 'none' if close is None else next((s[2] for s in spans if s[0] <= close < s[1]), 'model')
        inj = [False] * len(out)
        for a, b, _ in spans:
            for i in range(max(a, 0), min(b, len(out))):
                inj[i] = True
        after = range(close + 1, len(out)) if close is not None else range(0)
        ans_model = sum(1 for i in after if not inj[i])
        ans_put = sum(1 for i in after if inj[i])
        kinds = Counter(e['kind'] for e in ev)
        cut = sum(e.get('cut_tokens') or 0 for e in ev if e['kind'] in ('answer rewind', 'answer close'))
        cut_all = sum(e.get('cut_tokens') or 0 for e in ev)
        ending = 'forced' if kinds['answer close'] else 'rewound' if kinds['answer rewind'] else 'own'
        approx = sum(1 for e in ev if e['kind'] == 'approx value' and close is not None and e['at'] > close)
        from tools.igc.select_rows import right as rule
        ok = rule(rows[k[0]], r['text'])   # today's scorer; a record's own `right` is the scorer of its day
        note = f'{d.parent.name}/{d.name} {k[0]}#{k[1]}: record {bool(r.get("right"))}, now {ok}' if ok != bool(r.get('right')) else None
        a = dict(note=note,key=f'{k[0]}#{k[1]}', id=k[0], pair=k, right=ok, finish=r.get('finish'), how=how,
                 ans_model=ans_model, ans_cut=cut, ans_put=ans_put, ending=ending, total=len(out),
                 generated=sum(1 for v in inj if not v) + cut_all, approx_in_answer=approx)
        if ending == 'forced' and not a['right']:
            a['why'], a['read'] = why_wrong(rows[k[0]], r['text'])
        yield a


def report(label, rows):
    print(f'\n## {label}: {len(rows)} answers on {len({r["id"] for r in rows})} questions, {sum(r["right"] for r in rows)} right (rule)')
    for r in rows:
        if r['note']:
            print(f'  (rescored by today\'s scorer: {r["note"]})')
    by = defaultdict(list)
    for r in rows:
        by[r['how']].append(r)
    for how, g in sorted(by.items(), key=lambda x: -len(x[1])):
        am =[r['ans_model'] + r['ans_cut'] for r in g]
        e = Counter(r['ending'] for r in g)
        print(f'  closed by {how}: {len(g)} answers ({len({r["id"] for r in g})} questions), right {sum(r["right"] for r in g)}; '
              f'answer tokens (model, cut included) sum {sum(am):,} median {int(statistics.median(am)):,} max {max(am):,}, '
              f'of them cut {sum(r["ans_cut"] for r in g):,}; put {sum(r["ans_put"] for r in g):,}; '
              f'ending own {e["own"]} rewound {e["rewound"]} forced {e["forced"]}')
        for ok in (True, False):
            h = [r for r in g if r['right'] == ok]
            if h:
                hm = [r['ans_model'] + r['ans_cut'] for r in h]
                he = Counter(r['ending'] for r in h)
                print(f'      {"right" if ok else "wrong"} {len(h)} ({len({r["id"] for r in h})} questions): answer tokens median '
                      f'{int(statistics.median(hm)):,}; own {he["own"]} rewound {he["rewound"]} forced {he["forced"]}')


def forced_wrong(all_rows):
    f = [(label, r) for label, rows in all_rows.items() for r in rows if r['ending'] == 'forced' and not r['right']]
    print(f'\n## Forced and wrong: {len(f)} answers on {len({r["id"] for _, r in f})} questions')
    by = defaultdict(list)
    for label, r in f:
        by[r['why']].append((label, r))
    for why, g in sorted(by.items(), key=lambda x: -len(x[1])):
        print(f'  {why}: {len(g)} answers on {len({r["id"] for _, r in g})} questions; approx value put in the answer on '
              f'{sum(1 for _, r in g if r["approx_in_answer"])}')
        for label, r in g:
            print(f'      {label:9} {r["key"]:34} closed by {r["how"]:15} read {str(r["read"])[:40]!r}')


def pairs(all_rows, a, b):
    A = {r['pair']: r for r in all_rows[a]}
    B = {r['pair']: r for r in all_rows[b]}
    ks = sorted(set(A) & set(B))
    flips = Counter((A[k]['right'], B[k]['right']) for k in ks)
    print(f'\n## Paired {a} -> {b}: {len(ks)} (row, seed) pairs; right->right {flips[(True, True)]}, right->wrong {flips[(True, False)]}, '
          f'wrong->right {flips[(False, True)]}, wrong->wrong {flips[(False, False)]}')
    print(f'  generated tokens (model, cut included) {sum(A[k]["generated"] for k in ks):,} -> {sum(B[k]["generated"] for k in ks):,}; '
          f'answer phase {sum(A[k]["ans_model"] + A[k]["ans_cut"] for k in ks):,} -> {sum(B[k]["ans_model"] + B[k]["ans_cut"] for k in ks):,}; '
          f'forced endings {sum(A[k]["ending"] == "forced" for k in ks)} -> {sum(B[k]["ending"] == "forced" for k in ks)}')
    for k in ks:
        x, y = A[k], B[k]
        print(f'    {x["key"]:34} {"R" if x["right"] else "w"}->{"R" if y["right"] else "w"} generated {x["generated"]:>7,} -> {y["generated"]:>7,}; '
              f'answer {x["ans_model"] + x["ans_cut"]:>6,} -> {y["ans_model"] + y["ans_cut"]:>6,}; {x["how"]}/{x["ending"]} -> {y["how"]}/{y["ending"]}')


def main():
    args = sys.argv[1:]
    want = []
    if '--pair' in args:   # --pair A:B [C:D ...], or --pair repeated
        i = args.index('--pair')
        want, args = [p.split(':') for p in args[i + 1:] if p != '--pair'], args[:i]
    all_rows = {}
    for spec in args:
        label, dirs = spec.split('=', 1)
        all_rows[label] = [a for d in dirs.split(',') for a in answers(Path(d))]
        report(label, all_rows[label])
    forced_wrong(all_rows)
    for a, b in want:
        pairs(all_rows, a, b)


if __name__ == '__main__':
    main()
