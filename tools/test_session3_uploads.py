"""scripts/pc/session3_uploads.py on files made here (no real row, no answer of any set): the router rows, the router's control rule, the
fork bank against the manifest's counts, and the bundle's members."""
import importlib.util
import io
import json
import tarfile
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('s3u', ROOT / 'scripts' / 'pc' / 'session3_uploads.py')
U = importlib.util.module_from_spec(spec)
spec.loader.exec_module(U)


def write_rows(path, rows):
    path.write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')


def router_rows():
    fams = {'dm_div_big': 15, 'dm_mixed_longer': 15, 'dm_mul_div_longer': 15, 'dm_simplify_surd': 3}
    return [dict(id=f'{f}-{k * 7 + 1}', question='q', answer='1') for f, n in fams.items() for k in range(n)]


class Router(unittest.TestCase):
    def test_rc_is_the_first_four_of_each_family_by_id(self):
        rc = U.rc_rows(router_rows())
        self.assertEqual(len(rc), 15)   # 4 + 4 + 4 + the 3 surd rows
        self.assertEqual([r['id'] for r in rc[:4]], sorted(r['id'] for r in router_rows() if r['id'].startswith('dm_div_big'))[:4])

    def test_router_and_rc_files(self):
        with tempfile.TemporaryDirectory() as d:
            router, rc = Path(d) / 'router.jsonl', Path(d) / 'rc.jsonl'
            write_rows(router, router_rows())
            with redirect_stdout(io.StringIO()):
                self.assertEqual(U.main(['--rows', str(Path(d) / 'none'), '--router-rows', str(router)]), 3)   # no pilot rows here
            rows, bad = U.check_router(router)
            self.assertEqual((len(rows), bad), (48, []))
            write_rows(rc, U.rc_rows(rows))
            self.assertEqual(U.check_rc(rc, rows), [])
            write_rows(rc, U.rc_rows(rows)[1:])
            self.assertTrue(U.check_rc(rc, rows))
            write_rows(router, router_rows()[:47])
            self.assertTrue(U.check_router(router)[1])


class Forks(unittest.TestCase):
    def test_counts_against_the_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            man, forks = Path(d) / 'm.json', Path(d) / 'forks.jsonl'
            man.write_text(json.dumps(dict(counts=dict(verified_close=dict(prefixes=2), wrong_path=dict(prefixes=1)))), encoding='utf-8')
            row = dict(prefix_ids=[1, 2], question='What is 1 + 2?', answer='3', act=dict(value='3'))
            write_rows(forks, [dict(row, id='a', fork_kind='verified_close'), dict(row, id='b', fork_kind='verified_close'),
                               dict(row, id='c', fork_kind='wrong_path', act=dict(value='4'))])
            self.assertEqual(U.check_forks(forks, man), [])
            write_rows(forks, [dict(row, id='a', fork_kind='verified_close'), dict(row, id='c', fork_kind='wrong_path')])
            self.assertTrue(U.check_forks(forks, man))
        # round 4 (J2): counts that match are not enough; a row whose act the trust gate refuses fails the check (here the wrong
        # path is on `closed line decomposition`, an untrusted line form; then a close on an untrusted surd question)
        with tempfile.TemporaryDirectory() as d:
            man, forks = Path(d) / 'm.json', Path(d) / 'forks.jsonl'
            man.write_text(json.dumps(dict(counts=dict(verified_close=dict(prefixes=1), wrong_path=dict(prefixes=1)))), encoding='utf-8')
            write_rows(forks, [dict(row, id='a', fork_kind='verified_close'),
                               dict(row, id='c', fork_kind='wrong_path', act=dict(unit=r'604023 = 21 \times 86289'))])
            bad = U.check_forks(forks, man)
            self.assertEqual(len(bad), 1)
            self.assertIn('c: the trust gate refuses', bad[0])
            write_rows(forks, [dict(row, id='a', fork_kind='verified_close', question=r'What is $\sqrt{8}$?'),
                               dict(row, id='c', fork_kind='wrong_path', act=dict(value='4'))])
            self.assertEqual(len(U.check_forks(forks, man)), 1)   # the untrusted surd; a false candidate 4 on 1 + 2 may act

    def test_the_repo_manifest_names_the_bank(self):
        counts = json.loads(U.MANIFEST.read_text(encoding='utf-8'))['counts']
        self.assertEqual((counts['verified_close']['prefixes'], counts['wrong_path']['prefixes']), (6, 0))   # rebuilt on the fixed readers (the second review of 2026-11-26): B 21 -> 18; round 4 (J2): only rows the trust gate allows, B 18 -> 6, C 2 -> 0


class Bundle(unittest.TestCase):
    def test_members(self):
        with tempfile.TemporaryDirectory() as d:
            b = Path(d) / 'bundle.tar.gz'
            src = Path(d) / 'x'
            src.write_text('abc', encoding='utf-8')
            with tarfile.open(b, 'w:gz') as t:
                t.add(src, arcname='BUNDLE_COMMIT')
            self.assertEqual(U.check_bundle(b), [f'{b}: no out/preflight-stamp.json'])


if __name__ == '__main__':
    unittest.main()
