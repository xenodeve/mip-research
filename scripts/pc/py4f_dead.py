"""py4f_dead.py: whether a fork stage's attempt is dead, set by a script from the server log's own strings, never by hand (read rules
addendum A5, rule d as corrected 2026-12-12; modules master plan PY4f). CPU only, no engine.

  python scripts/pc/py4f_dead.py FOLD --arms ARM_REF ARM [--write]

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
          reaches that slot's count is the one holding them. Fixed wrong / `length` in the read, in every attempt; never rerun.
  hit     every other answer in flight at a dead line, and every answer of the arm with no record (the arm stopped before it ended).
          Rerun in the next attempt (rerun-keys-<arm>.json), and only those.
A line that cannot be placed (no server-wall, a record with no wall) fails closed: every answer of every arm is hit, unless the log
alone shows one answer was in flight at every dead line (exactly one slot processing at each, no other slot launched from the first
dead line to the end of the log, and that slot's last release equal to one record's final length - 1): fresh94's case.
The attempt is dead when any arm has a hit answer, or a `tir4b exit` that is not 0 or missing. dead.json holds the matched lines (number,
clock, class, the slots processing and their counts), the answers each hit, the sticky set with the reason, the hit set, the exits and
the verdict; --write writes dead.json, rerun-keys-<arm>.json for each arm with a hit answer, and DEAD (one line, the reason) when dead.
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


def _expected(fold, arm):
    """The answer keys the arm was to write in this attempt: arm.json's keys (a rerun), else every answer of its bank."""
    p = Path(fold) / arm / 'arm.json'
    if not p.exists():
        return None
    plan = json.loads(p.read_text(encoding='utf-8'))
    if 'keys' in plan:
        return list(plan['keys'])
    rows = [json.loads(ln) for ln in Path(plan['bank']).read_text(encoding='utf-8').splitlines() if ln.strip()]
    return F.answer_keys(rows, int(plan.get('samples') or 2))


def _exit(fold, arm):
    p = Path(fold) / f'{arm}.log'
    if not p.exists():
        return None
    got = re.findall(r'^tir4b exit (\d+)', p.read_text(encoding='utf-8', errors='replace'), re.M)
    return int(got[-1]) if got else None


def total(rec):
    """An answer's final length in cells: prompt + out (out = the model's tokens + the tokens put in)."""
    return int(rec.get('prompt_tokens') or 0) + int(rec.get('tokens') or 0) + int(rec.get('injected') or 0)


def judge(fold, arms):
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
    expected = {a: _expected(fold, a) for a in arms}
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
            if not cand:
                cand = sorted(((a, k) for a, k in fly if k in recs[a]), key=lambda ak: -total(recs[ak[0]][ak[1]]))[:1]
            filler = cand
            h['pool_filler'] = sorted(f'{a}:{k}' for a, k in cand) + (['(ambiguous)'] if len(cand) > 1 else [])
        for a, k in filler:
            sticky[a].setdefault(k, f'filled the pool ({h["cls"]} line {h["line"]}, a slot at {n_max} of {log["pool"]} cells)')
        for a, k in fly:
            if k not in sticky[a]:
                hit[a].add(k)
    for a in arms:
        hit[a] -= set(sticky[a])
    why = []
    for a in arms:
        if exits[a] is None:
            why.append(f'{a}: no tir4b exit line')
        elif exits[a] != 0:
            why.append(f'{a}: tir4b exit {exits[a]}')
        if missing[a]:
            why.append(f'{a}: {len(missing[a])} answers with no record')
        if hit[a]:
            why.append(f'{a}: {len(hit[a])} answers in flight at a dead line')
    return dict(folder=str(fold), dead=bool(why), why=why, pool=log['pool'], placed_by=how, slack_s=SLACK_S,
                lines=[{k: v for k, v in h.items()} for h in lines],
                arms={a: dict(records=len(recs[a]), expected=None if expected[a] is None else len(expected[a]), exit=exits[a],
                              missing=missing[a], sticky=dict(sorted(sticky[a].items())), hit=sorted(hit[a])) for a in arms})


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
    p.add_argument('fold')
    p.add_argument('--arms', nargs='+', required=True)
    p.add_argument('--write', action='store_true')
    a = p.parse_args(argv)
    res = judge(a.fold, a.arms)
    if a.write:
        write(a.fold, res)
    print(json.dumps(dict(dead=res['dead'], why=res['why'], placed_by=res['placed_by'], lines=len(res['lines']),
                          arms={k: dict(sticky=len(v['sticky']), hit=len(v['hit']), exit=v['exit']) for k, v in res['arms'].items()})))
    return res


if __name__ == '__main__':
    main()
