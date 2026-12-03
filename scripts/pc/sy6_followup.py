"""sy6_followup.py: three readings SY6's first pass left open after sy6_gap.py (MIP-Syntax / Tools, modules master plan SY6, TL8,
ruling 14). CPU only, nothing is run; ids, counts and kinds only (no reply, gold, argument value or call text is written).

4. **Ruling 14's replay.** `--syntax-count`'s reader of this tree (tools/igc/syntax_guard.answer_record, read again from the run's
   ids.jsonl) over every answer call, each block against the dispatcher's reading of the same call (bfcl_rows.call_reading): the marks
   on calls that parse and fit their schema (ok, template literal) must be 0 before any ban is built; the marks on broken calls (S3, S2,
   S5) are the reach. Each mark also says whether the independent re-check (call_prefix at the marked token) agrees: ruling 14 bans
   only where both agree.
5. **What the model got wrong on the calls (TL8's reach).** Every answer the API reader calls different or hedged, and every answer
   with no call, against BFCL's possible answers (`bfcl_possible`, every alternative, any order): `accepted` when sy6_gap's relaxations
   (literal, number, string, order, BFCL's alternatives) make it right (the reader saw the canonical gold alone), else its kinds
   (call_kinds), by distinct question and set.
6. **Syntax's next set.** S4 (a ```python block no continuation parses) and S5 (a block not closed) on stored records of another bed
   (PY3), read again from its ids.jsonl, by distinct question, place and whether the answer finished right.

  python -I scripts/pc/sy6_followup.py --records RUN/records.json --rows ROWS.jsonl --tok q4b-hf --verdicts RUN/verdicts.json \
      --ids RUN/ids.jsonl [--py3 DIR ...] [--py3-rows ROWS.jsonl ...] --out sy6-followup.json
"""
import argparse
import itertools
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # -I drops the script's folder: the repository root

PRIORITY = ('malformed call', 'no call', 'missing call', 'extra call', 'wrong function', 'wrong argument name',
            'missing required argument', 'missing argument (schema-optional, the gold has no blank)', 'wrong argument value', 'other')
ALL = {'literal', 'number', 'string'}


_STD = re.compile(r"[ \,\.\/\-\_\*\^]")   # BFCL's standardize_string (BFCL_SOURCE, ast_checker.py), read 2026-12-04


def bfcl_std(s):
    """BFCL's standardize_string: spaces and `,./-_*^` taken out, lower case, `'` read as `"`."""
    return _STD.sub('', s).lower().replace("'", '"')


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _py_eq(v, a):
    """A parsed value against one alternative as BFCL's checker compares them: strings by bfcl_std, an integer written for a float
    taken, a float written for an integer refused (its type check), lists and mappings element by element."""
    if isinstance(a, str):
        return isinstance(v, str) and bfcl_std(v) == bfcl_std(a)
    if _num(a):
        if isinstance(a, int) and isinstance(v, float):
            return False
        return _num(v) and v == a
    if isinstance(a, list):
        return isinstance(v, list) and len(v) == len(a) and all(_py_eq(x, y) for x, y in zip(v, a))
    if isinstance(a, dict):
        return isinstance(v, dict) and v.keys() == a.keys() and all(_py_eq(v[k], a[k]) for k in a)
    return type(v) is type(a) and v == a


def bfcl_value(written, alt, lits):
    """A written parameter value (the call's text) against one of BFCL's alternatives (a nested mapping of per-key alternatives
    too), as BFCL's checker reads it, a template literal (`True`, `False`, `None`) read as its value (the model's format, ruling
    2026-12-03)."""
    if isinstance(alt, str):
        return bfcl_std(written) == bfcl_std(alt)
    w = written.strip()
    if w in lits:
        v = lits[w]
    else:
        try:
            v = json.loads(w)
        except (ValueError, RecursionError):
            return False
    if isinstance(alt, dict) and alt and all(isinstance(x, list) for x in alt.values()):
        if not isinstance(v, dict) or not set(v) <= set(alt) or any('' not in alt[k] and k not in v for k in alt):
            return False
        return all(any(a != '' and _py_eq(v[k], a) for a in alt[k]) for k in v)
    return _py_eq(v, alt)


def bfcl_call(c, p, lits):
    (name, params), = p.items()
    if c['name'] != name:
        return False
    if any(k not in params or not any(a != '' and bfcl_value(v, a, lits) for a in params[k]) for k, v in c['arguments'].items()):
        return False
    return all(k in c['arguments'] or '' in a for k, a in params.items())


def bfcl_accepts(calls, row, lits):
    """BFCL's reading of the answer's calls against its possible answers: the same number of calls, any order."""
    from scripts.pc.sy6_gap import match
    poss = row.get('bfcl_possible') or []
    return match(calls, poss, lambda c, p: bfcl_call(c, p, lits), False)


def _required(row, name):
    for t in row.get('tools') or []:
        fn = t.get('function', t)
        if fn.get('name') == name:
            return set((fn.get('parameters') or {}).get('required') or ())
    return set()


def _pair_kinds(c, p, row, lits):
    (name, params), = p.items()
    kinds = set()
    req = _required(row, name)
    for k, v in c['arguments'].items():
        if k not in params:
            kinds.add('wrong argument name')
        elif not any(a != '' and bfcl_value(v, a, lits) for a in params[k]):
            kinds.add('wrong argument value')
    for k, a in params.items():
        if k not in c['arguments'] and '' not in a:
            kinds.add('missing required argument' if k in req else PRIORITY[7])
    return kinds


def call_kinds(calls, row, lits, gap=False):
    """['accepted'] when BFCL's reading takes the answer (bfcl_accepts; with gap=True, sy6_gap's wider relaxations instead); else
    its kinds against the possible answers by BFCL's reading, in PRIORITY's order (the pairing of calls that differs least)."""
    from scripts.pc.sy6_gap import causes_of
    if calls is None:
        return ['malformed call']
    if not calls:
        return ['no call']
    poss = row.get('bfcl_possible') or []
    if gap:
        single, together = causes_of(calls, row, lits)
        if single or together:
            return ['accepted']
    elif bfcl_accepts(calls, row, lits):
        return ['accepted']
    if len(calls) < len(poss):
        return ['missing call']
    if len(calls) > len(poss):
        return ['extra call']
    if sorted(c['name'] for c in calls) != sorted(next(iter(p)) for p in poss):
        return ['wrong function']
    best = None
    for perm in itertools.permutations(range(len(poss))) if len(poss) <= 7 else [range(len(poss))]:
        if any(calls[i]['name'] != next(iter(poss[j])) for i, j in enumerate(perm)):
            continue
        ks = set().union(*(_pair_kinds(calls[i], poss[j], row, lits) for i, j in enumerate(perm)))
        if best is None or len(ks) < len(best):
            best = ks
    best = best or {'other'}
    return [k for k in PRIORITY if k in best]


class Tally:
    def __init__(self):
        self.ans, self.q, self.qset = set(), set(), defaultdict(set)

    def add(self, rid, sample, set_name):
        self.ans.add((rid, sample))
        self.q.add(rid)
        self.qset[set_name].add(rid)

    def out(self):
        return dict(answers=len(self.ans), questions=len(self.q), questions_by_set={s: len(v) for s, v in sorted(self.qset.items())})


def _out(t):
    return {k: v.out() for k, v in sorted(t.items())}


def tools_reach(records, rows, verdicts, tok):
    """Item 5: the reader-different, hedged and no-call answers by kind."""
    from tools.igc.answer_check import key
    from tools.igc.suite_score import answered, tool_calls
    from scripts.pc.bfcl_rows import literals_of
    lits = literals_of(tok)
    groups = defaultdict(lambda: defaultdict(Tally))
    first = defaultdict(lambda: defaultdict(Tally))
    picked = defaultdict(Tally)
    gap_only, model_err = defaultdict(Tally), defaultdict(Tally)
    for r in records:
        row = rows.get(r['id'])
        if row is None:
            continue
        v = (verdicts.get(key(r)) or {}).get('verdict')
        calls = tool_calls(r['text']) if answered(r['text']) else None
        tags = ['reader %s' % v] if v in ('different', 'hedged') else []
        tags += ['no call'] if answered(r['text']) and calls == [] else []
        tags += ['malformed call'] if answered(r['text']) and calls is None else []
        if not tags:
            continue
        if v not in ('different', 'hedged'):
            tags.append('outside the reader-different / hedged answers (reader %s)' % v)
        ks = call_kinds(calls, row, lits) if answered(r['text']) else ['no reply after the thinking']
        if ks == ['accepted']:
            gap_only['accepted by BFCL\'s reading'].add(r['id'], r['sample'], row.get('set'))
        elif calls and call_kinds(calls, row, lits, gap=True) == ['accepted']:
            gap_only['accepted only by sy6_gap\'s wider relaxations (counted as the model\'s)'].add(r['id'], r['sample'], row.get('set'))
        if ks != ['accepted']:
            ks_t = 'not accepted by BFCL\'s reading'
            for t in tags:
                if t.startswith('reader'):
                    model_err[ks_t].add(r['id'], r['sample'], row.get('set'))
        for t in tags + ['union']:
            picked[t].add(r['id'], r['sample'], row.get('set'))
            first[t][ks[0]].add(r['id'], r['sample'], row.get('set'))
            for k in ks:
                groups[t][k].add(r['id'], r['sample'], row.get('set'))
    return dict(groups={t: v.out() for t, v in sorted(picked.items())},
                acceptance=_out(gap_only), reader_different_or_hedged_not_accepted=_out(model_err),
                first_kind={t: _out(v) for t, v in sorted(first.items())},
                every_kind={t: _out(v) for t, v in sorted(groups.items())},
                priority=list(PRIORITY))


def ban_replay(tok, records, rows, ids_lines):
    """Item 4: every answer call's block by this tree's reader against the dispatcher's reading; marks with the re-check's word."""
    from tools.igc import tool_dispatch as td
    from tools.igc.syntax_guard import call_spec, call_state
    from scripts.pc.bfcl_rows import call_reading
    from scripts.pc.syntax_counts import calls_in, reread
    from scripts.pc.sy6_gap import segment
    g = td.grammar_for(tok)
    n = reread(tok, records, rows, ids_lines)
    out_ids = {}
    for line in ids_lines:
        if line.strip():
            d = json.loads(line)
            out_ids[(d['id'], d.get('sample', 0))] = d['out_ids']
    table, marks, mismatched, ncalls = defaultdict(Tally), [], 0, Counter()
    for rec in records:
        row = rows.get(rec['id'])
        syn = rec.get('syntax')
        if row is None or not isinstance(syn, dict):
            continue
        calls = calls_in(rec['text'], g)
        blocks = [b for b in syn['blocks'] if b.get('kind') == 'call']
        if len(calls) != len(blocks):
            mismatched += 1
            continue
        ids = out_ids.get((rec['id'], rec.get('sample', 0))) or []
        spec = call_spec(tok, row.get('tools') or [])
        for b, (place, call) in zip(blocks, calls):
            reading = 'S5' if call is None else call_reading(tok, row.get('tools') or [], call)
            marked = b.get('broken_at') is not None
            ncalls[reading] += 1
            table['%s %s, %s' % (place, reading, 'marked' if marked else 'not marked')].add(rec['id'], rec.get('sample', 0), row.get('set'))
            if marked:
                prefix = tok.decode(ids[b['open_at'] + 1:b['broken_at'] + 1])
                agree = call_state(prefix, spec)[0] == 'broken' if spec is not None else None
                marks.append(dict(id=rec['id'], sample=rec.get('sample', 0), place=place, dispatcher=reading, reason=b.get('reason'),
                                  segment=segment(tok.decode(ids[b['open_at']:b['broken_at'] + 1])), recheck_agrees=agree))
    ok_marks = [m for m in marks if m['dispatcher'] in ('ok', 'template literal')]
    return dict(answers_read_again=n, records_where_blocks_and_calls_do_not_line_up=mismatched, by_reading=_out(table),
                calls=sum(ncalls.values()), calls_by_reading=dict(sorted(ncalls.items())),
                marks=len(marks), marks_on_calls_that_parse_and_fit=len(ok_marks),
                marks_on_broken_calls=len(marks) - len(ok_marks),
                would_ban_on_calls_that_parse_and_fit=sum(bool(m['recheck_agrees']) for m in ok_marks),
                would_ban_on_broken_calls=sum(bool(m['recheck_agrees']) for m in marks if m not in ok_marks),
                mark_list=marks)


def py_blocks(tok, dirs, rows):
    """Item 6: S4 / S5 per ```python block on another bed's records, read again from its ids.jsonl."""
    from scripts.pc.syntax_counts import reread
    t, nb = defaultdict(Tally), Counter()
    n_ans, qs, flags = 0, set(), set()
    for d in dirs:
        recs = json.loads((Path(d) / 'records.json').read_text(encoding='utf-8'))
        lines = (Path(d) / 'ids.jsonl').read_text(encoding='utf-8').splitlines()
        reread(tok, recs, rows, lines)
        out_ids = {}
        for line in lines:
            if line.strip():
                x = json.loads(line)
                out_ids[(x['id'], x.get('sample', 0))] = x['out_ids']
        arm = Path(d) / 'arm.json'
        if arm.exists():
            flags.add('--execute' in arm.read_text(encoding='utf-8') or '"execute": true' in arm.read_text(encoding='utf-8'))
        for r in recs:
            row = rows.get(r['id'])
            if row is None:
                continue
            n_ans += 1
            qs.add(r['id'])
            fin = 'right' if r.get('right') else 'wrong'
            ids = out_ids.get((r['id'], r.get('sample', 0))) or []
            for b in (r.get('syntax') or {}).get('blocks', []):
                if b.get('kind') != 'python':
                    continue
                base = '%s python' % b.get('place')
                st = row.get('set')
                t[base + ' blocks'].add(r['id'], r['sample'], st)
                nb[base + ' blocks'] += 1
                if b.get('broken_at') is not None:
                    nb[base + ' S4'] += 1
                    whole = block_code(tok, ids, b)
                    parses = 'whole block text unread (not closed)' if whole is None else _parses(whole)
                    for k in (' S4', ' S4, answer finished ' + fin, ' S4, finish ' + str(r.get('finish')), ' S4, ' + parses,
                              ' S4, reason: ' + str(b.get('reason'))):
                        t[base + k].add(r['id'], r['sample'], st)
                    nb[base + ' S4, ' + parses] += 1
                if b.get('close_at') is None:
                    t[base + ' S5'].add(r['id'], r['sample'], row.get('set'))
    return dict(answers=n_ans, questions=len(qs), blocks=dict(sorted(nb.items())), counts=_out(t),
                arm_runs_blocks=sorted(flags))


def block_code(tok, ids, b):
    """The code of a ```python block (the text after its tag line, up to its close fence), or None when it is not closed."""
    if b.get('close_at') is None:
        return None
    text = tok.decode(ids[b['open_at']:b['close_at'] + 1])
    k = text.find('```')
    nl = text.find('\n', k)
    end = text.rfind('```')
    return text[nl + 1:end] if 0 <= k < nl < end else None


def _parses(code):
    """How the whole block reads, by an oracle that is not the reader: ast.parse, then compile (which also refuses, for example,
    `return` outside a function)."""
    import ast
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        try:
            ast.parse(code)
        except (SyntaxError, ValueError):
            return 'the whole block does not parse'
        try:
            compile(code, '<block>', 'exec')
        except (SyntaxError, ValueError) as e:
            return 'parses, does not compile: %s' % getattr(e, 'msg', 'error')
        return 'the whole block compiles: a reader fault'


def read_rows(paths):
    from scripts.pc.syntax_counts import read_rows as one
    rows = {}
    for p in paths:
        rows.update(one(p))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--records', required=True)
    ap.add_argument('--rows', required=True)
    ap.add_argument('--tok', required=True)
    ap.add_argument('--verdicts', required=True)
    ap.add_argument('--ids', required=True)
    ap.add_argument('--py3', nargs='*', default=[], help='run folders (records.json, ids.jsonl) of the python bed')
    ap.add_argument('--py3-rows', nargs='*', default=[])
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(a.tok)
    rows = read_rows([a.rows])
    records = json.loads(Path(a.records).read_text(encoding='utf-8'))
    verdicts = json.loads(Path(a.verdicts).read_text(encoding='utf-8'))
    report = dict(script='scripts/pc/sy6_followup.py', plan='docs/plans/2026-12-02-modules-master-plan.md SY6 / TL8 / ruling 14',
                  tools_reach=tools_reach(records, rows, verdicts, tok),
                  ban_replay=ban_replay(tok, records, rows, Path(a.ids).read_text(encoding='utf-8').splitlines()))
    if a.py3:
        report['py3_python_blocks'] = py_blocks(tok, a.py3, read_rows(a.py3_rows))
    s = json.dumps(report, indent=1)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(s + '\n', encoding='utf-8', newline='\n')
    print(s[:4000])


if __name__ == '__main__':
    sys.exit(main())
