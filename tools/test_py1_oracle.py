"""Tests for scripts/pc/py1_oracle.py (modules master plan PY1): the refusal check on generated cases, the code cut from a row's
question, the static shape, and the runner in the AppContainer box (skipped where the box cannot start). Every program run here is
one of the cases below, written for the test, and it runs only inside the box."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts' / 'pc'))
import py1_oracle as po   # noqa: E402
from cruxeval_rows import make_direct_output_prompt   # noqa: E402


def body(*lines):
    return 'def f(x):\n' + ''.join('    ' + line + '\n' for line in lines)


# Generated refusal cases: each category in several spellings (positives), and names or words that only look like one (negatives).
REFUSED = {
    'clock': ['import time', 'import time as t', 'from time import perf_counter', 'from datetime import datetime',
              'import datetime'],
    'randomness': ['import random', 'from random import choice', 'import random as r', 'import secrets', 'import uuid'],
    'environment': ['import os', 'import os as o', 'from os import environ', 'import sys', 'from sys import argv', 'import platform'],
    'files': ['import pathlib', 'import shutil', 'import io', 'import tempfile', 'import glob'],
    'network': ['import socket', 'import urllib.request', 'from http import client', 'import requests'],
}
REFUSED_CALLS = [
    ('files', body('return open("a.txt").read()')),
    ('files', body('g = open', 'return g("a")')),
    ('stdin', body('return input()')),
    ('stdin', body('return input("n? ")')),
    ('dynamic code', body('return eval("1+1")')),
    ('dynamic code', body('exec("y = 1")', 'return x')),
    ('dynamic code', body('return compile("1", "s", "eval")')),
    ('dynamic code', body('m = __import__("os")', 'return m')),
    ('address', body('return id(x)')),
    ('hash seed', body('return hash("abc")')),
    ('escape', body('return x.__class__.__subclasses__()')),
    ('escape', body('return __builtins__')),
    ('escape', body('return f.__globals__')),
    ('introspection', body('return globals()')),
    ('introspection', body('return vars()')),
]
ALLOWED = [
    body('input = x + 1', 'return input'),                 # a local named input
    'def f(input):\n    return input * 2\n',               # a parameter named input
    'def f(time, open):\n    return time + open\n',      # parameters named time and open
    body('id = 3', 'return id + x'),                       # a local named id
    body('return "import os; open(1); input()"'),          # the words inside a string
    body('return x.open() + x.time'),                      # a method of the program's own object
    'def f(s):\n    import string\n    return string.ascii_lowercase.index(s)\n',
    'import math\ndef f(n):\n    return math.gcd(n, 12)\n',
    'from collections import Counter\ndef f(s):\n    return Counter(s).most_common(1)\n',
    'def f(d):\n    def input(v):\n        return v\n    return input(d)\n',   # a nested function named input
    body('return [hash_ for hash_ in x]'),
    body('return x.__len__()'),                            # a dunder that is no escape route
]


class RefusalTests(unittest.TestCase):
    def test_every_refused_import_is_refused_with_its_category(self):
        for category, spellings in REFUSED.items():
            for line in spellings:
                with self.subTest(line=line):
                    reasons = po.refusals(line + '\ndef f(x):\n    return x\n')
                    self.assertTrue(reasons, line)
                    self.assertIn(category, ' '.join(reasons))

    def test_every_refused_call_is_refused_with_its_category(self):
        for category, code in REFUSED_CALLS:
            with self.subTest(code=code):
                reasons = po.refusals(code)
                self.assertTrue(reasons, code)
                self.assertIn(category, ' '.join(reasons))

    def test_names_and_words_that_only_look_refused_pass(self):
        for code in ALLOWED:
            with self.subTest(code=code):
                self.assertEqual(po.refusals(code), [])

    def test_an_unknown_import_is_its_own_reason(self):
        reasons = po.refusals('import numpy\ndef f(x):\n    return x\n')
        self.assertEqual(len(reasons), 1)
        self.assertIn('unknown import', reasons[0])

    def test_a_program_that_does_not_parse_is_refused(self):
        self.assertIn('syntax', ' '.join(po.refusals('def f(x) return x')))

    def test_the_call_input_is_checked_too(self):
        self.assertTrue(po.refusals(body('return x'), call_input='open("a")'))
        self.assertEqual(po.refusals(body('return x'), call_input='"open", [1, 2]'), [])


class CutTests(unittest.TestCase):
    def test_the_code_comes_back_from_the_question(self):
        code = 'def f(a, b):\n    """[PYTHON] in a docstring"""\n    return a + b'
        inp = '1, 2'
        self.assertEqual(po.cut_code(make_direct_output_prompt(code, inp), inp), code)

    def test_a_question_that_is_not_the_prompt_stops(self):
        with self.assertRaises(ValueError):
            po.cut_code('no program here', '1')


class ShapeTests(unittest.TestCase):
    def test_nesting_counts_loops_and_comprehensions(self):
        self.assertEqual(po.shape('def f(x):\n    return x\n')['loop_depth'], 0)
        self.assertEqual(po.shape(body('for i in x:', '    while i:', '        i -= 1', 'return 0'))['loop_depth'], 2)
        self.assertEqual(po.shape(body('return [[j for j in i] for i in x]'))['loop_depth'], 2)
        self.assertEqual(po.shape(body('if x:', '    for i in x:', '        pass', 'return 0'))['block_depth'], 2)


class BoxTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runner = None
        try:
            cls.runner = po.Runner(chunk=50)
        except Exception as e:   # noqa: BLE001
            cls.skip = str(e)

    @classmethod
    def tearDownClass(cls):
        if cls.runner:
            cls.runner.close()

    def run_one(self, code, inp, out, cap=po.STEP_CAP):
        if not self.runner:
            self.skipTest(f'no isolation box here: {self.skip}')
        return self.runner.run(dict(id='t', code=code, input=inp, output=out), cap=cap)

    def test_a_right_value_agrees_and_its_steps_are_counted(self):
        r = self.run_one(body('t = 0', 'for i in range(x):', '    t += i', 'return t'), '4', '6')
        self.assertEqual(r['status'], 'ok')
        self.assertTrue(r['eq'])
        self.assertTrue(r['strict'])
        # lines: t = 0 (1), the for line 5 times (4 iterations + the end), t += i 4 times, return 1 -> 11
        self.assertEqual(r['steps'], 11)
        self.assertEqual(r['calls'], 1)
        self.assertTrue(r['python'].startswith('3.'))

    def test_a_wrong_gold_differs(self):
        r = self.run_one(body('return x + 1'), '1', '3')
        self.assertEqual(r['status'], 'ok')
        self.assertFalse(r['eq'])

    def test_python_equality_as_the_set_scores_it(self):
        r = self.run_one(body('return x == 1'), '1', '1')   # True == 1 in Python, as the set's own assert has it
        self.assertTrue(r['eq'])
        self.assertFalse(r['strict'])
        r = self.run_one(body('return (x, x)'), '1', '[1, 1]')   # a tuple is not a list
        self.assertFalse(r['eq'])

    def test_a_program_that_prints_does_not_break_the_reply(self):
        r = self.run_one(body('print("{\\"eq\\": true}")', 'return x'), '5', '5')
        self.assertEqual(r['status'], 'ok')
        self.assertTrue(r['eq'])
        self.assertEqual(r['printed_chars'], len('{"eq": true}\n'))

    def test_an_exception_is_a_status_not_a_value(self):
        r = self.run_one(body('return x[5]'), '[1]', '1')
        self.assertEqual(r['status'], 'raised')
        self.assertEqual(r['exception'], 'IndexError')
        self.assertFalse(r['eq'])

    def test_the_step_cap_stops_a_long_program(self):
        r = self.run_one(body('while True:', '    x += 1'), '0', '0', cap=1000)
        self.assertEqual(r['status'], 'steplimit')

    def test_helper_functions_count_their_steps_and_calls(self):
        code = 'def g(v):\n    return v * 2\n\ndef f(x):\n    return g(x) + g(x)\n'
        r = self.run_one(code, '3', '12')
        self.assertTrue(r['eq'])
        self.assertEqual(r['calls'], 3)
        self.assertEqual(r['steps'], 3)

    def test_the_box_cannot_read_the_repository(self):
        # the runner itself refuses nothing at run time; the wall does: a read outside the box fails inside it
        path = str(Path(__file__).resolve()).replace('\\', '/')
        r = self.run_one('def f(p):\n    return len(__builtins__["open"](p).read()) if isinstance(__builtins__, dict) '
                         'else len(__builtins__.open(p).read())\n', repr(path), '0')
        self.assertEqual(r['status'], 'raised')
        self.assertEqual(r['exception'], 'PermissionError')


if __name__ == '__main__':
    unittest.main()
