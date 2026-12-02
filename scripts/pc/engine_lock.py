"""engine_lock.py: the shared engine.lock that AGENTS.md asks for before any engine starts on the developer's PC (modules master plan Q4).

  python scripts/pc/engine_lock.py acquire --owner TAG [--pid WINPID] [--need-bytes-of GGUF | --need-mb N] [--lock PATH]
  python scripts/pc/engine_lock.py release --owner TAG [--lock PATH]
  python scripts/pc/engine_lock.py status [--lock PATH]

acquire, in order (each refusal exits 3 and leaves no lock behind):
  1. no engine alive: no process named in ENGINES (tasklist on Windows); another engine on the PC is what "one engine at a time" forbids.
  2. free RAM >= the need: --need-bytes-of PATH takes the file's size (llama.cpp maps the whole GGUF while it loads, so that much host
     memory must be free; that is the argument for this bound, not a tuned number); --need-mb N states it directly; neither: 0.
  3. the lock file created atomically (O_CREAT | O_EXCL). A held lock refuses, unless its holder recorded a pid and that pid is no
     longer alive: then the lock is stale and is taken over, which is printed. A holder with no pid is never taken over (a human
     releases it), since nothing can show it is gone.
release removes the lock only for its own owner. The lock holds JSON: owner, pid, time, host.

A launcher in Git Bash passes its Windows pid (`--pid $(cat /proc/$$/winpid)`) and releases on exit:
  python scripts/pc/engine_lock.py acquire --owner "$TAG" --pid "$(cat /proc/$$/winpid)" --need-bytes-of "$GGUF" || exit 3
  trap 'python scripts/pc/engine_lock.py release --owner "$TAG"' EXIT
Default lock path: $MIP_ENGINE_LOCK, else C:/Users/xenod/mip-work/engine.lock (the shared work dir, outside the repository).
"""
import argparse
import ctypes
import json
import os
import socket
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

ENGINES = ('llama-server.exe', 'strata.exe', 'llama-cli.exe', 'vllm')   # the engines AGENTS.md names that run on this PC
DEFAULT_LOCK = os.environ.get('MIP_ENGINE_LOCK', 'C:/Users/xenod/mip-work/engine.lock')


def engines_in(rows):
    """The rows of a process listing that name an engine (case-insensitive; a listing row starts with the image name)."""
    return [r for r in rows if r.strip() and any(r.strip().lower().startswith(e) for e in ENGINES)]


def _tasklist():
    if os.name != 'nt':
        out = subprocess.run(['ps', '-eo', 'comm,pid'], capture_output=True, text=True).stdout
    else:
        out = subprocess.run(['tasklist', '/fo', 'table', '/nh'], capture_output=True, text=True).stdout
    return engines_in(out.splitlines())


def _free_ram():
    if os.name == 'nt':
        class MS(ctypes.Structure):
            _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong), ('ullTotalPhys', ctypes.c_ulonglong),
                        ('ullAvailPhys', ctypes.c_ulonglong), ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                        ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong), ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]
        m = MS()
        m.dwLength = ctypes.sizeof(MS)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.ullAvailPhys
    return os.sysconf('SC_AVPHYS_PAGES') * os.sysconf('SC_PAGE_SIZE')


def _pid_alive(pid):
    if os.name == 'nt':
        out = subprocess.run(['tasklist', '/fi', f'PID eq {pid}', '/nh'], capture_output=True, text=True).stdout
        return str(pid) in out
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


@dataclass
class Probe:
    engines: Callable = _tasklist
    free_ram: Callable = _free_ram
    pid_alive: Callable = _pid_alive


def need_bytes(path, mb):
    if path:
        return os.path.getsize(path)
    return int(mb or 0) * (1 << 20)


def read(lock):
    try:
        return json.loads(Path(lock).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def _create(lock, owner, pid):
    fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        json.dump({'owner': owner, 'pid': pid, 'time': time.strftime('%Y-%m-%dT%H:%M:%S'), 'host': socket.gethostname()}, f)


def acquire(lock, owner, pid=None, need=0, probe=None):
    probe = probe or Probe()
    lock = Path(lock)
    alive = probe.engines()
    if alive:
        return False, f'an engine is alive: {"; ".join(a.strip() for a in alive)}'
    free = probe.free_ram()
    if free < need:
        return False, f'free RAM {free / (1 << 30):.1f} GB < need {need / (1 << 30):.1f} GB'
    lock.parent.mkdir(parents=True, exist_ok=True)
    note = ''
    try:
        _create(lock, owner, pid)
    except FileExistsError:
        held = read(lock) or {}
        hp = held.get('pid')
        if hp is None or probe.pid_alive(hp):
            return False, f'engine.lock held by {held.get("owner")} (pid {hp}, since {held.get("time")})'
        lock.unlink()
        note = f' (stale lock of {held.get("owner")}, pid {hp} gone, taken over)'
        try:
            _create(lock, owner, pid)
        except FileExistsError:
            return False, 'engine.lock taken by another launcher at the same moment'
    return True, f'engine.lock taken by {owner}{note}'


def release(lock, owner):
    lock = Path(lock)
    held = read(lock)
    if held is None:
        return True, 'no lock'
    if held.get('owner') != owner:
        return False, f'engine.lock held by {held.get("owner")}, not {owner}'
    lock.unlink()
    return True, f'engine.lock released by {owner}'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('cmd', choices=['acquire', 'release', 'status'])
    ap.add_argument('--owner', default='')
    ap.add_argument('--pid', type=int)
    ap.add_argument('--need-bytes-of')
    ap.add_argument('--need-mb', type=int, default=0)
    ap.add_argument('--lock', default=DEFAULT_LOCK)
    a = ap.parse_args(argv)
    if a.cmd == 'status':
        print(json.dumps(read(a.lock)))
        return 0
    if not a.owner:
        ap.error('--owner is required')
    if a.cmd == 'acquire':
        ok, msg = acquire(a.lock, a.owner, a.pid, need_bytes(a.need_bytes_of, a.need_mb))
    else:
        ok, msg = release(a.lock, a.owner)
    print(msg, file=sys.stderr if not ok else sys.stdout)
    return 0 if ok else 3


if __name__ == '__main__':
    sys.exit(main())
