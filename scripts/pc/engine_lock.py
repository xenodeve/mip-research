"""engine_lock.py: the shared engine.lock that AGENTS.md asks for before any engine starts on the developer's PC (modules master plan Q4).

  python scripts/pc/engine_lock.py acquire --owner TAG [--pid WINPID] [--need-bytes-of GGUF | --need-mb N] [--lock PATH]
  python scripts/pc/engine_lock.py release --owner TAG [--lock PATH]
  python scripts/pc/engine_lock.py status [--lock PATH]
  --gpu N on any of them: one lock per card (engine-gpuN.lock), and the engine check reads only card N (nvidia-smi compute apps).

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


def engines_on_rows(rows, uuid):
    """From `nvidia-smi --query-compute-apps=pid,gpu_uuid,process_name` rows: the engines on the card `uuid`, as 'name pid'. On Windows
    (WDDM) every program that draws on a card is listed, so the engine names (ENGINES) pick the engines out."""
    out = []
    for r in rows:
        parts = [p.strip() for p in r.split(',', 2)]
        if len(parts) < 3 or parts[1] != uuid:
            continue
        name = parts[2].replace('\\', '/').rsplit('/', 1)[-1]
        if any(name.lower().startswith(e) for e in ENGINES):
            out.append(f'{name} {parts[0]}')
    return out


def _engines_on(gpu):
    q = lambda what: subprocess.run(['nvidia-smi', f'--query-{what}', '--format=csv,noheader'], capture_output=True, text=True).stdout
    uuids = dict(line.split(', ', 1) for line in q('gpu=index,uuid').splitlines() if ', ' in line)
    uuid = uuids.get(str(gpu))
    if uuid is None:
        return [f'no GPU {gpu} in nvidia-smi']
    return engines_on_rows(q('compute-apps=pid,gpu_uuid,process_name').splitlines(), uuid.strip())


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
    engines_on: Callable = _engines_on


def lock_path(lock, gpu):
    """One lock per card (engine-gpuN.lock beside the default) when a launcher names its card; the shared lock otherwise."""
    lock = Path(lock)
    return lock if gpu is None else lock.with_name(f'{lock.stem}-gpu{gpu}{lock.suffix}')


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


def acquire(lock, owner, pid=None, need=0, probe=None, gpu=None):
    """`gpu` None: the whole PC is the engine's (no engine alive anywhere). `gpu` N: that card is (no engine on card N); the caller passes
    lock_path(lock, N). Two runs on two cards were the practice (2026-12-01, the CRUXEval pilot on the 4070 SUPER and probe P on the 5060
    Ti started together), one server per card."""
    probe = probe or Probe()
    lock = Path(lock)
    if os.environ.get('MIP_ENGINE_LOCK_NO_PROBE') == '1':   # tests of the launchers only: the lock file is still taken and released
        probe = Probe(engines=lambda: [], free_ram=probe.free_ram, pid_alive=probe.pid_alive, engines_on=lambda g: [])
    alive = probe.engines() if gpu is None else probe.engines_on(gpu)
    if alive:
        where = 'an engine is alive' if gpu is None else f'an engine is alive on GPU {gpu}'
        return False, f'{where}: {"; ".join(a.strip() for a in alive)}'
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
        lock.unlink(missing_ok=True)   # another launcher may have removed the stale file first (2026-12-02); _create below decides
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
    ap.add_argument('--gpu', type=int, help='the card (nvidia-smi index) this engine runs on: a lock per card')
    a = ap.parse_args(argv)
    a.lock = lock_path(a.lock, a.gpu)
    if a.cmd == 'status':
        print(json.dumps(read(a.lock)))
        return 0
    if not a.owner:
        ap.error('--owner is required')
    if a.cmd == 'acquire':
        ok, msg = acquire(a.lock, a.owner, a.pid, need_bytes(a.need_bytes_of, a.need_mb), gpu=a.gpu)
    else:
        ok, msg = release(a.lock, a.owner)
    print(msg, file=sys.stderr if not ok else sys.stdout)
    return 0 if ok else 3


if __name__ == '__main__':
    sys.exit(main())
