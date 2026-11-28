"""Generated class tests for the third review of 2026-11-26, H7 (the bundle's allow-list) and H9 (the stop of the driver's own VM).

The oracle is the construction, not the code under test: each bundle is built clean or with one prohibited member of a known kind,
and the test asserts that kind is named (or that the clean bundle passes); each mocked Colab CLI states, by construction, whether the
driver's own VM is still up after each stop.
"""
import io
import json
import random
import tarfile
import tempfile
import unittest
from pathlib import Path

from scripts.colab import session_driver as sd
from scripts.pc import session3_uploads as su

N = 60
BASE = (('BUNDLE_COMMIT', b'c\n'), ('out/preflight-stamp.json', b'{"commit": "c"}\n'), ('tools/igc/x.py', b'print(1)\n'),
        ('third_party/llama.cpp/mip-channel.patch', b'diff --git a/x b/x\n'), ('scripts/colab/run.sh', b'echo 1\n'),
        ('serve/sandbox/k.py', b'x = 1\n'), ('tools/igc/rules/r.txt', b'rule\n'))
CLEAN_PREFIX = ('', './', '././', './././')
KEYS = ('id', 'question', 'rows', 'meta', 'items', 'value', 'text', 'n', 'family', 'k')


def variant(name, rnd):
    """A spelling of `name` that normalises back to it: leading `./`, a doubled slash, a `./` component."""
    parts = name.split('/')
    k = rnd.randrange(4)
    if k == 1 and len(parts) > 1:
        i = rnd.randrange(1, len(parts))
        parts.insert(i, '.')
    elif k == 2 and len(parts) > 1:
        i = rnd.randrange(1, len(parts))
        parts[i] = '/' + parts[i]   # joined: a doubled slash
    return rnd.choice(CLEAN_PREFIX) + '/'.join(parts)


def build(d, members, tag='b'):
    """A gzip tar of (name, data) members; data None with a type: ('sym' | 'hard' | 'fifo' | 'dir', target)."""
    p = Path(d) / f'{tag}.tar.gz'
    with tarfile.open(p, 'w:gz') as t:
        for name, data in members:
            ti = tarfile.TarInfo(name)
            if isinstance(data, tuple):
                kind, target = data
                ti.type = {'sym': tarfile.SYMTYPE, 'hard': tarfile.LNKTYPE, 'fifo': tarfile.FIFOTYPE, 'dir': tarfile.DIRTYPE,
                           'chr': tarfile.CHRTYPE}[kind]
                ti.linkname = target or ''
                t.addfile(ti)
            else:
                ti.size = len(data)
                t.addfile(ti, io.BytesIO(data))
    return p


def clean_tree(rnd, depth):
    """A JSON value with no answer key anywhere (keys drawn from KEYS)."""
    if depth <= 0 or rnd.random() < 0.2:
        return rnd.choice((1, 'x', None, True, 2.5))
    if rnd.random() < 0.5:
        return [clean_tree(rnd, depth - 1) for _ in range(rnd.randint(0, 3))]
    return {rnd.choice(KEYS): clean_tree(rnd, depth - 1) for _ in range(rnd.randint(0, 3))}


def plant(rnd, depth, key):
    """A JSON value whose one record at `depth` levels down holds the answer key `key`."""
    if depth == 0:
        return {'id': 'q1', 'question': 'What is 1+1?', key: '2'}
    inner = plant(rnd, depth - 1, key)
    if rnd.random() < 0.5:
        lst = [clean_tree(rnd, 2) for _ in range(rnd.randint(0, 2))]
        lst.insert(rnd.randint(0, len(lst)), inner)
        return lst
    d = {k: clean_tree(rnd, 2) for k in rnd.sample(KEYS[2:], 2)}
    d[rnd.choice(('rows', 'items', 'data', 'x'))] = inner
    return d


class H7AllowList(unittest.TestCase):
    def check(self, members, extra=()):
        with tempfile.TemporaryDirectory() as d:
            return su.check_bundle(build(d, members), extra)

    def test_clean_bundles_pass_under_every_spelling(self):
        rnd = random.Random(7)
        for _ in range(N):
            members = [(variant(n, rnd), data) for n, data in BASE]
            with self.subTest(names=[m[0] for m in members]):
                self.assertEqual(self.check(members), [])

    def test_dir_members_of_allowed_trees_pass(self):
        members = [('tools', ('dir', None)), ('tools/igc', ('dir', None)), ('third_party', ('dir', None)),
                   ('third_party/llama.cpp', ('dir', None)), ('out', ('dir', None)), ('./', ('dir', None))] + list(BASE)
        self.assertEqual(self.check(members), [])

    def test_members_outside_the_allow_list(self):
        rnd = random.Random(71)
        outside = ('results/x.json', 'docs/y.md', 'cuda/mathbackend/a.cu', 'README.md', 'AGENTS.md', 'tools/igc/probe/README.md',
                   'scripts/a100/run.sh', 'scripts/pc/build.cmd', 'third_party/qwenputer/LICENSE', 'build-mathbackend/n.json',
                   'serve/chat_template.jinja', 'nested_rows.json', 'tools/x.pyc', 'out/other.json')
        for name in outside:
            for _ in range(3):
                spelled = variant(name, rnd)
                with self.subTest(spelled):
                    bad = self.check(list(BASE) + [(spelled, b'{}\n' if name.endswith('.json') else b'x\n')])
                    self.assertTrue(any('not on the allow-list' in b and name in b for b in bad), bad)

    def test_dirs_outside_the_allow_list(self):
        for name in ('results', 'docs', 'cuda', 'third_party/qwenputer'):
            with self.subTest(name):
                bad = self.check(list(BASE) + [(name, ('dir', None))])
                self.assertTrue(any('not on the allow-list' in b for b in bad), bad)

    def test_paths_that_do_not_normalise_cleanly(self):
        cases = (('tools\\igc\\y.py', 'backslash'), ('/tools/y.py', 'absolute'), ('//tools/y.py', 'absolute'),
                 ('C:/tools/y.py', 'absolute'), ('c:tools/y.py', 'absolute'), ('a/../tools/y.py', '`..`'), ('../y.py', '`..`'),
                 ('tools/../../y.py', '`..`'), ('./../tools/y.py', '`..`'), ('tools/igc/..', '`..`'))
        for name, kind in cases:
            with self.subTest(name):
                bad = self.check(list(BASE) + [(name, b'print(2)\n')])
                self.assertTrue(any(kind in b for b in bad), bad)

    def test_duplicates_after_normalisation(self):
        rnd = random.Random(72)
        for _ in range(N):
            n, data = rnd.choice(BASE)
            a, b = variant(n, rnd), variant(n, rnd)
            with self.subTest((a, b)):
                bad = self.check(list(BASE) + [(a, data), (b, data)])
                self.assertTrue(any('a second member' in x for x in bad), bad)

    def test_links_and_devices(self):
        for kind in ('sym', 'hard', 'fifo', 'chr'):
            with self.subTest(kind):
                bad = self.check(list(BASE) + [('tools/igc/l.py', (kind, '/etc/passwd' if kind in ('sym', 'hard') else None))])
                self.assertTrue(any('not a file' in b for b in bad), bad)

    def test_answers_nested_at_any_depth_json(self):
        rnd = random.Random(73)
        for i in range(N):
            depth, key = rnd.randint(0, 8), rnd.choice(su.ANSWER_KEYS)
            doc = json.dumps(plant(rnd, depth, key)).encode()
            name = rnd.choice(('rows/r.json', 'rows/r.jsonl'))
            with self.subTest(depth=depth, doc=doc[:120]):
                bad = self.check(list(BASE) + [(variant(name, rnd), doc)], extra=(name,))
                self.assertTrue(any('answers' in b for b in bad), bad)

    def test_answers_in_one_line_of_jsonl(self):
        rnd = random.Random(74)
        for _ in range(N):
            lines = [json.dumps(clean_tree(rnd, 4)) for _ in range(rnd.randint(1, 6))]
            lines.insert(rnd.randint(0, len(lines)), json.dumps(plant(rnd, rnd.randint(0, 5), rnd.choice(su.ANSWER_KEYS))))
            with self.subTest(lines=lines[:3]):
                bad = self.check(list(BASE) + [('rows/r.jsonl', ('\n'.join(lines) + '\n').encode())], extra=('rows/r.jsonl',))
                self.assertTrue(any('answers' in b for b in bad), bad)

    def test_json_with_no_answer_passes(self):
        rnd = random.Random(75)
        for _ in range(N):
            name = rnd.choice(('rows/r.json', 'rows/r.jsonl'))
            if name.endswith('.jsonl'):
                doc = ''.join(json.dumps(clean_tree(rnd, 5)) + '\n' for _ in range(rnd.randint(1, 5))).encode()
            else:
                doc = json.dumps(clean_tree(rnd, 6)).encode()
            with self.subTest(doc=doc[:120]):
                self.assertEqual(self.check(list(BASE) + [(name, doc)], extra=(name,)), [])

    def test_unreadable_json_is_refused(self):
        for doc in (b'{"id": 1, ', b'\xff\xfe{', b'[' * 5000 + b']' * 5000):
            with self.subTest(doc=doc[:20]):
                bad = self.check(list(BASE) + [('rows/r.json', doc)], extra=('rows/r.json',))
                self.assertTrue(any('answers' in b or 'not readable' in b for b in bad), bad)

    def test_a_cr_in_the_patch_under_every_spelling(self):
        rnd = random.Random(76)
        base = [m for m in BASE if m[0] != su.PATCH]
        for _ in range(N):
            name = variant(su.PATCH, rnd)
            data = rnd.choice((b'diff --git a/x b/x\r\n', b'a\nb\r\n', b'\r'))
            with self.subTest(name):
                bad = self.check(base + [(name, data)])
                self.assertTrue(any('holds a CR' in b for b in bad), bad)

    def test_a_secret_under_an_allowed_tree_and_spelling(self):
        rnd = random.Random(77)
        for name in ('tools/.env', 'tools/igc/credentials.json', 'scripts/colab/id_rsa', 'serve/k.pem'):
            with self.subTest(name):
                bad = self.check(list(BASE) + [(variant(name, rnd), b'x\n')])
                self.assertTrue(any('secret' in b for b in bad), bad)


class Stop:
    """A mocked Colab CLI. `other_before`/`other_after`: the account's other VMs before `new` and after the session; the own VM is
    up from `new` until the stop that `stops_needed` says ends it (None: never). `listing`: whether the client has `sessions` (a
    listing that names the own VM while it is up), `listing_fails`: it answers None after `new`."""

    def __init__(self, clock, other_before=1, other_after=None, stops_needed=1, listing=False, listing_fails=False):
        self.clock, self.session = clock, 'mine'
        self.other_before = other_before
        self.other_after = other_before if other_after is None else other_after
        self.stops_needed, self.stops, self.own_up = stops_needed, 0, False
        self.listing_fails, self.opened = listing_fails, False
        if listing:
            self.sessions = self._sessions

    def _others(self):
        return self.other_after if self.opened else self.other_before

    def usage(self):
        return dict(balance=100.0, rate=2.0, active=self._others() + (1 if self.own_up else 0))

    def _sessions(self):
        if self.listing_fails and self.stops:
            return None
        return {f'other{i}' for i in range(self._others())} | ({'mine'} if self.own_up else set())

    def new(self, gpu):
        self.own_up = self.opened = True
        return True

    def upload(self, local, remote, timeout=900):
        return False

    def exec_file(self, path, env=None, timeout=120):
        return None

    def download(self, remote, local, timeout=900):
        return False

    def stop(self):
        self.stops += 1
        if self.stops_needed is not None and self.stops >= self.stops_needed:
            self.own_up = False
        return True


class H9OwnVMStop(unittest.TestCase):
    def run_driver(self, **kw):
        clock, sleeps, logs = [1000.0], [], []

        def sleep(s):
            sleeps.append(s)
            clock[0] += s
        with tempfile.TemporaryDirectory() as td:
            cli = Stop(clock, **kw)
            plan = dict(local=td, stages=[dict(name='s0', cmd='true', out='/tmp/o')], uploads=[])
            d = sd.SessionDriver(plan, cli, sleep=sleep, clock=lambda: clock[0], log=logs.append)
            rc = d.run()
        return rc, cli, d, sleeps, logs

    def test_another_vm_before_and_after_a_clean_stop(self):
        for listing in (False, True):
            for others in (1, 2, 5):
                with self.subTest(listing=listing, others=others):
                    rc, cli, d, sleeps, logs = self.run_driver(other_before=others, listing=listing)
                    self.assertNotEqual(rc, 4)
                    self.assertEqual(cli.stops, 1)
                    self.assertEqual(sleeps, [])
                    self.assertNotIn('STOP NOT CONFIRMED', logs[-1])

    def test_another_vm_that_stops_meanwhile(self):
        for listing in (False, True):
            with self.subTest(listing=listing):
                rc, cli, d, sleeps, logs = self.run_driver(other_before=2, other_after=1, listing=listing)
                self.assertNotEqual(rc, 4)
                self.assertEqual(cli.stops, 1)

    def test_own_vm_really_stuck(self):
        for listing in (False, True):
            for others in (0, 1, 3):
                with self.subTest(listing=listing, others=others):
                    rc, cli, d, sleeps, logs = self.run_driver(other_before=others, stops_needed=None, listing=listing)
                    self.assertEqual(rc, 4)
                    self.assertEqual(cli.stops, sd.STOP_TRIES)
                    self.assertIn('STOP NOT CONFIRMED', logs[-1])

    def test_own_vm_stopping_after_k_tries(self):
        for listing in (False, True):
            for k in range(1, sd.STOP_TRIES + 1):
                with self.subTest(listing=listing, k=k):
                    rc, cli, d, sleeps, logs = self.run_driver(other_before=1, stops_needed=k, listing=listing)
                    self.assertNotEqual(rc, 4)
                    self.assertEqual(cli.stops, k)
                    self.assertEqual(sum(sleeps), sum(sd.STOP_BACKOFF_S[:k - 1]))
                    self.assertEqual(d.t_stop - d.t_stop_asked, sum(sd.STOP_BACKOFF_S[:k - 1]))   # stamped at the confirmation

    def test_a_listing_that_stops_answering_is_not_a_stop(self):
        rc, cli, d, sleeps, logs = self.run_driver(other_before=1, listing=True, listing_fails=True)
        self.assertEqual(rc, 4)

    def test_a_vm_opened_by_someone_else_meanwhile_fails_loudly(self):
        # the count cannot tell this VM from a new one: the safe side is the loud exit, with the reason in the log
        rc, cli, d, sleeps, logs = self.run_driver(other_before=1, other_after=2)
        self.assertEqual(rc, 4)
        self.assertTrue(any('before `new`' in m for m in logs))

    def test_the_cli_reads_its_listing(self):
        cli = sd.ColabCLI('colab', 'l4c', log=lambda m: None)
        cli._run = lambda args, timeout: 'Active sessions:\n  l4c   L4   running\n  other-1  T4\n'
        self.assertIn('l4c', cli.sessions())
        cli._run = lambda args, timeout: 'No active sessions.\n'
        self.assertNotIn('l4c', cli.sessions())
        cli._run = lambda args, timeout: None
        self.assertIsNone(cli.sessions())


if __name__ == '__main__':
    unittest.main()
