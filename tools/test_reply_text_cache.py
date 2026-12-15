"""PB-46 (i): the post-`</think>` ban step's whole-reply work per token, made to cost no more as the reply grows, with the same answers.

The channel's ban step (Rollout.channel_code_ban_step, run before every sample after `</think>`) decoded the whole reply at every token
and scanned the answer for its last `</think>` four times in Python (answer_start); the fork runner's harness counter decoded it again.
At 40k reply tokens that was ~21 ms a token on the PC (scripts/pc/ban_path_profile.py), and it grows with the reply. Two changes:
  - answer_start(): the last `</think>` found by the list's own reverse search, not a Python loop: the same index, always;
  - Rollout.reply_text(ids): tok.decode(ids), with the text of the last call's ids reused when these ids extend them. Exact only for a
    ByteLevel decoder with no clean-up (the 4B's: the decode is bytes joined then read as UTF-8), and only when the reused text ends at a
    character boundary (no U+FFFD at its end, which an incomplete UTF-8 sequence would leave); any other tokenizer decodes whole, as
    before.
The oracle is the old code: the Python loop, and tok.decode of the whole list. MIP_TOK=<the 4B's tokenizer folder> adds the cases on
the real tokenizer (split multi-byte characters, special tokens, a cut back and a reply rewritten)."""
import os
import random
import unittest

from tools.igc import tir4b
from tools.test_igc_tir4b import IDS, TOK

TOK_DIR = os.environ.get('MIP_TOK', '')
HAVE_TOK = bool(TOK_DIR) and os.path.isdir(TOK_DIR)


def reference_answer_start(out, close):
    for j in range(len(out) - 1, -1, -1):
        if out[j] == close:
            return j + 1
    return 0


def bytes_to_unicode():
    """GPT-2's byte-level alphabet (the map every ByteLevel tokenizer uses): byte -> the one character that stands for it."""
    bs = list(range(ord('!'), ord('~') + 1)) + list(range(ord('\xa1'), ord('\xac') + 1)) + list(range(ord('\xae'), ord('\xff') + 1))
    cs, n = bs[:], 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return dict(zip(bs, map(chr, cs)))


def rollout(tok=TOK, ids=IDS):
    return tir4b.Rollout(dict(id='t-1', question='q', answer='1'), 0, [1, 2, 3], tir4b.Arm(), ids, tok, seed=1)


class AnswerStart(unittest.TestCase):
    def test_same_index_as_the_loop(self):
        close = IDS.think_close
        rnd = random.Random(7)
        r = rollout()
        for n in list(range(0, 12)) + [100, 1000]:
            for _ in range(30):
                out = [rnd.choice((close, 105, 106, 107)) for _ in range(n)]
                r.out = out
                self.assertEqual(r.answer_start(), reference_answer_start(out, close), out[:20])

    def test_no_mark_and_mark_last(self):
        r = rollout()
        r.out = [105, 106, 107]
        self.assertEqual(r.answer_start(), 0)
        r.out = [105, IDS.think_close]
        self.assertEqual(r.answer_start(), 2)
        r.out = []
        self.assertEqual(r.answer_start(), 0)


class ReplyTextOther(unittest.TestCase):
    def test_a_tokenizer_that_is_not_byte_level_decodes_whole(self):
        r = rollout()   # the stand-in tokenizer: no ByteLevel backend
        ids = TOK.encode('So f(1) == 2.\n', add_special_tokens=False)
        for k in range(len(ids) + 1):
            self.assertEqual(r.reply_text(ids[:k]), TOK.decode(ids[:k]))
        self.assertFalse(r._reply_cache.on)


@unittest.skipUnless(HAVE_TOK, 'MIP_TOK names no tokenizer folder')
class ReplyTextReal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from transformers import AutoTokenizer, GenerationConfig
        cls.tok = AutoTokenizer.from_pretrained(TOK_DIR)
        cls.ids = tir4b.Ids(cls.tok, tir4b.eos_ids(TOK_DIR, cls.tok, GenerationConfig))

    def walk(self, seq, r=None):
        """Every prefix of seq in order, then a cut back and a different continuation, each against the whole decode."""
        r = r or rollout(self.tok, self.ids)
        r.reply_text([])
        self.assertTrue(r._reply_cache.on)
        for k in range(len(seq) + 1):
            self.assertEqual(r.reply_text(seq[:k]), self.tok.decode(seq[:k]), k)
        return r

    def test_multibyte_characters_split_across_tokens(self):
        text = 'ค่า f(1) == 2 ✓ 数学 😀🙂 é́ — "x"\n```python\nprint(1)\n```\n[ANSWER] f(1) == 2 [/ANSWER]'
        seq = self.tok.encode(text * 3, add_special_tokens=False)
        # single-byte tokens of a 4-byte character, so a prefix ends inside it
        seq += [self.tok.convert_tokens_to_ids(t) for t in self.tok.convert_ids_to_tokens(self.tok.encode('😀', add_special_tokens=False))]
        seq += self.tok.encode(' then 😀', add_special_tokens=False)
        self.walk(seq)

    def test_byte_tokens_one_by_one(self):
        # every byte of a run of 3- and 4-byte characters as its own token: most prefixes end inside a character
        from tools.igc.token_trie import vocab_pieces  # noqa: F401 - the 4B's pieces exist
        raw = 'ก数😀'.encode('utf-8') * 4
        byte_tok = {}
        for t in range(len(self.tok)):
            p = self.tok.convert_ids_to_tokens(t)
            if isinstance(p, str) and len(p) == 1:
                byte_tok.setdefault(p, t)
        b2u = bytes_to_unicode()
        seq = [byte_tok[b2u[b]] for b in raw]
        self.walk(seq)

    def test_special_tokens_and_a_mark_in_the_reply(self):
        sp = [self.tok.convert_tokens_to_ids(x) for x in ('</think>', '<|im_end|>', '<think>')]
        seq = self.tok.encode('a 😀 b', add_special_tokens=False) + sp + self.tok.encode('数 c', add_special_tokens=False) + sp[:1]
        self.walk(seq)

    def test_cut_back_and_rewritten(self):
        a = self.tok.encode('First reply ค่า 1 😀 and more text here.', add_special_tokens=False)
        b = self.tok.encode(' A rewritten tail 数学.', add_special_tokens=False)
        r = self.walk(a)
        cut = a[:len(a) // 2]
        self.assertEqual(r.reply_text(cut), self.tok.decode(cut))
        self.walk(cut + b, r)
        other = b + a
        self.assertEqual(r.reply_text(other), self.tok.decode(other))

    def test_random_sequences(self):
        rnd = random.Random(11)
        n = len(self.tok)
        for _ in range(20):
            seq = [rnd.randrange(n) for _ in range(60)]
            self.walk(seq)


if __name__ == '__main__':
    unittest.main()
