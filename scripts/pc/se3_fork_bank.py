"""SE3's fork bank: first pass F's stored answers cut where --search-steer would step back (modules master plan SE3, ruling 12 of
2026-12-02). CPU only, no model; tune side only.

For every tune-side answer of F, the live detector of tools/igc/search_steer.py (SearchSteer, the step back alone: NoRetriever) is
fed the stored tokens and tokprob token by token, exactly as the channel would feed it (its read equals se1_detect's offline read on
all 254 tune answers: tools/test_search_steer.py, ParityWithSE1). Where it marks (SE1's first name, its first token past the frozen
threshold of --feature), the answer's prefix up to the start of the name's line is a fork: the arms of SE3 continue from it with the
same prompt and seed, (a) the oracle fact line steered as the model's own line, (c) nothing (the step back alone), and later DK1's
atom. Arm (a) adds no tool line, so the prompt of the fork is F's own prompt (control's; tir4b renders the same prompt with
--search-steer: tools/test_search_steer.py, EndToEnd).

    python scripts/pc/se3_fork_bank.py [--work C:/Users/xenod/mip-work] [--feature out64]
           [--bank WORK/search/se3-fork-bank.jsonl] [--out results/modules-1201/se3-fork-bank.json]

The bank (outside the repository, beside F's records): one JSON line a fork, with the row (id, set, side, suite, question, answer),
sample, prompt_ids, prefix_ids (the answer's tokens before the cut), the cut and the name's token index, the feature's value and
threshold, F's label of the answer, and whether the name is in fact gold (the step back's cost, the ruling of 2026-12-02).
results/ gets ids and counts only: no question, name, gold or text. Build label of the stored answers: 4B NVFP4 W4A8 · llama.cpp+MIP ·
PC layer (RTX 5060 Ti), first pass F, control, tokprob k 64. The check side is never read here.

--run names another stored arm (a folder under WORK/bed4, `{i}` the chunk) and --chunks its chunks: the bank on SE2's anti-loop arm
(2026-12-03; the reference SE3 now sits on) is

    python scripts/pc/se3_fork_bank.py --run fp-search-s2al-f{i:02d}/antiloop --chunks 00,01,02,03            --bank WORK/search/se3-fork-bank-se2-out64.jsonl --out results/modules-1201/se3-fork-bank-se2.json

Each fork then carries the stored arm's flags (`arm_kw`, the Arm parameters of its arm.json that differ from F's control; equal across
chunks or the build stops), so fork_probe's every arm continues under MIP-Antiloop as SE2 ran; its prompt from that arm's own
ids.jsonl; its `prefix_spans` the stored spans that start before the cut, clipped to it. Every fork is stratified by the oracle's tier
(--oracle, scripts/pc/se3_oracle_facts.py's file, frozen, not extended here): `own article` (the fact sentence is in the subject's own
article), `other article`, `missed` (the oracle has the question and no fact), `no entry` (the oracle never read the question). The
own-article tier is the primary read; tiers are never pooled.

--side check (2026-12-04, SE3's confirmation on the check side, which nothing had read): the same rule on F's check-side answers, the
tune side skipped instead; the defaults move to the check side's own files (bank se3-fork-bank-check-<feature>.jsonl, the oracle
se3-oracle-facts-check.jsonl, the counts se3-fork-bank-check.json), so the tune side's are never touched:

    python scripts/pc/se3_fork_bank.py --side check

--side final (2026-12-05, SE3's final-half confirmation): the same rule on the final half's first pass (control, the record-only set
as F, NOEXACT, tokprob k 64, frozen run-859c79c), chunks under WORK/bed4/fp-se3final-c{i:02d}/control and rows
WORK/search/rows-se3final-c{i:02d}.jsonl (--rows); the oracle is the final half's fact file (se3_oracle_facts.py --side final); the
defaults move to the final side's own files (bank se3-fork-bank-final-<feature>.jsonl, counts se3-fork-bank-final.json):

    python scripts/pc/se3_fork_bank.py --side final --chunks 00,01,02,03,04,05,06,07,08,09

--side fresh (2026-12-05, SE3's fresh-set confirmation): the same rule on the fresh set's first pass (control as the final half's,
chunks under WORK/bed4/fp-se3fresh-c{i:02d}/control, rows WORK/search/rows-se3fresh-own-c{i:02d}.jsonl by default); the oracle is the
fresh set's fact file (se3_oracle_facts.py --side fresh); defaults bank se3-fork-bank-fresh-<feature>.jsonl, counts
results/modules-1205/se3-fork-bank-fresh.json. It takes the final side's path in every branch (its own prompts, no arm_kw, the card
from the run's setup).
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.pc import se1_detect as D  # noqa: E402
from scripts.pc import se1_locate as L  # noqa: E402
from tools.igc import search_steer as SS  # noqa: E402
from tools.igc.channel_signals import read_tokprob  # noqa: E402
from tools.igc.stream_detect import Stream  # noqa: E402


F_RUN = 'fp-search-f{i:02d}/control'   # first pass F (se1_detect.answers' default)
FINAL_RUN = 'fp-se3final-c{i:02d}/control'   # the final half's first pass (control as F; --side final)
FRESH_RUN = 'fp-se3fresh-c{i:02d}/control'   # the fresh set's first pass (control as the final half's; --side fresh)
OWN_RUNS = (FINAL_RUN, FRESH_RUN)   # first passes of control on their own rows: own prompts, no arm_kw, card from the setup


def prompts(work, run=F_RUN, chunks=D.DEFAULT_CHUNKS):
    """{(id, sample): (prompt_ids, spans)} of a run's stored answers."""
    out = {}
    for i in chunks:
        with open(Path(work) / 'bed4' / run.format(i=i) / 'ids.jsonl', encoding='utf-8') as f:
            for line in f:
                x = json.loads(line)
                out[(x['id'], x['sample'])] = (x['prompt_ids'], x.get('spans') or [])
    return out


def arm_kw(work, run, chunks):
    """The Arm parameters of `run`'s arm.json that differ from F's control (None for F itself); equal across the chunks."""
    if run == F_RUN:
        return None
    from tools.igc.fork_probe import _ARM_PARAMS
    base = json.loads((Path(work) / 'bed4' / F_RUN.format(i=chunks[0]) / 'arm.json').read_text(encoding='utf-8'))
    got = None
    for i in chunks:
        a = json.loads((Path(work) / 'bed4' / run.format(i=i) / 'arm.json').read_text(encoding='utf-8'))
        kw = {k: a[k] for k in sorted(_ARM_PARAMS) if k in a and a[k] is not None and a[k] != base.get(k)}
        if got is not None and kw != got:
            raise SystemExit(f'{run}: chunk {i:02d} ran other flags than chunk {chunks[0]:02d}')
        got = kw
    return got


def clip_spans(spans, cut):
    """The stored spans that start before the cut, clipped to it."""
    return [[a, min(b, cut), k] for a, b, k in spans if a < cut]


def oracle_tiers(path):
    """{id: tier} of the oracle fact file (scripts/pc/se3_oracle_facts.py): own article, other article, missed."""
    if not path or not Path(path).exists():
        return {}
    out = {}
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        x = json.loads(line)
        out[x['id']] = 'missed' if not x.get('fact') else 'own article' if x.get('own_article') else 'other article'
    return out


TIERS = ('own article', 'other article', 'missed', 'no entry')


def default_paths(work, side, feature):
    """(bank, oracle, counts) of a side: the check side's are its own files, so a check-side build never touches the tune side's."""
    sfx = '' if side == 'tune' else '-' + side
    return (Path(work) / 'search' / f'se3-fork-bank{sfx}-{feature}.jsonl', Path(work) / 'search' / f'se3-oracle-facts{sfx}.jsonl',
            ROOT / 'results' / ('modules-1205' if side == 'fresh' else 'modules-1201') / f'se3-fork-bank{sfx}.json')


def fork_of(row, out_ids, sig, tk, feature):
    """(finding, detector) of the live detector on one stored answer: the finding is the step back (or None)."""
    tp = read_tokprob(sig)
    det = SS.SearchSteer(row['question'], row['id'], SS.NoRetriever(), feature=feature)
    st = Stream(set(), tk.token_to_id('</think>'), [det], decode=lambda ids: tk.decode(ids, skip_special_tokens=False))
    st.set_signals(('tokprob',))
    for t in out_ids:
        x = tp.get(len(st.tokens))
        found = st.push(t, {'tokprob': dict(p=x['p'], h=x['h'], top=x['top'], w={})} if x else None)
        if found:
            return found[0], det
        if det.decided or t == st.think_close:
            break
    return None, det


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', default='C:/Users/xenod/mip-work')
    ap.add_argument('--side', default='tune', choices=('tune', 'check', 'final', 'fresh'))
    ap.add_argument('--rows', default=None, help="a chunk's rows under WORK, {i} the chunk (default: F's; final: search/rows-se3final-c{i:02d}.jsonl)")
    ap.add_argument('--feature', default=SS.DEFAULT_FEATURE, choices=D.FEATURES)
    ap.add_argument('--run', default=None, help='the stored arm under WORK/bed4, {i} the chunk (default: first pass F, control; '
                                              'final: the first pass of the final half)')
    ap.add_argument('--chunks', default=None, help='comma separated (default: F 00-07)')
    ap.add_argument('--oracle', default=None, help='default: WORK/search/se3-oracle-facts.jsonl (the tiers; read only)')
    ap.add_argument('--bank', default=None, help='default: WORK/search/se3-fork-bank-<feature>.jsonl')
    ap.add_argument('--out', default=None, help='default: results/modules-1201/se3-fork-bank.json (check: se3-fork-bank-check.json)')
    a = ap.parse_args()
    d_bank, d_oracle, d_out = default_paths(a.work, a.side, a.feature)
    a.run = a.run or {'final': FINAL_RUN, 'fresh': FRESH_RUN}.get(a.side, F_RUN)   # F never read the final half nor the fresh set
    rows_file = a.rows or {'final': 'search/rows-se3final-c{i:02d}.jsonl',
                           'fresh': 'search/rows-se3fresh-own-c{i:02d}.jsonl'}.get(a.side, 'search/rows-f-{i:02d}.jsonl')
    a.out = a.out or str(d_out)
    chunks = tuple(int(x) for x in a.chunks.split(',')) if a.chunks else D.DEFAULT_CHUNKS
    bank = Path(a.bank or d_bank)
    if ROOT in bank.resolve().parents:
        raise SystemExit('the bank holds questions and gold: it is written outside the repository')
    pids = prompts(a.work, a.run, chunks)
    f_pids = pids if a.run in (F_RUN,) + OWN_RUNS else prompts(a.work)
    kw = None if a.run in OWN_RUNS else arm_kw(a.work, a.run, chunks)
    tiers = oracle_tiers(a.oracle or d_oracle)
    counts, forks, ids = Counter(), [], []
    by, by_tier = {}, {}
    for row, rec, verdict, out_ids, sig, tk, special in D.answers(a.work, chunks, a.run, rows_file):
        if row['side'] != a.side:
            continue   # one side a bank: the other is never read here
        label = D.label(rec, verdict)
        f, det = fork_of(row, out_ids, sig, tk, a.feature)
        c = by.setdefault(f"{row['set']}|{label}", Counter())
        c['answers'] += 1
        c['with a first name'] += det.decided
        c['features read'] += det.mark is not None
        c['marked'] += bool(det.mark and det.mark.get('marked'))
        if f is None:
            continue
        info = f.detail['info']
        cut = f.at + 1 - f.detail['back']
        gold = L.name_is_gold(info['name'], row['answer'])
        prompt, spans = pids[(row['id'], rec['sample'])]
        tier = tiers.get(row['id'], 'no entry')
        c['forks'] += 1
        c['forks whose name is gold'] += gold
        t = by_tier.setdefault(f"{tier}|{row['set']}", Counter())
        t['forks'] += 1
        t['rule wrong'] += not rec.get('right')
        counts["prompt equals F's"] += prompt == f_pids.get((row['id'], rec['sample']), (None,))[0]
        counts['forks with a stored span before the cut'] += bool(clip_spans(spans, cut))
        fork = dict(id=row['id'], sample=rec['sample'], set=row['set'], side=row['side'], suite=row.get('suite', 'kqa'),
                    question=row['question'], answer=row['answer'], label=label, prompt_ids=prompt,
                    prefix_ids=list(out_ids[:cut]), prefix_spans=clip_spans(spans, cut), cut=cut, name_token=info['name_token'],
                    feature=a.feature, value=info['value'], threshold=info['threshold'], name_gold=gold, fork_kind='search',
                    oracle_tier=tier, right=bool(rec.get('right')))
        if kw is not None:
            fork['arm_kw'] = kw
        forks.append(fork)
        ids.append(dict(id=row['id'], sample=rec['sample'], set=row['set'], label=label, cut=cut, name_token=info['name_token'],
                        name_gold=gold, **({} if a.run == F_RUN else dict(right=bool(rec.get('right')), oracle_tier=tier))))
        counts['forks'] += 1
    bank.parent.mkdir(parents=True, exist_ok=True)
    bank.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in forks), encoding='utf-8')
    stored = 'first pass F, control' if a.run == F_RUN else f"{a.run} chunks {','.join(f'{i:02d}' for i in chunks)}"
    card = 'RTX 5060 Ti'
    if a.run in OWN_RUNS:   # the final / fresh first pass may run on either card: read it from the run's own setup
        setup = Path(a.work) / 'bed4' / a.run.split('/')[0].format(i=chunks[0]) / 'setup'
        card = 'RTX 4070 SUPER' if setup.exists() and '(RTX 4070 SUPER)' in setup.read_text(encoding='utf-8') else card
    res = dict(label=f'4B NVFP4 W4A8 · llama.cpp+MIP · PC layer ({card}), {stored}, tokprob k 64; {a.side} side only',
               rule='tools/igc/search_steer.SearchSteer (se1_locate frozen rule, revision 1; SE1 FROZEN thresholds), step back to the '
                    "start of the name's line", feature=a.feature, threshold=D.FROZEN[a.feature],
               forks=len(forks), questions=len({x['id'] for x in ids}),
               by_set_label={k: dict(v) for k, v in sorted(by.items())}, forks_ids=ids,
               bank='outside the repository (WORK/search), with prompt and prefix token ids')
    if a.run != F_RUN:
        def tier_of(tr):
            sel = [x for x in ids if x['oracle_tier'] == tr]
            wrong = [x for x in sel if not x['right']]
            return dict(forks=len(sel), questions=len({x['id'] for x in sel}), rule_wrong_forks=len(wrong),
                        rule_wrong_questions=len({x['id'] for x in wrong}), ids=sorted({x['id'] for x in sel}))
        res.update(run=a.run, chunks=[f'{i:02d}' for i in chunks], arm_kw=kw, checks=dict(counts),
                   by_tier={tr: tier_of(tr) for tr in TIERS}, by_tier_set={k: dict(v) for k, v in sorted(by_tier.items())},
                   runner=f'BANK={bank.as_posix()} GPU=1 PORT=8093 sh scripts/pc/se3_fork_run.sh TAG 2 8 fact_line (not run here: '
                          'a GPU run, its own yes)',
                   primary="own article (the oracle sentence is in the subject's own article); tiers never pooled",
                   oracle=f'{Path(a.oracle or d_oracle).name}, frozen (rule subject+alias), not extended here: a question it never '
                          'read is `no entry`, and fork_probe leaves it out of every arm (nothing retrieved)')
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in res.items() if k != 'forks_ids'}, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
