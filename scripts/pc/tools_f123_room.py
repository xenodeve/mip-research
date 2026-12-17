"""TL4 / TL5 / TL6 room: F1, F2 and F3 (the modules master plan's Tools failures) counted on stored Tools records, by distinct question.

CPU only, no engine. Reads each folder's records.json and, from the rows file the folder's arm.json names, only the fields id, family,
needs_tool and min_calls. Never opens verdicts.json, triage.json, reader logs, inflight files or .env; prints and writes counts and
ids only (no reply text, no gold, no tool result, no argument). The rule score is the record's `right`.

TL3's own counter was a scratchpad script that is not kept (results/tools-b1/tl3-pass.json `how_read`); this one keeps TL3's
definitions and is checked first against tl3-pass.json on TL3's own records (--check-tl3):

  finished  an answer in records.json (answers cut by a full KV pool are not there: TL3's 6 not finished).
  F1        L and M rows (needs_tool by construction): a finished answer with no `ok` call at all; with fewer `ok` calls than the
            row's min_calls. TL4's room.
  F2        the final boxed value against the exact result: L any `ok` lookup's result, M / C / N the last `ok` calc's result; a
            wrong answer (record `right` False) whose final differs from it. TL5's room in the final; its own act is in a thinking,
            so the restatements `tool_calls.restated` counts there ("think: other value", "reopened think: other value") are
            counted beside it, by answers right and wrong (records written before restated existed have none).
  F3        calls of kind `malformed` (schema invalid; `unparsed` the ones with no tool read), answers with an unclosed call; the
            `tool error` calls (a well-formed call the tool cannot answer: `no entry`, a calc refusal) apart, as TL3 did. TL6's room.

Usage: python scripts/pc/tools_f123_room.py [--check-tl3] [--out results/tools-b1/tl456-room.json]
"""
import argparse
import json
import re
import sys
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.igc.standard_score import last_boxed, reply   # noqa: E402

BED = Path('C:/Users/xenod/mip-work/bed4')
# The later Tools records (rows links in results/tools-b1/tlfresh-wholebed.json and tlgap-wholebed.json): the whole beds only; the
# miss and right-bank reruns (tlmiss, tlfmiss, tlfright, ...) are subsets of these and are not pooled with them.
FOLDERS = {
    'B1 arm half, TL3 (frozen 2afd840)': ['fp-tl3-tools/control'],
    'B1 arm half, TL-gap whole bed (tlgap 25 q + tlrest 95 q)': ['fp-tlgap-control/control', 'fp-tlrest-control/control'],
    'B1 arm half, TL-gap whole bed, antiloop arm': ['fp-tlgap-antiloop/antiloop', 'fp-tlrest-antiloop/antiloop'],
    'B1 fresh set, whole bed (tlfresh)': ['fp-tlfresh-control/control'],
    'B1 fresh set, whole bed (tlfresh), antiloop arm': ['fp-tlfresh-antiloop/antiloop'],
    'B1 final half, control (tlfinal)': ['fp-tlfinal-control/control'],
}


def family(rid):
    return rid.split('-')[1]


def norm(v):
    s = str(v).strip().replace('$', '').replace(',', '').replace(' ', '').rstrip('.')
    for w in ('\\text{', '\\mathrm{'):
        if s.startswith(w) and s.endswith('}'):
            s = s[len(w):-1]
    f = re.fullmatch(r'(-?)\\d?frac\{(-?\d+)\}\{(\d+)\}', s)   # \frac{a}{b}, \dfrac{a}{b}: the same number as a/b
    if f:
        s = f'{f.group(1)}{f.group(2)}/{f.group(3)}'
    try:
        return Fraction(s)
    except (ValueError, ZeroDivisionError):
        return s.lower()


def rows_meta(path):
    out = {}
    for ln in Path(path).read_text(encoding='utf-8').splitlines():
        if ln.strip():
            r = json.loads(ln)
            out[r['id']] = dict(family=r.get('family') or family(r['id']), needs_tool=r.get('needs_tool'), min_calls=r.get('min_calls') or 0)
    return out


class Tally:
    def __init__(self):
        self.a = defaultdict(set)   # key -> {(id, sample)}

    def add(self, key, r):
        self.a[key].add((r['id'], r['sample']))

    def out(self, key, ids=False):
        s = self.a.get(key, set())
        d = dict(answers=len(s), questions=len({i for i, _ in s}))
        fams = defaultdict(set)
        for i, k in s:
            fams[family(i)].add((i, k))
        if s:
            d['by_family'] = {f: dict(answers=len(v), questions=len({i for i, _ in v})) for f, v in sorted(fams.items())}
        if ids and s:
            d['ids'] = sorted(f'{i}#{k}' for i, k in s)
        return d


def count(folders):
    t = Tally()
    calls = defaultdict(int)
    n_ans, qs, rights = 0, set(), 0
    for sub in folders:
        d = BED / sub
        arm = json.loads((d / 'arm.json').read_text(encoding='utf-8'))
        meta = rows_meta(arm['rows'])
        for r in json.loads((d / 'records.json').read_text(encoding='utf-8')):
            m = meta[r['id']]
            fam = m['family']
            n_ans += 1
            qs.add(r['id'])
            right = bool(r.get('right'))
            rights += right
            tc = r.get('tool_calls') or {}
            log = tc.get('log') or []
            ok = [e for e in log if e.get('kind') == 'ok']
            # F1
            if fam in ('L', 'M'):
                t.add('F1 L+M finished', r)
                if not log:
                    t.add('F1 no call at all (no call opened)', r)
                if not ok:
                    t.add('F1 no ok call at all', r)
                    t.add('F1 no ok call at all, wrong' if not right else 'F1 no ok call at all, right', r)
                if len(ok) < m['min_calls']:
                    t.add('F1 fewer ok calls than min_calls', r)
                    t.add('F1 fewer ok calls than min_calls, wrong' if not right else 'F1 fewer ok calls than min_calls, right', r)
            # F2
            if fam == 'L':
                results = [e.get('result') for e in ok if e.get('tool') == 'lookup']
            else:
                calc = [e.get('result') for e in ok if e.get('tool') == 'calc']
                results = calc[-1:]
            box = last_boxed(reply(r.get('text') or ''))
            if results and box is not None:
                same = any(norm(box) == norm(x) for x in results)
                t.add('F2 final equals the result' if same else 'F2 final differs from the result', r)
                if not right:
                    t.add('F2 wrong, final equals the result' if same else 'F2 wrong, final differs from the result', r)
            elif results:
                t.add('F2 a result, no boxed final', r)
                if not right:
                    t.add('F2 wrong, a result, no boxed final', r)
                    t.add(f"F2 wrong, a result, no boxed final, finish {r.get('finish')}", r)
            st = tc.get('restated') or {}
            other = sum(v for k, v in st.items() if k in ('think: other value', 'reopened think: other value'))
            if st:
                t.add('TL5 restated recorded', r)
            if other:
                t.add('TL5 restated other value in a thinking', r)
                t.add('TL5 restated other value in a thinking, wrong' if not right else 'TL5 restated other value in a thinking, right', r)
                calls['TL5 restatements other value in a thinking'] += other
            # F3
            mal = [e for e in log if e.get('kind') == 'malformed']
            if mal:
                t.add('F3 malformed', r)
                t.add('F3 malformed, wrong' if not right else 'F3 malformed, right', r)
                calls['F3 malformed calls'] += len(mal)
                calls['F3 unparsed calls'] += sum(e.get('tool') is None for e in mal)
            if (tc.get('unclosed') or 0) > 0:
                t.add('F3 unclosed call', r)
            errs = [e for e in log if e.get('kind') == 'tool error']
            ne = [e for e in errs if 'no entry' in str(e.get('error') or '').lower()]
            if ne:
                t.add('apart: lookup no entry', r)
                calls['apart: lookup no entry calls'] += len(ne)
            if len(errs) > len(ne):
                t.add('apart: other tool error', r)
                calls['apart: other tool error calls'] += len(errs) - len(ne)
            for e in log:
                calls['calls, place ' + str(e.get('place'))] += 1
    keys = sorted(t.a)
    ids_for = {k for k in keys if ('wrong' in k or k.startswith('F3') or 'no ok call' in k or 'no call' in k or 'fewer' in k) and 'equals' not in k}
    return dict(answers=n_ans, questions=len(qs), rule_right=rights,
                counts={k: t.out(k, ids=k in ids_for) for k in keys}, calls=dict(sorted(calls.items())))


TL3_WANT = {   # tl3-pass.json, the numbers this counter must reproduce on TL3's own records
    'F1 no call at all (no call opened)': (0, 0), 'F1 no ok call at all': (0, 0), 'F1 fewer ok calls than min_calls': (1, 1), 'F2 wrong, final differs from the result': (0, 0),
    'F3 malformed': (1, 1), 'apart: lookup no entry': (5, 5), 'apart: other tool error': (2, 2),
}
# Informational, not gated: tl3-pass.json's final_equals_result 190 answers / 100 q; this counter reads 191 / 101, the one more a right
# M answer whose result TL3's scratchpad counted `not_exactly_checkable` (M 1) and this counter reads equal. Not a room key (right).
TL3_INFO = {'F2 final equals the result': (190, 100)}


SUMMARY = {   # read from the counts below (2026-12-17); every count is answers / distinct questions, rule score
    'TL4 (F1, the call not made)': 'no room: no finished L or M answer opened no call, in any bed or arm counted (TL3 0; TL-gap, fresh and '
        'final-half control 0; both antiloop arms 0). Answers with fewer ok calls than min_calls are calls made whose lookups missed by name '
        '(`no entry`), not calls missed: TL3 1 / 1 q (M), TL-gap control 2 / 2 q (M), fresh control 4 / 3 q (L 2 q with no ok call, M 1 q), '
        'fresh antiloop 3 / 2 q (L), final-half control 8 / 5 q (L 2, M 3), all wrong. TL4 opens a call; it does not fix a miscopied name. '
        'Every call is after </think> but 2 of 1,652 (fresh antiloop) and 5 of 1,337 (final-half control), where TL4 (first thinking only) does not act.',
    'TL5 (F2, the result not trusted)': 'two places, apart. In the final (where nothing steers): wrong answers whose final differs from the '
        'exact result 0 on TL3, TL-gap and fresh control; 1 q (N, 2 answers) on the fresh antiloop arm; 1 q (N) on the final-half control. '
        'In a thinking (TL5 own place), restatements of a returned quantity with another value: TL-gap control 3 q, fresh control 4 q, '
        'final-half control 8 q, all on right answers; fresh antiloop 6 q, of which 1 q (M) on a wrong answer. Wrong answers with an exact '
        'result and no boxed final (finish stuck, but 1 stop on TL-gap: the anti-loop\'s room, not TL5\'s): TL-gap control 6 / 6 q, '
        'fresh control 11 / 9 q, final-half control 15 / 13 q, 0 on the antiloop arms.',
    'TL6 (F3, the call malformed)': 'no room beyond TL3: malformed calls TL3 1 / 1 q (M), 0 on every later bed and arm; one answer with an '
        'unclosed call (final-half control, M, 1 q). Tool errors apart (`no entry` lookups and calc refusals, schema-valid calls).',
    'where room is': 'at its own place on control, no mechanism reaches 2 distinct questions of a wrong answer: TL4 0, TL5 0 (1 q on an '
        'antiloop arm), TL6 at most 1 q per bed. The largest count is the miscopied lookups (final-half control 5 q), which is not the call TL4 opens.',
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check-tl3', action='store_true')
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    res = {name: count(f) for name, f in FOLDERS.items()}
    tl3 = res['B1 arm half, TL3 (frozen 2afd840)']
    check = {}
    for k, (ans, q) in TL3_WANT.items():
        got = tl3['counts'].get(k, dict(answers=0, questions=0))
        check[k] = dict(want=[ans, q], got=[got['answers'], got['questions']], same=[got['answers'], got['questions']] == [ans, q])
    for name, v in res.items():
        print('==', name, 'answers', v['answers'], 'q', v['questions'], 'rule right', v['rule_right'])
        for k, c in v['counts'].items():
            print('  ', k, c['answers'], 'ans', c['questions'], 'q', c.get('by_family', ''))
        print('   calls', v['calls'])
    print('TL3 check', json.dumps(check))
    for k, (ans, q) in TL3_INFO.items():
        got = tl3['counts'].get(k, dict(answers=0, questions=0))
        check[k] = dict(want=[ans, q], got=[got['answers'], got['questions']], informational=True,
                        note='one right M answer TL3 counted not exactly checkable is read equal here')
    if a.check_tl3 and not all(c.get('same', True) for c in check.values()):
        raise SystemExit('the counter does not reproduce tl3-pass.json')
    if a.out:
        head = dict(
            plan='docs/plans/2026-12-02-modules-master-plan.md TL4, TL5, TL6: room by F1, F2, F3 (distinct questions)', date='2026-12-17',
            label='records of 4B NVFP4 W4A8 \u00b7 llama.cpp+MIP \u00b7 PC layer (bed 4; each folder its own frozen tree, its setup); read on CPU, no engine',
            script='scripts/pc/tools_f123_room.py (records.json, and id / family / needs_tool / min_calls from the rows; counts and ids only; '
                   'rule score = record `right`; verdicts, triage, reader logs, inflight and .env never opened)',
            folders={k: [str(BED / f) for f in v] for k, v in FOLDERS.items()},
            not_counted='the miss and right-bank reruns (fp-tlmiss, fp-tlfmiss, fp-tlfmiss2, fp-tlfright*, fp-tll10, fp-tlfresh-r8) are '
                        'subsets or another stage of these beds and are not pooled with them; fp-tl3-notools and the probes have no tools',
            tl3_check_note='the room keys (F1, F2 wrong-differs, F3, tool errors) reproduce tl3-pass.json exactly; final_equals_result reads '
                           '191 / 101 q against TL3\'s 190 / 100 q: one right M answer more, inferred (not checked) to be the one TL3 counted '
                           'not exactly checkable',
            summary=SUMMARY)
        Path(a.out).write_text(json.dumps(dict(head, results=res, tl3_check=check), indent=1) + '\n', encoding='utf-8')
    return res, check


if __name__ == '__main__':
    main()
