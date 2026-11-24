"""mip_channel.py: the MIP service the llama.cpp shim streams every token to (token channel design, 2026-11-12).

One loopback socket per server; one JSON object a line. On connect the service sends
`{"t":"hello","triggers":[ids],"think_close":id,"number_start":[ids]}` (number_start: the tokens that start a number, for soft plans).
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
"""
import json
import socket
import threading

from tools.igc.mip_planner import Plan
from tools.igc.token_trie import ValueDag


class _Answer:
    """What the service keeps for one answer across its requests: the plan being steered and where it started."""
    def __init__(self):
        self.plan, self.at, self.node, self.event = None, 0, 0, None
        self.prefix = []   # the answer's tokens before the value: a resume needs them unchanged


class ChannelService:
    def __init__(self, triggers, think_close, pieces, tokenizer, host='127.0.0.1', port=0, number_start=()):
        self.triggers, self.think_close = sorted(set(triggers)), think_close
        self.number_start = sorted(set(number_start))
        self.pieces, self.tok = pieces, tokenizer
        self.host, self.port = host, port
        self.lock = threading.Lock()
        self.ids = {}       # mip_id -> (rollout, planner)
        self.answers = {}   # id(rollout) -> _Answer
        self.counts = dict(asks=0, plans=0, steered=0, dropped=0, declined=0)
        self.server = None
        self.conns = []     # live connections: stop() closes them, as a service that dies does
        self.stream_factory, self.stream_act = None, False   # --stream-detect: see enable_streams
        self.streams, self.arbiters = {}, {}                 # id(rollout) -> stream_detect.Stream, stream_detect.Arbiter

    # ---- the driver's side ----------------------------------------------------------------------------------------------------------
    def register(self, mip_id, rollout, planner):
        with self.lock:
            self.ids[mip_id] = (rollout, planner)
            self.answers.setdefault(id(rollout), _Answer())

    def stats(self):
        with self.lock:
            return dict(self.counts)

    def start(self):
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind((self.host, self.port))
        self.server.listen(4)
        self.port = self.server.getsockname()[1]
        threading.Thread(target=self._accept, daemon=True).start()
        return self.port

    def stop(self):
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
        f = conn.makefile('rw', encoding='utf-8', newline='\n')
        out_lock = threading.Lock()

        def send(m):
            with out_lock:
                f.write(json.dumps(m, separators=(',', ':')) + '\n')
                f.flush()
        send(dict(t='hello', triggers=self.triggers, think_close=self.think_close, number_start=self.number_start))
        slots = {}   # slot -> {'mip_id', 'new': [tokens]}
        try:
            for line in f:
                m = json.loads(line)
                t = m.get('t')
                if t == 'open':
                    slots[m['slot']] = dict(mip_id=m['mip_id'], slot=m['slot'], new=[], base=self._base(m['mip_id']))
                    if self.stream_factory is not None:
                        self._stream_open(slots[m['slot']])
                elif t == 'tok':
                    s = slots.get(m['slot'])
                    if s is not None:
                        s['new'].append(m['id'])
                        self._advance(s, m['id'])
                        if self.stream_factory is not None:
                            self._stream_tok(s, m['id'])
                elif t == 'ask':
                    plan = self._ask(slots.get(m['slot']), m['seq'])
                    send(dict(t='plan', slot=m['slot'], seq=m['seq'], dag=plan.dag.to_json() if plan else None,
                              after_ban=plan.after_ban if plan else [], soft=list(plan.soft) if plan else []))
        except (OSError, ValueError):
            pass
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
        """How many tokens the answer had when this request opened: the driver may take the reply (and grow rollout.out) before the
        service reads the request's last ask, so a request's text is the answer up to here plus the tokens the shim sent since."""
        with self.lock:
            hit = self.ids.get(mip_id)
            return len(hit[0].out) if hit else 0

    def _ask(self, s, seq):
        with self.lock:
            self.counts['asks'] += 1
            rollout, planner, a = self._lookup(s)
            if rollout is None:
                return None
            if seq == 0:
                plan = self._resume(rollout, a)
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
            new = s['new']
            phase = 'answer' if rollout.phase != 'think' or self.think_close in new else 'think'
            before = rollout.out[:s['base']]
            text = self.tok.decode(before + new)
            plan = planner.on_trigger(text, phase)
            if plan is not None:
                self._begin(rollout, a, plan, before + new, s, seq)
            return plan

    def _begin(self, rollout, a, plan, prefix, s, seq):
        """A plan starts after `prefix` (the answer's tokens up to the value); the event names the shim's slot and seq, so a plan
        the shim gave up waiting for (llama.log names it) is told from a value the model wrote itself."""
        if a.plan is not None:
            self._drop(a)   # a new plan replaces one not finished: the old one is counted dropped, not left open
        at = len(prefix)
        a.plan, a.at, a.node, a.prefix = plan, at, 0, list(prefix)
        a.event = dict(kind='steered value', expr=plan.expr[:200], value=plan.value, what=plan.kind, at=at, done=False,
                       slot=s.get('slot'), seq=seq, soft=bool(plan.soft))
        rollout.events.append(a.event)
        self.counts['plans'] += 1

    def _resume(self, rollout, a):
        """The rest of a plan a previous request of this answer ended inside, read against the answer's own text."""
        if a.plan is None:
            return None
        # a fence's plan goes on past its own backticks: the driver reads `` ``` `` as a block opening (phase `peek`, waiting for the
        # language) and ends the request there; the plan's `python\n` is that language (the smoke of 2026-11-23 lost it and the model
        # wrote `</think>` instead)
        fence = a.plan.kind == 'fence open' and rollout.phase == 'peek'
        if (rollout.phase != 'think' and not fence) or len(rollout.out) < a.at or rollout.out[:a.at] != a.prefix:
            self._drop(a)   # the driver cut or closed the text since: the value's place is gone, never steer it elsewhere
            return None
        written = self.tok.decode(rollout.out[a.at:])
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
        a.plan = Plan(rest, dag, a.plan.kind, a.plan.after_ban, a.plan.expr, a.plan.value)   # a value begun is no longer soft
        a.at = len(rollout.out)
        return a.plan

    def _advance(self, s, token):
        with self.lock:
            rollout, _, a = self._lookup(s)
            if a is None or a.plan is None:
                return
            nxt = a.plan.dag.step(a.node, token)
            if nxt is None and a.node in a.plan.soft:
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
        a.plan, a.event = None, None
        self.counts['dropped'] += 1

    # ---- S2: detectors on the stream (tools/igc/stream_detect.py) -----------------------------------------------------------------
    def enable_streams(self, factory, act=False):
        """--stream-detect: every answer's tokens also feed a stream_detect.Stream made by factory(rollout); its findings go through
        the answer's Arbiter (S9). act False: counted only (the arbiter's action is taken and discarded, `not applied`); act True
        (--stream-act): the action waits in take_action for the driver, which applies it (a cut needs a request)."""
        self.stream_factory, self.stream_act = factory, act

    def _stream_open(self, s):
        with self.lock:
            rollout, _, a = self._lookup(s)
            if rollout is None:
                return
            key = id(rollout)
            if key not in self.streams:
                from tools.igc.stream_detect import Arbiter
                self.streams[key], self.arbiters[key] = self.stream_factory(rollout), Arbiter()
            stream, arb = self.streams[key], self.arbiters[key]
            was = stream.rebuilds
            stream.open(rollout.out[:s['base']], floor=getattr(rollout, 'loop_floor', 0))
            if stream.rebuilds != was:   # the driver cut or closed the text since: an action placed in the old text is void
                for act in (arb.pending, arb.deferred):
                    if act is not None:
                        arb.counts[(act.by, 'void', 'the driver changed the text first')] += 1
                arb.pending = arb.deferred = None

    def _stream_tok(self, s, token):
        with self.lock:
            rollout, _, a = self._lookup(s)
            if rollout is None or id(rollout) not in self.streams:
                return
            from tools.igc.stream_detect import plan_state
            stream, arb = self.streams[id(rollout)], self.arbiters[id(rollout)]
            found = stream.push(token)
            state = plan_state(a, rollout)
            if arb.deferred is not None:
                arb.release(state, len(stream.tokens) - 1, stream.tokens[-8:])
            if found:
                arb.decide(found, state, stream.tokens[-8:])
            if not self.stream_act and arb.pending is not None:
                act = arb.take()
                arb.counts[(act.by, 'not applied', 'read-only run')] += 1

    def take_action(self, rollout):
        """--stream-act: the action a stream detector asked for on this answer, or None (the driver calls it as each reply returns)."""
        with self.lock:
            arb = self.arbiters.get(id(rollout))
            return arb.take() if arb is not None else None

    def stream_stats(self):
        """Per detector: held (windows where its condition held), fires; per arbiter verdict; summed over the answers."""
        from collections import Counter
        with self.lock:
            held, fires, verdicts, unified, rebuilds = Counter(), Counter(), Counter(), Counter(), 0
            for st in self.streams.values():
                x = st.stats()
                held.update(x['held'])
                fires.update(x['fires'])
                unified.update(x.get('unified', {}))
                rebuilds += x['rebuilds']
            for arb in self.arbiters.values():
                verdicts.update(arb.stats())
            out = dict(answers=len(self.streams), held=dict(held), fires=dict(fires), verdicts=dict(verdicts), rebuilds=rebuilds,
                       act=self.stream_act)
            if unified:
                out['unified'] = dict(unified)
            return out
