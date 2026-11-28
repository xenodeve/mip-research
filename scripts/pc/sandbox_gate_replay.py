"""sandbox_gate_replay.py: the Sandbox gate (master plan G8) replayed on the stored answers (simulation, CPU only, count only).

Every stored answer of results/token-channel (dev1, dev2, miss1; arms a and b; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer; development
rows; 144 answers) is fed token by token through a stream_detect.Stream with the arm's loop detectors and sandbox_gate.SandboxGate, as
the channel's service is fed (software's spans as context, the model's tokens as new). The gate never acts; this lists what it records:

- per output (enumerated, execute, verify, block would pay): points, answers, distinct questions;
- execute: the steps and tokens the model spent on the algorithm after the point (from the point to the line end of its last step);
  tokens per step as the gate measured them on the onset steps (descriptive);
- verify: verdicts per source; every false with whether the answer finished wrong;
- enumerated: software's value against the model's final value and against the gold already in the records;
- block would pay: the token position against the fixed --force-after 512 position.
Every execute point and every false verify point is written out with its line and the two lines before it, to be read one by one;
the other verify points are written per source, one line each (--all) or a sample of 12 per source and verdict.

python scripts/pc/sandbox_gate_replay.py --tok <Qwen3.5-4B tokenizer folder> [--out FILE] [--detail FILE] [--all]
"""
import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc import tir4b  # noqa: E402
from tools.igc.sandbox_gate import SandboxGate  # noqa: E402
from tools.igc.standard_score import math_answer, math_value  # noqa: E402
from tools.igc.stand_in_tokenizer import StandInTokenizer  # noqa: E402
from tools.igc.stream_detect import Stream, loop_detectors  # noqa: E402

RUNS = [(d, a) for d in ('dev1', 'dev2', 'miss1') for a in ('a', 'b')]
FORCE_AFTER = 512


def same(a, b):
    try:
        va, vb = math_value(str(a)), math_value(str(b))
    except Exception:   # noqa: BLE001
        return None
    if va is None or vb is None:
        return None
    return va == vb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tok', required=True)
    ap.add_argument('--out', default=str(ROOT / 'results' / 'token-channel' / 'sandbox-gate-replay.txt'))
    ap.add_argument('--detail', default=None, help='every point as JSON lines (outside the repository by default: not written)')
    ap.add_argument('--all', action='store_true', help='write every verify point, not a sample')
    ap.add_argument('--only', default='', help='one run, e.g. dev1/a (a quick check)')
    a = ap.parse_args()
    tok = StandInTokenizer(a.tok)
    ids = tir4b.Ids(tok, [tok.convert_tokens_to_ids('<|endoftext|>')])
    takes = None
    import inspect
    takes = set(inspect.signature(tir4b.Arm.__init__).parameters) - {'self'}
    pts, notes, rows = [], [], []
    counts = Counter()
    answers = right_answers = 0
    detail = open(a.detail, 'w', encoding='utf-8') if a.detail else None
    for d, arm_name in [r for r in RUNS if not a.only or '/'.join(r) == a.only]:
        run = ROOT / 'results' / 'token-channel' / d / arm_name
        armj = json.loads((run / 'arm.json').read_text(encoding='utf-8'))
        arm = tir4b.Arm(**{k: v for k, v in armj.items() if k in takes})
        recs = {(r['id'], r['sample']): r for r in json.loads((run / 'records.json').read_text(encoding='utf-8'))}
        for line in (run / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            x = json.loads(line)
            rec = recs[(x['id'], x['sample'])]
            right = rec['right'] in (True, 'True', 1)
            answers += 1
            right_answers += right
            prompt = tok.decode(x['prompt_ids'])
            question = prompt.split('<|im_start|>user\n')[-1].split('<|im_end|>')[0]
            out_ids, spans = x['out_ids'], x.get('spans') or []
            inside = set()
            for s, e, _ in spans:
                inside.update(range(s, e))
            gate = SandboxGate(question, encode=tok.encode)
            st = Stream(ids.lines, ids.think_close, loop_detectors(arm) + [gate], decode=tok.decode)
            for i, t in enumerate(out_ids):
                st._enter(t, i not in inside)
            think_end = next((i for i, t in enumerate(out_ids) if t == ids.think_close), len(out_ids))
            tag = f"{d}/{arm_name} {x['id']}#{x['sample']}"
            final = math_answer(rec['text'])
            text_lines = rec['text'].split('</think>')[0].split('\n')
            for p in gate.points:
                p.update(tag=tag, qid=x['id'], finished=right, final=final, gold=rec.get('answer'), think_end=think_end)
                if p['line_no'] >= 0:
                    p['context'] = [ln[:200] for ln in text_lines[max(0, p['line_no'] - 2):p['line_no']]]
                pts.append(p)
                if detail:
                    detail.write(json.dumps(p, ensure_ascii=False) + '\n')
            for n in gate.notes:
                n.update(tag=tag, qid=x['id'], finished=right)
                notes.append(n)
            counts.update(gate.reader_counts)
            rows.append(dict(tag=tag, qid=x['id'], finished=right, think_end=think_end, final=final, gold=rec.get('answer')))
    if detail:
        detail.close()
    out = report(pts, notes, rows, counts, answers, right_answers, a.all)
    Path(a.out).write_text('\n'.join(out) + '\n', encoding='utf-8')
    print('\n'.join(ln for ln in out if not ln.startswith('    ')))


def report(pts, notes, rows, counts, answers, right_answers, all_verify):
    L = ['sandbox gate replay (2026-11-25): tools/igc/sandbox_gate.py on the stored answers, count only (master plan G8)',
         '(4B NVFP4 W4A8 · llama.cpp+MIP · PC layer; results/token-channel dev1, dev2, miss1, arms a and b; development rows; CPU;',
         ' tokenizer: tools/igc/stand_in_tokenizer.py, exact decode, greedy encode for the block cost)',
         f'answers {answers} ({right_answers} finished right, {answers - right_answers} wrong), distinct questions '
         f'{len({r["qid"] for r in rows})}', '']
    L.append('== per output: points / answers / distinct questions')
    for o in ('enumerated', 'execute', 'verify', 'block would pay'):
        sub = [p for p in pts if p['output'] == o]
        L.append(f'  {o:16} {len(sub):6} / {len({p["tag"] for p in sub}):3} / {len({p["qid"] for p in sub}):2}')
        for src, c in sorted(Counter(p['source'] for p in sub).items()):
            ss = [p for p in sub if p['source'] == src]
            L.append(f'      {src:44} {c:6} / {len({p["tag"] for p in ss}):3} / {len({p["qid"] for p in ss}):2}')
    L += ['', '== enumerated: software\'s value against the model\'s final value and the gold in the records']
    for p in [p for p in pts if p['output'] == 'enumerated']:
        pass
    by = defaultdict(Counter)
    for p in [p for p in pts if p['output'] == 'enumerated']:
        by[p['source']]['points'] += 1
        by[p['source']][f'value = gold: {same(p["value"], p["gold"])}'] += 1
        by[p['source']][f'value = model final: {same(p["value"], p["final"])}'] += 1
        by[p['source']][f'model final = gold: {same(p["final"], p["gold"])}'] += 1
    for src, c in by.items():
        L.append(f'  {src}: ' + ', '.join(f'{k} {v}' for k, v in sorted(c.items())))
    for p in [p for p in pts if p['output'] == 'enumerated' and same(p['value'], p['gold']) is not True]:
        L.append(f'    VALUE != GOLD {p["tag"]} {p["source"]} {p.get("expr", p.get("form"))} -> {p["value"]} | gold {p["gold"]}')
    L += ['', '== execute: the algorithm recognised; what the model spent on it after the point']
    ex = [p for p in pts if p['output'] == 'execute']
    for kind in sorted({p['source'] for p in ex}):
        sub = [p for p in ex if p['source'] == kind]
        spent = [p.get('last_step_at', p['at']) - p['at'] for p in sub]
        steps = [p.get('steps_after', 0) for p in sub]
        tps = [p['tokens_per_step'] for p in sub if p.get('tokens_per_step')]
        rem = [p['steps_remaining'] for p in sub if p.get('steps_remaining') is not None]
        L.append(f'  {kind}: {len(sub)} points on {len({p["tag"] for p in sub})} answers ({len({p["qid"] for p in sub})} questions); '
                 f'on answers that finished right {sum(p["finished"] for p in sub)}, wrong {sum(not p["finished"] for p in sub)}')
        L.append(f'      tokens after the point to the last step: total {sum(spent)}, median {statistics.median(spent) if spent else 0}, '
                 f'max {max(spent) if spent else 0}; steps after: total {sum(steps)}, median {statistics.median(steps) if steps else 0}')
        L.append(f'      tokens per step at the onset (descriptive): median {statistics.median(tps) if tps else None}, '
                 f'min {min(tps) if tps else None}, max {max(tps) if tps else None}; steps remaining by the mathematics: median '
                 f'{statistics.median(rem) if rem else None}, max {max(rem) if rem else None}, unknown {len(sub) - len(rem)}')
    for p in ex:
        L.append(f'    EXECUTE {p["tag"]} {"R" if p["finished"] else "W"} tok {p["at"]} [{p["source"]}] written {p["steps_written"]} '
                 f'remaining {p["steps_remaining"]} ({p["workload"]}); t/step {p["tokens_per_step"]}; hand {p["predicted_hand_tokens"]} '
                 f'vs block {p["block_cost"]}; after: {p.get("steps_after", 0)} steps, {p.get("last_step_at", p["at"]) - p["at"]} tokens')
        for c in p.get('context', []):
            L.append(f'        | {c}')
        L.append(f'        > {p["line"]}')
    L += ['', '== verify: verdicts per source (true / false / unknown); false: the answer finished right or wrong']
    ve = [p for p in pts if p['output'] == 'verify']
    for src in sorted({p['source'] for p in ve}):
        sub = [p for p in ve if p['source'] == src]
        v = Counter(p['verdict'] for p in sub)
        f = [p for p in sub if p['verdict'] == 'false']
        L.append(f'  {src:44} true {v["true"]:5}  false {v["false"]:4}  unknown {v["unknown"]:5}  | false on answers right '
                 f'{sum(p["finished"] for p in f)}, wrong {sum(not p["finished"] for p in f)}; distinct false lines '
                 f'{len({p["line"] for p in f})}, distinct lines {len({p["line"] for p in sub})}')
    for p in [p for p in ve if p['verdict'] == 'false']:
        L.append(f'    FALSE {p["tag"]} {"R" if p["finished"] else "W"} tok {p["at"]} [{p["source"]}] {p.get("claim", p.get("stated"))} '
                 f'| {p.get("reason", "")[:100]}')
        for c in p.get('context', []):
            L.append(f'        | {c}')
        L.append(f'        > {p["line"]}')
    shown = Counter()
    for p in [p for p in ve if p['verdict'] != 'false']:
        key = (p['source'], p['verdict'])
        if not all_verify and shown[key] >= 12:
            continue
        shown[key] += 1
        L.append(f'    {p["verdict"].upper():7} {p["tag"]} tok {p["at"]} [{p["source"]}] {p.get("claim", p.get("stated"))} | {p["line"][:160]}')
    L += ['', f'== block would pay (profile option only): against the fixed --force-after {FORCE_AFTER}']
    bp = [p for p in pts if p['output'] == 'block would pay']
    off = [p['at'] - FORCE_AFTER for p in bp]
    L.append(f'  points {len(bp)} on {len({p["tag"] for p in bp})} answers; before token {FORCE_AFTER}: {sum(o < 0 for o in off)}, '
             f'after: {sum(o >= 0 for o in off)}; offset median {statistics.median(off) if off else None}, min {min(off) if off else None}, '
             f'max {max(off) if off else None}')
    long_think = sum(r['think_end'] > FORCE_AFTER for r in rows)
    L.append(f'  answers whose thinking passed token {FORCE_AFTER} (where --force-after 512 opens a block in every one): {long_think} '
             f'of {len(rows)}; answers with a "block would pay" point: {len({p["tag"] for p in bp})}')
    for p in bp:
        L.append(f'    PAY {p["tag"]} {"R" if p["finished"] else "W"} tok {p["at"]} (offset {p["at"] - FORCE_AFTER:+d}) [{p["source"]}] hand '
                 f'{p["predicted_hand_tokens"]} vs block {p["block_cost"]}')
    L += ['', '== annotations (they open nothing)']
    L.append(f'  points after the model\'s own words of intent (within 2 lines): '
             + ', '.join(f'{o} {sum(1 for p in pts if p["output"] == o and p.get("after_intent"))}' for o in ('execute', 'verify')))
    L.append(f'  loop findings: {len(notes)}; during an open algorithm {sum(n["during"] != ["nothing open"] for n in notes)} '
             f'({dict(Counter(k for n in notes for k in n["during"]))})')
    L += ['', '== the gate\'s own counts']
    L += [f'  {k}: {v}' for k, v in sorted(counts.items())]
    return L


if __name__ == '__main__':
    main()
