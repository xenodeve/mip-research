"""voice_rule.py: the rule of voice as patterns (AGENTS.md, "The rule of voice", developer 2026-11-26; CLAUDE.md 3b), in one runtime
place. tools/test_rule_of_voice.py checks every fixed string of tools/igc/intervention_texts.py with them; a mechanism that puts text it
did not write itself (MIP-Search's retrieved atom, tools/igc/search_steer.py) checks that text with them before steering it. Moved here
from the test unchanged (2026-12-02), so the test and the runtime read one list.

FORBIDDEN is written from the rule's own text (its four forbidden kinds and its examples "try", "you should", "note that", "the
system", "MIP", "this value is verified", and the master agent's brief: "computed exactly", "verified", "exact and final"), not from
the strings it is run on.
"""
import re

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


def breaks(text, kinds=tuple(FORBIDDEN)):
    """[(kind, pattern)] of the rule's forbidden kinds the text holds (each line read alone for the anchored patterns)."""
    out = []
    for kind in kinds:
        for p in FORBIDDEN[kind]:
            if any(re.search(p, ln, re.I) for ln in text.split('\n') if ln.strip()):
                out.append((kind, p))
    return out
