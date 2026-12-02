"""MIP-Tools TL4 (`--tool-open`, F1) and TL5 (`--tool-trust`, F2, ruling 3): tools/igc/tool_steer.py, its planner plans and its
records in tir4b (modules master plan, section TL). Built from the cases' statements before TL3 ran; no row of B1 was read.

CPU only; the stand-in tokenizer of test_igc_tir4b (one id a character; `<tool_call>` 10, `</tool_call>` 9) with the 4B's call shape
(test_tools_dispatch.ToolTok), an invented register. With MIP_TOK (the 4B's tokenizer folder): tir4b end to end against
scripts/pc/fake_llama_server.py: force, bias (synthetic tokprob), bias without tokprob, trust, control, and a row with no tools in
every run.

  python -m unittest tools.test_tools_mechanisms"""
import json
import math
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.igc import answer_class, detect_report, tir4b, tool_steer as TS   # noqa: E402
from tools.igc.mip_planner import Planner   # noqa: E402
from tools.igc.stream_detect import Arbiter, PlanState, Stream   # noqa: E402
from tools.test_igc_tir4b import IDS, SPECIAL, TOK   # noqa: E402
from tools.test_mip_channel import PIECES, PROMPT   # noqa: E402
from tools.test_tools_dispatch import REGISTER, TOOLS, TTOK, call   # noqa: E402

LINES = (198, 271)
CLOSE = SPECIAL['</think>']
OPEN, SHUT = SPECIAL['<tool_call>'], SPECIAL['</tool_call>']
QUESTION = 'How many berths does Zorvik have? Give the final answer in \\boxed{}.'
ROW = dict(id='tl-1', suite='arith', question=QUESTION, answer='117', tools=TOOLS, register=REGISTER, needs_tool=True)


def rollout(row=ROW, **arm):
    arm.setdefault('channel', True)
    return tir4b.Rollout(row, 0, PROMPT, tir4b.Arm(**arm), IDS, TTOK, seed=1)


def ok(tool, result, **args):
    return dict(tool=tool, place='think', kind='ok', arguments=args, result=result)


def quantities(question=QUESTION):
    return TS.Quantities(rollout().tools, question)


# ---- the quantity a clause names --------------------------------------------------------------------------------------------------
class Read(unittest.TestCase):
    def test_lookup_one_entry_one_field(self):
        q = quantities()
        for clause in ('So Zorvik berths ', "Zorvik's berths ", 'the BERTHS of Zorvik ', 'Zorvik has 117 berths, so Zorvik berths '):
            with self.subTest(clause):
                got = TS.read_quantity(clause, q)
                self.assertEqual((got['tool'], got['entry'], got['field']), ('lookup', 'Zorvik', 'berths'))

    def test_two_quantities_or_a_derived_one_is_none(self):
        q = quantities('Compare Zorvik and Quelmouth.')
        for clause in ('Zorvik and Quelmouth berths ', 'Zorvik berths and staff ', 'twice Zorvik berths ', 'Zorvik berths plus 3 ',
                       'Zorvik berths + Quelmouth berths ', 'the total of Zorvik berths ', 'Zorvik berths times 2 ',
                       'Zorvik berths doubled ', 'Zorvik berths halved ', 'Zorvik berths squared ', 'Zorvik berths rounded ',
                       'the former Zorvik berths ', 'Zorvik expected berths '):
            with self.subTest(clause):
                self.assertIsNone(TS.read_quantity(clause, q))

    def test_an_entry_the_question_does_not_write_is_not_read_unless_a_call_named_it(self):
        q = quantities()   # the question names Zorvik only
        self.assertIsNone(TS.read_quantity('Quelmouth berths ', q))
        got = TS.read_quantity('Quelmouth berths ', q, [ok('lookup', '902', harbour='Quelmouth', field='berths')])
        self.assertEqual(got['key'], 'lookup: Quelmouth / berths')

    def test_calc_a_whole_expression(self):
        q = quantities('What is it?')
        for clause, want in (('so 117 + 902 ', '117 + 902'), ('x = 3 + 4 ', '3 + 4'), ('$117 \\times 2 ', '117 * 2'),
                             ('(117+902) ', '(117+902)'), ('Now 12 / 4 - 1 ', '12 / 4 - 1')):
            with self.subTest(clause):
                self.assertEqual(TS.read_quantity(clause, q)['expression'], want)
        for clause in ('2(3+4) ', '117 ', 'x + 3 ', '2x + 3 ', '1.5 + 2 ', '2^3 '):
            with self.subTest(clause):
                self.assertIsNone(TS.read_quantity(clause, q))

    def test_a_calc_expression_after_a_preposition_at_a_value_word(self):
        q = quantities('What is it?')
        self.assertIsNone(TS.read_quantity('the number of terms in 3 + 4 ', q, word=True))
        self.assertIsNotNone(TS.read_quantity('the number of terms in 3 + 4 ', q, word=False))   # `=`: the expression's own value
        self.assertIsNotNone(TS.read_quantity('so 3 + 4 ', q, word=True))

    def test_the_structure_not_the_spacing(self):
        self.assertEqual(TS.canon('117+902'), TS.canon(' (117 + 902) '))
        self.assertNotEqual(TS.canon('117+902'), TS.canon('902+117'))


# ---- TL5: the result restated -------------------------------------------------------------------------------------------------
class Trust(unittest.TestCase):
    LOG = [ok('lookup', '117', harbour='Zorvik', field='berths'), ok('calc', '1019', expression='117 + 902')]

    def result(self, text, log=None):
        r = rollout(tool_trust=True)
        return TS.result_at(text, r.tools, QUESTION, self.LOG if log is None else log)

    def test_at_the_equals_and_the_word(self):
        for text in ('I looked.\nSo Zorvik berths =', 'Zorvik berths is', "Zorvik's berths equals $", 'so 117 + 902 =',
                     'so (117+902) ='):
            with self.subTest(text):
                self.assertIsNotNone(self.result(text))
        self.assertEqual(self.result('So Zorvik berths ='), ('lookup: Zorvik / berths', '117'))
        self.assertEqual(self.result('so 117 + 902 ='), ('calc: 117 + 902', '1019'))

    def test_nothing_where_it_is_not_the_quantity(self):
        for text in ('twice Zorvik berths =', 'Zorvik berths doubled is', 'the count of terms in 117 + 902 is', 'Zorvik staff =', 'Zorvik berths', '2 * 117 + 902 =', 'Zorvik berths <=',
                     'Zorvik berths ==', '<tool_call>\n<function=calc>\n<parameter=expression>\n117 + 902 ='):
            with self.subTest(text):
                self.assertIsNone(self.result(text))

    def test_only_an_ok_exact_integer_result(self):
        for log in ([dict(ok('lookup', '117', harbour='Zorvik', field='berths'), kind='tool error')],
                    [dict(ok('lookup', '117', harbour='Zorvik', field='berths'), kind='malformed')], []):
            with self.subTest(log):
                self.assertIsNone(self.result('Zorvik berths =', log))
        from collections import Counter
        c = Counter()
        r = rollout(tool_trust=True)
        self.assertIsNone(TS.result_at('so 1 / 3 =', r.tools, QUESTION, [ok('calc', '1/3', expression='1 / 3')], counts=c))
        self.assertEqual(c['declined: not an integer result'], 1)

    def test_the_planner_steers_a_soft_value_in_the_thinking_only(self):
        r = rollout(tool_trust=True)
        r.tool_log.extend(self.LOG)
        p = Planner(r, PIECES)
        plan = p.on_trigger('I looked it up.\nSo Zorvik berths is', 'think')
        self.assertEqual((plan.text, plan.kind, plan.expr, plan.value, plan.mode), (' 117', 'tool result', 'lookup: Zorvik / berths',
                                                                                     '117', 'force'))
        self.assertTrue(plan.soft)   # a word there stays the model's
        self.assertIsNone(p.on_trigger('x</think>\n\nSo Zorvik berths is', 'think'))   # nothing after `</think>` (ruling 8)
        self.assertIsNone(p.on_trigger('So Zorvik berths is', 'answer'))
        self.assertEqual(r.dcount['tool trust']['held: a returned quantity restated'], 1)

    def test_off_and_no_tools_change_nothing(self):
        r = rollout()   # flag off
        r.tool_log.extend(self.LOG)
        self.assertIsNone(Planner(r, PIECES).on_trigger('So Zorvik berths is', 'think'))
        r = rollout(dict(id='m', suite='arith', question=QUESTION, answer='1'), tool_trust=True)   # no tools
        self.assertIsNone(r.tools)
        self.assertIsNone(Planner(r, PIECES).on_trigger('So Zorvik berths is', 'think'))

    def test_every_steered_value_checked_again_from_the_arguments(self):
        self.assertEqual(TS.recheck('calc: 117 + 902', self.LOG, REGISTER), '1019')
        self.assertEqual(TS.recheck('lookup: Zorvik / berths', self.LOG, REGISTER), '117')
        self.assertEqual(TS.recheck('calc: 7 * 6', self.LOG, REGISTER), None)
        r = rollout(tool_trust=True)
        r.tool_log.extend(self.LOG)
        r.events += [dict(kind='steered value', what='tool result', expr='lookup: Zorvik / berths', value='117', done=True, kinds=['raise']),
                     dict(kind='steered value', what='tool result', expr='calc: 117 + 902', value='1018', done=True, kinds=['force']),
                     dict(kind='steered value', what='tool result', expr='calc: 117 + 902', value='1019', declined=True)]
        got = r.tool_trust_record(right=True)
        self.assertEqual(got['counts'], {'planned': 3, 'done': 2, 'declined: a word at the soft plan': 1, 'raised': 1,
                                         'inserted and forced': 1, 'values right (answer right)': 1, 'values wrong (answer right)': 1})
        self.assertEqual([v['recheck'] for v in got['values']], ['right', 'wrong', 'right'])

    def test_the_value_classes_as_guided(self):
        rec = dict(suite='arith', text='x</think>\n\n\\boxed{117}',
                   events=[dict(kind='steered value', what='tool result', value='117', done=True)])
        self.assertEqual(answer_class.classify_answer(rec), answer_class.GUIDED_BY_SOFTWARE)

    def test_restatements_counted_by_place_in_any_arm(self):
        r = rollout()
        r.tool_log.extend(self.LOG)
        text = 'Zorvik berths = 117\nso 117 + 902 = 1018\n</think>\n\nZorvik berths is 117.'
        self.assertEqual(TS.restatements(text, r.tools, QUESTION, r.tool_log),
                         {'think: same value': 1, 'think: other value': 1, 'after </think>: same value': 1})


# ---- TL4: the call opened -----------------------------------------------------------------------------------------------------
def sig(top_id=1, p_top=0.6, p_open=0.01):
    return {'tokprob': dict(p=p_top, h=1.0, top=[(top_id, p_top), (top_id + 1, 0.2)], w={OPEN: p_open})}


def detector(mode='force', log=None, question=QUESTION, acted=None):
    log = [] if log is None else log
    return TS.ToolOpen(quantities(question), OPEN, SHUT, lambda: log, mode=mode, acted=acted)


def stream(det, signals=()):
    st = Stream(LINES, CLOSE, [det], decode=TOK.decode)
    st.set_signals(signals)
    return st


def push(st, text, signal=None):
    found = []
    for t in TOK.encode(text):
        found += st.push(t, signal)
    return found


class Open(unittest.TestCase):
    def test_force_steps_back_to_the_line_start_at_the_number(self):
        before = 'I need the berths.\n'
        st = stream(detector())
        found = push(st, before + 'Zorvik berths = 1')
        f, = found
        self.assertEqual(f.at + 1 - f.detail['back'], len(TOK.encode(before)))   # the cut: the line's start
        self.assertEqual(f.detail['steer'], ('<tool_call>', 'tool open', 'lookup: Zorvik / berths', '<tool_call>'))
        self.assertEqual(f.detail['info']['tool'], 'lookup')
        self.assertNotIn('value', f.detail['info'])

    def test_calc_and_the_first_line(self):
        st = stream(detector(question='Compute.'))
        f, = push(st, 'So 117 + 902 = 1')
        self.assertEqual((f.at + 1 - f.detail['back'], f.detail['steer'][2]), (0, 'calc: 117 + 902'))

    def test_not_before_a_word_nor_when_returned_nor_inside_a_call(self):
        for text in ('Zorvik berths is unknown.\n', 'The town Zorvik = 4\n'):
            with self.subTest(text):
                st = stream(detector())
                self.assertEqual(push(st, text), [])
        st = stream(detector(log=[ok('lookup', '117', harbour='Zorvik', field='berths')]))
        self.assertEqual(push(st, 'Zorvik berths = 117\n'), [])
        self.assertEqual(st.detectors[0].reader_counts['held: returned already (TL5)'], 1)
        st = stream(detector(question='Compute.'))
        self.assertEqual(push(st, '<tool_call>\n<function=calc>\n<parameter=expression>\n1 + 2 = 3\n'), [])

    def test_once_per_quantity_across_a_rebuild(self):
        det = detector()
        st = stream(det)
        self.assertEqual(len(push(st, 'Zorvik berths = 1')), 1)
        st.open(TOK.encode('Hm.\n'))   # the driver's cut: the stream rebuilds
        self.assertEqual(det.reader_counts['applied'], 1)
        self.assertEqual(push(st, 'Zorvik berths = 117\n'), [])
        self.assertEqual(det.reader_counts['declined: offered before in this answer'], 1)

    def test_an_offer_not_applied_may_come_again(self):
        det = detector(acted=lambda key: True)    # applied: never again, also when the stream reset before the cut
        st = stream(det)
        self.assertEqual(len(push(st, 'Zorvik berths = 1')), 1)
        self.assertEqual(push(st, '17\nZorvik berths = 1'), [])
        det = detector(acted=lambda key: False)   # the driver never applied it (no `tool open` event): it may come again
        st = stream(det)
        self.assertEqual(len(push(st, 'Zorvik berths = 1')), 1)
        self.assertEqual(len(push(st, '17\nZorvik berths = 1')), 1)
        self.assertEqual(det.reader_counts['offered, not applied'], 1)

    def test_nothing_in_the_answer(self):
        st = stream(detector())
        self.assertEqual(push(st, 'ok</think>\n\nZorvik berths = 117\n'), [])

    def test_bias_needs_tokprob(self):
        det = detector('bias')
        self.assertEqual((det.needs, det.watch), (('tokprob',), (OPEN,)))
        st = stream(det, signals=())
        self.assertEqual(push(st, 'Zorvik berths = 117\n'), [])
        self.assertEqual(st.off, {'tool_open': 'signal not available: tokprob'})
        self.assertEqual(detector('force').needs, ())

    def test_bias_from_the_line_starts_distribution(self):
        st = stream(detector('bias'), signals=('tokprob',))
        f, = push(st, 'Zorvik berths = 1', sig(p_top=0.6, p_open=0.01))
        b = math.log(0.6 / 0.01)
        self.assertAlmostEqual(f.detail['info']['bias'], round(b, 6))
        self.assertEqual(f.detail['steer'][:2], ('', 'tool bias'))
        self.assertAlmostEqual(float(f.detail['steer'][3]), b, places=5)

    def test_the_bias_puts_the_opening_level_with_the_first_choice_and_no_higher(self):
        # the property the size was chosen for, under a softmax computed here: logits from the probabilities, b added
        probs = {1: 0.6, 2: 0.25, 3: 0.14, OPEN: 0.01}
        b, _ = TS.bias_size(dict(top=[(1, 0.6), (2, 0.25)], w={OPEN: 0.01}), OPEN)
        logits = {t: math.log(p) + (b if t == OPEN else 0.0) for t, p in probs.items()}
        z = sum(math.exp(v) for v in logits.values())
        after = {t: math.exp(v) / z for t, v in logits.items()}
        self.assertAlmostEqual(after[OPEN], after[1])
        self.assertGreaterEqual(after[OPEN] + 1e-12, max(after.values()))

    def test_bias_declined_without_a_reading(self):
        for s, why in ((None, 'no tokprob at the line start'),
                       (dict(top=[(1, 0.6)], w={}), "the opening token's probability is not read"),
                       (dict(top=[(1, 0.6)], w={OPEN: 0.0}), "the opening token's probability reads 0"),
                       (dict(top=[(OPEN, 0.6)], w={OPEN: 0.6}), "the opening token is already the model's first choice")):
            with self.subTest(why):
                self.assertEqual(TS.bias_size(s, OPEN), (None, why))
        det = detector('bias')
        st = stream(det, signals=('tokprob',))
        self.assertEqual(push(st, 'Zorvik berths = 1', {'tokprob': dict(p=0.9, h=0.1, top=[(1, 0.9)], w={})}), [])
        self.assertEqual(det.reader_counts["declined: the opening token's probability is not read"], 1)

    def test_a_template_with_no_single_opening_token(self):
        class Two(type(TTOK)):
            def encode(self, text, add_special_tokens=False):
                return [1000 + ord(c) for c in text]
        self.assertIsNone(TS.open_token(Two(), rollout().tools.g))
        self.assertEqual(TS.open_token(TTOK, rollout().tools.g), OPEN)


class Driver(unittest.TestCase):
    def act(self, mode, text, signal=None):
        st = stream(detector(mode), signals=('tokprob',) if mode == 'bias' else ())
        f, = push(st, text, signal)
        arb = Arbiter()
        arb.decide([f], PlanState('none'), tail=tuple(st.tokens[f.at - 3:f.at + 1]))
        return arb.take()

    def test_force_the_cut_the_plan_and_the_record(self):
        before = 'I need the berths.\n'
        text = before + 'Zorvik berths = 1'
        act = self.act('force', text)
        r = rollout(tool_open='force', row=dict(ROW, needs_tool=False))
        r.stream_hook = lambda _r: act
        r.take(TOK.encode(text))
        self.assertEqual(r.text(), before)
        ev, = [e for e in r.events if e['kind'] == 'tool open']
        self.assertEqual((ev['at'], ev['tool_open'], ev['tool'], ev['quantity']), (len(TOK.encode(before)), 'force', 'lookup',
                                                                                  'lookup: Zorvik / berths'))
        plan = Planner(r, PIECES).pending()
        self.assertEqual((plan.text, plan.kind, plan.mode, plan.dag.edges), ('<tool_call>', 'tool open', 'force', [{OPEN: 1}]))
        # the model writes the call from the opening; it is answered (TL1) and the record counts the open, the call and F5
        r.stream_hook = None
        r.take([OPEN] + TOK.encode('\n<function=lookup>\n<parameter=harbour>\nZorvik\n</parameter>\n<parameter=field>\nberths\n'
                                   '</parameter>\n</function>\n') + [SHUT])
        r.events.append(dict(kind='steered value', what='tool open', expr='lookup: Zorvik / berths', value='<tool_call>', done=True,
                             kinds=['force']))
        r.events.sort(key=lambda e: e.get('kind') != 'tool open')   # the act first, as the driver writes it
        tir4b.mark_applied(r.events)
        got = r.tool_open_record()
        self.assertEqual((got['offered'], got['applied'], got['taken'], got['calls'], got['f5'], got['needs_tool']),
                         (1, 1, 1, {'ok': 1}, 1, False))
        self.assertEqual(ev['steer'], 'inserted and forced')

    def test_a_finding_applied_after_the_driver_took_the_close(self):
        # the service lags the shim: the request that closed the thinking was taken first; the step back takes the `</think>` too
        before = 'I need the berths.\n'
        line = 'Zorvik berths = 1'
        act = self.act('force', before + line)
        r = rollout(tool_open='force')
        r.take(TOK.encode(before + line + '17.\n</think>'))
        self.assertEqual(r.phase, 'answer')
        r.stream_hook = lambda _r: act
        r.take(TOK.encode('\n\n\\boxed{117}'))
        self.assertEqual((r.text(), r.phase, r.steer_queue[0][1]), (before, 'think', 'tool open'))

    def test_bias_plan_and_applied(self):
        text = 'Zorvik berths = 1'
        act = self.act('bias', text, sig())
        r = rollout(tool_open='bias')
        r.stream_hook = lambda _r: act
        r.take(TOK.encode(text))
        plan = Planner(r, PIECES).pending()
        b = math.log(0.6 / 0.01)
        self.assertEqual((plan.text, plan.kind, plan.dag), ('', 'tool bias', None))
        self.assertAlmostEqual(plan.bias[0][OPEN], b, places=5)
        evs = [dict(e) for e in r.events] + [dict(kind='steered value', what='tool bias', expr='lookup: Zorvik / berths',
                                                  value=f'{b:.6f}', done=None)]
        tir4b.mark_applied(evs)
        self.assertTrue([e for e in evs if e['kind'] == 'tool open'][0]['applied'])
        evs = [dict(e) for e in r.events] + [dict(kind='steered value', what='tool bias', expr='lookup: Zorvik / berths', refused=['bias'])]
        tir4b.mark_applied(evs)
        got = [e for e in evs if e['kind'] == 'tool open'][0]
        self.assertEqual((got['applied'], got['not_applied']), (False, 'refused'))

    def test_the_act_carries_no_value(self):
        rec = dict(suite='arith', text='x</think>\n\n\\boxed{117}',
                   events=[dict(kind='tool open', tool_open='force'), dict(kind='steered value', what='tool open', value='<tool_call>',
                                                                           done=True)])
        self.assertEqual(answer_class.classify_answer(rec), answer_class.MODEL_OWN)


class Flags(unittest.TestCase):
    def args(self, **kw):
        base = dict(channel=True, stream_detect=True, stream_act=False, tool_open=None, tool_trust=False, inline_calc=False)
        base.update(kw)
        return type('A', (), base)()

    def test_needs(self):
        tir4b.stream_flags(self.args(tool_open='force', tool_trust=True))
        for kw in (dict(tool_open='bias', stream_detect=False), dict(tool_trust=True, channel=False, stream_detect=False),
                   dict(tool_open='force', no_think=True), dict(tool_trust=True, no_think=True)):
            with self.subTest(kw):
                with self.assertRaises(SystemExit):
                    tir4b.stream_flags(self.args(**kw))

    def test_help(self):
        out = subprocess.run([sys.executable, str(ROOT / 'tools' / 'igc' / 'tir4b.py'), 'run', '--help'], cwd=str(ROOT),
                             capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=str(ROOT), PYTHONIOENCODING='utf-8'))
        h = ' '.join(out.stdout.split())
        self.assertIn('--tool-open', h)
        self.assertIn('without tokprob the bias form is off', h)
        self.assertIn('--tool-trust', h)

    def test_status_table(self):
        nosig = detect_report.run_report(tir4b.Arm(tool_open='bias'), [], flags={},
                                         stream=dict(off={'tool_open': {'signal not available: tokprob': 3}}))
        self.assertEqual(nosig['tool open (--tool-open)']['status'], 'off: bias: signal not available: tokprob (3 answers)')
        off = detect_report.run_report(tir4b.Arm(), [], flags={})
        self.assertTrue(off['tool open (--tool-open)']['status'].startswith('off'))
        self.assertTrue(off['tool trust (--tool-trust)']['status'].startswith('off'))
        rec = dict(events=[dict(kind='steered value', what='tool result', value='117', done=True, kinds=['raise'])],
                   detect={'tool trust': {'held: a returned quantity restated': 1}},
                   tool_trust=dict(counts={'raised': 1, 'values right (answer right)': 1}))
        on = detect_report.run_report(tir4b.Arm(tool_open='force', tool_trust=True), [rec], flags={},
                                      stream=dict(readers={'tool_open': {'held: lookup': 2}}))
        self.assertEqual(on['tool open (--tool-open)']['status'], 'on: force')
        t = on['tool trust (--tool-trust)']
        self.assertEqual(t['status'], 'on')
        self.assertEqual(t['values right (answer right)'], 1)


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
    """tir4b run --server --channel against the fake llama-server (stored answers replayed; --did: raise or force per steered step;
    SYNTHETIC tokprob: the stored token 0.9, a watched id 0.001). Three rows: `open` (the thinking states Zorvik's berths with no
    call; needs_tool false, so an opened call is F5), `trust` (a lookup call in the thinking, then its quantity restated), `plain`
    (no tools: every run must leave it as control writes it)."""
    def test_run(self):
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(TOK_DIR)
        d = Path(tempfile.mkdtemp(prefix='tools-mech-e2e-'))
        (d / 'register.json').write_text(json.dumps(REGISTER), encoding='utf-8')
        rows = [dict(id='open', suite='arith', question=QUESTION, answer='117', tools=TOOLS, register='register.json', needs_tool=False),
                dict(id='trust', suite='arith', question=QUESTION.replace('have?', 'have, by the register?'), answer='117', tools=TOOLS,
                     register='register.json', needs_tool=True),
                dict(id='plain', suite='arith', question='What is 117 + 902? Give the final answer in \\boxed{}.', answer='1019')]
        models = {'open': 'I need the berths.\nZorvik berths = 117.\n</think>\n\n\\boxed{117}',
                  'trust': 'I look it up.\n' + call('lookup', harbour='Zorvik', field='berths') + '\nSo Zorvik berths = 117.\n</think>\n\n'
                           '\\boxed{117}',
                  'plain': 'So 117 + 902 = 1019.\n</think>\n\n\\boxed{1019}'}
        end = tok.convert_tokens_to_ids('<|im_end|>')
        with open(d / 'rows.jsonl', 'w', encoding='utf-8') as f, open(d / 'ids.jsonl', 'w', encoding='utf-8') as g:
            for row in rows:
                f.write(json.dumps(row) + '\n')
                prompt = tok.apply_chat_template([{'role': 'user', 'content': row['question']}], tokenize=False, add_generation_prompt=True,
                                                 enable_thinking=True, **({'tools': TOOLS} if row.get('tools') else {}))
                g.write(json.dumps(dict(id=row['id'], sample=0, prompt_ids=tok.encode(prompt, add_special_tokens=False),
                                        out_ids=tok.encode(models[row['id']], add_special_tokens=False) + [end])) + '\n')
        env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', PYTHONPATH=str(ROOT))

        def run(name, flags, signals):
            port, cport = _free_port(), _free_port()
            srv = subprocess.Popen([sys.executable, str(ROOT / 'scripts' / 'pc' / 'fake_llama_server.py'), '--tok', TOK_DIR,
                                    '--ids', str(d / 'ids.jsonl'), '--port', str(port), '--channel', f'127.0.0.1:{cport}',
                                    '--wait-ms', '1000', '--did'] + signals, cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL,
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
                                      '--out', str(d / name), '--channel-port', str(cport)] + flags,
                                     cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=600)
            finally:
                srv.terminate()
                srv.wait(30)
            self.assertEqual(res.returncode, 0, res.stderr[-3000:])
            recs = json.loads((d / name / 'records.json').read_text(encoding='utf-8'))
            return {r['id']: r for r in recs}

        ctl = run('control', ['--channel'], [])
        force = run('force', ['--channel', '--stream-detect', '--tool-open', 'force'], [])
        bias = run('bias', ['--channel', '--stream-detect', '--tool-open', 'bias'], ['--signals', 'tokprob'])
        nosig = run('bias-nosig', ['--channel', '--stream-detect', '--tool-open', 'bias'], [])
        trust = run('trust', ['--channel', '--tool-trust'], [])
        both = run('both', ['--channel', '--stream-detect', '--tool-open', 'force', '--tool-trust'], [])
        self.assertEqual(both['open']['tool_open']['taken'], 1)
        self.assertEqual([e['recheck'] for e in both['trust']['events'] if e.get('what') == 'tool result'], ['right'])
        self.assertFalse([e for e in both['trust']['events'] if e['kind'] == 'tool open'])   # returned already: TL5's, not TL4's
        rep = json.loads((d / 'bias-nosig' / 'report.json').read_text(encoding='utf-8'))
        self.assertTrue(rep['detectors']['tool open (--tool-open)']['status'].startswith('off: bias: signal not available: tokprob'))
        for name, got in (('force', force), ('bias', bias), ('bias-nosig', nosig), ('trust', trust), ('both', both)):
            with self.subTest(name):
                self.assertEqual(got['plain']['text'], ctl['plain']['text'])   # a row with no tools: as control
                self.assertNotIn('tool_open', got['plain'])
                self.assertNotIn('tool_trust', got['plain'])
        # force: the line cut, the opening forced (the replayed model never had it), the call counted, F5 (needs_tool false)
        ev, = [e for e in force['open']['events'] if e['kind'] == 'tool open']
        self.assertEqual((ev['applied'], ev['steer'], ev['tool'], ev['taken']), (True, 'inserted and forced', 'lookup', True))
        t = force['open']['tool_open']
        self.assertEqual((t['offered'], t['applied'], t['taken'], t['f5']), (1, 1, 1, 1))
        self.assertIn('I need the berths.\n<tool_call>', force['open']['text'])
        # bias: the size from the synthetic tokprob at the line start (the stored token 0.9, the watched opening 0.001); the fake
        # shim takes a bias and does not apply it, so the replayed text is control's
        ev, = [e for e in bias['open']['events'] if e['kind'] == 'tool open']
        self.assertAlmostEqual(ev['bias'], math.log(0.9 / 0.001), places=2)
        self.assertEqual((ev['applied'], bias['open']['tool_open']['taken']), (True, 0))
        self.assertEqual(bias['open']['text'], ctl['open']['text'])
        # bias with no tokprob: off, nothing cut, control's text
        self.assertFalse([e for e in nosig['open']['events'] if e['kind'] in ('tool open', 'stream action')])
        self.assertEqual(nosig['open']['text'], ctl['open']['text'])
        # trust: the restated value steered (the model had it: raised), checked again right; the text is control's
        steer, = [e for e in trust['trust']['events'] if e.get('what') == 'tool result']
        self.assertEqual((steer['value'], steer['done'], steer['kinds'][0], steer['recheck']), ('117', True, 'raise', 'right'))
        self.assertEqual(trust['trust']['tool_trust']['counts']['values right (answer right)'], 1)
        self.assertEqual(trust['trust']['text'], ctl['trust']['text'])
        self.assertEqual(ctl['trust']['tool_calls']['restated'], {'think: same value': 1})
        self.assertEqual(trust['trust']['answer_class'], answer_class.GUIDED_BY_SOFTWARE)


if __name__ == '__main__':
    unittest.main()
