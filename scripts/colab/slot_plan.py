"""slot_plan.py: how many slots the concurrent stage's server gets, how many answers each arm keeps in flight, and the KV pool's size
(Colab session 3, the developer's decision of 2026-11-27: the arms run concurrently on one llama-server;
docs/plans/2026-11-26-colab-session3-plan.md, section 5, "The slot rule").

  python slot_plan.py lives  --arms-file ARMS.json [--slots-file slots.json] [--arms "control convention ..."] [--np N]
  python slot_plan.py table  --arms-file ARMS.json [--tok-s 8=72 16=90 32=110]

ARMS.json (written by the session's mkplan.py, from the plan's own numbers): {"arms": [{"arm", "group", "answers", "tokens_mid",
"tokens_p90", "source"}], "prompt_tokens", "ctx_min", "ctx_step", "fallback_np", "within", "candidates"}.

The rule, fixed before any measurement (the developer's brief of 2026-11-27):
1. the server's slot count np is the smallest measured np whose total tok/s is within `within` (10 %) of the best measured total, among
   the np that can hold every arm with at least one answer in flight (np - 1 >= the number of arms: one slot spare, as every launcher
   since 2026-11-11) and whose server started with the KV pool below (the probe starts it, so "fits" is measured, not computed).
   Why the smallest within 10 %: fewer answers in flight cost less KV and each answer runs faster; past that a gain under 10 % does not
   pay for them (the brief's bound, fixed before the probe ran);
2. none of those within 10 %: the one of them with the highest total; no measured np that holds every arm and started (the probe
   failed or was cut before such a result): `fallback_np` (16: the smallest probed count that holds every arm of the full plan with
   one in flight; unmeasured, said so in slots.json);
3. the answers in flight per arm (`live`): the same in every arm of a group (a group's arms share their rows, so a cut at the same wall
   time leaves them on nearly the same rows), at least 1, at most the arm's answers, the sum at most np - 1; chosen to make the longest
   arm's expected time (its tokens at `tokens_mid` over its live count) the shortest, then to fill the most slots. The server then runs
   with -np = the sum + 1, never more answers in flight than slots (`--no-cache-idle-slots`: a slot for every answer in flight);
4. the KV pool (-c, shared by every slot under -kvu): the expected sum of the context of the answers in flight, each at its arm's p90
   answer tokens plus the prompt (`tokens_p90`, `prompt_tokens`; the sources are in ARMS.json), rounded up to `ctx_step`, never below
   `ctx_min` (524,288: the pilot's -c of 2026-11-26).
"""
import argparse
import itertools
import json
import math
import sys
from pathlib import Path


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def groups_of(arms):
    """[(group, [arm dicts])] in first-seen order; every arm of a group must have the same answers and tokens."""
    out = {}
    for a in arms:
        out.setdefault(a['group'], []).append(a)
    for g, members in out.items():
        keys = {(m['answers'], m['tokens_mid'], m['tokens_p90']) for m in members}
        if len(keys) != 1:
            raise ValueError(f'group {g}: its arms differ in answers or tokens ({sorted(keys)})')
    return list(out.items())


def allocate(arms, np_):
    """{arm: live} for a server of np_ slots (rule 3), or None when np_ - 1 < the number of arms."""
    groups = groups_of(arms)
    room = np_ - 1
    if room < len(arms):
        return None
    best = None
    ranges = [range(1, min(members[0]['answers'], room) + 1) for _, members in groups]
    for lives in itertools.product(*ranges):
        used = sum(lv * len(members) for lv, (_, members) in zip(lives, groups))
        if used > room:
            continue
        longest = max(m[0]['answers'] * m[0]['tokens_mid'] / lv for lv, (_, m) in zip(lives, groups))
        key = (longest, -used, lives)
        if best is None or key < best[0]:
            best = (key, lives)
    lives = best[1]
    return {m['arm']: lv for lv, (_, members) in zip(lives, groups) for m in members}


def ctx_for(arms, live, prompt_tokens, ctx_min, ctx_step):
    """Rule 4: the KV pool for these answers in flight."""
    need = sum(live[a['arm']] * (a['tokens_p90'] + prompt_tokens) for a in arms)
    return max(ctx_min, int(math.ceil(need / ctx_step)) * ctx_step), need


def choose(spec, measured):
    """Rules 1 and 2. measured: {np: total tok/s, or None when its server did not start}. A dict: np, how, best, feasible."""
    arms = spec['arms']
    started = {n: v for n, v in measured.items() if v is not None}
    feasible = {n: v for n, v in started.items() if allocate(arms, n) is not None}
    if not feasible:
        how =('fallback: no probe result' if not started else
               'fallback: no measured slot count holds every arm with one answer in flight')
        return dict(np=spec['fallback_np'], how=how + f' (fallback_np {spec["fallback_np"]}, unmeasured)', best=None,
                    feasible=sorted(feasible))
    best = max(started.values())
    near = sorted(n for n, v in feasible.items() if v >= (1 - spec['within']) * best)
    if near:
        n = near[0]
        how = (f'the smallest np holding every arm whose total {feasible[n]:.1f} tok/s is within {spec["within"]:.0%} of the best '
               f'measured {best:.1f}')
    else:
        n = max(feasible, key=lambda k: feasible[k])
        how = f'no np holding every arm is within {spec["within"]:.0%} of the best ({best:.1f}); the highest of them, {feasible[n]:.1f} tok/s'
    return dict(np=n, how=how, best=best, feasible=sorted(feasible), tok_s=feasible[n])


def plan_for(spec, np_):
    """The concurrent stage's settings for a server of np_ slots: live per arm, the server's -np (live sum + 1), -c."""
    live = allocate(spec['arms'], np_)
    if live is None:
        return None
    ctx, need = ctx_for(spec['arms'], live, spec['prompt_tokens'], spec['ctx_min'], spec['ctx_step'])
    return dict(probe_np=np_, live=live, np=sum(live.values()) + 1, ctx=ctx, ctx_need=need)


def wall(spec, live, tok_s_total):
    """{arm: expected minutes} at the per-slot speed (the total over the answers in flight), and the longest."""
    per_slot = tok_s_total / sum(live.values())
    mins = {a['arm']: a['answers'] * a['tokens_mid'] / (live[a['arm']] * per_slot) / 60 for a in spec['arms']}
    return mins, max(mins.values())


def lives_cmd(a):
    spec = load(a.arms_file)
    if a.arms:   # the arms of this stage, a subset of the file's (the core plan); the rule runs on them only
        want = a.arms.split()
        missing = [x for x in want if x not in {s['arm'] for s in spec['arms']}]
        if missing:
            print(f'slot_plan: arms not in {a.arms_file}: {missing}', file=sys.stderr)
            return 3
        spec = dict(spec, arms=[s for s in spec['arms'] if s['arm'] in want])
    source = 'given'
    if a.np:
        np_ = a.np
    elif a.slots_file and Path(a.slots_file).is_file():
        got = load(a.slots_file)
        np_, source = got['choice']['np'], f'speed probe: {got["choice"]["how"]}'
    else:
        np_, source = spec['fallback_np'], f'no speed probe result ({a.slots_file or "none named"}): fallback_np, unmeasured'
    p = plan_for(spec, np_)
    if p is None:   # the probe's np cannot hold this stage's arms: the smallest that can
        np_ = len(spec['arms']) + 1
        p = plan_for(spec, np_)
        source += f'; np raised to {np_} to hold every arm'
    for arm, lv in p['live'].items():
        print(f'live {arm} {lv}')
    print(f'np {p["np"]}')
    print(f'ctx {p["ctx"]}')
    print(f'source {source}')
    return 0


def table_cmd(a):
    spec = load(a.arms_file)
    tok = dict((int(k), float(v)) for k, v in (x.split('=') for x in a.tok_s))
    for np_ in spec['candidates']:
        p = plan_for(spec, np_)
        if p is None:
            print(f'np {np_}: cannot hold {len(spec["arms"])} arms with one answer in flight each')
            continue
        line = f'np {np_}: live {p["live"]}, server -np {p["np"]} -c {p["ctx"]} (need {p["ctx_need"]})'
        if np_ in tok:
            _, longest = wall(spec, p['live'], tok[np_])
            line += f'; at {tok[np_]} tok/s total the longest arm {longest:.0f} min'
        print(line)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    lv = sub.add_parser('lives')
    lv.add_argument('--arms-file', required=True)
    lv.add_argument('--slots-file', default='')
    lv.add_argument('--arms', default='')
    lv.add_argument('--np', type=int, default=0)
    tb = sub.add_parser('table')
    tb.add_argument('--arms-file', required=True)
    tb.add_argument('--tok-s', nargs='*', default=[])
    a = ap.parse_args(argv)
    return lives_cmd(a) if a.cmd == 'lives' else table_cmd(a)


if __name__ == '__main__':
    sys.exit(main())
