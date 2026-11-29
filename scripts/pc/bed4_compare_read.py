"""bed4_compare_read.py: a comparison's pairs, per arm against its reference, by the rule and by the API reader's corrected score, the
selection rule of scripts/colab/select_best.py (a lead of at least MIN_NET pairs and the one-sided sign test p < ALPHA, both scorers),
and each arm's answers by class (the model's own / guided by software / written by software). Several comparison folders of one
environment may be read together (their pairs are (row, seed) of the same rows and seeds against the reference in the same folder).

  python scripts/pc/bed4_compare_read.py DIR [DIR ...] --ref control [--arms a b ...] [--out FILE.json]
"""
import argparse
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('select_best_for_read', ROOT / 'scripts' / 'colab' / 'select_best.py')
SB = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(SB)


def scores(arm_dir):
    """(id, sample) -> (rule right, corrected right, class, finish)."""
    recs = json.loads((arm_dir / 'records.json').read_text(encoding='utf-8'))
    tri = {}
    if (arm_dir / 'triage.json').exists():
        for t in json.loads((arm_dir / 'triage.json').read_text(encoding='utf-8')):
            tri[(t['id'], t['sample'])] = t
    out = {}
    for r in recs:
        k = (r['id'], r['sample'])
        rule = bool(r.get('right'))
        t = tri.get(k)
        corrected = rule if t is None else t.get('route') in ('agreed-right',) or (t.get('route') == 'disagree' and (t.get('verdict') or {}).get('verdict') == 'same')
        out[k] = (rule, bool(corrected), r.get('answer_class'), r.get('finish'))
    return out


def compare(dirs, ref, arms):
    res = {}
    for arm in arms:
        k_rule = m_rule = k_cor = m_cor = n = 0
        classes, finishes, right = {}, {}, [0, 0]
        for d in dirs:
            d = Path(d)
            if not (d / arm / 'records.json').exists() or not (d / ref / 'records.json').exists():
                continue
            a, b = scores(d / arm), scores(d / ref)
            for key in a.keys() & b.keys():
                n += 1
                k_rule += a[key][0] and not b[key][0]
                m_rule += b[key][0] and not a[key][0]
                k_cor += a[key][1] and not b[key][1]
                m_cor += b[key][1] and not a[key][1]
            for v in a.values():
                classes[v[2]] = classes.get(v[2], 0) + 1
                finishes[v[3]] = finishes.get(v[3], 0) + 1
                right[0] += v[0]
                right[1] += v[1]
        win = lambda k, m: k - m >= SB.MIN_NET and SB.sign_p(k, k + m) < SB.ALPHA
        res[arm] = dict(pairs=n, rule=dict(arm_only=k_rule, ref_only=m_rule, p=round(SB.sign_p(k_rule, k_rule + m_rule), 4)),
                        corrected=dict(arm_only=k_cor, ref_only=m_cor, p=round(SB.sign_p(k_cor, k_cor + m_cor), 4)),
                        passes=win(k_rule, m_rule) and win(k_cor, m_cor), right_rule=right[0], right_corrected=right[1],
                        classes=classes, finishes=finishes)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dirs', nargs='+')
    ap.add_argument('--ref', default='control')
    ap.add_argument('--arms', nargs='*')
    ap.add_argument('--out')
    a = ap.parse_args()
    arms = a.arms or sorted({p.name for d in a.dirs for p in Path(d).iterdir() if (p / 'records.json').exists()} - {a.ref})
    res = compare(a.dirs, a.ref, [a.ref] + arms)
    for arm, r in res.items():
        print(f"{arm:14s} pairs {r['pairs']:3d} right {r['right_rule']}/{r['right_corrected']} rule +{r['rule']['arm_only']}/-{r['rule']['ref_only']} "
              f"p {r['rule']['p']} corrected +{r['corrected']['arm_only']}/-{r['corrected']['ref_only']} p {r['corrected']['p']} "
              f"passes {r['passes']} classes {r['classes']} finishes {r['finishes']}")
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
