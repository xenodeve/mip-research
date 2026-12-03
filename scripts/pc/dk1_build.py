"""dk1_build.py: build DK1's atom table and index from a directory of `wikimedia/wikipedia` parquet files (plan
docs/plans/2026-12-02-modules-master-plan.md, DK1; code tools/dk1/). CPU only, no model, no network. Resumable: run it again after a
stop and it goes on from the first file not marked done in <out>/progress.json. The dump is untrusted data, read by pyarrow only;
run with `python -I`.

  python -I scripts/pc/dk1_build.py --dump D:/dk1/wikipedia-20231101.en --out D:/dk1/store --dump-name 20231101.en
  python -I scripts/pc/dk1_build.py --fixture --dump <tmp>/dump --out <tmp>/store      # invented articles, end to end
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.dk1 import fixture, store  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dump', required=True, help='directory of the dump parquet files')
    ap.add_argument('--out', required=True, help='store directory (atoms/, keys/, index/, progress.json)')
    ap.add_argument('--dump-name', default='20231101.en')
    ap.add_argument('--fixture', action='store_true', help='write the invented articles into --dump first')
    a = ap.parse_args()
    if a.fixture:
        fixture.write_dump(a.dump)
        a.dump_name = 'fixture'
    t0 = time.time()
    progress = store.build(a.dump, a.out, a.dump_name)
    done = progress['done']
    print('files', len(done), 'atoms', sum(v['atoms'] for v in done.values()), 'keys', sum(v['keys'] for v in done.values()),
          'seconds', round(time.time() - t0, 1))


if __name__ == '__main__':
    sys.exit(main())
