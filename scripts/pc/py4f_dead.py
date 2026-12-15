"""py4f_dead.py: whether a fork stage's attempt is dead, set by a script from the server log's own strings, never by hand (read rules
addendum A5, rule d as corrected 2026-12-12; modules master plan PY4f). CPU only, no engine.

  python scripts/pc/py4f_dead.py FOLD --arms ARM_REF ARM [--bank BANK --samples 2] [--prev PREV_FOLD] [--write]
  python scripts/pc/py4f_dead.py --complete FOLD... --arms ARM_REF ARM --bank BANK [--samples 2]   (exit 0: complete; DONE's test)

FOLD is one attempt's fork folder (fork-<bank>, -r2, -r3): its llama.log, its server-wall (the launcher's wall clock when it started
the server, py4f_fork.sh), and per arm <arm>.log (the `tir4b exit N` line), <arm>/records.json and <arm>/arm.json. Read: ids, finish,
token counts and wall times of the records, the bank's answer keys (py4d_fork.answer_keys); never a text, a value or a gold.

Every log line holding one of DEAD_STRINGS is a dead line (each one can alter an answer in flight: a context shift and `truncated = 1`
cut what the model wrote, a request over the context is refused, and a failed KV placement purges an idle slot and retries, which was
shown harmless only where no other answer was in flight: the fresh94 evidence in A5's correction). At each dead line, the answers in
flight are found by their wall-clock windows (records' `wall`, start and end, against server-wall + the line's own clock), widened by
SLACK_S on both sides. Then, per arm:
  sticky  an answer that finished `length` or `loop uncaught` (py4d_fork.WRONG_FINISHES), or that filled the pool: at a dead line one
          active slot held more than half the pool's cells (POOL_MAJORITY), and the answer in flight whose final length (prompt + out)
          reaches that slot's count is the one holding them (none reaches it: the longest recorded answer in flight when every answer
          in flight has a record, a filler rewound after the line; no answer at all when one in flight has no record, which may be
          the filler: advisor, 2026-12-15). Fixed wrong / `length` in the read, in every attempt; never rerun.
  hit     every other answer in flight at a dead line, and every answer of the arm with no record (the arm stopped before it ended).
          Rerun in the next attempt (rerun-keys-<arm>.json), and only those.
A line that cannot be placed (no server-wall, a record with no wall) fails closed: every answer of every arm is hit, unless the log
alone shows one answer was in flight at every dead line (exactly one slot processing at each, no other slot launched from the first
dead line to the end of the log, and that slot's last release equal to one record's final length - 1): fresh94's case.
The attempts an arm was to make (PB-43): arm.json's keys or its whole bank; with no arm.json (the arm never started), the attempt
before's rerun keys of the arm (--prev; none: nothing to run, and then no exit line is asked), else the whole bank (--bank, or a
sibling arm's arm.json): an arm that never started is hit whole and runs in full in the next attempt.
The attempt is dead when any arm has a hit answer, or a `tir4b exit` that is not 0 or missing (for an arm that was to run). Per arm,
dead.json counts the answers in flight at each dead line (in_flight_at_dead_lines, those with no record counted at every line) and,
at an exit death or short records, the bound min(live, answers with no record) (in_flight_at_exit_at_most: the fork run writes no
in-flight list, so this is a bound, not a count). dead.json holds the matched lines (number,
clock, class, the slots processing and their counts), the answers each hit, the sticky set with the reason, the hit set, the exits and
the verdict, and per arm `started` (its arm.json exists: the run began) and `begun_no_record` (the keys its run wrote as begun,
<arm>/begun.json, with no record; None with no such file), and `stopped_by` when the runner met SIGTERM in this attempt (its TERM mark,
py4f_fork.sh: a Slurm time limit or a stop; a record of how it ended, not a reason of its own: the hit and sticky sets are as above); --write writes dead.json, rerun-keys-<arm>.json for each arm with a hit answer, and DEAD (one line, the reason) when dead.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.pc import py4d_fork as F   # noqa: E402

# the strings that mark a line as dead (A5 corrected, item 5: the retry pair is classed dead, its harmlessness having been shown only
# where no other answer was in flight)
DEAD_STRINGS = (('context shift', 'context shift'), ('truncated = 1', 'truncated'), ('exceeds the available context size', 'over context'),
                ('failed to find free space in the KV cache', 'kv retry'), ('failed to find a memory slot', 'kv retry'))
# SLACK_S: the window an answer is counted in flight around a line, both sides. Fixed before any data, a fail-closed cost argument: a
# wider window only adds answers to the rerun (hit) set, never takes one out of it; the two clocks it joins (the launcher's `date`
# just before the server starts and the log's clock from the server's start; the runner's done-stamp) differ by well under a second.
SLACK_S = 5.0
POOL_MAJORITY = 0.5   # more than half the pool: at most one slot can hold it, so it names the one answer that filled the pool
LAUNCH = re.compile(r'launch_slot_: id +(\d+) \| task (\d+)')
RELEASE = re.compile(r'release: id +(\d+) \| task (\d+) \| stop processing: n_tokens = (\d+), truncated = (\d+)')
POOL = re.compile(r'n_ctx_slot = (\d+), kv_unified = .true.')
CLOCK = re.compile(r'^(\d+)\.(\d+)\.(\d+)\.(\d+) ')


def clock(line):
    """llama-server's log clock (minutes.seconds.ms.us since its start) in seconds, or None."""
    m = CLOCK.match(line)
    return None if not m else round(int(m[1]) * 60 + int(m[2]) + int(m[3]) / 1e3 + int(m[4]) / 1e6, 6)


def parse_log(path):
    """The dead lines of a llama-server log, each with the slots processing a task at it and each slot's count at its task's end
    (the next release on it, or its last release in the log), the pool size, and the launches by slot after each line."""
    lines = Path(path).read_text(encoding='utf-8', errors='replace').splitlines()
    pool, active, hits = None, {}, []
    releases = []   # (line, slot, n_tokens, truncated)
    launches = []   # (line, slot)
    for i, ln in enumerate(lines, 1):
        m = POOL.search(ln)
        if m and pool is None:
            pool = int(m[1])
        m = LAUNCH.search(ln)
        if m:
            active[int(m[1])] = (int(m[2]), i)
            launches.append((i, int(m[1])))
        cls = next((c for s, c in DEAD_STRINGS if s in ln), None)
        m = RELEASE.search(ln)
        if cls:   # a release line with truncated = 1 is placed with its slot still counted in flight
            hits.append(dict(line=i, clock=clock(ln), cls=cls, slots=sorted(active)))
        if m:
            active.pop(int(m[1]), None)
            releases.append((i, int(m[1]), int(m[3]), int(m[4])))
    for h in hits:
        counts = {}
        for s in h['slots']:
            nxt = next((n for ln_, sl, n, _ in releases if sl == s and ln_ >= h['line']), None)
            last = [n for ln_, sl, n, _ in releases if sl == s]
            counts[str(s)] = nxt if nxt is not None else (last[-1] if last else None)
        h['slot_tokens'] = counts
    return dict(pool=pool, lines=hits, releases=releases, launches=launches)


def _records(d):
    p = Path(d) / 'records.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else []


def _bank_keys(bank, samples):
    rows = [json.loads(ln) for ln in Path(bank).read_text(encoding='utf-8').splitlines() if ln.strip()]
    return F.answer_keys(rows, int(samples or 2))


def _expected(fold, arm, bank=None, samples=2, prev=None):
    """The answer keys the arm was to write in this attempt (PB-43): arm.json's keys (a rerun) or its whole bank; with no arm.json (the
    arm never started: an arm before it died, or the runner stopped), the previous attempt's rerun keys of this arm in a rerun (none:
    nothing was to run, the runner writes an empty record list), else the whole bank (`bank`, or the bank a sibling arm's arm.json
    names). None when nothing says (fail closed: the attempt is dead and the reason says why)."""
    p = Path(fold) / arm / 'arm.json'
    if p.exists():
        plan = json.loads(p.read_text(encoding='utf-8'))
        if 'keys' in plan:
            return list(plan['keys'])
        return _bank_keys(plan['bank'], plan.get('samples') or 2)
    if prev is not None:
        k = Path(prev) / f'rerun-keys-{arm}.json'
        return json.loads(k.read_text(encoding='utf-8')) if k.exists() else []
    if bank is None:
        sib = [json.loads(q.read_text(encoding='utf-8')) for q in sorted(Path(fold).glob('*/arm.json'))]
        sib = [x for x in sib if 'keys' not in x and x.get('bank')]
        if not sib:
            return None
        bank, samples = sib[0]['bank'], sib[0].get('samples') or samples
    return _bank_keys(bank, samples)


def _live(fold, arm):
    p = Path(fold) / arm / 'arm.json'
    return int(json.loads(p.read_text(encoding='utf-8')).get('live') or 0) if p.exists() else None


def _exit(fold, arm):
    p = Path(fold) / f'{arm}.log'
    if not p.exists():
        return None
    got = re.findall(r'^tir4b exit (\d+)', p.read_text(encoding='utf-8', errors='replace'), re.M)
    return int(got[-1]) if got else None


def total(rec):
    """An answer's final length in cells: prompt + out (out = the model's tokens + the tokens put in)."""
    return int(rec.get('prompt_tokens') or 0) + int(rec.get('tokens') or 0) + int(rec.get('injected') or 0)


def judge(fold, arms, bank=None, samples=2, prev=None):
    fold = Path(fold)
    log = parse_log(fold / 'llama.log') if (fold / 'llama.log').exists() else dict(pool=None, lines=[], releases=[], launches=[])
    wall0 = None
    if (fold / 'server-wall').exists():
        try:
            wall0 = float((fold / 'server-wall').read_text(encoding='utf-8').split()[0])
        except (ValueError, IndexError):
            wall0 = None
    recs = {a: {F._key(x): x for x in _records(fold / a)} for a in arms}
    exits = {a: _exit(fold, a) for a in arms}
    expected = {a: _expected(fold, a, bank, samples, prev) for a in arms}
    sticky = {a: {k: 'finished ' + x['finish'] for k, x in recs[a].items() if x.get('finish') in F.WRONG_FINISHES} for a in arms}
    hit = {a: set() for a in arms}
    missing = {a: sorted(set(expected[a] or ()) - set(recs[a])) for a in arms}
    for a in arms:
        hit[a] |= set(missing[a])
    lines = log['lines']
    placed = wall0 is not None and all(x.get('wall') for a in arms for x in recs[a].values())
    how, only = ('wall' if placed else None), None
    if lines and not placed:
        only = _log_only(log, recs)
        how = 'log, one answer in flight' if only else 'unplaced: every answer hit (fail closed)'
    for h in lines:
        n_max = max([v for v in h['slot_tokens'].values() if v is not None] or [0])
        majority = log['pool'] is not None and n_max > POOL_MAJORITY * log['pool']
        if placed:
            t = wall0 + h['clock']
            fly = [(a, k) for a in arms for k, x in recs[a].items()
                   if x['wall']['start'] - SLACK_S <= t <= x['wall']['end'] + SLACK_S]
            fly += [(a, k) for a in arms for k in missing[a]]   # an answer with no record may be in flight at any line
        elif only:
            fly = [only]
        else:
            fly = [(a, k) for a in arms for k in set(recs[a]) | set(missing[a])]
        h['in_flight'] = sorted(f'{a}:{k}' for a, k in fly)
        filler = []
        if majority and (placed or only):
            cand = [(a, k) for a, k in fly if k in recs[a] and total(recs[a][k]) >= n_max]
            no_record = any(k not in recs[a] for a, k in fly)
            if not cand and not no_record:   # every answer in flight recorded, none reaching the count (a filler rewound after the
                # line ends shorter than it stood, PB-42): the longest recorded one, as before
                cand = sorted(((a, k) for a, k in fly if k in recs[a]), key=lambda ak: -total(recs[ak[0]][ak[1]]))[:1]
            # an answer in flight has no record and no recorded one reaches the count (advisor, 2026-12-15): the filler may be the one
            # with no record (its arm stopped before it ended; hit, as every answer with no record), so no recorded answer is named
            # in its place (the longest recorded one was named before: a finished bystander could be fixed wrong)
            filler = cand
            h['pool_filler'] = (sorted(f'{a}:{k}' for a, k in cand) + (['(ambiguous)'] if len(cand) > 1 else [])) if cand else ['(no record)']
        for a, k in filler:
            sticky[a].setdefault(k, f'filled the pool ({h["cls"]} line {h["line"]}, a slot at {n_max} of {log["pool"]} cells)')
        for a, k in fly:
            if k not in sticky[a]:
                hit[a].add(k)
    for a in arms:
        hit[a] -= set(sticky[a])
    why = []
    for a in arms:
        if expected[a] is None:
            why.append(f'{a}: its expected answers are unknown (no arm.json, no bank)')
        if exits[a] is None and expected[a] == [] and not recs[a]:
            pass   # nothing was to run in this attempt (no hit answer of this arm before it): not run, no exit line
        elif exits[a] is None:
            why.append(f'{a}: no tir4b exit line')
        elif exits[a] != 0:
            why.append(f'{a}: tir4b exit {exits[a]}')
        if missing[a]:
            why.append(f'{a}: {len(missing[a])} answers with no record')
        if hit[a]:
            why.append(f'{a}: {len(hit[a])} answers in flight at a dead line')
    def fly_of(a):   # this arm's answers at each dead line: placed in flight by their wall windows, and with no record (counted at
        # every line, fail closed; a never-started arm's whole bank is there, so it is kept apart from the placed count)
        out = []
        for h in lines:
            mine = [x.split(':', 1)[1] for x in h['in_flight'] if x.split(':', 1)[0] == a]
            out.append(dict(placed=sum(k in recs[a] for k in mine), no_record=sum(k not in recs[a] for k in mine)))
        return out

    def at_exit(a):   # an exit death or short records has no line to place it: a bound, min(live, answers with no record)
        if (exits[a] in (0, None) and not missing[a]) or _live(fold, a) is None:
            return None
        return min(_live(fold, a), len(missing[a]))
    term = fold / 'TERM'
    stopped = dict(stopped_by=dict(signal='TERM', at=term.read_text(encoding='utf-8', errors='replace').strip())) if term.exists() else {}
    return dict(folder=str(fold), dead=bool(why), why=why, pool=log['pool'], placed_by=how, slack_s=SLACK_S, **stopped,
                lines=[{k: v for k, v in h.items()} for h in lines],
                arms={a: dict(records=len(recs[a]), expected=None if expected[a] is None else len(expected[a]), exit=exits[a],
                              missing=missing[a], sticky=dict(sorted(sticky[a].items())), hit=sorted(hit[a]),
                              in_flight_at_dead_lines=fly_of(a), in_flight_at_dead_max_placed=max([x['placed'] for x in fly_of(a)] or [0]),
                              in_flight_at_exit_at_most=at_exit(a), live=_live(fold, a), started=(fold / a / 'arm.json').exists(),
                              begun_no_record=_begun_no_record(fold, a, recs[a])) for a in arms})


def _begun_no_record(fold, arm, recs):
    """The keys the arm's run wrote as begun (<arm>/begun.json, py4d_fork.fork_begun) that have no record; None with no such file
    (a run before it, or an arm that never started): read_ban then scores none of them `length` (advisor, 2026-12-15, item 2)."""
    p = Path(fold) / arm / F.BEGUN_FILE
    if not p.exists():
        return None
    return sorted(set(json.loads(p.read_text(encoding='utf-8'))) - set(recs))


def _log_only(log, recs):
    """(arm, key) of the one answer in flight at every dead line, shown from the log alone, or None (see the module's note)."""
    lines = log['lines']
    if not lines or any(len(h['slots']) != 1 for h in lines) or len({h['slots'][0] for h in lines}) != 1:
        return None
    s = lines[0]['slots'][0]
    if any(sl != s for ln, sl in log['launches'] if ln >= lines[0]['line']):
        return None
    rel = [n for ln, sl, n, _ in log['releases'] if sl == s]
    if not rel:
        return None
    got = [(a, k) for a in recs for k, x in recs[a].items() if total(x) - 1 == rel[-1]]
    return got[0] if len(got) == 1 else None


def complete(attempts, arms, bank, samples=2):
    """(ok, why): a fork stage is complete over its attempts (PB-43, DONE's test) when the last attempt is judged and not dead, each
    arm's last run ended with `tir4b exit 0`, and in every arm every answer of the bank has a record over the attempts (the first attempt's records, then each later attempt's records
    of the answers the attempt before named hit, as py4d_fork.load_chain reads them). Reads ids and dead.json only, never a verdict."""
    attempts = [Path(a) for a in attempts]
    want = set(_bank_keys(bank, samples))
    why = []
    deads = []
    for f in attempts:
        p = f / 'dead.json'
        deads.append(json.loads(p.read_text(encoding='utf-8')) if p.exists() else None)
    if deads[-1] is None:
        why.append(f'{attempts[-1].name}: no dead.json (not judged)')
    elif deads[-1].get('dead'):
        why.append(f'{attempts[-1].name}: dead')
    for a in arms:
        got = set()
        for i, f in enumerate(attempts):
            keys = {F._key(x) for x in _records(f / a)}
            if i:
                named = set(((deads[i - 1] or {}).get('arms') or {}).get(a, {}).get('hit') or ())
                keys &= named
                got -= named
            got |= keys
        # each arm's own `tir4b exit 0` (PB-43 a): the last attempt in which the arm ran (answers expected of it) ended with exit 0.
        # Records of an earlier run that died stand under A5 (only its hit answers were rerun); a run that died with no hit answer
        # (every record written, then a non-zero exit) is never followed by one, so it blocks DONE: A5 does not say what follows
        ran = [(f, ((d or {}).get('arms') or {}).get(a) or {}) for f, d in zip(attempts, deads)]
        ran = [(f, x) for f, x in ran if x.get('expected')]
        if ran and ran[-1][1].get('exit') != 0:
            why.append(f"{a}: its last run ({ran[-1][0].name}) ended with tir4b exit {ran[-1][1].get('exit')}")
        if want - got:
            why.append(f'{a}: {len(want - got)} of {len(want)} answers with no record over the attempts')
    return not why, why


def write(fold, res):
    fold = Path(fold)
    (fold / 'dead.json').write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8')
    for a, v in res['arms'].items():
        p = fold / f'rerun-keys-{a}.json'
        if v['hit']:
            p.write_text(json.dumps(v['hit']) + '\n', encoding='utf-8')
        elif p.exists():
            p.unlink()
    if res['dead']:
        (fold / 'DEAD').write_text('dead (py4f_dead.py, dead.json): ' + '; '.join(res['why']) + '\n', encoding='utf-8')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('fold', nargs='?')
    p.add_argument('--arms', nargs='+', required=True)
    p.add_argument('--bank', help="the stage's bank: an arm that never started (no arm.json) is expected whole (PB-43)")
    p.add_argument('--samples', type=int, default=2)
    p.add_argument('--prev', help='the attempt before (a rerun): an arm that never started is expected its rerun keys from there')
    p.add_argument('--write', action='store_true')
    p.add_argument('--complete', nargs='+', metavar='ATTEMPT',
                   help="the stage's attempt folders in order: exit 0 when complete over them (DONE's test), 1 otherwise")
    a = p.parse_args(argv)
    if a.complete:
        if not a.bank:
            p.error('--complete needs --bank')
        ok, why = complete(a.complete, a.arms, a.bank, a.samples)
        print(json.dumps(dict(complete=ok, why=why)))
        sys.exit(0 if ok else 1)
    if not a.fold:
        p.error('a fold, or --complete')
    res = judge(a.fold, a.arms, a.bank, a.samples, a.prev)
    if a.write:
        write(a.fold, res)
    print(json.dumps(dict(dead=res['dead'], why=res['why'], placed_by=res['placed_by'], lines=len(res['lines']),
                          arms={k: dict(sticky=len(v['sticky']), hit=len(v['hit']), exit=v['exit']) for k, v in res['arms'].items()})))
    return res


if __name__ == '__main__':
    main()
