"""wrong_answers.py: why each wrong answer on record is wrong (master plan T13; AGENTS.md "Evidence before mechanisms", 2026-11-25).

For every wrong answer of the stored runs, one class, decided in this order, with the evidence line:

1  a value MIP put or steered is wrong: every put / steered event's value computed again by the second evaluator
   (tools/igc/second_eval.py, written apart from the readers), else by plain Python (ast + Fraction, here); a stop finding.
2  the first false line is at a place a MIP reader reads and did not act on (which reader; why not: refused, tried-not-asserted,
   policy, flag off / not wired).
3  the first false line is at a place no MIP reader reads: its coverage cell (docs/plans/2026-11-25-math-coverage-plan.md, the
   object x operation x notation matrix) and whether the backend has the operation (computed-unreachable) or not (not computed).
4  no false line found; the final answer differs from the value the thinking reached: a transcription or form slip in the answer.
5  the answer follows a loop close, an answer close or a rewind: what the thinking held at the close and what the model answered.
6  no false line found and the method or the reading of the question is wrong (the model's reasoning; master plan M8's limit).
7  cannot tell (why).

"First false line" uses the strict checkers only, each line read as the checker reads it, and only lines the model asserts:
- closed_equation (D8): `N = d x q + r`, a factor pair, a factorization; `known` = the established numbers (closed_equation.Ledger);
- closed_relation (D1 / W4): order, `\\ne`, congruence, divisibility, membership, implication between closed numbers;
- symbolic_check (D1 / D3): identity, value through a binding, a solution put back;
- eq_strict (D1's readings, rebuilt here: D1's own script is not in the repository): every `=` / `\\approx` relation
  tools.igc.mathexpr.wrong_relations calls wrong, kept only when (a) the line asserts it (no `?`, no hypothesis or rejection word,
  the next line does not open with a rejection), (b) the second evaluator reads the expression, and (c) the written value is false
  under every reading D1 named: exact; a decimal with k places read as the rounded or cut form of any value within 10^-k; an integer
  written for a quotient read as its floor, ceiling or truncation; `...` a cut. A line with `\\approx`, `≈`, `~`, `about`,
  `roughly`, `approximately` or `estimate` is not read by eq_strict (a rounded operand).
A false line is "consequential" when what follows can use it: closed_equation's own `changes_conclusion`, closed_relation's,
symbolic_check's 'false' (asserted), and for eq_strict the wrong value written again later in the text. The class is decided on the
first consequential false line; the inconsequential ones before it are counted (D8: 827 false trial divisions change no conclusion).

The script proposes; the hand readings (`--readings`, results/wrong-answers/readings.json) confirm or override each class, give the
one-line reason read from the text, and say which mechanisms could have changed the answer and why. The report says which classes were
confirmed by reading. For `stdmath` (MATH-500) rows the report gives the id and the class only: no question or answer text.

Resumable: each answer's analysis is appended to <out>/progress.jsonl as it finishes; a restart skips the keys already there
(`--fresh` starts again); the progress file lives outside the repository (`--progress`, default
~/mip-work/wrong-answers/progress.jsonl) because it holds answer text of MATH rows. One tokenizer per process (the stand-in, tools/igc/stand_in_tokenizer.py), loaded only to read a question
from a record's prompt ids.

    python scripts/pc/wrong_answers.py [--keep DIR] [--tok DIR] [--out results/wrong-answers] [--readings FILE] [--date 2026-11-25]
                                       [--source NAME ...] [--fresh] [--report-only]

Development rows only: this finds where the work should go; it sets no rule and no threshold.
"""
import argparse
import ast
import json
import re
import sys
from collections import Counter, OrderedDict
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from tools.igc import closed_equation, closed_relation  # noqa: E402
from tools.igc.answer_class import classify_answer  # noqa: E402
from tools.igc.mathexpr import evaluate as m_evaluate, moduli_in, wrong_relations  # noqa: E402
from tools.igc.second_eval import NotRead, check as se_check, evaluate2  # noqa: E402
from tools.igc.standard_score import math_answer  # noqa: E402

KEEP = Path.home() / 'mip-work' / 'keep-2026-11-25'
CLASS_NAMES = OrderedDict([
    (1, 'a value MIP put or steered is wrong'),
    (2, 'first false line at a place a MIP reader reads, not acted on'),
    (3, 'first false line at a place no MIP reader reads'),
    (4, 'no false line; the answer differs from the value the thinking reached (transcription or form)'),
    (5, 'the answer follows a loop close, an answer close or a rewind'),
    (6, 'no false line; the method or the reading of the question is wrong'),
    (7, 'cannot tell'),
])
CLOSE_KINDS = ('loop close', 'answer close', 'answer rewind', 'hand-off close', 'hand-off close exact', 'quote cut')
# event kinds that never carry a value put into the text (answer_class.NON_VALUE_KINDS, plus `question quote`, which copies the question)
NON_VALUE = {'loop close', 'answer close', 'answer rewind', 'loop hint', 'loop block', 'question quote', 'output', 'line end',
             'letter count', 'closing line', 'closing line refused', 'quote cut', 'whole hint', 'hand-off close',
             'hand-off close exact'}


def sources(keep):
    """name -> (build label, [(run label, dir)], how the question is read, note). Builds are never pooled: one source, one label."""
    tc = ROOT / 'results' / 'token-channel'
    f10 = keep / 'f10res' / 'f10_full'
    s3 = keep / 'stage3bc_full' / 'stage3_out'
    am = ROOT / 'results' / 'arithmetic-mode'
    return OrderedDict([
        ('token-channel', ('4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer',
                           [(f'{s}/{a}', tc / s / a) for s in ('dev1', 'dev2', 'miss1') for a in ('a', 'b')], 'prompt',
                           'arm a without the channel (text puts), arm b with it; 25 questions in 6 families')),
        ('frozen10', ('4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4', [(a, f10 / a) for a in ('a', 'a2', 'a3')], f10 / 'rows.jsonl',
                      'arm CH (channel stack), 48 questions x 2 seeds in three parts; now development rows; records outside the repo')),
        ('stage3-forks', ('4B NVFP4 W4A8 · llama.cpp · prefix PC layer (miss1/a), continuation Colab L4',
                          [(a, s3 / a) for a in ('fork3b_base', 'fork3b_treat', 'fork3c_base', 'fork3c_treat')], 'prompt',
                          'fork tests continuing stored miss1/a prefixes (3B: --answer-rewind 2; 3C: loop trim); one build '
                          'continued by another machine, so never pooled with either')),
        ('arithmetic-mode', ('4B bf16 GGUF · llama.cpp · 5060 Ti', [(a, am / a) for a in ('pc4-base', 'pc9-handoff')], None,
                             'thinking off, greedy, a 4,096-token cap (an old text-mode arm, before the full-context rule); '
                             'the question is not on record')),
    ])


# ------------------------------------------------------------------------------------------------------------------------ values

def plain_value(expr):
    """The expression's value by Python's ast with every number a Fraction (+ - * / ^ and brackets), or None. Written apart from the
    repository's evaluators, as the fallback when the second evaluator does not read a notation."""
    s = (expr.replace('\\times', '*').replace('\\cdot', '*').replace('\\div', '/').replace('^', '**').replace('×', '*')
         .replace('÷', '/').replace('−', '-').replace('{', '(').replace('}', ')').replace('$', ''))

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            return Fraction(ast.get_source_segment(s, n))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            v = ev(n.operand)
            return -v if isinstance(n.op, ast.USub) else v
        if isinstance(n, ast.BinOp):
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Add):
                return a + b
            if isinstance(n.op, ast.Sub):
                return a - b
            if isinstance(n.op, ast.Mult):
                return a * b
            if isinstance(n.op, ast.Div):
                return a / b
            if isinstance(n.op, ast.Pow) and b.denominator == 1 and abs(b) <= 64:
                return a ** int(b)
        raise ValueError('not read')
    try:
        return ev(ast.parse(s, mode='eval'))
    except (SyntaxError, ValueError, ZeroDivisionError, TypeError):
        return None


_FRAC = re.compile(r'^(-?)\\[dt]?frac\{(-?\d+)\}\{(-?\d+)\}$')
_MIXED = re.compile(r'^(-?)(\d+)\s*\\[dt]?frac\{(\d+)\}\{(\d+)\}$')


def value_of(s):
    """A Fraction for an answer or a gold string that spells a rational number, else None: an integer, a decimal (thousands commas
    dropped), a/b, \\frac{a}{b}, a mixed number `A \\frac{b}{c}` (its usual reading A + b/c)."""
    if s is None:
        return None
    t = s.strip().strip('$').strip()
    t = re.sub(r'^\\boxed\{(.*)\}$', r'\1', t).strip()
    t = t.replace('\\left', '').replace('\\right', '').replace('\\!', '').replace(' ', '').replace('{,}', '')
    t = re.sub(r'(?<=\d),(?=\d{3}\b)', '', t)
    m = _FRAC.match(t)
    if m:
        v = Fraction(int(m.group(2)), int(m.group(3)))
        return -v if m.group(1) else v
    m = _MIXED.match(s.strip().strip('$').strip())
    if m:
        v = int(m.group(2)) + Fraction(int(m.group(3)), int(m.group(4)))
        return -v if m.group(1) else v
    try:
        return Fraction(t)
    except (ValueError, ZeroDivisionError):
        return None


def decimal_relation(ans, gold_value):
    """How a decimal answer stands to a rational gold: 'cut' (the gold's digits cut toward zero at the places written, with or without
    `...`), 'rounded' (rounded there), or None."""
    if gold_value is None or ans is None:
        return None
    t = ans.strip().strip('$').replace(' ', '')
    t = re.sub(r'\\(?:ldots|dots|cdots)|…', '...', t)
    m = re.match(r'^(-?\d+)\.(\d+)(\.\.\.)?$', t)
    if not m:
        return None
    k = len(m.group(2))
    d = Fraction(m.group(1) + '.' + m.group(2))
    u = Fraction(1, 10 ** k)
    cut = int(abs(gold_value) / u) * u * (1 if gold_value >= 0 else -1)
    if d == cut:
        return 'cut'
    if abs(d - gold_value) <= u / 2:
        return 'rounded'
    return None


# ------------------------------------------------------------------------------------------------------------------------ the checkers

# a rounded operand: the words that say the line works with rounded numbers (`\approx` itself is read: its written decimal is held to
# the places written, as D1 read it)
_APPROX = re.compile(r'\\sim\b|~|\babout\b|\broughly\b|\bapproximately\b|\bestimat', re.I)
_HYPO = closed_equation._HYPOTHESIS
_REJ = closed_equation._REJECT
_NEXT_REJECT = re.compile(r"(?i)^\s*(?:[*\-]\s*)?(?:no\b|nope|wait|wrong|oops|hmm|actually|that's wrong|incorrect|let me (?:re)?check)")


def _asserted(line, expr, nxt):
    """D1's "asserted": no `?` on the line, no hypothesis word before the relation, no rejection after it, the next line does not
    open with a rejection."""
    if '?' in line:
        return False
    at = line.find(expr) if expr else -1
    head, tail = (line[:at], line[at + len(expr):]) if at >= 0 else ('', line)
    if _HYPO.search(head) or _REJ.search(tail):
        return False
    return not _NEXT_REJECT.search(nxt or '')


def _written(wrote):
    """The value written after the relation, as a Fraction, with its places (k) when it is a decimal and whether it is cut (`...`)."""
    w = wrote.strip().strip('$').strip()
    w = re.sub(r'\\(?:ldots|dots|cdots)|…', '...', w)
    cut = w.endswith('...')
    w = w.rstrip('.').strip() if cut else w
    w = w.replace(',', '').replace('{,}', '').replace('\\,', '')
    m = re.match(r'^-?\d+\.(\d+)$', w)
    places = len(m.group(1)) if m else None
    v = value_of(w)
    return v, places, cut


def eq_strict(line, nxt='', moduli=()):
    """[(expr, wrote, right value)] for each `=` relation on the line false under every reading D1 named (see the module's doc)."""
    if _APPROX.search(line):
        return []
    out = []
    try:
        found = wrong_relations(line, moduli)
    except Exception:   # noqa: BLE001 - a reader crash is no verdict
        return []
    for expr, wrote, _right in found:
        if '\\pmod' in wrote or '\\equiv' in line:
            continue   # congruences are closed_relation's
        if not _asserted(line, expr, nxt) or two_readings(expr) or not _ends_side(line, expr, wrote):
            continue
        try:
            mine = evaluate2(expr)
        except (NotRead, ZeroDivisionError, OverflowError, RecursionError, ValueError):
            mine = plain_value(expr)
        if not isinstance(mine, Fraction) and not isinstance(mine, int):
            continue
        mine = Fraction(mine)
        w, places, cut = _written(wrote)
        if w is None:
            continue
        if w == mine:
            continue
        if places is not None or cut:
            u = Fraction(1, 10 ** (places or 0))
            if abs(w - mine) <= u:
                continue   # a rounded or cut decimal of the value
        if w.denominator == 1 and mine.denominator != 1:
            fl = mine.numerator // mine.denominator
            if w in (fl, fl + 1, int(mine)):
                continue   # an integer quotient: floor, ceiling or truncation
        out.append((expr, wrote, mine))
    seen = {e for e, _w, _r in out}
    for expr, wrote, mine in decimal_relations(line):   # a decimal trailing off with wrong digits (wrong_relations lets it pass)
        if expr not in seen and _asserted(line, expr, nxt) and not two_readings(expr):
            out.append((expr, wrote, mine))
    return out


# the written decimal must end its side: no operator, power of ten or percent after it (`7.69842... \\times 10^{-5}` is no decimal side)
_CONTINUES = r'(?!\s*(?:\\times|\\cdot|×|\*|/|\^|\\%|%|[eE][-+]?\d|\+|-\s*[\d(\\]|\d|\.\.))'
_DEC_AFTER = re.compile(r'(?:\\approx|≈|=)\s*\$?\s*(-?\d+\.\d+)(?!\d)\s*(\.\.\.|\\ldots|\\dots|…)?' + _CONTINUES)


def _ends_side(line, expr, wrote):
    """True when the written value ends its side of the relation (no operator continues it): `= -1.107 + 1.571` is a chain's
    next expression, not the value -1.107."""
    at = line.find(expr)
    w = wrote.strip()
    j = line.find(w, at + len(expr) if at >= 0 else 0)
    if j < 0:
        return True
    return re.match(_CONTINUES, line[j + len(w):]) is not None


def decimal_relations(line):
    """[(expr, wrote, value)] for each `EXPR = d` or `EXPR \\approx d` on the line with d a decimal (cut with `...` or not) that is
    neither the rounded nor the cut form of the value at the places written: |d - value| > 10^-k. The expression is the one the `=`
    reader would take before the relation (mathexpr.expression_before); its value is computed again by the second evaluator."""
    from tools.igc.mathexpr import expression_before
    out = []
    for m in _DEC_AFTER.finditer(line):
        try:
            got = expression_before(line[:m.start()])
        except Exception:   # noqa: BLE001
            got = None
        if not got:
            continue
        expr = got[0]
        try:
            v = evaluate2(expr)
        except (NotRead, ZeroDivisionError, OverflowError, RecursionError, ValueError):
            continue
        if not isinstance(v, (Fraction, int)):
            continue
        d = Fraction(m.group(1))
        k = len(m.group(1).split('.')[1])
        if abs(d - Fraction(v)) > Fraction(1, 10 ** k):
            out.append((expr, m.group(1) + (m.group(2) or ''), Fraction(v)))
    return out


def _sym_findings(text):
    try:
        from tools.igc.symbolic_check import read_text
        return [(i, f) for i, f in read_text(text) if f.verdict == 'false' and f.asserted]
    except Exception:   # noqa: BLE001
        return []


def false_lines(question, thinking, answer_part, events=(), arm=None, limit=None):
    """Every false asserted line the strict checkers find, in text order: dicts with part, line number, checker, the line, reason,
    consequential, reader (the MIP reader that reads this place) and why it did not act."""
    arm = arm or {}
    out = []
    put_exprs = {}
    for e in events or ():
        if e.get('expr'):
            put_exprs.setdefault(re.sub(r'\s+', '', e['expr']), []).append(e)
    for part, text in (('thinking', thinking), ('answer', answer_part)):
        if not text:
            continue
        lines = text.split('\n')
        ledger = closed_equation.Ledger(question or '')
        steered = set()
        for e in events or ():
            if e.get('kind') in ('steered value', 'inline value', 'question value') and not e.get('dropped') and e.get('done', True):
                steered |= closed_equation.integers_in(str(e.get('value') or ''))
        sym = {}
        for i, f in _sym_findings(text):
            sym.setdefault(i, []).append(f)
        before_chars = 0
        for i, ln in enumerate(lines):
            if limit and len(out) >= limit:
                return out
            prev = lines[i - 1] if i else ''
            nxt = next((x for x in lines[i + 1:i + 4] if x.strip()), '')
            known = ledger.known()
            if any(c in ln for c in '=<>≡≠∣\\'):
                for v in _safe(closed_equation.check_line, ln, known, None, prev):
                    if v.status == 'false':
                        cc = closed_equation.changes_conclusion(v)
                        out.append(dict(part=part, line=i, checker='closed_equation', text=ln.strip(), reason=v.reason,
                                        form=v.form, consequential=cc,
                                        right=(f'{v.step_back.num.text} -> {v.step_back.text}' if v.step_back else None),
                                        reader='closed_equation (D8)',
                                        why='policy: D8 counts a remainder wrong while nonzero both ways, acts on none' if not cc
                                        else 'not wired in these runs (D8 reader built 2026-11-25, after them)'))
                ctx = text[max(0, before_chars - 3000):before_chars]
                for v in _safe(closed_relation.check_line, ln, nxt, ctx):
                    if v.status == 'false':
                        out.append(dict(part=part, line=i, checker='closed_relation', text=ln.strip(), reason=v.reason, form=v.kind,
                                        consequential=closed_relation.changes_conclusion(v),
                                        right=None, reader='closed_relation (D1/W4)', why='not wired in these runs (built after them)'))
                for f in sym.get(i, ()):
                    out.append(dict(part=part, line=i, checker='symbolic_check', text=ln.strip(), reason=f.reason, form=f.kind,
                                    consequential=True, right=f.right_value, reader='symbolic_check (D1/D3)',
                                    why='not wired in these runs (built after them)'))
                if '=' in ln or '\\approx' in ln or '≈' in ln:
                    mods = moduli_in(text[max(0, before_chars - 3000):before_chars])
                    for expr, wrote, right in eq_strict(ln, nxt, mods):
                        later = text[before_chars + len(ln):]
                        wnum = re.sub(r'[^\d.\-/]', '', wrote).rstrip('.')
                        cons = bool(wnum) and re.search(r'(?<![\d.])' + re.escape(wnum) + r'(?![\d])', later) is not None
                        rec = dict(part=part, line=i, checker='eq_strict', text=ln.strip(), reason=f'`{expr}` is {right}, written {wrote}',
                                   form='=', consequential=cons, right=str(right))
                        rec.update(_eq_reader(expr, put_exprs, arm, part, ln))
                        out.append(rec)
            _safe(ledger.feed, ln)
            ledger.add(closed_equation.integers_in(ln) & steered)
            before_chars += len(ln) + 1
    return out


def _safe(fn, *a):
    try:
        return fn(*a)
    except Exception:   # noqa: BLE001 - a checker crash is no verdict
        return []


def _eq_reader(expr, put_exprs, arm, part='thinking', line=''):
    """Which MIP reader reads the left side of a false `=` (or `\\approx`) and why it did not act there."""
    try:
        mine = m_evaluate(expr)
    except Exception:   # noqa: BLE001
        mine = None
    if mine is None:
        return dict(reader=None, why='the `=` reader (mathexpr) refuses this notation', cell=cell_of(expr))
    approx = '\\approx' in line or '≈' in line
    reader = '`\\approx` reader (--approx-put)' if approx else '`=` reader (inline value)'
    if not (arm.get('inline_calc') or arm.get('channel') or arm.get('approx_put')):
        return dict(reader=reader, why='flag off: no MIP reader acts in this arm (control)')
    if part == 'answer' and arm.get('think_only') and not arm.get('no_think'):
        return dict(reader=reader, why='policy: MIP steers in the thinking only; this line is in the final answer')
    if approx and not arm.get('approx_put'):
        return dict(reader=reader, why='flag off: --approx-put not in this arm')
    evs = put_exprs.get(re.sub(r'\s+', '', expr), [])
    if any(e.get('dropped') or e.get('withheld') or e.get('refused') for e in evs):
        return dict(reader=reader, why='refused / dropped at this expression (see the event)')
    if evs:
        return dict(reader=reader, why='a value was put at this expression elsewhere; not at this line')
    if not (arm.get('inline_calc') or arm.get('channel')):
        return dict(reader=reader, why='flag off: no inline value in this arm')
    return dict(reader=reader, why='no put recorded at this expression (the `=` was no trigger: mid-chain, after a put, or a guard '
                                   'held it)')


def cell_of(text):
    """The coverage cell a line's notation falls in (coverage plan section 3), by the notation alone."""
    t = text
    if re.search(r'\\sqrt|√', t):
        return 'A.9'
    if re.search(r'\\equiv|\\pmod|\bmod\b', t):
        return 'B.6'
    if re.search(r'\brem\b|remainder|\\text\{\s*R', t):
        return 'A.2'
    if re.search(r'\d\s*\\[dt]?frac|\d\s+\d+/\d+', t):
        return 'A.6'
    if re.search(r'\\[dt]?frac|\d\s*/\s*\d', t):
        return 'A.4'
    if re.search(r'\d\.\d', t):
        return 'A.5'
    if re.search(r'\^', t):
        return 'A.7'
    if re.search(r'[a-zA-Z]', re.sub(r'\\[a-zA-Z]+', '', t)):
        return 'C.4'
    return 'A.1'


def coverage_cells(path=None):
    """cell id -> status from the coverage plan's matrix (its English table: the column after the readers)."""
    path = path or ROOT / 'docs' / 'plans' / '2026-11-25-math-coverage-plan.md'
    out = {}
    try:
        for ln in Path(path).read_text(encoding='utf-8').splitlines():
            m = re.match(r'^\| ([A-T]\.\d+) \|', ln)
            if m and m.group(1) not in out:
                cols = [c.strip() for c in ln.strip().strip('|').split('|')]
                st = next((c for c in cols if c in ('covered', 'computed, unreachable', 'not computed')), None)
                if st:
                    out[m.group(1)] = st
    except OSError:
        pass
    return out


# ------------------------------------------------------------------------------------------------------------------------ one answer

def puts_checked(events):
    """Every value MIP put or steered into the text (not dropped, withheld, refused or declined), checked again: (event, verdict,
    detail). verdict 'agree' | 'differ' | 'not read'."""
    out = []
    for e in events or ():
        if e.get('kind') in NON_VALUE or 'expr' not in e or 'value' not in e:
            continue
        if e.get('dropped') or e.get('withheld') or e.get('refused') or e.get('declined'):
            continue
        try:
            verdict, mine, detail = se_check(e['expr'], e['value'])
            if verdict == 'differ' and 'approx' in str(e.get('what') or e.get('kind')):
                # `--approx-put` spells a value rounded to 10 significant digits after `\approx`: right when the exact value
                # rounds to it at the places written (half a unit of the last place)
                ev = _exact_of(e['expr'])
                sm = re.match(r'^\s*(-?\d+(?:\.(\d+))?)\s*(?:\\times|×)\s*10\^\{?(-?\d+)\}?\s*$', e['value'])
                if sm:   # a mantissa times a power of ten: half a unit of the mantissa's last place, scaled
                    wv = Fraction(sm.group(1)) * Fraction(10) ** int(sm.group(3))
                    k = len(sm.group(2) or '') - int(sm.group(3))
                else:
                    wv = value_of(e['value'])
                    k = len(e['value'].split('.')[1]) if '.' in e['value'] else 0
                if ev is not None and wv is not None and abs(ev - wv) <= Fraction(1, 2) * Fraction(10) ** (-k):
                    verdict, detail = 'agree', 'rounded at the places written'
            out.append((e, verdict, f'second evaluator {mine}' + (f' ({detail})' if detail else '')))
            continue
        except (NotRead, ZeroDivisionError, OverflowError, RecursionError, ValueError) as why:
            reason = str(why)
        pv, wv = plain_value(e['expr']), value_of(e['value'])
        if pv is not None and wv is not None:
            out.append((e, 'agree' if pv == wv else 'differ', f'plain Python {pv} (second evaluator: {reason})'))
        else:
            out.append((e, 'not read', reason))
    return out


def _exact_of(expr):
    try:
        v = evaluate2(expr)
    except (NotRead, ZeroDivisionError, OverflowError, RecursionError, ValueError):
        v = plain_value(expr)
    return Fraction(v) if isinstance(v, (Fraction, int)) else None


def two_readings(expr):
    """A notation with two readings (C6, I9): `a / b \\times 10^k` (strict left to right, or b x 10^k as the divisor), a trig function
    of a bare number (degrees or radians)."""
    if re.search(r'/[^/]*?(?:\\times|\*|\\cdot)\s*10\s*\^', expr) or re.search(r'\\div[^/]*?(?:\\times|\*|\\cdot)\s*10\s*\^', expr):
        return 'a / b x 10^k: (a/b) x 10^k or a / (b x 10^k)'
    if re.search(r'\\(?:sin|cos|tan)\s*\(?\s*\d', expr) and not re.search(r'\\circ|°|\\pi', expr):
        return 'a trig function of a bare number: degrees or radians'
    return None


def split_text(text):
    """(thinking, answer part). A record with thinking off has no `</think>`: all of it is the answer part."""
    if '</think>' in text:
        th, ans = text.split('</think>', 1)
        return th, ans
    return '', text


def final_answer(text):
    t = text if '</think>' in text else '</think>' + text
    try:
        return math_answer(t)
    except Exception:   # noqa: BLE001
        return None


_NUM = re.compile(r'(-?)\\[dt]?frac\{(-?\d+)\}\{(\d+)\}|(-?\d[\d,]*(?:\.\d+)?)(?:\s*/\s*(\d+))?')


def rationals_in(text):
    """(start, Fraction) for every number, a/b and \\frac{a}{b} a text writes."""
    out = []
    for m in _NUM.finditer(text):
        try:
            if m.group(2):
                v = Fraction(int(m.group(2)), int(m.group(3)))
                out.append((m.start(), -v if m.group(1) else v))
            else:
                n = m.group(4).replace(',', '')
                v = Fraction(n) / int(m.group(5)) if m.group(5) and int(m.group(5)) else Fraction(n)
                out.append((m.start(), v))
        except (ValueError, ZeroDivisionError):
            pass
    return out


def norm(s):
    return re.sub(r'\s+|\\left|\\right|\$|\\,|\\!|\{|\}', '', (s or '')).replace('\\dfrac', '\\frac').replace('*', '')


_CONCLUDES = re.compile(r'(?:=|\\boxed\{|\bis|\\approx|:)\s*\$*\s*\(?\s*$')


def written_in(text, gold, gold_value):
    """The first offset where the text writes the gold as a result: right after `=`, `is`, `:` or inside a box, as its value or its
    spelling. A restatement of the question (`-171/2221234` for `Divide -171 by 2221234`) is not a result. A gold spelled with
    `sqrt(n)` is also looked for as `\\sqrt{n}`; the offset of a spelling match is into the text with spaces and braces dropped."""
    if gold_value is not None:
        for at, v in rationals_in(text):
            if v == gold_value and _CONCLUDES.search(text[max(0, at - 12):at]):
                return at
    g = norm(re.sub(r'sqrt\((\d+)\)', r'\\sqrt\1', gold))
    if len(g) >= 3:
        t = norm(text)
        i = t.find(g)
        while i >= 0:
            if re.search(r'(?:=|boxed|is|:)$', t[max(0, i - 6):i]):
                return min(i, max(0, len(text) - 1))
            i = t.find(g, i + 1)
    return None


def thinking_value(thinking):
    """The value the thinking reached: its last \\boxed, else its last `answer is ...` / `result is ...` phrase."""
    boxes = re.findall(r'\\boxed\{((?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*)\}', thinking)
    if boxes:
        return boxes[-1].strip()
    m = list(re.finditer(r'(?i)(?:final answer|the answer|the result|result) (?:is|=|:)\s*:?\s*\$*([^$\n]{1,80})', thinking))
    if m:
        return m[-1].group(1).strip().rstrip('.')
    return None


def analyze(ans):
    """The automatic part of the reading of one answer (a dict that json can write)."""
    text = ans['text'] or ''
    thinking, answer_part = split_text(text)
    events = ans.get('events') or []
    gold = ans['gold']
    gv = value_of(gold)
    fin = final_answer(text)
    fv = value_of(fin)
    rel = None
    if fin is None:
        rel = 'no final answer'
    elif gv is not None and fv is not None and fv == gv:
        rel = 'same value, another form' if norm(fin) != norm(gold) else 'same'
    elif gv is not None:
        d = decimal_relation(fin, gv)
        rel = f'decimal {d} from the gold' if d else 'differs'
    else:
        rel = 'differs' if norm(fin) != norm(gold) else 'same spelling'
    puts = puts_checked(events)
    bad = [dict(kind=e.get('kind'), what=e.get('what'), expr=e['expr'], value=e['value'], at=e.get('at'), verdict=v, detail=d,
                two_readings=two_readings(e['expr'])) for e, v, d in puts if v == 'differ']
    fl = false_lines(ans.get('question') or '', thinking, answer_part, events, ans.get('arm') or {}) if not ans['right'] else []
    closes = [dict(kind=e['kind'], at=e.get('at'), model_tokens=e.get('model_tokens'), cut_tokens=e.get('cut_tokens'))
              for e in events if e.get('kind') in CLOSE_KINDS]
    if finish_stuck(ans):
        closes.append(dict(kind='stuck (the repeat check stopped the answer)', at=None, model_tokens=ans.get('tokens'),
                           cut_tokens=None))
    hedge = hedged(answer_part, gv)
    tv = thinking_value(thinking)
    gw = written_in(thinking, gold, gv) if thinking else None
    fw = written_in(thinking, fin or '', fv) if thinking and fin else None
    return dict(key=ans['key'], source=ans['source'], run=ans['run'], qid=ans['qid'], family=ans['family'], sample=ans['sample'],
                right=ans['right'], finish=ans['finish'], tokens=ans.get('tokens'), gold=gold, final=fin, final_vs_gold=rel,
                puts=len(puts), puts_differ=bad, puts_not_read=sum(1 for p in puts if p[1] == 'not read'),
                false_lines=fl[:40], n_false=len(fl), closes=closes, thinking_value=tv,
                thinking_value_is_gold=(value_of(tv) == gv if gv is not None and value_of(tv) is not None else norm(tv) == norm(gold)
                                        if tv else None),
                gold_in_thinking=None if gw is None else min(1.0, round(gw / max(1, len(thinking)), 3)),
                final_in_thinking=fw is not None, thinking_chars=len(thinking), hedge=hedge,
                fixed=ans.get('fixed'), answer_class=ans.get('answer_class'))


def finish_stuck(ans):
    return str(ans.get('finish')) == 'stuck'


_BOX = re.compile(r'\\boxed\{((?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*)\}')


def hedged(answer_part, gold_value):
    """When the answer's last line with a box holds two or more different boxes (a hedge, which the rule reads as no answer): each
    box with how it stands to the gold ('equal' value, a 'cut' or 'rounded' decimal of it, or 'differs'); else None."""
    lines = [x for x in (answer_part or '').split('\n') if '\\boxed{' in x]
    if not lines:
        return None
    boxes = _BOX.findall(lines[-1])
    if len({b.replace(' ', '') for b in boxes}) < 2:
        return None
    out = []
    for b in boxes:
        v = value_of(b)
        rel = 'equal' if v is not None and gold_value is not None and v == gold_value else (
            decimal_relation(b, gold_value) or 'differs')
        out.append((b, rel))
    return out


def propose(res):
    """(primary class, secondary classes, evidence) proposed from the automatic reading, in the brief's order."""
    sec = []
    if res['closes']:
        sec.append(5)
    if res['final_vs_gold'] in ('same', 'same spelling'):   # not a wrong answer at all: the rule's extraction
        return 7, sec, f"the rule scored it wrong, but the final answer `{res['final']}` is the gold: the scorer, not the model"
    real_bad = [p for p in res['puts_differ'] if not p['two_readings']]
    if res['puts_differ']:
        p = (real_bad or res['puts_differ'])[0]
        ev = f"{p['kind']} `{p['expr']}` put as {p['value']}: {p['detail']}" + (f" (two readings: {p['two_readings']})"
                                                                                  if p['two_readings'] else '')
        if real_bad:
            return 1, sec, ev
        sec.append(1)
    cons = [f for f in res['false_lines'] if f['consequential']]
    if cons:
        f = cons[0]
        n_before = res['false_lines'].index(f)
        ev = (f"{f['part']} line {f['line']}: {f['checker']} false ({f['reason']}): `{f['text'][:160]}`"
              + (f"; {n_before} inconsequential false line(s) before it" if n_before else ''))
        if f.get('reader'):
            return 2, sec, ev + f"; reader {f['reader']}, not acted: {f['why']}"
        return 3, sec, ev + f"; cell {f.get('cell')}"
    rel = res['final_vs_gold']
    if rel in ('same', 'same spelling'):
        return 7, sec, f"the rule scored it wrong, but the final answer `{res['final']}` is the gold: the scorer, not the model"
    if rel == 'same value, another form':
        return 4, sec, f"final `{res['final']}`: the gold's value in a form the rule does not read (gold `{res['gold']}`)"
    hedge = res.get('hedge')
    if hedge and all(r != 'differs' for _b, r in hedge):
        return 4, sec, 'a hedge of two forms, each the gold or its cut / rounded decimal: ' + '; '.join(f'`{b}` {r}' for b, r in hedge)
    if rel and rel.startswith('decimal') and not res['closes']:
        return 4, sec, f"final `{res['final']}`: {rel} (gold `{res['gold']}`): a decimal for an exact value"
    if res['thinking_value'] and res['thinking_value_is_gold'] and rel in ('differs', 'no final answer'):
        return 4, sec, f"the thinking reached `{res['thinking_value']}` (the gold); the answer is `{res['final']}`"
    if res['closes']:
        c = res['closes'][0]
        held = 'the gold written in the thinking' if res['gold_in_thinking'] is not None else 'no gold value in the thinking'
        return 5, [s for s in sec if s != 5], f"{c['kind']} at token {c.get('model_tokens')}; {held}; answered `{res['final']}`"
    if str(res.get('finish')) == 'length':
        return 7, sec, 'cut by the token cap with no final answer: what it would have answered is not on record'
    if res['final'] is None:
        return 7, sec, 'no final answer and no close event'
    return 6, sec, f"no false line found; answered `{res['final']}`, thinking reached `{res['thinking_value']}`"


# ------------------------------------------------------------------------------------------------------------------------ loading

def _qid(rid):
    """The question id of a record id: a fork's `miss1_a__dm_div_big-4138#0__lt` is `dm_div_big-4138`."""
    q = rid.split('__')[1] if '__' in rid else rid
    return q.split('#')[0]


def family_of(qid):
    return qid.rsplit('-', 1)[0]


class Questions:
    """A question by id: from a rows file, else decoded from a record's prompt ids (one stand-in tokenizer per process)."""

    def __init__(self, tok_dir):
        self.tok_dir, self.tok = tok_dir, None

    def decode(self, ids):
        if self.tok is None:
            from tools.igc.stand_in_tokenizer import AutoTokenizer
            self.tok = AutoTokenizer.from_pretrained(str(self.tok_dir))
        p = self.tok.decode(ids)
        return p.split('<|im_start|>user\n', 1)[-1].split('<|im_end|>')[0]


def answers(name, spec, questions):
    build, runs, how, _note = spec
    rows = {}
    if isinstance(how, Path) and how.exists():
        for ln in how.read_text(encoding='utf-8').splitlines():
            if ln.strip():
                x = json.loads(ln)
                rows[x['id']] = x['question']
    for label, d in runs:
        if not (d / 'records.json').exists():
            continue
        arm = json.loads((d / 'arm.json').read_text(encoding='utf-8')) if (d / 'arm.json').exists() else {}
        prompts = {}
        if how == 'prompt' and (d / 'ids.jsonl').exists():
            for ln in (d / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
                if ln.strip():
                    x = json.loads(ln)
                    prompts.setdefault(x['id'], x['prompt_ids'])
        for r in json.loads((d / 'records.json').read_text(encoding='utf-8')):
            qid = _qid(r['id'])
            q = rows.get(r['id']) or rows.get(qid)
            if q is None and r['id'] in prompts:
                q = questions.decode(prompts[r['id']])
            yield dict(key=f"{name}:{label}:{r['id']}#{r['sample']}", source=name, run=label, build=build, rid=r['id'], qid=qid,
                       family=family_of(qid), sample=str(r['sample']), right=r['right'] in (True, 'True', 'true', 1),
                       finish=r.get('finish'), tokens=r.get('tokens'), text=r.get('text') or '', events=r.get('events') or [],
                       gold=str(r.get('answer')), question=q, arm=arm, suite=r.get('suite'))


def fixed_of(question):
    if not question:
        return None
    try:
        from tools.igc.question_read import read_exact
        return read_exact(question) is not None
    except Exception:   # noqa: BLE001
        return None


def answer_class_of(ans):
    try:
        return classify_answer(dict(text=ans['text'], events=ans['events']))
    except Exception:   # noqa: BLE001
        return 'model_own'


# ------------------------------------------------------------------------------------------------------------------------ report

MECHS = OrderedDict([
    ('I6', 'I6 closing line as wired (`--closing-line`: the question\'s fixed computation and its value before a loop close)'),
    ('I6+fact', 'I6 with another computed fact (lowest terms / gcd = 1, the mixed number, the repeating decimal)'),
    ('I1', 'I1 the class of equal forms and the form the question asks for'),
    ('I2', 'I2 the repetend (repeating decimal steered in the thinking)'),
    ('D2', 'D2 step back on a false closed equation'),
    ('D8', "D8's policy (act only where the slip changes what follows)"),
    ('L3', 'L3 close when the asked value is written and verified'),
    ('L4', 'L4 the doubt about how the question reads'),
    ('L5/G5', 'L5 / G5 the algorithm executor (trial division, long division, Euclid)'),
    ('G1', 'G1 the verifier (roots put back, identity at points, small cases)'),
    ('G6', 'G6 the enumerator as a check'),
    ('two-evaluators', '`--two-evaluators` (refuse a put the second evaluator reads otherwise)'),
    ('stream-early', 'the stream loop detectors acting earlier (S2 `--stream-act`)'),
    ('verified-close', '`--verified-close` (software writes the verified value at the answer close)'),
    # built but off in some of these runs (the arm's flags say which)
    ('approx-put', '`--approx-put` on (the value after `\\approx`, A.16)'),
    ('letter-count', '`--letter-count` on (the letters of the question\'s string counted)'),
])


def reading_for(key, readings):
    """The hand reading of one answer: its exact key, else the first pattern key (fnmatch, `*`) that matches, in file order."""
    from fnmatch import fnmatchcase
    if key in readings:
        return readings[key]
    for k, v in readings.items():
        if '*' in k and fnmatchcase(key, k):
            return v
    return {}


def is_math_row(row):
    return row['family'] == 'stdmath' or str(row.get('suite')) == 'stdmath'


def build_report(results, readings, specs, date, right_stats):
    """(markdown, json) of the report."""
    rows = []
    for res in results:
        if res['right']:
            continue
        p, sec, ev = propose(res)
        rd = reading_for(res['key'], readings)
        row = dict(res)
        row.update(proposed=p, proposed_secondary=sec, proposed_evidence=ev,
                   cls=rd.get('class', p), secondary=rd.get('secondary', sec), confirmed=bool(rd.get('class')),
                   reading=rd.get('reading'), evidence=rd.get('evidence') or ev, reach=rd.get('reach') or {})
        rows.append(row)
    md = [f'# Why each wrong answer is wrong (T13), {date}', '',
          'Master plan T13; `AGENTS.md`, "Evidence before mechanisms". Script: `scripts/pc/wrong_answers.py`; hand readings: '
          '`results/wrong-answers/readings.json`. Development rows only: they find where the work should go, they set no rule. '
          'For `stdmath` (MATH-500) rows only the id and the class are given. "Confirmed" means the class was read in the text; '
          '"script" means the script\'s proposal stands unread.', '']
    if readings.get('_summary'):   # the findings read by hand, written in readings.json so the page is rebuilt from files
        md += ['## What the wrong answers say', ''] + [f'- {x}' for x in readings['_summary']] + ['']
    md += ['## Classes', ''] + [f'{k}. {v}' for k, v in CLASS_NAMES.items()] + ['']
    out_json = dict(date=date, sources={}, answers=[], ordering={})
    for name, spec in specs.items():
        build, runs, _how, note = spec
        rs = [r for r in rows if r['source'] == name]
        st = right_stats.get(name, {})
        md += [f'## {name}: {build}', '', note + '.', '']
        md += [f"Answers {st.get('answers', 0)} ({st.get('questions', 0)} distinct questions, {st.get('families', 0)} families); "
               f"wrong {len(rs)} ({len({r['qid'] for r in rs})} distinct questions, {len({r['family'] for r in rs})} families).", '']
        if st:
            fx = st.get('fixed')
            md += [f"Right answers by class: model's own {st['right_by_class'].get('model_own', 0)}, guided by software "
                   f"{st['right_by_class'].get('guided_by_software', 0)}, written by software "
                   f"{st['right_by_class'].get('written_by_software', 0)}.",
                   f"Questions that are one fixed computation (`question_read.read_exact`): "
                   + (f"{fx[0]} of {fx[1]}" if fx and fx[1] else 'not known (the question is not on record)') + '.', '']
        if not rs:
            continue
        md += ['| Class | Answers | Distinct questions | Families | Confirmed by reading |', '|---|---|---|---|---|']
        for c in CLASS_NAMES:
            cr = [r for r in rs if r['cls'] == c]
            if cr:
                fam = Counter(r['family'] for r in cr)
                md.append(f"| {c} | {len(cr)} | {len({r['qid'] for r in cr})} | "
                          f"{', '.join(f'{k} {v}' for k, v in sorted(fam.items()))} | {sum(r['confirmed'] for r in cr)} |")
        md += ['', '| Answer | Class | Secondary | Evidence (read) |', '|---|---|---|---|']
        for r in sorted(rs, key=lambda r: (r['cls'], r['key'])):
            k = r['key'].split(':', 1)[1]
            sec = ', '.join(str(s) for s in r['secondary']) or '-'
            if is_math_row(r):
                ev = '(MATH row: id and class only)'
            else:
                ev = (r['reading'] or r['evidence']).replace('|', '\\|').replace('\n', ' ')
            md.append(f"| `{k}` | {r['cls']}{'' if r['confirmed'] else ' (script)'} | {sec} | {ev} |")
        md.append('')
        out_json['sources'][name] = dict(build=build, note=note, stats=st,
                                         classes={c: dict(answers=sum(1 for r in rs if r['cls'] == c),
                                                          questions=len({r['qid'] for r in rs if r['cls'] == c}))
                                                  for c in CLASS_NAMES})
    md += ordering_table(rows, specs, out_json)
    for r in rows:
        r = {k: v for k, v in r.items() if k not in ('false_lines',)} | dict(first_false=(r['false_lines'][:3] if not is_math_row(r)
                                                                                          else None))
        if is_math_row(r):
            for k in ('final', 'gold', 'thinking_value', 'proposed_evidence', 'evidence', 'reading', 'puts_differ', 'hedge'):
                r.pop(k, None)
            r['reach'] = {k: reach_class(v) for k, v in (r.get('reach') or {}).items()}
        out_json['answers'].append(r)
    return '\n'.join(md) + '\n', out_json


def reach_class(reason):
    """The class a changed answer would be, from a reach reason written `class: [fork:] why` (own / guided / written)."""
    head = str(reason).split(':', 1)[0].strip().lower()
    return {'own': "model's own", 'guided': 'guided by software', 'written': 'written by software'}.get(head, head or '?')


def ordering_table(rows, specs, out_json):
    """The table that orders the work: per mechanism, the wrong answers it could have changed, per source (never pooled across
    builds), as answers (of which a fork test is needed), distinct questions and families; ordered by the distinct questions it
    reaches over all sources (a count of questions to order the work, not a measured rate)."""
    md = ['## What each mechanism could have changed', '',
          'Per source (never pooled across builds): answers (of which the change depends on what the model writes next and needs '
          'a fork test) / distinct questions. "Could have changed" needs a reason read in that answer\'s text '
          '(`readings.json`, `reach`); a mechanism with no such answer is reported as 0. The class is the class the changed '
          'answer would be. Ordered by the distinct questions reached over all sources.', '']
    names = list(specs)
    md.append('| Mechanism | ' + ' | '.join(names) + ' | Distinct questions (all sources) | Families | Class if changed |')
    md.append('|---|' + '---|' * (len(names) + 3))
    table = []
    for mk, title in MECHS.items():
        hit = [r for r in rows if mk in r['reach']]
        cells = []
        for n in names:
            h = [r for r in hit if r['source'] == n]
            fork = sum(1 for r in h if 'fork' in str(r['reach'][mk]).lower())
            cells.append(f"{len(h)} ({fork}) / {len({r['qid'] for r in h})}" if h else '0')
        fam = Counter(r['family'] for r in hit)
        cls = Counter(reach_class(r['reach'][mk]) for r in hit)
        table.append((len({r['qid'] for r in hit}), len(hit), mk, title, cells, fam, cls, hit))
    table.sort(key=lambda t: (-t[0], -t[1]))
    for nq, na, mk, title, cells, fam, cls, hit in table:
        md.append(f"| {title} | " + ' | '.join(cells) + f" | {nq} | "
                  + (', '.join(f'{k} {len({r["qid"] for r in hit if r["family"] == k})}q' for k in sorted(fam)) or '-') + ' | '
                  + (', '.join(f'{k} {v}' for k, v in cls.items()) or '-') + ' |')
        out_json['ordering'][mk] = dict(title=title, answers=na, questions=nq,
                                        per_source={n: dict(answers=sum(1 for r in hit if r['source'] == n),
                                                            needs_fork=sum(1 for r in hit if r['source'] == n and
                                                                           'fork' in str(r['reach'][mk]).lower()),
                                                            questions=len({r['qid'] for r in hit if r['source'] == n}))
                                                    for n in names},
                                        families={k: len({r['qid'] for r in hit if r['family'] == k}) for k in fam},
                                        reasons={r['key']: (r['reach'][mk] if not is_math_row(r) else reach_class(r['reach'][mk]))
                                                 for r in hit})
    md += ['', '### The answers behind each row', '']
    for nq, na, mk, title, cells, fam, cls, hit in table:
        if not hit:
            md.append(f'- **{mk}**: none of the wrong answers on record.')
            continue
        md.append(f'- **{mk}** ({na} answers, {nq} questions): '
                  + '; '.join(f"`{r['key'].split(':', 1)[1]}`" + ('' if is_math_row(r) else f" ({r['reach'][mk]})") for r in hit))
    md.append('')
    return md


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--keep', default=str(KEEP))
    ap.add_argument('--tok', default=str(KEEP / 'q4b-tok'))
    ap.add_argument('--out', default=str(ROOT / 'results' / 'wrong-answers'))
    ap.add_argument('--readings', default=None)
    ap.add_argument('--date', default='2026-11-25')
    ap.add_argument('--source', action='append', default=[])
    ap.add_argument('--progress', default=str(Path.home() / 'mip-work' / 'wrong-answers' / 'progress.jsonl'),
                    help='per-answer progress, outside the repository (it holds answer text of MATH rows)')
    ap.add_argument('--fresh', action='store_true')
    ap.add_argument('--report-only', action='store_true')
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    progress = Path(a.progress)
    progress.parent.mkdir(parents=True, exist_ok=True)
    specs = sources(Path(a.keep))
    if a.source:
        specs = OrderedDict((k, v) for k, v in specs.items() if k in a.source)
    done = {}
    if progress.exists() and not a.fresh:
        for ln in progress.read_text(encoding='utf-8').splitlines():
            if ln.strip():
                x = json.loads(ln)
                done[x['key']] = x
    elif a.fresh and progress.exists():
        progress.unlink()
    questions = Questions(Path(a.tok))
    right_stats = {}
    results = []
    with open(progress, 'a', encoding='utf-8') as pf:
        for name, spec in specs.items():
            st = dict(answers=0, questions=set(), families=set(), right_by_class=Counter(), fixed_q={})
            for ans in answers(name, spec, questions):
                st['answers'] += 1
                st['questions'].add(ans['qid'])
                st['families'].add(ans['family'])
                if ans['qid'] not in st['fixed_q']:
                    st['fixed_q'][ans['qid']] = fixed_of(ans['question'])
                ans['fixed'] = st['fixed_q'][ans['qid']]
                ans['answer_class'] = answer_class_of(ans)
                if ans['right']:
                    st['right_by_class'][ans['answer_class']] += 1
                if ans['key'] in done:
                    results.append(done[ans['key']])
                    continue
                if a.report_only:
                    continue
                if ans['right']:
                    res = dict(key=ans['key'], source=name, run=ans['run'], qid=ans['qid'], family=ans['family'],
                               sample=ans['sample'], right=True, answer_class=ans['answer_class'], fixed=ans['fixed'])
                else:
                    res = analyze(ans)
                    res['suite'] = ans['suite']
                pf.write(json.dumps(res, ensure_ascii=False, default=str) + '\n')
                pf.flush()
                done[ans['key']] = res
                results.append(res)
                if not ans['right']:
                    print(f"{ans['key']}: proposed class {propose(res)[0]}", flush=True)
            fq = [v for v in st['fixed_q'].values() if v is not None]
            right_stats[name] = dict(answers=st['answers'], questions=len(st['questions']), families=len(st['families']),
                                     right_by_class=dict(st['right_by_class']),
                                     fixed=(sum(fq), len(st['fixed_q'])) if fq else None)
    readings = {}
    rp = Path(a.readings) if a.readings else out / 'readings.json'
    if rp.exists():
        readings = json.loads(rp.read_text(encoding='utf-8'))
    md, js = build_report(results, readings, specs, a.date, right_stats)
    (out / f'{a.date}.md').write_text(md, encoding='utf-8')
    (out / f'{a.date}.json').write_text(json.dumps(js, ensure_ascii=False, indent=1, default=str) + '\n', encoding='utf-8')
    print(f'wrote {out / (a.date + ".md")}')


if __name__ == '__main__':
    main()
