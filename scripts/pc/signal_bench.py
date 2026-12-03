"""signal_bench.py: the shim's engine signals (2026-11-25) checked outside llama-server, with the built shim harness
(third_party/llama.cpp/shim-harness.cpp). CPU only; no model.

  python scripts/pc/signal_bench.py parity --old OLD_EXE --new NEW_EXE
  python scripts/pc/signal_bench.py bench --exe NEW_EXE [--vocab 248320] [--steps 300]

parity: the harness built from the patch before the signals (OLD) and after (NEW), with MIP_CHANNEL_SIGNALS unset, run through the same
scenarios against the real ChannelService behind a recording TCP proxy: every byte the shim sent, every byte the service sent and the
harness's stdout (the tokens and the logits the shim left) must be identical. The timestamps differ nowhere on the wire.
bench: the harness's bench mode (random logits over a Qwen3.5-sized vocabulary, 248,320 ids; --peaked: every 1000th id 25 higher)
with the signals off, tokprob (k 4 and
k 8), cand, and tokprob + cand; per step: the mean microseconds of the shim's apply + accept on this PC's CPU (the socket write
included; the greedy pick outside), and the bytes the shim sent per token (proxy count over the run, minus the open and the asks).
"""
import argparse
import json
import os
import socket
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.igc.mip_channel import ChannelService  # noqa: E402
from tools.igc.mip_planner import Plan  # noqa: E402
from tools.igc.token_trie import ValueDag  # noqa: E402
from tools.test_mip_shim_harness import EQUALS, PIECES, THINK_CLOSE, FakeRollout, OnePlan, Tok  # noqa: E402


class Proxy:
    """Listens on a port, forwards to the service, records both directions' bytes."""

    def __init__(self, target_port):
        self.target = target_port
        self.up, self.down = bytearray(), bytearray()
        self.srv = socket.socket()
        self.srv.bind(('127.0.0.1', 0))
        self.srv.listen(1)
        self.port = self.srv.getsockname()[1]
        threading.Thread(target=self._run, daemon=True).start()

    def _pump(self, a, b, buf):
        try:
            while True:
                d = a.recv(65536)
                if not d:
                    break
                buf.extend(d)
                b.sendall(d)
        except OSError:
            pass
        for s in (a, b):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def _run(self):
        try:
            c, _ = self.srv.accept()
        except OSError:
            return
        s = socket.create_connection(('127.0.0.1', self.target))
        t1 = threading.Thread(target=self._pump, args=(c, s, self.up), daemon=True)
        t2 = threading.Thread(target=self._pump, args=(s, c, self.down), daemon=True)
        t1.start()
        t2.start()
        t1.join()
        t2.join()

    def close(self):
        self.srv.close()


def value(**kw):
    return Plan(' 12', ValueDag.build(' 12', PIECES), 'test value', [], '3*4', '12', **kw)


SCENARIOS = {
    'value, probs 8': (lambda: value(), {}),
    'value, probs 0': (lambda: value(), dict(MIP_CHANNEL_PROBS='0')),
    'bias one step': (lambda: Plan('', None, 'test bias', [], 'x', 'y', bias=({50: -100.0, 40: 4.0},)), {}),
    'dag_bias': (lambda: value(dag_bias=3.0), {}),
    'back refused': (lambda: value(back=2), {}),
    'no plan': (lambda: None, {}),
    'value, top-3 chain, draft call': (lambda: value(), dict(HARNESS_TOPK='3', HARNESS_DRAFT_AT='4')),
}


def run(exe, args, env_extra, plan=None, triggers=(EQUALS,)):
    svc = ChannelService(list(triggers), THINK_CLOSE, PIECES, Tok())
    port = svc.start()
    proxy = Proxy(port)
    r = FakeRollout()
    svc.register(args[-1], r, OnePlan(plan))
    env = {k: v for k, v in os.environ.items() if not k.startswith(('MIP_CHANNEL', 'HARNESS_'))}
    env.update(MIP_CHANNEL=f'127.0.0.1:{proxy.port}', MIP_CHANNEL_MS='2000')
    env.update(env_extra)
    try:
        out = subprocess.run([exe] + args, env=env, capture_output=True, text=True, timeout=600)
    finally:
        proxy.close()
        svc.stop()
    return out, bytes(proxy.up), bytes(proxy.down), svc.stats()


def parity(old, new):
    bad = 0
    for name, (mk, env) in SCENARIOS.items():
        a = run(old, ['8', 'p1'], env, mk())
        b = run(new, ['8', 'p1'], env, mk())
        same = (a[0].returncode, a[0].stdout, a[1], a[2]) == (b[0].returncode, b[0].stdout, b[1], b[2])
        bad += not same
        print(f'{"SAME" if same else "DIFFERENT"}  {name}: stdout {len(a[0].stdout)} B, shim->service {len(a[1])} B, '
              f'service->shim {len(a[2])} B, exit {a[0].returncode}/{b[0].returncode}')
        if not same:
            print('  old up:', a[1][:400])
            print('  new up:', b[1][:400])
    print(f'{len(SCENARIOS) - bad} of {len(SCENARIOS)} scenarios identical')
    return 1 if bad else 0


def bench(exe, vocab, steps, peaked=False):
    rows = []
    extra = dict(HARNESS_BENCH_PEAKED='1') if peaked else {}
    print('logits: ' + ('uniform in [-10, 10] with every 1000th id 25 higher (peaked)' if peaked else
                        'uniform in [-10, 10] (every id within 20 of the max: the worst case of the 24-nat cut)'))
    for name, env in (('off', {}), ('tokprob k 4', dict(MIP_CHANNEL_SIGNALS='tokprob')),
                      ('tokprob k 8', dict(MIP_CHANNEL_SIGNALS='tokprob', MIP_CHANNEL_TOKPROB_K='8')),
                      ('cand', dict(MIP_CHANNEL_SIGNALS='cand')),
                      ('tokprob k 4 + cand', dict(MIP_CHANNEL_SIGNALS='tokprob,cand'))):
        out, up, _, st = run(exe, ['bench', str(vocab), str(steps), 'b1'], dict(env, **extra), None, triggers=())
        if out.returncode != 0:
            print(name, 'failed', out.stderr[-500:])
            return 1
        res = json.loads(out.stdout.strip().splitlines()[-1])
        lines = up.decode('utf-8').splitlines()
        toks = [ln for ln in lines if ln.startswith('{"t":"tok"')]
        per_tok = sum(len(ln) + 1 for ln in toks) / max(1, len(toks))
        rows.append((name, res['us_per_step'], per_tok, len(toks)))
        print(f'{name:20} {res["us_per_step"]:9.1f} us/step   {per_tok:6.1f} B per tok line   ({len(toks)} tokens, '
              f'{vocab} ids, {steps} steps)', flush=True)
    base = rows[0]
    for name, us, b, _ in rows[1:]:
        print(f'{name:20} +{us - base[1]:8.1f} us/step   +{b - base[2]:6.1f} B/token against off')
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('parity')
    p.add_argument('--old', required=True)
    p.add_argument('--new', required=True)
    b = sub.add_parser('bench')
    b.add_argument('--exe', required=True)
    b.add_argument('--vocab', type=int, default=248320)
    b.add_argument('--steps', type=int, default=300)
    b.add_argument('--peaked', action='store_true', help='a few ids far above the rest, as the logits of a model usually are')
    args = ap.parse_args()
    if args.cmd == 'parity':
        return parity(args.old, args.new)
    return bench(args.exe, args.vocab, args.steps, args.peaked)


if __name__ == '__main__':
    sys.exit(main())
