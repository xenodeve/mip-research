"""MIP-Search's steered fact, --search-steer (modules master plan, rulings 8 and 12; SE1, SE3, SE5, DK2): written before the code.

At SE1's mark (the first name the thinking proposes, se1_locate's rule, its first token read past SE1's frozen threshold), MIP steps
back to before the name (the start of its line), software forms the query from the question alone, retrieves (DK1's store, an oracle
file, or nothing), extracts SE5's one fact line, declines an atom that breaks the rule of voice, and steers the atom into the
thinking as the model's own line. No close, no write, nothing after `</think>`; one act an answer; nothing without tokprob.

CPU only; the stand-in tokenizer of test_igc_tir4b (one id a character), invented questions and facts (tools/dk1/fixture.py). With
MIP_TOK (the 4B's tokenizer folder): an end-to-end tir4b run against the fake llama-server with synthetic tokprob, and the check that
--search-steer renders the same prompt as control. With MIP_WORK (first pass F's records): the live detector against se1_detect's
offline read on the tune side (counts only are printed)."""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

from tools.igc import answer_class, search_steer as SS, tir4b
from tools.igc.mip_planner import Planner
from tools.igc.stream_detect import Action, Arbiter, PlanState, Stream
from tools.test_igc_tir4b import IDS, SPECIAL, TOK
from tools.test_mip_channel import PIECES, PROMPT

ROOT = Path(__file__).resolve().parents[1]
LINES = (198, 271)
CLOSE = SPECIAL['</think>']
QUESTION = 'Who is the mayor of Lumen Harbor?'
FACT = 'The mayor of Lumen Harbor is Tara Quill.'
OTHER = 'Lumen Harbor is a coastal town in Veloria.'


def tokprob(p=0.95, h=0.3, out=0.001, k=64, tid=1):
    """A synthetic tokprob of one token: the drawn token at p, the rest of the top k sharing 1 - p - out."""
    rest = (1.0 - p - out) / (k - 1)
    return {'tokprob': dict(p=p, h=h, top=[(tid, p)] + [(tid + j + 1, rest) for j in range(k - 1)], w={})}


SURE = tokprob()
UNSURE = tokprob(p=0.05, h=3.5, out=0.5)   # past every frozen threshold: p <= 0.4558, margin <= 0.5404, h >= 2.1992, out64 >= 0.0575


class Fixed(SS.Retriever):
    name = 'fixed'

    def __init__(self, atoms):
        self.atoms, self.asked = list(atoms), []

    def retrieve(self, row_id, question):
        self.asked.append((row_id, question))
        return list(self.atoms)


def atom(text=FACT, i='a1'):
    return SS.Atom(i, text, 'https://en.wikipedia.org/wiki?curid=20', [10, 10 + len(text)], 3.5)


def detector(retriever=None, feature=SS.DEFAULT_FEATURE, question=QUESTION):
    return SS.SearchSteer(question, 'popqa-1', retriever if retriever is not None else Fixed([atom()]), feature=feature)


def stream(det, signals=('tokprob',)):
    st = Stream(LINES, CLOSE, [det], decode=TOK.decode)
    if signals is not None:
        st.set_signals(signals)
    return st


def push(st, text, unsure_at=(), sig=SURE, unsure=UNSURE):
    """Push `text` one character-token at a time; the tokens at the character indices in `unsure_at` (of `text`) carry `unsure`."""
    found = []
    for k, t in enumerate(TOK.encode(text)):
        found += st.push(t, unsure if k in unsure_at else sig)
    return found


def at(text, name, nth=0):
    i = -1
    for _ in range(nth + 1):
        i = text.index(name, i + 1)
    return i


class Detect(unittest.TestCase):
    def test_marks_the_first_name_at_its_line_end_and_steps_back_to_its_line_start(self):
        before = 'I need the town council.\n'
        text = before + 'The mayor might be **Tara Quill**.\n'
        st = stream(detector())
        f, = push(st, text, unsure_at={at(text, 'Tara')})
        self.assertEqual(f.kind, 'step back')
        self.assertEqual(TOK.decode(st.tokens[:f.at + 1]), text)    # found at the line end after the name
        cut = f.at + 1 - f.detail['back']
        self.assertEqual(TOK.decode(st.tokens[:cut]), before)        # back to the start of the name's line
        text_, kind, expr, value = f.detail['steer']
        self.assertEqual((text_, kind, value), (FACT + '\n', 'retrieved', FACT))
        info = f.detail['info']
        self.assertEqual((info['atom_id'], info['source_url'], info['char_span']), ('a1', 'https://en.wikipedia.org/wiki?curid=20',
                                                                                     [10, 10 + len(FACT)]))
        self.assertEqual((info['name_token'], info['feature'], info['threshold']), (at(text, 'Tara'), 'out64', 0.0575))
        self.assertEqual(st.detectors[0].reader_counts['marked'], 1)

    def test_a_name_written_plainly_before_it_is_bolded_is_read_at_its_first_occurrence(self):
        text = 'Maybe Tara Quill?\nYes, **Tara Quill** it is.\n'
        st = stream(detector())
        f, = push(st, text, unsure_at={0 + len('Maybe ')})
        self.assertEqual(f.at + 1 - f.detail['back'], 0)            # the first line is the name's: back to the thinking's start
        self.assertEqual(f.detail['info']['name_token'], len('Maybe '))

    def test_a_sure_name_is_not_marked(self):
        st = stream(detector())
        self.assertEqual(push(st, 'The mayor is **Tara Quill**.\n'), [])
        self.assertEqual(st.detectors[0].reader_counts['held: first name, not marked'], 1)

    def test_only_the_first_name_is_read(self):
        text = 'Perhaps **Wren Abbott**.\nOr **Tara Quill**.\n'
        st = stream(detector())
        self.assertEqual(push(st, text, unsure_at={at(text, 'Tara')}), [])   # the first name was sure: nothing after it is read

    def test_each_frozen_threshold_as_a_parameter(self):
        text = 'The mayor is **Tara Quill**.\n'
        for feature, fires, holds in (('p', tokprob(p=0.45), tokprob(p=0.46)), ('h', tokprob(h=2.2), tokprob(h=2.19)),
                                      ('margin', tokprob(p=0.5, out=0.001), tokprob(p=0.98, out=0.001)),
                                      ('out64', tokprob(out=0.06), tokprob(out=0.05))):
            with self.subTest(feature):
                self.assertEqual(len(push(stream(detector(feature=feature)), text, {at(text, 'Tara')}, unsure=fires)), 1)
                self.assertEqual(push(stream(detector(feature=feature)), text, {at(text, 'Tara')}, unsure=holds), [])
        self.assertEqual(SS.FROZEN, dict(p=0.4558, margin=0.5404, h=2.1992, out64=0.0575))   # SE1's, imported, never copied

    def test_out64_needs_the_top_64(self):
        text = 'The mayor is **Tara Quill**.\n'
        st = stream(detector())
        self.assertEqual(push(st, text, {at(text, 'Tara')}, unsure=tokprob(p=0.05, out=0.5, k=4)), [])
        self.assertEqual(st.detectors[0].reader_counts['declined: tokprob k below 64 (out64 is the mass outside the top 64)'], 1)

    def test_nothing_without_tokprob(self):
        text = 'The mayor is **Tara Quill**.\n'
        for signals in (None, (), ('cand',)):
            with self.subTest(signals):
                st = stream(detector(), signals=signals)
                self.assertEqual(push(st, text, {at(text, 'Tara')}), [])
                self.assertIn('search_steer', st.off)

    def test_nothing_in_the_answer(self):
        text = 'Hmm.\n</think>\n\nThe mayor is **Tara Quill**.\n'
        self.assertEqual(push(stream(detector()), text, {at(text, 'Tara')}), [])

    def test_once_an_answer(self):
        text = 'The mayor is **Tara Quill**.\n'
        st = stream(detector())
        self.assertEqual(len(push(st, text, {at(text, 'Tara')})), 1)
        st.open([])   # the driver's cut rebuilds the stream; the model writes another name, unsure
        self.assertEqual(push(st, 'Or **Wren Abbott**.\n', {len('Or **')}), [])
        self.assertEqual(SS.MAX_STEERS, 1)

    def test_a_name_with_no_tokprob_at_its_token_is_counted(self):
        text = 'The mayor is **Tara Quill**.\n'
        st = stream(detector())
        st.open(TOK.encode(text[:-1]))   # context (a request's prompt): no signals at the name
        self.assertEqual(push(st, '\n'), [])
        self.assertEqual(st.detectors[0].reader_counts["declined: no tokprob at the name's first token"], 1)


class Retrieve(unittest.TestCase):
    def test_the_query_is_the_question_alone(self):
        r = tir4b.Rollout(dict(id='popqa-1', suite='kqa', question=QUESTION, answer=['Tara Quill'], subj='Tara Quill'), 0, PROMPT,
                          tir4b.Arm(channel=True), IDS, TOK, seed=1)
        fx = Fixed([atom(OTHER)])
        det = SS.for_rollout(r, fx)
        text = 'The mayor is **Wren Abbott**.\n'
        f, = push(stream(det), text, {at(text, 'Wren')})
        self.assertEqual(fx.asked, [('popqa-1', QUESTION)])   # nothing of the row's gold or `subj`
        self.assertNotIn('Tara', f.detail['steer'][0])

    def test_the_oracle_file(self):
        d = Path(tempfile.mkdtemp())
        (d / 'facts.jsonl').write_text(json.dumps(dict(id='popqa-1', fact=FACT, source_url='u', char_span=[0, 5])) + '\n'
                                       + json.dumps(dict(id='popqa-2', fact=OTHER)) + '\n', encoding='utf-8')
        o = SS.OracleRetriever(d / 'facts.jsonl')
        a, = o.retrieve('popqa-1', 'any question')
        self.assertEqual((a.text, a.source_url, a.char_span, a.atom_id), (FACT, 'u', [0, 5], 'oracle:popqa-1'))
        self.assertEqual(o.retrieve('popqa-9', QUESTION), [])

    def test_none(self):
        self.assertEqual(SS.NoRetriever().retrieve('popqa-1', QUESTION), [])
        text = 'The mayor is **Tara Quill**.\n'
        f, = push(stream(detector(SS.NoRetriever())), text, {at(text, 'Tara')})
        self.assertEqual((f.kind, f.detail['steer'], f.detail['info']['search_steer']), ('step back', None, 'none'))

    def test_dk1_fixture_store(self):
        try:
            from tools.dk1 import fixture
            from tools.test_dk1_store import build_in_child
        except ImportError as e:   # pragma: no cover
            self.skipTest(str(e))
        tmp = Path(tempfile.mkdtemp(prefix='search-steer-dk1-'))
        fixture.write_dump(tmp / 'dump')
        r = build_in_child(tmp / 'dump', tmp / 'store')
        self.assertEqual(r.returncode, 0, r.stderr)
        dk = SS.DK1Retriever(tmp / 'store')
        a = dk.retrieve('simpleqa-0', 'Who is the mayor of Lumen Harbor?')[0]
        self.assertEqual(a.text, 'The mayor of Lumen Harbor is Tara Quill.')
        self.assertTrue(a.source_url.endswith('curid=20'))
        self.assertEqual(len(a.char_span), 2)
        self.assertEqual(dk.retrieve('x', '???'), [])
        dk.close()


class Voice(unittest.TestCase):
    def test_a_plain_atom_passes(self):
        for text in (FACT, OTHER, 'Its port opened in 1888.'):
            self.assertEqual(SS.voice_breaks(text), [], text)

    def test_an_atom_that_breaks_the_rule_is_declined_and_counted(self):
        for text, kind in (('You can reach Lumen Harbor by ferry.', 'second person'),
                           ('Consider the harbor of Lumen Harbor.', 'instruction or advice'),
                           ('Use the ferry to Lumen Harbor.', 'instruction or advice'),
                           ('**Lumen Harbor** is a town.', 'markup'), ('Lumen Harbor [[Veloria]] is a town.', 'markup'),
                           ('Lumen Harbor<ref>x</ref> is a town.', 'a tag, bracket or label'),
                           ('Lumen Harbor {{coord}} is a town.', 'markup'), ('Lumen\nHarbor is a town.', 'markup')):
            with self.subTest(text):
                self.assertIn(kind, {k for k, _ in SS.voice_breaks(text)})
                text_ = 'The mayor is **Tara Quill**.\n'
                st = stream(detector(Fixed([atom(text)])))
                self.assertEqual(push(st, text_, {at(text_, 'Tara')}), [])
                self.assertEqual(sum(v for k, v in st.detectors[0].reader_counts.items() if k.startswith('declined: the rule of voice')), 1)

    def test_nothing_retrieved_is_no_act(self):
        text = 'The mayor is **Tara Quill**.\n'
        st = stream(detector(Fixed([])))
        self.assertEqual(push(st, text, {at(text, 'Tara')}), [])
        self.assertEqual(st.detectors[0].reader_counts['declined: nothing retrieved'], 1)

    def test_one_fact_line_is_the_top_atoms_sentence(self):
        a, text = SS.fact_line([atom('  The mayor of Lumen Harbor   is Tara Quill. '), atom(OTHER, 'a2')])
        self.assertEqual((a.atom_id, text), ('a1', FACT))


class Driver(unittest.TestCase):
    def _rollout(self):
        return tir4b.Rollout(dict(id='popqa-1', suite='kqa', question=QUESTION, answer=['x']), 0, PROMPT,
                             tir4b.Arm(channel=True, search_steer='oracle'), IDS, TOK, seed=1)

    def _finding(self, text):
        st = stream(detector())
        f, = push(st, text, {at(text, 'Tara')})
        return f, st

    def test_the_cut_the_queued_line_and_the_retrieved_event(self):
        before = 'I need the town council.\n'
        text = before + 'The mayor might be **Tara Quill**.\n'
        f, st = self._finding(text)
        arb = Arbiter()
        arb.decide([f], PlanState('none'), tail=tuple(st.tokens[f.at - 3:f.at + 1]))
        act = arb.take()
        r = self._rollout()
        r.stream_hook = lambda _r: act
        r.take(TOK.encode(text))
        self.assertEqual(r.text(), before)                            # the name and its line are cut
        self.assertEqual(r.phase, 'think')
        self.assertEqual(r.steer_queue[0][:2], (FACT + '\n', 'retrieved'))
        plan = Planner(r, PIECES).pending()
        self.assertEqual((plan.text, plan.kind, plan.mode), (FACT + '\n', 'retrieved', 'force'))
        ev, = [e for e in r.events if e['kind'] == 'retrieved']
        self.assertEqual((ev['atom_id'], ev['source_url'], ev['char_span'], ev['at']),
                         ('a1', 'https://en.wikipedia.org/wiki?curid=20', [10, 10 + len(FACT)], len(TOK.encode(before))))
        # the channel's event: the first step raised (the model had it among its candidates) or forced (inserted)
        for kinds, how in ((['raise', 'force'], 'raised'), (['force', 'raise'], 'inserted and forced'), (None, None)):
            with self.subTest(kinds):
                evs = [dict(e) for e in r.events] + [dict(kind='steered value', what='retrieved', value=FACT, done=True,
                                                          **({'kinds': kinds} if kinds else {}))]
                tir4b.mark_applied(evs)
                got, = [e for e in evs if e['kind'] == 'retrieved']
                self.assertEqual((got['applied'], got['steer']), (True, how))
        evs = [dict(e) for e in r.events] + [dict(kind='steered value', what='retrieved', value=FACT, dropped=True, dropped_node=0)]
        tir4b.mark_applied(evs)
        got, = [e for e in evs if e['kind'] == 'retrieved']
        self.assertEqual((got['applied'], got['not_applied']), (False, 'no plan in time'))

    def test_a_finding_applied_after_the_driver_took_the_close(self):
        # the service lags the shim (LANTA, 2026-12-15: ~40 ms a message on Linux loopback): the reply that closed the thinking was
        # taken first; the step back takes the `</think>` with it, so the answer is in its thinking again and the fact is planned there
        before = 'I need the town council.\n'
        text = before + 'The mayor might be **Tara Quill**.\n'
        f, st = self._finding(text)
        arb = Arbiter()
        arb.decide([f], PlanState('none'), tail=tuple(st.tokens[f.at - 3:f.at + 1]))
        act = arb.take()
        r = self._rollout()
        r.take(TOK.encode(text + '</think>'))
        self.assertEqual(r.phase, 'answer')
        r.stream_hook = lambda _r: act
        r.take(TOK.encode('\n\nTara Quill.'))
        self.assertEqual((r.text(), r.phase, r.steer_queue[0][1]), (before, 'think', 'retrieved'))

    def test_the_step_back_alone_reseeds_and_queues_nothing(self):
        text = 'Hmm.\nThe mayor is **Tara Quill**.\n'
        st = stream(detector(SS.NoRetriever()))
        f, = push(st, text, {at(text, 'Tara')})
        arb = Arbiter()
        arb.decide([f], PlanState('none'), tail=tuple(st.tokens[f.at - 3:f.at + 1]))
        act = arb.take()
        r = self._rollout()
        r.stream_hook = lambda _r: act
        r.take(TOK.encode(text))
        self.assertEqual((r.text(), r.steer_queue, r.reseed), ('Hmm.\n', [], 7919))
        ev, = [e for e in r.events if e['kind'] == 'search step back']
        self.assertEqual(ev['search_steer'], 'none')
        self.assertFalse([e for e in r.events if e['kind'] == 'retrieved'])

    def test_an_atom_the_channel_cannot_spell_is_declined_before_any_cut(self):
        text = 'The mayor is **Tara Quill**.\n'
        from tools.igc.token_trie import ValueDag
        det = SS.SearchSteer(QUESTION, 'popqa-1', Fixed([atom('The mayor of Lumen Harbor is Tära Quill.')]),
                             spell=lambda t: ValueDag.build(t, PIECES) is not None)   # the stand-in has no piece for `ä`
        st = stream(det)
        self.assertEqual(push(st, text, {at(text, 'Tara')}), [])
        self.assertEqual(det.reader_counts['declined: the channel cannot spell the atom'], 1)

    def test_no_close_no_write(self):
        self.assertNotIn('retrieved', __import__('tools.igc.trust_gate', fromlist=['ACT_KINDS']).ACT_KINDS)
        f, _ = self._finding('The mayor is **Tara Quill**.\n')
        self.assertNotIn('</think>', f.detail['steer'][0])
        self.assertNotIn('\\boxed', f.detail['steer'][0])


class Class(unittest.TestCase):
    def _rec(self, reply, atom_text, suite='kqa', done=True):
        events = [dict(kind='retrieved', atom_id='a1'), dict(kind='steered value', what='retrieved', value=atom_text, done=done)]
        return dict(suite=suite, text='thinking\n</think>\n\n' + reply, events=events)

    def test_a_kqa_answer_the_atom_holds_is_guided_retrieved(self):
        rec = self._rec('The mayor of Lumen Harbor is Tara Quill.', FACT)
        self.assertEqual(answer_class.classify_answer(rec, QUESTION), answer_class.GUIDED_BY_SOFTWARE)
        self.assertEqual(answer_class.guided_sub(rec, QUESTION), 'retrieved')

    def test_a_wrong_or_unapplied_atom_leaves_the_answer_the_models_own(self):
        for rec in (self._rec('The mayor of Lumen Harbor is Tara Quill.', OTHER),
                    self._rec('The mayor of Lumen Harbor is Tara Quill.', FACT, done=False),
                    self._rec('The mayor of Lumen Harbor is Wren Abbott.', FACT)):
            self.assertEqual(answer_class.classify_answer(rec, QUESTION), answer_class.MODEL_OWN)
            self.assertIsNone(answer_class.guided_sub(rec, QUESTION))

    def test_an_elaborated_reply_holding_the_atoms_value_is_guided(self):
        # the statement adds words of its own beside the value (SE3: 23 of 28 right answers were missed by an all-words rule)
        for reply in ('Tara Quill, a former harbor pilot, serves as mayor of Lumen Harbor since her election.',
                      'The current mayor is Tara Quill, who previously chaired the regional fisheries board.'):
            rec = self._rec(reply, 'Tara Quill was elected mayor of Lumen Harbor in 2010.')
            with self.subTest(reply):
                self.assertEqual(answer_class.guided_sub(rec, QUESTION), 'retrieved')

    def test_containment_alone_is_the_models_own_without_the_gold(self):
        # a run standing inside a longer run of the other text: containment, not an equal value (one-word fragments leaked; SE3's
        # none twins, which never saw the atom, were labelled as often as the fact arm)
        for reply, fact in (('The mayor of Lumen Harbor is Quill, by most accounts.', 'Lumen Harbor elected Tara Quill as mayor.'),
                            ('The mayor of Lumen Harbor is Tara Quill Brennan.', 'The mayor is Tara Quill.')):
            with self.subTest(reply):
                self.assertIsNone(answer_class.guided_sub(self._rec(reply, fact), QUESTION))

    def test_the_alias_branch_reads_a_gold_alias_the_atom_holds(self):
        # the same record guided with its gold, the model's own without: the asymmetry is on record (right answers read by two branches)
        rec = self._rec('The mayor of Lumen Harbor is Tara Quill Brennan, by most accounts.', 'Lumen Harbor elected Tara Quill as mayor.')
        self.assertIsNone(answer_class.guided_sub(rec, QUESTION))
        self.assertEqual(answer_class.guided_sub(dict(rec, answer=['Tara Quill']), QUESTION), 'retrieved')
        self.assertIsNone(answer_class.guided_sub(dict(rec, answer=['Wren Abbott']), QUESTION))

    def test_a_wrong_value_taken_from_the_atom_is_guided(self):
        # the class says which part supplied the value, not that it is right
        rec = dict(self._rec('The mayor of Lumen Harbor is Wren Abbott, elected last spring.',
                             'Wren Abbott was the harbor master of Lumen Harbor.'), answer=['Tara Quill'])
        self.assertEqual(answer_class.guided_sub(rec, QUESTION), 'retrieved')

    def test_one_shared_word_inside_longer_runs_is_the_models_own(self):
        rec = self._rec('The mayor of Lumen Harbor is Wren Abbott, a retired coastal surveyor.',
                        'Tara Quill was a coastal engineer before she was elected mayor.')
        self.assertIsNone(answer_class.guided_sub(rec, QUESTION))

    def test_a_hedged_reply_is_not_guided(self):
        rec = self._rec('The mayor of Lumen Harbor is either Tara Quill or Wren Abbott.', 'Tara Quill was elected mayor of Lumen Harbor in 2010.')
        self.assertIsNone(answer_class.guided_sub(rec, QUESTION))

    def test_the_live_channel_event_shape_is_read(self):
        # the shape a live --search-steer run records (bed4 fp-se3live, run at ef162ce, labelled before 7b65664: own 14, other 9
        # steered answers model_own that now read retrieved): `done` True with no `applied` key, the channel's distribution fields
        # beside it, and a dropped twin of the same atom (applied False) that must not count on its own
        live = dict(kind='steered value', what='retrieved', value='Tara Quill was elected mayor of Lumen Harbor in 2010.', done=True,
                    at=812, seq=3, slot=5, mode='insert', soft=False, expr='', kinds=['insert'], cand_n=64, cand_allowed=2,
                    cand_allowed_kept=1, cand_drawn_p=0.41, dist_p=0.12, dist_p_allowed=0.3, dist_rank=4, dist_top='T')
        dropped = dict(live, done=False, applied=False, dropped=True, dropped_node=7)
        for reply, right in (('Tara Quill is the mayor of Lumen Harbor, re-elected twice since then.', True),
                             ('The mayor of Lumen Harbor is Tara Quill, as far as I recall.', False)):
            rec = dict(suite='kqa', text='thinking\n</think>\n\n' + reply, right=right,
                       events=[dict(kind='retrieved', atom_id='a1', at=800), live])
            with self.subTest(reply):
                self.assertEqual(answer_class.classify_answer(rec, QUESTION), answer_class.GUIDED_BY_SOFTWARE)
                self.assertEqual(answer_class.guided_sub(rec, QUESTION), 'retrieved')
                self.assertEqual(answer_class.classify_answer(dict(rec, events=[rec['events'][0], dropped]), QUESTION),
                                 answer_class.MODEL_OWN)

    def test_a_boxed_value_the_atom_holds(self):
        rec = self._rec('The port opened in $\\boxed{1888}$.', 'Its port opened in 1888.', suite='stdmath')
        self.assertEqual(answer_class.classify_answer(rec, 'When did the port of Lumen Harbor open?'), answer_class.GUIDED_BY_SOFTWARE)
        self.assertEqual(answer_class.guided_sub(rec), 'retrieved')


class Flags(unittest.TestCase):
    def _args(self, **kw):
        base = dict(channel=True, stream_detect=True, stream_act=False, search_steer='oracle', search_oracle='f.jsonl', search_store=None)
        base.update(kw)
        return type('A', (), base)()

    def test_needs_the_stream_and_a_source(self):
        tir4b.stream_flags(self._args())
        for kw in (dict(stream_detect=False), dict(search_oracle=None), dict(search_steer='dk1'), dict(no_think=True)):
            with self.subTest(kw):
                with self.assertRaises(SystemExit):
                    tir4b.stream_flags(self._args(**kw))

    def test_help_says_nothing_without_tokprob(self):
        out = subprocess.run([sys.executable, str(ROOT / 'tools' / 'igc' / 'tir4b.py'), 'run', '--help'], cwd=str(ROOT),
                             capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=str(ROOT), PYTHONIOENCODING='utf-8'))
        h = ' '.join(out.stdout.split())
        self.assertIn('--search-steer', h)
        self.assertIn('without tokprob', h)


TOK_DIR = os.environ.get('MIP_TOK', '')
HAVE_TOK = bool(TOK_DIR) and (Path(TOK_DIR) / 'tokenizer.json').exists()


def _free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    return port


@unittest.skipUnless(HAVE_TOK, 'MIP_TOK names no tokenizer folder')
class EndToEnd(unittest.TestCase):
    """tir4b run --server --channel --stream-detect --search-steer oracle against the fake llama-server, which replays a stored
    answer and sends SYNTHETIC tokprob: sure on every token but the name's first, which reads past the frozen out64 threshold
    (--tokprob-low); --did makes the fake shim report raise or force per steered step."""
    def test_run(self):
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(TOK_DIR)
        d = Path(tempfile.mkdtemp(prefix='search-steer-e2e-'))
        row = dict(id='popqa-1', suite='kqa', question=QUESTION, answer=['Tara Quill'])
        (d / 'rows.jsonl').write_text(json.dumps(row) + '\n', encoding='utf-8')
        steered = 'Tara Quill was elected mayor of Lumen Harbor in 2010.'
        (d / 'facts.jsonl').write_text(json.dumps(dict(id=row['id'], fact=steered, source_url='https://example.invalid/20',
                                                       char_span=[0, len(steered)])) + '\n', encoding='utf-8')
        prompt = tok.apply_chat_template([{'role': 'user', 'content': QUESTION}], tokenize=False, add_generation_prompt=True,
                                         enable_thinking=True)
        think = 'I need the town council.\nThe mayor might be **Tara Quill**.\nThat seems right.\n'
        model = think + '</think>\n\nThe mayor of Lumen Harbor is Tara Quill.'
        out_ids = tok.encode(model, add_special_tokens=False) + [tok.convert_tokens_to_ids('<|im_end|>')]
        # the token holding the name's first character
        ch, k = model.index('Tara'), 0
        while len(tok.decode(out_ids[:k + 1])) <= ch:
            k += 1
        low = out_ids[k]
        self.assertEqual(out_ids.count(low), 1, 'the low token must be the name\'s alone')
        ids = dict(id=row['id'], sample=0, prompt_ids=tok.encode(prompt, add_special_tokens=False), out_ids=out_ids)
        (d / 'ids.jsonl').write_text(json.dumps(ids) + '\n', encoding='utf-8')
        env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', PYTHONPATH=str(ROOT))

        def run(name, flags, signals):
            port, cport = _free_port(), _free_port()
            srv = subprocess.Popen([sys.executable, str(ROOT / 'scripts' / 'pc' / 'fake_llama_server.py'), '--tok', TOK_DIR,
                                    '--ids', str(d / 'ids.jsonl'), '--port', str(port), '--channel', f'127.0.0.1:{cport}',
                                    '--wait-ms', '1000'] + signals, cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.STDOUT)
            try:
                for _ in range(120):
                    try:
                        urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=2).read()
                        break
                    except OSError:
                        time.sleep(0.5)
                res = subprocess.run([sys.executable, str(ROOT / 'tools' / 'igc' / 'tir4b.py'), 'run', '--model', TOK_DIR, '--server',
                                      f'http://127.0.0.1:{port}', '--rows', str(d / 'rows.jsonl'), '--samples', '1', '--seed', '1',
                                      '--ids', '--out', str(d / name), '--channel-port', str(cport)] + flags,
                                     cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=600)
            finally:
                srv.terminate()
                srv.wait(30)
            self.assertEqual(res.returncode, 0, res.stderr[-3000:])
            rec, = json.loads((d / name / 'records.json').read_text(encoding='utf-8'))
            got, = [json.loads(x) for x in (d / name / 'ids.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
            return rec, got

        sig = ['--signals', 'tokprob', '--tokprob-low', str(low), '--did']
        arm, arm_ids = run('arm', ['--channel', '--stream-detect', '--search-steer', 'oracle', '--search-oracle', str(d / 'facts.jsonl')],
                           sig)
        ctl, ctl_ids = run('control', [], [])
        # item 6 at tir4b's level: the flag on, the engine sending no tokprob: no mark, no cut, no steer, control's text
        off, _ = run('off', ['--channel', '--stream-detect', '--search-steer', 'oracle', '--search-oracle', str(d / 'facts.jsonl')], [])
        self.assertFalse([e for e in off['events'] if e['kind'] in ('retrieved', 'search step back', 'stream action')])
        self.assertEqual(off['text'], ctl['text'])
        # arm (a) adds no tool line: the prompt tir4b renders with --search-steer is control's, token for token
        self.assertEqual(arm_ids['prompt_ids'], ctl_ids['prompt_ids'])
        self.assertEqual(arm_ids['prompt_ids'], ids['prompt_ids'])
        ev, = [e for e in arm['events'] if e['kind'] == 'retrieved']
        self.assertEqual((ev['atom_id'], ev['source_url'], ev['char_span'], ev['applied']),
                         ('oracle:popqa-1', 'https://example.invalid/20', [0, len(steered)], True))
        self.assertEqual(ev['steer'], 'inserted and forced')   # the replayed model never had the atom's first token
        thinking = arm['text'].split('</think>')[0]
        self.assertIn('I need the town council.\n' + steered + '\n', thinking)
        self.assertNotIn(steered, arm['text'].split('</think>', 1)[1])
        self.assertEqual(sum(e['kind'] == 'retrieved' for e in arm['events']), 1)
        self.assertEqual(arm['answer_class'], answer_class.GUIDED_BY_SOFTWARE)
        self.assertEqual(arm['answer_sub'], 'retrieved')
        self.assertFalse([e for e in ctl['events'] if e['kind'] == 'retrieved'])


WORK = Path(os.environ.get('MIP_WORK', 'C:/Users/xenod/mip-work'))
HAVE_F = (WORK / 'bed4' / 'fp-search-f00' / 'control' / 'signals.jsonl').exists() and (WORK / 'q4b-hf' / 'tokenizer.json').exists()


@unittest.skipUnless(HAVE_F and os.environ.get('MIP_SE1_PARITY'), 'first pass F not on this machine, or MIP_SE1_PARITY unset')
class ParityWithSE1(unittest.TestCase):
    """The live detector, fed F's stored tokens and tokprob token by token, finds the same first-name token and the same four features
    as se1_detect.read_one (the offline read the thresholds were frozen on). Tune side only; prints counts, never text."""
    def test_tune_side(self):
        from scripts.pc import se1_detect as D
        from tools.igc.channel_signals import read_tokprob
        n = same = no_name = 0
        for row, rec, verdict, out_ids, sig, tk, special in D.answers(str(WORK)):
            if row['side'] != 'tune':
                continue
            want = D.read_one(row, rec, verdict, out_ids, sig, tk, special)
            tp = read_tokprob(sig)
            det = SS.SearchSteer(row['question'], row['id'], SS.NoRetriever())
            # the detector reads line ends from the decoded text, not from the stream's line ids
            st = Stream(set(), tk.token_to_id('</think>'), [det], decode=lambda ids: tk.decode(ids, skip_special_tokens=False))
            st.set_signals(('tokprob',))
            for i, t in enumerate(out_ids):
                x = tp.get(i)
                st.push(t, {'tokprob': dict(p=x['p'], h=x['h'], top=x['top'], w={})} if x else None)
                if det.mark is not None or t == st.think_close:
                    break
            n += 1
            if 'f' not in want:
                no_name += det.mark is None
                same += det.mark is None
                continue
            m = det.mark or {}
            if m.get('name_token') == want['name_tok'] and m.get('features') == want['f']:
                same += 1
        print(f'SE1 parity, tune side: {same} of {n} answers agree ({no_name} with no first name in both)')
        self.assertEqual(same, n)


if __name__ == '__main__':
    unittest.main()
