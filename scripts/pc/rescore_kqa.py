"""Rescore the stored kqa records of 2026-12-01 / 02 with the current `kqa` rule (modules master plan Q1), no rerun, and correct the
record `results/modules-1201/pc-runs-1201.json` (Q2). Ids and counts only: no answer text, no gold, no value leaves the work folder.

    python scripts/pc/rescore_kqa.py [--work C:/Users/xenod/mip-work] [--out results/modules-1201/pc-runs-1201.json]

Per arm block and set: `rule_right` (now), `rule_right_at_run` (the value the run wrote; kept on a second pass), the questions
behind each, and `rule_reader`: answers where the rule and the API reader (verdict `same` = right) agree, and the ids of every
disagreement by direction. The record's stored `right` must equal the final-line rule the run used; a mismatch stops the script."""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.igc import suite_score  # noqa: E402

BLOCKS = {('parity', 'A1'): ['fp-search-parA1'], ('parity', 'A2'): ['fp-search-parA2'], ('parity', 'B'): ['fp-search-parB'],
          ('probe_P',): ['fp-search-P'], ('first_pass_F',): [f'fp-search-f0{i}' for i in range(8)]}


def final_line_rule(text, aliases):
    """The rule the runs of 2026-12-01 / 02 scored with (`kqa_right` before Q1): an alias in the reply's final line."""
    if not suite_score.answered(text):
        return False
    words = suite_score.normalize_answer(suite_score.LATEX_WRAPPER.sub(' ', suite_score.final_line(text))).split()
    for alias in aliases:
        want = suite_score.normalize_answer(alias).split()
        if want and any(words[i:i + len(want)] == want for i in range(len(words) - len(want) + 1)):
            return True
    return False


def rescore(work, folders):
    out = defaultdict(lambda: dict(rule=set(), at_run=set(), agree=0, rule_right_reader_not=[], rule_wrong_reader_right=[],
                                   rule_q=set(), at_run_q=set(), changed=[]))
    for folder in folders:
        d = Path(work) / 'bed4' / folder / 'control'
        verdicts = json.loads((d / 'verdicts.json').read_text(encoding='utf-8')) if (d / 'verdicts.json').exists() else {}
        for r in json.loads((d / 'records.json').read_text(encoding='utf-8')):
            key = f"{r['id']}#{r['sample']}"
            old, new = final_line_rule(r['text'], r['answer']), suite_score.kqa_right(r['text'], r['answer'])
            if old != r['right']:
                raise SystemExit(f'{folder} {key}: stored right {r["right"]} is not the final-line rule {old}')
            reader = (verdicts.get(key) or {}).get('verdict') == 'same'
            s = out[r['id'].split('-')[0]]
            if new:
                s['rule'].add(key)
                s['rule_q'].add(r['id'])
            if old:
                s['at_run'].add(key)
                s['at_run_q'].add(r['id'])
            if old != new:
                s['changed'].append(key)
            if new == reader:
                s['agree'] += 1
            else:
                s['rule_right_reader_not' if new else 'rule_wrong_reader_right'].append(key)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', default='C:/Users/xenod/mip-work')
    ap.add_argument('--out', default=str(Path(__file__).resolve().parents[2] / 'results/modules-1201/pc-runs-1201.json'))
    a = ap.parse_args()
    path = Path(a.out)
    res = json.loads(path.read_text(encoding='utf-8'))
    for keys, folders in BLOCKS.items():
        block = res
        for k in keys:
            block = block[k]
        for name, s in rescore(a.work, folders).items():
            st = block['sets'][name]
            st.setdefault('rule_right_at_run', st['rule_right'])
            if st['rule_right_at_run'] != len(s['at_run']):
                raise SystemExit(f'{keys} {name}: rule_right_at_run {st["rule_right_at_run"]} against {len(s["at_run"])} rescored')
            st['rule_right'] = len(s['rule'])
            st['rule_right_questions'] = len(s['rule_q'])
            st['rule_right_questions_at_run'] = len(s['at_run_q'])
            st['rule_reader'] = dict(rule='kqa after Q1 (tools/igc/suite_score.py committed_statements; rescored 2026-12-02, no rerun)',
                                     agree=s['agree'], answers=st['answers'],
                                     rule_right_reader_not_right=sorted(s['rule_right_reader_not']),
                                     rule_wrong_reader_right=sorted(s['rule_wrong_reader_right']),
                                     changed_from_at_run=sorted(s['changed']))
    path.write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    for keys in BLOCKS:
        block = res
        for k in keys:
            block = block[k]
        for name, st in block['sets'].items():
            rr = st['rule_reader']
            print('.'.join(keys), name, f"rule {st['rule_right_at_run']} -> {st['rule_right']} answers "
                  f"({st['rule_right_questions_at_run']} -> {st['rule_right_questions']} questions); agree {rr['agree']} of {rr['answers']}; "
                  f"rule right reader not {len(rr['rule_right_reader_not_right'])}; rule wrong reader right {len(rr['rule_wrong_reader_right'])}")


if __name__ == '__main__':
    main()
