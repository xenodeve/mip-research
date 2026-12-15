"""The two channel end-to-end tests that failed on LANTA (jobs 6809504, 6809628: tools.test_py4_fork.EndToEnd.test_arms at v1's
closes_after_steer, tools.test_search_steer.EndToEnd.test_run at the retrieved event's applied), run as they are, with what the
tests throw away kept: the fake llama-server's stdout (its `mip-channel: no plan for slot S seq Q in N ms` lines), its --timing file
(per ask: how long the shim waited for the plan, and whether it came), every record's events (a steer's `not_applied` reason:
`no plan in time` / `dropped` is the channel's wait, `no plan: the service made none` / `declined` is the reader or the text) and the
temp folders (not removed).

    MIP_TOK=$TOKDIR python scripts/lanta/e2e_probe.py OUTDIR [WAIT_MS]

E2E_NAGLE=1 runs the fake shim with --nagle (no TCP_NODELAY, as when the suite failed). WAIT_MS replaces the tests' --wait-ms
1000 (the shim's wait for a plan) to show the failure a short wait gives. CPU only; no engine.
Run from the repo root. Prints one summary; OUTDIR holds timing-*.jsonl, server-*.log and probe.json."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
wait = sys.argv[2] if len(sys.argv) > 2 else None
sys.path.insert(0, os.getcwd())
real_popen, real_mkdtemp = subprocess.Popen, tempfile.mkdtemp
servers, kept = [0], []


def popen(cmd, *a, **k):
    if isinstance(cmd, (list, tuple)) and any(str(c).endswith('fake_llama_server.py') for c in cmd):
        servers[0] += 1
        cmd = list(cmd) + ['--timing', str(out / f'timing-{servers[0]}.jsonl')]
        if wait:
            cmd[cmd.index('--wait-ms') + 1] = wait
        if os.environ.get('E2E_NAGLE') == '1':
            cmd.append('--nagle')   # the fake shim without TCP_NODELAY, as it was when the suite failed
        k['stdout'] = open(out / f'server-{servers[0]}.log', 'w', encoding='utf-8')
        k.pop('stderr', None)
        k['stderr'] = subprocess.STDOUT
    return real_popen(cmd, *a, **k)


def mkdtemp(*a, **k):
    p = real_mkdtemp(*a, **k)
    kept.append(p)
    return p


import tools.test_py4_fork as A  # noqa: E402
import tools.test_search_steer as S  # noqa: E402

import traceback  # noqa: E402


class Result(unittest.TestResult):
    """Keeps, per failure, the test id, the exception type and the failing line of the test file: never the assertion's message,
    which can hold an answer's text (assertIn on a record's text)."""
    def __init__(self):
        super().__init__()
        self.out = []

    def _keep(self, test, err, how):
        frames = [f for f in traceback.extract_tb(err[2]) if Path(f.filename).name.startswith('test_')]
        self.out.append(dict(test=test.id(), how=how, exc=err[0].__name__,
                             at=f'{Path(frames[-1].filename).name}:{frames[-1].lineno}' if frames else None))

    def addFailure(self, test, err):
        self._keep(test, err, 'fail')

    def addError(self, test, err):
        self._keep(test, err, 'error')


with mock.patch.object(subprocess, 'Popen', popen), mock.patch('shutil.rmtree', lambda *a, **k: None), \
        mock.patch.object(tempfile, 'mkdtemp', mkdtemp):
    res = Result()
    unittest.TestSuite([A.EndToEnd('test_arms'), S.EndToEnd('test_run')]).run(res)

summary = dict(nagle=os.environ.get('E2E_NAGLE') == '1', wait_ms=wait or '1000 (the tests\')', ran=res.testsRun, failures=res.out, servers=[], records=[])
for i in range(1, servers[0] + 1):
    tf, lf = out / f'timing-{i}.jsonl', out / f'server-{i}.log'
    rows = [json.loads(x) for x in tf.read_text(encoding='utf-8').splitlines() if x.strip()] if tf.exists() else []
    got = sorted(x['wait_ms'] for x in rows if x['got'])
    log = lf.read_text(encoding='utf-8', errors='replace').splitlines() if lf.exists() else []
    summary['servers'].append(dict(n=i, asks=len(rows), missed=sum(not x['got'] for x in rows), slowest_plans_ms=got[-5:],
                                   no_plan_lines=[x for x in log if 'no plan' in x][:5]))
def numbers(d):
    """The numeric leaves of a dict (a count), every string dropped."""
    if isinstance(d, dict):
        return {k: v for k, v in ((k, numbers(v)) for k, v in d.items()) if v is not None and v != {}}
    return d if isinstance(d, (int, float)) and not isinstance(d, bool) else None


def short(v):
    """An event's field as a label: numbers, booleans and short fixed strings (a reason) kept, anything longer cut to its length."""
    if isinstance(v, str) and len(v) > 60:
        return f'<{len(v)} chars>'
    if isinstance(v, (list, tuple)):
        return [short(x) for x in v][:8]
    return v if v is None or isinstance(v, (int, float, bool, str)) else type(v).__name__


for p in kept:
    for rec in sorted(Path(p).rglob('records.json')):
        for r in json.loads(rec.read_text(encoding='utf-8')):
            for e in r.get('events', ()):
                keys = ('kind', 'what', 'by', 'action', 'at', 'applied', 'not_applied', 'done', 'dropped', 'dropped_node', 'refused',
                        'withheld', 'declined', 'after_steer', 'kinds', 'cut_tokens', 'model_tokens')
                summary['records'].append(dict(arm=rec.parent.name, **{k: short(e[k]) for k in keys if k in e}))
    for rep in sorted(Path(p).rglob('report.json')):   # fork_probe's act counts (numbers only)
        acts = json.loads(rep.read_text(encoding='utf-8')).get('acts') or {}
        summary.setdefault('acts', {})[rep.parent.name] = numbers(acts)
summary['temp_dirs'] = kept
(out / 'probe.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
print(json.dumps({k: v for k, v in summary.items() if k != 'records'}, indent=1))
for e in summary['records']:
    print(e)
