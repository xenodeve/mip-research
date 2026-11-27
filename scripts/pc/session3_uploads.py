"""session3_uploads.py: the upload files Colab session 3 names exist, are not empty and hold what they must, before any VM (2026-11-26).

  python scripts/pc/session3_uploads.py [--rows DIR] [--bundle FILE] [--router-rows FILE] [--rc-rows FILE] [--fork-bank FILE]
                                        [--bed2-rows FILE] [--bed2-smoke FILE] [--make-smoke] [--make-rc] [--make-bed2-smoke]

docs/plans/2026-11-26-colab-session3-plan.md, section 4 item 6. Checked:
- the rows folder's `pilot.jsonl` (20 MATH-500 development rows; their text stays outside the repository) and `smoke.jsonl`, which
  must be the first SMOKE_ROWS rows of `pilot.jsonl`, byte for byte (`--make-smoke` writes it from `pilot.jsonl` first);
- with `--bundle`: the bundle is a gzip tar holding `out/preflight-stamp.json` and `BUNDLE_COMMIT` (what smoke_l4's preflight check
  and the stage scripts read on the VM), only members on the allow-list (H7: what the VM runs; ALLOW_EXACT, ALLOW_TREES) under paths
  that normalise cleanly and once each, and nothing it must not carry (G7: no secret, key or credential file by name or content, no
  row file with answers at any depth, a patch with no CR);
- with `--router-rows`: the router stage's rows (frozen10's ROUTER_ROWS DeepMind rows, development rows since frozen10 was read), each
  with id, question and answer, no id twice;
- with `--rc-rows`: the router's control rows, which must be rc_rows(router rows) line for line (`--make-rc` writes them first): the
  first RC_PER_FAMILY rows of each family by id, a rule fixed before any output of the stage;
- with `--bed2-rows` (the concurrent stage's bx-* arms, 2026-11-27): bed 2's rows (master plan T24; scripts/pc/bed2_rows.py, text
  outside the repository), each with id, question and answer, their ids exactly results/bed2/ids-1126.json's, in its order (40);
- with `--bed2-smoke` (the smoke's bx-conv arm): the first SMOKE_ROWS rows of the bed 2 rows file, byte for byte
  (`--make-bed2-smoke` writes it first);
- with `--fresh-rows` (the final stage `pb`, 2026-11-27): rows-math.jsonl and rows-dm.jsonl, their ids exactly
  results/fresh-1127/ids.json's, in order; with `--math-smoke1` / `--bed2-smoke1`: the smoke's one-row files, the first row of the
  pilot / of bed 2's rows, byte for byte;
- with `--fork-bank`: the fork bank's forks.jsonl, every line with fork_kind, prefix_ids, question and answer, and as many prefixes of
  each kind as the manifest (results/token-channel/fork-bank-1126.json `counts`) says;
a stage left out names no file.
Exit 0 when every named file passes, 3 with the list otherwise (session_driver.py's code for a missing upload: no VM).
Reads files only; never opens a VM, never uploads.
"""
import argparse
import json
import posixpath
import re
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))   # run as a script: the repo's `tools` package (fork_probe.row_allowed, round 4)
MANIFEST = ROOT / 'results' / 'token-channel' / 'fork-bank-1126.json'
BED2_IDS = ROOT / 'results' / 'bed2' / 'ids-1126.json'   # bed 2's ids, fixed when it was drawn (seed 1126, 368 seen ids excluded)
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


# H7 (the third review of 2026-11-26): a deny-list misses what it did not foresee, so the bundle holds only what the VM runs, an
# ALLOW-LIST read from Colab session 3's plan (l4-session3/mkplan.py, stage0.py) and the scripts its stages start:
# - tools/: the Python the VM imports (tir4b, fork_probe, the readers, the MathBackend) and the rule texts tir4b reads
#   (tools/igc/rules/*.txt);
# - serve/: the sandbox tir4b imports for the fence and tool arms (serve.sandbox.exec_bridge, serve.reasoning_tool);
# - scripts/: the Python (scripts/colab/smoke_l4.py, vm_stages.py and the helpers beside them) and scripts/colab/*.sh, the stage
#   runners (setup_l4.sh, run_sandbox_available.sh, run_fork_bank_1126.sh);
# - the patch setup_l4.sh applies (MIP_PATCH), BUNDLE_COMMIT and the preflight stamp smoke_l4's preflight_gate reads;
# - nothing from results/, docs/, cuda/ (the Windows DLL's source), build-mathbackend/ or the rest of third_party/.
# A caller may name more exact paths (`extra`: the row files it ships, say); they pass the same checks, answers included.
ALLOW_EXACT = (PATCH, 'BUNDLE_COMMIT', 'out/preflight-stamp.json')
ALLOW_TREES = (('tools/', ('.py', '.txt')), ('serve/', ('.py',)), ('scripts/', ('.py',)), ('scripts/colab/', ('.sh',)))
JSON_SUFFIXES = ('.jsonl', '.json', '.ndjson')


def lf_only(name, data):
    """True when the member must hold no CR: the patch, a shell script (`.sh`), and any file that starts with `#!` (a script the VM
    runs by its interpreter line, where a CR is read as part of the interpreter's name). J6 (round 4): a CR was refused in the patch
    only, so a CRLF `scripts/colab/*.sh` could reach the VM's bash."""
    return name == PATCH or name.lower().endswith('.sh') or data[:2] == b'#!'


def norm_member(name):
    """(the member's path, normalised, or None; the problem, or None). Refused first: a backslash, an absolute path, a drive letter,
    a `..` component. Then the leading `./` are stripped and posixpath.normpath applied; '.' is the bundle's root."""
    if '\\' in name:
        return None, 'a backslash in the path'
    if name.startswith('/') or re.match(r'^[A-Za-z]:', name):
        return None, 'an absolute path'
    if '..' in name.split('/'):
        return None, 'a `..` component'
    while name.startswith('./'):
        name = name[2:]
    n = posixpath.normpath(name) if name else '.'
    if n.startswith('/') or n.split('/')[0] == '..':
        return None, 'a path outside the bundle'
    return n, None


def allowed(name, extra=()):
    """True when the normalised file path `name` is on the allow-list (above), or one of the caller's exact `extra` paths."""
    if name in ALLOW_EXACT or name in extra:
        return True
    return any(name.startswith(root) and name.lower().endswith(sfx) for root, sfx in ALLOW_TREES)


def allowed_dir(name, extra=()):
    """True when the normalised directory `name` can hold an allowed file."""
    d = name + '/'
    return (any(f.startswith(d) for f in ALLOW_EXACT + tuple(extra))
            or any(root.startswith(d) or d.startswith(root) for root, _ in ALLOW_TREES))


def _answer_in(value):
    """True when a dict anywhere in the JSON value (dicts and lists walked to any depth, iteratively) holds an answer key."""
    stack = [value]
    while stack:
        v = stack.pop()
        if isinstance(v, dict):
            if any(k in v for k in ANSWER_KEYS):
                return True
            stack.extend(v.values())
        elif isinstance(v, list):
            stack.extend(v)
    return False


def _holds_answers(data):
    """True when a .jsonl / .json member holds, at any depth, a record with an answer key (ANSWER_KEYS); also True when it is not
    readable as JSON or as JSON lines (what cannot be read cannot be shown to carry no answer)."""
    try:
        text = data.decode('utf-8-sig')
    except UnicodeDecodeError:
        return True
    try:
        return _answer_in(json.loads(text))
    except RecursionError:
        return True
    except ValueError:
        pass
    for ln in text.splitlines():
        if ln.strip():
            try:
                if _answer_in(json.loads(ln)):
                    return True
            except (ValueError, RecursionError):
                return True
    return False


def check_bundle(bundle, extra=()):
    """[] when the bundle holds BUNDLE_MEMBERS, only members on the allow-list (above; `extra`: more exact paths the caller ships)
    under paths that normalise cleanly, no member twice, and nothing it must not carry; else the list of what is wrong. Every check
    reads the member's normalised path (norm_member)."""
    bundle = Path(bundle)
    if not bundle.is_file() or bundle.stat().st_size == 0:
        return [f'{bundle}: missing or empty']
    extra = tuple(norm_member(e)[0] or e for e in extra)
    bad, names = [], set()
    try:
        with tarfile.open(bundle, 'r:gz') as t:
            for m in t.getmembers():
                name, why = norm_member(m.name)
                if why:
                    bad.append(f'{bundle}: {m.name!r}: {why}')
                    continue
                if name in names:
                    bad.append(f'{bundle}: {m.name!r}: a second member at {name} (after normalisation)')
                    continue
                names.add(name)
                if SECRET_NAME.search(name):
                    bad.append(f'{bundle}: {name}: a secret, key or credential file by its name')
                    continue
                if m.isdir():
                    if name != '.' and not allowed_dir(name, extra):
                        bad.append(f'{bundle}: {name}/: not on the allow-list (the bundle holds only what the VM runs)')
                    continue
                if not m.isreg():
                    bad.append(f'{bundle}: {name}: a link, device or other member that is not a file')
                    continue
                if not allowed(name, extra):
                    bad.append(f'{bundle}: {name}: not on the allow-list (the bundle holds only what the VM runs)')
                data = t.extractfile(m).read()
                if SECRET_TEXT.search(data):
                    bad.append(f'{bundle}: {name}: holds a private key or an API key')
                if name.lower().endswith(JSON_SUFFIXES) and _holds_answers(data):
                    bad.append(f'{bundle}: {name}: a row file with answers, or JSON not readable (rows travel as their own uploads)')
                if lf_only(name, data) and b'\r' in data:
                    bad.append(f'{bundle}: {name}: holds a CR (LF only in a patch or a script the VM runs)')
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


def check_bed2(path, ids_file=BED2_IDS):
    rows, bad = _jsonl(path, 'bed 2 rows')
    if bad:
        return bad
    want = [r['id'] for r in json.loads(Path(ids_file).read_text(encoding='utf-8'))['rows']]
    got = [r['id'] for r in rows]
    if got != want:
        bad.append(f'{path}: its ids are not {ids_file}\'s ({len(got)} rows, {len(want)} expected, in that order)')
    return bad


def make_bed2_smoke(rows_path, smoke_path):
    head = _lines(Path(rows_path))[:SMOKE_ROWS]
    Path(smoke_path).write_text(''.join(ln + '\n' for ln in head), encoding='utf-8', newline='\n')


def check_bed2_smoke(smoke_path, rows_path):
    bad = check_file(smoke_path, 'bed 2 smoke rows')
    if not bad and _lines(Path(smoke_path)) != _lines(Path(rows_path))[:SMOKE_ROWS]:
        bad.append(f'{smoke_path}: not the first {SMOKE_ROWS} rows of {rows_path}')
    return bad


FRESH_IDS = ROOT / 'results' / 'fresh-1127' / 'ids.json'   # the final stage's fresh rows (scripts/pc/fresh_rows.py, seed 1127)


def check_fresh(rows_dir, ids_file=FRESH_IDS):
    """The final stage's rows (2026-11-27): rows-math.jsonl and rows-dm.jsonl in `rows_dir`, each with id, question and answer, their ids
    exactly ids_file's `math` and `dm` lists, in order."""
    want = json.loads(Path(ids_file).read_text(encoding='utf-8'))
    bad = []
    for name, key in (('rows-math.jsonl', 'math'), ('rows-dm.jsonl', 'dm')):
        rows, more = _jsonl(Path(rows_dir) / name, f'fresh rows ({key})')
        bad += more
        if not more and [r['id'] for r in rows] != [r['id'] for r in want[key]]:
            bad.append(f'{Path(rows_dir) / name}: its ids are not {ids_file}\'s `{key}` ({len(rows)} rows, {len(want[key])} expected)')
    return bad


def check_head(path, source, n):
    """`path` holds exactly the first `n` rows of `source`, byte for byte (the smoke's one-row files of 2026-11-27)."""
    bad = check_file(path, 'smoke rows')
    if not bad and _lines(Path(path)) != _lines(Path(source))[:n]:
        bad.append(f'{path}: not the first {n} rows of {source}')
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
    from tools.igc.fork_probe import row_allowed
    for r in rows:   # J2 (round 4): no row the trust gate refuses goes to the VM as an act
        ok, why = row_allowed(r)
        if not ok:
            bad.append(f'{path}: {r["id"]}: the trust gate refuses its act ({why})')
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
    ap.add_argument('--bed2-rows')
    ap.add_argument('--bed2-smoke')
    ap.add_argument('--make-bed2-smoke', action='store_true', help='write --bed2-smoke from --bed2-rows first')
    ap.add_argument('--fresh-rows', help='the final stage\'s rows folder (rows-math.jsonl, rows-dm.jsonl), checked against '
                                         'results/fresh-1127/ids.json')
    ap.add_argument('--math-smoke1', help='the smoke\'s one MATH row: the first row of the rows folder\'s pilot.jsonl (2026-11-27)')
    ap.add_argument('--bed2-smoke1', help='the smoke\'s one bed 2 row: the first row of --bed2-rows (2026-11-27)')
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
    if a.bed2_rows:
        bad += check_bed2(a.bed2_rows)
        if a.bed2_smoke:
            if a.make_bed2_smoke:
                make_bed2_smoke(a.bed2_rows, a.bed2_smoke)
            bad += check_bed2_smoke(a.bed2_smoke, a.bed2_rows)
    elif a.bed2_smoke:
        bad.append(f'{a.bed2_smoke}: checked against --bed2-rows, which is not named')
    if a.fresh_rows:
        bad += check_fresh(a.fresh_rows)
    if a.math_smoke1:
        bad += check_head(a.math_smoke1, a.rows / 'pilot.jsonl', 1)
    if a.bed2_smoke1:
        bad += check_head(a.bed2_smoke1, a.bed2_rows, 1) if a.bed2_rows else [f'{a.bed2_smoke1}: checked against --bed2-rows, which is not named']
    for b in bad:
        print('MISSING ' + b)
    if not bad:
        print('uploads ok: ' + ', '.join(str(a.rows / n) for n in ('pilot.jsonl', 'smoke.jsonl')))
    return 3 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
