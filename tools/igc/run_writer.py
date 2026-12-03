"""run_writer.py: a tir4b run's outputs written as it goes (2026-11-26).

The case that made it: a Colab stage cut by the session's limit with 7 of 8 answers finished lost its report.json and signals.jsonl
(written only at the run's end), and the 8th answer, at about 70,000 tokens, left no text at all
(results/token-channel/session2-l4-2026-11-25.txt). Now, while a run goes on, its out folder holds:

  records.json, ids.jsonl     the finished answers, as before (rewritten as answers end), now written atomically
  report.partial.json         the report of the finished answers, the same body as report.json plus `partial`, `in_flight`,
                              `waiting` and, when the run was cut, `cut` (why)
  signals.partial.jsonl       the engine's signals of every answer so far, finished or not (each line with `finished`)
  inflight.jsonl              each unfinished answer: its tokens so far and its text so far

The partial files have names of their own because report.json's existence means "the run ended" to tools/igc/answer_check.py,
scripts/a100/watch9.sh and scripts/colab/run_sandbox_available.sh. A run that ends removes them, so a finished run's folder holds
the same files, with the same bytes, as before. A run that is drained (exit 3) or cut keeps them.

Every write goes to a temporary file in the same folder and is renamed over the target (os.replace), so a reader or a pack never
sees half a file. The text is written in text mode with the platform's newline, as tir4b's write_text and open(..., 'w') wrote it,
so the bytes are the same as before.
"""
import itertools
import os
import signal
import sys
import threading
import time
import traceback
from pathlib import Path

# The in-flight snapshot's period, in seconds. Source: the session driver polls every POLL_S = 120 s (scripts/colab/session_driver.py),
# so two snapshots fall in each poll and a pull sees a state at most one minute old; a snapshot costs one decode of each unfinished
# answer (about 70k tokens at worst on record) and the finished answers' report, a fraction of a second against a minute.
SNAPSHOT_S = 60

PARTIAL_REPORT = 'report.partial.json'
PARTIAL_SIGNALS = 'signals.partial.jsonl'
INFLIGHT = 'inflight.jsonl'
PARTIAL_FILES = (PARTIAL_REPORT, PARTIAL_SIGNALS, INFLIGHT)

_serial = itertools.count()

# On Windows a rename over a file that another process holds open fails (WinError 5), and so does removing it (WinError 32); the old
# direct write did not (Python opens files shared for reading and writing). Seen on the PC, 2026-11-26, with a watcher copying the
# partial files during a run. REPLACE_TRIES x REPLACE_PAUSE_S = 1 s: a reader's copy of a run file (a few MB at most) takes well under
# that; past it the file is written in place, as tir4b wrote it before (never worse than the old behaviour). Linux (the VMs) renames
# over an open file, so there the first try holds.
REPLACE_TRIES = 20
REPLACE_PAUSE_S = 0.05


def write_atomic(path, text, pause=REPLACE_PAUSE_S):
    """Write `text` to `path` through a temporary file in the same folder and a rename; the same bytes as Path.write_text(text,
    encoding='utf-8'). A rename refused REPLACE_TRIES times (a reader holds the file, Windows) falls back to writing the file in
    place. On any other error the old file stays and the temporary file is removed."""
    path = Path(path)
    tmp = path.with_name(f'.{path.name}.{os.getpid()}.{threading.get_ident()}.{next(_serial)}.tmp')
    try:
        with open(tmp, 'w', encoding='utf-8') as f:
            f.write(text)
        for k in range(REPLACE_TRIES):
            try:
                os.replace(tmp, path)
                return
            except PermissionError:
                if k < REPLACE_TRIES - 1:
                    time.sleep(pause)
        with open(path, 'w', encoding='utf-8') as f:   # the fallback: in place, as before progressive writing
            f.write(text)
        tmp.unlink()
    except BaseException:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise


def clear_partials(out, pause=REPLACE_PAUSE_S):
    """Remove the partial files of a run that ended (its folder then holds what it held before progressive writing). A file a reader
    holds (Windows) is tried again for REPLACE_TRIES x pause, then left with a note on stderr; never an error. Returns the files left."""
    left = []
    for name in PARTIAL_FILES:
        p = Path(out) / name
        for k in range(REPLACE_TRIES):
            try:
                p.unlink()
                break
            except FileNotFoundError:
                break
            except PermissionError:
                if k == REPLACE_TRIES - 1:
                    left.append(name)
                    print(f'run_writer: {p} is held by another process and was left (the run ended; report.json is final)',
                          file=sys.stderr, flush=True)
                else:
                    time.sleep(pause)
    return left


def inflight_rows(rollouts, live_tail=None):
    """(rows, waiting): one row per unfinished answer that has tokens (id, sample, tokens, text, seconds, from_service), and the count
    of unfinished answers with none yet. live_tail(rollout) -> (base, new) or None: the tokens the engine's shim streamed for the
    answer's request in flight (the token channel); used when it is ahead of the ids the driver has taken, since one request can run
    for tens of thousands of tokens (a line of repeating digits has no stop word)."""
    rows, waiting = [], 0
    now = time.monotonic()
    for r in rollouts:
        if r.finish:
            continue
        ids = list(r.out)
        from_service = False
        if live_tail is not None:
            try:
                tail = live_tail(r)
            except Exception:  # noqa: BLE001 - a snapshot never stops the run
                tail = None
            if tail:
                base, new = tail
                if base + len(new) > len(ids):
                    ids, from_service = ids[:base] + list(new), True
        if not ids:
            waiting += 1
            continue
        rows.append(dict(id=r.row['id'], sample=r.sample, tokens=len(ids), seconds=round(now - getattr(r, 'started', now), 1),
                         from_service=from_service, text=r.tok.decode(ids)))
    return rows, waiting


class Snapshotter:
    """Calls fn() every `period` seconds on a daemon thread until stop(); an exception is printed and the next period comes."""

    def __init__(self, fn, period=None):
        self.fn, self.period = fn, SNAPSHOT_S if period is None else period   # read at the call: a test may set SNAPSHOT_S
        self.ev = threading.Event()
        self.thread = threading.Thread(target=self._loop, daemon=True)

    def _loop(self):
        while not self.ev.wait(self.period):
            try:
                self.fn()
            except Exception:  # noqa: BLE001 - a snapshot never stops the run
                print('run_writer: a snapshot raised; the run goes on', file=sys.stderr, flush=True)
                traceback.print_exc()

    def start(self):
        self.thread.start()
        return self

    def stop(self):
        self.ev.set()
        if self.thread.is_alive() and threading.current_thread() is not self.thread:
            self.thread.join(timeout=self.period + 5)


def install_cut_handler(flush, exit=os._exit):
    """On SIGTERM (a stage cut by its budget or the session's limit, scripts/colab/vm_stages.py): flush('cut by signal N') writes
    what the run has, then the process exits 128 + N at once (the answers in flight are not waited for). Installed only on the main
    thread (Python's rule for signal handlers); returns the handler, or None when not installed."""
    if threading.current_thread() is not threading.main_thread():
        return None

    def handler(signum, frame):
        try:
            flush(f'cut by signal {int(signum)}')
            print(f'CUT: signal {int(signum)}; what the run had is written (report.partial.json, inflight.jsonl)', flush=True)
        except BaseException:  # noqa: BLE001 - the exit comes all the same
            traceback.print_exc()
        exit(128 + int(signum))
    signal.signal(signal.SIGTERM, handler)
    return handler
