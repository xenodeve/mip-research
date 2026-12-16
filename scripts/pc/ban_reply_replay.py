"""ban_reply_replay.py (PB-46 (i)): one stored answer's kept reply walked token by token through a tree's own ban (code_check.slot_of and
CodeBanRead.ban, the walk's resume and memo live as in a run), timed per step against the reply's length, with the slot's kind,
length and trailing whitespace run (path (a): a slot 'on' a value proved false over a long whitespace run). CPU only, no engine.

The ban is built as the fork runner builds it (this repository's py4d_fork on the tree's tools: arm_args, make_arm, build_fork, then
the tree's Rollout._code_ban_build on the fork prefix, i.e. the thinking through `</think>`); the reply text at each step is the bytes
of the reply's tokens so far read as UTF-8 (the ByteLevel decode, the same text as tok.decode for the 4B; special tokens as their
text), so the replay costs no O(reply) decode of its own. A `</think>` in the stored reply starts the reply again after it and builds
the ban again on the thinking through it (tir4b's answer_start and _code_ban_build key), as the live answer did. What it does not replay: the rewinds and returns of the live answer (the
stored ids keep only the final text), the decode and answer_start of the frozen tir4b, the stream push, the shim. Counts, times and
fixed codes only: never a value, a slot text or a reply.
argv: --tree DIR --tok DIR --bank BANK.jsonl --ids IDS.jsonl --key ID#SAMPLE [--arm py4fal] [--window 1000] --out JSON"""
import argparse
import importlib.util
import json
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def byte_decoder():
    bs = list(range(ord('!'), ord('~') + 1)) + list(range(ord('\xa1'), ord('\xac') + 1)) + list(range(ord('\xae'), ord('\xff') + 1))
    cs, n = bs[:], 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return {chr(c): b for b, c in zip(bs, cs)}


SPIKE_MS = 100.0   # the step time the LANTA watcher calls slow (scripts/lanta/ban_trace_watch.py SLOW_MS), so a spike here is one a slow run would show


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--tree', required=True)
    p.add_argument('--tok', required=True)
    p.add_argument('--bank', required=True)
    p.add_argument('--ids', required=True)
    p.add_argument('--key', required=True)
    p.add_argument('--arm', default='py4fal')
    p.add_argument('--window', type=int, default=1000)
    p.add_argument('--check-every', type=int, default=5000, help='compare the text with tok.decode every N steps (exactness)')
    p.add_argument('--out', required=True)
    a = p.parse_args(argv)
    spec = importlib.util.spec_from_file_location('py4d_fork_main', str(ROOT / 'scripts' / 'pc' / 'py4d_fork.py'))
    F = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(F)
    where = F.use_tree(a.tree)
    from transformers import AutoTokenizer, GenerationConfig
    from tools.igc import code_check as CC, tir4b as T
    tok = AutoTokenizer.from_pretrained(a.tok)
    ids = T.Ids(tok, T.eos_ids(a.tok, tok, GenerationConfig))
    rows = [json.loads(ln) for ln in Path(a.bank).read_text(encoding='utf-8').splitlines() if ln.strip()]
    x = next(y for y in map(json.loads, Path(a.ids).read_text(encoding='utf-8').splitlines()) if f"{y['id']}#{y['sample']}" == a.key)
    rid, n = x['id'], int(x['sample'])
    args, _, _ = F.arm_args(Path(a.tree), a.arm, a.tok, 'http://x', Path('unused'), 0, 4, 2)
    arm = F.make_arm(args)
    arm.code_box = {r['id']: r['box'] for r in rows}
    row = next(r for r in rows if r['id'] == rid and int(r['sample']) == n // 2)
    r = F.build_fork(row, n, T.seed_of(1, rid, n), arm, ids, tok, F.fork_rollout_class())
    P = len(row['prefix_ids'])
    if x['out_ids'][:P] != r.out:
        raise SystemExit('the stored prefix is not the bank row\'s')
    cb = r._code_ban_build(r.out[:P], (P, 0))
    reply = x['out_ids'][P:]
    dec = byte_decoder()
    special = set(tok.all_special_ids) | set(getattr(tok, 'added_tokens_decoder', {}) or {})
    pieces = tok.convert_ids_to_tokens(reply)
    buf = bytearray()
    W = Counter()
    win, per = [], {}
    stat = Counter(answer=1, reply_tokens=len(reply), prefix=P, false_values=len(getattr(cb, 'false_v', ()) or ()) if cb else 0)
    began = time.perf_counter()
    spikes, since = [], 0   # every step whose ban took SPIKE_MS or more, with its slot and how many steps since the ban was built
    start = 0   # the reply's start in `reply`: after the last `</think>` written so far, as tir4b's answer_start() reads it
    for k, (t, pc) in enumerate(zip(reply, pieces), 1):
        if t == ids.think_close:   # a `</think>` in the reply (PB-37's shape): the reply starts again after it, the ban built again
            start, buf = k, bytearray()   # on the thinking through it, keyed as tir4b keys it (answer_start, code_returns)
            stat['think_close in reply'] += 1
            cb = r._code_ban_build(r.out[:P] + reply[:k], (P + k, 0))
            since = 0
        elif t in special:
            buf += tok.decode([t]).encode('utf-8')
        else:
            buf += bytes(dec[c] for c in pc)
        text = buf.decode('utf-8', errors='replace')
        if a.check_every and k % a.check_every == 0:
            stat['decode checks'] += 1
            stat['decode checks differ'] += text != tok.decode(reply[start:k])
        t0 = time.perf_counter()
        slot = CC.slot_of(text)
        t1 = time.perf_counter()
        got = cb.ban(text) if cb is not None else (set(), [], 'no value proved false')
        t2 = time.perf_counter()
        why = F._why_code(got[2])
        stat['steps'] += 1
        stat['why ' + why] += 1
        sl = len(slot[1]) if slot else 0
        ws = (len(slot[1]) - len(slot[1].rstrip())) if slot else 0
        win.append(((t1 - t0) * 1e3, (t2 - t1) * 1e3, sl, ws, slot[0] if slot else None, why))
        stat['longest reply'] = max(stat['longest reply'], k - start)
        since += 1
        if (t2 - t1) * 1e3 >= SPIKE_MS:
            spikes.append(dict(k=k, reply_at=k - start, ms=round((t2 - t1) * 1e3, 1), kind=slot[0] if slot else None, slot_len=sl, ws=ws,
                               why=why, ids=len(got[0]), steps_since_build=since,
                               first_ban_since_build=why == 'ban' and not any(z['why'] == 'ban' and z['k'] > k - since for z in spikes)))
        if len(win) == a.window or k == len(reply):
            bans = sorted(w[1] for w in win)
            per[k] = dict(n=len(win), slot_of_ms_median=round(statistics.median(w[0] for w in win), 3),
                          ban_ms_median=round(statistics.median(bans), 3), ban_ms_p95=round(bans[int(len(bans) * .95)], 3),
                          ban_ms_max=round(bans[-1], 2), ban_s_sum=round(sum(bans) / 1e3, 2),
                          slot_len_median=statistics.median(w[2] for w in win), slot_len_max=max(w[2] for w in win),
                          ws_max=max(w[3] for w in win), kinds=dict(Counter(w[4] for w in win)), whys=dict(Counter(w[5] for w in win)))
            win = []
            if k // a.window % 20 == 0:
                print(f'[{round(time.perf_counter() - began)} s] reply {k}/{len(reply)} {per[k]["ban_ms_median"]} ms', file=sys.stderr, flush=True)
    res = dict(tree=str(Path(a.tree).resolve()), tir4b=str(where), arm=a.arm, key=a.key, stat=dict(stat),
               wall_s=round(time.perf_counter() - began, 1), window=a.window, by_reply_tokens=per,
               spike_ms=SPIKE_MS, spikes=spikes)
    Path(a.out).write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps(dict(stat=res['stat'], wall_s=res['wall_s'])))


if __name__ == '__main__':
    main()
