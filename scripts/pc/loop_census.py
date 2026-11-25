"""loop_census.py: every loop in the stored answers, by structure, with its onset, kind, end, and the delay of every detector (CPU only).

Loop detection study, 2026-11-25 (docs/plans/2026-11-25-loop-detection-study.md). A loop here is by structure (tools/igc/loop_onset.py),
not by the detectors that ran: a stretch of lines that adds no new number and no new relation in which a unit is written again, a token
run inside one line, or a known algorithm past its end. Each is labelled with:
- its two onsets (relation: the stretch's first line; surface: the first rewrite), its end, its rewrites k;
- its kind (loop_class.classify, the decide layer's classes A-F, read at the loop's end; G added: a long division in the final answer);
- how it ended: a close (the event the records name, with the driver check that found it first in replay), or the model left it (a
  line with a new fact, its own `</think>`, the end of its answer), or the answer ran out (`length`, `stuck`);
- for every detector, the driver's (early_cycle, the repeat check: exact cycle and digit-masked counting, line_back, shape cap, cover
  cap) and the study's count-only ones (no_new_fact, recheck_true, algorithm_end, token_run), the first token it fires at inside the
  loop, or none.
The split by question is fixed before any reading: sha256(question id + SALT), first byte even -> half A (development), odd -> B
(held out). A fork's question is its original row.

Sources (each with its build label; never pooled in one number):
- results/token-channel dev1, dev2, miss1, arms a (text puts) and b (channel): 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer
- results/arithmetic-mode pc4-base, pc9-handoff: 4B bf16 GGUF · llama.cpp · 5060 Ti; no thinking, greedy, max_tokens 4,096
  (records hold text only; ids re-encoded with scripts/pc/bpe_encode.py, which reproduces stored ids exactly)
- with --extra DIR=LABEL (records the repository does not hold): frozen10 a/a2/a3, p24 a/b/c, the stage-3 forks.

python scripts/pc/loop_census.py --tok TOKENIZER.json --out OUT.json [--extra DIR=LABEL ...] [--jobs N]
"""
import argparse
import hashlib
import json
import sys
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts' / 'pc'))

SALT = '|loop-detection-study-2026-11-25'
LINES = (198, 271)
DIGITS = frozenset(range(15, 25))
REPEAT_EVERY = 64   # the census reads the repeat check every 64 new tokens (see replay_detectors)
REPO_SOURCES = [(f'token-channel/{d}/{a}', ROOT / 'results' / 'token-channel' / d / a, '4B NVFP4 W4A8 · llama.cpp+MIP · PC layer')
                for d in ('dev1', 'dev2', 'miss1') for a in ('a', 'b')]
REPO_SOURCES += [(f'arithmetic-mode/{d}', ROOT / 'results' / 'arithmetic-mode' / d,
                  '4B bf16 GGUF · llama.cpp · 5060 Ti (no thinking, greedy, 4,096 cap)') for d in ('pc4-base', 'pc9-handoff')]
DETECTORS = ('early_cycle', 'repeat_cycle', 'line_back', 'shape_cap', 'cover_cap', 'no_new_fact', 'recheck_true', 'algorithm_end',
             'token_run', 'copy_run')
KINDS = {'A': 'A true equation re-checked', 'B': 'B doubt how the question reads', 'C': 'C form choice', 'D': 'D factor search or '
         'known algorithm', 'E': 'E token run', 'F': 'F contradiction or other', 'G': 'G long division in the final answer'}


def half(qid):
    return 'A' if hashlib.sha256((qid + SALT).encode()).digest()[0] % 2 == 0 else 'B'


def question_of(tok, prompt_ids):
    p = tok.decode(prompt_ids)
    if 'user\n' in p:
        p = p.split('user\n', 1)[1]
    return p.split('<|im_end|>', 1)[0].strip()


class Shape:
    """--shape-cap's rounds, fed incrementally (tir4b.shape_rounds on the collapsed tokens)."""

    def __init__(self):
        self.c, self.prev = [], False

    def feed(self, t):
        d = t in DIGITS
        if not (d and self.prev):
            self.c.append(-1 if d else t)
        self.prev = d

    def rounds(self, period=128, look=128 * 600):
        c, n, best = self.c, len(self.c), 0
        for p in range(1, min(period, n - 1) + 1):
            if c[-1] != c[-1 - p]:
                continue
            j, stop = n - 1, max(p, n - look)
            while j >= stop and c[j] == c[j - p]:
                j -= 1
            best = max(best, (n - 1 - j) // p + 1)
        return best


def replay_detectors(ids, new, think_close, question, breaks, progress, tok):
    """{detector: [positions it fires at]} over the whole answer, each window (thinking from 0, the answer after `</think>`)."""
    from tools.igc.stream_detect import EarlyCycle, LineBack, RepeatCycle, Stream
    from tools.igc.tir4b import COVER_SHARE, Cover
    from tools.igc import loop_onset as lo
    class Repeat(RepeatCycle):
        """The repeat check read every REPEAT_EVERY new tokens only (the stream reads it every 16 and at line ends): its first fire
        here is at most REPEAT_EVERY tokens after the stream's. It is the costliest check (1 ms a token at every 16), and the census
        reads 6.3M tokens."""

        def feed(self, stream, i, new):
            if not new or stream.new_count % REPEAT_EVERY:
                return None
            return RepeatCycle.feed(self, stream, i, new) if stream.new_count % self.every == 0 else None

    early, rep, back = EarlyCycle(), Repeat(progress=progress), LineBack()
    mine = lo.detectors(question, breaks)
    st = Stream(LINES, think_close, [], decode=tok.decode)
    dets = [early, rep, back] + mine
    st.detectors = dets
    st._reset()
    fires = {d: [] for d in DETECTORS}
    shape, cover, wstart = Shape(), Cover(DIGITS, 32768), 0
    for i, t in enumerate(ids):
        st.tokens.append(t)
        if t == think_close:
            st.phase, st.floor = 'answer', i + 1
            st._reset()
            shape, cover, wstart = Shape(), Cover(DIGITS, 32768), i + 1
            continue
        st.new_count += new[i]
        for d in dets:
            if st.phase not in d.phases:
                continue
            if d.feed(st, i, new[i]) is not None:
                fires[d.name].append(i)
        shape.feed(t)
        if new[i] and (i - wstart) % 256 == 255:
            if shape.rounds() >= 1024:
                fires['shape_cap'].append(i)
            if cover.feed(st.tokens, wstart) >= COVER_SHARE:
                fires['cover_cap'].append(i)
    copy = next(d for d in mine if d.name == 'copy_run')
    copy._end_run(len(ids))
    fires['copy runs'] = copy.runs
    return fires


def first_in(fires, lo_, hi):
    for p in fires:
        if lo_ <= p <= hi:
            return p
        if p > hi:
            return None
    return None


def answer_g(lines):
    """Lines of a long division written step by step: the tracker's long-division checks, or the words of the written layout."""
    import re
    from tools.igc.algorithm_track import Tracker
    t, hit = Tracker(), set()
    for j, (_, _, text) in enumerate(lines):
        try:
            if any(c.kind == 'long division' for c in t.feed(text)):
                hit.add(j)
        except Exception:   # noqa: BLE001
            pass
        if re.search(r'(?i)\bbring (?:down|the)\b|\bremainder\b.*\d|\b\d+\s*(?:\\times|×|\*|x)\s*\d\s*=\s*\d+\b', text):
            hit.add(j)
    return hit


_TOK = {}


def one(job):
    name, label, rec, x, arm, tok_path = job
    from tools.igc import loop_onset as lo
    from tools.igc.loop_class import classify
    from tools.igc.vocab_json import VocabTokenizer
    key = (x is None, tok_path)
    if key not in _TOK:   # one tokenizer a worker, not one an answer
        if x is None:
            from bpe_encode import BpeTokenizer
            t = BpeTokenizer(tok_path)
        else:
            t = VocabTokenizer(tok_path)
        _TOK[key] = (t, lo.line_breaks(t))
    tok, breaks = _TOK[key]
    think_close = arm.get('think_close', 248069)
    if x is not None:
        ids, spans = x['out_ids'], x.get('spans') or []
        question = question_of(tok, x['prompt_ids'])
    else:
        ids, spans = tok.encode(rec['text']), []
        question = ''
    new = [True] * len(ids)
    for s, e, _ in spans:
        for k in range(s, min(e, len(ids))):
            new[k] = False
    no_think = bool(arm.get('no_think'))
    tc = ids.index(think_close) if think_close in ids else None
    windows = []
    if no_think:
        windows.append(('answer', 0, len(ids)))
    else:
        windows.append(('think', 0, tc if tc is not None else len(ids)))
        if tc is not None:
            windows.append(('answer', tc + 1, len(ids)))
    fires = replay_detectors(ids, new, None if no_think else think_close, question, breaks, bool(arm.get('guard_progress')), tok)
    if no_think:
        pass
    closes = [(e['kind'], e['at'], e.get('cut_tokens', 0) or 0) for e in rec.get('events') or []
              if e['kind'] in ('loop close', 'answer close')]
    qid = rec.get('orig_key', f"{rec['id']}#{rec['sample']}").split('#')[0]
    qid = qid.split('__', 1)[1] if '__' in qid else qid
    prefix = int(rec.get('fork_prefix_tokens') or 0)
    eps = []
    for phase, ws, we in windows:
        seed = lo.facts(question) if phase == 'think' or no_think else ()
        got, lines = lo.episodes(ids, tok.decode, breaks, ws, we, phase, question, seed)
        glines = answer_g(lines) if phase == 'answer' else set()
        for ep in got:
            loop = (ep.structure == 'stretch' and ep.k >= 2) or ep.structure in ('token run', 'algorithm')
            if ep.structure == 'stretch' and ep.k < 1:
                continue
            onset_s = ep.onset_surface if ep.onset_surface is not None else ep.onset_relation
            last = ep.line_end == len(lines) - 1 or ep.end >= we - 2
            close = next((c for c in closes if min(ep.onset_relation, onset_s) <= c[1] <= ep.end + 3 or (last and ws <= c[1] <= we + 3)
                          and c[1] >= ep.onset_relation), None)
            if close is not None:
                lead = {d: first_in(fires[d], ep.onset_relation, close[1]) for d in DETECTORS[:5]}
                cand = [(p, d) for d, p in lead.items() if p is not None]
                by = min(cand)[1] if cand else ('its loop was cut out of the stored text' if close[2] else 'not found in replay')
                end_how, end_at = f'{close[0]} ({by})', close[1]
            elif last and phase == 'think' and tc is not None:
                end_how, end_at = 'left: the model closed its thinking', ep.end
            elif last:
                fin = rec.get('finish')
                end_how = 'left: the model ended its answer' if fin == 'stop' else f'ran out ({fin})'
                end_at = ep.end
            else:
                end_how, end_at = 'left: a new fact', ep.end
            if ep.structure == 'token run':
                kind = 'E'
            elif ep.structure == 'algorithm':
                kind = 'G' if phase == 'answer' and 'long division' in ep.detail[0] else 'D'
            else:
                text = ''.join(t for _, _, t in lines[max(0, ep.line_end - 80):ep.line_end + 1])
                try:
                    kind = classify(text, question)[0]
                except Exception:   # noqa: BLE001
                    kind = 'F'
                if phase == 'answer' and any(ep.line_first <= j <= ep.line_end for j in glines):
                    kind = 'G'
            if prefix and end_at < prefix:
                continue   # a fork's prefix: the loop belongs to the run the prefix came from
            det = {d: first_in(fires[d], min(ep.onset_relation, onset_s), end_at) for d in DETECTORS}
            eps.append(dict(phase=phase, structure=ep.structure, loop=loop, k=ep.k, onset_relation=ep.onset_relation,
                            onset_surface=onset_s, end=end_at, end_how=end_how, cut=close[2] if close else 0, kind=kind,
                            lines=[ep.line_first, ep.line_end], detail=ep.detail, fires=det,
                            copy_run=max([min(b, end_at) - max(a, min(ep.onset_relation, onset_s)) + 1 for a, b in fires['copy runs']
                                          if a <= end_at and b >= min(ep.onset_relation, onset_s)] or [0])))
    return dict(source=name, label=label, id=rec['id'], sample=rec['sample'], qid=qid, half=half(qid), right=bool(rec.get('right')),
                finish=rec.get('finish'), tokens=len(ids), record_tokens=rec.get('tokens'), think_close=tc, prefix=prefix,
                closes=closes, episodes=eps, fires={d: v[:400] for d, v in fires.items() if d != 'copy runs'},
                copy_runs=fires['copy runs'])


def jobs(sources, tok_path):
    for name, d, label in sources:
        d = Path(d)
        recs = json.loads((d / 'records.json').read_text(encoding='utf-8'))
        arm = json.loads((d / 'arm.json').read_text(encoding='utf-8'))
        xs = [None] * len(recs)
        if (d / 'ids.jsonl').exists():
            xs = [json.loads(s) for s in (d / 'ids.jsonl').read_text(encoding='utf-8').splitlines() if s.strip()]
        for rec, x in zip(recs, xs):
            if x is not None:
                assert x['id'].split('#')[0] == str(rec['id']).split('#')[0], (x['id'], rec['id'])
            if isinstance(rec.get('events'), str):
                import ast
                rec['events'] = ast.literal_eval(rec['events'])
            for k in ('right', 'sample'):
                if isinstance(rec.get(k), str):
                    rec[k] = rec[k] == 'True' if k == 'right' else int(rec[k])
            yield (name, label, rec, x, arm, tok_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tok', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--extra', nargs='*', default=[], help='DIR=NAME=LABEL')
    ap.add_argument('--jobs', type=int, default=6)
    a = ap.parse_args()
    sources = list(REPO_SOURCES)
    for e in a.extra:
        d, name, label = e.split('=', 2)
        sources.append((name, d, label))
    part = Path(a.out + '.part.jsonl')   # one answer a line, so a stopped run resumes where it was
    out = [json.loads(s) for s in part.read_text(encoding='utf-8').splitlines() if s.strip()] if part.exists() else []
    done = {(r['source'], str(r['id']), int(r['sample'])) for r in out}
    todo = (j for j in jobs(sources, a.tok) if (j[0], str(j[2]['id']), int(j[2]['sample'])) not in done)

    def take(futs, f):
        for fut in futs:
            r = fut.result()
            out.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(r['source'], r['id'], r['sample'], len(r['episodes']), flush=True)

    # bounded submission: at most two answers a worker in flight (Executor.map would pickle every answer at once)
    with ProcessPoolExecutor(a.jobs, max_tasks_per_child=8) as pool, part.open('a', encoding='utf-8') as f:
        flight = set()
        for j in todo:
            flight.add(pool.submit(one, j))
            if len(flight) >= 2 * a.jobs:
                ready, flight = wait(flight, return_when=FIRST_COMPLETED)
                take(ready, f)
        take(flight, f)
    Path(a.out).write_text(json.dumps(out), encoding='utf-8')
    c = Counter((r['source'], r['half']) for r in out)
    print(c)


if __name__ == '__main__':
    main()
