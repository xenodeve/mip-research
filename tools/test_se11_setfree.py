"""scripts/pc/se11_setfree.py: the set-free relation rule and the snapshot parse, on synthetic entities (no set row, no network)."""
import json
import unittest

try:
    import tantivy  # noqa: F401
    HAVE_TANTIVY = True
except ImportError:
    HAVE_TANTIVY = False


def st(v, rank='normal', kind='item'):
    if kind == 'item':
        dv = dict(type='wikibase-entityid', value={'id': v})
    elif kind == 'time':
        dv = dict(type='time', value={'time': v, 'precision': 9})
    else:
        dv = dict(type='string', value=v)
    return dict(rank=rank, mainsnak=dict(snaktype='value', datavalue=dv))


def prop(label, aliases=(), datatype='wikibase-item'):
    return dict(labels={'en': {'value': label}}, aliases={'en': [{'value': a} for a in aliases]}, datatype=datatype, claims={})


def item(claims):
    return dict(labels={}, aliases={}, claims=claims)


@unittest.skipUnless(HAVE_TANTIVY, 'tantivy (DK1 stemmer) not installed')
class Rule(unittest.TestCase):
    def setUp(self):
        from scripts.pc import se11_setfree as M
        self.M = M
        self.ents = {
            'P1': prop('place of birth', ['born in', 'birthplace']),
            'P2': prop('date of birth', ['born'], datatype='time'),
            'P3': prop('director'),
            'P4': prop('capital'),
            'P5': prop('capital of'),
            'P6': prop('of'),   # no open-class word: matches nothing
        }

    def R(self, *ws):
        return frozenset(w for x in ws for w in self.M.name_words(x))

    def test_answer_type(self):
        at = self.M.answer_type
        self.assertEqual(at('Who wrote it?'), ('only', frozenset({'wikibase-item'})))
        self.assertEqual(at('When was it built?'), ('only', frozenset({'time'})))
        self.assertEqual(at('How many sides?'), ('only', frozenset({'quantity'})))
        self.assertIsNone(at('How did it end?'))
        self.assertEqual(at('In what year did it open?'), ('only', frozenset({'time'})))
        self.assertEqual(at('In what city was it made?'), ('not', frozenset({'time'})))
        self.assertIsNone(at('What is the name of it?'))
        self.assertIsNone(at('Name the thing.'))

    def test_match_subset_and_empty(self):
        R = self.R('born')
        self.assertEqual(self.M.match_score(R, ['born in']), 1)
        self.assertEqual(self.M.match_score(R, ['place of birth']), 0)
        self.assertEqual(self.M.match_score(R, ['of']), 0)
        self.assertEqual(self.M.match_score(self.R('capital'), ['capital of']), 1)

    def test_type_filter_breaks_birth_tie(self):
        e = dict(self.ents, Q1=item({'P1': [st('Q9')], 'P2': [st('+1950-01-01T00:00:00Z', kind='time')]}))
        R = self.R('city', 'born')
        self.assertEqual(self.M.decide(R, None, ['Q1'], e)[0], 'several pairs: one item several properties')
        s, pick = self.M.decide(R, ('not', frozenset({'time'})), ['Q1'], e)
        self.assertEqual(s, 'covered')
        self.assertEqual(pick[:2], ('Q1', 'P1'))

    def test_several_items_decline(self):
        e = dict(self.ents, Q1=item({'P3': [st('Q8')]}), Q2=item({'P3': [st('Q7')]}))
        self.assertEqual(self.M.decide(self.R('director'), None, ['Q1', 'Q2'], e)[0], 'several pairs: several items')

    def test_one_holder_among_candidates(self):
        e = dict(self.ents, Q1=item({'P3': [st('Q8')]}), Q2=item({'P4': [st('Q7')]}))
        s, pick = self.M.decide(self.R('director'), None, ['Q1', 'Q2'], e)
        self.assertEqual((s, pick[0]), ('covered', 'Q1'))

    def test_several_values_and_rank(self):
        e = dict(self.ents, Q1=item({'P3': [st('Q8'), st('Q7')]}))
        self.assertEqual(self.M.decide(self.R('director'), None, ['Q1'], e)[0], 'several values')
        e = dict(self.ents, Q1=item({'P3': [st('Q8', 'preferred'), st('Q7')]}))
        self.assertEqual(self.M.decide(self.R('director'), None, ['Q1'], e)[0], 'covered')
        e = dict(self.ents, Q1=item({'P3': [st('Q8'), st('Q7', 'deprecated')]}))
        self.assertEqual(self.M.decide(self.R('director'), None, ['Q1'], e)[0], 'covered')

    def test_no_relation_no_match_absent(self):
        e = dict(self.ents, Q1=item({'P3': [st('Q8')]}), Q2=None)
        self.assertEqual(self.M.decide(frozenset(), None, ['Q1'], e)[0], 'no relation word')
        self.assertEqual(self.M.decide(self.R('genre'), None, ['Q1'], e)[0], 'no property name matches')
        self.assertEqual(self.M.decide(self.R('director'), None, ['Q2'], e)[0], 'no property name matches')
        e['Q3'] = item({'P4': [st('Q1')]})
        self.assertEqual(self.M.decide(self.R('director', 'capital'), None, ['Q3'], e)[0], 'covered')

    def test_classify(self):
        names = {'Q8': ['Alpha Beta'], 'Q7': ['Gamma']}
        self.assertEqual(self.M.classify([st('Q8')], ['Beta'], names), ('gold', False))
        self.assertEqual(self.M.classify([st('Q8')], ['Bet'], names), ('no_exact', False))
        self.assertEqual(self.M.classify([st('Q7')], ['Delta'], names), ('wrong', False))
        self.assertEqual(self.M.classify([st('Q7')], ['Delta'], names, set_object='Q7'), ('gold', True))


class Parse(unittest.TestCase):
    def test_revision_answers(self):
        from scripts.pc.se11_setfree import parse_revision
        self.assertEqual(parse_revision({'query': {'pages': [{'pageid': 1, 'ns': 0, 'title': 'Q1'}]}}), ('absent', None))
        self.assertEqual(parse_revision({'query': {'pages': [{'missing': True, 'title': 'Q1'}]}}), ('absent', None))
        red = {'query': {'pages': [{'revisions': [{'slots': {'main': {'content': json.dumps(
            {'entity': 'Q1', 'redirect': 'Q2'})}}}]}]}}
        self.assertEqual(parse_revision(red), ('redirect', 'Q2'))
        ok = {'query': {'pages': [{'revisions': [{'slots': {'main': {'content': json.dumps({'id': 'Q1', 'claims': {}})}}}]}]}}
        self.assertEqual(parse_revision(ok)[0], 'ok')

    def test_trim_empty_maps_as_lists(self):
        from scripts.pc.se11_setfree import trim
        t = trim({'labels': [], 'aliases': [], 'claims': []})
        self.assertEqual((t['labels'], t['aliases'], t['claims']), ({}, {}, {}))


if __name__ == '__main__':
    unittest.main()
