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
  python scripts/pc/py4e_final_prep.py rows-pinned --source F --sha256 FULL --salt S --chunks N [--ids-sha16 H] --out O
              (PY4f, scripts/pc/py4f_stage1.sh: a rows file the read rules' addendum pinned, in its own salt's order)
"""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path


# Fixed before any final row was read (2026-12-05, the master agent's brief for this run): the salt that orders the 204 rows, and the
# number of chunks. 4 chunks of 51 rows: the first pass of a chunk (51 q x 2 seeds = 102 answers) is about 1.0-1.5 h on the RTX 5060 Ti
# at the measured 140-161 tok/s and 6.5-9.3k tokens an answer (fp-p1-control / fp-p1-py4b, fp-py4cf-control), so a stop loses at most
# one chunk.
SALT = 'py4e-final-1205:'
CHUNKS = 4


def read_rows(path):
    return [json.loads(ln) for ln in Path(path).read_text(encoding='utf-8').splitlines() if ln.strip()]


def order_key(i, salt=SALT):
    return hashlib.sha256((salt + i).encode('utf-8')).hexdigest()


def ids_hash(ids):
    return hashlib.sha256('\n'.join(sorted(ids)).encode('utf-8')).hexdigest()[:16]


def split_rows(final, used_ids, chunks=CHUNKS, salt=SALT):
    """The final half less the used ids, in `salt` order (PY4e's SALT by default), and its chunks (sizes differ by at most one)."""
    ids = [r['id'] for r in final]
    if len(set(ids)) != len(ids):
        raise ValueError('the final half holds a repeated id')
    missing = set(used_ids) - set(ids)
    if missing:
        raise ValueError(f'{len(missing)} used ids are not in the final half')
    rest = sorted((r for r in final if r['id'] not in set(used_ids)), key=lambda r: order_key(r['id'], salt))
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


def cmd_rows_pinned(a):
    """PY4f's rows (scripts/pc/py4f_stage1.sh): a rows file whose full sha256 the read rules' addendum pinned, checked before anything
    is read, in sha256(salt + id) order, in `chunks` chunks; the ids hash must be the pinned one. PY4e's `rows` (its salt, gen-final's
    check, the 40 used) is unchanged."""
    src = Path(a.source)
    got = hashlib.sha256(src.read_bytes()).hexdigest()
    if got != a.sha256.lower():
        raise SystemExit(f'{src.name} sha256 {got[:16]} is not the pinned {a.sha256[:16]}: stop')
    rest, parts = split_rows(read_rows(src), [], chunks=a.chunks, salt=a.salt)
    h = ids_hash([r['id'] for r in rest])
    if a.ids_sha16 and h != a.ids_sha16:
        raise SystemExit(f'the ids hash {h} is not the pinned {a.ids_sha16}: stop')
    out = Path(a.out)
    dump(out, rest)
    names = []
    for k, part in enumerate(parts):
        p = out.with_name(f'{out.stem}-c{k:02d}{out.suffix}')
        dump(p, part)
        names.append(dict(file=str(p), questions=len(part), ids_sha256_16=ids_hash([r['id'] for r in part]),
                          file_sha256_16=hashlib.sha256(p.read_bytes()).hexdigest()[:16]))
    s = dict(source_sha256_16=got[:16], rows=len(rest), rows_ids_sha256_16=h, salt=a.salt, file=str(out),
             file_sha256_16=hashlib.sha256(out.read_bytes()).hexdigest()[:16], chunks=names,
             by_suite=dict(Counter(r.get('suite') for r in rest)), by_family=dict(Counter(r.get('family') for r in rest)))
    print(json.dumps(s, indent=1))
    return s


def cmd_smoke_rows(a):
    rows = {r['id']: r for r in read_rows(a.rows)}
    missing = [i for i in a.ids if i not in rows]
    if missing:
        raise SystemExit(f'not in {a.rows}: {missing}')
    dump(a.out, [rows[i] for i in a.ids])
    print(json.dumps(dict(file=a.out, rows=len(a.ids), ids=a.ids)))


def use_tree(tree):
    """tools.igc from the frozen tree (as py4d_fork.use_tree): the box records feed the fork arms' code_box, so they come from the
    code under test, never from the runner's repository. Returns the code_check module's file."""
    sys.path.insert(0, str(Path(tree).resolve()))
    for m in [m for m in sys.modules if m == 'tools' or m.startswith('tools.')]:
        del sys.modules[m]
    from tools.igc import code_check as CC
    if Path(tree).resolve() not in Path(CC.__file__).resolve().parents:
        raise SystemExit(f'code_check loaded from {CC.__file__}, not from the tree {tree}')
    return CC


def not_banked_of(banks):
    """{(id, sample): reason} of the answers a bank refused at the cut, read from the summary written beside each bank (`<bank>.json`,
    its `not_banked` list: py4d_fork.bank and py4e_followup.bank-right write it); a missing summary or a bank with none adds nothing.
    Two banks refusing the same answer for different reasons give both, joined by ' + '."""
    got = {}
    for b in banks:
        s = Path(b).with_suffix('.json')
        if not s.exists():
            continue
        for x in json.loads(s.read_text(encoding='utf-8')).get('not_banked') or ():
            i, n = x['key'].rsplit('#', 1)
            k = (i, int(n))
            got[k] = x['reason'] if got.get(k) in (None, x['reason']) else got[k] + ' + ' + x['reason']
    return got


def refused_outside(recs, banked, refused):
    """Every answer of `recs` that a bank refused at the cut and that no bank holds, armed or not, counted by reason."""
    got = Counter()
    for rec in recs:
        key = (rec['id'], int(rec.get('sample', 0)))
        if key in refused and key not in banked:
            got[refused[key]] += 1
    return got


def cmd_outside(a):
    """Armed answers of the reference's first pass that neither bank holds (the brief's "a tie by construction" holds only for the
    answers where the ban cannot arm): counts by finish and rule outcome, ids only."""
    CC = use_tree(a.tree)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import py4d_fork as F
    from py4e_followup import _thinking_of
    rows = {r['id']: r for r in read_rows(a.rows)}
    box = json.loads(Path(a.box).read_text(encoding='utf-8'))
    banked = set()
    for b in a.banks:
        if Path(b).exists():
            banked |= {(r['id'], int(r['sample'])) for r in read_rows(b)}
    refused = not_banked_of(a.banks)   # the answers a bank did not bank, with the reason (an empty reply, a second </think>, ...)
    tally, outside, reasons, refused_all = Counter(), [], Counter(), Counter()
    for d in a.arm_dirs:
        recs = json.loads((Path(d) / 'records.json').read_text(encoding='utf-8'))
        refused_all += refused_outside(recs, banked, refused)
        for rec in recs:
            key, b = (rec['id'], int(rec.get('sample', 0))), box.get(rec['id'])
            v = CC.box_value(b) if b else CC.UNREAD
            if v is CC.UNREAD:
                tally['no usable box value'] += 1
                continue
            if CC.unordered(v):
                tally['not armed: box value holds a dict or a set'] += 1
                continue
            falses = CC.false_values(_thinking_of(rec), F.step_backs(rec) + list(rec.get('events') or ()), b,
                                     rows[rec['id']].get('question') or '')
            if not falses:
                tally['not armed: no value proved false'] += 1
                continue
            where = 'in a bank' if key in banked else 'armed, in no bank'
            tally[f"{where}, finish {rec.get('finish')}, {'right' if rec.get('right') else 'wrong'}"] += 1
            if key not in banked:
                outside.append(f'{key[0]}#{key[1]}')
                if key in refused:
                    reasons[refused[key]] += 1
    s = dict(answers=sum(tally.values()), by=dict(tally), armed_outside=len(outside),
             armed_outside_questions=len({k.split('#')[0] for k in outside}),
             armed_outside_not_banked=dict(reasons),   # of armed_outside: refused by a bank at the cut, by reason (the rest: finish, ...)
             not_banked_outside=dict(refused_all),   # every answer a bank refused at the cut and no bank holds, armed or not, by reason
             armed_outside_ids=sorted(outside))
    if a.out:
        Path(a.out).write_text(json.dumps(s, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in s.items() if k != 'armed_outside_ids'}, indent=1))


def cmd_box(a):
    CC = use_tree(a.tree)
    print(f'code_check from {CC.__file__}', flush=True)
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
    q = sub.add_parser('rows-pinned', help='a rows file pinned by its full sha256, in sha256(salt + id) order, in chunks (PY4f)')
    q.add_argument('--source', required=True)
    q.add_argument('--sha256', required=True, help='the full sha256 the read rules pinned')
    q.add_argument('--salt', required=True)
    q.add_argument('--chunks', type=int, required=True)
    q.add_argument('--ids-sha16', default='', help='the pinned ids hash (sha256 of the sorted ids joined by a newline, 16 hex)')
    q.add_argument('--out', required=True)
    s = sub.add_parser('smoke-rows')
    s.add_argument('--rows', required=True)
    s.add_argument('--ids', nargs='+', required=True)
    s.add_argument('--out', required=True)
    b = sub.add_parser('box')
    b.add_argument('--rows', required=True)
    b.add_argument('--cache', required=True)
    b.add_argument('--tree', required=True, help='the frozen tree whose code_check makes the records')
    o = sub.add_parser('outside')
    o.add_argument('--tree', required=True)
    o.add_argument('--arm-dirs', nargs='+', required=True)
    o.add_argument('--rows', required=True)
    o.add_argument('--box', required=True)
    o.add_argument('--banks', nargs='+', required=True)
    o.add_argument('--out')
    a = p.parse_args(argv)
    return {'rows': cmd_rows, 'rows-pinned': cmd_rows_pinned, 'smoke-rows': cmd_smoke_rows, 'box': cmd_box, 'outside': cmd_outside}[a.cmd](a)


if __name__ == '__main__':
    main()
