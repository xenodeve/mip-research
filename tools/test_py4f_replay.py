"""scripts/pc/py4f_replay.py: the false side's 'unknown' count (modules master plan PY4f). At a step where the open slot's reading
(code_check.reach) is 'unknown' on a value proved false, CodeBanRead brings no ban from that value; the replay counts such steps, the
form class of the slot text there (classified mechanically, never printed), the steps whose written token moved the slot from 'on' a
value proved false into 'unknown' (an entry), and the steps whose written token reads 'on' a value proved false and 'off' the box value
and still was not in the ban (a miss: the trie walk stops at a piece that passes through 'unknown'). Synthetic values and a toy
tokenizer only: no record, no gold, no reply text."""
import unittest

from scripts.pc import py4f_replay as R
from tools.igc import code_check as CC


class Tok:
    """A toy tokenizer: an id is its piece."""
    def __init__(self, pieces):
        self.pieces = list(pieces)
        self.at = {p: i for i, p in enumerate(self.pieces)}

    def decode(self, ids):
        return ''.join(self.pieces[i] for i in ids)

    def ids(self, *parts):
        return [self.at[p] for p in parts]


class UnknownForm(unittest.TestCase):
    def check(self, text, value, kind, want):
        self.assertEqual(CC.reach(text, value, kind)[0], 'unknown', (text, kind))
        self.assertEqual(R.unknown_form(text, kind, value), want, (text, kind))

    def test_classes(self):
        self.check(' 5 # x', 5, 'line', 'a comment after a value that reads as the false value')
        self.check(' (5, # x', (5, 6), 'line', 'a comment after other text')
        self.check('# c', 5, 'fence', 'a comment before any value')
        self.check('\n5', 5, 'line', 'a new line at the top of the slot')
        self.check(' -(5', -5, 'line', 'a sign before a parenthesis')
        self.check(' 0x', 5, 'line', 'a number in another base, with an underscore or a j')
        self.check(' 5+0', 5, 'line', 'a complex tail (a number, then a sign)')
        self.check(" 'a{", 'a{b', 'box', 'a brace inside a string in a box')
        self.check(' {1', {1, 2}, 'line', 'a dict or a set')
        deep = []
        for _ in range(70):
            deep = [deep]
        self.check('[' * 70, deep, 'line', 'deep nesting')

    def test_backslash_before_a_value(self):
        t = '\\'
        self.assertEqual(CC.reach(t, 5, 'box')[0], 'unknown')
        self.assertEqual(R.unknown_form(t, 'box', 5), 'a backslash before any value (a LaTeX command or a line continuation)')


class Counts(unittest.TestCase):
    BOX = dict(status='ok', value_repr='7')

    def run_one(self, pieces, reply_parts):
        tok = Tok(pieces)
        rp = R.Replay(tok, tok.pieces, ())
        reply_ids = tok.ids(*reply_parts)
        reply = tok.decode(reply_ids)
        events = [dict(kind=CC.RETURN_KIND, stated='5')]   # the value proved false: 5 (the box value: 7)
        rp.one('q#0', 'q', 'thinking</think>' + reply, reply_ids, self.BOX, '', events, {})
        return rp

    def test_a_comment_after_the_false_value(self):
        pieces = ['f(1)', ' ==', ' ', '5', ' #', ' done', '\n', '7']
        rp = self.run_one(pieces, ['f(1)', ' ==', ' ', '5', ' #', ' done', '\n'])
        u = rp.unk_out()
        self.assertEqual(u['steps'], 2)                    # the slot after ` #` and after ` done`
        self.assertEqual(u['answers'], 1)
        self.assertEqual(u['questions'], 1)
        self.assertEqual(u['ids'], ['q#0'])
        self.assertEqual(u['form_steps'], {'a comment after a value that reads as the false value': 2})
        self.assertEqual(u['by_reply_class']['false']['steps'], 2)
        self.assertEqual(u['entry']['steps'], 1)           # ` #` took the slot from 'on' 5 into 'unknown'
        self.assertEqual(u['entry']['box_off_after'], 1)
        # the `5` was banned at the step before it: a hit precedes the unknown, so this reply is no escape through 'unknown'
        self.assertEqual(u['escape_through_unknown']['answers'], 0)
        self.assertEqual(u['miss']['steps'], 0)
        self.assertEqual(u['label_off_every_value_while_unknown'], 2)   # note (a): the reason names 'off' while the slot is 'unknown'

    def test_a_piece_that_passes_through_unknown_is_a_miss(self):
        # `0x5}` reads 5 in a box ('on', whole) but its own prefix `0x` is 'unknown', so the trie walk never offers it
        pieces = ['so', ' \\boxed{', '0x5}', '0', 'x', '5', '}', '7']
        rp = self.run_one(pieces, ['so', ' \\boxed{', '0x5}'])
        u = rp.unk_out()
        self.assertEqual(u['miss']['steps'], 1)
        self.assertEqual(u['miss']['ids'], ['q#0'])
        self.assertEqual(u['miss']['by_reply_class'], {'false': 1})
        self.assertEqual(rp.t.c['reply false: new no hit'], 1)

    def test_an_escape_through_unknown(self):
        # a fence that opens on a comment line is 'unknown' from its first token; the scorer reads the block `# out\n5` as 5, the
        # value proved false, and no ban came before: an escape through 'unknown'
        pieces = ['so', '\n```python\n', '# out', '\n', '5', '\n```', '7']
        rp = self.run_one(pieces, ['so', '\n```python\n', '# out', '\n', '5', '\n```'])
        u = rp.unk_out()
        self.assertEqual(u['steps'], 3)
        self.assertEqual(u['form_steps'], {'a comment before any value': 3})
        self.assertEqual(u['entry']['steps'], 1)           # the slot opened straight into 'unknown' at `# out`
        self.assertEqual(u['escape_through_unknown'], dict(answers=1, questions=1, ids=['q#0']))
        self.assertEqual(rp.t.c['reply false: new no hit'], 1)


if __name__ == '__main__':
    unittest.main()
