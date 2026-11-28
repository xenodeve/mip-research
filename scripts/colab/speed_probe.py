"""speed_probe.py: Colab session 3's stage `sp`: the total tok/s of the session's own server at 8, 16 and 32 slots, then the slot rule
(scripts/colab/slot_plan.py) picks the concurrent stage's slot count and writes it to OUT/slots.json (AGENTS.md "The accelerator is
chosen by calculation": a slot count with no measurement on this card gets a short speed probe as a stage of the session it serves).

  python3 speed_probe.py --arms-file /content/arms.json --rows /content/pilot.jsonl /content/bed2.jsonl --out /content/sp_out
                         [--srv BIN] [--gguf FILE] [--candidates 8 16 32] [--window-s 75] [--warm-s 10] [--dry-run]

For each candidate np, in order: llama-server is started with the concurrent stage's own flags (`-ngl 999 -c CTX -np NP -kvu -fa on
--no-cache-idle-slots -ctk q8_0 -ctv q8_0 -cram 0 --prio 2`), with -c the KV pool slot_plan computes for that np (rule 4; so a server
that does not start is a pool that does not fit, recorded as such, not a failure of the stage) and no MIP_CHANNEL (the engine alone:
the MIP service's host work, 0.20-0.25 ms a token measured on the PC, is not in the number); np streams are kept open at once, each a
`/completion` on a row's question in the chat format (T 0.6, top-p 0.95, top-k 20, a seed per stream), restarted when it ends; the
tokens that arrive in `window-s` seconds after `warm-s` are counted (one streamed chunk is one token). The server is stopped, the
result written (OUT/probe-<np>.json), the rule applied again on what is measured so far and OUT/slots.json rewritten, so a cut stage
leaves a choice made on what it measured; before the first result slots.json holds the fallback (fallback_np, unmeasured).

What the number is NOT: the answers here run from an empty context for about a minute (a few hundred tokens each), where a real answer
runs at 5,000-20,000 tokens of context; attention at long context is slower, more so with more slots, so the probe is optimistic and
its bias grows with np. `n_predict` bounds a probe stream only (a probe is not an answer: AGENTS.md's full context rule is for answers).
The exit status is 0 whatever the servers did (a slot count that does not start is a finding); 2 only when the arms file is unreadable.
"""
import argparse
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import slot_plan  # noqa: E402

N_PREDICT = 4096   # a probe stream's bound: longer than a window at the slowest per-slot speed (about 2 tok/s x 75 s), so streams rarely end
FLAGS = ['-ngl', '999', '-kvu', '-fa', 'on', '--no-cache-idle-slots', '-ctk', 'q8_0', '-ctv', 'q8_0', '-cram', '0', '--prio', '2']


def chat(question):
    return f'<|im_start|>user\n{question}<|im_end|>\n<|im_start|>assistant\n<think>\n'


def questions(paths):
    out = []
    for p in paths:
        for line in Path(p).read_text(encoding='utf-8').splitlines():
            if line.strip():
                out.append(json.loads(line)['question'])
    return out


def server_cmd(srv, gguf, np_, ctx, port):
    return [srv, '-m', gguf, '-c', str(ctx), '-np', str(np_)] + FLAGS + ['--host', '127.0.0.1', '--port', str(port), '--no-webui']


def wait_health(port, proc, timeout):
    end = time.time() + timeout
    while time.time() < end:
        if proc.poll() is not None:
            return False
        try:
            if b'ok' in urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=2).read():
                return True
        except OSError:
            pass
        time.sleep(2)
    return False


def stream_tokens(port, prompt, seed, stop, arrivals, lock):
    """One stream, restarted until `stop`: every chunk's arrival time into `arrivals`."""
    body = dict(prompt=prompt, n_predict=N_PREDICT, temperature=0.6, top_p=0.95, top_k=20, seed=seed, stream=True,
                cache_prompt=False)
    while not stop.is_set():
        req = urllib.request.Request(f'http://127.0.0.1:{port}/completion', data=json.dumps(body).encode('utf-8'),
                                     headers={'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                for raw in r:
                    if stop.is_set():
                        return
                    line = raw.decode('utf-8', 'replace').strip()
                    if not line.startswith('data:'):
                        continue
                    try:
                        m = json.loads(line[5:])
                    except ValueError:
                        continue
                    if m.get('stop'):
                        break
                    with lock:
                        arrivals.append(time.time())
        except OSError:
            if stop.wait(1):
                return
        body['seed'] += 1000


def measure(port, np_, prompts, warm_s, window_s):
    stop, lock, arrivals = threading.Event(), threading.Lock(), []
    threads = [threading.Thread(target=stream_tokens, args=(port, prompts[k % len(prompts)], 1 + k, stop, arrivals, lock),
                                daemon=True) for k in range(np_)]
    t0 = time.time()
    for t in threads:
        t.start()
    time.sleep(warm_s + window_s)
    stop.set()
    a, b = t0 + warm_s, t0 + warm_s + window_s
    with lock:
        n = sum(1 for x in arrivals if a <= x < b)
    return n / window_s, n


def gpu_memory():
    try:
        return subprocess.run(['nvidia-smi', '--query-gpu=memory.used,memory.total', '--format=csv,noheader'], capture_output=True,
                              text=True, timeout=20).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def write_slots(out, spec, measured, notes):
    choice = slot_plan.choose(spec, measured)
    plan = slot_plan.plan_for(spec, choice['np']) or slot_plan.plan_for(spec, len(spec['arms']) + 1)
    data = dict(measured={str(k): v for k, v in measured.items()}, choice=choice, plan=plan, notes=notes, rule=slot_plan.__doc__,
                time=int(time.time()))
    tmp = out / 'slots.json.tmp'
    tmp.write_text(json.dumps(data, indent=1), encoding='utf-8')
    os.replace(tmp, out / 'slots.json')
    return data


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--arms-file', required=True)
    ap.add_argument('--rows', nargs='+', required=True)
    ap.add_argument('--out', default='/content/sp_out')
    ap.add_argument('--srv', default=os.environ.get('SRV', '/content/mip-work/bin-mip/llama-server'))
    ap.add_argument('--gguf', default=os.environ.get('GGUF', '/content/mip-work/qwen35-4b-nvfp4-axion.gguf'))
    ap.add_argument('--port', type=int, default=8093)
    ap.add_argument('--candidates', type=int, nargs='*', default=None)
    ap.add_argument('--window-s', type=float, default=75)
    ap.add_argument('--warm-s', type=float, default=10)
    ap.add_argument('--start-timeout-s', type=float, default=180)
    ap.add_argument('--dry-run', action='store_true', help='print each candidate\'s server line and the fallback; start nothing')
    a = ap.parse_args(argv)
    try:
        spec = slot_plan.load(a.arms_file)
    except (OSError, ValueError) as e:
        print(f'speed_probe: cannot read {a.arms_file}: {e}', file=sys.stderr)
        return 2
    cands = a.candidates or spec['candidates']
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    measured, notes = {}, {}
    data = write_slots(out, spec, measured, notes)   # before any result: the fallback
    print(f'speed_probe: before any result: {data["choice"]["how"]}; plan {data["plan"]}', flush=True)
    prompts = [chat(q) for q in questions(a.rows)] if not a.dry_run else ['(dry run)']
    env = dict(os.environ)
    env.pop('MIP_CHANNEL', None)   # the engine alone
    env['LD_LIBRARY_PATH'] = f'{Path(a.srv).parent}:{env.get("LD_LIBRARY_PATH", "")}'
    for np_ in cands:
        p = slot_plan.plan_for(spec, np_)
        ctx = p['ctx'] if p else spec['ctx_min']
        cmd = server_cmd(a.srv, a.gguf, np_, ctx, a.port)
        print(f'speed_probe: np {np_}: {" ".join(cmd)}' + ('' if p else f' (cannot hold {len(spec["arms"])} arms: measured only)'),
              flush=True)
        if a.dry_run:
            continue
        log = open(out / f'llama-np{np_}.log', 'w', encoding='utf-8')
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env)
        try:
            if not wait_health(a.port, proc, a.start_timeout_s):
                measured[np_] = None
                notes[str(np_)] = f'the server did not start with -c {ctx} -np {np_} (the KV pool does not fit, or the start timed out)'
            else:
                mem = gpu_memory()
                tok_s, n = measure(a.port, np_, prompts, a.warm_s, a.window_s)
                measured[np_] = round(tok_s, 2)
                notes[str(np_)] = f'{n} tokens in {a.window_s:g} s after {a.warm_s:g} s; -c {ctx}; GPU memory {mem}'
        finally:
            proc.terminate()
            try:
                proc.wait(30)
            except subprocess.TimeoutExpired:
                proc.kill()
            log.close()
        (out / f'probe-{np_}.json').write_text(json.dumps(dict(np=np_, ctx=ctx, tok_s=measured[np_], note=notes[str(np_)])),
                                               encoding='utf-8')
        data = write_slots(out, spec, measured, notes)
        print(f'speed_probe: np {np_}: {measured[np_]} tok/s ({notes[str(np_)]}); choice now np {data["choice"]["np"]}: '
              f'{data["choice"]["how"]}', flush=True)
    print(f'speed_probe: done; {json.dumps(data["choice"])}; plan {json.dumps(data["plan"])}', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
