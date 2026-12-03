"""L10's fix replayed over the TL-gap runs' stored records (MIP-Tools; modules plan TL-gap; docs/failures.md L10): with the 8-round
branch of the tool-livelock read taken only on rounds the model wrote alone (tools/igc/tir4b.py call_cycle's `puts`), where does
the act fire, against the rule as the runs had it? CPU only, no model, no text read.

THE READING, fixed before the replay was run (2026-12-03):
  input     every answer with a call in the six run dirs of the TL-gap runs (bed4/fp-tlgap-*, fp-tlrest-*, fp-tlmiss-*, arms control
            and antiloop; tools-b1/run-tlgap.sh, run-tlrest.sh, run-tlmiss.sh), read from records.json: the calls from
            tool_calls.log (tool, arguments, kind, reply: tir4b.call_key), each call's close from its `tool call` event's `at`; the call
            a livelock cut (never dispatched, so not in the log) put back from the cycle (its key is the key one period back) at the
            livelock event's `at` + `cut_tokens`.
  puts      a round holds a put of software's when an event of an injected kind other than the tool's reply (`loop close`,
            `answer close`: the kinds these runs hold that tir4b.Rollout.inject writes) lies after the previous call's close and at
            or before this call's close; the events after the livelock event (the act's own answer close) are not in a round.
  rules     `old` call_cycle with no puts (the rule the runs had); `new` call_cycle with the puts (the fix). Each is read at every
            call in order, as Rollout.tool_livelock reads it; the first call where it holds is where the act fires.
  per answer  stored livelock call (the record), old fire (must equal it: the reconstruction's check), new fire: `same` (same call),
            `later` (a later call of the stored text), `none in the stored text` (the stored text ends at the old cut, so what
            follows is a live run's question).
results/ gets ids and counts only. Build label of the stored answers: 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti,
frozen ef162ce. What it cannot show: what the model writes after a livelock the fix no longer cuts (a live run).

    python scripts/pc/tool_livelock_l10_replay.py [--bed C:/Users/xenod/mip-work/bed4] [--out results/tools-b1/tl-l10-replay.json]
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc import tir4b  # noqa: E402

RUNS = [(t, a) for t in ('tlgap', 'tlrest', 'tlmiss') for a in ('control', 'antiloop')]
PUT_KINDS = ('loop close', 'answer close')   # the injected kinds these runs hold, besides `tool response` (counted 2026-12-03)


def first_fire(keys, ats, puts):
    for i in range(1, len(keys) + 1):
        hit = tir4b.call_cycle(keys[:i], ats[:i], None if puts is None else puts[:i])
        if hit is not None:
            return i - 1, hit
    return None, None


def answer(rec):
    tc = rec.get('tool_calls') or {}
    log = tc.get('log') or []
    calls = [e for e in rec['events'] if e['kind'] == 'tool call']
    if not log:
        return None
    assert len(calls) == len(log), (rec['id'], len(calls), len(log))
    keys = [tir4b.call_key(dict(tool=e['tool'], arguments=e['arguments'], kind=e['kind'],
                                reply=e.get('result', e.get('error')))) for e in log]
    ats = [e['at'] for e in calls]
    ll = tc.get('livelock')
    if ll:
        ev = next(e for e in rec['events'] if e['kind'] == 'tool livelock')
        keys.append(keys[len(keys) - ev['period']])
        ats.append(ev['at'] + ev['cut_tokens'])
    end = next((i for i, e in enumerate(rec['events']) if e['kind'] == 'tool livelock'), len(rec['events']))
    put_at = [e['at'] for e in rec['events'][:end] if e['kind'] in PUT_KINDS]   # the act's own close comes after the read
    puts = [any((ats[k - 1] if k else -1) < a <= ats[k] for a in put_at) for k in range(len(ats))]
    old, old_hit = first_fire(keys, ats, None)
    new, new_hit = first_fire(keys, ats, puts)
    stored = ll['call'] if ll else None
    if new == old:
        move = 'same' if new is not None else 'no fire either'
    elif new is None:
        move = 'none in the stored text'
    else:
        move = 'later'
    return dict(answer=f"{rec['id']}#{rec['sample']}", right=bool(rec['right']), finish=rec['finish'], calls=len(log),
                stored_livelock_call=stored, old_fire=old, old_rounds=old_hit and old_hit[1], new_fire=new,
                new_rounds=new_hit and new_hit[1], move=move, check=(old == stored),
                rounds_with_a_put=sum(puts[1:]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bed', default='C:/Users/xenod/mip-work/bed4')
    ap.add_argument('--out', default=str(ROOT / 'results/tools-b1/tl-l10-replay.json'))
    a = ap.parse_args()
    per, summary = [], {}
    for t, arm in RUNS:
        recs = json.loads((Path(a.bed) / f'fp-{t}-{arm}' / arm / 'records.json').read_text(encoding='utf-8'))
        rows = [x for x in (answer(r) for r in recs) if x]
        for x in rows:
            x['run'] = f'fp-{t}-{arm}'
        per += rows
        s = summary.setdefault(f'fp-{t}-{arm}', {})
        s['answers_with_a_call'] = len(rows)
        s['reconstruction_check_failed'] = [x['answer'] for x in rows if not x['check']]
        for cls in ('right', 'wrong'):
            sel = [x for x in rows if x['right'] == (cls == 'right')]
            fired_old = [x for x in sel if x['old_fire'] is not None]
            fired_new = [x for x in sel if x['new_fire'] is not None]
            s[cls] = dict(answers=len(sel), questions=len({x['answer'].split('#')[0] for x in sel}),
                          act_old=len(fired_old), act_new=len(fired_new),
                          moved={x['answer']: x['move'] for x in fired_old if x['move'] != 'same'},
                          new_acts_where_old_had_none=[x['answer'] for x in fired_new if x['old_fire'] is None])
    res = dict(
        label='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, frozen ef162ce; TL-gap runs (tlgap, tlrest, tlmiss; control and '
              'antiloop), stored records; the livelock read replayed over the stored calls, no model',
        rule='scripts/pc/tool_livelock_l10_replay.py docstring',
        constants=dict(LIVELOCK_ROUNDS=tir4b.LIVELOCK_ROUNDS, LIVELOCK_ROUNDS_LONG=tir4b.LIVELOCK_ROUNDS_LONG,
                       LIVELOCK_SPAN=tir4b.LIVELOCK_SPAN, source='external_score.repeating (the bench exact-cycle counts)'),
        summary=summary,
        fires=[x for x in per if x['old_fire'] is not None or x['new_fire'] is not None],
        cannot_show='what the model writes after a livelock the fix no longer cuts at the stored call (a live run); puts are rebuilt '
                    'from event kinds, not by Rollout.round_put over the spans: the same here only because these runs hold no injected '
                    'kind but loop close and answer close (and tool response)')
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    for k, v in summary.items():
        print(k, json.dumps(v))
    for x in res['fires']:
        if x['move'] != 'same':
            print(x)


if __name__ == '__main__':
    main()
