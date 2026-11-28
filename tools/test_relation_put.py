"""Tests for tools/igc/relation_put.py and the soft plans of the token channel (--relation-put, --suppress-wrong)."""
import time
import unittest

from tools.igc import tir4b
from tools.igc.mip_channel import ChannelService
from tools.igc.mip_planner import Planner
from tools.igc.relation_put import equiv_value, number_start, relation_at_end, word_before
from tools.test_igc_tir4b import TOK, IDS, SPECIAL
from tools.test_mip_channel import Shim

PIECES = [TOK.decode([i]) for i in range(len(TOK))]


def roll(text='', **arm):
    a = dict(inline_calc=True, inline_plain=True, mathbackend=True, no_digit_join=True, channel=True, relation_put=True)
    a.update(arm)
    r = tir4b.Rollout(dict(id='q', suite='arith', question='Find x.', answer='1'), 0, [1], tir4b.Arm(**a), IDS, TOK, seed=1)
    r.out = TOK.encode(text)
    return r


def plan(text, **arm):
    r = roll(text, **arm)
    return Planner(r, PIECES).on_trigger(r.text(), 'think')


class RelationValueTests(unittest.TestCase):
    def test_residue_after_equiv_with_one_modulus(self):
        self.assertEqual(equiv_value('Work mod 13.\n$10^6 \\equiv'), ('10^6 \\pmod{13}', '1'))
        self.assertIsNone(equiv_value('So $1000 ≡'))   # no modulus named: another reading is possible
        self.assertEqual(equiv_value('Now $241 \\times 1000 \\pmod{13}$ ... \n$241 \\times 1000 \\equiv'),
                         ('241 \\times 1000 \\pmod{13}', '6'))

    def test_two_moduli_in_view_steer_nothing(self):
        self.assertIsNone(equiv_value('$x \\pmod{7}$ and $y \\pmod{13}$\n$100 \\equiv'))

    def test_word_reads_as_the_equals_reader(self):
        self.assertEqual(plan('So $13 \\times 7$ is').value, '91')
        self.assertEqual(plan('Then 48/24 equals').value, '2')

    def test_arrows_are_no_equality(self):
        for t in ('41815 / 5934 ->', '$2-8 \\to', '1% →'):
            self.assertIsNone(relation_at_end(t))
            self.assertIsNone(plan(t))

    def test_a_word_about_a_phrase_is_not_a_relation_of_a_value(self):
        for t in ('The answer is', 'So 12 apples is', 'this is', 'x + 1 is', 'So the coefficient of $\\sqrt{108}$ is',
                  'So the digit at $10^{-5}$ is', 'the remainder of $17 \\div 5$ is', 'So 16/5 is'):
            self.assertIsNone(plan(t), t)
        self.assertIsNone(word_before('The answer is'))

    def test_relation_at_end_reads_the_words_whole(self):
        self.assertIsNone(relation_at_end('3 + 4 this'))   # `this` ends in `is`, not the word `is`
        self.assertEqual(relation_at_end('3 + 4 equals')[0], 'word')
        self.assertIsNone(relation_at_end('3 + 4 goes to'))

    def test_number_start(self):
        pieces = ['5', ' 12', '-', ' -3', 'abc', ' ', '-x', '−', '$']
        self.assertEqual(number_start(pieces), {0, 1, 2, 3, 7})


class SoftPlanTests(unittest.TestCase):
    def test_relation_plan_is_soft_and_starts_only_with_a_number(self):
        r = roll('So $13 \\times 7$ is')
        p = Planner(r, PIECES).on_trigger(r.text(), 'think')
        self.assertTrue(p.soft)
        self.assertEqual((p.text, p.kind), (' 91', 'relation value (word)'))
        self.assertEqual(p.soft[0], 0)
        self.assertNotIn(len(p.text), p.soft)   # once a digit is written the value is hard

    def test_flag_off_no_relation_plan(self):
        r = roll('So $13 \\times 7$ is', relation_put=False)
        self.assertIsNone(Planner(r, PIECES).on_trigger(r.text(), 'think'))

    def test_never_in_the_answer(self):
        r = roll('So $13 \\times 7$ is')
        self.assertIsNone(Planner(r, PIECES).on_trigger(r.text(), 'answer'))

    def test_suppress_wrong_at_an_echoed_equals(self):
        r = roll('', suppress_wrong=True)
        text = ''
        kinds = []
        for _ in range(tir4b.ECHO_RUN + 1):
            text += ' $3 \\times 4 ='
            r.out = TOK.encode(text)
            p = Planner(r, PIECES).on_trigger(r.text(), 'think')
            kinds.append((p.kind, bool(p.soft)) if p else None)
            text += ' 12$'
        self.assertEqual(kinds[0], ('inline value', False))
        self.assertIn(('suppress wrong', True), kinds)   # the guard left it to the model: a number there is still 12


class SoftWireTests(unittest.TestCase):
    def setUp(self):
        self.starts = number_start(PIECES)
        self.svc = ChannelService(triggers=IDS.equals | IDS.relations, think_close=SPECIAL['</think>'], pieces=PIECES, tokenizer=TOK,
                                  number_start=self.starts)
        self.port = self.svc.start()
        self.shim = Shim(self.port)
        self.hello = self.shim.recv()

    def tearDown(self):
        self.shim.s.close()
        self.svc.stop()

    def test_hello_carries_number_start(self):
        self.assertEqual(set(self.hello['number_start']), self.starts)

    def _ask_after(self, text):
        r = roll('')
        self.svc.register('q#0#0', r, Planner(r, PIECES))
        self.shim.open('q#0#0', 0, [1])
        self.shim.ask(0, 0)
        self.shim.toks(0, text)
        return r, self.shim.ask(0, 1)

    def test_plan_is_marked_soft_and_a_word_declines_it(self):
        r, m = self._ask_after('So $13 \\times 7$ is')
        self.assertTrue(m['soft'] and 0 in m['soft'])
        self.shim.toks(0, ' not')
        for _ in range(50):
            if self.svc.stats()['declined']:
                break
            time.sleep(0.01)
        self.assertEqual(self.svc.stats()['declined'], 1)
        self.assertEqual(self.svc.stats()['dropped'], 0)
        ev = [e for e in r.events if e['kind'] == 'steered value']
        self.assertTrue(ev[0]['declined'] and ev[0]['soft'])

    def test_a_number_finishes_it(self):
        r, m = self._ask_after('So $13 \\times 7$ is')
        self.shim.toks(0, ' 91')
        for _ in range(50):
            if self.svc.stats()['steered']:
                break
            time.sleep(0.01)
        self.assertEqual(self.svc.stats()['steered'], 1)


if __name__ == '__main__':
    unittest.main()
