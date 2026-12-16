"""gate_stamp_label.py: the label of an integration gate stamp made on LANTA (scripts/lanta/integration-gate.sbatch), so it is never taken
for a PC stamp. The gate itself is the tree's own scripts/pc/integration_gate.py, unchanged (the stamp names the commit of the tree it ran
from, so a port in this runner repo could not stamp the tree); this step only adds fields to the stamp it wrote.

  python gate_stamp_label.py --raw RAW --out OUT --sha SHA --partition P --job J --node N --box-backend B
  python gate_stamp_label.py --backend TREE      prints the box backend the tree's serve/sandbox/isolation.py would use here

Added: `env` (the label: the gate runs against scripts/pc/fake_llama_server.py, CPU only, whatever partition held the job; a gpu-limited
job is labelled `· LANTA A100` by the partition it ran on) and `lanta` (job, node, partition, the box backend the code module sets ran in,
the MathBackend device: Fraction, as MIP_EXPR_DEVICE is unset; the frozen trees' CUDA path opens a Windows DLL). No field the gate wrote
is changed: `skipped` stays as the gate wrote it, so a set that could not run here is listed, never passed (a reader decides: py4f_fork.sh
refuses a stamp whose code-check-ban-read-antiloop set did not pass; preflight_stamp.check refuses any skip).
Refused (exit 1, nothing written): a stamp of another commit than SHA, a dirty one, one already labelled (`env` present), an unreadable
one. Prints one line: the commit, the number of flag sets, the skipped steps, and code-check-ban-read-antiloop's status. Exit 0 written.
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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--backend', metavar='TREE', help='print the box backend of TREE\'s isolation.py here, and stop')
    ap.add_argument('--raw')
    ap.add_argument('--out')
    ap.add_argument('--sha')
    ap.add_argument('--partition')
    ap.add_argument('--job')
    ap.add_argument('--node')
    ap.add_argument('--box-backend')
    a = ap.parse_args(argv)
    if a.backend:
        sys.path.insert(0, str(Path(a.backend).resolve()))
        from serve.sandbox.isolation import Isolation
        print(backend_of(Isolation.report()))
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
    s['lanta'] = dict(job=a.job, node=a.node, partition=a.partition, box_backend=a.box_backend, expr_device='fraction')
    Path(a.out).write_text(json.dumps(s, indent=1), encoding='utf-8')
    code = ((s.get('modules') or {}).get('code-check-ban-read-antiloop') or {}).get('status')
    print(f'labelled {a.out}: commit {s["commit"][:7]}, {len(s.get("flag_sets") or [])} flag sets, skipped {s.get("skipped")!r}, '
          f'code-check-ban-read-antiloop {code}, env {s["env"]!r}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
