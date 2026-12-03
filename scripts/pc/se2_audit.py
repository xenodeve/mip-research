"""SE2's audit (MIP-Antiloop alone on Search's rows, modules master plan SE2) per chunk, against the rescored control F: the same
method as the f00-f03 audit of results/modules-1201/se2-antiloop.json (commits ceee6e2, e172bf4), scripted. CPU only, no model.
Ids and counts only: no question, gold, alias or answer text is printed or written.

  rule       tools.igc.suite_score.kqa_right re-applied to every stored answer (arm and control alike);
  reader     the API reader's verdict `same` (verdicts.json); a stopped answer with no verdict is counted and reported;
  corrected  right by rule and reader both (agreed-right); bounds [agreed-right, right by either];
  pairs      (id, sample) pairs where one side alone is right, one-sided sign test; context only (not token-paired at 12 in flight:
             results/modules-1201/pairing-check.json), the totals are the headline;
  lost/gained distinct questions right (rule) in a control draw and in no arm answer / right in an arm answer and in no control draw;
             each with the arm's acts on its answers and, for a touched loss, whether a gold alias reads as one value in the
             thinking (a line) or in the reply's body (booleans only);
  classes    every rule/reader disagreement by the structural classes of the f00-f03 audit (se2-antiloop.json
             reader_disagreements.classes), computed from the kqa reader's own pieces: rule wrong and reader right: C when a committed
             statement holds an alias only as one of several values, B when an alias stands as one value only in another reply line,
             A otherwise; rule right and reader wrong: D. Every class counts wrong in `corrected` (the f00-f03 decision);
  missed     server log lines `no plan for slot N seq K`, seq 0 against later; the arm's report.json channel counters; any
             `"applied": false` in records.json, ids.jsonl, signals.jsonl.

    python scripts/pc/se2_audit.py [--work C:/Users/xenod/mip-work] [--chunks 0-9] [--out WORK/search/se2-audit.json]

The output is the machine record the se2-antiloop.json update is written from; it stays outside the repository (it holds ids only,
but the repository's record is se2-antiloop.json).
"""
import argparse
import json
import re
import sys
from collections import Counter
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.pc.rescore_search_f import chunk as f_chunk  # noqa: E402
from tools.igc import suite_score as S  # noqa: E402

ARM = 'fp-search-s2al-f{i:02d}'
F = 'fp-search-f{i:02d}'
REP = {0: 'fp-search-f00-rep', 1: 'fp-search-f01-rep-r', 2: 'fp-search-f02-rep', 3: 'fp-search-f03-rep'}   # f04-rep incomplete
NO_PLAN = re.compile(r'no plan for slot \d+ seq (\d+)')


def load(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def sign_p(a, b):
    n = a + b
    return sum(comb(n, k) for k in range(a, n + 1)) / 2 ** n if n else 1.0


def missed(folder):
    log = Path(folder) / 'llama.log'
    c = Counter()
    if log.exists():
        for line in log.read_text(encoding='utf-8', errors='replace').splitlines():
            m = NO_PLAN.search(line)
            if m:
                c['seq 0' if m.group(1) == '0' else 'later'] += 1
    return [c['seq 0'], c['later']]


def thinking(text):
    return text.split('</think>')[0] if '</think>' in text else text


def any_line_right(text, aliases):
    return any(S._alias_reading(line, aliases) == 'right' for line in text.splitlines() if line.strip())


def disagreement_class(text, aliases, rule):
    if rule:
        return 'D'
    readings = [S._alias_reading(st, aliases) for st in S.committed_statements(text)]
    if 'hedged' in readings:
        return 'C'
    if any_line_right(S.reply(text), aliases):
        return 'B'
    return 'A'


def arm_chunk(work, i):
    d = Path(work) / 'bed4' / ARM.format(i=i)
    a = d / 'antiloop'
    recs = load(a / 'records.json')
    report = load(a / 'report.json')
    verdicts = load(a / 'verdicts.json')
    rule, reader, stored, no_verdict, acts, touched, info = set(), set(), set(), 0, Counter(), set(), {}
    classes = {}
    for r in recs:
        key = f"{r['id']}#{r['sample']}"
        if r['right']:
            stored.add(key)
        ok = S.kqa_right(r['text'], r['answer'])
        if ok:
            rule.add(key)
        v = verdicts.get(key)
        if v is None:
            no_verdict += r['finish'] != 'stuck'
        elif v.get('verdict') == 'same':
            reader.add(key)
        if (key in reader) != ok:
            classes[key] = disagreement_class(r['text'], r['answer'], ok)
        kinds = Counter(e['kind'] for e in r['events'])
        acts.update(kinds)
        if kinds:
            touched.add(key)
        info[key] = dict(acts=dict(kinds), early_cycle_held=bool((r.get('detect') or {}).get('early cycle', {}).get('held')),
                         alias_in_thinking=any_line_right(thinking(r['text']), r['answer']),
                         alias_in_reply_line=any_line_right(S.reply(r['text']), r['answer']) if '</think>' in r['text'] else False,
                         finish=r['finish'])
    applied_false = sum(p.read_text(encoding='utf-8', errors='replace').count('"applied": false')
                        for p in (a / 'records.json', a / 'ids.jsonl', a / 'signals.jsonl'))
    ch = report.get('channel', {})
    q = lambda keys: len({k.split('#')[0] for k in keys})  # noqa: E731
    out = dict(commit=(d / 'commit').read_text(encoding='utf-8').strip()[:12], answers=len(recs),
               questions=len({r['id'] for r in recs}), keys=sorted(f"{r['id']}#{r['sample']}" for r in recs),
               seeds={f"{r['id']}#{r['sample']}": r['seed'] for r in recs},
               rule=len(rule), rule_q=q(rule), reader=len(reader), corrected=len(rule & reader),
               corrected_bounds=[len(rule & reader), len(rule | reader)], stuck=sum(r['finish'] == 'stuck' for r in recs),
               finishes=dict(Counter(r['finish'] for r in recs)), tokens=sum(r['tokens'] for r in recs),
               acts=dict(acts), answers_touched=len(touched), rule_changed_from_run=sorted(rule ^ stored),
               stopped_no_verdict=no_verdict, disagreements=classes,
               channel={k: ch.get(k) for k in ('plans', 'steered', 'dropped', 'declined', 'withheld', 'refused')},
               applied_false=applied_false, missed_plans=missed(d), answer_class=dict(Counter(r.get('answer_class') for r in recs)))
    return out, dict(rule=rule, reader=reader, info=info)


def control_sets(work, folder):
    c, sets = f_chunk(work, folder)
    if sets is None:
        return c, None
    recs = sets['recs']
    c['seeds'] = {f"{r['id']}#{r['sample']}": r['seed'] for r in recs}
    c['missed_plans'] = missed(Path(work) / 'bed4' / folder)
    c['stuck_tokens'] = sum(r['tokens'] for r in recs if r['finish'] == 'stuck')
    c['classes'] = {k: disagreement_class(r['text'], r['answer'], f"{r['id']}#{r['sample']}" in sets['rule'])
                    for r in recs for k in [f"{r['id']}#{r['sample']}"] if (k in sets['rule']) != (k in sets['reader'])}
    return c, dict(rule=sets['rule'], reader=sets['reader'])


def pairs(arm, ctl, keys):
    out = {}
    for m in ('rule', 'reader', 'corrected'):
        A = arm['rule'] & arm['reader'] if m == 'corrected' else arm[m]
        C = ctl['rule'] & ctl['reader'] if m == 'corrected' else ctl[m]
        a = [k for k in keys if k in A and k not in C]
        b = [k for k in keys if k in C and k not in A]
        qa, qb = len({k.split('#')[0] for k in a}), len({k.split('#')[0] for k in b})
        out[m] = dict(arm_only=len(a), arm_only_q=qa, control_only=len(b), control_only_q=qb, p=sign_p(len(a), len(b)),
                      text=f'{len(a)} ({qa} q) vs {len(b)} ({qb} q), p {sign_p(len(a), len(b)):.1e}')
    return out


def lost_gained(arm, ctls, keys, metric='rule'):
    def right_q(sets):
        return {k.split('#')[0] for k in keys if k in sets[metric]}
    a_q = right_q(arm)
    c_q = set().union(*(right_q(c) for c in ctls))
    lost, gained = {}, {}
    for qid in sorted(c_q - a_q):
        lost[qid] = {k.split('#')[1]: arm['info'][k] for k in keys if k.startswith(qid + '#')}
    for qid in sorted(a_q - c_q):
        gained[qid] = {k.split('#')[1]: dict(right=k in arm[metric], acts=arm['info'][k]['acts'])
                       for k in keys if k.startswith(qid + '#')}
    return lost, gained


def group(work, chunks, arm_c, arm_s, f_c, f_s, rep_s):
    keys = [k for i in chunks for k in arm_c[i]['keys']]
    arm = dict(rule=set().union(*(arm_s[i]['rule'] for i in chunks)), reader=set().union(*(arm_s[i]['reader'] for i in chunks)),
               info={k: v for i in chunks for k, v in arm_s[i]['info'].items()})
    f = dict(rule=set().union(*(f_s[i]['rule'] for i in chunks)), reader=set().union(*(f_s[i]['reader'] for i in chunks)))
    tot = lambda cs, k: sum(cs[i][k] for i in chunks)  # noqa: E731
    res = dict(chunks=[f'f{i:02d}' for i in chunks],
               arm=dict(rule=tot(arm_c, 'rule'), reader=tot(arm_c, 'reader'), corrected=tot(arm_c, 'corrected'),
                        corrected_bounds=[sum(arm_c[i]['corrected_bounds'][0] for i in chunks),
                                          sum(arm_c[i]['corrected_bounds'][1] for i in chunks)],
                        stuck=tot(arm_c, 'stuck'), q_right=tot(arm_c, 'rule_q'), tokens=tot(arm_c, 'tokens'),
                        answers=tot(arm_c, 'answers'), answers_touched=tot(arm_c, 'answers_touched')),
               control=dict(rule=tot(f_c, 'rule'), reader=tot(f_c, 'reader'), corrected=tot(f_c, 'corrected'),
                            corrected_bounds=[sum(f_c[i]['corrected_bounds'][0] for i in chunks),
                                              sum(f_c[i]['corrected_bounds'][1] for i in chunks)],
                            stuck=tot(f_c, 'stuck'), q_right=tot(f_c, 'rule_q'), tokens=tot(f_c, 'tokens'),
                            stuck_tokens=tot(f_c, 'stuck_tokens'), answers=tot(f_c, 'answers')),
               pairs_vs_control=pairs(arm, f, keys))
    ctls = [f]
    if all(i in rep_s for i in chunks):
        rep = dict(rule=set().union(*(rep_s[i]['rule'] for i in chunks)), reader=set().union(*(rep_s[i]['reader'] for i in chunks)))
        res['pairs_vs_control_rep'] = pairs(arm, rep, keys)
        res['pairs_aa'] = pairs(f, rep, keys)
        ctls.append(rep)
    for m in ('rule', 'reader'):
        lost, gained = lost_gained(arm, ctls, keys, m)
        res[f'lost_{m}'] = lost
        res[f'gained_{m}'] = gained
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', default='C:/Users/xenod/mip-work')
    ap.add_argument('--chunks', default='0-9')
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    lo, hi = (int(x) for x in a.chunks.split('-'))
    chunks = list(range(lo, hi + 1))
    arm_c, arm_s, f_c, f_s, rep_c, rep_s = {}, {}, {}, {}, {}, {}
    for i in chunks:
        arm_c[i], arm_s[i] = arm_chunk(a.work, i)
        f_c[i], f_s[i] = control_sets(a.work, F.format(i=i))
        if i in REP:
            rep_c[i], rep_s[i] = control_sets(a.work, REP[i])
        same_keys = sorted(f_c[i]['seeds']) == arm_c[i]['keys'] and f_c[i]['seeds'] == arm_c[i]['seeds']
        arm_c[i]['keys_and_seeds_equal_F'] = same_keys
    groups = {}
    for name, cs in (('f00_f03', [0, 1, 2, 3]), ('f04_f07', [4, 5, 6, 7]), ('f00_f07', list(range(8))), ('f08_f09', [8, 9])):
        if all(i in arm_c for i in cs):
            groups[name] = group(a.work, cs, arm_c, arm_s, f_c, f_s, rep_s)
    strip = lambda c: {k: v for k, v in c.items() if k not in ('keys', 'seeds')}  # noqa: E731
    res = dict(per_chunk={f'f{i:02d}': dict(arm=strip(arm_c[i]), control=strip(f_c[i]),
                                            **({'control_rep': strip(rep_c[i])} if i in rep_c else {})) for i in chunks},
               groups=groups)
    out = Path(a.out or Path(a.work) / 'search' / 'se2-audit.json')
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print('wrote', out)


if __name__ == '__main__':
    main()
