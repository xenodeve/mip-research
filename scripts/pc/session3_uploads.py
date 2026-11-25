"""session3_uploads.py: the upload files Colab session 3 names exist, are not empty and hold what they must, before any VM (2026-11-26).

  python scripts/pc/session3_uploads.py [--rows DIR] [--bundle FILE] [--router-rows FILE] [--fork-bank DIR] [--make-smoke]

docs/plans/2026-11-26-colab-session3-plan.md, section 4 item 6. Checked:
- the rows folder's `pilot.jsonl` (20 MATH-500 development rows; their text stays outside the repository) and `smoke.jsonl`, which
  must be the first SMOKE_ROWS rows of `pilot.jsonl`, byte for byte (`--make-smoke` writes it from `pilot.jsonl` first);
- with `--bundle`: the bundle is a gzip tar holding `out/preflight-stamp.json` and `BUNDLE_COMMIT` (what smoke_l4's preflight check
  and the stage scripts read on the VM);
- with `--router-rows` / `--fork-bank`: the router stage's rows and the fork bank, only when their stages are in the session (they wait
  on the other agent's builds); a stage left out names no file.
Exit 0 when every named file passes, 3 with the list otherwise (session_driver.py's code for a missing upload: no VM).
Reads files only; never opens a VM, never uploads.
"""
import argparse
import json
import sys
import tarfile
from pathlib import Path

ROWS_DIR = Path(r'C:\Users\top00\mip-work\math500\sandbox-rows')
SMOKE_ROWS = 2   # the session plan's smoke: the first 2 rows of the pilot (fixed in the plan before any output)
PILOT_ROWS = 20  # the pilot's 20 questions of MATH levels 1-4 (results/sandbox-available/rows.json)
BUNDLE_MEMBERS = ('out/preflight-stamp.json', 'BUNDLE_COMMIT')


def _lines(path):
    return [ln for ln in path.read_text(encoding='utf-8').splitlines() if ln.strip()]


def make_smoke(rows_dir):
    pilot = rows_dir / 'pilot.jsonl'
    head = _lines(pilot)[:SMOKE_ROWS]
    (rows_dir / 'smoke.jsonl').write_text(''.join(ln + '\n' for ln in head), encoding='utf-8', newline='\n')


def check_rows(rows_dir):
    bad = []
    pilot, smoke = rows_dir / 'pilot.jsonl', rows_dir / 'smoke.jsonl'
    for f in (pilot, smoke):
        if not f.is_file() or f.stat().st_size == 0:
            bad.append(f'{f}: missing or empty')
    if bad:
        return bad
    p, s = _lines(pilot), _lines(smoke)
    if len(p) != PILOT_ROWS:
        bad.append(f'{pilot}: {len(p)} rows, not {PILOT_ROWS}')
    if s != p[:SMOKE_ROWS]:
        bad.append(f'{smoke}: not the first {SMOKE_ROWS} rows of pilot.jsonl')
    for f, rows in ((pilot, p), (smoke, s)):
        for k, ln in enumerate(rows):
            try:
                r = json.loads(ln)
            except ValueError:
                bad.append(f'{f}: line {k + 1} is not JSON')
                continue
            if not r.get('id') or not r.get('question') or 'answer' not in r:
                bad.append(f'{f}: line {k + 1} lacks id, question or answer')
    return bad


def check_bundle(bundle):
    if not bundle.is_file() or bundle.stat().st_size == 0:
        return [f'{bundle}: missing or empty']
    try:
        with tarfile.open(bundle, 'r:gz') as t:
            names = {n.lstrip('./') for n in t.getnames()}
    except (tarfile.TarError, OSError) as e:
        return [f'{bundle}: not a gzip tar ({e})']
    return [f'{bundle}: no {m}' for m in BUNDLE_MEMBERS if m not in names]


def check_file(path, what):
    p = Path(path)
    if p.is_dir():
        return [] if any(p.iterdir()) else [f'{p}: {what} folder empty']
    return [] if p.is_file() and p.stat().st_size > 0 else [f'{p}: {what} missing or empty']


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--rows', type=Path, default=ROWS_DIR)
    ap.add_argument('--bundle', type=Path)
    ap.add_argument('--router-rows')
    ap.add_argument('--fork-bank')
    ap.add_argument('--make-smoke', action='store_true')
    a = ap.parse_args(argv)
    if a.make_smoke:
        make_smoke(a.rows)
    bad = check_rows(a.rows)
    if a.bundle:
        bad += check_bundle(a.bundle)
    else:
        print('bundle: not named (made at session time; check it then with --bundle)')
    if a.router_rows:
        bad += check_file(a.router_rows, 'router rows')
    if a.fork_bank:
        bad += check_file(a.fork_bank, 'fork bank')
    for b in bad:
        print('MISSING ' + b)
    if not bad:
        print('uploads ok: ' + ', '.join(str(a.rows / n) for n in ('pilot.jsonl', 'smoke.jsonl')))
    return 3 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
