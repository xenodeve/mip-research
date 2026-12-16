"""ban_trace_gate.py (PB-46 (i)): the fork runner's ban trace (py4d_fork.BanTrace, MIP_BAN_TRACE=1) changes no ban, act or record. CPU
only, no engine.

This repository's py4d_fork (the runner, with the trace) on a frozen tree's tools (`--tree`, put first on the path by py4d_fork.use_tree,
as `py4d_fork.py run --tree` does). For each answer of each arm folder (records.json + ids.jsonl of a fork run, its bank file): two
ForkRollouts built as the runner builds them (build_fork), one with the trace off, one with it on (its wrappers installed on the tree's
code_check and on its own tokenizer object), stepped through the kept text after the fork prefix as the channel steps them (requests of
1,024 tokens, channel_code_ban_step at every token, as ban_text_gate.py). Compared at every step: (armed, banned ids), the pending ban,
the harness counter (ban_read_unknown) and the events; at the end, ban_step_ms's length. Checked on the trace: one line per ask, its
armed lines equal to ban_step_ms; PB-46 (p): every walked line carries key hashes, as many as its `von`. `DIFFERENT` must be 0. Prints counts and timings only: never a value or a reply.
argv: --tree DIR --tok DIR --bank BANK.jsonl... --arms DIR... [--out JSON]"""
import argparse
import importlib.util
import itertools
import json
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REQUEST = 1024   # drive_http's n_predict on the channel path (tir4b CHUNK)


class _Tok:
    """The tokenizer behind a thin proxy: the trace's decode wrapper goes on this object only, never on the off rollout's."""
    def __init__(self, tok):
        self._t = tok

    def __getattr__(self, name):
        return getattr(self._t, name)

    def __len__(self):
        return len(self._t)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--tree', required=True)
    p.add_argument('--tok', required=True)
    p.add_argument('--bank', nargs='+', required=True)
    p.add_argument('--arms', nargs='+', required=True)
    p.add_argument('--out')
    a = p.parse_args(argv)
    spec = importlib.util.spec_from_file_location('py4d_fork_main', str(ROOT / 'scripts' / 'pc' / 'py4d_fork.py'))
    F = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(F)
    where = F.use_tree(a.tree)
    from transformers import AutoTokenizer, GenerationConfig
    from tools.igc import code_check as CC, tir4b as T
    tok = AutoTokenizer.from_pretrained(a.tok)
    tok_on = _Tok(tok)
    ids = T.Ids(tok, T.eos_ids(a.tok, tok, GenerationConfig))
    rows = [json.loads(ln) for b in a.bank for ln in Path(b).read_text(encoding='utf-8').splitlines() if ln.strip()]
    F.install_ban_trace(CC, tok_on)
    tmp = Path(tempfile.mkdtemp())
    stat, t_off, t_on = Counter(), [], []
    seq = itertools.count()

    def build(arm_name, rid, n, t, trace):
        args, _, _ = F.arm_args(Path(a.tree), arm_name, a.tok, 'http://x', Path('unused'), 0, 4, 2)
        arm = F.make_arm(args)
        arm.code_box = {r['id']: r['box'] for r in rows}
        cls = F.fork_rollout_class(cadence=F.is_reference(arm_name))
        row = next(r for r in rows if r['id'] == rid and int(r['sample']) == n // 2)
        r = F.build_fork(row, n, T.seed_of(1, rid, n), arm, ids, t, cls)
        r._channel_post_think_ban = True
        tr = None
        if trace:
            tr = F.BanTrace(tmp / f'{next(seq)}-{arm_name}-{rid}-{n}.jsonl')   # a new file per folder, arm and answer
            r._ban_trace = tr
        return r, tr, len(row['prefix_ids'])

    def state(r, got):
        pend = getattr(r, '_channel_ban_pending', None) or getattr(r, '_channel_withheld', None)
        return (got[0], sorted(got[1]), json.dumps(pend, sort_keys=True, default=sorted) if pend else None,
                json.dumps(r.ban_read_unknown, sort_keys=True), len(r.events), len(r.shadow_bans))

    for d in map(Path, a.arms):
        arm_name = json.loads((d / 'arm.json').read_text(encoding='utf-8'))['arm']
        for x in map(json.loads, (d / 'ids.jsonl').read_text(encoding='utf-8').splitlines()):
            off, _, P = build(arm_name, x['id'], int(x['sample']), tok, False)
            on, tr, _ = build(arm_name, x['id'], int(x['sample']), tok_on, True)
            out = x['out_ids']
            if out[:P] != off.out:
                stat['prefix differs (skipped)'] += 1
                continue
            stat['answers'] += 1
            asks = 0
            for k in range(P + 1, len(out) + 1):
                b = P + ((k - 1 - P) // REQUEST) * REQUEST
                req = out[b:k]
                res = []
                for r, ts in ((off, t_off), (on, t_on)):
                    r.out = out[:b]
                    t0 = time.perf_counter()
                    g = r.channel_code_ban_step(req, req, base=b)
                    ts.append((time.perf_counter() - t0) * 1e3)
                    res.append(state(r, g))
                    if k < len(out):   # the token the stored answer wrote after this ask
                        r.channel_code_ban_taken(out[k])
                    r._channel_ban_pending = None
                asks += 1
                stat['steps compared'] += 1
                stat['steps armed'] += bool(res[0][0])
                stat['steps with a ban'] += bool(res[0][1])
                if res[0] != res[1]:
                    stat['DIFFERENT'] += 1
                    if stat['DIFFERENT'] <= 5:
                        print('DIFFERENT', d.parent.name, d.name, 'at reply token', k - P, file=sys.stderr, flush=True)
            tr.close()
            L = [json.loads(ln) for ln in tr.path.read_text(encoding='utf-8').splitlines()] if tr.path.exists() else []
            if (off.ban_step_ms is None) != (on.ban_step_ms is None) or len(off.ban_step_ms or ()) != len(on.ban_step_ms or ()):
                stat['DIFFERENT ban_step_ms length'] += 1
            if json.dumps(off.events, sort_keys=True, default=str) != json.dumps(on.events, sort_keys=True, default=str):
                stat['DIFFERENT events'] += 1
            if len(L) != asks:
                stat['trace lines != asks'] += 1
            if sum(y['armed'] for y in L) != len(on.ban_step_ms or ()):
                stat['trace armed != ban_step_ms'] += 1
            stat['trace lines'] += len(L)
            stat['trace lines armed'] += sum(y['armed'] for y in L)
            stat['trace lines with a slot'] += sum(y['sk'] is not None for y in L)
            # PB-46 (p): the key hashes, one per value walked; a walked line with none, or a count that disagrees, fails the gate
            stat['trace lines with key hashes'] += sum(bool(y.get('kh')) for y in L)
            stat['key hashes'] += sum(len(y.get('kh') or ()) for y in L)
            stat['most key hashes in one line'] = max([stat['most key hashes in one line']] + [len(y.get('kh') or ()) for y in L])
            stat['trace walked lines without key hashes'] += sum(y['walked'] is True and not y.get('kh') for y in L)
            stat['trace key count != von'] += sum((y.get('von') or 0) != len(y.get('kh') or ()) for y in L)
        print(d.parent.name, d.name, dict(stat), flush=True)

    def summ(t):
        s = sorted(t)
        return dict(n=len(s), median=round(s[len(s) // 2], 3), p95=round(s[int(len(s) * .95)], 2), max=round(s[-1], 1)) if s else None
    bad = sum(v for k, v in stat.items() if k.startswith('DIFFERENT') or k.startswith('trace lines !=') or k.startswith('trace armed !=')
              or k.startswith('trace walked lines without') or k.startswith('trace key count !='))
    res = dict(tree=str(Path(a.tree).resolve()), tir4b=str(where), arms=[str(x) for x in a.arms], stat=dict(stat), off_ms=summ(t_off),
               on_ms=summ(t_on), verdict='PASS' if not bad and stat['answers'] else 'FAIL')
    print(json.dumps(res), flush=True)
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1), encoding='utf-8')
    return 0 if res['verdict'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
