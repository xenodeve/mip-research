"""fork_bank_1126.py: the fork bank for B (--verified-candidate-close) and C (--wrong-path), master plan T11; built, not run.

  python scripts/pc/fork_bank_1126.py [--tok DIR] [--out-dir ~/mip-work/fork-bank-1126] [--manifest results/token-channel/fork-bank-1126.json]

Development rows only (token-channel PC layer, frozen10 and the first L4 smoke, both Colab L4; sources are never pooled and each row
keeps its build label). Every prefix is cut from a stored answer's token ids at the place the act would land, found by the same readers
the wiring uses:
- B (`verified_close`): the first line of the thinking where candidate_check.stated reads a candidate that check() judges true and the
  whole answer; the prefix ends after that line. All the wrong answers B reaches, and a seeded sample of right answers of the same
  families for the trade-off, stratified by where the act lands (early, middle, late third of the thinking), one per question first.
- C (`wrong_path`): a false closed equation of the thinking with no number fixed and no remainder, a decomposition of N the line does
  not reject (the lines --wrong-path takes since the precedence ruling of 2026-11-26); the prefix ends at the line's start.
Every value at an act is checked again independently before it is listed: B's candidate against the gold by sympy and against
question_read's exact value (two evaluators); C's two sides recomputed by sympy from the line's own text. A row whose check fails is
left out and listed.

Outputs: the prefix file (prompt ids, prefix ids, question; outside the repository) and a manifest in the repository (ids, cut
positions, the act's value and checks, the token estimates; no text). The estimate of tokens after the cut: for an arm that goes on
thinking, the stored answer's tokens after the cut; for B's close, the stored answer's tokens after its `</think>` (an answer only).
"""
import argparse
import json
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.igc import candidate_check as cc   # noqa: E402

KEEP = Path.home() / 'mip-work' / 'keep-2026-11-25'
OUT_DIR = Path.home() / 'mip-work' / 'fork-bank-1126'
SEED = 20261126          # the right answers' sample, fixed before any row was read
RIGHT_SAMPLE = 12        # right answers for B's trade-off (the design doc's plan: 12 over 9 questions)
CONT = {'verified_close': 4, 'wrong_path': 6}   # continuations per prefix and arm (the design doc's plan)
ARMS = {'verified_close': ('base', 'treat', 'write'), 'wrong_path': ('base', 'check', 'fact', 'sentence')}


def _load(name, path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CR = _load('candidate_reach_for_bank', ROOT / 'scripts' / 'pc' / 'candidate_reach.py')


def sources():
    s = CR.sources()
    return {k: s[k] for k in ('token-channel', 'frozen10', 'l4-smoke-2026-11-25')}


def stored(tok_dir):
    """Every answer of the sources with its ids (prompt, out, spans) and arm."""
    qs = CR.WA.Questions(Path(tok_dir))
    for name, spec in sources().items():
        extra = CR._rows_extra(spec)
        if extra is not None:
            spec = (spec[0], spec[1], None, spec[3])
        for label, d in spec[1]:
            ids = {}
            p = d / 'ids.jsonl'
            if p.exists():
                for ln in p.read_text(encoding='utf-8').splitlines():
                    if ln.strip():
                        x = json.loads(ln)
                        ids[(x['id'], str(x['sample']))] = x
            arm = json.loads((d / 'arm.json').read_text(encoding='utf-8')) if (d / 'arm.json').exists() else {}
            for a in CR.WA.answers(name, (spec[0], [(label, d)], spec[2], spec[3]), qs):
                if extra is not None and a['question'] is None:
                    a['question'] = extra.get(a['rid']) or extra.get(a['qid'])
                x = ids.get((a['rid'], a['sample']))
                if x is None or not a['question']:
                    continue
                a.update(prompt_ids=x['prompt_ids'], out_ids=x['out_ids'], spans=x.get('spans') or [], arm_kw=arm, label=spec[0])
                yield a


def cut_after_chars(tok, out, n_chars):
    """The smallest k with decode(out[:k]) at least n_chars long, and that decode (the cut lands on a token boundary)."""
    lo, hi = 0, len(out)
    while lo < hi:
        mid = (lo + hi) // 2
        if len(tok.decode(out[:mid])) >= n_chars:
            hi = mid
        else:
            lo = mid + 1
    return lo, tok.decode(out[:lo])


def b_act(a):
    """(line index, value, verdict) of B's act in this answer, or None."""
    qr = cc.read_question(a['question'])
    thinking = a['text'].split('</think>')[0]
    prev = []
    for i, ln in enumerate(thinking.split('\n')):
        v, _ = cc.stated(ln, qr, '\n'.join(prev[-2:]))
        if ln.strip():
            prev.append(ln)
        if v is None:
            continue
        ver = cc.check(a['question'], v, qr)
        if ver.status == 'true' and ver.unique:
            return i, v, ver
    return None


def c_act(a):
    """(line index, unit, fact) of C's act on a line, or None (scripts/pc/candidate_reach.d8_lines, the `c` lines)."""
    thinking = a['text'].split('</think>')[0]
    for x in CR.d8_lines(a['question'], thinking, a['events']):
        if x.get('who') == 'c' and x.get('fact'):
            return x['line'], x['unit'], x['fact']
    return None


def check_b(a, value):
    """B's value checked again, independently: equal to the gold by sympy, and to question_read's exact value by sympy."""
    from tools.igc.question_read import read_exact
    sv, gv = CR.to_sympy(value), CR.gold_values(a['gold'])
    gold_ok = CR.sp_equal(sv, gv[0]) if gv and len(gv) == 1 else None
    got = read_exact(a['question'])
    exact_ok = CR.sp_equal(sv, CR.to_sympy(str(got[1]))) if got is not None else None
    return dict(gold_equal=gold_ok, exact_equal=exact_ok)


def CR_line_check(unit):
    """--wrong-path check's steered line on a false decomposition, no opener (the bank's prefixes are cut at the line)."""
    from tools.igc.stream_readers import line_check
    return line_check(unit)


def check_c(unit, fact):
    """C's fact checked again: the line's two sides recomputed by sympy from the line's text, and found unequal, and the fact's
    two numbers equal to them."""
    import re
    import sympy as sp
    left, right = (x.strip().strip('$') for x in unit.split('='))
    conv = lambda t: sp.sympify(re.sub(r'\\times|\\cdot', '*', t).replace('^', '**').replace('{', '(').replace('}', ')'))  # noqa: E731
    lv, rv = conv(left), conv(right)
    nums = re.findall(r'-?\d+(?:/\d+)?', fact.split(', and')[-1])
    stated = [sp.Rational(n) for n in nums[-2:]]
    return dict(sides_differ=bool(sp.simplify(lv - rv) != 0), fact_values_match=stated == [sp.Rational(lv), sp.Rational(rv)])


def _gate(row):
    """'' when the trust gate allows every act arm of the row (fork_probe.row_allowed: B's close and write, C's wrong path), else
    the reason it is left out (round 4, J2: the bank listed rows of untrusted forms)."""
    from tools.igc.fork_probe import row_allowed
    q = row['_a']['question'] if '_a' in row else row.get('question')
    ok, why = row_allowed(dict(kind=row['kind'], act=row['act'], question=q))
    return '' if ok else 'the trust gate: ' + why


def regate(manifest_path, prefixes, out):
    """Apply the trust gate to a bank already built: every manifest row whose prefix row (in `prefixes`, matched by its key) the
    gate refuses moves to left_out with the reason; the kept prefix rows are written to `out` (the old prefix file is kept as the
    record) and the manifest's counts and estimates are recomputed. The right answers' sample is not drawn again."""
    man = json.loads(Path(manifest_path).read_text(encoding='utf-8'))
    pre = {r['orig_key']: r for r in (json.loads(ln) for ln in Path(prefixes).read_text(encoding='utf-8').splitlines() if ln.strip())}
    rows, left_out, kept = [], list(man['left_out']), []
    for r in man['rows']:
        p = pre.get(r['key'])
        why = 'no prefix row' if p is None else _gate(dict(r, question=p['question']))
        if why:
            left_out.append(dict(key=r['key'], kind=r['kind'], why=why))
        else:
            rows.append(r)
            kept.append(p)
    Path(out).write_text(''.join(json.dumps(p) + '\n' for p in kept), encoding='utf-8')
    return write_manifest(manifest_path, rows, left_out, note_more=f' Regated from {len(man["rows"])} rows (regate()).')


def write_manifest(path, rows, left_out, note_more=''):
    """The manifest (no text) of the bank's rows: the rows, what was left out and why, the token estimates and the counts."""
    est = {}
    for kind in ARMS:
        ks = [r for r in rows if r['kind'] == kind]
        for arm in ARMS[kind]:
            vals = [r['est'][arm] for r in ks if r['est'].get(arm) is not None]
            if vals:
                est[f'{kind}/{arm}'] = dict(prefixes=len(ks), continuations=len(ks) * CONT[kind], median=statistics.median(vals),
                                           worst=max(vals), total=sum(vals) * CONT[kind])
    manifest = dict(
        note='Fork bank of 2026-11-26 for B and C (T11), built, not run. Development rows; sources never pooled. No text: ids, cut '
             'positions (tokens of the stored answer kept), the act and its independent checks, token estimates. Only rows whose '
             'acts the trust gate allows (fork_probe.row_allowed; round 4 of the outside review, J2).' + note_more,
        seed=SEED, continuations=CONT, arms=ARMS,
        rows=[{k: v for k, v in r.items() if k != '_a'} for r in rows], left_out=left_out, estimates=est,
        counts={kind: dict(prefixes=sum(1 for r in rows if r['kind'] == kind),
                           questions=len({r['qid'] for r in rows if r['kind'] == kind}),
                           wrong=sum(1 for r in rows if r['kind'] == kind and not r['orig_right']),
                           right=sum(1 for r in rows if r['kind'] == kind and r['orig_right'])) for kind in ARMS})
    Path(path).write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    return manifest


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--tok', default=str(KEEP / 'q4b-tok'))
    ap.add_argument('--out-dir', default=str(OUT_DIR))
    ap.add_argument('--manifest', default=str(ROOT / 'results' / 'token-channel' / 'fork-bank-1126.json'))
    ap.add_argument('--regate', nargs=2, metavar=('PREFIXES', 'OUT'),
                    help='apply the trust gate to the built bank: PREFIXES its prefix file, OUT the gated prefix file (no rebuild)')
    args = ap.parse_args(argv)
    if args.regate:
        m = regate(args.manifest, *args.regate)
        print(json.dumps(dict(counts=m['counts'], left_out=m['left_out']), indent=1))
        return
    from tools.igc.stand_in_tokenizer import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(args.tok)
    rows, left_out = [], []
    b_right = []
    for a in stored(args.tok):
        thinking = a['text'].split('</think>')[0]
        lines = thinking.split('\n')
        total = len(a['out_ids'])
        after_close = a['text'].split('</think>', 1)
        ans_tokens = len(tok.encode(after_close[1])) if len(after_close) == 2 else None
        b = b_act(a)
        if b is not None:
            i, value, ver = b
            k, head = cut_after_chars(tok, a['out_ids'], len('\n'.join(lines[:i + 1])) + 1)
            chk = check_b(a, value)
            row = dict(kind='verified_close', key=a['key'], source=a['source'], label=a['label'], qid=a['qid'], family=a['family'],
                       orig_right=a['right'], line=i, cut=k, total=total, rel=round(k / max(total, 1), 3),
                       act=dict(value=value, route=ver.route), check=chk,
                       est=dict(base=total - k, treat=ans_tokens, write=0), _a=a)
            gate = _gate(row)
            if not head.endswith('\n') or chk['gold_equal'] is not True or chk['exact_equal'] is not True:
                left_out.append(dict(key=a['key'], kind='verified_close', why='cut not at a line end' if not head.endswith('\n')
                                     else f'check {chk}'))
            elif gate:
                left_out.append(dict(key=a['key'], kind='verified_close', why=gate))
            elif a['right']:
                b_right.append(row)
            else:
                rows.append(row)
        c = c_act(a)
        if c is not None:
            i, unit, fact = c
            k, head = cut_after_chars(tok, a['out_ids'], len('\n'.join(lines[:i])) + (1 if i else 0))
            chk = check_c(unit, fact)
            row = dict(kind='wrong_path', key=a['key'], source=a['source'], label=a['label'], qid=a['qid'], family=a['family'],
                       orig_right=a['right'], line=i, cut=k, total=total, rel=round(k / max(total, 1), 3),
                       act=dict(unit=unit, fact=fact, check=CR_line_check(unit)), check=chk,
                       est=dict(base=total - k, check=total - k, fact=total - k, sentence=total - k), _a=a)
            gate = _gate(row)
            if not chk['sides_differ'] or not chk['fact_values_match'] or (i and not head.endswith('\n')):
                left_out.append(dict(key=a['key'], kind='wrong_path', why=f'check {chk}'))
            elif gate:
                left_out.append(dict(key=a['key'], kind='wrong_path', why=gate))
            else:
                rows.append(row)
    # B's right answers: stratified by where the act lands, one per question first (seeded)
    rnd = random.Random(SEED)
    rnd.shuffle(b_right)
    thirds = defaultdict(list)
    for r in b_right:
        thirds[min(2, int(r['rel'] * 3))].append(r)
    picked, seen_q = [], set()
    while len(picked) < RIGHT_SAMPLE and any(thirds.values()):
        for t in (0, 1, 2):
            pool = thirds[t]
            if not pool or len(picked) >= RIGHT_SAMPLE:
                continue
            j = next((n for n, r in enumerate(pool) if r['qid'] not in seen_q), 0)
            r = pool.pop(j)
            seen_q.add(r['qid'])
            picked.append(r)
    rows += picked
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / 'forks.jsonl', 'w', encoding='utf-8') as f:
        for r in rows:
            a = r['_a']
            n = r['cut']
            f.write(json.dumps(dict(
                id=f"{a['source']}__{a['run'].replace('/', '_')}__{a['rid']}#{a['sample']}", orig_id=a['rid'], orig_sample=int(a['sample']),
                orig_key=r['key'], fork_kind=r['kind'], suite=a.get('suite') or 'arith', answer=a['gold'], question=a['question'],
                orig_right=a['right'], orig_tokens=r['total'], cut_tokens=n, prompt_ids=a['prompt_ids'], prefix_ids=a['out_ids'][:n],
                prefix_spans=[sp for sp in a['spans'] if sp[0] < n], arm_kw=a['arm_kw'], act=r['act'], label=r['label'])) + '\n')
    manifest = write_manifest(args.manifest, rows, left_out)
    print(json.dumps(dict(counts=manifest['counts'], estimates=manifest['estimates'], left_out=left_out), indent=1))


if __name__ == '__main__':
    main()
