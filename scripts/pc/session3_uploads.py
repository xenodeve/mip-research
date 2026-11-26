"""session3_uploads.py: the upload files Colab session 3 names exist, are not empty and hold what they must, before any VM (2026-11-26).

  python scripts/pc/session3_uploads.py [--rows DIR] [--bundle FILE] [--router-rows FILE] [--rc-rows FILE] [--fork-bank FILE]
                                        [--make-smoke] [--make-rc]

docs/plans/2026-11-26-colab-session3-plan.md, section 4 item 6. Checked:
- the rows folder's `pilot.jsonl` (20 MATH-500 development rows; their text stays outside the repository) and `smoke.jsonl`, which
  must be the first SMOKE_ROWS rows of `pilot.jsonl`, byte for byte (`--make-smoke` writes it from `pilot.jsonl` first);
- with `--bundle`: the bundle is a gzip tar holding `out/preflight-stamp.json` and `BUNDLE_COMMIT` (what smoke_l4's preflight check
  and the stage scripts read on the VM), and nothing it must not carry (G7: no secret, key or credential file by name or content, no
  row file with answers, a patch with no CR);
- with `--router-rows`: the router stage's rows (frozen10's ROUTER_ROWS DeepMind rows, development rows since frozen10 was read), each
  with id, question and answer, no id twice;
- with `--rc-rows`: the router's control rows, which must be rc_rows(router rows) line for line (`--make-rc` writes them first): the
  first RC_PER_FAMILY rows of each family by id, a rule fixed before any output of the stage;
- with `--fork-bank`: the fork bank's forks.jsonl, every line with fork_kind, prefix_ids, question and answer, and as many prefixes of
  each kind as the manifest (results/token-channel/fork-bank-1126.json `counts`) says;
a stage left out names no file.
Exit 0 when every named file passes, 3 with the list otherwise (session_driver.py's code for a missing upload: no VM).
Reads files only; never opens a VM, never uploads.
"""
import argparse
import json
import re
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / 'results' / 'token-channel' / 'fork-bank-1126.json'
ROUTER_ROWS = 48   # frozen10's rows (rows-a, rows-a2, rows-a3: 16 each), the set the router stage answers (session 3 plan, stage rt)
RC_PER_FAMILY = 4  # the router's control: the first 4 rows by id of each family (simplify_surd has 3), fixed before any output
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


# G7 (the second review of 2026-11-26): what a bundle may never carry to a VM that runs model code. Names: an environment file, a
# key, a certificate, a credential or token file, an SSH key, the harness's local settings. Contents (every member read): a private key
# block or a known API-key shape. Rows: a .jsonl or .json member any of whose records holds an answer (`answer`, `gold`, `solution`):
# rows travel as their own uploads, never inside the bundle. The patch: LF only (a CR breaks `git apply` on the VM).
SECRET_NAME = re.compile(r'(?:^|/)(?:\.env(?:\..*)?|\.netrc|\.npmrc|\.pypirc|credentials(?:\.json)?|token\.json|id_rsa\S*|id_ed25519\S*|'
                         r'settings\.local\.json)$|\.(?:env|key|pem|p12|pfx|der|keystore)$', re.I)
SECRET_TEXT = re.compile(rb'-----BEGIN [A-Z ]*PRIVATE KEY-----|sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{32,}|AKIA[0-9A-Z]{16}|'
                         rb'hf_[A-Za-z0-9]{30,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AIza[0-9A-Za-z_-]{35}')
ANSWER_KEYS = ('answer', 'gold', 'solution')
PATCH = 'third_party/llama.cpp/mip-channel.patch'


def _holds_answers(data):
    """True when a .jsonl / .json member holds a record with an answer key."""
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        return False
    recs = []
    try:
        whole = json.loads(text)
        recs = whole if isinstance(whole, list) else [whole]
    except ValueError:
        for ln in text.splitlines():
            if ln.strip():
                try:
                    recs.append(json.loads(ln))
                except ValueError:
                    continue
    return any(isinstance(r, dict) and any(k in r for k in ANSWER_KEYS) for r in recs)


def check_bundle(bundle):
    """[] when the bundle holds BUNDLE_MEMBERS and nothing it must not carry (above); else the list of what is wrong."""
    bundle = Path(bundle)
    if not bundle.is_file() or bundle.stat().st_size == 0:
        return [f'{bundle}: missing or empty']
    bad, names = [], set()
    try:
        with tarfile.open(bundle, 'r:gz') as t:
            for m in t.getmembers():
                name = m.name[2:] if m.name.startswith('./') else m.name
                names.add(name)
                if SECRET_NAME.search(name):
                    bad.append(f'{bundle}: {name}: a secret, key or credential file by its name')
                    continue
                if not m.isfile():
                    continue
                data = t.extractfile(m).read()
                if SECRET_TEXT.search(data):
                    bad.append(f'{bundle}: {name}: holds a private key or an API key')
                if name.lower().endswith(('.jsonl', '.json')) and _holds_answers(data):
                    bad.append(f'{bundle}: {name}: a row file with answers (rows travel as their own uploads)')
                if name == PATCH and b'\r' in data:
                    bad.append(f'{bundle}: {name}: the patch holds a CR (LF only)')
    except (tarfile.TarError, OSError, EOFError) as e:
        return [f'{bundle}: not a gzip tar ({e})']
    return bad + [f'{bundle}: no {m}' for m in BUNDLE_MEMBERS if m not in names]


def check_file(path, what):
    p = Path(path)
    if p.is_dir():
        return [] if any(p.iterdir()) else [f'{p}: {what} folder empty']
    return [] if p.is_file() and p.stat().st_size > 0 else [f'{p}: {what} missing or empty']


def _jsonl(path, what, need=('id', 'question', 'answer')):
    """(rows, problems) of a JSONL file whose every line holds the keys in `need`."""
    bad = check_file(path, what)
    if bad:
        return [], bad
    rows = []
    for k, ln in enumerate(_lines(Path(path))):
        try:
            r = json.loads(ln)
        except ValueError:
            bad.append(f'{path}: line {k + 1} is not JSON')
            continue
        if any(key not in r or r[key] in (None, '') for key in need):
            bad.append(f'{path}: line {k + 1} lacks one of {", ".join(need)}')
        rows.append(r)
    return rows, bad


def family(row_id):
    return row_id.rsplit('-', 1)[0]


def rc_rows(rows):
    """The router's control rows: the first RC_PER_FAMILY rows of each family, by id, families in id order."""
    out = []
    for f in sorted({family(r['id']) for r in rows}):
        out += sorted((r for r in rows if family(r['id']) == f), key=lambda r: r['id'])[:RC_PER_FAMILY]
    return out


def check_router(path):
    rows, bad = _jsonl(path, 'router rows')
    if not bad and len(rows) != ROUTER_ROWS:
        bad.append(f'{path}: {len(rows)} rows, not {ROUTER_ROWS}')
    if len({r.get('id') for r in rows}) != len(rows):
        bad.append(f'{path}: an id twice')
    return rows, bad


def check_rc(path, router):
    rows, bad = _jsonl(path, 'router control rows')
    if not bad and [r['id'] for r in rows] != [r['id'] for r in rc_rows(router)]:
        bad.append(f'{path}: not rc_rows(router rows) (the first {RC_PER_FAMILY} of each family by id)')
    return bad


def check_forks(path, manifest=MANIFEST):
    rows, bad = _jsonl(path, 'fork bank', need=('id', 'fork_kind', 'prefix_ids', 'question', 'answer'))
    if bad:
        return bad
    counts = json.loads(Path(manifest).read_text(encoding='utf-8'))['counts']
    for kind, c in counts.items():
        n = sum(1 for r in rows if r['fork_kind'] == kind)
        if n != c['prefixes']:
            bad.append(f'{path}: {n} {kind} prefixes, the manifest says {c["prefixes"]}')
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--rows', type=Path, default=ROWS_DIR)
    ap.add_argument('--bundle', type=Path)
    ap.add_argument('--router-rows')
    ap.add_argument('--rc-rows')
    ap.add_argument('--fork-bank')
    ap.add_argument('--make-smoke', action='store_true')
    ap.add_argument('--make-rc', action='store_true', help='write --rc-rows from --router-rows first')
    a = ap.parse_args(argv)
    if a.make_smoke:
        make_smoke(a.rows)
    bad = check_rows(a.rows)
    if a.bundle:
        bad += check_bundle(a.bundle)
    else:
        print('bundle: not named (made at session time; check it then with --bundle)')
    router = []
    if a.router_rows:
        router, more = check_router(a.router_rows)
        bad += more
    if a.rc_rows:
        if a.make_rc and router:
            Path(a.rc_rows).write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rc_rows(router)), encoding='utf-8',
                                       newline='\n')
        bad += check_rc(a.rc_rows, router) if router else [f'{a.rc_rows}: checked against --router-rows, which is not named or failed']
    if a.fork_bank:
        bad += check_forks(a.fork_bank)
    for b in bad:
        print('MISSING ' + b)
    if not bad:
        print('uploads ok: ' + ', '.join(str(a.rows / n) for n in ('pilot.jsonl', 'smoke.jsonl')))
    return 3 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
