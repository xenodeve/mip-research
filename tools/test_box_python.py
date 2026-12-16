"""serve/sandbox/isolation.py on Linux: which bwrap and which python the box runs (results/lanta/q3-gate-plan.md). Hermetic: nothing is
spawned, no bwrap is needed; the functions that choose the executables are called on paths made here.

Why it matters: `_PosixBox` spawns with the box's own environment, whose PATH is /usr/local/bin:/usr/bin:/bin, and Popen searches that
PATH when it is given an env. So a bwrap found on the job's PATH (a user build, LANTA: no system bwrap) must reach Popen as an absolute
path, and `python` inside the box is the system's (LANTA: 3.6.15) unless MIP_BOX_PYTHON names another, bound read-only into the box."""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from serve.sandbox import isolation as I


def _exe(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('#!/bin/sh\n', encoding='utf-8')
    path.chmod(0o755)
    return path


class BoxPython(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)

    def test_unset_or_empty_is_none(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(I.BOX_PYTHON_ENV, None)
            self.assertIsNone(I.box_python())
        with mock.patch.dict(os.environ, {I.BOX_PYTHON_ENV: ''}):
            self.assertIsNone(I.box_python())

    def test_an_executable_given_by_absolute_path(self):
        py = _exe(self.d / 'boxpy' / 'bin' / 'python3.11')
        with mock.patch.dict(os.environ, {I.BOX_PYTHON_ENV: str(py)}):
            self.assertEqual(I.box_python(), str(py))

    def test_refused_never_a_silent_fallback_to_the_system_python(self):
        for bad in ('python3.11', str(self.d / 'missing' / 'bin' / 'python'), str(self.d)):
            with mock.patch.dict(os.environ, {I.BOX_PYTHON_ENV: bad}):
                with self.assertRaises(I.IsolationError, msg=bad):
                    I.box_python()

    def test_the_prefix_bound_is_the_folder_above_bin(self):
        py = _exe(self.d / 'boxpy' / 'bin' / 'python')
        self.assertEqual(I.box_python_binds(str(py)), [str(self.d / 'boxpy')])

    def test_a_symlinked_interpreter_binds_both_prefixes(self):
        real = _exe(self.d / 'base' / 'bin' / 'python3.11')
        link = self.d / 'venv' / 'bin' / 'python'
        link.parent.mkdir(parents=True)
        try:
            link.symlink_to(real)
        except (OSError, NotImplementedError):
            self.skipTest('no symlinks here')
        self.assertEqual(I.box_python_binds(str(link)), [str(self.d / 'venv'), str(Path(os.path.realpath(real)).parent.parent)])

    def test_a_prefix_under_usr_is_already_bound(self):
        self.assertEqual(I.box_python_binds('/usr/bin/python3.11'), [])
        self.assertEqual(I.box_python_binds('/usr/local/bin/python3'), [])

    def test_python_names_map_to_it_and_nothing_else_does(self):
        py = '/project/x/opt/boxpy/bin/python'
        self.assertEqual(I.resolve_argv(['python', '-I', '-B', 'r.py'], py), [py, '-I', '-B', 'r.py'])
        self.assertEqual(I.resolve_argv(['python3', '-c', 'x'], py), [py, '-c', 'x'])
        self.assertEqual(I.resolve_argv(['/usr/bin/true'], py), ['/usr/bin/true'])
        self.assertEqual(I.resolve_argv(['python', '-V'], None), ['python', '-V'])


class Bwrap(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)
        self.box = SimpleNamespace(workdir=self.d / 'work', tmpdir=self.d / 'tmp', python=None)

    @staticmethod
    def _which(bwrap='/project/x/opt/bwrap/bin/bwrap', python3='/usr/bin/python3'):
        return lambda name, *a, **k: {'bwrap': bwrap, 'python3': python3}.get(name)

    def test_bwrap_reaches_popen_as_an_absolute_path(self):
        with mock.patch.object(I.shutil, 'which', side_effect=self._which()):
            line = I.bwrap_argv(I.Policy(), self.box, ['/usr/bin/true'])
        self.assertEqual(line[0], '/project/x/opt/bwrap/bin/bwrap')
        self.assertEqual(line[-1], '/usr/bin/true')

    def test_no_bwrap_is_refused(self):
        with mock.patch.object(I.shutil, 'which', side_effect=self._which(bwrap=None)):
            with self.assertRaises(I.IsolationError):
                I.bwrap_argv(I.Policy(), self.box, ['/usr/bin/true'])

    def test_the_box_python_is_bound_read_only_and_runs_by_absolute_path(self):
        py = _exe(self.d / 'boxpy' / 'bin' / 'python')
        self.box.python = str(py)
        with mock.patch.object(I.shutil, 'which', side_effect=self._which('/opt/bwrap/bin/bwrap')):
            line = I.bwrap_argv(I.Policy(), self.box, I.resolve_argv(['python', '-I', '-B', 'r.py'], self.box.python))
        prefix = str(self.d / 'boxpy')
        i = line.index(prefix)
        self.assertEqual(line[i - 1:i + 2], ['--ro-bind', prefix, prefix])
        self.assertNotIn(['--bind', prefix, prefix], [line[k:k + 3] for k in range(len(line))])
        self.assertEqual(line[line.index('--') + 1:], [str(py), '-I', '-S', '-c', I.NPROC_LAUNCHER, '32', str(py), '-I', '-B', 'r.py'])
        self.assertIn('--unshare-all', line)   # the network stays off

    def test_the_box_environment_puts_its_python_first(self):
        box = SimpleNamespace(tmpdir=self.d / 'tmp', python='/project/x/opt/boxpy/bin/python')
        env = I._PosixBox._environment(box)
        self.assertEqual(env['PATH'], '/project/x/opt/boxpy/bin:/usr/local/bin:/usr/bin:/bin')
        box.python = None
        self.assertEqual(I._PosixBox._environment(box)['PATH'], '/usr/local/bin:/usr/bin:/bin')



class _FakeResource:
    RLIMIT_AS, RLIMIT_CPU, RLIMIT_NPROC, RLIMIT_CORE, RLIMIT_FSIZE = 'AS', 'CPU', 'NPROC', 'CORE', 'FSIZE'
    RLIM_INFINITY = -1

    def __init__(self, hard=-1):
        self.hard = hard
        self.set = {}

    def getrlimit(self, limit):
        return (self.hard, self.hard)

    def setrlimit(self, limit, value):
        self.set[limit] = value


class ProcessCap(unittest.TestCase):
    """PB-49, job 6811990: RLIMIT_NPROC set on bwrap itself made its CLONE_NEWUSER fail with EAGAIN once the job's user had more than 32
    tasks (kernel/user_namespace.c: the new namespace's NPROC max is the creator's rlimit, and kernel/ucount.c checks the user's whole
    count against it). The cap of 32 is now set inside the box, where it counts only the box's own tasks."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)

    def _limits(self, isolated):
        fake = _FakeResource()
        box = SimpleNamespace(policy=I.Policy(), isolated=isolated)
        with mock.patch.dict(sys.modules, {'resource': fake}):
            I._PosixBox._limits(box)
        return fake.set

    def test_bwrap_is_spawned_with_no_process_cap(self):
        got = self._limits(isolated=True)
        self.assertNotIn('NPROC', got)
        self.assertEqual(set(got), {'AS', 'CPU', 'CORE', 'FSIZE'})   # the other limits stay on bwrap, as before

    def test_the_none_backend_keeps_its_process_cap_unchanged(self):
        self.assertEqual(self._limits(isolated=False)['NPROC'], (32, 32))

    def test_the_box_runs_the_launcher_first_with_the_cap_of_32(self):
        box = SimpleNamespace(workdir=self.d / 'work', tmpdir=self.d / 'tmp', python=None)
        with mock.patch.object(I.shutil, 'which', side_effect=Bwrap._which()):
            line = I.bwrap_argv(I.Policy(), box, ['/usr/bin/true'])
        self.assertEqual(I.Policy().processes, 32)
        self.assertEqual(line[line.index('--') + 1:], ['/usr/bin/python3', '-I', '-S', '-c', I.NPROC_LAUNCHER, '32', '/usr/bin/true'])
        self.assertNotIn('--ulimit', ' '.join(line))

    def test_no_python_for_the_launcher_is_refused(self):
        box = SimpleNamespace(workdir=self.d / 'work', tmpdir=self.d / 'tmp', python=None)
        with mock.patch.object(I.shutil, 'which', side_effect=Bwrap._which(python3=None)):
            with self.assertRaises(I.IsolationError):
                I.bwrap_argv(I.Policy(), box, ['/usr/bin/true'])

    def _launch(self, fake, argv, execvp=None):
        calls = []
        execvp = execvp or (lambda f, a: calls.append((f, a)))
        with mock.patch.dict(sys.modules, {'resource': fake}), mock.patch.object(sys, 'argv', ['-c', *argv]), \
                mock.patch.object(os, 'execvp', side_effect=execvp):
            exec(compile(I.NPROC_LAUNCHER, '<launcher>', 'exec'), {'__name__': '__main__'})
        return calls

    def test_the_launcher_sets_32_inside_then_execs_the_target_by_its_path_search(self):
        fake = _FakeResource()
        calls = self._launch(fake, ['32', 'python', '-I', 'r.py'])
        self.assertEqual(fake.set, {'NPROC': (32, 32)})
        self.assertEqual(calls, [('python', ['python', '-I', 'r.py'])])

    def test_the_launcher_never_asks_above_the_hard_limit(self):
        fake = _FakeResource(hard=20)
        self._launch(fake, ['32', '/usr/bin/true'])
        self.assertEqual(fake.set, {'NPROC': (20, 20)})

    def test_a_target_that_cannot_run_exits_127(self):
        def fail(f, a):
            raise FileNotFoundError(2, 'No such file or directory')
        with self.assertRaises(SystemExit) as caught, mock.patch.object(sys, 'stderr'):
            self._launch(_FakeResource(), ['32', 'nope'], execvp=fail)
        self.assertEqual(caught.exception.code, 127)

    def test_the_launcher_parses_under_the_oldest_box_python(self):
        import ast
        ast.parse(I.NPROC_LAUNCHER, feature_version=(3, 6))


if __name__ == '__main__':
    unittest.main()
