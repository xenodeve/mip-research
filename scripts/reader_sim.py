"""Simulation of the three readers of 2026-11-25 on stored development answers (master plan D8, S6/L5, I2).

python scripts/reader_sim.py [--out FILE] [--show N]

Reads results/token-channel/{dev1,dev2,miss1}/{a,b}/records.json (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer; thinking is the text before
`</think>`). These are development rows: the simulation finds bugs and counts where a reader would act; it never sets a rule.

For each reader: the places it would act, split by answers that finished right and wrong, and every act listed with its line so each
can be read. The question's numbers come from the prompt's digit tokens (Qwen's ids 15-24 are the digits 0-9, one digit per token).

- closed_equation (D8): every finished line of the thinking; `known` = the ESTABLISHED numbers (closed_equation.Ledger: the question's
  integers, results of lines verified true from established numbers, values software steered or put once the text writes them); a
  number the model merely wrote is not established (the fault T13 found, 2026-11-25). The policy acts (changes_conclusion) are listed.
- algorithm_track (S6/L5): one tracker per answer fed line by line; an act is a line whose numbers the tracker knew before it was written
  and the model wrote otherwise (the tracker's value is checked again here with Python's divmod).
- repeating_decimal (I2): every place the thinking writes `p/q = <decimal>` (also `\\div`, `÷`, `\\frac{p}{q}`) for integers p, q, with
  the decimal's digits read: where the written digits leave the true expansion, and where a repeating notation is written.
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from tools.igc.closed_equation import Ledger, changes_conclusion, check_line, integers_in  # noqa: E402

SPLITS = ('dev1', 'dev2', 'miss1')
DIGIT_IDS = {15 + k: str(k) for k in range(10)}


def records():
    for sp in SPLITS:
        for arm in ('a', 'b'):
            ids = {}
            idp = REPO / 'results/token-channel' / sp / arm / 'ids.jsonl'
            if idp.exists():
                for ln in idp.read_text(encoding='utf-8').splitlines():
                    j = json.loads(ln)
                    ids[(j['id'], str(j['sample']))] = j.get('prompt_ids', [])
            for r in json.loads((REPO / 'results/token-channel' / sp / arm / 'records.json').read_text(encoding='utf-8')):
                r['_tag'] = f'{sp}/{arm}'
                r['_prompt_ints'] = prompt_ints(ids.get((r['id'], str(r['sample'])), []))
                yield r


def prompt_ints(prompt_ids):
    out, cur = set(), ''
    for t in prompt_ids + [-1]:
        if t in DIGIT_IDS:
            cur += DIGIT_IDS[t]
        elif cur:
            out.add(int(cur))
            cur = ''
    return out


def is_right(r):
    return r['right'] in (True, 'True', 'true', 1)


def sim_closed(recs, show):
    c = Counter()
    acts, other, policy = [], [], []
    by_form = Counter()
    for r in recs:
        right = is_right(r)
        think = r['text'].split('</think>')[0]
        ledger = Ledger('')
        ledger.add(r['_prompt_ints'])
        steered = set()
        for e in r.get('events') or ():
            if e.get('kind') in ('steered value', 'inline value', 'question value') and not e.get('dropped') and e.get('done', True):
                steered |= integers_in(str(e.get('value') or ''))
        lines = think.split('\n')
        prev = ''
        for at, ln in enumerate(lines):
            known = ledger.known()
            vs = check_line(ln, known, before=prev) if '=' in ln else []
            ledger.feed(ln, vs if '=' in ln else None)
            ledger.add(integers_in(ln) & steered)   # a value software put, once the text writes it
            if '=' in ln:
                for v in vs:
                    c[f'units {v.status}'] += 1
                    by_form[(v.form, v.status)] += 1
                    if v.status == 'false':
                        if v.step_back is not None:
                            c['acts, answer right' if right else 'acts, answer wrong'] += 1
                            if changes_conclusion(v):
                                c['policy acts (changes_conclusion)'] += 1
                                policy.append((r['_tag'], r['id'], r['sample'], right, ln.strip(), v))
                            by_form[(v.form, 'act ' + v.step_back.basis)] += 1
                            acts.append((r['_tag'], r['id'], r['sample'], right, ln.strip(), v))
                            c['  of them read through a trailing `No`' if NO_AFTER.search(ln[v.span[1]:]) else '  of them with no `No`'] += 1
                            c['  next line: ' + next_line(lines, at, v)] += 1
                        elif v.candidates:
                            c['false, ambiguous'] += 1
                            other.append((r['_tag'], r['id'], r['sample'], right, ln.strip(), v))
                        else:
                            c['false, no single number'] += 1
                            other.append((r['_tag'], r['id'], r['sample'], right, ln.strip(), v))
            if ln.strip():
                prev = ln
    print('== closed_equation (D8)')
    for k in sorted(c):
        print(f'  {k:32} {c[k]}')
    print('  by form:')
    for k in sorted(by_form, key=str):
        print(f'    {str(k):48} {by_form[k]}')
    check = Counter()
    for _, _, _, right, ln, v in acts:
        check[recheck(v)] += 1
    print('  acts whose value is right when checked again:', dict(check))
    distinct = Counter(a[4] for a in acts)
    print(f'  distinct act lines: {len(distinct)}; by question:', Counter(a[1] for a in acts).most_common())
    print(f'  policy acts: {len(policy)} on {len({(a[0], a[1], a[2]) for a in policy})} answers, '
          f'{len({a[1] for a in policy})} distinct questions; values {dict(Counter(recheck(a[5]) for a in policy))}')
    for tag, i, s, right, ln, v in policy:
        sb = v.step_back
        print(f'   POLICY ACT {tag} {i} s{s} {"R" if right else "W"} [{v.form}/{sb.basis}] {sb.num.role} {sb.num.text} -> {sb.text} | {ln[:150]}')
    shown = 0
    for tag, i, s, right, ln, v in acts:
        if shown >= show:
            break
        shown += 1
        sb = v.step_back
        print(f'   ACT {tag} {i} s{s} {"R" if right else "W"} [{v.form}/{sb.basis}] {sb.num.role} {sb.num.text} -> {sb.text} | {ln[:150]}')
    for tag, i, s, right, ln, v in other[:show]:
        print(f'   NOACT {tag} {i} s{s} {"R" if right else "W"} [{v.form}] {v.reason[:110]} | {ln[:120]}')
    return acts, other


NO_AFTER = re.compile(r'(?i)\bno\b')


def next_line(lines, at, v):
    """What the model wrote next after an act's line: the same N with another divisor (it moved on: a `No` answered the trial), the
    same divisor again (it re-checked the line), or something else."""
    def divisor(m):
        if 'divisor' in m:
            return m['divisor']
        fs = [m[k] for k in ('factor 1', 'factor 2') if k in m and m.get('remainder', 0) < abs(m[k])]
        return min(fs, key=abs) if fs else None
    nums = {n.role: n.value for n in v.numbers}
    for ln in lines[at + 1:at + 4]:
        if not ln.strip():
            continue
        for w in check_line(ln, ()):
            m = {n.role: n.value for n in w.numbers}
            if m.get('N') == nums.get('N'):
                return 'same N, same divisor again' if divisor(m) == divisor(nums) else 'same N, another divisor'
    return 'other'


def recheck(v):
    """The act's value checked again from the unit's numbers with Python's integers, independent of the reader's solving."""
    sb = v.step_back
    nums = {n.role: n.value for n in v.numbers}
    if sb.basis == 'completion':
        # the division algorithm with N and the divisor held: the stepped number is q or r of divmod(N, d)
        d = v.completion['d']
        q, rr = divmod(nums['N'], d)
        if d < 0 and rr:
            q, rr = q + 1, rr - d
        quotient_roles = {'quotient', 'factor 1', 'factor 2'}
        ok = (sb.num.role in quotient_roles and sb.num.value != d and sb.value == q) or (sb.num.role == 'remainder' and sb.value == rr)
        return 'right' if ok else 'WRONG'
    nums[sb.num.role] = sb.value
    if v.form == 'division':
        ok = nums['N'] == nums['factor 1'] * nums['factor 2'] + nums['remainder'] and nums['remainder'] >= 0
    elif v.form == 'division (rem)':
        ok = nums['N'] == nums['divisor'] * nums['quotient'] + nums['remainder'] and 0 <= nums['remainder'] < abs(nums['divisor'])
        if sb.basis == 'completion':
            q, rr = divmod(nums['N'], nums['divisor'])
            ok = (sb.num.role == 'quotient' and sb.value == q) or (sb.num.role == 'remainder' and sb.value == rr)
    elif v.form == 'factor pair (quotient)':
        ok = nums['N'] == nums['divisor'] * nums['quotient']
    else:
        prod = 1
        k = 1
        while f'factor {k}' in nums:
            prod *= nums[f'factor {k}'] ** nums.get(f'exponent {k}', 1)
            k += 1
        ok = prod == nums['N']
    return 'right' if ok else 'WRONG'


def sim_tracker(recs, show):
    from tools.igc.algorithm_track import Tracker
    c = Counter()
    acts = []
    kinds = Counter()
    facts = []
    for r in recs:
        right = is_right(r)
        think = r['text'].split('</think>')[0]
        tr = Tracker(question_ints=r['_prompt_ints'])
        seen_kinds = set()
        for ln in think.split('\n'):
            for got in tr.feed(ln):
                kind = got.kind
                c[f'{kind} lines checked'] += 1
                if got.wrong:
                    c[f'{kind} acts, answer {"right" if right else "wrong"}'] += 1
                    c[f'{kind} acts that follow an earlier wrong step of the same chain'] += got.after_slip
                    c[f'{kind} acts on {"+".join(got.wrong)}'] += 1
                    acts.append((r['_tag'], r['id'], r['sample'], right, ln.strip(), got))
            for a in tr.active():
                if a.kind not in seen_kinds:
                    seen_kinds.add(a.kind)
                    kinds[a.kind] += 1
        for a in tr.active_all():
            if a.kind == 'trial division' and a.fact:
                facts.append((r['_tag'], r['id'], r['sample'], right, a.n, a.fact))
    print('== algorithm_track (S6/L5)')
    print('  answers where each algorithm was recognised:', dict(kinds))
    for k in sorted(c):
        print(f'  {k:40} {c[k]}')
    bad = Counter(recheck_track(g) for *_, g in acts)
    print('  acts whose value is right when checked again:', dict(bad))
    print(f'  trial-division facts offered: {len(facts)} (answers); distinct N:', sorted({f[4] for f in facts}))
    for f in facts[:show]:
        print('   FACT', f[0], f[1], 's' + str(f[2]), 'R' if f[3] else 'W', f[5])
    for tag, i, s, right, ln, g in acts[:show]:
        print(f'   ACT {tag} {i} s{s} {"R" if right else "W"} [{g.kind}] wrote {g.wrote} expected {g.expected} | {ln[:150]}')
    return acts


def recheck_track(g):
    e = g.expected
    if g.kind in ('long division', 'trial division'):
        q, r = divmod(e['N'], e['d'])
        return 'right' if (q, r) == (e['q'], e['r']) else 'WRONG'
    if g.kind == 'euclid':
        q, r = divmod(e['N'], e['d'])
        return 'right' if (q, r) == (e['q'], e['r']) else 'WRONG'
    return 'n/a'


def sim_decimal(recs, show):
    from tools.igc import repeating_decimal as rd
    c = Counter()
    rows = []
    for r in recs:
        right = is_right(r)
        think = r['text'].split('</think>')[0]
        for ln in think.split('\n'):
            for got in rd.read_line(ln):
                c[f'decimals of p/q read'] += 1
                key = 'agrees' if got.agrees else 'leaves the expansion'
                c[f'{key}, answer {"right" if right else "wrong"}'] += 1
                if not got.agrees and got.offer is not None:
                    c[f'ACTS: leaves the expansion within the bound, answer {"right" if right else "wrong"}'] += 1
                if got.offer is not None:
                    c['offered: a repetend (period within the bound)' if 'overline' in got.offer
                      else 'offered: a terminating decimal'] += 1
                else:
                    c['nothing offered (period above the bound)' if 'period' in got.why else 'nothing offered (' + got.why + ')'] += 1
                c[f'notation {got.notation}'] += 1
                rows.append((r['_tag'], r['id'], r['sample'], right, ln.strip(), got))
    print('== repeating_decimal (I2)')
    for k in sorted(c):
        print(f'  {k:52} {c[k]}')
    for tag, i, s, right, ln, g in [x for x in rows if not x[5].agrees][:show]:
        print(f'   LEAVES {tag} {i} s{s} {"R" if right else "W"} {g.p}/{g.q} wrote {g.written} true {g.truth} | {ln[:120]}')
    for tag, i, s, right, ln, g in [x for x in rows if x[5].offer is not None][:show]:
        print(f'   OFFER {tag} {i} s{s} {"R" if right else "W"} {g.p}/{g.q} {g.offer} | {ln[:120]}')
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--show', type=int, default=40)
    ap.add_argument('--only', default='')
    a = ap.parse_args()
    recs = list(records())
    print(len(recs), 'answers;', sum(is_right(r) for r in recs), 'finished right')
    if a.only in ('', 'closed'):
        sim_closed(recs, a.show)
    if a.only in ('', 'track'):
        sim_tracker(recs, a.show)
    if a.only in ('', 'decimal'):
        sim_decimal(recs, a.show)


if __name__ == '__main__':
    main()
