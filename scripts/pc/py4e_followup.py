"""py4e_followup.py: PY4e's fork test (modules master plan, row PY4e), the questions its first read left open. CPU, no engine.

  read        on the finished fork folder (py4e-ref, py4e): (1) the corrected score (rule AND reader AND finish stop) cross-tabbed by
              finish and by what the reply that held a ban wrote, pairs on it with p and distinct q; (2) the answers stuck after a ban:
              what their first answer slot holds against the box value, tokens after the last ban, the loop at the slot; (3) the
              answers with no ban by fork kind, wins per armed answer; (4) the reference's stuck answers and their withheld bans.
  bank-right  the safety bank: every answer of (a)'s live chunks that ended right (rule), finished `stop`, and where --code-ban would
              arm (a value proved false on record in its thinking: code_check.false_values, a box value with no dict or set), forked
              at its last `</think>` (the prefix ends before the reply), as py4d_fork's bank rows. Built only, not run. An armed
              answer the cut cannot reach (py4d_fork.cut_refusal) is not banked, listed in the summary's `not_banked` with its reason.

Values are compared in code only; the outputs hold ids, counts and booleans. 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer."""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import py4d_fork as F   # noqa: E402


def _q(keys):
    return len({k.split('#')[0] for k in keys})


def _reply(text):
    return text.rsplit('</think>', 1)[1] if '</think>' in text else None


def first_slot(reply_text):
    """The reply cut after its first answer slot (the first of the scorer's openers, to the end of its line, or to the fence's
    close): what the set's own scorer reads there, or None (no opener, or nothing read)."""
    from tools.igc import code_check as CC
    m = CC._OPENER.search(reply_text)
    if m is None:
        return None, 'no answer slot'
    if m.group(0).startswith('```'):
        end = reply_text.find('```', m.end())
        end = len(reply_text) if end < 0 else end + 3
    else:
        end = reply_text.find('\n', m.end())
        end = len(reply_text) if end < 0 else end
    from tools.igc.suite_score import code_expression
    src = code_expression('</think>' + reply_text[:end])
    return src, ('read' if src is not None else 'nothing read in the first slot')


def slot_value(text, m):
    """The literal one opener's slot holds (the opener's match `m` in the reply `text`): a fence's body, a box's braces, an
    `[ANSWER]` span, or the rest of the `==` / `returns` line (a sentence's period and backticks dropped); None when none reads."""
    from tools.igc import code_check as CC
    rest, op = text[m.end():], m.group(0)
    if op.startswith('```'):
        e = rest.find('```')
        cands = [rest[:e if e >= 0 else len(rest)]]
    elif op == '\\boxed{':
        depth, e = 1, None
        for i, ch in enumerate(rest):
            depth += ch == '{'
            depth -= ch == '}'
            if depth == 0:
                e = i
                break
        cands = [rest[:e]] if e is not None else []
    elif op == '[ANSWER]':
        e = rest.find('[/ANSWER]')
        cands = [rest[:e if e >= 0 else len(rest)]]
    else:
        line = rest.split('\n', 1)[0].strip()
        cands = [line, line.rstrip('.'), line.strip('`').rstrip('.').strip('`')]
    for c in cands:
        if c.strip() and CC._value(c.strip()) is not CC.UNREAD:
            return c.strip()
    return None


def slot_openers(text):
    """The ban's openers in a reply (code_check._OPENER), a fence that closes an open one left out (its ``` then a newline
    matches the opener's pattern too)."""
    from tools.igc import code_check as CC
    return [m for m in CC._OPENER.finditer(text) if not (m.group(0).startswith('```') and text.count('```', 0, m.start()) % 2 == 1)]


def slot_class(src, box, falses):
    from tools.igc import code_check as CC
    if src is None:
        return 'no value'
    v = CC._value(src)
    if v is CC.UNREAD:
        return 'no value'
    bv = CC.box_value(box)
    if bv is not CC.UNREAD and CC.cruxeval_equal(bv, v):
        return 'the box value'
    if any(CC.cruxeval_equal(f, v) for f in falses):
        return 'a value proved false'
    return 'another value'


def outcome(rec, row, cuts):
    """What the reply holding the answer's ban steps (withheld ones for a reference) wrote; 'no ban' when none."""
    steps = F.ban_steps(rec)
    if not steps:
        return 'no ban', []
    got = []
    for j, (thinking, ev, reply, miss) in enumerate(F._replies(rec, cuts)):
        mine = [s for s in steps if s['reply'] == j]
        if mine:
            falses = F._falses(thinking, ev, mine, row.get('box'), row.get('question') or '', row.get('prefix_step_backs') or ())
            got.append((F.after_class(reply, row.get('box'), falses, miss), falses))
    return got[-1][0], got[-1][1]


def cmd_read(a):
    F.use_tree(a.tree)
    from tools.igc import code_check as CC
    from tools.igc.tir4b import loop_start
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(a.model)
    rows = [json.loads(ln) for ln in Path(a.bank).read_text(encoding='utf-8').splitlines() if ln.strip()]
    F.seed_step_backs(rows, a.work)
    byid = {r['id']: r for r in rows}
    bykey = {f"{r['id']}#{r['sample']}": r for r in rows}
    d = Path(a.dir)
    arms = {}
    for n in ('ref', 'ban'):
        p = d / ('py4e-ref' if n == 'ref' else 'py4e')
        recs = {F._key(x): x for x in json.loads((p / 'records.json').read_text(encoding='utf-8'))}
        cp = p / 'cut' / 'records.json'
        cuts = {F._key(c): c for c in (json.loads(cp.read_text(encoding='utf-8')) if cp.exists() else [])}
        arms[n] = (recs, F._verdicts(p), cuts)
    keys = sorted(set(arms['ref'][0]) & set(arms['ban'][0]))
    out = dict(plan='modules master plan PY4e, the fork test (first look, development rows): follow-up read',
               script='scripts/pc/py4e_followup.py read', dir=str(d), pairs=len(keys), questions=_q(keys))

    # (1) the corrected score, cross-tabbed
    score, oc = {}, {}
    for n, (R, V, C) in arms.items():
        for k in keys:
            x = R[k]
            rule = bool(x.get('right'))
            reader = (V.get(k) or {}).get('verdict') == 'same'
            score[n, k] = dict(rule=rule, reader=reader, corrected=rule and reader and x.get('finish') == 'stop', finish=x.get('finish'))
            oc[n, k] = outcome(x, byid[x['id']], C)
    tab = {}
    for n in arms:
        t = defaultdict(lambda: dict(answers=[], rule=0, reader=0, corrected=0, tokens=0))
        for k in keys:
            s_ = score[n, k]
            x = arms[n][0][k]
            assert len(x.get('first_reply_ids') or ()) == int(x.get('continuation_tokens') or 0), k   # no returns: one reply
            c = t[f"{s_['finish']} | {oc[n, k][0]}"]
            c['answers'].append(k)
            c['tokens'] += int(x.get('continuation_tokens') or 0)
            for m in ('rule', 'reader', 'corrected'):
                c[m] += s_[m]
        tab[n] = {g: dict(answers=len(c['answers']), questions=_q(c['answers']), rule=c['rule'], reader=c['reader'],
                          corrected=c['corrected'], continuation_tokens=c['tokens']) for g, c in sorted(t.items())}
    pairs = {}
    for m in ('rule', 'reader', 'corrected'):
        w = [k for k in keys if score['ban', k][m] and not score['ref', k][m]]
        lo = [k for k in keys if score['ref', k][m] and not score['ban', k][m]]
        pairs[m] = dict(ref=sum(score['ref', k][m] for k in keys), ban=sum(score['ban', k][m] for k in keys), ban_only=len(w),
                        ban_only_q=_q(w), ref_only=len(lo), ref_only_q=_q(lo), p=round(F.sign_p(len(w), len(lo)), 4),
                        ban_only_ids=w, ref_only_ids=lo)
    rule_not_corr = [k for k in keys if score['ban', k]['rule'] and not score['ban', k]['corrected']]
    out['corrected'] = dict(definition='rule AND reader (verdict same) AND finish stop', by_finish_and_after_ban=tab, pairs=pairs,
                            ban_rule_right_not_corrected=dict(ids=rule_not_corr, why={k: dict(
                                reader=score['ban', k]['reader'], finish=score['ban', k]['finish']) for k in rule_not_corr}))

    # (2) the ban arm's answers stuck after a ban
    R, V, C = arms['ban']
    stuck = []
    for k in keys:
        x = R[k]
        if x.get('finish') != 'stuck' or oc['ban', k][0] == 'no ban':
            continue
        row = byid[x['id']]
        rt = _reply(x.get('text') or '') or ''
        src, why = first_slot(rt)
        steps = F.ban_steps(x)
        n0 = int(x.get('fork_prefix_tokens') or 0)
        ids = list(x.get('first_reply_ids') or ())
        total = n0 + len(ids)
        last = max(s['at'] for s in steps)
        ls = loop_start(ids)
        period, onset = cycle_of(ids) if ls is not None else (None, None)   # tir4b.loop_start's own search, its period and first round
        assert ls is None or ls == onset + period
        openers = slot_openers(rt)
        openers_all = len(openers)
        cyc = tok.decode(ids[onset:onset + period]) if onset is not None else ''
        slots = [slot_class(slot_value(rt, m), row.get('box'), oc['ban', k][1]) for m in openers]
        slots_box = sum(s == 'the box value' for s in slots)
        first_read = next((s for s in slots if s != 'no value'), 'no slot reads a value')
        stuck.append(dict(
            id=k, ban_steps=len(steps), first_opener_scorer_reads_value=why == 'read',
            first_literal_slot_is_box_value=first_read == 'the box value', first_literal_slot_class=first_read,
            slots=dict(Counter(slots)),
            reply_tokens=len(ids), tokens_after_last_ban=total - last, openers_in_reply=openers_all, slots_reading_box_value=slots_box,
            loop=dict(exact_cycle_at_end=ls is not None, period=period, onset=onset,
                      ban_steps_in_cycle=sum(1 for s in steps if onset is not None and s['at'] - n0 >= onset),
                      cycle_holds_opener=bool(onset is not None and CC._OPENER.search(cyc)),
                      cycle_rounds=None if onset is None else (len(ids) - onset) // period)))
    out['stuck_after_ban'] = dict(answers=len(stuck), questions=_q([s['id'] for s in stuck]),
                                  note=('slot = the text after one of the ban\'s openers (code_check._OPENER; a closing fence excluded); '
                                        'first_opener_scorer_reads_value: the set\'s scorer on the reply cut after its first opener; '
                                        'first_literal_slot: the first slot whose text reads a literal (slot_value, this script), '
                                        'validated against after_class on the stop answers with a ban (slot_value_check)'),
                                  first_opener_scorer_reads_value=sum(s['first_opener_scorer_reads_value'] for s in stuck),
                                  first_literal_slot_is_box_value=sum(s['first_literal_slot_is_box_value'] for s in stuck),
                                  first_literal_slot_is_box_value_q=_q([s['id'] for s in stuck if s['first_literal_slot_is_box_value']]),
                                  first_literal_slot_class=dict(Counter(s['first_literal_slot_class'] for s in stuck)),
                                  any_slot_box_value=sum(s['slots_reading_box_value'] > 0 for s in stuck),
                                  any_slot_box_value_q=_q([s['id'] for s in stuck if s['slots_reading_box_value'] > 0]),
                                  exact_cycle_at_end=sum(s['loop']['exact_cycle_at_end'] for s in stuck), answers_detail=stuck)

    agree, differ = 0, []
    for k in keys:
        x = R[k]
        if x.get('finish') != 'stop' or oc['ban', k][0] == 'no ban':
            continue
        rt = _reply(x.get('text') or '') or ''
        row = byid[x['id']]
        slots = [slot_class(slot_value(rt, m), row.get('box'), oc['ban', k][1]) for m in slot_openers(rt)]
        last = next((s for s in reversed(slots) if s != 'no value'), 'no value')
        want = {'the box value': 'the box value', 'a value proved false (past the ban)': 'a value proved false',
                'another false value': 'another value'}.get(oc['ban', k][0], oc['ban', k][0])
        if last == want:
            agree += 1
        else:
            differ.append(dict(id=k, after_class=oc['ban', k][0], last_literal_slot=last))
    out['stuck_after_ban']['slot_value_check'] = dict(stop_answers_with_a_ban=agree + len(differ), agree=agree, differ=differ)

    # (3) no ban, by fork kind; wins per answer with a ban step
    noban = [k for k in keys if not F.ban_steps(R[k])]
    armed = [k for k in keys if F.ban_steps(R[k])]
    state = lambda x: (x.get('detect') or {}).get('code ban') or {}   # noqa: E731  the record's own counter
    armed_state = [k for k in keys if any(c.startswith('armed') for c in state(R[k]))]
    kinds = Counter(bykey[R[k]['orig_key']]['category'] for k in noban)
    why_noban = {}
    for k in noban:
        r = bykey[R[k]['orig_key']]
        falses = CC.false_values(_thinking_of(R[k]), list(r.get('prefix_step_backs') or ()), r.get('box'), r.get('question') or '')
        unord = CC.unordered(CC.box_value(r.get('box'))) if CC.box_value(r.get('box')) is not CC.UNREAD else None
        rt = _reply(R[k].get('text') or '')
        mine = ('box value holds a dict or a set' if unord else 'no value proved false' if not falses
                else 'no reply (stuck before a slot)' if rt is None
                else 'armed, no step carried a ban')
        c = state(R[k])
        rec_why = ('box value holds a dict or a set' if any('dict' in w for w in c) else
                   'armed, no step carried a ban' if any(w.startswith('armed') for w in c) else
                   'no value proved false' if any('no value proved false' in w for w in c) else 'no counter')
        assert mine == rec_why, (k, mine, rec_why)
        why_noban[k] = rec_why
    out['no_ban'] = dict(answers=len(noban), questions=_q(noban),
                         by_fork_kind={c: dict(answers=sum(bykey[R[k]['orig_key']]['category'] == c for k in noban),
                                               questions=_q([k for k in noban if bykey[R[k]['orig_key']]['category'] == c])) for c in kinds},
                         why=dict(Counter(why_noban.values())),
                         why_q={w: _q([k for k in noban if why_noban[k] == w]) for w in set(why_noban.values())},
                         why_ids={k: why_noban[k] for k in noban},
                         right=dict(rule=sum(score['ban', k]['rule'] for k in noban),
                                    corrected=sum(score['ban', k]['corrected'] for k in noban)))
    out['armed_by_state'] = dict(answers=len(armed_state), questions=_q(armed_state), note='the record\'s code ban counter: armed')
    out['has_ban_step'] = dict(answers=len(armed), questions=_q(armed), **{
        m: dict(ban_only=sum(score['ban', k][m] and not score['ref', k][m] for k in armed),
                ref_only=sum(score['ref', k][m] and not score['ban', k][m] for k in armed),
                ban_right=sum(score['ban', k][m] for k in armed),
                ban_right_q=_q([k for k in armed if score['ban', k][m]])) for m in ('rule', 'reader', 'corrected')})

    # (4) the reference's stuck answers
    RR = arms['ref'][0]
    rs = [k for k in keys if RR[k].get('finish') == 'stuck']
    out['ref_stuck'] = [dict(id=k, withheld_ban_steps=len(F.ban_steps(RR[k])),
                             withheld_token_in_ban=sum(s['taken'] for s in F.ban_steps(RR[k])),
                             armed_by_state=any(c.startswith('armed') for c in state(RR[k])),
                             code_ban_counter=state(RR[k]), ban_arm_finish=R[k].get('finish'),
                             ban_arm_ban_steps=len(F.ban_steps(R[k])),
                             fork_kind=bykey[R[k]['orig_key']]['category']) for k in rs]
    Path(a.out).write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')
    show = {k: v for k, v in out.items() if k not in ('corrected', 'stuck_after_ban')}
    print(json.dumps(dict(show, corrected_pairs={m: {x: y for x, y in v.items() if not x.endswith('ids')}
                                                  for m, v in out['corrected']['pairs'].items()},
                          tab=out['corrected']['by_finish_and_after_ban'],
                          stuck={k: v for k, v in out['stuck_after_ban'].items() if k != 'answers_detail'},
                          stuck_detail=out['stuck_after_ban']['answers_detail']), indent=1))


def cycle_of(tokens, longest=4096):
    """tir4b.loop_start's search, returning (period, where the first round begins), or (None, None)."""
    for period in range(1, min(longest, len(tokens) // 2) + 1):
        if tokens[-1] != tokens[-1 - period]:
            continue
        i = len(tokens) - period - 1
        while i >= 0 and tokens[i] == tokens[i + period]:
            i -= 1
        if len(tokens) - (i + 1) >= 4 * period:
            return period, i + 1
    return None, None


def _thinking_of(rec):
    t = rec.get('text') or ''
    return t.rsplit('</think>', 1)[0] if '</think>' in t else t


NB = 'armed, ' + F.NOT_BANKED


def right_fork_of(ans, rec, row, b, tc, tok, chunk, why=None):
    """The safety bank's fork of one stored answer, or None, and the `why` key it is counted under. An armed right answer whose ids
    cannot be cut at its last `</think>` (py4d_fork.cut_refusal: empty_reply, second_think_close, ids_text_mismatch; no_think_close)
    is not banked, its key 'right, armed, not banked: <reason>'; the bank goes on. `why`, when given, also counts the side tally."""
    from tools.igc import code_check as CC
    if not rec.get('right'):
        return None, 'ended wrong'
    if rec.get('finish') != 'stop':
        return None, f"right, finish {rec.get('finish')}"
    if CC.box_value(b) is CC.UNREAD:
        return None, 'right, no usable box value'
    if CC.unordered(CC.box_value(b)):
        return None, 'right, not armed: box value holds a dict or a set'
    sb = F.step_backs(rec)
    falses = CC.false_values(_thinking_of(rec), sb, b, row.get('question') or '')   # as the fork sees them (code_ban_seed)
    full = CC.false_values(_thinking_of(rec), sb + list(rec.get('events') or ()), b, row.get('question') or '')
    if bool(falses) != bool(full) and why is not None:
        why['right, arming differs between prefix+step backs and full events'] += 1
    if not falses:
        return None, 'right, not armed: no value proved false'
    out = list(ans['out_ids'])
    cut = max((j for j, t in enumerate(out) if t == tc), default=-1)
    if cut < 0:
        return None, 'right, ' + NB + 'no_think_close'
    prefix = out[:cut + 1]
    refused = F.cut_refusal(out, cut, prefix, rec, tc, tok)
    if refused:
        return None, 'right, ' + NB + refused
    step, steer, close = F._events_of(rec)
    return dict(
        id=row['id'], sample=int(rec.get('sample', 0)), suite=row.get('suite'), question=row['question'], answer=row['answer'],
        prompt_ids=list(ans['prompt_ids']), prefix_ids=prefix,
        prefix_spans=[list(sp) for sp in (ans.get('spans') or []) if sp[1] <= len(prefix)],
        box=b, orig_right=True, orig_finish='stop', orig_tokens=rec.get('tokens'), prefix_tokens=len(prefix),
        reply_tokens=len(out) - len(prefix), prefix_acted=bool(step or close), prefix_steer_done=bool(steer),
        prefix_closed=bool(close), category=F.category(step, steer, close) + ' (stored answer ended right)', prefix_step_backs=sb,
        fork_kind='code_reply', bank='right answers where --code-ban arms', falses=len(falses), chunk=chunk), 'right, armed: fork'


def cmd_bank_right(a):
    F.use_tree(a.tree)
    from tools.igc.tir4b import Ids
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(a.model)
    tc = Ids(tok, [tok.eos_token_id]).think_close
    rows = {}
    for p in a.rows:
        for ln in Path(p).read_text(encoding='utf-8').splitlines():
            if ln.strip():
                r = json.loads(ln)
                rows[r['id']] = r
    box = json.loads(Path(a.box).read_text(encoding='utf-8'))
    forks, why, not_banked = [], Counter(), []
    for dd in a.arm_dirs:
        recs = {(x['id'], int(x.get('sample', 0))): x for x in json.loads((Path(dd) / 'records.json').read_text(encoding='utf-8'))}
        for ln in (Path(dd) / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
            if not ln.strip():
                continue
            ans = json.loads(ln)
            rec = recs[(ans['id'], int(ans.get('sample', 0)))]
            f, w = right_fork_of(ans, rec, rows.get(ans['id']), box.get(ans['id']), tc, tok, Path(dd).parent.name, why)
            why[w] += 1
            if NB in w:
                not_banked.append(dict(key=f"{ans['id']}#{int(ans.get('sample', 0))}", reason=w.split(NB, 1)[1]))
            if f is not None:
                forks.append(f)
    Path(a.bank).write_text(''.join(json.dumps(f, ensure_ascii=False) + '\n' for f in forks), encoding='utf-8')
    q = lambda sel: len({f['id'] for f in sel})   # noqa: E731
    s = dict(plan='modules master plan PY4e: the safety bank of right answers where --code-ban would arm (built, not run)',
             script='scripts/pc/py4e_followup.py bank-right', records=[str(x) for x in a.arm_dirs], bank=str(a.bank),
             forks=len(forks), questions=q(forks), every_answer=dict(why),
             by_chunk=dict(Counter(f['chunk'] for f in forks)),
             by_category={c: dict(answers=sum(f['category'] == c for f in forks), questions=q([f for f in forks if f['category'] == c]))
                          for c in sorted({f['category'] for f in forks})},
             falses_per_answer=dict(Counter(f['falses'] for f in forks)),
             reply_tokens=sum(f['reply_tokens'] for f in forks), prefix_tokens=sum(f['prefix_tokens'] for f in forks),
             ids=sorted(f"{f['id']}#{f['sample']}" for f in forks), **F.not_banked_summary(not_banked))
    if a.out:
        Path(a.out).write_text(json.dumps(s, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in s.items() if k != 'ids'}, indent=1))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('read')
    r.add_argument('--tree', required=True)
    r.add_argument('--model', required=True)
    r.add_argument('--bank', required=True)
    r.add_argument('--work')
    r.add_argument('--dir', required=True, help='the fork folder holding py4e-ref and py4e')
    r.add_argument('--out', required=True)
    b = sub.add_parser('bank-right')
    b.add_argument('--tree', required=True)
    b.add_argument('--model', required=True)
    b.add_argument('--arm-dirs', nargs='+', required=True)
    b.add_argument('--rows', nargs='+', required=True)
    b.add_argument('--box', required=True)
    b.add_argument('--bank', required=True)
    b.add_argument('--out')
    a = p.parse_args(argv)
    return {'read': cmd_read, 'bank-right': cmd_bank_right}[a.cmd](a)


if __name__ == '__main__':
    main()
