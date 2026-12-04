"""TL-nr's CPU count (MIP-Tools, modules master plan backlog TL-nr): over every stored Tools answer, how late does the tool livelock
read come, and what could a read in calls (a long-period cycle, or a run of failing calls) reach? Evidence before mechanisms
(AGENTS.md): this counts; it builds nothing in tools/igc/tir4b.py. CPU only, no model, no network.

THE RECORDS (every stored live Tools answer, found 2026-12-05 by searching mip-work for records.json with a non-empty `by_tool`):
  included  C:/Users/xenod/mip-work/bed4/fp-tl*/<arm>/records.json, 21 runs (RUNS below, each with its group, its arm and its frozen
            tree); the half of each answer from its id (results/tools-b1/ids-scale2.json arm_ids / final_ids; B1F- the fresh set).
  TL3 6     the six TL3 answers in flight at the stop (fp-tl3-tools/inflight-at-stop.jsonl, no tool log stored) are taken from
            results/tools-b1/tl-gap-replay.json (a replay of today's read over their text), labelled so.
  excluded  fp-tlfright-antiloop-diskfull (a run stopped by a full disk, no verdicts, rerun whole as fp-tlfright-antiloop);
            fp-tl3-notools (no tools offered); fp-tl3-probe (no records); 110 records.json under mip-work/gate-*, q3-gate-*,
            q5-gate-* (integration-gate fixtures answered by scripts/pc/fake_llama_server.py, each dir holds fake-server.log: not the
            model).
  groups    whole bed (TL-gap arm half: tlgap + tlrest; final half: tlfinal-control; fresh: tlfresh), magnified (sets chosen on
            control's stuck answers, 8 seeds: tlmiss, tlfmiss, tlfmiss2), right40 (sets chosen on control's right answers: tlfright,
            tlfright8, tlfresh-r8), l10 (tll10, chosen for L10's case), tl3 (TL3 control, tree 2afd840, before the read existed).
            Never pooled across groups.

PER ANSWER (ids, counts, indices only; no question, gold, argument, reply or answer text is written):
  calls, failing calls (kind != ok), distinct (tool, arguments) hashes counted (the hashes are not kept), the longest failing run
  (consecutive calls with kind != ok, one tool), the longest exact cycle at any point of the log (period p, rounds, calls in it:
  keys as tir4b.call_key, the tool, arguments, kind and reply), the stored `tool livelock` event (its `call` = the calls dispatched
  before it; the call that set it off is cut before dispatch, so it is not in the log), today's call_cycle recomputed over the log's
  prefixes (a check of the reconstruction: on runs whose tree has the read, it must not fire inside the log; and the positive side,
  each stored read of period p and r rounds after n calls has a log whose last (r - 1) p - 1 calls each equal the call p before, the
  read's own key, cut before dispatch, being the one missing), the finish, right by
  rule and by the reader (verdicts.json `verdict` == same; no other field read), stuck split by whether the read set it off.

THE CANDIDATE RULES, fixed in this docstring before the table was computed (the fresh cases the idea was written from, B1F-L-048#1,
B1F-L-048#2, B1F-M-060#4, are in the records, so every count is in-sample):
  streak(N)   the call closing now and the N - 1 before it are calls of one tool, each answered with an error (`tool error` or
              `malformed`), with no `ok` reply among them. A near-repeat in the only sense the records support: the error replies
              differ with the arguments (the reply echoes them), so "the same failing reply" is not a test; a run of failures is.
  cycle(N)    the log ends in an exact cycle of period p (tir4b.call_key) of at least max(2, ceil(N / p)) full rounds: two rounds
              at least (one repeat is the least that makes a cycle), N calls in full rounds at least whatever the period. The bound in calls,
              not in rounds: the existing read needs 20 rounds, 20p calls.
  grid N      20 = tir4b.LIVELOCK_ROUNDS, the existing read's bound for period 1, in calls: a read in calls at the same count costs
              no more calls than today's shortest read; 40 = 2 x LIVELOCK_ROUNDS, today's bound for period 2; 100 = the threshold
              the TL-nr row named for "a late read" (written 2026-12-04, before this count). The whole table is reported, no value
              chosen from it.
  touched     the rule fires at log call k (1-based) with k < the stored read's call (or no stored read): it acts before today's.
              Its saving: calls after k (len(log) - k) and the model's tokens after it (the record's `tokens`, the model's tokens
              (checked: the last call event's model_tokens never exceeds it), minus the model_tokens of call k's event). A replay stops at the touch: what the model writes after an earlier close is not shown here.
  precision   fires on answers that finished right (rule and reader), and fires followed by a later `ok` call whose reply had not
              been seen before in the answer (the answer got something new after the read would have cut it).
  what a read buys  in the antiloop arm, every answer with a stored read: right or wrong after the answer close, by the read's call
              (<= 30, 31-100, > 100); and for each touched question, its other answers whose read came by call 30.

    python scripts/pc/tl_nr_count.py [--bed C:/Users/xenod/mip-work/bed4] [--out results/tools-b1/tl-nr-count.json]
"""
import argparse
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

GRID = (20, 40, 100)   # docstring "grid N": LIVELOCK_ROUNDS, 2 x LIVELOCK_ROUNDS, the TL-nr row's late-read threshold
EARLY_READ = 30        # "what a read buys": a read by call 30 is the short-period read (20 rounds of period 1, plus up to 10 calls before)
LATE_READ = 100        # the TL-nr row's threshold for a late read
QUIET = ('tool call', 'tool response')
RUNS = [  # (dir, arm subdir, group, tree)
    ('fp-tlgap-control', 'control', 'whole', 'ef162ce'), ('fp-tlgap-antiloop', 'antiloop', 'whole', 'ef162ce'),
    ('fp-tlrest-control', 'control', 'whole', 'ef162ce'), ('fp-tlrest-antiloop', 'antiloop', 'whole', 'ef162ce'),
    ('fp-tlfinal-control', 'control', 'whole', '859c79c'),
    ('fp-tlfresh-control', 'control', 'whole', '859c79c'), ('fp-tlfresh-antiloop', 'antiloop', 'whole', '859c79c'),
    ('fp-tlmiss-control', 'control', 'magnified', 'ef162ce'), ('fp-tlmiss-antiloop', 'antiloop', 'magnified', 'ef162ce'),
    ('fp-tlfmiss-control', 'control', 'magnified', '859c79c'), ('fp-tlfmiss-antiloop', 'antiloop', 'magnified', '859c79c'),
    ('fp-tlfmiss2-control', 'control', 'magnified', '859c79c'), ('fp-tlfmiss2-antiloop', 'antiloop', 'magnified', '859c79c'),
    ('fp-tlfright-antiloop', 'antiloop', 'right40', '859c79c'),
    ('fp-tlfright8-control', 'control', 'right40', '859c79c'), ('fp-tlfright8-antiloop', 'antiloop', 'right40', '859c79c'),
    ('fp-tlfresh-r8-control', 'control', 'right40', '859c79c'), ('fp-tlfresh-r8-antiloop', 'antiloop', 'right40', '859c79c'),
    ('fp-tll10-antiloop', 'antiloop', 'l10', '859c79c'),
    ('fp-tl3-tools', 'control', 'tl3', '2afd840'), ('fp-tl3-probe-r', 'control', 'tl3', '2afd840'),
]
EXCLUDED = {
    'fp-tlfright-antiloop-diskfull': 'stopped by a full disk, verdicts.json empty; rerun whole as fp-tlfright-antiloop',
    'fp-tl3-notools': 'no tools offered (0 calls)',
    'fp-tl3-probe': 'no records.json',
    'mip-work/gate-*, q3-gate-*, q5-gate-* (110 records.json)': 'integration-gate fixtures answered by scripts/pc/fake_llama_server.py '
                                                                 '(fake-server.log in every dir): not the model',
}


def key(e):
    """tir4b.call_key of a logged call: tool, arguments, kind and reply (result or error)."""
    reply = e.get('result') if e.get('kind') == 'ok' else e.get('error')
    return (e.get('tool'), json.dumps(e.get('arguments'), sort_keys=True, default=str), e.get('kind'), reply)


def streak_fire(log, n):
    """1-based index of the first call that closes a run of n failing calls of one tool (kind != ok), or None."""
    run, tool = 0, object()
    for i, e in enumerate(log):
        if e.get('kind') == 'ok':
            run = 0
            continue
        run = run + 1 if (run and e.get('tool') == tool) else 1
        tool = e.get('tool')
        if run >= n:
            return i + 1
    return None


def longest_streak(log):
    best = run = 0
    tool = object()
    for e in log:
        if e.get('kind') == 'ok':
            run = 0
            continue
        run = run + 1 if (run and e.get('tool') == tool) else 1
        tool = e.get('tool')
        best = max(best, run)
    return best


def cycles(keys, grid=GRID):
    """One pass over the keys: (the longest exact cycle seen at any prefix end as dict(period, rounds, calls, at), {n: first 1-based
    call at which the log ends in a cycle of >= max(2p, n) calls}). A cycle ending at call j with period p: keys[j - i] ==
    keys[j - i - p] for i < s, s consecutive equalities; its tail is s + p calls, rounds (s + p) // p."""
    n = len(keys)
    streak = [0] * (n + 1)   # streak[p]: consecutive equalities keys[j] == keys[j - p] ending at the current j
    best = dict(period=None, rounds=0, calls=0, at=None)
    fire = {g: None for g in grid}
    for j in range(n):
        for p in range(1, j + 1):
            streak[p] = streak[p] + 1 if keys[j] == keys[j - p] else 0
            s = streak[p]
            if not s:
                continue
            tail = s + p
            rounds = tail // p
            if rounds >= 2 and tail > best['calls']:
                best = dict(period=p, rounds=rounds, calls=tail, at=j + 1)
            for g in grid:
                if fire[g] is None and rounds >= 2 and rounds * p >= g:
                    fire[g] = j + 1
    return best, fire


def today_read(keys, ats, puts):
    """tir4b.call_cycle over each prefix of the log: the first 1-based call at which today's read holds (period, rounds), else None."""
    from tools.igc.tir4b import call_cycle
    for k in range(1, len(keys) + 1):
        hit = call_cycle(keys[:k], ats[:k], puts[:k])
        if hit:
            return k, hit
    return None


def later_new_ok(log, k):
    """True when a call after call k (1-based) got an ok reply not seen before it in the answer."""
    seen = {key(e)[3] for e in log[:k] if e.get('kind') == 'ok'}
    for e in log[k:]:
        if e.get('kind') == 'ok' and key(e)[3] not in seen:
            return True
    return False


def read_answer(rec, verdict):
    log = (rec.get('tool_calls') or {}).get('log') or []
    keys = [key(e) for e in log]
    ev = rec.get('events') or []
    calls_ev = [e for e in ev if e.get('kind') == 'tool call']
    ats = [e.get('at', 0) for e in calls_ev][:len(log)]
    puts, lo, others = [], 0, [e for e in ev if e.get('kind') not in QUIET]
    for at in ats:
        puts.append(any(lo < (o.get('at') or 0) <= at for o in others))
        lo = at
    ll = next((e for e in ev if e.get('kind') == 'tool livelock'), None)
    best, cyc = cycles(keys)
    x = dict(answer=f"{rec['id']}#{rec['sample']}", id=rec['id'], family=rec['id'].split('-')[1], finish=rec.get('finish'),
             right_rule=bool(rec.get('right')), right_reader=verdict == 'same', calls=len(log),
             failing=sum(e.get('kind') != 'ok' for e in log), distinct_args=len({k[:2] for k in keys}),
             longest_failing_run=longest_streak(log), longest_cycle=best, tokens=rec.get('tokens'),
             read=dict(call=ll['call'], period=ll['period'], rounds=ll['rounds']) if ll else None)
    x['stuck_by'] = None if x['finish'] != 'stuck' else ('livelock read' if ll else 'another guard')
    if ll:   # the positive side of the reconstruction: the log's tail is p-periodic over (rounds - 1) p - 1 calls
        p_, r_, n_ = ll['period'], ll['rounds'], ll['call']
        need = (r_ - 1) * p_ - 1
        x['read_tail_periodic'] = n_ == len(log) and all(keys[i] == keys[i - p_] for i in range(n_ - need, n_)) if need <= n_ - p_ else False
    if len(ats) == len(log):
        tr = today_read(keys, ats, puts)
        x['today_read_in_log'] = dict(call=tr[0], period=tr[1][0], rounds=tr[1][1]) if tr else None
    else:
        x['today_read_in_log'] = 'events do not align with the log'
    read_at = ll['call'] if ll else None
    x['rules'] = {}
    for name, fires in (('streak', {g: streak_fire(log, g) for g in GRID}), ('cycle', cyc)):
        for g, k in fires.items():
            if k is None or (read_at is not None and k >= read_at):
                continue
            mt = calls_ev[k - 1].get('model_tokens') if k - 1 < len(calls_ev) else None
            x['rules'][f'{name}{g}'] = dict(call=k, calls_after=len(log) - k,
                                            tokens_after=(rec.get('tokens') - mt) if (mt is not None and rec.get('tokens') is not None) else None,
                                            later_new_ok=later_new_ok(log, k))
    return x


def qfam(sel):
    q = {s['id']: s['family'] for s in sel}
    return dict(answers=len(sel), questions=len(q), families=dict(sorted(collections.Counter(q.values()).items())))


def outcome(s):
    if s['finish'] == 'stuck':
        return 'stuck'
    return 'right' if s['right_rule'] and s['right_reader'] else ('wrong' if not s['right_rule'] and not s['right_reader'] else 'disagree')


def cell(sel):
    withc = [s for s in sel if s['calls']]
    reads = [s for s in withc if s['read']]
    late = [s for s in reads if s['read']['call'] > LATE_READ]
    out = dict(
        answers=len(sel), with_calls=qfam(withc),
        outcome={o: qfam([s for s in withc if outcome(s) == o]) for o in ('right', 'wrong', 'stuck', 'disagree')},
        stuck_by={b: qfam([s for s in withc if s['stuck_by'] == b]) for b in ('livelock read', 'another guard')},
        stored_reads=dict(qfam(reads), read_call={'<=30': sum(s['read']['call'] <= EARLY_READ for s in reads),
                                                  '31-100': sum(EARLY_READ < s['read']['call'] <= LATE_READ for s in reads),
                                                  '>100': len(late)},
                          period_over_1=qfam([s for s in reads if s['read']['period'] > 1]),
                          after_call_100=dict(qfam(late), ids={s['answer']: [s['read']['call'], s['read']['period'], s['calls'],
                                                                             s['distinct_args'], outcome(s)] for s in late})),
        no_read_calls_over_100=dict(qfam([s for s in withc if not s['read'] and s['calls'] > LATE_READ]),
                                    ids=[s['answer'] for s in withc if not s['read'] and s['calls'] > LATE_READ]),
        reconstruction=dict(today_read_fires_inside_log=sum(isinstance(s['today_read_in_log'], dict) for s in withc),
                            stored_reads_tail_periodic=[sum(bool(s.get('read_tail_periodic')) for s in reads), len(reads)],
                            events_misaligned=sum(isinstance(s['today_read_in_log'], str) for s in withc)),
        tokens=sum(s['tokens'] or 0 for s in sel),
        failing_run_20_or_more={o: qfam([s for s in withc if s['longest_failing_run'] >= 20 and outcome(s) == o])
                                for o in ('right', 'wrong', 'stuck', 'disagree')},
        right_margin=dict(longest_failing_run=max([s['longest_failing_run'] for s in withc if outcome(s) == 'right'], default=0),
                          longest_cycle_calls=max([s['longest_cycle']['calls'] for s in withc if outcome(s) == 'right'], default=0),
                          stored_reads_on_right=sorted(s['answer'] for s in reads if outcome(s) == 'right')),
        rules={})
    for name in [f'{r}{g}' for r in ('streak', 'cycle') for g in GRID]:
        t = [s for s in withc if name in s['rules']]
        r = {}
        for o in ('right', 'wrong', 'stuck', 'disagree'):
            so = [s for s in t if outcome(s) == o]
            r[o] = dict(qfam(so), calls_after=sum(s['rules'][name]['calls_after'] for s in so),
                        tokens_after=sum(s['rules'][name]['tokens_after'] or 0 for s in so))
        r['fires_on_right'] = dict(rule=sum(s['right_rule'] for s in t), reader=sum(s['right_reader'] for s in t))
        r['later_new_ok'] = dict(qfam([s for s in t if s['rules'][name]['later_new_ok']]),
                                 ids=sorted(s['answer'] for s in t if s['rules'][name]['later_new_ok']))
        r['ids'] = {s['answer']: [s['rules'][name]['call'], (s['read'] or {}).get('call'), s['calls'], outcome(s)] for s in t}
        out['rules'][name] = r
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bed', default='C:/Users/xenod/mip-work/bed4')
    ap.add_argument('--out', default=str(ROOT / 'results/tools-b1/tl-nr-count.json'))
    a = ap.parse_args()
    bed = Path(a.bed)
    s2 = json.loads((ROOT / 'results/tools-b1/ids-scale2.json').read_text(encoding='utf-8'))
    arm_ids = {i for v in s2['arm_ids'].values() for i in v}
    final_ids = {i for v in s2['final_ids'].values() for i in v}

    def half(i):
        return 'fresh' if i.startswith('B1F-') else 'arm' if i in arm_ids else 'final' if i in final_ids else 'unknown'

    every, runs = [], []
    for d, arm, group, tree in RUNS:
        p = bed / d / arm
        recs = json.loads((p / 'records.json').read_text(encoding='utf-8'))
        ver = json.loads((p / 'verdicts.json').read_text(encoding='utf-8'))
        sel = []
        for rec in recs:
            v = (ver.get(f"{rec['id']}#{rec['sample']}") or {}).get('verdict')
            x = read_answer(rec, v)
            x.update(run=d, arm=arm, group=group, tree=tree, half=half(rec['id']))
            sel.append(x)
        every += sel
        runs.append(dict(run=d, arm=arm, group=group, tree=tree, answers=len(sel), with_calls=sum(1 for s in sel if s['calls']),
                         halves=dict(collections.Counter(s['half'] for s in sel))))

    cells = {}
    for group in ('whole', 'magnified', 'right40', 'l10', 'tl3'):
        for arm in ('control', 'antiloop'):
            for h in ('arm', 'final', 'fresh'):
                sel = [s for s in every if s['group'] == group and s['arm'] == arm and s['half'] == h]
                if sel:
                    cells[f'{group}/{arm}/{h}'] = cell(sel)

    # the whole bed per arm and half (never pooled: two halves ran on two frozen trees), each rule: touched answers by outcome, and the tokens after the fire point against the arm's tokens
    summary = {}
    for arm, h in [(a_, h_) for a_ in ('control', 'antiloop') for h_ in ('arm', 'final', 'fresh')]:
        sel = [s for s in every if s['group'] == 'whole' and s['arm'] == arm and s['half'] == h]
        if not sel:
            continue
        tot = sum(s['tokens'] or 0 for s in sel)
        summary[f'{arm}/{h}'] = dict(answers=len(sel), tokens=tot, rules={})
        for name in [f'{r}{g}' for r in ('streak', 'cycle') for g in GRID]:
            t = [s for s in sel if name in s['rules']]
            saved = sum(s['rules'][name]['tokens_after'] or 0 for s in t)
            summary[f'{arm}/{h}']['rules'][name] = dict(
                touched={o: qfam([s for s in t if outcome(s) == o]) for o in ('right', 'wrong', 'stuck', 'disagree')},
                calls_after=sum(s['rules'][name]['calls_after'] for s in t), tokens_after=saved,
                tokens_after_share=round(saved / tot, 4) if tot else None,
                ids=sorted(s['answer'] for s in t), later_new_ok=sorted(s['answer'] for s in t if s['rules'][name]['later_new_ok']))

    # what a read buys: the antiloop arm's stored reads, outcome by the read's call
    reads = [s for s in every if s['arm'] == 'antiloop' and s['read']]
    buys = {}
    for b, f in (('<=30', lambda c: c <= EARLY_READ), ('31-100', lambda c: EARLY_READ < c <= LATE_READ), ('>100', lambda c: c > LATE_READ)):
        sb = [s for s in reads if f(s['read']['call'])]
        buys[b] = {o: qfam([s for s in sb if outcome(s) == o]) for o in ('right', 'wrong', 'disagree')}
    touched_q = sorted({s['id'] for s in every if s['rules'] and outcome(s) in ('wrong', 'stuck')})
    per_q = {}
    for q in touched_q:
        early = [s for s in reads if s['id'] == q and s['read']['call'] <= EARLY_READ]
        per_q[q] = dict(early_reads=len(early), right=sum(outcome(s) == 'right' for s in early),
                        all_answers=sum(1 for s in every if s['id'] == q),
                        right_any_arm=sum(outcome(s) == 'right' for s in every if s['id'] == q))

    long_runs = [s for s in every if s['longest_failing_run'] >= 20]
    failing20 = dict(by_outcome={o: qfam([s for s in long_runs if outcome(s) == o]) for o in ('right', 'wrong', 'stuck', 'disagree')},
                     by_group={f"{g}/{a_}": qfam([s for s in long_runs if s['group'] == g and s['arm'] == a_])
                               for g in ('whole', 'magnified', 'right40', 'l10', 'tl3') for a_ in ('control', 'antiloop')
                               if any(s['group'] == g and s['arm'] == a_ for s in long_runs)},
                     right_answers_longest_failing_run=max([s['longest_failing_run'] for s in every if outcome(s) == 'right'], default=0))
    for q in per_q:
        per_q[q]['early_read_ids'] = sorted(s['answer'] + '@' + s['run'] for s in reads if s['id'] == q and s['read']['call'] <= EARLY_READ)

    tl3 = json.loads((ROOT / 'results/tools-b1/tl-gap-replay.json').read_text(encoding='utf-8'))
    tl3_inflight = {x['answer']: dict(control=x['control'].get('livelock'), control_calls=x['control']['calls'],
                                      stack=x['stack'].get('livelock'), stack_calls=x['stack']['calls']) for x in tl3['livelocks']}

    res = dict(
        plan='docs/plans/2026-12-02-modules-master-plan.md backlog TL-nr: the CPU count over all stored Tools records',
        build='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (RTX 5060 Ti); stored records of the runs below, each with its frozen tree; '
              'counts only, no model run',
        rule='scripts/pc/tl_nr_count.py docstring (rules and grid fixed there before the table was computed; every count in-sample: '
             'the fresh cases the idea came from are in the records)',
        constants=dict(GRID=GRID, EARLY_READ=EARLY_READ, LATE_READ=LATE_READ,
                       sources='GRID: 20 = tir4b.LIVELOCK_ROUNDS (period-1 read in calls), 40 = 2 x LIVELOCK_ROUNDS (period-2 read), '
                               '100 = the TL-nr row\'s late-read threshold; EARLY_READ 30: a period-1 read (20 calls) with up to 10 '
                               'calls before the cycle formed; cycle rounds >= 2: one repeat is the least that makes a cycle'),
        runs=runs, excluded=EXCLUDED,
        tl3_inflight=dict(source='results/tools-b1/tl-gap-replay.json (today\'s read replayed over the stored text; no tool log stored)',
                          answers=tl3_inflight),
        whole_bed_summary=summary, cells=cells,
        failing_runs_of_20=failing20,
        what_a_read_buys=dict(antiloop_reads_by_call=buys, touched_wrong_or_stuck_questions=per_q),
        cannot_show='what the model writes after an earlier close: a replay stops at the touch; only a live paired run shows it',
        answers={s['answer'] + '@' + s['run']: dict(calls=s['calls'], failing=s['failing'], distinct_args=s['distinct_args'],
                                                     longest_failing_run=s['longest_failing_run'], longest_cycle=s['longest_cycle'],
                                                     read=s['read'], outcome=outcome(s), stuck_by=s['stuck_by'],
                                                     rules={k: v['call'] for k, v in s['rules'].items()})
                 for s in every if s['calls'] >= 20 or s['read']})
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print('answers', len(every), 'with calls', sum(1 for s in every if s['calls']), 'cells', len(cells))


if __name__ == '__main__':
    main()
