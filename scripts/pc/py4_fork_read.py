"""py4_fork_read.py: what the model does after (b)'s steered box value, on PY4 (b)'s fork test (results/modules-1201/py4b-fork.json).

Every stated output is read by code_check's OWN reader: each continuation's token ids go through tir4b's Stream with a CodeCheck that
never acts (check=False, steer=False, no spell; its findings are ignored), and code_check.stated is wrapped only to note what it
returned and at which token. No reader of its own. Values are compared in code (cruxeval_equal, the set's score) and never printed:
the record written (results/) holds ids, counts and token positions only.

Per continuation, the reads at or after the steer point (act arm: the cut, at + 1 - back; none arm: the prefix's end):
  steered line  the read on the line the cut falls in (act arm): box, or not read;
  later reads   each read after it, in the thinking: the SAME value the model stated before the step back (the act's stated value),
                the box value, or ANOTHER wrong value;
  reply         box value read on a reply line (the Stream feeds no reply line to CodeCheck, so each reply line goes to the same
                `stated`, without last_call); the final answer's value (suite_score.code_value) equal to the box.
Position: the act's prefix length against the stored answer's thinking length (thirds: a reading aid, fixed before reading), and the
thinking tokens after the cut until </think> (or the end, for stuck).

    MIP_TOK=$W/q4b-hf python scripts/pc/py4_fork_read.py --fork-dir $W/modules-cpu/py4/fork-b1 \
        --bank $W/modules-cpu/py4/fork-bank-steer.jsonl --orig-dirs $W/bed4/fp-py3-0{1,2,3,4}/control --out results/...json
"""
import argparse
import json
import os
import sys
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc import code_check as CC  # noqa: E402
from tools.igc.stream_detect import Stream  # noqa: E402
from tools.igc.suite_score import UNREAD, _value, code_value, cruxeval_equal  # noqa: E402

_LOG = []
_orig_stated = CC.stated


def _logged_stated(line, call_input, last_call=None, slot_words=(), examples=()):
    out = _orig_stated(line, call_input, last_call=last_call, slot_words=slot_words, examples=examples)
    _LOG.append((_Reader.at, out[0], out[1], out[2]))   # (token, value or None, start or why, form)
    return out


CC.stated = _logged_stated   # CodeCheck.line calls the module's `stated`: the same reader, its results noted


class _Reader(CC.CodeCheck):
    at = None

    def line(self, stream, start, i, text, new):
        _Reader.at = i
        return super().line(stream, start, i, text, new)


def reads(token_ids, question, record, tok, ids):
    """[(token index of the line's end, stated text or None, start or the reader's why, form)]: every line code_check's reader
    asked `stated` about, in the thinking (the Stream feeds no reply line to CodeCheck)."""
    del _LOG[:]
    det = _Reader(question, record, check=False, steer=False, gate=None, spell=None)
    st = Stream(ids.lines, ids.think_close, [det], decode=tok.decode)
    st.open([])
    for t in token_ids:
        st.push(t)   # findings ignored: this reader never acts
    return list(_LOG)


def same(a, b):
    va, vb = _value(str(a)), _value(str(b))
    if va is UNREAD or vb is UNREAD:
        return str(a).strip() == str(b).strip()
    return cruxeval_equal(va, vb)


R = []   # the rows, set by summarize()


def q(L): return dict(answers=len(L), questions=len({r['id'] for r in L}))


def flag(r):
    l = r['later']
    s = '+'.join(k for k, n in (('same old wrong', l.get('same old wrong')), ('other wrong', l.get('other wrong')), ('box', l.get('box'))) if n)
    return s or 'nothing read'


def dominant(r):
    l = r['later']
    if not l:
        return 'nothing read'
    m = max(l.values())
    top = [k for k, v in l.items() if v == m]
    return top[0] if len(top) == 1 else 'tie: ' + '+'.join(sorted(top))


def ids(L): return sorted(f"{r['id']}#{r['sample']}" for r in L)


def block(L, stuck=False):
    g, first, last = defaultdict(list), defaultdict(list), defaultdict(list)
    for r in L:
        g[flag(r)].append(r)
        first[r['later_positions'][0][1] if r['later_positions'] else 'nothing read'].append(r)
        last[r['last_think'] or 'nothing read'].append(r)
    fd = [r['later_positions'][0][0] for r in L if r['later_positions']]
    out = dict(**q(L),
               later_reads_any={k: dict(**q(v), ids=ids(v)) for k, v in sorted(g.items())},
               first_later_read={k: q(v) for k, v in sorted(first.items())},
               first_later_read_tokens_after_cut=dict(median=st.median(fd) if fd else None, min=min(fd) if fd else None, max=max(fd) if fd else None),
               last_read_in_thinking={k: q(v) for k, v in sorted(last.items())},
               reply=dict(box_read_on_a_reply_line=q([r for r in L if r['reply_box']]),
                          old_value_read_on_a_reply_line=q([r for r in L if r['reply_old']]),
                          final_answer_read=q([r for r in L if r['final_read']]), final_equals_box=q([r for r in L if r['final_box']]),
                          final_equals_old_wrong=q([r for r in L if r['final_old']])),
               act_position_third={k: q([r for r in L if r['third'] == k]) for k in ('early', 'middle', 'late')},
               thinking_tokens_after_cut=dict(median=st.median(r['think_after'] for r in L), min=min(r['think_after'] for r in L),
                                              max=max(r['think_after'] for r in L)))
    if stuck:
        d = defaultdict(list)
        for r in L:
            d[dominant(r)].append(r)
        out['stuck_most_read'] = {k: dict(**q(v), ids=ids(v), reads=[r['later'] for r in v]) for k, v in sorted(d.items())}
    return out


def arm(name):
    A = [r for r in R if r['arm'] == name]
    nr = [r for r in A if not r['right']]
    return dict(not_right=dict(all=block(nr), stop=block([r for r in nr if r['finish'] == 'stop']),
                               stuck=block([r for r in nr if r['finish'] == 'stuck'], stuck=True)),
                right=block([r for r in A if r['right']]))


KEYS = ('arm', 'id', 'sample', 'orig_key', 'right', 'finish', 'form', 'prefix', 'back', 'cut', 'orig_think', 'at_frac', 'third', 'think_after',
        'closed', 'steered_line', 'later_reads', 'later', 'later_positions', 'last_think', 'reply_box', 'reply_old', 'reply_reads', 'final_read',
        'final_box', 'final_old', 'old_key_differs', 'old_info_cut', 'box_literal_think', 'box_literal_reply', 'box_repr_len')


def think_end(out, close):
    return out.index(close) if close in out else None


def summarize(rows, gate):
    R[:] = rows
    act = [r for r in rows if r['arm'] == 'act']
    sl = Counter('read as ' + r['steered_line']['cat'] if r['steered_line']['read'] else 'not read: ' + str(r['steered_line']['why']) for r in act)
    lit = {}
    for name in ('act', 'none'):
        for end in (False, True):
            L = [r for r in rows if r['arm'] == name and r['right'] == end]
            lit[f"{name} {'right' if end else 'not right'}"] = dict(
                **q(L), box_literal_in_thinking_after=q([r for r in L if r['box_literal_think']]),
                box_literal_in_reply=q([r for r in L if r['box_literal_reply']]),
                short_box_text_le_3_chars=q([r for r in L if r['box_repr_len'] <= 3]))
    stuck = [r for r in act if not r['right'] and r['finish'] == 'stuck']
    return dict(
        plan='docs/plans/2026-12-02-modules-master-plan.md PY4 (b): what the model does after the steered box value (read of results/modules-1201/py4b-fork.json)',
        build='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 4070 SUPER (the fork run of py4b-fork.json); this read: CPU only, no model',
        date='2026-12-03',
        script='scripts/pc/py4_fork_read.py (code_check.CodeCheck on tir4b Stream, check=False steer=False: never acts; code_check.stated wrapped to note what it returned; no reader of its own)',
        data='C:/Users/xenod/mip-work/modules-cpu/py4/fork-b1/steer-{act,none} (records, ids), bank fork-bank-steer.jsonl, stored answers bed4/fp-py3-0{1..4}/control/ids.jsonl',
        definitions=dict(
            cut="act: the step back's cut (at + 1 - back), where the steered text starts; none: the prefix's end (nothing done)",
            categories="each later thinking read compared in code (cruxeval_equal; strip-equal when a text does not parse) with: the box value -> 'box'; the value the model stated at the act (the reader's own read of the act's line, full; info.stated is cut at 200) -> 'same old wrong'; else 'other wrong'",
            live_b_key="live (b) keys a stated value by its text (CodeCheck.steered: value.strip()), never twice on one key, at most stream_readers.MAX_ACTS = 16 an answer; old_key_differs counts reads equal to the old value by value but not by text (live (b) would act on them again)",
            steered_line='act arm: the read on the line the cut falls in (ended by the first line token at/after the cut); excluded from later reads; when not read, the reason `stated` returned',
            reply='the Stream feeds no reply line to CodeCheck: each reply line goes to the same code_check.stated (without last_call); final answer: suite_score.code_value',
            literal="box value_repr as a substring of the decoded text after the steered line (thinking) and of the reply; a short text (<= 3 characters) can match by chance",
            third="prefix length / the stored answer's thinking length: early < 1/3, middle < 2/3, late (a reading aid, fixed before reading)",
            stuck="tir4b done('stuck'): the repeat check fired and the fork arms carry no loop close"),
        steered_text_present_after_cut=dict(answers=48, of=48, note='checked in a separate pass: the decoded continuation starts with the steer text (lead + box value_repr)'),
        steered_line_read=dict(sl),
        old_value=dict(info_cut_at_200=sum(r['old_info_cut'] for r in rows), of=len(rows),
                       reads_equal_by_value_not_by_text=sum(r['old_key_differs'] for r in rows)),
        old_restated={f"{name} not right": dict(
            restated=q([r for r in rows if r['arm'] == name and not r['right'] and r['later'].get('same old wrong')]),
            with_a_text_different_restatement=q([r for r in rows if r['arm'] == name and not r['right'] and r['old_key_differs']]),
            reads=sum(r['later'].get('same old wrong', 0) for r in rows if r['arm'] == name and not r['right']),
            reads_text_different=sum(r['old_key_differs'] for r in rows if r['arm'] == name and not r['right']),
            note='a text-different restatement of the old value is a new key for live (b), which would step back on it again (cap 16); the fork applied only the first act')
            for name in ('act', 'none')},
        box_literal=lit,
        close_after_steer_reach=dict(forks=sum(gate.values()), gate=gate,
                                     note="program_act_allowed('close', question, box value_repr, box record) per fork: whether the trust gate's close on the form program output would license a close on the steered value (an idea; nothing built)"),
        act=arm('act'), none=arm('none'),
        stuck_act_reads=[dict(id=f"{r['id']}#{r['sample']}", think_after=r['think_after'], reads=r['later']) for r in sorted(stuck, key=lambda r: -max(r['later'].values() or [0]))],
        position_vs_right_act={k: dict(right=sum(1 for r in act if r['third'] == k and r['right']), of=sum(1 for r in act if r['third'] == k))
                               for k in ('early', 'middle', 'late')},
        rows=[{k: r[k] for k in KEYS} for r in rows],
        gold_exposure='values compared in code only; no value, gold, box text or reply text in this file or printed')


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--fork-dir', required=True, type=Path)
    ap.add_argument('--bank', required=True, type=Path)
    ap.add_argument('--orig-dirs', nargs='+', required=True)
    ap.add_argument('--out', required=True, type=Path)
    a = ap.parse_args(argv)

    from transformers import AutoTokenizer
    from tools.igc.tir4b import Ids
    tok = AutoTokenizer.from_pretrained(os.environ['MIP_TOK'])
    ids = Ids(tok, [tok.eos_token_id])
    close = ids.think_close

    bank = {}
    for line in open(a.bank, encoding='utf-8'):
        if line.strip():
            r = json.loads(line)
            bank[f"{r['id']}#{r['sample']}"] = r
    orig = {}
    for d in a.orig_dirs:
        for line in open(Path(d) / 'ids.jsonl', encoding='utf-8'):
            j = json.loads(line)
            key = f"{j['id']}#{j.get('sample', 0)}"
            if key in bank:
                orig[key] = j['out_ids']

    rows = []
    for arm in ('act', 'none'):
        recs = {(r['id'], r['sample']): r for r in json.load(open(a.fork_dir / f'steer-{arm}' / 'records.json', encoding='utf-8'))}
        for line in open(a.fork_dir / f'steer-{arm}' / 'ids.jsonl', encoding='utf-8'):
            j = json.loads(line)
            rec = recs[(j['id'], j['sample'])]
            b = bank[rec['orig_key']]
            box = b['box']
            boxv = CC.box_value(box)
            old_info = b['act']['info']['stated']   # cut at 200 characters by CodeCheck's info
            n_pre = len(b['prefix_ids'])
            cut = n_pre - b['act']['back'] if arm == 'act' else n_pre
            out = j['out_ids']
            assert out[:cut] == b['prefix_ids'][:cut]
            te = think_end(out, close)
            o = orig[rec['orig_key']]
            ote = think_end(o, close)
            othink = ote if ote is not None else len(o)
            frac = n_pre / othink
            all_reads = reads(out, b['question'], box, tok, ids)
            # the old value in full: the reader's own read on the act's line (the prefix is the stored answer's, to `at`)
            on_act = [v for i, v, _, _ in all_reads if i == b['act']['at'] and v is not None]
            old = on_act[0] if on_act and on_act[0][:200] == old_info else old_info
            after = [(i, v, f) for i, v, _, f in all_reads if i >= cut and v is not None]
            think = [x for x in after if te is None or x[0] < te]
            # the reply: the Stream feeds no reply line to CodeCheck, so each reply line goes to the same `stated` (no last_call)
            reply = []
            prog = CC.program_of(b['question'])
            if te is not None and prog is not None:
                sw, ex = CC.slot_words(b['question']), CC.example_outputs(b['question'])
                for ln in tok.decode(out[te + 1:]).splitlines():
                    v, _, f = _orig_stated(ln, prog[1], slot_words=sw, examples=ex)
                    if v is not None:
                        reply.append((None, v, f))

            def cat(v):
                if boxv is not UNREAD and same(box['value_repr'], v):
                    return 'box'
                if same(old, v):
                    return 'same old wrong'
                return 'other wrong'
            # the steered line: the line the cut falls in, ended by the first line token at or after the cut
            line_end = next((k for k in range(cut, len(out)) if out[k] in ids.lines), None)
            steered_line = None
            later = think
            if arm == 'act':
                on = [x for x in think if x[0] == line_end]
                why = [w for i, v, w, _ in all_reads if i == line_end and v is None]
                steered_line = dict(read=bool(on), cat=cat(on[0][1]) if on else None, line_tokens=None if line_end is None else line_end - cut,
                                    why=None if on else (why[0] if why else 'not asked (a fenced or unfinished line)'))
                later = [x for x in think if x[0] != line_end]
            cats = [cat(v) for _, v, _ in later]
            # live (b) keys a value by its text (CodeCheck.steered holds value.strip()): a read equal by value to the old one but not
            # by text would be acted on again
            key_differs = sum(1 for (_, v, _), c in zip(later, cats) if c == 'same old wrong' and v.strip() != old.strip())
            # the box value's literal text (value_repr) after the steered line, in the thinking and in the reply (a substring)
            after_line = (line_end + 1) if (arm == 'act' and line_end is not None) else cut
            vr = str(box['value_repr'])
            think_txt = tok.decode(out[after_line:te if te is not None else len(out)])
            reply_txt = tok.decode(out[te + 1:]) if te is not None else ''
            final = code_value(rec['text'])
            rows.append(dict(
                arm=arm, id=rec['id'], sample=rec['sample'], orig_key=rec['orig_key'], right=bool(rec['right']),
                finish=rec['finish'], form=b['form'], prefix=n_pre, back=b['act']['back'], cut=cut, orig_think=othink,
                at_frac=round(frac, 3), third='early' if frac < 1 / 3 else 'middle' if frac < 2 / 3 else 'late',
                think_after=(te if te is not None else len(out)) - cut, closed=te is not None,
                steered_line=steered_line, later_reads=len(cats), later=dict(Counter(cats)),
                later_positions=[[i - cut, c] for (i, _, _), c in zip(later, cats)],
                last_think=cats[-1] if cats else None,
                reply_box=any(cat(v) == 'box' for _, v, _ in reply), reply_old=any(cat(v) == 'same old wrong' for _, v, _ in reply),
                reply_reads=len(reply), old_key_differs=key_differs, old_info_cut=len(old_info) >= 200,
                old_full_read=bool(on_act), box_literal_think=vr in think_txt, box_literal_reply=vr in reply_txt,
                box_repr_len=len(vr),
                final_read=final is not UNREAD,
                final_box=final is not UNREAD and boxv is not UNREAD and cruxeval_equal(boxv, final),
                final_old=final is not UNREAD and same(old, repr(final)) if final is not UNREAD else False,
            ))
    from tools.igc.trust_gate import program_act_allowed
    gate = Counter()
    for b in bank.values():
        ok, why = program_act_allowed('close', b['question'], b['box']['value_repr'], b['box'])
        gate['allowed' if ok else f'refused: {why}'] += 1
    res = summarize(rows, dict(gate))
    a.out.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')
    print(len(rows), 'rows;', a.out)


if __name__ == '__main__':
    main()
