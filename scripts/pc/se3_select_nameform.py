"""SE3d, 2026-12-05 (third pass): the name-form tie, the forms by which an article's opening sentence names its subject E counted
as E, combined with the clean article predicates (P1, P3, P4) and the sentence rules. DEV half only (76 q). CPU, no model.

THE CASE (from the structure of an encyclopedia lead, not from rows): an encyclopedia article opens by naming its subject, often in a
fuller or other form than the title (a full personal name, a native spelling, a longer official name: Wikipedia's Manual of Style,
MOS:FIRST, the first sentence says what the subject is, the title restated in bold, MOS:BOLDTITLE; cited by section name, the
text not quoted), in the form
"NAME (dates, other names) is / was a ...", the English definitional sentence whose verb is a form of BE. Later sentences name E by
that form, by the title, or (for a person) by the surname alone (MOS:SURNAME: after the first mention a person is referred to
by surname). DK1's `names_subject` reads only the title's base (tools/dk1/atoms.py), so a sentence naming E by its lead
form is not flagged.

THE FORMS (fixed before this script's first run; each from the store's own atom table, nothing added from outside; the dump has no
redirects, tools/dk1/atoms.py "title keys", so redirects are not a source):
  T      the title's base (atoms.title_base), as `names_subject` already reads it.
  L      the lead form: the article's first non-heading sentence cut at the first of: an opening bracket `(`, a comma, or a word of
         BE's closed class (is was are were be been being; English grammar) or `refers` (the disambiguation lead "X refers to");
         SQuAD-normalised (suite_score.normalize_answer, the same path `names_subject` uses). ANCHORED: kept only when it shares a
         word with T (else it is not a form of E: the lead opened otherwise, e.g. "In 1990, ..."), and only when it has at most
         LEAD_MAX words (a name form is short; the cut can fail to fire and leave a clause: bound 8, the length of a long personal
         name with titles, e.g. a regnal name with two epithets; a cost bound, not fitted).
  S      the surname variant, scored APART (the part-name form where wrong ties come from): the last word of T and of L when that
         word is not one of English's closed classes (select.closed) and has at least 3 letters (a one- or two-letter last word is
         an initial or a numeral, not a surname).
  A sentence NAMES E under a variant when, normalised, it holds any of that variant's forms as a whole-token run (atoms._contains).
  Variants: TL = T or L (a strict superset of `names_subject`, asserted per atom), TLS = T or L or S.
SENTENCE RULES inside the chosen article, over the pool = non-heading sentences naming E under the variant:
  R_rel     the pool's sentence holding every relation word (select.relation_terms, se3_select_stages.derived), best BM25 first.
  R_first   the article's first non-heading sentence (the tie does not change it; listed for the guard below).
  G_rel     the strict guard, counted APART: an atom is given only if the sentence holds every relation word of the question (the
            relation word or its agent-noun derivation). R_rel satisfies it by construction; R_first + G_rel is scored as its own cell.
ARTICLE predicates as se3_select_stages.py: P1 (the question's maximal keyed spans key one article), P3 (the live dk1 atom lies in a
keyed article), P4 (P1 and P3). The live atom is the 2026-12-03 dev replay's (dev only).
CEILING (the tie only widens the sentence pool, so no sentence rule with the relation guard can give more gold than this): per
predicate, the questions whose article holds a sentence with gold and every relation word, in ANY sentence (and, for scale only, not
a rule, with any one relation word); and POOLED, the same over every keyed article (the store's ceiling with no article stage).
BINS (the 76 dev q, each bin naming the change it needs): no keyed article; then, for one keyed article and for several apart (several
needs entity disambiguation), over every keyed article: no gold in any sentence; gold present but in no sentence holding the relation;
gold reachable (a sentence with gold and the relation).
GATE as SE3d: 0 wrong and 0 no_exact, at least 10 atoms given on dev before the held-out 83 is read. Printed and written: counts only.

    python -I scripts/pc/se3_select_nameform.py
"""
import os

os.environ['CUDA_VISIBLE_DEVICES'] = ''
if os.environ.get('MIP_EXPR_DEVICE') == 'cuda':
    os.environ.pop('MIP_EXPR_DEVICE')

import argparse  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import sys  # noqa: E402
from collections import Counter  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.pc.se3_fork_read import whole  # noqa: E402
from scripts.pc.se3_select_diagnose import load_half  # noqa: E402
from scripts.pc.se3_select_stages import AGENT, FETCH, derived, kind  # noqa: E402

WORK = Path('C:/Users/xenod/mip-work')
BE = frozenset('is was are were be been being refers'.split())   # BE's closed class (English grammar) + the "refers to" lead
LEAD_MAX = 8      # see THE FORMS, L
SURNAME_MIN = 3   # see THE FORMS, S
COLS = ['atom_id', 'article_id', 'sent_idx', 'text', 'is_heading', 'names_subject', 'title']
CUT = re.compile(r'[(,]')


def lead_form(first_sentence, title_base_norm):
    """The normalised lead form L of an article's first non-heading sentence, or None (THE FORMS, L)."""
    from tools.igc.suite_score import normalize_answer
    head = CUT.split(first_sentence or '', 1)[0]
    out = []
    for w in head.split():
        if w.lower().strip('"\'') in BE:
            break
        out.append(w)
    form = normalize_answer(' '.join(out))
    ws = form.split()
    if not ws or len(ws) > LEAD_MAX or not set(ws) & set(title_base_norm.split()):
        return None
    return form


def surnames(forms, closed_words):
    out = set()
    for f in forms:
        ws = f.split() if f else []
        if len(ws) >= 2 and len(ws[-1]) >= SURNAME_MIN and ws[-1] not in closed_words:
            out.add(ws[-1])
    return out


def name_forms(rows, title):
    """{'TL': forms, 'TLS': forms} for an article's rows (THE FORMS)."""
    from tools.dk1.atoms import title_base
    from tools.igc.suite_score import normalize_answer
    t = normalize_answer(title_base(title))
    nh = sorted((r for r in rows if not r['is_heading']), key=lambda r: r['sent_idx'])
    lf = lead_form(nh[0]['text'], t) if nh else None
    tl = {f for f in (t, lf) if f}
    closed_words = {w.lower() for w in CLOSED_PLAIN}
    return {'TL': tl, 'TLS': tl | surnames(tl, closed_words)}, lf


# English closed classes, unstemmed (select.closed() holds stems; a surname is compared as a plain normalised word)
CLOSED_PLAIN = None


def names(text, forms):
    from tools.dk1.atoms import _contains
    from tools.igc.suite_score import normalize_answer
    n = normalize_answer(text or '')
    return any(_contains(n, f) for f in forms)


def main():
    global CLOSED_PLAIN
    ap = argparse.ArgumentParser()
    ap.add_argument('--split', default=str(WORK / 'search/se3-select-split.json'))
    ap.add_argument('--rows', default=str(WORK / 'sets-rows/search/first-pass.jsonl'))
    ap.add_argument('--store', default=str(WORK / 'wiki/dk1-store'))
    ap.add_argument('--live', default=str(WORK / 'search/se3-select-replay.dev.jsonl'))
    ap.add_argument('--out', default=str(ROOT / 'results/modules-1201/se3-retriever-nameform-dev.json'))
    a = ap.parse_args()
    import pyarrow.dataset as ds
    from tools.dk1 import select as SEL
    from tools.dk1.store import Store
    from tools.igc import search_steer as SS
    CLOSED_PLAIN = SEL.WH | SEL.AUX | SEL.PREPOSITIONS | SEL.CONNECTORS | SEL.DETERMINERS | SEL.PRONOUNS
    rows = load_half(a.split, a.rows, 'dev')
    live = {}
    for line in Path(a.live).read_text(encoding='utf-8').splitlines():
        if line.strip():
            y = json.loads(line)
            live[y['id']] = y['dk1'].get('atom_id')
    store = Store(a.store)
    C, D, B = Counter(), Counter(), Counter()
    for x in rows:
        q, al = x['question'], list(x['answer'])
        keyed = SEL.keyed_spans(store, q)
        arts = sorted({str(i) for _, _, ids in SEL.maximal(keyed) for i in ids})
        if not arts:
            B['no keyed article'] += 1
            continue
        by = {}
        for r in store.atoms.to_table(columns=COLS, filter=ds.field('article_id').isin(arts)).to_pylist():
            by.setdefault(str(r['article_id']), []).append(r)
        la = live.get(x['id'])
        lart = SS.article_of(SS.Atom(la, '')) if la else None
        preds = {}
        if len(arts) == 1:
            preds['P1'] = arts[0]
            if lart == arts[0]:
                preds['P4'] = arts[0]
        if lart in arts:
            preds['P3'] = lart
        terms = SEL.relation_terms(q, [s for s, _, _ in keyed])

        def holds(text):
            st = derived(SEL.words(text))
            return bool(terms) and all(t in st or any(t.endswith(s) and t[:-len(s)] in st for s in AGENT) for t in terms)

        def holds_any(text):
            st = derived(SEL.words(text))
            return any(t in st or any(t.endswith(s) and t[:-len(s)] in st for s in AGENT) for t in terms)

        gold = lambda r: any(whole(' '.join(r['text'].split()), al_) for al_ in al)  # noqa: E731
        nh = [r for v in by.values() for r in v if not r['is_heading']]   # every keyed article pooled
        lab = 'one keyed article' if len(arts) == 1 else 'several keyed articles'
        if not any(gold(r) for r in nh):
            B[f'{lab}, no gold in any sentence'] += 1
        elif not any(gold(r) and holds(r['text']) for r in nh):
            B[f'{lab}, gold in no sentence holding the relation'] += 1
        else:
            B[f'{lab}, gold reachable (gold and relation in one sentence)'] += 1
        C['POOLED every keyed article | ceiling: a sentence with gold and every relation word'] += any(
            gold(r) and holds(r['text']) for r in nh)
        for p, art in preds.items():
            rs = sorted(by.get(art, []), key=lambda r: r['sent_idx'])
            if not rs:
                continue
            nh = [r for r in rs if not r['is_heading']]
            forms, lf = name_forms(rs, rs[0]['title'])
            C[f'{p} | articles'] += 1
            C[f'{p} | lead form kept (L)'] += lf is not None
            C[f'{p} | ceiling: a sentence with gold and every relation word'] += any(gold(r) and holds(r['text']) for r in nh)
            C[f'{p} | ceiling (looser, not a rule): a sentence with gold and any one relation word'] += any(
                gold(r) and holds_any(r['text']) for r in nh)
            rank = {h: i for i, (h, _) in enumerate(store.bm25(q, FETCH, articles=[art]))}
            order = lambda r: (rank.get(r['atom_id'], FETCH), r['sent_idx'])  # noqa: E731
            gold_outside = any(gold(r) for r in nh) and not any(gold(r) for r in nh if r['names_subject'])
            for vn, F in forms.items():
                named = {r['atom_id'] for r in nh if names(r['text'], F)}
                assert all(r['atom_id'] in named for r in nh if r['names_subject']), 'TL must be a superset of names_subject'
                C[f'{p} | {vn} | sentences naming E (added over names_subject)'] += sum(
                    1 for r in nh if r['atom_id'] in named and not r['names_subject'])
                if gold_outside:
                    D[f'{p} | {vn} | q with gold only outside names_subject'] += 1
                    D[f'{p} | {vn} | of those, gold now in a sentence naming E'] += any(gold(r) for r in nh if r['atom_id'] in named)
                pool = sorted((r for r in nh if r['atom_id'] in named), key=order)
                r = next((r for r in pool if holds(r['text'])), None)
                if r is not None:
                    C[f'{p} | {vn} | R_rel | {kind(r["text"], al)}'] += 1
            if nh:
                C[f'{p} | - | R_first | {kind(nh[0]["text"], al)}'] += 1
                if holds(nh[0]['text']):
                    C[f'{p} | - | R_first+G_rel | {kind(nh[0]["text"], al)}'] += 1
    out = dict(plan='docs/plans/2026-12-02-modules-master-plan.md SE3d (2026-12-05, name-form tie)',
               script='scripts/pc/se3_select_nameform.py',
               half='dev (76 q, read before by select.py revisions 1-3, se3_select_stages and se3_select_pronoun)',
               sides_read=dict(dev=76, held_out=0, check=0, final=0),
               gate='0 wrong and 0 no_exact, at least 10 atoms given on dev before the held-out 83 is read',
               counts=dict(sorted(C.items())), gold_outside_names_subject=dict(sorted(D.items())), bins_dev76=dict(sorted(B.items())))
    Path(a.out).write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')
    for k in ('counts', 'gold_outside_names_subject', 'bins_dev76'):
        print(json.dumps(out[k], indent=1))


if __name__ == '__main__':
    main()
