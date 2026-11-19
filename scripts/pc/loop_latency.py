"""loop_latency.py: phase 1 of the loop plan (2026-11-15), stored records only, no model and no backend.

Three questions, on every arm directory given (one label per environment, never pooled):
1. latency: how many tokens a loop ran from its onset to the point it ended (a loop close / answer close event, or the end of an answer
   that finished `stuck`), per loop kind (LA-LF) and split by answers that finished right and wrong;
2. self-escape: in arms with no closer (control), of the answers where one line came back k times, how many finished by themselves
   and how many of those were right: how early a close may act without taking a loop the model would have left;
3. precursors: the rate of doubt words (`scripts/put_reject.py`'s REJECT) in the 2,048 tokens before a loop's onset against the rate in
   every 2,048-token window of answers that finished right with no loop: a signal to arm a detector, never to act.

Definitions, fixed before any number was computed (2026-11-15):
- line: the tokens between two line-end tokens (198 `\\n`, 271 `\\n\\n`), as `external_score.line_back` reads them.
- loop point P: the out_ids index of a `loop close` or `answer close` event (`at`), or, for an answer that finished `stuck`, the end of
  its out_ids. One P per event; an answer with two closes has two loops.
- unit U: among the last 60 lines before P, the line (token tuple, at least 3 tokens) seen most often, at least 3 times. No such line:
  the loop has no line unit (a run inside one line, a long division with changing digits), counted apart, with no onset.
- onset O1: the start of U's first occurrence in the answer. onset O2: walking back from U's last occurrence before P, the earliest
  occurrence such that every gap between consecutive occurrences is at most max(512, 4 x the median gap of the last 10): the start of
  the run, not an early mention of the same line.
- latency: P - O1 and P - O2, in out_ids tokens (the General arms' counts include the tokens MIP put; said where printed).
- kind: the hand label of `results/decide-layer-r9/labels.json` (round 9 General closes, read case by case) where one exists, else
  `tools/igc/loop_class.classify` on the text before P (55 of 69 agree with the hand labels), marked `cls`.
- right: `tools.igc.select_rows.right` on the record's text against the row (the rule as it scores today).

  python scripts/pc/loop_latency.py LABEL=DIR[,DIR...] ...    e.g. r9-gen=C:/.../r9a-gen,C:/.../r9a3-gen,C:/.../r9b-gen
"""
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding='utf-8')

LINE_END = (198, 271)
REJECT = re.compile(r"\bwait\b|\bno,|\bnot right\b|\bincorrect\b|\bmistake\b|\bwrong\b|\bactually\b|let me (?:re-?compute|re-?check|recalculate|double)", re.I)
WINDOW = 2048
KS = (2, 3, 4, 5, 6, 8, 10, 12, 15)


def lines(out):
    """(start, end, tuple) of every line, end exclusive of the line-end token."""
    res, start = [], 0
    for i, t in enumerate(out):
        if t in LINE_END:
            if i > start:
                res.append((start, i, tuple(out[start:i])))
            start = i + 1
    if start < len(out):
        res.append((start, len(out), tuple(out[start:])))
    return res


def onset(ls, p, start=0):
    before = [l for l in ls if start <= l[0] and l[1] <= p]   # the loop's own phase: a thinking loop never reads the answer, nor back
    tail = [l[2] for l in before[-60:] if len(l[2]) >= 3]
    if not tail:
        return None
    unit, n = Counter(tail).most_common(1)[0]
    if n < 3:
        return None
    occ = [l[0] for l in before if l[2] == unit]
    gaps = [b - a for a, b in zip(occ, occ[1:])]
    lim = max(512, 4 * statistics.median(gaps[-10:])) if gaps else 512
    j = len(occ) - 1
    while j > 0 and occ[j] - occ[j - 1] <= lim:
        j -= 1
    return dict(unit=unit, o1=occ[0], o2=occ[j], sights=len(occ), run_sights=len(occ) - j)


def search_set(tok, seg):
    """The lines (token tuples) of a trial division: one dividend divided by 5+ different divisors in the segment."""
    from scripts.pc.search_tokens import DIV
    txt = [(tu, tok.decode(list(tu))) for _, _, tu in seg]
    by = defaultdict(set)
    for _, s in txt:
        for a, b in DIV.findall(s):
            by[a.lstrip('-')].add(b)
    big = {a for a, ds in by.items() if len(ds) >= 5}
    return {tu for tu, s in txt if any(a.lstrip('-') in big for a, _ in DIV.findall(s))}


def load(dirs):
    from tools.igc.select_rows import right
    recs = []
    for d in dirs:
        d = Path(d)
        arm = json.loads((d / 'arm.json').read_text(encoding='utf-8'))
        rows = {}
        for x in Path(arm['rows']).read_text(encoding='utf-8').splitlines():
            if x.strip():
                x = json.loads(x)
                rows[x['id']] = x
        ids = {}
        for x in (d / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
            if x.strip():
                x = json.loads(x)
                ids[(x['id'], x.get('sample', 0))] = x['out_ids']
        for r in json.loads((d / 'records.json').read_text(encoding='utf-8')):
            k = (r['id'], r.get('sample', 0))
            r['out'] = ids[k]
            r['ok'] = right(rows[r['id']], r['text'])
            r['question'] = rows[r['id']].get('question', '')
            r['dir'] = d.name
            recs.append(r)
    return recs


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None


def main():
    from transformers import AutoTokenizer
    from tools.igc.loop_class import classify
    tok = AutoTokenizer.from_pretrained('C:/Users/xenod/mip-work/q4b-hf')
    labels = json.loads((ROOT / 'results/decide-layer-r9/labels.json').read_text(encoding='utf-8'))
    close_id = tok.convert_tokens_to_ids('</think>')
    for spec in sys.argv[1:]:
        label, dirs = spec.split('=', 1)
        recs = load(dirs.split(','))
        print(f'\n######## {label}: {len(recs)} answers ({dirs})')
        loops, noline = [], Counter()
        for r in recs:
            out = r['out']
            ls = lines(out)
            points = [(e['at'], e['kind']) for e in r['events'] if e['kind'] in ('loop close', 'answer close')]
            if r['finish'] == 'stuck':
                points.append((len(out), 'stuck'))
            for p, how in points:
                start = max((i + 1 for i, t in enumerate(out[:p]) if t == close_id), default=0)
                o = onset(ls, p, start)
                key = f"{r['id']}#{r.get('sample', 0)}"
                kind = labels.get(key) if r['dir'].startswith('r9') and r['dir'].endswith('-gen') else None   # General's hand labels only
                src = 'hand'
                if how == 'answer close' or not kind:
                    text = tok.decode(out[:p])
                    kind, src = classify(text, r['question'])[0], 'cls'
                if o is None:
                    noline[(how, r['ok'])] += 1
                loops.append(dict(key=key, how=how, kind=kind, src=src, ok=r['ok'], p=p, o=o, finish=r['finish'], n=len(out)))
        # 1. latency
        print('\n== 1. latency, onset to loop point (out_ids tokens; General arms include put tokens) ==')
        print(f'  loops {len(loops)}; no line unit (no onset): {dict(noline)}')
        by = defaultdict(list)
        for l in loops:
            if l['o']:
                by[(l['how'], l['kind'], l['ok'])].append(l)
        print('  how | kind | finished | n | median P-O1 | median P-O2 | p90 P-O2 | median sights in run')
        for k in sorted(by, key=str):
            v = by[k]
            d1 = [l['p'] - l['o']['o1'] for l in v]
            d2 = [l['p'] - l['o']['o2'] for l in v]
            s = [l['o']['run_sights'] for l in v]
            print(f"  {k[0]} | {k[1]} ({'/'.join(sorted({l['src'] for l in v}))}) | {'right' if k[2] else 'wrong'} | {len(v)} | "
                  f"{statistics.median(d1):,.0f} | {statistics.median(d2):,.0f} | {pct(d2, 0.9):,} | {statistics.median(s):.0f}")
        allo2 = [l['p'] - l['o']['o2'] for l in loops if l['o']]
        if allo2:
            print(f'  all loops with an onset: {len(allo2)}, P-O2 total {sum(allo2):,} tokens, median {statistics.median(allo2):,.0f}')
        # 1b. where the tokens of a looping answer go: before the first onset, inside loop runs (O2 to P), after the last P
        print('\n== 1b. tokens of answers with a loop: before the first onset | in loop runs | after the last loop point ==')
        per = defaultdict(list)
        for l in loops:
            per[l['key']].append(l)
        rows_b = []
        idx_all = {f"{r['id']}#{r.get('sample', 0)}": r for r in recs}
        buck = defaultdict(lambda: [0, 0])
        for k, v in per.items():
            v = [l for l in v if l['o']]
            if not v:
                continue
            first = min(l['o']['o2'] for l in v)
            inrun = sum(l['p'] - l['o']['o2'] for l in v)
            last = max(l['p'] for l in v)
            rows_b.append((v[0]['n'], k, first, inrun, v[0]['n'] - last, v[0]['ok']))
            # the before region in buckets: trial-division lines, the rest; by set and by outcome
            r0 = idx_all[k]
            seg = [l for l in lines(r0['out']) if l[1] <= first]
            srch = search_set(tok, seg)
            stoks = sum(e - s for s, e, tu in seg if tu in srch)
            b_k = ('MATH' if r0['id'].startswith('stdmath') else 'DeepMind', 'right' if r0['ok'] else 'wrong')
            buck[b_k][0] += first
            buck[b_k][1] += stoks
        if rows_b:
            print(f"  {len(rows_b)} answers: before {sum(r[2] for r in rows_b):,} | in runs {sum(r[3] for r in rows_b):,} | "
                  f"after {sum(r[4] for r in rows_b):,} | total {sum(r[0] for r in rows_b):,}")
            # out_ids hold only the text that stayed: what an answer rewind or the answer close cut out was generated too, and it is
            # the looping text they removed, so it counts as run (ERRATA MR-41, 2026-11-20)
            cut = sum(e.get('cut_tokens') or 0 for _, k, *_ in rows_b for e in idx_all[k]['events'] if e['kind'] in ('answer rewind', 'answer close'))
            runs, total = sum(r[3] for r in rows_b), sum(r[0] for r in rows_b)
            print(f'  with the cut text counted as run: in runs {runs + cut:,} of {total + cut:,} ({(runs + cut) / max(1, total + cut):.1%}; '
                  f'without it {runs / max(1, total):.1%}), cut {cut:,}')
            for b_k in sorted(buck):
                print(f'    before, {b_k[0]} {b_k[1]}: {buck[b_k][0]:,} tokens, of which trial-division lines {buck[b_k][1]:,}')
            for n, k, a, b, c, ok in sorted(rows_b, reverse=True)[:12]:
                print(f"    {k}: {n:,} = before {a:,} + runs {b:,} + after {c:,} (+ gaps); {'right' if ok else 'wrong'}")
        # 1c. how repetitive the text before the onset is: the share of tokens whose 12-gram (digit tokens masked) was already written
        # earlier in the same answer, in the region before the first onset, against the thinking of answers that finished right with
        # no loop (the measure `--cover-cap` uses, read here over a region instead of a 32,768 tail)
        print('\n== 1c. share of tokens repeating an earlier 12-gram (digits masked): before the first onset vs loop-free right answers ==')

        def cover(seq):
            m = [15 if 15 <= t <= 24 else t for t in seq]
            seen, rep = set(), 0
            for i in range(len(m) - 11):
                g = tuple(m[i:i + 12])
                rep += g in seen
                seen.add(g)
            return rep / max(1, len(m) - 11)
        idx0 = {f"{r['id']}#{r.get('sample', 0)}": r for r in recs}
        bef = [(cover(idx0[k]['out'][:first]), first) for n, k, first, *_ in rows_b if first >= 4096] if rows_b else []
        fr = []
        for r in recs:
            if r['ok'] and r['finish'] == 'stop' and not any(e['kind'] in ('loop close', 'answer close') for e in r['events']):
                end = next((i for i, t in enumerate(r['out']) if t == close_id), len(r['out']))
                if end >= 4096:
                    fr.append(cover(r['out'][:end]))
        if bef and fr:
            print(f'  before onset (regions of 4,096+ tokens): n {len(bef)}, median {statistics.median(x for x, _ in bef):.2f}, '
                  f'p90 {pct([x for x, _ in bef], 0.9):.2f}; weighted by tokens {sum(x * n for x, n in bef) / sum(n for _, n in bef):.2f}')
            print(f'  loop-free right thinking (4,096+ tokens): n {len(fr)}, median {statistics.median(fr):.2f}, p90 {pct(fr, 0.9):.2f}')
        # 2. self-escape (meaningful on arms with no closer)
        print('\n== 2. self-escape: answers whose most repeated line (>= L tokens) came back k times ==')
        for minlen in (12, 6):
            print(f'  line >= {minlen} tokens; k: answers reaching k | finished by itself (stop) | of those right | stuck')
            mx = []
            for r in recs:
                think = r['out'][:next((i for i, t in enumerate(r['out']) if t == close_id), len(r['out']))]
                c = Counter(l[2] for l in lines(think) if len(l[2]) >= minlen)
                mx.append((max(c.values()) if c else 0, r))
            for k in KS:
                hit = [r for m, r in mx if m >= k]
                stop = [r for r in hit if r['finish'] == 'stop' and not any(e['kind'] in ('loop close', 'answer close') for e in r['events'])]
                print(f"    k {k:>2}: {len(hit):>3} | {len(stop):>3} | {sum(r['ok'] for r in stop):>3} | {sum(r['finish'] == 'stuck' for r in hit):>3}")
        # 3. precursors
        print(f'\n== 3. doubt words per 1k tokens: the {WINDOW} before a loop onset (O2) vs every window of loop-free right answers ==')
        cache = {}

        def rate(r, a, b):
            if b - a < 256:
                return None
            key = (id(r), a, b)
            if key not in cache:
                cache[key] = len(REJECT.findall(tok.decode(r['out'][a:b]))) * 1000 / (b - a)
            return cache[key]
        idx = {f"{r['id']}#{r.get('sample', 0)}": r for r in recs}
        pre = [rate(idx[l['key']], max(0, l['o']['o2'] - WINDOW), l['o']['o2']) for l in loops if l['o'] and l['how'] != 'answer close']
        pre = [x for x in pre if x is not None]
        free = []
        for r in recs:
            if r['ok'] and r['finish'] == 'stop' and not any(e['kind'] in ('loop close', 'answer close') for e in r['events']):
                for a in range(0, len(r['out']) - WINDOW + 1, WINDOW):
                    x = rate(r, a, a + WINDOW)
                    if x is not None:
                        free.append(x)
        if pre and free:
            print(f'  before onset: n {len(pre)}, median {statistics.median(pre):.2f}, p90 {pct(pre, 0.9):.2f}')
            print(f'  loop-free right windows: n {len(free)}, median {statistics.median(free):.2f}, p90 {pct(free, 0.9):.2f}')
            for th in (pct(free, 0.9), pct(free, 0.95), pct(free, 0.99)):
                print(f'    threshold {th:.2f}: arms before {sum(x >= th for x in pre)} of {len(pre)} onsets; '
                      f'on {sum(x >= th for x in free)} of {len(free)} loop-free right windows')


if __name__ == '__main__':
    main()
