"""PB-40b: the ban's candidate walk reads one character of each class (code_check._char_class) where the character is the text's last
one, and shares that reading with the class. Checked here against the reading of every character on its own: for slot texts that end
in every context the grammar has (between items, inside a number, a name, a string prefix, a str or bytes literal, after a backslash,
in parentheses, a bare tuple, a box), for values of every kind (with non-ASCII strings among them), every character of a wide sample
of the code space (and the 4B's own first characters when MIP_TOK names its tokenizer) reads as its class's first member does, or is
read on its own (ASCII, a case map with an ASCII character, a character of a value's string). Also the memo of a slot (CodeBanRead.ban
given the same slot twice) answers the same and hands out copies. No stored answer is read."""
import os
import unittest
import warnings

from tools.igc import code_check as CC

warnings.filterwarnings('ignore', message='invalid escape sequence')

VALUES = [5, -12, 3.5, 0, True, None, 'ab', 'é字', 'x,y', b'ab', (1, 2), (1,), [1, [2, 3]], ('a', 'ü'), [], ('', 0), 'ﬁ', 10 ** 20]
STEMS = ['', ' ', '(', '[', '1', '12', '-', '1.', '1e', '0x', 'Tr', 'N', 'r', 'b', 'br', "'", "'a", '"é', "'\\", "'\\x4", "'\\N{",
         "b'a", "'''a", '1, ', '1,', '(1, ', '[1, [2, ', "('a', ", '`', '1 ', 'ab', '5 ', "'ab'", "'ab' ", "'x,y", 'é', '( ', '1, 2']


def sample_chars():
    # every 11th code point with MIP_PB40_LONG=1 (about 2.5 min), every 47th in the suite
    out = [chr(c) for c in range(0x80, 0x30000, 11 if os.environ.get('MIP_PB40_LONG') == '1' else 47)]
    out += ['\ud800', '\udfff', '\u2028', '\u3000', '\ufeff', '\ufffd', 'é', '字', 'ü', 'ﬁ', 'İ', '\u212a', 'ſ', 'ǅ', '²', '٣', '５', 'Ｔ']
    tok = os.environ.get('MIP_TOK')
    if tok and os.path.isdir(tok):
        from transformers import AutoTokenizer
        from tools.igc.token_trie import _END, _index, vocab_pieces
        out += [c for c in _index(vocab_pieces(AutoTokenizer.from_pretrained(tok))) if c is not _END]
    return sorted({c for c in out if not c.isascii()})


class Classes(unittest.TestCase):
    def test_every_character_reads_as_its_class(self):
        chars = sample_chars()
        checked, alone, bad = 0, 0, []
        for V in VALUES:
            own = set()
            CC._chars_of(V, own)
            for kind, head in (('line', ''), ('box', ''), ('span', '\n')):
                for stem in STEMS:
                    s = head + stem
                    first = {}
                    for c in chars:
                        if c in own or CC._char_class(c) is None:
                            alone += 1
                            continue
                        got = CC.reach(s + c, V, kind)
                        k = CC._char_class(c)
                        if k not in first:
                            first[k] = got
                        elif first[k] != got:
                            bad.append((repr(V)[:20], kind, s, hex(ord(c))))
                        checked += 1
        self.assertEqual(bad[:10], [])
        self.assertGreater(checked, 20000)

    def test_ascii_and_case_maps_to_ascii_are_read_alone(self):
        for c in ['a', '1', ',', '\n', 'K', '\u212a', 'ſ', 'İ', 'ﬁ']:
            self.assertIsNone(CC._char_class(c), repr(c))
        self.assertIsNotNone(CC._char_class('字'))

    def test_the_memo_answers_the_same_and_hands_out_copies(self):
        pieces = ['', '1', '2', '3', ',', ' ', ')', '}', '12', '13', '(1', ' 3', '字', 'é']
        cb = CC.CodeBanRead({'value_repr': '(1, 2)', 'status': 'ok'}, [('(1, 3)', (1, 3))], pieces)
        if cb.box_v is CC.UNREAD:
            self.skipTest('box record form not read here')
        reply = 'So \\boxed{(1, '
        a = cb.ban(reply)
        a[0].add(-1)
        b = cb.ban(reply)
        self.assertNotIn(-1, b[0])
        self.assertEqual(b, cb._ban_reference(reply))
        self.assertEqual(len(cb._memo), 1)

    def test_the_memo_stays_bounded_on_a_long_open_slot(self):
        # one opener and a long run after it (an answer turn that never closes, PB-37): a slot the walk never takes is not kept, and
        # the characters kept never pass BAN_MEMO_CHARS however long the slot grows
        pieces = ['', '1', '2', '3', ',', ' ', ')', '}', 'a', ' a', '(1', ' 3']
        cb = CC.CodeBanRead({'value_repr': '(1, 2)', 'status': 'ok'}, [('(1, 3)', (1, 3))], pieces)
        reply = 'So \\boxed{(1, 2)} and '
        for _ in range(300):
            reply += 'a' * 50
            cb.ban(reply)
        self.assertEqual(len(cb.__dict__.get('_memo', {})), 0)   # off every value proved false: no walk, nothing kept
        old = CC.BAN_MEMO_CHARS
        try:
            CC.BAN_MEMO_CHARS = 2000
            cb = CC.CodeBanRead({'value_repr': '(1, 2)', 'status': 'ok'}, [('(1, 3)', (1, 3))], pieces)
            reply = 'So \\boxed{(1, '
            for _ in range(400):
                reply += ' '   # white space inside the tuple: the slot stays on (1, 3), the walk runs every step
                cb.ban(reply)
                self.assertLessEqual(cb._memo_chars, 2000 + len(reply))
                self.assertLessEqual(sum(len(k[1]) for k in cb._memo), 2000)
            self.assertEqual(cb.ban(reply), cb._ban_reference(reply))
        finally:
            CC.BAN_MEMO_CHARS = old


if __name__ == '__main__':
    unittest.main()
