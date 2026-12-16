"""PY4f's runners with the fresh-1211 set and the --pair choice (read rules addendum A5): the default invocations build what they built
before the change (the scripts as committed at afaa220, run side by side in --dry against a frozen tree on this PC), fresh-1211's pin
is the addendum's, the final half has no path in either runner but the set fresh-1211-final's own pin block (read rules addendum A10, 2026-12-17), whose
literals are A10's, and the new arguments are refused when malformed. With A10 the arm half's invocations print what they printed at
a61e3a8 (the runners before the set fresh-1211-final). No engine, no GPU: --dry starts nothing (py4d_fork.py run --dry prints its plan
and stops)."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGE1 = ROOT / 'scripts' / 'pc' / 'py4f_stage1.sh'
FORK = ROOT / 'scripts' / 'pc' / 'py4f_fork.sh'
BEFORE = 'afaa220'   # the runners before the fresh-1211 set and --pair (2026-12-12)
BEFORE_A10 = 'a61e3a8'   # the runners before the fresh-1211-final set (read rules addendum A10, 2026-12-17)
FORK_TREE = Path('D:/mip-work-d/run-8e0d7d1')   # A8's fork tree as a git worktree (A10; C:/.../run-8e0d7d1 is not a checkout)
FORK_SHA = '8e0d7d14c6bbb4ae8bd9fe7bc6d7c8aa1e19506d'
W = Path('C:/Users/xenod/mip-work')
TREE = W / 'run-62a2258'   # a frozen tree whose stamp passed code-check-ban-read-antiloop (and its turn-anchor set)
SH = shutil.which('sh')


def run_sh(script, *args, repo=ROOT, env=None):
    e = {k: v for k, v in os.environ.items() if k not in ('DRY', 'GO')}
    e['REPO'] = str(repo).replace('\\', '/')
    e.update(env or {})
    return subprocess.run([SH, str(script), *args], capture_output=True, text=True, env=e, timeout=600)


def old_blob(name, tmp, before=BEFORE):
    p = Path(tmp) / name
    got = subprocess.run(['git', '-C', str(ROOT), 'show', f'{before}:scripts/pc/{name}'], capture_output=True)
    if got.returncode != 0:
        return None
    p.write_bytes(got.stdout)
    return p


def tree_sha():
    if not (TREE / '.git').exists():
        return None
    got = subprocess.run(['git', '-C', str(TREE), 'rev-parse', 'HEAD'], capture_output=True, text=True)
    return got.stdout.strip() if got.returncode == 0 else None


@unittest.skipUnless(SH, 'no sh')
class DefaultUnchanged(unittest.TestCase):
    """The default invocation of each runner prints, in --dry, exactly what the runner of afaa220 printed (the same commands, folders,
    arms and counts). Skipped where the frozen tree, the old commit or a clean committed runner is not on this machine."""

    def setUp(self):
        self.sha = tree_sha()
        if not self.sha:
            self.skipTest(f'no frozen tree at {TREE}')
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def same(self, name, *args, before=BEFORE, env=None):
        old = old_blob(name, self.tmp, before)
        if old is None:
            self.skipTest(f'{before} is not in this clone')
        a, b = run_sh(old, *args, env=env), run_sh(ROOT / 'scripts' / 'pc' / name, *args, env=env)
        if 'END' not in b.stdout:
            self.skipTest(f'the runner stopped before its plan (an uncommitted runner, a missing file): {b.stdout[-300:]}')
        self.assertEqual((b.returncode, b.stdout), (a.returncode, a.stdout))

    def test_stage1_fresh94(self):
        self.same('py4f_stage1.sh', '--dry', 'all', self.sha)

    def test_fork_fresh94(self):
        banks = [W / 'modules-cpu' / 'py4f' / 'fresh94' / f'bank-{b}.jsonl' for b in ('room', 'right')]
        if not all(b.exists() for b in banks):
            self.skipTest('no fresh94 banks')
        self.same('py4f_fork.sh', '--dry', self.sha, 'fresh94', *[str(b).replace('\\', '/') for b in banks])

    def test_stage1_fresh1211_unchanged_by_a10(self):   # the arm half's stage 1, as the runner before fresh-1211-final printed it
        self.same('py4f_stage1.sh', '--dry', 'all', self.sha, 'fresh-1211', before=BEFORE_A10)

    def test_fork_fresh1211_unchanged_by_a10(self):   # the arm half's fork stage on its banks, on A8's fork tree as a git worktree
        if not (FORK_TREE / '.git').exists():
            self.skipTest(f'no fork tree at {FORK_TREE}')
        banks = [W / 'modules-cpu' / 'py4f' / 'fresh-1211' / f'bank-{b}.jsonl' for b in ('room', 'right')]
        if not all(b.exists() for b in banks):
            self.skipTest('no fresh-1211 banks')
        self.same('py4f_fork.sh', '--dry', FORK_SHA, 'fresh-1211', *[str(b).replace('\\', '/') for b in banks],
                  before=BEFORE_A10, env={'FK_TREE': FORK_TREE.as_posix()})


class Fresh1211Pin(unittest.TestCase):
    """stage 1's fresh-1211 literals are addendum A5's, which are the ids record's; the final half has no path in either runner."""

    def test_the_pin_is_a5s(self):
        text = STAGE1.read_text(encoding='utf-8')
        rules = json.loads((ROOT / 'results' / 'modules-1205' / 'py4f-fresh-read-rules.json').read_text(encoding='utf-8'))
        a5 = next(a for a in rules['addenda'] if a['id'] == 'A5')['pin']
        ids = json.loads((ROOT / 'results' / 'modules-1205' / 'py4f-fresh1211-ids.json').read_text(encoding='utf-8'))
        arm = ids['files']['gen-arm.jsonl']
        self.assertEqual((a5['source_sha256'], a5['ids_sha256_16'], a5['questions']), (arm['sha256'], arm['ids_sha16'], arm['rows']))
        block = text[text.index('if [ $SETN = fresh-1211 ]; then'):text.index('if [ $SETN = fresh-1211-final ]; then')]
        self.assertIn(f"SRC_SHA256={a5['source_sha256']}", block)
        self.assertIn(f"IDS_SHA16={a5['ids_sha256_16']}", block)
        self.assertIn(f"SALT={a5['salt']}", block)
        self.assertIn(f"NCHUNK={len(a5['chunks'])}", block)
        self.assertIn(f"ROWS_SHA16={a5['rows_file']['file_sha256_16']}", block)
        for k, c in enumerate(a5['chunks']):
            self.assertIn(f"C{k:02d}_SHA16={c['file_sha256_16']}", block)
        self.assertEqual(sum(c['questions'] for c in a5['chunks']), 228)
        self.assertIn('TAGBASE=py4fg', text)   # never fresh94's py4ff: its complete first-pass folders would be picked and skipped

    def test_the_pin_is_a10s(self):
        text = STAGE1.read_text(encoding='utf-8')
        rules = json.loads((ROOT / 'results' / 'modules-1205' / 'py4f-fresh-read-rules.json').read_text(encoding='utf-8'))
        a10 = next(a for a in rules['addenda'] if a['id'] == 'A10')['pin']
        ids = json.loads((ROOT / 'results' / 'modules-1205' / 'py4f-fresh1211-ids.json').read_text(encoding='utf-8'))
        fin = ids['files']['gen-final.jsonl']
        self.assertEqual((a10['source_sha256'], a10['ids_sha256_16'], a10['questions']), (fin['sha256'], fin['ids_sha16'], fin['rows']))
        start = text.index('if [ $SETN = fresh-1211-final ]; then')
        block = text[start:text.index('\nfi\n', start)]
        self.assertIn('SRC=$W/modules-cpu/py4f/fresh-1211/gen-final.jsonl', block)
        self.assertIn(f"SRC_SHA256={a10['source_sha256']}", block)
        self.assertIn(f"IDS_SHA16={a10['ids_sha256_16']}", block)
        self.assertIn(f"SALT={a10['salt']}", block)
        self.assertIn(f"NCHUNK={len(a10['chunks'])}", block)
        self.assertIn(f"ROWS_SHA16={a10['rows_file']['file_sha256_16']}", block)
        for k, c in enumerate(a10['chunks']):
            self.assertIn(f"C{k:02d}_SHA16={c['file_sha256_16']}", block)
        self.assertEqual(sum(c['questions'] for c in a10['chunks']), 242)
        self.assertIn('TAGBASE=py4fgf', text)   # never the arm half's py4fg: its complete first-pass folders would be picked and skipped
        self.assertIn('BOX=$W/modules-cpu/py4f/box-fresh1211-final.json', text)   # never box-fresh1211.json (the arm half's 228)

    def test_the_final_half_has_one_path_only(self):
        # code lines only (a comment may name it): the fork runner has none; stage 1 has exactly the SRC line of fresh-1211-final's block
        code = [ln for ln in FORK.read_text(encoding='utf-8').splitlines() if not ln.lstrip().startswith('#')]
        self.assertEqual([ln for ln in code if 'gen-final' in ln], [], FORK.name)
        text = STAGE1.read_text(encoding='utf-8')
        start = text.index('if [ $SETN = fresh-1211-final ]; then')
        end = text.index('\nfi\n', start)
        hits = [(k, ln) for k, ln in enumerate(text.splitlines()) if 'gen-final' in ln and not ln.lstrip().startswith('#')]
        self.assertEqual([ln.strip() for _, ln in hits], ['SRC=$W/modules-cpu/py4f/fresh-1211/gen-final.jsonl'])
        at = sum(len(ln) + 1 for ln in text.splitlines()[:hits[0][0]])
        self.assertTrue(start < at < end)


@unittest.skipUnless(SH, 'no sh')
class NewArguments(unittest.TestCase):
    SHA = 'a' * 40

    def test_refusals(self):
        for script, args, want in ((STAGE1, ('--dry', 'rows', self.SHA, 'final'), 'fresh-1211, fresh94 or smoke'),
                                   (FORK, ('--dry', self.SHA, 'fresh-1211-final', '--pair', 'py4fta', '--live', '4', 'b.jsonl'), 'py4fal only'),
                                   (FORK, ('--dry', self.SHA, 'fresh-1211-final', 'b.jsonl'), '--live is required'),
                                   (FORK, ('--dry', self.SHA, 'fresh-1211-final', '--live', '5', 'b.jsonl'), 'is 1 to 4'),
                                   (FORK, ('--dry', self.SHA, 's', '--pair', 'py4e', 'b.jsonl'), '--pair must be'),
                                   (FORK, ('--dry', self.SHA, 's', '--pair'), '--pair must be'),
                                   (FORK, ('--dry', self.SHA, 's', '--pair', 'py4fta'), 'no bank'),
                                   (FORK, ('--dry', self.SHA, 's', '--live', '7', 'b.jsonl'), '--live must be'),
                                   (FORK, ('--dry', self.SHA, 's', '--live', '0', 'b.jsonl'), '--live must be')):
            with self.subTest(args=args):
                r = run_sh(script, *args)
                self.assertEqual(r.returncode, 1)
                self.assertIn(want, r.stdout)

    def test_the_new_set_and_pair_reach_the_machine_checks(self):
        for script, args in ((STAGE1, ('--dry', 'all', self.SHA, 'fresh-1211')),
                             (STAGE1, ('--dry', 'all', self.SHA, 'fresh-1211-final')),
                             (FORK, ('--dry', self.SHA, 'fresh-1211-final', '--live', '4', 'b.jsonl')),
                             (FORK, ('--dry', self.SHA, 's', '--pair', 'py4fta', 'b.jsonl')),
                             (FORK, ('--dry', self.SHA, 's', '--live', '5', '--pair', 'py4fta', 'b.jsonl'))):
            with self.subTest(script=script.name):
                r = run_sh(script, *args)
                self.assertEqual(r.returncode, 1)
                self.assertIn('is not at', r.stdout)


if __name__ == '__main__':
    unittest.main()
