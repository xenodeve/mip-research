"""candidate_check.py: is the value the model reached the question's answer? true / false / unknown, exactly, with the fact that shows
it (the developer's rulings of 2026-11-26, A B C; master plan G1, D2, G8).

The case, stated without any set's wording: a question either (1) asks for the value of one fixed computation written in symbols, or
(2) states conditions in symbols on unknowns it names and asks for the unknowns, or (3) asks to rewrite one expression in symbols
(simplify, expand, factor). A value the model states as its result is then checked without solving:
(1) equality with software's value of the computation (question_read.read_exact), under the question's one reading;
(2) substitution into every stated condition: all hold gives true; one that fails exactly gives false, with that condition and both
    sides' values at the candidate as the fact;
(3) the candidate minus the expression is identically zero (true) or not (false), in symbolic_check's class, where "not identically
    zero" is exact.
Anything else is unknown, and unknown never acts. Never where a notation has two readings (tools/igc/ambiguity.py, the parsers'
own refusals): unknown.

A decimal the model writes alone stands for any value it may be the rounded or the cut form of (sandbox_gate._same_value's
reading): it is true only when it equals the value exactly, false only when the value lies outside both forms, else unknown.

`unique` (a certificate, never a solve): the candidate is THE answer, not one value that satisfies the conditions. It holds for
(1) and (3) when true; for (2) when true and either a condition in one unknown is of degree 1 in it (one root), or the question asks
for all solutions and the distinct values given are as many as the degree of a condition's squarefree numerator (every root is
listed). A word that restricts the answer (positive, integer, smallest, ...) keeps true and false (a value that fails a stated
condition fails the restricted question too) and turns `unique` off.

    read_question(question) -> QRead            (kind 'fixed' | 'conditions' | 'identity' | None with `why`)
    check(question, value_text, qread=None) -> Verdict(status, route, fact, reason, unique)
    stated(line, qread) -> (value_text, None) | (None, why)     a candidate the model states on a finished line (strict)
    fact_line(verdict, value_text) -> str                        the fact of a false verdict as one line (C's `fact`)
    WRONG_PATH_SENTENCE                                          C's `reason` sentence (one constant)

Standard library and the MathBackend only; the tests use sympy as the oracle (tools/test_candidate_check.py).
"""
import re
from collections import namedtuple
from fractions import Fraction

Verdict = namedtuple('Verdict', 'status route fact reason unique', defaults=(None, None, '', False))
QRead = namedtuple('QRead', 'kind expr value unknowns conditions asks restricted why', defaults=(None, None, (), (), 'value', False, ''))
# conditions: tuple of Cond; asks: 'value' (one value of the unknown), 'all' (every solution), 'pair' (an ordered tuple of unknowns)
Cond = namedtuple('Cond', 'text sides rels')   # sides: tuple of (text, node); rels: the relation signs between them

# C's `reason` variant: the fixed sentence after the fact line. Fixed before any data was read (the developer's ruling, 2026-11-26:
# "the fact plus a fixed sentence that this path is wrong and another is to be tried"); plain mathematical English, names no method
# and states no value.
WRONG_PATH_SENTENCE = 'So this value is not the answer, and this path is wrong; another path is to be tried.'

# Words a question may hold around its symbols and still be read here: the grammar of asking for unknowns (written from English
# request grammar and the answer-format sentences of a written exam, not from any set's rows). A word outside both lists may change
# what is asked (`sum`, `product`, `nearest`, `how many`, a unit, a story), so the question is not read.
REQUEST_WORDS = frozenset((
    'if', 'given', 'that', 'such', 'and', 'then', 'what', "what's", 'is', 'are', 'the', 'value', 'values', 'of', 'find', 'solve',
    'for', 'compute', 'determine', 'all', 'solution', 'solutions', 'root', 'roots', 'satisfy', 'satisfies', 'satisfying', 'which',
    'does', 'do', 'equation', 'equations', 'following', 'a', 'an', 'to', 'in', 'enter', 'separated', 'by', 'commas', 'comma',
    'express', 'your', 'answer', 'as', 'common', 'fraction', 'simplest', 'form', 'radical', 'lowest', 'terms', 'reduced', 'let',
    'suppose', 'we', 'have', 'holds', 'hold', 'where', 'it', 'true', 'will', 'make', 'makes', 'number', 'numbers', 'unknown',
    'simplify', 'expand', 'factor', 'evaluate', 'calculate', 'write', 'possible', 'both', 'each', 'them', 'these', 'there',
))
# Words that restrict which value satisfying the conditions is asked: a value that fails a stated condition still fails, a value that
# satisfies them is not certified to be the one asked (`unique` off).
RESTRICTING = frozenset(('real', 'positive', 'negative', 'nonnegative', 'nonpositive', 'nonzero', 'integer', 'integers', 'whole',
                         'smallest', 'largest', 'least', 'greatest', 'distinct', 'rational', 'irrational', 'odd', 'even'))
ASK_ALL = re.compile(r'(?i)\b(?:all|roots|solutions|values)\b')
_MATH = re.compile(r'(?<!\\)\$\$(.+?)(?<!\\)\$\$|(?<![\\$])\$(?!\$)(.+?)(?<![\\$])\$|\\\((.+?)\\\)|\\\[(.+?)\\\]', re.S)
_REL = ('=', '<', '>', '≤', '≥', '≠')


def _math_segments(question):
    """[(start, end, inner text)] of the question's math, and the prose with every segment replaced by ` M `."""
    segs, prose, k = [], [], 0
    for m in _MATH.finditer(question):
        inner = next(g for g in m.groups() if g is not None)
        segs.append((m.start(), m.end(), inner))
        prose.append(question[k:m.start()])
        prose.append(' M ')
        k = m.end()
    prose.append(question[k:])
    return segs, ''.join(prose)


def _sc():
    from tools.igc import symbolic_check
    return symbolic_check


def _clean_tex(s):
    s = s.strip().strip('$').strip()
    s = re.sub(r'\\(?:left|right|displaystyle|,|;|!|:)', ' ', s)
    s = re.sub(r'\\[dt]frac', r'\\frac', s)
    s = re.sub(r'\\text\{\s*\}', ' ', s)
    s = re.sub(r'[.,;:]+\s*$', '', s.strip())
    return s.strip()


def _parse(text):
    """symbolic_check's tree of one side, or None (outside its class, or two readings: its parser refuses every such construct)."""
    sc = _sc()
    try:
        toks = sc._tokens(_clean_tex(text), 0, True)
        if not toks or any(t.kind in ('rel', 'bad', 'word') for t in toks):
            return None
        return sc._Parser(toks).parse()
    except Exception:   # noqa: BLE001 - a side the parser cannot take reads nothing
        return None


def _eval(node):
    """The MathBackend Expr of a tree, or None."""
    sc = _sc()
    try:
        ctx = sc._Ctx(sc._Work())
        v = sc._eval(node, ctx)
        if ctx.special - {'pi'} or ctx.runs or ctx.apply_ambiguous or ctx.has_pm:
            return None   # `i`, `e` (two readings), a run of letters read as a product, a function applied ambiguously, a ±
        return v
    except Exception:   # noqa: BLE001
        return None


def _relation(inner):
    """A Cond for a segment that holds relation signs at its top level, else None; ('refuse', why) when it cannot be read."""
    sc = _sc()
    try:
        toks = sc._tokens(_clean_tex(inner), 0, True)
    except Exception:   # noqa: BLE001
        return ('refuse', 'the tokenizer raised')
    if not any(t.kind == 'rel' for t in toks):
        return None
    if any(t.kind in ('bad', 'word') for t in toks):
        return ('refuse', 'a word or a construct with two readings inside the condition')
    parts, rels, cur = [], [], []
    for t in toks:
        if t.kind == 'rel':
            parts.append(cur)
            rels.append(t.val)
            cur = []
        else:
            cur.append(t)
    parts.append(cur)
    sides = []
    for p in parts:
        if not p:
            return ('refuse', 'an empty side')
        try:
            node = sc._Parser(p).parse()
        except Exception as e:   # noqa: BLE001
            return ('refuse', f'a side outside the reader\'s class ({e})')
        sides.append((inner, node))
    if any(r not in _REL for r in rels):
        return ('refuse', f'a relation the checker does not read ({rels})')
    texts = _side_texts(_clean_tex(inner), toks)
    sides = tuple((texts[k], sides[k][1]) for k in range(len(sides)))
    return Cond(_clean_tex(inner), sides, tuple(rels))


def _side_texts(s, toks):
    out, start = [], 0
    for t in toks:
        if t.kind == 'rel':
            out.append(s[start:t.start].strip())
            start = t.end
    out.append(s[start:].strip())
    return out


def _symbols(node):
    try:
        return _sc()._symbols(node)
    except Exception:   # noqa: BLE001
        return {'?'}


def read_question(question):
    """The question read once: a fixed computation, conditions on named unknowns, an expression to rewrite, or None with why."""
    if not question:
        return QRead(None, why='no question')
    q = question.strip()
    try:
        from tools.igc.question_read import read_exact
        got = read_exact(q)
    except Exception:   # noqa: BLE001
        got = None
    if got is not None:
        expr, value = got
        from tools.igc import ambiguity
        try:
            if ambiguity.ambiguous(expr):
                return QRead(None, why='the computation\'s notation has two readings')
        except Exception:   # noqa: BLE001 - the analyser does not read it: the evaluators' own refusals stand
            pass
        if isinstance(value, Fraction):
            from tools.igc.mip_planner import closing_line
            if closing_line(q)[2] == 'two readings disagree':
                return QRead(None, why='two readings of the computation disagree')
        return QRead('fixed', expr=expr, value=value)
    first = q.split('\n\nPut the final answer')[0]
    segs, prose = _math_segments(first)
    if not segs:
        return QRead(None, why='no symbols')
    words = re.findall(r"[A-Za-z][A-Za-z']*", prose.replace(' M ', ' '))
    restricted = False
    for w in words:
        lw = w.lower()
        if lw in RESTRICTING:
            restricted = True
        elif lw not in REQUEST_WORDS:
            return QRead(None, why=f'a word that may change what is asked: {lw}')
    conds, lone, exprs = [], [], []
    for _, _, inner in segs:
        c = _relation(inner)
        if isinstance(c, tuple) and c and c[0] == 'refuse':
            return QRead(None, why=c[1])
        if c is not None:
            conds.append(c)
            continue
        t = _clean_tex(inner)
        pair = re.fullmatch(r'\(\s*([A-Za-z])\s*(?:,\s*([A-Za-z])\s*)+\)', t)
        if re.fullmatch(r'[A-Za-z]', t):
            lone.append(t)
        elif pair:
            lone.append(tuple(re.findall(r'[A-Za-z]', t)))
        else:
            exprs.append(t)
    lw = prose.lower()
    if not conds:
        if len(exprs) == 1 and not lone and re.search(r'\b(?:simplify|expand|factor)\b', lw):
            node = _parse(exprs[0])
            if node is None:
                return QRead(None, why='the expression is outside the reader\'s class')
            if not (_symbols(node) - {'pi'}):
                return QRead(None, why='a closed expression the fixed reader does not read')
            return QRead('identity', expr=exprs[0], value=node, unknowns=tuple(sorted(_symbols(node))))
        if len(exprs) == 1 and re.search(r'\broots?\b', lw) and not lone:
            node = _parse(exprs[0])   # `the roots of p(x)`: p(x) = 0
            if node is None:
                return QRead(None, why='the polynomial is outside the reader\'s class')
            syms = _symbols(node) - {'pi'}
            if len(syms) != 1:
                return QRead(None, why='roots of an expression in more than one letter')
            c = Cond(exprs[0] + ' = 0', ((exprs[0], node), ('0', ('num', Fraction(0), False))), ('=',))
            return QRead('conditions', unknowns=tuple(syms), conditions=(c,), asks='all', restricted=restricted)
        return QRead(None, why='no condition in symbols')
    if exprs:
        return QRead(None, why='a symbolic expression beside the conditions that is neither an unknown nor a condition')
    syms = set()
    for c in conds:
        for _, node in c.sides:
            syms |= _symbols(node)
    syms -= {'pi'}
    if any(not re.fullmatch(r'[A-Za-z]', s) for s in syms):
        return QRead(None, why='a symbol that is not one letter (a subscript, a function)')
    tuples = [x for x in lone if isinstance(x, tuple)]
    letters = [x for x in lone if isinstance(x, str)]
    if tuples:
        if len(tuples) != 1 or letters or set(tuples[0]) != syms:
            return QRead(None, why='the ordered tuple asked is not the conditions\' unknowns')
        return QRead('conditions', unknowns=tuples[0], conditions=tuple(conds), asks='pair', restricted=restricted)
    if len(set(letters)) > 1:
        return QRead(None, why='more than one unknown named')
    if letters:
        if syms != {letters[0]}:
            return QRead(None, why='the conditions hold letters other than the unknown asked')
    elif len(syms) != 1 or not re.search(r'\b(?:solve|solutions?|roots?)\b', lw):
        return QRead(None, why='the unknown asked is not named')
    asks = 'all' if ASK_ALL.search(lw) else 'value'
    return QRead('conditions', unknowns=tuple(sorted(syms)), conditions=tuple(conds), asks=asks, restricted=restricted)


# ---- the candidate's value -------------------------------------------------------------------------------------------------------
def _strip_candidate(text):
    t = text.strip()
    m = re.search(r'\\boxed\{', t)
    if m:
        from tools.igc.standard_score import last_boxed
        t = last_boxed(t) or ''
    t = re.sub(r'^\s*(?:[A-Za-z]\s*=\s*)(?=[^=]+$)', '', _clean_tex(t)) if re.fullmatch(r'\s*\$?\s*[A-Za-z]\s*=[^=]+', t) else t
    return _clean_tex(t)


def _decimal_reading(t, exact):
    """For a decimal written alone: True (it is the value), False (outside both the rounded and the cut forms), None (one of them)."""
    m = re.fullmatch(r'(-?)(\d+)\.(\d+)(\.\.\.|\\ldots|\\dots|…)?', t)
    if not m or exact is None:
        return 'not a decimal'
    d = Fraction(m.group(2) + '.' + m.group(3))
    if m.group(1):
        d = -d
    if not m.group(4) and d == exact:
        return True
    u = Fraction(1, 10 ** len(m.group(3)))
    lo, hi = (d - u / 2, d + u) if d >= 0 else (d - u, d + u / 2)
    return None if lo <= exact <= hi else False


def _candidate_values(text, allow_list):
    """[Expr] of the candidate (several for a list, or for `a \\pm b`), or (None, why)."""
    t = _strip_candidate(text)
    if not t:
        return None, 'no value'
    if re.search(r'(?i)\bor\b|\\text|\\quad', t):
        return None, 'two values offered or words in the value'
    parts = _split_top(t, ',') if allow_list else [t]
    if len(parts) > 1 and not allow_list:
        return None, 'a list where one value is asked'
    vals = []
    for p in parts:
        p = p.strip()
        if '\\pm' in p or '±' in p:
            a, _, b = re.split(r'(\\pm|±)', p, maxsplit=1)
            for s in ('+', '-'):
                v = _closed(f'{a}{s}({b})' if a.strip() else f'{s}({b})')
                if v is None:
                    return None, 'a value outside the reader\'s class'
                vals.append(v)
            continue
        v = _closed(p)
        if v is None:
            return None, 'a value outside the reader\'s class'
        vals.append(v)
    return vals, None


def _split_top(t, sep):
    out, depth, cur = [], 0, ''
    for ch in t:
        if ch in '({[':
            depth += 1
        elif ch in ')}]':
            depth -= 1
        if ch == sep and depth == 0:
            out.append(cur)
            cur = ''
        else:
            cur += ch
    out.append(cur)
    return [x for x in (s.strip() for s in out) if x]


def _closed(text):
    from tools.igc import ambiguity
    try:
        if ambiguity.ambiguous(text):
            return None
    except Exception:   # noqa: BLE001
        pass
    node = _parse(text)
    if node is None:
        return None
    if _symbols(node) - {'pi'}:
        return None
    return _eval(node)


def _fmt(e):
    q = e.as_fraction()
    if q is not None:
        return str(q.numerator) if q.denominator == 1 else f'\\frac{{{q.numerator}}}{{{q.denominator}}}' if q > 0 else \
            f'-\\frac{{{-q.numerator}}}{{{q.denominator}}}'
    return _sc()._text(e)


# ---- the check ---------------------------------------------------------------------------------------------------------------------
def check(question, value_text, qread=None):
    """Verdict(status, route, fact, reason, unique) of a value the model states as its result."""
    qr = qread if qread is not None else read_question(question)
    if qr.kind is None:
        return Verdict('unknown', None, None, qr.why)
    if qr.kind == 'fixed':
        return _check_fixed(qr, value_text)
    if qr.kind == 'identity':
        return _check_identity(qr, value_text)
    return _check_conditions(qr, value_text)


def _check_fixed(qr, value_text):
    t = _strip_candidate(value_text)
    exact = qr.value if isinstance(qr.value, Fraction) else (qr.value.rational() if hasattr(qr.value, 'rational') else None)
    dec = _decimal_reading(t, exact)
    fact = dict(form='value', expr=qr.expr, stated=t)
    if dec is not True and dec != 'not a decimal':
        if dec is None:
            return Verdict('unknown', 'fixed', None, 'a decimal that may be the value rounded or cut')
        return Verdict('false', 'fixed', fact, 'the decimal is neither the value rounded nor cut')
    if dec is True:
        return Verdict('true', 'fixed', dict(fact, value=str(exact)), '', True)
    from tools.igc import ambiguity
    try:
        if ambiguity.ambiguous(t):
            return Verdict('unknown', 'fixed', None, 'the value\'s notation has two readings')
    except Exception:   # noqa: BLE001
        pass
    if re.search(r'\d\s+\\frac', t) or re.search(r'(?i)\bor\b|\\text', t):
        return Verdict('unknown', 'fixed', None, 'a mixed number or words: two readings')
    from tools.igc.exactexpr import NotExact, evaluate
    try:
        got = evaluate(t)
    except (NotExact, ArithmeticError, ValueError, OverflowError, RecursionError, KeyError, IndexError, TypeError):
        got = None
    if got is None or (hasattr(got, 'has_pi') and got.has_pi()):
        return Verdict('unknown', 'fixed', None, 'the value is not read')
    want = qr.value
    try:
        if isinstance(want, Fraction):
            r = got.rational()
            same = r == want if r is not None else False
        else:
            same = got == want
    except Exception:   # noqa: BLE001
        return Verdict('unknown', 'fixed', None, 'the two values cannot be compared')
    if same:
        return Verdict('true', 'fixed', dict(fact, value=str(want)), '', True)
    if isinstance(want, Fraction) and want.denominator != 1 and _has_division(qr.expr):
        r = got.rational()
        if r is not None and r.denominator == 1 and r in (Fraction(want.numerator // want.denominator), Fraction(int(want))):
            # the integer quotient (floor or truncation) is the value of the same division read as an integer division: a second
            # reading of the division sign, so the check gives no verdict (the stored answers: `So the answer is 0.` for -8/-9378403,
            # written under that reading)
            return Verdict('unknown', 'fixed', None, 'the integer quotient: the division read as an integer division')
    return Verdict('false', 'fixed', fact, 'the stated value is not the computation\'s value')


def _has_division(expr):
    return bool(re.search(r'/|÷|\\div|\\frac', expr or ''))


def _check_identity(qr, value_text):
    vals, why = _cand_exprs(value_text, qr.unknowns)
    if vals is None:
        return Verdict('unknown', 'identity', None, why)
    want = _eval(qr.value)
    if want is None:
        return Verdict('unknown', 'identity', None, 'the expression is not evaluated')
    sc = _sc()
    try:
        z = sc._zero(sc._Ctx(sc._Work()), vals - want)
    except Exception:   # noqa: BLE001
        z = None
    if z is True:
        return Verdict('true', 'identity', dict(form='identity', expr=qr.expr, stated=_strip_candidate(value_text)), '', True)
    if z is False:
        return Verdict('false', 'identity', dict(form='identity', expr=qr.expr, stated=_strip_candidate(value_text)),
                       'the stated expression minus the question\'s is not identically zero')
    return Verdict('unknown', 'identity', None, 'not shown either way')


def _cand_exprs(value_text, letters):
    t = _strip_candidate(value_text)
    from tools.igc import ambiguity
    try:
        if ambiguity.ambiguous(t):
            return None, 'the value\'s notation has two readings'
    except Exception:   # noqa: BLE001
        pass
    node = _parse(t)
    if node is None:
        return None, 'a value outside the reader\'s class'
    if _symbols(node) - set(letters) - {'pi'}:
        return None, 'a letter the expression does not hold'
    e = _eval(node)
    return (e, None) if e is not None else (None, 'the value is not evaluated')


def _holds(rel, d):
    """True / False / None for `left rel right` given d = left - right, a closed Expr."""
    from tools.igc.mathbackend import symbolic as S
    sc = _sc()
    if rel in ('=', '≠'):
        try:
            z = sc._zero(sc._Ctx(sc._Work()), d)
        except Exception:   # noqa: BLE001
            return None
        if z is None:
            return None
        return z if rel == '=' else not z
    try:
        s = S._const_sign(d)
    except Exception:   # noqa: BLE001
        return None
    return {'<': s < 0, '>': s > 0, '≤': s <= 0, '≥': s >= 0}.get(rel)


def _check_conditions(qr, value_text):
    from tools.igc.mathbackend import symbolic as S
    if qr.asks == 'pair':
        t = _strip_candidate(value_text)
        m = re.fullmatch(r'\((.*)\)', t)
        if not m:
            return Verdict('unknown', 'conditions', None, 'an ordered tuple is asked; the value is not one')
        parts = _split_top(m.group(1), ',')
        if len(parts) != len(qr.unknowns):
            return Verdict('unknown', 'conditions', None, 'a tuple of another length')
        vs = [_closed(p) for p in parts]
        if any(v is None for v in vs):
            return Verdict('unknown', 'conditions', None, 'a value outside the reader\'s class')
        points = [dict(zip(qr.unknowns, vs))]
    else:
        vals, why = _candidate_values(value_text, qr.asks == 'all')
        if vals is None:
            return Verdict('unknown', 'conditions', None, why)
        points = [{qr.unknowns[0]: v} for v in vals]
    worst = None
    for pt in points:
        for c in qr.conditions:
            evs = []
            for text, node in c.sides:
                e = _eval(node)
                if e is None:
                    return Verdict('unknown', 'conditions', None, 'a side is not evaluated')
                try:
                    for var, v in pt.items():
                        e = S.subs(e, var, v)
                except Exception:   # noqa: BLE001 - outside the domain (a denominator vanishes): the condition fails
                    e = None
                evs.append(e)
            for k, rel in enumerate(c.rels):
                a, b = evs[k], evs[k + 1]
                if a is None or b is None:
                    fact = dict(form='domain', condition=c.text, at={x: _fmt(v) for x, v in pt.items()})
                    return Verdict('false', 'conditions', fact, 'the candidate is outside the domain of a condition')
                if a.symbols() or b.symbols():
                    return Verdict('unknown', 'conditions', None, 'a side still holds a letter')
                h = _holds(rel, a - b)
                if h is None:
                    worst = worst or 'a relation not shown either way'
                    continue
                if h is False:
                    fact = dict(form='condition', condition=c.text, rel=rel, left=c.sides[k][0], right=c.sides[k + 1][0],
                                left_value=_fmt(a), right_value=_fmt(b), at={x: _fmt(v) for x, v in pt.items()})
                    return Verdict('false', 'conditions', fact, 'a stated condition fails at the candidate')
    if worst:
        return Verdict('unknown', 'conditions', None, worst)
    unique = False if qr.restricted else _unique(qr, points)
    fact = dict(form='conditions', conditions=[c.text for c in qr.conditions],
                at=[{x: _fmt(v) for x, v in pt.items()} for pt in points])
    return Verdict('true', 'conditions', fact, '' if unique else 'satisfies the conditions; not certified to be the only answer', unique)


def _unique(qr, points):
    """The certificate that the candidate is the whole answer (see the module's docstring), never a solve."""
    from tools.igc.mathbackend import symbolic as S
    if qr.asks == 'pair' or len(qr.unknowns) != 1:
        return False
    var = qr.unknowns[0]
    distinct = []
    for pt in points:
        v = pt[var]
        if not any((v - w).is_zero() for w in distinct):
            distinct.append(v)
    for c in qr.conditions:
        if c.rels != ('=',):
            continue
        a, b = (_eval(n) for _, n in c.sides)
        if a is None or b is None:
            continue
        try:
            rf = S._to_ratfunc(a - b, var)
        except Exception:   # noqa: BLE001
            rf = None
        if rf is None:
            continue
        num = _trim(list(rf[0]))
        deg = len(num) - 1
        if deg < 1:
            continue
        if qr.asks == 'value' and deg == 1 and len(distinct) == 1:
            return True
        if qr.asks == 'all' and len(distinct) == _squarefree_degree(num):
            return True
    return False


def _trim(p):
    while p and p[-1] == 0:
        p.pop()
    return p


def _pmod(a, b):
    a = list(a)
    while len(a) >= len(b) and a:
        f = a[-1] / b[-1]
        for i in range(len(b)):
            a[len(a) - len(b) + i] -= f * b[i]
        a = _trim(a)
    return a


def _squarefree_degree(p):
    """The degree of p / gcd(p, p'): the number of distinct complex roots of p (rational coefficients, exact)."""
    if not all(isinstance(c, Fraction) for c in p):
        return -1
    d = _trim([c * k for k, c in enumerate(p)][1:])
    a, b = list(p), d
    while b:
        a, b = b, _pmod(a, b)
    return (len(p) - 1) - (len(a) - 1)


# ---- the candidate the model states ----------------------------------------------------------------------------------------------
_BOX_OR_ANSWER = re.compile(r'(?i)\\boxed\{|\b(?:final answer|the answer)\s+(?:is|should be|=)\s')
_HYP_HEAD = re.compile(r"(?i)\b(?:if|suppose|supposing|assume|assuming|maybe|perhaps|might|could|would|should|whether|unless|say|"
                       r"try|trying|test|testing|check|checking|verify|guess|or|when|for example|e\.g|in that case|in this case|"
                       r"otherwise|instead)\b")
_HYP_BEFORE = re.compile(r"(?i)\b(?:if|suppose|supposing|assume|assuming|maybe|perhaps|what if|let's say|say|imagine|instead|typo|"
                         r"meant|in that case|in this case)\b")
_REJECT = re.compile(r"(?i)\b(?:not|no|wrong|incorrect|false|isn't|doesn't|wait|hmm|mistake|error|oops)\b|\\neq|≠")
_CONCLUDE = re.compile(r"(?i)^\s*(?:[*>-]\s*)?(?:\*\*)?(?:so|thus|therefore|hence|then|we get|this gives|which gives|giving)\b|"
                       r"\\implies|\\Rightarrow|⇒|=>")
_APPROX = re.compile(r'(?i)\\approx|≈|\bapprox\w*|\babout\b|\broughly\b')


def stated(line, qr, before=''):
    """(value text, None) when a finished line states a candidate result, else (None, why). Strict: a `\\boxed{}` or `the (final)
    answer is v`; or, for a question with named unknowns, `x = v` with x the unknown, on a line that is only that binding or opens
    with a conclusion word. Never under `?`, a hypothesis or rejection word, an approximation, a quotation, or `or`; never on a
    line that opens with `then` after a hypothesis or a question (`before`: the last two non-empty lines, since a supposition may
    end in a display line before its `then`; the stored answers: `Let's assume the question meant 1.` / `Then the answer is $-4$.`,
    `What if the expression was:` / the display / `Then the answer is $-4$.`, `Is it possible that 6 is correct?` / `Then ...`)."""
    s = line.strip()
    if not s:
        return None, 'empty'
    m = _BOX_OR_ANSWER.search(s)
    mm = None
    if m is None:
        if qr is None or qr.kind != 'conditions' or len(qr.unknowns) != 1:
            return None, 'no candidate form for this question'
        var = qr.unknowns[0]
        plain = s.replace('$', ' ').replace('\\(', ' ').replace('\\)', ' ').strip()
        plain = re.sub(r'^(?:\\\[|\$\$)|(?:\\\]|\$\$)$', '', plain).strip()
        mm = re.search(r'(?<![A-Za-z\\])' + re.escape(var) + r'\s*=\s*([^=]+?)\s*[.,]?\s*$', plain)
        if not mm:
            return None, 'no binding of the unknown'
    # a candidate form is on the line: now the refusals, each counted by its reason
    if re.match(r'(?i)^(?:so\s+)?then\b', s) and (_HYP_BEFORE.search(before or '') or '?' in (before or '')):
        return None, 'under a hypothesis on the line before'
    if '?' in s:
        return None, 'asked (`?`)'
    if re.search('["“”`]', s):   # a backtick quotes notation (`\boxed{v}` the model only names): a quotation too
        return None, 'a quotation on the line'
    if _APPROX.search(s):
        return None, 'an approximation'
    if m is not None:
        head = re.sub(r'\$[^$]*\$', ' ', s[:m.start()])
        if _HYP_HEAD.search(head) or _REJECT.search(head):
            return None, 'under a hypothesis or rejection word'
        if '\\boxed{' in s:
            from tools.igc.standard_score import last_boxed
            v = last_boxed(s)
        else:
            v = re.sub(r'^\s*(?:definitely|exactly|simply|just|still|clearly)\s+', '', s[m.end():])
            v = re.sub(r'[.\s]+$', '', v.strip())
        if not v or re.search(r'(?i)\bor\b', v):
            return None, 'no single value'
        return v, None
    head = plain[:mm.start()]
    if head.strip() and not _CONCLUDE.search(head):
        return None, 'a binding inside a sentence with no conclusion word'
    if _HYP_HEAD.search(head) or _REJECT.search(s):
        return None, 'under a hypothesis or rejection word'
    v = mm.group(1).strip()
    if re.search(r'[A-Za-z]', re.sub(r'\\(?:frac|sqrt|pi|pm|cdot|times|left|right|dfrac|tfrac)', '', v)):
        return None, 'the value holds a letter or a word'
    return v, None


def fact_line(v, value_text=''):
    """The fact of a false verdict as one line of the thinking (C's `fact`). States the failing condition with both sides' values at
    the candidate, or that the stated value is not the computation's; never the right value, never a method."""
    f = v.fact or {}
    if f.get('form') == 'value':
        return f"${f['expr']} \\neq {f['stated']}$."
    if f.get('form') == 'identity':
        return f"${f['stated']}$ is not equal to ${f['expr']}$."
    at = ', '.join(f'{x} = {val}' for x, val in (f.get('at') or {}).items())
    if f.get('form') == 'domain':
        return f"At ${at}$, ${f['condition']}$ is not defined."
    if f.get('form') == 'condition':
        neg = {'=': '\\neq', '<': '\\geq', '>': '\\leq', '≤': '>', '≥': '<', '≠': '='}[f['rel']]
        left = f"{f['left']} = {f['left_value']}" if f['left'] != f['left_value'] else f['left_value']
        right = f"{f['right']} = {f['right_value']}" if f['right'] != f['right_value'] else f['right_value']
        return f"At ${at}$: ${left}$ and ${right}$, and ${f['left_value']} {neg} {f['right_value']}$."
    return ''
