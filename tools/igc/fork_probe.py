"""Paired fork-test probe harness for Stage 3: continue pre-seeded rollouts from exact trigger or </think> prefixes.

Reuses tools.igc.tir4b (Rollout, drive_http, post_waiting, seed_of, Ids) and tools.igc.select_rows.right,
emitting records.json, ids.jsonl, and report.json compatible with tools.igc.answer_check.

Kind `code` (PY4, a fork test at the act): the forks of scripts/pc/py4_fork_bank.py, arms CODE_ARMS (`none`, `act`, and (b)'s
variants `v1`, `v2`, `v3` of ruling 13), every one through the token channel; see the section `kind code` below.

Kind `search` (SE3, ruling 12 of 2026-12-02): the forks of scripts/pc/se3_fork_bank.py, arms SEARCH_ARMS, every one through the token
channel (a llama-server built with the MIP channel, MIP_CHANNEL=127.0.0.1:<--channel-port>); see the section `kind search` below.
"""
import argparse
import inspect
import json
import time
import urllib.request
from collections import Counter
from pathlib import Path

from tools.igc import tir4b
from tools.igc.select_rows import right

_ARM_PARAMS = frozenset(inspect.signature(tir4b.Arm.__init__).parameters) - {'self'}
_WRONG_PATH_KIND = {'check': 'wrong path (check)', 'fact': 'wrong path (fact)', 'sentence': 'wrong path (sentence)'}


def build_arm(base_kw, kind, arm_name, retriever=None):
    """Return a clean tir4b.Arm configured for base or treat of `kind` (`factor_fact`, `answer_rewind`, or `loop_trim`), or for an
    arm of `search` (SEARCH_ARMS: every one through the token channel; `retriever` names the fact arm's source on the arm)."""
    kw = {k: v for k, v in (base_kw or {}).items() if k in _ARM_PARAMS and v is not None}
    kw['channel'] = False
    if kind == 'search':
        # SE3 (ruling 12): the stored answers are control's (first pass F, no flag); the act is applied once at the cut by the fork
        # runner, so no stream detector and no flag of --search-steer's own runs on the fork. The channel carries the steered plans
        kw['channel'] = True
        kw.pop('search_steer', None)
        if arm_name == 'fact':
            kw['search_steer'] = retriever
        return tir4b.Arm(**kw)
    if kind == 'factor_fact':
        kw['factor_fact'] = arm_name == 'treat'
        kw['answer_rewind'] = 0
        kw['loop_trim'] = False
    elif kind == 'answer_rewind':
        kw['answer_close'] = True
        kw['answer_rewind'] = 2 if arm_name == 'treat' else 0
        kw['loop_trim'] = False
    elif kind == 'loop_trim':
        kw['loop_close'] = True
        kw['answer_close'] = True
        kw['answer_rewind'] = 0
        kw['loop_trim'] = arm_name == 'treat'
    elif kind in ('verified_close', 'wrong_path'):
        # the fork bank of 2026-11-26 (B, C): the act is applied once at the cut as text (no channel on the fork VM, as stage 3);
        # the rest of the answer runs under the stored arm's own flags with the loop close and the answer close, in every arm
        kw['loop_close'] = True
        kw['answer_close'] = True
        for k in ('verified_candidate_close', 'wrong_path', 'sandbox_open', 'closed_equation', 'algorithm_track', 'closing_line'):
            kw.pop(k, None)
    else:
        raise ValueError(f'unknown fork kind: {kind}')
    return tir4b.Arm(**kw)


def arm_flags(arm):
    """The Arm's settings that differ from a default tir4b.Arm(), read from the built Arm itself (so arm.json shows what reached it,
    a bank's `arm_kw` included, not what the bank asked for)."""
    plain = tir4b.Arm()
    return {k: getattr(arm, k) for k in sorted(_ARM_PARAMS) if getattr(arm, k) != getattr(plain, k)}


def row_allowed(row):
    """(True, form) when every act arm of the fork row may act under the trust gate (the same questions build_rollout asks: B's
    `close` and `write` on the bare value, C's `wrong_path` on the line's form or the candidate); (True, '') for a kind with no act
    of the gate; (False, why) otherwise. The bank (scripts/pc/fork_bank_1126.py) and the session's upload check
    (scripts/pc/session3_uploads.check_forks) list no row this refuses (round 4, J2)."""
    from tools.igc import trust_gate
    kind, act, q = row.get('fork_kind') or row.get('kind'), row.get('act') or {}, row.get('question') or ''
    if kind == 'verified_close':
        value = trust_gate.written_value(act.get('value', ''))
        for a in ('close', 'write'):
            ok, why = trust_gate.act_allowed(a, q, value)
            if not ok:
                return False, f'{a}: {why}'
        return True, why
    if kind == 'wrong_path':
        if 'unit' in act:
            return trust_gate.act_allowed('wrong_path', q, str(act['unit']), line_form='closed line decomposition')
        return trust_gate.act_allowed('wrong_path', q, str(act.get('value') or ''))
    return True, ''


def build_rollout(row, sample, seed, arm_name, kind, ids, tok):
    """Construct a pre-seeded Rollout at the fork prefix for `arm_name` in {'base', 'treat'}. Kind `search`: build_search_rollout."""
    if kind == 'search':
        raise ValueError('kind search: build_search_rollout (the fact and the retriever are decided once for every arm)')
    arm = build_arm(row.get('arm_kw'), kind, arm_name)
    r = tir4b.Rollout(row, sample, list(row['prompt_ids']), arm, ids, tok, seed, thinking=True)
    if kind == 'loop_trim' and arm_name == 'treat':
        prefix_ids = list(row['treat_prefix_ids'])
        raw_spans = row.get('treat_prefix_spans', [])
    else:
        prefix_ids = list(row['prefix_ids'])
        raw_spans = row.get('prefix_spans', [])
    n_pre = len(prefix_ids)
    r.out = prefix_ids
    r.spans = [list(sp) for sp in raw_spans if sp[0] < n_pre]
    r.thought = n_pre
    r.quote_scan = n_pre
    r.checked = n_pre
    r.factor_scan = n_pre
    if kind == 'factor_fact':
        if arm_name == 'treat':
            r.inject(f"{row['fact']}\n", 'factor fact')
            r.factored_nums.add(int(row['num']))
            r.factor_scan = len(r.out)
            r.checked = len(r.out)
            r.quote_scan = len(r.out)
    elif kind in ('answer_rewind', 'loop_trim'):
        r.phase = 'answer'
        r.loop_floor = n_pre
    elif kind == 'verified_close':
        # B: the prefix ends after the line where the stated candidate was checked true and the whole answer; treat closes the
        # thinking there (the act writes no value), base thinks on. Every act goes through the live chokepoint (round 4, J2):
        # Rollout.gate asks trust_gate.act_allowed(act, question, value) and licenses the put; a refused act raises ValueError (the bank lists only rows
        # the gate allows: scripts/pc/fork_bank_1126.py)
        r.loop_floor = n_pre
        if arm_name in ('treat', 'write'):
            from tools.igc.trust_gate import written_value
            value = written_value((row.get('act') or {}).get('value', ''))   # the bare value: boxed once by the write (J2)
            if not r.gate('close', 'verified candidate close', value):
                raise ValueError(f'fork {arm_name} refused by the trust gate: {r.events[-1].get("why")}')
            text = tok.decode(prefix_ids[-3:]) if prefix_ids else ''
            r.inject(tir4b.CLOSE if text.endswith('\n') else tir4b.LOOP_CLOSE, 'verified candidate close')
            r.events[-1].update(value=value)
            r.phase = 'answer'
            if arm_name == 'write':
                # --system-route (b), the developer 2026-11-26: the verified value is written as the final answer as the model wrote
                # it, by the live route's own path (the gate's `write`, the second evaluator on every check, then write_final)
                checks = r.verified_write_checks(value)
                if checks is None or not all(r.final_write_ok('system route (b)', e, v, how, candidate=value) for e, v, how in checks):
                    raise ValueError(f'fork write refused by the trust gate or the second evaluator: {r.events[-1:]}')
                r.write_final(f'The final answer is $\\boxed{{{value}}}$.', 'verified close', value=value,
                              sub='model_verified_value', via='route')
    elif kind == 'wrong_path':
        # C: the prefix ends at the start of the false line; fact / reason put the fact line (and the fixed sentence) there, base
        # lets the model write on (it may write the false line again). The step back is an act: through the chokepoint (J2)
        r.loop_floor = n_pre
        if arm_name in ('check', 'fact', 'sentence'):
            from tools.igc.candidate_check import WRONG_PATH_SENTENCE
            act = row.get('act') or {}
            what = _WRONG_PATH_KIND[arm_name]
            ok = (r.gate('wrong_path', what, str(act['unit']), line_form='closed line decomposition') if 'unit' in act else
                  r.gate('wrong_path', what, str(act.get('value') or '')))
            if not ok:
                raise ValueError(f'fork {arm_name} refused by the trust gate: {r.events[-1].get("why")}')
            line = (act['check'] if arm_name == 'check' else
                    act['fact'] + ('\n' + WRONG_PATH_SENTENCE if arm_name == 'sentence' else '') + '\n')
            r.inject(line, what)
            r.checked = r.quote_scan = r.factor_scan = len(r.out)
    r._fork_prefix_len = n_pre
    r._fork_row = row
    return r


def fork_record(r):
    """Build one output record dict extending tir4b.Rollout.record with fork metadata."""
    rec = r.record(right)
    row = r._fork_row
    n_pre = r._fork_prefix_len
    rec.update(
        orig_key=row.get('orig_key'),
        fork_kind=row.get('fork_kind'),
        fork_prefix_tokens=n_pre,
        continuation_tokens=len(r.out) - n_pre,
        orig_right=row.get('orig_right'),
        orig_api_verdict=row.get('api_verdict'),
        orig_tokens=row.get('orig_tokens'),
    )
    return rec


def run_forks(rows, args, tok, ids, post):
    """Drive pre-seeded Rollouts over `post` and persist arm.json, records.json, ids.jsonl, report.json."""
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if not ids.same_lines:
        raise SystemExit(f'line ends {sorted(ids.lines)} do not match expected {{198, 271}}')

    rollouts = [
        build_rollout(row, k, tir4b.seed_of(args.seed, row['id'], k), args.arm, args.kind, ids, tok)
        for row in rows
        for k in range(args.samples)
    ]

    (out / 'arm.json').write_text(json.dumps(dict(
        vars(args), context=tir4b.CONTEXT, sampling=tir4b.SAMPLING,
        think_close=ids.think_close, ends=sorted(ids.ends), lines=sorted(ids.lines),
    ), default=str), encoding='utf-8')

    began = time.monotonic()
    written = [0, 0.0]

    def save(last=False):
        done = [r for r in rollouts if r.finish]
        if len(done) == written[0] or (not last and time.monotonic() - written[1] < 30):
            return
        written[0], written[1] = len(done), time.monotonic()
        records = [fork_record(r) for r in done]
        (out / 'records.json').write_text(json.dumps(records, ensure_ascii=False), encoding='utf-8')
        with open(out / 'ids.jsonl', 'w', encoding='utf-8') as f:
            for r in done:
                f.write(json.dumps(dict(
                    id=r.row['id'], sample=r.sample, prompt_ids=r.prompt, out_ids=r.out, spans=r.spans
                )) + '\n')
        print(f'{len(done)}/{len(rollouts)} done, {sum(x["right"] for x in records)} right, {round(time.monotonic() - began)} s', flush=True)

    tir4b.drive_http(post, tok, ids, rollouts, lambda: None, live_most=args.live, on_round=save)
    save(last=True)
    records = [fork_record(r) for r in rollouts]
    report = dict(
        kind=args.kind, arm=args.arm, rows=len(rows), samples=args.samples,
        answers=len(records), right=sum(r['right'] for r in records),
        tokens=sum(r['tokens'] for r in records),
        continuation_tokens=sum(r['continuation_tokens'] for r in records),
        seconds=round(time.monotonic() - began, 1),
        finish={f: sum(r['finish'] == f for r in records) for f in sorted({r['finish'] for r in records})},
    )
    (out / 'report.json').write_text(json.dumps(report), encoding='utf-8')
    return records, report


# ---- kind `search`: SE3's fork test (modules master plan SE3, SE5, DK2; ruling 12 of 2026-12-02) ---------------------------------------
#
# The bank (scripts/pc/se3_fork_bank.py) holds first pass F's answers cut where --search-steer steps back: the prefix ends at the start
# of the line that held the guessed name. Every arm continues from that prefix, with the same prompt (but arm (b)'s) and the same seed:
#   none        the prefix continued, nothing done.
#   step        the step back alone (SE3's arm (c), --search-steer none): the live act's reseed (+7919), nothing steered. From a prefix
#               already cut, `none` and `step` differ only by the draw: their difference measures the seed, not an effect.
#   fact        SE3's arm (a): the retriever's extract (SE5's --search-form) steered into the thinking as the model's own line, as
#               --search-steer does: a plan of kind `retrieved` through the channel (raise or force per step, the shim's `did`).
#   call-bias   SE3's arm (b), a labelled comparison arm: the `search` tool offered in the prompt (so its prompt is not control's), the
#               call's opening token raised at the fork point (mode `raise`: only when the model has it among its candidates).
#   call-force  the same, the opening token forced (mode `force`). The model writes the tool's name and the query; TL1's dispatcher
#               answers it with the same retriever, its reply plain (the tool's turn).
# Every arm runs through the token channel (tir4b.open_channel), so a steered plan records the shim's `did` (raised / forced) and its
# event `applied`. The act is applied once at the cut through the live code (Rollout.take_stream_action); no detector runs on a fork
# (SearchSteer would act again at the next first name). Which forks are run is decided once for every arm: a fork whose fact arm
# would not steer (nothing retrieved, the rule of voice, a line the channel cannot spell) is counted and left out of all of them.
SEARCH_ARMS = ('none', 'step', 'fact', 'call-bias', 'call-force')
STEP_RESEED = 7919   # tir4b.Rollout.take_stream_action's reseed after the step back alone (the live act's, read from there)


def search_prompt(tok, row, tools=None):
    """The prompt ids tir4b.run renders for a row (no system turn, thinking on), with `tools` offered (arm (b)) or none."""
    text = tok.apply_chat_template([{'role': 'user', 'content': tir4b.prompt_text(row)}], tokenize=False, add_generation_prompt=True,
                                   enable_thinking=True, **(dict(tools=tools) if tools else {}))
    return tok.encode(text, add_special_tokens=False)


def search_fact(row, retriever, spell=None):
    """(atom, line, None) of the fact arm's steer for this fork, or (None, None, why it would not steer): the same retrieval,
    extraction and voice filter as --search-steer (search_steer.SearchSteer.feed), from the question alone."""
    from tools.igc import search_steer as SS
    atoms = retriever.retrieve(row['id'], row.get('question') or '')
    atom, line = retriever.extract(atoms, row.get('question') or '')
    if atom is None:
        return None, None, 'nothing retrieved'
    bad = SS.voice_breaks(line) + (SS.voice_breaks(str(atom.text)) if retriever.form == 'fact_line' else [])
    if bad:
        return None, None, 'the rule of voice (' + ', '.join(sorted({k for k, _ in bad})) + ')'
    if spell is not None and not spell(line + '\n'):
        return None, None, 'the channel cannot spell the line'
    return atom, line, None


def build_search_rollout(row, sample, seed, arm_name, ids, tok, retriever=None, fact=None, prompt=None):
    """A Rollout at the fork's cut for `arm_name` (SEARCH_ARMS), the act applied once through the live driver. `fact`: (atom, line)
    of search_fact; `prompt`: the prompt ids (arm (b)'s carries the tool; the others the bank's)."""
    from tools.igc import tool_dispatch
    from tools.igc.stream_detect import Action
    if arm_name not in SEARCH_ARMS:
        raise ValueError(f'search arm: one of {SEARCH_ARMS}')
    if row.get('side') != 'tune':
        raise ValueError('the SE3 fork bank is read on the tune side only')
    arm = build_arm(row.get('arm_kw'), 'search', arm_name, retriever=getattr(retriever, 'name', None))
    r = tir4b.Rollout(row, sample, list(prompt if prompt is not None else row['prompt_ids']), arm, ids, tok, seed, thinking=True)
    prefix_ids = list(row['prefix_ids'])
    n_pre = len(prefix_ids)
    if n_pre == 0:
        raise ValueError('a search fork is cut after the thinking opens: its prefix is never empty')
    r.out = prefix_ids
    r.spans = [list(sp) for sp in row.get('prefix_spans', []) if sp[0] < n_pre]
    r.thought = r.quote_scan = r.checked = r.factor_scan = n_pre
    info = dict(search_steer=getattr(retriever, 'name', None) or 'none', name_token=row.get('name_token'), feature=row.get('feature'),
                threshold=row.get('threshold'), value=row.get('value'))
    act = None
    if arm_name == 'step':
        info['search_steer'] = 'none'
        act = Action('step back', n_pre - 1, 0, None, 'search_steer', (), info)
    elif arm_name == 'fact':
        atom, line = fact
        lead = '' if tok.decode(prefix_ids).endswith('\n') else '\n'
        info.update(atom_id=atom.atom_id, source_url=atom.source_url, char_span=atom.char_span, score=atom.score, atoms=1,
                    form=retriever.form)
        act = Action('step back', n_pre - 1, 0, (lead + line + '\n', 'retrieved', f'retrieved {atom.atom_id}'[:200], line), 'search_steer',
                     (), info)
    if act is not None:   # the live path: the events, the reseed and the queued plan exactly as --search-steer makes them
        r.stream_hook = lambda _r: act
        if not r.take_stream_action():
            raise ValueError(f'fork {arm_name}: the step back was refused: {r.events[-1:]}')
        r.stream_hook = None
    if arm_name.startswith('call-'):
        g = tool_dispatch.grammar_for(tok)
        if g is None:
            raise ValueError("arm (b): the chat template renders no tool call to read the call's grammar from")
        opened = tok.encode(g.open_mark, add_special_tokens=False)
        if len(opened) != 1:
            raise ValueError(f'arm (b): the call opens with {g.open_mark!r}, not one token of the vocabulary')
        r.tools = tool_dispatch.Dispatcher([tool_dispatch.SEARCH_TOOL], dict(retriever=retriever, row_id=row['id']), g)
        mode = 'raise' if arm_name == 'call-bias' else 'force'
        r.queue_steer((g.open_mark, 'call open', mode, str(opened[0])))
        r.events.append(dict(kind='call open', mode=mode, at=n_pre, model_tokens=r.model_tokens(), token=opened[0]))
    r._fork_prefix_len = n_pre
    r._fork_row = row
    return r


def run_search_forks(rows, args, tok, ids, post):
    """SE3's fork test, one arm (args.arm) over the bank's forks, through the token channel. Writes arm.json, records.json, ids.jsonl,
    report.json and eligible.json (the forks every arm runs, and why the others are left out)."""
    from tools.igc import search_steer as SS
    from tools.igc import tool_dispatch
    from tools.igc.token_trie import ValueDag, vocab_pieces
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if not ids.same_lines:
        raise SystemExit(f'line ends {sorted(ids.lines)} do not match expected {{198, 271}}')
    if any(r.get('side') != 'tune' for r in rows):
        raise SystemExit('the SE3 fork bank is read on the tune side only: a row of another side is in --forks')
    retriever = SS.make_retriever(args.search_steer, store=args.search_store, oracle=args.search_oracle,
                                  form=args.search_form or 'fact_line', dump=args.search_dump)
    pieces = vocab_pieces(tok)
    spell = lambda t: ValueDag.build(t, pieces) is not None  # noqa: E731
    keep, left_out = [], {}
    for row in rows:
        plain = search_prompt(tok, row)
        if plain != list(row['prompt_ids']):
            raise SystemExit(f"{row['id']}#{row['sample']}: the prompt rendered here is not the bank's (F's): another template or row")
        atom, line, why = search_fact(row, retriever, spell)
        if why is not None:
            left_out[f"{row['id']}#{row['sample']}"] = why
            continue
        keep.append((row, (atom, line)))
    tool_prompt = args.arm.startswith('call-')
    rollouts = []
    for row, fact in keep:
        prompt = search_prompt(tok, row, [tool_dispatch.SEARCH_TOOL]) if tool_prompt else None
        for k in range(args.samples):
            n = int(row['sample']) * args.samples + k   # the bank holds two forks of one row (F's samples 0 and 1): keyed apart
            r = build_search_rollout(row, n, tir4b.seed_of(args.seed, row['id'], n), args.arm, ids, tok, retriever=retriever, fact=fact,
                                     prompt=prompt)
            r._fork_k = k
            rollouts.append(r)
    (out / 'eligible.json').write_text(json.dumps(dict(
        forks=len(rows), run=len(keep), left_out=left_out,
        left_out_by=dict(Counter(left_out.values())), retriever=retriever.name, form=retriever.form), indent=1), encoding='utf-8')
    (out / 'arm.json').write_text(json.dumps(dict(
        vars(args), context=tir4b.CONTEXT, sampling=tir4b.SAMPLING, think_close=ids.think_close, ends=sorted(ids.ends),
        lines=sorted(ids.lines), channel=True,
        # each distinct Arm the forks run under, as built (a bank on SE2's arm carries its anti-loop flags in `arm_kw`, 2026-12-03)
        arm_flags=[json.loads(s) for s in sorted({json.dumps(arm_flags(r.arm), sort_keys=True, default=str) for r in rollouts})],
        # the oracle file every arm of one fork run must read (the file is rebuilt while DK1's store grows): pairing is checked here
        oracle_sha256=(__import__('hashlib').sha256(Path(args.search_oracle).read_bytes()).hexdigest()
                       if getattr(args, 'search_oracle', None) else None),
        prompt=('control\'s plus the `search` tool line (arm (b), a labelled comparison arm: its prompt differs from control\'s)'
                if tool_prompt else "control's (F's, token for token)"),
        note=('`none` and `step` both continue from the prefix already cut at the step back; they differ only by the reseed '
              f'(+{STEP_RESEED}), so their difference is the draw, not an effect. The reference for the act is `none` (and the '
              'unforked answer for tokens).')), default=str), encoding='utf-8')
    service, extra = tir4b.open_channel(args, tok, ids, key=lambda r: f"{r.row['id']}#{r.sample}")
    began = time.monotonic()
    written = [0, 0.0]

    def save(last=False):
        done = [r for r in rollouts if r.finish]
        if len(done) == written[0] or (not last and time.monotonic() - written[1] < 30):
            return
        written[0], written[1] = len(done), time.monotonic()
        records = [search_record(r, args.arm) for r in done]
        (out / 'records.json').write_text(json.dumps(records, ensure_ascii=False), encoding='utf-8')
        with open(out / 'ids.jsonl', 'w', encoding='utf-8') as f:
            for r in done:
                f.write(json.dumps(dict(id=r.row['id'], sample=r.sample, prompt_ids=r.prompt, out_ids=r.out, spans=r.spans)) + '\n')
        print(f'{len(done)}/{len(rollouts)} done, {sum(x["right"] for x in records)} right, {round(time.monotonic() - began)} s', flush=True)

    try:
        tir4b.drive_http(post, tok, ids, rollouts, lambda: None, live_most=args.live, on_round=save, extra=extra)
    finally:
        stats = service.stats()
        service.stop()
    save(last=True)
    records = [search_record(r, args.arm) for r in rollouts]
    ev = lambda kind: [e for rec in records for e in rec['events'] if e.get('kind') == kind]  # noqa: E731
    report = dict(
        kind='search', arm=args.arm, forks=len(rows), forks_run=len(keep), samples=args.samples, answers=len(records),
        right=sum(r['right'] for r in records), tokens=sum(r['tokens'] for r in records),
        continuation_tokens=sum(r['continuation_tokens'] for r in records), seconds=round(time.monotonic() - began, 1),
        finish={f: sum(r['finish'] == f for r in records) for f in sorted({r['finish'] for r in records}, key=str)},
        steered=dict(applied=sum(bool(e.get('applied')) for e in ev('retrieved') + ev('call open')),
                     raised=sum(e.get('steer') == 'raised' for e in ev('retrieved') + ev('call open')),
                     forced=sum(e.get('steer') == 'inserted and forced' for e in ev('retrieved') + ev('call open')),
                     not_applied=dict(Counter(e.get('not_applied') for e in ev('retrieved') + ev('call open') if e.get('applied') is False))),
        tool_calls=sum((r.get('tool_calls') or {}).get('calls', 0) for r in records),
        channel=stats)
    (out / 'report.json').write_text(json.dumps(report, default=str), encoding='utf-8')
    return records, report


def search_record(r, arm_name):
    rec = r.record(right)
    row = r._fork_row
    n_pre = r._fork_prefix_len
    rec.update(orig_key=f"{row['id']}#{row['sample']}", fork_kind='search', fork_arm=arm_name, fork_sample=row['sample'],
               fork_k=getattr(r, '_fork_k', None), fork_prefix_tokens=n_pre, continuation_tokens=len(r.out) - n_pre,
               orig_label=row.get('label'), name_gold=row.get('name_gold'), set=row.get('set'))
    return rec


# ---- kind `code`: PY4's fork test at the act (modules master plan PY4) ---------------------------------------------------------------
#
# The bank (scripts/pc/py4_fork_bank.py) holds a control arm's answers cut at the first act of (a) --code-check or (b) --code-steer:
# the prefix ends at the token where code_check's CodeCheck made the finding; the act is kept as the finding gave it. Arms:
#   none   the prefix continued, nothing done (the reference of the act: same prompt, same seed).
#   act    the act applied once at the cut through the live driver (Rollout.take_stream_action): the steered value checked again
#          against the box record, the close asked of the trust gate (form `program output`), the step back's box value queued for
#          the channel (kind `code output`). Without --code-detect no detector runs on the fork, so (b)'s acts past the first are
#          not exercised (the arm as measured, results/modules-1201/py4b-fork.json).
#   v1     PY4 (b) V1 (--code-steer-close, ruling 13): the first act found again by V1's reader on the prefix (the step back's plan
#          carries the rest of the model's line), applied once as `act`; the reader runs on the fork, seeded with the act, and closes
#          the thinking through the gate when the steered line reads equal to the box value.
#   v2     V2 (--code-raise), on the bank's `slot` forks (cut at the token that opens the call's output slot): the box value raised at
#          the fork's first sample (kind `code raise`, mode raise), and at every later slot by the reader running on the fork.
#   v3     V3 (--code-repeat): `act`'s first act, then (b)'s reader running on the fork, seeded with the act, stepping back again on a
#          value proved false and lowering it at the later slots.
# --code-detect: `none` and `act` with (b)'s reader (--code-steer) left running after the cut (`act` seeded with its act), so (b)
# with every later act is told apart from V3. v1, v2 and v3 always run their reader: their mechanics live in it.
# Every arm runs through the token channel (the step back's plan needs it; `none` takes the same path so the two differ by the act).
CODE_ARMS = ('none', 'act', 'v1', 'v2', 'v3')
CODE_ARM_MODES = {'none': ('check', 'steer', 'slot'), 'act': ('check', 'steer'), 'v1': ('steer',), 'v2': ('slot',), 'v3': ('steer',)}


def code_flags(arm_name, detect=False):
    """The tir4b flags (as Arm keywords) of a code arm's reader on the fork; {} when no reader runs."""
    if arm_name == 'v1':
        return dict(code_steer=True, code_steer_close=True)
    if arm_name == 'v2':
        return dict(code_raise=True)
    if arm_name == 'v3':
        return dict(code_steer=True, code_repeat=True)
    return dict(code_steer=True) if detect else {}


def _derive_act(row, tok, ids, flags):
    """The first act of the prefix found again by the arm's own reader (V1's plan carries the line's end): the finding at the
    prefix's last token, as py4_fork_bank found (b)'s."""
    from tools.igc import code_check
    from tools.igc.stream_detect import Stream
    from types import SimpleNamespace
    rollout = SimpleNamespace(row=row, arm=SimpleNamespace(code_box={row['id']: row['box']}))
    det = code_check.for_rollout(rollout, steer=True, close_after=flags.get('code_steer_close', False),
                                 repeat=flags.get('code_repeat', False))
    st = Stream(ids.lines, ids.think_close, [det], decode=tok.decode)
    st.open([])
    found = [f for t in row['prefix_ids'] for f in st.push(t)]
    if not found:
        return None
    f = found[0]
    return dict(kind=f.kind, at=f.at, back=f.detail.get('back', 0), steer=list(f.detail['steer']) if f.detail.get('steer') else None,
                info=f.detail.get('info'))


def build_code_rollout(row, sample, seed, arm_name, ids, tok, detect=False):
    """A Rollout at the fork's cut for `arm_name` (CODE_ARMS), the act applied once through the live driver; with a reader on the
    fork (code_flags), the rollout's `code_seed` commits that act in the reader tir4b.stream_service makes for it."""
    from tools.igc.stream_detect import Action
    if arm_name not in CODE_ARMS:
        raise ValueError(f'code arm: one of {CODE_ARMS}')
    mode = row.get('mode')
    if mode not in CODE_ARM_MODES[arm_name]:
        raise ValueError(f'code arm {arm_name} runs on the forks of {CODE_ARM_MODES[arm_name]}, not {mode}')
    flags = code_flags(arm_name, detect)
    arm = tir4b.Arm(channel=True, **flags)
    arm.code_box = {row['id']: row['box']}
    r = tir4b.Rollout(row, sample, list(row['prompt_ids']), arm, ids, tok, seed, thinking=True)
    prefix_ids = list(row['prefix_ids'])
    n_pre = len(prefix_ids)
    if n_pre == 0:
        raise ValueError('a code fork is cut after a finished line of the thinking: its prefix is never empty')
    r.out = prefix_ids
    r.spans = []
    r.thought = r.quote_scan = r.checked = r.factor_scan = n_pre
    if arm_name in ('act', 'v1', 'v3'):
        a = _derive_act(row, tok, ids, flags) if arm_name == 'v1' else row['act']
        if a is None:
            raise ValueError(f'{arm_name}: the reader finds no act on the prefix')
        if a['at'] != n_pre - 1:
            raise ValueError(f"the act's token {a['at']} is not the prefix's last ({n_pre - 1})")
        act = Action(a['kind'], a['at'], a.get('back', 0), tuple(a['steer']) if a.get('steer') is not None else None, 'code_check', (),
                     a.get('info'))
        r.stream_hook = lambda _r: act
        if not r.take_stream_action():
            raise ValueError(f'fork act: refused by the live driver: {r.events[-1:]}')
        r.stream_hook = None
        if flags and a['kind'] != 'close':
            info = a.get('info') or {}
            r.code_seed = dict(stated=info.get('stated'), close_next=arm_name == 'v1')
            line, stated = str(info.get('line') or ''), str(info.get('stated') or '')
            if arm_name == 'v1' and stated in line and len(line) < 300:   # the steered line, as V1's reader expects it (not cut at 300)
                at = line.rindex(stated)
                r.code_seed['expect'] = line[:at] + row['box']['value_repr'] + line[at + len(stated):]
    if arm_name == 'v2':
        from tools.igc.code_check import RAISE_KIND, steer_ok
        box = row['box'].get('value_repr')
        if not steer_ok(row['box'], box):
            raise ValueError("v2: the box value is not the record's")
        assert RAISE_KIND == 'code raise'   # the literal below is the act_points registry's key
        r.queue_steer((row['sep'] + box, 'code raise', f"f({row['box'].get('input')})"[:200], box))
    r._fork_prefix_len = n_pre
    r._fork_row = row
    return r


def code_record(r, arm_name):
    rec = r.record(right)
    row = r._fork_row
    n_pre = r._fork_prefix_len
    rec.update(orig_key=f"{row['id']}#{row['sample']}", fork_kind='code', fork_arm=arm_name, fork_mode=row.get('mode'),
               fork_act=(row.get('act') or {}).get('kind'), fork_sample=row['sample'], fork_k=getattr(r, '_fork_k', None),
               fork_prefix_tokens=n_pre, continuation_tokens=len(r.out) - n_pre, orig_right=row.get('orig_right'),
               orig_finish=row.get('orig_finish'))
    return rec


def run_code_forks(rows, args, tok, ids, post):
    """PY4's fork test, one arm (args.arm) over the bank's forks of one mode (args.code_mode), through the token channel. Writes
    arm.json, records.json, ids.jsonl, report.json."""
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if not ids.same_lines:
        raise SystemExit(f'line ends {sorted(ids.lines)} do not match expected {{198, 271}}')
    rollouts = []
    for row in rows:
        for k in range(args.samples):
            n = int(row['sample']) * args.samples + k   # two forks of one row (the stored samples 0 and 1) keyed apart
            r = build_code_rollout(row, n, tir4b.seed_of(args.seed, row['id'], n), args.arm, ids, tok,
                                   detect=getattr(args, 'code_detect', False))
            r._fork_k = k
            rollouts.append(r)
    flags = code_flags(args.arm, getattr(args, 'code_detect', False))
    (out / 'arm.json').write_text(json.dumps(dict(
        vars(args), context=tir4b.CONTEXT, sampling=tir4b.SAMPLING, think_close=ids.think_close, ends=sorted(ids.ends),
        lines=sorted(ids.lines), channel=True, reader_flags=flags,
        note=('`none` continues the prefix with nothing done, `act` applies the first act once through the live driver; same prompt '
              'and seed. The reader runs on the fork only with reader_flags (--code-detect, or the arms v1, v2, v3).')),
        default=str), encoding='utf-8')
    # the reader on the fork: tir4b's own stream service with the arm's flags (stream_detect on, stream_act off: the code reader is
    # an acting reader, every other detector counts only), and the channel's triggers for the slots (V2, V3)
    run_args = argparse.Namespace(**dict(vars(args), stream_detect=bool(flags), stream_act=False, unified_detect=False, **flags))
    service, extra = tir4b.open_channel(run_args, tok, ids, key=lambda r: f"{r.row['id']}#{r.sample}")
    if flags:
        tir4b.stream_service(run_args, service, ids, tok)
    began = time.monotonic()
    written = [0, 0.0]

    def save(last=False):
        done = [r for r in rollouts if r.finish]
        if len(done) == written[0] or (not last and time.monotonic() - written[1] < 30):
            return
        written[0], written[1] = len(done), time.monotonic()
        records = [code_record(r, args.arm) for r in done]
        (out / 'records.json').write_text(json.dumps(records, ensure_ascii=False), encoding='utf-8')
        with open(out / 'ids.jsonl', 'w', encoding='utf-8') as f:
            for r in done:
                f.write(json.dumps(dict(id=r.row['id'], sample=r.sample, prompt_ids=r.prompt, out_ids=r.out, spans=r.spans)) + '\n')
        print(f'{len(done)}/{len(rollouts)} done, {sum(x["right"] for x in records)} right, {round(time.monotonic() - began)} s', flush=True)

    try:
        tir4b.drive_http(post, tok, ids, rollouts, lambda: None, live_most=args.live, on_round=save, extra=extra)
    finally:
        stats = service.stats()
        service.stop()
    save(last=True)
    records = [code_record(r, args.arm) for r in rollouts]
    ev = lambda kind: [e for rec in records for e in rec['events'] if e.get('kind') == kind]  # noqa: E731
    report = dict(
        kind='code', mode=args.code_mode, arm=args.arm, forks=len(rows), samples=args.samples, answers=len(records),
        right=sum(r['right'] for r in records), tokens=sum(r['tokens'] for r in records),
        continuation_tokens=sum(r['continuation_tokens'] for r in records), seconds=round(time.monotonic() - began, 1),
        finish={f: sum(r['finish'] == f for r in records) for f in sorted({r['finish'] for r in records}, key=str)},
        by_orig={e: dict(answers=sum(1 for r in records if bool(r['orig_right']) == (e == 'right')),
                         right=sum(1 for r in records if bool(r['orig_right']) == (e == 'right') and r['right']))
                 for e in ('right', 'wrong')},
        acts=dict(closes=len(ev('verified candidate close')),
                  closes_after_steer=sum(bool(e.get('after_steer')) for e in ev('verified candidate close')),
                  slot_plans={w: sum(1 for e in ev('steered value') if e.get('what') == w)
                              for w in ('code raise', 'code suppress')},
                  slot_plans_done={w: sum(1 for e in ev('steered value') if e.get('what') == w and e.get('done'))
                                   for w in ('code raise', 'code suppress')},
                  step_backs=len(ev(tir4b.CODE_KIND)),
                  applied=sum(bool(e.get('applied')) for e in ev(tir4b.CODE_KIND)) + len(ev('verified candidate close')),
                  raised=sum(e.get('steer') == 'raised' for e in ev(tir4b.CODE_KIND)),
                  forced=sum(e.get('steer') == 'inserted and forced' for e in ev(tir4b.CODE_KIND)),
                  refused=len(ev('code output refused'))),
        answer_class=dict(Counter(r.get('answer_class') for r in records)),
        # every touch checked again against the box, and each close's reply value beside its closed value (S22; V1's report)
        touches=__import__('tools.igc.code_check', fromlist=['audit']).audit(records, {row['id']: row['box'] for row in rows}),
        channel=stats)
    (out / 'report.json').write_text(json.dumps(report, default=str), encoding='utf-8')
    return records, report


def _make_http_post(server_url):
    url = server_url.rstrip('/') + '/completion'

    def send(body):
        req = urllib.request.Request(url, data=json.dumps(body).encode('utf-8'),
                                     headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=3600) as reply:
            return json.loads(reply.read().decode('utf-8'))

    return lambda body: tir4b.post_waiting(send, body)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model', required=True)
    p.add_argument('--server', required=True)
    p.add_argument('--forks', required=True, help='path to fork_stage3.jsonl')
    p.add_argument('--out', required=True)
    p.add_argument('--arm', required=True,
                   choices=('base', 'treat', 'write', 'check', 'fact', 'sentence') + SEARCH_ARMS[:2] + SEARCH_ARMS[3:] + CODE_ARMS[1:])
    p.add_argument('--kind', required=True, choices=('factor_fact', 'answer_rewind', 'loop_trim', 'verified_close', 'wrong_path', 'search',
                                                     'code'))
    p.add_argument('--code-mode', default=None, choices=('check', 'steer', 'slot'),
                   help="kind code: the bank's forks of (a), (b), or cut at an output slot (V2 and the safety group)")
    p.add_argument('--code-detect', action='store_true', help="kind code, arms none and act: (b)'s reader (--code-steer) left running "
                   'on the fork after the cut (act seeded with its first act); v1, v2, v3 always run their reader')
    p.add_argument('--samples', type=int, default=2)
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--live', type=int, default=4)
    # kind search (SE3): the retriever of the fact arm and of arm (b)'s tool, read for every arm (which forks run is decided once)
    p.add_argument('--search-steer', default=None, choices=('oracle', 'dk1'), help='kind search: the retriever (oracle: --search-oracle; '
                   "dk1: DK1's store, --search-store)")
    p.add_argument('--search-oracle', default=None, help='kind search: the oracle fact file (scripts/pc/se3_oracle_facts.py)')
    p.add_argument('--search-store', default=None, help="kind search: DK1's store folder")
    p.add_argument('--search-dump', default=None, help='kind search, --search-form passage: the dump DK1 was built from')
    p.add_argument('--search-form', default=None, choices=('fact_line', 'passage', 'subject_relation'), help="kind search: SE5's form")
    p.add_argument('--channel-port', type=int, default=8095, help='kind search: the MIP service port the server reaches (its MIP_CHANNEL)')
    p.add_argument('--channel-tag', default='', help='kind search: each request\'s mip_id begins `TAG/`')
    args = p.parse_args(argv)
    if args.kind == 'code':
        if args.arm not in CODE_ARMS:
            raise SystemExit(f'--kind code takes the arms {CODE_ARMS}')
        if not args.code_mode:
            raise SystemExit('--kind code needs --code-mode check|steer|slot: the bank holds the forks of (a), (b) and the slots')
        if args.code_mode not in CODE_ARM_MODES[args.arm]:
            raise SystemExit(f'--arm {args.arm} runs on --code-mode {"|".join(CODE_ARM_MODES[args.arm])}')
    elif args.arm in CODE_ARMS[1:]:
        raise SystemExit(f"--arm {args.arm} is --kind code's alone")
    elif args.kind == 'search' and args.arm not in SEARCH_ARMS or args.kind != 'search' and args.arm in set(SEARCH_ARMS) - {'fact'}:
        raise SystemExit(f'--kind search takes the arms {SEARCH_ARMS}; {set(SEARCH_ARMS) - {"fact"}} are its alone')
    if args.kind == 'search':
        if not args.search_steer:
            raise SystemExit('--kind search needs --search-steer oracle|dk1: the forks every arm runs are those the fact arm would steer')
        if args.search_steer == 'oracle' and not args.search_oracle:
            raise SystemExit('--search-steer oracle reads --search-oracle FILE')
        from tools.igc.search_steer import form_needs
        if args.search_steer == 'dk1' and not args.search_store or 'store' in form_needs(args.search_form or 'fact_line') and not args.search_store:
            raise SystemExit("DK1's store is read: --search-store DIR")
        if 'dump' in form_needs(args.search_form or 'fact_line') and not args.search_dump:
            raise SystemExit('--search-form passage reads the dump: --search-dump DIR')

    from transformers import AutoTokenizer, GenerationConfig
    all_rows = [json.loads(ln) for ln in Path(args.forks).read_text(encoding='utf-8').splitlines() if ln.strip()]
    rows = [r for r in all_rows if r.get('fork_kind') == args.kind and (args.kind != 'code' or r.get('mode') == args.code_mode)]
    if not rows:
        raise SystemExit(f'no rows with fork_kind={args.kind} in {args.forks}')
    tok = AutoTokenizer.from_pretrained(args.model)
    ids = tir4b.Ids(tok, tir4b.eos_ids(args.model, tok, GenerationConfig))
    if args.kind == 'search':
        if args.arm.startswith('call-'):
            from tools.igc import tool_dispatch
            g = tool_dispatch.grammar_for(tok)
            if g is None or tok.decode([ids.tool_close]) != g.close_mark:
                raise SystemExit('arm (b): the chat template renders no call, or it closes with another token than the stop token')
        run_search_forks(rows, args, tok, ids, _make_http_post(args.server))
        return
    if args.kind == 'code':
        run_code_forks(rows, args, tok, ids, _make_http_post(args.server))
        return
    run_forks(rows, args, tok, ids, _make_http_post(args.server))


if __name__ == '__main__':
    main()
