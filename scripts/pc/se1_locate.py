"""SE1 (a), the locating rule (modules master plan, SE1; written and committed before any `tokprob` field of first pass F was read).

Where, in one answer, the detector of MIP-Search reads the token probabilities: the first token of the first name the thinking
proposes as the answer. Found from the text alone, and placed on the stored token ids (no re-tokenizing).

The rule, stated without a set:
1. A proposed name is a span the thinking marks as a value by emphasis, `**...**` (Markdown bold: the notation chat models write a
   candidate in), that is not
   - a label: its text ends with `:` or a `:` follows the closing marks (`**Identify the subject:**`, `**Director**:`);
   - a question: its text ends with `?`;
   - the question's own words: every word of it, normalised, is a word of the question (the subject's title, the relation named);
   - function words only (`**not**`, `**the**`), or empty once normalised.
2. The first proposed name is the first such span in the thinking (the text before the first `</think>`). Its moment is the first
   occurrence of its text in the thinking, on word boundaries and ignoring case: the model may have written the name plainly before
   it bolded it, and the detector must read where the name was first written.
   Revision 1 (below, `proposed_names`): the possessive off the question's words, and the value after a line-start label made only
   of the question's words (`Director: X? No.`) as a second form of proposal; the earliest of both forms is the first name.
3. An answer with no such span has no proposed name; such answers are counted, never given a moment by another rule.
4. For an answer that committed a value (the Search plan's 1.3): right, the gold alias the rule matched in a committed statement;
   wrong, the API reader's `value`; each placed at its first occurrence in the thinking the same way; not found is counted.

The first repeated line, for the lead: the first line of the thinking, at least `line_back`'s `shortest` tokens long (12, the engine
check's own constant, tools/igc/external_score.py), whose text equals an earlier line's; lines split at the newlines of the
decoded text (no token id assumed). Its position is the token index where that repeated line starts.

The rule read on text alone before it was frozen (tune side only, the first 30 tune-side questions with a stuck seed-0 answer in the
draw's hash order, no tokprob read): before revision 1, 19 of 30 had a first name, 9 of them a candidate for the value asked;
after it (frozen), 21 of 30 have one (9 none): 12 a candidate for the value asked, 6 an entity named to tell the subject apart
(the work's director or artist for another relation), 2 the kind of work the subject is (a medium or a release year, for a genre question), 1 a label's
value that is no name; 1 of the 21 has an earlier plain candidate the rule does not see (`by X` in a sentence).

Pre-registered with the rule, before any tokprob field is read (scripts/pc/se1_detect.py carries them out):
- Labels per answer, never pooled: stuck (finish `stuck`, no reply); stopped right (the API reader `same`: the corrected score
  after Q1); stopped wrong (reader `different` with a value); hedged and declined counted apart. Per question: the two seeds
  disagree when their first names differ once normalised, or one has a name and the other none.
- Features at the first token of the first proposed name: p (the sampled token's probability, raw softmax before temperature), the
  margin p1 - p2 of the top 64, the entropy h, the mass outside the top 64 (1 - their sum). Low p, low margin, high h and high
  outside mass read as low confidence; each feature is read alone.
- Per set (PopQA, SimpleQA), never pooled: the positive class is an answer that did not end right (stuck or stopped wrong), the
  negative a stopped-right answer. The threshold of each feature is chosen on the tune side only, at the point that maximises
  coverage of positives minus false marks on negatives as shares (Youden's J). Cost argument: no retrieval is measured yet, so a
  false mark costs at most the right answer it steps back from (ruling 2026-12-02) and a miss costs the wrong answer it leaves;
  one unit each. AUROC is reported on tune. The check side is read once, at the tune threshold: coverage per shape (stuck, the
  loop; stopped wrong, the confident stop), false marks on right answers, precision beside the set's base rate, and lift.
- Lead: on a marked stuck answer, the token index of the first repeated line less the token index of the name (negative when the
  name comes after the loop began); stuck answers with no repeated line are counted.
- Names in stuck answers (SE1 (d)): on the questions where a gold alias stands in some proposed name of a stuck answer, every
  proposed name's first occurrence, right (gold) against wrong, by the same four features, counted by distinct questions.
- The moment of 1.3 (the committed value's first occurrence) is reported beside the first-name moment for stopped answers, with
  how often the two fall on one token.

Model-dependent parts (AGENTS.md, "Deep, and still for every model"): the bold marks are how this model (and most chat models)
writes a candidate; a model that does not emphasise gives "no proposed name", which is counted, so the rule's reach is reported
beside every number. The token map needs the model's tokenizer (byte-level BPE, read from its own tokenizer.json).
"""
import re

from tools.igc.external_score import line_back
from tools.igc.suite_score import FUNCTION_WORDS, committed_statements, normalize_answer

LINE_SHORTEST = line_back.__defaults__[0]   # 12: line_back's `shortest`

BOLD = re.compile(r'\*\*(?=\S)(.+?)(?<=\S)\*\*')


def thinking_of(text):
    i = text.find('</think>')
    return text if i < 0 else text[:i]


# Revision 1 (the one allowed, 2026-12-02, after reading 30 tune-side stuck answers' text, no tokprob): (i) the question's words are
# read with the English possessive taken off (`Burton's` is the word `Burton`); (ii) a second form of proposal: the value written
# after a line-start label made only of the question's words (`Director: X? No.`), the form in which a candidate is often first
# written plainly before any name is bolded.
POSSESSIVE = re.compile(r"(\w)['’]s\b")
LABEL_LINE = re.compile(r'^[ \t]*(?:[-*+•][ \t]+|\d+[.)][ \t]+)?[*_]*([^:\n*_]{1,40}?)[*_]*:[*_]*[ \t]+(.+)$', re.M)
VALUE_END = re.compile(r'[?;(\n]|(?<!\b[A-Z])\.(?:\s|$)')   # a point after an initial (`D. Guay`) does not end the value


def _question_words(question):
    return set(normalize_answer(POSSESSIVE.sub(r'\1', question)).split())


def _is_name(name, qwords):
    words = normalize_answer(name).split()
    return bool(words) and not all(w in qwords for w in words) and not all(w in FUNCTION_WORDS for w in words)


def proposed_names(thinking, question):
    """Every proposed name of the thinking, in order: [(char index of the name, name text)]: the bold spans (rule 1) and the values
    after a label of the question's words (revision 1)."""
    qwords = _question_words(question)
    out = []
    for m in BOLD.finditer(thinking):
        name = m.group(1).strip()
        if name.endswith(':') or thinking[m.end():m.end() + 1] == ':' or name.endswith('?'):
            continue
        if _is_name(name, qwords):
            out.append((m.start(1), name))
    for m in LABEL_LINE.finditer(thinking):
        label = normalize_answer(m.group(1)).split()
        if not label or not all(w in qwords for w in label):
            continue
        start = m.start(2)
        while start < m.end(2) and thinking[start] in '*_ ':
            start += 1
        end = VALUE_END.search(thinking, start)
        name = thinking[start:end.start() if end else m.end(2)].strip().strip('*_ ').strip()
        if name and _is_name(name, qwords):
            out.append((start, name))
    return sorted(out)


def first_occurrence(text, value):
    """The char index of the first occurrence of `value` in `text`, ignoring case, on word boundaries where the value begins or ends
    with a word character; None when absent or empty."""
    value = (value or '').strip()
    if not value:
        return None
    pat = re.escape(value)
    if re.match(r'\w', value):
        pat = r'(?<!\w)' + pat
    if re.search(r'\w$', value):
        pat += r'(?!\w)'
    m = re.search(pat, text, flags=re.IGNORECASE)
    return m.start() if m else None


def first_name_moment(text, question):
    """(name, char index of its first occurrence in the thinking) of the first proposed name, or None."""
    thinking = thinking_of(text)
    names = proposed_names(thinking, question)
    if not names:
        return None
    at, name = names[0]
    first = first_occurrence(thinking, name)
    return name, at if first is None or first > at else first


def matched_alias(text, aliases):
    """The gold alias the kqa rule matched in the reply's committed statements (the first that stands there), or None."""
    for st in committed_statements(text):
        words = normalize_answer(st).split()
        for alias in aliases:
            want = normalize_answer(alias).split()
            if want and any(words[i:i + len(want)] == want for i in range(len(words) - len(want) + 1)):
                return alias
    return None


def name_is_gold(name, aliases):
    """A proposed name is right when a gold alias, normalised, stands in it on word boundaries."""
    words = normalize_answer(name).split()
    for alias in aliases:
        want = normalize_answer(alias).split()
        if want and any(words[i:i + len(want)] == want for i in range(len(words) - len(want) + 1)):
            return True
    return False


# --- token positions --------------------------------------------------------------------------------------------------------------

def _byte_decoder():
    """GPT-2's byte-level map (printable unicode stand-ins back to bytes), as byte-level BPE vocabularies write tokens."""
    bs = list(range(ord('!'), ord('~') + 1)) + list(range(ord('¡'), ord('¬') + 1)) + list(range(ord('®'), ord('ÿ') + 1))
    cs = bs[:]
    n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return {chr(c): b for c, b in zip(cs, bs)}


BYTE_DECODER = _byte_decoder()


def token_byte_starts(ids, id_to_token, special=frozenset()):
    """The byte offset where each token starts in the decoded text, and the total length. `special` holds the ids decoded as their
    own string (added tokens such as `</think>`)."""
    starts, at = [], 0
    for t in ids:
        starts.append(at)
        s = id_to_token(t)
        at += len(s.encode('utf-8')) if t in special else len(s)   # a byte-level token writes one stand-in character per byte
    return starts, at


def token_at_char(text, char_index, starts):
    """The index of the token holding the character at `char_index` of `text` (the text the tokens decode to)."""
    b = len(text[:char_index].encode('utf-8'))
    lo, hi = 0, len(starts) - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if starts[mid] <= b:
            lo = mid
        else:
            hi = mid - 1
    return lo


def first_repeated_line(text, starts, end=None, shortest=LINE_SHORTEST):
    """The token index where the first line of text[:end] (split at newlines of the decoded text, so no token id is assumed) that is
    at least `shortest` tokens long and repeats an earlier line exactly starts; None when no line repeats. `starts` from
    `token_byte_starts` of the tokens `text` decodes from."""
    seen, at = set(), 0
    for line in (text if end is None else text[:end]).split('\n'):
        a, at = at, at + len(line) + 1
        if not line.strip():
            continue
        t0, t1 = token_at_char(text, a, starts), token_at_char(text, a + len(line) - 1, starts)
        if t1 - t0 + 1 < shortest:
            continue
        if line in seen:
            return t0
        seen.add(line)
    return None
