"""PY4f's runners with the fresh-1211 set and the --pair choice (read rules addendum A5): the default invocations build what they built
before the change (the scripts as committed at afaa220, run side by side in --dry against a frozen tree on this PC), fresh-1211's pin
is the addendum's, the final half has no path in either runner, and the new arguments are refused when malformed. No engine, no GPU:
--dry starts nothing (py4d_fork.py run --dry prints its plan and stops)."""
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
W = Path('C:/Users/xenod/mip-work')
TREE = W / 'run-62a2258'   # a frozen tree whose stamp passed code-check-ban-read-antiloop (and its turn-anchor set)
SH = shutil.which('sh')


def run_sh(script, *args, repo=ROOT):
    e = {k: v for k, v in os.environ.items() if k not in ('DRY', 'GO')}
    e['REPO'] = str(repo).replace('\\', '/')
    return subprocess.run([SH, str(script), *args], capture_output=True, text=True, env=e, timeout=600)


def old_blob(name, tmp):
    p = Path(tmp) / name
    got = subprocess.run(['git', '-C', str(ROOT), 'show', f'{BEFORE}:scripts/pc/{name}'], capture_output=True)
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

    def same(self, name, *args):
        old = old_blob(name, self.tmp)
        if old is None:
            self.skipTest(f'{BEFORE} is not in this clone')
        a, b = run_sh(old, *args), run_sh(ROOT / 'scripts' / 'pc' / name, *args)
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


class Fresh1211Pin(unittest.TestCase):
    """stage 1's fresh-1211 literals are addendum A5's, which are the ids record's; the final half has no path in either runner."""

    def test_the_pin_is_a5s(self):
        text = STAGE1.read_text(encoding='utf-8')
        rules = json.loads((ROOT / 'results' / 'modules-1205' / 'py4f-fresh-read-rules.json').read_text(encoding='utf-8'))
        a5 = next(a for a in rules['addenda'] if a['id'] == 'A5')['pin']
        ids = json.loads((ROOT / 'results' / 'modules-1205' / 'py4f-fresh1211-ids.json').read_text(encoding='utf-8'))
        arm = ids['files']['gen-arm.jsonl']
        self.assertEqual((a5['source_sha256'], a5['ids_sha256_16'], a5['questions']), (arm['sha256'], arm['ids_sha16'], arm['rows']))
        block = text[text.index('if [ $SETN = fresh-1211 ]; then'):]
        self.assertIn(f"SRC_SHA256={a5['source_sha256']}", block)
        self.assertIn(f"IDS_SHA16={a5['ids_sha256_16']}", block)
        self.assertIn(f"SALT={a5['salt']}", block)
        self.assertIn(f"NCHUNK={len(a5['chunks'])}", block)
        self.assertIn(f"ROWS_SHA16={a5['rows_file']['file_sha256_16']}", block)
        for k, c in enumerate(a5['chunks']):
            self.assertIn(f"C{k:02d}_SHA16={c['file_sha256_16']}", block)
        self.assertEqual(sum(c['questions'] for c in a5['chunks']), 228)
        self.assertIn('TAGBASE=py4fg', text)   # never fresh94's py4ff: its complete first-pass folders would be picked and skipped

    def test_no_path_to_the_final_half(self):
        for f in (STAGE1, FORK):   # code lines only: a comment may say that the final half has no path
            code = [ln for ln in f.read_text(encoding='utf-8').splitlines() if not ln.lstrip().startswith('#')]
            self.assertEqual([ln for ln in code if 'gen-final' in ln], [], f.name)


@unittest.skipUnless(SH, 'no sh')
class NewArguments(unittest.TestCase):
    SHA = 'a' * 40

    def test_refusals(self):
        for script, args, want in ((STAGE1, ('--dry', 'rows', self.SHA, 'final'), 'fresh-1211, fresh94 or smoke'),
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
                             (FORK, ('--dry', self.SHA, 's', '--pair', 'py4fta', 'b.jsonl')),
                             (FORK, ('--dry', self.SHA, 's', '--live', '5', '--pair', 'py4fta', 'b.jsonl'))):
            with self.subTest(script=script.name):
                r = run_sh(script, *args)
                self.assertEqual(r.returncode, 1)
                self.assertIn('is not at', r.stdout)


if __name__ == '__main__':
    unittest.main()
