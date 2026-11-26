"""exact_score.py: the exact scorer, three-valued (master plan T14).

It reads the model's final answer(s) and the gold to exact values and compares the values, never the spellings: right (the answer's
value equals the gold's exactly), wrong (it reads to another value), or cannot decide (not read, two readings that differ, a decimal that
agrees with the gold to the places written but is not its exact value, more than one boxed value, text). Only "cannot decide" needs the
API reader or a hand read.

It shares no code with the rule scorer (`standard_score.math_right`). The values come from three readers written apart from each other:
`second_eval` (C7/I9), `exactexpr` and the ambiguity grammar (`ambiguity.analyse`, C8). A value is right only when every reader that
reads both sides says equal; when two readers disagree the verdict is "cannot decide" with sub-verdict `readers disagree` (a reader bug
to read, never a guess). The front forms below are read here first, because they are notations of a whole answer that the expression
readers either refuse or read as something else:

- **a mixed number** `30436 \\frac{1042}{1159}`, `-3033667 \\frac{14}{85}`, `2 1/2`: an integer followed by a proper fraction of integers,
  and nothing else in the answer, is read as the integer plus the fraction with the integer's sign (sub `mixed number`). Notation: as an
  expression it has two readings (`ambiguity.READINGS['mixed number or a product']`), but a whole answer of that shape is the
  school notation of one number; the product reading is never how a value is answered. The reading is counted, so the developer sees
  how many verdicts stand on it.
- **a decimal**: terminating digits are that exact value. When it is not the gold's value but equals the gold's value cut toward zero
  or rounded at its own last place, the verdict is "cannot decide", sub `agrees to N places` (with `cut`/`rounded`, its significant
  digits, and whether the gold has a finite decimal): whether such a decimal counts is a convention of the set's question, for the
  developer (the developer's rule of 2026-11-11, `docs/failures.md` P1, is reported as its own score, see `counts`). Digits followed by
  `...` / `\\ldots` / `\\dots` / `…` are a cut decimal: never an exact value on their own (`repeating_decimal`: the dots read as "and so
  on"), so at best `agrees to N places (written with dots)`. A repeating notation (`\\overline`, `(6)`, `\\dot`) is the exact value of the
  repetend (`exactexpr` and `repeating_decimal` both read it).
- **a quotient and remainder** `30436 \\text{ remainder } 1042`, `6 rem 1`, `5 R 3`: another kind of answer, not a number. It is not equal
  to a fraction (the pair names a division, the fraction a value). It is "wrong" when no division N / d of the gold's value p/q can give
  it (q must be the trunc of the value, and r a multiple of the fraction part's numerator), else "cannot decide", sub
  `quotient and remainder`: whether a question asks for it is the developer's convention to state.
- **a percentage** `25\\%`: the number over 100. With a `%` on one side only, the values as written are compared too: equal only with
  the sign dropped gives "cannot decide", sub `percent sign on one side`.
- **a tuple, list, set or interval**: items split at top-level commas. Brackets on both sides: the same brackets and every item equal in
  order (an interval is a pair whose brackets are part of its value: `(1, 2]` is not `(1, 2)`). A set `\\{...\\}` or a bare list on
  either side: the same values with the same multiplicity, any order. `\\pm` in an item is its two values.
- **text**: two answers with no number that spell the same text after removing spaces, `$` and `\\text{}` are equal; else not read.

The final answer: every `\\boxed{...}` / `\\fbox{...}` (braces matched) in the text after the thinking. A box followed on its line by `?`
is dropped when a later box exists (the model asked and moved on). Boxes with the same spelling count once. One value left: its
verdict. More than one: "cannot decide" with the hedge class as sub-verdict, and every box's own verdict kept: `hedge of equal values`
(every box equals the gold), `hedge: right and agrees` (each box right or a decimal that agrees, at least one right), `hedge: some right
some wrong`, `hedge: none right` (then "wrong" if every box is wrong). No box: the text after the last `final answer is`, else no
answer (wrong, sub `no final answer`). A thinking that never closed has no answer (wrong, sub `no final answer`).

    score(text, gold, thinking=True) -> dict(verdict, sub, boxes=[...], ...)
    compare(answer, gold) -> (verdict, sub, detail)
    counted(result, hedge=False, decimal=False) -> bool     the four scores: hedge of equal values counted right or not, and an agreeing
                                                            decimal counted right by the 2026-11-11 rule or not
"""
import re
from decimal import Decimal, localcontext
from fractions import Fraction

RIGHT, WRONG, UNDECIDED = 'right', 'wrong', 'cannot decide'
UNCLOSED = '\x00unclosed:'   # marks the content of a box the text ended inside

# ------------------------------------------------------------------------------------------------------------------ the final answer


def _boxes_at(text):
    """[(start, end, content)] of every \\boxed{...} and \\fbox{...}, braces matched."""
    out = []
    for m in re.finditer(r'\\(?:boxed|fbox)\s*\{', text):
        depth, j = 1, m.end()
        while j < len(text) and depth:
            depth += (text[j] == '{') - (text[j] == '}')
            j += 1
        if depth == 0:
            out.append((m.start(), j, text[m.end():j - 1]))
        else:   # the text ended inside the box (the answer was cut): what it holds, marked
            out.append((m.start(), len(text), UNCLOSED + text[m.end():].rstrip()))
    # a box inside a box is part of the outer one
    return [b for b in out if not any(o[0] < b[0] and b[1] <= o[1] for o in out)]


def reply_of(text, thinking=True):
    """The text after the thinking, or None when the thinking never closed. `thinking=False`: the whole text is the reply."""
    if thinking:
        if '</think>' not in text:
            return None
        text = text.rsplit('</think>', 1)[1]
    return text.replace('<|im_end|>', '')


def final_answers(said):
    """The boxed contents the reply states as its answer, in order, and how they were found."""
    boxes = [(s, e, c) for s, e, c in _boxes_at(said) if c.strip()]
    kept = []
    for i, (s, e, c) in enumerate(boxes):
        line_end = said.find('\n', e)
        rest = said[e:line_end if line_end >= 0 else len(said)]
        asked = re.match(r'\s*\$*\s*\?', rest) is not None
        if asked and i < len(boxes) - 1:
            continue
        kept.append(c)
    if kept:
        return kept, 'box'
    m = None
    for m in re.finditer(r'[Ff]inal [Aa]nswer\s*(?:is|:)\s*:?\s*([^\n]+)', said):
        pass
    if m:
        s = m.group(1).strip().rstrip('.').strip()
        if s:
            return [s], 'final-answer sentence'
    return [], 'none'


# ------------------------------------------------------------------------------------------------------------------ cleaning one side

_WRAP = [r'\displaystyle', r'\left', r'\right', r'\!', r'\,', r'\;', r'\:', '$', r'\bigl', r'\bigr', r'\Bigl', r'\Bigr']


def clean(s):
    s = s.strip()
    for w in _WRAP:
        s = s.replace(w, ' ' if w in (r'\,', r'\;', r'\:') else '')
    s = s.replace('\\dfrac', '\\frac').replace('\\tfrac', '\\frac').replace('**', '^').replace('−', '-')
    s = re.sub(r'\\(?:mathrm|mathbf|textbf)\{([^{}]*)\}', r'\1', s)
    s = re.sub(r'\s+', ' ', s).strip()
    s = re.sub(r'(?<![.])[.,;]\s*$', '', s).strip()   # a full stop inside the box (`\boxed{5.}`); never a dot of `...`
    # `x = 5`, `a_n = 3`: the value after the last `=` when the left is a name (a letter, an index, a function of one letter)
    m = re.fullmatch(r'\s*[A-Za-z](?:_\{?\w+\}?)?(?:\([A-Za-z]\))?\s*=\s*(.+)', s)
    if m and '=' not in m.group(1):
        s = m.group(1).strip()
    return s


def _plain(s):
    return re.sub(r'\\text\{([^{}]*)\}', r'\1', s).replace(' ', '').replace('{', '').replace('}', '').lower()


# ------------------------------------------------------------------------------------------------------------------ the three readers


def _read_second(s):
    from tools.igc import second_eval
    try:
        v = second_eval.evaluate2(s)
    except second_eval.Irrational:
        return None
    except Exception:  # noqa: BLE001 - NotRead or any failure: this reader abstains
        return None
    return v if isinstance(v, (Fraction, tuple)) else None


def _read_exact(s):
    from tools.igc import exactexpr
    try:
        v = exactexpr.evaluate(s)
    except Exception:  # noqa: BLE001
        return None
    return v


def _read_ambiguity(s):
    from tools.igc import ambiguity
    try:
        return ambiguity.analyse(s)
    except Exception:  # noqa: BLE001
        return None


def _numeric(s):
    """The value of one side as a Fraction, or a 60-digit Decimal for a root (no pi), or None. Used only to cut and round."""
    v = _read_second(s)
    if isinstance(v, Fraction):
        return v
    e = _read_exact(s)
    if e is not None:
        r = e.rational()
        if r is not None:
            return r
        if not e.has_pi():
            with localcontext() as ctx:
                ctx.prec = 80
                return sum(Decimal(c.numerator) / Decimal(c.denominator) * Decimal(k[0]).sqrt() for k, c in e.t.items())
    return None


def _expr_compare(a, g):
    """(verdict, sub, detail) for two expressions, by the three readers."""
    from tools.igc import ambiguity
    said = {}
    sa, sg = _read_second(a), _read_second(g)
    if sa is not None and sg is not None:
        said['second_eval'] = sa == sg
    ea, eg = _read_exact(a), _read_exact(g)
    if ea is not None and eg is not None:
        said['exactexpr'] = ea == eg
    aa, ag = _read_ambiguity(a), _read_ambiguity(g)
    if aa is not None and ag is not None and ag.status == 'one':
        if aa.status == 'one':
            s = ambiguity.same(aa.value, ag.value)
            if s is not None:
                said['ambiguity'] = s
        elif aa.status == 'many':
            outs = [ambiguity.same(v, ag.value) for v in aa.values]
            if all(o is True for o in outs):
                said['ambiguity'] = True
            elif all(o is False for o in outs):
                said['ambiguity'] = False
            else:
                return UNDECIDED, 'two readings', {'readings': [ambiguity.show(v) for v in aa.values], 'forks': aa.patterns,
                                                   'readers': said}
    if not said:
        return UNDECIDED, 'not read', {}
    if len(set(said.values())) > 1:
        return UNDECIDED, 'readers disagree', {'readers': said}
    return (RIGHT if next(iter(said.values())) else WRONG), '', {'readers': said}


# ------------------------------------------------------------------------------------------------------------------ the front forms

_DOTS = r'(?:\.\.\.|\\ldots|\\dots|\\cdots|…)'
_DEC = re.compile(r'(-?)\s*(\d+)\.(\d+)\s*(' + _DOTS + r')?(?:\s*(?:\\times|\\cdot|×)\s*10\s*\^\s*\{?\s*(-?\d+)\s*\}?)?')
_MIXED = [re.compile(r'(-?)\s*(\d+)\s*(?:\\ |~|\\quad)?\s*\\frac\s*\{\s*(\d+)\s*\}\s*\{\s*(\d+)\s*\}'),
          re.compile(r'(-?)\s*(\d+)\s+(\d+)\s*/\s*(\d+)')]
_QR = [re.compile(r'(?:\\text\{\s*)?(?:quotient\s*(?:is|=|:)?\s*)?(?:\}\s*)?(-?\d+)\s*(?:\\text\{\s*)?,?\s*(?:with\s+(?:a\s+)?)?'
                  r'(?:rem(?:ainder)?|R|r)\.?\s*(?:is|=|:|of)?\s*(?:\}\s*)?(-?\d+)\s*(?:\\text\{\s*\})?'),
       re.compile(r'(?:\\text\{\s*)?q\s*(?:\}\s*)?=\s*(-?\d+)\s*,?\s*(?:\\text\{\s*)?r\s*(?:\}\s*)?=\s*(-?\d+)')]


def _mixed(s):
    for rx in _MIXED:
        m = rx.fullmatch(s)
        if m and 0 < int(m.group(3)) < int(m.group(4)):
            v = int(m.group(2)) + Fraction(int(m.group(3)), int(m.group(4)))
            return -v if m.group(1) else v
    return None


def _decimal(s):
    """(value, places, dots, significant digits) of a decimal answer, or None."""
    m = _DEC.fullmatch(s)
    if not m:
        return None
    sign, whole, frac, dots, exp = m.groups()
    k = int(exp) if exp else 0
    v = Fraction(int(whole + frac), 10 ** len(frac)) * Fraction(10) ** k
    if sign:
        v = -v
    places = len(frac) - k
    sig = len((whole + frac).lstrip('0'))
    return v, places, bool(dots), sig


def _terminates(x):
    if not isinstance(x, Fraction):
        return False
    d = x.denominator
    for p in (2, 5):
        while d % p == 0:
            d //= p
    return d == 1


def _agrees(gv, value, places):
    """'cut', 'rounded', 'cut and rounded' or None: the gold's value cut toward zero or rounded half-up / half-even at `places` is `value`."""
    if gv is None:
        return None
    if (value < 0) != (gv < 0) and value != 0:
        return None
    scale = Fraction(10) ** places
    a = abs(Fraction(gv) if isinstance(gv, Fraction) else Fraction(str(gv))) * scale
    want = abs(value) * scale
    if want.denominator != 1:
        return None
    w = want.numerator
    fl = a.numerator // a.denominator
    rem = a - fl
    cut = fl == w
    up = fl + (1 if rem > Fraction(1, 2) or (rem == Fraction(1, 2)) else 0)
    even = fl + (1 if rem > Fraction(1, 2) or (rem == Fraction(1, 2) and fl % 2) else 0)
    rounded = w in (up, even)
    return 'cut and rounded' if cut and rounded else 'cut' if cut else 'rounded' if rounded else None


def _split_top(s):
    parts, depth, cur = [], 0, ''
    i = 0
    while i < len(s):
        ch = s[i]
        if s.startswith('\\{', i) or s.startswith('\\}', i):
            depth += 1 if s[i + 1] == '{' else -1
            cur += s[i:i + 2]
            i += 2
            continue
        if ch in '([{':
            depth += 1
        elif ch in ')]}':
            depth -= 1
        if ch == ',' and depth == 0:
            parts.append(cur.strip())
            cur = ''
        else:
            cur += ch
        i += 1
    parts.append(cur.strip())
    return parts


def _sequence(s):
    """(kind, open, close, items) or None: kind 'set', 'list', 'bracketed'."""
    if re.fullmatch(r'-?\d{1,3}(?:,\d{3})+', s):   # a thousands separator, not a list
        return None
    m = re.fullmatch(r'\\\{(.*)\\\}', s, re.S)
    if m:
        return 'set', '{', '}', _split_top(m.group(1))
    if len(s) >= 2 and s[0] in '([' and s[-1] in ')]':
        inner = s[1:-1]
        # the brackets must enclose the whole: `(1+2)(3)` is not one pair
        depth = 0
        for i, ch in enumerate(inner):
            depth += (ch in '([{') - (ch in ')]}')
            if depth < 0:
                return None
        items = _split_top(inner)
        if len(items) > 1:
            return 'bracketed', s[0], s[-1], items
        return None
    items = _split_top(s)
    if len(items) > 1:
        out = []
        for it in items:
            pm = re.split(r'\\pm|±', it)
            out += [pm[0] + '+' + pm[1], pm[0] + '-' + pm[1]] if len(pm) == 2 else [it]
        return 'list', '', '', out
    pm = re.split(r'\\pm|±', s)
    if len(pm) == 2:
        return 'list', '', '', [pm[0] + '+' + pm[1], pm[0] + '-' + pm[1]]
    return None


def _has_number(s):
    return re.search(r'\d|\\pi|\\sqrt|\\infty', s) is not None


# ------------------------------------------------------------------------------------------------------------------ comparing


def _spelling(s):
    return re.sub(r'\s+', '', re.sub(r',\s+', ',\x00', s))


def compare(answer, gold):
    """(verdict, sub, detail) for one answer against the gold."""
    a, g = clean(answer), clean(gold)
    # G14 (the second review of 2026-11-26): spaces are no content, except after a comma, where they part a list (`1, 000`: two
    # items) from a grouped number (`1,000`); so a space after a comma is kept as a mark in the spelling compared here
    if _spelling(a) == _spelling(g):
        return RIGHT, 'same spelling', {}
    # a percentage
    pa, pg = re.fullmatch(r'(.*?)\s*\\?%', a), re.fullmatch(r'(.*?)\s*\\?%', g)
    if pa or pg:
        inner_a = pa.group(1) if pa else a
        inner_g = pg.group(1) if pg else g
        if pa and pg:
            v, sub, d = compare(inner_a, inner_g)
            return v, ('percent' + (', ' + sub if sub else '')), d
        v, sub, d = compare(('\\frac{%s}{100}' % inner_a) if pa else a, ('\\frac{%s}{100}' % inner_g) if pg else g)
        if v == RIGHT:
            return RIGHT, 'percent', d
        v2, _, _ = compare(inner_a, inner_g)
        if v2 == RIGHT:
            return UNDECIDED, 'percent sign on one side', {}
        return v, ('percent' + (', ' + sub if sub else '')), d
    # a tuple, list, set or interval
    sa, sg = _sequence(a), _sequence(g)
    if sa or sg:
        if not (sa and sg):
            return (WRONG, 'one value against several', {}) if _numeric(a) is not None or _numeric(g) is not None \
                else (UNDECIDED, 'not read', {})
        if len(sa[3]) != len(sg[3]):
            return WRONG, 'a different number of items', {}
        if sa[0] == 'bracketed' and sg[0] == 'bracketed':
            if (sa[1], sa[2]) != (sg[1], sg[2]):
                outs = [compare(x, y)[0] for x, y in zip(sa[3], sg[3])]
                return (WRONG, 'other brackets', {}) if all(o == RIGHT for o in outs) or WRONG in outs else (UNDECIDED, 'other brackets', {})
            outs = [compare(x, y) for x, y in zip(sa[3], sg[3])]
            vs = [o[0] for o in outs]
            if all(v == RIGHT for v in vs):
                return RIGHT, 'tuple', {}
            if WRONG in vs:
                return WRONG, 'tuple', {}
            return UNDECIDED, 'tuple: ' + '; '.join(o[1] for o in outs if o[0] != RIGHT), {}
        # any order, same multiplicity
        left = list(sg[3])
        undecided = False
        for x in sa[3]:
            hit = None
            for j, y in enumerate(left):
                v = compare(x, y)[0]
                if v == RIGHT:
                    hit = j
                    break
                if v == UNDECIDED:
                    undecided = True
            if hit is None:
                return (UNDECIDED, 'set: an item not decided', {}) if undecided else (WRONG, 'set', {})
            left.pop(hit)
        return RIGHT, 'set', {}
    # a quotient and remainder
    for rx in _QR:
        m = rx.fullmatch(a)
        if m:
            q, r = int(m.group(1)), int(m.group(2))
            gv = _numeric(g)
            if not isinstance(gv, Fraction):
                return UNDECIDED, 'quotient and remainder', {'q': q, 'r': r}
            whole = abs(gv.numerator) // gv.denominator * (1 if gv >= 0 else -1)
            part = abs(gv - whole)
            ok = (q == whole) and r >= 0 and ((part == 0 and r == 0) or (part != 0 and r % part.numerator == 0 and r != 0))
            return (UNDECIDED if ok else WRONG), 'quotient and remainder', {'q': q, 'r': r, 'consistent': ok}
    # a mixed number
    mx = _mixed(a)
    if mx is not None:
        gv = _numeric(g)
        if isinstance(gv, Fraction):
            return (RIGHT if mx == gv else WRONG), 'mixed number', {'value': str(mx)}
        if gv is not None:
            return WRONG, 'mixed number', {'value': str(mx)}
        return UNDECIDED, 'mixed number; gold not read', {'value': str(mx)}
    gm = _mixed(g)
    if gm is not None:
        av = _numeric(a)
        if isinstance(av, Fraction):
            return (RIGHT if av == gm else WRONG), 'gold a mixed number', {}
    # a decimal (cut, rounded, exact)
    dec = _decimal(a)
    if dec is not None:
        value, places, dots, sig = dec
        gv = _numeric(g)
        if gv is None:
            return UNDECIDED, 'decimal; gold not read', {}
        exact = isinstance(gv, Fraction) and gv == value
        if exact and not dots:
            return RIGHT, 'decimal', {}
        how = _agrees(gv, value, places)
        if how is None:
            return WRONG, 'decimal', {'places': places}
        detail = {'places': places, 'how': how, 'significant': sig, 'gold_terminates': _terminates(gv), 'dots': dots}
        return UNDECIDED, f'agrees to {places} places' + (' (written with dots)' if dots else ''), detail
    v, sub, d = _expr_compare(a, g)
    if sub == 'not read' and not _has_number(a) and not _has_number(g):
        return (RIGHT, 'same text', {}) if _plain(a) == _plain(g) else (UNDECIDED, 'text', {})
    if sub == 'not read' and not _has_number(a):
        return UNDECIDED, 'text', {}
    return v, sub, d


# ------------------------------------------------------------------------------------------------------------------ one answer


def score(text, gold, thinking=True, finish=None):
    """The verdict of one answer: dict(verdict, sub, boxes, found). `finish` 'length': the reply was cut by a token cap (an old capped
    arm with the thinking off), so a box in it is a value the reasoning wrote on the way, not a final answer: it is never right."""
    out = _score(text, gold, thinking)
    if finish == 'length' and out['boxes'] and out['verdict'] != WRONG:
        out = dict(out, verdict=UNDECIDED, sub='reply cut at the token cap; ' + out['sub'])
    return out


def _score(text, gold, thinking=True):
    said = reply_of(text, thinking)
    if said is None:
        return dict(verdict=WRONG, sub='no final answer', detail='the thinking never closed', boxes=[], found='none')
    answers, found = final_answers(said)
    if not answers:
        return dict(verdict=WRONG, sub='no final answer', detail='no box and no final-answer sentence', boxes=[], found=found)
    distinct, seen = [], set()
    for x in answers:
        k = re.sub(r'\s+', '', x)
        if k not in seen:
            seen.add(k)
            distinct.append(x)
    boxes = []
    for x in distinct:
        if x.startswith(UNCLOSED):
            # the text ended inside the box: digits may have followed, so a decimal is read as cut there, and nothing else is decided
            x = x[len(UNCLOSED):]
            c = clean(x)
            if _DEC.fullmatch(c) and not re.search(_DOTS + r'$', c):
                v, sub, d = compare(c + '...', gold)
            else:
                v, sub, d = UNDECIDED, '', {}
            v = UNDECIDED if v == RIGHT else v
            boxes.append(dict(text=x, verdict=v, sub='box never closed' + ('; ' + sub if sub else ''), detail=_jsonable(d)))
            continue
        v, sub, d = compare(x, gold)
        boxes.append(dict(text=x, verdict=v, sub=sub, detail=_jsonable(d)))
    if len(boxes) == 1:
        b = boxes[0]
        return dict(verdict=b['verdict'], sub=b['sub'], detail=b['detail'], boxes=boxes, found=found)
    vs = [b['verdict'] for b in boxes]
    agree = [b['verdict'] == UNDECIDED and b['sub'].startswith('agrees to') for b in boxes]
    if all(v == RIGHT for v in vs):
        sub = 'hedge of equal values'
    elif RIGHT in vs and all(v == RIGHT or ag for v, ag in zip(vs, agree)):
        sub = 'hedge: right and agrees'
    elif RIGHT in vs and WRONG in vs:
        sub = 'hedge: some right some wrong'
    elif RIGHT in vs:
        sub = 'hedge: right and not decided'
    else:
        sub = 'hedge: none right'
    verdict = WRONG if all(v == WRONG for v in vs) else UNDECIDED
    return dict(verdict=verdict, sub=sub, detail={}, boxes=boxes, found=found)


def _jsonable(d):
    out = {}
    for k, v in (d or {}).items():
        if isinstance(v, dict):
            out[k] = _jsonable(v)
        elif isinstance(v, (bool, int, str)) or v is None:
            out[k] = v
        elif isinstance(v, list):
            out[k] = [x if isinstance(x, (bool, int, str)) else str(x) for x in v]
        else:
            out[k] = str(v)
    return out


# ------------------------------------------------------------------------------------------------------------------ the four scores


def _decimal_rule(box):
    """The developer's rule of 2026-11-11 (`docs/failures.md` P1): a decimal rounded or cut at its own places, with 3 or more significant
    digits, of a gold with no finite decimal, counts right with a note."""
    d = box.get('detail') or {}
    return box['verdict'] == UNDECIDED and box['sub'].startswith('agrees to') and not d.get('gold_terminates') \
        and int(d.get('significant') or 0) >= 3


def counted(result, hedge=False, decimal=False):
    """Right under one choice of the two conventions: `hedge`, a hedge whose every box equals the gold (or, with `decimal`, agrees by the
    2026-11-11 rule) counts right; `decimal`, an agreeing decimal counts right by the 2026-11-11 rule."""
    if result['verdict'] == RIGHT:
        return True
    if result['sub'].startswith('reply cut'):
        return False
    boxes = result.get('boxes') or []
    if len(boxes) == 1:
        return decimal and _decimal_rule(boxes[0])
    if len(boxes) > 1 and hedge:
        return all(b['verdict'] == RIGHT or (decimal and _decimal_rule(b)) for b in boxes)
    return False


SCORES = {'strict': (False, False), 'hedge': (True, False), 'decimal': (False, True), 'hedge+decimal': (True, True)}


def scores(result):
    """{score name: right} for the four choices of the two conventions."""
    return {k: counted(result, h, d) for k, (h, d) in SCORES.items()}


def summary(results):
    """Counts over a list of score() results: verdicts, sub-verdicts, and the four scores."""
    from collections import Counter
    out = dict(answers=len(results), verdicts=dict(Counter(r['verdict'] for r in results)),
               subs=dict(Counter(f"{r['verdict']}: {r['sub']}" for r in results)))
    out['scores'] = {k: sum(scores(r)[k] for r in results) for k in SCORES}
    return out
