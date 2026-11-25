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
        self.assertEqual(r.dcount['closing line'], {'held': 1, 'applied': 1})
        self.assertIs(e['applied'], True)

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


class NotApplied(unittest.TestCase):
    """2026-11-25, the L4 look at I6: at 8 answers in flight the shim's 50 ms wait for the seq 0 plan ran out on 2 of 7 closing lines;
    the model wrote its own line, and the `closing line` event was still recorded as if the line were there. Now the reply is read:
    a line that did not come back as its text is cut and the plain close follows, and every record says it was not applied."""

    def _lost(self, steer=None, written='Wait, 2*240 is 480?\n'):
        r = roll()
        r.take(TOK.encode(LOOPING))
        r.on_loop()
        item = r.take_pending() if steer is not None else None   # the service asked for it (seq 0), or never did
        if steer is not None:
            r.events.append(dict(kind='steered value', what='closing line', expr='2*240', value='480', done=False, **steer))
        r.take(TOK.encode(written))
        return r, item

    def test_no_plan_in_time_cuts_the_model_s_line_and_closes_plainly(self):
        r, _ = self._lost(steer=dict(dropped=True, dropped_node=0))
        self.assertEqual(r.phase, 'answer')
        self.assertTrue(r.text().endswith(LOOPING + '\n</think>\n\n'), r.text()[-60:])   # the model's own line is gone
        self.assertNotIn('Wait, 2*240', r.text())
        act = next(e for e in r.events if e['kind'] == 'closing line')
        steer = next(e for e in r.events if e['kind'] == 'steered value')
        self.assertIs(act['applied'], False)
        self.assertIs(steer['applied'], False)
        self.assertTrue(act['not_applied'].startswith('no plan in time'))
        lost = next(e for e in r.events if e['kind'] == 'queued line not applied')
        self.assertEqual((lost['what'], lost['cut_tokens']), ('closing line', len(TOK.encode('Wait, 2*240 is 480?\n'))))
        self.assertEqual(r.dcount['closing line'], {'held': 1, 'not applied: no plan in time': 1})
        self.assertEqual(r.text().count('</think>'), 1)

    def test_never_asked_for_leaves_nothing_queued(self):
        r, _ = self._lost(steer=None)
        self.assertEqual(r.steer_queue, [])   # it must not be steered at a later request
        act = next(e for e in r.events if e['kind'] == 'closing line')
        self.assertTrue(act['not_applied'].startswith('no plan: the service made none'))

    def test_the_model_closing_itself_instead_is_closed_once(self):
        r, _ = self._lost(steer=dict(dropped=True, dropped_node=0), written='Fine.\n</think>')
        self.assertEqual(r.text().count('</think>'), 1)
        self.assertNotIn('Fine.', r.text())

    def test_the_same_text_written_without_the_plan_counts_as_applied(self):
        r, _ = self._lost(steer=dict(dropped=False), written=LINE)   # the text is the line, whoever chose its tokens
        self.assertIs(next(e for e in r.events if e['kind'] == 'closing line')['applied'], True)

    def test_answer_class_does_not_count_a_line_not_applied(self):
        r, _ = self._lost(steer=dict(dropped=True, dropped_node=0))
        r.take(TOK.encode('So \\boxed{480}<|im_end|>'))
        self.assertEqual(classify_answer(dict(text=r.text(), events=r.events)), MODEL_OWN)
        rec = dict(text='x\n</think>\n\n\\boxed{480}', events=[   # the timeout case as a record carries it
            dict(kind='closing line', expr='2*240', value='480', applied=False, not_applied='no plan in time'),
            dict(kind='steered value', what='closing line', expr='2*240', value='480', done=False, applied=False)])
        self.assertEqual(classify_answer(rec), MODEL_OWN)

    def test_mark_applied_on_records(self):
        ev = [dict(kind='closing line', expr='2*240', value='480'),
              dict(kind='steered value', what='closing line', expr='2*240', value='480', done=True),
              dict(kind='stream action', by='algorithm_track', info=dict(n=91, fact='$91 = 7 \\times 13$.')),
              dict(kind='steered value', what='tracker fact', expr='91', value='$91 = 7 \\times 13$.', done=False, dropped=True,
                   dropped_node=0)]
        tir4b.mark_applied(ev)
        self.assertIs(ev[0]['applied'], True)
        self.assertEqual((ev[2]['applied'], ev[2]['not_applied'], ev[3]['applied']), (False, 'no plan in time', False))

    def test_the_report_counts_lines_planned_applied_and_not(self):
        from tools.igc.detect_report import run_report
        recs = [dict(events=[dict(kind='closing line', applied=True)]),
                dict(events=[dict(kind='closing line', applied=False, not_applied='no plan in time: the request\'s first sample'),
                             dict(kind='steered value', what='closing line', done=False, dropped=True)]),
                dict(events=[dict(kind='closing line refused', why='no fixed computation')])]
        row = run_report(tir4b.Arm(channel=True, loop_close=True, closing_line=True), recs)['closing line (--closing-line)']
        self.assertEqual((row['status'], row['lines planned'], row['lines applied'], row['lines not applied: no plan in time']),
                         ('on', 2, 1, 1))
        self.assertEqual(row['refused (no fixed computation, or two readings disagree)'], 1)
        off = run_report(tir4b.Arm(channel=True), [])['closing line (--closing-line)']
        self.assertEqual(off['status'], 'off: not set in this arm')


if __name__ == '__main__':
    unittest.main()
