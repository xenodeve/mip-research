"""The one read of fresh-1211's final half by A10 (results/modules-1205/py4f-fresh-read-rules.json, addendum A10 `read` and
`outcomes`), from the files finish-on-pc.sh and read-ban wrote: the room bank's pooled shard read (primary) and the right bank's read
(trade-off). Counts and ids only: no reply, value or gold is printed (the read files hold none of those fields that are printed here).

  python scripts/pc/f1211_final_read.py RUN [--json OUT]
  RUN  the copied run folder (read-bank-room-py4fal-shards.json and fork-bank-right/read-py4fal.json in it)

Written and tried first on the arm half's read files (C:/Users/xenod/mip-work/lanta-back/f1211-py4fal/py4f-fresh-1211, development
rows), which have the same schema, before it was run once on the final half. The outcome is named by A10's `outcomes` keys:
'pass' needs pass_bound 'pass' (rule AND reader, length wrong, lead >= 2, p < 0.05, unmeasured pairs as losses) and no stop on either
bank; a stop wins over a pass; 'unresolved' when the pass holds as read but not under the bound; otherwise 'no_pass'. A field the rule
needs that is missing raises: nothing is computed by hand.
"""
import argparse
import json
import pathlib
import sys

# A10 `read.stops` (A5 stop_rule, A3 scope, A8 stop_right_to_wrong): the read-ban `stop` lists, each on the ban arm; plus an answer
# with more than 2 answer rewinds (answer_rewinds.ban.over_two), a banned spelling equal to the box value (audit bans_not_false), a
# banned token taken (audit ban_token_taken). `stop` keys starting 'ref:' are the reference's own diagnostics, printed apart.
COUNT_FIELDS = ('bans_not_false', 'ban_token_taken')


def need(d, *path):
    o = d
    for k in path:
        if not isinstance(o, dict) or k not in o:
            raise KeyError('missing field ' + '.'.join(path))
        o = o[k]
    return o


def score(block):
    return {k: block[k] for k in ('ref', 'ban', 'ban_only', 'ref_only', 'p')} | {
        'ban_only_ids': len(block['ban_only_ids']), 'ref_only_ids': list(block['ref_only_ids'])}


def stops_of(d, name):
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


def fired(stops):
    return {k: v for k, v in stops.items() if (len(v) if isinstance(v, list) else v)}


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
        'only_one_arm': list(need(d, 'only_one_arm')),
        'unmeasured_pairs': need(att, 'unmeasured_pairs'), 'not_begun_pairs': need(att, 'not_begun_pairs'),
        'no_record_pairs': {k: att['no_record_pairs'][k] for k in ('pairs', 'questions', 'ids')},
        'flag_for_master': list(need(att, 'flag_for_master')),
        'sticky': {'ref': need(att, 'ref', 'sticky'), 'ban': need(att, 'ban', 'sticky')},
        'right_to_wrong_no_ban_step': need(d, 'right_to_wrong_no_ban_step'),
        'false_ended_no_ban_hit': {a: {k: need(d, 'false_ended_no_ban_hit', a)[k] for k in ('answers', 'questions')} for a in ('ref', 'ban')},
        'stops': stops_of(d, 'room'),
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('run')
    ap.add_argument('--json')
    a = ap.parse_args(argv)
    run = pathlib.Path(a.run)
    room_f = run / 'read-bank-room-py4fal-shards.json'
    right_f = run / 'fork-bank-right' / 'read-py4fal.json'
    for f in (room_f, right_f):
        if not f.is_file():
            raise SystemExit(f'missing {f}')
    room = read_one(json.loads(room_f.read_text(encoding='utf-8')))
    right_d = json.loads(right_f.read_text(encoding='utf-8'))
    right = read_one(right_d)
    stops_fired = {'room': fired(room['stops']), 'right': fired(right['stops'])}
    verdict = room['pass_bound']['verdict']
    if stops_fired['room'] or stops_fired['right']:
        outcome = 'stop'
    elif verdict == 'pass':
        outcome = 'pass'
    elif verdict == 'unresolved':
        outcome = 'unresolved'
    elif verdict == 'no pass':
        outcome = 'no_pass'
    else:
        raise SystemExit(f'pass_bound verdict not known: {verdict!r}')
    out = {'outcome_key': outcome, 'primary_room': room, 'trade_off_right': right, 'stops_fired': stops_fired}
    txt = json.dumps(out, indent=1, ensure_ascii=False)
    print(txt)
    if a.json:
        pathlib.Path(a.json).write_text(txt + '\n', encoding='utf-8')


if __name__ == '__main__':
    sys.exit(main())
