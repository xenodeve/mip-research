"""The row builders of the parallel modules' first passes (scripts/pc/search_rows.py, scripts/pc/cruxeval_rows.py), on synthetic rows
only: no set file is read here."""
import hashlib
import unittest

from scripts.pc import cruxeval_rows as cr
from scripts.pc import search_rows as sr
from tools.igc import suite_score as s


class SearchRows(unittest.TestCase):
    def test_split_is_the_salted_hash(self):
        for rid in ('popqa-1', 'popqa-4222', 'simpleqa-0', 'simpleqa-17'):
            digit = hashlib.sha256(rid.encode()).hexdigest()[0]
            self.assertEqual(sr.half(rid), 'arm' if digit in '01234567' else 'final')
            tune = hashlib.sha256(('hesitate-1201:' + rid).encode()).hexdigest()[0] in '01234567'
            self.assertEqual(sr.side(rid), 'tune' if tune else 'check')

    def test_aliases_that_normalise_to_nothing_are_dropped_not_fatal(self):
        row, reason = sr.kqa_row('popqa-x', 'Who?', ['The', '...'], set='popqa')
        self.assertIsNone(row)
        self.assertEqual(reason, 'every alias normalises to nothing')
        with self.assertRaises(ValueError):   # suite_row still refuses it; the builder filters first
            s.suite_row(dict(id='popqa-x', suite='kqa', question='Who?', answer=['The', '...']))
        self.assertEqual(sr.kqa_row('popqa-y', 'Who?', None)[1], 'gold is not a non-empty list of strings')
        self.assertEqual(sr.kqa_row('popqa-z', ' ', ['Ann'])[1], 'no question')
        row, reason = sr.kqa_row('popqa-w', 'Who?', ['Ann', 'the'], set='popqa')
        self.assertIsNone(reason)
        self.assertEqual((row['suite'], row['answer']), ('kqa', ['Ann', 'the']))

    def test_build_popqa_drops_and_counts(self):
        raw = [dict(id=str(i), question=f'Q{i}?', possible_answers='["A%d"]' % i, prop='p', s_pop=str(i)) for i in range(60)]
        raw[0]['possible_answers'] = '["the", "!"]'
        raw[1]['possible_answers'] = 'not json'
        rows, dropped, final, cuts = sr.build_popqa(raw)
        arm = [r for r in raw if sr.half('popqa-' + r['id']) == 'arm']
        self.assertEqual(len(rows) + len(dropped), len(arm))
        self.assertEqual(final, 60 - len(arm))
        self.assertEqual(len(cuts), 3)
        for d in dropped:
            self.assertIn(d['id'], ('popqa-0', 'popqa-1'))
        self.assertTrue(all(r['family'].startswith('p|q') and r['half'] == 'arm' for r in rows))

    def test_simpleqa_metadata_as_python_repr(self):
        self.assertEqual(sr.simpleqa_meta("{'topic': 'Art', 'urls': ['x']}")['topic'], 'Art')
        self.assertEqual(sr.simpleqa_meta('{"topic": "Art"}')['topic'], 'Art')
        self.assertEqual(sr.simpleqa_meta("__import__('os')"), {})   # read, never evaluated

    def test_allocation(self):
        q = sr.allocate({'a': 50, 'b': 30, 'c': 20, 'd': 1}, 10)
        self.assertEqual(sum(q.values()), 10)
        self.assertEqual(q, {'a': 5, 'b': 3, 'c': 2, 'd': 0})
        self.assertEqual(sum(sr.allocate({'a': 3, 'b': 3, 'c': 3}, 4).values()), 4)
        self.assertEqual(sr.allocate({'a': 2}, 5), {'a': 2})   # more asked than there are: all of them

    def test_draw_is_fixed(self):
        rows = [dict(id=f'popqa-{i}', family='f%d' % (i % 3)) for i in range(30)]
        a, _ = sr.draw(rows, 9)
        b, _ = sr.draw(list(reversed(rows)), 9)
        self.assertEqual([r['id'] for r in a], [r['id'] for r in b])   # independent of the input order
        self.assertEqual(len(a), 9)

    def test_fresh_salt_is_new_and_draws_another_order(self):
        self.assertNotEqual(sr.FRESH_SALT, sr.DRAW_SALT)
        rows = [dict(id=f'popqa-{i}', family='f') for i in range(40)]
        a, _ = sr.draw(rows, 10)
        b, _ = sr.draw(rows, 10, sr.FRESH_SALT)
        self.assertNotEqual([r['id'] for r in a], [r['id'] for r in b])
        self.assertEqual(b, sorted(rows, key=lambda r: hashlib.sha256((sr.FRESH_SALT + r['id']).encode()).hexdigest())[:10])

    def test_fresh_pool_excludes_by_id_and_by_question_text(self):
        seen = {'popqa-1': 'x', 'popqa-2': 'x'}
        old = [dict(id='popqa-1', question='Who wrote X?'), dict(id='popqa-2', question='What is Y?')]
        rows = [dict(id='popqa-2', question='What is Y?'), dict(id='popqa-3', question='who wrote  X'),
                dict(id='popqa-4', question='Who wrote Z?')]
        pool, by_id, by_text = sr.fresh_pool(rows, old + rows, seen)
        self.assertEqual([r['id'] for r in pool], ['popqa-4'])
        self.assertEqual(by_id, ['popqa-2'])
        self.assertEqual(by_text, ['popqa-3'])   # same question after normalisation, another id

    def test_seen_ids_hold_both_draws_and_the_strays(self):
        from pathlib import Path
        root = Path(sr.__file__).resolve().parents[2]
        seen = sr.seen_ids(root)
        self.assertTrue(set(sr.SEEN_ELSEWHERE) <= set(seen))
        if (root / sr.SEEN_RECORDS[1]).exists():
            self.assertGreaterEqual(len(seen), 600)


class Se3OwnRows(unittest.TestCase):
    def test_chunk_sizes_larger_first(self):
        from scripts.pc import se3_own_rows as o
        self.assertEqual(o.chunk_sizes(138, 5), [28, 28, 28, 27, 27])
        self.assertEqual([len(p) for p in o.cut(list(range(11)), 5)], [3, 2, 2, 2, 2])

    def test_block_order_interleaves_the_sets_by_salted_hash(self):
        import json
        from scripts.pc import se3_own_rows as o
        lines = [json.dumps(dict(id=f'popqa-{i}', set='popqa')) for i in range(20)] + \
                [json.dumps(dict(id=f'simpleqa-{i}', set='simpleqa')) for i in range(10)]
        got = [json.loads(l) for l in o.block_order(lines, 'salt|')]
        self.assertEqual([r['set'] for r in got[:3]], ['popqa', 'popqa', 'simpleqa'])
        key = lambda i: hashlib.sha256(('salt|' + i).encode()).hexdigest()
        self.assertEqual([r['id'] for r in got if r['set'] == 'popqa'], sorted((f'popqa-{i}' for i in range(20)), key=key))
        self.assertEqual(o.own_ids([json.dumps(dict(id='a', fact='x', own_article=True)),
                                    json.dumps(dict(id='b', fact='x', own_article=False)), json.dumps(dict(id='c', fact=None))]), {'a'})


class CruxevalRows(unittest.TestCase):
    def test_prompt_holds_the_function_and_the_call(self):
        q = cr.make_direct_output_prompt('def f(x):\n    return x', '[1, 2]')
        self.assertTrue(q.endswith('[PYTHON]\ndef f(x):\n    return x\nassert f([1, 2]) == ??\n[/PYTHON]\n[ANSWER]\n'))
        self.assertIn('[ANSWER]\nassert f("x9j") == "x9ja"\n[/ANSWER]', q)

    def test_build(self):
        raw = [dict(id=f'sample_{i}', code='def f(x):\n    return x', input=str(i), output=str(i)) for i in range(40)]
        raw[3]['output'] = 'f(1)'   # not a literal: dropped with its reason, not a stop
        rows, dropped, final = cr.build(raw)
        arm = [r for r in raw if cr.half('cruxeval-' + r['id']) == 'arm']
        self.assertEqual(len(rows) + len(dropped), len(arm))
        self.assertEqual(final, 40 - len(arm))
        if cr.half('cruxeval-sample_3') == 'arm':
            self.assertEqual(dropped, [dict(id='cruxeval-sample_3', reason='the gold output does not read as a Python literal')])
        digests = [hashlib.sha256(r['id'].encode()).hexdigest() for r in rows]
        self.assertEqual(digests, sorted(digests))   # hash order: the pilot is the first 20
        self.assertTrue(all(r['suite'] == 'code_output' and s.right(r, f'x\n</think>\n\nassert f({r["input"]}) == {r["answer"]}')
                            for r in rows))


if __name__ == '__main__':
    unittest.main()
