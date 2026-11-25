"""The differential run of the ambiguity grammar (master plan C8) against MIP's readers, and its census of the stored puts.

For every expression the grammar enumerates (systematically up to a small size, then random larger ones with a seed), and for every
expression MIP evaluated in a stored run (`results/**/records.json`, the events with `expr` and `value`): the grammar's set of values, and
what each reader does with it: `tools.igc.mathexpr.evaluate`, `tools.igc.exactexpr.evaluate` and the strict second evaluator
`tools.igc.second_eval.evaluate2` (master plan I9).

Each (expression, reader) falls in one class:
  fine                 the grammar gives one value and the reader computes it
  two readings         the grammar gives two or more values and the reader computes one: a fault to read (split: a reading no convention
                       settles, or only a convention the developer has not decided)
  refused, two         the grammar gives two or more values and the reader refuses: as it should
  lost reach           the grammar gives one value and the reader refuses (by the value's kind: rational, radical/pi, other exact,
                       symbolic, tuple)
  differs              the grammar gives one value and the reader computes another: a fault in the reader or in the grammar
  undecided / outside  the grammar holds no value or does not read the notation; a reader's value there is counted, not judged

Stored puts are development rows: they find faults, they set no rule.

    python -m tools.igc.ambiguity_diff [--random 20000] [--seed 20261125] [--out results/coverage/2026-11-25-ambiguity] [--progress P]

The run is resumable: every classified expression is appended to the progress file (default `<out>.progress.jsonl`, removed when the
report is written); a run stopped and started again reads it and classifies only what is missing.
"""
import argparse
import itertools
import json
import random
import sys
import time
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

from tools.igc import ambiguity as A

ROOT = Path(__file__).resolve().parents[2]

# --------------------------------------------------------------------------------------------------------------------- the generator

# operands and joins are written from the notation (every piece the grammar has a rule for), not from any set's rows. Sizes, all fixed
# before any result was read, by cost (the run must stay within minutes on one CPU): every wrap of every operand and every join of two
# operands; two joins over the first 5 of SMALL (5^3 x 18^2 = 40,500); a wrap of a join over 10 x 5 small operands; random depth 4,
# at most 80 characters, 20,000 expressions, seed 20261125 (the date). No number here was chosen from the run's output.
OPERANDS = ['2', '3', '6', '12', '0.5', '10^2', '10^{-3}', '(1+2)', '\\frac{1}{2}', '\\frac12', '\\frac123', '\\sqrt{4}', '\\sqrt 12',
            '√2', 'x', '\\pi', 'e', '2!', '3!!', '3%', '|-2|', '\\sin 30', '\\sin 30^\\circ', '\\log 100', '\\ln 1', '2e-3', '1,234',
            '1 000', '0.333...', '\\left(\\frac{3}{5}\\right)', '\\binom{4}{2}', '2^3']
SMALL = ['2', '3', '12', '10^2', '(1+2)', '\\frac{1}{2}', 'x', '3%', '2!', '\\pi']
JOINS = ['{a}+{b}', '{a}-{b}', '{a}*{b}', '{a} \\times {b}', '{a} \\cdot {b}', '{a}/{b}', '{a} \\div {b}', '{a}{b}', '{a} {b}', '{a} mod {b}',
         '{a} \\bmod {b}', '{a} % {b}', '{a}^{b}', '{a}^{{{b}}}', '{a},{b}', '{a}·{b}', '{a} x {b}', '{a}x{b}']
WRAPS = ['{a}', '-{a}', '({a})', '{a}!', '{a}!!', '{a}%', '{a}^2', '{a}^\\circ', '\\frac{{{a}}}{{3}}', '\\sqrt{{{a}}}', '|{a}|', '\\sin {a}',
         '\\sin({a})', '\\log {a}', '\\left({a}\\right)', '\\pi({a})', '\\sqrt {a}', '√{a}', '\\sin^{{-1}}({a})', '\\arcsin({a})']


def _join(j, a, b):
    return j.replace('{a}', '\x00').replace('{b}', '\x01').replace('{{', '{').replace('}}', '}').replace('\x00', a).replace('\x01', b)


def _wrap(w, a):
    return w.replace('{a}', '\x00').replace('{{', '{').replace('}}', '}').replace('\x00', a)


def systematic():
    """(expression, form) for: every wrap of every operand; every join of two operands; two joins of three small operands; every wrap
    of a join of two small operands."""
    seen = set()

    def emit(e, form):
        if e not in seen:
            seen.add(e)
            return [(e, form)]
        return []

    out = []
    for w in WRAPS:
        for o in OPERANDS:
            out += emit(_wrap(w, o), 'wrap ' + w)
    for j in JOINS:
        for a in OPERANDS:
            for b in OPERANDS:
                out += emit(_join(j, a, b), 'join ' + j)
    for j1, j2 in itertools.product(JOINS, repeat=2):
        for a, b, c in itertools.product(SMALL[:5], repeat=3):
            out += emit(_join(j2, _join(j1, a, b), c), 'joins ' + j1 + ' ; ' + j2)
    for w in WRAPS:
        for j in JOINS:
            for a in SMALL:
                for b in SMALL[:5]:
                    out += emit(_wrap(w, _join(j, a, b)), 'wrap+join ' + w + ' ; ' + j)
    return out


def random_set(n, seed):
    rng = random.Random(seed)

    def gen(depth):
        if depth <= 0 or rng.random() < 0.3:
            return rng.choice(OPERANDS)
        if rng.random() < 0.35:
            return _wrap(rng.choice(WRAPS), gen(depth - 1))
        return _join(rng.choice(JOINS), gen(depth - 1), gen(depth - 1))

    out, seen = [], set()
    while len(out) < n:
        e = gen(4)
        if e not in seen and len(e) <= 80:
            seen.add(e)
            out.append((e, 'random'))
    return out


# --------------------------------------------------------------------------------------------------------------------- the readers

def _readers():
    sys.path.insert(0, str(ROOT))
    from tools.igc import mathexpr, exactexpr, second_eval

    def me(text):
        v = mathexpr.evaluate(text)
        return ('value', A.Num.of(v)) if v is not None else ('refused', '')

    def ex(text):
        v = exactexpr.evaluate(text)
        if v is None:
            return ('refused', '')
        out = A.Num.of(0)
        for k, c in v.t.items():
            rad, pk = k if isinstance(k, tuple) else (k, 0)
            out = out + A.Num.of(c) * A.Num.of(rad).power(A.Num.of(Fraction(1, 2))) * A.Num.atom(('pi',)).power(A.Num.of(pk))
        return ('value', out)

    def v2(text):
        try:
            v = second_eval.evaluate2(text)
        except second_eval.Irrational:
            try:
                return ('numeric', float(second_eval._evn(second_eval.parse(text))))
            except Exception as e:   # noqa: BLE001
                return ('refused', type(e).__name__)
        except second_eval.NotRead as e:
            return ('refused', str(e))
        except (ZeroDivisionError, OverflowError, RecursionError, ValueError) as e:
            return ('refused', type(e).__name__)
        if isinstance(v, tuple):
            return ('value', tuple(A.Num.of(x) for x in v))
        return ('value', A.Num.of(v))

    return {'mathexpr': me, 'exactexpr': ex, 'second_eval': v2}


def _match(got, v):
    """True / False / None (undecided): a reader's value against one grammar value."""
    kind, x = got
    if kind == 'numeric':
        if isinstance(v, tuple):
            return False
        try:
            f = float(v)
        except (OverflowError, ValueError):
            return None
        return abs(f - x) <= 1e-9 * max(1.0, abs(f), abs(x))
    return A.same(x, v)


def _value_kind(v):
    if isinstance(v, tuple):
        return 'tuple'
    return {'rational': 'rational', 'field': 'radical or pi', 'symbolic': 'symbolic', 'other': 'other exact'}[v.kind()]


def features(text):
    """the notation the expression uses, as a short signature (for counting lost reach and outside cases by notation)"""
    try:
        toks, latex = A.tokens(text)
    except A._Outside as e:
        return 'outside: ' + str(e)
    f = set()
    for t in toks:
        if t.k in ('frac', 'sqrt', 'usqrt', 'pi', 'binom', 'dots', 'deg', 'circ'):
            f.add(t.k)
        elif t.k == 'fn':
            f.add('fn ' + t.v)
        elif t.k == 'letter':
            f.add('letter')
        elif t.k == 'op' and t.v in ('%', 'mod', '!', '|', ',', 'bcomma', 'middot', '^', '_'):
            f.add(t.v)
    return ' '.join(sorted(f)) or 'plain arithmetic'


# --------------------------------------------------------------------------------------------------------------------- the run

def classify(text, readers, cache):
    an = cache.get(text)
    if an is None:
        an = A.analyse(text)
        cache[text] = an
    out = {}
    for name, fn in readers.items():
        try:
            got = fn(text)
        except Exception as e:   # noqa: BLE001 - a crash is a result
            got = ('crash', type(e).__name__)
        computed = got[0] in ('value', 'numeric')
        if an.status == 'many':
            if computed:
                which = [i for i, v in enumerate(an.values) if _match(got, v) is True]
                cls = 'two readings'
                detail = {'disputed': an.disputed, 'patterns': an.patterns, 'which': which}
            else:
                cls, detail = 'refused, two', {'patterns': an.patterns, 'disputed': an.disputed}
        elif an.status == 'one':
            if computed:
                m = _match(got, an.values[0])
                cls = 'fine' if m is True else 'differs' if m is False else 'undecided match'
                detail = {}
            else:
                cls, detail = 'lost reach', {'kind': _value_kind(an.values[0]), 'reason': got[1]}
        else:
            cls, detail = an.status + (', computed' if computed else ', refused'), {'why': an.why}
        out[name] = (cls, got, detail)
    return an, out


def _shown(got):
    kind, x = got
    if kind == 'value':
        return A.show(x)
    if kind == 'numeric':
        return f'~{x:.12g}'
    return kind + (f' ({x})' if x else '')


def record(text, readers):
    """one expression, classified, as a JSON-able record (what the aggregation and the progress file hold)"""
    an, res = classify(text, readers, {})
    vals = [A.show(v) for v in an.values]
    rec = {'t': text, 'st': an.status, 'vals': vals, 'pats': an.patterns, 'disp': an.disputed, 'why': an.why[:60],
           'kind': _value_kind(an.values[0]) if an.status == 'one' else '', 'feat': features(text), 'r': {}}
    for r, (cls, got, detail) in res.items():
        rec['r'][r] = [cls, _shown(got), detail.get('which', [])]
    return rec


def run(exprs, readers, progress=None):
    done = {}
    if progress and Path(progress).exists():
        for line in Path(progress).read_text(encoding='utf-8').splitlines():
            try:
                rec = json.loads(line)
            except ValueError:
                continue   # a line cut by a stop
            if set(rec['r']) == set(readers):
                done[rec['t']] = rec
    fh = open(progress, 'a', encoding='utf-8') if progress else None
    recs = []
    try:
        for n, (text, form) in enumerate(exprs):
            rec = done.get(text)
            if rec is None:
                rec = record(text, readers)
                if fh:
                    fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
                    if n % 200 == 0:
                        fh.flush()
            recs.append(rec)
    finally:
        if fh:
            fh.close()
    return aggregate(recs, readers)


def aggregate(recs, readers):
    tally = {r: Counter() for r in readers}
    faults = {r: defaultdict(list) for r in readers}       # (disputed, patterns) -> examples
    lost = {r: Counter() for r in readers}
    lost_ex = {r: {} for r in readers}
    differs = {r: [] for r in readers}
    outside = {r: Counter() for r in readers}
    outside_ex = {r: {} for r in readers}
    grammar = Counter()
    many_patterns = Counter()
    for rec in recs:
        text = rec['t']
        grammar[rec['st']] += 1
        if rec['st'] == 'many':
            many_patterns[(rec['disp'], tuple(rec['pats']))] += 1
        for r in readers:
            cls, got, which = rec['r'][r]
            tally[r][cls] += 1
            if cls == 'two readings':
                faults[r][(rec['disp'], tuple(rec['pats']))].append((text, got, rec['vals'], which))
            elif cls == 'lost reach':
                key = (rec['kind'], rec['feat'])
                lost[r][key] += 1
                lost_ex[r].setdefault(key, (text, rec['vals'][0]))
            elif cls == 'differs':
                differs[r].append((text, got, rec['vals'][0]))
            elif cls in ('outside, computed', 'undecided, computed'):
                key = (cls, rec['feat'], rec['why'])
                outside[r][key] += 1
                outside_ex[r].setdefault(key, (text, got))
    return {'grammar': grammar, 'tally': tally, 'faults': faults, 'lost': lost, 'lost_ex': lost_ex, 'differs': differs,
            'outside': outside, 'outside_ex': outside_ex, 'many_patterns': many_patterns}


def stored_events():
    out = []
    for f in sorted(ROOT.glob('results/**/records.json')):
        rel = f.relative_to(ROOT).as_posix()
        for r in json.loads(f.read_text(encoding='utf-8')):
            for e in r.get('events') or []:
                if 'expr' in e and 'value' in e:
                    out.append((rel, r.get('id'), r.get('sample'), r.get('right'), e))
    return out


def family(rid):
    """a question's family: its id without the last `-part` (`dm_div_big-2783` -> `dm_div_big`, `stdmath-fbf10ed4` -> `stdmath`)"""
    return str(rid).rsplit('-', 1)[0]


def stored_census(readers):
    evs = stored_events()
    questions = {(rel.split('/')[1] if '/' in rel else rel, rid) for rel, rid, _, _, _ in evs}
    qs_by_pattern = defaultdict(set)
    cache = {}
    st = Counter()
    by_pattern = Counter()
    by_pattern_ex = {}
    by_file = Counter()
    put_vs = Counter()
    for rel, rid, sample, right, e in evs:
        text = e['expr']
        an = cache.get(text)
        if an is None:
            an = A.analyse(text)
            cache[text] = an
        st[an.status] += 1
        if an.status != 'many':
            continue
        key = (an.disputed, tuple(an.patterns))
        by_pattern[key] += 1
        qs_by_pattern[key].add(rid)
        by_file[rel] += 1
        # which reading the put took: the value the record wrote, read by the grammar too
        pv = A.analyse(str(e['value']).split('\\equiv')[0]) if e.get('value') is not None else None
        which = 'not read'
        if pv is not None and pv.status == 'one':
            idx = [i for i, v in enumerate(an.values) if A.same(v, pv.values[0]) is True]
            which = 'primary reading' if idx == [0] else ('another reading' if idx else 'no reading')
        put_vs[(key, which)] += 1
        by_pattern_ex.setdefault(key, (rel, rid, sample, right, e.get('kind'), text, e['value'], [A.show(v) for v in an.values]))
    distinct = Counter(an.status for an in cache.values())
    many_q = set().union(*qs_by_pattern.values()) if qs_by_pattern else set()
    return {'events': len(evs), 'status': st, 'distinct': distinct, 'by_pattern': by_pattern, 'by_pattern_ex': by_pattern_ex,
            'by_file': by_file, 'put_vs': put_vs, 'questions': len({rid for _, rid in questions}),
            'families': sorted({family(rid) for _, rid in questions}), 'qs_by_pattern': {k: sorted(v) for k, v in qs_by_pattern.items()},
            'many_questions': sorted(many_q), 'many_families': sorted({family(q) for q in many_q})}


# --------------------------------------------------------------------------------------------------------------------- the report

def _pat(key):
    disputed, pats = key
    return ('[two readings] ' if disputed else '[convention] ') + ' + '.join(pats)


def per_reader(res, title, say):
    readers = list(res['tally'])
    say(f'## Per reader, {title}')
    say('')
    classes = ['fine', 'two readings', 'refused, two', 'lost reach', 'differs', 'undecided match', 'undecided, computed',
               'undecided, refused', 'outside, computed', 'outside, refused']
    say('| class | ' + ' | '.join(readers) + ' |')
    say('|---|' + '---|' * len(readers))
    for c in classes:
        say(f'| {c} | ' + ' | '.join(str(res['tally'][r][c]) for r in readers) + ' |')
    say('')
    say('"two readings" is a fault to read; it is split below into notation no convention settles ([two readings]) and notation '
        'only a convention settles ([convention], the table for the developer).')
    say('')
    for r in readers:
        say(f'### {r}: computed while the grammar gives two or more values')
        say('')
        fs = res['faults'][r]
        if not fs:
            say('None.')
            say('')
            continue
        say('| pattern | count | example | reader | the readings\' values (primary first) | reader took |')
        say('|---|---|---|---|---|---|')
        for key, exs in sorted(fs.items(), key=lambda kv: (not kv[0][0], -len(kv[1]))):
            t, got, vals, which = exs[0]
            took = 'primary' if which == [0] else ('reading ' + ','.join(str(w) for w in which) if which else 'none of them')
            say(f'| {_pat(key)} | {len(exs)} | `{t}` | {got} | {"; ".join(vals)} | {took} |')
        say('')
    for r in readers:
        say(f'### {r}: refused while the grammar gives one value (lost reach), by value kind and notation')
        say('')
        lo = res['lost'][r]
        say('| value kind | notation | count | example | value |')
        say('|---|---|---|---|---|')
        for key, n in lo.most_common(25):
            t, v = res['lost_ex'][r][key]
            say(f'| {key[0]} | {key[1]} | {n} | `{t}` | {v} |')
        if len(lo) > 25:
            say(f'| ... | {len(lo) - 25} more notation signatures | {sum(n for k, n in lo.most_common()[25:])} | | |')
        say('')
    for r in readers:
        d = res['differs'][r]
        say(f'### {r}: a value other than the grammar\'s one value ({len(d)})')
        say('')
        for t, got, v in d[:40]:
            say(f'- `{t}`: reader {got}, grammar {v}')
        say('')
    for r in readers:
        o = res['outside'][r]
        say(f'### {r}: computed where the grammar holds no value or does not read the notation ({sum(o.values())})')
        say('')
        for key, n in o.most_common(15):
            t, got = res['outside_ex'][r][key]
            say(f'- {key[0]}, {key[1]} ({key[2]}): {n}, e.g. `{t}` -> {got}')
        say('')


def report(gen, res, sres, stored, readers, meta):
    L = []
    say = L.append
    say('# The ambiguity grammar against MIP\'s readers (master plan C8)')
    say('')
    say(f"Run {meta['date']} on branch `{meta['branch']}` at `{meta['commit']}`, CPU only, {meta['seconds']:.0f} s. "
        'Generated by `python -m tools.igc.ambiguity_diff`; the grammar is `tools/igc/ambiguity.py`. Readers: `mathexpr.evaluate`, '
        '`exactexpr.evaluate` (degrees and Euler\'s e off, as at a put), `second_eval.evaluate2` (the strict second evaluator of I9; '
        'where it reads a root or pi it compares in 60 digits, and here that value is matched to the grammar\'s in double precision).')
    say('')
    say(f"Expressions: {meta['n_sys']} systematic (every wrap of every operand, every join of two operands, two joins of three "
        f"small operands, a wrap of a join) and {meta['n_rand']} random (seed {meta['seed']}, depth 4, at most 80 characters); "
        f"{len(gen)} distinct. The operands, joins and wraps are written from the notation's rules, not from any set's rows.")
    say('')
    g = res['grammar']
    say('## The grammar on the generated expressions')
    say('')
    say('| status | expressions |')
    say('|---|---|')
    for k in ('one', 'many', 'undecided', 'outside'):
        say(f'| {k} | {g[k]} |')
    say('')
    per_reader(res, f'on the {len(gen)} generated expressions', say)
    per_reader(sres, f"on the {sum(stored['distinct'].values())} distinct stored expressions", say)
    say('## Stored puts (development rows: they find faults, they set no rule)')
    say('')
    s = stored
    say(f"{s['events']} events with `expr` and `value` in `results/**/records.json` ({sum(s['distinct'].values())} distinct "
        f"expressions), from **{s['questions']} distinct questions in {len(s['families'])} families** "
        f"({', '.join(s['families'])}). The grammar: " + ', '.join(f'{k} {v}' for k, v in s['status'].most_common())
        + f". The events on an expression with two or more values come from {len(s['many_questions'])} questions in "
        f"{len(s['many_families'])} families ({', '.join(s['many_families'])}).")
    say('')
    say('| pattern | events | questions | the put took | example (file, id, kind) | expression | put | readings |')
    say('|---|---|---|---|---|---|---|---|')
    for key, n in s['by_pattern'].most_common():
        ex = s['by_pattern_ex'][key]
        took = ', '.join(f'{w} {c}' for (k2, w), c in s['put_vs'].items() if k2 == key)
        say(f"| {_pat(key)} | {n} | {len(s['qs_by_pattern'][key])} | {took} | {ex[0]} {ex[1]}#{ex[2]} ({ex[4]}, answer {'right' if ex[3] else 'wrong'}) | "
            f"`{ex[5]}` | {ex[6]} | {'; '.join(ex[7])} |")
    say('')
    return '\n'.join(L) + '\n'


def _res_json(res, readers):
    return {'grammar': dict(res['grammar']), 'tally': {r: dict(res['tally'][r]) for r in readers},
            'faults': {r: [{'disputed': k[0], 'patterns': list(k[1]), 'count': len(v),
                            'examples': [{'expr': t, 'reader': got, 'values': vals, 'reader_took': which} for t, got, vals, which in v[:5]]}
                           for k, v in res['faults'][r].items()] for r in readers},
            'lost_reach': {r: [{'kind': k[0], 'notation': k[1], 'count': n, 'example': res['lost_ex'][r][k][0]}
                               for k, n in res['lost'][r].most_common(300)] for r in readers},
            'differs': {r: [{'expr': t, 'reader': g, 'grammar': v} for t, g, v in res['differs'][r]] for r in readers},
            'outside_computed': {r: [{'class': k[0], 'notation': k[1], 'why': k[2], 'count': n, 'example': res['outside_ex'][r][k][0]}
                                     for k, n in res['outside'][r].most_common()] for r in readers}}


def to_json(gen, res, sres, stored, readers, meta):
    def keyed(c):
        return [{'disputed': k[0], 'patterns': list(k[1]), 'count': n} for k, n in c.most_common()]

    out = {'meta': meta, 'generated': _res_json(res, readers), 'stored_expressions': _res_json(sres, readers),
           'many_patterns': keyed(res['many_patterns'])[:300],   # the 300 most frequent fork sets
           'stored': {'events': stored['events'], 'questions': stored['questions'], 'families': stored['families'],
                      'many_questions': stored['many_questions'], 'many_families': stored['many_families'],
                      'status': dict(stored['status']), 'distinct': dict(stored['distinct']),
                      'by_pattern': [{'disputed': k[0], 'patterns': list(k[1]), 'events': n,
                                      'example': {'file': ex[0], 'id': ex[1], 'sample': ex[2], 'right': ex[3], 'kind': ex[4], 'expr': ex[5],
                                                  'value': ex[6], 'readings': ex[7]},
                                      'questions': stored['qs_by_pattern'][k],
                                      'put_took': {w: c for (k2, w), c in stored['put_vs'].items() if k2 == k}}
                                     for k, n in stored['by_pattern'].most_common() for ex in [stored['by_pattern_ex'][k]]],
                      'by_file': dict(stored['by_file'])}}
    return json.dumps(out, separators=(",", ":"), ensure_ascii=False, default=str)


def main():
    import subprocess
    ap = argparse.ArgumentParser()
    ap.add_argument('--random', type=int, default=20000)
    ap.add_argument('--seed', type=int, default=20261125)
    ap.add_argument('--out', default='results/coverage/2026-11-25-ambiguity')
    ap.add_argument('--progress', help='progress file prefix (default: <out>)')
    args = ap.parse_args()
    prog = args.progress or str(ROOT / args.out)
    t0 = time.time()
    readers = _readers()
    sysx = systematic()
    rnd = random_set(args.random, args.seed)
    seen = {e for e, _ in sysx}
    gen = sysx + [(e, f) for e, f in rnd if e not in seen]
    res = run(gen, readers, prog + '.progress.jsonl')
    stored = stored_census(readers)
    sexprs = sorted({e['expr'] for _, _, _, _, e in stored_events()})
    sres = run([(e, 'stored') for e in sexprs], readers, prog + '.stored-progress.jsonl')
    git = lambda *a: subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()   # noqa: E731
    meta = {'date': time.strftime('%Y-%m-%d'), 'branch': git('rev-parse', '--abbrev-ref', 'HEAD'), 'commit': git('rev-parse', '--short', 'HEAD'),
            'seconds': time.time() - t0, 'n_sys': len(sysx), 'n_rand': len(rnd), 'seed': args.seed}
    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    Path(str(out) + '.md').write_text(report(gen, res, sres, stored, list(readers), meta), encoding='utf-8')
    Path(str(out) + '.json').write_text(to_json(gen, res, sres, stored, list(readers), meta), encoding='utf-8')
    for suffix in ('.progress.jsonl', '.stored-progress.jsonl'):
        Path(prog + suffix).unlink(missing_ok=True)
    print(f"{len(gen)} expressions, {meta['seconds']:.0f} s; grammar {dict(res['grammar'])}")
    for r in readers:
        print(r, dict(res['tally'][r]))
    for r in readers:
        print('stored', r, dict(sres['tally'][r]))
    print('stored', stored['events'], dict(stored['status']))


if __name__ == '__main__':
    main()
