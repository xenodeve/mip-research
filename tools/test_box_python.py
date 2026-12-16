"""serve/sandbox/isolation.py on Linux: which bwrap and which python the box runs (results/lanta/q3-gate-plan.md). Hermetic: nothing is
spawned, no bwrap is needed; the functions that choose the executables are called on paths made here.

Why it matters: `_PosixBox` spawns with the box's own environment, whose PATH is /usr/local/bin:/usr/bin:/bin, and Popen searches that
PATH when it is given an env. So a bwrap found on the job's PATH (a user build, LANTA: no system bwrap) must reach Popen as an absolute
path, and `python` inside the box is the system's (LANTA: 3.6.15) unless MIP_BOX_PYTHON names another, bound read-only into the box."""
import os
import shutil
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

    def test_bwrap_reaches_popen_as_an_absolute_path(self):
        with mock.patch.object(I.shutil, 'which', return_value='/project/x/opt/bwrap/bin/bwrap'):
            line = I.bwrap_argv(I.Policy(), self.box, ['/usr/bin/true'])
        self.assertEqual(line[0], '/project/x/opt/bwrap/bin/bwrap')
        self.assertEqual(line[-2:], ['--', '/usr/bin/true'])

    def test_no_bwrap_is_refused(self):
        with mock.patch.object(I.shutil, 'which', return_value=None):
            with self.assertRaises(I.IsolationError):
                I.bwrap_argv(I.Policy(), self.box, ['/usr/bin/true'])

    def test_the_box_python_is_bound_read_only_and_runs_by_absolute_path(self):
        py = _exe(self.d / 'boxpy' / 'bin' / 'python')
        self.box.python = str(py)
        with mock.patch.object(I.shutil, 'which', return_value='/opt/bwrap/bin/bwrap'):
            line = I.bwrap_argv(I.Policy(), self.box, I.resolve_argv(['python', '-I', '-B', 'r.py'], self.box.python))
        prefix = str(self.d / 'boxpy')
        i = line.index(prefix)
        self.assertEqual(line[i - 1:i + 2], ['--ro-bind', prefix, prefix])
        self.assertNotIn(['--bind', prefix, prefix], [line[k:k + 3] for k in range(len(line))])
        self.assertEqual(line[line.index('--') + 1:], [str(py), '-I', '-B', 'r.py'])
        self.assertIn('--unshare-all', line)   # the network stays off

    def test_the_box_environment_puts_its_python_first(self):
        box = SimpleNamespace(tmpdir=self.d / 'tmp', python='/project/x/opt/boxpy/bin/python')
        env = I._PosixBox._environment(box)
        self.assertEqual(env['PATH'], '/project/x/opt/boxpy/bin:/usr/local/bin:/usr/bin:/bin')
        box.python = None
        self.assertEqual(I._PosixBox._environment(box)['PATH'], '/usr/local/bin:/usr/bin:/bin')


if __name__ == '__main__':
    unittest.main()
