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


def prompts(work):
    """{(id, sample): prompt_ids} of F's stored answers."""
    out = {}
    for i in range(8):
        with open(Path(work) / f'bed4/fp-search-f0{i}/control/ids.jsonl', encoding='utf-8') as f:
            for line in f:
                x = json.loads(line)
                out[(x['id'], x['sample'])] = x['prompt_ids']
    return out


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
    ap.add_argument('--feature', default=SS.DEFAULT_FEATURE, choices=D.FEATURES)
    ap.add_argument('--bank', default=None, help='default: WORK/search/se3-fork-bank-<feature>.jsonl')
    ap.add_argument('--out', default=str(ROOT / 'results/modules-1201/se3-fork-bank.json'))
    a = ap.parse_args()
    bank = Path(a.bank or Path(a.work) / 'search' / f'se3-fork-bank-{a.feature}.jsonl')
    if ROOT in bank.resolve().parents:
        raise SystemExit('the bank holds questions and gold: it is written outside the repository')
    pids = prompts(a.work)
    counts, forks, ids = Counter(), [], []
    by = {}
    for row, rec, verdict, out_ids, sig, tk, special in D.answers(a.work):
        if row['side'] != 'tune':
            continue   # the check side is never read here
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
        c['forks'] += 1
        c['forks whose name is gold'] += gold
        forks.append(dict(id=row['id'], sample=rec['sample'], set=row['set'], side=row['side'], suite=row.get('suite', 'kqa'),
                          question=row['question'], answer=row['answer'], label=label, prompt_ids=pids[(row['id'], rec['sample'])],
                          prefix_ids=list(out_ids[:cut]), prefix_spans=[], cut=cut, name_token=info['name_token'],
                          feature=a.feature, value=info['value'], threshold=info['threshold'], name_gold=gold, fork_kind='search'))
        ids.append(dict(id=row['id'], sample=rec['sample'], set=row['set'], label=label, cut=cut, name_token=info['name_token'],
                        name_gold=gold))
        counts['forks'] += 1
    bank.parent.mkdir(parents=True, exist_ok=True)
    bank.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in forks), encoding='utf-8')
    res = dict(label='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (RTX 5060 Ti), first pass F, control, tokprob k 64; tune side only',
               rule='tools/igc/search_steer.SearchSteer (se1_locate frozen rule, revision 1; SE1 FROZEN thresholds), step back to the '
                    "start of the name's line", feature=a.feature, threshold=D.FROZEN[a.feature],
               forks=len(forks), questions=len({x['id'] for x in ids}),
               by_set_label={k: dict(v) for k, v in sorted(by.items())}, forks_ids=ids,
               bank='outside the repository (WORK/search), with prompt and prefix token ids')
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in res.items() if k != 'forks_ids'}, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
