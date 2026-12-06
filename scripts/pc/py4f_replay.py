"""py4f_replay.py: the replay of PY4f --code-ban-read (modules master plan PY4f; ruling 15) on the stored fork answers of PY4e, before
any live run. CPU only; no model, no engine, nothing executed (the box records are the bank's).

For every stored reply (the tokens after the answer's last `</think>`, the answer close's cue included, as the driver walked them),
each step is asked of both bans over the same values proved false (code_check.false_values on the thinking, the bank row's
`prefix_step_backs` as the fork runner seeds them, and the record's events): PY4e's CodeBan (the list of spellings) and PY4f's
CodeBanRead (the scorer's own reading, code_check.reach). Counted, by answers and distinct questions:
  - gate 1: in the answers named by --stop (PY4e's stop list), the step of the final reply's last slot at which PY4f's ban takes the
    token the model wrote (a hit), where it stands in the slot, and what PY4e's ban did there;
  - gate 2: every token PY4f's ban takes, at every step of every reply, read against forms of the box value written by an oracle that
    is not code_check (tools.test_code_ban_read.literal_forms, each form kept only when ast.literal_eval reads it equal): a banned
    token on such a form is a box-value ban (must be 0); every `banned` spelling of a recorded `code ban` event read again by
    ast.literal_eval against the box value (must be 0 equal); and every final reply whose slot the reading calls 'off' the box value
    while the set's scorer reads the box value (must be 0);
  - gate 4: final replies whose value (the set's scorer) equals a value proved false in a form PY4e's list did not hold;
  - hits by reply class, escapes by reason, the steps where the old ban banned and the new does not (by the new ban's reason), the
    largest ban and the steps over tir4b.BIAS_MAX.
The record (--out) holds ids and counts only: never a value, a gold, a box value or a line of text."""
import argparse
import json
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc import code_check as CC  # noqa: E402
from tools.igc.suite_score import UNREAD, cruxeval_equal  # noqa: E402

TERMS = {'box': ('}',), 'line': ('\n', '.', '[', ' '), 'span': ('[', '\n'), 'fence': ('\n', '`')}


class Tally:
    def __init__(self):
        self.c, self.q = Counter(), defaultdict(set)

    def add(self, key, qid, n=1):
        self.c[key] += n
        self.q[key].add(qid)

    def out(self):
        return dict(answers=dict(sorted(self.c.items())), questions={k: len(v) for k, v in sorted(self.q.items())})


def oracle_forms(box):
    from tools.test_code_ban_read import literal_forms
    if box is UNREAD or CC.unordered(box):
        return []
    return sorted(literal_forms(box, random.Random(0), k=6))


def on_box_form(after, kind, forms):
    """True when the slot text `after` lies on a form of the box value the oracle wrote (or is that form, ended)."""
    a = after.lstrip(' \t\n\r' if kind in ('span', 'fence') else ' \t')
    while a.startswith('`'):
        a = a[1:].lstrip(' \t')
    for f in forms:
        if f.startswith(a):
            return True
        for term in TERMS.get(kind, ('\n',)):
            if (f + term).startswith(a) or a.startswith(f + term):
                return True
    return False


def reply_ids_of(out_ids, close):
    cut = max((j for j, t in enumerate(out_ids) if t == close), default=-1)
    return list(out_ids[cut + 1:]) if cut >= 0 else None


def reply_class(text, box, falses):
    got = CC.code_value(text)
    if got is UNREAD:
        return 'unread'
    if cruxeval_equal(box, got):
        return 'box'
    if any(cruxeval_equal(v, got) for _, v in falses):
        return 'false'
    return 'other'


def last_slot_start(reply):
    """The character offset where the reply's last slot opens (after its opener), or None."""
    last = None
    for m in CC._OPENER.finditer(reply):
        last = m
    return None if last is None else last.end()


class Replay:
    def __init__(self, tok, pieces, stop, only=()):
        self.tok, self.pieces, self.stop, self.only = tok, pieces, set(stop or ()), set(only or ())
        self.t = Tally()
        self.box_bans, self.recorded_bad, self.slot_disagree = [], [], []
        self.most, self.over_cap = 0, 0
        self.hit_keys = defaultdict(list)   # reply class -> the answer keys with a step the new ban took
        self.ms = []                        # the new ban's time per step where a slot is open (ms)
        self.gate1 = {}
        self.reach4 = Tally()
        from tools.igc.tir4b import BIAS_MAX
        self.cap = BIAS_MAX

    def one(self, key, qid, text, reply_ids, rec, question, events, record):
        t = self.t
        box = CC.box_value(rec)
        falses = CC.false_values(text, events, rec, question)
        t.add('replies', qid)
        for e in record.get('events') or ():   # gate 2, recorded: the spellings a `code ban` event banned, read again
            if e.get('kind') == CC.BAN_KIND:
                for b in e.get('banned') or ():
                    v = CC._value(str(b))
                    if v is UNREAD or (box is not UNREAD and cruxeval_equal(box, v)):
                        self.recorded_bad.append(key)
                t.add('recorded ban steps', qid)
        if box is UNREAD:
            t.add('no usable box value', qid)
            return
        if not falses:
            t.add('not armed: no value proved false', qid)
            return
        old = CC.CodeBan(rec, falses, self.pieces)
        new = CC.CodeBanRead(rec, falses, self.pieces)
        if new.unordered:
            t.add('not armed: the box value holds a dict or a set', qid)
            return
        t.add('armed', qid)
        forms = oracle_forms(box)
        cls = reply_class(text, box, falses) if '</think>' in text else 'no final reply'
        reply = self.tok.decode(reply_ids)
        # gate 2: a final reply whose last slot the reading calls off the box value while the scorer reads the box value
        slot = CC.slot_of(reply)
        if slot is not None and cls == 'box' and CC.reach(slot[1], box, slot[0])[0] == 'off':
            self.slot_disagree.append(key)
        # gate 4: the scorer's value equal to a value proved false, in a form PY4e's list did not hold
        if cls == 'false':
            src = CC.code_expression(text)
            if src is not None and CC.norm_spelling(src) not in old.false:
                self.reach4.add('a form PY4e\'s list did not hold', qid)
                got = CC._value(src)
                if isinstance(got, tuple) and not src.strip().strip('`').strip().startswith('('):
                    self.reach4.add('of which a tuple without its parentheses', qid)
            elif src is not None:
                self.reach4.add('a form PY4e\'s list held', qid)
        start = last_slot_start(reply)
        hit_new = hit_old = None
        steps_new = steps_old = 0
        g1 = dict(slot_open_at_char=start, hits_in_last_slot=[], old_ids_in_last_slot=0) if key in self.stop else None
        whole_seen = False
        for k in range(len(reply_ids)):
            prefix = self.tok.decode(reply_ids[:k])
            t0 = time.perf_counter()
            ids_n, _tg, why_n = new.ban(prefix)
            if CC.slot_of(prefix) is not None:
                self.ms.append((time.perf_counter() - t0) * 1000)
            ids_o, _to, _wo = old.ban(prefix)
            if why_n and why_n.startswith('a value proved false is written whole'):
                whole_seen = True
            if ids_n:
                steps_new += 1
                self.most = max(self.most, len(ids_n))
                self.over_cap += len(ids_n) > self.cap
                sl = CC.slot_of(prefix)
                for tid in ids_n:   # gate 2: every banned token read against the oracle's box forms
                    if sl is not None and on_box_form(sl[1] + self.pieces[tid], sl[0], forms):
                        self.box_bans.append((key, k))
                        break
                if hit_new is None and reply_ids[k] in ids_n:
                    hit_new = k
            if ids_o:
                steps_old += 1
                if hit_old is None and reply_ids[k] in ids_o:
                    hit_old = k
                if not ids_n:
                    t.add(f'old banned, new not: {why_n}', qid)
            if g1 is not None and start is not None and len(prefix) >= start:
                if reply_ids[k] in ids_n:
                    g1['hits_in_last_slot'].append(dict(step=k, chars_into_slot=len(prefix) - start))
                g1['old_ids_in_last_slot'] += len(ids_o)
        if g1 is not None:
            g1['first_value_token_crosses_the_opener'] = None
            if start is not None:
                for k in range(len(reply_ids)):   # the token that holds the slot's opening
                    if len(self.tok.decode(reply_ids[:k + 1])) >= start:
                        g1['first_value_token_crosses_the_opener'] = len(self.tok.decode(reply_ids[:k + 1])) > start
                        break
            g1['reply_class'] = cls
            self.gate1[key] = g1
        t.add('steps carrying the new ban', qid, steps_new)
        t.add('steps carrying the old ban', qid, steps_old)
        t.add(f'reply {cls}', qid)
        t.add(f'reply {cls}: new {"hit" if hit_new is not None else "no hit"}', qid)
        if hit_new is not None:
            self.hit_keys[cls].append(key)
        t.add(f'reply {cls}: old {"hit" if hit_old is not None else "no hit"}', qid)
        if cls == 'false' and hit_new is None:
            t.add('escape (new): ' + ('a value proved false written whole on the box value\'s way' if whole_seen else 'other'),
                  qid)


def ms_summary(ms):
    if not ms:
        return None
    ms = sorted(ms)
    return dict(steps=len(ms), median=round(ms[len(ms) // 2], 2), p99=round(ms[min(len(ms) - 1, int(len(ms) * 0.99))], 2),
                max=round(ms[-1], 2))


def load_jsonl(p):
    return [json.loads(x) for x in Path(p).read_text(encoding='utf-8').splitlines() if x.strip()]


def seeded(bank, work):
    """Each bank row's step backs: its own `prefix_step_backs`, else read from the original record (py4d_fork.step_backs's rule)."""
    from scripts.pc.py4d_fork import step_backs
    cache = {}
    for r in bank:
        if 'prefix_step_backs' in r:
            continue
        p = Path(work) / r['chunk'] / 'py4a' / 'records.json'
        if p not in cache:
            cache[p] = {(x['id'], int(x.get('sample', 0))): x for x in json.loads(p.read_text(encoding='utf-8'))}
        r['prefix_step_backs'] = step_backs(cache[p][(r['id'], int(r['sample']))])
    return bank


def arm_dir(rp, d, bank):
    """One fork arm directory: records.json, ids.jsonl and cut/records.json only."""
    d = Path(d)
    byk = {}
    for f in bank:
        k = f"{f['id']}#{f['sample']}"
        if k in byk:
            raise SystemExit(f'the bank key {k} is not unique')
        byk[k] = f
    close = rp.tok.convert_tokens_to_ids('</think>')
    recs = json.loads((d / 'records.json').read_text(encoding='utf-8'))
    ids = {}
    for x in load_jsonl(d / 'ids.jsonl'):
        k = (x['id'], str(x['sample']))
        if k in ids:
            raise SystemExit(f'{d}: ids.jsonl key {k} is not unique')
        ids[k] = x
    cut = defaultdict(list)
    if (d / 'cut' / 'records.json').exists():
        for c in json.loads((d / 'cut' / 'records.json').read_text(encoding='utf-8')):
            n, j = str(c['sample']).split('r')
            cut[(c['id'], n)].append((int(j), c))
    keys = [f"{r['id']}#{r['sample']}" for r in recs]
    if len(keys) != len(set(keys)):
        raise SystemExit(f'{d}: record keys are not unique')
    for rec in recs:
        f = byk[rec['orig_key']]
        key = f"{rec['id']}#{rec['sample']}"
        if rp.only and key not in rp.only:
            continue
        seed =list(f.get('prefix_step_backs') or ())
        a = ids[(rec['id'], str(rec['sample']))]
        events = list(rec.get('events') or ())
        returns = [n for n, e in enumerate(events) if e.get('kind') == CC.RETURN_KIND]
        for j, (_, c) in enumerate(sorted(cut.get((rec['id'], str(rec['sample'])), ()), key=lambda x: x[0])):
            if j >= len(returns):
                continue
            ev = events[returns[j]]
            think = rp.tok.decode(a['out_ids'][:ev['at']])
            body = c['text'].split('</think>', 1)[1] if '</think>' in c['text'] else c['text']
            rp.one(f'{key}r{j + 1}', f['id'], think + c['text'], rp.tok.encode(body, add_special_tokens=False), f['box'],
                   f['question'], seed + events[:returns[j]], {})
        rids = reply_ids_of(a['out_ids'], close)
        if rids is None or rec.get('finish') != 'stop':
            rp.t.add('no final reply', f['id'])
            continue
        rp.one(key, f['id'], rec['text'], rids, f['box'], f['question'], seed + events, rec)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--tok', required=True, help="the model's tokenizer folder (MIP_TOK)")
    p.add_argument('--set', nargs=3, action='append', default=[], metavar=('NAME', 'BANK', 'ARM_DIRS'),
                   help='a fork set: its name, its bank (jsonl) and its arm folders joined by commas')
    p.add_argument('--work', help='the folder of the original records, for a bank without prefix_step_backs')
    p.add_argument('--stop', nargs='*', default=[], help='the stop list\'s answer keys (gate 1), read in the first set')
    p.add_argument('--only', nargs='*', default=[], help='replay these answer keys alone (a quick look)')
    p.add_argument('--out', required=True)
    a = p.parse_args(argv)
    from transformers import AutoTokenizer
    from tools.igc.token_trie import vocab_pieces
    tok = AutoTokenizer.from_pretrained(a.tok)
    pieces = vocab_pieces(tok)
    sets = {}
    for i, (name, bank_p, dirs) in enumerate(a.set):
        bank = seeded(load_jsonl(bank_p), a.work)
        for d in dirs.split(','):
            t0 = time.time()
            rp = Replay(tok, pieces, a.stop if i == 0 else (), a.only)
            arm_dir(rp, d, bank)
            sets[f'{name}/{Path(d).parent.name}/{Path(d).name}'] = dict(
                tally=rp.t.out(), gate1=rp.gate1, reach=rp.reach4.out(),
                gate2=dict(box_value_bans=len(rp.box_bans), box_value_ban_ids=sorted({k for k, _ in rp.box_bans}),
                           recorded_spellings_equal_to_box_or_unread=len(rp.recorded_bad),
                           final_slot_off_box_while_scorer_reads_box=sorted(rp.slot_disagree)),
                largest_ban=rp.most, steps_over_bias_max=rp.over_cap, seconds=round(time.time() - t0),
                hit_keys={c: sorted(v) for c, v in rp.hit_keys.items()}, ban_ms=ms_summary(rp.ms))
            print(name, d, json.dumps(sets[f'{name}/{Path(d).parent.name}/{Path(d).name}']), flush=True)
    Path(a.out).write_text(json.dumps(dict(
        plan='modules master plan PY4f (ruling 15): the replay of --code-ban-read beside --code-ban on PY4e\'s stored fork replies; '
             'only what the ban would have taken at each stored step is replayed, what the model writes after a ban is a live question',
        script='scripts/pc/py4f_replay.py', build='the records: 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer; the replay: CPU, no engine',
        inputs=dict(sets=a.set, work=a.work, stop=a.stop), sets=sets), indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
