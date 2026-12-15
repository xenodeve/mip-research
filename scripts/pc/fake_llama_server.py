"""fake_llama_server.py: a fake llama-server with the MIP channel shim's side of the protocol, replaying stored answers token by token
(the PC preflight, scripts/pc/preflight.py; 2026-11-25).

  python scripts/pc/fake_llama_server.py --tok DIR --ids results/token-channel/miss1/a/ids.jsonl [--ids ...] [--only ID#SAMPLE ...]
         --port 8093 --channel 127.0.0.1:8095 [--wait-ms 1000] [--probs 8] [--slots 4]

HTTP: GET /health; POST /completion with llama-server's fields as tir4b sends them (prompt ids, n_predict, stop words, mip_id,
return_tokens); the reply carries `tokens` (the stop token among them), `content`, `stop_type` (word, eos, limit), `stopping_word`.

The shim (third_party/llama.cpp/mip-channel.patch, mirrored here in Python): with a mip_id it connects to the MIP service, sends
`open` (probs, caps bias + dag_bias) and `ask` seq 0, a `tok` for every token, an `ask` after every trigger token in the thinking,
and before the sample an ask waits for, a `dist`; it waits for the plan up to --wait-ms (the shim's MIP_CHANNEL_MS, 50 by default;
the preflight waits longer so a slow PC does not change which plans arrive) and applies it: a DAG (hard, soft at `soft` nodes, or a
boost with dag_bias), `after_ban` after the value's end. A plan's `bias` is accepted and ignored.

Limits (read before trusting a result made with it):
- the text is replayed, not the model's: each answer follows a stored answer (matched by prompt text and sample, else the first of
  the row's group, else the first stored), a cursor per answer; a steered token that differs from the stored one is taken and the
  stored token is offered again at the next step; a cut moves the cursor back by the tokens cut. So the text after software acts is
  the stored text, not what the model would write, and an answer's events are those of this replay, not a live run's;
- `dist` is synthetic: the stored next token (or its id + 1, alternating by seq) first with p 0.6, then ids above it; `needed` and
  `dist_rank` mean nothing;
- the shim's C++ (real logits, the sampler chain, threads in llama-server) is not exercised: tools/test_mip_shim_harness.py does
  the shim's own code; only a live run does the server;
- without a mip_id (tir4b with no --channel), an answer is keyed by the stored prompt its request starts with (or its first 2048
  tokens' text when none matches), so the samples of one row share one cursor: replay one sample per row that way.

The engine's signals (2026-11-25, `--signals tokprob,cand,draft,router`, none by default; tools/igc/channel_signals.py): every value
is SYNTHETIC and the `open` says so (`synthetic: true`, recorded in signals.jsonl): tokprob gives the stored token p 0.9 and ids above it
the rest, with the entropy of that list; cand reports the plan's allowed tokens all kept, n = 40; draft reports the next 3 stored tokens
every 32 tokens with 2 accepted; router (only with `--moe LAYERS,EXPERTS,K`, as a real shim offers it only on a mixture of experts)
gives expert ids made from the token id. They exercise the wire, the records and the counts, never a finding.
Two opt-in switches for a test that needs a finding (2026-12-02, --search-steer; off: the wire is the one above): `--tokprob-low IDS`
sends tokprob with the top 64 (`tpk` 64) and gives the listed token ids p 0.05, the top 64 holding half the mass and h 3.5 (past
every frozen threshold of SE1), every other token p 0.9 with the top 64 holding 0.9999; `--did` reports each steered step of a hard
plan as the patch does, `raise` when the stored token is one the plan allows (the replayed model had it), `force` when it is not.
`--block` (2026-12-02, --syntax-soft, SY5; off: the wire is the one above) declares the cap `block` and applies a plan's `step_ban` (the
ids banned at that one step: the stored token, when banned, gives way to the most probable candidate of the `dist` sent there that is
not banned) and `ask_next` (an ask at the next sample, after a DAG's end or after the one step); `--alt-ids IDS` makes every `dist` the
stored token at p 0.5 and these ids sharing the other 0.5 (a candidate that keeps a block in its language, for a test). The C++ patch
does not have `block` yet: it is this fake's alone until the patch and gate1_parity are done.
`--bias-log FILE` (2026-12-03, --tool-repeat-ban; off: nothing written) writes one JSON line per request that carries a `logit_bias`
(its key, `n_predict`, the bias as sent), so a gate can show the bias reached the server. `--ban-bias` (off: a request's logit_bias is
accepted and ignored, as before) applies it the one way a replay can: a stored token whose bias is at or below -100 (tir4b's
JOIN_BIAS / REPEAT_BAN_BIAS, the value the harness sends for a token that must not come) is not written at that step and the stored
token after it is (the replayed model's second choice), as a plan's after_ban is applied.
"""
import base64
import math
import struct
import argparse
import hashlib
import json
import os
import socket
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class Channel:
    """The shim's one connection to the MIP service (connect at the first request with a mip_id; plans keyed by (slot, seq))."""
    def __init__(self, where, wait_ms, timing=None, nagle=False):
        self.where, self.wait_ms, self.nagle = where, wait_ms, nagle
        self.cv = threading.Condition()
        self.sock, self.ok, self.plans = None, False, {}
        self.triggers, self.think_close, self.number_start = set(), None, set()
        self.watch = []
        self.low, self.did = set(), False   # --tokprob-low, --did (opt-in; see the module's docstring)
        self.block, self.alt = False, []    # --block, --alt-ids (opt-in, --syntax-soft)
        # Q9 post-</think> ban-only timeout: 30,000 ms (~2.6x CodeBanRead max 11.4 s on py4fal-ref.log), clamped to 120,000 ms
        self.post_think_ban, self.post_think_ban_ms = False, 30000
        self.send_lock = threading.Lock()
        self.connect_lock = threading.Lock()
        self.misses = self.closed = 0
        # --timing FILE: one JSON line per plan waited for: seq, the wait in ms, whether it came in time (a measurement; every message
        # also carries `ts`, the send time, which the service reads under MIP_CHANNEL_TIMING)
        self.timing = open(timing, 'a', encoding='utf-8') if timing else None
        self.timing_lock = threading.Lock()

    def ensure(self):
        # one connection: the first requests of several answers arrive together, and without this lock each opened its own (two
        # `the service closed the connection` lines per run, 2026-11-25); an `open` sent on one and the `tok`s of the same slot on
        # the other left that request unplanned, so two runs of the same answers differed (the integration gate's determinism step)
        with self.connect_lock:
            return self._ensure()

    def _ensure(self):
        with self.cv:
            if self.ok:
                return True
        host, port = self.where.rsplit(':', 1)
        try:
            s = socket.create_connection((host, int(port)), timeout=5)
        except OSError:
            return False
        s.settimeout(None)
        # as the engine's shim (third_party/llama.cpp/mip-channel.patch): without it each small message waits for the last one's ACK,
        # ~40 ms an ask on Linux loopback (LANTA job 6809869, 2026-12-15), and the service lags the shim
        if not self.nagle:   # --nagle: the fake as it was before 2026-12-15 (a diagnostic of the service lagging the shim)
            s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        with self.cv:
            self.sock, self.ok, self.triggers = s, True, set()
        threading.Thread(target=self._read, args=(s,), daemon=True).start()
        with self.cv:
            self.cv.wait_for(lambda: self.triggers or not self.ok, timeout=10)
            return self.ok

    def _read(self, s):
        f = s.makefile('r', encoding='utf-8', newline='\n')
        try:
            for line in f:
                m = json.loads(line)
                with self.cv:
                    if m.get('t') == 'hello':
                        self.triggers, self.think_close = set(m['triggers']), m['think_close']
                        self.number_start = set(m.get('number_start') or ())
                        self.post_think_ban = bool(m.get('post_think_ban', False))
                        self.post_think_ban_ms = max(1, min(120000, int(m.get('post_think_ban_ms', 30000))))
                    elif m.get('t') == 'plan':
                        self.plans[(m['slot'], m['seq'])] = m
                    elif m.get('t') == 'watch':
                        self.watch = [int(t) for t in m.get('ids') or ()][:256]
                    self.cv.notify_all()
        except (OSError, ValueError):
            pass
        with self.cv:
            self.ok = False
            self.closed += 1
            self.cv.notify_all()
        print('mip-channel: the service closed the connection; requests go on unsteered', flush=True)

    def send(self, m):
        m['ts'] = time.time()
        with self.send_lock:
            try:
                self.sock.sendall((json.dumps(m, separators=(',', ':')) + '\n').encode('utf-8'))
            except OSError:
                with self.cv:
                    self.ok = False

    def take(self, slot, seq, timeout_ms=None):
        wait_ms = self.wait_ms if timeout_ms is None else timeout_ms
        began = time.perf_counter()
        with self.cv:
            self.cv.wait_for(lambda: (slot, seq) in self.plans or not self.ok, timeout=wait_ms / 1000)
            m = self.plans.pop((slot, seq), None)
        if self.timing is not None:
            with self.timing_lock:
                self.timing.write(json.dumps(dict(seq=seq, wait_ms=round((time.perf_counter() - began) * 1000, 3), got=m is not None,
                                                  dag=bool(m and m.get('dag')))) + '\n')
                self.timing.flush()
        with self.cv:
            if m is None:
                self.misses += 1
                print(f'mip-channel: no plan for slot {slot} seq {seq} in {wait_ms} ms ({self.misses} missed)', flush=True)
            return m


class Shim:
    """One request's shim (the patch's mip_shim): apply() before a sample, accept() after it."""
    def __init__(self, ch, mip_id, slot, prompt, probs, signals=(), moe=None):
        self.ch, self.slot, self.probs = ch, slot, probs
        self.salt = int(hashlib.sha256(mip_id.encode()).hexdigest()[:8], 16)
        self.seq, self.pending, self.active, self.node, self.ban_now = 0, 0, False, 0, False
        self.plan, self.think_closed = None, False
        self.post_think_ban, self.bias, self.bias_step = False, [], 0
        if self.ch.post_think_ban and self.ch.think_close is not None and self.ch.think_close in prompt:
            self.think_closed = True
        self.ask_next, self.step_ban, self.top = False, set(), []   # --block: the plan's ask_next and one-step ban; the dist sent
        self.sig = [x for x in signals if x != 'router' or moe]   # the router only on a mixture of experts
        self.moe, self.n_tok, self.cand_seq, self.plan_seq, self.cand_allowed = moe, 0, None, -1, None
        # the open names the prompt's length, as the patch does since 2026-11-25; FAKE_OPEN_PROMPT=1 sends the prompt itself, as the
        # shim did before (a measurement, channel_timing.py: the long open held back every request's first plan)
        op = dict(t='open', mip_id=mip_id, slot=slot, probs=probs, caps=['bias', 'dag_bias', 'post_think_ban'] + (['block'] if ch.block else []))
        if os.environ.get('FAKE_OPEN_PROMPT'):
            op['prompt'] = prompt
        else:
            op['n_prompt'] = len(prompt)
        if self.sig:   # SYNTHETIC signals: keys only when some are on, so the wire without them is the old one
            op['sig'] = self.sig
            if 'tokprob' in self.sig:
                op['tpk'] = 64 if ch.low else 4
                op['caps'] = op['caps'] + ['watch']
            if 'cand' in self.sig:
                op['seed'] = 4242
            if 'router' in self.sig:
                op['moe'] = dict(layers=moe[0], n_expert=moe[1], k=moe[2])
            op['synthetic'] = True
        ch.send(op)
        ask0 = dict(t='ask', slot=slot, seq=0)
        if self.think_closed:
            ask0['post_think'] = True
        ch.send(ask0)

    def apply(self, want):
        """The token of this step: `want` (the stored answer's next) unless the plan forbids it. None: after_ban took it."""
        awaited = self.pending
        if self.pending >= 0:
            if self.probs > 0:
                first = want if (self.salt + self.pending) % 2 == 0 else want + 1
                top = [[int(first), 0.6]] + [[int(want) + k + 1, round(0.4 / 2 ** k, 6)] for k in range(1, self.probs)]
                if self.ch.alt:   # --alt-ids: the stored token, then the listed ids
                    alts = [a for a in self.ch.alt if a != want]
                    top = [[int(want), 0.5]] + [[int(a), round(0.5 / len(alts), 6)] for a in alts]
                self.top = top
                self.ch.send(dict(t='dist', slot=self.slot, seq=self.pending, top=top))
            timeout_ms = self.ch.post_think_ban_ms if (self.think_closed and self.ch.post_think_ban) else self.ch.wait_ms
            m = self.ch.take(self.slot, self.pending, timeout_ms=timeout_ms)
            self.pending = -1
            if m is not None and self.ch.block and not self.think_closed:
                self.step_ban = {int(t) for t in m.get('step_ban') or ()}
                self.ask_next = bool(m.get('ask_next'))
            if m is not None:
                if isinstance(m.get('post_think_ban'), bool):
                    self.post_think_ban = m['post_think_ban']
                if isinstance(m.get('bias'), list):
                    steps = []
                    for step in m['bias']:
                        one = []
                        for t, b in step:
                            bf = float(b)
                            if self.think_closed:
                                if bf < 0.0:
                                    one.append((int(t), bf))
                            elif bf == bf and bf not in (float('inf'), float('-inf')):
                                one.append((int(t), bf))
                        steps.append(one)
                    self.bias = steps
                    self.bias_step = 0
            if m is not None and not self.think_closed and m.get('dag') is not None:
                edges = [{int(t): int(n) for t, n in e} for e in m['dag']['edges']]
                end = m['dag']['end']
                sound = 0 <= end <= len(edges) and all(0 <= n < len(edges) or n == end for e in edges for n in e.values())
                self.plan = dict(edges=edges, end=end, after_ban=set(m.get('after_ban') or ()), soft=set(m.get('soft') or ()),
                                 dag_bias=float(m.get('dag_bias') or 0))
                self.node = 0
                self.active = sound and bool(edges) and bool(edges[0])
                if self.active:
                    self.plan_seq = awaited
        if 'cand' in self.sig and (self.active or awaited >= 0):
            self.cand_seq = self.plan_seq if self.active else awaited
            self.cand_allowed = sorted(self.plan['edges'][self.node]) if self.active else []
        else:
            self.cand_seq = None
        tok = want
        if self.step_ban:   # --block: the stored token gives way to the best candidate of the dist that is not banned
            if tok in self.step_ban:
                tok = next((int(t) for t, _ in self.top if int(t) not in self.step_ban), tok)
            self.step_ban = set()
        if self.bias_step < len(self.bias):
            banned = {t for t, b in self.bias[self.bias_step] if b <= Replay.BAN}
            if tok in banned:
                alt = next((int(t) for t, _ in self.top if int(t) not in banned), None)
                tok = alt   # None -> Replay.generate skips this banned stored token (like --ban-bias)
        if self.ban_now and tok in self.plan['after_ban']:
            tok = None
        self.ban_now = False
        if self.active and tok is not None:
            allowed = self.plan['edges'][self.node]
            if self.plan['dag_bias'] > 0:
                pass   # a boost never binds
            elif self.node in self.plan['soft']:
                if tok in self.ch.number_start and tok not in allowed:
                    tok = min(allowed)
            elif tok not in allowed:
                tok = min(allowed)
            if self.ch.did and self.plan['dag_bias'] <= 0 and self.node not in self.plan['soft']:
                self.ch.send(dict(t='did', slot=self.slot, seq=self.plan_seq, node=self.node,
                                  kind='raise' if want in allowed else 'force'))
        return tok

    def accept(self, tok, ahead=()):
        if self.cand_seq is not None:   # SYNTHETIC: every allowed token kept, n 40, the drawn token at 0.9
            self.ch.send(dict(t='cand', slot=self.slot, seq=self.cand_seq, n=40, drawn=[int(tok), 0.9],
                              allowed=[[t, round(0.9 if t == tok else 0.1 / max(1, len(self.cand_allowed)), 6)]
                                       for t in self.cand_allowed]))
            self.cand_seq = None
        m = dict(t='tok', slot=self.slot, id=int(tok))
        if 'tokprob' in self.sig and self.ch.low:   # SYNTHETIC, --tokprob-low: the top 64; the listed ids unsure
            p, inside = (0.05, 0.5) if int(tok) in self.ch.low else (0.9, 0.9999)
            top = [[int(tok), p]] + [[int(tok) + k, round((inside - p) / 63, 8)] for k in range(1, 64)]
            m.update(p=p, h=3.5 if int(tok) in self.ch.low else 0.4, top=top)
            if self.ch.watch:
                m['w'] = [[t, 0.9 if t == tok else 0.001] for t in self.ch.watch]
        elif 'tokprob' in self.sig:   # SYNTHETIC: the stored token at 0.9, the ids above it the rest
            top = [[int(tok), 0.9], [int(tok) + 1, 0.06], [int(tok) + 2, 0.03], [int(tok) + 3, 0.01]]
            m.update(p=0.9, h=round(-sum(p * math.log(p) for _, p in top), 5), top=top)
            if self.ch.watch:
                m['w'] = [[t, 0.9 if t == tok else 0.001] for t in self.ch.watch]
        if 'router' in self.sig:   # SYNTHETIC: expert ids made from the token id
            layers, n_exp, k = self.moe
            m['r'] = base64.b64encode(bytes((int(tok) * 7 + 3 * li + j) % n_exp for li in range(layers) for j in range(k))).decode()
            m['rs'] = base64.b64encode(struct.pack(f'<{layers * k}e', *([1.0 / k] * (layers * k)))).decode()
        self.ch.send(m)
        self.n_tok += 1
        if 'draft' in self.sig and self.n_tok % 32 == 0 and len(ahead) >= 3:   # SYNTHETIC: 3 drafted, 2 accepted
            self.ch.send(dict(t='draft', slot=self.slot, at=self.n_tok, ids=[int(x) for x in ahead[:3]], acc=2))
        if self.bias:
            self.bias_step += 1
            if self.bias_step >= len(self.bias):
                self.bias, self.bias_step = [], 0
        if tok == self.ch.think_close:
            self.think_closed, self.active = True, False
            self.bias, self.bias_step = [], 0
            if self.ch.post_think_ban:
                self.seq += 1
                self.pending = self.seq
                self.ch.send(dict(t='ask', slot=self.slot, seq=self.pending, post_think=True))
                return
        if self.active:
            nxt = self.plan['edges'][self.node].get(tok)
            if nxt is None:
                self.active = False
            elif nxt == self.plan['end']:
                self.active = False
                self.ban_now = bool(self.plan['after_ban'])
            else:
                self.node = nxt
            if self.active or not self.ask_next:
                return
        nxt_ask, self.ask_next = self.ask_next, False
        if not self.think_closed and (tok in self.ch.triggers or nxt_ask):
            self.seq += 1
            self.pending = self.seq
            self.ch.send(dict(t='ask', slot=self.slot, seq=self.pending))
        elif self.think_closed and self.ch.post_think_ban and self.post_think_ban:
            self.seq += 1
            self.pending = self.seq
            self.ch.send(dict(t='ask', slot=self.slot, seq=self.pending, post_think=True))


def load_tokenizer(path):
    try:
        from transformers import AutoTokenizer
    except ImportError:
        from tools.igc.stand_in_tokenizer import AutoTokenizer
    return AutoTokenizer.from_pretrained(path)


def load_stored(paths, tok, only=()):
    """The stored answers (id, sample, prompt text, out ids) of ids.jsonl files; `only`: keep these `id#sample` (all when empty)."""
    keep = set(only)
    out = []
    for p in paths:
        with open(p, encoding='utf-8') as f:
            for line in f:
                t = json.loads(line)
                if keep and f"{t['id']}#{t['sample']}" not in keep:
                    continue
                out.append(dict(id=t['id'], sample=t['sample'], prompt=tok.decode(t['prompt_ids']), out=list(t['out_ids'])))
    return out


class Replay:
    BAN = -100.0   # --ban-bias: a bias at or below this is a ban (tir4b.JOIN_BIAS / REPEAT_BAN_BIAS)

    def __init__(self, tok, stored, channel, slots=4, probs=8, signals=(), moe=None, tok_ms=0.0, bias_log=None, ban_bias=False):
        self.tok, self.stored, self.ch, self.probs = tok, stored, channel, probs
        self.bias_log, self.ban_bias, self.bias_lock = bias_log, ban_bias, threading.Lock()
        self.signals, self.moe = tuple(signals), moe
        self.tok_ms = tok_ms   # --tok-ms: each answer's tokens paced this far apart, as a server decoding at 1000 / tok_ms tok/s per slot
        self.im_end = tok.convert_tokens_to_ids('<|im_end|>')
        self.state, self.lock = {}, threading.Lock()
        self.slots, self.slot_cv = list(range(slots)), threading.Condition()
        self.requests = 0

    def _trajectory(self, head, key):
        sample = int(key.split('#')[1]) if key.count('#') >= 1 and key.split('#')[1].isdigit() else 0
        hits = [s for s in self.stored if head.startswith(s['prompt'])]
        if hits:
            return next((s for s in hits if s['sample'] == sample), hits[0])
        grp = key.split('#')[0].split('/')[-1].rsplit('-', 1)[0]   # a `--channel-tag` prefix (TAG/) is not part of the row's id
        return next((s for s in self.stored if s['id'].rsplit('-', 1)[0] == grp), self.stored[0])

    def generate(self, body):
        tok, prompt = self.tok, list(body['prompt'])
        mip_id = body.get('mip_id') or ''
        with self.lock:
            self.requests += 1
            sid = self.requests   # the shim's slot id: one per request, as the patch's next_slot++ (a pool index would let a late
            # plan for (slot, seq) be taken by the next request on that pool slot)
            head = tok.decode(prompt[:2048])
            key = mip_id.rsplit('#', 1)[0] if mip_id else head
            if not mip_id:   # a prompt shorter than the head grows with every put (a tool's reply): keyed by the stored prompt it starts with
                key = next((s['prompt'] for s in self.stored if head.startswith(s['prompt'])), key)
            st = self.state.get(key)
            if st is None:
                traj = self._trajectory(head, key)
                out = traj['out'] if traj['out'] and traj['out'][-1] == self.im_end else traj['out'] + [self.im_end]
                st = self.state[key] = dict(out=out, cursor=0, last_len=len(prompt))
            if len(prompt) < st['last_len']:   # the driver cut its text: the cursor goes back as far
                st['cursor'] = max(0, st['cursor'] - (st['last_len'] - len(prompt)))
        stops = list(body.get('stop') or [])
        most = int(body.get('n_predict', -1))
        bias = body.get('logit_bias') or []
        if bias and self.bias_log:
            with self.bias_lock:
                with open(self.bias_log, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(dict(key=mip_id or None, n_predict=most, logit_bias=bias)) + '\n')
        banned = {int(t) for t, v in bias if v is not False and float(v) <= self.BAN} if self.ban_bias else set()
        with self.slot_cv:
            self.slot_cv.wait_for(lambda: self.slots)
            slot = self.slots.pop(0)
        try:
            shim = Shim(self.ch, mip_id, sid, prompt, self.probs, self.signals, self.moe) if mip_id and self.ch.ensure() else None
            new, stop_type, word = [], 'limit', ''
            while most < 0 or len(new) < most:
                want = st['out'][min(st['cursor'], len(st['out']) - 1)]
                if want in banned and st['cursor'] < len(st['out']) - 1:   # --ban-bias: the stored token after it is written instead
                    st['cursor'] += 1
                    continue
                t = shim.apply(want) if shim else want
                if shim and self.bias_log and shim.bias_step < len(shim.bias) and shim.bias[shim.bias_step]:
                    with self.bias_lock:
                        with open(self.bias_log, 'a', encoding='utf-8') as f:
                            f.write(json.dumps(dict(key=mip_id or None, n_predict=most,
                                                    logit_bias=[[tid, bv] for tid, bv in shim.bias[shim.bias_step]],
                                                    channel=True)) + '\n')
                if t is None:   # after_ban or channel ban took the stored token: the next one is offered
                    st['cursor'] += 1
                    continue
                if t == want:
                    st['cursor'] += 1
                new.append(t)
                if self.tok_ms:
                    time.sleep(self.tok_ms / 1000)
                if shim:
                    shim.accept(t, st['out'][st['cursor']:st['cursor'] + 3])
                if t == self.im_end:
                    stop_type = 'eos'
                    break
                tail = tok.decode(new[-6:])   # a stop word is at most a few tokens long
                hit = next((w for w in stops if w in tail), None)
                if hit is not None:
                    stop_type, word = 'word', hit
                    break
            st['last_len'] = len(prompt) + len(new)
            content = tok.decode(new[:-1] if stop_type == 'eos' else new)
            if word:
                content = content[:content.rfind(word)]
            return dict(content=content, tokens=new, stop_type=stop_type, stopping_word=word, stop=True,
                        timings=dict(prompt_n=len(prompt), predicted_n=len(new), prompt_ms=1.0, predicted_ms=1.0))
        finally:
            with self.slot_cv:
                self.slots.append(slot)
                self.slot_cv.notify_all()


def serve(replay, port):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            try:
                data, code = json.dumps(replay.generate(body)).encode('utf-8'), 200
            except Exception as e:  # noqa: BLE001
                traceback.print_exc()
                data, code = json.dumps(dict(error=repr(e))).encode('utf-8'), 500
            self.send_response(code)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(data)
    httpd = Server(('127.0.0.1', port), H)
    httpd.daemon_threads = True
    return httpd


class Server(ThreadingHTTPServer):
    # tir4b opens a connection per request; with the socketserver default backlog of 5, a loaded PC (the integration gate beside
    # other runs, 2026-11-25) dropped a connect to 127.0.0.1 (WinError 10060 after ~21 s) and tir4b exited 1: the fake server, not
    # the tree, was the bottleneck. llama-server's own listener is not this one.
    request_queue_size = 128


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--tok', required=True, help='a folder with tokenizer.json (and config.json)')
    ap.add_argument('--ids', action='append', required=True, help='a stored run\'s ids.jsonl (repeatable)')
    ap.add_argument('--only', nargs='*', default=[], help='keep only these stored answers, as id#sample')
    ap.add_argument('--port', type=int, default=8093)
    ap.add_argument('--channel', default='127.0.0.1:8095', help='the MIP service (MIP_CHANNEL)')
    ap.add_argument('--wait-ms', type=int, default=50)
    ap.add_argument('--nagle', action='store_true', help='no TCP_NODELAY on the channel (the fake before 2026-12-15; the engine\'s '
                    'shim sets it): on Linux loopback each message then waits ~40 ms, so the service lags the shim (a diagnostic)')
    ap.add_argument('--probs', type=int, default=8)
    ap.add_argument('--slots', type=int, default=4)
    ap.add_argument('--tok-ms', type=float, default=0.0, help='pace each answer\'s tokens this far apart (0: as fast as the CPU goes)')
    ap.add_argument('--timing', default='', help='write every plan wait (seq, ms, in time or not) to this JSON-lines file')
    ap.add_argument('--signals', default='', help='SYNTHETIC engine signals to send: tokprob,cand,draft,router (none by default)')
    ap.add_argument('--tokprob-low', default='', help='with --signals tokprob: these token ids (a comma list) read unsure, the '
                    'top 64 sent (a test of a finding, --search-steer); off by default')
    ap.add_argument('--did', action='store_true', help='report each steered step of a hard plan, raise or force, as the patch does')
    ap.add_argument('--block', action='store_true', help='declare the cap `block`: apply step_ban and ask_next (--syntax-soft)')
    ap.add_argument('--alt-ids', default='', help='with --block: every dist is the stored token at 0.5 and these ids (a comma list)')
    ap.add_argument('--bias-log', default='', help='write each request that carries a logit_bias (key, n_predict, the bias) to this '
                    'JSON-lines file')
    ap.add_argument('--ban-bias', action='store_true', help='apply a logit_bias at or below -100: the stored token is skipped')
    ap.add_argument('--moe', default='', help='LAYERS,EXPERTS,K: act as a mixture-of-experts model (the router is offered only then)')
    args = ap.parse_args(argv)
    tok = load_tokenizer(args.tok)
    stored = load_stored(args.ids, tok, args.only)
    if not stored:
        raise SystemExit('no stored answers')
    moe = tuple(int(x) for x in args.moe.split(',')) if args.moe else None
    channel = Channel(args.channel, args.wait_ms, timing=args.timing or None, nagle=args.nagle)
    channel.low, channel.did = {int(x) for x in args.tokprob_low.split(',') if x.strip()}, args.did
    channel.block, channel.alt = args.block, [int(x) for x in args.alt_ids.split(',') if x.strip()]
    replay = Replay(tok, stored, channel, slots=args.slots, probs=args.probs,
                    signals=[x for x in args.signals.split(',') if x], moe=moe, tok_ms=args.tok_ms,
                    bias_log=args.bias_log or None, ban_bias=args.ban_bias)
    httpd = serve(replay, args.port)
    print(f'fake llama-server on {args.port}, {len(stored)} stored answers, channel {args.channel}', flush=True)
    httpd.serve_forever()


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    main()
