"""stack_recheck_rate.py: paper 1's Q11, the re-check word rate of `stack` against control, paired on the same rows and seeds.

Two measures, both on the thinking only (the tokens before the first `</think>`; an answer with no `</think>` is all thinking):

1. Re-check words, token by token, with tir4b's own rule (tools/igc/tir4b.py: RECHECK_WORDS, and the token set built at line 286:
   a token whose decoded text, stripped, lower-cased and stripped of `.,:!` at the end, is in the list; the NoWait / CGRS list that
   `--suppress-recheck` would have held down). Per answer and per 1,000 thinking tokens. Tokens MIP itself put into the stream (the
   spans of `steered value` events, `at` .. `at + len(kinds)`) are excluded, and how many list words fell inside them is counted
   (expected 0: the stack's fixed texts hold none, `LOOP_CLOSE`, `ANSWER_CLOSE`, `question_quote.QUOTE`).
   Paired per (stage, id, sample): a one-sided sign test over the pairs where the two differ, and a bootstrap interval of the mean
   difference (stack - control) that resamples questions (the two seeds of a question are not independent).
2. Doubt after a value (scripts/put_reject.py's measure, adapted): a rejection word (put_reject's REJECT pattern) in the 40 tokens
   after a value. Slots: in `stack`, after each value MIP steered at an `=` (`steered value`, what `inline value`, done, not dropped)
   and after the model's own `= <number>` that no steer covers; in control, after the model's own `= <number>`. put_reject.py read
   the control's next 160 characters; here every slot reads the next 40 TOKENS (out_ids), so the two sides use one window. The
   steered spans come from the events (`spans` in ids.jsonl is empty under the channel).

Descriptive only: `stack` differs from control in far more than the steering (closers, the question line, the readers), and it ends
loops that control does not, so the strata by control's finish (right->right first) are the cleaner reading.

    python scripts/pc/stack_recheck_rate.py [--bed ~/mip-work/bed4] [--tok ~/mip-work/q4b-hf] [--json OUT] [--seed 1]

CPU only. Writes ids and counts only: no text.
"""
import argparse
import json
import random
import re
import sys
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE.parent))

from stack_wrong_reread import CROSSTAB, DEV_APART  # noqa: E402,F401
from tools.igc.tir4b import RECHECK_WORDS  # noqa: E402

THINK_CLOSE = 248069   # the arm's think_close (arm.json), the 4B's `</think>`
# scripts/put_reject.py's pattern, unchanged
REJECT = re.compile(r"\bwait\b|\bno,|\bnot right\b|\bincorrect\b|\bmistake\b|\bwrong\b|\bactually\b|"
                    r"let me (?:re-?compute|re-?check|recalculate|double)", re.I)
EQ_VALUE = re.compile(r'=\s*-?\d[\d,]*(?:\.\d+)?')
WINDOW = 40   # put_reject.py's 40 tokens


def load(bed, sub):
    d = bed / sub
    recs = {(x['id'], x.get('sample', 0)): x for x in json.loads((d / 'records.json').read_text(encoding='utf-8'))}
    out = {}
    for ln in (d / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
        if ln.strip():
            o = json.loads(ln)
            k = (o['id'], o.get('sample', 0))
            if k in recs:
                out[k] = (o['out_ids'], recs[k])
    return out


def steered_spans(rec, out_ids=None, tok=None):
    """(start, end, what, needed) of every steered value whose tokens are still in the stream at `at` .. `at + len(kinds)`: the decoded
    span must spell the event's value (spaces dropped). About 7 % of the events do not line up there (their tokens were cut later by a
    step back, a stream action or a rewind, or `at` counts a stream that was cut); those are not treated as MIP's tokens."""
    sp = []
    for e in rec.get('events') or ():
        if e.get('kind') == 'steered value' and e.get('done', True) and not e.get('dropped') and isinstance(e.get('at'), int):
            a, b = e['at'], e['at'] + len(e.get('kinds') or ())
            if out_ids is not None and tok is not None:
                got, want = tok.decode(out_ids[a:b]).replace(' ', ''), str(e.get('value') or '').replace(' ', '')
                if not want or want not in got:
                    continue
            sp.append((a, b, str(e.get('what') or ''), bool(e.get('needed')), all(k == 'raise' for k in e.get('kinds') or ())))
    return sp


class Reader:
    def __init__(self, tok):
        self.tok = tok
        self.recheck = {i for i in range(len(tok)) if tok.decode([i]).strip().lower().rstrip('.,:!') in RECHECK_WORDS}

    def answer(self, out_ids, rec):
        n = out_ids.index(THINK_CLOSE) if THINK_CLOSE in out_ids else len(out_ids)
        spans = steered_spans(rec, out_ids, self.tok)
        n_ev = sum(1 for e in rec.get('events') or () if e.get('kind') == 'steered value' and e.get('done', True)
                   and not e.get('dropped') and isinstance(e.get('at'), int))
        inside = [False] * n
        for a, b, _w, _nd, _pr in spans:
            for i in range(max(0, a), min(n, b)):
                inside[i] = True
        words = sum(1 for i in range(n) if out_ids[i] in self.recheck and not inside[i])
        in_steer = sum(1 for i in range(n) if out_ids[i] in self.recheck and inside[i])
        # doubt after a value: steered `=` values, then the model's own `= <number>` not covered by a steer
        steered = sorted((b, nd, pr) for a, b, w, nd, pr in spans if w == 'inline value' and b <= n)
        st = [(bool(REJECT.search(self.tok.decode(out_ids[b:min(n, b + WINDOW)]))), nd) for b, nd, _pr in steered]
        pure = [(bool(REJECT.search(self.tok.decode(out_ids[b:min(n, b + WINDOW)]))), pr) for b, _nd, pr in steered]
        pieces, offs, pos = [], [], 0
        for i in range(n):   # char offset -> token index, decoded one token at a time
            s = self.tok.decode([out_ids[i]])
            pieces.append(s)
            offs.append(pos)
            pos += len(s)
        text = ''.join(pieces)
        import bisect
        own = []
        for m in EQ_VALUE.finditer(text):
            t_end = bisect.bisect_left(offs, m.end())   # first token starting at or after the match's end
            t_val = bisect.bisect_right(offs, m.end() - 1) - 1   # the token holding the value's last character
            if any(inside[j] for j in range(max(0, t_val), min(n, t_val + 1))):
                continue
            own.append(bool(REJECT.search(self.tok.decode(out_ids[t_end:min(n, t_end + WINDOW)]))))
        # one slot rule for both arms: `<closed numeric left side> = <number>`, the left side read by the second evaluator (a
        # computation with an operator, no letter); steered when the value's last token lies in a steered span that lines up
        same = []   # (rejection, steered)
        for m in EQ_VALUE.finditer(text):
            lhs = _lhs(text, m.start())
            if lhs is None:
                continue
            t_end = bisect.bisect_left(offs, m.end())
            t_val = bisect.bisect_right(offs, m.end() - 1) - 1
            same.append((bool(REJECT.search(self.tok.decode(out_ids[t_end:min(n, t_end + WINDOW)]))),
                         0 <= t_val < n and inside[t_val]))
        return dict(think=n, words=words, in_steer=in_steer, st_n=len(st), st_rej=sum(r for r, _ in st),
                    stn_n=sum(1 for _, nd in st if nd), stn_rej=sum(1 for r, nd in st if r and nd),
                    stu_n=sum(1 for _, nd in st if not nd), stu_rej=sum(1 for r, nd in st if r and not nd),
                    stp_n=sum(1 for _, pr in pure if pr), stp_rej=sum(1 for r, pr in pure if r and pr),
                    stf_n=sum(1 for _, pr in pure if not pr), stf_rej=sum(1 for r, pr in pure if r and not pr),
                    own_n=len(own), own_rej=sum(own),
                    sls_n=sum(1 for _, st_ in same if st_), sls_rej=sum(1 for r, st_ in same if r and st_),
                    slo_n=sum(1 for _, st_ in same if not st_), slo_rej=sum(1 for r, st_ in same if r and not st_), spans_aligned=len(spans), steer_events=n_ev,
                    qline=any(e.get('kind') == 'steered value' and e.get('what') == 'question line' for e in rec.get('events') or ()))


_LHS = re.compile(r'((?:[\d\s+\-*/^×÷().{}\[\]]|\\(?:times|cdot|div|d?frac|sqrt|left|right))+)$')
_OP = re.compile(r'[+\-*/^×÷]|\\times|\\cdot|\\div|\\frac|\\sqrt')


def _lhs(text, eq_at):
    """The closed numeric left side of the `=` at eq_at, or None: the longest run before the `=` made only of digits, spaces, `+ - * / ^`,
    brackets and braces, and the commands times, cdot, div, frac, sqrt, left, right; it must hold a digit and an operator, and the second
    evaluator must read it (an assignment `x = 5`, a given `Total = 17` or a word before the number is no slot)."""
    from tools.igc.second_eval import evaluate2
    m = _LHS.search(text[max(0, eq_at - 160):eq_at])
    if not m:
        return None
    lhs = m.group(1).strip()
    while lhs and lhs[0] in ')]}':
        lhs = lhs[1:].lstrip()
    if not lhs or not re.search(r'\d', lhs) or not _OP.search(lhs):
        return None
    try:
        evaluate2(lhs)
    except Exception:   # noqa: BLE001 - NotRead, a division by zero, an overflow: no slot
        return None
    return lhs


def state(rec):
    return 'stuck' if rec.get('finish') != 'stop' else ('right' if rec.get('right') else 'stopwrong')


def sign_test(pos, neg):
    """Two-sided exact sign test over the pairs that differ: 2 x P(X <= min(pos, neg)), X ~ Bin(pos + neg, 1/2), capped at 1."""
    n = pos + neg
    if not n:
        return None
    k = min(pos, neg)
    return min(1.0, 2 * sum(comb(n, i) for i in range(0, k + 1)) / 2 ** n)


def boot(pairs, f, rng, reps=4000):
    """95 % interval of f over pairs, resampling questions (cluster bootstrap)."""
    byq = defaultdict(list)
    for p in pairs:
        byq[p['qkey']].append(p)
    qs = list(byq)
    if not qs:
        return None
    vals = []
    for _ in range(reps):
        smp = [p for q in (rng.choice(qs) for _ in qs) for p in byq[q]]
        v = f(smp)
        if v is not None:
            vals.append(v)
    vals.sort()
    return [round(vals[int(0.025 * len(vals))], 3), round(vals[int(0.975 * len(vals)) - 1], 3)] if vals else None


def per1k(ps, side):
    t = sum(p[side]['think'] for p in ps)
    return 1000 * sum(p[side]['words'] for p in ps) / t if t else None


def summarize(ps, rng):
    if not ps:
        return dict(pairs=0)
    d_ans = [p['stack']['words'] - p['control']['words'] for p in ps]
    r = lambda p, s: 1000 * p[s]['words'] / p[s]['think'] if p[s]['think'] else 0.0   # noqa: E731
    d_rate = [r(p, 'stack') - r(p, 'control') for p in ps]
    lower = sum(1 for x in d_rate if x < 0)
    higher = sum(1 for x in d_rate if x > 0)
    out = dict(pairs=len(ps), questions=len({p['qkey'] for p in ps}),
               words_per_answer=dict(stack=round(sum(p['stack']['words'] for p in ps) / len(ps), 2),
                                     control=round(sum(p['control']['words'] for p in ps) / len(ps), 2),
                                     mean_diff=round(sum(d_ans) / len(ps), 2),
                                     ci95_by_question=boot(ps, lambda s: sum(p['stack']['words'] - p['control']['words'] for p in s) / len(s), rng)),
               per_1k_thinking_pooled=dict(stack=round(per1k(ps, 'stack'), 3), control=round(per1k(ps, 'control'), 3),
                                           diff_ci95_by_question=boot(ps, lambda s: (per1k(s, 'stack') or 0) - (per1k(s, 'control') or 0), rng)),
               per_1k_thinking_mean_of_pairs=dict(stack=round(sum(r(p, 'stack') for p in ps) / len(ps), 3),
                                                  control=round(sum(r(p, 'control') for p in ps) / len(ps), 3),
                                                  mean_diff=round(sum(d_rate) / len(ps), 3),
                                                  ci95_by_question=boot(ps, lambda s: sum(r(p, 'stack') - r(p, 'control') for p in s) / len(s), rng)),
               sign_test_rate=dict(stack_lower=lower, stack_higher=higher, ties=len(ps) - lower - higher,
                                   p_two_sided=sign_test(lower, higher), direction='stack higher' if higher > lower else 'stack lower' if lower > higher else 'tie'),
               thinking_tokens_per_answer=dict(stack=round(sum(p['stack']['think'] for p in ps) / len(ps)),
                                               control=round(sum(p['control']['think'] for p in ps) / len(ps))))
    return out


def doubt(ps, rng):
    def rate(s, n, k):
        tn = sum(p[s][n] for p in ps_)
        return None if not tn else sum(p[s][k] for p in ps_) / tn
    ps_ = ps
    res = dict(stack_after_steered=[sum(p['stack']['st_rej'] for p in ps), sum(p['stack']['st_n'] for p in ps)],
               stack_after_steered_needed=[sum(p['stack']['stn_rej'] for p in ps), sum(p['stack']['stn_n'] for p in ps)],
               stack_after_steered_not_needed=[sum(p['stack']['stu_rej'] for p in ps), sum(p['stack']['stu_n'] for p in ps)],
               stack_after_steered_every_token_raised=[sum(p['stack']['stp_rej'] for p in ps), sum(p['stack']['stp_n'] for p in ps)],
               stack_after_steered_some_token_forced=[sum(p['stack']['stf_rej'] for p in ps), sum(p['stack']['stf_n'] for p in ps)],
               same_slot_rule_stack_steered=[sum(p['stack']['sls_rej'] for p in ps), sum(p['stack']['sls_n'] for p in ps)],
               same_slot_rule_stack_own=[sum(p['stack']['slo_rej'] for p in ps), sum(p['stack']['slo_n'] for p in ps)],
               same_slot_rule_control_own=[sum(p['control']['slo_rej'] for p in ps), sum(p['control']['slo_n'] for p in ps)],
               stack_after_own=[sum(p['stack']['own_rej'] for p in ps), sum(p['stack']['own_n'] for p in ps)],
               control_after_own=[sum(p['control']['own_rej'] for p in ps), sum(p['control']['own_n'] for p in ps)])
    for k, (a, b) in list(res.items()):
        res[k] = dict(rejections=a, slots=b, pct=round(100 * a / b, 2) if b else None)

    def diff(s, x, y):
        def f(sm):
            ax = sum(p[x[0]][x[1] + '_rej'] for p in sm); bx = sum(p[x[0]][x[1] + '_n'] for p in sm)
            ay = sum(p[y[0]][y[1] + '_rej'] for p in sm); by = sum(p[y[0]][y[1] + '_n'] for p in sm)
            return 100 * (ax / bx - ay / by) if bx and by else None
        return boot(s, f, rng)
    res['diff_pct_points_ci95_by_question'] = dict(
        stack_steered_minus_control_own=diff(ps, ('stack', 'st'), ('control', 'own')),
        stack_steered_minus_stack_own=diff(ps, ('stack', 'st'), ('stack', 'own')),
        stack_own_minus_control_own=diff(ps, ('stack', 'own'), ('control', 'own')),
        stack_steered_not_needed_minus_stack_own=diff(ps, ('stack', 'stu'), ('stack', 'own')),
        stack_steered_needed_minus_not_needed=diff(ps, ('stack', 'stn'), ('stack', 'stu')),
        same_slot_stack_steered_minus_control_own=diff(ps, ('stack', 'sls'), ('control', 'slo')),
        same_slot_stack_steered_minus_stack_own=diff(ps, ('stack', 'sls'), ('stack', 'slo')),
        same_slot_stack_own_minus_control_own=diff(ps, ('stack', 'slo'), ('control', 'slo')))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bed', default=str(Path.home() / 'mip-work' / 'bed4'))
    ap.add_argument('--tok', default=str(Path.home() / 'mip-work' / 'q4b-hf'))
    ap.add_argument('--json', default='')
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    from tools.igc.stand_in_tokenizer import AutoTokenizer
    rd = Reader(AutoTokenizer.from_pretrained(a.tok))
    bed = Path(a.bed)
    rng = random.Random(a.seed)
    pairs = []
    for stage, (sp, cps) in CROSSTAB.items():
        S = load(bed, sp)
        C = {}
        for cp in cps:
            C.update(load(bed, cp))
        for k in S:
            if k not in C:
                continue
            (so, sr), (co, cr) = S[k], C[k]
            sloop = any(e.get('kind') in ('loop close', 'answer close', 'answer rewind', 'stream action') for e in sr.get('events') or ())
            sa = rd.answer(so, sr)
            pairs.append(dict(sloop=sloop, tchk=(sr.get('thinking_tokens') or 0) - sa['think'], stage=stage, id=k[0], sample=k[1], qkey=f'{stage}|{k[0]}', cstate=state(cr), sstate=state(sr),
                              sclass=sr.get('answer_class'), nudges=sr.get('loop_nudges', 0), stack=sa, control=rd.answer(co, cr)))
        print(stage, sum(1 for p in pairs if p['stage'] == stage), 'pairs', flush=True)
    out = dict(
        what='paper 1 Q11: re-check words in the thinking, stack vs control, paired on the same (stage, id, sample); and doubt words '
             'after a value (put_reject.py measure, 40-token window both sides)',
        build='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (bed 4 comparison stages; control on the same card, rows and seeds); CPU re-read',
        recheck_words=sorted(RECHECK_WORDS), recheck_token_ids=len(rd.recheck),
        list_words_inside_steered_spans=sum(p['stack']['in_steer'] for p in pairs),
        steered_events_lined_up=[sum(p['stack']['spans_aligned'] for p in pairs), sum(p['stack']['steer_events'] for p in pairs)],
        loop_nudges_in_stack_records=sum(p['nudges'] for p in pairs),
        all=summarize(pairs, rng),
        by_control_to_stack_state={k: summarize([p for p in pairs if f"{p['cstate']}->{p['sstate']}" == k], rng)
                                   for k in sorted({f"{p['cstate']}->{p['sstate']}" for p in pairs})},
        neither_looped=summarize([p for p in pairs if p['cstate'] != 'stuck' and not p['sloop']], rng),
        neither_looped_note='control finished (stop) and the stack record holds no loop close, answer close, answer rewind or stream action',
        thinking_length_check_stack={str(k): v for k, v in sorted(Counter(p['tchk'] if abs(p['tchk']) <= 3 else 'other' for p in pairs).items(), key=str)},
        both_finished_stop=summarize([p for p in pairs if p['cstate'] != 'stuck' and p['sstate'] != 'stuck'], rng),
        by_stage={s: summarize([p for p in pairs if p['stage'] == s], rng) for s in CROSSTAB},
        by_question_line_in_stack_answer={k: summarize([p for p in pairs if p['stack']['qline'] == (k == 'with')], rng)
                                          for k in ('with', 'without')},
        both_stop_by_question_line={k: summarize([p for p in pairs if p['cstate'] != 'stuck' and p['sstate'] != 'stuck'
                                                  and p['stack']['qline'] == (k == 'with')], rng) for k in ('with', 'without')},
        by_stack_answer_class={c: summarize([p for p in pairs if p['sclass'] == c], rng) for c in sorted({str(p['sclass']) for p in pairs})},
        doubt_after_value=dict(all=doubt(pairs, rng),
                               neither_looped=doubt([p for p in pairs if p['cstate'] != 'stuck' and not p['sloop']], rng),
                               right_to_right=doubt([p for p in pairs if p['cstate'] == 'right' and p['sstate'] == 'right'], rng)),
    )
    s = json.dumps(out, indent=1, ensure_ascii=False)
    if a.json:
        Path(a.json).write_text(s + '\n', encoding='utf-8')
    print(s)


if __name__ == '__main__':
    main()
