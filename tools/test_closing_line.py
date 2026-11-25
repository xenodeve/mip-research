"""--closing-line (master plan I6, the developer 2026-11-25): at a thinking loop's close, a question that is one fixed computation gets
its line `expr = value` (the fixed-question line) steered as the last line of the thinking, then the close; the model writes the final
answer itself. Refused (plain close) when there is no fixed rational computation or two readings disagree. Off: nothing changes."""
import unittest
from fractions import Fraction
from unittest import mock

from tools.igc import tir4b
from tools.igc.answer_class import GUIDED_BY_SOFTWARE, MODEL_OWN, classify_answer
from tools.igc.mip_channel import ChannelService
from tools.igc.mip_planner import Planner, closing_line, fixed_line
from tools.test_igc_tir4b import IDS, SPECIAL, TOK, kinds
from tools.test_mip_channel import PIECES, PROMPT, Shim, spell

Q = 'What is 2*240?'
LINE = '2*240 = 480\n'
LOOPING = 'Let me check 2*240 again.\n'


def roll(q=Q, **arm):
    a = dict(channel=True, think_only=True, inline_calc=True, inline_plain=True, mathbackend=True, loop_close=True, closing_line=True)
    a.update(arm)
    row = dict(id='x', suite='arith', answer='480', question=q)
    return tir4b.Rollout(row, 0, [1, 2, 3], tir4b.Arm(**a), IDS, TOK, seed=1)


class ClosingLineValue(unittest.TestCase):
    def test_the_line_is_the_fixed_question_line(self):
        self.assertEqual(closing_line(Q), ('2*240', '480', None))
        self.assertEqual(fixed_line(Q), ('2*240', '480'))
        self.assertEqual(closing_line('What is -3/4 + 1/6?')[:2], ('-3/4 + 1/6', '-7/12'))

    def test_refused_without_a_fixed_rational_computation(self):
        self.assertEqual(closing_line('Tom has 3 apples and 4 pears. How many fruits?'), (None, None, 'no fixed computation'))
        self.assertEqual(closing_line('What is sqrt(8)*3?')[2], 'no fixed computation')   # a surd: the question line puts none either
        self.assertEqual(closing_line(None)[2], 'no fixed computation')

    def test_refused_when_two_readings_disagree(self):
        from tools.igc import exactexpr
        other = exactexpr.evaluate('481')
        with mock.patch.object(exactexpr, 'evaluate', lambda *_a, **_k: other):
            self.assertEqual(closing_line(Q), (None, None, 'two readings disagree'))


class ClosingLineAtTheLoopClose(unittest.TestCase):
    def test_the_line_is_steered_and_the_close_follows(self):
        r = roll()
        r.take(TOK.encode(LOOPING))
        r.on_loop()
        self.assertEqual(r.phase, 'think')                                   # the close waits for the line
        self.assertEqual(r.take_pending(), (LINE, 'closing line', '2*240', '480'))
        self.assertIsNone(r.take_pending())
        most, stops = r.request()
        self.assertTrue(set(IDS.lines) <= stops and IDS.think_close in stops)
        r.take(TOK.encode(LINE))                                              # the channel steers it; the model writes it
        self.assertEqual(r.phase, 'answer')
        self.assertTrue(r.text().endswith(LOOPING + LINE + '\n</think>\n\n'), r.text()[-60:])
        self.assertEqual(kinds(r), ['closing line', 'loop close'])
        e = r.events[0]
        self.assertEqual((e['expr'], e['value'], e['at']), ('2*240', '480', len(TOK.encode(LOOPING))))
        self.assertEqual(r.dcount['closing line'], {'held': 1})

    def test_a_line_end_first_when_the_text_is_mid_line(self):
        r = roll()
        r.take(TOK.encode('Let me check 2*240 again'))
        r.on_loop()
        self.assertEqual(kinds(r), ['line end', 'closing line'])
        self.assertTrue(r.text().endswith('again\n'))

    def test_once_per_answer(self):
        r = roll()
        r.take(TOK.encode(LOOPING))
        r.on_loop()
        r.take_pending()
        r.take(TOK.encode(LINE))
        self.assertFalse(r.closing_line_at_loop())

    def test_refusal_gives_the_plain_close(self):
        r = roll('Tom has 3 apples and 4 pears. How many fruits?')
        r.take(TOK.encode(LOOPING))
        r.on_loop()
        self.assertEqual(r.phase, 'answer')
        self.assertIsNone(r.take_pending())
        self.assertEqual(kinds(r), ['closing line refused', 'loop close'])
        self.assertEqual(r.events[0]['why'], 'no fixed computation')
        self.assertTrue(r.text().endswith(LOOPING + '\n</think>\n\n'))
        self.assertEqual(r.dcount['closing line'], {'declined: no fixed computation': 1})

    def test_the_model_closing_itself_is_not_closed_twice(self):
        r = roll()
        r.take(TOK.encode(LOOPING))
        r.on_loop()
        r.take_pending()
        r.take(TOK.encode('Fine.\n</think>'))
        self.assertEqual(r.text().count('</think>'), 1)


class FlagOff(unittest.TestCase):
    def _run(self, **arm):
        r = roll(**arm)
        r.take(TOK.encode(LOOPING))
        r.on_loop()
        return r.out, r.events, r.phase, r.steer_queue, r.dcount

    def test_off_is_today_s_plain_close(self):
        today = self._run(closing_line=False)
        a = dict(channel=True, think_only=True, inline_calc=True, inline_plain=True, mathbackend=True, loop_close=True)
        r = tir4b.Rollout(dict(id='x', suite='arith', answer='480', question=Q), 0, [1, 2, 3], tir4b.Arm(**a), IDS, TOK, seed=1)
        r.take(TOK.encode(LOOPING))
        r.on_loop()
        self.assertEqual(today, (r.out, r.events, r.phase, r.steer_queue, r.dcount))
        self.assertEqual(kinds(r), ['loop close'])

    def test_off_keeps_the_quote_at_the_loop(self):
        out, events, phase, queue, _ = self._run(closing_line=False, question_quote=True)
        self.assertEqual((phase, queue[0][1]), ('think', 'question quote'))

    def test_without_the_channel_it_does_nothing(self):
        out, events, phase, queue, _ = self._run(channel=False)
        self.assertEqual(([e['kind'] for e in events], phase, queue), (['loop close'], 'answer', []))

    def test_the_cli_needs_channel_and_loop_close(self):
        import argparse
        for channel, loop_close in ((False, True), (True, False)):
            args = argparse.Namespace(channel=channel, loop_close=loop_close, closing_line=True)
            with self.assertRaises(SystemExit):
                tir4b.stream_flags(args)
        tir4b.stream_flags(argparse.Namespace(channel=True, loop_close=True, closing_line=True))
        tir4b.stream_flags(argparse.Namespace(channel=False, loop_close=False, closing_line=False))


class ThroughTheChannel(unittest.TestCase):
    """End to end over the service's socket: the planner hands the line, the shim writes it, the answer after is guided by software."""
    def setUp(self):
        self.svc = ChannelService(triggers=IDS.equals, think_close=SPECIAL['</think>'], pieces=PIECES, tokenizer=TOK)
        self.shim = Shim(self.svc.start())
        self.shim.recv()

    def tearDown(self):
        self.shim.s.close()
        self.svc.stop()

    def _closed(self, answer):
        r = roll(question_line=False)
        r.take(TOK.encode(LOOPING))
        r.on_loop()
        self.svc.register('c#0#0', r, Planner(r, PIECES))
        self.shim.open('c#0#0', 0, PROMPT + r.out)
        self.assertEqual(spell(self.shim.ask(0, 0)['dag']), LINE)
        self.shim.toks(0, LINE)
        self.shim.ask(0, 1)   # a round trip: the service has read every token sent before it
        ev = [e for e in r.events if e['kind'] == 'steered value']
        self.assertEqual((ev[0]['what'], ev[0]['value'], ev[0]['done']), ('closing line', '480', True))
        r.take(TOK.encode(LINE))
        self.assertEqual(r.phase, 'answer')
        r.take(TOK.encode(answer))
        return dict(text=r.text(), events=r.events)

    def test_an_answer_stating_the_value_is_guided_by_software(self):
        self.assertEqual(classify_answer(self._closed('So \\boxed{480}<|im_end|>')), GUIDED_BY_SOFTWARE)

    def test_an_answer_with_another_value_is_the_model_s_own(self):
        self.assertEqual(classify_answer(self._closed('So \\boxed{481}<|im_end|>')), MODEL_OWN)

    def test_a_dropped_line_does_not_count(self):
        rec = dict(text='x\n</think>\n\n\\boxed{480}', events=[
            dict(kind='closing line', expr='2*240', value='480'),
            dict(kind='steered value', what='closing line', expr='2*240', value='480', done=False, dropped=True)])
        self.assertEqual(classify_answer(rec), MODEL_OWN)


if __name__ == '__main__':
    unittest.main()
