"""DK1 atoms: an article (the shape of a `wikimedia/wikipedia` row: id, url, title, text) cut into sentences, each copied as it
stands (extractive, deterministic, no model), with its provenance: article id, title, `source_url` (the row's url), dump, section,
sentence index, and `char_span` = [start, end), the character offsets of the sentence in the article's text (text[start:end] is the
atom; `start` and `end` are also kept as columns of their own).

FIXED BEFORE ANY GOLD IS COMPARED (each with its source):
  sentence split   Bling Fire's `text_to_sentences_and_offsets` (Microsoft, MIT; its own rules for abbreviations, initials and
                   decimals, ruling 6: a library, not a list of our own) run on each line of the text apart. A newline always ends
                   a sentence: in the dump's plain text a line is a paragraph, a heading or a list item, never half a sentence.
                   Leading and trailing whitespace is trimmed from every span; an empty span gives no atom.
  heading          a line whose last character is not terminal punctuation (TERMINAL, from English punctuation: a sentence ends in
                   . ! ? or a closing quote or bracket after one, a list lead in : or ;) and that is not the article's last
                   non-empty line. Its own atom is kept (flag `is_heading`) and it names the section of the lines after it; the
                   lead section is ''. Known gap: a list item with no final stop reads as a heading.
  names_subject    the sentence holds the title's base (the title with a trailing parenthetical qualifier removed, the
                   disambiguation convention of Wikipedia titles) as a whole-token run after SQuAD normalisation
                   (`suite_score.normalize_answer`). Known gap: a sentence that names the subject by a pronoun or a part of the
                   name ("He", "Novak") is not flagged. Kept as a flag on every atom, not a filter: both populations are measured.
  title keys       the normalised title, and its base when that differs: the dump has no redirects, so these are the only
                   aliases the dump itself gives (redirect-like variants derived from the title, nothing added from elsewhere).
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.igc.suite_score import normalize_answer  # noqa: E402

TERMINAL = tuple('.!?:;') + tuple('"\')]”’')
PAREN = re.compile(r'\s*\([^()]*\)\s*$')


def split_sentences(text):
    """[(start, end)] character spans of the sentences of `text`, line by line."""
    import blingfire
    spans, pos = [], 0
    for line in text.split('\n'):
        if line.strip():
            _, offsets = blingfire.text_to_sentences_and_offsets(line)
            for a, b in offsets:
                seg = line[a:b]
                lead = len(seg) - len(seg.lstrip())
                body = seg.strip()
                if body:
                    spans.append((pos + a + lead, pos + a + lead + len(body)))
        pos += len(line) + 1
    return spans


def title_base(title):
    return PAREN.sub('', title).strip() or title


def title_keys(article):
    out, seen = [], set()
    for kind, t in (('title', article['title']), ('title_base', title_base(article['title']))):
        key = normalize_answer(t)
        if key and key not in seen:
            seen.add(key)
            out.append(dict(key=key, kind=kind, article_id=str(article['id'])))
    return out


def _contains(hay, needle):
    return bool(needle) and f' {needle} ' in f' {hay} '


def article_atoms(article, dump):
    text, aid = article['text'] or '', str(article['id'])
    subject = normalize_answer(title_base(article['title']))
    lines = [(m.start(), m.end()) for m in re.finditer(r'[^\n]+', text) if m.group().strip()]
    last_line_start = lines[-1][0] if lines else -1
    heading_lines = {s for s, e in lines if s != last_line_start and not text[s:e].rstrip().endswith(TERMINAL)}
    starts = [s for s, _ in lines]
    atoms, section, li = [], '', 0
    for i, (a, b) in enumerate(split_sentences(text)):
        while li + 1 < len(starts) and starts[li + 1] <= a:
            li += 1
        sent = text[a:b]
        is_heading = bool(starts) and starts[li] in heading_lines
        if is_heading:
            section = sent          # a heading atom carries the section it opens
        atoms.append(dict(atom_id=f'{aid}-{i}', article_id=aid, title=article['title'], dump=dump, section=section,
                          source_url=article.get('url') or '', sent_idx=i, start=a, end=b, char_span=[a, b],
                          is_heading=is_heading,
                          names_subject=_contains(normalize_answer(sent), subject), text=sent))
    return atoms
