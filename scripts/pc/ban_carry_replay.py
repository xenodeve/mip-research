"""ban_carry_replay.py (PB-46 (o), (p)): one in-flight answer (py4d_fork's inflight-ids.jsonl, written on SIGTERM) replayed step by step
through this tree's own post-`</think>` ban path, twice, interleaved: with the answer's code_check.BanCache carried across the ban's
rebuilds (Rollout.code_ban_carry True, as tir4b runs) and without it (False, the frozen tree's walk). CPU only, no engine.

Built as ban_text_gate.py --carry builds its pair (py4d_fork.arm_args / make_arm / build_fork on this tree, `_channel_post_think_ban`
on), stepped as the channel steps it: requests of 1,024 tokens after the fork prefix, channel_code_ban_step(req, req, base) at every
token. Compared at every step: (armed, banned ids, targets), the pending ban and the harness counter; `DIFFERENT` must be 0. A
`</think>` the reply wrote rebuilds the ban (tir4b's key), so a reply that wrote it 50 times replays 51 bans.

Measured per pass and per ban (rebuild index rb, its values proved false nf):
  - ban_ms: time inside CodeBanRead.ban; walked steps (its `_walked`, as py4d_fork's trace reads it) and their ban_ms;
  - walks: value walks actually made (CodeBanRead._cands calls: one per value 'on' the slot and not served);
  - lookups / hits of the BanCache (carried pass only), hits split by the rebuild of the key's first put (earlier rebuild, the
    trace's prediction, or the same one), and puts / cap clears;
  - von: values walked at a step (lookups in the carried pass, walks in the other), its maximum per ban.
What it does not replay: the live answer's rewinds and returns (the stored ids keep only the final text and the last request's tail),
its events after the cut (only the bank row's step backs are seeded), the stream push and the engine. So its asks are not the live
answer's (22,058 asks in the trace against one per reply token here), and its counts are set beside the trace's, not equal to them.
Prints counts, times and fixed codes only: never a value, an id, a slot text or a reply. Writes the JSON every --progress seconds
and on SIGTERM (complete false), so a job cut by its wall leaves what it measured.
argv: --tok DIR --bank BANK.jsonl --ids INFLIGHT.jsonl --key ID#SAMPLE [--arm py4fal] [--bans N] [--builds-only] [--progress S] --out JSON"""
import argparse
import json
import os
import signal
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
REQUEST = 1024   # drive_http's n_predict on the channel path (tir4b CHUNK), as ban_text_gate.py
PASSES = ('carry', 'no_carry')


def per_ban():
    return dict(nf=None, steps=0, walked_steps=0, ban_ms=0.0, ban_ms_walked=0.0, walks=0, lookups=0, hits=0, hits_earlier=0,
                hits_same=0, hits_nonempty=0, puts=0, cap_clears=0, von_max=0)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--tok', required=True)
    p.add_argument('--bank', required=True)
    p.add_argument('--ids', required=True, help='inflight-ids.jsonl (or ids.jsonl): id, sample, out_ids with the fork prefix')
    p.add_argument('--key', required=True)
    p.add_argument('--arm', default='py4fal')
    p.add_argument('--bans', type=int, default=0, help='replay only the steps of the first N bans (stop before the reply\'s N-th </think>)')
    p.add_argument('--builds-only', action='store_true', help='build the ban at each </think> of the reply, no step: nf per ban')
    p.add_argument('--progress', type=float, default=60.0)
    p.add_argument('--out', required=True)
    a = p.parse_args(argv)
    os.environ.setdefault('MIP_EXPR_DEVICE', 'fraction')
    from scripts.pc import py4d_fork as F
    where = F.use_tree(ROOT)
    from transformers import AutoTokenizer, GenerationConfig
    from tools.igc import code_check as CC, tir4b as T
    tok = AutoTokenizer.from_pretrained(a.tok)
    ids = T.Ids(tok, T.eos_ids(a.tok, tok, GenerationConfig))
    rows = [json.loads(ln) for ln in Path(a.bank).read_text(encoding='utf-8').splitlines() if ln.strip()]
    x = next(y for y in map(json.loads, Path(a.ids).read_text(encoding='utf-8').splitlines())
             if f"{y['id']}#{y['sample']}" == a.key)
    rid, n = x['id'], int(x['sample'])
    args, flags, _ = F.arm_args(ROOT, a.arm, a.tok, 'http://x', Path('unused'), 0, 4, 2)
    row = next(r for r in rows if r['id'] == rid and int(r['sample']) == n // 2)
    P = len(row['prefix_ids'])
    out = list(x['out_ids'])
    if out[:P] != list(row['prefix_ids']):
        raise SystemExit('the stored prefix is not the bank row\'s')
    closes = [k for k in range(P, len(out)) if out[k] == ids.think_close]   # the reply's `</think>`s (absolute positions)
    end = len(out) if not a.bans or a.bans > len(closes) else closes[a.bans - 1]
    res = dict(tree=str(ROOT), tir4b=str(where), arm=a.arm, flags=' '.join(flags), key=a.key, prefix=P, reply_tokens=len(out) - P,
               reply_think_close=len(closes), replayed_to=end - P, bans_asked=a.bans or None, complete=False)

    def make(carry):
        arm = F.make_arm(args)
        arm.code_box = {r['id']: r['box'] for r in rows}
        r = F.build_fork(row, n, T.seed_of(1, rid, n), arm, ids, tok, F.fork_rollout_class(cadence=F.is_reference(a.arm)))
        r._channel_post_think_ban = True
        r.code_ban_carry = carry
        return r

    def builds():   # nf per ban: the ban built on the thinking through each `</think>` (tir4b's key), no step
        r = make(False)
        nfs = []
        for k in [P] + [c + 1 for c in closes if c < end]:
            cb = r._code_ban_build(out[:k], (k, getattr(r, 'code_returns', 0)))
            nfs.append(len(getattr(cb, 'false_v', ()) or ()) if cb is not None else 0)
        return nfs

    nf_builds = builds()
    if a.builds_only:
        nfs = nf_builds
        res.update(builds_only=True, bans=len(nfs), nf_per_ban=nfs, nf_max=max(nfs) if nfs else 0, complete=True)
        Path(a.out).write_text(json.dumps(res, indent=1), encoding='utf-8')
        print(json.dumps(dict(bans=len(nfs), nf_max=res['nf_max'])))
        return 0

    # ---- instrumentation: one accumulator per pass, the current one set around each pass's step ----
    cur = [None]
    acc = {s: dict(rb=-1, bans=defaultdict(per_ban), step=Counter(), first_rb={}) for s in PASSES}
    orig_ban, orig_cands = CC.CodeBanRead.ban, CC.CodeBanRead._cands
    orig_get, orig_put = CC.BanCache.get, CC.BanCache.put

    def ban(self, text):
        A = cur[0]
        if A is None:
            return orig_ban(self, text)
        self.__dict__['_walked'] = None
        t0 = time.perf_counter()
        got = orig_ban(self, text)
        A['step']['ban_ms'] += (time.perf_counter() - t0) * 1e3
        A['step']['walked'] |= self.__dict__.get('_walked') is True
        return got

    def cands(self, *aa, **kw):
        if cur[0] is not None:
            cur[0]['step']['walks'] += 1
        return orig_cands(self, *aa, **kw)

    def get(cache, key):
        got = orig_get(cache, key)
        A = cur[0]
        if A is not None:
            A['step']['lookups'] += 1
            if got is not None:
                A['step']['hits'] += 1
                A['step']['hits_nonempty'] += bool(got)
                first = A['first_rb'].get(key)
                A['step']['hits_earlier' if first is not None and first < A['rb'] else 'hits_same'] += 1
        return got

    def put(cache, key, ids_, chars):
        A = cur[0]
        if A is not None:
            if cache.chars + chars > cache.cap:
                A['step']['cap_clears'] += 1
                A['first_rb'].clear()
            A['step']['puts'] += 1
            A['first_rb'].setdefault(key, A['rb'])
        return orig_put(cache, key, ids_, chars)

    CC.CodeBanRead.ban, CC.CodeBanRead._cands, CC.BanCache.get, CC.BanCache.put = ban, cands, get, put

    rolls = {s: make(s == 'carry') for s in PASSES}
    for s, r in rolls.items():   # a ban built with a new key: the next rebuild index, its nf
        def build(thinking_ids, key, _r=r, _orig=r._code_ban_build, _s=s):
            before = getattr(_r, '_code_ban_key', None)
            cb = _orig(thinking_ids, key)
            if before != key:
                A = acc[_s]
                A['rb'] += 1
                A['bans'][A['rb']]['nf'] = len(getattr(cb, 'false_v', ()) or ()) if cb is not None else 0
            return cb
        r._code_ban_build = build

    def state(r, got):
        pend = getattr(r, '_channel_ban_pending', None) or getattr(r, '_channel_withheld', None)
        return (bool(got[0]), set(got[1]), json.dumps(pend, sort_keys=True, default=sorted) if pend else None,
                json.dumps(r.ban_read_unknown[-1:] if r.ban_read_unknown else None, sort_keys=True))

    stat = Counter()
    diffs = []
    stop = [False]
    signal.signal(signal.SIGTERM, lambda *_: stop.__setitem__(0, True))

    def summary():
        def tot(s):
            b = acc[s]['bans']
            keys = ('steps', 'walked_steps', 'ban_ms', 'ban_ms_walked', 'walks', 'lookups', 'hits', 'hits_earlier', 'hits_same', 'hits_nonempty', 'puts', 'cap_clears')
            t = {k: sum(v[k] for v in b.values()) for k in keys}
            t['ban_ms'], t['ban_ms_walked'] = round(t['ban_ms'], 1), round(t['ban_ms_walked'], 1)
            t['bans'] = len(b)
            t['nf_max'] = max((v['nf'] or 0) for v in b.values()) if b else 0
            t['von_max'] = max((v['von_max'] for v in b.values()), default=0)
            t['walked_ms_per_ban'] = round(t['ban_ms_walked'] / len(b), 1) if b else None
            return t
        per = {s: [dict(rb=k, **{kk: (round(vv, 2) if isinstance(vv, float) else vv) for kk, vv in v.items()},
                        walked_ms_per_step=round(v['ban_ms_walked'] / v['walked_steps'], 2) if v['walked_steps'] else None)
                   for k, v in sorted(acc[s]['bans'].items())] for s in PASSES}
        T_ = {s: tot(s) for s in PASSES}
        c, nc = T_['carry'], T_['no_carry']
        res.update(stat=dict(stat), DIFFERENT=stat['DIFFERENT'], differences=diffs, totals=T_, per_ban=per,
                   nf_equal_per_ban=[v['nf'] for _, v in sorted(acc['carry']['bans'].items())] == [v['nf'] for _, v in sorted(acc['no_carry']['bans'].items())],
                   nf_per_ban_builds=nf_builds,
                   nf_equal_builds=[v['nf'] for _, v in sorted(acc['carry']['bans'].items())] == nf_builds,
                   no_carry_has_cache=rolls['no_carry'].__dict__.get('_code_ban_cache') is not None,
                   carry_has_cache=rolls['carry'].__dict__.get('_code_ban_cache') is not None,
                   hit_share=round(c['hits'] / c['lookups'], 4) if c['lookups'] else None,
                   hit_share_earlier=round(c['hits_earlier'] / c['lookups'], 4) if c['lookups'] else None,
                   walked_ms_saved=round(nc['ban_ms_walked'] - c['ban_ms_walked'], 1),
                   walked_saved_share=round(1 - c['ban_ms_walked'] / nc['ban_ms_walked'], 4) if nc['ban_ms_walked'] else None,
                   walks_saved=nc['walks'] - c['walks'],
                   trace_prediction=dict(lookups=131261, hits_earlier=125695, share=0.958, walked_s=1363.2, saved_s=1307.6,
                                         source='results/lanta/rehearsal-2026-12-16/ban-cache-hits-tr3-r04.json'),
                   wall_s=round(time.perf_counter() - began, 1))
        Path(a.out).write_text(json.dumps(res, indent=1), encoding='utf-8')

    # the vocabulary's trie is built once per pieces list on the first walk (token_trie._index): built here, untimed, so it is
    # charged to neither pass (the first PC prefix run charged ~0.5 s of it to whichever pass walked first)
    from tools.igc.token_trie import _index, vocab_pieces
    _index(vocab_pieces(tok))
    began = last = time.perf_counter()
    for k in range(P + 1, end + 1):
        if stop[0]:
            break
        b = P + ((k - 1 - P) // REQUEST) * REQUEST
        req = out[b:k]
        got = {}
        for s in (PASSES if k % 2 else PASSES[::-1]):   # alternate which pass goes first
            r, A = rolls[s], acc[s]
            A['step'] = Counter()
            r.out = out[:b]
            cur[0] = A
            try:
                g = r.channel_code_ban_step(req, req, base=b)
            finally:
                cur[0] = None
            got[s] = state(r, g)
            r._channel_ban_pending = None
            st, B = A['step'], A['bans'][max(A['rb'], 0)]
            B['steps'] += 1
            B['ban_ms'] += st['ban_ms']
            if st['walked']:
                B['walked_steps'] += 1
                B['ban_ms_walked'] += st['ban_ms']
            for f in ('walks', 'lookups', 'hits', 'hits_earlier', 'hits_same', 'hits_nonempty', 'puts', 'cap_clears'):
                B[f] += st[f]
            B['von_max'] = max(B['von_max'], st['lookups'] if s == 'carry' else st['walks'])
        stat['steps compared'] += 1
        sc, sn = got['carry'], got['no_carry']
        stat['steps armed'] += sn[0]
        stat['steps with a ban'] += bool(sn[1])
        if sc != sn:
            stat['DIFFERENT'] += 1
            kinds = [nm for nm, u, v in zip(('armed', 'ids', 'pending', 'counter'), sc, sn) if u != v]
            if len(diffs) < 20:
                diffs.append(dict(step=k - P, rb=acc['carry']['rb'], rb_no_carry=acc['no_carry']['rb'],
                                  nf=acc['carry']['bans'][acc['carry']['rb']]['nf'], kinds=kinds, ids_symdiff=len(sc[1] ^ sn[1])))
            print('DIFFERENT at reply step', k - P, 'rb', acc['carry']['rb'], kinds, file=sys.stderr, flush=True)
        if time.perf_counter() - last >= a.progress:
            last = time.perf_counter()
            summary()
            print(f'[{round(last - began)} s] step {k - P}/{end - P} rb {acc["carry"]["rb"]} DIFFERENT {stat["DIFFERENT"]}', file=sys.stderr, flush=True)
    # the harness counter at the end, as ban_text_gate compares it
    stat['counter entries equal'] = int((rolls['carry'].ban_read_unknown or []) == (rolls['no_carry'].ban_read_unknown or []))
    if not stat['counter entries equal']:
        stat['DIFFERENT counter'] += 1
    res['complete'] = not stop[0]
    summary()
    t = res['totals']
    print(json.dumps(dict(complete=res['complete'], steps=stat['steps compared'], steps_with_a_ban=stat['steps with a ban'],
                          DIFFERENT=stat['DIFFERENT'], bans=t['carry']['bans'], nf_equal_builds=res['nf_equal_builds'],
                          hits_nonempty=t['carry']['hits_nonempty'],
                          nf_max=t['carry']['nf_max'], hit_share=res['hit_share'], hit_share_earlier=res['hit_share_earlier'],
                          walked_ms_carry=t['carry']['ban_ms_walked'], walked_ms_no_carry=t['no_carry']['ban_ms_walked'],
                          walks_carry=t['carry']['walks'], walks_no_carry=t['no_carry']['walks'], wall_s=res['wall_s'])), flush=True)
    if stop[0]:
        return 143
    return 1 if stat['DIFFERENT'] or stat['DIFFERENT counter'] or not res['nf_equal_per_ban'] or not res['nf_equal_builds'] else 0


if __name__ == '__main__':
    sys.exit(main())
