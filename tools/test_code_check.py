"""The question's program as software's fixed computation (modules master plan PY4 (a) --code-check, (b) --code-steer, (c)
--code-answer) and the count of Python blocks that do not parse (PY8, --block-parse): written before the code.

A code_output row (CRUXEval-O's prompt) gives one program and one call; software runs it in the box once per row (two runs, two
hash seeds), refuses what PY1's static check refuses, and acts only on a value both runs agree on that reads back as a literal.
(a): a stated output equal to the box value may close the thinking (the trust gate's form `program output`), one that differs is
stepped back on and the box value steered, one act an answer; (b): every stated output that differs is stepped back on and the box
value steered, never a close; (c): software answers at once (class written by software, software_computation). Every steered value
is checked again against the box record; the row's gold is never read.

CPU only; the stand-in tokenizer of test_igc_tir4b (one id a character) and a fake runner for most tests. The AppContainer box (the
real runner) where it can start; with MIP_TOK (the 4B's tokenizer folder) an end-to-end tir4b run against the fake llama-server."""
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
from unittest import mock

from scripts.pc.cruxeval_rows import make_direct_output_prompt
from tools.igc import answer_class, code_check as CC, suite_score, tir4b, trust_gate
from tools.igc.mip_planner import Planner
from tools.igc.stream_detect import Action, Arbiter, PlanState, Stream
from tools.igc.voice_rule import breaks
from tools.test_igc_tir4b import IDS, SPECIAL, TOK
from tools.test_mip_channel import PIECES, PROMPT

ROOT = Path(__file__).resolve().parents[1]
LINES = (198, 271)
CLOSE = SPECIAL['</think>']
CODE = 'def f(s, n):\n    return s[n:] + s[:n]'
INPUT = "'abc', 1"
QUESTION = make_direct_output_prompt(CODE, INPUT)
BOX = "'bca'"
TRUSTED = {'program output': (True, 'the tests: the form moved as the developer would')}
UNTRUSTED = {'program output': (False, 'the tests: the form untrusted')}   # the behaviour while untrusted, patched explicitly


class FakeRunner:
    """py1_oracle.Runner's interface: run(row) -> a result dict; `values` gives the repr of each successive run."""

    def __init__(self, *values, status='ok', cut=False):
        self.values, self.status, self.cut, self.rows = list(values) or [BOX], status, cut, []

    def run(self, row):
        self.rows.append(dict(row))
        v = self.values[min(len(self.rows) - 1, len(self.values) - 1)]
        if self.status != 'ok':
            return dict(status=self.status, exception='ValueError')
        return dict(status='ok', value_repr=v, value_repr_cut=self.cut, value_type='str', steps=3)


def record(value=BOX, code=CODE, call_input=INPUT, **kw):
    q = make_direct_output_prompt(code, call_input)
    return CC.BoxOracle(FakeRunner(value, **kw)).record(q, 'cx-1')


def row(answer=BOX, question=QUESTION):
    return dict(id='cx-1', suite='code_output', question=question, answer=answer)


def stream(det):
    return Stream(LINES, CLOSE, [det], decode=TOK.decode)


def push(st, text):
    found = []
    for t in TOK.encode(text):
        found += st.push(t)
    return found


def apply_cut(st, det, f):
    """The driver applied the finding `f` (tir4b.Rollout.take_stream_action tells the reader, then cuts): the reader commits it and
    the stream is rebuilt on the text up to the cut."""
    det.applied(f.kind, f.detail.get('info'))
    st.open(list(st.tokens[:f.at + 1 - f.detail.get('back', 0)]) + ([0] if f.kind == 'close' else []))


def detector(rec=None, check=False, steer=False, gate_ok=True):
    rec = record() if rec is None else rec
    gate = (lambda v: trust_gate.program_act_allowed('close', QUESTION, v, rec)) if gate_ok else None
    return CC.CodeCheck(QUESTION, rec, check=check, steer=steer, gate=gate)


class Program(unittest.TestCase):
    def test_the_program_and_the_call_are_cut_from_the_question(self):
        self.assertEqual(CC.program_of(QUESTION), (CODE, INPUT))
        self.assertIsNone(CC.program_of('What is 2 + 3?'))
        self.assertIsNone(CC.program_of(QUESTION + 'extra'))

    def test_the_trust_gate_cuts_the_same_program_by_its_own_pattern(self):
        m = trust_gate._PY_BLOCK.search(QUESTION)
        self.assertEqual((m.group(1), m.group(2)), (CODE, INPUT))


class Stated(unittest.TestCase):
    """The reader of a stated output, tried on wordings it was not written from (listed before the code)."""
    READ = (
        ("So f('abc', 1) == 'bca'.", "'bca'", 'call'),
        ("f('abc', 1) returns 'bca'", "'bca'", 'call'),
        ("f('abc', 1) -> 'bca'", "'bca'", 'call'),
        ("Thus f('abc',1) = 'bca'", "'bca'", 'call'),
        ("The output is `'bca'`.", "'bca'", 'phrase'),
        ("Therefore the final output is **'bca'**", "'bca'", 'phrase'),
        ('The function returns $\\boxed{[1, 2]}$', '[1, 2]', 'phrase'),
        ("The return value is {'a': 1}.", "{'a': 1}", 'phrase'),
        ('So the output should be 5.', '5', 'phrase'),
        ('so the output: (1, 2)', '(1, 2)', 'phrase'),
        ("assert f('abc', 1) == 'bca' [/ANSWER]", "'bca'", 'call'),
        ('The output is None.', 'None', 'phrase'),
    )
    NOT_READ = (
        "f('xyz', 1) == 'yzx'",                         # another input
        "assert f('abc', 1) == ??",                     # the question's own line
        "f('abc', 1) returns 'bca', which I check again",   # words after the value
        'The helper returns 3',                         # not the function's output
        'return s[n:] + s[:n]',                         # the program quoted
        "g('abc', 1) == 'bca'",                         # another function
        'The output is a string of length 3.',          # no literal
        "Let me compute f('abc', 1).",                  # no statement
    )

    def test_read(self):
        for line, value, form in self.READ:
            with self.subTest(line):
                got, start, f = CC.stated(line, INPUT)
                self.assertEqual((got, f), (value, form))
                self.assertEqual(line[start:start + len(got)], got)

    def test_not_read(self):
        for line in self.NOT_READ:
            with self.subTest(line):
                self.assertIsNone(CC.stated(line, INPUT)[0])

    def test_nothing_is_executed(self):
        got, _, _ = CC.stated("The output is __import__('os').system('x')", INPUT)
        self.assertIsNone(got)

    # The replay gate of PY4 (2026-12-03, scripts/pc/py4_replay.py) read 20 of the 21 step backs on right answers as misreads:
    # a template of the answer's form, an elision, an example's output. Each case stated from notation, tried on wordings below
    # that the replay's lines are not (docs/failures.md, the row of 2026-12-03).
    SLOT = frozenset({'output', 'answer', 'literal', 'assertion'})   # stand-in for the words of a question's own text

    def test_an_elision_is_no_stated_value(self):
        """`...` in prose elides; a computed Ellipsis has the repr `Ellipsis`, so a value written with `...` states nothing."""
        for line in ("Then it is `assert f('abc', 1) == ...`", "So f('abc', 1) == [1, ...]", "The output is {...}.",
                     "f('abc', 1) returns (..., 2)"):
            with self.subTest(line):
                self.assertIsNone(CC.stated(line, INPUT)[0])
        self.assertEqual(CC.stated("So f('abc', 1) == [1, 2]", INPUT)[0], '[1, 2]')

    def test_a_pattern_in_the_format_is_no_claim(self):
        """`in the format `X`` presents X as a pattern of the answer, not a value found. Written from one line of the replay
        (py2gen-230#0); a first-person `I need to write ...` is a claim of the value to be written and stays read (the wider rule
        tried first refused 102 lines whose value was the box's on PY3's answers)."""
        for line in ("Give it in the format `assert f('abc', 1) == 'xyz'`.",
                     "The answer goes in the form `f('abc', 1) == 0`"):
            with self.subTest(line):
                self.assertIsNone(CC.stated(line, INPUT)[0])
        for line in ("So I need to write `assert f('abc', 1) == 'bca'`.",
                     "The assertion needs to be `assert f('abc', 1) == 'bca'`", "The format should be `f('abc', 1) == 'bca'`"):
            with self.subTest(line):
                self.assertIsNotNone(CC.stated(line, INPUT)[0])

    def test_a_word_of_the_question_s_own_text_is_a_placeholder_reading(self):
        """A string whose text is a word of the question's own instructions (`"OUTPUT"`, `'Answer'`) reads two ways: a value, or
        the slot named; two readings, not read. A word the question does not use is read."""
        for line in ("Then write it as `assert f('abc', 1) == \"Output\"`", "So f('abc', 1) == 'ANSWER'"):
            with self.subTest(line):
                self.assertIsNone(CC.stated(line, INPUT, slot_words=self.SLOT)[0])
        self.assertEqual(CC.stated("So f('abc', 1) == 'RESULT'", INPUT, slot_words=self.SLOT)[0], "'RESULT'")

    def test_the_phrase_belongs_to_the_last_call_named(self):
        """`the output is v` states the output of the call named last before it (on the line, else on the lines above); of another
        call it is not this question's output."""
        self.assertIsNone(CC.stated("For f('xyz', 2) the output is 'q'", INPUT)[0])
        self.assertIsNone(CC.stated("The output is 'q'", INPUT, last_call=CC.call_key("'xyz', 2"))[0])
        self.assertEqual(CC.stated("The output is 'q'", INPUT, last_call=CC.call_key(INPUT))[0], "'q'")
        self.assertEqual(CC.stated("The output is 'q'", INPUT)[0], "'q'")   # no call named before: the question's

    def test_a_call_on_names_or_an_elision_names_no_input(self):
        """`def f(s, n):`, `f(text)`, `f(...)` name the function, not an input: they leave the phrase's call as it was."""
        for named in ('def f(s, n):', 'The function is `f(text)`.', 'It is `assert f(...) == ??`.', 'So f([...]) runs.'):
            with self.subTest(named):
                self.assertEqual(CC.calls_in(named), [])
                self.assertEqual(CC.stated(f"{named} So the output is 'q'", INPUT)[0], "'q'")
        self.assertEqual(len(CC.calls_in("f('xyz', 2) and f(17) and f(-1.5) and f(None)")), 4)

    def test_a_phrase_under_a_condition_or_a_question_is_not_read(self):
        """`if ...`, `whether ...` before the phrase: a condition or a question about the output, not a claim of it."""
        for line in ("If the list is empty then the function returns 0.", "Let me verify whether the output is 'q'.",
                     "Now to see if the return value is (1, 2)"):
            with self.subTest(line):
                self.assertIsNone(CC.stated(line, INPUT)[0])
        self.assertEqual(CC.stated("So the output is 'q'. If not, recheck", INPUT)[0], None)   # words after: not read anyway
        self.assertEqual(CC.stated("Since nothing changes, the output is 'q'", INPUT)[0], "'q'")

    def test_a_value_one_of_the_question_s_examples_gives_reads_two_ways(self):
        """A value equal to the output of one of the question's own examples (its [ANSWER] blocks before the question's program)
        reads as this call's output or as the example's quoted, perhaps with this call's input written in: two readings, not read
        (the replay gate of PY4, 2026-12-03: one line past the act, py2gen-278#0). A value no example gives is read."""
        ex = CC.example_outputs(QUESTION)
        self.assertEqual(ex, (17, 'x9ja'))
        for line in ("assert f('abc', 1) == 17", "So the output is 'x9ja'.", "f('abc', 1) returns 17.0"):
            with self.subTest(line):
                got, why, _ = CC.stated(line, INPUT, examples=ex)
                self.assertIsNone(got)
                self.assertEqual(why, "a value one of the question's examples gives (two readings)")
        self.assertEqual(CC.stated("assert f('abc', 1) == 18", INPUT, examples=ex)[0], '18')
        self.assertEqual(CC.stated("assert f('abc', 1) == 17", INPUT)[0], '17')   # no examples given: read as before
        self.assertEqual(CC.example_outputs(make_direct_output_prompt(CODE, INPUT).replace('== 17\n[/ANSWER]', '== ??\n[/ANSWER]')),
                         ('x9ja',))   # an example whose output is no literal gives none

    def test_the_phrase_after_an_example_named_is_not_read(self):
        """A phrase after the word `example` on its line speaks of one of the question's examples, whose call it does not name."""
        for line in ("For the first example the output is 'q'.", "Compare with the examples: the return value is 3"):
            with self.subTest(line):
                self.assertIsNone(CC.stated(line, INPUT, last_call=CC.call_key(INPUT))[0])
        self.assertEqual(CC.stated("Unlike the example, f('abc', 1) == 'q'", INPUT)[0], "'q'")   # the call named: read


class Box(unittest.TestCase):
    def test_two_runs_that_agree(self):
        runner = FakeRunner(BOX, BOX)
        rec = CC.BoxOracle(runner).record(QUESTION, 'cx-1')
        self.assertEqual((rec['status'], rec['value_repr'], rec['runs'], len(runner.rows)), ('ok', BOX, 2, 2))
        self.assertEqual(runner.rows[0]['output'], 'None')   # the gold never reaches the box

    def test_statuses(self):
        self.assertEqual(record(BOX, status='raised')['status'], 'raised')
        self.assertEqual(CC.BoxOracle(FakeRunner("'abc'", "'bac'")).record(QUESTION)['status'], 'unstable')
        self.assertEqual(record(BOX, cut=True)['status'], 'cut')
        self.assertEqual(record('<object at 0x1>')['status'], 'not literal')
        self.assertEqual(record('nan')['status'], 'not literal')

    def test_refused_programs_never_run(self):
        runner = FakeRunner()
        q = make_direct_output_prompt('import random\ndef f(x):\n    return random.random()', '1')
        rec = CC.BoxOracle(runner).record(q)
        self.assertEqual(rec['status'], 'refused')
        self.assertEqual(runner.rows, [])

    def test_cached_by_program_and_input(self):
        runner = FakeRunner()
        o = CC.BoxOracle(runner)
        o.prepare([row(), dict(row(), id='cx-2'), dict(id='m', suite='stdmath', question='1+1')])
        self.assertEqual(len(runner.rows), 2)

    def test_the_gold_is_never_read(self):
        box = CC.BoxOracle(FakeRunner()).prepare([row(answer="'poisoned'")])
        self.assertEqual(box['cx-1']['value_repr'], BOX)

    def test_steer_ok(self):
        rec = record()
        self.assertTrue(CC.steer_ok(rec, BOX))
        for v in ("'bcA'", '"bca"', None, ' ' + BOX):
            self.assertFalse(CC.steer_ok(rec, v), v)
        self.assertFalse(CC.steer_ok(record(BOX, status='raised'), BOX))


class Gate(unittest.TestCase):
    def test_trusted_since_the_developer_moved_it(self):
        # developer, 2026-12-02: treat it as math and antiloop, the sandbox the computer
        self.assertTrue(trust_gate.FORMS['program output'][0])
        self.assertEqual(trust_gate.program_act_allowed('close', QUESTION, BOX, record()), (True, 'program output'))

    def test_refused_while_untrusted(self):
        with mock.patch.dict(trust_gate.FORMS, {'program output': (False, 'the tests: untrusted')}):
            self.assertEqual(trust_gate.program_act_allowed('close', QUESTION, BOX, record()),
                             (False, 'untrusted form: program output'))

    def test_when_moved(self):
        rec = record()
        with mock.patch.dict(trust_gate.FORMS, TRUSTED):
            ok = trust_gate.program_act_allowed
            self.assertEqual(ok('close', QUESTION, BOX, rec), (True, 'program output'))
            self.assertEqual(ok('close', QUESTION, '"bca"', rec), (True, 'program output'))   # `==`, the set's score
            self.assertFalse(ok('close', QUESTION, "'abc'", rec)[0])
            self.assertTrue(ok('answer_now', QUESTION, BOX, rec)[0])
            self.assertFalse(ok('answer_now', QUESTION, '"bca"', rec)[0])   # a write is the repr itself
            self.assertFalse(ok('wrong_path', QUESTION, "'abc'", rec)[0])
            self.assertFalse(ok('close', make_direct_output_prompt(CODE, "'abd', 1"), BOX, rec)[0])   # another program's record
            self.assertFalse(ok('close', QUESTION, BOX, record(BOX, status='raised'))[0])
            self.assertFalse(ok('close', QUESTION, "__import__('os')", rec)[0])


class Detect(unittest.TestCase):
    BEFORE = "Rotate by one.\n"

    def test_a_equal_closes(self):
        text = self.BEFORE + "So f('abc', 1) == 'bca'.\n"
        with mock.patch.dict(trust_gate.FORMS, TRUSTED):
            det = detector(check=True)
            f, = push(stream(det), text)
        self.assertEqual((f.kind, f.detail['back'], f.detail['info']['value'], f.detail['info']['route']),
                         ('close', 0, "'bca'", 'program output'))

    def test_a_equal_is_refused_by_the_gate_while_untrusted(self):
        with mock.patch.dict(trust_gate.FORMS, UNTRUSTED):
            det = detector(check=True)
            self.assertEqual(push(stream(det), "So f('abc', 1) == 'bca'.\n"), [])
        self.assertEqual(det.reader_counts['declined: the trust gate (close)'], 1)

    def test_a_unequal_steps_back_to_the_value_and_steers_the_box_value(self):
        text = self.BEFORE + "So f('abc', 1) == 'cab'.\n"
        det = detector(check=True)
        st = stream(det)
        f, = push(st, text)
        cut = f.at + 1 - f.detail['back']
        # the cut is at the token holding the value's first character; the text of that token before the value goes with the steer
        self.assertEqual(TOK.decode(st.tokens[:cut]) + f.detail['steer'][0], self.BEFORE + "So f('abc', 1) == " + BOX)
        self.assertEqual(f.detail['steer'][1:], (CC.KIND, f'f({INPUT})', BOX))
        self.assertEqual(f.detail['info']['stated'], "'cab'")

    def test_a_one_act_an_answer(self):
        det = detector(check=True)
        st = stream(det)
        f, = push(st, "So f('abc', 1) == 'cab'.\n")
        apply_cut(st, det, f)   # the driver's cut came: the act applied
        self.assertTrue(det.acted)
        self.assertEqual(push(st, "Again f('abc', 1) == 'acb'.\n"), [])

    def test_b_steers_every_distinct_differing_value_and_never_closes(self):
        with mock.patch.dict(trust_gate.FORMS, TRUSTED):
            det = detector(steer=True)
            st = stream(det)
            self.assertEqual(push(st, "So f('abc', 1) == 'bca'.\n"), [])   # equal: the model's own, nothing to steer
            f, = push(st, "So f('abc', 1) == 'cab'.\n")
            apply_cut(st, det, f)
            self.assertEqual(push(st, "\nSo f('abc', 1) == 'cab'.\n"), [])   # never twice on one value
            g, = push(st, "So f('abc', 1) == 'acb'.\n")
        self.assertEqual((f.kind, g.kind), ('step back', 'step back'))

    def test_the_phrase_after_another_call_on_an_earlier_line_is_not_read(self):
        """The reader keeps the last call named across lines (fenced lines and context lines too)."""
        det = detector(steer=True)
        st = stream(det)
        self.assertEqual(push(st, "Compare a side case f('xyz', 2).\nThe output is 'q'.\n"), [])
        self.assertEqual(push(st, "```\nassert f('zz', 0) == ??\n```\nThe output is 'q'.\n"), [])
        f, = push(st, "Back to f('abc', 1) now.\nThe output is 'cab'.\n")
        self.assertEqual(f.kind, 'step back')
        det = detector(steer=True)   # a blank line ends the paragraph the other call was named in
        f, = push(stream(det), "Compare a side case f('xyz', 2).\n\nSo the output is 'cab'.\n")
        self.assertEqual(f.kind, 'step back')
        det = detector(steer=True)   # the program quoted: its `def f(s, n):` names no input
        f, = push(stream(det), "```python\ndef f(s, n):\n    return s[n:] + s[:n]\n```\nSo the output is 'cab'.\n")
        self.assertEqual(f.kind, 'step back')

    def test_the_question_s_words_are_read_from_its_text_outside_the_program(self):
        det = detector(steer=True)
        self.assertIn('output', det.slot_words)
        self.assertNotIn('zebra', CC.slot_words(make_direct_output_prompt('def f(zebra):\n    return zebra', '1')))
        self.assertEqual(push(stream(det), "So I write `assert f('abc', 1) == \"OUTPUT\"`.\n"), [])

    def test_an_example_s_answer_quoted_with_this_call_s_input_is_not_read(self):
        det = detector(steer=True)
        self.assertEqual(det.examples, (17, 'x9ja'))
        st = stream(det)
        self.assertEqual(push(st, "Recall how the answer looks:\n[ANSWER]\nassert f('abc', 1) == 17\n[/ANSWER]\n"), [])
        self.assertEqual(det.reader_counts["not read: a value one of the question's examples gives (two readings)"], 1)
        f, = push(st, "So f('abc', 1) == 'cab'.\n")
        self.assertEqual(f.kind, 'step back')

    def test_nothing_in_a_fence_or_without_a_box_value(self):
        det = detector(check=True)
        self.assertEqual(push(stream(det), "```\nprint(f('abc', 1) == 'cab')\nf('abc', 1) == 'cab'\n```\n"), [])
        det = detector(rec=record(BOX, status='raised'), check=True)
        self.assertEqual(push(stream(det), "So f('abc', 1) == 'cab'.\n"), [])
        self.assertEqual(det.reader_counts['declined: no usable box value'], 1)

    def test_the_steered_text_is_the_record_s_repr(self):
        """The oracle is the box record: whatever the model states, the steered value is the record's repr (steer_ok holds)."""
        rec = record("[1, 'b']")
        for stated in ("[1, 'a']", '[1]', "'x'", '0', '(1, 2)', 'None'):
            det = CC.CodeCheck(QUESTION, rec, steer=True)
            f, = push(stream(det), f"f('abc', 1) == {stated}\n")
            self.assertTrue(CC.steer_ok(rec, f.detail['steer'][3]))
            self.assertTrue(f.detail['steer'][0].endswith(rec['value_repr']))


class OneAct(unittest.TestCase):
    """docs/failures.md S21 (live, fp-py4a-01): an offer was dropped as 'offered, not applied' when the request went on past its line
    before the driver applied it, so (a)'s one-act latch never held (5 of 7 touched answers had more than one act). An act is now
    committed when the driver applies it (CodeCheck.applied), never at the next line."""
    def test_a_the_request_goes_past_the_offer_and_the_act_still_latches(self):
        with mock.patch.dict(trust_gate.FORMS, TRUSTED):
            det = detector(check=True)
            st = stream(det)
            f, = push(st, "So f('abc', 1) == 'cab'.\n")
            self.assertEqual(push(st, "Again f('abc', 1) == 'acb'.\nSo f('abc', 1) == 'bca'.\n"), [])   # one offer open: no other
            self.assertEqual(det.reader_counts['declined: an act offered, not yet applied (one act an answer)'], 2)
            apply_cut(st, det, f)
            self.assertTrue(det.acted)
            self.assertEqual(push(st, "\nSo f('abc', 1) == 'bca'.\nSo f('abc', 1) == 'acb'.\n"), [])   # latched
        self.assertEqual(det.reader_counts['applied: step back and steer'], 1)
        self.assertEqual(det.reader_counts['offered, not applied: step back and steer'], 0)

    def test_an_offer_the_driver_did_not_apply_is_void_at_the_rebuild(self):
        det = detector(check=True)
        st = stream(det)
        f, = push(st, "So f('abc', 1) == 'cab'.\n")
        st.open(list(st.tokens[:3]))   # another mechanism cut the text first
        self.assertFalse(det.acted)
        self.assertEqual(det.reader_counts['offered, not applied: step back and steer'], 1)
        g, = push(st, "\nSo f('abc', 1) == 'cab'.\n")   # offered again: nothing was applied
        self.assertEqual(g.kind, 'step back')

    def test_b_never_twice_counts_applied_acts(self):
        det = detector(steer=True)
        st = stream(det)
        f, = push(st, "So f('abc', 1) == 'cab'.\n")
        self.assertEqual(push(st, "So f('abc', 1) == 'cab'.\n"), [])   # the same value while its act is open: not offered twice
        apply_cut(st, det, f)
        self.assertEqual((det.n_steers, det.steered), (1, {"'cab'"}))

    def test_the_driver_tells_the_reader(self):
        text = "Rotate.\nSo f('abc', 1) == 'cab'.\n"
        r = Driver._rollout(Driver(), code_check=True)
        det = CC.for_rollout(r, check=True)
        st = stream(det)
        f, = push(st, text)
        arb = Arbiter()
        arb.decide([f], PlanState('none'), tail=tuple(st.tokens[f.at - 3:f.at + 1]))
        act = arb.take()
        r.stream_hook = lambda _r: act
        r.take(TOK.encode(text))
        self.assertTrue(det.acted)
        self.assertEqual(det.reader_counts['applied: step back and steer'], 1)


class SoftwaresLine(unittest.TestCase):
    """docs/failures.md S22 (live, py2gen-151#1): (a) stepped back and steered the box value, then read that steered line as a stated
    output and closed on it, a close on a value the model never stated. The line an applied steer is on holds software's tokens and
    is not read; V1's close on it is its own explicit act (--code-steer-close), and its reply value is reported beside the close."""
    def test_the_steered_line_is_not_read(self):
        for kw in (dict(check=True), dict(steer=True)):
            with self.subTest(kw), mock.patch.dict(trust_gate.FORMS, TRUSTED):
                det = detector(**kw)
                det.acted = False
                st = stream(det)
                f, = push(st, "So f('abc', 1) == 'cab'.\n")
                apply_cut(st, det, f)
                det.acted = False   # even with (a)'s latch open, the steered line gives no close
                self.assertEqual(push(st, f.detail['steer'][0] + ".\n"), [])
                self.assertEqual(det.reader_counts['not read: the line holds the value software steered'], 1)
                # the next line is the model's own again
                got = push(st, "So f('abc', 1) == 'bca'.\n")
                self.assertEqual([g.kind for g in got], ['close'] if kw.get('check') else [])

    def test_the_audit_reports_the_reply_value_beside_the_close(self):
        box = {'cx-1': record()}
        close = dict(kind='verified candidate close', value=BOX, route=CC.FORM, after_steer=True)
        recs = [dict(id='cx-1', right=False, text="t\n</think>\n\n[ANSWER]\nassert f('abc', 1) == 'cab'\n[/ANSWER]", events=[close]),
                dict(id='cx-1', right=True, text="t\n</think>\n\n[ANSWER]\nassert f('abc', 1) == 'bca'\n[/ANSWER]",
                     events=[dict(close, after_steer=None)])]
        a = CC.audit(recs, box)
        self.assertEqual((a['wrong']['closes_reply_differs'], a['wrong']['closes_after_steer'], a['right']['closes_reply_equal']),
                         (1, 1, 1))


class Driver(unittest.TestCase):
    def _rollout(self, rec=None, **kw):
        arm = tir4b.Arm(channel=True, **kw)
        arm.code_box = {'cx-1': rec if rec is not None else record()}
        return tir4b.Rollout(row(), 0, PROMPT, arm, IDS, TOK, seed=1)

    def _act(self, text, det):
        st = stream(det)
        f, = push(st, text)
        arb = Arbiter()
        arb.decide([f], PlanState('none'), tail=tuple(st.tokens[f.at - 3:f.at + 1]))
        return arb.take()

    def test_the_step_back_the_queued_value_and_the_event(self):
        text = "Rotate.\nSo f('abc', 1) == 'cab'.\n"
        act = self._act(text, detector(steer=True))
        r = self._rollout(code_steer=True)
        r.stream_hook = lambda _r: act
        r.take(TOK.encode(text))
        self.assertEqual(r.text() + r.steer_queue[0][0], "Rotate.\nSo f('abc', 1) == " + BOX)
        self.assertEqual(r.steer_queue[0][1], CC.KIND)
        lead = r.steer_queue[0][0]
        plan = Planner(r, PIECES).pending()
        self.assertEqual((plan.text, plan.kind, plan.mode), (lead, CC.KIND, 'force'))
        ev, = [e for e in r.events if e['kind'] == CC.KIND]
        self.assertEqual((ev['stated'], ev['box']), ("'cab'", BOX))
        evs = [dict(e) for e in r.events] + [dict(kind='steered value', what=CC.KIND, value=BOX, done=True, kinds=['force'])]
        tir4b.mark_applied(evs)
        got, = [e for e in evs if e['kind'] == CC.KIND]
        self.assertEqual((got['applied'], got['steer']), (True, 'inserted and forced'))

    def test_a_steered_value_that_is_not_the_box_s_stops_the_mechanism(self):
        text = "So f('abc', 1) == 'cab'.\n"
        act = self._act(text, detector(steer=True))
        bad = act._replace(steer=(' ' + "'bcx'", CC.KIND, '', "'bcx'"))
        r = self._rollout(code_steer=True)
        r.stream_hook = lambda _r: bad
        r.take(TOK.encode(text))
        self.assertEqual(r.text(), text)   # nothing cut
        self.assertEqual(r.steer_queue, [])
        self.assertTrue([e for e in r.events if e['kind'] == 'code output refused'])
        self.assertTrue(r.code_stopped)

    def test_the_close_asks_the_gate_where_it_is_applied(self):
        text = "So f('abc', 1) == 'bca'.\n"
        # the default since the developer moved the form (2026-12-02): no patch, the close applied
        act = self._act(text, detector(check=True))
        r = self._rollout(code_check=True)
        r.stream_hook = lambda _r: act
        r.take(TOK.encode(text))
        self.assertEqual(r.phase, 'answer')
        ev, = [e for e in r.events if e['kind'] == 'verified candidate close']
        self.assertEqual((ev['value'], ev['route']), ("'bca'", 'program output'))
        # the same act, the form untrusted where it is applied: refused, nothing cut
        with mock.patch.dict(trust_gate.FORMS, UNTRUSTED):
            r = self._rollout(code_check=True)
            r.stream_hook = lambda _r: act
            r.take(TOK.encode(text))
        self.assertEqual(r.phase, 'think')
        self.assertTrue([e for e in r.events if e['kind'] == 'stream action refused' and e['why'] == 'the trust gate'])


class Answer(unittest.TestCase):
    def test_c_written_by_default_since_the_developer_moved_the_form(self):
        # developer, 2026-12-02: the form program output trusted, so (c) writes with no patch
        arm = tir4b.Arm(code_answer=True)
        arm.code_box = {'cx-1': record()}
        r = tir4b.Rollout(row(), 0, PROMPT, arm, IDS, TOK, seed=1)
        self.assertEqual(r.finish, 'stop')
        ev, = [e for e in r.events if e['kind'] == 'exact answer']
        self.assertEqual(ev['value'], BOX)
        rec = r.record(suite_score.right)
        self.assertEqual(rec['answer_class'], answer_class.WRITTEN_BY_SOFTWARE)
        self.assertEqual(answer_class.written_sub(rec), 'software_computation')

    def test_c_answered_at_once_in_the_set_s_form(self):
        with mock.patch.dict(trust_gate.FORMS, TRUSTED):
            arm = tir4b.Arm(code_answer=True)
            arm.code_box = {'cx-1': record()}
            r = tir4b.Rollout(row(), 0, PROMPT, arm, IDS, TOK, seed=1)
        self.assertEqual(r.finish, 'stop')
        self.assertTrue(r.text().startswith(tir4b.CLOSE + f'assert f({INPUT}) == {BOX}'))
        rec = r.record(suite_score.right)
        self.assertTrue(rec['right'])
        self.assertEqual(rec['answer_class'], answer_class.WRITTEN_BY_SOFTWARE)
        self.assertEqual(answer_class.written_sub(rec), 'software_computation')

    def test_c_no_write_while_untrusted_or_without_a_box_value(self):
        for rec, form in ((record(), UNTRUSTED), (record(BOX, status='raised'), TRUSTED)):
            with mock.patch.dict(trust_gate.FORMS, form):
                arm = tir4b.Arm(code_answer=True)
                arm.code_box = {'cx-1': rec}
                r = tir4b.Rollout(row(), 0, PROMPT, arm, IDS, TOK, seed=1)
            self.assertIsNone(r.finish)
            self.assertEqual(r.text(), '')
            self.assertTrue(r.dcount['code answer'])


class Class(unittest.TestCase):
    def _rec(self, reply, value=BOX, done=True):
        events = [dict(kind=CC.KIND, stated="'cab'", box=value), dict(kind='steered value', what=CC.KIND, value=value, done=done)]
        tir4b.mark_applied(events)   # as Rollout.record does: a steer that did not finish is not applied
        return dict(suite='code_output', text='thinking\n</think>\n\n' + reply, events=events)

    def test_guided_when_the_answer_is_the_steered_value(self):
        self.assertEqual(answer_class.classify_answer(self._rec(f"assert f({INPUT}) == 'bca'")), answer_class.GUIDED_BY_SOFTWARE)
        self.assertEqual(answer_class.classify_answer(self._rec("[ANSWER]\nassert f('abc', 1) == \"bca\"\n[/ANSWER]")),
                         answer_class.GUIDED_BY_SOFTWARE)

    def test_the_model_s_own_otherwise(self):
        for rec in (self._rec("assert f('abc', 1) == 'cab'"), self._rec("assert f('abc', 1) == 'bca'", done=False)):
            self.assertEqual(answer_class.classify_answer(rec), answer_class.MODEL_OWN)
        close = dict(suite='code_output', text="t\n</think>\n\nassert f('abc', 1) == 'bca'",
                     events=[dict(kind='verified candidate close', value=BOX, route=CC.FORM)])
        self.assertEqual(answer_class.classify_answer(close), answer_class.MODEL_OWN)

    def test_audit(self):
        box = {'cx-1': record()}
        recs = [dict(self._rec("assert f('abc', 1) == 'bca'"), id='cx-1', right=True),
                dict(self._rec("assert f('abc', 1) == 'cab'", value="'cab'"), id='cx-1', right=False)]
        a = CC.audit(recs, box)
        self.assertEqual((a['right']['steered_right'], a['right']['steered_wrong']), (1, 0))
        self.assertEqual((a['wrong']['steered_right'], a['wrong']['steered_wrong']), (0, 1))


class BlockParse(unittest.TestCase):
    def test_counts_python_blocks_closed_in_the_thinking(self):
        det = CC.BlockParse()
        st = stream(det)
        push(st, '```python\nx = (1,\n```\nok\n```python\ny = 2\n```\n```\nnot python(\n```\n')
        self.assertEqual(dict(det.reader_counts), {'blocks': 2, 'parsed': 1, 'does not parse': 1})
        self.assertFalse(det.acts)


class Voice(unittest.TestCase):
    def test_the_texts_hold_nothing_but_python_notation(self):
        """The steered value and (c)'s answer: the rule of voice finds nothing once the literal is set aside (a list's brackets
        are Python notation, read as TAG's anchored bracket only when the value stands alone)."""
        for v in (BOX, "[1, 'a']", "{'k': [2]}", '(1, 2)', 'True', '-3.5'):
            for text in (' ' + v, CC.answer_text(INPUT, v)):
                with self.subTest(text):
                    self.assertEqual(breaks(text.replace(v, 'X')), [])


class Flags(unittest.TestCase):
    def _args(self, **kw):
        base = dict(channel=True, stream_detect=True, stream_act=False, code_check=True)
        base.update(kw)
        return type('A', (), base)()

    def test_needs_the_stream(self):
        tir4b.stream_flags(self._args())
        for kw in (dict(stream_detect=False), dict(no_think=True), dict(code_check=False, code_steer=True, stream_detect=False),
                   dict(code_check=False, block_parse=True, stream_detect=False), dict(code_check=False, code_answer=True, no_think=True)):
            with self.subTest(kw):
                with self.assertRaises(SystemExit):
                    tir4b.stream_flags(self._args(**kw))


class V1SteerClose(unittest.TestCase):
    """PY4 (b) V1 (--code-steer-close, ruling 13): the plan carries the rest of the model's own line, and the steered line read equal to
    the box value closes the thinking through the trust gate."""
    def _det(self, **kw):
        rec = record()
        return CC.CodeCheck(QUESTION, rec, steer=True, close_after=True,
                            gate=lambda v: trust_gate.program_act_allowed('close', QUESTION, v, rec), **kw)

    def test_the_plan_carries_the_line_s_end(self):
        for line, tail in (("So f('abc', 1) == 'cab'.\n", '.\n'), ("The output is **'cab'**\n", '**\n'),
                           ("So f('abc', 1) == `'cab'`.\n", '`.\n'), ("f('abc', 1) == 'cab'\n", '\n')):
            with self.subTest(line):
                det = self._det()
                st = stream(det)
                f, = push(st, 'Rotate.\n' + line)
                cut = f.at + 1 - f.detail['back']
                self.assertEqual(f.detail['steer'][0][-len(tail):], tail)
                # the line reads as the model's own line with the box value in the stated value's place
                self.assertEqual(TOK.decode(st.tokens[:cut]) + f.detail['steer'][0], 'Rotate.\n' + line.replace("'cab'", BOX))
                self.assertEqual(f.detail['steer'][3], BOX)   # the value checked again is the record's repr itself
                self.assertTrue(CC.steer_ok(record(), f.detail['steer'][3]))

    def test_b_without_v1_steers_the_value_alone(self):
        det = detector(steer=True)
        f, = push(stream(det), "So f('abc', 1) == 'cab'.\n")
        self.assertTrue(f.detail['steer'][0].endswith(BOX))

    def test_the_steered_line_read_equal_closes_once(self):
        with mock.patch.dict(trust_gate.FORMS, TRUSTED):
            det = self._det()
            st = stream(det)
            f, = push(st, "So f('abc', 1) == 'cab'.\n")
            apply_cut(st, det, f)   # the driver's cut: the step back applied, the stream rebuilt
            g, = push(st, f.detail['steer'][0])
            self.assertEqual((g.kind, g.detail['back'], g.detail['info']['after_steer'], g.detail['info']['route']),
                             ('close', 0, True, CC.FORM))
            apply_cut(st, det, g)   # the close applied: the stream rebuilt again
            self.assertEqual(push(st, "\nSo f('abc', 1) == 'bca'.\n"), [])   # one close, after the steer only

    def test_an_offer_the_request_went_past_is_kept_and_only_the_steered_line_closes(self):
        """The request goes on past the offered line before the driver takes the action (the gate set code-steer-close, the fake's
        replay): the offer is kept for the rebuild; the close then needs the steered line itself."""
        with mock.patch.dict(trust_gate.FORMS, TRUSTED):
            det = self._det()
            st = stream(det)
            f, = push(st, "So f('abc', 1) == 'cab'.\n")
            push(st, 'That is the rotation.\n')   # the same request, a line past the offer
            apply_cut(st, det, f)
            g, = push(st, f.detail['steer'][0])
            self.assertTrue(g.detail['info']['after_steer'])
            # another line in the steered line's place (the driver did not apply the plan): no close, even if equal
            det = self._det()
            st = stream(det)
            f, = push(st, "So f('abc', 1) == 'cab'.\n")
            apply_cut(st, det, f)
            self.assertEqual(push(st, "'bca' it is, f('abc', 1) == 'bca'\n"), [])
        self.assertEqual(det.reader_counts['V1 no close: the line after the cut is not the steered line'], 1)

    def test_no_close_when_the_line_after_the_steer_is_not_the_box_value(self):
        det = self._det()
        st = stream(det)
        f, = push(st, "So f('abc', 1) == 'cab'.\n")
        apply_cut(st, det, f)
        self.assertEqual(push(st, " 'bca', I think, but let me look again.\n"), [])   # words after the steered value
        self.assertEqual(det.reader_counts['V1 no close: the line after the cut is not the steered line'], 1)
        det.seed("'cab'", close_next=True)   # no expected line (a fork's line cut at 300): the reader's own read decides
        self.assertEqual(push(st, "So f('abc', 1) == 'bca', I think, but let me look again.\n"), [])
        got = [k for k, v in det.reader_counts.items() if k.startswith('V1 no close: the steered line is not read') and v]
        self.assertEqual(got, ['V1 no close: the steered line is not read (the rest of the line is no literal)'])

    def test_the_close_is_refused_by_the_gate_while_untrusted(self):
        with mock.patch.dict(trust_gate.FORMS, UNTRUSTED):
            det = self._det()
            st = stream(det)
            f, = push(st, "So f('abc', 1) == 'cab'.\n")
            apply_cut(st, det, f)
            self.assertEqual(push(st, f.detail['steer'][0]), [])
        self.assertEqual(det.reader_counts['V1 no close: the trust gate'], 1)

    def test_the_driver_closes_through_the_gate_and_the_answer_is_guided(self):
        r = Driver._rollout(Driver(), code_steer=True, code_steer_close=True)
        det = self._det()
        st = stream(det)
        f, = push(st, "So f('abc', 1) == 'bca'.\n") or [None]   # an equal line with no steer before it: no close
        self.assertIsNone(f)
        det.close_next = True   # as after an applied steer
        g, = push(st, "So f('abc', 1) == 'bca'.\n")
        arb = Arbiter()
        arb.decide([g], PlanState('none'), tail=tuple(st.tokens[g.at - 3:g.at + 1]))
        act = arb.take()
        r.stream_hook = lambda _r: act
        r.take(TOK.encode("So f('abc', 1) == 'bca'.\nSo f('abc', 1) == 'bca'.\n"))
        self.assertEqual(r.phase, 'answer')
        ev, = [e for e in r.events if e['kind'] == 'verified candidate close']
        self.assertEqual((ev['value'], ev['route'], ev['after_steer']), (BOX, CC.FORM, True))
        rec = dict(suite='code_output', text="t\n</think>\n\nassert f('abc', 1) == 'bca'",
                   events=[dict(kind=CC.KIND, stated="'cab'", box=BOX),
                           dict(kind='steered value', what=CC.KIND, value=BOX, done=True), ev])
        tir4b.mark_applied(rec['events'])
        self.assertEqual(answer_class.classify_answer(rec), answer_class.GUIDED_BY_SOFTWARE)

    def test_the_close_applied_after_the_driver_took_the_models_close(self):
        # the service lags the shim (LANTA, 2026-12-15): the reply that wrote the model's own `</think>` was taken before the close
        # was read; the cut at the steered line takes that `</think>` with it, so the thinking is open again and V1 closes it
        r = Driver._rollout(Driver(), code_steer=True, code_steer_close=True)
        det = self._det()
        st = stream(det)
        push(st, "So f('abc', 1) == 'bca'.\n")
        det.close_next = True   # as after an applied steer
        g, = push(st, "So f('abc', 1) == 'bca'.\n")
        arb = Arbiter()
        arb.decide([g], PlanState('none'), tail=tuple(st.tokens[g.at - 3:g.at + 1]))
        act = arb.take()
        lines = "So f('abc', 1) == 'bca'.\nSo f('abc', 1) == 'bca'.\n"
        r.take(TOK.encode(lines + '</think>'))
        self.assertEqual(r.phase, 'answer')
        r.stream_hook = lambda _r: act
        r.take(TOK.encode("\n\nassert f('abc', 1) == 'bca'"))
        ev, = [e for e in r.events if e['kind'] == 'verified candidate close']
        self.assertEqual((ev['value'], ev['after_steer'], r.phase), (BOX, True, 'answer'))
        self.assertTrue(r.text().startswith(lines))
        self.assertEqual(r.text().count('</think>'), 1)

    def test_no_think_a_cut_past_a_close_the_reply_wrote_stays_in_the_answer(self):
        # --no-think: the thinking closed in the prompt; a `</think>` the reply writes is answer text, so a cut that removes it
        # does not open a thinking (the restore above is for the thinking's own close only)
        arm = tir4b.Arm(channel=True)
        arm.code_box = {'cx-1': record()}
        r = tir4b.Rollout(row(), 0, PROMPT, arm, IDS, TOK, seed=1, thinking=False)
        text = "So f('abc', 1) == 'bca'.\n"
        r.take(TOK.encode(text + '</think>'))
        act = Action('step back', len(TOK.encode(text)) - 1, 0, None, 'a reader', tuple(TOK.encode(text)[-4:]))
        r.stream_hook = lambda _r: act
        r.take(TOK.encode('\n\nmore'))
        self.assertEqual(r.phase, 'answer')

    def test_the_fork_seed_commits_the_first_act(self):
        det = self._det()
        det.seed("'cab'", close_next=True)
        self.assertEqual((det.n_steers, det.close_next, det.steered), (1, True, {"'cab'"}))


class V2Slot(unittest.TestCase):
    """PY4 (b) V2 (--code-raise, ruling 13): the call's output slot read by `stated` itself with the box value in it; the planner raises
    the box value there (mode raise)."""
    def _det(self, before=''):
        det = detector()
        st = stream(det)
        push(st, before)
        return det

    def test_slots(self):
        det = self._det('Rotate.\n')
        for line, sep in (("So f('abc', 1) ==", ' '), ("So f('abc', 1) == ", ''), ('The output is', ' '), ('the output:', ' '),
                          ("f('abc', 1) returns", ' '), ("f('abc', 1) ->", ' ')):
            with self.subTest(line):
                self.assertEqual(det.slot_at(line)[0], sep)

    def test_not_slots(self):
        det = self._det('Rotate.\n')
        for line in ("So f('abc', 2) ==", 'If the output is', 'Whether the output is', 'For example, the output is',
                     "So f('abc', 1)", 'The output', "So f('abc', 1) == 'b", '```python', "x = f('abc', 1) ==" + ' 1 +'):
            with self.subTest(line):
                self.assertIsNone(det.slot_at(line)[0])

    def test_no_slot_in_a_fence_or_after_another_call(self):
        self.assertIsNone(self._det('```python\n').slot_at("f('abc', 1) ==")[0])
        self.assertIsNone(self._det("Now f('xyz', 2) is next.\n").slot_at('the output is')[0])
        self.assertEqual(self._det("Now f('xyz', 2) is next.\n\n").slot_at('the output is')[0], ' ')   # a new paragraph

    def test_a_box_value_one_of_the_examples_gives_is_no_slot(self):
        code = 'def f(s, n):\n    return 17'   # the box value is the first example's output (17): two readings, no slot
        q = make_direct_output_prompt(code, INPUT)
        det = CC.CodeCheck(q, record('17', code=code), steer=True)
        self.assertEqual(det.slot_at("So f('abc', 1) =="), (None, "a value one of the question's examples gives (two readings)"))

    def test_no_box_value_no_slot(self):
        det = CC.CodeCheck(QUESTION, record(status='raised'), steer=True)
        self.assertEqual(det.slot_at("So f('abc', 1) =="), (None, 'no usable box value'))

    def test_slot_triggers_cover_every_alternative_of_the_reader(self):
        import re
        alts = re.findall(r'\\b(\w+)\\b\|?', CC._CALL_VERB.pattern) + ['==', '->', '→', ':']
        for a in ('is', 'be', 'returns', 'return', 'gives', 'to', '==', '=', '->', '→', ':'):
            self.assertTrue(any(a.endswith(e) for e in CC.SLOT_ENDS), a)
        for word in [w.split()[-1] for w in re.findall(r'(?:is|would be|will be|should be|returns|would return|will return|'
                                                         r'evaluates to|gives)', CC._CALL_VERB.pattern + CC._PHRASE.pattern)]:
            self.assertIn(word, CC.SLOT_ENDS)
        self.assertTrue(alts)
        got = CC.slot_triggers(['==', ' ==', ' is', 'this', ' to', 'tomato', ':', ' be', 'abc', ' returns'])
        self.assertEqual(got, {0, 1, 2, 4, 6, 7, 9})

    def test_the_planner_raises_the_box_value_at_the_slot(self):
        r = Driver._rollout(Driver(), code_raise=True)
        det = CC.for_rollout(r)
        push(stream(det), 'Rotate.\n')
        self.assertIs(r.code_reader, det)
        plan = Planner(r, PIECES).on_trigger("Rotate.\nSo f('abc', 1) ==", 'think')
        self.assertEqual((plan.text, plan.kind, plan.mode, plan.value), (' ' + BOX, CC.RAISE_KIND, 'raise', BOX))
        self.assertIsNone(Planner(r, PIECES).on_trigger("Rotate.\nSo f('abc', 2) ==", 'think'))
        self.assertIsNone(Planner(r, PIECES).on_trigger("Rotate.\nSo f('abc', 1) ==", 'answer'))
        off = Driver._rollout(Driver())   # the flag off: nothing
        CC.for_rollout(off)
        self.assertIsNone(Planner(off, PIECES).on_trigger("So f('abc', 1) ==", 'think'))

    def test_v2_alone_never_acts_on_a_stated_value(self):
        det = CC.CodeCheck(QUESTION, record())
        self.assertEqual(push(stream(det), "So f('abc', 1) == 'cab'.\nSo f('abc', 1) == 'bca'.\n"), [])

    def test_the_fork_s_raise_comes_through_the_pending_queue(self):
        r = Driver._rollout(Driver(), code_raise=True)
        r.queue_steer((' ' + BOX, CC.RAISE_KIND, f'f({INPUT})', BOX))
        plan = Planner(r, PIECES).pending()
        self.assertEqual((plan.text, plan.kind, plan.mode), (' ' + BOX, CC.RAISE_KIND, 'raise'))


class V3Repeat(unittest.TestCase):
    """PY4 (b) V3 (--code-repeat, ruling 13): a value proved false is stepped back on again (by value), bounded by MAX_ACTS; at a later
    slot the box value is steered softly, a value proved false lowered where the box value does not need its first tokens."""
    def test_b_never_twice_v3_again_by_value(self):
        det = detector(steer=True)
        st = stream(det)
        f, = push(st, "So f('abc', 1) == 'cab'.\n")
        apply_cut(st, det, f)
        self.assertEqual(push(st, "\nSo f('abc', 1) == 'cab'.\n"), [])   # (b) as measured
        rep = CC.CodeCheck(QUESTION, record(), steer=True, repeat=True)
        st = stream(rep)
        f, = push(st, "So f('abc', 1) == 'cab'.\n")
        apply_cut(st, rep, f)
        f, = push(st, '\nSo f(\'abc\', 1) == "cab".\n')   # the same value in other quotes: stepped back on again
        self.assertEqual(f.kind, 'step back')
        self.assertEqual(rep.reader_counts['V3: a value proved false restated, stepped back on again'], 1)

    def test_the_bound(self):
        rep = CC.CodeCheck(QUESTION, record(), steer=True, repeat=True)
        st = stream(rep)
        for _ in range(CC.MAX_ACTS):
            f, = push(st, "\nSo f('abc', 1) == 'cab'.\n")
            apply_cut(st, rep, f)
        self.assertEqual(push(st, "\nSo f('abc', 1) == 'cab'.\n"), [])
        self.assertEqual(rep.reader_counts['V3 declined: the bound (MAX_ACTS step backs an answer)'], 1)

    def test_the_later_slot_steers_the_box_value_softly_and_lowers_the_false_value(self):
        from tools.igc.mip_planner import WRONG_BAN
        r = Driver._rollout(Driver(), code_steer=True, code_repeat=True)
        det = CC.for_rollout(r, steer=True, repeat=True)
        self.assertIsNone(Planner(r, PIECES).on_trigger("So f('abc', 1) ==", 'think'))   # nothing proved false yet: no plan
        st = stream(det)
        f, = push(st, "So f('abc', 1) == [1].\n")   # a list stated where the box value is a string
        apply_cut(st, det, f)
        plan = Planner(r, PIECES).on_trigger("So f('abc', 1) == [1].\nThus f('abc', 1) ==", 'think')
        self.assertEqual((plan.text, plan.kind, plan.mode, plan.value), (' ' + BOX, CC.SUPPRESS_KIND, 'force', BOX))
        self.assertTrue(plan.soft)   # the leading nodes soft: a word is the model's own, as --suppress-wrong's plan
        low, = plan.bias
        need = set(plan.dag.allowed(0))
        self.assertTrue(low and not set(low) & need)   # never a token the box value needs
        self.assertIn(TOK.encode('[')[0], low)
        self.assertEqual(set(low.values()), {WRONG_BAN})

    def test_nothing_lowered_when_every_first_token_begins_the_box_value_too(self):
        r = Driver._rollout(Driver(), code_steer=True, code_repeat=True)
        det = CC.for_rollout(r, steer=True, repeat=True)
        st = stream(det)
        f, = push(st, "So f('abc', 1) == 'cab'.\n")   # a string as the box value: both open with ` ` and `'`
        apply_cut(st, det, f)
        plan = Planner(r, PIECES).on_trigger("So f('abc', 1) == 'cab'.\nThus f('abc', 1) ==", 'think')
        self.assertEqual((plan.kind, tuple(plan.bias)), (CC.SUPPRESS_KIND, ()))


class VariantFlags(unittest.TestCase):
    def _args(self, **kw):
        base = dict(channel=True, stream_detect=True, stream_act=False, code_steer=True)
        base.update(kw)
        return type('A', (), base)()

    def test_v1_v3_need_code_steer_and_v2_the_stream(self):
        for kw in (dict(code_steer_close=True), dict(code_repeat=True), dict(code_raise=True)):
            tir4b.stream_flags(self._args(**kw))
        for kw in (dict(code_steer=False, code_steer_close=True), dict(code_steer=False, code_repeat=True),
                   dict(code_steer=False, code_raise=True, stream_detect=False)):
            with self.subTest(kw):
                with self.assertRaises(SystemExit):
                    tir4b.stream_flags(self._args(**kw))


class ForkArms(unittest.TestCase):
    """fork_probe's kind code: v1 finds its act again with the line's end and seeds the reader; v2 queues the raise; modes checked."""
    def _row(self, text, mode='steer'):
        det = detector(steer=True)
        st = stream(det)
        f, = push(st, text)
        return dict(id='cx-1', sample=0, question=QUESTION, answer=BOX, box=record(), mode=mode, prompt_ids=list(PROMPT),
                    prefix_ids=list(st.tokens), act=dict(kind=f.kind, at=f.at, back=f.detail['back'], steer=list(f.detail['steer']),
                                                         info=f.detail['info']))

    def test_v1_and_v3(self):
        from tools.igc import fork_probe
        row = self._row("Rotate.\nSo f('abc', 1) == 'cab'.\n")
        r = fork_probe.build_code_rollout(row, 0, 1, 'v1', IDS, TOK)
        self.assertEqual(r.text() + r.steer_queue[0][0], "Rotate.\nSo f('abc', 1) == " + BOX + '.\n')
        self.assertEqual(r.code_seed, dict(stated="'cab'", close_next=True, expect="So f('abc', 1) == " + BOX + '.'))
        self.assertEqual((r.arm.code_steer, r.arm.code_steer_close), (True, True))
        r = fork_probe.build_code_rollout(row, 0, 1, 'v3', IDS, TOK)
        self.assertEqual(r.text() + r.steer_queue[0][0], "Rotate.\nSo f('abc', 1) == " + BOX)
        self.assertEqual((r.code_seed['close_next'], r.arm.code_repeat), (False, True))
        r = fork_probe.build_code_rollout(row, 0, 1, 'act', IDS, TOK)
        self.assertFalse(hasattr(r, 'code_seed'))   # the arm as measured: no reader on the fork
        r = fork_probe.build_code_rollout(row, 0, 1, 'act', IDS, TOK, detect=True)
        self.assertEqual(r.code_seed['stated'], "'cab'")
        self.assertEqual(fork_probe.code_flags('none', detect=True), dict(code_steer=True))
        self.assertEqual(fork_probe.code_flags('none'), {})

    def test_v2_on_a_slot_fork(self):
        from tools.igc import fork_probe
        row = dict(id='cx-1', sample=0, question=QUESTION, answer=BOX, box=record(), mode='slot', sep=' ', act=None,
                   prompt_ids=list(PROMPT), prefix_ids=TOK.encode("Rotate.\nSo f('abc', 1) =="))
        r = fork_probe.build_code_rollout(row, 0, 1, 'v2', IDS, TOK)
        self.assertEqual(r.steer_queue, [(' ' + BOX, CC.RAISE_KIND, f'f({INPUT})', BOX)])
        with self.assertRaises(ValueError):
            fork_probe.build_code_rollout(row, 0, 1, 'v1', IDS, TOK)   # v1 runs on (b)'s forks only
        with self.assertRaises(ValueError):
            fork_probe.build_code_rollout(dict(row, mode='steer'), 0, 1, 'v2', IDS, TOK)


class SlotReplay(unittest.TestCase):
    """scripts/pc/py4_replay.slots_of and py4_fork_bank.slot_fork on a stored answer (the stand-in tokenizer)."""
    def test_slots_and_the_slot_fork(self):
        from scripts.pc import py4_fork_bank as B, py4_replay as R
        text = "Rotate.\nIf the output is odd.\nSo f('abc', 1) == 'cab'.\n</think>\n\nx"
        ids = TOK.encode(text)
        trig = {i for i, p in enumerate(PIECES) if p.rstrip().endswith(CC.SLOT_ENDS)}
        slots = R.slots_of(ids, row(), record(), TOK, set(LINES), CLOSE, trig)
        # the stand-in tokenizer writes `==` as two tokens, `=` then `=`: each ends a slot (`f(x) = v` reads too); the fork takes the first
        self.assertEqual([(s['line'], s['sep'], s['then']) for s in slots], [(2, ' ', 'differs')] * 2)
        ans = dict(id='cx-1', sample=0, prompt_ids=list(PROMPT), out_ids=ids, right=False, finish='stop')
        f = B.slot_fork(ans, row(), record(), TOK, set(LINES), CLOSE, trig)
        self.assertEqual((f['mode'], f['slot_then'], TOK.decode(f['prefix_ids'])), ('slot', 'differs', "Rotate.\nIf the output is odd.\n"
                                                                                                       "So f('abc', 1) ="))
        s = B.summary([f, dict(f, orig_right=True, sample=1)])
        self.assertEqual((s['slot']['forks'], s['safety']['forks'], s['safety']['ids']), (2, 1, ['cx-1#1']))


class SendBack(unittest.TestCase):
    """PY4d --code-return (ruling 13; the 2026-11-26 ruling "an answer the model wrote that software proves false may be sent back
    to the thinking with the reason"): the final answer's value, read by the set's own scorer (suite_score.code_expression), against
    the box value by the set's `==`; unequal: the answer is cut, the `</think>` with it, and the false side alone put in the thinking
    (`f(<input>) != <stated>.`, never the box value), at most tir4b.ROUTE_RETURNS times; equal, unread or no usable box: no act."""
    REPLY = "\n\n[ANSWER]\nassert f('abc', 1) == 'cab'\n[/ANSWER]"

    def test_the_fact_of_a_false_answer(self):
        got = CC.returned_fact('think\n</think>' + self.REPLY, record())
        self.assertEqual((got.fact, got.stated, got.why), ("f('abc', 1) != 'cab'.", "'cab'", 'false'))
        for reply in ("\n\nassert f('abc', 1) == 'cab'", "\n\nSo f('abc', 1) returns 'cab'."):   # the scorer's `==` / returns path
            with self.subTest(reply):
                self.assertEqual(CC.returned_fact('t\n</think>' + reply, record()).fact, "f('abc', 1) != 'cab'.")

    def test_no_fact_when_equal_unread_or_unusable(self):
        cases = (('t\n</think>' + self.REPLY.replace("'cab'", BOX), record(), 'equal'),
                 ('t\n</think>' + self.REPLY.replace("'cab'", '"bca"'), record(), 'equal'),   # the set's `==`
                 ('t\n</think>\n\nI do not know.', record(), 'no value read'),
                 ('t\n</think>\n\n[ANSWER]\nassert f(1) == g(2)\n[/ANSWER]', record(), 'no value read'),
                 ('no close yet ' + self.REPLY, record(), 'no final answer'),
                 ('t\n</think>' + self.REPLY, record(BOX, status='raised'), 'no usable box value'),
                 ('t\n</think>' + self.REPLY, None, 'no usable box value'),
                 ("t\n</think>\n\n[ANSWER]\nassert f('abc', 1) == ['a',\n 'b']\n[/ANSWER]", record(), 'no value read'),
                 ("t\n</think>\n\n```python\n['a',\n 'b']\n```", record(), 'the value spans lines'))
        for text, rec, why in cases:
            with self.subTest(why=why, text=text):
                got = CC.returned_fact(text, rec)
                self.assertIsNone(got.fact)
                self.assertEqual(got.why, why)

    def test_the_gate_licenses_return_on_a_false_literal_only(self):
        rec, ok = record(), trust_gate.program_act_allowed
        self.assertEqual(ok('return', QUESTION, "'cab'", rec), (True, 'program output'))
        self.assertFalse(ok('return', QUESTION, BOX, rec)[0])
        self.assertFalse(ok('return', QUESTION, '"bca"', rec)[0])            # equal by the set's `==`: not false
        self.assertFalse(ok('return', QUESTION, 'g(2)', rec)[0])             # no literal: unknown, never false
        self.assertFalse(ok('return', QUESTION, "'cab'", record(BOX, status='raised'))[0])
        self.assertFalse(ok('return', make_direct_output_prompt(CODE, "'abd', 1"), "'cab'", rec)[0])
        self.assertFalse(ok('wrong_path', QUESTION, "'cab'", rec)[0])        # a path-false line stays unlicensed on this form
        with mock.patch.dict(trust_gate.FORMS, UNTRUSTED):
            self.assertFalse(ok('return', QUESTION, "'cab'", rec)[0])

    def _rollout(self, rec=None, **kw):
        arm = tir4b.Arm(code_return=True, **kw)
        arm.code_box = {'cx-1': rec if rec is not None else record()}
        return tir4b.Rollout(row(), 0, PROMPT, arm, IDS, TOK, seed=1)

    def _answer(self, r, reply):
        r.take(TOK.encode('Rotate.\n') + [IDS.think_close])
        r.take(TOK.encode(reply) + [sorted(IDS.ends)[0]])

    def test_a_false_answer_goes_back_with_its_fact_then_stands_at_the_bound(self):
        r = self._rollout()
        self._answer(r, self.REPLY)
        self.assertIsNone(r.finish)
        self.assertEqual(r.phase, 'think')
        self.assertNotIn('</think>', r.text())
        self.assertTrue(r.text().endswith("Rotate.\nf('abc', 1) != 'cab'.\n"), r.text())
        ev, = [e for e in r.events if e['kind'] == CC.RETURN_KIND]
        self.assertEqual((ev['stated'], ev['returns'], ev['fact']), ("'cab'", 1, "f('abc', 1) != 'cab'."))
        self.assertNotIn('value', ev)   # the false side only: the box value is never in the line
        self.assertNotIn(BOX, r.text())
        self._answer(r, self.REPLY)
        self.assertEqual(r.code_returns, tir4b.ROUTE_RETURNS)
        self._answer(r, self.REPLY)   # at the bound: the answer stands
        self.assertEqual(r.finish, 'stop')
        self.assertEqual(r.dcount['code return']['held: the bound'], 1)

    def test_a_right_unread_or_unusable_answer_stands_and_off_by_default(self):
        for rec, reply, kw in ((None, self.REPLY.replace("'cab'", BOX), {}), (None, '\n\nNo idea.', {}),
                               (record(BOX, status='raised'), self.REPLY, {}), (None, self.REPLY, dict(code_return=False))):
            with self.subTest(reply=reply, kw=kw):
                arm = tir4b.Arm(**dict(dict(code_return=True), **kw))
                arm.code_box = {'cx-1': rec if rec is not None else record()}
                r = tir4b.Rollout(row(), 0, PROMPT, arm, IDS, TOK, seed=1)
                self._answer(r, reply)
                self.assertEqual(r.finish, 'stop')
                self.assertFalse([e for e in r.events if e['kind'] == CC.RETURN_KIND])
        self.assertFalse(tir4b.Arm().code_return)

    def _act(self, st, text):
        """The service's stream reads `text` (fed as the rollout's next tokens): the finding it makes, as the Arbiter hands it over."""
        f, = push(st, text)
        arb = Arbiter()
        arb.decide([f], PlanState('none'), tail=tuple(st.tokens[f.at - 3:f.at + 1]))
        return f, arb.take()

    @staticmethod
    def _once(act):
        box = [act]
        return lambda _r: box.pop() if box else None

    def _feed(self, r, st, text, act=None):
        """The model writes `text`: the rollout takes it (an act, if any, applied by take_stream_action) and the stream reads it."""
        r.stream_hook = self._once(act) if act is not None else (lambda _r: None)
        r.take(TOK.encode(text))

    def test_a_return_rearms_the_check_s_one_act_latch(self):
        """The combined arm `--code-check --code-return` (py4d): (a)'s one-act latch (S21) counts acts between two conclusions, the
        start or a return. Without the re-arm (the test first: latched) a return after (a) had acted could only say `f(x) != stated`
        and nothing would steer the box value when the model states the output again (the reversion PY4d is for). So a return opens
        the latch for one more check act: at most 1 + ROUTE_RETURNS check acts and ROUTE_RETURNS returns an answer. One stream, as the
        service keeps it: fed the rollout's own tokens, rebuilt on the rollout's text after each cut."""
        r = self._rollout(code_check=True, channel=True)
        det = CC.for_rollout(r, check=True)
        st = stream(det)
        first = "Rotate.\nSo f('abc', 1) == 'cab'.\n"
        f, act = self._act(st, first)
        self._feed(r, st, first, act)                      # (a)'s step back, applied where the driver applies it
        self.assertTrue(det.acted)
        st.open(list(r.out))                               # the service rebuilds on the cut text
        steered = r.steer_queue[0][0] + ".\n"
        push(st, steered)
        self._feed(r, st, steered)                         # the steered value written: software's line, not read
        again = "Hmm, f('abc', 1) == 'cab'.\n"
        self.assertEqual(push(st, again), [])              # the model states its old value again: latched (one act an answer)
        self._feed(r, st, again)
        self.assertEqual(det.reader_counts['re-armed: one check act after a return'], 0)
        r.stream_hook = lambda _r: None
        self._answer_only(r, self.REPLY)                   # the model reverts in its reply: the answer goes back
        self.assertEqual((r.code_returns, r.phase), (1, 'think'))
        self.assertFalse(det.acted)
        self.assertEqual(det.reader_counts['re-armed: one check act after a return'], 1)
        st.open(list(r.out))                               # the service rebuilds on the text the return cut
        line = "So f('abc', 1) == 'cab'.\n"
        g, act = self._act(st, line)
        self.assertEqual((g.kind, g.detail['steer'][3]), ('step back', BOX))
        self._feed(r, st, line, act)
        self.assertEqual(det.check_acts, 2)
        applied = [e for e in r.events if e['kind'] == 'stream action' and e.get('by') == 'code_check']
        self.assertEqual(len(applied), 2)
        st.open(list(r.out))
        push(st, steered)
        self._feed(r, st, steered)
        self.assertEqual(push(st, again), [])              # one act again, then latched
        self._feed(r, st, again)
        self._answer_only(r, self.REPLY)
        self._answer_only(r, self.REPLY)                   # at the bound the answer stands: no re-arm past ROUTE_RETURNS returns
        self.assertEqual((r.code_returns, r.finish), (tir4b.ROUTE_RETURNS, 'stop'))
        self.assertEqual(det.reader_counts['re-armed: one check act after a return'], tir4b.ROUTE_RETURNS)   # one per return
        self.assertLessEqual(det.check_acts, 1 + tir4b.ROUTE_RETURNS)

    def test_a_return_after_a_close_rearms_the_close(self):
        """(a) closed on the box value, the model's reply still states another value: the return re-arms the latch, and a box value
        stated again in the reopened thinking closes through the trust gate where the driver applies it."""
        r = self._rollout(code_check=True, channel=True)
        det = CC.for_rollout(r, check=True)
        st = stream(det)
        first = "Rotate.\nSo f('abc', 1) == 'bca'.\n"
        f, act = self._act(st, first)
        self.assertEqual(f.kind, 'close')
        self._feed(r, st, first, act)
        self.assertEqual((r.phase, det.acted, det.check_acts), ('answer', True, 1))
        r.stream_hook = lambda _r: None
        r.take(TOK.encode(self.REPLY) + [sorted(IDS.ends)[0]])   # the reply after the close states 'cab': sent back
        self.assertEqual((r.code_returns, r.phase, det.acted), (1, 'think', False))
        st.open(list(r.out))
        line = "So f('abc', 1) == 'bca'.\n"
        g, act = self._act(st, line)
        self.assertEqual(g.kind, 'close')
        self._feed(r, st, line, act)
        self.assertEqual((r.phase, det.check_acts), ('answer', 2))
        closes = [e for e in r.events if e['kind'] == 'verified candidate close']
        self.assertEqual([e['value'] for e in closes], [BOX, BOX])

    def _answer_only(self, r, reply):
        r.take([IDS.think_close])
        r.take(TOK.encode(reply) + [sorted(IDS.ends)[0]])

    def test_no_rearm_without_a_return_or_without_check(self):
        r = self._rollout(code_check=True, channel=True)
        det = CC.for_rollout(r, check=True)
        det.applied('step back', dict(stated="'cab'"))
        self._answer(r, self.REPLY.replace("'cab'", BOX))   # right: no return, the latch stays
        self.assertTrue(det.acted)
        r = self._rollout(code_steer=True, channel=True)   # (b) has no latch: nothing to re-arm, its never-twice stands
        det = CC.for_rollout(r, steer=True)
        det.applied('step back', dict(stated="'cab'"))
        self._answer(r, self.REPLY)
        self.assertEqual(det.reader_counts['re-armed: one check act after a return'], 0)
        self.assertEqual(det.steered, {"'cab'"})
    def test_refused_by_the_gate_while_untrusted(self):
        with mock.patch.dict(trust_gate.FORMS, UNTRUSTED):
            r = self._rollout()
            self._answer(r, self.REPLY)
        self.assertEqual(r.finish, 'stop')
        self.assertTrue([e for e in r.events if e['kind'] == 'trust gate refused' and e['act'] == 'return'])

    def test_the_reader_of_the_thinking_does_not_read_the_fact_line(self):
        for check, steer in ((True, False), (False, True)):
            det = detector(check=check, steer=steer)
            st = stream(det)
            self.assertEqual(push(st, "Rotate.\nf('abc', 1) != 'cab'.\nf('abc', 1) != [1, 2].\n"), [])

    def test_class_after_a_send_back(self):
        ret = dict(kind=CC.RETURN_KIND, stated="'cab'", fact="f('abc', 1) != 'cab'.", returns=1)
        own = dict(suite='code_output', text=f"t\nf('abc', 1) != 'cab'.\nt\n</think>\n\nassert f({INPUT}) == {BOX}", events=[ret])
        self.assertEqual(answer_class.classify_answer(own), answer_class.MODEL_OWN)   # the line put no value of the answer
        steered = dict(own, events=[ret, dict(kind=CC.KIND, stated="'cab'", box=BOX),
                                    dict(kind='steered value', what=CC.KIND, value=BOX, done=True)])
        tir4b.mark_applied(steered['events'])
        self.assertEqual(answer_class.classify_answer(steered), answer_class.GUIDED_BY_SOFTWARE)
        before = dict(own, events=[dict(kind=CC.KIND, stated="'cab'", box=BOX),
                                   dict(kind='steered value', what=CC.KIND, value=BOX, done=True), ret])
        tir4b.mark_applied(before['events'])   # the box value steered before the return, the thinking not cut there: guided
        self.assertEqual(answer_class.classify_answer(before), answer_class.GUIDED_BY_SOFTWARE)

    def test_voice(self):
        for v in (BOX, "[1, 'a']", "{'k': [2]}", '(1, 2)', 'True', '-3.5'):
            with self.subTest(v):
                self.assertEqual(breaks(CC.return_line(INPUT, v)), [])
                self.assertEqual(breaks(CC.return_line(INPUT, v).replace(v, 'X')), [])

    def test_the_replay(self):
        """scripts/pc/py4d_replay on synthetic records: the act, its second read, a reverted answer met and one stuck not met."""
        from scripts.pc import py4d_replay as R
        self.assertEqual(R.second_read('t\n</think>' + self.REPLY), ("'abc', 1", 'cab'))
        self.assertEqual(R.second_read('t\n</think>\n\nNo idea.'), (None, None))
        steer = [dict(kind='steered value', what=CC.KIND, value=BOX, done=True)]
        recs = [dict(id='cx-1', sample=0, finish='stop', right=False, text='t\n</think>' + self.REPLY, events=steer),
                dict(id='cx-1', sample=1, finish='stuck', right=False, text='t', events=steer),
                dict(id='cx-1', sample=2, finish='stop', right=True, text='t\n</think>' + self.REPLY.replace("'cab'", BOX), events=[])]
        out = R.replay(recs, {'cx-1': record()}, {'cx-1': QUESTION}, {})
        self.assertEqual((out['acts'], out['misreads'], out['claim_holds'], out['acts_on_right_rule']), (1, 0, 1, 0))
        self.assertEqual((out['reverted']['answers'], out['reverted']['met'], out['reverted']['not_met']), (2, 1, ['cx-1#1']))
        self.assertEqual(out['second_reader'], {'agree': 1, "the call is the question's input": 1})

    def test_flags(self):
        args = type('A', (), dict(channel=False, stream_detect=False, stream_act=False, code_return=True))()
        tir4b.stream_flags(args)   # a read of the finished answer: no stream needed
        with self.assertRaises(SystemExit):
            tir4b.stream_flags(type('A', (), dict(channel=False, stream_detect=False, stream_act=False, code_return=True,
                                                  no_think=True))())
        a = tir4b.parser().parse_args(['run', '--model', 'm', '--rows', 'r', '--out', 'o'])
        self.assertFalse(a.code_return)
        self.assertTrue(tir4b.parser().parse_args(['run', '--model', 'm', '--rows', 'r', '--out', 'o', '--code-return']).code_return)


def _box_runner():
    try:
        from scripts.pc.py1_oracle import Runner
        return Runner(chunk=10), None
    except Exception as e:   # noqa: BLE001
        return None, str(e)


class RealBox(unittest.TestCase):
    """The question's program in the AppContainer box (PY1's runner): skipped where the box cannot start."""
    @classmethod
    def setUpClass(cls):
        cls.runner, cls.skip = _box_runner()

    @classmethod
    def tearDownClass(cls):
        if cls.runner is not None:
            cls.runner.close()

    def setUp(self):
        if self.runner is None:
            self.skipTest(f'no isolation box here: {self.skip}')

    def test_values(self):
        o = CC.BoxOracle(self.runner)
        rec = o.record(QUESTION, 'cx-1')
        self.assertEqual((rec['status'], rec['value_repr']), ('ok', BOX))
        rec = o.record(make_direct_output_prompt('def f(x):\n    return [x, {"k": (x, None)}]', '2'))
        self.assertEqual((rec['status'], rec['value_repr']), ('ok', "[2, {'k': (2, None)}]"))
        self.assertEqual(o.record(make_direct_output_prompt('def f(x):\n    return 1 // x', '0'))['status'], 'raised')
        self.assertEqual(o.record(make_direct_output_prompt("def f(x):\n    return float('inf')", '0'))['status'], 'not literal')
        # a value whose repr changes between two processes (an object's address) is never used
        self.assertIn(o.record(make_direct_output_prompt('def f(x):\n    return object()', '0'))['status'], ('unstable', 'not literal'))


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
    """tir4b run --server --channel --stream-detect against the fake llama-server, which replays a stored CRUXEval-O-shaped answer
    (synthetic: the model states a wrong output, then answers with it); the program runs in the real box. --did makes the fake shim
    report raise or force per steered step. The replayed text after a steer is the stored one, so the final answer is not asserted."""
    def test_run(self):
        runner, why = _box_runner()
        if runner is None:
            self.skipTest(f'no isolation box here: {why}')
        runner.close()
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(TOK_DIR)
        d = Path(tempfile.mkdtemp(prefix='code-check-e2e-'))
        rw = row()
        (d / 'rows.jsonl').write_text(json.dumps(rw) + '\n', encoding='utf-8')
        prompt = tok.apply_chat_template([{'role': 'user', 'content': QUESTION}], tokenize=False, add_generation_prompt=True,
                                         enable_thinking=True)
        think = ("s[1:] is 'bc' and s[:1] is 'a'.\n```python\nprint(s[1:]\n```\nSo f('abc', 1) == 'cab'.\nThat is the rotation.\n")
        model = think + "</think>\n\n[ANSWER]\nassert f('abc', 1) == 'cab'\n[/ANSWER]"
        out_ids = tok.encode(model, add_special_tokens=False) + [tok.convert_tokens_to_ids('<|im_end|>')]
        ids = dict(id=rw['id'], sample=0, prompt_ids=tok.encode(prompt, add_special_tokens=False), out_ids=out_ids)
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
            self.report = json.loads((d / name / 'report.json').read_text(encoding='utf-8'))
            return rec, res.stdout

        stream_flags = ['--channel', '--stream-detect']
        ctl, _ = run('control', [], [])
        self.assertIn("f('abc', 1) == 'cab'", ctl['text'])
        # (b): the stated 'cab' is stepped back on and the box's 'bca' steered (inserted and forced: the replay never had it)
        arm, out = run('steer', stream_flags + ['--code-steer', '--block-parse'], ['--did'])
        self.assertIn("'ok': 1", out)   # the box ran the program: one usable value
        ev, = [e for e in arm['events'] if e['kind'] == CC.KIND]
        self.assertEqual((ev['stated'], ev['box'], ev['applied']), ("'cab'", BOX, True))
        # the first step (the quote that opens both strings) was the replay's own token, raised; a later step was not, forced
        self.assertEqual(ev['steer'], 'raised')
        self.assertIn('force', ev['kinds'])
        steered = [e for e in arm['events'] if e['kind'] == 'steered value' and e.get('what') == CC.KIND]
        self.assertTrue(steered and all(CC.steer_ok({'status': 'ok', 'value_repr': BOX}, e['value']) for e in steered))
        thinking = arm['text'].split('</think>')[0]
        self.assertIn("So f('abc', 1) == " + BOX, thinking)
        cc = self.report['code_check']
        self.assertEqual(cc['box'], {'ok': 1})
        self.assertEqual(cc['touches']['wrong']['steered_wrong'] + cc['touches']['right']['steered_wrong'], 0)
        self.assertEqual(cc['touches']['wrong']['steered_right'] + cc['touches']['right']['steered_right'], 1)
        self.assertIn('does not parse', json.dumps(self.report['detectors']))   # PY8: the unclosed print( block, counted
        # (a) with the form trusted (developer, 2026-12-02): the stated value differs from the box's, so it is steered (a value),
        # one act an answer, and no close is offered on it
        chk, _ = run('check', stream_flags + ['--code-check'], ['--did'])
        self.assertEqual(sum(e['kind'] == CC.KIND for e in chk['events']), 1)
        self.assertFalse([e for e in chk['events'] if e['kind'] == 'verified candidate close'])
        # (c) with the form trusted (developer, 2026-12-02): software writes the box value at once, written by software
        ans, _ = run('answer', ['--code-answer'], [])
        ev, = [e for e in ans['events'] if e['kind'] == 'exact answer']
        self.assertEqual(ev['value'], BOX)
        self.assertFalse([e for e in ans['events'] if e['kind'] == 'trust gate refused'])
        self.assertIn(f'assert f({INPUT}) == {BOX}', ans['text'].split('</think>')[-1])
        self.assertNotEqual(ans['text'], ctl['text'])
        self.assertEqual(ans.get('answer_class'), answer_class.WRITTEN_BY_SOFTWARE)
        self.assertEqual(answer_class.written_sub(ans), 'software_computation')


@unittest.skipUnless(HAVE_TOK, 'MIP_TOK names no tokenizer folder')
class EndToEndVariants(unittest.TestCase):
    """(b)'s variants of ruling 13 end to end: tir4b run --channel --stream-detect against the fake llama-server replaying a stored answer
    that states a wrong output and then restates it after an output slot; the program runs in the real box. The replayed text after a
    steer is the stored one (the fake), so what is asserted is each variant's own act, its value and its record."""
    THINK = ("s[1:] is 'bc' and s[:1] is 'a'.\nSo f('abc', 1) == 'cab'.\nThat is the rotation, so the output is 'cab'.\n")

    def _run(self, d, name, flags):
        env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', PYTHONPATH=str(ROOT))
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
            res = subprocess.run([sys.executable, str(ROOT / 'tools' / 'igc' / 'tir4b.py'), 'run', '--model', TOK_DIR, '--server',
                                  f'http://127.0.0.1:{port}', '--rows', str(d / 'rows.jsonl'), '--samples', '1', '--seed', '1',
                                  '--ids', '--out', str(d / name), '--channel-port', str(cport), '--channel', '--stream-detect']
                                 + flags, cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=600)
        finally:
            srv.terminate()
            srv.wait(30)
        self.assertEqual(res.returncode, 0, res.stderr[-3000:])
        rec, = json.loads((d / name / 'records.json').read_text(encoding='utf-8'))
        return rec, json.loads((d / name / 'report.json').read_text(encoding='utf-8'))

    def test_variants(self):
        runner, why = _box_runner()
        if runner is None:
            self.skipTest(f'no isolation box here: {why}')
        runner.close()
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(TOK_DIR)
        d = Path(tempfile.mkdtemp(prefix='code-variants-e2e-'))
        rw = row()
        (d / 'rows.jsonl').write_text(json.dumps(rw) + '\n', encoding='utf-8')
        prompt = tok.apply_chat_template([{'role': 'user', 'content': QUESTION}], tokenize=False, add_generation_prompt=True,
                                         enable_thinking=True)
        model = self.THINK + "</think>\n\n[ANSWER]\nassert f('abc', 1) == 'cab'\n[/ANSWER]"
        out_ids = tok.encode(model, add_special_tokens=False) + [tok.convert_tokens_to_ids('<|im_end|>')]
        (d / 'ids.jsonl').write_text(json.dumps(dict(id=rw['id'], sample=0, prompt_ids=tok.encode(prompt, add_special_tokens=False),
                                                     out_ids=out_ids)) + '\n', encoding='utf-8')
        box_ok = lambda v: CC.steer_ok({'status': 'ok', 'value_repr': BOX}, v)  # noqa: E731

        # V1: the step back's plan carries the line's end, the steered line read equal closes the thinking through the gate
        v1, rep = self._run(d, 'v1', ['--code-steer', '--code-steer-close'])
        ev = [e for e in v1['events'] if e['kind'] == CC.KIND]
        self.assertTrue(ev and ev[0]['applied'])
        close, = [e for e in v1['events'] if e['kind'] == 'verified candidate close']
        self.assertEqual((close['value'], close['route'], close.get('after_steer')), (BOX, CC.FORM, True))
        self.assertIn("So f('abc', 1) == " + BOX + '.\n', v1['text'].split('</think>')[0])
        self.assertEqual(sum(rep['code_check']['touches'][k]['closes_not_equal'] for k in ('right', 'wrong')), 0)

        # V2: the box value raised at the call's output slot before anything is written (the fake applies the DAG as force)
        v2, _ = self._run(d, 'v2', ['--code-raise'])
        raised = [e for e in v2['events'] if e['kind'] == 'steered value' and e.get('what') == CC.RAISE_KIND]
        self.assertTrue(raised and all(box_ok(e['value']) for e in raised))
        self.assertFalse([e for e in v2['events'] if e['kind'] == CC.KIND])   # V2 alone never steps back

        # V3: the restated wrong value stepped back on again, and at the later slot the soft plan with the false value lowered
        v3, rep = self._run(d, 'v3', ['--code-steer', '--code-repeat'])
        backs = [e for e in v3['events'] if e['kind'] == CC.KIND]
        self.assertGreaterEqual(len(backs), 1)
        sup = [e for e in v3['events'] if e['kind'] == 'steered value' and e.get('what') == CC.SUPPRESS_KIND]
        steered = [e for e in v3['events'] if e['kind'] == 'steered value' and e.get('what') in (CC.KIND, CC.SUPPRESS_KIND)]
        self.assertTrue(sup or len(backs) >= 2, [e['kind'] for e in v3['events']])
        self.assertTrue(all(box_ok(e['value']) for e in steered))
        t = rep['code_check']['touches']
        self.assertEqual(sum(t[k]['steered_wrong'] for k in ('right', 'wrong')), 0)


if __name__ == '__main__':
    unittest.main()
