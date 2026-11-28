"""A clause that reports a belief or a past writing is not an equality: no value is put there (2026-11-24).
inline_found takes the text before the `=`."""
import unittest

from tools.igc.tir4b import inline_found


def put(text):
    return inline_found(text, use_mathbackend=True)


class ReportedClause(unittest.TestCase):
    def test_report_refused(self):
        self.assertIsNone(put('Wait, earlier I calculated $696928520 / 6 '))
        self.assertIsNone(put('Maybe I thought $696928520 / 6 '))
        self.assertIsNone(put('If I had interpreted $28 - -3$ as 25, it would be $35 - 25 + 241 '))
        self.assertIsNone(put('Because I wrote $35 - 25 + 241 '))

    def test_equality_kept(self):
        self.assertEqual(put('So $696928520 / 6 ')[1], '348464260/3')
        self.assertEqual(put('Then $35 - 25 + 241 ')[1], '251')
        self.assertEqual(put('I thought about it. Now $35 - 25 + 241 ')[1], '251')   # another sentence


if __name__ == '__main__':
    unittest.main()
