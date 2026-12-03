"""py1_oracle.py: modules master plan PY1. The set's own programs run in the AppContainer box as the oracle: for each CRUXEval-O row
of the arm half, CPython's value of `f(<input>)` is checked against the set's gold, and the number of executed steps is recorded as
the row's difficulty. CPU only; no model, no GPU. The rows are untrusted data and the programs were written by a model (CRUXEval's
card: Code Llama 34B), so a program runs only inside the box (`serve/sandbox/isolation.py`, the wall `tir4b --box` uses; approved
for this use by the developer), never under the CPython this script runs in. Run this script with `python -I`.

What is read: only the arm half's rows file built by `scripts/pc/cruxeval_rows.py` (its sha256 checked against the ids file, every
id checked to be of the arm half). The set's own file, which holds the final half too, is never opened here.

Order: the pilot's 20 first (stage `pilot`), then the rest of the arm half in hash order (stage `arm`, resumable: rows already in the
per-row file are not run again unless their run did not finish).

Before a program runs (`refusals`, static, on the host: `ast` and `symtable` only, nothing executed), it is refused when it reads
the clock, randomness, the environment, files, the network or stdin, or reaches around those checks:
  - an import outside PURE_MODULES; a module of REFUSED_MODULES is refused with its category, any other with "unknown import",
    so over-refusal shows apart;
  - a free (not program-bound) use of a builtin of REFUSED_BUILTINS (`open`, `input`, `eval`, `exec`, `compile`, `__import__`,
    `id`, `hash`, `globals`, `vars`, `locals`, `exit`, `quit`, `breakpoint`, `help`): scope-aware through `symtable`, so a
    parameter, local or nested function of that name is the program's own and passes;
  - the name `__builtins__` or an attribute of ESCAPE_ATTRS (the routes from an object to the interpreter's globals or modules).
  The call's input is checked the same way. A syntax error is refused too.

In the box (`RUNNER`, copied into the box's own folder; one process per row, a fresh box every `chunk` rows because a box's clock
is counted over all its runs): the program is executed, then `f(<input>)` is evaluated with `sys.settrace` on; `steps` counts the
`line` events of the program's own frames during that call (library code the program calls is not counted), `calls` its `call`
events (a generator's resume counts as one), `max_depth` the deepest nesting of the program's frames. What the program prints goes
to a buffer, never to the reply; the reply is a file. The gold is read by `ast.literal_eval` in the box and compared as the set's
own scorer does, `gold == value` (`tools/igc/suite_score.cruxeval_equal`: CRUXEval's `assert {output} == {prediction}`); `strict`
beside it is `suite_score.same_value` (type and value), a diagnostic. A run the box ended (its clock, a timeout) is infrastructure:
rerun once in a fresh box, never a differ.

Constants, with their source:
  STEP_CAP 10**6   a cost bound, fixed before any row was run: a program past a million executed lines is no question a model traces
                   by hand (the pilot's longest answer was 20,480 tokens, short of one token per step), and under settrace it stays
                   within seconds; a row at the cap is status `steplimit`, reported apart, never a differ.
  RUN_TIMEOUT 120 s, BOX_SECONDS 3600 s, BOX_MEMORY 1 GiB, CHUNK 100: the box's own default memory; the clock and chunk sized so
                   that 100 runs well under the timeout cannot reach the box's clock (a cost argument, no data).

Files: per-row results (with the value's repr, outside the repository) at --out/py1-rows.jsonl; into the repository (--report) only
ids and counts: steps per id, statuses, agree / differ ids, refusals with their reasons, the step and nesting distributions by id
count, and the differs' explanations (--notes, a JSON {id: category} written after each differ was read; an id read that way is a
development row and is listed).

  python -I scripts/pc/py1_oracle.py --stage pilot
  python -I scripts/pc/py1_oracle.py --stage arm
"""
import argparse
import ast
import hashlib
import json
import shutil
import sys
import symtable
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))   # -I drops the script's folder: the repository root, for serve.sandbox
sys.path.insert(0, str(ROOT / 'scripts' / 'pc'))
from cruxeval_rows import half, make_direct_output_prompt   # noqa: E402

STEP_CAP = 10 ** 6
RUN_TIMEOUT = 120.0
BOX_SECONDS = 3600.0
BOX_MEMORY = 1 << 30
CHUNK = 100
PILOT = 20

ROWS_DIR = 'C:/Users/xenod/mip-work/sets-rows/cruxeval'
IDS_IN = 'results/modules-1201/cruxeval-rows.json'
OUT = 'C:/Users/xenod/mip-work/modules-cpu/py1'
REPORT = 'results/modules-1201/py1-oracle.json'

# Standard-library modules that read no clock, randomness, environment, file, network or stdin when imported and used as values.
PURE_MODULES = {'string', 're', 'math', 'cmath', 'collections', 'collections.abc', 'itertools', 'functools', 'operator', 'heapq',
                'bisect', 'copy', 'fractions', 'decimal', 'statistics', 'textwrap', 'unicodedata', 'array', 'typing', 'dataclasses',
                'enum', 'numbers', 'keyword', 'struct', 'json', 'base64', 'binascii', 'abc'}
REFUSED_MODULES = {
    'clock': {'time', 'datetime', 'calendar', 'zoneinfo', 'timeit', 'sched'},
    'randomness': {'random', 'secrets', 'uuid'},
    'environment': {'os', 'sys', 'platform', 'getpass', 'locale', 'sysconfig', 'ctypes', 'importlib', 'builtins', 'inspect', 'gc',
                    'site', 'signal', 'resource', 'subprocess', 'multiprocessing', 'threading', 'concurrent', 'atexit'},
    'files': {'io', 'pathlib', 'shutil', 'tempfile', 'glob', 'fileinput', 'pickle', 'shelve', 'sqlite3', 'zipfile', 'tarfile',
              'codecs', 'mmap', 'linecache'},
    'network': {'socket', 'urllib', 'http', 'requests', 'ssl', 'ftplib', 'smtplib', 'asyncio', 'select', 'selectors', 'xmlrpc',
                'webbrowser'},
}
REFUSED_BUILTINS = {'open': 'files', 'input': 'stdin', 'help': 'stdin', 'breakpoint': 'stdin', 'eval': 'dynamic code',
                    'exec': 'dynamic code', 'compile': 'dynamic code', '__import__': 'dynamic code', 'id': 'address',
                    'hash': 'hash seed', 'globals': 'introspection', 'locals': 'introspection', 'vars': 'introspection',
                    'exit': 'environment', 'quit': 'environment'}
ESCAPE_ATTRS = {'__subclasses__', '__globals__', '__builtins__', '__code__', '__closure__', '__import__', '__loader__', '__spec__',
                '__mro__', '__bases__', '__base__', 'f_globals', 'f_locals', 'f_back', 'f_builtins', 'gi_frame', 'gi_code',
                'tb_frame', 'cr_frame', '__traceback__'}


def _module_reason(name):
    top = name.split('.')[0]
    if name in PURE_MODULES or top in PURE_MODULES:
        return None
    for category, names in REFUSED_MODULES.items():
        if top in names:
            return f'{category}: import {name}'
    return f'unknown import: {name}'


def _free_refused(table):
    """The REFUSED_BUILTINS names a scope uses without the program binding them anywhere on the way out to the module."""
    out = []
    module_bound = {s.get_name() for s in table.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()}

    def walk(t):
        for s in t.get_symbols():
            name = s.get_name()
            if name not in REFUSED_BUILTINS or not s.is_referenced():
                continue
            # a function's local, parameter or a name of an enclosing function (free) is the program's own; a global the
            # module never binds is the builtin
            free = name not in module_bound if t.get_type() == 'module' else (s.is_global() and name not in module_bound)
            if free:
                out.append(f'{REFUSED_BUILTINS[name]}: {name}')
        for child in t.get_children():
            walk(child)

    walk(table)
    return out


def _tree_reasons(tree):
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out += [r for r in (_module_reason(a.name) for a in node.names) if r]
        elif isinstance(node, ast.ImportFrom):
            r = _module_reason(node.module or '')
            if r:
                out.append(r)
        elif isinstance(node, ast.Name) and node.id == '__builtins__':
            out.append('escape: __builtins__')
        elif isinstance(node, ast.Attribute) and node.attr in ESCAPE_ATTRS:
            out.append(f'escape: .{node.attr}')
    return out


def refusals(code, call_input=None):
    """Why a program (and its call's input) may not run as the oracle; [] when it may. Static: nothing is executed."""
    try:
        tree = ast.parse(code)
        table = symtable.symtable(code, '<program>', 'exec')
    except (SyntaxError, ValueError) as e:
        return [f'syntax: {type(e).__name__}']
    out = _tree_reasons(tree) + _free_refused(table)
    if call_input is not None:
        source = f'f({call_input})'
        try:
            call = ast.parse(source, mode='eval')
            ctable = symtable.symtable(source, '<call>', 'eval')
        except (SyntaxError, ValueError) as e:
            return out + [f'syntax: call input, {type(e).__name__}']
        out += [f'call input, {r}' for r in _tree_reasons(call) + _free_refused(ctable)]
    return sorted(set(out))


def cut_code(question, call_input):
    """The program inside a row's question, the set's own prompt (cruxeval_rows.make_direct_output_prompt) rebuilt to check the cut."""
    head = '[PYTHON]\n'
    tail = f'\nassert f({call_input}) == ??\n[/PYTHON]\n[ANSWER]\n'
    if not question.endswith(tail):
        raise ValueError('the question does not end with the set\'s assertion')
    at = question.rfind(head, 0, len(question) - len(tail))
    if at < 0:
        raise ValueError('no [PYTHON] block')
    code = question[at + len(head):len(question) - len(tail)]
    if make_direct_output_prompt(code, call_input) != question:
        raise ValueError('the question is not the set\'s prompt around this code')
    return code


LOOPS = (ast.For, ast.AsyncFor, ast.While)
BLOCKS = LOOPS + (ast.If, ast.With, ast.AsyncWith, ast.Try)
COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


def shape(code):
    """Static difficulty beside the steps: the deepest nesting of loops (a comprehension's every `for` counts as one), of blocks
    (loops, if, with, try and comprehension `for`s), and the number of functions."""
    tree = ast.parse(code)

    def depth(node, kinds, d=0):
        best = d
        for child in ast.iter_child_nodes(node):
            add = 0
            if isinstance(child, kinds):
                add = 1
            elif isinstance(child, COMPREHENSIONS):
                add = len(child.generators)
            best = max(best, depth(child, kinds, d + add))
        return best
    return dict(loop_depth=depth(tree, LOOPS), block_depth=depth(tree, BLOCKS),
                functions=sum(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)) for n in ast.walk(tree)))


# The program that runs inside the box. It reads job.json and writes result.json in the box's own folder; nothing it prints is read.
RUNNER = r'''import ast, io, json, os, sys
PROG = '<program>'
job = json.load(open('job.json', encoding='utf-8'))
cap = job['cap']
state = dict(steps=0, calls=0, depth=0, max_depth=0)
res = dict(python=sys.version.split()[0])


def write(extra):
    res.update(extra)
    res.update(steps=state['steps'], calls=state['calls'], max_depth=state['max_depth'])
    with open('result.json', 'w', encoding='utf-8') as fh:
        json.dump(res, fh, ensure_ascii=True)


def local(frame, event, arg):
    if event == 'line':
        state['steps'] += 1
        if state['steps'] > cap:
            sys.settrace(None)
            sys.stdout = sys.__stdout__
            state['steps'] = cap
            write(dict(status='steplimit', eq=False, strict=False))
            os._exit(0)
    elif event == 'return':
        state['depth'] -= 1
    return local


def tracer(frame, event, arg):
    if frame.f_code.co_filename != PROG:
        return None
    state['calls'] += 1
    state['depth'] += 1
    state['max_depth'] = max(state['max_depth'], state['depth'])
    return local


def same_value(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(same_value(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same_value(a[k], b[k]) for k in a)
    if isinstance(a, (set, frozenset)):
        return {(type(x), x) for x in a} == {(type(x), x) for x in b}
    return a == b


buf = io.StringIO()
ns = {'__name__': '__program__'}
sys.stdout = buf
try:
    exec(compile(job['code'], PROG, 'exec'), ns)
    call = compile('f(' + job['input'] + ')', '<call>', 'eval')
    sys.settrace(tracer)
    try:
        value = eval(call, ns)
    finally:
        sys.settrace(None)
    out = dict(status='ok')
except BaseException as e:
    sys.settrace(None)
    value, out = None, dict(status='raised', exception=type(e).__name__)
sys.stdout = sys.__stdout__
out['printed_chars'] = len(buf.getvalue())
if out['status'] == 'ok':
    try:
        gold = ast.literal_eval(job['output'])
        out['eq'] = bool(gold == value)
        out['strict'] = bool(same_value(gold, value))
    except BaseException as e:
        out.update(eq=False, strict=False, compare_error=type(e).__name__)
    try:
        text = repr(value)
    except BaseException as e:
        text = '<repr failed: %s>' % type(e).__name__
    out.update(value_type=type(value).__name__, value_repr=text[:4000], value_repr_cut=len(text) > 4000)
else:
    out.update(eq=False, strict=False)
write(out)
'''


class Runner:
    """One box at a time, renewed every `chunk` runs; `run` gives the result dict of one row."""

    def __init__(self, chunk=CHUNK):
        from serve.sandbox.isolation import Isolation, Policy
        self._start = lambda: Isolation.start(Policy(memory_bytes=BOX_MEMORY, seconds=BOX_SECONDS))
        self.chunk = chunk
        self.box = None
        self._renew()

    def _renew(self):
        self.close()
        self.box = self._start()
        (Path(self.box.workdir) / 'py1_runner.py').write_text(RUNNER, encoding='utf-8')
        self.used = 0
        self.boxes = getattr(self, 'boxes', 0) + 1

    def close(self):
        if self.box is not None:
            self.box.kill()
            self.box = None

    def _once(self, row, cap):
        if self.used >= self.chunk:
            self._renew()
        work = Path(self.box.workdir)
        (work / 'result.json').unlink(missing_ok=True)
        (work / 'job.json').write_text(json.dumps(dict(code=row['code'], input=row['input'], output=row['output'], cap=cap)),
                                       encoding='utf-8')
        r = self.box.run(['python', '-I', '-B', 'py1_runner.py'], timeout=RUN_TIMEOUT)
        self.used += 1
        if r.killed:
            return dict(status='infra', killed=r.killed)
        try:
            res = json.loads((work / 'result.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return dict(status='crash', exit_code=r.exit_code, stderr_tail=r.stderr[-400:].decode('utf-8', 'replace'))
        res['ms'] = round(r.wall_ms, 1)
        return res

    def run(self, row, cap=STEP_CAP):
        res = self._once(row, cap)
        if res['status'] in ('infra', 'crash'):   # the box, not the program: once more in a fresh box
            self._renew()
            again = self._once(row, cap)
            again['retried_after'] = res['status']
            res = again
        res['id'] = row['id']
        return res


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_arm(rows_dir, ids_in):
    """The arm half's rows in hash order, each with its code cut out; stops on a sha256 mismatch or a final-half id."""
    ids = json.loads(Path(ids_in).read_text(encoding='utf-8'))
    path = Path(rows_dir) / 'cruxeval-arm.jsonl'
    if sha256_file(path) != ids['files_sha256']['cruxeval-arm.jsonl']:
        raise SystemExit(f'{path}: sha256 is not the ids file\'s')
    rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    if [r['id'] for r in rows] != ids['arm_ids_hash_order']:
        raise SystemExit('the arm rows are not the ids file\'s, in its order')
    for r in rows:
        if half(r['id']) != 'arm':
            raise SystemExit(f'{r["id"]} is not of the arm half')
        r['code'] = cut_code(r['question'], r['input'])
        r['output'] = r['answer']
    if [r['id'] for r in rows[:PILOT]] != ids['pilot_ids']:
        raise SystemExit('the pilot is not the first 20 of the arm half')
    return rows


STEP_BANDS = ((0, 9), (10, 49), (50, 99), (100, 499), (500, 999), (1000, 9999), (10000, STEP_CAP))


def quantiles(values):
    v = sorted(values)
    if not v:
        return {}
    pick = lambda q: v[min(len(v) - 1, int(q * (len(v) - 1) + 0.5))]   # noqa: E731
    return dict(n=len(v), min=v[0], p25=pick(.25), median=pick(.5), p75=pick(.75), p90=pick(.9), max=v[-1])


def bands(values):
    return {f'{lo}-{hi}': sum(lo <= x <= hi for x in values) for lo, hi in STEP_BANDS}


def summarize(rows, results, notes):
    by_id = {r['id']: r for r in results}
    ran = [by_id[r['id']] for r in rows if r['id'] in by_id]
    refused = [x for x in ran if x['status'] == 'refused']
    ok = [x for x in ran if x['status'] != 'refused']
    agree = [x['id'] for x in ok if x.get('eq')]
    differ = [x['id'] for x in ok if not x.get('eq') and x['status'] in ('ok', 'raised')]
    steps = {x['id']: x['steps'] for x in ok if 'steps' in x}
    measured = [x for x in ok if x['status'] == 'ok']
    return dict(
        rows=len(rows), run=len(ok), refused=len(refused),
        refusals=[dict(id=x['id'], reasons=x['reasons']) for x in refused],
        status=dict(Counter(x['status'] for x in ok)),
        agree=len(agree), differ=len(differ), differ_ids=differ,
        differ_explained={i: notes.get(i) for i in differ},
        gate='pass: 0 differ' if not differ else ('pass: every differ read and explained' if all(i in notes for i in differ)
                                                  else 'open: a differ is not yet read'),
        strict_not_eq_ids=[x['id'] for x in ok if x.get('eq') and not x.get('strict')],
        steplimit_ids=[x['id'] for x in ok if x['status'] == 'steplimit'],
        retried=[dict(id=x['id'], after=x['retried_after']) for x in ok if 'retried_after' in x],
        python=sorted({x['python'] for x in ok if 'python' in x}),
        steps_quantiles=quantiles([x['steps'] for x in measured]),
        steps_bands_by_id_count=bands([x['steps'] for x in measured]),
        loop_depth_by_id_count=dict(sorted(Counter(x['loop_depth'] for x in ok if 'loop_depth' in x).items())),
        steps_per_id=steps,
        loop_depth_per_id={x['id']: x['loop_depth'] for x in ok if 'loop_depth' in x},
        calls_per_id={x['id']: x['calls'] for x in ok if 'calls' in x},
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', choices=('pilot', 'arm'), required=True)
    ap.add_argument('--rows-dir', default=ROWS_DIR)
    ap.add_argument('--ids-in', default=str(ROOT / IDS_IN))
    ap.add_argument('--out', default=OUT)
    ap.add_argument('--report', default=str(ROOT / REPORT))
    ap.add_argument('--notes', default=None, help='JSON {id: category}: the differs read and explained')
    a = ap.parse_args()
    rows = load_arm(a.rows_dir, a.ids_in)
    todo = rows[:PILOT] if a.stage == 'pilot' else rows
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    per_row = out / 'py1-rows.jsonl'
    done = {}
    if per_row.exists():
        for line in per_row.read_text(encoding='utf-8').splitlines():
            if line.strip():
                x = json.loads(line)
                if x['status'] not in ('infra', 'crash'):
                    done[x['id']] = x
    runner = None
    try:
        with per_row.open('a', encoding='utf-8', newline='\n') as fh:
            for r in todo:
                if r['id'] in done:
                    continue
                reasons = refusals(r['code'], r['input'])
                if reasons:
                    res = dict(id=r['id'], status='refused', reasons=reasons)
                else:
                    runner = runner or Runner()
                    res = runner.run(r)
                    res.update(shape(r['code']))
                done[r['id']] = res
                fh.write(json.dumps(res, ensure_ascii=True, sort_keys=True) + '\n')
                fh.flush()
    finally:
        if runner:
            runner.close()
    notes = json.loads(Path(a.notes).read_text(encoding='utf-8')) if a.notes else {}
    results = list(done.values())
    report = dict(
        plan='docs/plans/2026-12-02-modules-master-plan.md PY1', script='scripts/pc/py1_oracle.py',
        rows_file_sha256=sha256_file(Path(a.rows_dir) / 'cruxeval-arm.jsonl'), step_cap=STEP_CAP,
        step_cap_source='a cost bound fixed before any row was run (module docstring)',
        steps_meaning="line events of the program's own frames during the call f(<input>), box CPython " +
                      ', '.join(sorted({x.get('python', '') for x in results if x.get('python')})),
        compare='gold == value in the box (suite_score.cruxeval_equal); strict = suite_score.same_value, a diagnostic',
        pilot=summarize(rows[:PILOT], results, notes),
        # the arm half is summarized whenever every one of its rows is in the per-row file, whichever stage was asked
        arm_half=summarize(rows, results, notes) if all(r['id'] in done for r in rows) else None,
        development_rows_read_for_differs=sorted(notes),
    )
    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    Path(a.report).write_text(json.dumps(report, indent=1), encoding='utf-8', newline='\n')
    s = report['arm_half'] or report['pilot']
    print('rows', s['rows'], 'run', s['run'], 'refused', s['refused'], 'agree', s['agree'], 'differ', s['differ'],
          'status', s['status'], 'steps', s['steps_quantiles'], 'gate', s['gate'])


if __name__ == '__main__':
    sys.exit(main())
