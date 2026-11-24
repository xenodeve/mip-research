"""symbolic_check.py: MIP's reader for algebra with free symbols. It reads finished lines of thinking and gives single-valued verdicts; it
puts nothing into the stream and writes no form (a symbolic expression has many true forms: putting one was measured and not built).

Three checks (docs/plans/2026-11-25-math-master-plan.md, D1 / D3, T8):

1. identity    `A = B` (or a link of a chain) with free symbols on both sides, read as a rewrite: is A - B identically zero?
2. value       a claim that becomes closed once the model's own bindings are put in: `f(3) = 10` after `f(x) = x^2 + 1`, `2x + 1 = 7`
               while x = 3 is bound. The value software computes is set against the value the model wrote.
3. solution    `x = v` (or `x = v_1` or `x = v_2`, `x \\in \\{...\\}`, `x = (-b \\pm \\sqrt{d})/(2a)`) concluded from an equation in x alone
               that the model wrote: v is put back into the equation.

The call surface (a line-end hook feeds one finished line at a time):

    r = SymbolicReader()
    for line in thinking.split('\\n'):
        for f in r.feed(line):          # Finding(kind, verdict, ...)
            ...
    read_text(text) -> [(line_index, Finding)]     the same over a whole text

A Finding has: kind ('identity' | 'value' | 'solution'), verdict ('true' | 'false' | 'unknown'), left / right (the texts of the two
sides), span (start, end) of the wrong part in the logical line when false, line (the logical line read), right_value (canonical text
when the right value is unique, else None), solutions (the real solution set, for a solution claim, when it is known), asserted,
reading ('one' when every reading of the notation gives the verdict; 'conventional' when only the standard reading was evaluated, which
can only happen for a 'true'), reason. A line that only registers something (an equation, a definition, a binding) gives no Finding;
`r.table()` shows what is bound.

The class of expressions (everything else is refused, and a refused side gives no verdict):
    rational numbers (integers, terminating decimals, \\frac), single letters and subscripted letters as symbols (x, a_1, b_{n}),
    Greek letters as symbols, \\pi (treated as transcendental), + - * / \\cdot \\times, implicit products (2x, 3(x+1), xy, (x+1)(x-1)),
    integer powers of anything (x^{-2}, (x+1)^3), and fractional powers / \\sqrt / \\sqrt[n] of a positive rational number only.
    So: polynomials and rational functions in any number of symbols, with coefficients in Q extended by real radicals of rationals and pi.
    For this class the backend's canonical form is complete (symbolic._is_free), so "not identically zero" is exact.
Refused: roots or fractional powers of anything with a symbol, functions (\\sin, \\log, |x|, \\lfloor, n!, \\binom, f'), sums and
    products with limits, \\text inside a side, i and e (two readings: a symbol, or the imaginary unit / Euler's number), `a/bc` and
    `a/b/c` and `a/b*c` (two readings), `x^23` without braces (x^{23} or x^2 * 3), `2 x 3` (a product sign or a symbol), a number right
    after a factor (`x2`, `(x+1)2`), `1,000` (a thousands separator or a list), and anything past the work budget.

How a line is told apart (from the notation and the statement, never from a set's rows):
    - an equation (a condition on the unknowns: `2x + 3 = 11`, `x^2 - 1 = x + 1`) is not an identity and is never "false";
    - a definition `f(x) = body` defines f only when f is new (no stated relation was about it), the line does not ask for a condition
      (`such that`, `satisfies`, `find`, `solve`, ...; the sentence may start on the line before) and no qualifier follows (`for n = 2,
      ..., 7`); a restated body is "true", another body ends the definition (or replaces it after `let` / `define`);
    - a binding (`x = 3`, `a = 2, b = -5`) is registered; after `if`, `when`, `at`, `for`, `with`, `setting`, `check`, ... it is a
      hypothesis that holds to the end of its sentence, and the letter's earlier value is forgotten;
    - a rewrite (a claim of identity) is a link whose sides both hold a symbol and that the notation marks as a rewrite: a line that opens
      with `=` (it continues the last side of the line before; align rows `&= ...`), the second and later links of a chain whose sides all
      hold a letter and none is a lone letter (`A = B = C`: the first link may be the condition the rest rewrites), the links after a
      definition whose body has no letter but its variable (`f(x) = (x+1)^2 = x^2 + 2x + 1`), or `\\equiv` with no modulus.
      A link that holds is "true" whatever it was meant as; a link that does not hold is "false" only when it is a rewrite, else unknown.
    - a rewrite that is not an identity can still be true under the relations stated before it (`a^2 + b^2 = a^2 + (2a + 30)^2` once
      `b = 2a + 30` was stated, `x(x^2) = x(x + 1)` when x^2 = x + 1). So every letter a stated relation was about (an equation, a binding,
      an inequality, a condition in the question passed as `context`) is constrained, and "false" needs a difference A - B that holds no
      constrained letter: a nonzero number, or a polynomial in letters nothing constrains.
    - asserted: a "false" needs a line that states the relation: no `?`, no word that rejects it (not, wrong, no, false, ...), and no word
      that only tries it (if, maybe, suppose, try, check, ...), except that a claim after a hypothesis binding in the same sentence is
      stated under that hypothesis.
    - a value claim through a binding made on an earlier line never gives "false" (reason 'reused symbol'): the letter may be reused for
      a new equation, or the line may examine a formula. Function values and same-sentence hypotheses do.
    - a solution claim `x = v` needs a conclusion (so, thus, hence, gives, \\implies, ... before it) and an equation in x alone, not yet
      answered by a claim, stated at most EQUATION_WINDOW text lines before on a line that does not only try it; or the line is nothing
      but `x = v` and the line right before ended with the equation (one step of a derivation).

The work budget counts work done (term products and sums, the terms a denominator clears into), never wall time: BUDGET units per line.

Standard library and the MathBackend only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Dict, List, Optional, Tuple

from tools.igc.mathbackend import BadInput, NotCovered
from tools.igc.mathbackend import symbolic as S

BUDGET = 200_000            # work units per logical line (term products, term sums, terms a cleared denominator expands into)
MAX_NUMBER_DIGITS = 40      # digits of one number written
MAX_CONST_BITS = 20_000     # bits of a rational power of a number
MAX_SOLVE_DEGREE = 40       # degree of the numerator an equation's solution set is computed for
EQUATION_WINDOW = 3         # text lines back a concluded `x = v` looks for its equation


class _Refuse(Exception):
    """This side or statement is outside the class (the reason is the message)."""


class _Budget(Exception):
    """The work budget of the line is spent."""


@dataclass
class Finding:
    kind: str                       # identity | value | solution
    verdict: str                    # true | false | unknown
    left: str
    right: str
    line: str = ''
    span: Optional[Tuple[int, int]] = None
    right_value: Optional[str] = None
    solutions: Optional[List[str]] = None
    asserted: bool = True
    reading: str = 'one'
    reason: str = ''


# ----------------------------------------------------------------------------------------------------------------------------- tokens

@dataclass
class _Tok:
    kind: str           # num sym run pi op rel conn pm frac sqrt brk bad word lset rset
    val: object
    start: int
    end: int
    space: bool = False         # whitespace right before it
    dec: bool = False           # a number written with a decimal point


_GREEK = {'alpha', 'beta', 'gamma', 'delta', 'theta', 'lambda', 'mu', 'nu', 'phi', 'varphi', 'psi', 'omega', 'sigma', 'tau', 'rho',
          'epsilon', 'varepsilon', 'eta', 'kappa', 'xi', 'zeta', 'chi', 'vartheta', 'Gamma', 'Delta', 'Theta', 'Lambda', 'Phi', 'Psi',
          'Omega', 'Sigma'}
_SKIP_CMDS = {'left', 'right', 'big', 'Big', 'bigg', 'Bigg', 'bigl', 'bigr', 'Bigl', 'Bigr', 'biggl', 'biggr', 'displaystyle',
              'textstyle', 'limits', 'nolimits', 'middle'}
_MUL_CMDS = {'cdot', 'times', 'ast'}
_REL_CMDS = {'ne': '≠', 'neq': '≠', 'le': '≤', 'leq': '≤', 'leqslant': '≤', 'ge': '≥', 'geq': '≥', 'geqslant': '≥', 'lt': '<', 'gt': '>',
             'approx': '≈', 'sim': '≈', 'simeq': '≈', 'cong': '≈', 'equiv': '≡', 'in': '∈', 'notin': '∉', 'subset': '⊂',
             'propto': '∝', 'mid': '|', 'nmid': '∤'}
_CONN_CMDS = {'implies', 'Rightarrow', 'Longrightarrow', 'iff', 'Leftrightarrow', 'Longleftrightarrow', 'to', 'rightarrow',
              'longrightarrow', 'therefore', 'because', 'Leftarrow', 'impliedby', 'mapsto'}
_TEXT_CMDS = {'text', 'textbf', 'textit', 'textrm', 'mbox', 'mathrm', 'texttt', 'textnormal', 'emph'}
_BREAK_CMDS = {'quad', 'qquad'}
_FUNC_WORDS = {'sin', 'cos', 'tan', 'cot', 'sec', 'csc', 'arcsin', 'arccos', 'arctan', 'sinh', 'cosh', 'tanh', 'log', 'ln', 'lg', 'exp',
               'max', 'min', 'gcd', 'lcm', 'det', 'deg', 'lim', 'sum', 'prod', 'int', 'mod', 'bmod', 'pmod', 'binom', 'dbinom', 'tbinom',
               'choose', 'sqrt', 'abs', 'floor', 'ceil', 'arg', 'Re', 'Im', 'sgn', 'phi', 'pi'}
# two-letter runs that are English words, units or ordinals, never a product of two symbols
_TWO_LETTER_WORDS = {'is', 'of', 'or', 'if', 'to', 'be', 'in', 'at', 'an', 'on', 'as', 'by', 'it', 'we', 'so', 'no', 'do', 'up', 'us',
                     'my', 'me', 'he', 'go', 'am', 'pm', 'st', 'nd', 'rd', 'th', 'km', 'cm', 'mm', 'kg', 'mg', 'ml', 'ft', 'lb', 'oz',
                     'mi', 'hr', 'yd', 'ok', 'vs', 'eg', 'ie', 'Is', 'Of', 'Or', 'If', 'To', 'So', 'In', 'At', 'An', 'On', 'As', 'By',
                     'It', 'We', 'No', 'Do'}
_SHORT_WORDS = {'and', 'the', 'for', 'are', 'not', 'but', 'all', 'any', 'one', 'two', 'six', 'ten', 'new', 'old', 'let', 'set', 'get',
                'has', 'had', 'was', 'can', 'its', 'our', 'out', 'use', 'via', 'per', 'yes', 'too', 'now', 'way', 'how', 'why', 'who',
                'see', 'say', 'put', 'add', 'sub', 'mul', 'div', 'neg', 'pos', 'odd', 'max', 'min', 'avg', 'sum', 'log', 'exp', 'mod',
                'then', 'when', 'with', 'from', 'that', 'this', 'than', 'thus', 'each', 'some', 'area', 'side', 'base', 'term',
                'step', 'case', 'true', 'else', 'only', 'also', 'both', 'into', 'over', 'unit', 'cost', 'rate', 'time', 'mean',
                'even', 'four', 'five', 'nine', 'zero', 'half', 'down', 'have', 'here', 'just', 'like', 'more', 'most', 'must',
                'next', 'once', 'same', 'such', 'take', 'they', 'very', 'what', 'will', 'your', 'gcd', 'lcm', 'deg', 'det', 'dim',
                'ker', 'tan', 'cot', 'sec', 'csc', 'sin', 'cos', 'lim', 'inf', 'sup', 'arg'}
_UNI = {'×': ('op', '*'), '·': ('op', '*'), '⋅': ('op', '*'), '∙': ('op', '*'), '÷': ('op', '/'), '−': ('op', '-'), '–': ('op', '-'),
        '≤': ('rel', '≤'), '≥': ('rel', '≥'), '≠': ('rel', '≠'), '≈': ('rel', '≈'), '≡': ('rel', '≡'), '∈': ('rel', '∈'),
        '⇒': ('conn', '⇒'), '→': ('conn', '→'), '⟹': ('conn', '⇒'), '∴': ('conn', '∴'), '⟺': ('conn', '⇔'), '⇔': ('conn', '⇔'),
        '±': ('pm', 1), '∓': ('pm', -1), 'π': ('pi', None), '√': ('sqrt', None), '<': ('rel', '<'), '>': ('rel', '>')}
_SUPER = {'²': 2, '³': 3, '⁴': 4}
_NUM = re.compile(r'\d+(?:\.\d+)?|\.\d+')


def _brace_end(s, i):
    """Index of the '}' that closes the '{' at s[i], or -1."""
    depth = 0
    for j in range(i, len(s)):
        c = s[j]
        if c == '\\':
            continue
        if c == '{' and (j == 0 or s[j - 1] != '\\'):
            depth += 1
        elif c == '}' and (j == 0 or s[j - 1] != '\\'):
            depth -= 1
            if depth == 0:
                return j
    return -1


def _tokens(s, base=0, math=True):
    """Tokens of a math segment (math=True: inside $...$ or a display) or of a plain-text line (math=False: a run of 2+ letters is a word)."""
    out = []
    i, n = 0, len(s)
    space = False
    skip_brace = set()          # indices of the braces of \boxed{...}, read as transparent

    def emit(kind, val, a, b, dec=False):
        nonlocal space
        out.append(_Tok(kind, val, base + a, base + b, space, dec))
        space = False

    while i < n:
        c = s[i]
        if i in skip_brace:
            i += 1
            continue
        if c.isspace() or c == '&' or c == '~':
            space = True
            i += 1
            continue
        if c.isdigit() or (c == '.' and i + 1 < n and s[i + 1].isdigit()):
            m = _NUM.match(s, i)
            txt = m.group()
            j = m.end()
            if j + 3 < n + 1 and re.match(r',\d{3}(?!\d)', s[j:]):
                emit('bad', 'a comma between digits (a thousands separator or a list)', i, j + 4)
                i = j + 4
                continue
            if len(txt.replace('.', '')) > MAX_NUMBER_DIGITS:
                emit('bad', 'number too long', i, j)
            else:
                emit('num', Fraction(txt), i, j, dec='.' in txt)
            i = j
            continue
        if c == '\\':
            if i + 1 < n and s[i + 1] == '\\':
                emit('brk', '\\\\', i, i + 2)
                i += 2
                continue
            m = re.match(r'\\([A-Za-z]+|.)', s[i:])
            if not m:
                emit('bad', 'lone backslash', i, i + 1)
                i += 1
                continue
            word = m.group(1)
            j = i + len(m.group())
            if word in (',', ';', ':', '!', ' '):
                space = True
                i = j
                continue
            if word == '{':
                emit('lset', '{', i, j)
                i = j
                continue
            if word == '}':
                emit('rset', '}', i, j)
                i = j
                continue
            if word in ('(', ')', '[', ']'):
                emit('brk', word, i, j)          # a math delimiter left inside a segment
                i = j
                continue
            if word in _SKIP_CMDS:
                if word in ('left', 'right') and j < n and s[j] == '.':
                    j += 1
                i = j
                continue
            if word == 'boxed' or word == 'fbox':
                k = j
                while k < n and s[k].isspace():
                    k += 1
                if k < n and s[k] == '{':
                    e = _brace_end(s, k)
                    if e > 0:
                        skip_brace.update((k, e))
                i = j
                continue
            if word in _TEXT_CMDS:
                k = j
                while k < n and s[k].isspace():
                    k += 1
                if k < n and s[k] == '{':
                    e = _brace_end(s, k)
                    if e > 0:
                        emit('brk', s[k + 1:e].strip().lower(), i, e + 1)
                        i = e + 1
                        continue
                emit('bad', f'\\{word}', i, j)
                i = j
                continue
            if word in _BREAK_CMDS:
                emit('brk', word, i, j)
                i = j
                continue
            if word in ('frac', 'dfrac', 'tfrac', 'cfrac'):
                emit('frac', None, i, j)
            elif word == 'sqrt':
                emit('sqrt', None, i, j)
            elif word in _MUL_CMDS:
                emit('op', '*', i, j)
            elif word == 'div':
                emit('op', '/', i, j)
            elif word == 'pi':
                emit('pi', None, i, j)
            elif word in ('pm', 'mp'):
                emit('pm', 1 if word == 'pm' else -1, i, j)
            elif word in _GREEK:
                emit('sym', '\\' + word, i, j)
            elif word in _REL_CMDS:
                emit('rel', _REL_CMDS[word], i, j)
            elif word in _CONN_CMDS:
                emit('conn', word, i, j)
            elif word in ('cdots', 'ldots', 'dots', 'vdots'):
                emit('bad', 'an ellipsis', i, j)
            else:
                emit('bad', f'\\{word}', i, j)
            i = j
            continue
        if c.isalpha() and c.isascii():
            j = i
            while j < n and s[j].isascii() and s[j].isalpha():
                j += 1
            run = s[i:j]
            glued_left = i > 0 and (s[i - 1].isdigit() or s[i - 1] == ')')
            if len(run) == 1:
                name, k = run, j
                if k < n and s[k] == '_':
                    if k + 1 < n and s[k + 1] == '{':
                        e = _brace_end(s, k + 1)
                        if e < 0:
                            emit('bad', 'unclosed subscript', i, n)
                            i = n
                            continue
                        name += '_' + re.sub(r'\s+', '', s[k + 2:e])
                        k = e + 1
                    else:
                        mm = re.match(r'\d|[A-Za-z]', s[k + 1:])
                        if not mm:
                            emit('bad', 'malformed subscript', i, k + 1)
                            i = k + 1
                            continue
                        name += '_' + mm.group()
                        k = k + 1 + len(mm.group())
                if k < n and s[k] == "'":
                    emit('bad', 'a prime (derivative)', i, k + 1)
                    i = k + 1
                    continue
                emit('sym', name, i, k)
                i = k
                continue
            if run in _FUNC_WORDS:
                if run == 'sqrt' and not math:
                    emit('sqrt', None, i, j)
                elif run == 'pi' and not math:
                    emit('pi', None, i, j)
                else:
                    emit('bad', f'function {run}', i, j)
                i = j
                continue
            if run in _TWO_LETTER_WORDS or run.lower() in _SHORT_WORDS:
                emit('word', run, i, j)
            elif math and len(run) <= 4:
                emit('run', run, i, j)              # inside math, adjacent letters are a product: xy, abc, xyz
            elif not math and len(run) == 2 and glued_left:
                emit('run', run, i, j)              # plain text: `2xy`
            else:
                emit('word', run, i, j)
            i = j
            continue
        if c in _SUPER:
            emit('op', '^', i, i)
            emit('num', Fraction(_SUPER[c]), i, i + 1)
            i += 1
            continue
        if c in _UNI:
            k, v = _UNI[c]
            if c in '<>' and i + 1 < n and s[i + 1] == '=':
                emit('rel', '≤' if c == '<' else '≥', i, i + 2)
                i += 2
                continue
            emit(k, v, i, i + 1)
            i += 1
            continue
        if c == '=':
            if i + 1 < n and s[i + 1] == '>':
                emit('conn', '=>', i, i + 2)
                i += 2
                continue
            if i + 1 < n and s[i + 1] == '=':
                emit('rel', '=', i, i + 2)
                i += 2
                continue
            if out and out[-1].kind == 'brk' and out[-1].val == ':' and out[-1].end == base + i:
                out.pop()
                emit('rel', ':=', i - 1, i + 1)
                i += 1
                continue
            emit('rel', '=', i, i + 1)
            i += 1
            continue
        if c == '!' and i + 1 < n and s[i + 1] == '=':
            emit('rel', '≠', i, i + 2)
            i += 2
            continue
        if c == '-' and i + 1 < n and s[i + 1] == '>':
            emit('conn', '->', i, i + 2)
            i += 2
            continue
        if c == '*':
            if i + 1 < n and s[i + 1] == '*':
                emit('brk' if not math else 'bad', '**', i, i + 2)
                i += 2
                continue
            emit('op', '*', i, i + 1)
            i += 1
            continue
        if c in '+-/^()[]{},;':
            emit('op', c, i, i + 1)
            i += 1
            continue
        if c in '|!\'%':
            emit('bad', c, i, i + 1)
            i += 1
            continue
        if c == '.' or c == ':' or c == '?' or c == '"':
            emit('brk', c, i, i + 1)
            i += 1
            continue
        if c == '_':
            emit('bad', 'subscript', i, i + 1)
            i += 1
            continue
        emit('brk' if not math else 'bad', c, i, i + 1)
        i += 1
    return out


# ----------------------------------------------------------------------------------------------------------------------------- parser

_OPEN = {'(': ')', '[': ']', '{': '}'}


class _Parser:
    """Recursive descent over one side's tokens into a small tree. Every construct with two readings is refused here."""

    def __init__(self, toks):
        self.t, self.i = toks, 0

    def peek(self, k=0):
        j = self.i + k
        return self.t[j] if j < len(self.t) else None

    def take(self):
        tok = self.peek()
        self.i += 1
        return tok

    def is_op(self, tok, val):
        return tok is not None and tok.kind == 'op' and tok.val == val

    def parse(self):
        if not self.t:
            raise _Refuse('empty side')
        node = self.expr()
        if self.i != len(self.t):
            tok = self.peek()
            raise _Refuse(f'unexpected {tok.val!r}')
        return node

    def expr(self):
        items = []
        tok = self.peek()
        sign = 1
        if self.is_op(tok, '-'):
            self.take()
            sign = -1
        elif self.is_op(tok, '+'):
            self.take()
        elif tok is not None and tok.kind == 'pm':
            self.take()
            sign = ('pm', tok.val)
        items.append((sign, self.term()))
        while True:
            tok = self.peek()
            if self.is_op(tok, '+'):
                self.take()
                items.append((1, self.term()))
            elif self.is_op(tok, '-'):
                self.take()
                items.append((-1, self.term()))
            elif tok is not None and tok.kind == 'pm':
                self.take()
                items.append((('pm', tok.val), self.term()))
            else:
                break
        if len(items) == 1 and items[0][0] == 1:
            return items[0][1]
        return ('add', items)

    def starts_atom(self, tok):
        if tok is None:
            return False
        if tok.kind in ('num', 'sym', 'run', 'pi', 'frac', 'sqrt'):
            return True
        return tok.kind == 'op' and tok.val in ('(', '[', '{')

    def term(self):
        factors = [self.signed_power()]
        after_div = False
        while True:
            tok = self.peek()
            if self.is_op(tok, '*'):
                if after_div:
                    raise _Refuse('a/b*c has two readings')
                self.take()
                factors.append(self.signed_power())
            elif self.is_op(tok, '/'):
                if after_div:
                    raise _Refuse('a/b/c has two readings')
                self.take()
                den = self.signed_power()
                num = factors[0] if len(factors) == 1 else ('mul', factors)
                factors = [('div', num, den)]
                after_div = True
            elif self.starts_atom(tok):
                if after_div:
                    raise _Refuse('a/bc has two readings')
                if tok.kind == 'num':
                    raise _Refuse('a number right after a factor')
                factors.append(self.power())
            else:
                break
        return factors[0] if len(factors) == 1 else ('mul', factors)

    def signed_power(self):
        tok = self.peek()
        if self.is_op(tok, '-'):
            self.take()
            return ('neg', self.signed_power())
        if self.is_op(tok, '+'):
            self.take()
            return self.signed_power()
        return self.power()

    def power(self):
        base = self.atom()
        if self.is_op(self.peek(), '^'):
            self.take()
            ex = self.exponent()
            if self.is_op(self.peek(), '^'):
                raise _Refuse('a^b^c')
            return ('pow', base, ex)
        return base

    def exponent(self):
        tok = self.peek()
        if tok is None:
            raise _Refuse('missing exponent')
        if self.is_op(tok, '{'):
            self.take()
            e = self.expr()
            self.expect('}')
            return e
        if self.is_op(tok, '('):
            self.take()
            e = self.expr()
            self.expect(')')
            return e
        if self.is_op(tok, '-'):
            self.take()
            return ('neg', self.exponent())
        if tok.kind == 'num':
            self.take()
            if tok.dec or tok.end - tok.start > 1:
                raise _Refuse('an exponent of several digits without braces has two readings')
            return ('num', tok.val, False)
        if tok.kind == 'sym':
            self.take()
            return ('sym', tok.val)
        raise _Refuse('exponent not read')

    def expect(self, val):
        tok = self.take()
        if tok is None or tok.kind != 'op' or tok.val != val:
            raise _Refuse(f'expected {val}')

    def group_arg(self):
        """The argument of \\frac or \\sqrt: a braced group, or one single-character token."""
        tok = self.peek()
        if self.is_op(tok, '{'):
            self.take()
            e = self.expr()
            self.expect('}')
            return e
        if tok is not None and tok.kind in ('num', 'sym') and tok.end - tok.start == 1:
            self.take()
            return ('num', tok.val, False) if tok.kind == 'num' else ('sym', tok.val)
        raise _Refuse('an unbraced argument')

    def atom(self):
        tok = self.take()
        if tok is None:
            raise _Refuse('unexpected end')
        k = tok.kind
        if k == 'num':
            return ('num', tok.val, tok.dec)
        if k == 'sym':
            nxt = self.peek()
            if self.is_op(nxt, '(') and not nxt.space:
                self.take()
                arg = self.expr()
                self.expect(')')
                return ('apply', tok.val, arg)
            return ('sym', tok.val)
        if k == 'run':
            nxt = self.peek()
            if self.is_op(nxt, '(') and not nxt.space:
                raise _Refuse('a run of letters against a bracket')
            return ('run', tok.val)
        if k == 'pi':
            return ('pi',)
        if k == 'frac':
            a = self.group_arg()
            b = self.group_arg()
            return ('div', a, b)
        if k == 'sqrt':
            index = 2
            if self.is_op(self.peek(), '['):
                self.take()
                ix = self.take()
                if ix is None or ix.kind != 'num' or ix.dec or ix.val < 2:
                    raise _Refuse('root index')
                index = int(ix.val)
                self.expect(']')
            nxt = self.peek()
            if self.is_op(nxt, '{') or self.is_op(nxt, '('):
                opener = self.take().val
                body = self.expr()
                self.expect(_OPEN[opener])
            elif nxt is not None and nxt.kind in ('num', 'sym'):
                body = self.atom()
            else:
                raise _Refuse('root argument')
            return ('root', body, index)
        if k == 'op' and tok.val in _OPEN:
            e = self.expr()
            self.expect(_OPEN[tok.val])
            return e
        if k == 'bad':
            raise _Refuse(str(tok.val))
        raise _Refuse(f'unexpected {tok.val!r}')


# ----------------------------------------------------------------------------------------------------------------------------- evaluation

class _Ctx:
    """One evaluation: the reading of runs of letters, the sign of a ±, the bindings in force and what was used."""

    def __init__(self, budget, functions=None, values=None, run_reading='product', pm=None, var_letters=()):
        self.budget = budget
        self.functions = functions or {}
        self.values = values
        self.run_reading = run_reading
        self.pm = pm
        self.var_letters = set(var_letters)
        self.used_function = False
        self.used_values = set()
        self.decimal = False
        self.runs = False
        self.apply_ambiguous = False
        self.special = set()
        self.has_pm = False


class _Work:
    def __init__(self, limit=BUDGET):
        self.left = limit

    def spend(self, n):
        self.left -= n
        if self.left < 0:
            raise _Budget('work budget spent')


def _mul(ctx, a, b):
    ctx.budget.spend(len(a.t) * len(b.t) + 1)
    return a * b


def _add(ctx, a, b):
    ctx.budget.spend(len(a.t) + len(b.t) + 1)
    return a + b


def _const_pow(ctx, q, e):
    bits = max(abs(q.numerator).bit_length(), q.denominator.bit_length())
    if abs(e) * bits > MAX_CONST_BITS:
        raise _Budget('power of a number too large')
    ctx.budget.spend(int(abs(e) * bits) // 64 + 1)
    return S._num_pow(q, e)


def _ipow(ctx, base, n):
    """base**n for an integer n, counted."""
    if n == 0:
        if base.is_zero():
            raise _Refuse('0^0')
        return S.ONE
    q = base.as_fraction()
    if q is not None:
        if q == 0 and n < 0:
            raise _Refuse('division by zero')
        return _const_pow(ctx, q, Fraction(n)) if q else S.ZERO
    if len(base.t) == 1 or n < 0:
        ctx.budget.spend(abs(n) + len(base.t))
        return S._pow(base, Fraction(n))
    if n > 60:
        raise _Budget('power of a sum too high')
    result, sq, k = S.ONE, base, n
    while k:
        if k & 1:
            result = _mul(ctx, result, sq)
        k >>= 1
        if k:
            sq = _mul(ctx, sq, sq)
    return result


def _eval(node, ctx):
    k = node[0]
    if k == 'num':
        if node[2]:
            ctx.decimal = True
        return S._const(node[1])
    if k == 'sym':
        name = node[1]
        if name in ('i', 'e'):
            ctx.special.add(name)
        if ctx.values is not None and name in ctx.values:
            ctx.used_values.add(name)
            return ctx.values[name]
        return S.sym(name)
    if k == 'run':
        ctx.runs = True
        if ctx.run_reading == 'name':
            return S.sym(node[1])
        out = S.ONE
        for c in node[1]:
            if c in ('i', 'e'):
                ctx.special.add(c)
            v = ctx.values[c] if ctx.values is not None and c in ctx.values else S.sym(c)
            if ctx.values is not None and c in ctx.values:
                ctx.used_values.add(c)
            out = _mul(ctx, out, v)
        return out
    if k == 'pi':
        ctx.special.add('pi')
        return S.PI
    if k == 'add':
        out = S.ZERO
        for sign, sub in node[1]:
            v = _eval(sub, ctx)
            if isinstance(sign, tuple):
                ctx.has_pm = True
                if ctx.pm is None:
                    raise _Refuse('± outside a value')
                sign = ctx.pm * sign[1]
            out = _add(ctx, out, v if sign == 1 else -v)
        return out
    if k == 'mul':
        out = _eval(node[1][0], ctx)
        for sub in node[1][1:]:
            out = _mul(ctx, out, _eval(sub, ctx))
        return out
    if k == 'div':
        a, b = _eval(node[1], ctx), _eval(node[2], ctx)
        if b.is_zero():
            raise _Refuse('division by zero')
        return _mul(ctx, a, _ipow(ctx, b, -1))
    if k == 'neg':
        return -_eval(node[1], ctx)
    if k == 'pow' and node[1][0] == 'apply' and node[1][1] not in ctx.functions:
        # `x(1+x)^2` read as a product is x * (1+x)^2: the power belongs to the bracket, not to x(1+x)
        name, arg = node[1][1], node[1][2]
        if name not in ctx.var_letters:
            ctx.apply_ambiguous = True
        v = ctx.values[name] if ctx.values is not None and name in ctx.values else S.sym(name)
        if ctx.values is not None and name in ctx.values:
            ctx.used_values.add(name)
        return _mul(ctx, v, _eval(('pow', arg, node[2]), ctx))
    if k == 'pow':
        base = _eval(node[1], ctx)
        ex = _eval(node[2], ctx)
        q = ex.as_fraction()
        if q is None:
            raise _Refuse('a symbolic exponent')
        if q.denominator == 1:
            return _ipow(ctx, base, int(q))
        bq = base.as_fraction()
        if bq is None or bq <= 0:
            raise _Refuse('a fractional power of a symbol or of a non-positive number')
        return _const_pow(ctx, bq, q)
    if k == 'root':
        body = _eval(node[1], ctx)
        bq = body.as_fraction()
        if bq is None or bq < 0:
            raise _Refuse('a root of a symbol or of a negative number')
        if bq == 0:
            return S.ZERO
        return _const_pow(ctx, bq, Fraction(1, node[2]))
    if k == 'apply':
        name, arg = node[1], node[2]
        if name in ctx.functions:
            var, body = ctx.functions[name]
            ctx.used_function = True
            v = _eval(arg, ctx)
            ctx.budget.spend(len(body.t) * (len(v.t) + 1) + 1)
            return S.subs(body, var, v)
        if name not in ctx.var_letters:
            ctx.apply_ambiguous = True          # a function applied, or a product: only the product is evaluated
        v = ctx.values[name] if ctx.values is not None and name in ctx.values else S.sym(name)
        if ctx.values is not None and name in ctx.values:
            ctx.used_values.add(name)
        return _mul(ctx, v, _eval(arg, ctx))
    raise _Refuse(f'node {k}')


def _zero(ctx, d):
    """True / False: d is identically zero / is not (exact, for the class read here); None when not shown."""
    e = d
    for _ in range(8):
        if not e.t:
            return True
        low = {}
        for mono in e.t:
            for a, x in mono:
                if x < 0 and x < low.get(a, 0):
                    low[a] = x
        if not low:
            break
        for a, x in low.items():
            grow = len(a.arg.t) ** int(-x) if a.kind == 'b' and x.denominator == 1 else 1
            ctx.budget.spend(len(e.t) * grow + 1)
            e = e * S._atom_expr(a, -x)
    if not e.t:
        return True
    return False if S._is_free(d) else None


def _symbols(node, out=None):
    out = set() if out is None else out
    k = node[0]
    if k == 'sym':
        out.add(node[1])
    elif k == 'run':
        out.update(node[1])
    elif k == 'apply':
        out.add(node[1] + '()')
        _symbols(node[2], out)
    elif k in ('add',):
        for _, sub in node[1]:
            _symbols(sub, out)
    elif k == 'mul':
        for sub in node[1]:
            _symbols(sub, out)
    elif k in ('div', 'pow'):
        _symbols(node[1], out)
        _symbols(node[2], out)
    elif k in ('neg', 'root'):
        _symbols(node[1], out)
    return out


def _has_pm(node):
    k = node[0]
    if k == 'add':
        return any(isinstance(s, tuple) or _has_pm(sub) for s, sub in node[1])
    if k == 'mul':
        return any(_has_pm(sub) for sub in node[1])
    if k in ('div', 'pow'):
        return _has_pm(node[1]) or _has_pm(node[2])
    if k in ('neg', 'root'):
        return _has_pm(node[1])
    if k == 'apply':
        return _has_pm(node[2])
    return False


def _text(e):
    return S.to_text(e)


# ----------------------------------------------------------------------------------------------------------------------------- lines

_HYP = re.compile(r"\b(?:if|suppose|supposing|assume|assuming|maybe|perhaps|possibly|probably|might|could|would|should|whether|guess|try|"
                  r"trying|tried|test|testing|say|e\.g|for example|for instance|like|consider|case|cases|what if|let's see|hypothes\w*|"
                  r"want|need|needs|wanted|unless|expect|expected|hope|seems?|approximately|roughly|about|check|checking|"
                  r"require|required|requires|were)\b", re.I)
_REJECT = re.compile(r"\b(?:not|no|wrong|incorrect|false|isn't|doesn't|don't|can't|cannot|impossible|contradiction|contradicts|mistake|"
                     r"error|oops|wait|hmm|invalid|fails?|failed|neq)\b|≠|✗|❌", re.I)
_CONCLUDE = re.compile(r"\b(?:so|thus|therefore|hence|gives?|giving|gave|get|gets|got|yields?|implies|means|obtain|obtains?|find|found|"
                       r"solv\w*|solutions?|roots?|answer|then|we have|which is|i\.e)\b|⇒|=>|∴|\\implies|\\Rightarrow", re.I)
_HYPO_BIND = re.compile(r"\b(?:if|when|whenever|at|for|with|suppose|supposing|assume|assuming|plug\w*|substitut\w*|put|putting|"
                        r"setting|letting|try|trying|test|testing|say|taking|take|check|checking|verify|consider)\s*$", re.I)
_CONDITION = re.compile(r"\b(?:such that|so that|satisf\w*|solve|solving|find|for which|whenever|unknown|condition)\b", re.I)
_DEF_BIND = re.compile(r"\b(?:let|set|define|denote)\s*$", re.I)
# words that make a whole line a trial: its relations are not equations the model set out to solve
_TRY = re.compile(r"\b(?:if|suppose|supposing|assume|assuming|maybe|perhaps|possibly|try|trying|tried|test|testing|guess|say|e\.g|"
                  r"for example|for instance|like|what if|check|checking|whether|were|would|could)\b", re.I)
_MOD = re.compile(r'\\pmod|\\bmod|\\mod\b|\bmod\b|\(mod', re.I)
_INLINE = re.compile(r'(?<!\\)\$\$(.+?)(?<!\\)\$\$|(?<![\\$])\$(?!\$)(.+?)(?<![\\$])\$|\\\((.+?)\\\)|\\\[(.+?)\\\]')
_LIST_MARK = re.compile(r'^\s*(?:[*\-•>]+|\d+[.)]|\([a-z0-9]+\)|[a-z][.)])\s+')
_ENV_OPEN = re.compile(r'\\begin\{(align\*?|aligned|eqnarray\*?|equation\*?|gather\*?|gathered|split|multline\*?)\}')
_ENV_CLOSE = re.compile(r'\\end\{(align\*?|aligned|eqnarray\*?|equation\*?|gather\*?|gathered|split|multline\*?)\}')
_ENV_REFUSE = re.compile(r'\\begin\{(cases|pmatrix|bmatrix|matrix|vmatrix|array|tabular|asy)\}')


@dataclass
class _Side:
    toks: list
    node: object = None
    error: str = ''
    start: int = 0
    end: int = 0
    src: str = ''

    def lone_symbol(self):
        return self.node is not None and self.node[0] == 'sym'

    def call_of_symbol(self):
        """(f, x) for `f(x)` with a lone symbol argument."""
        n = self.node
        if n is not None and n[0] == 'apply' and n[2][0] == 'sym':
            return n[1], n[2][1]
        return None


@dataclass
class _Stmt:
    sides: list
    rels: list
    conn_before: str = ''           # a connective token or word right before it ('implies', 'or', ...)
    prose_before: str = ''          # prose between the previous statement and this one
    continuation: bool = False      # the statement began with `=`: its first side is the last side of the statement before
    bad: str = ''

    def toks_count(self):
        return sum(len(s.toks) for s in self.sides) + len(self.rels)


def _split_statements(toks, line, start):
    """Statements of one segment: split at depth-0 commas, semicolons, breaks, words and connectives; then each at its relations.
    `start` is where the prose before the first statement begins (the end of the previous segment)."""
    chunks = []
    cur, depth = [], 0
    conn, last_end = '', start
    for t in toks:
        if (t.kind == 'op' and t.val in ('(', '[', '{')) or t.kind == 'lset':
            depth += 1
        elif (t.kind == 'op' and t.val in (')', ']', '}')) or t.kind == 'rset':
            depth = max(depth - 1, 0)
        if depth == 0 and (t.kind in ('brk', 'conn', 'word') or (t.kind == 'op' and t.val in (',', ';'))):
            if cur:
                chunks.append((cur, conn, line[last_end:cur[0].start]))
                last_end = cur[-1].end
                cur = []
            conn = str(t.val)
            continue
        cur.append(t)
    if cur:
        chunks.append((cur, conn, line[last_end:cur[0].start]))
    stmts = []
    for chunk, conn, prose in chunks:
        sides, rels, part, d = [], [], [], 0
        bad = ''
        for t in chunk:
            if t.kind == 'op' and t.val in ('(', '[', '{') or t.kind == 'lset':
                d += 1
            elif t.kind == 'op' and t.val in (')', ']', '}') or t.kind == 'rset':
                d -= 1
            if t.kind == 'rel' and d == 0:
                sides.append(part)
                rels.append((t.val, t.start, t.end))
                part = []
                continue
            if t.kind == 'bad' and not bad:
                bad = str(t.val)
            part.append(t)
        sides.append(part)
        st = _Stmt(sides=[], rels=rels, conn_before=conn, prose_before=prose, bad=bad)
        for p in sides:
            st.sides.append(_Side(toks=p, start=p[0].start if p else 0, end=p[-1].end if p else 0,
                                  src=line[p[0].start:p[-1].end].strip() if p else ''))
        if rels and not sides[0]:
            st.continuation = True
        stmts.append(st)
    return stmts


def _times_letter(toks):
    """`2 x 3`: an x between two numbers is a product sign or a symbol."""
    for j in range(1, len(toks) - 1):
        t = toks[j]
        if t.kind == 'sym' and t.val in ('x', 'X') and toks[j - 1].kind == 'num' and toks[j + 1].kind == 'num':
            return True
    return False


class SymbolicReader:
    """Feed finished lines; get Findings. Keeps the bindings table, the recent equations and the last side for continuation lines."""

    def __init__(self, budget=BUDGET, context=''):
        """context: the question (or anything stated before the text read), read first for its definitions, bindings and conditions;
        it gives no findings."""
        self.budget_limit = budget
        self.constrained = set()        # letters some stated relation (an equation, a binding, an inequality) is about
        self.functions: Dict[str, Tuple[str, object]] = {}      # name -> (variable, body Expr)
        self.values: Dict[str, Tuple[object, str]] = {}          # symbol -> (Expr value, 'let' | 'concluded')
        self.equations: List[dict] = []                          # recent equations in one symbol: {line, var, F, text}
        self.line_no = -1
        self.math_line_no = -1
        self.last_side = None           # (node, text) of the last side written, for a line that starts with `=`
        self.prev_tail = ''             # the unfinished sentence that ends the line before (`... such that` before a display)
        self._block = None              # an open display block (list of lines) and its closer
        self.multi_eqs: List[dict] = []  # recent equations in two or more symbols (they make a concluded `x = v` ambiguous)
        self.stats = {'relation_lines': 0, 'statements': 0}
        if context:
            for cl in context.split('\n'):
                self.feed(cl)
            self.feed('')
            self._block = None
            self.stats = {'relation_lines': 0, 'statements': 0}

    # -- public
    def table(self):
        return {'functions': {f: (v, _text(b)) for f, (v, b) in self.functions.items()},
                'values': {s: (_text(v), how) for s, (v, how) in self.values.items()},
                'equations': [(q['var'], q['text']) for q in self.equations]}

    def feed(self, line):
        """Read one finished line; returns the Findings of the logical line(s) it completes."""
        out = self._feed(line)
        if self._block is None:
            self.prev_tail = _tail(line)
        return out

    def _feed(self, line):
        self.line_no += 1
        if self._block is not None:
            self._block['lines'].append(line)
            if self._block['close'].search(line):
                block, self._block = self._block, None
                return self._read_block(block)
            if len(self._block['lines']) > 60:
                self._block = None
            return []
        m = _ENV_OPEN.search(line)
        if m and not _ENV_CLOSE.search(line[m.end():]):
            self._block = {'lines': [line], 'close': _ENV_CLOSE, 'env': True}
            return []
        if line.count('$$') % 2 == 1:
            self._block = {'lines': [line], 'close': re.compile(r'\$\$'), 'env': False}
            return []
        if re.search(r'\\\[(?!.*\\\])', line) and '\\\\[' not in line:
            self._block = {'lines': [line], 'close': re.compile(r'\\\]'), 'env': False}
            return []
        if m:
            return self._read_block({'lines': [line], 'env': True})
        return self._read_line(line)

    # -- blocks
    def _read_block(self, block):
        text = '\n'.join(block['lines'])
        if _ENV_REFUSE.search(text):
            self.last_side = None
            return []
        m = re.search(r'\$\$|\\\[|\\begin\{', text)
        if m and m.start() > 0:
            head = text[:m.start()]
            if head.strip():
                self.prev_tail = (self.prev_tail + ' ' + _tail(head)).strip() if not re.search(r'[.!?:]\s*$', head) else ''
            text = text[m.start():]
        m = None
        for m in re.finditer(r'\$\$|\\\]|\\end\{[^}]*\}', text):
            pass
        if m is not None:
            text = text[:m.end()]
        # the prose before the block opener and after its closer belongs to the first / last row
        inner = re.sub(r'\\(?:begin|end)\{[^}]*\}', ' ', text)
        inner = inner.replace('$$', ' ').replace('\\[', ' ').replace('\\]', ' ')
        rows = re.split(r'\\\\(?:\[[^\]]*\])?', inner)
        out = []
        for row in rows:
            row = row.replace('\n', ' ')
            if not row.strip():
                continue
            out.extend(self._read_logical(row, [(0, len(row))], math=True))
            self.prev_tail = ''
        return out

    def _read_line(self, line):
        segs = []
        for m in _INLINE.finditer(line):
            g = next(i for i in range(1, 5) if m.group(i) is not None)
            segs.append((m.start(g), m.end(g)))
        if segs:
            return self._read_logical(line, segs, math=True)
        if not line.strip():
            self.last_side = None
            return []
        mk = _LIST_MARK.match(line)
        start = mk.end() if mk else 0
        if '=' not in line and '≡' not in line:
            # no relation: a line that is one expression and nothing else may be continued by a line `= ...`
            self.last_side = self._expression_only(_split_statements(_tokens(line[start:], base=start, math=False), line, start))
            return []
        return self._read_logical(line, [(start, len(line))], math=False)

    def _expression_only(self, stmts):
        """The side of a line that holds exactly one expression (no relation, no word), for a continuation line after it; else None."""
        if len(stmts) != 1 or stmts[0].rels or stmts[0].bad or stmts[0].prose_before.strip(' *-:$'):
            return None
        sd = stmts[0].sides[0]
        if not any(t.kind in ('sym', 'run') for t in sd.toks):
            return None
        return sd if self._parse_side(sd) is not None else None

    # -- one logical line
    def _read_logical(self, line, segs, math):
        findings = []
        work = _Work(self.budget_limit)
        self.math_line_no += 1
        prose = line
        for a, b in sorted(segs, reverse=True):
            prose = prose[:a] + ' ' * (b - a) + prose[b:]
        question = '?' in prose or (not math and '?' in line)
        line_reject = bool(_REJECT.search(prose))
        line_hyp = bool(_HYP.search(prose))
        line_try = bool(_TRY.search(prose))
        bare = not re.search(r'\b[A-Za-z]{2,}\b', prose if math else re.sub(r'\\[A-Za-z]+', ' ', line))
        stmts = []
        prev_end = 0
        for a, b in segs:
            toks = _tokens(line[a:b], base=a, math=math)
            if toks:
                stmts.extend(_split_statements(toks, line, prev_end))
            prev_end = b
        if stmts and self.prev_tail:
            stmts[0].prose_before = self.prev_tail + ' ' + stmts[0].prose_before     # a sentence goes on across a line break
        rel_stmts = [s for s in stmts if s.rels]
        if not rel_stmts:
            self.math_line_no -= 1
            self.last_side = self._expression_only(stmts)
            return findings
        self.stats['relation_lines'] += 1
        all_bindings = all(self._is_binding_shape(s) for s in rel_stmts)
        # a statement that starts with `=` continues the line before only when it opens the line (after a list mark at most)
        first = next(i for i, s in enumerate(stmts) if s.toks_count() > 0) if stmts else 0
        may_continue = bool(stmts) and not re.search(r'[A-Za-z0-9]', line[:stmts[first].sides[0].start if stmts[first].sides[0].toks
                                                                        else (stmts[first].rels[0][1] if stmts[first].rels else 0)]
                                                     .replace('\\[', '').replace('$', ''))
        ctxinfo = dict(math=math, question=question, reject=line_reject, hyp=line_hyp, tries=line_try, bare=bare,
                       hyp_values={}, all_bindings=all_bindings, line=line, claim=None,
                       may_continue=may_continue, first_stmt=first)
        for idx, st in enumerate(stmts):
            if not st.rels:
                continue
            self.stats['statements'] += 1
            try:
                findings.extend(self._read_stmt(st, idx, stmts, work, ctxinfo))
            except _Budget as e:
                findings.append(Finding('identity', 'unknown', '', '', line=line, reason=f'budget: {e}'))
                break
        for f in findings:
            f.line = line
        # a line whose relations hold a letter (the reader's own ground, judged or not)
        if any(t.kind in ('sym', 'run') for s in rel_stmts for sd in s.sides for t in sd.toks) or \
                any(s.continuation for s in rel_stmts):
            self.stats['symbolic_lines'] = self.stats.get('symbolic_lines', 0) + 1
            if any(f.verdict in ('true', 'false') for f in findings):
                self.stats['symbolic_lines_judged'] = self.stats.get('symbolic_lines_judged', 0) + 1
        # forget equations older than the window
        self.equations = [q for q in self.equations if self.line_no - q['line'] <= EQUATION_WINDOW]
        return findings

    def _is_binding_shape(self, st):
        if len(st.sides) != 2 or st.rels[0][0] != '=' or st.continuation:
            return False
        a = st.sides[0].toks
        return len(a) == 1 and a[0].kind == 'sym'

    def _parse_side(self, side):
        if side.node is None and not side.error:
            try:
                side.node = _Parser(side.toks).parse()
            except _Refuse as e:
                side.error = str(e)
        return side.node

    def _eval_side(self, side, work, values=None, run_reading='product', pm=None, var_letters=()):
        ctx = _Ctx(work, self.functions, values, run_reading, pm, var_letters)
        try:
            v = _eval(side.node, ctx)
        except (NotCovered, BadInput, ZeroDivisionError, OverflowError) as e:
            raise _Refuse(f'backend: {e}')
        return v, ctx

    def _read_stmt(self, st, idx, stmts, work, info):
        line = info['line']
        info['defined_here'] = False
        out = []
        n_eq = sum(1 for r in st.rels if r[0] in ('=', '≡', ':='))
        self.stats['links'] = self.stats.get('links', 0) + n_eq
        if re.search(r'[.;!?]\s|[.;!?]$', st.prose_before.strip(' $')):
            info['hyp_values'].clear()      # a hypothesis binding holds to the end of its sentence
        if st.bad or any(_times_letter(sd.toks) for sd in st.sides):
            self.stats['refused'] = self.stats.get('refused', 0) + n_eq
            self._constrain(st.sides)
            self._forget_last()
            return out
        sides = list(st.sides)
        if st.continuation:
            if self.last_side is None or not info.get('may_continue') or idx != info.get('first_stmt'):
                self.stats['refused'] = self.stats.get('refused', 0) + n_eq
                self._constrain(st.sides)
                self._forget_last()
                return out
            sides[0] = self.last_side
        for sd in sides:
            if sd.toks or sd is self.last_side:
                self._parse_side(sd)
        if any(sd.node is None for sd in sides):
            self.stats['refused'] = self.stats.get('refused', 0) + n_eq
            self._constrain(sides)
            self._forget_last()
            return out
        rels = [r[0] for r in st.rels]
        # letters used as plain symbols anywhere in the statement: `x(x + 1)` is a product
        letters = set()
        for sd in sides:
            letters |= {s for s in _symbols(sd.node) if not s.endswith('()')}
        prose_before = (st.prose_before or '')
        conn = st.conn_before
        concluded = bool(_CONCLUDE.search(prose_before)) or conn in _CONN_CMDS or conn in ('⇒', '→', '=>', '->', '∴') \
            or bool(re.search(r'\b(?:so|thus|therefore|hence|then|gives?|get)\b', conn, re.I))
        hypo_word_before = bool(_HYPO_BIND.search(prose_before.rstrip(' $,:'))) or conn in ('if', 'when', 'for', 'at', 'with', 'where')
        def_word_before = bool(_DEF_BIND.search(prose_before.rstrip(' $,:'))) or conn in ('let', 'set')
        asserted_plain = not (info['question'] or info['reject'] or info['hyp'])
        n_sides = len(sides)

        # ---- a binding of a value or a solution claim: `x = v` (one or two values with ±)
        if n_sides == 2 and rels[0] == '=' and sides[0].lone_symbol() and not st.continuation:
            var = sides[0].node[1]
            rhs = sides[1]
            syms = _symbols(rhs.node)
            if not syms - {'pi'} or (syms and all(s.endswith('()') and s[:-2] in self.functions for s in syms)):
                vals = self._values_of(rhs, work)
                if vals is None:
                    self._forget_last()
                    return out
                is_claim = self._solution_context(var, concluded, info)
                if is_claim is None and info.get('claim') is not None and info['claim'][0] == var \
                        and re.search(r'\bor\b|,|\\text\{\s*or|\\quad', prose_before + ' ' + conn):
                    is_claim = info['claim'][1]          # `x = 2 or x = 3`: the second value of the same claim
                if is_claim is not None and not hypo_word_before and not def_word_before:
                    out.extend(self._check_solution(var, vals, rhs, is_claim, info, st))
                    info['claim'] = (var, is_claim)
                    is_claim['used'] = True
                self.constrained.add(var)
                if len(vals) == 1:
                    if hypo_word_before and not def_word_before:
                        info['hyp_values'][var] = vals[0]
                        self.values.pop(var, None)      # after the hypothesis, which value var holds is not known
                    else:
                        self.values[var] = (vals[0], 'let' if def_word_before else 'concluded')
                        info['hyp_values'].pop(var, None)
                else:
                    self.values.pop(var, None)
                self.last_side = rhs
                return out
        # ---- `x \in \{a, b\}` and every other statement that is not an `=` chain: a condition on its symbols
        if any(r not in ('=', '≡', ':=') for r in rels):
            self._constrain(sides)
            if n_sides == 2 and rels[0] == '∈':
                self._forget_last()
                return out
        # ---- a definition `f(x) = body`
        start_link = 0
        if rels[0] in ('=', ':=') and not st.continuation:
            call = sides[0].call_of_symbol()
            if call is not None and n_sides >= 2:
                fname, fvar = call
                body_side = sides[1]
                body_syms = {s for s in _symbols(body_side.node) if not s.endswith('()')}
                old = self.functions.get(fname)
                # `f(x) = body` defines f only when f is new (no relation has been about it) and the line does not ask for a
                # condition (`find n such that f(n) = n`); a function stated in a relation is constrained, and a body found for it
                # later is a derived condition, not a definition
                # a qualifier right after it (`p(n) = n/(n^2 - 1) for n = 2, ..., 7`) restricts it to some points: not a definition
                qualified = bool(re.match(r'[\s,.;$\\\])]*(?:for|when|if|where|whenever|unless)\b', line[sides[-1].end:]))
                defines = body_syms and (old is not None or fname not in self.constrained) and not qualified \
                    and not _CONDITION.search(prose_before)
                if defines:
                    # for a function already defined, the same body is a true restatement; another body ends the definition
                    # (a redefinition with `let`, `define`, ..., else the table no longer knows f)
                    try:
                        body, ctx = self._eval_side(body_side, work, var_letters=letters - {fname})
                        if ctx.apply_ambiguous or ctx.has_pm:
                            raise _Refuse('ambiguous body')
                        if old is not None:
                            same = _zero(_Ctx(work), S.subs(old[1], old[0], S.sym(fvar)) - body)
                            if same is True:
                                out.append(Finding('identity', 'true', _side_text(line, sides[0]), _side_text(line, body_side),
                                                   reason='the definition restated'))
                            elif not def_word_before:
                                del self.functions[fname]
                                self.constrained.add(fname)
                                self._forget_last()
                                return out
                        self.functions[fname] = (fvar, body)
                        start_link = 1
                        # the links after a definition rewrite its body when the body has no letter but the variable; with
                        # parameters (`r(x) = ax + b = -13x + 3`) the next link is a condition on them
                        info['defined_here'] = body.symbols() <= {fvar}
                    except _Refuse:
                        self._forget_last()
                        return out
                elif fname not in self.functions:
                    self.constrained.add(fname)
                    self._constrain(sides)
                    start_link = n_sides    # `f(x) = 5` or a condition on f, with f not defined: not read
                # `f(x) = 5` with f defined is an equation in x: read as a link below
            elif sides[0].lone_symbol() and n_sides >= 3:
                start_link = 1              # `y = A = B`: y names A; the links after it are rewrites
        rewrite_chain = n_sides >= 3
        for j in range(start_link, n_sides - 1):
            rel = rels[j]
            L, R = sides[j], sides[j + 1]
            if rel not in ('=', '≡'):
                continue
            if rel == '≡' and _MOD.search(line):
                continue
            f = self._link(L, R, j, st, sides, rels, start_link, rewrite_chain, letters, work, info, asserted_plain,
                           hypo_word_before)
            if f is not None:
                out.append(f)
            if f is None or not (f.kind == 'identity' and f.verdict == 'true'):
                self._constrain([L, R])     # a link that is not an identity is a condition on its symbols, from here on
        self.last_side = sides[-1]
        return out

    def _forget_last(self):
        self.last_side = None

    def _constrain(self, sides):
        """Mark every letter of these sides as constrained: a relation the model stated may make a later rewrite in it true."""
        for sd in sides:
            for t in sd.toks:
                if t.kind == 'sym':
                    self.constrained.add(t.val)
                elif t.kind == 'run':
                    self.constrained.update(t.val)
                    self.constrained.add(t.val)

    def _values_of(self, side, work):
        """The one or two values of a closed side (two with ±), or None."""
        try:
            if _has_pm(side.node):
                vs = []
                for pm in (1, -1):
                    v, ctx = self._eval_side(side, work, pm=pm)
                    if v.symbols() - {'pi'} or ctx.special - {'pi'}:
                        return None
                    vs.append(v)
                return vs
            v, ctx = self._eval_side(side, work)
            if v.symbols() - {'pi'} or ctx.special - {'pi'} or ctx.apply_ambiguous:
                return None
            return [v]
        except _Refuse:
            return None

    def _solution_context(self, var, concluded, info):
        """The equation a concluded `var = v` refers to, or None."""
        eqs = [q for q in self.equations if q['var'] == var]
        if not eqs:
            return None
        q = eqs[-1]                         # the last equation in var; one a claim has already answered is not asked again
        if q.get('used'):
            return None
        # an equation in two or more symbols with `var` stated after q makes the reference ambiguous
        if any(o['mline'] >= q['mline'] and var in o['syms'] for o in self.multi_eqs):
            return None
        if concluded and self.line_no - q['line'] <= EQUATION_WINDOW:
            return q
        if info['all_bindings'] and info['bare'] and q['mline'] == self.math_line_no - 1 and self.line_no - q['line'] <= 1:
            return q                        # `2x = 8` on one line, then a line that is only `x = 4`: one step of the derivation
        return None

    def _check_solution(self, var, vals, rhs, q, info, st):
        F = q['F']
        work = _Work(self.budget_limit)
        ctx = _Ctx(work)
        verdicts = []
        for v in vals:
            try:
                r = S.subs(F, var, v)
                z = _zero(ctx, r)
            except (BadInput, ZeroDivisionError):
                z = False                   # v is outside the equation's domain (a denominator vanishes): not a solution
            except (NotCovered, _Budget, OverflowError):
                z = None
            verdicts.append(z)
        sols = self._solution_set(q, work)
        asserted = not (info['question'] or info['reject'] or info['hyp'])
        if all(z is True for z in verdicts):
            verdict = 'true'
        elif any(z is False for z in verdicts) and asserted:
            verdict = 'false'
        else:
            verdict = 'unknown'
        right = None
        if verdict == 'false' and sols is not None and len(sols) == 1:
            right = _text(sols[0])
        return [Finding('solution', verdict, var, _side_text(info['line'], rhs), span=(rhs.start, rhs.end) if verdict == 'false' else None,
                        right_value=right, solutions=[_text(s) for s in sols] if sols is not None else None, asserted=asserted,
                        reason=f"equation {q['text']}" + ('' if asserted else '; not asserted'))]

    def _solution_set(self, q, work):
        """The real solutions of the equation q (F = 0 in q['var']), or None when not computed exactly."""
        F, var = q['F'], q['var']
        try:
            rf = S._to_ratfunc(F, var)
            if rf is None:
                return None
            num, den = rf
            if not num or len(num) - 1 > MAX_SOLVE_DEGREE:
                return None
            work.spend(len(num) ** 3)
            roots = S._solve_poly_q(num)
            out = []
            for r in roots:
                try:
                    if _zero(_Ctx(work), S.subs(F, var, r)) is True:
                        out.append(r)
                except (BadInput, ZeroDivisionError):
                    continue
            return out
        except (NotCovered, BadInput, _Budget, ZeroDivisionError, OverflowError):
            return None

    def _link(self, L, R, j, st, sides, rels, start_link, rewrite_chain, letters, work, info, asserted_plain, hypo_word_before):
        line = info['line']
        try:
            el, cl = self._eval_side(L, work, var_letters=letters)
            er, cr = self._eval_side(R, work, var_letters=letters)
        except _Refuse:
            self.stats['refused'] = self.stats.get('refused', 0) + 1
            return None
        free = (el.symbols() | er.symbols())
        specials = cl.special | cr.special
        used_fn = cl.used_function or cr.used_function
        ltext, rtext = _side_text(line, L), _side_text(line, R)
        if not (free - {'pi'}):
            if not used_fn:
                self.stats['closed'] = self.stats.get('closed', 0) + 1
                return None                 # a closed numeric relation: the arithmetic checker's (D1), not this reader's
            d = _zero(_Ctx(work), el - er)
            if d is True:
                return Finding('value', 'true', ltext, rtext)
            ok = asserted_plain and not (cl.decimal or cr.decimal) and not (specials & {'i', 'e'}) and d is False
            return Finding('value', 'false' if ok else 'unknown', ltext, rtext, span=(R.start, R.end) if ok else None,
                           right_value=_text(el) if ok else None, asserted=asserted_plain,
                           reason='a function the model defined, evaluated')
        # free symbols: an identity, an equation, or a closed claim through the bindings
        d_expr = el - er
        z = _zero(_Ctx(work), d_expr)
        if z is True:
            reading = 'one' if not (cl.runs or cr.runs or cl.apply_ambiguous or cr.apply_ambiguous) else 'conventional'
            return Finding('identity', 'true', ltext, rtext, reading=reading)
        lfree, rfree = el.symbols(), er.symbols()
        both_symbolic = bool(lfree) and bool(rfree)
        evidence = ''
        if both_symbolic:
            if st.continuation and j == 0:
                evidence = 'continuation'
            elif rels[j] == '≡':
                evidence = 'equiv'
            elif info.get('defined_here') and j >= start_link >= 1:
                evidence = 'after a definition'
            elif rewrite_chain and j >= start_link + 1 and self._chain_is_rewrite(sides, rels, start_link, work, letters):
                evidence = 'chain'          # the first link of a chain may be the condition the rest rewrites; the later ones rewrite
        if not evidence:
            self._register_equation(el, er, L, R, line, info)
        # a closed claim through bindings (this line's hypothesis bindings first, then the table)
        values = {s: v for s, (v, _) in self.values.items()}
        values.update(info['hyp_values'])
        if not evidence and values and (lfree | rfree) and (lfree | rfree) <= set(values):
            try:
                vl, ctl = self._eval_side(L, work, values=values, var_letters=letters)
                vr, ctr = self._eval_side(R, work, values=values, var_letters=letters)
            except _Refuse:
                vl = None
            if vl is not None and not ((vl.symbols() | vr.symbols()) - {'pi'}):
                used = ctl.used_values | ctr.used_values
                dz = _zero(_Ctx(work), vl - vr)
                if dz is True:
                    return Finding('value', 'true', ltext, rtext, reason='with ' + _binds_text(values, used))
                same_line = all(u in info['hyp_values'] for u in used)
                asserted = not (info['question'] or info['reject']) if same_line else asserted_plain
                exact_ok = dz is False and not (ctl.decimal or ctr.decimal) and not ((ctl.special | ctr.special) & {'i', 'e'}) \
                    and not (ctl.apply_ambiguous or ctr.apply_ambiguous)
                # a binding made on an earlier line is evidence of nothing here: the letter may be reused for a new equation, or the
                # line may examine a formula; so it never gives "false" (measured: every such "false" on the development records
                # was a reused letter)
                if exact_ok and asserted and same_line:
                    return Finding('value', 'false', ltext, rtext, span=(R.start, R.end), right_value=_text(vl),
                                   reason='with ' + _binds_text(values, used))
                return Finding('value', 'unknown', ltext, rtext, asserted=asserted,
                               reason=('reused symbol: ' if exact_ok and asserted else 'not asserted: ' if not asserted else '')
                               + 'with ' + _binds_text(values, used) + (' (would be false)' if exact_ok else ''))
        # not identically equal: a rewrite claim, or an equation (registered above)
        if not evidence:
            return None
        # the verdict "false" needs every reading: runs of letters read as names too, no decimal, no i or e, no ambiguous application
        reasons = []
        if not asserted_plain:
            reasons.append('not asserted')
        if cl.decimal or cr.decimal:
            reasons.append('a decimal (may be rounded)')
        if specials & {'i', 'e'}:
            reasons.append('i or e (two readings)')
        if cl.apply_ambiguous or cr.apply_ambiguous:
            reasons.append('a letter against a bracket (a product or a function)')
        if z is None:
            reasons.append('not shown non-zero')
        bound = sorted(d_expr.symbols() & self.constrained)
        if bound:
            reasons.append('a stated relation constrains ' + ', '.join(bound))
        if not reasons and (cl.runs or cr.runs):
            try:
                nl, _ = self._eval_side(L, work, run_reading='name', var_letters=letters)
                nr, _ = self._eval_side(R, work, run_reading='name', var_letters=letters)
                if _zero(_Ctx(work), nl - nr) is not False:
                    reasons.append('true when letters are read as one name')
            except _Refuse:
                reasons.append('the name reading is not read')
        if reasons:
            return Finding('identity', 'unknown', ltext, rtext, asserted=asserted_plain, reason=f'{evidence}; ' + '; '.join(reasons))
        return Finding('identity', 'false', ltext, rtext, span=(R.start, R.end) if R.toks else None, asserted=True,
                       reason=f'rewrite ({evidence}); the difference is {_text(d_expr)}')

    def _chain_is_rewrite(self, sides, rels, start, work, letters):
        """A chain A = B = C ... is a rewrite when every side from `start` on holds a symbol and none is a lone symbol: a condition chain
        (`a = b = c`, `x + 1 = 2x - 3 = 5`) has a lone or closed side."""
        if any(r != '=' for r in rels[start:]):
            return False
        for sd in sides[start:]:
            if sd.node is None or sd.lone_symbol():
                return False
            syms = {s for s in _symbols(sd.node) if not s.endswith('()')} - {'\\pi'}
            if not syms:
                return False
        return len(sides) - start >= 3

    def _register_equation(self, el, er, L, R, line, info):
        F = el - er
        syms = F.symbols()
        if not syms:
            return
        bound = set(self.values) | set(info['hyp_values'])
        if syms <= bound or info['tries'] or info['question']:
            # a relation in letters that hold a value is a statement about that value, not an equation to solve; a relation on a
            # line that only tries something (`if`, `maybe`, `?`) is not an equation the model set out to solve
            return
        if len(syms) == 1:
            var = next(iter(syms))
            self.equations.append({'line': self.line_no, 'mline': self.math_line_no, 'var': var, 'F': F,
                                   'text': f'{_side_text(line, L)} = {_side_text(line, R)}', 'syms': syms})
        else:
            self.multi_eqs.append({'line': self.line_no, 'mline': self.math_line_no, 'syms': syms})
            self.multi_eqs = self.multi_eqs[-20:]


def _side_text(line, side):
    return side.src


def _tail(line):
    """The unfinished sentence at the end of a line (its prose after the last sentence end), '' when the line ends a sentence."""
    prose = _INLINE.sub(' $ ', line).rstrip()
    if not prose or re.search(r'[.!?:]\s*\$?\s*$', prose):
        return ''
    parts = re.split(r'[.!?]\s', prose)
    return parts[-1][-80:]


def _binds_text(values, used):
    return ', '.join(f'{u} = {_text(values[u])}' for u in sorted(used) if u in values)


def read_text(text, budget=BUDGET):
    """[(line index, Finding)] for every line of a text (the thinking before </think>, or a written solution)."""
    r = SymbolicReader(budget)
    out = []
    for i, line in enumerate(text.split('\n')):
        for f in r.feed(line):
            out.append((i, f))
    return out
