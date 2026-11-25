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

Portability (the review of 2026-11-26, R19): the words stated() reads (hypothesis, rejection, report and conclusion words) and
check_opener's openers are English. Their absence is made safe: a line, or the lines before it, holding letters of another script
states no candidate (refused, counted), and a line in another language written in Latin letters is read only by its mathematics
(a box, a binding of the unknown) and the English words it may hold; the readers are not yet tried on text that is not English.
"""
import re
from collections import namedtuple
from fractions import Fraction

Verdict = namedtuple('Verdict', 'status route fact reason unique', defaults=(None, None, '', False))
QRead = namedtuple('QRead', 'kind expr value unknowns conditions asks restricted why extra',
                   defaults=(None, None, (), (), 'value', False, '', None))
# extra (route `named`): dict(unique, pred: a predicate on the candidate integer when the answer is any value with a property)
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
    if _REL_SPLIT.search(_clean_tex(inner)) and _two_reading_side(inner):
        return ('refuse', 'a side whose notation has two readings (`1/2x`, `x/2/2`)')   # R9, 2026-11-26
    try:
        toks = sc._tokens(_clean_tex(inner), 0, True)
    except Exception:   # noqa: BLE001
        return ('refuse', 'the tokenizer raised')
    if not any(t.kind == 'rel' for t in toks):
        return _exact_relation(inner) or None
    if any(t.kind in ('bad', 'word') for t in toks):
        return _exact_relation(inner) or ('refuse', 'a word or a construct with two readings inside the condition')
    got = _symbolic_relation(inner, toks)
    if isinstance(got, tuple) and got and got[0] == 'refuse':
        return _exact_relation(inner) or got
    return got


def _two_reading_side(inner):
    """R9 (the review of 2026-11-26): True when a side of the relation has two readings by tools.igc.ambiguity (`1/2x`, `x/2/2`)."""
    from tools.igc import ambiguity
    for side in _REL_SPLIT.split(_clean_tex(inner)):
        try:
            if side.strip() and ambiguity.ambiguous(side.strip()):
                return True
        except Exception:   # noqa: BLE001 - the ambiguity grammar not reading a side is not a second reading
            pass
    return False


def _symbolic_relation(inner, toks):
    sc = _sc()
    if _two_reading_side(inner):
        return ('refuse', 'a side whose notation has two readings (`1/2x`, `x/2/2`)')   # R9, 2026-11-26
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
    if any(_eval(n) is None for _, n in sides):
        return ('refuse', 'a side outside the algebra class (a power or a root holding a letter, a function)')
    return Cond(_clean_tex(inner), sides, tuple(rels))


# ---- the widening of 2026-11-26 (the coordinator's task 4): each kind from the statement of its case -----------------------------
# (2) a condition whose sides leave symbolic_check's class (an exponent or a root holding the unknown, a logarithm) is still checked by
# substitution: the candidate's value is put in place of the letter and each side evaluated exactly by exactexpr (Q extended by square
# roots, exact logarithms where the argument is a power of the base); no certificate of the whole answer is given for such a side.
_REL_SPLIT = re.compile(r'\\leq?|\\geq?|\\neq?|\\ne\b|<=|>=|!=|[=<>≤≥≠]')
_REL_NAME = {'\\le': '≤', '\\leq': '≤', '\\ge': '≥', '\\geq': '≥', '\\ne': '≠', '\\neq': '≠', '<=': '≤', '>=': '≥', '!=': '≠'}
_COMMANDS = re.compile(r'\\[A-Za-z]+')
_TRIG = re.compile(r'\\(?:sin|cos|tan|cot|sec|csc|arcsin|arccos|arctan)\b')


def _letters(text):
    """The one-letter symbols of a side (LaTeX commands removed), or None when a run of letters is there (a word, a function name)."""
    t = _COMMANDS.sub(' ', text)
    if re.search(r'[A-Za-z]{2,}', t):
        return None
    return set(re.findall(r'[A-Za-z]', t))


def _exact_relation(inner):
    """A Cond whose sides exactexpr evaluates once the unknown is substituted (node ('exact', text)), or None."""
    s = _clean_tex(inner)
    if '\\pmod' in s or '\\equiv' in s or _TRIG.search(s) or '\\text' in s:
        return None   # a congruence and the trigonometric functions (degrees or radians: two readings) are not read here
    parts, rels, depth, cur, k = [], [], 0, '', 0
    while k < len(s):
        ch = s[k]
        if ch in '{(':
            depth += 1
        elif ch in '})':
            depth -= 1
        m = _REL_SPLIT.match(s, k) if depth == 0 else None
        if m:
            parts.append(cur.strip())
            rels.append(_REL_NAME.get(m.group(), m.group()))
            cur, k = '', m.end()
            continue
        cur += ch
        k += 1
    parts.append(cur.strip())
    if not rels or any(not p for p in parts):
        return None
    letters = set()
    for p in parts:
        got = _letters(p)
        if got is None:
            return None
        letters |= got
    if len(letters) < 1:
        return None
    return Cond(s, tuple((p, ('exact', p)) for p in parts), tuple(rels))


def _put_letter(text, var, value, times=False):
    """`text` with the one-letter symbol `var` replaced by `value` (LaTeX commands left alone); with `times`, a product sign is put
    where the letter stood right after a digit, a letter, `)` or `}` (`2x`, `bx`), so the value never joins the number before it."""
    out, k = [], 0
    for m in re.finditer(r'\\[A-Za-z]+|[A-Za-z]', text):
        out.append(text[k:m.start()])
        if m.group() == var:
            prev = ''.join(out).rstrip()[-1:]
            out.append(('\\cdot ' if times and prev and (prev.isalnum() or prev in ')}') else '') + value)
        else:
            out.append(m.group())
        k = m.end()
    out.append(text[k:])
    return ''.join(out)


def _exact_side(text, point):
    """The exact value (exactexpr) of a side with each letter replaced by its candidate value, or None."""
    from tools.igc.exactexpr import NotExact, evaluate
    t = text
    for var, v in point.items():
        val = '(' + _plain_value(v) + ')'
        t = _put_letter(t, var, val, times=True)
    try:
        return evaluate(t)
    except (NotExact, ArithmeticError, ValueError, OverflowError, RecursionError, KeyError, IndexError, TypeError):
        return None


def _plain_value(e):
    """A closed MathBackend Expr as text exactexpr reads (a rational as a fraction, else symbolic_check's own text)."""
    q = e.as_fraction()
    if q is not None:
        return f'{q.numerator}/{q.denominator}' if q.denominator != 1 else str(q.numerator)
    return _sc()._text(e)


def _exact_condition(c, pt):
    """A Cond with an exactexpr side at the point: True (holds), a false Verdict with the fact, or None (not shown either way: a side
    that does not evaluate exactly, a square root of a negative number among them, is never called false here)."""
    from tools.igc.exactexpr import NotExact, evaluate
    vals = []
    for text, node in c.sides:
        if node[0] == 'exact':
            v = _exact_side(text, pt)
        else:
            e = _eval(node)
            if e is None:
                return None
            try:
                from tools.igc.mathbackend import symbolic as S
                for var, x in pt.items():
                    e = S.subs(e, var, x)
                v = evaluate(_plain_value(e))
            except (NotExact, ArithmeticError, ValueError, OverflowError, RecursionError, KeyError, IndexError, TypeError, Exception):
                v = None
        if v is None:
            return None
        vals.append(v)
    for k, rel in enumerate(c.rels):
        h = _exact_holds(rel, vals[k], vals[k + 1])
        if h is None:
            return None
        if h is False:
            spell = lambda v: _fmt_value(v)   # noqa: E731
            fact = dict(form='condition', condition=c.text, rel=rel, left=c.sides[k][0], right=c.sides[k + 1][0],
                        left_value=spell(vals[k]), right_value=spell(vals[k + 1]), at={x: _fmt(v) for x, v in pt.items()})
            return Verdict('false', 'conditions', fact, 'a stated condition fails at the candidate (exact evaluation)')
    return True


def _fmt_value(v):
    """An exactexpr Value as LaTeX for a fact line."""
    r = v.rational() if hasattr(v, 'rational') else None
    if r is not None:
        return str(r.numerator) if r.denominator == 1 else (('-' if r < 0 else '') + f'\\frac{{{abs(r.numerator)}}}{{{r.denominator}}}')
    from tools.igc.exactexpr import spell
    try:
        return _tex_pi(spell(v))
    except Exception:   # noqa: BLE001
        return _tex_pi(str(v))


def _exact_holds(rel, a, b):
    """True / False / None for two exactexpr Values."""
    try:
        if rel in ('=', '≠'):
            same = a == b
            return same if rel == '=' else not same
        d = (a - b)
        r = d.rational() if hasattr(d, 'rational') else None
        if r is None:
            return None
        return {'<': r < 0, '>': r > 0, '≤': r <= 0, '≥': r >= 0}.get(rel)
    except Exception:   # noqa: BLE001
        return None


def _side_texts(s, toks):
    out, start = [], 0
    for t in toks:
        if t.kind == 'rel':
            out.append(s[start:t.start].strip())
            start = t.end
    out.append(s[start:].strip())
    return out


def _symbols(node):
    if isinstance(node, tuple) and node and node[0] == 'exact':
        return _letters(node[1]) or set()
    try:
        return _sc()._symbols(node)
    except Exception:   # noqa: BLE001
        return {'?'}


# (1) a function the question defines in symbols (`f(x) = ...`, one letter, one variable) is a definition, not a condition: each use
# `f(a)` in the other segments is replaced by the body with the variable replaced by `(a)`, so `If f(x) = 2x + 3, what is f(4)?`
# becomes a closed computation and `f(q(1)) = -3` a condition on the letters left.
_DEF = re.compile(r'^\s*([A-Za-z])\s*\(\s*([A-Za-z])\s*\)\s*=\s*(.+?)\s*$')


def _substitute_functions(segs):
    """(definitions {name: (var, body)}, the other segments with every use replaced) or (None, why)."""
    defs, rest = {}, []
    for inner in segs:
        m = _DEF.match(_clean_tex(inner))
        if m and m.group(1) not in defs and not re.search(r'(?<![A-Za-z\\])' + m.group(1) + r'\s*\(', m.group(3)):
            defs[m.group(1)] = (m.group(2), m.group(3))
        else:
            rest.append(inner)
    if not defs:
        return {}, segs
    out = []
    for inner in rest:
        t = inner
        for _ in range(8):   # nested uses, f(q(1)): at most 8 levels, a bound on work
            changed = False
            for name, (var, body) in defs.items():
                k = re.search(r'(?<![A-Za-z\\])' + name + r'\s*\(', t)
                if not k:
                    continue
                depth, j = 1, k.end()
                while j < len(t) and depth:
                    depth += {'(': 1, ')': -1}.get(t[j], 0)
                    j += 1
                if depth:
                    return None, 'an unbalanced use of a defined function'
                arg = t[k.end():j - 1]
                if re.search(r'(?<![A-Za-z\\])(?:' + '|'.join(defs) + r')\s*\(', arg):
                    inner_first = True
                    for name2, (var2, body2) in defs.items():
                        k2 = re.search(r'(?<![A-Za-z\\])' + name2 + r'\s*\(([^()]*)\)', arg)
                        if k2:
                            new = _put_letter(body2, var2, '(' + k2.group(1) + ')', times=True)
                            arg = arg[:k2.start()] + '(' + new + ')' + arg[k2.end():]
                            inner_first = False
                            break
                    if not inner_first:
                        t = t[:k.end()] + arg + t[j - 1:]
                        changed = True
                        break
                new = _put_letter(body, var, '(' + arg + ')', times=True)
                t = t[:k.start()] + '(' + new + ')' + t[j:]
                changed = True
                break
            if not changed:
                break
        out.append(t)
    return defs, out


# (3) a named operation on integers stated in words, read only when the whole question is its request (the grammar of asking around
# it, nothing else), each from its definition: the remainder of a division, the units digit, the sum of the digits, the inverse modulo
# m, the least positive integer satisfying a condition in symbols, and the finite questions of enumeration_read (G6). Software knows
# the value (route `named`: B may close on it; C never acts, the precedence ruling).
LEAST_BUDGET = 100_000   # positive integers tried for `the least n such that ...`: a bound on work, never reached is a refusal
_ASK = r'(?:what is|what\'s|find|compute|determine|calculate|evaluate)'
_INV_RANGE = re.compile(r'(?i)as a residue modulo M|express your answer as an integer from 0 to M|from 0 to M,? inclusive|'
                        r'between 0 and M|in the range 0 to M')


def _integer_value(text, modulus=None):
    """The exact integer a closed expression names (or its residue modulo `modulus` for a power too large to write), or None."""
    from tools.igc.exactexpr import NotExact, evaluate
    t = _clean_tex(text)
    m = re.fullmatch(r'(\d+)\s*\^\s*\{?\s*(\d+)\s*\}?', t)
    if m and modulus:
        return pow(int(m.group(1)), int(m.group(2)), modulus)
    if m and int(m.group(2)) * len(m.group(1)) > 20000:
        return None   # a power past 20,000 digits: not written out (a bound on work)
    if m:
        return int(m.group(1)) ** int(m.group(2))
    try:
        v = evaluate(t)
    except (NotExact, ArithmeticError, ValueError, OverflowError, RecursionError, KeyError, IndexError, TypeError):
        return None
    r = v.rational() if v is not None and hasattr(v, 'rational') else None
    if r is None or r.denominator != 1:
        return None
    return int(r) % modulus if modulus else int(r)


def _read_named(first):
    """QRead('named', expr, value, extra=dict(pred, unique)) for a named operation, or None."""
    segs, prose = _math_segments(first)
    p = re.sub(r"[A-Za-z']+", lambda w: w.group() if w.group() == 'M' else w.group().lower(), re.sub(r'\s+', ' ', prose).strip())
    p = re.sub(r'\s*([?.,])', r'\1', p)
    ins = [_clean_tex(s[2]) for s in segs]
    m = re.fullmatch(_ASK + r' the remainder when M is divided by M[?.]?', p)
    if m and len(ins) == 2:
        d = _integer_value(ins[1])
        a = _integer_value(ins[0], d) if d and d > 0 else None
        if a is None:
            return None
        return QRead('named', expr=f'{ins[0]} \\bmod {ins[1]}', value=Fraction(a % d), extra=dict(unique=True))
    m = re.fullmatch(_ASK + r' the (?:units|ones) digit of M[?.]?', p)
    if m and len(ins) == 1:
        a = _integer_value(ins[0], 10)
        if a is None:
            return None
        return QRead('named', expr=f'\\text{{the units digit of }} {ins[0]}', value=Fraction(a % 10), extra=dict(unique=True))
    m = re.fullmatch(_ASK + r' the sum of the digits of M[?.]?', p)
    if m and len(ins) == 1:
        a = _integer_value(ins[0])
        if a is None:
            return None
        return QRead('named', expr=f'\\text{{the sum of the digits of }} {ins[0]}', value=Fraction(sum(map(int, str(abs(a))))),
                     extra=dict(unique=True))
    inv = None
    if len(ins) >= 1:
        mi = re.fullmatch(r'(\d+)\s*\^\s*\{\s*-\s*1\s*\}\s*\\pmod\s*\{?\s*(\d+)\s*\}?', ins[0])
        if mi and re.fullmatch(_ASK + r' M[?.,]?(?: ' + r'.*)?', p):
            inv = (int(mi.group(1)), int(mi.group(2)))
    m2 = re.fullmatch(_ASK + r' the (?:multiplicative )?inverse of M modulo M[?.,]?(?: .*)?', p)
    if m2 and len(ins) >= 2:
        a, n = _integer_value(ins[0]), _integer_value(ins[1])
        if a is not None and n:
            inv = (a, n)
    if inv is not None:
        a, n = inv
        rest = re.sub(r'^' + _ASK + r' (?:the (?:multiplicative )?inverse of M modulo M|M)[?.,]?\s*', '', p)
        ranged = bool(_INV_RANGE.search(rest)) and len(ins) >= 2 and _integer_value(ins[-1]) in (n, n - 1)
        if rest and not ranged:
            return None   # other words after the request: they may change what is asked
        from math import gcd
        if n < 2 or gcd(a, n) != 1:
            return None
        value = pow(a, -1, n)
        pred = (lambda v: 0 <= v < n and (a * v) % n == 1) if ranged else (lambda v: (a * v) % n == 1)
        return QRead('named', expr=f'{a}^{{-1}} \\pmod{{{n}}}', value=Fraction(value),
                     extra=dict(unique=ranged, pred=pred, pred_text=f'{a} \\cdot v \\equiv 1 \\pmod{{{n}}}'))
    m = re.fullmatch(_ASK + r' the (?:smallest|least) positive integer M (?:such that|for which|so that|that satisfies) M[?.]?', p)
    if m and len(ins) == 2 and re.fullmatch(r'[A-Za-z]', ins[0]):
        pred = _integer_condition(ins[1], ins[0])
        if pred is None:
            return None
        for k in range(1, LEAST_BUDGET + 1):
            if pred(k):
                return QRead('named', expr=f'\\min\\{{{ins[0]} \\ge 1 : {ins[1]}\\}}', value=Fraction(k), extra=dict(unique=True))
        return None
    try:
        from tools.igc import enumeration_read
        en = enumeration_read.read(first)
    except Exception:   # noqa: BLE001
        en = None
    if en is not None:
        return QRead('named', expr=f'{en.form}', value=Fraction(en.value), extra=dict(unique=True))
    return None


def _integer_condition(cond, var):
    """A predicate on positive integers for a condition in symbols on one letter: a congruence `A \\equiv B \\pmod{m}` or a relation
    the algebra reader evaluates; None when it does not read."""
    from tools.igc.mathbackend import symbolic as S
    t = _clean_tex(cond)
    m = re.fullmatch(r'(.+?)\\equiv(.+?)\\pmod\s*\{?\s*(\d+)\s*\}?', t)
    if m:
        a, b, mod = _parse(m.group(1)), _parse(m.group(2)), int(m.group(3))
        ea, eb = (_eval(a) if a is not None else None), (_eval(b) if b is not None else None)
        if ea is None or eb is None or mod < 1 or (_symbols(a) | _symbols(b)) - {var}:
            return None

        def pred(k):
            x = S._const(Fraction(k))
            da, db = S.subs(ea, var, x).as_fraction(), S.subs(eb, var, x).as_fraction()
            return da is not None and db is not None and da.denominator == db.denominator == 1 and (da - db) % mod == 0
        return pred
    c = _relation(t)
    if not isinstance(c, Cond) or any(n[0] == 'exact' for _, n in c.sides):
        return None
    if set().union(*[_symbols(n) for _, n in c.sides]) - {var}:
        return None
    exprs = [_eval(n) for _, n in c.sides]
    if any(e is None for e in exprs):
        return None

    def pred(k):
        x = S._const(Fraction(k))
        vals = []
        for e in exprs:
            try:
                vals.append(S.subs(e, var, x))
            except Exception:   # noqa: BLE001
                return False
        return all(_holds(r, vals[j] - vals[j + 1]) is True for j, r in enumerate(c.rels))
    return pred


# (4) a closed expression in symbols with a function exactexpr evaluates exactly (a logarithm of a power of its base, a root, a power
# with a rational exponent), asked as a value: the fixed route. Trigonometric functions stay out (degrees or radians: two readings).
def _read_closed(first):
    segs, prose = _math_segments(first)
    if len(segs) != 1:
        return None
    for w in re.findall(r"[A-Za-z][A-Za-z']*", prose.replace(' M ', ' ')):
        if w.lower() not in REQUEST_WORDS:
            return None
    t = _clean_tex(segs[0][2])
    if _TRIG.search(t) or _letters(t) != set():
        return None
    from tools.igc.exactexpr import NotExact, evaluate
    try:
        v = evaluate(t)
    except (NotExact, ArithmeticError, ValueError, OverflowError, RecursionError, KeyError, IndexError, TypeError):
        return None
    if v is None or (hasattr(v, 'has_pi') and v.has_pi()):
        return None
    r = v.rational() if hasattr(v, 'rational') else None
    return QRead('fixed', expr=t, value=r if r is not None else v)


# (5) vectors in coordinates: named vectors defined by a column (`\mathbf{a} = \begin{pmatrix} 1 \\ 1 \\ 1 \end{pmatrix}`), one
# unknown vector asked (`find the vector $\mathbf{v}$`), conditions that are equations between expressions in +, -, a scalar times a
# vector, the dot product and the cross product (3 entries). A candidate column is put in and every condition evaluated exactly;
# the whole answer is certified when every condition is affine in v and the linear map they form has rank equal to v's dimension.
_PM = re.compile(r'\\begin\{[pbv]?matrix\}(.*?)\\end\{[pbv]?matrix\}', re.S)
VECTOR_WORDS = frozenset(('vector', 'vectors'))


def _column(body):
    entries = [e.strip() for e in body.split('\\\\')]
    if any('&' in e for e in entries) or len(entries) < 2:
        return None
    vals = []
    for e in entries:
        v = _closed(e)
        q = v.as_fraction() if v is not None else None
        if q is None:
            return None
        vals.append(q)
    return tuple(vals)


class _VecParse:
    """A small recursive-descent evaluator over vector expressions; values are Fractions or tuples of Fractions."""

    def __init__(self, text, env):
        self.env = env
        self.toks = []
        k = 0
        t = text
        while k < len(t):
            m = _PM.match(t, k)
            if m:
                col = _column(m.group(1))
                if col is None:
                    raise ValueError('a column that does not read')
                self.toks.append(('val', col))
                k = m.end()
                continue
            m = re.compile(r'\\mathbf\{([A-Za-z])\}|\\vec\{([A-Za-z])\}').match(t, k)
            if m:
                name = m.group(1) or m.group(2)
                if name not in env:
                    raise ValueError(f'an unnamed vector {name}')
                self.toks.append(('val', env[name]))
                k = m.end()
                continue
            m = re.compile(r'\d+(?:\.\d+)?').match(t, k)
            if m:
                self.toks.append(('val', Fraction(m.group())))
                k = m.end()
                continue
            m = re.compile(r'\\cdot|\\times|[-+()]').match(t, k)
            if m:
                self.toks.append(('op', m.group()))
                k = m.end()
                continue
            if t[k].isspace():
                k += 1
                continue
            raise ValueError(f'a symbol the vector reader does not read: {t[k:k + 12]!r}')
        self.i = 0

    def parse(self):
        v = self.expr()
        if self.i != len(self.toks):
            raise ValueError('trailing tokens')
        return v

    def expr(self):
        sign = 1
        if self.toks[self.i:self.i + 1] == [('op', '-')]:
            self.i, sign = self.i + 1, -1
        v = _vscale(sign, self.term())
        while self.i < len(self.toks) and self.toks[self.i] in (('op', '+'), ('op', '-')):
            op = self.toks[self.i][1]
            self.i += 1
            w = self.term()
            v = _vadd(v, w if op == '+' else _vscale(-1, w))
        return v

    def term(self):
        v = self.atom()
        while self.i < len(self.toks):
            tok = self.toks[self.i]
            if tok in (('op', '\\cdot'), ('op', '\\times')):
                self.i += 1
                v = _vmul(v, self.atom(), tok[1])
            elif tok[0] == 'val' or tok == ('op', '('):
                v = _vmul(v, self.atom(), 'juxt')
            else:
                break
        return v

    def atom(self):
        if self.i >= len(self.toks):
            raise ValueError('an empty term')
        tok = self.toks[self.i]
        self.i += 1
        if tok == ('op', '('):
            v = self.expr()
            if self.i >= len(self.toks) or self.toks[self.i] != ('op', ')'):
                raise ValueError('an unclosed bracket')
            self.i += 1
            return v
        if tok[0] == 'val':
            return tok[1]
        raise ValueError(f'unexpected {tok}')


def _vscale(s, v):
    return tuple(s * x for x in v) if isinstance(v, tuple) else s * v


def _vadd(a, b):
    if isinstance(a, tuple) != isinstance(b, tuple) or (isinstance(a, tuple) and len(a) != len(b)):
        raise ValueError('a scalar added to a vector')
    return tuple(x + y for x, y in zip(a, b)) if isinstance(a, tuple) else a + b


def _vmul(a, b, op):
    va, vb = isinstance(a, tuple), isinstance(b, tuple)
    if va and vb:
        if len(a) != len(b):
            raise ValueError('vectors of two sizes')
        if op == '\\cdot':
            return sum(x * y for x, y in zip(a, b))
        if op == '\\times' and len(a) == 3:
            return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
        raise ValueError('a product of two vectors that is not a dot or a 3-entry cross product')
    if va or vb:
        s, v = (b, a) if va else (a, b)
        return tuple(s * x for x in v)
    return a * b


def _read_vectors(first):
    segs, prose = _math_segments(first)
    if '\\mathbf' not in first and '\\vec' not in first:
        return None
    for w in re.findall(r"[A-Za-z][A-Za-z']*", prose.replace(' M ', ' ')):
        if w.lower() not in REQUEST_WORDS and w.lower() not in VECTOR_WORDS:
            return QRead(None, why=f'a word that may change what is asked: {w.lower()}')
    env, conds, unknown = {}, [], None
    for _, _, inner in segs:
        t = inner.strip().rstrip('.,')
        m = re.fullmatch(r'\s*\\(?:mathbf|vec)\{([A-Za-z])\}\s*', t)
        if m:
            if unknown not in (None, m.group(1)):
                return QRead(None, why='two vectors asked')
            unknown = m.group(1) if m.group(1) not in env else unknown
            continue
        m = re.fullmatch(r'\s*\\(?:mathbf|vec)\{([A-Za-z])\}\s*=\s*(\\begin\{[pbv]?matrix\}.*?\\end\{[pbv]?matrix\})\s*[,.]?\s*', t, re.S)
        if m and _column(_PM.match(m.group(2)).group(1)) is not None:
            env[m.group(1)] = _column(_PM.match(m.group(2)).group(1))
            continue
        parts = re.split(r'(?<![<>!\\])=', t)
        if len(parts) != 2:
            return QRead(None, why='a vector segment that is neither a definition, the unknown nor one equation')
        conds.append(Cond(t, ((parts[0].strip(), ('vector', parts[0].strip())), (parts[1].strip(), ('vector', parts[1].strip()))),
                          ('=',)))
    if unknown is None or unknown in env or not conds:
        return QRead(None, why='no unknown vector asked, or no condition on it')
    return QRead('vectors', unknowns=(unknown,), conditions=tuple(conds), extra=dict(env=env))


def _check_vectors(qr, value_text):
    t = _strip_candidate(value_text) if '\\boxed' in value_text else _clean_tex(value_text)
    m = _PM.search(t)
    col = _column(m.group(1)) if m else None
    if col is None:
        return Verdict('unknown', 'vectors', None, 'the candidate is not a column of exact entries')
    var, env = qr.unknowns[0], dict(qr.extra['env'])

    def at(v):
        e = dict(env, **{var: v})
        out = []
        for c in qr.conditions:
            a = _VecParse(c.sides[0][0], e).parse()
            b = _VecParse(c.sides[1][0], e).parse()
            out.append((a, b))
        return out
    try:
        vals = at(col)
    except (ValueError, ZeroDivisionError) as ex:
        return Verdict('unknown', 'vectors', None, f'a condition does not evaluate: {ex}')
    fmt = lambda x: ('\\begin{pmatrix} ' + ' \\\\ '.join(tex_q(y) for y in x) + ' \\end{pmatrix}') if isinstance(x, tuple) else tex_q(x)  # noqa: E731
    for c, (a, b) in zip(qr.conditions, vals):
        if a != b:
            fact = dict(form='condition', condition=c.text, rel='=', left=c.sides[0][0], right=c.sides[1][0], left_value=fmt(a),
                        right_value=fmt(b), at={f'\\mathbf{{{var}}}': fmt(col)})
            return Verdict('false', 'vectors', fact, 'a stated condition fails at the candidate')
    unique = _vector_rank_full(at, len(col))
    return Verdict('true', 'vectors', dict(form='conditions', conditions=[c.text for c in qr.conditions]),
                   '' if unique else 'satisfies the conditions; not certified to be the only answer', unique)


def tex_q(q):
    q = Fraction(q)
    if q.denominator == 1:
        return str(q.numerator)
    return ('-' if q < 0 else '') + f'\\frac{{{abs(q.numerator)}}}{{{q.denominator}}}'


def _vector_rank_full(at, n):
    """True when every condition is affine in v and the linear part has rank n (a unique v), computed exactly."""
    def flat(pairs):
        out = []
        for a, b in pairs:
            d = _vadd(a, _vscale(-1, b))
            out += list(d) if isinstance(d, tuple) else [d]
        return out
    try:
        f0 = flat(at(tuple(Fraction(0) for _ in range(n))))
        cols = []
        for i in range(n):
            e = tuple(Fraction(1 if j == i else 0) for j in range(n))
            cols.append([x - y for x, y in zip(flat(at(e)), f0)])
        for i in range(n):   # affine: f(e_i + e_j) - f(e_i) - f(e_j) + f(0) = 0 for every pair, and f(2 e_i) the same way
            for j in range(i, n):
                e = tuple(Fraction((1 if k == i else 0) + (1 if k == j else 0)) for k in range(n))
                fe = flat(at(e))
                if any(fe[r] - f0[r] - cols[i][r] - cols[j][r] != 0 for r in range(len(f0))):
                    return False
    except (ValueError, ZeroDivisionError):
        return False
    rows = [[cols[c][r] for c in range(n)] for r in range(len(f0))]
    rank = 0
    for c in range(n):   # exact Gaussian elimination over Q
        piv = next((r for r in range(rank, len(rows)) if rows[r][c] != 0), None)
        if piv is None:
            continue
        rows[rank], rows[piv] = rows[piv], rows[rank]
        for r in range(len(rows)):
            if r != rank and rows[r][c] != 0:
                f = rows[r][c] / rows[rank][c]
                rows[r] = [x - f * y for x, y in zip(rows[r], rows[rank])]
        rank += 1
    return rank == n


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
    named = _read_named(first)
    if named is not None:
        return named
    closed = _read_closed(first)
    if closed is not None:
        return closed
    vec = _read_vectors(first)
    if vec is not None:
        return vec
    segs, prose = _math_segments(first)
    if not segs:
        return QRead(None, why='no symbols')
    defs, inners = _substitute_functions([s[2] for s in segs])
    if defs is None:
        return QRead(None, why=inners)
    words = re.findall(r"[A-Za-z][A-Za-z']*", prose.replace(' M ', ' '))
    restricted = False
    for w in words:
        lw = w.lower()
        if lw in RESTRICTING:
            restricted = True
        elif lw not in REQUEST_WORDS:
            return QRead(None, why=f'a word that may change what is asked: {lw}')
    conds, lone, exprs = [], [], []
    for inner in inners:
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
    if not conds and defs and len(exprs) == 1 and not lone:
        got = _read_closed('$' + exprs[0] + '$')   # `If f(x) = ..., what is f(4)?`: a closed computation once f is put in
        if got is not None:
            return got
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
    return _tex_pi(_sc()._text(e))


def _tex_pi(text):
    """symbolic_check writes pi as `pi`; a fact line is LaTeX, so `\\pi` (R20, the review of 2026-11-26)."""
    return re.sub(r'(?<![\\A-Za-z])pi(?![A-Za-z])', r'\\pi', text)


# ---- the check ---------------------------------------------------------------------------------------------------------------------
def check(question, value_text, qread=None):
    """Verdict(status, route, fact, reason, unique) of a value the model states as its result."""
    qr = qread if qread is not None else read_question(question)
    if qr.kind is None:
        return Verdict('unknown', None, None, qr.why)
    if qr.kind == 'fixed':
        return _check_fixed(qr, value_text)
    if qr.kind == 'named':
        return _check_named(qr, value_text)
    if qr.kind == 'vectors':
        return _check_vectors(qr, value_text)
    if (qr.extra or {}).get('setup'):
        return _check_conditions(qr, value_text)._replace(route='setup', unique=False)
    if qr.kind == 'identity':
        return _check_identity(qr, value_text)
    return _check_conditions(qr, value_text)


def _check_fixed(qr, value_text):
    t = _strip_candidate(value_text)
    exact = qr.value if isinstance(qr.value, Fraction) else (qr.value.rational() if hasattr(qr.value, 'rational') else None)
    near = exact if exact is not None else _approx(qr.value)   # a value that is not rational: 40 places, for the decimal reading
    dec = _decimal_reading(t, near)
    if dec is True and exact is None:
        dec = None   # a decimal is never the exact value of a surd: at most its rounded or cut form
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
    r = got.rational() if hasattr(got, 'rational') else None
    if near is not None and r is not None and r.denominator == 1 and (near.denominator != 1 or exact is None) and \
            r in (Fraction(near.numerator // near.denominator), Fraction(int(near))):
        # the integer part (floor or truncation) of a value that is not an integer: the value read as an integer division, or its
        # integer part written for it; unknown, not false (the developer's ruling, 2026-11-26; the stored answers: `So the answer is 0.`
        # for -8/-9378403)
        return Verdict('unknown', 'fixed', None, 'the integer part of the value: unknown, not false')
    return Verdict('false', 'fixed', fact, 'the stated value is not the computation\'s value')


def _approx(value):
    """A Fraction within 10^-40 of an exactexpr Value that is not rational, or None."""
    try:
        lo, hi = value.interval(50)   # exactexpr's own enclosure of the value (Value.interval)
        return (Fraction(lo) + Fraction(hi)) / 2
    except Exception:   # noqa: BLE001
        return None


def _has_division(expr):
    return bool(re.search(r'/|÷|\\div|\\frac', expr or ''))


def _check_named(qr, value_text):
    """A named operation's value (route `named`): equality with software's value, or, when the answer is any integer with a property
    (an inverse modulo m with no range stated), the property itself."""
    pred = (qr.extra or {}).get('pred')
    unique = bool((qr.extra or {}).get('unique'))
    t = _strip_candidate(value_text)
    fact = dict(form='value', expr=qr.expr, stated=t)
    if not re.fullmatch(r'-?\d+', t.replace(',', '') if re.fullmatch(r'-?\d{1,3}(?:,\d{3})+', t) else t):
        v = _check_fixed(qr._replace(kind='fixed'), value_text)
        return v._replace(route='named', unique=v.unique and unique)
    n = int(t.replace(',', ''))
    if pred is not None:
        if pred(n):
            return Verdict('true', 'named', dict(fact, value=str(qr.value)), '' if unique else 'one value with the property', unique)
        return Verdict('false', 'named', dict(fact, form='property', property=(qr.extra or {}).get('pred_text', '')),
                       'the stated value does not have the property asked')
    if Fraction(n) == qr.value:
        return Verdict('true', 'named', dict(fact, value=str(qr.value)), '', unique)
    return Verdict('false', 'named', fact, 'the stated value is not the operation\'s value')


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
        t = _strip_candidate(value_text)
        if qr.asks == 'all' and re.search(r'(?<![\d.])\d{1,3}(?:,\d{3})+(?![\d.])', t):
            return Verdict('unknown', 'conditions', None, 'a comma that may group thousands (`1,000`) or separate values')   # R8
        vals, why = _candidate_values(value_text, qr.asks == 'all')
        if vals is None:
            return Verdict('unknown', 'conditions', None, why)
        points = [{qr.unknowns[0]: v} for v in vals]
        if any(_DECIMAL_ALONE.fullmatch(p.strip()) for p in (_split_top(t, ',') if qr.asks == 'all' else [t])):
            # R7: a decimal written alone stands for any value it may be the rounded or the cut form of (the module's rule, as on the
            # fixed route); with no solved value to compare, it is true only when it satisfies the conditions exactly, never false
            got = _check_conditions_points(qr, points)
            return got if got.status == 'true' else Verdict('unknown', 'conditions', None, 'a decimal that may be a value rounded or cut')
    return _check_conditions_points(qr, points)


_DECIMAL_ALONE = re.compile(r'-?\d+\.\d+(?:\.\.\.|\\ldots|\\dots|…)?')


def _domain_kept(c, pt):
    """R6 (the review of 2026-11-26): each side of the condition as written, the candidate put in, evaluated exactly with no
    simplification: True when every side evaluates; 'vanish' when a denominator vanishes (ZeroDivisionError, the one failure
    that is surely a domain); None when a side is not evaluated for any other reason, another domain lost among them (a log of a
    non-positive number, an even root of a negative one): then no true verdict, and never a false one."""
    from tools.igc.exactexpr import NotExact, evaluate
    for text, _node in c.sides:
        t = text
        for var, v in pt.items():
            t = _put_letter(t, var, '(' + _plain_value(v) + ')', times=True)
        try:
            if evaluate(t) is None:
                return None
        except ZeroDivisionError:
            return 'vanish'
        except (NotExact, ArithmeticError, ValueError, OverflowError, RecursionError, KeyError, IndexError, TypeError):
            return None
        except Exception:   # noqa: BLE001
            return None
    return True


def _check_conditions_points(qr, points):
    from tools.igc.mathbackend import symbolic as S
    worst = None
    for pt in points:
        for c in qr.conditions:
            if any(node[0] == 'exact' for _, node in c.sides):
                got = _exact_condition(c, pt)
                if got is None:
                    worst = worst or 'a side not evaluated exactly at the candidate'
                    continue
                if got is not True:
                    return got
                continue
            dom = _domain_kept(c, pt)   # R6: the condition as written, before any simplification
            if dom == 'vanish':
                fact = dict(form='domain', condition=c.text, at={x: _fmt(v) for x, v in pt.items()})
                return Verdict('false', 'conditions', fact, 'the candidate is outside the domain of a condition')
            if dom is not True:
                worst = worst or 'the condition as written is not evaluated at the candidate (its domain not shown)'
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
# R10, R11 (the review of 2026-11-26): a hypothesis on the lines before, in any form (a supposition, a test, a guess, a counterfactual
# `were`), and a value reported, recalled or refused anywhere on the line (`claims`, `earlier`, `but`, `never`): not a candidate.
_HYP_PRIOR = re.compile(r"(?i)\b(?:if|suppose|supposing|assume|assuming|maybe|perhaps|what if|let's say|say|imagine|instead|typo|"
                        r"meant|in that case|in this case|test|testing|guess|guessing|were)\b")   # `try` alone is too common
                                                                                              # (`So try more.`) to mark one
_REPORTED = re.compile(r"(?i)\b(?:claims?|claimed|says|said|thinks|thought|according|suggests?|suggested|earlier|previously|"
                       r"before|never|but|however|although)\b")


def _open_hypothesis(before):
    """The line before opens a hypothesis that is still open: a hypothesis word, and the line either ends on `,` or `:` (its
    consequence follows) or states no result of its own (`Suppose we try a value.`); a line that states its own consequence under the
    hypothesis (`If so, the answer is 2632/3.`) closes it there."""
    lines = [ln.strip() for ln in (before or '').split('\n') if ln.strip()]
    if not lines or not _HYP_PRIOR.search(lines[-1]):
        return False
    last = lines[-1]
    return last.endswith((',', ':')) or not (_BOX_OR_ANSWER.search(last) or re.search(r'=', last))


def _other_letter(s, qr):
    """A one-letter symbol in the line's formulas that is not one of the question's unknowns (`... but that was for $y$`)."""
    allowed = set(getattr(qr, 'unknowns', ()) or ())
    for seg in re.findall(r'\$([^$]*)\$', s):
        core = re.sub(r'\\[A-Za-z]+', ' ', seg)
        if set(re.findall(r'(?<![A-Za-z])[A-Za-z](?![A-Za-z])', core)) - allowed:
            return True
    return False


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
    if _open_hypothesis(before):
        return None, 'under a hypothesis on the lines before'
    if any(ch.isalpha() and not ch.isascii() for ch in re.sub(r'\$[^$]*\$', ' ', s + ' ' + (before or ''))):
        # R19 (the review of 2026-11-26): the hypothesis, rejection and conclusion words above are English; a line (or the lines
        # before it) in another language could hold any of them unread, so it states no candidate here (the absence is safe: refused)
        return None, 'words in a language the reader\'s word lists do not cover'
    if _REPORTED.search(s):
        return None, 'a value reported, recalled or refused on the line'
    if _other_letter(s, qr):
        return None, 'a value for another symbol on the line'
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


# --wrong-path check (the developer, 2026-11-26: "as if the model itself thought it was wrong"): the opening of a check, taken from
# how the model opened one earlier in the same answer. Strict: a line that starts (after a list mark or bold) with the first person or
# `let's` and a verb of checking, or with the bare word and a colon. What is taken is the opener alone, the model's own characters.
_OPENER = re.compile(r"^\s*((?:[-*]\s+)?(?:\*\*)?(?:(?:let me|let's|let us)\s+(?:double[- ]check|check|verify|re-?check)\b:?"
                     r"|(?:check|verify|verification|checking|double[- ]check)(?:\*\*)?\s*:(?:\*\*)?))", re.I)


def check_opener(line):
    """The opener of a check the model wrote at the start of `line` (`Let me check:`, `Check:`, `**Verification:**`), or None."""
    m = _OPENER.match(line or '')
    if not m:
        return None
    return m.group(1).strip()


def check_line(v, value_text='', opener=None):
    """--wrong-path check: the line software steers after the step back: the opener (the model's own, or none) and the failing
    condition's side that holds the unknown, with the candidate put in, `=` its value (`$2\\cdot (3) + 3 = 9$`). The model then writes
    on and draws the conclusion itself. None when there is no such side (a domain failure, an identity, a vector, a fixed value)."""
    f = v.fact or {}
    if f.get('form') != 'condition' or not f.get('at') or len(f['at']) != 1:
        return None
    var, at = next(iter(f['at'].items()))
    if not re.fullmatch(r'[A-Za-z]', var):
        return None
    for side, val in ((f['left'], f['left_value']), (f['right'], f['right_value'])):
        if _letters(side) and var in _letters(side):
            body = f'${_put_letter(side, var, "(" + at + ")", times=True)} = {val}$'
            return (opener + ' ' if opener else '') + body
    return None


def read_setup(lines, var):
    """Conditions read from the model's own setup lines (the equations it wrote for the question), for one unknown: a QRead whose
    verdicts are reported with the route `setup`, never certified whole, so they never close the thinking (AGENTS.md, "A check against
    the model's own setup is not a check against the question"). The interface only: the pilot's thinking text is what will use it."""
    conds = []
    for ln in lines:
        c = _relation(ln)
        if not isinstance(c, Cond):
            return QRead(None, why='a setup line the reader does not read')
        conds.append(c)
    return QRead('conditions', unknowns=(var,), conditions=tuple(conds), asks='value', restricted=True, extra=dict(setup=True))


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
