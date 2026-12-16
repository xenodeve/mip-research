"""fork_bank_dry_run.py: the fork bank of 2026-11-26 (scripts/pc/fork_bank_1126.py) run end to end on this PC against the fake
llama-server, one sample per prefix and arm. It proves the pipeline (prefixes load, each arm's act is applied at the cut, records and
reports are written, the answer class is counted); it measures nothing: the fake replays the stored answers' tokens from their start
(it knows no prefix), so the continuations are not what a model would write.

  python scripts/pc/fork_bank_dry_run.py [--tok DIR] [--bank ~/mip-work/fork-bank-1126/forks.jsonl] [--out ~/mip-work/fork-bank-1126/dry]

A fresh fake server for each kind and arm (its state is keyed by the prompt, so arms would otherwise share a cursor). PYTHONPATH
carries scripts/pc/stand_in_hf when transformers is missing, as the preflight does.
"""
import argparse
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
KEEP = Path.home() / 'mip-work' / 'keep-2026-11-25'
BANK = Path.home() / 'mip-work' / 'fork-bank-1126'
ARMS = {'verified_close': ('base', 'treat', 'write'), 'wrong_path': ('base', 'check', 'fact', 'sentence')}
ACT_EVENT = {('verified_close', 'treat'): 'verified candidate close', ('verified_close', 'write'): 'verified close',
             ('wrong_path', 'check'): 'wrong path (check)', ('wrong_path', 'fact'): 'wrong path (fact)',
             ('wrong_path', 'sentence'): 'wrong path (sentence)'}


from tools.igc.free_port import free_port as free_port   # below the ephemeral range, checked by a bind (LANTA job 6811778)


def ids_files():
    tc = ROOT / 'results' / 'token-channel'
    out = [tc / s / a / 'ids.jsonl' for s in ('dev1', 'dev2', 'miss1') for a in ('a', 'b')]
    out += [KEEP / 'f10res' / 'f10_full' / a / 'ids.jsonl' for a in ('a', 'a2', 'a3')]
    out += [KEEP / 'l4-smoke-2026-11-25-1725' / s / o / 'smoke' / 'ids.jsonl' for s, o in (('s1x', 'smoke_out'), ('s2x', 's2_out'))]
    return [p for p in out if p.exists()]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--tok', default=str(KEEP / 'q4b-tok'))
    ap.add_argument('--bank', default=str(BANK / 'forks.jsonl'))
    ap.add_argument('--out', default=str(BANK / 'dry'))
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8')
    try:
        import transformers   # noqa: F401
        extra = []
    except ImportError:
        extra = [str(ROOT / 'scripts' / 'pc' / 'stand_in_hf')]
    env['PYTHONPATH'] = os.pathsep.join(extra + [str(ROOT)])
    rows = [json.loads(ln) for ln in Path(args.bank).read_text(encoding='utf-8').splitlines() if ln.strip()]
    summary, fails = {}, []
    for kind, arms in ARMS.items():
        n_rows = sum(1 for r in rows if r['fork_kind'] == kind)
        for arm in arms:
            name = f'{kind}_{arm}'
            done = out / name / 'report.json'
            if done.exists():   # resumable: a finished arm is not run again
                summary[name] = json.loads(done.read_text(encoding='utf-8'))
                continue
            port = free_port()
            log = open(out / f'{name}.fake.log', 'w', encoding='utf-8')
            cmd = [sys.executable, str(ROOT / 'scripts' / 'pc' / 'fake_llama_server.py'), '--tok', args.tok, '--port', str(port),
                   '--channel', f'127.0.0.1:{free_port()}', '--slots', '5']
            for p in ids_files():
                cmd += ['--ids', str(p)]
            srv = subprocess.Popen(cmd, cwd=str(ROOT), env=env, stdout=log, stderr=subprocess.STDOUT)
            try:
                for _ in range(1200):   # loading every stored answer takes a while on this PC
                    try:
                        urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=2).read()
                        break
                    except OSError:
                        time.sleep(0.5)
                rc = subprocess.run([sys.executable, str(ROOT / 'tools' / 'igc' / 'fork_probe.py'), '--model', args.tok, '--server',
                                     f'http://127.0.0.1:{port}', '--forks', args.bank, '--out', str(out / name), '--arm', arm,
                                     '--kind', kind, '--samples', '1', '--seed', '1', '--live', '4'],
                                    cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=3600)
                (out / f'{name}.log').write_text(rc.stdout + rc.stderr, encoding='utf-8')
                if rc.returncode != 0:
                    fails.append(f'{name}: exit {rc.returncode}: {rc.stderr[-800:]}')
                    continue
            finally:
                srv.terminate()
                srv.wait(timeout=30)
                log.close()
            rep = json.loads(done.read_text(encoding='utf-8'))
            recs = json.loads((out / name / 'records.json').read_text(encoding='utf-8'))
            want = ACT_EVENT.get((kind, arm))
            acted = sum(1 for r in recs if want and any(e.get('kind') == want for e in r['events']))
            if len(recs) != n_rows:
                fails.append(f'{name}: {len(recs)} records for {n_rows} prefixes')
            if want and acted != n_rows:
                fails.append(f'{name}: the act `{want}` on {acted} of {n_rows}')
            if not want and any(e.get('kind') in ACT_EVENT.values() for r in recs for e in r['events']):
                fails.append(f'{name}: an act in the arm without it')
            rep['acted'] = acted
            from collections import Counter
            rep['classes'] = dict(Counter(r.get('answer_class') or 'model_own' for r in recs))
            summary[name] = rep
            done.write_text(json.dumps(rep), encoding='utf-8')
    print(json.dumps(dict(summary=summary, fails=fails), indent=1))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
