"""preflight.py: the PC preflight that must pass before any VM is opened (master plan T10, 2026-11-25).

  python scripts/pc/preflight.py [--tok DIR] [--llama-dir DIR] [--harness EXE] [--out DIR]

Two Colab sessions were lost on 2026-11-25 to faults this PC finds: CRLF in the patch, and an exit 1 at the first thinking loop
(--algorithm-track's tracker overwrote Rollout.tracker, f971900). Steps:

 a1 patch LF       third_party/llama.cpp/mip-channel.patch has no CR byte, and .gitattributes keeps *.patch eol=lf.
 a2 patch applies  `git apply --check` of the patch on the files of the pinned llama.cpp commit (LLAMA_REV in setup_l4.sh), read
                   with `git show` from a checkout (--llama-dir or MIP_LLAMA_DIR; it need not be at that commit, only hold it);
                   nothing in the checkout is changed. No checkout: "skipped: no checkout", which is NOT a pass of this step and
                   FAILS the preflight (a skipped "patch applies" step blocks the run, AGENTS.md), unless --patch-verified COMMIT
                   names the commit at which the patch last applied and `git diff COMMIT..HEAD -- third_party/` is empty.
 b0 service tests  the Python side of the channel: test_mip_channel, _wire, _review, test_mip_planner, test_stream_readers,
                   test_channel_signals (the engine's signals of 2026-11-25 against a fake shim).
 b1 shim harness   tools/test_mip_shim_harness.py with the built harness (--harness or MIP_SHIM_HARNESS; how to build it: the header
                   of third_party/llama.cpp/shim-harness.cpp). No harness: "skipped: no harness", NOT a pass.
 c  end to end     tools/igc/tir4b.py run against scripts/pc/fake_llama_server.py (HTTP + the shim's side of the channel), with the
                   arm's exact flag stack from scripts/colab/smoke_l4.py (tir4b_flags(): one source, so they cannot drift), on stored
                   answers of results/token-channel/miss1/a replayed token by token (ANSWERS below: three DeepMind rows, ~40k
                   tokens). It fails on a nonzero exit, a traceback on tir4b's stderr (a thread that died), `service errors` in
                   report.json's channel, a record without `right` or `answer_class`, a missing records.json / report.json /
                   `by_class`, or a run that never passed through each of: a thinking loop closed by --loop-close (`loop close`),
                   an answer close (`answer close`), a steered value finished (`steered value`, done), a stream action
                   (`stream action`).
 c8 in flight      the same stack with 8 stored DeepMind answers in flight at once
                   (step_queued_in_flight): fails as c does, when any line queued for a request's first sample (a closing line,
                   a quote, a tracker's fact, a closed equation's value) was not applied, and when the service took over 50 ms
                   on a request's open or seq 0 ask or dist (2026-11-25: the L4 lost 2 of 7 closing lines that way).
 c2 signals        the engine's signals (2026-11-25; tools/igc/channel_signals.py) end to end: the same run on the first answer
                   only, the fake server sending SYNTHETIC tokprob, cand, draft and router values (--signals, --moe 4,16,2, as a
                   mixture of experts would); it fails unless report.json's channel counts each kind, signals.jsonl holds the answer
                   marked synthetic, and the checks of c pass. The flag stack is the same: the signals are the server's
                   (MIP_CHANNEL_SIGNALS), not tir4b's.
 t1 tools          TL1's tool dispatcher (tools/igc/tool_dispatch.py) with the record-only channel stack: tir4b against the fake
                   server on a synthetic answer of an invented row with `lookup` and `calc` (two lookups in the thinking, one calc in
                   the reply), the control arm's flags (smoke_l4.PILOT_RECORD_ONLY), no engine signals. Fails as c does (check_run)
                   and on a tool_calls record other than 3 calls (lookup 2 think, calc 1 reply, 0 malformed), results 117, 902,
                   1019, a right answer finished by stop. Needs transformers and the 4B's tokenizer (the tool grammar is read from
                   its chat template): without either, "skipped" with the reason, NOT a pass.

The whole-tree check (each flag of the day alone on the stack, then all together, and a flag-off determinism check) is
scripts/pc/integration_gate.py, which runs these steps and then its flag sets; its stamp names every flag set that passed.

What it cannot check: the shim's C++ inside llama-server with real logits and the server's threads (only a live run; b1 covers the
shim's own code), the real tokenizer when transformers is missing here (the stand-in, tools/igc/stand_in_tokenizer.py: greedy
encode, not BPE), and the model's own text (the replay follows stored answers; the fake's `dist` is synthetic).

On a pass of every step that ran, it writes the stamp (tools/igc/preflight_stamp.py; default out/preflight-stamp.json, git-ignored):
commit, the flag stack's sha256, time, the skipped steps, and whether the tree had uncommitted changes (a launcher refuses that).
Exit 0 on pass, 1 on a failed step.
"""
import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
PATCH = ROOT / 'third_party' / 'llama.cpp' / 'mip-channel.patch'
STORED = ROOT / 'results' / 'token-channel' / 'miss1' / 'a'
# chosen from a replay of the 52 stored answers (2026-11-25): the first a thinking loop closed by --loop-close; the second steered
# values and stream actions (closed equation step backs); the third a loop close, an answer close and answer rewinds
ANSWERS = ('dm_swr_p_sequence-3480#0', 'dm_mul_div_longer-9991#1', 'dm_div_big-5070#1')
REQUIRED = ('loop close', 'answer close', 'steered value', 'stream action')
SERVICE_TESTS = ('tools.test_mip_channel', 'tools.test_mip_channel_wire', 'tools.test_mip_channel_review', 'tools.test_mip_planner',
                 'tools.test_stream_readers', 'tools.test_channel_signals')
SIGNALS = 'tokprob,cand,draft,router'   # c2: every signal kind the fake server can send (SYNTHETIC values)


def say(msg):
    print(msg, flush=True)


# ---- a: the patch --------------------------------------------------------------------------------------------------------------------
def pinned_rev():
    m = re.search(r'LLAMA_REV="\$\{LLAMA_REV:-([0-9a-f]{40})\}"', (ROOT / 'scripts' / 'colab' / 'setup_l4.sh').read_text(encoding='utf-8'))
    return m.group(1) if m else None


def step_patch_lf():
    data = PATCH.read_bytes()
    attrs = (ROOT / '.gitattributes').read_text(encoding='utf-8') if (ROOT / '.gitattributes').exists() else ''
    cr = data.count(b'\r')
    if cr:
        return 'fail', f'{cr} CR bytes in {PATCH.name} (git apply on Linux rejects it; .gitattributes *.patch eol=lf)'
    if not re.search(r'^\*\.patch\s+.*eol=lf', attrs, re.M):
        return 'fail', '.gitattributes does not keep *.patch eol=lf'
    return 'pass', f'{len(data)} bytes, LF only'


def patch_paths(text):
    """(existing files the patch changes, files it creates)."""
    changed, created, cur = [], [], None
    for line in text.splitlines():
        m = re.match(r'diff --git a/(\S+) b/(\S+)', line)
        if m:
            cur = m.group(2)
            changed.append(cur)
        elif line.startswith('new file mode') and cur:
            changed.remove(cur)
            created.append(cur)
    return changed, created


def step_patch_applies(llama_dir):
    if not llama_dir:
        return 'skipped', 'skipped: no checkout (pass --llama-dir or set MIP_LLAMA_DIR to a llama.cpp clone holding the pinned commit)'
    rev = pinned_rev()
    if not rev:
        return 'fail', 'no LLAMA_REV in scripts/colab/setup_l4.sh'
    text = PATCH.read_text(encoding='utf-8')
    changed, created = patch_paths(text)
    with tempfile.TemporaryDirectory() as tmp:
        for path in changed:
            got = subprocess.run(['git', '-C', str(llama_dir), 'show', f'{rev}:{path}'], capture_output=True)
            if got.returncode != 0:
                return 'fail', f'the checkout does not hold {rev[:9]}:{path} ({got.stderr.decode(errors="replace").strip()[:200]})'
            dest = Path(tmp) / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(got.stdout)
        for path in created:
            got = subprocess.run(['git', '-C', str(llama_dir), 'cat-file', '-e', f'{rev}:{path}'], capture_output=True)
            if got.returncode == 0:
                return 'fail', f'{path} already exists at {rev[:9]}: the patch would create it'
        run = subprocess.run(['git', 'apply', '--check', '-v', str(PATCH)], cwd=tmp, capture_output=True, text=True)
        if run.returncode != 0:
            return 'fail', 'git apply --check: ' + (run.stderr or run.stdout).strip()[-600:]
    return 'pass', f'applies to {rev[:9]} ({len(changed)} files changed, {len(created)} created)'


def patch_rule(status, detail, verified='', root=ROOT):
    """The skipped-step rule (AGENTS.md, "Evidence before mechanisms"): a2 skipped is a FAILURE, unless `verified` names the commit at
    which the patch was last verified to apply and nothing under third_party/ changed since (`git diff verified..HEAD -- third_party/`
    empty); then it passes with that reason. A pass or a failure of a2 itself is returned unchanged."""
    if status != 'skipped':
        return status, detail
    if not verified:
        return 'fail', (detail + '. A skipped "patch applies" step blocks the run: give --llama-dir, or --patch-verified COMMIT '
                        '(the commit at which the patch last applied, with third_party/ unchanged since)')
    run = subprocess.run(['git', 'diff', '--stat', f'{verified}..HEAD', '--', 'third_party/'], cwd=str(root), capture_output=True,
                         text=True)
    if run.returncode != 0:
        return 'fail', f'--patch-verified {verified}: git diff failed ({(run.stderr or "").strip()[:300]})'
    if run.stdout.strip():
        return 'fail', f'--patch-verified {verified}: third_party/ changed since then:\n' + run.stdout.strip()[-800:]
    return 'pass', (f'not applied here (no checkout); passed by --patch-verified {verified}: the patch was verified at that commit and '
                    f'third_party/ is unchanged since')


# ---- b: tests ------------------------------------------------------------------------------------------------------------------------
def unittest_run(modules, env=None):
    run = subprocess.run([sys.executable, '-m', 'unittest', *modules], cwd=str(ROOT), capture_output=True, text=True, env=env)
    last = [ln for ln in (run.stderr or '').splitlines() if ln.startswith(('Ran ', 'OK', 'FAILED'))]
    return run.returncode, ' '.join(last), run.stderr


def step_service_tests():
    rc, summary, err = unittest_run(SERVICE_TESTS)
    return ('pass', summary) if rc == 0 else ('fail', summary + '\n' + err[-2000:])


def step_harness(exe):
    if not exe or not Path(exe).exists():
        return 'skipped', 'skipped: no harness (build it as the header of shim-harness.cpp says; --harness or MIP_SHIM_HARNESS)'
    env = dict(os.environ, MIP_SHIM_HARNESS=str(exe))
    rc, summary, err = unittest_run(['tools.test_mip_shim_harness'], env)
    if rc != 0:
        return 'fail', summary + '\n' + err[-2000:]
    if 'skipped=' in summary:
        return 'fail', 'the harness tests skipped with a harness given: ' + summary
    return 'pass', summary


SEARCH_FORK_FORMS_TEST = 'tools.test_se3_search_fork.EndToEndForms'


def step_search_fork_forms(tok_dir):
    """s5: fork_probe --kind search --arm fact with --search-form passage and subject_relation, end to end against the fake server on
    DK1's fixture store (tools/test_se3_search_fork.EndToEndForms; SE5's development look runs this path, which no flag set runs).
    Skipped without the tokenizer or DK1's libraries; a test that skipped with them given fails, as step_harness."""
    if not tok_dir or not (Path(tok_dir) / 'tokenizer.json').exists():
        return 'skipped', f'skipped: no tokenizer.json in {tok_dir} (--tok or MIP_TOK)'
    for mod in ('transformers', 'pyarrow', 'tantivy', 'blingfire'):
        if importlib.util.find_spec(mod) is None:
            return 'skipped', f'skipped: {mod} is not installed (the fork reads DK1\'s fixture store and the 4B\'s chat template)'
    rc, summary, err = unittest_run([SEARCH_FORK_FORMS_TEST], dict(os.environ, MIP_TOK=str(tok_dir)))
    if rc != 0:
        return 'fail', summary + '\n' + err[-2000:]
    if 'skipped=' in summary or not summary.startswith('Ran 1 '):
        return 'fail', 'the fork-form test did not run with the tokenizer and DK1\'s libraries given: ' + summary
    return 'pass', summary


# ---- c: end to end -------------------------------------------------------------------------------------------------------------------
from tools.igc.free_port import free_port, retry_on_port_clash   # noqa: E402  (a port below the ephemeral range; LANTA job 6811778)


def stored_rows(answers, tok_dir, have_transformers):
    """Rows (id, suite, group, question, answer) of the chosen stored answers, the question read back from the stored prompt."""
    from tools.igc.tir4b import MATH_TAIL
    if have_transformers:
        from transformers import AutoTokenizer
    else:
        from tools.igc.stand_in_tokenizer import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(str(tok_dir))
    recs = {(r['id'], r['sample']): r for r in json.loads((STORED / 'records.json').read_text(encoding='utf-8'))}
    want = {tuple(a.rsplit('#', 1)) for a in answers}
    rows = {}
    with open(STORED / 'ids.jsonl', encoding='utf-8') as f:
        for line in f:
            x = json.loads(line)
            if (x['id'], str(x['sample'])) not in want or x['id'] in rows:
                continue
            rec = recs[(x['id'], x['sample'])]
            q = tok.decode(x['prompt_ids']).split('<|im_start|>user\n', 1)[1].split('<|im_end|>')[0]
            if rec['suite'] == 'stdmath' and q.endswith(MATH_TAIL):
                q = q[:-len(MATH_TAIL)]
            rows[x['id']] = dict(id=x['id'], suite=rec['suite'], group=x['id'].rsplit('-', 1)[0], question=q, answer=rec['answer'])
    missing = {a for a in answers if a.rsplit('#', 1)[0] not in rows}
    if missing:
        raise SystemExit(f'stored answers not found in {STORED}: {sorted(missing)}')
    return [rows[a.rsplit('#', 1)[0]] for a in answers]


REC_FIELDS = ('id', 'sample', 'text', 'finish', 'tokens', 'events', 'detect')   # besides `right` and `answer_class`, checked apart


def check_run(out, rc, stderr, n_answers, required=REQUIRED, server_log=''):
    """The failures of an end-to-end run (empty: it passed). `out` is tir4b's --out folder; `server_log` the fake server's output."""
    fails = []
    if rc != 0:
        fails.append(f'tir4b exited {rc}')
    if 'Traceback (most recent call last)' in (stderr or ''):
        fails.append('a traceback on tir4b\'s stderr (a thread raised): ' + stderr[stderr.rfind('Traceback'):][-800:])
    if 'Traceback (most recent call last)' in (server_log or ''):
        fails.append('a traceback in the fake server\'s log (the shim side raised): ' + server_log[server_log.rfind('Traceback'):][-800:])
    rec_path, rep_path = Path(out) / 'records.json', Path(out) / 'report.json'
    if not rec_path.exists():
        fails.append('no records.json')
        return fails
    records = json.loads(rec_path.read_text(encoding='utf-8'))
    if len(records) != n_answers:
        fails.append(f'records.json holds {len(records)} answers, not {n_answers}')
    from tools.igc.answer_class import CLASSES
    for r in records:
        if not isinstance(r.get('right'), bool):
            fails.append(f'{r.get("id")}#{r.get("sample")}: no `right` (the scoring did not run)')
        if r.get('answer_class') not in CLASSES:
            fails.append(f'{r.get("id")}#{r.get("sample")}: answer_class {r.get("answer_class")!r}')
        missing = [k for k in REC_FIELDS if k not in r]
        if missing:
            fails.append(f'{r.get("id")}#{r.get("sample")}: record fields missing {missing}')
    if not rep_path.exists():
        fails.append('no report.json')
    else:
        rep = json.loads(rep_path.read_text(encoding='utf-8'))
        if 'by_class' not in rep:
            fails.append('report.json has no by_class')
        if (rep.get('channel') or {}).get('service errors'):
            fails.append(f'report.json: channel service errors {rep["channel"]["service errors"]}')
        if rep.get('answers') != len(records):
            fails.append(f'report.json answers {rep.get("answers")} vs {len(records)} records')
    seen = {}
    for r in records:
        for e in r.get('events', ()):
            k = e.get('kind')
            if k == 'steered value' and e.get('done') is not True:
                continue
            seen[k] = seen.get(k, 0) + 1
    for k in required:
        if not seen.get(k):
            fails.append(f'the run never passed through `{k}`' + (' (finished)' if k == 'steered value' else ''))
    return fails


def check_signals(run_dir, kinds, n_answers):
    """c2: every signal kind counted in report.json's channel, and signals.jsonl holding every answer, marked synthetic."""
    fails = []
    rep = json.loads((Path(run_dir) / 'report.json').read_text(encoding='utf-8'))
    ch = rep.get('channel') or {}
    for k in kinds:
        if not ch.get(f'signal {k}'):
            fails.append(f'report.json channel has no `signal {k}` count ({sorted(x for x in ch if x.startswith("signal"))})')
    path = Path(run_dir) / 'signals.jsonl'
    if not path.exists():
        return fails + ['no signals.jsonl']
    recs = [json.loads(ln) for ln in path.read_text(encoding='utf-8').splitlines() if ln.strip()]
    # an answer --system-route (a) wrote at once never reached the engine (the thinking closed empty, 0 model tokens), so it has no
    # signals: it is counted from records.json, the act's own record (`exact answer` via `route`), never assumed
    at_once = 0
    rp = Path(run_dir) / 'records.json'
    if rp.exists():
        rr = json.loads(rp.read_text(encoding='utf-8'))
        rr = rr if isinstance(rr, list) else rr.get('records', [])
        at_once = sum(1 for r in rr if any(isinstance(e, dict) and e.get('kind') == 'exact answer' and e.get('via') == 'route'
                                           and e.get('model_tokens') == 0 for e in r.get('events', ())))
    if len(recs) != n_answers - at_once:
        fails.append(f'signals.jsonl holds {len(recs)} answers, not {n_answers - at_once} ({n_answers} less {at_once} written at once by route (a))')
    if not all(r.get('synthetic') for r in recs):
        fails.append('a signals.jsonl record is not marked synthetic (the fake server\'s values are made up)')
    if not any(r.get('tokprob', {}).get('n') for r in recs):
        fails.append('no tokprob kept in signals.jsonl')
    return fails


def launcher_flags():
    """The arm's tir4b flags, read from the launcher (scripts/colab/smoke_l4.py tir4b_flags()): one source for both."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('smoke_l4', ROOT / 'scripts' / 'colab' / 'smoke_l4.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.tir4b_flags()


@retry_on_port_clash
def step_end_to_end(tok_dir, out, answers=ANSWERS, tir4b=None, live=3, timeout=1800, flags=None, required=REQUIRED, signals=None):
    """('pass' | 'fail', detail, flags). `flags`: tir4b's flags (default: the launcher's stack); the integration gate passes each of
    its flag sets here (scripts/pc/integration_gate.py). `signals`: the engine signals the fake shim sends (step c2)."""
    flags = launcher_flags() if flags is None else list(flags)
    if not tok_dir or not (Path(tok_dir) / 'tokenizer.json').exists():
        return 'fail', f'no tokenizer.json in {tok_dir} (pass --tok or set MIP_TOK to the Qwen3.5-4B tokenizer folder)', flags
    try:
        import transformers  # noqa: F401
        have_tf = True
    except ImportError:
        have_tf = False
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    rows = stored_rows(answers, tok_dir, have_tf)
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
    env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8')
    env['PYTHONPATH'] = os.pathsep.join(([] if have_tf else [str(ROOT / 'scripts' / 'pc' / 'stand_in_hf')]) + [str(ROOT)])
    port, cport = free_port(), free_port()
    srv_log = open(out / 'fake-server.log', 'w', encoding='utf-8')
    srv = subprocess.Popen([sys.executable, str(ROOT / 'scripts' / 'pc' / 'fake_llama_server.py'), '--tok', str(tok_dir),
                            '--ids', str(STORED / 'ids.jsonl'), '--only', *answers, '--port', str(port),
                            '--channel', f'127.0.0.1:{cport}', '--wait-ms', '1000', '--slots', str(live + 1)]
                           + (['--signals', signals, '--moe', '4,16,2'] if signals else []),
                           cwd=str(ROOT), env=env, stdout=srv_log, stderr=subprocess.STDOUT)
    began = time.monotonic()
    try:
        for _ in range(120):
            if srv.poll() is not None:
                return 'fail', 'the fake server exited at start:\n' + (out / 'fake-server.log').read_text(encoding='utf-8')[-1500:], flags
            try:
                urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=2).read()
                break
            except OSError:
                time.sleep(0.5)
        cmd = [sys.executable, '-X', 'faulthandler', str(tir4b or ROOT / 'tools' / 'igc' / 'tir4b.py'), 'run',
               '--model', str(tok_dir), '--server', f'http://127.0.0.1:{port}', '--rows', str(out / 'rows.jsonl'), '--samples', '1',
               '--seed', '1', '--ids', '--live', str(live), '--out', str(out / 'run'), '--channel-port', str(cport)] + flags
        (out / 'tir4b.cmd').write_text(subprocess.list2cmdline(cmd) + '\n', encoding='utf-8')
        with open(out / 'tir4b.out.log', 'w', encoding='utf-8') as so, open(out / 'tir4b.err.log', 'w', encoding='utf-8') as se:
            try:
                rc = subprocess.run(cmd, cwd=str(ROOT), env=env, stdout=so, stderr=se, timeout=timeout).returncode
            except subprocess.TimeoutExpired:
                rc = 'timeout'
    finally:
        srv.terminate()
        try:
            srv.wait(30)
        except subprocess.TimeoutExpired:
            srv.kill()
        srv_log.close()
    stderr = (out / 'tir4b.err.log').read_text(encoding='utf-8', errors='replace')
    server_log = (out / 'fake-server.log').read_text(encoding='utf-8', errors='replace')
    # c2 runs one answer: the paths c requires are c's to show; c2 shows the signals and the rest of c's checks
    fails = check_run(out / 'run', 0 if rc == 0 else rc, stderr, len(answers), required=() if signals else required, server_log=server_log)
    if signals and not fails:
        fails += check_signals(out / 'run', signals.split(','), len(answers))
    took = round(time.monotonic() - began)
    tokenizer = 'transformers' if have_tf else 'the stand-in tokenizer (greedy encode)'
    if fails:
        return 'fail', f'{took} s, {tokenizer}:\n  ' + '\n  '.join(fails), flags
    rep = json.loads((out / 'run' / 'report.json').read_text(encoding='utf-8'))
    recs = json.loads((out / 'run' / 'records.json').read_text(encoding='utf-8'))
    kinds = {}
    for r in recs:
        for e in r['events']:
            kinds[e['kind']] = kinds.get(e['kind'], 0) + 1
    return 'pass', (f'{took} s, {tokenizer}, {len(recs)} answers, {rep["tokens"]} tokens; events {kinds}; channel {rep.get("channel")}; '
                    f'by_class {rep.get("by_class")}'), flags


# ---- c8: queued plans with many answers in flight (2026-11-25) -----------------------------------------------------------------------
# The L4 look at I6 ran 8 answers in flight and lost 2 of 7 closing lines: the shim's 50 ms wait for a request's first plan (seq 0) ran
# out while the service's one reader was busy with other answers' stream work. This step runs 8 stored answers in flight at once and
# gates on the service's own part: the time it takes from reading a request's `open`, its seq 0 `ask` and `dist` to sending the plan
# (MIP_CHANNEL_TIMING) must stay under the shim's 50 ms, and every line queued for a first sample must come back applied. The fake
# shim waits 1000 ms here: it is Python, replays unpaced in a process of its own, and its own delays in building and sending a long
# `open` (measured: with the prompt left out of the open, 7 of 221 seq 0 waits over 50 ms instead of 36, scripts/pc/channel_timing.py)
# are not the service's; the shim's waits are printed, not gated. The old service fails this step (an open took up to 100 ms on its
# reader, a seq 0 dist up to 307 ms).
IN_FLIGHT_ANSWERS = ('dm_mul_div_longer-1505#0', 'dm_swr_p_sequence-3480#0', 'dm_div_big-4138#0', 'dm_div_big-9991#0',
                     'dm_mixed_longer-9951#0', 'dm_swr_p_sequence-9951#0', 'dm_div_big-5070#0', 'dm_mul_div_longer-9991#0')
QUEUED_KINDS = ('closing line', 'question quote', 'tracker fact', 'closed equation', 'factor fact')
SHIM_WAIT_MS = 50       # the patch's MIP_CHANNEL_MS default: the service's part of a seq 0 plan must fit in it
FAKE_WAIT_MS = 1000     # the fake shim's wait here, as step c's: long enough that only a service late by a second loses a plan


def queued_failures(records, fake_log, service_rows=()):
    """The failures of an in-flight run (empty: none): a queued line not applied, a queued plan dropped before its first token, a
    plan the fake shim never got, and a seq 0 message the service took over SHIM_WAIT_MS to handle."""
    fails = []
    lost = len(re.findall(r'no plan for slot \d+ seq 0 ', fake_log))
    if lost:
        fails.append(f'{lost} seq 0 plans never reached the shim')
    for r in records:
        for e in r.get('events', ()):
            k = e.get('kind')
            if k == 'queued line not applied' or e.get('applied') is False:
                fails.append(f'{r.get("id")}#{r.get("sample")}: {k} {e.get("what", "")} not applied ({e.get("not_applied") or e.get("why")})')
            elif (k == 'steered value' and e.get('seq') == 0 and any(q in (e.get('what') or '') for q in QUEUED_KINDS)
                  and e.get('dropped') and e.get('dropped_node', 0) == 0):
                fails.append(f'{r.get("id")}#{r.get("sample")}: the queued {e.get("what")} dropped before its first token')
    slow = [x for x in service_rows if (x.get('kind') == 'open' or (x.get('kind') in ('ask', 'dist') and x.get('seq') == 0))
            and (x.get('took_ms') or 0) > SHIM_WAIT_MS]
    if slow:
        fails.append(f'{len(slow)} seq 0 messages took the service over {SHIM_WAIT_MS} ms (worst {max(x["took_ms"] for x in slow):.0f} ms)')
    return fails


@retry_on_port_clash
def step_queued_in_flight(tok_dir, out, answers=IN_FLIGHT_ANSWERS, tok_ms=0.0, timeout=1800):
    """Every answer in flight at once against the fake shim, the arm's flag stack: fails as step c does (a traceback, service
    errors, a record unscored) and as queued_failures says."""
    flags = launcher_flags()
    if not tok_dir or not (Path(tok_dir) / 'tokenizer.json').exists():
        return 'fail', f'no tokenizer.json in {tok_dir}', flags
    try:
        import transformers  # noqa: F401
        have_tf = True
    except ImportError:
        have_tf = False
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    rows = stored_rows(answers, tok_dir, have_tf)
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
    env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', MIP_CHANNEL_TIMING=str(out / 'service-timing.jsonl'))
    env['PYTHONPATH'] = os.pathsep.join(([] if have_tf else [str(ROOT / 'scripts' / 'pc' / 'stand_in_hf')]) + [str(ROOT)])
    live = len(answers)
    port, cport = free_port(), free_port()
    srv_log = open(out / 'fake-server.log', 'w', encoding='utf-8')
    srv = subprocess.Popen([sys.executable, str(ROOT / 'scripts' / 'pc' / 'fake_llama_server.py'), '--tok', str(tok_dir),
                            '--ids', str(STORED / 'ids.jsonl'), '--only', *answers, '--port', str(port),
                            '--channel', f'127.0.0.1:{cport}', '--wait-ms', str(FAKE_WAIT_MS), '--slots', str(live + 1),
                            '--tok-ms', str(tok_ms), '--timing', str(out / 'shim-timing.jsonl')],
                           cwd=str(ROOT), env=env, stdout=srv_log, stderr=subprocess.STDOUT)
    began = time.monotonic()
    try:
        for _ in range(120):
            if srv.poll() is not None:
                return 'fail', 'the fake server exited at start:\n' + (out / 'fake-server.log').read_text(encoding='utf-8')[-1500:], flags
            try:
                urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=2).read()
                break
            except OSError:
                time.sleep(0.5)
        cmd = [sys.executable, '-X', 'faulthandler', str(ROOT / 'tools' / 'igc' / 'tir4b.py'), 'run', '--model', str(tok_dir),
               '--server', f'http://127.0.0.1:{port}', '--rows', str(out / 'rows.jsonl'), '--samples', '1', '--seed', '1', '--ids',
               '--live', str(live), '--out', str(out / 'run'), '--channel-port', str(cport)] + flags
        with open(out / 'tir4b.out.log', 'w', encoding='utf-8') as so, open(out / 'tir4b.err.log', 'w', encoding='utf-8') as se:
            try:
                rc = subprocess.run(cmd, cwd=str(ROOT), env=env, stdout=so, stderr=se, timeout=timeout).returncode
            except subprocess.TimeoutExpired:
                rc = 'timeout'
    finally:
        srv.terminate()
        try:
            srv.wait(30)
        except subprocess.TimeoutExpired:
            srv.kill()
        srv_log.close()

    def jsonl(p):
        return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x.strip()] if p.exists() else []
    stderr = (out / 'tir4b.err.log').read_text(encoding='utf-8', errors='replace')
    fails = check_run(out / 'run', 0 if rc == 0 else rc, stderr, len(answers), required=())
    recs = json.loads((out / 'run' / 'records.json').read_text(encoding='utf-8')) if (out / 'run' / 'records.json').exists() else []
    service = jsonl(out / 'service-timing.jsonl')
    if not service:
        fails.append('no service timing was written (MIP_CHANNEL_TIMING)')
    fails += queued_failures(recs, (out / 'fake-server.log').read_text(encoding='utf-8', errors='replace'), service)
    queued = sum(1 for r in recs for e in r.get('events', ()) if e.get('kind') == 'steered value' and e.get('seq') == 0
                 and any(q in (e.get('what') or '') for q in QUEUED_KINDS))
    seq0 = [x['wait_ms'] for x in jsonl(out / 'shim-timing.jsonl') if x['seq'] == 0]
    worst = max((x.get('took_ms') or 0 for x in service if x.get('kind') == 'open' or (x.get('kind') in ('ask', 'dist') and x.get('seq') == 0)),
                default=0)
    took = round(time.monotonic() - began)
    note = (f'service part of seq 0 worst {worst:.1f} ms; fake shim seq 0 waits over {SHIM_WAIT_MS} ms: {sum(w > SHIM_WAIT_MS for w in seq0)} '
            f'of {len(seq0)} (printed, not gated: the fake is Python)')
    if fails:
        return 'fail', f'{took} s, {live} in flight; {note}:\n  ' + '\n  '.join(fails[:20]), flags
    rep = json.loads((out / 'run' / 'report.json').read_text(encoding='utf-8'))
    return 'pass', (f'{took} s, {live} answers in flight, {rep["tokens"]} tokens; queued plans steered at a first sample {queued}, all '
                    f'applied; {note}; channel {rep.get("channel")}'), flags


# ---- t1: TL1's tool dispatcher under the record-only channel stack (Q3, 2026-12-02) -----------------------------------------------
# A synthetic stored answer of an invented row with two tools (tools/igc/tool_dispatch.py: `lookup` on the row's register, `calc`
# exact): two lookups in the thinking, one calc in the reply, as tools/test_tools_dispatch.py's end-to-end test, here with the control
# arm's flags (smoke_l4.PILOT_RECORD_ONLY) so the channel's record-only stack and the dispatcher run in one tir4b. The tool grammar is
# read from the model's chat template, which the stand-in tokenizer does not render (it ignores `tools`): the step needs transformers
# and the 4B's tokenizer folder, and is SKIPPED (not passed) without either. The fake server sends no engine signals here (c2 is the
# signals' step); the pilot's PILOT_SIGNALS are not on.
TOOLS_SPEC = [
    {'type': 'function', 'function': {
        'name': 'lookup', 'description': 'Return one field of one entry of the register.',
        'parameters': {'type': 'object', 'properties': {
            'harbour': {'type': 'string'}, 'field': {'type': 'string', 'enum': ['berths', 'staff']}},
            'required': ['harbour', 'field']}}},
    {'type': 'function', 'function': {
        'name': 'calc', 'description': 'Evaluate an arithmetic expression exactly.',
        'parameters': {'type': 'object', 'properties': {'expression': {'type': 'string'}}, 'required': ['expression']}}},
]
TOOLS_REGISTER = {'Zorvik': {'berths': 117, 'staff': 43}, 'Quelmouth': {'berths': 902, 'staff': 7}}   # invented
# what the record must hold (the dispatcher's own answers: the register's two values, then 117 + 902 computed exactly)
TOOLS_EXPECT = dict(calls=3, by_tool={'lookup': 2, 'calc': 1}, by_place={'think': 2, 'reply': 1}, malformed=0,
                    results=['117', '902', '1019'])


def _tool_call(name, **args):
    """A call in the 4B's chat template form (<tool_call><function=...><parameter=...>), as test_tools_dispatch.call writes it."""
    return '<tool_call>\n<function=%s>\n%s</function>\n</tool_call>' % (
        name, ''.join('<parameter=%s>\n%s\n</parameter>\n' % (k, v) for k, v in args.items()))


TOOLS_ANSWER = ('I look both up.\n' + _tool_call('lookup', harbour='Zorvik', field='berths') + '\nand\n'
                + _tool_call('lookup', harbour='Quelmouth', field='berths') + '\nNow add.\n</think>\n\n'
                + _tool_call('calc', expression='117 + 902') + 'The sum is 1019.\n</think>\n\n\\boxed{1019}')


def check_tool_calls(records, expect=TOOLS_EXPECT):
    """The failures (empty: none) of t1's record: one answer, its `tool_calls` as TOOLS_EXPECT, right, finished by `stop`."""
    if len(records) != 1:
        return [f'records.json holds {len(records)} answers, not 1']
    r = records[0]
    t = r.get('tool_calls')
    if not isinstance(t, dict):
        return ['no tool_calls record (the dispatcher did not run)']
    fails = []
    for k in ('calls', 'by_tool', 'by_place', 'malformed'):
        if t.get(k) != expect[k]:
            fails.append(f'tool_calls {k} {t.get(k)!r}, not {expect[k]!r}')
    got = [x.get('result') for x in t.get('log') or ()]
    if got != expect['results']:
        fails.append(f'tool_calls results {got!r}, not {expect["results"]!r}')
    if r.get('right') is not True:
        fails.append(f'the answer is not right ({r.get("right")!r})')
    if r.get('finish') != 'stop':
        fails.append(f'finish {r.get("finish")!r}, not stop')
    return fails


def have_transformers():
    import importlib.util
    return importlib.util.find_spec('transformers') is not None


def record_only_flags():
    """The control arm's flags (scripts/colab/smoke_l4.PILOT_RECORD_ONLY): the record-only channel stack, one source."""
    import importlib.util
    import shlex
    spec = importlib.util.spec_from_file_location('smoke_l4_t1', ROOT / 'scripts' / 'colab' / 'smoke_l4.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return shlex.split(mod.PILOT_RECORD_ONLY)


@retry_on_port_clash
def step_tools(tok_dir, out, tir4b=None, timeout=600):
    """('pass' | 'fail' | 'skipped', detail): tir4b end to end against the fake server on TOOLS_ANSWER with the record-only stack;
    fails on any of check_run's failure kinds and on a wrong tool_calls record (check_tool_calls)."""
    if not tok_dir or not (Path(tok_dir) / 'tokenizer.json').exists():
        return 'skipped', (f'skipped: no tokenizer.json in {tok_dir} (the tool grammar is read from the 4B\'s chat template; '
                           '--tok or MIP_TOK)')
    if not have_transformers():
        return 'skipped', 'skipped: transformers is not installed (the stand-in tokenizer renders no tools, so no tool grammar)'
    from transformers import AutoTokenizer
    flags = record_only_flags()
    tok = AutoTokenizer.from_pretrained(str(tok_dir))
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    row = dict(id='t1-tools-1', suite='arith', question='How many berths do Zorvik and Quelmouth have together? '
               'Give the final answer as a single number in \\boxed{}.', answer=str(117 + 902), tools=TOOLS_SPEC,
               register='register.json')
    (out / 'register.json').write_text(json.dumps(TOOLS_REGISTER), encoding='utf-8')
    (out / 'rows.jsonl').write_text(json.dumps(row) + '\n', encoding='utf-8')
    prompt = tok.apply_chat_template([{'role': 'user', 'content': row['question']}], tokenize=False, add_generation_prompt=True,
                                     enable_thinking=True, tools=TOOLS_SPEC)
    ids = dict(id=row['id'], sample=0, prompt_ids=tok.encode(prompt, add_special_tokens=False),
               out_ids=tok.encode(TOOLS_ANSWER, add_special_tokens=False) + [tok.convert_tokens_to_ids('<|im_end|>')])
    (out / 'ids.jsonl').write_text(json.dumps(ids) + '\n', encoding='utf-8')
    env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', PYTHONPATH=str(ROOT))
    port, cport = free_port(), free_port()
    srv_log = open(out / 'fake-server.log', 'w', encoding='utf-8')
    srv = subprocess.Popen([sys.executable, str(ROOT / 'scripts' / 'pc' / 'fake_llama_server.py'), '--tok', str(tok_dir),
                            '--ids', str(out / 'ids.jsonl'), '--port', str(port), '--channel', f'127.0.0.1:{cport}',
                            '--wait-ms', '1000', '--slots', '2'],
                           cwd=str(ROOT), env=env, stdout=srv_log, stderr=subprocess.STDOUT)
    began = time.monotonic()
    try:
        for _ in range(120):
            if srv.poll() is not None:
                return 'fail', 'the fake server exited at start:\n' + (out / 'fake-server.log').read_text(encoding='utf-8')[-1500:]
            try:
                urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=2).read()
                break
            except OSError:
                time.sleep(0.5)
        cmd = [sys.executable, '-X', 'faulthandler', str(tir4b or ROOT / 'tools' / 'igc' / 'tir4b.py'), 'run',
               '--model', str(tok_dir), '--server', f'http://127.0.0.1:{port}', '--rows', str(out / 'rows.jsonl'), '--samples', '1',
               '--seed', '1', '--ids', '--live', '1', '--out', str(out / 'run'), '--channel-port', str(cport)] + flags
        (out / 'tir4b.cmd').write_text(subprocess.list2cmdline(cmd) + '\n', encoding='utf-8')
        with open(out / 'tir4b.out.log', 'w', encoding='utf-8') as so, open(out / 'tir4b.err.log', 'w', encoding='utf-8') as se:
            try:
                rc = subprocess.run(cmd, cwd=str(ROOT), env=env, stdout=so, stderr=se, timeout=timeout).returncode
            except subprocess.TimeoutExpired:
                rc = 'timeout'
    finally:
        srv.terminate()
        try:
            srv.wait(30)
        except subprocess.TimeoutExpired:
            srv.kill()
        srv_log.close()
    stderr = (out / 'tir4b.err.log').read_text(encoding='utf-8', errors='replace')
    server_log = (out / 'fake-server.log').read_text(encoding='utf-8', errors='replace')
    fails = check_run(out / 'run', 0 if rc == 0 else rc, stderr, 1, required=(), server_log=server_log)
    rec_path = out / 'run' / 'records.json'
    if rec_path.exists():
        fails += check_tool_calls(json.loads(rec_path.read_text(encoding='utf-8')))
    took = round(time.monotonic() - began)
    if fails:
        return 'fail', f'{took} s, flags {" ".join(flags)}:\n  ' + '\n  '.join(fails)
    rep = json.loads((out / 'run' / 'report.json').read_text(encoding='utf-8'))
    return 'pass', (f'{took} s, flags {" ".join(flags)} (no engine signals); tool_calls 3 (lookup 2 in the thinking, calc 1 in the '
                    f'reply), results 117, 902, 1019, right; channel {rep.get("channel")}')


@retry_on_port_clash
def run_synthetic(tok_dir, out, flags, server_args=(), n_answers=1, live=2, tir4b=None, timeout=900):
    """tir4b end to end against the fake server on a fixture the caller wrote: OUT/fixture/rows.jsonl and OUT/fixture/ids.jsonl (the
    prompts and answers as token ids). The run goes to OUT/run. Returns (failures, seconds): check_run's failure kinds (a nonzero exit,
    a traceback on tir4b's stderr or in the fake server's log, service errors, a missing record field), no passage required; the
    caller adds its own checks (scripts/pc/gate_modules.py). `server_args`: the fake server's own (--signals, --tokprob-low, --did,
    --block, --alt-ids)."""
    out = Path(out)
    fix = out / 'fixture'
    if (out / 'run').exists():
        shutil.rmtree(out / 'run')
    env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', PYTHONPATH=str(ROOT))
    port, cport = free_port(), free_port()
    srv_log = open(out / 'fake-server.log', 'w', encoding='utf-8')
    srv = subprocess.Popen([sys.executable, str(ROOT / 'scripts' / 'pc' / 'fake_llama_server.py'), '--tok', str(tok_dir),
                            '--ids', str(fix / 'ids.jsonl'), '--port', str(port), '--channel', f'127.0.0.1:{cport}',
                            '--wait-ms', '2000', '--slots', str(live + 1)] + list(server_args),
                           cwd=str(ROOT), env=env, stdout=srv_log, stderr=subprocess.STDOUT)
    began = time.monotonic()
    try:
        for _ in range(120):
            if srv.poll() is not None:
                return ['the fake server exited at start:\n' + (out / 'fake-server.log').read_text(encoding='utf-8')[-1500:]], 0
            try:
                urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=2).read()
                break
            except OSError:
                time.sleep(0.5)
        cmd = [sys.executable, '-X', 'faulthandler', str(tir4b or ROOT / 'tools' / 'igc' / 'tir4b.py'), 'run',
               '--model', str(tok_dir), '--server', f'http://127.0.0.1:{port}', '--rows', str(fix / 'rows.jsonl'), '--samples', '1',
               '--seed', '1', '--ids', '--live', str(live), '--out', str(out / 'run'), '--channel-port', str(cport)] + list(flags)
        (out / 'tir4b.cmd').write_text(subprocess.list2cmdline(cmd) + '\n', encoding='utf-8')
        with open(out / 'tir4b.out.log', 'w', encoding='utf-8') as so, open(out / 'tir4b.err.log', 'w', encoding='utf-8') as se:
            try:
                rc = subprocess.run(cmd, cwd=str(ROOT), env=env, stdout=so, stderr=se, timeout=timeout).returncode
            except subprocess.TimeoutExpired:
                rc = 'timeout'
    finally:
        srv.terminate()
        try:
            srv.wait(30)
        except subprocess.TimeoutExpired:
            srv.kill()
        srv_log.close()
    stderr = (out / 'tir4b.err.log').read_text(encoding='utf-8', errors='replace')
    server_log = (out / 'fake-server.log').read_text(encoding='utf-8', errors='replace')
    fails = check_run(out / 'run', 0 if rc == 0 else rc, stderr, n_answers, required=(), server_log=server_log)
    return fails, round(time.monotonic() - began)


def tree_dirty():
    run = subprocess.run(['git', 'status', '--porcelain', '--untracked-files=no'], cwd=str(ROOT), capture_output=True, text=True)
    return bool(run.stdout.strip()) if run.returncode == 0 else True


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--tok', default=os.environ.get('MIP_TOK') or str(Path.home() / 'mip-work' / 'q4b-hf'),
                    help='the Qwen3.5-4B tokenizer folder (tokenizer.json); MIP_TOK')
    ap.add_argument('--llama-dir', default=os.environ.get('MIP_LLAMA_DIR', ''), help='a llama.cpp clone holding the pinned commit')
    ap.add_argument('--harness', default=os.environ.get('MIP_SHIM_HARNESS', ''), help='the built shim harness executable')
    ap.add_argument('--out', default=str(ROOT / 'out' / 'preflight'), help='logs and the replay run (default: out/, git-ignored)')
    ap.add_argument('--stamp', default=str(ROOT / 'out' / 'preflight-stamp.json'))
    ap.add_argument('--no-stamp', action='store_true')
    ap.add_argument('--live', type=int, default=3)
    ap.add_argument('--patch-verified', default='', metavar='COMMIT',
                    help='with no llama.cpp checkout: the commit at which the patch was last verified to apply; passes a2 only when '
                         '`git diff COMMIT..HEAD -- third_party/` is empty')
    ap.add_argument('--tir4b', default='', help=argparse.SUPPRESS)   # tests: a wrapper run in tir4b.py's place
    args = ap.parse_args(argv)

    from tools.igc import preflight_stamp
    began = time.monotonic()
    results = []

    def record(name, status, detail):
        results.append((name, status))
        say(f'[{status.upper():7}] {name}: {detail}')

    record('a1 patch LF', *step_patch_lf())
    record('a2 patch applies', *patch_rule(*step_patch_applies(args.llama_dir), args.patch_verified))
    record('b0 service tests', *step_service_tests())
    record('b1 shim harness', *step_harness(args.harness))
    status, detail, flags = step_end_to_end(args.tok, Path(args.out), tir4b=args.tir4b or None, live=args.live)
    record('c  end to end', status, detail)
    status, detail, _ = step_queued_in_flight(args.tok, Path(str(args.out) + '-in-flight'))
    record('c8 queued plans, 8 in flight', status, detail)
    status, detail, _ = step_end_to_end(args.tok, Path(args.out) / 'signals', answers=ANSWERS[:1], tir4b=args.tir4b or None,
                                        live=1, signals=SIGNALS)
    record('c2 signals', status, detail)
    record('t1 tools', *step_tools(args.tok, Path(str(args.out) + '-tools'), tir4b=args.tir4b or None))
    failed = [n for n, s in results if s == 'fail']
    skipped = [n for n, s in results if s == 'skipped']
    took = round(time.monotonic() - began)
    if failed:
        say(f'PREFLIGHT FAILED ({", ".join(failed)}) in {took} s; no stamp written')
        return 1
    commit, dirty = preflight_stamp.commit_of(ROOT), tree_dirty()
    if not args.no_stamp:
        preflight_stamp.write(args.stamp, commit, flags, skipped, dirty=dirty, extra=dict(seconds=took))
    say(f'PREFLIGHT PASSED in {took} s on {commit}' + (f'; SKIPPED (not passed): {", ".join(skipped)}' if skipped else '')
        + ('; the tree has uncommitted changes: a launcher refuses this stamp' if dirty else '')
        + ('' if args.no_stamp else f'; stamp {args.stamp}'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
