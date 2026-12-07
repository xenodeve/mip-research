"""intervention_texts.py: every fixed string a mechanism can put into the stream, in one place, with its status under the rule of voice
(AGENTS.md, "The rule of voice: no intervention reads as someone outside telling the model; every one reads as the model wrote it
itself", developer 2026-11-26; CLAUDE.md 3b). Built without moving any string: each entry imports the constant (or renders the template
function with a sample) from where it lives. tools/test_rule_of_voice.py checks every General Style entry against the rule and fails on
a fixed string of the scanned modules that is not listed here, so no new text is added without a status.

Entry fields: name; text (the constant, or a sample rendered by the function that writes it); where (thinking, answer, system turn,
tool turn, prompt); flags (the tir4b flags that put it); status; source (module.name).

Statuses:
  GENERAL     the General Style: the text must read as the model's own (first person or plain mathematics);
  COMPARISON  a comparison arm only (an outside sentence kept to measure against the General Style, labelled so);
  PROFILE     a profile option (a hint: a sentence that names a method or opens a block; outside the General Style);
  TOOL        a tool's own turn (the reply or the description of a tool the model calls: not an intervention; stays plain);
  OUTSIDE     outside every arm (withdrawn, cancelled or superseded; kept in the code for replays and old arms);
  PROMPT      the question's prompt as the benchmark or the model card writes it (not an intervention).

KNOWN_FAILING: the General Style (and tool) entries that break the rule as written today, each with the proposed rewrite in the
model's own voice or a proposed status change; the test fails if a listed string passes, so a rewrite that lands removes its entry.
Empty since 2026-11-26: the four strings found failing were applied (LOOP_VALUE rewritten as `So ${expr} = {value}$.`; CORRECTION
made OUTSIDE, superseded by the step back; NOTHING one plain statement in every arm, the old message with an instruction gone;
NO_CODE `no code parameter`).
"""
from collections import namedtuple
from types import SimpleNamespace

from tools.igc import candidate_check, code_check, letters, loop_class, question_quote, sandbox_gate, search_steer, stream_readers, tir4b, \
    tool_dispatch
from tools.igc import tool_steer  # noqa: F401 - scanned for fixed strings (SCANNED); it puts none
from tools.igc.algorithm_track import Euclid
from tools.igc.factor_fact import _format_fact

GENERAL, COMPARISON, PROFILE, TOOL, OUTSIDE, PROMPT = ('General Style', 'comparison arm only', 'profile option', "a tool's own turn",
                                                       'outside every arm', "the question's prompt")
STATUSES = (GENERAL, COMPARISON, PROFILE, TOOL, OUTSIDE, PROMPT)

Entry = namedtuple('Entry', 'name text where flags status source')


def _fact(**f):
    return candidate_check.fact_line(SimpleNamespace(fact=f))


def _check_line_sample():
    v = candidate_check.check(r'Find $x$ if $2x + 3 = 7$.', '5')
    return candidate_check.check_line(v, '5', 'Let me check:') or ''


def _settle(cls, detail, question):
    try:
        return loop_class.settle(cls, detail, question) or ''
    except Exception:   # noqa: BLE001 - a sample the reader cannot take renders nothing
        return ''


ENTRIES = (
    # ---- the General Style's stack (smoke_l4.STACK and the gate's flags) -------------------------------------------------------------
    Entry('inline value', ' 480', 'thinking', ('--inline-calc', '--channel'), GENERAL, 'tir4b / mip_planner (the value after `=`)'),
    Entry('LOOP_CLOSE', tir4b.LOOP_CLOSE, 'thinking', ('--loop-close',), GENERAL, 'tir4b.LOOP_CLOSE'),
    Entry('CLOSE', tir4b.CLOSE, 'thinking', ('--execute',), GENERAL, 'tir4b.CLOSE'),
    Entry('ANSWER_CLOSE', tir4b.ANSWER_CLOSE, 'answer', ('--answer-close',), GENERAL, 'tir4b.ANSWER_CLOSE'),
    Entry('question line', '2 \\times 240 = 480\n', 'thinking', ('--question-line',), GENERAL, 'mip_planner.Planner.at_start'),
    Entry('closing line', '2 \\times 240 = 480\n', 'thinking', ('--closing-line',), GENERAL,
          'mip_planner.closing_line / tir4b.Rollout.closing_line_at_loop'),
    Entry('QUOTE', question_quote.QUOTE.format(expr='\\frac{3}{7}'), 'thinking', ('--question-quote',), GENERAL,
          'question_quote.QUOTE'),
    Entry('letter_line', letters.letter_line('banana', [('a', 3), ('b', 1), ('n', 2)]), 'thinking', ('--letter-count',), GENERAL,
          'letters.letter_line'),
    Entry('factor fact (prime)', _format_fact(97)[0], 'thinking', ('--factor-fact', '--algorithm-track'), GENERAL,
          'factor_fact._format_fact'),
    Entry('factor fact (factorization, gcd)', _format_fact(91, 35)[0], 'thinking', ('--factor-fact', '--algorithm-track'), GENERAL,
          'factor_fact._format_fact'),
    Entry('Euclid fact', Euclid(1071, 462, 0).fact, 'thinking', ('--algorithm-track',), GENERAL, 'algorithm_track.Euclid.fact'),
    Entry('closed equation (the corrected number)', '3 \\times 4 = 12', 'thinking', ('--closed-equation',), GENERAL,
          'stream_readers (closed_equation step back)'),
    Entry('fact_line (value)', _fact(form='value', expr='\\frac{3}{4}', stated='0.7'), 'thinking', ('--wrong-path fact',), GENERAL,
          'candidate_check.fact_line'),
    Entry('fact_line (identity)', _fact(form='identity', expr='x^2 - 1', stated='(x - 1)^2'), 'thinking', ('--wrong-path fact',),
          GENERAL, 'candidate_check.fact_line'),
    Entry('fact_line (domain)', _fact(form='domain', at={'x': '0'}, condition='\\frac{1}{x}'), 'thinking', ('--wrong-path fact',),
          GENERAL, 'candidate_check.fact_line'),
    Entry('fact_line (condition)', _fact(form='condition', at={'x': '2'}, rel='=', left='x^2 + 1', left_value='5', right='4',
                                         right_value='4'), 'thinking', ('--wrong-path fact',), GENERAL, 'candidate_check.fact_line'),
    # H12 (the third review of 2026-11-26): a false inverse modulo m, the product and its residue (a sample rendered from a check)
    Entry('fact_line (property)', candidate_check.fact_line(candidate_check.check('Find the inverse of $3$ modulo $7$.', '4', gate=False)),
          'thinking', ('--wrong-path fact', '--system-route'), GENERAL, 'candidate_check.fact_line'),
    Entry('line_fact', stream_readers.line_fact('3 \\times 4 = 13') or '', 'thinking', ('--wrong-path fact',), GENERAL,
          'stream_readers.line_fact'),
    # texts built at the point of use (the review of 2026-11-26, R14): each registered by the function that writes it, with a sample
    Entry('check_line (--wrong-path check)', _check_line_sample(), 'thinking', ('--wrong-path check',), GENERAL,
          'candidate_check.check_line'),
    Entry('line_check (--wrong-path check, a closed equation)', stream_readers.line_check('604023 = 21 \\times 86289', 'Let me check:')
          or '', 'thinking', ('--wrong-path check',), GENERAL, 'stream_readers.line_check'),
    Entry('route final answer', 'The final answer is $\\boxed{480}$.', 'answer', ('--system-route',), GENERAL,
          'tir4b.Rollout.write_final (route (a) at once after an empty thinking, route (b) the verified value)'),
    Entry('verified close at the cue', tir4b.ANSWER_CLOSE + '{480}$.', 'answer', ('--verified-close', '--exact-answer'), GENERAL,
          'tir4b.Rollout.write_final (via the cue)'),
    Entry('hand-off close exact', '\\boxed{3/7}', 'answer', ('--hand-off',), GENERAL, 'tir4b.Rollout (hand-off close exact)'),
    Entry('route (c) returned answer', _fact(form='condition', at={'x': '5'}, rel='=', left='2x + 3', left_value='13', right='7',
                                             right_value='7'), 'thinking', ('--system-route',), GENERAL,
          'tir4b.Rollout.return_false_answer (candidate_check.fact_line)'),
    Entry('LOOP_FENCE', tir4b.LOOP_FENCE, 'thinking', ('--loop-block',), GENERAL, 'tir4b.LOOP_FENCE'),
    Entry('FENCE', sandbox_gate.FENCE, 'thinking', ('--sandbox-open force',), GENERAL, 'sandbox_gate.FENCE'),
    Entry('FIRST_PERSON_FENCE', sandbox_gate.FIRST_PERSON_FENCE, 'thinking',
          ('--first-person-python start', '--first-person-python onset', '--first-person-python loop'), GENERAL,
          'sandbox_gate.FIRST_PERSON_FENCE'),
    Entry('WRITE_CONVENTION_THINK', tir4b.WRITE_CONVENTION_THINK, 'thinking', ('--write-convention think',), GENERAL,
          'tir4b.WRITE_CONVENTION_THINK'),
    Entry('LOOP_VALUE', tir4b.LOOP_VALUE.format(expr='2 \\times 240', value='480'), 'thinking', ('--loop-value',), GENERAL,
          'tir4b.LOOP_VALUE'),
    Entry('HAND_OFF', tir4b.HAND_OFF, 'thinking', ('--hand-off',), GENERAL, 'tir4b.HAND_OFF'),
    # MIP-Search (ruling 12, 2026-12-02): no fixed string; the atom of the store is steered as it stands, a line of its own, and an
    # atom that breaks this rule is declined at run time (search_steer.voice_breaks, the same patterns); the sample is invented
    # (tools/dk1/fixture.py)
    Entry('retrieved atom (sample)', search_steer.fact_line([search_steer.Atom('a', 'The mayor of Lumen Harbor is Tara Quill.')])[1]
          + '\n', 'thinking', ('--search-steer', '--channel', '--stream-detect'), GENERAL,
          'search_steer.fact_line (the top atom\'s sentence, no frame string)'),
    # MIP-Tools (2026-12-02): no fixed string. TL5 steers a tool's exact result as a value (a number, as `inline value`); TL4 puts the
    # call's opening token alone, the chat template's own mark (tool_dispatch.CallGrammar.open_mark), read from the model's data
    Entry('tool result value', ' 117', 'thinking', ('--tool-trust', '--channel'), GENERAL,
          'tool_steer.result_at (the result of a logged call, as a value)'),
    # the mini-sandbox, PY4 (2026-12-02): the box value steered where the model states the program's output (no frame string: the
    # value's repr, after the text of its token before it), and (c)'s final answer in the set's own declared form
    # (the sample is a string value: a list or dict value's own brackets read as the anchored bracket of TAG when the value is read
    # alone; they are Python notation, checked apart in tools/test_code_check.Voice)
    Entry('code output (sample)', " 'cab'", 'thinking', ('--code-check', '--code-steer', '--channel', '--stream-detect'), GENERAL,
          'code_check.CodeCheck (the box value\'s repr, no frame string)'),
    # V1 (--code-steer-close): the box value's repr and the rest of the model's own line after the value it stated (by the reader's
    # construction only wrappers, a period or nothing), through the line end; V2 / V3 steer the box value's repr alone
    Entry('code output with the line\'s end (sample)', " 'cab'`.\n", 'thinking', ('--code-steer-close',), GENERAL,
          "code_check.CodeCheck (the box value's repr, then the model's own text after its stated value)"),
    Entry('code raise / suppress (sample)', " 'cab'", 'thinking', ('--code-raise', '--code-repeat'), GENERAL,
          'mip_planner.Planner._code_slot (the box value\'s repr, no frame string)'),
    Entry('code answer (sample)', code_check.answer_text("'abc', 2", "'cab'"), 'answer', ('--code-answer',), GENERAL,
          'code_check.answer_text'),
    # PY4d (--code-return): the false side of a final answer the box proves false, put back in the thinking; Python notation, the
    # value as the answer wrote it, never the box value (tools/test_code_check.SendBack.test_voice checks lists and dicts too)
    Entry('code return (sample)', code_check.return_line("'abc', 2", "'bca'"), 'thinking', ('--code-return',), GENERAL,
          'code_check.return_line'),
    # ---- comparison arms ------------------------------------------------------------------------------------------------------------
    Entry('WRONG_PATH_SENTENCE', candidate_check.WRONG_PATH_SENTENCE, 'thinking', ('--wrong-path sentence',), COMPARISON,
          'candidate_check.WRONG_PATH_SENTENCE'),
    Entry('WRITE_CONVENTION_SYSTEM', tir4b.WRITE_CONVENTION_SYSTEM, 'system turn', ('--write-convention system',), COMPARISON,
          'tir4b.WRITE_CONVENTION_SYSTEM'),
    # ---- profile options (hints: a sentence that names a method or opens a block) ---------------------------------------------------
    Entry('OPEN_LINE', tir4b.OPEN_LINE, 'thinking', ('--force-after',), PROFILE, 'tir4b.OPEN_LINE'),
    Entry('HINT_OPEN', tir4b.HINT_OPEN, 'thinking', ('--hint-calc',), PROFILE, 'tir4b.HINT_OPEN'),
    Entry('TRUST', tir4b.TRUST, 'thinking', ('--hint-calc', '--trust-line cort'), PROFILE, 'tir4b.TRUST'),
    Entry('TRUST_LINES positive', tir4b.TRUST_LINES['positive'], 'thinking', ('--trust-line positive',), PROFILE,
          'tir4b.TRUST_LINES'),
    Entry('LOOP_HINT', tir4b.LOOP_HINT, 'thinking', ('--loop-hint',), PROFILE, 'tir4b.LOOP_HINT'),
    Entry('WHOLE_HINT', tir4b.WHOLE_HINT, 'thinking', ('--whole-hint',), PROFILE, 'tir4b.WHOLE_HINT'),
    Entry('WHOLE_HINT_PLAIN', tir4b.WHOLE_HINT_PLAIN, 'thinking', ('--whole-hint', '--whole-plain'), PROFILE,
          'tir4b.WHOLE_HINT_PLAIN'),
    Entry('PYTHON_TOOL description', tir4b.PYTHON_TOOL['function']['description'], 'system turn', ('--native-tool',), PROFILE,
          'tir4b.PYTHON_TOOL'),
    # ---- a tool's own turn ----------------------------------------------------------------------------------------------------------
    Entry('PYTHON_TOOL_PLAIN description', tir4b.PYTHON_TOOL_PLAIN['function']['description'], 'system turn',
          ('--sandbox-available tool',), TOOL, 'tir4b.PYTHON_TOOL_PLAIN'),
    Entry('AVAILABLE_FENCE', tir4b.AVAILABLE_FENCE, 'system turn', ('--sandbox-available fence',), TOOL, 'tir4b.AVAILABLE_FENCE'),
    # SE3's arm (b) (ruling 12: the opened call is a labelled comparison arm; fork_probe --kind search --arm call-bias / call-force):
    # the tool's line says what it is and how it is called, never when; the call's opening mark is the only token MIP steers
    Entry('SEARCH_TOOL description', tool_dispatch.SEARCH_TOOL['function']['description'], 'system turn',
          ('fork_probe --kind search --arm call-bias', 'fork_probe --kind search --arm call-force'), TOOL, 'tool_dispatch.SEARCH_TOOL'),
    Entry('search call open', '<tool_call>', 'thinking', ('fork_probe --kind search --arm call-bias', 'fork_probe --kind search --arm call-force'),
          COMPARISON, "fork_probe.build_search_rollout (the call's opening token alone, raised or forced)"),
    Entry('output_block', tir4b.output_block('12'), 'thinking', ('--execute',), TOOL, 'tir4b.output_block'),
    Entry('TOOL_TURN', tir4b.TOOL_TURN.format('12'), 'tool turn', ('--native-tool',), TOOL, 'tir4b.TOOL_TURN'),
    # the runner's reply when a run printed nothing, in every arm (--execute, --sandbox-available fence, the tool's reply under
    # --native-tool / --sandbox-available tool); the bracket is the runner's notation inside its own output block or tool turn
    Entry('NOTHING', tir4b.NOTHING, 'thinking', ('--execute', '--sandbox-available', '--native-tool'), TOOL, 'tir4b.NOTHING'),
    Entry('SPENT', tir4b.SPENT, 'thinking', ('--execute',), TOOL, 'tir4b.SPENT'),
    Entry('TOO_LONG', tir4b.TOO_LONG, 'thinking', ('--execute',), TOOL, 'tir4b.TOO_LONG'),
    Entry('NO_CODE', tir4b.NO_CODE, 'tool turn', ('--native-tool',), TOOL, 'tir4b.NO_CODE'),
    # ---- outside every arm ----------------------------------------------------------------------------------------------------------
    Entry('CORRECTION', tir4b.CORRECTION.format(expr='17 \\times 23', right='391', wrote='381'), 'thinking', ('--check-hand',),
          OUTSIDE, 'tir4b.CORRECTION (superseded by the step back on a false line, --wrong-path check; kept for old replays)'),
    Entry('GATE_OPEN', tir4b.GATE_OPEN, 'thinking', ('--verify-gate',), OUTSIDE, 'tir4b.GATE_OPEN (superseded by G10)'),
    Entry('LOOP_NUDGE', tir4b.LOOP_NUDGE, 'thinking', ('--candidate-close',), OUTSIDE,
          'tir4b.LOOP_NUDGE (superseded by --verified-candidate-close; L18 is a one-step ban, no text)'),
    Entry('settle (A)', _settle('A', '2 \\times 3 = 6', 'What is 2 x 3?'), 'thinking', (), OUTSIDE,
          'loop_class.settle (L9 cancelled; decide_sim probes only)'),
    Entry('settle (B)', _settle('B', '', 'What is 2 x 3?'), 'thinking', (), OUTSIDE, 'loop_class.settle'),
    # ---- the prompt -----------------------------------------------------------------------------------------------------------------
    Entry('MATH_TAIL', tir4b.MATH_TAIL, 'prompt', (), PROMPT, 'tir4b.MATH_TAIL (the model card\'s own math prompt)'),
)

# Module-level string constants of the scanned modules that are no text put into the stream (named, with the reason), so the
# completeness test can tell them from an unregistered text.
NOT_STREAM_TEXT = {
    'mip_planner._MUL': 'a regular-expression fragment (a multiplication sign), read, never written',
    'mip_planner._AT': 'a regular-expression fragment (where a step starts), read, never written',
    'letters._W': 'a regular-expression fragment (a word), read, never written',
    'candidate_check._ASK': 'a regular-expression fragment (the words of a request in a question), read, never written',
    'candidate_check._ASKV': 'a regular-expression fragment of the question grammar (the verbs of a request), read, never written',
    'candidate_check._LIST': 'a regular-expression fragment of the question grammar (a list of formulas), read, never written',
    'candidate_check._RESTR': 'a regular-expression fragment of the question grammar (a restricting word), read, never written',
    'candidate_check._V_POS': 'a regular-expression fragment of the canonical value form (a positive integer), read, never written',
    'candidate_check._DEFS_SENTENCE': 'a regular-expression fragment of the question grammar (a sentence of definitions), read, '
                                      'never written',
    'tir4b.CODE_KIND': "PY4's plan and event kind name (`code output`), never written into the stream",
    'code_check.KIND': "PY4's plan and event kind name (`code output`), never written into the stream",
    'code_check.FORM': "the trust gate's form name (`program output`), never written into the stream",
    'code_check.BAN_KIND': "PY4e's event kind name (`code ban`), never written into the stream: a ban inserts nothing",
    'code_check._CLOSERS': 'the characters that close a literal (a bracket or a quote), read by the ban, never written',
    'code_check._WS_ALL': 'the white space free inside brackets, read by PY4f\'s reading (code_check.reach), never written',
    'code_check._WS_TOP': 'the white space free at the top of a slot, read by PY4f\'s reading (code_check.reach), never written',
    'code_check._QUOTES':'the two quote characters, read by the ban (either stands for the other on the box value\'s side), never written',
    'code_check.MECHANISM': 'a mechanism name for the counts, never written into the stream',
    'code_check.RAISE_KIND': "PY4 (b) V2's plan and event kind name (`code raise`), never written into the stream",
    'code_check.SUPPRESS_KIND': "PY4 (b) V3's plan and event kind name (`code suppress`), never written into the stream",
    'code_check.RETURN_KIND': "PY4d's event kind name (`code answer returned`), never written into the stream",
    'search_steer.KIND':"the plan's and the event's kind name (`retrieved`), never written into the stream",
    'search_steer.DEFAULT_FEATURE': "the name of SE1's feature read by default (`out64`), never written into the stream",
    'tool_steer.OPEN_KIND': "the plan's kind name (`tool open`), never written into the stream",
    'tool_steer.BIAS_KIND': "the plan's kind name (`tool bias`), never written into the stream",
    'tool_steer.RESULT_KIND': "the plan's kind name (`tool result`), never written into the stream",
}

# The modules whose module-level string constants the completeness test scans.
SCANNED = ('tools/igc/tir4b.py', 'tools/igc/mip_planner.py', 'tools/igc/candidate_check.py', 'tools/igc/stream_readers.py',
           'tools/igc/sandbox_gate.py', 'tools/igc/question_quote.py', 'tools/igc/loop_class.py', 'tools/igc/letters.py',
           'tools/igc/factor_fact.py', 'tools/igc/algorithm_track.py', 'tools/igc/search_steer.py', 'tools/igc/code_check.py',
           'tools/igc/tool_steer.py')

# Entries that break the rule as written today, with the proposal (empty since 2026-11-26: see the module's docstring).
KNOWN_FAILING = {}
