"""A free local port for a test, the preflight and the integration gate, and a bounded retry where the port is taken after all.

`bind(('127.0.0.1', 0))` read back and closed gives a port of the kernel's ephemeral range (Linux 32768-60999, Windows 49152-65535).
tir4b opens a connection per request and a shared node runs other jobs, all drawing source ports from that range, so the port can
be taken between the choosing and the service's own bind (LANTA job 6811778: `OSError: [Errno 98] Address already in use` at
ChannelService.start). So: a port is drawn below the range (LOW-HIGH, an arbitrary block under both systems' ephemeral starts, not
fitted to any run), checked by a bind, never the same twice in one process while it lasts; the kernel's choice is the fallback; and a
step that meets the clash anyway runs again with new ports, TRIES at most (the race that remains is another process drawing the
same one of 10,000 between the check and the bind).
"""
import functools
import random
import socket

LOW, HIGH = 20000, 30000
TRIES = 3
CLASH = ('address already in use', 'errno 98', 'errno 48', 'winerror 10048', 'only one usage of each socket address')

_recent = []   # ports handed out by this process: a freed one is not handed out again at once


def _bindable(port):
    with socket.socket() as s:
        try:
            s.bind(('127.0.0.1', port))
        except OSError:
            return False
    return True


def free_port():
    for _ in range(200):
        p = random.randrange(LOW, HIGH)
        if p not in _recent and _bindable(p):
            _recent.append(p)
            del _recent[:-64]
            return p
    with socket.socket() as s:   # the block is full: the kernel's choice
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def free_ports(n):
    return [free_port() for _ in range(n)]


def is_port_clash(text):
    t = str(text).lower()
    return any(c in t for c in CLASH)


def _failure_text(res):
    """The text of a failed result: ('fail', detail, ...) or (failures list, seconds) as run_synthetic returns; '' when it passed."""
    if res and res[0] == 'fail':
        return res[1]
    if res and isinstance(res[0], list):
        return '\n'.join(map(str, res[0]))
    return ''


def retry_on_port_clash(fn, tries=TRIES):
    """`fn` returns a tuple (status, detail, ...) or (failures, seconds) and chooses its own ports on every call; it is run again, with new ports, while its
    failure's detail names a port taken (a service or a fake server that could not bind), up to `tries` runs in all."""
    @functools.wraps(fn)
    def run(*a, **k):
        for n in range(tries):
            res = fn(*a, **k)
            if not is_port_clash(_failure_text(res)) or n == tries - 1:
                return res
        return res
    return run
