"""integration_gate.py: the whole merged tree checked as one before any live run (AGENTS.md, "Evidence before mechanisms"; master plan
T10). One command:

  python scripts/pc/integration_gate.py [--tok DIR] [--llama-dir DIR | --patch-verified COMMIT] [--harness EXE] [--out DIR] [--fresh]

Steps, in order (the preflight's own steps are scripts/pc/preflight.py's functions, not copies):
 a1, a2, b0, b1   as the preflight. a2 skipped (no llama.cpp checkout) FAILS the gate unless --patch-verified COMMIT names the commit at
                  which the patch last applied and `git diff COMMIT..HEAD -- third_party/` is empty (then it passes, the reason
                  printed). b1 skipped (no shim harness) stays a warning, listed in the stamp's `skipped`.
 flag sets        tir4b end to end against scripts/pc/fake_llama_server.py on stored answers (GATE_ANSWERS below) for every flag set of
                  scripts/colab/smoke_l4.gate_flag_sets(): the stack (smoke_l4.STACK, the one source of the flags), the stack plus each
                  smoke_l4.GATE_FLAGS entry alone, and the stack plus all of them together (`--two-evaluators strict`; `all` without
                  --system-route, `all-route` with it, smoke_l4.ALL_APART). Each run fails on
                  a nonzero exit, a traceback (tir4b's stderr or the fake server's log), `service errors`, a missing record field, or a
                  run that never passed through a loop close, an answer close, a finished steered value and a stream action
                  (preflight.check_run). For each flag, whether its own event occurred (EXERCISE below): `exercised` or `run only`
                  (the flag was on and the run passed, but these stored answers did not trigger its act), with what was counted.
                  The `antiloop` set (smoke_l4.ANTILOOP) fails when a flag of EXERCISED_REQUIRED (the acts its stored answers were
                  measured to trigger) is run only; its other flags pass as run only with RUN_ONLY's reason, as long as their
                  condition was read.
 module sets      scripts/colab/smoke_l4.module_flag_sets() (the modules' flags of 2026-12-02: --search-steer and --search-form,
                  --tool-open, --tool-trust, --call-skeleton, --syntax-soft, --syntax-count, --code-check, --code-steer,
                  --code-answer, --block-parse, the PY4 (b) variants and PY4d's --code-return), each alone on its base and all of a kind together (`modules-all-<kind>`), run by
                  scripts/pc/gate_modules.py on a synthetic fixture of the kind they act on. A set fails as a flag set does, and on a
                  wrong value software put (checked against the fixture), a module record field missing, or a flag of its own not
                  exercised on a fixture built to trigger it. Without MIP_TOK, transformers, DK1's libraries or the box: skipped with
                  the reason (listed in `skipped`, so no stamp passes). The stamp names each set that passed (its flags keep the
                  word `{fixture}`) and, in `modules`, every set's status and exercise counts.
 c8               preflight.step_queued_in_flight: 8 stored answers in flight; fails when a line queued for a request's first sample
                  was not applied or the service took over 50 ms on a seq 0 message.
 t1 tools         preflight.step_tools: TL1's tool dispatcher with the record-only channel stack (smoke_l4.PILOT_RECORD_ONLY) on a
                  synthetic answer with two lookups in the thinking and one calc in the reply; fails as check_run does and on a wrong
                  tool_calls record. Without transformers or the tokenizer: skipped (not passed), listed in the stamp's `skipped`.
 s5 search fork forms
                  preflight.step_search_fork_forms: fork_probe --kind search --arm fact --search-steer oracle with --search-form
                  passage and subject_relation, end to end against the fake server on DK1's fixture store
                  (tools/test_se3_search_fork.EndToEndForms; SE5's development look runs this path, which no flag set runs: the
                  search sets run tir4b). Without the tokenizer, transformers or DK1's libraries: skipped (not passed), listed in the
                  stamp's `skipped`; the test skipping with them given fails.
 determinism      the stack run a second time on the same stored answers: records.json and report.json must be identical apart from
                  the timing fields (TIMING_KEYS: wall-clock seconds, and the server slot a request happened to take).

Resumable: each flag set's result is written to OUT/<name>/result.json with the commit and the flag set's sha256; a rerun skips a
set that passed for the same commit and flags (a failed set is always run again; --fresh redoes all). Progress: OUT/progress.jsonl, one line per run.

On a pass of every step and every flag set, the stamp (tools/igc/preflight_stamp.py; default out/preflight-stamp.json) names the
commit, every flag set run (`flag_sets`, each with its sha256), the skipped steps and the a2 reason; scripts/colab/smoke_l4.py starts
only when its own flag stack is one of those sets. Exit 0 on pass, 1 on a failure.

What it cannot check: as the preflight (the shim's C++ inside llama-server, the real tokenizer when transformers is missing, the
model's own text: the replay follows stored answers, so a flag whose condition the stored text never meets is run, not exercised).
"""
import argparse
import importlib.util
import json
import os
import shlex
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


PF = _load('preflight_for_gate', ROOT / 'scripts' / 'pc' / 'preflight.py')
SMOKE = _load('smoke_l4_for_gate', ROOT / 'scripts' / 'colab' / 'smoke_l4.py')
GM = _load('gate_modules_for_gate', ROOT / 'scripts' / 'pc' / 'gate_modules.py')

# the preflight's three answers, and two more of results/token-channel/miss1/a chosen for the gate's flags (2026-11-25):
# stdmath-97b18f58#1: `)=` glued equals, `\equiv` / arrows, a loop close and an answer close (--glued-equals, --relation-put);
# dm_div_big-4138#0: a fixed computation (--closing-line, --verified-close) with trial division lines, a loop and an answer close.
GATE_ANSWERS = PF.ANSWERS + ('stdmath-97b18f58#1', 'dm_div_big-4138#0')
# the fields that may differ between two runs of the same answers: wall-clock time (`seconds`, `tool_seconds`) and the fake server's
# slot a request took (`slot` of a steered value: requests in flight take the free slots in the order they arrive, measured
# 2026-11-25: the only difference between two runs of the stack apart from time); every other field must repeat exactly
TIMING_KEYS = frozenset(('seconds', 'tool_seconds', 'slot'))


def say(msg):
    print(msg, flush=True)


# ---- what each flag's own event is -----------------------------------------------------------------------------------------------
def _steered(records, pred):
    return sum(1 for r in records for e in r.get('events', ()) if e.get('kind') == 'steered value' and pred(e.get('what') or ''))


def _events(records, pred):
    return sum(1 for r in records for e in r.get('events', ()) if pred(e))


def _detect(records, pred):
    return sum(n for r in records for mech, c in (r.get('detect') or {}).items() for what, n in c.items() if pred(mech, what))


def _glued(records, run_dir, tok_json):
    """Steered values whose trigger token (the token before the value) is a glued `=` (`)=`, `}=`, `|=`; tir4b.glued_equals)."""
    ids_path = Path(run_dir) / 'ids.jsonl'
    if not tok_json or not ids_path.exists():
        return 0
    from tools.igc.vocab_json import VocabTokenizer
    tok = VocabTokenizer(tok_json)
    outs = {}
    for line in ids_path.read_text(encoding='utf-8').splitlines():
        if line.strip():
            x = json.loads(line)
            outs[(x['id'], x['sample'])] = x['out_ids']
    n = 0
    for r in records:
        out = outs.get((r['id'], r['sample'])) or []
        for e in r.get('events', ()):
            at = e.get('at')
            if e.get('kind') != 'steered value' or not isinstance(at, int) or not 0 < at <= len(out):
                continue
            piece = tok.decode([out[at - 1]])
            if piece.endswith('=') and piece.strip() != '=':
                n += 1
    return n


# Required passages a flag removes by what it does, not by a fault (2026-11-26): --system-route answers a fixed computation at once
# (route (a)), so the stored fixed-computation answers no longer run their thinking, their answer close or their stream actions; the
# set still fails on a nonzero exit, a traceback, `service errors` or a missing field, and EXERCISE reports the route's own acts.
# It applies to the sets that hold the flag: `system-route` (the stack plus it) and `all-route`; `all` holds no route (smoke_l4.ALL_APART)
# and keeps every required passage (reviewed 2026-11-26: the exemption is these two passages, nothing else).
EXEMPT = {'--system-route': ('answer close', 'stream action')}
# Sets that must steer no value at all (smoke_l4.ANTILOOP, 2026-12-02: the loop acts alone): `steered value` is not required of them, and
# a steered value (finished or not) or an `inline value` event fails the set: the arm is defined as putting nothing software computed.
# `stream action` is not required either: on these stored answers the stack's stream actions are a putting reader's (both by
# algorithm_track in the stored base run, read 2026-12-02), and the stream's loop detectors only count without --stream-act (measured 2026-12-02: the set's first run passed
# through a loop close and an answer close, and through no stream action). The closes stay required.
NO_VALUE_SETS = ('antiloop',)
NO_VALUE_EXEMPT = ('steered value', 'stream action')
NO_VALUE_KINDS = ('steered value', 'inline value')
LOOP_DETECTORS = ('early_cycle', 'repeat_cycle', 'line_back')


def _trimmed(e):
    from tools.igc.tir4b import loop_trim_cut   # every place the trim is recorded (2026-11-28 fix)
    return loop_trim_cut(e) > 0


EXERCISE = {
    # flag: (what its own event is, a function (records, report, run_dir, tok_json) -> count)
    '--stream-act': ('a stream action (or its refusal) by a loop detector of the stream',
                     lambda rs, rep, d, t: _events(rs, lambda e: e.get('kind', '').startswith('stream action')
                                                   and e.get('by') in LOOP_DETECTORS)),
    '--unified-detect': ('`=` read by UnifiedDetector (its `equals` count in the report\'s detectors)',
                         lambda rs, rep, d, t: int(next((v.get('equals') or 0 for k, v in (rep.get('detectors') or {}).items()
                                                         if k.startswith('UnifiedDetector') and isinstance(v, dict)), 0))),
    '--glued-equals': ('a steered value after a glued `=` token (`)=`, `}=`, `|=`)', lambda rs, rep, d, t: _glued(rs, d, t)),
    '--closing-line': ('a `closing line` event (the fixed-question line steered before a loop close)',
                       lambda rs, rep, d, t: _events(rs, lambda e: e.get('kind') == 'closing line')),
    '--two-evaluators': ('a verdict of the second evaluator counted (agree, passed or declined)',
                         lambda rs, rep, d, t: _detect(rs, lambda m, w: 'two evaluators' in w or 'second evaluator' in w)),
    '--relation-put': ('a steered `relation value`', lambda rs, rep, d, t: _steered(rs, lambda w: w.startswith('relation value'))),
    '--suppress-wrong': ('a steered `suppress wrong` value', lambda rs, rep, d, t: _steered(rs, lambda w: w == 'suppress wrong')),
    '--factor-fact': ('a `factor fact` put or steered, or a `factor cut`',
                      lambda rs, rep, d, t: _events(rs, lambda e: e.get('kind') in ('factor fact', 'factor cut'))
                      + _steered(rs, lambda w: w == 'factor fact')),
    '--loop-trim': ('a loop trim that cut repeated rounds (cut_tokens on a loop close or closing line, or a `loop trim` event)',
                    lambda rs, rep, d, t: _events(rs, lambda e: _trimmed(e))),
    '--verified-close': ('a `verified close` event (the box holds the model\'s own value, chosen by software)',
                         lambda rs, rep, d, t: _events(rs, lambda e: e.get('kind') == 'verified close')),
    # the stack's own flags of the day, reported on every run
    '--closed-equation': ('a stream action by closed_equation', lambda rs, rep, d, t: _events(
        rs, lambda e: e.get('kind', '').startswith('stream action') and e.get('by') == 'closed_equation')),
    '--algorithm-track': ('a tracker value / fact steered, or a stream action by algorithm_track',
                          lambda rs, rep, d, t: _steered(rs, lambda w: w.startswith('tracker'))
                          + _events(rs, lambda e: e.get('kind', '').startswith('stream action') and e.get('by') == 'algorithm_track')),
    '--repetend': ('a steered value with the repeating notations (`(repetend)`)',
                   lambda rs, rep, d, t: _steered(rs, lambda w: w.endswith('(repetend)'))),
    '--steer-needed': ('a step left to the model (`not needed` in the channel counts)',
                       lambda rs, rep, d, t: int((rep.get('channel') or {}).get('not needed') or 0)),
    # merged after the gate was written (2026-11-25): count-only readers, so their own event is a firing in the report's detectors
    '--loop-onset': ('a firing of a loop-onset reader (no_new_fact, recheck_true, algorithm_end, token_run)',
                     lambda rs, rep, d, t: _fires(rep, ('no_new_fact', 'recheck_true', 'algorithm_end', 'token_run'))),
    '--sandbox-gate': ('a firing of the sandbox gate', lambda rs, rep, d, t: _fires(rep, ('sandbox_gate',))),
    '--exact-score': ('a record scored by the exact scorer (`exact` on the record)',
                      lambda rs, rep, d, t: sum(1 for r in rs if r.get('exact'))),
    # the developer's rulings of 2026-11-26 (B, C); A (--sandbox-open) needs --execute and is not run here (smoke_l4.GATE_FLAGS)
    '--verified-candidate-close': ('a `verified candidate close` event (the thinking closed after a candidate checked true and whole)',
                                   lambda rs, rep, d, t: _events(rs, lambda e: e.get('kind') == 'verified candidate close')),
    '--system-route': ('an act of the route: an answer written at once (a), a verified value written (b) or an answer sent back (c)',
                       lambda rs, rep, d, t: _events(rs, lambda e: (e.get('kind') in ('exact answer', 'verified close')
                                                                    and e.get('via') == 'route') or e.get('kind') == 'answer returned')),
    '--wrong-path': ('a stream action of --wrong-path (a candidate or a closed-equation line proved false, stepped back on)',
                     lambda rs, rep, d, t: _events(rs, lambda e: e.get('kind', '').startswith('stream action')
                                                   and (e.get('info') or {}).get('wrong_path'))),
    # session 3's pilot arms (smoke_l4.pilot_flag_sets, 2026-11-26): `think` steers its sentence at seq 0 (a `steered value` whose
    # `what` names it under the channel); `system` changes only the prompt, so its own event is none (run only, by design)
    '--write-convention': ('the convention sentence steered at the start of the thinking (`write convention`)',
                           lambda rs, rep, d, t: _steered(rs, lambda w: w.startswith('write convention'))
                           + _events(rs, lambda e: e.get('kind') == 'write convention')),
    # MIP-Antiloop's acts (smoke_l4.ANTILOOP_ACTS, the `antiloop` set; also on the stack, where they are not a set's own flags): the
    # closes by their event kind (tir4b inject / answer_rewind), the detectors by what they held (a `read` is never an act)
    '--loop-close': ('a `loop close` event (`</think>` put on a thinking loop)',
                     lambda rs, rep, d, t: _events(rs, lambda e: e.get('kind') == 'loop close')),
    '--answer-close': ('an `answer close` event (an answer loop cut to one round and the final-answer cue)',
                       lambda rs, rep, d, t: _events(rs, lambda e: e.get('kind') == 'answer close')),
    '--answer-rewind': ('an `answer rewind` event (an answer loop cut out whole and resampled)',
                        lambda rs, rep, d, t: _events(rs, lambda e: e.get('kind') == 'answer rewind')),
    '--guard-progress': ('a cycle the counting check found let go, its rounds new (`guard progress` held)',
                         lambda rs, rep, d, t: _detect_count(rs, 'guard progress', 'held')),
    '--early-cycle': ('an exact cycle at a line end of the thinking handled as a loop (`early_cycles`)',
                      lambda rs, rep, d, t: sum(int(r.get('early_cycles') or 0) for r in rs)),
    '--shape-cap': ('a loop held by the shape cap (`shape_loops`)', lambda rs, rep, d, t: sum(int(r.get('shape_loops') or 0) for r in rs)),
    '--cover-cap': ('a loop held by the cover cap (`cover_loops`)', lambda rs, rep, d, t: sum(int(r.get('cover_loops') or 0) for r in rs)),
    # PY4f-tc (2026-12-11): the anchor has no event of its own; its case is an answer act on a reply holding a `</think>` the model
    # wrote. The stored DeepMind answers hold none, so on the stack it is run only (reported, not a failure)
    '--turn-anchor': ('an answer act (`answer rewind` or `answer close`) on an answer whose reply holds a `</think>` the model wrote '
                      '(two or more in its text)',
                      lambda rs, rep, d, t: sum(1 for r in rs if str(r.get('text', '')).count('</think>') >= 2
                                                for e in r.get('events', ()) if e.get('kind') in ('answer rewind', 'answer close'))),
}


def _detect_count(records, mech, what):
    return sum(int(((r.get('detect') or {}).get(mech) or {}).get(what) or 0) for r in records)


# The `antiloop` set (smoke_l4.ANTILOOP) runs the loop acts alone on GATE_ANSWERS. Its flags whose act these stored answers trigger
# must be exercised, else the set fails: measured on 2ca1d60 (2026-12-02, C:/Users/xenod/mip-work/q3-gate-2ca1d60/antiloop): loop close
# 5, answer close 1, answer rewind 2, early_cycles 4 (loop close and answer close are also preflight.REQUIRED passages).
EXERCISED_REQUIRED = {'antiloop': ('--loop-close', '--answer-close', '--answer-rewind', '--early-cycle')}
_AL = shlex.split(SMOKE.ANTILOOP_ACTS)
# A flag of a set's own that passes as `run only`: {(set, flag): (the reason, what must still hold, (detect mechanism, count) > 0)}.
# Each has an act; these stored answers (not built for it) never meet its condition. Counts measured on 2ca1d60, 2026-12-02.
RUN_ONLY = {
    ('antiloop', '--guard-progress'): (
        'these stored answers hold no cycle the counting check found with rounds new enough to let go: guard progress held 0 of 77 '
        'repeat checks read (2ca1d60, 2026-12-02)', 'the repeat check read', ('repeat check', 'read')),
    ('antiloop', '--shape-cap'): (
        f'no window of these stored answers reached a cycle of {_AL[_AL.index("--shape-cap") + 1]} rounds: shape cap read 73, held 0 '
        '(2ca1d60, 2026-12-02)', 'the shape cap read', ('shape cap', 'read')),
    ('antiloop', '--cover-cap'): (
        f'no window of these stored answers had 97 % of its last {_AL[_AL.index("--cover-cap") + 1]} tokens repeating: cover cap read '
        '73, held 0 (2ca1d60, 2026-12-02)', 'the cover cap read', ('cover cap', 'read')),
}


def exercise_failures(name, ex, records):
    """The failures of a set's exercise counts: a flag in EXERCISED_REQUIRED[name] not exercised; a flag of RUN_ONLY not exercised
    whose condition was not even read."""
    fails = [f'{f} on stored answers measured to trigger it, and no {ex[f]["what"]}'
             for f in EXERCISED_REQUIRED.get(name, ()) if f in ex and not ex[f]['count']]
    for (n, f), (_, must, (mech, what)) in RUN_ONLY.items():
        if n == name and f in ex and not ex[f]['count'] and not _detect_count(records, mech, what):
            fails.append(f'{f}: run only is allowed here, but not even {must}')
    return fails


def _fires(rep, names):
    """Fires of these stream detectors in report.json's detectors (rows `stream <name> (--stream-detect)`)."""
    rows = rep.get('detectors') or {}
    return sum(int((rows.get(f'stream {n} (--stream-detect)') or {}).get('fires') or 0) for n in names)


def flag_key(word):
    return '--two-evaluators' if word.startswith('--two-evaluators') else word


def exercise(flags, run_dir, tok_json):
    """{flag: (count, what)} for every flag of EXERCISE that is on in `flags`, read from a finished run's records and report."""
    run_dir = Path(run_dir)
    records = json.loads((run_dir / 'records.json').read_text(encoding='utf-8'))
    report = json.loads((run_dir / 'report.json').read_text(encoding='utf-8'))
    on = {flag_key(f) for f in flags if f.startswith('--')}
    return {f: (int(fn(records, report, run_dir, tok_json)), what) for f, (what, fn) in EXERCISE.items() if f in on}


# ---- determinism -----------------------------------------------------------------------------------------------------------------
def strip_timing(x):
    if isinstance(x, dict):
        return {k: strip_timing(v) for k, v in x.items() if k not in TIMING_KEYS}
    if isinstance(x, list):
        return [strip_timing(v) for v in x]
    return x


def compare_runs(a_dir, b_dir):
    """The differences (empty: identical apart from TIMING_KEYS) between two runs' records.json and report.json."""
    diffs = []
    for name in ('records.json', 'report.json'):
        a = strip_timing(json.loads((Path(a_dir) / name).read_text(encoding='utf-8')))
        b = strip_timing(json.loads((Path(b_dir) / name).read_text(encoding='utf-8')))
        if a == b:
            continue
        if name == 'records.json' and isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
            for ra, rb in zip(a, b):
                for k in sorted(set(ra) | set(rb)):
                    if ra.get(k) != rb.get(k):
                        diffs.append(f'{name} {ra.get("id")}#{ra.get("sample")} `{k}`: ' + _first_diff(ra.get(k), rb.get(k)))
        else:
            for k in sorted(set(a) | set(b)) if isinstance(a, dict) and isinstance(b, dict) else ['(whole)']:
                va, vb = (a.get(k), b.get(k)) if k != '(whole)' else (a, b)
                if va != vb:
                    diffs.append(f'{name} `{k}`: ' + _first_diff(va, vb))
    return diffs


def _first_diff(a, b):
    if isinstance(a, list) and isinstance(b, list):
        for i, (x, y) in enumerate(zip(a, b)):
            if x != y:
                return f'first at [{i}]: {json.dumps(x)[:300]} vs {json.dumps(y)[:300]}'
        return f'lengths {len(a)} vs {len(b)}'
    if isinstance(a, str) and isinstance(b, str):
        i = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        return f'text differs from char {i}: {a[i:i + 80]!r} vs {b[i:i + 80]!r}'
    return f'{json.dumps(a)[:300]} vs {json.dumps(b)[:300]}'


# ---- the runs --------------------------------------------------------------------------------------------------------------------
def no_value_puts(run_dir):
    """{kind: count} of the events of NO_VALUE_KINDS in a finished run's records (empty when it put nothing)."""
    path = Path(run_dir) / 'records.json'
    if not path.exists():
        return {}
    seen = {}
    for r in json.loads(path.read_text(encoding='utf-8')):
        for e in r.get('events', ()):
            if e.get('kind') in NO_VALUE_KINDS:
                seen[e['kind']] = seen.get(e['kind'], 0) + 1
    return seen


def run_set(name, flags, args, commit, out, run_fn=None, signals=None):
    """One flag set end to end (resumable): its result dict, from OUT/<name>/result.json when it is there for this commit and flags.
    `signals`: the engine signals the fake shim sends (session 3's pilot sets); then the run must hold them (preflight.check_signals)
    and none of the stack's acts is required (a record-only arm puts nothing)."""
    from tools.igc.preflight_stamp import flags_hash
    res_path = out / name / 'result.json'
    key = dict(commit=commit, flags_hash=flags_hash(flags), answers=list(args.answers))
    if signals:
        key['signals'] = signals
    if res_path.exists() and not args.fresh:
        old = json.loads(res_path.read_text(encoding='utf-8'))
        if old.get('status') == 'pass' and all(old.get(k) == v for k, v in key.items()):   # a failure is always run again
            old['resumed'] = True
            return old
    began = time.monotonic()
    run_fn = run_fn or PF.step_end_to_end
    exempt = {k for f, ks in EXEMPT.items() if f in flags for k in ks} | (set(NO_VALUE_EXEMPT) if name in NO_VALUE_SETS else set())
    import inspect
    takes = inspect.signature(run_fn).parameters
    accepts = 'required' in takes or any(p.kind == p.VAR_KEYWORD for p in takes.values())
    more = dict(required=tuple(k for k in PF.REQUIRED if k not in exempt)) if exempt and accepts else {}
    status, detail, _ = run_fn(args.tok, out / name, answers=tuple(args.answers), tir4b=args.tir4b or None, live=args.live,
                               flags=flags, **more, **({'signals': signals} if signals else {}))
    if status == 'pass' and name in NO_VALUE_SETS:
        put = no_value_puts(out / name / 'run')
        if put:
            status, detail = 'fail', f'{name} puts no value by definition, but the run holds {put}'
    res = dict(key, name=name, flags=list(flags), status=status, detail=detail, seconds=round(time.monotonic() - began))
    if status == 'pass':
        tok_json = str(Path(args.tok) / 'tokenizer.json')
        res['exercise'] = {f: dict(count=c, what=w) for f, (c, w) in exercise(flags, out / name / 'run', tok_json).items()}
        fails = exercise_failures(name, res['exercise'],
                                  json.loads((out / name / 'run' / 'records.json').read_text(encoding='utf-8')))
        if fails:
            res['status'], res['detail'] = 'fail', '; '.join(fails)
    res_path.parent.mkdir(parents=True, exist_ok=True)
    res_path.write_text(json.dumps(res, indent=1), encoding='utf-8')
    with open(out / 'progress.jsonl', 'a', encoding='utf-8') as f:
        f.write(json.dumps(dict(name=name, status=status, seconds=res['seconds'], time=time.strftime('%H:%M:%S'))) + '\n')
    return res


def describe(res, own):
    """One line: the run's status and, for the flag(s) it adds, exercised or run only."""
    line = f'{res["status"]}' + (' (resumed)' if res.get('resumed') else '') + f', {res.get("seconds")} s'
    if res['status'] != 'pass':
        return line + ':\n    ' + str(res.get('detail'))[-2500:].replace('\n', '\n    ')
    ex = res.get('exercise') or {}
    parts = []
    for f in own:
        c, what = (ex.get(f) or {}).get('count', 0), (ex.get(f) or {}).get('what', '')
        why = RUN_ONLY.get((res.get('name'), f), (f'no {what}',))[0]
        parts.append(f'{f}: ' + (f'exercised ({c} x {what})' if c else f'run only ({why})'))
    return line + ('; ' + '; '.join(parts) if parts else '')


def main(argv=None, run_fn=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--tok', default=os.environ.get('MIP_TOK') or str(Path.home() / 'mip-work' / 'q4b-hf'))
    ap.add_argument('--llama-dir', default=os.environ.get('MIP_LLAMA_DIR', ''))
    ap.add_argument('--patch-verified', default='', metavar='COMMIT')
    ap.add_argument('--harness', default=os.environ.get('MIP_SHIM_HARNESS', ''))
    ap.add_argument('--out', default=str(ROOT / 'out' / 'integration-gate'))
    ap.add_argument('--stamp', default=str(ROOT / 'out' / 'preflight-stamp.json'))
    ap.add_argument('--no-stamp', action='store_true')
    ap.add_argument('--fresh', action='store_true', help='redo every flag set, even those with a result for this commit')
    ap.add_argument('--only', nargs='*', default=None, help='run only these flag sets (by name); no stamp is written')
    ap.add_argument('--skip-steps', action='store_true', help=argparse.SUPPRESS)   # tests: the flag sets only, no stamp
    ap.add_argument('--live', type=int, default=3)
    ap.add_argument('--tir4b', default='', help=argparse.SUPPRESS)   # tests: a wrapper run in tir4b.py's place
    args = ap.parse_args(argv)
    args.answers = GATE_ANSWERS
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    from tools.igc import preflight_stamp
    began = time.monotonic()
    commit = preflight_stamp.commit_of(ROOT)
    failed, skipped, notes = [], [], []

    def record(name, status, detail):
        say(f'[{status.upper():7}] {name}: {detail}')
        if status == 'fail':
            failed.append(name)
        elif status == 'skipped':
            skipped.append(name)

    if not args.skip_steps:
        record('a1 patch LF', *PF.step_patch_lf())
        a2 = PF.patch_rule(*PF.step_patch_applies(args.llama_dir), args.patch_verified)
        record('a2 patch applies', *a2)
        if a2[0] == 'pass':
            notes.append('a2: ' + a2[1])
        record('b0 service tests', *PF.step_service_tests())
        b1 = PF.step_harness(args.harness)
        record('b1 shim harness', *(('warning', b1[1]) if b1[0] == 'skipped' else b1))
        if b1[0] == 'skipped':
            skipped.append('b1 shim harness')
        c8 = PF.step_queued_in_flight(args.tok, out / 'c8-in-flight')   # 8 answers in flight: queued plans applied, seq 0 in time
        record('c8 queued plans, 8 in flight', *c8[:2])
        record('t1 tools', *PF.step_tools(args.tok, out / 't1-tools', tir4b=args.tir4b or None))   # TL1's dispatcher, record-only stack
        record('s5 search fork forms', *PF.step_search_fork_forms(args.tok))   # fork_probe --search-form passage / subject_relation

    sets = SMOKE.gate_flag_sets()
    base_flags = sets[0][1]
    if args.only is not None:
        sets = [s for s in sets if s[0] in args.only]
    results = {}
    for name, flags in sets:
        own = [flag_key(f) for f in flags[len(base_flags):] if f.startswith('--')] if name not in ('base',) + NO_VALUE_SETS else \
              [f for f in flags if f in EXERCISE] if name in NO_VALUE_SETS else \
              [f for f in ('--closed-equation', '--algorithm-track', '--repetend', '--steer-needed') if f in flags]
        res = run_set(name, flags, args, commit, out, run_fn)
        results[name] = res
        record(f'flags {name}', 'pass' if res['status'] == 'pass' else 'fail', describe(res, own))
    if args.only is None or 'base' in args.only:
        rep = run_set('base-repeat', base_flags, args, commit, out, run_fn)
        if rep['status'] != 'pass':
            record('determinism', 'fail', 'the second run of the stack failed: ' + describe(rep, []))
        elif results.get('base', {}).get('status') == 'pass':
            diffs = compare_runs(out / 'base' / 'run', out / 'base-repeat' / 'run')
            record('determinism', 'fail' if diffs else 'pass',
                   ('\n    '.join(diffs[:30]) + (f'\n    ... {len(diffs)} differences' if len(diffs) > 30 else '')) if diffs else
                   f'two runs of the stack: records.json and report.json identical apart from {sorted(TIMING_KEYS)}')
    # session 3's pilot arms that can run here (smoke_l4.pilot_flag_sets): each its own set, the pilot's signals on
    pilot = [s for s in SMOKE.pilot_flag_sets() if args.only is None or s[0] in args.only]
    for name, flags in pilot:
        res = run_set(name, flags, args, commit, out, run_fn, signals=SMOKE.PILOT_SIGNALS)
        results[name] = res
        # each arm's own flags beyond the record-only set and the stack (st-*: the one flag; pilot-best: each point's own event)
        stack_words = set(SMOKE.BEST_STACK.split())
        own = [flag_key(f) for f in flags[len(SMOKE.PILOT_RECORD_ONLY.split()):]
               if f.startswith('--') and f not in stack_words and flag_key(f) in EXERCISE] \
            or (['--closed-equation', '--algorithm-track', '--repetend', '--steer-needed'] if '--inline-calc' in flags
                else ['--sandbox-gate'])   # pilot-stack: the stack's flags of the day; pilot-control: the gate's count
        record(f'flags {name}', 'pass' if res['status'] == 'pass' else 'fail', describe(res, own))
    if pilot:
        say('[NOTE   ] pilot arms not run here (model code, VM only; for best and best-route only the fence, the rest ran above): '
            + ', '.join(f'pilot-{a} ({f})' for a, f in SMOKE.PILOT_NOT_ON_PC))
    sets = sets + pilot
    # the modules' flags of 2026-12-02 (smoke_l4.MODULE_SETS; scripts/pc/gate_modules.py): each on a synthetic fixture of its kind;
    # a set that cannot run here (no tokenizer, transformers, DK1's libraries, the box) is skipped with its reason, never passed
    modules = [s for s in SMOKE.module_flag_sets() if args.only is None or s[0] in args.only]
    for name, kind, flags in modules:
        res = GM.run_module_set(name, kind, flags, args.tok, out, commit, fresh=args.fresh, tir4b=args.tir4b or None)
        results[name] = res
        record(f'flags {name}', res['status'], GM.describe(res))
    sets = sets + [(n, f) for n, _, f in modules if results[n]['status'] == 'pass']

    took = round(time.monotonic() - began)
    summary = dict(commit=commit, seconds=took, failed=failed, skipped=skipped,
                   runs={n: dict(status=r['status'], exercise=r.get('exercise')) for n, r in results.items()})
    (out / 'summary.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    if failed:
        say(f'INTEGRATION GATE FAILED ({", ".join(failed)}) in {took} s on {commit}; no stamp written')
        return 1
    dirty = PF.tree_dirty()
    partial = args.only is not None or args.skip_steps
    if not args.no_stamp and not partial:
        preflight_stamp.write(args.stamp, commit, base_flags, skipped, dirty=dirty, flag_sets=[(n, f) for n, f in sets],
                              extra=dict(seconds=took, gate='scripts/pc/integration_gate.py', notes=notes,
                                         modules={n: dict(status=results[n]['status'], exercise=results[n].get('exercise'),
                                                          detail=results[n].get('detail') if results[n]['status'] != 'pass' else None)
                                                  for n, _, _ in modules}))
    say(f'INTEGRATION GATE PASSED in {took} s on {commit}' + (f'; warnings (not passed): {", ".join(skipped)}' if skipped else '')
        + ('; the tree has uncommitted changes: a launcher refuses this stamp' if dirty else '')
        + ('' if args.no_stamp or partial else f'; stamp {args.stamp} ({len(sets)} flag sets)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
