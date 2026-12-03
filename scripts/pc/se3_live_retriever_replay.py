"""SE3's next arm on CPU: what the live DK1 retriever WOULD steer at each fork of SE2's bank (modules master plan SE3, DK2;
ruling 12 of 2026-12-02). CPU only, no model, no server; tune side only.

The oracle arm (results/modules-1201/se3-fork-se2.json) steered an oracle line known to hold a gold alias. The next arm replaces it
with the live retriever (`--search-steer dk1`). Before any GPU time this replays, per fork of the bank, the fact arm's own selection,
called from the repository's code, not rebuilt: tools/igc/fork_probe.search_fact (the same retrieve + extract + voice / markup filter
+ the channel's spelling check as SearchSteer.feed), with search_steer.make_retriever('dk1', store, dump) and the spelling check built
as run_search_forks builds it (token_trie.vocab_pieces of the run's tokenizer, ValueDag.build). The spelling check therefore IS judged
offline: it depends on the tokenizer's vocabulary only.

Each fork's atom is classified with the SE3 reader's alias rule (scripts/pc/se3_fork_read.whole / inside, imported):
  gold         a gold alias of the row as a whole-token run of the steered line (SQuAD normalisation)
  no_exact     a gold alias only inside a token (the reader's `no_exact_check`), no whole-token run
  wrong        no gold alias at all (a wrong atom: under the pass criterion, a steered wrong atom stops the mechanism)
  declined     nothing retrieved / the rule of voice (kind) / the channel cannot spell the line (search_fact's reasons)
Units: the fork (one bank line, one F sample); distinct questions beside every count. The oracle arm's counts are (fork x 2 seeds).

THE SPLIT: scripts/pc/search_rows.side(id) (sha256 of TUNE_SALT + id), recomputed per bank line and compared with the stored `side`;
a check-side line is counted and skipped BEFORE any retrieval, and the script asserts that count is 0.

DECLINE RULES, stated here before the first run (2026-12-03), each from a definition that predates these rows; none reads the gold:
  R0 names_subject   DK1's atom flag (the article's subject named in the sentence). Already applied by the live retriever
                     (DK1Retriever subject_only=True): it removes nothing here; reported as such, not as a rule.
  R1 own_article     the atom's article is one of the articles a question span keys (scripts/pc/se3_oracle_facts.subjects: DK1's
                     question_spans matched to the store's title keys; THE RULE `subject` of 2026-12-02, and the oracle tier
                     `own article`, SE3's primary tier). Declined when it does not hold, or no span keys a title.
  R2 subject_in_line the steered line holds a subject span (as in R1) as a whole-token run (se3_oracle_facts.holds; the oracle's
                     sentence condition `holds a subject span`, 2026-12-02).
  R1|R2, R1&R2       the union and the intersection, reported beside them; none is picked by its result.
Each rule is reported as the full 2x2 over the forks that would steer: (gold, no_exact, wrong) x (kept, declined).

Printed and written: ids, counts and booleans only (no question, alias, atom text, source_url or title). Progress (resumable) is
written outside the repository, ids and booleans only.

    python -I scripts/pc/se3_live_retriever_replay.py [--bank ...] [--store ...] [--dump ...] [--model WORK/q4b-hf]
           [--progress WORK/search/se3-live-retriever-replay.progress.jsonl] [--out results/modules-1201/se3-live-retriever-replay.json]
"""
import os

os.environ['CUDA_VISIBLE_DEVICES'] = ''   # CPU only
if os.environ.get('MIP_EXPR_DEVICE') == 'cuda':
    os.environ.pop('MIP_EXPR_DEVICE')

import argparse  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from collections import Counter  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.pc import search_rows  # noqa: E402
from scripts.pc.se3_fork_read import inside, whole  # noqa: E402
from scripts.pc import se3_oracle_facts as OF  # noqa: E402

WORK = Path('C:/Users/xenod/mip-work')
TIERS = ('own article', 'other article', 'missed', 'no entry')
TIER_KEY = {'own article': 'own', 'other article': 'other'}
RULES = ('R1_own_article', 'R2_subject_in_line', 'R1_or_R2', 'R1_and_R2')


def fork_key(x):
    return f"{x['id']}#{x['sample']}"


def classify(line, aliases):
    if any(whole(line, a) for a in aliases):
        return 'gold'
    if any(inside(line, a) for a in aliases):
        return 'no_exact'
    return 'wrong'


def replay_one(row, retriever, spell, store):
    from tools.igc import fork_probe, search_steer as SS
    atom, line, why = fork_probe.search_fact(row, retriever, spell)
    if why is not None:
        return dict(kind='declined', why=why)
    aliases = row['answer']
    assert isinstance(aliases, list) and all(isinstance(a, str) for a in aliases), 'gold aliases must be a list of strings'
    subj = OF.subjects(store, row.get('question') or '')
    arts = {str(a) for _, _, ids in subj for a in ids}
    art = SS.article_of(atom)
    r1 = art is not None and str(art) in arts
    r2 = any(OF.holds(line, span) for span, _, _ in subj)
    return dict(kind=classify(line, aliases), atom_id=atom.atom_id, keep=dict(
        R1_own_article=r1, R2_subject_in_line=r2, R1_or_R2=r1 or r2, R1_and_R2=r1 and r2), subject_spans=len(subj))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bank', default=str(WORK / 'search/se3-fork-bank-se2-f00-07-out64.jsonl'))
    ap.add_argument('--store', default=str(WORK / 'wiki/dk1-store'))
    ap.add_argument('--dump', default=str(WORK / 'wiki/dump/20231101.en'))
    ap.add_argument('--model', default=str(WORK / 'q4b-hf'))
    ap.add_argument('--progress', default=str(WORK / 'search/se3-live-retriever-replay.progress.jsonl'))
    ap.add_argument('--oracle-result', default=str(ROOT / 'results/modules-1201/se3-fork-se2.json'))
    ap.add_argument('--out', default=str(ROOT / 'results/modules-1201/se3-live-retriever-replay.json'))
    a = ap.parse_args()
    prog = Path(a.progress)
    if ROOT in prog.resolve().parents:
        raise SystemExit('progress is written outside the repository')
    began = time.monotonic()

    # the split, before anything of a row is used
    rows, check_side, side_mismatch = [], [], []
    for line in Path(a.bank).read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        x = json.loads(line)
        s = search_rows.side(x['id'])
        if s != x.get('side'):
            side_mismatch.append(fork_key(x))
        if s != 'tune' or x.get('side') != 'tune':
            check_side.append(fork_key(x))
            continue   # never retrieved, never classified
        rows.append(x)
    assert not check_side, f'{len(check_side)} check-side forks in the bank'
    assert not side_mismatch, f'{len(side_mismatch)} forks whose stored side differs from search_rows.side'

    done = {}
    if prog.exists():
        for line in prog.read_text(encoding='utf-8').splitlines():
            if line.strip():
                y = json.loads(line)
                done[y['key']] = y

    from transformers import AutoTokenizer
    from tools.igc import search_steer as SS
    from tools.igc.token_trie import ValueDag, vocab_pieces
    tok = AutoTokenizer.from_pretrained(a.model)
    pieces = vocab_pieces(tok)
    spell = lambda t: ValueDag.build(t, pieces) is not None  # noqa: E731
    retriever = SS.make_retriever('dk1', store=a.store, form='fact_line', dump=a.dump)
    store = retriever.store
    prog.parent.mkdir(parents=True, exist_ok=True)
    errors = []
    with open(prog, 'a', encoding='utf-8') as pf:
        for i, x in enumerate(rows):
            k = fork_key(x)
            if k in done:
                continue
            try:
                res = replay_one(x, retriever, spell, store)
            except Exception as e:   # id and type only
                errors.append(dict(key=k, error=type(e).__name__))
                print(f'{k}: {type(e).__name__}', flush=True)
                continue
            y = dict(key=k, id=x['id'], sample=x['sample'], tier=x.get('oracle_tier', 'no entry'), set=x.get('set'),
                     right=bool(x.get('right')), **res)
            done[k] = y
            pf.write(json.dumps(y) + '\n')
            pf.flush()
            print(f'{i + 1}/{len(rows)} {round(time.monotonic() - began)} s', flush=True)

    recs = [done[fork_key(x)] for x in rows if fork_key(x) in done]

    def cell(sel):
        return dict(forks=len(sel), questions=len({y['id'] for y in sel}))

    by_tier = {}
    for tr in TIERS:
        sel = [y for y in recs if y['tier'] == tr]
        t = dict(all=cell(sel))
        for kind in ('gold', 'no_exact', 'wrong'):
            t[kind] = cell([y for y in sel if y['kind'] == kind])
        dec = [y for y in sel if y['kind'] == 'declined']
        t['declined'] = cell(dec)
        t['declined_by'] = {w: cell([y for y in dec if y['why'] == w]) for w in sorted({y['why'] for y in dec})}
        steer = [y for y in sel if y['kind'] != 'declined']
        t['rules'] = {}
        for r in RULES:
            t['rules'][r] = {f'{kind}_{"kept" if keep else "declined"}': cell([y for y in steer if y['kind'] == kind and y['keep'][r] == keep])
                             for kind in ('gold', 'no_exact', 'wrong') for keep in (True, False)}
        t['ids'] = {kind: sorted(y['key'] for y in sel if y['kind'] == kind) for kind in ('gold', 'no_exact', 'wrong', 'declined')}
        t['ids_wrong_kept_by_R1_or_R2'] = sorted(y['key'] for y in steer if y['kind'] == 'wrong' and y['keep']['R1_or_R2'])
        t['ids_gold_declined_by'] = {r: sorted(y['key'] for y in steer if y['kind'] == 'gold' and not y['keep'][r]) for r in RULES}
        t['rule_wrong_forks'] = cell([y for y in sel if not y['right']])
        t['gold_on_rule_wrong_forks'] = cell([y for y in sel if y['kind'] == 'gold' and not y['right']])
        by_tier[tr] = t

    orc = json.loads(Path(a.oracle_result).read_text(encoding='utf-8'))
    oracle_ref = {}
    for tr, kk in TIER_KEY.items():
        o = orc['tiers'][kk]
        oracle_ref[tr] = dict(unit='fork x 2 seeds (fact arm answers)', fact_answers=o['fact'].get('n', o['fact'].get('answers')),
                              forks=o['fact'].get('forks'), questions=o['fact'].get('questions'), atoms=o['atoms'],
                              pairs_rule=o['pairs']['rule'], pairs_reader=o['pairs']['reader'])

    res = dict(
        plan='docs/plans/2026-12-02-modules-master-plan.md SE3 (next arm: the live DK1 retriever in place of the oracle), DK2',
        build='CPU replay, no model', date='2026-12-03',
        inputs=dict(bank=Path(a.bank).as_posix() + ' (outside the repository)', store=Path(a.store).as_posix(),
                    dump=Path(a.dump).as_posix(), tokenizer=Path(a.model).as_posix() + ' (the spelling check only)',
                    bank_meta='results/modules-1201/se3-fork-bank-se2.json', oracle_arm=Path(a.oracle_result).relative_to(ROOT).as_posix(),
                    ceiling='results/modules-1201/dk1-ceiling.json'),
        code=dict(path='tools/igc/fork_probe.search_fact (retrieve, extract, voice_breaks, the channel spelling check), '
                       "tools/igc/search_steer.make_retriever('dk1', form fact_line)", spell='token_trie.ValueDag.build over '
                       'vocab_pieces of the run tokenizer, as fork_probe.run_search_forks builds it: judged offline',
                  alias_rule='scripts/pc/se3_fork_read.whole (gold) / inside (no_exact), the SE3 reader\'s'),
        split=dict(function='scripts/pc/search_rows.side (sha256 of TUNE_SALT + id, first hex digit 0-7: tune)',
                   bank_lines=len(rows) + len(check_side), tune=len(rows), check_side_read=len(check_side),
                   stored_side_disagrees=len(side_mismatch), asserted='0 check-side forks retrieved or classified'),
        unit='a fork (bank line: one question, one F sample); the oracle arm\'s counts are fork x 2 seeds',
        forks=len(recs), questions=len({y['id'] for y in recs}), errors=errors,
        by_tier=by_tier,
        totals={kind: cell([y for y in recs if y['kind'] == kind]) for kind in ('gold', 'no_exact', 'wrong', 'declined')},
        decline_rules=dict(
            stated='in the script docstring before the first run (2026-12-03); none reads the gold; none chosen by its result',
            R0_names_subject='already applied by DK1Retriever (subject_only=True): removes nothing here',
            R1_own_article="the atom's article is keyed by a question span (se3_oracle_facts.subjects; THE RULE `subject`, 2026-12-02; "
                           "the oracle tier 'own article')",
            R2_subject_in_line='the line holds a question span that keys a title, as a whole-token run (the oracle sentence condition)'),
        oracle_arm=oracle_ref,
        seconds=round(time.monotonic() - began, 1))
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=True) + '\n', encoding='utf-8')
    summary = {tr: {k: v for k, v in t.items() if not k.startswith('ids')} for tr, t in by_tier.items()}
    print(json.dumps(dict(split=res['split'], forks=res['forks'], questions=res['questions'], errors=len(errors), totals=res['totals'],
                          by_tier=summary), indent=1))


if __name__ == '__main__':
    main()
