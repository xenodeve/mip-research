"""--tool-repeat-ban replayed over TL3's stored answers (MIP-Tools; results/tools-b1/tl3-pass.json): where the ban would start and
whether it would bind. CPU only, no model.

THE READING, fixed before the replay was run (2026-12-03), with the mechanism's own code (tools/igc/tir4b.repeat_ban_index):
  log       each answer's calls in order, each with its tool, arguments and reply: for a finished answer its record's
            tool_calls.log (`result` or `error`); for the 6 answers in flight at the stop (inflight-at-stop.jsonl: text only) the calls
            parsed from the text with the chat template's grammar (tool_dispatch.parse_calls), each paired with the tool_response
            that follows it (the reply as text; `kind` the same for all, so a reply is compared by its text).
  fires     the ban starts at the first call that repeats an earlier call exactly (tool and arguments) with the same reply.
  binds     the stored answer opened at least one call after that one: under the ban that call's opening token is banned, so
            the stored text would change from there (what the model writes instead only a live run shows). A ban that fires and
            does not bind leaves the stored text as it is.
  classes   the livelocked answers (TL3's 6, not finished, KV pool full), finished answers the rule scores right, finished wrong.
Every count is answers with distinct questions beside it.

THE READING of the one-step form (`--tool-repeat-ban step`, the bare flag since 2026-12-03), fixed before it was run, with the same
trigger (tools/igc/tir4b.repeat_arm_indices: every call that repeats an earlier call exactly with the same reply arms one step):
  step_fires   the answer has at least one arming call.
  step_binds   the stored answer opens a call after its first arming call: that call's opening token is the banned step (one
               token; the model writes something else there, which only a live run shows). The stored call that would have
               opened there is `identical` (it repeats an earlier call of the answer: tool and arguments) or `new`.
  stored_binds every arming call followed by a call in the stored text: the steps the ban would take if the model went on as
               stored after each one. COUNTERFACTUAL past the first bind (the text after a banned step is not the stored text),
               so a count, never a finding; the split identical / new as above.

    python scripts/pc/tool_repeat_ban_replay.py [--run WORK/bed4/fp-tl3-tools] [--tok WORK/q4b-hf]
           [--out results/tools-b1/tl-repeat-ban-replay.json]

results/ gets ids and counts only. Build label of the stored answers: 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, frozen
2afd840, TL3 tools arm (control, record only).
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc import tir4b, tool_dispatch as td  # noqa: E402

RESPONSE = re.compile(r'\A\s*(?:<\|im_end\|>\s*<\|im_start\|>user\s*)?<tool_response>\n(.*?)\n</tool_response>', re.S)


def log_from_text(text, g):
    """[{tool, arguments, kind, result}] of every call in `text`, each with the tool_response right after it (None when none)."""
    out, pos = [], 0
    while True:
        i = text.find(g.open_mark, pos)
        if i < 0:
            return out
        j = text.find(g.close_mark, i)
        if j < 0:
            out.append(dict(tool=None, arguments=None, kind='unclosed', result=None))
            return out
        end = j + len(g.close_mark)
        try:
            name, args = td.parse_call(text[i:end], g)[:2]
        except td.CallError:
            name, args = None, None
        m = RESPONSE.match(text[end:])
        out.append(dict(tool=name, arguments=args, kind='reply', result=m.group(1) if m else None))
        pos = end


def step_read(log):
    arms = tir4b.repeat_arm_indices(log)
    keys = [tir4b._call_key(e) for e in log]

    def kind(j):
        return 'identical' if keys[j] is not None and keys[j] in keys[:j] else 'new'
    first = arms[0] if arms else None
    bind = first is not None and first + 1 < len(log)
    stored = [kind(i + 1) for i in arms if i + 1 < len(log)]
    return dict(step_fires=bool(arms), step_arms=len(arms), step_binds=bind, step_first_bind=kind(first + 1) if bind else None,
                stored_binds=len(stored), stored_binds_new=stored.count('new'))


def read(log):
    s = step_read(log)
    i = tir4b.repeat_ban_index(log)
    if i is None:
        return dict(calls=len(log), fires=False, at_call=None, calls_after=0, new_after=0, **s)
    # a call after the ban whose (tool, arguments) the answer had not called before it: the ban also closes these, which the
    # argument for N (an identical call brings nothing new) does not cover
    seen, new = {tir4b._call_key(e) for e in log[:i + 1]}, 0
    for e in log[i + 1:]:
        k = tir4b._call_key(e)
        new += k not in seen
        seen.add(k)
    return dict(calls=len(log), fires=True, at_call=i, calls_after=len(log) - i - 1, new_after=new, **s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', default='C:/Users/xenod/mip-work/bed4/fp-tl3-tools')
    ap.add_argument('--tok', default='C:/Users/xenod/mip-work/q4b-hf')
    ap.add_argument('--out', default=str(ROOT / 'results/tools-b1/tl-repeat-ban-replay.json'))
    a = ap.parse_args()
    from transformers import AutoTokenizer
    g = td.grammar_for(AutoTokenizer.from_pretrained(a.tok))
    run = Path(a.run)
    rows = []
    for rec in json.loads((run / 'control/records.json').read_text(encoding='utf-8')):
        if not rec.get('tool_calls'):
            continue
        x = read(rec['tool_calls']['log'])
        # the text reading against the record's own log on a finished answer: the same trigger (a check of log_from_text)
        x['text_agrees'] = read(log_from_text(rec['text'], g))['at_call'] == x['at_call']
        rows.append(dict(id=rec['id'], sample=rec['sample'], cls='right' if rec['right'] else 'wrong', **x))
    for line in (run / 'inflight-at-stop.jsonl').read_text(encoding='utf-8').splitlines():
        rec = json.loads(line)
        rows.append(dict(id=rec['id'], sample=rec['sample'], cls='livelocked', **read(log_from_text(rec['text'], g))))

    def qs(sel):
        return dict(answers=len(sel), questions=len({x['id'] for x in sel}))
    by = {}
    for cls in ('livelocked', 'right', 'wrong'):
        sel = [x for x in rows if x['cls'] == cls]
        by[cls] = dict(all=qs(sel), fires=qs([x for x in sel if x['fires']]), binds=qs([x for x in sel if x['fires'] and x['calls_after']]),
                       calls_after_ban=sum(x['calls_after'] for x in sel),
                       new_calls_after_ban=sum(x['new_after'] for x in sel),
                       binds_with_a_new_call=qs([x for x in sel if x['new_after']]),
                       ids_new=sorted({f"{x['id']}#{x['sample']}" for x in sel if x['new_after']}),
                       ids_fires=sorted({f"{x['id']}#{x['sample']}" for x in sel if x['fires']}),
                       ids_binds=sorted({f"{x['id']}#{x['sample']}" for x in sel if x['fires'] and x['calls_after']}),
                       step=dict(fires=qs([x for x in sel if x['step_fires']]), binds=qs([x for x in sel if x['step_binds']]),
                                 first_bind_identical=qs([x for x in sel if x['step_first_bind'] == 'identical']),
                                 first_bind_new=qs([x for x in sel if x['step_first_bind'] == 'new']),
                                 arms=sum(x['step_arms'] for x in sel),
                                 stored_binds_counterfactual=sum(x['stored_binds'] for x in sel),
                                 stored_binds_new_counterfactual=sum(x['stored_binds_new'] for x in sel),
                                 ids_binds=sorted({f"{x['id']}#{x['sample']}" for x in sel if x['step_binds']}),
                                 ids_first_bind_new=sorted({f"{x['id']}#{x['sample']}" for x in sel
                                                            if x['step_first_bind'] == 'new'})))
    res = dict(
        label='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, frozen 2afd840, TL3 tools arm (control, record only), '
              '234 finished + 6 in flight at the stop',
        rule='scripts/pc/tool_repeat_ban_replay.py docstring; the trigger tools/igc/tir4b.repeat_ban_index (N = 2: tir4b.REPEAT_BAN_BIAS '
             "comment)", answers=len(rows), by_class=by,
        livelocked_at_call=sorted((f"{x['id']}#{x['sample']}", x['at_call'], x['calls']) for x in rows if x['cls'] == 'livelocked'),
        text_reading_agrees_with_log=dict(Counter(str(x.get('text_agrees')) for x in rows if x['cls'] != 'livelocked')),
        gold_exposure='none: the rule score (`right`) is read as a boolean; no gold, answer or call text written or printed',
        cannot_show='what the model writes once the opening token is banned (a live paired run); a ban that binds on a right answer '
                    'is a possible harm, not a measured one')
    Path(a.out).write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: res[k] for k in ('answers', 'livelocked_at_call', 'text_reading_agrees_with_log')}, indent=1))
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if not kk.startswith('ids') and kk != 'step'}
                      for k, v in by.items()}, indent=1))
    print(json.dumps({k: {kk: vv for kk, vv in v['step'].items() if not kk.startswith('ids')} for k, v in by.items()}, indent=1))


if __name__ == '__main__':
    main()
