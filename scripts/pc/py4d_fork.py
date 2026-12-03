"""py4d_fork.py: PY4d's fork test at the end of turn (modules master plan, row PY4d: "the fork test at the end of turn (the reverted
answers cut at their `</think>`)"). Arms `py4a` (smoke_l4.PY4A, --code-check) and `py4d` (smoke_l4.PY4D, --code-check --code-return),
run from a frozen tree (--tree, a clean checkout of the commit the integration gate stamped), the same forks, prompt and seeds.

  bank   CPU, no engine. Every stored answer of a --code-check arm that finished `stop` and whose final reply the act of --code-return
         would send back (code_check.returned_fact: the reply's value by the set's own scorer against the box value by the set's `==`,
         unequal; then the trust gate's `return` on the form program output) is a fork. The prefix is the answer's tokens through its
         last `</think>` (Rollout.answer_start), so the stored reply is not in it and both arms write the reply, and anything after,
         with the same seeds. Each fork carries what its thinking already had: an applied (a) step back, its steered value done, a close
         (the fork record has no event before the cut, so the class and the stop rule read these).
  run    one arm over a bank, through the token channel and tir4b's own stream service with the arm's flags parsed from the frozen
         tree's scripts/colab/smoke_l4.py by tir4b's own parser (so the flags run are the flags reported). Harness instrumentation, not
         MIP: a fork whose thinking had an applied (a) act gets its reader's latch set as the live reader's was at `</think>`
         (`acted`, one check act), so a return re-arms it exactly as live; and every reply a return cuts is kept (`cut/records.json`),
         so the API reader can read the replies software sent back (a return on a reply the reader calls the gold's is a misread).
  read   CPU. The pairs (the same fork and seed in both arms), rule and reader; the stop conditions, set before reading.

Values are compared in code only; the result files hold ids and counts (the bank and the records stay in the work folder: they hold
the question, the gold and the text). 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer."""
import argparse
import hashlib
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# py4e / py4de (PY4e, ruling 15): py4a / py4d with --code-ban, on the same bank (the step backs of the stored thinking seeded)
ARM_SETS = {'py4a': 'PY4A', 'py4d': 'PY4D', 'py4e': 'PY4E', 'py4de': 'PY4DE'}
# the flags of tir4b's parser these two arms may set; any other flag smoke_l4 adds stops the runner (the Arm below would not carry it)
KNOWN = {'channel', 'stream_detect', 'unified_detect', 'loop_onset', 'sandbox_gate', 'exact_score', 'code_check', 'code_return', 'code_ban'}


def use_tree(tree):
    """Put the frozen tree first on the import path and check that tools.igc comes from it (a stale import from the repository would
    run other code under the frozen tree's name)."""
    tree = Path(tree).resolve()
    if str(tree) not in sys.path:
        sys.path.insert(0, str(tree))
    from tools.igc import tir4b
    got = Path(tir4b.__file__).resolve()
    if tree not in got.parents:
        raise SystemExit(f'tools.igc.tir4b comes from {got}, not from the tree {tree}')
    return got


def _events_of(rec):
    from tools.igc import code_check as CC
    ev = rec.get('events') or ()
    step = any(e.get('kind') == CC.KIND and e.get('applied') for e in ev)
    steer = any(e.get('kind') == 'steered value' and e.get('what') == CC.KIND and e.get('done') for e in ev)
    close = any(e.get('kind') == 'verified candidate close' and e.get('route') == CC.FORM for e in ev)
    return step, steer, close


def step_backs(rec):
    """The applied step backs of the stored thinking (kind, code_check, stated): the values proved false that the cut text no longer
    holds, which --code-ban reads from the events (the fork row carries no event before the cut; build_fork seeds them)."""
    from tools.igc import code_check as CC
    return [dict(kind=CC.KIND, code_check=e.get('code_check'), stated=e.get('stated')) for e in rec.get('events') or ()
            if e.get('kind') == CC.KIND and e.get('applied') and e.get('stated') is not None]


def category(step, steer, close):
    if close:
        return 'closed on the box value'
    if step and steer:
        return 'reverted after a step back (box value steered)'
    if step:
        return 'step back, steer not done'
    return 'never touched by (a)'


def fork_of(answer, rec, row, box, think_close, tok=None):
    """The fork row of one stored answer, or (None, why). `answer`: ids.jsonl's line (prompt_ids, out_ids, spans); `rec` its record."""
    from tools.igc import code_check as CC
    from tools.igc import trust_gate
    if rec.get('finish') != 'stop':
        return None, f"finish {rec.get('finish')}"
    if box is None:
        return None, 'no box record'
    got = CC.returned_fact(rec.get('text') or '', box)
    if got.fact is None:
        return None, f'stands: {got.why}'
    ok, why = trust_gate.program_act_allowed('return', row.get('question') or '', got.stated, box)
    if not ok:
        return None, f'gate refused: {why}'
    out = list(answer['out_ids'])
    cut = max((j for j, t in enumerate(out) if t == think_close), default=-1)
    if cut < 0:
        return None, 'no </think>'
    prefix = out[:cut + 1]
    if think_close in out[cut + 1:] or not out[cut + 1:]:
        raise ValueError(f"{rec['id']}#{rec.get('sample', 0)}: the reply is empty or holds another </think>")
    if tok is not None:
        text = tok.decode(prefix)
        if not text.endswith('</think>') or tok.decode(out) != rec['text']:
            raise ValueError(f"{rec['id']}#{rec.get('sample', 0)}: the prefix does not end at </think>, or the ids do not decode to the text")
    step, steer, close = _events_of(rec)
    return dict(
        id=row['id'], sample=int(rec.get('sample', 0)), suite=row.get('suite'), question=row['question'], answer=row['answer'],
        prompt_ids=list(answer['prompt_ids']), prefix_ids=prefix,
        prefix_spans=[list(sp) for sp in (answer.get('spans') or []) if sp[1] <= len(prefix)],
        box=box, orig_right=bool(rec.get('right')), orig_finish=rec.get('finish'), orig_tokens=rec.get('tokens'),
        prefix_tokens=len(prefix), reply_tokens=len(out) - len(prefix), prefix_acted=bool(step or close),
        prefix_steer_done=bool(steer), prefix_closed=bool(close), category=category(step, steer, close),
        prefix_step_backs=step_backs(rec),
        fork_kind='code_reply'), 'fork'


def build_bank(arm_dirs, rows, box, think_close, tok=None):
    forks, why = [], Counter()
    for d in arm_dirs:
        recs = {(x['id'], int(x.get('sample', 0))): x for x in json.loads((Path(d) / 'records.json').read_text(encoding='utf-8'))}
        for line in (Path(d) / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            a = json.loads(line)
            rec = recs[(a['id'], int(a.get('sample', 0)))]
            f, w = fork_of(a, rec, rows[a['id']], box.get(a['id']), think_close, tok)
            why[w + (', ended right' if rec.get('right') else ', ended wrong')] += 1
            if f is not None:
                f['chunk'] = Path(d).parent.name
                forks.append(f)
    return forks, why


def bank_summary(forks, why):
    q = lambda sel: len({f['id'] for f in sel})   # noqa: E731
    cats = sorted({f['category'] for f in forks})
    return dict(
        forks=len(forks), questions=q(forks), orig_right=sum(f['orig_right'] for f in forks),
        by_category={c: dict(answers=sum(f['category'] == c for f in forks), questions=q([f for f in forks if f['category'] == c]))
                     for c in cats},
        by_chunk=dict(Counter(f['chunk'] for f in forks)), every_answer=dict(why),
        reply_tokens=sum(f['reply_tokens'] for f in forks), prefix_tokens=sum(f['prefix_tokens'] for f in forks),
        ids=sorted(f"{f['id']}#{f['sample']}" for f in forks))


def cmd_bank(a):
    use_tree(a.tree)
    from transformers import AutoTokenizer
    from tools.igc.tir4b import Ids
    tok = AutoTokenizer.from_pretrained(a.model)
    ids = Ids(tok, [tok.eos_token_id])
    rows = {}
    for p in a.rows:
        for line in Path(p).read_text(encoding='utf-8').splitlines():
            if line.strip():
                r = json.loads(line)
                rows[r['id']] = r
    box = json.loads(Path(a.box).read_text(encoding='utf-8'))
    forks, why = build_bank(a.arm_dirs, rows, box, ids.think_close, tok)
    if a.only:
        keep = set(a.only)
        forks = [f for f in forks if f"{f['id']}#{f['sample']}" in keep]
        missing = keep - {f"{f['id']}#{f['sample']}" for f in forks}
        if missing:
            raise SystemExit(f'--only: not forks: {sorted(missing)}')
    for k in a.must or ():
        if k not in {f"{f['id']}#{f['sample']}" for f in forks}:
            raise SystemExit(f'--must: {k} is not in the bank')
    for k in a.must_not or ():
        if k in {f"{f['id']}#{f['sample']}" for f in forks}:
            raise SystemExit(f'--must-not: {k} is in the bank')
    Path(a.bank).write_text(''.join(json.dumps(f, ensure_ascii=False) + '\n' for f in forks), encoding='utf-8')
    s = bank_summary(forks, why)
    if a.out:
        Path(a.out).write_text(json.dumps(dict(plan='modules master plan PY4d, the fork test at the end of turn: the bank',
                                               script='scripts/pc/py4d_fork.py bank', records=[str(d) for d in a.arm_dirs], **s),
                                          indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in s.items() if k != 'ids'}, indent=1))


# ---- run ----------------------------------------------------------------------------------------------------------------------------

def arm_args(tree, arm, model, server, out, channel_port, live, samples):
    """tir4b's own parse of the arm's flags (smoke_l4 of the frozen tree), and the flags themselves."""
    import importlib.util
    from tools.igc import tir4b as T
    spec = importlib.util.spec_from_file_location('smoke_l4_frozen', str(Path(tree) / 'scripts' / 'colab' / 'smoke_l4.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    flags = getattr(m, ARM_SETS[arm]).split()
    base = ['run', '--model', str(model), '--server', str(server), '--rows', 'bank', '--out', str(out), '--samples', str(samples),
            '--seed', '1', '--live', str(live), '--channel-port', str(channel_port)]
    args = T.parser().parse_args(base + flags)
    plain = vars(T.parser().parse_args(base))
    differ = {k for k, v in vars(args).items() if plain.get(k) != v}
    if differ - KNOWN:
        raise SystemExit(f'{ARM_SETS[arm]} sets {sorted(differ - KNOWN)}: not carried by this runner')
    want_return, want_ban = arm in ('py4d', 'py4de'), arm in ('py4e', 'py4de')
    if bool(args.code_return) != want_return or bool(getattr(args, 'code_ban', False)) != want_ban or not args.code_check:
        raise SystemExit(f'{ARM_SETS[arm]} is not the arm {arm}')
    return args, flags, sorted(differ)


def make_arm(args):
    from tools.igc import tir4b as T
    return T.Arm(trust=args.trust_line, inline_style=args.inline_style, channel=args.channel, code_check=args.code_check,
                 code_return=args.code_return,
                 # only when set: a frozen tree from before PY4e has no such argument, and its arms never set it
                 **(dict(code_ban=True) if getattr(args, 'code_ban', False) else {}))


def latch_seeded():
    """Harness instrumentation: the reader of a fork whose thinking had an applied (a) act starts latched, as the live reader was at
    `</think>` (one check act), so a return re-arms it as live (CodeCheck.reopened). Patched on the module stream_service calls."""
    from tools.igc import code_check as CC
    if getattr(CC.for_rollout, '_py4d_fork', False):
        return
    orig = CC.for_rollout

    def for_rollout(rollout, *a, **kw):
        det = orig(rollout, *a, **kw)
        if getattr(rollout, '_prefix_acted', False) and det.check:
            det.acted = True
            det.check_acts = 1
            det.reader_counts['fork: latched as at </think> (an (a) act in the thinking)'] += 1
        return det
    for_rollout._py4d_fork = True
    CC.for_rollout = for_rollout


def fork_rollout_class():
    from tools.igc import tir4b as T

    class ForkRollout(T.Rollout):
        """A Rollout that keeps each reply a return cuts (instrumentation; the return itself is tir4b's)."""
        def return_false_code(self):
            before = self.text()
            sent = super().return_false_code()
            if sent:
                self.cut_replies.append('</think>' + before.rsplit('</think>', 1)[1])
            return sent
    return ForkRollout


def seed_step_backs(rows, work):
    """--code-ban arms on a bank built before `prefix_step_backs` (2026-12-04): each row's step backs read from its original record
    (`work`/<chunk>/py4a/records.json, the bank's chunk, id and sample). A row with neither stops the run (the ban would miss them)."""
    missing = [r for r in rows if 'prefix_step_backs' not in r]
    if not missing:
        return rows
    if not work:
        raise SystemExit(f'{len(missing)} bank rows carry no prefix_step_backs: give --work (the folder of the original records)')
    cache = {}
    for r in missing:
        p = Path(work) / r['chunk'] / 'py4a' / 'records.json'
        if p not in cache:
            cache[p] = {(x['id'], int(x.get('sample', 0))): x for x in json.loads(p.read_text(encoding='utf-8'))}
        r['prefix_step_backs'] = step_backs(cache[p][(r['id'], int(r['sample']))])
    return rows


def build_fork(row, sample, seed, arm, ids, tok, cls):
    r = cls(row, sample, list(row['prompt_ids']), arm, ids, tok, seed, thinking=True)
    prefix = list(row['prefix_ids'])
    if not prefix or prefix[-1] != ids.think_close:
        raise ValueError(f"{row['id']}#{row['sample']}: the prefix does not end at </think>")
    n = len(prefix)
    r.out = prefix
    r.spans = [list(sp) for sp in row.get('prefix_spans') or [] if sp[1] <= n]
    r.thought = r.quote_scan = r.checked = r.factor_scan = n
    r.phase = 'answer'
    r.loop_floor = n
    r.cut_replies = []
    r._prefix_acted = bool(row.get('prefix_acted'))
    r.code_ban_seed = list(row.get('prefix_step_backs') or ())   # --code-ban (PY4e): the step backs before the cut, as events
    r._fork_prefix_len = n
    r._fork_row = row
    return r


def _sha(text):
    return hashlib.sha256((text or '').encode('utf-8')).hexdigest()[:16]


def fork_record(r, arm_name):
    from tools.igc.select_rows import right
    from tools.igc.suite_score import reply
    rec = r.record(right)
    row = r._fork_row
    first = r.cut_replies[0] if r.cut_replies else ('</think>' + rec['text'].rsplit('</think>', 1)[1] if '</think>' in rec['text'] else '')
    rec.update(orig_key=f"{row['id']}#{row['sample']}", fork_kind='code_reply', fork_arm=arm_name, fork_sample=row['sample'],
               fork_k=getattr(r, '_fork_k', None), fork_prefix_tokens=r._fork_prefix_len,
               continuation_tokens=len(r.out) - r._fork_prefix_len, orig_right=row.get('orig_right'), category=row.get('category'),
               prefix_acted=row.get('prefix_acted'), prefix_steer_done=row.get('prefix_steer_done'), returns=len(r.cut_replies),
               first_reply_sha=_sha(reply(first)))
    return rec


def segments(rec):
    """Check acts of (a) per conclusion: the thinking before the fork (from the bank), then each return; and the returns."""
    from tools.igc import code_check as CC
    segs, n = [1 if rec.get('prefix_acted') else 0], 0
    for e in rec.get('events') or ():
        if e.get('kind') == 'code answer returned':
            segs.append(0)
            n += 1
        elif (e.get('kind') == CC.KIND and e.get('applied') and e.get('code_check') == 'check') or \
                (e.get('kind') == 'verified candidate close' and e.get('route') == CC.FORM):
            segs[-1] += 1
    return segs, n


def cmd_run(a):
    where = use_tree(a.tree)
    from transformers import AutoTokenizer, GenerationConfig
    from tools.igc import code_check as CC, fork_probe, tir4b as T
    rows = [json.loads(ln) for ln in Path(a.bank).read_text(encoding='utf-8').splitlines() if ln.strip()]
    args, flags, differ = arm_args(a.tree, a.arm, a.model, a.server, a.out, a.channel_port, a.live, a.samples)
    if getattr(args, 'code_ban', False):
        seed_step_backs(rows, getattr(a, 'work', None))
    plan = dict(arm=a.arm, flags=' '.join(flags), parsed_differ=differ, tree=str(Path(a.tree).resolve()), tir4b=str(where),
                bank=str(a.bank), forks=len(rows), questions=len({r['id'] for r in rows}), samples=a.samples,
                answers=len(rows) * a.samples, live=a.live, server=a.server, channel_port=a.channel_port, out=str(a.out))
    if a.dry:
        print('DRY', json.dumps(plan))
        return plan
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    tok = AutoTokenizer.from_pretrained(a.model)
    ids = T.Ids(tok, T.eos_ids(a.model, tok, GenerationConfig))
    if not ids.same_lines:
        raise SystemExit(f'line ends {sorted(ids.lines)} do not match expected {{198, 271}}')
    arm = make_arm(args)
    arm.code_box = {r['id']: r['box'] for r in rows}
    latch_seeded()
    cls = fork_rollout_class()
    rollouts = []
    for row in rows:
        for k in range(a.samples):
            n = int(row['sample']) * a.samples + k
            r = build_fork(row, n, T.seed_of(1, row['id'], n), arm, ids, tok, cls)
            r._fork_k = k
            rollouts.append(r)
    (out / 'arm.json').write_text(json.dumps(dict(plan, context=T.CONTEXT, sampling=T.SAMPLING, think_close=ids.think_close,
                                                  args=vars(args)), default=str), encoding='utf-8')
    service, extra = T.open_channel(args, tok, ids, key=lambda r: f"{r.row['id']}#{r.sample}")
    T.stream_service(args, service, ids, tok)
    began = time.monotonic()
    written = [0, 0.0]

    def save(last=False):
        done = [r for r in rollouts if r.finish]
        if len(done) == written[0] or (not last and time.monotonic() - written[1] < 30):
            return
        written[0], written[1] = len(done), time.monotonic()
        records = [fork_record(r, a.arm) for r in done]
        (out / 'records.json').write_text(json.dumps(records, ensure_ascii=False), encoding='utf-8')
        with open(out / 'ids.jsonl', 'w', encoding='utf-8') as f:
            for r in done:
                f.write(json.dumps(dict(id=r.row['id'], sample=r.sample, prompt_ids=r.prompt, out_ids=r.out, spans=r.spans)) + '\n')
        print(f'{len(done)}/{len(rollouts)} done, {sum(x["right"] for x in records)} right, {round(time.monotonic() - began)} s', flush=True)

    try:
        T.drive_http(fork_probe._make_http_post(a.server), tok, ids, rollouts, lambda: None, live_most=a.live, on_round=save,
                     extra=extra)
    finally:
        stats = service.stats()
        service.stop()
    save(last=True)
    records = [fork_record(r, a.arm) for r in rollouts]
    from tools.igc.select_rows import right
    cut = []
    for r in rollouts:
        for j, text in enumerate(r.cut_replies):
            c = dict(id=r.row['id'], suite=r.row.get('suite'), answer=r.row['answer'], sample=f'{r.sample}r{j + 1}', text=text,
                     finish='returned', tokens=len(tok.encode(text, add_special_tokens=False)))
            c['right'] = right(r.row, text)
            cut.append(c)
    (out / 'cut').mkdir(exist_ok=True)
    (out / 'cut' / 'records.json').write_text(json.dumps(cut, ensure_ascii=False), encoding='utf-8')
    segs = [segments(x) for x in records]
    box = {row['id']: row['box'] for row in rows}
    report = dict(
        arm=a.arm, forks=len(rows), samples=a.samples, answers=len(records), right=sum(x['right'] for x in records),
        tokens=sum(x['tokens'] for x in records), continuation_tokens=sum(x['continuation_tokens'] for x in records),
        seconds=round(time.monotonic() - began, 1), finish=dict(Counter(x['finish'] for x in records)),
        returns=dict(Counter(n for _, n in segs)), cut_replies=len(cut),
        check_acts_per_conclusion=dict(Counter(max(s) for s, _ in segs)),
        answer_class=dict(Counter(x.get('answer_class') for x in records)),
        touches=CC.audit(records, box), channel=stats)
    (out / 'report.json').write_text(json.dumps(report, default=str), encoding='utf-8')
    print('REPORT', json.dumps({k: v for k, v in report.items() if k != 'channel'}, default=str), flush=True)
    return report


# ---- read ---------------------------------------------------------------------------------------------------------------------------

def _verdicts(d):
    p = Path(d) / 'verdicts.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}


def _key(rec):
    return f"{rec['id']}#{rec['sample']}"


def sign_p(wins, losses):
    """One-sided sign test: P(X >= wins) for X ~ Bin(wins + losses, 1/2)."""
    from math import comb
    n = wins + losses
    return 1.0 if n == 0 else sum(comb(n, k) for k in range(wins, n + 1)) / 2 ** n


def fork_class(rec):
    """The class of a fork's answer (AGENTS.md "Three classes"): guided by software when a box value was steered and finished in the
    thinking, before the cut (the bank's prefix_steer_done: the fork record holds no event before the cut) or after it; else the
    model's own (a return line carries no value). Nothing here writes a final answer."""
    from tools.igc import code_check as CC
    steered = rec.get('prefix_steer_done') or any(e.get('kind') == 'steered value' and e.get('what') == CC.KIND and e.get('done')
                                                  for e in rec.get('events') or ())
    return 'guided_by_software' if steered else 'model_own'


def missing(recs_a, va, cut, vc, recs_d=(), vd=None):
    """Records with a reply (`</think>` and text after it: the API reader reads only those) and no verdict yet."""
    has = lambda x: '</think>' in (x.get('text') or '')   # noqa: E731
    return dict(py4a=sum(has(x) and _key(x) not in va for x in recs_a), py4d=sum(has(x) and _key(x) not in (vd or {}) for x in recs_d),
                cut=sum(_key(c) not in vc for c in cut))


def cmd_missing(a):
    """The count of records in one arm folder with a reply and no verdict (the launcher reruns the reader while it is not 0)."""
    recs = json.loads((Path(a.dir) / 'records.json').read_text(encoding='utf-8'))
    print(missing(recs, _verdicts(a.dir), [], {})['py4a'])


RETURNED = 'code answer returned'
REARMED = 're-armed: one check act after a return'


def _is_check_act(e):
    """The predicates of segments(): (a)'s applied step back, or its close on the form program output."""
    from tools.igc import code_check as CC
    if e.get('kind') == CC.KIND and e.get('applied') and e.get('code_check') == 'check':
        return 'step back'
    if e.get('kind') == 'verified candidate close' and e.get('route') == CC.FORM:
        return 'close'
    return None


def _stated_in(text, question):
    """The output values the frozen tree's own reader (code_check.stated) reads on the lines of `text`, outside fences, with the
    paragraph's last call as CodeCheck.line keeps it. Nothing is executed."""
    from tools.igc import code_check as CC
    prog = CC.program_of(question)
    if prog is None:
        return []
    words, examples = CC.slot_words(question), CC.example_outputs(question)
    fence, last, out = False, None, []
    for line in text.split('\n'):
        fenced = fence or line.lstrip().startswith('```')
        if line.count('```') % 2 == 1:
            fence = not fence
        before, calls = last, CC.calls_in(line)
        if calls:
            last = calls[-1][1]
        if not line.strip():
            last = None
        if fenced:
            continue
        value = CC.stated(line, prog[1], last_call=before, slot_words=words, examples=examples)[0]
        if value is not None:
            out.append(value)
    return out


def _next_reply(text, prev, box):
    """The value of a reply (`</think>` and the text after it) by the set's own scorer (code_check.returned_fact): the box value,
    the same false value as `prev` (the value the return sent back, the set's `==`), another false value, or no readable value."""
    from tools.igc import code_check as CC
    got = CC.returned_fact(text, box)
    if got.why == 'equal':
        return 'the box value'
    if got.stated is None:
        return 'no readable value' if got.why != 'no usable box value' else 'no usable box value'
    v = CC._value(got.stated)
    if v is CC.UNREAD:
        return 'no readable value'
    bv = CC.box_value(box)
    if bv is not CC.UNREAD and CC.cruxeval_equal(bv, v):
        return 'the box value'
    if prev is not CC.UNREAD and CC.cruxeval_equal(prev, v):
        return 'the same false value'
    return 'another false value'


def per_return(rec, cut, box, question):
    """One dict per return event of a py4d record: `stated` (the reopened thinking, from after the return line to the next return
    line or the last `</think>`: a check act on a stated output, else the frozen reader's read of an output, the box value or
    another, else none), `check_act` (the (a) act between this return and the next: close, step back, none), `next_reply` (the reply
    after it: cut reply r<j+2>, or the final reply; stuck when the answer did not close again). `cut`: cut records by id#sample."""
    from tools.igc import code_check as CC
    ev = list(rec.get('events') or ())
    at = [n for n, e in enumerate(ev) if e.get('kind') == RETURNED]
    if not at:
        return []
    text = rec.get('text') or ''
    key = _key(rec)
    # where each return line stands in the text, in order (the event's fact, as cut to 300 characters)
    pos, start = [], 0
    for n in at:
        fact = str(ev[n].get('fact') or '')
        p = text.find(fact, start) if fact else -1
        pos.append(p)
        if p >= 0:
            start = p + len(fact)
    close = text.rfind('</think>')
    bv = CC.box_value(box)
    out = []
    for j, n in enumerate(at):
        end_ev = at[j + 1] if j + 1 < len(at) else len(ev)
        acts = [a for a in (_is_check_act(e) for e in ev[n + 1:end_ev]) if a]
        # (a): the reopened thinking
        stated = 'none read'
        if acts:
            stated = 'acted on'
        elif pos[j] >= 0:
            s = text.find('\n', pos[j])
            s = len(text) if s < 0 else s
            e = pos[j + 1] if j + 1 < len(pos) and pos[j + 1] >= 0 else (close if close > s else len(text))
            vals = _stated_in(text[s:e], question)
            if vals:
                v = CC._value(vals[-1])
                stated = 'read: the box value' if bv is not CC.UNREAD and v is not CC.UNREAD and CC.cruxeval_equal(bv, v) \
                    else 'read: another value'
        else:
            stated = 'return line not found in the text'
        # (c): the value sent back is the reply this return cut (r<j+1>); the next reply is r<j+2> or the final one
        sent = cut.get(f'{key}r{j + 1}')
        prev = CC.UNREAD
        if sent is not None:
            g = CC.returned_fact(sent.get('text') or '', box)
            prev = CC._value(g.stated) if g.stated is not None else CC.UNREAD
        if prev is CC.UNREAD and ev[n].get('stated'):
            prev = CC._value(str(ev[n]['stated']))
        nxt = cut.get(f'{key}r{j + 2}')
        if nxt is not None:
            reply = _next_reply(nxt.get('text') or '', prev, box)
        elif j + 1 < len(at):
            reply = 'cut reply missing'
        elif rec.get('finish') != 'stop' or close < max(pos[j], 0):
            reply = 'stuck (no reply)'
        else:
            reply = _next_reply(text[close:], prev, box)
        out.append(dict(key=key, id=rec['id'], category=rec.get('category'), stated=stated,
                        check_act=acts[0] if acts else 'none', check_acts=len(acts), next_reply=reply))
    return out


def returns_read(recs, cut, box, question):
    """per_return over the py4d records, counted as returns with their distinct questions, in all and by the record's category
    (the bank's fork kind: reverted after a step back, never touched by (a), ...). Ids and counts only."""
    rows = [g for x in recs for g in per_return(x, cut, box.get(x['id']), question.get(x['id']) or '')]

    def agg(sel):
        def by(field):
            return {k: dict(returns=sum(g[field] == k for g in sel), questions=len({g['id'] for g in sel if g[field] == k}))
                    for k in sorted({g[field] for g in sel})}
        return dict(returns=len(sel), answers=len({g['key'] for g in sel}), questions=len({g['id'] for g in sel}),
                    stated=by('stated'), check_act=by('check_act'), next_reply=by('next_reply'),
                    more_than_one_act=sum(g['check_acts'] > 1 for g in sel))
    return dict(all=agg(rows), by_category={c: agg([g for g in rows if g['category'] == c]) for c in sorted({g['category'] or ''
                                                                                                             for g in rows})})


def rearmed(recs):
    """The re-armed count as the reader recorded it (CodeCheck.reader_counts, if a record carries them), never inferred."""
    found, n = 0, 0
    for x in recs:
        for c in (x.get('code_reader_counts'), x.get('reader_counts'), *((x.get('detect') or {}).values())):
            if isinstance(c, dict) and (REARMED in c or 'returns seen' in c):
                found += 1
                n += int(c.get(REARMED, 0))
                break
    if not found:
        return dict(count=None, why='the records hold no CodeCheck reader counts (fork_record does not save them); not inferred')
    return dict(count=n, records_with_counts=found, of=len(recs))


def read(dir_a, dir_d, rows=None):
    """The pairs and the stop conditions, ids and counts only."""
    A = {_key(x): x for x in json.loads((Path(dir_a) / 'records.json').read_text(encoding='utf-8'))}
    D = {_key(x): x for x in json.loads((Path(dir_d) / 'records.json').read_text(encoding='utf-8'))}
    va, vd = _verdicts(dir_a), _verdicts(dir_d)
    cut = json.loads((Path(dir_d) / 'cut' / 'records.json').read_text(encoding='utf-8')) if (Path(dir_d) / 'cut' / 'records.json').exists() else []
    vc = _verdicts(Path(dir_d) / 'cut')
    out = dict(pairs=len(set(A) & set(D)), missing_verdicts=missing(A.values(), va, cut, vc, D.values(), vd))
    for name, ok in (('rule', lambda x, v: bool(x['right'])), ('reader', lambda x, v: (v.get(_key(x)) or {}).get('verdict') == 'same')):
        w = sorted(k for k in set(A) & set(D) if ok(D[k], vd) and not ok(A[k], va))
        l_ = sorted(k for k in set(A) & set(D) if ok(A[k], va) and not ok(D[k], vd))
        out[name] = dict(py4a=sum(ok(x, va) for x in A.values()), py4d=sum(ok(x, vd) for x in D.values()), py4d_only=len(w),
                         py4a_only=len(l_), p=round(sign_p(len(w), len(l_)), 4), py4d_only_ids=w, py4a_only_ids=l_)
    stop = {}
    stop['a return on a reply the reader calls the gold\'s (misread)'] = sorted(_key(c) for c in cut
                                                                               if (vc.get(_key(c)) or {}).get('verdict') == 'same')
    stop['a return on a reply the rule scores right'] = sorted(_key(c) for c in cut if c.get('right'))
    segs = {k: segments(x) for k, x in D.items()}
    stop['more than ROUTE_RETURNS (2) returns'] = sorted(k for k, (s, n) in segs.items() if n > 2)
    stop['more than one check act between two conclusions'] = sorted(k for k, (s, n) in segs.items() if max(s) > 1)
    out['stop'] = stop
    out['right_by_class'] = {n: dict(Counter(fork_class(x) for x in R.values() if x.get('right'))) for n, R in (('py4a', A), ('py4d', D))}
    out['first_reply_identical'] = sum(A[k].get('first_reply_sha') == D[k].get('first_reply_sha') for k in set(A) & set(D))
    out['returns'] = dict(Counter(n for _, n in segs.values()))
    out['returned_answers_right'] = dict(rule=sum(bool(D[k]['right']) for k, (s, n) in segs.items() if n),
                                         reader=sum((vd.get(k) or {}).get('verdict') == 'same' for k, (s, n) in segs.items() if n),
                                         of=sum(1 for s, n in segs.values() if n))
    try:   # an error here must not cost the rest of read.json (the main stage calls this read at its end)
        rows = rows or []
        out['per_return'] = returns_read(list(D.values()), {_key(c): c for c in cut}, {r['id']: r['box'] for r in rows},
                                         {r['id']: r.get('question') or '' for r in rows})
    except Exception as e:   # noqa: BLE001
        out['per_return'] = dict(error=f'{type(e).__name__}: {e}'[:300])
    out['rearmed'] = rearmed(D.values())
    det = Counter()
    for x in D.values():
        for name in ('code return', 'stream code_check'):
            for k, v in ((x.get('detect') or {}).get(name) or {}).items():
                det[f'{name}: {k}'] += v
    out['detect_counts'] = dict(det)
    return out


def cmd_read(a):
    use_tree(a.tree)
    from tools.igc import code_check as CC
    rows = [json.loads(ln) for ln in Path(a.bank).read_text(encoding='utf-8').splitlines() if ln.strip()]
    out = read(a.py4a, a.py4d, rows)
    # a steered value off the box: every touch re-read against the bank's box records (code_check.audit), both arms
    box = {r['id']: r['box'] for r in rows}
    aud = {n: CC.audit(json.loads((Path(d) / 'records.json').read_text(encoding='utf-8')), box) for n, d in (('py4a', a.py4a),
                                                                                                          ('py4d', a.py4d))}
    out['touches'] = aud
    out['stop']['a steered value off the box'] = {n: sum(s[e]['steered_wrong'] for e in ('right', 'wrong')) for n, s in aud.items()}
    Path(a.out).write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in out.items() if k not in ('touches',)}, indent=1))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('bank')
    b.add_argument('--tree', required=True)
    b.add_argument('--model', required=True, help='the tokenizer folder')
    b.add_argument('--arm-dirs', nargs='+', required=True)
    b.add_argument('--rows', nargs='+', required=True)
    b.add_argument('--box', required=True, help='box records by row id (modules-cpu/py4/box.json)')
    b.add_argument('--bank', required=True)
    b.add_argument('--out', help='ids and counts')
    b.add_argument('--only', nargs='*', help='keep these id#sample only (a smoke bank)')
    b.add_argument('--must', nargs='*', help='id#sample that must be in the bank')
    b.add_argument('--must-not', nargs='*', help='id#sample that must not be in the bank')
    r = sub.add_parser('run')
    r.add_argument('--tree', required=True)
    r.add_argument('--model', required=True)
    r.add_argument('--server', required=True)
    r.add_argument('--bank', required=True)
    r.add_argument('--out', required=True)
    r.add_argument('--arm', required=True, choices=sorted(ARM_SETS))
    r.add_argument('--samples', type=int, default=2)
    r.add_argument('--live', type=int, default=6)
    r.add_argument('--channel-port', type=int, default=8105)
    r.add_argument('--dry', action='store_true', help='print what would run and stop')
    r.add_argument('--work', help='--code-ban arms on an older bank: the folder of the original records (<chunk>/py4a/records.json)')
    d = sub.add_parser('read')
    d.add_argument('--tree', required=True)
    d.add_argument('--bank', required=True)
    d.add_argument('--py4a', required=True)
    d.add_argument('--py4d', required=True)
    d.add_argument('--out', required=True)
    m = sub.add_parser('missing')
    m.add_argument('dir')
    a = p.parse_args(argv)
    return dict(bank=cmd_bank, run=cmd_run, read=cmd_read, missing=cmd_missing)[a.cmd](a)


if __name__ == '__main__':
    main()
