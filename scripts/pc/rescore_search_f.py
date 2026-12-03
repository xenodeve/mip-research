"""Rescore Search's control F (fp-search-f00..f09) and its repeats with the current `kqa` rule, no rerun, and write the per-chunk
counts to `results/modules-1201/search-f-rescored.json`. The same path as the SE2 audit (se2-antiloop.json "scoring"):
`tools.igc.suite_score.kqa_right` re-applied to every stored record; reader = the API reader's verdict `same`; corrected = right by
rule and reader both (agreed-right), bounds [agreed-right, right by either]. Ids and counts only: no answer text, no gold.

    python scripts/pc/rescore_search_f.py [--work C:/Users/xenod/mip-work] [--out results/modules-1201/search-f-rescored.json]
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.igc import suite_score  # noqa: E402

CHUNKS = [f'fp-search-f0{i}' for i in range(10)]
REPEATS = ['fp-search-f00-rep', 'fp-search-f01-rep-r', 'fp-search-f02-rep', 'fp-search-f03-rep', 'fp-search-f04-rep']


def read_json(p):
    return json.loads(p.read_text(encoding='utf-8'))


def chunk(work, folder):
    d = Path(work) / 'bed4' / folder / 'control'
    out = dict(folder=folder, commit=(Path(work) / 'bed4' / folder / 'commit').read_text(encoding='utf-8').strip()[:12])
    if not (d / 'report.json').exists():
        out['complete'] = False
        out['note'] = 'no report.json (run did not finish): not counted'
        return out, None
    recs = read_json(d / 'records.json')
    report = read_json(d / 'report.json')
    verdicts = read_json(d / 'verdicts.json') if (d / 'verdicts.json').exists() else {}
    rule, reader, stored, by_set, missing = set(), set(), set(), {}, 0
    for r in recs:
        key = f"{r['id']}#{r['sample']}"
        s = by_set.setdefault(r['id'].split('-')[0], dict(answers=0, rule=0, rule_q=set()))
        s['answers'] += 1
        if r['right']:
            stored.add(key)
        if suite_score.kqa_right(r['text'], r['answer']):
            rule.add(key)
            s['rule'] += 1
            s['rule_q'].add(r['id'])
        v = verdicts.get(key)
        if v is None:
            missing += 1
        elif v.get('verdict') == 'same':
            reader.add(key)
    q = lambda keys: len({k.split('#')[0] for k in keys})  # noqa: E731
    out.update(complete=True, answers=len(recs), questions=len({r['id'] for r in recs}),
               stuck=sum(r['finish'] == 'stuck' for r in recs), tokens=sum(r['tokens'] for r in recs),
               report_right_at_run=report['right'], records_right_at_run=len(stored),
               rule=len(rule), rule_q=q(rule), reader=len(reader), reader_q=q(reader), either_q=q(rule | reader), reader_no_verdict=missing,
               corrected=len(rule & reader), corrected_bounds=[len(rule & reader), len(rule | reader)],
               rule_changed_from_run=sorted(rule ^ stored), rule_reader_disagree=sorted(rule ^ reader),
               by_set={k: dict(answers=v['answers'], rule=v['rule'], rule_q=len(v['rule_q'])) for k, v in by_set.items()})
    return out, dict(rule=rule, reader=reader, stored=stored, recs=recs)


def total(parts):
    keys = ('answers', 'questions', 'stuck', 'tokens', 'report_right_at_run', 'records_right_at_run', 'rule', 'reader', 'corrected')
    t = {k: sum(p[k] for p in parts) for k in keys}
    t['rule_q'] = sum(p['rule_q'] for p in parts)  # chunks hold disjoint questions
    t['reader_q'] = sum(p['reader_q'] for p in parts)
    t['either_q'] = sum(p['either_q'] for p in parts)
    t['corrected_bounds'] = [sum(p['corrected_bounds'][0] for p in parts), sum(p['corrected_bounds'][1] for p in parts)]
    sets = {}
    for p in parts:
        for k, v in p['by_set'].items():
            s = sets.setdefault(k, dict(answers=0, rule=0, rule_q=0))
            for f in s:
                s[f] += v[f]
    t['by_set'] = sets
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', default='C:/Users/xenod/mip-work')
    ap.add_argument('--out', default=str(Path(__file__).resolve().parents[2] / 'results/modules-1201/search-f-rescored.json'))
    a = ap.parse_args()
    f = {c: chunk(a.work, c)[0] for c in CHUNKS}
    rep = {c: chunk(a.work, c)[0] for c in REPEATS}
    blob = subprocess.run(['git', 'hash-object', str(Path(suite_score.__file__))], capture_output=True, text=True).stdout.strip()
    res = dict(
        build='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti (GPU 1); 2 seeds, T 0.6; control (no MIP act)',
        rows='C:/Users/xenod/mip-work/search/rows-f-00..09.jsonl (30 q per chunk: 20 PopQA + 10 SimpleQA)',
        scoring='rule = tools/igc/suite_score.py kqa_right, file blob ' + blob + ' (after Q1 cb10b86 and 32f682a); '
                'report_right_at_run = report.json right as the run wrote it; reader = API reader verdict same; '
                'corrected = rule and reader both (bounds [both, either]); either_q = distinct questions right by rule or reader; reader_no_verdict = answers with no reply (stuck), which the reader does not read and count wrong. f04-rep stopped at 22 of 60 (tir4b exit 1): not counted. f08-09 (tir4b 2afd840) are read apart from f00-07, never pooled (benchmarks.md), so no f00-09 total. Script: scripts/pc/rescore_search_f.py',
        F_chunks=f, F_total_f00_f03=total([f[c] for c in CHUNKS[:4]]), F_total_f00_f07=total([f[c] for c in CHUNKS[:8]]),
        F_total_f08_f09=total([f[c] for c in CHUNKS[8:]]), repeats=rep,
        repeats_total_f00_f03=total([rep[c] for c in REPEATS[:4]]))
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    for name, v in list(f.items()) + list(rep.items()):
        if v['complete']:
            print(name, v['commit'], f"report {v['report_right_at_run']} rule {v['rule']} ({v['rule_q']} q) reader {v['reader']} "
                  f"corr {v['corrected']} stuck {v['stuck']}/{v['answers']} no-verdict {v['reader_no_verdict']} changed {len(v['rule_changed_from_run'])}")
        else:
            print(name, 'incomplete')
    for k in ('F_total_f00_f03', 'F_total_f00_f07', 'F_total_f08_f09', 'repeats_total_f00_f03'):
        t = res[k]
        print(k, {x: t[x] for x in ('answers', 'report_right_at_run', 'rule', 'rule_q', 'reader', 'either_q', 'corrected', 'stuck', 'by_set')})


if __name__ == '__main__':
    main()
