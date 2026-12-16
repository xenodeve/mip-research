"""replicate_resume.py: after an arm of a replication pair went on with tir4b's --resume (scripts/lanta/replicate-pair.sh, REP_RESUME=1),
make its signals.jsonl one line per record again. tir4b's --resume keeps the finished answers in records.json and ids.jsonl, but writes
signals.jsonl from the resumed session's answers only; the earlier attempts' lines are in their archived folders ($RUN/attempts/<arm>-<ts>/
<arm>/: signals.jsonl of a finished session, or signals.partial.jsonl, whose lines with `finished: true` are the answers records.json kept).
Each kept answer missing from this session's file takes its line from the newest attempt that has it; `finished` is dropped. Nothing in
an attempt's folder is changed. Counts only are printed (no text, no value).

  python scripts/lanta/replicate_resume.py RUN ARM
"""
import json
import os
import sys
from pathlib import Path


def _lines(p, finished_only):
    if not p.exists():
        return []
    out = []
    for ln in p.read_text(encoding='utf-8').splitlines():
        if ln.strip():
            x = json.loads(ln)
            if finished_only and not x.get('finished'):
                continue
            x.pop('finished', None)
            out.append(x)
    return out


def merge_signals(run, arm):
    run = Path(run)
    d = run / arm
    keys = [(r['id'], r['sample']) for r in json.loads((d / 'records.json').read_text(encoding='utf-8'))]
    keyset = set(keys)
    got = {(x['id'], x['sample']): x for x in _lines(d / 'signals.jsonl', False)}
    session = len(got)
    earlier = 0
    for a in sorted((run / 'attempts').glob(f'{arm}-*'), reverse=True):   # newest first: the timestamp sorts
        for x in _lines(a / arm / 'signals.jsonl', False) + _lines(a / arm / 'signals.partial.jsonl', True):
            k = (x['id'], x['sample'])
            if k in keyset and k not in got:
                got[k] = x
                earlier += 1
    missing = sum(k not in got for k in keys)
    tmp = d / 'signals.jsonl.tmp'
    tmp.write_text(''.join(json.dumps(got[k]) + '\n' for k in keys if k in got), encoding='utf-8')
    os.replace(tmp, d / 'signals.jsonl')
    return dict(records=len(keys), this_session=session, from_earlier_attempts=earlier, missing=missing)


if __name__ == '__main__':
    res = merge_signals(sys.argv[1], sys.argv[2])
    print(f"signals {sys.argv[2]}: {res['records']} records, {res['this_session']} lines this session, "
          f"{res['from_earlier_attempts']} from earlier attempts, {res['missing']} missing")
    raise SystemExit(0 if res['missing'] == 0 else 1)
