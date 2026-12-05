"""py4e_final_prep.py: the CPU stages of PY4e's measurement on the unread py2gen final half (modules master plan, row PY4e: "the
measurement rows are the 204 unread py2gen-final questions"). No model, no engine. Every output to the terminal is a count, a hash
or a path: no program, input, gold or box value is printed (the files written hold them and stay outside the repository).

  rows        gen-final.jsonl (py2_gen.py's final half, its sha256 checked against results/modules-1201/py2-bed.json before anything
              is read) less the 40 questions PY4 (c) spent (rows-py4c-final40.jsonl): the 204 rows, in the order of
              sha256(SALT + id), written whole and in CHUNKS chunks (a first pass that stops is restarted per chunk).
  smoke-rows  the named development rows (ids) from a rows file, for the smoke that runs every stage before a final row is used.
  box         the box record of every row (code_check.BoxOracle, as tir4b prepares arm.code_box: the question's own program, two runs
              in the AppContainer box), resumable into a cache; prints the status counts.

  python scripts/pc/py4e_final_prep.py rows --gen-final G --used U --bed-json results/modules-1201/py2-bed.json --out O
  python scripts/pc/py4e_final_prep.py box --rows R --cache C
"""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# Fixed before any final row was read (2026-12-05, the master agent's brief for this run): the salt that orders the 204 rows, and the
# number of chunks. 4 chunks of 51 rows: the first pass of a chunk (51 q x 2 seeds = 102 answers) is about 1.0-1.5 h on the RTX 5060 Ti
# at the measured 140-161 tok/s and 6.5-9.3k tokens an answer (fp-p1-control / fp-p1-py4b, fp-py4cf-control), so a stop loses at most
# one chunk.
SALT = 'py4e-final-1205:'
CHUNKS = 4


def read_rows(path):
    return [json.loads(ln) for ln in Path(path).read_text(encoding='utf-8').splitlines() if ln.strip()]


def order_key(i):
    return hashlib.sha256((SALT + i).encode('utf-8')).hexdigest()


def ids_hash(ids):
    return hashlib.sha256('\n'.join(sorted(ids)).encode('utf-8')).hexdigest()[:16]


def split_rows(final, used_ids, chunks=CHUNKS):
    """The final half less the used ids, in SALT order, and its chunks (sizes differ by at most one)."""
    ids = [r['id'] for r in final]
    if len(set(ids)) != len(ids):
        raise ValueError('the final half holds a repeated id')
    missing = set(used_ids) - set(ids)
    if missing:
        raise ValueError(f'{len(missing)} used ids are not in the final half')
    rest = sorted((r for r in final if r['id'] not in set(used_ids)), key=lambda r: order_key(r['id']))
    n = len(rest)
    bounds = [round(k * n / chunks) for k in range(chunks + 1)]
    return rest, [rest[bounds[k]:bounds[k + 1]] for k in range(chunks)]


def dump(path, rows):
    Path(path).write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8', newline='\n')


def cmd_rows(a):
    gen = Path(a.gen_final)
    want = json.loads(Path(a.bed_json).read_text(encoding='utf-8'))['files_sha256']['gen-final.jsonl']
    got = hashlib.sha256(gen.read_bytes()).hexdigest()
    if got != want:
        raise SystemExit(f'gen-final.jsonl sha256 {got[:16]} is not py2-bed.json\'s {want[:16]}: stop')
    final, used = read_rows(gen), [r['id'] for r in read_rows(a.used)]
    rest, parts = split_rows(final, used)
    out = Path(a.out)
    dump(out, rest)
    names = []
    for k, part in enumerate(parts):
        p = out.with_name(f'{out.stem}-c{k:02d}{out.suffix}')
        dump(p, part)
        names.append(dict(file=str(p), questions=len(part), ids_sha256_16=ids_hash([r['id'] for r in part])))
    print(json.dumps(dict(gen_final_sha256_16=got[:16], final_half=len(final), used=len(used), rows=len(rest),
                          rows_ids_sha256_16=ids_hash([r['id'] for r in rest]), salt=SALT, file=str(out), chunks=names,
                          by_suite=dict(Counter(r.get('suite') for r in rest)), by_family=dict(Counter(r.get('family') for r in rest))),
                     indent=1))


def cmd_smoke_rows(a):
    rows = {r['id']: r for r in read_rows(a.rows)}
    missing = [i for i in a.ids if i not in rows]
    if missing:
        raise SystemExit(f'not in {a.rows}: {missing}')
    dump(a.out, [rows[i] for i in a.ids])
    print(json.dumps(dict(file=a.out, rows=len(a.ids), ids=a.ids)))


def cmd_box(a):
    sys.path.insert(0, str(ROOT))
    from tools.igc import code_check as CC
    rows = read_rows(a.rows)
    cache = Path(a.cache)
    box = json.loads(cache.read_text(encoding='utf-8')) if cache.exists() else {}
    todo = [r for r in rows if r['id'] not in box]
    if todo:
        oracle = CC.BoxOracle()
        try:
            for n, r in enumerate(todo):
                box[r['id']] = oracle.record(r['question'], r['id'])
                cache.write_text(json.dumps(box), encoding='utf-8')
                if (n + 1) % 25 == 0:
                    print(f'box {n + 1}/{len(todo)}', flush=True)
        finally:
            oracle.close()
    mine = [box[r['id']] for r in rows]
    print(json.dumps(dict(cache=str(cache), rows=len(rows), new=len(todo), status=dict(Counter(b.get('status') for b in mine)),
                          usable=sum(CC.box_value(b) is not CC.UNREAD for b in mine),
                          not_armed_dict_or_set=sum(CC.box_value(b) is not CC.UNREAD and CC.unordered(CC.box_value(b)) for b in mine))))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('rows')
    r.add_argument('--gen-final', required=True)
    r.add_argument('--used', required=True, help='rows already spent on the final half (rows-py4c-final40.jsonl)')
    r.add_argument('--bed-json', required=True, help='results/modules-1201/py2-bed.json (the files_sha256 of gen-final.jsonl)')
    r.add_argument('--out', required=True)
    s = sub.add_parser('smoke-rows')
    s.add_argument('--rows', required=True)
    s.add_argument('--ids', nargs='+', required=True)
    s.add_argument('--out', required=True)
    b = sub.add_parser('box')
    b.add_argument('--rows', required=True)
    b.add_argument('--cache', required=True)
    a = p.parse_args(argv)
    return {'rows': cmd_rows, 'smoke-rows': cmd_smoke_rows, 'box': cmd_box}[a.cmd](a)


if __name__ == '__main__':
    main()
