"""Tests of scripts/pc/tools_b1_tir4b.py (TL3's rows from B1): sizes, the probe inside the pass, suites, and tir4b's run_rows reading them."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('b1t', ROOT / 'scripts' / 'pc' / 'tools_b1_tir4b.py')
b1t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b1t)

TOOLS = [{'type': 'function', 'function': {'name': 'lookup', 'description': 'd', 'parameters': {'type': 'object', 'properties': {
    'harbour': {'type': 'string'}, 'field': {'type': 'string', 'enum': ['staff']}}, 'required': ['harbour', 'field']}}},
         {'type': 'function', 'function': {'name': 'calc', 'description': 'd', 'parameters': {'type': 'object', 'properties': {
             'expression': {'type': 'string'}}, 'required': ['expression']}}}]


def arm(n=60):
    rows = []
    for f in 'LMCN':
        for i in range(n):
            kind = 'text' if f == 'N' and i % 2 else 'integer'
            rows.append(dict(id=f'b1-{f}{i:03d}', family=f, question=f'Q {f}{i}?', answer='Oslo' if kind == 'text' else str(i),
                             answer_kind=kind, needs_tool=f != 'N', min_calls=1, half='arm'))
    return rows


class B1Tir4bTest(unittest.TestCase):
    def test_sizes_and_probe_subset(self):
        t, p, n = b1t.build(arm(), TOOLS, 'register.json')
        self.assertEqual({f: sum(r['family'] == f for r in t) for f in 'LMCN'}, b1t.PASS)
        self.assertEqual(len(p), 10)
        self.assertLessEqual({r['id'] for r in p}, {r['id'] for r in t})
        self.assertEqual(len(n), 50)
        self.assertTrue(all('tools' not in r for r in n))

    def test_suites(self):
        t, _, _ = b1t.build(arm(), TOOLS, 'register.json')
        for r in t:
            if r.get('suite') == 'kqa':
                self.assertEqual(r['answer'], ['Oslo'])
            else:
                self.assertEqual(r['suite'], 'arith')

    def test_short_family_refused(self):
        with self.assertRaises(SystemExit):
            b1t.build(arm(20), TOOLS, 'register.json')

    def test_run_rows_reads_them(self):
        from tools.igc.tir4b import run_rows
        t, _, _ = b1t.build(arm(), TOOLS, 'register.json')
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'register.json').write_text(json.dumps({'Brehaven': {'staff': 12}}), encoding='utf-8')
            f = Path(d) / 'rows.jsonl'
            f.write_text(''.join(json.dumps(r) + '\n' for r in t), encoding='utf-8')
            rows = run_rows(str(f), native_tool=False)
        self.assertEqual(len(rows), 120)
        self.assertEqual(rows[0]['register'], {'Brehaven': {'staff': 12}})


if __name__ == '__main__':
    unittest.main()
