"""preflight_stamp.py: the pass stamp of the PC preflight (scripts/pc/preflight.py) and its check by a live launcher
(scripts/colab/smoke_l4.py), 2026-11-25 (master plan T10).

The stamp is a JSON file, by default `out/preflight-stamp.json` in the repository (git-ignored): the commit the preflight ran on,
the sha256 of the arm's tir4b flag stack (the launcher's own list, so the two cannot drift), the time, and which steps were skipped.
A launcher starts only when the stamp names its commit and its flag stack, the tree was clean when the preflight ran, and no step
was skipped (G13, the second review of 2026-11-26: a skipped step is not passed; a skipped "patch applies" step blocks the run). The
integration gate (scripts/pc/integration_gate.py) runs several flag sets and records each one's sha256 in `flag_sets`; a launcher's
flag stack passes when it is any one of them (the stamp's `flags_hash` is the first, the stack itself).

commit_of(repo) -> str | None   `git rev-parse HEAD`, else the file BUNDLE_COMMIT (a bundle without .git), else None
flags_hash(flags) -> str        sha256 of the flags joined by one space
write(path, commit, flags, skipped, dirty=False, extra=None, flag_sets=None)   flag_sets: [(name, flags)] all run and passed
check(path, commit, flags) -> (ok, reason)
"""
import hashlib
import json
import subprocess
import time
from pathlib import Path

STAMP = Path('out') / 'preflight-stamp.json'


def stamp_path(repo):
    return Path(repo) / STAMP


def commit_of(repo):
    repo = Path(repo)
    try:
        out = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=str(repo), capture_output=True, text=True, timeout=30)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    f = repo / 'BUNDLE_COMMIT'
    if f.exists():
        return f.read_text(encoding='utf-8').strip() or None
    return None


def flags_hash(flags):
    return hashlib.sha256(' '.join(flags).encode('utf-8')).hexdigest()


def write(path, commit, flags, skipped, dirty=False, extra=None, flag_sets=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = dict(commit=commit, flags_hash=flags_hash(flags), flags=list(flags), time=time.strftime('%Y-%m-%dT%H:%M:%S%z'),
                skipped=list(skipped), dirty=bool(dirty), **(extra or {}))
    if flag_sets:
        data['flag_sets'] = [dict(name=name, flags=list(f), flags_hash=flags_hash(f)) for name, f in flag_sets]
    path.write_text(json.dumps(data, indent=1), encoding='utf-8')
    return data


def check(path, commit, flags):
    """(True, note) when the stamp at `path` passes for this commit and flag stack; (False, why) otherwise."""
    path = Path(path)
    if not path.exists():
        return False, f'no preflight stamp at {path}: run `python scripts/pc/preflight.py` on the PC first'
    try:
        s = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        return False, f'the stamp at {path} is unreadable ({e})'
    if not commit:
        return False, 'the commit of this tree is unknown (no .git and no BUNDLE_COMMIT)'
    if s.get('commit') != commit:
        return False, f'the stamp is for commit {s.get("commit")}, this tree is {commit}'
    if s.get('dirty'):
        return False, 'the preflight ran on a tree with uncommitted changes'
    sets = s.get('flag_sets') or []
    hashes = {s.get('flags_hash')} | {x.get('flags_hash') for x in sets}
    if flags_hash(flags) not in hashes:
        if sets:
            return False, ('the stamp is for other flag stacks (FLAGS / EXTRA differ from every flag set the gate ran: '
                           + ', '.join(x.get('name', '?') for x in sets) + ')')
        return False, 'the stamp is for another flag stack (FLAGS / EXTRA differ from the preflight\'s)'
    skipped = s.get('skipped') or []
    if not isinstance(skipped, list):
        return False, 'the stamp\'s list of skipped steps is unreadable'
    if skipped:
        # G13 (the second review of 2026-11-26; AGENTS.md "Evidence before mechanisms"): a step that was skipped is not passed, and a
        # skipped "patch applies" step blocks the run. No skipped step reads as passed here: the stamp is refused, naming them
        blocking = [x for x in skipped if str(x).startswith('a2') or 'patch applies' in str(x)]
        return False, ('the preflight skipped ' + ', '.join(map(str, skipped)) + ': a skipped step is not passed'
                       + ('; a skipped "patch applies" step blocks the run' if blocking else '')
                       + ' (run the preflight again with every step: --llama-dir, --harness)')
    name = next((x.get('name') for x in sets if x.get('flags_hash') == flags_hash(flags)), None)
    note = f'preflight passed at {s.get("time")}' + (f' (flag set `{name}`)' if name else '') + '; no step skipped'
    return True, note
