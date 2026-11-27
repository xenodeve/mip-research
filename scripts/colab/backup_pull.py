"""backup_pull.py: a second puller beside scripts/colab/session_driver.py, so no result of a Colab session is lost (developer,
2026-11-27: "make sure there is a backup system when something goes wrong, so none of the test results are lost").

  python scripts/colab/backup_pull.py --sessions s3m1 s3m2 ... --plans PLAN.json ... --root DIR [--mirror DIR] [--every-min 15]
                                      [--until-file FILE] [--once]

What it guards against, each seen on 2026-11-27 or before:
- the driver dies mid-run (the PC's memory reaper killed it three times): the VM keeps running and holds every result;
- the VM dies (Colab reclaims it, the 12-hour limit, an idle kill): what it held is gone;
- a local copy is overwritten or deleted.
So, every `every-min` minutes, for each session that answers: STATUS.json, every finished stage pack `<stage>.tar.gz` with its
markers, and the running stage's partial pack (vm_stages.py rewrites it every 5 minutes) are downloaded into ROOT/<session>/latest/;
each new pack is also kept as ROOT/<session>/history/<time>-<file> (the last KEEP copies of each file), and everything is copied to
MIRROR (another folder, e.g. on another disk or a synced folder) when given. A pack is first downloaded to a temporary name and kept
only when it opens as a gzip tar, so a broken download never replaces a good copy.
A session whose VM answers while no process runs session_driver.py on its plan (Windows: the process table's command lines) has lost
its driver: the backup has just pulled everything, writes ROOT/<session>/DRIVER_DEAD and prints an ALERT line (it does not stop the
VM: a stop is the master agent's act, after it has read the alert). Reads and downloads only; changes nothing on the VM.
"""
import argparse
import json
import shutil
import subprocess
import sys
import tarfile
import time
from pathlib import Path

KEEP = 4
COLAB = shutil.which('colab') or 'colab'


def log(msg):
    print(time.strftime('%H:%M:%S ') + msg, flush=True)


def download(session, remote, local, timeout=600):
    """`colab download`; True when the file arrived."""
    local.parent.mkdir(parents=True, exist_ok=True)
    try:
        r = subprocess.run([COLAB, 'download', '-s', session, remote, str(local)], capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0 and local.exists() and local.stat().st_size > 0


def good_tar(path):
    try:
        with tarfile.open(path, 'r:gz') as t:
            t.getmembers()
        return True
    except (OSError, tarfile.TarError, EOFError):
        return False


def keep(src, root, name):
    """Copy src into latest/ and history/ (pruned to KEEP per file)."""
    latest = root / 'latest' / name
    latest.parent.mkdir(parents=True, exist_ok=True)
    same = latest.exists() and latest.stat().st_size == src.stat().st_size and latest.read_bytes() == src.read_bytes()
    shutil.copy2(src, latest)
    if not same:
        hist = root / 'history'
        hist.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, hist / (time.strftime('%Y%m%d-%H%M%S-') + name))
        olds = sorted(hist.glob('*-' + name))
        for old in olds[:-KEEP]:
            old.unlink(missing_ok=True)
    return not same


def stage_names(plan_path):
    try:
        return [s['name'] for s in json.loads(Path(plan_path).read_text(encoding='utf-8'))['stages']]
    except (OSError, ValueError, KeyError):
        return []


def pull_session(session, stages, root, tmp):
    """One round for one session. None when the session does not answer; else the number of new files kept."""
    st = tmp / f'{session}-STATUS.json'
    st.unlink(missing_ok=True)
    if not download(session, '/content/stages/STATUS.json', st, timeout=120):
        return None
    new = int(keep(st, root, 'STATUS.json'))
    try:
        status = json.loads(st.read_text(encoding='utf-8'))
    except ValueError:
        status = {}
    states = status.get('stages', {}) if isinstance(status, dict) else {}
    for name in stages or list(states):
        state = states.get(name, '')
        if state in ('waiting', ''):
            continue
        files = [f'{name}.rc', f'{name}.start', f'{name}.log', f'{name}.cut', f'{name}.tar.gz']
        if state == 'running':
            files = [f'{name}.start', f'{name}.log', f'{name}.partial.tar.gz']
        if (root / 'latest' / f'{name}.tar.gz').exists() and state != 'running':
            continue   # its final pack is already kept
        for f in files:
            t = tmp / f'{session}-{f}'
            t.unlink(missing_ok=True)
            if download(session, f'/content/stages/{f}', t):
                if f.endswith('.tar.gz') and not good_tar(t):
                    log(f'{session}: {f} arrived broken; the kept copy stays')
                    continue
                new += int(keep(t, root, f))
    for f in ('DONE',):
        t = tmp / f'{session}-{f}'
        t.unlink(missing_ok=True)
        if download(session, f'/content/stages/{f}', t, timeout=120):
            new += int(keep(t, root, f))
    return new


def driver_alive(plan):
    """Whether a process runs session_driver.py with this plan file (None when the process table cannot be read)."""
    name = Path(plan).name
    try:
        r = subprocess.run(['powershell', '-NoProfile', '-Command',
                            "Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'python*' } | ForEach-Object { $_.CommandLine }"],
                           capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return any('session_driver.py' in ln and name in ln for ln in r.stdout.splitlines())


def mirror(root, dest):
    if not dest:
        return
    try:
        shutil.copytree(root, dest, dirs_exist_ok=True)
    except OSError as e:
        log(f'mirror to {dest} failed: {e!r}')


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--sessions', nargs='+', required=True)
    ap.add_argument('--plans', nargs='*', default=[], help='the plans, in the order of --sessions (for the stage names)')
    ap.add_argument('--root', required=True)
    ap.add_argument('--mirror', default='')
    ap.add_argument('--every-min', type=float, default=15.0)
    ap.add_argument('--until-file', default='', help='stop when this file exists')
    ap.add_argument('--once', action='store_true')
    a = ap.parse_args(argv)
    root = Path(a.root)
    tmp = root / '_tmp'
    tmp.mkdir(parents=True, exist_ok=True)
    plans = dict(zip(a.sessions, a.plans))
    while True:
        for s in a.sessions:
            sroot = root / s
            got = pull_session(s, stage_names(plans[s]) if s in plans else [], sroot, tmp)
            if got is None:
                continue
            log(f'{s}: answered; {got} new or changed file(s) kept')
            if s in plans and driver_alive(plans[s]) is False:
                if not (sroot / 'DRIVER_DEAD').exists():
                    (sroot / 'DRIVER_DEAD').write_text(f'no session_driver.py on {plans[s]} while the VM answers', encoding='utf-8')
                log(f'ALERT {s}: its VM answers but no driver runs on {Path(plans[s]).name}: everything pulled; stop the VM by hand')
        mirror(root, a.mirror)
        if a.once or (a.until_file and Path(a.until_file).exists()):
            return 0
        time.sleep(a.every_min * 60)


if __name__ == '__main__':
    sys.exit(main())
