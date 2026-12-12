"""PB-40: CodeBanRead.ban with each candidate's reading resumed past the slot's items already read (code_check._Resume) returns
exactly what the walk before PB-40 returned (`CodeBanRead._ban_reference`, the old code kept verbatim as the oracle): the same ids,
targets and reason, on every prefix of generated replies; and `_Resume.reach(p)` equals `reach(s + p)` itself, for false values and
the box value alike. Cases are generated here (seeded): ints, floats, negative numbers, strings with commas, quotes, braces and
escapes, bools, None, tuples, nested lists, long tuples and lists, in `\\boxed{...}`, `[ANSWER]` spans, `==` lines, `returns` and
fences, with several false values each (some sharing a long prefix with the box value). No stored answer is read. The 4B's own
pieces are used when MIP_TOK names its tokenizer folder (skipped otherwise); the long real-vocabulary cases, whose oracle takes
seconds a call, run on a seeded sample of token boundaries only when MIP_PB40_LONG=1."""
import os
import random
import unittest
import warnings
from pathlib import Path

from tools.igc import code_check as CC

warnings.filterwarnings('ignore', message='invalid escape sequence')

COUNT = {'ban': 0, 'reach': 0}
FULL = os.environ.get('MIP_PB40_LONG') == '1'   # the full sizes (about 11 min on CPU); the suite's default is a quarter

HEADS = [('The final answer is $\\boxed{', '}$'), ('[ANSWER]\nassert f(3) == ', '\n[/ANSWER]'), ('[ANSWER]', '[/ANSWER]'),
         ('So f(x) returns ', '.'), ('```python\n', '\n```'), ('The output: `f(2) == ', '`'), ('\\boxed{ ', ' }')]


def gen_value(rng, depth=0, long_ok=False):
    r = rng.random()
    if depth >= 3 or r < 0.45:
        return gen_atom(rng)
    n = rng.choice([0, 1, 2, 3, 4]) if not long_ok or rng.random() < 0.7 else rng.randint(40, 260)
    items = [gen_value(rng, depth + 1) if rng.random() < 0.3 else gen_atom(rng) for _ in range(n)]
    return tuple(items) if rng.random() < 0.55 else items


def gen_atom(rng):
    k = rng.randrange(9)
    if k == 0:
        return rng.randint(-50, 50)
    if k == 1:
        return rng.randint(-10 ** 8, 10 ** 8)
    if k == 2:
        return rng.choice([0.5, -2.25, 1e-07, 3.0, 12.125, -0.0, 1e20])
    if k == 3:
        return rng.choice([True, False, None])
    if k == 4:
        return ''.join(rng.choice('ab ,\'"{}()[]#\\x1') for _ in range(rng.randint(0, 5)))
    if k == 5:
        return ''.join(rng.choice('abc') for _ in range(rng.randint(1, 4)))
    if k == 6:
        return rng.choice([b'ab', b'', b'x,y'])
    return rng.randint(0, 9)


def mutate(v, rng):
    """A value near v: one item changed, cut or added (a false value that shares v's prefix)."""
    if isinstance(v, (list, tuple)) and v:
        items = list(v)
        k = rng.randrange(3)
        j = rng.randrange(len(items))
        if k == 0:
            items[j] = mutate(items[j], rng)
        elif k == 1:
            items = items[:j]
        else:
            items.insert(j + 1 if rng.random() < 0.5 else len(items), gen_atom(rng))
        return type(v)(items)
    if isinstance(v, bool) or v is None:
        return rng.choice([0, 1, 'None', (v,)])
    if isinstance(v, int):
        return v + rng.choice([1, -1, 10, 100])
    if isinstance(v, float):
        return v * 2 + 1
    if isinstance(v, (str, bytes)):
        return v + v[:1] if v else (type(v)() + (b'a' if isinstance(v, bytes) else 'a'))
    return gen_atom(rng)


def forms(v, rng):
    """Texts that write v (or nearly): its repr, the bare tuple, spaces and new lines inside brackets, a trailing comma."""
    out = [repr(v)]
    if isinstance(v, tuple) and len(v) >= 2:
        out.append(repr(v)[1:-1])
    if isinstance(v, (list, tuple)) and v:
        out.append(repr(v).replace(', ', ',').replace(',', rng.choice([', ', ' ,', ',\n ', ',  '])))
    if rng.random() < 0.3:
        s = out[0]
        j = rng.randrange(len(s) + 1)
        out.append(s[:j] + rng.choice(['#', '\\', ' ', 'x', '\n', '}', ',']) + s[j:])
    return out


def gen_case(rng, long_ok=False):
    box = gen_value(rng, long_ok=long_ok)
    falses = []
    for _ in range(rng.randint(1, 4)):
        falses.append(mutate(box, rng) if rng.random() < 0.7 else gen_value(rng, long_ok=long_ok))
    head, tail = rng.choice(HEADS)
    target = rng.choice([box] + falses)
    texts = [head + f + tail for f in forms(target, rng)]
    return box, falses, texts


def synth_pieces(texts, rng):
    """A small vocabulary: every character of the texts, random 2-5 character runs of them, and pieces of the grammar."""
    ps = set('0123456789,() []{}\'"#\\.-+e\n`xabj')
    ps |= {', ', ' ,', '),', '],', '12', ' 1', '3,', '1)', "'a'", '"a', 'True', 'Tr', 'None', 'False', ' (', ' [', '[/', '[/ANSWER]',
           '==', '\\boxed{', '```', '0x', '1e', 'e-', '.5', ' -', 'b\'', 'r"', '}$', '  ', '\n\n', '...'}
    for t in texts:
        ps |= set(t)
        for _ in range(30):
            if len(t) > 2:
                j = rng.randrange(len(t) - 1)
                ps.add(t[j:j + rng.randint(2, 5)])
    return sorted(ps)


def ban_read(box, falses, pieces):
    return CC.CodeBanRead(dict(status='ok', value_repr=repr(box)), [(repr(f), f) for f in falses], pieces)


class Equal:
    def assert_same(self, cb, text):
        a = cb.ban(text)
        b = cb._ban_reference(text)
        COUNT['ban'] += 1
        self.assertEqual((a[0], a[1], a[2]), (b[0], b[1], b[2]), repr(text[-120:]))

    def assert_reach(self, V, kind, s, ps):
        r = CC._Resume(V, kind)
        r.set(s)
        for p in ps:
            COUNT['reach'] += 1
            self.assertEqual(r.reach(p, 10 ** 6), CC.reach(s + p, V, kind), (repr(s[-80:]), p, kind))


class Synthetic(unittest.TestCase, Equal):
    """Every character prefix of every reply of 160 seeded cases (40 unless MIP_PB40_LONG=1), against the oracle, the ban's instance kept across prefixes
    (the resume moves on from the last slot text); then a random order of prefixes (a rewind)."""

    def test_every_prefix(self):
        rng = random.Random(4040)
        for c in range(160 if FULL else 40):
            box, falses, texts = gen_case(rng, long_ok=(c % 8 == 0))
            pieces = synth_pieces(texts, rng)
            cb = ban_read(box, falses, pieces)
            for text in texts:
                if len(text) <= 260:
                    cuts = range(len(text) + 1)
                else:   # a long value: every comma and 60 seeded cuts
                    cuts = sorted({j + 1 for j, ch in enumerate(text) if ch == ','} | {rng.randrange(len(text) + 1) for _ in range(60)})
                for k in cuts:
                    self.assert_same(cb, text[:k])
                order = list(cuts)
                rng.shuffle(order)
                for k in order[:25]:
                    self.assert_same(cb, text[:k])

    def test_reach_itself(self):
        """`_Resume.reach(p)` against `reach(s + p)` for every piece of the vocabulary, false values and the box value, every kind."""
        rng = random.Random(4041)
        for c in range(60 if FULL else 15):
            box, falses, texts = gen_case(rng, long_ok=(c % 6 == 0))
            pieces = synth_pieces(texts, rng) + ['', ', 5', ')}', "', '", '\n[/ANSWER]']
            for text in texts:
                slot = CC.slot_of(text)
                if slot is None:
                    continue
                kind, s = slot
                start = len(text) - len(s)
                cuts = sorted({rng.randrange(len(s) + 1) for _ in range(12)} | {len(s)})
                for k in cuts:
                    for V in [box] + falses:
                        self.assert_reach(V, kind, s[:k], pieces)
                    for other in ('box', 'line', 'span', 'fence'):
                        self.assert_reach(box, other, s[:k], pieces[:40])
                self.assertGreaterEqual(start, 0)

    def test_long_tuple_by_comma(self):
        """A 300-item tuple and a list of 120 two-item lists: every item boundary and the cuts inside the last item."""
        rng = random.Random(4042)
        box = tuple(range(1000, 1300))
        falses = [tuple(range(1000, 1200)) + (7,) * 100, tuple(range(1000, 1299)), box[:-1] + (-5,)]
        lbox = [[i, -i] for i in range(120)]
        lfalses = [[[i, -i] for i in range(80)] + [[0, 1]] * 40, lbox[:100], lbox[:-1] + [[119, 119]]]
        for b, fs in ((box, falses), (lbox, lfalses)):
            for head, tail in HEADS[:4]:
                for target in [b] + fs:
                    text = head + repr(target) + tail
                    pieces = synth_pieces([text], rng)
                    cb = ban_read(b, fs, pieces)
                    cuts = [j for j in range(len(head), len(text) + 1) if text[j - 1] in ',]' or j > len(text) - 12]
                    for k in cuts[::7 if FULL else 40] + cuts[-12:]:
                        self.assert_same(cb, text[:k])

    def test_past_the_recursion_limit(self):
        """A tuple past the interpreter's recursion limit: the old walk answers 'unknown' there, and the new one asks it."""
        box = tuple(range(1500))
        cb = ban_read(box, [box[:-1] + (9,)], list('0123456789, ()'))
        text = '\\boxed{(' + ', '.join(map(str, box[:1400])) + ', '
        self.assert_same(cb, text)
        self.assert_same(cb, text[:-300])

    @classmethod
    def tearDownClass(cls):
        print(f"\nPB-40 equivalence (synthetic): {COUNT['ban']} ban calls, {COUNT['reach']} readings equal to the oracle")


TOK_DIR = os.environ.get('MIP_TOK', '')


@unittest.skipUnless(TOK_DIR and (Path(TOK_DIR) / 'tokenizer.json').exists(), 'MIP_TOK names no tokenizer folder')
class RealPieces(unittest.TestCase, Equal):
    """The 4B's own pieces: every token boundary of short and medium replies, as the model's tokenizer splits them."""

    @classmethod
    def setUpClass(cls):
        from transformers import AutoTokenizer
        from tools.igc.token_trie import vocab_pieces
        cls.tok = AutoTokenizer.from_pretrained(TOK_DIR)
        cls.pieces = vocab_pieces(cls.tok)
        cls.n0 = COUNT['ban']

    def boundaries(self, text):
        ids = self.tok.encode(text, add_special_tokens=False)
        return [self.tok.decode(ids[:k]) for k in range(len(ids) + 1)]

    def test_short_and_medium(self):
        rng = random.Random(4050)
        cases = [(12, [13, -12, 120]), (-3.5, [-3.25, 3.5]), ('a,b', ['a,c', 'ab']), ((1, 2, 3), [(1, 2, 4), (1, 2)]),
                 ([[1, 2], [3]], [[[1, 2], [4]], [[1, 2]]]), (('x', None, True), [('x', None, False), ('x',)]),
                 ((-1, 2.5, 'q'), [(-1, 2.5, 'r'), (-1, 2.25)])]
        for _ in range(6):
            box, falses, _texts = gen_case(rng)
            cases.append((box, falses))
        for box, falses in cases:
            cb = ban_read(box, falses, self.pieces)
            head, tail = rng.choice(HEADS)
            for target in [box] + falses[:2]:
                for prefix in self.boundaries(head + repr(target) + tail):
                    self.assert_same(cb, prefix)

    @unittest.skipUnless(os.environ.get('MIP_PB40_LONG') == '1', 'MIP_PB40_LONG=1 runs the long real-vocabulary oracle (minutes)')
    def test_long_sampled(self):
        """A 200-item tuple and a list of 100 two-item lists, a seeded sample of 3 token boundaries each (the oracle: ~10-15 s a call)."""
        rng = random.Random(4051)
        box = tuple(range(1000, 1200))
        falses = [tuple(range(1000, 1150)) + tuple(range(5000, 5050)), box[:-1] + (0,)]
        lbox = [[i, i + 1] for i in range(100)]
        lfalses = [[[i, i + 1] for i in range(60)] + [[0, 0]] * 40]
        for b, fs, (head, tail) in ((box, falses, HEADS[0]), (lbox, lfalses, HEADS[1])):
            cb = ban_read(b, fs, self.pieces)
            bs = self.boundaries(head + repr(fs[0]) + tail)
            for prefix in [bs[k] for k in sorted(rng.sample(range(len(bs) // 3, len(bs)), 3))]:
                self.assert_same(cb, prefix)

    @classmethod
    def tearDownClass(cls):
        print(f"\nPB-40 equivalence (4B pieces): {COUNT['ban'] - cls.n0} ban calls equal to the oracle")


if __name__ == '__main__':
    unittest.main()
