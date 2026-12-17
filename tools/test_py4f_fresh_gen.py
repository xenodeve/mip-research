"""scripts/pc/py4f_fresh_gen.py: fresh-1211's pins still reproduced with no --manifest; fresh-1217's manifest read and its pool's ids
and run order reproduced WITHOUT generating a program; the gen guard (--final-half-read) stops before anything runs; the stem scan
prunes fresh-1211's final-half paths without listing them; the old-pool dedup on a small SYNTHETIC pool (never fresh-1211's real seed).
CPU only; no box, no engine. Read rules addendum A11 (results/modules-1205/py4f-fresh-read-rules.json)."""
import argparse
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'pc' / 'py4f_fresh_gen.py'
M1211 = 'results/modules-1205/py4f-fresh1211-manifest.json'
M1217 = 'results/modules-1205/py4f-fresh1217-manifest.json'

_spec = importlib.util.spec_from_file_location('py4f_fresh_gen', SCRIPT)
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)


def load(rel):
    return json.loads((ROOT / rel).read_text(encoding='utf-8'))


def ns(**kw):
    base = dict(manifest=None, final_half_read=False, count=None, out=None)
    base.update(kw)
    return argparse.Namespace(**base)


def boom(*a, **k):
    raise AssertionError('nothing may be generated, run or scanned here')


class Fresh1211Default(unittest.TestCase):
    """No --manifest: the constants are fresh-1211's and its manifest's pins come out of the same pure functions."""

    def test_the_default_config_is_the_constants(self):
        c = F.config()
        self.assertEqual((c['seed'], c['prefix'], c['stem'], c['salt'], c['count'], c['manifest'], c['ids'], c['split']),
                         (20261211, 'py2-20261211', 'py4fgen', 'py4f-fresh-1211:', 480, M1211,
                          'results/modules-1205/py4f-fresh1211-ids.json', 'half'))
        self.assertEqual(c['pools'], ['PY2 pool'])

    def test_the_1211_manifest_ids_hash_is_reproduced(self):
        m = load(M1211)
        ids = [F.rid(n) for n in range(F.COUNT)]
        self.assertEqual(F.ids_sha16(ids), m['ids_sha16'])
        self.assertEqual(F.ids_sha16(ids), 'dc68ef7142261940')
        halves = {i: F.half(i) for i in ids}
        self.assertEqual(halves, m['half_by_id'])
        self.assertEqual(F.ids_sha16([i for i in ids if halves[i] == 'arm']), m['arm_ids_sha16'])
        self.assertEqual(F.ids_sha16([i for i in ids if halves[i] == 'final']), m['final_ids_sha16'])

    def test_the_fresh1211_pool_entry_is_the_default_pool(self):
        self.assertEqual(F.POOLS['fresh-1211 pool'], ('py2-20261211', 'py4fgen', 480))
        self.assertEqual(F.POOLS['PY2 pool'], (F.G.PREFIX, 'py2gen', F.G.COUNT))

    def test_the_1211_manifest_is_refused_by_the_manifest_reader(self):
        with self.assertRaises(SystemExit):
            F.config(M1211)   # fresh-1211 runs with no --manifest; its file has no salt key and a half split

    def test_manifest_step_refuses_a_given_manifest(self):
        with mock.patch.object(F, 'scan_stem', boom):
            with self.assertRaises(SystemExit):
                F.main(['manifest', '--manifest', M1217])

    def test_manifest_step_refuses_to_rewrite_the_pinned_1211_manifest(self):
        with mock.patch.object(F, 'scan_stem', boom):
            with self.assertRaises(SystemExit) as e:
                F.main(['manifest'])
        self.assertIn('pinned', str(e.exception))

    def test_py2_pool_regenerates_as_pinned(self):
        self.assertEqual(F.pool_sha16(*F.POOLS['PY2 pool']), F.PY2_POOL_SHA16)

    def test_gen_without_manifest_keeps_its_defaults(self):
        seen = {}
        with mock.patch.object(F, 'cmd_gen', lambda a: seen.update(vars(a))):
            F.main(['gen'])
        self.assertEqual((seen['count'], seen['out'], seen['manifest']), (480, str(F.OUT), None))


class Fresh1217Manifest(unittest.TestCase):
    def test_config_comes_from_the_manifest(self):
        c = F.config(M1217)
        self.assertEqual((c['set_name'], c['seed'], c['prefix'], c['stem'], c['salt'], c['count'], c['split']),
                         ('fresh-1217', 20261217, 'py2-20261217', 'pyf17gen', 'py4f-fresh-1217:', 270, 'none'))
        self.assertEqual(c['ids'], 'results/modules-1205/py4f-fresh1217-ids.json')
        self.assertEqual(c['out'], 'C:/Users/xenod/mip-work/modules-cpu/py4f/fresh-1217')
        self.assertEqual(c['pools'], ['PY2 pool', 'fresh-1211 pool'])

    def test_check_reproduces_the_pins_without_generating(self):
        with mock.patch.object(F.G, 'program', boom):
            got = F.check(F.config(M1217))
        self.assertEqual(got['ids_sha16'], 'a850ff7fa74d55dc')
        self.assertEqual(got['ids_in_order_sha16'], 'ae4dff01694d65a6')
        self.assertEqual(got['ids_in_order'], load(M1217)['ids_in_order'])
        self.assertEqual(len(got['ids_in_order']), 270)

    def test_check_refuses_a_changed_salt_or_count(self):
        for k, v in (('salt', 'py4f-fresh-1218:'), ('count', 271), ('stem', 'pyf18gen')):
            c = F.config(M1217)
            c[k] = v
            with self.assertRaises(SystemExit):
                F.check(c)

    def test_check_cli(self):
        r = subprocess.run([sys.executable, '-I', str(SCRIPT), 'check', '--manifest', M1217], cwd=ROOT, capture_output=True, text=True,
                           timeout=300)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('a850ff7fa74d55dc', r.stdout)
        self.assertIn('ae4dff01694d65a6', r.stdout)

    def test_gen_refuses_before_anything_without_final_half_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'out'
            with mock.patch.object(F, 'scan_stem_pruned', boom), mock.patch.object(F, 'check', boom), \
                    mock.patch.object(F, 'old_pool_hashes', boom), mock.patch.object(F.G.po, 'Runner', boom):
                with self.assertRaises(SystemExit) as e:
                    F.gen_manifest(ns(manifest=M1217, out=str(out)), program=boom, oracle=boom, runner_factory=boom)
                self.assertIn('--final-half-read', str(e.exception))
                with self.assertRaises(SystemExit):
                    F.main(['gen', '--manifest', M1217, '--out', str(out)])
            self.assertFalse(out.exists())
        # the ids record exists since gen ran with --final-half-read (f06e478, after the final half was read): the refusal is shown
        # by `out` staying absent above, not by the committed record's absence


class StemScan(unittest.TestCase):
    def test_final_half_paths_are_pruned_unlisted(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            files = {
                'bed4/fp-other-c00/records.json': True,             # a hit
                'results/own-manifest.json': False,                 # an allowed self-hit
                'modules-cpu/py4f/fresh-1211-final/rows.jsonl': None,
                'modules-cpu/py4f/fresh-1211/gen-final.jsonl': None,
                'modules-cpu/py4f/fresh-1211/gen-arm.jsonl': False,  # read, no stem
                'bed4/fp-py4fgf-c00/records.json': None,
                'modules-cpu/py4f/box-fresh1211-final.json': None,
                'results/modules-1205/py4f-fresh1211-final-bank-addendum.json': None,
            }
            for rel, hit in files.items():
                p = t / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b'{"id": "tstgen-1"}' if hit is not False or rel.endswith('own-manifest.json') else b'{}')
            listed = []
            real_walk = os.walk

            def walk(root):
                for d, dirs, fs in real_walk(root):
                    listed.append(d.replace('\\', '/'))
                    yield d, dirs, fs
            with mock.patch.object(F.os, 'walk', walk):
                seen, hits = F.scan_stem_pruned([t], 'tstgen', allow=('results/own-manifest.json',))
            self.assertEqual(seen, 3)
            self.assertEqual([Path(h).relative_to(t).as_posix() for h in hits], ['bed4/fp-other-c00/records.json'])
            for d in listed:
                self.assertNotIn('fresh-1211-final', d)
                self.assertNotIn('fp-py4fgf', d)

    def test_excluded(self):
        for p in ('C:/Users/xenod/mip-work/bed4/fp-py4fgf-c03', 'D:/mip-work-d/x.json', 'D:/mip-back/f1211final-py4fal/a.json',
                  'C:/Users/xenod/mip-work/modules-cpu/py4f/fresh-1211-final', 'C:/x/modules-cpu/py4f/fresh-1211/gen-final.jsonl',
                  'D:/r/results/modules-1205/py4f-fresh1211-final-peak-headroom.json', 'C:/w/bed4/fp-x/triage.json',
                  'C:/w/bed4/fp-x/verdicts.json', 'C:/w/bed4/fp-x/inflight.jsonl'):
            self.assertTrue(F.excluded(p), p)
        for p in ('C:/Users/xenod/mip-work/bed4/fp-py4fg-c03', 'C:/x/modules-cpu/py4f/fresh-1211/gen-arm.jsonl',
                  'D:/r/results/modules-1205/py4f-fresh1217-manifest.json'):
            self.assertFalse(F.excluded(p), p)


def fake_program(n, prefix, stem):
    """A synthetic pure pool: code depends on (prefix, n) only, so a chosen n repeats across pools or within one."""
    fam, nesting, size = F.G.GRID[n % len(F.G.GRID)]
    body = {('old', 0): 'a', ('old', 1): 'b', ('old', 2): 'c', ('py2-1', 0): 'x', ('py2-1', 1): 'b', ('py2-1', 2): 'y',
            ('py2-1', 3): 'x', ('py2-1', 4): 'z', ('py2-1', 5): 'w'}[(prefix, n)]
    return dict(id=f'{stem}-{n}', family=fam, nesting=nesting, size=size, code=f'def f(x):\n    return {body!r}', input='1')


def fake_oracle(runner, p):
    if p['code'].endswith("'z'"):
        return None, 'raised: ValueError'
    return dict(id=p['id'], suite='code_output', answer='0', family=p['family'], nesting=p['nesting'], size=p['size'],
                half='arm', set='py2gen'), None


class Runner:
    closed = False

    def close(self):
        Runner.closed = True


class SyntheticGen(unittest.TestCase):
    def manifest(self, tmp, count=6, salt='tst-salt:'):
        ids = [f'tstgen-{n}' for n in range(count)]
        order = F.run_order(ids, salt)
        m = dict(set_name='tst', seed=1, draw='sha256("py2-1|<id>|<draw number>")', id_stem='tstgen', count=count, salt=salt,
                 split='NONE: one set', drops=['refused', 'repeated code', 'repeated code (old pool)'], out=str(Path(tmp) / 'out'),
                 ids_sha16=F.ids_sha16(ids), ids_in_order_sha16=F.ordered_sha16(order), ids_in_order=order)
        p = Path(tmp) / 'tst-manifest.json'
        p.write_text(json.dumps(m), encoding='utf-8')
        return p

    def test_dedup_against_a_synthetic_old_pool_and_itself(self):
        with tempfile.TemporaryDirectory() as tmp:
            mp = self.manifest(tmp)
            table = {'old pool': ('old', 'o', 3)}
            with mock.patch.object(F, 'POOLS', dict(F.POOLS, **table)):
                cfg = F.config(str(mp))
                self.assertEqual(cfg['pools'], ['old pool'])
                self.assertTrue(cfg['ids'].endswith('tst-ids.json'))
                scan = Path(tmp) / 'scan'
                scan.mkdir()
                rec = F.gen_manifest(ns(manifest=str(mp)), program=fake_program, oracle=fake_oracle, runner_factory=Runner,
                                     table=table, scan_roots=[scan], ids_path=Path(tmp) / 'ids.json', today='2026-12-17')
            self.assertTrue(Runner.closed)
            reasons = {d['id']: d['reason'] for d in rec['dropped_ids']}
            self.assertEqual(reasons, {'tstgen-1': 'repeated code (old pool)', 'tstgen-3': 'repeated code',
                                       'tstgen-4': 'raised: ValueError'})
            self.assertEqual(rec['kept'], 3)
            f = rec['files']['gen.jsonl']
            rows = [json.loads(x) for x in (Path(tmp) / 'out' / 'gen.jsonl').read_text(encoding='utf-8').splitlines()]
            self.assertEqual([r['id'] for r in rows], F.run_order(['tstgen-0', 'tstgen-2', 'tstgen-5'], 'tst-salt:'))
            self.assertEqual(f['ids_in_order'], [r['id'] for r in rows])
            self.assertEqual({r['half'] for r in rows}, {'confirm'})
            self.assertEqual({r['set'] for r in rows}, {'tstgen'})
            self.assertEqual([r['hash_rank'] for r in rows], [0, 1, 2])
            self.assertEqual(rec['old_pools']['old pool']['programs_sha16_before'], rec['old_pools']['old pool']['programs_sha16_after'])
            saved = json.loads((Path(tmp) / 'ids.json').read_text(encoding='utf-8'))
            self.assertNotIn('def f', json.dumps(saved))
            self.assertNotIn('"answer":', json.dumps(saved))

    def test_a_stem_already_present_stops_gen(self):
        with tempfile.TemporaryDirectory() as tmp:
            mp = self.manifest(tmp)
            scan = Path(tmp) / 'scan'
            scan.mkdir()
            (scan / 'x.jsonl').write_text('{"id": "tstgen-0"}', encoding='utf-8')
            table = {'old pool': ('old', 'o', 3)}
            with mock.patch.object(F, 'POOLS', dict(F.POOLS, **table)):
                with self.assertRaises(SystemExit) as e:
                    F.gen_manifest(ns(manifest=str(mp)), program=fake_program, oracle=boom, runner_factory=boom, table=table,
                                   scan_roots=[scan], ids_path=Path(tmp) / 'ids.json')
            self.assertIn('already in 1 files', str(e.exception))
            self.assertFalse((Path(tmp) / 'out').exists())

    def test_an_unknown_pool_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            mp = self.manifest(tmp)
            with self.assertRaises(SystemExit):
                F.config(str(mp))   # 'old pool' is not in the real POOLS


if __name__ == '__main__':
    unittest.main()
