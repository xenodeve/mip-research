"""py4f_peak_headroom.py: PY4f's KV headroom at the PEAK of an answer, not at its retained continuation (modules master plan, PY4f,
A5b bank addendum). CPU only, no engine, no GPU. Counts and lengths only: no question, gold, value, id of a bank row or reply text is
read out (the bank files are read for the lengths of `prompt_ids` and `prefix_ids` and for `prefix_tokens`; the smoke records for
`prompt_tokens`, `tokens`, `injected`, `fork_prefix_tokens` and each answer act's `at` and `cut_tokens`).

Why it exists. PY4e's kv_check sized the pool as (prompt + prefix) + a headroom per answer, the headroom being the longest RETAINED
continuation of its smoke (10,509; `py4e-final-read-rules.json` kv_check). A rewind cuts text the model already wrote, and while it was
written it held cells of the unified pool (-kvu, one pool of -c cells shared by every slot). So the peak of an answer is the longest
point the text reached BEFORE a cut, not its final length. An answer act records `at` (the model's tokens after the cut, counted from
the start of the answer turn, the fork prefix included) and `cut_tokens` (the tokens cut), so the text stood at `at + cut_tokens`
just before the act; the peak of an answer is max(final tokens + injected, every act's at + cut_tokens). The check is one cadence
coarse: the runner reads the stream about every 18 tokens (the plan's note), so a peak read here can be that much short of the true one.

What it writes (results/modules-1205/py4f-fresh1211-peak-headroom.json by default):
  smoke      per arm of the given smoke folders: answers, and for each answer that took an act the lengths (prompt, fork prefix, final,
             peak, growth over the prefix = peak - fork prefix); the maxima over all arms.
  banks      per bank file: forks, answers (forks x SAMPLES), the prompt + prefix length of each answer (max, median, the 8 longest) and
             the sum of `prefix_tokens` (checked against the lengths of `prefix_ids`).
  fit        for each bank and each live count n in 1..LIVE_MAX: the n longest answers (each fork counts twice for its two seeds) plus
             n x the headroom, against the pool; at three headrooms: PY4e's retained 10,509, the smoke's longest retained
             continuation, and the smoke's observed PEAK growth; and the same with the idle slot (np = live + 1, --no-cache-idle-slots,
             so it may still hold the cells of its last finished answer until reused or purged) at the next-longest answer plus the
             smoke's longest retained continuation (a finished answer's rewound text is already cut). The largest n that fits, and the per-answer headroom at which n live answers just fit.

  python scripts/pc/py4f_peak_headroom.py --bank-dir C:/Users/xenod/mip-work/modules-cpu/py4f/fresh-1211 \
      --smoke C:/Users/xenod/mip-work/modules-cpu/py4f/smoke2/fork-bank-room C:/Users/xenod/mip-work/modules-cpu/py4f/smoke2/fork-bank-room-ta \
      --out results/modules-1205/py4f-fresh1211-peak-headroom.json

--set fresh-1217 (read rules addendum A11 settled_2026_12_18.kv_growth_term, the live rule of A11b): the fit gains one more headroom,
H = max(the smoke's peak growth, KV_GROWTH_FRESH1211 = 34,949), and the output gains `live_rule` (H, the idle term, A7's n per bank at
H with the idle slot) with `live_rule_n` (the room bank's n) and `live` = min(4, n) at its top level. A7's live rule took the smoke's
peak growth (11,264 on the smoke2 records) as H; that value was never a constant in this file (it is read from the smoke records), so
for every other set, and with no --set, the output is what it was.
"""
import argparse
import json
import statistics
from pathlib import Path

CTX = 262144          # py4f_fork.sh FK_CTX: the pool, -c 262144 with -kvu
HEAD_PY4E = 10509     # PY4e final's kv_check headroom (its smoke's longest retained continuation, py2gen-7#3 in py4eal-ref)
SAMPLES = 2           # py4f_fork.sh SAMPLES
LIVE_MAX = 6          # py4f_fork.sh --live 1..6; np = live + 1
LIVE_CAP = 4          # A10 / A11 bank_stage.live: --live = min(4, n) (the arm half's np 5; the shard rule is frozen at live 4)
# A11 settled_2026_12_18.kv_growth_term (results/modules-1205/py4f-fresh-read-rules.json addenda A11): the largest peak growth over the
# fork prefix (peak_of below, minus fork_prefix_tokens) of any answer that did not finish `length` in fresh-1211's two halves: final
# half py4fal fork-bank-room-c02 py4fgen-106#1, 34,949 (arm half py4fal fork-bank-room-c00 py4fgen-260#3, 34,816); computed by the
# master agent 2026-12-18 over every records.json of the two copies. Used for the set fresh-1217 only, as H = max(smoke growth, this)
KV_GROWTH_FRESH1211 = 34949
KV_GROWTH_SETS = ('fresh-1217',)   # the sets whose live rule takes KV_GROWTH_FRESH1211 (A11); every other set: the smoke's growth alone


def peak_of(rec):
    """(final, peak) in model tokens counted from the start of the answer turn (the fork prefix included)."""
    final = int(rec.get('tokens') or 0) + int(rec.get('injected') or 0)
    peak = final
    for e in rec.get('events') or ():
        if isinstance(e, dict) and 'cut_tokens' in e and 'at' in e:
            peak = max(peak, int(e['at']) + int(e['cut_tokens']))
    return final, peak


def smoke_block(folders):
    arms, mx = {}, dict(growth=0, peak_total=0, retained=0, retained_growth=0)
    for fold in folders:
        for arm_dir in sorted(p for p in Path(fold).iterdir() if p.is_dir() and (p / 'records.json').exists()):
            recs = json.loads((arm_dir / 'records.json').read_text(encoding='utf-8'))
            rows = []
            for r in recs:
                final, peak = peak_of(r)
                pre = int(r.get('fork_prefix_tokens') or 0)
                prompt = int(r.get('prompt_tokens') or 0)
                acts = sum(1 for e in r.get('events') or () if isinstance(e, dict) and e.get('kind') in ('answer rewind', 'answer close'))
                rows.append(dict(key=f"{r['id']}#{r['sample']}", prompt=prompt, fork_prefix=pre, final=final, peak=peak,
                                 growth=peak - pre, retained=int(r.get('continuation_tokens') or 0), answer_acts=acts,
                                 peak_total=prompt + peak))
            if not rows:   # an arm with nothing to rerun (a -r2 reference, LANTA 2026-12-16): no answer, no length
                continue
            # the set's folder in the name too: fork-bank-room recurs in every set (smoke2b, smoke2b-to2, smoke2b-to3)
            name = f'{Path(fold).parent.name}/{Path(fold).name}/{arm_dir.name}'
            arms[name] = dict(
                answers=len(rows), with_answer_acts=sum(1 for x in rows if x['answer_acts']),
                max_growth=max(x['growth'] for x in rows), max_retained=max(x['retained'] for x in rows),
                max_peak_total=max(x['peak_total'] for x in rows),
                answers_with_acts=[x for x in rows if x['answer_acts']])
            mx['growth'] = max(mx['growth'], arms[name]['max_growth'])
            mx['peak_total'] = max(mx['peak_total'], arms[name]['max_peak_total'])
            mx['retained'] = max(mx['retained'], arms[name]['max_retained'])
    return arms, mx


def bank_block(path):
    lens, pre_sum, id_sum, forks = [], 0, 0, 0
    for ln in Path(path).read_text(encoding='utf-8').splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        forks += 1
        lens.append(len(r['prompt_ids']) + len(r['prefix_ids']))
        pre_sum += int(r['prefix_tokens'])
        id_sum += len(r['prefix_ids'])
    answers = sorted((x for x in lens for _ in range(SAMPLES)), reverse=True)
    return dict(forks=forks, answers=len(answers), prefix_tokens_sum=pre_sum, prefix_ids_len_sum=id_sum,
                prompt_plus_prefix=dict(max=answers[0], median=statistics.median(answers), longest8=answers[:8])), answers


def fit(answers, head, stale, live_max=LIVE_MAX):
    out, largest = {}, 0
    for n in range(1, live_max + 1):
        top = answers[:n]
        need = sum(top) + head * n
        out[f'live_{n}'] = dict(sum=sum(top), with_headroom=need, spare=CTX - need)
        if need <= CTX:
            largest = n
        # np = live + 1: the idle slot may still hold the cells of its last FINISHED answer (rewound text is already cut by then):
        # the next-longest answer plus `stale` (the smoke's longest retained continuation), on top of the n live answers at their peak
        # a bank with fewer answers than n + 1 (a smoke bank of 2 forks = 4 answers) leaves no (n+1)th answer for the idle slot
        need1 = need + (answers[n] if n < len(answers) else 0) + stale
        out[f'live_{n}_plus_one_idle_slot'] = dict(with_headroom=need1, spare=CTX - need1)
    out['largest_live_that_fits'] = largest
    out['largest_live_that_fits_with_idle_slot'] = max([n for n in range(1, live_max + 1)
                                                        if out[f'live_{n}_plus_one_idle_slot']['spare'] >= 0] or [0])
    return out


def live_growth_term(setn, smoke_growth):
    """H, the per-answer headroom of A7's live rule for the set: the smoke's peak growth (A7: 11,264 on the smoke2 records), or for a set
    in KV_GROWTH_SETS max(that, KV_GROWTH_FRESH1211) (A11 settled_2026_12_18.kv_growth_term). It can only lower --live."""
    return max(smoke_growth, KV_GROWTH_FRESH1211) if setn in KV_GROWTH_SETS else smoke_growth


def live_rule_n(answers, head, stale, live_max=LIVE_MAX):
    """A7's live_rule: the largest n <= live_max whose n longest answers plus n x head plus one idle slot ((n+1)th longest + stale) fit
    the pool (fit()'s largest_live_that_fits_with_idle_slot)."""
    return fit(answers, head, stale, live_max)['largest_live_that_fits_with_idle_slot']


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--bank-dir', required=True, help='the set folder holding bank-room.jsonl and bank-right.jsonl')
    ap.add_argument('--smoke', nargs='+', required=True, help='fork folders whose <arm>/records.json carry the smoke answers')
    ap.add_argument('--out', required=True)
    ap.add_argument('--set', default=None, help="the set's name; fresh-1217 adds A11's live rule at H = max(smoke growth, 34,949) "
                    "(live_rule, live_rule_n, live); any other set, or none, writes what it wrote before")
    a = ap.parse_args(argv)
    smoke, mx = smoke_block(a.smoke)
    heads = {'retained_py4e_10509': HEAD_PY4E, f"retained_smoke_max_{mx['retained']}": mx['retained'],
             f"peak_growth_smoke_max_{mx['growth']}": mx['growth']}
    a11 = a.set in KV_GROWTH_SETS
    if a11:
        H = live_growth_term(a.set, mx['growth'])
        heads[f'a11_kv_growth_term_{H}'] = H
    res = dict(plan='modules master plan PY4f, A5b bank addendum: the pool at the PEAK of an answer (rewound text counted)',
               build='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (RTX 5060 Ti); servers np live + 1, -c 262144 -kvu; banks of fresh-1211 (stage 1 on run-62a2258), smoke2 records of run-02fd0be',
               pool=CTX, samples=SAMPLES, headrooms=heads,
               smoke=dict(arms=smoke, max_growth_over_fork_prefix=mx['growth'], max_retained_continuation=mx['retained'],
                          max_peak_total_context=mx['peak_total']), banks={}, fit={})
    for name in ('room', 'right'):
        blk, answers = bank_block(Path(a.bank_dir) / f'bank-{name}.jsonl')
        res['banks'][name] = blk
        res['fit'][name] = {label: fit(answers, h, mx['retained']) for label, h in heads.items()}
        # the per-answer headroom at which n live answers just fit: (pool - sum of the n longest) / n
        res['fit'][name]['headroom_at_which_n_just_fit'] = {f'live_{n}': (CTX - sum(answers[:n])) // n for n in range(1, LIVE_MAX + 1)}
        if a11:
            res.setdefault('live_rule', dict(
                set=a.set, rule='A7 live_rule with A11 settled_2026_12_18.kv_growth_term: the largest n <= 6 whose n longest answers '
                                '(prompt + prefix, each fork twice) plus n x H plus one idle slot ((n+1)th longest + the retained term) '
                                'fit the pool; live = min(4, the room bank\'s n); np = live + 1',
                H=H, H_source=f"max(smoke peak growth {mx['growth']}, KV_GROWTH_FRESH1211 {KV_GROWTH_FRESH1211})",
                retained_term=mx['retained'], pool=CTX, n={}))
            res['live_rule']['n'][name] = live_rule_n(answers, H, mx['retained'])
    if a11:
        res['live_rule_n'] = res['live_rule']['n']['room']
        res['live'] = min(LIVE_CAP, res['live_rule_n'])
    Path(a.out).write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(dict(max_growth=mx['growth'], max_retained=mx['retained'], max_peak_total=mx['peak_total'],
                          room=res['banks']['room'], right=res['banks']['right'],
                          fit={n: {h: (v['largest_live_that_fits'], v['live_6']['spare'], v['largest_live_that_fits_with_idle_slot'])
                                   for h, v in d.items() if h != 'headroom_at_which_n_just_fit'} for n, d in res['fit'].items()},
                          just_fit={n: d['headroom_at_which_n_just_fit'] for n, d in res['fit'].items()})
                     | ({'live_rule': res['live_rule'], 'live_rule_n': res['live_rule_n'], 'live': res['live']} if a11 else {}),
                     indent=1))


if __name__ == '__main__':
    main()
