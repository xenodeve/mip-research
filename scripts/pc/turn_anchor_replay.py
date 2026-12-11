"""turn_anchor_replay.py: the replay gate of --turn-anchor (modules master plan PY4f-tc, PB-37's second shape). CPU only.

Over every stored answer under WORK (ids.jsonl, the `cut/` copies left out), the answer-turn loop reads are replayed as tir4b reads
them, with the flag off (the reads after the last `</think>`, as built) and on (the reads from where the phase last became `answer`),
and the first fire of each is compared. Only an answer where a `</think>` is taken while the phase is already `answer` can differ (a
mark the model writes in its reply); every other answer is identical by construction (Rollout.answer_anchor() == answer_start() when
no such mark exists), counted and asserted on a sample.

How the reads are replayed: a real tir4b.Rollout per mode with the folder's own flags (arm.json: guard_progress, shape_cap, cover_cap;
a folder without arm.json reads the base checks only, labelled); its phase is rebuilt from the tokens and the stored spans (a
`</think>` in the thinking opens the answer; a `tool response`, `answer returned` or `code answer returned` span puts the thinking
back, as tool_reply and thinking_reopened do); Rollout.looping_now() is called at the answer's request ends at CHUNK cadence from the
turn's start and at the end of each answer segment (the live cadence; a request of one token under an armed ban is read here at CHUNK
too, so a position is within CHUNK of the live one); the replay of an answer stops at its first `answer close` span (the text after
the cue is not the loop's). Which read fired is named (repeat, line_back, shape, cover); at the first fire the floors of the rewind
and the close are read too (loop_rewind / loop_start found a loop or not).

Prints and writes counts, ids, positions and finish/right flags only: no text, gold or value is read or printed (records.json is
loaded for id, sample, right, finish only; verdicts.json, triage.json, reader logs and .env are never opened). Resumable: every folder
done is one line of the progress file, read back at start.

    python scripts/pc/turn_anchor_replay.py --work C:/Users/xenod/mip-work --progress P.jsonl [--out results/...json]
"""
import argparse
import hashlib
import json
import os
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

RESET_KINDS = {'tool response', 'answer returned', 'code answer returned'}   # tool_reply / thinking_reopened: the phase is `think`
SKIP_PARTS = {'cut'}


def folder_kind(rel):
    """What the folder is: a gate fixture run (synthetic thinking against the fake server), a code-tree copy, or model records."""
    top = rel.split('/')[0]
    if top.startswith(('q3-gate-', 'gate-', 'q5-gate', 'q9-gate')):
        return 'gate fixture (fake server)'
    return 'model records'


def build_label(rel):
    top = rel.split('/')[0]
    if top == 'a100':
        return '4B bf16 · vLLM · A100'
    if top == 'colab-bed4':
        return 'colab-bed4 (Colab VM; label per folder setup)'
    return '4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer'


def module_of(rid):
    """The module a row belongs to, from its id: the tool rows (MIP-Tools: B1-, bfcl-, the gate fixtures' tool rows), py2gen /
    CRUXEval (MIP-Sandbox), Search (simpleqa, popqa), and the mathematics sets (DeepMind, MATH-500, stdmath) as the rest."""
    r = rid.lower().split('__')[-1]
    if r.startswith(('b1-', 'bfcl', 't1-tools', 'open', 'trust', 'plain', 'reopen', 'sy')):
        return 'tools'
    if r.startswith(('py2gen-', 'cruxeval', 'cx-')):
        return 'py'
    if r.startswith(('simpleqa', 'popqa')):
        return 'search'
    return 'math'


def flags_of(folder):
    p = folder / 'arm.json'
    if not p.exists():
        return None
    try:
        d = json.loads(p.read_text(encoding='utf-8'))
    except Exception:   # noqa: BLE001
        return None
    a = d.get('args') if isinstance(d.get('args'), dict) else d
    return dict(guard_progress=bool(a.get('guard_progress')), shape_cap=int(a.get('shape_cap') or 0),
                cover_cap=int(a.get('cover_cap') or 0), arm=d.get('arm') or d.get('label') or folder.name,
                ban=bool(a.get('code_ban') or a.get('code_ban_read')))


def rights_of(folder, ids_rows):
    """right / finish per ids.jsonl line: by position when the two files align on (id, sample), else by a unique (id, sample)."""
    p = folder / 'records.json'
    if not p.exists():
        return [None] * len(ids_rows)
    try:
        recs = json.loads(p.read_text(encoding='utf-8'))
    except Exception:   # noqa: BLE001
        return [None] * len(ids_rows)
    if isinstance(recs, dict):
        recs = recs.get('records') or list(recs.values())
    acts = ('answer close', 'answer rewind', 'livelock close')
    slim = [(r.get('id'), r.get('sample'), r.get('right'), r.get('finish'), r.get('orig_key'),
             sorted({e.get('kind') for e in (r.get('events') or ()) if isinstance(e, dict) and e.get('kind') in acts}))
            for r in recs if isinstance(r, dict)]
    del recs
    if len(slim) == len(ids_rows) and all(s[0] == x['id'] and s[1] == x.get('sample') for s, x in zip(slim, ids_rows)):
        return [(s[2], s[3], s[4], s[5]) for s in slim]
    by = defaultdict(list)
    for s in slim:
        by[(s[0], s[1])].append(s)
    out = []
    for x in ids_rows:
        got = by.get((x['id'], x.get('sample')))
        out.append((got[0][2], got[0][3], got[0][4], got[0][5]) if got and len(got) == 1 else None)
    return out


class Replayer:
    def __init__(self, tok_path):
        from transformers import AutoTokenizer
        from tools.igc import tir4b
        self.tir4b = tir4b
        self.tok = AutoTokenizer.from_pretrained(tok_path)
        eos = [self.tok.convert_tokens_to_ids('<|endoftext|>'), self.tok.convert_tokens_to_ids('<|im_end|>')]
        self.ids = tir4b.Ids(self.tok, eos)
        self.close = self.ids.think_close
        self.tool_resp = self.tok.convert_tokens_to_ids('<tool_response>')

    def segments(self, prompt, out, spans):
        """The answer segments [(turn start, end, marks in it)] and the phase resets; None when no mark is taken in an answer."""
        resets, stop = set(), len(out)
        for a, b, k in spans:
            if k in RESET_KINDS:
                resets.add(b)
            if k == 'answer close' and a < stop:
                stop = a
        if not spans and self.tool_resp is not None:
            for i, t in enumerate(out):
                if t == self.tool_resp:
                    resets.add(i + 1)
        phase = 'answer' if self.close in prompt[-6:] else 'think'
        segs, start, marks = [], 0 if phase == 'answer' else None, []
        for i in range(stop):
            if i in resets and phase == 'answer':
                segs.append((start, i, marks))
                phase, start, marks = 'think', None, []
            if out[i] == self.close:
                if phase == 'think':
                    phase, start, marks = 'answer', i + 1, []
                else:
                    marks.append(i + 1)
        if phase == 'answer':
            segs.append((start, stop, marks))
        return segs, resets, stop

    def first_fire(self, prompt, out, spans, flags, anchored, segs, resets, stop, tally=None):
        """`tally` (a Counter, optional): every request the replay reads (one per check point) checked against vLLM's known limits
        as sim_replay checks them (tir4b.vllm_refusal on the context read, the request's size as Rollout._request gives it in the
        answer, and the request's logit bias): `requests`, `refused` and one key per reason."""
        tir4b = self.tir4b
        from tools.igc import external_score
        arm = tir4b.Arm(turn_anchor=anchored, guard_progress=flags['guard_progress'], shape_cap=flags['shape_cap'],
                        cover_cap=flags['cover_cap'])
        r = tir4b.Rollout(dict(id='replay', suite='replay', answer=''), 0, list(prompt), arm, self.ids, self.tok, seed=1,
                          thinking=self.close not in prompt[-6:])
        sp_ends = sorted(b for _a, b, _k in spans)
        for s0, s1, _marks in segs:
            # the request after the turn opens starts where the text then ends: after a runner close (`\n</think>\n\n`, its mark
            # in the middle) at the span's end, not at the mark + 1; after any later put of software's text, at that put's end
            grid0 = max([b for a, b, _k in spans if a < s0 <= b] or [s0])
            # the turn opens: the text up to its start, the phase set as take() sets it
            r.out = list(out[:s0])
            if r.phase != 'answer':
                r.phase = 'answer'
            r.spans = [list(x) for x in spans if x[1] <= s0]
            checks, at = [], grid0
            puts = sorted(b for a, b, _k in spans if grid0 < b < s1)
            while True:
                nxt = at + tir4b.CHUNK
                put = next((b for b in puts if at < b <= nxt), None)
                if put is not None:   # a put ends a request (at `=`; its checks run only once CHUNK tokens passed): resume after it
                    at = put
                    continue
                if nxt >= s1:
                    break
                checks.append(nxt)
                at = nxt
            checks.append(s1)
            for p in checks:
                r.out = list(out[:p])
                r.spans = [list(x) for x in spans if x[1] <= p]
                if tally is not None:
                    most = min(r.left(), tir4b.CHUNK)
                    if most >= 1:   # a request is asked only while there is room (Rollout._request ends the answer `length` else)
                        tally['requests'] += 1
                        why = tir4b.vllm_refusal(len(r.prompt) + len(r.out), most, r.bias())
                        if why:
                            tally['refused'] += 1
                            tally['refused: ' + why.split(':')[0][:60]] += 1
                before = Counter({k: dict(v).get('held', 0) for k, v in r.dcount.items()})
                if r.looping_now():
                    held = {k: dict(v).get('held', 0) - before.get(k, 0) for k, v in r.dcount.items()}
                    window = r.out[r.answer_anchor():]
                    if held.get('shape cap'):
                        kind = 'shape'
                    elif held.get('cover cap'):
                        kind = 'cover'
                    elif _cycle(window) or external_score.counting(window, progress=flags['guard_progress']):
                        kind = 'repeat'
                    else:
                        kind = 'line_back'
                    floor = max(r.answer_anchor(), max([b for b in sp_ends if b <= p], default=0))
                    return dict(at=p, turn_offset=p - r.answer_anchor(), kind=kind, turn_start=r.answer_anchor(),
                                rewind_finds=tir4b.loop_rewind(r.out[floor:]) is not None,
                                close_cut=tir4b.loop_start(r.out[floor:]) is not None)
            r.phase = 'think'   # a reset (tool reply, reopened thinking) or the replay's stop
        return None


def _cycle(tokens, longest=4096, rounds=20):
    """external_score.repeating's exact-cycle part alone (its line-back part is named line_back here)."""
    for period in range(1, longest + 1):
        count = rounds if period <= 512 else 8
        if len(tokens) < period * count or tokens[-1] != tokens[-1 - period]:
            continue
        tail = tokens[-period * count:]
        if tail == tail[:period] * count:
            return True
    return False


def walk(work):
    for dp, dns, fns in os.walk(work):
        dns[:] = sorted(d for d in dns if d not in SKIP_PARTS)
        if 'ids.jsonl' in fns:
            yield Path(dp)


def order_key(rel, mods):
    """Tool rows first, then py2gen / CRUXEval, then math (and the rest), as the plan row asks."""
    rank = 0 if 'tools' in mods else 1 if 'py' in mods else 2
    return (rank, rel)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', default='C:/Users/xenod/mip-work')
    ap.add_argument('--tok', default=os.environ.get('MIP_TOK', 'C:/Users/xenod/mip-work/q4b-hf'))
    ap.add_argument('--progress', required=True)
    ap.add_argument('--out', default=None)
    ap.add_argument('--limit-folders', type=int, default=0)
    ap.add_argument('--only', action='append', default=[], help='a folder (relative to --work) to replay alone, printed, no progress')
    args = ap.parse_args(argv)
    work = Path(args.work)
    prog = Path(args.progress)
    done = {}
    if prog.exists():
        for line in prog.read_text(encoding='utf-8').splitlines():
            if line.strip():
                x = json.loads(line)
                done[x['folder']] = x
    folders = []
    for f in walk(work):
        rel = f.relative_to(work).as_posix()
        mods = set()
        with open(f / 'ids.jsonl', encoding='utf-8') as fh:
            for line in fh:
                i = line.find('"id": "')
                if i >= 0:
                    mods.add(module_of(line[i + 7:line.index('"', i + 7)]))
                if len(mods) >= 3:
                    break
        folders.append((order_key(rel, mods), rel, f))
    folders.sort()
    if args.limit_folders:
        folders = folders[:args.limit_folders]
    if args.only:
        folders = [x for x in folders if x[1] in set(args.only)]
    rp = Replayer(args.tok)
    t0 = time.time()
    with open(prog, 'a', encoding='utf-8') as pf:
        for n, (_k, rel, f) in enumerate(folders):
            if rel in done:
                continue
            flags = flags_of(f)
            rows = []
            with open(f / 'ids.jsonl', encoding='utf-8') as fh:
                for line in fh:
                    if line.strip():
                        rows.append(json.loads(line))
            rights = rights_of(f, rows)
            res = dict(folder=rel, kind=folder_kind(rel), build=build_label(rel), flags=flags, answers=len(rows), candidates=[],
                       hashes=[], control=None)
            tally = dict(off=Counter(), on=Counter())   # vllm_refusal over every request the replay reads (task 5 of the cut brief)
            fl = flags or dict(guard_progress=False, shape_cap=0, cover_cap=0, arm=f.name, ban=False)
            for x, rr in zip(rows, rights):
                out, prompt, spans = x.get('out_ids') or [], x.get('prompt_ids') or [], x.get('spans') or []
                h = hashlib.sha1(json.dumps([prompt[-64:], out]).encode()).hexdigest()[:16]
                res['hashes'].append(h)
                segs, resets, stop = rp.segments(prompt, out, spans)
                if not any(m for _a, _b, m in segs):
                    # identical by construction; checked once per folder on its longest answer segment with no mark
                    if segs and (res['control'] is None or res['control']['len'] < max(b - a for a, b, _m in segs)):
                        res['control'] = dict(len=max(b - a for a, b, _m in segs), x=(prompt, out, spans, segs, resets, stop))
                    continue
                off = rp.first_fire(prompt, out, spans, fl, False, segs, resets, stop, tally=tally['off'])
                on = rp.first_fire(prompt, out, spans, fl, True, segs, resets, stop, tally=tally['on'])
                right, finish, orig, acted = rr if rr else (None, None, None, None)
                res['candidates'].append(dict(id=x['id'], sample=x.get('sample'), orig_key=orig, hash=h, module=module_of(x['id']),
                                              right=right, finish=finish, tokens=len(out), stop=stop,
                                              marks_in_answer=sum(len(m) for _a, _b, m in segs), off=off, on=on,
                                              acted=acted, answer_close_span=stop < len(out)))
            ctl = res.pop('control')
            if ctl is not None:
                a = rp.first_fire(*ctl['x'][:3], fl, False, *ctl['x'][3:], tally=tally['off'])
                b = rp.first_fire(*ctl['x'][:3], fl, True, *ctl['x'][3:], tally=tally['on'])
                res['control_same'] = a == b
            res['vllm'] = {k: dict(v) for k, v in tally.items()}
            if args.only:
                print(json.dumps(dict(folder=rel, flags=flags, control_same=res.get('control_same'),
                                      candidates=[{k: v for k, v in c.items() if k != 'hash'} for c in res['candidates']]), indent=None))
                continue
            pf.write(json.dumps(res) + '\n')
            pf.flush()
            print(f'[{n + 1}/{len(folders)}] {rel}: {len(rows)} answers, {len(res["candidates"])} with a mark in the answer '
                  f'({time.time() - t0:.0f}s)', flush=True)
    if args.out:
        summarize(prog, args.out)


def moved(c):
    off, on = c['off'], c['on']
    if off is None and on is None:
        return 'none both'
    if off is None:
        return 'none -> fire'
    if on is None:
        return 'fire -> none'
    if on['at'] < off['at']:
        return 'earlier'
    if on['at'] > off['at']:
        return 'later'
    return 'same'


def summarize(prog, out_path):
    rows = [json.loads(line) for line in Path(prog).read_text(encoding='utf-8').splitlines() if line.strip()]
    seen, table, moves, folders = set(), defaultdict(Counter), [], Counter()
    total = Counter()
    for res in rows:
        folders[res['kind']] += 1
        for h in res['hashes']:
            key = (res['kind'], res['build'], h)
            total[(res['kind'], res['build'], 'answers' if key not in seen else 'duplicates')] += 1
            seen.add(key)
    seen = set()
    calib, calib_cases = Counter(), []
    for res in rows:
        for c in res['candidates']:
            key = (res['kind'], res['build'], c['hash'])
            if key in seen:
                continue
            seen.add(key)
            if c.get('acted') is not None and not c['acted'] and not c.get('answer_close_span') and c['finish'] != 'stuck':
                calib['no answer act on record'] += 1
                if c['off'] is not None and c['off']['at'] < c['stop']:
                    calib['replay-off fires before the end anyway'] += 1
                    calib_cases.append(dict(folder=res['folder'], id=c['id'], sample=c['sample'], off=c['off'], stop=c['stop']))
            m = moved(c)
            rw = 'right' if c['right'] is True else 'wrong' if c['right'] is False else 'unknown'
            arm = (res.get('flags') or {}).get('arm') or Path(res['folder']).name
            c['module'] = module_of(c['id'])
            table[(res['kind'], res['build'], c['module'])][(m, rw)] += 1
            if m not in ('none both', 'same'):
                moves.append(dict(folder=res['folder'], arm=arm, id=c['id'], sample=c['sample'], orig_key=c['orig_key'], module=c['module'],
                                  right=c['right'], finish=c['finish'], tokens=c['tokens'], marks_in_answer=c['marks_in_answer'],
                                  move=m, off=c['off'], on=c['on']))
    vllm = defaultdict(Counter)
    for res in rows:
        for mode, c in (res.get('vllm') or {}).items():
            vllm[mode].update(c)
    out = dict(folders=dict(folders), answers={' | '.join(k): v for k, v in total.items()},
               vllm_refusal={k: dict(v) for k, v in vllm.items()},
               by_module={' | '.join(k): {f'{a} / {b}': n for (a, b), n in v.items()} for k, v in table.items()},
               moved=moves, calibration=dict(calib), calibration_cases=calib_cases)
    Path(out_path).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding='utf-8')
    return out


if __name__ == '__main__':
    main()
