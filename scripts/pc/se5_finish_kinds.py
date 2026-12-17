"""SE5's reach, by finish kind: the 2026-12-03 own-tier fork run's `fact` (fact_line) answers that the rule scored wrong, and the
`none` answers on the same forks, split by fields only (CPU, no model, no reply text read).

    python scripts/pc/se5_finish_kinds.py WORK/search/se3-fork-se2-own [results/modules-1205/se5-eligible.json] \
        > results/modules-1205/se5-finish-kinds.json

With se5-eligible.json the split is also given on each form's own eligible forks (the bank's forks less the form's
`left_out_keys`), where that form's pairs against fact_line live.

Read per record: `id`, `set`, `orig_key`, `fork_k`, `sample`, `seed`, `right` (rule), `finish`, `tokens`, `thinking_tokens`,
`fork_prefix_tokens`, and of each event only `kind`, `at`, `applied`. Printed: counts, distinct questions, ids and token positions.
No reply text, gold, alias, fact or verdict is opened (verdicts.json, triage.json, reader logs are not read).

Classes, mutually exclusive, taken in this order (the first that holds):
  not_applied   (fact only) no `retrieved` event with applied True: the steer did not stand
  not_stop      finish other than `stop` (stuck, length, ...)
  answer_close  the answer turn was closed by the anti-loop (`answer close`): the reply itself looped
  loop_close    the thinking was ended by the anti-loop's `loop close` (the model did not close it), the reply ended on its own
  own_stop      no loop close and no answer close: the model closed its thinking and ended its reply itself
"""
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

CLASSES = ('not_applied', 'not_stop', 'answer_close', 'loop_close', 'own_stop')


def key(r):
    return (r['orig_key'], r['fork_k'], r['sample'], r['seed'])


def fork(r):
    return r['orig_key']   # a fork is the stored answer cut at its point; fork_k is the draw (two seeds) from it


def kinds(r):
    return [e.get('kind') for e in r.get('events') or []]


def first_at(r, kind):
    return next((e.get('at') for e in r.get('events') or [] if e.get('kind') == kind), None)


def klass(r, arm):
    ev = r.get('events') or []
    if arm == 'fact' and not any(e.get('kind') == 'retrieved' and e.get('applied') is True for e in ev):
        return 'not_applied'
    if r['finish'] != 'stop':
        return 'not_stop'
    k = kinds(r)
    if 'answer close' in k:
        return 'answer_close'
    if 'loop close' in k:
        return 'loop_close'
    return 'own_stop'


def split(recs, arm):
    out = {}
    for name, sel in (('all', lambda r: True), ('popqa', lambda r: r['set'] == 'popqa'), ('simpleqa', lambda r: r['set'] == 'simpleqa')):
        rs = [r for r in recs if sel(r)]
        c = {}
        for cl in CLASSES:
            m = [r for r in rs if klass(r, arm) == cl]
            if arm != 'fact' and cl == 'not_applied':
                continue
            c[cl] = dict(answers=len(m), forks=len({fork(r) for r in m}), q=len({r['id'] for r in m}))
        c['total'] = dict(answers=len(rs), forks=len({fork(r) for r in rs}), q=len({r['id'] for r in rs}))
        out[name] = c
    return out


def gaps(recs, arm):
    """Tokens from the fork point (the steer for fact, the prefix end for none) to the loop close, per answer that has one."""
    g = []
    for r in recs:
        lc = first_at(r, 'loop close')
        if lc is None:
            continue
        start = first_at(r, 'retrieved') if arm == 'fact' else r['fork_prefix_tokens']
        g.append(lc - (start if start is not None else r['fork_prefix_tokens']))
    if not g:
        return {}
    g.sort()
    return dict(n=len(g), min=g[0], median=statistics.median(g), max=g[-1],
                under_256=sum(x < 256 for x in g), under_1024=sum(x < 1024 for x in g))


def main():
    folder = Path(sys.argv[1])
    fact = json.loads((folder / 'fact' / 'records.json').read_text(encoding='utf-8'))
    none = json.loads((folder / 'none' / 'records.json').read_text(encoding='utf-8'))
    wrong = [r for r in fact if not r['right']]
    forks = {fork(r) for r in wrong}
    N = {key(r): r for r in none}
    none_on = [r for r in none if fork(r) in forks]
    paired = [(r, N.get(key(r))) for r in wrong]
    out = dict(
        source=str(folder).replace('\\', '/') + '/{fact,none}/records.json (2026-12-03, frozen run-3fb6734; 4B NVFP4 W4A8 '
               '· llama.cpp+MIP · PC layer, RTX 5060 Ti); development rows',
        fields_read=['id', 'set', 'orig_key', 'fork_k', 'sample', 'seed', 'right', 'finish', 'tokens', 'thinking_tokens',
                     'fork_prefix_tokens', 'events[].kind', 'events[].at', 'events[].applied'],
        classes=__doc__.split('Classes, mutually exclusive, taken in this order (the first that holds):')[1].strip().splitlines(),
        fact_all=split(fact, 'fact'),
        fact_rule_wrong=split(wrong, 'fact'),
        fact_rule_right=split([r for r in fact if r['right']], 'fact'),
        none_on_the_wrong_forks=split(none_on, 'none'),
        none_on_the_wrong_forks_rule_wrong=split([r for r in none_on if not r['right']], 'none'),
        none_all=split(none, 'none'),
        finish_fact=dict(Counter(r['finish'] for r in fact)), finish_none=dict(Counter(r['finish'] for r in none)),
        loop_close_gap_fact_wrong=gaps(wrong, 'fact'), loop_close_gap_none_on_forks=gaps(none_on, 'none'),
        own_stop_fact_wrong_ids=sorted(f"{r['id']}#{r['sample']}" for r in wrong if klass(r, 'fact') == 'own_stop'),
        own_stop_none_on_forks_ids=sorted(f"{r['id']}#{r['sample']}" for r in none_on if klass(r, 'none') == 'own_stop'),
        same_pair_class=dict(Counter(f"{klass(f, 'fact')} / {klass(n, 'none') if n else 'missing'}" for f, n in paired)),
        none_right_on_fact_wrong_pairs=sum(1 for f, n in paired if n and n['right']),
    )
    if len(sys.argv) > 2:
        el = json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
        out['per_form_eligible'] = {}
        for form, f in el['forms'].items():
            left = set(f['left_out_keys'])
            w = [r for r in wrong if r['orig_key'] not in left]
            out['per_form_eligible'][form] = dict(left_out=len(left), fact_line_rule_wrong=split(w, 'fact'),
                                                  fact_line_all=split([r for r in fact if r['orig_key'] not in left], 'fact'))
    json.dump(out, sys.stdout, indent=1)
    print()


if __name__ == '__main__':
    main()
