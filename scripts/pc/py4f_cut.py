"""py4f_cut.py: PY4f-tc's fork test AT THE ACT (modules master plan PY4f-tc, stage A; PB-37's second shape). CPU only; the engine run
is scripts/pc/py4d_fork.py run on the bank this writes (its CUT_KIND rows: build_cut / fire_cut).

The answer `py2gen-186#2` of PY4f attempt 1 (`py4fal`, fresh94 room bank) ran to the context: its reply wrote `</think>` once a round and
no answer-turn read ever saw two rounds. With --turn-anchor the replay (results/modules-1205/py4f-tc-replay.json) fires the exact-cycle
read at answer-turn token 10,240. Rather than re-roll the whole reply (void if the on arm never re-enters the loop), the stored answer is
cut just before that fire: the state is the stored (off) arm's at the cut, the stored request that ends at the fire is taken on CPU so
the act lands on the stored text for every seed, and the engine generates only what follows the act, for the on arm only (the off arm
is on record from the cut on).

  bank    one stored answer -> one CUT_KIND bank row (the fork bank's row + the reply up to the cut + the request to the fire + the
          spent rewinds + the seeds by sample index). Checks: the bank row's prefix is the answer's ids through the turn's `</think>`,
          the stored seed is seed_of(1, id, sample), no event the ban reads (a step back, a return) after the turn's start.
  check   the acceptance on CPU, no engine: build the cut with the on arm (py4fta) and the off arm (py4fal), assert the turn's start,
          take the stored request to the fire: the on arm acts there, the off arm does not; the off arm then goes on over the whole
          stored continuation in its own request sizes and must never act (the replay's `none`); vLLM's known limits (vllm_refusal)
          are checked on every request read. Also reruns turn_anchor_replay's own read of the stored answer, to compare positions.
  read    the on arm's continuations against the stored off answer at the cut: finish, rule verdict, every act with its position, its
          reason (the read that fired) and whether its window started before the last mark, tokens and seconds. An answer that
          finished `length` (it ran to the context) or `loop uncaught` (the runaway stop, py4d_fork.RUNAWAY_TOKENS since its last act)
          counts wrong on rule and reader whatever the rule says of its text (read rules addendum A5, rule d as corrected 2026-12-12):
          the stored off answer of py2gen-186#2 finished `length`, so it is wrong, and an on seed that finishes `stop` and right is a
          gain; the stored rule verdicts stay beside as a diagnostic.

Prints and writes ids, counts, positions and hashes only: no text, gold, value or reply is printed (records.json is read for id,
sample, seed, events, finish, right, tokens and seconds; verdicts.json, triage.json, reader logs and .env are never opened).
4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (the stored answer's build)."""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.pc import py4d_fork as F   # noqa: E402

ON, OFF = 'py4fta', 'py4fal'


def _sha(ids):
    return hashlib.sha256(json.dumps(list(ids)).encode()).hexdigest()[:16]


def _stored(records, key):
    """(ids.jsonl line, record) of `id#sample` in a run folder."""
    rid, sample = key.rsplit('#', 1)
    sample = int(sample)
    line = None
    with open(Path(records) / 'ids.jsonl', encoding='utf-8') as fh:
        for ln in fh:
            if ln.startswith('{"id": "' + rid + '"') or f'"id": "{rid}"' in ln[:200]:
                x = json.loads(ln)
                if x['id'] == rid and int(x.get('sample', 0)) == sample:
                    line = x
                    break
    recs = json.loads((Path(records) / 'records.json').read_text(encoding='utf-8'))
    rec = next(x for x in recs if x['id'] == rid and int(x.get('sample', 0)) == sample)
    if line is None:
        raise SystemExit(f'{key}: not in {records}/ids.jsonl')
    return line, rec


def cmd_bank(a):
    from tools.igc import code_check as CC, tir4b as T
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(a.model)
    close = tok.convert_tokens_to_ids('</think>')
    line, rec = _stored(a.records, a.key)
    out = list(line['out_ids'])
    rid = line['id']
    bank = [json.loads(ln) for ln in Path(a.bank).read_text(encoding='utf-8').splitlines() if ln.strip()]
    row = next((x for x in bank if x['id'] == rid and int(x['sample']) == int(rec['fork_sample'])), None)
    if row is None:
        raise SystemExit(f"{a.key}: no row of {a.bank} with sample {rec['fork_sample']}")
    turn = len(row['prefix_ids'])
    if out[:turn] != list(row['prefix_ids']) or out[turn - 1] != close or line['prompt_ids'] != row['prompt_ids']:
        raise SystemExit(f'{a.key}: the stored ids do not start with the bank row prefix through its </think>')
    if int(rec['seed']) != T.seed_of(1, rid, int(rec['sample'])):
        raise SystemExit(f'{a.key}: stored seed {rec["seed"]} is not seed_of(1, id, {rec["sample"]})')
    fire = a.fire
    cut = a.cut if a.cut is not None else fire - T.CHUNK
    if not turn < cut < fire <= len(out):
        raise SystemExit(f'cut {cut} / fire {fire} not inside the reply ({turn}..{len(out)})')
    ev = rec.get('events') or ()
    read_by_ban = [e for e in ev if e.get('at', 0) > turn and (e.get('kind') == CC.KIND or e.get('kind') == CC.RETURN_KIND)]
    if read_by_ban:
        raise SystemExit(f'{len(read_by_ban)} step back / return events after the turn: the ban state would need them')
    before = [e for e in ev if e.get('at', 0) <= cut]
    after = [e for e in ev if e.get('at', 0) > cut]
    rewinds = sum(e.get('kind') == 'answer rewind' for e in before)
    cut_row = dict(row, fork_kind=F.CUT_KIND, cut_reply_ids=out[turn:cut], fire_ids=out[cut:fire], cut_rewinds=rewinds,
                   cut_samples=list(a.samples), turn_start=turn, cut_at=cut, fire_at=fire,
                   cut_source=dict(records=str(a.records), key=a.key, seed=rec['seed'], out_sha=_sha(out), out_tokens=len(out),
                                   cut_sha=_sha(out[:cut]), fire_sha=_sha(out[cut:fire])),
                   off_on_record=dict(finish=rec.get('finish'), right=rec.get('right'), tokens=rec.get('tokens'),
                                      continuation_after_cut=len(out) - cut, seconds=rec.get('seconds'),
                                      events_after_cut=dict(Counter(e['kind'] for e in after)),
                                      acts_after_cut=[dict(kind=e['kind'], at=e['at']) for e in after
                                                      if e['kind'] in ('answer rewind', 'answer close')]))
    Path(a.out_bank).write_text(json.dumps(cut_row, ensure_ascii=False) + '\n', encoding='utf-8')
    summary = dict(key=a.key, bank_row_sample=row['sample'], turn_start=turn, cut_at=cut, fire_at=fire,
                   turn_offset_cut=cut - turn, turn_offset_fire=fire - turn, cut_rewinds=rewinds,
                   marks_in_reply_before_cut=out[turn:cut].count(close), marks_in_reply=out[turn:].count(close),
                   events_before_cut=dict(Counter(e['kind'] for e in before)), cut_samples=list(a.samples),
                   prefix_step_backs=len(row.get('prefix_step_backs') or ()), prefix_acted=row.get('prefix_acted'),
                   **{k: v for k, v in cut_row['cut_source'].items() if k not in ('records', 'key')}, off_on_record=cut_row['off_on_record'])
    print(json.dumps(summary))
    return summary


def _arm(tree, arm, model, box):
    from tools.igc import tir4b as T  # noqa: F401
    args, flags, _ = F.arm_args(tree, arm, model, 'http://127.0.0.1:1', 'unused', 0, 1, 1)
    a = F.make_arm(args)
    a.code_box = box
    return a, flags


def _request(r, tally, T):
    """The request the driver would ask now, as drive_http asks it under the Q9 channel (the post-`</think>` ban carried by the
    channel, so the request is not one token): checked against vLLM's known limits and the ban's id count against BIAS_MAX."""
    ask = r.request()
    if not ask:
        return None
    most, _stops = ask
    tally['requests'] += 1
    why = T.vllm_refusal(len(r.prompt) + len(r.out), most, r.bias())
    if why:
        tally['refused'] += 1
        tally['refused: ' + why.split(':')[0][:60]] += 1
    armed, ban = r.channel_code_ban_step([], [])
    r._channel_ban_pending = None
    if armed and len(ban) > T.BIAS_MAX:
        tally['channel ban over BIAS_MAX'] += 1
    return most


def stored_folder(row, override=None):
    """The stored run folder the cut was taken from: --records when given (another machine: the bank row holds this PC's absolute
    path, cut_source.records), else the row's own path. The stored answer is checked by its out_sha either way."""
    return Path(override) if override else Path(row['cut_source']['records'])


def cmd_check(a):
    F.use_tree(a.tree)
    from tools.igc import tir4b as T
    from transformers import AutoTokenizer, GenerationConfig
    tok = AutoTokenizer.from_pretrained(a.model)
    ids = T.Ids(tok, T.eos_ids(a.model, tok, GenerationConfig))
    row = json.loads(Path(a.cut_bank).read_text(encoding='utf-8').splitlines()[0])
    records = stored_folder(row, a.records)
    line, rec = _stored(records, row['cut_source']['key'])
    out = list(line['out_ids'])
    if _sha(out) != row['cut_source']['out_sha']:
        raise SystemExit('the stored answer changed since the bank was cut')
    turn, cut, fire = row['turn_start'], row['cut_at'], row['fire_at']
    box = {row['id']: row['box']}
    F.latch_seeded()
    result = dict(key=row['cut_source']['key'], turn_start=turn, cut_at=cut, fire_at=fire, turn_offset_fire=fire - turn, arms={})
    for name in (ON, OFF):
        arm, flags = _arm(a.tree, name, a.model, box)
        n = int(row['cut_samples'][0])
        r = F.build_cut(row, F.CUT_SAMPLE_BASE + n, T.seed_of(1, row['id'], n), arm, ids, tok, F.fork_rollout_class())
        r._channel_post_think_ban = True   # as drive_http sets it under the Q9 channel (open_channel's post_think_ban)
        tally = Counter()
        got = dict(flags=' '.join(flags), anchor=r.answer_anchor(), answer_start=r.answer_start(), turn_start_kept=r._turn_start,
                   rewinds_at_cut=r.rewinds, reseed_at_cut=r.reseed)
        _request(r, tally, T)
        acts = F.fire_cut(r)
        got['fire'] = dict(acts=acts, len_after=len(r.out), finish=r.finish)
        if acts:
            got['fire']['act_position'] = fire   # the request ended there: the check that fired read out[:fire]
            got['fire']['act_turn_offset'] = fire - turn
        if name == ON:
            if acts:
                _request(r, tally, T)   # the first request the engine gets after the act
        else:
            # the off arm on the stored continuation, in its own request sizes, to the end: it must never act (the replay's none)
            pos, later = fire, []
            while pos < len(out) and not r.finish:
                most = _request(r, tally, T)
                if not most:
                    break
                new = out[pos:pos + most]
                if not new:
                    break
                before = len(r.events)
                r.take(new)
                pos += len(new)
                later += [dict(kind=e['kind'], at=e['at']) for e in r.events[before:] if e['kind'] in ('answer rewind', 'answer close')]
                if later:
                    break
            got['continuation'] = dict(read_to=pos, of=len(out), acts=later, finish=r.finish)
        got['vllm'] = dict(tally)
        got['counts'] = {k: v for k, v in r.dcount.items() if k in ('repeat check', 'shape cap', 'cover cap', 'turn anchor', 'code ban')}
        result['arms'][name] = got
    # turn_anchor_replay's own read of the stored answer (CHUNK cadence from the turn's start), off and on
    from scripts.pc import turn_anchor_replay as TAR
    rp = TAR.Replayer(a.model)
    folder = Path(records)
    fl = TAR.flags_of(folder)
    segs, resets, stop = rp.segments(line['prompt_ids'], out, line.get('spans') or [])
    tally = dict(off=Counter(), on=Counter())
    result['replay_tool'] = dict(
        off=rp.first_fire(line['prompt_ids'], out, line.get('spans') or [], fl, False, segs, resets, stop, tally=tally['off']),
        on=rp.first_fire(line['prompt_ids'], out, line.get('spans') or [], fl, True, segs, resets, stop, tally=tally['on']),
        vllm={k: dict(v) for k, v in tally.items()})
    on, off = result['arms'][ON], result['arms'][OFF]
    rt = result['replay_tool']
    result['pass'] = dict(
        on_anchor_is_turn_start=on['anchor'] == turn and on['anchor'] != on['answer_start'],
        off_anchor_is_last_mark=off['anchor'] == off['answer_start'],
        on_acts_at_fire=bool(on['fire']['acts']) and on['fire'].get('act_turn_offset') == fire - turn,
        on_act_window_before_last_mark=bool(on['fire']['acts']) and bool(on['fire']['acts'][0]['before_last_mark']),
        off_no_act_at_fire=not off['fire']['acts'],
        off_no_act_on_whole_continuation=not off['continuation']['acts'],
        replay_tool_on_at_fire=bool(rt['on']) and rt['on']['at'] == fire,
        replay_tool_off_none=rt['off'] is None,
        vllm_refused_zero=all(x['vllm'].get('refused', 0) == 0 for x in (on, off))
        and all(v.get('refused', 0) == 0 for v in rt['vllm'].values()))
    result['passed'] = all(result['pass'].values())
    if a.out:
        Path(a.out).write_text(json.dumps(dict(
            plan='modules master plan PY4f-tc, stage A: the fork test at the act, the acceptance on CPU',
            script='scripts/pc/py4f_cut.py check', build='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (the stored answer)',
            **result), indent=1, default=str) + '\n', encoding='utf-8')
    print(json.dumps(dict(passed=result['passed'], **result['pass'])))
    return result


_acts = F.turn_acts   # every answer-turn act with its window's start (py4d_fork.turn_acts, shared with read-pair)


def cmd_read(a):
    row = json.loads(Path(a.cut_bank).read_text(encoding='utf-8').splitlines()[0])
    recs = json.loads((Path(a.on) / 'records.json').read_text(encoding='utf-8'))
    off = row['off_on_record']
    pairs = []
    for x in recs:
        cut = x.get('cut') or {}
        fire_acts = cut.get('fire_acts') or []
        later = _acts(x)
        # the fire's acts are in the events too (fire_cut took the request through take): the engine's acts are the ones after them
        engine_acts = later[len(fire_acts):]
        pairs.append(dict(
            key=f"{x['id']}#{x['sample']}", seed_n=cut.get('seed_n'), seed=x.get('seed'),
            on=dict(finish=x.get('finish'), right_rule=x.get('right'), tokens=x.get('tokens'), runaway=x.get('runaway'),
                    continuation_tokens=x.get('continuation_tokens'), seconds=x.get('seconds'), fire_acts=fire_acts,
                    engine_acts=engine_acts, any_window_before_last_mark=any(e.get('before_last_mark') for e in later),
                    ban_steps=sum(e.get('kind') == 'code ban' for e in x.get('events') or ()),
                    chosen_banned=sum(bool(e.get('chosen_banned')) for e in x.get('events') or () if e.get('kind') == 'code ban')),
            off=dict(finish=off['finish'], right_rule=off['right'], tokens=off['tokens'],
                     continuation_after_cut=off['continuation_after_cut'], seconds=off['seconds'], acts_after_cut=off['acts_after_cut'])))
    off_counted = bool(off['right']) and off['finish'] not in F.WRONG_FINISHES
    for p in pairs:   # the read's verdict (A5 rule d as corrected): a `length` / `loop uncaught` finish is wrong, the rule aside
        p['on']['counted_right'] = bool(p['on']['right_rule']) and p['on']['finish'] not in F.WRONG_FINISHES
        p['off']['counted_right'] = off_counted
        p['outcome'] = ('gain' if p['on']['counted_right'] and not off_counted else
                        'loss' if off_counted and not p['on']['counted_right'] else 'same')
    s = dict(pairs=len(pairs), on_finish=dict(Counter(p['on']['finish'] for p in pairs)),
             counted=dict(rule='right by the rule AND finish not in ' + '/'.join(F.WRONG_FINISHES) + ' (A5 rule d as corrected)',
                          on_right=sum(p['on']['counted_right'] for p in pairs), off_right=off_counted,
                          gains=sorted(p['key'] for p in pairs if p['outcome'] == 'gain'),
                          losses=sorted(p['key'] for p in pairs if p['outcome'] == 'loss')),
             loop_uncaught=sorted(p['key'] for p in pairs if p['on']['finish'] == F.RUNAWAY_FINISH),
             on_right_rule=sum(bool(p['on']['right_rule']) for p in pairs),
             on_fire_acted=sum(bool(p['on']['fire_acts']) for p in pairs),
             on_window_before_last_mark=sum(p['on']['any_window_before_last_mark'] for p in pairs),
             off=dict(finish=off['finish'], right_rule=off['right'], counted_right=off_counted, tokens=off['tokens']),
             stop_conditions=dict(
                 more_than_two_rewinds=sum(max([e.get('rewind') or 0 for e in p['on']['fire_acts'] + p['on']['engine_acts']] or [0]) > 2
                                           for p in pairs),
                 chosen_banned=sum(p['on']['chosen_banned'] for p in pairs)),
             note='rule verdicts only (right_rule the stored rule verdict, a diagnostic; counted_right the read\'s); the API reader '
                  'is run on this PC apart (tools/igc/answer_check.py), never printed here, and a length / loop uncaught finish is wrong '
                  'on it too')
    res = dict(plan='modules master plan PY4f-tc stage A: py4fta from the cut against the stored py4fal answer', summary=s, pairs=pairs)
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1, default=str) + '\n', encoding='utf-8')
    print(json.dumps(s))
    return res


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = p.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('bank')
    b.add_argument('--model', required=True, help='the tokenizer folder')
    b.add_argument('--bank', required=True, help='the fork bank the stored answer was forked from (its row by fork_sample)')
    b.add_argument('--records', required=True, help='the stored run folder (ids.jsonl, records.json)')
    b.add_argument('--key', required=True, help='id#sample of the stored answer')
    b.add_argument('--fire', type=int, required=True, help='out index of the anchored fire (turn_anchor_replay on.at)')
    b.add_argument('--cut', type=int, default=None, help='out index of the cut (default: fire - CHUNK, the replay check before it)')
    b.add_argument('--samples', type=int, nargs='+', required=True, help='the seeds by sample index n (seed_of(1, id, n))')
    b.add_argument('--out-bank', required=True)
    c = sub.add_parser('check')
    c.add_argument('--tree', default=str(ROOT))
    c.add_argument('--model', required=True)
    c.add_argument('--cut-bank', required=True)
    c.add_argument('--out')
    c.add_argument('--records', help="the stored run folder (ids.jsonl, records.json, arm.json) where it is not at the bank row's "
                                     "cut_source.records (another machine); checked by the row's out_sha")
    r = sub.add_parser('read')
    r.add_argument('--cut-bank', required=True)
    r.add_argument('--on', required=True, help='the py4fta run folder')
    r.add_argument('--out')
    a = p.parse_args(argv)
    return dict(bank=cmd_bank, check=cmd_check, read=cmd_read)[a.cmd](a)


if __name__ == '__main__':
    main()
