"""bed4_reach.py: where each session-3 arm's own software acts on stored answers (bed 4, the per-arm bed; master plan T27, 2026-11-27).

CPU only, no model. Each job replays stored answers of one run (its ids.jsonl + records.json) through tir4b end to end against
scripts/pc/fake_llama_server.py (the integration gate's path: the real tir4b with the arm's exact flags, the channel and the stream
detectors), so every act an arm can make (a closing line, a verified close, a wrong path, a route write, a steered value, a stream
action) is recorded as it would be live, up to the limit of the fake server: the text after any act is the stored text, not what
the model would write (scripts/pc/fake_llama_server.py, "Limits"). So an act's place and its value are read; what the act did to
the answer is not (a replay stops at the touch; AGENTS.md "A value check is not a benefit").

  python scripts/pc/bed4_reach.py --jobs JOBS.json --out DIR [--tok DIR] [--live 8] [--signals tokprob,cand]

JOBS.json: [{"name": ..., "arm": <a smoke_l4.arm_table() arm>, "run": <run dir with ids.jsonl + records.json>,
             "only": ["id#sample", ...]}, ...]. Each job writes DIR/<name>/ (rows.jsonl, run/records.json, run/report.json, logs) and
DIR/<name>/done.json; a job with done.json is skipped (resumable: a stopped batch is started again and goes on). The arm's flags
are the record-only set (smoke_l4.PILOT_RECORD_ONLY) plus its own (smoke_l4.arm_table()), less any model-code part
(smoke_l4.pc_part): model code never runs here.

The stand-in tokenizer (tools/igc/stand_in_tokenizer.py) is used when transformers is missing: decode is exact, encode greedy, so the
token counts of software's inserted text differ from the model's tokenizer (an act's place is in the stored answer's tokens).
"""
import argparse
import json
import os
import shlex
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def _load(name, path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


SMOKE = _load('smoke_l4_for_bed4', ROOT / 'scripts' / 'colab' / 'smoke_l4.py')


def arm_flags(arm):
    """The arm's tir4b flags as a session-3 stage passes them, less its model-code part."""
    own = SMOKE.arm_table({}).get(arm)
    if own is None:
        raise SystemExit(f'unknown arm {arm}')
    return shlex.split(SMOKE.PILOT_RECORD_ONLY) + SMOKE.pc_part(arm, own)


from tools.igc.free_port import free_port as free_port   # below the ephemeral range, checked by a bind (LANTA job 6811778)


def rows_of(run, only, tok):
    """One row per question of `only`, its question read back from the stored prompt (scripts/pc/preflight.stored_rows)."""
    from tools.igc.tir4b import MATH_TAIL
    recs = {(r['id'], r['sample']): r for r in json.loads((Path(run) / 'records.json').read_text(encoding='utf-8'))}
    want = {a.rsplit('#', 1)[0] for a in only}
    rows = {}
    with open(Path(run) / 'ids.jsonl', encoding='utf-8') as f:
        for line in f:
            x = json.loads(line)
            if x['id'] not in want or x['id'] in rows:
                continue
            rec = recs[(x['id'], x['sample'])]
            q = tok.decode(x['prompt_ids']).split('<|im_start|>user\n', 1)[1].split('<|im_end|>')[0]
            if rec['suite'] == 'stdmath' and q.endswith(MATH_TAIL):
                q = q[:-len(MATH_TAIL)]
            rows[x['id']] = dict(id=x['id'], suite=rec['suite'], group=x['id'].rsplit('-', 1)[0], question=q, answer=rec['answer'])
    return list(rows.values())


def run_job(job, out, tok_dir, live, signals, timeout):
    d = Path(out) / job['name']
    if (d / 'done.json').exists():
        return json.loads((d / 'done.json').read_text(encoding='utf-8'))
    if d.exists():   # a job stopped before its end: started again from nothing
        import shutil
        shutil.rmtree(d)
    d.mkdir(parents=True)
    try:
        import transformers  # noqa: F401
        have_tf = True
    except ImportError:
        have_tf = False
    if have_tf:
        from transformers import AutoTokenizer
    else:
        from tools.igc.stand_in_tokenizer import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(str(tok_dir))
    rows = rows_of(job['run'], job['only'], tok)
    (d / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
    samples = 1 + max(int(a.rsplit('#', 1)[1]) for a in job['only'])
    flags = arm_flags(job['arm'])
    env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8')
    env['PYTHONPATH'] = os.pathsep.join(([] if have_tf else [str(ROOT / 'scripts' / 'pc' / 'stand_in_hf')]) + [str(ROOT)])
    port, cport = free_port(), free_port()
    began = time.monotonic()
    srv_log = open(d / 'fake-server.log', 'w', encoding='utf-8')
    srv = subprocess.Popen([sys.executable, str(ROOT / 'scripts' / 'pc' / 'fake_llama_server.py'), '--tok', str(tok_dir),
                            '--ids', str(Path(job['run']) / 'ids.jsonl'), '--only', *job['only'], '--port', str(port),
                            '--channel', f'127.0.0.1:{cport}', '--wait-ms', '1000', '--slots', str(live + 1)]
                           + (['--signals', signals] if signals else []),
                           cwd=str(ROOT), env=env, stdout=srv_log, stderr=subprocess.STDOUT)
    rc = None
    try:
        for _ in range(240):
            if srv.poll() is not None:
                raise SystemExit(f'{job["name"]}: the fake server exited at start')
            try:
                urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=2).read()
                break
            except OSError:
                time.sleep(0.5)
        cmd = [sys.executable, '-X', 'faulthandler', str(ROOT / 'tools' / 'igc' / 'tir4b.py'), 'run', '--model', str(tok_dir),
               '--server', f'http://127.0.0.1:{port}', '--rows', str(d / 'rows.jsonl'), '--samples', str(samples), '--seed', '1',
               '--ids', '--live', str(live), '--out', str(d / 'run'), '--channel-port', str(cport)] + flags
        (d / 'tir4b.cmd').write_text(subprocess.list2cmdline(cmd) + '\n', encoding='utf-8')
        with open(d / 'tir4b.out.log', 'w', encoding='utf-8') as so, open(d / 'tir4b.err.log', 'w', encoding='utf-8') as se:
            try:
                rc = subprocess.run(cmd, cwd=str(ROOT), env=env, stdout=so, stderr=se, timeout=timeout).returncode
            except subprocess.TimeoutExpired:
                rc = 'timeout'
    finally:
        srv.terminate()
        try:
            srv.wait(30)
        except subprocess.TimeoutExpired:
            srv.kill()
        srv_log.close()
    res = dict(name=job['name'], arm=job['arm'], run=job['run'], answers=len(job['only']), rc=rc, seconds=round(time.monotonic() - began),
               flags=flags, tokenizer='transformers' if have_tf else 'stand-in (greedy encode)')
    if rc == 0 and (d / 'run' / 'records.json').exists():
        (d / 'done.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    with open(Path(out) / 'progress.jsonl', 'a', encoding='utf-8') as f:
        f.write(json.dumps(res) + '\n')
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--jobs', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--tok', default=os.environ.get('MIP_TOK') or str(Path.home() / 'mip-work' / 'keep-2026-11-25' / 'q4b-tok'))
    ap.add_argument('--live', type=int, default=8)
    ap.add_argument('--signals', default=SMOKE.PILOT_SIGNALS)
    ap.add_argument('--timeout', type=int, default=7200)
    ap.add_argument('--only-jobs', nargs='*', default=[])
    a = ap.parse_args(argv)
    jobs = json.loads(Path(a.jobs).read_text(encoding='utf-8'))
    for job in jobs:
        if a.only_jobs and job['name'] not in a.only_jobs:
            continue
        res = run_job(job, a.out, a.tok, a.live, a.signals, a.timeout)
        print(json.dumps({k: res[k] for k in ('name', 'rc', 'seconds', 'answers')}), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
