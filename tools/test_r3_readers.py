"""Generated class tests for the readers fixed after the third outside review of 2026-11-26 (H3 enumeration_read, H5 exactexpr, H10
tir4b.think_close_id, H11 question_read and second_eval). Each class draws its cases from a fixed seed and checks them against an oracle
that is not the code under test: brute-force enumeration over `range`, Python's Fraction and integer arithmetic, a table of exact sines,
sympy where it is installed (those tests skip cleanly without it), and chat templates rendered by jinja2.

    python -m unittest tools.test_r3_readers -v
"""
import json
import os
import random
import unittest
from fractions import Fraction
from pathlib import Path

from tools.igc import enumeration_read as er
from tools.igc import exactexpr as ee
from tools.igc import question_read as qr
from tools.igc import second_eval as se
from tools.igc import tir4b

try:
    import sympy
except ImportError:   # pragma: no cover - the PC has sympy 1.14; a machine without it skips those tests
    sympy = None

try:
    import jinja2
    from jinja2.sandbox import ImmutableSandboxedEnvironment
except ImportError:   # pragma: no cover
    jinja2 = None

WORDS = {1: 'one', 2: 'two', 3: 'three', 4: 'four'}


def _one_value(readings):
    """The value every reading gives, or None when two readings differ (the General Style: refuse, never choose)."""
    vals = set(readings)
    return vals.pop() if len(vals) == 1 else None


def _is_prime(n):
    return n >= 2 and all(n % d for d in range(2, int(n ** 0.5) + 1))


# ---- H3: enumeration_read -----------------------------------------------------------------------------------------------------------
class KDigitCountClass(unittest.TestCase):
    """`How many <k>-digit <noun> are [not] divisible by d?` for every noun the reader names, against sets built by brute force from
    what each convention says the phrase names."""

    @staticmethod
    def oracle_sets(nd, noun):
        def ndigits(n):
            return len(str(abs(n)))
        positive = {n for n in range(1, 10 ** nd) if ndigits(n) == nd}
        if noun in ('positive integers', 'positive numbers'):
            return [positive]
        nonneg = [positive] + ([positive | {0}] if nd == 1 else [])   # is 0 a one-digit number: both conventions
        if noun in ('whole numbers', 'natural numbers'):
            return nonneg
        negatives = {-n for n in positive}
        return nonneg + [s | negatives for s in nonneg]   # `integers` / `numbers`: positive only, or the signed set (a union)

    def test_counts_against_brute_force(self):
        rng = random.Random(2026112631)
        nouns = ('positive integers', 'positive numbers', 'integers', 'numbers', 'whole numbers', 'natural numbers')
        seen = {'read': 0, 'refused': 0}
        for _ in range(240):
            nd, noun = rng.randint(1, 4), rng.choice(nouns)
            d = rng.choice([rng.randint(1, 40), rng.randint(1, 10 ** nd + 5)])
            negate = rng.random() < 0.3
            q = f'How many {WORDS[nd]}-digit {noun} are {"not " if negate else ""}divisible by {d}?'
            want = _one_value([sum(1 for n in s if (n % d == 0) != negate) for s in self.oracle_sets(nd, noun)])
            got = er.read(q)
            with self.subTest(q=q):
                self.assertEqual(None if got is None else got.value, want)
            seen['read' if got is not None else 'refused'] += 1
        self.assertGreater(seen['read'], 20)
        self.assertGreater(seen['refused'], 20)

    def test_signed_phrase_never_certifies_the_positive_count(self):
        """The finding's own family: the positive-only count of `k-digit integers` is never certified while the signed count differs."""
        from tools.igc import candidate_check as cc
        rng = random.Random(2026112632)
        for _ in range(30):
            nd, d = rng.randint(2, 3), rng.randint(2, 40)
            pos = sum(1 for n in range(10 ** (nd - 1), 10 ** nd) if n % d == 0)
            for noun in ('integers', 'numbers'):
                q = f'How many {WORDS[nd]}-digit {noun} are divisible by {d}?'
                for cand in (pos, 2 * pos):
                    v = cc.check(q, str(cand), gate=False)
                    with self.subTest(q=q, cand=cand):
                        self.assertFalse(v.status == 'true' and v.unique and pos != 2 * pos, v)


class RangeOrderClass(unittest.TestCase):
    """Stated ranges in both orders: a range stated from its larger end is refused; otherwise the value is the one every reading of
    the range words gives (four for a bare `between`, the noun's lower ends), counted by brute force."""

    def test_ranges_in_both_orders(self):
        rng = random.Random(2026112633)
        forms = 0
        for _ in range(160):
            a, b, k = rng.randint(0, 150), rng.randint(0, 150), rng.randint(1, 12)
            cases = []
            # `from a to b`: both ends in, one reading
            cases.append((f'How many integers from {a} to {b} are divisible by {k}?',
                          [sum(1 for n in range(a, b + 1) if n % k == 0)]))
            # primes between a and b: each end in or out
            cases.append((f'How many primes are between {a} and {b}?',
                          [sum(1 for n in range(a + i, b - j + 1) if _is_prime(n)) for i in (0, 1) for j in (0, 1)]))
            cases.append((f'How many primes are between {a} and {b}, inclusive?',
                          [sum(1 for n in range(a, b + 1) if _is_prime(n))]))
            # natural numbers between a and b inclusive: 0 is natural or not
            cases.append((f'How many natural numbers between {a} and {b} inclusive are divisible by {k}?',
                          [sum(1 for n in range(max(a, low), b + 1) if n % k == 0) for low in (0, 1)]))
            # positive multiples between a and b: each end in or out, from 1
            cases.append((f'How many positive multiples of {k} are between {a} and {b}?',
                          [sum(1 for n in range(max(a + i, 1), b - j + 1) if n % k == 0) for i in (0, 1) for j in (0, 1)]))
            for q, readings in cases:
                want = None if a > b else _one_value(readings)
                got = er.read(q)
                with self.subTest(q=q):
                    self.assertEqual(None if got is None else got.value, want)
                forms += 1
        self.assertEqual(forms, 800)

    def test_the_review_inputs(self):
        for q in ('How many primes are between 20 and 10?', 'How many integers from 10 to 5 are divisible by 2?',
                  'How many positive multiples of 3 are between 30 and 3?', 'How many primes are between 20 and 10, inclusive?'):
            with self.subTest(q=q):
                self.assertIsNone(er.read(q))


# ---- H5: exactexpr ------------------------------------------------------------------------------------------------------------------
def _latex(x):
    x = Fraction(x)
    if x.denominator == 1:
        return f'({x.numerator})' if x < 0 else str(x.numerator)
    body = rf'\frac{{{abs(x.numerator)}}}{{{x.denominator}}}'
    return f'(-{body})' if x < 0 else f'({body})'


def _int_root(n, k):
    """The integer r >= 0 with r**k == n, by search, or None."""
    r = round(n ** (1.0 / k)) if n > 0 else 0
    return next((y for y in range(max(r - 2, 0), r + 3) if y ** k == n), None)


class PowerClass(unittest.TestCase):
    """`b^{e}` for random bases (0, negatives, fractions) and exponents (0, negative integers, fractions): 0^0 and 0 to a negative power
    refused; a fractional power of a negative base refused (the real root or the principal value); every other value exact."""

    def test_powers(self):
        rng = random.Random(2026112634)
        refused = read = 0
        for _ in range(400):
            base = rng.choice([Fraction(0), Fraction(rng.randint(-12, 12)), Fraction(rng.randint(-30, 30), rng.randint(1, 9))])
            e = rng.choice([Fraction(0), Fraction(rng.randint(-4, 6)), Fraction(rng.randint(-6, 6), rng.choice([2, 3]))])
            text = f'{_latex(base)}^{{{e.numerator}/{e.denominator}}}' if e.denominator > 1 else f'{_latex(base)}^{{{e.numerator}}}'
            got = ee.evaluate(text)
            with self.subTest(text=text):
                if base == 0 and e <= 0:
                    self.assertIsNone(got)
                elif e.denominator > 1 and base < 0:
                    self.assertIsNone(got)
                elif e.denominator == 1:
                    self.assertIsNotNone(got)
                    self.assertEqual(got.rational(), base ** int(e))
                else:   # a fractional power of a positive base (or of 0): exact, or refused when no exact form exists here
                    if got is None:
                        refused += 1
                        continue
                    target = base ** e.numerator   # got ** denominator must equal base ** numerator
                    power = ee.ONE
                    for _ in range(e.denominator):
                        power = power * got
                    self.assertEqual(power.rational(), target)
                    self.assertGreaterEqual(got.sign(), 0)
            read += 1
        self.assertGreater(read, 200)

    @unittest.skipIf(sympy is None, 'sympy is not installed')
    def test_positive_fractional_powers_against_sympy(self):
        rng = random.Random(2026112635)
        for _ in range(120):
            r = rng.randint(1, 12)
            k = rng.choice([2, 3])
            base = Fraction(r ** k * rng.choice([1, 1, 2, 3]), rng.choice([1, 4, 9, 8, 27]))
            n = rng.randint(-3, 3)
            text = f'{_latex(base)}^{{{n}/{k}}}'
            got = ee.evaluate(text)
            want = sympy.Rational(base.numerator, base.denominator) ** sympy.Rational(n, k)
            with self.subTest(text=text):
                if want.is_rational:
                    self.assertIsNotNone(got)
                    self.assertEqual(got.rational(), Fraction(int(want.p), int(want.q)))
                elif got is not None:
                    self.assertTrue(abs(float(got.interval(40)[0]) - float(want)) < 1e-9)

    @unittest.skipIf(sympy is None, 'sympy is not installed')
    def test_odd_radical_of_a_negative_is_the_real_root(self):
        """`\\sqrt[3]{-8}`: the radical of odd index is the real root by its definition, one reading (kept), while `(-8)^{1/3}`, the
        power, is refused."""
        rng = random.Random(2026112636)
        for _ in range(40):
            r, k = rng.randint(1, 9), rng.choice([3, 5])
            n = -(r ** k)
            got = ee.evaluate(rf'\sqrt[{k}]{{{n}}}')
            with self.subTest(n=n, k=k):
                self.assertEqual(got.rational(), Fraction(int(sympy.real_root(n, k))))
                self.assertIsNone(ee.evaluate(f'({n})^{{1/{k}}}'))


class ModClass(unittest.TestCase):
    """`a \\bmod m`, `a^{e} \\bmod m`, `a \\pmod{m}` for random a (negatives, 0), e (0..5), m (-5..12): a modulus that is not a positive
    integer refused, 0^0 refused, else the least non-negative residue computed by integer arithmetic."""

    def test_moduli(self):
        rng = random.Random(2026112637)
        for _ in range(400):
            a, e, m = rng.randint(-60, 60), rng.randint(0, 5), rng.randint(-5, 12)
            for text, raw in ((f'{a} \\bmod {m}' if m >= 0 else f'{a} \\bmod ({m})', a),
                              (f'{a} \\pmod{{{m}}}', a),
                              (f'({a})^{{{e}}} \\bmod {m}' if m >= 0 else f'({a})^{{{e}}} \\bmod ({m})', None)):
                got = ee.evaluate(text)
                with self.subTest(text=text):
                    if m < 1 or (raw is None and a == 0 and e == 0):
                        self.assertIsNone(got)
                        continue
                    want = (a if raw is not None else a ** e) % m   # Python's % with m > 0: the least non-negative residue
                    self.assertIsNotNone(got)
                    self.assertEqual(got.rational(), want)
                    self.assertTrue(0 <= want < m)


class DegreeClass(unittest.TestCase):
    """A degree sign outside a trig function's angle: no value (an angle, not a number), from evaluate, decimal_value and the interval
    path alike; inside the angle the sign is read (a table of exact sines as the oracle)."""
    SIN = {0: 0, 30: Fraction(1, 2), 90: 1, 150: Fraction(1, 2), 180: 0, 210: Fraction(-1, 2), 270: -1, 330: Fraction(-1, 2)}

    def test_degrees(self):
        rng = random.Random(2026112638)
        for _ in range(120):
            d, d2 = rng.randint(1, 359), rng.randint(1, 359)
            for text in (f'{d}^\\circ', f'{d}^{{\\circ}}', f'{d}°', f'{d}^\\circ + {d2}^\\circ', f'{d}^\\circ - {d2}°', f'2 \\cdot {d}^\\circ',
                         f'\\frac{{{d}^\\circ}}{{2}}'):
                with self.subTest(text=text):
                    self.assertIsNone(ee.evaluate(text))
                    self.assertIsNone(ee.evaluate(text, degrees=True))
                    self.assertIsNone(ee.decimal_value(text))
                    tree = ee.closed_tree(text)
                    self.assertTrue(tree is None or ee.closed_interval(tree, 30) is None)
        for d, s in self.SIN.items():
            with self.subTest(d=d):
                self.assertEqual(ee.evaluate(f'\\sin {d}^\\circ').rational(), Fraction(s))


class EmptyRangeClass(unittest.TestCase):
    """`\\sum_{k=a}^{b}` and `\\prod`: an upper end below the lower end by more than one has two conventions (empty, or the reversed
    range with the opposite sign) and is refused; b = a - 1 is empty under both."""

    def test_sums(self):
        rng = random.Random(2026112639)
        for _ in range(150):
            a, b = rng.randint(-10, 30), rng.randint(-10, 30)
            got = ee.evaluate(f'\\sum_{{k={a}}}^{{{b}}} k')
            with self.subTest(a=a, b=b):
                if b < a - 1:
                    self.assertIsNone(got)
                else:
                    self.assertEqual(got.rational(), sum(range(a, b + 1)))


# ---- H11: verbal forms with a comma -------------------------------------------------------------------------------------------------
# every VERBAL wording, written here by hand with its meaning (the oracle), not taken from question_read
VERBAL_FORMS = [
    ('the product of {a} and {b}', lambda a, b: a * b), ('product of {a} and {b}', lambda a, b: a * b),
    ('multiply {a} and {b}', lambda a, b: a * b), ('multiply {a} by {b}', lambda a, b: a * b),
    ('{a} times {b}', lambda a, b: a * b), ('{a} multiplied by {b}', lambda a, b: a * b),
    ('divide {a} by {b}', lambda a, b: a / b), ('{a} divided by {b}', lambda a, b: a / b),
    ('the sum of {a} and {b}', lambda a, b: a + b), ('the total of {a} and {b}', lambda a, b: a + b),
    ('sum {a} and {b}', lambda a, b: a + b), ('add {a} and {b}', lambda a, b: a + b), ('put together {a} and {b}', lambda a, b: a + b),
    ('combine {a} and {b}', lambda a, b: a + b), ('add {a} to {b}', lambda a, b: b + a), ('{a} plus {b}', lambda a, b: a + b),
    ('{a} more than {b}', lambda a, b: b + a), ('subtract {a} from {b}', lambda a, b: b - a), ('take {a} from {b}', lambda a, b: b - a),
    ('take {a} away from {b}', lambda a, b: b - a), ('{a} take away {b}', lambda a, b: a - b),
    ('the distance between {a} and {b}', lambda a, b: abs(a - b)), ('{a} less than {b}', lambda a, b: b - a),
    ('{a} minus {b}', lambda a, b: a - b),
]
HEADS = ('What is {}?', 'Calculate {}.', 'Compute {}.', 'Find {}.', '{}?')


def _grouped(n):
    return f'{n:,}'


class VerbalCommaClass(unittest.TestCase):
    """A number written with a comma in a verbal form is refused by both evaluators, as `1,234 * 2` is refused in the symbolic form;
    the same numbers written without the comma are read, and equal the oracle."""

    def test_every_verbal_pattern_is_covered_here(self):
        import re
        for pattern, _ in qr.VERBAL:
            with self.subTest(pattern=pattern):
                self.assertTrue(any(re.fullmatch(pattern, f.format(a='12', b='5'), flags=re.I | re.A) for f, _ in VERBAL_FORMS))

    def test_comma_numbers_refused_plain_numbers_read(self):
        from tools.test_review_1126 import route_a
        rng = random.Random(2026112640)
        for _ in range(60):
            form, meaning = rng.choice(VERBAL_FORMS)
            head = rng.choice(HEADS)
            a, b = rng.randint(1000, 999999), rng.randint(1, 999999)
            which = rng.choice(['a', 'b', 'both'])
            sa = _grouped(a) if which in ('a', 'both') else str(a)
            sb = _grouped(b) if which in ('b', 'both') else str(b)
            q = head.format(form.format(a=sa, b=sb))
            with self.subTest(q=q):
                self.assertIsNone(qr.read(q))
                self.assertIsNone(qr.read_exact(q))
                self.assertIsNone(route_a(q))
                with self.assertRaises(se.NotRead):
                    se.read_question(q)
            plain = head.format(form.format(a=a, b=b))
            got = qr.read(plain)
            with self.subTest(plain=plain):
                if head == '{}?' or head.startswith(('What', 'Calculate', 'Compute', 'Find')):
                    self.assertIsNotNone(got)
                    self.assertEqual(Fraction(got[1]), meaning(Fraction(a), Fraction(b)))

    def test_the_review_inputs(self):
        from tools.test_review_1126 import route_a
        for q in ('What is 1,234 times 2?', 'What is 1,000 plus 5?', 'What is 1,234 * 2?', 'What is 1,000 + 5?',
                  'Divide 1,000 by 8.', 'What is the product of 1,234 and 2?'):
            with self.subTest(q=q):
                self.assertIsNone(route_a(q))


# ---- H10: think_close_id ------------------------------------------------------------------------------------------------------------
class _JinjaTok:
    """A tokenizer whose chat template is rendered by jinja2 as transformers renders it (trim_blocks, lstrip_blocks, unknown keywords
    ignored), with an added-token table. `template=None`: no chat template, the call raises."""

    def __init__(self, template, added, special=()):
        self.template = template
        self.added_tokens_encoder = dict(added)
        self.all_special_tokens = list(special)
        self.unk_token_id = None

    def apply_chat_template(self, msgs, tokenize=False, add_generation_prompt=True, **kw):
        if self.template is None:
            raise ValueError('no chat template')
        env = ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True, extensions=['jinja2.ext.loopcontrols'])

        def raise_exception(msg):
            raise jinja2.exceptions.TemplateError(msg)
        env.globals['raise_exception'] = raise_exception
        env.filters['tojson'] = lambda x, **k: json.dumps(x)
        return env.from_string(self.template).render(messages=msgs, add_generation_prompt=add_generation_prompt, **kw)

    def convert_tokens_to_ids(self, t):
        return self.added_tokens_encoder.get(t)


QWEN35_LIKE = ("{% for m in messages %}<|im_start|>{{ m.role }}\n{{ m.content }}<|im_end|>\n{% endfor %}"
               "{% if add_generation_prompt %}<|im_start|>assistant\n<think>\n"
               "{% if enable_thinking is defined and enable_thinking is false %}\n</think>\n\n{% endif %}{% endif %}")
QWEN3_LIKE = ("{% for m in messages %}<|im_start|>{{ m.role }}\n{{ m.content }}<|im_end|>\n{% endfor %}"
              "{% if add_generation_prompt %}<|im_start|>assistant\n"
              "{% if enable_thinking is defined and enable_thinking is false %}<think>\n\n</think>\n\n{% endif %}{% endif %}")
LLAMA3 = ("<|begin_of_text|>{% for m in messages %}<|start_header_id|>{{ m.role }}<|end_header_id|>\n\n{{ m.content }}<|eot_id|>"
          "{% endfor %}{% if add_generation_prompt %}<|start_header_id|>assistant<|end_header_id|>\n\n{% endif %}")
CHATML = ("{% for m in messages %}<|im_start|>{{ m.role }}\n{{ m.content }}<|im_end|>\n{% endfor %}"
          "{% if add_generation_prompt %}<|im_start|>assistant\n{% endif %}")
OTHER_NAMES = ("{% for m in messages %}[U]{{ m.content }}[/U]{% endfor %}{% if add_generation_prompt %}[A]"
               "{% if enable_thinking is defined and not enable_thinking %}<|reason|><|/reason|>{% else %}<|reason|>{% endif %}{% endif %}")
QWEN_IDS = {'<|im_start|>': 11, '<|im_end|>': 6, '<think>': 20, '</think>': 5}
LLAMA_IDS = {'<|begin_of_text|>': 100, '<|eot_id|>': 101, '<|start_header_id|>': 102, '<|end_header_id|>': 103, '</think>': 77}


@unittest.skipIf(jinja2 is None, 'jinja2 is not installed')
class ThinkCloseClass(unittest.TestCase):
    def test_templates(self):
        cases = [
            ('Qwen3.5-like: on opens <think>', _JinjaTok(QWEN35_LIKE, QWEN_IDS, ['<|im_start|>', '<|im_end|>']), 5),
            ('Qwen3-like: on writes nothing', _JinjaTok(QWEN3_LIKE, QWEN_IDS, ['<|im_start|>', '<|im_end|>']), 5),
            ('Llama-3, kwarg ignored, </think> in the vocabulary', _JinjaTok(LLAMA3, LLAMA_IDS, list(LLAMA_IDS)[:4]), None),
            ('ChatML without thinking, </think> in the vocabulary', _JinjaTok(CHATML, QWEN_IDS, ['<|im_start|>', '<|im_end|>']), None),
            ('a close of another name', _JinjaTok(OTHER_NAMES, {'[U]': 1, '[/U]': 2, '[A]': 3, '<|reason|>': 40, '<|/reason|>': 41}), 41),
            ('no chat template, </think> in the vocabulary', _JinjaTok(None, QWEN_IDS), 5),
            ('no chat template, no </think>', _JinjaTok(None, {'<|im_end|>': 6}), None),
        ]
        for name, tok, want in cases:
            with self.subTest(name):
                self.assertEqual(tir4b.think_close_id(tok), want)

    def test_generated_names(self):
        """Random token names for the opener, the close and the turn marks: the close is found by what the off rendering adds."""
        rng = random.Random(2026112641)
        for _ in range(40):
            names = ['<|' + ''.join(rng.choice('abcdefghij') for _ in range(rng.randint(2, 6))) + f'{i}|>' for i in range(5)]
            start, end, opener, close, asst = names
            tpl = (f"{{% for m in messages %}}{start}{{{{ m.role }}}}\n{{{{ m.content }}}}{end}\n{{% endfor %}}"
                   f"{{% if add_generation_prompt %}}{start}{asst}\n"
                   f"{{% if enable_thinking is defined and enable_thinking is false %}}{opener}\n\n{close}\n\n{{% else %}}{opener}\n{{% endif %}}"
                   f"{{% endif %}}")
            ids = {t: 300 + i for i, t in enumerate(names)}
            with self.subTest(names=names):
                self.assertEqual(tir4b.think_close_id(_JinjaTok(tpl, ids, [start, end])), ids[close])
                ignoring = tpl.replace('enable_thinking is defined and enable_thinking is false', 'false')
                self.assertIsNone(tir4b.think_close_id(_JinjaTok(ignoring, ids, [start, end])))

    def test_the_real_qwen35_template(self):
        """The Qwen3.5-4B tokenizer_config.json kept on this PC (MIP_Q4B_TOK, else ~/mip-work/keep-2026-11-25/q4b-tok): `</think>`."""
        root = Path(os.environ.get('MIP_Q4B_TOK') or Path.home() / 'mip-work' / 'keep-2026-11-25' / 'q4b-tok')
        cfg = root / 'tokenizer_config.json'
        if not cfg.is_file():
            self.skipTest('the Qwen3.5-4B tokenizer config is not on this machine')
        d = json.loads(cfg.read_text(encoding='utf-8'))
        added = {v['content']: int(k) for k, v in d['added_tokens_decoder'].items()}
        special = [v['content'] for v in d['added_tokens_decoder'].values() if v.get('special')]
        got = tir4b.think_close_id(_JinjaTok(d['chat_template'], added, special))
        self.assertEqual(got, added['</think>'])


if __name__ == '__main__':
    unittest.main()
