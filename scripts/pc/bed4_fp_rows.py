"""bed4_fp_rows.py: the first-pass rows of bed 4 rebuilt from the ids already drawn (results/bed4/ids.json `firstpass`) and the DeepMind
module files, on a machine that does not hold the rows bed4_rows.py wrote (the move of 2026-11-28). Nothing is drawn again: each id
`<name>-<i>` is the module file's question line 2i and answer line 2i + 1, the prompt line the one bed4_rows.FIRST_PASS gives the name.
The rows (question and gold) are written outside the repository. CPU only; no model, no network.

  python -I scripts/pc/bed4_fp_rows.py --dm-dir DIR --out DIR [--ids results/bed4/ids.json] [--names dm_linear_1d dm_mixed_longer ...]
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dm-dir', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--ids', default=str(ROOT / 'results' / 'bed4' / 'ids.json'))
    ap.add_argument('--names', nargs='*', default=['dm_linear_1d', 'dm_mixed_longer', 'dm_mul_div_longer'])
    a = ap.parse_args()
    ids = json.load(open(a.ids, encoding='utf-8'))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in build(ids, a.dm_dir, a.names).items():
        (out / f'{name}.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
        print(name, len(rows), 'rows ->', out / f'{name}.jsonl')


if __name__ == '__main__':
    main()
