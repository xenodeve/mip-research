"""collect_counts.py: count-level records for paper 1 (O5 (a), (b)), read from the work folder; no gold, value or reply text written.

    python scripts/paper1/collect_counts.py [--work C:/Users/xenod/mip-work] [--out results/paper1]

Writes two files:
- a100-arms-counts.json: the A100 arms of mip-research#19 (4B bf16 · vLLM · A100): the fresh 120 (I10) and the loop rows (24 q x 2),
  plus `--loop-value` (loop-lcabd, 5 q x 4). Per arm: answers, distinct q, right by the rule stored at the run and by the current rule
  (`tools.igc.select_rows.right` on the stored reply), finishes, tokens, event kinds counted. Pairs by (id, sample) where stated.
- bx-arm-half-counts.json: `bx-vcc` and `bx-wp-check` against the first-pass control on the bed 4 arm half (`mul_div_longer`,
  RTX 4070 SUPER; 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer), from the pairing folder `bed4/pair-w4b-4070`, rule as stored.

Never opened: verdicts.json, triage.json, reader logs. Read from records.json: id, sample, right, finish, tokens, the reply (only to
score it by the rule, never written) and the kinds of events (never their values).
"""
import argparse
import json
import sys
from collections import Counter
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc.select_rows import right as rule_right  # noqa: E402


def sign_p(a, b):
    """One-sided sign test, P(X >= a) with X ~ Bin(a + b, 1/2)."""
    n = a + b
    return round(sum(comb(n, k) for k in range(a, n + 1)) / 2 ** n, 4) if n else 1.0


def rows_of(work, names):
    rows = {}
    for name in names:
        for line in (work / 'a100' / name).read_text(encoding='utf-8').splitlines():
            if line.strip():
                r = json.loads(line)
                rows[r['id']] = r
    return rows


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def fam(rid):
    return 'MATH-500' if rid.startswith('stdmath') else 'DeepMind'


def arm_counts(recs, rows, keep=None):
    if keep is not None:
        recs = [r for r in recs if r['id'] in keep]
    now = {f"{r['id']}#{r['sample']}": bool(rule_right(rows[r['id']], r['text'])) for r in recs}
    return {
        'answers': len(recs),
        'questions': len({r['id'] for r in recs}),
        'right_rule_now': sum(now.values()),
        'right_rule_stored': sum(bool(r['right']) for r in recs),
        'right_rule_now_by_family': dict(sorted(Counter(fam(r['id']) for r in recs if now[f"{r['id']}#{r['sample']}"]).items())),
        'right_rule_stored_by_family': dict(sorted(Counter(fam(r['id']) for r in recs if r['right']).items())),
        'finishes': dict(Counter(r['finish'] for r in recs)),
        'tokens': sum(r.get('tokens', 0) for r in recs),
        'event_kinds': dict(Counter(e['kind'] for r in recs for e in r['events'])),
        'answers_with_event': {k: sum(1 for r in recs if any(e['kind'] == k for e in r['events']))
                               for k in sorted({e['kind'] for r in recs for e in r['events']})},
    }, now


def pairs(a, b):
    keys = sorted(set(a) & set(b))
    ao = sum(1 for k in keys if a[k] and not b[k])
    bo = sum(1 for k in keys if b[k] and not a[k])
    return {'pairs': len(keys), 'questions': len({k.split('#')[0] for k in keys}), 'arm_only': ao, 'ref_only': bo,
            'p_one_sided': sign_p(ao, bo)}


def a100(work):
    rows = rows_of(work, ('fresh-rows.jsonl', 'loop-rows.jsonl', 'd-rows.jsonl'))
    loop_ids = set(rows_of(work, ('loop-rows.jsonl',)))
    out = {'label': '4B bf16 · vLLM · A100 (Qwen3.5-4B, tir4b on vLLM 0.33, Colab A100, T 0.6, full 262,144 context, '
                    'max_tokens 0 in every arm.json)',
           'source': 'C:/Users/xenod/mip-work/a100/out/<arm>/{arm.json,records.json,report.json}; the issue is mip-research#19',
           'rule_note': 'right_rule_now = tools.igc.select_rows.right on the stored reply (the rule today); right_rule_stored = '
                        'the record\'s own `right` at run time (before the scorer fixes of mip-research#19, "The API reader on the '
                        'finished General-arm rows: two scorer bugs"). The catalog\'s fresh-120 row (control 209, General 197) is the current '
                        'rule; so is its loop-row plain column since 2026-12-06 (27; it printed 24, the stored rule of the same control arm, '
                        'until ERRATA MR-69: three dm_simplify_surd answers that finished with a stop); see README.',
           'arms': {}, 'pairs': {}}
    now = {}
    for arm in ('fresh-ctrl', 'fresh-gen', 'loop-gen', 'loop-lc', 'loop-lcac', 'loop-lcacv7', 'loop-lcabd'):
        d = work / 'a100' / 'out' / arm
        cfg = load(d / 'arm.json')
        counts, now[arm] = arm_counts(load(d / 'records.json'), rows)
        counts['config'] = {k: cfg.get(k) for k in ('rows', 'samples', 'seed', 'max_tokens', 'greedy', 'inline_calc',
                                                    'inline_style', 'loop_close') if k in cfg}
        out['arms'][arm] = counts
    plain, now['plain-on-loop-rows'] = arm_counts(load(work / 'a100/out/fresh-ctrl/records.json'), rows, keep=loop_ids)
    plain['note'] = 'fresh-ctrl (round 1 control, another run) restricted to the 24 loop rows: the "plain" of the loop-row ladder'
    out['arms']['plain-on-loop-rows'] = plain
    out['pairs']['loop-lc vs loop-gen (current rule)'] = pairs(now['loop-lc'], now['loop-gen'])
    out['pairs']['loop-lcacv7 vs plain-on-loop-rows (current rule)'] = pairs(now['loop-lcacv7'], now['plain-on-loop-rows'])
    out['pairs']['fresh-gen vs fresh-ctrl (current rule; arms part at the first put, ERRATA MR-22)'] = pairs(now['fresh-gen'],
                                                                                                             now['fresh-ctrl'])
    recs = load(work / 'a100/out/loop-lcabd/records.json')
    out['loop_value'] = {
        'arm': 'loop-lcabd (A+B+D: loop close, answer close, `--loop-value`), 5 q x 4 samples',
        'right_samples_0_1': sum(now['loop-lcabd'][f"{r['id']}#{r['sample']}"] for r in recs if r['sample'] in (0, 1)),
        'right_samples_2_3': sum(now['loop-lcabd'][f"{r['id']}#{r['sample']}"] for r in recs if r['sample'] in (2, 3)),
        'answers_with_loop_value_event': sum(1 for r in recs if any(e['kind'] == 'loop value' for e in r['events'])),
        'tokens_samples_0_1': sum(r['tokens'] for r in recs if r['sample'] in (0, 1)),
        'not_counted_here': 'whether each loop value was right (12 of 20 answers, "always right") and whether the model adopted it '
                            '(0 of 2 division rows): read by hand in mip-research#19 comment 6716594073; transcribed in '
                            'transcribed-from-issues.json',
    }
    return out


def bx(work):
    base = work / 'bed4'
    ctrl = {f"{r['id']}#{r['sample']}": bool(r.get('right')) for r in load(base / 'pair-w4b-4070/control/records.json')}
    out = {'label': '4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (RTX 4070 SUPER; server sha 94ea6fbdbe0a6912 in '
                    'bed4/cmp-w4b-4070-bx/setup)',
           'source': 'C:/Users/xenod/mip-work/bed4/pair-w4b-4070/{control,bx-vcc,bx-wp-check}/records.json (the pairing folder), '
                     'built from cmp-w4b-4070-bx (W4b, commit 68bd62ae) and cmp-w4-4070 (W4, commit 8fc97f43)',
           'rule_note': 'the record\'s own `right` (bed 4 runs date from after the 2026-11-14 rounding ruling, MR-51); no reader score '
                        'here (the reader logs are not opened; bx-wp-check\'s reader run had 8 HTTP errors)',
           'reference': 'the first-pass control on the same card, rows and seeds',
           'arms': {}}
    for arm in ('bx-vcc', 'bx-wp-check'):
        a = {f"{r['id']}#{r['sample']}": bool(r.get('right')) for r in load(base / f'pair-w4b-4070/{arm}/records.json')}
        w4b = {f"{r['id']}#{r['sample']}" for r in load(base / f'cmp-w4b-4070-bx/{arm}/records.json')}
        w4 = {f"{r['id']}#{r['sample']}" for r in load(base / f'cmp-w4-4070/{arm}/records.json')}
        p = pairs(a, ctrl)
        p['families'] = sorted({k.split('#')[0].rsplit('-', 1)[0] for k in a})
        p['right_arm'] = sum(a[k] for k in a if k in ctrl)
        p['right_control'] = sum(ctrl[k] for k in a if k in ctrl)
        p['answers_from_w4b_run'] = len(set(a) & w4b)
        p['answers_from_w4_4070_run'] = len(set(a) & w4)
        out['arms'][arm] = p
    out['not_the_w4_stage'] = ('results/bed4/live/w4-pc.json holds the W4 stage alone on both cards (24 pairs: 6 on the RTX 4070 SUPER, '
                               '18 on the RTX 5060 Ti; bx-vcc +1 / -0, bx-wp-check +1 / -1); the 34 pairs here share its 6 RTX 4070 '
                               'SUPER answers and add the 28 of the W4b run: two stages, not one number disagreeing')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', default='C:/Users/xenod/mip-work')
    ap.add_argument('--out', default=str(ROOT / 'results' / 'paper1'))
    a = ap.parse_args()
    work, out = Path(a.work), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in (('a100-arms-counts.json', a100), ('bx-arm-half-counts.json', bx)):
        (out / name).write_text(json.dumps(fn(work), indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        print('wrote', out / name)


if __name__ == '__main__':
    main()
