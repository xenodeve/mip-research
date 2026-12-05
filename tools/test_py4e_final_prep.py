"""Tests of scripts/pc/py4e_final_prep.py: the split of the py2gen final half for PY4e's measurement (CPU, no box, no model)."""
import hashlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts' / 'pc'))
import py4e_final_prep as P   # noqa: E402


def rows(n):
    return [dict(id=f'py2gen-{i}', suite='code_output', question=f'q{i}', answer=str(i)) for i in range(n)]


class Split(unittest.TestCase):
    def test_used_removed_order_and_chunks(self):
        final = rows(244)
        used = [f'py2gen-{i}' for i in range(0, 80, 2)]
        rest, parts = P.split_rows(final, used)
        self.assertEqual(len(rest), 204)
        self.assertFalse({r['id'] for r in rest} & set(used))
        self.assertEqual([r['id'] for r in rest], sorted((r['id'] for r in rest), key=P.order_key))
        self.assertEqual([len(p) for p in parts], [51, 51, 51, 51])
        self.assertEqual(sum(parts, []), rest)

    def test_order_does_not_depend_on_input_order(self):
        final = rows(30)
        a, _ = P.split_rows(final, [])
        b, _ = P.split_rows(list(reversed(final)), [])
        self.assertEqual(a, b)

    def test_uneven_chunks(self):
        _, parts = P.split_rows(rows(10), [])
        self.assertEqual(sorted(len(p) for p in parts), [2, 2, 3, 3])

    def test_used_not_in_final_stops(self):
        with self.assertRaises(ValueError):
            P.split_rows(rows(5), ['py2gen-99'])

    def test_repeated_id_stops(self):
        with self.assertRaises(ValueError):
            P.split_rows(rows(3) + rows(1), [])


class Rows(unittest.TestCase):
    def test_sha_mismatch_stops_and_match_writes_without_printing_content(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            gen, used, bed, out = d / 'gen-final.jsonl', d / 'used.jsonl', d / 'py2-bed.json', d / 'rows.jsonl'
            P.dump(gen, rows(12))
            P.dump(used, rows(12)[:4])
            bed.write_text(json.dumps(dict(files_sha256={'gen-final.jsonl': '0' * 64})), encoding='utf-8')
            with self.assertRaises(SystemExit):
                P.main(['rows', '--gen-final', str(gen), '--used', str(used), '--bed-json', str(bed), '--out', str(out)])
            self.assertFalse(out.exists())
            bed.write_text(json.dumps(dict(files_sha256={'gen-final.jsonl': hashlib.sha256(gen.read_bytes()).hexdigest()})),
                           encoding='utf-8')
            buf = io.StringIO()
            with redirect_stdout(buf):
                P.main(['rows', '--gen-final', str(gen), '--used', str(used), '--bed-json', str(bed), '--out', str(out)])
            self.assertEqual(len(P.read_rows(out)), 8)
            self.assertEqual(sum(len(P.read_rows(d / f'rows-c{k:02d}.jsonl')) for k in range(P.CHUNKS)), 8)
            printed = buf.getvalue()
            for r in rows(12):
                self.assertNotIn(f'"{r["question"]}"', printed)
                self.assertNotIn(f'"answer"', printed)


if __name__ == '__main__':
    unittest.main()
