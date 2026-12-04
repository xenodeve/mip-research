"""search_rows.py: the rows of MIP-Search's first pass (stage F), PopQA and SimpleQA, as tir4b rows of suite `kqa` (plan
docs/plans/2026-12-01-mip-search-plan.md, 1.1, 1.2 and 1.4; scorer tools/igc/suite_score.py). CPU only; no model, no network. The set
files are untrusted data: read by `csv` and `json` (SimpleQA's `metadata` by `ast.literal_eval` when it is not JSON), nothing in them
is run; run this script with `python -I`.

FIXED BEFORE ANY ROW WAS READ (the plan states the first four; the rest are the simplest choices where it left them open):
  ids         `popqa-<id>` (PopQA's own `id` column), `simpleqa-<row index>` (0-based, the CSV's data rows in file order; the file's
              sha256 is checked against the download manifest first, so the index names one row for good).
  split       half of a question = first hex digit of sha256(salt + the set's own id), salt `popqa-` or `simpleqa-` (that is, the
              sha256 of the row id above, as the plan's 1.2 writes it): 0-7 the arm (development) half, 8-f the final half. The final
              half is counted by id only: no row of it is written anywhere.
  tune/check  inside the arm half, by question: tune when sha256("hesitate-1201:" + row id)[0] is 0-7, check otherwise (plan 1.2).
  sizes       200 PopQA + 100 SimpleQA arm-half questions (plan 1.4, stage F); the run's two seeds are tir4b's, not this script's.
  gold        PopQA: `possible_answers` (a JSON list of aliases); SimpleQA: `answer` (one string, a list of one). No alias is added.
              A question whose aliases all normalise to nothing (`suite_score.normalize_answer`, SQuAD's normalisation) has no gold a
              rule can match: it is dropped before the draw, its id and reason listed; so is a row whose gold column does not parse.
              Every row written then passes `suite_score.suite_row`.
  question    the set's own question text (PopQA `question`, SimpleQA `problem`), nothing added: no answer line, no instruction.
  strata      PopQA: `prop` x the quartile of `s_pop` (the subject's monthly page views), the quartile cut points computed over the
              arm half's usable rows (Python's statistics.quantiles, n=4, method 'exclusive'; a value equal to a cut goes to the lower
              quartile). SimpleQA: the `topic` of `metadata`.
  allocation  proportional to a cell's size in the arm half's usable rows, by largest remainder (Hamilton); a tie in the remainder
              goes to the cell whose key sorts first. A cell's quota never exceeds its size (quota <= size x n / N < size + 1).
  draw        inside a cell, rows in ascending sha256("search-1201|<SEED>|" + row id), the first `quota` taken. SEED = 20261201.

Files (outside the repository, --out): popqa-arm.jsonl and simpleqa-arm.jsonl (the arm half's usable rows, all, for G3's "more rows
from the same half by the same rule"), first-pass.jsonl (the 300 drawn rows: PopQA's 200 then SimpleQA's 100, each in draw order).
A row: id, suite, question, answer, set, family, half, side, seed, and PopQA's prop / s_pop / s_pop_quartile or SimpleQA's topic /
answer_type. Into the repository (--ids): counts, the drawn ids, the dropped ids with their reasons, the files' sha256. Nothing of
a row's text is printed.

  python -I scripts/pc/search_rows.py --sets C:/Users/xenod/mip-work/sets --out C:/Users/xenod/mip-work/sets-rows/search \
      --ids results/modules-1201/search-rows.json

--half final (2026-12-05, SE3's final-half confirmation, modules master plan SE3; AGENTS.md, the testing line's step 5): the FINAL half
drawn by the same rule, nothing of the rule changed: the split above (8-f), the same sizes (200 PopQA + 100 SimpleQA), strata,
allocation, draw salt and seed; PopQA's s_pop quartile cut points are the arm half's (computed exactly as above, from the arm half's
usable rows, so a final row's stratum is never set by the final half's own data). Every final row carries half 'final', side 'final'
(no tune/check inside the final half). Writes only the drawn rows (--out/final-draw.jsonl; the arm half's files are not written in
this mode) and, into the repository (--ids), the counts, the drawn ids and the file's sha256. Nothing of a row's text is printed.

  python -I scripts/pc/search_rows.py --half final --sets C:/Users/xenod/mip-work/sets --out C:/Users/xenod/mip-work/sets-rows/search \
      --ids results/modules-1201/search-rows-final.json
"""
import argparse
import ast
import csv
import hashlib
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # -I drops the script's folder and PYTHONPATH: the repository root
from tools.igc.suite_score import normalize_answer, suite_row  # noqa: E402

SEED = 20261201
SIZES = {'popqa': 200, 'simpleqa': 100}
SALT = {'popqa': 'popqa-', 'simpleqa': 'simpleqa-'}
TUNE_SALT = 'hesitate-1201:'
DRAW_SALT = f'search-1201|{SEED}|'
FILES = {'popqa': ('popqa', 'popqa/test.tsv', 14267), 'simpleqa': ('simpleqa_openai', 'simpleqa_openai/simple_qa_test_set.csv', 4326)}


def hexdigest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def half(rid):
    return 'arm' if hexdigest(rid)[0] in '01234567' else 'final'


def side(rid):
    return 'tune' if hexdigest(TUNE_SALT + rid)[0] in '01234567' else 'check'


def usable_aliases(aliases):
    """None when the gold can be matched by the rule, else the reason it cannot (the row builder drops such a row)."""
    if not isinstance(aliases, list) or not aliases or not all(isinstance(a, str) for a in aliases):
        return 'gold is not a non-empty list of strings'
    if not any(normalize_answer(a) for a in aliases):
        return 'every alias normalises to nothing'
    return None


def kqa_row(rid, question, aliases, **fields):
    """A kqa row, or (None, reason) when it is dropped. The builder filters before suite_row, which would refuse the load."""
    reason = usable_aliases(aliases)
    if reason is None and not (isinstance(question, str) and question.strip()):
        reason = 'no question'
    if reason:
        return None, reason
    return suite_row(dict(id=rid, suite='kqa', question=question, answer=aliases, **fields)), None


def popqa_aliases(cell):
    try:
        value = json.loads(cell)
    except (ValueError, TypeError):
        return None
    return value


def simpleqa_meta(cell):
    for read in (json.loads, ast.literal_eval):   # literal_eval reads a Python repr; nothing is evaluated
        try:
            value = read(cell)
            return value if isinstance(value, dict) else {}
        except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
            continue
    return {}


def check_file(sets, key):
    name, rel, rows = FILES[key]
    manifest = json.loads((sets / 'manifest.json').read_text(encoding='utf-8'))
    want = next(f for f in manifest[name]['files'] if f['path'].endswith(rel))
    path = sets / rel
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if got != want['sha256']:
        raise SystemExit(f'{path}: sha256 {got} is not the manifest\'s {want["sha256"]}')
    return path, rows


def read_popqa(path):
    with open(path, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))   # a cell holding quotes is CSV-quoted (`"[""a""]"`); the row count is checked


def read_simpleqa(path):
    with open(path, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def build_popqa(raw, want='arm', cuts=None):
    """The usable rows of half `want`; `cuts` (the arm half's) are required for the final half and computed for the arm half."""
    rows, dropped, final = [], [], 0
    for r in raw:
        rid = 'popqa-' + r['id']
        if half(rid) != want:
            final += 1   # the other half's count (the final half's when want is 'arm', as before)
            continue
        try:
            s_pop = int(float(r['s_pop']))
        except (ValueError, TypeError):
            dropped.append(dict(id=rid, reason='s_pop does not read as a number'))
            continue
        row, reason = kqa_row(rid, r['question'], popqa_aliases(r['possible_answers']), set='popqa', half=want,
                              side=side(rid) if want == 'arm' else 'final', seed=SEED, prop=r['prop'], s_pop=s_pop)
        if reason:
            dropped.append(dict(id=rid, reason=reason))
        else:
            rows.append(row)
    if want == 'arm':
        cuts = statistics.quantiles([r['s_pop'] for r in rows], n=4, method='exclusive')
    elif cuts is None:
        raise ValueError("the final half's strata use the arm half's cut points")
    for r in rows:
        r['s_pop_quartile'] = 1 + sum(r['s_pop'] > c for c in cuts)
        r['family'] = f"{r['prop']}|q{r['s_pop_quartile']}"
    return rows, dropped, final, cuts


def build_simpleqa(raw, want='arm'):
    rows, dropped, final = [], [], 0
    for i, r in enumerate(raw):
        rid = f'simpleqa-{i}'
        if half(rid) != want:
            final += 1   # the other half's count
            continue
        meta = simpleqa_meta(r['metadata'])
        topic = meta.get('topic') if isinstance(meta.get('topic'), str) else '(none)'
        answer_type = meta.get('answer_type') if isinstance(meta.get('answer_type'), str) else '(none)'
        row, reason = kqa_row(rid, r['problem'], [r['answer']] if isinstance(r['answer'], str) else None, set='simpleqa',
                              half=want, side=side(rid) if want == 'arm' else 'final', seed=SEED, topic=topic,
                              answer_type=answer_type, family=topic)
        if reason:
            dropped.append(dict(id=rid, reason=reason))
        else:
            rows.append(row)
    return rows, dropped, final


def allocate(sizes, n):
    """Largest-remainder quotas over cells {key: size} summing to n (or to the total when it is smaller)."""
    total = sum(sizes.values())
    n = min(n, total)
    exact = {k: sizes[k] * n / total for k in sizes}
    quota = {k: int(exact[k]) for k in sizes}
    rest = n - sum(quota.values())
    for k in sorted(sizes, key=lambda k: (-(exact[k] - quota[k]), k))[:rest]:
        quota[k] += 1
    assert all(quota[k] <= sizes[k] for k in sizes) and sum(quota.values()) == n
    return quota


def draw(rows, n):
    cells = defaultdict(list)
    for r in rows:
        cells[r['family']].append(r)
    quota = allocate({k: len(v) for k, v in cells.items()}, n)
    out = []
    for k in sorted(cells):
        out += sorted(cells[k], key=lambda r: hexdigest(DRAW_SALT + r['id']))[:quota[k]]
    return out, quota


def dump_jsonl(path, rows):
    path.write_text(''.join(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n' for r in rows), encoding='utf-8', newline='\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sets', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--ids', required=True)
    ap.add_argument('--half', default='arm', choices=('arm', 'final'))
    a = ap.parse_args()
    sets, out = Path(a.sets), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.half == 'final':
        return main_final(sets, out, Path(a.ids))
    report, drawn_all = dict(plan='docs/plans/2026-12-01-mip-search-plan.md', seed=SEED, salts=SALT, tune_salt=TUNE_SALT,
                             draw_salt=DRAW_SALT, split='first hex digit of sha256(salt + the set\'s own id): 0-7 arm, 8-f final',
                             sizes=SIZES, sets={}), []
    for key, reader, builder in (('popqa', read_popqa, build_popqa), ('simpleqa', read_simpleqa, build_simpleqa)):
        path, want = check_file(sets, key)
        raw = reader(path)
        if len(raw) != want:
            raise SystemExit(f'{path}: {len(raw)} rows read, the manifest says {want}')
        built = builder(raw)
        rows, dropped, final = built[:3]
        drawn, quota = draw(rows, SIZES[key])
        drawn_all += drawn
        dump_jsonl(out / f'{key}-arm.jsonl', rows)
        report['sets'][key] = dict(
            source_rows=len(raw), arm=len(rows) + len(dropped), final=final, arm_usable=len(rows), dropped=dropped,
            dropped_by_reason=dict(Counter(d['reason'] for d in dropped)), drawn=len(drawn),
            drawn_by_side=dict(Counter(r['side'] for r in drawn)), cells=len(quota), cells_drawn=sum(q > 0 for q in quota.values()),
            quota=dict(sorted(quota.items())), drawn_ids=[r['id'] for r in drawn])
        if key == 'popqa':
            report['sets'][key]['s_pop_cuts'] = built[3]
            report['sets'][key]['drawn_by_quartile'] = dict(sorted(Counter(r['s_pop_quartile'] for r in drawn).items()))
    dump_jsonl(out / 'first-pass.jsonl', drawn_all)
    report['files_sha256'] = {n: hashlib.sha256((out / n).read_bytes()).hexdigest()
                              for n in ('popqa-arm.jsonl', 'simpleqa-arm.jsonl', 'first-pass.jsonl')}
    ids = Path(a.ids)
    ids.parent.mkdir(parents=True, exist_ok=True)
    ids.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding='utf-8', newline='\n')
    for key, s in report['sets'].items():
        print(key, 'rows', s['source_rows'], 'arm', s['arm'], 'final', s['final'], 'usable', s['arm_usable'],
              'dropped', s['dropped_by_reason'], 'drawn', s['drawn'], s['drawn_by_side'], 'cells', s['cells_drawn'], 'of', s['cells'])


def main_final(sets, out, ids):
    """--half final: the final half drawn by the arm half's rule (see the module's doc)."""
    report, drawn_all = dict(plan='docs/plans/2026-12-02-modules-master-plan.md SE3 (final-half confirmation); rule of '
                                  'docs/plans/2026-12-01-mip-search-plan.md 1.2 and 1.4, unchanged', half='final', seed=SEED,
                             salts=SALT, draw_salt=DRAW_SALT,
                             split="first hex digit of sha256(salt + the set's own id): 0-7 arm, 8-f final; this file: the final half",
                             strata='PopQA prop x s_pop quartile with the ARM half\'s cut points; SimpleQA topic', sizes=SIZES,
                             sets={}), []
    for key, reader in (('popqa', read_popqa), ('simpleqa', read_simpleqa)):
        path, want = check_file(sets, key)
        raw = reader(path)
        if len(raw) != want:
            raise SystemExit(f'{path}: {len(raw)} rows read, the manifest says {want}')
        if key == 'popqa':
            arm_cuts = build_popqa(raw)[3]
            rows, dropped, other, _ = build_popqa(raw, 'final', arm_cuts)
        else:
            rows, dropped, other = build_simpleqa(raw, 'final')
        assert all(half(r['id']) == 'final' for r in rows)
        drawn, quota = draw(rows, SIZES[key])
        drawn_all += drawn
        report['sets'][key] = dict(
            source_rows=len(raw), final=len(rows) + len(dropped), arm=other, final_usable=len(rows), dropped=dropped,
            dropped_by_reason=dict(Counter(d['reason'] for d in dropped)), drawn=len(drawn), cells=len(quota),
            cells_drawn=sum(q > 0 for q in quota.values()), quota=dict(sorted(quota.items())), drawn_ids=[r['id'] for r in drawn])
        if key == 'popqa':
            report['sets'][key]['s_pop_cuts_arm'] = arm_cuts
            report['sets'][key]['drawn_by_quartile'] = dict(sorted(Counter(r['s_pop_quartile'] for r in drawn).items()))
    dump_jsonl(out / 'final-draw.jsonl', drawn_all)
    report['files_sha256'] = {'final-draw.jsonl': hashlib.sha256((out / 'final-draw.jsonl').read_bytes()).hexdigest()}
    ids.parent.mkdir(parents=True, exist_ok=True)
    ids.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding='utf-8', newline='\n')
    for key, s in report['sets'].items():
        print(key, 'rows', s['source_rows'], 'final', s['final'], 'arm', s['arm'], 'usable', s['final_usable'],
              'dropped', s['dropped_by_reason'], 'drawn', s['drawn'], 'cells', s['cells_drawn'], 'of', s['cells'])


if __name__ == '__main__':
    sys.exit(main())
