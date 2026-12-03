"""TL3's livelocks replayed under the anti-loop acts (MIP-Tools; results/tools-b1/tl3-pass.json): did TL3's arm carry them, and
would they end the 6 answers in flight at the stop (KV pool full)? CPU only, no model.

THE READING, fixed before the replay was run (2026-12-03):
  arm       TL3 ran control (`--channel --stream-detect --unified-detect --loop-onset --sandbox-gate`, WORK/bed4/fp-tl3-tools/setup):
            none of the anti-loop acts. The base stuck check runs in every arm (tir4b `looping_now`), and it did not end them.
  (A) as wired: tir4b's own Rollout with the row's tools, once with no anti-loop flag (TL3's own arm, as a check of the replay:
            it must find no act), once with the anti-loop flags of the best stack (scripts/colab/smoke_l4.STACK: --guard-progress
            --loop-close --answer-close --early-cycle --shape-cap 1024 --cover-cap 32768 --answer-rewind 2); the
            stored answer as the model: each request takes the stored tokens up to its stops; whatever the Rollout puts (the tool's
            reply) is followed while it is the stored text. The first point where the Rollout's text leaves the stored text, or ends
            it, is its act: the token index (of the answer's text) and the event kinds. None: no act over the whole stored text.
  (B) first hold if read: at the close of every call (`</tool_call>`), each detector read over a stated window of the stored
            tokens: `looping` (the bench's check, external_score.repeating with --guard-progress) over the answer window (after the
            last `</think>`, as tir4b reads it in the answer) and over the whole text; `early_cycle` over the whole text;
            `shape_rounds` >= 1024 over the whole text. The first call index and token index where each holds; None: never.
  Text-only records (inflight-at-stop.jsonl) are tokenized with the 4B's tokenizer; token indices are of that tokenization.
results/ gets ids and counts only (no question, gold or answer text).

CORRECTION, 2026-12-03 (commit 3fb6734's investigation): a2c1513's message said the stack's --early-cycle 'ends all 6 livelocks at
tokens 1126-15428'. It does not show that. The 6 `loop close` acts fire (after 10-69 calls, at tokens 1,126-15,428 of the stored
text), but each lands in a thinking section that a tool reply opened (20-135 tokens into it, as relayed from the investigation
behind 3fb6734), where the close puts `</think>` where the model was about to write its own; it does not stop the next call. This
replay stops at the first act, so an end of the livelock was never shown; in the gate fixture (scripts/pc/gate_modules.py, set
tools-antiloop) calls went on after the first close (3fb6734 records 26 calls and 2 loop closes on the livelock row, both in a
thinking section after a tool turn; 17 calls after the first close is relayed, not recounted here). What the live model does after
the close is not measured. The loop checks that could end it (Rollout.looping_now: the repeat check, guard, caps, answer close)
are never read in a tool livelock (modules plan TL-gap).

AS OF: this replay and results/tools-b1/tl-livelock-loop-replay.json read the wiring before TL-gap's fix (tir4b as of 27b19c6), kept
as that record. Since the fix the loop checks are read at every call and a livelock is read over the calls, so (A)'s no-flag reading
now finds an act (`stuck`); the fix's own replay is scripts/pc/tool_livelock_fix_replay.py (results/tools-b1/tl-gap-replay.json).

    python scripts/pc/tool_livelock_loop_replay.py [--run WORK/bed4/fp-tl3-tools] [--rows WORK/.../rows-tl3-tools.jsonl] [--tok DIR]
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc import tir4b  # noqa: E402

CORRECTION = ("2026-12-03, correction (commit 3fb6734's investigation): a2c1513's message said the stack's --early-cycle 'ends all 6 livelocks at tokens 1126-15428'. It does not show that. The 6 `loop close` acts fire (after 10-69 calls, at tokens 1,126-15,428 of the stored text), but each lands in a thinking section that a tool reply opened (20-135 tokens into it, as relayed from the investigation behind 3fb6734), where the close puts `</think>` where the model was about to write its own; it does not stop the next call. This replay stops at the first act, so an end of the livelock was never shown; in the gate fixture (scripts/pc/gate_modules.py, set tools-antiloop) calls went on after the first close (3fb6734 records 26 calls and 2 loop closes on the livelock row, both in a thinking section after a tool turn; 17 calls after the first close is relayed, not recounted here). What the live model does after the close is not measured. The loop checks that could end it (Rollout.looping_now: the repeat check, guard, caps, answer close) are never read in a tool livelock (modules plan TL-gap).")

STACK_LOOP = dict(guard_progress=True, loop_close=True, answer_close=True, early_cycle=True, shape_cap=1024, cover_cap=32768,
                  answer_rewind=2)   # the anti-loop flags of smoke_l4.STACK, its values


def as_wired(row, ids, tok, IDS, flags=None):
    r = tir4b.Rollout(row, 0, [1, 2, 3], tir4b.Arm(**(STACK_LOOP if flags is None else flags)), IDS, tok, seed=1)
    out = as_wired_run(r, ids)
    out.update(early_cycles=r.early_cycles, shape_loops=r.shape_loops, cover_loops=r.cover_loops,
               calls_before=sum(1 for e in r.events if e['kind'] == 'tool call'))
    return out


def as_wired_run(r, ids):
    pos, seen = 0, 0
    while True:
        ask = r.request()
        if not ask:
            break
        most, stops = ask
        new = []
        while pos < len(ids) and len(new) < most:
            new.append(ids[pos])
            pos += 1
            if new[-1] in stops:
                break
        if not new:
            return dict(act=None, finish=r.finish, followed=pos, note='the stored text ran out with no act')
        r.take(new)
        kinds = [e['kind'] for e in r.events[seen:] if e['kind'] not in ('tool call', 'tool response')]
        seen = len(r.events)
        n = len(r.out)
        if r.out != ids[:n] or kinds:
            k = next((i for i in range(min(n, len(ids))) if r.out[i] != ids[i]), min(n, len(ids)))
            return dict(act=kinds or ['text left the stored text'], at_token=k, finish=r.finish, followed=pos)
        pos = n
        if r.finish:
            return dict(act=['ended: ' + str(r.finish)], at_token=n, finish=r.finish, followed=pos)
    return dict(act=None, finish=r.finish, followed=pos)


def first_holds(ids, IDS):
    close, think_close = IDS.tool_close, IDS.think_close
    found = dict(answer_window_looping=None, whole_looping=None, whole_early_cycle=None, whole_shape_1024=None)
    calls = 0
    for i, t in enumerate(ids):
        if t != close:
            continue
        calls += 1
        whole = ids[:i + 1]
        last = max((j for j in range(i, -1, -1) if ids[j] == think_close), default=-1)
        tests = dict(answer_window_looping=lambda: tir4b.looping(ids[last + 1:i + 1], True),
                     whole_looping=lambda: tir4b.looping(whole, True),
                     whole_early_cycle=lambda: tir4b.early_cycle(whole),
                     whole_shape_1024=lambda: tir4b.shape_rounds(whole, IDS.digits) >= 1024)
        for k, f in tests.items():
            if found[k] is None and f():
                found[k] = dict(call=calls - 1, token=i)
        if all(v is not None for v in found.values()):
            break
    return dict(calls_read=calls, **found)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', default='C:/Users/xenod/mip-work/bed4/fp-tl3-tools')
    ap.add_argument('--rows', default='C:/Users/xenod/mip-work/modules-cpu/tools-b1-s2/rows-tl3-tools.jsonl')
    ap.add_argument('--tok', default='C:/Users/xenod/mip-work/q4b-hf')
    ap.add_argument('--out', default=str(ROOT / 'results/tools-b1/tl-livelock-loop-replay.json'))
    a = ap.parse_args()
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(a.tok)
    arm = json.loads((Path(a.run) / 'control/arm.json').read_text(encoding='utf-8'))
    IDS = tir4b.Ids(tok, arm['ends'])
    rows = {r['id']: r for r in tir4b.run_rows(a.rows, False)}   # the run's own reader: the register read into the row
    out = []
    for line in (Path(a.run) / 'inflight-at-stop.jsonl').read_text(encoding='utf-8').splitlines():
        rec = json.loads(line)
        ids = tok.encode(rec['text'], add_special_tokens=False)
        x = dict(answer=f"{rec['id']}#{rec['sample']}", tokens=len(ids), calls=ids.count(IDS.tool_close))
        x['as_wired_tl3_arm'] = as_wired(rows[rec['id']], ids, tok, IDS, flags={})
        x['as_wired'] = as_wired(rows[rec['id']], ids, tok, IDS)
        x['first_hold_if_read'] = first_holds(ids, IDS)
        out.append(x)
        print(json.dumps(x), flush=True)
    res = dict(
        label='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti, frozen 2afd840, TL3 tools arm (control, record only); the 6 '
              'answers in flight at the stop, text only, tokenized with the 4B tokenizer',
        tl3_arm=arm.get('cmd') and 'control: --channel --stream-detect --unified-detect --loop-onset --sandbox-gate (no anti-loop act)',
        stack_loop_flags=STACK_LOOP, rule='scripts/pc/tool_livelock_loop_replay.py docstring', answers=out,
        cannot_show='what the model writes after an act (a live run); token indices after the first act are counterfactual',
        correction=CORRECTION)
    Path(a.out).write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
