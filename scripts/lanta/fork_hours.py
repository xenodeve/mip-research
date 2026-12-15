"""fork_hours.py: the hours of fresh-1211's fork stage on LANTA, from LANTA's own smoke2b (jobs 6809505 py4fal, 6809517 py4fta).

  python scripts/lanta/fork_hours.py SMOKE_RUN FRESH_DIR SMOKE_DIR [--live 4] [--out FILE]

SMOKE_RUN  the PC copy of the smoke's run folder (fork-bank-room[-ta], fork-bank-right[-ta], fork-go-<pair>-<job>.log)
FRESH_DIR  the folder of fresh-1211's banks (bank-room.jsonl, bank-right.jsonl); SMOKE_DIR the smoke's banks (the same two names)

Read: numbers only (records' seconds, continuation_tokens, fork_prefix_tokens, wall, the names of their events; the arm log's REPORT
`seconds`; read-<pair>.json's ban_step_ms; the banks' prefix_tokens and ids). Never a text, a value or a gold.

The model (each term named in the output, so it can be argued with):
  * an arm's wall = its answers' seconds summed / live, plus its longest single answer (the tail, run alone). Checked on the smoke
    itself: it over-states every smoke arm (printed as `check`).
  * answer seconds are the smoke's, measured at --live 4 (np 5), the fresh banks' live (A7). An answer is `reached` when its record
    holds a `code ban` event (the ban acted). Reference answers: the smoke reference's mean (or max) per bank. Banned arm: the
    reached answers' mean (or max) and the others' mean.
  * prefix scale: the fresh bank's mean (or longest) prefix over the smoke bank's; for a reached answer always against the smoke room
    bank (the only reached answers on record), since the smoke right bank's answers reached the ban in under 2 s.
  * low = the smoke's reach (the bank's armed answers reach, A5b: room 56 of 138, right 40 of 40), mean times, mean prefix scale, the
    smoke's own overhead; high = every answer reached, the longest reached time, the longest prefix scale, the overhead scaled by
    answers, plus one runaway per banned arm on the room bank (RUNAWAY).
NOT an upper bound: 4 reached answers on 2 questions per pair are the whole evidence for the ban arm; what an answer's time scales
with was not measured (the scale is an assumption, stated); a loop that runs to the pool is bounded by RUNAWAY's arithmetic only.
"""
import argparse
import glob
import json
import re
import statistics as S
from pathlib import Path

POOL = 262144            # -c 262144, the locked config (py4f_fork.sh FK_CTX)
STALL_S = 2700           # stall_kill.sh's STALL (fixed before any arm was read)
ARMED = dict(room=56, right=40)   # A5b (py4f-fresh1211-bank-addendum.json): armed answers per arm, room 28 forks x 2, right 20 x 2


def load_jsonl(p):
    return [json.loads(ln) for ln in Path(p).read_text(encoding='utf-8').splitlines() if ln.strip()]


def recs(d):
    out = []
    for x in json.loads((Path(d) / 'records.json').read_text(encoding='utf-8')):
        out.append(dict(sec=float(x['seconds']), cont=int(x['continuation_tokens']), prefix=int(x['fork_prefix_tokens']),
                        reached=any(isinstance(e, dict) and e.get('kind') == 'code ban' for e in x.get('events') or [])))
    return out


def report_seconds(log):
    m = re.findall(r'^REPORT (\{.*\})$', Path(log).read_text(encoding='utf-8', errors='replace'), re.M)
    return float(json.loads(m[-1])['seconds']) if m else None


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('smoke_run')
    p.add_argument('fresh_dir')
    p.add_argument('smoke_dir')
    p.add_argument('--live', type=int, default=4)
    p.add_argument('--out')
    a = p.parse_args(argv)
    run, live = Path(a.smoke_run), a.live
    banks = {}
    for b in ('room', 'right'):
        fr, sm = load_jsonl(Path(a.fresh_dir) / f'bank-{b}.jsonl'), load_jsonl(Path(a.smoke_dir) / f'bank-{b}.jsonl')
        banks[b] = dict(fresh_answers=2 * len(fr), fresh_prefix_mean=S.mean(x['prefix_tokens'] for x in fr),
                        fresh_prefix_max=max(x['prefix_tokens'] for x in fr), smoke_prefix_mean=S.mean(x['prefix_tokens'] for x in sm),
                        smoke_prefix_max=max(x['prefix_tokens'] for x in sm))
    room_smoke_max = banks['room']['smoke_prefix_max']
    out = dict(source='LANTA smoke2b, jobs 6809505 (py4fal) and 6809517 (py4fta), 4B NVFP4 · llama.cpp+MIP · LANTA A100, --live 4',
               live=live, banks=banks, pairs={})
    for pair, job in (('py4fal', '6809505'), ('py4fta', '6809517')):
        suf = '' if pair == 'py4fal' else '-ta'
        P = dict(arms={}, terms={}, check={})
        reached_all = []
        for b in ('room', 'right'):
            F = run / f'fork-bank-{b}{suf}'
            for arm in (f'{pair}-ref', pair):
                R = recs(F / arm)
                wall = report_seconds(F / f'{arm}.log')
                model = sum(x['sec'] for x in R) / live + max(x['sec'] for x in R)
                P['check'][f'{b}/{arm}'] = dict(wall_s=wall, model_s=round(model, 1), over=model >= (wall or 0))
                P['arms'][f'{b}/{arm}'] = dict(answers=len(R), wall_s=wall, answer_s=round(sum(x['sec'] for x in R), 1),
                                               reached=sum(x['reached'] for x in R), mean_s=round(S.mean(x['sec'] for x in R), 1),
                                               max_s=max(x['sec'] for x in R))
                if arm == pair:
                    reached_all += [x for x in R if x['reached'] and b == 'room']
            rb = json.loads((F / f'read-{pair}.json').read_text(encoding='utf-8')).get('ban_step_ms') or {}
            P['arms'][f'{b}/ban_step'] = {k: rb.get(k) for k in ('ref', 'ban')}
        rmean, rmax = S.mean(x['sec'] for x in reached_all), max(x['sec'] for x in reached_all)
        rate = S.median(x['cont'] / x['sec'] for x in reached_all)   # kept tokens a second of a reached answer, at live 4
        P['reached_room'] = dict(answers=len(reached_all), mean_s=round(rmean, 1), max_s=rmax, kept_tok_per_s_median=round(rate, 1))
        lo = hi = 0.0
        for b in ('room', 'right'):
            B, A = banks[b], P['arms']
            n = B['fresh_answers']
            ref = A[f'{b}/{pair}-ref']
            f_mean, f_max = B['fresh_prefix_mean'] / B['smoke_prefix_mean'], B['fresh_prefix_max'] / B['smoke_prefix_max']
            g_mean = B['fresh_prefix_mean'] / banks['room']['smoke_prefix_mean']
            g_max = B['fresh_prefix_max'] / room_smoke_max
            ref_lo = n * ref['mean_s'] * f_mean / live + ref['max_s'] * f_max
            ref_hi = n * ref['max_s'] * f_max / live + ref['max_s'] * f_max
            Rb = recs(run / f'fork-bank-{b}{suf}' / pair)
            other = [x['sec'] for x in Rb if not x['reached']] or [x['sec'] for x in Rb]
            k = ARMED[b]
            if b == 'room':
                ban_lo = (k * rmean * g_mean + (n - k) * S.mean(other) * f_mean) / live + rmax * g_max
            else:   # the smoke right bank's own reached answers (each under 2 s) stand for its reach
                ban_lo = n * S.mean(x['sec'] for x in Rb) * f_mean / live + max(x['sec'] for x in Rb) * f_max
            ban_hi = n * rmax * g_max / live + rmax * g_max
            P['terms'][b] = dict(scale_mean=round(f_mean, 2), scale_max=round(f_max, 2), reached_scale_mean=round(g_mean, 2),
                                 reached_scale_max=round(g_max, 2), ref_s=[round(ref_lo), round(ref_hi)], ban_s=[round(ban_lo), round(ban_hi)])
            lo += ref_lo + ban_lo
            hi += ref_hi + ban_hi
        # overhead: the job's elapsed (README: 00:09:55, 00:10:30) less the four arm walls (setup, two server starts, tokenizer loads,
        # the judge and the reads); high: scaled by answers, fresh 178 a arm against the smoke's 14
        elapsed = dict(py4fal=595, py4fta=630)[pair]
        walls = sum(v['wall_s'] for k, v in P['arms'].items() if not k.endswith('ban_step'))
        over_lo = elapsed - walls
        over_hi = over_lo * (banks['room']['fresh_answers'] + banks['right']['fresh_answers']) / 14
        # one runaway in the room bank's banned arm: it grows until the pool is full (POOL less the longest fresh prefix) at the reached
        # answers' median kept rate, then stall_kill.sh's STALL
        runaway = (POOL - banks['room']['fresh_prefix_max']) / rate + STALL_S
        P['terms']['overhead_s'] = [round(over_lo), round(over_hi)]
        P['terms']['runaway_s'] = round(runaway)
        P['hours'] = dict(low=round((lo + over_lo) / 3600, 2), high=round((hi + over_hi) / 3600, 2),
                          high_with_one_runaway=round((hi + over_hi + runaway) / 3600, 2))
        out['pairs'][pair] = P
    text = json.dumps(out, indent=1)
    if a.out:
        Path(a.out).write_text(text + '\n', encoding='utf-8')
    print(text)


if __name__ == '__main__':
    main()
