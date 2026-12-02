"""Tests for tools/igc/mip_channel.py: the service the llama.cpp shim talks to, driven by a fake shim over a real socket."""
import json
import socket
import unittest

from tools.igc import tir4b
from tools.igc.mip_channel import ChannelService
from tools.igc.mip_planner import Planner
from tools.test_igc_tir4b import TOK, IDS, SPECIAL

PIECES = [TOK.decode([i]) for i in range(len(TOK))]
PROMPT = [11, 1001, 1002]   # any prompt; the answer's text is what follows it


def roll(question='Find x.', out=''):
    a = tir4b.Arm(inline_calc=True, inline_plain=True, mathbackend=True, no_digit_join=True, approx_put=True, question_line=True)
    r = tir4b.Rollout(dict(id='q', suite='arith', question=question, answer='1'), 0, PROMPT, a, IDS, TOK, seed=1)
    r.out = TOK.encode(out)
    return r


class Shim:
    """The shim's side of the wire, one JSON object a line."""
    def __init__(self, port):
        self.s = socket.create_connection(('127.0.0.1', port), timeout=5)
        self.f = self.s.makefile('rw', encoding='utf-8', newline='\n')

    def send(self, **m):
        self.f.write(json.dumps(m) + '\n')
        self.f.flush()

    def recv(self):
        return json.loads(self.f.readline())

    def open(self, mip_id, slot, prompt):
        self.send(t='open', mip_id=mip_id, slot=slot, prompt=prompt)

    def toks(self, slot, text):
        for t in TOK.encode(text):
            self.send(t='tok', slot=slot, id=t)

    def ask(self, slot, seq):
        self.send(t='ask', slot=slot, seq=seq)
        m = self.recv()
        assert m['t'] == 'plan' and m['slot'] == slot and m['seq'] == seq, m
        return m


def spell(dag):
    node, out = 0, ''
    while node != dag['end']:
        t, node = min(dag['edges'][node])
        out += PIECES[t]
    return out


class ChannelTests(unittest.TestCase):
    def setUp(self):
        self.svc = ChannelService(triggers=IDS.equals, think_close=SPECIAL['</think>'], pieces=PIECES, tokenizer=TOK)
        self.port = self.svc.start()
        self.shim = Shim(self.port)
        self.hello = self.shim.recv()

    def tearDown(self):
        self.shim.s.close()
        self.svc.stop()

    def test_hello_names_the_triggers(self):
        self.assertEqual(self.hello['t'], 'hello')
        self.assertEqual(set(self.hello['triggers']), set(IDS.equals))
        self.assertEqual(self.hello['think_close'], SPECIAL['</think>'])

    def test_close_offer_is_a_raise_and_nothing_after_think(self):
        a = tir4b.Arm(inline_calc=True, inline_plain=True, mathbackend=True, question_line=True, channel=True, steer_close=True)
        r = tir4b.Rollout(dict(id='q', suite='arith', question='Calculate 62838630 divided by -114.', answer='1'), 0, PROMPT, a, IDS,
                          TOK, seed=1)
        p = Planner(r, PIECES, close_ids=dict(think_close=SPECIAL['</think>']))
        start = p.at_start(r.row['question'])
        self.assertEqual(start.text, '(62838630)/(-114) = -10473105/19\n')
        close = p.on_trigger('(62838630)/(-114) = -10473105/19\n', 'think')
        self.assertEqual((close.kind, close.mode, close.dag.allowed(0)), ('close offer', 'raise', [SPECIAL['</think>']]))
        self.assertIsNone(p.on_trigger('(62838630)/(-114) = -10473105/19\nSo the', 'think'))   # not at a line end
        # nothing is steered in the final answer (the developer, 2026-11-29): not in a box, not at an `=`
        self.assertIsNone(p.on_trigger('x\n</think>\n\nThe answer is $\\boxed{', 'answer'))
        self.assertIsNone(p.on_trigger('x\n</think>\n\nThe answer is $\\boxed', 'answer'))
        self.assertIsNone(p.on_trigger('x\n</think>\n\nso 2 + 3 =', 'answer'))
        # inside a box in the thinking, no put either: an `=` there is the model's
        self.assertIsNone(p.on_trigger('so $\\boxed{2 + 3 =', 'think'))
        # no fixed computation: no offer
        q = Planner(roll(), PIECES, close_ids=dict(think_close=SPECIAL['</think>']))
        q.rollout.arm.steer_close = True
        self.assertIsNone(q.on_trigger('Let me think.\n', 'think'))

    def test_the_shim_steps_are_recorded(self):
        r = roll()
        self.svc.register('a#0#0', r, Planner(r, PIECES))
        self.shim.open('a#0#0', 0, PROMPT)
        self.shim.toks(0, 'so 18 + 3 =')
        m = self.shim.ask(0, 1)
        self.assertEqual((m['mode'], m['cand']), ('force', [20, 0.95]))
        self.shim.send(t='did', slot=0, seq=1, node=0, kind='raise')
        self.shim.send(t='did', slot=0, seq=1, node=1, kind='force')
        self.shim.ask(0, 2)   # a round trip: the did lines were read before it
        ev = [e for e in r.events if e['kind'] == 'steered value'][0]
        self.assertEqual(ev['kinds'], ['raise', 'force'])
        self.assertEqual((self.svc.stats()['raise_steps'], self.svc.stats()['force_steps']), (1, 1))

    def test_a_value_after_equals(self):
        r = roll()
        self.svc.register('a#0#0', r, Planner(r, PIECES))
        self.shim.open('a#0#0', 0, PROMPT)
        self.assertIsNone(self.shim.ask(0, 0)['dag'])          # not a fixed computation: no line at the start
        self.shim.toks(0, 'So $3 \\times 4 =')
        m = self.shim.ask(0, 1)
        self.assertEqual(spell(m['dag']), ' 12')
        self.assertTrue(set(m['after_ban']) >= set(IDS.digit_start))
        self.shim.toks(0, ' 12')
        self.shim.ask(0, 2)                                   # a reply: every token before it was read
        self.assertEqual(self.svc.stats()['steered'], 1)
        ev = [e for e in r.events if e['kind'] == 'steered value']
        self.assertEqual((ev[0]['value'], ev[0]['done']), ('12', True))

    def test_two_answers_of_one_question_keep_their_own_plans(self):
        r0, r1 = roll(), roll()
        self.svc.register('a#0#0', r0, Planner(r0, PIECES))
        self.svc.register('a#1#0', r1, Planner(r1, PIECES))
        self.shim.open('a#0#0', 0, PROMPT)
        self.shim.open('a#1#0', 1, PROMPT)
        self.shim.toks(0, '$2+2 =')
        self.shim.toks(1, '$5+5 =')
        self.assertEqual(spell(self.shim.ask(1, 1)['dag']), ' 10')
        self.assertEqual(spell(self.shim.ask(0, 1)['dag']), ' 4')

    def test_a_request_that_ends_inside_a_value_goes_on_from_where_it_stopped(self):
        r = roll()
        self.svc.register('a#0#0', r, Planner(r, PIECES))
        self.shim.open('a#0#0', 0, PROMPT)
        self.shim.toks(0, '$3 \\times 4 =')
        self.shim.ask(0, 1)
        self.shim.toks(0, ' 1')                                # the request ends here
        r.out = TOK.encode('$3 \\times 4 = 1')                 # the driver takes the reply
        self.svc.register('a#0#1', r, Planner(r, PIECES))
        self.shim.open('a#0#1', 0, PROMPT + r.out)
        self.assertEqual(spell(self.shim.ask(0, 0)['dag']), '2')   # the rest of the value, not the value again

    def test_an_ask_read_after_the_driver_took_the_reply(self):
        # the request's last token is '=': the shim asks, the server finishes, and the driver may take the reply before the
        # service reads that ask; the plan must still be read on this request's text, placed where the value starts
        r = roll()
        self.svc.register('a#0#0', r, Planner(r, PIECES))
        self.shim.open('a#0#0', 0, PROMPT)
        self.shim.toks(0, '$3 \\times 4 =')
        r.out = TOK.encode('$3 \\times 4 =')                   # the driver took the reply first
        self.assertEqual(spell(self.shim.ask(0, 1)['dag']), ' 12')
        ev = [e for e in r.events if e['kind'] == 'steered value']
        self.assertEqual(ev[0]['at'], len(r.out))
        self.svc.register('a#0#1', r, Planner(r, PIECES))
        self.shim.open('a#0#1', 0, PROMPT + r.out)
        self.assertEqual(spell(self.shim.ask(0, 0)['dag']), ' 12')   # the next request writes it from its start

    def test_an_open_read_after_the_driver_took_the_reply(self):
        # 2026-12-02 (suite on c553a21 under load: 26 != 13): the reader may lag a whole request, so it reads the request's `open` only
        # after the driver took the reply; the request's base must be the answer's length at register, not at that late read. Forced
        # here with no sleep: the service's lock is held until the driver took the reply, so the reader's `open` cannot finish before it.
        r = roll()
        self.svc.register('a#0#0', r, Planner(r, PIECES))
        with self.svc.lock:
            self.shim.open('a#0#0', 0, PROMPT)
            self.shim.toks(0, '$3 \\times 4 =')
            r.out = TOK.encode('$3 \\times 4 =')               # the driver took the reply before the reader read the open
        self.assertEqual(spell(self.shim.ask(0, 1)['dag']), ' 12')
        ev = [e for e in r.events if e['kind'] == 'steered value']
        self.assertEqual(ev[0]['at'], len(r.out))               # the value's place in the answer, not the request counted twice
        self.assertEqual(self.svc.live_tail(r), (0, TOK.encode('$3 \\times 4 =')))
        self.svc.register('a#0#1', r, Planner(r, PIECES))
        self.shim.open('a#0#1', 0, PROMPT + r.out)
        self.assertEqual(spell(self.shim.ask(0, 0)['dag']), ' 12')   # placed where the value starts: the next request writes it

    def _cut_inside_a_value(self, out_after):
        r = roll()
        self.svc.register('a#0#0', r, Planner(r, PIECES))
        self.shim.open('a#0#0', 0, PROMPT)
        pre = 'Some long reasoning first, then $3 \\times 4 ='
        self.shim.toks(0, pre)
        m = self.shim.ask(0, 1)
        t0 = min(m['dag']['edges'][0])[0]
        self.shim.send(t='tok', slot=0, id=t0)
        self.shim.ask(0, 2)                                    # every token before it was read
        r.out = out_after(pre, t0)
        return r

    def test_no_resume_after_the_thinking_closed(self):
        # the driver cut the text back past the value and closed the thinking: the rest of the value must never be steered
        r = self._cut_inside_a_value(lambda pre, t0: TOK.encode('Some') + [SPECIAL['</think>']])
        r.phase = 'answer'
        self.svc.register('a#0#1', r, Planner(r, PIECES))
        self.shim.open('a#0#1', 1, PROMPT + r.out)
        self.assertIsNone(self.shim.ask(1, 0)['dag'])
        ev = [e for e in r.events if e['kind'] == 'steered value']
        self.assertTrue(all(e.get('dropped') for e in ev))      # every plan of it ended as dropped, none left open

    def test_no_resume_when_the_text_before_the_value_changed(self):
        # cut back and rewritten (a loop close in the thinking): the value's place is gone
        r = self._cut_inside_a_value(lambda pre, t0: TOK.encode('Some long reasoning first, then $3 \\times 5 =') + [t0])
        self.svc.register('a#0#1', r, Planner(r, PIECES))
        self.shim.open('a#0#1', 1, PROMPT + r.out)
        self.assertIsNone(self.shim.ask(1, 0)['dag'])

    def test_an_event_names_its_slot_and_seq(self):
        # gate 3 joins the shim's missed asks (llama.log, by slot and seq) to tell a value the model wrote itself
        r = roll()
        self.svc.register('a#0#0', r, Planner(r, PIECES))
        self.shim.open('a#0#0', 5, PROMPT)
        self.shim.toks(5, 'So $3 \\times 4 =')
        self.shim.ask(5, 3)
        ev = [e for e in r.events if e['kind'] == 'steered value']
        self.assertEqual((ev[0]['slot'], ev[0]['seq']), (5, 3))

    def test_the_fixed_question_line_at_the_start_only(self):
        r = roll(question='What is 2*240?')
        self.svc.register('b#0#0', r, Planner(r, PIECES))
        self.shim.open('b#0#0', 0, PROMPT)
        self.assertEqual(spell(self.shim.ask(0, 0)['dag']), '2*240 = 480\n')
        r.out = TOK.encode('2*240 = 480\nSo')
        self.svc.register('b#0#1', r, Planner(r, PIECES))
        self.shim.open('b#0#1', 0, PROMPT + r.out)
        self.assertIsNone(self.shim.ask(0, 0)['dag'])

    def test_a_pending_plan_is_steered_at_the_next_request(self):
        r = roll(out='So x\n')
        r.steer_queue.append(('The question writes: $2*240$.\n', 'question quote', '2*240', '2*240'))
        self.svc.register('c#0#1', r, Planner(r, PIECES))
        self.shim.open('c#0#1', 0, PROMPT + r.out)
        self.assertEqual(spell(self.shim.ask(0, 0)['dag']), 'The question writes: $2*240$.\n')
        ev = [e for e in r.events if e['kind'] == 'steered value']
        self.assertEqual((ev[0]['what'], ev[0]['at']), ('question quote', len(r.out)))

    def test_nothing_after_the_thinking_closed(self):
        for i, think_only in enumerate((True, False)):   # either way (the developer, 2026-11-29)
            r = roll()
            r.arm.think_only = think_only
            self.svc.register(f'{i}#0#0', r, Planner(r, PIECES))
            self.shim.open(f'{i}#0#0', i, PROMPT)
            self.shim.toks(i, 'ok</think>$3 \\times 4 =')
            self.assertIsNone(self.shim.ask(i, 1)['dag'])

    def test_an_unknown_slot_gets_no_plan(self):
        self.assertIsNone(self.shim.ask(7, 1)['dag'])


class SlowStream:
    """A stream whose readers take `delay` seconds a token (a line end's readers, a rebuild after a cut: up to 0.55 s measured)."""
    detectors = ()   # the service reads their watch ids at each open

    def __init__(self, delay):
        self.delay, self.tokens, self.rebuilds = delay, [], 0

    def open(self, tokens, floor=0):
        self.tokens = list(tokens)

    def push(self, token):
        import time
        time.sleep(self.delay)
        self.tokens.append(token)
        return []

    def stats(self):
        return dict(held={}, fires={}, rebuilds=self.rebuilds)


class NoAnswerWaitsOnAnother(unittest.TestCase):
    """2026-11-25: the reader answered every ask after the stream work of every token before it, of every answer, so one answer's
    slow readers held the others' plans past the shim's 50 ms (22 of 4,191 asks with 8 in flight on the L4, two closing lines).
    Each answer's streams and trigger asks now run on its own worker; seq 0 runs on the reader at once."""

    def setUp(self):
        self.svc = ChannelService(triggers=IDS.equals, think_close=SPECIAL['</think>'], pieces=PIECES, tokenizer=TOK)
        self.slow = {}
        self.svc.enable_streams(lambda r: self.slow.setdefault(id(r), SlowStream(0.3 if r.row['id'] == 'slow' else 0.0)))
        self.shim = Shim(self.svc.start())
        self.shim.recv()

    def tearDown(self):
        self.shim.s.close()
        self.svc.stop()

    def _roll(self, rid, question='Find x.'):
        r = roll(question)
        r.row = dict(r.row, id=rid)
        return r

    def test_seq_0_and_another_answer_s_trigger_do_not_wait(self):
        import time
        a = self._roll('slow')
        self.svc.register('a#0#0', a, Planner(a, PIECES))
        self.shim.open('a#0#0', 0, PROMPT)
        self.shim.toks(0, 'one two')                        # 0.3 s a token on a's worker: over a second in all
        b = self._roll('fast', question='What is 2*240?')
        self.svc.register('b#0#0', b, Planner(b, PIECES))
        t0 = time.perf_counter()
        self.shim.open('b#0#0', 1, PROMPT)
        first = self.shim.ask(1, 0)                         # the question line, at once
        self.assertLess(time.perf_counter() - t0, 0.5)
        self.assertIsNotNone(first['dag'])
        self.shim.toks(1, '2*240 = 480\nSo 3*4 =')
        t0 = time.perf_counter()
        self.assertIsNotNone(self.shim.ask(1, 1)['dag'])   # b's trigger: b's own worker, not behind a's readers
        self.assertLess(time.perf_counter() - t0, 0.5)
        self.assertIsNone(self.svc.take_action(a))         # waits for a's worker: every token read
        self.assertEqual(len(self.slow[id(a)].tokens), len(TOK.encode('one two')))


class FirstPlanAtRegister(unittest.TestCase):
    """A request's seq 0 plan is made when the driver registers it (before the request is posted), so the reader only sends it."""

    def setUp(self):
        self.svc = ChannelService(triggers=IDS.equals, think_close=SPECIAL['</think>'], pieces=PIECES, tokenizer=TOK)
        self.shim = Shim(self.svc.start())
        self.shim.recv()

    def tearDown(self):
        self.shim.s.close()
        self.svc.stop()

    def test_made_at_register_not_at_the_ask(self):
        calls = []

        class Counting(Planner):
            def at_start(self, question):
                calls.append(question)
                return super().at_start(question)
        r = roll('What is 2*240?')
        self.svc.register('a#0#0', r, Counting(r, PIECES))
        self.assertEqual(len(calls), 1)                      # made here, on the driver's thread
        self.shim.open('a#0#0', 0, PROMPT)
        self.assertIsNotNone(self.shim.ask(0, 0)['dag'])
        self.assertEqual(len(calls), 1)                      # not again at the ask

    def test_a_value_in_progress_goes_first_and_the_queued_line_waits(self):
        r = roll('Find x.')
        p = Planner(r, PIECES)
        self.svc.register('a#0#0', r, p)
        self.shim.open('a#0#0', 0, PROMPT)
        self.shim.toks(0, 'So 3*4 =')
        dag = self.shim.ask(0, 1)['dag']                      # the value 12 is planned at the `=`
        full = spell(dag)
        first, _ = min(dag['edges'][0])
        self.shim.send(t='tok', slot=0, id=first)             # the request ends inside it, after the value's first token
        import time
        for _ in range(200):                                  # the reader has read it (no ask: the shim asks only after a trigger)
            if self.svc.answers[id(r)].node:
                break
            time.sleep(0.01)
        r.out = TOK.encode('So 3*4 =') + [first]
        line = ('Quote.\n', 'question quote', 'q', 'q')
        r.steer_queue.append(line)
        self.svc.register('a#0#1', r, p)                      # the queued line is planned here, before the resume is known
        self.shim.open('a#0#1', 1, PROMPT + r.out)
        rest = spell(self.shim.ask(1, 0)['dag'])
        self.assertEqual(rest, full[len(PIECES[first]):])     # the rest of the value first
        self.assertEqual(r.steer_queue, [line])               # the line waits for the next request, as before


class ServiceErrors(unittest.TestCase):
    """A planner that raises used to end the connection, and every later request of the run went unsteered; the report showed
    nothing of it: now the report's channel counts `service errors` and the traceback goes to stderr. Since asks at triggers run on
    each answer's worker (2026-11-25), a raise skips that ask (no plan is sent: the shim's wait runs out, as for a late plan) and
    the connection goes on serving every answer."""
    def test_a_raising_planner_is_counted_and_printed(self):
        import contextlib
        import io

        class Raises(Planner):
            def on_trigger(self, text, phase):
                raise KeyError('boom')
        svc = ChannelService(triggers=IDS.equals, think_close=SPECIAL['</think>'], pieces=PIECES, tokenizer=TOK)
        port = svc.start()
        err = io.StringIO()
        try:
            with contextlib.redirect_stderr(err):
                shim = Shim(port)
                shim.recv()
                r = roll()
                svc.register('a#0#0', r, Raises(r, PIECES))
                shim.open('a#0#0', 0, PROMPT)
                shim.toks(0, 'So $3 \\times 4 =')
                shim.send(t='ask', slot=0, seq=1)
                import time
                for _ in range(200):                          # the answer's worker has handled the ask: it raised
                    if svc.stats().get('service errors'):
                        break
                    time.sleep(0.01)
                r2 = roll()
                svc.register('b#0#0', r2, Planner(r2, PIECES))
                shim.open('b#0#0', 1, PROMPT)
                self.assertEqual(shim.ask(1, 0)['t'], 'plan')   # the connection still serves (no plan for slot 0 seq 1 was sent)
                shim.s.close()
        finally:
            svc.stop()
        self.assertEqual(svc.stats().get('service errors'), 1)
        self.assertIn("KeyError: 'boom'", err.getvalue())

    def test_no_errors_no_key(self):
        svc = ChannelService(triggers=IDS.equals, think_close=SPECIAL['</think>'], pieces=PIECES, tokenizer=TOK)
        self.assertNotIn('service errors', svc.stats())


class LiveTail(unittest.TestCase):
    """2026-11-26: an answer cut at about 70,000 tokens left no text, because one request (a line of repeating digits has no stop
    word) never came back to the driver; the service holds every token the shim streamed, so a snapshot can read them."""

    def setUp(self):
        self.svc = ChannelService(triggers=IDS.equals, think_close=SPECIAL['</think>'], pieces=PIECES, tokenizer=TOK)
        self.slow = {}
        self.svc.enable_streams(lambda r: self.slow.setdefault(id(r), SlowStream(0.0)))
        self.shim = Shim(self.svc.start())
        self.shim.recv()

    def tearDown(self):
        self.shim.s.close()
        self.svc.stop()

    def test_the_request_in_flight_s_tokens(self):
        r = roll(out='ab')
        self.assertIsNone(self.svc.live_tail(r))                  # nothing opened yet
        self.svc.register('a#0#0', r, Planner(r, PIECES))
        self.shim.open('a#0#0', 0, PROMPT)
        self.shim.toks(0, 'xyz')
        self.shim.ask(0, 0)                                       # a reply: every token before it was read
        base, new = self.svc.live_tail(r)
        self.assertEqual((base, TOK.decode(new)), (2, 'xyz'))
        r.out += TOK.encode('xyz\n')                              # the driver took the reply; the next request opens
        self.svc.register('a#0#1', r, Planner(r, PIECES))
        self.shim.open('a#0#1', 1, PROMPT)
        self.shim.toks(1, 'q')
        self.shim.ask(1, 0)
        base, new = self.svc.live_tail(r)
        self.assertEqual((base, TOK.decode(new)), (6, 'q'))        # the latest request only

    def test_stream_stats_without_the_wait_counts_no_late_sync(self):
        r = roll()
        self.svc.register('a#0#0', r, Planner(r, PIECES))
        self.shim.open('a#0#0', 0, PROMPT)
        self.shim.toks(0, 'one')
        self.shim.ask(0, 0)
        self.svc.workers[id(r)].sync = lambda timeout=None: False   # a worker that would hang
        self.svc.stream_stats(sync=False)
        self.assertNotIn('stream sync late', self.svc.stats())
        self.svc.stream_stats()
        self.assertEqual(self.svc.stats()['stream sync late'], 1)


if __name__ == '__main__':
    unittest.main()
