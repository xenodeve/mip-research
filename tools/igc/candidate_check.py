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
condition fails the restricted question too) and turns `unique` off. Since the second review of 2026-11-26 (G4, G5) `unique` also
needs the candidate written as a value in the form asked (_value_form, _values_in_form), an identity in the form its verb asks
(_asked_form), and a vector system proved affine (_vector_rank_full).

The canonical forms (the third review of 2026-11-26, H6a H6b; each written out in full above the function that reads it, and nothing
else is certified):
  a value    an integer (no leading zero, no sign on 0); a decimal alone (no trailing 0); a reduced fraction `\\frac{p}{q}` or `p/q`
             (q >= 2, gcd 1, the sign outside); a surd term `c\\sqrt{n}` (n squarefree > 1, c >= 2 written before it, c = 1 not
             written); a surd fraction `\\frac{c\\sqrt{n}}{q}` or `c\\sqrt{n}/q` (gcd(c, q) = 1, q >= 2; denominators rationalised); a sum
             of such terms (one sign between terms, no zero term, at most one rational term, distinct radicands, no decimal); and one
             denominator over such a sum, `\\frac{a + b\\sqrt{n}}{q}`, accepted when the gcd of q and every integer coefficient is 1
  expand     a sum of monomials with distinct exponents: no zero term, no `^1`, no unit coefficient (`1x`), no bracket, no letter in a
             denominator; simplify: the same, or one monomial alone in lowest terms that may hold letters in its denominator
  factor     an optional leading integer constant that is neither 0 nor 1, then primitive integer factors in one letter, each canonical
             as expanded and irreducible over Q by a proof (degree 1, or 2 with a non-square discriminant); every bracket holds a sum
A candidate vector is one column and nothing else (H2); a notation with two readings is judged as written, before any substitution
(H4); a power, a residue or a degree sign with two conventions is refused where this module reads it (H5); a line that states a
candidate holds one box and no hedge word (H8).

The question grammar (the second review of 2026-11-26, G2 G3 G6; docs/detect.md "The question grammar"): a question is read only
when it is consumed whole: `question_body` (ASCII and `× ÷ −` only, the answer-format lines only at the end), `grammar_prose` (each
formula `@`, a final `.` or `,` moved to the prose, no LaTeX spacing), then one of FORMS and any of FORMATS with every formula in
its role (U the unknown asked, C a condition, E an expression, D a definition, V the vector asked); the named operations by their
own whole-text forms (_read_named, _INV_FORM, enumeration_read). No word bag: a word, a mark or a form the grammar does not name
refuses the read.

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

from tools.igc.trust_gate import TRUSTED_FORMS   # noqa: E402,F401 - the forms whose acts are allowed (the third review, 2026-11-26)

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

# Words that restrict which value satisfying the conditions is asked: a value that fails a stated condition still fails, a value that
# satisfies them is not certified to be the one asked (`unique` off).
RESTRICTING = frozenset(('real', 'positive', 'negative', 'nonnegative', 'nonpositive', 'nonzero', 'integer', 'integers', 'whole',
                         'smallest', 'largest', 'least', 'greatest', 'distinct', 'rational', 'irrational', 'odd', 'even'))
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
    if _convention_refusal(t):
        return None   # H5: the candidate put in makes a power or a residue with two conventions (`(-8)^{1/3}`): not evaluated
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
    # H4 (the third review of 2026-11-26): the notation is judged as written, BEFORE any substitution (the substitution puts a product
    # sign and brackets that hide a second reading: `1/2x` becomes `1/2\cdot (3)`, `-x^2` becomes `-(3)^2`). Every definition's body,
    # every argument of a use and every segment with its uses masked by one letter (so `-f(3)^2` is judged as `-y^2`) is read by
    # tools.igc.ambiguity and question_read.two_readings; any one with two readings refuses the question, whether or not the readings'
    # values differ at the point asked.
    for name, (var, body) in defs.items():
        if _masked_two_readings(body, defs):
            return None, f'the definition of {name} has a notation with two readings'
    for inner in rest:
        if _masked_two_readings(inner, defs):
            return None, 'a use of a defined function, or its argument, has a notation with two readings'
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


def _has_two_readings(text):
    """True when a text (a side, an argument) has two readings: tools.igc.ambiguity, or question_read.two_readings (a digit before a
    fraction, a minus before a fraction raised to a power). The analyser not reading a text is not a second reading (the module's rule)."""
    from tools.igc import ambiguity
    from tools.igc.question_read import two_readings
    t = text.strip()
    if not t:
        return False
    if two_readings(t):
        return True
    for side in _REL_SPLIT.split(_clean_tex(t)):
        try:
            if side.strip() and ambiguity.ambiguous(side.strip()):
                return True
        except Exception:   # noqa: BLE001 - the ambiguity grammar not reading a side is not a second reading
            pass
    return False


def _masked_two_readings(text, defs, depth=0):
    """H4: True when `text`, with every use `f(...)` of a defined function replaced by one letter, has two readings, or any argument
    of a use has (recursively); True on an unbalanced use or past 8 levels (the substitution's own bound: refused, never read)."""
    if depth > 8:
        return True
    names = '|'.join(re.escape(n) for n in defs)
    used = set(re.findall(r'[A-Za-z]', _COMMANDS.sub(' ', text)))
    mask = next((ch for ch in 'yzwuvtsrqpnmkhgdcba' if ch not in used and ch not in defs), None)
    if mask is None:
        return True
    out, k = [], 0
    for m in re.finditer(r'(?<![A-Za-z\\])(?:' + names + r')\s*\(', text):
        if m.start() < k:
            continue   # inside an argument already taken
        lvl, j = 1, m.end()
        while j < len(text) and lvl:
            lvl += {'(': 1, ')': -1}.get(text[j], 0)
            j += 1
        if lvl:
            return True
        if _masked_two_readings(text[m.end():j - 1], defs, depth + 1):
            return True
        out.append(text[k:m.start()] + mask)
        k = j
    out.append(text[k:])
    return _has_two_readings(''.join(out))


# (3) a named operation on integers stated in words, read only when the whole question is its request (the grammar of asking around
# it, nothing else), each from its definition: the remainder of a division, the units digit, the sum of the digits, the inverse modulo
# m, the least positive integer satisfying a condition in symbols, and the finite questions of enumeration_read (G6). Software knows
# the value (route `named`: B may close on it; C never acts, the precedence ruling).
LEAST_BUDGET = 100_000   # positive integers tried for `the least n such that ...`: a bound on work, never reached is a refusal
_ASK = r'(?:what is|what\'s|find|compute|determine|calculate|evaluate)'
# the inverse modulo m asked, as the whole question: the request, then at most one sentence that states the range of the answer (G3)
_INV_FORM = re.compile(_ASK + r' (?:the (?:multiplicative )?inverse of M modulo M|(?P<sym>M))(?:[?.]|[.,] (?P<range>(?:express your '
                       r'answer )?as (?:(?P<upto>an integer from 0 to M(?:,? inclusive)?)|(?P<resid>a residue modulo M)))[.]?)?')


_MOD_WORD = re.compile(r'\\(?:pmod|bmod|mod)(?![A-Za-z])|\\operatorname\{mod\}|\bmod\b')


def _left_atom(t, i):
    """The text of the base of the power whose `^` is at t[i]: a number, a command (`\\pi`), a bracket `(...)`, or a braced command
    with its arguments (`\\frac{a}{b}`, `\\sqrt{a}`, `\\sqrt[3]{a}`); None when it is none of these."""
    j = i - 1
    while j >= 0 and t[j] == ' ':
        j -= 1
    if j < 0:
        return None
    end = j + 1
    if t[j].isdigit() or t[j] == '.':
        while j >= 0 and (t[j].isdigit() or t[j] == '.'):
            j -= 1
        return t[j + 1:end]
    if t[j].isalpha():
        while j >= 0 and t[j].isalpha():
            j -= 1
        return t[j:end] if j >= 0 and t[j] == '\\' else t[j + 1:end]
    if t[j] not in ')}]':
        return None
    k = _group_start(t, j)
    if k is None:
        return None
    if t[j] == ')':
        return t[k:end]
    while True:   # a brace or bracket group: the groups before it and the command they belong to (`\\frac{a}{b}`, `\sqrt[3]{a}`)
        p = k - 1
        while p >= 0 and t[p] == ' ':
            p -= 1
        if p >= 0 and t[p] in '}]':
            k = _group_start(t, p)
            if k is None:
                return None
            continue
        break
    q = k - 1
    while q >= 0 and t[q].isalpha():
        q -= 1
    if q >= 0 and t[q] == '\\' and q < k - 1:
        k = q
    return t[k:end]


def _group_start(t, j):
    """The index of the opener matching the closer at t[j], or None."""
    close = t[j]
    open_ = {')': '(', '}': '{', ']': '['}[close]
    lvl = 0
    while j >= 0:
        lvl += {close: 1, open_: -1}.get(t[j], 0)
        if lvl == 0:
            return j
        j -= 1
    return None


def _right_atom(t, i):
    """The text of the exponent after the `^` at t[i]: a braced group, one digit, or a command (`\\circ`); None otherwise."""
    j = i + 1
    while j < len(t) and t[j] == ' ':
        j += 1
    if j >= len(t):
        return None
    if t[j] == '{':
        lvl, k = 0, j
        while k < len(t):
            lvl += {'{': 1, '}': -1}.get(t[k], 0)
            k += 1
            if lvl == 0:
                return t[j + 1:k - 1]
        return None
    if t[j].isdigit():
        return t[j]
    m = re.match(r'\\[A-Za-z]+', t[j:])
    return m.group() if m else None


def _convention_refusal(t):
    """H5 (the third review of 2026-11-26): why a closed text has no one value under every standard convention, or None. Read by this
    module from the text itself, not left to the evaluator alone:
      a degree sign (`30^\\circ`): degrees or a number, two readings;
      a residue (`\\pmod`, `\\bmod`, `mod`) with a minus sign anywhere: a negative argument or modulus (floor, truncation or least
      non-negative residue; a modulus must be a positive integer), and a modulus that is not a positive integer;
      a power with base 0 and an exponent that is not positive (`0^0`: 1 by one convention, undefined by another), and a power of a
      negative base with an exponent that is not an integer (`(-8)^{1/3}`: the real root or the principal complex one);
      a base or an exponent this reader cannot take (not read: refused, never guessed)."""
    from tools.igc.exactexpr import evaluate
    if re.search(r'\\circ(?![A-Za-z])|°|\\degree(?![A-Za-z])', t):
        return 'a degree sign: degrees or a number (two readings)'
    if _MOD_WORD.search(t):
        if '-' in t or '−' in t:
            return 'a residue with a minus sign: a negative argument or modulus has two conventions'
        for m in re.finditer(r'\\pmod\s*\{([^{}]*)\}|\\pmod\s*([0-9]+)|(?:\\bmod|\\mod|\bmod)\s*\{?\s*([0-9]+)', t):
            n = m.group(1) or m.group(2) or m.group(3)
            if not re.fullmatch(r'\s*[1-9][0-9]*\s*', n or ''):
                return 'a modulus that is not a positive integer written as one'
    for i, ch in enumerate(t):
        if ch != '^':
            continue
        base, ex = _left_atom(t, i), _right_atom(t, i)
        if base is None or ex is None:
            return 'a power whose base or exponent is not read'
        if re.fullmatch(r'\\circ', ex):
            return 'a degree sign: degrees or a number (two readings)'
        try:
            b, e = evaluate(base), evaluate(ex)
        except Exception:   # noqa: BLE001 - a base or an exponent that is not evaluated: not read, refused
            return 'a power whose base or exponent is not evaluated'
        if b is None or e is None:
            return 'a power whose base or exponent is not evaluated'
        br = b.rational() if hasattr(b, 'rational') else None
        er = e.rational() if hasattr(e, 'rational') else None
        if br is None:
            a = _approx(b)
            if a is None or abs(a) < Fraction(1, 10 ** 30):
                return 'a power whose base\'s sign is not shown'
            br_sign = 1 if a > 0 else -1
        else:
            br_sign = (br > 0) - (br < 0)
        if br_sign == 0 and (er is None or er <= 0):
            return 'a power of 0 with an exponent that is not positive (`0^0`: two conventions)'
        if br_sign < 0 and (er is None or er.denominator != 1):
            return 'a power of a negative base with an exponent that is not an integer (the real or the principal root)'
    return None


def _integer_value(text, modulus=None):
    """The exact integer a closed expression names (or its residue modulo `modulus` for a power too large to write), or None."""
    from tools.igc.exactexpr import NotExact, evaluate
    t = _clean_tex(text)
    from tools.igc.question_read import two_readings
    if two_readings(t) or _convention_refusal(t):
        return None   # H5: a mixed number or a product (`2\frac{6}{2}`), `0^0`, a negative modulus, a degree sign
    if re.search(r'[A-Za-z]', re.sub(r'\\(?:cdot|times|left|right|[dt]?frac)(?![A-Za-z])', '', t)):
        return None   # a word or a letter in a number's place (`118 mod 32`): not read (the mutation guard)
    if t.count('{') != t.count('}') or t.count('(') != t.count(')') or re.search(r'[)\]}!]\s*[0-9]|[0-9]\s*\{|\^\s*[-+]', t) \
            or not re.fullmatch(r'[0-9+\-*/^(){}!. \\a-z]+', t):
        return None   # unbalanced braces, a product without its sign (`(a)b`, `3!4`, `1{41}`), a signed exponent, not arithmetic
    from tools.igc import ambiguity
    try:
        if ambiguity.ambiguous(t):
            return None   # two readings (`-5^{24}`)
    except Exception:   # noqa: BLE001 - the analyser does not read it: the evaluators' own refusals stand
        pass
    m = re.fullmatch(r'([0-9]+)\s*\^\s*(?:\{\s*([0-9]+)\s*\}|([0-9]+))', t)
    if m:
        base, ex = int(m.group(1)), int(m.group(2) or m.group(3))
        if modulus:
            return pow(base, ex, modulus)
        if ex * len(m.group(1)) > 20000:
            return None   # a power past 20,000 digits: not written out (a bound on work)
        return base ** ex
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
    p, segs = grammar_prose(first)   # the grammar's formulas and prose (G3): every character is a named part, `@` a formula
    if p is None:
        return None
    p = p.replace('@', 'M')            # the prose is lower case: `M` is only a formula here
    ins = [_clean_tex(s) for s in segs]
    m = re.fullmatch(_ASK + r' the remainder when M is divided by M[?.]?', p)
    if m and len(ins) == 2:
        if '-' in ins[0] + ins[1]:
            return None   # a negative number divided: the remainder has two conventions (floor or truncation)
        d = _integer_value(ins[1])
        a = _integer_value(ins[0], d) if d and d > 0 else None
        if a is None:
            return None
        return QRead('named', expr=f'{ins[0]} \\bmod {ins[1]}', value=Fraction(a % d), extra=dict(unique=True))
    m = re.fullmatch(_ASK + r' the (?:units|ones) digit of M[?.]?', p)
    if m and len(ins) == 1:
        if '-' in ins[0]:
            return None   # the units digit of a negative number: of |n|, or n mod 10: two readings
        a = _integer_value(ins[0], 10)
        if a is None:
            return None
        return QRead('named', expr=f'\\text{{the units digit of }} {ins[0]}', value=Fraction(a % 10), extra=dict(unique=True))
    m = re.fullmatch(_ASK + r' the sum of the digits of M[?.]?', p)
    if m and len(ins) == 1:
        a = _integer_value(ins[0])
        if a is None or a < 0:
            return None   # H5: the digits of a negative number (of |n|, or no digit sum at all): a convention, refused
        return QRead('named', expr=f'\\text{{the sum of the digits of }} {ins[0]}', value=Fraction(sum(map(int, str(abs(a))))),
                     extra=dict(unique=True))
    inv, mf = None, _INV_FORM.fullmatch(p)   # G3: the whole question is the request and at most one range sentence, nothing after
    if mf and mf.group('sym') and len(ins) == 1 + bool(mf.group('range')):
        mi = re.fullmatch(r'([0-9]+)\s*\^\s*\{\s*-\s*1\s*\}\s*\\pmod\s*\{?\s*([0-9]+)\s*\}?', ins[0])
        if mi:
            inv = (int(mi.group(1)), int(mi.group(2)))
    elif mf and not mf.group('sym') and len(ins) == 2 + bool(mf.group('range')):
        a, n = _integer_value(ins[0]), _integer_value(ins[1])
        if a is not None and n:
            inv = (a, n)
    if inv is not None:
        a, n = inv
        ranged = bool(mf.group('range'))
        # J3 (round 4): `from 0 to M` names the residues modulo n only when M = n - 1, `a residue modulo M` only when M = n; any
        # other bound is a range that may change what is asked (`a residue modulo 6` of the inverse modulo 7 is another number)
        if ranged and _integer_value(ins[-1]) != (n - 1 if mf.group('upto') else n):
            return None
        from math import gcd
        if n < 2 or gcd(a, n) != 1:
            return None
        value = pow(a, -1, n)
        pred = (lambda v: 0 <= v < n and (a * v) % n == 1) if ranged else (lambda v: (a * v) % n == 1)
        return QRead('named', expr=f'{a}^{{-1}} \\pmod{{{n}}}', value=Fraction(value),
                     extra=dict(unique=ranged, pred=pred, pred_text=f'{a} \\cdot v \\equiv 1 \\pmod{{{n}}}', inverse_of=(a, n)))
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
        from tools.igc import ambiguity
        for side in (m.group(1), m.group(2)):   # G10 (R9's class): a side with two readings (`-n^2`, `1/2n`) refuses the reading
            try:
                if ambiguity.ambiguous(side.strip()):
                    return None
            except Exception:   # noqa: BLE001 - the ambiguity grammar not reading a side is not a second reading
                pass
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


# (5) vectors in coordinates: named vectors defined by a column (`\mathbf{a} = \begin{pmatrix} 1 \\ 1 \\ 1 \end{pmatrix}`), one
# unknown vector asked (`find the vector $\mathbf{v}$`), conditions that are equations between expressions in +, -, a scalar times a
# vector, the dot product and the cross product (3 entries). A candidate column is put in and every condition evaluated exactly;
# the whole answer is certified when every condition is affine in v and the linear map they form has rank equal to v's dimension.
_PM = re.compile(r'\\begin\{[pbv]?matrix\}(.*?)\\end\{[pbv]?matrix\}', re.S)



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


def _one_column(value_text, var):
    """H2 (the third review of 2026-11-26): the column body when the candidate is exactly one column and nothing else: `$` signs and
    one `\\boxed{...}` around the whole text removed, then an optional `\\mathbf{v} =` (v the unknown), then `\\begin{pmatrix} ...
    \\end{pmatrix}` as the WHOLE rest (fullmatch). A sign, a factor, a sum, a second column or any other text: None (unknown)."""
    t = (value_text or '').strip()
    t = re.sub(r'^\$+|\$+$', '', t).strip()
    if t.startswith('\\boxed{'):
        depth, j = 0, len('\\boxed')
        while j < len(t):
            depth += {'{': 1, '}': -1}.get(t[j], 0)
            j += 1
            if depth == 0:
                break
        if depth or t[j:].strip(' .'):
            return None   # an unclosed box, or text after the box
        t = t[len('\\boxed{'):j - 1].strip()
    if '\\boxed' in t or '$' in t:
        return None
    t = _clean_tex(t)
    t = re.sub(r'^\\(?:mathbf|vec)\{' + re.escape(var) + r'\}\s*=\s*', '', t)
    m = _PM.fullmatch(t.strip())
    if not m or re.search(r'\\(?:begin|end)\b', m.group(1)):
        return None   # the lazy body would span two columns joined by an operator: never one column
    return m.group(1)


def _check_vectors(qr, value_text):
    body = _one_column(value_text, qr.unknowns[0])
    col = _column(body) if body is not None else None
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
    occurrences = max(len(re.findall(r'\\(?:mathbf|vec)\{' + var + r'\}', c.text)) for c in qr.conditions)
    unique = _vector_rank_full(at, len(col), occurrences)
    if unique and not all(_canonical_value(e.strip()) for e in body.split('\\\\')):
        # J8 (round 4): the whole answer also needs every entry written as a value in the canonical form (H6a), as every other
        # route needs it of its value (`2/2`, `1 + 0` are equal to 1 and not written as a value)
        return Verdict('true', 'vectors', dict(form='conditions', conditions=[c.text for c in qr.conditions]),
                       'equal to the answer; an entry not written as a value in the canonical form', False)
    return Verdict('true', 'vectors', dict(form='conditions', conditions=[c.text for c in qr.conditions]),
                   '' if unique else 'satisfies the conditions; not certified to be the only answer', unique)


def tex_q(q):
    q = Fraction(q)
    if q.denominator == 1:
        return str(q.numerator)
    return ('-' if q < 0 else '') + f'\\frac{{{abs(q.numerator)}}}{{{q.denominator}}}'


# G5 (the second review of 2026-11-26): affine is PROVED, not sampled. The vector reader has +, -, products (scalar, dot, cross) and no
# division or power, so each entry of a condition is a polynomial in v's entries of total degree at most k, the number of times v is
# written in it. g(v) = f(v) - f(0) - L v (L the linear part read at the unit vectors) is then a polynomial of degree at most k in each
# entry, and such a polynomial is identically zero exactly when it vanishes on the grid {0, ..., k}^n (a polynomial of degree <= k in
# one variable with k + 1 roots is zero; induction on n). So the conditions are affine when g vanishes on that grid, checked exactly.
VECTOR_GRID_MOST = 10 ** 4   # grid points evaluated at most: a bound on work fixed before any data was read; past it, not certified


def _vector_rank_full(at, n, k=2):
    """True when every condition is proved affine in v (above) and the linear part has rank n (a unique v), computed exactly."""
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
        k = max(int(k), 1)
        if (k + 1) ** n > VECTOR_GRID_MOST:
            return False
        from itertools import product
        for pt in product(range(k + 1), repeat=n):   # g vanishes on {0..k}^n: the conditions are affine (the proof above)
            fe = flat(at(tuple(Fraction(x) for x in pt)))
            if any(fe[r] - f0[r] - sum(pt[i] * cols[i][r] for i in range(n)) != 0 for r in range(len(f0))):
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


# ---- the grammar of a question (the second review of 2026-11-26, G2 G3 G4 G6: the acceptance closed by construction) -------------
# A question is read only when the grammar below consumes ALL of its text. Nothing is stripped, skipped or ignored: no word bag, no
# `search` where a whole match is meant. The steps, each a named part:
#   lines      the question's lines, the answer-format lines at its end (question_read.FORMAT_LINE) set apart; the other lines are one
#              text, joined by a space (a display formula on its own line is part of its sentence); a format line anywhere else refuses
#   formulas   `$...$`, `$$...$$`, `\(...\)`, `\[...\]`, each one `@` in the prose; a `.` or `,` that ends a formula is the sentence's
#              own mark and moves to the prose; LaTeX spacing (`\,` `\;` `\:` `\!` `\ ` `\quad`) inside a formula refuses (a space
#              inside a number, or a mixed number); a `$` or `\` left in the prose refuses
#   prose      lower case, runs of spaces one space; it must be ONE of FORMS below as a whole (fullmatch), then any number of FORMATS
#   roles      each `@` takes the role of the named group it falls in: U the unknown asked (one letter, or an ordered tuple of letters),
#              C a condition (a relation in symbols), E an expression (computed, rewritten, or whose roots are asked), D a definition
#              (`f(x) = ...`, a named vector `\mathbf{a} = ...`), V the vector asked (`\mathbf{v}`); a formula that does not fit its role
#              refuses the read
# What each form asks is named by the form (the grammar's `asks`): the value of a fixed expression ('fixed'); THE value of the unknown
# under the conditions ('value'); every solution ('all'); an ordered tuple ('pair'); an expression rewritten ('identity', with the verb:
# expand, factor, simplify, each with its own check of the asked form); the vector under the conditions ('vectors'). `is there`, `how
# many`, `the number of`, `true or false`, `which is larger`, `the sum of the roots`, `x + y` are in no form, so they are refused.
# The named operations (`the remainder when ...`, `the units digit of ...`, the inverse modulo m, the least positive integer such that
# ...) and the finite enumerations (enumeration_read) have their own whole-text forms (_read_named, enumeration_read.read).
_RESTR = r'(?P<R>positive|negative|nonnegative|nonpositive|nonzero|real|integer|whole|rational|irrational|odd|even|smallest|largest|' \
         r'least|greatest)'
_LIST = r'@(?:(?:,| and|, and) @)*'
_ASKV = r'(?:what is|what\'s|find|determine|compute|calculate)'
FORMS = (
    # a fixed computation in symbols (asks: its value)
    ('fixed', rf'(?:{_ASKV}|evaluate|simplify)(?: the value of)?:? (?P<E>@)[.?]?'),
    ('fixed', r'what is (?P<E>@) in simplest radical form\?', 'radical'),
    # the value of a function the question defines, at a number (`If $f(x) = ...$, what is $f(4)$?`): a fixed computation once f is put in
    ('fixed', r'(?:if|given that) (?P<D>' + _LIST + rf'),? (?:then )?{_ASKV} (?:the value of )?(?P<E>@)[?.]?'),
    # one unknown under conditions (asks: the value; with a restricting word, which value is not certified)
    ('value', r'solve for (?P<U>@):? (?P<C>' + _LIST + r')[.]?'),
    ('value', r'solve (?P<C>' + _LIST + r') for (?P<U>@)[.]?'),
    ('value', r'solve:? (?P<C>@)[.]?'),
    ('value', r'solve for the ' + _RESTR + r' value of (?P<U>@) (?:such that|for which) (?P<C>' + _LIST + r')[.]?'),
    ('value', r'(?:if|given that|suppose that|suppose) (?P<C>' + _LIST + rf'),? (?:then )?{_ASKV} (?:the (?:value of|ordered pair) )?'
              r'(?P<U>@)[?.]?'),
    ('value', rf'{_ASKV} (?:the (?:' + _RESTR + r' )?value of |the ordered pair )?(?P<U>@) (?:if|such that|for which|so that|given that|where) '
              r'(?P<C>' + _LIST + r')[.?]?'),
    ('value', r'(?:find|determine) the value of (?P<U>@) that satisfies (?P<C>' + _LIST + r')[.]?'),
    ('value', r'(?:find|determine) the ' + _RESTR + r' (?:value|solution) of (?P<U>@) (?:such that|that satisfies|for which) '
              r'(?P<C>' + _LIST + r')[.]?'),
    ('value', r'(?:what|which) (?:' + _RESTR + r' )?(?:value of )?(?P<U>@) satisf(?:ies|y) (?P<C>' + _LIST + r')\?'),
    # every solution
    ('all', r'find all (?:possible )?(?:' + _RESTR + r' )?values of (?P<U>@) (?:such that|that satisfy|for which|so that) (?P<C>'
            + _LIST + r')[.]?'),
    ('all', r'(?:if|given that) (?P<C>' + _LIST + r'),? (?:then )?find all (?:possible )?values of (?P<U>@)[.]?'),
    ('all', r'find all (?:the )?(?:' + _RESTR + r' )?(?:solutions|roots) (?:to|of) (?P<C>@)[.]?'),
    ('roots', r'find (?:all )?the (?:' + _RESTR + r' )?roots of (?P<E>@)[.]?'),
    # an expression rewritten
    ('identity', r'(?P<verb>simplify|expand|factor)(?: completely| fully)?:? (?:the expression )?(?P<E>@)[.]?'),
    # vectors
    ('vectors', r'(?:(?:let|if) (?P<D>' + _LIST + r')[.,]? (?:then )?)?find the vector (?P<V>@) such that (?P<C>' + _LIST + r')[.]?'),
)
# the leading sentence of definitions a question may open with (`Let $f(x) = ...$ and $g(x) = ...$.`); every `@` must be a definition
_DEFS_SENTENCE = r'(?:(?:let|suppose) (?P<D0>' + _LIST + r')\. )?'
# the answer-format sentences after the ask; each restricts the form of the answer, and the check holds the candidate to it
FORMATS = (
    (r' express your answer as a common fraction\.', 'fraction'),
    (r' express your answer in simplest radical form\.', 'radical'),
    (r' express your answer in simplest form\.', 'simplest'),
    (r' enter all the (?:solutions|(?:' + _RESTR.replace('?P<R>', '?:') + r' )?roots),? separated by commas\.', 'list'),
)
# H1 (the third review of 2026-11-26): a restricting word anywhere in the prose (a form's own or one inside an answer-format sentence,
# whose group the FORMATS above leave unnamed) sets `restricted`; read from the whole prose's words, not from one named group. The
# words are RESTRICTING, _RESTR's, and the other words that keep only some of the solutions (`prime`, `natural`, `nonreal`, ...).
_RESTRICTING_WORDS = RESTRICTING | frozenset(re.findall(r'[a-z]+', _RESTR.replace('?P<R>', ''))) | frozenset((
    'prime', 'primes', 'natural', 'nonreal', 'imaginary', 'composite', 'unique', 'minimum', 'maximum', 'first', 'last', 'only'))


def _restricting(prose):
    """True when a word of the prose restricts which of the values satisfying the conditions is asked (H1)."""
    return any(w in _RESTRICTING_WORDS for w in re.findall(r'[a-z]+', prose or ''))


def _spacing(inner):
    """True when a formula holds a LaTeX spacing command (`\\,` `\\;` `\\:` `\\!` `\\ ` `\\quad` `\\qquad`) or `~`; a `\\\\` (a row
    break) is read as one pair, so the space after it is not one."""
    if '~' in inner:
        return True
    for m in re.finditer(r'\\(\\|[A-Za-z]+|.)', inner):
        if m.group(1) in (',', ';', ':', '!', ' ', 'quad', 'qquad'):
            return True
    return False


_TEXT_CHARS = frozenset(chr(c) for c in range(32, 127)) | frozenset('\n\t\r×÷−')   # ASCII and the operator signs named


def question_body(question):
    """The question's text without the answer-format lines at its end, its other lines joined by a space; None when a format line
    stands before another line, there is no text, or a character is neither ASCII nor a named operator sign (a unicode look-alike,
    a space that is not ASCII, an invisible character: the mutation guard)."""
    from tools.igc.question_read import FORMAT_LINE
    if any(ch not in _TEXT_CHARS for ch in str(question or '')):
        return None
    lines = [ln.strip(' \t\r') for ln in str(question or '').strip(' \t\r\n').split('\n')]
    lines = [ln for ln in lines if ln]
    while lines and FORMAT_LINE.match(lines[-1]):
        lines.pop()
    if not lines or any(FORMAT_LINE.match(ln) for ln in lines):
        return None
    return ' '.join(lines)


_PLAIN_OPS = frozenset('+-*/^()=<>')
_PLAIN_NOT = frozenset('$\\{}[]@')


def _ascii_digit(ch):
    return '0' <= ch <= '9'


def _plain_two_readings(s):
    """Why a plain-text formula (docs/detect.md, "Plain-text formulas") is refused, or None. Each refusal is a notation with two
    readings or a product written without its sign: a space between two operands, a digit / letter / `(` right after a letter or a
    `)`, a product juxtaposed after `/` and its number, a power tower, a unary minus before a power."""
    if re.search(r"[0-9A-Za-z)] +[0-9A-Za-z(]", s):
        return 'a space between two operands (`2 x`): a product without its sign, or two formulas'
    if re.search(r'[-+][-+]', s):
        return 'two signs side by side (`+-`: plus or minus written in ASCII; `--`: a dash)'
    if re.search(r'[A-Za-z][0-9A-Za-z(]', s):
        return 'a digit, a letter or `(` right after a letter (`x2`, `f(x)`: a function or a product)'
    if re.search(r'\)[0-9A-Za-z(]', s):
        return 'a digit, a letter or `(` right after `)` (`(x)2`, `(x)(y)`)'
    if re.search(r'/ *-? *[0-9]+(?:\.[0-9]+)? *[A-Za-z(]', s):
        return 'a product juxtaposed after `/` (`1/2x`: (1/2)x or 1/(2x))'
    toks = re.findall(r'[0-9]+(?:\.[0-9]+)?|[A-Za-z]|\*\*|[-+*/^()=<>]', s)
    toks = ['^' if t == '**' else t for t in toks]

    def atom_end(i):
        """The index after the atom that starts at i (a number, optionally a letter after it, a letter, or a bracket group), else
        None."""
        if i >= len(toks):
            return None
        if toks[i] == '(':
            depth = 0
            for j in range(i, len(toks)):
                depth += {'(': 1, ')': -1}.get(toks[j], 0)
                if depth == 0:
                    return j + 1
            return None
        if _ascii_digit(toks[i][0]) or toks[i].isalpha():
            return i + 1
        return None

    for i, t in enumerate(toks):
        if t == '^':
            j = i + 1
            while j < len(toks) and toks[j] in ('-', '+'):
                j += 1
            e = atom_end(j)
            if e is not None and e < len(toks) and toks[e] == '^':
                return 'a power tower (`2^3^2`): right or left association'
        if t == '-' and (i == 0 or toks[i - 1] in _PLAIN_OPS - {')'}):
            e = atom_end(i + 1)
            if e is not None and e < len(toks) and toks[e] == '^':
                return 'a unary minus before a power (`-2^2`): -(2^2) or (-2)^2'
    return None


def plain_formulas(body):
    """(prose with every plain-text formula as `@`, [formula texts]) for a question body written with no `$`, or (None, why)
    (docs/detect.md, "Plain-text formulas"). A formula is a maximal run of formula characters: ASCII digits, `+ - * / ^ ( ) = < >`,
    a letter that stands alone (its run of letters and apostrophes is one long), `.` between two digits, a space between two formula
    characters. A run that is a bare number stays in the prose (no form holds a digit in its prose, so such a question is refused as
    before)."""
    if any(ch in _PLAIN_NOT for ch in body):
        return None, 'not a plain-text question'
    n, form = len(body), [False] * len(body)
    i = 0
    while i < n:
        ch = body[i]
        if ('A' <= ch <= 'Z') or ('a' <= ch <= 'z') or ch == "'":
            j = i
            while j < n and (('A' <= body[j] <= 'Z') or ('a' <= body[j] <= 'z') or body[j] == "'"):
                j += 1
            if j - i == 1 and ch != "'":
                form[i] = True
            i = j
            continue
        if _ascii_digit(ch) or ch in _PLAIN_OPS:
            form[i] = True
        elif ch == '.' and 0 < i < n - 1 and _ascii_digit(body[i - 1]) and _ascii_digit(body[i + 1]):
            form[i] = True
        i += 1
    prose, segs, k, i = [], [], 0, 0
    while i < n:
        if not form[i]:
            i += 1
            continue
        j = i
        while True:
            while j < n and form[j]:
                j += 1
            s = j
            while s < n and body[s] == ' ':
                s += 1
            if s > j and s < n and form[s]:
                j = s
                continue
            break
        text = body[i:j]
        if not re.fullmatch(r'[0-9.]+', text):   # a bare number stays in the prose
            why = _plain_two_readings(text)
            if why:
                return None, why
            prose.append(body[k:i])
            prose.append('@')
            segs.append(text)
            k = j
        i = j
    prose.append(body[k:])
    if not segs:
        return None, 'no plain-text formula'
    p = re.sub(r'[ \t]+', ' ', ''.join(prose)).strip(' ').lower()
    p = re.sub(r' ([.,?:])', r'\1', p)
    return p, segs


def grammar_prose(body):
    """(prose with every formula as `@`, [formula inner texts]) under the `formulas` and `prose` steps, or (None, why). A body with
    no `$`, `\\`, brace or square bracket is read by plain_formulas (its formulas written in ASCII in the sentence); when it reads
    none or refuses, the body is the prose as before (no `@` in it, so no form of the grammar holds it: refused as before, and the
    named operations' whole-text readers see it as before)."""
    if '@' in body:
        return None, 'a `@` in the question'
    if not any(ch in _PLAIN_NOT for ch in body):
        got = plain_formulas(body)
        if got[0] is not None:
            return got
    segs, prose, k = [], [], 0
    for m in _MATH.finditer(body):
        inner = next(g for g in m.groups() if g is not None)
        if _spacing(inner):
            return None, 'LaTeX spacing inside a formula (a space inside a number, or a mixed number)'
        mark = ''
        t = inner.rstrip(' \t')
        if t[-1:] in ('.', ','):
            mark, t = t[-1], t[:-1]
        if t.rstrip(' \t')[-1:] in (';', ':', '.', ',') or not t.strip(' \t'):
            return None, 'a formula that ends in a mark the grammar does not move (`;`, `:`, two marks), or an empty formula'
        prose.append(body[k:m.start()])
        # a display formula (`\[...\]`, `$$...$$`) stands on its own line: the text after it starts a new piece of the sentence
        prose.append('@' + mark + (' ' if m.group(0).startswith(('\\[', '$$')) else ''))
        segs.append(t.strip(' \t'))
        k = m.end()
    prose.append(body[k:])
    p = ''.join(prose)
    if '$' in p or '\\' in p:
        return None, 'a formula sign or a command outside a formula'
    p = re.sub(r'[ \t]+', ' ', p).strip(' ').lower()
    p = re.sub(r' ([.,?:])', r'\1', p)   # a space before a sentence mark is no content (`$x$ .`)
    return p, segs


Parse = namedtuple('Parse', 'kind roles restricted formats verb')


def grammar(body):
    """([Parse(kind, roles {role: [segment index]}, restricted, formats, verb)], segments): every FORM (then FORMATS) that consumes the
    whole prose, in the order of FORMS; ([], segments) when none does; None when the formulas or the prose refuse."""
    p, segs = grammar_prose(body)
    if p is None:
        return None
    out = []
    ats = [i for i, ch in enumerate(p) if ch == '@']
    for form in FORMS:
        kind, pat = form[0], form[1]
        rx = re.compile(_DEFS_SENTENCE + pat + r'(?P<F>(?:' + '|'.join(f for f, _ in FORMATS) + r')*)', re.A)
        m = rx.fullmatch(p)
        if not m:
            continue
        roles = {}
        for g in ('U', 'C', 'E', 'D', 'D0', 'V'):
            if g in rx.groupindex and m.group(g) is not None:
                roles.setdefault('D' if g == 'D0' else g, []).extend(j for j, i in enumerate(ats) if m.start(g) <= i < m.end(g))
        if sum(len(v) for v in roles.values()) != len(segs):
            continue
        fmts = set(form[2:])
        tail = m.group('F') or ''
        for f, name in FORMATS:
            if re.search(f, tail):
                fmts.add(name)
        restricted = bool(m.groupdict().get('R')) or _restricting(p)   # H1: a restricting word anywhere in the prose
        verb = m.group('verb') if 'verb' in rx.groupindex else None
        out.append(Parse(kind, roles, restricted, frozenset(fmts), verb))
    return out, segs


def read_question(question):
    """The question read once, only when the grammar above consumes all of it: a fixed computation, a named operation, conditions on
    named unknowns, an expression to rewrite, vectors; or None with why."""
    if not question:
        return QRead(None, why='no question')
    q = question.strip(' \t\r\n')   # ASCII white space only: any other character is judged by the grammar
    body = question_body(q)
    if body is None:
        return QRead(None, why='a line that is not part of the question\'s sentences nor an answer-format line at its end')
    try:
        from tools.igc.question_read import raw_expression, read_exact
        got = read_exact(q)
    except Exception:   # noqa: BLE001
        got = None
    if got is not None:
        expr, value = got
        from tools.igc import ambiguity
        raw = raw_expression(q)
        for text in {expr, raw} - {None}:   # G6: the notation as written, before any conversion, and as converted
            try:
                if ambiguity.ambiguous(text):
                    return QRead(None, why='the computation\'s notation has two readings')
            except Exception:   # noqa: BLE001 - the analyser does not read it: the evaluators' own refusals stand
                pass
        if isinstance(value, Fraction):
            from tools.igc.mip_planner import closing_line
            if closing_line(q)[2] == 'two readings disagree':
                return QRead(None, why='two readings of the computation disagree')
        return QRead('fixed', expr=expr, value=value)
    named = _read_named(body)
    if named is not None:
        return named
    g = grammar(body)
    if not g or not g[0]:
        return QRead(None, why='the question is not one sentence of the grammar (a word or a form that may change what is asked)')
    first = None
    for parse in g[0]:   # each a reading of the whole text; the first that reads its formulas in their roles
        got = _read_parse(parse, g[1])
        if got.kind is not None:
            return got
        first = first or got
    return first


def _read_parse(parse, segs):
    """The QRead of one whole-text parse of the grammar, or QRead(None, why) when a formula does not fit its role."""
    defs, inners = _substitute_functions([segs[j] for j in parse.roles.get('D', [])] + [segs[j] for j in range(len(segs))
                                                                                       if j not in parse.roles.get('D', [])])
    if parse.kind == 'vectors':
        return _read_vectors_parse(parse, segs)
    if parse.roles.get('D'):
        if defs is None or len(defs) != len(parse.roles['D']):
            return QRead(None, why='a formula in the definitions that is not a definition')
    elif defs:
        return QRead(None, why='a definition outside the definitions sentence')
    if defs is None:
        return QRead(None, why=inners)
    rest = [j for j in range(len(segs)) if j not in parse.roles.get('D', [])]
    sub = dict(zip(rest, inners))
    extra = dict(formats=parse.formats) if parse.formats else None
    if parse.restricted and parse.kind in ('fixed', 'identity'):
        return QRead(None, why='a restricting word beside a computation or a rewrite (it may change what is asked)')   # H1
    if parse.kind == 'fixed':
        e = sub[parse.roles['E'][0]]
        got = _read_closed_text(e)
        if got is None:
            return QRead(None, why='a closed expression the readers do not read exactly')
        return got._replace(extra=extra)
    if parse.kind == 'identity':
        e = sub[parse.roles['E'][0]]
        if _TRIG.search(e):
            return QRead(None, why='a trigonometric function (degrees or radians: two readings)')
        node = _parse(e)
        if node is None:
            return QRead(None, why='the expression is outside the reader\'s class')
        if not (_symbols(node) - {'pi'}):
            return QRead(None, why='a closed expression the fixed reader does not read')
        return QRead('identity', expr=e, value=node, unknowns=tuple(sorted(_symbols(node))),
                     extra=dict(verb=parse.verb, formats=parse.formats))
    if parse.kind == 'roots':
        e = sub[parse.roles['E'][0]]
        c = _relation(e)
        if isinstance(c, tuple) and c and c[0] == 'refuse':
            return QRead(None, why=c[1])
        if c is None:
            node = _parse(e)   # `the roots of p(x)`: p(x) = 0
            if node is None:
                return QRead(None, why='the polynomial is outside the reader\'s class')
            c = Cond(e + ' = 0', ((e, node), ('0', ('num', Fraction(0), False))), ('=',))
        syms = set()
        for _, node in c.sides:
            syms |= _symbols(node)
        syms -= {'pi'}
        if len(syms) != 1 or c.rels != ('=',):
            return QRead(None, why='roots of an expression in more than one letter, or of a relation that is not `=`')
        return QRead('conditions', unknowns=tuple(syms), conditions=(c,), asks='all', restricted=parse.restricted, extra=extra)
    conds = []
    for j in parse.roles.get('C', []):
        c = _relation(sub[j])
        if isinstance(c, tuple) and c and c[0] == 'refuse':
            return QRead(None, why=c[1])
        if not isinstance(c, Cond):
            return QRead(None, why='a formula in the place of a condition that is not a relation')
        conds.append(c)
    if not conds:
        return QRead(None, why='no condition in symbols')
    syms = set()
    for c in conds:
        for _, node in c.sides:
            syms |= _symbols(node)
    syms -= {'pi'}
    if any(not re.fullmatch(r'[A-Za-z]', s) for s in syms):
        return QRead(None, why='a symbol that is not one letter (a subscript, a function)')
    asks = 'all' if parse.kind == 'all' or 'list' in parse.formats else 'value'
    us = parse.roles.get('U', [])
    if us:
        t = _clean_tex(sub[us[0]])
        if re.fullmatch(r'[A-Za-z]', t):
            if syms != {t}:
                return QRead(None, why='the conditions hold letters other than the unknown asked')
            unknowns = (t,)
        elif re.fullmatch(r'\(\s*[A-Za-z]\s*(?:,\s*[A-Za-z]\s*)+\)', t):
            tup = tuple(re.findall(r'[A-Za-z]', t))
            if len(set(tup)) != len(tup) or set(tup) != syms or asks != 'value':
                return QRead(None, why='the ordered tuple asked is not the conditions\' unknowns')
            return QRead('conditions', unknowns=tup, conditions=tuple(conds), asks='pair', restricted=parse.restricted, extra=extra)
        else:
            return QRead(None, why='the quantity asked is not an unknown (an expression of the unknowns, a count, a yes or no)')
    else:
        if len(syms) != 1:
            return QRead(None, why='the unknown asked is not named')
        unknowns = tuple(syms)
    return QRead('conditions', unknowns=unknowns, conditions=tuple(conds), asks=asks, restricted=parse.restricted, extra=extra)


def _read_closed_text(t):
    """QRead('fixed') for a closed expression in symbols with no letter, computed exactly by exactexpr, else None. Trigonometric
    functions stay out (degrees or radians: two readings)."""
    t = _clean_tex(t)
    if _TRIG.search(t) or _letters(t) != set():
        return None
    from tools.igc import ambiguity
    try:
        if ambiguity.ambiguous(t):
            return None
    except Exception:   # noqa: BLE001
        pass
    from tools.igc.question_read import two_readings
    if two_readings(t) or _convention_refusal(t):
        return None   # H5: `0^0`, a negative modulus, `(-8)^{1/3}`, a degree sign, read here, not left to the evaluator alone
    from tools.igc.exactexpr import NotExact, evaluate
    try:
        v = evaluate(t)
    except (NotExact, ArithmeticError, ValueError, OverflowError, RecursionError, KeyError, IndexError, TypeError):
        return None
    if v is None or (hasattr(v, 'has_pi') and v.has_pi()):
        return None
    r = v.rational() if hasattr(v, 'rational') else None
    return QRead('fixed', expr=t, value=r if r is not None else v)


def _read_vectors_parse(parse, segs):
    env, conds = {}, []
    for j in parse.roles.get('D', []):
        m = re.fullmatch(r'\s*\\(?:mathbf|vec)\{([A-Za-z])\}\s*=\s*(\\begin\{[pbv]?matrix\}.*?\\end\{[pbv]?matrix\})\s*', segs[j], re.S)
        col = _column(_PM.match(m.group(2)).group(1)) if m else None
        if col is None or m.group(1) in env:
            return QRead(None, why='a formula in the definitions that is not a named column')
        env[m.group(1)] = col
    m = re.fullmatch(r'\s*\\(?:mathbf|vec)\{([A-Za-z])\}\s*', segs[parse.roles['V'][0]])
    if not m or m.group(1) in env:
        return QRead(None, why='the vector asked is not one named vector')
    unknown = m.group(1)
    for j in parse.roles.get('C', []):
        t = segs[j].strip()
        parts = re.split(r'(?<![<>!\\])=', t)
        if len(parts) != 2:
            return QRead(None, why='a vector condition that is not one equation')
        conds.append(Cond(t, ((parts[0].strip(), ('vector', parts[0].strip())), (parts[1].strip(), ('vector', parts[1].strip()))),
                          ('=',)))
    if not conds:
        return QRead(None, why='no condition on the vector')
    return QRead('vectors', unknowns=(unknown,), conditions=tuple(conds), extra=dict(env=env))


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
def check(question, value_text, qread=None, gate=True):
    """Verdict(status, route, fact, reason, unique) of a value the model states as its result. `unique` (the whole answer) also needs
    the candidate written as a value in the form asked (_values_in_form; the identity route has its own form, _asked_form), and, with
    `gate` (the default; the third review of 2026-11-26), a question and a candidate in a trusted form (tools/igc/trust_gate.py).
    `gate=False` is the form's own certificate, for record and for the forms' class tests only: no act reads it."""
    qr = qread if qread is not None else read_question(question)
    if qr.kind is None:
        return Verdict('unknown', None, None, qr.why)
    v = _check(qr, value_text)
    if v.unique and qr.kind in ('fixed', 'named', 'conditions') and not _values_in_form(qr, value_text):
        return v._replace(unique=False, reason='equal to the answer; not written as a value in the form asked')
    if v.unique and gate:
        from tools.igc.trust_gate import act_allowed
        ok, why = act_allowed('certify', question, value_text)
        if not ok:
            return v._replace(unique=False, reason='not certified: ' + why)
    return v


def _check(qr, value_text):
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
    from tools.igc.trust_gate import integer_readings
    if near is not None and r is not None and r.denominator == 1 and (near.denominator != 1 or exact is None) and \
            r in (integer_readings(near) or frozenset((near,))):
        # an integer reading of a value that is not an integer (its floor, ceiling, truncation, or a correct rounding half up or half
        # even): the value read as an integer division, its integer part or its rounding written for it; unknown, not false (the
        # developer's rulings of 2026-11-26; the stored answers: `So the answer is 0.` for -8/-9378403)
        return Verdict('unknown', 'fixed', None, 'an integer reading of the value (integer part or rounding): unknown, not false')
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
        prop = dict(fact, form='property', property=(qr.extra or {}).get('pred_text', ''))
        inv = (qr.extra or {}).get('inverse_of')
        if inv:   # H12: the computed witness of a false inverse, for the fact line: a * n, its residue modulo m, and 1
            a, mod = inv
            prop.update(a=a, modulus=mod, product=a * n, residue=(a * n) % mod, stated_int=n)
        return Verdict('false', 'named', prop, 'the stated value does not have the property asked')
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
        # G4 (the second review of 2026-11-26): equal to the expression is necessary, not enough; the whole answer is certified only
        # when the candidate IS in the form the verb asks (_asked_form), so the input written again is never certified
        verb = (qr.extra or {}).get('verb')
        node = _parse(_strip_candidate(value_text))
        st = _strip_candidate(value_text)
        whole = node is not None and _canonical_text(st) and _brackets_kept(st, verb) and _asked_form(verb, node)
        return Verdict('true', 'identity', dict(form='identity', expr=qr.expr, stated=_strip_candidate(value_text)),
                       '' if whole else f'equal to the expression; not shown to be in the form asked ({verb})', whole)
    if z is False:
        return Verdict('false', 'identity', dict(form='identity', expr=qr.expr, stated=_strip_candidate(value_text)),
                       'the stated expression minus the question\'s is not identically zero')
    return Verdict('unknown', 'identity', None, 'not shown either way')


# ---- the form an identity asks (G4; made exact by the third review of 2026-11-26, H6b) ----------------------------------------------
# The canonical forms, the only ones certified (everything else is `unique` False: equal to the expression, not shown in the form):
#   a coefficient  an integer written without a leading zero, or a reduced fraction `\frac{p}{q}` (p >= 1, q >= 2, gcd 1) with its
#                  sign outside; never 0 on a term of a sum, never 1 written before a letter (`1x`), never -1 written (`-1x` is `-x`)
#   a monomial     a coefficient (or none, meaning 1) then powers of distinct letters, each `x` (exponent 1, never written `x^1`) or
#                  `x^k` with k >= 2 an integer; a reduced fraction may hold the letters over it (`\frac{3x^2}{2}`); no double sign,
#                  no sign on 0 (`-0`)
#   expand         an expanded polynomial: a sum of monomials with distinct exponent sets, no zero term, no bracket, no letter in a
#                  denominator (no negative exponent), at most one sign between terms (`+ -3` is refused); the single term `0` is the
#                  zero polynomial
#   simplify       as expand; or ONE monomial alone that may hold powers of letters in its denominator (`\frac{3}{2x^2}`, the one
#                  Laurent monomial in lowest terms); a sum with a letter in a denominator (`x + \frac{1}{x}`) is a rational function,
#                  which has no one simplest form, so it is never certified
#   factor         a product (or a power) over the integers: an optional leading integer constant that is neither 0 nor 1 (a factor 1
#                  is not written; the zero polynomial is not "factored"), then factors that are each a canonical expanded polynomial
#                  (above), primitive, with integer coefficients, in one letter, and irreducible over Q by a proof: degree 1, or
#                  degree 2 with a discriminant that is not a square (a degree-2 polynomial is reducible over Q exactly when it has a
#                  rational root); degree 3 or more, or two letters, is never certified
# The text is held to it too (_canonical_text): no leading zero (`05`), no two signs in a row (`+-`, `--`), no leading `+`.
def _canonical_text(t):
    """H6b/H6a: False when the text writes a number with a leading zero, two signs in a row, a leading `+` or an empty group."""
    t = re.sub(r'\s+', ' ', t or '').strip()
    return not (re.search(r'(?<![0-9.])0[0-9]', t) or re.search(r'[-+−]\s*[-+−]', t) or re.match(r'\+', t)
                or re.search(r'\{\s*\}|\(\s*\)', t))


def _brackets_kept(t, verb):
    """H6b: the parser drops a bracket that changes nothing (`(x^2 + 1)`, `((x - 1)(x + 1))`), so the text is read for them: an
    expanded or simplified form holds no bracket at all; in a factored form every bracket holds a sum (a `+` or `-` between two
    terms at its own top level), so `(x)`, `(3)` and a bracket around the whole product are refused."""
    if verb in ('expand', 'simplify'):
        return not re.search(r'[()\[\]]|\\left|\\right', t)
    stack = []
    for k, ch in enumerate(t):
        if ch == '(':
            stack.append(k)
        elif ch == ')':
            if not stack:
                return False
            inner = t[stack.pop() + 1:k]
            depth, binary, seen = 0, False, False
            for c in inner:
                if c in '({':
                    depth += 1
                elif c in ')}':
                    depth -= 1
                elif depth == 0 and c in '+-' and seen:
                    binary = True
                if not c.isspace():
                    seen = True
            if not binary:
                return False
    return not stack and '[' not in t


def _mono(node, laurent=False):
    """(coefficient, ((letter, exponent), ...)) of a monomial written in the canonical form above, else None; with `laurent`, a
    letter may stand in the denominator of a reduced fraction (a negative exponent)."""
    k = node[0]
    if k == 'num':
        return (Fraction(node[1]), ()) if not node[2] and Fraction(node[1]).denominator == 1 else None
    if k == 'sym':
        return (Fraction(1), ((node[1], 1),)) if re.fullmatch(r'[A-Za-z]', str(node[1])) else None
    if k == 'pow':
        b, e = node[1], node[2]
        if b[0] == 'sym' and re.fullmatch(r'[A-Za-z]', str(b[1])) and e[0] == 'num' and not e[2] and \
                Fraction(e[1]).denominator == 1 and e[1] >= 2:
            return (Fraction(1), ((b[1], int(e[1])),))
        return None   # `x^1`, `x^0`, a power of a number (`2^3`, a computation), a negative or fractional exponent
    if k == 'neg':
        if node[1][0] in ('neg', 'add'):
            return None   # a double sign
        m = _mono(node[1], laurent)
        return (-m[0], m[1]) if m and m[0] != 0 else None
    if k == 'mul':
        coef, xs = None, {}
        for j, f in enumerate(node[1]):
            m = _mono(f, False)
            if m is None:
                return None
            if not m[1]:
                if j != 0 or m[0] in (0, 1) or m[0] < 0:
                    return None   # one coefficient, first, never 0, never 1 written, its sign outside
                coef = m[0]
                continue
            if m[0] != 1 or any(v in xs for v, _ in m[1]):
                return None
            xs.update(dict(m[1]))
        return (coef if coef is not None else Fraction(1), tuple(sorted(xs.items()))) if xs else None
    if k == 'div':
        a, b = _mono(node[1], False), _mono(node[2], False)
        if a is None or b is None or a[0].denominator != 1 or b[0].denominator != 1 or a[0] < 1 or b[0] < 1:
            return None   # the numerator's sign outside; integer coefficients over and under
        if b[1] and not laurent:
            return None   # a letter in a denominator: a rational function, certified only as one monomial alone (simplify)
        from math import gcd
        if gcd(int(a[0]), int(b[0])) != 1 or (not b[1] and b[0] == 1) or {v for v, _ in a[1]} & {v for v, _ in b[1]}:
            return None
        if not b[1] and not a[1] and b[0] < 2:
            return None
        return (a[0] / b[0], tuple(sorted(a[1] + tuple((v, -e) for v, e in b[1]))))
    return None


def _poly(node, laurent=False):
    """{exponents: coefficient} of an expanded polynomial in the canonical form above, else None (with `laurent`, one monomial alone
    may hold letters in its denominator)."""
    items = node[1] if node[0] == 'add' else [(1, node)]
    single = len(items) == 1
    out = {}
    for sign, t in items:
        if sign not in (1, -1):
            return None
        m = _mono(t, laurent and single)
        if m is None or m[1] in out or (node[0] == 'add' and m[0] < 0):
            return None
        if m[0] == 0 and (not single or sign != 1 or node[0] == 'add'):
            return None   # a zero term in a sum, or a sign on 0
        out[m[1]] = sign * m[0]
    return out


def _irreducible_factor(node):
    """(letter, degree) of a primitive polynomial factor with integer coefficients in one letter that is irreducible over Q by a proof,
    else None."""
    p = _poly(node)
    if p is None or any(c.denominator != 1 or any(e < 0 for _, e in ex) for ex, c in p.items()):
        return None
    letters = {v for ex in p for v, _ in ex}
    if len(letters) != 1 or any(len(ex) > 1 for ex in p):
        return None
    x = letters.pop()
    coef = {(ex[0][1] if ex else 0): int(c) for ex, c in p.items()}
    deg = max(coef)
    from math import gcd, isqrt
    g = 0
    for c in coef.values():
        g = gcd(g, c)
    if g != 1:
        return None
    if deg == 1:
        return (x, 1)
    if deg == 2:
        a, b, c = coef.get(2, 0), coef.get(1, 0), coef.get(0, 0)
        d = b * b - 4 * a * c
        if d < 0 or isqrt(d) ** 2 != d:
            return (x, 2)
    return None


def _factored(node):
    """True when the candidate is written as a product over the integers of irreducible factors (see above)."""
    if node[0] == 'neg':
        node = node[1]
    factors = node[1] if node[0] == 'mul' else [node] if node[0] == 'pow' else None
    if factors is None:
        return False
    letters, nonconst = set(), 0
    for j, f in enumerate(factors):
        if f[0] == 'num':
            if j != 0 or f[2] or Fraction(f[1]).denominator != 1 or Fraction(f[1]) in (0, 1):
                return False   # H6b: a leading constant 0 (the zero polynomial is not factored) or 1 (not written)
            continue
        n = 1
        if f[0] == 'pow' and f[2][0] == 'num' and not f[2][2] and Fraction(f[2][1]).denominator == 1 and f[2][1] >= 2:
            f, n = f[1], int(f[2][1])
        got = _irreducible_factor(f)
        if got is None:
            return False
        letters.add(got[0])
        nonconst += n
    return nonconst >= 1 and len(letters) == 1 and (node[0] == 'pow' or len(factors) >= 2)


def _asked_form(verb, node):
    if verb == 'expand':
        p = _poly(node)
        return p is not None and all(e > 0 for ex in p for _, e in ex)
    if verb == 'simplify':
        return _poly(node, laurent=True) is not None
    if verb == 'factor':
        return _factored(node)
    return False


# ---- the form of a value (round 2 of the review of 2026-11-26; made exact by round 3, H6a) ------------------------------------------
# A candidate equal to the asked value is the whole answer only when it is written as a value, not as a computation of one (`2 + 3`
# for `What is 2 + 3?`, the question's own expression written again). The canonical value form, the only one certified (a text
# grammar, read from the characters, spaces between tokens free, a space between two digits refused):
#   an integer        `0` or a digit 1-9 then digits (no leading zero), with `-` before it when negative, never on 0 (`-0`)
#   a decimal         an integer part as above, `.`, digits not ending in 0 (`2.5`, never `2.50`); only alone, never in a sum
#   a fraction        `\frac{p}{q}` or `p/q`, p >= 1, q >= 2, gcd(p, q) = 1, the sign outside (`-\frac{1}{2}`; never `\frac{-1}{2}`)
#   a surd term       `c\sqrt{n}`: n a squarefree integer > 1 (at most VALUE_RADICAND_MOST), c an integer >= 2 written before it
#                     with nothing between (c = 1 not written, `-` for c = -1); no `\cdot`, no bracket
#   a surd fraction   `\frac{c\sqrt{n}}{q}` or `c\sqrt{n}/q` (c as above), q >= 2, gcd(c, q) = 1 (c = 1: gcd 1); denominators are
#                     rationalised: no root in a denominator
#   a sum             terms of the kinds above (no decimal), each after one sign (`--5`, `+-`, `- -` refused), no zero term, at most
#                     one rational term, distinct radicands, no nested fraction
#   one denominator   `\frac{a + b\sqrt{n} + ...}{q}` (accepted): a numerator that is a sum of integer terms and integer surd terms
#                     as above (its first term may carry `-`; then no `-` outside), q >= 2, and the gcd of q and every integer
#                     coefficient of the numerator equal to 1 (`\frac{2 + 2\sqrt{3}}{2}` refused)
# Everything else (a product, a power, a bracket, `\pi`, a root of a non-squarefree number, a nested fraction, a mixed number) is not
# a value here, so `unique` is off. The answer-format sentences hold it to more: `a common fraction` (an integer or a fraction),
# `simplest radical form` and `simplest form` (no decimal).
VALUE_RADICAND_MOST = 10 ** 12   # the largest radicand whose squarefreeness is tested by trial division: a bound on work (as before)


def _sqfree(n):
    if n < 2:
        return False
    k = 2
    while k * k <= n:
        if n % (k * k) == 0:
            return False
        k += 1
    return True


_V_POS = r'[1-9][0-9]*'
_V_SQRT = r'\\sqrt\{(' + _V_POS + r')\}'


def _v_radicand(s):
    n = int(s)
    return n if n <= VALUE_RADICAND_MOST and _sqfree(n) else None


def _v_term(t):
    """One unsigned term of the canonical value form: ('q', Fraction, decimal) or ('r', radicand), or None."""
    from math import gcd
    if re.fullmatch(r'0|' + _V_POS, t):
        return ('q', Fraction(int(t)), False)
    if re.fullmatch(r'(?:0|' + _V_POS + r')\.[0-9]*[1-9]', t):
        return ('q', Fraction(t), True)
    m = re.fullmatch(r'(' + _V_POS + r')/(' + _V_POS + r')|\\frac\{(' + _V_POS + r')\}\{(' + _V_POS + r')\}', t)
    if m:
        p, q = int(m.group(1) or m.group(3)), int(m.group(2) or m.group(4))
        return ('q', Fraction(p, q), False) if q >= 2 and gcd(p, q) == 1 else None
    m = re.fullmatch(r'(' + _V_POS + r')?' + _V_SQRT, t)
    if m:
        c, n = int(m.group(1) or 1), _v_radicand(m.group(2))
        return ('r', n) if n and (m.group(1) is None or c >= 2) else None
    m = re.fullmatch(r'\\frac\{(' + _V_POS + r')?' + _V_SQRT + r'\}\{(' + _V_POS + r')\}|(' + _V_POS + r')?' + _V_SQRT + r'/(' +
                     _V_POS + r')', t)
    if m:
        cs, ns, qs = (m.group(1), m.group(2), m.group(3)) if m.group(2) else (m.group(4), m.group(5), m.group(6))
        c, n, q = int(cs or 1), _v_radicand(ns), int(qs)
        return ('r', n) if n and (cs is None or c >= 2) and q >= 2 and gcd(c, q) == 1 else None
    return None


def _v_split(t):
    """[(sign, term text)] of a text split at its top-level `+` and `-` (a first `-` is the first term's sign), or None when two
    signs stand together, a sign ends the text or a term is empty."""
    out, depth, cur, sign = [], 0, '', 1
    for k, ch in enumerate(t):
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
        if depth == 0 and ch in '+-':
            if k == 0 and ch == '-':
                sign = -1
                continue
            if not cur:
                return None
            out.append((sign, cur))
            cur, sign = '', (1 if ch == '+' else -1)
            continue
        cur += ch
    if not cur or depth:
        return None
    out.append((sign, cur))
    return out


def _v_sum_ok(terms):
    """The rules of a sum (above) over [(kind, ...)]: no zero term, at most one rational term, distinct radicands, no decimal."""
    if len(terms) == 1:
        return True
    qs = [x for x in terms if x[0] == 'q']
    rads = [x[1] for x in terms if x[0] == 'r']
    return len(qs) <= 1 and all(x[1] != 0 and not x[2] for x in qs) and len(set(rads)) == len(rads)


def _canonical_value(text):
    """True when `text` is in the canonical value form written above (H6a)."""
    from math import gcd
    t = (text or '').strip()
    if re.search(r'[0-9]\s+[0-9]', t):
        return False   # a space inside a number
    t = re.sub(r'\s+', '', t)
    if not t:
        return False
    m = re.fullmatch(r'(-?)\\frac\{(.+)\}\{(' + _V_POS + r')\}', t)
    num_parts = _v_split(m.group(2)) if m and '\\frac' not in m.group(2) else None
    if num_parts is not None and len(num_parts) > 1:
        q = int(m.group(3))   # one denominator under a sum of integer and integer surd terms
        if m.group(1) and num_parts[0][0] < 0:
            return False   # a sign outside and inside
        coefs, terms = [q], []
        for _sign, p in num_parts:
            mt = re.fullmatch(r'(0|' + _V_POS + r')|(' + _V_POS + r')?' + _V_SQRT, p)
            if not mt:
                return False
            if mt.group(1) is not None:
                terms.append(('q', Fraction(int(mt.group(1))), False))
                coefs.append(int(mt.group(1)))
            else:
                n = _v_radicand(mt.group(3))
                if not n or (mt.group(2) is not None and int(mt.group(2)) < 2):
                    return False
                terms.append(('r', n))
                coefs.append(int(mt.group(2) or 1))
        g = 0
        for c in coefs:
            g = gcd(g, c)
        return q >= 2 and g == 1 and _v_sum_ok(terms)
    parts = _v_split(t)
    if parts is None:
        return False
    terms = []
    for sign, p in parts:
        x = _v_term(p)
        if x is None:
            return False
        if x[0] == 'q' and x[1] == 0 and sign < 0:
            return False   # `-0`
        terms.append(x)
    return _v_sum_ok(terms)


def _value_form(text, formats=frozenset()):
    """True when the candidate text is written in the canonical value form (above), and in the form the answer-format sentences ask."""
    t = _strip_candidate(text)
    if re.fullmatch(r'-?[0-9]{1,3}(?:,[0-9]{3})+', t):
        t = t.replace(',', '')
    if _parse(t) is None or not _canonical_value(t):
        return False
    decimal = bool(re.search(r'[0-9]\.[0-9]', t))
    if decimal and formats & {'fraction', 'radical', 'simplest'}:
        return False
    if 'fraction' in formats and ('sqrt' in t or 'pi' in t):
        return False
    return True


def _values_in_form(qr, value_text):
    """Every value of the candidate (one, a list, a tuple's entries) in value form."""
    fm = frozenset((qr.extra or {}).get('formats') or ())
    t = _strip_candidate(value_text)
    if qr.asks == 'pair':
        m = re.fullmatch(r'\((.*)\)', t)
        parts = _split_top(m.group(1), ',') if m else [t]
    elif qr.asks == 'all':
        parts = _split_top(t, ',')
    else:
        parts = [t]
    out = []
    for p in parts:
        if '\\pm' in p or '±' in p:
            a, _, b = re.split(r'(\\pm|±)', p, maxsplit=1)
            out += [a.strip() or '0', b.strip()] if a.strip() else [b.strip()]
        else:
            out.append(p)
    return all(_value_form(p, fm) for p in out if p)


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
        if any(_DECIMAL_ALONE.fullmatch(p.strip()) for p in parts):
            # G9 (R7's class): a decimal entry of a tuple stands for any value it may be the rounded or cut form of, as one value does
            got = _check_conditions_points(qr, points)
            return got if got.status == 'true' else Verdict('unknown', 'conditions', None, 'a decimal that may be a value rounded or cut')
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
            if evaluate(t) is None or _convention_refusal(t):
                return None   # H5: a power or a residue with two conventions at the candidate: the domain is not shown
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
# H8 (the third review of 2026-11-26): the words of a hedge, a condition or an alternative, refused ANYWHERE on a line that states a
# candidate (between two boxes, after `the answer is`, inside `\text{...}`). The hypothesis words of _HYP_HEAD that also open a plain
# conclusion (`should`, `would`, `check`, `say`, `try`, `test`) stay where they are, read before the answer only.
_HEDGE_LINE = re.compile(r"(?i)\b(?:or|maybe|perhaps|unless|if|iff|either|possibly|possible|probably|likely|might|could|whether|"
                         r"suppose|supposing|assume|assuming|otherwise|instead|alternatively|alternative|guess|unsure|uncertain|"
                         r"when|whenever|depending|depends)\b")
_REPORTED = re.compile(r"(?i)\b(?:claims?|claimed|says|said|thinks|thought|according|suggests?|suggested|earlier|previously|"
                       r"before|never|but|however|although)\b")


# G8: the words that may stand before a stated answer: conclusion words, the words of `the (final) answer is`, the writer's own
# affirmation in the first person (`Okay, I am confident the answer is`, `So yes, the answer is`, `I will write \boxed{v}`), list
# marks and bold. A subject other than the writer (`Bob found`, `the book says`) or any other word is not here, so it is refused.
_HEAD_OK = re.compile(r"(?i)[$\s*#>:\-(),.\\\[]*(?:(?:so|thus|therefore|hence|then|and|finally|overall|in conclusion|in summary|"
                      r"which means|this means|that means|we get|this gives|which gives|giving|we have|the|final|answer|our|my|"
                      r"okay|ok|yes|i|i'm|i'll|i am|i will|am|will|confident|sure|done|now|write|put|go with|format|it|as)"
                      r"[$\s*#>:\-(),.]*)*")


def _after_last_box(s):
    """The text after the closing brace of the last `\\boxed{...}` on the line ('' when it does not close)."""
    k = s.rfind('\\boxed{')
    depth, j = 0, k + len('\\boxed')
    while j < len(s):
        depth += {'{': 1, '}': -1}.get(s[j], 0)
        j += 1
        if depth == 0:
            return s[j:]
    return ''


def _open_hypothesis(before):
    """The line before opens a hypothesis that is still open: a hypothesis word, and the line either ends on `,` or `:` (its
    consequence follows) or states no result of its own (`Suppose we try a value.`); a line that states its own consequence under the
    hypothesis (`If so, the answer is 2632/3.`) closes it there."""
    lines = [ln.strip() for ln in (before or '').split('\n') if ln.strip()]
    if not lines or not _HYP_PRIOR.search(lines[-1]):
        return False
    last = lines[-1]
    if last.endswith((',', ':', '?')):
        return True   # its consequence follows, or it is a question (`What if $x = 2$?`): still open
    if _BOX_OR_ANSWER.search(last):
        return False
    # J4 (round 4): an `=` closes the hypothesis only inside a consequence the line draws (after `then`, `so`, `we get`, ...); the
    # `=` of the supposition itself (`Suppose $x = 5$.`, `Assume $x = 5$.`) states what is supposed, not a result
    return not _CONSEQUENCE.search(last)


_CONSEQUENCE = re.compile(r"(?i)(?:\b(?:then|so|thus|hence|therefore|we get|we have|this gives|which gives|gives|giving|yields?)\b|"
                          r"\\implies|\\Rightarrow|⇒|=>).*=")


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
        # G8 (the second review of 2026-11-26): the whole line is read, not only what stands before the value. A rejection anywhere
        # outside the formulas (`$\boxed{3}$ is wrong.`, `..., wait no`), anything after the box but closing marks, and a subject
        # before the answer that is not a conclusion word (`Bob found the answer is 5.`) state no candidate.
        if _REJECT.search(re.sub(r'\$[^$]*\$', ' ', s)):
            return None, 'a rejection word on the line'
        if not _HEAD_OK.fullmatch(head):
            return None, 'a value attributed to a subject, or words before the answer that are not a conclusion'
        if '\\boxed{' in s and not re.fullmatch(r'[\s$.,;:!)\]*]*', _after_last_box(s)):
            return None, 'words after the box'
        if '\\boxed{' in s:
            from tools.igc.standard_score import last_boxed
            v = last_boxed(s)
        else:
            v = re.sub(r'^\s*(?:definitely|exactly|simply|just|still|clearly)\s+', '', s[m.end():])
            v = re.sub(r'[.\s]+$', '', v.strip())
        if not v or re.search(r'(?i)\bor\b', v):
            return None, 'no single value'
        return _hedged(s) or (v, None)
    head = plain[:mm.start()]
    if head.strip() and not _CONCLUDE.search(head):
        return None, 'a binding inside a sentence with no conclusion word'
    if _HYP_HEAD.search(head) or _REJECT.search(s):
        return None, 'under a hypothesis or rejection word'
    v = mm.group(1).strip()
    if re.search(r'[A-Za-z]', re.sub(r'\\(?:frac|sqrt|pi|pm|cdot|times|left|right|dfrac|tfrac)', '', v)):
        return None, 'the value holds a letter or a word'
    return _hedged(s) or (v, None)


def _hedged(s):
    """H8 (the third review of 2026-11-26), read last so the earlier reasons keep their counts: (None, why) when the line holds more
    than one box (`\\boxed{2} or \\boxed{3}`), or a hedge, condition or alternative word anywhere (_HEDGE_LINE; the words inside a
    formula's text too, LaTeX commands set aside), else None."""
    if s.count('\\boxed{') > 1:
        return None, 'more than one box on the line'
    if _HEDGE_LINE.search(_COMMANDS.sub(' ', s)):
        return None, 'a hedge or an alternative word on the line'
    return None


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
    if f.get('form') == 'property' and all(k in f for k in ('a', 'modulus', 'product', 'residue', 'stated_int')):
        # H12 (the third review of 2026-11-26): a false inverse modulo m: the product and its residue, plain mathematics software
        # computed; never the inverse itself. When the residue is 1 the stated value fails the range asked (0 to m - 1).
        a, m, n, p, r = f['a'], f['modulus'], f['stated_int'], f['product'], f['residue']
        par = lambda k: f'({k})' if k < 0 else str(k)   # noqa: E731
        if r != 1:
            return f"${par(a)} \\cdot {par(n)} = {p} \\equiv {r} \\pmod{{{m}}}$, and ${r} \\neq 1$."
        return f"${n} < 0$." if n < 0 else f"${n} > {m - 1}$."
    # no fact line for any other form: a true verdict ('conditions', 'value' with a value) is never stated as false, and a 'property'
    # fact without its computed witness states nothing (the caller then puts no line: the absence is safe, nothing is said)
    return ''
