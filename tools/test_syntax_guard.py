"""MIP-Syntax SY4 (--syntax-count), SY5 (--syntax-soft) and MIP-Tools TL6 = SY2 (--call-skeleton): tools/igc/syntax_guard.py,
tools/igc/call_skeleton.py and their wiring (modules master plan, sections TL and SY; built 2026-12-02, CPU only).

The simulation gate of SY4: 0 valid prefixes read as broken on generated valid texts, judged by oracles that are not the code under
test: `json.loads` for JSON, Python's `compile` for Python, tool_dispatch's parser + jsonschema (TL1's code) and the chat template's
own render for calls.

  python -m unittest tools.test_syntax_guard
  MIP_TOK=<the 4B's tokenizer folder> adds the token-level gates on the 4B's tokenizer (llguidance and the stdlib readers) and the
  end-to-end runs of tir4b against scripts/pc/fake_llama_server.py."""
import ast
import json
import os
import random
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.igc import call_skeleton as CS, syntax_guard as SG, tool_dispatch as td   # noqa: E402
from tools.igc.mip_planner import Plan   # noqa: E402

TOK_DIR = os.environ.get('MIP_TOK', '')
HAVE_TOK = bool(TOK_DIR) and (Path(TOK_DIR) / 'tokenizer.json').exists()
HAVE_LLG = SG.have_llguidance()

G = td.CallGrammar(open='<tool_call>\n<function=', name_close='>', param_open='\n<parameter=', key_close='>\n',
                   value_close='\n</parameter>', end='\n</function>\n</tool_call>')   # the 4B's, as tool_dispatch reads it (checked below)
CALC = {'type': 'object', 'properties': {'expression': {'type': 'string'}}, 'required': ['expression']}
CALC_STRICT = dict(CALC, additionalProperties=False)
LOOKUP = {'type': 'object', 'properties': {'harbour': {'type': 'string'}, 'field': {'type': 'string', 'enum': ['berths', 'staff']}},
          'required': ['harbour', 'field']}
SCALE = {'type': 'object', 'properties': {'factor': {'type': 'integer'}, 'unit': {'enum': ['m']}, 'tags': {'type': 'array',
         'items': {'type': 'string'}}, 'note': {'type': 'string'}}, 'required': ['factor', 'unit']}
TOOLS = [{'type': 'function', 'function': {'name': n, 'description': 'x', 'parameters': p}}
         for n, p in (('calc', CALC), ('lookup', LOOKUP), ('scale', SCALE))]


def fn(name, params):
    return {'type': 'function', 'function': {'name': name, 'description': 'x', 'parameters': params}}


# ---- generators of valid texts (the oracle judges each one before it is used) ---------------------------------------------------

def rand_json(rng, depth=0):
    k = rng.randrange(7 if depth < 3 else 4)
    if k == 0:
        return rng.choice([True, False, None])
    if k == 1:
        return rng.choice([0, -0, 7, -12, 10 ** 20, 2.5, -0.001, 1e-7, 6.02e23])
    if k == 2:
        return ''.join(rng.choice('ab z\n\t"\\/é中\U0001F600\u0001') for _ in range(rng.randrange(6)))
    if k == 3:
        return rng.randrange(-5, 5)
    if k in (4, 5):
        return [rand_json(rng, depth + 1) for _ in range(rng.randrange(4))]
    return {''.join(rng.choice('kx"yé') for _ in range(rng.randrange(1, 4))): rand_json(rng, depth + 1)
            for _ in range(rng.randrange(4))}


def json_texts(n=150, seed=1):
    rng = random.Random(seed)
    forms = [dict(), dict(indent=2), dict(separators=(',', ':')), dict(ensure_ascii=False), dict(indent='\t', ensure_ascii=False)]
    out = []
    for i in range(n):
        out.append(json.dumps(rand_json(rng), allow_nan=False, **forms[i % len(forms)]))
    return out


def strict_loads(s):
    def no(x):
        raise ValueError(x)
    return json.loads(s, parse_constant=no)


def python_snippets(limit=120):
    """Top-level statements of stdlib modules (pure-Python ones), 3 to 80 lines: valid by compile(), the oracle."""
    import argparse, bisect, csv, dataclasses, difflib, enum, fractions, functools, heapq, json.decoder, string, textwrap  # noqa: E401
    mods = [json.decoder, textwrap, difflib, fractions, string, argparse, csv, heapq, bisect, dataclasses, enum, functools]
    out = []
    for m in mods:
        src = Path(m.__file__).read_text(encoding='utf-8')
        lines = src.splitlines(keepends=True)
        for node in ast.parse(src).body:
            s = ''.join(lines[node.lineno - 1:node.end_lineno])
            if 3 <= s.count('\n') <= 80:
                out.append(s)
    rng = random.Random(3)
    rng.shuffle(out)
    return out[:limit]


def call_texts(spec):
    """Calls the oracle (tool_dispatch's parser and the schema, through Dispatcher.answer) says are well formed: the template's
    form and whitespace variants of it, multi-line values, values holding `</x>`, typed values, optional keys."""
    one = lambda name, args: '<tool_call>\n<function=%s>\n%s</function>\n</tool_call>' % (   # noqa: E731
        name, ''.join('<parameter=%s>\n%s\n</parameter>\n' % (k, v) for k, v in args))
    base = [one('calc', [('expression', '117 + 902')]),
            one('calc', [('expression', 'line one\nline two </x> <b>')]),
            one('calc', [('expression', '')]),
            one('lookup', [('harbour', 'Zorvik'), ('field', 'berths')]),
            one('lookup', [('field', 'staff'), ('harbour', 'Quel mouth')]),
            one('scale', [('factor', '12'), ('unit', 'm')]),
            one('scale', [('unit', 'm'), ('factor', ' -3 '), ('tags', '["a", "b\\n"]'), ('note', '{not json}')])]
    out = []
    for t in base:
        out += [t, t.replace('\n', '  \n '), t.replace('>\n', '>').replace('\n<', '<')]
    d = td.Dispatcher([fn(n, p) for n, p in spec.tools.items()], {'register': {}}, spec.g)
    kept = [t for t in out if d.answer(t)['kind'] != 'malformed']   # the oracle decides what is a well-formed call
    assert len(kept) >= 15, len(kept)
    return kept


SPEC = SG.CallSpec(G, {'calc': CALC, 'lookup': LOOKUP, 'scale': SCALE})


# ---- SY4's gate on the stdlib readers ---------------------------------------------------------------------------------------------

class JsonGate(unittest.TestCase):
    def test_every_prefix_of_a_valid_text_is_viable_and_the_whole_is_complete(self):
        n = 0
        for s in json_texts():
            strict_loads(s)   # the oracle
            for k in range(len(s) + 1):
                jp = SG.JsonPrefix()
                self.assertTrue(jp.feed(s[:k]), repr(s[:k]))
                n += 1
            self.assertTrue(SG.JsonPrefix_complete(s), s)
        self.assertGreater(n, 2000)

    def test_agrees_with_json_loads_on_mutations(self):
        rng = random.Random(7)
        agree = 0
        for s in json_texts(80, seed=5):
            for _ in range(10):
                i = rng.randrange(len(s) + 1)
                m = s[:i] + rng.choice(',:[]{}"0e-.tn \\') + s[i:]
                try:
                    strict_loads(m)
                    ok = True
                except ValueError:
                    ok = False
                self.assertEqual(SG.JsonPrefix_complete(m), ok, repr(m))
                agree += 1
        self.assertEqual(agree, 800)

    def test_marks_known_breaks(self):
        for bad in ('{"a": 1,, "b": 2}', '{"a": 01}', '[1 2]', '{"a" 1}', '{a: 1}', '"\x01"', '[1,]', 'nul1', '1.e5', '{"a":1}}'):
            jp = SG.JsonPrefix()
            self.assertFalse(jp.feed(bad) and jp.complete(), bad)


class CallPrefixGate(unittest.TestCase):
    def test_every_prefix_of_a_well_formed_call_is_viable(self):
        n = 0
        for t in call_texts(SPEC):
            after = t[len(G.open_mark):]
            for k in range(len(after) + 1):
                self.assertNotEqual(SG.call_prefix(after[:k], SPEC), 'broken', repr(after[:k]))
                n += 1
            self.assertEqual(SG.call_prefix(after, SPEC), 'complete', t)
        self.assertGreater(n, 1000)

    def test_marks_known_breaks(self):
        strict = SG.CallSpec(G, {'calc': CALC_STRICT})
        for spec, bad in ((SPEC, '\n<function=calk>'), (SPEC, '\n<fun>'), (strict, '\n<function=calc>\n<parameter=expr>'),
                          (SPEC, '\n<function=scale>\n<parameter=factor>\n1.5\n</parameter>'),
                          (SPEC, '\n<function=calc>\n</function>\n</tool_call>'),   # a required key missing
                          (SPEC, '\n<function=calc>\n<parameter=expression>\n1\n</parameter>\n<parameter=expression>')):
            self.assertEqual(SG.call_prefix(bad, spec), 'broken', bad)


LIT = {'True': True, 'False': False, 'None': None}   # what the 4B's template writes for a top-level bool / null (`| string`), checked
FLAG = {'type': 'object', 'properties': {'on': {'type': 'boolean'}, 'n': {'type': ['integer', 'null']}}, 'required': ['on']}


class TemplateLiterals(unittest.TestCase):
    """Ruling (advisor, 2026-12-03): a literal the model's own template renders (a top-level bool or null as Python's str()) is the
    model's format, not a schema break; the literals are read from the template (TokenGate below), never written per model name."""
    def one(self, args):
        return '\n<function=flag>\n' + ''.join('<parameter=%s>\n%s\n</parameter>\n' % kv for kv in args) + '</function>\n</tool_call>'

    def test_a_literal_the_template_renders_reads_as_its_value(self):
        spec = SG.CallSpec(G, {'flag': FLAG}, literals=LIT)
        for args in ([('on', 'True')], [('on', 'False')], [('on', 'true')], [('on', 'True'), ('n', 'None')], [('on', 'False'), ('n', '3')]):
            text = self.one(args)
            self.assertEqual(SG.call_prefix(text, spec), 'complete', text)
            for k in range(len(text)):
                self.assertNotEqual(SG.call_prefix(text[:k], spec), 'broken', repr(text[:k]))

    def test_a_literal_outside_the_type_or_not_rendered_is_broken(self):
        spec = SG.CallSpec(G, {'flag': FLAG}, literals=LIT)
        for args in ([('on', 'None')], [('on', 'yes')], [('on', 'TRUE')], [('on', 'True'), ('n', 'True')]):
            self.assertEqual(SG.call_prefix(self.one(args), spec), 'broken', args)
        self.assertEqual(SG.call_prefix(self.one([('on', 'True')]), SG.CallSpec(G, {'flag': FLAG})), 'broken')   # none read


class PythonGate(unittest.TestCase):
    def test_every_character_prefix_of_valid_code_is_viable(self):
        n = 0
        for s in python_snippets(40):
            compile(s, 'x', 'exec')   # the oracle
            for k in range(1, len(s) + 1, 3):
                self.assertTrue(SG.PyPrefix().feed(s[:k]), repr(s[:k][-200:]))
                n += 1
            self.assertTrue(SG.PyPrefix().close_ok(s))
        self.assertGreater(n, 3000)

    def test_marks_the_line_that_cannot_parse(self):
        # a line inside an open bracket is no logical line's end: its break is read where the bracket's line ends, or at the close
        for code, line in (('x = 1\ny = = 2\nz = 3\n', 2), ('def f(:\n    pass\n', None), ('if x\n    y\n', 1),
                           ('x = 1\n  y = 2\n', 2), ('print("a\n', None), ('x = 0x\n', 1)):
            p = SG.PyPrefix()
            got = None
            for k, ch in enumerate(code):
                if not p.feed(ch):
                    got = code[:k + 1].count('\n')
                    break
            self.assertEqual(got, line, code)
            if line is None:
                self.assertFalse(SG.PyPrefix().close_ok(code))
            else:
                self.assertEqual(SG.py_recheck(''.join(code.splitlines(True)[:line])), 'broken', code)

    def test_incomplete_at_the_close(self):
        self.assertFalse(SG.PyPrefix().close_ok('def f():\n'))
        self.assertTrue(SG.PyPrefix().close_ok('def f():\n    return 1\n'))


# ---- the block reader over an answer, on a stand-in vocabulary of characters ------------------------------------------------------

class CharTok:
    """One token per character (ids are code points), plus `<tool_call>`, `</tool_call>` and `</think>` as one token each."""
    SPECIAL = {'<tool_call>': 1000001, '</tool_call>': 1000002, '</think>': 1000003}

    def __init__(self):
        self.pieces = {v: k for k, v in self.SPECIAL.items()}

    def encode(self, text):
        out, i = [], 0
        while i < len(text):
            for k, v in self.SPECIAL.items():
                if text.startswith(k, i):
                    out.append(v)
                    i += len(k)
                    break
            else:
                out.append(ord(text[i]))
                i += 1
        return out

    def piece(self, t):
        return self.pieces.get(t) or chr(t)


class Pieces(dict):
    def __getitem__(self, t):
        return CT.piece(t)

    def __len__(self):
        return 1 << 21


CT = CharTok()
PIECES = Pieces()


def char_scan(text, spec=None):
    ids = CT.encode(text)
    blocks = SG.scan(ids, PIECES, lambda xs: ''.join(CT.piece(x) for x in xs), CT.SPECIAL['</think>'], call=spec)
    return ids, blocks


class Reader(unittest.TestCase):
    def setUp(self):
        self.spec = SG.CallSpec(G, {'calc': CALC_STRICT}, open_id=CT.SPECIAL['<tool_call>'], close_id=CT.SPECIAL['</tool_call>'])

    def at(self, text, needle):
        return text.index(needle)   # with one token per character, a token's index is its character's

    def test_blocks_found_and_marked(self):
        text = ('I try.\n```json\n{"a": 1,, "b": 2}\n```\nThen\n```python\nx = 1\ny = = 2\n```\nand ```\nraw\n```\n'
                '<tool_call>\n<function=calc>\n<parameter=expr>\n1\n</parameter>\n</function>\n</tool_call>\nok</think>\n'
                '```json\n[1, 2]\n```')
        ids, blocks = char_scan(text, self.spec)
        kinds = [(b['kind'], b['place']) for b in blocks]
        self.assertEqual(kinds, [('json', 'think'), ('python', 'think'), ('fence:bare', 'think'), ('call', 'think'), ('json', 'answer')])
        j, p, bare, c, a = blocks
        # with the char tokens, the special tokens shift nothing before them
        self.assertEqual(j['broken_at'], text.index(',,') + 1)                      # the second comma
        self.assertEqual(p['broken_at'], text.index('y = = 2\n') + len('y = = 2'))  # the line end of the line that cannot parse
        self.assertIsNone(bare.get('broken_at'))
        self.assertIn('two readings', bare['unread'])
        call_at = text.index('<tool_call>')
        self.assertEqual(c['broken_at'], call_at + len('\n<function=calc>\n<parameter=expr>'))   # the `>` after `expr`
        self.assertIsNone(a.get('broken_at'))
        self.assertIsNotNone(a['close_at'])

    def test_valid_blocks_are_not_marked(self):
        text = '```json\n' + json.dumps({'a': [1, {'b': None}]}, indent=2) + '\n```\n```python\ndef f(x):\n    return x\n```\n'
        _, blocks = char_scan(text, self.spec)
        self.assertEqual([b.get('broken_at') for b in blocks], [None, None])
        self.assertTrue(all(b['close_at'] is not None for b in blocks))

    def test_unfinished_at_the_close(self):
        _, blocks = char_scan('```python\ndef f():\n```\n```json\n{"a": \n```\n', self.spec)
        self.assertEqual([b['reason'] for b in blocks], ['the code ends unfinished at the close', 'the JSON ends unfinished at the close'])

    def test_unclosed_is_counted(self):
        _, blocks = char_scan('```json\n{"a": 1', self.spec)
        self.assertIsNone(blocks[0]['close_at'])
        self.assertEqual(SG.summary(blocks)['json think unclosed'], 1)


# ---- the skeleton ------------------------------------------------------------------------------------------------------------------

class Skeleton(unittest.TestCase):
    def test_one_tool_the_open_name_and_first_key(self):
        spec = SG.CallSpec(G, {'calc': CALC})
        self.assertEqual(CS.due('', spec), ['\n<function=calc>\n<parameter=expression>\n'])
        self.assertEqual(CS.due('\n<function=calc>\n<parameter=expression>\n2+', spec), '')   # in the slot: the model's
        self.assertEqual(CS.due('\n<function=calc>\n<parameter=expression>\n2+3 </x>\n</parameter>', spec), ['\n</function>\n</tool_call>'])
        self.assertIsNone(CS.due('\n<func=calc>', spec))   # left the template's form: nothing forced

    def test_several_tools_the_name_is_the_models(self):
        spec = SG.CallSpec(G, {'calc': CALC, 'lookup': LOOKUP})
        self.assertEqual(CS.due('', spec), ['\n<function='])
        self.assertEqual(CS.due('\n<function=look', spec), '')
        self.assertEqual(CS.due('\n<function=lookup>', spec), ['\n<parameter=harbour>\n'])
        self.assertEqual(CS.due('\n<function=lookup>\n<parameter=harbour>\nZ\n</parameter>', spec), ['\n<parameter=field>\n'])
        self.assertIsNone(CS.due('\n<function=lookdown>', spec))

    def test_a_fixed_value_and_an_optional_key_choice(self):
        spec = SG.CallSpec(G, {'scale': SCALE})
        got = CS.due('\n<function=scale>\n<parameter=factor>\n3\n</parameter>', spec)
        self.assertEqual(got, ['\n<parameter=unit>\nm\n</parameter>\n</function>\n</tool_call>',
                               '\n<parameter=unit>\nm\n</parameter>\n<parameter=tags>\n',
                               '\n<parameter=unit>\nm\n</parameter>\n<parameter=note>\n'])

    @unittest.skipUnless(HAVE_TOK, 'MIP_TOK names no tokenizer folder')
    def test_the_close_is_spelled_by_its_own_token(self):
        from transformers import AutoTokenizer
        from tools.igc.token_trie import vocab_pieces
        tok = AutoTokenizer.from_pretrained(TOK_DIR)
        self.assertEqual(td.call_grammar(tok), G)   # the grammar above is the 4B's, read from its template
        pieces = vocab_pieces(tok)
        close = SG.single_id(tok, G.close_mark)
        plan = CS.build_plan(['\n</function>\n</tool_call>', '\n<parameter=note>\n'], pieces, close, G.close_mark)
        ends = [(n, t) for n, e in enumerate(plan.dag.edges) for t, j in e.items() if j == plan.dag.end]
        self.assertIn(close, [t for _, t in ends])
        whole = '\n</function>\n'
        # no node before the end spells `</tool_call>` in pieces: the only edge into the call's last characters is the close token
        d = CS.close_dag(whole + G.close_mark, pieces, close, G.close_mark)
        self.assertEqual(d.edges[len(whole)], {close: len(whole) + 1})


# ---- SY5 at one step, the loop rule, the wire ----------------------------------------------------------------------------------

class FakeRollout:
    def __init__(self):
        self.syntax_soft_counts, self.syntax_soft_log = {}, []


class Soft(unittest.TestCase):
    def reader(self, text):
        spec = SG.CallSpec(G, {'calc': CALC_STRICT}, open_id=CT.SPECIAL['<tool_call>'], close_id=CT.SPECIAL['</tool_call>'])
        sr = SG.SoftReader(FakeRollout(), PIECES, None, CT.SPECIAL['</think>'], spec=spec)
        from tools.igc.stream_detect import Stream
        st = Stream({10}, CT.SPECIAL['</think>'], [sr])
        st.open([])
        for t in CT.encode(text):
            st.push(t)
        return sr, st

    def test_bans_the_breaking_candidates_when_one_fits(self):
        sr, _ = self.reader('<tool_call>\n<function=calc>\n<parameter=expr')
        plan = Plan('', None, 'syntax step', [], 'call', '', ask_next=True)
        got = sr.decide(plan, [(ord('>'), 0.6), (ord('e'), 0.3), (ord('X'), 0.1)])
        self.assertEqual(got.step_ban, (ord('>'), ord('X')))
        self.assertTrue(got.ask_next)
        self.assertEqual(sr.counts['banned steps'], 1)
        self.assertEqual(sr.log[0]['fit'], [ord('e')])

    def test_declined_when_none_fits(self):
        sr, _ = self.reader('<tool_call>\n<function=calc>\n<parameter=expr')
        got = sr.decide(Plan('', None, 'syntax step', [], 'call', '', ask_next=True), [(ord('>'), 0.9), (ord('X'), 0.1)])
        self.assertEqual((got.step_ban, got.ask_next), ((), False))
        self.assertEqual(sr.counts['declined'], 1)
        self.assertIsNone(sr.reader.soft_block())   # the block plan ended; nothing more is asked

    def test_nothing_banned_when_every_candidate_fits(self):
        sr, _ = self.reader('<tool_call>\n<function=calc>\n<parameter=exp')
        plan = Plan('', None, 'syntax step', [], 'call', '', ask_next=True)
        self.assertIs(sr.decide(plan, [(ord('r'), 1.0)]), plan)

    def test_candidates_follow_the_requests_sampler(self):
        self.assertEqual(SG.candidates([(1, 0.9), (2, 0.06), (3, 0.04)]), [1, 2])
        self.assertEqual(len(SG.candidates([(i, 0.01) for i in range(40)])), 20)

    def test_a_loop_action_wins_and_the_block_plan_is_dropped(self):
        from tools.igc.mip_channel import _Answer
        from tools.igc.stream_detect import plan_state
        sr, st = self.reader('<tool_call>\n<function=calc>\n<parameter=expr')
        sr.decide(Plan('', None, 'syntax step', [], 'call', '', ask_next=True), [(ord('>'), 0.6), (ord('e'), 0.4)])
        # the block plan is not the channel's plan: the arbiter sees none, so a loop's action goes on (rule 7)
        self.assertEqual(plan_state(_Answer(), FakeRollout()).kind, 'none')
        st.open(CT.encode('<tool_call>\n<func'))   # the driver cut the text: the stream rebuilds
        self.assertEqual(sr.counts[SG.DROPPED], 1)

    def test_only_in_the_thinking(self):
        sr, _ = self.reader('</think><tool_call>\n<function=calc>\n<parameter=expr')
        self.assertIsNone(sr.reader.soft_block())


class Wire(unittest.TestCase):
    def test_a_block_plan_needs_the_cap(self):
        from tools.igc.mip_channel import ChannelService
        svc = ChannelService([], 0, [], None)
        plan = Plan('', None, 'syntax step', [], 'call', '', ask_next=True)
        self.assertIsNone(svc._gate({'caps': {'bias', 'dag_bias'}}, plan))
        self.assertEqual(svc.counts['syntax refused (no block cap)'], 1)
        self.assertIs(svc._gate({'caps': {'block'}}, plan), plan)

    def test_other_plans_carry_no_new_key(self):
        self.assertEqual((Plan('1', None, 'x', [], '', '1').step_ban, Plan('1', None, 'x', [], '', '1').ask_next), ((), False))


# ---- token-level gates on the 4B's tokenizer --------------------------------------------------------------------------------------

class MatcherSchema(unittest.TestCase):
    def test_objects_lose_their_key_order_and_integers_widen(self):
        # what the matcher reads: an object sub-schema with declared keys becomes any object (the key order is not JSON's; the
        # sub-schema binds at the value's close, jsonschema), an integer a number; nothing else changes, the input is not touched
        cust = {'type': 'object', 'properties': {'a': {'type': 'integer'}, 'b': {'type': 'string'}}, 'required': ['a'],
                'additionalProperties': False}
        s = {'type': 'array', 'items': cust}
        self.assertEqual(SG.matcher_schema(s), {'type': 'array', 'items': {'type': 'object'}})
        self.assertEqual(SG.matcher_schema({'type': ['integer', 'null']}), {'type': ['number', 'null']})
        self.assertEqual(SG.matcher_schema({'anyOf': [cust, {'type': 'integer'}]}), {'anyOf': [{'type': 'object'}, {'type': 'number'}]})
        self.assertEqual(SG.matcher_schema({'type': 'object'}), {'type': 'object'})
        self.assertEqual(s['items']['properties']['a'], {'type': 'integer'})


@unittest.skipUnless(HAVE_TOK, 'MIP_TOK names no tokenizer folder')
class TokenGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from transformers import AutoTokenizer
        cls.tok = AutoTokenizer.from_pretrained(TOK_DIR)
        cls.gr = SG.grammars_for(cls.tok) if HAVE_LLG else None

    def enc(self, s):
        return self.tok.encode(s, add_special_tokens=False)

    @unittest.skipUnless(HAVE_LLG, 'llguidance not installed')
    def test_the_width_is_the_logit_row(self):
        self.assertEqual(self.gr.tok.vocab_size, 248320)

    @unittest.skipUnless(HAVE_LLG, 'llguidance not installed')
    def test_json_every_token_prefix_viable(self):
        n = 0
        for s in json_texts(120, seed=11):
            strict_loads(s)
            ids = self.enc('\n' + s + '\n```\nnext')
            m = self.gr.json_block(self.tok.decode(ids[:1]))   # the block's first token is its lead
            for k, t in enumerate(ids):
                self.assertTrue(m.consume_token(t), repr(self.tok.decode(ids[:k + 1])))
                n += 1
        self.assertGreater(n, 1000)

    @unittest.skipUnless(HAVE_LLG, 'llguidance not installed')
    def test_json_breaks_marked(self):
        for bad in ('{"a": 1,, "b": 2}', '{"a": 01}', '[1 2]', '{a: 1}'):
            ids = self.enc('\n' + bad + '\n```')
            m = self.gr.json_block(self.tok.decode(ids[:1]))
            self.assertFalse(all(m.consume_token(t) for t in ids), bad)

    @unittest.skipUnless(HAVE_LLG, 'llguidance not installed')
    def test_calls_every_token_prefix_viable(self):
        spec = SG.call_spec(self.tok, TOOLS)
        n = 0
        for t in call_texts(spec):
            ids = self.enc(t)
            self.assertEqual(ids[0], spec.open_id)
            m = self.gr.call(spec)
            self.assertIsNotNone(m)
            for k, i in enumerate(ids[1:]):
                self.assertTrue(m.consume_token(i), repr(self.tok.decode(ids[:k + 2])))
                n += 1
            self.assertTrue(m.is_accepting())
        self.assertGreater(n, 400)

    @unittest.skipUnless(HAVE_LLG, 'llguidance not installed')
    def test_the_template_render_reads(self):
        spec = SG.call_spec(self.tok, TOOLS)
        msgs = [{'role': 'user', 'content': 'q'}, {'role': 'assistant', 'content': 'x', 'tool_calls': [
            {'type': 'function', 'function': {'name': 'scale', 'arguments': {'factor': 4, 'unit': 'm', 'tags': ['a', 'b']}}}]}]
        r = self.tok.apply_chat_template(msgs, tools=TOOLS, tokenize=False)
        call = r[r.rindex('<tool_call>'):r.rindex('</tool_call>') + len('</tool_call>')]
        self.assertNotEqual(td.Dispatcher(TOOLS, {}, spec.g).answer(call)['kind'], 'malformed')
        m = self.gr.call(spec)
        self.assertTrue(all(m.consume_token(i) for i in self.enc(call)[1:]))

    def test_python_every_token_prefix_viable(self):
        from tools.igc.token_trie import vocab_pieces  # noqa: F401
        n = 0
        for s in python_snippets(120):
            ids = self.enc(s)
            p = SG.PyPrefix()
            text = ''
            for k in range(len(ids)):
                whole = self.tok.decode(ids[:k + 1])
                self.assertTrue(p.feed(whole[len(text):]), repr(whole[-200:]))
                text = whole
                n += 1
        self.assertGreater(n, 10000)

    def call_block(self, call, tools):
        rec = SG.answer_record(self.tok, self.enc('ok</think>\n\n' + call), self.tok.convert_tokens_to_ids('</think>'), tools)
        self.assertEqual(len(rec['blocks']), 1, call)
        return rec['blocks'][0]

    @staticmethod
    def call(name, args):
        return '<tool_call>\n<function=%s>\n%s</function>\n</tool_call>' % (
            name, ''.join('<parameter=%s>\n%s\n</parameter>\n' % kv for kv in args))

    def test_types_and_required_bind_without_additional_properties(self):
        # SCALE and CALC have no additionalProperties: a key past the schema is allowed (a string value), but a declared key's type and
        # the required keys still bind (the docstring's claim; before 2026-12-03 the open-key alternative took a declared key too)
        # valid by the dispatcher's jsonschema, so never marked: an integer as `5.0` / `1e2` (a number with a zero fractional part),
        # an extra key that extends a declared name (the declared literal and the open-key terminal meet in the lexer)
        for args in ([('factor', '12'), ('unit', 'm')], [('factor', '12'), ('unit', 'm'), ('extra', 'anything at all')],
                     [('unit', 'm'), ('factor', '-3'), ('tags', '["a"]')], [('factor', '5.0'), ('unit', 'm')],
                     [('factor', '1e2'), ('unit', 'm')], [('factor', '2'), ('unit', 'm'), ('factors', 'v'), ('note2', 'w')]):
            t = self.call('scale', args)
            self.assertEqual(td.Dispatcher(TOOLS, {}, SG.call_spec(self.tok, TOOLS).g).answer(t)['kind'] == 'malformed', False, t)
            self.assertIsNone(self.call_block(self.call('scale', args), TOOLS).get('broken_at'), args)
        for name, args in (('scale', [('factor', 'abc'), ('unit', 'm')]), ('scale', [('factor', '1.5'), ('unit', 'm')]),
                           ('scale', [('tags', '"a"'), ('factor', '2'), ('unit', 'm')]),
                           ('scale', [('factor', '2')]), ('calc', []), ('lookup', [('harbour', 'Zorvik')])):
            self.assertIsNotNone(self.call_block(self.call(name, args), TOOLS).get('broken_at'), (name, args))
        # a string-valued key's enum is not held (a string value is any text up to its close): left to the dispatcher's S2
        self.assertIsNone(self.call_block(self.call('scale', [('factor', '2'), ('unit', 'km')]), TOOLS).get('broken_at'))

    def test_an_object_value_takes_its_keys_in_any_order(self):
        from scripts.pc.bfcl_rows import call_reading
        # JSON objects have no key order (RFC 8259 section 4), and the dispatcher's jsonschema reads none; llguidance 1.9.1's `%json`
        # takes the declared properties only in the schema's order (probed 2026-12-04: SY6's 4 false marks, BFCL parallel_142, a valid
        # nested object written in the other order). The order is free for the matcher; the sub-schema still binds at the value's close
        cust = {'type': 'object', 'properties': {'p': {'type': 'string'}, 'q': {'type': 'string'}}}
        tools = [fn('update', {'type': 'object', 'properties': {'id': {'type': 'integer'}, 'obj': cust}, 'required': ['id']}),
                 fn('strict', {'type': 'object', 'properties': {'obj': dict(cust, additionalProperties=False, required=['q'])}}),
                 fn('many', {'type': 'object', 'properties': {'rows': {'type': 'array', 'items': cust}}})]
        for name, args in (('update', [('id', '1'), ('obj', '{"q": "v", "p": "u"}')]),
                           ('update', [('id', '1'), ('obj', '{"other": 2, "p": "u"}')]),
                           ('strict', [('obj', '{"q": "v", "p": "u"}')]),
                           ('many', [('rows', '[{"q": "v", "p": "u"}, {"p": "d"}]')])):
            t = self.call(name, args)
            self.assertEqual(call_reading(self.tok, tools, t), 'ok', t)   # the dispatcher's reading (SY6's)
            self.assertIsNone(self.call_block(t, tools).get('broken_at'), t)
        for name, args in (('update', [('id', '1'), ('obj', '{"q": 5, "p": "u"}')]),
                           ('strict', [('obj', '{"p": "u"}')]),
                           ('strict', [('obj', '{"q": "v", "other": 1}')]),
                           ('many', [('rows', '[{"p": "a", "q": []}]')])):
            self.assertEqual(call_reading(self.tok, tools, self.call(name, args)), 'S2', (name, args))
            self.assertIsNotNone(self.call_block(self.call(name, args), tools).get('broken_at'), (name, args))

    def test_a_missing_required_key_is_marked_where_the_end_begins(self):
        # the first token no continuation completes: the one that commits the text to the call's end with a required key unseen
        spec = SG.call_spec(self.tok, TOOLS)
        text = self.call('scale', [('factor', '2')])
        ids = self.enc(text)
        b = self.call_block(text, TOOLS)
        k = next(k for k in range(1, len(ids) + 1)
                 if SG.call_prefix(self.tok.decode(ids[1:k]), spec) == 'broken')   # the stdlib re-check's first broken token
        self.assertEqual(b['broken_at'] - 3, k - 1)   # `ok`, `</think>`, `\n\n` before the call's open token
        r = SG.BlockReader(__import__('tools.igc.token_trie', fromlist=['x']).vocab_pieces(self.tok), self.tok.decode,
                           self.tok.convert_tokens_to_ids('</think>'), call=spec, grammars=self.gr)
        for t in ids[:k - 1]:
            r.feed(t)
        self.assertFalse(r.fits(ids[k - 1]))   # SY5 would ban it too

    def test_template_literals_are_read_from_the_template(self):
        self.assertEqual(td.template_literals(self.tok), LIT)
        tools = [fn('flag', FLAG)]
        for args in ([('on', 'True')], [('on', 'false')], [('on', 'False'), ('n', 'None')]):
            self.assertIsNone(self.call_block(self.call('flag', args), tools).get('broken_at'), args)
        for args in ([('on', 'None')], [('on', 'yes')], [('on', 'True'), ('n', 'True')]):
            self.assertIsNotNone(self.call_block(self.call('flag', args), tools).get('broken_at'), args)

    def test_scan_on_real_tokens(self):
        text = ('Let me.\n```json\n{"a": [1, 2]]\n```\n```python\nfor i in range(3):\n    print(i)\n```\n<tool_call>\n<function=calc>\n'
                '<parameter=expression>\n1+1\n</parameter>\n</function>\n</tool_call>\nDone.')
        rec = SG.answer_record(self.tok, self.enc(text), self.tok.convert_tokens_to_ids('</think>'), TOOLS)
        self.assertEqual(rec['engine'], 'llguidance' if HAVE_LLG else 'stdlib')
        kinds = [(b['kind'], b.get('broken_at') is not None) for b in rec['blocks']]
        self.assertEqual(kinds, [('json', True), ('python', False), ('call', False)])
        ids = self.enc(text)
        j = rec['blocks'][0]['broken_at']
        self.assertIn(']]', self.tok.decode(ids[:j + 1])[-4:])


# ---- end to end: tir4b against the fake llama-server ------------------------------------------------------------------------------

def _free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    return port


@unittest.skipUnless(HAVE_TOK, 'MIP_TOK names no tokenizer folder')
class EndToEnd(unittest.TestCase):
    """tir4b run against the fake llama-server replaying a stored answer whose call breaks the template: the key `expr` where the
    schema names `expression` (calc, with additionalProperties false). Control: the call is malformed (F3). --call-skeleton: the
    key's wrapper is forced from the schema and the call is right. --syntax-soft (the fake's --block, every dist the stored token and
    `ession`): the `>` after `expr` is banned, the model's other candidate is taken, the call is right. --syntax-count: the blocks
    read, the text the same as control's."""
    @classmethod
    def setUpClass(cls):
        from transformers import AutoTokenizer
        cls.tok = tok = AutoTokenizer.from_pretrained(TOK_DIR)
        cls.d = d = Path(tempfile.mkdtemp(prefix='syntax-e2e-'))
        tools = [fn('calc', CALC_STRICT)]
        cls.row = row = dict(id='sy-e2e-1', suite='arith', question='What is 117 + 902? Give the final answer in \\boxed{}.',
                             answer='1019', tools=tools)
        (d / 'rows.jsonl').write_text(json.dumps(row) + '\n', encoding='utf-8')
        prompt = tok.apply_chat_template([{'role': 'user', 'content': row['question']}], tokenize=False, add_generation_prompt=True,
                                         enable_thinking=True, tools=tools)
        cls.call = ('<tool_call>\n<function=calc>\n<parameter=expr>\n117 + 902\n</parameter>\n</function>\n</tool_call>')
        model = ('I add them.\n```json\n{"a": 1,, "b": 2}\n```\n' + cls.call + '\nSo 1019.\n</think>\n\nThe sum is \\boxed{1019}.')
        out_ids = tok.encode(model, add_special_tokens=False) + [tok.convert_tokens_to_ids('<|im_end|>')]
        ids = dict(id=row['id'], sample=0, prompt_ids=tok.encode(prompt, add_special_tokens=False), out_ids=out_ids)
        (d / 'ids.jsonl').write_text(json.dumps(ids) + '\n', encoding='utf-8')
        alt = tok.encode('ession', add_special_tokens=False)
        cls.alt = alt[0] if len(alt) == 1 else None

    def run_arm(self, name, flags, server=()):
        d = self.d
        port, cport = _free_port(), _free_port()
        env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', PYTHONPATH=str(ROOT))
        srv = subprocess.Popen([sys.executable, str(ROOT / 'scripts' / 'pc' / 'fake_llama_server.py'), '--tok', TOK_DIR,
                                '--ids', str(d / 'ids.jsonl'), '--port', str(port), '--channel', '127.0.0.1:%d' % cport,
                                '--wait-ms', '2000'] + list(server), cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL,
                               stderr=subprocess.STDOUT)
        try:
            for _ in range(120):
                try:
                    urllib.request.urlopen('http://127.0.0.1:%d/health' % port, timeout=2).read()
                    break
                except OSError:
                    time.sleep(0.5)
            res = subprocess.run([sys.executable, str(ROOT / 'tools' / 'igc' / 'tir4b.py'), 'run', '--model', TOK_DIR, '--server',
                                  'http://127.0.0.1:%d' % port, '--rows', str(d / 'rows.jsonl'), '--samples', '1', '--seed', '1',
                                  '--out', str(d / name), '--channel-port', str(cport)] + flags,
                                 cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=900)
        finally:
            srv.terminate()
            srv.wait(30)
        self.assertEqual(res.returncode, 0, res.stderr[-3000:])
        rec, = json.loads((d / name / 'records.json').read_text(encoding='utf-8'))
        return rec

    def test_control_count_skeleton_soft(self):
        ctl = self.run_arm('control', [])
        self.assertEqual(ctl['tool_calls']['malformed'], 1)   # F3 in control: the key `expr` breaks the schema

        cnt = self.run_arm('count', ['--syntax-count'])
        self.assertEqual(cnt['text'], ctl['text'])            # count only: acts on nothing
        blocks = cnt['syntax']['blocks']
        self.assertEqual([(b['kind'], b['broken_at'] is not None) for b in blocks], [('json', True), ('call', True)])
        self.assertEqual(cnt['syntax']['engine'], 'llguidance' if HAVE_LLG else 'stdlib')

        sk = self.run_arm('skeleton', ['--channel', '--call-skeleton'], ['--did'])
        log = sk['tool_calls']['log']
        self.assertEqual([e['kind'] for e in log], ['ok'])    # the schema's key forced: the call is right
        self.assertEqual(log[0]['arguments'], {'expression': '117 + 902'})
        s = log[0]['skeleton']
        self.assertGreater(s['forced'], 0)
        self.assertEqual(s['forced'] + s['model'], s['tokens'])
        self.assertGreaterEqual(sk['call_skeleton']['plans'], 2)   # the open through the key, then the end
        kinds = [k for e in sk['events'] if e.get('what') == 'call skeleton' for k in e.get('kinds', ())]
        self.assertIn('force', kinds)   # the replayed model wrote `>` where the schema's key goes on: software forced it

        if self.alt is None:
            self.skipTest('`ession` is not one token here')
        so = self.run_arm('soft', ['--channel', '--stream-detect', '--syntax-soft'], ['--block', '--alt-ids', str(self.alt)])
        log = so['tool_calls']['log']
        self.assertEqual([e['kind'] for e in log], ['ok'])
        soft = so['syntax_soft']
        bans = [x for x in soft['log'] if x['verdict'] == 'ban']
        self.assertEqual(soft['counts'].get('banned steps'), len(bans))
        # at every step of the call the fake offers `ession` beside the stored token; where it breaks the call it is banned (the
        # stored token taken as before); at one step the stored token itself breaks it (`>` after `expr`) and `ession` fits
        ban, = [x for x in bans if x['cands'][0] in x['banned']]
        self.assertTrue(all(x['chosen'] == x['cands'][0] for x in bans if x is not ban))
        self.assertEqual(ban['kind'], 'call')
        self.assertEqual(ban['chosen'], self.alt)            # the model's other candidate was taken
        self.assertEqual(ban['chosen_recheck'], 'viable')     # the independent re-check of the chosen token
        self.assertNotIn(self.alt, ban['banned'])
        self.assertIn('{"a": 1,, "b": 2}', so['text'])        # a ```json block is counted only, never acted on

        # the flag on, a shim with no `block` cap: refused and counted, the text is control's
        off = self.run_arm('soft-off', ['--channel', '--stream-detect', '--syntax-soft'], [])
        self.assertEqual(off['text'], ctl['text'])
        self.assertFalse(off['syntax_soft']['log'])


if __name__ == '__main__':
    unittest.main()
