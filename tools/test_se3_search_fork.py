"""SE3's fork test and SE5's forms (modules master plan SE3, SE5, DK2; ruling 12 of 2026-12-02).

- The oracle fact file (scripts/pc/se3_oracle_facts.py): a sentence of DK1's store that holds the question's subject (a question span
  DK1's title keys match) and a gold alias, the two runs apart, the subject's own article first, BM25 on the question with both as
  filters; nothing found stays not found (no alias-only fallback); tune side only; written outside the repository; every entry read again when the store has more finished
  files, frozen once read on the finished store. It imports nothing of search_steer (the oracle is not the code under test).
- SE5's three forms (search_steer.extract): the fact line, the article's paragraph around the atom (from the dump), the sentences that
  name the subject ranked by BM25 on the question; each one line, each through the voice filter.
- `search` in TL1's dispatcher (arm (b)): one string `query`, answered by a retriever handed in the row's data, the reply plain, the
  atom's provenance on the answer only.
- fork_probe's kind `search`: the arms none / step / fact / call-bias / call-force from a bank entry, the act applied once at the cut
  through the live driver (Rollout.take_stream_action), every arm through the channel; arm (b)'s prompt carries the tool line.

CPU only; the stand-in tokenizer of test_igc_tir4b and invented articles (tools/dk1/fixture.py). With MIP_TOK (the 4B's tokenizer
folder): fork_probe's search kind end to end against the fake llama-server (scripts/pc/fake_llama_server.py, --did)."""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

from tools.igc import fork_probe, search_steer as SS, tir4b, tool_dispatch as td
from tools.igc.mip_planner import Planner
from tools.test_igc_tir4b import IDS, SPECIAL, TOK
from tools.test_mip_channel import PIECES, PROMPT
from tools.test_tools_dispatch import call, grammar

ROOT = Path(__file__).resolve().parents[1]
try:
    import blingfire  # noqa: F401
    import pyarrow  # noqa: F401
    import tantivy  # noqa: F401
    HAVE_DK1 = True
except ImportError:
    HAVE_DK1 = False

QUESTION = "What is Tara Quill's occupation?"
FACT = 'Tara Quill is a politician by occupation, born in Pellmouth in 1961.'


def bank_row(**kw):
    prefix = TOK.encode('I need her job.\n')
    row = dict(id='popqa-1', sample=1, set='popqa', side='tune', suite='kqa', question=QUESTION, answer=['politician'], label='stuck',
               prompt_ids=list(PROMPT), prefix_ids=prefix, prefix_spans=[], cut=len(prefix), name_token=len(prefix) + 3,
               feature='out64', value=0.4, threshold=0.0575, name_gold=False, fork_kind='search')
    row.update(kw)
    return row


class Fixed(SS.Retriever):
    name = 'fixed'

    def __init__(self, atoms):
        self.atoms, self.asked = list(atoms), []

    def retrieve(self, row_id, question):
        self.asked.append((row_id, question))
        return list(self.atoms)


def atom(text=FACT, i='21-0'):
    return SS.Atom(i, text, 'https://en.wikipedia.org/wiki?curid=21', [0, len(text)], 3.5)


class FixtureStore:
    """DK1's store built from the invented articles once for the classes that need it."""
    tmp = store = None

    @classmethod
    def get(cls):
        if cls.store is None:
            from tools.dk1 import fixture
            from tools.test_dk1_store import build_in_child
            cls.tmp = Path(tempfile.mkdtemp(prefix='se3-fixture-'))
            fixture.write_dump(cls.tmp / 'dump')
            r = build_in_child(cls.tmp / 'dump', cls.tmp / 'store')
            assert r.returncode == 0, r.stderr
            cls.store = cls.tmp / 'store'
        return cls.tmp / 'dump', cls.store


# ---- the oracle fact file -----------------------------------------------------------------------------------------------------------

@unittest.skipUnless(HAVE_DK1, 'pyarrow, tantivy or blingfire not installed')
class Oracle(unittest.TestCase):
    def setUp(self):
        from scripts.pc import se3_oracle_facts as O
        self.O = O
        _, self.store = FixtureStore.get()
        self.d = Path(tempfile.mkdtemp(prefix='se3-oracle-'))
        self.bank = self.d / 'bank.jsonl'
        rows = [bank_row(), bank_row(sample=0),
                bank_row(id='popqa-2', question='In what city was Tara Quill born?', answer=['Pellmouth', 'Pell']),
                bank_row(id='popqa-9', question='Who designed the Zorvik bridge?', answer=['Nobody Known'])]
        self.bank.write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
        self.out = self.d / 'facts.jsonl'

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def facts(self):
        return {x['id']: x for x in map(json.loads, self.out.read_text(encoding='utf-8').splitlines())}

    def test_a_sentence_holding_a_gold_alias_per_question(self):
        res = self.O.build(self.bank, self.store, self.out, self.d / 'counts.json')
        f = self.facts()
        self.assertEqual(f['popqa-1']['fact'], FACT)
        self.assertEqual(f['popqa-2']['fact'], FACT)
        self.assertTrue(f['popqa-1']['subject_only'])
        self.assertTrue(f['popqa-1']['own_article'])
        self.assertIsNone(f['popqa-9']['fact'])
        self.assertEqual((res['questions'], res['found'], res['missed_ids']), (3, 2, ['popqa-9']))
        counts = (self.d / 'counts.json').read_text(encoding='utf-8')
        self.assertNotIn('Tara', counts)   # ids and counts only
        self.assertNotIn('politician', counts)

    def test_the_alias_must_be_a_whole_token_run(self):
        self.assertTrue(self.O.holds('Born in Pellmouth, 1961.', 'pellmouth'))
        self.assertFalse(self.O.holds('Born in Pellmouthshire.', 'Pellmouth'))
        self.assertFalse(self.O.holds('Pellmouth', ''))

    def test_read_again_on_more_files_frozen_on_the_finished_store(self):
        self.O.build(self.bank, self.store, self.out)
        f = self.facts()
        n = f['popqa-1']['files_done']
        f['popqa-1']['fact'] = 'A sentence read on fewer files.'
        f['popqa-9']['files_done'] = n - 1
        self.out.write_text(''.join(json.dumps(x) + '\n' for x in f.values()), encoding='utf-8')
        # read on as many files as there are: kept (popqa-1); read on fewer: read again (popqa-9)
        res = self.O.build(self.bank, self.store, self.out)
        self.assertEqual((res['tried_this_run'], self.facts()['popqa-1']['fact']), (1, 'A sentence read on fewer files.'))
        f = self.facts()
        f['popqa-1']['files_done'] = n - 1   # a found sentence read on fewer files is read again too
        self.out.write_text(''.join(json.dumps(x) + '\n' for x in f.values()), encoding='utf-8')
        res = self.O.build(self.bank, self.store, self.out)
        self.assertEqual((res['tried_this_run'], self.facts()['popqa-1']['fact']), (1, FACT))
        self.assertEqual(res['frozen'], (Path(self.store) / 'build.json').exists())

    def test_tune_side_only_and_outside_the_repository(self):
        with self.assertRaises(SystemExit):
            self.O.build(self.bank, self.store, ROOT / 'results' / 'never.jsonl')
        self.bank.write_text(json.dumps(bank_row(side='check')) + '\n', encoding='utf-8')
        with self.assertRaises(SystemExit):
            self.O.build(self.bank, self.store, self.out)

    def test_the_check_side_reads_a_check_bank_alone(self):
        rows = [bank_row(side='check'), bank_row(id='popqa-9', side='check', question='Who designed the Zorvik bridge?',
                                                 answer=['Nobody Known'])]
        self.bank.write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
        res = self.O.build(self.bank, self.store, self.out, side='check')
        self.assertEqual((res['questions'], res['found'], res['missed_ids']), (2, 1, ['popqa-9']))
        self.assertIn('check side only', res['label'])
        self.bank.write_text(''.join(json.dumps(r) + '\n' for r in rows + [bank_row(id='popqa-2')]), encoding='utf-8')
        with self.assertRaises(SystemExit):   # a tune row in a check bank stops the build
            self.O.build(self.bank, self.store, self.out, side='check')

    def test_an_entry_of_another_rule_is_read_again_on_the_finished_store(self):
        self.O.build(self.bank, self.store, self.out)
        f = self.facts()
        f['popqa-1']['fact'] = 'A sentence of the alias-only rule.'
        del f['popqa-1']['rule']   # the alias-only file of 2026-12-02 has no rule field
        f['popqa-2']['rule'] = 'alias-only'
        self.out.write_text(''.join(json.dumps(x) + '\n' for x in f.values()), encoding='utf-8')
        res = self.O.build(self.bank, self.store, self.out)
        self.assertEqual((res['tried_this_run'], self.facts()['popqa-1']['fact']), (2, FACT))
        self.assertEqual({x['rule'] for x in self.facts().values()}, {self.O.RULE})

    def test_the_oracle_imports_nothing_of_the_mechanism(self):
        src = (ROOT / 'scripts' / 'pc' / 'se3_oracle_facts.py').read_text(encoding='utf-8')
        self.assertNotIn('search_steer', src.replace('tools/igc/search_steer.py', '').replace('search_steer.DK1_FETCH', ''))


@unittest.skipUnless(HAVE_DK1, 'pyarrow, tantivy or blingfire not installed')
class OracleSubject(unittest.TestCase):
    """The oracle's sentence holds the question's subject and a gold alias (2026-12-02, after a sample read found 6 of 10 alias-only
    sentences): invented articles of this test's own store, so tools/dk1/fixture.py (DK1's tests) is not touched."""
    ARTICLES = [('70', 'Gull Tide', 'Gull Tide is a painting by Brindle Moss. It hangs in Corvane.'),
                ('71', 'Brindle Moss', 'Brindle Moss is a painter born in Corvane. '
                                       'Brindle Moss painted many harbours, among them Gull Tide. He died in 1950.'),
                ('72', 'Orrin Gate', 'Orrin Gate is a stone arch.'),
                ('73', 'Corvane', 'Corvane is a harbour city.'),
                ('74', 'Brindle Moss Prize', 'The Brindle Moss Prize is given in Corvane.')]
    tmp = store = None

    @classmethod
    def setUpClass(cls):
        import pyarrow as pa
        import pyarrow.parquet as pq
        from tools.test_dk1_store import build_in_child
        cls.tmp = Path(tempfile.mkdtemp(prefix='se3-oracle-subject-'))
        (cls.tmp / 'dump').mkdir()
        a = cls.ARTICLES
        pq.write_table(pa.table(dict(id=[x[0] for x in a], url=[f'https://en.wikipedia.org/wiki?curid={x[0]}' for x in a],
                                     title=[x[1] for x in a], text=[x[2] for x in a])), cls.tmp / 'dump' / 'train-00000-of-00001.parquet')
        r = build_in_child(cls.tmp / 'dump', cls.tmp / 'store')
        assert r.returncode == 0, r.stderr
        cls.store = cls.tmp / 'store'

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        from scripts.pc import se3_oracle_facts as O
        from tools.dk1.store import Store
        self.O, self.S = O, Store(self.store)

    def find(self, question, answer):
        return self.O.find(self.S, question, answer)

    def test_the_subjects_own_article_first(self):
        # both sentences hold the subject and the alias; the other article's scores higher on the question (`painted`)
        got = self.find('Who painted Gull Tide?', ['Brindle Moss'])
        self.assertEqual((got['text'], got['own_article']), ('Gull Tide is a painting by Brindle Moss.', True))

    def test_another_article_when_the_sentence_names_the_subject(self):
        got = self.find('Which painter was born in Corvane?', ['Brindle Moss'])
        self.assertEqual((got['text'], got['own_article']), ('Brindle Moss is a painter born in Corvane.', False))

    def test_an_alias_without_the_subject_is_not_found(self):
        # the alias-only rule took "Brindle Moss painted many harbours, ..." (it holds the alias and `painted`)
        self.assertIsNone(self.find('Who painted the Orrin Gate?', ['Brindle Moss']))

    def test_a_sentence_naming_the_subject_by_a_pronoun_is_not_found(self):
        self.assertIsNone(self.find('In what year did Brindle Moss die?', ['1950']))

    def test_the_alias_inside_the_subjects_name_does_not_count(self):
        self.assertIsNone(self.find('Who is the Brindle Moss Prize named after?', ['Brindle Moss']))

    def test_a_question_whose_spans_key_no_title_is_not_found(self):
        self.assertIsNone(self.find('Who painted the ships of zzqx?', ['Brindle Moss']))

    def test_runs_apart(self):
        self.assertTrue(self.O.runs_apart('The Brindle Moss Prize honours Brindle Moss.', 'Brindle Moss Prize', 'Brindle Moss'))
        self.assertFalse(self.O.runs_apart('The Brindle Moss Prize is given.', 'Brindle Moss Prize', 'Brindle Moss'))
        self.assertFalse(self.O.runs_apart('Brindle Mossy painted.', 'Brindle Moss', 'painted'))


@unittest.skipUnless(HAVE_DK1, 'pyarrow, tantivy or blingfire not installed')
class StoreWhileBuilding(unittest.TestCase):
    def test_a_file_in_progress_is_not_read(self):
        from tools.dk1.store import Store
        _, store = FixtureStore.get()
        tmp = Path(tempfile.mkdtemp(prefix='se3-live-'))
        shutil.copytree(store, tmp / 'store')
        (tmp / 'store' / 'atoms' / 'train-00009-of-00010.parquet.tmp').write_bytes(b'not parquet yet')
        st = Store(tmp / 'store')
        self.assertTrue(all(f.endswith('.parquet') for f in st.files_done))
        self.assertTrue(st.texts([h[0] for h in st.bm25(QUESTION, 2)]))   # reads, the .tmp left alone
        self.assertEqual(st.bm25(QUESTION, 5, require='Nobody Known'), [])
        st = None
        shutil.rmtree(tmp, ignore_errors=True)


# ---- SE5's three forms --------------------------------------------------------------------------------------------------------------

@unittest.skipUnless(HAVE_DK1, 'pyarrow, tantivy or blingfire not installed')
class Forms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        dump, store = FixtureStore.get()
        cls.dk = {f: SS.DK1Retriever(store, form=f, dump=dump) for f in SS.FORMS}

    def test_three_forms_one_line_each(self):
        q = 'Who founded Ostrava Glassworks?'
        got = {f: r.extract(r.retrieve('x', q), q) for f, r in self.dk.items()}
        top = got['fact_line'][0]
        self.assertEqual(got['fact_line'][1], 'Ostrava Glassworks is a glass maker founded in 1921 by Dr. Jan Novak.')
        # the paragraph around the atom: the article's line (a line of the dump's text is a paragraph)
        self.assertEqual(got['passage'][1], 'Ostrava Glassworks is a glass maker founded in 1921 by Dr. Jan Novak. '
                                            'It employs 3.5 thousand people.')
        # the article's sentences that name its subject, ranked by BM25 on the question, in the article's order
        self.assertEqual(got['subject_relation'][1], 'Ostrava Glassworks is a glass maker founded in 1921 by Dr. Jan Novak. '
                                                     'Ostrava Glassworks reopened it in 2004.')
        for f, (a, line) in got.items():
            self.assertEqual(a, top)
            self.assertNotIn('\n', line)

    def test_an_atom_that_is_not_dk1s_has_no_paragraph(self):
        r = self.dk['passage']
        self.assertEqual(r.extract([SS.Atom('oracle:popqa-1', FACT, None, None)], QUESTION), (None, None))

    def test_the_oracle_reads_its_context_by_the_atom_id(self):
        dump, store = FixtureStore.get()
        d = Path(tempfile.mkdtemp(prefix='se3-oracle-form-'))
        (d / 'facts.jsonl').write_text(json.dumps(dict(id='popqa-1', fact=FACT, atom_id='21-0', char_span=[0, len(FACT)])) + '\n',
                                       encoding='utf-8')
        r = SS.make_retriever('oracle', store=store, oracle=d / 'facts.jsonl', form='passage', dump=dump)
        a, line = r.extract(r.retrieve('popqa-1', QUESTION), QUESTION)
        self.assertEqual(line, FACT)   # Tara Quill's first paragraph is that one sentence

    def test_the_detector_steers_the_form_and_declines_a_form_that_breaks_voice(self):
        from tools.test_search_steer import at, push, stream
        r = self.dk['passage']
        det = SS.SearchSteer('Who founded Ostrava Glassworks?', 'x', r)
        text = 'The founder is **Jan Novak**.\n'
        f, = push(stream(det), text, {at(text, 'Jan')})
        self.assertEqual(f.detail['steer'][0].strip(), 'Ostrava Glassworks is a glass maker founded in 1921 by Dr. Jan Novak. '
                                                       'It employs 3.5 thousand people.')
        self.assertEqual(f.detail['info']['form'], 'passage')
        bad = Fixed([atom()])
        bad.extract = lambda atoms, q: (atoms[0], FACT + ' You should check this.')
        det = SS.SearchSteer(QUESTION, 'x', bad)
        self.assertEqual(push(stream(det), text, {at(text, 'Jan')}), [])
        self.assertTrue(any(k.startswith('declined: the rule of voice') for k in det.reader_counts))

    def test_flags(self):
        def args(**kw):
            base = dict(channel=True, stream_detect=True, stream_act=False, search_steer='dk1', search_store='s', search_oracle=None)
            base.update(kw)
            return type('A', (), base)()
        tir4b.stream_flags(args())
        tir4b.stream_flags(args(search_form='passage', search_dump='d'))
        tir4b.stream_flags(args(search_steer='none', search_store=None, search_form='passage'))   # the step back alone extracts nothing
        for kw in (dict(search_form='passage'), dict(search_steer='oracle', search_oracle='f', search_store=None,
                                                     search_form='subject_relation')):
            with self.subTest(kw), self.assertRaises(SystemExit):
                tir4b.stream_flags(args(**kw))


# ---- arm (b): `search` in TL1's dispatcher ----------------------------------------------------------------------------------------

class SearchTool(unittest.TestCase):
    def test_schema_and_retriever_are_checked(self):
        self.assertIsNone(td.check_tools([td.SEARCH_TOOL], dict(retriever=Fixed([]))))
        self.assertEqual(td.check_tools([td.SEARCH_TOOL], {}), 'search with no retriever')
        two = json.loads(json.dumps(td.SEARCH_TOOL))
        two['function']['parameters']['required'] = ['query', 'k']
        self.assertIn('one required string argument', td.check_tools([two], dict(retriever=Fixed([]))))

    def test_the_description_says_what_and_how_never_when(self):
        from tools.igc.voice_rule import breaks
        desc = td.SEARCH_TOOL['function']['description']
        self.assertEqual(breaks(desc), [])
        for word in ('when', 'should', 'if ', 'unsure', 'fact', 'question'):
            self.assertNotIn(word, desc.lower())

    def test_the_query_the_model_wrote_is_answered_plain_with_its_source_in_the_record(self):
        r = Fixed([atom()])
        d = td.Dispatcher([td.SEARCH_TOOL], dict(retriever=r, row_id='popqa-1'), grammar())
        got = d.answer(call('search', query='Tara Quill job'))
        self.assertEqual((got['kind'], got['reply']), ('ok', FACT))
        self.assertEqual(r.asked, [('popqa-1', 'Tara Quill job')])
        self.assertEqual(got['source']['atom_id'], '21-0')
        self.assertEqual(d.answer(call('search', q='x'))['kind'], 'malformed')
        empty = td.Dispatcher([td.SEARCH_TOOL], dict(retriever=Fixed([]), row_id='popqa-1'), grammar())
        self.assertEqual(empty.answer(call('search', query='x'))['kind'], 'tool error')

    def test_tir4b_records_the_source_on_the_call(self):
        row = dict(id='popqa-1', suite='kqa', question=QUESTION, answer=['politician'])
        r = tir4b.Rollout(row, 0, PROMPT, tir4b.Arm(channel=True), IDS, TOK, seed=1)
        r.tools = td.Dispatcher([td.SEARCH_TOOL], dict(retriever=Fixed([atom()]), row_id='popqa-1'), grammar())
        r.take(TOK.encode('Let me look.\n' + call('search', query='Tara Quill')))
        ev, = [e for e in r.events if 'call_kind' in e]   # TL1 puts the answer's fields on the reply's event
        self.assertEqual((ev['tool'], ev['call_kind'], ev['source']['atom_id']), ('search', 'ok', '21-0'))
        self.assertIn(f'<tool_response>\n{FACT}\n</tool_response>', r.text())


# ---- fork_probe's kind `search` ---------------------------------------------------------------------------------------------------

class Fork(unittest.TestCase):
    def build(self, arm, row=None, retriever=None, **kw):
        row = row or bank_row()
        retriever = retriever or Fixed([atom()])
        a, line, why = fork_probe.search_fact(row, retriever)
        self.assertIsNone(why)
        with mock.patch.object(td, 'grammar_for', lambda tok: grammar()):
            return fork_probe.build_search_rollout(row, 2, 99, arm, IDS, TOK, retriever=retriever, fact=(a, line), **kw), row

    def test_none_continues_the_prefix_with_nothing_done(self):
        r, row = self.build('none')
        self.assertEqual((r.out, r.events, r.steer_queue, r.reseed, r.prompt), (row['prefix_ids'], [], [], 0, row['prompt_ids']))
        self.assertTrue(r.arm.channel)
        self.assertEqual(r.request()[0] > 0, True)

    def test_step_is_the_live_step_back_alone(self):
        r, row = self.build('step')
        self.assertEqual((r.out, r.steer_queue, r.reseed), (row['prefix_ids'], [], fork_probe.STEP_RESEED))
        ev, = [e for e in r.events if e['kind'] == 'search step back']
        self.assertEqual((ev['search_steer'], ev['at'], ev['cut_tokens']), ('none', len(row['prefix_ids']), 0))

    def test_fact_queues_the_line_as_search_steer_does(self):
        r, row = self.build('fact')
        self.assertEqual(r.steer_queue[0][:2], (FACT + '\n', 'retrieved'))
        self.assertEqual(r.reseed, 0)
        plan = Planner(r, PIECES).pending()
        self.assertEqual((plan.text, plan.kind, plan.mode), (FACT + '\n', 'retrieved', 'force'))
        ev, = [e for e in r.events if e['kind'] == 'retrieved']
        self.assertEqual((ev['atom_id'], ev['char_span'], ev['at']), ('21-0', [0, len(FACT)], len(row['prefix_ids'])))
        self.assertEqual(r.arm.search_steer, 'fixed')

    def test_a_prefix_that_does_not_end_a_line_gets_one_before_the_fact(self):
        r, _ = self.build('fact', row=bank_row(prefix_ids=TOK.encode('I need her job.')))
        self.assertEqual(r.steer_queue[0][0], '\n' + FACT + '\n')

    def test_call_arms_open_the_call_raised_or_forced_and_offer_the_tool(self):
        for arm, mode in (('call-bias', 'raise'), ('call-force', 'force')):
            with self.subTest(arm):
                r, row = self.build(arm, prompt=[1, 2, 3])
                self.assertEqual(r.prompt, [1, 2, 3])
                self.assertEqual(r.steer_queue, [('<tool_call>', 'call open', mode, str(SPECIAL['<tool_call>']))])
                plan = Planner(r, PIECES).pending()
                self.assertEqual((plan.mode, plan.dag.allowed(0)), (mode, [SPECIAL['<tool_call>']]))
                ev, = [e for e in r.events if e['kind'] == 'call open']
                self.assertEqual(ev['mode'], mode)
                self.assertIsNotNone(r.tools)
                self.assertIn(SPECIAL['</tool_call>'], r.request()[1])
                # the mark the channel applied: raised or forced, from the shim's `did`
                evs = [dict(e) for e in r.events] + [dict(kind='steered value', what='call open', value='10', done=True, kinds=['force'])]
                tir4b.mark_applied(evs)
                got, = [e for e in evs if e['kind'] == 'call open']
                self.assertEqual((got['applied'], got['steer']), (True, 'inserted and forced'))

    def test_which_forks_run_is_decided_once(self):
        row = bank_row()
        self.assertEqual(fork_probe.search_fact(row, Fixed([]))[2], 'nothing retrieved')
        self.assertTrue(fork_probe.search_fact(row, Fixed([atom('You should read: ' + FACT)]))[2].startswith('the rule of voice'))
        self.assertEqual(fork_probe.search_fact(row, Fixed([atom()]), spell=lambda t: False)[2], 'the channel cannot spell the line')

    def test_check_side_and_other_kinds_refused(self):
        with self.assertRaises(ValueError):
            self.build('none', row=bank_row(side='check'))
        with self.assertRaises(ValueError):
            fork_probe.build_rollout(bank_row(), 0, 1, 'none', 'search', IDS, TOK)
        self.assertTrue(fork_probe.build_arm(None, 'search', 'none').channel)

    def test_a_bank_on_the_anti_loop_arm_carries_its_flags_into_every_arm(self):
        """The bank on SE2's arm (2026-12-03): a fork's `arm_kw` (the stored arm's flags) holds in every arm, so the reference
        continues under MIP-Antiloop as SE2 ran; the fact arm still adds only its retriever."""
        kw = dict(loop_close=True, answer_close=True, answer_rewind=2, early_cycle=True, guard_progress=True, shape_cap=1024,
                  cover_cap=32768)
        for arm in ('none', 'step', 'fact'):
            with self.subTest(arm):
                r, _ = self.build(arm, row=bank_row(arm_kw=kw))
                self.assertEqual({k: getattr(r.arm, k) for k in kw}, kw)
                self.assertTrue(r.arm.channel)
                self.assertEqual(r.arm.search_steer, 'fixed' if arm == 'fact' else None)

    def test_the_bank_builder_clips_spans_reads_the_stored_flags_and_the_oracle_tiers(self):
        from scripts.pc import se3_fork_bank as B
        self.assertEqual(B.clip_spans([[3, 6, 'loop close'], [9, 12, 'answer close']], 5), [[3, 5, 'loop close']])
        self.assertEqual(B.clip_spans([[9, 12, 'answer close']], 9), [])
        d = Path(tempfile.mkdtemp(prefix='se3-bank-'))
        try:
            base = dict(loop_close=False, answer_rewind=0, early_cycle=False, out='x', search_steer=None)
            for run, extra in (('fp-search-f{i:02d}/control', {}), ('arm-{i:02d}/al', dict(loop_close=True, answer_rewind=2))):
                for i in (0, 1):
                    p = d / 'bed4' / run.format(i=i)
                    p.mkdir(parents=True)
                    (p / 'arm.json').write_text(json.dumps(dict(base, **extra, out=str(p))), encoding='utf-8')
            self.assertIsNone(B.arm_kw(d, B.F_RUN, (0, 1)))
            self.assertEqual(B.arm_kw(d, 'arm-{i:02d}/al', (0, 1)), dict(answer_rewind=2, loop_close=True))
            (d / 'bed4/arm-01/al/arm.json').write_text(json.dumps(dict(base, loop_close=True)), encoding='utf-8')
            with self.assertRaises(SystemExit):
                B.arm_kw(d, 'arm-{i:02d}/al', (0, 1))
            (d / 'o.jsonl').write_text(''.join(json.dumps(x) + '\n' for x in (
                dict(id='a', fact='s', own_article=True), dict(id='b', fact='s', own_article=False), dict(id='c', fact=None))),
                encoding='utf-8')
            self.assertEqual(B.oracle_tiers(d / 'o.jsonl'), {'a': 'own article', 'b': 'other article', 'c': 'missed'})
            self.assertEqual(B.oracle_tiers(d / 'none.jsonl'), {})
            tune, check = B.default_paths(d, 'tune', 'out64'), B.default_paths(d, 'check', 'out64')
            self.assertEqual([p.name for p in tune], ['se3-fork-bank-out64.jsonl', 'se3-oracle-facts.jsonl', 'se3-fork-bank.json'])
            self.assertEqual([p.name for p in check],
                             ['se3-fork-bank-check-out64.jsonl', 'se3-oracle-facts-check.jsonl', 'se3-fork-bank-check.json'])
            fresh = B.default_paths(d, 'fresh', 'out64')   # the fresh set's own files, its counts beside the fresh draw's record
            self.assertEqual([p.name for p in fresh],
                             ['se3-fork-bank-fresh-out64.jsonl', 'se3-oracle-facts-fresh.jsonl', 'se3-fork-bank-fresh.json'])
            self.assertEqual(fresh[2].parent.name, 'modules-1205')
            self.assertIn(B.FRESH_RUN, B.OWN_RUNS)   # takes the final side's path: own prompts, no arm_kw, card from setup
            self.assertIn(B.FINAL_RUN, B.OWN_RUNS)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_cli(self):
        for argv in (['--kind', 'search', '--arm', 'treat'], ['--kind', 'wrong_path', '--arm', 'step'],
                     ['--kind', 'search', '--arm', 'none'], ['--kind', 'search', '--arm', 'fact', '--search-steer', 'oracle'],
                     ['--kind', 'search', '--arm', 'fact', '--search-steer', 'oracle', '--search-oracle', 'f', '--search-form', 'passage']):
            with self.subTest(argv), self.assertRaises(SystemExit):
                fork_probe.main(['--model', 'm', '--server', 's', '--forks', 'f', '--out', 'o'] + argv)


# ---- end to end with the 4B's tokenizer against the fake llama-server ------------------------------------------------------------

TOK_DIR = os.environ.get('MIP_TOK', '')
HAVE_TOK = bool(TOK_DIR) and (Path(TOK_DIR) / 'tokenizer.json').exists()


from tools.igc.free_port import free_port as _free_port   # below the ephemeral range, checked by a bind (LANTA job 6811778)


@unittest.skipUnless(HAVE_TOK, 'MIP_TOK names no tokenizer folder')
class EndToEnd(unittest.TestCase):
    """fork_probe --kind search, every arm, through the channel against the fake llama-server (replayed text; --did reports raise or
    force per steered step)."""
    def test_arms(self):
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(TOK_DIR)
        d = Path(tempfile.mkdtemp(prefix='se3-fork-e2e-'))
        row = dict(id='popqa-1', suite='kqa', question=QUESTION, answer=['politician'])
        prompt = fork_probe.search_prompt(tok, row)
        tool_prompt = fork_probe.search_prompt(tok, row, [td.SEARCH_TOOL])
        self.assertNotEqual(prompt, tool_prompt)
        self.assertEqual(tool_prompt[-len(prompt):], prompt)   # the tool line is a system turn before control's own prompt
        prefix = tok.encode('I need her job.\n', add_special_tokens=False)
        bank = dict(bank_row(), prompt_ids=prompt, prefix_ids=prefix, cut=len(prefix))
        (d / 'bank.jsonl').write_text(json.dumps(bank) + '\n', encoding='utf-8')
        (d / 'facts.jsonl').write_text(json.dumps(dict(id='popqa-1', fact=FACT, atom_id='21-0', source_url='https://example.invalid/21',
                                                       char_span=[0, len(FACT)])) + '\n', encoding='utf-8')
        im_end = [tok.convert_tokens_to_ids('<|im_end|>')]
        go_on = tok.encode('She is a mayor.\n</think>\n\nShe is a politician.', add_special_tokens=False) + im_end
        calls = tok.encode('<tool_call>\n<function=search>\n<parameter=query>\nTara Quill occupation\n</parameter>\n</function>\n'
                           '</tool_call>\nSo a politician.\n</think>\n\npolitician', add_special_tokens=False) + im_end
        stored = [dict(id='popqa-1', sample=0, prompt_ids=prompt + prefix, out_ids=go_on),
                  dict(id='popqa-1', sample=0, prompt_ids=tool_prompt + prefix, out_ids=calls)]
        (d / 'ids.jsonl').write_text(''.join(json.dumps(x) + '\n' for x in stored), encoding='utf-8')
        env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', PYTHONPATH=str(ROOT))
        got = {}
        for arm in fork_probe.SEARCH_ARMS:
            port, cport = _free_port(), _free_port()
            srv = subprocess.Popen([sys.executable, str(ROOT / 'scripts' / 'pc' / 'fake_llama_server.py'), '--tok', TOK_DIR,
                                    '--ids', str(d / 'ids.jsonl'), '--port', str(port), '--channel', f'127.0.0.1:{cport}',
                                    '--wait-ms', '1000', '--did'], cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.STDOUT)
            try:
                for _ in range(120):
                    try:
                        urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=2).read()
                        break
                    except OSError:
                        time.sleep(0.5)
                res = subprocess.run([sys.executable, '-m', 'tools.igc.fork_probe', '--model', TOK_DIR, '--server',
                                      f'http://127.0.0.1:{port}', '--forks', str(d / 'bank.jsonl'), '--out', str(d / arm),
                                      '--kind', 'search', '--arm', arm, '--samples', '1', '--search-steer', 'oracle',
                                      '--search-oracle', str(d / 'facts.jsonl'), '--channel-port', str(cport)],
                                     cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=600)
            finally:
                srv.terminate()
                srv.wait(30)
            self.assertEqual(res.returncode, 0, res.stderr[-3000:])
            rec, = json.loads((d / arm / 'records.json').read_text(encoding='utf-8'))
            ids_, = [json.loads(x) for x in (d / arm / 'ids.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
            got[arm] = (rec, ids_, json.loads((d / arm / 'arm.json').read_text(encoding='utf-8')))
        for arm in ('none', 'step', 'fact'):   # arm (a) and (c) add no tool line: the bank's prompt, token for token
            self.assertEqual(got[arm][1]['prompt_ids'], prompt)
            self.assertEqual(got[arm][0]['sample'], 1)   # keyed by the bank's sample (F's sample 1), so two forks of a row stay apart
        for arm in ('call-bias', 'call-force'):
            self.assertEqual(got[arm][1]['prompt_ids'], tool_prompt)
            self.assertIn('search', got[arm][2]['prompt'])
        ev, = [e for e in got['fact'][0]['events'] if e['kind'] == 'retrieved']
        self.assertEqual((ev['atom_id'], ev['applied'], ev['steer']), ('21-0', True, 'inserted and forced'))
        self.assertIn('I need her job.\n' + FACT + '\n', got['fact'][0]['text'])
        self.assertEqual(got['fact'][0]['answer_class'], 'guided_by_software')
        self.assertEqual(got['fact'][0]['answer_sub'], 'retrieved')
        self.assertFalse([e for e in got['none'][0]['events'] if e['kind'] in ('retrieved', 'search step back', 'call open')])
        self.assertTrue([e for e in got['step'][0]['events'] if e['kind'] == 'search step back'])
        self.assertIn('draw', got['step'][2]['note'])
        for arm in ('call-bias', 'call-force'):
            rec = got[arm][0]
            op, = [e for e in rec['events'] if e['kind'] == 'call open']
            self.assertEqual((op['applied'], op['steer']), (True, 'raised'))   # the replayed answer opens the call itself
            tc, = [e for e in rec['events'] if 'call_kind' in e]
            self.assertEqual((tc['tool'], tc['call_kind'], tc['source']['atom_id']), ('search', 'ok', '21-0'))
            self.assertEqual(rec['tool_calls']['log'][0]['arguments'], {'query': 'Tara Quill occupation'})
        shutil.rmtree(d, ignore_errors=True)


def _fork_through_fake(d, arm, env, extra=()):
    """fork_probe --kind search, one arm, against a fake llama-server replaying d/ids.jsonl: (exit, stderr, the one record, arm.json)."""
    port, cport = _free_port(), _free_port()
    srv = subprocess.Popen([sys.executable, str(ROOT / 'scripts' / 'pc' / 'fake_llama_server.py'), '--tok', TOK_DIR,
                            '--ids', str(d / 'ids.jsonl'), '--port', str(port), '--channel', f'127.0.0.1:{cport}',
                            '--wait-ms', '1000', '--did'], cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    try:
        for _ in range(120):
            try:
                urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=2).read()
                break
            except OSError:
                time.sleep(0.5)
        res = subprocess.run([sys.executable, '-m', 'tools.igc.fork_probe', '--model', TOK_DIR, '--server', f'http://127.0.0.1:{port}',
                              '--forks', str(d / 'bank.jsonl'), '--out', str(d / arm), '--kind', 'search', '--arm', arm,
                              '--samples', '1', '--search-steer', 'oracle', '--search-oracle', str(d / 'facts.jsonl'),
                              '--channel-port', str(cport), *extra], cwd=str(ROOT), env=env, capture_output=True, text=True,
                             timeout=600)
    finally:
        srv.terminate()
        srv.wait(30)
    if res.returncode != 0:
        return res.returncode, res.stderr, None, None
    rec, = json.loads((d / arm / 'records.json').read_text(encoding='utf-8'))
    return 0, res.stderr, rec, json.loads((d / arm / 'arm.json').read_text(encoding='utf-8'))


@unittest.skipUnless(HAVE_TOK, 'MIP_TOK names no tokenizer folder')
class EndToEndAntiLoop(unittest.TestCase):
    """The SE3 bank on SE2's arm (results/modules-1201/se3-fork-bank-se2.json, e606266): every fork carries SE2's anti-loop flags
    (`arm_kw`) into every arm. End to end through fork_probe and the fake llama-server, on a stored continuation whose thinking
    repeats one line exactly: the flags reach the Arm of the subprocess (arm.json's `arm_flags`), and --early-cycle's loop close fires
    in the fork's thinking; the same fork with no `arm_kw` (control's bank) runs the same text with no loop act."""
    def test_the_banks_flags_reach_the_arm_and_a_loop_act_fires(self):
        from transformers import AutoTokenizer
        kw = json.loads((ROOT / 'results' / 'modules-1201' / 'se3-fork-bank-se2.json').read_text(encoding='utf-8'))['arm_kw']
        self.assertTrue(kw['early_cycle'] and kw['loop_close'])   # the bank's own record: the test reads it, not a copy
        tok = AutoTokenizer.from_pretrained(TOK_DIR)
        row = dict(id='popqa-1', suite='kqa', question=QUESTION, answer=['politician'])
        prompt = fork_probe.search_prompt(tok, row)
        prefix = tok.encode('I need her job.\n', add_special_tokens=False)
        line = tok.encode('Maybe she is a mayor of a small harbour town, or maybe she is not.\n', add_special_tokens=False)
        # rounds enough for tir4b.early_cycle at this period (EARLY_ROUNDS, and EARLY_SPAN tokens), and as many again after it holds
        need = max(tir4b.EARLY_ROUNDS, -(-tir4b.EARLY_SPAN // len(line)))
        im_end = [tok.convert_tokens_to_ids('<|im_end|>')]
        loop = line * (2 * need) + tok.encode('</think>\n\nShe is a politician.', add_special_tokens=False) + im_end
        env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', PYTHONPATH=str(ROOT))
        got = {}
        for name, arm_kw in (('se2', kw), ('control', None)):
            d = Path(tempfile.mkdtemp(prefix=f'se3-fork-al-{name}-'))
            bank = dict(bank_row(), prompt_ids=prompt, prefix_ids=prefix, cut=len(prefix), **({'arm_kw': arm_kw} if arm_kw else {}))
            (d / 'bank.jsonl').write_text(json.dumps(bank) + '\n', encoding='utf-8')
            (d / 'facts.jsonl').write_text(json.dumps(dict(id='popqa-1', fact=FACT, atom_id='21-0', source_url='https://example.invalid/21',
                                                           char_span=[0, len(FACT)])) + '\n', encoding='utf-8')
            (d / 'ids.jsonl').write_text(json.dumps(dict(id='popqa-1', sample=0, prompt_ids=prompt + prefix, out_ids=loop)) + '\n',
                                         encoding='utf-8')
            for arm in ('none', 'fact'):
                code, err, rec, armj = _fork_through_fake(d, arm, env)
                self.assertEqual(code, 0, err[-3000:])
                got[name, arm] = (rec, armj)
            shutil.rmtree(d, ignore_errors=True)
        for arm in ('none', 'fact'):
            with self.subTest(arm):
                rec, armj = got['se2', arm]
                self.assertEqual(armj['arm_flags'], [{**{k: v for k, v in kw.items() if v}, 'channel': True,
                                                      **({'search_steer': 'oracle'} if arm == 'fact' else {})}])
                self.assertGreaterEqual(rec['early_cycles'], 1)
                closes = [e for e in rec['events'] if e['kind'] == 'loop close']
                self.assertTrue(closes, [e['kind'] for e in rec['events']])
                self.assertGreater(closes[0]['at'], rec['fork_prefix_tokens'])   # in the continuation, past the cut
                self.assertNotEqual(rec['finish'], 'stuck')
                c_rec, c_arm = got['control', arm]
                self.assertEqual(c_arm['arm_flags'], [{'channel': True, **({'search_steer': 'oracle'} if arm == 'fact' else {})}])
                self.assertEqual((c_rec['early_cycles'], [e for e in c_rec['events'] if e['kind'] in ('loop close', 'answer close')]),
                                 (0, []))


@unittest.skipUnless(HAVE_TOK and HAVE_DK1, 'MIP_TOK names no tokenizer folder, or pyarrow, tantivy or blingfire not installed')
class EndToEndForms(unittest.TestCase):
    """SE5's forms through fork_probe (the path SE5's development look runs; modules master plan SE5, Next up item 4): the fact arm with
    --search-steer oracle and --search-form passage / subject_relation, end to end against the fake llama-server, the oracle's entry a
    real DK1 atom of the fixture store (its atom_id and char_span), so each form reads the dump or the store. The fixture's Ostrava
    Glassworks question gives three different lines (Forms.test_three_forms_one_line_each), so a form that fell back to the fact line
    fails here. The integration gate runs this class as its step `s5` (preflight.step_search_fork_forms), so a stamp covers the path."""
    QUESTION = 'Who founded Ostrava Glassworks?'
    SENTENCE = 'Ostrava Glassworks is a glass maker founded in 1921 by Dr. Jan Novak.'
    LINES = {'fact_line': SENTENCE,
             'passage': SENTENCE + ' It employs 3.5 thousand people.',
             'subject_relation': SENTENCE + ' Ostrava Glassworks reopened it in 2004.'}

    def test_passage_and_subject_relation_steer_their_own_line(self):
        from transformers import AutoTokenizer
        self.assertEqual(len(set(self.LINES.values())), 3)
        dump, store = FixtureStore.get()
        tok = AutoTokenizer.from_pretrained(TOK_DIR)
        row = dict(id='popqa-3', suite='kqa', question=self.QUESTION, answer=['Jan Novak'])
        prompt = fork_probe.search_prompt(tok, row)
        prefix = tok.encode('The founder is someone.\n', add_special_tokens=False)
        im_end = [tok.convert_tokens_to_ids('<|im_end|>')]
        go_on = tok.encode('So it was Jan Novak.\n</think>\n\nJan Novak.', add_special_tokens=False) + im_end
        env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', PYTHONPATH=str(ROOT))
        for form in ('passage', 'subject_relation'):
            with self.subTest(form):
                d = Path(tempfile.mkdtemp(prefix=f'se5-fork-{form}-'))
                bank = dict(bank_row(id='popqa-3', question=self.QUESTION, answer=['Jan Novak']), prompt_ids=prompt,
                            prefix_ids=prefix, cut=len(prefix))
                (d / 'bank.jsonl').write_text(json.dumps(bank) + '\n', encoding='utf-8')
                (d / 'facts.jsonl').write_text(json.dumps(dict(
                    id='popqa-3', fact=self.SENTENCE, atom_id='12-0', source_url='https://en.wikipedia.org/wiki?curid=12',
                    char_span=[0, len(self.SENTENCE)])) + '\n', encoding='utf-8')
                (d / 'ids.jsonl').write_text(json.dumps(dict(id='popqa-3', sample=0, prompt_ids=prompt + prefix, out_ids=go_on)) + '\n',
                                             encoding='utf-8')
                code, err, rec, armj = _fork_through_fake(d, 'fact', env, extra=(
                    '--search-form', form, '--search-store', str(store), '--search-dump', str(dump)))
                self.assertEqual(code, 0, err[-3000:])
                elig = json.loads((d / 'fact' / 'eligible.json').read_text(encoding='utf-8'))
                self.assertEqual((elig['form'], elig['run'], elig['left_out']), (form, 1, {}))
                ev, = [e for e in rec['events'] if e['kind'] == 'retrieved']
                self.assertEqual((ev['atom_id'], ev['applied'], ev['form']), ('12-0', True, form))
                self.assertIn('The founder is someone.\n' + self.LINES[form] + '\n', rec['text'])
                self.assertEqual((rec['answer_class'], rec['answer_sub']), ('guided_by_software', 'retrieved'))
                shutil.rmtree(d, ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
