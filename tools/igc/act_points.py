"""act_points.py: every site in tools/igc where software puts tokens into an answer, ends it, or hands the channel a plan, with its
class and its reason (round 4 of the outside review, 2026-11-26).

Round 3 ended with the claim that every act point asks the trust gate; round 4 found two that did not (J1: --hand-off boxed and ended
the answer through inject + done; J2: the fork probe's close and wrong-path arms), because the test read the source for one name.
Now the acts have one chokepoint: Rollout.inject (and Rollout.queue_steer for a plan) refuses a put of an act kind
(trust_gate.ACT_KINDS) unless Rollout.gate licensed that act just before, and tools/test_act_points.py walks the syntax tree of every
module here and fails on a site that is not on this registry, on a registry entry the source no longer has, and on an `act` site
that does not ask the gate earlier in its own function.

A site is (module, function, call, kind): the call is inject / write_final / done / queue_steer, an append to `.out` or
`.steer_queue`, or `out +=`; the kind is the put's kind (the finish of a done), `<expr>` when it is not a literal there.

The classes:
  act         an act on the answer: a value written in the final answer, an answer ended by software, the thinking closed on a
              candidate (certified, or repeated across methods: --candidate-close, ruled 2026-11-26), a final answer sent back, a path stepped back on as false. Licensed by the gate (Rollout.gate,
              final_write_ok) in the same function, and refused at run time without the licence.
  chokepoint  the chokepoint's own lines (inject's put, write_final's put and end, queue_steer's append).
  value       a value software computed exactly (or the question's own words), put or steered in the thinking: outside the gate's
              scope by the rules (AGENTS.md: "a fixed computation is software's", "steer in the thinking"); the model writes the
              answer. The value's own correctness is the readers' and the replay's check (every touch, right or wrong).
  no claim    a put that asserts nothing about a value of the answer: the anti-loop's closes and nudges, the answer cue, the writing
              convention, a fence or a program's output, a line end, a profile option's hint. The model writes the value.
  finish      the end of an answer with nothing written by software: no room left, stuck, the model's own end of turn, the model's
              own value after the answer cue.
  model       the model's own tokens (generated, or its own end of turn taken off and put back).
"""

CLASSES = ('act', 'chokepoint', 'value', 'no claim', 'finish', 'model')

_ANTI_LOOP = 'the anti-loop closes the thinking on a loop; the model answers with its own value (AGENTS.md, loops of several kinds)'
_PROFILE = 'a hint line of a profile option (outside the General Style arm); it names no value'

SITES = {
    # ---- the fork probe (tools/igc/fork_probe.py) -------------------------------------------------------------------------------
    ('fork_probe', 'build_rollout', 'inject', 'factor fact'):
        ('value', '--factor-fact fork arm: software\'s factorization of an integer the model wrote, in the thinking'),
    ('fork_probe', 'build_rollout', 'inject', 'verified candidate close'):
        ('act', 'B\'s close (treat and write arms): r.gate(\'close\', ...) first; refused: ValueError'),
    ('fork_probe', 'build_rollout', 'write_final', 'verified close'):
        ('act', 'the write arm, the live route (b)\'s path: final_write_ok on every check (the gate\'s `write`, the second evaluator)'),
    ('fork_probe', 'build_rollout', 'inject', '<expr>'):
        ('act', 'C\'s check / fact / sentence arms (kind from _WRONG_PATH_KIND): r.gate(\'wrong_path\', ...) first; refused: ValueError'),
    ('fork_probe', 'build_code_rollout', 'queue_steer', 'code raise'):
        ('value', 'PY4 (b) V2 fork arm (ruling 13): the box value (checked again against its record) raised among the model\'s own '
                  'candidates at the output slot the fork is cut at, in the thinking; mode raise, never inserted'),
    ('fork_probe', 'build_search_rollout', 'queue_steer', 'call open'):
        ('no claim', 'SE3 arm (b), a labelled comparison: the opening token of the call alone raised (call-bias) or forced (call-force) at the fork point; the model writes the name and the query; recorded `call open`'),
    # ---- tir4b.Rollout: the chokepoint ------------------------------------------------------------------------------------------
    ('tir4b', 'Rollout.inject', 'out +=', ''):
        ('chokepoint', 'the one put; an act kind needs the gate\'s licence, no other put may open a box'),
    ('tir4b', 'Rollout.write_final', 'inject', '<expr>'):
        ('chokepoint', 'the one write of a final answer; its put is an act kind, licensed by final_write_ok in every caller'),
    ('tir4b', 'Rollout.write_final', 'out.append', ''):
        ('chokepoint', 'the end of turn of the template in hand after a licensed write'),
    ('tir4b', 'Rollout.write_final', 'done', 'stop'):
        ('chokepoint', 'the answer ends after a licensed write'),
    ('tir4b', 'Rollout.queue_steer', 'steer_queue.append', ''):
        ('chokepoint', 'the one way a plan reaches the channel; a plan of an act kind needs the gate\'s licence'),
    # ---- tir4b.Rollout: acts ----------------------------------------------------------------------------------------------------
    ('tir4b', 'Rollout.route_at_start', 'write_final', 'exact answer'):
        ('act', '--system-route (a): final_write_ok(\'system route (a)\') = the gate\'s `answer_now`, then the second evaluator'),
    ('tir4b', 'Rollout.code_answer_at_start', 'write_final', 'exact answer'):
        ('act', '--code-answer (PY4 (c)): final_write_ok(..., program=record) = the gate\'s answer_now, trust_gate.program_act_allowed on the '
                'form program output (trusted: moved by the developer 2026-12-02); the box\'s two runs are the second evaluator'),
    ('tir4b', 'Rollout.return_false_answer', 'inject', 'answer returned'):
        ('act', '--system-route (c): self.gate(\'return\', ...) before the answer is cut and the fact put'),
    ('tir4b', 'Rollout.return_false_code', 'inject', 'code answer returned'):
        ('act', '--code-return (PY4d): self.gate(\'return\', ..., program=record) = trust_gate.program_act_allowed on the form '
                'program output (a literal not equal to the box value) before the answer is cut and the false side put'
                "; the return re-arms (a)'s one-act latch for one more check act (CodeCheck.reopened)"),
    ('tir4b', 'Rollout.take_stream_action', 'queue_steer', '<expr>'):
        ('act', 'a stream action\'s plan: a wrong-path plan is gated (self.gate(\'wrong_path\')) before the cut and licensed here; '
                'any other plan is a computed value (closed equation, quote) and needs no licence'),
    ('tir4b', 'Rollout.take_stream_action', 'inject', 'verified candidate close'):
        ('act', 'B (--verified-candidate-close): self.gate(\'close\', ...) asked again where the act is applied, before the cut'),
    ('tir4b', 'Rollout.take_stream_action', 'write_final', 'verified close'):
        ('act', '--system-route (b): final_write_ok on every check of the second evaluator, the bare value (written_value)'),
    ('tir4b', 'Rollout.close_answer', 'write_final', 'verified close'):
        ('act', '--verified-close at the answer cue: final_write_ok(\'verified close\')'),
    ('tir4b', 'Rollout.close_answer', 'write_final', 'exact answer'):
        ('act', '--exact-answer at the answer cue: final_write_ok(\'exact answer\')'),
    ('tir4b', 'Rollout.exact_box', 'inject', 'exact answer'):
        ('act', '--exact-answer in the last box: final_write_ok(\'exact answer\') before the box is rewritten'),
    ('tir4b', 'Rollout.check_candidate_line', 'inject', 'candidate close'):
        ('act', '--candidate-close: the thinking closed when the model\'s own candidate repeats across its own methods; '
                'self.gate(\'close\', ...) on the question and the value first (the developer\'s ruling of 2026-11-26); refused: '
                'no close, the event `trust gate refused`'),
    ('tir4b', 'Rollout._hand_off_write', 'write_final', '<expr>'):
        ('act', '--hand-off\'s box (J1): final_write_ok(\'hand-off\') against the question\'s own computation (route_read); none '
                'read, or refused: nothing is written and the model writes on'),
    # ---- tir4b.Rollout: values in the thinking -----------------------------------------------------------------------------------
    ('tir4b', 'Rollout.__init__', 'inject', 'question line'):
        ('value', '--question-line: the question\'s one fixed computation read exactly, its value as the thinking\'s first line'),
    ('tir4b', 'Rollout.__init__', 'inject', 'question work'):
        ('value', '--question-work (2026-11-15, off): the question line’s working, one true `a op b = c` per operation, computed exactly'),
    ('tir4b', 'Rollout.__init__', 'inject', 'question close'):
        ('no claim', '--question-close (2026-11-15, off: 3 right -> wrong): the thinking closed after the question line; the model '
                     'writes the final answer and its value'),
    ('tir4b', 'Rollout.put_search_fact', 'inject', 'search result'):
        ('value', '--search-bound (2026-11-15, off): a trial division of N gone past sqrt(N), N’s factorization stated exactly, '
                  'then the phase’s close'),
    ('tir4b', 'Rollout.__init__', 'inject', 'letter count'):
        ('value', '--letter-count: software\'s count of the letters of the string the question names'),
    ('tir4b', 'Rollout.take', 'inject', 'inline value'):
        ('value', '--inline-calc: the value of the arithmetic before `=`, computed exactly'),
    ('tir4b', 'Rollout.approx_value', 'inject', 'approx value'):
        ('value', '--approx-put: a true approximation after `\\approx`, to 10 significant digits'),
    ('tir4b', 'Rollout.put_loop_value', 'inject', 'loop value'):
        ('value', '--loop-value: the question\'s computation and its exact value, on its own line, at a loop'),
    ('tir4b', 'Rollout.copy_cut', 'queue_steer', 'question quote'):
        ('value', '--question-quote: the question\'s own expression, steered where the model copied it wrong'),
    ('tir4b', 'Rollout.copy_cut', 'inject', 'question quote'):
        ('value', '--question-quote, as text without the channel'),
    ('tir4b', 'Rollout.factor_check', 'queue_steer', 'factor fact'):
        ('value', '--factor-fact: the factorization of an integer the model wrote, steered'),
    ('tir4b', 'Rollout.factor_check', 'inject', 'factor fact'):
        ('value', '--factor-fact, as text without the channel'),
    ('tir4b', 'Rollout.quote_at_loop', 'queue_steer', 'question quote'):
        ('value', 'the question\'s own expression steered before a loop close'),
    ('tir4b', 'Rollout.quote_at_loop', 'inject', 'question quote'):
        ('value', 'the same, as text without the channel'),
    ('tir4b', 'Rollout.closing_line_at_loop', 'queue_steer', 'closing line'):
        ('value', '--closing-line: the question\'s computation and its exact value steered before a loop close'),
    ('tir4b', 'Rollout.whole_line', 'inject', 'inline value'):
        ('value', '--whole-hint: the value of the whole expression on the model\'s line'),
    ('tir4b', 'Rollout.check_line', 'inject', 'hand check'):
        ('value', '--check-hand: the exact value of a relation the model wrote wrong (a profile option\'s correction line)'),
    ('tir4b', 'Rollout.run_pending', 'queue_steer', 'block output'):
        ('value', 'the model\'s own program\'s printed output, steered (class: guided by software)'),
    # ---- tir4b.Rollout: puts that claim no value ---------------------------------------------------------------------------------
    ('tir4b', 'Rollout.__init__', 'inject', 'write convention'):
        ('no claim', 'the writing convention in the first person at the thinking\'s start (the developer, 2026-11-26)'),
    ('tir4b', 'Rollout.__init__', 'inject', 'whole hint'): ('no claim', _PROFILE),
    ('tir4b', 'Rollout.take', 'inject', 'loop close'): ('no claim', _ANTI_LOOP + '; after the steered quote line'),
    ('tir4b', 'Rollout.take', 'inject', 'end of turn in thinking, closed it'):
        ('no claim', 'the model ended its turn inside the thinking after a block: closed so the model answers itself'),
    ('tir4b', 'Rollout.take', 'inject', 'verify gate'): ('no claim', '--verify-gate: ' + _PROFILE),
    ('tir4b', 'Rollout.take', 'inject', 'forced open'): ('no claim', 'a block forced open with a sentence: ' + _PROFILE),
    ('tir4b', 'Rollout.take', 'inject', 'block too long'): ('no claim', 'the fence closed on an over-long block, with its notice'),
    ('tir4b', 'Rollout.on_loop', 'inject', 'line end'): ('no claim', 'a line end'),
    ('tir4b', 'Rollout.on_loop', 'queue_steer', 'fence open'):
        ('no claim', 'detection opens the Sandbox: the fence alone, the model writes the program (the developer, 2026-11-26)'),
    ('tir4b', 'Rollout.on_loop', 'inject', 'loop hint'): ('no claim', '--loop-hint: ' + _PROFILE),
    ('tir4b', 'Rollout.on_loop', 'inject', 'loop nudge'): ('no claim', 'a nudge at a loop with no live candidate; names no value'),
    ('tir4b', 'Rollout.on_loop', 'inject', 'loop close'): ('no claim', _ANTI_LOOP),
    ('tir4b', 'Rollout.quote_at_loop', 'inject', 'line end'): ('no claim', 'a line end'),
    ('tir4b', 'Rollout.closing_line_at_loop', 'inject', 'line end'): ('no claim', 'a line end'),
    ('tir4b', 'Rollout.tool_livelock', 'inject', 'livelock close'):
        ('no claim', 'a tool livelock (TL-gap) on a call in the thinking: `</think>` before the answer cue; the model writes the value'),
    ('tir4b', 'Rollout.queued_line_lost', 'inject', 'loop close'): ('no claim', _ANTI_LOOP + '; the plain close after a lost line'),
    ('tir4b', 'Rollout.close_answer', 'inject', 'answer close'):
        ('no claim', '--answer-close: the cue `The final answer is $\\boxed` with no value; the model writes the value'),
    ('tir4b', 'Rollout.restated', 'inject', 'hand-off'):
        ('no claim', '--hand-off: `So the answer is ` after a line that only restated a value is cut; the model writes the value'),
    ('tir4b', 'Rollout.hint_due', 'inject', 'hint open'): ('no claim', '--hint-calc: ' + _PROFILE),
    ('tir4b', 'Rollout.tool_reply', 'inject', 'tool response'): ('no claim', 'the reply of a tool the model called (the tool\'s turn)'),
    ('tir4b', 'Rollout.run_pending', 'inject', 'repeated program close'):
        ('no claim', 'the thinking closed after the model ran the same program again; the model answers'),
    ('tir4b', 'Rollout.run_pending', 'inject', 'output'): ('no claim', 'the model\'s own program\'s printed output (its turn)'),
    ('tir4b', 'Rollout.run_pending', 'inject', 'trust hint'): ('no claim', '--trust: ' + _PROFILE),
    ('tir4b', 'Rollout.run_pending', 'inject', 'close after a fitting result'):
        ('no claim', '--trust: the thinking closed after a program output that fits; the model answers'),
    # ---- finishes ----------------------------------------------------------------------------------------------------------------
    ('tir4b', 'Rollout._request', 'done', 'length'): ('finish', 'no room left in the context'),
    ('tir4b', 'Rollout.take', 'done', 'length'): ('finish', 'no room left in the context'),
    ('tir4b', 'Rollout.take', 'done', 'stop'):
        ('finish', 'the model\'s own end of turn, or the model\'s own value after the answer cue (nothing software wrote)'),
    ('tir4b', 'Rollout.on_loop', 'done', 'stuck'): ('finish', 'a loop no mechanism handles: stopped, no answer written'),
    ('tir4b', 'Rollout.tool_livelock', 'done', 'stuck'):
        ('finish', 'a tool livelock (TL-gap) with no --answer-close: stopped as the bench guard stops a loop, no answer written'),
    ('tir4b', 'Rollout.take_stream_action', 'done', 'length'): ('finish', 'no room left in the context'),
    ('tir4b', 'drive_http.one', 'done', 'length'): ('finish', 'nothing came back at the limit'),
    # ---- the model's own tokens --------------------------------------------------------------------------------------------------
    ('tir4b', 'Rollout.take', 'out +=', ''): ('model', 'the model\'s generated tokens'),
    ('tir4b', 'Rollout.exact_box', 'out.append', ''): ('model', 'the model\'s own end of turn, taken off and put back'),
}


def counts():
    """{class: number of sites} (a site is a (module, function, call, kind) key)."""
    out = {}
    for cls, _ in SITES.values():
        out[cls] = out.get(cls, 0) + 1
    return out


def table():
    """The registry as the Markdown table of docs/detect.md ("Trusted forms"), in the registry's order."""
    rows = ['| module | function | call | kind | class | reason |', '|---|---|---|---|---|---|']
    for (module, fn, call, kind), (cls, why) in SITES.items():
        cell = (lambda t: str(t).replace('|', '\\|'))
        rows.append(f'| {module} | `{fn}` | `{call}` | {cell(kind) or "-"} | {cls} | {cell(why)} |')
    c = counts()
    rows.append('')
    rows.append('Sites: ' + str(len(SITES)) + ' (' + ', '.join(f'{k} {c[k]}' for k in CLASSES if k in c) + ').')
    return '\n'.join(rows)
