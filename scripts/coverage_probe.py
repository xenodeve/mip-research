"""coverage_probe.py: every cell of the math coverage matrix (tools/igc/coverage_matrix.py) run through today's readers, with the oracle's
verdict on every value put (coverage plan step W1, master plan T8). Readers only, no model: nothing here is a model's result.

    python scripts/coverage_probe.py [--seed 0] [--n 20] [--out results/coverage/probe]

Writes <out>.json (every cell, notation and finding) and <out>.md (the report). Per cell: cases, read right, read WRONG (each listed with
its text, the reader's value and the oracle's), partial (one element of a set), refused, crash, unjudged; per notation the same; the
backend operation the plan names, called directly on the same instances and checked against the oracle; the cell's status today next to
the plan's, and every difference.

Status of a cell today:
    covered                 some case in the operation's own notation is read with the right value
    computed, unreachable   not covered, and the plan names a computation for it (a backend operation or exactexpr)
    not computed            neither
A cell with a wrong value keeps its status and is listed apart: a wrong value is the finding that stops a mechanism (AGENTS.md).
"""
import argparse
import collections
import datetime
import json
import os
import subprocess
import sys
import warnings

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.setrecursionlimit(5000)
warnings.filterwarnings('ignore')

from tools.igc import coverage_judge as judge  # noqa: E402
from tools.igc import coverage_matrix as matrix  # noqa: E402

LABEL = 'readers only, no model'
STATUSES = ['right', 'wrong', 'partial', 'refused', 'crash', 'unjudged']
NEAR = ['left alone', 'read, true', 'wrong', 'partial', 'crash', 'unjudged']


def commit():
    try:
        h = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True, stderr=subprocess.DEVNULL).strip()
        dirty = subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=no'], text=True, stderr=subprocess.DEVNULL).strip()
        return h + (' (with uncommitted changes)' if dirty else '')
    except Exception:
        return 'unknown'


def probe(seed=0, n=20):
    """(cells, findings): per-cell aggregates and the list of every wrong / crash / unjudged value."""
    cells = {c['id']: c for c in matrix.cells()}
    agg = {cid: dict(cases=0, by_role=collections.defaultdict(collections.Counter), by_notation={}, backend=collections.Counter(),
                     backend_issues=[]) for cid in cells}
    findings = []
    for case in matrix.cases(seed, n):
        cid = case['cell']
        r = judge.run_case(case)
        a = agg[cid]
        a['cases'] += 1
        a['by_role'][case['role']][r['status']] += 1
        nt = a['by_notation'].setdefault(case['notation'], dict(role=case['role'], reader=case['reader'], refused_by_plan=case['refused_by_plan'],
                                                                 counts=collections.Counter(), example=None))
        nt['counts'][r['status']] += 1
        if nt['example'] is None or (r['status'] in ('right', 'read, true') and nt['example'].get('got') is None):
            nt['example'] = dict(text=case['text'], got=r['got'], expect=repr(case['expect']))
        if r['status'] in ('wrong', 'crash', 'unjudged'):
            findings.append(dict(cell=cid, notation=case['notation'], role=case['role'], reader=case['reader'], status=r['status'], text=case['text'],
                                 expr=r['expr'], got=r['got'], oracle=repr(case['expect']), detail=r['detail']))
        b, detail = judge.check_backend(case)
        if b != 'none':
            a['backend'][b] += 1
            if b != 'agree' and len(a['backend_issues']) < 5:
                a['backend_issues'].append(detail)
    out = []
    for cid, c in cells.items():
        a = agg[cid]
        own = a['by_role'].get('own', collections.Counter())
        numbers = a['by_role'].get('numbers', collections.Counter())
        if own['right'] > 0:
            status = 'covered'
        elif c['plan_status'] in ('covered', 'computed, unreachable') or a['backend']['agree']:
            status = 'computed, unreachable'
        else:
            status = 'not computed'
        wrong = sum(v['wrong'] for v in a['by_role'].values())
        gaps = [name for name, nt in a['by_notation'].items() if nt['role'] == 'own' and nt['counts']['right'] == 0 and nt['reader'] != 'none'
                and status == 'covered']
        out.append(dict(c, probe_status=status, cases=a['cases'], wrong=wrong,
                        by_role={k: dict(v) for k, v in a['by_role'].items()},
                        by_notation={k: dict(v, counts=dict(v['counts'])) for k, v in a['by_notation'].items()},
                        numbers_read=numbers['right'] > 0, gaps=gaps, backend=dict(a['backend']), backend_issues=a['backend_issues']))
    return out, findings


def totals(cells, key):
    t = collections.Counter(c[key] for c in cells)
    return {'cells': len(cells), 'covered': t['covered'], 'computed, unreachable': t['computed, unreachable'], 'not computed': t['not computed']}


def case_totals(cells):
    t = collections.Counter()
    for c in cells:
        for role, cnt in c['by_role'].items():
            for st, v in cnt.items():
                t[(role, st)] += v
    return t


def report(cells, findings, meta):
    L = []
    w = L.append
    pt, mt = totals(cells, 'probe_status'), matrix.PLAN_TOTALS
    ct = case_totals(cells)
    n_cases = sum(c['cases'] for c in cells)
    w('# Math coverage probe')
    w('')
    w(f'**Build: {LABEL}.** Generated cases run through the readers of commit `{meta["commit"]}`; no model, no engine, no GPU. '
      'Nothing here is a model\'s result.')
    w('')
    w(f'Run {meta["date"]}, seed {meta["seed"]}, {meta["n"]} instances of every notation of every cell: {n_cases:,} cases over '
      f'{len(cells)} cells. Generator `tools/igc/coverage_matrix.py`, judge `tools/igc/coverage_judge.py`, script `scripts/coverage_probe.py`. '
      'The oracle is never the reader under test (Python `int` / `Fraction`, SymPy and mpmath, or the backend operation called directly).')
    w('')
    w('## Totals')
    w('')
    w('| | Cells | Covered | Computed, unreachable | Not computed |')
    w('|---|---|---|---|---|')
    w(f'| the plan (2026-11-25, a few strings per cell) | {mt["cells"]} | {mt["covered"]} | {mt["computed, unreachable"]} | {mt["not computed"]} |')
    w(f'| this probe | {pt["cells"]} | {pt["covered"]} | {pt["computed, unreachable"]} | {pt["not computed"]} |')
    w('')
    w('Cases by role and verdict:')
    w('')
    w('| Role | ' + ' | '.join(STATUSES) + ' |')
    w('|---|' + '---|' * len(STATUSES))
    for role in ('own', 'numbers'):
        w(f'| {role} | ' + ' | '.join(f'{ct[(role, s)]:,}' for s in STATUSES) + ' |')
    w('')
    w('| Near misses | ' + ' | '.join(NEAR) + ' |')
    w('|---|' + '---|' * len(NEAR))
    w('| near | ' + ' | '.join(f'{ct[("near", s)]:,}' for s in NEAR) + ' |')
    w('')
    w('## Wrong values')
    w('')
    wrong = [f for f in findings if f['status'] == 'wrong']
    if not wrong:
        w('None.')
    else:
        w(f'{len(wrong)} cases. Grouped by cell and notation; each group shows up to three instances (the JSON holds every one).')
        w('')
        groups = collections.OrderedDict()
        for f in wrong:
            groups.setdefault((f['cell'], f['notation'], f['reader']), []).append(f)
        w('| Cell | Notation | Reader | Cases | Text (end) | Reader\'s value | Oracle |')
        w('|---|---|---|---|---|---|---|')
        for (cid, nt, rd), fs in groups.items():
            for f in fs[:3]:
                text = f['text'].replace('\n', ' / ').replace('|', '\\|')[-90:]
                w(f'| {cid} | {nt} | {rd} | {len(fs)} | `{text}` | `{f["got"]}` | {f["oracle"].replace("|", "/")} |')
    other = [f for f in findings if f['status'] != 'wrong']
    w('')
    w(f'Crashes: {sum(1 for f in other if f["status"] == "crash")}; values that could not be read back (unjudged): '
      f'{sum(1 for f in other if f["status"] == "unjudged")}.')
    for f in other[:20]:
        w(f'- {f["cell"]} {f["notation"]} ({f["status"]}): `{f["text"][-80:]}` -> `{f["got"]}`: {f["detail"]}')
    w('')
    w('## Differences from the plan')
    w('')
    diffs = [c for c in cells if c['probe_status'] != c['plan_status']]
    if not diffs:
        w('None.')
    else:
        w('| Cell | Plan | Probe | Why (the notations read right) |')
        w('|---|---|---|---|')
        for c in diffs:
            read = [f'{k} ({v["counts"].get("right", 0)}/{sum(v["counts"].values())})' for k, v in c['by_notation'].items()
                    if v['role'] == 'own' and v['counts'].get('right')]
            w(f'| {c["id"]} | {c["plan_status"]} | {c["probe_status"]} | {"; ".join(read) or "no own notation read"} |')
    w('')
    w('## Notations refused inside covered cells')
    w('')
    w('| Cell | Notation | Read right | Listed refused by the plan |')
    w('|---|---|---|---|')
    for c in cells:
        if c['probe_status'] != 'covered':
            continue
        for k, v in c['by_notation'].items():
            if v['role'] != 'own' or v['reader'] == 'none':
                continue
            tot = sum(v['counts'].values())
            ok = v['counts'].get('right', 0)
            if ok < tot or v['refused_by_plan']:
                w(f'| {c["id"]} | {k} | {ok}/{tot} | {"yes" if v["refused_by_plan"] else ""} |')
    w('')
    w('## Backend operations called directly')
    w('')
    bad = [c for c in cells if c['backend'].get('disagree') or c['backend'].get('error')]
    nb = sum(1 for c in cells if c['backend'])
    w(f'{nb} cells name an operation the generator calls; agree on every instance in {nb - len(bad)}.')
    for c in bad:
        w(f'- {c["id"]}: {c["backend"]}; ' + '; '.join(c['backend_issues'][:2]))
    w('')
    w('## Every cell')
    w('')
    w('| Cell | Object | Operation | Value | Plan | Probe | Own: right / cases | As numbers: right / cases | Near: left alone / cases | Wrong | Backend |')
    w('|---|---|---|---|---|---|---|---|---|---|---|')
    for c in cells:
        own = c['by_role'].get('own', {})
        nu = c['by_role'].get('numbers', {})
        ne = c['by_role'].get('near', {})
        b = c['backend']
        bs = f'{b.get("agree", 0)} agree' + (f', {b.get("disagree", 0)} disagree' if b.get('disagree') else '') + (f', {b.get("error", 0)} error' if b.get('error') else '') if b else ''
        w(f'| {c["id"]} | {c["object"]} | {c["operation"]} | {c["value"]} | {c["plan_status"]} | {c["probe_status"]} | '
          f'{own.get("right", 0)} / {sum(own.values())} | {nu.get("right", 0)} / {sum(nu.values()) if nu else 0} | '
          f'{ne.get("left alone", 0) + ne.get("read, true", 0)} / {sum(ne.values()) if ne else 0} | {c["wrong"]} | {bs} |')
    w('')
    w('## Every notation')
    w('')
    w('| Cell | Notation | Role | Reader | Verdicts | Example text (end) | Reader\'s value | Oracle |')
    w('|---|---|---|---|---|---|---|---|')
    for c in cells:
        for k, v in c['by_notation'].items():
            ex = v['example']
            text = ex['text'].replace('\n', ' / ').replace('|', '\\|')[-70:]
            verdicts = ', '.join(f'{s} {n}' for s, n in sorted(v['counts'].items()))
            w(f'| {c["id"]} | {k.replace("|", "/")} | {v["role"]} | {v["reader"]} | {verdicts} | `{text}` | `{ex["got"]}` | {ex["expect"].replace("|", "/")} |')
    return '\n'.join(L) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--n', type=int, default=20)
    ap.add_argument('--out', default='results/coverage/probe')
    args = ap.parse_args(argv)
    meta = dict(label=LABEL, commit=commit(), date=datetime.date.today().isoformat(), seed=args.seed, n=args.n)
    cells, findings = probe(args.seed, args.n)
    os.makedirs(os.path.dirname(args.out) or '.', exist_ok=True)
    with open(args.out + '.json', 'w', encoding='utf-8') as f:
        json.dump(dict(meta=meta, plan_totals=matrix.PLAN_TOTALS, probe_totals=totals(cells, 'probe_status'),
                       cases={f'{r}|{s}': v for (r, s), v in case_totals(cells).items()}, cells=cells, findings=findings), f, ensure_ascii=False, indent=1,
                  default=str)
    with open(args.out + '.md', 'w', encoding='utf-8') as f:
        f.write(report(cells, findings, meta))
    pt = totals(cells, 'probe_status')
    print(f'{LABEL}: {sum(c["cases"] for c in cells)} cases, {len(cells)} cells; covered {pt["covered"]}, computed unreachable '
          f'{pt["computed, unreachable"]}, not computed {pt["not computed"]}; wrong values {sum(1 for f in findings if f["status"] == "wrong")}')


if __name__ == '__main__':
    main()
