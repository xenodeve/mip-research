"""question_read.py: the computation a question states, read by software before the model starts (MIP catch point 1, #298).

pc4-whole lost 4 of 160 DeepMind rows because the model copied the question's numbers wrong, then the software computed exactly what
it wrote. Reading the question itself removes that step. A question gives either an expression (`What is 20*(-8)/(-60)*329?`) or the
English for one (`Subtract 3 from 7`, `What is 3 less than 7?`, `the product of 2 and 5`).

The grammar (the second review of 2026-11-26, G1 G6 G14: the acceptance closed by construction). A question is read only when this
grammar consumes ALL of its text; nothing is stripped, skipped or ignored, and a character no part below names refuses the read:

    question    := line ( NL+ format_line )*        format_line: FORMAT_LINE, the answer-format lines (no other line may follow)
    line        := [greeting] [head] body [tail] [ask_eq] [terminator]        (a space: one or more ASCII spaces or tabs)
                 | [greeting] what_head body what_tail [terminator]
    greeting    := `hi` | `hey` | `hello`, then `,` or nothing
    head        := one request phrase of HEADS: each asks for the value of what follows, and nothing else
    what_head   := one phrase of HEADS_WHAT (`tell me what`, `I want to know what`), what_tail := ` is` | ` equals` | ` is equal to`
    body        := `$` expression `$` | `$$` expression `$$` | expression | verbal
                   (an expression with no `$` is plain text: also refused there, a power tower `2^3^2` and a unary minus before a
                   power `-2^2`, power_two_readings; docs/detect.md "Plain-text formulas")
    expression  := tokens of _ETOK only: ASCII digits (three-digit groups after a comma; a decimal point), + - * / ^ ** ( ) [ ] { }
                   × ÷ −, `!` after a number or a closing bracket (never at the end of the expression, where it may be the sentence's
                   own mark; never twice in a row), `\\times \\cdot \\div \\frac \\dfrac \\tfrac` (`\\frac` then `{`), `\\sqrt` (then `{`
                   or `[`), `\\left` `\\right` (then a bracket), `sqrt(`, spaces between tokens; two numbers side by side, and a number right after a closing bracket or a `!`, are refused
    verbal      := one form of VERBAL (fullmatch), its numbers NUM
    tail        := ` for me` | `, please` | ` please`
    ask_eq      := ` = ?` | `=?` | ` =` (spaces optional)
    terminator  := `?` | `.`        (`!` is never a terminator: after an expression it is a factorial, and at its end it is refused)

Refused by construction, with no list of bad words: any word outside the head and tail phrases (`one`, `round`, `binary`, `how many`,
`is there`, a variable, a second sentence), any line other than the format lines, LaTeX spacing (`\\,` `\\;` `\\:` `\\!` `\\ ` `\\quad`:
a space inside a number, or a mixed number `2\\,\\frac12`), a letter or a command not named above, a unicode digit or look-alike (the
grammar is ASCII but for `× ÷ −`), a `!` that ends the expression, two `!` in a row (`3!!`: a double factorial or (3!)!).

`read(question)` -> (expression in plain notation, exact rational value) or None, with the heads of LEAD or none (DeepMind's own
wordings); `read_exact(question)` the same grammar with every head of HEADS, and exact square roots.
"""
import re
from fractions import Fraction

from tools.igc.mathexpr import evaluate

_A = re.A | re.I
# a number as a question writes it: ASCII digits, or digits in valid three-digit groups (`1,234,567`), a decimal point after either.
# A comma anywhere else (`3,14`: a decimal comma in much of the world) matches no pattern, so the question is not read (R3, 2026-11-26);
# a number in valid groups matches so that _verbal can refuse it (`1,234`: 1234 or 1.234; H11, 2026-11-26).
NUM = r'(-?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?)'
LEAD = r'(?:what is|what\'s|calculate|compute|evaluate|work out|find|determine|give)(?: the value of)?'
# (pattern, the expression it means); a and b are the first and second number as written
VERBAL = [
    (rf'(?:the )?product of {NUM} and {NUM}', '({a})*({b})'),
    (rf'multiply {NUM} (?:and|by) {NUM}', '({a})*({b})'),
    (rf'{NUM} (?:times|multiplied by) {NUM}', '({a})*({b})'),
    (rf'divide {NUM} by {NUM}', '({a})/({b})'),
    (rf'{NUM} divided by {NUM}', '({a})/({b})'),
    (rf'(?:the )?(?:sum|total) of {NUM} and {NUM}', '({a})+({b})'),
    (rf'(?:sum|add|put together|combine) {NUM} and {NUM}', '({a})+({b})'),
    (rf'add {NUM} to {NUM}', '({b})+({a})'),
    (rf'{NUM} plus {NUM}', '({a})+({b})'),
    (rf'{NUM} more than {NUM}', '({b})+({a})'),
    (rf'subtract {NUM} from {NUM}', '({b})-({a})'),
    (rf'take {NUM} (?:away )?from {NUM}', '({b})-({a})'),
    (rf'{NUM} take away {NUM}', '({a})-({b})'),
    (rf'(?:the )?distance between {NUM} and {NUM}', '|({a})-({b})|'),
    (rf'{NUM} less than {NUM}', '({b})-({a})'),
    (rf'{NUM} minus {NUM}', '({a})-({b})'),
]
# `the difference between a and b` is not read: a - b (DeepMind's convention) or |a - b| (the common reading) are both in use (R4,
# 2026-11-26), and no value is true under both when a < b.

# The lines a question may carry after it that only say where and how the final answer is written (the row files' suffixes,
# scripts/a100/frozen_rows.py SUFFIX and SUFFIX_ANY, and the model card's math prompt, tir4b.MATH_TAIL): they ask for no other value.
# Any other line may change what is asked (`Round ...`, `Then multiply by 3`, `as a mixed number`), so the question is not read (R1).
FORMAT_LINE = re.compile(r'(?i)^(?:please reason step by step, and )?(?:give|put) (?:the|your) final answer'
                         r'(?: as a single number)? (?:in|within) \\boxed\{\}(?: at the end)?\.?$')

# The request phrases (the grammar's `head`): English request grammar, each asking for the value of what follows and nothing else;
# written from the grammar of asking, not from any set's rows. A phrase that asks for something else (`how many`, `is there`, `the
# number of`, `true or false`, `which is larger`, `round`) is simply not here, so it is refused.
_VERB = r'(?:calculate|compute|evaluate|work out|figure out|find|determine|simplify)'
_OF = r'(?: the (?:value|result) of)?'
HEADS = (
    rf"(?:what is|what's|whats|how much is){_OF}",
    rf"(?:please )?{_VERB}{_OF}:?",
    rf"(?:can|could|would|will) you (?:please )?{_VERB}{_OF}",
    r"(?:(?:can|could|would|will) you (?:please )?|please )?(?:give|tell|show) me the (?:value|result) of",
    r"i (?:need|want) (?:to know )?the (?:value|result) of",
    r"what do (?:you|i|we) get (?:when|if) (?:you|i|we) (?:calculate|compute|evaluate|work out|simplify)",
    r"quick one:",
)
# the heads whose sentence ends with a verb after the expression (`tell me what 2 + 3 is`)
HEADS_WHAT = (r"(?:(?:can|could|would|will) you (?:please )?|please )?tell me what", r"i (?:need|want) to know what")
_GREETING = r'(?:(?:hi|hey|hello),? )?'
_TAIL = r'(?: for me)?(?:,? please)?'
_ASK_EQ = r'(?: ?= ?\??)?'
_TERM = r'[?.]?'

# the tokens of an expression (the grammar's `expression`); a character no token names refuses the read
_ETOK = re.compile(r'(?P<num>[0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]+)?(?![0-9])|[0-9]+(?:\.[0-9]+)?|\.[0-9]+)'
                   r'|(?P<op>\*\*|[-+*/^()\[\]{}×÷−])|(?P<fact>!)'
                   r'|(?P<cmd>\\(?:times|cdot|div|[dt]?frac|sqrt|left|right)(?![A-Za-z]))|(?P<sqrt>sqrt(?=\())|(?P<sp> )', re.A)


def expression_refusal(body):
    """Why the text is not one expression of the grammar, or None when every character is a token of it."""
    if not body or not body.strip(' '):
        return 'no expression'
    toks, i = [], 0
    while i < len(body):
        m = _ETOK.match(body, i)
        if not m:
            return f'a character the grammar does not name: {body[i]!r}'
        if m.lastgroup != 'sp':
            toks.append((m.lastgroup, m.group(), m.end()))
        i = m.end()
    for j, (kind, text, end) in enumerate(toks):
        prev = toks[j - 1] if j else None
        if kind == 'num' and prev is not None and prev[0] == 'num':
            return 'two numbers side by side'
        if kind == 'num' and prev is not None and (prev[0] == 'fact' or prev[1] in ')]}'):
            return 'a number right after a bracket or a factorial (`(a)b`, `3!4`: a product written without its sign)'
        if kind == 'fact':
            if prev is None or not (prev[0] == 'num' or prev[1] in ')]}'):
                return 'a `!` that follows no number or bracket'
            if j == len(toks) - 1:
                return 'a `!` at the end of the expression: a factorial or the sentence\'s own mark'
            if toks[j + 1][0] == 'fact':
                return 'two `!` in a row'
        if kind == 'cmd':
            nxt = body[end:end + 1]
            if text == r'\sqrt' and nxt not in ('{', '['):
                return 'a root without braces'
            if text in (r'\left', r'\right') and nxt not in ('(', ')', '[', ']'):
                return '`\\left` or `\\right` before something that is not a bracket'
            if text.endswith('frac') and nxt != '{':
                return 'a fraction without braces'
    return None


def _clean(text):
    """The question's one line, without the answer-format lines after it (FORMAT_LINE); None when another line is there. Runs of
    ASCII spaces and tabs are one space; any other character stays and is judged by the grammar."""
    lines = [ln.strip(' \t\r') for ln in str(text or '').strip(' \t\r\n').split('\n')]
    lines = [ln for ln in lines if ln]
    if not lines or any(not FORMAT_LINE.match(ln) for ln in lines[1:]):
        return None
    return re.sub(r'[ \t]+', ' ', lines[0])


def two_readings(expr):
    """A notation in a question's (or a line's) expression that the evaluators would read one way although it has two readings, which
    tools.igc.ambiguity does not fork on: a digit before a fraction, with nothing between but spaces, braces or LaTeX spacing
    (`1\\frac{1}{2}`, `2\\,\\frac{1}{2}`: the mixed number 3/2 or the product 1/2; R2, G6), and a minus sign before a fraction that is
    raised to a power (`-\\frac{1}{2}^2`: -(1/2)^2 or (-1/2)^2, refused as `-1^2` is). `$` signs are read through (G6)."""
    expr = expr.replace('$', ' ')
    if re.search(r'[0-9](?:\s|\{|\\[,;:! ]|\\q?quad(?![A-Za-z])|~)*\\[dt]?frac(?![A-Za-z])', expr):
        return 'a digit before a fraction: a mixed number or a product'
    if re.search(r'(?:^|[-+*/^(=]|\\times|\\cdot|\\div)\s*-\s*\\[dt]?frac\s*\{[^{}]*\}\s*\{[^{}]*\}\s*\^', expr.strip()):
        return 'a minus sign before a fraction raised to a power'
    return None


def _parse_line(question, heads, accept):
    """accept(body) for the first split of the whole question by the grammar (with one of `heads`, or none) whose body `accept`
    takes (not None), else None."""
    q = _clean(question)
    if q is None:
        return None
    pats = [rf'{_GREETING}(?:(?:{"|".join(heads)}) )?(?P<body>.+?){_TAIL}{_ASK_EQ}{_TERM}']
    if heads is HEADS:
        pats.append(rf'{_GREETING}(?:{"|".join(HEADS_WHAT)}) (?P<body>.+?) (?:is|equals|is equal to){_TERM}')
    for pat in pats:
        m = re.fullmatch(pat, q, flags=_A)
        if m:
            got = accept(m.group('body'))
            if got is not None:
                return got
    return None


def _body_expression(body):
    """The expression of a body (`$...$` unwrapped) when it is one under the grammar, else None."""
    m = re.fullmatch(r'\$\$([^$]+)\$\$|\$([^$]+)\$', body)
    if m:
        body = (m.group(1) or m.group(2)).strip(' ')
    elif '$' in body:
        return None
    if expression_refusal(body) or two_readings(body):
        return None
    if re.search('[-+−][-+−]', body):
        return None   # two signs side by side, plain or inside `$`: `+-` is plus or minus written in ASCII, `--` a dash (`4 - -1`,
                      # with its space, is still read); found by the plain-text grammar's work, 2026-11-26
    if not m and power_two_readings(body):
        return None   # plain text: a power with two readings
    return body


def power_two_readings(body):
    """A plain-text expression's power with two readings (docs/detect.md, "Plain-text formulas"), or None: a tower (`2^3^2`,
    `2**3**2`: right or left association) or a unary minus before a power (`-2^2`, `-(3)^2`: the minus of the power or the power of
    the negative). Read over the grammar's own tokens (_ETOK); `$` formulas keep their rules as they were."""
    toks = []
    for t in _ETOK.finditer(body):
        if t.lastgroup == 'sp':
            continue
        g = t.group()
        toks.append('^' if g == '**' else '-' if g == '−' else g)

    def end_of_atom(k):
        while k < len(toks) and toks[k] == 'sqrt':
            k += 1
        if k >= len(toks):
            return None
        if toks[k] in ('(', '[', '{'):
            depth = 0
            for j in range(k, len(toks)):
                depth += 1 if toks[j] in ('(', '[', '{') else -1 if toks[j] in (')', ']', '}') else 0
                if depth == 0:
                    k = j + 1
                    break
            else:
                return None
        elif toks[k][0].isdigit() or toks[k][0] == '.':
            k += 1
        else:
            return None
        while k < len(toks) and toks[k] == '!':
            k += 1
        return k

    for k, t in enumerate(toks):
        if t == '^':
            j = k + 1
            while j < len(toks) and toks[j] in ('-', '+'):
                j += 1
            e = end_of_atom(j)
            if e is not None and e < len(toks) and toks[e] == '^':
                return 'a power tower'
        if t == '-' and (k == 0 or toks[k - 1] in ('+', '-', '*', '/', '^', '(', '[', '{', '×', '÷')):
            e = end_of_atom(k + 1)
            if e is not None and e < len(toks) and toks[e] == '^':
                return 'a unary minus before a power'
    return None


def _verbal(body):
    """The expression a VERBAL form means, or None. A number written with a comma (`1,234 times 2`) is not read: the comma is a group
    separator or a decimal comma (`1,234` is 1234 or 1.234), the same two readings for which tools.igc.ambiguity refuses `1,234 * 2`
    in the symbolic form, so the verbal form is refused exactly as the symbolic one (the third review of 2026-11-26, H11; R3 refused
    the comma that is no three-digit group)."""
    for pattern, form in VERBAL:
        m = re.fullmatch(pattern, body, flags=_A)
        if m:
            if any(',' in x for x in m.groups()):
                return None
            a, b = m.groups()
            return form.format(a=a, b=b)
    return None


def read(question):
    return _parse_line(question, (LEAD,), _read_body)


def _read_body(body):
    expr = _verbal(body)
    if expr is not None:
        value = evaluate(expr)
        return (expr, value) if value is not None else None
    expr = _body_expression(body)
    if expr is None or '\\' in expr or 'sqrt' in expr:
        return None
    value = evaluate(expr)
    return (expr, value) if value is not None and re.search(r'[-+*/×÷^−!]', expr.lstrip('-')) else None


# for the readers of a line in the thinking (stream_readers) and of a quotation: LaTeX arithmetic to the plain notation
_LATEX = [(r'\\(?:times|cdot|ast)\b', '*'), (r'\\div\b', '/'), (r'\\(?:left|right)\b', ''), (r'\\[,;!: ]', ''), (r'\$', ''),
          (r'\\[dt]?frac\b', r'\\frac')]


def _plain(expr):
    """LaTeX arithmetic to the plain notation the evaluators read: `\\times` `\\cdot` -> `*`, `\\div` -> `/`, `\\frac{a}{b}` -> `((a)/(b))`;
    `\\sqrt{n}` and `^{k}` stay (exactexpr reads them)."""
    for pattern, rep in _LATEX:
        expr = re.sub(pattern, rep, expr)
    frac = re.compile(r'\\frac\{([^{}]*)\}\{([^{}]*)\}')
    while frac.search(expr):
        expr = frac.sub(r'((\1)/(\2))', expr)
    return expr.strip()


def _one_expression(question):
    """The expression in plain notation when the grammar consumes the whole question as a request (any head of HEADS) around one
    expression, else None."""
    raw = raw_expression(question)
    if raw is None:
        return None
    expr = _plain(raw)
    if not re.search(r'[-+*/^×÷−!]|sqrt', expr.lstrip('-')):
        return None
    return expr


def raw_expression(question):
    """The expression as the question writes it (LaTeX kept, `$` removed) when the grammar reads the question as a request around
    one expression, for a notation check before any conversion (G6), or None."""
    return _parse_line(question, HEADS, lambda body: None if _verbal(body) is not None else _body_expression(body))


def read_exact(question):
    """As read, and also any question that asks for one expression's value in a request wording of the grammar (HEADS), LaTeX
    included. Computed exactly by mathexpr, else exactexpr (square roots): (expression, Fraction or exactexpr.Value) or None. A Value
    only when the result is not rational; pi, a variable, or any word the grammar does not name reads nothing."""
    got = read(question)
    if got is not None:
        return got
    body = _one_expression(question)
    if body is None:
        return None
    value = evaluate(body)
    if value is not None:
        return (body, Fraction(value))
    from tools.igc.exactexpr import NotExact, evaluate as exact
    try:
        value = exact(body)
    except (NotExact, ArithmeticError, ValueError, OverflowError, RecursionError, KeyError, IndexError, TypeError):
        return None
    if value is None or value.has_pi():
        return None
    rational = value.rational()
    return (body, rational if rational is not None else value)


def as_answer(value):
    """The value as DeepMind spells it: an integer, a terminating decimal, or a reduced fraction."""
    from tools.igc.tir4b import spelled
    return spelled(Fraction(value))
