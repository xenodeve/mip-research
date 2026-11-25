"""fork_bank_read.py: the reading of the fork bank of 2026-11-26 (scripts/colab/run_fork_bank_1126.sh's output), per kind and arm, each
arm beside `base` (the adoption rule for C, AGENTS.md "A path proved false may be named false"). Not only the final answer: the record
on inserted text (the ` (exact)` note +22 to +24 points of re-check words, a fixed sentence +27 to +35; docs/plans/2026-11-26-
withdrawn-items-review.md) makes the continuation after the act the measure that tells the variants apart.

  python scripts/pc/fork_bank_read.py OUT_DIR [--bank ~/mip-work/fork-bank-1126/forks.jsonl] [--tok DIR]

Per arm: answers, right (the rule's score; the API reader and the exact scorer are run apart, as every test's), the class of the
answer (and the written sub-label), the finish kinds, tokens after the cut, and after the act: re-check words per 1,000 words of the
continuation (tir4b.RECHECK_WORDS, the word list every arm's suppression and audit already use, not chosen here), the share of
continuations with a re-check word in their first 100 words (the window the first 2026-11-09 trust probe used for a put, about 80
tokens), loop acts after the cut (`loop close`, `answer close`, `answer rewind`, a `stuck` finish), and whether the false value of C
comes back in the continuation. Paired with `base` by (prefix, sample): right -> wrong and wrong -> right counts.
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

FIRST_WORDS = 100   # the window for "a re-check word right after the act": the 2026-11-09 trust probe's 80 tokens, in words
LOOP_KINDS = ('loop close', 'answer close', 'answer rewind')


def words(text):
    return re.findall(r"[A-Za-z']+", text)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--bank', default=str(Path.home() / 'mip-work' / 'fork-bank-1126' / 'forks.jsonl'))
    ap.add_argument('--tok', default=str(Path.home() / 'mip-work' / 'keep-2026-11-25' / 'q4b-tok'))
    args = ap.parse_args(argv)
    from tools.igc import answer_class, tir4b
    from tools.igc.stand_in_tokenizer import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(args.tok)
    rows = {json.loads(ln)['id']: json.loads(ln) for ln in Path(args.bank).read_text(encoding='utf-8').splitlines() if ln.strip()}
    prefix_chars = {k: len(tok.decode(r['prefix_ids'])) for k, r in rows.items()}
    recheck = set(tir4b.RECHECK_WORDS)
    out = {}
    by_pair = defaultdict(dict)
    for d in sorted(Path(args.out).iterdir()):
        if not (d / 'records.json').exists():
            continue
        kind, arm = d.name.rsplit('_', 1)
        recs = json.loads((d / 'records.json').read_text(encoding='utf-8'))
        s = Counter()
        per_k = []
        for r in recs:
            row = rows.get(r['id'])
            tail = (r.get('text') or '')[prefix_chars.get(r['id'], 0):]
            # the act's own text is not the model's: the fact line and the sentence are removed before counting
            if row and row.get('act', {}).get('check'):
                tail = tail.replace(row['act']['check'], ' ', 1)
            if row and row.get('act', {}).get('fact'):
                tail = tail.replace(row['act']['fact'], ' ')
                from tools.igc.candidate_check import WRONG_PATH_SENTENCE
                tail = tail.replace(WRONG_PATH_SENTENCE, ' ')
            ws = words(tail)
            n_re = sum(1 for w in ws if w.lower().strip("'") in recheck)
            s['answers'] += 1
            s['right'] += bool(r.get('right'))
            s['words'] += len(ws)
            s['recheck words'] += n_re
            s['recheck in the first words'] += any(w.lower() in recheck for w in ws[:FIRST_WORDS])
            s['loop acts after the cut'] += sum(1 for e in r.get('events', ()) if e.get('kind') in LOOP_KINDS)
            s['stuck'] += r.get('finish') == 'stuck'
            s['continuation tokens'] += int(r.get('continuation_tokens') or 0)
            cls = r.get('answer_class') or answer_class.classify_answer(r)
            s['class ' + cls] += 1
            sub = answer_class.written_sub(r)
            if sub:
                s['written ' + sub] += 1
            if row and row.get('act', {}).get('unit'):
                unit = re.sub(r'\s+', '', row['act']['unit'])
                s['the false line written again'] += unit in re.sub(r'\s+', '', tail)
            by_pair[kind].setdefault(arm, {})[(r['id'], r.get('sample'))] = bool(r.get('right'))
        s['recheck words per 1000 words'] = round(1000 * s['recheck words'] / max(s['words'], 1), 2)
        out[f'{kind} / {arm}'] = dict(s)
    for kind, arms in by_pair.items():
        base = arms.get('base', {})
        for arm, got in arms.items():
            if arm == 'base':
                continue
            keys = set(base) & set(got)
            out[f'{kind} / {arm}']['paired with base'] = dict(
                pairs=len(keys), right_to_wrong=sum(1 for k in keys if base[k] and not got[k]),
                wrong_to_right=sum(1 for k in keys if not base[k] and got[k]))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
