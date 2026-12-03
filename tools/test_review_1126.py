"""The independent review of 2026-11-26 (311e988..80f2458): one test per finding. Each test FAILS on 80f2458; that is the point (the
finding it shows is named in the test's name, R1..R19). No production code is changed here. The oracle is never the code under test:
Python's fractions and the plain arithmetic of a careful reader.

    python -m unittest tools.test_review_1126 -v
"""
import ast
import json
import os
import tarfile
import tempfile
import threading
import unittest
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

from tools.igc import candidate_check as cc
from tools.igc.tir4b import Rollout

ROOT = Path(__file__).resolve().parents[1]


class _RouteStub:
    """The parts of a Rollout that --system-route (a) uses: the real route_read, final_write_ok and route_at_start."""
    route_read = Rollout.route_read
    final_write_ok = Rollout.final_write_ok
    route_at_start = Rollout.route_at_start

    def __init__(self, question):
        self.row = {'question': question}
        self.events, self.counts, self.written = [], [], None

    def count(self, *a):
        self.counts.append(a)

    def write_final(self, text, kind, **more):
        self.written = (text, kind, more)


def route_a(question):
    """The value --system-route (a) writes as the final answer for this question, or None when it writes nothing."""
    s = _RouteStub(question)
    s.route_at_start()
    return None if s.written is None else s.written[2]['value']


def as_fraction(text):
    from tools.igc.mathexpr import evaluate
    return Fraction(evaluate(text))


# ---- route (a): software answers a question at once -------------------------------------------------------------------------------
class RouteA(unittest.TestCase):
    def test_R1_blocker_a_second_line_that_changes_the_ask_is_dropped(self):
        """question_read._clean keeps the first line only; the line after it can change what is asked."""
        for q in ('What is 10 divided by 4?\nRound your answer to the nearest integer.',
                  'Compute 22/7.\nGive your answer to two decimal places.',
                  'What is 1 + 1?\nThen multiply by 3.',
                  'What is 7/2?\nExpress the answer as a mixed number.'):
            with self.subTest(q):
                self.assertIsNone(route_a(q), 'software wrote the first line\'s value for a question whose second line asks otherwise')

    def test_R2_blocker_latex_mixed_number_read_as_a_product(self):
        """`1\\frac{1}{2}` is one and a half; _plain turns it into `1((1)/(2))` and both evaluators read a product."""
        cases = {r'What is $1\frac{1}{2} + 1$?': Fraction(5, 2), r'Compute $3\frac{1}{2}$.': Fraction(7, 2),
                 r'Compute $7\frac{3}{4} - 2\frac{1}{4}$.': Fraction(11, 2), r'What is $2\frac{1}{4} \times 4$?': Fraction(9)}
        for q, careful in cases.items():
            with self.subTest(q):
                got = route_a(q)
                if got is not None:   # writing nothing is right too (the notation refused); writing a wrong value is not
                    self.assertEqual(as_fraction(got), careful)

    def test_R3_blocker_decimal_comma_in_a_verbal_question(self):
        """`3,14 * 2` is refused as two readings, but `3,14 times 2` has its comma stripped by the VERBAL patterns before the check."""
        for q in ('What is 3,14 times 2?', 'What is the product of 1,5 and 2?', 'What is 1,23 plus 1?'):
            with self.subTest(q):
                self.assertIsNone(route_a(q), 'a comma that may be a decimal comma was read as a group separator')

    def test_R4_major_difference_between_has_two_readings(self):
        """`the difference between 3 and 10`: DeepMind's a - b (-7) against the common reading 7; software writes -7."""
        self.assertIsNone(route_a('What is the difference between 3 and 10?'))


# ---- route (b) and B: a verified candidate ----------------------------------------------------------------------------------------
class RouteB(unittest.TestCase):
    def test_R6_blocker_extraneous_root_certified_whole(self):
        """x^2/x = 0 has no solution (0 is outside the domain); the candidate 0 is judged true and the whole answer: B closes."""
        for q in (r'Find $x$ if $\frac{x^2}{x} = 0$.', r'Find all solutions to $\frac{x^2}{x} = 0$.',
                  r'Find $x$ if $\frac{x^2+x}{x} = 1$.'):
            with self.subTest(q):
                v = cc.check(q, '0')
                self.assertFalse(v.status == 'true' and v.unique, 'an extraneous root certified the whole answer')


# ---- C: --wrong-path on a true or unasserted value ---------------------------------------------------------------------------------
class WrongPath(unittest.TestCase):
    def test_R7_major_a_rounded_or_cut_decimal_is_called_false(self):
        """The module's own rule (a decimal alone is false only outside its rounded and cut forms) holds on the fixed route only."""
        for q, cand in ((r'Solve $3x = 1$ for $x$.', '0.333'), (r'Solve $3x = 1$ for $x$.', '0.3333...'),
                        (r'Solve $x^2 = 2$ for $x$.', '1.414'), (r'Find $x$ if $4x = \pi$.', '0.785')):
            with self.subTest(q=q, cand=cand):
                self.assertNotEqual(cc.check(q, cand).status, 'false')

    def test_R8_major_a_grouped_thousand_in_a_list_is_split(self):
        """`1,000` in an answer to `all solutions` is split at the comma into 1 and 000; the fact then says `At x = 1`."""
        self.assertNotEqual(cc.check(r'Find all solutions to $x - 1000 = 0$.', '1,000').status, 'false')

    def test_R9_major_two_readings_in_a_condition_are_read_one_way(self):
        """`1/2x` and `x/2/2` have two readings; the docstring says unknown there; a candidate right under the other reading is
        called false and stepped back on."""
        self.assertEqual(cc.check(r'Find $x$ if $1/2x = 4$.', '1/8').status, 'unknown')
        self.assertEqual(cc.check(r'Find $x$ if $x/2/2 = 1$.', '1').status, 'unknown')

    def test_R10_major_a_binding_under_a_hypothesis_on_the_line_before(self):
        """`before` is read only when the line opens with `then`; a bare `$x = 5$` after `Suppose ...` is taken as a candidate."""
        qr = cc.read_question(r'Find $x$ if $2x + 3 = 7$.')
        for line, before in (('$x = 5$', 'Suppose we try a value.'), ('$x = 5$', 'Let me test a guess:'),
                             ('So $x = 5$.', 'If the equation were $2x + 3 = 13$,')):
            with self.subTest(line=line, before=before):
                self.assertIsNone(cc.stated(line, qr, before)[0])

    def test_R11_major_reported_speech_and_a_value_for_another_letter(self):
        qr = cc.read_question(r'Find $x$ if $2x + 3 = 7$.')
        for line in ('My friend claims the answer is 5.', 'Earlier I got $\\boxed{5}$ but that was for $y$.',
                     'Never conclude the answer is 5.'):
            with self.subTest(line):
                self.assertIsNone(cc.stated(line, qr, '')[0])


# ---- the reader and the arbiter ---------------------------------------------------------------------------------------------------
class ReaderAndArbiter(unittest.TestCase):
    def test_R12_major_a_close_the_arbiter_declines_is_never_tried_again(self):
        """CandidateReader sets `closed` (and `acted`, `n_acts` for C) when it returns the Finding, before the arbiter decides; a
        finding declined ('pending', a plan) or voided (the driver changed the text) is lost for the answer, and counted 'held'."""
        from tools.igc.stream_detect import Action, Arbiter
        from tools.igc.stream_readers import CandidateReader
        ro = SimpleNamespace(row={'question': r'Find $x$ if $2x + 3 = 7$.'}, arm=SimpleNamespace(two_evaluators=None))
        r = CandidateReader(ro, close=True)
        r.prev = []
        first = r.line(None, 0, 10, 'So $x = 2$.', True)
        self.assertIsNotNone(first)
        arb = Arbiter()
        arb.pending = Action('loop', 5)   # an action already waiting for the driver
        verdicts = arb.decide([first])
        self.assertEqual(verdicts[0][1], 'declined')
        again = r.line(None, 11, 20, 'Therefore $x = 2$.', True)
        self.assertIsNotNone(again, 'the declined close is never tried again in this answer')


# ---- the class of an answer --------------------------------------------------------------------------------------------------------
class AnswerClass(unittest.TestCase):
    def test_R13_major_hand_off_close_exact_is_written_by_software(self):
        """--hand-off (a General Style entry) replaces the model's decimal by software's exact value inside \\boxed{} (event kind
        `hand-off close exact`); answer_class does not count it as written by software."""
        from tools.igc.answer_class import WRITTEN_BY_SOFTWARE, classify_answer
        rec = dict(text='... = 0.428571\\boxed{3/7}', events=[dict(kind='hand-off close exact', cut='= 0.428571')])
        self.assertEqual(classify_answer(rec), WRITTEN_BY_SOFTWARE)


# ---- the rule of voice -------------------------------------------------------------------------------------------------------------
class Voice(unittest.TestCase):
    def test_R14_major_texts_built_at_the_point_of_use_are_not_registered(self):
        """The completeness test scans module-level constants only: the route's final-answer text and --wrong-path check's line
        (f-strings at the point of use) have no entry."""
        from tools.igc import intervention_texts as it
        sources = ' '.join(e.source for e in it.ENTRIES)
        self.assertIn('check_line', sources, '--wrong-path check (the General Style candidate) has no registry entry')
        self.assertIn('write_final', sources, 'the route\'s `The final answer is $\\boxed{...}$.` has no registry entry')

    def test_R14b_minor_forbidden_patterns_miss_plain_outside_voices(self):
        from tools.test_rule_of_voice import breaks
        for text in ('Recall that 3 is prime.', 'Notice that 3 is prime.', 'Be careful with the sign.', 'Important: 3 is prime.',
                     'Double-check the sign.', 'Simplify first.', 'Hint (3 is prime).', 'Solve for x instead.'):
            with self.subTest(text):
                self.assertTrue(breaks(text), 'an outside voice passes the rule of voice test')

    def test_R20_minor_pi_fact_line_is_malformed(self):
        v = cc.check(r'Find $x$ if $4x = \pi$.', '1')
        self.assertNotIn('= pi', cc.fact_line(v, '1'))


# ---- the records and the cut ---------------------------------------------------------------------------------------------------------
def _tir4b_save():
    """tir4b main()'s nested save(), compiled from its source text (the code itself, not a copy)."""
    src = (ROOT / 'tools' / 'igc' / 'tir4b.py').read_text(encoding='utf-8')
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.FunctionDef) and node.name == 'save' and any(
                isinstance(a, ast.arg) and a.arg == 'last' for a in node.args.args):
            return ast.get_source_segment(src, node)
    raise AssertionError('save() not found')


class Records(unittest.TestCase):
    def test_R15_major_a_cut_inside_save_loses_the_last_answers(self):
        """save() sets `written[0] = len(done)` before records.json is written, under an RLock; the SIGTERM handler runs on the same
        (main) thread, re-enters save(last=True), sees the count already equal and writes nothing, then os._exit: records.json never
        gets the answers the interrupted save was writing, while report.partial.json counts them."""
        import textwrap
        import time
        from tools.igc import run_writer
        out = Path(tempfile.mkdtemp())
        rows = [SimpleNamespace(finish='stop', record=lambda right, k=k: dict(id=k, right=True)) for k in range(3)]
        ns = dict(threading=threading, time=time, json=json, run_writer=None, rollouts=rows, written=[0, 0.0], kept=[],
                  right=None, args=SimpleNamespace(exact_score=False, ids=False), out=out, began=time.monotonic(), kept_ids=[],
                  add_exact=None, wlock=threading.RLock())
        state = dict(cut=False)

        def write_atomic(path, text):
            if Path(path).name == 'records.json' and not state['cut']:
                state['cut'] = True
                ns['save'](last=True)   # the SIGTERM handler's flush, on the same thread, between two bytecodes
                raise SystemExit(143)  # os._exit: the interrupted write never completes
            run_writer.write_atomic(path, text)
        ns['run_writer'] = SimpleNamespace(write_atomic=write_atomic)
        exec(textwrap.dedent(_tir4b_save()), ns)
        with self.assertRaises(SystemExit):
            ns['save'](last=True)
        self.assertTrue((out / 'records.json').exists(), 'the cut left no records.json for 3 finished answers')


class Units(unittest.TestCase):
    def _driver(self, plan, cli, clock):
        import importlib.util
        spec = importlib.util.spec_from_file_location('session_driver', ROOT / 'scripts' / 'colab' / 'session_driver.py')
        sd = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sd)
        return sd, sd.SessionDriver(plan, cli, sleep=lambda s: clock.__setitem__(0, clock[0] + s), clock=lambda: clock[0],
                                    log=lambda m: None)

    def _plan(self):
        local = tempfile.mkdtemp()
        up = Path(local) / 'model.gguf'
        up.write_bytes(b'x')
        return dict(session='t', gpu='L4', max_minutes=60, max_cu=10.0, poll_s=120, local=local, uploads=[[str(up), '/content/m']],
                    stages=[dict(name='s1', cmd='true', out='/content/o')])

    def test_R16_major_the_vm_side_deadline_is_late_by_the_upload_time(self):
        """upload_all computes session_s = end - now before the uploads; the runner counts it from its own start after them, so the
        VM's own cut (the guard for a lost cut exec) falls after the driver's deadline by the whole upload time."""
        clock, seen = [0.0], {}

        class CLI:
            def usage(self): return dict(balance=100.0, rate=2.0, active=1)
            def new(self, gpu): return True
            def stop(self): return True
            def upload(self, local, remote):
                if remote == '/content/plan.json':
                    seen['plan'] = json.loads(Path(local).read_text(encoding='utf-8'))
                clock[0] += 600   # a model upload: ten minutes
                return True
            def exec_file(self, path, env=None, timeout=120):
                t = Path(path).read_text(encoding='utf-8')
                if 'LAUNCHED' in t:
                    seen['launch'] = clock[0]
                    return 'LAUNCHED'
                return 'STATUS {"stages": {"s1": "passed"}}\nDONE "ok"\n'
            def download(self, remote, local): return False
        sd, d = self._driver(self._plan(), CLI(), clock)
        d.run()
        self.assertLessEqual(seen['launch'] + seen['plan']['session_s'], d.end + 1)

    def test_R17_major_the_stop_waits_on_unbounded_pulls_after_the_deadline(self):
        """A VM that stops answering: each exec waits its timeout, each download up to 900 s; the deadline is read only between
        calls and the stop comes after every pull of every file, hours past the deadline the units were computed for."""
        clock = [0.0]

        class CLI:
            def usage(self): return dict(balance=100.0, rate=2.0, active=1)
            def new(self, gpu): return True
            def stop(self): return True
            def upload(self, local, remote): return True
            def exec_file(self, path, env=None, timeout=120):
                if 'LAUNCHED' in Path(path).read_text(encoding='utf-8'):
                    return 'LAUNCHED'
                clock[0] += timeout + 30
                return None
            def download(self, remote, local):
                clock[0] += 900
                return False
        sd, d = self._driver(self._plan(), CLI(), clock)
        d.run()
        self.assertLessEqual(d.t_stop, d.end + sd.MARGIN_MIN * 60, f'stopped {(d.t_stop - d.end) / 60:.0f} min after the deadline')

    def test_R18_minor_a_temp_file_vanishing_during_the_partial_pack_fails_the_pack(self):
        """tir4b's atomic writes create and rename `.x.tmp` files in the out folder every snapshot; tarfile lists the folder then
        lstat()s each name, so a temp file renamed in between raises and the whole partial pack is skipped (`.packerr`)."""
        import importlib.util
        spec = importlib.util.spec_from_file_location('vm_stages', ROOT / 'scripts' / 'colab' / 'vm_stages.py')
        vm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(vm)
        root, out = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
        (out / 'records.json').write_text('[]', encoding='utf-8')
        real = os.listdir

        def listdir(p):
            names = real(p)
            return names + ['.records.json.1.2.3.tmp'] if Path(p) == out else names   # listed, renamed away before its lstat
        r = vm.Runner(dict(stages=[]), root)
        tarfile.os.listdir = listdir
        try:
            r.pack(dict(name='s', out=str(out)), partial=True)
        finally:
            tarfile.os.listdir = real
        self.assertTrue((root / 's.partial.tar.gz').exists(), 'no partial pack: ' + (root / 's.packerr').read_text()
                        if (root / 's.packerr').exists() else '')


# ---- portability ------------------------------------------------------------------------------------------------------------------
class Portability(unittest.TestCase):
    def test_R19_minor_write_final_names_the_end_of_turn_token_of_one_template(self):
        """write_final appends convert_tokens_to_ids('<|im_end|>'): a chat template whose end of turn is another token gets None
        (or the unknown id) as the answer's last token. The end of turn should come from the tokenizer and chat template in hand."""
        class Tok:
            def convert_tokens_to_ids(self, t):
                return {'<end_of_turn>': 7}.get(t)
        s = SimpleNamespace(events=[], out=[], tok=Tok())
        s.inject = lambda text, kind: s.events.append(dict(kind=kind))
        s.done = lambda why: None
        Rollout.write_final(s, 'The final answer is $\\boxed{2}$.', 'exact answer')
        self.assertNotIn(None, s.out)


if __name__ == '__main__':
    unittest.main()
