"""The one read of fresh-1211's final half by A10 (results/modules-1205/py4f-fresh-read-rules.json, addendum A10 `read` and
`outcomes`), from the files finish-on-pc.sh and read-ban wrote: the room bank's pooled shard read (primary) and the right bank's read
(trade-off). Counts and ids only: no reply, value or gold is printed (the read files hold none of those fields that are printed here).

  python scripts/pc/f1211_final_read.py RUN [--json OUT] [--rows ROWS_JSONL] [--armed ARMED_KEYS_JSON]
  RUN     the copied run folder (read-bank-room-py4fal-shards.json and fork-bank-right/read-py4fal.json in it)
  --rows  the half's rows file (gen-final.jsonl / gen-arm.jsonl): id, family, nesting, size only (the per-cell report)
  --armed the room bank's armed / not-armed fork and pair keys (scripts/pc/f1211_armed_keys.py, checked there against the bank
          addendum's sha16s): the armed-only counts

Written and tried first on the arm half's read files (C:/Users/xenod/mip-work/lanta-back/f1211-py4fal/py4f-fresh-1211, development
rows), which have the same schema, before it was run once on the final half. The outcome is named by A10's `outcomes` keys:
'pass' needs pass_bound 'pass' (rule AND reader, length wrong, lead >= 2, p < 0.05, unmeasured pairs as losses) and no stop on either
bank; a stop wins over a pass; 'unresolved' when the pass holds as read but not under the bound; otherwise 'no_pass'. A field the rule
needs that is missing raises: nothing is computed by hand.

Beside the outcome (A10 `read.headline` and `read.beside`; none changes the verdict), added 2026-12-18 after the read, on the same
read files plus the room bank's records:
  by_question   per score block: questions with a py4fal-only pair and no ref-only pair, and the reverse (a question = the pair id
                before '#'), with the one-sided sign p over those questions (py4d_fork.sign_p); questions with both listed apart.
                Each pair-level p is also given exact from the counts (the read file rounds it).
  ref_stop_keys the read-ban `stop` keys starting 'ref:' (the reference's own diagnostics), printed apart, never a stop.
  touches       read-ban `audit` split by the answers that ended right and wrong BY THE PLAIN RULE (rule as scored: a `length`
                runaway that the rule scores right is in `right`), with after_ban and answer_acts.
  tokens_cause  `tokens_and_time` and `parting` as read-ban wrote them: a split by answer act within each arm (different answers in
                each arm, not paired) and the parting counts (no tokens in `parting`).
  records       (when the run folder holds the room shards' records) each arm's records over its shard chains, records.json only
                (fields id, sample, right, finish, continuation_tokens, events kinds, shadow_bans, first_reply_ids,
                fork_prefix_tokens): never verdicts.json. A chain is fork-bank-room-cNN then -r2, -r3: the first attempt's record stands
                and a later attempt's records replace only the keys the attempt before named `hit` in its dead.json (py4d_fork
                load_chain's rule, without its verdict loading). Gated against the read file (pairs, finishes, continuation tokens,
                rule right counts); a mismatch refuses. From them: the runaways (finish `length`) by id with their tokens apart and the
                continuation tokens without them (PB-51); the per-cell report (--rows; f1211_a5_leftovers.tally, rule right with a
                `length` answer wrong; the reader per cell only where read-ban's lists fix each arm's right set); the armed-only
                counts (--armed); the arm half's token split by act / path noise (f1211_a5_leftovers.token_split).
"""
import argparse
import json
import pathlib
import sys
from collections import Counter, defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

# A10 `read.stops` (A5 stop_rule, A3 scope, A8 stop_right_to_wrong): the read-ban `stop` lists, each on the ban arm; plus an answer
# with more than 2 answer rewinds (answer_rewinds.ban.over_two), a banned spelling equal to the box value (audit bans_not_false), a
# banned token taken (audit ban_token_taken). `stop` keys starting 'ref:' are the reference's own diagnostics, printed apart.
COUNT_FIELDS = ('bans_not_false', 'ban_token_taken')
ARMS = ('py4fal-ref', 'py4fal')
SCORE_BLOCKS = (('rule, length wrong (headline)', ('length_wrong', 'rule')), ('reader, length wrong', ('length_wrong', 'reader')),
                ('corrected', ('corrected',)), ('plain rule (runaways as scored)', ('rule',)),
                ('plain reader (runaways as scored)', ('reader',)))


def need(d, *path):
    o = d
    for k in path:
        if not isinstance(o, dict) or k not in o:
            raise KeyError('missing field ' + '.'.join(path))
        o = o[k]
    return o


def q_of(key):
    return key.split('#')[0]


def sign_p(wins, losses):
    """One-sided sign test: P(X >= wins) for X ~ Bin(wins + losses, 1/2) (py4d_fork.sign_p, copied so the printer needs no tree)."""
    from math import comb
    n = wins + losses
    return 1.0 if n == 0 else sum(comb(n, k) for k in range(wins, n + 1)) / 2 ** n


def score(block):
    return {k: block[k] for k in ('ref', 'ban', 'ban_only', 'ref_only', 'p')} | {
        'p_exact': sign_p(block['ban_only'], block['ref_only']),
        'ban_only_ids': len(block['ban_only_ids']), 'ref_only_ids': list(block['ref_only_ids'])}


def by_question(block):
    ban_q, ref_q = {q_of(k) for k in block['ban_only_ids']}, {q_of(k) for k in block['ref_only_ids']}
    b, r = sorted(ban_q - ref_q), sorted(ref_q - ban_q)
    return dict(ban_only_q=len(b), ref_only_q=len(r), both_sides_q=sorted(ban_q & ref_q), p=sign_p(len(b), len(r)), ref_only_q_ids=r)


def stops_of(d):
    out = {}
    for k, v in need(d, 'stop').items():
        if k.startswith('ref:'):
            continue
        out[k] = list(v)
    out['ban: more than 2 answer rewinds'] = list(need(d, 'answer_rewinds', 'ban', 'over_two'))
    for side in ('right', 'wrong'):
        for f in COUNT_FIELDS:
            n = need(d, 'audit', side, f)
            out[f'{f} ({side} answers)'] = n
    return out


def ref_stop_keys(d):
    return {k: list(v) for k, v in need(d, 'stop').items() if k.startswith('ref:')}


def fired(stops):
    return {k: v for k, v in stops.items() if (len(v) if isinstance(v, list) else v)}


def outcome_of(room, right):
    """A10 `outcomes` key from two read_one results: a stop on either bank wins; else pass_bound's verdict on the room bank."""
    if fired(room['stops']) or fired(right['stops']):
        return 'stop'
    verdict = room['pass_bound']['verdict']
    if verdict == 'pass':
        return 'pass'
    if verdict == 'unresolved':
        return 'unresolved'
    if verdict == 'no pass':
        return 'no_pass'
    raise ValueError(f'pass_bound verdict not known: {verdict!r}')


TOUCH_FIELDS = ('answers', 'ban_answers', 'ban_steps', 'bans_false', 'bans_not_false', 'ban_token_taken', 'steered_right',
                'steered_wrong', 'closes_equal', 'closes_not_equal', 'closes_after_steer', 'closes_reply_equal', 'closes_reply_differs',
                'returns_false', 'returns_not_false')


def touches(d):
    au = need(d, 'audit')
    return dict(split='by the plain rule (rule as scored: a `length` runaway the rule scores right is in `right`)',
                right={f: need(au, 'right', f) for f in TOUCH_FIELDS}, wrong={f: need(au, 'wrong', f) for f in TOUCH_FIELDS},
                withheld=need(d, 'withheld'), after_ban=need(d, 'after_ban'),
                answer_acts={a: {kind: {k: v for k, v in x.items() if k in ('answers', 'questions', 'rule', 'reader')}
                                 for kind, x in need(d, 'answer_acts', a).items()} for a in ('ref', 'ban')},
                ban_read_unknown={a: {k: need(d, 'ban_read_unknown', a)[k] for k in ('steps', 'values', 'answers', 'questions', 'ids')}
                                  for a in ('ref', 'ban')})


def tokens_cause(d):
    return dict(continuation_tokens=need(d, 'continuation_tokens'), tokens_and_time=need(d, 'tokens_and_time'),
                parting={k: {f: v[f] for f in ('answers', 'questions')} for k, v in need(d, 'parting').items()},
                note='tokens_and_time splits each arm by an answer act (rewind or close) in that arm: different answers in each arm, '
                     'not paired; parting holds counts only, no tokens')


def read_one(d):
    lw = need(d, 'length_wrong')
    pb = need(d, 'pass_bound')
    att = need(d, 'attempts')
    return {
        'pairs': need(d, 'pairs'), 'questions': need(d, 'questions'),
        'missing_verdicts': need(d, 'missing_verdicts'),
        'headline_rule_length_wrong': score(need(lw, 'rule')),
        'headline_reader_length_wrong': score(need(lw, 'reader')),
        'pass_bound': {'verdict': need(pb, 'verdict'),
                       'rule': {k: pb['length_wrong_rule'][k] for k in ('lead_plain', 'p_plain', 'pass_plain', 'lead_bound', 'p_bound', 'pass_bound')},
                       'reader': {k: pb['length_wrong_reader'][k] for k in ('lead_plain', 'p_plain', 'pass_plain', 'lead_bound', 'p_bound', 'pass_bound')},
                       'extra_losses': need(pb, 'extra_losses')},
        'beside': {'corrected': score(need(d, 'corrected')), 'plain_rule': score(need(d, 'rule')),
                   'plain_reader': score(need(d, 'reader')),
                   'finish': need(d, 'finish'), 'right_by_class': need(d, 'right_by_class'),
                   'length_answers': need(lw, 'length_answers'),
                   'continuation_tokens': need(d, 'continuation_tokens')},
        'by_question': {name: by_question(need(d, *path)) for name, path in SCORE_BLOCKS},
        'only_one_arm': list(need(d, 'only_one_arm')),
        'unmeasured_pairs': need(att, 'unmeasured_pairs'), 'not_begun_pairs': need(att, 'not_begun_pairs'),
        'no_record_pairs': {k: att['no_record_pairs'][k] for k in ('pairs', 'questions', 'ids')},
        'flag_for_master': list(need(att, 'flag_for_master')),
        'sticky': {'ref': need(att, 'ref', 'sticky'), 'ban': need(att, 'ban', 'sticky')},
        'right_to_wrong_no_ban_step': need(d, 'right_to_wrong_no_ban_step'),
        'false_ended_no_ban_hit': {a: {k: need(d, 'false_ended_no_ban_hit', a)[k] for k in ('answers', 'questions')} for a in ('ref', 'ban')},
        'stops': stops_of(d),
        'ref_stop_keys': ref_stop_keys(d),
        'touches': touches(d),
        'tokens_cause': tokens_cause(d),
    }


# ---- the room bank's records (records.json only) ----

def _records(p):
    return {f"{x['id']}#{x['sample']}": x for x in json.loads(p.read_text(encoding='utf-8'))}


def room_records(run, arm):
    """{key: record} of one arm over the room shards' chains (fork-bank-room-cNN, -r2, -r3), records.json and dead.json only."""
    out = {}
    for first in sorted(p for p in run.glob('fork-bank-room-c[0-9][0-9]') if p.is_dir()):
        chain = [first] + [q for q in (first.parent / f'{first.name}-r2', first.parent / f'{first.name}-r3') if q.is_dir()]
        R = _records(chain[0] / arm / 'records.json') if (chain[0] / arm / 'records.json').exists() else {}
        for prev, nxt in zip(chain, chain[1:]):
            dj = json.loads((prev / 'dead.json').read_text(encoding='utf-8'))
            want = set(((dj.get('arms') or {}).get(arm) or {}).get('hit') or ())
            p = nxt / arm / 'records.json'
            r2 = _records(p) if p.exists() else {}
            extra = sorted(set(r2) - want)
            if extra:
                raise SystemExit(f'{nxt}/{arm}: records of keys the attempt before did not name hit: {extra[:5]}')
            for k in want:
                R.pop(k, None)
            R.update(r2)
        for k in R:
            if k in out:
                raise SystemExit(f'{k} in two shards')
        out.update(R)
    return out


def gate(recs, d):
    """The merged records against the read file: pairs, finishes, continuation tokens, plain rule right counts."""
    from scripts.pc import py4d_fork as F   # WRONG_FINISHES only
    for n, arm in (('ref', ARMS[0]), ('ban', ARMS[1])):
        R = recs[arm]
        got = dict(pairs=len(R), finish=dict(Counter(x.get('finish') for x in R.values())),
                   tokens=sum(int(x.get('continuation_tokens') or 0) for x in R.values()), right=sum(bool(x.get('right')) for x in R.values()))
        exp = dict(pairs=need(d, 'pairs'), finish=need(d, 'finish', n), tokens=need(d, 'continuation_tokens', n), right=need(d, 'rule', n))
        if got != exp:
            raise SystemExit(f'{arm}: merged records {got} are not the read\'s {exp}')
        lw = sorted(k for k, x in R.items() if x.get('finish') in F.WRONG_FINISHES)
        if lw != sorted(need(d, 'length_wrong', 'length_answers', n, 'ids')):
            raise SystemExit(f'{arm}: length answers {lw} are not the read\'s')
    if set(recs[ARMS[0]]) != set(recs[ARMS[1]]):
        raise SystemExit('the two arms hold different keys')


def runaways(recs):
    from scripts.pc import py4d_fork as F
    out = {}
    for n, arm in (('ref', ARMS[0]), ('ban', ARMS[1])):
        R = recs[arm]
        run = sorted(k for k, x in R.items() if x.get('finish') in F.WRONG_FINISHES)
        tok = lambda k: int(R[k].get('continuation_tokens') or 0)   # noqa: E731
        out[n] = dict(ids={k: dict(continuation_tokens=tok(k), ban_steps=len(F.ban_steps(R[k]))) for k in run},
                      runaway_tokens=sum(tok(k) for k in run),
                      tokens_without_runaways=sum(tok(k) for k in R if k not in run), answers_without_runaways=len(R) - len(run))
    # the same keys in both arms, the runaways of either arm left out of both
    both = sorted({k for n in out for k in out[n]['ids']})
    out['without_either_arms_runaways'] = {n: sum(int(recs[a][k].get('continuation_tokens') or 0) for k in recs[a] if k not in both)
                                           for n, a in (('ref', ARMS[0]), ('ban', ARMS[1]))} | {'answers': len(recs[ARMS[0]]) - len(both)}
    return out


def armed_only(d, recs, armed):
    from scripts.pc import py4d_fork as F
    out = {}
    for part in ('armed', 'not_armed'):
        keys = set(armed[part]['pair_keys'])
        p = dict(pairs=len(keys), questions=len({q_of(k) for k in keys}))
        for name, path in SCORE_BLOCKS:
            blk = need(d, *path)
            b, r = [k for k in blk['ban_only_ids'] if k in keys], [k for k in blk['ref_only_ids'] if k in keys]
            p[name] = dict(ban_only=len(b), ref_only=len(r), lead=len(b) - len(r), p=sign_p(len(b), len(r)),
                           ban_only_q=len({q_of(k) for k in b}), ref_only_ids=r)
        lw = lambda x: bool(x.get('right')) and x.get('finish') not in F.WRONG_FINISHES   # noqa: E731
        p['rule_length_wrong_right'] = {n: sum(lw(recs[a][k]) for k in keys if k in recs[a]) for n, a in (('ref', ARMS[0]), ('ban', ARMS[1]))}
        p['ban_arm_answers_with_a_ban_step'] = sum(bool(F.ban_steps(recs[ARMS[1]][k])) for k in keys if k in recs[ARMS[1]])
        out[part] = p
    out['note'] = ('the reader\'s per-arm right totals per partition are not given: they need the answers right in both arms, '
                   'which read-ban\'s lists do not hold and verdicts are not opened')
    return out


def per_cell(recs, rows_file, d):
    from scripts.pc import py4d_fork as F
    from scripts.pc import f1211_a5_leftovers as L
    meta = {}
    for ln in pathlib.Path(rows_file).read_text(encoding='utf-8').splitlines():
        if ln.strip():
            r = json.loads(ln)
            meta[r['id']] = f"{r['family']}/n{r['nesting']}/{r['size']}"
    keys = sorted(recs[ARMS[0]])
    reader = L.derive_right_sets(need(d, 'reader'), keys)
    cells = defaultdict(list)
    for k in keys:
        cells[meta[q_of(k)]].append(k)
    out = {}
    for c, ks in sorted(cells.items()):
        out[c] = {a: {f: v for f, v in L.tally(ks, recs[a], F.WRONG_FINISHES,
                                               None if reader is None else reader['ref' if a == ARMS[0] else 'ban']).items()
                      if f not in ('no_record_ids',)} for a in ARMS}
    return dict(cells=out, reader=('per cell' if reader is not None else
                                   'not given: read-ban\'s lists do not fix each arm\'s reader-right set (answers right in both arms)'))


def token_split(recs):
    from scripts.pc import py4d_fork as F
    from scripts.pc import f1211_a5_leftovers as L
    keys = sorted(recs[ARMS[0]])
    s = L.token_split(keys, recs[ARMS[0]], recs[ARMS[1]], F.WRONG_FINISHES, F.ban_steps, F._parting)
    s.pop('per_question', None)
    return s


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('run')
    ap.add_argument('--json')
    ap.add_argument('--rows')
    ap.add_argument('--armed')
    a = ap.parse_args(argv)
    run = pathlib.Path(a.run)
    room_f = run / 'read-bank-room-py4fal-shards.json'
    right_f = run / 'fork-bank-right' / 'read-py4fal.json'
    for f in (room_f, right_f):
        if not f.is_file():
            raise SystemExit(f'missing {f}')
    room_d = json.loads(room_f.read_text(encoding='utf-8'))
    room = read_one(room_d)
    right_d = json.loads(right_f.read_text(encoding='utf-8'))
    right = read_one(right_d)
    stops_fired = {'room': fired(room['stops']), 'right': fired(right['stops'])}
    try:
        outcome = outcome_of(room, right)
    except ValueError as e:
        raise SystemExit(str(e))
    out = {'outcome_key': outcome, 'primary_room': room, 'trade_off_right': right, 'stops_fired': stops_fired}
    if any(run.glob('fork-bank-room-c[0-9][0-9]')):
        recs = {arm: room_records(run, arm) for arm in ARMS}
        gate(recs, room_d)
        rec = {'gate': 'merged records equal the read on pairs, finishes, continuation tokens, plain rule right and length ids',
               'runaways': runaways(recs), 'token_split_act_or_path_noise': token_split(recs)}
        if a.rows:
            rec['per_cell'] = per_cell(recs, a.rows, room_d)
        if a.armed:
            rec['armed_only'] = armed_only(room_d, recs, json.loads(pathlib.Path(a.armed).read_text(encoding='utf-8')))
        out['room_records'] = rec
    txt = json.dumps(out, indent=1, ensure_ascii=False)
    print(txt)
    if a.json:
        pathlib.Path(a.json).write_text(txt + '\n', encoding='utf-8')


if __name__ == '__main__':
    sys.exit(main())
