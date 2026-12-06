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
import re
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


def _open_quote(t):
    """The quote of a string literal still open at the end of `t` (its prefix letters ignored), or None."""
    quote, i = None, 0
    while i < len(t):
        c = t[i]
        if quote:
            if c == '\\':
                i += 2
                continue
            if t.startswith(quote, i):
                i += len(quote)
                quote = None
                continue
        elif c in '\'"':
            quote = c * 3 if t.startswith(c * 3, i) else c
            i += len(quote)
            continue
        i += 1
    return quote


def unknown_form(s, kind, value):
    """The form class of a slot text `s` whose reading against `value` (code_check.reach) is 'unknown', classified mechanically from
    the text by the walk's own 'unknown' sources, first match wins. A class only: the text is never returned."""
    t = str(s)
    try:
        CC._reach(t, value, kind)
    except (RecursionError, MemoryError, ValueError, OverflowError):
        return 'a walk that cannot finish (a nest past the stack or a number past the limit)'
    n = len(t)
    i = CC._skip(t, 0, CC._WS_ALL if kind in ('span', 'fence') else CC._WS_TOP)
    if i < n and t[i] == '`':
        while i < n and t[i] == '`':
            i += 1
        i = CC._skip(t, i, CC._WS_TOP)
    if i < n and t[i] in '\n\r':
        return 'a new line at the top of the slot'
    body = t[i:]
    mask = CC._strings_mask(body)
    outside = ''.join(' ' if m else c for c, m in zip(body, mask))
    depth = most = 0
    for c in outside:
        depth += c in '(['
        depth -= c in ')]'
        most = max(most, depth)
    if most > 60:
        return 'deep nesting'
    if body[:1] == '#':
        return 'a comment before any value'
    if body[:1] == '\\':
        return 'a backslash before any value (a LaTeX command or a line continuation)'
    if '#' in outside:
        before = body[:outside.index('#')].rstrip()
        if before and CC.reach(before, value, kind) == ('on', True):
            return 'a comment after a value that reads as the false value'
        return 'a comment after other text'
    if '\\' in outside:
        return 'a backslash after other text (a line continuation or a LaTeX command)'
    if kind == 'box' and any(m and c in '{}' for c, m in zip(body, mask)):
        return 'a brace inside a string in a box'
    if kind == 'box' and '\n' in outside:
        return 'a new line inside a box'
    if re.search(r'[+-]\s*\(', outside):
        return 'a sign before a parenthesis'
    if re.search(r'(?<![0-9A-Za-z_.])0[xXoObB]|\d_|\d[jJ]', outside):
        return 'a number in another base, with an underscore or a j'
    if re.search(r'[0-9.]\s*[+-]', outside):
        return 'a complex tail (a number, then a sign)'
    if '{' in outside or re.search(r'\bset\b', outside) or CC.unordered(value):
        return 'a dict or a set'
    if _open_quote(body) is not None:
        return 'an unfinished string the walk does not decode'
    if isinstance(value, complex):
        return 'a complex value'
    if isinstance(value, float) and value in (float('inf'), float('-inf')):
        return 'an infinite float'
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
        self.escape_new = defaultdict(list)   # the escape reason -> the answer keys (gate 4's 'escape (new)' tally, with its ids)
        # the false side's 'unknown' (no ban from that value at that step): steps, form classes, entries, misses, escapes
        self.u_steps, self.u_keys = 0, {}
        self.u_form_steps, self.u_form_keys = Counter(), defaultdict(set)
        self.u_cls_steps, self.u_cls_keys = Counter(), defaultdict(dict)
        self.u_last, self.u_box_unk, self.u_label = 0, 0, 0
        self.u_entry, self.u_entry_keys, self.u_entry_box_off = 0, {}, 0
        self.u_miss, self.u_miss_keys = 0, defaultdict(dict)
        self.u_escape = {}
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
        f_end = None   # the value proved false the scorer reads at the reply's end (a reply of class 'false')
        if cls == 'false':
            got = CC.code_value(text)
            f_end = next((j for j, F in enumerate(new.false_v) if cruxeval_equal(F, got)), None)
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
            self.unknown_step(key, qid, k, prefix, reply_ids[k], new, box, cls, start, ids_n, why_n, hit_new, f_end)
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
            why = 'a value proved false written whole on the box value\'s way' if whole_seen else 'other'
            t.add('escape (new): ' + why, qid)
            self.escape_new[why].append(key)

    def unknown_step(self, key, qid, k, prefix, tid, new, box, cls, start, ids_n, why_n, hit_new, f_end):
        """One step's false side: the values proved false whose reading of the open slot is 'unknown' (no ban from them here), the
        form class of the slot there, and what the written token did (an entry into 'unknown'; a miss: 'on' a value proved false,
        'off' the box value, no slot opened, that value not already whole, and still not in the ban). Outside the ban's timing."""
        sl = CC.slot_of(prefix)
        if sl is None or not new.false_v:
            return
        kind, s = sl
        st = [CC.reach(s, F, kind) for F in new.false_v]
        unk = [j for j, (a, _w) in enumerate(st) if a == 'unknown']
        last = start is not None and len(prefix) >= start
        if unk:
            self.u_steps += 1
            self.u_keys[key] = qid
            for f in {unknown_form(s, kind, new.false_v[j]) for j in unk}:
                self.u_form_steps[f] += 1
                self.u_form_keys[f].add(key)
            self.u_cls_steps[cls] += 1
            self.u_cls_keys[cls][key] = qid
            self.u_last += last
            self.u_box_unk += CC.reach(s, box, kind)[0] == 'unknown'
            self.u_label += why_n == 'the slot is off every value proved false'
            if f_end in unk and last and (hit_new is None or hit_new >= k):
                self.u_escape[key] = qid
        after = s + self.pieces[tid]
        if CC._OPENER.search(after):
            return
        entry = miss = False
        for j, F in enumerate(new.false_v):
            a0, w0 = st[j]
            if a0 != 'on':
                continue
            a1 = CC.reach(after, F, kind)[0]
            if a1 == 'unknown':
                entry = True
            elif a1 == 'on' and not w0 and tid not in ids_n and not new.box_open(after, kind):
                miss = True
        if entry:
            self.u_entry += 1
            self.u_entry_keys[key] = qid
            self.u_entry_box_off += not new.box_open(after, kind)
        if miss:
            self.u_miss += 1
            self.u_miss_keys[cls][key] = qid

    def unk_out(self):
        def ids(d):
            return dict(answers=len(d), questions=len(set(d.values())), ids=sorted(d))
        miss_all = {k: q for d in self.u_miss_keys.values() for k, q in d.items()}
        return dict(
            steps=self.u_steps, **ids(self.u_keys),
            form_steps=dict(sorted(self.u_form_steps.items())),
            form_answers={f: len(v) for f, v in sorted(self.u_form_keys.items())},
            by_reply_class={c: dict(steps=self.u_cls_steps[c], **ids(d)) for c, d in sorted(self.u_cls_keys.items())},
            steps_in_the_last_slot=self.u_last, steps_box_side_unknown_too=self.u_box_unk,
            label_off_every_value_while_unknown=self.u_label,
            entry=dict(steps=self.u_entry, box_off_after=self.u_entry_box_off, **ids(self.u_entry_keys)),
            miss=dict(steps=self.u_miss, **ids(miss_all), by_reply_class={c: len(d) for c, d in sorted(self.u_miss_keys.items())}),
            escape_through_unknown=ids(self.u_escape))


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
    p.add_argument('--resume', action='store_true', help='keep the folders --out already holds and replay only the rest')
    a = p.parse_args(argv)
    from transformers import AutoTokenizer
    from tools.igc.token_trie import vocab_pieces
    tok = AutoTokenizer.from_pretrained(a.tok)
    pieces = vocab_pieces(tok)
    sets = {}
    if a.resume and Path(a.out).exists():
        sets = json.loads(Path(a.out).read_text(encoding='utf-8')).get('sets') or {}

    def write():   # after every folder, so a stopped run resumes from the folders it finished
        Path(a.out).write_text(json.dumps(dict(
            plan='modules master plan PY4f (ruling 15): the replay of --code-ban-read beside --code-ban on PY4e\'s stored fork replies; '
                 'only what the ban would have taken at each stored step is replayed, what the model writes after a ban is a live '
                 'question',
            script='scripts/pc/py4f_replay.py', build='the records: 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer; the replay: CPU, no engine',
            inputs=dict(sets=a.set, work=a.work, stop=a.stop), sets=sets), indent=1) + '\n', encoding='utf-8')
    for i, (name, bank_p, dirs) in enumerate(a.set):
        bank = seeded(load_jsonl(bank_p), a.work)
        for d in dirs.split(','):
            label = f'{name}/{Path(d).parent.name}/{Path(d).name}'
            if label in sets:
                continue
            t0 = time.time()
            rp = Replay(tok, pieces, a.stop if i == 0 else (), a.only)
            arm_dir(rp, d, bank)
            sets[label] = dict(
                tally=rp.t.out(), gate1=rp.gate1, reach=rp.reach4.out(),
                gate2=dict(box_value_bans=len(rp.box_bans), box_value_ban_ids=sorted({k for k, _ in rp.box_bans}),
                           recorded_spellings_equal_to_box_or_unread=len(rp.recorded_bad),
                           final_slot_off_box_while_scorer_reads_box=sorted(rp.slot_disagree)),
                largest_ban=rp.most, steps_over_bias_max=rp.over_cap, seconds=round(time.time() - t0),
                hit_keys={c: sorted(v) for c, v in rp.hit_keys.items()}, ban_ms=ms_summary(rp.ms),
                escape_ids={w: sorted(v) for w, v in sorted(rp.escape_new.items())}, unknown=rp.unk_out())
            print(name, d, json.dumps(sets[label]), flush=True)
            write()
    write()


if __name__ == '__main__':
    main()
