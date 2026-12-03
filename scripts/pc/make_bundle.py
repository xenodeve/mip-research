"""make_bundle.py: a Colab session's bundle from a committed tree, checked before it leaves the PC (the second review of 2026-11-26, G7).

  python scripts/pc/make_bundle.py COMMIT OUT.tar.gz [--repo DIR] [--extra PATH ...]

`git archive COMMIT` (files as stored: LF), plus BUNDLE_COMMIT and out/preflight-stamp.json (the integration gate's stamp, which must
be for COMMIT, whole as the preflight writes it, clean, with no step skipped: preflight_stamp.complete's rule, J6 of round 4). The bundle is built from session3_uploads's ALLOW-LIST
(H7, the third review of 2026-11-26: only what the VM runs; ALLOW_EXACT, ALLOW_TREES, and the committed paths named with --extra):
every other member of the commit is LEFT OUT, counted by its top folder in the output. Members kept are judged by
session3_uploads's rules, on their normalised paths:
- a path that does not normalise cleanly, a link or device, a secret, key or credential file by name or content, or a patch with a
  CR: the bundle is REFUSED (exit 1, nothing written);
- a row file with answers (a .jsonl / .json value holding `answer`, `gold` or `solution` at any depth): LEFT OUT, each named in the
  output (the VM reads no such file; rows travel as their own uploads).
The finished bundle is then checked whole by session3_uploads.check_bundle (with the same --extra); any finding removes it and exits 1.
"""
import argparse
import collections
import io
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.pc import session3_uploads as su   # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('commit')
    ap.add_argument('out')
    ap.add_argument('--repo', default=str(ROOT))
    ap.add_argument('--extra', action='append', default=[], help='a committed path the VM needs beyond the allow-list (exact)')
    a = ap.parse_args(argv)
    repo, out = Path(a.repo), Path(a.out)
    stamp_path = repo / 'out' / 'preflight-stamp.json'
    # J6 (round 4): the stamp is judged by preflight_stamp's own rule (complete: every field the preflight writes, clean, no step
    # skipped, the hashes those of the flags), never by a few keys read here
    from tools.igc import preflight_stamp
    ok, why = preflight_stamp.complete(stamp_path, a.commit)
    if not ok:
        print(f'REFUSED: the stamp is not a clean full pass of {a.commit}: {why}')
        return 1
    raw = subprocess.run(['git', '-C', str(repo), 'archive', '--format=tar', a.commit], capture_output=True, check=True).stdout
    src = tarfile.open(fileobj=io.BytesIO(raw))
    left_out, n, outside = [], 0, collections.Counter()
    extra = tuple(su.norm_member(e)[0] or e for e in a.extra)
    tmp = out.with_suffix(out.suffix + '.part')

    def refuse(msg):
        print('REFUSED: ' + msg)
        dst.close()
        tmp.unlink()
        return 1
    with tarfile.open(tmp, 'w:gz') as dst:
        for m in src.getmembers():
            name, why = su.norm_member(m.name)
            if why:
                return refuse(f'{m.name!r}: {why}')
            if name == '.':
                continue
            if m.isdir():
                if su.allowed_dir(name, extra):
                    m.name = name
                    dst.addfile(m)
                continue
            if not m.isreg():
                return refuse(f'{name}: a link, device or other member that is not a file')
            if su.SECRET_NAME.search(name):
                return refuse(f'{name}: a secret, key or credential file by its name')
            if not su.allowed(name, extra):
                outside[name.split('/')[0]] += 1
                continue
            m.name = name
            data = src.extractfile(m).read()
            if su.SECRET_TEXT.search(data):
                return refuse(f'{name}: holds a private key or an API key')
            if su.lf_only(name, data) and b'\r' in data:
                return refuse(f'{name}: holds a CR (LF only in a patch or a script the VM runs)')
            if name.lower().endswith(su.JSON_SUFFIXES) and su._holds_answers(data):
                left_out.append(name)
                continue
            dst.addfile(m, io.BytesIO(data))
            n += 1
        for name, data in (('BUNDLE_COMMIT', (a.commit + '\n').encode()), ('out/preflight-stamp.json', stamp_path.read_bytes())):
            ti = tarfile.TarInfo(name)
            ti.size = len(data)
            dst.addfile(ti, io.BytesIO(data))
    tmp.replace(out)
    bad = su.check_bundle(out, extra)
    if bad:
        out.unlink()
        print('REFUSED by check_bundle:\n' + '\n'.join(bad))
        return 1
    for name in left_out:
        print(f'left out (a row file with answers): {name}')
    print('left out (not on the allow-list), by top folder: ' + (', '.join(f'{k} {v}' for k, v in sorted(outside.items())) or 'none'))
    print(f'bundle {out} ({out.stat().st_size} bytes, {n} members + 2, {len(left_out)} left out) for {a.commit}; check_bundle: ok')
    return 0


if __name__ == '__main__':
    sys.exit(main())
