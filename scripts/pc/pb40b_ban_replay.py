"""pb40b_ban_replay.py (PB-40b): the post-</think> ban (--code-ban-read, CodeBanRead.ban) replayed step by step on a fork arm's stored
answers, an oracle code_check loaded from a file (the frozen tree's: `git show 02fd0be:tools/igc/code_check.py > cc_frozen.py`)
against this tree's, at every kept token after a `</think>` (the answer start moving as the live run's: the last `</think>` before the
step; the ban rebuilt with the values proved false before it) and at every token of every cut reply. Counted: steps, steps whose
(ids, targets, reason) differ (must be 0), steps with a ban; the time of each side per step (median, p95, max, total; one thread, one
process); the record's own `code ban` events (kind CC.BAN_KIND, `at` the sample position, `ids` the count banned) against the
replay's ban at the same position (`RECORD DIFFERS` must be 0); a ban made before a later answer rewind or close cut its position is stale
(scripts/pc/ban_record.py) and counted apart, `record bans kept` the ones compared; the distinct slot texts; the slow steps (> 20 ms) by how many values proved false the slot is 'on'. Tokens a live run wrote
and then rewound are in no file: the live run's step count is printed beside the replayed one. Prints counts and timings only: never
a value, a slot's text or a reply. CPU only, no engine.
argv: FROZEN_CODE_CHECK ARM_DIR BANK_JSONL TOKENIZER_DIR [OUT_JSON]"""
import importlib.util, json, sys, time
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('cc_frozen', sys.argv[1])
OLD = importlib.util.module_from_spec(spec); spec.loader.exec_module(OLD)
from tools.igc import code_check as CC  # noqa: E402
from scripts.pc.ban_record import kept_bans  # noqa: E402
from transformers import AutoTokenizer  # noqa: E402
from tools.igc.token_trie import vocab_pieces  # noqa: E402

tok = AutoTokenizer.from_pretrained(sys.argv[4])
pieces = vocab_pieces(tok)
from tools.igc.token_trie import _index  # noqa: E402
_index(pieces)   # the trie built before the first step, as a live run's channel builds it before the first request
close = tok.convert_tokens_to_ids('</think>')
bank = {f"{r['id']}#{r['sample']}": r for r in map(json.loads, open(sys.argv[3], encoding='utf-8'))}
d = Path(sys.argv[2])
recs = json.loads((d / 'records.json').read_text(encoding='utf-8'))
ids = {(x['id'], str(x['sample'])): x for x in map(json.loads, (d / 'ids.jsonl').read_text(encoding='utf-8').splitlines())}
cuts = {}
if (d / 'cut' / 'records.json').exists():
    for c in json.loads((d / 'cut' / 'records.json').read_text(encoding='utf-8')):
        n, j = str(c['sample']).split('r')
        cuts.setdefault((c['id'], n), []).append((int(j), c))

stat = Counter()
t_old, t_new = [], []
per = []   # (len slot, live falses, old ms)
slots = Counter()


def step(ob, nb, reply, live=None):
    t0 = time.perf_counter(); a = ob.ban(reply); t1 = time.perf_counter(); b = nb.ban(reply); t2 = time.perf_counter()
    if live is not None:   # the record's own `code ban` at this sample position: its count of banned ids against the replay's
        stat['record bans replayed'] += 1
        if len(set(b[0])) != live:
            stat['RECORD DIFFERS'] += 1
    stat['steps'] += 1
    if (set(a[0]), list(a[1]), a[2]) != (set(b[0]), list(b[1]), b[2]):
        stat['DIFFERENT'] += 1
    else:
        stat['identical'] += 1
    if a[0]:
        stat['steps with a ban'] += 1
    t_old.append((t1 - t0) * 1e3); t_new.append((t2 - t1) * 1e3)
    sl = CC.slot_of(reply)
    if sl is not None:
        live = sum(CC.reach(sl[1], F, sl[0])[0] == 'on' for F in nb.false_v)
        per.append((len(sl[1]), live, t_old[-1]))
        slots[sl] += 1


def build(text, events, f, rec_box):
    falses = CC.false_values(text, events, rec_box, f['question'])
    if CC.box_value(rec_box) is CC.UNREAD or not falses:
        return None
    nb = CC.CodeBanRead(rec_box, falses, pieces)
    if nb.unordered:
        return None
    return OLD.CodeBanRead(rec_box, falses, pieces), nb


for rec in recs:
    f = bank[rec['orig_key']]
    seed = list(f.get('prefix_step_backs') or ())
    events = list(rec.get('events') or ())
    out = ids[(rec['id'], str(rec['sample']))]['out_ids']
    P = int(f['prefix_tokens'])
    # the bans the kept text holds (scripts/pc/ban_record.py): a ban made before an answer rewind or close at a position the cut later
    # removed was for text no file holds (LANTA job 6809919 compared those with the text written after the cut: RECORD DIFFERS 21, 82)
    live_at, gone = kept_bans(events, CC.BAN_KIND)
    stat['record bans'] += sum(e.get('kind') == CC.BAN_KIND and isinstance(e.get('ids'), int) for e in events)
    stat['record bans stale (cut later)'] += gone
    stat['record bans kept'] += len(live_at)
    key, pair = None, None
    last = max((j for j in range(P) if out[j] == close), default=None)
    for k in range(P, len(out) + 1):
        if k > P and out[k - 1] == close:
            last = k - 1
        a = last
        if a is None:
            continue
        if a != key:
            key = a
            think = tok.decode(out[:a + 1])
            pair = build(think, seed + [e for e in events if int(e.get('at', 0)) <= a], f, f['box'])
            stat['answer starts'] += 1
        if pair is None:
            continue
        step(pair[0], pair[1], tok.decode(out[a + 1:k]), live_at.get(k))
    rets = [n for n, e in enumerate(events) if e.get('kind') == CC.RETURN_KIND]
    for j, (_, c) in enumerate(sorted(cuts.get((rec['id'], str(rec['sample'])), ()), key=lambda x: x[0])):
        if j >= len(rets) or '</think>' not in c['text']:
            continue
        ev = events[rets[j]]
        think = tok.decode(out[:ev['at']]) + c['text'].split('</think>', 1)[0] + '</think>'
        body = tok.encode(c['text'].split('</think>', 1)[1], add_special_tokens=False)
        pair = build(think, seed + events[:rets[j]], f, f['box'])
        stat['cut replies'] += 1
        if pair is None:
            continue
        for k in range(len(body) + 1):
            step(pair[0], pair[1], tok.decode(body[:k]))
    print(rec['id'], rec['sample'], 'live steps', len(rec.get('ban_step_ms') or []), 'replayed so far', stat['steps'], flush=True)


def summ(t):
    if not t:
        return None
    s = sorted(t)
    return dict(steps=len(s), median=round(s[len(s) // 2], 3), p95=round(s[int(len(s) * .95)], 2), max=round(s[-1], 1),
                total_s=round(sum(s) / 1e3, 1))


slow = [p for p in per if p[2] > 20]
res = dict(arm=str(d), stat=dict(stat), old=summ(t_old), new=summ(t_new), distinct_slot_texts=len(slots),
           slot_steps=sum(slots.values()), repeated_slot_steps=sum(v - 1 for v in slots.values()),
           slow_steps=len(slow), slow_by_live_falses=dict(Counter(p[1] for p in slow)),
           slow_slot_len=dict(min=min((p[0] for p in slow), default=None), median=sorted(p[0] for p in slow)[len(slow) // 2] if slow else None,
                              max=max((p[0] for p in slow), default=None)),
           fast_by_live_falses=dict(Counter(p[1] for p in per if p[2] <= 20)))
print(json.dumps(res), flush=True)
if len(sys.argv) > 5:
    Path(sys.argv[5]).write_text(json.dumps(res, indent=1), encoding='utf-8')
