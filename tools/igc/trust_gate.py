"""trust_gate.py: the one gate every act on a certified value passes (the third outside review of 2026-11-26).

Three review rounds in a row found blockers in the paths where software certifies or writes an answer (20 findings, then 14 with 7
blockers, then 12 with 7 blockers). Patching each round did not converge, so the acts are now gated by FORM: a form of question (and
of candidate) is trusted only when an outside review round found no blocker in it AND its grammar and evaluator are small enough that
their completeness is argued below in a few lines. Every other form may still be read and judged true / false / unknown for the
record, but it can never

  - set `unique` (candidate_check.check turns it off),
  - close the thinking (--verified-candidate-close, B; --candidate-close, by the ruling of 2026-11-26),
  - write a final answer (--system-route (b), --verified-close, --exact-answer: every write passes tir4b.Rollout.final_write_ok),
  - answer at once (--system-route (a)),
  - step back on a path proved false (--wrong-path, C) or send a final answer back (--system-route (c)).

  (and since round 4, 2026-11-26: --hand-off's box is a write; the fork probe's arms act only through the gate.)

Each of those acts calls `act_allowed(act, question, value_text)` at the point of the act, and since round 4 it cannot do otherwise:
tir4b.Rollout.gate asks act_allowed and licenses one put of that act, and Rollout.inject / queue_steer refuse a put of an act kind
(ACT_KINDS below) without the licence (GateBypass); tools/igc/act_points.py classifies every site that puts, ends or queues, and
tools/test_act_points.py checks the registry against the syntax tree. The gate does not trust the readers it
guards: for a trusted form it reads the question and the candidate again with its own small parsers below, computes the answer with
Fraction, and agrees with the readers or refuses.

The registry (FORMS) names every certifying form or route with its status. A form leaves the untrusted list only when an outside review
round finds no blocker in it (master plan T22, docs/detect.md "Trusted forms"); the developer, not an agent, moves it.

The trusted forms and why each is complete
------------------------------------------
'fixed arithmetic' (route (a) and the fixed route of the candidate checker):
    question  question_read.read_exact reads it (the HEADS grammar consumes the whole text: a request phrase, ONE expression, a
              terminator, the boxed-answer format lines only), candidate_check reads it as `fixed` with the same expression, and the
              expression as written (question_read.raw_expression; a verbal form gives None and is refused) is a sentence of
              grammar A:
                  expr  := term (('+' | '-') term)*
                  term  := unary (('*' | '/' | '\\times' | '\\cdot') unary)*
                  unary := '-' unary | atom
                  atom  := NUM | '(' expr ')' | '\\frac{' expr '}{' expr '}'        (also \\dfrac, \\tfrac)
                  NUM   := 0 | [1-9][0-9]*  optionally '.' [0-9]+                (ASCII digits; no comma, no leading zero, no space)
              with spaces only between tokens and nothing between two atoms (no juxtaposition).
    complete  every sentence of A has exactly one parse (the grammar is LL(1)); its only conventions are `*`/`/` of one level read
              left to right and unary minus binding its operand: with no power, no root, no juxtaposition and no `\\div`, `-a*b`,
              `(-a)*b` and `-(a*b)` are one value, so the convention questions of the three reviews (a/bc, 6/2(1+2), -x^2, 0^0, a
              mixed number, a decimal comma, a power tower, a chained `\\div`) cannot be written in it. The value is computed here with
              Fraction (a division by zero refuses) and must equal read_exact's value, or nothing acts.
'linear equation' (the conditions route, one equation, one unknown):
    question  question_body + grammar_prose give the prose with every formula as `@` (a question written in plain text, with no `$`:
              the gate's own _plain_prose, docs/detect.md "Plain-text formulas"; it refuses a space between two operands, and
              grammar L refuses every other plain notation with two readings); the prose is one of LINEAR_PROSE (fullmatch,
              no restricting word, no format sentence, no definition, no second condition); the unknown asked (when named) is one
              letter; the condition is `L = L` in grammar L = grammar A plus one letter (not `e`, not `i`: constants in another
              reading) as an atom, and a NUM or a `\\frac` directly followed by the letter or by `(` (a coefficient), where such a
              juxtaposed product never stands right after `/` (`1/2x`: refused). Every product has a constant factor and every
              divisor is a nonzero constant, so each side is a*x + b with Fraction a, b; the equation is (a1 - a2) x = b2 - b1 with
              a1 != a2, whose one root is computed here. candidate_check must read the question the same way (conditions, asks
              `value`, one condition, the same unknown, not restricted, no format), or nothing acts.
    complete  grammar L is grammar A with one atom more and juxtaposition only where its reading is one (a coefficient before the
              letter or a bracket, never after `/`), so the argument of A carries over; degree 1 with a nonzero leading coefficient
              has exactly one root, so `unique` is a proof, not a sample.

The candidate (CANONICAL): an act reads the value text again: `$` and one `\\boxed{}` around it, for the linear equation also `x =`
before it; then one of: an integer (`0` or no leading zero, no `-0`); a terminating decimal with no trailing zero (only for a value
equal to it: a decimal never makes a path false, it may be a rounded form); a reduced fraction `p/q` or `\\frac{p}{q}` (`\\dfrac`,
`\\tfrac`), q > 1, gcd 1, the sign before it. Anything else (a double sign, a zero term, an unreduced fraction, a surd, words) acts on
nothing. Round 4 (J5): the `$` delimiters must match (`$...$`, `$$...$$`), white space is ASCII only (a no-break space reads as
nothing), a false act is refused on an integer reading of a non-integer answer (its floor, ceiling, truncation or a correct rounding,
half up or half even: "unknown", the developer's rulings of 2026-11-26; integer_readings), and a write takes the bare value (written_value), never a value still in a box (J2).
"""
import re
from fractions import Fraction
from math import floor as floor_of, gcd

# ---- the registry -------------------------------------------------------------------------------------------------------------------
# name -> (trusted, the status in words). Every form or route that certifies or acts is listed; a form not listed is untrusted.
FORMS = {
    'fixed arithmetic': (True, 'route (a) and the fixed route on grammar A (integers, decimals, + - * / \\times \\cdot, brackets, '
                               '\\frac): no blocker in round 3; complete by the argument in this module'),
    'linear equation': (True, 'the conditions route on one equation of degree 1 in one letter, grammar L, no restriction, no '
                              'function, no format sentence: no blocker in round 3; complete by the argument in this module'),
    'route (a) verbal': (False, 'H11 (round 3): commas stripped before the ambiguity check'),
    'fixed surd or power': (False, 'H5 H6a (round 3): 0^0, (-8)^{1/3}, degree sign, unreduced surd forms'),
    'fixed other': (False, 'a fixed computation outside grammar A (the candidate checker\'s own reader, \\div, functions of numbers)'),
    'function substitution': (False, 'H4 (round 3): a two-reading body substituted before the ambiguity check'),
    'value forms with surds': (False, 'H6a (round 3): unreduced surd fractions, `0 + \\sqrt{2}`, `--5` certified'),
    'named operations': (False, 'H5 (round 3): 0^0 and two-convention integers under a named operation'),
    'enumeration': (False, 'H3 (round 3): signed k-digit counts, reversed ranges'),
    'conditions (other)': (False, 'a condition that is not one linear equation (degree 2 and up, inequalities, several equations)'),
    'conditions restricted': (False, 'H1 (round 3): a restricting word dropped'),
    'all / roots': (False, 'H1 (round 3): `Enter all the <R> roots` read without its restriction'),
    'pair': (False, 'an ordered tuple: not reviewed as its own form'),
    'identity expand': (False, 'H6b (round 3): `1x^2 + 2x^1 + 1` certified'),
    'identity factor': (False, 'H6b (round 3): `1(x^2 + 1)`, `0(x + 999)` certified'),
    'identity simplify': (False, 'H6b (round 3): `x + 0`, `x + 1/x` certified'),
    'vectors': (False, 'H2 (round 3): a sign, a factor or a sum around the column dropped'),
    'closed line decomposition': (False, 'a false line of the thinking (`N = a x b`) under --wrong-path (stream_readers.'
                                         'ClosedEquationReader._wrong_path): not reviewed as its own form by an outside round'),
    'setup': (False, 'a check against the model\'s own setup never closes nor writes (developer, 2026-11-26)'),
    'program output': (True, 'PY4 (2026-12-02): a code_output question\'s own program and call, run twice in the box, the value read '
                             'by ast.literal_eval and compared by `==` (program_act_allowed). Moved by the developer, 2026-12-02 '
                             '("ก็ทำเหมือน math กับ antiloop เดิมได้ทุกประการแค่เปลี่ยนมาเป็น sandbox ไง": treat it exactly as math '
                             'and antiloop, the sandbox the computer); no outside review round has read it'),
    'not read': (False, 'no reader reads the question'),
}
TRUSTED_FORMS = frozenset(n for n, (t, _) in FORMS.items() if t)
ACTS = ('certify', 'close', 'write', 'answer_now', 'wrong_path', 'return')
_TRUE_ACTS = frozenset(('certify', 'close', 'write', 'answer_now'))   # the value is THE answer
_FALSE_ACTS = frozenset(('wrong_path', 'return'))                      # the value is proved not the answer

# ---- the act points (round 4, 2026-11-26: J1 and J2 were acts that never asked the gate) ------------------------------------------
# Every event kind whose put decides or ends the answer on a value, with the acts of the gate that may license it. tir4b.Rollout.inject
# refuses (GateBypass) a put of one of these kinds unless Rollout.gate licensed that act just before (the one chokepoint); a wrong-path
# plan handed to the channel is licensed the same way before it is queued. tools/test_act_points.py finds every put in the source and
# fails on one that is neither here nor on its allow-list of puts that claim no value of the answer (docs/detect.md, "Trusted forms").
ACT_KINDS = {
    'exact answer': ('write', 'answer_now'),        # --exact-answer, --system-route (a): software's value in the final box
    'verified close': ('write',),                   # --verified-close, --system-route (b): the model's verified value in the box
    'hand-off close': ('write',),                   # --hand-off: the model's restated value boxed, the answer ended (J1)
    'hand-off close exact': ('write',),             # --hand-off: software's exact value boxed, the answer ended (J1)
    'verified candidate close': ('close',),         # --verified-candidate-close (B): the thinking closed on a certified candidate
    'candidate close': ('close',),                  # --candidate-close: the thinking closed on a candidate repeated across the
                                                    # model's methods (the developer's ruling of 2026-11-26: it passes `close`)
    'answer returned': ('return',),                 # --system-route (c): a final answer proved false sent back with its fact
    'code answer returned': ('return',),            # --code-return (PY4d): a final answer the box proves false, sent back
    'wrong path (check)': ('wrong_path',),          # --wrong-path (C): a path proved false, stepped back on
    'wrong path (fact)': ('wrong_path',),
    'wrong path (sentence)': ('wrong_path',),
    'wrong path (silent)': ('wrong_path',),
}


class GateBypass(RuntimeError):
    """A put of an act kind (ACT_KINDS) that the gate did not license: a bug in the caller, never a state of the answer."""


class _Refuse(Exception):
    pass


# ---- grammar A and grammar L --------------------------------------------------------------------------------------------------------
_TOKEN = re.compile(r'\s*(?:(?P<num>0(?:\.[0-9]+)?|[1-9][0-9]*(?:\.[0-9]+)?)|(?P<frac>\\[dt]?frac(?![A-Za-z])\s*\{)'
                    r'|(?P<op>\\times(?![A-Za-z])|\\cdot(?![A-Za-z])|[-+*/(){}])|(?P<let>[A-Za-z])(?![A-Za-z]))')


def _tokens(text, letter_ok):
    out, k, text = [], 0, text.strip()
    while k < len(text):
        m = _TOKEN.match(text, k)
        if not m or m.end() == k:
            raise _Refuse('a character outside the grammar')
        if m.group('num') is not None:
            out.append(('num', m.group('num')))
        elif m.group('frac') is not None:
            out.append(('frac', None))
        elif m.group('op') is not None:
            op = m.group('op')
            out.append(('op', '*' if op in ('\\times', '\\cdot') else op))
        else:
            if not letter_ok:
                raise _Refuse('a letter')
            out.append(('let', m.group('let')))
        k = m.end()
    return out


class _Lin:
    """a*x + b over Fraction (a = 0 in grammar A)."""
    __slots__ = ('a', 'b')

    def __init__(self, a, b):
        self.a, self.b = Fraction(a), Fraction(b)


class _Parser:
    def __init__(self, text, letter=False):
        self.toks = _tokens(text, letter)
        self.k = 0
        self.letters = set()

    def peek(self):
        return self.toks[self.k] if self.k < len(self.toks) else (None, None)

    def take(self, kind, val=None):
        t = self.peek()
        if t[0] != kind or (val is not None and t[1] != val):
            raise _Refuse('not a sentence of the grammar')
        self.k += 1
        return t

    def whole(self):
        v = self.expr()
        if self.k != len(self.toks):
            raise _Refuse('text after the expression')
        return v

    def expr(self):
        v = self.term()
        while self.peek() in (('op', '+'), ('op', '-')):
            op = self.take('op')[1]
            w = self.term()
            v = _Lin(v.a + w.a, v.b + w.b) if op == '+' else _Lin(v.a - w.a, v.b - w.b)
        return v

    def term(self):
        v, _ = self.unary()
        while self.peek() in (('op', '*'), ('op', '/')):
            op = self.take('op')[1]
            w, juxt = self.unary()
            if op == '*':
                if v.a and w.a:
                    raise _Refuse('a product of two terms in the unknown')
                v = _Lin(v.a * w.b + w.a * v.b, v.b * w.b)
            else:
                if juxt:
                    raise _Refuse('a juxtaposed product after `/` (two readings)')
                if w.a or not w.b:
                    raise _Refuse('a divisor in the unknown, or zero')
                v = _Lin(v.a / w.b, v.b / w.b)
        return v

    def unary(self):
        if self.peek() == ('op', '-'):
            self.take('op', '-')
            v, juxt = self.unary()
            return _Lin(-v.a, -v.b), juxt
        return self.atom()

    def atom(self):
        t = self.peek()
        if t[0] == 'num':
            self.take('num')
            v, coeff = _Lin(0, Fraction(t[1])), True
        elif t[0] == 'frac':
            self.take('frac')
            n = self.expr()
            self.take('op', '}')
            self.take('op', '{')
            d = self.expr()
            self.take('op', '}')
            if n.a or d.a or not d.b:
                raise _Refuse('a fraction in the unknown, or over zero')
            v, coeff = _Lin(0, n.b / d.b), True
        elif t == ('op', '('):
            self.take('op', '(')
            v = self.expr()
            self.take('op', ')')
            coeff = False
        elif t[0] == 'let':
            self.take('let')
            if t[1] in ('e', 'i'):
                raise _Refuse('a letter that is a constant in another reading')
            self.letters.add(t[1])
            return _Lin(1, 0), False
        else:
            raise _Refuse('not a sentence of the grammar')
        nxt = self.peek()
        if coeff and (nxt[0] == 'let' or nxt == ('op', '(')):
            # a coefficient before the letter or a bracket (`2x`, `\frac{1}{2}x`, `3(x + 1)`): grammar L only
            if not self.toks or not any(k == 'let' for k, _ in self.toks):
                raise _Refuse('juxtaposition in grammar A')
            w, _ = self.atom()
            if v.a and w.a:
                raise _Refuse('a product of two terms in the unknown')
            return _Lin(v.a * w.b + w.a * v.b, v.b * w.b), True
        if nxt[0] in ('num', 'frac', 'let') or nxt == ('op', '('):
            raise _Refuse('two atoms side by side')
        return v, False


def grammar_a_value(text):
    """The value of `text` as a sentence of grammar A, or None."""
    try:
        p = _Parser(text, letter=False)
        v = p.whole()
    except (_Refuse, ZeroDivisionError, ValueError):
        return None
    return v.b if not v.a else None


def linear_root(condition):
    """(letter, root) of `L = L` in grammar L with one letter and degree 1, or None."""
    if condition.count('=') != 1 or re.search(r'[<>]|\\[lgn]e|\\neq|\\leq|\\geq', condition):
        return None
    left, right = condition.split('=')
    try:
        pl, pr = _Parser(left, letter=True), _Parser(right, letter=True)
        a, b = pl.whole(), pr.whole()
    except (_Refuse, ZeroDivisionError, ValueError):
        return None
    letters = pl.letters | pr.letters
    if len(letters) != 1 or a.a == b.a:
        return None
    return next(iter(letters)), (b.b - a.b) / (a.a - b.a)


# ---- the candidate ------------------------------------------------------------------------------------------------------------------
_INT = r'(?:0|[1-9][0-9]*)'


_WS = ' \t\r\n'   # J5 (round 4): ASCII white space only; a no-break space or any other Unicode space is not the grammar's


def _unwrap_dollars(t):
    """`t` without one pair of matched math delimiters (`$...$` or `$$...$$`) around it; None when a `$` is left unmatched (`$$$3$`,
    `$3$$`) or stands inside."""
    if not t.startswith('$'):
        return t   # not wrapped; a `$` left inside reads as no value further on
    m = re.fullmatch(r'\$\$([^$]*)\$\$|\$([^$]*)\$', t, re.S)
    if m:
        return (m.group(1) if m.group(1) is not None else m.group(2)).strip(_WS)
    return None


def written_value(value_text):
    """The bare value a write puts inside its box: `value_text` without matched `$` delimiters and one `\\boxed{}` around it (J2,
    round 4: `\\boxed{3}` is written once, never `\\boxed{\\boxed{3}}`); the text as it is when it is not wrapped that way."""
    t = str(value_text or '').strip(_WS)
    u = _unwrap_dollars(t)
    if u is None:
        return t
    m = re.fullmatch(r'\\boxed\{(.*)\}', u, re.S)
    if m:
        v = _unwrap_dollars(m.group(1).strip(_WS))
        return t if v is None else v
    return u


def canonical(value_text, letter=None):
    """(Fraction, 'int' | 'dec' | 'frac') of a candidate written in the canonical form, or None."""
    t = _unwrap_dollars(str(value_text or '').strip(_WS))
    if t is None:
        return None
    m = re.fullmatch(r'\\boxed\{(.*)\}', t, re.S)
    if m:
        t = _unwrap_dollars(m.group(1).strip(_WS))
        if t is None:
            return None
    if letter is not None:
        t = re.sub(r'^' + re.escape(letter) + r'[ \t]*=[ \t]*', '', t)
    m = re.fullmatch(r'(-?)(' + _INT + r')', t)
    if m:
        if m.group(1) and m.group(2) == '0':
            return None
        return Fraction(int(m.group(2))) * (-1 if m.group(1) else 1), 'int'
    m = re.fullmatch(r'(-?)(' + _INT + r')\.([0-9]*[1-9])', t)
    if m:
        return Fraction(m.group(2) + '.' + m.group(3)) * (-1 if m.group(1) else 1), 'dec'
    m = (re.fullmatch(r'(-?)([1-9][0-9]*)/([1-9][0-9]*)', t) or
         re.fullmatch(r'(-?)\\[dt]?frac\{([1-9][0-9]*)\}\{([1-9][0-9]*)\}', t))
    if m:
        p, q = int(m.group(2)), int(m.group(3))
        if q > 1 and gcd(p, q) == 1:
            return Fraction(p, q) * (-1 if m.group(1) else 1), 'frac'
    return None


# ---- the forms ----------------------------------------------------------------------------------------------------------------------
_ASK = r'(?:what is|what\'s|find|determine|compute|calculate)'
LINEAR_PROSE = (   # (pattern on the prose, the roles of its `@`s in order): U the unknown asked, C the one condition
    (r'solve for @:? @\.?', 'UC'),
    (r'solve @ for @\.?', 'CU'),
    (r'solve:? @\.?', 'C'),
    (r'(?:if|given that) @,? (?:then )?' + _ASK + r' (?:the value of )?@[?.]?', 'CU'),
    (_ASK + r' (?:the value of )?@ (?:if|such that|for which|given that) @[.?]?', 'UC'),
    (r'(?:find|determine) the value of @ that satisfies @\.?', 'UC'),
    (r'what value of @ satisfies @\?', 'UC'),
)


def _fixed_arithmetic(question):
    """The value when the question is in the form 'fixed arithmetic', else None."""
    from tools.igc import candidate_check as cc
    from tools.igc.question_read import raw_expression, read_exact
    try:
        got = read_exact(question)
        raw = raw_expression(question)
    except Exception:   # noqa: BLE001 - a reader that raises reads nothing
        return None
    if got is None or raw is None or not isinstance(got[1], Fraction):
        return None
    mine = grammar_a_value(raw)
    if mine is None or mine != got[1]:
        return None
    qr = cc.read_question(question)
    if qr.kind != 'fixed' or qr.expr != got[0] or qr.extra:
        return None
    return mine


_FORMAT_LINE = re.compile(r'(?i)^(?:please reason step by step,? and )?(?:give|put) (?:the|your) final answer'
                          r'(?: as a single number)? (?:in|within) \\boxed\{\}(?: at the end)?\.?$')
# the plain-text question's pieces (docs/detect.md, "Plain-text formulas"): a word (two or more letters or apostrophes, or an
# apostrophe alone) is prose; a lone letter, a number (a decimal point only between digits) and an operator are formula pieces
_PLAIN_PIECE = re.compile(r"(?P<word>[A-Za-z']{2,}|')|(?P<let>[A-Za-z])|(?P<num>[0-9]+(?:\.[0-9]+)?)|(?P<op>[-+*/^()=<>])"
                          r"|(?P<sp> +)|(?P<other>.)", re.S)


def _plain_prose(question):
    """(prose with each plain-text formula as `@`, [formulas]) for a question written with no `$`, `\\`, brace, square bracket or
    `@`; None when it is not one, or a space stands between two operands (`2 x`: a product without its sign). The gate's own reading,
    written apart from candidate_check's: a formula is a maximal run of formula pieces with single spaces between them; a run that
    is a bare number stays prose (no LINEAR_PROSE holds a digit, so it refuses)."""
    text = str(question or '').strip(_WS)
    if any(not (32 <= ord(c) < 127 or c in '\n\t\r') for c in text):
        return None
    lines = [ln.strip(' \t\r') for ln in text.split('\n')]
    lines = [ln for ln in lines if ln]
    while lines and _FORMAT_LINE.match(lines[-1]):
        lines.pop()
    if not lines or any(_FORMAT_LINE.match(ln) for ln in lines):
        return None
    body = re.sub(r'[ \t]+', ' ', ' '.join(lines))
    if re.search(r'[$\\{}\[\]@]', body):
        return None
    pieces = [(m.lastgroup, m.group()) for m in _PLAIN_PIECE.finditer(body)]
    formula = lambda k: pieces[k][0] in ('let', 'num', 'op')   # noqa: E731
    prose, segs, k = [], [], 0
    while k < len(pieces):
        if not formula(k):
            prose.append(pieces[k][1])
            k += 1
            continue
        run = [k]
        j = k + 1
        while j < len(pieces):
            if formula(j):
                run.append(j)
                j += 1
            elif pieces[j][0] == 'sp' and j + 1 < len(pieces) and formula(j + 1):
                left, right = pieces[j - 1], pieces[j + 1]
                if (left[0] in ('let', 'num') or left[1] == ')') and (right[0] in ('let', 'num') or right[1] == '('):
                    return None   # a space between two operands
                j += 1
            else:
                break
        text_run = ''.join(p[1] for p in pieces[k:j])
        if any(pieces[i][1] in '+-' and pieces[i + 1][1] in '+-' for i in range(k, j - 1)):
            return None   # two signs side by side: plus or minus written in ASCII (`+-`), or a dash (`--`)
        if all(pieces[i][0] == 'num' for i in run) and len(run) == 1:
            prose.append(text_run)   # a bare number: prose
        else:
            prose.append('@')
            segs.append(text_run)
        k = j
    if not segs:
        return None
    p = re.sub(r' +', ' ', ''.join(prose)).strip(' ').lower()
    return re.sub(r' ([.,?:])', r'\1', p), segs


def _linear_equation(question):
    """(letter, root) when the question is in the form 'linear equation', else None. A plain-text question (no `$`) is split by the
    gate's own _plain_prose; a question with `$` formulas by candidate_check's grammar_prose, as before."""
    from tools.igc import candidate_check as cc
    plain = _plain_prose(question)
    if plain is not None:
        p, segs = plain
    else:
        body = cc.question_body(str(question or '').strip(' \t\r\n'))
        if body is None or not re.search(r'[$]|\\\(|\\\[', body):
            return None   # a body with no `$` formula that the plain reading refused
        p, segs = cc.grammar_prose(body)
        if p is None:
            return None
    for pat, roles in LINEAR_PROSE:
        if not re.fullmatch(pat, p) or len(segs) != len(roles):
            continue
        cond = segs[roles.index('C')]
        got = linear_root(cond)
        if got is None:
            return None
        letter, root = got
        if 'U' in roles and segs[roles.index('U')].strip() != letter:
            return None
        qr = cc.read_question(question)
        if (qr.kind != 'conditions' or qr.asks != 'value' or qr.unknowns != (letter,) or len(qr.conditions) != 1
                or qr.restricted or qr.extra):
            return None
        return letter, root
    return None


def form_of(question):
    """The registry name of the question's form (for the record and the tests); the trusted names only through their own checks."""
    if _fixed_arithmetic(question) is not None:
        return 'fixed arithmetic'
    if _linear_equation(question) is not None:
        return 'linear equation'
    from tools.igc import candidate_check as cc
    from tools.igc.question_read import raw_expression, read_exact
    try:
        qr = cc.read_question(question)
    except Exception:   # noqa: BLE001
        return 'not read'
    try:
        got = read_exact(question)
        raw = raw_expression(question)
    except Exception:   # noqa: BLE001
        got = raw = None
    if got is not None and raw is None:   # read by question_read's verbal forms (or a DeepMind head HEADS does not hold)
        return 'route (a) verbal'
    if qr.kind == 'fixed':
        e = str(qr.expr or '')
        if (qr.extra or {}).get('formats') and 'radical' in qr.extra['formats']:
            return 'value forms with surds'
        if re.search(r'sqrt|\^|\*\*|!', e):
            return 'fixed surd or power'
        if re.search(r'(?<![A-Za-z\\])[A-Za-z]\s*\(', str(question)):
            return 'function substitution'
        return 'fixed other'
    if qr.kind == 'named':
        return 'enumeration' if re.search(r'(?i)\bhow many\b|\bthe number of\b', str(question)) else 'named operations'
    if qr.kind == 'vectors':
        return 'vectors'
    if qr.kind == 'identity':
        return 'identity ' + str((qr.extra or {}).get('verb') or 'simplify')
    if qr.kind == 'conditions':
        if (qr.extra or {}).get('setup'):
            return 'setup'
        if qr.asks == 'all':
            return 'all / roots'
        if qr.asks == 'pair':
            return 'pair'
        if qr.restricted:
            return 'conditions restricted'
        return 'conditions (other)'
    return 'not read'


def act_allowed(act, question, value_text, line_form=None):
    """(True, form) when `act` on `value_text` for `question` is in a trusted form and the gate's own reading agrees: for a true act
    (certify, close, write, answer_now) the candidate is THE answer in the canonical form; for a false act (wrong_path, return) the
    candidate is an integer or a reduced fraction, in the canonical form, that is not the answer. Else (False, why).
    `line_form`: the act is on a line of the thinking, not on a candidate answer (`closed line decomposition`): the line's form is
    looked up in the registry instead of the question's."""
    if act not in ACTS:
        raise ValueError(f'unknown act: {act}')
    if line_form is not None:
        trusted = FORMS.get(line_form, (False, ''))[0]
        return (True, line_form) if trusted else (False, 'untrusted form: ' + line_form)
    if not question:
        return False, 'no question'
    answer, letter, form = None, None, None
    v = _fixed_arithmetic(question)
    if v is not None:
        answer, form = v, 'fixed arithmetic'
    elif act != 'answer_now':
        got = _linear_equation(question)
        if got is not None:
            letter, answer = got
            form = 'linear equation'
    if form is None:
        f = _safe_form(question)
        return False, ("answering at once is for the form 'fixed arithmetic' only: " if f in TRUSTED_FORMS else 'untrusted form: ') + f
    if form not in TRUSTED_FORMS:
        return False, 'untrusted form: ' + form
    if act in ('write', 'answer_now') and re.search(r'\\boxed|\$', str(value_text or '')):
        # J2 (round 4): a write puts the value inside its own box, so the value written is the bare value, never a box or a math
        # delimiter (`\boxed{\boxed{3}}`); written_value() takes them off before the gate is asked
        return False, 'a written value is the bare value (no box, no `$`)'
    cand = canonical(value_text, letter)
    if cand is None:
        return False, 'the candidate is not written in the canonical form'
    val, kind = cand
    if act in _TRUE_ACTS:
        return (True, form) if val == answer else (False, 'the candidate is not the answer')
    if kind == 'dec':
        return False, 'a decimal never makes a path false (it may be a rounded form)'
    if kind == 'int' and answer.denominator != 1 and val in integer_readings(answer):
        # J5 (round 4) widened by the developer's ruling of 2026-11-26: an integer equal to the floor, the ceiling, the truncation
        # or a correct rounding (half up, half even) of a non-integer answer is "unknown", never false
        return False, 'a correctly rounded integer or an integer part of the answer never makes a path false (unknown)'
    return (True, form) if val != answer else (False, 'the candidate is the answer')


def integer_readings(value):
    """The integers a non-integer `value` (Fraction) may be written as without being false (the developer's ruling, 2026-11-26):
    its floor, its ceiling, its truncation toward zero, and its rounding half up and half even. Every one of them is the floor or
    the ceiling (a non-integer lies strictly between the two, and each rule picks one of its two neighbours), so the set is
    {floor, ceiling}; the rules are computed one by one anyway, so the set says what it holds."""
    value = Fraction(value)
    if value.denominator == 1:
        return frozenset()
    floor = value.numerator // value.denominator
    ceil = -((-value.numerator) // value.denominator)
    trunc = int(value)
    half_up = floor_of(value + Fraction(1, 2))                                   # toward +infinity at a half
    half_away = -floor_of(-value + Fraction(1, 2)) if value < 0 else half_up     # half up read as away from zero
    half_even = round(value)                                                      # Fraction.__round__: half to even
    return frozenset(Fraction(n) for n in (floor, ceil, trunc, half_up, half_away, half_even))


def _safe_form(question):
    try:
        return form_of(question)
    except Exception:   # noqa: BLE001
        return 'not read'


# ---- the form `program output` (modules master plan PY4, 2026-12-02) ----------------------------------------------------------------
# A code_output question (CRUXEval-O's prompt) gives one program and one call: its output is one fixed computation, and CPython in the
# box is its evaluator (tools/igc/code_check.py). The gate re-reads by its own path: the program and the input cut from the question
# with its own pattern, PY1's static refusal check run again, the box record matched to that program and input and usable (both runs
# ok, one repr, not cut, a literal that reads back to itself), the candidate read by ast.literal_eval only and compared by `==` (the
# set's own score). Trusted in FORMS since the developer moved it (2026-12-02); while untrusted every act is refused.

_PY_BLOCK = re.compile(r'\[PYTHON\]\n((?:(?!\[PYTHON\]).)*)\nassert f\(([^\n]*)\) == \?\?\n\[/PYTHON\]\n\[ANSWER\]\n?\Z', re.S)


def program_act_allowed(act, question, value_text, record):
    """(True, 'program output') when `act` (close, write, answer_now, return) on `value_text` is allowed for the code_output
    `question` whose box record is `record`; else (False, why). `return` (PY4d, --code-return: a final answer sent back to the
    thinking with its fact) is licensed only on a literal that is not the box value by `==` (an exact check: a reply with no literal
    is unknown, never false); `wrong_path` (a path-false line in the thinking) is never licensed on this form: a stated value that
    differs in the thinking is answered by the box value steered (a value, not an act)."""
    import ast as _ast
    if act not in ACTS:
        raise ValueError(f'unknown act: {act}')
    if not FORMS['program output'][0]:
        return False, 'untrusted form: program output'
    if act == 'wrong_path':
        return False, 'no path-false act on the form program output'
    m = _PY_BLOCK.search(str(question or ''))
    if not m:
        return False, 'not read: no program and call in the question'
    code, call_input = m.group(1), m.group(2)
    if not record or record.get('code') != code or record.get('input') != call_input:
        return False, "the box record is not this question's program"
    from scripts.pc.py1_oracle import refusals
    if refusals(code, call_input):
        return False, 'the program is refused (static check)'
    if record.get('status') != 'ok' or record.get('runs', 0) < 2 or not isinstance(record.get('value_repr'), str):
        return False, 'no usable box value'

    def lit(text):
        try:
            return True, _ast.literal_eval(str(text).strip())
        except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
            return False, None
    ok, box = lit(record['value_repr'])
    if not ok:
        return False, 'the box value is no literal'
    if act in ('write', 'answer_now') and str(value_text).strip() != record['value_repr']:
        return False, "a written value is the box value's repr itself"
    ok, cand = lit(value_text)
    if not ok:
        return False, 'the candidate is no literal'
    try:
        same = bool(box == cand)
    except (RecursionError, MemoryError):
        same = False
    if act in _FALSE_ACTS:   # `return`: the answer's value proved not the box value
        return (True, 'program output') if not same else (False, 'the candidate is the box value')
    return (True, 'program output') if same else (False, 'the candidate is not the box value')
