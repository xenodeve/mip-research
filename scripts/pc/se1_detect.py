"""SE1 (b)-(f): the token probabilities of first pass F read at the moments `se1_locate` finds, by the analysis pre-registered there
(its docstring, committed before any tokprob field was read). CPU only, one answer's signals in memory at a time.

    python scripts/pc/se1_detect.py [--work C:/Users/xenod/mip-work] [--out results/modules-1201/se1-detect.json]
    python scripts/pc/se1_detect.py --chunks 08,09 --out results/modules-1201/se1-detect-f0809.json

`--chunks` names F's chunks (default 00-07, the chunks SE1 was tuned and checked on). Any other list must not overlap 00-07 and is
read with the FROZEN thresholds only (`apply_frozen`): nothing is tuned on it, no Youden point is computed, both sides are read at
once and reported apart, and PopQA's frozen thresholds are applied to SimpleQA too (post hoc, as in the 00-07 report: SimpleQA has
no threshold of its own).

Writes ids and counts only: no answer text, no name, no gold, no value. Build label: 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer
(RTX 5060 Ti), first pass F, control (record only), signals `tokprob,cand` k 64.
"""
import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.pc import se1_locate as L  # noqa: E402
from tools.igc.channel_signals import read_tokprob  # noqa: E402
from tools.igc.suite_score import normalize_answer  # noqa: E402

FEATURES = ('p', 'margin', 'h', 'out64')
# Low confidence reads as: low p, low margin, high h, high mass outside the top 64. Score = the feature signed so higher = less sure.
SIGN = dict(p=-1, margin=-1, h=1, out64=1)
# The PopQA tune thresholds as read once on check (commit 1dadd86); a rerun that moves them stops before writing.
FROZEN = dict(p=0.4558, margin=0.5404, h=2.1992, out64=0.0575)
SHORT_ALIAS = 3   # characters: gold names matched only through aliases this short (country codes and the like) are counted apart


def features(tp):
    top = sorted((p for _, p in tp['top']), reverse=True)
    return dict(p=tp['p'], margin=(top[0] - top[1]) if len(top) > 1 else (top[0] if top else None), h=tp['h'],
                out64=max(0.0, 1.0 - sum(top)))


DEFAULT_CHUNKS = tuple(range(8))


def answers(work, chunks=DEFAULT_CHUNKS, run='fp-search-f{i:02d}/control', rows_file='search/rows-f-{i:02d}.jsonl'):
    """Every stored answer of `run` (a folder under WORK/bed4, `{i}` the chunk; default F's control) with its row and signals;
    `rows_file` the chunk's rows under WORK (default F's)."""
    from tokenizers import Tokenizer
    tk = Tokenizer.from_file(str(Path(work) / 'q4b-hf/tokenizer.json'))
    special = {a['id'] for a in json.loads((Path(work) / 'q4b-hf/tokenizer.json').read_text(encoding='utf-8'))['added_tokens']}
    rows = {}
    for i in chunks:
        for line in open(Path(work) / rows_file.format(i=i), encoding='utf-8'):
            x = json.loads(line)
            rows[x['id']] = x
    for i in chunks:
        d = Path(work) / 'bed4' / run.format(i=i)
        recs = {(r['id'], r['sample']): r for r in json.loads((d / 'records.json').read_text(encoding='utf-8'))}
        verdicts = json.loads((d / 'verdicts.json').read_text(encoding='utf-8'))
        ids = {}
        for line in open(d / 'ids.jsonl', encoding='utf-8'):
            x = json.loads(line)
            ids[(x['id'], x['sample'])] = x['out_ids']
        for line in open(d / 'signals.jsonl', encoding='utf-8'):
            s = json.loads(line)
            key = (s['id'], s['sample'])
            yield rows[s['id']], recs[key], verdicts.get(f'{key[0]}#{key[1]}'), ids[key], s, tk, special


def label(rec, verdict):
    if rec['finish'] == 'stuck':
        return 'stuck'
    if '</think>' not in rec['text'] or verdict is None:
        return 'no reply'
    if verdict['verdict'] == 'same':
        return 'stopped right'
    if verdict['verdict'] == 'hedged':
        return 'hedged'
    return 'declined' if not str(verdict.get('value') or '').strip() else 'stopped wrong'


def read_one(row, rec, verdict, out_ids, sig, tk, special, read_signals=True):
    text = rec['text']
    starts, total = L.token_byte_starts(out_ids, tk.id_to_token, special)
    if total != len(text.encode('utf-8')):
        raise SystemExit(f"{rec['id']}#{rec['sample']}: the token map does not cover the text ({total} against {len(text.encode())})")
    tp = read_tokprob(sig) if read_signals else {}   # the check side's signals stay unread until --check
    thinking = L.thinking_of(text)
    a = dict(id=rec['id'], sample=rec['sample'], set=row['set'], side=row['side'], label=label(rec, verdict), tokens=len(out_ids))
    a['repeat_at'] = L.first_repeated_line(text, starts, end=len(thinking)) if a['label'] == 'stuck' else None

    def at_token(ch):
        t = L.token_at_char(text, ch, starts)
        x = tp.get(t)
        if x is None:
            return t, None, 'no tokprob at the token'
        if x['id'] != out_ids[t]:
            return t, None, 'tokprob id differs from the stored token'
        return t, features(x), None

    got = L.first_name_moment(text, row['question'])
    a['name_norm'] = normalize_answer(got[0]) if got else None   # kept in memory for the seed comparison; never written
    if got:
        a['name_tok'], a['f'], a['miss'] = at_token(got[1])
        a['name_gold'] = L.name_is_gold(got[0], row['answer'])
    if a['label'] in ('stopped right', 'stopped wrong'):
        value = L.matched_alias(text, row['answer']) if a['label'] == 'stopped right' else None
        value = value or verdict.get('value')
        ch = L.first_occurrence(thinking, value)
        a['commit_tok'] = L.token_at_char(text, ch, starts) if ch is not None else None
        if ch is not None:
            _, a['commit_f'], a['commit_miss'] = at_token(ch)
    if a['label'] == 'stuck':
        names, seen = [], set()
        for ch, name in L.proposed_names(thinking, row['question']):
            n = normalize_answer(name)
            if n in seen:
                continue
            seen.add(n)
            first = L.first_occurrence(thinking, name)
            t, f, miss = at_token(first if first is not None and first < ch else ch)
            short = any(len(normalize_answer(al)) <= SHORT_ALIAS and L.name_is_gold(name, [al]) for al in row['answer'])
            names.append(dict(gold=L.name_is_gold(name, row['answer']), short_only=short and not L.name_is_gold(
                name, [al for al in row['answer'] if len(normalize_answer(al)) > SHORT_ALIAS]), f=f, miss=miss, tok=t))
        a['names'] = names
    return a


# --- statistics -----------------------------------------------------------------------------------------------------------------

def auroc(pos, neg):
    """P(score of a positive > score of a negative), ties half; None without both classes."""
    if not pos or not neg:
        return None
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return round(wins / (len(pos) * len(neg)), 3)


def youden(pos, neg):
    """The threshold on a score (mark when score >= thr) that maximises coverage of pos minus marks on neg, as shares; ties go to
    the higher threshold (fewer marks)."""
    best = None
    for thr in sorted(set(pos) | set(neg), reverse=True):
        j = sum(p >= thr for p in pos) / len(pos) - sum(n >= thr for n in neg) / len(neg)
        if best is None or j > best[0]:
            best = (j, thr)
    return best


def qcount(items):
    return dict(answers=len(items), questions=len({a['id'] for a in items}))


def quart(xs):
    if not xs:
        return None
    xs = sorted(xs)
    return dict(n=len(xs), q1=xs[len(xs) // 4], median=statistics.median(xs), q3=xs[(3 * len(xs)) // 4], min=xs[0], max=xs[-1])


def apply_frozen(rows, chunks, out, note):
    """Chunks SE1 never read: the FROZEN thresholds applied as they stand, per set, side and feature; nothing tuned.
    Precision and base rate over the answers with features read, as in `main` (hedged and declined counted in the denominator)."""
    lab_all = ('stuck', 'stopped wrong', 'stopped right', 'hedged', 'declined', 'no reply')
    pos_l = ('stuck', 'stopped wrong')
    res = dict(label='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (RTX 5060 Ti), first pass F, control, tokprob k 64',
               rule='scripts/pc/se1_locate.py (frozen with revision 1); FROZEN thresholds of se1_detect.py (1dadd86), applied, '
                    'not tuned', chunks=[f'{i:02d}' for i in chunks], note=note, answers=len(rows), frozen=FROZEN,
               token_check=dict(Counter(r.get('miss') or 'tokprob id equals the stored token' for r in rows if 'f' in r)),
               by_set_side_label={}, sets={})
    for r in rows:
        c = res['by_set_side_label'].setdefault(f"{r['set']}|{r['side']}|{r['label']}", Counter())
        c['answers'] += 1
        c['with a first name'] += 'f' in r
        c['features read'] += bool(r.get('f'))
    res['by_set_side_label'] = {k: dict(v) for k, v in sorted(res['by_set_side_label'].items())}
    for s in sorted({r['set'] for r in rows}):
        out_s = res['sets'][s] = {}
        if s != 'popqa':
            out_s['note'] = 'PopQA frozen thresholds applied post hoc (SE1 has no SimpleQA threshold: no right answer on its tune side)'
        for side in ('tune', 'check'):
            data = [r for r in rows if r['set'] == s and r['side'] == side]
            read = [r for r in data if r.get('f')]
            sd = out_s[side] = dict(labels={lab: qcount([r for r in data if r['label'] == lab]) for lab in lab_all
                                            if any(r['label'] == lab for r in data)}, features={})
            for f in FEATURES:
                thr = FROZEN[f]
                marked = [r for r in read if SIGN[f] * r['f'][f] >= SIGN[f] * thr]
                rd = dict(mark_when=('<= ' if SIGN[f] < 0 else '>= ') + str(thr))
                for lab in ('stuck', 'stopped wrong', 'stopped right'):
                    rd[lab] = dict(marked=qcount([r for r in marked if r['label'] == lab]),
                                   of=qcount([r for r in read if r['label'] == lab]))
                npos = sum(r['label'] in pos_l for r in read)
                mpos = sum(r['label'] in pos_l for r in marked)
                rd['marked_all'] = qcount(marked)
                rd['precision'] = round(mpos / len(marked), 3) if marked else None
                rd['base_rate'] = round(npos / len(read), 3) if read else None
                rd['lift'] = round(rd['precision'] / rd['base_rate'], 3) if marked and npos else None
                if not any(r['label'] == 'stopped right' for r in read):   # no negative class: precision and lift say nothing
                    rd['precision'] = rd['lift'] = None
                    rd['note'] = 'no stopped-right answer with features read: precision and lift not read'
                rd['marked_first_name_gold'] = dict(answers=sum(bool(r['name_gold']) for r in marked), of=len(marked))
                lead = [r['repeat_at'] - r['name_tok'] for r in marked if r['label'] == 'stuck' and r['repeat_at'] is not None]
                rd['lead_tokens_marked_stuck'] = quart(lead)
                rd['lead_negative'] = sum(x < 0 for x in lead)
                sd['features'][f] = rd
    Path(out).write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float) + '\n', encoding='utf-8')
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chunks', default=','.join(f'{i:02d}' for i in DEFAULT_CHUNKS),
                    help='F chunks, comma separated (default 00-07); any other list is read at the FROZEN thresholds only')
    ap.add_argument('--note', default='', help='a line written into the --chunks report (how those chunks were run)')
    ap.add_argument('--work', default='C:/Users/xenod/mip-work')
    ap.add_argument('--out', default=str(Path(__file__).resolve().parents[2] / 'results/modules-1201/se1-detect.json'))
    ap.add_argument('--check', action='store_true', help='read the check side (once, after the tune side is final)')
    a = ap.parse_args()
    chunks = tuple(int(x) for x in a.chunks.split(','))
    if chunks != DEFAULT_CHUNKS:
        if set(chunks) & set(DEFAULT_CHUNKS):
            raise SystemExit("a chunk list other than 00-07 must not include them (its read stays apart from SE1's tune and check)")
        rows = [read_one(*x) for x in answers(a.work, chunks)]
        print(json.dumps(apply_frozen(rows, chunks, a.out, a.note), indent=1, default=float)[:9000])
        return
    sides = ('tune', 'check') if a.check else ('tune',)
    rows = [read_one(*x, read_signals=a.check or x[0]['side'] == 'tune') for x in answers(a.work)]
    res = dict(label='4B NVFP4 W4A8 · llama.cpp+MIP · PC layer (RTX 5060 Ti), first pass F, control, tokprob k 64',
               rule='scripts/pc/se1_locate.py (frozen with revision 1); analysis pre-registered in its docstring',
               answers=len(rows), check_side_read=a.check, by_set_side_label={})
    for r in rows:
        k = f"{r['set']}|{r['side']}|{r['label']}"
        res['by_set_side_label'].setdefault(k, Counter())['answers'] += 1
        res['by_set_side_label'][k]['with a first name'] += 'f' in r
        res['by_set_side_label'][k]['features read'] += bool(r.get('f'))
    res['by_set_side_label'] = {k: dict(v) for k, v in sorted(res['by_set_side_label'].items())}
    res['token_check'] = dict(Counter(r.get('miss') or 'tokprob id equals the stored token' for r in rows
                                      if 'f' in r and (a.check or r['side'] == 'tune')))
    # seed disagreement, per question
    byq = defaultdict(list)
    for r in rows:
        byq[r['id']].append(r)
    disagree = {q: len({x['name_norm'] for x in v}) > 1 for q, v in byq.items() if len(v) == 2}
    # the 1.3 moment against the first-name moment, stopped answers
    st = [r for r in rows if r['label'] in ('stopped right', 'stopped wrong')]
    res['commit_moment'] = dict(stopped=len(st), committed_value_found_in_thinking=sum(r['commit_tok'] is not None for r in st),
                                same_token_as_first_name=sum(r['commit_tok'] is not None and r.get('name_tok') == r['commit_tok'] for r in st),
                                first_name_gold_on_stopped_right=sum(bool(r.get('name_gold')) for r in st if r['label'] == 'stopped right'))
    res['sets'] = {}
    popqa_thr = {}
    for s in ('popqa', 'simpleqa'):
        out = res['sets'][s] = {}
        tune = [r for r in rows if r['set'] == s and r['side'] == 'tune' and r.get('f')]
        check = [r for r in rows if r['set'] == s and r['side'] == 'check' and r.get('f')]
        pos_l, neg_l = ('stuck', 'stopped wrong'), ('stopped right',)
        out['tune'] = dict(positives=qcount([r for r in tune if r['label'] in pos_l]),
                           negatives=qcount([r for r in tune if r['label'] in neg_l]))
        out['check'] = None if not a.check else dict(positives=qcount([r for r in check if r['label'] in pos_l]),
                            negatives=qcount([r for r in check if r['label'] in neg_l]))
        out['seed_disagree'] = dict(questions=sum(disagree.get(q, False) for q in {r['id'] for r in rows if r['set'] == s}),
                                    of=len({r['id'] for r in rows if r['set'] == s}))
        for f in FEATURES:
            sc = lambda r: SIGN[f] * r['f'][f]  # noqa: E731
            pos = [sc(r) for r in tune if r['label'] in pos_l]
            neg = [sc(r) for r in tune if r['label'] in neg_l]
            o = out.setdefault('features', {}).setdefault(f, {})
            o['tune_auroc_not_right_vs_right'] = auroc(pos, neg)
            # the seed-disagreement reference (a cross-sample signal), tune: answers of disagreeing questions against agreeing ones
            o['tune_auroc_seed_disagree'] = auroc([sc(r) for r in tune if disagree.get(r['id'])],
                                                  [sc(r) for r in tune if r['id'] in disagree and not disagree[r['id']]])
            o['tune_median'] = {lab: statistics.median([r['f'][f] for r in tune if r['label'] == lab])
                                for lab in ('stuck', 'stopped right', 'stopped wrong') if any(r['label'] == lab for r in tune)}
            if not neg:
                o['threshold'] = None
                o['note'] = 'no stopped-right answer on tune: no negative class, no threshold (lift cannot be read inside this set)'
                continue
            j, thr = youden(pos, neg)
            popqa_thr.setdefault(f, SIGN[f] * thr) if s == 'popqa' else None
            o['threshold'] = dict(feature=f, mark_when=('<=' if SIGN[f] < 0 else '>='), value=round(SIGN[f] * thr, 4),
                                  tune_youden_j=round(j, 3))
            for side, data in (('tune', tune), ('check', check))[:len(sides)]:
                marked = [r for r in data if sc(r) >= thr]
                rd = dict()
                for lab in ('stuck', 'stopped wrong', 'stopped right'):
                    allx = [r for r in data if r['label'] == lab]
                    mk = [r for r in marked if r['label'] == lab]
                    rd[lab] = dict(marked=qcount(mk), of=qcount(allx))
                npos = sum(r['label'] in pos_l for r in data)
                mpos = sum(r['label'] in pos_l for r in marked)
                rd['precision'] = round(mpos / len(marked), 3) if marked else None
                rd['base_rate'] = round(npos / len(data), 3) if data else None
                rd['lift'] = round(rd['precision'] / rd['base_rate'], 3) if marked and npos else None
                # the step back's cost (ruling 2026-12-02): of the marked answers, those whose first name is in fact gold
                rd['marked_first_name_gold'] = dict(answers=sum(bool(r['name_gold']) for r in marked), of=len(marked))
                lead = [r['repeat_at'] - r['name_tok'] for r in marked if r['label'] == 'stuck' and r['repeat_at'] is not None]
                rd['lead_tokens_marked_stuck'] = quart(lead)
                rd['lead_negative'] = sum(x < 0 for x in lead)
                rd['marked_stuck_no_repeated_line'] = sum(r['label'] == 'stuck' and r['repeat_at'] is None for r in marked)
                o[side] = rd
        # (d): names in stuck answers, on questions with a gold name among them
        d_out = out['names_in_stuck'] = {}
        for side in sides:
            st_rows = [r for r in rows if r['set'] == s and r['side'] == side and r['label'] == 'stuck']
            qs = {r['id'] for r in st_rows if any(n['gold'] for n in r.get('names', []))}
            names = [(r['id'], n) for r in st_rows if r['id'] in qs for n in r.get('names', []) if n['f']]
            dd = d_out[side] = dict(questions=len(qs), names_read=len(names), gold_names=sum(n['gold'] for _, n in names),
                                    gold_by_short_alias_only=sum(n['gold'] and n['short_only'] for _, n in names))
            for f in FEATURES:
                g = [SIGN[f] * n['f'][f] for _, n in names if n['gold']]
                w = [SIGN[f] * n['f'][f] for _, n in names if not n['gold']]
                per_q = Counter()
                for q in qs:
                    gq = [SIGN[f] * n['f'][f] for qq, n in names if qq == q and n['gold']]
                    wq = [SIGN[f] * n['f'][f] for qq, n in names if qq == q and not n['gold']]
                    if gq and wq:
                        per_q['wrong names less sure' if statistics.median(wq) > statistics.median(gq) else
                              'gold names less sure or equal'] += 1
                dd[f] = dict(auroc_wrong_vs_gold=auroc(w, g), per_question=dict(per_q),
                             median_gold=statistics.median([n['f'][f] for _, n in names if n['gold']]) if g else None,
                             median_wrong=statistics.median([n['f'][f] for _, n in names if not n['gold']]) if w else None)
        # the first name gold or not, all answers with a first name, tune (a name-level view of the same moment)
        out['first_name_gold_vs_not_tune'] = {f: auroc([SIGN[f] * r['f'][f] for r in tune if not r['name_gold']],
                                                       [SIGN[f] * r['f'][f] for r in tune if r['name_gold']]) for f in FEATURES}
        out['first_name_gold_tune'] = qcount([r for r in tune if r['name_gold']])
        # shape 2 at the 1.3 moment (the committed value's first occurrence in the thinking): stopped right against stopped wrong
        cm = out['commit_moment'] = {}
        for side in sides:
            stp = [r for r in rows if r['set'] == s and r['side'] == side and r['label'] in ('stopped right', 'stopped wrong')]
            rd = cm[side] = {lab: dict(answers=sum(r['label'] == lab for r in stp),
                                       value_found=sum(r['label'] == lab and r['commit_tok'] is not None for r in stp),
                                       features_read=sum(r['label'] == lab and bool(r.get('commit_f')) for r in stp))
                             for lab in ('stopped right', 'stopped wrong')}
            for f in FEATURES:
                w = [r['commit_f'][f] for r in stp if r.get('commit_f') and r['label'] == 'stopped wrong']
                g = [r['commit_f'][f] for r in stp if r.get('commit_f') and r['label'] == 'stopped right']
                thr = popqa_thr.get(f)
                rd[f] = dict(auroc_wrong_vs_right=auroc([SIGN[f] * x for x in w], [SIGN[f] * x for x in g]),
                             median_right=statistics.median(g) if g else None, median_wrong=statistics.median(w) if w else None,
                             stopped_wrong_beyond_popqa_tune_threshold=None if thr is None else
                             sum(SIGN[f] * x >= SIGN[f] * thr for x in w),
                             stopped_right_beyond_popqa_tune_threshold=None if thr is None else
                             sum(SIGN[f] * x >= SIGN[f] * thr for x in g))
            if s != 'popqa':
                rd['note'] = 'PopQA tune thresholds applied post hoc (no right answer in this set to tune on); not a measured operating point'
    if FROZEN and a.check:
        got = {f: res['sets']['popqa']['features'][f]['threshold']['value'] for f in FEATURES}
        if got != FROZEN:
            raise SystemExit(f'the tune thresholds moved: {got} against {FROZEN} (1dadd86)')
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float) + '\n', encoding='utf-8')
    print(json.dumps(res, indent=1, default=float)[:6000])


if __name__ == '__main__':
    main()
