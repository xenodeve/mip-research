"""replicate_check.py: the pass conditions of a replication pair that ran on LANTA (scripts/lanta/replicate-pair.sh), the smoke's and the
full job's alike. Counts only: never a record's text, a value, a row or a gold (records are read for their keys, finish and event kinds).

  python scripts/lanta/replicate_check.py RUN --arms "control antiloop" --answers N [--signals tokprob,cand] [--k 64] [--out FILE]

Per arm: the log's `tir4b exit 0` line; N records; report.json's channel counters: `refused` 0 (a request the server or the channel
refused) and, for each signal asked, `signal <name>` > 0 (the engine's signals arrived); signals.jsonl one line per record, none
`synthetic` (the fake server's mark), tokprob's k the k asked; each earlier attempt of a resumed arm (attempts/<arm>-*) `refused` 0. The server log: no KV error line (pass-check.sh's pattern). Info, never a
condition: finishes, event kinds (an act on one row may not happen at all: the smoke does not show the act path), the stall watcher's
LIVELOCK line. Prints one line per condition (PASS / FAIL / info) and a last line PASS or FAIL; exit 0 only on PASS.
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

KV_ERRORS = re.compile(r'purging slot|failed to find|no space|kv cache full', re.I)   # pass-check.sh's KV error lines


def _arm(run, arm, n, signals, k, lines):
    ok = lambda s: lines.append('PASS  ' + s)   # noqa: E731
    no = lambda s: lines.append('FAIL  ' + s)   # noqa: E731
    info = {}
    log = run / f'{arm}.log'
    exits = [ln for ln in log.read_text(encoding='utf-8', errors='replace').splitlines() if ln.startswith('tir4b exit')] if log.exists() else []
    (ok if exits and exits[-1] == 'tir4b exit 0' else no)(f"{arm} exit 0" if exits and exits[-1] == 'tir4b exit 0'
                                                          else f"{arm}: no 'tir4b exit 0' ({exits[-1] if exits else 'no exit line'})")
    rp = run / arm / 'records.json'
    recs = json.loads(rp.read_text(encoding='utf-8')) if rp.exists() else []
    (ok if len(recs) == n else no)(f'{arm} records {len(recs)}' + ('' if len(recs) == n else f', expected {n}'))
    info['finish'] = dict(Counter(r.get('finish') for r in recs))
    info['events'] = dict(Counter(e.get('kind') for r in recs for e in r.get('events') or ()))
    rep = run / arm / 'report.json'
    if not rep.exists():
        no(f'{arm}: no report.json')
        ch = {}
    else:
        ch = json.loads(rep.read_text(encoding='utf-8')).get('channel') or {}
        ref = ch.get('refused')
        (ok if ref == 0 else no)(f'{arm} refused {ref}')
    for a in sorted((run / 'attempts').glob(f'{arm}-*')):   # earlier attempts of a resumed arm (replicate-pair.sh, REP_RESUME=1)
        rp_a = next((a / arm / f for f in ('report.json', 'report.partial.json') if (a / arm / f).exists()), None)
        ref_a = (json.loads(rp_a.read_text(encoding='utf-8')).get('channel') or {}).get('refused') if rp_a else None
        if ref_a is None:
            lines.append(f'info  {arm} attempt {a.name}: no refused counter')
        else:
            (ok if ref_a == 0 else no)(f'{arm} attempt {a.name} refused {ref_a}')
    for s in signals:
        v = ch.get(f'signal {s}', 0)
        (ok if v > 0 else no)(f'{arm} signal {s} {v}')
    info['channel'] = {key: v for key, v in ch.items() if isinstance(v, (int, float))}
    sp = run / arm / 'signals.jsonl'
    sig = [json.loads(ln) for ln in sp.read_text(encoding='utf-8').splitlines() if ln.strip()] if sp.exists() else []
    if signals:
        (ok if len(sig) == n else no)(f'{arm} signals.jsonl lines {len(sig)}' + ('' if len(sig) == n else f', expected {n}'))
        syn = sum(1 for x in sig if x.get('synthetic'))
        (ok if syn == 0 else no)(f'{arm} synthetic signal lines {syn}')
        if 'tokprob' in signals:
            bad = sum(1 for x in sig if (x.get('tokprob') or {}).get('k') != k)
            (ok if bad == 0 else no)(f'{arm} tokprob k {k} on every line' + ('' if bad == 0 else f' ({bad} lines differ)'))
    st = run / f'stall-{arm}.log'
    if st.exists():
        info['livelock_stop'] = sum('LIVELOCK' in ln for ln in st.read_text(encoding='utf-8', errors='replace').splitlines())
    lines.append(f"info  {arm} finishes {info['finish']}; events {info['events']}")
    return info


def check(run, arms, n, signals, k):
    run = Path(run)
    lines = []
    res = dict(run=str(run), answers_expected=n, signals=list(signals), k=k, arms={})
    for arm in arms:
        res['arms'][arm] = _arm(run, arm, n, signals, k, lines)
    ll = run / 'llama.log'
    if not ll.exists():
        lines.append('FAIL  no llama.log')
    else:
        kv = sum(1 for ln in ll.read_text(encoding='utf-8', errors='replace').splitlines() if KV_ERRORS.search(ln))
        lines.append(('PASS  ' if kv == 0 else 'FAIL  ') + f'KV error lines {kv}')
        res['kv_error_lines'] = kv
    res['pass'] = not any(ln.startswith('FAIL') for ln in lines)
    res['lines'] = lines
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run')
    ap.add_argument('--arms', required=True)
    ap.add_argument('--answers', type=int, required=True)
    ap.add_argument('--signals', default='')
    ap.add_argument('--k', type=int, default=64)
    ap.add_argument('--out')
    a = ap.parse_args()
    res = check(a.run, a.arms.split(), a.answers, [s for s in a.signals.split(',') if s], a.k)
    for ln in res['lines']:
        print(ln)
    print('PASS' if res['pass'] else 'FAIL')
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1), encoding='utf-8')
    raise SystemExit(0 if res['pass'] else 1)


if __name__ == '__main__':
    main()
