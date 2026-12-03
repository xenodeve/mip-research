"""Read SE3's fork test (MIP-Search: the oracle's retrieved fact steered into the thinking after SE1's step back), per tier.

    python scripts/pc/se3_fork_read.py WORK/search/se3-fork-se2-own WORK/search/se3-fork-se2-other \
        --oracle WORK/search/se3-oracle-facts.jsonl > out.json

Each tier folder holds fact/ and none/ (records.json, verdicts.json from tools.igc.answer_check), rows.jsonl and llama.log.
Printed: counts, ids and booleans only. No gold alias, fact text or reply text is printed; every comparison is made in code.

  scores     rule (record `right`), reader (verdict `same`), corrected two ways: rule AND reader (se2_audit's `corrected`, the
             catalog's), and every rule/reader disagreement settled by the reader verdict (= the reader's count)
  pairs      key (orig_key, fork_k, sample, seed): fact-only, none-only, both, neither; one-sided sign test; distinct questions
  safety     every pair right under none and wrong under fact: gold alias in the steered atom, the reply's verdict, loop acts
  atoms      every steered atom against the gold: an alias as a whole-token run (exact), present only inside a token (no exact
             check, counted apart), absent (a wrong atom: the finding that stops the mechanism); steered text == oracle line
  uptake     per answer of both arms, the gold aliases the steered atom holds: one of them committed in the reply
             (suite_score.committed_statements, _alias_reading 'right'), and apart anywhere in the reply after </think>
  missed     server log `no plan for slot N seq K`, seq 0 against later
"""
import argparse
import json
import re
import sys
from collections import Counter
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.igc.suite_score import _alias_reading, committed_statements, normalize_answer  # noqa: E402

NO_PLAN = re.compile(r'no plan for slot \d+ seq (\d+)')
LOOP_KINDS = ('loop close', 'answer rewind', 'answer close')


def one_line(text):
    return ' '.join(str(text or '').split())


def whole(text, alias):
    a = normalize_answer(alias or '')
    return bool(a) and f' {a} ' in f' {normalize_answer(text or "")} '


def inside(text, alias):
    a = normalize_answer(alias or '')
    return bool(a) and a in normalize_answer(text or '')


def sign_p(a, b):
    n = a + b
    return sum(comb(n, k) for k in range(a, n + 1)) / 2 ** n if n else 1.0


def load(folder, arm):
    recs = json.loads((folder / arm / 'records.json').read_text(encoding='utf-8'))
    vp = folder / arm / 'verdicts.json'
    ver = json.loads(vp.read_text(encoding='utf-8')) if vp.exists() else {}
    return recs, ver


def key(r):
    return (r['orig_key'], r['fork_k'], r['sample'], r['seed'])


def split(text):
    i = text.find('</think>')
    return (text, '') if i < 0 else (text[:i], text[i + len('</think>'):])


def missed(folder):
    c = Counter()
    log = folder / 'llama.log'
    if log.exists():
        for line in log.read_text(encoding='utf-8', errors='replace').splitlines():
            m = NO_PLAN.search(line)
            if m:
                c['seq0' if m.group(1) == '0' else 'later'] += 1
    return dict(seq0=c['seq0'], later=c['later'])


def scores(recs, ver):
    rule = sum(bool(r['right']) for r in recs)
    verdict = {f"{r['id']}#{r['sample']}": (ver.get(f"{r['id']}#{r['sample']}") or {}).get('verdict') for r in recs}
    reader = sum(v == 'same' for v in verdict.values())
    none = sorted(k for k, v in verdict.items() if v is None)
    dis = [k for r in recs for k in [f"{r['id']}#{r['sample']}"] if bool(r['right']) != (verdict[k] == 'same')]
    rule_only = sum(1 for r in recs if r['right'] and verdict[f"{r['id']}#{r['sample']}"] != 'same')
    both = sum(1 for r in recs if r['right'] and verdict[f"{r['id']}#{r['sample']}"] == 'same')
    return dict(answers=len(recs), rule=rule, reader=reader, corrected_rule_and_reader=both, corrected_by_reader=reader,
                no_verdict=none,
                disagree=len(dis), disagree_rule_right_reader_not=rule_only, disagree_reader_right_rule_not=len(dis) - rule_only,
                disagree_ids=sorted(dis), verdicts=dict(Counter(verdict.values())))


def read_tier(folder, oracle):
    fact, fv = load(folder, 'fact')
    none, nv = load(folder, 'none')
    out = dict(folder=folder.name, fact=scores(fact, fv), none=scores(none, nv))
    for arm, recs in (('fact', fact), ('none', none)):
        out[arm]['questions'] = len({r['id'] for r in recs})
        out[arm]['forks'] = len({r['orig_key'] for r in recs})  # a fork is its orig_key; fork_k is the seed index
        out[arm]['tokens'] = sum(r['tokens'] for r in recs)
        out[arm]['continuation_tokens'] = sum(r['continuation_tokens'] for r in recs)
        out[arm]['answer_class'] = dict(Counter(r.get('answer_class') for r in recs))
        out[arm]['finish'] = dict(Counter(r.get('finish') for r in recs))
        out[arm]['loop_acts'] = {k: sum(1 for r in recs for e in r['events'] if e.get('kind') == k) for k in LOOP_KINDS}
        out[arm]['orig_label'] = dict(Counter(r.get('orig_label') for r in recs))
        out[arm]['by_orig_label_rule_right'] = dict(Counter(r.get('orig_label') for r in recs if r['right']))
    F, N = {key(r): r for r in fact}, {key(r): r for r in none}
    assert set(F) == set(N), 'the arms do not pair'
    vf = lambda r: (fv.get(f"{r['id']}#{r['sample']}") or {}).get('verdict') == 'same'  # noqa: E731
    vn = lambda r: (nv.get(f"{r['id']}#{r['sample']}") or {}).get('verdict') == 'same'  # noqa: E731
    pairs = {}
    for name, rf, rn in (('rule', lambda r: bool(r['right']), lambda r: bool(r['right'])), ('reader', vf, vn)):
        c, qf, qn = Counter(), set(), set()
        for k in F:
            a, b = rf(F[k]), rn(N[k])
            c['both' if a and b else 'fact_only' if a else 'none_only' if b else 'neither'] += 1
            if a and not b:
                qf.add(F[k]['id'])
            if b and not a:
                qn.add(F[k]['id'])
        lead = c['fact_only'] - c['none_only']
        p = sign_p(c['fact_only'], c['none_only'])
        pairs[name] = dict(pairs=len(F), **{k: c[k] for k in ('fact_only', 'none_only', 'both', 'neither')},
                           fact_only_q=len(qf), none_only_q=len(qn), lead=lead, sign_p_one_sided=float(f'{p:.3g}'),
                           passes=lead >= 2 and p < 0.05)
    pairs['pass_rule_and_reader'] = pairs['rule']['passes'] and pairs['reader']['passes']
    out['pairs'] = pairs
    out['tokens_fact_minus_none'] = out['fact']['tokens'] - out['none']['tokens']

    # atoms
    atoms = Counter()
    atom_rows = []
    for r in fact:
        o = oracle.get(r['id'])
        gold = r['answer']
        ret = [e for e in r['events'] if e.get('kind') == 'retrieved']
        st = [e for e in r['events'] if e.get('kind') == 'steered value']
        atoms['steers'] += len(ret)
        for e in ret:
            text = one_line(o['fact']) if o else ''
            same_id = bool(o) and e.get('atom_id') == (o.get('atom_id') or f"oracle:{r['id']}")
            sv = [one_line(s.get('value')) for s in st]
            matches_steer = text in sv
            exact = any(whole(text, a) for a in gold)
            part = not exact and any(inside(text, a) for a in gold)
            kind = 'exact' if exact else 'no_exact_check' if part else 'wrong'
            atoms[kind] += 1
            atoms['atom_id_matches_oracle'] += same_id
            atoms['steered_text_is_oracle_line'] += matches_steer
            atoms['applied'] += bool(e.get('applied'))
            atoms['in_thinking_text'] += one_line(text) in one_line(split(r['text'])[0])
            atoms['done'] += sum(bool(s.get('done')) for s in st)
            if kind != 'exact':
                atom_rows.append(dict(id=r['id'], sample=r['sample'], kind=kind, right=bool(r['right'])))
        atoms[f"exact_right_{bool(r['right'])}"] += sum(1 for e in ret if any(whole(one_line(o['fact']) if o else '', a) for a in gold))
    out['atoms'] = dict(atoms)
    out['atoms_not_exact'] = atom_rows
    out['atoms_distinct_q'] = len({r['id'] for r in fact})
    out['own_article'] = dict(Counter((oracle.get(r['id']) or {}).get('own_article') for r in fact))

    # uptake, by the aliases the steered atom holds (the oracle line of the row), for both arms
    def held(r):
        o = oracle.get(r['id'])
        return [a for a in r['answer'] if o and whole(one_line(o['fact']), a)]
    up = Counter()
    for arm, recs in (('fact', fact), ('none', none)):
        for r in recs:
            _, reply = split(r['text'])
            al = held(r)
            com = bool(al) and any(_alias_reading(st, al) == 'right' for st in committed_statements(r['text']))
            any_ = any(whole(reply, a) for a in al)
            up[f'{arm}_answers'] += 1
            up[f'{arm}_atom_alias_committed'] += com
            up[f'{arm}_atom_alias_anywhere'] += any_
            up[f'{arm}_atom_alias_anywhere_not_committed'] += any_ and not com
            up[f'{arm}_right_and_atom_alias_committed'] += com and bool(r['right'])
            up[f'{arm}_right'] += bool(r['right'])
    out['uptake'] = dict(up)
    # safety: right under none, wrong under fact
    saf = []
    for name, rf, rn in (('rule', lambda r: bool(r['right']), lambda r: bool(r['right'])), ('reader', vf, vn)):
        for k in F:
            if rn(N[k]) and not rf(F[k]):
                r = F[k]
                o = oracle.get(r['id'])
                text = one_line(o['fact']) if o else ''
                _, reply = split(r['text'])
                saf.append(dict(by=name, id=r['id'], sample=r['sample'], fork_k=r['fork_k'], orig_label=r['orig_label'],
                                gold_in_atom=any(whole(text, a) for a in r['answer']),
                                gold_in_reply=any(whole(reply, a) for a in r['answer']),
                                fact_verdict=(fv.get(f"{r['id']}#{r['sample']}") or {}).get('verdict'),
                                none_verdict=(nv.get(f"{r['id']}#{r['sample']}") or {}).get('verdict'),
                                fact_finish=r['finish'], none_finish=N[k]['finish'],
                                fact_loop_acts={kk: sum(1 for e in r['events'] if e.get('kind') == kk) for kk in LOOP_KINDS},
                                none_loop_acts={kk: sum(1 for e in N[k]['events'] if e.get('kind') == kk) for kk in LOOP_KINDS},
                                fact_tokens=r['tokens'], none_tokens=N[k]['tokens']))
    out['right_to_wrong'] = saf
    out['missed_plans'] = missed(folder)
    rep = {a: json.loads((folder / a / 'report.json').read_text(encoding='utf-8')) for a in ('fact', 'none')}
    out['steered_report'] = {a: rep[a].get('steered') for a in rep}
    out['channel'] = {a: rep[a].get('channel') for a in rep}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('tiers', nargs='+', type=Path)
    ap.add_argument('--oracle', type=Path, required=True)
    args = ap.parse_args()
    oracle = {}
    for line in args.oracle.read_text(encoding='utf-8').splitlines():
        if line.strip():
            x = json.loads(line)
            oracle[str(x['id'])] = x
    print(json.dumps({t.name: read_tier(t, oracle) for t in args.tiers}, indent=1, ensure_ascii=True))


if __name__ == '__main__':
    main()
