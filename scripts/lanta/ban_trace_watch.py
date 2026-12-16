"""ban_trace_watch.py (PB-46 (i), the LANTA reproduction job ban-trace-repro.sbatch): watches the ban traces of a running fork arm
(py4d_fork.BanTrace's ban-trace.jsonl) and stops the job by its own lead path when the slow mode has been held long enough to read
its slope. Counts and times only.

The rule (the first rule, a median, was fixed before any trace was read; it never fired on the slow mode it was written for and was
replaced on 2026-12-16 after LANTA job 6810794, PB-46 (i)):
  - an answer is SLOW when the MEAN of its last WINDOW asks' wall time (dt_ms, start to start: the token time this answer saw) is at
    least SLOW_MS. The mean, not the median: in 6810794 the slow answers' steps were bimodal (about 24 ms when the ban took no candidate
    walk, 65-640 ms on the asks where it did (31.5 % of one answer's, 10.8 % of the other's), and the co-flyer waiting for those; 65 %
    of the asks of each were under 50 ms), so the median of the last 200 stayed at
    18-24 ms while the token time rose to about 200 ms; the mean over a window is the wall time per reply token, which is what binds.
    SLOW_MS = 100 ms: about 4x the top of the normal LANTA token time (18-26 ms a token, job 6810313's -r2) and over 2x the highest
    per-request mean of a normal LANTA round in the server's own print_timing (44.2 ms, job 6810311's room, requests of 512 tokens or
    more), under the slow mode's 154-231 ms (job 6810310) and 181-225 ms (job 6810794). WINDOW = 1024 asks: drive_http's n_predict, one
    request, so the window's mean is the figure the server's print_timing reports for that request and can be checked against it; a
    normal answer's cold first walks after a rebuild (365-849 ms, a few per request) move it by a few ms.
  - once an answer has been SLOW for HOLD_S seconds of its own trace time (the lines' `t`), the watcher writes <stop file> and sends
    SIGTERM to the batch shell (the same forward as the lead TERM: the runner judges the attempt, TERM, DEAD, dead.json). HOLD_S =
    900 s: at 154-231 ms a token that is about 4,000-5,800 more asks of the slow answer, so its reply grows some 4-6k tokens and the
    slope shows.
A co-flying answer dragged by the slow one may meet the rule too (in 6810794 both did); the trace then says which answer's service
time (whole_ms) grew and which only waited (dt_ms - whole_ms). `--check` prints the verdict over traces already written and signals
nothing (for the rounds read after the fact). argv: --traces GLOB (--stop FILE --pid PID [--every S] | --check)"""
import argparse
import glob
import json
import os
import signal
import statistics
import sys
import time
from collections import defaultdict, deque

SLOW_MS = 100.0
WINDOW = 1024
HOLD_S = 900.0


def read_lines(paths):
    """{(path, key): [(t, dt_ms), ...]} of the asks with a dt (the first ask of an answer has none); a torn last line is skipped."""
    out = defaultdict(list)
    for p in paths:
        try:
            with open(p, encoding='utf-8') as f:
                for ln in f:
                    try:
                        x = json.loads(ln)
                    except ValueError:
                        continue
                    if x.get('dt_ms') is not None:
                        out[(p, x['k'])].append((x['t'], x['dt_ms']))
        except OSError:
            continue
    return out


def slow_since(series, slow_ms=SLOW_MS, window=WINDOW):
    """The trace time `t` at which the answer's rolling mean (last `window` asks) last became >= slow_ms and stayed so to the end,
    or None if it is not slow at its last ask."""
    w, tot, since = deque(), 0.0, None
    for t, dt in series:
        w.append(dt)
        tot += dt
        if len(w) > window:
            tot -= w.popleft()
        if len(w) == window and tot / window >= slow_ms:
            since = t if since is None else since
        else:
            since = None
    return since


def verdict(lines, slow_ms=SLOW_MS, window=WINDOW, hold_s=HOLD_S):
    """(stop, rows): rows per answer (its asks, median of the last window, slow since, held s); stop True when one held hold_s."""
    rows, stop = [], False
    for (p, k), s in sorted(lines.items()):
        since = slow_since(s, slow_ms, window)
        held = (s[-1][0] - since) if since is not None else 0.0
        tail = [dt for _, dt in s[-window:]]
        rows.append(dict(file=os.path.basename(os.path.dirname(p)), key=k, asks=len(s), mean_last=round(sum(tail) / len(tail), 1),
                         median_last=round(statistics.median(tail), 1),
                         slow_since=since, held_s=round(held, 1)))
        stop = stop or held >= hold_s
    return stop, rows


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--traces', required=True, help='a glob of ban-trace.jsonl files')
    p.add_argument('--stop')
    p.add_argument('--pid', type=int)
    p.add_argument('--every', type=float, default=15.0)
    p.add_argument('--check', action='store_true', help='print the verdict over the traces as they are and exit (0 no stop, 1 stop)')
    a = p.parse_args(argv)
    if a.check:
        stop, rows = verdict(read_lines(sorted(glob.glob(a.traces))))
        for r in rows:
            print(f"{r['file']} {r['key']} asks {r['asks']} mean_last {r['mean_last']} median_last {r['median_last']} "
                  f"held_s {r['held_s']}", flush=True)
        print(f"rule mean of {WINDOW} >= {SLOW_MS} ms held {HOLD_S} s: {'STOP' if stop else 'no stop'}", flush=True)
        return 1 if stop else 0
    if a.stop is None or a.pid is None:
        p.error('--stop and --pid are needed unless --check')
    while True:
        try:
            os.kill(a.pid, 0)
        except OSError:
            return 0
        stop, rows = verdict(read_lines(glob.glob(a.traces)))
        slow = [r for r in rows if r['slow_since'] is not None]
        print(f'{time.strftime("%H:%M:%S")} answers {len(rows)} slow {len(slow)} '
              + ' '.join(f"{r['key']}:{r['mean_last']}ms/{r['held_s']}s" for r in slow), flush=True)
        if stop:
            with open(a.stop, 'w', encoding='utf-8') as f:
                json.dump(dict(rule=dict(stat='mean', slow_ms=SLOW_MS, window=WINDOW, hold_s=HOLD_S), slow=slow, at=time.time()), f)
            os.kill(a.pid, signal.SIGTERM)
            return 0
        time.sleep(a.every)


if __name__ == '__main__':
    sys.exit(main())
