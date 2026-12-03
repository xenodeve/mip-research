"""SE1's mark replayed over SE2's answers (MIP-Antiloop alone on Search rows f00-f03): the reach of SE3 (steer the retrieved fact)
and SE5 (the extract's form) on the reference they now sit on. CPU only, no model (modules master plan SE1, SE2, SE3, SE5).

THE RULE, fixed before any answer was read (2026-12-03):
  mark      the live detector of tools/igc/search_steer.py (SearchSteer, the step back alone: NoRetriever) fed each stored answer's
            tokens and tokprob token by token, exactly as scripts/pc/se3_fork_bank.fork_of feeds F's: SE1's first name in the
            thinking (se1_locate's frozen rule, revision 1), its feature read at the name's first token against SE1's FROZEN
            threshold (default out64, SE3's --search-feature default). One decision an answer; nothing after the first `</think>`.
            SE2's answers carry MIP-Antiloop's forced spans (loop close, answer close); the tokprob positions are the out_ids
            positions (checked here per mark: the tokprob id equals the stored token, as SE1's token_check).
  final     the final answer's name is its value's first occurrence in the thinking (SE1's commit moment, se1_detect.read_one):
            the matched gold alias when the rule scores the answer right, else the reply's value as the API reader extracted it
            (verdicts.json `value`); its token by se1_locate.token_at_char. Empty value (declined, no reply): no final name.
  where     per marked answer: `before` (mark token < the final name's token), `at` (the same token: the first name is the final
            value), `after`, `not in thinking` (the final value never occurs in the thinking), `no final value`. A step back at
            the mark removes the final value's first occurrence when `before` or `at`; `not in thinking` is also reached (the
            mark is in the thinking, the value only after it).
  reach     distinct questions with at least one answer the rule scores wrong and marked `before`, `at` or `not in thinking`;
            beside it, the same on answers the rule scores right (the step back's cost), and the marked answers whose first
            name is gold. Tune and check (SE1's detector sides; every row of f00-f03 is the arm half) are reported apart, never
            pooled. The mark against the first anti-loop span is recorded (the anti-loop acts only after the thinking it closes).
  score     `right` of records.json (the rule's score); the reader's label (se1_detect.label) only as a second column.

    python scripts/pc/se1_reach_se2.py [--work C:/Users/xenod/mip-work] [--feature out64] [--chunks 00,01,02,03]
           [--out results/modules-1201/se1-reach-se2.json]

--chunks (2026-12-03): SE2's chunks f04-f09 were added; f08-f09's reference F ran on another tir4b commit, so they are read apart
(their own --out), never pooled with f00-f07.

results/ gets ids and counts only: no question, name, gold or text. Build label of the stored answers: 4B NVFP4 W4A8 ·
llama.cpp+MIP · PC layer (RTX 5060 Ti), SE2 arm `antiloop`, frozen run-72569f4, tokprob,cand k 64.
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.pc import se1_detect as D  # noqa: E402
from scripts.pc import se1_locate as L  # noqa: E402
from scripts.pc.se3_fork_bank import fork_of  # noqa: E402
from tools.igc import search_steer as SS  # noqa: E402
from tools.igc.channel_signals import read_tokprob  # noqa: E402

RUN = 'fp-search-s2al-f{i:02d}/antiloop'   # SE2's arm (results/modules-1201/se2-antiloop.json `records`)
CHUNKS = (0, 1, 2, 3)
REACHED = ('before', 'at', 'not in thinking')


def final_token(text, row, rec, verdict, starts):
    """(where-key or token index) of the final answer's name: its first occurrence in the thinking (SE1's commit moment)."""
    value = L.matched_alias(text, row['answer']) if rec['right'] else None
    value = value or (verdict or {}).get('value')
    if not str(value or '').strip():
        return 'no final value'
    ch = L.first_occurrence(L.thinking_of(text), value)
    if ch is None:
        return 'not in thinking'
    return L.token_at_char(text, ch, starts)


def read(work, feature, chunks=CHUNKS):
    out = []
    for row, rec, verdict, out_ids, sig, tk, special in D.answers(work, chunks, RUN):
        f, det = fork_of(row, out_ids, sig, tk, feature)
        a = dict(id=row['id'], sample=rec['sample'], set=row['set'], side=row['side'], right=bool(rec['right']),
                 label=D.label(rec, verdict), tokens=len(out_ids), name=det.decided, read=det.mark is not None,
                 marked=f is not None)
        a['first_span'] = None
        if not a['marked']:
            out.append(a)
            continue
        info = f.detail['info']
        t = info['name_token']
        tp = read_tokprob(sig).get(t)
        a.update(name_token=t, cut=f.at + 1 - f.detail['back'], name_gold=L.name_is_gold(info['name'], row['answer']),
                 token_ok=bool(tp and tp['id'] == out_ids[t]))
        starts, total = L.token_byte_starts(out_ids, tk.id_to_token, special)
        a['text_covered'] = total == len(rec['text'].encode('utf-8'))
        ft = final_token(rec['text'], row, rec, verdict, starts) if a['text_covered'] else 'token map does not cover the text'
        if isinstance(ft, int):
            a['final_token'] = ft
            a['where'] = 'before' if t < ft else 'at' if t == ft else 'after'
        else:
            a['where'] = ft
        out.append(a)
    return out


def spans_of(work, chunks=CHUNKS):
    """{(id, sample): first anti-loop span start} from SE2's ids.jsonl."""
    got = {}
    for i in chunks:
        for line in open(Path(work) / 'bed4' / RUN.format(i=i) / 'ids.jsonl', encoding='utf-8'):
            x = json.loads(line)
            got[(x['id'], x['sample'])] = min((s[0] for s in x['spans']), default=None)
    return got


def summary(rows):
    def qs(xs):
        return dict(answers=len(xs), questions=len({x['id'] for x in xs}))
    res = {}
    for side in ('tune', 'check'):
        for st in ('popqa', 'simpleqa'):
            sel = [x for x in rows if x['side'] == side and x['set'] == st]
            if not sel:
                continue
            d = {}
            for score in (False, True):
                g = [x for x in sel if x['right'] == score]
                k = 'rule right' if score else 'rule wrong'
                d[k] = dict(all=qs(g), first_name=qs([x for x in g if x['name']]), marked=qs([x for x in g if x['marked']]),
                            where={w: qs([x for x in g if x.get('where') == w]) for w in
                                   ('before', 'at', 'after', 'not in thinking', 'no final value')},
                            reached=qs([x for x in g if x.get('where') in REACHED]),
                            marked_name_gold=qs([x for x in g if x.get('name_gold')]))
            res[f'{side}|{st}'] = d
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', default='C:/Users/xenod/mip-work')
    ap.add_argument('--feature', default=SS.DEFAULT_FEATURE, choices=D.FEATURES)
    ap.add_argument('--chunks', default=','.join(f'{i:02d}' for i in CHUNKS))
    ap.add_argument('--out', default=str(ROOT / 'results/modules-1201/se1-reach-se2.json'))
    a = ap.parse_args()
    chunks = tuple(int(x) for x in a.chunks.split(','))
    names = f'f{chunks[0]:02d}-f{chunks[-1]:02d}'
    rows = read(a.work, a.feature, chunks)
    first = spans_of(a.work, chunks)
    for x in rows:
        x['first_span'] = first.get((x['id'], x['sample']))
        if x['marked']:
            x['mark_vs_first_span'] = ('no span' if x['first_span'] is None else
                                       'before' if x['name_token'] < x['first_span'] else 'inside or after')
    wrong_reached = {x['id'] for x in rows if not x['right'] and x.get('where') in REACHED}
    right_reached = {x['id'] for x in rows if x['right'] and x.get('where') in REACHED}
    by_side = defaultdict(dict)
    for side in ('tune', 'check'):
        sel = [x for x in rows if x['side'] == side]
        by_side[side] = dict(
            reach_questions=len({x['id'] for x in sel if not x['right'] and x.get('where') in REACHED}),
            reach_answers=sum(1 for x in sel if not x['right'] and x.get('where') in REACHED),
            cost_right_answers_reached=sum(1 for x in sel if x['right'] and x.get('where') in REACHED),
            cost_right_questions_reached=len({x['id'] for x in sel if x['right'] and x.get('where') in REACHED}),
            questions=len({x['id'] for x in sel}), answers=len(sel))
    res = dict(
        label=f'4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (RTX 5060 Ti), SE2 arm antiloop ({names}, '
              f'{len({x["id"] for x in rows})} q x 2 seeds), frozen run-72569f4, tokprob,cand k 64', chunks=[f'{i:02d}' for i in chunks],
        rule='scripts/pc/se1_reach_se2.py docstring (fixed before reading); the mark: tools/igc/search_steer.SearchSteer '
             '(se1_locate frozen rule, revision 1; SE1 FROZEN thresholds)',
        feature=a.feature, threshold=D.FROZEN[a.feature], answers=len(rows), rule_right=sum(x['right'] for x in rows),
        token_check=dict(Counter('tokprob id equals the stored token' if x['token_ok'] else 'differs'
                                 for x in rows if x['marked'])),
        text_covered=dict(Counter(str(x.get('text_covered')) for x in rows if x['marked'])),
        mark_vs_first_span=dict(Counter(x['mark_vs_first_span'] for x in rows if x['marked'])),
        reach=dict(by_side), by_side_set=summary(rows),
        reach_ids=dict(wrong=sorted(wrong_reached), right=sorted(right_reached)),
        answers_ids=[{k: x.get(k) for k in ('id', 'sample', 'side', 'set', 'right', 'label', 'marked', 'name_token', 'final_token',
                                            'where', 'name_gold', 'first_span')} for x in rows if x['marked']],
        note=f'every row of {names} is the arm half (search/rows-f-*.jsonl `half`); tune / check are SE1\'s detector sides, the '
             'thresholds frozen there, so this count tunes nothing. Not pooled across sides.')
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({k: res[k] for k in ('answers', 'rule_right', 'token_check', 'text_covered', 'mark_vs_first_span', 'reach')},
                     indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
