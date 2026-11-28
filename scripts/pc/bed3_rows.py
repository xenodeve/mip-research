"""bed3_rows.py: the miss bed (bed 3) from the live records on this machine. CPU only; no model, no network.

Plan: docs/plans/2026-11-27-miss-bed-plan.md. Rules stated there and here before any row was chosen (AGENTS.md, "Test with the smallest
run that answers the question"; "Rows many agents replay are not a gate that stays clean"):

  pool     every answer on record of the build 4B NVFP4 W4A8 (PC layer, Colab L4), scored by the exact scorer where the rescore holds
           it (results/exact-score/rescore-2026-11-25.json, `rule_now`), else the record's `right`. A miss is wrong, `stuck` or
           `length`. The forks (one build continued by another machine) and the bf16 thinking-off arm are reported, never selected.
           Round 9's control is on the developer's PC; its ids come from results/decide-layer-r9 (control stuck, or wrong beside a
           General close), a partial list.
  part A1  (stack misses) a question a MIP stack arm (token-channel a/b, frozen10, p24, the L4 smokes) missed at least once.
  part A2  (control misses) a question a plain control missed at least once (session 3 m1's control; round 9's partial list),
           not already in A1.
  part B   (right answers, the trade-off) questions every answer on record got right with no close, not in A; drawn with
           random.Random('bed3-B-1128'): DM_B per DeepMind family in proportion to frozen10 (largest remainder), MATH_B from the pilot's
           level 1-4 rows that session 3 m1's control got right in every answer it finished.
  never    MATH-500 level 5 (the reserve; listed apart); any id in results/fresh-1127 (the final stage's unread rows); a question
           whose text and gold are not on this machine (listed apart: they need the developer's PC or the DeepMind tarball).

Writes: --out (rows with answers, outside the repository), --ids (ids, family, level, part, reach: the repository), and prints the
reach per mechanism, the power table and the cost. Every count names distinct questions and families.

  python -I scripts/pc/bed3_rows.py --s3m1 <extracted pc.partial>/pc_out/pilot --out ~/mip-work/bed3 --ids results/bed3/ids.json
"""
import argparse
import hashlib
import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc.question_read import read_exact  # noqa: E402

W = Path.home() / 'mip-work'
K = W / 'keep-2026-11-25'
DM_SRC = W / 'bed2-1126' / 'src' / 'dm-v1.0'
PC = '4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer'
L4 = '4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4'
SUFFIX = '\n\nGive the final answer as a single number in \\boxed{} at the end.'   # frozen_rows.SUFFIX, round 9's numeric modules
DM_B, MATH_B = 12, 6           # part B sizes, fixed before the draw (plan, "Part B")
SEED_B = 'bed3-B-1128'
NEAR = ('frozen10', 'p24', 'l4-')   # the Colab L4 CH runs, closest to BEST_STACK (letter count, rewind 2, question line)
L4_TOKS, L4_CU_PER_MTOK, PER_ANSWER_TOKS = 163.7, 3.95, 4.5   # session-3 plan 0b: L4 at 36 in flight; about 4.5 tok/s an answer


def stack_sources():
    tc = ROOT / 'results' / 'token-channel'
    out = [(f'token-channel/{s}/{a}', PC, tc / s / a, f'token-channel/{s}/{a}') for s in ('dev1', 'dev2', 'miss1') for a in 'ab']
    out += [(f'frozen10/{a}', L4, K / 'f10res/f10_full' / a, f'f10res/f10_full/{a}') for a in ('a', 'a2', 'a3')]
    out += [(f'p24/{a}', L4, K / 'p24res/p24_full' / a, f'p24res/p24_full/{a}') for a in 'abc']
    out += [('l4-smoke/s1', L4, K / 'l4-smoke-2026-11-25-1725/s1x/smoke_out/smoke', 's1x/smoke_out/smoke'),
            ('l4-smoke/s2', L4, K / 'l4-smoke-2026-11-25-1725/s2x/s2_out/smoke', 's2x/s2_out/smoke'),
            ('l4-session2/2', L4, K / 'l4-session2-20261125-2303/px/s2_out/smoke', None)]
    return out


def strip(q):
    parts = q.split('\n\n')
    while len(parts) > 1 and re.match(r'(Give|Put) the final answer', parts[-1].strip()):
        parts.pop()
    return '\n\n'.join(parts)


def family(q):
    return q.rsplit('-', 1)[0] if q.startswith('dm') else 'stdmath'


def texts(rescore):
    """id -> {question, answer}: the rescore, the row files, the token-channel prompts, MATH-500, and two DeepMind module files."""
    qt = {}
    for v in rescore.values():
        for x in v:
            q = x.get('question') or ''
            if q and not re.fullmatch(r'[\w#-]+', q):
                qt.setdefault(x['id'], dict(question=q, answer=x['gold']))
    for f in (K / 'f10res/f10_full/rows.jsonl', K / 'p24res/p24_full/rows.jsonl', W / 'l4-session3/pilot.jsonl',
              K / 'l4-smoke-2026-11-25-1725/s2_rows.jsonl', K / 'l4-session2-20261125-2303/s2_rows.jsonl'):
        if f.exists():
            for ln in f.read_text(encoding='utf-8').splitlines():
                if ln.strip():
                    r = json.loads(ln)
                    qt.setdefault(r['id'], dict(question=r['question'], answer=r['answer']))
    gold = {x['id']: x['gold'] for v in rescore.values() for x in v}
    tok = None
    for f in sorted((ROOT / 'results/token-channel').glob('*/*/ids.jsonl')):
        for ln in f.read_text(encoding='utf-8').splitlines():
            x = json.loads(ln) if ln.strip() else {}
            if not x or x['id'] in qt or 'prompt_ids' not in x:
                continue
            if tok is None:
                from tools.igc.stand_in_tokenizer import AutoTokenizer
                tok = AutoTokenizer.from_pretrained(str(K / 'q4b-tok'))
            p = tok.decode(x['prompt_ids']).split('<|im_start|>user\n', 1)[-1].split('<|im_end|>')[0]
            qt[x['id']] = dict(question=p, answer=gold.get(x['id']))
    math500 = {}
    for ln in (W / 'math500/test.jsonl').read_text(encoding='utf-8').splitlines():
        r = json.loads(ln)
        math500['stdmath-' + hashlib.sha256(r['problem'].encode('utf-8')).hexdigest()[:8]] = r
    modules = {'dm_mixed_longer': 'extrapolate__arithmetic__mixed_longer.txt',
               'dm_mul_div_longer': 'extrapolate__arithmetic__mul_div_multiple_longer.txt'}
    lines = {k: (DM_SRC / v).read_text(encoding='utf-8').splitlines() for k, v in modules.items() if (DM_SRC / v).exists()}
    return qt, math500, lines


def recover(q, qt, math500, lines):
    if q in qt and qt[q]['answer'] is not None:
        return qt[q]
    if q in math500:
        return dict(question=math500[q]['problem'], answer=math500[q]['answer'])
    fam, _, idx = q.rpartition('-')
    if fam in lines and idx.isdigit() and 2 * int(idx) + 1 < len(lines[fam]):
        i = int(idx)
        return dict(question=lines[fam][2 * i] + SUFFIX, answer=lines[fam][2 * i + 1], how='module file (round 9 prompt rule)')
    return None


def is_right(x):
    return x in (True, 'True', 'true', 1)


def build_pool(s3m1, rescore):
    pool = defaultdict(lambda: dict(answers=0, miss=0, stuck=0, length=0, closed_right=0, toks=[], runs=Counter(), miss_runs=Counter(),
                                    kind=set(), builds=set()))
    srcs = [(n, b, d, rk, 'stack') for n, b, d, rk in stack_sources()]
    if s3m1:
        for d in sorted(p for p in Path(s3m1).iterdir() if p.is_dir() and '.' not in p.name):
            srcs.append((f's3m1/{d.name}', L4, d, None, 'control' if d.name == 'control' else 's3m1-arm'))
    for name, build, d, rk, kind in srcs:
        if not (d / 'records.json').exists():
            continue
        now = {(x['id'], str(x['sample'])): bool(x['rule_now']) for x in rescore.get(rk, [])} if rk else {}
        for r in json.loads((d / 'records.json').read_text(encoding='utf-8')):
            q = r['id']
            right = now.get((q, str(r['sample'])), is_right(r.get('right')))
            kinds = {e.get('kind') for e in (r.get('events') or []) if isinstance(e, dict)}
            s = pool[(kind, q)]
            s['answers'] += 1
            s['runs'][name] += 1
            s['builds'].add(build)
            s['toks'].append(int(r.get('tokens') or 0))
            m = (not right) or r.get('finish') in ('stuck', 'length')
            s['miss'] += m
            s['stuck'] += r.get('finish') == 'stuck'
            s['length'] += r.get('finish') == 'length'
            s['closed_right'] += bool(right and kinds & {'loop close', 'answer close', 'answer rewind'})
            if m:
                s['miss_runs'][name] += 1
    return pool


def r9_partial():
    """Round 9's control (4B NVFP4 W4A8 · llama.cpp · PC layer), per question: the answers (of 2 seeds) it ended `stuck`, and those
    it got wrong where a General arm closed (the only control answers on this machine; the rest of round 9 is on the PC)."""
    stuck, wrong = defaultdict(set), defaultdict(set)
    for x in json.loads((ROOT / 'results/decide-layer-r9/sim-v1.json').read_text(encoding='utf-8'))['control']:
        stuck[x['key'].split('#')[0]].add(x['key'])
    for x in json.loads((ROOT / 'results/decide-layer-r9/r9_closes.json').read_text(encoding='utf-8')):
        if x.get('ctrl_rule') is False:
            wrong[x['key'].split('#')[0]].add(x['key'])
    return {q: dict(stuck=len(stuck[q]), miss=len(stuck[q] | wrong[q])) for q in set(stuck) | set(wrong)}


def min_wins(n, alpha=0.05):
    """The smallest k with P(X >= k | n, 1/2) < alpha and k - (n - k) >= 2 (select_best.py's rule), or None."""
    for k in range(n + 1):
        tail = sum(math.comb(n, j) for j in range(k, n + 1)) / 2 ** n
        if tail < alpha and 2 * k - n >= 2:
            return k, tail
    return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--s3m1', default='', help="session 3 m1's pilot folder (extracted pc.partial), for its control")
    ap.add_argument('--out', default=str(W / 'bed3'))
    ap.add_argument('--ids', default=str(ROOT / 'results' / 'bed3' / 'ids.json'))
    a = ap.parse_args(argv)
    rescore = json.loads((ROOT / 'results/exact-score/rescore-2026-11-25.json').read_text(encoding='utf-8'))
    wa = json.loads((ROOT / 'results/wrong-answers/2026-11-25.json').read_text(encoding='utf-8'))
    reach_q, cls_q = defaultdict(set), defaultdict(set)
    for x in wa['answers']:
        reach_q[x['qid']].update((x.get('reach') or {}).keys())
        cls_q[x['qid']].add(x.get('cls'))
    qt, math500, lines = texts(rescore)
    fresh = {x['id'] for k in ('math', 'dm') for x in json.loads((ROOT / 'results/fresh-1127/ids.json').read_text(encoding='utf-8'))[k]}
    pool = build_pool(a.s3m1, rescore)
    r9 = r9_partial()

    def level(q):
        return math500[q].get('level') if q in math500 else None

    def fixed(t):
        try:
            return read_exact(strip(t['question'])) is not None
        except Exception:   # noqa: BLE001
            return None

    stack_q = {q for (k, q), s in pool.items() if k == 'stack'}
    a1, a2, held, l5 = {}, {}, [], set()
    for (k, q), s in sorted(pool.items()):
        if k == 'stack' and s['miss']:
            a1[q] = s
    ctrl_miss = {q: dict(src='s3m1 control', **{'stuck': s['stuck'], 'miss': s['miss']}) for (k, q), s in pool.items()
                 if k == 'control' and s['miss']}
    for q, c in r9.items():
        ctrl_miss.setdefault(q, dict(src='round 9 control (partial list)', **c))
    for q, c in sorted(ctrl_miss.items()):
        if q not in a1:
            a2[q] = c
    rows, ids = [], []
    for part, group in (('A1', a1), ('A2', a2)):
        for q in sorted(group):
            if level(q) == 5:
                l5.add(q)
                continue
            if q in fresh:
                continue
            t = recover(q, qt, math500, lines)
            if t is None:
                held.append((part, q))
                continue
            s = pool.get(('stack', q))
            reach = sorted(reach_q.get(q, ()))
            rows.append(dict(id=q, suite='stdmath' if q.startswith('stdmath') else 'arith', group=family(q), question=t['question'],
                             answer=str(t['answer']), part=part))
            ids.append(dict(id=q, family=family(q), level=level(q), part=part, fixed=fixed(t), reach=reach,
                            cls=sorted(c for c in cls_q.get(q, ()) if c),
                            stack_answers=s['answers'] if s else 0, stack_miss=s['miss'] if s else 0,
                            near_answers=sum(v for k, v in s['runs'].items() if k.startswith(NEAR)) if s else 0,
                            near_miss=sum(v for k, v in s['miss_runs'].items() if k.startswith(NEAR)) if s else 0,
                            stack_tokens=round(sum(s['toks']) / len(s['toks'])) if s else None,
                            control=group[q] if part == 'A2' else ctrl_miss.get(q), text_from=t.get('how', 'records')))
    # part B: right in every answer on record, no close, not in A; seeded, fixed sizes
    in_a = {r['id'] for r in rows} | l5 | {q for _, q in held}
    b_dm = defaultdict(list)
    for (k, q), s in sorted(pool.items()):
        if k == 'stack' and q.startswith('dm') and not s['miss'] and not s['closed_right'] and q not in in_a and q not in fresh:
            b_dm[family(q)].append(q)
    f10 = Counter(family(q) for (k, q), s in pool.items() if k == 'stack' and any(n.startswith('frozen10') for n in s['runs']))
    tot = sum(f10.values())
    quota = {f: DM_B * c // tot for f, c in f10.items()}
    for f, _ in sorted(f10.items(), key=lambda kv: -(DM_B * kv[1] / tot - DM_B * kv[1] // tot)):
        if sum(quota.values()) < DM_B:
            quota[f] += 1
    rnd = random.Random(SEED_B)
    pick_b = []
    print('part B quota (DeepMind, largest remainder; ties in dict order: frozen10 family counts, sorted stable):', dict(quota),
          'candidates', {f: len(v) for f, v in b_dm.items()})
    for f in sorted(quota):
        cand = sorted(b_dm.get(f, []))
        pick_b += rnd.sample(cand, min(quota[f], len(cand)))
    b_math = sorted(q for (k, q), s in pool.items() if k == 'control' and not s['miss'] and q not in in_a and q not in fresh
                    and (level(q) or 9) <= 4)
    pick_b += rnd.sample(b_math, min(MATH_B, len(b_math)))
    for q in pick_b:
        t = recover(q, qt, math500, lines)
        s = pool.get(('stack', q)) or pool.get(('control', q))
        rows.append(dict(id=q, suite='stdmath' if q.startswith('stdmath') else 'arith', group=family(q), question=t['question'],
                         answer=str(t['answer']), part='B'))
        ids.append(dict(id=q, family=family(q), level=level(q), part='B', fixed=fixed(t), reach=[], cls=[],
                        stack_answers=s['answers'], stack_miss=0, stack_tokens=round(sum(s['toks']) / len(s['toks'])),
                        control=None, text_from='records'))

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
    for part in ('A1', 'A2', 'B'):
        (out / f'rows-{part}.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows if r['part'] == part),
                                                encoding='utf-8')
    by_id = {x['id']: x for x in ids}

    # reach per mechanism (session 3's arms), on part A; each rule stated in the plan
    def fams(qs):
        return dict(Counter(family(q) for q in qs))
    a1_ids = [x['id'] for x in ids if x['part'] == 'A1']
    a2_ids = [x['id'] for x in ids if x['part'] == 'A2']
    mech = [
        ('stack (vs control)', [x['id'] for x in ids if x['part'] in ('A1', 'A2') and (x['control'] or {}).get('stuck')],
         'a control miss that is a stuck loop (the loop and answer closes act there)'),
        ('st-closing-line (I6)', [q for q in a1_ids if 'I6' in by_id[q]['reach']], "T13 reach 'I6'"),
        ('st-verified-close', [q for q in a1_ids if 'verified-close' in by_id[q]['reach']], "T13 reach 'verified-close'"),
        ('st-factor-fact (L5/G5)', [q for q in a1_ids if 'L5/G5' in by_id[q]['reach']], "T13 reach 'L5/G5'"),
        ('st-loop-trim', [q for q in a1_ids if 5 in by_id[q]['cls']], 'T13 class 5 (the answer follows a close)'),
        ('--verified-candidate-close (bx-vcc; in best)', [q for q in a1_ids if 'L3' in by_id[q]['reach']],
         "T13 reach 'L3' (superseded by G12)"),
        ('--wrong-path check/fact/silent (bx-wp-*; check in best)', [q for q in a1_ids if {'D2', 'D8'} & set(by_id[q]['reach'])],
         "T13 reach 'D2'/'D8'"),
        ('--system-route (bx-route, best-route)', [q for q in a1_ids if by_id[q]['fixed']],
         'route (a): one fixed computation read exactly (route_reach: every fixed DM question on record)'),
        ('st-stream-act, st-glued-equals, st-two-eval, st-relation-put, st-suppress-wrong', [],
         'T13: 0 (stream detectors, two evaluators); relation-put / suppress-wrong / glued-equals: no wrong answer on record they reach'),
        ('convention, convsys, tool, fence, open, open-cr (MATH points)',
         [q for q in a1_ids + a2_ids if q.startswith('stdmath') and ({6} & set(by_id[q]['cls']) or 'G1' in by_id[q]['reach'])],
         'a MATH level 1-4 miss of method or reading (class 6) or G1: none on record outside level 5'),
    ]
    print(f'pool (stack arms): {len(stack_q)} questions; part A1 {len(a1_ids)} q {fams(a1_ids)}; part A2 {len(a2_ids)} q {fams(a2_ids)}; '
          f'part B {len(pick_b)} q {fams(pick_b)}')
    print('level 5 kept out:', sorted(l5))
    print('text or gold not on this machine (need the PC or the tarball):', held)
    print('one fixed computation (read_exact): A1', sum(1 for q in a1_ids if by_id[q]['fixed']), 'of', len(a1_ids), '; A2',
          sum(1 for q in a2_ids if by_id[q]['fixed']), 'of', len(a2_ids), '; B', sum(1 for q in pick_b if by_id[q]['fixed']), 'of', len(pick_b))
    print('\nreach on part A (distinct questions, families):')
    reach_out = []
    for name, qs, rule in mech:
        print(f'  {name}: {len(qs)} q {fams(qs)}  [{rule}]')
        reach_out.append(dict(mechanism=name, questions=sorted(qs), families=fams(qs), rule=rule))
    print('\nper question (A): id part family fixed stack misses/answers tokens reach cls control')
    for x in ids:
        if x['part'] != 'B':
            print(f"  {x['id']:26s} {x['part']} {'fx' if x['fixed'] else '--'} {x['stack_miss']}/{x['stack_answers']} "
                  f"{x['stack_tokens']} {x['reach']} {x['cls']} {x['control']}")
    print('\nsign test, one-sided p < 0.05 and a lead >= 2 (select_best.py): discordant n -> wins needed')
    power = {n: min_wins(n) for n in range(5, 41)}
    print('  ' + ', '.join(f'{n}:{k}' for n, (k, _) in power.items() if n in (5, 6, 8, 10, 12, 15, 16, 20, 25, 30, 40)))
    # A1 by where the miss happened: the near-current stack (Colab L4 CH runs: frozen10, p24, the L4 smokes, which carry
    # --letter-count, --answer-rewind 2, --question-line like BEST_STACK) or only the older token-channel arms (PC layer; no letter
    # count, no rewind, no question line).
    print('\nA1 by where the stack missed: id near-current misses/answers, token-channel misses/answers')
    for q in a1_ids:
        x = by_id[q]
        print(f"  {q:26s} near {x['near_miss']}/{x['near_answers']}  token-channel {x['stack_miss'] - x['near_miss']}/"
              f"{x['stack_answers'] - x['near_answers']}")

    def p_of(x):
        """The stack's miss share on a question, smoothed (m + 1) / (n + 2): from the near-current runs where it ran there, else all."""
        if x['near_answers']:
            return (x['near_miss'] + 1) / (x['near_answers'] + 2)
        return (x['stack_miss'] + 1) / (x['stack_answers'] + 2)

    need_cache = {}

    def p_pass(ps, f, seeds, reps=20000, rnd=random.Random('bed3-power')):
        """The chance select_best.py's rule passes: each (question, seed) pair draws the stack's miss (p) and the arm's miss (p (1 - f)),
        independently; a win is stack wrong and arm right, a loss the other way."""
        ok = 0
        for _ in range(reps):
            w = l = 0
            for p in ps:
                for _s in range(seeds):
                    sm, am = rnd.random() < p, rnd.random() < p * (1 - f)
                    w += sm and not am
                    l += am and not sm
            n = w + l
            if n >= 5:
                if n not in need_cache:
                    need_cache[n] = min_wins(n)[0]
                ok += w >= need_cache[n]
        return ok / reps
    print('\nchance to pass on A1 (simulated, 20,000 runs; f = share of the stack misses the point fixes; p from the near-current runs)')
    for name, qs, _ in mech[1:8]:
        if len(qs) < 2:
            continue
        ps = [p_of(by_id[q]) for q in qs]
        print(f'  {name} ({len(qs)} q): ' + '; '.join(f'f={f}: 2 seeds {p_pass(ps, f, 2, 5000):.2f}, 4 seeds {p_pass(ps, f, 4, 5000):.2f}'
                                                     for f in (0.3, 0.5, 0.8)))
    near_ps = sorted(p_of(by_id[q]) for q in a1_ids if by_id[q]['near_answers'])
    print('\nclaim slice: selected questions needed for an 80 % chance to pass, 2 seeds, p drawn from A1 near-current shares', near_ps)
    rq = random.Random('bed3-claim')
    for f in (0.3, 0.5, 0.8):
        need = None
        for nq in range(10, 101, 5):
            if p_pass([rq.choice(near_ps) for _ in range(nq)], f, 2, 2000) >= 0.8:
                need = nq
                break
        print(f'  f={f}: {need} questions')
    # cost: tokens per answer from the records (the stack's mean on the question, else its family's mean in frozen10), the same for
    # every arm (an assumption: control stuck answers end at the stuck check, longer; closes add tokens); arms per part as the plan
    fam_tok = defaultdict(list)
    for (k, q), s in pool.items():
        if k == 'stack' and any(n.startswith('frozen10') for n in s['runs']):
            fam_tok[family(q)] += s['toks']
    fam_mean = {f: sum(v) / len(v) for f, v in fam_tok.items()}
    math_tok = [t for (k, q), s in pool.items() if k == 'control' for t in s['toks']]
    arms = {'A1': 7, 'A2': 2, 'B': 7}
    total = 0
    for part in ('A1', 'A2', 'B'):
        toks = 0
        for x in ids:
            if x['part'] != part:
                continue
            t = x['stack_tokens'] or (sum(math_tok) / len(math_tok) if x['id'].startswith('stdmath') else fam_mean.get(x['family'], 12000))
            toks += t * 2 * arms[part]
        total += toks
        print(f'cost {part}: {arms[part]} arms x 2 seeds: {toks / 1e6:.2f}M tokens')
    print(f'cost total {total / 1e6:.2f}M tokens: {total / 1e6 * L4_CU_PER_MTOK:.1f} CU, {total / L4_TOKS / 60:.0f} min on one L4 at 36 in flight '
          f'({total / L4_TOKS / 3600:.1f} h); the longest answer on record in A1 '
          f'{max(t for x in ids for (k, q), s in pool.items() if k == "stack" and q == x["id"] for t in s["toks"])} tokens '
          f'= {max(t for x in ids for (k, q), s in pool.items() if k == "stack" and q == x["id"] for t in s["toks"]) / PER_ANSWER_TOKS / 60:.0f} min at {PER_ANSWER_TOKS} tok/s')
    ids_doc = dict(date='2026-11-27', plan='docs/plans/2026-11-27-miss-bed-plan.md', seed_b=SEED_B, rows=ids, reach=reach_out,
                   level5_out=sorted(l5), not_here=[dict(part=p, id=q) for p, q in held],
                   power={n: dict(wins=k, p=round(t, 4)) for n, (k, t) in power.items()})
    Path(a.ids).parent.mkdir(parents=True, exist_ok=True)
    Path(a.ids).write_text(json.dumps(ids_doc, indent=1, ensure_ascii=False), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
