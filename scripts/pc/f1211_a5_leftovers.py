"""f1211_a5_leftovers.py: the A5 read leftovers on fresh-1211's ARM-half py4fal pair (py4fal against py4fal-ref), read rules
results/modules-1205/py4f-fresh-read-rules.json addendum A5 read.still_by_hand and A9 read.beside. CPU only; no engine, no GPU, no reader.

Reads, per bank folder of the copied run (fork-bank-right, fork-bank-room-c00/c01/c02): each arm's records.json (fields only: id,
sample, right, finish, continuation_tokens, events kinds, shadow_bans, first_reply_ids, fork_prefix_tokens), the bank file (its ids
and samples only: the pair keys), the arm-half rows file (id -> family / nesting / size) and the read-ban outputs finish-on-pc.sh
wrote (read-py4fal.json per bank, read-bank-room-py4fal-shards.json): their counts and id lists only. Never verdicts.json, triage.json,
a reader log or a text field. Writes ids and counts only: no value, gold, box value or reply text.

  1. false_ended_no_ban_hit's reason (by hand; see A5-LEFTOVERS.md): not computed here.
  2. per cell: (a) bank x shard x arm, (b) family x nesting x size x arm (A5's cell, joined from the rows file by id): rule right,
     wrong (finish stop, rule wrong), length (finish in py4d_fork.WRONG_FINISHES: wrong whatever the rule), no record; the reader's
     right where read-ban's lists determine each arm's right set (derive_right_sets).
  3. tokens with cause: continuation tokens per question and per class: runaways (finish length) apart; then answers with a ban step
     (py4d_fork.ban_steps) split by where the pair's first replies part (py4d_fork._parting): at a step that carried the ban (act),
     before the first ban or after a ban at a step without one (path noise), identical first reply; and answers with no ban step,
     split by an answer act (rewind or close) in either arm or none (path noise).
  4. rule / reader differ: from read-ban's own rule and reader blocks (derive_right_sets), never from verdicts.

  python scripts/pc/f1211_a5_leftovers.py --run RUN --banks BANKDIR --rows GEN_ARM_JSONL --out OUT.json
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

BANKS = ('bank-right', 'bank-room-c00', 'bank-room-c01', 'bank-room-c02')
ARMS = ('py4fal-ref', 'py4fal')
SAMPLES = 2   # py4f_fork.sh SAMPLES: each fork row runs twice, keys id#(sample x 2 + k)


def q_of(key):
    return key.split('#')[0]


def nq(keys):
    return len({q_of(k) for k in keys})


def pair_keys(bank_rows, samples=SAMPLES):
    return [f"{r['id']}#{int(r['sample']) * samples + k}" for r in bank_rows for k in range(samples)]


def derive_right_sets(block, keys):
    """Each arm's right set from a read-ban block (ref, ban, ban_only_ids, ref_only_ids) over `keys`, when the counts determine it:
    no answer right in both arms (both = ref - ref_only = 0), or one arm right on every key. Else None (not determined)."""
    keys = list(keys)
    both = block['ref'] - len(block['ref_only_ids'])
    if both != block['ban'] - len(block['ban_only_ids']):
        raise ValueError('inconsistent block')
    if both == 0:
        return dict(ref=set(block['ref_only_ids']), ban=set(block['ban_only_ids']))
    if block['ban'] == len(keys):
        return dict(ref=set(keys) - set(block['ban_only_ids']), ban=set(keys))
    if block['ref'] == len(keys):
        return dict(ref=set(keys), ban=set(keys) - set(block['ref_only_ids']))
    return None


def differ(rule_sets, reader_sets):
    """Per arm: rule right and reader wrong, rule wrong and reader right (sorted ids); None when either side is not determined."""
    if rule_sets is None or reader_sets is None:
        return None
    return {n: dict(rule_right_reader_wrong=sorted(rule_sets[n] - reader_sets[n]),
                    rule_wrong_reader_right=sorted(reader_sets[n] - rule_sets[n])) for n in ('ref', 'ban')}


def outcome(rec, wrong_finishes):
    if rec is None:
        return 'no_record'
    if rec.get('finish') in wrong_finishes:
        return 'length'
    return 'right' if rec.get('right') else 'wrong'


def tally(keys, recs, wrong_finishes, reader_right=None):
    c = Counter(outcome(recs.get(k), wrong_finishes) for k in keys)
    out = dict(answers=len(keys), questions=nq(keys), right=c['right'], wrong=c['wrong'], length=c['length'], no_record=c['no_record'],
               right_ids=sorted(k for k in keys if outcome(recs.get(k), wrong_finishes) == 'right'),
               length_ids=sorted(k for k in keys if outcome(recs.get(k), wrong_finishes) == 'length'),
               no_record_ids=sorted(k for k in keys if recs.get(k) is None))
    if reader_right is not None:   # the reader's right, length read as wrong (A7)
        rr = [k for k in keys if k in reader_right and outcome(recs.get(k), wrong_finishes) != 'length']
        out['reader_right'] = len(rr)
    return out


TOUCH_KINDS = ('answer rewind', 'answer close')   # py4d_fork.TOUCH_KINDS: the answer acts (no ban)


def answer_acts(rec):
    return sum(e.get('kind') in TOUCH_KINDS for e in (rec or {}).get('events') or ())


def token_class(has_ban_step, parting, acts=0):
    if not has_ban_step:
        return 'no ban step, an answer act in either arm' if acts else 'no ban step, no act (path noise)'
    if parting == 'parted at a step that carried the ban':
        return 'ban step, parted at a ban (act)'
    if parting == 'identical first reply':
        return 'ban step, identical first reply'
    return 'ban step, parted without a ban there (path noise)'


def token_split(keys, ref, ban, wrong_finishes, ban_steps, parting):
    """Continuation tokens per class and per question. `ban_steps(rec)` and `parting(ref, ban)` are py4d_fork's."""
    tok = lambda x: int((x or {}).get('continuation_tokens') or 0)   # noqa: E731
    run = sorted(k for k in keys if (ban.get(k) or {}).get('finish') in wrong_finishes or (ref.get(k) or {}).get('finish') in wrong_finishes)
    cls = {}
    for k in keys:
        if k in run or k not in ref or k not in ban:
            continue
        cls[k] = token_class(bool(ban_steps(ban[k])), parting(ref[k], ban[k])[0], answer_acts(ref[k]) + answer_acts(ban[k]))
    by_cls = {}
    for c in sorted(set(cls.values())):
        ks = [k for k, v in cls.items() if v == c]
        by_cls[c] = dict(answers=len(ks), questions=nq(ks), ban=sum(tok(ban[k]) for k in ks), ref=sum(tok(ref[k]) for k in ks))
    per_q = defaultdict(lambda: defaultdict(lambda: dict(answers=0, ban=0, ref=0)))
    for k, c in cls.items():
        d = per_q[q_of(k)][c]
        d['answers'] += 1
        d['ban'] += tok(ban[k])
        d['ref'] += tok(ref[k])
    return dict(
        total=dict(ban=sum(tok(ban.get(k)) for k in keys), ref=sum(tok(ref.get(k)) for k in keys)),
        runaways=dict(ids=run, ban=sum(tok(ban.get(k)) for k in run), ref=sum(tok(ref.get(k)) for k in run),
                      ban_steps={k: len(ban_steps(ban[k])) for k in run if k in ban}),
        by_class=by_cls,
        with_ban_step=dict(answers=sum(1 for v in cls.values() if v.startswith('ban step')),
                           questions=nq([k for k, v in cls.items() if v.startswith('ban step')]),
                           ban=sum(tok(ban[k]) for k, v in cls.items() if v.startswith('ban step')),
                           ref=sum(tok(ref[k]) for k, v in cls.items() if v.startswith('ban step'))),
        answer_act_ids=sorted(k for k, v in cls.items() if v == 'no ban step, an answer act in either arm'),
        per_question={q: {c: dict(v) for c, v in sorted(d.items())} for q, d in sorted(per_q.items(), key=lambda x: int(x[0].split('-')[-1]))})


def load_records(d):
    return {f"{x['id']}#{x['sample']}": x for x in json.loads((Path(d) / 'records.json').read_text(encoding='utf-8'))}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--run', required=True, help='the copied run folder (py4f-fresh-1211 of the ARM half)')
    p.add_argument('--banks', required=True, help='the folder of the bank files that ran')
    p.add_argument('--rows', required=True, help='the arm-half rows file (gen-arm.jsonl): id, family, nesting, size')
    p.add_argument('--out', required=True)
    a = p.parse_args(argv)
    from scripts.pc import py4d_fork as F
    run = Path(a.run)
    meta = {}
    for ln in Path(a.rows).read_text(encoding='utf-8').splitlines():
        if ln.strip():
            r = json.loads(ln)
            meta[r['id']] = f"{r['family']}/n{r['nesting']}/{r['size']}"
    out = dict(by_bank_shard_arm={}, by_cell={}, differ={}, tokens={})
    room_keys, room = [], {n: {} for n in ARMS}
    cell_keys = defaultdict(list)
    for b in BANKS:
        rows = [json.loads(x) for x in (Path(a.banks) / f'{b}.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
        keys = pair_keys(rows)
        recs = {n: load_records(run / f'fork-{b}' / n) for n in ARMS}
        rd = json.loads((run / f'fork-{b}' / 'read-py4fal.json').read_text(encoding='utf-8'))
        if sorted(rd.get('only_one_arm') or []) or rd['pairs'] != len(keys):
            raise SystemExit(f'{b}: read-ban pairs {rd["pairs"]} against {len(keys)} keys')
        rule_s, reader_s = derive_right_sets(rd['rule'], keys), derive_right_sets(rd['reader'], keys)
        if rule_s is not None:   # the derived rule sets must be the records' own rule (finish ignored, as read-ban's 'rule')
            for n, arm in (('ref', ARMS[0]), ('ban', ARMS[1])):
                own = {k for k in keys if (recs[arm].get(k) or {}).get('right')}
                if own != rule_s[n]:
                    raise SystemExit(f'{b} {arm}: the derived rule set is not the records\' rule')
        out['differ'][b] = differ(rule_s, reader_s) or 'not available: read-ban\'s lists do not determine each arm\'s right set'
        out['by_bank_shard_arm'][b] = {arm: tally(keys, recs[arm], F.WRONG_FINISHES,
                                                  None if reader_s is None else reader_s['ref' if arm == ARMS[0] else 'ban'])
                                       for arm in ARMS}
        bank = 'right' if b == 'bank-right' else 'room'
        for k in keys:
            cell_keys[(bank, meta[q_of(k)])].append((k, b, rule_s, reader_s, recs))
        if bank == 'room':
            room_keys += keys
            for n in ARMS:
                room[n].update(recs[n])
        else:
            out['tokens']['bank-right'] = token_split(keys, recs[ARMS[0]], recs[ARMS[1]], F.WRONG_FINISHES, F.ban_steps, F._parting)
    for (bank, cell), items in sorted(cell_keys.items()):
        d = out['by_cell'].setdefault(bank, {}).setdefault(cell, {})
        for arm, n in ((ARMS[0], 'ref'), (ARMS[1], 'ban')):
            ks = [k for k, *_ in items]
            recs_all = {k: r[arm].get(k) for k, _b, _r, _s, r in items if r[arm].get(k) is not None}
            rr = None if any(s is None for _k, _b, _r, s, _x in items) else {k for k, _b, _r, s, _x in items if k in s[n]}
            d[arm] = tally(ks, recs_all, F.WRONG_FINISHES, rr)
    out['tokens']['bank-room'] = token_split(room_keys, room[ARMS[0]], room[ARMS[1]], F.WRONG_FINISHES, F.ban_steps, F._parting)
    sh = json.loads((run / 'read-bank-room-py4fal-shards.json').read_text(encoding='utf-8'))
    out['differ']['bank-room (shards read)'] = differ(derive_right_sets(sh['rule'], room_keys),
                                                      derive_right_sets(sh['reader'], room_keys)) or 'not available'
    out['checks'] = dict(room_pairs=len(room_keys), shards_read_pairs=sh['pairs'],
                         room_continuation_tokens_read=sh['continuation_tokens'],
                         room_continuation_tokens_here=out['tokens']['bank-room']['total'])
    Path(a.out).write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')
    print('written', a.out)


if __name__ == '__main__':
    main()
