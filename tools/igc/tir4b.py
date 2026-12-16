"""Qwen3.5-4B on vLLM with the sandbox rules of the Flash-Next engine, rebuilt here: the 4B fine-tune track (#288, PRD R13 layer 2).

Strata's engine runs only the Flash-Next family, so the 4B gets the same rules in Python, by the engine's own words and limits
(include/strata/program/igc_learned_diagnostic.hpp, include/strata/core/igc_sandbox_bridge.hpp):
- after `force_after` tokens of thinking a block opens at the next line end, once (`--igc-sandbox-after`, :552): forcing every N tokens looped;
- a block the model closes runs in the kernel and its output comes back inside the thinking (:460), whoever opened the block, so a fine-tuned
  model that opens its own blocks is measured by the same path;
- a run that finished and printed closes the thinking (`--igc-sandbox-close`, :512): with no close, sandbox alone cost 1.50x plain (#279);
- a thinking that loops is closed (`repeating`, the bench's copy of the engine's checks), and an end of turn inside the thinking after a run closes it.
Not here: MIP's inline arithmetic, which lives in the CUDA engine. Every text the runner put in is a span of the record, with its kind.

tir4b.py run --model M --rows R.jsonl --out DIR [--force-after 512] [--execute] [--close-fit] [--loop-close] [--samples K] [--seed S] [--ids]
tir4b.py math-train OUT.jsonl --n N [--levels 3,4,5] [--exclude ROWS.jsonl ...]     (on the VM: MATH train, never a test row)
tir4b.py keep DIR [DIR ...] --out TRAIN.jsonl [--max-len 32768]                      (the trajectory each question trains on)"""
import argparse, hashlib, json, math, os, random, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from pathlib import Path

OPEN_LINE = 'Need a short Python program here.\n\n```python\n'   # kOpenBlock, as text
# --verify-gate (round 9 P8): the question asks for every solution of an equation it gives; before the thinking closes, a program checks
# each candidate in the original equation (the engine's --igc-sandbox-gate, mip-research#8). The model writes the check and chooses the
# convention; software only runs it. Candidates kept from a step that adds roots (squaring, a branch) are what it catches.
GATE_OPEN = '\nBefore I answer, let me check each solution in the original equation with a short program.\n\n```python\n'
_ALL_SOLUTIONS = re.compile(r'\b(?:find|enter|determine|compute|list|give)\b[^.?]{0,40}?\ball\b[^.?]{0,40}?\b(?:solutions?|roots?|values?|'
                            r'real numbers?|numbers?|zeros?)\b|\bseparated by commas\b', re.I)
# What a finished run that printed nothing shows, in every arm: a plain statement of what happened, no instruction (the rule of voice,
# 2026-11-26: the runner's reply is the tool's own turn and stays plain; the bracket is the runner's notation inside its own output
# block, as SPENT and TOO_LONG, not a tag on tokens passed off as the model's). Before 2026-11-26 the runner without
# --sandbox-available said '[it ran and printed nothing: call your function and print the result]' (the engine's kNothingPrinted,
# Strata-xeno, still has that text); tools/igc/hypothesis_read.py reads both.
NOTHING = '[the run printed nothing]'
SPENT = '[no more runs]'
TOO_LONG = '[too long, not run]'
SHOWN = 1024   # kShownOutput, bytes
MAX_BLOCK = 2048   # kMaxBlockTokens
MAX_RUNS = 128   # kMaxRuns
CLOSE = '</think>\n\n'   # {kThinkClose, 271}
LOOP_CLOSE = '\n</think>\n\n'   # {198, kThinkClose, 271}
# --answer-close: a loop in the answer, after the thinking is closed, ends with the model's one final value instead of `stuck`. loop-lc (#307)
# closed 15 thinking loops, 12 then answered right; 3 carried the same doubt into the answer and looped there (an endless decimal
# `-5511170.918918...`, a recount of `19+1`), where nothing was left to close
# The cue ends before `{`: Qwen writes `{-` as one token, and after a cue ending in `{` 22 of 28 gold-negative values lost the minus
# (A100 bf16 and PC NVFP4 alike; dm_div_big-9977 boxed -70468 five times, then wrote 70468 after the cue). Round 9 (2026-11-09)
ANSWER_CLOSE = '\n\nThe final answer is $\\boxed'
ANSWER_CLOSE_TOKENS = 64   # the value after the cue; a value still going past this is no value
# --loop-value: the question's computation, put before a loop is closed. Plain mathematics in the model's voice (the rule of voice,
# 2026-11-26; before it: 'Computed exactly: ${expr} = {value}$', a statement about software).
LOOP_VALUE = 'So ${expr} = {value}$.'
# A tool livelock (modules plan TL-gap, 2026-12-03; TL3: one call repeated with one reply 278-882 times): the answer's call log ends
# in one exact cycle of calls, each the same tool, arguments and reply as the call one period back, so no round brings anything new.
# Its rounds are external_score.repeating's counts, the bench's exact-cycle check, fixed before TL3's answers were read: a round of at
# most LIVELOCK_SPAN tokens needs LIVELOCK_ROUNDS rounds, a longer round LIVELOCK_ROUNDS_LONG (repeating(): 20 for a period of 512
# tokens or less, 8 past it). A round's tokens: from the call one period back to this call's close, software's text included.
# The 8-round branch is read only on rounds the model wrote alone (L10, 2026-12-03): repeating() counts the length of a unit the
# model wrote, and a round that holds a put of software's other than the tool's reply (a loop close, a steered value) has a length
# software set (B1-M-022#0: each round ended by a thinking loop close at CHUNK, 1,088 tokens a round), so it needs LIVELOCK_ROUNDS.
LIVELOCK_ROUNDS, LIVELOCK_ROUNDS_LONG, LIVELOCK_SPAN = 20, 8, 512
CHUNK = 1024   # thinking tokens between two loop checks; the engine checks every 16, so a close can come up to this much later
CONTEXT = 262144   # the model card's native context, all of it (developer, 2026-11-03)
# Qwen's precise set for thinking (model card). Its general set adds presence_penalty 1.5, which vLLM counts per request: every block the runner
# answers starts a new request and would reset it, so an arm with blocks would sample differently from one without.
SAMPLING = dict(temperature=0.6, top_p=0.95, top_k=20, min_p=0.0, presence_penalty=0.0, repetition_penalty=1.0)
MATH_TAIL = '\n\nPlease reason step by step, and put your final answer within \\boxed{}.'   # the model card's own math prompt
# --native-tool: Qwen3.5's own tool format (the checkpoint's chat_template.jinja), not a fence the runner watches. The tool goes in the system
# turn, the model calls it after its thinking, the answer comes back as a user turn of <tool_response>, and a new thinking opens.
PYTHON_TOOL = dict(type='function', function=dict(
    name='python', description='Runs Python 3 code in a sandbox and returns what it prints. Use it to compute, check or search instead of '
                               'working numbers out by hand. Print every value you need.',
    parameters=dict(type='object', properties=dict(code=dict(type='string', description='The program to run.')), required=['code'])))
# --sandbox-available (2026-11-26; the developer's agreed direction, proposed, adopted as a rule only after the measurement it serves:
# docs/plans/2026-11-26-reasoning-guidance-lines.md): the Sandbox is made available and nothing more. The model is told the tool exists
# and how it is called; nothing says when to use it, which question needs it, or what to compute. PYTHON_TOOL above adds "Use it to
# compute, check or search instead of working numbers out by hand", which is advice on when to use it, so the availability arm uses
# this description instead. A block forced open with a sentence (--force-after), a hint (--hint-calc, --loop-hint, --verify-gate), a
# fence steered (--loop-block) and a close after a run (--close-fit, --close-repeat) are acts or hints, refused with it.
PYTHON_TOOL_PLAIN = dict(type='function', function=dict(
    name='python', description='Runs Python 3 code in a sandbox and returns what it prints.',
    parameters=dict(type='object', properties=dict(code=dict(type='string', description='The program to run.')), required=['code'])))
AVAILABLE_FENCE = ('A Python 3 sandbox is available. A block written as ```python ... ``` is run when the block is closed, and what '
                   'it prints is shown after it.')
# --write-convention (2026-11-26, AGENTS.md "The model may be led to write its mathematics in a form MIP reads" and "An intervention is
# written as the model's own thinking, not as a voice from outside"): the writing convention MIP's readers read, fixed before any data was
# read (docs/plans/2026-11-26-colab-session3-plan.md): a relation per line in LaTeX, an unknown introduced as `Let $x$ = ...`, a result
# stated as `$x = v$`. It names no method and no kind of question (tools/test_write_convention.py holds it to the same fixed word list
# as --sandbox-available's texts). `think` (the default): one first-person sentence at the start of the thinking, the model's own plan
# for its writing, steered through the channel under --channel (Planner.at_start) and written as the start of the thinking otherwise
# (Rollout.__init__); the model goes on from it. `system`: the same convention as a system line, the comparison arm only. Engine
# points: the chat template (where the thinking opens, read by thinking_opens) and, under --channel, a forced text at seq 0; nothing
# in the text or the code is written per model.
WRITE_CONVENTION_THINK = ('I will write each relation on its own line in LaTeX, introduce each unknown with "Let $x$ = ...", and state '
                          'each result as $x = v$.\n')
WRITE_CONVENTION_SYSTEM = ('Write each mathematical relation on its own line in LaTeX. Introduce each unknown as `Let $x$ = ...` and '
                           'state a candidate value as `$x = v$`.')
AVAILABLE_REFUSED = ('force_after', 'hint_calc', 'loop_hint', 'loop_block', 'verify_gate', 'close_fit', 'close_repeat')
TOOL_TURN = '<|im_end|>\n<|im_start|>user\n<tool_response>\n{}\n</tool_response><|im_end|>\n<|im_start|>assistant\n<think>\n'
NO_CODE = 'no code parameter'   # the tool's own error, plain, no advice (rule of voice, 2026-11-26; before: a bracket and an instruction)
_CODE = re.compile(r'<parameter=code>\n?(.*?)\n?</parameter>', re.S)
# --hint-calc: CoRT's hint-engineering (arXiv 2506.09820) at test time, START's Hint-infer (2503.04625). Where the model begins a tedious hand
# calculation, its line is taken back and CoRT's own hint opens a program; after a run that printed, CoRT's second hint answers the doubt that
# made the 4B re-check a sum ten times (r1 5456f419). The thinking goes on: no close, which FT1 learned as an early end.
HINT_OPEN = 'It looks tedious, and we can use python code to simplify the reasoning.\n```python\n'
TRUST = "We don't need to doubt the accuracy of python calculations.\n"
# --trust-line: lb1 (2026-11-04) put TRUST after every hinted program and the 4B still re-checked a printed -530 for 12,000 tokens (and a printed 320 ten times).
# Our own H-trust arms found that a line vouching for a value raises the re-check word (+22 to +35 points against a bare new line), and negated
# instructions can raise the thing they forbid (arXiv 2511.12381). 'none' leaves the line out; 'positive' is the sentence ATTC inserts when its confidence
# gate passes (arXiv 2604.08281, as the paper's Table 5 is reported to give it; ATTC gates it, this does not).
TRUST_LINES = {'cort': TRUST, 'positive': 'I have great confidence in the code above, I should believe the code execution result.\n'}
HINT_GAP = 1024   # thinking tokens between two hints
# --whole-hint: on Qwenputer's DeepMind rows the 4B cut each step into the pieces of its own method (a long division's `21 \div 19 =`), so a
# value put in at `=` came for a piece, in a form the method could not use, and looped. This opens the reply asking for the whole step as
# one expression; its value is computed whole, sign and uneven quotient included, as Qwenputer's model writes `48213 x 9917 =`.
WHOLE_HINT = 'Let me compute the whole expression exactly in one step:\n'
# --whole-plain: v1 above took base's 121 to 127 of 160 at 0.41x tokens, but lost 14 mul_div_multiple_longer rows: the model rewrote the
# question's plain nested expression as LaTeX \frac inside \frac in a $$ block with no `=`, so the whole was never computed. The question's
# own form is what the evaluator reads exactly (-303, 78 and 319 for three of those rows), so this asks for that form.
WHOLE_HINT_PLAIN = ('Let me write the whole calculation as one plain expression, with +, -, *, / and parentheses, in the order the question '
                    'gives, and compute it exactly:\n')
# --check-hand: what the model already worked out by hand is checked at the end of its line, and a wrong value is answered with the right
# one (developer, 2026-11-04). On 82 Base answers 462 of 8,924 hand values were wrong, 5.6 an answer; rewrites (`= 189 + 7 = 196`), rounding
# to the places written and a long division's uneven quotient digit are not wrong.
# The model met 'Correction: X = V, not W.' by redoing the work by hand, and got it wrong again as often as not (dm-check: 116 of 160
# against base's 121); the correction now says it was computed and is to be used, CoRT's answer to the same distrust.
# Outside every arm since 2026-11-26 (the rule of voice: a label, a statement about software and an instruction); superseded by the
# step back on a false line (--wrong-path check: the value steered, no sentence). Kept unchanged so old --check-hand replays match.
CORRECTION = 'Correction (computed exactly): {expr} = {right}, not {wrote}. Use {right} and go on.\n'
# --hand-off: the model only restating a value software gave it (`= -18` on every line, or `= -0.0000020186299999...` for -37/18329827)
# lost 28 of 160 DeepMind rows whose value was right in the text (pc4-whole). The restating line is cut and the model is led on to its
# answer; software does not write the answer (developer, 2026-11-04: rules in MIP first).
HAND_OFF = 'So the answer is '
_RESTATE = re.compile(r'\s*=?\s*\$?\s*(-?\d[\d,]*(?:\.\d+)?(?:/\d+)?)\s*\$?\s*\.?\s*')
_EXPANSION = re.compile(r'-?\d*\.\d{30,}')
# The puts that carry a program's own printed output (the model's program, run by the Sandbox): the only puts that are not an act of
# the gate (trust_gate.ACT_KINDS) and may still hold `\boxed{` (the program printed it). Rollout.inject.
_PROGRAM_OUTPUT_KINDS = frozenset({'output', 'tool response'})
# --loop-hint: 14 of the control's 16 misses on the r1 rows were loops, 13 of them mid-work, several of them searches by hand. A loop in the
# thinking is cut back to one round and a program opens to test the idea, LOOP_HINTS times; the next loop ends the answer as before.
LOOP_HINT = 'I keep going around the same idea. Let me test it with python instead.\n```python\n'
LOOP_HINTS = 3
CODE_KIND = 'code output'   # PY4's plan and event kind (tools/igc/code_check.KIND)
ROUTE_RETURNS = 2   # --system-route (c), --code-return: answers sent back to the thinking, at most; the bound --answer-rewind has in the stack
                    # (smoke_l4.STACK `--answer-rewind 2`), a bound on cost fixed before any data was read
LOOP_FENCE = '```python\n'   # --loop-block: the fence steered at a loop, nothing else (token channel phase 4)
# --candidate-close: a loop in the thinking with no final answer yet is cut back to one round and nudged, at most LOOP_NUDGES times (#304)
LOOP_NUDGE = '\nWait, let me rethink this derivation carefully.\n'
LOOP_NUDGES = 3
# --inline-calc: the ECHO_RUN-th value in a row for one expression, each within ECHO_GAP model tokens of the last, is left to the model (#301)
ECHO_RUN = 3
ECHO_GAP = 64
# The words the model should learn to write itself, as START's Hint-RFT keeps its hints in the text it trains on.
TRAIN_KINDS = ('forced open', 'close after a fitting result', 'hint open', 'trust hint', 'loop hint')
MASK_KINDS = ('output', 'inline value', 'logit value', 'tool response', 'hand check')   # what the kernel printed and the values software computed: read, never learned


def output_block(body):
    return '\n```output\n' + body + '\n```\n\n'


def shown_text(ok, shown):
    """What the model reads back, cut as the engine cuts it; a finished run that printed nothing shows NOTHING (every arm)."""
    body = shown or ''
    if ok and not body.strip():
        body = NOTHING
    data = body.encode('utf-8')
    return data[:SHOWN].decode('utf-8', 'ignore') if len(data) > SHOWN else body


JOIN_BIAS = -100.0   # --no-digit-join: a digit cannot follow a put that ends in one
BIAS_MAX = 1024      # vLLM 0.33's GPU sampler kills the engine on a logit_bias over this many tokens (#307: 1,106 ended all four A100 arms)
RECHECK_WORDS = {'wait', 'hmm', 'hmmm', 'verify', 'verifying', 'check', 'checking', 'double', 'recheck', 'rechecking', 'recalculate', 'recompute', 'again'}
# --tool-repeat-ban (MIP-Tools, 2026-12-03): the call's opening token after a call repeated an earlier one exactly with the same
# reply. Its trigger is the second identical call (N = 2), from the tools themselves, not from a count read in TL3: calc and lookup
# are pure functions of their arguments (tools/igc/tool_dispatch.py), so the first exact repeat whose reply equals the earlier one
# is the first call that is shown to bring nothing new, and every later identical call can only return it again (TL3's livelocks:
# 278-882 such calls). The value is JOIN_BIAS's, the bias this harness already uses for a token that must not come.
REPEAT_BAN_BIAS = -100.0
# PY4e --code-ban: JOIN_BIAS's value, the bias this harness uses for a token that must not come (llama.cpp applies the request's
# logit_bias before top_k / top_p, common/sampling.cpp at 1deefcca3, so a banned token is out before the candidates are cut)
CODE_BAN_BIAS = JOIN_BIAS
SUPPRESS_BIAS = -30.0  # added to those words' logits: -inf in NoWait, a finite number that no sampled logit climbs back from


def end_of_turn_id(tokenizer, eos=()):
    """The token that ends an assistant turn in this tokenizer's chat template (the review of 2026-11-26, R19): the template applied
    to a one-exchange conversation, the first special token after the assistant's text; else the tokenizer's end-of-sequence id, else
    the first of `eos`; None when none is known (then a write by software ends with no token of its own: the engine's stop ends it)."""
    try:
        text = tokenizer.apply_chat_template([{'role': 'user', 'content': 'q'}, {'role': 'assistant', 'content': 'zqzq'}],
                                             tokenize=False)
        after = text[text.rindex('zqzq') + 4:]
        special = set(getattr(tokenizer, 'all_special_tokens', ()) or ())
        for tok in sorted(special, key=lambda s: after.find(s) if s in after else 10 ** 9):
            if tok and tok in after:
                i = tokenizer.convert_tokens_to_ids(tok)
                if isinstance(i, int) and i != getattr(tokenizer, 'unk_token_id', None):
                    return i
                break
    except Exception:   # noqa: BLE001 - no chat template, or one this reading does not take
        pass
    e = getattr(tokenizer, 'eos_token_id', None)
    if isinstance(e, int):
        return e
    return next(iter(sorted(x for x in eos if isinstance(x, int))), None)


def _template_tokens(text, names):
    """The added tokens of `text` in order, read as a tokenizer splits added tokens out first: at each place the longest name that
    starts there (so `</think>` is never also counted as a `think>` or a shorter name inside it)."""
    names = sorted({t for t in names if t}, key=len, reverse=True)
    out, i = [], 0
    while i < len(text):
        hit = next((t for t in names if text.startswith(t, i)), None)
        if hit is None:
            i += 1
            continue
        out.append(hit)
        i += len(hit)
    return out


def think_close_id(tokenizer):
    """The token that closes the thinking, read from this tokenizer's own chat template (G14, finishing R19; the third review of
    2026-11-26, H10). The generation prompt is rendered twice, with the thinking turned off and turned on. A template with a thinking
    switch writes an empty thinking when it is off (`<think>\\n\\n</think>`), so the off rendering holds an added token more often than
    the on one; the close is the last such token in the off rendering. When the two renderings are the same, the template has no
    thinking switch (it ignores the keyword, as a Llama-3 or a ChatML template without thinking does): None, and no name is looked up,
    since a token named `</think>` in the vocabulary says nothing about what this template writes. When they differ and no added token
    accounts for the difference: None. Only a tokenizer with no chat template to render (the call raises) falls back to the token the
    Qwen templates name, `</think>`, looked up in this tokenizer; None when it is not there."""
    def valid(i):
        return i if isinstance(i, int) and not isinstance(i, bool) and i != getattr(tokenizer, 'unk_token_id', None) else None

    msgs = [{'role': 'user', 'content': 'q'}]
    try:
        off = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
        on = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=True)
    except Exception:   # noqa: BLE001
        # J9 (round 4): a template that renders without the keyword and refuses it (TypeError on `enable_thinking`) has no
        # thinking switch: None. Only when it does not render at all (no chat template) is the Qwen templates' name looked up
        try:
            plain = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        except Exception:   # noqa: BLE001 - no chat template to render: the name the Qwen templates use, if this tokenizer has it
            return valid(tokenizer.convert_tokens_to_ids('</think>'))
        return None if isinstance(plain, str) else valid(tokenizer.convert_tokens_to_ids('</think>'))
    if not isinstance(off, str) or not isinstance(on, str) or off == on:
        return None   # no thinking switch in this template
    names = list(getattr(tokenizer, 'all_special_tokens', ()) or ()) + list(getattr(tokenizer, 'added_tokens_encoder', {}) or {})
    off_toks, on_toks = _template_tokens(off, names), _template_tokens(on, names)
    extra = [t for t in set(off_toks) if off_toks.count(t) > on_toks.count(t)]
    if not extra:
        return None
    last = max(extra, key=lambda t: max(j for j, x in enumerate(off_toks) if x == t))
    try:
        return valid(tokenizer.convert_tokens_to_ids(last))
    except Exception:   # noqa: BLE001 - a name the tokenizer cannot look up
        return None


class Ids:
    """The special tokens of the 4B's tokenizer, looked up, never carried over from the Flash-Next pack."""
    def __init__(self, tokenizer, eos):
        self.think_close = think_close_id(tokenizer)          # G14: read from the chat template in hand first
        self.end_of_turn = end_of_turn_id(tokenizer, eos)   # R19: read from the chat template in hand, not named
        self.ends = {*eos} - {None}
        if self.end_of_turn is not None:
            self.ends.add(self.end_of_turn)
        lines = [tokenizer.encode(s, add_special_tokens=False) for s in ('\n', '\n\n')]
        self.lines = {t[0] for t in lines if len(t) == 1}
        self.fence = {i for i in range(len(tokenizer)) if '```' in tokenizer.decode([i])}
        if not self.fence or len(self.lines) != 2 or not isinstance(self.think_close, int):
            raise RuntimeError('tokenizer: no fence, line or </think> token')
        # repeating() and line_back() read 198 and 271 as the line ends, the Flash-Next pack's ids: a tokenizer with others would blind them
        self.same_lines = self.lines == {198, 271}
        self.equals = {i for i in range(len(tokenizer)) if tokenizer.decode([i]).strip() == '='}   # the tokens an inline value follows
        # --approx-put: `\approx` ends in the token `approx` (the 4B writes ` \` + `approx`), or `≈`; ` approx` (a word) is not one
        self.approx = {i for i in range(len(tokenizer)) if tokenizer.decode([i]) in ('approx', '≈', ' ≈')}
        # --relation-put: the tokens a relation other than `=` ends in (`\equiv`, `≡`, the words `is`, `equals`, ...); arrows are no
        # equality and are not read (tools/igc/relation_put.py)
        self.relations = {i for i in range(len(tokenizer)) if tokenizer.decode([i]).strip() in
                          ('equiv', '\\equiv', '≡', 'is', 'equals', 'gives', 'makes', 'yields', 'becomes')}
        # and after that put, one token may not carry the model's planned scale on: `\approx 4.2 \times 10^{6}` or `4.2 million` would read
        # `4228161 \times 10^{6}` (round 9: 74 scientific values, 1 scale word, after a readable `\approx`)
        self.approx_hold = {i for i in range(len(tokenizer)) if tokenizer.decode([i]).strip() in
                            ('\\', '\\times', '\\cdot', '*', '×', '·', 'million', 'billion', 'thousand', 'trillion', 'hundred', '%', '\\%')}
        # --suppress-recheck: the words a re-check starts with (NoWait / CGRS list, the same words the H-trust tests count)
        self.recheck = {i for i in range(len(tokenizer)) if tokenizer.decode([i]).strip().lower().rstrip('.,:!') in RECHECK_WORDS}
        # --no-digit-join: every token whose text starts with a digit, so none can run on a number software put
        self.digit_start = {i for i in range(len(tokenizer)) if tokenizer.decode([i])[:1].isdigit()}
        # and every token that starts a division with `/`: `-23/11 + 12/11 =` put `-1`, the model's planned `/11` read `-1/11` (#307, 121 of
        # 112,793 puts). Only `/` alone or before a digit, bracket, `-` or `\`: the 4B's vocabulary has 1,078 tokens starting with `/`, nearly
        # all code (`//`, `/**`), and holding them all broke vLLM's cap below (12 are left)
        self.slash_start = {i for i in range(len(tokenizer)) if self._division(tokenizer.decode([i]))}
        self.digits = frozenset(i for i in range(len(tokenizer)) if tokenizer.decode([i]) in tuple('0123456789'))   # --shape-cap
        self.point = {i for i in range(len(tokenizer)) if tokenizer.decode([i]) == '.'}   # `0` then `.75` read `0.75`: digits held after it
        self.tool_close = tokenizer.convert_tokens_to_ids('</tool_call>')
        try:   # TL6: the call's open mark as one token, read from the template's call grammar (None: no call form, or not one token)
            from tools.igc import tool_dispatch
            from tools.igc.syntax_guard import single_id
            g = tool_dispatch.grammar_for(tokenizer)
            self.tool_open = single_id(tokenizer, g.open_mark) if g is not None else None
        except Exception:   # noqa: BLE001 - a stand-in tokenizer with no template
            self.tool_open = None
        held = len(self.recheck | self.digit_start | self.slash_start | self.approx_hold)   # the most bias() ever asks for at once
        if held > BIAS_MAX:
            raise RuntimeError(f'tokenizer: bias() could hold {held} tokens, vLLM refuses more than {BIAS_MAX}')

    @staticmethod
    def _division(text):
        return text[:1] == '/' and (text[1:2] in ('', '(', '[', '{', '-', '\\') or text[1:2].isdigit())


class Arm:
    def __init__(self, force_after=0, execute=False, close_fit=False, loop_close=False, close_repeat=0, inline_calc=False, native_tool=False,
                 hint_calc=False, loop_hint=False, inline_plain=False, whole_hint=False, check_hand=False, whole_plain=False, hand_off=False, question_value=False,
                 trust='cort', logit_value=0.0, suppress_recheck=0, mathbackend=False, candidate_close=False, inline_style='general',
                 no_digit_join=False, guard_progress=False, answer_close=False, loop_value=False, early_cycle=False, shape_cap=0, cover_cap=0,
                 exact_answer=False, approx_put=False, answer_rewind=0, letter_count=False, verify_gate=False, question_quote=False,
                 channel=False, think_only=False, question_line=False, long_value=False, factor_fact=False, loop_trim=False, relation_put=False, suppress_wrong=False, loop_block=False,
                 verified_close=False, closed_equation=False, algorithm_track=False, repetend=False, steer_needed=False, closing_line=False,
                 two_evaluators=None, verified_candidate_close=False, wrong_path=None, sandbox_open=None, sandbox_available=None,
                 system_route=False, question_work=False, question_close=False, steer_close=False, search_bound=False,
                 search_steer=None, code_check=False, code_steer=False, code_answer=False, block_parse=False,
                 code_steer_close=False, code_raise=False, code_repeat=False, code_return=False,
                 tool_open=None, tool_trust=False, tool_repeat_ban=False, code_ban=False, code_ban_read=False,
                 first_person_python=None, turn_anchor=False):
        # the question's program as software's fixed computation (modules plan PY4, 2026-12-02; tools/igc/code_check.py): (a)
        # --code-check, a stated output checked against the box value (equal: the close; unequal: the box value steered), (b)
        # --code-steer, the box value steered where a stated output differs, (c) --code-answer, answered at once by software;
        # PY8 --block-parse counts the Python blocks of the thinking that do not parse. code_box: {row id: the box record}, set by main
        self.code_check, self.code_steer, self.code_answer, self.block_parse = code_check, code_steer, code_answer, block_parse
        # (b)'s variants (ruling 13, developer 2026-12-03; tools/igc/code_check.py): V1 --code-steer-close, the steered line carries
        # its end and is closed through the gate; V2 --code-raise, the box value raised at the call's output slot; V3 --code-repeat,
        # a value proved false stepped back on again (MAX_ACTS bounds it) and lowered at the later slots
        self.code_steer_close, self.code_raise, self.code_repeat = code_steer_close, code_raise, code_repeat
        # PY4d --code-return (ruling 13; the 2026-11-26 ruling on an answer software proves false): a final answer whose value the box
        # proves false is sent back to the thinking with the false side as its fact, at most ROUTE_RETURNS times
        self.code_return = code_return
        # PY4e --code-ban (ruling 15, developer 2026-12-04: "ban only the value proven false"): after `</think>`, where the reply
        # writes the answer value, the tokens that would spell a value the box proved false are banned (request logit_bias); nothing put
        self.code_ban = code_ban
        # PY4f --code-ban-read (ruling 15, as PY4e; modules plan PY4f): the same ban, its membership test the scorer's own reading
        # (code_check.CodeBanRead, code_check.reach) in place of PY4e's list of spellings; on alone or beside --code-ban (it wins)
        self.code_ban_read = code_ban_read
        self.code_box = {}
        # MIP-Tools TL4 / TL5 (2026-12-02; tools/igc/tool_steer.py): --tool-open None, 'bias' or 'force' (the call's opening token at the
        # line start where the thinking is about to state a value a listed tool returns); --tool-trust (a tool's exact result steered
        # where the thinking restates its quantity). Rows without tools: neither does anything
        self.tool_open, self.tool_trust = tool_open, tool_trust
        # --tool-repeat-ban (MIP-Tools, TL3's livelock, 2026-12-03): None (off), 'step' or 'rest'. A call that repeats an earlier call
        # of the answer exactly (tool and arguments) and got the same reply arms it. 'step' (the bare flag; L18's one-step ban of the
        # token that starts another round of an exact cycle, ruled 2026-11-26): the next time the model opens a call, that one step
        # is drawn again with the opening token banned, then nothing is banned. 'rest' (the first form): the opening token banned for
        # the rest of the answer from the first exact repeat on (Rollout.bias). True means 'step'
        self.tool_repeat_ban = 'step' if tool_repeat_ban is True else (tool_repeat_ban or None)
        # --search-steer (modules plan ruling 12, 2026-12-02): None or the retriever ('dk1', 'oracle', 'none'); the act is the stream
        # detector tools/igc/search_steer.SearchSteer (SE1's mark, the step back, the fact steered); recorded here for the reports
        self.search_steer = search_steer
        # --search-bound (loop plan, 2026-11-15): a trial division gone past the dividend's square root is over by mathematics; software
        # states the search's result exactly and the phase's close follows (tools/igc/search_bound.py)
        self.search_bound = search_bound
        # --steer-close (the developer, 2026-11-15, under --channel): after a fixed computation's value, `</think>` at a line end, raised
        # only when the model has it among its candidates (--steer-box, the box's value, withdrawn 2026-11-29)
        self.steer_close = steer_close
        # --question-close: the thinking is closed right after the question line (and its working): the fixed computation is software's,
        # the model writes the final answer (the developer, 2026-11-15); such answers are counted apart
        self.question_close = question_close
        self.question_work = question_work   # --question-work: after the question line, its working, one true `a op b = c` per operation
        self.two_evaluators = two_evaluators   # --two-evaluators: None (off), 'lenient' or 'strict'; every value a second evaluator agrees with (I9)
        # the developer's rulings of 2026-11-26 (stream readers on the channel; tools/igc/candidate_check.py, stream_readers, sandbox_gate):
        self.verified_candidate_close = verified_candidate_close   # B: a stated candidate checked true and whole closes the thinking
        self.wrong_path = wrong_path   # C: None or 'silent' / 'check' / 'fact' / 'sentence': a candidate or a line proved false is stepped back on
        self.sandbox_open = sandbox_open   # A: None or 'bias' / 'force': the Sandbox gate's `block would pay` opens a block
        # PY6b --first-person-python (developer, 2026-12-07): None or 'start' / 'onset' / 'loop': first-person voice token-stream
        # steering to open a Python block in thinking (Mode A: at start; Mode B: on loop_onset; Mode C: on manual trace loop)
        self.first_person_python = first_person_python
        # --turn-anchor (modules plan PY4f-tc, PB-37's second shape; off by default): the answer-turn loop reads (looping_now's window,
        # the Cover and line_back_due bases, the floors of rewind_answer and close_answer) start where the phase last became `answer`
        # (Rollout.answer_anchor), not after the last `</think>`: a reply that writes `</think>` once a round no longer restarts them
        # each round. The ban's key and reply slot, reopen_thinking's cut and the exact-answer box search stay on the last mark
        self.turn_anchor = turn_anchor
        # --sandbox-available: no act after a run either: a run that printed nothing is stated plainly (NOTHING), and a function
        # the model defined and did not call is not called for it (with_call is an act; 2026-11-26)
        self.sandbox_available = sandbox_available
        # --system-route (the developer, 2026-11-26: "what software can do at once, software does; who writes the answer is no
        # longer a restriction"): (a) a fixed computation read exactly is answered by software at once; (b) a verified candidate's
        # value is written as the final answer; (c) a final answer proved false goes back to the thinking with its fact
        self.system_route = system_route
        self.closing_line = closing_line   # --closing-line: under --channel + --loop-close, the fixed-question line steered before the loop close (I6)
        self.closed_equation = closed_equation   # --closed-equation: under --channel, a false closed equation stepped back and steered (D8 + D2)
        self.algorithm_track = algorithm_track   # --algorithm-track: under --channel, the algorithm tracker's fact and step numbers (S6, L5)
        self.repetend = repetend   # --repetend: under --channel, `p/q =` also allows the repeating notations of p/q (I2)
        self.steer_needed = steer_needed   # --steer-needed: under --channel, a value's first step left to the model when it is its top token (S3)
        self.verified_close = verified_close   # --verified-close (test only): the answer close boxes the model's own value of a fixed-computation question
        self.loop_block = loop_block   # --loop-block: under --channel with --execute, a thinking loop gets a code block's fence steered (phase 4)
        self.relation_put = relation_put   # --relation-put: under --channel, a value after `\equiv`, an arrow or `is`/`equals`/`gives` (soft; relation_put.py)
        self.suppress_wrong = suppress_wrong   # --suppress-wrong: under --channel, an `=` the echo guard leaves to the model: a number there is the value (soft)
        self.long_value = long_value   # --long-value: an exact value too long to be a step, put cut to 10 significant digits (P11)
        self.factor_fact = factor_fact   # --factor-fact: inject true primality / prime factorization (+ paired gcd) on Class D trial-division loops
        self.loop_trim = loop_trim       # --loop-trim: cut duplicate repeating rounds before </think> at loop close to stop loop carryover into the answer
        self.channel = channel   # --channel: values reach the model through the token channel (tools/igc/mip_channel.py), not as text
        self.question_line = question_line   # --question-line: the fixed-question line at the start of the thinking (put as text; steered under --channel)
        self.think_only = think_only   # --think-only: values only in the thinking, none in the answer (the General Style, 2026-11-12)
        self.question_quote = question_quote   # --question-quote: the question's words put back when the model's copy differs (P4, P5)
        self.verify_gate = verify_gate   # --verify-gate: an all-solutions question's candidates are checked by a program before the close (P8)
        self.approx_put = approx_put   # --approx-put: after `X \approx`, X's value to 10 significant digits (round 9 P11)
        self.answer_rewind = answer_rewind   # --answer-rewind N: an answer loop is cut out whole and resampled, N times, before the cue (P12)
        self.letter_count = letter_count   # --letter-count: the letters of a string the question writes out, counted, at the start (P7)
        self.exact_answer = exact_answer   # --exact-answer: the question's own computation, exact, is what the answer's box holds (round 9 form)
        self.cover_cap = cover_cap   # --cover-cap W: 97 % of the last W tokens repeat a 12-gram of the last 2,048: a loop (#307 round 8)
        self.shape_cap = shape_cap   # --shape-cap: a cycle of this many rounds with every number read as one token is a loop, progress or not (#307)
        self.early_cycle = early_cycle   # --early-cycle: the thinking is also read for a short exact cycle, every request (#307, V7)
        self.loop_value = loop_value   # --loop-value: before a loop is closed, the question's own computation, exact (#307)
        self.answer_close = answer_close   # --answer-close: a loop in the answer gets the final-answer cue and one value, not `stuck` (#307)
        self.trust = trust   # the line after a hinted program that printed: 'cort' (the original), 'none', 'positive'
        self.no_digit_join = no_digit_join   # --no-digit-join: the token after a put that ends in a digit starts with no digit (#307)
        self.guard_progress = guard_progress   # --guard-progress: the counting check lets a tail whose rounds are nearly all new go on (#307)
        self.suppress_recheck = suppress_recheck   # --suppress-recheck: this many steps after a value software gave, the re-check words' logits are lowered
        self.logit_value = logit_value   # --logit-value: the logit added to software's next value token while the model writes the value itself
        self.force_after, self.execute, self.close_fit, self.loop_close, self.close_repeat = force_after, execute, close_fit, loop_close, close_repeat
        self.inline_calc, self.native_tool, self.hint_calc, self.loop_hint = inline_calc, native_tool, hint_calc, loop_hint
        self.inline_plain, self.whole_hint, self.check_hand = inline_plain, whole_hint, check_hand
        self.whole_plain, self.hand_off, self.question_value = whole_plain, hand_off, question_value
        self.mathbackend, self.candidate_close = mathbackend, candidate_close
        if inline_style not in INLINE_STYLES:
            raise ValueError(f'--inline-style: one of {sorted(INLINE_STYLES)}')
        self.inline_style = inline_style


# --inline-calc: MIP Native's inline value (include/strata/core/igc_inline.hpp parse_inline / after_value) for a model the engine cannot run yet.
# When the reasoning writes an arithmetic expression and `=`, the value is computed exactly and put in, with the engine's ` (exact)`; the
# model never does the arithmetic itself. On 82 base answers the 4B wrote 7,283 such equations, 504 of them wrong, in 12 of its 24 misses.
_OPS = re.compile(r'[+\-*/^×÷·⋅−]|\\times|\\cdot|\\frac|\\div')


def with_call(code):
    """(code, name): a program that defines a function of no arguments and never calls it gets the call, and its value printed, as a notebook
    cell would show it. The 4B ended all 6 hinted programs of its first answer (r1 5456f419) with `def find_n(): ...` and no call: each printed
    nothing in 0.001 s, the model took the note to call it as a failure and went back to hand algebra, though the search would have printed
    1, 11, 37. A program that does not parse is left as written, so the run shows the model its error."""
    import ast
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return code, None
    called = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    top_calls = any(isinstance(s, ast.Expr) and isinstance(s.value, ast.Call) for s in tree.body)
    free = [s.name for s in tree.body if isinstance(s, ast.FunctionDef) and not (s.args.args or s.args.posonlyargs or s.args.kwonlyargs
                                                                                 or s.args.vararg or s.args.kwarg) and s.name not in called]
    if not free or top_calls:
        return code, None
    name = free[-1]
    return code + ('' if code.endswith('\n') else '\n') + f'\n_r = {name}()\nif _r is not None:\n    print(_r)\n', name


def vllm_refusal(context, most, bias):
    """Why vLLM would refuse this request, or None. The known limits only, each one met on a run: a replay never builds the request, so it
    checks them here (#307: a 1,106-token logit bias, over the cap of 1,024, ended all four A100 arms of the loop round within minutes).
    context: the tokens the request reads (prompt and answer so far)."""
    if most < 1:
        return f'max_tokens {most}: vLLM needs at least 1'
    if context >= CONTEXT:
        return f'{context} tokens read: the model holds {CONTEXT}'
    if bias and len(bias) > BIAS_MAX:
        return f'{len(bias)} logit bias tokens: vLLM refuses more than {BIAS_MAX}'
    return None


def loop_start(tokens, longest=4096):
    """Where the second round of the cycle that ends `tokens` begins, so a cut there keeps one round; None when the tail is no cycle of at
    least four rounds (a counting or line-back loop)."""
    for period in range(1, min(longest, len(tokens) // 2) + 1):
        if tokens[-1] != tokens[-1 - period]:
            continue
        i = len(tokens) - period - 1
        while i >= 0 and tokens[i] == tokens[i + period]:
            i -= 1
        if len(tokens) - (i + 1) >= 4 * period:
            return i + 1 + period
    return None


LOOP_TRIM_KINDS = ('loop close', 'closing line', 'loop trim')


def loop_trim_cut(e):
    """The tokens a --loop-trim cut dropped, read from the event that records it; 0 for any other event. The trim is recorded where
    the thinking loop's close is made: `cut_tokens` on the plain `loop close`, on the `closing line` steered before a close
    (--closing-line), or a `loop trim` event when the close waits for the question quote steered under --channel (Rollout.quote_at_loop;
    records before 2026-11-28 have no record on that path). A `loop close` carries `cut_tokens` only from the trim. Every trim counter
    reads through this (bed4_read, bed4_rows, integration_gate, detect_report)."""
    return int(e.get('cut_tokens') or 0) if e.get('kind') in LOOP_TRIM_KINDS else 0


def loop_rewind(tokens, longest=4096):
    """Where the first round of the cycle that ends `tokens` begins, so a cut there removes the whole loop; None when the tail is no
    cycle of at least four rounds. loop_start's cycle, one round earlier."""
    for period in range(1, min(longest, len(tokens) // 2) + 1):
        if tokens[-1] != tokens[-1 - period]:
            continue
        i = len(tokens) - period - 1
        while i >= 0 and tokens[i] == tokens[i + period]:
            i -= 1
        if len(tokens) - (i + 1) >= 4 * period:
            return i + 1
    return None


def tedious(expr, value):
    """Arithmetic worth a program: a number of three or more digits, three operators, or a value past 999. `1 + 1` is not."""
    return any(len(n) >= 3 for n in re.findall(r'\d+', expr)) or len(_OPS.findall(expr)) >= 3 or abs(Fraction(value)) >= 1000


# How a value is written where the model's own `=` may mean something else (work mod m, a long division, a quotient in a text that works in
# decimals). `general`, the default, writes what is true under every reading and guesses nothing, so it holds for any model and any
# question: `16807 \equiv 7`, `6 rem 1`, `239.1428...` (cut, not rounded). A model's profile instead writes the one form that model was
# measured to want there (developer 2026-11-06: keep the guesses, as the software optimised for that model):
#   mod        'both': the value and its residue | 'habit': the residue only where the model's latest `=` near there meant `≡`, else the value
#   remainder  'both': `q rem r` | 'quotient': q alone
#   decimal    'cut': cut to 4 places and marked `...` | 'rounded': rounded to 4 places, no mark
# The profiles were measured on stored answers (#306): Qwen3.5-4B on its seven control arms (563 rows) and four held-out arms (H1, 484 rows);
# DeepSeek-R1 and QwQ-32B on the H2 traces (630 rows). Those sets were used to write the guesses, so they measure the profiles in sample.
INLINE_STYLES = {
    'general': {'mod': 'both', 'remainder': 'both', 'decimal': 'cut'},
    # a family profile: the General Style, then at each decision point one of its true forms, chosen by simulation on the family's traces
    # (tools/igc profile_sim: tune half of Qwen3.5-4B's stored traces, checked on the other half and on Qwen3-235B). `forms` maps
    # (decision, latex, decimals) or decision to a form name of `true_forms`; a point the table does not name keeps the General form.
    # picked by pick_forms' fixed rule on the tune half (2026-11-06): a/b already in lowest terms gets no cut decimal, since Qwen went on
    # from it at 3-11 % of such points (tune 20/371; check 33/368, Qwen3-235B 7/153); every other point keeps the General form
    'qwen': {'base': 'general', 'mod': 'both', 'remainder': 'both', 'decimal': 'cut', 'forms': {'quotient-lowest': 'none'}},
    'qwen3.5-4b': {'mod': 'habit', 'remainder': 'quotient', 'decimal': 'rounded'},
    'deepseek-r1': {'mod': 'habit', 'remainder': 'quotient', 'decimal': 'rounded'},
    'qwq-32b': {'mod': 'habit', 'remainder': 'quotient', 'decimal': 'rounded'},
}


def _cut4(v):
    """The value cut, marked `...`: 4 places, or more under 0.001 so 4 significant digits show (`171/2221234 = 0.00007698...`, never
    `0.0000...`, which is true and carries no digit of the value)."""
    a = abs(v)
    places = 4
    if 0 < a < Fraction(1, 1000):
        places = 3 + len(str(a.denominator // a.numerator))   # leading zeros after the point, then 4 digits
    q = a.numerator * 10 ** places // a.denominator
    w, f = divmod(q, 10 ** places)
    return f"{'-' if v < 0 else ''}{w}.{f:0{places}d}..."


def _frac(v, latex):
    if v.denominator == 1:
        return str(v.numerator)
    sign = '-' if v < 0 else ''
    return f'{sign}\\frac{{{abs(v.numerator)}}}{{{v.denominator}}}' if latex else f'{sign}{abs(v.numerator)}/{v.denominator}'


def true_forms(expr, value, general, before):
    """(decision, {form: spelling or None for no put}) of every form true for the expression at a point where the General Style has a
    choice, or None. The decisions and their forms are the ones tools/igc profile_sim scores; a profile picks among them."""
    from fractions import Fraction as _F
    from tools.igc.mathexpr import simple_quotient
    line = before.rsplit('\n', 1)[-1]
    latex = '\\' in line or '$' in line
    if '≡' in general or '\\equiv' in general:
        return 'mod', {'both': general, 'value': re.match(r'(-?\d+)', general).group(1)}
    if '\\approx' in general or '≈' in general:
        e, d = re.split(r'\s*(?:\\approx|≈)\s*', general, 1)
        return 'decimal-root', {'both': general, 'exact': e, 'decimal': d}
    if not isinstance(value, _F) or value.denominator == 1:
        return None
    terminates = '/' not in spelled(value)
    if simple_quotient(expr) and not re.search(r'\\d?frac', expr):
        nums = [int(x) for x in re.findall(r'\d+', expr)]
        if len(nums) != 2:
            return None
        a, b = nums
        dec = spelled(value) if terminates else _cut4(value)
        if 'rem' in general:
            return 'quotient-division', {'rem': general, 'fraction': _frac(value, latex), 'decimal': dec}
        if math.gcd(a, b) > 1:
            return 'quotient-reduces', {'fraction': _frac(value, latex), 'decimal': dec}
        if terminates:
            return 'quotient-terminates', {'decimal': dec, 'fraction': _frac(value, latex)}
        return 'quotient-lowest', {'decimal': dec, 'none': None}
    forms = {'fraction': _frac(value, latex)}
    if terminates:
        forms['decimal'] = spelled(value)
    return 'rational', forms


def _guard(rollout, mechanism, expr, value, how='value'):
    """--two-evaluators (I9): tools/igc/second_eval.guard, imported only when the flag is on."""
    from tools.igc.second_eval import guard
    return guard(rollout, mechanism, expr, value, how)


def inline_found(before, whole=False, use_mathbackend=False, custom_ops=(), style='general'):
    """The General Style's put (`_inline_general`), then a family profile's choice of form at a decision point."""
    got = _inline_general(before, whole, use_mathbackend, custom_ops, style)
    table = INLINE_STYLES[style].get('forms')
    if not got or not table or whole or not use_mathbackend:
        return got
    from tools.igc.unified_detect import expression_before_with_mathbackend
    raw = expression_before_with_mathbackend(before)
    alt = true_forms(got[0], raw[1] if raw else None, got[1], before)
    if alt is None:
        return got
    decision, forms = alt
    line = before.rsplit('\n', 1)[-1]
    key = (decision, '\\' in line or '$' in line, re.search(r'(?<![\d.])\d+\.\d+', before[-600:]) is not None)
    pick = table.get(key, table.get(decision))
    if pick is None or pick not in forms:
        return got
    return (got[0], forms[pick]) if forms[pick] is not None else None


def _inline_general(before, whole=False, use_mathbackend=False, custom_ops=(), style='general'):
    """(expression, spelled exact value) for the arithmetic that ends the text before an `=`, or None. The expression is read by
    tools.igc.mathexpr in every form a model writes (LaTeX at any depth, Unicode, ASCII); it refuses a symbol (algebra), a word, a mixed
    number, a root or power that is not exact. When `use_mathbackend` is True, also resolves exact calls to the 6-module mathbackend
    (gcd, lcm, phi, C, P, catalan, derangements, modinv, 2x2 det). `whole`: the expression the --whole-hint asked for, whose value is
    given even as an uneven quotient, since it is the step itself, not a piece of the model's long division. `style`: a key of
    INLINE_STYLES, `general` unless the model is known."""
    from tools.igc.mathexpr import expression_before, simple_quotient
    st = INLINE_STYLES[style]
    if use_mathbackend:   # it reads mathexpr's expression too, and a longer one ahead of it: `\sqrt{2} \cdot 4 + 1` is not 5
        from tools.igc.unified_detect import expression_before_with_mathbackend
        found = expression_before_with_mathbackend(before)
    else:
        found = expression_before(before)
    if found is None:
        return (_tuple_found(before) or _pm_found(before) or _long_found(before)) if use_mathbackend else None
    expr, value = found
    said = spelled(value)
    if whole:
        return expr, said
    from fractions import Fraction as _F
    general = style == 'general' or INLINE_STYLES[style].get('base') == 'general'
    quotient = isinstance(value, _F) and value.denominator != 1 and simple_quotient(expr) and not re.search(r'\\d?frac', expr)
    if general and use_mathbackend and quotient:
        # the General Style: every uneven integer quotient gets a value true however `=` is read (#307), never a refusal by a habit
        said = _general_quotient(expr, value, before)
        if said is None:
            return None
    elif isinstance(value, _F) and value.denominator != 1 and value > 0 and simple_quotient(expr) and _lowest(expr) \
            and _REMAINDER_WORK.search('\n'.join(before.split('\n')[-2:])):
        # a long division wants its quotient: `13 \div 2 = 6` remainder 1. Where a remainder is being worked out the model wrote the
        # whole quotient 156 times in 165 (held-out) and 281 in 304 (seven 4B arms, #306). On this line or the one before only, and in
        # lowest terms: a divisibility check far from it writes `174/4 = 43.5`, and `10044 / 42 = 5022 / 21` reduces
        q, r = divmod(value.numerator, value.denominator)
        if st['remainder'] == 'quotient':
            return expr, str(q)
        latex = '\\' in before.rsplit('\n', 1)[-1] or '$' in before.rsplit('\n', 1)[-1]
        return expr, f'{q} \\text{{ rem }} {r}' if latex else f'{q} rem {r}'   # true however the `=` is read
    elif '/' in said and simple_quotient(expr) and not (use_mathbackend and _reduces(expr, before)):
        # an integer quotient that does not come out: the model is doing long division and wants a digit, not 21/19 (dm div_big). One
        # that reduces is a step of its own: `10044/42 = 1674/7`, `6/26 = 3/13` (ctrl traces of a100_262k)
        decimal = _quotient_as_decimal(expr, value, before, st['decimal']) if use_mathbackend else None
        if decimal is None:
            return None
        said = decimal
    if _decomposes(expr, value, before):
        return None
    residue = _mod_residue(value, before, st['mod'])
    if residue == '':
        return None   # `$2^{10} \equiv 1024 + 1 =`: a congruence with no modulus named, its residue cannot be told
    if residue is not None:
        return expr, residue
    if _bare(said) == _bare(expr):
        return None   # nothing new, and `= 15/13 = 15/13 = ...` looped until stuck; `9√2 -3 =` is `9*sqrt(2) - 3` (#306, R1)
    if re.fullmatch(r'\s*\(?\s*-?\d[\d,]*(?:\.\d+)?\s*\)?\s*', expr):
        return None   # a number alone: `m=4,512=8*64` is m=4 and 512, not 4512 (#306, R1)
    if _operand_of_more(expr, before):
        return None
    if _meant_otherwise(expr, value, before, general=general) or any(op in expr for op in custom_ops):
        # `5 * (3 * 1)` where the question defined `a * b = a - b`: no product (#306, held-out)
        return None
    return expr, said


_PM = re.compile(r'±|\\pm(?![A-Za-z])')


def _pm_found(before):
    """(expression, spelled value) for one `±` worked out as its two values a, b and written back as P ± Q (P = (a+b)/2, Q = (a-b)/2), the
    form the model keeps: `[6 ± sqrt(32)] / 2 = 3 ± 2√2`, `\\frac{16 \\pm \\sqrt{256 - 240}}{2} = 8 \\pm 2` (#306 held-out: 417 `=` after
    a `±`; the model wrote the simplified `±` form next, then the two values)."""
    from fractions import Fraction as _F
    from tools.igc import exactexpr
    from tools.igc.unified_detect import evaluate_exact
    line = before.rsplit('\n', 1)[-1].rstrip()
    s = line.rstrip(' $')
    cut = max([m.end() for m in re.finditer(r'(?<![<>!\\])=|\$|\\\(|\\\[|:\s|⇒|\\implies|\\Rightarrow', s)] + [0])
    expr = s[cut:].strip()
    if len(_PM.findall(expr)) != 1 or not re.search(r'\d', expr):
        return None
    if re.fullmatch(r'(?:±|\\pm)\s*-?\d+(?:\.\d+)?(?:\s*/\s*\d+)?', expr):
        return None   # `g=±1/2`: a value already
    vals = []
    for sign in '+-':
        v = evaluate_exact(_PM.sub(sign, expr), before)
        if v is None:
            return None
        vals.append(v if isinstance(v, exactexpr.Value) else exactexpr.Value.of(v) if isinstance(v, _F) else None)
    if None in vals:
        return None
    a, b = vals
    p, q = (a + b) * exactexpr.Value.of(_F(1, 2)), (a - b) * exactexpr.Value.of(_F(1, 2))
    try:
        if q.sign() < 0:
            q = -q
    except exactexpr.NotExact:
        return None
    if q == exactexpr.ZERO:
        return None
    latex = '\\' in line or '$' in line
    pm = ' \\pm ' if latex else ' ± '
    d = 1
    for c in list(p.t.values()) + list(q.t.values()):
        d = d * c.denominator // math.gcd(d, c.denominator)
    pn, qn = p * exactexpr.Value.of(d), q * exactexpr.Value.of(d)

    def sp(v):
        r = v.rational()
        t = spelled(r) if r is not None else exactexpr.spell(v, latex)
        return re.sub(r'\*?sqrt\((\d+)\)', r'√\1', t) if '√' in expr else t
    if p == exactexpr.ZERO:
        said = pm.strip() + ' ' + sp(q)   # `\pm \frac{5\sqrt{69}}{12}`
    else:
        body = sp(pn) + pm + sp(qn)
        said = body if d == 1 else (f'\\frac{{{body}}}{{{d}}}' if latex else f'({body})/{d}')
    return None if _bare(said) == _bare(expr) else (expr, said)


_DIVISION_WORK = re.compile(r'\brem\b|remainder|bring(?:s|ing)? down|long division|\bquotient\b|divisib|divides|divisor', re.I)


def _general_quotient(expr, value, before):
    """An uneven integer quotient in the General Style, the simplest value true however `=` is read (#307):
    - where a division is being worked as one (a remainder, a quotient, bringing down, a divisibility test, a `÷`), and the quotient is at
      least 1: `q rem r`, the quotient and what is left (`1302 / 9 = 144 rem 6`, `68 \\div 58 = 1 rem 10`);
    - one that reduces, or one whose signs simplify: that fraction (`10044/42 = 1674/7`, `-4 / -7 = 4/7`, `4 / (-3) = -4/3`);
    - one in lowest terms: its decimal, exact if it terminates (`174/4 = 43.5`), else cut to 4 places and marked (`21/19 = 1.1052...`).
    A proper fraction never gets `0 rem a`. Mod work (a quotient is an inverse there) is refused later, by `_meant_otherwise`."""
    nums = [int(x) for x in re.findall(r'\d+', expr)]
    if len(nums) != 2:
        return spelled(value)   # `99(1/18)` = 11/2: more than a quotient of two, its exact value
    a, b = nums
    line = before.rsplit('\n', 1)[-1]
    latex = '\\' in line or '$' in line
    near ='\n'.join(before.split('\n')[-2:])[-600:]   # this line and the one before: where the division is worked (#307)
    division = _DIVISION_WORK.search(near) or re.search(r'\\div|÷', expr) \
        or re.search(rf'(?<!\d){a}\d+\s*(?:/|\\div|÷)\s*{b}(?!\d)', before[-400:])   # the first piece of a long division of a{digits} by b
    worked = re.search(r'\\div|÷', expr) or re.search(r'bring(?:s|ing)? down|long division', near, re.I)
    # a long division's step may be under 1: `1 \div 2 = 0 rem 1` after bringing down. Never with a sign: the digits read here have none,
    # and `-1 \div 6 = 0 rem 1`, `20 \div (-8) = 2 rem 4` were false (#307 held-out audit)
    if division and value > 0 and not re.search(r'[-−]', expr) and (value > 1 or worked):
        q, r = divmod(a, b)   # the division as written: `10044 / 42 = 239 rem 6`
        return f'{q} \\text{{ rem }} {r}' if latex else f'{q} rem {r}'
    exact = spelled(value)
    if math.gcd(a, b) > 1 or re.search(r'/\s*\(?\s*[-−]', expr):
        return exact   # it reduces, or its signs do: the fraction is the computation
    if '/' not in exact:
        return exact
    return _cut4(value)


LONG_DIGITS = 10   # the precision of a value after `\approx` (P11, tools/igc/approx_put.py)


def _long_found(before):
    """(expression, value cut to LONG_DIGITS significant digits and marked `...`) for exact arithmetic too long to be written as a step
    (mathexpr's size limits: a decimal to a power, `1.01^{30}` a 61-digit fraction), or None. Read in mathexpr's wide mode, so only a
    value the normal read refused for its size reaches here. Cut toward zero, true read as the value cut to its places. Not an integer
    (its digits are the value, and a cut one is not a step), and only where ten digits reach the point and the first digit is within
    them, with a place after the point: 1e-4 <= |value| < 1e9."""
    from tools.igc.mathexpr import wide
    from tools.igc.unified_detect import expression_before_with_mathbackend
    with wide():
        found = expression_before_with_mathbackend(before)
    if found is None or not isinstance(found[1], Fraction) or found[1].denominator == 1:
        return None
    expr, value = found
    a = abs(value)
    if not Fraction(1, 10 ** 4) <= a < 10 ** 9:
        return None
    top = len(str(a.numerator // a.denominator)) - 1 if a >= 1 else -len(str(a.denominator // a.numerator))
    places = LONG_DIGITS - 1 - top
    digits = a.numerator * 10 ** places // a.denominator
    whole, frac = divmod(digits, 10 ** places)
    sign = '-' if value < 0 else ''
    if Fraction(digits, 10 ** places) == a:
        return None   # it ends within ten digits: a step holds it, and the normal read refused it for another reason
    return expr, f'{sign}{whole}.{frac:0{places}d}...'


def _lowest(expr):
    """The integer quotient `a / b` (or `a \\div b`) is written in lowest terms."""
    nums = [int(x) for x in re.findall(r'\d+', expr)]
    return len(nums) == 2 and math.gcd(*nums) == 1


def _tuple_found(before):
    """(expression, spelled value) for a point or vector worked out component by component, or None: `(5 -35/13, 12 -84/13) =` is
    `(30/13, 72/13)`, `M - A = (0, 1 - (-1.5), 0 - (-0.5)) =` is `(0, 2.5, 0.5)` (#306 held-out: 359 such `=` read nothing). Not after a
    letter: `g(0, 1/2)` is a function's value and `Q(2, 3)` names a point."""
    from fractions import Fraction as _F
    from tools.igc import exactexpr
    from tools.igc.unified_detect import evaluate_exact
    line = before.rsplit('\n', 1)[-1].rstrip()
    s = line.rstrip(' $')
    close = '\\right)' if s.endswith('\\right)') else ')' if s.endswith(')') else None
    if close is None:
        return None
    depth, j = 0, len(s) - len(close)
    open_at = None
    while j > 0:
        j -= 1
        ch = s[j]
        if ch in ')]}':
            depth += 1
        elif ch in '([{':
            if depth == 0:
                open_at = j if ch == '(' else None
                break
            depth -= 1
    if open_at is None:
        return None
    start = open_at - 5 if close == '\\right)' and s[:open_at].endswith('\\left') else open_at
    head = s[:start]
    if re.search(r'[A-Za-z_\d]$|\\[A-Za-z]+$', head) and not re.search(r'\\(?:cdot|times|quad|left)$', head):
        return None   # a call or a point's name, glued to its bracket: `g(0, 1/2)`, `Q(2, 3)`; `= (` or `$(` is a vector
    if re.search(r'(?<![A-Za-z])[A-Z]\s+$', head):
        return None   # `Q (2, 3)`: a point's name and a space
    inner, parts, depth, cur = s[open_at + 1:len(s) - len(close)], [], 0, ''
    for ch in inner:
        if ch in '([{':
            depth += 1
        elif ch in ')]}':
            depth -= 1
        if ch == ',' and depth == 0:
            parts.append(cur)
            cur = ''
        else:
            cur += ch
    parts.append(cur)
    if len(parts) < 2 or len(parts) > 6 or any(not p.strip() for p in parts):
        return None
    if all(re.fullmatch(r'\s*-?\d+(?:\.\d+)?\s*', p) for p in parts):
        return None   # a point already: nothing to work out
    latex = '\\' in line or '$' in line
    said = []
    for p in parts:
        v = evaluate_exact(p, before)
        if v is None:
            return None
        if isinstance(v, exactexpr.Value):
            q = v.rational()
            said.append(spelled(q) if q is not None else exactexpr.spell(v, latex))
        elif isinstance(v, _F):
            said.append(spelled(v))
        else:
            return None
    expr = s[start:]
    out = '(' + ', '.join(said) + ')'
    return None if _bare(out) == _bare(expr) else (expr, out)


def _bare(s):
    """A spelling with its spacing, brackets, braces, `*` and `\\` taken out and `√` written `sqrt`: two spellings of one written form."""
    return re.sub(r'[\s(){}*\\]', '', s.replace('√', 'sqrt').replace('\\sqrt', 'sqrt'))


# words that make what follows the argument of a function or an exponent, whose own value is not the step: `cube root of 8^26 =
# 8^(26/3)`, `√2 raised to (3*0 -1) = √2^(-1)` (R1 traces, #306 held-out). Not `multiply by`, `divide by`, `times`, `over`: there the
# model names the step and then works out its operand, `Divide by $2-1 = 1$`, `multiply by $7 \times 2 = 14$` (60 such puts agreed)
_OPERAND_WORDS = re.compile(
    r'(?:\b(?:\w+th|square|cube)\s+root|\broot|\blog(?:arithm)?|\bln|\bsine|\bcosine|\btangent|\bfloor|\bceiling|\babsolute\s+value'
    r'|\bfactorial|\breciprocal|\binverse|\bhalf|\bthird|\bquarter|\bdouble|\bnegative)\s+of(?:\s+the)?'
    r'|\braised\s+to(?:\s+the(?:\s+power(?:\s+of)?)?)?|\bto\s+the\s+power(?:\s+of)?', re.I)


def _operand_of_more(expr, before):
    """The expression is a piece of a longer one the text began before it, so its own value is not what `=` gives:
    - a word that makes it an argument or an exponent: `cube root of 8^26 =`, `raised to (3*0 -1) =`;
    - a bracket that counts what a word names: `14 boys (10+4) +18 girls (12+6)=32` sums the counts, not 12+6;
    - a number, its sentence's period and the next sentence: `A=24:576.5*7*6=210` is 24^2 = 576 and its digits' product."""
    line = before.rsplit('\n', 1)[-1].rstrip()
    e = expr.strip()
    at = line.rfind(e)
    if at < 0:
        return False
    head = re.sub(r'[\s$]+$|\\\($|\\\[$', '', line[:at]).rstrip()
    if re.search(rf'(?:{_OPERAND_WORDS.pattern})$', head, re.I):
        return True
    count = re.search(r'(?<![\w.])\d+\s+([A-Za-z]{3,})$', head)
    if count and re.fullmatch(r'\([^()]*\)', e) and count.group(1).lower() not in _LINK_WORDS:
        return True   # not `z1 z2 approaches (-0.5)(-1)`, `61 or (26)/2`, `6^9 is (2*3)^9`
    return _glued_period(e)


# words between a number and a bracket that link a statement rather than name what the number counts
_LINK_WORDS = {'and', 'are', 'was', 'were', 'the', 'then', 'becomes', 'gives', 'equals', 'from', 'than', 'with', 'into', 'times',
               'plus', 'minus', 'over', 'divided', 'multiplied', 'approaches', 'yields', 'makes', 'leaves', 'means'}


def _glued_period(e):
    """`576.5*7*6`: a number, its sentence's period, and its digits' product."""
    glued = re.match(r'(\d{2,})\.(\d)((?:\s*[*×x+]\s*\d(?!\d))+)', e)
    return bool(glued) and list(glued.group(1)) == [glued.group(2)] + re.findall(r'\d', glued.group(3))


_REMAINDER_WORK = re.compile(r'\brem\b|remainder|bring(?:s|ing)? down|long division', re.I)
# the modulus a line works in: `≡ 7 mod 25`, `\pmod{29}`, `(mod 11)`, `mod25`
_LINE_MODULUS = re.compile(r'(?:\\pmod\s*\{?\s*|\\bmod\s*\{?\s*|\(\s*mod\s*|\bmod(?:ulo)?\s*)\$?(\d+)')


def _decomposes(expr, value, before):
    """The expression rewrites the number its chain opened with: `601 = 560 + 41 =`, `225 = 15^2 = (3 \\times 5)^2 =`. Its value is that
    number, already written; the model is taking it apart (for a remainder, a factorisation), not computing (#306: 45 such `=` in the
    mod-work refusals, the model wrote the next piece of the decomposition in every one)."""
    line = before.rsplit('\n', 1)[-1]
    at = line.rfind(expr.strip())
    if at < 0:
        return False
    head = line[:at]
    cut = max(head.rfind(c) for c in '$:;(') if not head.rstrip().endswith('(') else -1
    parts = head[cut + 1:].split('=')
    if len(parts) < 2:
        return False
    m = re.fullmatch(r'\s*(-?\d[\d,]*(?:\.\d+)?)\s*', parts[0])
    from fractions import Fraction as _F
    return bool(m) and isinstance(value, _F) and _F(m.group(1).replace(',', '')) == value


def _mod_residue(value, before, how='both'):
    """On a line that works mod m, an integer outside 0..m-1. `both` (the general style) writes the value and its residue, true however
    the model's `=` is read: `7^4*7 = 16807 \\equiv 7`, `4 \\times 2 = 8 \\equiv 3`. `habit` (a model's profile) writes the residue alone
    where the model's latest `=` near there already meant `≡` (`7^4=(7^2)^2=(-1)^2=1 mod25`, R1 and QwQ), else nothing here, so the
    value goes in (`6*24=144≡144-4*29`, 4B)."""
    from fractions import Fraction as _F
    if not isinstance(value, _F) or value.denominator != 1:
        return None
    lines = before.split('\n')
    line = lines[-1][-500:]
    near = '\n'.join(lines[-2:])[-700:]   # `Work $\pmod{13}$.` then `$(2^4)^2 = 3^2$` on the next line
    mods = [int(x) for x in _LINE_MODULUS.findall(near)]
    if re.search(r'\bparity\b', line, re.I):
        mods.append(2)   # `The parity is $1 + 1 = 0$` (contest-ab7dcc84)
    if not re.search(r'≡|\\equiv|\\pmod|\bmod\b|mod\s*\d|\bparity\b', line, re.I):
        return None   # the line itself works mod m: `Number of such u is 81 - 27 = 54` after a line mod 27 counts, it does not reduce
    if not mods:
        return '' if re.search(r'≡|\\equiv', line) else None
    m = mods[-1]
    if m < 2 or 0 <= value < m:
        return None
    # the residue only where the model has already written `=` for `≡` near here: `7^4=(7^2)^2=(-1)^2=1 mod25`. Elsewhere it writes the
    # full value and then reduces it, `$4 \times 2 = 8 \equiv 3 \pmod 5$`, `6*24=144≡144-4*29`, and a residue there is a false equation
    # (seven 4B arms: 4 \times 2 = 3 was put 9 times on such lines, #306)
    if how == 'both':
        eq = ' \\equiv ' if '\\' in line or '$' in line else ' ≡ '
        return f'{value}{eq}{value % m}'
    if re.search(r'\bparity\b', line, re.I):
        return str(value % 2)   # the line says what its `=` means
    return str(value % m) if _eq_means_congruence(near, m) else None


def _eq_means_congruence(text, m):
    """Whether the model's latest `=` in `text` that tells links an expression to its residue mod m rather than to its full value past m."""
    from tools.igc.mathexpr import evaluate, expression_before
    last = None
    for e in list(re.finditer(r'(?<![<>!=\\])=(?!=)', text))[-10:]:
        got = expression_before(text[:e.start()])
        # what the model set it equal to: a number or an expression, up to the next relation or the end of the statement
        right = re.split(r'(?<![<>!=\\])=|≡|\\equiv|\\pmod|\bmod\b|mod\s*\d|\$|,\s|;|\.\s|\.$|\n|\\quad|\\text|\?', text[e.end():], 1)[0]
        w = evaluate(right.strip()) if right.strip() else None
        if not got or w is None or not hasattr(got[1], 'denominator') or got[1].denominator != 1 \
                or not hasattr(w, 'denominator') or w.denominator != 1:
            continue
        v, w = got[1].numerator, w.numerator
        if w == v and not 0 <= v < m and re.fullmatch(r'\s*-?\d+\s*', right):
            last = 'full'      # `7^2=49`, then `≡ -1`: the full value written out (a rewrite `7^5=7^4*7` says nothing)
        elif w != v and (v - w) % m == 0:
            last = 'residue'   # `(7^2)^2=(-1)^2`, `23^4=4^2`
    # the latest use decides: R1 writes a small power out (`7^2=49≡-1`) and then works in residues
    return last == 'residue'


# the words of a long division, and its written layout `114)62838630` (divisor, bracket, dividend: the soft replay of 2026-11-23 met it
# with `60 / 114 is 0`, the step's quotient digit)
_LONG_DIVISION = re.compile(r'\brem\b|remainder|bring(?:s|ing)? down|long division|\bquotient\b|\bcarry\b|\bborrow|\bdigit|\bcolumn'
                            r'|(?<![\w(])\d+\s?\)\s?\d{3,}', re.I)
_MOD_WORK = re.compile(r'\\equiv|≡|\\pmod|\\bmod|\bmod(?:ulo)?\b', re.I)
_CUT_REPEATING = re.compile(r'(?<![\d.])\d+\.\d*?(?:(\d)\1{2,}|33|66)(?!\d)')
_COLUMN = re.compile(r'\d{3,}\s*[-+−]\s*\d{3,}\s*\$?\s*[:.]?\s*\n')   # a written sum or difference set out on a line of its own
_PLACE = re.compile(r'\b(?:units|ones|tens|hundreds|thousands)\s*(?:digit|place|column)?\s*:', re.I)
_COINS = re.compile(r'\b(?:coins?|notes?|bills?|stamps?|cents?)\b', re.I)
_AS_COUNT = re.compile(r'\s*\d+\s*(?:\\times|\\cdot|\*|×)\s*\d+(?:\s*\+\s*\d+(?:\s*(?:\\times|\\cdot|\*|×)\s*\d+)?)*\s*')


# a verb of belief or report governs the clause: what follows is what someone thought or wrote, true or not
_REPORTED = re.compile(r'(?i)\b(?:thought|believed|assumed|guessed|supposed|misread|mistook|mistakenly|claimed'
                       r'|(?:I|we|you)\s+(?:had\s+|have\s+)?(?:wrote|written|calculated|computed|said|got|had|found|interpreted|did))\b')


def _meant_otherwise(expr, value, before, general=False):
    """The value is right for the text but not for what the model is doing there (#306, the inline audit over seven stored control arms):
    - a long division's step wants its digit: `1 \\div 2 = 0` (rem 1), `5 \\div 2 = 2` with a remainder of 1, not 0.5 or 2.5;
    - a column of a subtraction borrows: `0-9 = 1` (borrow from 7), not -9;
    - in work mod m a quotient is a product by an inverse: `3/2 = 3 \\cdot 3 = 9 \\equiv 4`, not 1.5;
    - a cut repeating decimal means its fraction: `(0-1)/(3-1.66) = -1 / (4/3)`, not -50/67."""
    from fractions import Fraction as _F
    from tools.igc.mathexpr import simple_quotient, moduli_in
    q = value if isinstance(value, _F) else None
    recent = before[-600:]
    line = before.rsplit('\n', 1)[-1]
    if q is not None and q.denominator != 1 and simple_quotient(expr) and _LONG_DIVISION.search(recent) and not general:
        return True   # the General Style writes `q rem r` there instead (_general_quotient)
    # one column of a written sum or difference: `$106029 - 76230$.` on a line above, then `$5-9=6$ (borrow)`, `$12 - 2 = 0$`. A column
    # gives a digit; a value under 0 or past 9 is a borrow or a carry the model is about to write
    column = _LONG_DIVISION.search(recent) or _COLUMN.search(before[-400:])
    # `0-1-8` takes the borrow from the column before it (`10^-6: $0-1-8 = 9-8 = 1$`, held-out a100r4 seal1)
    # a carry is written after its sum (`7+9=16`, then `write 6 carry 1`: the model wrote the sum in 1,520 of 1,540 such `=`, held-out);
    # a borrow is not: `0-9 = 1`
    if q is not None and column and re.fullmatch(r'\s*\d{1,2}(?:\s*[-−+]\s*\d{1,2}){1,2}\s*', expr) and q < 0:
        return True
    if _PLACE.search(line) and not general:
        return True   # `Tens: $3 + 8 + 4 + 6 + 2 + 3 + 2 = 30$`: a column of a sum, its carry added in the head. The General Style
        # writes the sum of what is written (28), true as written; the model adds its carry to it
    if (q is None or q.denominator != 1) and _MOD_WORK.search('\n'.join(before.split('\n')[-2:])):
        return True   # `$3/2 = 3 \cdot 3$` mod 7: a quotient is a product by an inverse there
    # a mod word further back no longer refuses: past it the model wrote the plain value in 1,531 of 1,982 `=` (held-out) and 814 of
    # 1,152 (seven 4B arms); on the line itself `_mod_residue` gives the residue where the model's `=` means `≡`
    if _COINS.search(recent) and _AS_COUNT.fullmatch(expr.strip(' $')):
        return True   # `$f(25) = 2 \times 10 + 5 \times 1 = 7$` coins: a count, not the value 25
    if _REPORTED.search(re.split(r'[.!?;](?=\s)', line)[-1]):
        return True   # `Maybe I thought $2 \times 5 =` 6, `earlier I calculated $X =`: the clause reports what was believed or written,
        # not an equality; a value put there changes the report (token channel, 2026-11-24)
    if re.fullmatch(r'[^()]*[+\-−][^()]*\s/\s*\d+\s*', expr):
        return True   # `400 - 1500 + 1080 / 27 = -120/27`: the numerators over 27, the brackets left out
    return _CUT_REPEATING.search(expr) is not None


def _reduces(expr, before=''):
    """An integer over an integer with a common factor: its lowest terms are news. Not in a long division or a divisibility test, which
    want a digit or a decimal: `$70 / 6 = 11$ rem 4` after `Let's check $70308 / 6$`, `1302 / 9 = 144.66` after `divisible by` (ctrl traces
    of a100_262k: 50 reductions the model wrote, 8 places it wanted the quotient). Not with `\\div` (`68 \\div 58 = 1`, a long division in
    dm div_big), nor where the recent text works in decimals: over seven control arms the model wrote the fraction 497 times and a
    decimal 197, and with no decimal in the 600 characters before, 382 against 89."""
    if re.search(r'\\div|÷', expr):
        return False
    nums = [int(x) for x in re.findall(r'\d+', expr)]
    if len(nums) != 2 or math.gcd(*nums) == 1:
        return False
    a, b = nums
    recent = before[-400:]
    if re.search(r'\brem\b|remainder|long division|divisib|divides|\bdigit', recent, re.I):
        return False
    # decimals before no longer stop it: there the model still wrote the reduced fraction 159 times and a decimal 105 (#306, seven 4B
    # arms and the held-out traces; `11718/294 = 1674/7`)
    return not re.search(rf'(?<!\d){a}\d+\s*(?:/|\\div|÷)\s*{b}(?!\d)', recent)   # the first piece of a long division of a{digits} by b


def _quotient_as_decimal(expr, value, before, how='cut'):
    """An integer quotient that does not come out, given as a decimal where the model wants one, else None:
    - a divisibility test: `Is 4 a divisor of 174? $174/4 = 43.5$`, `1302 / 9 = 144.66` after `divisible by`;
    - a quotient in lowest terms where the text before works in decimals: the model wrote a decimal 277 times and the fraction 59
      (#306, both sets). Rounded to 4 places: the model writes 2 to 4 (2 most often), and rounds 133 times to 54 cut.
    Not in a long division (`\\div`, a remainder near: it wants the digit), not a `\\frac`, not the first piece of a long division."""
    if re.search(r'\\div|÷|\\frac|\\dfrac', expr) or value <= 0:
        return None
    nums = [int(x) for x in re.findall(r'\d+', expr)]
    if len(nums) != 2:
        return None
    a, b = nums
    recent = before[-400:]
    if re.search(r'\brem\b|remainder|long division|bring(?:s|ing)? down|\bdigit', recent, re.I):
        return None
    if re.search(rf'(?<!\d){a}\d+\s*(?:/|\\div|÷)\s*{b}(?!\d)', recent):
        return None
    test = re.search(r'divisib|divides|divisor|\bfactor', recent, re.I)
    if not test and (math.gcd(a, b) > 1 or not re.search(r'(?<![\d.])\d+\.\d+', before[-600:])):
        return None
    from fractions import Fraction as _F
    exact = spelled(value)
    if '/' not in exact:
        return exact   # `174/4 = 43.5`: it terminates, the decimal is the value
    if how == 'rounded':   # a model's profile: the form it writes, `1302 / 9 = 144.6667`
        q = round(value * 10 ** 4)
        whole, frac = divmod(abs(q), 10 ** 4)
        return f"{'-' if q < 0 else ''}{whole}.{frac:04d}".rstrip('0').rstrip('.')
    # the general style: cut, and marked as cut, so it is true as written: `1302 / 9 = 144.6666...`
    return _cut4(value)


def inline_value(before, whole=False, use_mathbackend=False):
    """The spelled exact value of inline_found, or None."""
    found = inline_found(before, whole, use_mathbackend=use_mathbackend)
    return found[1] if found else None


def _box_inner(text, i):
    """The index of the `}` that closes the brace opened just before `i`, or None (an unclosed box)."""
    depth = 1
    while i < len(text):
        depth += {'{': 1, '}': -1}.get(text[i], 0)
        if depth == 0:
            return i
        i += 1
    return None


def _in_box(text):
    """True when the text ends inside an open `\\boxed{`: the box is the model's (AGENTS.md, 2026-11-11 and 2026-11-15), so no value is
    put or steered there, whatever the phase."""
    at = text.rfind('\\boxed{')
    return at >= 0 and _box_inner(text, at + len('\\boxed{')) is None


def _shortening(written, exact):
    """True when `written` (a box's content) is a shortening of the non-integer Fraction `exact`, not the value itself: rounded or cut at
    the places it shows, its integer part, or (with 4 or more significant digits) its first 4 significant digits. A lost sign, another value, or the
    exact value in any spelling is False."""
    from tools.igc.mathexpr import evaluate
    text = written.strip().strip('$').replace(',', '').replace('\\,', '')
    text = re.sub(r'(?:\\ldots|\\dots|\.\.\.|…)$', '', text).strip()
    m = re.fullmatch(r'-?\d+(?:\.(\d+))?', text)
    if not m:
        return False   # a fraction, a root or words: the exact value in another spelling, or another value
    got = Fraction(text)
    if got == exact or (got < 0) != (exact < 0) and got != 0:
        return False
    places = len(m.group(1) or '')
    scale = 10 ** places
    near = {Fraction(math.floor(exact * scale), scale), Fraction(math.ceil(exact * scale), scale)}
    if got in near:   # rounded either way, or cut toward zero: both are the floor or the ceiling at these places
        return True
    # the model's own digits drifting past the ones it got (5070#1: 0.00456226 for 0.0045623759...): its first 4 significant digits are
    # the value's, cut. A relative 0.1 % let -1.9875 for -1.98868 through, wrong in the third digit
    if len(text.lstrip('-').replace('.', '').lstrip('0')) < 4:
        return False
    top = math.floor(math.log10(abs(exact)))
    unit = Fraction(10) ** (top - 3)
    return math.floor(abs(got) / unit) == math.floor(abs(exact) / unit)


def _box_value(written):
    """The exact value a box's content spells, or None (words, two values, an unread form): a Fraction, or an exactexpr.Value when it
    has square roots (`884016 - 103680\\sqrt{3}`)."""
    from tools.igc.mathexpr import evaluate
    text = written.strip().strip('$').replace(',', '').replace('\\,', '').replace(' ', '')
    text = re.sub(r'\\[dt]?frac\{([^{}]+)\}\{([^{}]+)\}', r'(\1)/(\2)', text)
    try:
        got = evaluate(text)
    except Exception:
        got = None
    if isinstance(got, (Fraction, int)):
        return Fraction(got)
    from tools.igc.exactexpr import evaluate as exact
    try:
        got = exact(written.strip().strip('$'))
    except Exception:
        return None
    if got is None:
        return None
    rational = got.rational()
    return rational if rational is not None else got


def _holds(written, exact):
    """True when the box's content is the exact value (a Fraction or an exactexpr.Value), in any spelling read."""
    got = _box_value(written)
    if got is None:
        return False
    if isinstance(exact, Fraction) or isinstance(got, Fraction):
        return isinstance(exact, Fraction) and isinstance(got, Fraction) and got == exact
    return got == exact


_OWN_VALUE = re.compile(r'(?<![\d.])[-−]?\s*(?:\\frac\{\d+\}\{\d+\}|\d+(?:\.\d+)?(?:\s*/\s*\d+)?)(?![\d.])')


def model_spelling(text, value):
    """The last place `text` writes a number equal to `value` exactly (an integer, a finite decimal, `a/b`, `\\frac{a}{b}`, signed),
    returned as written with spaces dropped, or None. A cut decimal is not the value."""
    found = None
    for m in _OWN_VALUE.finditer(text):
        s = m.group(0).replace(' ', '').replace('−', '-')
        neg = s.startswith('-')
        body = s.lstrip('-')
        f = re.fullmatch(r'\\frac\{(\d+)\}\{(\d+)\}', body)
        try:
            if f:
                v = Fraction(int(f.group(1)), int(f.group(2)))
            elif '/' in body:
                a, b = body.split('/')
                v = Fraction(int(a), int(b))
            else:
                v = Fraction(body)
        except (ValueError, ZeroDivisionError):
            continue
        if (-v if neg else v) == value:
            found = s
    return found


def spelled(value):
    """An integer as itself, a value with a terminating decimal as that decimal (the model's own spelling: 9/2 written for 0.9 x 5 broke its
    decimal sum into a loop, dm 6890), and only the rest as a reduced fraction, as Qwenputer's library prints."""
    if isinstance(value, str):
        return value
    if isinstance(value, int):
        return str(value)
    if hasattr(value, 'has_pi'):   # an exactexpr.Value: `884016 - 103680\sqrt{3}`
        from tools.igc.exactexpr import spell
        return spell(value)
    if not hasattr(value, 'denominator'):
        return str(value)
    if value.denominator == 1:
        return str(value.numerator)
    d = value.denominator
    twos = fives = 0
    while d % 2 == 0:
        d //= 2
        twos += 1
    while d % 5 == 0:
        d //= 5
        fives += 1
    if d != 1:
        return f'{value.numerator}/{value.denominator}'
    places = max(twos, fives)
    digits = str(abs(value.numerator) * 10 ** places // value.denominator).rjust(places + 1, '0')
    return ('-' if value < 0 else '') + digits[:-places] + '.' + digits[-places:]


class Rollout:
    """One answer, a state machine the driver asks for its next request and hands each result to. Phases: think, seek (a line end for the
    forced open), peek (whether a bare fence opens python), block, answer."""
    # PB-46 (i): --code-ban-read's per-value ids at a slot kept across the rebuilds of this answer's ban (code_check.BanCache); False only in
    # a gate or a test that runs the code as it was beside it
    code_ban_carry = True

    def __init__(self, row, sample, prompt, arm, ids, tokenizer, seed, thinking=True):
        self.row, self.sample, self.prompt, self.arm, self.ids, self.tok, self.seed = row, sample, prompt, arm, ids, tokenizer, seed
        self.out, self.spans, self.events = [], [], []
        self.phase, self.thought, self.forced, self.block, self.runs, self.seen = 'think', 0, False, 0, 0, {}
        # --no-think: the prompt already ends in an empty thinking (enable_thinking=False), so the reply is the answer from its first token
        self.thinking = thinking
        if not thinking:
            self.phase = 'answer'
        self.whole_pending = False   # the next value is the whole step the --whole-hint asked for
        self.moduli = None   # --check-hand: the moduli the question and the answer so far name
        self._custom, self._custom_at = None, 0   # operators the question or the answer defines (`a * b = a - b`), read as the text grows
        self.given = []      # --hand-off: the whole values software put in (Fractions)
        self.gated = False   # --verify-gate: the check was opened (once per answer)
        self.quoted = False   # --question-quote: once per answer
        self.quote_scan = 0   # --question-quote: model text read for copies up to here
        self.factored_nums = set()   # --factor-fact: integers already reported once per rollout
        self.factor_scan = 0         # --factor-fact: token index scanned up to so far
        self._factor_lines = []      # --factor-fact: recent (end_tok_idx, line) pairs
        self.rewinds = 0   # --answer-rewind: answer loops cut out and resampled so far
        self.reseed = 0    # added to the request seed after a rewind, so the resampled text is not the same draw again
        self.steer_queue = []   # --channel: plans the driver hands the channel, steered at the next request's first sample (take_pending)
        self.close_after_quote = False   # --channel: a loop close waits one line for the question quote steered before it
        self.queued_line = None   # --channel: that line (text, kind, its act event, where the events stood), checked when it comes back
        if getattr(arm, 'write_convention', None) == 'think' and not arm.channel:   # under the channel the planner steers it (at_start)
            self.inject(WRITE_CONVENTION_THINK, 'write convention')
        if arm.question_line and row.get('question') and not arm.channel:   # under the channel the planner steers it (at_start)
            from tools.igc.question_read import read_exact
            got = read_exact(row['question'])
            if got is not None and isinstance(got[1], Fraction):
                self.inject(f'{got[0]} = {spelled(got[1])}' + chr(10), 'question line')
                self.events[-1].update(expr=got[0][:200], value=spelled(got[1]))
                if arm.question_work:
                    from tools.igc.question_work import work_lines
                    work = work_lines(got[0], got[1])
                    if work:
                        self.inject(chr(10).join(work) + chr(10), 'question work')
                        self.events[-1].update(lines=work)
        if arm.letter_count and row.get('question') and not arm.channel:   # under the channel the planner steers it (at_start)
            from tools.igc.letters import letter_case, letter_line
            got = letter_case(row['question'])
            if got is not None:
                self.inject(letter_line(*got) + '\n', 'letter count')
                self.events[-1].update(string=got[0])
        if arm.whole_hint:
            self.inject(WHOLE_HINT_PLAIN if arm.whole_plain else WHOLE_HINT, 'whole hint')
            self.whole_pending = True
        if arm.question_close and thinking and any(e['kind'] == 'question line' for e in self.events):
            # the last start put: the model writes nothing in the thinking, its answer follows the line (and the working)
            self.inject(LOOP_CLOSE, 'question close')
            self.phase = 'answer'
        self.code_at = self.fence_at = None
        self.by = None
        self.pending = None
        # MIP-Tools TL1: a row that brings tools the dispatcher knows (tool_dispatch.KNOWN; run_rows refuses the rest) has its calls
        # answered by name at the call's close, in the thinking and in the reply; None for every other row (its path is as before)
        self.tools, self.tool_log, self.dispatched = None, [], 0
        # TL-gap: each dispatched call's cycle key (call_key) and len(out) at its close, read by tool_livelock; the livelock once found
        # call_puts (L10): per call, whether software put text other than the tool's reply in the round that ends at it (round_put)
        self.call_keys, self.call_ats, self.call_puts, self.livelock = [], [], [], None
        # --tool-repeat-ban: None until a call repeats an earlier one with the same reply, then {mode, at, call index (the first
        # arming), tool, calls opened after}; 'step' adds arms, bans and armed (waiting for the next opening token)
        self.repeat_ban = None
        self.ban_step = False   # 'step': the next request is the banned step (one token, the opening token at REPEAT_BAN_BIAS)
        # --call-skeleton (TL6 = SY2) and --syntax-soft (SY5), 2026-12-02: the planner's and the live reader's counts, kept here so a
        # stream rebuild does not lose them; syntax_live is the answer's SoftReader (set by stream_service)
        self.skeleton_counts, self.syntax_soft_counts, self.syntax_soft_log, self.syntax_live = {}, {}, [], None
        from tools.igc import tool_dispatch
        if tool_dispatch.dispatched(row):
            g = tool_dispatch.grammar_for(tokenizer)
            if g is not None and tool_dispatch.check_tools(row['tools'], row) is None:
                self.tools = tool_dispatch.Dispatcher(row['tools'], dict(register=row.get('register')), g)
        # TL4: the id of the call's opening mark when the tokenizer writes it as one token (tool_steer.open_token), else None
        self.tool_open_id = None
        if self.tools is not None:
            from tools.igc.tool_steer import open_token
            self.tool_open_id = open_token(tokenizer, self.tools.g)
        self.finish = None
        self.kernel = None
        self.started = time.monotonic()
        self.seconds = None
        self.cap = 0   # --max-tokens: training data only; an answer past it is never the shortest right one kept
        self.checked = 0   # len(out) at the last loop check
        self.last_hint = -HINT_GAP   # self.thought at the last hint
        self.loop_hints = 0
        self.plan = None     # --logit-value: the token ids of the value being written, one biased request each
        self.plan_at, self.plan_own, self.plan_event, self.last_lp = 0, [], None, None
        self.window = 0   # --suppress-recheck: steps left in which the re-check words are held down
        self.join_guard = False   # --no-digit-join: the next request is one token, digits held down
        self.joins_held = 0
        self.early_cycles = 0   # --early-cycle: loops its check found (the bench's check may have found some of them later)
        self.early_dropped = 0   # tokens taken and then dropped after the line end where it found one
        self.shape_loops = 0   # --shape-cap: loops found by the collapsed-number cycle and by no other check
        self.cover_loops = 0   # --cover-cap: loops found by the run of already-seen grams and by no other check
        self.cover = Cover(ids.digits, arm.cover_cap) if arm.cover_cap else None
        self.line_back_mark = (None, 0)   # (the window's start, its length // LINE_BACK_EVERY) when line_back was last due
        self.echo = (None, 0, 0)   # (expression, its run of back-to-back values, model_tokens at the last): see echoing()
        self.loop_floor = 0   # the loop checks of the thinking read from here: a nudge starts them afresh (#304)
        self.loop_nudges = 0
        self.answer_closed_at = None   # --answer-close: where the model's value after the cue begins
        self.loop_valued = False   # --loop-value: put once per answer
        self.search_hit = None   # --search-bound: (N, divisor, fact) of the search found past its root, waiting for the close
        self.search_phases = set()   # the phases where it already acted (once in the thinking, once in the answer)
        self.closing_lined = False   # --closing-line: read once per answer, at the first loop close
        self._question = ()   # question_read's (expression, value) of this row, read once; () = not read yet
        self._exact = ()      # --exact-answer's read_exact of this row, the same way
        self.echo_skips = 0   # values echoing() left to the model
        self.dcount = {}   # D5: per mechanism, how often its condition was read, held and declined (count(); detect_report.py)
        self.stream_hook = None   # --stream-act: the channel service's take_action (a stream detector's action, applied in take)
        if arm.candidate_close:
            from tools.igc.unified_detect import CandidateAnswerTracker
            self.tracker = CandidateAnswerTracker()
        else:
            self.tracker = None
        self.algo_tracker = None   # --algorithm-track: the stream reader's algorithm_track.Tracker (stream_readers.TrackerReader)
        self.returns = 0   # --system-route (c): answers sent back to the thinking
        self.code_returns = 0   # --code-return (PY4d): answers the box proved false sent back to the thinking
        if arm.system_route:
            self.route_at_start()
        if getattr(arm, 'code_answer', False) and not self.finish:
            self.code_answer_at_start()

    def bias(self):
        """{token id: logit added} for the request now asked, or None. --logit-value: software's next token, the model writes the value itself.
        --suppress-recheck: the re-check words, in the window after a value."""
        if self.plan is not None:
            return {self.plan[self.plan_at]: self.arm.logit_value}
        bias = {t: SUPPRESS_BIAS for t in self.ids.recheck} if self.window > 0 else {}
        if self.join_guard:
            bias.update({t: JOIN_BIAS for t in self.ids.digit_start})
            if self.join_guard != 'point':   # right after the put; after its `.` only a digit would make it another number
                bias.update({t: JOIN_BIAS for t in self.ids.slash_start})
            if self.join_guard == 'approx':   # --approx-put: no `\times 10^{k}` or scale word carried onto software's decimal
                bias.update({t: JOIN_BIAS for t in self.ids.approx_hold})
        if self.repeat_ban is not None and self.tool_open_id is not None and (self.repeat_ban['mode'] == 'rest' or self.ban_step):
            bias[self.tool_open_id] = REPEAT_BAN_BIAS   # --tool-repeat-ban: 'step' this one step only, 'rest' every request on; no text put
        ban = set() if self.code_ban_via_channel() else self.code_ban_step()
        if ban:
            if len(bias) + len(ban) > BIAS_MAX:   # vLLM's cap (the request would be refused): no ban at this step, counted
                self.count('code ban', 'declined: over the logit bias cap')
                self.code_ban_pending = None
            else:
                bias.update({t: CODE_BAN_BIAS for t in ban})
        return bias or None

    def code_ban_via_channel(self):
        """Q9 (ruling 18): post-</think> ban-only runs over the async MIP Token Channel instead of 1-token HTTP polling."""
        return bool(getattr(self, '_channel_post_think_ban', False)) and bool(
            getattr(self.arm, 'code_ban', False) or getattr(self.arm, 'code_ban_read', False)
        )

    def _code_ban_build(self, thinking_ids, key):
        from tools.igc import code_check
        rec = (getattr(self.arm, 'code_box', None) or {}).get((self.row or {}).get('id'))
        if code_check.box_value(rec) is code_check.UNREAD:
            return None
        if getattr(self, '_code_ban_key', None) != key:
            from tools.igc.token_trie import vocab_pieces
            falses = code_check.false_values(self.tok.decode(thinking_ids),
                                             list(getattr(self, 'code_ban_seed', None) or ()) + self.events, rec,
                                             (self.row or {}).get('question') or '')
            cls = code_check.CodeBanRead if getattr(self.arm, 'code_ban_read', False) else code_check.CodeBan   # PY4f / PY4e
            self._code_ban = cls(rec, falses, vocab_pieces(self.tok)) if falses else None
            if self._code_ban is not None and self._code_ban.unordered:   # no one order to spell: the exemption cannot cover it
                self._code_ban = None
                self.count('code ban', 'not armed: the box value holds a dict or a set')
            else:
                if isinstance(self._code_ban, code_check.CodeBanRead) and self.code_ban_carry:
                    # PB-46 (i): each value's ids at a slot kept across this answer's rebuilds (code_check.BanCache)
                    if self.__dict__.get('_code_ban_cache') is None:
                        self._code_ban_cache = code_check.BanCache()
                    self._code_ban.ban_cache = self._code_ban_cache
                self.count('code ban', f'armed: {len(falses)} values proved false' if falses else 'not armed: no value proved false')
            self._code_ban_key = key
        return getattr(self, '_code_ban', None)

    def code_ban_state(self):
        """--code-ban (PY4e, ruling 15): the CodeBan of this answer's reply (code_check.CodeBan), or None (off, not in the reply, no
        usable box value, or no value proved false). The values proved false are read again whenever the thinking changed (a return
        of --code-return, a step back): the thinking's stated values, the step backs' and the returns' (code_check.false_values);
        `code_ban_seed` (a fork's harness: the step backs of the stored thinking before the cut, events the fork row does not carry)."""
        armed = getattr(self.arm, 'code_ban', False) or getattr(self.arm, 'code_ban_read', False)
        if not armed or self.phase != 'answer' or self.finish:
            return None
        return self._code_ban_build(self.out[:self.answer_start()], (self.answer_start(), self.code_returns))

    def channel_code_ban_step(self, reply_tokens, req_tokens, base=None):
        """Q9: compute ban-only ids for one post-</think> channel ask; returns (armed, ban_ids). `base`: len(out) when the request
        was registered (the service's _base; None: len(out) now), so an ask read after the driver took the reply keys alike."""
        self._channel_ban_pending = None
        if not self.code_ban_via_channel() or self.finish:
            return False, set()
        if self.phase == 'answer':
            # PB-39 (--code-ban-read only): the key moves with a `</think>` the model wrote inside this request too (the request's
            # own tokens), keyed where answer_start() will stand after take(), so the values the reply stated before that mark are read
            # again at once and the rebuild is not repeated at the next request. No mark in the request, another arm, or an ask read
            # after the driver took the reply (len(out) is no longer the request's base, `base` from the service; 0 or None: unknown,
            # taken as now): answer_start(), as before.
            mark = None
            if getattr(self.arm, 'code_ban_read', False) and (not base or int(base) == len(self.out)):
                b = len(self.out)
                ext = self.out + list(req_tokens)
                mark = next((j for j in range(len(ext) - 1, b - 1, -1) if ext[j] == self.ids.think_close), None)
            if mark is None:
                start = self.answer_start()   # once: the same index three times (PB-46 (i))
                thinking_ids = self.out[:start]
                reply_ids = self.out[start:] + list(reply_tokens)
                key = (start, self.code_returns)
            else:
                thinking_ids, reply_ids = ext[:mark + 1], ext[mark + 1:]
                key = (mark + 1, self.code_returns)
        else:
            think_end = len(self.out) + len(req_tokens) - len(reply_tokens)
            thinking_ids = (self.out + list(req_tokens))[:think_end]
            reply_ids = list(reply_tokens)
            key = (think_end, self.code_returns)
        cb = self._code_ban_build(thinking_ids, key)
        if cb is None:
            return False, set()
        reply = self.reply_text(reply_ids)   # tok.decode(reply_ids), the last step's text reused (PB-46 (i))
        ids, targets, why = cb.ban(reply)
        if not ids:
            if why and (why.startswith('not armed') or why.startswith('a value proved false is written whole')):
                self.count('code ban', f'declined: {why}')
            return True, set()
        if len(ids) > BIAS_MAX:
            self.count('code ban', 'declined: over the logit bias cap')
            return True, set()
        self._channel_ban_pending = dict(ids=ids, targets=targets, slot=len(reply), at=len(self.out) + len(req_tokens),
                                         model_tokens=self.model_tokens() + len(req_tokens))
        return True, ids

    def channel_code_ban_taken(self, tid):
        """Q9: record the token accepted on the post-</think> channel step that carried a ban."""
        p, self._channel_ban_pending = getattr(self, '_channel_ban_pending', None), None
        if p is None:
            return
        from tools.igc.code_check import BAN_KIND
        chosen = int(tid)
        self.events.append(dict(kind=BAN_KIND, at=p['at'], model_tokens=p['model_tokens'], banned=sorted(p['targets'])[:8],
                                ids=len(p['ids']), chosen=chosen, chosen_banned=chosen in p['ids'], reply_chars=p['slot']))
        self.count('code ban', 'a step banned')

    def code_ban_step(self):
        """--code-ban: the ids banned at the next step of the reply (empty: none), kept as `code_ban_pending` for take() to record."""
        self.code_ban_pending = None
        if self.phase != 'answer':
            return set()
        cb = self.code_ban_state()
        if cb is None:
            return set()
        reply = self.tok.decode(self.out[self.answer_start():])
        ids, targets, why = cb.ban(reply)
        if not ids:
            if why and (why.startswith('not armed') or why.startswith('a value proved false is written whole')):
                self.count('code ban', f'declined: {why}')   # the bounds the row states, counted where they hold
            return set()
        self.code_ban_pending = dict(ids=ids, targets=targets, slot=len(reply))
        return ids

    def code_ban_taken(self, new):
        """--code-ban: the request that carried a ban came back: one event (kind `code ban`, no `value`: the class is untouched) with
        the false spellings banned, how many ids, where, and the token the model took."""
        p, self.code_ban_pending = self.code_ban_pending, None
        if p is None:
            return
        from tools.igc.code_check import BAN_KIND
        chosen = int(new[0]) if new else None
        self.events.append(dict(kind=BAN_KIND, at=len(self.out), model_tokens=self.model_tokens(), banned=sorted(p['targets'])[:8],
                                ids=len(p['ids']), chosen=chosen, chosen_banned=chosen in p['ids'], reply_chars=p['slot']))
        self.count('code ban', 'a step banned')

    def repeat_ban_step(self, new):
        """--tool-repeat-ban 'step', at take: the tokens of the banned step's request (the model's own choice there, recorded), or, while
        armed, a request that ended at the opening token: that token is handed back (cut, counted) and the next request is the banned
        step. Returns the tokens to take."""
        rb = self.repeat_ban
        if self.ban_step:
            self.ban_step = False
            ev = next((e for e in reversed(self.events) if e.get('kind') == 'tool repeat ban'), None)
            if ev is not None and new:
                ev['chosen'] = int(new[0])
        if rb.get('mode') == 'step' and rb.get('armed') and new and new[-1] == self.tool_open_id:
            k = len(self.out) + len(new) - 1   # where the opening token stands
            if any(e.get('kind') == 'tool open' and e.get('at') == k for e in self.events):
                return new   # --tool-open forced (or biased) the opening there: software's own act, never handed back
            new = list(new[:-1])
            rb['armed'] = False
            rb['bans'] += 1
            self.ban_step = True
            from tools.igc.tool_steer import place_at
            text = self.tok.decode(self.out + new)
            self.events.append(dict(kind='tool repeat ban', mode='step', at=len(self.out) + len(new),
                                    model_tokens=self.model_tokens() + len(new), tool=rb.get('armed_tool'),
                                    call=rb.get('armed_call'), token=self.tool_open_id, cut_tokens=1,
                                    place=place_at(text, len(text))))
        return new

    def open_window(self):
        self.window = self.arm.suppress_recheck

    def start_plan(self, expr, value):
        self.plan = self.tok.encode(f' {value}', add_special_tokens=False)
        self.plan_at, self.plan_own = 0, []
        self.spans.append([len(self.out), len(self.out), 'logit value'])
        self.plan_event = dict(kind='logit value', at=len(self.out), model_tokens=self.model_tokens(), expr=expr[:200], value=value,
                               bias=self.arm.logit_value, tokens=len(self.plan))
        self.events.append(self.plan_event)

    def follow_plan(self, token):
        """True when the model took the biased token (the value goes on), False when its own prediction won against the bias."""
        want = self.plan[self.plan_at]
        lp = self.last_lp.get(want) if self.last_lp else None
        self.plan_own.append(None if lp is None else round(float(getattr(lp, 'logprob', lp)), 3))   # raw: the model's own log P of the wanted token, None past the top 20
        if token == want:
            self.plan_at += 1
            self.spans[-1][1] = len(self.out)
            if self.plan_at >= len(self.plan):
                self.end_plan()
            return True
        self.end_plan()
        return False

    def end_plan(self):
        self.plan_event.update(matched=self.plan_at, own_logprobs=self.plan_own, ok=self.plan_at >= len(self.plan))
        self.plan = None
        if self.plan_event['ok']:
            self.open_window()

    def left(self):
        room = CONTEXT - len(self.prompt) - len(self.out) - 64
        return min(room, self.cap - len(self.out)) if self.cap else room

    def model_tokens(self):
        return len(self.out) - sum(e - s for s, e, _ in self.spans)

    def text(self):
        return self.tok.decode(self.out)

    def inject(self, text, kind):
        """Every put of software's text. The one chokepoint of the acts (round 4, 2026-11-26): a put of an act kind
        (trust_gate.ACT_KINDS: a value written in the final answer, an answer ended, the thinking closed on a certified candidate, a
        final answer sent back, a path stepped back on as false) needs the licence Rollout.gate gave for that act just before, with no
        event in between; any other put may not open a box (`\\boxed{`), except a program's own output. Else GateBypass: a bug."""
        from tools.igc import trust_gate
        need = trust_gate.ACT_KINDS.get(kind)
        if need is not None:
            lic, self._licence = getattr(self, '_licence', None), None
            if lic is None or lic[0] not in need or lic[1] != len(self.events):
                raise trust_gate.GateBypass(f'a put of the act kind {kind!r} without the gate\'s licence for {need} (licence: {lic})')
        elif '\\boxed{' in text and kind not in _PROGRAM_OUTPUT_KINDS:
            raise trust_gate.GateBypass(f'a box opened by a put of the kind {kind!r}, which is not an act the gate licenses')
        t = self.tok.encode(text, add_special_tokens=False)
        self.spans.append([len(self.out), len(self.out) + len(t), kind])
        self.out += t
        self.events.append(dict(kind=kind, at=len(self.out) - len(t), model_tokens=self.model_tokens()))

    def gate(self, act, mechanism, value, line_form=None, what='', program=None):
        """The trust gate (tools/igc/trust_gate.py) at the point of an act: True, and a licence for one put of that act (used by the
        next inject, void after any other event), when trust_gate.act_allowed allows `act` on `value` for this row's question (or on
        a line of `line_form`); else False, counted for `mechanism` and recorded as an event `trust gate refused`."""
        from tools.igc import trust_gate
        if program is not None:   # the form `program output` (PY4): the question's program and its box record, re-read by the gate
            ok, why = trust_gate.program_act_allowed(act, (self.row or {}).get('question') or '', value, program)
        else:
            ok, why = trust_gate.act_allowed(act, (self.row or {}).get('question') or '', value, line_form=line_form)
        if not ok:
            self._licence = None
            self.count(mechanism, 'declined: ' + what + 'the trust gate (' + why.split(':')[0] + ')')
            self.events.append(dict(kind='trust gate refused', by=mechanism, at=len(getattr(self, 'out', ())), act=act,
                                    value=str(value)[:200], why=why[:200]))
            return False
        self._licence = (act, len(self.events))
        return True

    def done(self, finish):
        self._licence = None
        self.finish = finish
        self.seconds = round(time.monotonic() - self.started, 3)
        if self.kernel:
            self.kernel.close()
            self.kernel = None

    def request(self):
        """(max_tokens, stop token ids) of the next generation, or None once it is done. In the --suppress-recheck window the request is no
        longer than what is left of it, so one static logit bias covers it."""
        q = self._request()
        if q and self.phase == 'answer' and not self.code_ban_via_channel() and self.code_ban_state() is not None:
            q = 1, q[1]   # --code-ban (PY4e): one token a request in the reply when channel post_think_ban is off
        if q and self.ban_step:
            return 1, q[1]   # --tool-repeat-ban 'step': the banned step alone, then the request goes on as before
        if q and self.repeat_ban is not None and self.repeat_ban.get('armed'):
            q = q[0], q[1] | {self.tool_open_id}   # armed: a request ends at the opening token, which take() hands back
        if q and self.join_guard:
            return 1, q[1]   # one token carries the digit bias, then the request goes on as before
        if q and self.window > 0 and self.plan is None:
            return min(q[0], self.window), q[1]
        return q

    def _request(self):
        if self.finish:
            return None
        left = self.left()
        if left <= 0:
            self.done('length')
            return None
        stops = set(self.ids.ends)
        if self.plan is not None:
            return 1, stops   # --logit-value: one token a request, so each carries its own bias
        if self.close_after_quote:
            return min(left, 256), stops | self.ids.lines | {self.ids.think_close}   # one line, the steered quote, then the close (take)
        if self.arm.channel:
            pass   # the shim streams every token to MIP and steers the value there: no stop at `=` or `\\approx`
        elif (self.arm.inline_calc or self.arm.logit_value) and self.phase in self.value_phases() or self.arm.hint_calc and self.phase == 'think':
            stops |= self.ids.equals
        if self.arm.approx_put and not self.arm.channel and self.phase in self.value_phases():
            stops |= self.ids.approx
        if (self.arm.native_tool or self.tools is not None) and self.phase in ('think', 'answer'):
            stops.add(self.ids.tool_close)
        if self.arm.check_hand and self.phase in ('think', 'answer'):
            stops |= self.ids.lines   # every line is checked as it ends, so a correction follows the line it corrects
        if self.arm.candidate_close and self.phase == 'think':
            stops |= self.ids.lines   # candidate answers and reflection starters are checked at line ends
        if self.whole_pending:
            stops |= self.ids.lines   # the whole step may come as a line of its own, with no `=`
        if self.arm.hand_off and self.given:
            stops |= self.ids.lines   # each line after a given value is read for a restatement
        if self.phase == 'answer' and self.answer_closed_at is not None:
            return min(left, ANSWER_CLOSE_TOKENS - (len(self.out) - self.answer_closed_at)), stops | self.ids.lines
        if self.phase == 'answer':
            # a decimal expansion has no line end: after a given value, short requests so it is seen while it starts
            return min(left, 48 if self.arm.hand_off and self.given else CHUNK), stops
        stops.add(self.ids.think_close)
        if self.phase == 'peek':
            return min(2, left), stops
        if self.phase == 'seek':
            return min(64, left), stops | self.ids.lines
        if self.phase == 'block':
            return min(MAX_BLOCK - self.block, left), stops | self.ids.fence
        most = min(left, CHUNK)   # every arm is read for a loop between chunks: the stuck stop of the bench, or the close
        if self.arm.execute:
            stops |= self.ids.fence
        if self.arm.force_after and not self.forced and self.thought < self.arm.force_after:
            most = min(most, self.arm.force_after - self.thought)
        return most, stops

    def take(self, new):
        """The tokens of one generation. True when a block waits to run."""
        if getattr(self, 'code_ban_pending', None) is not None:
            self.code_ban_taken(new)
        if self.repeat_ban is not None:
            new = self.repeat_ban_step(new)
            if not new:
                return False
        self.out += new
        self.window = max(0, self.window - len(new))
        # a `.` straight after a put ends a sentence (`= 42.`) or starts a decimal (`0` then `.75`): one more token with digits held
        self.join_guard = 'point' if self.join_guard is True and len(new) == 1 and new[0] in self.ids.point else False
        if self.phase != 'answer' and self.phase != 'block':
            self.thought += len(new)
        last = new[-1] if new else None
        if self.stream_hook is not None and self.take_stream_action():
            return False
        if self.close_after_quote:   # --channel: the quote's one line is written (or the model went elsewhere): the close it waited for
            self.close_after_quote = False
            line, self.queued_line = self.queued_line, None
            if line is not None and not self.queued_line_written(line, new):
                return False   # not applied: the model's own text in its place is cut and the plain close is put (queued_line_lost)
            if last != self.ids.think_close and last not in self.ids.ends:   # the model's own close or end stands: handled below
                self.inject(LOOP_CLOSE, 'loop close')   # as the text arm writes it after its quote
                self.phase = 'answer'
                return False
        if self.arm.question_quote and not self.quoted and self.phase in self.value_phases() and self.copy_cut():
            if self.left() <= 0:
                self.done('length')
            return False
        if self.arm.factor_fact and self.phase == 'think' and last != self.ids.think_close and last not in self.ids.ends and self.factor_check():
            if self.left() <= 0:
                self.done('length')
            return False
        if self.early_cut(new):
            if self.left() <= 0:
                self.done('length')
            return False
        if self.answer_closed_at is not None:
            # --answer-close: after the cue only the value is read, nothing else acts (a put, a check), and it ends at a line end or the cap
            wrote = len(self.out) - self.answer_closed_at
            if last in self.ids.ends or last in self.ids.lines and wrote > 1 or wrote >= ANSWER_CLOSE_TOKENS:
                self.done('stop')   # the value after the cue is the answer; the event says the runner asked for it
            elif self.left() <= 0:
                self.done('length')
            return False
        if self.plan is not None and new and self.follow_plan(last) and last not in self.ids.ends:
            if self.left() <= 0:
                self.done('length')
            return False
        if self.arm.check_hand and self.phase in ('think', 'answer') and last in self.ids.lines:
            self.check_line()
        if self.arm.candidate_close and self.phase == 'think' and last in self.ids.lines and self.check_candidate_line():
            return False
        if self.whole_pending and self.arm.inline_calc and last in self.ids.lines:
            self.whole_line()
        if self.arm.hand_off and self.given and self.restated(last in self.ids.lines):
            return False
        if self.arm.hint_calc and last in self.ids.equals and self.phase == 'think' and self.hint_due():
            return False
        if (self.arm.inline_calc or self.arm.hint_calc or self.arm.logit_value) and last in self.ids.equals and self.phase in self.value_phases() \
                and not self.arm.channel:
            text = self.text()
            if self.arm.inline_calc:   # the value the model would have computed, computed: the reasoning goes on from it
                got = self.put_value(text)
                if got is not None:
                    expr, value, put, whole = got
                    self.whole_pending = False
                    self.inject(put, 'inline value')
                    self.open_window()
                    if self.arm.no_digit_join and self.arm.inline_plain and not whole and value[-1:].isdigit():
                        self.join_guard = True   # `-5` then the model's own `75` read `-575` on the page (#307, 80 of 19,990 puts)
                        self.joins_held += 1
                    self.events[-1].update(expr=expr[:200], value=value, whole=whole)
                    if self.last_put_long:
                        self.events[-1].update(long=True)
                    if whole:
                        self.give(value)
            elif self.arm.logit_value:
                found = inline_found(text[:text.rstrip().rfind('=')], whole=self.whole_pending, use_mathbackend=self.arm.mathbackend,
                                     custom_ops=self.custom_ops(text), style=self.arm.inline_style)
                if found is not None:
                    self.start_plan(*found)   # the value is not put in: the model writes it, its prediction of each token raised
            if self.left() <= 0:
                self.done('length')
            elif len(self.out) - self.checked >= CHUNK:   # a request that ends at `=` skips the checks below: a loop of equations would run on
                self.checked = len(self.out)
                if self.looping_now():
                    self.on_loop()
            return False
        if self.arm.approx_put and last in self.ids.approx and self.phase in self.value_phases() and not self.arm.channel:
            self.approx_value()
            if self.left() <= 0:
                self.done('length')
            elif len(self.out) - self.checked >= CHUNK:
                self.checked = len(self.out)
                if self.looping_now():
                    self.on_loop()
            return False
        self.checked = len(self.out)
        if self.tools is not None and last == self.ids.tool_close and self.phase in ('think', 'answer'):
            text = self.text()
            at = text.rfind(self.tools.g.open_mark)
            call = text[at:] if at >= 0 else ''
            # routed by the call's name: `python` goes to the kernel below only when the arm offers it (--native-tool); every
            # other call, a row tool's or not, is the dispatcher's and never reaches the kernel
            if not (self.arm.native_tool and self.tools.name(call) == PYTHON_TOOL['function']['name']):
                got = self.tools.answer(call)
                if self.tool_livelock(got):   # TL-gap: read before the reply, over the calls, so the call is not answered again
                    return False
                self.dispatch_call(call, got)
                # TL-gap: a request that ends at a call used to return here, so the loop checks (the stuck check, the guard, the caps)
                # were never read in a run of calls. Read now at each call; the reply opened a thinking, so they read the thinking since
                # the last nudge, across the calls
                if self.left() <= 0:
                    self.done('length')
                elif self.looping_now():
                    self.on_loop()
                return False
        if self.arm.native_tool and last == self.ids.tool_close and self.phase in ('think', 'answer'):
            text = self.text()
            m = _CODE.search(text[text.rfind('<tool_call>'):])
            self.by = 'tool' if self.phase == 'answer' else 'tool in thinking'
            self.events.append(dict(kind='tool call', by=self.by, at=len(self.out), model_tokens=self.model_tokens()))
            self.pending = m.group(1) if m and m.group(1).strip() else None
            if self.pending is None:
                self.tool_reply(NO_CODE)
                return False
            return True
        if last in self.ids.ends:
            if self.phase == 'answer':
                if self.arm.system_route and self.return_false_answer():
                    return False
                if getattr(self.arm, 'code_return', False) and self.return_false_code():
                    return False
                self.exact_box()
                self.done('stop')
            elif self.runs or self.dispatched:   # an end of turn inside thinking would leave no answer after a call (:384)
                self.out.pop()
                self.inject(LOOP_CLOSE, 'end of turn in thinking, closed it')
                self.phase = 'answer'
            else:
                self.done('stop')
            return False
        if self.phase == 'answer':
            if self.left() <= 0:
                self.done('length')
            elif self.looping_now():
                self.on_loop()
            return False
        if last == self.ids.think_close and self.phase == 'think' and self.gate_due():
            self.out.pop()
            self.gated = True
            self.inject(GATE_OPEN, 'verify gate')
            self.enter('gate')
            return False
        if last == self.ids.think_close:
            if self.phase == 'block':
                self.events.append(dict(kind='thinking closed in a block', at=len(self.out), model_tokens=self.model_tokens()))
            self.phase = 'answer'
            return False
        if self.phase == 'seek':
            if last in self.ids.lines:
                self.forced = True
                self.inject(OPEN_LINE, 'forced open')
                self.enter('forced')
            return False
        if self.phase == 'peek':
            after = self.tok.decode(self.out[self.fence_at:])
            if after.startswith('python'):
                self.code_at = len(self.tok.decode(self.out[:self.fence_at])) + len('python')
                self.by, self.block, self.phase = 'model', 0, 'block'
                self.events.append(dict(kind='model opened a block', at=self.fence_at, model_tokens=self.model_tokens()))
            else:
                self.phase = 'think'
            return False
        if self.phase == 'block':
            self.block += len(new)
            if last in self.ids.fence:
                text = self.text()
                code = text[self.code_at:text.rfind('```')]
                code = code[1:] if code.startswith('\n') else code
                if not code.strip():
                    self.phase = 'think'
                    return False
                self.pending = code
                return True
            if self.block >= MAX_BLOCK:
                self.inject('\n```' + output_block(TOO_LONG), 'block too long')
                self.phase = 'think'
            return False
        # thinking
        if last in self.ids.fence and self.arm.execute:
            if '```python' in self.tok.decode([last]):
                self.code_at = len(self.text())
                self.by, self.block, self.phase = 'model', 0, 'block'
                self.events.append(dict(kind='model opened a block', at=len(self.out) - 1, model_tokens=self.model_tokens()))
            else:
                self.fence_at, self.phase = len(self.out), 'peek'
            return False
        if self.arm.force_after and not self.forced and self.thought >= self.arm.force_after:
            self.phase = 'seek'
            return False
        if self.looping_now():
            self.on_loop()
        return False

    def value_phases(self):
        """Where a value is put: the thinking and the answer, or the thinking only (--think-only, the General Style from 2026-11-12)."""
        return ('think',) if self.arm.think_only else ('think', 'answer')

    def put_value(self, text):
        """The inline value's rules for a text that ends at `=`: (expression, value, the text put, whole) or None. inline_found reads it, the
        echo guard may skip it, a whole value may be the question's; take() puts the text, the token channel (tools/igc/mip_planner.py) steers
        the model to write it."""
        if _in_box(text):
            return None
        whole = self.whole_pending
        before = text[:text.rstrip().rfind('=')]
        found = inline_found(before, whole=whole, use_mathbackend=self.arm.mathbackend,
                             custom_ops=self.custom_ops(text), style=self.arm.inline_style)
        self.last_put_long = False
        self.count('= reader', 'read')
        if found is None:
            return None
        self.count('= reader', 'held')
        expr, value = found
        # a value too long to be a step, put cut (_long_found): its own kind, so it is measured apart from the other inline values
        self.last_put_long = value.endswith('...') and not whole and self.arm.mathbackend and _long_found(before) == found
        if self.last_put_long and not self.arm.long_value:   # off: refused at `=` as round 9 did
            self.last_put_long = False
            self.count('= reader', 'declined: a long value, --long-value off')
            return None
        if self.arm.two_evaluators and not _guard(self, '= reader', expr, value):
            return None
        if self.echoing(re.sub(r'[\s()]', '', expr)):
            self.count('= reader', 'declined: echo guard')
            return None
        if whole:
            value = self.question_value(value)
        # the whole value ends its line: left open, an integer drew `.000...` from the model until the guard stopped it (pc4-whole dm div_big 7815)
        return expr, value, (f' {value}' if self.arm.inline_plain else f' {value} (exact)') + ('\n' if whole else ''), whole

    def approx_put_value(self, text):
        """--approx-put's rules for a text that ends at `\\approx` or `≈`: (expression, value, the text put) or None."""
        bare = text.rstrip()
        if _in_box(bare):
            return None
        if bare.endswith('\\approx'):
            before = bare[:-len('\\approx')]
        elif bare.endswith('≈'):
            before = bare[:-1]
        else:
            return None
        from tools.igc.approx_put import approx_found
        found = approx_found(before)
        self.count('approx reader', 'read')
        if found is None:
            return None
        self.count('approx reader', 'held')
        expr, value = found
        if self.arm.two_evaluators and not _guard(self, 'approx reader', expr, value, how='approx'):
            return None
        if self.echoing(re.sub(r'[\s()]', '', expr) + '~'):
            self.count('approx reader', 'declined: echo guard')
            return None
        return expr, value, f' {value}'

    def echoing(self, expr):
        """True when software's value for `expr` would be the ECHO_RUN-th back to back (no other value between, each within ECHO_GAP model
        tokens of the last): `= 15/13 (exact) = 15/13 (exact) = ...`. The value is then left to the model, and whether the thinking loops is
        for the loop checks to say. A count over the whole answer is no loop: `2^2` three times in a derivation is normal, and that count cut
        or nudged the thinking at the third use in 41 of 48 stored inlineclose answers (#301)."""
        last, run, at = self.echo
        now = self.model_tokens()
        run = run + 1 if expr == last and now - at <= ECHO_GAP else 1
        self.echo = (expr, run, now)
        self.echo_skips += run >= ECHO_RUN
        return run >= ECHO_RUN

    def looping_now(self):
        """The loop checks over the thinking since the last nudge (all of it before one): a nudge leaves the lines that looped in the text, and
        line_back counts lines over the whole history, so read from the start every check after a nudge fired again at once (#304).
        In the answer, over the answer alone: an answer restates lines of its thinking, and read with them line_back could end a right
        answer `stuck` (#305)."""
        window = self.out[self.loop_floor:] if self.phase == 'think' else self.out[self.answer_anchor():] if self.phase == 'answer' else self.out
        self.count('repeat check', 'read')
        if self.arm.search_bound and self.phase in ('think', 'answer') and self.phase not in self.search_phases:
            from tools.igc.search_bound import past_root_search, search_fact
            got = past_root_search(self.tok.decode(window[-6144:]))
            if got is not None:
                fact = search_fact(got[0])
                if fact is not None:
                    self.search_hit = (got[0], got[1], fact)
                    self.search_phases.add(self.phase)
                    return True
        if looping(window, self.arm.guard_progress):
            self.count('repeat check', 'held')
            return True
        if self.phase in ('think', 'answer') and self.line_back_due(window):
            self.count('repeat check', 'held')
            return True
        if self.arm.guard_progress and looping(window, False):
            self.count('guard progress', 'held')   # the counting check found a cycle; its rounds are nearly all new: let go
            self.count('repeat check', 'declined: --guard-progress, the rounds are new')
        if self.arm.shape_cap and self.phase in ('think', 'answer'):
            self.count('shape cap', 'read')
        if self.arm.shape_cap and self.phase in ('think', 'answer') and shape_rounds(window, self.ids.digits) >= self.arm.shape_cap:
            self.shape_loops += 1
            self.count('shape cap', 'held')
            return True
        if self.arm.cover_cap and self.phase in ('think', 'answer'):
            start = self.loop_floor if self.phase == 'think' else self.answer_anchor()
            self.count('cover cap', 'read')
            if self.cover.feed(self.out, start, self.early_dropped) >= COVER_SHARE:
                self.cover_loops += 1
                self.count('cover cap', 'held')
                self.cover.__init__(self.ids.digits, self.arm.cover_cap)
                return True
        return False

    def line_back_due(self, window):
        """line_back read every LINE_BACK_EVERY tokens of the window, as docs/antiloop.md states it. repeating() reads it there only when
        the window's length is a multiple of 4,096, which a request of CHUNK tokens after a runner's close (LOOP_CLOSE, its last token
        inside the answer) or a nudge never makes; at a line end repeating() reads it already. True when the line came back."""
        start = self.loop_floor if self.phase == 'think' else self.answer_anchor()
        mark = len(window) // LINE_BACK_EVERY
        base, last = self.line_back_mark
        self.line_back_mark = (start, mark)
        if base != start or mark <= last or not window or window[-1] in self.ids.lines:
            return False
        from tools.igc.external_score import line_back
        return line_back(window)

    def early_cut(self, new):
        """--early-cycle, read at every line end of the tokens just taken (thinking only, since the last nudge), as the replay read it: a
        request runs up to CHUNK tokens with no line stop, so the check at its end alone would come up to 1,024 tokens late. On a hit the
        tokens after that line end are dropped (the loop going on: nothing has read them yet) and the loop is handled. True when it was."""
        if not self.arm.early_cycle or self.phase != 'think' or not new:
            return False
        start = len(self.out) - len(new)
        for i in range(max(start, self.loop_floor), len(self.out)):
            if self.out[i] in self.ids.lines:
                self.count('early cycle', 'read')
            if self.out[i] in self.ids.lines and early_cycle(self.out[self.loop_floor:i + 1]):
                self.count('early cycle', 'held')
                dropped = len(self.out) - (i + 1)
                del self.out[i + 1:]
                self.thought -= dropped
                self.early_dropped += dropped   # a replay hands these tokens back to its trace
                self.early_cycles += 1
                self.on_loop()
                return True
        return False

    def answer_start(self):
        """Where the answer begins: after the last `</think>` (the model's or the runner's close), or 0 when there is none. The list's
        own reverse search (C), not a loop in Python: the same index (tools/test_reply_text_cache.py); the post-`</think>` ban step asks
        it at every token, and the loop cost ~0.8 ms a call at 40k tokens of reply (PB-46 (i))."""
        try:
            return len(self.out) - self.out[::-1].index(self.ids.think_close)
        except ValueError:
            return 0

    def reply_text(self, ids):
        """tok.decode(ids) (PB-46 (i)): the post-`</think>` ban step decodes the whole reply before every sample, a cost that grows with
        the reply (6.5 ms a call at 40k tokens on the PC); the text of the last call is reused when `ids` extend its ids (ReplyText)."""
        cache = self.__dict__.get('_reply_cache')
        if cache is None or cache.tok is not self.tok:
            cache = self._reply_cache = ReplyText(self.tok)
        return cache.decode(ids)

    @property
    def phase(self):
        return self._phase

    @phase.setter
    def phase(self, value):
        """Every phase change comes here: on a change into `answer` from any other phase, the turn's start is kept (answer_start()
        as it is at that moment, the `</think>` that opened the turn), for --turn-anchor. A `</think>` taken while the phase is
        already `answer` (the model writing the mark in its reply) changes no phase (take), so it never moves the turn's start;
        tool_reply and thinking_reopened set `think`, so the next close makes a new start."""
        if value == 'answer' and getattr(self, '_phase', None) != 'answer':
            self._turn_start = self.answer_start() if hasattr(self, 'out') else 0
        self._phase = value

    def answer_anchor(self):
        """Where the answer-turn loop reads start. Off (no --turn-anchor): answer_start(), as before. --turn-anchor (PY4f-tc): where
        the phase last became `answer`; a start the text no longer holds (cut past it, or no `</think>` just before it) falls back to
        answer_start()."""
        if not getattr(self.arm, 'turn_anchor', False):
            return self.answer_start()
        a = getattr(self, '_turn_start', None)
        if a is None or a > len(self.out) or (a > 0 and self.out[a - 1] != self.ids.think_close):
            return self.answer_start()
        return a

    def on_loop(self):
        """A loop in the thinking: a program to test the idea (--loop-hint, at most LOOP_HINTS), else the close (--loop-close), else the
        bench's guard in every arm, MIP or not: a loop that cannot leave would run to the end of the context alone (external_bench).
        With --candidate-close and no final answer yet, a loop with an exact cycle is cut back to one round and nudged (at most LOOP_NUDGES);
        any other loop, or one past the nudges, is closed so the model still answers: a nudge that cut 64 tokens of a line_back loop left the
        loop in place and ended the answer `stuck`, with no answer (#304)."""
        self.count('loop handling', 'held')
        self.count('loop handling', f'in the {self.phase}')
        if self.phase == 'think' and (self.arm.loop_block or self.arm.sandbox_open == 'force') and self.arm.channel \
                and self.loop_hints < LOOP_HINTS:   # --sandbox-open force's loop moment (--loop-block, merged 2026-11-26)
            # --loop-block (token channel phase 4): a loop found is a signal software sees for certain; the block's fence is steered
            # where the loop began, no words with it (no hint); the code, its hypothesis and the reading of its output stay the model's
            floor = self.spans[-1][1] if self.spans else 0
            cut = max(loop_start(self.out) or len(self.out), floor)
            taken = len(self.out) - cut
            del self.out[cut:]
            self.spans = [[s, min(e, cut), k] for s, e, k in self.spans if s < cut]
            self.loop_hints += 1
            if self.out and self.out[-1] not in self.ids.lines:
                self.inject('\n', 'line end')
            self.queue_steer((LOOP_FENCE, 'fence open', 'loop', LOOP_FENCE.strip()))
            self.events.append(dict(kind='loop block', at=len(self.out), cut_tokens=taken, model_tokens=self.model_tokens()))
        elif self.phase == 'think' and self.arm.loop_hint and self.loop_hints < LOOP_HINTS:
            floor = self.spans[-1][1] if self.spans else 0
            cut = max(loop_start(self.out) or len(self.out), floor)
            taken = len(self.out) - cut
            del self.out[cut:]
            self.loop_hints += 1
            self.inject(('' if not self.out or self.out[-1] in self.ids.lines else '\n') + LOOP_HINT, 'loop hint')
            self.events[-1].update(cut_tokens=taken)
            self.enter('loop')
        elif self.phase == 'think' and self.arm.loop_close:
            if self.tracker is not None and not self.tracker.has_live_candidate() and self.loop_nudges < LOOP_NUDGES:
                floor = max(self.spans[-1][1] if self.spans else 0, self.loop_floor)
                start = loop_start(self.out[floor:])
                if start is not None:
                    self.loop_nudges += 1
                    taken = len(self.out) - (floor + start)
                    del self.out[floor + start:]
                    self.inject(LOOP_NUDGE, 'loop nudge')
                    self.events[-1].update(cut_tokens=taken, nudge=self.loop_nudges)
                    self.loop_floor = len(self.out)
                    return
            trim_cut = 0
            if self.arm.loop_trim:
                start = loop_start(self.out[self.loop_floor:])
                if start is not None:
                    cut_at = self.loop_floor + start
                    trim_cut = len(self.out) - cut_at
                    del self.out[cut_at:]
                    self.spans = [[s, min(e, cut_at), k] for s, e, k in self.spans if s < cut_at]
                    self.thought = max(0, self.thought - trim_cut)
                    self.early_dropped += trim_cut
            self.put_search_fact()   # after the trim: the trim cuts repeats, never the fact put to close them
            self.put_loop_value()
            if self.closing_line_at_loop(trim_cut):
                return   # --closing-line: the close comes after the steered closing line (take), as after a quote
            if self.quote_at_loop(trim_cut):
                return   # --channel: the close comes after the steered quote's line (take)
            self.inject(LOOP_CLOSE, 'loop close')
            if trim_cut:
                self.events[-1].update(cut_tokens=trim_cut)
            self.phase = 'answer'
        elif self.phase == 'answer' and self.arm.answer_close and self.answer_closed_at is None:
            if self.search_hit is None and self.rewind_answer():   # a search past its root is over: closed, not resampled
                return
            self.close_answer()   # a loop of equations comes here from the `=` path, any other from the answer's own check
        else:
            self.done('stuck')

    def approx_value(self):
        """--approx-put (round 9 P11): the text ends `X \\approx` (or `≈`) and X is arithmetic: its value to 10 significant digits is put,
        a true approximation under every reading of `\\approx`. Nothing when X is not read (a symbol, a word, pi)."""
        got = self.approx_put_value(self.text())
        if got is None:
            return
        expr, value, put = got
        self.inject(put, 'approx value')
        self.open_window()
        if self.arm.no_digit_join and self.arm.inline_plain:
            self.join_guard = 'approx'
            self.joins_held += 1
        self.events[-1].update(expr=expr[:200], value=value)

    def put_search_fact(self):
        """--search-bound: the search past its root is closed with its result, exact, on a line of its own (the developer, 2026-11-15: tell
        the model, so what it attends to holds the fact), then the phase's close."""
        if self.search_hit is None:
            return
        n, d, fact = self.search_hit
        self.search_hit = None
        self.inject(('' if not self.out or self.out[-1] in self.ids.lines else '\n') + fact + '\n', 'search result')
        self.events[-1].update(n=n, divisor=d, value=fact)

    def put_loop_value(self):
        """--loop-value: a loop is being closed. When the question states a computation (tools.igc.question_read: gold on 160 of 160
        DeepMind rows), its exact value is put on a line of its own first, once: software computes, the model decides what to answer.
        #307: 5 of 15 loop-lc closes were a doubt the close did not settle; 2 were an endless division of the question's own fraction."""
        if not self.arm.loop_value or self.loop_valued:
            return
        got = self.question_computation()
        if got is None:
            return
        self.loop_valued = True
        text = self.text()
        lead = '' if text.endswith('\n') else '\n'
        self.inject(f'{lead}{LOOP_VALUE.format(expr=got[0], value=spelled(got[1]))}\n', 'loop value')
        self.events[-1].update(expr=got[0][:200], value=spelled(got[1]))

    def question_expr(self):
        """--question-quote: (expression, value, its numbers) of the question's one computation, or None; read once."""
        if getattr(self, '_qquote', ()) == ():
            self._qquote = None
            if self.row.get('question'):
                from tools.igc.question_read import read_exact
                from tools.igc.question_quote import numbers_of
                got = read_exact(self.row['question'])
                if got is not None:
                    self._qquote = (got[0], got[1], numbers_of(got[0]))
        return self._qquote

    def copy_cut(self):
        """--question-quote (round 9 P4): a finished line of the model's copies the question's numbers in order but reads to another value
        (a bracket moved, a sign lost): the text after that line is dropped and the question's own words are put there, once. Lines
        before the last put are not read (a cut never crosses software's text). True when it acted."""
        q = self.question_expr()
        if q is None:
            return False
        from tools.igc.question_quote import QUOTE, copy_differs
        start = max(self.quote_scan, self.spans[-1][1] if self.spans else 0)
        line_at = start
        for i in range(start, len(self.out)):
            if self.out[i] not in self.ids.lines:
                continue
            line = self.tok.decode(self.out[line_at:i])
            line_at = i + 1
            if copy_differs(line, q[2], q[1]):
                taken = len(self.out) - (i + 1)
                del self.out[i + 1:]
                self.quoted = True
                if self.arm.channel:   # the channel steers the model to write it at the next request: nothing inserted
                    self.queue_steer((QUOTE.format(expr=q[0]), 'question quote', q[0], q[0]))
                    self.events.append(dict(kind='quote cut', at=len(self.out), model_tokens=self.model_tokens(),
                                            copy=line.strip()[:200], cut_tokens=taken))
                else:
                    self.inject(QUOTE.format(expr=q[0]), 'question quote')
                    self.events[-1].update(copy=line.strip()[:200], cut_tokens=taken)
                self.quote_scan = len(self.out)
                return True
        self.quote_scan = line_at
        return False

    def factor_check(self):
        """--factor-fact: when finished reasoning lines test at least five distinct divisors (>= 4 primes, >= 3 non-divisors)
        of an integer in [100, 10**15], drop trailing tokens past that line and put its true primality/factorization in the thinking."""
        from tools.igc.factor_fact import PAIR_WINDOW, detect
        from tools.igc.mathbackend import _is_prime_small
        n_out = len(self.out)
        self._factor_lines = [(end, ln) for end, ln in self._factor_lines if end <= n_out]
        if self.factor_scan > n_out:
            self.factor_scan = self._factor_lines[-1][0] if self._factor_lines else 0
        span_end = self.spans[-1][1] if self.spans else 0
        start = max(self.factor_scan, span_end)
        if start >= n_out:
            return False
        stop_at = n_out
        for k in range(start, n_out):
            if self.out[k] == self.ids.think_close or self.out[k] in self.ids.ends:
                stop_at = k
                break
        if stop_at <= start or '\n' not in self.tok.decode(self.out[start:stop_at]):
            self.factor_scan = stop_at
            return False
        for i in range(start, stop_at):
            tok_id = self.out[i]
            piece_i = '\n' if tok_id in self.ids.lines else self.tok.decode([tok_id])
            if '\n' not in piece_i:
                continue
            prev_nl = -1
            for k in range(i - 1, -1, -1):
                tk = self.out[k]
                if tk in self.ids.lines or '\n' in self.tok.decode([tk]):
                    prev_nl = k
                    break
            if prev_nl >= 0:
                pk = '\n' if self.out[prev_nl] in self.ids.lines else self.tok.decode([self.out[prev_nl]])
                if pk.endswith('\n'):
                    seg = self.tok.decode(self.out[prev_nl + 1:i + 1])
                else:
                    seg = self.tok.decode(self.out[prev_nl:i + 1]).split('\n', pk.count('\n'))[-1]
            else:
                seg = self.tok.decode(self.out[:i + 1])
            for ln in seg.rsplit('\n', 1)[0].split('\n'):
                if ln.strip():
                    self._factor_lines.append((i + 1, ln))
            if len(self._factor_lines) > PAIR_WINDOW:
                self._factor_lines = self._factor_lines[-PAIR_WINDOW:]
            self.factor_scan = i + 1
            if not piece_i.endswith('\n'):
                continue
            got = detect([ln for _, ln in self._factor_lines], ignore=self.factored_nums)
            if got is None:
                continue
            num, fact, divs, gcd_pair = got
            taken = len(self.out) - (i + 1)
            if taken:
                del self.out[i + 1:]
                self.thought = max(0, self.thought - taken)
                self.early_dropped += taken
            self.factored_nums.add(num)
            n_primes = sum(1 for d in divs if _is_prime_small(d) is True)
            info = dict(expr=str(num), value=fact, num=num, divisors=len(divs), primes=n_primes, fact=fact, cut_tokens=taken)
            if gcd_pair is not None:
                info['gcd_pair'] = list(gcd_pair)
            if self.arm.channel:
                self.queue_steer((f'{fact}\n', 'factor fact', str(num), fact))
                self.events.append(dict(kind='factor cut', at=len(self.out), model_tokens=self.model_tokens(), **info))
            else:
                self.inject(f'{fact}\n', 'factor fact')
                self.events[-1].update(info)
            self.factor_scan = len(self.out)
            return True
        self.factor_scan = stop_at
        return False

    def quote_at_loop(self, cut=0):
        """--question-quote at a thinking loop's close (round 9 P5: `simplify_surd` looped counting the question's brackets): the
        question's words go before the close, settle and close at once (the settle probe: 32 of 49 against 31 for the close alone).
        Under --channel the quote is steered at the next request and the close waits for its line: True, the caller does not close.
        `cut`: the tokens --loop-trim dropped just before (on_loop). Under --channel no close is put here, so the trim is recorded as a
        `loop trim` event of its own (2026-11-28: it left no record before); in the text arm the plain close that follows carries it."""
        if not self.arm.question_quote or self.quoted:
            return False
        q = self.question_expr()
        if q is None:
            return False
        from tools.igc.question_quote import QUOTE
        self.quoted = True
        lead = '' if self.text().endswith('\n') else '\n'
        if self.arm.channel:
            if cut:
                self.events.append(dict(kind='loop trim', before='question quote', at=len(self.out), cut_tokens=cut,
                                        model_tokens=self.model_tokens()))
            if lead:
                self.inject(lead, 'line end')
            self.queue_steer((QUOTE.format(expr=q[0]), 'question quote', q[0], q[0]))
            self.close_after_quote = True
            self.queued_line = (self.steer_queue[-1], None, len(self.events))
            return True
        self.inject(lead + QUOTE.format(expr=q[0]), 'question quote')
        self.events[-1].update(at_loop=True)
        return False

    def closing_line_at_loop(self, cut=0):
        """--closing-line (I6, the developer 2026-11-25): at a thinking loop's close, when the question is one fixed computation, its line
        `expr = value` (the fixed-question line, mip_planner.closing_line) is steered as the thinking's last line and the close waits
        for it (close_after_quote, as a quote's). Only in the thinking; the model writes the final answer itself (class "guided by
        software" when it states that value). Refused, with an event and a count, when there is no fixed rational computation or two
        readings of it disagree: the plain close follows. True when the close now waits for the line."""
        if not (self.arm.closing_line and self.arm.channel) or self.closing_lined:
            return False
        self.closing_lined = True
        from tools.igc.mip_planner import closing_line
        expr, value, why = closing_line(self.row.get('question'))
        if why is None and self.arm.two_evaluators and not _guard(self, 'closing line', expr, value):
            return False   # counted and recorded by the guard (I9); the plain close follows
        if why is not None:
            self.count('closing line', f'declined: {why}')
            self.events.append(dict(kind='closing line refused', why=why, at=len(self.out), model_tokens=self.model_tokens()))
            return False
        self.count('closing line', 'held')
        if not self.text().endswith('\n'):
            self.inject('\n', 'line end')
        self.queue_steer((f'{expr} = {value}\n', 'closing line', expr, value))
        self.events.append(dict(kind='closing line', expr=expr[:200], value=value, at=len(self.out), model_tokens=self.model_tokens(),
                                **(dict(cut_tokens=cut) if cut else {})))
        self.close_after_quote = True
        self.queued_line = (self.steer_queue[-1], self.events[-1], len(self.events))
        return True

    def route_at_start(self):
        """--system-route (a): a question that is one fixed computation question_read.read_exact reads exactly, and that the candidate
        checker reads the same way (no notation with two readings, no word that may change what is asked, the two evaluators agree),
        is answered by software at once: the thinking is closed empty and the box holds the value (class: written by software,
        software's own computation). Nothing is done otherwise."""
        got = self.route_read()
        if got is None:
            self.count('system route (a)', 'declined: not one fixed computation read exactly')
            return False
        value = got[1]
        if isinstance(value, Fraction):
            text = spelled(value)
        elif hasattr(value, 'has_pi') and not value.has_pi():
            from tools.igc.exactexpr import spell
            text = spell(value)
        else:
            return False
        if not self.final_write_ok('system route (a)', got[0], text):
            return False   # the second evaluator does not agree, or does not read it: the model thinks as usual
        self.write_final(CLOSE + f'The final answer is $\\boxed{{{text}}}$.', 'exact answer', expr=got[0], value=text,
                         sub='software_computation', via='route')
        self.count('system route (a)', 'acted')
        return True

    def code_answer_at_start(self):
        """--code-answer (PY4 (c)): a code_output question whose program has a usable box value (tools/igc/code_check.py) is answered
        by software at once: the thinking is closed empty and the final answer is written in the set's own form (class: written by
        software, software's own computation). The write passes the trust gate's `answer_now` on the form program output."""
        from tools.igc import code_check
        rec = (getattr(self.arm, 'code_box', None) or {}).get((self.row or {}).get('id'))
        if code_check.box_value(rec) is code_check.UNREAD:
            self.count('code answer', 'declined: no usable box value (' + str((rec or {}).get('status') or 'no record') + ')')
            return False
        value = rec['value_repr']
        if not self.final_write_ok('code answer', f"f({rec['input']})", value, program=rec):
            return False
        self.write_final(CLOSE + code_check.answer_text(rec['input'], value), 'exact answer', expr=f"f({rec['input']})"[:200],
                         value=value, sub='software_computation', via='code answer', program=rec.get('program'))
        self.count('code answer', 'acted')
        return True

    def route_read(self):
        """The one reader of a question that is one fixed computation, for every write of its value (--system-route (a),
        --exact-answer, --verified-close): question_read.read_exact, kept only when candidate_check reads the question the same way
        (the fixed route with the same expression: no notation with two readings, the two readings of the evaluators agree, no word
        that may change what is asked). (expression, value) or None."""
        q = (self.row or {}).get('question')
        if not q:
            return None
        from tools.igc import candidate_check as cc
        from tools.igc.question_read import read_exact
        got = read_exact(q)
        if got is None:
            return None
        qr = cc.read_question(q)
        if qr.kind != 'fixed' or qr.expr != got[0]:
            return None
        return got

    def final_write_ok(self, mechanism, expr, value, how='value', candidate=None, program=None):
        """Every value software writes into a final answer goes through the second evaluator (tools/igc/second_eval.py), always
        (not only under --two-evaluators): written only when the two agree; a value the second evaluator does not read is not written
        (the withdrawn-items review, 2026-11-26: --exact-answer and --verified-close were not guarded). And since the review of
        2026-11-26 (R5) the second evaluator also reads the question's own text by its own path: the value of a fixed computation
        against second_eval.read_question (how 'value'), a candidate against the question's own equations (how 'equation',
        `candidate` the value written); a question it does not read refuses the write. A refusal is counted and recorded as an event
        `two evaluators refused`.
        Before both (the third review of 2026-11-26): the trust gate (tools/igc/trust_gate.py) at the point of the act: the question
        and the value written must be in a trusted form, read again by the gate's own parsers; --system-route (a) is the act
        `answer_now` (the form 'fixed arithmetic' only), every other write the act `write`. A refusal is counted and recorded as an
        event `trust gate refused`."""
        written = candidate if candidate is not None else value
        if program is not None:
            # the form program output (PY4 (c)): the gate re-reads the program and its box record; the second evaluator of this form
            # is the box's second run in another process, which the gate requires to agree (trust_gate.program_act_allowed)
            if not Rollout.gate(self, 'answer_now', mechanism, written, what='final write, ', program=program):
                return False
            self.count(mechanism, 'final write: the box\'s two runs agree')
            return True
        # the gate, through the chokepoint: Rollout.gate asks trust_gate.act_allowed('write' or 'answer_now', ...) and gives the
        # licence the write's put needs (J1 of round 4); called unbound so a stub with the row, the events and count() takes the same
        # path
        if not Rollout.gate(self, 'answer_now' if mechanism == 'system route (a)' else 'write', mechanism, written,
                            what='final write, '):
            return False
        from tools.igc.second_eval import confirm, confirm_question, confirm_question_equations
        verdict, detail = confirm(expr, value, how)
        if verdict == 'agree':
            q = (self.row or {}).get('question') or ''
            if how == 'equation':
                verdict, detail = confirm_question_equations(q, candidate) if candidate is not None else ('not read', 'no candidate')
            elif how == 'value':
                verdict, detail = confirm_question(q, value)
            else:
                verdict, detail = 'not read', f'the question is not read for `{how}`'
        if verdict == 'agree':
            self.count(mechanism, 'final write: the second evaluator agrees')
            return True
        self._licence = None   # the gate allowed it, the second evaluator did not: no write
        self.count(mechanism, 'declined: final write, the second evaluator ' + ('differs' if verdict == 'differ' else 'does not read it'))
        self.events.append(dict(kind='two evaluators refused', by=mechanism, at=len(getattr(self, 'out', ())), policy='final write', verdict=verdict,
                                read=str(expr)[:200], refused=str(value)[:200], second=str(detail)[:200]))
        return False

    def write_final(self, text, kind, expr='', value='', sub='', via='', **more):
        """The one write of a final answer by software: `text` put, the event of `kind` (answer_class's WRITTEN_KINDS) with its
        sub-label, the end of turn, done."""
        self.inject(text, kind)
        self.events[-1].update(via=via, sub=sub, expr=str(expr)[:200], value=value, **more)
        ids = getattr(self, 'ids', None)
        end = getattr(ids, 'end_of_turn', None) if ids is not None else end_of_turn_id(self.tok)
        if end is not None:   # R19: the end of turn of the template in hand; none known: the answer ends without one
            self.out.append(end)
        self.done('stop')

    def verified_write_checks(self, value):
        """--system-route (b): the equations the second evaluator checks before the verified value is written: the question's
        computation for a fixed one, each stated equation with the candidate put in for one unknown; None when the second evaluator
        has nothing it can read (an inequality, a named operation, an identity, vectors): then the value is not written."""
        from tools.igc import candidate_check as cc
        q = (self.row or {}).get('question') or ''
        qr = cc.read_question(q)
        if qr.kind == 'fixed':
            return [(qr.expr, value, 'value')]
        if qr.kind != 'conditions' or len(qr.unknowns) != 1 or qr.asks != 'value':
            return None
        out = []
        for c in qr.conditions:
            if set(c.rels) != {'='}:
                return None
            sides = [cc._put_letter(t, qr.unknowns[0], '(' + value + ')', times=True) for t, _ in c.sides]
            out.append((' = '.join(sides), None, 'equation'))
        return out or None

    def return_false_answer(self):
        """--system-route (c): the final answer the model wrote is checked against the question; when it is proved false (an exact
        check, never on unknown), the answer is discarded, the text goes back to before the close, and the fact line is put in the
        thinking (what software computed: the condition that fails with both values, or that the value is not the computation's;
        never the right value). At most ROUTE_RETURNS times; then the answer stands. True when it sent the answer back."""
        if self.returns >= ROUTE_RETURNS or not (self.row or {}).get('question'):
            return False
        from tools.igc import candidate_check as cc
        from tools.igc.standard_score import math_answer
        text = self.text()
        fin = math_answer(text)
        if not fin:
            return False
        q = self.row['question']
        v = cc.check(q, fin)
        if v.status != 'false':
            return False
        fact = cc.fact_line(v, fin)
        if not fact:
            return False
        # the third review of 2026-11-26: a false act only in a trusted form. Rollout.gate asks trust_gate.act_allowed('return', ...)
        # and gives the licence the put below needs (the chokepoint, round 4; tools/test_act_points.py checks it from the source)
        if not self.gate('return', 'system route (c)', fin):
            return False
        floor = self.reopen_thinking()
        if floor is None:
            return False
        self.returns += 1
        self.inject(('' if self.text().endswith('\n') else '\n') + fact + '\n', 'answer returned')
        self.events[-1].update(fact=fact[:300], answer=fin[:200], returns=self.returns, floor=floor)
        self.count('system route (c)', 'answer returned')
        self.thinking_reopened()
        return True

    def reopen_thinking(self):
        """The cut of a send-back (--system-route (c), --code-return): the answer and its `</think>` taken out, so the thinking is
        open again; the floor (the end of software's last put before the cut, else 0), or None when there is no `</think>`."""
        start = self.answer_start()
        if start <= 0:
            return None
        cut = start - 1   # the `</think>` itself goes too: the thinking is open again
        floor = self.spans[-1][1] if self.spans and self.spans[-1][1] <= cut else 0
        del self.out[max(cut, 0):]
        self.spans = [[a, min(b, len(self.out)), k] for a, b, k in self.spans if a < len(self.out)]
        return floor

    def thinking_reopened(self):
        self.phase = 'think'
        self.answer_closed_at = None
        self.loop_floor = len(self.out)

    def return_false_code(self):
        """--code-return (modules plan PY4d; ruling 13 and the 2026-11-26 ruling "an answer the model wrote that software proves false
        may be sent back to the thinking with the reason"): the final answer of a code_output row, read by the set's own scorer, against
        the box value by the set's `==` (code_check.returned_fact); unequal, an exact check, and the trust gate's `return` on the form
        program output: the answer and its `</think>` are cut and the false side put in the thinking (`f(<input>) != <stated>.`, never
        the box value), the model concludes again. Equal, unread (unknown), no usable box value: the answer stands. At most
        ROUTE_RETURNS times; then the answer stands. True when it sent the answer back."""
        from tools.igc import code_check
        rec = (getattr(self.arm, 'code_box', None) or {}).get((self.row or {}).get('id'))
        if rec is None:
            return False
        got = code_check.returned_fact(self.text(), rec)
        if got.fact is None:
            self.count('code return', f'stands: {got.why}')
            return False
        if self.code_returns >= ROUTE_RETURNS:
            self.count('code return', 'held: the bound')
            return False
        if not self.gate('return', 'code return', got.stated, program=rec):
            return False
        floor = self.reopen_thinking()
        if floor is None:
            return False
        self.code_returns += 1
        self.inject(('' if self.text().endswith('\n') else '\n') + got.fact + '\n', 'code answer returned')
        self.events[-1].update(fact=got.fact[:300], stated=got.stated[:200], path=got.path, returns=self.code_returns, floor=floor,
                               program=rec.get('program'))
        self.count('code return', 'answer returned')
        self.thinking_reopened()
        reader = getattr(self, 'code_reader', None)
        if reader is not None:   # (a)'s one-act latch counts acts between two conclusions: one more check act after a return
            reader.reopened()
        return True

    def queued_line_written(self, line, new):
        """The reply after a queued line (--closing-line, a question quote at a loop): True when its text is what the request wrote,
        whether the channel steered it or the model wrote the same (the text is the line either way); the line's act event, and the
        channel's `steered value` event of it, are marked `applied`. False: not applied, handled by queued_line_lost."""
        item, act, since = line
        text, kind = item[0], item[1]
        written = self.tok.decode(new).strip() == text.strip()
        steer = next((e for e in self.events[since:] if e.get('kind') == 'steered value' and e.get('what') == kind), None)
        if written:
            for e in (act, steer):
                if e is not None:
                    e['applied'] = True
            self.count(kind, 'applied')
            return True
        self.queued_line_lost(item, act, steer, new)
        return False

    def queued_line_lost(self, item, act, steer, new):
        """A queued line that did not come back as its text (2026-11-25, the L4 look at I6: the shim's 50 ms wait ran out at the
        request after the close and the model wrote its own line, 2 of 7 closing lines). Nothing is written in its place as text (MIP
        steers, it does not insert) and it is not asked again: the model's text of that request is cut and the close is the plain one,
        the close the arm makes without the line, so the answer goes on as the measured baseline does. A retry would add a request
        whose seq 0 waits on the same service that was just late, and its line would land after a cut the model never saw. The act
        and the steered-value event are marked `applied: False` with the reason, and answer_class does not count the value."""
        text, kind = item[0], item[1]
        if item in self.steer_queue:   # never asked for (no request reached its seq 0): it must not be steered at a later request
            self.steer_queue.remove(item)
        if steer is None:
            why = 'no plan: the service made none at the next request'
        elif steer.get('refused'):
            why = 'refused'
        elif steer.get('withheld'):
            why = 'withheld'
        elif steer.get('declined'):
            why = 'declined'
        elif steer.get('dropped') and steer.get('dropped_node', 0) == 0 and not steer.get('soft'):
            why = 'no plan in time: the request\'s first sample went on without it (the shim\'s wait ran out)'
        elif steer.get('dropped'):
            why = 'dropped: the text left the plan'
        else:
            why = 'not finished when the reply came'
        for e in (act, steer):
            if e is not None:
                e['applied'] = False
                e['not_applied'] = why
        self.count(kind, 'not applied: ' + why.split(':')[0])
        dropped = len(new)
        if dropped:
            del self.out[-dropped:]
            self.spans = [[a, min(b, len(self.out)), k] for a, b, k in self.spans if a < len(self.out)]
            if self.phase == 'think':
                self.thought = max(0, self.thought - dropped)
            self.early_dropped += dropped
        self.events.append(dict(kind='queued line not applied', what=kind, why=why, cut_tokens=dropped, at=len(self.out),
                                model_tokens=self.model_tokens()))
        self.inject(LOOP_CLOSE, 'loop close')   # the plain close, as the arm without the line closes
        self.phase = 'answer'

    def take_pending(self):
        """--channel: the next plan the driver handed the channel, (text, kind, expr, value), or None."""
        return self.steer_queue.pop(0) if self.steer_queue else None

    def count(self, mechanism, what):
        """D5: one more `what` for `mechanism` (read: its condition was looked at; held: it held; declined: ...: it held and the
        mechanism did not act, with the reason). Counts only; nothing reads them to decide (tools/igc/detect_report.py)."""
        m = self.dcount.setdefault(mechanism, {})
        m[what] = m.get(what, 0) + 1

    def _stream_act_gate(self, act):
        """The gate's question for a stream action that is an act (Rollout.gate's arguments), or None for one that is not: B's close
        (the candidate value), C's step back on a candidate (its value) or on a line of the thinking (the line's form, from the
        registry: `closed line decomposition`)."""
        info = act.info or {}
        if act.kind == 'close' and act.by == 'code_check':   # PY4 (a): the form program output, its box record re-read by the gate
            return ('close', 'verified candidate close', str(info.get('value') or ''), None, '',
                    (getattr(self.arm, 'code_box', None) or {}).get((self.row or {}).get('id')) or {})
        if act.kind == 'close':
            return ('close', 'verified candidate close', str(info.get('value') or ''))
        kind = str(act.steer[1]) if act.steer is not None and len(act.steer) > 1 else ''
        if kind.startswith('wrong path'):
            if 'unit' in info:   # ClosedEquationReader._wrong_path: a false line, not a candidate
                return ('wrong_path', kind, str(info['unit']), 'closed line decomposition')
            return ('wrong_path', kind, str(info.get('value') or ''))
        return None

    def queue_steer(self, item):
        """The one way a plan reaches the channel's queue (steered at the next request's first sample). A plan of an act kind
        (trust_gate.ACT_KINDS: a wrong-path line or lowered value) needs the gate's licence, as a put does (Rollout.inject)."""
        from tools.igc import trust_gate
        need = trust_gate.ACT_KINDS.get(item[1]) if len(item) > 1 else None
        if need is not None:
            lic, self._licence = getattr(self, '_licence', None), None
            if lic is None or lic[0] not in need or lic[1] != len(self.events):
                raise trust_gate.GateBypass(f'a plan of the act kind {item[1]!r} without the gate\'s licence (licence: {lic})')
        self.steer_queue.append(item)

    def take_stream_action(self):
        """--stream-act (token channel S2, S9): the action a stream detector asked for in the channel's service
        (tools/igc/stream_detect.py), applied here because a cut still needs a request. The text after the finding's position is
        dropped (as early_cut drops it) and, for a loop, the loop is handled as the driver's own checks would (on_loop); a step back
        also hands its plan to the channel (steered at the next request's first sample). Refused, with an event, when the text no
        longer holds the finding (`tail`) or the cut would cross software's text. True when it acted."""
        act = self.stream_hook(self)
        if act is None:
            return False
        at, tail = act.at, list(act.tail)
        info = dict(info=act.info) if getattr(act, 'info', None) else {}   # what a reader read (--closed-equation, --algorithm-track)
        if at is None or at >= len(self.out) or (tail and self.out[at + 1 - len(tail):at + 1] != tail):
            self.events.append(dict(kind='stream action refused', by=act.by, at=at, why='the text moved', **info))
            if info:
                self.count('stream ' + act.by, 'declined: the text moved')
            return False
        cut = at + 1 - act.back
        floor = self.spans[-1][1] if self.spans else 0
        if cut < floor:
            self.events.append(dict(kind='stream action refused', by=act.by, at=at, why='the cut would cross software\'s text', **info))
            if info:
                self.count('stream ' + act.by, 'declined: the cut would cross software\'s text')
            return False
        if act.by == 'code_check' and act.steer is not None:
            # PY4: the value steered is checked again against the box record before anything is cut; a value that is not the
            # record's stops the mechanism for this answer (it cannot happen while the value comes from the record: test_code_check)
            from tools.igc import code_check
            rec = (getattr(self.arm, 'code_box', None) or {}).get((self.row or {}).get('id'))
            if getattr(self, 'code_stopped', False) or not code_check.steer_ok(rec, act.steer[3] if len(act.steer) > 3 else None):
                self.code_stopped = True
                self.events.append(dict(kind='code output refused', by=act.by, at=at, why="the steered value is not the box record's",
                                        **info))
                self.count('code check', "stopped: a steered value that is not the box's")
                return False
        gated = self._stream_act_gate(act)
        if gated is not None and not self.gate(*gated):
            # the chokepoint (round 4): the reader asked the gate when it found the act; the act is asked again here, where it is
            # applied, before anything is cut (a finding from a service or a reader built elsewhere is not trusted to have asked)
            self.events.append(dict(kind='stream action refused', by=act.by, at=at, why='the trust gate', **info))
            return False
        dropped = len(self.out) - cut
        close = self.ids.think_close
        removed = self.out[cut:]
        del self.out[cut:]
        self.spans = [[s, min(e, cut), k] for s, e, k in self.spans if s < cut]
        if self.thinking and self.phase == 'answer' and close in removed and close not in self.out:
            # the service read the finding in the thinking after the driver had already taken the request that closed it (the
            # service lags the shim); the cut removes that `</think>`, so the answer is in its thinking again. Any stream act, not
            # --tool-open's alone (found 2026-12-02 for it; on LANTA, 2026-12-15, the fake shim's ~40 ms a message under Nagle left
            # --search-steer's fact unplanned, `no plan: the service made none`, and V1's close skipped as if in the answer). Not
            # under --no-think: the thinking closed in the prompt, and a `</think>` the reply writes is answer text
            self.phase = 'think'
            self.thought = max(0, self.thought - removed.index(close))
        elif self.phase == 'think' and close in self.out[floor:]:
            self.phase = 'answer'   # the finding was in the answer this request opened: handled as an answer loop
        elif self.phase == 'think':
            self.thought = max(0, self.thought - dropped)
        self.early_dropped += dropped
        self.join_guard = False
        self.events.append(dict(kind='stream action', by=act.by, action=act.kind, at=cut, cut_tokens=dropped,
                                model_tokens=self.model_tokens(), **info))
        self.count('stream ' + act.by, 'acted')
        if act.by == 'code_check' and getattr(self, 'code_reader', None) is not None:
            # PY4: the reader commits the act here, where it is applied (its one-act latch, (b)'s never twice, V3's bound; an offer
            # the request went past is not dropped: docs/failures.md S21)
            self.code_reader.applied(act.kind, act.info)
        if info and isinstance(act.info.get('n'), int) and act.by == 'algorithm_track':
            self.factored_nums.add(act.info['n'])   # the tracker's fact for N given: --factor-fact does not give it again
        if act.steer is not None:
            if gated is not None and act.kind != 'close':
                self.gate(*gated)   # allowed above, nothing changed since: the licence of this plan (queue_steer)
            self.queue_steer(tuple(act.steer))
        if act.by == 'search_steer':
            # --search-steer (ruling 12): the step back before the guessed name and, with an atom, the fact queued for the channel;
            # its own kind, provenance in the record only (the text steered carries none). mark_applied says whether it was applied
            # and whether its first step was raised or inserted and forced
            si = act.info or {}
            keep = ('search_steer', 'atom_id', 'source_url', 'char_span', 'score', 'atoms', 'name', 'name_token', 'feature', 'threshold',
                    'top_k', 'form')
            ev = dict(kind='retrieved' if act.steer is not None else 'search step back', at=cut, model_tokens=self.model_tokens(),
                      cut_tokens=dropped, **{k: si[k] for k in keep if k in si})
            if 'value' in si:
                ev['feature_value'] = si['value']   # not `value`: the event carries no value software put (answer_class)
            self.events.append(ev)
            if act.steer is None:   # the step back alone (SE3's arm (c)): the model writes on from the line start with another draw
                self.reseed += 7919
        if act.by == 'tool_open':
            # --tool-open (TL4): the line that was about to state a tool's quantity is cut; the call's opening (forced, or biased for
            # one step) is queued for the channel. No value: the run of the call is TL1's. mark_applied says whether it was applied
            si = act.info or {}
            self.events.append(dict(kind='tool open', at=cut, model_tokens=self.model_tokens(), cut_tokens=dropped,
                                    **{k: si[k] for k in ('tool_open', 'tool', 'quantity', 'line', 'bias') if k in si}))
        if act.by == 'code_check' and act.kind != 'close':
            # PY4 (a) unequal / (b): the step back to the stated value and the box value queued for the channel (kind `code output`);
            # mark_applied says whether it was applied and whether its first step was raised or inserted and forced
            ci = act.info or {}
            self.events.append(dict(kind=CODE_KIND, at=cut, model_tokens=self.model_tokens(), cut_tokens=dropped,
                                    **{k: ci[k] for k in ('code_check', 'stated', 'box', 'form', 'line', 'program') if k in ci}))
        if act.kind == 'loop':
            self.on_loop()
        elif act.kind == 'close' and self.phase == 'think':
            # --verified-candidate-close (B, the developer 2026-11-26): the model's stated candidate was checked true and the whole
            # answer; the thinking closes after its line and the model answers with its own value (class: the model's own, the
            # touch counted). Nothing is written but the close.
            self.gate(*gated)   # allowed above, nothing changed since: the licence of the put
            self.inject(CLOSE if self.text().endswith('\n') else LOOP_CLOSE, 'verified candidate close')
            self.events[-1].update(**{k: v for k, v in (act.info or {}).items() if k in ('value', 'route', 'line', 'program',
                                                                                         'after_steer')})
            self.count('verified candidate close', 'acted')
            self.phase = 'answer'
            if self.arm.system_route and (act.info or {}).get('value'):
                # --system-route (b): the value the model wrote, checked exactly against the question and certified the whole
                # answer, is written as the final answer, as the model wrote it (class: written by software, the model's value),
                # when the second evaluator agrees on every check; otherwise the thinking stays closed and the model answers
                from tools.igc.trust_gate import written_value
                value = written_value(act.info['value'])   # the bare value, boxed once (J2 of round 4)
                checks = self.verified_write_checks(value)
                if checks is not None and all(self.final_write_ok('system route (b)', e, v, how, candidate=value)
                                              for e, v, how in checks):
                    self.write_final(f'The final answer is $\\boxed{{{value}}}$.', 'verified close', value=value,
                                     sub='model_verified_value', via='route')
                else:
                    self.count('system route (b)', 'declined: the second evaluator has no check it reads, or one differs')
        if not self.finish and self.left() <= 0:
            self.done('length')
        return True

    def gate_due(self):
        """--verify-gate: once per answer, when the question gives an equation and asks for all its solutions."""
        if not self.arm.verify_gate or self.gated:
            return False
        q = (self.row.get('question') or '').split('\n\nPut the final answer')[0]
        return '=' in q and _ALL_SOLUTIONS.search(q) is not None

    def rewind_answer(self):
        """--answer-rewind (round 9 P12): forcing the final answer out of a looping answer boxed whatever was on the page (all 3 answers the
        close hurt in round 9 came after the forced cue; forced extraction fails where free continuation answers, arXiv 2604.06613). So the
        loop is cut out whole and the model writes on from before it with another seed, at most N times; nothing is put. When the question
        is one computation (--exact-answer) the cue already carries the exact value, so no rewind. True when it rewound."""
        if self.rewinds >= self.arm.answer_rewind or self.exact_value() is not None:
            return False
        floor = max(self.answer_anchor(), self.spans[-1][1] if self.spans else 0)
        start = loop_rewind(self.out[floor:])
        if start is None:
            return False
        where = self.anchor_fields()   # before the cut: the cut may take the last mark with it
        taken = len(self.out) - (floor + start)
        del self.out[floor + start:]
        self.rewinds += 1
        self.reseed = 7919 * self.rewinds
        self.checked = len(self.out)
        self.join_guard = False
        self.events.append(dict(kind='answer rewind', at=len(self.out), model_tokens=self.model_tokens(), cut_tokens=taken,
                                rewind=self.rewinds, **where))
        return True

    def anchor_fields(self):
        """--turn-anchor (PY4f-tc): what an answer-turn act records of where its reads started, read before the act cuts anything:
        `anchor` (answer_anchor(), the turn's start), `answer_start` (after the last `</think>`, where the reads would start with the
        flag off), `before_last_mark` (anchor < answer_start: the window held a mark the model wrote in its reply, so the anchored
        path is what fired), `reads_held` (the cumulative `held` counts of the answer's reads at the act: the read that fired is the
        one that grew since the previous act). Counted under `turn anchor`. Empty with the flag off: the records of every other arm
        are as before."""
        if not getattr(self.arm, 'turn_anchor', False):
            return {}
        anchor, start = self.answer_anchor(), self.answer_start()
        self.count('turn anchor', 'act: window from the turn start, before the last mark' if anchor < start
                   else 'act: window from the last mark (no mark in the reply)')
        return dict(anchor=anchor, answer_start=start, before_last_mark=anchor < start,
                    reads_held={k: self.dcount.get(k, {}).get('held', 0) for k in ('repeat check', 'shape cap', 'cover cap')})

    def close_answer(self):
        """--answer-close: the answer loops after its thinking was closed. An exact cycle is cut back to one round (so the cue does not land
        inside the 300th `918`), then the final-answer cue is put and the model writes one value, at most ANSWER_CLOSE_TOKENS, to a line end."""
        floor = max(self.answer_anchor(), self.spans[-1][1] if self.spans else 0)
        start = loop_start(self.out[floor:])
        where = self.anchor_fields()   # before the cut: the cut may take the last mark with it
        taken = 0
        if start is not None:
            taken = len(self.out) - (floor + start)
            del self.out[floor + start:]
        self.join_guard = False
        self.put_search_fact()
        self.put_loop_value()
        exact = self.exact_value()
        own = self.own_exact() if exact is None else None
        self.inject(ANSWER_CLOSE, 'answer close')
        self.events[-1].update(cut_tokens=taken, **where)
        self.answer_closed_at = len(self.out)
        if own is not None and self.final_write_ok('verified close', own[0], own[1]):
            # --verified-close: the model wrote the question's exact value itself, then looped on another reading; the box holds the
            # model's own spelling of it, chosen by software (counted apart). The routing mode's write (route (b)), at the answer close
            self.write_final('{' + own[1] + '}$.', 'verified close', expr=own[0], value=own[1], sub='model_verified_value', via='cue')
            return
        if exact is not None and self.final_write_ok('exact answer', exact[0], spelled(exact[1])):
            # --exact-answer: the question states one computation, so the value after the cue is software's (2783#0: the cue cut `Let's
            # provide the fraction` and the model wrote `{0}`). Spelled with `{` here; the cue itself still ends before it (0e14ca1).
            # The routing mode's reader and write (route (a)), at the answer close
            value = spelled(exact[1])
            self.write_final('{' + value + '}$.', 'exact answer', expr=exact[0], value=value, sub='software_computation', via='cue',
                             copied=None)

    def question_computation(self):
        """question_read's (expression, exact value) for this row's question, or None; read once per answer."""
        if self._question == ():
            self._question = None
            if self.row.get('question'):
                from tools.igc.question_read import read
                self._question = read(self.row['question'])
        return self._question

    def own_exact(self):
        """--verified-close: (the question's computation, the model's last spelling of its exact value) when the question states one fixed
        computation (question_read.read_exact, a rational value) and the model wrote that value itself, else None."""
        if not self.arm.verified_close or not self.row.get('question'):
            return None
        got = self.route_read()
        if got is None or not isinstance(got[1], Fraction):
            return None
        return model_spelling(self.text(), got[1]) and (got[0], model_spelling(self.text(), got[1]))

    def exact_value(self):
        """--exact-answer: the question's computation and its exact value when the question states one, else None."""
        if not self.arm.exact_answer:
            return None
        if self._exact == ():
            self._exact = None
            if self.row.get('question'):
                got = self.route_read()   # a Fraction, or an exactexpr.Value for a surd question (round 9 3480, 9937)
                self._exact = got if got is not None and (isinstance(got[1], Fraction) or hasattr(got[1], 'has_pi')) else None
        return self._exact

    def exact_box(self):
        """--exact-answer at the answer's end (round 9, 4B NVFP4 W4A8, llama.cpp): the model wrote `-73388/36903 \\approx -1.9886` and
        boxed `-1.9886` on purpose; told the exact value (loop value, the class-C settle line) it still chose a decimal. When the question
        states one computation whose value is not an integer and the answer's last box holds a shortening of that value (rounded, cut, its
        integer part, or its own digits within 0.1 %), the box gets the exact value.
        Widened after round 9's reading (1505#0: the model took `(-25)/X*1/(-4)` as `-25/(X/(-4))` and boxed -12.375 for -198): when the
        question is the computation, its value is the answer (the developer), so any last box whose value is not the exact value gets it,
        integer values included. A box that already holds the exact value, in any spelling read, is left alone. `held` says which it was."""
        exact = self.exact_value()
        if exact is None or self.arm.system_route:
            return   # under --system-route a question read exactly is answered at once and a false answer goes back (one act a finding)
        if not self.final_write_ok('exact answer', exact[0], spelled(exact[1])):
            return
        end = self.out.pop() if self.out and self.out[-1] in self.ids.ends else None
        start = max(self.answer_start(), self.spans[-1][1] if self.spans else 0)
        j = len(self.out)
        while j > start and '\\boxed' not in self.tok.decode(self.out[j:]):
            j -= 1
        tail = self.tok.decode(self.out[j:])
        at = tail.rfind('\\boxed{')
        inner = _box_inner(tail, at + len('\\boxed{')) if at >= 0 else None
        if inner is None or _holds(tail[at + 7:inner], exact[1]):
            if end is not None:
                self.out.append(end)
            return
        value = spelled(exact[1])
        copied = tail[at + 7:inner]
        held = 'shortening' if isinstance(exact[1], Fraction) and exact[1].denominator != 1 and _shortening(copied, exact[1]) else 'other value'
        del self.out[j:]
        self.inject(tail[:at + 7] + value + tail[inner:], 'exact answer')
        self.events[-1].update(via='box', held=held, expr=exact[0][:200], value=value, copied=copied[:120], sub='software_computation')
        if end is not None:
            self.out.append(end)

    def whole_line(self):
        """The --whole-hint's step written as a line of its own, with no `=` (pc-whole dm mul_div 3350: the whole expression, then pieces):
        its value is put after it, computed whole."""
        from tools.igc.mathexpr import _OPERATOR, evaluate
        line = self.text().rstrip('\n').rsplit('\n', 1)[-1]
        expr = re.sub(r'^\s*(?:[A-Za-z][A-Za-z ]*:\s*)?', '', line).strip().strip('$').replace('\\[', '').replace('\\]', '').strip()
        if not expr or not _OPERATOR.search(expr.lstrip('-−')):
            return
        value = evaluate(expr)
        if value is None:
            return
        self.whole_pending = False
        shown = self.question_value(spelled(value))
        self.inject(f'= {shown}\n', 'inline value')
        self.events[-1].update(expr=expr[:200], value=shown, whole=True)
        self.give(shown)

    def question_value(self, value):
        """--question-value (MIP catch point 1): the whole value is the computation the question states, read by software
        (tools.igc.question_read), when it states one and the model's copy of it gives another value. pc4/pc8 lost 4 DeepMind rows to a
        copied sign or term; question_read gives gold on 160 of 160."""
        if not self.arm.question_value:
            return value
        from tools.igc.mathexpr import evaluate
        got = self.question_computation()
        if got is None or evaluate(value) == got[1]:
            return value
        if self.arm.two_evaluators and not _guard(self, 'question value', got[0], spelled(got[1])):
            return value
        self.events.append(dict(kind='question value', at=len(self.out), model_tokens=self.model_tokens(), copied=value,
                                expr=got[0][:200], value=spelled(got[1])))
        return spelled(got[1])

    def give(self, value):
        from tools.igc.mathexpr import evaluate
        v = evaluate(value)
        if v is not None:
            self.given.append(v)

    def _hand_off_write(self, value, kind, sub, line, cut_at=None):
        """--hand-off's box (J1, round 4): `value` written as the final answer only when the question is one fixed computation read
        exactly (route_read) and final_write_ok passes (the trust gate's `write`: the value is THE answer of a trusted form; then the
        second evaluator). The model's line is cut at `cut_at` first when given. True when written."""
        got = self.route_read()
        if got is None:
            self.count('hand-off', 'declined: final write, the question is not one fixed computation read exactly')
            return False
        if not self.final_write_ok('hand-off', got[0], value):
            return False
        if cut_at is not None:
            del self.out[cut_at:]
        self.write_final(f'\\boxed{{{value}}}', kind, expr=got[0], value=value, sub=sub, via='hand-off', cut=line[:120])
        return True

    def restated(self, line_ended):
        """--hand-off: the line now being written only restates a value software gave (an ended line that is just that number, or a
        decimal expansion of it 30 places long). It is cut, and HAND_OFF leads the model to its answer. True when it cut."""
        from fractions import Fraction
        floor = self.spans[-1][1] if self.spans else 0   # never take back what the runner put in
        start = len(self.out)
        while start > floor and (start == len(self.out) or self.out[start - 1] not in self.ids.lines):
            start -= 1
        if start <= floor and floor:
            start = floor
        line = self.tok.decode(self.out[start:]).rstrip('\n')
        hit = False
        m = _RESTATE.fullmatch(line) if line_ended else None
        if m:
            try:
                got = Fraction(m.group(1).replace(',', ''))
                hit = any(got == v for v in self.given)
            except (ValueError, ZeroDivisionError):
                hit = False
        refused = False
        if hit and self.phase == 'answer' and start >= floor:
            # the model wrote the value itself: its answer is closed with that value as it wrote it. A lead let the model answer from its
            # own belief instead: pc6/pc7 `= -18`, then 18 (P('-') 0.02-0.22 after the lead, HF 4B, probe/sign_drop.py). Developer, 2026-11-04
            # J1 (round 4): the box ends the answer, so it is a write: only through final_write_ok (the gate, then the second
            # evaluator), against the question's own computation; a value software gave is not thereby the answer
            if self._hand_off_write(m.group(1), 'hand-off close', 'model_verified_value', line):
                return True
            refused = True
        if self.phase == 'answer' and start >= floor:
            # a rounded or endless decimal of a fraction software gave (pc8 4104: 1539439/2572, then `= 598.5377138413301`, boxed and
            # scored wrong; 5081 ran an endless one to the guard): closed with software's exact value (developer, 2026-11-04)
            near = _EXPANSION.search(line)
            if not near and m:
                near = m
            if near:
                try:
                    got = Fraction((near.group(1) if near is m else near.group()).replace(',', ''))
                except (ValueError, ZeroDivisionError):
                    got = None
                exact = next((v for v in self.given if v.denominator != 1 and got is not None and got != v
                              and abs(got - v) <= abs(v) * Fraction(1, 1000)), None)
                if exact is not None:
                    if self._hand_off_write(spelled(exact), 'hand-off close exact', 'software_computation', line, cut_at=start):
                        return True
                    refused = True
        if refused:
            return False   # a write the gate or the second evaluator refused: nothing acts in the answer; the model writes on
        expansion = _EXPANSION.search(line)
        if not hit and expansion:
            got = Fraction(expansion.group())
            # the model's own digits drift (pc4-whole 2289: -0.00000201862999... for -37/18329827 = -0.0000020185...): within 0.1 %
            hit = any(abs(got - v) <= abs(v) * Fraction(1, 1000) for v in self.given)
        if not hit or start < floor:
            return False
        del self.out[start:]
        self.inject(HAND_OFF, 'hand-off')
        self.events[-1].update(cut=line[:120])
        self.given = []   # once: a second restatement is the model's own, the loop guard's
        return True

    def custom_ops(self, text):
        """The operator symbols the question or the answer so far defines as an operation of its own (`a * b = a - b`); read once over the
        question and then only over what the answer added, so a long answer is not scanned again at every `=`."""
        from tools.igc.mathexpr import custom_operators
        if self._custom is None:
            self._custom = custom_operators(prompt_text(self.row) if self.row.get('question') else '')
        self._custom |= custom_operators(text[max(0, self._custom_at - 200):])
        self._custom_at = len(text)
        return self._custom

    def check_line(self):
        """The line that just ended, every relation on it checked (tools.igc.mathexpr.wrong_relations), and a correction after it for each
        wrong one. A correction the runner put in is not checked again."""
        from tools.igc.mathexpr import moduli_in, wrong_relations
        if self.moduli is None:   # the question's moduli first: `the remainder when N is divided by 1000`
            self.moduli = moduli_in(prompt_text(self.row) if self.row.get('question') else '')
        line = self.text().rstrip('\n').rsplit('\n', 1)[-1]
        if line.startswith('Correction'):
            return
        self.moduli |= moduli_in(line)   # `12+3=15=2` is right in an answer working mod 13
        for expr, wrote, right in wrong_relations(line, self.moduli, self.custom_ops(self.text())):
            self.inject(CORRECTION.format(expr=expr, right=right, wrote=wrote), 'hand check')
            self.events[-1].update(expr=expr[:200], value=right, wrote=wrote)
            # No falsification here: a wrong value of one step says nothing of the final answer, and marking it falsified for the whole
            # answer kept an answer that happened to equal it from ever closing (#303)

    def check_candidate_line(self):
        """--candidate-close: records explicit final-answer conclusions (`\\boxed{v}`, `the final answer is v`) and checks whether the
        3-tier CandidateAnswerTracker (`CROSS_METHOD_CONFIRMED`, never `SAME_ASSUMPTION_REPEAT` or `FALSIFIED_BY_SEARCH`) closes the
        thinking when a reflection starter (`Wait`, `Hmm`, `Let me double-check`, `Let me verify`) begins a redundant re-check."""
        if self.tracker is None or self.phase != 'think':
            return False
        from tools.igc.unified_detect import detect_candidate_line
        text = self.text()
        line = text.rstrip('\n').rsplit('\n', 1)[-1].strip()
        dec = detect_candidate_line(self.tracker, line, text, at_token=self.model_tokens())
        if dec is not None and dec.should_close and dec.value is not None:
            # the developer's ruling of 2026-11-26: a close of the thinking is an act, so --candidate-close passes the trust gate's
            # `close` on this question and value; refused (an untrusted form, or the value not the answer), nothing closes and the
            # refusal is an event `trust gate refused` by `candidate close` (Rollout.gate), so its count is visible
            if not self.gate('close', 'candidate close', spelled(dec.value)):
                return False
            self.inject(LOOP_CLOSE, 'candidate close')
            self.events[-1].update(value=spelled(dec.value), status=dec.status, methods=list(dec.methods_seen), signatures=dec.unique_signatures)
            self.phase = 'answer'
            return True
        return False

    def hint_due(self):
        """At an `=` that ends tedious arithmetic, spaced HINT_GAP apart: the line goes back and a hinted program opens. True when it opened."""
        if self.runs >= MAX_RUNS or self.thought - self.last_hint < HINT_GAP:
            return False
        text = self.text()
        before = text[:text.rstrip().rfind('=')]
        found = inline_found(before)
        if found is None:
            return False
        expr, value = found
        if not tedious(expr, value):
            return False
        floor = self.spans[-1][1] if self.spans else 0   # never take back text the runner put in
        cut = len(self.out)
        while cut > floor and self.out[cut - 1] not in self.ids.lines:
            cut -= 1
        taken = len(self.out) - cut
        del self.out[cut:]
        self.last_hint = self.thought
        self.inject(HINT_OPEN, 'hint open')
        self.events[-1].update(expr=expr[:200], value=value, cut_tokens=taken)
        self.enter('hint')
        return True

    def enter(self, by):
        self.code_at, self.by, self.block, self.phase = len(self.text()), by, 0, 'block'

    def tool_livelock(self, got):
        """TL-gap (2026-12-03): the call that just closed, with the reply `got` the dispatcher gives it, ends a tool livelock
        (call_cycle over the answer's calls): the call is cut before it is answered, and the livelock is ended. Its own handling (each loop
        kind its own, docs/antiloop.md): with --answer-close the answer cue (close_answer: `The final answer is $\\boxed`, the model writes
        one value and the answer ends), after a plain `</think>` when the call stood in the thinking; with no --answer-close the answer
        ends `stuck`, as the bench's guard ends any loop nothing handles. Not the thinking close (`--loop-close`): the next tool reply
        opens a new thinking, so it never ended a livelock (TL3, results/tools-b1/tl-livelock-loop-replay.json); not the rewind
        (`--answer-rewind`): it resamples the answer since the last `</think>`, which holds one call of the cycle, not the cycle. True
        when it acted."""
        if self.livelock is not None or self.answer_closed_at is not None:
            return False
        self.count('call cycle', 'read')
        hit = call_cycle(self.call_keys + [call_key(got)], self.call_ats + [len(self.out)], self.call_puts + [self.round_put()])
        if hit is None:
            return False
        self.count('call cycle', 'held')
        period, rounds = hit
        open_id = self.tool_open_id
        start = next((k for k in range(len(self.out) - 1, -1, -1) if self.out[k] == open_id), None) if open_id is not None else None
        if start is None:   # the opening mark is more than one token: cut at the text's open mark
            text = self.text()
            at = text.rfind(self.tools.g.open_mark)
            start = len(self.tok.encode(text[:at], add_special_tokens=False)) if at >= 0 else len(self.out)
            start = min(start, len(self.out))
        cut = len(self.out) - start
        del self.out[start:]
        self.spans = [[s, min(e, start), k] for s, e, k in self.spans if s < start]
        self.livelock = dict(call=len(self.tool_log), period=period, rounds=rounds, tool=got['tool'], at=len(self.out),
                             act='answer close' if self.arm.answer_close else 'stuck')
        self.events.append(dict(kind='tool livelock', at=len(self.out), model_tokens=self.model_tokens(), call=len(self.tool_log),
                                period=period, rounds=rounds, tool=got['tool'], cut_tokens=cut))
        self.count('loop handling', 'held')
        self.count('loop handling', 'tool livelock')
        if not self.arm.answer_close:
            self.done('stuck')
            return True
        if self.phase != 'answer':
            self.inject(LOOP_CLOSE, 'livelock close')
            self.phase = 'answer'
        self.close_answer()
        return True

    def round_put(self):
        """L10: True when software put text other than the tool's reply since the last call's close (the round that ends at the
        call closing now): that round's length is not the model's alone, so call_cycle does not read it as a long round. A span
        with no tokens (a `logit value` plan the model's own token won at once) put nothing."""
        lo = self.call_ats[-1] if self.call_ats else 0
        return any(k != 'tool response' and e > s and e > lo for s, e, k in self.spans)

    def dispatch_call(self, call, got=None):
        """TL1: one call to a row's tool answered by the dispatcher, the reply in the template's shape (tool_reply), counted by tool and
        by place; a call that does not parse or breaks the schema is F3 (`malformed`), answered with its plain reason."""
        got = self.tools.answer(call) if got is None else got
        self.call_keys.append(call_key(got))
        self.call_puts.append(self.round_put())
        self.call_ats.append(len(self.out))
        place = 'reply' if self.phase == 'answer' else 'think'
        self.by = 'tool' if place == 'reply' else 'tool in thinking'
        self.dispatched += 1
        self.events.append(dict(kind='tool call', by=self.by, at=len(self.out), model_tokens=self.model_tokens(), tool=got['tool']))
        self.tool_reply(got['reply'])
        entry = dict(tool=got['tool'], place=place, kind=got['kind'], arguments=got['arguments'])
        entry['result' if got['kind'] == 'ok' else 'error'] = got['reply']
        if self.repeat_ban is not None:
            # 'rest': opened although banned (a server that ignores logit_bias); 'step': a call after the first arming, allowed
            self.repeat_ban['calls_after'] += 1
        mode = getattr(self.arm, 'tool_repeat_ban', None)
        ban = False
        if got['tool'] is not None and any(_same_call(e, entry) for e in self.tool_log):
            entry['repeat'] = True   # the same tool with the same arguments again (F2's shape); still answered, its kind kept
            ban = (mode in ('step', 'rest') and self.tool_open_id is not None and _exact_repeat(self.tool_log, entry)
                   and (mode == 'step' or self.repeat_ban is None))
        if getattr(self.arm, 'call_skeleton', False):   # TL6: the call's tokens software forced and the tokens the model decoded
            entry['skeleton'] = self.call_tokens()
        self.tool_log.append(entry)
        # the reply's value under `result`, not `value`: answer_class reads it from the record's tool_calls.log (sub-label `tool`)
        self.events[-1].update(tool=got['tool'], place=place, call_kind=got['kind'], result=got['reply'][:400])
        if got.get('source'):   # a `search` reply's atom (SE3 arm (b)): its provenance in the record, never in the text
            self.events[-1]['source'] = got['source']
            entry['source'] = got['source']
        if ban:
            n = len(self.tool_log) - 1   # the arming call's index in the answer's log (0 the first call)
            if self.repeat_ban is None:
                self.repeat_ban = dict(mode=mode, at=len(self.out), call=n, tool=got['tool'], calls_after=0)
            if mode == 'rest':   # from the reply on, the call's opening token is banned for the rest of the answer
                self.events.append(dict(kind='tool repeat ban', mode='rest', at=len(self.out), model_tokens=self.model_tokens(),
                                        tool=got['tool'], call=n, token=self.tool_open_id))
            else:   # 'step': armed; the next opening token is handed back and its step banned (repeat_ban_step), once
                rb = self.repeat_ban
                rb.update(arms=rb.get('arms', 0) + 1, bans=rb.get('bans', 0), armed=True, armed_call=n, armed_tool=got['tool'])
                self.events.append(dict(kind='tool repeat armed', at=len(self.out), model_tokens=self.model_tokens(),
                                        tool=got['tool'], call=n))

    def call_tokens(self):
        """TL6, for the call that just closed: its tokens (from the open mark's token to the close), those software forced (the steps
        of the `call skeleton` plans placed inside it), and the rest, the model's."""
        open_id = getattr(self.ids, 'tool_open', None)
        start = next((k for k in range(len(self.out) - 1, -1, -1) if self.out[k] == open_id), None)
        if start is None:
            return dict(tokens=None, forced=None, model=None)
        evs = [e for e in self.events if e.get('kind') == 'steered value' and e.get('what') == 'call skeleton'
               and start <= (e.get('at') or 0) < len(self.out)]
        forced = sum(e.get('steps', 0) for e in evs)
        n = len(self.out) - start
        return dict(tokens=n, forced=forced, model=n - forced, plans=len(evs))

    def tool_calls_record(self):
        """TL1's record of an answer with a row's tools: calls, by tool, by place (think / reply), malformed (F3; `unparsed` among
        them), tool errors, opens never closed, repeats (the same tool with the same arguments as an earlier call: F2's shape), and
        each call's arguments with its result or error."""
        from tools.igc.tool_steer import restatements   # F2 read in any arm: a returned quantity restated, its number the result or not
        by_tool = {}
        for e in self.tool_log:
            if e['tool'] is not None:
                by_tool[e['tool']] = by_tool.get(e['tool'], 0) + 1
        text, g = self.text(), self.tools.g
        return dict(calls=len(self.tool_log), by_tool=by_tool,
                    by_place={p: sum(e['place'] == p for e in self.tool_log) for p in ('think', 'reply')},
                    malformed=sum(e['kind'] == 'malformed' for e in self.tool_log),
                    unparsed=sum(e['kind'] == 'malformed' and e['tool'] is None for e in self.tool_log),
                    tool_errors=sum(e['kind'] == 'tool error' for e in self.tool_log),
                    unclosed=max(0, text.count(g.open_mark) - text.count(g.close_mark)), repeat=_repeats(self.tool_log), log=self.tool_log,
                    restated=restatements(text, self.tools, (self.row or {}).get('question'), self.tool_log),
                    **({'livelock': dict(self.livelock)} if self.livelock else {}),
                    **({'repeat_ban': dict(self.repeat_ban) if self.repeat_ban else None} if getattr(self.arm, 'tool_repeat_ban', False) else {}))

    def tool_reply(self, body):
        """The tool's answer in the template's own shape: a user turn of <tool_response>, then a new thinking; or, for a call the model wrote
        inside its thinking (not the template's place), the response inline where it stands."""
        if self.by == 'tool':
            self.inject(TOOL_TURN.format(body), 'tool response')
        else:
            self.inject(f'\n<tool_response>\n{body}\n</tool_response>\n', 'tool response')
        self.phase = 'think'

    def execute(self, code, kernel_factory):
        """(finished, printed, seconds) of one run in this answer's kernel, which keeps its state across runs. The name of a function the run
        called for the model (with_call) is left in self.auto_call."""
        began = time.monotonic()
        self.auto_call = None
        if self.runs >= MAX_RUNS:
            ok, shown = None, SPENT
        else:
            if self.kernel and not self.kernel.alive():
                self.kernel.close()
                self.kernel = None
            self.kernel = self.kernel or kernel_factory()
            ran, self.auto_call = (code, None) if self.arm.sandbox_available else with_call(code)
            ok, shown = self.kernel.run(ran)
        self.runs += 1
        return ok, shown, round(time.monotonic() - began, 3)

    def run_tool(self, code, kernel_factory):
        ok, shown, took = self.execute(code, kernel_factory)
        at = len(self.out)
        self.tool_reply(shown_text(ok, shown))
        self.events[-1].update(kind='output', by=self.by, code=code[:20000], code_chars=len(code), shown=(shown or '')[:4096],
                               shown_chars=len(shown or ''), ok=ok, seconds=took, fits=bool(ok) and bool((shown or '').strip()), run_at=at, auto_call=self.auto_call)

    def run_pending(self, kernel_factory):
        """Runs the block the model closed, then puts its output and, after a fitting result, the close into the thinking."""
        code, self.pending = self.pending, None
        if self.by in ('tool', 'tool in thinking'):
            self.run_tool(code, kernel_factory)
            return
        # The repeat close is for a model that reruns its own program; a hinted block that repeats one was asked for by the runner (gen-mt5:
        # a second hint at the same sum gave the same program and closed most answers)
        if self.arm.close_repeat and self.by in ('model', 'forced') and self.seen.get(code, 0) + 1 >= self.arm.close_repeat:
            self.inject(LOOP_CLOSE, 'repeated program close')
            self.phase = 'answer'
            return
        self.seen[code] = self.seen.get(code, 0) + 1
        ok, shown, took = self.execute(code, kernel_factory)
        fits = bool(ok) and bool((shown or '').strip())   # printed(): it finished and said something
        at = len(self.out)
        if self.arm.sandbox_open and self.arm.channel and self.phase == 'block':
            # --sandbox-open (A, G7): the run's output comes back through the channel, steered as the next text of the thinking at
            # the next request's first sample (as a queued line), not inserted; its `output` event is the run's record (answer_class).
            # Note: --first-person-python (PY6b) uses the plain TOOL-turn inject below so `stops |= ids.fence` never truncates
            # `output_block`'s opening backticks and drops the run's printed output (discovered live on py2gen-322#0, 2026-12-07).
            text = output_block(shown_text(ok, shown))
            self.queue_steer((text, 'block output', code[:200], (shown or '').strip()[:400]))
            self.events.append(dict(kind='output', via='channel', at=at, model_tokens=self.model_tokens()))
        else:
            self.inject(output_block(shown_text(ok, shown)), 'output')
        self.events[-1].update(kind='output', by=self.by, code=code[:20000], code_chars=len(code), shown=(shown or '')[:4096],
                               shown_chars=len(shown or ''), ok=ok, seconds=took, fits=fits, run_at=at, auto_call=self.auto_call)
        if fits and self.tracker is not None:
            # A program's last printed value confirms a final answer the model already wrote, and only that: any printed line went in
            # before, so a helper that printed an intermediate number became a "search" that falsified every other answer (#303)
            from tools.igc.unified_detect import METHOD_EXHAUSTIVE_SEARCH
            last_ln = (shown or '').strip().splitlines()[-1].strip()
            value = self.tracker.normalize_candidate(last_ln)
            if value is not None and any(o.value == value for o in self.tracker.observations):
                self.tracker.record_candidate(last_ln, code, method=METHOD_EXHAUSTIVE_SEARCH, at_token=self.model_tokens())
        if self.by == 'hint' and fits and self.arm.trust != 'none':
            self.inject(TRUST_LINES[self.arm.trust], 'trust hint')
        if self.arm.close_fit and fits:
            self.inject(CLOSE, 'close after a fitting result')
            self.phase = 'answer'
        else:
            self.phase = 'think'

    def record(self, right):
        from tools.igc.answer_class import classify_answer
        text = self.text()
        runs = [e for e in self.events if e['kind'] == 'output']
        rec = dict(id=self.row['id'], suite=self.row['suite'], answer=self.row['answer'], sample=self.sample, seed=self.seed, text=text,
                   right=right(self.row, text if self.thinking else CLOSE + text), finish=self.finish, tokens=self.model_tokens(),
                   injected=len(self.out) - self.model_tokens(), prompt_tokens=len(self.prompt), thinking_tokens=self.thought,
                   seconds=self.seconds, events=self.events,
                   runs=len(runs), runs_by_model=sum(e['by'] == 'model' for e in runs), runs_forced=sum(e['by'] == 'forced' for e in runs),
                   runs_by_tool=sum(e['by'] in ('tool', 'tool in thinking') for e in runs),
                   inline_values=sum(e['kind'] == 'inline value' for e in self.events), loop_nudges=self.loop_nudges, echo_skips=self.echo_skips,
                   joins_held=self.joins_held, early_cycles=self.early_cycles, shape_loops=self.shape_loops, cover_loops=self.cover_loops,
                   detect=self.dcount, first_run_at=runs[0]['model_tokens'] if runs else None, tool_seconds=round(sum(e['seconds'] for e in runs), 3))
        mark_applied(self.events)
        if self.tools is not None:   # before the class: an answer whose value a dispatched tool returned is guided (sub-label `tool`)
            rec['tool_calls'] = self.tool_calls_record()
        rec['answer_class'] = classify_answer(rec, (self.row or {}).get('question'))
        from tools.igc.answer_class import guided_sub
        sub = guided_sub(rec, (self.row or {}).get('question')) if rec['answer_class'] == 'guided_by_software' else None
        if sub is not None:
            rec['answer_sub'] = sub   # 'tool': a dispatched tool's result; 'retrieved': --search-steer's steered atom
        from tools.igc.suite_score import diagnostics   # code_output's strict-type field; {} for every other suite, mathematics included
        rec.update(diagnostics(self.row, text if self.thinking else CLOSE + text))
        if self.tools is not None:
            if self.arm.tool_open:
                rec['tool_open'] = self.tool_open_record()
            if self.arm.tool_trust:
                rec['tool_trust'] = self.tool_trust_record(right=rec['right'])
        if getattr(self.arm, 'call_skeleton', False):   # TL6: the planner's counts (plans, off-template, unspellable)
            rec['call_skeleton'] = dict(self.skeleton_counts)
        if getattr(self.arm, 'syntax_count', False):   # SY4 v0: every block of the answer, its first token out of its language
            from tools.igc.syntax_guard import answer_record
            rec['syntax'] = answer_record(self.tok, list(self.out), self.ids.think_close, (self.row or {}).get('tools'))
        if getattr(self.arm, 'syntax_soft', False):   # SY5: every banned step, its candidates and the independent re-check
            rec['syntax_soft'] = dict(counts=dict(self.syntax_soft_counts), log=list(self.syntax_soft_log))
        return rec

    def tool_open_record(self):
        """--tool-open (TL4): every offer (an event `tool open`), applied (mark_applied), the opening taken (the token at the cut is the
        opening), the call that followed it (ok, malformed, tool error, or none), and F5: an opened call on a row whose `needs_tool` is
        false (None when the row does not say). The label is read here only, never by the detector."""
        from collections import Counter
        acts = [(k, e) for k, e in enumerate(self.events) if e.get('kind') == 'tool open']
        need = self.row.get('needs_tool')
        out = dict(mode=self.arm.tool_open, offered=len(acts), applied=0, taken=0, calls=Counter(), f5=None if need is None else 0,
                   needs_tool=need)
        for k, e in acts:
            taken = self.tool_open_id is not None and e['at'] < len(self.out) and self.out[e['at']] == self.tool_open_id
            e['taken'] = taken
            out['applied'] += e.get('applied') is True
            if not taken:
                continue
            out['taken'] += 1
            call = next((x for x in self.events[k + 1:] if 'call_kind' in x), None)   # dispatch_call's (on the reply's event)
            e['call'] = call.get('call_kind') if call is not None else 'none'
            out['calls'][e['call']] += 1
            if need is False:
                out['f5'] += 1
        out['calls'] = dict(out['calls'])
        return out

    def tool_trust_record(self, right=None):
        """--tool-trust (TL5): every value steered at a restated quantity, its first step raised or inserted and forced (the shim's
        `did`), and each value checked again from the call's logged arguments (tool_steer.recheck), with the answer's end (right or
        wrong) beside it. A wrong value is the finding that stops the mechanism."""
        from collections import Counter
        from tools.igc.tool_steer import RESULT_KIND, recheck
        c = Counter()
        values = []
        for e in self.events:
            if e.get('kind') != 'steered value' or e.get('what') != RESULT_KIND:
                continue
            c['planned'] += 1
            state = ('done' if e.get('done') else 'declined: a word at the soft plan' if e.get('declined') else
                     'dropped' if e.get('dropped') else 'refused' if e.get('refused') else 'withheld' if e.get('withheld') else 'not finished')
            c[state] += 1
            kinds = e.get('kinds') or []
            if e.get('done') and kinds:
                c['raised' if kinds[0] == 'raise' else 'inserted and forced' if kinds[0] == 'force' else 'first step ' + str(kinds[0])] += 1
            again = recheck(e.get('expr') or '', self.tool_log, self.row.get('register'))
            e['recheck'] = 'right' if again is not None and again == e.get('value') else 'wrong' if again is not None else 'not read again'
            if e.get('done'):
                c[f"values {e['recheck']} (answer {'right' if right else 'wrong'})"] += 1
            values.append(dict(quantity=e.get('expr'), value=e.get('value'), state=state, recheck=e['recheck']))
        return dict(counts=dict(c), values=values)


def _call_key(e):
    """A call's identity: its tool and its arguments (keys in order), or None for a call that named no tool."""
    if e.get('tool') is None:
        return None
    return e['tool'], json.dumps(e.get('arguments'), sort_keys=True, default=str)


def _same_call(a, b):
    k = _call_key(a)
    return k is not None and k == _call_key(b)


def call_key(got):
    """A call's key in a tool livelock's cycle: its tool, arguments, kind and reply (the dispatcher's answer to it)."""
    return (got.get('tool'), json.dumps(got.get('arguments'), sort_keys=True, default=str), got.get('kind'), got.get('reply'))


def call_cycle(keys, ats, puts=None):
    """TL-gap: (period, rounds) when the calls `keys` (in order, each with `ats`, len(out) at its close) end in one exact cycle of
    calls repeated the rounds LIVELOCK_ROUNDS asks for (LIVELOCK_ROUNDS_LONG when a round spans more than LIVELOCK_SPAN tokens and no
    round it counts holds a put of software's: `puts[k]` True when software put text other than the tool's reply between call k - 1's
    close and call k's, L10); else None. The shortest period that holds."""
    n = len(keys)
    for p in range(1, n):
        if keys[-1] != keys[-1 - p]:
            continue
        own = not (puts and any(puts[max(1, n - p * LIVELOCK_ROUNDS_LONG + 1):]))   # the counted rounds: the model's alone
        need = LIVELOCK_ROUNDS if ats[-1] - ats[-1 - p] <= LIVELOCK_SPAN or not own else LIVELOCK_ROUNDS_LONG
        if n < p * need:
            continue
        j = n - 1
        while j - p >= 0 and keys[j] == keys[j - p]:
            j -= 1
        rounds = (n - 1 - j) // p + 1
        if rounds >= need:
            return p, rounds
    return None


def _same_reply(a, b):
    """The same reply (result or error) to two calls: --tool-repeat-ban acts only when the repeat brought nothing new."""
    return (a.get('kind'), a.get('result'), a.get('error')) == (b.get('kind'), b.get('result'), b.get('error'))


def _exact_repeat(earlier, e):
    """The call `e` repeats one of the `earlier` calls exactly (tool and arguments) and got the same reply: --tool-repeat-ban's
    trigger, shared by Rollout.dispatch_call and the replay (repeat_arm_indices)."""
    return _call_key(e) is not None and any(_same_call(p, e) and _same_reply(p, e) for p in earlier)


def repeat_arm_indices(log):
    """The indices of the calls of a whole call log that arm --tool-repeat-ban 'step' (each exact repeat with the same reply)."""
    log = list(log or ())
    return [i for i, e in enumerate(log) if _exact_repeat(log[:i], e)]


def repeat_ban_index(log):
    """--tool-repeat-ban's first trigger over a whole call log (the replay's reading of Rollout.dispatch_call): the index of the first
    call that repeats an earlier call exactly with the same reply, or None ('rest': the ban holds from that call's reply on)."""
    arms = repeat_arm_indices(log)
    return arms[0] if arms else None


def _repeats(log):
    """How many calls repeat an earlier one of the same answer exactly (tool and arguments); each such entry is marked `repeat`."""
    seen, n = set(), 0
    for e in log or ():
        k = _call_key(e)
        if k is None:
            continue
        if k in seen:
            n += 1
            e['repeat'] = True
        seen.add(k)
    return n


def kv_tokens(llm):
    """The tokens vLLM's KV cache holds, or None when this vLLM does not say."""
    try:
        c = llm.llm_engine.vllm_config.cache_config
        return int(c.num_gpu_blocks) * int(c.block_size)
    except Exception:  # noqa: BLE001 - an older or newer engine object: the caller keeps the --live it was given
        return None


def add_exact(records, thinking=True):
    """--exact-score (T14): each record of a boxed-answer suite gains `exact`, the exact scorer's verdict and sub-verdict, beside the
    rule's `right`, which it never changes. A record that already holds one (kept by --resume) keeps it."""
    from tools.igc import exact_score
    for r in records:
        if 'exact' not in r and r.get('suite') in ('stdmath', 'arith', 'contest'):
            res = exact_score.score(r['text'], r['answer'], thinking=thinking, finish=r.get('finish'))
            r['exact'] = dict(res, scores=exact_score.scores(res))
    return records


LINE_BACK_EVERY = 4096   # external_score.repeating's cadence for line_back off a line end (docs/antiloop.md "Line-back check")


def looping(tokens, progress=False):
    from tools.igc.external_score import repeating
    return repeating(tokens, progress=progress)


SHAPE_PERIOD, SHAPE_LOOK = 128, 128 * 600   # --shape-cap: the longest round, and how far back a run is read (collapsed tokens)


def shape_rounds(tokens, digits=frozenset(range(15, 25))):
    """The rounds of the longest exact cycle (period <= SHAPE_PERIOD) ending at the tail, with each run of digit tokens read as one token:
    `$31090 / 10943 = 2.8410...$ (Digit 5244: 2)` and `$4496 / 10943 ...$ (Digit 5245: 4)` are one round. #307 round 7: that division ran
    210k tokens and `check ... base 5815. No.` 262k, neither seen by the counting check (the numbers change length, or each round is new
    so --guard-progress let it go). Stored traces of 15 A100 arms: the longest such run in an answer that finished right is 805 rounds
    (trial division by one prime after another), the four that ran to the context end reached 1,874-4,267."""
    c = []
    prev = False
    for t in tokens[-SHAPE_LOOK * 4:]:
        d = t in digits
        if not (d and prev):
            c.append(-1 if d else t)
        prev = d
    n, best = len(c), 0
    for p in range(1, min(SHAPE_PERIOD, n - 1) + 1):
        if c[-1] != c[-1 - p]:
            continue
        j = n - 1
        stop = max(p, n - SHAPE_LOOK)
        while j >= stop and c[j] == c[j - p]:
            j -= 1
        best = max(best, (n - 1 - j) // p + 1)
    return best


COVER_GRAM, COVER_BACK, COVER_SHARE = 12, 2048, 0.97


class ReplyText:
    """tok.decode of a list of ids that mostly grows by a few ids a call (one answer's reply, asked at every token), the text of the last
    call reused. Exact under two conditions, else the whole list is decoded as before:
      - the tokenizer's decoder is ByteLevel with no clean-up of spaces (the 4B's: read from the tokenizer, never from a model name):
        its decode maps each token to bytes, joins them and reads the bytes as UTF-8, so decode(a + b) == decode(a) + decode(b)
        whenever a's bytes end at a character boundary;
      - the reused text does not end in U+FFFD, the mark an incomplete UTF-8 sequence at the end of a's bytes leaves (a text that does
        is not kept; the next call decodes from the last text that ended clean).
    Checked against tok.decode of the whole list on split multi-byte characters, byte tokens, special tokens, cuts and rewrites
    (tools/test_reply_text_cache.py) and on every step of the stored LANTA ban-arm replies (scripts/pc/ban_text_gate.py)."""

    def __init__(self, tok):
        self.tok, self.ids, self.text = tok, None, ''
        self.on = byte_level_plain(tok)

    def decode(self, ids):
        tok = self.tok
        if not self.on:
            return tok.decode(ids)
        head = self.ids
        n = len(head) if head is not None else -1
        if head is not None and len(ids) >= n and ids[:n] == head:
            text = self.text + tok.decode(ids[n:]) if len(ids) > n else self.text
        else:
            text = tok.decode(ids)
        if not text.endswith('\ufffd'):
            self.ids, self.text = list(ids), text
        return text


def byte_level_plain(tok):
    """True when tok's decode is a ByteLevel decoder alone and no clean-up of spaces follows it (ReplyText's condition)."""
    if getattr(tok, 'clean_up_tokenization_spaces', True):
        return False
    backend = getattr(tok, 'backend_tokenizer', None)
    dec = getattr(backend, 'decoder', None)
    return dec is not None and type(dec).__name__ == 'ByteLevel'


class Cover:
    """--cover-cap W: of the last W tokens (each digit run read as one token), the share whose COVER_GRAM-gram was already seen in the last
    COVER_BACK of them; COVER_SHARE or more over a full window is a loop. shape_rounds wants an exact cycle and one odd round breaks it:
    #307 round 8, a long division where every quotient digit 0 made a shorter round (`$320 / 10943 = 0.0292...$`, `$0$.`) ran 196k tokens
    to the context end with shape rounds never past 46. A run of seen grams broke there too, every ~20k tokens on a rarer round; a share
    moves 1/W for one new gram. Stored traces of 16 A100 arms (share_sim.py 12 2048 32768): the highest share in an answer that finished
    right is 0.92 (two answers that looped long and then came right), the next 0.35; all 10 answers that ran past 150k tokens in a loop
    reach 0.999-1.0. Fed as the text grows; a window that does not extend the one fed so far (a nudge, the answer's start, a dropped tail)
    starts afresh."""

    def __init__(self, digits, width=32768):
        self.digits, self.width, self.base, self.fed = digits, width, None, 0
        self.c, self.prev, self.seen, self.hits, self.share = [], False, {}, [], 0.0
        self.count = 0

    def feed(self, out, start, epoch=0):
        """Feeds out[start:] past what was fed; the share of the last full window, 0 until the window is full."""
        if (start, epoch) != self.base or len(out) < self.fed:
            self.__init__(self.digits, self.width)
            self.base, self.fed = (start, epoch), start
        for t in out[self.fed:]:
            d = t in self.digits
            if not (d and self.prev):
                self.c.append(-1 if d else t)
                i = len(self.c) - 1
                if i >= COVER_GRAM - 1:
                    g = tuple(self.c[i - COVER_GRAM + 1:])
                    j = self.seen.get(g)
                    h = 1 if j is not None and j >= i - COVER_BACK else 0
                    self.seen[g] = i
                    self.hits.append(h)
                    self.count += h
                    if len(self.hits) > self.width:
                        self.count -= self.hits[-self.width - 1]
            self.prev = d
        self.fed = len(out)
        return self.count / self.width if len(self.hits) >= self.width else 0.0


EARLY_ROUNDS, EARLY_ROUNDS_LONG, EARLY_SPAN = 6, 3, 500


def early_cycle(tokens, longest=4096):
    """--early-cycle: the tail is one exact cycle of EARLY_ROUNDS rounds (EARLY_ROUNDS_LONG past 512 tokens) that spans EARLY_SPAN tokens or
    more. The bench's check wants 20 rounds (8 past 512). #307 detector replay over every stored A100 arm with no closer (detect_sim V7):
    no fire on 915 answers that finished right nor on any that finished wrong, 212 of 243 loops caught sooner, 624k tokens sooner in all.
    The span keeps a short echo (`= 15/13 = 15/13`, a column of digits) out: those are for the bench's own rounds."""
    n = len(tokens)
    for period in range(1, min(longest, n // EARLY_ROUNDS_LONG) + 1):
        if tokens[-1] != tokens[-1 - period]:
            continue
        rounds = max(EARLY_ROUNDS if period <= 512 else EARLY_ROUNDS_LONG, -(-EARLY_SPAN // period))
        if period * rounds > n:
            continue
        tail = tokens[-period * rounds:]
        if tail[period:] == tail[:-period]:
            return True
    return False


def eos_ids(model, tok, generation_config):
    """The end tokens wherever the checkpoint states them: Qwen3.5-4B ships no generation_config.json, and its config keeps the id under text_config."""
    ids = {tok.eos_token_id} - {None}
    try:
        e = generation_config.from_pretrained(model).eos_token_id
        ids |= set(e if isinstance(e, list) else [e]) - {None}
    except OSError:
        pass
    config = json.loads((Path(model) / 'config.json').read_text(encoding='utf-8'))
    for c in (config, config.get('text_config', {})):
        e = c.get('eos_token_id')
        ids |= set(e if isinstance(e, list) else [e]) - {None}
    return sorted(ids)


def prompt_text(row):
    from tools.igc.standard_rows import plain_prompt
    text = row.get('question') or plain_prompt(row)
    return text + MATH_TAIL if row['suite'] == 'stdmath' else text


def mark_applied(events):
    """Each act that handed the channel a line to steer at the next request (a closing line, a tracker's fact) says whether the line
    was applied: the first `steered value` event of its kind after it, finished (`done`), is applied; otherwise not, with the
    reason. An act the driver already marked (queued_line_written / queued_line_lost) is kept as it is."""
    for i, e in enumerate(events):
        if 'applied' in e:
            continue
        if e.get('kind') == 'closing line':
            what, expr = 'closing line', None
        elif e.get('kind') == 'stream action' and (e.get('info') or {}).get('wrong_path') in ('check', 'fact', 'sentence'):
            what, expr = f"wrong path ({e['info']['wrong_path']})", None   # C's fact line (the developer, 2026-11-26)
        elif e.get('kind') == 'stream action' and (e.get('info') or {}).get('mode') == 'force':
            what, expr = 'fence open', None   # A's forced fence
        elif e.get('kind') == 'stream action' and (e.get('info') or {}).get('fact'):
            what, expr = 'tracker fact', str(e['info'].get('n'))
        elif e.get('kind') == 'retrieved':
            what, expr = 'retrieved', None   # --search-steer's fact line (ruling 12)
        elif e.get('kind') == 'tool open':   # --tool-open (TL4): the opening forced, or a bias alone (no DAG: never `done`)
            what, expr = ('tool bias' if e.get('tool_open') == 'bias' else 'tool open'), e.get('quantity')
            if what == 'tool bias':
                steer = next((x for x in events[i + 1:] if x.get('kind') == 'steered value' and x.get('what') == what
                              and x.get('expr') == expr), None)
                ok = steer is not None and not (steer.get('refused') or steer.get('withheld') or steer.get('dropped'))
                e['applied'] = ok
                if not ok:
                    e['not_applied'] = ('no plan: the service made none' if steer is None else
                                        'refused' if steer.get('refused') else 'withheld' if steer.get('withheld') else 'dropped')
                continue
        elif e.get('kind') == CODE_KIND:
            what, expr = CODE_KIND, None   # PY4: the box value steered (--code-check unequal, --code-steer)
        elif e.get('kind') == 'call open':
            what, expr = 'call open', None   # SE3's arm (b): the call's opening token, raised or forced (fork_probe, kind search)
        else:
            continue
        steer = next((x for x in events[i + 1:] if x.get('kind') == 'steered value' and x.get('what') == what
                      and (expr is None or x.get('expr') == expr)), None)
        if steer is not None and steer.get('done') and steer.get('applied') is not False:
            e['applied'] = True
            if e.get('kind') in ('retrieved', CODE_KIND, 'call open', 'tool open'):   # the shim's `did` of the first step: raised (a candidate) or forced
                kinds = steer.get('kinds') or []
                e['kinds'] = kinds
                e['steer'] = {'raise': 'raised', 'force': 'inserted and forced'}.get(kinds[0]) if kinds else None
            continue
        e['applied'] = False
        e['not_applied'] = ('no plan: the service made none' if steer is None else
                            'no plan in time' if steer.get('dropped') and steer.get('dropped_node', 0) == 0 and not steer.get('soft') else
                            'dropped' if steer.get('dropped') else 'refused' if steer.get('refused') else
                            'withheld' if steer.get('withheld') else 'declined' if steer.get('declined') else 'not finished')
        if steer is not None:
            steer['applied'] = False


def seed_of(seed, row_id, sample):
    return int.from_bytes(hashlib.sha256(f'{seed}:{row_id}:{sample}'.encode()).digest()[:4], 'little')


def drive(llm, rollouts, kernel_factory, live_most=256, workers=32, on_round=None):
    """Continuous: an answer's next request goes into the engine the moment its last one returns, and a block it closed runs on a worker
    meanwhile. Lock-step rounds (one generate() for every live answer, then the next) held each answer to the longest request of its round:
    the inline arm stops at every `=` and ran 5x slower than its control (r1 on the A100, 2 rows to 11 in 20 minutes). At most `live_most`
    answers are live at once, each holding its kernel until it ends, so a few thousand answers do not hold a few thousand kernels."""
    from concurrent.futures import FIRST_COMPLETED, wait
    from vllm import SamplingParams, TokensPrompt
    engine = llm.llm_engine
    pool = ThreadPoolExecutor(workers)
    waiting_rows = list(rollouts)
    flying, running = {}, {}   # request id -> answer; a block's future -> answer
    serial = iter(range(1 << 62))

    def ask(r):
        """Sends r's next request; False once r has ended."""
        q = r.request()
        if not q:
            return False
        most, stops = q
        bias = r.bias()
        why = vllm_refusal(len(r.prompt) + len(r.out), most, bias)
        if why:
            raise RuntimeError(f'{r.row["id"]}#{r.sample}: {why}')
        params = SamplingParams(**SAMPLING, max_tokens=most, stop_token_ids=sorted(stops), seed=(r.seed + r.reseed + len(r.out)) % 2**31,
                                skip_special_tokens=False, detokenize=False,
                                **(dict(logit_bias=bias, **(dict(logprobs=20) if r.plan is not None else {})) if bias else {}))
        rid = str(next(serial))
        engine.add_request(rid, TokensPrompt(prompt_token_ids=r.prompt + r.out), params)
        flying[rid] = r
        return True

    while waiting_rows or flying or running:
        ended = False
        while waiting_rows and len(flying) + len(running) < live_most:
            r = waiting_rows.pop(0)
            r.started = time.monotonic()
            ended |= not ask(r)
        if flying:
            for o in engine.step():
                if not o.finished:
                    continue
                r = flying.pop(o.request_id)
                c = o.outputs[0]
                new = list(c.token_ids)
                if isinstance(c.stop_reason, int) and (not new or new[-1] != c.stop_reason):
                    new.append(c.stop_reason)
                lp = getattr(c, 'logprobs', None)
                r.last_lp = lp[0] if lp else None
                if r.take(new):
                    running[pool.submit(r.run_pending, kernel_factory)] = r
                else:
                    ended |= not ask(r)
        else:
            wait(list(running), return_when=FIRST_COMPLETED)
        for f in [f for f in running if f.done()]:
            r = running.pop(f)
            f.result()
            ended |= not ask(r)
        if ended and on_round:
            on_round()
    pool.shutdown()


def stream_flags(args):
    """The stream detectors' flags (token channel S2, D6): each needs the one before it."""
    if getattr(args, 'stream_detect', False) and not args.channel:
        raise SystemExit('--stream-detect reads the token stream in the MIP service: it needs --channel')
    if getattr(args, 'stream_act', False) and not getattr(args, 'stream_detect', False):
        raise SystemExit('--stream-act acts on the stream detectors\' findings: it needs --stream-detect')
    if getattr(args, 'unified_detect', False) and not getattr(args, 'stream_detect', False):
        raise SystemExit('--unified-detect is a stream detector: it needs --stream-detect')
    if getattr(args, 'glued_equals', False) and not (args.channel and args.inline_calc):
        raise SystemExit('--glued-equals adds triggers of the token channel\'s `=` reader: it needs --channel and --inline-calc')
    for flag in ('closed_equation', 'algorithm_track', 'sandbox_gate', 'loop_onset'):
        if getattr(args, flag, False) and not getattr(args, 'stream_detect', False):
            raise SystemExit(f'--{flag.replace("_", "-")} is a reader on the token stream: it needs --channel --stream-detect')
    if getattr(args, 'repetend', False) and not (args.channel and args.inline_calc):
        raise SystemExit('--repetend adds spellings to the `=` reader\'s channel plan: it needs --channel and --inline-calc')
    if getattr(args, 'steer_needed', False) and not args.channel:
        raise SystemExit('--steer-needed reads the distribution the shim sends with an ask: it needs --channel')
    if getattr(args, 'call_skeleton', False) and not args.channel:
        raise SystemExit('--call-skeleton forces a call\'s fixed parts through the token channel: it needs --channel')
    if getattr(args, 'call_skeleton', False) and getattr(args, 'no_think', False):
        raise SystemExit('--call-skeleton acts on a call in the thinking (ruling 4): not with --no-think')
    if getattr(args, 'syntax_soft', False) and not getattr(args, 'stream_detect', False):
        raise SystemExit('--syntax-soft reads every token of a block in the MIP service: it needs --channel --stream-detect')
    if getattr(args, 'syntax_soft', False) and getattr(args, 'no_think', False):
        raise SystemExit('--syntax-soft acts only inside the thinking: not with --no-think')
    if getattr(args, 'closing_line', False) and not (args.channel and args.loop_close):
        raise SystemExit('--closing-line steers a line before the loop close through the token channel: it needs --channel and --loop-close')
    for flag in ('verified_candidate_close', 'wrong_path', 'sandbox_open', 'system_route'):
        if getattr(args, flag, None) and not getattr(args, 'stream_detect', False):
            raise SystemExit(f'--{flag.replace("_", "-")} is a reader on the token stream: it needs --channel --stream-detect')
    if getattr(args, 'search_steer', None):
        if not getattr(args, 'stream_detect', False):
            raise SystemExit('--search-steer is a reader on the token stream: it needs --channel --stream-detect')
        if getattr(args, 'no_think', False):
            raise SystemExit('--search-steer steps back in the thinking: not with --no-think')
        if args.search_steer == 'oracle' and not getattr(args, 'search_oracle', None):
            raise SystemExit('--search-steer oracle reads its fact lines from --search-oracle FILE')
        if args.search_steer == 'dk1' and not getattr(args, 'search_store', None):
            raise SystemExit("--search-steer dk1 retrieves from DK1's store: it needs --search-store DIR")
        form = getattr(args, 'search_form', None) or 'fact_line'
        if args.search_steer != 'none':
            from tools.igc.search_steer import form_needs
            if 'dump' in form_needs(form) and not getattr(args, 'search_dump', None):
                raise SystemExit(f'--search-form {form} reads the article from the dump DK1 was built from: it needs --search-dump DIR')
            if 'store' in form_needs(form) and not getattr(args, 'search_store', None):
                raise SystemExit(f"--search-form {form} reads DK1's store: it needs --search-store DIR")
    for flag in ('code_steer_close', 'code_repeat'):   # PY4 (b)'s V1 and V3 change what (b) does: they need --code-steer
        if getattr(args, flag, False) and not getattr(args, 'code_steer', False):
            raise SystemExit(f'--{flag.replace("_", "-")} is a variant of --code-steer: it needs --code-steer')
    for flag in ('code_check', 'code_steer', 'block_parse', 'code_raise'):
        if getattr(args, flag, False) and not getattr(args, 'stream_detect', False):
            raise SystemExit(f'--{flag.replace("_", "-")} is a reader on the token stream: it needs --channel --stream-detect')
        if flag != 'block_parse' and getattr(args, flag, False) and getattr(args, 'no_think', False):
            raise SystemExit(f'--{flag.replace("_", "-")} steps back in the thinking: not with --no-think')
    if getattr(args, 'code_answer', False) and getattr(args, 'no_think', False):
        raise SystemExit('--code-answer closes the thinking it opens: not with --no-think')
    if getattr(args, 'code_return', False) and getattr(args, 'no_think', False):
        raise SystemExit('--code-return sends a false answer back to the thinking: not with --no-think')
    if getattr(args, 'code_ban', False) and getattr(args, 'no_think', False):
        raise SystemExit('--code-ban bans the values the thinking proved false: not with --no-think')
    if getattr(args, 'code_ban_read', False) and getattr(args, 'no_think', False):
        raise SystemExit('--code-ban-read bans the values the thinking proved false: not with --no-think')
    for flag in ('tool_open', 'tool_trust'):
        if getattr(args, flag, None) and getattr(args, 'no_think', False):
            raise SystemExit(f'--{flag.replace("_", "-")} acts in the thinking: not with --no-think')
    if getattr(args, 'tool_open', None) and not getattr(args, 'stream_detect', False):
        raise SystemExit('--tool-open is a reader on the token stream: it needs --channel --stream-detect')
    if getattr(args, 'tool_trust', False) and not args.channel:
        raise SystemExit('--tool-trust steers a value through the token channel: it needs --channel')
    if getattr(args, 'sandbox_open', None) and not getattr(args, 'execute', False):
        raise SystemExit('--sandbox-open opens a block the model writes and runs it: it needs --execute (a throwaway VM, or --box on this PC)')
    fpp = getattr(args, 'first_person_python', None)
    if fpp:
        if not args.channel:
            raise SystemExit('--first-person-python steers through the token channel: it needs --channel')
        if not getattr(args, 'execute', False):
            raise SystemExit('--first-person-python opens a block the model writes and runs it: it needs --execute (a throwaway VM, or --box on this PC)')
        if getattr(args, 'no_think', False):
            raise SystemExit('--first-person-python steers in the thinking: not with --no-think')
        if fpp in ('onset', 'loop') and not getattr(args, 'stream_detect', False):
            raise SystemExit(f'--first-person-python {fpp} is a reader on the token stream: it needs --channel --stream-detect')
        if getattr(args, 'sandbox_open', None):
            raise SystemExit('--first-person-python cannot be combined with --sandbox-open (both steer Python fences in thinking)')


# --glued-equals: a token that ends in `=` with more before it is the `=` of a relation the model wrote (`(a+b)=`, `\frac{1}{2}=`,
# `|-3|=`), unless what ends it is a code operator; ids.equals takes only `=` and ` =` (round 10: 116 such places in 144 answers,
# results/token-channel/trigger-census.txt). The text arm stops on the string `=` and re-encodes, so it meets them as `)=` too and
# puts nothing there either; the channel registers them here.
GLUED_CODE = ('==', '<=', '>=', '!=', ':=', '+=', '-=', '*=', '/=', '%=', '&=', '^=', '~=', '<<=', '>>=', '=>=')


def glued_equals(tok, equals):
    out = set()
    for i in range(len(tok)):
        s = tok.decode([i]).strip()
        if i in equals or len(s) < 2 or not s.endswith('=') or s.endswith(GLUED_CODE):
            continue
        out.add(i)
    return out


def stream_service(args, service, ids, tok):
    """--stream-detect: every answer's tokens also feed the ported loop detectors (and, with --unified-detect, UnifiedDetector
    read-only) in the service; with --stream-act each request's driver takes the service's action (Rollout.take_stream_action)."""
    if not getattr(args, 'stream_detect', False):
        return
    from tools.igc.stream_detect import Stream, UnifiedWatch, loop_detectors
    from tools.igc.stream_readers import readers
    closed, track = getattr(args, 'closed_equation', False), getattr(args, 'algorithm_track', False)
    vcc, wp, so = getattr(args, 'verified_candidate_close', False), getattr(args, 'wrong_path', None), getattr(args, 'sandbox_open', None)
    vcc = vcc or getattr(args, 'system_route', False)   # --system-route (b) reads the verified candidate
    ss = getattr(args, 'search_steer', None)
    cc_check, cc_steer = getattr(args, 'code_check', False), getattr(args, 'code_steer', False)
    cc_raise = getattr(args, 'code_raise', False)   # V2: the reader alone (its slot reader for the planner), never a finding
    to = getattr(args, 'tool_open', None)
    fpp = getattr(args, 'first_person_python', None)
    acting = {n for n, on in (('closed_equation', closed), ('algorithm_track', track), ('candidate_check', vcc or wp),
                              ('sandbox_open', so), ('search_steer', ss), ('code_check', cc_check or cc_steer or cc_raise),
                              ('tool_open', to), ('first_person_python', fpp in ('onset', 'loop'))) if on}
    retriever = None
    if ss:   # one retriever for every answer (DK1's store is opened once); the detector is given the question and the row id only
        from tools.igc import search_steer
        retriever = search_steer.make_retriever(ss, store=getattr(args, 'search_store', None), oracle=getattr(args, 'search_oracle', None),
                                                form=getattr(args, 'search_form', None) or 'fact_line', dump=getattr(args, 'search_dump', None))

    def make(r):
        ds = loop_detectors(r.arm)
        if args.unified_detect:
            ds.append(UnifiedWatch(ids.equals, mathbackend=r.arm.mathbackend, style=r.arm.inline_style))
        ds += readers(r, closed=closed, track=track, candidate=vcc, wrong_path=wp)
        if so:   # A (the developer, 2026-11-26): the gate's `block would pay` opens a block (tools/igc/sandbox_gate.SandboxOpen)
            from tools.igc.sandbox_gate import SandboxOpen
            ds.append(SandboxOpen((r.row or {}).get('question') or '', encode=tok.encode, mode=so))
        if fpp == 'onset':   # PY6b Mode B: first-person Python open when loop_onset fires in thinking
            from tools.igc.sandbox_gate import FirstPersonOnset
            ds.append(FirstPersonOnset((r.row or {}).get('question') or ''))
        elif fpp == 'loop':   # PY6b Mode C: first-person Python open on structural manual trace loop
            from tools.igc.sandbox_gate import FirstPersonManualLoop
            ds.append(FirstPersonManualLoop())
        if ss:   # --search-steer (ruling 12): SE1's mark, the step back, the fact steered; off without tokprob (its `needs`)
            from tools.igc import search_steer
            from tools.igc.token_trie import ValueDag
            ds.append(search_steer.for_rollout(r, retriever, feature=getattr(args, 'search_feature', None) or search_steer.DEFAULT_FEATURE,
                                               spell=lambda t: ValueDag.build(t, service.pieces) is not None))
        if getattr(args, 'syntax_soft', False):   # SY5: the live block reader; the planner asks it at each step of a block
            from tools.igc import syntax_guard
            from tools.igc.token_trie import vocab_pieces
            pieces = vocab_pieces(tok)
            spec = syntax_guard.call_spec(tok, (r.row or {}).get('tools')) or syntax_guard.any_call_spec(tok)
            r.syntax_live = syntax_guard.SoftReader(r, pieces, tok.decode, ids.think_close, spec=spec,
                                                    grammars=syntax_guard.grammars_for(tok),
                                                    skeleton_triggers=skeleton_triggers(pieces, spec) if spec else (),
                                                    run_python=bool(r.arm.execute))
            ds.append(r.syntax_live)
        if to and r.tools is not None:   # --tool-open (TL4): rows with tools only; off without one opening token, counted
            if r.tool_open_id is None:
                r.count('tool open', "off: the call's opening is not one token in this tokenizer")
            else:
                from tools.igc import tool_steer
                ds.append(tool_steer.ToolOpen(tool_steer.Quantities(r.tools, (r.row or {}).get('question')), r.tool_open_id,
                                              ids.tool_close, lambda r=r: r.tool_log, mode=to,
                                              acted=lambda key, r=r: any(e.get('kind') == 'tool open' and e.get('quantity') == key
                                                                         for e in list(r.events))))
        if cc_check or cc_steer or cc_raise:   # PY4 (a) / (b): a stated output against the box value (tools/igc/code_check.py)
            from tools.igc import code_check
            from tools.igc.token_trie import ValueDag
            ds.append(code_check.for_rollout(r, check=cc_check, steer=cc_steer,
                                             spell=lambda t: ValueDag.build(t, service.pieces) is not None,
                                             close_after=getattr(args, 'code_steer_close', False),
                                             repeat=getattr(args, 'code_repeat', False)))
        if getattr(args, 'block_parse', False):   # PY8: count only, never acts
            from tools.igc.code_check import BlockParse
            ds.append(BlockParse())
        if getattr(args, 'sandbox_gate', False):   # G8: count only, never acts (tools/igc/sandbox_gate.py)
            from tools.igc.sandbox_gate import SandboxGate, fence_open_ids
            ds.append(SandboxGate((r.row or {}).get('question') or '', encode=tok.encode,
                                  watch=fence_open_ids(tok, ids.fence)))   # the fence's probability with the signals (record only)
        if getattr(args, 'loop_onset', False):   # the loop detection study's detectors, count-only (tools/igc/loop_onset.py)
            from tools.igc.loop_onset import detectors as onset_detectors
            ds += onset_detectors(r.row.get('question', ''))
        if args.stream_act or acting:
            r.stream_hook = service.take_action
        return Stream(ids.lines, ids.think_close, ds, decode=tok.decode, anchored=bool(getattr(args, 'turn_anchor', False)))
    service.enable_streams(make, act=args.stream_act, acting=acting)


def skeleton_triggers(pieces, spec):
    """TL6's triggers, read from the template's call grammar: the open mark's token, and every token whose text ends (past spaces and
    line ends) in the last character of the name's close or the value's close (`>` on the 4B), where the model ends a slot it wrote."""
    g = spec.g
    ends = {m.strip()[-1] for m in (g.name_close, g.value_close) if m.strip()}
    out = {i for i, p in enumerate(pieces) if p.rstrip() and p.rstrip()[-1] in ends}
    if spec.open_id is not None:
        out.add(spec.open_id)
    return out


def stop_words(stops, ids, tok):
    """The stop token ids of a request as the strings llama-server stops on: it takes words, not ids. The end of turn is its own eos."""
    words = set()
    if stops & ids.equals:
        words.add('=')
    if stops & getattr(ids, 'approx', set()):
        words.update(('\\approx', '≈'))
    if stops & ids.lines:
        words.add('\n')
    if stops & ids.fence:
        words.add('```')
    if ids.think_close in stops:
        words.add('</think>')
    if getattr(ids, 'tool_close', None) in stops:
        words.add('</tool_call>')
    if getattr(ids, 'tool_open', None) is not None and ids.tool_open in stops:   # --tool-repeat-ban 'step', armed
        words.add(tok.decode([ids.tool_open]))
    return sorted(words)


# PB-41: the waits (s) before a request is sent again after a failure that left it untaken by the server: doubling from 1 s, capped at
# 60 s, 9 waits (10 tries, ~4 min in all). The schedule is the fork runner's CONNECT_WAITS (scripts/pc/py4d_fork.py), a cost argument
# fixed there before any data: a host-side socket fault that clears (WinError 10055 as closed sockets leave TIME_WAIT, 120 s by Windows'
# default TcpTimedWaitDelay) clears inside ~4 min; one that does not stops the run as before. The abort of PB-41 (WinError 10053) has no
# measured cause, so no wait is fitted to it; the waits (243 s at most) cost less than what a stopped run costs: the
# whole chunk run again (c00 took 57 min, PB-41).
SEND_WAITS = (1, 2, 4, 8, 16, 32, 60, 60, 60)


def http_send(server_url, timeout=3600, waits=SEND_WAITS, sleep=None, log=None):
    """send(body) -> the JSON reply of llama-server's /completion (PB-41). The request urllib sent before (POST, its headers in urllib's
    order, Connection: close, the JSON body, `timeout` s, a non-2xx raised as urllib.error.HTTPError for post_waiting), sent with
    http.client so the connect and the write of the request run apart from the reply. Sent again after `waits` only where the server
    cannot have taken the request:
      - connect() failed (nothing sent); ConnectionRefusedError only once the server has answered a request in this process (before
        that a refusal is a server that is not up, raised at once);
      - the write of the request raised a ConnectionError (WinError 10053 ConnectionAbortedError, 10054 ConnectionResetError, a broken
        pipe): sendall raises only when some of the bytes were not handed to the socket, so the server never read the whole body, and
        llama-server's HTTP layer calls the /completion handler only after the whole Content-Length body is read (read in
        C:/AI/llama.cpp-mip2 vendor/cpp-httplib/httplib.cpp, Server::dispatch_request: read_content, then handler; /completion is a
        regular Post handler, tools/server/server-http.cpp); no slot
        started, the shim sent no `open`, no planner of the channel took a token (the request's mip_id was registered once, at extra(),
        and is posted again unchanged, as post_waiting's 500 resends do). Same body and seed: the draw is the one the run would have made.
    Never sent again once the request was written whole: a failure while waiting for or reading the reply (the server may have generated,
    and under --channel the planner and the post-</think> ban may have taken its tokens into the rollout: events, ban steps) is raised as
    urlopen raised it (raw), and a time-out is raised at once. Every resend is logged with the request's mip_id and seed. No proxy (the
    server is local; urllib read the system's)."""
    import http.client
    import io
    import urllib.error
    import urllib.parse
    import urllib.request
    sleep = sleep or time.sleep
    log = log or (lambda m: print(m, file=sys.stderr, flush=True))
    url = server_url.rstrip('/') + '/completion'
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != 'http':
        raise SystemExit(f'--server {server_url}: http only')
    selector = parts.path + (f'?{parts.query}' if parts.query else '')
    agent = f'Python-urllib/{urllib.request.__version__}'
    answered = [False]

    def send(body):
        data = json.dumps(body).encode('utf-8')
        # urllib's headers as AbstractHTTPHandler.do_open builds them (http.client would put Accept-Encoding: identity first)
        headers = {'Content-Length': str(len(data)), 'Host': parts.netloc, 'User-Agent': agent,
                   'Content-Type': 'application/json', 'Connection': 'close'}
        for i in range(len(waits) + 1):
            conn = http.client.HTTPConnection(parts.hostname, parts.port or 80, timeout=timeout)
            try:
                try:
                    conn.connect()
                except OSError as e:
                    if i == len(waits) or isinstance(e, TimeoutError) or (isinstance(e, ConnectionRefusedError) and not answered[0]):
                        raise urllib.error.URLError(e)
                    where, err = 'connect', e
                else:
                    try:
                        conn.request('POST', selector, data, headers)
                    except OSError as e:
                        if i == len(waits) or not isinstance(e, ConnectionError):
                            raise urllib.error.URLError(e)
                        where, err = 'the write of the request', e
                    else:
                        reply = conn.getresponse()   # from here on the request is the server's: raised raw, never sent again
                        payload = reply.read()
                        if not 200 <= reply.status < 300:
                            raise urllib.error.HTTPError(url, reply.status, reply.reason, reply.headers, io.BytesIO(payload))
                        answered[0] = True
                        return json.loads(payload.decode('utf-8'))
            finally:
                conn.close()
            log(f'{where} to {parts.netloc} failed before the server could take the request ({err!r}, winerror '
                f'{getattr(err, "winerror", None)}); sent again in {waits[i]} s ({i + 1} of {len(waits)}), mip_id '
                f'{body.get("mip_id", "no mip_id")} seed {body.get("seed")}')
            sleep(waits[i])

    return send


def post_waiting(send, body, sleep=None, tries=120, wait=30):
    """send(body), sent again while llama-server answers 500 `Context size has been exceeded`: under -kvu every answer in flight shares
    one KV pool, and a full pool frees as other answers end (round 10's short run lost two arms' processes to it on the 4070 SUPER).
    Any other error is raised at once; after `tries` waits (an hour at 30 s) the last one is.
    A 500 `does not match the expected Content-only format` (llama-server's chat parser on a reply that ends inside a UTF-8 character,
    2026-11-20) is sent again at once, up to 3 times (the limit of 2026-11-20; each resend now draws anew), with the request's seed moved by one per refusal (the same seed gave the same
    refused reply 3 times and stopped st-factor-fact's `base` at 14 of 64, 2026-11-30); the caller's body is not changed."""
    import urllib.error
    sleep = sleep or time.sleep
    refused = 0
    for i in range(tries):
        try:
            # one per refusal: the smallest move that draws anew; mod 2**31 as every request seed tir4b builds (seed_of, drive_http).
            # A body with no seed is sent as it is.
            sent = body if not refused or 'seed' not in body else dict(body, seed=(body['seed'] + refused) % 2**31)
            return send(sent)
        except urllib.error.HTTPError as e:
            if e.code != 500 or i == tries - 1:
                raise
            try:
                said = e.read().decode('utf-8', 'replace')
            except Exception:
                said = ''
            if 'expected Content-only format' in said and refused < 3:
                refused += 1
                moved = (body['seed'] + refused) % 2**31 if 'seed' in body else None
                # the run's log names every moved answer (its mip_id) and both seeds, so the answers a move touched are known
                print(f'the server refused the reply\'s format; the request is sent again ({refused}): seed {body.get("seed")} -> '
                      f'{moved}, {body.get("mip_id", "no mip_id")}', flush=True)
                continue
            if 'Context size has been exceeded' not in said:
                raise
            print(f'the KV pool is full; the request waits {wait} s and is sent again ({i + 1})', flush=True)
            sleep(wait)


def drive_http(post, tok, ids, rollouts, kernel_factory, live_most=16, on_round=None, drain=None, extra=None):
    """drive() over llama-server's /completion, so the 5060 Ti runs the same rules on Windows, where vLLM does not (developer, 2026-11-04).
    Each answer runs on its own thread and the server batches its slots. The server stops on words and leaves the word out of the text, so
    it is put back and the text encoded again: the same Rollout takes it.
    drain: when it returns True, no answer starts; the ones in flight end, and the run is continued later with --resume.
    extra(rollout) -> dict: more fields for each request (--channel: its mip_id, registered with the MIP service first)."""
    import threading
    im_end = end_of_turn_id(tok)   # G14: the end of turn of the template in hand (R19), not a named token
    if im_end is None:   # no template, no end-of-sequence id: the ids the run stops on (Ids.ends: the template's and the server's eos)
        im_end = getattr(ids, 'end_of_turn', None) or next(iter(sorted(getattr(ids, 'ends', ()) or ())), None)
    lock = threading.Lock()
    sampling = dict(temperature=SAMPLING['temperature'], top_p=SAMPLING['top_p'], top_k=SAMPLING['top_k'], min_p=SAMPLING['min_p'],
                    presence_penalty=SAMPLING['presence_penalty'], repeat_penalty=SAMPLING['repetition_penalty'])

    timing = os.environ.get('TIR4B_TIMING')   # a measurement (2026-11-12): one line per request, the pause split by where its time goes
    if timing:
        from tools.igc import mathexpr

    def one(r):
        if drain and drain():
            return
        r.started = time.monotonic()
        if extra and getattr(extra, '_post_think_ban', False):
            r._channel_post_think_ban = True
        back = None   # when the previous reply came back (perf_counter)
        while True:
            ask = r.request()
            if not ask:
                break
            most, stops = ask
            bias = r.bias()   # --no-digit-join's digit bias: llama-server takes it as [[id, bias], ...], like vLLM's dict
            sent = time.perf_counter()
            reply = post(dict(prompt=r.prompt + r.out, n_predict=most, stop=stop_words(stops, ids, tok), cache_prompt=True,
                              seed=(r.seed + r.reseed + len(r.out)) % 2**31, return_tokens=True, **sampling,
                              **(dict(logit_bias=[[int(t), float(v)] for t, v in bias.items()]) if bias else {}),
                              **(extra(r) if extra else {})))
            if extra and getattr(extra, '_sync', None):
                extra._sync(r)   # Q9: drain _AnswerWorker so final channel_code_ban_taken runs before r.take(new)
            if reply.get('tokens') is not None:
                # the ids the model generated, its stop token among them: a stop on '\n' inside the token '\n\n' put back as '\n' fed the
                # model a text it never wrote, every line (pc-check: 21 of 48 answers ran to the cap against base's 7)
                new = list(reply['tokens'])
            else:
                text = reply.get('content', '') + (reply.get('stopping_word', '') if reply.get('stop_type') == 'word' else '')
                new = tok.encode(text, add_special_tokens=False) if text else []
                if reply.get('stop_type') == 'eos':
                    new.append(im_end)
            if not new:
                r.done('length')   # nothing came back at the limit: no answer can come
                break
            if timing:
                got = time.perf_counter()
                st = mathexpr.device_stats()
                c0, s0, m0, f0 = st.calls, st.seconds, st.mismatches, st.fallbacks
                ev0 = len(r.events)
            if r.take(new):
                r.run_pending(kernel_factory)
            if timing:
                done = time.perf_counter()
                tm_ = reply.get('timings') or {}
                kinds = [e.get('kind') for e in r.events[ev0:]]
                rec = dict(row=r.row.get('id'), sample=r.sample, seed=r.seed, n_out=len(r.out),
                           stop_type=reply.get('stop_type'), stopping_word=reply.get('stopping_word'),
                           http_s=got - sent, host_before_s=(sent - back) if back is not None else None, take_s=done - got,
                           prompt_n=tm_.get('prompt_n'), prompt_ms=tm_.get('prompt_ms'), predicted_n=tm_.get('predicted_n'),
                           predicted_ms=tm_.get('predicted_ms'), events=kinds,
                           dev_calls=st.calls - c0, dev_s=st.seconds - s0, dev_mismatch=st.mismatches - m0, dev_fallback=st.fallbacks - f0)
                with lock:
                    with open(timing, 'a', encoding='utf-8') as f:
                        f.write(json.dumps(rec) + '\n')
                back = done
        if on_round:
            with lock:
                on_round()
    with ThreadPoolExecutor(live_most) as pool:
        list(pool.map(one, rollouts))


def sandbox_available(args):
    """--sandbox-available fence|tool: the Sandbox made available, never forced, with no hint sentence (see AVAILABLE_FENCE). Sets
    args in place and returns them: `fence` puts AVAILABLE_FENCE as the system turn and needs --execute (a ```python block the model
    writes in its thinking runs and its output comes back as an output block); `tool` offers PYTHON_TOOL_PLAIN in Qwen3.5's own tool
    format (--native-tool, the template's own call instructions; the reply comes back as a <tool_response> turn). Off (None): args
    unchanged. Refused with any flag of AVAILABLE_REFUSED and with --system (the system turn is the availability's alone)."""
    mode = getattr(args, 'sandbox_available', None)
    if not mode:
        return args
    if mode not in ('fence', 'tool'):
        raise SystemExit(f'--sandbox-available {mode!r}: fence or tool')
    on = [f'--{k.replace("_", "-")}' for k in AVAILABLE_REFUSED if getattr(args, k, None)]
    if on:
        raise SystemExit(f'--sandbox-available makes the Sandbox available and nothing more: not with {", ".join(on)} '
                         '(a forced block, a hint, a steered fence or a close after a run)')
    if getattr(args, 'system', ''):
        raise SystemExit('--sandbox-available writes the system turn itself: not with --system')
    if mode == 'fence':
        if getattr(args, 'native_tool', False):
            raise SystemExit('--sandbox-available fence offers the ```python fence: not with --native-tool (use --sandbox-available tool)')
        if not getattr(args, 'execute', False):
            raise SystemExit('--sandbox-available fence says a block runs: it needs --execute (on a VM, or --box on this PC)')
        args.system = AVAILABLE_FENCE
    else:
        args.native_tool = True
        args.python_tool = PYTHON_TOOL_PLAIN
    return args


def write_convention(args):
    """--write-convention think|system (see WRITE_CONVENTION_THINK). Sets args in place and returns them: `system` puts
    WRITE_CONVENTION_SYSTEM as the system turn; `think` changes no argument (the Rollout and the planner read arm.write_convention).
    Off (None): args unchanged. Refused with --system; `system` also with --sandbox-available (both write the system turn); `think`
    with --no-think (there is no thinking to start). `think` with --sandbox-available is allowed since 2026-11-26 (the developer's
    test plan for session 3: each point is tested alone to pick its variant, then the best variants together, arm `best`, because
    points can interact); the per-point arms stay one change each by the launcher's arms, not by this refusal."""
    mode = getattr(args, 'write_convention', None)
    if not mode:
        return args
    if mode not in ('think', 'system'):
        raise SystemExit(f'--write-convention {mode!r}: think or system')
    if getattr(args, 'system', ''):
        raise SystemExit("--write-convention is the arm's only change: not with --system")
    if mode == 'system' and getattr(args, 'sandbox_available', None):
        raise SystemExit('--write-convention system writes the system turn, as --sandbox-available does: not with --sandbox-available')
    if mode == 'think' and getattr(args, 'no_think', False):
        raise SystemExit('--write-convention think starts the thinking: not with --no-think')
    if mode == 'system':
        args.system = WRITE_CONVENTION_SYSTEM
    return args


def flag_checks(args):
    """The refusals run() makes from the arguments alone (after write_convention and sandbox_available, before any row is read): a
    caller that builds an arm's flags (scripts/colab/select_best.py, the launcher's tests) checks them here without a model."""
    if args.loop_block and not (args.channel and args.execute):
        raise SystemExit('--loop-block steers the fence of a block through the token channel and runs it: it needs --channel and --execute')
    if (args.relation_put or args.suppress_wrong) and not args.channel:
        raise SystemExit('--relation-put and --suppress-wrong are soft plans of the token channel: they need --channel')
    stream_flags(args)
    if args.steer_close and not (args.channel and args.question_line):
        raise SystemExit('--steer-close raises a candidate after the question line: it needs --channel and --question-line')
    if args.question_work and (args.channel or not args.question_line):
        raise SystemExit('--question-work follows the question line put as text: it needs --question-line and not --channel')
    if args.question_close and (args.channel or not args.question_line):
        raise SystemExit('--question-close follows the question line put as text: it needs --question-line and not --channel')
    if args.channel and not args.server:
        raise SystemExit('--channel needs --server: a llama-server built with the MIP channel (build-w4a8-mip), MIP_CHANNEL set to this run')
    if args.verify_gate and not args.execute:
        raise SystemExit('--verify-gate opens a program: it needs --execute (and --box on this PC)')
    if args.answer_rewind and not args.answer_close:
        raise SystemExit('--answer-rewind acts before the answer close: it needs --answer-close')
    if args.no_digit_join and not (args.inline_calc and args.inline_plain):
        raise SystemExit('--no-digit-join holds digits down after a plain inline put: it needs --inline-calc --inline-plain')
    if args.suppress_recheck and (args.server or not (args.inline_calc or args.logit_value)):
        raise SystemExit('--suppress-recheck lowers the re-check words after a value software gave: it needs --inline-calc or --logit-value, and vLLM (not --server)')
    if args.logit_value and (args.inline_calc or args.server or args.whole_hint or args.hand_off):
        raise SystemExit('--logit-value is the value arriving by the prediction: not with --inline-calc (the value as text), --whole-hint, --hand-off, or --server (vLLM only)')
    if args.whole_hint and not args.inline_calc:
        raise SystemExit('--whole-hint asks for a value that only --inline-calc puts in')


def thinking_opens(tok, messages):
    """True when the chat template's generation prompt leaves a thinking open: the prompt with thinking on is a strict prefix of the
    prompt with thinking off (which closes an empty thinking). Read from the model's own template; no mark is named here."""
    on = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=True)
    off = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    return off.startswith(on) and len(off) > len(on)


def run_rows(path, native_tool):
    """A run's rows: a mathematics row comes through as it is, the other suites' rows are checked (suite_score.load_rows). A row that
    brings tools the dispatcher knows (tool_dispatch.KNOWN: `lookup`, `calc`; MIP-Tools TL1) has them checked here, before any answer:
    each schema by jsonschema, and for `lookup` a `register` (a mapping, or a JSON file's path relative to the rows file), read into the
    row. Refused: known tools beside unknown ones (no route for the unknown), and known tools the dispatcher cannot answer. A row the
    dispatcher does not take (only unknown tools, or suite `tool_call`, whose call is the answer: tool_dispatch.dispatched) keeps the
    path it had before: refused with --native-tool (its handler would run the call as Python), rendered and not answered without."""
    from tools.igc import tool_dispatch
    from tools.igc.suite_score import load_rows
    rows = load_rows(path)
    registers = {}
    for r in rows:
        names = tool_dispatch.tool_names(r.get('tools'))
        if not names:
            continue
        if not tool_dispatch.dispatched(r):
            if native_tool:
                raise SystemExit(f"{r.get('id')}: rows that bring their own tools with --native-tool: its handler would run the call "
                                 f"as Python (tools {names}, none the dispatcher's)")
            continue
        if isinstance(r.get('register'), str):
            where = Path(r['register']) if Path(r['register']).is_absolute() else Path(path).parent / r['register']
            if where not in registers:
                registers[where] = json.loads(where.read_text(encoding='utf-8'))
            r['register'] = registers[where]
        why = tool_dispatch.check_tools(r['tools'], r)
        if why is not None:
            raise SystemExit(f"{r.get('id')}: {why}")
    return rows


def open_channel(args, tok, ids, key=None):
    """--channel: the MIP service the server's shim streams every token to, started, and extra(rollout) -> {mip_id} for each request
    (a planner per answer, registered with the service first). One function for tir4b's run and the fork runner (fork_probe), so a fork
    is steered by the same service and planner as a live answer. key(rollout): the answer's name in its mip_id (default `id#sample`)."""
    from tools.igc.mip_channel import ChannelService
    from tools.igc.mip_planner import Planner
    from tools.igc.token_trie import vocab_pieces
    pieces = vocab_pieces(tok)
    from tools.igc.relation_put import number_start
    triggers = ids.equals | ids.approx | (ids.relations if getattr(args, 'relation_put', False) or getattr(args, 'tool_trust', False)
                                          else set())   # --tool-trust (TL5) reads the value words too
    if getattr(args, 'glued_equals', False):
        triggers |= glued_equals(tok, ids.equals)   # `)=`, `}=`, `|=`: the `=` reader asked there too (registration only)
    if getattr(args, 'algorithm_track', False):
        from tools.igc.mip_planner import tracker_triggers
        triggers |= tracker_triggers(pieces)   # an operator inside a step: the tracker's next number (Planner._tracker_value)
    if getattr(args, 'code_raise', False) or getattr(args, 'code_repeat', False):
        from tools.igc.code_check import slot_triggers
        triggers |= slot_triggers(pieces)   # PY4 (b) V2 / V3: a token that can end an output slot; the planner asks the slot reader
    if getattr(args, 'steer_close', False):   # every line end: the close is offered there
        triggers |= {i for i, p in enumerate(pieces) if p.endswith('\n')}
    skel_spec = None
    if getattr(args, 'call_skeleton', False) or getattr(args, 'syntax_soft', False):
        from tools.igc import syntax_guard
        skel_spec = syntax_guard.any_call_spec(tok)
    if getattr(args, 'call_skeleton', False) and skel_spec is not None:   # TL6: the call's open and each slot's close
        triggers |= skeleton_triggers(pieces, skel_spec)
    if getattr(args, 'syntax_soft', False):   # SY5: a block's chain starts at its opening (a call) or at a line end in it
        triggers |= {i for i, p in enumerate(pieces) if '\n' in p}
        if skel_spec is not None and skel_spec.open_id is not None:
            triggers.add(skel_spec.open_id)
        syntax_guard.grammars_for(tok)   # the llguidance tokenizer, built before the first request (~1.4 s on the 4B)
    post_think_ban = bool(getattr(args, 'code_ban', False) or getattr(args, 'code_ban_read', False))
    service = ChannelService(triggers, ids.think_close, pieces, tok, port=args.channel_port, number_start=number_start(pieces),
                             cand=(SAMPLING['top_k'], SAMPLING['top_p']), post_think_ban=post_think_ban, ban_bias=CODE_BAN_BIAS)
    if skel_spec is not None:   # a resumed skeleton plan spells the call's close by its own token (mip_channel._resume_skeleton)
        service.skeleton_close = (skel_spec.close_id, skel_spec.g.close_mark)
    service.start()
    # warm what the first plan needs before the first request: the readers' imports and, with MIP_EXPR_DEVICE=cuda, the DLL's open
    # (the shim waits MIP_CHANNEL_MS for a plan; the cold first ask missed the fixed-question line in the smoke, 2026-11-12)
    from tools.igc import approx_put, mathexpr, question_read  # noqa: F401
    mathexpr.evaluate('1+1')
    question_read.read_exact('What is 1+1?')
    from tools.igc.token_trie import ValueDag
    ValueDag.build(' 1', pieces)   # the vocabulary's index, built at the first DAG: ~0.5 s, over the shim's wait
    planners, sent = {}, {}
    tag = f'{args.channel_tag}/' if getattr(args, 'channel_tag', '') else ''   # channel_mux.py routes by it
    key = key or (lambda r: f"{r.row['id']}#{r.sample}")

    def extra(r):
        k = id(r)
        if k not in planners:
            planners[k] = Planner(r, pieces, close_ids=dict(think_close=ids.think_close))
        n = sent[k] = sent.get(k, -1) + 1
        mip_id = f"{tag}{key(r)}#{n}"
        if post_think_ban:
            r._channel_post_think_ban = True
        service.register(mip_id, r, planners[k])
        return dict(mip_id=mip_id)
    extra._post_think_ban = post_think_ban
    extra._sync = service.sync_rollout if post_think_ban else None
    return service, extra


def run(args):
    write_convention(args)
    sandbox_available(args)
    if getattr(args, 'channel', False) and args.whole_hint:
        raise SystemExit('--channel with --whole-hint: the hint waits for a text put to clear it, which the channel never makes, so every '
                         'steered value after it would become the question\'s value')
    import os
    os.environ.setdefault('STRATA_SANDBOX_THROWAWAY', '1')   # the kernel runs bare only on a VM that is thrown away (exec_bridge.throwaway)
    from serve.sandbox.exec_bridge import Kernel, throwaway
    from tools.igc.select_rows import right
    from transformers import AutoTokenizer, GenerationConfig

    kernel_factory = Kernel
    if args.box:   # D1: approved by the developer on 2026-11-04 for the five-layer test on this PC; a box per answer's kernel
        # the server's own box (2 GB, 3600 s): Policy()'s 60 s clock ended each kernel between two blocks of an answer (pc5-full)
        from serve.reasoning_tool import box_factory
        start = box_factory()
        kernel_factory = lambda: Kernel(box=start())
    elif (args.execute or args.native_tool or args.hint_calc or args.loop_hint or args.verify_gate) and not throwaway():
        raise SystemExit('a block runs only on a throwaway VM, or in the isolation box (--box)')
    from tools.igc.suite_score import chat_tools
    rows = run_rows(args.rows, args.native_tool)
    rows =rows[args.offset:args.offset + args.limit] if args.limit else rows[args.offset:]
    tok = AutoTokenizer.from_pretrained(args.model)
    ids = Ids(tok, eos_ids(args.model, tok, GenerationConfig))
    arm = Arm(args.force_after, args.execute, args.close_fit, args.loop_close, args.close_repeat, args.inline_calc, args.native_tool, args.hint_calc, args.loop_hint, args.inline_plain,
              args.whole_hint, args.check_hand, args.whole_plain, args.hand_off, args.question_value, trust=args.trust_line, logit_value=args.logit_value,
              suppress_recheck=args.suppress_recheck, mathbackend=args.mathbackend, candidate_close=args.candidate_close,
              inline_style=args.inline_style, no_digit_join=args.no_digit_join, guard_progress=args.guard_progress, answer_close=args.answer_close,
              loop_value=args.loop_value, early_cycle=args.early_cycle, shape_cap=args.shape_cap, cover_cap=args.cover_cap,
              exact_answer=args.exact_answer, approx_put=args.approx_put, answer_rewind=args.answer_rewind,
              letter_count=args.letter_count, verify_gate=args.verify_gate, question_quote=args.question_quote,
              channel=args.channel, think_only=args.think_only, question_line=args.question_line,
              long_value=args.long_value, factor_fact=args.factor_fact, loop_trim=args.loop_trim,
              relation_put=args.relation_put, suppress_wrong=args.suppress_wrong, loop_block=args.loop_block,
              verified_close=args.verified_close, closed_equation=args.closed_equation, algorithm_track=args.algorithm_track,
              repetend=args.repetend, steer_needed=args.steer_needed, closing_line=getattr(args, 'closing_line', False),
              two_evaluators=args.two_evaluators, verified_candidate_close=getattr(args, 'verified_candidate_close', False),
              wrong_path=getattr(args, 'wrong_path', None), sandbox_open=getattr(args, 'sandbox_open', None),
              sandbox_available=getattr(args, 'sandbox_available', None), system_route=getattr(args, 'system_route', False),
              question_work=args.question_work, question_close=args.question_close,
              steer_close=args.steer_close, search_bound=args.search_bound, search_steer=getattr(args, 'search_steer', None),
              tool_open=getattr(args, 'tool_open', None), tool_trust=getattr(args, 'tool_trust', False),
              tool_repeat_ban=getattr(args, 'tool_repeat_ban', None),
              code_check=getattr(args, 'code_check', False), code_steer=getattr(args, 'code_steer', False),
              code_answer=getattr(args, 'code_answer', False), block_parse=getattr(args, 'block_parse', False),
              code_steer_close=getattr(args, 'code_steer_close', False), code_raise=getattr(args, 'code_raise', False),
              code_repeat=getattr(args, 'code_repeat', False), code_return=getattr(args, 'code_return', False),
              code_ban=getattr(args, 'code_ban', False), code_ban_read=getattr(args, 'code_ban_read', False),
              first_person_python=getattr(args, 'first_person_python', None), turn_anchor=getattr(args, 'turn_anchor', False))
    if arm.code_check or arm.code_steer or arm.code_answer or arm.code_raise or arm.code_return or arm.code_ban or arm.code_ban_read:
        # PY4: the question's program runs in the box once per row, before any answer (tools/igc/code_check.BoxOracle; ruling 7)
        from tools.igc import code_check
        oracle = code_check.BoxOracle()
        try:
            arm.code_box = oracle.prepare(rows)
        finally:
            oracle.close()
        print('code box:', code_check.summary(arm.code_box), flush=True)
    arm.write_convention = getattr(args, 'write_convention', None)   # --write-convention (see WRITE_CONVENTION_THINK)
    # TL6 = SY2, SY4, SY5 (2026-12-02): read by the planner, the record and the stream service
    arm.call_skeleton = getattr(args, 'call_skeleton', False)
    arm.syntax_count = getattr(args, 'syntax_count', False)
    arm.syntax_soft = getattr(args, 'syntax_soft', False)
    if arm.write_convention == 'think' and rows and not thinking_opens(tok, [{'role': 'user', 'content': prompt_text(rows[0])}]):
        raise SystemExit('--write-convention think: the chat template leaves no thinking open to start')
    flag_checks(args)
    if args.greedy:   # drive() and arm.json read SAMPLING: temperature 0 is vLLM's greedy
        SAMPLING.update(temperature=0.0)
    if args.native_tool and tok.convert_tokens_to_ids('</tool_call>') == tok.unk_token_id:
        raise SystemExit('the tokenizer has no </tool_call> token')
    from tools.igc import tool_dispatch
    if any(tool_dispatch.dispatched(r) for r in rows):   # TL1: rows the dispatcher answers
        g = tool_dispatch.grammar_for(tok)
        if g is None:
            raise SystemExit("rows with the dispatcher's tools: the chat template renders no tool call to read the call's grammar from")
        if tok.decode([ids.tool_close]) != g.close_mark:
            raise SystemExit(f'the call closes with {g.close_mark!r} in the chat template, the stop token is {tok.decode([ids.tool_close])!r}')
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    # --resume: answers already written are kept and not run again. A restart to fix the live count lost every answer in flight but not these.
    kept = json.loads((out / 'records.json').read_text(encoding='utf-8')) if args.resume and (out / 'records.json').exists() else []
    have = {(r['id'], r['sample']) for r in kept}
    # the kept answers' token ids too: ids.jsonl was rewritten with this session's answers only, and the replay needs every one
    kept_ids = [line for line in (out / 'ids.jsonl').read_text(encoding='utf-8').splitlines()
                if line.strip() and (json.loads(line)['id'], json.loads(line)['sample']) in have] \
        if args.resume and (out / 'ids.jsonl').exists() else []
    rollouts = []
    for row in rows:
        # As text, then encoded: transformers 5 returns a dict from tokenize=True, and list() of it gave the keys as the prompt.
        system = [{'role': 'system', 'content': args.system}] if args.system else []
        text = tok.apply_chat_template(system + [{'role': 'user', 'content': prompt_text(row)}], tokenize=False, add_generation_prompt=True,
                                       enable_thinking=not args.no_think,
                                       tools=chat_tools(row, [getattr(args, 'python_tool', None) or PYTHON_TOOL] if args.native_tool else None))
        prompt = tok.encode(text, add_special_tokens=False)
        opened = text.rstrip().endswith('</think>') if args.no_think else text.rstrip().endswith('<think>')
        if not opened or not all(isinstance(t, int) for t in prompt):
            raise SystemExit('the chat template did not end as --no-think asks: ' + repr(text[-80:]))
        for k in range(args.samples):
            if (row['id'], k) in have:
                continue
            rollouts.append(Rollout(row, k, list(prompt), arm, ids, tok, seed_of(args.seed, row['id'], k), thinking=not args.no_think))
            rollouts[-1].cap = args.max_tokens
    if args.force_after and not args.execute:
        raise SystemExit('--force-after opens a block that only --execute runs')
    if not ids.same_lines:   # the stuck stop and the loop close both read them
        raise SystemExit(f'the line ends are {sorted(ids.lines)}, not the 198 and 271 the loop checks read')
    began = time.monotonic()
    kwargs, llm, kv = dict(server=args.server), None, None
    if not args.server:
        from vllm import LLM
        kwargs = dict(model=args.model, dtype='bfloat16', max_model_len=CONTEXT, gpu_memory_utilization=args.memory, enable_prefix_caching=True,
                      language_model_only=True, seed=args.seed)
        if args.logit_value:
            kwargs['logprobs_mode'] = 'raw_logprobs'   # the model's own log P of the wanted token, read before the bias is added
        try:
            llm = LLM(**kwargs)
        except TypeError:   # a vLLM with no text-only switch loads the vision tower too, which costs memory and changes nothing here
            kwargs.pop('language_model_only')
            llm = LLM(**kwargs)
        # Live answers past what the KV cache holds are run in turns and lose their prefix cache: every chunk reads its whole context again.
        # It stalled three runs (an L4 at 164 and 16 live, an A100 at 32 live on half the memory), so the count follows the cache here.
        kv = kv_tokens(llm)
    expect = args.max_tokens or args.expect_len
    if kv and args.live * expect > kv:
        fit = max(1, int(0.85 * kv / expect))
        print(f'--live {args.live} x {expect} tokens is past the KV cache ({kv} tokens): {fit} live', flush=True)
        args.live = fit
    (out / 'arm.json').write_text(json.dumps(dict(vars(args), kv_tokens=kv, sampling=SAMPLING, context=CONTEXT, load_seconds=round(time.monotonic() - began, 1),
                                                   llm={k: v for k, v in kwargs.items() if k != 'model'}, think_close=ids.think_close,
                                                   ends=sorted(ids.ends), lines=sorted(ids.lines), fences=len(ids.fence))), encoding='utf-8')
    import threading
    began = time.monotonic()
    written = [0, 0.]
    # progressive writing (tools/igc/run_writer.py, 2026-11-26): every write atomic; the finished answers' report, the signals so far
    # and each unfinished answer's text written every run_writer.SNAPSHOT_S seconds and on SIGTERM, under names of their own
    from tools.igc import run_writer
    wlock = threading.RLock()   # save() runs on the driver's threads, the snapshot on its own, the cut handler on the main thread
    live = dict(service=None, tail=None)

    def save(last=False):
        with wlock:
            done = [r for r in rollouts if r.finish]
            if len(done) == written[0] or (not last and time.monotonic() - written[1] < 30):
                return
            records = kept + [r.record(right) for r in done]
            if getattr(args, 'exact_score', False):
                add_exact(records, not args.no_think)
            run_writer.write_atomic(out / 'records.json', json.dumps(records, ensure_ascii=False))
            if args.ids:
                run_writer.write_atomic(out / 'ids.jsonl', ''.join(
                    [line + '\n' for line in kept_ids] +
                    [json.dumps(dict(id=r.row['id'], sample=r.sample, prompt_ids=r.prompt, out_ids=r.out, spans=r.spans)) + '\n'
                     for r in done]))
            # the count only after the files are written (the review of 2026-11-26, R15): a SIGTERM inside the writes re-enters
            # save(last=True) on the same thread (the lock is an RLock) and, seeing the count unchanged, writes them whole itself
            written[0], written[1] = len(done), time.monotonic()
            print(f'{len(done)}/{len(rollouts)} done, {sum(x["right"] for x in records)} right, {round(time.monotonic() - began)} s', flush=True)

    def report_body(records, extra_report):
        """report.json's body: the same function for the final report and the partial one, so the two never part in their keys."""
        return dict(rows=len(rows), samples=args.samples, answers=len(records), right=sum(r['right'] for r in records),
                    tokens=sum(r['tokens'] for r in records), seconds=round(time.monotonic() - began, 1),
                    runs=sum(r['runs'] for r in records), runs_by_model=sum(r['runs_by_model'] for r in records),
                    length=sum(r['finish'] == 'length' for r in records), **extra_report)

    def snapshot(cut=None):
        """The partial files (run_writer): what is finished, counted as the final report counts it, and what is in flight."""
        if live.get('ended'):   # report.json is written: nothing partial to add (a SIGTERM after the end)
            return
        save(last=True)
        # counted outside the lock, so a driver thread's save() is not held while the report is built; the writes take it
        service = live['service']
        records = kept + [r.record(right) for r in rollouts if r.finish]
        ch = service.stats() if service is not None else {}
        # stream_stats without the wait for each answer's worker: a snapshot must not add `stream sync late` to the final counts
        ss = service.stream_stats(sync=False) if service is not None and service.stream_factory is not None else {}
        extra_report = dict(channel=ch) if ch else {}
        if getattr(args, 'exact_score', False):
            from tools.igc.exact_score import summary
            add_exact(records, not args.no_think)
            extra_report['exact'] = summary([r['exact'] for r in records if 'exact' in r])
        from tools.igc.answer_class import summarize_classes
        from tools.igc.detect_report import run_report
        extra_report['by_class'] = summarize_classes(records)
        extra_report['detectors'] = run_report(arm, records, ch or None, ss or None, flags=vars(args))
        fly, waiting = run_writer.inflight_rows(rollouts, live['tail'])
        body = dict(report_body(records, extra_report), partial=True, in_flight=len(fly), waiting=waiting,
                    **(dict(cut=cut) if cut else {}))
        sig = [(r, service.signals_record(r)) for r in rollouts] if service is not None else []
        with wlock:
            if live.get('ended'):
                return
            run_writer.write_atomic(out / run_writer.PARTIAL_REPORT, json.dumps(body))
            run_writer.write_atomic(out / run_writer.INFLIGHT, ''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in fly))
            if any(rec for _, rec in sig):
                run_writer.write_atomic(out / run_writer.PARTIAL_SIGNALS, ''.join(
                    json.dumps(dict(id=r.row['id'], sample=r.sample, finished=bool(r.finish), **rec)) + '\n' for r, rec in sig if rec))
    run_writer.install_cut_handler(snapshot)
    snapshots = run_writer.Snapshotter(snapshot).start()
    channel_stats, stream_stats = {}, {}
    if args.server:   # llama-server on this PC's 5060 Ti: vLLM does not run on Windows
        # PB-41: a connect or a write of the request that failed before the server could take it is sent again (http_send); a failure
        # once the request is the server's is raised as before
        send = http_send(args.server)

        def post(body):
            return post_waiting(send, body)
        # `touch <out>/drain`: the answers in flight end, no new one starts, the run exits 3 without a report; --resume goes on
        flag = out / 'drain'
        flag.unlink(missing_ok=True)
        extra, service = None, None
        if args.channel:   # the token channel: the server's shim streams every token here, the planner answers at each trigger
            service, extra = open_channel(args, tok, ids)
            stream_service(args, service, ids, tok)
            live['service'] = service
            # the request in flight's tokens as the shim streamed them (one request can run tens of thousands of tokens)
            live['tail'] = lambda r: service.live_tail(r) if hasattr(service, 'live_tail') else None
        drive_http(post, tok, ids, rollouts, kernel_factory, live_most=args.live, on_round=save, drain=flag.exists, extra=extra)
        snapshots.stop()
        if service is not None:
            channel_stats.update(service.stats())
            sig_recs = [(r, service.signals_record(r)) for r in rollouts]   # the engine's signals (channel_signals.py), when any came
            if any(rec for _, rec in sig_recs):
                run_writer.write_atomic(out / 'signals.jsonl', ''.join(
                    json.dumps(dict(id=r.row['id'], sample=r.sample, **rec)) + '\n' for r, rec in sig_recs if rec))
            if service.stream_factory is not None:
                stream_stats.update(service.stream_stats())
            service.stop()
        if flag.exists() and not all(r.finish for r in rollouts):
            save(last=True)
            snapshot('drained')   # the partial files stay beside records.json: what was finished and what was in flight
            print(f'DRAINED: {sum(bool(r.finish) for r in rollouts)}/{len(rollouts)} answered; go on with --resume', flush=True)
            raise SystemExit(3)
    else:
        drive(llm, rollouts, kernel_factory, live_most=args.live, on_round=save)
        snapshots.stop()
    save(last=True)
    records = kept + [r.record(right) for r in rollouts]
    extra_report = dict(channel=channel_stats) if channel_stats else {}
    if getattr(args, 'exact_score', False):   # T14: the exact scorer's counts beside the rule's `right`, which it does not change
        from tools.igc.exact_score import summary
        add_exact(records, not args.no_think)
        extra_report['exact'] = summary([r['exact'] for r in records if 'exact' in r])
    from tools.igc.answer_class import summarize_classes   # I7: three classes of answer, never pooled
    from tools.igc.detect_report import run_report   # D5: every detector and put / steer mechanism of the arm, counted
    extra_report['by_class'] = summarize_classes(records)
    from tools.igc.answer_class import summarize_system   # 2026-11-26: the system's total; the classes stay a diagnostic
    extra_report['system'] = summarize_system(records)
    if getattr(arm, 'code_box', None):   # PY4: the box values by status, and every touch checked again against the box record
        from tools.igc import code_check
        extra_report['code_check'] = dict(box=code_check.summary(arm.code_box), touches=code_check.audit(records, arm.code_box))
    extra_report['detectors'] = run_report(arm, records, channel_stats or None, stream_stats or None, flags=vars(args))
    with wlock:   # a SIGTERM now waits for the finished report (the cut handler takes the same lock)
        run_writer.write_atomic(out / 'report.json', json.dumps(report_body(records, extra_report)))
        run_writer.clear_partials(out)   # the run ended: its folder holds what it held before progressive writing
        live['ended'] = True
    print('DONE', flush=True)


def math_train(args):
    """MATH's train split, levels picked, gold from the last \\boxed of the solution. A row whose id matches an evaluated row is left out:
    the ids are the hash of the problem (question_id), the same as standard_rows builds for the test rows."""
    from datasets import load_dataset
    from tools.igc.external_score import question_id
    from tools.igc.standard_score import last_boxed, normalize_math
    banned = set()
    for path in args.exclude:
        banned |= {json.loads(l)['id'] for l in Path(path).read_text(encoding='utf-8').splitlines() if l.strip()}
    levels = {f'Level {n}' for n in args.levels.split(',')}
    rows = []
    for subject in ('algebra', 'counting_and_probability', 'geometry', 'intermediate_algebra', 'number_theory', 'prealgebra', 'precalculus'):
        for r in load_dataset('EleutherAI/hendrycks_math', subject, split='train'):
            gold = last_boxed(r['solution'])
            rid = question_id('stdmath', r['problem'])
            if r['level'] in levels and gold and rid not in banned:
                rows.append(dict(id=rid, suite='stdmath', question=r['problem'], answer=normalize_math(gold), group=subject, level=r['level']))
    random.Random(args.seed).shuffle(rows)
    Path(args.out).write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows[:args.n]), encoding='utf-8')
    print('rows', min(args.n, len(rows)), 'of', len(rows), 'left out as evaluated', len(banned), flush=True)


def choose(records):
    """Per question, the trajectory it trains on: right, ended, no text of ours but the open and the close, and the shortest. A run whose result
    fitted is preferred, since that is the behaviour taught; a question answered before any block opened keeps its short tool-free answer, so the
    model also learns that an easy question needs no program (PRD R13)."""
    by = {}
    for r in records:
        kinds = {e['kind'] for e in r['events']} - set(TRAIN_KINDS) - set(MASK_KINDS) - {'model opened a block'}
        if r['right'] and r['finish'] == 'stop' and not kinds:
            by.setdefault(r['id'], []).append(r)
    chosen = {}
    for rid, rs in by.items():
        fitted = [r for r in rs if any(e.get('fits') for e in r['events'])]
        plain = [r for r in rs if not r['runs']]
        pick = fitted or plain
        if pick:
            chosen[rid] = min(pick, key=lambda r: r['tokens'] + r['injected'])
    return chosen


def keep(args):
    records, traj = [], {}
    for d in args.dirs:
        records += json.loads((Path(d) / 'records.json').read_text(encoding='utf-8'))
        for l in (Path(d) / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
            t = json.loads(l)
            traj[(t['id'], t['sample'])] = t
    chosen = choose(records)
    n = long = 0
    with open(args.out, 'w', encoding='utf-8') as f:
        for rid, r in chosen.items():
            t = traj[(rid, r['sample'])]
            if len(t['prompt_ids']) + len(t['out_ids']) > args.max_len:
                long += 1
                continue
            f.write(json.dumps(dict(id=rid, sample=r['sample'], prompt_ids=t['prompt_ids'], out_ids=t['out_ids'],
                                    mask=[s[:2] for s in t['spans'] if s[2] in MASK_KINDS], runs=r['runs'])) + '\n')
            n += 1
    print(f'questions {len({r["id"] for r in records})}, kept {n} ({sum(c["runs"] > 0 for c in chosen.values())} with a fitting run), '
          f'over {args.max_len} tokens {long}', flush=True)


def parser():
    """tir4b's command line (run, math-train, keep)."""
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--model', required=True)
    r.add_argument('--rows', required=True)
    r.add_argument('--out', required=True)
    r.add_argument('--samples', type=int, default=1)
    r.add_argument('--seed', type=int, default=1)
    r.add_argument('--limit', type=int, default=0)
    r.add_argument('--offset', type=int, default=0)
    r.add_argument('--max-tokens', type=int, default=0)   # 0: the whole context, as every evaluated arm runs
    r.add_argument('--force-after', type=int, default=0)
    r.add_argument('--execute', action='store_true')
    r.add_argument('--close-fit', action='store_true')
    r.add_argument('--loop-close', action='store_true')
    r.add_argument('--verified-close', action='store_true', help='test only (developer, 2026-11-24): when the answer close cuts a loop '
                   'and the question is one fixed computation, the box holds the value the model itself wrote that equals the '
                   'computation, in its own spelling; counted apart as answers whose box software chose')
    r.add_argument('--exact-answer', action='store_true', help="when the question states one computation, the answer's box holds its exact "
                   'value: the answer-close cue ends with it, and a rounded, cut or integer-part box of it is rewritten')
    r.add_argument('--approx-put', action='store_true', help='after `X \\approx` (or `≈`) where X is arithmetic, put X to 10 significant '
                   'digits: a true approximation under every reading (round 9 P11)')
    r.add_argument('--answer-rewind', type=int, default=0, help='a loop in the answer is cut out whole and resampled with another seed, up to N '
                   'times, before the final-answer cue (round 9 P12; forced extraction fails, arXiv 2604.06613)')
    r.add_argument('--question-quote', action='store_true', help="when the model's copy of the question's expression reads to another value, "
                   "or a thinking loop is closed, the question's own words are put back once (round 9 P4, P5; RE2, arXiv 2309.06275)")
    r.add_argument('--verify-gate', action='store_true', help='when the question asks for all solutions of an equation it gives, the first '
                   'close of the thinking opens a program that checks each candidate in the original equation (round 9 P8; needs --execute)')
    r.add_argument('--letter-count', action='store_true', help='when the question asks about the letters of a string it writes out, the '
                   'string\'s letter counts are put at the start (round 9 P7)')
    r.add_argument('--search-bound', action='store_true', help='a trial division of N gone past sqrt(N) is over: its result is put, '
                   'exact (`$12301$ is prime.`), then the phase closes (loop plan, 2026-11-15)')
    r.add_argument('--loop-value', action='store_true', help="before a loop is closed, put the question's own computation, exact")
    r.add_argument('--shape-cap', type=int, default=0, help='a cycle of this many rounds, every number read as one token, is a loop even '
                                                            'when each round is new (#307: 1024; right answers reached 805 at most)')
    r.add_argument('--cover-cap', type=int, default=0, help='a window of this many tokens (numbers read as one) in which 97 %% repeat a 12-gram '
                                                            'of the last 2,048 is a loop, odd rounds or not (#307: 32768; right answers 0.92 at most)')
    r.add_argument('--early-cycle', action='store_true', help='the thinking is also read, every request, for an exact cycle of 6 rounds '
                                                              '(3 past 512 tokens) spanning 500+ tokens (#307 detector replay V7)')
    r.add_argument('--turn-anchor', action='store_true', help='PY4f-tc: the answer-turn loop reads (repeat, line-back, caps) and the '
                   'floors of --answer-rewind / --answer-close start where the phase last became `answer`, not after the last `</think>` '
                   '(a reply that writes `</think>` each round no longer restarts them); off by default')
    r.add_argument('--answer-close', action='store_true', help='a loop in the answer (thinking closed) gets the final-answer cue and one value, not `stuck`')
    r.add_argument('--close-repeat', type=int, default=0)
    r.add_argument('--inline-calc', action='store_true')
    r.add_argument('--whole-plain', action='store_true', help="--whole-hint asking for one plain expression in the question's order, not LaTeX")
    r.add_argument('--check-hand', action='store_true', help='check every hand value at the end of its line; a wrong one gets a correction (CORRECTION: outside every arm '
                   'since 2026-11-26, the rule of voice; superseded by --wrong-path check; kept for old replays)')
    r.add_argument('--whole-hint', action='store_true', help='open the reply asking for the whole step as one expression, computed whole')
    r.add_argument('--inline-plain', action='store_true', help="the value alone, as Qwenputer prints it, without the engine's ' (exact)'")
    r.add_argument('--native-tool', action='store_true', help="offer a python tool in Qwen3.5's own tool format and answer its calls")
    r.add_argument('--hint-calc', action='store_true', help="CoRT's hint where a tedious hand calculation begins, and its trust line after a run")
    r.add_argument('--trust-line', choices=('cort', 'none', 'positive'), default='cort',
                   help="the line after a hinted program that printed: CoRT's \"We don't need to doubt...\" (default, as before), none, or ATTC's positive sentence")
    r.add_argument('--logit-value', type=float, default=0.0,
                   help="MIP's logit override, soft: at an `=` the value is not put in; the model writes it, and the logit of software's next token is raised by this much (vLLM)")
    r.add_argument('--suppress-recheck', type=int, default=0,
                   help="for this many steps after a value software gave (inline or logit), the logits of the re-check words (wait, hmm, verify, check, double, again...) are lowered by 30 (vLLM)")
    r.add_argument('--channel', action='store_true',
                   help='values reach the model through the token channel: the llama-server shim (build-w4a8-mip, MIP_CHANNEL=host:port) '
                        'streams every token to a MIP service in this process, which steers each value it computes in the thinking '
                        '(docs/plans/2026-11-12-mip-token-channel-design.md); no stop at `=` or `\\approx`')
    r.add_argument('--channel-port', type=int, default=8095, help='the MIP service port the server reaches (its MIP_CHANNEL)')
    r.add_argument('--channel-tag', default='', help='a harness flag: each request\'s mip_id begins `TAG/`, so several runs can share one '
                   'server through tools/igc/channel_mux.py, which routes each request to its run\'s service by the tag (Colab session 3, '
                   'the arms run concurrently, 2026-11-27); empty (the default): the mip_id of before')
    r.add_argument('--long-value', action='store_true', help='an exact value too long to be a step (a decimal to a power) is put cut to 10 '
                   'significant digits with `...`, where it was refused at `=` (P11); off, the arm puts what round 9 put')
    r.add_argument('--factor-fact', action='store_true', help='on a trial-division loop (>= 5 divisors, >= 4 primes, >= 3 non-divisors of N '
                   'in [100, 10**15]), state its true primality/factorization (and paired gcd if present) in the thinking')
    r.add_argument('--loop-trim', action='store_true', help='before injecting </think> at a thinking loop close, trim duplicate repeating rounds '
                   'past the first round (loop_start) so the loop does not spill into the final answer')
    r.add_argument('--relation-put', action='store_true', help='under --channel: after `\\equiv` (the residue modulo the one modulus '
                   'named nearby), an arrow, or `is`/`equals`/`gives`/`makes`/`yields`/`becomes` right after an exact expression, a number '
                   'the model writes is software\'s value; a word is left free (soft plan, tools/igc/relation_put.py)')
    r.add_argument('--loop-block', action='store_true', help='the loop moment of --sandbox-open force alone (merged 2026-11-26: one act, '
                   'one code path; --sandbox-open force also opens at a loop). Under --channel with --execute: at a thinking loop, the loop is cut and '
                   'the fence of a python block is steered where it began; no words are put with it (the Sandbox, token channel phase 4; '
                   'runs model code: the VM only, the developer decides on its use)')
    r.add_argument('--glued-equals', action='store_true', help='under --channel: the `=` reader is also asked after a token that ends in '
                   '`=` with more before it (`)=`, `}=`, `|=`), not only after `=` and ` =`; a registration, no new reader')
    r.add_argument('--stream-detect', action='store_true', help='under --channel: the loop detectors also read every token in the MIP '
                   'service (tools/igc/stream_detect.py: early_cycle, the repeat check, line_back); counted only, the driver acts as before')
    r.add_argument('--stream-act', action='store_true', help='with --stream-detect: a stream detector\'s finding is acted on by the driver '
                   'at the end of the request (cut back to the line end, the loop handled as on_loop), through the conflict rule (S9)')
    r.add_argument('--unified-detect', action='store_true', help='with --stream-detect: UnifiedDetector read-only at every `=` of the '
                   'thinking (its exact gate against the arm\'s `=` reader; its latent signals counted absent); never acts (D6)')
    r.add_argument('--loop-onset', action='store_true', help='with --stream-detect: the detectors of the loop detection study, count-only '
                   '(tools/igc/loop_onset.py: no_new_fact, recheck_true, algorithm_end, token_run); never act, read in the run report')
    r.add_argument('--closed-equation', action='store_true', help='with --stream-detect: at a line end of the thinking, a closed '
                   'equation (`N = d x q + r`, `N / d = q rem r`, a factor pair, a factorization) false under every reading, with one '
                   'number that makes it true and a slip that changes what follows, is stepped back to that number and the right one '
                   'steered (D8 + D2; tools/igc/stream_readers.py); every false line counted')
    r.add_argument('--algorithm-track', action='store_true', help='with --stream-detect: the algorithm tracker fed every line of the '
                   'thinking; a trial division\'s fact (the factorization of N, the question\'s gcd) steered once in --factor-fact\'s '
                   'form, and the next number of a Euclid or long-division step steered (soft) after its operator (S6, L5)')
    r.add_argument('--sandbox-gate', action='store_true', help='with --stream-detect: the Sandbox gate reads every line of the '
                   'thinking and records where software\'s verifier, executor or enumerator would open (and where a block would pay, '
                   'the profile option); count only, never acts (G8; tools/igc/sandbox_gate.py)')
    r.add_argument('--repetend', action='store_true', help='under --channel with --inline-calc: where `p/q =` gets a cut decimal, the '
                   'plan also allows the repeating notations of p/q (overline, parentheses, dots), within repeating_decimal\'s bound (I2)')
    r.add_argument('--two-evaluators', nargs='?', const='lenient', default=None, choices=('lenient', 'strict'),
                   help='every value MIP puts or steers is also computed by a second evaluator written apart '
                   '(tools/igc/second_eval.py) and used only where the two agree (I9). Lenient (the bare flag): refused only on a '
                   'real disagreement; `strict`: also refused where the second evaluator does not read the notation')
    r.add_argument('--steer-needed', action='store_true', help='under --channel, with a shim that sends the distribution (S1): a value '
                   'plan whose first token is already the model\'s top token leaves that step to the model (soft), the rest held (S3)')
    r.add_argument('--closing-line', action='store_true', help='under --channel with --loop-close: at a thinking loop close, a question that '
                   'is one fixed computation gets `expr = value` (the fixed-question line) steered as the last line of the thinking, '
                   'then the close; refused (plain close) when there is none or two readings disagree; the model writes the answer (I6)')
    r.add_argument('--system-route', action='store_true', help='with --stream-detect (the developer 2026-11-26, "what software can do '
                   'at once, software does"): (a) a fixed computation read exactly is answered by software at once, no thinking; (b) a '
                   'candidate verified exactly and whole is written as the final answer as the model wrote it; (c) a final answer proved '
                   'false goes back to the thinking with its fact, at most ROUTE_RETURNS times')
    r.add_argument('--verified-candidate-close', action='store_true', help='with --stream-detect (B, the developer 2026-11-26): a '
                   'candidate the model states in the thinking (a box, `the answer is v`, `x = v`) that the exact candidate check '
                   '(tools/igc/candidate_check.py) judges true and the whole answer closes the thinking; the model answers itself')
    r.add_argument('--wrong-path', default=None, choices=('silent', 'check', 'fact', 'sentence'), help='with --stream-detect (C, the developer '
                   '2026-11-26): a stated candidate or a closed-equation line proved false is stepped back on, in the thinking only: '
                   'silent (its first tokens lowered for one step), fact (the fact line: the failing condition with both values), '
                   'sentence (the fact and a fixed sentence in software\'s voice: a comparison arm); check (the General Style\'s '
                   'candidate, 2026-11-26: the opening of a check in the model\'s own manner and the failing side computed, the model '
                   'concludes; the false value asserted again is lowered as silent)')
    r.add_argument('--sandbox-open', default=None, choices=('bias', 'force'), help='with --stream-detect and --execute (A, the '
                   'developer 2026-11-26): where the Sandbox gate reads that a block would pay, the fence tokens get +ln(H/C) for one '
                   'step (bias) or the fence alone is steered (force); the run\'s output comes back through the channel')
    r.add_argument('--first-person-python', default=None, choices=('start', 'onset', 'loop'),
                   help='with --channel and --execute (PY6b, developer 2026-12-07): first-person voice steering in the thinking '
                   'to open a Python block naturally (start: at the start of thinking; onset: when loop_onset fires, needs --stream-detect; '
                   'loop: on 3 consecutive non-blank manual-trace lines, needs --stream-detect); run output returns through the channel')
    r.add_argument('--search-steer', default=None, choices=('dk1', 'oracle', 'none'), help='with --channel --stream-detect (MIP-Search, '
                   "ruling 12 of 2026-12-02; tools/igc/search_steer.py): at the first name the thinking proposes (SE1's rule), when "
                   "its first token reads past SE1's frozen threshold, step back to the start of its line, retrieve from the question "
                   "alone (dk1: DK1's store, --search-store; oracle: a fact line by row id, --search-oracle; none: the step back alone), "
                   "and steer the top atom's sentence into the thinking as a line of the model's own (an atom that breaks the rule "
                   "of voice is declined). Never a close or a write; once an answer. It reads the engine's tokprob signal: without tokprob "
                   "the flag does nothing (no mark, no step back, no steer). The prompt is control's: no tool line is added")
    r.add_argument('--call-skeleton', action='store_true', help='with --channel (MIP-Tools TL6 = MIP-Syntax SY2, 2026-12-02; '
                   'tools/igc/call_skeleton.py): when a call opens in the thinking, software forces its fixed parts from the template\'s '
                   'call grammar and the row\'s schemas (the open, the name when one tool, each required key\'s wrapper in order, a value '
                   'the schema fixes, the end); the model writes the values; recorded per call: tokens forced, tokens the model decoded')
    r.add_argument('--syntax-count', action='store_true', help='SY4 v0, count only (tools/igc/syntax_guard.py): every block of an '
                   'answer (a tool call, a ```json or ```python fence) read in its language; the record names the first token where '
                   'each left it (llguidance on the token ids for calls and JSON, the stdlib for Python); acts on nothing')
    r.add_argument('--syntax-soft', action='store_true', help='with --channel --stream-detect (SY5 v1, 2026-12-02): at each step '
                   'of a block in the thinking (a tool call; a python fence when --execute), the model\'s own candidates that break its '
                   'language are banned for that step (matcher and independent re-check agreeing); none fits: nothing forced, the block '
                   'plan ends (declined). Needs a shim with the cap `block` and probabilities (the fake\'s --block; not in the C++ patch yet)')
    r.add_argument('--tool-open', default=None, choices=('bias', 'force'), help='with --channel --stream-detect (MIP-Tools TL4, F1; '
                   'tools/igc/tool_steer.py): on a row with tools, where the thinking is about to state a value (a number after `=` or '
                   '`is`) for a quantity a listed tool returns (lookup: one register name the question writes and one field; calc: an '
                   'expression it takes) that no call returned yet, step back to the line start and open the call there with its '
                   "opening token alone, read from the chat template: force (steered), or bias (+ln(p_top/p_open) for one step, from "
                   "the engine's tokprob at that step; without tokprob the bias form is off). Once per quantity; no sentence")
    r.add_argument('--tool-repeat-ban', nargs='?', const='step', default=None, choices=('step', 'rest'),
                   help="(MIP-Tools, TL3's livelock, 2026-12-03): on a row with tools, a call that repeats an earlier call of the "
                   'answer exactly (tool and arguments) and got the same reply arms it. step (the bare flag; L18, ruled 2026-11-26: a '
                   'one-step ban of the token that starts another round of an exact cycle): the next time the model opens a call (the '
                   "opening token, read from the chat template), that token is handed back and the step drawn again with it at logit "
                   f'bias {REPEAT_BAN_BIAS:g}, one token; then nothing is banned (a different call, or the same, may follow; each '
                   'further exact repeat arms one step again). rest: the opening token banned for the rest of the answer from the first '
                   'exact repeat. No text is put. Off by default. Acts mostly after </think> (ruling 2026-11-29: nothing is steered '
                   'there): a ban, not a steer, measured as its own arm')
    r.add_argument('--tool-trust', action='store_true', help='with --channel (MIP-Tools TL5, F2, ruling 3): where the thinking restates a '
                   "quantity a tool returned exactly (calc's value, lookup's integer field) before a number (`=` or `is`), the result is "
                   'steered there as a value, in any thinking section (the first, or one the template reopened after the tool turn; never '
                   'the final answer) (raised when the model has it, else inserted and forced; soft: a word stays the '
                   "model's). Each value checked again from the call's arguments in the record. Never a close or a write")
    r.add_argument('--search-store', default=None, help="--search-steer dk1: the folder of DK1's built store (tools/dk1/store.py)")
    r.add_argument('--search-oracle', default=None, help='--search-steer oracle: JSON lines {id, fact, source_url?, char_span?} '
                   "(SE3's fork test; kept outside the repository)")
    r.add_argument('--search-form', default=None, choices=('fact_line', 'passage', 'subject_relation'),
                   help="--search-steer: SE5's extraction form, steered as one line (default fact_line: the top atom's sentence; "
                        "passage: the article's paragraph around it, read from --search-dump; subject_relation: the article's "
                        "sentences that name its subject, ranked by BM25 on the question, read from --search-store), each through the "
                        'same voice filter (tools/igc/search_steer.py, FORMS)')
    r.add_argument('--search-dump', default=None, help='--search-form passage: the folder of the dump parquet files DK1 was built from')
    r.add_argument('--search-feature', default=None, choices=('p', 'margin', 'h', 'out64'), help='--search-steer: the SE1 feature '
                   'read at the name (default out64, the highest tune-side Youden J of SE1; each with its frozen threshold from '
                   'scripts/pc/se1_detect.FROZEN; out64 needs tokprob k 64)')
    r.add_argument('--code-check', action='store_true', help='with --channel --stream-detect (modules plan PY4 (a), '
                   'tools/igc/code_check.py): a code_output question\'s program runs in the box once; an output the thinking states '
                   '(`f(<input>) == v`, `the output is v`) equal to the box value closes the thinking (the trust gate\'s form program '
                   'output, trusted since the developer moved it on 2026-12-02), one that differs is stepped back on and the box value steered; '
                   'one act an answer')
    r.add_argument('--code-steer', action='store_true', help='with --channel --stream-detect (PY4 (b)): every stated output that '
                   'differs from the box value is stepped back on and the box value steered (kind `code output`); never a close')
    r.add_argument('--code-steer-close', action='store_true', help='with --code-steer (PY4 (b) V1, ruling 13): the step back\'s plan '
                   'carries the rest of the model\'s own line after the stated value, so the steered line reads whole; that line, read '
                   'equal to the box value, closes the thinking through the trust gate (form program output), as --code-check closes')
    r.add_argument('--code-raise', action='store_true', help='with --channel --stream-detect (PY4 (b) V2, ruling 13): where the line '
                   'being written opens the call\'s output slot (`f(<input>) ==`, `the output is`), the box value\'s tokens are raised '
                   'among the model\'s own candidates before anything is written (kind `code raise`, mode raise: never inserted)')
    r.add_argument('--code-repeat', action='store_true', help='with --code-steer (PY4 (b) V3, ruling 13): a value proved false and '
                   'restated is stepped back on again (at most MAX_ACTS step backs an answer), and at each later output slot the box '
                   'value is steered softly with the first tokens of a value proved false lowered (kind `code suppress`)')
    r.add_argument('--code-return', action='store_true', help='PY4d (ruling 13): a final answer of a code_output row whose value the '
                   'box proves false (the set\'s own scorer, `==`) is sent back to the thinking with the false side as its fact '
                   '(`f(<input>) != <stated>.`, never the box value; the trust gate\'s return on the form program output), at most '
                   'ROUTE_RETURNS times; no stream needed')
    r.add_argument('--code-ban', action='store_true', help='PY4e (ruling 15): after </think>, where the reply writes the answer value '
                   '(after ==, returns, \\boxed{, [ANSWER], a fence), the tokens that would spell a value the box proved false (stated '
                   'in the thinking, stepped back on, or sent back by --code-return) are banned through the request\'s logit_bias, '
                   'never a spelling of the box value; nothing is forced or inserted; no stream needed')
    r.add_argument('--code-ban-read', action='store_true', help='PY4f (ruling 15): --code-ban with its membership test the scorer\'s '
                   'own reading (code_check.reach: ast.literal_eval\'s grammar and the set\'s ==) in place of the list of spellings: a '
                   'token is banned when the slot\'s text after it can still read as a value proved false and can no longer read as '
                   'the box value (proved; a form not decided counts as open); a tuple without its parentheses, 5.0 for 5, joined '
                   'strings are reached; nothing is forced or inserted; no stream needed')
    r.add_argument('--code-answer', action='store_true', help='PY4 (c): a code_output question with a usable box value is answered by '
                   'software at once in the set\'s form (class written by software, software_computation; the trust gate\'s '
                   'answer_now on the form program output)')
    r.add_argument('--block-parse', action='store_true', help='with --channel --stream-detect (PY8): a ```python block closed in the '
                   'thinking is parsed by ast.parse (nothing runs) and counted; acts on nothing')
    r.add_argument('--suppress-wrong', action='store_true', help='under --channel: at an `=` the echo guard leaves to the model, a number '
                   'the model writes must be the value (soft plan); nothing is forced')
    r.add_argument('--question-line', action='store_true', help='a question that is one computation gets `expr = value` at the start '
                   'of the thinking: put as text, or steered through --channel (a fixed computation is computed by software, 2026-11-12)')
    r.add_argument('--question-work', action='store_true', help='after the question line, its working: every operation of the '
                   'expression in evaluation order as `a op b = c`, and an integer division\'s gcd, reduced terms and (for the whole '
                   'expression) quotient with remainder; computed by software, equations only (tools/igc/question_work.py); text only')
    r.add_argument('--question-close', action='store_true', help='the thinking is closed right after the question line (and its '
                   'working): a fixed computation is software\'s, the model writes the final answer (2026-11-15); counted apart')
    r.add_argument('--steer-close', action='store_true', help='under --channel, after the fixed-question line: `</think>` raised at a '
                   'line end of the thinking when it is among the model\'s candidates (2026-11-15); never forced')
    r.add_argument('--think-only', action='store_true',
                   help='values only in the thinking, none in the answer (the General Style from 2026-11-12)')
    r.add_argument('--no-digit-join', action='store_true',
                   help="after a put that ends in a digit, the model's next token cannot start with one, so it cannot run the number on (#307: "
                        "80 of 19,990 puts were joined into another number, `-5` then `75`) (vLLM)")
    r.add_argument('--guard-progress', action='store_true',
                   help="the bench's counting check lets a tail whose rounds are nearly all new go on (trial division, a search), and stops only "
                        "rounds that come back (#307: 3 of 38 `stuck` rows were still moving)")
    r.add_argument('--loop-hint', action='store_true', help='a loop in the thinking is cut to one round and a program opens to test the idea')
    r.add_argument('--server', default='', help='a llama-server URL (127.0.0.1) to run on in place of vLLM: this PC, on Windows')
    r.add_argument('--question-value', action='store_true', help='the whole value is the computation the question states, read by software')
    r.add_argument('--hand-off', action='store_true', help='a line that only restates a value software gave is cut, and the model is led to its answer')
    r.add_argument('--mathbackend', action='store_true', help='extend --inline-calc with the exact bridge (unified_detect.expression_before_exact): mathbackend calls, roots kept as roots, exact trig and logs, sums and products over a range, a^b mod m, lowest terms')
    r.add_argument('--inline-style', default='general', choices=sorted(INLINE_STYLES),
                   help="how a value is written where the model's `=` may mean something else (mod m, a long division, a decimal text): "
                        "general (default, true under every reading) or a model's measured profile (#306)")
    r.add_argument('--candidate-close', action='store_true', help='close thinking on a reflection starter only when CandidateAnswerTracker confirms the answer across independent methods (never on same-assumption repeats)')
    r.add_argument('--box', action='store_true', help="blocks run in the OS isolation box (AppContainer) on this PC: D1, the developer's call")
    r.add_argument('--no-think', action='store_true', help='enable_thinking=False: the reply is the answer, as Qwenputer measures arithmetic')
    r.add_argument('--exact-score', action='store_true',
                   help="T14: each record gains `exact` (the exact scorer's three-valued verdict, sub-verdict and the four scores) beside the "
                        "rule's `right`, which is not changed; report.json gains the counts. Off by default")
    r.add_argument('--greedy', action='store_true', help='temperature 0, for a protocol that publishes greedy numbers (Qwenputer)')
    r.add_argument('--system', default='', help='a system turn before the question (with --native-tool it follows the tool list)')
    r.add_argument('--write-convention', nargs='?', const='think', default=None, choices=('think', 'system'),
                   help='the writing convention MIP reads (a relation per line in LaTeX, `Let $x$ = ...`, a result as `$x = v$`): '
                        '`think` (the bare flag) steers one first-person sentence of it at the start of the thinking (through the '
                        'channel under --channel, else written there); `system` puts it as a system line (the comparison arm). Off by '
                        'default; refused with --system and --sandbox-available')
    r.add_argument('--sandbox-available', default=None, choices=('fence', 'tool'),
                   help='the Sandbox made available, never forced, no hint: `tool` offers python in Qwen3.5\'s tool format with a '
                        'one-sentence description; `fence` says in the system turn that a ```python block runs (needs --execute). Off by '
                        'default; refused with --force-after, --hint-calc, --loop-hint, --loop-block, --verify-gate, --close-fit, '
                        '--close-repeat and --system (docs/plans/2026-11-26-reasoning-guidance-lines.md)')
    r.add_argument('--ids', action='store_true')
    r.add_argument('--memory', type=float, default=0.9)
    r.add_argument('--live', type=int, default=256)
    r.add_argument('--resume', action='store_true')
    r.add_argument('--expect-len', type=int, default=24000)   # tokens one live answer may reach, for the KV fit; a capped run uses its cap
    m = sub.add_parser('math-train')
    m.add_argument('out')
    m.add_argument('--n', type=int, required=True)
    m.add_argument('--levels', default='3,4,5')
    m.add_argument('--seed', type=int, default=1)
    m.add_argument('--exclude', nargs='*', default=[])
    k = sub.add_parser('keep')
    k.add_argument('dirs', nargs='+')
    k.add_argument('--out', required=True)
    k.add_argument('--max-len', type=int, default=32768)
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    {'run': run, 'math-train': math_train, 'keep': keep}[args.cmd](args)


if __name__ == '__main__':
    sys.exit(main())
