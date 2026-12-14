"""py4f_bank_addendum.py: the counts-only bank addendum PY4f's read rules ask for (results/modules-1205/py4f-fresh-read-rules.json,
stages.bank_stage.addendum), for `fresh94`, WRITTEN AFTER ATTEMPT 1 (modules master plan, Next up item 1 (a); ERRATA MR-72: the rules
asked it before any fork answer and it was not committed then). CPU only; no engine, no GPU.

What it writes (ids hashed, counts; no question, gold, value or reply text):
  banks       each bank file's sha256 (first 16 hex), forks, questions, pairs (forks x samples).
  armed       the armed / unarmed partition at the fork's start by the arm's own test, as PY4e final's rules pinned it for CodeBan
              (py4e-final-read-rules.json banks.reconcile.test): the frozen tree's tir4b.Rollout._code_ban_build on the decoded prefix
              (the prefix ends at `</think>`, so answer_start() is the whole prefix; events empty at the fork start; code_ban_seed = the
              row's prefix_step_backs; the box = the row's own box), with CodeBanRead in place of CodeBan (py4fal); keys_sha16 per group
              = sha256 of the sorted 'id#sample' fork keys joined by a newline, first 16 hex.
  kv          KV sizing by PY4e's kv_check method (per answer prompt + prefix tokens, each fork twice for its two seeds, plus a
              continuation headroom per answer), at two headrooms: PY4e's 10,509 (its smoke's longest continuation) and attempt 1's own
              longest, 243,573 (py2gen-186#2 in py4fal); and attempt 1's real lengths per arm (prompt + prefix + its own continuation,
              read from each arm's records.json: id, sample, tokens, continuation_tokens, finish only). The pool: -c 262,144, -kvu.

  python scripts/pc/py4f_bank_addendum.py --tree C:/Users/xenod/mip-work/run-8855386 --model C:/Users/xenod/mip-work/q4b-hf \
      --dir C:/Users/xenod/mip-work/modules-cpu/py4f/fresh94 --out results/modules-1205/py4f-fresh94-bank-addendum.json
"""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CTX = 262144          # the fork servers' -c (py4f_fork.sh FK_CTX), one unified pool (-kvu)
HEAD_PY4E = 10509     # PY4e final's kv_check headroom: its smoke's longest continuation (py2gen-7#3 in py4eal-ref)
SAMPLES = 2           # py4f_fork.sh SAMPLES


def sha16_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]


def keys_sha16(keys):
    return hashlib.sha256('\n'.join(sorted(keys)).encode('utf-8')).hexdigest()[:16]


def fork_keys(row, samples=SAMPLES):
    """The pair keys of one fork: 'id#n' with n = row sample x samples + k (py4d_fork.cmd_run)."""
    return [f"{row['id']}#{int(row['sample']) * samples + k}" for k in range(samples)]


def arming(tree, model, rows):
    """{fork key 'id#sample': (armed, reason)} by the frozen tree's own test (Rollout._code_ban_build with CodeBanRead)."""
    sys.path.insert(0, str(Path(tree).resolve()))
    from transformers import AutoTokenizer
    from tools.igc import code_check as CC, tir4b as T
    got = Path(T.__file__).resolve()
    if Path(tree).resolve() not in got.parents:
        raise SystemExit(f'tools.igc.tir4b comes from {got}, not from the tree {tree}')
    tok = AutoTokenizer.from_pretrained(model)
    out = {}
    for row in rows:
        rec = row['box']
        key = f"{row['id']}#{row['sample']}"
        if CC.box_value(rec) is CC.UNREAD:
            out[key] = (False, 'no usable box value')
            continue
        falses = CC.false_values(tok.decode(row['prefix_ids']), list(row.get('prefix_step_backs') or ()), rec, row.get('question') or '')
        if not falses:
            out[key] = (False, 'no value proved false')
        elif CC.unordered(CC.box_value(rec)):
            out[key] = (False, 'box value holds a dict or a set')
        else:
            out[key] = (True, 'armed')
    return out


def kv_room(lengths, live, head):
    """The `live` longest answers (prompt + prefix), each plus `head`, against the pool."""
    top = sorted(lengths, reverse=True)[:live]
    need = sum(top) + head * len(top)
    return dict(longest=top, sum=sum(top), with_headroom=need, spare=CTX - need)


def records_of(d):
    p = Path(d) / 'records.json'
    if not p.exists():
        return None
    return [dict(key=f"{r['id']}#{r['sample']}", tokens=int(r.get('tokens') or 0),
                 continuation=int(r.get('continuation_tokens') or 0), finish=r.get('finish'))
            for r in json.loads(p.read_text(encoding='utf-8'))]


def banks_and_armed(a, d, res):
    """Fill res['banks'] and res['armed'] (ids hashed, counts only) for the bank files of d by the tree's own arming test."""
    banks = {}
    for name in ('room', 'right'):
        f = d / f'bank-{name}.jsonl'
        rows = [json.loads(ln) for ln in f.read_text(encoding='utf-8').splitlines() if ln.strip()]
        banks[name] = rows
        res['banks'][name] = dict(file=str(f).replace('\\', '/'), sha16=sha16_file(f), forks=len(rows),
                                  questions=len({r['id'] for r in rows}), pairs=len(rows) * SAMPLES,
                                  fork_keys_sha16=keys_sha16(f"{r['id']}#{r['sample']}" for r in rows))
    for name, rows in banks.items():
        arm = arming(a.tree, a.model, rows)
        groups = {}
        for ok, label in ((True, 'armed'), (False, 'not_armed')):
            mine = [r for r in rows if arm[f"{r['id']}#{r['sample']}"][0] is ok]
            keys = [f"{r['id']}#{r['sample']}" for r in mine]
            groups[label] = dict(forks=len(mine), questions=len({r['id'] for r in mine}), pairs=len(mine) * SAMPLES,
                                 keys_sha16=keys_sha16(keys) if keys else None,
                                 pair_keys_sha16=keys_sha16(k for r in mine for k in fork_keys(r)) if keys else None,
                                 category=dict(Counter(r.get('category') for r in mine)))
            if not ok:
                groups[label]['by_reason'] = dict(Counter(arm[k][1] for k in keys))
        groups['keys_sha16_note'] = ("sha256 of the sorted fork keys 'id#sample' (the bank row's own sample) joined by a newline, "
                                     "first 16 hex; pair_keys_sha16 the same over the pair keys 'id#n', n = sample x 2 + k")
        res['armed'][name] = groups
    return banks


def main_armed_only(a, d):
    """A5b for a set drawn after fresh94 (read rules addendum A5's bank_stage.addendum): the banks and the armed / not-armed partition
    by the named frozen tree's own test, before any fork answer; no KV sizing here (the live rule has its own record)."""
    res = dict(
        plan=f'modules master plan PY4f; read rules addendum A5 bank_stage.addendum (A5b) for {a.set}',
        label='counts and sha16s of the banks and of the armed / not-armed partition at the fork start by the frozen tree named in `tree`; '
              'no fork answer exists when it is written',
        by='subagent (Sonnet) for the master agent; CPU only, no engine, no GPU; scripts/pc/py4f_bank_addendum.py --set ' + a.set +
           '; ids hashed and counts only (no question, gold, value or reply text read out)',
        build='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer; the arming test run from the frozen tree',
        tree=str(Path(a.tree).resolve()), banks={}, armed={})
    banks_and_armed(a, d, res)
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps({k: res[k] for k in ('banks', 'armed')}, indent=1))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--tree', required=True)
    ap.add_argument('--model', required=True)
    ap.add_argument('--dir', required=True, help='the set folder: bank-room.jsonl, bank-right.jsonl, fork-bank-*/<arm>/records.json')
    ap.add_argument('--out', required=True)
    ap.add_argument('--set', default='fresh94', help="the set's name; for any set but fresh94 the file holds the banks and the armed "
                    "partition only (A5b: fresh-1211), no KV sizing and no attempt-1 text")
    a = ap.parse_args(argv)
    d = Path(a.dir)
    if a.set != 'fresh94':
        return main_armed_only(a, d)
    res = dict(
        plan='modules master plan PY4f, Next up item 1 (a): the bank addendum of py4f-fresh-read-rules.json stages.bank_stage.addendum '
             'for fresh94',
        label='WRITTEN AFTER ATTEMPT 1 (the fork stage of 2026-12-07, a dead arm on the room bank: ERRATA MR-72); not a pre-run pin. '
              'The rules asked it after the banks and before any fork answer; it was not committed then (py4f-fresh94-audit.json '
              'checks.bank_addendum). It pins the banks for the rerun (-r2) and records what the KV sizing would have said',
        written='2026-12-11',
        by='subagent (Opus) for the master agent; CPU only, no engine, no GPU; scripts/pc/py4f_bank_addendum.py; ids hashed and counts '
           'only (no question, gold, value or reply text read out); records.json read for id, sample, tokens, continuation_tokens, '
           'finish only',
        build='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (RTX 5060 Ti); banks from the frozen tree run-8855386; the arming test run from '
              'that tree',
        tree=str(Path(a.tree).resolve()), banks={}, armed={}, kv={})
    banks = {}
    for name in ('room', 'right'):
        f = d / f'bank-{name}.jsonl'
        rows = [json.loads(ln) for ln in f.read_text(encoding='utf-8').splitlines() if ln.strip()]
        banks[name] = rows
        res['banks'][name] = dict(file=str(f).replace('\\', '/'), sha16=sha16_file(f), forks=len(rows),
                                  questions=len({r['id'] for r in rows}), pairs=len(rows) * SAMPLES,
                                  fork_keys_sha16=keys_sha16(f"{r['id']}#{r['sample']}" for r in rows))
    for name, rows in banks.items():
        arm = arming(a.tree, a.model, rows)
        groups = {}
        for ok, label in ((True, 'armed'), (False, 'not_armed')):
            mine = [r for r in rows if arm[f"{r['id']}#{r['sample']}"][0] is ok]
            keys = [f"{r['id']}#{r['sample']}" for r in mine]
            groups[label] = dict(forks=len(mine), questions=len({r['id'] for r in mine}), pairs=len(mine) * SAMPLES,
                                 keys_sha16=keys_sha16(keys) if keys else None,
                                 pair_keys_sha16=keys_sha16(k for r in mine for k in fork_keys(r)) if keys else None,
                                 category=dict(Counter(r.get('category') for r in mine)))
            if not ok:
                groups[label]['by_reason'] = dict(Counter(arm[k][1] for k in keys))
        groups['keys_sha16_note'] = ("sha256 of the sorted fork keys 'id#sample' (the bank row's own sample) joined by a newline, "
                                     "first 16 hex; pair_keys_sha16 the same over the pair keys 'id#n', n = sample x 2 + k")
        res['armed'][name] = groups
    attempts = {}
    for name in banks:
        attempts[name] = {arm: recs for arm in ('py4fal-ref', 'py4fal')
                          if (recs := records_of(d / f'fork-bank-{name}' / arm)) is not None}
    # attempt 1's longest continuation over both banks and both arms (py2gen-186#2 in py4fal: 243,573), the headroom of the second sizing
    head_a1 = max([x['continuation'] for v in attempts.values() for recs in v.values() for x in recs] or [0])
    for name, rows in banks.items():
        lengths = [len(r['prompt_ids']) + len(r['prefix_ids']) for r in rows for _ in range(SAMPLES)]
        attempt = {}
        prompt = {k: len(r['prompt_ids']) for r in rows for k in fork_keys(r)}   # a record's `tokens` is prefix + continuation
        for arm, recs in attempts[name].items():
            tot = sorted((prompt[x['key']] + x['tokens'] for x in recs), reverse=True)
            attempt[arm] = dict(answers=len(recs), finish=dict(Counter(x['finish'] for x in recs)),
                                longest_total=tot[:7], longest_continuation=max(x['continuation'] for x in recs),
                                six_longest_total_sum=sum(tot[:6]), six_spare_if_concurrent=CTX - sum(tot[:6]),
                                answers_over_half_context=sum(t > CTX // 2 for t in tot))
        fits = {}
        for head, label in ((HEAD_PY4E, 'headroom_py4e_10509'), (head_a1, f'headroom_attempt1_{head_a1}')):
            fits[label] = {f'live_{n}': kv_room(lengths, n, head) for n in (1, 2, 3, 6)}
            ok = [n for n in range(1, 8) if kv_room(lengths, n, head)['spare'] >= 0]
            fits[label]['largest_live_that_fits'] = max(ok) if ok else 0
        res['kv'][name] = dict(prompt_plus_prefix=dict(max=max(lengths), median=sorted(lengths)[len(lengths) // 2]),
                               sizing=fits, attempt1=attempt)
    res['kv']['method'] = ('PY4e final kv_check (py4e-final-read-rules.json kv_check): per answer prompt_ids + prefix_ids of the bank row, '
                           'each fork counted twice (2 seeds), the live longest plus a continuation headroom each, against one pool of '
                           f'{CTX:,} cells (-kvu). attempt1: each arm\'s own stored totals per answer, the bank row\'s prompt plus the '
                           'record\'s `tokens` (prefix + continuation)')
    res['reading'] = (
        'At PY4e\'s headroom (10,509) the room bank fits six live answers; at attempt 1\'s longest continuation as the headroom it fits '
        'the number of live answers named in largest_live_that_fits (0 on the room bank: its longest prompt + prefix plus 243,573 is '
        'past the pool even alone). One answer that runs to the context fills the pool by itself, so no --live bounds it (the '
        'audit\'s reading: the 6 KV-slot failures came while py2gen-186#2 alone grew to the context). What bounds the cause is the '
        'answer-turn loop being caught (PB-37, --turn-anchor), not the number of answers in flight')
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps({k: res[k] for k in ('banks', 'armed')}, indent=1))
    print(json.dumps({n: {k: v for k, v in res['kv'][n].items() if k != 'sizing'} | {'largest_live': {h: x['largest_live_that_fits'] for h, x in res['kv'][n]['sizing'].items()}} for n in ('room', 'right')}, indent=1))


if __name__ == '__main__':
    sys.exit(main())
