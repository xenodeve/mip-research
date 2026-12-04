"""tools_b1_fresh.py: a FRESH B1 set nobody has read, for step 5 of the testing line (AGENTS.md, "The direction of testing": the best config
is confirmed on the final half and a fresh set nobody has read). MIP-Tools TL-gap (modules master plan). CPU only; no model, no network.

FIXED BEFORE ANY ROW WAS DRAWN (2026-12-04):
  generator  tools_b1_rows.py's own row_L / row_M / row_C / row_N, unchanged, with its register (seed 20261201, 60 harbours) and its two
             tools: register.json and tools.json stay byte-identical to the B1 files the arm and final halves ran with (checked by sha256
             against results/tools-b1/ids-scale2.json, and scale 2 is rebuilt here and compared to the same sha256 values first).
  seed       20261204 for the row draws only (the module's SEED is swapped after the register is built); every draw is still
             sha256("b1-<seed>|" + parts).
  sizes      the generator's SIZES, L 80, M 60, C 50, N 50 = 240 (the final half's realised mix was L 86, M 66, C 45, N 43, a hash split of
             the scale-2 pool; the generator's mix is taken, not the split's).
  ids        B1F-<family>-<nnn>, numbered in draw order within the family (no harness code parses B1 ids; rows carry `family`).
  exclusion  a candidate row is skipped when its question text or its semantic key equals any row of B1 --scale 2 (all 480 rows: arm half,
             final half, every TL rows file is a subset) or an earlier fresh row. Keys: L (harbour, field); M (op, field, sorted harbours);
             C the expression; N the question text. Candidates are drawn at i = 0, 1, 2, ... of each family until its size is met; the
             skips shift the wording balance, so per-wording counts are written to the ids file. Every `id` in an ids.jsonl under
             mip-work/bed4 that starts `B1-` must be one of the 480 (checked; only the id field is read).
  render     as rows-final-tools.jsonl was: tools_b1_tir4b.as_row(r, tools.json, 'register.json'), one json.dumps(r, ensure_ascii=False)
             per line, written the way tools_b1_tir4b writes its files; the render path is first checked by re-rendering scale 2's
             rows-final.jsonl and requiring it byte-equal to the existing rows-final-tools.jsonl.
  checks     asserts only (no row is printed): no duplicate question, L gold = the register's value, C's second route (row_C's assert).

Writes C:/Users/xenod/mip-work/tools-b1/rows-fresh-tools.jsonl (+ rows-fresh.jsonl, the generator's own rows with gold, beside it) and,
into the repository, ids, counts, seed and sha256 only (--ids). Prints counts only.

  python -I scripts/pc/tools_b1_fresh.py
"""
import argparse
import collections
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1].parent
FRESH_SEED = 20261204
PREFIX = 'B1F'


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / 'pc' / f'{name}.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def key(r):
    f = r['family']
    if f == 'L':
        return ('L',) + tuple(r['deps'][0])
    if f == 'M':
        op = r['wording'].split('-')[1]
        return ('M', op, r['deps'][0][1]) + tuple(sorted(d[0] for d in r['deps']))
    if f == 'C':
        return ('C', r['expr'])
    return ('N', r['question'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--s2', default='C:/Users/xenod/mip-work/modules-cpu/tools-b1-s2')
    ap.add_argument('--out', default='C:/Users/xenod/mip-work/tools-b1')
    ap.add_argument('--bed', default='C:/Users/xenod/mip-work/bed4')
    ap.add_argument('--ids', default=str(ROOT / 'results/tools-b1/fresh-ids.json'))
    a = ap.parse_args()
    s2, out = Path(a.s2), Path(a.out)
    gen, tir = load('tools_b1_rows'), load('tools_b1_tir4b')
    ref = json.loads((ROOT / 'results/tools-b1/ids-scale2.json').read_text(encoding='utf-8'))['files_sha256']

    # 1. the generator has not drifted: scale 2 rebuilt equals the files the halves ran with
    assert gen.SEED == 20261201
    reg, seen_rows = gen.build(2)
    assert len(seen_rows) == 480
    for n in ('rows-arm.jsonl', 'rows-final.jsonl', 'register.json', 'tools.json'):
        assert sha(s2 / n) == ref[n], n
    tmp = out / '_s2check'
    tmp.mkdir(exist_ok=True)
    gen.dump_jsonl(tmp / 'arm.jsonl', [r for r in seen_rows if r['half'] == 'arm'])
    gen.dump_jsonl(tmp / 'final.jsonl', [r for r in seen_rows if r['half'] == 'final'])
    assert sha(tmp / 'arm.jsonl') == ref['rows-arm.jsonl'] and sha(tmp / 'final.jsonl') == ref['rows-final.jsonl']
    assert sha(out / 'register.json') == ref['register.json']
    tools = json.loads((s2 / 'tools.json').read_text(encoding='utf-8'))

    # 2. the render path reproduces rows-final-tools.jsonl byte for byte
    fin = [json.loads(x) for x in (s2 / 'rows-final.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
    (tmp / 'final-tools.jsonl').write_text(''.join(json.dumps(tir.as_row(r, tools, 'register.json'), ensure_ascii=False) + '\n' for r in fin),
                                           encoding='utf-8')
    assert sha(tmp / 'final-tools.jsonl') == sha(out / 'rows-final-tools.jsonl'), 'render path differs from rows-final-tools.jsonl'
    for p in tmp.iterdir():
        p.unlink()
    tmp.rmdir()

    # 3. every B1 id run so far is one of the 480
    seen_ids = {r['id'] for r in seen_rows}
    run_ids, files = set(), 0
    for p in Path(a.bed).rglob('ids.jsonl'):
        files += 1
        for line in p.read_text(encoding='utf-8', errors='replace').splitlines():
            if '"id"' not in line:
                continue
            try:
                rid = json.loads(line).get('id')
            except ValueError:
                continue
            if isinstance(rid, str) and rid.startswith('B1-'):
                run_ids.add(rid.split('#')[0])
    outside = run_ids - seen_ids
    assert not outside, f'{len(outside)} run B1 ids outside the scale-2 pool'

    # 4. the fresh draw: the same register, the row draws on the new seed
    seen_q = {r['question'] for r in seen_rows}
    seen_k = {key(r) for r in seen_rows}
    gen.SEED = FRESH_SEED
    fresh, skipped, drawn = [], collections.Counter(), collections.Counter()
    for fam in 'LMCN':
        i, n = 0, 0
        while n < gen.SIZES[fam]:
            r = {'L': lambda: gen.row_L(reg, i), 'M': lambda: gen.row_M(reg, i), 'C': lambda: gen.row_C(i), 'N': lambda: gen.row_N(reg, i)}[fam]()
            i += 1
            drawn[fam] += 1
            r['family'] = fam
            k = key(r)
            if r['question'] in seen_q or k in seen_k:
                skipped[fam] += 1
                continue
            seen_q.add(r['question'])
            seen_k.add(k)
            n += 1
            r.update(id='%s-%s-%03d' % (PREFIX, fam, n), set='B1', family=fam, half='fresh')
            fresh.append(r)
    gen.SEED = 20261201
    assert len({r['question'] for r in fresh}) == len(fresh) == 240
    for r in fresh:
        if r['family'] == 'L':
            (A, f), = r['deps']
            assert r['answer'] == str(reg[A][f])
    old_q = {r['question'] for r in seen_rows}
    overlap = dict(ids=len({r['id'] for r in fresh} & (seen_ids | run_ids)), questions=sum(r['question'] in old_q for r in fresh),
                   keys=sum(key(r) in {key(s) for s in seen_rows} for r in fresh))
    assert not any(overlap.values()), overlap

    gen.dump_jsonl(out / 'rows-fresh.jsonl', fresh)
    rendered = [tir.as_row(r, tools, 'register.json') for r in fresh]
    (out / 'rows-fresh-tools.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rendered), encoding='utf-8')

    cs = [r for r in fresh if r['family'] == 'C']
    rec = dict(
        what='B1 fresh set (step 5 of the testing line): never read, never run', script='scripts/pc/tools_b1_fresh.py',
        generator='scripts/pc/tools_b1_rows.py (unchanged; register seed 20261201)', row_seed=FRESH_SEED, id_prefix=PREFIX,
        sizes=gen.SIZES, counts={f: sum(r['family'] == f for r in fresh) for f in 'LMCN'},
        wordings=dict(sorted(collections.Counter(r['wording'] for r in fresh).items())),
        drawn=dict(drawn), skipped_as_seen=dict(skipped),
        one_fixed_computation=dict(C=[sum(bool(r['one_fixed_computation']) for r in cs), len(cs)], share_of_240=sum(bool(r['one_fixed_computation']) for r in cs)),
        kqa_rows=sum(r.get('suite') == 'kqa' for r in rendered),
        exclusion=dict(pool='B1 --scale 2, 480 rows (arm 240 + final 240)', run_ids_files=files, run_b1_ids=len(run_ids), run_ids_outside_pool=0),
        overlap=overlap,
        files_sha256={'rows-fresh-tools.jsonl': sha(out / 'rows-fresh-tools.jsonl'), 'rows-fresh.jsonl': sha(out / 'rows-fresh.jsonl'),
                      'register.json': sha(out / 'register.json'), 'tools.json': sha(s2 / 'tools.json')},
        render_check='scale-2 rows-final.jsonl re-rendered byte-equal to rows-final-tools.jsonl',
        ids={f: [r['id'] for r in fresh if r['family'] == f] for f in 'LMCN'})
    Path(a.ids).write_text(json.dumps(rec, indent=1) + '\n', encoding='utf-8')
    print('fresh', len(fresh), json.dumps(rec['counts']), 'skipped', json.dumps(rec['skipped_as_seen']), 'overlap', json.dumps(overlap),
          'run B1 ids', len(run_ids), 'in', files, 'files', 'C fixed', rec['one_fixed_computation']['C'])


if __name__ == '__main__':
    main()
