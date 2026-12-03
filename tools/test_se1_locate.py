"""SE1 (a): the locating rule of MIP-Search's detector (scripts/pc/se1_locate.py), on invented text (no set's row)."""
import unittest

from scripts.pc import se1_locate as L

Q = 'Who directed the film Blue Harbour?'


class ProposedNames(unittest.TestCase):
    def test_labels_questions_and_the_questions_words_are_not_names(self):
        t = ('1.  **Identify the subject:** the film.\n*   **Director**: unknown\n*   **Blue Harbour**\n*   **Is it a remake?**\n'
             '*   **not**\n*   Director: **Ann Moss**? No.')
        self.assertEqual([n for _, n in L.proposed_names(t, Q)], ['Ann Moss'])

    def test_first_name_moment_is_its_first_plain_occurrence(self):
        t = 'Director: Ann Moss, I think.\nWait, is it **Ann Moss**? Or **Tom Reed**?'
        name, at = L.first_name_moment(t + '\n</think>\n\nAnn Moss.', Q)
        self.assertEqual((name, at), ('Ann Moss', t.index('Ann Moss')))

    def test_word_boundaries(self):
        t = 'Stanford maybe. The director is **Ford**.'
        self.assertEqual(L.first_name_moment(t, Q), ('Ford', t.index('**Ford**') + 2))

    def test_value_after_a_label_of_the_questions_words(self):
        t = '*   Title: Blue Harbour\n*   Director: Ann K. Moss? No.\n*   Director: **Tom Reed**'
        q = 'Who was the director of Blue Harbour?'
        self.assertEqual(L.first_name_moment(t, q), ('Ann K. Moss', t.index('Ann K.')))
        # a label that is not the question's words names no candidate
        self.assertIsNone(L.first_name_moment('*   Producer: Ann Moss.', q))

    def test_possessive_in_the_question(self):
        q = "What is Ann Moss's occupation?"
        self.assertEqual(L.first_name_moment('The subject is **Ann Moss**. She was a **painter**.', q)[0], 'painter')

    def test_none_when_nothing_is_bolded(self):
        self.assertIsNone(L.first_name_moment('I do not recall who directed it. Hmm.', Q))

    def test_only_the_thinking_is_read(self):
        self.assertIsNone(L.first_name_moment('No idea.\n</think>\n\nIt was **Ann Moss**.', Q))

    def test_gold_and_matched_alias(self):
        self.assertTrue(L.name_is_gold('Ann B. Moss', ['Ann B. Moss', 'Moss']))
        self.assertTrue(L.name_is_gold('Moss', ['Ann Moss', 'Moss']))
        self.assertFalse(L.name_is_gold('Ann', ['Ann Moss']))
        self.assertEqual(L.matched_alias('x\n</think>\n\nThe film was directed by **Ann Moss**.\n\nIt won prizes.',
                                         ['Moss Ann', 'Ann Moss']), 'Ann Moss')


class Tokens(unittest.TestCase):
    def test_byte_starts_and_char_to_token(self):
        vocab = {1: 'Hi', 2: 'Ġthere', 3: 'Ġcaf', 4: 'Ã©', 5: '</think>'}
        starts, total = L.token_byte_starts([1, 2, 3, 4, 5], vocab.get, special={5})
        text = 'Hi there café</think>'
        self.assertEqual(total, len(text.encode('utf-8')))
        self.assertEqual(L.token_at_char(text, text.index('there'), starts), 1)
        self.assertEqual(L.token_at_char(text, text.index('é'), starts), 3)
        self.assertEqual(L.token_at_char(text, text.index('</think>'), starts), 4)

    def test_first_repeated_line(self):
        # one character a token: a line of 12 characters is 12 tokens long
        text = 'x\nabcdefghijkl\nmnopqrstuvwx\nab\nabcdefghijkl\nmnopqrstuvwx'
        starts = list(range(len(text)))
        self.assertEqual(L.first_repeated_line(text, starts), text.index('abcdefghijkl', 5))
        self.assertIsNone(L.first_repeated_line('abc\nabc\n', list(range(8))))   # short lines never count
        self.assertIsNone(L.first_repeated_line(text, starts, end=text.index('ab\n')))


class Detect(unittest.TestCase):
    def test_auroc_and_youden(self):
        from scripts.pc import se1_detect as D
        self.assertEqual(D.auroc([3, 4], [1, 2]), 1.0)
        self.assertEqual(D.auroc([1], [1]), 0.5)
        self.assertIsNone(D.auroc([1], []))
        j, thr = D.youden([3, 4, 0.5], [1, 2])
        self.assertEqual((round(j, 3), thr), (0.667, 3))

    def test_features(self):
        from scripts.pc import se1_detect as D
        f = D.features(dict(p=0.5, h=1.0, top=[(1, 0.2), (2, 0.5), (3, 0.1)]))
        self.assertEqual((f['margin'], round(f['out64'], 3)), (0.3, 0.2))


if __name__ == '__main__':
    unittest.main()
