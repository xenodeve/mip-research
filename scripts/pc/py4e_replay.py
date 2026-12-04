"""py4e_replay.py: the replay of PY4e --code-ban (modules master plan, row PY4e; ruling 15) on stored answers, before any live run.
CPU only; no model, no engine, nothing executed (the box records are read from the file PY4's replay gate wrote).

For every stored reply (the tokens after the answer's last `</think>`), the ban --code-ban would put on each step is computed by the
same class the driver asks (code_check.CodeBan over code_check.false_values, the vocabulary read from the model's own tokenizer),
and the step is a *hit* when the token the model wrote there is one the ban would have taken. Only the first hit of a reply matters
for what the replay can say: after it the model writes something else, which only a live run shows.

Sets:
  live   a --code-check run's answers (records.json + ids.jsonl): the ban's values proved false are the thinking's, the applied step
         backs' (`code output` events) and the returns' (`code answer returned`), as the driver reads them.
  fork   a fork run of scripts/pc/py4d_fork.py (arm py4a or py4d): the fork row carries no event before the cut, so the step backs of
         the stored thinking are read from the original records (the bank's chunk, id and sample), as the fork runner seeds them
         (`code_ban_seed`); with py4d, every reply a return cut (cut/records.json, the text only: encoded again, so its token
         boundaries are the tokenizer's, not the model's) is walked with the values proved false before that return.

Each reply is classed by its value (the set's own scorer, code_check's reader of the reply): equal to the box value; equal to a value
proved false (the ban's target); another value; unread. Counted, by answers and distinct questions:
  - hits by class (a hit on a reply equal to the box value is the stop finding; on a value proved false, the reach);
  - escapes: replies whose value is a value proved false and that no step would have banned, by reason (the scorer read it outside a
    slot, a spelling the ban does not know, the value written whole on the box value's way);
  - steps that carried a ban, and the largest ban (vLLM's cap is tir4b.BIAS_MAX).
The record (--out) holds ids and counts only: never a value, a gold or a line of text (the box value is the gold on this bed)."""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc import code_check as CC  # noqa: E402
from tools.igc.suite_score import UNREAD, cruxeval_equal  # noqa: E402


def reply_class(text, record, falses):
    """'box', 'false' (equal to a value proved false), 'other' (another value), 'unread' (no literal or no final answer)."""
    got = CC.code_value(text)
    if got is UNREAD:
        return 'unread'
    if cruxeval_equal(CC.box_value(record), got):
        return 'box'
    if any(cruxeval_equal(v, got) for _, v in falses):
        return 'false'
    return 'other'


def walk(cb, tok, reply_ids):
    """(first hit step or None, steps that carried a ban, the largest ban) of one reply's tokens under the ban."""
    hit, steps, most = None, 0, 0
    for k in range(len(reply_ids)):
        ids, _, _ = cb.ban(tok.decode(reply_ids[:k]))
        if ids:
            steps += 1
            most = max(most, len(ids))
            if hit is None and reply_ids[k] in ids:
                hit = k
        if hit is not None:
            break
    return hit, steps, most


def escape_reason(text, cb):
    """Why a reply whose value is a value proved false had no hit (for the count; nothing printed)."""
    from tools.igc.suite_score import reply
    body = reply(text)
    if CC.slot_text(body) is None:
        return 'no answer slot in the reply'
    src = CC.code_expression(text)
    if src is None:
        return 'the scorer read no source'
    sp = CC.norm_spelling(src)
    if cb.box_open(sp[:-1]) or cb.box_open(sp):
        return 'the value as written lies on the box value\'s way under the widened exemption (either quote, n.0, a trailing comma)'
    if sp in cb.false:
        if any(CC.spell_state(sp, b) != 'off' for b in cb.box):
            return 'written whole on the box value\'s way (its end is not banned)'
        return 'a known spelling, written outside the last slot (the scorer read it elsewhere)'
    return 'a spelling of the value the ban does not know'


class Tally:
    def __init__(self):
        self.c = Counter()
        self.q = defaultdict(set)
        self.most = 0

    def add(self, key, qid):
        self.c[key] += 1
        self.q[key].add(qid)

    def out(self):
        return dict(answers=dict(sorted(self.c.items())), questions={k: len(v) for k, v in sorted(self.q.items())},
                    largest_ban=self.most)


def one(t, tok, pieces, qid, text, reply_ids, record, question, events, right):
    falses = CC.false_values(text, events, record, question)
    t.add('replies', qid)
    if CC.box_value(record) is UNREAD:
        t.add('no usable box value', qid)
        return
    if not falses:
        t.add('not armed: no value proved false', qid)
        return
    cb = CC.CodeBan(record, falses, pieces)
    if cb.unordered:   # as the driver: a dict or a set has no one order to spell, the ban is not armed
        t.add('not armed: the box value holds a dict or a set', qid)
        if reply_class(text, record, falses) == 'false':
            t.add('not armed: a reply equal to a value proved false, left', qid)
        return
    t.add('armed', qid)
    cls = reply_class(text, record, falses)
    hit, steps, most = walk(cb, tok, reply_ids)
    t.most = max(t.most, most)
    t.c['steps carrying a ban'] += steps
    t.add(f'reply {cls}', qid)
    t.add(f'reply {cls}: {"hit" if hit is not None else "no hit"}', qid)
    if right is not None:
        t.add(f'rule {"right" if right else "wrong"}: {"hit" if hit is not None else "no hit"}', qid)
    if cls == 'false' and hit is None:
        t.add(f'escape: {escape_reason(text, cb)}', qid)


def load_rows(paths):
    rows = {}
    for p in paths or ():
        for line in Path(p).read_text(encoding='utf-8').splitlines():
            if line.strip():
                r = json.loads(line)
                rows[r['id']] = r
    return rows


def think_close_id(tok):
    return tok.convert_tokens_to_ids('</think>')


def reply_ids_of(out_ids, close):
    cut = max((j for j, t in enumerate(out_ids) if t == close), default=-1)
    return list(out_ids[cut + 1:]) if cut >= 0 else None


def live_set(d, box, rows, tok, pieces):
    t = Tally()
    d = Path(d)
    recs = {(x['id'], int(x.get('sample', 0))): x for x in json.loads((d / 'records.json').read_text(encoding='utf-8'))}
    close = think_close_id(tok)
    for line in (d / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        a = json.loads(line)
        rec = recs[(a['id'], int(a.get('sample', 0)))]
        ids = reply_ids_of(a['out_ids'], close)
        if ids is None or rec.get('finish') != 'stop':
            t.add('no final reply', a['id'])
            continue
        one(t, tok, pieces, a['id'], rec['text'], ids, box.get(a['id']), rows[a['id']]['question'], rec.get('events'),
            bool(rec.get('right')))
    return t.out()


def seeds_of(bank, work):
    """{orig_key: [step-back events]} from the original records of each bank row (its chunk, id, sample)."""
    out, cache = {}, {}
    for f in bank:
        p = Path(work) / f['chunk'] / 'py4a' / 'records.json'
        if p not in cache:
            cache[p] = {(x['id'], int(x.get('sample', 0))): x for x in json.loads(p.read_text(encoding='utf-8'))}
        rec = cache[p][(f['id'], int(f['sample']))]
        out[f"{f['id']}#{f['sample']}"] = [e for e in rec.get('events') or () if e.get('kind') == CC.KIND and e.get('applied')]
    return out


def fork_set(d, bank, seeds, tok, pieces):
    t, tc = Tally(), Tally()
    d = Path(d)
    byk = {f"{f['id']}#{f['sample']}": f for f in bank}
    close = think_close_id(tok)
    recs = json.loads((d / 'records.json').read_text(encoding='utf-8'))
    ids_lines = {(x['id'], int(x['sample'])): x for x in map(json.loads, (d / 'ids.jsonl').read_text(encoding='utf-8').splitlines())
                 if x}
    cut = defaultdict(list)
    if (d / 'cut' / 'records.json').exists():
        for c in json.loads((d / 'cut' / 'records.json').read_text(encoding='utf-8')):   # sample `<n>r<j>`: the j-th reply cut
            n, j = str(c['sample']).split('r')
            cut[(c['id'], int(n))].append((int(j), c))
        for k in cut:
            cut[k] = [c for _, c in sorted(cut[k], key=lambda x: x[0])]
    for rec in recs:
        f = byk[rec['orig_key']]
        seed = seeds[rec['orig_key']]
        a = ids_lines[(rec['id'], int(rec['sample']))]
        events = list(rec.get('events') or ())
        returns = [n for n, e in enumerate(events) if e.get('kind') == CC.RETURN_KIND]
        for k, c in enumerate(cut.get((rec['id'], int(rec['sample'])), ())):   # the replies the returns cut, in order
            if k >= len(returns):
                tc.add('cut reply with no return event', f['id'])
                continue
            ev, before = events[returns[k]], events[:returns[k]]
            think = tok.decode(a['out_ids'][:ev['at']])
            text = think + c['text']
            one(tc, tok, pieces, f['id'], text, tok.encode(CC_reply(c['text']), add_special_tokens=False), f['box'], f['question'],
                seed + before, None)
        ids = reply_ids_of(a['out_ids'], close)
        if ids is None or rec.get('finish') != 'stop':
            t.add('no final reply', f['id'])
            continue
        one(t, tok, pieces, f['id'], rec['text'], ids, f['box'], f['question'], seed + events, bool(rec.get('right')))
    return dict(final=t.out(), cut_replies=tc.out())


def CC_reply(text):   # noqa: N802 - the reply after `</think>` of a cut record's text
    return text.split('</think>', 1)[1] if '</think>' in text else text


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--tok', required=True, help="the model's tokenizer folder (MIP_TOK)")
    p.add_argument('--box', required=True, help='the box records by row id (modules-cpu/py4/box.json)')
    p.add_argument('--rows', nargs='*', default=[], help='row files of the live sets (the questions)')
    p.add_argument('--live', nargs=2, action='append', default=[], metavar=('NAME', 'DIR'), help='a --code-check run (records)')
    p.add_argument('--fork', nargs=2, action='append', default=[], metavar=('NAME', 'DIR'), help='a py4d_fork run arm directory')
    p.add_argument('--bank', help='the fork bank (jsonl) of the fork sets')
    p.add_argument('--work', help='the folder that holds the bank rows\' chunks (fp-py4a2-NN/py4a/records.json)')
    p.add_argument('--out', required=True)
    a = p.parse_args(argv)
    try:
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(a.tok)
    except ImportError:
        from tools.igc.stand_in_tokenizer import StandInTokenizer
        tok = StandInTokenizer(a.tok)
    from tools.igc.token_trie import vocab_pieces
    pieces = vocab_pieces(tok)
    box = json.loads(Path(a.box).read_text(encoding='utf-8'))
    rows = load_rows(a.rows)
    sets = {}
    for name, d in a.live:
        sets[name] = live_set(d, box, rows, tok, pieces)
        print(name, json.dumps(sets[name]), flush=True)
    if a.fork:
        bank = [json.loads(x) for x in Path(a.bank).read_text(encoding='utf-8').splitlines() if x.strip()]
        seeds = seeds_of(bank, a.work)
        for name, d in a.fork:
            sets[name] = fork_set(d, bank, seeds, tok, pieces)
            print(name, json.dumps(sets[name]), flush=True)
    Path(a.out).write_text(json.dumps(dict(
        plan='modules master plan PY4e (ruling 15): the replay of --code-ban on stored replies; only the first hit of a reply is '
             'replayed, what the model writes after a ban is a live question',
        script='scripts/pc/py4e_replay.py', build='the records: 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER; the replay: '
             'CPU, no engine', inputs=dict(live=a.live, fork=a.fork, bank=a.bank), sets=sets), indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
