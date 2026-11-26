"""make_bundle.py: a Colab session's bundle from a committed tree, checked before it leaves the PC (the second review of 2026-11-26, G7).

  python scripts/pc/make_bundle.py COMMIT OUT.tar.gz [--repo DIR]

`git archive COMMIT` (files as stored: LF), plus BUNDLE_COMMIT and out/preflight-stamp.json (the integration gate's stamp, which must
be for COMMIT, clean, with no step skipped: preflight_stamp.check's rule). Members are judged by session3_uploads's rules:
- a secret, key or credential file by name or content, or a patch with a CR: the bundle is REFUSED (exit 1, nothing written);
- a row file with answers (a .jsonl / .json record holding `answer`, `gold` or `solution`; the records behind published numbers in
  results/): LEFT OUT, each named in the output (the VM reads no such file; rows travel as their own uploads).
The finished bundle is then checked whole by session3_uploads.check_bundle; any finding removes it and exits 1.
"""
import argparse
import io
import json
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
    a = ap.parse_args(argv)
    repo, out = Path(a.repo), Path(a.out)
    stamp_path = repo / 'out' / 'preflight-stamp.json'
    stamp = json.loads(stamp_path.read_text(encoding='utf-8'))
    if stamp.get('commit') != a.commit or stamp.get('dirty') or stamp.get('skipped'):
        print(f"REFUSED: the stamp is for {stamp.get('commit')} (dirty {stamp.get('dirty')}, skipped {stamp.get('skipped')}), "
              f"not a clean full pass of {a.commit}")
        return 1
    raw = subprocess.run(['git', '-C', str(repo), 'archive', '--format=tar', a.commit], capture_output=True, check=True).stdout
    src = tarfile.open(fileobj=io.BytesIO(raw))
    left_out, n = [], 0
    tmp = out.with_suffix(out.suffix + '.part')
    with tarfile.open(tmp, 'w:gz') as dst:
        for m in src.getmembers():
            name = m.name
            if su.SECRET_NAME.search(name):
                print(f'REFUSED: {name}: a secret, key or credential file by its name')
                dst.close()
                tmp.unlink()
                return 1
            data = src.extractfile(m).read() if m.isfile() else None
            if data is not None:
                if su.SECRET_TEXT.search(data):
                    print(f'REFUSED: {name}: holds a private key or an API key')
                    dst.close()
                    tmp.unlink()
                    return 1
                if name == su.PATCH and b'\r' in data:
                    print(f'REFUSED: {name}: the patch holds a CR')
                    dst.close()
                    tmp.unlink()
                    return 1
                if name.lower().endswith(('.jsonl', '.json')) and su._holds_answers(data):
                    left_out.append(name)
                    continue
            dst.addfile(m, io.BytesIO(data) if data is not None else None)
            n += 1
        for name, data in (('BUNDLE_COMMIT', (a.commit + '\n').encode()), ('out/preflight-stamp.json', stamp_path.read_bytes())):
            ti = tarfile.TarInfo(name)
            ti.size = len(data)
            dst.addfile(ti, io.BytesIO(data))
    tmp.replace(out)
    bad = su.check_bundle(out)
    if bad:
        out.unlink()
        print('REFUSED by check_bundle:\n' + '\n'.join(bad))
        return 1
    for name in left_out:
        print(f'left out (a row file with answers): {name}')
    print(f'bundle {out} ({out.stat().st_size} bytes, {n} members + 2, {len(left_out)} left out) for {a.commit}; check_bundle: ok')
    return 0


if __name__ == '__main__':
    sys.exit(main())
