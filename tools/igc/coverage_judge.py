"""coverage_judge.py: runs a generated case (tools/igc/coverage_matrix.py) through today's reader and judges the value it puts against the
case's oracle. The reader's spelled value is read back by a parser of its own (SymPy over a small LaTeX translation written here), never by
the reader's own code (mathexpr, exactexpr), so a misspelling is caught as a wrong value, not re-read as right.

run_case(case) -> dict(status, got, detail, ...)
    status, for a case of role 'own' or 'numbers':
        right      the reader put a value true under every reading of the relation
        wrong      the reader put a value the oracle says is false (the finding that matters most)
        partial    the value is one element of a set of values (an equation's roots): true, but not the set
        refused    the reader returned nothing (or no reader exists for this relation)
        crash      the reader raised
        unjudged   the value could not be parsed back (read by hand; there should be none)
    for a near miss (role 'near'): left alone / read, true / wrong / partial / crash / unjudged
check_backend(case) -> (status, detail) for the backend operation the case names: agree / disagree / error / none
"""
import re
from decimal import Decimal, getcontext
from fractions import Fraction

import sympy as sp
from sympy.parsing.sympy_parser import (implicit_multiplication_application, parse_expr, rationalize, standard_transformations)

getcontext().prec = 80
_TRANS = standard_transformations + (implicit_multiplication_application, rationalize)
_LOCALS = {'pi': sp.pi, 'i': sp.I, 'I': sp.I, 'sqrt': sp.sqrt, 'root': sp.root, 'x': sp.Symbol('x'), 'n': sp.Symbol('n'), 'E': sp.E}


# ------------------------------------------------------------------------------------------------------------------------------------------
# the readers, at the entry points the runner uses

def call_reader(reader, text):
    """(value as text or sympy, expression the reader read) or (None, None); raises what the reader raises."""
    if reader == 'eq':
        from tools.igc.tir4b import inline_found
        got = inline_found(text, use_mathbackend=True)
    elif reader == 'approx':
        from tools.igc.approx_put import approx_found
        got = approx_found(text)
    elif reader == 'equiv':
        from tools.igc.relation_put import equiv_value
        got = equiv_value(text)
    elif reader in ('q', 'qx'):
        from tools.igc import question_read
        got = (question_read.read if reader == 'q' else question_read.read_exact)(text)
        if got is not None:
            return _from_reader_value(got[1]), got[0]
        return None, None
    elif reader == 'none':
        return None, None
    else:
        raise ValueError(reader)
    if got is None:
        return None, None
    return got[1], got[0]


def _from_reader_value(v):
    """A Fraction or an exactexpr.Value (the question reader's values) as SymPy, from its structure."""
    if isinstance(v, Fraction):
        return sp.Rational(v.numerator, v.denominator)
    if hasattr(v, 't'):
        return sum((sp.Rational(c.numerator, c.denominator) * sp.sqrt(rad) * sp.pi ** k for (rad, k), c in v.t.items()), sp.Integer(0))
    return sp.sympify(v)


# ------------------------------------------------------------------------------------------------------------------------------------------
# reading a spelled value back

def _group(s, i):
    """s[i] is '{': (content, index after the matching '}')."""
    depth = 0
    for j in range(i, len(s)):
        if s[j] == '{':
            depth += 1
        elif s[j] == '}':
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
    raise ValueError('unbalanced braces')


def _arg(s, i):
    """The argument at s[i]: a brace group or one character (`\\frac12`)."""
    while i < len(s) and s[i] == ' ':
        i += 1
    if s[i] == '{':
        return _group(s, i)
    return s[i], i + 1


def latex_to_py(s):
    """A spelled value (LaTeX, Unicode or plain) as a Python-syntax expression for SymPy."""
    for a, b in (('\\left', ''), ('\\right', ''), ('\\,', ''), ('\\!', ''), ('\\dfrac', '\\frac'), ('\\tfrac', '\\frac'), ('−', '-'),
                 ('\\cdot', '*'), ('\\times', '*'), ('×', '*'), ('·', '*'), ('\\pi', ' pi '), ('π', ' pi '), ('^\\circ', ''), ('°', '')):
        s = s.replace(a, b)
    out, i = [], 0
    while i < len(s):
        if s.startswith('\\frac', i):
            a, i = _arg(s, i + 5)
            b, i = _arg(s, i)
            out.append(f'(({latex_to_py(a)})/({latex_to_py(b)}))')
        elif s.startswith('\\sqrt', i):
            i += 5
            n = None
            if i < len(s) and s[i] == '[':
                j = s.index(']', i)
                n, i = s[i + 1:j], j + 1
            a, i = _arg(s, i)
            out.append(f'sqrt({latex_to_py(a)})' if n is None else f'root({latex_to_py(a)}, {n})')
        elif s[i] == '√':
            i += 1
            if i < len(s) and s[i] in '({':
                close = ')' if s[i] == '(' else '}'
                j = s.index(close, i)
                out.append(f'sqrt({latex_to_py(s[i + 1:j])})')
                i = j + 1
            else:
                m = re.match(r'\d+', s[i:])
                out.append(f'sqrt({m.group(0)})')
                i += m.end()
        elif s[i] == '^':
            a, i = _arg(s, i + 1)
            out.append(f'**({latex_to_py(a)})')
        elif s[i] == '{':
            a, i = _group(s, i)
            out.append(f'({latex_to_py(a)})')
        elif s.startswith('\\text', i):
            a, i = _arg(s, i + 5)
            out.append(' ')
        elif s[i] == '\\':
            m = re.match(r'\\[A-Za-z]+', s[i:])
            raise ValueError(f'unknown command {m.group(0) if m else s[i:i + 2]}')
        else:
            out.append(s[i])
            i += 1
    return ''.join(out)


def to_sym(s):
    return parse_expr(latex_to_py(s), local_dict=dict(_LOCALS), transformations=_TRANS)


def parse_spelled(v):
    """('exact', sympy) | ('cut', Decimal) | ('approx', Decimal) | ('rem', q, r) | ('pm', a, b) | ('tuple', [..]) | ('text', s)."""
    if not isinstance(v, str):
        return ('exact', sp.sympify(v))
    s = v.strip().strip('$').strip()
    m = re.fullmatch(r'(-?\d+)\s*(?:\\text\{\s*rem\s*\}|rem|remainder|R)\s*(\d+)', s)
    if m:
        return ('rem', int(m.group(1)), int(m.group(2)))
    m = re.fullmatch(r'(-?\d+(?:\.\d+)?)\s*(?:\.\.\.|\\ldots|…)', s)
    if m:
        return ('cut', Decimal(m.group(1)))
    m = re.fullmatch(r'(-?\d(?:\.\d+)?)\s*\\times\s*10\^\{?(-?\d+)\}?', s)
    if m:
        return ('sci', Decimal(m.group(1)) * Decimal(10) ** int(m.group(2)))
    if '\\pm' in s or '±' in s:
        a = to_sym(s.replace('\\pm', '+').replace('±', '+'))
        b = to_sym(s.replace('\\pm', '-').replace('±', '-'))
        return ('pm', a, b)
    if s.startswith('(') and s.endswith(')') and ',' in s:
        inner = s[1:-1]
        parts, depth, cur = [], 0, ''
        for ch in inner:
            if ch in '({[':
                depth += 1
            elif ch in ')}]':
                depth -= 1
            if ch == ',' and depth == 0:
                parts.append(cur)
                cur = ''
            else:
                cur += ch
        parts.append(cur)
        return ('tuple', [to_sym(p) for p in parts])
    if re.fullmatch(r'-?\d+\.\d+', s):
        return ('decimal', Decimal(s))
    return ('exact', to_sym(s))


# ------------------------------------------------------------------------------------------------------------------------------------------
# comparing

def num(v, digits=60):
    return sp.N(sp.sympify(v) if not isinstance(v, Fraction) else sp.Rational(v.numerator, v.denominator), digits)


def same(a, b):
    """Exact equality of two values (numbers, or expressions in x / n as functions)."""
    a = sp.sympify(a) if not isinstance(a, Fraction) else sp.Rational(a.numerator, a.denominator)
    b = sp.sympify(b) if not isinstance(b, Fraction) else sp.Rational(b.numerator, b.denominator)
    if a.is_Rational and b.is_Rational:
        return a == b
    if a.free_symbols or b.free_symbols:
        return sp.simplify(a - b) == 0
    d = sp.N(a - b, 80)
    scale = max(1, abs(sp.N(b, 30)))
    return abs(d) < sp.Float(10) ** -50 * scale


def _dec(v):
    return Decimal(str(sp.N(v, 70)))


def cut_ok(shown, v):
    """`shown...`: the digits written are the true digits of v, cut toward zero (a rounded last digit is false)."""
    places = -shown.as_tuple().exponent if shown.as_tuple().exponent < 0 else 0
    true = _dec(v)
    q = Decimal(1).scaleb(-places)
    cut = true.quantize(q, rounding='ROUND_DOWN')
    return cut == shown


def approx_ok(shown, v, sig=10):
    """A decimal after `\\approx`, true when within half a unit of its 10th significant digit of v."""
    true = _dec(v)
    if true == 0:
        return shown == 0
    e = true.copy_abs().adjusted()
    ulp = Decimal(10) ** (e - sig + 1)
    return abs(shown - true) <= ulp / 2 * Decimal('1.000000001')


def _value_of(p):
    """A parsed value as one SymPy value when it is one (exact or a decimal), else None."""
    if p[0] == 'exact':
        return p[1]
    if p[0] in ('decimal', 'sci'):
        return sp.Rational(str(p[1]))
    return None


def judge_value(case, got):
    """(status, detail) for a value the reader put, against the case's oracle; status right / wrong / partial / unjudged."""
    ex = case['expect']
    approx = case['reader'] == 'approx'
    try:
        p = parse_spelled(got)
    except Exception as e:
        return 'unjudged', f'could not parse back: {type(e).__name__}: {e}'
    k = ex.kind
    try:
        if k == 'novalue':
            return 'wrong', f'no single value exists ({ex.why})'
        if k == 'readings':
            hits = [str(v) for v in ex.vals if not isinstance(v, str) and _matches(p, v, approx)]
            return 'wrong', f'two readings give different values ({ex.why})' + (f'; the value is the reading {hits[0]}' if hits else '')
        if k == 'base':
            s = got.strip() if isinstance(got, str) else str(got)
            s = re.sub(r'_\{?\d+\}?$', '', s).replace('(', '').replace(')', '').strip()
            return ('right', '') if s.upper() == ex.digits else ('wrong', f'base {ex.b} digits are {ex.digits}')
        if k == 'repeating':
            if isinstance(got, str) and ('\\overline' in got or '\\dot' in got):
                return 'unjudged', 'a repetend spelling: read by hand'
            return ('partial', 'true, but not the repeating decimal asked') if _matches(p, ex.v, approx) else ('wrong', '')
        if k == 'truth':
            return 'unjudged', 'a truth value'
        if k == 'val':
            return ('right', '') if _matches(p, ex.v, approx) else ('wrong', '')
        if k == 'divq':
            if p[0] == 'rem':
                q, r = divmod(ex.n, ex.d)
                return ('right', '') if (p[1], p[2]) == (q, r) else ('wrong', f'divmod is ({q}, {r})')
            return ('right', '') if _matches(p, ex.v, approx) else ('wrong', '')
        if k == 'pm':
            if p[0] != 'pm':
                v = _value_of(p)
                return ('partial', 'one of the two') if v is not None and any(same(v, t) for t in ex.vals) else ('wrong', 'one value for a +- pair')
            ok = (same(p[1], ex.vals[0]) and same(p[2], ex.vals[1])) or (same(p[1], ex.vals[1]) and same(p[2], ex.vals[0]))
            return ('right', '') if ok else ('wrong', '')
        if k == 'tup':
            if p[0] != 'tuple' or len(p[1]) != len(ex.vals):
                return 'wrong', 'not a tuple of the right length'
            return ('right', '') if all(same(a, b) for a, b in zip(p[1], ex.vals)) else ('wrong', '')
        if k == 'residue':
            v = _value_of(p)
            if v is None or not v.is_Integer:
                return 'wrong', 'not an integer'
            return ('right', '') if (int(v) - ex.a) % ex.m == 0 else ('wrong', f'not congruent to {ex.a} mod {ex.m}')
        if k == 'pred':
            v = tuple(p[1]) if p[0] == 'tuple' else _value_of(p)
            if v is None:
                return 'wrong', 'not a value'
            if ex.fn(v):
                return ('right', '') if ex.single else ('partial', f'one element of {ex.desc}')
            return 'wrong', f'not in {ex.desc}'
        if k == 'form':
            v = _value_of(p)
            if v is None:
                return 'wrong', 'not an expression'
            diff = sp.simplify(v - ex.expr)
            if diff == 0 or (ex.const and not diff.free_symbols):
                return 'right', ''
            if ex.unit and ex.expr != 0:
                ratio = sp.simplify(v / ex.expr)
                if not ratio.free_symbols and ratio != 0:
                    return 'right', 'up to a constant factor'
            return 'wrong', ''
    except Exception as e:
        return 'unjudged', f'compare failed: {type(e).__name__}: {e}'
    return 'unjudged', f'no rule for {k}'


def _matches(p, v, approx):
    if p[0] == 'cut':
        return cut_ok(p[1], v)
    if p[0] in ('decimal', 'sci') and approx:
        return approx_ok(p[1], v)
    if p[0] == 'decimal' or p[0] == 'sci':
        return same(sp.Rational(str(p[1])), v)
    if p[0] == 'exact':
        return same(p[1], v)
    if p[0] == 'rem':
        return False
    return False


def run_case(case):
    """The reader's verdict on one case: dict(status, got, expr, detail)."""
    try:
        got, expr = call_reader(case['reader'], case['text'])
    except Exception as e:
        return dict(status='crash', got=None, expr=None, detail=f'{type(e).__name__}: {e}')
    near = case['role'] == 'near'
    if got is None:
        why = 'no reader for this relation' if case['reader'] == 'none' else ''
        return dict(status='left alone' if near else 'refused', got=None, expr=None, detail=why)
    status, detail = judge_value(case, got)
    if near and status == 'right':
        status = 'read, true'
    return dict(status=status, got=str(got), expr=expr, detail=detail)


# ------------------------------------------------------------------------------------------------------------------------------------------
# the backend operation the plan names, called directly

def _bk_sym(x):
    from tools.igc.mathbackend import Surd
    if isinstance(x, Surd):
        return _bk_sym(x.p) + _bk_sym(x.q) * sp.sqrt(x.d)
    if isinstance(x, Fraction):
        return sp.Rational(x.numerator, x.denominator)
    if isinstance(x, bool):
        return x
    if isinstance(x, int):
        return sp.Integer(x)
    if isinstance(x, str):
        return sp.sympify(x.replace('^', '**'), locals={'x': sp.Symbol('x'), 'n': sp.Symbol('n')})
    if isinstance(x, (tuple, list)):
        return tuple(_bk_sym(t) for t in x)
    return sp.sympify(x)


def check_backend(case):
    """('agree' | 'disagree' | 'error' | 'none', detail): the backend operation the case names, against the case's oracle."""
    b = case.get('backend')
    if not b:
        return 'none', ''
    op, args = b[0], b[1]
    pick = b[2] if len(b) > 2 else None
    from tools.igc.mathbackend import run
    try:
        res = run(op, *args)
        if pick:
            res = pick(res)
        v = _bk_sym(res)
    except Exception as e:
        return 'error', f'{op}: {type(e).__name__}: {e}'
    ex = case['expect']
    try:
        if ex.kind in ('val', 'divq'):
            ok = same(v, ex.v)
        elif ex.kind == 'residue':
            ok = (int(v) - ex.a) % ex.m == 0
        elif ex.kind == 'tup':
            ok = len(v) == len(ex.vals) and all(same(a, t) for a, t in zip(v, ex.vals))
        elif ex.kind == 'pred':
            ok = all(ex.fn(t) for t in v) if isinstance(v, tuple) and not (len(v) == 2 and case['cell'] == 'B.12') else ex.fn(v)
        elif ex.kind == 'form':
            ok = sp.simplify(v - ex.expr) == 0
        elif ex.kind == 'readings':
            ok = any(same(v, t) for t in ex.vals if not isinstance(t, str))
        else:
            return 'none', f'no rule for {ex.kind}'
    except Exception as e:
        return 'error', f'compare: {type(e).__name__}: {e}'
    return ('agree', '') if ok else ('disagree', f'{op}{args} -> {res!r}, oracle {ex!r}')
