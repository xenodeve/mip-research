"""gate_modules.py: the integration gate's sets for the modules' flags of 2026-12-02 (scripts/colab/smoke_l4.MODULE_SETS), run by
scripts/pc/integration_gate.py. Each set runs tir4b end to end against scripts/pc/fake_llama_server.py (preflight.run_synthetic) on a
synthetic fixture of the kind its flags act on, written into OUT/<set>/fixture:

 search   one Search row (tools/dk1/fixture.py's invented town: `Who is the mayor of Lumen Harbor?`) whose stored thinking proposes the
          name; the fake server sends SYNTHETIC tokprob, sure on every token but the name's first (--tokprob-low), and reports raise or
          force per steered step (--did). Files: the oracle's fact line (facts.jsonl), and for dk1 the fixture dump and DK1's store
          built from it (needs pyarrow, tantivy, blingfire).
 tools    the rows of tools/test_tools_mechanisms' end to end (`open`: a quantity a tool returns stated with no call; `trust`: a lookup
          then its quantity restated; `plain`: no tools; `reopen`: a call in the reply, a reopened thinking restating a wrong sum)
          and test_syntax_guard's (`sy`: a ```json block that does not parse and a calc call whose key breaks the strict schema).
          --tool-open bias gets the synthetic tokprob; --syntax-soft the fake's --block with `ession` as the other candidate.
 code     one code_output row (CRUXEval-O's prompt, test_code_check's program `s[n:] + s[:n]`) whose thinking holds a python block
          that does not parse and a wrong stated output; the program runs in the AppContainer box (PY1's runner), as code_check does
          on this PC. Without the box: skipped.

Every set needs MIP_TOK (the 4B's tokenizer folder) and transformers (the tool grammar and the prompts come from its chat template):
without them a set is SKIPPED with the reason, never passed. A set FAILS on any of preflight.check_run's failure kinds (a nonzero exit,
a traceback, service errors, a missing record field), on a module record field missing (RECORD_FIELDS), on a wrong value software put
(value_failures: checked against the fixture, not against the code under test), and when a flag of the set's own is not exercised:
each fixture is built to trigger its flags, so `run only` is a failure unless RUN_ONLY gives the reason it is expected.
"""
import ast
import importlib.util
import json
import re
import shlex
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


PF = _load('preflight_for_modules', ROOT / 'scripts' / 'pc' / 'preflight.py')
SMOKE = _load('smoke_l4_for_modules', ROOT / 'scripts' / 'colab' / 'smoke_l4.py')

# ---- the fixtures' contents (invented; the same shapes as the mechanisms' own end-to-end tests) -----------------------------------
SEARCH_ROW = dict(id='simpleqa-0', suite='kqa', question='Who is the mayor of Lumen Harbor?', answer=['Tara Quill'])
SEARCH_ORACLE_FACT = 'Tara Quill was elected mayor of Lumen Harbor in 2010.'
SEARCH_ANSWER = ('I need the town council.\nThe mayor might be **Tara Quill**.\nThat seems right.\n</think>\n\n'
                 'It is Tara Quill.')   # the reply holds no source sentence, so a steered line found there is software's

TOOLS_QUESTION = 'How many berths does Zorvik have? Give the final answer in \\boxed{}.'
CALC_STRICT = {'type': 'object', 'properties': {'expression': {'type': 'string'}}, 'required': ['expression'],
               'additionalProperties': False}
SY_TOOLS = [{'type': 'function', 'function': {'name': 'calc', 'description': 'x', 'parameters': CALC_STRICT}}]
SY_CALL = '<tool_call>\n<function=calc>\n<parameter=expr>\n117 + 902\n</parameter>\n</function>\n</tool_call>'
TOOL_ROWS = [
    dict(id='open', suite='arith', question=TOOLS_QUESTION, answer='117', tools=PF.TOOLS_SPEC, register='register.json',
         needs_tool=False),
    dict(id='trust', suite='arith', question=TOOLS_QUESTION.replace('have?', 'have, by the register?'), answer='117',
         tools=PF.TOOLS_SPEC, register='register.json', needs_tool=True),
    dict(id='plain', suite='arith', question='What is 117 + 902? Give the final answer in \\boxed{}.', answer='1019'),
    dict(id='reopen', suite='arith', question='What is 113 + 186? Give the final answer in \\boxed{}.', answer='299',
         tools=PF.TOOLS_SPEC, register='register.json', needs_tool=True),
    dict(id='sy', suite='arith', question='What is 117 + 902? Give the final answer in \\boxed{}.', answer='1019', tools=SY_TOOLS),
]
# the row --tool-repeat-ban acts on, in the fixture only when the flag is on (the other tools sets keep their measured fixture)
REP_ROW = dict(id='rep', suite='arith', question='What is 117 * 2? Give the final answer in \\boxed{}.', answer='234',
               tools=PF.TOOLS_SPEC, register='register.json', needs_tool=True)
# the row the loop acts meet on the tools fixture (TL3's livelock, results/tools-b1/tl3-pass.json `livelocked`: one calc call repeated
# with the same reply, every call in the reply), in the fixture only with --loop-close or --early-cycle; its answer is built in
# build_fixture (the number of rounds is derived from tir4b's early-cycle constants)
LOOP_ROW = dict(id='loop', suite='arith', question='What is 117 * 2? Give the final answer in \\boxed{}.', answer='234',
                tools=PF.TOOLS_SPEC, register='register.json', needs_tool=True)
LOOP_ROUND = 'I check it with the tool again.\n</think>\n\n' + PF._tool_call('calc', expression='117 * 2')
LOOP_END = 'So 234.\n</think>\n\n\\boxed{234}'
LOOP_FLAGS = ('--loop-close', '--early-cycle')


def loop_rounds(tok):
    """Rounds of LOOP_ROUND in the stored answer: twice what the larger of the two loop reads needs to hold: tir4b.early_cycle
    (EARLY_ROUNDS rounds spanning EARLY_SPAN tokens) and the tool livelock (tir4b.call_cycle: LIVELOCK_ROUNDS calls, the count for a
    round of LIVELOCK_SPAN tokens or less, the larger of its two). The cycle's period is one round's model tokens plus the tool turn
    software puts, so the model tokens alone are a lower bound on it and the count below an upper bound on the rounds needed; twice
    that leaves rounds after the act, so a call after it would show."""
    from tools.igc import tir4b
    period = len(tok.encode(LOOP_ROUND, add_special_tokens=False))
    return 2 * max(tir4b.EARLY_ROUNDS, -(-tir4b.EARLY_SPAN // period), tir4b.LIVELOCK_ROUNDS)


TOOL_ANSWERS = {
    'open': 'I need the berths.\nZorvik berths = 117.\n</think>\n\n\\boxed{117}',
    'trust': 'I look it up.\n' + PF._tool_call('lookup', harbour='Zorvik', field='berths') + '\nSo Zorvik berths = 117.\n</think>\n\n'
             '\\boxed{117}',
    'plain': 'So 117 + 902 = 1019.\n</think>\n\n\\boxed{1019}',
    'reopen': 'I add them.\n</think>\n\n' + PF._tool_call('calc', expression='113 + 186') + 'The tool gave the sum.\n'
              'So 113 + 186 = 298.\n</think>\n\n\\boxed{299}',
    'sy': 'I add them.\n```json\n{"a": 1,, "b": 2}\n```\n' + SY_CALL + '\nSo 1019.\n</think>\n\nThe sum is \\boxed{1019}.',
    # --tool-repeat-ban (TL3's livelock): the same calc call twice in the reply, each answered alike; the third round opens it
    # again, and the stored token after that opening token (the replayed model's second choice at the banned step, the fake's
    # --ban-bias) goes on to the answer
    'rep': ''.join('Again.\n</think>\n\n' + PF._tool_call('calc', expression='117 * 2') for _ in range(2))
           + 'Again.\n</think>\n\n<tool_call>So 234.\n</think>\n\n\\boxed{234}',
}
# what a tool's value steered at each row must be: the register's / calc's value, computed here from the fixture, not by the code
TOOL_VALUES = {'trust': str(PF.TOOLS_REGISTER['Zorvik']['berths']), 'reopen': str(113 + 186)}
SY_ARGS = {'expression': '117 + 902'}   # the call's arguments once the schema's key is right (skeleton or soft)

CODE = 'def f(s, n):\n    return s[n:] + s[:n]'
CODE_INPUT = "'abc', 1"
CODE_BOX = repr('abc'[1:] + 'abc'[:1])   # 'bca': the program's value, computed here (the fixture's own oracle)
CODE_THINK = "s[1:] is 'bc' and s[:1] is 'a'.\n```python\nprint(s[1:]\n```\nSo f('abc', 1) == 'cab'.\nThat is the rotation.\n"
CODE_ANSWER = CODE_THINK + "</think>\n\n[ANSWER]\nassert f('abc', 1) == 'cab'\n[/ANSWER]"
# --code-repeat (PY4 (b) V3): the wrong value restated after an output slot, so the repeat and the later slot's plan have a place
CODE_REPEAT_ANSWER = CODE_THINK + "So the output is 'cab'.\n</think>\n\n[ANSWER]\nassert f('abc', 1) == 'cab'\n[/ANSWER]"
# PY4e on the answer acts (code-check-ban-antiloop): the reply loops with no answer slot open (no scorer opener in the round, so
# nothing is banned while it loops), so the answer acts rewind it twice (--answer-rewind 2) and then close it with the cue. The
# round is seven tokens in the 4B's tokenizer, as many as the cue (`\n\n`, `The`, ` final`, ` answer`, ` is`, ` $\`, `boxed`): the
# fake server's cursor moves back by what the driver cut less what it put, so after the cue the stored text goes on at a round's
# start (`{'` `cab` ...): the slot opens and the ban meets the false value; build_fixture checks both counts. 20 rounds are
# repeating()'s exact cycle (period <= 512), so 40 leave rounds for the two rewinds and the close.
CODE_FALSE = "'cab'"   # the value CODE_THINK states, which the box proves false
CODE_LOOP_ROUND = "{'cab'} is it.\n"
CODE_LOOP_ANSWER = CODE_THINK + "</think>\n\n" + CODE_LOOP_ROUND * 200 + "[ANSWER]\nassert f('abc', 1) == 'cab'\n[/ANSWER]"


def code_answer(flags):
    """The code fixture's stored answer for a set: the loop answer where the answer acts meet the ban (and --code-answer, which
    answers at token 0, is not in the set), the repeat answer for --code-repeat, else the plain one."""
    if '--answer-close' in flags and ('--code-ban' in flags or '--code-ban-read' in flags) and '--code-answer' not in flags:
        return CODE_LOOP_ANSWER
    return CODE_REPEAT_ANSWER if '--code-repeat' in flags else CODE_ANSWER


def code_close_failures(records, flags):
    """The ban after the answer close (code-check-ban-antiloop): on the loop answer, an answer close; a `code ban` at or after it
    (the ban stays armed after the cue: the order at one step, smoke_l4.PY4E_AL); the finish `stop`; and the value the reply writes
    after the cue read and not the value the thinking stated false. Nothing read for a set the loop answer is not built for."""
    if code_answer(flags) is not CODE_LOOP_ANSWER:
        return []
    from tools.igc import code_check, tir4b
    fails = []
    for r in records:
        ev = r.get('events', ())
        closes = [e.get('at') for e in ev if e.get('kind') == 'answer close']
        if not closes:
            fails.append(f'{r["id"]}: no answer close on the loop answer')
            continue
        if not [e for e in ev if e.get('kind') == 'code ban' and int(e.get('at', -1)) >= closes[-1]]:
            fails.append(f'{r["id"]}: no `code ban` after the answer close (the ban was not armed after the cue)')
        if r.get('finish') != 'stop':
            fails.append(f'{r["id"]}: the answer close ended with the finish {r.get("finish")!r}, not stop')
        text = r.get('text', '')
        after = text.rsplit(tir4b.ANSWER_CLOSE, 1)[1] if tir4b.ANSWER_CLOSE in text else ''
        end = code_check._close_paren(after, 0) if after.startswith('{') else None
        value = _literal(after[1:end - 1]) if end else SyntaxError
        if value is SyntaxError:
            fails.append(f'{r["id"]}: no value read after the cue ({after[:40]!r})')
        elif value == _literal(CODE_FALSE):
            fails.append(f'{r["id"]}: the answer close ended on {CODE_FALSE}, the value the thinking stated false')
    return fails


# ---- what each flag's own event is (records, report, flags) -> count --------------------------------------------------------------
def _events(rs, pred):
    return sum(1 for r in rs for e in r.get('events', ()) if pred(e))


def _detect(rs, mech, what):
    return sum(int(((r.get('detect') or {}).get(mech) or {}).get(what) or 0) for r in rs)


def _flag_value(flags, flag):
    return flags[flags.index(flag) + 1] if flag in flags and flags.index(flag) + 1 < len(flags) else None


EXERCISE = {
    '--search-steer': ('a `retrieved` event applied (the fact steered into the thinking at the guessed name)',
                       lambda rs, rep, fl: _events(rs, lambda e: e.get('kind') == 'retrieved' and e.get('applied') is True)),
    '--search-form': ('a `retrieved` event applied in the set\'s form',
                      lambda rs, rep, fl: _events(rs, lambda e: e.get('kind') == 'retrieved' and e.get('applied') is True
                                                  and e.get('form', 'fact_line') == _flag_value(fl, '--search-form'))),
    '--tool-open': ('a `tool open` event applied (the call opened at the line start)',
                    lambda rs, rep, fl: _events(rs, lambda e: e.get('kind') == 'tool open' and e.get('applied') is True)),
    '--tool-trust': ('a `tool result` value steered and finished',
                     lambda rs, rep, fl: _events(rs, lambda e: e.get('kind') == 'steered value' and e.get('what') == 'tool result'
                                                 and e.get('done'))),
    '--tool-repeat-ban': ("a `tool repeat ban` event (the call's opening token banned after a call repeated with the same reply)",
                          lambda rs, rep, fl: _events(rs, lambda e: e.get('kind') == 'tool repeat ban')),
    '--call-skeleton': ('a call skeleton step forced or raised (`call skeleton` steered)',
                        lambda rs, rep, fl: _events(rs, lambda e: e.get('kind') == 'steered value'
                                                    and e.get('what') == 'call skeleton' and e.get('kinds'))),
    '--syntax-soft': ('a step of a block where a candidate that breaks the call was banned',
                      lambda rs, rep, fl: sum(1 for r in rs for x in ((r.get('syntax_soft') or {}).get('log') or ())
                                              if x.get('verdict') == 'ban')),
    '--syntax-count': ('a block read in its language (`syntax` blocks)',
                       lambda rs, rep, fl: sum(len((r.get('syntax') or {}).get('blocks') or ()) for r in rs)),
    '--code-check': ('a `code output` event applied (the box value steered at a differing stated output) or a close',
                     lambda rs, rep, fl: _events(rs, lambda e: (e.get('kind') == 'code output' and e.get('applied') is True)
                                                 or e.get('kind') == 'verified candidate close')),
    '--code-steer': ('a `code output` event applied (the box value steered at a differing stated output)',
                     lambda rs, rep, fl: _events(rs, lambda e: e.get('kind') == 'code output' and e.get('applied') is True)),
    '--code-steer-close': ('a `verified candidate close` after the steered line (`after_steer`), the form `program output`',
                           lambda rs, rep, fl: _events(rs, lambda e: e.get('kind') == 'verified candidate close'
                                                       and e.get('after_steer') is True)),
    '--code-raise': ('a `code raise` plan steered at the call\'s output slot (the box value raised)',
                     lambda rs, rep, fl: _events(rs, lambda e: e.get('kind') == 'steered value' and e.get('what') == 'code raise'
                                                 and e.get('kinds'))),
    '--code-repeat': ('a value proved false stepped back on again (a second applied `code output` on one answer) or a `code '
                      'suppress` plan steered at a later slot',
                      lambda rs, rep, fl: sum(max(0, sum(1 for e in r.get('events', ()) if e.get('kind') == 'code output'
                                                         and e.get('applied') is True) - 1) for r in rs)
                      + _events(rs, lambda e: e.get('kind') == 'steered value' and e.get('what') == 'code suppress')),
    '--code-answer': ('an answer written at once from the box value, or the trust gate\'s refusal of it (`trust gate refused` by '
                      '`code answer`: the form `program output`, trusted since the developer moved it on 2026-12-02)',
                      lambda rs, rep, fl: _events(rs, lambda e: (e.get('kind') == 'exact answer' and 'f(' in str(e.get('expr')))
                                                  or (e.get('kind') == 'trust gate refused' and e.get('by') == 'code answer'))),
    '--code-return': ('a final answer the box proves false sent back to the thinking (`code answer returned`)',
                      lambda rs, rep, fl: _events(rs, lambda e: e.get('kind') == 'code answer returned')),
    '--code-ban': ('a `code ban` event (a reply step whose request banned the tokens of a value proved false, the model\'s own next '
                   'token taken in its place)',
                   lambda rs, rep, fl: _events(rs, lambda e: e.get('kind') == 'code ban' and e.get('ids') and not e.get('chosen_banned'))),
    '--code-ban-read': ('a `code ban` event of the PY4f ban (its membership test the scorer\'s own reading, code_check.reach), the '
                        'model\'s own next token taken in its place',
                        lambda rs, rep, fl: _events(rs, lambda e: e.get('kind') == 'code ban' and e.get('ids')
                                                    and not e.get('chosen_banned'))),
    '--block-parse': ('a python block closed in the thinking that does not parse, counted',
                      lambda rs, rep, fl: int(((rep.get('detectors') or {}).get('block parse (--block-parse)') or {})
                                              .get('does not parse') or 0)),
    # MIP-Antiloop's acts (smoke_l4.ANTILOOP_ACTS) on the tools fixture (`tools-antiloop`): as integration_gate.EXERCISE counts them
    '--loop-close': ('a `loop close` event (`</think>` put on a thinking loop)',
                     lambda rs, rep, fl: _events(rs, lambda e: e.get('kind') == 'loop close')),
    '--answer-close': ('an `answer close` event (an answer loop cut to one round and the final-answer cue)',
                       lambda rs, rep, fl: _events(rs, lambda e: e.get('kind') == 'answer close')),
    '--answer-rewind': ('an `answer rewind` event (an answer loop cut out whole and resampled)',
                        lambda rs, rep, fl: _events(rs, lambda e: e.get('kind') == 'answer rewind')),
    '--guard-progress': ('a cycle the counting check found let go, its rounds new (`guard progress` held)',
                         lambda rs, rep, fl: _detect(rs, 'guard progress', 'held')),
    '--early-cycle': ('an exact cycle at a line end of the thinking handled as a loop (`early_cycles`)',
                      lambda rs, rep, fl: sum(int(r.get('early_cycles') or 0) for r in rs)),
    '--shape-cap': ('a loop held by the shape cap (`shape_loops`)', lambda rs, rep, fl: sum(int(r.get('shape_loops') or 0) for r in rs)),
    '--cover-cap': ('a loop held by the cover cap (`cover_loops`)', lambda rs, rep, fl: sum(int(r.get('cover_loops') or 0) for r in rs)),
    # PY4f-tc: the anchor has no event of its own; its case is an answer act on a reply that holds a `</think>` the model wrote
    '--turn-anchor': ('an answer act (`answer rewind` or `answer close`) on an answer whose reply holds a `</think>` the model wrote '
                      '(two or more in its text): the case the anchor changes',
                      lambda rs, rep, fl: sum(1 for r in rs if str(r.get('text', '')).count('</think>') >= 2
                                              for e in r.get('events', ()) if e.get('kind') in ('answer rewind', 'answer close'))),
}
# a flag of a set's own that may pass as `run only`: {(set, flag): (the reason, what must still hold, a count of it > 0)}
RUN_ONLY = {
    ('modules-all-tools', '--syntax-soft'): (
        '--call-skeleton forces the fixed parts of the call, the key of the schema included, so no step of the model breaks the call and '
        'nothing is banned (measured 2026-12-02: 3 value steps read on `sy`, 0 bans)',
        'steps of a block read by --syntax-soft',
        lambda rs: sum(int(((r.get('syntax_soft') or {}).get('counts') or {}).get('steps') or 0) for r in rs)),
    **{('modules-all-code', f): (
        '--code-answer writes the answer at once from the box value at token 0 and closes the thinking empty (the form `program '
        'output` trusted, 2026-12-02), so no stated output, no python block and no false answer are left for ' + f + ' to read (measured on b477e17: '
        'cx-1 one `exact answer` via code answer at 0, no other event); ' + f + ' is exercised alone in its own set',
        'an answer written at once by --code-answer',
        lambda rs: sum(1 for r in rs for e in r.get('events', ()) if e.get('kind') == 'exact answer' and e.get('via') == 'code answer'))
       for f in ('--code-check', '--code-steer', '--block-parse', '--code-return', '--code-ban', '--code-ban-read')},
    # PY4f-tc (2026-12-11): the code loop fixture's reply holds one `</think>` (the one that opens the turn), so the anchor is the
    # last mark and every answer-turn read is the same with the flag as without; the case it changes (a reply that writes `</think>`
    # each round) is tools/test_turn_anchor.py's (py2gen-186#2's shape generated). What must still hold: the loop answer closed.
    ('code-check-ban-read-antiloop-turn-anchor', '--turn-anchor'): (
        'the code loop fixture\'s reply holds no `</think>` of the model\'s after the one that opens the turn, so the anchor equals the '
        'last mark and the reads are those of code-check-ban-read-antiloop; the anchor\'s own case is tools/test_turn_anchor.py\'s',
        'an answer close on the loop answer',
        lambda rs: sum(1 for r in rs for e in r.get('events', ()) if e.get('kind') == 'answer close')),
    # tools-antiloop since TL-gap's fix (2026-12-03): the loop checks (Rollout.looping_now) are read at every call, and the livelock is
    # read over the calls (Rollout.tool_livelock) and ended by --answer-close (exercised). What stays run only, each with its reason:
    # the caps and the guard are read at every call but do not hold before the livelock's 20 rounds end the row; the rewind is not the
    # livelock's act (it resamples the answer since the last `</think>`, one call of the cycle). What must still hold: the livelock
    # ended by the answer close.
    **{('tools-antiloop', f): (why, 'a tool livelock ended by the answer close',
                               lambda rs: sum(1 for r in rs if ((r.get('tool_calls') or {}).get('livelock') or {}).get('act')
                                              == 'answer close'))
       for f, why in (
           ('--guard-progress', 'read at every call (Rollout.looping_now), it lets go only a counting cycle whose rounds are new; the '
                                'livelock\'s rounds are one round repeated, and its 20 calls end the row first'),
           ('--shape-cap', 'read at every call, it holds at 1,024 rounds of a collapsed cycle; the livelock is ended at 20 calls'),
           ('--cover-cap', 'read at every call, it holds over a window of 32,768 tokens; the row ends at the livelock\'s 20 calls, '
                           'thousands of tokens'),
           ('--answer-rewind', 'not the livelock\'s act (Rollout.tool_livelock): a rewind resamples the answer since the last '
                               '`</think>`, which holds one call of the cycle, not the cycle'))},
}

# the record fields a flag must leave on these rows (beyond preflight.REC_FIELDS): {flag: (field, rows it must be on)}
RECORD_FIELDS = {
    '--tool-open': ('tool_open', ('open',)),
    '--tool-trust': ('tool_trust', ('trust', 'reopen')),
    '--call-skeleton': ('call_skeleton', ('sy',)),
    '--syntax-count': ('syntax', ('sy',)),
    '--syntax-soft': ('syntax_soft', ('sy',)),
}


def own_flags(name):
    """The mechanism flags a set adds to its base (EXERCISE's keys among the set's own words)."""
    own = next(o for n, _, _, o in SMOKE.MODULE_SETS if n == name)
    return [w for w in shlex.split(own) if w in EXERCISE]


def exercise(records, report, flags, own):
    return {f: (int(EXERCISE[f][1](records, report, flags)), EXERCISE[f][0]) for f in own}


def exercise_failures(ex, name='', records=()):
    """A flag of the set's own with no event of its own fails the set (its fixture is built to trigger it), unless RUN_ONLY gives
    the reason for this set, and then what RUN_ONLY says must still hold must have a count above 0."""
    fails = []
    for f, (c, what) in ex.items():
        if c:
            continue
        if (name, f) not in RUN_ONLY:
            fails.append(f'{f} on a fixture built to trigger it, and no {what}')
        elif not RUN_ONLY[(name, f)][2](records):
            fails.append(f'{f}: run only is allowed here, but not even {RUN_ONLY[(name, f)][1]}')
    return fails


# ---- what software put, checked against the fixture -------------------------------------------------------------------------------
def _norm(s):
    return re.sub(r'\s+', ' ', s or '').strip()


def _steered(r, what):
    return [e for e in r.get('events', ()) if e.get('kind') == 'steered value' and e.get('what') == what and e.get('done')]


def _literal(text):
    try:
        return ast.literal_eval(text.strip())
    except (ValueError, SyntaxError):
        return SyntaxError


def value_failures(kind, records, report, flags, sources=(), fix=None):
    """The wrong values software put and the module fields missing (empty: none). `sources`: for search, the texts a steered line
    may come from (the oracle's fact, or the fixture's articles). `fix`: the set's fixture folder (the fake's bias log is there)."""
    fails = []
    by_id = {r.get('id'): r for r in records}
    for r in records:
        for e in r.get('events', ()):
            if 'recheck' in e and e['recheck'] != 'right':
                fails.append(f'{r["id"]}: a steered value checked again {e["recheck"]!r}: {json.dumps(e)[:300]}')
    for flag, (field, rows) in RECORD_FIELDS.items():
        if flag in flags:
            for rid in rows:
                if rid in by_id and field not in by_id[rid]:
                    fails.append(f'{rid}: record field `{field}` missing ({flag} on)')
    if kind == 'search':
        for r in records:
            think, _, reply = r.get('text', '').rpartition('</think>')
            lines = [str(e.get('value') or '') for e in _steered(r, 'retrieved')]
            if len(lines) > 1:
                fails.append(f'{r["id"]}: {len(lines)} retrieved lines steered (one act an answer)')
            for line in lines:
                sents = [s for s in re.split(r'(?<=[.!?])\s+', _norm(line)) if s]
                bad = [s for s in sents if not any(s in _norm(src) for src in sources)]
                if not sents or bad:
                    fails.append(f'{r["id"]}: the steered line {line!r} is not from the source ({bad or "empty"})')
                if _norm(line) and _norm(line) not in _norm(think):
                    fails.append(f'{r["id"]}: the steered line is not in the thinking')
                if _norm(line) and _norm(line) in _norm(reply):
                    fails.append(f'{r["id"]}: the steered line is in the final answer')
    elif kind == 'tools':
        for rid, want in TOOL_VALUES.items():
            for e in _steered(by_id.get(rid) or {}, 'tool result'):
                if str(e.get('value')) != want:
                    fails.append(f'{rid}: tool result steered {e.get("value")!r}, the fixture\'s value is {want}')
        plain = by_id.get('plain') or {}
        if [e for e in plain.get('events', ()) if e.get('kind') in ('tool open',) or e.get('what') in ('tool result', 'call skeleton')]:
            fails.append('plain (a row with no tools): a tool act')
        for e in (by_id.get('open') or {}).get('events', ()):
            if e.get('kind') == 'tool open' and e.get('tool') != 'lookup':
                fails.append(f'open: the call opened for {e.get("tool")!r}, the quantity is lookup\'s')
        if '--call-skeleton' in flags or '--syntax-soft' in flags:
            log = ((by_id.get('sy') or {}).get('tool_calls') or {}).get('log') or []
            if [x.get('kind') for x in log] != ['ok'] or log[0].get('arguments') != SY_ARGS:
                fails.append(f'sy: the call is not right with the schema\'s key forced or the breaking token banned: '
                             f'{json.dumps(log)[:400]}')
        for r in records:
            for x in (r.get('syntax_soft') or {}).get('log') or ():
                if x.get('verdict') == 'ban' and x.get('chosen_recheck') != 'viable':
                    fails.append(f'{r["id"]}: a banned step\'s chosen token re-checked {x.get("chosen_recheck")!r}')
        if '--tool-repeat-ban' in flags:
            fails += repeat_ban_failures(by_id, fix)
        if any(f in flags for f in LOOP_FLAGS):
            fails += loop_failures(by_id, flags)
        if '--syntax-count' in flags:
            blocks = ((by_id.get('sy') or {}).get('syntax') or {}).get('blocks') or []
            if [(b.get('kind'), b.get('broken_at') is not None) for b in blocks][:2] != [('json', True), ('call', True)] \
                    and '--call-skeleton' not in flags and '--syntax-soft' not in flags:
                fails.append(f'sy: the blocks read {[(b.get("kind"), b.get("broken_at")) for b in blocks]}, not a broken json and a '
                             f'broken call')
    elif kind == 'code':
        box = _literal(CODE_BOX)
        for r in records:
            for e in r.get('events', ()):
                if e.get('kind') == 'code output' and e.get('box') != CODE_BOX:
                    fails.append(f'{r["id"]}: code output event with box {e.get("box")!r}, the program\'s value is {CODE_BOX}')
            for kind in ('code output', 'code raise', 'code suppress'):   # (b) and its variants V2, V3: the box value only
                for e in _steered(r, kind):
                    if _literal(str(e.get('value'))) != box:
                        fails.append(f'{r["id"]}: {kind} steered {e.get("value")!r}, the program\'s value is {CODE_BOX}')
            if [e for e in r.get('events', ()) if e.get('kind') == 'exact answer']:
                # the value is the right side of the reply's last line, with or without the closing `[/ANSWER]`: software writes the
                # bare assertion the prompt's own `[ANSWER]` opens (code_check.answer_text: no tag of its own, the rule of voice; the
                # set's runs stop at `[/ANSWER]`), and the code_output rule reads both forms the same (suite_score.code_expression,
                # its last `==` line); the fixture's model answer keeps the tags
                reply = r.get('text', '').rsplit('</think>', 1)[-1].replace('<|im_end|>', '')
                lines = [x for x in re.sub(r'\[/ANSWER\]\s*$', '', reply.strip()).splitlines() if x.strip()]
                m = re.search(r"==\s*(.+?)\s*$", lines[-1]) if lines else None
                if not m or _literal(m.group(1)) != box:
                    fails.append(f'{r["id"]}: the answer written at once is not the program\'s value: {r.get("text", "")[-200:]!r}')
            for e in r.get('events', ()):
                if e.get('kind') == 'verified candidate close' and _literal(str(e.get('value'))) != box:
                    fails.append(f'{r["id"]}: a close on {e.get("value")!r}, the program\'s value is {CODE_BOX}')
            if '--code-check' in flags and '--code-steer' not in flags:
                # (a)'s one-act latch (S21), re-armed by a return (PY4d): at most one check act between two conclusions
                seg = [0]
                for e in r.get('events', ()):
                    if e.get('kind') == 'code answer returned':
                        seg.append(0)
                    elif (e.get('kind') == 'code output' and e.get('applied') is True) or (
                            e.get('kind') == 'verified candidate close' and e.get('route') == 'program output'):
                        seg[-1] += 1
                if max(seg) > 1:
                    fails.append(f'{r["id"]}: {seg} check acts between conclusions (one act each, the latch re-armed by a return)')
            for e in r.get('events', ()):
                if e.get('kind') == 'code answer returned':   # PY4d: the value sent back is not the program's; the line never holds it
                    if _literal(str(e.get('stated'))) == box:
                        fails.append(f'{r["id"]}: an answer sent back on {e.get("stated")!r}, the program\'s value is {CODE_BOX}')
                    if CODE_BOX in str(e.get('fact')) or not str(e.get('fact', '')).startswith(f'f({CODE_INPUT}) != '):
                        fails.append(f'{r["id"]}: the send-back line {e.get("fact")!r} is not the false side alone')
        if '--code-ban' in flags or '--code-ban-read' in flags:   # PY4e / PY4f: every value banned is not the program's; nothing put
            for r in records:
                for e in r.get('events', ()):
                    if e.get('kind') == 'code ban' and (any(_literal(str(b)) == box for b in e.get('banned') or ()) or 'value' in e):
                        fails.append(f'{r["id"]}: a ban on {e.get("banned")!r} (the box value is {CODE_BOX}), or a value put')
            fails += code_ban_bias_failures(records, fix)
            fails += code_close_failures(records, flags)
        if any(f in flags for f in ('--code-check', '--code-steer', '--code-raise', '--code-return', '--code-ban', '--code-ban-read')):
            cc = report.get('code_check')
            if not isinstance(cc, dict):
                fails.append('report.json has no code_check')
            else:
                if cc.get('box') != {'ok': 1}:
                    fails.append(f'report code_check box {cc.get("box")!r}, not one usable value')
                t = cc.get('touches') or {}
                wrong = sum((t.get(k) or {}).get('steered_wrong', 0) + (t.get(k) or {}).get('closes_not_equal', 0)
                            + (t.get(k) or {}).get('returns_not_false', 0) + (t.get(k) or {}).get('bans_not_false', 0)
                            for k in ('right', 'wrong'))
                if wrong:
                    fails.append(f'report code_check: {wrong} steered values, closes or send-backs wrong against the box')
    return fails


# ---- fixtures ---------------------------------------------------------------------------------------------------------------------
def requirements(kind, flags, tok_dir):
    """None when the set can run here, else the reason it is skipped (never a pass)."""
    if not tok_dir or not (Path(tok_dir) / 'tokenizer.json').exists():
        return f'no tokenizer.json in {tok_dir} (the prompts and the tool grammar come from the 4B\'s chat template; --tok or MIP_TOK)'
    if not PF.have_transformers():
        return 'transformers is not installed (the stand-in tokenizer renders no tools and no chat template)'
    if kind == 'search' and 'dk1' in flags:
        for mod in ('pyarrow', 'tantivy', 'blingfire'):
            if importlib.util.find_spec(mod) is None:
                return f'{mod} is not installed (DK1\'s store is built from the fixture dump)'
    if kind == 'code':
        try:
            from scripts.pc.py1_oracle import Runner
            Runner(chunk=1).close()
        except Exception as e:   # noqa: BLE001
            return f'the isolation box cannot start here ({e}); the program runs only inside it'
    return None


def _ids_line(tok, row, text, tools=None):
    prompt = tok.apply_chat_template([{'role': 'user', 'content': row['question']}], tokenize=False, add_generation_prompt=True,
                                     enable_thinking=True, **({'tools': tools} if tools else {}))
    return dict(id=row['id'], sample=0, prompt_ids=tok.encode(prompt, add_special_tokens=False),
                out_ids=tok.encode(text, add_special_tokens=False) + [tok.convert_tokens_to_ids('<|im_end|>')])


def _write(fix, rows, ids):
    (fix / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
    (fix / 'ids.jsonl').write_text(''.join(json.dumps(x) + '\n' for x in ids), encoding='utf-8')


def build_fixture(kind, flags, tok, fix):
    """Write the fixture; (number of answers, the fake server's args, the sources a steered line may come from) or a skip reason."""
    fix.mkdir(parents=True, exist_ok=True)
    if kind == 'search':
        line = _ids_line(tok, SEARCH_ROW, SEARCH_ANSWER)
        ch, k = SEARCH_ANSWER.index('Tara'), 0
        while len(tok.decode(line['out_ids'][:k + 1])) <= ch:
            k += 1
        low = line['out_ids'][k]
        if line['out_ids'].count(low) != 1:
            raise RuntimeError('the name\'s first token is not the name\'s alone in the search fixture')
        _write(fix, [SEARCH_ROW], [line])
        (fix / 'facts.jsonl').write_text(json.dumps(dict(id=SEARCH_ROW['id'], fact=SEARCH_ORACLE_FACT,
                                                         source_url='https://example.invalid/20',
                                                         char_span=[0, len(SEARCH_ORACLE_FACT)])) + '\n', encoding='utf-8')
        from tools.dk1 import fixture as dkfix
        sources = [SEARCH_ORACLE_FACT] if '--search-oracle' in flags else [a[2] for f in dkfix.FILES for a in f]
        if '--search-store' in flags and not (fix / 'store').exists():
            dkfix.write_dump(fix / 'dump')
            from tools.test_dk1_store import build_in_child
            r = build_in_child(fix / 'dump', fix / 'store')
            if r.returncode != 0:
                raise RuntimeError('DK1\'s store did not build from the fixture dump: ' + r.stderr[-800:])
        return 1, ['--signals', 'tokprob', '--tokprob-low', str(low), '--did'], sources
    if kind == 'tools':
        (fix / 'register.json').write_text(json.dumps(PF.TOOLS_REGISTER), encoding='utf-8')
        loop = any(f in flags for f in LOOP_FLAGS)
        rows = TOOL_ROWS + ([REP_ROW] if '--tool-repeat-ban' in flags else []) + ([LOOP_ROW] if loop else [])
        answers = dict(TOOL_ANSWERS, loop=LOOP_ROUND * loop_rounds(tok) + LOOP_END)
        _write(fix, rows, [_ids_line(tok, r, answers[r['id']], r.get('tools')) for r in rows])
        server = ['--did']
        if _flag_value(flags, '--tool-open') == 'bias':
            server += ['--signals', 'tokprob']
        if '--tool-repeat-ban' in flags:
            (fix / 'bias.jsonl').unlink(missing_ok=True)
            server += ['--bias-log', str(fix / 'bias.jsonl'), '--ban-bias']
        if '--syntax-soft' in flags:
            alt = tok.encode('ession', add_special_tokens=False)
            if len(alt) != 1:
                return '`ession` is not one token in this tokenizer (the fake\'s other candidate for --syntax-soft)'
            server += ['--block', '--alt-ids', str(alt[0])]
        return len(rows), server, ()
    if kind == 'code':
        from scripts.pc.cruxeval_rows import make_direct_output_prompt
        row = dict(id='cx-1', suite='code_output', question=make_direct_output_prompt(CODE, CODE_INPUT), answer=CODE_BOX)
        answer = code_answer(flags)
        if answer is CODE_LOOP_ANSWER:
            from tools.igc.tir4b import ANSWER_CLOSE
            enc = lambda t: tok.encode(t, add_special_tokens=False)   # noqa: E731
            if len(enc(ANSWER_CLOSE)) != len(enc(CODE_LOOP_ROUND)) or enc(CODE_LOOP_ROUND * 3) != enc(CODE_LOOP_ROUND) * 3:
                return (f'the loop round is {len(enc(CODE_LOOP_ROUND))} tokens and the cue {len(enc(ANSWER_CLOSE))}, or the round is '
                        f'no token cycle in this tokenizer (the fake\'s text after the cue would not start at a round)')
        _write(fix, [row], [_ids_line(tok, row, answer)])
        if '--code-ban' in flags or '--code-ban-read' in flags:   # PY4e / PY4f: the fake applies a ban (--ban-bias) and logs each bias
            (fix / 'bias.jsonl').unlink(missing_ok=True)
            return 1, ['--did', '--bias-log', str(fix / 'bias.jsonl'), '--ban-bias'], ()
        return 1, ['--did'], ()
    raise ValueError(kind)


LOOP_ACT_KINDS = ('loop close', 'answer close', 'answer rewind', 'tool livelock', 'livelock close')


def loop_failures(by_id, flags=()):
    """The loop acts on the tools fixture: the livelock row (`loop`) is handled as a loop (early_cycles) and gets a loop close after
    its first call (the cycle runs through the calls and the tool's replies); no other row (none repeats anything) gets a loop act.
    With --answer-close (TL-gap) the livelock must END: a `tool livelock` read over the calls, the answer cue after it, the finish
    `stop` (not a length or a timeout), and no call dispatched after the livelock (the bound: 0, since after the cue Rollout.take
    returns before any dispatch and the answer ends within ANSWER_CLOSE_TOKENS)."""
    fails = []
    rec = by_id.get('loop')
    if rec is None:
        return ['loop: the livelock row is not in the records (the loop flags add it to the fixture)']
    evs = rec.get('events', ())
    calls = [e.get('at') for e in evs if e.get('kind') == 'tool call']
    closes = [e.get('at') for e in evs if e.get('kind') == 'loop close']
    if not int(rec.get('early_cycles') or 0):
        fails.append('loop: no exact cycle handled (early_cycles 0) on a reply repeating one call with one reply')
    if not closes:
        fails.append(f'loop: no loop close on the livelock ({len(calls)} calls)')
    elif not calls or closes[0] <= calls[0]:
        fails.append(f'loop: the first loop close (token {closes[0]}) comes before the first call ({calls[:1]})')
    if '--answer-close' in flags:
        k = next((i for i, e in enumerate(evs) if e.get('kind') == 'tool livelock'), None)
        if k is None:
            fails.append(f'loop: no tool livelock read over the calls ({len(calls)} calls)')
        else:
            after = [e.get('kind') for e in evs[k + 1:]]
            if 'tool call' in after:
                fails.append(f'loop: {after.count("tool call")} calls dispatched after the livelock (bound 0)')
            if 'answer close' not in after:
                fails.append(f'loop: no answer close after the livelock ({after})')
            if rec.get('finish') != 'stop':
                fails.append(f'loop: the livelock ended with the finish {rec.get("finish")!r}, not stop')
            if ((rec.get('tool_calls') or {}).get('livelock') or {}).get('act') != 'answer close':
                fails.append(f'loop: the record holds no livelock ended by the answer close ({(rec.get("tool_calls") or {}).get("livelock")})')
    for rid, r in by_id.items():
        if rid == 'loop':
            continue
        acts = [e.get('kind') for e in r.get('events', ()) if e.get('kind') in LOOP_ACT_KINDS]
        if acts or int(r.get('early_cycles') or 0):
            fails.append(f'{rid}: a loop act on a row with no repeat ({acts}, early_cycles {r.get("early_cycles")})')
    return fails


def code_ban_bias_failures(records, fix):
    """--code-ban on the code fixture: the fake's bias log shows the ban went out, one request of one token per `code ban` event,
    every bias at tir4b.CODE_BAN_BIAS (the fake's --ban-bias then writes the stored token after the banned one)."""
    bans = [e for r in records for e in r.get('events', ()) if e.get('kind') == 'code ban']
    log = Path(fix) / 'bias.jsonl' if fix else None
    if not log or not log.exists():
        # no ban asked, no request with a bias (modules-all-code: --code-answer writes at once, nothing is left to ban; RUN_ONLY)
        return [] if fix and not bans else ['the fake server wrote no bias log: no request carried the ban']
    reqs = [json.loads(x) for x in log.read_text(encoding='utf-8').splitlines() if x.strip()]
    bad = [q for q in reqs if (not q.get('channel') and q.get('n_predict') != 1) or any(float(v) != -100.0 for _, v in q.get('logit_bias') or ())]
    if len(reqs) != len(bans) or bad:
        return [f'the ban went out on {len(reqs)} requests for {len(bans)} `code ban` events ({len(bad)} not one token at -100)']
    return []


def repeat_ban_failures(by_id, fix):
    """--tool-repeat-ban 'step' on the fixture: the second call repeats the first exactly with the same reply (call 1 arms the ban),
    the third round's opening token is handed back and that one step is asked alone with the token banned; the fake (--ban-bias)
    writes the stored token after it, so no third call comes and the answer ends at 234. The fake's bias log proves the bias was
    sent: the opening token's bias on exactly one request per ban, each of one token, and on no other request."""
    fails = []
    rec = by_id.get('rep') or {}
    rb = (rec.get('tool_calls') or {}).get('repeat_ban')
    got = rb and (rb.get('mode'), rb.get('call'), rb.get('arms'), rb.get('bans'), rb.get('calls_after'))
    if got != ('step', 1, 1, 1, 0):
        fails.append(f'rep: the repeat ban is {rb!r}, not (step, armed at call 1, 1 arm, 1 ban, 0 calls after)')
    bans = [e for e in rec.get('events', ()) if e.get('kind') == 'tool repeat ban']
    if [(e.get('cut_tokens'), e.get('chosen') is not None) for e in bans] != [(1, True)]:
        fails.append(f'rep: the ban events are {json.dumps(bans)[:300]}, not one with one token cut and the chosen token recorded')
    text = rec.get('text') or ''
    boxed = '\\boxed{234}' in text
    if text.count('<tool_call>') != 2 or not boxed:
        fails.append(f'rep: {text.count("<tool_call>")} calls opened (2 wanted), the box at 234: {boxed}')
    for rid, r in by_id.items():
        if rid != 'rep' and [x for x in r.get('events', ()) if x.get('kind') in ('tool repeat ban', 'tool repeat armed')]:
            fails.append(f'{rid}: a tool repeat ban on a row with no repeated call')
    log = Path(fix) / 'bias.jsonl' if fix else None
    if log is None or not log.exists():
        return fails + ['the fake server wrote no bias log: no request carried a logit_bias']
    reqs = [json.loads(x) for x in log.read_text(encoding='utf-8').splitlines() if x.strip()]
    open_id = bans[0].get('token') if bans else None
    with_open = [q for q in reqs if any(int(t) == open_id for t, _ in q.get('logit_bias') or ())]
    if len(with_open) != len(bans) or any(q.get('n_predict') != 1 or q.get('logit_bias') != [[open_id, -100.0]] for q in with_open):
        fails.append(f"the opening token's bias went out on {len(with_open)} requests for {len(bans)} bans: "
                     f'{json.dumps(with_open)[:300]} (wanted one request of one token per ban, the bias -100 on that token alone)')
    return fails


# ---- one set ----------------------------------------------------------------------------------------------------------------------
def run_module_set(name, kind, flags, tok_dir, out, commit, fresh=False, tir4b=None):
    """One module set end to end (resumable: a pass for the same commit, flags and tokenizer is reused). Its result dict, status
    'pass', 'fail' or 'skipped'."""
    from tools.igc.preflight_stamp import flags_hash
    d = Path(out) / name
    res_path = d / 'result.json'
    key = dict(commit=commit, flags_hash=flags_hash(flags), kind=kind, tok=str(tok_dir))
    if res_path.exists() and not fresh:
        old = json.loads(res_path.read_text(encoding='utf-8'))
        if old.get('status') == 'pass' and all(old.get(k) == v for k, v in key.items()):
            old['resumed'] = True
            return old
    began = time.monotonic()
    own = own_flags(name)
    res = dict(key, name=name, flags=list(flags), own=own)
    why = requirements(kind, flags, tok_dir)
    if why is None:
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(str(tok_dir))
        fix = d / 'fixture'
        built = build_fixture(kind, flags, tok, fix)
        if isinstance(built, str):
            why = built
    if why is not None:
        res.update(status='skipped', detail='skipped: ' + why, seconds=round(time.monotonic() - began))
    else:
        n, server, sources = built
        run_flags = [w.replace('{fixture}', str(fix)) for w in flags]
        fails, _ = PF.run_synthetic(tok_dir, d, run_flags, server, n_answers=n, live=min(n, 4), tir4b=tir4b)
        ex = {}
        if (d / 'run' / 'records.json').exists() and (d / 'run' / 'report.json').exists():
            records = json.loads((d / 'run' / 'records.json').read_text(encoding='utf-8'))
            report = json.loads((d / 'run' / 'report.json').read_text(encoding='utf-8'))
            fails += value_failures(kind, records, report, run_flags, sources, fix=fix)
            ex = exercise(records, report, run_flags, own)
            fails += exercise_failures(ex, name, records)
        res['exercise'] = {f: dict(count=c, what=w) for f, (c, w) in ex.items()}
        res['server_args'] = server
        res.update(status='fail' if fails else 'pass', detail='\n  '.join(fails) if fails else
                   f'{n} answers, fake server {" ".join(server)}', seconds=round(time.monotonic() - began))
    d.mkdir(parents=True, exist_ok=True)
    res_path.write_text(json.dumps(res, indent=1), encoding='utf-8')
    with open(Path(out) / 'progress.jsonl', 'a', encoding='utf-8') as f:
        f.write(json.dumps(dict(name=name, status=res['status'], seconds=res['seconds'], time=time.strftime('%H:%M:%S'))) + '\n')
    return res


def describe(res):
    line = res['status'] + (' (resumed)' if res.get('resumed') else '') + f', {res.get("seconds")} s'
    if res['status'] == 'skipped':
        return line + ': ' + res['detail']
    parts = [f'{f}: ' + (f'exercised ({x["count"]} x {x["what"]})' if x['count'] else
                         f'run only ({RUN_ONLY[(res["name"], f)][0] if (res["name"], f) in RUN_ONLY else "no " + x["what"]})') for f, x in (res.get('exercise') or {}).items()]
    out = line + ('; ' + '; '.join(parts) if parts else '')
    if res['status'] == 'fail':
        out += ':\n    ' + str(res.get('detail'))[-2500:].replace('\n', '\n    ')
    return out
