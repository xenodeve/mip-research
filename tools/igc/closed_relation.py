"""closed_relation.py: the closed relations other than `=` (coverage plan W4 / M3, master plan D1, D2, D8; the developer 2026-11-25).

Built from the definitions of the relations, never from a set's rows. Every relation is read between closed numbers only: a side with a
symbol nothing binds (`x`, `a_n`, `e`, `i`) is not read. What each relation means, and how its truth is proven:

- order `<`, `\\le`, `>`, `\\ge` (`\\leq`, `\\geq`, `\\lt`, `\\gt`, `≤`, `≥`, `<=`, `>=`), and chains (`2 < \\sqrt{5} < 3`): a chain is the
  conjunction of its links, each link judged as written;
- `\\ne` (`\\neq`, `≠`, `!=`): the two values differ (`!=` right after a number or a bracket is not read: `5!=120` is a factorial
  before `=`);
- a congruence `a \\equiv b \\pmod m` (`≡`; `\\pmod{m}`, `\\pmod m`, `\\mod m`, `(\\text{mod } m)`, `(mod m)`; on the line, after the
  relation): a, b, m integers and m | a - b. This module only judges a written congruence; `relation_put` puts a residue;
- divisibility `a \\mid b`, `a \\nmid b` (`∣`, `∤`; a bare `|` is an absolute value and is never read as `\\mid`): integers, b = a k;
- membership `\\in`, `\\notin` (`∈`, `∉`) of one closed number in a set written with numbers: a roster `\\{1, 3, 5\\}`, an interval
  `(p, q)`, `[p, q]`, `[p, q)`, `(p, q]` with closed or infinite ends, `\\mathbb{Z}`, `\\mathbb{Q}`, `\\mathbb{R}`, `\\mathbb{C}`, and the
  positive integers `\\mathbb{Z}^+` / `\\mathbb{Z}_{>0}`. `\\mathbb{N}` is read except at 0 (whether 0 is in it is a convention). Primes
  are not read: no notation names them (`\\mathbb{P}` is also a probability), and "is prime" is prose;
- `\\implies` / `\\Rightarrow` / `\\iff` (`⇒`, `⟹`, `⇔`, `⟺`) between two closed relations: false only when the left is true and the
  right false (for `\\iff`, when the two differ). A side that is no relation, or holds a symbol, is not read (the symbolic reader's).

Exactness. A closed side is evaluated by `exactexpr.evaluate` into Q(sqrt 2, sqrt 3, ...)[pi, 1/pi], where every value is spelled one
way only (square roots of distinct squarefree integers are linearly independent over Q, and pi is transcendental), so two values are
equal exactly when their spellings are: equality is decided by algebra. A strict order is decided by the sign of the difference: zero
by algebra; otherwise by rigorous interval bounds (`Value.interval`: each root between its integer square root at 10^-d and that plus
10^-d, pi between 50-digit bounds), at 30, 80 and 200 digits; when the interval still touches 0 the verdict is unknown. No float is ever
used. Integer arithmetic past exactexpr's size limit (`2^{100}`, `3^{2024} \\bmod 7` inside a congruence) is evaluated here with Python
integers (+, -, x, ^, brackets only; a power taken mod m inside a congruence).

A decimal written alone as a side (`2.236`, `1.4142...`) stands for any value it may be the rounded or the cut form of, with u = 10^-k
for k places: rounded [d - u/2, d + u/2], cut toward zero [d, d + u] (d > 0) or [d - u, d] (d < 0); their union, closed (for 0.00...,
[-u, u]). A relation is true when it holds for every value there, false when it fails for every one, else unknown (`\\sqrt{5} < 2.24`
and `\\sqrt{5} < 2.236` are unknown: 2.24 may be the rounded sqrt 5; `\\sqrt{5} < 2.25` is true). A decimal inside a larger expression (`2 \\times 1.41`) is not read.
An angle in degrees beside a number that is no angle (`\\pi < 180^\\circ`) is not read. A part of a line that works modulo m (a modulus
named with no `\\equiv`) is not read.

Asserted or not (default: not). A relation is judged only where the line states it as a claim; otherwise the verdict is 'unknown' and
`arith` keeps what the arithmetic alone says. Read from notation and structure, within the relation's sentence:
- a `?` in the sentence: asked;
- in the premise of an implication (left of `\\implies`): a hypothesis; in its consequence: asserted only when the premise is a closed
  relation found true and the implication is itself asserted;
- before it in the sentence, every word must be a claim opener (`So`, `Thus`, `Since`, `Then`, `We have`, `Note that`, a list marker,
  other math); any other word is not read as a claim (a condition `if`, `for`, `when`, `we need`, `so that`, `such that`, `check`, `is`
  ... or anything unlisted);
- after it in the sentence, before a consequence word (`so`, `thus`, `which`, `then`, `and` ...), no condition (`for`, `if`, `when`,
  `unless`, `only`, `provided` ...); and nowhere after it in the sentence a rejection (`wrong`, `false`, `incorrect`, `not true`,
  `impossible`, `contradiction`, `no`, `wait`, `or`, `vs`);
- the next sentence, or the next line when the sentence ends the line, does not open with a rejection (`No`, `Wait`, `Wrong`, `Oops`,
  `Hmm`, `Actually`, `That's wrong`).

Step back. A false asserted relation gets a verdict and its span, and no step back, unless one side is a single number the arithmetic
fixes uniquely. For an order relation, `\\ne`, divisibility, membership or an implication no number is fixed (many values satisfy it),
so never. For a congruence `A \\equiv r \\pmod m` with r written as an integer 0 <= r < m and A not itself such an integer, the least
residue of A mod m is the one right r: `step_back` is r and that residue (basis 'residue'); with both sides residues in range either may
be the wrong one, and both are listed as candidates, nothing chosen. `changes_conclusion` is true exactly for those steps back (a residue
is used as written by what follows); it is false for every other verdict (what follows from a wrong order relation is the model's
reasoning, not notation).

    check_line(line, after='', context='') -> list[Verdict]   one per relation of the six kinds on the line, read or not (`after`: the
                                                              next line; `context`: the text before, for a congruence's modulus)
    acts(line, after='', context='') -> list[Verdict]         the false ones with a step back
    found(line) -> list[(kind, rel, start, end)]              the relations of the six kinds a line writes

Verdict(status, kind, rel, arith, read, asserted, reason, unit, span, left, right, step_back, candidates): status 'true' / 'false' /
'unknown'; kind 'order' / 'ne' / 'congruence' / 'divides' / 'member' / 'implication'; arith what the arithmetic alone says; read: both
sides closed (for an implication, both parts closed relations); asserted None or the reason the line does not assert it; reason what
the arithmetic found, or why the relation is not read (then `asserted` is 'not read' for a relation outside any unit); span the
relation from its left side's start to its right side's end in the line; left, right Side(text, start, end). Num and StepBack as in
`closed_equation`.
"""
import re
from collections import namedtuple
from fractions import Fraction

from tools.igc import exactexpr

Side = namedtuple('Side', 'text start end')
Num = namedtuple('Num', 'role value start end text')
StepBack = namedtuple('StepBack', 'num value text basis')
Verdict = namedtuple('Verdict', 'status kind rel arith read asserted reason unit span left right step_back candidates')

MOST_BITS = 2_000_000     # an integer past this many bits is not built here
MOST_EXP = 10 ** 6
DIGITS = (30, 80, 200)    # the interval bounds tried, in decimal places

# --------------------------------------------------------------------------------------------------------------------------------
# relations

_REL = re.compile(
    r'\\not\s*(?:\\(?:equiv|in|mid|le|leq|ge|geq)(?![A-Za-z])|=|<|>)'
    r'|\\(?:leqslant|geqslant|leq|geq|le|ge|lt|gt|neq|ne|notin|in|equiv|nmid|mid|implies|Longrightarrow|Rightarrow|iff'
    r'|Longleftrightarrow|Leftrightarrow|approx|simeq|sim|cong|to|rightarrow|longrightarrow|mapsto|subseteq|subset|supseteq|supset'
    r'|perp|parallel|ll|gg|propto)(?![A-Za-z])'
    r'|<=>|<=|>=|!=|==|=>|->|<-|<<|>>|[≤≥≠∈∉≡∣∤⇒⟹⇔⟺≈→]|<|>|=')

_NORM = {r'\le': '<=', r'\leq': '<=', r'\leqslant': '<=', '≤': '<=', '<=': '<=', r'\ge': '>=', r'\geq': '>=', r'\geqslant': '>=',
         '≥': '>=', '>=': '>=', r'\lt': '<', '<': '<', r'\gt': '>', '>': '>', r'\ne': '!=', r'\neq': '!=', '≠': '!=', '!=': '!=',
         r'\in': 'in', '∈': 'in', r'\notin': 'notin', '∉': 'notin', r'\equiv': 'equiv', '≡': 'equiv', r'\mid': 'mid', '∣': 'mid',
         r'\nmid': 'nmid', '∤': 'nmid', r'\implies': 'implies', r'\Rightarrow': 'implies', r'\Longrightarrow': 'implies',
         '⇒': 'implies', '⟹': 'implies', r'\iff': 'iff', r'\Leftrightarrow': 'iff', r'\Longleftrightarrow': 'iff', '⇔': 'iff',
         '⟺': 'iff', '=': '=', '==': '='}
_NOT = {'equiv': 'nequiv', 'in': 'notin', 'mid': 'nmid', '<=': '>', '>=': '<', '=': '!=', '<': 'not<', '>': 'not>'}
KIND = {'<': 'order', '<=': 'order', '>': 'order', '>=': 'order', 'not<': 'order', 'not>': 'order', '!=': 'ne', 'equiv': 'congruence',
        'nequiv': 'congruence', 'mid': 'divides', 'nmid': 'divides', 'in': 'member', 'notin': 'member', 'implies': 'implication',
        'iff': 'implication', 'amb!=': 'ne'}
_ARROW = ('implies', 'iff')


def _norm(tok):
    t = re.sub(r'\s+', '', tok)
    if t in _NORM:
        return _NORM[t]
    if t.startswith('\\not'):
        base = _NORM.get(t[4:])
        return _NOT.get(base, 'other') if base else 'other'
    return _NORM.get(t, 'other')


# the six kinds a line is counted for (the coverage plan's census counts order, ne, in, implies; equiv and mid are added here)
_FOUND = re.compile(
    r'(?P<order>\\(?:le|leq|ge|geq|lt|gt|leqslant|geqslant)(?![A-Za-z])|[≤≥]|(?<![-<>=])<(?![-=<>])|(?<![-<>=])>(?![=<>])|<=|>=)'
    r'|(?P<ne>\\(?:ne|neq)(?![A-Za-z])|≠|!=)|(?P<member>\\(?:in|notin)(?![A-Za-z])|[∈∉])'
    r'|(?P<implication>\\(?:implies|Rightarrow|iff|Leftrightarrow|Longrightarrow)(?![A-Za-z])|[⇒⟹⇔⟺])'
    r'|(?P<congruence>\\equiv(?![A-Za-z])|≡)|(?P<divides>\\n?mid(?![A-Za-z])|[∣∤])')


def found(line):
    """[(kind, the relation as written, start, end)] for every relation of the six kinds the line writes."""
    return [(m.lastgroup, m.group(0), m.start(), m.end()) for m in _FOUND.finditer(line)]


# --------------------------------------------------------------------------------------------------------------------------------
# units of a line: the math spans, or in a line with none the runs of arithmetic around a relation

_MATH_SPAN = re.compile(r'\$\$(.+?)\$\$|(?<!\\)\$(.+?)(?<!\\)\$|\\\((.+?)\\\)|\\\[(.+?)\\\]')
_PLAIN_PIECE = re.compile(
    r'\\(?:sqrt|frac|dfrac|tfrac|pi|cdot|times|div|leqslant|geqslant|leq|geq|le|ge|lt|gt|neq|ne|notin|in|equiv|pmod|bmod|mod|nmid|mid'
    r'|implies|Rightarrow|iff|Leftrightarrow|left|right|infty|approx|not|[{},;! ])(?![A-Za-z])|\\mathbb\{[A-Z]\}'
    r'|(?<![A-Za-z])(?:sqrt|pi|mod|modulo)(?![A-Za-z])|[\d\s.,+\-−–*/^()\[\]{}|!%×÷·⋅√π<>=≤≥≠∈∉≡⇒⟹⇔⟺∣∤≈ℤℚℝℕℂ]')


def _units(line):
    """[(unit text, start in line, is a math span)]."""
    spans = [(m.start(g), m.group(g)) for m in _MATH_SPAN.finditer(line) for g in range(1, 5) if m.group(g) is not None]
    if spans:
        return [(t, s, True) for s, t in spans]
    if '$' in line or '\\(' in line or '\\[' in line:
        return []
    out, runs = [], []
    for m in _PLAIN_PIECE.finditer(line):
        if runs and runs[-1][1] == m.start():
            runs[-1][1] = m.end()
        else:
            runs.append([m.start(), m.end()])
    for lo, hi in runs:
        text = line[lo:hi]
        if not _FOUND.search(text):
            continue
        lead = len(text) - len(text.lstrip())
        text = text.strip()
        while text and text[-1] in ',.;:':
            text = text[:-1].rstrip()
        if text:
            out.append((text, lo + lead, False))
    return out


# --------------------------------------------------------------------------------------------------------------------------------
# scanning a unit: relations, separators and moduli at the top level

_MODMARK = re.compile(
    r'\\pmod\s*\{\s*(?P<a>[^{}]+?)\s*\}|\\pmod\s*(?P<b>\d+)'
    r'|\(\s*(?:\\(?:text|mathrm|operatorname|rm|textrm)\s*\{\s*mod\s*\}|\\bmod|\\mod|mod)\s*\{?\s*(?P<c>[^(){}]+?)\s*\}?\s*\)'
    r'|\\(?:text|mathrm|operatorname)\s*\{\s*\(?\s*mod\s*\}\s*\{?\s*(?P<d>\d+)\s*\}?\s*(?:\\text\s*\{\s*\)\s*\}|\))?'
    r'|\\(?:bmod|mod)\s*\{\s*(?P<e>[^{}]+?)\s*\}|\\(?:bmod|mod)\s*(?P<f>\d+)'
    r'|(?<![A-Za-z\\])(?:mod|modulo)\s+(?P<g>\d+)')
_TEXTCMD = re.compile(r'\\(?:text|textbf|textit|textrm|mathrm|mbox|operatorname|textnormal)\s*\{([^{}]*)\}')
_OPWORD = re.compile(r'(?i)\s*(?:lcm|gcd|rem|sgn|sign|max|min)?\s*')
_SKIPCMD = re.compile(r'\\(?:left|right|[bB]igg?[lr]?|displaystyle|textstyle|middle)(?![A-Za-z])')
_ESCOPEN = re.compile(r'\\\{|\\lbrace(?![A-Za-z])|\\langle(?![A-Za-z])')
_ESCCLOSE = re.compile(r'\\\}|\\rbrace(?![A-Za-z])|\\rangle(?![A-Za-z])')
_QUAD = re.compile(r'\\q?quad(?![A-Za-z])|\\text\s*\{\s*\}|\\(?:and|text\s*\{\s*and\s*\})(?![A-Za-z])')
_CMD = re.compile(r'\\(?:[A-Za-z]+|.)')


def _thousands(u, i):
    """The comma at u[i] separates thousands: a digit before it, three digits after it and no fourth."""
    return i > 0 and u[i - 1].isdigit() and re.match(r',\d{3}(?!\d)', u[i:]) is not None


def _scan(u, base):
    """(items, nested) for a unit u at `base` in the line; None when its brackets do not balance. items: ('rel', norm, s, e),
    ('sep', s, e, words), ('mod', s, e, modulus text); nested: the starts of relations inside a group (a subscript, a set, a bracket)."""
    items, nested, depth, i, n = [], [], 0, 0, len(u)
    while i < n:
        m = _MODMARK.match(u, i)
        if m:
            items.append(('mod', base + i, base + m.end(), next(g for g in m.groups() if g is not None)))
            i = m.end()
            continue
        m = _QUAD.match(u, i)
        if m:
            if depth == 0:
                items.append(('sep', base + i, base + m.end(), ''))
            i = m.end()
            continue
        m = _TEXTCMD.match(u, i)
        if m:
            if depth == 0 and not _OPWORD.fullmatch(m.group(1)):
                items.append(('sep', base + i, base + m.end(), m.group(1)))
            i = m.end()
            continue
        m = _SKIPCMD.match(u, i)
        if m:
            i = m.end()
            continue
        m = _ESCOPEN.match(u, i)
        if m:
            depth += 1
            i = m.end()
            continue
        m = _ESCCLOSE.match(u, i)
        if m:
            depth -= 1
            if depth < 0:
                return None
            i = m.end()
            continue
        m = _REL.match(u, i)
        if m:
            norm = _norm(m.group(0))
            if m.group(0) == '!=' and i > 0 and (u[i - 1].isdigit() or u[i - 1] in ')}'):
                norm = 'amb!='   # `5!=120`: a factorial before `=`, or `!=`
            if depth == 0:
                items.append(('rel', norm, base + i, base + m.end()))
            else:
                nested.append(base + i)
            i = m.end()
            continue
        m = _CMD.match(u, i)
        if m:
            i = m.end()
            continue
        c = u[i]
        if c in '([{':
            depth += 1
        elif c in ')]}':
            depth -= 1
            if depth < 0:
                return None
        elif depth == 0 and ((c == ',' and not _thousands(u, i)) or c in ';?'
                             or (c == ':' and not (i + 1 < n and u[i + 1] == '='))
                             or (c == '.' and (i + 1 == n or u[i + 1].isspace()))):
            items.append(('sep', base + i, base + i + 1, ''))
        i += 1
    if depth != 0:
        return None
    return items, nested


# --------------------------------------------------------------------------------------------------------------------------------
# values

class _Unsettled(Exception):
    pass


class _Val:
    """A side's value: [lo, hi], each a Fraction or an exactexpr.Value; exact when lo is hi."""
    __slots__ = ('lo', 'hi', 'exact', 'deg')

    def __init__(self, lo, hi=None, deg=False):
        self.lo, self.hi = lo, (lo if hi is None else hi)
        self.exact = hi is None
        self.deg = deg

    def integer(self):
        """The value as an int when it is one exactly, else None."""
        if not self.exact:
            return None
        q = _rat(self.lo)
        return q.numerator if q is not None and q.denominator == 1 else None


def _rat(x):
    if isinstance(x, Fraction):
        return x
    return x.rational()


def _as_value(x):
    return x if isinstance(x, exactexpr.Value) else exactexpr.Value.of(x)


def _sign_of_diff(a, b):
    """The sign of a - b, proven: exact for rationals and for equal values, by interval bounds otherwise; _Unsettled when the bounds
    touch 0 at every precision tried or a value is too large to hold."""
    qa, qb = _rat(a), _rat(b)
    if qa is not None and qb is not None:
        d = qa - qb
        return (d > 0) - (d < 0)
    try:
        d = _as_value(a) - _as_value(b)
    except exactexpr.NotExact:
        # a rational past the field's size limit against an irrational: compare the rational with the other's interval bounds
        for digits in DIGITS:
            try:
                alo, ahi = (qa, qa) if qa is not None else a.interval(digits)
                blo, bhi = (qb, qb) if qb is not None else b.interval(digits)
            except exactexpr.NotExact:
                break
            if alo > bhi:
                return 1
            if ahi < blo:
                return -1
        raise _Unsettled('too large to compare')
    q = d.rational()
    if q is not None:
        return (q > 0) - (q < 0)
    for digits in DIGITS:
        lo, hi = d.interval(digits)
        if lo > 0:
            return 1
        if hi < 0:
            return -1
    raise _Unsettled('the digits do not settle the sign')


_LONE_DEC = re.compile(r'([-−]?)\s*(\d+)\.(\d+)\s*(?:\.\.\.|…|\\[lc]?dots)?')
_FREE = re.compile(r'(?<![\\A-Za-z])[A-Za-z](?![A-Za-z])|\\(?:alpha|beta|gamma|delta|theta|lambda|mu|omega|phi|varphi|sigma|epsilon|'
                   r'varepsilon|zeta|eta|xi|rho|tau|psi|chi|kappa|nu|iota)(?![A-Za-z])')
_DEGMARK = re.compile(r'\\circ(?![A-Za-z])|°|\\degree(?![A-Za-z])|(?<![A-Za-z])degrees?(?![A-Za-z])')
_TRIG = re.compile(r'(?<![A-Za-z])(?:sin|cos|tan|cot|sec|csc|arcsin|arccos|arctan)(?![a-z])')
_INT_TOKEN = re.compile(r'\s+|\d+|\\times(?![A-Za-z])|\\cdot(?![A-Za-z])|\\left(?![A-Za-z])|\\right(?![A-Za-z])|[-−–+*×·⋅^(){}]')


def _clean(text):
    t = text.strip()
    t = re.sub(r'(?<=\d)(?:\{,\}|\\,)(?=\d{3}(?!\d))', '', t)
    t = re.sub(r'\\[,;:! ]|\\$', ' ', t).strip()
    while t and t[-1] in ',;:.':
        t = t[:-1].rstrip()   # a sentence's stop (`5934.`); a decimal's trailing dots are its cut, read the same
    return t


def _int_eval(text, mod=None):
    """The integer that a text of integers, +, -, x, ^ and brackets is, or None. With `mod`, the value mod m (powers by pow(b, e, m))."""
    toks, i = [], 0
    while i < len(text):
        m = _INT_TOKEN.match(text, i)
        if not m:
            return None
        t = m.group(0)
        i = m.end()
        if t.isspace() or t in (r'\left', r'\right'):
            continue
        if t.isdigit():
            toks.append(('n', int(t)))
        elif t in ('-', '−', '–'):
            toks.append(('-', None))
        elif t in ('*', '×', '·', '⋅', r'\times', r'\cdot'):
            toks.append(('*', None))
        else:
            toks.append((t, None))
    pos = [0]

    def peek():
        return toks[pos[0]][0] if pos[0] < len(toks) else None

    def take(k=None):
        t = toks[pos[0]]
        if k is not None and t[0] != k:
            raise ValueError
        pos[0] += 1
        return t

    def expr(m=mod):
        v = term(m)
        while peek() in ('+', '-'):
            op = take()[0]
            w = term(m)
            v = v + w if op == '+' else v - w
            v = v % m if m else v
        return v

    def term(m):
        v = unary(m)
        while peek() == '*' or peek() == '(':
            if take()[0] == '(':
                pos[0] -= 1
            w = unary(m)
            v = v * w
            v = v % m if m else v
            if not m and v.bit_length() > MOST_BITS:
                raise ValueError
        return v

    def unary(m):
        if peek() == '-':
            take()
            v = -unary(m)
            return v % m if m else v
        if peek() == '+':
            take()
            return unary(m)
        return power(m)

    def atom(m):
        k = peek()
        if k == 'n':
            v = take()[1]
            if peek() == 'n':
                raise ValueError   # `2 3`: two numbers side by side
            return v % m if m else v
        if k in ('(', '{'):
            close = ')' if k == '(' else '}'
            take()
            v = expr(m)
            take(close)
            return v
        raise ValueError

    def power(m):
        b = atom(m)
        if peek() == '^':
            take()
            if peek() == '{':
                take()
                e = expr(None)
                take('}')
            elif peek() == 'n':
                e = take()[1]
            elif peek() == '(':
                take()
                e = expr(None)
                take(')')
            else:
                raise ValueError
            if peek() == '^' or e < 0 or e > MOST_EXP:
                raise ValueError
            if m:
                return pow(b, e, m)
            if abs(b) > 1 and abs(b).bit_length() * e > MOST_BITS:
                raise ValueError
            return b ** e
        return b

    try:
        if not toks:
            return None
        v = expr()
        if pos[0] != len(toks):
            return None
        return v
    except (ValueError, IndexError, ZeroDivisionError):
        return None


def _value(text):
    """(_Val, None) for a closed side, or (None, the reason it is not read)."""
    t = _clean(text)
    if not t:
        return None, 'an empty side'
    deg = bool(_DEGMARK.search(t)) and not _TRIG.search(t)
    m = _LONE_DEC.fullmatch(t)
    if m:
        d = Fraction(f'{m.group(2)}.{m.group(3)}') * (-1 if m.group(1) else 1)
        u = Fraction(1, 10 ** len(m.group(3)))
        if d > 0:
            return _Val(d - u / 2, d + u, deg), None
        if d < 0:
            return _Val(d - u, d + u / 2, deg), None
        return _Val(-u, u, deg), None
    if re.search(r'\d\.\d', t) and '\\overline' not in t:
        return None, 'a decimal inside an expression (a cut or rounded operand has no single value)'
    if re.search(r'\.\.\.|…|\\[lc]?dots(?![A-Za-z])', t):
        return None, 'an ellipsis'
    if re.search(r'\\(?:pm|mp)(?![A-Za-z])|±|∓', t):
        return None, 'a plus-or-minus'
    if _MODMARK.search(t):
        return None, 'a side working modulo m'
    v = exactexpr.evaluate(t)
    if v is not None:
        return _Val(v, deg=deg), None
    big = _int_eval(t)
    if big is not None:
        return _Val(Fraction(big), deg=deg), None
    if re.search(r'[A-Za-z]', re.sub(r'\\(?:text|mathrm|operatorname)\s*\{[^{}]*\}|\\[A-Za-z]+', ' ', t)) or _FREE.search(t):
        return None, 'a symbol nothing binds'
    return None, 'not a closed number the evaluator reads'


# --------------------------------------------------------------------------------------------------------------------------------
# judging one link

def _order(rel, a, b):
    """'true' / 'false' / 'unknown' for a rel b; a, b _Val."""
    if a.deg != b.deg:
        return 'unknown', 'an angle in degrees beside a number that is no angle'
    try:
        if rel in ('=', '!='):
            if a.exact and b.exact:
                s = _sign_of_diff(a.lo, b.lo)
                return (('true' if s == 0 else 'false') if rel == '=' else ('false' if s == 0 else 'true')), 'exact'
            if _sign_of_diff(a.hi, b.lo) < 0 or _sign_of_diff(a.lo, b.hi) > 0:
                return ('false' if rel == '=' else 'true'), 'the readings of the decimal all differ'
            return 'unknown', 'a reading of the decimal makes them equal'
        if rel in ('>', '>=', 'not>'):
            a, b = b, a
            rel = {'>': '<', '>=': '<=', 'not>': 'not<'}[rel]
        dmax = _sign_of_diff(a.hi, b.lo)   # the largest a - b
        dmin = _sign_of_diff(a.lo, b.hi)   # the smallest
        if rel == '<':
            st = 'true' if dmax < 0 else ('false' if dmin >= 0 else 'unknown')
        elif rel == '<=':
            st = 'true' if dmax <= 0 else ('false' if dmin > 0 else 'unknown')
        else:   # not<: a >= b
            st = 'true' if dmin >= 0 else ('false' if dmax < 0 else 'unknown')
        why = 'exact' if a.exact and b.exact else ('every reading of the decimal' if st != 'unknown'
                                                     else 'the readings of the decimal disagree')
        return st, why
    except _Unsettled as e:
        return 'unknown', str(e)


def _negate(st):
    return {'true': 'false', 'false': 'true'}.get(st, st)


def _divides(rel, a, b):
    x, y = a.integer(), b.integer()
    if x is None or y is None:
        return 'unknown', 'divisibility of a number that is not an integer'
    st = 'true' if (y == 0 if x == 0 else y % x == 0) else 'false'
    return (st if rel == 'mid' else _negate(st)), 'exact'


_SETWORD = re.compile(r'\\mathbb\s*\{?\s*([ZQRNC])\s*\}?|([ℤℚℝℕℂ])')


def _set_of(text):
    """('kind', data) for a set written with numbers, or (None, reason)."""
    t = _clean(text)
    t = re.sub(r'\\(?:left|right|[bB]igg?[lr]?)(?![A-Za-z])', '', t).strip()
    m = _SETWORD.match(t)
    if m:
        letter = m.group(1) or {'ℤ': 'Z', 'ℚ': 'Q', 'ℝ': 'R', 'ℕ': 'N', 'ℂ': 'C'}[m.group(2)]
        rest = re.sub(r'\s+', '', t[m.end():])
        if rest == '':
            return 'field', letter
        if letter in 'ZN' and rest in ('^+', '^{+}', '_{>0}', '_{+}', '^{>0}', '_+'):
            return 'field', 'Z+'
        return None, 'a set named with a decoration not read'
    if re.fullmatch(r'\\(?:emptyset|varnothing)|∅|\\\{\s*\\\}|\{\s*\}', t):
        return 'roster', []
    m = re.fullmatch(r'(?:\\\{|\\lbrace|\{)(.*)(?:\\\}|\\rbrace|\})', t, re.S)
    if m:
        body = m.group(1)
        if re.search(r'\\[lc]?dots|\.\.\.|…|[|:]|\\mid', body):
            return None, 'a set that is no roster of numbers'
        parts, depth, cur = [], 0, ''
        for i, c in enumerate(body):
            if c in '([{':
                depth += 1
            elif c in ')]}':
                depth -= 1
            if c == ',' and depth == 0:
                if _thousands(body, i):
                    return None, 'a comma that may separate thousands in a roster'
                parts.append(cur)
                cur = ''
            else:
                cur += c
        parts.append(cur)
        vals = []
        for p in parts:
            v, why = _value(p)
            vals.append(v)
        return 'roster', vals
    m = re.fullmatch(r'([(\[])(.*),(.*)([)\]])', t, re.S)
    if m and m.group(2).count(',') == 0 and m.group(3).count(',') == 0:
        ends = []
        for s in (m.group(2), m.group(3)):
            s2 = re.sub(r'\s+', '', s)
            if s2 in (r'\infty', r'+\infty', '∞', '+∞'):
                ends.append('+inf')
            elif s2 in (r'-\infty', '-∞', r'−\infty'):
                ends.append('-inf')
            else:
                v, why = _value(s)
                if v is None:
                    return None, 'an end of the interval: ' + why
                ends.append(v)
        return 'interval', (m.group(1) == '[', ends[0], ends[1], m.group(4) == ']')
    return None, 'not a set written with numbers'


def _member(rel, a, text):
    kind, data = _set_of(text)
    if kind is None:
        return 'unknown', data, False
    if kind == 'field':
        if data in ('R', 'C'):
            st = 'true'   # every closed value read here is real
        elif not a.exact:
            if data in ('Z', 'N', 'Z+'):
                lo, hi = a.lo, a.hi   # Fractions: a lone decimal's readings
                st = 'false' if hi.numerator // hi.denominator < -(-lo.numerator // lo.denominator) else 'unknown'
            else:
                st = 'unknown'
        else:
            q = _rat(a.lo)
            if data == 'Q':
                st = 'true' if q is not None else 'false'
            elif q is None or q.denominator != 1:
                st = 'false'
            elif data == 'Z':
                st = 'true'
            elif data == 'Z+':
                st = 'true' if q > 0 else 'false'
            else:   # N
                st = 'true' if q > 0 else ('false' if q < 0 else 'unknown')
        why = 'exact' if st != 'unknown' else ('whether 0 is in N is a convention' if data == 'N' else 'a decimal\'s readings')
        return (st if rel == 'in' else _negate(st)), why, True
    if kind == 'roster':
        any_unknown = False
        for v in data:
            if v is None:
                any_unknown = True
                continue
            st, _ = _order('=', a, v)
            if st == 'true':
                return ('true' if rel == 'in' else 'false'), 'an element equals it', True
            if st != 'false':
                any_unknown = True
        if any_unknown:
            return 'unknown', 'an element of the roster is not read or not decided', False
        return ('false' if rel == 'in' else 'true'), 'no element equals it', True
    closed_lo, lo, hi, closed_hi = data
    parts = []
    if lo != '-inf':
        if lo == '+inf':
            return 'unknown', 'an interval opened at +infinity', False
        parts.append(_order('<=' if closed_lo else '<', lo, a)[0])
    if hi != '+inf':
        if hi == '-inf':
            return 'unknown', 'an interval closed at -infinity', False
        parts.append(_order('<=' if closed_hi else '<', a, hi)[0])
    st = 'false' if 'false' in parts else ('true' if all(p == 'true' for p in parts) else 'unknown')
    return (st if rel == 'in' else _negate(st)), 'by its ends', True


def _int_side(text, m):
    """The integer a side is (mod m when m is given), or None."""
    t = _clean(text)
    if re.search(r'\d\.\d', t):
        return None
    v = _int_eval(t, m)
    if v is not None:
        return v
    x = exactexpr.evaluate(t)
    if x is None:
        return None
    q = x.rational()
    if q is None or q.denominator != 1:
        return None
    return q.numerator % m if m else q.numerator


# --------------------------------------------------------------------------------------------------------------------------------
# asserted or not

_OPENERS = set('''so thus therefore hence then now and also since because as clearly clear indeed obviously note notice that we have
has get got see know this which gives give giving yields means ie here yes ok okay good great correct right true first second third
finally next step again similarly likewise it follows recall remember both all of course in particular fact still already holds hold
sure but then'''.split())
_HYP = re.compile(r"(?i)\b(?:if|iff|suppose|supposing|assume|assuming|assumed|let|lets|maybe|perhaps|possibly|probably|might|could|"
                  r"would|should|must|try|trying|tried|guess|whether|unless|until|while|when|whenever|where|wherever|for|need|needs|"
                  r"needed|want|wants|require|requires|required|requirement|conditions?|constraints?|such|given|case|consider|"
                  r"considering|check|checking|verify|verifying|test|testing|compare|comparing|not|no|nor|or|either|neither|never|"
                  r"cannot|can't|isn't|doesn't|don't|wasn't|wait|hmm+|actually|wrong|incorrect|false|expect|expected|say|what|how|why|"
                  r"is|are|does|do|can)\b")
_AFTER_COND = re.compile(r"(?i)\b(?:if|iff|when|whenever|for|unless|provided|providing|only|while|until|assuming|assume|suppose|"
                         r"given|where|wherever|need|needs|needed|required|requires|must|should|would|could|might|may|maybe|perhaps|"
                         r"check|checking|whether)\b")
_AFTER_STOP = re.compile(r"(?i)\b(?:so|thus|hence|therefore|which|then|and|since|because|giving|gives|meaning|means)\b")
_AFTER_REJECT = re.compile(r"(?i)\b(?:no|nope|wrong|incorrect|false|fails?|failed|impossible|contradiction|contradicts|mistake|error|"
                           r"oops|typo|wait|isn't|doesn't|isnt|doesnt|cannot|can't|hmm+|or|either|vs|versus|not (?:true|correct|right|"
                           r"possible|the case|hold|valid)|does not hold|doesn't hold)\b")
_NEXT_REJECT = re.compile(r"(?i)^[\s*\-•>]*(?:no\b|nope\b|wait\b|wrong\b|oops\b|hmm+\b|actually\b|incorrect\b|false\b|mistake\b|"
                          r"error\b|hold on\b|not\b|that'?s (?:wrong|not|incorrect|false)\b|this is (?:wrong|not|incorrect|false)\b)")
_BOUNDARY = re.compile(r'[.!?](?=\s|$)')


def _mask(line):
    """The line with every math span's content replaced by '§', except the words of its `\\text{...}` and any `?`."""
    chars = list(line)
    for m in _MATH_SPAN.finditer(line):
        s, e = m.span()
        keep = set()
        for t in _TEXTCMD.finditer(line, s, e):
            keep.update(range(t.start(1), t.end(1)))
        for k in range(s, e):
            if k not in keep and chars[k] != '?':
                chars[k] = '§'
    return ''.join(chars)


def _sentence(mask, start, end):
    """(sentence start, sentence end, the char that ends it or '') around [start, end) in the masked line."""
    s = 0
    for m in _BOUNDARY.finditer(mask, 0, start):
        if not (m.group(0) == '!' and m.start() > 0 and (mask[m.start() - 1].isdigit() or mask[m.start() - 1] == ')')):
            s = m.end()
    m = _BOUNDARY.search(mask, end)
    while m and m.group(0) == '!' and (mask[m.start() - 1].isdigit() or mask[m.start() - 1] == ')'):
        m = _BOUNDARY.search(mask, m.end())
    if m:
        return s, m.start(), m.group(0)
    return s, len(mask), ''


def _words(text):
    return [w for w in re.findall(r"[A-Za-z]+(?:'[a-z]+)?", text) if len(w) > 1 or w in ('I',)]


def _not_asserted(line, mask, start, end, after):
    """None when the line states the relation at [start, end) as a claim, else the reason it does not."""
    s, e, stop = _sentence(mask, start, end)
    if stop == '?' or '?' in mask[s:e]:
        return 'asked (`?` in its sentence)'
    before = mask[s:start]
    m = _HYP.search(before)
    if m:
        return f'under a hypothesis, a condition, a question or a doubt (`{m.group(0)}` before it)'
    for w in _words(before):
        if w.lower().replace("'", '') not in _OPENERS and w.lower() not in _OPENERS:
            return f'not stated as a claim (`{w}` before it)'
    tail = mask[end:e]
    stop_at = _AFTER_STOP.search(tail)
    m = _AFTER_COND.search(tail[:stop_at.start()] if stop_at else tail)
    if m:
        return f'a condition after it (`{m.group(0)}`)'
    m = _AFTER_REJECT.search(tail)
    if m:
        return f'rejected or doubted after it (`{m.group(0)}`)'
    nxt = mask[e + 1:] if e < len(mask) else ''
    if not nxt.strip():
        nxt = after or ''
    if _NEXT_REJECT.match(nxt):
        return 'the next sentence rejects or doubts it'
    return None


# --------------------------------------------------------------------------------------------------------------------------------
# a line

_BLOCK_BEFORE = re.compile(r'(?i)(?:(?<![A-Za-z])(?:of|for|in|at|to|by|from|with|than|on|about|into|per|over|under|between|sqrt|log|'
                           r'ln|sin|cos|tan|exp|gcd|lcm|max|min|floor|ceil|mod|digits?|sum|times|plus|minus|[A-Za-z])\s*'
                           r'|[A-Za-z0-9_^\}\]\)\'])$')
_BLOCK_AFTER = re.compile(r'(?i)^(?:[A-Za-z0-9_^%!\(\[{\']|\.\d)|^\s*(?:thousands?|millions?|billions?|percent|%|\^)')


def _verdict(status, kind, rel, arith, read, asserted, reason, unit, span, left, right, step_back=None, candidates=()):
    return Verdict(status, kind, rel, arith, read, asserted, reason, unit, span, left, right, step_back, tuple(candidates))


def _parts(items, unit_lo, unit_hi):
    """The clauses of a unit as lists of parts; a part is (sides [Side-ish (s, e)], rels [(norm, s, e)], moduli [(s, e, text)])."""
    clauses, cur, lo = [], [], unit_lo
    for it in items + [('sep', unit_hi, unit_hi, '')]:
        if it[0] == 'sep':
            if any(x[0] == 'rel' for x in cur):
                clauses.append((lo, it[1], cur))
            cur, lo = [], it[2]
        else:
            cur.append(it)
    out = []
    for lo, hi, its in clauses:
        parts, seg, seg_lo = [], [], lo
        for it in its + [('rel', 'implies', hi, hi)]:
            if it[0] == 'rel' and (it[1] in _ARROW or it[2] == hi):
                parts.append((seg_lo, it[2], seg, it if it[2] != hi else None))
                seg, seg_lo = [], it[3]
            else:
                seg.append(it)
        out.append((lo, hi, parts))
    return out


def check_line(line, after='', context=''):
    """One Verdict per relation of the six kinds (`found`) that the line writes. `after`: the next line, read only for a rejection that
    opens it. `context`: the text before the line, read only for the modulus of a congruence that names none on the line (the `\\equiv`
    reader's rule, `relation_put`: the one modulus named in the last lines, the last three named agreeing)."""
    hits = found(line)
    if not hits:
        return []
    m = re.match(r'\s*(?:[-*•]|\d+[.)])\s+', line)
    if m:
        line = ' ' * m.end() + line[m.end():]
    mask = _mask(line)
    links = {}       # relation start -> Verdict
    nested = set()
    for unit, base, spanned in _units(line):
        scanned = _scan(unit, base)
        if scanned is None:
            continue
        items, inner = scanned
        nested.update(inner)
        for c_lo, c_hi, parts in _parts(items, base, base + len(unit)):
            _judge_clause(line, mask, after, context, unit, base, spanned, c_lo, c_hi, parts, links)
    out = []
    for kind, tok, s, e in hits:
        v = links.get(s)
        if v is None:
            nm = re.search(r'\\not\s*$', line[:s])
            v = links.get(nm.start()) if nm else None
        if v is not None:
            out.append(v)
            continue
        why = ('inside a group (a subscript, a set, a bracket or a fraction)' if s in nested
               else 'in words or outside any math the line delimits')
        out.append(_verdict('unknown', kind, _norm(tok), 'unknown', False, 'not read', why, '', (s, e), None, None))
    return out


def _judge_clause(line, mask, after, context, unit, base, spanned, c_lo, c_hi, parts, links):
    unit_end = base + len(unit)
    part_info = []   # per part: (sides [Side], rels [(norm, s, e)], modulus text or None, working-mod reason)
    for p_lo, p_hi, seg, arrow in parts:
        rels = [x for x in seg if x[0] == 'rel']
        mods = [x for x in seg if x[0] == 'mod']
        bounds, sides = p_lo, []
        for r in rels:
            sides.append((bounds, r[2]))
            bounds = r[3]
        sides.append((bounds, p_hi))
        modulus, working = None, None
        if mods:
            last = mods[-1]
            if len(mods) == 1 and rels and last[1] >= rels[-1][3] and any(r[1] in ('equiv', 'nequiv') for r in rels) \
                    and not line[last[2]:sides[-1][1]].strip():
                modulus = last[3]
                sides[-1] = (sides[-1][0], last[1])
            else:
                working = 'a part that works modulo m'
        if modulus is None and any(r[1] in ('equiv', 'nequiv') for r in rels) and arrow is None and p_hi == unit_end:
            # the modulus written right after the math, on the line: `$2^{10} \equiv 4$ (mod 5)`
            mm = re.match(r'(?:\$\$|\$|\\\)|\\\])?\s*(?:' + _MODMARK.pattern + ')', line[unit_end:])
            if mm:
                modulus = next(g for g in mm.groups() if g is not None)
        if modulus is None and any(r[1] in ('equiv', 'nequiv') for r in rels) and not working:
            # no modulus on the line: the one the last lines name (relation_put's rule), when they name exactly one
            from tools.igc.relation_put import _modulus
            got = _modulus((context + '\n' if context else '') + line)
            if got is not None:
                modulus = str(got)
        sides = [Side(line[s:e].strip(), s + len(line[s:e]) - len(line[s:e].lstrip()), e - (len(line[s:e]) - len(line[s:e].rstrip())))
                 for s, e in sides]
        part_info.append((sides, [(r[1], r[2], r[3]) for r in rels], modulus, working, arrow))

    # glue of a plain run to the words around it
    glued_first = glued_last = None
    if not spanned:
        if _BLOCK_BEFORE.search(line[:base]) and c_lo == base:
            glued_first = 'the left side is glued to what comes before (part of something larger)'
        if _BLOCK_AFTER.match(line[unit_end:]) and c_hi == unit_end:
            glued_last = 'the right side is glued to what comes after (part of something larger)'

    part_truth = []
    for pi, (sides, rels, modulus, working, arrow) in enumerate(part_info):
        vals = {}

        def val(k):
            if k not in vals:
                sd = sides[k]
                if pi == 0 and k == 0 and glued_first:
                    vals[k] = (None, glued_first)
                elif pi == len(part_info) - 1 and k == len(sides) - 1 and glued_last:
                    vals[k] = (None, glued_last)
                elif re.match(r'\s*(?:[+*/^×÷·⋅]|\\times|\\cdot|\\div)', sd.text):
                    vals[k] = (None, 'a side that opens with an operator (a continuation)')
                else:
                    vals[k] = _value(sd.text)
            return vals[k]

        link_states, link_verdicts = [], []
        n_eq = sum(1 for r in rels if r[0] == '=')
        for k, (rel, rs, re_) in enumerate(rels):
            left, right = sides[k], sides[k + 1]
            span = (left.start, right.end)
            kind = KIND.get(rel)
            read, arith, why = False, 'unknown', ''
            if working:
                why = working
            elif rel == 'other':
                why = 'a relation not read here'
            elif rel == 'amb!=':
                why = 'a `!` after a number: a factorial before `=`, or `!=`'
            elif rel in ('in', 'notin'):
                a, wa = val(k)
                if a is None:
                    why = 'the element: ' + wa
                else:
                    arith, why, read = _member(rel, a, right.text)
            elif rel in ('equiv', 'nequiv'):
                if modulus is None:
                    why = 'no modulus written on the line'
                else:
                    mv = _int_side(modulus, None)
                    if mv is None or mv < 1:
                        why = 'the modulus is no positive integer'
                    else:
                        x, y = _int_side(left.text, mv), _int_side(right.text, mv)
                        if x is None or y is None:
                            why = 'a side that is no closed integer'
                        else:
                            read = True
                            arith = 'true' if (x - y) % mv == 0 else 'false'
                            if rel == 'nequiv':
                                arith = _negate(arith)
                            why = f'mod {mv}'
            else:
                a, wa = val(k)
                b, wb = val(k + 1)
                if a is None or b is None:
                    why = ('the left side: ' + wa) if a is None else ('the right side: ' + wb)
                else:
                    read = True
                    if rel in ('mid', 'nmid'):
                        arith, why = _divides(rel, a, b)
                    elif rel == '=':
                        arith, why = _order('=', a, b)
                        if arith == 'false' and not (n_eq == 1 and a.exact and b.exact and
                                                     _plain_integer_arith(left.text) and _plain_integer_arith(right.text)):
                            arith, why = 'unknown', 'an `=` the `=` reader judges (it has readings this module does not take)'
                    else:
                        arith, why = _order(rel, a, b)
            link_states.append(arith)
            link_verdicts.append((k, rel, rs, re_, left, right, span, kind, read, arith, why))
        truth = 'false' if 'false' in link_states else ('true' if link_states and all(x == 'true' for x in link_states) else 'unknown')
        closed = bool(rels) and all(x[8] for x in link_verdicts)
        part_truth.append((truth, closed, link_verdicts, modulus))

    # implications between parts
    imp_verdicts = []
    for pi in range(len(part_info) - 1):
        arrow = part_info[pi][4]
        lt, lc, _, _ = part_truth[pi]
        rt, rc, _, _ = part_truth[pi + 1]
        rel = arrow[1]
        read = lc and rc
        if not read:
            arith, why = 'unknown', 'a side of the arrow is no closed relation'
        elif rel == 'implies':
            arith = 'false' if (lt == 'true' and rt == 'false') else ('true' if (lt == 'false' or rt == 'true') else 'unknown')
            why = f'premise {lt}, consequence {rt}'
        else:
            arith = 'unknown' if 'unknown' in (lt, rt) else ('true' if lt == rt else 'false')
            why = f'left {lt}, right {rt}'
        lsides, rsides = part_info[pi][0], part_info[pi + 1][0]
        left = Side(line[lsides[0].start:lsides[-1].end], lsides[0].start, lsides[-1].end)
        right = Side(line[rsides[0].start:rsides[-1].end], rsides[0].start, rsides[-1].end)
        imp_verdicts.append((pi, rel, arrow[2], arrow[3], left, right, read, arith, why))

    first_start = part_info[0][0][0].start if part_info and part_info[0][0] else c_lo
    for pi, rel, rs, re_, left, right, read, arith, why in imp_verdicts:
        span = (left.start, right.end)
        na = _not_asserted(line, mask, first_start, right.end, after)
        if pi > 0 and na is None:
            na = 'the consequence of another implication'
        status = arith if na is None else 'unknown'
        reason = why
        links[rs] = _verdict(status, 'implication', rel, arith, read, na, reason, unit, span, left, right)

    for pi, (truth, closed, lvs, modulus) in enumerate(part_truth):
        for k, rel, rs, re_, left, right, span, kind, read, arith, why in lvs:
            if rel == '=' or kind is None:
                continue
            if pi < len(part_truth) - 1:
                na = 'the premise of an implication'
            elif pi > 0:
                prem = part_truth[pi - 1][0]
                imp = links.get(part_info[pi - 1][4][2])
                if prem != 'true':
                    na = 'the consequence of an implication whose premise is not known true'
                elif imp is not None and imp.asserted is not None:
                    na = 'the consequence of an implication that is not asserted: ' + imp.asserted
                else:
                    na = None
            else:
                na = _not_asserted(line, mask, part_info[pi][0][0].start, right.end, after)
            status = arith if na is None else 'unknown'
            reason = why
            step, cands = None, ()
            if status == 'false' and rel == 'equiv' and modulus is not None and len(lvs) == 1:
                step, cands = _residue_step(line, left, right, modulus)
                if step is not None:
                    reason += f'; the residue is fixed: {step.num.text} -> {step.text}'
                elif cands:
                    reason += '; ambiguous: either side may be the wrong residue'
            links[rs] = _verdict(status, kind, rel, arith, read, na, reason, unit, span, left, right, step, cands)


def _plain_integer_arith(text):
    t = _clean(text)
    return _int_eval(t) is not None


def _lone_residue(side, m):
    t = _clean(side.text)
    if re.fullmatch(r'\d+', t):
        v = int(t)
        if 0 <= v < m:
            at = side.start + side.text.find(t)
            return Num('residue', v, at, at + len(t), t)
    return None


def _residue_step(line, left, right, modulus):
    m = _int_side(modulus, None)
    r = _lone_residue(right, m)
    if r is None:
        return None, ()
    lres = _int_side(left.text, m)
    if lres is None:
        return None, ()
    lnum = _lone_residue(left, m)
    if lnum is not None:
        return None, (StepBack(lnum, r.value, str(r.value), 'residue'), StepBack(r, lnum.value, str(lnum.value), 'residue'))
    return StepBack(r, lres % m, str(lres % m), 'residue'), ()


def changes_conclusion(v):
    """True exactly where a false asserted relation has a step back: a congruence's written residue, which what follows uses as written.
    False for every other verdict: no other relation here fixes one number, and what follows from a wrong order is the model's own."""
    return v.status == 'false' and v.step_back is not None


def acts(line, after='', context=''):
    """The false verdicts of `line` with a step back."""
    return [v for v in check_line(line, after, context) if v.status == 'false' and v.step_back is not None]
