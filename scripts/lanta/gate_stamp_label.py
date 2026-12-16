"""gate_stamp_label.py: the label of an integration gate stamp made on LANTA (scripts/lanta/integration-gate.sbatch), so it is never taken
for a PC stamp. The gate itself is the tree's own scripts/pc/integration_gate.py, unchanged (the stamp names the commit of the tree it ran
from, so a port in this runner repo could not stamp the tree); this step only adds fields to the stamp it wrote.

  python gate_stamp_label.py --raw RAW --out OUT --sha SHA --partition P --job J --node N --box-backend B [--box-bwrap W --box-python P]
  python gate_stamp_label.py --probe TREE [--want-python V]
                                                 starts one box as the tree's py1_oracle.Runner does (its isolation.py, its policy) and
                                                 runs `python -I -B` in it; prints `<backend>, python <version>` or `unavailable...`;
                                                 with --want-python, a box whose python is another version is `unavailable`

Added: `env` (the label: the gate runs against scripts/pc/fake_llama_server.py, CPU only, whatever partition held the job; a gpu-limited
job is labelled `· LANTA A100` by the partition it ran on) and `lanta` (job, node, partition, the box backend the code module sets ran in,
the MathBackend device: Fraction, as MIP_EXPR_DEVICE is unset; the frozen trees' CUDA path opens a Windows DLL). No field the gate wrote
is changed: `skipped` stays as the gate wrote it, so a set that could not run here is listed, never passed (a reader decides: py4f_fork.sh
refuses a stamp whose code-check-ban-read-antiloop set did not pass; preflight_stamp.check refuses any skip).
Why the probe runs a program and not only asks which backend is there: on Linux the box runs `python` from its own PATH
(/usr/local/bin:/usr/bin:/bin, serve/sandbox/isolation.py _PosixBox), not the job's conda env, so a node with no system python (or a
bwrap that is installed but cannot start) would fail every code set hours into the gate. The version is recorded: the PC's box runs its
own copy of the PC's CPython 3.11.9. A tree whose isolation.py reads MIP_BOX_PYTHON runs that interpreter instead; an older tree runs
the system's (LANTA 3.6.15), and --want-python refuses it (results/lanta/q3-gate-plan.md). `box_bwrap` and `box_python` in `lanta` are
what the job passed (the bwrap on its PATH with its version, MIP_BOX_PYTHON); the version that ran is in `box_backend`.
Refused (exit 1, nothing written): a stamp of another commit than SHA, a dirty one, one already labelled (`env` present), an unreadable
one. Prints one line: the commit, the number of flag sets, the skipped steps, and code-check-ban-read-antiloop's status. Exit 0 written
with no step skipped; exit 2 written with a skip (a skipped step is not passed, so the job fails, though py4f_fork.sh's own check reads
only the one module set's status).
"""
import argparse
import json
import sys
from pathlib import Path


def env_label(partition):
    where = 'LANTA A100' if partition == 'gpu-limited' else f'LANTA {partition}'
    return f'integration gate, fake server, CPU · {where}'


def backend_of(report):
    """The backend Isolation.start picks on Linux (bubblewrap, else none only with STRATA_SANDBOX_THROWAWAY=1), from Isolation.report()."""
    if report.get('bubblewrap', (False,))[0]:
        return 'bubblewrap'
    if report.get('none', (False,))[0]:
        return 'none (throwaway)'
    return 'unavailable'


def probe_with(report, start, want=None):
    """The probe on an Isolation.report() and a function that starts one box (raises when it cannot). With `want`, a box python of
    another version is `unavailable`: the code sets would run the model's programs under another interpreter than the PC's box."""
    backend = backend_of(report)
    if backend == 'unavailable':
        return backend
    try:
        box = start()
    except Exception as e:   # noqa: BLE001  the box's own error is the reason
        return f'unavailable: {backend} did not start ({str(e)[:200]})'
    try:
        r = box.run(['python', '-I', '-B', '-c', 'import sys; print(sys.version.split()[0])'], timeout=60)
    finally:
        box.kill()
    out = r.stdout.decode('utf-8', 'replace').strip() if isinstance(r.stdout, bytes) else str(r.stdout or '').strip()
    if r.exit_code != 0 or not out:
        err = r.stderr.decode('utf-8', 'replace') if isinstance(r.stderr, bytes) else str(r.stderr or '')
        return f'unavailable: {backend} started but its python did not run (exit {r.exit_code}: {err.strip()[:200]})'
    if want and out != want:
        return f'unavailable: {backend} runs python {out}, not {want} (MIP_BOX_PYTHON)'
    return f'{backend}, python {out}'


def probe(tree, want=None):
    """probe_with on the tree's own isolation.py, with py1_oracle.Runner's policy."""
    sys.path.insert(0, str(Path(tree).resolve()))
    from serve.sandbox.isolation import Isolation, Policy
    from scripts.pc import py1_oracle as P
    return probe_with(Isolation.report(), lambda: Isolation.start(Policy(memory_bytes=P.BOX_MEMORY, seconds=P.BOX_SECONDS)), want)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--probe', metavar='TREE', help='start one box with TREE\'s isolation.py, run its python, print what ran, and stop')
    ap.add_argument('--want-python', help='with --probe: the version the box\'s python must print (the PC\'s box: 3.11.9)')
    ap.add_argument('--raw')
    ap.add_argument('--out')
    ap.add_argument('--sha')
    ap.add_argument('--partition')
    ap.add_argument('--job')
    ap.add_argument('--node')
    ap.add_argument('--box-backend')
    ap.add_argument('--box-bwrap', help='the bwrap the job put on its PATH, with its --version')
    ap.add_argument('--box-python', help='MIP_BOX_PYTHON as the job set it')
    a = ap.parse_args(argv)
    if a.probe:
        print(probe(a.probe, a.want_python))
        return 0
    for k in ('raw', 'out', 'sha', 'partition', 'job', 'node', 'box_backend'):
        if not getattr(a, k):
            ap.error(f'--{k.replace("_", "-")} is required')
    try:
        s = json.loads(Path(a.raw).read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        print(f'REFUSED: the stamp {a.raw} is missing or unreadable ({e})')
        return 1
    if not isinstance(s, dict) or s.get('commit') != a.sha:
        print(f'REFUSED: the stamp is for commit {s.get("commit") if isinstance(s, dict) else None}, not {a.sha}')
        return 1
    if s.get('dirty') is not False:
        print('REFUSED: the gate ran on a tree with uncommitted changes (`dirty` is not false)')
        return 1
    if 'env' in s or 'lanta' in s:
        print('REFUSED: the stamp is already labelled')
        return 1
    s['env'] = env_label(a.partition)
    s['lanta'] = dict(job=a.job, node=a.node, partition=a.partition, box_backend=a.box_backend, expr_device='fraction',
                      box_bwrap=a.box_bwrap, box_python=a.box_python)
    Path(a.out).write_text(json.dumps(s, indent=1), encoding='utf-8')
    code = ((s.get('modules') or {}).get('code-check-ban-read-antiloop') or {}).get('status')
    print(f'labelled {a.out}: commit {s["commit"][:7]}, {len(s.get("flag_sets") or [])} flag sets, skipped {s.get("skipped")!r}, '
          f'code-check-ban-read-antiloop {code}, env {s["env"]!r}')
    return 2 if s.get('skipped') else 0


if __name__ == '__main__':
    sys.exit(main())
