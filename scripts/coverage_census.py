"""coverage_census.py: the census of relation lines behind the math coverage plan (docs/plans/2026-11-25-math-coverage-plan.md, section 3).
A magnifying glass, not a rule source: no rule may be written from what it counts (AGENTS.md, "Fix the case the structure allows").

Every line with a relation (`=`, `\\approx`, `\\equiv`, an order relation, `\\ne`, `\\in`, `\\implies`) is put in one class of the taxonomy
by the first notation it holds, and each relation is read the way the stream reads it (the whole text before it, the last 6,000
characters) by today's reader for that relation; the last four kinds have no reader. When a reader returns nothing, the span between
the previous relation and this one gives the reason. Class and reason are read from notation by keyword, so they are approximate.

    python scripts/coverage_census.py records OUT.json                 # results/token-channel/*/[ab]/records.json, thinking only
    python scripts/coverage_census.py math500 OUT.json --math500 PATH  # MATH-500 reference solutions (a local jsonl; never copied here)
    python scripts/coverage_census.py summary OUT.json                 # print a census file: totals, per class, refusal reasons

The MATH-500 file stays outside the repository: pass its path; nothing of its rows or answers is written into the repository by this
script (the output holds counts and at most four short example lines per class and reason: keep it outside the repository too).
"""
import argparse
import glob
import json
import os
import re
import sys
import warnings
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.setrecursionlimit(5000)
warnings.filterwarnings('ignore')

REL = re.compile(r'\\approx|≈|\\equiv|≡|\\leq?(?![A-Za-z])|\\geq?(?![A-Za-z])|\\lt(?![A-Za-z])|\\gt(?![A-Za-z])|\\neq?(?![A-Za-z])|≤|≥|≠'
                 r'|<=|>=|!=|==|\\in(?![A-Za-z])|∈|\\implies|\\Rightarrow|\\Longrightarrow|⇒|\\iff|\\Leftrightarrow|(?<![<>!=\\-])=(?!=)|(?<![<\-])<(?![-=])|(?<![-=])>(?!=)')


def rel_kind(tok):
    if tok == '=':
        return '='
    if tok in ('\\approx', '≈'):
        return 'approx'
    if tok in ('\\equiv', '≡'):
        return 'equiv'
    if tok in ('\\in', '∈'):
        return 'in'
    if tok in ('\\implies', '\\Rightarrow', '\\Longrightarrow', '⇒', '\\iff', '\\Leftrightarrow'):
        return 'implies'
    if tok in ('\\ne', '\\neq', '≠', '!=', '=='):
        return 'neq'
    return 'order'


# the taxonomy's classes, in priority order: the first whose notation is on the line
CLASSES = [
    ('calculus', r'\\int|\\lim|\\frac\{d\}\{d|\\frac\{d[a-z]\}|\bd/dx|\bderivative|\bintegral|[a-zA-Z]\'\(|\\prime|\\partial'),
    ('vectors-matrices', r'\\begin\{[pbvBV]?matrix\}|\\vec|\\mathbf\{[a-z]\}|\\det\b|\bmatrix|\bvector|\\times\s*\\begin|\\langle'),
    ('complex', r'(?<![A-Za-z\\])\d*i\^|\d\s*i\b|(?<![A-Za-z\\])i\s*[+\-]|\\overline\{z\}|\bcomplex\b|\\operatorname\{(?:Re|Im)\}|\|z\||\bz\^|\\bar\{z\}|e\^\{i'),
    ('trigonometry', r'\\(?:sin|cos|tan|cot|sec|csc|arcsin|arccos|arctan)\b|\b(?:sin|cos|tan|arcsin|arccos|arctan)\s*\(|\^\s*\{?\s*\\circ|°|\bradian'),
    ('sets-logic', r'\\cup|\\cap|\\subset|\\emptyset|\\setminus|\\\{[^}]*,|\\mathbb\{|\\forall|\\exists|\\neg|\\land|\\lor'),
    ('counting', r'\\binom|\\choose|\d!|\)!|\bC\(\d|\bP\(\d|\bpermutation|\bcombination|\bways\b|\barrangement'),
    ('probability', r'\bP\(|\\Pr|\bprobabilit|\bE\[|\bexpected|\bE\(X'),
    ('statistics', r'\bmean\b|\bmedian\b|\baverage\b|\bstandard deviation|\bvariance|\bmode\b'),
    ('sequences-series', r'\\sum|\\prod|\ba_\{?n|\ba_\{?\d|\bsequence|\bseries\b|\bterm\b|\\cdots|\\ldots'),
    ('number-theory', r'\\gcd|\\lcm|\bgcd|\blcm|\\pmod|\\bmod|\bmod\b|\\equiv|≡|\bdivisib|\bprime|\bremainder|\\mid|\bdivisor|\bfactor|\d_\{?\d+\}?|\\varphi|\bresidue|\bdigit'),
    ('geometry', r'\barea\b|\bperimeter|\btriangle|\bcircle|\bradius|\bdiameter|\\angle|\\triangle|\\overline\{[A-Z]{2}\}|\b[A-Z]{2}\s*=|\bvolume|\bsquare\b|\brectangle|\bpolygon|\bhypotenuse|\bsphere|\bcylinder|\bcone\b'),
    ('coordinates', r'\(\s*-?\d+(?:\.\d+)?\s*,\s*-?\d+(?:\.\d+)?\s*\)|\bslope|\bmidpoint|\bdistance|\bline\b|\bparabola|\bellipse|\bhyperbola|\bintercept'),
    ('logs-exponentials', r'\\log|\\ln|\blog\b|\bln\b|\be\^'),
    ('units-percent-rates', r'\\%|%|\\\$|\bkm\b|\bmiles?\b|\bhours?\b|\bminutes?\b|\bseconds?\b|\bdollars?\b|\bcents?\b|\bmeters?\b|\bfeet\b|\binch|\bmph\b|\bper\b|\brate\b'),
    ('functions', r'\b[fgh]\s*\(|\b[fgh]\^\{-1\}|\bfunction|\binverse|\bdomain|\brange\b'),
    ('polynomials-equations', r'[a-zA-Z]\^\{?\d|\bpolynomial|\broots?\b|\bsolve|\bsolution'),
    ('algebra-expressions', r'(?<![A-Za-z\\])[a-zA-Z](?![A-Za-z])'),
    ('arithmetic', r'\d'),
]
CLASSES = [(n, re.compile(p)) for n, p in CLASSES]


def klass(line):
    for n, rx in CLASSES:
        if rx.search(line):
            return n
    return 'no-number'


_TEXT = re.compile(r'\\(?:text|mathrm|textbf|operatorname)\{[^}]*\}')
_FUN = {'sin', 'cos', 'tan', 'cot', 'sec', 'csc', 'log', 'ln', 'exp', 'mod', 'gcd', 'lcm', 'det', 'max', 'min', 'arcsin', 'arccos', 'arctan'}
_GREEK = {'alpha', 'beta', 'gamma', 'theta', 'phi', 'lambda', 'omega', 'delta', 'epsilon', 'rho', 'psi', 'tau', 'mu', 'sigma'}


def left_segment(line_before):
    """The span between the previous relation (or `$`, `:`, the line's start) and this relation."""
    cut = 0
    for m in REL.finditer(line_before):
        cut = m.end()
    for m in re.finditer(r'\$|\\\(|\\\[|:\s', line_before):
        if m.end() > cut:
            cut = m.end()
    return line_before[cut:].strip()


def refusal(seg):
    """The reason a reader gave nothing, read from the span before the relation (approximate, by notation)."""
    raw = seg.strip()
    s = re.sub(r'(?:\\\\|&)\s*$', '', raw).strip().strip('$').strip()
    s = re.sub(r'^&', '', s).strip()
    if not s:
        return 'chain step: the left side is on an earlier line (&=)' if '&' in raw else 'nothing before the relation'
    if '\\boxed' in s:
        return 'a boxed answer'
    if re.fullmatch(r'[-−]?\(?\s*-?\d[\d,]*(?:\.\d+)?\s*\)?\s*(?:\\%|%|\^\\circ|\^\{\\circ\})?', s):
        return 'a lone number (nothing to compute)'
    if re.search(r'\\int|\\lim|\\frac\{d|\\partial|\\prime|\'', s):
        return 'calculus notation'
    if re.search(r'\\\{|\\cup|\\cap|\\setminus', s):
        return 'set notation'
    if re.search(r'\\begin\{|\\vec|\\langle|\\mathbf|\\overrightarrow', s) or re.fullmatch(r'\(.*,.*\)', s):
        return 'tuple, vector or matrix'
    body = _TEXT.sub(' WORD ', s)
    cmds = re.findall(r'\\([A-Za-z]+)', body)
    runs = re.findall(r'[A-Za-z]+', re.sub(r'\\[A-Za-z]+', ' ', body))
    if 'WORD' in runs or any(len(r) >= 3 and r.islower() and re.search('[aeiouy]', r) and r not in _FUN for r in runs):
        return 'words'
    syms = [r for r in runs if r not in _FUN]
    greek = [c for c in cmds if c in _GREEK]
    if syms or greek:
        if all(r == 'i' for r in syms) and not greek:
            return 'complex unit i'
        if re.fullmatch(r"\\?[A-Za-z]+(?:_\{?[\w,]+\}?)?'?(?:\^\{?\w+\}?)?|[A-Za-z]+\s*\([^()]*\)", s):
            return 'a name (a binding or a definition)'
        return 'free symbol'
    if re.search(r'\\(?:pi|log|ln|sin|cos|tan|arc\w+|sec|csc|cot|exp)|π|\be\^', s):
        return 'constant or function with no exact value here'
    if re.search(r'\.\.\.|\\ldots|\\cdots|…', s):
        return 'an ellipsis (a pattern, not a closed expression)'
    if re.search(r'\d', s):
        return 'closed number expression, refused by a rule'
    return 'other'


def read_rel(kind, text_before, tok):
    """(read?, the reader's value or a reason) for one relation, by today's reader for it."""
    from tools.igc.approx_put import approx_found
    from tools.igc.relation_put import equiv_value
    from tools.igc.tir4b import inline_found
    ctx = text_before[-6000:]
    try:
        if kind == '=':
            got = inline_found(ctx, use_mathbackend=True)
        elif kind == 'approx':
            got = approx_found(ctx)
        elif kind == 'equiv':
            got = equiv_value(ctx + tok)
        else:
            return False, 'no reader for this relation'
    except Exception as e:
        return False, f'crash {type(e).__name__}'
    return got is not None, got


def texts(source, math500=None):
    if source == 'records':
        for f in sorted(glob.glob('results/token-channel/*/[ab]/records.json')):
            for r in json.load(open(f, encoding='utf-8')):
                yield f'{f}:{r["id"]}:{r.get("sample")}', 'arith' if r['suite'] == 'arith' else 'stdmath', r['text'].split('</think>')[0]
    else:
        for line in open(math500, encoding='utf-8'):
            r = json.loads(line)
            yield r['unique_id'], r['subject'], r['solution']


def census(source, out, math500=None, only=None):
    cnt, by_class, reasons, examples, lines_total = Counter(), defaultdict(Counter), defaultdict(Counter), defaultdict(list), Counter()
    n_texts = 0
    for tid, group, text in texts(source, math500):
        if only and group != only:
            continue
        n_texts += 1
        pos = 0
        for line in text.split('\n'):
            start = pos
            pos += len(line) + 1
            ms = list(REL.finditer(line))
            if not ms:
                continue
            c = klass(line)
            lines_total[('lines', c)] += 1
            for k in {rel_kind(m.group(0)) for m in ms}:
                lines_total[('lines_with', k)] += 1
            for m in ms:
                tok = m.group(0)
                k = rel_kind(tok)
                ok, det = read_rel(k, text[:start + m.start()], tok)
                cnt[(k, 'read' if ok else 'refused')] += 1
                by_class[c][(k, 'read' if ok else 'refused')] += 1
                why = 'READ' if ok else (det if isinstance(det, str) else refusal(left_segment(line[:m.start()])))
                reasons[(k, c)][why] += 1
                if len(examples[(k, c, why)]) < 4:
                    examples[(k, c, why)].append((line[:200], str(det)[:120] if ok else left_segment(line[:m.start()])[:120]))
    res = dict(n_texts=n_texts, totals={f'{a}|{b}': v for (a, b), v in cnt.items()},
               lines={f'{a}|{b}': v for (a, b), v in lines_total.items()},
               by_class={c: {f'{a}|{b}': v for (a, b), v in d.items()} for c, d in by_class.items()},
               reasons={f'{a}|{b}': dict(d) for (a, b), d in reasons.items()},
               examples={f'{a}|{b}|{w}': v for (a, b, w), v in examples.items()})
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    return res


def summary(path):
    d = json.load(open(path, encoding='utf-8'))
    print('texts', d['n_texts'], 'totals', d['totals'])
    for rel in ['=', 'approx', 'equiv', 'order', 'neq', 'in', 'implies']:
        rows = []
        for key, rs in d['reasons'].items():
            k, c = key.split('|')
            if k == rel:
                rows.append((c, sum(rs.values()), rs.get('READ', 0), {w: n for w, n in sorted(rs.items(), key=lambda x: -x[1]) if w != 'READ'}))
        if not rows:
            continue
        print(f'\n=== {rel}: total {sum(r[1] for r in rows)}, read {sum(r[2] for r in rows)}')
        agg = Counter()
        for c, tot, rd, why in sorted(rows, key=lambda r: -r[1]):
            print(f'  {c:24s} {tot:6d} read {rd:6d}  {why}')
            agg.update(why)
        print('  refusal reasons, all classes:', dict(agg.most_common()))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('source', choices=['records', 'math500', 'summary'])
    ap.add_argument('out')
    ap.add_argument('--math500', help='path to a local MATH-500 jsonl (unique_id, subject, solution)')
    ap.add_argument('--only', help='one group: arith / stdmath for records, a subject for math500')
    a = ap.parse_args(argv)
    if a.source == 'summary':
        summary(a.out)
        return
    if a.source == 'math500' and not a.math500:
        ap.error('math500 needs --math500 PATH')
    census(a.source, a.out, a.math500, a.only)
    summary(a.out)


if __name__ == '__main__':
    main()
