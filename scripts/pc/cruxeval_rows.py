"""cruxeval_rows.py: CRUXEval-O as tir4b rows of suite `code_output`, for the Python mini-sandbox's first measurement (plan
docs/plans/2026-12-01-python-minisandbox-plan.md, section 4; scorer tools/igc/suite_score.py, `cruxeval_equal`). CPU only; no model,
no network, and no program of the set is run: a row's `code` is only put into the question text, its `output` only read by
`ast.literal_eval` (through suite_row). The set file is untrusted data; run this script with `python -I`.

FIXED BEFORE ANY ROW WAS READ (the plan states the split, the pilot's size and order; the rest are the simplest choices where it
left them open):
  ids         `cruxeval-<id>` (CRUXEval's own `id` column, `sample_<n>`).
  split       half of a question = first hex digit of sha256(salt + the set's own id), salt `cruxeval-` (the sha256 of the row id):
              0-7 the arm half, 8-f the final half. The key is the problem, one row per problem in this set. The final half is
              counted by id only: no row of it is written. The plan's development ids (HumanEval, HumanEvalFix, LiveCodeBench rows
              already read) hold no CRUXEval id, so nothing is dropped for that.
  pilot       stage 0: the first 20 questions of the arm half in hash order (ascending sha256 of the row id, the split's own hash),
              as the plan writes it. No random draw, so no seed is used; SEED below is recorded only so that a later draw from the
              same half (stage 1 cut to the power rule) has one fixed before it: sha256("cruxeval-1201|<SEED>|" + row id) order.
  question    the plan asks for the set's own task with no added sentence and leaves the wording open, so the set's own
              output-prediction prompt is taken verbatim: `make_direct_output_prompt` of facebookresearch/cruxeval prompts.py
              (commit 190faf16d175b5847b0af05d937872b1fb395942), the prompt its OpenAI chat runs send as the user turn (openai/
              openai_prompt.py `prompt_direct_output`). Its two worked examples are the set's; it asks for the assertion in
              [ANSWER] [/ANSWER] tags, which the code_output rule reads (the tag is stripped, as the set's own stop string drops it).
              The step-by-step (CoT) prompt is not used: "Execute the program step by step" names a method.
  gold        the `output` column, a Python literal's source; a row whose gold does not read as a literal is dropped with its id
              and reason (suite_row refuses it), not a stop.

Files (outside the repository, --out): cruxeval-arm.jsonl (the arm half, every usable row, in hash order), cruxeval-pilot.jsonl
(stage 0's 20). A row: id, suite, question, answer, set, half, hash_rank, plus the set's `input` (the call's argument source, kept
for the M1 runner later). Into the repository (--ids): counts, the arm half's ids in hash order, the pilot's ids, the dropped ids
with their reasons, the files' sha256. Nothing of a row's text is printed.

  python -I scripts/pc/cruxeval_rows.py --sets C:/Users/xenod/mip-work/sets --out C:/Users/xenod/mip-work/sets-rows/cruxeval \
      --ids results/modules-1201/cruxeval-rows.json
"""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # -I drops the script's folder and PYTHONPATH: the repository root
from tools.igc.suite_score import suite_row  # noqa: E402

SEED = 20261201
SALT = 'cruxeval-'
PILOT = 20
SOURCE = ('cruxeval', 'cruxeval/test.jsonl', 800)
PROMPT_SOURCE = 'facebookresearch/cruxeval prompts.py make_direct_output_prompt, commit 190faf16d175b5847b0af05d937872b1fb395942'


def make_direct_output_prompt(code, input):   # verbatim from the set's prompts.py (see the docstring)
    return f"""You are given a Python function and an assertion containing an input to the function. Complete the assertion with a literal (no unsimplified expressions, no function calls) containing the output when executing the provided code on the given input, even if the function is incorrect or incomplete. Do NOT output any extra information. Provide the full assertion with the correct output in [ANSWER] and [/ANSWER] tags, following the examples.

[PYTHON]
def f(n):
    return n
assert f(17) == ??
[/PYTHON]
[ANSWER]
assert f(17) == 17
[/ANSWER]

[PYTHON]
def f(s):
    return s + "a"
assert f("x9j") == ??
[/PYTHON]
[ANSWER]
assert f("x9j") == "x9ja"
[/ANSWER]

[PYTHON]
{code}
assert f({input}) == ??
[/PYTHON]
[ANSWER]
"""


def hexdigest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def half(rid):
    return 'arm' if hexdigest(rid)[0] in '01234567' else 'final'


def code_output_row(rid, code, input, output):
    """A code_output row, or (None, reason) when it is dropped."""
    if not all(isinstance(x, str) for x in (code, input, output)):
        return None, 'code, input or output is not a string'
    try:
        return suite_row(dict(id=rid, suite='code_output', question=make_direct_output_prompt(code, input), answer=output,
                              set='cruxeval', half='arm', input=input)), None
    except ValueError:
        return None, 'the gold output does not read as a Python literal'


def build(raw):
    rows, dropped, final = [], [], 0
    for r in raw:
        rid = SALT + str(r.get('id'))
        if half(rid) == 'final':
            final += 1
            continue
        row, reason = code_output_row(rid, r.get('code'), r.get('input'), r.get('output'))
        if reason:
            dropped.append(dict(id=rid, reason=reason))
        else:
            rows.append(row)
    rows.sort(key=lambda r: hexdigest(r['id']))
    for i, r in enumerate(rows):
        r['hash_rank'] = i
    return rows, dropped, final


def dump_jsonl(path, rows):
    path.write_text(''.join(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n' for r in rows), encoding='utf-8', newline='\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sets', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--ids', required=True)
    a = ap.parse_args()
    sets, out = Path(a.sets), Path(a.out)
    name, rel, want = SOURCE
    manifest = json.loads((sets / 'manifest.json').read_text(encoding='utf-8'))
    sha = next(f for f in manifest[name]['files'] if f['path'].endswith(rel))['sha256']
    path = sets / rel
    if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
        raise SystemExit(f'{path}: sha256 is not the manifest\'s')
    raw = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    if len(raw) != want or len({r.get('id') for r in raw}) != want:
        raise SystemExit(f'{path}: {len(raw)} rows read, the manifest says {want} (or an id repeats)')
    rows, dropped, final = build(raw)
    pilot = rows[:PILOT]
    out.mkdir(parents=True, exist_ok=True)
    dump_jsonl(out / 'cruxeval-arm.jsonl', rows)
    dump_jsonl(out / 'cruxeval-pilot.jsonl', pilot)
    report = dict(plan='docs/plans/2026-12-01-python-minisandbox-plan.md', seed=SEED, salt=SALT,
                  split="first hex digit of sha256(salt + the set's own id): 0-7 arm, 8-f final", prompt=PROMPT_SOURCE,
                  source_rows=len(raw), arm=len(rows) + len(dropped), final=final, arm_usable=len(rows), dropped=dropped,
                  dropped_by_reason=dict(Counter(d['reason'] for d in dropped)), pilot=len(pilot),
                  pilot_ids=[r['id'] for r in pilot], arm_ids_hash_order=[r['id'] for r in rows],
                  files_sha256={n: hashlib.sha256((out / n).read_bytes()).hexdigest() for n in ('cruxeval-arm.jsonl', 'cruxeval-pilot.jsonl')})
    ids = Path(a.ids)
    ids.parent.mkdir(parents=True, exist_ok=True)
    ids.write_text(json.dumps(report, indent=1), encoding='utf-8', newline='\n')
    print('rows', len(raw), 'arm', report['arm'], 'final', final, 'usable', len(rows), 'dropped', report['dropped_by_reason'],
          'pilot', len(pilot))


if __name__ == '__main__':
    sys.exit(main())
