"""PY4e --code-ban (modules master plan, ruling 15, developer 2026-12-04: "ban only the value proven false"): after `</think>`, where
the reply writes the answer value, the tokens that would spell a value the box proved false are banned through the request's logit
bias; never a spelling of the box value; nothing forced or inserted. Synthetic only (the toy tokenizer of test_igc_tir4b plus whole
pieces); no model, no engine."""
import unittest

from tools.igc import answer_class, code_check as CC, tir4b
from tools.test_code_check import BOX, CODE, INPUT, QUESTION, record, row
from tools.test_igc_tir4b import IDS, TOK, WideTok
from tools.test_mip_channel import PROMPT

# pieces of a real vocabulary's kind: single characters, and whole runs that cross a value's end (`7}`, `]\n`) or hold several
# characters of it (`'ca`, `[1,`)
WORDS = ["'ca", "'cab", "cab'", "b'", "'bc", "'bca'", '[1,', ' 2]', ']\n', '7}', ' 7', '12', '1.', '.0', '50', ' [/', '"cab"', '"bc',
         ' [1, 2]', '2]', ' 3]', 'returns', ' ==', '5.5', '0x', ' 5']
WIDE = WideTok(WORDS)


def pieces():
    return [WIDE.decode([i]) for i in range(len(WIDE))]


PIECES = pieces()


def ban_of(box, falses, value_repr=None):
    rec = dict(status='ok', value_repr=value_repr or repr(box))
    with_box = dict(rec)
    return CC.CodeBan(with_box, [(repr(f), f) for f in falses], PIECES)


def ids_of(text):
    return {i for i, p in enumerate(PIECES) if p == text}


class Spelling(unittest.TestCase):
    def test_spellings_of_a_value(self):
        self.assertEqual(CC.spellings('cab', "'cab'"), {"'cab'", '"cab"'})
        self.assertEqual(CC.spellings(5), {'5', '5.0'})
        self.assertEqual(CC.spellings(5.0), {'5.0', '5'})
        self.assertEqual(CC.spellings([1, 2], '[1,2]'), {'[1,2]'})
        self.assertEqual(CC.norm_spelling("[ 'a b' , 1 ]"), "['a b',1]")   # the space inside the string stays

    def test_state_of_a_slot_text(self):
        st = CC.spell_state
        self.assertEqual(st(' [1, ', '[1,2]'), 'prefix')
        self.assertEqual(st(' [1, 2]', '[1,2]'), 'done')       # a closing bracket finishes it
        self.assertEqual(st(' 5', '5'), 'prefix')               # `50` could still come
        self.assertEqual(st(' 5}', '5'), 'done')
        self.assertEqual(st(' 50', '5'), 'off')
        self.assertEqual(st(' 5.0', '5'), 'off')
        self.assertEqual(st("'a b", "'ab'"), 'off')            # a space inside a string is part of the value
        self.assertEqual(st("'a b", "'a b'"), 'prefix')

    def test_the_slot_is_after_the_scorers_openers_only(self):
        self.assertEqual(CC.slot_text("\n\n[ANSWER]\nassert f('abc', 1) == 'c"), " 'c")
        self.assertEqual(CC.slot_text('So f returns 7'), ' 7')
        self.assertEqual(CC.slot_text('\\boxed{7'), '7')
        self.assertEqual(CC.slot_text('```python\n7'), '7')
        self.assertEqual(CC.slot_text('[ANSWER]\n7'), '\n7')
        self.assertIsNone(CC.slot_text('The function rotates the string, so 7'))   # free text: no slot


class NeverTheBox(unittest.TestCase):
    """The ban never takes a token that keeps a spelling of the box value open: for every box spelling, at every point of it, every
    piece that writes on along it (or finishes it) is allowed; the false value a prefix of the box value, inside it, sharing its
    start, a value of several tokens, a token crossing the value's end."""
    CASES = [(12, [1]), (12, [2]), ([1, 2], [2]), ([1, 2], [1]), ([1, 3], [1, 2]), ('bca', ['cab']), ('bca', ['bc']),
             ('cab', ['ca']), (5, [5.5]), (50, [5]), (7, [12]), ([1, 2], [[1, 2, 3]]), ('bca', ['b'])]

    def test_no_box_spelling_is_ever_banned(self):
        for box, falses in self.CASES:
            cb = ban_of(box, falses)
            for spelling in cb.box:
                for opener in (' == ', '[ANSWER]\n', '\\boxed{', ' returns '):
                    for i in range(len(spelling)):
                        banned, _, _ = cb.ban('assert f(x)' + opener + spelling[:i] if opener != '[ANSWER]\n' else opener + spelling[:i])
                        for t, p in enumerate(PIECES):
                            ahead = spelling[i:]
                            if p and (ahead.startswith(p) or (p.startswith(ahead) and p[len(ahead):len(ahead) + 1] in ('}', ' ', '\n'))):
                                with self.subTest(box=box, false=falses, spelling=spelling, at=i, piece=p, opener=opener):
                                    self.assertNotIn(t, banned)


def respellings(box_repr):
    """Spellings of one value equal by `==`, made here without code_check (the test's own oracle): the repr; every quote swapped
    (no quote inside a string here); spaces after commas taken out and doubled; a comma before the last closing bracket; every
    integer in it written `n.0`."""
    import re
    out = {box_repr, box_repr.replace("'", '"'), box_repr.replace(', ', ','), box_repr.replace(', ', ',  ')}
    if box_repr[-1:] in ')]' and len(box_repr) > 2 and not box_repr.endswith(',)'):
        out.add(box_repr[:-1] + ',' + box_repr[-1])
    out.add(re.sub(r"(?<![\w.'\"])(\d+)(?![\w.'\"])", r'\1.0', box_repr))
    return out


class EqualSpellings(unittest.TestCase):
    """Advisor's check (2026-12-04): the exemption judged against spellings made outside code_check. No character path of any equal
    spelling of the box value meets a ban, for false values that share its start in another quote, sit inside it, or carry it on."""
    CASES = [(['a', 'b'], [['a', 'c'], ['a']]), (['a', 'b'], [['a', 'bb']]), ((1, 2), [(1, 3), (1,)]), ([1, 2], [[1, 2, 3], [1, 3]]),
             ('ab', ['a', 'abc']), ([[1, 'x'], 2], [[[1, 'y'], 2]]), (3, [30, 3.5]), ([True, 'q'], [[True, 'r']])]

    def test_no_equal_spelling_meets_a_ban(self):
        for box, falses in self.CASES:
            spells = respellings(repr(box))
            for f in falses:   # the false values as the model might write them too: the other quote
                spells_f = {repr(f), repr(f).replace("'", '"')}
                extra = {s[i:i + k] for s in spells | spells_f for i in range(len(s)) for k in range(1, 5)}
                words = sorted(extra - set(PIECES))
                tok = WideTok(WORDS + words)
                pieces = [tok.decode([i]) for i in range(len(tok))]
                for fs in spells_f:
                    cb = CC.CodeBan(dict(status='ok', value_repr=repr(box)), [(fs, f)], pieces)
                    for sp in spells:
                        for i in range(len(sp)):
                            banned, _, _ = cb.ban('== ' + sp[:i])
                            for t in banned:
                                p = pieces[t]
                                with self.subTest(box=box, false=fs, spelling=sp, at=i, piece=p):
                                    self.assertFalse(sp[i:].startswith(p), 'a piece of an equal spelling banned')

    def test_a_dict_or_a_set_is_not_armed(self):
        for box in ({'a': 1, 'b': 2}, {1, 2}, [{'a': 1}]):
            cb = CC.CodeBan(dict(status='ok', value_repr=repr(box)), [("{'a': 3}", {'a': 3})], PIECES)
            self.assertEqual(cb.ban('== ')[2], 'not armed: the box value holds a dict or a set')


class BansTheFalse(unittest.TestCase):
    def test_the_false_value_is_banned_where_it_leaves_the_box(self):
        cb = ban_of('bca', ['cab'])
        got, targets, _ = cb.ban("assert f('abc', 1) == ")
        self.assertTrue(ids_of("'cab") & got and ids_of("'ca") & got)
        self.assertFalse(ids_of("'") & got)                     # the quote is the box value's too
        self.assertFalse(ids_of("'bca'") & got)
        got, targets, _ = cb.ban("assert f('abc', 1) == '")
        self.assertTrue(ids_of('c') & got and ids_of("cab'") & got)
        self.assertFalse(ids_of('b') & got)
        self.assertIn("'cab'", targets)

    def test_the_other_quote_is_the_same_value(self):
        cb = ban_of('bca', ['cab'])
        got, _, _ = cb.ban('== ')
        self.assertTrue(ids_of('"cab"') & got)

    def test_a_token_that_crosses_the_values_end(self):
        cb = ban_of(3, [7])
        got, _, _ = cb.ban('== ')
        self.assertTrue(ids_of('7}') & got and ids_of(' 7') & got and ids_of('7') & got)

    def test_the_false_value_a_prefix_of_the_box_value(self):
        cb = ban_of(12, [1])
        got, _, _ = cb.ban('== ')
        self.assertFalse(ids_of('1') & got or ids_of('12') & got)
        self.assertTrue(ids_of('1.') & got)                     # `1.0` is the false value too
        got, _, why = cb.ban('== 1')
        self.assertFalse(ids_of('2') & got)
        self.assertTrue(ids_of('.') & got and ids_of('.0') & got)

    def test_a_list_of_several_tokens(self):
        cb = ban_of([1, 3], [[1, 2]])
        self.assertFalse(ids_of('[1,') & cb.ban('== ')[0])
        got, _, _ = cb.ban('== [1,')
        self.assertTrue(ids_of(' 2]') & got and ids_of('2') & got and ids_of('2]') & got)
        self.assertFalse(ids_of(' 3]') & got or ids_of('3') & got)

    def test_nothing_without_a_slot_or_a_false_value(self):
        cb = ban_of('bca', ['cab'])
        self.assertEqual(cb.ban('The output is rotated, so ')[2], 'no answer slot open')
        self.assertEqual(cb.ban("== 'b")[2], 'the slot is off every value proved false')
        self.assertEqual(ban_of('bca', []).ban('== ')[2], 'no value proved false')
        self.assertEqual(ban_of('bca', ['bca']).false, [])        # a value equal to the box value is never a false one


class FalseValues(unittest.TestCase):
    THINK = "<think>\nSo f('abc', 1) == 'cab'.\nWait, also f('abc', 1) == 'bca'.\n```python\nf('abc', 1) == 'xyz'\n```\n</think>"

    def test_read_from_the_thinking_the_events_and_the_returns(self):
        rec = record()
        got = CC.false_values(self.THINK + "\n\nassert f('abc', 1) == 'zzz'", [], rec, QUESTION)
        self.assertEqual([s for s, _ in got], ["'cab'"])        # the box value and a fenced line are not read; the reply is not
        ev = [dict(kind=CC.KIND, code_check='check', stated="'qq'"), dict(kind=CC.RETURN_KIND, stated='"rr"'),
              dict(kind=CC.KIND, code_check='check', stated='"bca"'), dict(kind='steered value', stated="'no'")]
        got = CC.false_values(self.THINK, ev, rec, QUESTION)
        self.assertEqual([s for s, _ in got], ["'qq'", '"rr"', "'cab'"])
        self.assertEqual(CC.false_values(self.THINK, ev, record(BOX, status='raised'), QUESTION), [])


class Driver(unittest.TestCase):
    def _rollout(self, think, rec=None, ban=True):
        arm = tir4b.Arm(code_ban=ban)
        arm.code_box = {'cx-1': rec if rec is not None else record()}
        r = tir4b.Rollout(row(), 0, PROMPT, arm, IDS, TOK, seed=1)
        r.take(TOK.encode(think) + [IDS.think_close])
        return r

    def test_the_reply_goes_one_token_a_request_with_the_ban(self):
        r = self._rollout("So f('abc', 1) == 'cab'.\n")
        self.assertEqual(r.phase, 'answer')
        r.take(TOK.encode("\n\n[ANSWER]\nassert f('abc', 1) =="))
        most, _ = r.request()
        self.assertEqual(most, 1)
        bias = r.bias()
        self.assertIsNone(bias)                                  # `==` then nothing yet: no token leaves the box value
        r.take(TOK.encode(' '))
        r.request()
        bias = r.bias()
        self.assertEqual(bias, None)                             # `'` is the box value's start too
        r.take(TOK.encode("'"))
        r.request()
        bias = r.bias()
        c = TOK.encode('c')[0]
        self.assertEqual(bias, {c: tir4b.CODE_BAN_BIAS})        # `'c` leads only to values proved false (the box is `'bca'`)
        self.assertNotIn(TOK.encode('b')[0], bias)
        r.take(TOK.encode('b'))
        ev, = [e for e in r.events if e['kind'] == CC.BAN_KIND]
        self.assertEqual((ev['banned'], ev['ids'], ev['chosen_banned']), (["'cab'"], 1, False))
        self.assertNotIn('value', ev)                            # no value put: the class is untouched
        self.assertEqual(r.dcount['code ban'].get('a step banned'), 1)

    def test_not_armed_without_a_false_value_or_off(self):
        for think, ban in (("So f('abc', 1) == 'bca'.\n", True), ("So f('abc', 1) == 'cab'.\n", False)):
            with self.subTest(think=think, ban=ban):
                r = self._rollout(think, ban=ban)
                r.take(TOK.encode("\n\n[ANSWER]\nassert f('abc', 1) == '"))
                self.assertGreater(r.request()[0], 1)
                self.assertIsNone(r.bias())

    def test_the_class_stays_the_models_own(self):
        r = self._rollout("So f('abc', 1) == 'cab'.\n")
        for ch in "\n\n[ANSWER]\nassert f('abc', 1) == 'bca'\n[/ANSWER]":
            r.request()
            r.bias()
            r.take(TOK.encode(ch))
        r.request()
        r.take([sorted(IDS.ends)[0]])
        self.assertEqual(r.finish, 'stop')
        rec = r.record(lambda row, text: True)
        self.assertEqual(answer_class.classify_answer(rec), answer_class.MODEL_OWN)
        audit = CC.audit([dict(rec, id='cx-1', right=True)], {'cx-1': record()})['right']
        self.assertEqual((audit['ban_answers'], audit['bans_not_false'], audit['ban_token_taken']), (1, 0, 0))
        self.assertGreater(audit['bans_false'], 0)


class Replay(unittest.TestCase):
    """scripts/pc/py4e_replay.py: the first step of a stored reply whose token the ban would take, and the reply's class."""

    def test_walk_and_class(self):
        from scripts.pc import py4e_replay as R
        cb = ban_of('bca', ['cab'])
        head = "\n\n[ANSWER]\nassert f('abc', 1) == "
        ids = [WIDE.encode(c)[0] for c in head] + [1200 + WORDS.index("'cab"), WIDE.encode("'")[0]]
        hit, steps, most = R.walk(cb, WIDE, ids)
        self.assertEqual(hit, len(ids) - 2)                     # the step that writes `'cab`
        right = [WIDE.encode(c)[0] for c in head + "'bca'"]
        self.assertEqual(R.walk(cb, WIDE, right)[0], None)      # the box value's reply: no step taken by the ban
        rec = record()
        falses = [("'cab'", 'cab')]
        for tail, want in (("'cab'", 'false'), ('"bca"', 'box'), ("'zz'", 'other')):
            self.assertEqual(R.reply_class("t</think>" + head + tail, rec, falses), want)
        self.assertEqual(R.reply_class("t</think>\n\nI cannot tell.", rec, falses), 'unread')


class Flags(unittest.TestCase):
    def test_parser_and_refusal(self):
        p = tir4b.parser()
        base = ['run', '--model', 'm', '--rows', 'r', '--out', 'o']
        self.assertTrue(p.parse_args(base + ['--code-ban']).code_ban)
        self.assertFalse(p.parse_args(base).code_ban)
        args = p.parse_args(base + ['--code-ban', '--no-think'])
        with self.assertRaises(SystemExit):
            tir4b.stream_flags(args)


if __name__ == '__main__':
    unittest.main()
