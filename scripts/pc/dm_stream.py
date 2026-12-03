"""Stream the DeepMind Mathematics v1.0 tarball once and keep only the interpolate/ and extrapolate/ module files.

For FP-d (extrapolate/arithmetic__div_big, interpolate/arithmetic__simplify_surd, interpolate/probability__swr_p_sequence) and
FP-e (the *_composed interpolate modules) of the bed 4 plan; every interpolate/extrapolate file is kept so no second fetch is needed.
The tarball is never written to disk. md5 of the whole stream is checked against the published ETag at the end; on a mismatch the
output directory gets a file BAD-MD5 and must not be used. Output names: <split>__<module>.txt, the same as bed 2's.
Developer's approval for the fetch: 2026-11-28.
"""
import hashlib
import re
import sys
import tarfile
import urllib.request
from pathlib import Path

URL = 'https://storage.googleapis.com/mathematics-dataset/mathematics_dataset-v1.0.tar.gz'
MD5 = 'c5f9590beaf2d2445b55240ce0dab9a5'   # published ETag, matched by bed 2's stream on 2026-11-26
SIZE = 2333082954
KEEP = re.compile(r'^mathematics_dataset-v1\.0/(interpolate|extrapolate)/([a-z0-9_]+)\.txt$')


class Hashing:
    def __init__(self, raw):
        self.raw, self.md5, self.n = raw, hashlib.md5(), 0

    def read(self, k=-1):
        b = self.raw.read(k)
        self.md5.update(b)
        self.n += len(b)
        return b


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    log = open(out / 'stream.log', 'a', encoding='utf-8')

    def say(s):
        log.write(s + '\n')
        log.flush()

    req = urllib.request.Request(URL, headers={'User-Agent': 'dataset-fetch'})
    with urllib.request.urlopen(req, timeout=120) as resp:
        h = Hashing(resp)
        with tarfile.open(fileobj=h, mode='r|gz') as t:
            for m in t:
                g = KEEP.match(m.name)
                if not (g and m.isfile()):
                    continue
                data = t.extractfile(m).read()
                name = f'{g.group(1)}__{g.group(2)}.txt'
                (out / name).write_bytes(data)
                say(f'wrote {name} {len(data)} {hashlib.sha256(data).hexdigest()}')
        while h.read(1 << 20):
            pass
    md5 = h.md5.hexdigest()
    say(f'stream bytes {h.n} md5 {md5}')
    if md5 != MD5 or h.n != SIZE:
        (out / 'BAD-MD5').write_text(f'{h.n} {md5}\n', encoding='utf-8')
        say('MISMATCH: do not use these files')
        return 1
    say('OK')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
