"""question_work.py: the working of a question that is one fixed computation, one true line per operation (`--question-work`).

The question line (`--question-line`) puts `expr = value`; the working adds, after it, every operation of `expr` in the order it is
evaluated (operands before the operation, left before right, the usual precedence), each as `a op b = c` with `a`, `b` the values
already found and `c` computed exactly with Fraction. Nothing but equations: no words, no note, no invitation (the General Style). The
decomposition comes from the expression's own structure, not from what any model wrote. An integer division whose value is a
fraction also gets its reduction: `gcd(a, b) = g` and the reduced terms, and, for the whole expression's division, the quotient with
its remainder (`19*551216 + 1 = 10473105`). A literal `(-3)` is a number, not an
operation; `x*1` and `x/1` are left out (no new value). An expression with anything else (a root, a power with a fraction exponent,
a name) gets no working: the line alone.

The Python reference; the CUDAMathBackend path is to match it value for value before it runs there.
"""
import ast
from fractions import Fraction

OPS = {ast.Add: '+', ast.Sub: '-', ast.Mult: '*', ast.Div: '/'}
MAX_LINES = 24


def _spell(value):
    from tools.igc.tir4b import spelled
    return spelled(value)


def _operand(value):
    """A value as an operand: an integer bare, anything else (a negative, a fraction, a decimal) in parentheses."""
    s = _spell(value)
    return s if value.denominator == 1 and value >= 0 else f'({s})'


class _Steps(ast.NodeVisitor):
    def __init__(self, top=None):
        self.lines = []
        self.top = top   # the whole expression's node

    def value(self, node):
        if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
            return Fraction(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            if isinstance(node.operand, ast.Constant):
                v = self.value(node.operand)
                return -v if isinstance(node.op, ast.USub) else v
            v = self.value(node.operand)
            if isinstance(node.op, ast.USub):
                self.lines.append(f'-{_operand(v)} = {_spell(-v)}')
                return -v
            return v
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            a, b = self.value(node.left), self.value(node.right)
            op = OPS[type(node.op)]
            if op == '/' and b == 0:
                raise ZeroDivisionError
            c = {'+': a + b, '-': a - b, '*': a * b, '/': a / b if op == '/' else None}[op]
            if op == '/' and a.denominator == b.denominator == 1 and c.denominator != 1 and min(abs(a), abs(b)) > 1:
                self.division(abs(a.numerator), abs(b.numerator), node is self.top)
            left = f'{_operand(a)}{op}{_operand(b)}'
            if not (op in '*/' and b == 1) and not (op == '*' and a == 1) and left != _spell(c):   # `1/11 = 1/11`: no new value
                self.lines.append(f'{left} = {_spell(c)}')
            return c
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
            a, b = self.value(node.left), self.value(node.right)
            if b.denominator != 1 or abs(b) > 64:
                raise ValueError('a power software does not spell as a step')
            c = a ** int(b)
            self.lines.append(f'{_operand(a)}^{_operand(b)} = {_spell(c)}')
            return c
        raise ValueError(f'not an arithmetic node: {type(node).__name__}')

    def division(self, a, b, top):
        """An integer division that does not come out whole: the common divisor and the reduced terms (a fraction is reduced by the
        gcd), and, for the whole expression's own division, the quotient with its remainder (the value's mixed number), as
        `expr = value` lines (`gcd(171, 2221234) = 1`, `19*551216 + 1 = 10473105`)."""
        from math import gcd
        g = gcd(a, b)
        self.lines.append(f'gcd({a}, {b}) = {g}')
        if g > 1:
            self.lines.append(f'{a}/{g} = {a // g}')
            self.lines.append(f'{b}/{g} = {b // g}')
            a, b = a // g, b // g
        q, r = divmod(a, b)
        if q and top:
            self.lines.append(f'{b}*{q} + {r} = {a}')


def work_lines(expr, value=None):
    """The working of `expr` (plain notation, as question_read.read_exact gives it) as lines `a op b = c`, or [] when the expression
    holds anything but integers, + - * / and integer powers, its working is longer than MAX_LINES, or it is one line (one operation
    and no reduction: the question line again, nothing added). With `value`, the last line's result must be it (the question line's
    value), else []: a working that does not end at the line's value is never put."""
    text = expr.replace('^', '**').replace('×', '*').replace('÷', '/').strip()
    try:
        tree = ast.parse(text, mode='eval')
        steps = _Steps(tree.body)
        got = steps.value(tree.body)
    except (SyntaxError, ValueError, ZeroDivisionError, RecursionError, TypeError):
        return []
    if value is not None and got != Fraction(value):
        return []
    if len(steps.lines) < 2 or len(steps.lines) > MAX_LINES:
        return []
    return steps.lines
