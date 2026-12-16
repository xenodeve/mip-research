"""The read of MIP-Search SE3's check side: a live paired run, the reference against the arm that steers a retrieved fact
(`--search-steer`) into the thinking after SE1's step back. It reproduces the measures of results/modules-1201/se3-check-oracle.json
(`atoms_note`, `uptake_summary`, the rule and reader counts of `result`, `rule_reader_disagree_note`), whose scratchpad script was never
committed.

    python scripts/pc/se3_check_read.py --ref DIR --arm DIR --rows ROWS.jsonl --oracle FACTS.jsonl [--out FILE]

Each DIR holds records.json (tir4b) and verdicts.json (tools.igc.answer_check, keyed `id#sample`), as pc_firstpass.sh and
scripts/lanta/finish-pair-on-pc.sh leave them. ROWS gives the gold (`answer`, a list of aliases) by id; FACTS is the oracle's fact line by
id (`fact`), the file --search-oracle read.

Printed: counts, ids, booleans and p only. No gold alias, fact, steered value or reply text leaves this script; every comparison is made
in code.

  atoms     every `steered value` event with what=retrieved (the channel's steer of the fact): its value equals the row's oracle line
            (whitespace joined), it holds a gold alias as a whole-token run (suite_score.normalize_answer), it was applied (`done`, and
            not marked `applied: False` by tir4b.mark_applied), it stands in the thinking; beside them the `retrieved` events (tir4b, one
            per act of search_steer with an atom), their `applied`, and the step backs (`stream action` by search_steer). A steered atom
            with no gold alias is the finding that stops the mechanism (STOP_atom_without_gold_alias). `injected` (tokens put in, not the
            model's) is read both ways: answers with an applied steer and injected 0 (the record's `injected_zero_on_applied`, a steer
            that left no token would be a lie), and apart the answers with no applied steer, injected 0 or not (loop closes inject too).
  uptake    over the marked arm answers (a `retrieved` event: stepped back and steered), the gold aliases the steered atom holds; the
            answer holds one when a committed statement (suite_score.committed_statements) reads one as `right` (_alias_reading),
            split by the rule's right and wrong; the reader's `same` beside it and the reference twin's rule and reader.
            Marked pairs carry every touched gain and loss; the unmarked pairs' gains and losses are counted apart.
  pairs     (id, sample) in both folders, per scorer: rule (`right`), reader (verdict `same`), rule and reader (both): arm-only,
            ref-only, their distinct questions, the lead and the one-sided sign test (lead >= 2, p < 0.05: scripts/colab/select_best).
  disagree  per folder, the answers where the rule and the reader differ: id, the rule's right, the reader's verdict; counted by kind.
"""
import argparse
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc.suite_score import _alias_reading, committed_statements  # noqa: E402


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SB = _load('select_best_for_se3chk', 'scripts/colab/select_best.py')
FR = _load('se3_fork_read_for_se3chk', 'scripts/pc/se3_fork_read.py')
one_line, whole, split = FR.one_line, FR.whole, FR.split
KIND = 'retrieved'


def key(r):
    return f"{r['id']}#{r['sample']}"


def jsonl(path):
    out = {}
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        if line.strip():
            x = json.loads(line)
            out[str(x['id'])] = x
    return out


def steers(r):
    return [e for e in r.get('events') or [] if e.get('kind') == 'steered value' and e.get('what') == KIND]


def retrieved(r):
    return [e for e in r.get('events') or [] if e.get('kind') == KIND]


def step_backs(r):
    return [e for e in r.get('events') or [] if e.get('kind') == 'stream action' and e.get('by') == 'search_steer']


def applied(e):
    return bool(e.get('done')) and e.get('applied') is not False


def verdict(ver, r):
    return (ver.get(key(r)) or {}).get('verdict')


def gold_of(rows, r):
    row = rows.get(str(r['id']))
    return list(row['answer']) if row is not None else list(r.get('answer') or [])


def atoms(arm, rows, oracle):
    c = Counter()
    stop, unapplied, multi, inj_applied = [], [], [], []
    inj_unapplied = Counter()
    for r in arm:
        gold = gold_of(rows, r)
        o = oracle.get(str(r['id']))
        line = one_line(o.get('fact')) if o else None
        think = one_line(split(r.get('text') or '')[0])
        ret, st = retrieved(r), steers(r)
        c['retrieved_events'] += len(ret)
        c['retrieved_applied'] += sum(e.get('applied') is True for e in ret)
        c['steered_value_events'] += len(st)
        c['step_backs'] += len(step_backs(r))
        c['search_step_back_without_atom'] += sum(e.get('kind') == 'search step back' for e in r.get('events') or [])
        if len(ret) > 1:
            multi.append(key(r))
        for e in ret:
            if e.get('applied') is not True:
                unapplied.append(key(r))
        for e in st:
            v = one_line(e.get('value'))
            eq = line is not None and v == line
            g = any(whole(v, a) for a in gold)
            ap = applied(e)
            c['value_eq_oracle'] += eq
            c['value_eq_oracle_raw'] += o is not None and e.get('value') == o.get('fact')
            c['gold_whole'] += g
            c['applied'] += ap
            c['gold_whole_and_applied'] += g and ap
            c['in_thinking'] += bool(v) and v in think
            if not g:
                stop.append(key(r))
        any_applied = any(applied(e) for e in st) or any(e.get('applied') is True for e in ret)
        if any_applied and not r.get('injected'):
            inj_applied.append(key(r))
        if not any_applied:
            inj_unapplied['injected_zero' if not r.get('injected') else 'injected_nonzero'] += 1
    return dict(counts=dict(c), STOP_atom_without_gold_alias=sorted(stop), unapplied=sorted(unapplied),
                multi_steer_answers=len(multi), multi_steer_ids=sorted(multi), injected_zero_on_applied=sorted(inj_applied),
                answers_with_no_applied_steer=dict(inj_unapplied))


def _block(keys, a_ok, r_ok):
    k = [x for x in keys if a_ok[x] and not r_ok[x]]
    m = [x for x in keys if r_ok[x] and not a_ok[x]]
    both = sum(1 for x in keys if a_ok[x] and r_ok[x])
    q = lambda ids: len({x.rsplit('#', 1)[0] for x in ids})  # noqa: E731
    lead = len(k) - len(m)
    p = SB.sign_p(len(k), len(k) + len(m))
    return dict(pairs=len(keys), both=both, neither=len(keys) - both - len(k) - len(m), arm_only=len(k), ref_only=len(m), lead=lead,
                p=float(f'{p:.3g}'), passes=lead >= SB.MIN_NET and p < SB.ALPHA, arm_only_q=q(k), ref_only_q=q(m),
                arm_only_ids=sorted(k), ref_only_ids=sorted(m))


def scores(recs, ver):
    rule = {key(r): bool(r.get('right')) for r in recs}
    v = {key(r): verdict(ver, r) for r in recs}
    reader = {k: x == 'same' for k, x in v.items()}
    return rule, reader, {k: rule[k] and reader[k] for k in rule}, v


def side(recs, ver):
    rule, reader, both, v = scores(recs, ver)
    dis = sorted([k, rule[k], v[k]] for k in rule if rule[k] != reader[k])
    kinds = Counter(f"rule {'right' if r else 'wrong'} / reader {x}" for _, r, x in dis)
    return dict(answers=len(recs), questions=len({str(r['id']) for r in recs}), rule=sum(rule.values()), reader=sum(reader.values()),
                rule_and_reader=sum(both.values()), rule_q=len({k.rsplit('#', 1)[0] for k in rule if rule[k]}),
                reader_q=len({k.rsplit('#', 1)[0] for k in reader if reader[k]}),
                verdicts=dict(Counter(x for x in v.values() if x is not None)), no_verdict=sorted(k for k, x in v.items() if x is None),
                rule_reader_disagree=dis, rule_reader_disagree_kinds=dict(kinds),
                retrieved_events=sum(len(retrieved(r)) for r in recs))


def read(ref, arm, ref_ver, arm_ver, rows, oracle):
    """ref, arm: records (lists); *_ver: verdicts by `id#sample`; rows: gold rows by id; oracle: fact lines by id."""
    R, A = {key(r): r for r in ref}, {key(r): r for r in arm}
    keys = sorted(R.keys() & A.keys())
    out = dict(pairs=len(keys), missing_ref=sorted(A.keys() - R.keys()), missing_arm=sorted(R.keys() - A.keys()),
               ids_not_in_rows=sorted({str(r['id']) for r in ref + arm} - set(rows)),
               gold_differs_from_record=sum(1 for r in ref + arm if str(r['id']) in rows
                                            and list(rows[str(r['id'])]['answer']) != list(r.get('answer') or [])),
               oracle_ids_used=len({str(r['id']) for r in arm} & set(oracle)),
               ref=side(ref, ref_ver), arm=side(arm, arm_ver))
    ra, rd, rb, _ = scores(arm, arm_ver)
    fa, fd, fb, _ = scores(ref, ref_ver)
    out['pairs_by'] = dict(rule=_block(keys, ra, fa), reader=_block(keys, rd, fd), rule_and_reader=_block(keys, rb, fb))
    out['pass_rule_and_reader'] = out['pairs_by']['rule']['passes'] and out['pairs_by']['reader']['passes']
    out['atoms'] = atoms(arm, rows, oracle)

    marked = [k for k in keys if retrieved(A[k])]
    unmarked = [k for k in keys if not retrieved(A[k])]
    up = Counter()
    for k in marked:
        r = A[k]
        held = [a for a in gold_of(rows, r) if any(whole(one_line(e.get('value')), a) for e in steers(r))]
        com = bool(held) and any(_alias_reading(s, held) == 'right' for s in committed_statements(r.get('text') or ''))
        side_ = 'right' if ra[k] else 'wrong'
        up[f'marked_{side_}'] += 1
        up[f'committed_gold_{side_}'] += com
        up[f'reader_same_{side_}'] += rd[k]
        up['ref_rule_right_on_marked'] += fa[k]
        up['ref_reader_same_on_marked'] += fd[k]
    for name in ('marked_right', 'marked_wrong', 'committed_gold_right', 'committed_gold_wrong', 'reader_same_right',
                 'reader_same_wrong', 'ref_rule_right_on_marked', 'ref_reader_same_on_marked'):
        up.setdefault(name, 0)
    out['uptake'] = dict(up)
    out['marked_answers'] = len(marked)
    out['marked_q'] = len({k.rsplit('#', 1)[0] for k in marked})
    out['arm_rule_right_unmarked'] = sum(ra[k] for k in unmarked)

    def gl(ks):
        return dict(n=len(ks), rule_gain=sum(ra[k] and not fa[k] for k in ks), rule_loss=sum(fa[k] and not ra[k] for k in ks),
                    reader_gain=sum(rd[k] and not fd[k] for k in ks), reader_loss=sum(fd[k] and not rd[k] for k in ks))
    out['touched'] = gl(marked)
    out['unmarked_pairs'] = gl(unmarked)
    t = out['touched']
    out['STOP_touched_losses_gt_gains'] = dict(rule=t['rule_loss'] > t['rule_gain'], reader=t['reader_loss'] > t['reader_gain'])
    return out


def read_dirs(ref_dir, arm_dir, rows_path, oracle_path):
    def load(d):
        d = Path(d)
        recs = json.loads((d / 'records.json').read_text(encoding='utf-8'))
        vp = d / 'verdicts.json'
        return recs, (json.loads(vp.read_text(encoding='utf-8')) if vp.exists() else {})
    ref, rv = load(ref_dir)
    arm, av = load(arm_dir)
    res = read(ref, arm, rv, av, jsonl(rows_path), jsonl(oracle_path))
    res.update(ref_dir=str(ref_dir), arm_dir=str(arm_dir))
    return res


def summary(r):
    a, u, p = r['atoms']['counts'], r['uptake'], r['pairs_by']
    n = a.get('steered_value_events', 0)
    lines = [f"atoms: steered values {n} (retrieved events {a.get('retrieved_events', 0)}, applied {a.get('retrieved_applied', 0)}; "
             f"step backs {a.get('step_backs', 0)}): equal the oracle line {a.get('value_eq_oracle', 0)} of {n}, hold a gold alias "
             f"{a.get('gold_whole', 0)} of {n}, applied {a.get('applied', 0)} of {n}, in the thinking {a.get('in_thinking', 0)} of {n}; "
             f"no alias {len(r['atoms']['STOP_atom_without_gold_alias'])}, unapplied {len(r['atoms']['unapplied'])}, multi-steer "
             f"{r['atoms']['multi_steer_answers']}, injected 0 on an applied answer {len(r['atoms']['injected_zero_on_applied'])}",
             f"uptake: right {u['committed_gold_right']} of {u['marked_right']}, wrong {u['committed_gold_wrong']} of "
             f"{u['marked_wrong']}; marked {r['marked_answers']} answers, {r['marked_q']} q; unmarked {r['unmarked_pairs']['n']}: "
             f"rule {r['unmarked_pairs']['rule_gain']} gain / {r['unmarked_pairs']['rule_loss']} loss, reader "
             f"{r['unmarked_pairs']['reader_gain']} / {r['unmarked_pairs']['reader_loss']}"]
    for s in ('rule', 'reader', 'rule_and_reader'):
        b = p[s]
        lines.append(f"{s}: arm-only {b['arm_only']} ({b['arm_only_q']} q) vs ref-only {b['ref_only']} ({b['ref_only_q']} q), "
                     f"p {b['p']}, passes {b['passes']}")
    for s in ('arm', 'ref'):
        lines.append(f"{s}: rule {r[s]['rule']} reader {r[s]['reader']} both {r[s]['rule_and_reader']} of {r[s]['answers']}; "
                     f"disagree {len(r[s]['rule_reader_disagree'])} {r[s]['rule_reader_disagree_kinds']}; no verdict "
                     f"{len(r[s]['no_verdict'])}")
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--ref', required=True, type=Path)
    ap.add_argument('--arm', required=True, type=Path)
    ap.add_argument('--rows', required=True, type=Path)
    ap.add_argument('--oracle', required=True, type=Path)
    ap.add_argument('--out', type=Path)
    a = ap.parse_args()
    r = read_dirs(a.ref, a.arm, a.rows, a.oracle)
    print(summary(r))
    if a.out:
        a.out.write_text(json.dumps(r, indent=1, ensure_ascii=True), encoding='utf-8')


if __name__ == '__main__':
    main()
