"""bed4_fp_de.py: draw bed 4's first passes FP-d and FP-e from the DeepMind module files streamed on 2026-11-28 (dm_stream.py),
and count FP-e's four candidate modules on the questions alone. CPU only; no model, no network. Plan:
docs/plans/2026-11-27-per-arm-bed-plan.md section 6 (FP-d, FP-e) and section 11.

Rules, fixed on 2026-11-28 before any row of these modules was read:
  ids      `dm_<name>-<index>`, index = the question's pair index in its module file (as frozen_rows.py and bed4_rows.py).
  excluded every id in stored work (fresh_rows.seen_ids over --seen), and the seed-0 rows frozen_rows.py drew from
           `extrapolate/arithmetic__div_big` (fresh_rows.USED_SEED0).
  seed     per name `random.Random('bed4-fp-<name>')`, the same scheme as bed4_rows.py's first passes.
  FP-d     `dm_div_big` 80, `dm_simplify_surd` 15, `dm_swr_p_sequence` 15 (the plan's counts), bed 2's neutral line: FP-d's reference
           arm is the stack, and the stack's misses that motivate it (frozen10, 4 of 15 `div_big` questions) were recorded under that
           line.
  FP-e     30 rows from each of the plan's four candidates, `numbers__gcd_composed`, `numbers__div_remainder_composed`,
           `algebra__linear_2d_composed`, `polynomials__evaluate_composed` (all interpolate), bed 2's neutral line. The plan runs two
           of them; they are chosen by this census of the drawn questions, by a rule written here first:
             - a module is dropped when the rule scorer does not give its own gold right on every drawn row (`exact_score.score` on
               a reply `</think>` + `\\boxed{gold}`): its score could not be read;
             - a module is dropped when --system-route (a) answers a third of its drawn rows or more: FP-e is for questions that
               are not one fixed computation, and a row route (a) answers is one;
             - of the rest, the two with the most rows whose question form the trust gate trusts (`trust_gate.form_of` in
               TRUSTED_FORMS: the forms `--wrong-path` and the closes can act on), ties in the order listed above.
           Fewer than two left: none is chosen and the developer decides.
Writes the rows (question and gold) outside the repository (--out/fp-d/*.jsonl, --out/fp-e/*.jsonl) and only ids, modules and the
census counts into the repository (--ids).

  python -I scripts/pc/bed4_fp_de.py --dm-dir ~/mip-work/dm-v1.0-full --seen ~/mip-work results --out ~/mip-work/bed4/firstpass
         --ids results/bed4/ids-fp-de.json
"""
import argparse
import importlib.util
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
FP_D = {'dm_div_big': ('extrapolate/arithmetic__div_big', 80),
        'dm_simplify_surd': ('interpolate/arithmetic__simplify_surd', 15),
        'dm_swr_p_sequence': ('interpolate/probability__swr_p_sequence', 15)}
FP_E = {'dm_gcd_composed': ('interpolate/numbers__gcd_composed', 30),
        'dm_div_remainder_composed': ('interpolate/numbers__div_remainder_composed', 30),
        'dm_linear_2d_composed': ('interpolate/algebra__linear_2d_composed', 30),
        'dm_poly_evaluate_composed': ('interpolate/polynomials__evaluate_composed', 30)}
SKIP = ('dm-v1.0-full', 'dm-stream')   # the module files themselves and the stream script hold no stored work


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def draw(fr, dm_dir, seen, name, module, n):
    lines = (Path(dm_dir) / (module.replace('/', '__') + '.txt')).read_text(encoding='utf-8').splitlines()
    count = len(lines) // 2
    used = set(random.Random(0).sample(range(count), min(40, count))) if module in fr.USED_SEED0 else set()
    used |= {int(i.rsplit('-', 1)[1]) for i in seen if i.rsplit('-', 1)[0] == name}
    pool = [i for i in range(count) if i not in used]
    pick = sorted(random.Random(f'bed4-fp-{name}').sample(pool, n))
    rows = [dict(id=f'{name}-{i}', suite='arith', group=name, module=module, question=lines[2 * i].strip() + fr.SUFFIX_ANY,
                 answer=lines[2 * i + 1].strip()) for i in pick]
    return rows, len(pool)


def census(rows):
    from tools.igc import trust_gate as tg
    from tools.igc.exact_score import score
    from tools.test_review_1126 import route_a
    c = Counter(rows=len(rows))
    for r in rows:
        q = r['question']
        form = tg.form_of(q)
        c['form: ' + form] += 1
        c['trusted form'] += form in tg.TRUSTED_FORMS
        c['route (a) answers'] += route_a(q) is not None
        s = score('</think>\n\\boxed{' + r['answer'] + '}', r['answer'])   # a reply after the thinking, as tir4b scores it
        c['scorer reads its gold right'] += s['verdict'] == 'right'
    return dict(c)


def choose(counts):
    keep = [k for k, c in counts.items()
            if c['scorer reads its gold right'] == c['rows'] and 3 * c['route (a) answers'] < c['rows']]
    order = list(FP_E)
    keep.sort(key=lambda k: (-counts[k]['trusted form'], order.index(k)))
    return keep[:2] if len(keep) >= 2 else []


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--dm-dir', required=True)
    ap.add_argument('--seen', nargs='+', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--ids', required=True)
    a = ap.parse_args(argv)
    fr = _load('fresh_rows_for_fp_de', ROOT / 'scripts' / 'pc' / 'fresh_rows.py')
    skip = [a.out, a.ids] + [str(Path(s) / k) for s in a.seen for k in SKIP]
    seen, files = fr.seen_ids(a.seen, skip=skip)
    out = Path(a.out)
    ids = dict(rule=__doc__.split('Rules')[1].split('Writes')[0].strip(), seen=dict(ids=len(seen), files=files), fp_d={}, fp_e={})
    every = []
    for part, spec in (('fp_d', FP_D), ('fp_e', FP_E)):
        d = out / part.replace('_', '-')
        d.mkdir(parents=True, exist_ok=True)
        for name, (module, n) in spec.items():
            rows, unseen = draw(fr, a.dm_dir, seen, name, module, n)
            every += [r['id'] for r in rows]
            (d / f'{name}.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
            ids[part][name] = dict(module=module, unseen=unseen, drawn=[r['id'] for r in rows], census=census(rows))
    assert len(set(every)) == len(every), 'duplicate ids'
    assert not set(every) & seen, sorted(set(every) & seen)[:5]
    ids['fp_e_chosen'] = choose({k: v['census'] for k, v in ids['fp_e'].items()})
    Path(a.ids).write_text(json.dumps(ids, indent=1) + '\n', encoding='utf-8')
    print('seen', ids['seen'])
    for part in ('fp_d', 'fp_e'):
        for k, v in ids[part].items():
            print(part, k, 'unseen', v['unseen'], 'drawn', len(v['drawn']), v['census'])
    print('fp_e chosen by the rule:', ids['fp_e_chosen'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
