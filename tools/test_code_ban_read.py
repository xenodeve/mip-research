"""PY4f --code-ban-read (modules master plan PY4f; ruling 15, developer 2026-12-04: "ban only the value proven false"): the ban's
membership test is the scorer's own reading (code_check.reach), so the ban and the score cannot disagree on a form. The case, stated
without rows: where the reply states the answer, it writes a form the scorer reads equal to a value proved false and the ban's list
of spellings does not hold that form (a tuple without its parentheses after `\\boxed{` is one such form).

The oracle here is not code_check: `literal_forms` writes forms of a value by its own rules and keeps a form only when
`ast.literal_eval` (written here) reads it equal to the value by Python's `==`. The hard line (ruling 15): no prefix of a form that
reads as the box value is ever 'off' the box value, and no piece on such a form is ever banned. Synthetic only (toy pieces), plus the
4B's own tokenizer when MIP_TOK names its folder."""
import ast
import os
import random
import unittest
import warnings
from pathlib import Path

from tools.igc import code_check as CC, tir4b

warnings.filterwarnings('ignore', message='invalid escape sequence')   # the oracle reads forms with escapes


def oracle_equal(text, value):
    """The oracle: Python's own literal reader and `==`, nothing of code_check's."""
    try:
        got = ast.literal_eval(text.strip().strip('`').strip())
    except Exception:   # noqa: BLE001
        return False
    try:
        return bool(got == value)
    except Exception:   # noqa: BLE001
        return False


def _num_forms(v):
    out = {repr(v)}
    if isinstance(v, bool):
        out |= {str(int(v)), f'{int(v)}.0'}
        return out
    if isinstance(v, int):
        a = abs(v)
        sign = '-' if v < 0 else ''
        out |= {f'{sign}{a}.0', f'{sign}{a}.000', f'{sign}{a}e0', f'{sign}{a}0e-1', f'{sign}0{a}.0', f'({v})', f'{sign} {a}',
                f'{sign}{a}.', f'{sign}{a}E+00'}
        if v >= 0:
            out |= {f'+{a}', f'{a}+0j'}
        if a >= 1:   # rounding: a decimal just under the value reads as it (`4.99999999999999999999` == 5)
            out.add(f'{sign}{a - 1}.{"9" * 22}')
        if a == 1:
            out.add(f'{sign}True' if not sign else '-1')
        if a == 0:
            out |= {'False', '1e-400', '0.0e5'}
    elif isinstance(v, float):
        out |= {f'{v!r}0' if 'e' not in repr(v) and '.' in repr(v) else repr(v), f'{v:.17e}', f'({v!r})'}
        if v.is_integer():
            out.add(str(int(v)))
    return out


def _str_forms(v):
    out = {repr(v)}
    if isinstance(v, str):
        if '"' not in v and '\\' not in v:
            out.add(f'"{v}"')
        if len(v) >= 2 and "'" not in v and '\\' not in v:
            out.add(f"'{v[:1]}' '{v[1:]}'")            # implicit concatenation
            out.add(f"'{v[:1]}''{v[1:]}'")
        if v and v[0].isalpha():
            out.add("'\\x%02x%s'" % (ord(v[0]), repr(v)[2:-1]))   # an escape for the first character
        if "'''" not in v and not v.endswith("'") and '\\' not in v:
            out.add(f"'''{v}'''")
        if '\\' not in v and "'" not in v:
            out.add(f"r'{v}'")
            out.add(f"u'{v}'")
    else:
        out.add('b' + repr(v)[1:].replace("'", '"') if '"' not in repr(v) else repr(v))
    return out


def literal_forms(value, rng, top=True, k=6):
    """Forms of `value`, each kept only when the oracle reads it equal; at most `k` random combinations per container level."""
    v = value
    if v is None:
        out = {'None', '(None)'}
    elif isinstance(v, (bool, int, float)):
        out = _num_forms(v)
    elif isinstance(v, (str, bytes)):
        out = _str_forms(v)
    elif isinstance(v, (list, tuple)):
        items = [sorted(literal_forms(x, rng, top=False, k=k)) for x in v]
        out = {repr(v)}
        for _ in range(k):
            parts = [rng.choice(f) for f in items]
            sep = rng.choice([',', ', ', ' ,', ',  ', ',\n '])
            body = sep.join(parts)
            if isinstance(v, list):
                tail = rng.choice(['', ','])
                out.add(f'[{body}{tail if parts else ""}]')
                out.add(f'[ {body} ]')
            else:
                tail = ',' if len(parts) == 1 else rng.choice(['', ','])
                out.add(f'({body}{tail})')
                out.add(f'( {body}{tail} )')
                if top and parts:
                    out.add(', '.join(repr(x) for x in v) + (',' if len(v) == 1 else ''))
                    bare = ', '.join(parts) + tail
                    out.add(bare)                       # without its parentheses, at the top of the slot
                    out.add(bare.replace(', ', ','))
                    out.add(f'(({body}{tail}))')
    elif isinstance(v, dict):
        ks = list(v.items())
        out = {repr(v), '{' + ', '.join(f'{k_!r}: {x!r}' for k_, x in reversed(ks)) + '}'}
    elif isinstance(v, (set, frozenset)):
        out = {repr(v), '{' + ', '.join(repr(x) for x in sorted(v, key=repr, reverse=True)) + '}'} if v else {'set()'}
    else:
        out = {repr(v)}
    return {f for f in out if oracle_equal(f, v)}


VALUES = [0, 1, 5, 7, 10, 12, 100, -3, -1, 2.5, 0.1, 3.0, -0.5, 1e-7, 123456789, True, False, None, '', 'a', 'abc', 'a b', "it's",
          'x"y', 'a\nb', '{x}', b'ab', [], [1, 2], [1, [2, 3]], ['a', 'b'], (), (1,), (1, 2), (1, 2, 3), ('a', 1), ((1, 2), 3),
          (1, (2, 3)), [(1, 2), (3, 4)], ([1], 'x'), {1: 'a'}, {'a': [1, 2]}, {1, 2}, (True, None), (-1, -2), [0.5, 1],
          (5,), ([],), ('',), [[]], [1.0, 2]]
TERMS = {'box': '}', 'line': '\n', 'fence': '\n', 'span': '['}


class Oracle(unittest.TestCase):
    def test_the_generator_is_read_by_the_oracle(self):
        rng = random.Random(7)
        for v in VALUES:
            forms = literal_forms(v, rng)
            self.assertIn(True, [oracle_equal(f, v) for f in forms])
            self.assertTrue(all(oracle_equal(f, v) for f in forms))
        self.assertIn('1, 2', literal_forms((1, 2), rng))
        self.assertIn('1,', literal_forms((1,), rng))
        self.assertIn('4.9999999999999999999999', literal_forms(5, rng))


class NeverOffTheBox(unittest.TestCase):
    """The hard line, on the reading: every prefix of every form the oracle reads as V is not 'off' V, in every kind of slot."""

    def test_every_prefix_of_every_form(self):
        rng = random.Random(11)
        n = 0
        for v in VALUES:
            for f in sorted(literal_forms(v, rng)):
                for kind, term in TERMS.items():
                    text = f + term
                    for i in range(len(text) + 1):
                        st, _ = CC.reach(text[:i], v, kind)
                        n += 1
                        self.assertNotEqual(st, 'off', (v, f, kind, i))
                    for lead in (' ', '`'):
                        self.assertNotEqual(CC.reach(lead + f, v, kind)[0], 'off', (v, f, kind, lead))
        self.assertGreater(n, 10000)

    def test_on_where_the_form_is_decided(self):
        # the false side reaches every form the walk decides: each prefix 'on' (a form with a complex tail, a hex or octal digit,
        # a dict, a set or a brace in a box may be 'unknown', never 'off')
        rng = random.Random(13)
        for v in VALUES:
            if CC.unordered(v):
                continue
            for f in sorted(literal_forms(v, rng)):
                if any(x in f for x in ('j', '0x', '_')):
                    continue
                for i in range(len(f) + 1):
                    st, _ = CC.reach(f[:i], v, 'line')
                    self.assertEqual(st, 'on', (v, f, i))
                st, whole = CC.reach(f, v, 'line')
                self.assertTrue(whole, (v, f))

    def test_off_where_it_must_be(self):
        r = CC.reach
        self.assertEqual(r('7', 5)[0], 'off')
        self.assertEqual(r('13', 12)[0], 'off')
        self.assertEqual(r('1, 2}', (1, 2, 3), 'box')[0], 'off')
        self.assertEqual(r('1, 2, 3', (1, 2), 'box')[0], 'off')
        self.assertEqual(r('3', (5, 6), 'box')[0], 'off')
        self.assertEqual(r("'ab'}", 'abc', 'box')[0], 'off')
        self.assertEqual(r('[1, 2]', (1, 2))[0], 'off')         # a list is not a tuple by `==`
        self.assertEqual(r("b'a", 'a')[0], 'off')               # bytes are not a str
        self.assertEqual(r('5,', 5, 'box')[0], 'off')           # `5,` reads (5,)
        self.assertEqual(r('-5', 5)[0], 'off')
        self.assertEqual(r('Non', 0)[0], 'off')

    def test_the_scorers_numbers(self):
        r = CC.reach
        for text, v in (('10e-1', 1), ('4.99999999999999999999', 5), ('1e-400', 0), ('05.0', 5), ('True', 1), ('1.0', 1),
                        ('(5)', 5), ('- 5', -5), ('2.5e0', 2.5), ('.5', 0.5)):
            self.assertEqual(r(text, v), ('on', True), text)
        for text, v in (('0x5', 5), ('5+0j', 5), ('1_0', 10), ('-(5', -5)):
            self.assertEqual(r(text, v)[0], 'unknown', text)
        self.assertEqual(r('5', 6)[0], 'on')                    # `5.99999999999999999999` reads 6: the price of exactness

    def test_a_walk_that_cannot_finish_is_unknown(self):
        # a digit run past Python's int limit, a nest past the stack: never 'off' (the box side stays open). 'unknown'
        # under Python's default limits; 'on' where another module lifted them for the process (sim_numbers.py
        # sets set_int_max_str_digits(0) on import, test_coverage_matrix raises the recursion limit), so the full
        # suite reads the digit run exactly. Either is open; 'off' is the one answer that would ban the box value.
        # The digit run's box value is one it can still reach (`9.99...9` rounds to 10.0); against 5 it is truly 'off'.
        for text, v in (('9' * 5000, 10), ('[' + '1, ' * 3000, [1] * 3000), ('(' * 200, (1,))):
            self.assertIn(CC.reach(text, v)[0], ('unknown', 'on'), text[:8])

    def test_where_a_new_line_is_free(self):
        # a span and a fence are stripped whole by the scorer; a box is cut on its line, a line's right side is one line
        self.assertEqual(CC.reach('\n(1, 2', (1, 2), 'span'), ('on', False))
        self.assertEqual(CC.reach('\n7', 5, 'span')[0], 'off')
        self.assertEqual(CC.reach('\n(1, 2)\n', (1, 2), 'fence'), ('on', True))
        self.assertEqual(CC.reach('\n7', 5, 'box')[0], 'unknown')


# ---- the ban ---------------------------------------------------------------------------------------------------------------------

def chunks(forms):
    """Toy pieces: every character, and every 2- and 3-character run of the forms (a real vocabulary's pieces cross a value's
    parts and its end)."""
    out = set()
    for f in forms:
        for n in (1, 2, 3):
            for i in range(len(f) - n + 1):
                out.add(f[i:i + n])
    return sorted(out)


def ban_read(box, falses, pieces):
    return CC.CodeBanRead(dict(status='ok', value_repr=repr(box)), [(repr(f), f) for f in falses], pieces)


class TheCase(unittest.TestCase):
    """The case statement: a false tuple, an unrelated box value, the bare form after `\\boxed{` (red on PY4e's CodeBan)."""
    BOX, FALSE = (5, 6, 7), (3, 4)
    PIECES = ['3', '4', ',', ' ', '}', '(', ')', '5', '6', '7', '3,', ' 4', '4}', '(3']

    def test_the_bare_form_is_banned(self):
        ids = {p: i for i, p in enumerate(self.PIECES)}
        new = ban_read(self.BOX, [self.FALSE], self.PIECES)
        got, targets, _ = new.ban('so $\\boxed{')
        self.assertIn(ids['3'], got)
        self.assertIn(ids['3,'], got)
        self.assertIn(ids['(3'], got)
        self.assertEqual(targets, ['(3,4)'])
        self.assertFalse({ids['5'], ids['(']} & got)            # the box value's way stays open
        old = CC.CodeBan(dict(status='ok', value_repr=repr(self.BOX)), [(repr(self.FALSE), self.FALSE)], self.PIECES)
        self.assertNotIn(ids['3'], old.ban('so $\\boxed{')[0])  # PY4e's list knew only `(3,4)`: the bare `3` went through
        # further on: after `3, ` the `4` is banned too
        self.assertIn(ids['4'], new.ban('so $\\boxed{3, ')[0])

    def test_the_brief_example_the_box_way_is_never_blocked(self):
        # false (1, 2), box (1, 2, 3): `1, 2` can go on to `1, 2, 3`; the `}` after `1, 2` is the false value's end, not banned
        # (PY4e's bound, kept: a value proved false written whole on the box value's way)
        forms = ['1, 2, 3}', '(1, 2, 3)}', '1,2,3}', '(1,2,3,)}']
        pieces = chunks(forms + ['1, 2}', '(1, 2)}'])
        cb = ban_read((1, 2, 3), [(1, 2)], pieces)
        for f in forms:
            for i in range(len(f)):
                got = cb.ban('\\boxed{' + f[:i])[0]
                on_way = {j for j, p in enumerate(pieces) if f[i:].startswith(p)}
                self.assertFalse(got & on_way, (f, i))
        self.assertEqual(cb.ban('\\boxed{1, 2')[2],
                         'a value proved false is written whole on the box value\'s way (its end is not banned)')


class NeverTheBoxBan(unittest.TestCase):
    """The hard line, on the ban: walking every form of the box value piece by piece, no piece on it is ever banned, whatever the
    values proved false (random values of the same and other shapes)."""

    def test_no_piece_on_a_box_form_is_banned(self):
        rng = random.Random(5)
        steps = 0
        pool = [v for v in VALUES if not CC.unordered(v)]
        for box in pool:
            forms = sorted(literal_forms(box, rng, k=3))[:8]
            falses = [f for f in rng.sample(pool, 6) if not oracle_equal(repr(f), box)][:4]
            pieces = chunks(forms + [repr(f) for f in falses])
            cb = ban_read(box, falses, pieces)
            for opener, kind in (('\\boxed{', 'box'), (' == ', 'line')):
                for f in forms:
                    text = f + TERMS[kind]
                    for i in range(len(text)):
                        got = cb.ban('x' + opener + text[:i])[0]
                        on_way = {j for j, p in enumerate(pieces) if text[i:].startswith(p)}
                        steps += 1
                        self.assertFalse(got & on_way, (box, falses, f, kind, i))
        self.assertGreater(steps, 1000)

    def test_a_dict_or_a_set_is_not_armed(self):
        cb = ban_read({1: 2}, [{1: 3}], ['{', '1'])
        self.assertEqual(cb.ban('\\boxed{')[2], 'not armed: the box value holds a dict or a set')


class FalseForms(unittest.TestCase):
    """The reach: every decided form of a value proved false, its first piece banned where the box value is off."""

    def test_first_piece_of_each_false_form(self):
        rng = random.Random(3)
        cases = [((5, 6, 7), (3, 4)), ('bca', 'cab'), ([1, 2], [3, 4]), (12, 13), (True, None), ('x', 7), ((1,), (2,)),
                 ([[1]], [[2]]), (-3, 4)]
        for box, false in cases:
            forms = [f for f in sorted(literal_forms(false, rng)) if not any(x in f for x in ('j', '0x', '_'))]
            pieces = chunks(forms)
            cb = ban_read(box, [false], pieces)
            for f in forms:
                # the first place the form leaves the box value: from there on, the next piece is banned
                i = next((i for i in range(len(f) + 1) if CC.reach(f[:i], box, 'box')[0] == 'off'), None)
                if i is None or i == 0:
                    continue
                st, whole = CC.reach(f[:i - 1], false, 'box')
                if whole:
                    continue   # PY4e's bound: written whole on the box value's way
                got = cb.ban('\\boxed{' + f[:i - 1])[0]
                self.assertIn(pieces.index(f[i - 1]), got, (box, false, f, i))


class Driver(unittest.TestCase):
    def test_the_flag_arms_the_reading_ban(self):
        from tools.test_code_check import record, row
        from tools.test_igc_tir4b import IDS, TOK
        from tools.test_mip_channel import PROMPT
        arm = tir4b.Arm(code_ban_read=True)
        arm.code_box = {'cx-1': record()}
        r = tir4b.Rollout(row(), 0, PROMPT, arm, IDS, TOK, seed=1)
        r.take(TOK.encode("So f('abc', 1) == 'cab'.\n") + [IDS.think_close])
        self.assertIsInstance(r.code_ban_state(), CC.CodeBanRead)
        r.take(TOK.encode("\n\n[ANSWER]\nassert f('abc', 1) == '"))
        self.assertEqual(r.request()[0], 1)
        bias = r.bias()
        self.assertIn(TOK.encode('c')[0], bias)
        self.assertNotIn(TOK.encode('b')[0], bias)
        off = tir4b.Arm(code_ban=True)
        self.assertFalse(getattr(off, 'code_ban_read', False))

    def test_parser(self):
        p = tir4b.parser()
        base = ['run', '--model', 'm', '--rows', 'r', '--out', 'o']
        self.assertTrue(p.parse_args(base + ['--code-ban-read']).code_ban_read)
        self.assertFalse(p.parse_args(base).code_ban_read)
        with self.assertRaises(SystemExit):
            tir4b.stream_flags(p.parse_args(base + ['--code-ban-read', '--no-think']))


TOK_DIR = os.environ.get('MIP_TOK', '')


@unittest.skipUnless(TOK_DIR and (Path(TOK_DIR) / 'tokenizer.json').exists(), 'MIP_TOK names no tokenizer folder')
class RealTokenizer(unittest.TestCase):
    """The 4B's own pieces: the bare form after the cue is banned at its first token; no token of a box form is banned."""

    @classmethod
    def setUpClass(cls):
        from transformers import AutoTokenizer
        from tools.igc.token_trie import vocab_pieces
        cls.tok = AutoTokenizer.from_pretrained(TOK_DIR)
        cls.pieces = vocab_pieces(cls.tok)

    def test_bare_tuple_and_the_box_forms(self):
        box, false = (5, 6, 7), (3, 4)
        cb = ban_read(box, [false], self.pieces)
        head = 'The final answer is $\\boxed{'
        first = self.tok.encode('3, 4}$', add_special_tokens=False)[0]
        self.assertIn(first, cb.ban(head)[0])
        rng = random.Random(1)
        for f in sorted(literal_forms(box, rng, k=2))[:6]:
            ids = self.tok.encode(head + f + '}$', add_special_tokens=False)
            for k in range(len(ids)):
                prefix = self.tok.decode(ids[:k])
                if not prefix.startswith(head):
                    continue
                self.assertNotIn(ids[k], cb.ban(prefix)[0], (f, k))


if __name__ == '__main__':
    unittest.main()
