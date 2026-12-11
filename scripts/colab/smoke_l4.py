"""The 2-row live smoke of the 2026-11-25 channel stack on a Colab L4 (4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4), with every line of
tir4b's stdout and stderr streamed as it comes and the logs and partial results packed whatever happens.

Why (2026-11-25): the first smoke exited 1 after ~8 minutes and its traceback was lost, because the wrapper ran tir4b with
subprocess.run and packed nothing on failure. Here:
- tir4b runs with `python -u -X faulthandler`; stdout and stderr are read line by line on two threads, printed at once (prefixed
  `[tir4b]` / `[tir4b!]`) and written to OUT/tir4b.out.log, OUT/tir4b.err.log and OUT/tir4b.log (both, in order of arrival);
- the server's log is OUT/llama-smoke.log; on any failure its last lines and tir4b's stderr tail are printed again;
- in `finally` the server is stopped and OUT is packed to PACK (default /content/smoke_out.tar.gz), leaving out any `.env`, key or
  credential file by name; nothing is uploaded from here (the caller downloads PACK);
- SKIP_STOCK=1: the stock build is not built (setup_l4.sh honours it) and Gate 1 (stock vs patched, MIP off) is skipped;
  SKIP_SETUP=1: setup_l4.sh is not run (the binaries, GGUF and tokenizer are already in WORK).

Environment: REPO (/content/mip-research), WORK (/content/mip-work), ROWS (/content/smoke_rows.jsonl), OUT (/content/smoke_out),
PACK (/content/smoke_out.tar.gz), PORT (8093), CPORT (8095), NP (2), CTX (131072), LIVE (1), SAMPLES (1), FLAGS (replaces the stack
below), EXTRA (added to it), MIP_CHANNEL_MS / MIP_CHANNEL_PROBS (passed to the server when set). The engine's signals (2026-11-25):
MIP_CHANNEL_SIGNALS / MIP_CHANNEL_TOKPROB_K are passed to the server when set and are not in the default smoke; a signals smoke sets
signals_env() below (record only; the tir4b flags stay tir4b_flags(), the signals are the server's, so the preflight stamp still fits).
Exit status: 0 when the smoke ended with report.json; tir4b's own status (or 1) otherwise; 4 when no preflight stamp passes.

The PC preflight first (master plan T10): the launcher refuses to start unless REPO holds a pass stamp of scripts/pc/preflight.py
(PREFLIGHT_STAMP, default REPO/out/preflight-stamp.json, git-ignored) for the same commit (`git rev-parse HEAD`, or REPO/BUNDLE_COMMIT
in a bundle without .git) and the same tir4b flag stack (tir4b_flags() below, which the preflight imports: one source for both).
A stamp of scripts/pc/integration_gate.py names every flag set it ran (gate_flag_sets() below); the stack passes when it is one.
A bundle made on the PC must carry out/preflight-stamp.json and BUNDLE_COMMIT. `--no-preflight` (or SMOKE_NO_PREFLIGHT=1) starts
without it and prints a warning.

Never run model-written code here: the rows are arithmetic and no flag of the stack executes a block.
"""
import json
import os
import shlex
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request
from pathlib import Path

REPO = Path(os.environ.get('REPO', '/content/mip-research'))
WORK = Path(os.environ.get('WORK', '/content/mip-work'))
ROWS = Path(os.environ.get('ROWS', '/content/smoke_rows.jsonl'))
OUT = Path(os.environ.get('OUT', '/content/smoke_out'))
PACK = Path(os.environ.get('PACK', '/content/smoke_out.tar.gz'))
PORT, CPORT = int(os.environ.get('PORT', '8093')), int(os.environ.get('CPORT', '8095'))
NP, CTX = os.environ.get('NP', '2'), os.environ.get('CTX', '131072')
SKIP_STOCK, SKIP_SETUP = bool(os.environ.get('SKIP_STOCK')), bool(os.environ.get('SKIP_SETUP'))

# the 2026-11-25 stack: round 10's CH arm (F + FIX + --channel) and the four reader flags under --stream-detect
STACK = ('--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join --guard-progress --loop-close '
         '--answer-close --early-cycle --shape-cap 1024 --cover-cap 32768 '
         '--think-only --question-quote --approx-put --answer-rewind 2 --letter-count --question-line --long-value '
         '--channel --stream-detect --closed-equation --algorithm-track --repetend --steer-needed')
# the flags of 2026-11-25 (and of the days before it, since e24f230~40) that are not in STACK: the integration gate
# (scripts/pc/integration_gate.py) runs STACK, then STACK plus each of these alone, then STACK plus all of them together. Left out:
# --loop-block and --sandbox-open (both need --execute: they run model
# code, VM only, or --box on the PC with the developer's approval; --sandbox-open is tested with a fake kernel in
# tools/test_candidate_wiring.py).
GATE_FLAGS = ('--stream-act', '--unified-detect', '--glued-equals', '--closing-line', '--two-evaluators', '--two-evaluators strict',
              '--relation-put', '--suppress-wrong', '--factor-fact', '--loop-trim', '--verified-close',
              '--loop-onset', '--sandbox-gate', '--exact-score',   # the last three merged after the gate was written (2026-11-25)
              # the developer's rulings of 2026-11-26, B and C (each value of --wrong-path alone; `check`, the General Style's
              # candidate, in the all-together set)
              '--verified-candidate-close', '--wrong-path silent', '--wrong-path check', '--wrong-path fact', '--wrong-path sentence',
              '--system-route',   # the developer's ruling of 2026-11-26: software answers what it can at once
              '--turn-anchor')   # PY4f-tc (2026-12-11, off by default): alone on the stack and in the all-together sets, never in STACK
# flags with several values that exclude each other in one run: only the last listed value goes into the all-together set
ONE_OF = {'--two-evaluators': '--two-evaluators strict', '--wrong-path': '--wrong-path check'}
# flags kept out of `all` and run in an all-together set of their own (`all-route`, 2026-11-26): --system-route answers the stored
# fixed-computation answers at once, so inside `all` it would leave the other flags almost nothing to act on and the gate would have
# to exempt `all` from the answer close and the stream action (integration_gate.EXEMPT); `all` stays strict without it
ALL_APART = ('--system-route',)
# Colab session 3's MATH pilot (docs/plans/2026-11-26-colab-session3-plan.md; scripts/colab/run_sandbox_available.sh CHANNEL=1):
# each arm is the record-only channel plus the arm's own flags, not the stack, so the gate runs each as a set of its own
# (gate_flag_sets) with the pilot's signals on (integration_gate.py). The arms that run model code (`tool`: --sandbox-available tool,
# a kernel for the native tool call; `fence`: --execute --sandbox-available fence) cannot run on this PC (tir4b refuses a kernel off a
# throwaway VM; the box needs the developer's approval), so they are not gate sets: their argparse and refusals are checked by
# tools/test_run_sandbox_available.py, their run by the session's smoke stage on the VM.
PILOT_RECORD_ONLY = '--channel --stream-detect --unified-detect --loop-onset --sandbox-gate --exact-score'
# ANTILOOP (MIP-Antiloop's acts alone, modules plan SE2, 2026-12-02): the loop acts of the best config `stack` (docs/antiloop.md, "In best
# config? yes") on the record-only set, so the arm differs from control (PILOT_RECORD_ONLY, F's reference) by the loop acts alone and
# puts no computed value (a Search answer met the stack's inline value as a misread: SE2 chunk 00, docs/failures.md). Kept: the guard
# that lets moving rounds go on (--guard-progress), the closes (--loop-close: `</think>` on a thinking loop; --answer-close: an answer
# loop cut to one round and the final-answer cue; --answer-rewind 2: an answer loop resampled up to twice before that cue) and the
# detectors they act on with the stack's constants (--early-cycle, --shape-cap 1024, --cover-cap 32768; the repeat check and the
# line-back check are always on). Left out, each puts a value software computed: --inline-calc (and what only shapes its puts:
# --mathbackend, --inline-plain, --inline-style, --no-digit-join, --think-only, the echo guard), --question-quote, --approx-put,
# --letter-count, --question-line, --long-value, --closed-equation, --algorithm-track, --repetend, --steer-needed; and the off-by-default
# acts that put (--loop-value, --closing-line, --verified-close, --exact-answer). The answer close's cue is a fixed string, no value;
# --loop-value, --verified-close and --exact-answer, the only ways it writes one, are off.
ANTILOOP_ACTS = '--guard-progress --loop-close --answer-close --answer-rewind 2 --early-cycle --shape-cap 1024 --cover-cap 32768'
ANTILOOP = f'{PILOT_RECORD_ONLY} {ANTILOOP_ACTS}'
# PY4's three arms (modules plan PY4, tools/igc/code_check.py), each alone on the record-only set so it differs from control
# (PILOT_RECORD_ONLY) by its own flag: (a) the stated output checked against the box value, a verified one closing the thinking;
# (b) every differing stated output stepped back on and the box value steered; (c) answered at once by software. (a) and (b) act
# through the stream service without --stream-act (tir4b: code_check is an acting reader); the integration gate's `code-check`,
# `code-steer`, `code-answer` sets (MODULE_SETS) are the same flags.
PY4A = f'{PILOT_RECORD_ONLY} --code-check'
PY4B = f'{PILOT_RECORD_ONLY} --code-steer'
PY4C = f'{PILOT_RECORD_ONLY} --code-answer'
# (b)'s variants of ruling 13 (2026-12-03), each on (b) so it differs from PY4B by its own flag: V1 --code-steer-close (the steered
# line read whole closes through the trust gate), V2 --code-raise (the box value raised at the call's output slot), V3 --code-repeat
# (a value proved false and restated stepped back on again, the false value lowered at later slots). (a) stays PY4A (--code-check).
PY4B1 = f'{PY4B} --code-steer-close'
PY4B2 = f'{PILOT_RECORD_ONLY} --code-raise'   # V2 alone (no step back): the set the integration gate's code-raise checks; never run with --code-steer untested
PY4B3 = f'{PY4B} --code-repeat'
# PY4d (ruling 13; 2026-11-26 "an answer software proves false may be sent back with the reason"): (a) with --code-return, a
# final answer the box proves false sent back to the thinking (`f(<input>) != <stated>.`), at most ROUTE_RETURNS times; each
# return re-arms (a)'s one-act latch for one more check act (code_check.CodeCheck.reopened), so the arm differs from PY4A by its
# own flag. The gate's `code-check-return` set is the same flags.
PY4D = f'{PY4A} --code-return'
# PY4e (ruling 15, developer 2026-12-04: "ban only the value proven false"): after `</think>`, where the reply writes the answer
# value, the tokens that would spell a value the box proved false (stated in the thinking, stepped back on, or sent back by
# --code-return) are banned through the request's logit_bias; nothing forced or inserted. PY4E differs from PY4A, PY4DE from PY4D,
# by that flag alone. The gate's `code-ban` and `code-check-ban` / `code-check-return-ban` sets are the same flags.
PY4E = f'{PY4A} --code-ban'
PY4DE = f'{PY4D} --code-ban'
# PY4e on the answer acts (2026-12-04; py4e's fork left 11 answers stuck after a ban, 3 of them looping at the answer slot): (a) and
# the ban on MIP-Antiloop's arm (ANTILOOP: the loop acts, --answer-close and --answer-rewind among them, no flag that puts a computed
# value), so it differs from ANTILOOP by PY4E's own flags. The order at one step of the reply: the request carries the ban
# (Rollout.bias), the token is taken, then the loop checks read it and an answer loop is rewound or closed with the cue; the next
# request carries the ban again (its key, the answer's start and the returns, unchanged by a rewind or a close), and the close writes
# no value here, so the value after the cue is the model's own under the same ban (tools/test_code_ban.AnswerActs). The gate's
# `code-check-ban-antiloop` set is the same flags.
PY4E_AL = f'{ANTILOOP} --code-check --code-ban'
# PY4f (modules master plan PY4f; ruling 15 as PY4e): PY4E_AL with the ban's membership test the scorer's own reading
# (--code-ban-read, code_check.CodeBanRead) in place of PY4e's list of spellings; it differs from PY4E_AL by that flag alone. The
# gate's `code-check-ban-read-antiloop` set is the same flags.
PY4F_AL = f'{ANTILOOP} --code-check --code-ban-read'
# PY4f-tc (modules master plan PY4f-tc, PB-37's second shape; 2026-12-11): PY4F_AL with --turn-anchor (the answer-turn loop
# reads start where the phase last became `answer`, not after the last `</think>`), so a reply that writes `</think>` each round
# reaches the answer acts. It differs from PY4F_AL by that flag alone; for PY4f's arms only, out of STACK until measured there. The
# gate's `code-check-ban-read-antiloop-turn-anchor` set is the same flags.
PY4F_AL_TA = f'{PY4F_AL} --turn-anchor'
# p5 `best` (the developer's test plan of 2026-11-26: each point is tested alone to pick its best variant, then the best variants
# together against control, because points can interact): the stack (STACK less --channel --stream-detect, which the record-only set
# holds) + the best variant of each point; `best-route` adds --system-route and runs only if outside review round 5 finds no blocker.
# Its fence (--execute --sandbox-available fence) runs model code, VM only, as pilot-fence: the gate runs the rest of the arm here
# (`pilot-best`, `pilot-best-route` in PILOT_ARMS) and lists the whole arm in PILOT_NOT_ON_PC.
BEST_STACK = ' '.join(w for w in STACK.split() if w not in ('--channel', '--stream-detect'))
BEST_POINTS = '--write-convention think --verified-candidate-close --wrong-path check'
BEST_VM = '--execute --sandbox-available fence'
OPEN_VM = '--execute --sandbox-open force'
# --close-repeat N with `open` only (the developer's decision of 2026-11-27; withdrawn-items review #13: "only in an arm that runs model
# code"). No N is justified on record (#13: never measured on the 4B). N = 2 is the smallest N that means a repeat: the second run of a
# program the model already ran, character for character, in the same kernel; N = 1 would close on the first run of every program.
CLOSE_REPEAT_N = 2
# The gated flags no arm turned on before 2026-11-27 (the two read-only audits of that day; session plan section 0a): each is measured
# as the stack plus that flag alone (`st-<name>`) against `stack`, and all together on bed 2 (`bx-stack-all`). --closing-line needs
# --loop-close (in the stack); --two-evaluators with its stricter policy, as the gate's all-together set.
SINGLE_FLAGS = (('stream-act', '--stream-act'), ('glued-equals', '--glued-equals'), ('closing-line', '--closing-line'),
                ('two-eval', '--two-evaluators strict'), ('relation-put', '--relation-put'), ('suppress-wrong', '--suppress-wrong'),
                ('factor-fact', '--factor-fact'), ('loop-trim', '--loop-trim'), ('verified-close', '--verified-close'))
PILOT_ARMS = ((('control', ''), ('convention', '--write-convention think'), ('convsys', '--write-convention system'),
               ('stack', BEST_STACK))   # the stack alone: the reference of every st-* arm and of `best`'s stack (2026-11-27)
              + tuple((f'st-{name}', f'{BEST_STACK} {flag}') for name, flag in SINGLE_FLAGS)
              + (('best', f'{BEST_STACK} {BEST_POINTS}'), ('best-route', f'{BEST_STACK} {BEST_POINTS} --system-route')))
PILOT_NOT_ON_PC = (('tool', '--sandbox-available tool'), ('fence', '--execute --sandbox-available fence'),
                   ('open', OPEN_VM),   # session 3's model-code arm (the fence alone, 2026-11-26)
                   ('open-cr', f'{OPEN_VM} --close-repeat {CLOSE_REPEAT_N}'),   # open + the repeated-program close (2026-11-27)
                   ('best', f'{BEST_STACK} {BEST_POINTS} {BEST_VM}'),   # the whole arm; its PC part is PILOT_ARMS' `best`
                   ('best-route', f'{BEST_STACK} {BEST_POINTS} {BEST_VM} --system-route'))
# the part of each PILOT_NOT_ON_PC arm that runs model code (a contiguous run of its flags); what is left is its PC part, which the
# stamp must hold as one flag set (scripts/colab/arm_stamp.py): control's for tool, fence, open and open-cr, pilot-best's for best
VM_ONLY = {'tool': '--sandbox-available tool', 'fence': BEST_VM, 'open': OPEN_VM, 'open-cr': f'{OPEN_VM} --close-repeat {CLOSE_REPEAT_N}',
           'best': BEST_VM, 'best-route': BEST_VM}
# an arm the launcher knows but no stage of session 3 runs: a block forced open with a sentence is a hint (AGENTS.md "no hints at all";
# cut with T26)
NOT_RUN = (('forced', '--execute --force-after 512'),)
PILOT_SIGNALS = 'tokprob,cand'   # the server's MIP_CHANNEL_SIGNALS in the pilot (record only)
# Bed 2's arms (master plan T24; session 3's concurrent stage, 2026-11-27): the record-only channel plus each arm's own flags, as the
# pilot's (run_sandbox_available.sh's bx-* arms; no model code, so every one runs on the PC). An arm whose flags are a pilot arm's
# exactly is not run twice by the gate (BED2_GATE leaves it out; the stamp's pilot set of the same flags covers it): bx-control
# (pilot-control), bx-stack (pilot-stack), bx-best and bx-best-route (pilot-best, pilot-best-route: bed 2 has no model-code arm, so
# its best has no fence).
BED2_ARMS = (('bx-control', ''), ('bx-vcc', '--verified-candidate-close'), ('bx-wp-check', '--wrong-path check'),
             ('bx-wp-sentence', '--wrong-path sentence'),   # a labelled comparison arm, the last time (no hints; cut after, T26)
             ('bx-conv', '--write-convention think --verified-candidate-close --wrong-path check'),
             ('bx-wp-silent', '--wrong-path silent'), ('bx-wp-fact', '--wrong-path fact'),
             ('bx-route', '--system-route'),
             # on the stack (master agent, 2026-11-27): --verified-close acts where --answer-close cuts a loop, which alone it lacks
             # (inert); so bed 2 measures it as the MATH arm does, against bx-stack (its flags are pilot st-verified-close's)
             ('bx-vclose', f'{BEST_STACK} --verified-close'),
             ('bx-stack', BEST_STACK), ('bx-best', f'{BEST_STACK} {BEST_POINTS}'),
             ('bx-best-route', f'{BEST_STACK} {BEST_POINTS} --system-route'),
             ('bx-stack-all', BEST_STACK + ''.join(f' {flag}' for _, flag in SINGLE_FLAGS)))
BED2_GATE = tuple(a for a in BED2_ARMS if a[1] and a[1] not in {own for _, own in PILOT_ARMS})
# the final stage `pb` (2026-11-27): the combination scripts/colab/select_best.py chose (its JSON's `flags`, read from FINAL_FLAGS) on
# fresh MATH rows (`final`) and fresh DeepMind rows (`bx-final`), each beside the record-only arm on the same rows
FINAL_ARMS = ('final', 'bx-final')
FINAL_CONTROLS = (('final-control', ''), ('bx-final-control', ''))


def final_flags(path):
    """The `flags` list of select_best.py's JSON at `path` (strings, each one word)."""
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    flags = data['flags']
    if not isinstance(flags, list) or not all(isinstance(w, str) and w and ' ' not in w for w in flags):
        raise ValueError(f'{path}: `flags` is not a list of single words')
    return flags


def arm_table(env=None):
    """{arm: [its own tir4b flags, one word each]} for every arm run_sandbox_available.sh knows (the one source of its map,
    2026-11-27): PILOT_ARMS, then PILOT_NOT_ON_PC (the whole arm, model code included), BED2_ARMS, FINAL_CONTROLS, NOT_RUN; with
    FINAL_FLAGS set in `env`, `final` and `bx-final` with that file's flags."""
    env = os.environ if env is None else env
    table = {}
    for arm, own in PILOT_ARMS + PILOT_NOT_ON_PC + BED2_ARMS + FINAL_CONTROLS + NOT_RUN:
        table[arm] = shlex.split(own)
    if env.get('FINAL_FLAGS'):
        for arm in FINAL_ARMS:
            table[arm] = final_flags(env['FINAL_FLAGS'])
    return table


def pc_part(arm, flags):
    """`flags` less the arm's VM_ONLY run (which must be there, contiguous); `flags` itself for an arm with no VM part."""
    vm = shlex.split(VM_ONLY.get(arm, ''))
    if not vm:
        return list(flags)
    for k in range(len(flags) - len(vm) + 1):
        if flags[k:k + len(vm)] == vm:
            return list(flags[:k]) + list(flags[k + len(vm):])
    raise ValueError(f'arm {arm}: its model-code part {" ".join(vm)} is not in its flags')
SECRET_NAMES = ('.env', '.netrc', 'credentials', 'token.json', 'id_rsa', 'id_ed25519')
SECRET_SUFFIXES = ('.env', '.key', '.pem', '.p12')


def log(msg):
    print(msg, flush=True)


def sh(cmd, env=None):
    """A shell command with its output streamed line by line; raises on a non-zero status."""
    log('>>> ' + cmd)
    p = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, env=env)
    for line in p.stdout:
        print(line, end='', flush=True)
    rc = p.wait()
    if rc != 0:
        raise RuntimeError(f'command failed ({rc}): {cmd}')


def tail(path, n=80):
    try:
        lines = Path(path).read_text(encoding='utf-8', errors='replace').splitlines()
    except OSError:
        return '(no file)'
    return '\n'.join(lines[-n:])


def wait_health(proc, port, name, tries=300):
    for _ in range(tries):
        if proc.poll() is not None:
            raise RuntimeError(f'{name} server exited {proc.returncode}')
        try:
            urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=2).read()
            return
        except OSError:
            time.sleep(1)
    raise RuntimeError(f'{name} server not healthy after {tries} s')


def server_args(gguf, port, np_):
    return ['-m', str(gguf), '-ngl', '999', '-c', CTX, '-np', str(np_), '-kvu', '-fa', 'on', '-ctk', 'q8_0', '-ctv', 'q8_0',
            '--no-cache-idle-slots', '-cram', '0', '--prio', '2', '--host', '127.0.0.1', '--port', str(port), '--no-webui']


def start_server(bindir, port, np_, logfile, channel=None):
    env = dict(os.environ, LD_LIBRARY_PATH=f"{bindir}:{os.environ.get('LD_LIBRARY_PATH', '')}")
    env.pop('MIP_CHANNEL', None)
    if channel:
        env['MIP_CHANNEL'] = channel
    f = open(logfile, 'w')
    p = subprocess.Popen([str(Path(bindir) / 'llama-server')] + server_args(WORK / 'qwen35-4b-nvfp4-axion.gguf', port, np_),
                         env=env, stdout=f, stderr=subprocess.STDOUT)
    return p, f


def stop_server(p, f):
    if p is not None and p.poll() is None:
        p.terminate()
        try:
            p.wait(60)
        except subprocess.TimeoutExpired:
            p.kill()
    if f is not None:
        f.close()


def gate1():
    """Stock vs patched llama-server with MIP_CHANNEL set and no mip_id: 3 questions x 400 tokens, greedy and T 0.6 seed 1."""
    log('\n=== GATE 1: stock vs patched (MIP_CHANNEL set, no mip_id) ===')
    questions = ['What is 17*23? Think step by step.', 'Simplify (172/(-1))/((15/9*(-4)/((180/5)/18))/(5/(-3))).',
                 'How many positive divisors does 360 have?']
    port, got = 8099, {}
    for name, bindir, ch in (('stock', WORK / 'bin', None), ('patched', WORK / 'bin-mip', '127.0.0.1:8098')):
        p, f = start_server(bindir, port, 1, OUT / f'gate1-{name}.log', ch)
        try:
            wait_health(p, port, name)
            toks = []
            for q in questions:
                pr = f'<|im_start|>user\n{q}<|im_end|>\n<|im_start|>assistant\n<think>\n'
                for extra in (dict(temperature=0), dict(temperature=0.6, top_p=0.95, top_k=20, min_p=0, seed=1)):
                    body = dict(prompt=pr, n_predict=400, cache_prompt=False, return_tokens=True, **extra)
                    req = urllib.request.Request(f'http://127.0.0.1:{port}/completion', data=json.dumps(body).encode(),
                                                 headers={'Content-Type': 'application/json'})
                    with urllib.request.urlopen(req, timeout=600) as r:
                        toks.append(json.loads(r.read())['tokens'])
            got[name] = toks
        finally:
            stop_server(p, f)
    same = [a == b for a, b in zip(got['stock'], got['patched'])]
    text = f'gate 1: {sum(same)}/{len(same)} identical ({same})\n' + ('PASS' if all(same) else 'DIFFERENCES') + '\n'
    (OUT / 'gate1.txt').write_text(text, encoding='utf-8')
    log(text)
    if not all(same):
        raise RuntimeError('Gate 1 FAILED')


def pump(stream, tag, files, lock):
    for line in iter(stream.readline, ''):
        with lock:
            print(f'[{tag}] {line}', end='', flush=True)
            for f in files:
                f.write(line)
                f.flush()
    stream.close()


def tir4b_flags(env=None):
    """The arm's tir4b flags: FLAGS (else STACK) plus EXTRA. scripts/pc/preflight.py runs tir4b with exactly this list."""
    env = os.environ if env is None else env
    return shlex.split(env.get('FLAGS') or STACK) + shlex.split(env.get('EXTRA', ''))


def signals_env():
    """The server environment of a 'signals' smoke: the per-token probabilities and the chain's candidates (record only; the
    drafter needs speculative decoding, outside the locked config, and the router a mixture-of-experts model, which the 4B is not).
    Not used by the default smoke; export these before starting it to run one."""
    return dict(MIP_CHANNEL_SIGNALS='tokprob,cand', MIP_CHANNEL_TOKPROB_K='4')


def gate_flag_sets(env=None):
    """[(name, tir4b flags)] the integration gate runs: the stack (tir4b_flags()), the stack plus each GATE_FLAGS entry alone, and the
    stack plus all of them together (a flag with several values once, ONE_OF: `--two-evaluators strict`, the stricter of its two
    policies; `--wrong-path check`, the General Style's candidate). A flag in ALL_APART is left out of `all` and gets an all-together
    set of its own, `all-route` (`all` plus it), listed before `all`. Last, `antiloop` (ANTILOOP, a set of its own, not on the stack:
    the loop acts alone on the record-only set; the gate requires it to steer no value)."""
    base = tir4b_flags(env)
    sets = [('base', base)]
    for extra in GATE_FLAGS:
        sets.append((extra.lstrip('-').replace(' ', '-'), base + shlex.split(extra)))
    together = [f for f in GATE_FLAGS if f.split()[0] not in ONE_OF or f == ONE_OF[f.split()[0]]]
    every = base + [w for f in together if f not in ALL_APART for w in shlex.split(f)]
    sets.append(('all-route', every + [w for f in ALL_APART for w in shlex.split(f)]))
    sets.append(('all', every))
    sets.append(('antiloop', shlex.split(ANTILOOP)))
    return sets


def pilot_flag_sets():
    """[(name, tir4b flags)] of session 3's pilot arms that can run on this PC: the record-only channel plus each arm's own flags
    (PILOT_ARMS). The integration gate runs them with PILOT_SIGNALS on; the stamp lists them, so an arm's flags check against it."""
    return ([(f'pilot-{arm}', shlex.split(PILOT_RECORD_ONLY) + shlex.split(own)) for arm, own in PILOT_ARMS]
            + [(f'bed2-{arm}', shlex.split(PILOT_RECORD_ONLY) + shlex.split(own)) for arm, own in BED2_GATE])


# The modules' flags of 2026-12-02 (modules master plan: MIP-Search, MIP-Tools / MIP-Syntax, PY4 / PY8), as integration-gate sets
# (scripts/pc/integration_gate.py, scripts/pc/gate_modules.py). Each runs end to end against the fake server on synthetic answers
# of the kind the flag acts on (a Search question, rows with tools, a code_output row with a program), never on the stored DeepMind
# answers, which none of them can reach. `{fixture}` in a flag is the folder the gate writes that set's fixture into (an oracle file,
# DK1's store and dump built from tools/dk1/fixture.py); the stamp keeps the word as written, so a set's hash does not depend on the
# folder. Search runs on two bases (the record-only set and ANTILOOP, the arms it is measured against); tools and code on the
# record-only set. Last of each kind, `modules-all-<kind>`: every flag of that kind together (one value of a one-of flag:
# --tool-open force, --search-form passage).
SEARCH_ORACLE = '--search-steer oracle --search-oracle {fixture}/facts.jsonl'
SEARCH_DK1 = '--search-steer dk1 --search-store {fixture}/store'
MODULE_SETS = (
    # (name, kind, base, the set's own flags)
    ('search-oracle', 'search', PILOT_RECORD_ONLY, SEARCH_ORACLE),
    ('search-oracle-antiloop', 'search', ANTILOOP, SEARCH_ORACLE),
    ('search-dk1', 'search', PILOT_RECORD_ONLY, SEARCH_DK1),
    ('search-dk1-antiloop', 'search', ANTILOOP, SEARCH_DK1),
    ('search-form-passage', 'search', PILOT_RECORD_ONLY, f'{SEARCH_DK1} --search-form passage --search-dump {{fixture}}/dump'),
    ('search-form-subject', 'search', PILOT_RECORD_ONLY, f'{SEARCH_DK1} --search-form subject_relation'),
    ('modules-all-search', 'search', ANTILOOP, f'{SEARCH_DK1} --search-form passage --search-dump {{fixture}}/dump'),
    ('tool-open-bias', 'tools', PILOT_RECORD_ONLY, '--tool-open bias'),
    ('tool-open-force', 'tools', PILOT_RECORD_ONLY, '--tool-open force'),
    ('tool-trust', 'tools', PILOT_RECORD_ONLY, '--tool-trust'),
    ('tool-repeat-ban', 'tools', PILOT_RECORD_ONLY, '--tool-repeat-ban'),
    ('call-skeleton', 'tools', PILOT_RECORD_ONLY, '--call-skeleton'),
    ('syntax-soft', 'tools', PILOT_RECORD_ONLY, '--syntax-soft'),
    ('syntax-count', 'tools', PILOT_RECORD_ONLY, '--syntax-count'),
    ('modules-all-tools', 'tools', PILOT_RECORD_ONLY,
     '--tool-open force --tool-trust --tool-repeat-ban --call-skeleton --syntax-soft --syntax-count'),
    # a Tools arm on TL3's rows with the anti-loop acts (2026-12-03): TL3's arm (the record-only channel set, results/tools-b1/
    # tl3-pass.json) plus ANTILOOP_ACTS, on the tools fixture with a row whose reply repeats one call with one reply (TL3's livelock)
    ('tools-antiloop', 'tools', PILOT_RECORD_ONLY, ANTILOOP_ACTS),
    ('code-check', 'code', PILOT_RECORD_ONLY, '--code-check'),
    ('code-steer', 'code', PILOT_RECORD_ONLY, '--code-steer'),
    ('code-answer', 'code', PILOT_RECORD_ONLY, '--code-answer'),
    ('block-parse', 'code', PILOT_RECORD_ONLY, '--block-parse'),
    # PY4 (b)'s variants (ruling 13, 2026-12-03), each alone on (b): V1 the close after the steered line, V2 the raise at the output
    # slot (alone: it acts with no step back), V3 the repeat and the lowered false value (its fixture restates the wrong value)
    ('code-steer-close', 'code', PILOT_RECORD_ONLY, '--code-steer --code-steer-close'),
    ('code-raise', 'code', PILOT_RECORD_ONLY, '--code-raise'),
    ('code-repeat', 'code', PILOT_RECORD_ONLY, '--code-steer --code-repeat'),
    # PY4d: the send-back alone, and with (a) as the arm py4d runs it (PY4D: the latch re-armed by a return)
    ('code-return', 'code', PILOT_RECORD_ONLY, '--code-return'),
    ('code-check-return', 'code', PILOT_RECORD_ONLY, '--code-check --code-return'),
    # PY4e: the ban alone, and on the arms py4e (PY4E) and py4de (PY4DE) run it
    ('code-ban', 'code', PILOT_RECORD_ONLY, '--code-ban'),
    ('code-check-ban', 'code', PILOT_RECORD_ONLY, '--code-check --code-ban'),
    ('code-check-return-ban', 'code', PILOT_RECORD_ONLY, '--code-check --code-return --code-ban'),
    # PY4e on the answer acts (PY4E_AL): (a) and the ban on MIP-Antiloop's arm; the fixture's reply loops with no slot open, so the
    # answer acts rewind and close it, and the gate reads the ban after the cue (gate_modules.code_close_failures)
    ('code-check-ban-antiloop', 'code', ANTILOOP, '--code-check --code-ban'),
    # PY4f: the reading ban alone, and on the arm it would run (PY4F_AL: PY4E_AL with --code-ban-read in place of --code-ban)
    ('code-ban-read', 'code', PILOT_RECORD_ONLY, '--code-ban-read'),
    ('code-check-ban-read-antiloop', 'code', ANTILOOP, '--code-check --code-ban-read'),
    # PY4f-tc: the arm PY4f's -r2 would run with the anchor (PY4F_AL_TA = PY4F_AL + --turn-anchor), on the same loop fixture
    ('code-check-ban-read-antiloop-turn-anchor', 'code', ANTILOOP, '--code-check --code-ban-read --turn-anchor'),
    # every code flag together, on MIP-Antiloop's arm since 2026-12-04 (as modules-all-search): --code-answer answers at token 0,
    # so nothing loops there (the loop fixture is built for code-check-ban-antiloop alone)
    ('modules-all-code', 'code', ANTILOOP,
     '--code-check --code-steer --code-answer --block-parse --code-return --code-ban --code-ban-read'),
)


def module_flag_sets():
    """[(name, kind, tir4b flags)] of MODULE_SETS: the base's flags, then the set's own."""
    return [(name, kind, shlex.split(base) + shlex.split(own)) for name, kind, base, own in MODULE_SETS]


def preflight_gate(argv):
    """0 when the preflight stamp passes (or the override is given, with a warning); 4 otherwise."""
    sys.path.insert(0, str(REPO))
    from tools.igc import preflight_stamp
    path = Path(os.environ.get('PREFLIGHT_STAMP') or preflight_stamp.stamp_path(REPO))
    ok, why = preflight_stamp.check(path, preflight_stamp.commit_of(REPO), tir4b_flags())
    if ok:
        log(why)
        return 0
    if '--no-preflight' in argv or os.environ.get('SMOKE_NO_PREFLIGHT'):
        log(f'WARNING: starting WITHOUT a passing PC preflight ({why}); a fault the PC would find costs VM time')
        return 0
    log(f'REFUSED: {why}. Run `python scripts/pc/preflight.py` on the PC, or pass --no-preflight to start anyway.')
    return 4


def run_smoke():
    log('\n=== LIVE SMOKE: the 2026-11-25 channel stack ===')
    flags = tir4b_flags()
    cmd = [sys.executable, '-u', '-X', 'faulthandler', str(REPO / 'tools' / 'igc' / 'tir4b.py'), 'run',
           '--model', str(WORK / 'q4b-hf'), '--server', f'http://127.0.0.1:{PORT}', '--rows', str(ROWS),
           '--samples', os.environ.get('SAMPLES', '1'), '--seed', '1', '--ids', '--live', os.environ.get('LIVE', '1'),
           '--out', str(OUT / 'smoke'), '--channel-port', str(CPORT)] + flags
    (OUT / 'smoke.cmd').write_text(' '.join(shlex.quote(c) for c in cmd) + '\n', encoding='utf-8')
    srv, srv_log = start_server(WORK / 'bin-mip', PORT, NP, OUT / 'llama-smoke.log', f'127.0.0.1:{CPORT}')
    rc = None
    try:
        wait_health(srv, PORT, 'smoke')
        env = dict(os.environ, PYTHONPATH=str(REPO), PYTHONUNBUFFERED='1', PYTHONFAULTHANDLER='1')
        lock = threading.Lock()
        both = open(OUT / 'tir4b.log', 'w', encoding='utf-8')
        out_f = open(OUT / 'tir4b.out.log', 'w', encoding='utf-8')
        err_f = open(OUT / 'tir4b.err.log', 'w', encoding='utf-8')
        try:
            p = subprocess.Popen(cmd, cwd=str(REPO), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                 bufsize=1, encoding='utf-8', errors='replace')
            threads = [threading.Thread(target=pump, args=(p.stdout, 'tir4b', (out_f, both), lock), daemon=True),
                       threading.Thread(target=pump, args=(p.stderr, 'tir4b!', (err_f, both), lock), daemon=True)]
            for t in threads:
                t.start()
            while p.poll() is None:
                if srv.poll() is not None:   # the server died under tir4b: say so now, tir4b's error follows
                    log(f'!!! llama-server exited {srv.returncode} while tir4b runs')
                    break
                time.sleep(2)
            rc = p.wait()
            for t in threads:
                t.join(30)
        finally:
            for f in (both, out_f, err_f):
                f.close()
        log(f'tir4b exited {rc}')
        if rc != 0:
            log('--- tir4b stderr (tail) ---\n' + tail(OUT / 'tir4b.err.log'))
            log('--- llama-server log (tail) ---\n' + tail(OUT / 'llama-smoke.log'))
            return rc
    finally:
        stop_server(srv, srv_log)
    summarize()
    return 0


def summarize():
    llama_log = (OUT / 'llama-smoke.log').read_text(encoding='utf-8', errors='replace')
    rep = json.loads((OUT / 'smoke' / 'report.json').read_text(encoding='utf-8'))
    recs = json.loads((OUT / 'smoke' / 'records.json').read_text(encoding='utf-8'))
    steered = [e for r in recs for e in r.get('events', []) if e.get('kind') == 'steered value']
    lines = [f'answers {rep["answers"]}, right {rep["right"]}, no plan in time {llama_log.count("mip-channel: no plan")}, '
             f'service closed {llama_log.count("the service closed the connection")}',
             f'steered events {len(steered)}, with dist {sum("dist_rank" in e for e in steered)}, '
             f'with needed {sum("needed" in e for e in steered)}',
             f'by_class {rep.get("by_class")}', f'channel {rep.get("channel")}']
    for r in recs:
        kinds = {}
        for e in r.get('events', []):
            kinds[e.get('kind')] = kinds.get(e.get('kind'), 0) + 1
        lines.append(f'{r["id"]}#{r["sample"]}: {r["finish"]}, {r["tokens"]} tokens, right {r["right"]}, '
                     f'class {r.get("answer_class")}, events {kinds}')
    text = '\n'.join(lines) + '\n'
    (OUT / 'summary.txt').write_text(text, encoding='utf-8')
    log('SMOKE DONE\n' + text)


def secret(name):
    low = name.lower()
    return any(s in low for s in SECRET_NAMES) or low.endswith(SECRET_SUFFIXES)


def pack():
    def keep(ti):
        return None if secret(Path(ti.name).name) else ti
    try:
        with tarfile.open(PACK, 'w:gz') as tar:
            tar.add(str(OUT), arcname=OUT.name, filter=keep)
        log(f'packed {PACK} ({PACK.stat().st_size} bytes)')
    except Exception as e:  # noqa: BLE001 - the pack must never hide the run's own error
        log(f'pack failed: {e!r}')


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    gate = preflight_gate(argv)
    if gate:
        return gate
    OUT.mkdir(parents=True, exist_ok=True)
    rc = 1
    try:
        if not SKIP_SETUP:
            sh('python3 -c "import sympy, transformers" 2>/dev/null || pip install -q sympy transformers')
            env = dict(os.environ, MIP_PATCH=str(REPO / 'third_party' / 'llama.cpp' / 'mip-channel.patch'))
            if SKIP_STOCK:
                env['SKIP_STOCK'] = '1'
            sh(f'bash {shlex.quote(str(REPO / "scripts" / "colab" / "setup_l4.sh"))}', env=env)
        if not SKIP_STOCK:
            gate1()
        rc = run_smoke()
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        log(f'SMOKE FAILED: {e!r}')
        rc = rc or 1
    finally:
        pack()
    log('ALL_OK' if rc == 0 else f'EXIT {rc}')
    return rc


def print_arm_table():
    """`smoke_l4.py --arm-table`: one line per arm, `<arm> <flag words ...>` (run_sandbox_available.sh reads its map from this)."""
    for arm, flags in arm_table().items():
        print(' '.join([arm] + flags))
    return 0


if __name__ == '__main__':
    if sys.argv[1:2] == ['--arm-table']:
        sys.exit(print_arm_table())
    sys.exit(main())
