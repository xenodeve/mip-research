"""ban_trace_watch.py (PB-46 (i), the LANTA reproduction job ban-trace-repro.sbatch): watches the ban traces of a running fork arm
(py4d_fork.BanTrace's ban-trace.jsonl) and stops the job by its own lead path when the slow mode has been held long enough to read
its slope. Counts and times only.

The rule, fixed before any trace was read:
  - an answer is SLOW when the median of its last WINDOW asks' wall time (dt_ms, start to start: the token time this answer saw) is
    at least SLOW_MS. SLOW_MS = 100 ms: about 4x the top of the normal LANTA token time (18-26 ms a token, job 6810313's -r2) and
    under the slow answer's lowest (154 ms at 32k cells, job 6810310). WINDOW = 200 asks: 4-5 s of normal decode, about 30-45 s in the
    slow mode, so one request's start (a prompt eval, a reply ending) does not move the median.
  - once an answer has been SLOW for HOLD_S seconds of its own trace time (the lines' `t`), the watcher writes <stop file> and sends
    SIGTERM to the batch shell (the same forward as the lead TERM: the runner judges the attempt, TERM, DEAD, dead.json). HOLD_S =
    900 s: at 154-231 ms a token that is about 4,000-5,800 more asks of the slow answer, so its reply grows some 4-6k tokens and the
    6.9 ms per 1k slope of 6810310 shows as about 30-40 ms, against a token time of 150-230 ms.
A co-flying answer dragged by the slow one (about 7x, PB-46 (i)) may meet the rule too; the trace then says which answer's service
time (whole_ms) grew and which only waited (dt_ms - whole_ms). argv: --traces GLOB --stop FILE --pid PID [--every S]"""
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
WINDOW = 200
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
    """The trace time `t` at which the answer's rolling median (last `window` asks) last became >= slow_ms and stayed so to the end,
    or None if it is not slow at its last ask."""
    w, since = deque(maxlen=window), None
    for t, dt in series:
        w.append(dt)
        if len(w) == window and statistics.median(w) >= slow_ms:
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
        rows.append(dict(file=os.path.basename(os.path.dirname(p)), key=k, asks=len(s), median_last=round(statistics.median(tail), 1),
                         slow_since=since, held_s=round(held, 1)))
        stop = stop or held >= hold_s
    return stop, rows


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--traces', required=True, help='a glob of ban-trace.jsonl files')
    p.add_argument('--stop', required=True)
    p.add_argument('--pid', type=int, required=True)
    p.add_argument('--every', type=float, default=15.0)
    a = p.parse_args(argv)
    while True:
        try:
            os.kill(a.pid, 0)
        except OSError:
            return 0
        stop, rows = verdict(read_lines(glob.glob(a.traces)))
        slow = [r for r in rows if r['slow_since'] is not None]
        print(f'{time.strftime("%H:%M:%S")} answers {len(rows)} slow {len(slow)} '
              + ' '.join(f"{r['key']}:{r['median_last']}ms/{r['held_s']}s" for r in slow), flush=True)
        if stop:
            with open(a.stop, 'w', encoding='utf-8') as f:
                json.dump(dict(rule=dict(slow_ms=SLOW_MS, window=WINDOW, hold_s=HOLD_S), slow=slow, at=time.time()), f)
            os.kill(a.pid, signal.SIGTERM)
            return 0
        time.sleep(a.every)


if __name__ == '__main__':
    sys.exit(main())
