"""Rows and scorers of the suites that are not mathematics, shared by MIP-Search, MIP-Tools, MIP-Syntax and the Python mini-sandbox
(master plan, in hand from 2026-12-01, item 1). Nothing here runs a program: a literal is read by `ast.literal_eval`, a block by
`ast.parse` or `json.loads`, a tool call by its tags.

A row (one JSON object per line, read by tir4b's `--rows` through `load_rows`):
    id        the question's id
    suite     kqa | code_output | parse_json | parse_python | tool_call
    question  the text the model is asked (or `prompt`; tir4b's `prompt_text` takes either and adds nothing to it)
    answer    the gold (or `gold` / `aliases`, moved into `answer`, which every record and the API reader read):
              kqa           a list of aliases (one string is a list of one)
              code_output   a Python literal's source text (CRUXEval's `output` column), read by `ast.literal_eval`;
                            scored by Python `==` as CRUXEval's own assert (`cruxeval_equal`), type-strict only as a diagnostic
              parse_json, parse_python   none needed (the score is whether the block parses)
              tool_call     a list of calls {name, arguments} in the order expected (one call alone is a list of one; [] = no call)
    tools     optional: tool schemas the chat template renders in the system turn, beside any tool the arm offers

The reply is the text after the last `</think>` (as `answer_check.reply_of` and `standard_score.reply`): a thinking that never closed
gave no answer, and every suite scores it wrong."""
import ast
import json
import re
import string
import unicodedata
from pathlib import Path

from tools.igc.standard_score import _boxes, reply

SUITES = ('kqa', 'code_output', 'parse_json', 'parse_python', 'tool_call')
PARSE_SUITES = ('parse_json', 'parse_python')   # scored by a parser alone: exact, no gold value for a reader to compare


def answered(text):
    return '</think>' in text


# --- rows ----------------------------------------------------------------------------------------------------------------------------

def suite_row(row):
    """A row of these suites checked and given its gold in `answer`; a row of any other suite is returned as it is (the same object),
    so the mathematics rows go through tir4b untouched. A bad row raises ValueError with its id, before any answer is generated."""
    if row.get('suite') not in SUITES:
        return row
    rid, suite = row.get('id'), row['suite']
    if rid is None:
        raise ValueError(f'a {suite} row has no id')
    if not isinstance(row.get('question') or row.get('prompt'), str):
        raise ValueError(f'{rid}: no question or prompt')
    row = dict(row)
    if not row.get('question'):   # tir4b's checks read `question` directly; prompt_text gives the same text either way
        row['question'] = row['prompt']
    for name in ('gold', 'aliases'):
        if 'answer' not in row and name in row:
            row['answer'] = row.pop(name)
    gold = row.get('answer')
    if suite == 'kqa':
        gold = [gold] if isinstance(gold, str) else gold
        if not isinstance(gold, list) or not gold or not all(isinstance(a, str) for a in gold) \
                or not any(normalize_answer(a) for a in gold):
            raise ValueError(f'{rid}: kqa needs a list of aliases, one at least not empty once normalised')
    elif suite == 'code_output':
        if not isinstance(gold, str) or literal(gold) is None and gold.strip() != 'None':
            raise ValueError(f'{rid}: code_output needs a Python literal as its gold')
    elif suite == 'tool_call':
        gold = [gold] if isinstance(gold, dict) else gold
        if not isinstance(gold, list) or not all(isinstance(c, dict) and isinstance(c.get('name'), str)
                                                 and isinstance(c.get('arguments', {}), dict) for c in gold):
            raise ValueError(f'{rid}: tool_call needs a list of calls {{name, arguments}}')
        gold = [dict(name=c['name'], arguments=c.get('arguments', {})) for c in gold]
    row['answer'] = gold
    tools = row.get('tools')
    if tools is not None and not (isinstance(tools, list) and all(isinstance(t, dict) for t in tools)):
        raise ValueError(f'{rid}: tools must be a list of tool schemas')
    return row


def load_rows(path):
    """tir4b's rows file: one JSON object per line, blank lines skipped, each through `suite_row`."""
    return [suite_row(json.loads(line)) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]


def chat_tools(row, offered):
    """The `tools` the chat template renders for a row: what the arm offers (`offered`, None for none), then the row's own. A row with
    no `tools` gets `offered` itself, so every arm's prompt stays what it was."""
    if not row.get('tools'):
        return offered
    return list(offered or []) + list(row['tools'])


# --- kqa -----------------------------------------------------------------------------------------------------------------------------

ARTICLES = re.compile(r'\b(a|an|the)\b')


def normalize_answer(text):
    """SQuAD v1.1's `normalize_answer` (its official evaluate script, also PopQA's and TriviaQA's): lower case, punctuation removed,
    the articles a / an / the removed, whitespace joined. Two steps added for text that is not ASCII, fixed before any row was read:
    NFKC first (full-width and compatibility forms read as their plain letters) and casefold for lower; punctuation is every
    character of Unicode category P* as well as ASCII `string.punctuation` (curly quotes, dashes, guillemets). Accents are kept:
    no transliteration, so `Sao` is not `São`."""
    text = unicodedata.normalize('NFKC', text).casefold()
    text = ''.join(c for c in text if c not in string.punctuation and not unicodedata.category(c).startswith('P'))
    return ' '.join(ARTICLES.sub(' ', text).split())


def final_line(text):
    lines = [line.strip() for line in reply(text).splitlines() if line.strip()]
    return lines[-1] if lines else ''


LATEX_WRAPPER = re.compile(r'\\(?:boxed|text|textbf|textit|mathrm|mathbf)\s*\{')


def kqa_right(text, aliases):
    """Right when a gold alias, normalised, occurs in the normalised final line of the reply on word boundaries (a run of whole
    words: PopQA's short aliases such as `pol` must not match inside another word). The rule of the Search plan, 1.3. A reply that
    hedges between two values is left to the API reader."""
    if not answered(text):
        return False
    # A LaTeX wrapper's name is markup, not a word of the answer: `\boxed{Paris}` reads `Paris`, not `boxedparis`.
    words = normalize_answer(LATEX_WRAPPER.sub(' ', final_line(text))).split()
    for alias in aliases:
        want = normalize_answer(alias).split()
        if want and any(words[i:i + len(want)] == want for i in range(len(words) - len(want) + 1)):
            return True
    return False


# --- blocks --------------------------------------------------------------------------------------------------------------------------

FENCE = re.compile(r'```')
BLOCK = re.compile(r'```[ \t]*([^\n`]*)\n(.*?)```', re.S)


def blocks(text):
    """The closed fenced blocks of a reply as (language tag, body), and whether a fence opened after the last of them stays open."""
    found = [(m.group(1).strip().lower(), m.group(2)) for m in BLOCK.finditer(text)]
    tail = text[list(BLOCK.finditer(text))[-1].end():] if found else text
    return found, bool(FENCE.search(tail))


def the_block(text, tags):
    """The block a parse suite scores: the last closed fenced block whose tag is one of `tags` (or no tag); None when the reply's last
    fence was opened and never closed. With no fence anywhere in the reply, the whole reply is the block."""
    body = reply(text)
    found, unclosed = blocks(body)
    if unclosed:
        return None
    if not found:
        return None if '```' in body else body.strip()
    bodies = [b for tag, b in found if tag in tags or tag == '']
    return bodies[-1] if bodies else None


def _no_constant(name):
    raise ValueError(name)


def parses_json(block):
    """`json.loads`, with NaN and Infinity refused: Python's reader accepts them, RFC 8259 does not."""
    try:
        json.loads(block, parse_constant=_no_constant)
        return True
    except (ValueError, RecursionError):
        return False


def parses_python(block):
    """`ast.parse` only: the program is compiled to a tree, never run. A null byte raises ValueError, a deep nest RecursionError
    (or MemoryError on older Pythons)."""
    try:
        ast.parse(block)
        return True
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return False


def parse_json_right(text):
    block = the_block(text, ('json',)) if answered(text) else None
    return block is not None and parses_json(block)


def parse_python_right(text):
    block = the_block(text, ('python', 'py', 'python3')) if answered(text) else None
    return block is not None and parses_python(block)


# --- code_output ---------------------------------------------------------------------------------------------------------------------

def literal(source):
    """A Python literal read by `ast.literal_eval` (never eval or exec), or None; surrounding single backticks are dropped. A literal
    `None` reads as None too; `_value` keeps the two apart."""
    try:
        return ast.literal_eval(source.strip().strip('`').strip())
    except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
        return None


UNREAD = object()
RHS = re.compile(r'(?:==|\breturns\b)\s*(.+?)\s*$')   # `returns`, the plan's word: `return x` in a quoted function is no answer
# CRUXEval's own prompt asks for `[ANSWER] assert f(x) == v [/ANSWER]`, and its runs stop at `[/ANSWER]` (a stop string), so the
# closing tag is never part of the value (facebookresearch/cruxeval, prompts.py `make_direct_output_prompt`, commit 190faf16)
ANSWER_TAG = re.compile(r'\s*\[/ANSWER\]\s*$')
# The span of that declared form, a spot like a fence or a box: from `[ANSWER]` to `[/ANSWER]`, or to the end of the reply when the
# closing tag is missing (the set's run stops at it). Without it a fence quoting the function's source, earlier in the reply, was
# the last spot and the tag after it was never read.
ANSWER_SPAN = re.compile(r'\[ANSWER\](.*?)(?:\[/ANSWER\]|\Z)', re.S)


def code_expression(text):
    """The source the code_output rule reads, written before any reply was (the mini-sandbox plan, 4 (2)): the last closed fenced or
    boxed expression or `[ANSWER]` span of the reply; else, or when it holds no literal, the right side of the last line in it
    with `==` or `returns`."""
    body = reply(text)
    spots, at = [(m.start(), m.group(2)) for m in BLOCK.finditer(body)], 0
    spots += [(m.start(), m.group(1)) for m in ANSWER_SPAN.finditer(body)]
    for line in body.splitlines(keepends=True):
        spots += [(at + line.find(box), box) for box in _boxes(line)]
        at += len(line)
    last = max(spots, key=lambda spot: spot[0])[1] if spots else None
    if last is not None and _value(last) is not UNREAD:
        return last.strip()
    for line in reversed((last if last is not None else body).splitlines()):
        m = RHS.search(line)
        if m:
            # a sentence's period is not part of the value: `returns 5.` reads 5, not 5.0 (inside a fence or box `1.` stays a float)
            source = ANSWER_TAG.sub('', m.group(1)).strip()
            for s in ([source[:-1]] if source.endswith('.') else []) + [source]:
                if _value(s) is not UNREAD:
                    return s.strip().strip('`').strip()
    return None


def _value(source):
    value = literal(source)
    if value is None and source.strip().strip('`').strip() != 'None':
        return UNREAD
    return value


def code_value(text):
    source = code_expression(text) if answered(text) else None
    return UNREAD if source is None else _value(source)


def same_value(a, b):
    """Equal by value and by type, all the way down: `1`, `1.0` and `True` are three outputs (their reprs differ). Stricter than
    the score (`cruxeval_equal`): recorded beside it as the diagnostic `code_output_strict`, never the score."""
    if type(a) is not type(b):
        return False
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(same_value(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same_value(a[k], b[k]) for k in a)
    if isinstance(a, (set, frozenset)):
        return {(type(x), x) for x in a} == {(type(x), x) for x in b}
    return a == b


def cruxeval_equal(gold, got):
    """The score: CRUXEval's own check, `assert {gold} == {prediction}` run after the function's code (facebookresearch/cruxeval,
    evaluation/utils_general.py `evaluate_score`, commit 190faf16), i.e. Python's `==` between the two values. So `1`, `1.0` and
    `True` match as they do there; a list and a tuple do not. Here both sides are literals read by `ast.literal_eval`, so nothing of
    the model's text runs, where the set's harness evaluates it (its prompt asks for a literal, and a prediction that calls
    `f(input)` is refused there; a call is no literal here)."""
    try:
        return bool(gold == got)
    except (RecursionError, MemoryError):
        return False


def code_output_right(text, gold):
    got = code_value(text)
    return got is not UNREAD and cruxeval_equal(_value(gold), got)


def code_output_strict(text, gold):
    """The diagnostic beside the score: equal by value and by type (`same_value`); None when the reply gave no literal."""
    got = code_value(text)
    return None if got is UNREAD else same_value(got, _value(gold))


# --- tool_call -----------------------------------------------------------------------------------------------------------------------

CALL = re.compile(r'<tool_call>(.*?)</tool_call>', re.S)
FUNCTION = re.compile(r'\s*<function=([^>\n]+)>(.*)</function>\s*', re.S)
PARAMETER = re.compile(r'<parameter=([^>\n]+)>(.*?)</parameter>', re.S)


def _param(value):
    """The template writes `<parameter=P>\\n{value}\\n</parameter>`: one line end on each side is the wrapper (as Qwen3-Coder's
    own tool parser strips it)."""
    value = value[1:] if value.startswith('\n') else value
    return value[:-1] if value.endswith('\n') else value


def tool_calls(text):
    """Every call in the text, thinking included (tir4b answers a call written in the thinking too), in the 4B's native format
    `<tool_call><function=NAME><parameter=P>VALUE</parameter>...</function></tool_call>`, as [{name, arguments}] with each value a
    string; None when any call is malformed: unclosed, the JSON form, stray text between parameters, a parameter twice."""
    calls = []
    for m in CALL.finditer(text):
        f = FUNCTION.fullmatch(m.group(1))
        if not f:
            return None
        args, rest = {}, f.group(2)
        for p in PARAMETER.finditer(rest):
            if p.group(1).strip() in args:
                return None
            args[p.group(1).strip()] = _param(p.group(2))
        if PARAMETER.sub('', rest).strip() or '<parameter=' in PARAMETER.sub('', rest):
            return None
        calls.append(dict(name=f.group(1).strip(), arguments=args))
    if '<tool_call>' in CALL.sub('', text):
        return None
    return calls


def _number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def same_argument(written, gold):
    """A string gold is compared as written, exactly. Any other gold is read from the call's text by `json.loads` (the template writes
    a value that is not a string as JSON) and compared by type, except that an integer and a float of the same value are one number
    (a schema `number` takes either); `true` is not 1."""
    if isinstance(gold, str):
        return written == gold
    try:
        value = json.loads(written, parse_constant=_no_constant)
    except (ValueError, RecursionError):
        return False
    return _same_json(value, gold)


def _same_json(a, b):
    if _number(a) and _number(b):
        return a == b
    if type(a) is not type(b):
        return False
    if isinstance(a, list):
        return len(a) == len(b) and all(_same_json(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_same_json(a[k], b[k]) for k in a)
    return a == b


def tool_call_right(text, gold):
    """Right when the calls, in order, are the gold's: the same names and the same argument names, each value equal. A gold of []
    (no call is right) needs an answer turn with no call. A malformed call makes the answer wrong."""
    if not answered(text):
        return False
    calls = tool_calls(text)
    if calls is None or len(calls) != len(gold):
        return False
    return all(c['name'] == g['name'] and c['arguments'].keys() == g['arguments'].keys()
               and all(same_argument(c['arguments'][k], g['arguments'][k]) for k in g['arguments']) for c, g in zip(calls, gold))


# --- one rule per suite --------------------------------------------------------------------------------------------------------------

def right(row, text):
    suite = row['suite']
    if suite == 'kqa':
        gold = row['answer']
        return kqa_right(text, [gold] if isinstance(gold, str) else gold)
    if suite == 'code_output':
        return code_output_right(text, row['answer'])
    if suite == 'parse_json':
        return parse_json_right(text)
    if suite == 'parse_python':
        return parse_python_right(text)
    if suite == 'tool_call':
        gold = row['answer']
        return tool_call_right(text, [gold] if isinstance(gold, dict) else gold)
    raise ValueError(f'not a suite of this module: {suite}')


def diagnostics(row, text):
    """Fields a record carries beside `right`, never changing it: for code_output, `code_output_strict` (equal by type as well as by
    `==`; None when nothing was read). Every other suite gets none, so its records keep exactly their keys."""
    if row.get('suite') == 'code_output':
        return dict(code_output_strict=code_output_strict(text, row['answer']) if answered(text) else None)
    return {}


def answer_value(row, text):
    """What the rule read, for the reader's triage: the final line (kqa), the literal's source (code_output), the calls (tool_call),
    the block (parse suites); None when there is none."""
    if not answered(text):
        return None
    suite = row['suite']
    if suite == 'kqa':
        return final_line(text) or None
    if suite == 'code_output':
        return code_expression(text)
    if suite == 'tool_call':
        return tool_calls(text)
    return the_block(text, ('json',) if suite == 'parse_json' else ('python', 'py', 'python3'))
