"""--turn-anchor carried by PY4d's fork runner (modules master plan PY4f-tc, Next up item 1): the flag reaches tir4b.Arm only on the
py4fta pair (smoke_l4.PY4F_AL_TA), and every arm that existed before it is built byte for byte as before.

The baseline is the runner's make_arm as it was before the flag (commit ca80027, copied below verbatim as `make_arm_before`), and,
when git and that commit are at hand, the function loaded from that commit itself, so the comparison is never the new code with itself.
"""
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.pc import py4d_fork as F

ROOT = Path(__file__).resolve().parents[1]
BEFORE = 'ca80027'   # the last commit of scripts/pc/py4d_fork.py without turn_anchor
OLD_ARMS = ('py4a', 'py4d', 'py4e', 'py4de', 'py4e-ref', 'py4de-ref', 'py4eal', 'py4eal-ref', 'py4fal', 'py4fal-ref')


def make_arm_before(args):
    """scripts/pc/py4d_fork.py make_arm at ca80027, verbatim (the ANSWER_ACTS tuple of that commit inlined)."""
    from tools.igc import tir4b as T
    answer_acts = ('guard_progress', 'loop_close', 'answer_close', 'answer_rewind', 'early_cycle', 'shape_cap', 'cover_cap')
    return T.Arm(trust=args.trust_line, inline_style=args.inline_style, channel=args.channel, code_check=args.code_check,
                 code_return=args.code_return,
                 **(dict(code_ban=True) if getattr(args, 'code_ban', False) else {}),
                 **(dict(code_ban_read=True) if getattr(args, 'code_ban_read', False) else {}),
                 **{k: getattr(args, k) for k in answer_acts})


def make_arm_from_git():
    """make_arm of scripts/pc/py4d_fork.py at BEFORE, loaded from git, or None (no git, or the commit is not in this clone)."""
    try:
        src = subprocess.run(['git', '-C', str(ROOT), 'show', f'{BEFORE}:scripts/pc/py4d_fork.py'], capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if src.returncode != 0:
        return None
    d = Path(tempfile.mkdtemp())
    (d / 'py4d_fork_before.py').write_bytes(src.stdout)
    spec = importlib.util.spec_from_file_location('py4d_fork_before', d / 'py4d_fork_before.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.make_arm


def attrs(arm):
    """Every attribute of an Arm, as one string: equal strings are the same Arm, byte for byte."""
    return repr(sorted(vars(arm).items()))


def parsed(arm):
    return F.arm_args(ROOT, arm, 'm', 'http://x', 'o', 8105, 6, 2)[0]


class TurnAnchorAbsent(unittest.TestCase):
    def test_every_existing_arm_is_built_as_before(self):
        before = [make_arm_before]
        git = make_arm_from_git()
        if git is not None:
            before.append(git)
        for arm in OLD_ARMS:
            args = parsed(arm)
            self.assertFalse(getattr(args, 'turn_anchor', False), arm)
            now = F.make_arm(args)
            self.assertFalse(now.turn_anchor, arm)
            for old in before:
                with self.subTest(arm=arm, baseline=old.__module__):
                    self.assertEqual(attrs(now), attrs(old(args)))

    def test_the_git_baseline_was_read_when_git_is_here(self):
        # informational: the verbatim copy is the baseline either way; this says which ran
        if make_arm_from_git() is None:
            self.skipTest(f'git or commit {BEFORE} not at hand: the verbatim copy is the only baseline')


class TurnAnchorArms(unittest.TestCase):
    def test_the_anchor_arms_differ_from_py4fal_by_the_flag_alone(self):
        for arm, ref in (('py4fta', 'py4fal'), ('py4fta-ref', 'py4fal-ref')):
            a, b = parsed(arm), parsed(ref)
            self.assertTrue(a.turn_anchor)
            self.assertEqual({k for k in vars(a) if vars(a)[k] != vars(b).get(k)}, {'turn_anchor'})
            x, y = vars(F.make_arm(a)), vars(F.make_arm(b))
            self.assertEqual({k for k in x if x[k] != y.get(k)}, {'turn_anchor'})
            self.assertTrue(x['turn_anchor'])

    def test_pairs_and_identity(self):
        self.assertEqual(F.REFERENCE['py4fta'], 'py4fta-ref')
        self.assertTrue(F.is_reference('py4fta-ref'))
        self.assertIn('turn_anchor', F.KNOWN)
        # an arm that is not py4fta cannot carry the flag: the identity check refuses it
        args = parsed('py4fal')
        args.turn_anchor = True
        with self.assertRaises(SystemExit):
            F.check_identity('py4fal', args)

    def test_a_tree_without_the_set_is_refused(self):
        d = Path(tempfile.mkdtemp())
        (d / 'scripts' / 'colab').mkdir(parents=True)
        src = (ROOT / 'scripts' / 'colab' / 'smoke_l4.py').read_text(encoding='utf-8')
        cut = '\n'.join(ln for ln in src.splitlines() if not ln.startswith('PY4F_AL_TA ='))
        (d / 'scripts' / 'colab' / 'smoke_l4.py').write_text(cut, encoding='utf-8')
        with self.assertRaises(SystemExit):
            F.arm_args(d, 'py4fta', 'm', 'http://x', 'o', 8105, 6, 2)


if __name__ == '__main__':
    unittest.main()
