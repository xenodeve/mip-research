"""reader_wire_replay.py: the readers of 2026-11-25 as wired into the runner, replayed on the stored answers (simulation, CPU only).

Every stored answer of results/token-channel (dev1, dev2, miss1; arms a and b; 4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer; development
rows; 144 answers) is fed token by token through the wired code itself, as the channel's service is fed (software's spans as context,
the model's tokens as new; the stored events, so a value the channel steered is known as software's):
- --closed-equation: stream_readers.ClosedEquationReader in a Stream; every step back it would ask for;
- --algorithm-track: stream_readers.TrackerReader in the same Stream (every fact it would offer), and at every operator token of the
  thinking (mip_planner.tracker_triggers) the planner's _tracker_value with that tracker (every number it would steer);
- --repetend: the planner at every `=` of the thinking, in order (the echo guard carried), with --repetend on: every plan that gains
  the repeating notations.
Each value is checked again here with plain Python integers and Fraction (not with mathexpr or the readers' own solving). A replay
shows where a mechanism would act on the text as the model wrote it; after a step back live, the text that follows is the model's
again, so only the first act of an answer is on text the live run would have, and the others are listed as such.
--steer-needed needs the distribution with each ask (S1), which no stored answer has: not replayed.

python scripts/pc/reader_wire_replay.py [--out results/token-channel/reader-wire-replay.txt] [--gguf PATH]
"""
import argparse
import inspect
import json
import re
import sys
from collections import Counter
from fractions import Fraction
from math import gcd, isqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(1, str(Path(__file__).resolve().parent))
from tools.igc import tir4b  # noqa: E402
from tools.igc.mip_planner import Planner, tracker_triggers  # noqa: E402
from tools.igc.stream_detect import Stream  # noqa: E402
from tools.igc.stream_readers import readers  # noqa: E402
from tools.igc.token_trie import vocab_pieces  # noqa: E402
import gguf_tok  # noqa: E402

RUNS = [(d, a) for d in ('dev1', 'dev2', 'miss1') for a in ('a', 'b')]


# ---- the independent checks ------------------------------------------------------------------------------------------------------
def is_prime(n):
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):   # deterministic below 3.3e24
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def check_closed(info):
    """The act's equation with the stepped number replaced by software's value, checked with Python integers."""
    nums = dict(info['numbers'])
    nums[info['role']] = int(info['right'].replace(',', ''))
    form, n = info['form'], nums['N']
    if form in ('factor pair', 'product', 'factorization'):
        prod, k = 1, 1
        while f'factor {k}' in nums:
            prod *= nums[f'factor {k}'] ** nums.get(f'exponent {k}', 1)
            k += 1
        ok = prod == n
        if form == 'factorization':
            ok = ok and all(is_prime(nums[f'factor {j}']) for j in range(1, k))
        return ok
    if form == 'factor pair (quotient)':
        return n == nums['divisor'] * nums['quotient']
    if form == 'division (rem)':
        d = nums['divisor']
        return n == d * nums['quotient'] + nums['remainder'] and 0 <= nums['remainder'] < abs(d)
    if form == 'division':
        a, b, r = nums['factor 1'], nums['factor 2'], nums['remainder']
        return n == a * b + r and 0 <= r < max(abs(a), abs(b))
    return None


def check_fact(n, fact):
    """`$N$ is prime.` or `$N = p^{e} \\times ...$.` (and `$\\gcd(a, b) = g$`), checked with Python integers."""
    ok = True
    m = re.search(r'\$(\d+) = ([^$]+)\$', fact)
    if m:
        prod = 1
        for part in m.group(2).split('\\times'):
            pm = re.fullmatch(r'\s*(\d+)(?:\^\{(\d+)\})?\s*', part)
            p, e = int(pm.group(1)), int(pm.group(2) or 1)
            ok = ok and is_prime(p)
            prod *= p ** e
        ok = ok and prod == n and int(m.group(1)) == n
    elif re.search(r'\$(\d+)\$ is prime', fact):
        ok = is_prime(n)
    else:
        return False
    g = re.search(r'\\gcd\((\d+), (\d+)\) = (\d+)', fact)
    if g:
        ok = ok and gcd(int(g.group(1)), int(g.group(2))) == int(g.group(3))
    return ok


def check_step(exp, how, value):
    """A tracker value: the expected step's q and r are those of divmod(N, d), and the value is the one the position asks."""
    n, d, q, r = exp['N'], exp['d'], exp['q'], exp['r']
    if divmod(n, d) != (q, r):
        return False
    return int(value) == r if how == 'remainder' else int(value) in (q, d)


def frac_of(spelling):
    """The value of a decimal spelling (`0.1\\overline{6}`, `0.1(6)`, `0.1\\dot{6}`) as a Fraction; None for a cut `...`."""
    s = spelling.strip()
    neg = s.startswith('-')
    s = s.lstrip('-')
    whole, _, frac = s.partition('.')
    m = (re.fullmatch(r'(\d*)\\overline\{(\d+)\}', frac) or re.fullmatch(r'(\d*)\((\d+)\)', frac))
    if m:
        pre, rep = m.group(1), m.group(2)
    else:
        m = re.fullmatch(r'(\d*)\\dot\{(\d)\}(?:(\d*)\\dot\{(\d)\})?', frac)
        if not m:
            return None
        pre, rep = m.group(1), m.group(2) + ((m.group(3) or '') + m.group(4) if m.group(4) else '')
    v = Fraction(int(whole)) + (Fraction(int(pre), 10 ** len(pre)) if pre else 0) + Fraction(int(rep), (10 ** len(rep) - 1) * 10 ** len(pre))
    return -v if neg else v


def digits_of(p, q, k):
    """The first k digits after the point of |p/q|, by long division in Python integers."""
    x = abs(Fraction(p, q))
    r, out = x.numerator % x.denominator, ''
    for _ in range(k):
        r *= 10
        out += str(r // x.denominator)
        r %= x.denominator
    return out


def check_cut(p, q, spelling):
    m = re.fullmatch(r'\s*(-?)(\d+)\.(\d+)\.\.\.', spelling)
    x = Fraction(p, q)
    return bool(m) and (m.group(1) == '-') == (x < 0) and int(m.group(2)) == abs(x.numerator) // x.denominator \
        and m.group(3) == digits_of(p, q, len(m.group(3)))


def next_number(text):
    m = re.match(r'\s*(-?\d+)', text)
    return int(m.group(1)) if m else None


# ---- the replay --------------------------------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(ROOT / 'results' / 'token-channel' / 'reader-wire-replay.txt'))
    ap.add_argument('--gguf', default='D:/models/qwen36/Qwen3.6-35B-A3B-NVFP4.gguf')
    ap.add_argument('--two-evaluators', choices=('lenient', 'strict'), help='the readers with --two-evaluators on (I9)')
    ap.add_argument('--run', action='append', default=[],
                    help='LABEL=DIR: another run with records.json and ids.jsonl (the L4 smoke) in place of the stored token-channel runs')
    a = ap.parse_args()
    runs = [(lbl, Path(d)) for lbl, d in (x.split('=', 1) for x in a.run)] or \
        [(f'{d}/{n}', ROOT / 'results' / 'token-channel' / d / n) for d, n in RUNS]
    tok, how = gguf_tok.load(gguf=a.gguf)
    ids = tir4b.Ids(tok, [tok.convert_tokens_to_ids('<|endoftext|>')])
    pieces = vocab_pieces(tok)
    ops = tracker_triggers(pieces)
    takes = set(inspect.signature(tir4b.Arm.__init__).parameters) - {'self'}
    c = Counter()
    counts = {'closed_equation': Counter(), 'algorithm_track': Counter()}
    acts, facts, values, reps = [], [], [], []
    answers = right_answers = 0
    for label, run in runs:
        armj = json.loads((run / 'arm.json').read_text(encoding='utf-8'))
        armj.update(closed_equation=True, algorithm_track=True, repetend=True, channel=True)
        if a.two_evaluators:
            armj.update(two_evaluators=a.two_evaluators)
        arm = tir4b.Arm(**{k: v for k, v in armj.items() if k in takes})
        recs = {(r['id'], r['sample']): r for r in json.loads((run / 'records.json').read_text(encoding='utf-8'))}
        for line in (run / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            x = json.loads(line)
            rec = recs[(x['id'], x['sample'])]
            right = rec['right'] in (True, 'True', 1)
            answers += 1
            right_answers += right
            prompt = tok.decode(x['prompt_ids'])
            question = prompt.split('<|im_start|>user\n')[-1].split('<|im_end|>')[0]
            row = dict(id=x['id'], suite='arith', question=question, answer=rec.get('answer'))
            out_ids, spans = x['out_ids'], x.get('spans') or []
            inside = set()
            for s, e, _ in spans:
                inside.update(range(s, e))
            r = tir4b.Rollout(row, x['sample'], x['prompt_ids'], arm, ids, tok, seed=1)
            r.events = [e for e in rec.get('events', ()) if e.get('kind') == 'steered value']   # software's steered values
            p = Planner(r, pieces)
            st = Stream(ids.lines, ids.think_close, readers(r, closed=True, track=True), decode=tok.decode)
            tag = f"{label} {x['id']}#{x['sample']}"
            n_act = 0
            for i, t in enumerate(out_ids):
                new = i not in inside
                thinking = st.phase == 'think'
                for f in st._enter(t, new):
                    n_act += 1
                    item = dict(tag=tag, at=i, first=n_act == 1, by=f.detector, steer=f.detail['steer'], finished=right, **f.detail['info'])
                    (acts if f.detector == 'closed_equation' else facts).append(item)
                if not new or not thinking or t == ids.think_close:
                    continue
                if t in ops:
                    r.out = out_ids[:i + 1]
                    exp = [e.next for e in r.algo_tracker.expect() if e.kind in ('euclid', 'long division')]
                    plan = p._tracker_value(r.text())
                    if plan is not None:
                        wrote = next_number(tok.decode(out_ids[i + 1:i + 16]))
                        hw = plan.expr.split(':')[0].split(' ')[-1]
                        n0 = int(re.search(r'(\d+)\s*(?:=|\\div|÷|/)', plan.expr.split(': ', 1)[1]).group(1))
                        e0 = next(e for e in exp if e['N'] == n0)
                        values.append(dict(tag=tag, finished=right, at=i, value=plan.value, expr=plan.expr, wrote=wrote,
                                           ok=check_step(e0, 'remainder' if hw == 'remainder' else 'factor', plan.value),
                                           line=r.text()[r.text().rfind('\n') + 1:][-120:]))
                if t in ids.equals:
                    r.out = out_ids[:i + 1]
                    r.spans = [[s, e, k] for s, e, k in spans if e <= i + 1]
                    plan = p.on_trigger(r.text(), 'think')
                    if plan is not None and plan.alts:
                        q_at = re.search(r'(\d+)\s*(?:/|÷|\\div)\s*(\d+)\s*=$|\\[dt]?frac\{(\d+)\}\{(\d+)\}\s*=$', r.text().rstrip())
                        pp, qq = (int(q_at.group(1)), int(q_at.group(2))) if q_at.group(1) else (int(q_at.group(3)), int(q_at.group(4)))
                        if re.search(r'-\s*(?:\\[dt]?frac\{\d+\}\{\d+\}|\d+\s*(?:/|÷|\\div)\s*\d+)\s*=$', r.text().rstrip()[-60:]):
                            pp = -pp
                        checks = [check_cut(pp, qq, s) if s.strip().endswith('...') else frac_of(s) == Fraction(pp, qq)
                                  for s in plan.alts]
                        after = tok.decode(out_ids[i + 1:i + 40])
                        reps.append(dict(tag=tag, finished=right, at=i, pq=f'{pp}/{qq}', alts=list(plan.alts), ok=all(checks),
                                         wrote=after[:40], wrote_alt=next((s for s in plan.alts if after.startswith(s)), None)))
            for det in st.detectors:
                counts[det.name].update(det.reader_counts)
    lines = [f'reader wire replay (2026-11-25): the wired readers on the stored answers; tokenizer: {how}',
             '(4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer; results/token-channel dev1, dev2, miss1, arms a and b; development rows; CPU)',
             f'answers {answers} ({right_answers} finished right, {answers - right_answers} wrong)'
             + (f'; --two-evaluators {a.two_evaluators}' if a.two_evaluators else ''), '']
    lines.append('== --closed-equation (ClosedEquationReader in the Stream)')
    lines += [f'  {k}: {v}' for k, v in sorted(counts['closed_equation'].items())]
    for k, sub in (('acts', acts),):
        on_r = sum(x['finished'] for x in sub)
        okc = Counter('right' if check_closed(x) else 'WRONG' for x in sub)
        lines.append(f'  {k}: {len(sub)} (first in its answer {sum(x["first"] for x in sub)}); on answers that finished right '
                     f'{on_r}, wrong {len(sub) - on_r}; values by the independent check: {dict(okc)}')
    for x in acts:
        lines.append(f"   ACT {x['tag']} {'R' if x['finished'] else 'W'} tok {x['at']} [{x['form']}/{x['basis']}] {x['role']} "
                     f"{x['wrong']} -> {x['right']} | steer {x['steer'][0]!r} | {x['line'][:160]}")
    lines += ['', '== --algorithm-track: facts (TrackerReader in the Stream)']
    lines += [f'  {k}: {v}' for k, v in sorted(counts['algorithm_track'].items())]
    on_r = sum(x['finished'] for x in facts)
    okc = Counter('right' if check_fact(x['n'], x['fact']) else 'WRONG' for x in facts)
    lines.append(f'  facts offered: {len(facts)} (distinct N {len({x["n"] for x in facts})}); on answers that finished right {on_r}, '
                 f'wrong {len(facts) - on_r}; facts by the independent check: {dict(okc)}')
    for x in facts:
        lines.append(f"   FACT {x['tag']} {'R' if x['finished'] else 'W'} tok {x['at']} N {x['n']} divisors {x['divisors']} "
                     f"-> {x['fact']} | {x['line'][:120]}")
    lines += ['', '== --algorithm-track: step numbers (Planner._tracker_value at an operator)']
    on_r = sum(x['finished'] for x in values)
    okc = Counter('right' if x['ok'] else 'WRONG' for x in values)
    same = sum(x['wrote'] is not None and str(x['wrote']) == x['value'] for x in values)
    lines.append(f'  plans: {len(values)}; on answers that finished right {on_r}, wrong {len(values) - on_r}; values by the independent '
                 f'check: {dict(okc)}; the model then wrote the same number {same}, another {sum(x["wrote"] is not None for x in values) - same}, '
                 f'no number {sum(x["wrote"] is None for x in values)}')
    for x in values:
        lines.append(f"   VALUE {x['tag']} {'R' if x['finished'] else 'W'} tok {x['at']} {x['expr']} -> {x['value']} (model wrote "
                     f"{x['wrote']}) | {x['line']}")
    lines += ['', '== --repetend (the planner at every `=` of the thinking, in order)']
    on_r = sum(x['finished'] for x in reps)
    okc = Counter('right' if x['ok'] else 'WRONG' for x in reps)
    lines.append(f'  plans with the repeating notations: {len(reps)}; on answers that finished right {on_r}, wrong {len(reps) - on_r}; '
                 f'every spelling equal to p/q by the independent check: {dict(okc)}; the model then wrote: '
                 f'{dict(Counter(x["wrote_alt"] or "none of them" for x in reps))}')
    for x in reps:
        lines.append(f"   REP {x['tag']} {'R' if x['finished'] else 'W'} tok {x['at']} {x['pq']} {x['alts']} | model: {x['wrote']!r}")
    Path(a.out).write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(ln for ln in lines if not ln.startswith('   ')))


if __name__ == '__main__':
    main()
