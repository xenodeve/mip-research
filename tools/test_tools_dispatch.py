"""MIP-Tools TL1 (docs/plans/2026-12-02-modules-master-plan.md, "TL. MIP-Tools / MCP Adapter"): the dispatcher that answers a row's own
tools (`lookup`, `calc`) and the parser of the model's call against a tool's schema (tools/igc/tool_dispatch.py), and its routing in
tir4b. CPU only. The oracle of `calc` is Python's `fractions`, computed here apart from the code under test; the register is invented.

  python -m unittest tools.test_tools_dispatch
  MIP_TOK=<the 4B's tokenizer folder> also runs the grammar read from the real chat template and the end-to-end run against
  scripts/pc/fake_llama_server.py."""
import json
import os
import socket
import subprocess
import sys
import time
import unittest
import urllib.request
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.igc import tir4b, tool_dispatch as td   # noqa: E402
from tools.igc.suite_score import tool_calls as scorer_calls   # noqa: E402
from tools.test_igc_tir4b import Kernel, SPECIAL, Tok, play   # noqa: E402

# The call as the 4B's chat template renders it for sentinels (C:/Users/xenod/mip-work/q4b-hf/chat_template.jinja, lines 105-127, read
# 2026-12-02); test data standing in for the template, checked against the real one in RealTemplate when MIP_TOK is set.
QWEN_CALL = ('<tool_call>\n<function={N}>\n<parameter={K1}>\n{V1}\n</parameter>\n<parameter={K2}>\n{V2}\n</parameter>\n'
             '</function>\n</tool_call>')
QWEN_CALL0 = '<tool_call>\n<function={N}>\n</function>\n</tool_call>'

TOOLS = [
    {'type': 'function', 'function': {
        'name': 'lookup', 'description': 'Return one field of one entry of the register.',
        'parameters': {'type': 'object', 'properties': {
            'harbour': {'type': 'string'}, 'field': {'type': 'string', 'enum': ['berths', 'staff']}},
            'required': ['harbour', 'field']}}},
    {'type': 'function', 'function': {
        'name': 'calc', 'description': 'Evaluate an arithmetic expression exactly.',
        'parameters': {'type': 'object', 'properties': {'expression': {'type': 'string'}}, 'required': ['expression']}}},
]
REGISTER = {'Zorvik': {'berths': 117, 'staff': 43}, 'Quelmouth': {'berths': 902, 'staff': 7}}   # invented
COUNT_TOOL = {'type': 'function', 'function': {   # an invented schema with a value that is not a string (B1's are all strings)
    'name': 'repeat', 'description': 'x', 'parameters': {'type': 'object', 'properties': {'times': {'type': 'integer'}},
                                                          'required': ['times']}}}


def call(name, **args):
    return '<tool_call>\n<function=%s>\n%s</function>\n</tool_call>' % (
        name, ''.join('<parameter=%s>\n%s\n</parameter>\n' % (k, v) for k, v in args.items()))


def grammar():
    return td.grammar_from_render(QWEN_CALL.format(**td.SENTINELS), QWEN_CALL0.format(**td.SENTINELS))


class ToolTok(Tok):
    """The test tokenizer with a chat template that renders an assistant's tool calls as the 4B's does (only what call_grammar asks)."""
    def apply_chat_template(self, messages, tokenize=False, **kw):
        out = ''
        for m in messages:
            out += '<|im_start|>%s\n%s' % (m['role'], m.get('content') or '')
            for c in m.get('tool_calls') or ():
                f = c['function']
                out += '<tool_call>\n<function=%s>\n' % f['name']
                out += ''.join('<parameter=%s>\n%s\n</parameter>\n' % (k, v) for k, v in f['arguments'].items())
                out += '</function>\n</tool_call>'
            out += '<|im_end|>\n'
        return out


TTOK = ToolTok()
IDS = tir4b.Ids(Tok(), [6])   # the plain test tokenizer: its ids are the same, and it reads no thinking mark from a template
ROW = dict(id='tl1-1', suite='arith', question='q', answer='42', tools=TOOLS, register=REGISTER)


class Grammar(unittest.TestCase):
    def test_read_from_the_render(self):
        g = grammar()
        self.assertEqual((g.open, g.name_close, g.param_open, g.key_close, g.value_close, g.end),
                         ('<tool_call>\n<function=', '>', '\n<parameter=', '>\n', '\n</parameter>', '\n</function>\n</tool_call>'))
        self.assertEqual((g.open_mark, g.close_mark), ('<tool_call>', '</tool_call>'))

    def test_from_a_tokenizer_template(self):
        self.assertEqual(td.call_grammar(TTOK), grammar())

    def test_a_template_that_renders_no_call(self):
        class NoCalls(Tok):
            def apply_chat_template(self, messages, tokenize=False, **kw):
                return ''.join('<|im_start|>%s\n%s<|im_end|>\n' % (m['role'], m.get('content') or '') for m in messages)
        self.assertIsNone(td.call_grammar(NoCalls()))
        self.assertIsNone(td.call_grammar(Tok()))   # no chat template at all


class Parse(unittest.TestCase):
    def setUp(self):
        self.g = grammar()

    def test_valid(self):
        self.assertEqual(td.parse_call(call('lookup', harbour='Zorvik', field='berths'), self.g),
                         ('lookup', {'harbour': 'Zorvik', 'field': 'berths'}))

    def test_a_value_on_many_lines_keeps_its_inner_lines(self):
        self.assertEqual(td.parse_call(call('calc', expression='(1 +\n2)'), self.g), ('calc', {'expression': '(1 +\n2)'}))

    def test_the_json_form_does_not_parse(self):
        with self.assertRaises(td.CallError):
            td.parse_call('<tool_call>\n{"name": "calc", "arguments": {"expression": "1+1"}}\n</tool_call>', self.g)

    def test_unclosed_stray_and_twice(self):
        for bad in ('<tool_call>\n<function=calc>\n<parameter=expression>\n1\n</parameter>\n',
                    '<tool_call>\n<function=calc>\nhello\n<parameter=expression>\n1\n</parameter>\n</function>\n</tool_call>',
                    call('calc', expression='1').replace('</function>', '<parameter=expression>\n2\n</parameter>\n</function>'),
                    '<tool_call>\n<function=>\n</function>\n</tool_call>'):
            with self.assertRaises(td.CallError, msg=bad):
                td.parse_call(bad, self.g)

    def test_two_calls(self):
        text = 'a ' + call('lookup', harbour='Zorvik', field='staff') + ' b ' + call('calc', expression='43*2') + ' c'
        got = td.parse_calls(text, self.g)
        self.assertEqual([c[:2] for c in got], [('lookup', {'harbour': 'Zorvik', 'field': 'staff'}), ('calc', {'expression': '43*2'})])

    def test_agrees_with_the_scorer_on_what_is_malformed(self):
        # TL3's F3 count and the suite `tool_call` score must not part on which call parses
        texts = [call('lookup', harbour='Zorvik', field='berths'), call('calc', expression='1 + 2'), call('noargs'),
                 '<tool_call>\n{"name": "calc", "arguments": {}}\n</tool_call>',
                 '<tool_call>\n<function=calc>\n<parameter=expression>\n1\n</parameter>\n',
                 '<tool_call>\n<function=calc>\nhello\n<parameter=expression>\n1\n</parameter>\n</function>\n</tool_call>',
                 call('calc', expression='1').replace('</function>', '<parameter=expression>\n2\n</parameter>\n</function>')]
        for t in texts:
            mine = td.parse_calls(t, self.g)
            ok_mine = bool(mine) and all(c[2] is None for c in mine)
            self.assertEqual(ok_mine, scorer_calls(t) is not None, t)


class Validate(unittest.TestCase):
    def setUp(self):
        self.d = td.Dispatcher(TOOLS + [COUNT_TOOL], {'register': REGISTER}, grammar())

    def answer(self, text):
        return self.d.answer(text)

    def test_wrong_key_is_malformed(self):
        a = self.answer(call('lookup', harbour='Zorvik', feld='berths'))
        self.assertEqual((a['kind'], a['tool']), ('malformed', 'lookup'))
        self.assertIn("'field' is a required property", a['reply'])

    def test_a_value_outside_the_enum_is_malformed(self):
        a = self.answer(call('lookup', harbour='Zorvik', field='depth'))
        self.assertEqual(a['kind'], 'malformed')

    def test_wrong_type(self):
        self.assertEqual(self.answer(call('repeat', times='abc'))['kind'], 'malformed')
        self.assertEqual(self.answer(call('repeat', times='"3"'))['kind'], 'malformed')   # a JSON string is not an integer
        ok = self.d.check(*td.parse_call(call('repeat', times='3'), grammar())[:2])
        self.assertEqual(ok, {'times': 3})   # read as JSON where the schema's type is not a string

    def test_unknown_tool(self):
        a = self.answer(call('python', code='print(1)'))
        self.assertEqual((a['kind'], a['tool'], a['reply']), ('malformed', 'python', 'unknown tool: python'))

    def test_bad_text(self):
        a = self.answer('<tool_call>\n{"name": "calc"}\n</tool_call>')
        self.assertEqual((a['kind'], a['tool'], a['reply']), ('malformed', None, 'the call does not parse'))

    def test_replies_are_plain(self):
        # the reply of a tool the model called is the tool's turn and stays plain (AGENTS.md, rule of voice): no second person, no advice
        for t in (call('lookup', harbour='Zorvik', feld='x'), call('nope'), 'garbage</tool_call>', call('calc', expression='1/0'),
                  call('lookup', harbour='Nowhere', field='staff')):
            reply = self.answer(t)['reply'].lower()
            for word in ('you', 'try', 'should', 'please', 'note', 'mip', 'system'):
                self.assertNotRegex(reply, r'\b%s\b' % word, t)


class Calc(unittest.TestCase):
    def test_against_fractions(self):
        cases = {   # expression: the oracle, written with fractions here, not read by the code under test
            '12 * 34 + 5 * 6': Fraction(12 * 34 + 5 * 6),
            '7/3 + 5/4 - 11/6': Fraction(7, 3) + Fraction(5, 4) - Fraction(11, 6),
            '(2 + 3) * (4 - 9) / 10': Fraction((2 + 3) * (4 - 9), 10),
            '-8 / -12': Fraction(-8, -12),
            '987654321987654321 * 123456789': Fraction(987654321987654321 * 123456789),
            '1/3 + 1/3 + 1/3': Fraction(1),
            '+5 - -2': Fraction(7),
        }
        for e, want in cases.items():
            self.assertEqual(td.calc_value(e), want, e)
            self.assertEqual(td.calc(e), str(want.numerator) if want.denominator == 1 else '%d/%d' % (want.numerator, want.denominator))

    def test_refused(self):
        for e in ('2 ** 10', '1.5 + 1', 'True + 1', 'x + 1', '__import__("os")', '1/0', '', '1 +', '[1]', '3 % 2', '7 // 2',
                  '1+' * 5000 + '1', '(' * 300 + '1' + ')' * 300, '9' * 3000 + '*' + '9' * 3000):
            with self.assertRaises(td.ToolError, msg=e):
                td.calc(e)


class Lookup(unittest.TestCase):
    def setUp(self):
        self.d = td.Dispatcher(TOOLS, {'register': REGISTER}, grammar())

    def test_a_field(self):
        a = self.d.answer(call('lookup', harbour='Quelmouth', field='staff'))
        self.assertEqual((a['kind'], a['reply'], a['arguments']), ('ok', '7', {'harbour': 'Quelmouth', 'field': 'staff'}))

    def test_no_entry_is_the_tools_miss_not_malformed(self):
        a = self.d.answer(call('lookup', harbour='Nowhere', field='staff'))
        self.assertEqual((a['kind'], a['reply']), ('tool error', 'no entry: Nowhere'))

    def test_calc_through_the_dispatcher(self):
        a = self.d.answer(call('calc', expression='117 + 902'))
        self.assertEqual((a['kind'], a['reply']), ('ok', str(117 + 902)))


class Rows(unittest.TestCase):
    def write(self, rows, extra=None):
        import tempfile
        d = Path(tempfile.mkdtemp())
        for name, data in (extra or {}).items():
            (d / name).write_text(json.dumps(data), encoding='utf-8')
        p = d / 'rows.jsonl'
        p.write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
        return p

    def test_known_tools_pass_with_and_without_native_tool(self):
        p = self.write([ROW])
        self.assertEqual(tir4b.run_rows(p, True)[0]['register'], REGISTER)
        self.assertEqual(tir4b.run_rows(p, False)[0]['register'], REGISTER)

    def test_a_register_by_path_beside_the_rows(self):
        p = self.write([dict(ROW, register='register.json')], {'register.json': REGISTER})
        self.assertEqual(tir4b.run_rows(p, False)[0]['register'], REGISTER)

    def test_refused(self):
        other = {'type': 'function', 'function': {'name': 'get_weather', 'parameters': {'type': 'object', 'properties': {}}}}
        py = {'type': 'function', 'function': {'name': 'python', 'parameters': {'type': 'object', 'properties': {}}}}
        bad_schema = {'type': 'function', 'function': {'name': 'calc', 'parameters': {'type': 'objekt'}}}
        for row, native in ((dict(ROW, tools=[other]), True),            # an unknown tool under --native-tool, as before
                            (dict(ROW, tools=TOOLS + [other]), False),   # known and unknown together: no route for the unknown one
                            (dict(ROW, tools=[py]), True),               # the row's own `python` beside the arm's: an ambiguous route
                            (dict(ROW, tools=TOOLS + [py]), False),      # the same, known tools beside it
                            (dict(ROW, register=None), False),           # lookup with no register
                            (dict(ROW, tools=[bad_schema]), False)):     # a schema jsonschema refuses, before any answer
            with self.assertRaises(SystemExit, msg=row['tools']):
                tir4b.run_rows(self.write([row]), native)

    def test_a_tool_call_row_is_never_dispatched(self):
        # suite `tool_call` scores the call itself (TL8, BFCL): a tool named `calc` or `lookup` there is rendered and not answered
        rows = tir4b.run_rows(self.write([dict(id='c', suite='tool_call', question='q', answer=[], tools=TOOLS)]), False)
        self.assertFalse(td.dispatched(rows[0]))
        self.assertIsNone(tir4b.Rollout(rows[0], 0, [1, 2, 3], tir4b.Arm(), IDS, TTOK, seed=1).tools)

    def test_an_unknown_tool_without_native_tool_is_unchanged(self):
        # the tool_call suite: the tools are rendered, the call is the answer, nothing answers it (as before TL1)
        other = {'type': 'function', 'function': {'name': 'get_weather', 'parameters': {'type': 'object', 'properties': {}}}}
        row = tir4b.run_rows(self.write([dict(id='w', suite='tool_call', question='q', answer=[], tools=[other])]), False)[0]
        r = tir4b.Rollout(row, 0, [1, 2, 3], tir4b.Arm(), IDS, TTOK, seed=1)
        self.assertIsNone(r.tools)


def rollout(row=ROW, **arm):
    return tir4b.Rollout(row, 0, [1, 2, 3], tir4b.Arm(**arm), IDS, TTOK, seed=1)


class Routing(unittest.TestCase):
    def test_a_lookup_call_in_the_thinking_is_answered_inline(self):
        r = rollout()
        k = Kernel([])
        c = call('lookup', harbour='Zorvik', field='berths')
        play(r, 'hm ' + c + 'so 117</think>\n\n\\boxed{117}<|im_end|>', k)
        self.assertEqual(k.ran, [])
        self.assertIn(c + '\n<tool_response>\n117\n</tool_response>\nso 117</think>', r.text())
        rec = r.record(lambda *_: True)
        self.assertEqual(rec['runs'], 0)
        t = rec['tool_calls']
        self.assertEqual((t['calls'], t['by_tool'], t['by_place'], t['malformed'], t['tool_errors']),
                         (1, {'lookup': 1}, {'think': 1, 'reply': 0}, 0, 0))
        self.assertEqual(t['log'], [dict(tool='lookup', place='think', kind='ok', arguments={'harbour': 'Zorvik', 'field': 'berths'},
                                         result='117')])

    def test_a_calc_call_in_the_reply_gets_a_tool_turn(self):
        r = rollout()
        c = call('calc', expression='117 * 2')
        play(r, 'plan</think>\n\n' + c + 'it is 234</think>\n\n\\boxed{234}<|im_end|>', Kernel([]))
        self.assertEqual(r.text(), 'plan</think>\n\n' + c + '<|im_end|>\n<|im_start|>user\n<tool_response>\n234\n</tool_response><|im_end|>\n'
                         '<|im_start|>assistant\n<think>\nit is 234</think>\n\n\\boxed{234}<|im_end|>')
        self.assertEqual(r.finish, 'stop')
        t = r.record(lambda *_: True)['tool_calls']
        self.assertEqual((t['by_place'], t['log'][0]['result']), ({'think': 0, 'reply': 1}, '234'))

    def test_an_end_of_turn_in_the_new_thinking_is_closed(self):
        # as after a python call (`elif self.runs:` in take): a reply call reopened a thinking that must not end the turn unanswered
        r = rollout()
        play(r, 'plan</think>\n\n' + call('calc', expression='2*3') + 'six<|im_end|>\\boxed{6}<|im_end|>', Kernel([]))
        self.assertIn('end of turn in thinking, closed it', [e['kind'] for e in r.events])

    def test_malformed_calls_are_answered_plainly_and_counted(self):
        r = rollout()
        play(r, 'a ' + call('lookup', harbour='Zorvik') + ' b ' + '<tool_call>\n{"name": "calc"}\n</tool_call>' + ' c ' +
             call('lookup', harbour='Nowhere', field='staff') + '</think>\n\n1<|im_end|>', Kernel([]))
        t = r.record(lambda *_: True)['tool_calls']
        self.assertEqual((t['calls'], t['malformed'], t['unparsed'], t['tool_errors'], t['by_tool']), (3, 2, 1, 1, {'lookup': 2}))
        self.assertIn('<tool_response>\nthe call does not parse\n</tool_response>', r.text())
        self.assertEqual([x['kind'] for x in t['log']], ['malformed', 'malformed', 'tool error'])

    def test_an_unclosed_call_is_counted(self):
        r = rollout()
        play(r, 'a <tool_call>\n<function=calc>\n</think>\n\n1<|im_end|>', Kernel([]))
        self.assertEqual(r.record(lambda *_: True)['tool_calls']['unclosed'], 1)

    def test_python_under_native_tool_keeps_its_route(self):
        # a row with B1's tools under --native-tool: `python` goes to the kernel exactly as before, `lookup` never does
        r = rollout(native_tool=True)
        k = Kernel([(True, '42')])
        py = '<tool_call>\n<function=python>\n<parameter=code>\nprint(6*7)\n</parameter>\n</function>\n</tool_call>'
        play(r, 'x ' + py + ' y ' + call('lookup', harbour='Zorvik', field='staff') + '</think>\n\n42<|im_end|>', k)
        self.assertEqual(k.ran, ['print(6*7)'])
        rec = r.record(lambda *_: True)
        self.assertEqual((rec['runs_by_tool'], rec['tool_calls']['by_tool']), (1, {'lookup': 1}))
        self.assertIn('<tool_response>\n43\n</tool_response>', r.text())

    def test_python_with_no_native_tool_is_an_unknown_tool(self):
        r = rollout()
        k = Kernel([])
        play(r, 'x <tool_call>\n<function=python>\n<parameter=code>\nprint(1)\n</parameter>\n</function>\n</tool_call>'
             '</think>\n\n1<|im_end|>', k)
        self.assertEqual(k.ran, [])
        self.assertIn('unknown tool: python', r.text())

    def test_a_row_with_no_tools_records_nothing_new(self):
        r = rollout(dict(id='m', suite='arith', question='q', answer='1'))
        self.assertIsNone(r.tools)
        play(r, 'x</think>\n\n1<|im_end|>', Kernel([]))
        self.assertNotIn('tool_calls', r.record(lambda *_: True))


def play_ban(rollout, script, kernel):
    """`play` with a model that honours a ban: a request's tokens with a bias at or below tir4b.REPEAT_BAN_BIAS (the value this harness
    uses for a token that must not come) are not written at that step, the script's next token is (the model's second choice); a token
    the rollout cut off its text is offered again, as the fake server's cursor goes back when the prompt shrinks. Returns the requests
    that carried a bias, as (max tokens, bias)."""
    from tools.test_igc_tir4b import TOK as PTOK
    stream = PTOK.encode(script)
    asked = []
    while True:
        ask = rollout.request()
        if not ask:
            return asked
        most, stops = ask
        bias = rollout.bias() or {}
        if bias:
            asked.append((most, dict(bias)))
        banned = {t for t, v in bias.items() if v <= tir4b.REPEAT_BAN_BIAS}
        new = []
        while stream and len(new) < most:
            if stream[0] in banned:
                stream.pop(0)
                continue
            new.append(stream.pop(0))
            if new[-1] in stops:
                break
        if not new:
            new = [SPECIAL['<|im_end|>']]
        before = len(rollout.out)
        if rollout.take(new):
            rollout.run_pending(lambda: kernel)
        kept = len(rollout.out) - before
        if 0 <= kept < len(new) and new[-1] == rollout.tool_open_id:
            stream[:0] = new[kept:]   # cut by the rollout: offered again


class RepeatBan(unittest.TestCase):
    """--tool-repeat-ban (TL3's livelock, 2026-12-03; rescoped the same day to L18's one-step ban, ruled 2026-11-26): a call that
    repeats an earlier call exactly with the same reply arms the ban; the next time the model opens a call, that one step is banned
    (its opening token taken back and the step drawn again with the token at REPEAT_BAN_BIAS), then nothing is banned: a different
    call, or the same one, may follow at a later step. `--tool-repeat-ban rest` keeps the first form (banned for the rest of the
    answer). No text is put."""
    SAME = call('calc', expression='117 * 2')

    def run_script(self, script, **arm):
        r = rollout(**arm)
        asked = play_ban(r, script, Kernel([]))
        return r, asked

    def test_off_by_default_nothing_changes(self):
        r, asked = self.run_script('a</think>\n\n' + self.SAME * 3 + 'x</think>\n\n\\boxed{234}<|im_end|>')
        self.assertIsNone(r.repeat_ban)
        self.assertIsNone(r.bias())
        self.assertEqual(asked, [])
        self.assertNotIn('repeat_ban', r.record(lambda *_: True)['tool_calls'])

    def test_the_bare_flag_is_the_one_step_form(self):
        self.assertEqual(tir4b.Arm(tool_repeat_ban=True).tool_repeat_ban, 'step')
        self.assertEqual(tir4b.Arm(tool_repeat_ban='rest').tool_repeat_ban, 'rest')
        self.assertIsNone(tir4b.Arm().tool_repeat_ban)
        self.assertEqual(tir4b.parser().parse_args(['run', '--model', 'm', '--rows', 'r', '--out', 'o', '--tool-repeat-ban']).tool_repeat_ban, 'step')
        self.assertEqual(tir4b.parser().parse_args(['run', '--model', 'm', '--rows', 'r', '--out', 'o', '--tool-repeat-ban', 'rest']).tool_repeat_ban, 'rest')

    def test_one_step_at_the_next_opening_then_nothing(self):
        # the third round would open the same call: that one step is banned, the model's next choice (`d`) is written, no call follows
        script = ('a</think>\n\n' + self.SAME + 'b</think>\n\n' + self.SAME + 'c</think>\n\n<tool_call>d</think>\n\n'
                  '\\boxed{234}<|im_end|>')
        r, asked = self.run_script(script, tool_repeat_ban='step')
        self.assertEqual(r.text().count('<tool_call>'), 2)
        self.assertTrue(r.text().endswith('c</think>\n\nd</think>\n\n\\boxed{234}<|im_end|>'))
        self.assertEqual(asked, [(1, {r.tool_open_id: tir4b.REPEAT_BAN_BIAS})])   # one request, one token, the opening token alone
        self.assertIsNone(r.bias())   # one step only
        ev = [e for e in r.events if e['kind'] == 'tool repeat ban']
        self.assertEqual([(e['call'], e['tool'], e['token'], e['cut_tokens'], e['mode']) for e in ev],
                         [(1, 'calc', r.tool_open_id, 1, 'step')])
        self.assertEqual(ev[0]['chosen'], TTOK.encode('d')[0])   # the token the model wrote at the banned step
        rb = r.record(lambda *_: True)['tool_calls']['repeat_ban']
        self.assertEqual((rb['mode'], rb['call'], rb['arms'], rb['bans'], rb['calls_after']), ('step', 1, 1, 1, 0))
        self.assertEqual(tir4b.repeat_arm_indices(r.tool_log), [1])
        self.assertEqual(tir4b.repeat_ban_index(r.tool_log), 1)

    def test_while_armed_the_opening_token_ends_a_request(self):
        r = rollout(tool_repeat_ban='step')
        self.assertNotIn(r.tool_open_id, r.request()[1])
        r.repeat_ban = dict(mode='step', armed=True, call=1, tool='calc', arms=1, bans=0, calls_after=0, at=0)
        self.assertIn(r.tool_open_id, r.request()[1])
        self.assertIsNone(r.bias())   # armed, not yet at the step: nothing banned

    def test_an_opening_software_forced_is_never_handed_back(self):
        r = rollout(tool_repeat_ban='step')
        r.repeat_ban = dict(mode='step', armed=True, call=1, tool='calc', arms=1, bans=0, calls_after=0, at=0)
        r.events.append(dict(kind='tool open', at=len(r.out) + 1))   # --tool-open's opening, forced where the token lands
        r.take(TTOK.encode('x<tool_call>'))
        self.assertEqual(r.out[-1], r.tool_open_id)
        self.assertTrue(r.repeat_ban['armed'])
        self.assertFalse(r.ban_step)

    def test_a_different_call_after_the_step_goes_through(self):
        other = call('calc', expression='1 + 1')
        script = ('a</think>\n\n' + self.SAME + 'b</think>\n\n' + self.SAME + 'c</think>\n\n<tool_call>x</think>\n\n' + other
                  + 'd</think>\n\n\\boxed{2}<|im_end|>')
        r, asked = self.run_script(script, tool_repeat_ban='step')
        self.assertEqual([e['arguments'] for e in r.tool_log], [{'expression': '117 * 2'}] * 2 + [{'expression': '1 + 1'}])
        self.assertEqual(r.tool_log[2]['kind'], 'ok')
        self.assertEqual(len(asked), 1)
        rb = r.repeat_ban
        self.assertEqual((rb['arms'], rb['bans'], rb['calls_after'], rb['armed']), (1, 1, 1, False))

    def test_each_further_exact_repeat_arms_one_step_again(self):
        # after the banned step the model writes `\n`, then opens the same call anyway: a third identical call with the same reply,
        # which arms the next step again
        script = ('a</think>\n\n' + self.SAME + 'b</think>\n\n' + self.SAME + 'c</think>\n\n<tool_call>\n' + self.SAME
                  + 'd</think>\n\n<tool_call>e</think>\n\n\\boxed{234}<|im_end|>')
        r, asked = self.run_script(script, tool_repeat_ban='step')
        self.assertEqual(len(r.tool_log), 3)
        self.assertEqual(len(asked), 2)
        rb = r.repeat_ban
        self.assertEqual((rb['call'], rb['arms'], rb['bans'], rb['calls_after']), (1, 2, 2, 1))
        self.assertEqual(tir4b.repeat_arm_indices(r.tool_log), [1, 2])

    def test_rest_form_kept_as_an_option(self):
        script = 'a</think>\n\n' + self.SAME + 'b</think>\n\n' + self.SAME + 'c</think>\n\n' + self.SAME + 'd</think>\n\n\\boxed{234}<|im_end|>'
        on = rollout(tool_repeat_ban='rest')
        play(on, script, Kernel([]))   # `play` ignores the bias, as a server that ignores logit_bias would
        off = rollout()
        play(off, script, Kernel([]))
        self.assertEqual(on.text(), off.text())   # a ban, never text
        self.assertEqual(on.bias(), {on.tool_open_id: tir4b.REPEAT_BAN_BIAS})   # still held at the end
        ev = [e for e in on.events if e['kind'] == 'tool repeat ban']
        self.assertEqual([(e['call'], e['tool'], e['token'], e['mode']) for e in ev], [(1, 'calc', on.tool_open_id, 'rest')])
        rb = on.record(lambda *_: True)['tool_calls']['repeat_ban']
        self.assertEqual((rb['mode'], rb['call'], rb['calls_after']), ('rest', 1, 1))

    def test_a_repeat_of_an_earlier_call_not_the_last_counts(self):
        other = call('calc', expression='1 + 1')
        r, _ = self.run_script('a</think>\n\n' + self.SAME + 'b</think>\n\n' + other + 'c</think>\n\n' + self.SAME + 'd</think>\n\n'
                               '\\boxed{234}<|im_end|>', tool_repeat_ban='step')
        self.assertEqual((r.repeat_ban['call'], r.repeat_ban['arms'], r.repeat_ban['bans']), (2, 1, 0))
        self.assertEqual(tir4b.repeat_ban_index(r.tool_log), 2)

    def test_different_calls_and_a_different_reply_do_not_ban(self):
        r, _ = self.run_script('a</think>\n\n' + call('calc', expression='1 + 1') + 'b</think>\n\n' + call('calc', expression='2 + 2')
                               + 'c</think>\n\n\\boxed{4}<|im_end|>', tool_repeat_ban='step')
        self.assertIsNone(r.repeat_ban)
        a = dict(tool='lookup', kind='ok', arguments={'harbour': 'Zorvik', 'field': 'staff'}, result='43')
        self.assertTrue(tir4b._same_reply(a, dict(a)))
        self.assertFalse(tir4b._same_reply(a, dict(a, result='44')))
        self.assertFalse(tir4b._same_reply(a, dict(a, kind='tool error', result=None, error='no entry')))

    def test_a_row_without_tools_is_untouched(self):
        r = rollout(dict(id='m', suite='arith', question='q', answer='1'), tool_repeat_ban='step')
        play(r, 'x</think>\n\n1<|im_end|>', Kernel([]))
        self.assertIsNone(r.bias())

    def test_stop_words_carry_the_opening_mark(self):
        from types import SimpleNamespace
        ids = SimpleNamespace(equals={1}, approx=set(), lines={198}, fence={8}, think_close=5, tool_close=9, tool_open=10)
        self.assertIn('<tool_call>', tir4b.stop_words({10}, ids, TTOK))
        self.assertNotIn('<tool_call>', tir4b.stop_words({9}, ids, TTOK))


class Livelock(unittest.TestCase):
    """TL-gap (2026-12-03): a tool livelock (TL3: one call repeated with one reply, every call in the reply) is read at each call over
    the answer's calls (tir4b.call_cycle, repeating()'s rounds: 20 for a round of at most 512 tokens, 8 past it) and ended: the call
    that completes the cycle is cut before it is answered, and with --answer-close the answer cue is put, so the answer ends within
    ANSWER_CLOSE_TOKENS and no call is dispatched after it; with no --answer-close the answer ends `stuck`. The loop checks
    (looping_now) are read at each call too. The test tokenizer spells a call one character a token, so the call's lines are long
    enough for line_back (16 rounds of a line of 12 tokens or more) to hold before 20 calls, which the 4B's tokens are not; the tests
    of the call cycle hold the token checks still (no_token_loop) and test_the_stuck_check_is_reachable_at_a_call shows that path."""
    SAME = call('calc', expression='117 * 2')

    def setUp(self):
        from unittest import mock
        self.no_token_loop = mock.patch.object(tir4b, 'looping', lambda *a, **k: False)
    ROUND = SAME + 'again</think>\n\n'

    def script(self, rounds, lead='a</think>\n\n'):
        return lead + self.ROUND * rounds + '\\boxed{234}<|im_end|>'

    def calls_after(self, r):
        at = next(i for i, e in enumerate(r.events) if e['kind'] == 'tool livelock')
        return sum(1 for e in r.events[at:] if e['kind'] == 'tool call')

    def test_call_cycle_counts_rounds_by_the_round_length(self):
        k = ('calc', '{}', 'ok', '234')
        short = list(range(0, 20 * 100, 100))   # a round of 100 tokens: 20 rounds
        self.assertIsNone(tir4b.call_cycle([k] * 19, short[:19]))
        self.assertEqual(tir4b.call_cycle([k] * 20, short), (1, 20))
        long = list(range(0, 8 * 600, 600))   # a round of 600 tokens: 8 rounds
        self.assertIsNone(tir4b.call_cycle([k] * 7, long[:7]))
        self.assertEqual(tir4b.call_cycle([k] * 8, long), (1, 8))
        j = ('calc', '{}', 'ok', '9')
        alt = [k, j] * 20
        self.assertEqual(tir4b.call_cycle(alt, list(range(0, 4000, 100))), (2, 20))
        self.assertIsNone(tir4b.call_cycle([k] * 19 + [j], short))   # the last call breaks the cycle
        self.assertEqual((tir4b.LIVELOCK_ROUNDS, tir4b.LIVELOCK_ROUNDS_LONG, tir4b.LIVELOCK_SPAN), (20, 8, 512))

    def test_a_round_software_put_text_in_is_not_read_as_long(self):
        # L10 (2026-12-03): the long branch (8 rounds) is read only on rounds the model wrote alone; a round that holds a put of
        # software's (a loop close, a steered value: anything but the tool's reply) has a length software set, so it needs 20
        k = ('calc', '{}', 'ok', '234')
        long = list(range(0, 20 * 1088, 1088))   # B1-M-022#0's shape: rounds of 1,088 tokens, each a loop close past CHUNK
        self.assertEqual(tir4b.call_cycle([k] * 8, long[:8], [False] * 8), (1, 8))   # the model's own rounds: 8 as before
        self.assertIsNone(tir4b.call_cycle([k] * 8, long[:8], [False] + [True] * 7))
        self.assertIsNone(tir4b.call_cycle([k] * 19, long[:19], [True] * 19))
        self.assertEqual(tir4b.call_cycle([k] * 20, long, [True] * 20), (1, 20))
        one = [False] * 8
        one[4] = True   # one put in any counted round is enough
        self.assertIsNone(tir4b.call_cycle([k] * 8, long[:8], one))
        before = [True] + [False] * 8   # a put before the counted rounds (round 0's span, before the 1st call) does not count
        self.assertEqual(tir4b.call_cycle([k] * 9, list(range(0, 9 * 1088, 1088)), before), (1, 9))
        short = list(range(0, 20 * 100, 100))   # short rounds need 20 with or without a put
        self.assertEqual(tir4b.call_cycle([k] * 20, short, [True] * 20), (1, 20))

    def test_round_put_counts_text_software_put_since_the_last_call(self):
        r = rollout()
        r.out, r.call_ats = list(range(300)), [100]
        r.spans = [[100, 140, 'tool response']]
        self.assertFalse(r.round_put())   # the tool's own reply is not a put of software's
        r.spans.append([200, 200, 'logit value'])
        self.assertFalse(r.round_put())   # a plan the model's token won at once: no tokens put
        r.spans.append([50, 60, 'loop close'])
        self.assertFalse(r.round_put())   # before the last call's close: the round before
        r.spans.append([250, 252, 'loop close'])
        self.assertTrue(r.round_put())

    FILL = ''.join('w%03d ' % i for i in range(130))   # 650 tokens of the test tokenizer: a round past LIVELOCK_SPAN

    def long_script(self, rounds):
        return 'a</think>\n\n' + (self.SAME + self.FILL + '</think>\n\n') * rounds + '\\boxed{234}<|im_end|>'

    def test_long_rounds_of_the_model_alone_take_the_8_round_branch(self):
        self.no_token_loop.start()
        self.addCleanup(self.no_token_loop.stop)
        r = rollout(answer_close=True)
        play(r, self.long_script(30), Kernel([]))
        ev = next(e for e in r.events if e['kind'] == 'tool livelock')
        self.assertEqual((ev['call'], ev['rounds']), (tir4b.LIVELOCK_ROUNDS_LONG - 1, tir4b.LIVELOCK_ROUNDS_LONG))

    def test_b1_m_022_0_shape_long_rounds_each_with_a_loop_close_need_20(self):
        # B1-M-022#0 (whole bed, 2026-12-03): one call repeated with one reply, every round long because a thinking loop close
        # landed in it; the 8-round branch cut it at call 9. With a put in every round the long branch is not read: no livelock at
        # 8 or 9 rounds, the 20-round count still ends a cycle that goes on
        self.no_token_loop.start()
        self.addCleanup(self.no_token_loop.stop)
        from unittest import mock
        reply = tir4b.Rollout.tool_reply

        def reply_then_close(self_, body):
            reply(self_, body)
            self_.inject(tir4b.LOOP_CLOSE, 'loop close')   # software's put in the round, as the loop close at CHUNK was
        with mock.patch.object(tir4b.Rollout, 'tool_reply', reply_then_close):
            r = rollout(answer_close=True)
            play(r, self.long_script(10), Kernel([]))
            self.assertNotIn('tool livelock', [e['kind'] for e in r.events])
            self.assertEqual(len(r.tool_log), 10)
            r = rollout(answer_close=True)
            play(r, self.long_script(30), Kernel([]))
            ev = next(e for e in r.events if e['kind'] == 'tool livelock')
            self.assertEqual((ev['call'], ev['rounds']), (tir4b.LIVELOCK_ROUNDS - 1, tir4b.LIVELOCK_ROUNDS))

    def test_the_answer_close_ends_the_livelock(self):
        self.no_token_loop.start()
        self.addCleanup(self.no_token_loop.stop)
        r = rollout(answer_close=True)
        play(r, self.script(40), Kernel([]))
        self.assertEqual(r.finish, 'stop')
        self.assertEqual(len(r.tool_log), tir4b.LIVELOCK_ROUNDS - 1)   # the 20th identical call is cut, not answered
        self.assertEqual(self.calls_after(r), 0)
        kinds = [e['kind'] for e in r.events if e['kind'] not in ('tool call', 'tool response')]
        self.assertEqual(kinds, ['tool livelock', 'answer close'])
        ev = next(e for e in r.events if e['kind'] == 'tool livelock')
        self.assertEqual((ev['call'], ev['period'], ev['rounds'], ev['tool']), (tir4b.LIVELOCK_ROUNDS - 1, 1, tir4b.LIVELOCK_ROUNDS, 'calc'))
        text = r.text()
        self.assertEqual(text.count('<tool_call>'), tir4b.LIVELOCK_ROUNDS - 1)
        self.assertTrue(text.endswith('again</think>\n\n' + tir4b.ANSWER_CLOSE + 'again</think>\n\n'), text[-120:])
        self.assertEqual(r.record(lambda *_: True)['tool_calls']['livelock']['act'], 'answer close')
        self.assertEqual(r.dcount['call cycle'], {'read': tir4b.LIVELOCK_ROUNDS, 'held': 1})

    def test_with_no_answer_close_it_ends_stuck(self):
        self.no_token_loop.start()
        self.addCleanup(self.no_token_loop.stop)
        r = rollout()
        play(r, self.script(40), Kernel([]))
        self.assertEqual(r.finish, 'stuck')
        self.assertEqual(len(r.tool_log), tir4b.LIVELOCK_ROUNDS - 1)
        self.assertNotIn('answer close', [e['kind'] for e in r.events])
        self.assertEqual(r.record(lambda *_: True)['tool_calls']['livelock']['act'], 'stuck')

    def test_a_call_in_the_thinking_gets_the_thinking_closed_first(self):
        self.no_token_loop.start()
        self.addCleanup(self.no_token_loop.stop)
        r = rollout(answer_close=True)
        play(r, 'hm ' + (self.SAME + 'again ') * 40 + '</think>\n\n\\boxed{234}<|im_end|>', Kernel([]))
        self.assertEqual(r.finish, 'stop')
        self.assertEqual(self.calls_after(r), 0)
        self.assertIn(tir4b.LOOP_CLOSE + tir4b.ANSWER_CLOSE, r.text())
        self.assertEqual([e['kind'] for e in r.events if e['kind'] in ('tool livelock', 'livelock close', 'answer close')],
                         ['tool livelock', 'livelock close', 'answer close'])

    def test_fewer_rounds_or_a_new_reply_is_no_livelock(self):
        self.no_token_loop.start()
        self.addCleanup(self.no_token_loop.stop)
        for script in (self.script(tir4b.LIVELOCK_ROUNDS - 1),   # 19 identical calls, then the answer
                       'a</think>\n\n' + ''.join(call('calc', expression='117 * %d' % (2 + i % 2)) + 'x</think>\n\n' for i in range(30))
                       + '\\boxed{234}<|im_end|>'):   # a cycle of period 2 with 15 rounds: under 20
            r = rollout(answer_close=True)
            play(r, script, Kernel([]))
            self.assertEqual(r.finish, 'stop')
            self.assertNotIn('tool livelock', [e['kind'] for e in r.events])
            self.assertNotIn('livelock', r.record(lambda *_: True)['tool_calls'])
            self.assertTrue(r.text().endswith('\\boxed{234}<|im_end|>'))

    def test_the_stuck_check_is_reachable_at_a_call(self):
        # no mock: the call's long lines come back 16 times (line_back) and the bench's guard ends the run of calls `stuck`, in the
        # thinking the 16th reply opened, before the call cycle's 20 rounds
        r = rollout()
        play(r, self.script(40), Kernel([]))
        self.assertEqual(r.finish, 'stuck')
        self.assertEqual(len(r.tool_log), 16)
        self.assertEqual(r.dcount['repeat check'].get('held'), 1)
        self.assertNotIn('tool livelock', [e['kind'] for e in r.events])

    def test_the_loop_checks_are_read_at_each_call(self):
        r = rollout(shape_cap=1024, cover_cap=32768)
        play(r, self.script(5), Kernel([]))
        self.assertEqual(r.finish, 'stop')
        for m in ('repeat check', 'shape cap', 'cover cap'):
            self.assertGreaterEqual(r.dcount[m]['read'], 5, m)


TOK_DIR =os.environ.get('MIP_TOK', '')
HAVE_TOK = bool(TOK_DIR) and (Path(TOK_DIR) / 'tokenizer.json').exists()


@unittest.skipUnless(HAVE_TOK, 'MIP_TOK names no tokenizer folder')
class RealTemplate(unittest.TestCase):
    def test_the_4b_template_gives_the_grammar(self):
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(TOK_DIR)
        self.assertEqual(td.call_grammar(tok), grammar())
        self.assertEqual(tok.decode([tir4b.Ids(tok, [tok.eos_token_id]).tool_close]), td.call_grammar(tok).close_mark)


def _free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    return port


@unittest.skipUnless(HAVE_TOK, 'MIP_TOK names no tokenizer folder')
class EndToEnd(unittest.TestCase):
    """tir4b run --server against the fake llama-server, replaying a synthetic answer that calls lookup in the thinking and calc in the
    reply. No --native-tool: no python tool is offered and no kernel is needed."""
    def test_run(self):
        import tempfile
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(TOK_DIR)
        d = Path(tempfile.mkdtemp())
        row = dict(id='tl1-e2e-1', suite='arith', question='How many berths do Zorvik and Quelmouth have together? '
                   'Give the final answer as a single number in \\boxed{}.', answer=str(117 + 902), tools=TOOLS, register='register.json')
        (d / 'register.json').write_text(json.dumps(REGISTER), encoding='utf-8')
        (d / 'rows.jsonl').write_text(json.dumps(row) + '\n', encoding='utf-8')
        prompt = tok.apply_chat_template([{'role': 'user', 'content': row['question']}], tokenize=False, add_generation_prompt=True,
                                         enable_thinking=True, tools=TOOLS)
        self.assertNotIn('"python"', prompt)   # the row's tools only
        model = ('I look both up.\n' + call('lookup', harbour='Zorvik', field='berths') + '\nand\n'
                 + call('lookup', harbour='Quelmouth', field='berths') + '\nNow add.\n</think>\n\n'
                 + call('calc', expression='117 + 902') + 'The sum is 1019.\n</think>\n\n\\boxed{1019}')
        ids = dict(id=row['id'], sample=0, prompt_ids=tok.encode(prompt, add_special_tokens=False),
                   out_ids=tok.encode(model, add_special_tokens=False) + [tok.convert_tokens_to_ids('<|im_end|>')])
        (d / 'ids.jsonl').write_text(json.dumps(ids) + '\n', encoding='utf-8')
        port, cport = _free_port(), _free_port()
        env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', PYTHONPATH=str(ROOT))
        srv = subprocess.Popen([sys.executable, str(ROOT / 'scripts' / 'pc' / 'fake_llama_server.py'), '--tok', TOK_DIR,
                                '--ids', str(d / 'ids.jsonl'), '--port', str(port), '--channel', '127.0.0.1:%d' % cport],
                               cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        try:
            for _ in range(120):
                try:
                    urllib.request.urlopen('http://127.0.0.1:%d/health' % port, timeout=2).read()
                    break
                except OSError:
                    time.sleep(0.5)
            res = subprocess.run([sys.executable, str(ROOT / 'tools' / 'igc' / 'tir4b.py'), 'run', '--model', TOK_DIR, '--server',
                                  'http://127.0.0.1:%d' % port, '--rows', str(d / 'rows.jsonl'), '--samples', '1', '--seed', '1',
                                  '--out', str(d / 'run')], cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=600)
        finally:
            srv.terminate()
            srv.wait(30)
        self.assertEqual(res.returncode, 0, res.stderr[-3000:])
        rec, = json.loads((d / 'run' / 'records.json').read_text(encoding='utf-8'))
        self.assertEqual(rec['prompt_tokens'], len(ids['prompt_ids']))   # tir4b rendered the same system turn: the row's tools only
        t = rec['tool_calls']
        self.assertEqual((t['calls'], t['by_tool'], t['by_place'], t['malformed']), (3, {'lookup': 2, 'calc': 1}, {'think': 2, 'reply': 1}, 0))
        self.assertEqual([x['result'] for x in t['log']], ['117', '902', '1019'])
        self.assertTrue(rec['right'])
        self.assertEqual(rec['finish'], 'stop')


if __name__ == '__main__':
    unittest.main()
