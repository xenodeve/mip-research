"""Scoring for the published few-shot protocols. MATH: the extraction and normalization of Lewkowycz et al. 2022, appendix D.
BBH: the text after `the answer is`, as the CoT exemplars end. Strings are compared after normalizing: the harness's sympy fallback is not
used, so a right answer in another form counts wrong here and MATH is a lower bound."""
import re
from fractions import Fraction

SUBSTITUTIONS = [('an ', ''), ('a ', ''), ('.$', '$'), ('\\$', ''), (r'\ ', ''), (' ', ''), ('mbox', 'text'), (',\\text{and}', ','),
                 ('\\text{and}', ','), ('\\text{m}', '\\text{}')]
REMOVED = ['square', 'ways', 'integers', 'dollars', 'mph', 'inches', 'ft', 'hours', 'km', 'units', '\\ldots', 'sue', 'points', 'feet', 'minutes',
           'digits', 'cents', 'degrees', 'cm', 'gm', 'pounds', 'meters', 'meals', 'edges', 'students', 'childrentickets', 'multiples',
           '\\text{s}', '\\text{.}', '\\text{\ns}', '\\text{}^2', '\\text{}^3', '\\text{\n}', '\\text{}', r'\mathrm{th}', r'^\circ', r'^{\circ}',
           r'\;', r',\!', '{,}', '"', '\\dots']


# A name that labels a value: `x`, `\theta`, `AB`, `a_1`, `x_{1}`, `f'`, `\mathbf{v}`, `\text{Total}`, `f(x)`, `f^{-1}(x)`, `(x, y)`.
_ATOM = r"(?:[A-Za-z]|\\[A-Za-z]+(?:\{[A-Za-z ]+\})?)"
_NAME = rf"{_ATOM}(?:\s*{_ATOM})*(?:_(?:\{{[^{{}}=]*\}}|\w))?'*(?:\^\{{-1\}})?"
_LABEL = re.compile(rf"{_NAME}(?:\(\s*{_NAME}(?:\s*,\s*{_NAME})*\s*\))?|\(\s*{_NAME}(?:\s*,\s*{_NAME})*\s*\)")


def _has_variable(text):
    """A letter outside a command's name and outside \\text{...}: `5x - 7y` has one, `\\sqrt{2}\\cdot 3` and `5\\text{ cm}` have none."""
    text = re.sub(r'\\(?:text|mbox|mathrm|textbf)\{[^{}]*\}', '', text)
    return bool(re.search(r'[A-Za-z]', re.sub(r'\\[A-Za-z]+', '', text)))


def _right_of_label(answer):
    """The answer with every leading `name =` dropped, then reduced to its last side unless it is an equation among variables.

    `x = 5` answers 5 and `y = 2x + 3` answers 2x + 3: a name on the left labels the value on the right (gold and answer both lose it, so
    they still meet). `2 + 3 = 5` and `x = 2 + 3 = 5` end in their value. But `5x - 7y + 11z + 4 = 0` (a plane), `x^2 + y^2 = 4`: the
    left side is an expression in variables, not a name, so the equation itself is the answer and is kept whole; its right side alone
    says nothing (stdmath-0d9f1bfd was reduced to `0`, ERRATA MR-56). Lewkowycz et al. took the last side of every `=`."""
    parts = answer.split('=')
    while len(parts) > 1 and _LABEL.fullmatch(parts[0].replace('$', '').strip()):
        parts.pop(0)
    if len(parts) > 1 and any(_has_variable(p) for p in parts[:-1]):
        return '='.join(parts)
    return parts[-1]


def _tex_argument(s, k):
    """The argument TeX reads at s[k] (spaces skipped): a braced group's content, a command, or one character; (None, k) if none."""
    while k < len(s) and s[k] == ' ':
        k += 1
    if k >= len(s) or s[k] in '}^_':
        return None, k
    if s[k] == '{':
        depth = 0
        for j in range(k, len(s)):
            depth += (s[j] == '{') - (s[j] == '}')
            if depth == 0:
                return s[k + 1:j], j + 1
        return None, k
    m = re.match(r'\\[A-Za-z]+', s[k:])
    if m:
        return m.group(), k + m.end()
    return s[k], k + 1


def _brace_frac(s):
    """Every `frac` with both arguments braced: TeX reads a bare token as the argument, so `\\frac9{19}`, `\\frac12`, `\\frac{9}5` and
    `\\frac\\pi2` are `\\frac{9}{19}`, `\\frac{1}{2}`, `\\frac{9}{5}`, `\\frac{\\pi}{2}`. (Lewkowycz et al.'s `frac(.)(.)` rule read only
    two bare characters, so `\\frac9{19}` became `\\frac{9}{{}19}`, ERRATA MR-56.)"""
    out, i = [], 0
    while True:
        j = s.find('frac', i)
        if j < 0:
            return ''.join(out) + s[i:]
        k = j + len('frac')
        first, k1 = _tex_argument(s, k)
        second, k2 = _tex_argument(s, k1) if first is not None else (None, k1)
        if second is None:
            out.append(s[i:k])
            i = k
            continue
        out.append(s[i:k] + '{' + _brace_frac(first) + '}{' + _brace_frac(second) + '}')   # a frac inside an argument too
        i = k2


def equation_side(got, want):
    """`got` reduced to its last side when it is an equation and `want` is not: `a + b = 7` answers a question whose gold is 7 (the
    gold says what kind of answer was asked), while against an equation gold the whole equation must agree."""
    if '=' in got and '=' not in want:
        return got.split('=')[-1]
    return got


def normalize_math(answer):
    answer = _right_of_label(answer)
    # Same value, other spelling: the harness leaves these to sympy, which is not used here.
    for spelling in ('tfrac', 'dfrac', 'cfrac'):
        answer = answer.replace(spelling, 'frac')
    answer = answer.replace('\\left', '').replace('\\right', '').replace('\\!', '').replace('\\%', '').replace('%', '')
    answer = re.sub(r'(frac\{[^{}]*\})([^{\s])', r'\1{\2}', answer)
    for word in REMOVED:
        if word.isalpha():
            answer = re.sub(rf'(?<!\\)\b{word}\b', '', answer)
    for before, after in SUBSTITUTIONS:
        answer = answer.replace(before, after)
    for word in REMOVED:
        if word.isalpha():
            parts = re.split(r'(\\[a-zA-Z]+)', answer)
            for i in range(0, len(parts), 2):
                parts[i] = parts[i].replace(word, '')
            answer = ''.join(parts)
        else:
            answer = answer.replace(word, '')
    answer = re.sub(r'(.*?)(\$)(.*?)(\$)(.*)', '$\\3$', answer)
    answer = re.sub(r'(\\text\{)(.*?)(\})', '\\2', answer)
    answer = re.sub(r'(\\textbf\{)(.*?)(\})', '\\2', answer)
    answer = re.sub(r'(\\overline\{)(.*?)(\})', '\\2', answer)
    answer = re.sub(r'(\\boxed\{)(.*)(\})', '\\2', answer)
    answer = _brace_frac(answer)
    answer = re.sub(r'(sqrt)(\[[^\]]*\])(\w)', '\\1\\2{\\3}', answer)
    answer = re.sub(r'(sqrt)(?!\[)([^{])', 'sqrt{\\2}', answer)
    answer = answer.replace('$', '')
    if re.fullmatch(r'-?\d{1,3}(,\d{3})+', answer):
        answer = answer.replace(',', '')
    return answer


def last_boxed(solution):
    """The gold answer of a MATH row: the content of its last \\boxed."""
    if '\\boxed ' in solution:
        return solution.split('\\boxed ')[-1].split('$')[0]
    start = solution.rfind('\\boxed')
    if start < 0:
        start = solution.rfind('\\fbox')
    if start < 0:
        return None
    depth = 0
    for i in range(start, len(solution)):
        depth += (solution[i] == '{') - (solution[i] == '}')
        if solution[i] == '}' and depth == 0:
            return solution[solution.index('{', start) + 1:i]
    return None


def reply(text):
    """Nothing when the thinking never closed: a guess in a cut-off reasoning is not an answer, as in final_number."""
    parts = text.rsplit('</think>', 1)
    return parts[1].replace('<|im_end|>', '') if len(parts) == 2 else ''


def _boxes(line):
    """The contents of every \\boxed{...} on a line, braces matched."""
    out, i = [], line.find('\\boxed{')
    while i >= 0:
        depth, j = 0, i + len('\\boxed')
        for j in range(i + len('\\boxed'), len(line)):
            depth += (line[j] == '{') - (line[j] == '}')
            if depth == 0:
                break
        out.append(line[i + len('\\boxed{'):j])
        i = line.find('\\boxed{', j)
    return out


def _stated(said):
    """The reply without the lines whose box was asked about (`$\\boxed{70468}$? No, dividend is negative.`, #24): a box followed on its
    line by `?` is a question, not the answer. None when the last line with a box holds two different values (`\\boxed{275}$ or
    $\\boxed{-275}$`, round 9 dm_mul_div_longer-5942#1): a hedge is no answer."""
    lines = [x for x in said.split('\n') if not re.search(r'\\boxed\{.*\}\s*\$*\s*\?', x)]
    boxed = [x for x in lines if '\\boxed{' in x]
    if boxed and len({b.replace(' ', '') for b in _boxes(boxed[-1])}) > 1:
        return None
    return '\n'.join(lines)


def math_answer(text):
    # The base model copies the exemplars' `I hope it is correct.`; a post-trained model stops at the answer.
    said = _stated(reply(text))
    if said is None:
        return None
    found = re.search(r'[Tt]he final answer is(.*?)(?:\.\s*I hope it is correct|\.?\s*(?:\n|$))', said, re.S)
    boxed = last_boxed(said)   # a reply with the thinking on ends in a box, not in the exemplars' sentence
    # Whichever comes later is the answer: `the final answer is negative.` above `\boxed{-3387650}` was read as `negative` (#307,
    # dm_div_big-6241). `The final answer is:` with the value on the next line captured only `:` (dmx_div_big-1649).
    if found and found.group(1).strip().lstrip(':').strip() and (boxed is None or found.start() > said.rfind('\\boxed')):
        return found.group(1).strip().lstrip(':').strip()
    if boxed is not None:
        return boxed
    # No box, when the prompt asked for none (m5o/m5t, #288): the last bold answer, else the last displayed line
    bold = re.findall(r'\*\*\s*\$?\\?\(?\s*([^*]+?)\s*\\?\)?\$?\s*\*\*', said)
    if bold:
        return bold[-1].rstrip('.')
    shown = re.findall(r'\\\[(.*?)\\\]|\$\$(.*?)\$\$', said, re.S)
    if shown:
        last = next(x for x in shown[-1] if x).strip()
        return last.splitlines()[-1].strip().rstrip('.,') if last else None
    return None


def math_value(answer):
    """The number a normalized answer spells, as a Fraction, or None: `\\frac{5}{2}`, `-\\frac{3}{4}`, `5/2`, `2.5`."""
    s = answer.strip()
    if s.startswith('{') and s.endswith('}') and s.count('{') == 1:
        s = s[1:-1]
    sign = -1 if s.startswith('-') else 1
    s = s.lstrip('-')
    m = re.fullmatch(r'\\frac\{(-?\d+(?:\.\d+)?)\}\{(-?\d+(?:\.\d+)?)\}', s) or re.fullmatch(r'(-?\d+(?:\.\d+)?)/(-?\d+(?:\.\d+)?)', s)
    try:
        if m:
            return sign * Fraction(m.group(1)) / Fraction(m.group(2))
        if re.fullmatch(r'\d+(?:\.\d+)?', s):
            return sign * Fraction(s)
    except (ValueError, ZeroDivisionError):
        return None
    return None


def evaluate_any(text):
    """An exact value of a short expression, or None."""
    from tools.igc.mathexpr import evaluate
    try:
        return evaluate(text.replace(' ', ''))
    except Exception:
        return None


_DECIMAL = re.compile(r'(-?)(\d+)\.(\d+)(?:\s*(?:\.\.\.|\\ldots|\\dots|…))?')
FORM_NOTE = 'decimal for an exact value'


def _gold_decimal(gold):
    """Gold's value as a 60-digit Decimal when it has no finite decimal (a fraction whose denominator is not 2^a 5^b, or a surd), else
    None: a gold with a finite decimal is written exactly as one, so a rounding of it is another value."""
    from decimal import Decimal, localcontext
    from fractions import Fraction as F
    value = math_value(normalize_math(gold))
    if value is None:
        from tools.igc.mathexpr import evaluate, wide
        with wide():
            try:
                value = evaluate(gold.replace(' ', '').replace('**', '^'))
            except Exception:
                value = None
    with localcontext() as ctx:
        ctx.prec = 60
        if value is not None:
            d = F(value).denominator
            while d % 2 == 0:
                d //= 2
            while d % 5 == 0:
                d //= 5
            return None if d == 1 else Decimal(F(value).numerator) / Decimal(F(value).denominator)
        from tools.igc.exactexpr import NotExact, evaluate as exact
        for s in (gold, normalize_math(gold)):
            try:
                v = exact(s)
            except (NotExact, ArithmeticError, ValueError, OverflowError, RecursionError):
                v = None
            if v is not None and not v.has_pi() and v.rational() is None:
                return sum(Decimal(c.numerator) / Decimal(c.denominator) * Decimal(r).sqrt() for (r, _), c in v.t.items())
    return None


def _decimal_of(answer, gold):
    """True when `answer` is a decimal of gold's value rounded or cut at its own places, with at least 3 significant digits, and gold
    has no finite decimal. Not a right answer (the developer, 2026-11-14: a rounded answer scores wrong, with a note saying it was
    rounded; the 2026-11-11 ruling that counted it right is withdrawn, ERRATA MR-51); form_note writes that note."""
    from decimal import ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, localcontext
    m = _DECIMAL.fullmatch(answer.strip().strip('$').replace(',', '').replace(' ', ''))
    if not m or len((m.group(2) + m.group(3)).lstrip('0')) < 3:
        return False
    g = _gold_decimal(gold)
    if g is None:
        return False
    with localcontext() as ctx:
        ctx.prec = 60
        w = Decimal(m.group(1) + m.group(2) + '.' + m.group(3))
        unit = Decimal(1).scaleb(-len(m.group(3)))
        return any(g.quantize(unit, rounding=r) == w for r in (ROUND_HALF_UP, ROUND_HALF_EVEN, ROUND_DOWN))


def form_note(text, gold):
    """`decimal for an exact value: answered <the model's box>, gold <gold>` when the answer is a rounded or cut decimal of a gold with no
    finite decimal (scored wrong), else None: the answer and the gold are kept so a reader sees what was written."""
    answer = math_answer(text)
    if answer is None or _math_right_exact(text, gold) or not _decimal_of(answer, gold):
        return None
    return f'{FORM_NOTE}: answered {answer.strip()}, gold {gold}'


def math_right(text, gold):
    """Right by value, exactly: a rounded or cut decimal of a gold with no finite decimal is wrong, and form_note marks it (the
    developer, 2026-11-14)."""
    return _math_right_exact(text, gold)


def _math_right_exact(text, gold):
    answer = math_answer(text)
    if answer is None:
        return False
    got, want = normalize_math(answer), normalize_math(gold)
    if equation_side(got, want) != got:   # an equation answered for a value: its value side (`a + b = 7` for 7)
        got, answer = equation_side(got, want), answer.split('=')[-1]
    if got == want:
        return True
    a, b = math_value(got), math_value(want)   # the same number in another spelling: 5/2 and 2.5
    if a is not None and a == b:
        return True
    # An inequality for an interval: `3 < \lambda \le 4` for `(3,4]` (round 9 stdmath-9f7f1563#0)
    m = re.fullmatch(r'\s*(-?[\d./]+)\s*(<|\\le|\\leq|≤)\s*\\?[A-Za-z]+\s*(<|\\le|\\leq|≤)\s*(-?[\d./]+)\s*', answer)
    if m and re.fullmatch(r'\s*[(\[]\s*-?[\d./]+\s*,\s*-?[\d./]+\s*[)\]]\s*', gold):
        spelled = ('(' if m.group(2) == '<' else '[') + m.group(1) + ',' + m.group(4) + (')' if m.group(3) == '<' else ']')
        return spelled == gold.replace(' ', '')
    # A vector or matrix entry by entry: `(0.2, -3.6)` for `(1/5, -18/5)` (round 9 stdmath-2aff3e30#0)
    def entries(s):
        m = re.search(r'\\begin\{[pb]matrix\}(.*?)\\end\{[pb]matrix\}', s, re.S)
        # rows split by `\\`, or by a lone `\` before a number (the MATH-500 gold of 2aff3e30 is `1/5\-18/5`)
        return [x.strip() for x in re.split(r'\\\\|\\(?=[-+.\d])|&', m.group(1)) if x.strip()] if m else None
    ea, eb = entries(answer), entries(gold)
    if ea is not None and eb is not None:
        def one(x):
            v = math_value(normalize_math(x))
            return v if v is not None else evaluate_any(x)
        return len(ea) == len(eb) and all(one(x) is not None and one(x) == one(y) for x, y in zip(ea, eb))
    # The same exact number written as an expression: `26! 2^{25}` for `2^{25}\cdot26!` (r1-ctrl a6f7b142) was scored wrong
    from tools.igc.mathexpr import evaluate
    a, b = evaluate(got), evaluate(want)
    if a is not None and a == b:
        return True
    # The same exact number with a root or π: `7203 + 384\sqrt{7}` for `384*sqrt(7) + 7203` was scored wrong on every DeepMind
    # simplify_surd row (13 of 13 on the #307 A100 General arm); the rational evaluator above cannot read a root
    from tools.igc.exactexpr import NotExact, evaluate as exact
    def value(*spellings):   # the raw text too: normalize_math turns the gold's `sqrt(7)` into `sqrt{(}7)`
        for s in spellings:
            try:
                v = exact(s)
            except (NotExact, ArithmeticError, ValueError, OverflowError, RecursionError):
                v = None
            if v is not None:
                return v
        return None
    a, b = value(got, answer), value(want, gold)
    if a is not None and a == b:
        return True
    # A set of answers: `-2, 1` for `1,-2`, `1-\sqrt{19}, 1+\sqrt{19}` for `1\pm\sqrt{19}` (#307 A100 General arm, 3 rows right and scored
    # wrong). Each side is a list of exact values, ± spelled out as both signs; the two lists must hold the same values, in any order.
    def values(text):
        # set braces around the list: `\{-2, 1-\sqrt{5}, 1+\sqrt{5}\}` (round 9 a3 stdmath-bf7ece2b), `\left\{...\right\}`
        text = re.sub(r'^\s*(?:\\left)?\\\{(.*)(?:\\right)?\\\}\s*$', r'\1', text, flags=re.S)
        text = re.sub(r'\\right$', '', text.strip())
        out = []
        for part in re.split(r',(?![^{]*\})', text):
            part = part.strip()
            if not part:
                return None
            pm = re.split(r'\\pm|±', part)
            spelled = [pm[0] + '+' + pm[1], pm[0] + '-' + pm[1]] if len(pm) == 2 else [part] if len(pm) == 1 else None
            if spelled is None:
                return None
            for s in spelled:
                v = value(s)
                if v is None:
                    return None
                out.append(v)
        return out

    if not re.search(r',|\\pm|±', got + want):
        return False
    a, b = values(got), values(want)
    return a is not None and b is not None and len(a) == len(b) and all(x in b for x in a) and all(y in a for y in b)


def bbh_answer(text):
    found = re.search(r'the answer is\s*(.*?)(?:\.\s|\.$|\n|$)', reply(text), re.I | re.S)
    if not found:
        return None
    return found.group(1).strip().strip('*').strip()


def bbh_right(text, gold):
    answer = bbh_answer(text)
    return answer is not None and answer.lower().rstrip('.') == gold.strip().lower().rstrip('.')


def hle_answer(text):
    """The line the benchmark's prompt asks for, last one wins."""
    found = re.findall(r'Exact Answer:\s*(.+)', reply(text))
    return found[-1].strip() if found else None


def hle_number(text):
    """The number a short answer states, as an exact fraction: after its last `=`, the first one. None when it holds none."""
    text = re.sub(r'\\d?frac\{(\d+)\}\{(\d+)\}', r'\1/\2', str(text)).replace(',', '').rsplit('=', 1)[-1]
    found = re.search(r'-?\d+(?:\.\d+)?(?:/\d+)?', text)
    if not found:
        return None
    try:
        return Fraction(found.group())
    except (ValueError, ZeroDivisionError):
        return None


UNDETERMINED = re.compile(r'cannot be (?:determined|found|computed)|not (?:enough|sufficient) information|undetermined|indeterminate', re.I)


def hle_committed(answer):
    """The answer line commits to one value: not 'cannot be determined', and after its last `=` no second, different number. hle-on1's
    6721b01e63e0 said the answer cannot be determined and offered 'at most 5' and '0'; taking the first number scored it right (#288)."""
    if UNDETERMINED.search(answer):
        return False
    # A caveat in brackets after the value is not a second answer: '3 (for smooth functions; 4 if Morse is required)' commits to 3, as the reader read it.
    head = answer.split('(', 1)[0] or answer
    tail = re.sub(r'\\d?frac\{(\d+)\}\{(\d+)\}', r'\1/\2', head).replace(',', '').rsplit('=', 1)[-1]
    values = set()
    for n in re.findall(r'-?\d+(?:\.\d+)?(?:/\d+)?', tail):
        try:
            values.add(Fraction(n))
        except (ValueError, ZeroDivisionError):
            pass
    return len(values) <= 1


def hle_right(text, gold):
    """Exact, except that a gold with decimals allows one unit in its last place. Only numeric golds are scored here, which needs no judge.
    An answer line that hedges between values or says it cannot be determined is no answer."""
    got, want = hle_answer(text), hle_number(gold)
    value = None if got is None or not hle_committed(got) else hle_number(got)
    if value is None or want is None:
        return False
    places = len(str(gold).split('.')[1]) if '.' in str(gold) else None
    return value == want if places is None else abs(value - want) <= Fraction(1, 10 ** places)


def letter_answer(text):
    """MMLU-Pro: `the answer is (X)`. SuperGPQA ends in `Answer: X.` The last one in the reply counts, whichever form: a reply weighs options on its
    way there, and `Maybe the answer is A?` settles nothing."""
    found = re.findall(r'[Aa]nswer(?: is|:)\s*\(?\$?\*{0,2}([A-P])\b(?!\s*\?)', reply(text))
    return found[-1] if found else None
