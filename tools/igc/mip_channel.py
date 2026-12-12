"""mip_channel.py: the MIP service the llama.cpp shim streams every token to (token channel design, 2026-11-12).

One loopback socket per server; one JSON object a line. On connect the service sends
`{"t":"hello","triggers":[ids],"think_close":id,"number_start":[ids]}` (number_start: the tokens that start a number, for soft
plans; nothing is steered after `</think>`, the developer 2026-11-29). A plan carries its `mode` ("force" or
"raise") and `cand` ([top_k, top_p], the request's sampler, so the shim finds the model's candidates); the shim reports each step it
steered, `{"t":"did","slot","seq","node","kind"}` (raise, force, declined), recorded on the plan's event as `kinds`.
The shim sends `open` (mip_id, slot, the request's prompt tokens), `tok` (each token accepted), and `ask` (slot, seq) after a trigger token
(seq >= 1) and once at the first sample of a request (seq 0); the service answers each ask with
`{"t":"plan","slot","seq","dag","after_ban","soft"}` (`dag` null for nothing to steer; `soft` the DAG nodes still before the value's
first character). At a soft node the shim bans only the number_start tokens the node does not allow; any other token ends the plan
unsteered, counted `declined` (a word after `is`). The driver registers each request's mip_id with its Rollout and Planner before posting it.

seq 0: the rest of a value a previous request of the same answer ended inside (read against the answer's text, not the shim's count), or
the fixed-question line when the answer has no text yet, else nothing. seq >= 1: Planner.on_trigger on the answer's text so far, in the
thinking only. Each plan is recorded on the Rollout as an event `steered value` (expr, value, at, done).

ChannelService(triggers, think_close, pieces, tokenizer, host='127.0.0.1', port=0, number_start=()).start() -> port; register(mip_id, rollout, planner);
stats() -> dict; stop()

Added 2026-11-25 (S1, S4, S5; third_party/llama.cpp/README.md "Protocol"), each optional, so a shim that sends none of it is served as before:
- `open` may carry `probs: k` (k > 0: every ask is followed by `{"t":"dist","slot","seq","top":[[id,p],..]}`, the k most probable tokens
  of the step the plan acts on, softmax over the raw logits) and `caps: [..]` (what the shim can apply: `bias`, `dag_bias`, `back`).
- With `probs`, the plan of an ask is computed at the ask and sent at its `dist`, after `Planner.on_dist(plan, top)` saw the distribution;
  the event of a plan records `dist_rank` (1-based rank of the best-ranked token the plan allows first; None when none is in the top k),
  `dist_p` (its probability), `dist_p_allowed` (the summed probability of the allowed first tokens in the top k) and `dist_top`.
- A plan message may carry `bias` ([[[id, b], ..] per step]), `dag_bias` (> 0: the DAG boosts, never bans) and `back` (n tokens); each only
  to a shim whose `caps` name it, otherwise the plan is refused (counted `refused`, the event marked) and nothing is sent.

Added 2026-11-25 with the readers (each off unless its flag is set; the wire format is unchanged):
- a plan with several spellings (`alts`, --repetend, a tracker value) is one DAG with one end node; a request that ends inside it resumes
  the rest of every spelling the text so far begins (`_resume_alts`); its event lists `alts`;
- --steer-needed: Planner.on_dist may return the plan `free` (node 0 soft): the same plan and event, marked `needed: False`,
  `first_free`, counted `first free`; a plan kept as it was is marked `needed: True`;
- enable_streams(acting=...): the stream readers whose actions the driver applies without --stream-act (--closed-equation,
  --algorithm-track); the loop detectors stay counted only.

Added 2026-11-25, the engine's signals (tools/igc/channel_signals.py; record only): an `open` with `sig` turns on the per-token
probabilities (`tok` + p, h, top, w), the chain's candidates at a plan's step (`cand`), the drafter's drafts (`draft`) and, on a mixture of
experts, the router's picks (`tok` + r); `watch(ids)` names ids sent to a shim whose caps name `watch`. A shim that declares none
gets the service of before, byte for byte; the counts appear in stats() as `signal ...`, the answers' records via signals_record().
"""
import json
import os
import socket
import sys
import threading
import time

from tools.igc.mip_planner import Plan
from tools.igc.token_trie import ValueDag


class _Answer:
    """What the service keeps for one answer across its requests: the plan being steered and where it started."""
    def __init__(self):
        self.plan, self.at, self.node, self.event = None, 0, 0, None
        self.prefix = []   # the answer's tokens before the value: a resume needs them unchanged
        self.loose = (None, None)   # the last plan with no DAG (a bias alone) and its event


STREAM_SYNC_S = 30.0   # the longest a driver waits for an answer's worker to read the tokens before its call (take_action, stream_stats):
# 2.6x CodeBanRead's measured max step (11,430 ms on fork-bank-room py4fal-ref.log); prevents a slow post-</think> ban step timing out
POST_THINK_BAN_MS = 30000
POST_THINK_BAN_BIAS = -100.0   # same source as tir4b.CODE_BAN_BIAS = JOIN_BIAS (a token that must not come)
# a cost bound, not a threshold: past it the driver goes on with what was read, counted `stream sync late`; the measured worst lag of
# the old single thread was 1.0 s on the PC under an unpaced replay (channel_timing.py), so 30 s is reached only by a worker that hangs


READ_BYTES = 1 << 20   # one recv may take up to 1 MiB: an `open` carries the request's prompt (a long answer is 150 kB of JSON)


def _lines(conn):
    """The connection's lines, read with as few recv calls as the socket allows. A text-mode makefile read an `open` of 150 kB in
    8 kB pieces, and each piece is a blocking call that gives the interpreter lock up and waits its turn to take it again: with
    many answers' threads busy that turn is a switch interval or more each, so the reader fell 100 to 970 ms behind at exactly the
    message a request's first plan waits on (channel_timing.py, 2026-11-25: the `open` waited p90 214 ms at 16 in flight while a
    `tok` waited 0.6 ms)."""
    buf = b''
    while True:
        try:
            chunk = conn.recv(READ_BYTES)
        except OSError:
            return
        if not chunk:
            return
        parts = (buf + chunk).split(b'\n')
        buf = parts.pop()
        for p in parts:
            yield p.decode('utf-8')


class _AnswerWorker:
    """One answer's worker thread: its stream readers and its asks at triggers, in the order the shim sent them (see _serve)."""

    def __init__(self, service):
        import queue
        self.service = service
        self.q = queue.SimpleQueue()
        self.lock = threading.Lock()       # the stream and arbiter of this answer, read by the driver's take_action and stream_stats
        self.cv = threading.Condition()
        self.enq = self.done = 0
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def put(self, item):
        with self.cv:
            self.enq += 1
        self.q.put(item)

    def stop(self):
        self.q.put(None)

    def sync(self, timeout=STREAM_SYNC_S):
        """Wait until every item queued before this call is handled. False when the bound ran out."""
        with self.cv:
            target = self.enq
            return self.cv.wait_for(lambda: self.done >= target, timeout=timeout)

    def _run(self):
        svc = self.service
        while True:
            item = self.q.get()
            if item is None:
                return
            try:
                kind = item[0]
                if kind == 'call':
                    fn, *args = item[1]
                    fn(*args)
                else:
                    with self.lock:
                        if kind == 'open':
                            svc._stream_open(*item[1:])
                        else:
                            svc._stream_tok(*item[1:])
            except Exception:   # noqa: BLE001 - a planner or reader that raises: counted `service errors` as before; this answer's
                # later items still run (the old single reader ended the whole connection here, unsteering every answer after it)
                import sys
                import traceback
                print('mip-channel service: an answer\'s worker raised; that item is skipped', file=sys.stderr, flush=True)
                traceback.print_exc()
                with svc.lock:
                    svc.counts['service errors'] = svc.counts.get('service errors', 0) + 1
            finally:
                with self.cv:
                    self.done += 1
                    self.cv.notify_all()


class ChannelService:
    def __init__(self, triggers, think_close, pieces, tokenizer, host='127.0.0.1', port=0, number_start=(), cand=(20, 0.95),
                 post_think_ban=False, post_think_ban_ms=POST_THINK_BAN_MS, ban_bias=POST_THINK_BAN_BIAS):
        self.triggers, self.think_close = sorted(set(triggers)), think_close
        self.cand = list(cand)
        self.by_seq = {}    # (slot, seq) -> the plan's event, for the shim's `did` lines
        self.number_start = sorted(set(number_start))
        self.pieces, self.tok = pieces, tokenizer
        self.host, self.port = host, port
        self.lock = threading.Lock()
        self.ids = {}       # mip_id -> (rollout, planner)
        self.bases = {}     # mip_id -> len(rollout.out) at register: the request's base (see _base)
        self.answers = {}   # id(rollout) -> _Answer
        self.counts = dict(asks=0, plans=0, steered=0, dropped=0, declined=0, dists=0, withheld=0, refused=0, raise_steps=0,
                           force_steps=0, close_offers=0, closes_taken=0)
        self.server = None
        self.conns = []     # live connections: stop() closes them, as a service that dies does
        self.stream_factory, self.stream_act, self.acting = None, False, set()   # --stream-detect: see enable_streams
        self.streams, self.arbiters = {}, {}                 # id(rollout) -> stream_detect.Stream, stream_detect.Arbiter
        self.first = {}                                      # mip_id -> the request's seq 0 plan, made at register (see register)
        self.workers = {}                                    # id(rollout) -> _AnswerWorker (made at the answer's first stream item or ask)
        # MIP_CHANNEL_TIMING=path: every message's wait and handling time, and every plan's time from the shim's send, written at stop()
        # as JSON lines (a measurement; off by default, nothing reads it to decide)
        self.timing_path = os.environ.get('MIP_CHANNEL_TIMING') or None
        self.timing = [] if self.timing_path else None
        from tools.igc.channel_signals import SignalDesk     # the engine's signals (2026-11-25): stored and counted, never acted on
        self.signals = SignalDesk()
        self.live = {}                                       # id(rollout) -> its latest request's slot state (live_tail)
        self.post_think_ban = post_think_ban                 # the shim may ask after `</think>` (a `post_think` ask): the ban step answers it
        self.post_think_ban_ms = post_think_ban_ms
        self.ban_bias = float(ban_bias)
        self.post_think_cap_missing = False                  # fail-fast flag if post_think_ban is on but engine shim lacks the cap

    # ---- the driver's side ----------------------------------------------------------------------------------------------------------
    def register(self, mip_id, rollout, planner):
        """The driver names a request before it posts it. The request's seq 0 plan (a line the driver queued, or the question line at
        the answer's start) is made here, on the driver's thread, so the reader only sends it when the request's first sample asks
        (2026-11-25: made at the ask, on the reader, a cold first plan or a busy reader cost it the shim's 50 ms)."""
        with self.lock:
            self.ids[mip_id] = (rollout, planner)
            self.bases[mip_id] = len(rollout.out)   # the request's prompt ends here (drive_http posts prompt + out right after this)
            self.answers.setdefault(id(rollout), _Answer())
        first = self._first_plan(rollout, planner)
        if first is not None:
            with self.lock:
                self.first[mip_id] = first

    def _first_plan(self, rollout, planner):
        """(plan, the queued item it came from or None, len(out), phase) for a request's seq 0, or None when it has none to make."""
        if rollout.phase != 'think':
            return None
        n = len(rollout.out)
        if rollout.steer_queue:
            item = rollout.steer_queue[0]
            plan = planner.pending()
            if plan is not None or n:
                return plan, item, n, rollout.phase
        if not n:
            return planner.at_start(rollout.row.get('question')), None, n, rollout.phase
        return None

    def sync_rollout(self, rollout):
        """Drain this rollout's _AnswerWorker before drive_http calls r.take(new), and fail fast if post_think_ban cap was missing."""
        if self.post_think_cap_missing:
            raise RuntimeError('mip-channel: post_think_ban requested but engine shim lacks post_think_ban cap')
        with self.lock:
            w = self.workers.get(id(rollout))
        if w is not None:
            w.sync()

    def stats(self):
        with self.lock:
            out = dict(self.counts)
            out.update({f'signal {k}': v for k, v in sorted(self.signals.counts.items())})   # none without the signals: as before
            return out

    def watch(self, ids):
        """Token ids whose raw probability every `tok` of a tokprob shim carries (sent at each open to a shim whose caps name
        `watch`); a detector's own `watch` ids are added at its stream's open."""
        with self.lock:
            self.signals.watch |= {int(t) for t in ids}

    def live_tail(self, rollout):
        """(base, new) of the answer's latest request: how many tokens the answer had when it opened and the tokens the shim has
        streamed since; None before its first open. For the run's in-flight snapshot (tools/igc/run_writer.py, 2026-11-26): one
        request can run tens of thousands of tokens before the driver takes it (a line of repeating digits has no stop word)."""
        with self.lock:
            s = self.live.get(id(rollout))
            return (s['base'], list(s['new'])) if s is not None else None

    def signals_record(self, rollout):
        """The answer's signals for signals.jsonl (channel_signals.SignalDesk.record), or None when none came."""
        with self.lock:
            return self.signals.record(id(rollout), list(rollout.out))

    def start(self):
        switch = os.environ.get('MIP_CHANNEL_SWITCH_MS')
        if switch:   # a measurement for now (channel_timing.py): the interpreter's thread switch interval, in ms
            sys.setswitchinterval(min(sys.getswitchinterval(), float(switch) / 1000))
        if self.timing is not None:   # MIP_CHANNEL_TIMING: a thread that sleeps 1 ms at a time and records each wake that came late
            threading.Thread(target=self._stall_watch, daemon=True).start()
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind((self.host, self.port))
        self.server.listen(4)
        self.port = self.server.getsockname()[1]
        threading.Thread(target=self._accept, daemon=True).start()
        return self.port

    def _stall_watch(self):
        """A measurement: a wake more than 30 ms late means no thread of this process could run Python for that long (the interpreter
        lock held, or the process not scheduled); the frames of the other threads at that wake say who was running."""
        import traceback
        me = threading.get_ident()
        while self.timing is not None:
            t0 = time.perf_counter()
            time.sleep(0.001)
            late = (time.perf_counter() - t0) * 1000
            if late > 30 and self.timing is not None:
                frames = sys._current_frames()
                where = []
                for tid, fr in frames.items():
                    if tid == me:
                        continue
                    top = traceback.extract_stack(fr)[-3:]
                    where.append(' < '.join(f'{os.path.basename(x.filename)}:{x.lineno} {x.name}' for x in reversed(top)))
                self.timing.append(('stall', None, round(late, 1), where))

    def stop(self):
        if self.timing_path and self.timing is not None:
            with open(self.timing_path, 'a', encoding='utf-8') as f:
                for k, seq, lag, took in list(self.timing):
                    f.write(json.dumps(dict(kind=k, seq=seq, lag_ms=lag, took_ms=took)) + '\n')
            self.timing = []
        if self.server is not None:
            self.server.close()
            self.server = None
        for conn in self.conns:
            try:
                conn.shutdown(socket.SHUT_RDWR)
                conn.close()
            except OSError:
                pass
        self.conns = []
        with self.lock:
            workers, self.workers = list(self.workers.values()), {}
        for w in workers:
            w.stop()

    # ---- the wire -------------------------------------------------------------------------------------------------------------------
    def _accept(self):
        while self.server is not None:
            try:
                conn, _ = self.server.accept()
            except OSError:
                return
            conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self.conns.append(conn)
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    def _serve(self, conn):
        """The connection's reader. It does at once only what is cheap and what a seq 0 ask needs: a request's `open`, each token's
        place in the plan being steered (_advance), and seq 0 (the first sample of a request: a queued line, the rest of a value, the
        question line), whose plan reads no stream state. Everything an answer's stream readers do, and its asks at triggers (seq >= 1,
        which read the text and the readers' state, as the tracker's next number does), go to that answer's own worker, in the order
        they came (_AnswerWorker). So no answer waits on another answer's host work, and no seq 0 waits on any stream (2026-11-25:
        with one thread for all, 22 of 4,191 asks waited past the shim's 50 ms with 8 answers in flight on the L4, two of them
        closing lines; channel_timing.py measures it)."""
        f = conn.makefile('rw', encoding='utf-8', newline='\n')
        out_lock = threading.Lock()

        writing = threading.local()   # MIP_CHANNEL_TIMING: the time this thread spent writing to the shim (a slow reader there blocks it)

        def send(m):
            t0 = time.perf_counter()
            with out_lock:
                f.write(json.dumps(m, separators=(',', ':')) + '\n')
                f.flush()
            writing.ms = getattr(writing, 'ms', 0.0) + (time.perf_counter() - t0) * 1000
        hello = dict(t='hello', triggers=self.triggers, think_close=self.think_close, number_start=self.number_start)
        if self.post_think_ban:
            hello['post_think_ban'] = True
            hello['post_think_ban_ms'] = int(self.post_think_ban_ms)
        send(hello)
        slots = {}   # slot -> {'mip_id', 'new': [tokens]}
        held = {}    # (slot, seq) -> the plan of an ask, sent at its `dist` (a shim that sends probabilities)
        held_lock = threading.Lock()

        def send_plan(slot, seq, plan, ts=None):
            if self.timing is not None and ts is not None:   # from the shim's send of the ask (or dist) to this plan's send
                self.timing.append(('plan', seq, round((time.time() - ts) * 1000, 3), None))
            out = dict(t='plan', slot=slot, seq=seq, dag=plan.dag.to_json() if plan and plan.dag else None,
                       after_ban=plan.after_ban if plan else [], soft=list(plan.soft) if plan else [],
                       mode=plan.mode if plan else 'force', cand=self.cand)
            if plan and plan.bias:
                out['bias'] = [[[int(t), float(b)] for t, b in step.items()] for step in plan.bias]
            if plan and plan.dag_bias:
                out['dag_bias'] = float(plan.dag_bias)
            if plan and plan.back:
                out['back'] = int(plan.back)
            if plan and plan.step_ban:   # --syntax-soft (SY5): the ids banned at this one step
                out['step_ban'] = [int(t) for t in plan.step_ban]
            if plan and plan.ask_next:   # --syntax-soft: ask again at the next sample (the block is read at every token)
                out['ask_next'] = True
            send(out)

        def on_ask(s, slot, seq, n, ts):
            plan = self._gate(s, self._ask(s, seq, n))
            if s is not None and s['probs'] > 0:
                with held_lock:
                    for k in [k for k in held if k[0] == slot]:
                        del held[k]   # an older ask of this slot whose sample never came (the request ended there)
                    held[(slot, seq)] = plan
            else:
                send_plan(slot, seq, plan, ts)

        def on_dist(s, slot, seq, top, ts):
            with held_lock:
                if (slot, seq) not in held:
                    return
                plan = held.pop((slot, seq))
            send_plan(slot, seq, self._gate(s, self._dist(s, plan, top)), ts)

        timing = self.timing
        try:
            for line in _lines(conn):
                if timing is not None:
                    t_in = time.perf_counter()
                    writing.ms = 0.0
                m = json.loads(line)
                t, ts = m.get('t'), m.get('ts')
                if t == 'open':
                    caps = set(m.get('caps') or ())
                    if self.post_think_ban and 'post_think_ban' not in caps:
                        self.post_think_cap_missing = True
                        print('mip-channel: post_think_ban requested but engine shim lacks post_think_ban cap', flush=True)
                    slots[m['slot']] = dict(mip_id=m['mip_id'], slot=m['slot'], new=[], base=self._base(m['mip_id']),
                                            probs=int(m.get('probs') or 0), caps=caps, post_think=False, req_tokens=[],
                                            reply_tokens=[])
                    with self.lock:   # the snapshot's view of this request (live_tail); the slot's `new` grows as tokens come
                        hit = self.ids.get(m['mip_id'])
                        if hit is not None:
                            slots[m['slot']]['rollout'] = hit[0]
                            self.live[id(hit[0])] = slots[m['slot']]
                    if m.get('sig'):   # the engine's signals (channel_signals.py); none: the slot is as before
                        slots[m['slot']].update(sig=set(m['sig']), tpk=m.get('tpk'), seed=m.get('seed'), moe=m.get('moe'),
                                                synthetic=bool(m.get('synthetic')))
                        self._signals_open(slots[m['slot']])
                    with held_lock:
                        for k in [k for k in held if k[0] == m['slot']]:
                            del held[k]   # asks of the slot's last request that never reached a sample
                    if self.stream_factory is not None:
                        self._stream_enqueue_open(slots[m['slot']])
                    watch = self._watch_for(slots[m['slot']])
                    if watch:
                        send(dict(t='watch', ids=watch))
                elif t == 'tok':
                    s = slots.get(m['slot'])
                    if s is not None:
                        s['new'].append(m['id'])
                        s['req_tokens'].append(m['id'])
                        if s.get('post_think'):
                            rollout = s.get('rollout')
                            if hasattr(rollout, 'channel_code_ban_taken'):
                                w = self._worker_of(s)
                                if w is None:
                                    rollout.channel_code_ban_taken(m['id'])
                                else:
                                    w.put(('call', (rollout.channel_code_ban_taken, m['id'])))
                            s['reply_tokens'].append(m['id'])
                        sig = self._signals_tok(s, m) if s.get('sig') else None
                        self._advance(s, m['id'])
                        if self.stream_factory is not None:
                            self._stream_enqueue_tok(s, m['id'], sig)
                elif t == 'did':
                    self._did(m)
                elif t in ('cand', 'draft'):
                    s = slots.get(m['slot'])
                    if s is not None and s.get('sig'):
                        self._signals_other(s, m)
                elif t in ('ask', 'dist'):
                    s = slots.get(m['slot'])
                    is_post_think = t == 'ask' and s is not None and bool(m.get('post_think'))
                    worker = self._worker_of(s) if (m['seq'] != 0 or is_post_think) else None
                    call = None
                    if is_post_think:   # Q9 (rulings 14/15/18): run CodeBanRead on the answer's worker, never blocking the reader thread
                        s['post_think'] = True
                        rollout = s.get('rollout')
                        r_snap, q_snap = list(s['reply_tokens']), list(s['req_tokens'])
                        def _do_post_think(ro, sl, sq, rt, qt, base=s.get('base')):
                            armed, ban_ids = (ro.channel_code_ban_step(rt, qt, base=base)
                                              if hasattr(ro, 'channel_code_ban_step') else (False, set()))
                            bias = [[[int(tid), self.ban_bias] for tid in sorted(ban_ids)]] if ban_ids else []
                            send(dict(t='plan', slot=sl, seq=sq, dag=None, post_think_ban=bool(armed), bias=bias))
                        call = (_do_post_think, rollout, m['slot'], m['seq'], r_snap, q_snap)
                    elif t == 'ask':
                        call = (on_ask, s, m['slot'], m['seq'], len(s['new']) if s is not None else 0, ts)
                    else:
                        call = (on_dist, s, m['slot'], m['seq'], m.get('top') or [], ts)
                    if call is not None:
                        if worker is None:
                            call[0](*call[1:])
                        else:
                            worker.put(('call', call))
                if timing is not None:   # (kind, seq, the wait before this thread read it, the time it took here less its writes), in ms
                    took = (time.perf_counter() - t_in) * 1000
                    lag = round((time.time() - ts) * 1000 - took, 3) if ts else None
                    timing.append((t, m.get('seq'), lag, round(took - writing.ms, 3)))
                    if writing.ms > 1:   # the write itself: blocked when the shim's reader is slow (the Python fake, not the C++ shim)
                        timing.append(('write', m.get('seq'), None, round(writing.ms, 3)))
        except (OSError, ValueError):
            pass
        except Exception:   # noqa: BLE001 - a planner or reader that raises: the connection ends as before (the shim logs `the
            # service closed the connection` and every later request goes on unsteered); the traceback goes to the run's stderr, as the
            # thread's default hook printed it, and the report's `channel` now counts it as `service errors` (2026-11-25)
            import sys
            import traceback
            print('mip-channel service: a message raised; this connection ends, its requests go on unsteered', file=sys.stderr, flush=True)
            traceback.print_exc()
            with self.lock:
                self.counts['service errors'] = self.counts.get('service errors', 0) + 1
        finally:
            conn.close()

    # ---- the decisions --------------------------------------------------------------------------------------------------------------
    def _lookup(self, s):
        if s is None:
            return None, None, None
        hit = self.ids.get(s['mip_id'])
        if hit is None:
            return None, None, None
        rollout, planner = hit
        return rollout, planner, self.answers.setdefault(id(rollout), _Answer())

    def _base(self, mip_id):
        """How many tokens the answer had when this request was posted: a request's text is the answer up to here plus the tokens the
        shim sent since. Taken at register, on the driver's thread just before the post, never when the reader reads the `open`: the
        reader can lag a whole request (open waits of 100-970 ms were measured, _lines; a third of the requests of the stored channel
        runs took under 0.5 s), and the driver may take the reply and grow rollout.out first; read then, the request was counted twice
        (2026-12-02, the suite on c553a21 under load: `at` 26 for 13; docs/failures.md S19). A mip_id never registered: 0."""
        with self.lock:
            return self.bases.get(mip_id, 0)

    def _ask(self, s, seq, n=None):
        with self.lock:
            self.counts['asks'] += 1
            rollout, planner, a = self._lookup(s)
            if rollout is None:
                return None
            if seq == 0:
                first = self.first.pop(s['mip_id'], None)
                plan = self._resume(rollout, a, s)
                if first is not None:
                    pre, item, n, phase = first
                    if plan is None and len(rollout.out) == n and rollout.phase == phase:
                        if pre is not None:
                            self._begin(rollout, a, pre, list(rollout.out), s, 0)
                        return pre
                    if item is not None:   # a value in progress goes first, or the text moved: the queued line waits, as before
                        rollout.steer_queue.insert(0, item)
                    if plan is not None:
                        return plan
                if plan is None and rollout.phase == 'think' and rollout.steer_queue:
                    plan = planner.pending()
                    if plan is not None:
                        self._begin(rollout, a, plan, list(rollout.out), s, 0)
                        return plan
                if plan is None and not rollout.out and rollout.phase == 'think':
                    plan = planner.at_start(rollout.row.get('question'))
                    if plan is not None:
                        self._begin(rollout, a, plan, [], s, 0)
                return plan
            new = s['new'] if n is None else s['new'][:n]
            phase = 'answer' if rollout.phase != 'think' or self.think_close in new else 'think'
            before = rollout.out[:s['base']]
        fast = getattr(planner, 'block_ask', None)
        if fast is not None and phase == 'think' and getattr(rollout.arm, 'syntax_soft', False):
            # --syntax-soft: inside a block the plan is the reader's, not the text's (no decode of the whole answer at every token)
            plan = fast(new[-1] if new else None)
            if plan is not None:
                return self._syntax_plan(s, plan)
        # the text and the plan are made outside the service's lock: an answer's worker computing a plan held every other answer's
        # reader work (a seq 0, a token's place in its plan) behind it, up to 200 ms with 8 answers in flight (preflight c8, 2026-11-25).
        # Nothing else changes this answer's plan meanwhile: the shim sends no token of this request until the plan comes.
        text = self.tok.decode(before + new)
        plan = planner.on_trigger(text, phase)
        if plan is not None and plan.kind == 'syntax step':
            return self._syntax_plan(s, plan)
        if plan is not None:
            with self.lock:
                self._begin(rollout, a, plan, before + new, s, seq)
        return plan

    def _syntax_plan(self, s, plan):
        """--syntax-soft: a block step's plan has no event and no DAG; it needs the step's candidates (`dist`), so a shim that sends no
        probabilities gets nothing (counted)."""
        with self.lock:
            if not s or not s.get('probs'):
                self.counts['syntax no dist'] = self.counts.get('syntax no dist', 0) + 1
                return None
            self.counts['syntax asks'] = self.counts.get('syntax asks', 0) + 1
        return plan

    def _did(self, m):
        with self.lock:
            ev = self.by_seq.get((m['slot'], m['seq']))
            kind = m.get('kind')
            self.counts[{'raise': 'raise_steps', 'force': 'force_steps', 'declined': 'declined'}.get(kind, 'declined')] += 1
            if ev is not None:
                ev.setdefault('kinds', []).append(kind)

    def _begin(self, rollout, a, plan, prefix, s, seq):
        """A plan starts after `prefix` (the answer's tokens up to the value); the event names the shim's slot and seq, so a plan
        the shim gave up waiting for (llama.log names it) is told from a value the model wrote itself."""
        if a.plan is not None:
            self._drop(a)   # a new plan replaces one not finished: the old one is counted dropped, not left open
        at = len(prefix)
        a.plan, a.at, a.node, a.prefix = plan, at, 0, list(prefix)
        if plan.kind == 'call skeleton':   # what a resume needs to spell the call's close by its own token
            a.skeleton_close = getattr(plan, 'close', None) or getattr(self, 'skeleton_close', (None, None))
        a.event = dict(kind='steered value', expr=plan.expr[:200], value=plan.value, what=plan.kind, at=at, done=False,
                       slot=s.get('slot'), seq=seq, soft=bool(plan.soft), mode=plan.mode)
        for k in ('dag_bias', 'back'):
            if getattr(plan, k):
                a.event[k] = getattr(plan, k)
        if plan.alts:
            a.event['alts'] = list(plan.alts)
        if plan.bias:
            a.event['bias_steps'] = len(plan.bias)
        a.rollout = rollout
        # a close offered at every line end and not taken is no touch: it is counted, and recorded only when taken (_finish)
        if plan.kind != 'close offer':
            rollout.events.append(a.event)
        self.by_seq[(s.get('slot'), seq)] = a.event
        self.counts['plans'] += 1
        self.counts['close_offers'] += plan.kind == 'close offer'
        if plan.dag is None:   # a bias alone: nothing to follow token by token or resume
            a.event['done'] = None
            a.loose = (plan, a.event)
            a.plan, a.event = None, None

    def _gate(self, s, plan):
        """A plan that needs what the shim did not declare (`caps` in `open`) is refused: its event marked, nothing sent."""
        if plan is None:
            return None
        caps = s.get('caps', set()) if s is not None else set()
        need = [c for c, on in (('bias', plan.bias), ('dag_bias', plan.dag_bias), ('back', plan.back),
                                ('block', plan.step_ban or plan.ask_next)) if on and c not in caps]
        if not need:
            return plan
        if plan.kind == 'syntax step':   # no event of its own: counted, nothing sent
            with self.lock:
                self.counts['refused'] += 1
                self.counts['syntax refused (no block cap)'] = self.counts.get('syntax refused (no block cap)', 0) + 1
            return None
        with self.lock:
            _, _, a = self._lookup(s)
            if a is not None and a.plan is plan and a.event is not None:
                a.event['refused'] = need
                a.plan, a.event = None, None
            elif a is not None and a.loose[0] is plan:
                a.loose[1]['refused'] = need
            self.counts['refused'] += 1
        return None

    def _dist(self, s, plan, top):
        """S1: the distribution of the step the plan acts on, recorded on the plan's event; the planner may change its plan after
        seeing it (Planner.on_dist)."""
        with self.lock:
            self.counts['dists'] += 1
            rollout, planner, a = self._lookup(s)
            if rollout is None or plan is None:
                return plan
        if plan.kind == 'syntax step':   # --syntax-soft: the reader decides the step's bans (Planner.on_dist -> SoftReader.decide)
            return planner.on_dist(plan, [(int(t), float(p)) for t, p in top])
        with self.lock:
            top = [(int(t), float(p)) for t, p in top]
            ours = a.plan is plan and a.event is not None
            if ours and plan.dag is not None and 'dist_rank' not in a.event:   # the value's first step; a resume keeps the first
                first = set(plan.dag.allowed(0))
                ranks = [i for i, (t, _) in enumerate(top) if t in first]
                a.event['dist_rank'] = ranks[0] + 1 if ranks else None
                a.event['dist_p'] = top[ranks[0]][1] if ranks else 0.0
                a.event['dist_p_allowed'] = sum(top[i][1] for i in ranks)
                a.event['dist_top'] = [[t, round(p, 6)] for t, p in top]
        hook = getattr(planner, 'on_dist', None)   # outside the lock, as the plan itself (_ask)
        new = hook(plan, top) if hook is not None else plan
        with self.lock:
            ours = a.plan is plan and a.event is not None
            if new is plan:
                if ours and getattr(planner, 'steer_needed', False):
                    a.event.setdefault('needed', True)   # --steer-needed: the model's first choice is not the value's first token
                return plan
            if new is not None and getattr(new, 'free', False) and ours:
                # --steer-needed (I8): record-only measurement; the plan is still applied unchanged so T > 0 never samples a wrong first digit
                a.plan = new
                a.event.setdefault('needed', False)
                self.counts['not needed'] = self.counts.get('not needed', 0) + 1
                return new
            # a bias alone is kept in `loose`, not `plan`: it is ours too (review 2026-11-25: its withholding was not marked and a
            # plan replacing it was sent as nothing)
            loose = not ours and a.loose[0] is plan and a.loose[1] is not None
            event = a.event if ours else a.loose[1] if loose else None
            seq = event.get('seq') if event is not None else None
            if event is not None:
                event['withheld'] = True
            if ours:
                a.plan, a.event = None, None
            if loose:
                a.loose = (None, None)
            self.counts['withheld'] += 1
            if new is not None and event is not None:   # another plan at the same place
                self._begin(rollout, a, new, a.prefix, s, seq)
                return new
            return None

    def _resume(self, rollout, a, s=None):
        """The rest of a plan a previous request of this answer ended inside, read against the answer's own text. A close offer is
        never carried over: a `</think>` the driver put (a loop close) is not the model taking it, and the next line end offers again."""
        if a.plan is None:
            return None
        if a.plan.kind == 'close offer':
            self._drop(a)
            return None
        # a fence's plan goes on past its own backticks: the driver reads `` ``` `` as a block opening (phase `peek`, waiting for the
        # language) and ends the request there; the plan's `python\n` is that language (the smoke of 2026-11-23 lost it and the model
        # wrote `</think>` instead)
        fence = a.plan.kind == 'fence open' and rollout.phase == 'peek'
        if (rollout.phase != 'think' and not fence) or len(rollout.out) < a.at or rollout.out[:a.at] != a.prefix:
            self._drop(a)   # the driver cut or closed the text since: the value's place is gone, never steer it elsewhere
            return None
        written = self.tok.decode(rollout.out[a.at:])
        if a.plan.kind == 'call skeleton':   # TL6: the rest of every choice, the call's close spelled by its own token (call_skeleton)
            return self._resume_skeleton(rollout, a, written, s)
        if a.plan.alts:   # several spellings (--repetend, a tracker value): the rest of each one the text so far begins
            return self._resume_alts(rollout, a, written)
        full = a.plan.text
        if written.startswith(full):
            self._finish(a)
            return None
        if not full.startswith(written):
            self._drop(a)
            return None
        rest = full[len(written):]
        dag = ValueDag.build(rest, self.pieces)
        if dag is None:
            self._drop(a)
            return None
        a.node = 0
        a.plan = Plan(rest, dag, a.plan.kind, a.plan.after_ban, a.plan.expr, a.plan.value,   # a value begun is no longer soft
                      dag_bias=a.plan.dag_bias, mode=a.plan.mode)
        # the rest starts here: the next resume checks the text up to here (review 2026-11-25: the prefix was left at the first
        # request's place, so a value cut across three requests was dropped at its second resume)
        a.at, a.prefix = len(rollout.out), list(rollout.out)
        if s is not None and a.event is not None:   # the shim reports the rest's steps under this request's seq 0
            self.by_seq[(s.get('slot'), 0)] = a.event
        return a.plan

    def _resume_skeleton(self, rollout, a, written, s=None):
        from tools.igc.call_skeleton import build_plan
        texts = a.plan.alts or (a.plan.text,)
        if any(written.startswith(x) for x in texts):
            self._finish(a)
            return None
        rests = [x[len(written):] for x in texts if x.startswith(written)]
        spec = getattr(a, 'skeleton_close', (None, None))
        plan = build_plan(rests, self.pieces, *spec) if rests else None
        if plan is None:
            self._drop(a)
            return None
        a.node, a.plan = 0, plan
        a.at, a.prefix = len(rollout.out), list(rollout.out)
        if s is not None and a.event is not None:
            self.by_seq[(s.get('slot'), 0)] = a.event
        return a.plan

    def _resume_alts(self, rollout, a, written):
        if any(written.startswith(x) for x in a.plan.alts):
            self._finish(a)
            return None
        rests = [x[len(written):] for x in a.plan.alts if x.startswith(written)]
        dag, kept = ValueDag.build_many(rests, self.pieces)
        if dag is None:
            self._drop(a)
            return None
        a.node = 0
        a.plan = Plan(kept[0], dag, a.plan.kind, a.plan.after_ban, a.plan.expr, a.plan.value, dag_bias=a.plan.dag_bias,
                      alts=kept if len(kept) > 1 else (), mode=a.plan.mode)
        a.at, a.prefix = len(rollout.out), list(rollout.out)
        return a.plan

    def _advance(self, s, token):
        with self.lock:
            rollout, _, a = self._lookup(s)
            if a is None or a.plan is None:
                return
            nxt = a.plan.dag.step(a.node, token)
            if nxt is not None and a.event is not None and a.plan.kind == 'call skeleton':   # TL6: the call's tokens software forced
                a.event['steps'] = a.event.get('steps', 0) + 1
            if nxt is None and (a.node in a.plan.soft or a.plan.dag_bias):   # a boost (dag_bias) never binds: the model's own path
                self._decline(a)   # a soft plan: the model wrote a word, not a number; nothing was steered
            elif nxt is None:
                self._drop(a)
            elif nxt == a.plan.dag.end:
                self._finish(a)
            else:
                a.node = nxt

    def _finish(self, a):
        if a.event is not None:
            a.event['done'] = True
            if a.event.get('what') == 'close offer':
                a.event['kind'] = 'steered close'
                a.rollout.events.append(a.event)
                self.counts['closes_taken'] += 1
        a.plan, a.event = None, None
        self.counts['steered'] += 1

    def _decline(self, a):
        if a.event is not None:
            a.event['declined'] = True
        a.plan, a.event = None, None
        self.counts['declined'] += 1

    def _drop(self, a):
        if a.event is not None:
            a.event['dropped'] = True
            a.event['dropped_node'] = a.node
        a.plan, a.event = None, None
        self.counts['dropped'] += 1

    # ---- the engine's signals (tools/igc/channel_signals.py; 2026-11-25): stored and counted, never acted on ------------------------
    def _signals_open(self, s):
        with self.lock:
            rollout, _, _ = self._lookup(s)
            if rollout is not None:
                self.signals.open(id(rollout), s)

    def _watch_for(self, s):
        """The watched ids to send this shim, or [] (counted refused when the shim cannot take them). The shim keeps ONE list per
        connection and each `watch` replaces it (third_party/llama.cpp/mip-channel.patch, `c.watch.clear()`), so the list sent is the
        union of every answer's detectors' ids on this service, not this answer's alone: an answer whose detectors watch fewer ids
        (a row with no tools) must not take away another answer's in flight (integration gate, tool-open-bias, 2026-12-02)."""
        from tools.igc.channel_signals import WATCH_MOST   # the shim's own cap (256)
        with self.lock:
            ids = set(self.signals.watch)
            for stream in self.streams.values():
                for d in stream.detectors:
                    ids |= set(getattr(d, 'watch', ()) or ())
            if not ids:
                return []
            if 'watch' not in s.get('caps', ()):
                self.signals.counts['watch refused (not in caps)'] += 1
                return []
            self.signals.counts['watch sent'] += 1
            if len(ids) > WATCH_MOST:
                self.signals.counts['watch truncated (ids past the shim\'s cap dropped)'] += 1
            return sorted(ids)[:WATCH_MOST]

    def _signals_tok(self, s, m):
        if len(m) <= 3:   # t, slot, id: no signal on this token
            return None
        with self.lock:
            rollout, _, _ = self._lookup(s)
            if rollout is None:
                return None
            return self.signals.tok(id(rollout), s['base'] + len(s['new']) - 1, m)

    def _signals_other(self, s, m):
        with self.lock:
            rollout, _, a = self._lookup(s)
            if rollout is None:
                return
            if m['t'] == 'cand':
                ours = a.plan is not None and a.event is not None and a.event.get('seq') == m.get('seq')
                self.signals.cand(id(rollout), s['base'] + len(s['new']), m, a.event if ours else None)
            else:
                self.signals.draft(id(rollout), s['base'], m)

    # ---- S2: detectors on the stream (tools/igc/stream_detect.py) -----------------------------------------------------------------
    def enable_streams(self, factory, act=False, acting=()):
        """--stream-detect: every answer's tokens also feed a stream_detect.Stream made by factory(rollout); its findings go through
        the answer's Arbiter (S9). act False: counted only (the arbiter's action is taken and discarded, `not applied`); act True
        (--stream-act): the action waits in take_action for the driver, which applies it (a cut needs a request). `acting`: the
        detectors whose actions the driver applies though act is False (--closed-equation, --algorithm-track: readers with a flag of
        their own; the loop detectors stay counted only). The streams run on each answer's worker (_AnswerWorker), each token with the
        plan state it had when the reader got it (plan_state, what the arbiter reads), so a finding is decided as before."""
        self.stream_factory, self.stream_act, self.acting = factory, act, set(acting)

    # ---- each answer's worker -----------------------------------------------------------------------------------------------------
    def _worker_of(self, s):
        """The worker of the answer a slot belongs to (made at its first use), or None for a slot of no registered answer."""
        with self.lock:
            rollout, _, _ = self._lookup(s)
            if rollout is None:
                return None
            w = self.workers.get(id(rollout))
            if w is None:
                w = self.workers[id(rollout)] = _AnswerWorker(self)
            return w

    def _stream_enqueue_open(self, s):
        w = self._worker_of(s)
        if w is None:
            return
        with self.lock:
            rollout, _, _ = self._lookup(s)
            # --turn-anchor (PY4f-tc): the answer turn's start, so the stream's answer window starts where the driver's does
            anchor = rollout.answer_anchor() if getattr(getattr(rollout, 'arm', None), 'turn_anchor', False) \
                and getattr(rollout, 'phase', None) == 'answer' else None
            anchor = anchor if anchor is not None and anchor <= s['base'] else None
            item = ('open', rollout, list(rollout.out[:s['base']]), getattr(rollout, 'loop_floor', 0), set(s.get('sig', ())), anchor)
            key = id(rollout)
            if key not in self.streams:   # made here (cheap), so _watch_for sees its detectors' watch ids at this open; fed on the worker
                from tools.igc.stream_detect import Arbiter
                self.streams[key], self.arbiters[key] = self.stream_factory(rollout), Arbiter()
        w.put(item)

    def _stream_enqueue_tok(self, s, token, sig=None):
        w = self._worker_of(s)
        if w is None:
            return
        from tools.igc.stream_detect import plan_state
        with self.lock:
            rollout, _, a = self._lookup(s)
            item = ('tok', rollout, token, plan_state(a, rollout), sig)
        w.put(item)

    def _sync(self, rollout=None):
        """Wait for one answer's worker (or every worker) to reach what was queued before this call; a bound that ran out is counted."""
        with self.lock:
            ws = [self.workers.get(id(rollout))] if rollout is not None else list(self.workers.values())
        for w in ws:
            if w is not None and not w.sync():
                with self.lock:
                    self.counts['stream sync late'] = self.counts.get('stream sync late', 0) + 1

    def _stream_open(self, rollout, tokens, floor, sig=(), anchor=None):
        key = id(rollout)
        if key not in self.streams:
            from tools.igc.stream_detect import Arbiter
            self.streams[key], self.arbiters[key] = self.stream_factory(rollout), Arbiter()
        stream, arb = self.streams[key], self.arbiters[key]
        was = stream.rebuilds
        if hasattr(stream, 'set_signals'):
            stream.set_signals(sig)   # the signals this request's engine gives: a detector that needs another is off
        if anchor is not None:
            stream.open(tokens, floor=floor, anchor=anchor)
        else:
            stream.open(tokens, floor=floor)
        if stream.rebuilds != was:   # the driver cut or closed the text since: an action placed in the old text is void
            for act in (arb.pending, arb.deferred):
                if act is not None:
                    arb.counts[(act.by, 'void', 'the driver changed the text first')] += 1
            arb.pending = arb.deferred = None

    def _stream_tok(self, rollout, token, state, sig=None):
        if id(rollout) not in self.streams:
            return
        stream, arb = self.streams[id(rollout)], self.arbiters[id(rollout)]
        found = stream.push(token, sig) if sig is not None else stream.push(token)
        if arb.deferred is not None:
            arb.release(state, len(stream.tokens) - 1, stream.tokens[-8:])
        if found:
            arb.decide(found, state, stream.tokens[-8:])
        if not self.stream_act and arb.pending is not None and arb.pending.by not in self.acting:
            act = arb.take()
            arb.counts[(act.by, 'not applied', 'read-only run')] += 1
        if not self.stream_act and self.acting and arb.deferred is not None and arb.deferred.by not in self.acting:
            # a counted-only finding waiting for a plan's end would hold back the acting readers' findings: dropped here
            arb.counts[(arb.deferred.by, 'not applied', 'read-only run')] += 1
            arb.deferred = None

    def take_action(self, rollout):
        """--stream-act: the action a stream detector asked for on this answer, or None (the driver calls it as each reply returns,
        after the answer's worker has read every token the shim sent before the call)."""
        self._sync(rollout)
        w = self.workers.get(id(rollout))
        if w is None:
            return None
        with w.lock:
            arb = self.arbiters.get(id(rollout))
            return arb.take() if arb is not None else None

    def stream_stats(self, sync=True):
        """Per detector: held (windows where its condition held), fires; per arbiter verdict; summed over the answers. sync=False:
        what the workers have read so far, with no wait (a run's partial report must not add `stream sync late` to the counts)."""
        from collections import Counter
        if sync:
            self._sync()
        held, fires, verdicts, unified, rebuilds = Counter(), Counter(), Counter(), Counter(), 0
        readers, off = {}, {}
        with self.lock:
            items = [(k, self.workers.get(k)) for k in list(self.streams)]
        for key, w in items:
            lock = w.lock if w is not None else threading.Lock()
            with lock:
                x = self.streams[key].stats()
                held.update(x['held'])
                fires.update(x['fires'])
                unified.update(x.get('unified', {}))
                rebuilds += x['rebuilds']
                for name, c in x.get('readers', {}).items():
                    readers.setdefault(name, Counter()).update(c)
                for name, why in x.get('off', {}).items():
                    off.setdefault(name, Counter())[why] += 1
                verdicts.update(self.arbiters[key].stats())
        out = dict(answers=len(items), held=dict(held), fires=dict(fires), verdicts=dict(verdicts), rebuilds=rebuilds,
                   act=self.stream_act)
        if unified:
            out['unified'] = dict(unified)
        if readers:
            out['readers'] = {k: dict(v) for k, v in sorted(readers.items())}
        if off:   # detectors skipped for want of a signal: name -> {reason: answers}
            out['off'] = {k: dict(v) for k, v in sorted(off.items())}
        return out
