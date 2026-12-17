"""PY4f's runners with the fresh-1211 set and the --pair choice (read rules addendum A5): the default invocations build what they built
before the change (the scripts as committed at afaa220, run side by side in --dry against a frozen tree on this PC), fresh-1211's pin
is the addendum's, the final half has no path in either runner but the set fresh-1211-final's own pin block (read rules addendum A10, 2026-12-17), whose
literals are A10's, and the new arguments are refused when malformed. With A10 the arm half's invocations print what they printed at
a61e3a8 (the runners before the set fresh-1211-final). With A11a (2026-12-18) the set fresh-1217 (read rules addendum A11, the fresh
set) has its own block whose literals are A11a's and the ids record's, nothing of fresh-1211 in its code, and every earlier set prints
what it printed at 4f0d883 (the runners before fresh-1217). No engine, no GPU: --dry starts nothing (py4d_fork.py run --dry prints its
plan and stops)."""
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
BEFORE_A11 = '4f0d883'   # the runners before the fresh-1217 set (read rules addendum A11 / A11a, 2026-12-18; last runner change 23aad3a)
RULES = ROOT / 'results' / 'modules-1205' / 'py4f-fresh-read-rules.json'
IDS1217 = ROOT / 'results' / 'modules-1205' / 'py4f-fresh1217-ids.json'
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

    def test_stage1_earlier_sets_unchanged_by_a11(self):   # every earlier set's stage 1, as the runner before fresh-1217 printed it
        for setn in ('fresh94', 'fresh-1211', 'fresh-1211-final', 'smoke'):
            with self.subTest(set=setn):
                self.same('py4f_stage1.sh', '--dry', 'all', self.sha, setn, before=BEFORE_A11)

    def test_fork_final_half_unchanged_by_a11(self):   # fresh-1211-final's fork on its shards at A10b's live, on A8's fork tree
        if not (FORK_TREE / '.git').exists():
            self.skipTest(f'no fork tree at {FORK_TREE}')
        d = W / 'modules-cpu' / 'py4f' / 'fresh-1211-final'
        banks = sorted(d.glob('bank-room-c[0-9][0-9].jsonl')) + [d / 'bank-right.jsonl']
        if not all(b.exists() for b in banks) or len(banks) < 2:
            self.skipTest('no fresh-1211-final banks')
        self.same('py4f_fork.sh', '--dry', FORK_SHA, 'fresh-1211-final', '--live', '4', *[b.as_posix() for b in banks],
                  before=BEFORE_A11, env={'FK_TREE': FORK_TREE.as_posix()})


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


class Fresh1217Pin(unittest.TestCase):
    """read rules addendum A11 runner_changes_owed: stage 1's fresh-1217 literals are A11a's pin, which is the ids record's; its folders,
    box cache and tag are its own; nothing of fresh-1211 in its code; the smoke refuses a fresh-1217 id."""

    def a11a(self):
        rules = json.loads(RULES.read_text(encoding='utf-8'))
        return next(a for a in rules['addenda'] if a['id'] == 'A11a')['pin']

    def block(self, text):
        start = text.index('if [ $SETN = fresh-1217 ]; then')
        return text[start:text.index('\nfi\n', start)]

    def test_the_pin_is_a11as(self):
        pin = self.a11a()
        ids = json.loads(IDS1217.read_text(encoding='utf-8'))
        g = ids['files']['gen.jsonl']
        self.assertEqual((pin['source_sha256'], pin['ids_sha256_16'], pin['questions']), (g['sha256'], g['ids_sha16'], g['rows']))
        self.assertEqual((pin['questions'], ids['kept'], len(g['ids_in_order'])), (258, 258, 258))
        self.assertEqual(len(pin['chunks']), -(-258 // 51))   # A11 rows.chunks_rule: ceil(kept / 51) = 6
        self.assertEqual([c['questions'] for c in pin['chunks']], [round((k + 1) * 258 / 6) - round(k * 258 / 6) for k in range(6)])
        self.assertEqual(pin['salt'], ids['salt'])
        block = self.block(STAGE1.read_text(encoding='utf-8'))
        self.assertIn('SRC=$W/modules-cpu/py4f/fresh-1217/gen.jsonl', block)
        self.assertEqual(pin['source'], 'C:/Users/xenod/mip-work/modules-cpu/py4f/fresh-1217/gen.jsonl')
        self.assertEqual(ids['out'].replace('\\', '/') + '/gen.jsonl', pin['source'])
        self.assertIn(f"SRC_SHA256={pin['source_sha256']}", block)
        self.assertIn(f"IDS_SHA16={pin['ids_sha256_16']}", block)
        self.assertIn(f"SALT={pin['salt']}", block)
        self.assertIn(f"NCHUNK={len(pin['chunks'])}", block)
        self.assertIn(f"ROWS_SHA16={pin['rows_file']['file_sha256_16']}", block)
        for k, c in enumerate(pin['chunks']):
            self.assertIn(f"C{k:02d}_SHA16={c['file_sha256_16']}", block)
            self.assertIn(f"c{k:02d}=$C{k:02d}_SHA16", block)
        self.assertEqual(sum(c['questions'] for c in pin['chunks']), 258)

    def test_its_folders_are_its_own(self):
        text = STAGE1.read_text(encoding='utf-8')
        start = text.index('elif [ $SETN = fresh-1217 ]; then')
        sel = text[start:text.index('\nelse\n', start)]
        self.assertIn('ROWS=$P/rows-py4f-fresh1217.jsonl; BOX=$W/modules-cpu/py4f/box-fresh1217.json', sel)
        self.assertIn('CHUNKS="c00 c01 c02 c03 c04 c05"; TAGBASE=pyf17', sel)
        for other in ('py4ff', 'py4fg', 'py4fgf'):   # no earlier set's tag contains it or is contained in it (pick() takes bed4/fp-<tag>-cNN)
            self.assertNotIn(other, 'pyf17')
            self.assertNotIn('pyf17', other)
        for part in (self.block(text), sel):   # code lines: nothing of fresh-1211's halves
            code = '\n'.join(ln for ln in part.splitlines() if not ln.lstrip().startswith('#'))
            for k in ('fresh-1211', 'fresh1211', 'gen-final', 'py4fg'):
                self.assertNotIn(k, code)

    def test_the_smoke_refuses_a_fresh_1217_id(self):
        text = STAGE1.read_text(encoding='utf-8')
        line = next(ln for ln in text.splitlines() if 'pyf17gen-' in ln and 'python -c' in ln)
        prog = line.split('python -c "', 1)[1].rsplit('" \\', 1)[0]
        ids = json.loads(IDS1217.read_text(encoding='utf-8'))
        kept = ids['files']['gen.jsonl']['ids_in_order'][0]
        dropped = ids['dropped_ids'][0]['id']
        smoke = text.split('SMOKE_IDS="', 1)[1].split('"', 1)[0].split()
        run = lambda *a: subprocess.run(['python', '-c', prog, str(IDS1217), *a], capture_output=True).returncode
        self.assertEqual(run(*smoke), 0)   # PY4e final's smoke ids: none of fresh-1217
        self.assertEqual(run(*smoke, kept), 1)
        self.assertEqual(run(dropped), 1)
        self.assertEqual(run('pyf17gen-999'), 1)   # the stem alone


@unittest.skipUnless(SH, 'no sh')
class NewArguments(unittest.TestCase):
    SHA = 'a' * 40

    def test_refusals(self):
        for script, args, want in ((STAGE1, ('--dry', 'rows', self.SHA, 'final'), 'fresh-1211, fresh94 or smoke'),
                                   (FORK, ('--dry', self.SHA, 'fresh-1211-final', '--pair', 'py4fta', '--live', '4', 'b.jsonl'), 'py4fal only'),
                                   (FORK, ('--dry', self.SHA, 'fresh-1211-final', 'b.jsonl'), '--live is required'),
                                   (FORK, ('--dry', self.SHA, 'fresh-1211-final', '--live', '5', 'b.jsonl'), 'is 1 to 4'),
                                   (FORK, ('--dry', self.SHA, 'fresh-1217', '--pair', 'py4fta', '--live', '4', 'b.jsonl'), 'py4fal only (read rules addendum A11)'),
                                   (FORK, ('--dry', self.SHA, 'fresh-1217', 'b.jsonl'), '--live is required for fresh-1217'),
                                   (FORK, ('--dry', self.SHA, 'fresh-1217', '--live', '5', 'b.jsonl'), 'for fresh-1217 is 1 to 4'),
                                   (FORK, ('--dry', self.SHA, 'fresh-1217', '--live', '6', 'b.jsonl'), 'for fresh-1217 is 1 to 4'),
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
                             (STAGE1, ('--dry', 'all', self.SHA, 'fresh-1217')),
                             (FORK, ('--dry', self.SHA, 'fresh-1217', '--live', '3', 'b.jsonl')),
                             (FORK, ('--dry', self.SHA, 's', '--pair', 'py4fta', 'b.jsonl')),
                             (FORK, ('--dry', self.SHA, 's', '--live', '5', '--pair', 'py4fta', 'b.jsonl'))):
            with self.subTest(script=script.name):
                r = run_sh(script, *args)
                self.assertEqual(r.returncode, 1)
                self.assertIn('is not at', r.stdout)


if __name__ == '__main__':
    unittest.main()
