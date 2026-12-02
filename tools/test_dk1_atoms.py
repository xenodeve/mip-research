"""DK1 atoms: sentence split, sections, the names-subject flag, provenance. Invented articles only (no dump is read)."""
import unittest

try:
    import blingfire  # noqa: F401
    HAVE = True
except ImportError:
    HAVE = False

if HAVE:
    from tools.dk1 import atoms as A


ART = dict(
    id='12', url='https://en.wikipedia.org/wiki?curid=12', title='Ostrava Glassworks (company)',
    text=('Ostrava Glassworks is a glass maker founded in 1921 by Dr. Jan Novak. It employs 3.5 thousand people.\n\n'
          'History\n\n'
          'In 1950 the plant moved to St. Louis, Missouri. The U.S. branch closed in 1999. '
          'Ostrava Glassworks reopened it in 2004.\n\n'
          'Products\n\n'
          'It makes bottles.'))


@unittest.skipUnless(HAVE, 'blingfire not installed (pip install blingfire)')
class SplitTest(unittest.TestCase):
    def test_abbreviation_and_decimal_do_not_split(self):
        text = 'It was founded by Dr. Jan Novak in 1921. Its output was 3.5 tonnes a day. The U.S. office opened.'
        got = [text[a:b] for a, b in A.split_sentences(text)]
        self.assertEqual(got, ['It was founded by Dr. Jan Novak in 1921.', 'Its output was 3.5 tonnes a day.',
                               'The U.S. office opened.'])

    def test_offsets_are_character_offsets_with_non_ascii(self):
        text = 'Zoë Bäck lived in Kraków. She left in 1990.'
        spans = A.split_sentences(text)
        self.assertEqual([text[a:b] for a, b in spans], ['Zoë Bäck lived in Kraków.', 'She left in 1990.'])

    def test_lines_are_split_apart_and_blank_lines_give_nothing(self):
        text = 'First line.\n\n\nHeading\nSecond line'
        self.assertEqual([text[a:b] for a, b in A.split_sentences(text)], ['First line.', 'Heading', 'Second line'])
        self.assertEqual(A.split_sentences(''), [])
        self.assertEqual(A.split_sentences('\n \n'), [])


@unittest.skipUnless(HAVE, 'blingfire not installed (pip install blingfire)')
class AtomTest(unittest.TestCase):
    def setUp(self):
        self.atoms = A.article_atoms(ART, dump='20231101.en')

    def test_provenance_and_span(self):
        for i, t in enumerate(self.atoms):
            self.assertEqual(t['sent_idx'], i)
            self.assertEqual(t['atom_id'], f'12-{i}')
            self.assertEqual(t['article_id'], '12')
            self.assertEqual(t['title'], ART['title'])
            self.assertEqual(t['dump'], '20231101.en')
            self.assertEqual(ART['text'][t['start']:t['end']], t['text'])
            self.assertEqual(t['source_url'], ART['url'])
            a, b = t['char_span']
            self.assertEqual(ART['text'][a:b], t['text'])
            self.assertEqual((a, b), (t['start'], t['end']))

    def test_sections(self):
        by_text = {t['text']: t for t in self.atoms}
        self.assertEqual(by_text['It employs 3.5 thousand people.']['section'], '')
        self.assertTrue(by_text['History']['is_heading'])
        self.assertEqual(by_text['The U.S. branch closed in 1999.']['section'], 'History')
        self.assertEqual(by_text['It makes bottles.']['section'], 'Products')
        self.assertFalse(by_text['It makes bottles.']['is_heading'])   # the last line is never a heading

    def test_names_subject(self):
        by_text = {t['text']: t for t in self.atoms}
        self.assertTrue(by_text['Ostrava Glassworks reopened it in 2004.']['names_subject'])
        self.assertFalse(by_text['It makes bottles.']['names_subject'])   # pronoun: the stated gap

    def test_title_keys(self):
        self.assertEqual(A.title_base('Mercury (planet)'), 'Mercury')
        self.assertEqual(A.title_base('Mercury'), 'Mercury')
        keys = A.title_keys(ART)
        self.assertEqual(keys, [dict(key='ostrava glassworks company', kind='title', article_id='12'),
                                dict(key='ostrava glassworks', kind='title_base', article_id='12')])
        self.assertEqual(A.title_keys(dict(id='3', title='The Beatles')), [dict(key='beatles', kind='title', article_id='3')])


if __name__ == '__main__':
    unittest.main()
