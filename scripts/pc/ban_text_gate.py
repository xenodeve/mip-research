"""ban_text_gate.py (PB-46 (i)): the post-`</think>` ban step with its whole-reply work made incremental (tir4b.ReplyText, the C
answer_start, py4d_fork's counter cache) against the old code at every step of stored ban-arm replies. CPU only, no engine.

For each answer of each arm folder (records.json + ids.jsonl of a fork run, its bank file): two ForkRollouts of this tree, built as the
runner builds them (py4d_fork.build_fork); the reference one decodes the whole reply with tok.decode and finds the answer's start by the
old Python loop (its methods replaced on the instance); the new one runs the code as it is. Both are stepped through the kept text
after the fork prefix as the channel steps them: requests of 1,024 tokens (n_predict of drive_http), and inside a request
channel_code_ban_step(req, req, base) at every token, as the service asks before each sample. Compared at every step: (armed, banned
ids), the pending ban (`_channel_ban_pending`) and the harness counter (`ban_read_unknown`); `DIFFERENT` must be 0. `--synthetic N`
adds one long reply (the bank files' thinking, N tokens, then the first answer's kept reply), the reference asked every `--every`
steps (the new path at every step, so its cache runs as live). Prints counts and timings only: never a value or a reply.
`--carry` (PB-46 (i), job 6810794): the reference is this tree with the ban's BanCache not carried across rebuilds
(Rollout.code_ban_carry False) and its decoders as they are, so the gate isolates the carry; `--rounds N` adds, per arm folder, one
reply made of the kept replies of that folder's answers of one question, one after another with `</think>` between them, N in all
(each `</think>` rebuilds the ban with the values stated before it, and the replies' slot texts recur, the shape of the slow answer).
argv: --tok DIR --bank BANK.jsonl --arms DIR... [--synthetic N --filler BANK.jsonl... --every K] [--carry] [--rounds N] [--out JSON]"""
import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
REQUEST = 1024   # drive_http's n_predict on the channel path (tir4b CHUNK)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--tok', required=True)
    p.add_argument('--bank', nargs='+', required=True, help='the bank files the arms forked from (rows by id and sample)')
    p.add_argument('--arms', nargs='+', required=True)
    p.add_argument('--synthetic', type=int, default=0)
    p.add_argument('--filler', nargs='*', default=())
    p.add_argument('--every', type=int, default=25)
    p.add_argument('--carry', action='store_true')
    p.add_argument('--rounds', type=int, default=0)
    p.add_argument('--out')
    a = p.parse_args(argv)
    from transformers import AutoTokenizer, GenerationConfig
    from scripts.pc import py4d_fork as F
    from tools.igc import tir4b as T
    tok = AutoTokenizer.from_pretrained(a.tok)
    ids = T.Ids(tok, T.eos_ids(a.tok, tok, GenerationConfig))
    rows = [json.loads(ln) for b in a.bank for ln in Path(b).read_text(encoding='utf-8').splitlines() if ln.strip()]
    stat, t_ref, t_new = Counter(), [], []
    if a.carry:   # how often the carried cache served a value's ids (lookups by the new rollout only: the reference carries none)
        from tools.igc import code_check as CC
        orig_get = CC.BanCache.get

        def counted_get(cache, key):
            got = orig_get(cache, key)
            stat['cache lookups'] += 1
            stat['cache hits'] += got is not None
            return got
        CC.BanCache.get = counted_get

    def ref_start(r):
        def answer_start():
            close = r.ids.think_close
            for j in range(len(r.out) - 1, -1, -1):
                if r.out[j] == close:
                    return j + 1
            return 0
        return answer_start

    def pair(arm_name, rid, n):
        args, _, _ = F.arm_args(F_TREE, arm_name, a.tok, 'http://x', Path('unused'), 0, 4, 2)
        arm = F.make_arm(args)
        arm.code_box = {r['id']: r['box'] for r in rows}
        cls = F.fork_rollout_class(cadence=F.is_reference(arm_name))
        row = next(r for r in rows if r['id'] == rid and int(r['sample']) == n // 2)
        out = []
        for _ in range(2):
            r = F.build_fork(row, n, T.seed_of(1, rid, n), arm, ids, tok, cls)
            r._channel_post_think_ban = True
            out.append(r)
        ref = out[1]
        if a.carry:
            ref.code_ban_carry = False
        else:
            ref.reply_text = tok.decode
            ref._counter_text = tok.decode
            ref.answer_start = ref_start(ref)
        return out[0], ref, len(row['prefix_ids'])

    def state(r, got):
        pend = getattr(r, '_channel_ban_pending', None) or getattr(r, '_channel_withheld', None)
        return (got[0], sorted(got[1]), json.dumps(pend, sort_keys=True, default=sorted) if pend else None,
                json.dumps(r.ban_read_unknown[-1:] if r.ban_read_unknown else None, sort_keys=True))

    def walk(new, ref, out, P, every=1, label=''):
        for k in range(P + 1, len(out) + 1):
            b = P + ((k - 1 - P) // REQUEST) * REQUEST
            req = out[b:k]
            ask_ref = (k - P) % every == 0 or k == len(out)
            new.out = out[:b]
            t0 = time.perf_counter()
            g_new = new.channel_code_ban_step(req, req, base=b)
            t_new.append((time.perf_counter() - t0) * 1e3)
            cb_new = getattr(new, '_code_ban', None)
            if cb_new is not None and id(cb_new) != getattr(new, '_gate_last_cb', None):
                new._gate_last_cb = id(cb_new)
                stat['bans built (new)'] += 1
                stat['most values proved false in one ban'] = max(stat['most values proved false in one ban'], len(getattr(cb_new, 'false_v', ())))
            s_new = state(new, g_new)
            new._channel_ban_pending = None
            if not ask_ref:
                continue
            ref.out = out[:b]
            t0 = time.perf_counter()
            g_ref = ref.channel_code_ban_step(req, req, base=b)
            t_ref.append((time.perf_counter() - t0) * 1e3)
            s_ref = state(ref, g_ref)
            ref._channel_ban_pending = None
            stat['steps compared'] += 1
            stat['steps armed'] += bool(g_ref[0])
            stat['steps with a ban'] += bool(g_ref[1])
            if s_new != s_ref:
                stat['DIFFERENT'] += 1
                if stat['DIFFERENT'] <= 5:
                    print('DIFFERENT', label, 'at reply token', k - P, file=sys.stderr, flush=True)
        stat['counter entries equal'] += (new.ban_read_unknown or []) == (ref.ban_read_unknown or [])
        if (new.ban_read_unknown or []) != (ref.ban_read_unknown or []):
            stat['DIFFERENT counter'] += 1

    for d in map(Path, a.arms):
        recs = {(r['id'], r['sample']): r for r in json.loads((d / 'records.json').read_text(encoding='utf-8'))}
        arm_name = json.loads((d / 'arm.json').read_text(encoding='utf-8'))['arm']
        for x in map(json.loads, (d / 'ids.jsonl').read_text(encoding='utf-8').splitlines()):
            new, ref, P = pair(arm_name, x['id'], int(x['sample']))
            if x['out_ids'][:P] != new.out:
                stat['prefix differs (skipped)'] += 1
                continue
            stat['answers'] += 1
            walk(new, ref, x['out_ids'], P, label=f'{d.parent.name}/{d.name}')
        print(d.parent.name, d.name, dict(stat), flush=True)
        if a.rounds:
            xs = [json.loads(ln) for ln in (d / 'ids.jsonl').read_text(encoding='utf-8').splitlines()]
            by = Counter(x['id'] for x in xs)
            qid = max(sorted(by), key=lambda q: by[q])
            group = [x for x in xs if x['id'] == qid]
            new, ref, P = pair(arm_name, qid, int(group[0]['sample']))
            if group[0]['out_ids'][:P] != new.out:
                stat['rounds prefix differs (skipped)'] += 1
                continue
            out = list(group[0]['out_ids'][:P])
            for i in range(a.rounds):
                g = group[i % len(group)]
                q = len(next(r for r in rows if r['id'] == g['id'] and int(r['sample']) == int(g['sample']) // 2)['prefix_ids'])
                out += [t for t in g['out_ids'][q:] if t not in (tok.convert_tokens_to_ids('<|im_end|>'),)] + [ids.think_close]
            before, b0 = stat['steps compared'], t_new.__len__()
            walk(new, ref, out, P, label=f'rounds {d.parent.name}/{d.name}')
            stat['rounds steps compared'] += stat['steps compared'] - before
            stat['rounds answers'] += 1
            rebuilt = getattr(new, '_code_ban_cache', None)
            stat['rounds cache entries at end'] += len(rebuilt.d) if rebuilt is not None else 0
            print('rounds', d.parent.name, d.name, 'steps', stat['steps compared'] - before, flush=True)

    if a.synthetic:
        d = Path(a.arms[0])
        x = json.loads((d / 'ids.jsonl').read_text(encoding='utf-8').splitlines()[0])
        arm_name = json.loads((d / 'arm.json').read_text(encoding='utf-8'))['arm']
        special = {ids.think_close, tok.convert_tokens_to_ids('<|im_end|>'), tok.convert_tokens_to_ids('<think>'),
                   tok.convert_tokens_to_ids('<|im_start|>')}
        filler = []
        for f in a.filler:
            for r in map(json.loads, Path(f).read_text(encoding='utf-8').splitlines()):
                filler += [t for t in r['prefix_ids'] if t not in special]
        filler = filler[:a.synthetic]
        new, ref, P = pair(arm_name, x['id'], int(x['sample']))
        out = x['out_ids'][:P] + filler + x['out_ids'][P:]
        before = stat['steps compared']
        walk(new, ref, out, P, every=a.every, label='synthetic')
        stat['synthetic steps compared'] = stat['steps compared'] - before
        stat['synthetic reply tokens'] = len(out) - P

    def summ(t):
        s = sorted(t)
        return dict(n=len(s), median=round(s[len(s) // 2], 3), p95=round(s[int(len(s) * .95)], 2), max=round(s[-1], 1)) if s else None
    res = dict(stat=dict(stat), ref_ms=summ(t_ref), new_ms=summ(t_new))
    print(json.dumps(res), flush=True)
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1), encoding='utf-8')
    return 1 if stat['DIFFERENT'] or stat['DIFFERENT counter'] else 0


F_TREE = ROOT
if __name__ == '__main__':
    sys.exit(main())
