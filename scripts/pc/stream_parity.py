"""stream_parity.py: replay parity of the stream detectors (tools/igc/stream_detect.py) with the driver's loop checks. CPU only.

Every stored answer of results/token-channel (dev1, dev2, miss1; arms a and b; 4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer; development
rows) is fed token by token to a Stream, as the channel's service is fed: software's text (the spans) as context, the model's tokens
as new. At every position where a stream detector is evaluated, the driver's own function is evaluated on the same window:
1. early_cycle: at every line end the model wrote in the thinking, tir4b.early_cycle(thinking since the floor) against EarlyCycle;
2. the repeat check: at every RepeatCycle evaluation (a line end, every 16 tokens), external_score.repeating(window, guard_progress),
   the driver's whole `looping`, against RepeatCycle or LineBack (LineBack's count only where repeating reads line_back: a line end,
   or a window of a multiple of 4,096 tokens).
Then against what the driver did: for each close the records name (a loop close, an answer close), the first position a stream
detector found the loop in that window, and for a close made by --early-cycle (the answer's early_cycles), that it is the line end
just before the close (the driver drops what follows that line end and closes there).

python scripts/pc/stream_parity.py [--runs DIR ...] [--out results/token-channel/stream-parity.txt]
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc import tir4b  # noqa: E402
from tools.igc.external_score import repeating  # noqa: E402
from tools.igc.stream_detect import EarlyCycle, LineBack, RepeatCycle, Stream  # noqa: E402

RUNS = [ROOT / 'results' / 'token-channel' / d / a for d in ('dev1', 'dev2', 'miss1') for a in ('a', 'b')]
LINES = (198, 271)


def replay(x, rec, arm):
    out, spans = x['out_ids'], x.get('spans') or []
    inside = set()
    for s, e, _ in spans:
        inside.update(range(s, e))
    think_close = arm['think_close']
    early = EarlyCycle()
    rep = RepeatCycle(progress=bool(arm.get('guard_progress')))
    back = LineBack()
    st = Stream(LINES, think_close, [early, rep, back])
    c = Counter()
    diffs = []
    first = {}   # (window floor, detector) -> first position found
    for i, t in enumerate(out):
        new = i not in inside
        will_early = new and st.phase == 'think' and t in LINES and i >= st.floor
        floor, phase = st.floor, st.phase
        # feed through the detectors directly (no latch) to read every evaluation
        st.tokens.append(t)
        if t == think_close:
            st.phase, st.floor = 'answer', i + 1
            st._reset()
            continue
        if phase == 'think' and i < floor:
            continue
        st.new_count += new
        f_early = early.feed(st, i, new) if phase == 'think' else None
        rep_eval = new and (t in LINES or st.new_count % rep.every == 0)
        f_rep = rep.feed(st, i, new)
        f_back = back.feed(st, i, new)
        for name, f in (('early_cycle', f_early), ('repeat_cycle', f_rep), ('line_back', f_back)):
            if f is not None and (floor, name) not in first:
                first[(floor, name)] = i
        if will_early:
            drv = tir4b.early_cycle(out[floor:i + 1])
            c['early_cycle evaluated'] += 1
            c['early_cycle found'] += drv
            if drv != (f_early is not None):
                c['early_cycle differ'] += 1
                diffs.append(f"{x['id']}#{x['sample']} at {i}: early_cycle driver {drv} stream {f_early is not None}")
        if rep_eval:
            window = out[floor:i + 1]
            drv = repeating(window, progress=bool(arm.get('guard_progress')))
            reads_back = t in LINES or len(window) % 4096 == 0
            mine = f_rep is not None or (reads_back and back.seen and max(back.seen.values()) >= back.rounds)
            c[f'repeat evaluated ({phase})'] += 1
            c[f'repeat found ({phase})'] += drv
            if drv != bool(mine):
                c['repeat differ'] += 1
                diffs.append(f"{x['id']}#{x['sample']} at {i} ({phase}): repeating driver {drv} stream {bool(mine)}")
    # what the driver did
    acts = []
    for e in rec['events']:
        if e['kind'] in ('loop close', 'answer close'):
            acts.append((e['kind'], e['at'], e.get('cut_tokens', 0)))
    return c, diffs, first, acts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--runs', nargs='*', default=[str(p) for p in RUNS])
    ap.add_argument('--out', default=str(ROOT / 'results' / 'token-channel' / 'stream-parity.txt'))
    a = ap.parse_args()
    total, alld, closes = Counter(), [], Counter()
    lines = []
    for run in map(Path, a.runs):
        arm = json.loads((run / 'arm.json').read_text(encoding='utf-8'))
        recs = json.loads((run / 'records.json').read_text(encoding='utf-8'))
        xs = [json.loads(s) for s in (run / 'ids.jsonl').read_text(encoding='utf-8').splitlines() if s.strip()]
        for rec, x in zip(recs, xs):
            assert (rec['id'], rec['sample']) == (x['id'], x['sample'])
            if any(e['kind'] == 'loop nudge' for e in rec['events']):
                total['answers with a nudge (not replayed)'] += 1
                continue
            c, d, first, acts = replay(x, rec, arm)
            total.update(c)
            total['answers'] += 1
            total['tokens'] += len(x['out_ids'])
            alld += d
            tc = arm['think_close']
            for kind, at, cut in acts:
                if kind == 'loop close':
                    found = {n: p for (fl, n), p in first.items() if fl == 0 and p < at}
                    by_early = rec.get('early_cycles', 0) > 0
                    if by_early:
                        ok = found.get('early_cycle') == at - 1
                        closes['loop close by --early-cycle'] += 1
                        closes['  stream early_cycle first at the line end before it'] += ok
                        if not ok:
                            lines.append(f"  EARLY CLOSE NOT MATCHED {rec['id']}#{rec['sample']} close at {at} stream {found}")
                    else:
                        closes['loop close by another check'] += 1
                        if found:
                            lead = at - min(found.values())
                            closes['  stream found it first, tokens before the close (sum)'] += lead
                            closes['  stream found it (answers)'] += 1
                            lines.append(f"  {run.parent.name}/{run.name} {rec['id']}#{rec['sample']} loop close at {at}: stream first "
                                         f"{min(found, key=found.get)} at {min(found.values())} ({lead} tokens before); shape "
                                         f"{rec.get('shape_loops', 0)} cover {rec.get('cover_loops', 0)}")
                        else:
                            lines.append(f"  {run.parent.name}/{run.name} {rec['id']}#{rec['sample']} loop close at {at}: no stream "
                                         f"finding (shape {rec.get('shape_loops', 0)}, cover {rec.get('cover_loops', 0)})")
                else:
                    ans_floor = max((j + 1 for j in range(at) if x['out_ids'][j] == tc), default=None)
                    found = {n: p for (fl, n), p in first.items() if fl == ans_floor and p < at}
                    closes['answer close'] += 1
                    if cut:
                        closes['  answer close that cut its loop out (the stored text no longer holds it)'] += 1
                    if found:
                        closes['  answer close: stream found it first'] += 1
                        closes['  answer close: tokens before (sum)'] += at - min(found.values())
                    lines.append(f"  {run.parent.name}/{run.name} {rec['id']}#{rec['sample']} answer close at {at} (cut {cut}): stream "
                                 f"{min(found, key=found.get) + ' at ' + str(min(found.values())) if found else 'none'}")
    head = ['stream parity: tools/igc/stream_detect.py against the driver\'s loop checks, on the stored answers of results/token-channel',
            '(4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer; dev1, dev2, miss1, arms a and b; development rows)',
            f"answers {total['answers']}, tokens {total['tokens']}; skipped (a nudge) {total['answers with a nudge (not replayed)']}",
            f"early_cycle: evaluated {total['early_cycle evaluated']} line ends, driver found {total['early_cycle found']}, "
            f"differ {total['early_cycle differ']}",
            f"repeat check (repeating = exact cycle | counting | line_back): evaluated {total['repeat evaluated (think)']} in the thinking "
            f"and {total['repeat evaluated (answer)']} in the answer, driver found {total['repeat found (think)']} + "
            f"{total['repeat found (answer)']}, differ {total['repeat differ']}",
            'PASS: 0 differences' if not total['early_cycle differ'] and not total['repeat differ'] else 'DIFFERENCES (listed)',
            'what the driver did, and where the stream found it:'] + [f'  {k}: {v}' for k, v in closes.items()]
    body = head + lines + alld[:60]
    Path(a.out).write_text('\n'.join(body) + '\n', encoding='utf-8')
    print('\n'.join(head))


if __name__ == '__main__':
    main()
