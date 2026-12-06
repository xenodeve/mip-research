"""Tests of scripts/pc/py4e_final_prep.py: the split of the py2gen final half for PY4e's measurement (CPU, no box, no model)."""
import hashlib
import io
import json
import os
import shutil
import subprocess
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


class RowsPinned(unittest.TestCase):
    """PY4f's rows-pinned: the source's full sha256 checked before anything is read, its own salt's order, the pinned ids hash."""

    def run_pinned(self, src, sha, salt, chunks, out, ids=''):
        buf = io.StringIO()
        with redirect_stdout(buf):
            s = P.main(['rows-pinned', '--source', str(src), '--sha256', sha, '--salt', salt, '--chunks', str(chunks),
                        '--out', str(out)] + (['--ids-sha16', ids] if ids else []))
        return s, buf.getvalue()

    def test_sha_mismatch_stops_before_writing(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            src, out = d / 'pilot.jsonl', d / 'rows.jsonl'
            P.dump(src, rows(9))
            with self.assertRaises(SystemExit):
                self.run_pinned(src, '0' * 64, 'py4f-fresh-1206:', 2, out)
            self.assertFalse(out.exists())

    def test_ids_hash_mismatch_stops(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            src, out = d / 'pilot.jsonl', d / 'rows.jsonl'
            P.dump(src, rows(9))
            with self.assertRaises(SystemExit):
                self.run_pinned(src, hashlib.sha256(src.read_bytes()).hexdigest(), 's:', 2, out, ids='0' * 16)

    def test_order_chunks_and_no_content_printed(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            src, out = d / 'pilot.jsonl', d / 'rows.jsonl'
            P.dump(src, rows(94))
            ids = P.ids_hash([r['id'] for r in rows(94)])
            s, printed = self.run_pinned(src, hashlib.sha256(src.read_bytes()).hexdigest(), 'py4f-fresh-1206:', 2, out, ids=ids)
            got = [r['id'] for r in P.read_rows(out)]
            self.assertEqual(got, sorted(got, key=lambda i: P.order_key(i, 'py4f-fresh-1206:')))
            self.assertNotEqual(got, sorted(got, key=P.order_key))   # its own salt, not PY4e's
            self.assertEqual([len(P.read_rows(d / f'rows-c{k:02d}.jsonl')) for k in range(2)], [47, 47])
            self.assertEqual(s['rows_ids_sha256_16'], ids)
            for r in rows(94):
                self.assertNotIn(f'"{r["question"]}"', printed)
            self.assertNotIn('"answer"', printed)

    def test_pye_default_order_unchanged(self):
        # PY4e's rows keep their salt: split_rows with no salt is order_key's default, PY4e's SALT
        rest, _ = P.split_rows(rows(20), [])
        self.assertEqual([r['id'] for r in rest],
                         sorted((r['id'] for r in rows(20)), key=lambda i: hashlib.sha256(('py4e-final-1205:' + i).encode()).hexdigest()))


@unittest.skipUnless(shutil.which('sh'), 'no sh')
class Py4fStage1Script(unittest.TestCase):
    """scripts/pc/py4f_stage1.sh refuses before any check of the machine: a mode in the environment, a mode, a stage, a SHA or a
    set not as its usage states; it parses (sh -n); the frozen tree is the first machine check. No engine, no GPU. Its pin is the
    read rules' addendum's (the source's full sha256, the ids hash, the salt)."""
    ROOT = Path(__file__).resolve().parents[1]
    SCRIPT = str(ROOT / 'scripts' / 'pc' / 'py4f_stage1.sh')
    SHA = 'a' * 40

    def run_sh(self, *args, env=None):
        e = {k: v for k, v in os.environ.items() if k not in ('DRY', 'GO')}
        e.update(env or {})
        return subprocess.run([shutil.which('sh'), self.SCRIPT, *args], capture_output=True, text=True, env=e, timeout=60)

    def test_it_parses(self):
        self.assertEqual(subprocess.run([shutil.which('sh'), '-n', self.SCRIPT], capture_output=True).returncode, 0)

    def test_refusals(self):
        for args, env, want in ((('--dry', 'rows', self.SHA), {'GO': '1'}, 'set in the environment'),
                                (('dry', 'rows', self.SHA), None, 'usage'),
                                (('--dry', 'fork', self.SHA), None, 'STAGE must be'),
                                (('--dry', 'rows', 'abc'), None, 'full commit'),
                                (('--dry', 'rows', self.SHA, 'final'), None, 'fresh94 or smoke')):
            with self.subTest(args=args):
                r = self.run_sh(*args, env=env)
                self.assertEqual(r.returncode, 1)
                self.assertIn(want, r.stdout)

    def test_the_tree_is_checked_first(self):
        r = self.run_sh('--dry', 'all', self.SHA)
        self.assertEqual(r.returncode, 1)
        self.assertIn('is not at', r.stdout)

    def test_the_pin_is_the_addendum_s(self):
        text = Path(self.SCRIPT).read_text(encoding='utf-8')
        rules = json.loads((self.ROOT / 'results' / 'modules-1205' / 'py4f-fresh-read-rules.json').read_text(encoding='utf-8'))
        pin = next(a for a in rules['addenda'] if a['id'] == 'A2')['pin']
        self.assertIn(f"SRC_SHA256={pin['source_sha256']}", text)
        self.assertIn(f"IDS_SHA16={pin['ids_sha256_16']}", text)
        self.assertIn(f"SALT={pin['salt']}", text)
        self.assertIn(f"NCHUNK={len(pin['chunks'])}", text)
        self.assertIn(f"ROWS_SHA16={pin['rows_file']['file_sha256_16']}", text)
        for k, c in enumerate(pin['chunks']):
            self.assertIn(f"C{k:02d}_SHA16={c['file_sha256_16']}", text)
        self.assertIn('TAGBASE=py4ff', text)   # never PY4e's py4ef: its complete first-pass folders would be picked and skipped


if __name__ == '__main__':
    unittest.main()
