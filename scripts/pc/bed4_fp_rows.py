"""bed4_fp_rows.py: the first-pass rows of bed 4 rebuilt from the ids already drawn (results/bed4/ids.json `firstpass`) and the DeepMind
module files, on a machine that does not hold the rows bed4_rows.py wrote (the move of 2026-11-28). Nothing is drawn again: each id
`<name>-<i>` is the module file's question line 2i and answer line 2i + 1, the prompt line the one bed4_rows.FIRST_PASS gives the name.
The rows (question and gold) are written outside the repository. CPU only; no model, no network.

  python -I scripts/pc/bed4_fp_rows.py --dm-dir DIR --out DIR [--ids results/bed4/ids.json] [--names dm_linear_1d dm_mixed_longer ...]
  python -I scripts/pc/bed4_fp_rows.py --dm-dir DIR --out DIR --fp-de results/bed4/ids-fp-de.json   (FP-d and FP-e's chosen modules)
  python -I scripts/pc/bed4_fp_rows.py --math500 FILE --out DIR                                     (FP-c: MATH-500 L3-L4, by id)
FP-d and FP-e take bed 2's neutral line (bed4_fp_de.py's rule); FP-c's question is MATH-500's problem and its gold normalised as
bed4_rows.py wrote it. MATH level 5 is never read: a row whose level is not 3 or 4 is refused by id before its text is kept.
"""
import argparse
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _rows_module():
    spec = importlib.util.spec_from_file_location('bed4_rows_for_fp', ROOT / 'scripts' / 'pc' / 'bed4_rows.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build(ids, dm_dir, names):
    b4 = _rows_module()
    any_suffix = '\n\nPut the final answer in \\boxed{} at the end.'   # bed 2's neutral line (fresh_rows.SUFFIX_ANY)
    out = {}
    for name in names:
        rec = ids['firstpass'][name]
        module, n, prompt = b4.FIRST_PASS[name]
        if module != rec['module']:
            raise SystemExit(f'{name}: the module on record is {rec["module"]}, bed4_rows says {module}')
        lines = (Path(dm_dir) / (module.replace('/', '__') + '.txt')).read_text(encoding='utf-8').splitlines()
        rows = []
        for rid in rec['drawn']:
            i = int(rid.rsplit('-', 1)[1])
            rows.append(dict(id=rid, suite='arith', group=name, module=module,
                             question=lines[2 * i].strip() + (prompt if prompt else any_suffix), answer=lines[2 * i + 1].strip()))
        if len(rows) != n:
            raise SystemExit(f'{name}: {len(rows)} ids on record, the plan says {n}')
        out[name] = rows
    return out


def build_de(fp_de, dm_dir):
    any_suffix = '\n\nPut the final answer in \\boxed{} at the end.'   # bed 2's neutral line (bed4_fp_de.py)
    out = {}
    for part in ('fp_d', 'fp_e'):
        names = fp_de[part].keys() if part == 'fp_d' else fp_de['fp_e_chosen']
        for name in names:
            rec = fp_de[part][name]
            lines = (Path(dm_dir) / (rec['module'].replace('/', '__') + '.txt')).read_text(encoding='utf-8').splitlines()
            rows = []
            for rid in rec['drawn']:
                i = int(rid.rsplit('-', 1)[1])
                rows.append(dict(id=rid, suite='arith', group=name, module=rec['module'],
                                 question=lines[2 * i].strip() + any_suffix, answer=lines[2 * i + 1].strip()))
            out[f'{part}-{name}'] = rows
    return out


def build_math(ids, math500):
    import sys
    sys.path.insert(0, str(ROOT))
    from tools.igc.external_score import question_id
    from tools.igc.standard_score import normalize_math
    want = {x['id']: x['level'] for x in ids['firstpass']['math500-l3l4']['drawn']}
    rows = []
    for line in open(math500, encoding='utf-8'):
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get('level') not in (3, 4):
            continue   # level 5 (and the rest) never kept
        i = question_id('stdmath', r['problem'])
        if i in want:
            rows.append(dict(id=i, suite='stdmath', group=f"math500-l{r['level']}", question=r['problem'],
                             answer=normalize_math(str(r['answer']))))
    if len(rows) != len(want):
        raise SystemExit(f'FP-c: {len(rows)} of {len(want)} ids found')
    return {'fp_c-math500-l3l4': sorted(rows, key=lambda r: r['id'])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dm-dir')
    ap.add_argument('--fp-de', help='results/bed4/ids-fp-de.json: build FP-d and FP-e instead')
    ap.add_argument('--math500', help='MATH-500 test.jsonl: build FP-c instead')
    ap.add_argument('--out', required=True)
    ap.add_argument('--ids', default=str(ROOT / 'results' / 'bed4' / 'ids.json'))
    ap.add_argument('--names', nargs='*', default=['dm_linear_1d', 'dm_mixed_longer', 'dm_mul_div_longer'])
    a = ap.parse_args()
    ids = json.load(open(a.ids, encoding='utf-8'))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.math500:
        built = build_math(ids, a.math500)
    elif a.fp_de:
        built = build_de(json.load(open(a.fp_de, encoding='utf-8')), a.dm_dir)
    else:
        built = build(ids, a.dm_dir, a.names)
    for name, rows in built.items():
        (out / f'{name}.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
        print(name, len(rows), 'rows ->', out / f'{name}.jsonl')


if __name__ == '__main__':
    main()
