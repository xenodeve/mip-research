"""fork_hours_refit.py: fresh-1211's fork-stage hours on LANTA refitted on every LANTA fork arm run so far (2026-12-16), with the
slow post-</think> mode of job 6810310 as its own term. fork_hours.py (2026-12-15, two jobs) is kept as it was; this file supersedes
its `high_with_one_runaway`, whose runaway term (the pool filled at the smoke's kept rate, then stall_kill) the 6810310 log refutes.

  python scripts/lanta/fork_hours_refit.py FRESH_DIR SLOW_ATTEMPT RUN... [--live 4] [--wall-s 86400] [--out FILE]

FRESH_DIR     fresh-1211's banks (bank-room.jsonl, bank-right.jsonl): line counts and prefix_tokens only
SLOW_ATTEMPT  the attempt folder whose answer was in flight at the stop (to2's fork-bank-room-r2): its llama.log, server-wall, TERM
RUN...        the PC copies of LANTA run folders (fork-<bank>[-ta][-rN]/<arm>/records.json, <arm>.log)

Read: numbers only (records' seconds, continuation_tokens, fork_prefix_tokens, events' kinds; the arm logs' REPORT seconds; the server
log's slot, task, timing and n_tokens lines; the bank's prefix_tokens). Never a text, a value or a gold.

The terms (each in the output):
  * normal answers: every LANTA record of an arm NOT slowed by a slow answer (an arm is `dragged` when its median seconds per kept
    token is over twice the pooled median), split reference / ban arm and reached (a `code ban` event) / not; arm wall = answers'
    seconds summed / live + the longest (fork_hours.py's model, checked again here on every arm with a REPORT);
  * the slow mode: the in-flight answer's per-token time against its length, from its own server requests run alone (no other slot
    generating), a least-squares line; its elapsed at the stop is a lower bound (TERM time less its first request's launch); then the
    tokens it reaches by the wall at that line, and whether that fills the pool (-c 262144): if not, stall_kill (pool-full only)
    never fires and the attempt ends in a TIMEOUT;
  * drag: the 9 finished answers of the dragged arm against the same keys' fastest LANTA run, seconds over seconds.
NOT an upper bound below the TIMEOUT: one slow answer in about fifty LANTA ban-arm answers is the whole evidence for the slow mode.
"""
import argparse
import datetime as dt
import json
import re
import statistics as S
from pathlib import Path

POOL = 262144   # -c 262144, the locked config (py4f_fork.sh FK_CTX)
LEAD_S = 300    # --signal=B:TERM@300 (smoke-fork.sbatch): the runner judges 300 s before the wall


def load_jsonl(p):
    return [json.loads(ln) for ln in Path(p).read_text(encoding='utf-8').splitlines() if ln.strip()]


def recs(d):
    p = Path(d) / 'records.json'
    if not p.exists():
        return []
    out = []
    for x in json.loads(p.read_text(encoding='utf-8')):
        out.append(dict(key=f"{x.get('orig_key') or x['id']}", sec=float(x.get('seconds') or 0), cont=int(x.get('continuation_tokens') or 0),
                        prefix=int(x.get('fork_prefix_tokens') or 0),
                        reached=any(isinstance(e, dict) and e.get('kind') == 'code ban' for e in x.get('events') or [])))
    return out


def report_seconds(log):
    p = Path(log)
    if not p.exists():
        return None
    m = re.findall(r'^REPORT (\{.*\})$', p.read_text(encoding='utf-8', errors='replace'), re.M)
    return float(json.loads(m[-1])['seconds']) if m else None


def log_s(s):
    m, sec, ms, us = s.split('.')
    return int(m) * 60 + int(sec) + int(ms) / 1e3 + int(us) / 1e6


def requests(log):
    """Each finished request of a llama.log: slot, task, launch and release (log seconds), generated tokens, ms per token, n_tokens at
    release, and how many other slots generated over it."""
    open_, out = {}, []
    for ln in Path(log).read_text(encoding='utf-8', errors='replace').splitlines():
        m = re.match(r'(\d+\.\d+\.\d+\.\d+) I slot +(\w+): id +(\d+) \| task (-?\d+) \| (.*)', ln)
        if not m:
            continue
        ts, kind, slot, task, rest = log_s(m[1]), m[2], int(m[3]), int(m[4]), m[5]
        if kind == 'launch_slot_':
            open_[task] = dict(slot=slot, t0=ts)
        elif kind == 'print_timing' and task in open_:
            mm = re.search(r'^ +eval time = +([\d.]+) ms / +(\d+) tokens', rest)
            if mm:
                open_[task].update(ev_ms=float(mm[1]), ev_n=int(mm[2]))
        elif kind == 'release' and task in open_:
            r = open_.pop(task)
            r.update(t1=ts, n_end=int(re.search(r'n_tokens = (\d+)', rest)[1]))
            out.append(r)
    for r in out:
        r['others'] = len({x['slot'] for x in out if x is not r and x.get('ev_n', 0) > 1 and x['t0'] < r['t1'] and x['t1'] > r['t0']})
    return out, open_


def last_stamp(log):
    got = None
    for ln in Path(log).read_text(encoding='utf-8', errors='replace').splitlines():
        m = re.match(r'(\d+\.\d+\.\d+\.\d+) ', ln)
        if m:
            got = m[1]
    return log_s(got)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('fresh_dir')
    p.add_argument('slow_attempt')
    p.add_argument('runs', nargs='+')
    p.add_argument('--live', type=int, default=4)
    p.add_argument('--wall-s', type=int, default=86400, help="the job's -t (fork-fresh1211.sbatch: 24:00:00)")
    p.add_argument('--out')
    a = p.parse_args(argv)
    live = a.live
    # ---- every LANTA arm ------------------------------------------------------------------------------------------------------
    arms = []
    for run in a.runs:
        for f in sorted(x for x in Path(run).glob('fork-*') if x.is_dir()):
            for d in sorted(x for x in f.iterdir() if x.is_dir() and (x / 'records.json').exists()):
                R = recs(d)
                if not R:
                    continue
                spt = [x['sec'] / x['cont'] for x in R if x['cont'] >= 500]
                arms.append(dict(run=Path(run).name, attempt=f.name, arm=d.name, ban=not d.name.endswith('-ref'), answers=len(R),
                                 reached=sum(x['reached'] for x in R), answer_s=round(sum(x['sec'] for x in R), 1),
                                 max_s=round(max(x['sec'] for x in R), 1), report_s=report_seconds(f / f'{d.name}.log'),
                                 s_per_kept_tok_median=round(S.median(spt), 4) if spt else None, recs=R))
    pooled = S.median(x['sec'] / x['cont'] for A in arms for x in A['recs'] if x['cont'] >= 500)
    for A in arms:
        A['dragged'] = bool(A['s_per_kept_tok_median'] and A['s_per_kept_tok_median'] > 2 * pooled)
        A['model_s'] = round(A['answer_s'] / live + A['max_s'], 1)
        A['model_over_report'] = None if A['report_s'] is None else A['model_s'] >= A['report_s']
    normal = [A for A in arms if not A['dragged']]
    ref_s = [x['sec'] for A in normal if not A['ban'] for x in A['recs']]
    ban_r = [x['sec'] for A in normal if A['ban'] for x in A['recs'] if x['reached']]
    ban_n = [x['sec'] for A in normal if A['ban'] for x in A['recs'] if not x['reached']]
    # ---- the slow mode --------------------------------------------------------------------------------------------------------
    sa = Path(a.slow_attempt)
    reqs, still_open = requests(sa / 'llama.log')
    wall0 = float((sa / 'server-wall').read_text().strip())
    term = dt.datetime.fromisoformat((sa / 'TERM').read_text().strip() + '+07:00').timestamp() if (sa / 'TERM').exists() else None
    end_log = last_stamp(sa / 'llama.log')
    # the in-flight answer's slot: the slot of the request still open at the end of the log (no release), else of the last release
    slot = next(iter(still_open.values()))['slot'] if still_open else reqs[-1]['slot']
    mine = [r for r in reqs if r['slot'] == slot]
    # its first request: the slot's last launch after a release with a smaller n_end (a new answer starts from its prompt again)
    start = 0
    for i in range(1, len(mine)):
        if mine[i]['n_end'] < mine[i - 1]['n_end'] - 2048:
            start = i
    mine = mine[start:]
    alone = [r for r in mine if r.get('ev_n', 0) >= 1000 and r['others'] == 0]
    xs, ys = [r['n_end'] for r in alone], [r['ev_ms'] / r['ev_n'] for r in alone]
    mx, my = S.mean(xs), S.mean(ys)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)   # ms per token, per token of length
    icpt = my - slope * mx
    first_t0 = mine[0]['t0']
    elapsed_lb = (term - wall0 - first_t0) if term else (end_log - first_t0)
    n_now = max(r['n_end'] for r in mine)
    # tokens reached by the wall from n_now at the line ms(n) = icpt + slope * n: solve the integral for the time left
    left = a.wall_s - LEAD_S - elapsed_lb   # the most an answer that began at once has after this point, in the first attempt
    s_ = lambda n: (icpt * n + slope * n * n / 2) / 1000   # noqa: E731  seconds to grow from 0 to n tokens at the line
    lo, hi = n_now, 10 * POOL
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (mid, hi) if s_(mid) - s_(n_now) <= left else (lo, mid)
    # under -kvu the pool is shared: the other slots hold cells too. The most they hold on fresh-1211's room bank, by A7 live_rule's
    # arithmetic (A8 DRAFT live.pb42_on_lanta): the next three longest prompt + prefix (41,305, 33,159, 33,159; the slow answer takes
    # the other 41,305), each with A7's peak growth 11,264, and the idle slot (27,668 + LANTA's longest retained 9,870)
    others = (41305 + 33159 + 33159) + 3 * 11264 + (27668 + 9870)
    fill_at = POOL - others
    reach = lambda n: s_(n) - s_(n_now) + elapsed_lb   # noqa: E731  seconds from the answer's first request to n cells, at the line
    slow_pool = dict(other_slots_at_most=others, fills_the_pool_at_cells=fill_at,
                     at_s_from_its_start=round(reach(fill_at)), inside_the_wall=reach(fill_at) <= a.wall_s - LEAD_S,
                     ms_per_token_there=round(icpt + slope * fill_at, 1))
    slow = dict(slot=slot, requests_alone=len(alone), fit_ms_per_tok=dict(intercept=round(icpt, 1), per_1k_tokens=round(slope * 1000, 2)),
                alone_n_tokens=[min(xs), max(xs)], alone_ms_per_tok=[round(min(ys), 1), round(max(ys), 1)],
                n_tokens_at_stop_at_least=n_now, elapsed_at_stop_s_at_least=round(elapsed_lb),
                n_tokens_by_the_wall=lo, fills_pool_alone_by_the_wall=lo >= POOL, with_the_longest_co_flyers=slow_pool,
                ends=('alone: a TIMEOUT (the pool is not filled, so stall_kill never fires); with the room bank\'s longest co-flyers the '
                      'shared pool fills inside the wall (KV pool full, then stall_kill, the answer a pool filler: sticky). Which one '
                      'depends on what the other slots hold at the time' if slow_pool['inside_the_wall'] and lo < POOL else
                      'a TIMEOUT in both cases' if lo < POOL else 'the pool, then stall_kill'))
    # ---- drag: the dragged arm's finished answers against the same keys' fastest run on LANTA ----------------------------------
    drag = {}
    for A in arms:
        if not A['dragged']:
            continue
        fast = {}
        for B in normal:
            for x in B['recs']:
                fast[x['key']] = min(fast.get(x['key'], 1e18), x['sec'] / max(x['cont'], 1))
        ratio = [x['sec'] / max(x['cont'], 1) / fast[x['key']] for x in A['recs'] if x['key'] in fast and x['cont'] >= 500]
        drag[f"{A['attempt']}/{A['arm']}"] = dict(answers=len(A['recs']), per_kept_token_ratio_median=round(S.median(ratio), 2) if ratio else None,
                                                  wall_model_s=A['model_s'])
    # ---- hours ----------------------------------------------------------------------------------------------------------------
    banks = {b: load_jsonl(Path(a.fresh_dir) / f'bank-{b}.jsonl') for b in ('room', 'right')}
    out_h = {}
    for b, rows in banks.items():
        n = 2 * len(rows)
        lo_ = n * S.mean(ref_s) / live + max(ref_s) + n * S.mean(ban_r + ban_n) / live + max(ban_r)
        hi_ = n * max(ref_s) / live + max(ref_s) + n * max(ban_r) / live + max(ban_r)
        out_h[b] = dict(answers=n, low_s=round(lo_), high_s=round(hi_))
    # the shard rule: a shard's banned arm, every answer at the longest reached time and dragged by the slow answer's factor, run
    # live at a time, within half the wall (the other half: the reference arm, the server starts, the judge, and the rest a margin)
    dmax = max((v['per_kept_token_ratio_median'] or 0) for v in drag.values()) if drag else 1.0
    for b, v in out_h.items():
        need = v['answers'] * S.mean([max(ban_r)]) * dmax / live
        v['shard_rule'] = dict(drag=dmax, banned_arm_dragged_high_s=round(need), half_wall_s=a.wall_s // 2,
                               shards=max(1, -(-int(need) // (a.wall_s // 2))),
                               lower_bound=('the drag is a snapshot (co-flyers in lockstep with the slow slot, whose per-token time '
                                            'kept rising): at the slow line\'s per-token time where the shared pool fills the drag is '
                                            'larger; so the shard count is a lower bound, and a shard holding a slow answer reaches '
                                            'the wall whatever its size'))
        v['shard_rule']['lines_per_shard_at_most'] = -(-len(banks[b]) // v['shard_rule']['shards'])
    low = sum(v['low_s'] for v in out_h.values()) / 3600
    high = sum(v['high_s'] for v in out_h.values()) / 3600
    res = dict(source='every LANTA fork arm run by 2026-12-16 (jobs 6809505, 6809517, 6810307, 6810310, 6810311, 6810313); '
                      '4B NVFP4 W4A8 · llama.cpp+MIP · LANTA A100, --live 4',
               live=live, pooled_s_per_kept_token_median=round(pooled, 4),
               arms=[{k: v for k, v in A.items() if k != 'recs'} for A in arms],
               normal=dict(ref_answers=len(ref_s), ref_mean_s=round(S.mean(ref_s), 1), ref_max_s=round(max(ref_s), 1),
                           ban_reached=len(ban_r), ban_reached_mean_s=round(S.mean(ban_r), 1), ban_reached_max_s=round(max(ban_r), 1),
                           ban_other=len(ban_n), ban_other_mean_s=round(S.mean(ban_n), 1)),
               slow_mode=slow, drag=drag, banks=out_h,
               hours_per_pair=dict(low=round(low, 2), high_no_slow_answer=round(high, 2),
                                   with_one_slow_answer=f'the attempt reaches its wall ({a.wall_s / 3600:.0f} h) in a TIMEOUT; the answer is '
                                                        'hit and rerun in -r2 and -r3 (each up to the wall), then scored length'),
               not_an_upper_bound='one slow answer in the LANTA ban-arm answers on record; prefixes are not scaled here (the fresh banks '
                                  'are longer: fork_hours.py scales 1.4x mean, 2.1x max), so `high_no_slow_answer` is the pooled max '
                                  'unscaled')
    txt = json.dumps(res, indent=1) + '\n'
    if a.out:
        Path(a.out).write_text(txt, encoding='utf-8')
    print(txt)


if __name__ == '__main__':
    main()
