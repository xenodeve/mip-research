"""SE5's fork read (modules master plan SE5; criterion pinned in results/modules-1205/se5-criterion.json, which this script follows and
never changes): each form arm (`passage`, `subject_relation`) against this round's `fact_line` rerun, paired on a pair list fixed
before the read from the bank, se5-eligible.json and se5-extract-gold.json, never from the records present.

    python scripts/pc/se5_fork_read.py read ROOT --bank BANK.jsonl [--eligible E.json] [--extract-gold G.json] > out.json
    python scripts/pc/se5_fork_read.py bank --form FORM --bank BANK.jsonl --out FORM-BANK.jsonl [--first N]
    python scripts/pc/se5_fork_read.py smoke ROOT --oracle FACTS.jsonl

ROOT holds one folder per form (fact_line/, passage/, subject_relation/), each with fact/ (fork_probe's records.json and arm.json,
tools.igc.answer_check's verdicts.json) and llama.log, as scripts/pc/se5_fork_run.sh leaves them. A folder with the launcher's
`SMOKE` marker is refused by `read`: smoke records are never pooled into the round.

Printed: counts, ids, booleans and p only. No gold alias, extract, fact, reply or verdict text leaves this script (the reader's verdicts
are read through se3_fork_read.load, the path the SE3 readers use, and only `same` / not `same` / missing is counted).

  pairs      per form: (orig_key, fork_k) for every fork of the form's eligible list x fork_k 0..samples-1. The form's eligible forks
             are the bank's forks less the form's left_out_keys (se5-eligible.json) less the forks whose extract holds no gold alias
             (se5-extract-gold.json `not_exact`, kind `wrong`): fact_line 55, passage 52, subject_relation 38.
  validity   the read is valid only when the fact_line reference has a finished record on every pair of the form's list; a pair with
             no reference record never scores (listed). A form answer with no record counts wrong and stays in its pair. A `length`
             finish counts wrong on either side, whatever `right` says. A form answer with no verdict counts wrong under the reader; a
             reference answer with no verdict is listed and marks the reader's read incomplete.
  score      rule (record `right`), reader (verdict `same`); per scorer form-only, fact_line-only, both, neither, their distinct
             questions, lead, one-sided sign test; passes = lead >= 2 and p < 0.05; by set beside it.
  stops      (a) wrong atom: every `steered value` event with what=retrieved on the form's records whose value holds no gold alias as
             a whole-token run (se3_fork_read.whole; gold = the bank row's `answer`), listed by id; unapplied events counted apart.
             (b) right -> wrong by the steer, per scorer: every pair right under fact_line, wrong under the form, with the form's steer
             applied (STOP_right_to_wrong_wide: the stop as briefed), with loop acts, finish and tokens. The criterion's stop is
             narrower (the wrong value stands in the form's extract and not in the fact line); that needs a read of the wide list, so
             only a word-level lead is printed beside it: a word of the form reply's committed statements, not a function word and
             not a word of the question, stands in the form's steered value and not in fact_line's (lead_value_in_form_extract_only;
             a lead, never a stop: a passage holds many words a fact line lacks).
             Stop (a) is complete only when every answer with an applied `retrieved` event has a `steered value` event to check
             (steer_applied_without_steered_value, atom_check_complete).
"""
import argparse
import hashlib
import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc.suite_score import COMMA, FUNCTION_WORDS, committed_statements, normalize_answer  # noqa: E402


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


FR = _load('se3_fork_read_for_se5', 'scripts/pc/se3_fork_read.py')
one_line, whole, sign_p, split, LOOP_KINDS = FR.one_line, FR.whole, FR.sign_p, FR.split, FR.LOOP_KINDS

FORMS = ('fact_line', 'passage', 'subject_relation')
REFERENCE = 'fact_line'
ARM = 'fact'                       # every form runs fork_probe --arm fact; the form is --search-form
SAMPLES = 2                        # --samples 2, the criterion's `common`
SMOKE = 'SMOKE'                    # the marker file se5_fork_run.sh --smoke writes in its root
RUNAWAY = ('length',)              # the criterion's `runaways`: a length finish counts wrong
EXPECT_FORKS = dict(fact_line=55, passage=52, subject_relation=38)   # se5-criterion.json `pairs` / `extract_gold_result`
DEF_ELIGIBLE = ROOT / 'results/modules-1205/se5-eligible.json'
DEF_EXTRACT = ROOT / 'results/modules-1205/se5-extract-gold.json'
NO_PLAN = re.compile(r'no plan for slot \d+ seq (\d+)')


# ---- the pair list, fixed before the read ---------------------------------------------------------------------------------------

def bank_rows(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]


def fork_key(row):
    return f"{row['id']}#{row['sample']}"


def no_gold_forks(extract_gold, form):
    return sorted(x['fork'] for x in (extract_gold['forms'].get(form) or {}).get('not_exact', []) if x.get('kind') == 'wrong')


def eligible_forks(keys, eligible, extract_gold, form):
    """The form's forks, in the bank's order: the bank less left_out_keys less the extracts with no gold alias."""
    out = set(eligible['forms'][form]['left_out_keys']) | set(no_gold_forks(extract_gold, form))
    return [k for k in keys if k not in out]


def pair_list(forks, samples=SAMPLES):
    return [(k, j) for k in forks for j in range(samples)]


# ---- records ------------------------------------------------------------------------------------------------------------------

def arm_folder(root, form):
    return Path(root) / form / ARM


def load_arm(root, form):
    """records keyed (orig_key, fork_k), verdicts, arm.json; a missing records.json is an arm with no records."""
    d = arm_folder(root, form)
    if not (d / 'records.json').exists():
        return {}, {}, {}
    recs, ver = FR.load(Path(root) / form, ARM)
    arm = json.loads((d / 'arm.json').read_text(encoding='utf-8')) if (d / 'arm.json').exists() else {}
    return {(r['orig_key'], r['fork_k']): r for r in recs}, ver, arm


def vkey(r):
    return f"{r['id']}#{r['sample']}"


def is_finished(r):
    return r is not None and bool(r.get('finish'))


def rule_right(r):
    return is_finished(r) and r['finish'] not in RUNAWAY and bool(r.get('right'))


def reader_right(r, ver):
    return is_finished(r) and r['finish'] not in RUNAWAY and (ver.get(vkey(r)) or {}).get('verdict') == 'same'


def has_verdict(r, ver):
    return r is not None and (ver.get(vkey(r)) or {}).get('verdict') is not None


def steers(r):
    return [e for e in (r or {}).get('events') or [] if e.get('kind') == 'steered value' and e.get('what') == 'retrieved']


def retrieved(r):
    return [e for e in (r or {}).get('events') or [] if e.get('kind') == 'retrieved']


def applied(e):
    return bool(e.get('done')) and e.get('applied') is not False


def steer_applied(r):
    return any(applied(e) for e in steers(r)) or any(e.get('applied') is True for e in retrieved(r))


def loop_acts(r):
    return {k: sum(1 for e in (r or {}).get('events') or [] if e.get('kind') == k) for k in LOOP_KINDS}


def set_of(orig_key):
    return orig_key.split('-', 1)[0]


# ---- the read -----------------------------------------------------------------------------------------------------------------

def checks(root, form, arm, ref_arm, oracle_sha):
    bad = []
    if (Path(root) / SMOKE).exists() or (Path(root) / form / SMOKE).exists():
        bad.append('smoke folder')
    for name, a, want in ((form, arm, form), (REFERENCE, ref_arm, REFERENCE)):
        if not a:
            continue
        if a.get('search_form') != want:
            bad.append(f'{name}: arm.json search_form is not {want}')
        if a.get('arm') != ARM:
            bad.append(f'{name}: arm.json arm is not {ARM}')
        if a.get('samples') != SAMPLES or a.get('seed') != 1:
            bad.append(f'{name}: arm.json samples/seed are not {SAMPLES}/1')
        if oracle_sha and a.get('oracle_sha256') != oracle_sha:
            bad.append(f'{name}: oracle sha256 differs from se5-eligible.json')
    return bad


def wrong_atoms(recs, gold):
    stop, unapplied, unseen, c = [], [], [], Counter()
    for k, r in sorted(recs.items()):
        if any(e.get('applied') is True for e in retrieved(r)) and not steers(r):
            unseen.append(f'{k[0]}/{k[1]}')   # an applied steer whose value no event records: the atom cannot be checked
        g = gold.get(r['id']) or list(r.get('answer') or [])
        for e in steers(r):
            c['steered_value_events'] += 1
            if not applied(e):
                unapplied.append(f'{k[0]}/{k[1]}')
                c['not_applied'] += 1
            if not any(whole(one_line(e.get('value')), a) for a in g):
                stop.append(f'{k[0]}/{k[1]}')
            else:
                c['gold_whole'] += 1
        c['retrieved_events'] += len(retrieved(r))
        c['answers_with_steer_applied'] += steer_applied(r)
    return dict(counts=dict(c), STOP_wrong_atom=sorted(set(stop)), not_applied=sorted(set(unapplied)),
                steer_applied_without_steered_value=unseen, atom_check_complete=not unseen)


def narrow(form_rec, ref_rec, question=''):
    """The criterion's (b), a word-level proxy: a word of the form reply's committed statements (suite_score.committed_statements,
    normalize_answer; function words dropped) stands in the form's steered value and not in fact_line's. A lead for the read of the
    wide list, not a verdict: which value the reply committed to is the reader's question."""
    fv = set(normalize_answer(' '.join(one_line(e.get('value')) for e in steers(form_rec))).split())
    rv = set(normalize_answer(' '.join(one_line(e.get('value')) for e in steers(ref_rec))).split())
    said = set(normalize_answer(' '.join(committed_statements(form_rec.get('text') or ''))).split())
    asked = set(normalize_answer(question or '').split())
    return bool({w for w in said & fv - rv - asked if w not in FUNCTION_WORDS and w != COMMA})


def read_form(root, form, keys, eligible, extract_gold, gold, expect=EXPECT_FORKS, questions=None, bank_ok=True):
    forks = eligible_forks(keys, eligible, extract_gold, form)
    pairs = pair_list(forks)
    F, fv, farm = load_arm(root, form)
    R, rv, rarm = load_arm(root, REFERENCE)
    out = dict(form=form, forks=len(forks), q=len({k.rsplit('#', 1)[0] for k in forks}), pairs=len(pairs),
               forks_expected=expect.get(form), forks_as_expected=len(forks) == expect.get(form),
               left_out_no_gold_alias=no_gold_forks(extract_gold, form))
    bad = checks(root, form, farm, rarm, eligible.get('oracle_sha256'))
    ref_missing = [f'{k}/{j}' for k, j in pairs if not is_finished(R.get((k, j)))]
    form_missing = [f'{k}/{j}' for k, j in pairs if not is_finished(F.get((k, j)))]
    ref_no_verdict = [f'{k}/{j}' for k, j in pairs if is_finished(R.get((k, j))) and not has_verdict(R[(k, j)], rv)]
    form_no_verdict = [f'{k}/{j}' for k, j in pairs if is_finished(F.get((k, j))) and not has_verdict(F[(k, j)], fv)]
    seed_mismatch = [f'{k}/{j}' for k, j in pairs if (k, j) in F and (k, j) in R and F[(k, j)].get('seed') != R[(k, j)].get('seed')]
    extra = sorted(f'{k}/{j}' for k, j in F if (k, j) not in set(pairs))
    out.update(refused=bad, reference_missing=ref_missing, form_missing_counted_wrong=form_missing,
               reference_no_verdict=ref_no_verdict, form_no_verdict_counted_wrong=form_no_verdict, seed_mismatch=seed_mismatch,
               form_records_outside_pair_list=extra,
               runaways=dict(form=sum(1 for p in pairs if (F.get(p) or {}).get('finish') in RUNAWAY),
                             reference=sum(1 for p in pairs if (R.get(p) or {}).get('finish') in RUNAWAY)),
               finish=dict(form=dict(Counter((F.get(p) or {}).get('finish') for p in pairs)),
                           reference=dict(Counter((R.get(p) or {}).get('finish') for p in pairs))))
    out['bank_sha256_matches'] = bank_ok
    out['valid'] = not bad and not ref_missing and not seed_mismatch and out['forks_as_expected'] and bank_ok
    out['reader_complete'] = not ref_no_verdict
    scored = [p for p in pairs if is_finished(R.get(p))]   # a pair with no reference record never scores
    out['pairs_scored'] = len(scored)
    scorers = (('rule', rule_right, rule_right), ('reader', lambda r: reader_right(r, fv), lambda r: reader_right(r, rv)))
    res = {}
    for name, ff, rf in scorers:
        def tally(ps):
            c, qf, qr = Counter(), set(), set()
            for p in ps:
                a, b = ff(F.get(p)), rf(R[p])
                c['both' if a and b else 'form_only' if a else 'fact_line_only' if b else 'neither'] += 1
                if a and not b:
                    qf.add(p[0].rsplit('#', 1)[0])
                if b and not a:
                    qr.add(p[0].rsplit('#', 1)[0])
            lead = c['form_only'] - c['fact_line_only']
            pv = sign_p(c['form_only'], c['fact_line_only'])
            return dict(pairs=len(ps), **{k: c[k] for k in ('form_only', 'fact_line_only', 'both', 'neither')},
                        form_only_q=len(qf), fact_line_only_q=len(qr), lead=lead, sign_p_one_sided=float(f'{pv:.3g}'),
                        passes=lead >= 2 and pv < 0.05,
                        form_right=sum(bool(ff(F.get(p))) for p in ps), fact_line_right=sum(bool(rf(R[p])) for p in ps))
        res[name] = tally(scored)
        res[name]['by_set'] = {s: tally([p for p in scored if set_of(p[0]) == s]) for s in sorted({set_of(p[0]) for p in scored})}
        for v in res[name]['by_set'].values():
            v.pop('passes')
    out['scores'] = res
    out['pass_rule_and_reader'] = bool(out['valid'] and out['reader_complete'] and res['rule']['passes'] and res['reader']['passes'])
    form_recs = {p: F[p] for p in pairs if p in F}
    out['stop_wrong_atom'] = wrong_atoms(form_recs, gold)
    out['reference_atoms'] = wrong_atoms({p: R[p] for p in pairs if p in R}, gold)
    r2w = []
    for name, ff, rf in scorers:
        for p in scored:
            fr = F.get(p)
            if rf(R[p]) and not ff(fr) and fr is not None and steer_applied(fr):
                r2w.append(dict(by=name, pair=f'{p[0]}/{p[1]}', id=fr['id'], sample=fr['sample'],
                                lead_value_in_form_extract_only=narrow(fr, R[p], (questions or {}).get(fr['id'], '')),
                                form_extract_differs_from_fact_line=[one_line(e.get('value')) for e in steers(fr)] !=
                                [one_line(e.get('value')) for e in steers(R[p])],
                                form_finish=fr.get('finish'), fact_line_finish=R[p].get('finish'),
                                form_loop_acts=loop_acts(fr), fact_line_loop_acts=loop_acts(R[p]),
                                form_tokens=fr.get('tokens'), fact_line_tokens=R[p].get('tokens')))
    out['right_to_wrong_steer_applied'] = r2w
    out['STOP_right_to_wrong_wide'] = sorted({x['pair'] for x in r2w})
    out['lead_right_to_wrong_value_in_form_extract_only'] = sorted({x['pair'] for x in r2w if x['lead_value_in_form_extract_only']})
    out['tokens'] = dict(form=sum((F.get(p) or {}).get('tokens') or 0 for p in pairs),
                         reference=sum((R.get(p) or {}).get('tokens') or 0 for p in pairs))
    return out


def read(root, bank, eligible, extract_gold, forms=('passage', 'subject_relation'), expect=EXPECT_FORKS):
    rows = bank_rows(bank)
    keys = [fork_key(r) for r in rows]
    gold, questions = {}, {}
    for r in rows:
        gold.setdefault(r['id'], list(r.get('answer') or []))
        questions.setdefault(r['id'], r.get('question') or '')
    sha = hashlib.sha256(Path(bank).read_bytes()).hexdigest()
    head = dict(bank_forks=len(keys), bank_sha256_matches=sha == eligible.get('bank_sha256'),
                reference_forks=len(eligible_forks(keys, eligible, extract_gold, REFERENCE)))
    return dict(head=head, forms={f: read_form(root, f, keys, eligible, extract_gold, gold, expect, questions,
                                               head['bank_sha256_matches']) for f in forms})


def form_extractor(store, dump, oracle_path):
    """(form, bank row) -> the form's extract as one line, or None: the call fork_probe.search_fact makes and se5_extract_gold.py
    repeats (search_steer.make_retriever('oracle', form), then retrieve and extract). One retriever per form, kept open."""
    from tools.igc import search_steer as SS
    rets = {}

    def ext(form, row):
        if form not in rets:
            rets[form] = SS.make_retriever('oracle', store=str(store), oracle=str(oracle_path), form=form, dump=str(dump))
        q = row.get('question') or ''
        atom, line = rets[form].extract(rets[form].retrieve(row['id'], q), q)
        return None if atom is None else one_line(line)
    return ext


def smoke(root, oracle, extractor=None):
    """The criterion's smoke check, booleans per record: a retrieved event applied with form == the arm's form; a steered value;
    it equals the oracle line (expected for fact_line only); no `no plan for slot N seq 0` in llama.log. With an extractor (the
    criterion's 'a steered value whose value is the form's line'): the steered value equals the form's own extract recomputed from
    the form's bank row (steered_eq_form_extract), and whether that extract is the oracle line itself (form_extract_eq_oracle_line:
    true means this record cannot tell the form from fact_line). Booleans and ids only."""
    out = {}
    for form in FORMS:
        recs, _, _ = load_arm(root, form)
        bank = {}
        bf = Path(root) / form / 'bank.jsonl'
        if extractor is not None and bf.exists():
            bank = {fork_key(x): x for x in bank_rows(bf)}
        rows = []
        for (k, j), r in sorted(recs.items()):
            o = oracle.get(str(r['id']))
            line = one_line(o.get('fact')) if o else None
            ret, st = retrieved(r), steers(r)
            row = dict(pair=f'{k}/{j}', finish=r.get('finish'),
                       retrieved_applied_form=any(e.get('applied') is True and e.get('form') == form for e in ret),
                       steered_value=bool(st), steered_applied=any(applied(e) for e in st),
                       steered_eq_oracle_line=any(line is not None and one_line(e.get('value')) == line for e in st))
            if extractor is not None:
                b = bank.get(k)
                ex = extractor(form, b) if b is not None else None
                row['form_extract_found'] = ex is not None
                row['steered_eq_form_extract'] = ex is not None and any(one_line(e.get('value')) == ex for e in st)
                row['form_extract_eq_oracle_line'] = ex is not None and line is not None and ex == line
            rows.append(row)
        log = Path(root) / form / 'llama.log'
        seq0 = later = 0
        if log.exists():
            for m in NO_PLAN.finditer(log.read_text(encoding='utf-8', errors='replace')):
                seq0 += m.group(1) == '0'
                later += m.group(1) != '0'
        out[form] = dict(records=len(recs), rows=rows, no_plan_seq0=seq0, no_plan_later=later)
    return out


def write_bank(form, bank, out, eligible, extract_gold, first=None):
    rows = bank_rows(bank)
    keep = set(eligible_forks([fork_key(r) for r in rows], eligible, extract_gold, form))
    sel = [r for r in rows if fork_key(r) in keep]
    if first is not None:
        sel = sel[:first]
    lines = Path(bank).read_text(encoding='utf-8').splitlines()
    want = {fork_key(r) for r in sel}
    kept = [ln for ln in lines if ln.strip() and fork_key(json.loads(ln)) in want]   # the bank's own lines, byte for byte
    Path(out).write_text(''.join(ln + '\n' for ln in kept), encoding='utf-8')
    return dict(form=form, bank_forks=len(rows), written=len(kept))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('read')
    r.add_argument('root', type=Path)
    r.add_argument('--bank', type=Path, required=True)
    r.add_argument('--eligible', type=Path, default=DEF_ELIGIBLE)
    r.add_argument('--extract-gold', type=Path, default=DEF_EXTRACT)
    b = sub.add_parser('bank')
    b.add_argument('--form', choices=FORMS, required=True)
    b.add_argument('--bank', type=Path, required=True)
    b.add_argument('--out', type=Path, required=True)
    b.add_argument('--first', type=int, default=None)
    b.add_argument('--eligible', type=Path, default=DEF_ELIGIBLE)
    b.add_argument('--extract-gold', type=Path, default=DEF_EXTRACT)
    s = sub.add_parser('smoke')
    s.add_argument('root', type=Path)
    s.add_argument('--oracle', type=Path, required=True)
    s.add_argument('--store', type=Path, default=Path('C:/Users/xenod/mip-work/wiki/dk1-store'), help="the form's store (se5_fork_run.sh's)")
    s.add_argument('--dump', type=Path, default=Path('C:/Users/xenod/mip-work/wiki/dump/20231101.en'), help="the form's dump (se5_fork_run.sh's)")
    s.add_argument('--no-extract', action='store_true', help='skip the recomputed extract (no store or dump on this machine)')
    a = ap.parse_args(argv)
    if a.cmd == 'smoke':
        oracle = {str(x['id']): x for x in bank_rows(a.oracle)}
        ext = None if a.no_extract else form_extractor(a.store, a.dump, a.oracle)
        print(json.dumps(smoke(a.root, oracle, ext), indent=1, ensure_ascii=True))
        return
    eligible = json.loads(a.eligible.read_text(encoding='utf-8'))
    extract_gold = json.loads(a.extract_gold.read_text(encoding='utf-8'))
    if a.cmd == 'bank':
        print(json.dumps(write_bank(a.form, a.bank, a.out, eligible, extract_gold, a.first)))
        return
    print(json.dumps(read(a.root, a.bank, eligible, extract_gold), indent=1, ensure_ascii=True))


if __name__ == '__main__':
    main()
