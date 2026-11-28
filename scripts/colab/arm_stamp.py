"""arm_stamp.py: the per-arm stamp check of a concurrent or sequential stage (Colab session 3, the developer's decision of 2026-11-27:
"the launcher checks each arm's flags against the stamp"). scripts/colab/run_sandbox_available.sh runs it for every arm before any
arm starts; one refusal stops the stage.

  python3 arm_stamp.py --repo REPO [--stamp PATH] --arm ARM -- <the arm's whole command: python3 ... tools/igc/tir4b.py run ...>

The arm's flags are the words after `run` less the harness's own (HARNESS_VALUE with their value, HARNESS_BARE alone): what is left is
what the arm changes in tir4b. Then, by the arm:
- an arm of smoke_l4.VM_ONLY (model code: tool, fence, open, open-cr, best, best-route) passes when its model-code part is there, as one
  contiguous run, and the rest (its PC part) is a stamped flag set, as the stamp already records `pilot-best` for `best`;
- `final` and `bx-final` (the final stage's combination, chosen on the VM after the stamp was written) pass when the stamp itself
  passes for this commit (tools/igc/preflight_stamp.check with the stamp's own stack: commit, clean tree, no step skipped) and every
  flag unit of the arm (a `--flag` with the words that follow it up to the next `--flag`) is a unit of some stamped flag set or of a
  VM_ONLY part;
- every other arm passes when its flags hash to a stamped flag set (preflight_stamp.check: the commit, a clean tree, no step skipped).
Exit 0 when the arm passes (one line on stdout), 5 when it is refused (the reason on stderr).
"""
import argparse
import importlib.util
import json
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# tir4b's options the harness sets for every arm (rows, out folder, seeds, answers in flight, the service port and the mux's tag): one
# value each; --ids alone. None of them changes what MIP does to an answer.
HARNESS_VALUE = ('--model', '--server', '--rows', '--out', '--samples', '--seed', '--live', '--channel-port', '--channel-tag')
HARNESS_BARE = ('--ids',)
REFUSED = 5


def smoke():
    spec = importlib.util.spec_from_file_location('smoke_l4_for_arm_stamp', HERE / 'smoke_l4.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def arm_flags(cmd):
    """The words after tir4b's `run` in `cmd`, less the harness's own options."""
    words = list(cmd)
    start = next((k + 1 for k, w in enumerate(words) if w == 'run' and k and words[k - 1].endswith('tir4b.py')), None)
    if start is None:
        raise ValueError('not a tir4b `run` command line')
    out, k = [], start
    while k < len(words):
        w = words[k]
        if w in HARNESS_VALUE:
            k += 2
            continue
        if w in HARNESS_BARE:
            k += 1
            continue
        out.append(w)
        k += 1
    return out


def units(flags):
    """[(flag, value words ...)]: each `--flag` with the words after it up to the next `--flag`."""
    out = []
    for w in flags:
        if w.startswith('--') or not out:
            out.append((w,))
        else:
            out[-1] = out[-1] + (w,)
    return out


def check_arm(stamp, commit, arm, flags, sm=None):
    """(ok, note or reason) for an arm whose flags (harness's own removed) are `flags`."""
    from tools.igc import preflight_stamp
    sm = sm or smoke()
    stamp = Path(stamp)
    if arm in getattr(sm, 'FINAL_ARMS', ()):
        try:
            s = json.loads(stamp.read_text(encoding='utf-8'))
        except (OSError, ValueError) as e:
            return False, f'no readable stamp at {stamp} ({e})'
        ok, why = preflight_stamp.check(stamp, commit, s.get('flags') or [])
        if not ok:
            return False, why
        known = set()
        for x in s.get('flag_sets') or []:
            known.update(units(x.get('flags') or []))
        known.update(units(s.get('flags') or []))
        for vm in sm.VM_ONLY.values():
            known.update(units(shlex.split(vm)))
        loose = [' '.join(u) for u in units(flags) if u not in known]
        if loose:
            return False, f'arm {arm}: flags in no stamped set and no model-code part: {", ".join(loose)}'
        return True, f'arm {arm}: every flag of it is in a stamped set or a model-code part ({why})'
    if arm in sm.VM_ONLY:
        try:
            pc = sm.pc_part(arm, flags)
        except ValueError as e:
            return False, str(e)
        ok, why = preflight_stamp.check(stamp, commit, pc)
        return ok, (f'arm {arm}: PC part stamped, model-code part `{sm.VM_ONLY[arm]}` run on the VM only ({why})' if ok
                    else f'arm {arm} (its PC part): {why}')
    ok, why = preflight_stamp.check(stamp, commit, flags)
    return ok, f'arm {arm}: {why}'


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if '--' not in argv:
        print('usage: arm_stamp.py --repo REPO [--stamp PATH] --arm ARM -- <command>', file=sys.stderr)
        return 2
    cut = argv.index('--')
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', required=True)
    ap.add_argument('--stamp', default=None)
    ap.add_argument('--arm', required=True)
    a = ap.parse_args(argv[:cut])
    sys.path.insert(0, str(ROOT))
    from tools.igc import preflight_stamp
    stamp = Path(a.stamp) if a.stamp else preflight_stamp.stamp_path(a.repo)
    try:
        flags = arm_flags(argv[cut + 1:])
    except ValueError as e:
        print(f'REFUSED arm {a.arm}: {e}', file=sys.stderr)
        return REFUSED
    ok, why = check_arm(stamp, preflight_stamp.commit_of(a.repo), a.arm, flags)
    if ok:
        print(f'stamp ok: {why}', flush=True)
        return 0
    print(f'REFUSED {why}', file=sys.stderr)
    return REFUSED


if __name__ == '__main__':
    sys.exit(main())
