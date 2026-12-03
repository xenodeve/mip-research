"""detect_report.py: D5, every detector and every put / steer mechanism of an arm, counted in each run's report (2026-11-25).

The status table of the detection coverage plan (docs/plans/2026-11-10-detection-coverage-plan.md, section 4) filled from a run: for
each mechanism, `on` or `off: <reason>`, and for an `on` one, from the answers' records:
- read: how many times its condition was looked at (a `=` the reader was asked at, a line end the early cycle read, a loop check);
- held: how many times the condition held (a value read; a loop found);
- acted: how many times it put, steered or closed;
- declined: held and did not act, by reason (the echo guard, a long value with --long-value off, --guard-progress letting new
  rounds go, a soft plan the model answered with a word, a steered value dropped or cut).
A count that no record carries is left out, never guessed. Records written before 2026-11-25 carry no `detect` field: their
read / held come out empty, and acted is read from their events.

run_report(arm, records, channel=None, stream=None, flags=None) -> dict
"""
from collections import Counter

# Off with the reason the docs give; a flag that is simply not set reads `off: not set in this arm`.
OFF_REASONS = {
    'check_hand': '12 of 64 read flags were not errors (the carry notation, the chain split): its gate is not passed '
                  '(detection coverage plan, section 3)',
    'exact_answer': 'withdrawn: software wrote the final answer (ERRATA MR-35 to MR-37)',
    'loop_block': 'runs model code: test only, the developer decides (master plan G2)',
    'relation_put': 'not in round 10\'s arms; on 144 development answers it can turn at most 1 (channel design, "Before a frozen run")',
    'suppress_wrong': 'not in round 10\'s arms; on 144 development answers it can turn at most 1 (channel design, "Before a frozen run")',
}
# Detectors the coverage plan names that no flag of tir4b runs: always off here, with the plan's reason.
NOT_IN_TIR4B = {
    'residual probes': 'dropped (the developer, 2026-11-25: troublesome and not effective enough); nothing reads a hidden state',
    'readiness classifier': 'engine only (Strata), diagnostic',
    'MoE router': 'only on a mixture-of-experts model (the developer, 2026-11-25); the 4B is dense; the server hook is designed, '
                  'not built (master plan S17)',
    'drafter draft (MTP)': 'the `draft` signal is built in the shim and the service; llama-server does not call it, and speculative '
                           'decoding is outside the locked config (master plan S16)',
    'ThinkBrake reading (n_probs)': 'cancelled (L10); the per-token probabilities are the `tokprob` signal (master plan S14)',
    'engine parser parse_inline': 'engine only (Strata), not on llama-server',
    'sidecar': 'no result; after the engine-side detectors',
    'loop kind classifier (decide layer v1)': 'offline only (55 / 69 against hand labels); no flag runs it live',
}


def _off(flags, key):
    return 'off: ' + OFF_REASONS.get(key, 'not set in this arm')


def _steered(records, kinds):
    """Channel plans of these kinds, from the events: acted (written as steered), declined (a word at a soft plan), dropped, cut
    (steered into text the driver later cut or closed past)."""
    c = Counter()
    for r in records:
        for e in r.get('events', ()):
            if e.get('kind') != 'steered value' or not any(k in (e.get('what') or '') for k in kinds):
                continue
            c['planned'] += 1
            if e.get('done'):
                c['acted'] += 1
            elif e.get('declined'):
                c['declined: the model wrote a word at a soft plan'] += 1
            elif e.get('dropped'):
                c['declined: dropped (the text went elsewhere, or the place was cut)'] += 1
            else:
                c['declined: unfinished at the end (cut or closed past)'] += 1
    return c


def _events(records, kind, **match):
    return sum(1 for r in records for e in r.get('events', ()) if e.get('kind') == kind and all(e.get(k) == v for k, v in match.items()))


def _detect(records, mechanism):
    c = Counter()
    for r in records:
        c.update((r.get('detect') or {}).get(mechanism, {}))
    return c


def _row(status, counts=None, condition=''):
    row = dict(status=status)
    if condition:
        row['condition'] = condition
    if counts:
        row.update({k: v for k, v in counts.items() if v})
    return row


def run_report(arm, records, channel=None, stream=None, flags=None):
    flags = flags or {}
    ch = bool(getattr(arm, 'channel', False))
    rep = {}

    # ---- puts and steers ------------------------------------------------------------------------------------------------------------
    c = _detect(records, '= reader')
    if getattr(arm, 'inline_calc', False):
        if ch:
            c.update(_steered(records, ('inline value', 'long value')))
        else:
            c['acted'] = _events(records, 'inline value')
        rep['= reader (--inline-calc)'] = _row('on', c, 'a `=` in the thinking after an expression the reader computes')
    else:
        rep['= reader (--inline-calc)'] = _row(_off(flags, 'inline_calc'))
    if getattr(arm, 'long_value', False):
        c = _steered(records, ('long value',)) if ch else Counter(acted=sum(1 for r in records for e in r.get('events', ())
                                                                            if e.get('kind') == 'inline value' and e.get('long')))
        rep['long value (--long-value)'] = _row('on', c, 'a value too long to be a step, put cut')
    else:
        rep['long value (--long-value)'] = _row(_off(flags, 'long_value'))
    c = _detect(records, 'approx reader')
    if getattr(arm, 'approx_put', False):
        c.update(_steered(records, ('approx value',)) if ch else Counter(acted=_events(records, 'approx value')))
        rep['approx (--approx-put)'] = _row('on', c, '`\\approx` after arithmetic the reader computes')
    else:
        rep['approx (--approx-put)'] = _row(_off(flags, 'approx_put'))
    for key, flag, kind in (('question_line', '--question-line', 'question line'), ('letter_count', '--letter-count', 'letter count')):
        if getattr(arm, key, False):
            c = _steered(records, (kind,)) if ch else Counter(acted=_events(records, kind))
            rep[f'{kind} ({flag})'] = _row('on', c, 'at the start of the thinking, when the question states it')
        else:
            rep[f'{kind} ({flag})'] = _row(_off(flags, key))
    if getattr(arm, 'question_quote', False):
        c = Counter(held=_events(records, 'quote cut') if ch else sum(1 for r in records for e in r.get('events', ())
                                                                     if e.get('kind') == 'question quote' and not e.get('at_loop')))
        c.update(_steered(records, ('question quote',)) if ch else Counter(acted=_events(records, 'question quote')))
        rep['question quote (--question-quote)'] = _row('on', c, 'a finished line copies the question\'s numbers to another value; '
                                                              'and at a thinking loop\'s close')
    else:
        rep['question quote (--question-quote)'] = _row(_off(flags, 'question_quote'))
    if getattr(arm, 'factor_fact', False):
        c = Counter(held=_events(records, 'factor cut') if ch else _events(records, 'factor fact'))
        c.update(_steered(records, ('factor fact',)) if ch else Counter(acted=_events(records, 'factor fact')))
        rep['factor fact (--factor-fact)'] = _row('on', c, 'five distinct divisors of one integer tried in finished lines')
    else:
        rep['factor fact (--factor-fact)'] = _row(_off(flags, 'factor_fact'))
    for key, flag, kinds in (('relation_put', '--relation-put', ('relation value',)), ('suppress_wrong', '--suppress-wrong', ('suppress wrong',))):
        rep[f'{flag[2:]} ({flag})'] = _row('on', _steered(records, kinds)) if getattr(arm, key, False) else _row(_off(flags, key))
    if getattr(arm, 'no_digit_join', False):
        held = sum(r.get('joins_held', 0) for r in records)
        rep['no digit join (--no-digit-join)'] = _row('on', Counter(acted=held) if not ch else Counter(),
                                                      'a digit or slash glued onto software\'s value' +
                                                      ('; under the channel a ban in each plan (after_ban), not counted per answer' if ch else ''))
    else:
        rep['no digit join (--no-digit-join)'] = _row(_off(flags, 'no_digit_join'))

    # ---- loop detectors -------------------------------------------------------------------------------------------------------------
    c = _detect(records, 'early cycle')
    if getattr(arm, 'early_cycle', False):
        c['acted'] = sum(r.get('early_cycles', 0) for r in records)
        rep['early cycle (--early-cycle)'] = _row('on', c, 'at a line end of the thinking: one exact cycle of 6 rounds over 500 tokens')
    else:
        rep['early cycle (--early-cycle)'] = _row(_off(flags, 'early_cycle'))
    c = _detect(records, 'repeat check')
    rep['repeat check (every arm)'] = _row('on', c, 'between chunks: an exact cycle, the digit-masked count, a line written 16 times')
    if getattr(arm, 'guard_progress', False):
        rep['guard progress (--guard-progress)'] = _row('on', _detect(records, 'guard progress'),
                                                        'a digit-masked cycle whose rounds are 7/8 new is let go')
    else:
        rep['guard progress (--guard-progress)'] = _row(_off(flags, 'guard_progress'))
    for key, name, field in (('shape_cap', 'shape cap (--shape-cap)', 'shape_loops'), ('cover_cap', 'cover cap (--cover-cap)', 'cover_loops')):
        if getattr(arm, key, 0):
            c = _detect(records, name.split(' (')[0])
            c['acted'] = sum(r.get(field, 0) for r in records)
            rep[name] = _row('on', c)
        else:
            rep[name] = _row(_off(flags, key))

    # ---- what a loop got ------------------------------------------------------------------------------------------------------------
    c = _detect(records, 'loop handling')
    c['loop close'] = _events(records, 'loop close')
    c['answer close'] = _events(records, 'answer close')
    c['answer rewind'] = _events(records, 'answer rewind')
    c['loop block'] = _events(records, 'loop block')
    c['stuck'] = sum(r.get('finish') == 'stuck' for r in records)
    rep['loop handling (--loop-close, --answer-close, --answer-rewind)'] = _row(
        'on' if getattr(arm, 'loop_close', False) or getattr(arm, 'answer_close', False) else 'on: the bench\'s guard only (stuck)', c)

    # ---- the token channel and the stream detectors -----------------------------------------------------------------------------------
    if ch:
        rep['token channel (--channel)'] = _row('on', Counter(channel or {}))
    else:
        rep['token channel (--channel)'] = _row(_off(flags, 'channel'))
    if stream:
        held, fires, verdicts = stream.get('held', {}), stream.get('fires', {}), stream.get('verdicts', {})
        for name in sorted(set(held) | set(fires)):
            if name == 'unified':
                continue
            c = Counter(held=held.get(name, 0), fires=fires.get(name, 0))
            for k, v in verdicts.items():
                if k.startswith(name + ': '):
                    c[k[len(name) + 2:]] = v
            rep[f'stream {name} (--stream-detect)'] = _row('on' + ('' if stream.get('act') else ': counted only'), c)
        if 'unified' in stream:
            rep['UnifiedDetector (--unified-detect)'] = _row('on: read-only, never acts', Counter(stream['unified']))
        for name, why in sorted(stream.get('off', {}).items()):   # a detector that needs a signal this engine did not give
            rep[f'stream {name} (--stream-detect)'] = _row('off: ' + '; '.join(f'{r} ({n} answers)' for r, n in sorted(why.items())))
    else:
        rep['stream detectors (--stream-detect)'] = _row(_off(flags, 'stream_detect'))
        rep['UnifiedDetector (--unified-detect)'] = _row('off: built, not measured; needs --stream-detect --unified-detect')

    # ---- the readers of 2026-11-25 (stream_readers.py, mip_planner.py) ------------------------------------------------------------------
    readers = (stream or {}).get('readers', {})
    verdicts = (stream or {}).get('verdicts', {})
    for key, flag, name, kinds, cond in (
            ('closed_equation', '--closed-equation', 'closed_equation', ('closed equation',),
             'a false closed equation at a line end of the thinking, one number fixing it, the slip changing what follows'),
            ('algorithm_track', '--algorithm-track', 'algorithm_track', ('tracker fact', 'tracker value'),
             'a trial division, Euclid or a long division recognised in the thinking by its definition')):
        if not getattr(arm, key, False):
            rep[f'{name.replace("_", " ")} ({flag})'] = _row(_off(flags, key))
            continue
        c = Counter(readers.get(name, {}))
        for k, v in verdicts.items():   # the conflict rule's verdicts on its findings
            if k.startswith(name + ': ') and not k.endswith(': acted'):
                c['arbiter ' + k[len(name) + 2:]] = v
        c['acted: cut back'] = _events(records, 'stream action', by=name)
        c['declined: the driver refused the cut'] = _events(records, 'stream action refused', by=name)
        for k, v in _steered(records, kinds).items():
            c['steered ' + k] = v
        rep[f'{name.replace("_", " ")} ({flag})'] = _row('on', c, cond)
    # the developer's rulings of 2026-11-26: B and C share the candidate reader, A is the gate that acts
    for key, flag, name, kinds, cond in (
            ('verified_candidate_close', '--verified-candidate-close', 'candidate_check', (),
             'a candidate stated in the thinking that the exact check judges true and the whole answer'),
            ('wrong_path', '--wrong-path', 'candidate_check', ('wrong path',),
             'a stated candidate (or, with --closed-equation, a closed-equation line) proved false by an exact check'),
            ('sandbox_open', '--sandbox-open', 'sandbox_open', ('fence open', 'fence bias', 'block output'),
             'the Sandbox gate reads that a block would pay (predicted hand tokens over the smallest block\'s cost)'),
            ('search_steer', '--search-steer', 'search_steer', ('retrieved',),
             'the first name the thinking proposes (se1_locate), its first token past SE1\'s frozen threshold (tokprob)'),
            ('code_check', '--code-check', 'code_check', ('code output',),
             'a stated output of the question\'s own call (PY4 (a)) against the box value: equal closes (form program output), '
             'unequal steps back and steers the box value; one act an answer, one more after each --code-return'),
            ('code_steer', '--code-steer', 'code_check', ('code output',),
             'a stated output of the question\'s own call that differs from the box value (PY4 (b)): stepped back on, the box value '
             'steered'),
            ('tool_open', '--tool-open', 'tool_open', ('tool open', 'tool bias'),
             'on a row with tools, a number about to be stated in the thinking for a quantity a listed tool returns that no call '
             'returned yet, no call open (TL4; the bias form needs tokprob)')):
        if not getattr(arm, key, None):
            rep[f'{flag[2:].replace("-", " ")} ({flag})'] = _row(_off(flags, key))
            continue
        c = Counter(readers.get(name, {}))
        for k, v in verdicts.items():
            if k.startswith(name + ': ') and not k.endswith(': acted'):
                c['arbiter ' + k[len(name) + 2:]] = v
        c['acted: cut back'] = _events(records, 'stream action', by=name)
        c['declined: the driver refused the cut'] = _events(records, 'stream action refused', by=name)
        off = ((stream or {}).get('off') or {}).get(name)
        if key == 'tool_open' and off and not readers.get(name):   # the bias form with no tokprob from the engine: off, and says so
            rep[f'{flag[2:].replace("-", " ")} ({flag})'] = _row(
                f'off: {getattr(arm, key)}: ' + '; '.join(f'{r} ({n} answers)' for r, n in sorted(off.items())), None, cond)
            continue
        if key == 'verified_candidate_close':
            c['acted: thinking closed'] = sum(1 for r in records for e in r.get('events', ()) if e.get('kind') == 'verified candidate close')
        for k, v in _steered(records, kinds).items():
            c['steered ' + k] = v
        rep[f'{flag[2:].replace("-", " ")} ({flag})'] = _row('on' + (f': {getattr(arm, key)}' if isinstance(getattr(arm, key), str) else ''),
                                                             c, cond)
    if getattr(arm, 'tool_trust', False):
        # TL5: a tool's exact result steered where the thinking restates its quantity; held / declined from the planner's counts,
        # the plans from the events, each value checked again from the call's arguments (Rollout.tool_trust_record)
        c = _detect(records, 'tool trust')
        for k, v in _steered(records, ('tool result',)).items():
            c['steered ' + k] = v
        for r in records:
            for k, v in ((r.get('tool_trust') or {}).get('counts') or {}).items():
                if k.startswith('values ') or k in ('raised', 'inserted and forced'):
                    c[k] += v
        rep['tool trust (--tool-trust)'] = _row('on', c, 'a quantity a call returned exactly (calc, lookup\'s integer field), '
                                                         'restated in a thinking section (the first, or one reopened after the tool turn) before `=` or a value word')
    else:
        rep['tool trust (--tool-trust)'] = _row(_off(flags, 'tool_trust'))
    if 'sandbox_gate' in readers:   # G8: count only (tools/igc/sandbox_gate.py); its findings never reach the arbiter
        rep['sandbox gate (--sandbox-gate)'] = _row('on: count only, never acts', Counter(readers['sandbox_gate']),
                                                    'a fixed or finite question at the first token; a hand algorithm recognised; a '
                                                    'claim a reader judges; a block that would pay (profile option)')
    else:
        rep['sandbox gate (--sandbox-gate)'] = _row('off: built, count only; needs --stream-detect --sandbox-gate')
    if 'block_parse' in readers:   # PY8: count only (tools/igc/code_check.BlockParse)
        rep['block parse (--block-parse)'] = _row('on: count only, never acts', Counter(readers['block_parse']),
                                                  'a fenced Python block closed in the thinking, parsed by ast.parse')
    else:
        rep['block parse (--block-parse)'] = _row(_off(flags, 'block_parse'))
    if getattr(arm, 'code_answer', False):   # PY4 (c): answered at once (tir4b.Rollout.code_answer_at_start)
        c = Counter()
        for r in records:
            for k, v in ((r.get('detect') or {}).get('code answer') or {}).items():
                c[k] += v
        rep['code answer (--code-answer)'] = _row('on', c, 'a code_output question whose program has a usable box value')
    else:
        rep['code answer (--code-answer)'] = _row(_off(flags, 'code_answer'))
    if getattr(arm, 'repetend', False):
        rep['repetend (--repetend)'] = _row('on', _steered(records, ('(repetend)',)),
                                            '`p/q =` with a cut decimal put, the period within the bound')
    else:
        rep['repetend (--repetend)'] = _row(_off(flags, 'repetend'))
    if getattr(arm, 'steer_needed', False):
        c = Counter()
        for r in records:
            for e in r.get('events', ()):
                if e.get('kind') != 'steered value' or 'needed' not in e:
                    continue
                c['read (a value plan with the distribution)'] += 1
                c['needed (the first token not the model\'s top)' if e['needed'] else 'not needed (first token already top-1; still steered)'] += 1
                if not e['needed'] and e.get('declined'):
                    c['declined: the model wrote a word at the free step'] += 1
        rep['steer needed (--steer-needed)'] = _row('on', c, 'a value plan, with the distribution sent by the shim (S1)')
    else:
        rep['steer needed (--steer-needed)'] = _row(_off(flags, 'steer_needed'))
    if getattr(arm, 'closing_line', False):
        # I6: at a thinking loop's close, the question's fixed computation steered as the thinking's last line. held / declined come
        # from the driver's counts; lines planned / applied / not applied from the act's events (tir4b.mark_applied,
        # Rollout.queued_line_written / queued_line_lost), so a line the shim never applied is never counted as written
        c = _detect(records, 'closing line')
        acts = [e for r in records for e in r.get('events', ()) if e.get('kind') == 'closing line']
        c['lines planned'] = len(acts)
        c['lines applied'] = sum(e.get('applied') is True for e in acts)
        for e in acts:
            if e.get('applied') is False:
                c['lines not applied: ' + (e.get('not_applied') or 'unknown').split(':')[0]] += 1
        c['refused (no fixed computation, or two readings disagree)'] = _events(records, 'closing line refused')
        for k, v in _steered(records, ('closing line',)).items():
            c['steered ' + k] = v
        rep['closing line (--closing-line)'] = _row('on', c, 'at a thinking loop\'s close, when the question is one fixed computation')
    else:
        rep['closing line (--closing-line)'] = _row(_off(flags, 'closing_line'))

    # ---- built, off in this arm -----------------------------------------------------------------------------------------------------
    for key, name in (('check_hand', 'hand-value check (--check-hand)'), ('question_value', 'question reader (--question-value)'),
                      ('candidate_close', 'candidate close (--candidate-close)'), ('loop_value', 'loop value (--loop-value)'),
                      ('loop_block', 'loop block (--loop-block)'), ('verify_gate', 'verify gate (--verify-gate)'),
                      ('exact_answer', 'exact answer (--exact-answer)'), ('loop_trim', 'loop trim (--loop-trim)'),
                      ('hand_off', 'hand off (--hand-off)')):
        if not getattr(arm, key, False):
            rep[name] = _row(_off(flags, key))
        elif key == 'check_hand':
            rep[name] = _row('on', Counter(acted=_events(records, 'hand check')))
        elif key == 'loop_trim':   # every place the trim is recorded (tir4b.loop_trim_cut, 2026-11-28)
            from tools.igc.tir4b import loop_trim_cut
            rep[name] = _row('on', Counter(trimmed=sum(1 for r in records for e in r.get('events', ()) if loop_trim_cut(e) > 0)))
        else:
            rep[name] = _row('on')
    signals = {k[len('signal '):]: v for k, v in (channel or {}).items() if k.startswith('signal ')}
    for name, why in NOT_IN_TIR4B.items():
        got = {'MoE router': 'router', 'drafter draft (MTP)': 'draft'}.get(name)
        if got and signals.get(got):   # the engine gave the signal in this run: recorded, nothing acts on it
            rep[name] = _row('on: recorded only', Counter({k: v for k, v in signals.items() if k.startswith(got)}))
        else:
            rep[name] = _row('off: ' + why)
    if signals:   # only when the shim sent some: a run without them reports as before
        rep['engine signals (MIP_CHANNEL_SIGNALS)'] = _row('on: recorded only', Counter(signals))
    return rep
