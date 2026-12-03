"""ff_fork_bank.py: the fork bank for `st-factor-fact` (`--factor-fact`) on bed 4's arm half (master plan T11; the 08:20 room rule: an
arm whose replay reaches fewer than 5 of the reference's missed answers gets a fork test at the act's place, under its own name).

  python scripts/pc/ff_fork_bank.py --reach DIR --jobs JOBS.json --out FORKS.jsonl [--manifest MANIFEST.json] [--tok DIR]

Input: a `bed4_reach.py` replay of the arm `st-factor-fact` over stored `stack` answers (JOBS.json names each job's stored run; DIR
holds each job's replay). For every stored answer where the replay puts a factor fact, the FIRST factor-fact event only (a later one
sits on text that would not exist after the first act) gives one prefix: the stored answer's own token ids up to the event's `at`
(the end of the line where the trial-division run was read; tir4b.factor_check drops the tokens past that line before it puts the
fact, so `at` is the cut). Checked before a row is written:
- the replay's token ids up to `at` equal the stored answer's (the prefix is the model's own text, not a replay artefact);
- the fact is true, recomputed by sympy from the number alone (isprime, factorint; the gcd of the pair when the fact states one),
  an evaluator that is not the code under test (tools/igc/factor_fact.py).
A row failing a check is left out and listed in the manifest. The prefix file (token ids, question; outside the repository) is
what `tools/igc/fork_probe.py --kind factor_fact` reads; the manifest (ids, cut positions, the fact, the checks, the stored
answer's verdicts and tokens after the cut; no text) goes in the repository.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

FACT = re.compile(r'^\$(\d+)\$ is prime\.$|^\$(\d+) = (.+?)\$\.$')
GCD = re.compile(r'\$\\gcd\((\d+), (\d+)\) = (\d+)\$\.$')
POW = re.compile(r'^(\d+)(?:\^\{(\d+)\})?$')


def check_fact(fact, num):
    """True when every statement of the fact is true by sympy (a prime, a factorization, a gcd); (False, why) otherwise."""
    import sympy
    parts = [p.strip() for p in fact.split(';')]
    head = parts[0] if parts[0].endswith('.') else parts[0] + '.'
    m = FACT.match(head)
    if not m:
        return False, f'unread head {head!r}'
    if m.group(1):
        n = int(m.group(1))
        if n != num or not sympy.isprime(n):
            return False, f'{n} is not prime'
    else:
        n = int(m.group(2))
        want = {}
        for f in m.group(3).split('\\times'):
            pm = POW.match(f.strip())
            if not pm:
                return False, f'unread factor {f!r}'
            p, e = int(pm.group(1)), int(pm.group(2) or 1)
            if not sympy.isprime(p):
                return False, f'{p} is not prime'
            want[p] = want.get(p, 0) + e
        if n != num or sympy.factorint(n) != want:
            return False, f'{n} != {want}'
    for p in parts[1:]:
        g = GCD.search(p if p.endswith('.') else p + '.')
        if not g:
            return False, f'unread gcd {p!r}'
        if sympy.gcd(int(g.group(1)), int(g.group(2))) != int(g.group(3)):
            return False, f'gcd {g.groups()} false'
    return True, ''


def reader_right(run):
    """(id, sample) -> the stored answer's verdict by the API reader (the rule's where the reader has none)."""
    tri = {}
    if (run / 'triage.json').exists():
        for t in json.loads((run / 'triage.json').read_text(encoding='utf-8')):
            tri[(t['id'], t['sample'])] = t
    out = {}
    for r in json.loads((run / 'records.json').read_text(encoding='utf-8')):
        k = (r['id'], r['sample'])
        t = tri.get(k)
        rule = bool(r.get('right'))
        cor = rule if t is None else (t.get('route') == 'agreed-right' or
                                      (t.get('route') == 'disagree' and (t.get('verdict') or {}).get('verdict') == 'same'))
        out[k] = (rule, cor, r.get('tokens'))
    return out


def load_ids(path):
    out = {}
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        if line.strip():
            x = json.loads(line)
            out[(x['id'], x.get('sample', 0))] = x
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--reach', required=True)
    ap.add_argument('--jobs', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--manifest', default='')
    a = ap.parse_args(argv)
    rows_out, listed, left_out = [], [], []
    for job in json.loads(Path(a.jobs).read_text(encoding='utf-8')):
        run, rep = Path(job['run']), Path(a.reach) / job['name'] / 'run'
        if not (rep / 'records.json').exists():
            continue
        arm = json.loads((run / 'arm.json').read_text(encoding='utf-8'))
        qrows = {}
        for line in Path(arm['rows']).read_text(encoding='utf-8').splitlines():
            if line.strip():
                r = json.loads(line)
                qrows[r['id']] = r
        stored_ids, rep_ids, verdict = load_ids(run / 'ids.jsonl'), load_ids(rep / 'ids.jsonl'), reader_right(run)
        for rec in json.loads((rep / 'records.json').read_text(encoding='utf-8')):
            k = (rec['id'], rec.get('sample', 0))
            ev = next((e for e in rec.get('events', []) if e.get('kind') == 'factor cut'), None)
            if ev is None:
                continue
            at, num, fact = int(ev['at']), int(ev['num']), ev['fact']
            key = f'{rec["id"]}#{k[1]}'
            st, rp = stored_ids.get(k), rep_ids.get(k)
            if st is None or rp is None or st['out_ids'][:at] != rp['out_ids'][:at] or len(st['out_ids']) < at:
                left_out.append(dict(key=key, run=job['name'], why='replay ids up to the cut differ from the stored answer'))
                continue
            ok, why = check_fact(fact, num)
            if not ok:
                left_out.append(dict(key=key, run=job['name'], why=f'fact check: {why}'))
                continue
            q = qrows.get(rec['id'], {})
            rule, cor, tokens = verdict.get(k, (None, None, None))
            rows_out.append(dict(
                id=f'ff_{job["name"]}__{key}', orig_id=rec['id'], orig_sample=k[1], orig_key=key, fork_kind='factor_fact',
                suite=q.get('suite'), answer=q.get('answer'), question=q.get('question'), module=q.get('module'),
                orig_right=cor, orig_right_rule=rule, orig_tokens=tokens, arm_kw=arm, num=num, fact=fact,
                prompt_ids=st['prompt_ids'], prefix_ids=st['out_ids'][:at], prefix_spans=[sp for sp in (st.get('spans') or []) if sp[0] < at]))
            listed.append(dict(key=key, run=job['name'], family=rec['id'].rsplit('-', 1)[0], cut=at, num=num, fact=fact,
                               fact_checked='sympy', stored_right_reader=cor, stored_right_rule=rule, stored_tokens=tokens,
                               tokens_after_cut=(tokens - at) if isinstance(tokens, int) else None))
    with open(a.out, 'w', encoding='utf-8') as f:
        for r in rows_out:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    man = dict(source='bed4_reach.py replay of st-factor-fact over arm-half stack answers (PC layer)', prefixes=listed, left_out=left_out)
    if a.manifest:
        Path(a.manifest).write_text(json.dumps(man, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'{len(rows_out)} prefixes, {sum(1 for x in listed if x["stored_right_reader"] is False)} on missed answers (reader), '
          f'{len(left_out)} left out')
    for x in left_out:
        print('left out', x)


if __name__ == '__main__':
    main()
