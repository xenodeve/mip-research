"""ban_path_profile.py: the WHOLE per-token service path of a ban arm after `</think>`, replayed on CPU with a long reply, timed by
component (PB-46 (i): one LANTA answer slowed to 154-231 ms a token after `</think>`; the ban step and the stream push alone gave ~12 ms).

What runs (the tree's own code, `--tree`, imported first on the path as py4d_fork's use_tree does): py4d_fork's arm (arm_args with the
arm's smoke_l4 flags, make_arm, latch_seeded, the ForkRollout class, build_fork on the bank row), tir4b.open_channel (the real
ChannelService over loopback, post_think_ban on), tir4b.stream_service (every reader the flags turn on), tir4b.drive_http (the real
driver: request, take, the answer-phase loop checks, the acts), and as the engine the fake server's in-process Channel / Shim / Replay
(scripts/pc/fake_llama_server.py of the tree): after `</think>` the shim asks the service before every sample and waits for the plan,
as common/mip-channel.cpp does. No engine, no GPU, no HTTP.

The reply: `--filler` answers' thinking (the tokens before their first `</think>`, special tokens dropped, distinct ids, in file order;
a bank file's rows give their prefix_ids, one per id#sample)
up to `--reply` tokens, then the stored answer's own kept reply (ids.jsonl `--ids`, the tokens after the bank prefix), then the end of
turn. Synthetic: what it measures is the cost per token at a reply length, not what the model would write.

Timed (ms, per token or per call, each tagged with the reply length at the time): the shim's wait for each post-`</think>` plan (the
token time the server sees); on the answer's worker: the stream push (Stream.push, every detector's feed apart), the ban step
(ForkRollout.channel_code_ban_step whole, and tir4b's part of it), channel_code_ban_taken; inside them: tok.decode (by length decoded),
Rollout.answer_start, CodeBanRead.ban, code_check.slot_of, code_check.reach; on the reader: _advance, _stream_enqueue_tok; on the driver:
Rollout.take per request. Prints and writes counts and timings only: never a value, a reply or a question.

argv: --tree --model --bank --ids --key ID#SAMPLE --filler IDS.jsonl ... --reply N --out JSON [--companions N]"""
import argparse
import json
import os
import statistics
import sys
import threading
import time
from collections import defaultdict
from pathlib import Path

os.environ.setdefault('MIP_EXPR_DEVICE', 'fraction')   # LANTA's backend (PB-46 (a)); never cuda here (no GPU)

STATE = threading.local()
NOW = {'reply': 0}          # the long answer's reply length (tokens after the turn's `</think>`), updated by its shim
REC = defaultdict(list)     # (context, component) -> [(reply_len, ms, extra)]
LOCK = threading.Lock()
LONG = {'mip': None}


def ctx():
    return getattr(STATE, 'ctx', None) or threading.current_thread().name.split('-')[0]


def rec(comp, ms, extra=None):
    with LOCK:
        REC[(ctx(), comp)].append((NOW['reply'], ms, extra))


def timed(comp, fn, set_ctx=None, extra=None, only=None):
    def w(*a, **kw):
        if only is not None and not only(a):
            return fn(*a, **kw)
        old = getattr(STATE, 'ctx', None)
        if set_ctx:
            STATE.ctx = set_ctx
        t0 = time.perf_counter()
        try:
            return fn(*a, **kw)
        finally:
            ms = (time.perf_counter() - t0) * 1e3
            rec(comp, ms, extra(a, kw) if extra else None)
            if set_ctx:
                STATE.ctx = old
    w.__wrapped__ = fn
    return w


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--tree', required=True)
    p.add_argument('--model', required=True)
    p.add_argument('--bank', required=True)
    p.add_argument('--ids', required=True)
    p.add_argument('--key', required=True, help='ID#SAMPLE of the stored answer (its bank row is the fork of sample // 2)')
    p.add_argument('--arm', default='py4fal')
    p.add_argument('--filler', nargs='+', required=True)
    p.add_argument('--reply', type=int, default=41000)
    p.add_argument('--companions', type=int, default=0, help='other bank answers in flight beside it (their own stored replies)')
    p.add_argument('--out', required=True)
    a = p.parse_args(argv)

    tree = Path(a.tree).resolve()
    sys.path.insert(0, str(tree))
    import importlib.util
    spec = importlib.util.spec_from_file_location('py4d_fork_tree', str(tree / 'scripts' / 'pc' / 'py4d_fork.py'))
    F = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(F)
    F.use_tree(tree)
    spec = importlib.util.spec_from_file_location('fls_tree', str(tree / 'scripts' / 'pc' / 'fake_llama_server.py'))
    FLS = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(FLS)
    from transformers import AutoTokenizer, GenerationConfig
    from tools.igc import code_check as CC, mip_channel as MC, stream_detect as SD, tir4b as T

    tok = AutoTokenizer.from_pretrained(a.model)
    ids = T.Ids(tok, T.eos_ids(a.model, tok, GenerationConfig))
    rows = [json.loads(ln) for ln in Path(a.bank).read_text(encoding='utf-8').splitlines() if ln.strip()]
    args, flags, differ = F.arm_args(tree, a.arm, a.model, 'http://fake', Path(a.out).parent / 'unused', 0, 4, 2)
    arm = F.make_arm(args)
    arm.code_box = {r['id']: r['box'] for r in rows}
    F.latch_seeded()
    cls = F.fork_rollout_class(cadence=F.is_reference(a.arm))
    im_end = tok.convert_tokens_to_ids('<|im_end|>')
    special = {ids.think_close, im_end, tok.convert_tokens_to_ids('<think>'), tok.convert_tokens_to_ids('<|im_start|>'),
               tok.convert_tokens_to_ids('<|endoftext|>')}

    stored = {f"{x['id']}#{x['sample']}": x for x in map(json.loads, Path(a.ids).read_text(encoding='utf-8').splitlines())}

    def rollout_for(key):
        rid, n = key.split('#')
        n = int(n)
        row = next(r for r in rows if r['id'] == rid and int(r['sample']) == n // 2)
        r = F.build_fork(row, n, T.seed_of(1, rid, n), arm, ids, tok, cls)
        return r, row

    long_r, long_row = rollout_for(a.key)
    P = len(long_row['prefix_ids'])
    own = list(stored[a.key]['out_ids'][P:])
    filler, seen = [], set()
    for path in a.filler:
        for x in map(json.loads, Path(path).read_text(encoding='utf-8').splitlines()):
            # an ids.jsonl answer (its out_ids) by distinct id; a bank row (its prefix_ids, the thinking through `</think>`) by id#sample,
            # so a bank file, present on every machine the bank is, gives the same filler there
            k = x['id'] if 'out_ids' in x else f"{x['id']}#{x['sample']}"
            if k in seen or len(filler) >= a.reply:
                continue
            seen.add(k)
            o = x['out_ids'] if 'out_ids' in x else x['prefix_ids']
            end = o.index(ids.think_close) if ids.think_close in o else len(o)
            filler += [t for t in o[:end] if t not in special]
    filler = filler[:a.reply]
    reply = filler + own
    if reply[-1] != im_end:
        reply.append(im_end)
    traj = [dict(id=long_r.row['id'], sample=long_r.sample, prompt=tok.decode(long_r.prompt), out=reply)]
    rollouts = [long_r]
    for key in sorted(stored)[:0] if not a.companions else [k for k in sorted(stored) if k != a.key][:a.companions]:
        r, row = rollout_for(key)
        rp = len(row['prefix_ids'])
        traj.append(dict(id=r.row['id'], sample=r.sample, prompt=tok.decode(r.prompt), out=list(stored[key]['out_ids'][rp:])))
        rollouts.append(r)

    # ---- instrumentation (wrappers only: the code under them is the tree's) --------------------------------------------------------
    is_long = lambda a_: getattr(a_[0], 'row', None) is long_r.row and getattr(a_[0], 'sample', None) == long_r.sample
    cls.channel_code_ban_step = timed('ban step (ForkRollout, whole)', cls.channel_code_ban_step, set_ctx='worker', only=is_long)
    T.Rollout.channel_code_ban_step = timed('ban step (tir4b part)', T.Rollout.channel_code_ban_step, only=is_long)
    T.Rollout.channel_code_ban_taken = timed('ban taken', T.Rollout.channel_code_ban_taken, set_ctx='worker', only=is_long)
    T.Rollout.answer_start = timed('answer_start', T.Rollout.answer_start, only=is_long)
    T.Rollout.answer_anchor = timed('answer_anchor', T.Rollout.answer_anchor, only=is_long)
    T.Rollout.take = timed('take (driver, per request)', T.Rollout.take, set_ctx='driver', only=is_long,
                           extra=lambda a_, kw: len(a_[1]))
    T.Rollout.looping_now = timed('looping_now', T.Rollout.looping_now, only=is_long)
    CC.CodeBanRead.ban = timed('CodeBanRead.ban', CC.CodeBanRead.ban)
    CC.slot_of = timed('code_check.slot_of', CC.slot_of)
    CC.reach = timed('code_check.reach', CC.reach)
    long_mips = set()

    def is_long_slot(a_):
        s = a_[1]
        return isinstance(s, dict) and s.get('rollout') is long_r

    MC.ChannelService._stream_tok = timed('stream push (_stream_tok)', MC.ChannelService._stream_tok, set_ctx='worker',
                                          only=lambda a_: a_[1] is long_r)
    MC.ChannelService._advance = timed('reader _advance', MC.ChannelService._advance, set_ctx='reader', only=is_long_slot)
    MC.ChannelService._stream_enqueue_tok = timed('reader _stream_enqueue_tok', MC.ChannelService._stream_enqueue_tok,
                                                  set_ctx='reader', only=is_long_slot)
    orig_decode = tok.decode

    def decode(x, *aa, **kw):
        t0 = time.perf_counter()
        try:
            return orig_decode(x, *aa, **kw)
        finally:
            if getattr(STATE, 'ctx', None) in ('worker', 'driver'):
                n = len(x) if hasattr(x, '__len__') else 1
                rec('tok.decode', (time.perf_counter() - t0) * 1e3, n)
    tok.decode = decode
    long_r.tok = tok

    orig_init = SD.Stream.__init__

    def stream_init(self, lines, think_close, detectors, decode=None, anchored=False):
        orig_init(self, lines, think_close, detectors, decode=decode, anchored=anchored)
        if getattr(STATE, 'making_long', False):
            for d in self.detectors:
                d.feed = timed('detector ' + (d.name or type(d).__name__), d.feed)
    SD.Stream.__init__ = stream_init

    service, extra = T.open_channel(args, tok, ids, key=lambda r: f"{r.row['id']}#{r.sample}")
    T.stream_service(args, service, ids, tok)
    factory = service.stream_factory

    def make(r):
        STATE.making_long = r is long_r
        try:
            return factory(r)
        finally:
            STATE.making_long = False
    service.stream_factory = make

    ch = FLS.Channel(f'127.0.0.1:{service.port}', wait_ms=5000)
    replay = FLS.Replay(tok, traj, ch, slots=len(rollouts), probs=0)
    long_key = f"{long_r.row['id']}#{long_r.sample}"
    base_prompt = len(long_r.prompt) + P

    orig_shim_init, orig_apply = FLS.Shim.__init__, FLS.Shim.apply

    def shim_init(self, ch_, mip_id, slot, prompt, probs, *aa, **kw):
        self._long = mip_id.rsplit('#', 1)[0] == long_key
        self._before = len(prompt) - base_prompt
        orig_shim_init(self, ch_, mip_id, slot, prompt, probs, *aa, **kw)

    def apply(self, want):
        if not self._long:
            return orig_apply(self, want)
        NOW['reply'] = self._before + self.n_tok
        post = self.think_closed and self.pending >= 0
        t0 = time.perf_counter()
        try:
            return orig_apply(self, want)
        finally:
            if post:
                with LOCK:
                    REC[('shim', 'plan wait (post-</think> ask to plan)')].append((NOW['reply'], (time.perf_counter() - t0) * 1e3, None))
    FLS.Shim.__init__, FLS.Shim.apply = shim_init, apply

    began = time.perf_counter()
    stop = threading.Event()

    def progress():   # every 30 s: the reply length reached and the last 200 plan waits (median, max), to stderr
        while not stop.wait(30):
            with LOCK:
                w = [ms for (_, ms, _) in REC.get(('shim', 'plan wait (post-</think> ask to plan)'), [])[-200:]]
            print(f'[{round(time.perf_counter() - began)} s] reply {NOW["reply"]}, plan waits n={len(w)}'
                  + (f' median {statistics.median(w):.1f} max {max(w):.0f} ms' if w else ''), file=sys.stderr, flush=True)
    threading.Thread(target=progress, daemon=True).start()
    try:
        T.drive_http(replay.generate, tok, ids, rollouts, lambda: None, live_most=len(rollouts), extra=extra)
    finally:
        stats = service.stats()
        service.stop()
    stop.set()
    wall = time.perf_counter() - began

    # ---- the summary: per reply-length window, by component ------------------------------------------------------------------------
    points = [p for p in (2000, 5000, 10000, 15000, 20000, 25000, 30000, 35000, 40000) if p <= len(reply)]
    width = 1000
    out = dict(tree=str(tree), arm=a.arm, flags=' '.join(flags), key=a.key, prefix=P, prompt=len(long_r.prompt), filler=len(filler),
               own_reply=len(own), reply_fed=len(reply), companions=len(rollouts) - 1, wall_s=round(wall, 1),
               finish=long_r.finish, out_reply=len(long_r.out) - P,
               events={k: sum(1 for e in long_r.events if e.get('kind') == k) for k in {e.get('kind') for e in long_r.events}},
               channel={k: v for k, v in stats.items() if isinstance(v, (int, float))}, width=width, points=points, by_point={})
    for pt in points:
        row = {}
        for (c, comp), xs in sorted(REC.items()):
            sel = [ms for (L, ms, _) in xs if pt - width < L <= pt]
            if not sel:
                continue
            row[f'{c} | {comp}'] = dict(n=len(sel), median=round(statistics.median(sel), 3), mean=round(sum(sel) / len(sel), 3),
                                        p95=round(sorted(sel)[int(len(sel) * .95)], 3), max=round(max(sel), 2))
        out['by_point'][pt] = row
    dec = REC.get(('worker', 'tok.decode'), [])
    out['decode_lengths_at_points'] = {pt: sorted({e for (L, _, e) in dec if pt - width < L <= pt and e and e > 1000})[-6:] for pt in points}
    Path(a.out).write_text(json.dumps(out, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in out.items() if k != 'by_point'}))
    for pt in points:
        r = out['by_point'][pt]
        print(f'--- reply {pt - width}..{pt}')
        for k, v in sorted(r.items(), key=lambda kv: -kv[1]['mean'] * kv[1]['n']):
            print(f'  {k:60s} n={v["n"]:6d} median={v["median"]:9.3f} mean={v["mean"]:9.3f} p95={v["p95"]:9.3f} max={v["max"]:9.2f}')


if __name__ == '__main__':
    main()
