"""channel_mux.py: one llama-server's MIP channel shared by several tir4b runs at once (Colab session 3, the developer's decision of
2026-11-27: the arms run concurrently on one llama-server, to fill its slots and cut the session's wall time).

  python -m tools.igc.channel_mux --listen 127.0.0.1:8095 --arm control=8101 --arm convention=8102 ...

Why it is needed: the server's shim (third_party/llama.cpp/mip-channel.patch) keeps ONE connection to ONE service (MIP_CHANNEL is one
host:port), and each tir4b run holds its own service (mip_channel.ChannelService, `--channel-port`). The patch is unchanged (Gate 1
passed it; a change would mean Gate 1 and a build again), so the sharing is done here, between the shim and the runs' services:

- each run sends its requests with `--channel-tag TAG` (tir4b), so every `open`'s mip_id begins `TAG/`; the mux maps the request's
  slot (the shim's `next_slot++`: unique per request for the server's life) to that run's service and forwards every message of the
  slot to it, in order (one writer thread per service: a slow service never holds another run's messages);
- the services' messages go back to the shim as they are (`plan` carries the slot; the slots of different runs never meet);
- `hello`: the shim has one trigger set, so the mux sends the union of the runs' triggers (and re-sends it when a run's service
  joins later: the shim's reader takes a new hello at any time and replaces its set). `think_close` and `number_start` come from the
  tokenizer and must be the same in every run; a run whose hello differs there is counted `hello mismatch` and its requests are
  served unsteered (answered locally, below), never steered with another run's ids;
- an `ask` (seq >= 1) after a token that is a trigger in the union but not in the request's own run (the stack's tracker triggers
  are in `best` only) is answered here at once with an empty plan (`dag` null, no `bias` key: the shim's state is as if it had not
  asked) and its `dist` and `cand` are dropped, so each service sees exactly the asks its own trigger set makes. The only change for
  that run is one loopback round trip at such a token (counted `local asks`); no token changes (an empty plan steers nothing);
- `watch` (the fence ids whose probabilities the shim records): the shim keeps one list, so the mux sends the union and each `tok`'s
  `w` is cut to the ids the request's own run watches;
- a request with no tag, or a tag no run has, is served unsteered: its asks answered with an empty plan, its other messages dropped
  (counted `unrouted opens`).

Nothing here computes or steers: it only routes. stats() -> dict; written by the concurrent launcher (scripts/colab/run_concurrent.py).
"""
import argparse
import json
import queue
import socket
import sys
import threading
import time

CONNECT_TRY_S = 0.2   # one try to reach a run's service when the shim connects: the shim waits 500 ms for its hello (the patch)
REJOIN_S = 0.5        # how often a run whose service was not up yet is tried again (its tir4b starts its service before its first post)
OPEN_WAIT_S = 10.0    # an `open` of a run not connected yet waits this long for its service (it posted, so its service is up)


def _lines(sock):
    """The socket's lines (one JSON object each), as text without the newline."""
    buf = b''
    while True:
        try:
            chunk = sock.recv(65536)
        except OSError:
            return
        if not chunk:
            return
        buf += chunk
        while True:
            at = buf.find(b'\n')
            if at < 0:
                break
            line, buf = buf[:at], buf[at + 1:]
            if line.strip():
                yield line.decode('utf-8')


class _Arm:
    """One run's service, as one shim connection sees it."""
    def __init__(self, tag, host, port):
        self.tag, self.host, self.port = tag, host, port
        self.sock, self.hello, self.watch = None, None, None
        self.triggers = frozenset()
        self.out = queue.Queue()
        self.ready = threading.Event()
        self.bad = False   # its hello differs from the others in think_close or number_start


class _Session:
    """One shim connection: its own connection to every run's service (as a ChannelService serves each connection apart)."""
    def __init__(self, mux, shim):
        self.mux, self.shim = mux, shim
        self.shim_lock = threading.Lock()
        self.arms = {t: _Arm(t, h, p) for t, (h, p) in mux.arms.items()}
        self.slot_arm, self.last_tok, self.local = {}, {}, {}   # slot -> arm (None: unrouted); slot -> last token; slot -> {seq}
        self.lock = threading.Lock()   # the union below
        self.sent_hello, self.sent_watch = None, None
        self.base = None               # (think_close, number_start) of the first hello: every run must match it
        self.closed = threading.Event()

    # ---- to the shim ------------------------------------------------------------------------------------------------------------
    def to_shim(self, text):
        with self.shim_lock:
            try:
                self.shim.sendall(text.encode('utf-8') + b'\n')
            except OSError:
                self.closed.set()

    def send_union(self):
        """The hello (and the watch list) the shim must hold now: the union of every connected run's; sent only when it changed."""
        with self.lock:
            good = [a for a in self.arms.values() if a.hello is not None and not a.bad]
            if self.base is None and not good:
                return
            trig = sorted(set().union(*(a.triggers for a in good))) if good else []
            think_close, number_start = self.base if self.base else (None, [])
            hello = dict(t='hello', triggers=trig, think_close=think_close, number_start=number_start)
            watch = sorted(set().union(*(set(a.watch) for a in good if a.watch))) if any(a.watch for a in good) else None
            send_h = hello != self.sent_hello
            send_w = watch is not None and watch != self.sent_watch
            if send_h:
                self.sent_hello = hello
                self.mux.count('hellos sent')
            if send_w:
                self.sent_watch = watch
        if send_h:
            self.to_shim(json.dumps(hello, separators=(',', ':')))
        if send_w:
            self.to_shim(json.dumps(dict(t='watch', ids=watch), separators=(',', ':')))

    # ---- the runs' services -----------------------------------------------------------------------------------------------------
    def connect(self, arm, timeout):
        if arm.sock is not None:
            return True
        try:
            s = socket.create_connection((arm.host, arm.port), timeout=timeout)
        except OSError:
            return False
        s.settimeout(None)
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        arm.sock = s
        threading.Thread(target=self.read_arm, args=(arm,), daemon=True).start()
        threading.Thread(target=self.write_arm, args=(arm,), daemon=True).start()
        return arm.ready.wait(5.0)

    def read_arm(self, arm):
        for line in _lines(arm.sock):
            try:
                m = json.loads(line)
            except ValueError:
                continue
            t = m.get('t')
            if t == 'hello':
                key = (m.get('think_close'), sorted(m.get('number_start') or ()))
                with self.lock:
                    if self.base is None:
                        self.base = key
                    arm.bad = key != self.base
                    arm.triggers = frozenset(int(x) for x in m.get('triggers') or ())
                    arm.hello = m
                if arm.bad:
                    self.mux.count('hello mismatch')
                arm.ready.set()
                self.send_union()
            elif t == 'watch':
                arm.watch = [int(x) for x in m.get('ids') or ()]
                self.send_union()
            else:
                self.to_shim(line)
        arm.ready.set()

    def write_arm(self, arm):
        while True:
            line = arm.out.get()
            if line is None:
                return
            try:
                arm.sock.sendall(line.encode('utf-8') + b'\n')
            except OSError:
                return

    def rejoin(self):
        while not self.closed.is_set():
            missing = [a for a in self.arms.values() if a.sock is None]
            if not missing:
                return
            for a in missing:
                self.connect(a, CONNECT_TRY_S)
            self.closed.wait(REJOIN_S)

    # ---- from the shim ----------------------------------------------------------------------------------------------------------
    def empty_plan(self, slot, seq):
        with self.lock:
            self.local.setdefault(slot, set()).add(seq)
        self.to_shim(json.dumps(dict(t='plan', slot=slot, seq=seq, dag=None, after_ban=[], soft=[]), separators=(',', ':')))

    def serve(self):
        for a in self.arms.values():   # every run whose service is up now; the shim waits 500 ms for the hello
            self.connect(a, CONNECT_TRY_S)
        self.send_union()
        if self.sent_hello is None:    # no run's service is up yet: an empty hello, replaced when the first joins
            self.to_shim(json.dumps(dict(t='hello', triggers=[], think_close=None, number_start=[]), separators=(',', ':')))
        threading.Thread(target=self.rejoin, daemon=True).start()
        try:
            for line in _lines(self.shim):
                try:
                    m = json.loads(line)
                except ValueError:
                    continue
                self.route(m, line)
        finally:
            self.closed.set()
            for a in self.arms.values():
                a.out.put(None)
                if a.sock is not None:
                    try:
                        a.sock.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
                    a.sock.close()

    def route(self, m, line):
        t, slot = m.get('t'), m.get('slot')
        if t == 'open':
            mip_id = str(m.get('mip_id') or '')
            tag = mip_id.split('/', 1)[0] if '/' in mip_id else None
            arm = self.arms.get(tag)
            if arm is not None and arm.sock is None:
                self.connect(arm, OPEN_WAIT_S)
            if arm is not None and (arm.sock is None or arm.bad):
                arm = None
            self.slot_arm[slot] = arm
            if arm is None:
                self.mux.count('unrouted opens')
                return
            self.mux.count(f'{arm.tag} opens')
            arm.out.put(line)
            return
        if slot not in self.slot_arm:
            if t == 'ask':
                self.empty_plan(slot, m.get('seq'))
            return
        arm = self.slot_arm[slot]
        if t == 'tok':
            self.last_tok[slot] = m.get('id')
            if arm is None:
                return
            if 'w' in m and arm.watch is not None and self.sent_watch is not None and arm.watch != self.sent_watch:
                own = set(arm.watch)
                m['w'] = [x for x in m['w'] if x and x[0] in own]
                line = json.dumps(m, separators=(',', ':'))
            arm.out.put(line)
        elif t == 'ask':
            seq = m.get('seq')
            if arm is None or (seq != 0 and self.last_tok.get(slot) not in arm.triggers):
                self.empty_plan(slot, seq)
                self.mux.count('local asks' if arm is not None else 'unrouted asks')
                return
            self.mux.count(f'{arm.tag} asks')
            arm.out.put(line)
        elif t in ('dist', 'cand'):
            with self.lock:
                local = m.get('seq') in self.local.get(slot, ())
            if arm is None or local:
                return
            arm.out.put(line)
        elif arm is not None:   # draft, and anything newer: the run's own
            arm.out.put(line)


class ChannelMux:
    def __init__(self, arms, host='127.0.0.1', port=0):
        """arms: {tag: port} or {tag: (host, port)} of each run's ChannelService."""
        self.arms = {t: (v if isinstance(v, tuple) else ('127.0.0.1', int(v))) for t, v in arms.items()}
        if any('/' in t or not t for t in self.arms):
            raise ValueError('a tag is a non-empty word without `/`')
        self.host, self.port = host, port
        self.counts, self.clock = {}, threading.Lock()
        self.server, self.sessions = None, []

    def count(self, k, n=1):
        with self.clock:
            self.counts[k] = self.counts.get(k, 0) + n

    def stats(self):
        with self.clock:
            return dict(sorted(self.counts.items()))

    def start(self):
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind((self.host, self.port))
        self.server.listen(16)
        self.port = self.server.getsockname()[1]
        threading.Thread(target=self._accept, daemon=True).start()
        return self.port

    def _accept(self):
        while True:
            try:
                conn, _ = self.server.accept()
            except OSError:
                return
            conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self.count('shim connections')
            s = _Session(self, conn)
            self.sessions.append(s)
            threading.Thread(target=s.serve, daemon=True).start()

    def stop(self):
        if self.server is not None:
            try:
                self.server.close()
            except OSError:
                pass
        for s in self.sessions:
            try:
                s.shim.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            s.shim.close()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--listen', default='127.0.0.1:8095', help='host:port the server reaches (its MIP_CHANNEL)')
    ap.add_argument('--arm', action='append', default=[], metavar='TAG=PORT', help="a run's tag and its service's port")
    ap.add_argument('--stats', default='', help='write the counts here (JSON) every 30 s and at the end')
    a = ap.parse_args(argv)
    host, port = a.listen.rsplit(':', 1)
    arms = dict(x.split('=', 1) for x in a.arm)
    mux = ChannelMux(arms, host, int(port))
    mux.start()
    print(f'channel_mux: listening on {host}:{mux.port} for {sorted(arms)}', flush=True)
    try:
        while True:
            time.sleep(30)
            if a.stats:
                with open(a.stats, 'w', encoding='utf-8') as f:
                    json.dump(mux.stats(), f)
    except KeyboardInterrupt:
        pass
    finally:
        mux.stop()
    return 0


if __name__ == '__main__':
    sys.exit(main())
