"""DK1's question-only title key: candidate title spans read from the question's text alone (plan docs/plans/2026-12-02-modules-
master-plan.md, DK1; ruling 12: the query is software's). A live stream has the question, never PopQA's `subj` column, so this is the
key a live arm can have. CPU, no model, no store: the spans are looked up in the title keys by tools/dk1/measure.py.

FIXED BEFORE ANY GOLD IS COMPARED, and written without reading any Search row (each rule with its source, every word list a closed
class of English grammar named beside it):
  quoted          a span inside double quotes, straight or curly (English orthography: quotation marks set off a title or a name
                  used as such). Curly single quotes are not read: the right one is also the apostrophe.
  possessor       the words before a possessive `'s` / `’s` / `s'`, back to the nearest boundary word (WH, AUX, a preposition):
                  the possessor names the thing whose property is asked.
  of_complement   the words after the last `of`, to the end of the sentence (the argument of a relation noun: "the capital of X").
  aux_complement  in a wh-question, the words after the first auxiliary that follows the wh-word, to the end, cut at a
                  possessive; and, when that span has more than one word and ends in a word in lower case, the span without it too
                  (subject-auxiliary inversion: "was X born", the main verb comes last; with no lexicon, a final lower-case word may
                  as well be the name's own, so both spans are looked up).
  capitalised     maximal runs of capitalised words (proper nouns are capitalised in English), bridged by CONNECTORS between two
                  capitalised words (headline style lowercases articles, coordinating conjunctions and short prepositions; name
                  particles are lowercase); the bridged run and its connector-free pieces are both candidates. A numeral directly
                  after a capitalised word continues the run (numbered names). A sentence's first word is capitalised by the
                  sentence rule, so its capital says nothing: it is dropped from a run when it is a WH word, an AUX or a
                  preposition (closed classes); any other first word is kept (a question may begin with a name).
Words are the question split on white space, punctuation stripped at both ends; a word followed by `.`, `?` or `!` ends a sentence
(an abbreviation such as `Dr.` too: no lexicon of abbreviations, so a name after one is split there).
A span whose SQuAD-normalised key is empty is dropped; a span seen already (by key) is not repeated. No count, length or rank
threshold: every span is an exact key lookup, and the arm ranks the union of the matched articles' atoms by BM25 on the question.
"""
import re
import unicodedata

from tools.igc.suite_score import normalize_answer

WH = frozenset('what which who whom whose where when why how'.split())                     # English interrogative words
AUX = frozenset(('am is are was were be been being do does did has have had '               # English auxiliaries and copulas
                 'can could will would shall should may might must').split())
PREPOSITIONS = frozenset('of in on at to by from with for into about'.split())               # short prepositions (headline style)
CONNECTORS = (frozenset('a an the and or nor but'.split()) | PREPOSITIONS                    # articles, coordinating conjunctions
              | frozenset('de da di du del della der den van von la le'.split()) | {'&'})   # name particles
QUOTES = (re.compile(r'"([^"]+)"'), re.compile('“([^”]+)”'))
POSSESSIVE = re.compile("^(?P<base>.+?)(?:['’]s|(?P<plural>s)['’])$")


def _strip(word):
    """The word without punctuation at either end (Unicode category P*), apostrophes of a possessive kept for POSSESSIVE."""
    i, j = 0, len(word)
    while i < j and unicodedata.category(word[i]).startswith('P'):
        i += 1
    while j > i and unicodedata.category(word[j - 1]).startswith('P') and word[j - 1] not in "'’":
        j -= 1
    return word[i:j], word[j:]


def _tokens(question):
    """[(word, possessive, sentence_start, sentence_end)] over the question's whitespace-split words."""
    out, start = [], True
    for raw in question.split():
        word, tail = _strip(raw)
        m = POSSESSIVE.match(word)
        poss = bool(m)
        if poss:
            word = m.group('base') + ('s' if m.group('plural') else '')
        word = word.rstrip("'’")
        end = any(c in '.?!' for c in tail)
        if word:
            out.append((word, poss, start, end))
        start = end
    return out


def _cap(word):
    first = next((c for c in word if c.isalpha()), '')
    return bool(first) and first.isupper()


def _capitalised(toks):
    spans = []
    i, n = 0, len(toks)
    while i < n:
        w, poss, start, end = toks[i]
        if not _cap(w) or (start and w.lower() in WH | AUX | PREPOSITIONS):
            i += 1
            continue
        run, pieces, piece = [w], [], [w]
        j, stop = i + 1, poss or end
        while j < n and not stop:
            x, xposs, _, xend = toks[j]
            if _cap(x) or (x[0].isdigit() and piece):
                run.append(x)
                piece.append(x)
                stop = xposs or xend
                j += 1
            elif x.lower() in CONNECTORS and j + 1 < n and _cap(toks[j + 1][0]) and not xposs and not xend:
                pieces.append(piece)
                piece = []
                run.append(x)
                j += 1
            else:
                break
        pieces.append(piece)
        spans.append(' '.join(run))
        spans += [' '.join(p) for p in pieces if p and len(pieces) > 1]
        i = j
    return spans


def _boundary(word):
    w = word.lower()
    return w in WH or w in AUX or w in PREPOSITIONS


def _sentence(toks):
    """The first sentence holding a wh-word (the question), as tokens; else all of them."""
    sents, cur = [], []
    for t in toks:
        cur.append(t)
        if t[3]:
            sents.append(cur)
            cur = []
    if cur:
        sents.append(cur)
    return next((s for s in sents if any(t[0].lower() in WH for t in s)), toks)


def question_spans(question):
    """[(span, rule)] in rule order (quoted, possessor, of_complement, aux_complement, capitalised), each key once."""
    toks = _tokens(question)
    words = [t[0] for t in toks]
    found = []
    for rx in QUOTES:
        found += [(m.group(1).strip(), 'quoted') for m in rx.finditer(question)]
    for j, (w, poss, _, _) in enumerate(toks):
        if poss:
            i = max((k for k in range(j) if _boundary(words[k])), default=-1)
            found.append((' '.join(words[i + 1:j + 1]), 'possessor'))
    q = _sentence(toks)
    qw = [t[0] for t in q]
    ofs = [k for k, w in enumerate(qw) if w.lower() == 'of']
    if ofs:
        tail = q[ofs[-1] + 1:]
        cut = next((k for k, t in enumerate(tail) if t[1]), None)
        found.append((' '.join(t[0] for t in (tail if cut is None else tail[:cut + 1])), 'of_complement'))
    wh = next((k for k, w in enumerate(qw) if w.lower() in WH), None)
    if wh is not None:
        aux = next((k for k in range(wh + 1, len(qw)) if qw[k].lower() in AUX), None)
        if aux is not None:
            tail = q[aux + 1:]
            cut = next((k for k, t in enumerate(tail) if t[1]), None)
            if cut is not None:
                tail = tail[:cut + 1]
            found.append((' '.join(t[0] for t in tail), 'aux_complement'))
            if cut is None and len(tail) > 1 and tail[-1][0] == tail[-1][0].lower():
                found.append((' '.join(t[0] for t in tail[:-1]), 'aux_complement'))
    found += [(s, 'capitalised') for s in _capitalised(toks)]
    out, seen = [], set()
    for span, rule in found:
        key = normalize_answer(span)
        if key and key not in seen:
            seen.add(key)
            out.append((span, rule))
    return out
