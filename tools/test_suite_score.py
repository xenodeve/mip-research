"""The rows and scorers of the non-mathematics suites (master plan, in hand from 2026-12-01, item 1): kqa, code_output, parse_json,
parse_python, tool_call; the row path tir4b loads them by, and the API reader's handling of them. CPU only, nothing runs a program."""
import json
import tempfile
import unittest
from pathlib import Path

from tools.igc import suite_score as s
from tools.igc.select_rows import right


def answered(reply, thinking='Let me think.'):
    """A record's text as tir4b writes it with the thinking on: the thinking, `</think>`, the reply, the end of the turn."""
    return f'{thinking}\n</think>\n\n{reply}<|im_end|>'


class Kqa(unittest.TestCase):
    row = dict(id='popqa-1', suite='kqa', question='What is the capital of France?', answer=['Paris', 'City of Light'])

    def test_alias_on_the_final_line(self):
        self.assertTrue(right(self.row, answered('The capital of France is **Paris**.')))
        self.assertTrue(right(self.row, answered('Its nickname: the City of Light!')))

    def test_case_punctuation_articles_whitespace(self):
        self.assertTrue(right(self.row, answered('PARIS')))
        self.assertTrue(right(self.row, answered('  the   city   of   light.  ')))

    def test_word_boundaries(self):
        row = dict(self.row, answer=['pol'])
        self.assertFalse(right(row, answered('Paul Politzer')))
        self.assertTrue(right(row, answered('It is pol.')))

    def test_a_stated_answer_overrides_the_opening(self):
        self.assertFalse(right(self.row, answered('Paris came to mind first.\n\nThe answer is Lyon.')))
        self.assertFalse(right(self.row, answered('Paris came to mind first.\n\n**Answer:** Lyon')))
        self.assertTrue(right(self.row, answered('Lyon came to mind first.\n\nThe answer is Paris, as the guide says.')))
        self.assertTrue(right(self.row, answered('Lyon came to mind.\n\nFinal answer: $\\boxed{Paris}$')))
        self.assertTrue(right(self.row, answered('Lyon came to mind.\n\n**Answer:**\n\nParis\n\nIt is large.')))
        self.assertFalse(right(self.row, answered('Paris came to mind.\n\n**Answer:**\n\nLyon\n\nIt is large.')))

    # Q1 (modules master plan, 2026-12-02): the case, stated without a set: a reply states its answer in its opening sentence and
    # elaborates after it, so the last line holds no answer. The examples below are invented, none is a set's row.
    def test_answer_in_the_opening_sentence_then_elaboration(self):
        row = dict(self.row, answer=['Snowdon', 'Yr Wyddfa'])
        self.assertTrue(right(row, answered('The highest peak in Wales is **Snowdon**.\n\nIt rises to 1,085 m and its summit '
                                            'is reached by a railway.')))
        self.assertTrue(right(row, answered('**Yr Wyddfa** is the highest peak in Wales. It lies in a national park.')))

    def test_opening_sentence_keeps_initials_and_abbreviations(self):
        row = dict(self.row, answer=['J. M. W. Turner'])
        self.assertTrue(right(row, answered('The painting is by J. M. W. Turner, as its label says.\n\nIt hangs in London.')))
        row = dict(self.row, answer=['St. Ives'])
        self.assertTrue(right(row, answered('The harbour town is St. Ives in Cornwall.\n\nIt is known for its light.')))

    def test_only_the_opening_sentence_and_the_final_line(self):
        # a name in the middle of the reply is not what it commits to
        self.assertFalse(right(self.row, answered('The city is old. Many visitors think of Paris. It lies on a river.\n\n'
                                                  'That is all I know.')))

    def test_several_values_named_are_not_one_answer(self):
        self.assertFalse(right(self.row, answered('It is either **Paris** or **Lyon**.')))
        self.assertFalse(right(self.row, answered('The capital is Paris or Lyon; I cannot tell which.')))
        self.assertFalse(right(self.row, answered('The capital is Lyon or Paris.')))
        row = dict(self.row, answer=['architect'])
        self.assertFalse(right(row, answered('She was a painter, sculptor, and architect.\n\nHer work spans fifty years.')))
        self.assertFalse(right(row, answered('She worked in several fields:\n\n*   painter\n*   architect')))

    def test_an_apposition_is_not_a_second_value(self):
        row = dict(self.row, answer=['Lake Geneva'])
        self.assertTrue(right(row, answered('The river flows into **Lake Geneva**, a lake on the Swiss border.\n\nIt is deep.')))
        row = dict(self.row, answer=['fives', 'Eton fives'])
        self.assertTrue(right(row, answered('He plays fives (the Eton form of it) at a club in Kent.')))

    def test_what_the_rule_read(self):
        self.assertEqual(s.answer_value(self.row, answered('The capital is **Paris**.\n\nIt is large.')),
                         'The capital is **Paris**.\nIt is large.')
        self.assertEqual(s.answer_value(self.row, answered('Lyon came to mind.\n\nThe answer is Paris.')), 'The answer is Paris.')

    def test_a_conjunction_that_opens_a_clause_is_not_a_second_value(self):
        self.assertTrue(right(self.row, answered('Paris is the capital and largest city of France.')))
        self.assertTrue(right(self.row, answered('The capital is Paris and has been since 987.')))
        row = dict(self.row, answer=['Ann Lee'])
        self.assertTrue(right(row, answered('It was written by Ann Lee, and it won a prize.')))
        self.assertFalse(right(row, answered('It was written by Ann Lee and Tom Reed.')))
        self.assertFalse(right(row, answered('It was written by Tom Reed, Ann Lee, and Bo Lin.')))

    def test_a_shorter_alias_inside_a_listed_value_is_still_listed(self):
        # the item is the words up to the list's separators, so `jazz` inside `jazz fusion and funk` is one of two values
        row = dict(self.row, answer=['jazz fusion', 'jazz'])
        self.assertFalse(right(row, answered('The record is mostly **Jazz Fusion** and **Funk**.')))
        self.assertTrue(right(row, answered('The record is mostly **Jazz Fusion**.')))

    def test_a_comma_inside_an_alias_or_a_title(self):
        row = dict(self.row, answer=['Henry Ford, Jr.'])
        self.assertTrue(right(row, answered('The founder was Henry Ford, Jr. of Detroit.')))
        row = dict(self.row, answer=['Ann Lee'])
        self.assertTrue(right(row, answered('The author of *Rain, Wind and Fire*, a novel, was **Ann Lee**.')))

    def test_no_reply_when_the_thinking_never_closed(self):
        self.assertFalse(right(self.row, 'The answer is Paris'))

    def test_alias_that_normalises_to_nothing_never_matches(self):
        row = dict(self.row, answer=['The', '...'])
        self.assertFalse(right(row, answered('The.')))

    def test_unicode(self):
        row = dict(self.row, answer=['São Paulo'])
        self.assertTrue(right(row, answered('SÃO PAULO')))
        self.assertTrue(right(row, answered('“São Paulo”')))
        self.assertFalse(right(row, answered('Sao Paulo')))   # accents are kept: no transliteration
        self.assertTrue(right(dict(self.row, answer=['Ｔｏｋｙｏ']), answered('Tokyo')))   # NFKC: full-width letters

    def test_latex_wrapper(self):
        self.assertTrue(right(self.row, answered('**Answer:** $\\boxed{\\text{Paris}}$')))

    def test_string_gold(self):
        self.assertTrue(right(dict(self.row, answer='Paris'), answered('Paris')))

    def test_normalise(self):
        self.assertEqual(s.normalize_answer('The  Eiffel-Tower, an icon!'), 'eiffeltower icon')


class CodeOutput(unittest.TestCase):
    row = dict(id='cruxeval-1', suite='code_output', question='f(x) = ...', answer="[1, (2, 'a'), {'k': [3, {4}]}]")

    def test_nested_containers_by_value(self):
        self.assertTrue(right(self.row, answered("```python\n[1, (2, 'a'), {'k': [3, {4}]}]\n```")))
        self.assertTrue(right(self.row, answered("```\n[1,(2,\"a\"),{\"k\":[3,{4}]}]\n```")))
        self.assertFalse(right(self.row, answered("```python\n[1, [2, 'a'], {'k': [3, {4}]}]\n```")))   # a list is not a tuple

    def test_equal_as_cruxeval_asserts(self):
        # CRUXEval's own check is `assert {gold} == {prediction}`: Python's `==`, so 1, 1.0 and True are one output there and here
        row = dict(self.row, answer='1')
        self.assertTrue(right(row, answered('```\nTrue\n```')))
        self.assertTrue(right(row, answered('```\n1.0\n```')))
        self.assertTrue(right(row, answered('```\n1\n```')))
        self.assertFalse(right(row, answered('```\n2\n```')))
        self.assertFalse(right(row, answered("```\n'1'\n```")))   # a string is not a number under `==` either
        self.assertTrue(right(dict(self.row, answer='{1: [True]}'), answered('```\n{1.0: [1]}\n```')))
        self.assertTrue(right(dict(self.row, answer='None'), answered('```\nNone\n```')))
        self.assertFalse(right(dict(self.row, answer='None'), answered('```\n0\n```')))

    def test_strict_type_equality_is_a_diagnostic(self):
        row = dict(self.row, answer='1')
        self.assertEqual(s.diagnostics(row, answered('```\nTrue\n```')), dict(code_output_strict=False))
        self.assertEqual(s.diagnostics(row, answered('```\n1\n```')), dict(code_output_strict=True))
        self.assertEqual(s.diagnostics(row, answered('It is two.')), dict(code_output_strict=None))   # nothing read
        self.assertEqual(s.diagnostics(dict(id='k', suite='kqa', answer=['A']), answered('A')), {})
        self.assertEqual(s.diagnostics(dict(id='m', suite='stdmath', answer='2'), answered('2')), {})

    def test_answer_tags_of_cruxeval_prompt(self):
        # the set's prompt asks for `[ANSWER] assert f(x) == v [/ANSWER]`; its own run stops at `[/ANSWER]` (a stop string), so the
        # tag is no part of the value
        row = dict(self.row, answer="'x9ja'")
        self.assertTrue(right(row, answered('[ANSWER]\nassert f("x9j") == "x9ja"\n[/ANSWER]')))
        self.assertTrue(right(row, answered('[ANSWER]assert f("x9j") == "x9ja"[/ANSWER]')))
        self.assertTrue(right(row, answered('[ANSWER] assert f("x9j") == "x9ja" [/ANSWER]')))
        self.assertFalse(right(row, answered('[ANSWER]assert f("x9j") == "x9j"[/ANSWER]')))

    def test_answer_tag_after_a_quoted_function(self):
        # the set's declared answer form, written after a fence that quotes the function's source, is the answer read: a fence
        # earlier in the reply never outranks it; the closing tag may be missing (the set's own run stops at it)
        row = dict(self.row, answer="'q'")
        quoted = "```python\ndef g(s, c):\n    return s[:s.find(c)]\n```\n\nTracing it, the slice is `'q'`.\n\n"
        self.assertTrue(right(row, answered(quoted + "[ANSWER]\nassert g('qz', 'z') == 'q'\n[/ANSWER]")))
        self.assertTrue(right(row, answered(quoted + "[ANSWER]\nassert g('qz', 'z') == 'q'\n")))
        self.assertFalse(right(row, answered(quoted + "[ANSWER]\nassert g('qz', 'z') == 'qz'\n[/ANSWER]")))
        self.assertTrue(right(row, answered("[ANSWER] assert g(1) == 'x' [/ANSWER]\nNo, wait:\n[ANSWER] assert g(1) == 'q' [/ANSWER]")))

    def test_boxed(self):
        self.assertTrue(right(dict(self.row, answer="{'a': 1}"), answered("So \\boxed{{'a': 1}}")))

    def test_last_equality_or_returns_line(self):
        row = dict(self.row, answer="'abc'")
        self.assertTrue(right(row, answered("Tracing it, f returns 'abc'.")))
        self.assertTrue(right(row, answered("So f('x') == 'abc'")))
        self.assertTrue(right(row, answered("```python\nassert f('x') == 'abc'\n```")))

    def test_a_sentence_period_is_not_a_decimal_point(self):
        row = dict(self.row, answer='5')
        self.assertTrue(right(row, answered('So f returns 5.')))
        self.assertTrue(right(row, answered('So f returns `5`.')))
        self.assertTrue(right(row, answered('Hence f(2) == 5.')))
        self.assertTrue(right(row, answered('```\n5.\n```')))   # in a fence `5.` is the float 5.0, and 5.0 == 5
        self.assertEqual(s.diagnostics(row, answered('```\n5.\n```')), dict(code_output_strict=False))
        self.assertTrue(right(dict(row, answer='5.0'), answered('```\n5.\n```')))

    def test_a_quoted_function_is_no_answer(self):
        row = dict(self.row, answer="'ab'")
        self.assertFalse(right(dict(row, answer='[]'), answered("The output is 'ab'.\n```python\ndef f(x):\n    return []\n```")))
        self.assertTrue(right(dict(row, answer='[]'), answered('```python\nassert f(1) == []\n```')))

    def test_the_last_fence_counts(self):
        row = dict(self.row, answer='2')
        self.assertFalse(right(row, answered('```\n2\n```\nNo, wait:\n```\n3\n```')))

    def test_unread_is_wrong_and_nothing_runs(self):
        row = dict(self.row, answer='2')
        self.assertFalse(right(row, answered('```\n__import__("os").system("echo hi")\n```')))
        self.assertFalse(right(row, answered('```\n1 + 1\n```')))   # an expression is not a literal: nothing is evaluated
        self.assertFalse(right(row, answered('It is two.')))
        self.assertFalse(right(row, answered('```\n' + '[' * 5000 + ']' * 5000 + '\n```')))

    def test_unclosed_fence_is_no_fence(self):
        self.assertFalse(right(dict(self.row, answer='2'), answered('```\n2')))

    def test_value(self):
        self.assertEqual(s.literal('  `[1, 2]` '), [1, 2])
        self.assertIsNone(s.literal('f(1)'))


class ParseBlocks(unittest.TestCase):
    json_row = dict(id='j1', suite='parse_json', question='Give a JSON object.', answer=None)
    py_row = dict(id='p1', suite='parse_python', question='Write a function.', answer=None)

    def test_json(self):
        self.assertTrue(right(self.json_row, answered('```json\n{"a": [1, 2, {"b": null}]}\n```')))
        self.assertTrue(right(self.json_row, answered('{"a": 1}')))   # no fence at all: the whole reply is the block
        self.assertFalse(right(self.json_row, answered('```json\n{"a": 1,}\n```')))
        self.assertFalse(right(self.json_row, answered('```json\n{"a": NaN}\n```')))   # not JSON, though Python's json reads it
        self.assertFalse(right(self.json_row, answered('```json\n{"a": 1}')))   # unclosed
        self.assertFalse(right(self.json_row, answered('```json\n{"a": 1}\n```\nand\n```json\n{')))   # the last block is unclosed
        self.assertFalse(right(self.json_row, 'no reply'))

    def test_python(self):
        self.assertTrue(right(self.py_row, answered('```python\ndef f(x):\n    return x + 1\n```')))
        self.assertFalse(right(self.py_row, answered('```python\ndef f(x)\n    return x\n```')))
        self.assertFalse(right(self.py_row, answered('```python\ndef f(x):\n    return x')))   # unclosed
        self.assertFalse(right(self.py_row, answered('```python\nx = "\x00"\n```')))   # a null byte: ValueError, not a crash
        self.assertFalse(right(self.py_row, answered('```python\n' + '(' * 5000 + ')' * 5000 + '\n```')))
        self.assertFalse(right(self.py_row, answered('```json\n{"a": 1}\n```')))   # a block of another language is not the block

    def test_python_is_not_run(self):
        self.assertTrue(right(self.py_row, answered('```python\nraise SystemExit(3)\n```')))


class ToolCall(unittest.TestCase):
    row = dict(id='b1-1', suite='tool_call', question='Weather in Paris?',
               answer=[dict(name='get_weather', arguments=dict(city='Paris', days=3, metric=True))],
               tools=[dict(type='function', function=dict(name='get_weather', parameters=dict(type='object')))])

    @staticmethod
    def call(name, **params):
        body = ''.join(f'<parameter={k}>\n{v}\n</parameter>\n' for k, v in params.items())
        return f'<tool_call>\n<function={name}>\n{body}</function>\n</tool_call>'

    def test_parse(self):
        calls = s.tool_calls(answered(self.call('get_weather', city='Paris', days='3')))
        self.assertEqual(calls, [dict(name='get_weather', arguments=dict(city='Paris', days='3'))])

    def test_right(self):
        self.assertTrue(right(self.row, answered(self.call('get_weather', city='Paris', days=3, metric='true'))))
        self.assertTrue(right(self.row, answered(self.call('get_weather', days='3.0', metric='true', city='Paris'))))

    def test_wrong(self):
        self.assertFalse(right(self.row, answered(self.call('get_weather', city='paris', days=3, metric='true'))))
        self.assertFalse(right(self.row, answered(self.call('get_forecast', city='Paris', days=3, metric='true'))))
        self.assertFalse(right(self.row, answered(self.call('get_weather', city='Paris', days=3))))   # an argument missing
        self.assertFalse(right(self.row, answered(self.call('get_weather', city='Paris', days=3, metric='1'))))   # 1 is not true
        self.assertFalse(right(self.row, answered('Paris will be sunny.')))

    def test_malformed(self):
        self.assertIsNone(s.tool_calls(answered('<tool_call>\n{"name": "get_weather", "arguments": {"city": "Paris"}}\n</tool_call>')))
        self.assertIsNone(s.tool_calls(answered('<tool_call>\n<function=get_weather>\n<parameter=city>\nParis\n</parameter>\n')))
        self.assertIsNone(s.tool_calls(answered('<tool_call>\n<function=get_weather>\n<parameter=city>\nParis\n</function>\n</tool_call>')))
        self.assertIsNone(s.tool_calls(answered('<tool_call>\n<function=f>\n<parameter=a>\n1\n</parameter>\n<parameter=a>\n2\n</parameter>\n</function>\n</tool_call>')))
        self.assertFalse(right(self.row, answered(self.call('get_weather', city='Paris', days=3, metric='true') + '\n<tool_call>\n<function=x>')))

    def test_several_calls_in_order_and_no_call(self):
        two = [dict(name='a', arguments={}), dict(name='b', arguments=dict(x='1'))]
        row = dict(self.row, answer=two)
        self.assertTrue(right(row, answered(self.call('a') + '\n' + self.call('b', x=1))))
        self.assertFalse(right(row, answered(self.call('b', x=1) + '\n' + self.call('a'))))
        none = dict(self.row, answer=[])
        self.assertTrue(right(none, answered('I have no tool for that.')))
        self.assertFalse(right(none, answered(self.call('a'))))
        self.assertFalse(right(none, 'never closed'))   # an answer turn that never came is no answer

    def test_a_call_in_the_thinking_counts(self):
        text = self.call('get_weather', city='Paris', days=3, metric='true') + '\n<tool_response>\nsunny\n</tool_response>\n</think>\n\nSunny.'
        self.assertTrue(right(self.row, text))

    def test_unicode_value(self):
        row = dict(self.row, answer=dict(name='lookup', arguments=dict(term='Zürich “HB”')))
        self.assertTrue(right(row, answered(self.call('lookup', term='Zürich “HB”'))))


class Rows(unittest.TestCase):
    def test_one_list_of_suites(self):
        from tools.igc import select_rows
        self.assertEqual(select_rows.SUITES, s.SUITES)

    def test_mathematics_rows_pass_unchanged(self):
        row = dict(id='m1', suite='stdmath', question='1+1', answer='2')
        self.assertIs(s.suite_row(row), row)
        self.assertEqual(s.chat_tools(row, None), None)
        self.assertEqual(s.chat_tools(row, ['py']), ['py'])

    def test_fields(self):
        row = s.suite_row(dict(id='q', suite='kqa', prompt='Who?', aliases=['Ann', 'Bo']))
        self.assertEqual((row['answer'], row['question']), (['Ann', 'Bo'], 'Who?'))
        self.assertEqual(s.suite_row(dict(id='q', suite='kqa', question='Who?', gold='Ann'))['answer'], ['Ann'])
        self.assertIsNone(s.suite_row(dict(id='p', suite='parse_json', question='JSON'))['answer'])
        call = s.suite_row(dict(id='t', suite='tool_call', question='?', answer=dict(name='f', arguments={})))
        self.assertEqual(call['answer'], [dict(name='f', arguments={})])

    def test_bad_rows_are_refused(self):
        for bad in (dict(id='q', suite='kqa', answer=['A']),                         # no question
                    dict(id='q', suite='kqa', question='?', answer=[]),              # no alias
                    dict(id='q', suite='code_output', question='?', answer='f(1)'),  # the gold is not a literal
                    dict(id='q', suite='tool_call', question='?', answer=[dict(arguments={})]),
                    dict(id='q', suite='kqa', question='?', answer='Ann', tools='lookup'),
                    dict(id='q', suite='kqa', question='?', answer=['The', 'a'])):   # only articles: nothing to match
            with self.assertRaises(ValueError):
                s.suite_row(bad)

    def test_tools_join_what_the_arm_offers(self):
        tool = dict(type='function', function=dict(name='lookup'))
        row = s.suite_row(dict(id='t', suite='tool_call', question='?', answer=[], tools=[tool]))
        self.assertEqual(s.chat_tools(row, None), [tool])
        self.assertEqual(s.chat_tools(row, ['py']), ['py', tool])

    def test_load_rows(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'rows.jsonl'
            path.write_text(json.dumps(dict(id='m', suite='stdmath', question='1+1', answer='2')) + '\n\n'
                            + json.dumps(dict(id='k', suite='kqa', prompt='Who?', gold='Ann'), ensure_ascii=False) + '\n', encoding='utf-8')
            rows = s.load_rows(path)
        self.assertEqual([r['id'] for r in rows], ['m', 'k'])
        self.assertEqual(rows[0], dict(id='m', suite='stdmath', question='1+1', answer='2'))
        self.assertEqual(rows[1]['answer'], ['Ann'])

    def test_native_tool_refuses_rows_with_tools(self):
        # --native-tool answers every call by running its text as Python: a row's lookup would be run as a program
        from tools.igc.tir4b import run_rows, sandbox_available
        tool = dict(type='function', function=dict(name='lookup'))
        with tempfile.TemporaryDirectory() as d:
            plain, with_tools = Path(d) / 'plain.jsonl', Path(d) / 'tools.jsonl'
            plain.write_text(json.dumps(dict(id='m', suite='stdmath', question='1+1', answer='2')) + '\n', encoding='utf-8')
            with_tools.write_text(json.dumps(dict(id='m', suite='stdmath', question='1+1', answer='2')) + '\n'
                                  + json.dumps(dict(id='t', suite='tool_call', question='?', answer=[], tools=[tool])) + '\n',
                                  encoding='utf-8')
            with self.assertRaises(SystemExit) as caught:
                run_rows(with_tools, native_tool=True)
            self.assertIn('--native-tool', str(caught.exception.code))
            self.assertEqual([r['id'] for r in run_rows(with_tools, native_tool=False)], ['m', 't'])   # without it: rows as loaded
            self.assertEqual([r['id'] for r in run_rows(plain, native_tool=True)], ['m'])                # rows with no tools: allowed
            # --sandbox-available tool turns --native-tool on: the same refusal holds through it
            import argparse
            args = sandbox_available(argparse.Namespace(sandbox_available='tool', system='', native_tool=False, execute=False))
            with self.assertRaises(SystemExit):
                run_rows(with_tools, native_tool=args.native_tool)

    def test_prompt_text_reads_the_new_rows(self):
        from tools.igc.tir4b import prompt_text
        self.assertEqual(prompt_text(s.suite_row(dict(id='k', suite='kqa', prompt='Who?', gold='Ann'))), 'Who?')
        self.assertEqual(prompt_text(dict(id='k', suite='kqa', question='Who?', answer=['A'])), 'Who?')


class Record(unittest.TestCase):
    """A row of each gold shape (a list, a string literal, a list of calls, none) through tir4b's Rollout to its record, on the fake
    tokenizer of test_igc_tir4b: nothing in the record path assumes a number."""

    def test_each_gold_shape(self):
        from tools.igc import tir4b
        from tools.test_igc_tir4b import IDS, TOK, Kernel, play
        cases = [(dict(id='m', suite='stdmath', question='1+1', answer='2'), 'So $\\boxed{2}$.'),
                 (dict(id='k', suite='kqa', prompt='Who?', gold='Ann'), 'Ann.'),
                 (dict(id='c', suite='code_output', question='f?', answer='[1]'), 'f returns [1]'),
                 (dict(id='t', suite='tool_call', question='?', answer=dict(name='f', arguments=dict(x='a')),
                       tools=[dict(type='function', function=dict(name='f'))]),
                  '<tool_call>\n<function=f>\n<parameter=x>\na\n</parameter>\n</function>\n</tool_call>'),
                 (dict(id='j', suite='parse_json', question='JSON?'), '{"a": 1}')]
        for row, reply in cases:
            row = s.suite_row(row)
            r = tir4b.Rollout(row, 0, [1, 2, 3], tir4b.Arm(), IDS, TOK, seed=1)
            play(r, 'thinking\n</think>\n\n' + reply + '<|im_end|>', Kernel([]))
            rec = r.record(right)
            self.assertTrue(rec['right'], row['id'])
            self.assertEqual((rec['suite'], rec['answer']), (row['suite'], row['answer']))
            self.assertEqual('code_output_strict' in rec, row['suite'] == 'code_output')   # other records keep their keys
            if row['suite'] == 'code_output':
                self.assertIs(rec['code_output_strict'], True)
            json.dumps(rec)   # records.json takes it


class Reader(unittest.TestCase):
    def test_prompt_renders_the_gold(self):
        from tools.igc.answer_check import prompt
        case = dict(question='Q', gold=['Paris', 'City of Light'], reply=answered('Paris'), suite='kqa')
        self.assertIn('Reference answer: any of: Paris; City of Light\n', prompt(case))
        call = dict(question='Q', gold=[dict(name='f', arguments=dict(x=1))], reply=answered('x'), suite='tool_call')
        self.assertIn('Reference answer: the call(s) [{"name": "f", "arguments": {"x": 1}}]\n', prompt(call))
        maths = dict(question='Q', gold='17', reply=answered('17'))
        self.assertIn('Reference answer: 17\n', prompt(maths))   # unchanged for the mathematics suites
        self.assertIn("Reference answer: ['1', '2']\n", prompt(dict(maths, gold=['1', '2'], suite='stdmath')))   # a list gold too

    def test_parse_suites_skip_the_reader(self):
        from tools.igc.answer_check import needs_reader, triage
        good = dict(id='j', suite='parse_json', answer=None, text=answered('{"a": 1}'), finish='stop', tokens=5)
        bad = dict(good, id='k', text=answered('{"a": '))
        self.assertFalse(needs_reader(good))
        rows = triage([good, bad], {})
        self.assertEqual([r['route'] for r in rows], ['rule-only', 'rule-only'])
        self.assertEqual([r['rule'] for r in rows], [True, False])

    def test_triage_on_text_golds(self):
        from tools.igc.answer_check import needs_reader, triage
        rec = dict(id='k', suite='kqa', answer=['Paris'], text=answered('It is Paris, 1889 metres.'), finish='stop', tokens=9)
        self.assertTrue(needs_reader(rec))
        row = triage([rec], {'k': dict(verdict='same', value='Paris')})[0]
        self.assertEqual((row['route'], row['rule'], row['rule_value']), ('agreed-right', True, 'It is Paris, 1889 metres.'))
        code = dict(id='c', suite='code_output', answer='[1]', text=answered('```\n[1]\n```'), finish='stop', tokens=4)
        self.assertEqual(triage([code], {'c': dict(verdict='same')})[0]['rule_value'], '[1]')


if __name__ == '__main__':
    unittest.main()
