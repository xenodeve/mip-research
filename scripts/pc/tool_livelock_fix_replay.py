"""TL-gap's fix replayed over TL3's stored answers (MIP-Tools; modules plan TL-gap; results/tools-b1/tl3-pass.json): with the loop
checks read at each call and a tool livelock read over the calls (tools/igc/tir4b.py Rollout.tool_livelock, call_cycle), does the act
end TL3's 6 livelocks, and does the new wiring touch a finished answer? CPU only, no model.

THE READING, fixed before the replay was run (2026-12-03):
  model     each stored answer with the tool replies taken out of its text (the Rollout puts them again, from the row's register),
            tokenized with the 4B's tokenizer: the model's own tokens in order. The replay is the fake server's
            (scripts/pc/fake_llama_server.py): a cursor over those tokens; each request takes them up to its stops; a cut moves the
            cursor back by the model tokens the Rollout dropped; software's text never moves it. So the text after an act is the
            stored text, not what the model would write there.
  arms      control (TL3's own arm: no anti-loop flag) and the anti-loop flags of the best stack (scripts/colab/smoke_l4.STACK,
            as tool_livelock_loop_replay.STACK_LOOP).
  wirings   `new` the tree as it is (the fix); `old` tools/igc/tir4b.py as of the commit before the fix (--old, git show), the same
            replay: a finished answer's acts under the old wiring are its reference.
  livelock  (the 6 answers in flight at the stop) under `new`: the first `tool livelock` event (call index, period, rounds), the
            act after it (answer close, or the finish `stuck`), the finish, and the calls dispatched after the livelock event
            (the bound: 0); any loop act before it.
  finished  (every finished answer with a call; split right / wrong by TL3's rule): touched = the acts and finish under `new`
            differ from `old` (an act kind added or a finish changed). Per touched answer: ids and the acts. The subset where a call
            repeats an earlier one exactly (tool_repeat_ban_replay's 22 q) named apart.
results/ gets ids and counts only (no question, gold or answer text). Build label of the stored answers: 4B NVFP4 W4A8 ·
llama.cpp+MIP · PC layer, RTX 5060 Ti, frozen 2afd840, TL3 tools arm (control, record only). What it cannot show: what the model
writes after an act (a live run).

    python scripts/pc/tool_livelock_fix_replay.py [--run WORK/bed4/fp-tl3-tools] [--rows ...] [--tok DIR] [--old COMMIT]
"""
import argparse
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc import tir4b  # noqa: E402

STACK_LOOP = dict(guard_progress=True, loop_close=True, answer_close=True, early_cycle=True, shape_cap=1024, cover_cap=32768,
                  answer_rewind=2)   # smoke_l4.STACK's anti-loop flags, as tool_livelock_loop_replay.STACK_LOOP
ARMS = dict(control={}, stack=STACK_LOOP)
REPLY = re.compile(r'<\|im_end\|>\n<\|im_start\|>user\n<tool_response>\n.*?\n</tool_response><\|im_end\|>\n<\|im_start\|>assistant\n'
                   r'<think>\n|\n<tool_response>\n.*?\n</tool_response>\n', re.S)   # TOOL_TURN, and the inline reply (tool_reply)
QUIET = ('tool call', 'tool response')
MAX_TOKENS = 400_000   # a replay bound past every stored answer (the longest in flight: under 200k tokens), never reached by a finish


def old_module(commit):
    src = subprocess.run(['git', '-C', str(ROOT), 'show', f'{commit}:tools/igc/tir4b.py'], capture_output=True, text=True,
                         encoding='utf-8', check=True).stdout
    d = Path(tempfile.mkdtemp())
    (d / 'tir4b_old.py').write_text(src, encoding='utf-8')
    spec = importlib.util.spec_from_file_location('tir4b_old', d / 'tir4b_old.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def replay(mod, row, model_ids, tok, IDS, flags, end_id):
    r = mod.Rollout(row, 0, [1, 2, 3], mod.Arm(**flags), IDS, tok, seed=1)
    pos, fed = 0, 0
    while fed < MAX_TOKENS:
        ask = r.request()
        if not ask:
            break
        most, stops = ask
        new = []
        while pos < len(model_ids) and len(new) < most:
            new.append(model_ids[pos])
            pos += 1
            if new[-1] in stops:
                break
        if not new:
            new = [end_id]   # the stored text ran out: the model ends its turn (tools/test_igc_tir4b.play)
        before = r.model_tokens()
        r.take(new)
        fed += len(new)
        dropped = before + len(new) - r.model_tokens()
        pos = max(0, pos - max(0, dropped))   # a cut moves the cursor back (the fake server's rule)
    ev = [e for e in r.events if e['kind'] not in QUIET]
    k = next((i for i, e in enumerate(r.events) if e['kind'] == 'tool livelock'), None)
    out = dict(finish=r.finish, acts=[e['kind'] for e in ev], calls=sum(1 for e in r.events if e['kind'] == 'tool call'),
               early_cycles=r.early_cycles, shape_loops=r.shape_loops, cover_loops=r.cover_loops, ran_out=fed >= MAX_TOKENS)
    if k is not None:
        e = r.events[k]
        out.update(livelock=dict(call=e['call'], period=e['period'], rounds=e['rounds'], at_token=e['at']),
                   calls_after_livelock=sum(1 for x in r.events[k:] if x['kind'] == 'tool call'),
                   acts_before_livelock=[x['kind'] for x in r.events[:k] if x['kind'] not in QUIET],
                   tokens_after_livelock=len(r.out) - e['at'])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', default='C:/Users/xenod/mip-work/bed4/fp-tl3-tools')
    ap.add_argument('--rows', default='C:/Users/xenod/mip-work/modules-cpu/tools-b1-s2/rows-tl3-tools.jsonl')
    ap.add_argument('--tok', default='C:/Users/xenod/mip-work/q4b-hf')
    ap.add_argument('--old', required=True, help='the commit before the fix (its tir4b is the reference wiring)')
    ap.add_argument('--out', default=str(ROOT / 'results/tools-b1/tl-gap-replay.json'))
    a = ap.parse_args()
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(a.tok)
    run = Path(a.run)
    arm = json.loads((run / 'control/arm.json').read_text(encoding='utf-8'))
    IDS = tir4b.Ids(tok, arm['ends'])
    end_id = sorted(arm['ends'])[0]
    rows = {r['id']: r for r in tir4b.run_rows(a.rows, False)}
    old = old_module(a.old)
    OIDS = old.Ids(tok, arm['ends'])
    repeat_ids = set()
    rb = json.loads((ROOT / 'results/tools-b1/tl-repeat-ban-replay.json').read_text(encoding='utf-8'))
    for cls in ('right', 'wrong'):
        repeat_ids |= set((rb.get('by_class') or rb.get('classes') or {}).get(cls, {}).get('ids_fires', ()))

    def model_ids(text):
        return tok.encode(REPLY.sub('', text), add_special_tokens=False)

    live, fin = [], []
    for line in (run / 'inflight-at-stop.jsonl').read_text(encoding='utf-8').splitlines():
        rec = json.loads(line)
        ids = model_ids(rec['text'])
        x = dict(answer=f"{rec['id']}#{rec['sample']}", model_tokens=len(ids))
        for name, flags in ARMS.items():
            x[name] = replay(tir4b, rows[rec['id']], ids, tok, IDS, flags, end_id)
        live.append(x)
        print(json.dumps(x), flush=True)
    for rec in json.loads((run / 'control/records.json').read_text(encoding='utf-8')):
        if not (rec.get('tool_calls') or {}).get('calls'):
            continue
        ids = model_ids(rec['text'])
        name_id = f"{rec['id']}#{rec['sample']}"
        x = dict(answer=name_id, cls='right' if rec['right'] else 'wrong', stored_finish=rec['finish'],
                 calls=rec['tool_calls']['calls'], repeats=name_id in repeat_ids)
        for name, flags in ARMS.items():
            n = replay(tir4b, rows[rec['id']], ids, tok, IDS, flags, end_id)
            o = replay(old, rows[rec['id']], ids, tok, OIDS, flags, end_id)
            x[name] = dict(new=n, old=o, touched=(n['acts'] != o['acts'] or n['finish'] != o['finish']))
        fin.append(x)
        if x['control']['touched'] or x['stack']['touched']:
            print(json.dumps(x), flush=True)

    def qs(sel):
        return dict(answers=len(sel), questions=len({s['answer'].split('#')[0] for s in sel}))
    summary = dict(livelocks={})
    for name in ARMS:
        ended = [x for x in live if x[name].get('livelock') and x[name]['finish'] in ('stop', 'stuck')
                 and x[name]['calls_after_livelock'] == 0]
        summary['livelocks'][name] = dict(
            all=qs(live), ended_by_the_livelock_act=qs(ended),
            finish={f: sum(1 for x in live if x[name]['finish'] == f) for f in sorted({str(x[name]['finish']) for x in live})},
            livelock_call_index=[x[name].get('livelock', {}).get('call') for x in live],
            calls_after_livelock=[x[name].get('calls_after_livelock') for x in live],
            acts_before_livelock={x['answer']: x[name].get('acts_before_livelock') for x in live})
        for cls in ('right', 'wrong'):
            sel = [x for x in fin if x['cls'] == cls]
            t = [x for x in sel if x[name]['touched']]
            summary.setdefault(cls, {})[name] = dict(
                all=qs(sel), with_a_repeated_call=qs([x for x in sel if x['repeats']]), touched=qs(t),
                touched_with_a_repeated_call=qs([x for x in t if x['repeats']]),
                livelock_acts=qs([x for x in sel if x[name]['new'].get('livelock')]),
                touched_ids={x['answer']: dict(new=(x[name]['new']['finish'], x[name]['new']['acts']),
                                               old=(x[name]['old']['finish'], x[name]['old']['acts'])) for x in t})
    res = dict(
        label='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, frozen 2afd840, TL3 tools arm (control, record only): 6 answers '
              'in flight at the stop + the finished answers with a call; replayed text only, the tool replies put again by the Rollout',
        rule='scripts/pc/tool_livelock_fix_replay.py docstring', old_commit=a.old, arms=ARMS,
        constants=dict(LIVELOCK_ROUNDS=tir4b.LIVELOCK_ROUNDS, LIVELOCK_ROUNDS_LONG=tir4b.LIVELOCK_ROUNDS_LONG,
                       LIVELOCK_SPAN=tir4b.LIVELOCK_SPAN, source='external_score.repeating (the bench exact-cycle counts)'),
        summary=summary, livelocks=live,
        finished_touched=[x for x in fin if x['control']['touched'] or x['stack']['touched']],
        cannot_show='what the model writes after an act (a live run): the text after an act is the stored text')
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
