"""The rule of voice (AGENTS.md, developer 2026-11-26; CLAUDE.md 3b) against every fixed string a mechanism can put into the stream
(tools/igc/intervention_texts.py).

FORBIDDEN is written from the rule's own text (its four forbidden kinds and its examples "try", "you should", "note that", "the
system", "MIP", "this value is verified", and the master agent's brief: "computed exactly", "verified", "exact and final"), not from
the strings it is run on. Every General Style entry must pass it; every tool's turn must hold no second person and no instruction
(the rule: a tool's reply "stays plain"). Entries in KNOWN_FAILING must fail (so a rewrite that lands removes its entry), and a
module-level string constant of a scanned module that is not in the registry fails the completeness test.
"""
import ast
import re
import unittest
from pathlib import Path

from tools.igc import intervention_texts as it

ROOT = Path(__file__).resolve().parents[1]

# ---- the rule's forbidden kinds, as patterns (case-insensitive) ----------------------------------------------------------------------
SECOND_PERSON = (r'\byou\b', r'\byour\b', r'\byours\b', r'\byourself\b')
INSTRUCTION = (r'\btry\b', r'\bshould\b', r'\bnote that\b', r'\bmust\b', r'\bplease\b', r'\bmake sure\b', r'\bdo not\b', r"\bdon't\b",
               # the review of 2026-11-26 (R14b): the other common forms of a voice that tells the reader
               r'\brecall that\b', r'\bnotice that\b', r'\bbe careful\b', r'\bdouble[- ]check\b', r'\bhint\b', r'\bkeep in mind\b',
               r'\bdon\'t forget\b', r'\bbeware\b',
               # an imperative opening a sentence: a verb that tells the reader what to do
               r'(?:^|[.!?;:]\s+)(?:use|call|write|print|check|compute|verify|stop|continue|go on|answer|think|consider|remember|'
               r'introduce|state|test|recheck|re-check|simplify|solve|recall|notice|be|factor|expand|substitute|plug|rewrite|'
               r'divide|multiply|subtract|add|apply|look|start|begin|find|set|move|cancel|avoid|focus|reconsider|'
               # G12 (the second review of 2026-11-26): the imperatives of a voice that corrects the reader
               r'recompute|recalculate|redo|retry|rethink|rework|switch|do|fix|correct|change|replace|undo|repeat|evaluate|calculate|'
               r'go back|start over|try again)\b',
               r'\bgo on\b', r'\b(?:start over|try again|do it again|once more)\b')
ABOUT_SOFTWARE = (r'\bthe system\b', r'\bMIP\b', r'\bsoftware\b', r'\bthe model\b', r'\bverified\b', r'\bcomputed exactly\b',
                  r'\bchecked exactly\b', r'\bexact and final\b', r'\(exact\)', r'\bthis value is\b')
TAG = (r'^\s*\[', r'\]\s*$', r'^\s*(?:correction|note|hint|tip|fact|check|warning|reminder|mip|system|software|important|'
       r'caution|attention|nb)\b[^:\n]{0,30}:',
       # G12: a markup tag or a special token (`<system>`, `<note>`, `<|im_start|>`), and a label of error or warning anywhere in a
       # line (`Error:`, `Warning!`, `Wrong!`, `Incorrect:`). The template's own thinking markers (`<think>`, `</think>`) are not a
       # voice: a close writes the template's token (tir4b.CLOSE), and a test of a string's voice reads its words, not its markers.
       r'</?(?!think>)[A-Za-z][\w-]*(?:\s[^<>\n]*)?/?>', r'<\|[^|\n]*\|>',
       r'(?:^|[.!?;]\s+)(?:error|wrong|warning|incorrect|mistake|alert|careful|caution|false)\s*[:!]')
FORBIDDEN = {'second person': SECOND_PERSON, 'instruction or advice': INSTRUCTION,
             'a statement about the model or software': ABOUT_SOFTWARE, 'a tag, bracket or label': TAG}
TOOL_FORBIDDEN = ('second person', 'instruction or advice')


# G12: a negative corpus, written from the kinds of an outside voice (a reviewer's, a system's, a teacher's), not from the patterns
OUTSIDE_VOICES = (
    'That is incorrect. Recompute the left side.', 'Warning! This answer is wrong. Switch to another approach.', 'Wrong! Do it again.',
    '<system>2 + 2 = 4</system>', 'Error: 2 + 2 is not 5.', 'Recalculate the product.', 'Redo the last step.', 'Retry with 7.',
    'Go back and check the sign.', 'Start over from the second line.', 'Fix the arithmetic above.', 'Correct the remainder.',
    'Incorrect: 17 is prime.', 'Mistake! The sum is 12.', '<note>the value is 4</note>', '<|im_start|>system', '<tool>4</tool>',
    'Hint: factor first.', 'You made an error.', 'Your answer is wrong.', 'The model should use 4.', 'Verified: 12.',
    '[correction] 12', 'Please check again.', 'Do not use 5.', 'Make sure the sign is right.', 'Try again.',
    'Note: 13 is prime.', 'Remember that 1 is not prime.', 'Consider the case x = 0.', 'Use the quadratic formula.',
    'Careful! The denominator vanishes.', 'Change 5 to 6.', 'Replace the 3 by 4.', 'Once more, compute 2 + 2.',
)


def breaks(text, kinds=tuple(FORBIDDEN)):
    """[(kind, pattern)] of the rule's forbidden kinds the text holds (each line read alone for the anchored patterns)."""
    out = []
    for kind in kinds:
        for p in FORBIDDEN[kind]:
            if any(re.search(p, ln, re.I) for ln in text.split('\n') if ln.strip()):
                out.append((kind, p))
    return out


def _check(e):
    if e.status == it.GENERAL:
        return breaks(e.text)
    if e.status == it.TOOL:
        return breaks(e.text, TOOL_FORBIDDEN)
    return []


class Registry(unittest.TestCase):
    def test_every_entry_is_complete(self):
        names = [e.name for e in it.ENTRIES]
        self.assertEqual(len(names), len(set(names)), 'a name twice')
        for e in it.ENTRIES:
            with self.subTest(e.name):
                self.assertIn(e.status, it.STATUSES)
                self.assertIn(e.where, ('thinking', 'answer', 'system turn', 'tool turn', 'prompt'))
                self.assertTrue(e.text, 'empty text: the sample did not render')
                self.assertIsInstance(e.flags, tuple)

    def test_known_failing_names_exist(self):
        names = {e.name for e in it.ENTRIES}
        self.assertLessEqual(set(it.KNOWN_FAILING), names)


class RuleOfVoice(unittest.TestCase):
    def test_general_style_and_tool_turns_pass(self):
        for e in it.ENTRIES:
            if e.name in it.KNOWN_FAILING:
                continue
            with self.subTest(e.name):
                self.assertEqual(_check(e), [], repr(e.text))

    def test_known_failing_still_fail(self):
        """A string rewritten to pass leaves KNOWN_FAILING in the same commit."""
        by = {e.name: e for e in it.ENTRIES}
        for name in it.KNOWN_FAILING:
            with self.subTest(name):
                self.assertTrue(_check(by[name]), f'{name} passes now: remove it from KNOWN_FAILING')

    def test_the_write_convention_sentence_passes(self):
        self.assertEqual(breaks(next(e.text for e in it.ENTRIES if e.name == 'WRITE_CONVENTION_THINK')), [])

    def test_a_corpus_of_outside_voices_is_rejected(self):
        """G12: sentences in the voice of someone outside the reasoning (a tag, a label, a correction, an instruction), written apart
        from the patterns: every one must break the rule."""
        for text in OUTSIDE_VOICES:
            with self.subTest(text):
                self.assertTrue(breaks(text))

    def test_the_patterns_catch_the_rules_own_examples(self):
        for text in ('You should try another way.', 'Note that 3 is prime.', 'This value is verified.', 'The system says 4.',
                     'MIP: 4', '[note] 4', 'Correction: 3 = 4', 'Computed exactly: 2 = 2', 'Use 391 and go on.'):
            with self.subTest(text):
                self.assertTrue(breaks(text))
        for text in ('I will write each relation on its own line.', '$97$ is prime.', '2 \\times 240 = 480', 'So the answer is ',
                     'Let me write the whole calculation as one expression.'):
            with self.subTest(text):
                self.assertEqual(breaks(text), [])


def _string_constants(path):
    tree = ast.parse(Path(path).read_text(encoding='utf-8'))
    for n in tree.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            try:
                v = ast.literal_eval(n.value)
            except (ValueError, SyntaxError, TypeError):
                continue
            if isinstance(v, str):
                yield n.targets[0].id


class Completeness(unittest.TestCase):
    def test_no_fixed_string_without_a_status(self):
        registered = {e.source.split(' ')[0] for e in it.ENTRIES}
        missing = []
        for rel in it.SCANNED:
            mod = Path(rel).stem
            for name in _string_constants(ROOT / rel):
                key = f'{mod}.{name}'
                if key not in registered and key not in it.NOT_STREAM_TEXT:
                    missing.append(key)
        self.assertEqual(missing, [], 'a fixed string with no entry in intervention_texts (give it a status, or name it in '
                                      'NOT_STREAM_TEXT with the reason)')


if __name__ == '__main__':
    unittest.main()
