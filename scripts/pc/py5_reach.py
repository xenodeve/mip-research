"""py5_reach.py: modules master plan PY5's reach, a count before anything is built (no MIP code, no model, CPU only).

PY5 would check a trace claim: a line of the thinking that states a variable's value at a point of the question's program. Before it is
built, this counts how many wrong answers on record it could reach (AGENTS.md, "Evidence before mechanisms"): for each answer, the
program of its question is run under a tracer **in the AppContainer box** (serve/sandbox/isolation.py, the wall of py1_oracle; the
programs were written by a model, so they never run under this CPython), recording every value each local variable of the program's
frames takes (a snapshot at every `line` and `return` event). Then the thinking is read for claims `NAME = LITERAL` and the first
false one is found.

The reader, fixed before the first run (READER below, written into the result):
  - the thinking: the text before the last `</think>` (the whole text when there is none: a stuck answer), lines outside ``` fences;
    a line that appears verbatim (stripped) in the program's code is skipped (the model quoting the code);
  - a claim: `NAME <op> RHS` with <op> one of `=` (not `==`, `!=`, `<=`, `>=`, `+=`, ...), `becomes`, `is now`, `is`; NAME a whole
    identifier, preceded by the line's start, a space, `(`, `,`, a backtick or `$` (never `.` or `[`: `s[0] = ` and `obj.x = ` are
    not a variable's value), and NAME one of the program's traced locals (the function's name and `.0` excluded);
  - RHS: the longest prefix that `ast.literal_eval` reads, after stripping markdown (`` ` ``, `$`, `**`), and only when what follows it
    is empty or begins with `,` `;` `.` (then a space or the end) `(` (after a space) `->` `→` `—` or the words and, so, which, then,
    since, because, for, at, after, in (so `5 + 3` is never read as 5);
  - false: the stated value equals (Python `==`, the set's own comparison) **no** value that variable takes anywhere in the trace. That
    is false under every reading of the point, so it is exact; any other claim is unknown (a value the variable takes at some point
    may be stated at the wrong point: not counted). A variable whose snapshot is not a literal (repr not read by literal_eval) gives
    unknown.
Reach for stuck answers: the loop onset by tir4b.loop_start's algorithm on the answer's tokens (the start of the repeated run), mapped
to a character offset by decoding; whether the first false line comes before it. An answer with no exact cycle at its end is counted
apart.

Values, golds, intermediate values and reply text are compared in code only and never printed; traces stay in the work folder (--work).
The result (--out) holds ids and counts. 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer records.

  python -I scripts/pc/py5_reach.py --out results/modules-1201/py5-reach.json
"""
import argparse
import ast
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
W = Path('C:/Users/xenod/mip-work')

READER = dict(
    ops=['=', 'becomes', 'is now', 'is'],
    before_name='line start, space, (, comma, backtick, $',
    after_literal=['', ',', ';', '. ', '(', '->', '→', '—', 'and', 'so', 'which', 'then', 'since', 'because', 'for', 'at', 'after', 'in'],
    false='the stated value == no value the variable takes in the trace',
    skip=['``` fences', 'lines verbatim in the program code', 'names not traced locals', 'the function name, .0'])

CLAIM = re.compile(r'(?:^|(?<=[\s(,`$*]))([A-Za-z_][A-Za-z_0-9]*)`?\$?\s*(?:(?<![=!<>+\-*/%&|^:])=(?!=)|\bbecomes\b|\bis now\b|\bis\b)\s*')
TAIL_OK = re.compile(r'^(?:$|[,;]|\.(?:\s|$)|\s*\(|->|→|—|(?:and|so|which|then|since|because|for|at|after|in)\b)')

RUNNER = r'''import json, sys
PROG = '<program>'
job = json.load(open('job.json', encoding='utf-8'))
seen = {}
state = dict(events=0, cut=False)
CAP_EVENTS, CAP_VALUES, CAP_REPR = 200000, 500, 4000


def snap(frame):
    for name, v in list(frame.f_locals.items()):
        vals = seen.setdefault(name, [])
        if len(vals) >= CAP_VALUES:
            state['cut'] = True
            continue
        try:
            r = repr(v)
        except BaseException:
            r = None
        if r is not None and len(r) > CAP_REPR:
            r, state['cut'] = None, True
        if r not in vals:
            vals.append(r)


def local(frame, event, arg):
    if event in ('line', 'return'):
        state['events'] += 1
        if state['events'] > CAP_EVENTS:
            state['cut'] = True
            return None
        snap(frame)
    return local


def tracer(frame, event, arg):
    if frame.f_code.co_filename != PROG:
        return None
    return local


ns = {'__name__': '__program__'}
import io
sys.stdout = io.StringIO()
status = 'ok'
try:
    exec(compile(job['code'], PROG, 'exec'), ns)
    call = compile('f(' + job['input'] + ')', '<call>', 'eval')
    sys.settrace(tracer)
    try:
        eval(call, ns)
    finally:
        sys.settrace(None)
except BaseException as e:
    sys.settrace(None)
    status = 'raised ' + type(e).__name__
sys.stdout = sys.__stdout__
fn = [n for n, v in ns.items() if callable(v) and getattr(getattr(v, '__code__', None), 'co_filename', '') == PROG]
with open('result.json', 'w', encoding='utf-8') as fh:
    json.dump(dict(status=status, seen=seen, cut=state['cut'], events=state['events'], functions=fn), fh, ensure_ascii=True)
'''


class TraceBox:
    def __init__(self):
        from serve.sandbox.isolation import Isolation, Policy
        self.box = Isolation.start(Policy(memory_bytes=1 << 30, seconds=3600))
        (Path(self.box.workdir) / 'py5_runner.py').write_text(RUNNER, encoding='utf-8')

    def run(self, code, call_input):
        work = Path(self.box.workdir)
        (work / 'result.json').unlink(missing_ok=True)
        (work / 'job.json').write_text(json.dumps(dict(code=code, input=call_input)), encoding='utf-8')
        r = self.box.run(['python', '-I', '-B', 'py5_runner.py'], timeout=120)
        if r.killed:
            return dict(status='infra')
        try:
            return json.loads((work / 'result.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return dict(status='crash')

    def close(self):
        self.box.kill()


def literal_prefix(rest):
    """The longest prefix of `rest` that ast.literal_eval reads and that TAIL_OK allows after it, or (None, None)."""
    rest = rest.replace('**', '')
    cuts = sorted({i for i in range(1, len(rest) + 1) if i == len(rest) or rest[i] in ' ,;.)]}`$→—-\t'}, reverse=True)[:400]
    for i in cuts:
        s = rest[:i].strip().strip('`$').strip()
        if not s or s[-1] in ',.;':   # `0,` is no tuple and `3.` no float in prose: the shorter cut reads them
            continue
        try:
            v = ast.literal_eval(s)
        except Exception:   # noqa: BLE001
            continue
        tail = rest[i:].lstrip('`$ ')
        if TAIL_OK.match(tail):
            return v, s
    return None, None


def eq(a, b):
    try:
        return bool(a == b)
    except Exception:   # noqa: BLE001
        return False


def claims(thinking, code, names):
    """Each (char offset, name, value) the reader reads in the thinking."""
    code_lines = {ln.strip() for ln in code.split('\n') if ln.strip()}
    out, fence, pos = [], False, 0
    for line in thinking.split('\n'):
        at, pos = pos, pos + len(line) + 1
        fenced = fence or line.lstrip().startswith('```')
        if line.count('```') % 2 == 1:
            fence = not fence
        if fenced or line.strip() in code_lines:
            continue
        for m in CLAIM.finditer(line):
            name = m.group(1)
            if name not in names:
                continue
            v, s = literal_prefix(line[m.end():])
            if s is None:
                continue
            out.append((at + m.start(1), name, v))
    return out


def onset(tokens, longest=4096):
    """tir4b.loop_start's algorithm, returning where the repeated run begins (its first round), or None."""
    for period in range(1, min(longest, len(tokens) // 2) + 1):
        if tokens[-1] != tokens[-1 - period]:
            continue
        i = len(tokens) - period - 1
        while i >= 0 and tokens[i] == tokens[i + period]:
            i -= 1
        if len(tokens) - (i + 1) >= 4 * period:
            return i + 1
    return None


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', required=True)
    p.add_argument('--work', default=str(W / 'modules-cpu/py5'))
    a = p.parse_args()
    from scripts.pc.py1_oracle import refusals
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(str(W / 'q4b-hf'))
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    box = json.loads((W / 'modules-cpu/py4/box.json').read_text(encoding='utf-8'))
    bank = [json.loads(l) for l in (W / 'modules-cpu/py4/fork-bank-py4d.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    bank_keys = {f"{f['id']}#{f['sample']}" for f in bank}
    units = []   # (group, key, id, record, out_ids)
    for c in ('02', '03', '04'):
        d = W / f'bed4/fp-py4a2-{c}/py4a'
        recs = {f"{x['id']}#{int(x.get('sample', 0))}": x for x in json.loads((d / 'records.json').read_text(encoding='utf-8'))}
        ids = {}
        for line in (d / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
            if line.strip():
                j = json.loads(line)
                ids[f"{j['id']}#{int(j.get('sample', 0))}"] = j['out_ids']
        for k, x in recs.items():
            if k in bank_keys:
                units.append(('bank (stop, wrong, returned)', k, x['id'], x, ids[k]))
            if x.get('finish') == 'stuck':
                units.append(('stuck', k, x['id'], x, ids[k]))
            if x.get('right'):   # the reader's fires on right answers: a precision proxy, not part of the reach
                units.append(('right (the reader on right answers)', k, x['id'], x, ids[k]))
    need = sorted({u[2] for u in units})
    trace_file = work / 'traces.json'
    traces = json.loads(trace_file.read_text(encoding='utf-8')) if trace_file.exists() else {}
    tb = None
    for i in need:
        if i in traces and traces[i].get('status') == 'ok':
            continue
        rec = box[i]
        why = refusals(rec['code'], rec['input'])
        if why:
            traces[i] = dict(status='refused')
            continue
        tb = tb or TraceBox()
        traces[i] = tb.run(rec['code'], rec['input'])
        trace_file.write_text(json.dumps(traces), encoding='utf-8')
    if tb:
        tb.close()
    rows = []
    for group, k, qid, x, out_ids in units:
        tr = traces.get(qid) or {}
        text = x.get('text') or ''
        close = text.rfind('</think>')
        thinking = text[:close] if close >= 0 else text
        diag = Counter()
        row = dict(group=group, key=k, id=qid, family=qid.split('-')[0], suite=x.get('suite'), trace=tr.get('status'), trace_cut=tr.get('cut'))
        if tr.get('status') != 'ok':
            rows.append(row)
            continue
        vals, unread = {}, set()
        for name, reprs in tr['seen'].items():
            got = []
            for r in reprs:
                try:
                    got.append(ast.literal_eval(r))
                except Exception:   # noqa: BLE001
                    unread.add(name)
            vals[name] = got
        names = set(vals) - set(tr.get('functions') or ()) - {'.0'}
        cl = claims(thinking, box[qid]['code'], names)
        verdicts = []
        for at, name, v in cl:
            if name in unread or tr.get('cut'):
                verdicts.append((at, 'unknown'))
            elif any(eq(v, t) for t in vals[name]):
                verdicts.append((at, 'a traced value'))
            else:
                verdicts.append((at, 'false'))
                kinds = {type(t).__name__ for t in vals[name]}
                diag['false: a value another variable takes'] += any(eq(v, t) for n2, vs in vals.items() if n2 != name for t in vs)
                diag['false: a type the variable never has'] += type(v).__name__ not in kinds
                diag['false'] += 1
        first_false = next((at for at, vd in verdicts if vd == 'false'), None)
        row.update(diag=dict(diag), claims=len(cl), traced=sum(vd == 'a traced value' for _, vd in verdicts),
                   false=sum(vd == 'false' for _, vd in verdicts), unknown=sum(vd == 'unknown' for _, vd in verdicts),
                   first_false_share=None if first_false is None else round(first_false / max(1, len(thinking)), 3))
        if group == 'stuck':
            o = onset(out_ids)
            if o is None:
                row['loop'] = 'no exact cycle at the end'
            else:
                oc = len(tok.decode(out_ids[:o]))
                row['loop_onset_share'] = round(oc / max(1, len(text)), 3)
                row['loop'] = 'no false line' if first_false is None else (
                    'first false line before the loop' if first_false < oc else 'first false line inside the loop')
        rows.append(row)

    def agg(sel):
        q = lambda s: len({r['id'] for r in s})   # noqa: E731
        read = [r for r in sel if r.get('claims')]
        fal = [r for r in sel if r.get('false')]
        d = dict(answers=len(sel), questions=q(sel), traced_ok=sum(r.get('trace') == 'ok' for r in sel),
                 answers_with_a_claim_read=len(read), questions_with_a_claim_read=q(read),
                 answers_with_a_false_line=len(fal), questions_with_a_false_line=q(fal),
                 claims=sum(r.get('claims', 0) for r in sel), claims_false=sum(r.get('false', 0) for r in sel),
                 claims_traced_value=sum(r.get('traced', 0) for r in sel), claims_unknown=sum(r.get('unknown', 0) for r in sel),
                 ids_with_a_false_line=sorted(r['key'] for r in fal),
                 by_family={s: dict(answers=sum(r['family'] == s for r in sel), questions=q([r for r in sel if r['family'] == s]),
                                    with_false=sum(r['family'] == s for r in fal), questions_with_false=q([r for r in fal if r['family'] == s]))
                            for s in sorted({r['family'] for r in sel})},
                 false_claims_diag=dict(sum((Counter(r.get('diag') or {}) for r in sel), Counter())))
        if any('loop' in r for r in sel):
            d['loop'] = {k: dict(answers=v, questions=len({r['id'] for r in sel if r.get('loop') == k}))
                         for k, v in Counter(r.get('loop') for r in sel if 'loop' in r).items()}
        return d
    groups = sorted({r['group'] for r in rows})
    out = dict(
        plan='modules master plan PY5, reach before building (a count, no mechanism)',
        build='records of 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER, (a) live chunks 02-04 (fp-py4a2-02..04, tree ef162ce)',
        date='2026-12-04', reader=READER, traces=dict(status=dict(Counter((traces.get(i) or {}).get('status') for i in need)),
                                                     cut=sum(bool((traces.get(i) or {}).get('cut')) for i in need), programs=len(need)),
        groups={g: agg([r for r in rows if r['group'] == g]) for g in groups},
        union_bank_and_stuck=agg([r for r in rows if not r['group'].startswith('right')]),
        reading=('reach is an upper bound on what PY5 could change, never a gain; the reader is not read by hand yet (its precision on a '
                 'stratified read sample is PY5 gate 1), and it fires on 85 of 178 right answers (the group "right"), so reader errors and slips the model '
                 'corrected are not yet told apart; these answers are now development rows for PY5'),
        script='scripts/pc/py5_reach.py (programs run only in the AppContainer box; values compared in code, never printed)')
    Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    (work / 'rows.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')
    print(json.dumps({g: {k: v for k, v in d.items() if k != 'ids_with_a_false_line'} for g, d in out['groups'].items()}, indent=1))
    print(json.dumps(out['traces']))


if __name__ == '__main__':
    main()
